"""
Transit Performance Analysis - Main Script
==========================================

Analyzes courier shipment tracking data and generates performance reports.
"""

import json
from pathlib import Path
from collections import defaultdict

from config import INPUT_FILE, DETAILED_CSV, SUMMARY_CSV, OUTPUT_DIR, PERCENTILES
from models import ShipmentAnalyzer
from utils import calculate_percentile, safe_mean, safe_median, safe_std, write_csv


def load_shipments(file_path):
    """
    Load shipments from JSON file.
    
    Args:
        file_path: Path to JSON file
    
    Returns:
        List of shipment dictionaries
    """
    print(f"Loading data from {file_path}...")
    
    # Read the JSON file
    with open(file_path, 'r') as f:
        raw_data = json.load(f)
    
    # Extract all shipments from trackDetails
    shipments = []
    for record in raw_data:
        shipments.extend(record.get('trackDetails', []))
    
    print(f"Loaded {len(shipments)} shipments")
    return shipments


def analyze_shipments(shipments):
    """
    Analyze all shipments and return detailed metrics.
    
    Args:
        shipments: List of shipment dictionaries
    
    Returns:
        Tuple of (detailed_rows, transit_hours, facilities, hours_per_fac, service_groups, carrier_groups)
    """
    print(f"Processing {len(shipments)} shipments...")
    
    detailed_rows = []
    all_transit_hours = []
    all_facilities = []
    all_hours_per_facility = []
    service_groups = defaultdict(list)
    carrier_groups = defaultdict(list)
    
    for shipment in shipments:
        # Create analyzer for this shipment
        analyzer = ShipmentAnalyzer(shipment)
        analyzer.process_events()
        
        # Skip shipments with no events (incomplete data)
        if not analyzer.events:
            continue
        
        # Run analysis and get all metrics
        metrics = analyzer.analyze()
        if not metrics:
            continue
        
        detailed_rows.append(metrics)
        
        # Collect for summary statistics
        if metrics['total_transit_hours']:
            all_transit_hours.append(metrics['total_transit_hours'])
            
            if metrics['service_type']:
                service_groups[metrics['service_type']].append(metrics['total_transit_hours'])
            
            if metrics['carrier_code']:
                carrier_groups[metrics['carrier_code']].append(metrics['total_transit_hours'])
        
        all_facilities.append(metrics['num_facilities_visited'])
        
        if metrics['avg_hours_per_facility']:
            all_hours_per_facility.append(metrics['avg_hours_per_facility'])
    
    print(f"Processed {len(detailed_rows)} shipments")
    return detailed_rows, all_transit_hours, all_facilities, all_hours_per_facility, service_groups, carrier_groups


def generate_detailed_report(detailed_rows, output_file):
    """
    Generate detailed CSV report.
    
    Args:
        detailed_rows: List of metric dictionaries
        output_file: Output file path
    """
    print("Writing detailed CSV...")
    
    if not detailed_rows:
        print("No data to write")
        return
    
    headers = list(detailed_rows[0].keys())
    write_csv(output_file, detailed_rows, headers)
    print(f"Detailed report saved to {output_file}")


def generate_summary_report(detailed_rows, transit_hours, facilities, hours_per_fac, 
                           service_groups, carrier_groups, output_file):
    """
    Generate summary statistics CSV.
    
    Args:
        detailed_rows: List of metric dictionaries
        transit_hours: List of transit hours
        facilities: List of facility counts
        hours_per_fac: List of hours per facility
        service_groups: Dict of service type to transit hours
        carrier_groups: Dict of carrier to transit hours
        output_file: Output file path
    """
    print("Calculating summary statistics...")
    
    summary_rows = [
        {'metric': 'total_shipments_analyzed', 'value': len(detailed_rows)},
        {'metric': 'shipments_with_complete_data', 'value': len(transit_hours)},
        {'metric': 'avg_transit_hours', 'value': round(safe_mean(transit_hours), 2)},
        {'metric': 'median_transit_hours', 'value': round(safe_median(transit_hours), 2)},
        {'metric': 'std_dev_transit_hours', 'value': round(safe_std(transit_hours), 2)},
        {'metric': 'min_transit_hours', 'value': round(min(transit_hours), 2) if transit_hours else 0},
        {'metric': 'max_transit_hours', 'value': round(max(transit_hours), 2) if transit_hours else 0},
    ]
    
    # Add percentiles
    for p in PERCENTILES:
        summary_rows.append({
            'metric': f'p{p}_transit_hours',
            'value': round(calculate_percentile(transit_hours, p) or 0, 2)
        })
    
    # Facility metrics
    summary_rows.extend([
        {'metric': 'avg_facilities_per_shipment', 'value': round(safe_mean(facilities), 2)},
        {'metric': 'median_facilities_per_shipment', 'value': round(safe_median(facilities), 2)},
        {'metric': 'avg_hours_per_facility', 'value': round(safe_mean(hours_per_fac), 2)},
    ])
    
    # Delivery metrics
    first_attempt_count = sum(1 for r in detailed_rows if r['first_attempt_delivery'])
    sla_compliant_count = sum(1 for r in detailed_rows if r['sla_compliant'])
    sla_total = sum(1 for r in detailed_rows if r['sla_compliant'] is not None)
    
    summary_rows.extend([
        {'metric': 'pct_first_attempt_delivery', 
         'value': round(first_attempt_count / len(detailed_rows) * 100, 2) if detailed_rows else 0},
        {'metric': 'num_anomalies_detected', 
         'value': sum(1 for r in detailed_rows if r['is_anomaly'])},
        {'metric': 'pct_sla_compliant', 
         'value': round(sla_compliant_count / sla_total * 100, 2) if sla_total > 0 else 0},
    ])
    
    # Service type breakdown
    for service, values in service_groups.items():
        summary_rows.append({
            'metric': f'avg_transit_hours_{service}',
            'value': round(safe_mean(values), 2)
        })
        summary_rows.append({
            'metric': f'count_shipments_{service}',
            'value': len(values)
        })
    
    # Carrier breakdown
    for carrier, values in carrier_groups.items():
        summary_rows.append({
            'metric': f'avg_transit_hours_{carrier}',
            'value': round(safe_mean(values), 2)
        })
        summary_rows.append({
            'metric': f'count_shipments_{carrier}',
            'value': len(values)
        })
    
    write_csv(output_file, summary_rows, ['metric', 'value'])
    print(f"Summary report saved to {output_file}")


def main():
    """Main entry point."""
    print("=" * 80)
    print("Transit Performance Analysis")
    print("=" * 80)
    print()
    
    # Create output directory
    Path(OUTPUT_DIR).mkdir(exist_ok=True)
    
    # Load and analyze
    shipments = load_shipments(INPUT_FILE)
    detailed_rows, transit_hours, facilities, hours_per_fac, service_groups, carrier_groups = analyze_shipments(shipments)
    
    # Generate reports
    generate_detailed_report(detailed_rows, DETAILED_CSV)
    generate_summary_report(detailed_rows, transit_hours, facilities, hours_per_fac, 
                           service_groups, carrier_groups, SUMMARY_CSV)
    
    # Print summary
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
    print(f"  - {DETAILED_CSV}")
    print(f"  - {SUMMARY_CSV}")
    print()
    print("=" * 80)


if __name__ == "__main__":
    main()
