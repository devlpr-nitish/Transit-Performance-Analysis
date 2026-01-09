"""
Transit Performance Analysis - Standalone Version
=================================================

A simplified version that works without external dependencies (except standard library).
This version provides core functionality without visualization capabilities.
"""

import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from collections import Counter, defaultdict


# ============================================================================
# Configuration
# ============================================================================

IST = timezone(timedelta(hours=5, minutes=30))

CONFIG = {
    'sla_thresholds': {
        'express': 24,
        'priority': 48,
        'standard': 72,
        'economy': 96
    },
    'anomaly_detection': {
        'max_transit_hours': 240,
        'min_transit_hours': 0.5,
        'max_facilities': 10
    },
    'express_keywords': ['EXPRESS', 'PRIORITY', 'OVERNIGHT', 'NEXT_DAY'],
    'economy_keywords': ['SAVER', 'ECONOMY', 'GROUND', 'STANDARD']
}


# ============================================================================
# Helper Functions
# ============================================================================

def parse_timestamp(ts):
    """Parse timestamp from MongoDB or ISO format."""
    if ts is None:
        return None
    
    try:
        if isinstance(ts, dict) and "$numberLong" in ts:
            return datetime.fromtimestamp(
                int(ts["$numberLong"]) / 1000, 
                tz=timezone.utc
            ).astimezone(IST)
        
        if isinstance(ts, str):
            # Simple ISO parsing
            dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
            return dt.astimezone(IST)
    except:
        pass
    
    return None


def is_express_service(service_type):
    """Check if service is express."""
    if not service_type:
        return False
    service_upper = service_type.upper()
    return any(kw in service_upper for kw in CONFIG['express_keywords'])


def get_sla_threshold(service_type):
    """Get SLA threshold for service type."""
    if not service_type:
        return CONFIG['sla_thresholds']['standard']
    
    service_upper = service_type.upper()
    
    if is_express_service(service_type):
        return CONFIG['sla_thresholds']['express']
    
    if any(kw in service_upper for kw in CONFIG['economy_keywords']):
        return CONFIG['sla_thresholds']['economy']
    
    return CONFIG['sla_thresholds']['standard']


def classify_event(event):
    """Classify event type."""
    event_type = event.get('eventType', '')
    desc = event.get('eventDescription', '').lower()
    arrival = event.get('arrivalLocation', '')
    
    return {
        'is_pickup': event_type == 'PU' or 'picked' in desc,
        'is_delivery': event_type == 'DL' or 'delivered' in desc,
        'is_in_transit': event_type == 'IT',
        'is_out_for_delivery': event_type == 'OD' or 'vehicle for delivery' in desc,
        'is_facility': 'FACILITY' in arrival
    }


def calculate_percentile(values, percentile):
    """Calculate percentile manually."""
    if not values:
        return None
    sorted_values = sorted(values)
    index = int(len(sorted_values) * percentile / 100)
    return sorted_values[min(index, len(sorted_values) - 1)]


# ============================================================================
# Main Analysis
# ============================================================================

