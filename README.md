# Transit Performance Analysis

A Python-based analytics tool that processes FedEx shipment tracking data and generates performance reports with an interactive web dashboard.

## Quick Start

### 1. Run the Analysis
```bash
python3 main.py
```

This will:
- Process shipment tracking data from `data/tracking_data.json`
- Generate two CSV reports in `output/` directory
- Calculate 30+ metrics per shipment

### 2. View the Dashboard
```bash
python3 serve_dashboard.py
```

Then open your browser to: **http://localhost:8000/dashboard.html**

The dashboard shows:
- Summary statistics with key metrics
- Interactive tables with search, filter, and sort
- Beautiful visualizations of your data

---

## What It Does

**Input:** JSON tracking data from FedEx API  
**Output:** 
- Detailed CSV with shipment-level metrics
- Summary CSV with network statistics
- Interactive web dashboard

**Key Metrics:**
- Transit time (pickup to delivery)
- SLA compliance tracking
- Facility touchpoint analysis
- Anomaly detection
- Percentile analysis (P50-P99)

---

## Project Structure

```
SwiftAssignment/
├── main.py                    # Main analysis script
├── config.py                  # Configuration settings
├── utils.py                   # Helper functions
├── models.py                  # ShipmentAnalyzer class
├── serve_dashboard.py         # Dashboard server
├── dashboard.html             # Web dashboard
├── styles.css                 # Dashboard styling
├── script.js                  # Dashboard functionality
├── data/
│   └── tracking_data.json     # Input data
└── output/
    ├── transit_performance_detailed.csv
    └── transit_performance_summary.csv
```

---

## Features

### Analysis Engine
- **Modular Design** - Clean separation into config, utils, models, and main
- **No Dependencies** - Uses only Python standard library
- **Object-Oriented** - ShipmentAnalyzer class for consistent processing
- **Configurable** - Easy to adjust thresholds and settings

### Metrics Calculated
- Transit time (hours from pickup to delivery)
- Number of facilities visited
- SLA compliance (automatic threshold detection)
- Anomaly flags (excessive delays, stuck shipments)
- Data quality scores
- Service type and carrier breakdowns

### Web Dashboard
- **Summary Cards** - Key metrics at a glance
- **Interactive Tables** - Search, filter, sort capabilities
- **Two Views** - Summary statistics and detailed shipments
- **Responsive Design** - Works on desktop and mobile
- **Real-time Updates** - Reflects latest CSV data

---

## Usage Examples

### Run Analysis Only
```bash
python3 main.py
```

### View Results in Terminal
```bash
# View detailed data
head -10 output/transit_performance_detailed.csv

# View summary stats
cat output/transit_performance_summary.csv
```

### Start Dashboard
```bash
python3 serve_dashboard.py
# Opens browser automatically to http://localhost:8000/dashboard.html
```

### Customize Configuration
Edit `config.py` to change:
- SLA thresholds
- Anomaly detection parameters
- File paths
- Percentiles to calculate

---

## Dashboard Features

### Summary Tab
- Total shipments analyzed
- Average transit time
- SLA compliance percentage
- Anomalies detected
- Full metrics table

### Detailed Tab
- All shipments in sortable table
- **Search** by tracking number
- **Filter** by SLA status (compliant/non-compliant)
- **Filter** by anomaly status
- **Sort** by clicking column headers
- **Pagination** (20 rows per page)

---

## Code Architecture

### Modular Design

**`config.py`** - Configuration
- SLA thresholds for different service types
- Anomaly detection parameters
- File paths and settings

**`utils.py`** - Utilities
- Timestamp parsing (handles MongoDB and ISO formats)
- Event classification
- Statistical calculations
- CSV writing

**`models.py`** - Core Logic
- `ShipmentAnalyzer` class
- Event processing
- Metrics calculation
- Anomaly detection

**`main.py`** - Orchestration
- Load shipments from JSON
- Process each shipment
- Generate reports
- Display summary

---

## Requirements

- **Python:** 3.8 or higher
- **Browser:** Any modern browser (Chrome, Safari, Firefox, Edge)
- **No external dependencies** - Uses Python standard library only

---

## Troubleshooting

**Analysis fails:**
- Check that `data/tracking_data.json` exists
- Verify Python version: `python3 --version`

**Dashboard shows no data:**
- Run `python3 main.py` first to generate CSV files
- Make sure server is running: `python3 serve_dashboard.py`
- Check that CSV files exist in `output/` directory

**Server won't start:**
- Port 8000 might be in use
- Try a different port by editing `serve_dashboard.py`

---

## Sample Output

```
================================================================================
Transit Performance Analysis
================================================================================

Loading data from data/tracking_data.json...
Loaded 99 shipments
Processing 99 shipments...
Processed 99 shipments
Writing detailed CSV...
Detailed report saved to output/transit_performance_detailed.csv
Calculating summary statistics...
Summary report saved to output/transit_performance_summary.csv

================================================================================
Analysis Complete!
================================================================================

Total Shipments Analyzed: 99
Average Transit Time: 78.45 hours
Anomalies Detected: 5

Output files generated:
  - output/transit_performance_detailed.csv
  - output/transit_performance_summary.csv
```

---

## Key Design Decisions

**Why modular?** Easier to maintain, test, and extend.

**Why no dependencies?** Works immediately, no installation issues.

**Why OOP?** Consistent processing, reusable components.

**Why web dashboard?** Better data exploration than CSV files.

---

## Extending the Project

**Add new metrics:**
- Edit `models.py` - add calculation in `analyze()` method
- Metrics automatically appear in CSV output

**Change thresholds:**
- Edit `config.py` - adjust SLA or anomaly thresholds
- No code changes needed

**Customize dashboard:**
- Edit `styles.css` for different colors/layout
- Edit `script.js` for new filters or features

---

## Author

**Nitish Kumar**  
January 2026  
SWIFT Assignment - Transit Performance Analysis

---

## License

Created for educational purposes.

---

**Ready to analyze your transit data! 📦📊**
