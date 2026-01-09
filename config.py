"""
Configuration settings for Transit Performance Analysis
"""

# Timezone Configuration
IST_OFFSET_HOURS = 5
IST_OFFSET_MINUTES = 30

# SLA Thresholds (in hours)
SLA_THRESHOLDS = {
    'express': 24,
    'priority': 48,
    'standard': 72,
    'economy': 96
}

# Service Classification Keywords
EXPRESS_KEYWORDS = ['EXPRESS', 'PRIORITY', 'OVERNIGHT', 'NEXT_DAY']
ECONOMY_KEYWORDS = ['SAVER', 'ECONOMY', 'GROUND', 'STANDARD']

# Anomaly Detection Thresholds
ANOMALY_THRESHOLDS = {
    'max_transit_hours': 240,  # 10 days
    'min_transit_hours': 0.5,   # 30 minutes
    'max_facilities': 10,
    'stuck_event_count': 5      # Events at same location
}

# File Paths
INPUT_FILE = 'data/tracking_data.json'
OUTPUT_DIR = 'output'
DETAILED_CSV = 'output/transit_performance_detailed.csv'
SUMMARY_CSV = 'output/transit_performance_summary.csv'

# Analysis Settings
PERCENTILES = [50, 75, 90, 95, 99]