def analyze_shipments(input_file='data/tracking_data.json'):
    """Run complete analysis."""
    
    print("Loading data...")
    with open(input_file, 'r') as f:
        raw_data = json.load(f)
    
    shipments = []
    for record in raw_data:
        shipments.extend(record.get('trackDetails', []))
    
    print(f"Processing {len(shipments)} shipments...")
    
    detailed_rows = []
    all_transit_hours = []
    all_facilities = []
    all_hours_per_facility = []
    service_groups = defaultdict(list)
    carrier_groups = defaultdict(list)
    
    for shipment in shipments:
        tracking = shipment.get('trackingNumber')
        service = shipment.get('service', {})
        service_type = service.get('type')
        carrier = shipment.get('carrierCode')
        
        # Package details
        pkg_weight = shipment.get('packageWeight', {})
        weight_kg = pkg_weight.get('value') if pkg_weight.get('units') == 'KG' else None
        packaging = shipment.get('packaging', {}).get('type')
        
        # Locations
        origin = shipment.get('shipperAddress', {})
        dest = shipment.get('destinationAddress', {})
        
        # Process events
        events_data = shipment.get('events', [])
        if not events_data:
            continue
        
        events = []
        for e in events_data:
            ts = parse_timestamp(e.get('timestamp'))
            if ts:
                events.append({
                    'timestamp': ts,
                    'type': e.get('eventType'),
                    'desc': e.get('eventDescription', ''),
                    'arrival': e.get('arrivalLocation', ''),
                    'city': e.get('address', {}).get('city'),
                    'state': e.get('address', {}).get('stateOrProvinceCode'),
                    'postal': e.get('address', {}).get('postalCode'),
                    'exception': e.get('statusExceptionCode')
                })
        
        if not events:
            continue
        
        events.sort(key=lambda x: x['timestamp'])
        
        # Classify events
        pickup_events = [e for e in events if classify_event(e)['is_pickup']]
        delivery_events = [e for e in events if classify_event(e)['is_delivery']]
        in_transit_count = sum(1 for e in events if classify_event(e)['is_in_transit'])
        ofd_events = [e for e in events if classify_event(e)['is_out_for_delivery']]
        has_exceptions = any(e['exception'] for e in events)
        
        # Time calculations
        pickup_time = pickup_events[0]['timestamp'] if pickup_events else None
        delivery_time = delivery_events[-1]['timestamp'] if delivery_events else None
        
        total_transit_hours = None
        if pickup_time and delivery_time:
            total_transit_hours = (delivery_time - pickup_time).total_seconds() / 3600
            all_transit_hours.append(total_transit_hours)
        
        # Facility calculations
        facilities = set()
        for e in events:
            if classify_event(e)['is_facility'] and e['city']:
                facilities.add((e['city'], e['state'], e['postal']))
        
        num_facilities = len(facilities)
        all_facilities.append(num_facilities)
        
        # Inter-facility time
        inter_facility_hours = 0
        for i in range(1, len(events)):
            if (classify_event(events[i])['is_facility'] and 
                classify_event(events[i-1])['is_facility']):
                delta = (events[i]['timestamp'] - events[i-1]['timestamp']).total_seconds() / 3600
                inter_facility_hours += max(delta, 0)
        
        # Average hours per facility
        avg_hours_per_facility = None
        if total_transit_hours and num_facilities > 0:
            avg_hours_per_facility = total_transit_hours / num_facilities
            all_hours_per_facility.append(avg_hours_per_facility)
        
        # SLA calculations
        is_express = is_express_service(service_type)
        sla_threshold = get_sla_threshold(service_type)
        sla_compliant = None
        sla_variance = None
        
        if total_transit_hours and sla_threshold:
            sla_compliant = total_transit_hours <= sla_threshold
            sla_variance = total_transit_hours - sla_threshold
        
        # Anomaly detection
        anomaly_reasons = []
        if total_transit_hours:
            if total_transit_hours > CONFIG['anomaly_detection']['max_transit_hours']:
                anomaly_reasons.append(f'Excessive transit: {total_transit_hours:.1f}h')
            elif total_transit_hours < CONFIG['anomaly_detection']['min_transit_hours']:
                anomaly_reasons.append(f'Too short: {total_transit_hours:.1f}h')
        
        if num_facilities > CONFIG['anomaly_detection']['max_facilities']:
            anomaly_reasons.append(f'Too many facilities: {num_facilities}')
        
        # Data quality
        missing_fields = []
        if not pickup_time:
            missing_fields.append('pickup_time')
        if not delivery_time:
            missing_fields.append('delivery_time')
        if not service_type:
            missing_fields.append('service_type')
        
        data_quality_score = 1.0 - (len(missing_fields) * 0.1)
        
        # Store row
        detailed_rows.append({
            'tracking_number': tracking,
            'service_type': service_type,
            'carrier_code': carrier,
            'package_weight_kg': weight_kg,
            'packaging_type': packaging,
            'origin_city': origin.get('city'),
            'origin_state': origin.get('stateOrProvinceCode'),
            'origin_pincode': origin.get('postalCode'),
            'destination_city': dest.get('city'),
            'destination_state': dest.get('stateOrProvinceCode'),
            'destination_pincode': dest.get('postalCode'),
            'pickup_datetime_ist': pickup_time.isoformat() if pickup_time else None,
            'delivery_datetime_ist': delivery_time.isoformat() if delivery_time else None,
            'total_transit_hours': round(total_transit_hours, 2) if total_transit_hours else None,
            'num_facilities_visited': num_facilities,
            'num_in_transit_events': in_transit_count,
            'time_in_inter_facility_transit_hours': round(inter_facility_hours, 2),
            'avg_hours_per_facility': round(avg_hours_per_facility, 2) if avg_hours_per_facility else None,
            'is_express_service': is_express,
            'sla_threshold_hours': sla_threshold,
            'sla_compliant': sla_compliant,
            'sla_variance_hours': round(sla_variance, 2) if sla_variance else None,
            'delivery_location_type': shipment.get('deliveryLocationType'),
            'num_out_for_delivery_attempts': len(ofd_events),
            'first_attempt_delivery': len(ofd_events) == 1,
            'delivery_signature': shipment.get('deliverySignatureName'),
            'total_events_count': len(events),
            'unique_event_types': len(set(e['type'] for e in events if e['type'])),
            'has_exceptions': has_exceptions,
            'is_anomaly': len(anomaly_reasons) > 0,
            'anomaly_reasons': '; '.join(anomaly_reasons) if anomaly_reasons else None,
            'data_quality_score': round(data_quality_score, 2),
            'missing_fields': '; '.join(missing_fields) if missing_fields else None
        })
        
        # Group by service and carrier
        if total_transit_hours:
            if service_type:
                service_groups[service_type].append(total_transit_hours)
            if carrier:
                carrier_groups[carrier].append(total_transit_hours)
    
    return detailed_rows, all_transit_hours, all_facilities, all_hours_per_facility, service_groups, carrier_groups


