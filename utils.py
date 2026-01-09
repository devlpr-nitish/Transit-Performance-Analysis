"""
Utility functions for Transit Performance Analysis
"""

from datetime import datetime, timezone, timedelta
from config import IST_OFFSET_HOURS, IST_OFFSET_MINUTES, EXPRESS_KEYWORDS, ECONOMY_KEYWORDS, SLA_THRESHOLDS


# Timezone
IST = timezone(timedelta(hours=IST_OFFSET_HOURS, minutes=IST_OFFSET_MINUTES))


def parse_timestamp(ts):
    """
    Parse timestamp from MongoDB or ISO format.
    
    Args:
        ts: Timestamp in various formats (dict with $numberLong, ISO string, or None)
    
    Returns:
        datetime object in IST timezone or None
    """
    if ts is None:
        return None
    
    try:
        # Handle MongoDB $numberLong format
        if isinstance(ts, dict) and "$numberLong" in ts:
            return datetime.fromtimestamp(
                int(ts["$numberLong"]) / 1000, 
                tz=timezone.utc
            ).astimezone(IST)
        
        # Handle ISO string format
        if isinstance(ts, str):
            dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
            return dt.astimezone(IST)
    except:
        pass
    
    return None


def is_express_service(service_type):
    """
    Check if service type is express.
    
    Args:
        service_type: Service type string
    
    Returns:
        Boolean indicating if service is express
    """
    if not service_type:
        return False
    service_upper = service_type.upper()
    return any(kw in service_upper for kw in EXPRESS_KEYWORDS)


def get_sla_threshold(service_type):
    """
    Get SLA threshold hours for a service type.
    
    Args:
        service_type: Service type string
    
    Returns:
        SLA threshold in hours
    """
    if not service_type:
        return SLA_THRESHOLDS['standard']
    
    service_upper = service_type.upper()
    
    # Check for express service
    if is_express_service(service_type):
        return SLA_THRESHOLDS['express']
    
    # Check for economy service
    if any(kw in service_upper for kw in ECONOMY_KEYWORDS):
        return SLA_THRESHOLDS['economy']
    
    return SLA_THRESHOLDS['standard']


def classify_event(event):
    """
    Classify event into various categories.
    
    Args:
        event: Event dictionary
    
    Returns:
        Dictionary with classification flags
    """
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
    """
    Calculate percentile manually.
    
    Args:
        values: List of numeric values
        percentile: Percentile to calculate (0-100)
    
    Returns:
        Percentile value or None
    """
    if not values:
        return None
    sorted_values = sorted(values)
    index = int(len(sorted_values) * percentile / 100)
    return sorted_values[min(index, len(sorted_values) - 1)]


def safe_mean(values):
    """Calculate mean, handling empty lists."""
    return sum(values) / len(values) if values else 0


def safe_median(values):
    """Calculate median, handling empty lists."""
    if not values:
        return 0
    sorted_vals = sorted(values)
    n = len(sorted_vals)
    if n % 2 == 0:
        return (sorted_vals[n//2-1] + sorted_vals[n//2]) / 2
    return sorted_vals[n//2]


def safe_std(values):
    """Calculate standard deviation, handling empty lists."""
    if not values:
        return 0
    mean = safe_mean(values)
    variance = sum((x - mean) ** 2 for x in values) / len(values)
    return variance ** 0.5


def write_csv(filename, rows, headers):
    """
    Write CSV file manually.
    
    Args:
        filename: Output filename
        rows: List of dictionaries
        headers: List of column headers
    """
    with open(filename, 'w') as f:
        f.write(','.join(headers) + '\n')
        for row in rows:
            values = [str(row.get(h, '')) for h in headers]
            f.write(','.join(values) + '\n')
