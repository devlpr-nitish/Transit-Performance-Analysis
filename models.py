"""
Data models for Transit Performance Analysis
"""

from utils import parse_timestamp, classify_event, is_express_service, get_sla_threshold
from config import ANOMALY_THRESHOLDS


class ShipmentAnalyzer:
    """Analyzes a single shipment and calculates metrics."""
    
    def __init__(self, shipment_data):
        """
        Initialize analyzer with shipment data.
        
        Args:
            shipment_data: Raw shipment dictionary from JSON
        """
        self.shipment = shipment_data
        self.events = []
        self.metrics = {}
        
    def process_events(self):
        """Process and classify all events."""
        events_data = self.shipment.get('events', [])
        
        # Parse each event and extract relevant fields
        for e in events_data:
            ts = parse_timestamp(e.get('timestamp'))
            if ts:  # Only include events with valid timestamps
                self.events.append({
                    'timestamp': ts,
                    'type': e.get('eventType'),
                    'desc': e.get('eventDescription', ''),
                    'arrival': e.get('arrivalLocation', ''),
                    'city': e.get('address', {}).get('city'),
                    'state': e.get('address', {}).get('stateOrProvinceCode'),
                    'postal': e.get('address', {}).get('postalCode'),
                    'exception': e.get('statusExceptionCode')
                })
        
        # Sort events chronologically (important for transit time calculation)
        self.events.sort(key=lambda x: x['timestamp'])
        
    def calculate_time_metrics(self):
        """Calculate time-based metrics."""
        # Find pickup and delivery events
        pickup_events = [e for e in self.events if classify_event(e)['is_pickup']]
        delivery_events = [e for e in self.events if classify_event(e)['is_delivery']]
        
        pickup_time = pickup_events[0]['timestamp'] if pickup_events else None
        delivery_time = delivery_events[-1]['timestamp'] if delivery_events else None
        
        total_transit_hours = None
        if pickup_time and delivery_time:
            total_transit_hours = (delivery_time - pickup_time).total_seconds() / 3600
        
        return pickup_time, delivery_time, total_transit_hours
    
    def calculate_facility_metrics(self):
        """Calculate facility-related metrics."""
        # Unique facilities
        facilities = set()
        for e in self.events:
            if classify_event(e)['is_facility'] and e['city']:
                facilities.add((e['city'], e['state'], e['postal']))
        
        num_facilities = len(facilities)
        
        # Inter-facility transit time
        inter_facility_hours = 0
        for i in range(1, len(self.events)):
            if (classify_event(self.events[i])['is_facility'] and 
                classify_event(self.events[i-1])['is_facility']):
                delta = (self.events[i]['timestamp'] - self.events[i-1]['timestamp']).total_seconds() / 3600
                inter_facility_hours += max(delta, 0)
        
        return num_facilities, inter_facility_hours
    
    def detect_anomalies(self, total_transit_hours, num_facilities):
        """
        Detect anomalies in shipment data.
        
        Args:
            total_transit_hours: Total transit time
            num_facilities: Number of facilities visited
        
        Returns:
            List of anomaly reasons
        """
        anomaly_reasons = []
        
        # Check transit time
        if total_transit_hours:
            if total_transit_hours > ANOMALY_THRESHOLDS['max_transit_hours']:
                anomaly_reasons.append(f'Excessive transit: {total_transit_hours:.1f}h')
            elif total_transit_hours < ANOMALY_THRESHOLDS['min_transit_hours']:
                anomaly_reasons.append(f'Too short: {total_transit_hours:.1f}h')
        
        # Check facility count
        if num_facilities > ANOMALY_THRESHOLDS['max_facilities']:
            anomaly_reasons.append(f'Too many facilities: {num_facilities}')
        
        # Check for stuck shipments
        from collections import Counter
        location_counter = Counter(e['city'] for e in self.events if e['city'])
        for location, count in location_counter.items():
            if count > ANOMALY_THRESHOLDS['stuck_event_count']:
                anomaly_reasons.append(f'Stuck at {location}: {count} events')
        
        return anomaly_reasons
    
    def analyze(self):
        """
        Run complete analysis and return metrics dictionary.
        
        Returns:
            Dictionary with all calculated metrics
        """
        if not self.events:
            return None
        
        # Basic info
        tracking = self.shipment.get('trackingNumber')
        service = self.shipment.get('service', {})
        service_type = service.get('type')
        carrier = self.shipment.get('carrierCode')
        
        # Package details
        pkg_weight = self.shipment.get('packageWeight', {})
        weight_kg = pkg_weight.get('value') if pkg_weight.get('units') == 'KG' else None
        packaging = self.shipment.get('packaging', {}).get('type')
        
        # Locations
        origin = self.shipment.get('shipperAddress', {})
        dest = self.shipment.get('destinationAddress', {})
        
        # Calculate metrics
        pickup_time, delivery_time, total_transit_hours = self.calculate_time_metrics()
        num_facilities, inter_facility_hours = self.calculate_facility_metrics()
        
        # Event counts
        in_transit_count = sum(1 for e in self.events if classify_event(e)['is_in_transit'])
        ofd_events = [e for e in self.events if classify_event(e)['is_out_for_delivery']]
        has_exceptions = any(e['exception'] for e in self.events)
        
        # Average hours per facility
        avg_hours_per_facility = None
        if total_transit_hours and num_facilities > 0:
            avg_hours_per_facility = total_transit_hours / num_facilities
        
        # SLA metrics
        is_express = is_express_service(service_type)
        sla_threshold = get_sla_threshold(service_type)
        sla_compliant = None
        sla_variance = None
        
        if total_transit_hours and sla_threshold:
            sla_compliant = total_transit_hours <= sla_threshold
            sla_variance = total_transit_hours - sla_threshold
        
        # Anomaly detection
        anomaly_reasons = self.detect_anomalies(total_transit_hours, num_facilities)
        
        # Data quality
        missing_fields = []
        if not pickup_time:
            missing_fields.append('pickup_time')
        if not delivery_time:
            missing_fields.append('delivery_time')
        if not service_type:
            missing_fields.append('service_type')
        
        data_quality_score = 1.0 - (len(missing_fields) * 0.1)
        
        return {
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
            'delivery_location_type': self.shipment.get('deliveryLocationType'),
            'num_out_for_delivery_attempts': len(ofd_events),
            'first_attempt_delivery': len(ofd_events) == 1,
            'delivery_signature': self.shipment.get('deliverySignatureName'),
            'total_events_count': len(self.events),
            'unique_event_types': len(set(e['type'] for e in self.events if e['type'])),
            'has_exceptions': has_exceptions,
            'is_anomaly': len(anomaly_reasons) > 0,
            'anomaly_reasons': '; '.join(anomaly_reasons) if anomaly_reasons else None,
            'data_quality_score': round(data_quality_score, 2),
            'missing_fields': '; '.join(missing_fields) if missing_fields else None
        }