def write_csv(filename, rows, headers):
    """Write CSV file manually."""
    with open(filename, 'w') as f:
        f.write(','.join(headers) + '\n')
        for row in rows:
            values = [str(row.get(h, '')) for h in headers]
            f.write(','.join(values) + '\n')


def main():
    """Main entry point."""
    print("=" * 80)
    print("Transit Performance Analysis (Standalone Version)")
    print("=" * 80)
    print()
    
    # Create output directory
    Path('output').mkdir(exist_ok=True)
    
    # Run analysis
    detailed_rows, transit_hours, facilities, hours_per_fac, service_groups, carrier_groups = analyze_shipments()
    
    print(f"Processed {len(detailed_rows)} shipments")
    
    # Write detailed CSV
    print("Writing detailed CSV...")
    headers = list(detailed_rows[0].keys()) if detailed_rows else []
    write_csv('output/transit_performance_detailed.csv', detailed_rows, headers)
    
    # Calculate summary statistics
    print("Calculating summary statistics...")
    
    def safe_mean(values):
        return sum(values) / len(values) if values else 0
    
    def safe_median(values):
        if not values:
            return 0
        sorted_vals = sorted(values)
        n = len(sorted_vals)
        if n % 2 == 0:
            return (sorted_vals[n//2-1] + sorted_vals[n//2]) / 2
        return sorted_vals[n//2]
    
    def safe_std(values):
        if not values:
            return 0
        mean = safe_mean(values)
        variance = sum((x - mean) ** 2 for x in values) / len(values)
        return variance ** 0.5
    
    summary_rows = [
        {'metric': 'total_shipments_analyzed', 'value': len(detailed_rows)},
        {'metric': 'shipments_with_complete_data', 'value': len(transit_hours)},
        {'metric': 'avg_transit_hours', 'value': round(safe_mean(transit_hours), 2)},
        {'metric': 'median_transit_hours', 'value': round(safe_median(transit_hours), 2)},
        {'metric': 'std_dev_transit_hours', 'value': round(safe_std(transit_hours), 2)},
        {'metric': 'min_transit_hours', 'value': round(min(transit_hours), 2) if transit_hours else 0},
        {'metric': 'max_transit_hours', 'value': round(max(transit_hours), 2) if transit_hours else 0},
        {'metric': 'p50_transit_hours', 'value': round(calculate_percentile(transit_hours, 50) or 0, 2)},
        {'metric': 'p75_transit_hours', 'value': round(calculate_percentile(transit_hours, 75) or 0, 2)},
        {'metric': 'p90_transit_hours', 'value': round(calculate_percentile(transit_hours, 90) or 0, 2)},
        {'metric': 'p95_transit_hours', 'value': round(calculate_percentile(transit_hours, 95) or 0, 2)},
        {'metric': 'p99_transit_hours', 'value': round(calculate_percentile(transit_hours, 99) or 0, 2)},
        {'metric': 'avg_facilities_per_shipment', 'value': round(safe_mean(facilities), 2)},
        {'metric': 'median_facilities_per_shipment', 'value': round(safe_median(facilities), 2)},
        {'metric': 'avg_hours_per_facility', 'value': round(safe_mean(hours_per_fac), 2)},
        {'metric': 'pct_first_attempt_delivery', 'value': round(sum(1 for r in detailed_rows if r['first_attempt_delivery']) / len(detailed_rows) * 100, 2)},
        {'metric': 'num_anomalies_detected', 'value': sum(1 for r in detailed_rows if r['is_anomaly'])},
        {'metric': 'pct_sla_compliant', 'value': round(sum(1 for r in detailed_rows if r['sla_compliant']) / sum(1 for r in detailed_rows if r['sla_compliant'] is not None) * 100, 2) if any(r['sla_compliant'] is not None for r in detailed_rows) else 0},
    ]
    
    # Add service type breakdown
    for service, values in service_groups.items():
        summary_rows.append({
            'metric': f'avg_transit_hours_{service}',
            'value': round(safe_mean(values), 2)
        })
        summary_rows.append({
            'metric': f'count_shipments_{service}',
            'value': len(values)
        })
    
    # Add carrier breakdown
    for carrier, values in carrier_groups.items():
        summary_rows.append({
            'metric': f'avg_transit_hours_{carrier}',
            'value': round(safe_mean(values), 2)
        })
        summary_rows.append({
            'metric': f'count_shipments_{carrier}',
            'value': len(values)
        })
    
    # Write summary CSV
    print("Writing summary CSV...")
    write_csv('output/transit_performance_summary.csv', summary_rows, ['metric', 'value'])
    
    print()
    print("=" * 80)
    print("Analysis Complete!")
    print("=" * 80)
    print()
    print(f"Total Shipments Analyzed: {len(detailed_rows)}")
    print(f"Average Transit Time: {safe_mean(transit_hours):.2f} hours")
    print(f"Anomalies Detected: {sum(1 for r in detailed_rows if r['is_anomaly'])}")
    print()
    print("Output files generated:")
    print("  - output/transit_performance_detailed.csv")
    print("  - output/transit_performance_summary.csv")
    print()
    print("=" * 80)


if __name__ == "__main__":
    main()
