// Global variables
let detailedData = [];
let summaryData = [];
let currentPage = 1;
const rowsPerPage = 20;
let sortColumn = -1;
let sortAscending = true;

// Load data when page loads
document.addEventListener('DOMContentLoaded', function() {
    loadData();
    document.getElementById('lastUpdated').textContent = new Date().toLocaleString();
});

// Load CSV data
async function loadData() {
    try {
        // Load detailed data
        const detailedResponse = await fetch('output/transit_performance_detailed.csv');
        const detailedText = await detailedResponse.text();
        detailedData = parseCSV(detailedText);
        
        // Load summary data
        const summaryResponse = await fetch('output/transit_performance_summary.csv');
        const summaryText = await summaryResponse.text();
        summaryData = parseCSV(summaryText);
        
        // Populate tables
        populateSummaryCards();
        populateSummaryTable();
        populateDetailedTable();
    } catch (error) {
        console.error('Error loading data:', error);
        alert('Error loading data. Make sure CSV files exist in output/ directory.');
    }
}

// Parse CSV to array of objects
function parseCSV(text) {
    const lines = text.trim().split('\n');
    const headers = lines[0].split(',');
    const data = [];
    
    for (let i = 1; i < lines.length; i++) {
        const values = lines[i].split(',');
        const row = {};
        headers.forEach((header, index) => {
            row[header] = values[index] || '';
        });
        data.push(row);
    }
    
    return data;
}

// Populate summary cards
function populateSummaryCards() {
    const totalShipments = getSummaryValue('total_shipments_analyzed');
    const avgTransit = getSummaryValue('avg_transit_hours');
    const slaCompliance = getSummaryValue('pct_sla_compliant');
    const anomalies = getSummaryValue('num_anomalies_detected');
    
    document.getElementById('totalShipments').textContent = totalShipments || '0';
    document.getElementById('avgTransit').textContent = avgTransit ? `${parseFloat(avgTransit).toFixed(1)}h` : '-';
    document.getElementById('slaCompliance').textContent = slaCompliance ? `${parseFloat(slaCompliance).toFixed(1)}%` : '-';
    document.getElementById('anomalies').textContent = anomalies || '0';
}

// Get value from summary data
function getSummaryValue(metric) {
    const row = summaryData.find(r => r.metric === metric);
    return row ? row.value : null;
}

// Populate summary table
function populateSummaryTable() {
    const tbody = document.getElementById('summaryTableBody');
    tbody.innerHTML = '';
    
    summaryData.forEach(row => {
        const tr = document.createElement('tr');
        
        // Format metric name
        const metricName = row.metric.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
        
        // Format value
        let value = row.value;
        if (row.metric.includes('pct_')) {
            value = `${parseFloat(value).toFixed(2)}%`;
        } else if (row.metric.includes('hours')) {
            value = `${parseFloat(value).toFixed(2)} hours`;
        }
        
        tr.innerHTML = `
            <td><strong>${metricName}</strong></td>
            <td>${value}</td>
        `;
        tbody.appendChild(tr);
    });
}

// Populate detailed table
function populateDetailedTable() {
    const tbody = document.getElementById('detailedTableBody');
    tbody.innerHTML = '';
    
    // Get filtered data
    const filteredData = getFilteredData();
    
    // Calculate pagination
    const startIndex = (currentPage - 1) * rowsPerPage;
    const endIndex = startIndex + rowsPerPage;
    const pageData = filteredData.slice(startIndex, endIndex);
    
    // Populate rows
    pageData.forEach(row => {
        const tr = document.createElement('tr');
        
        // SLA badge
        const slaStatus = row.sla_compliant === 'True' || row.sla_compliant === 'true';
        const slaBadge = slaStatus 
            ? '<span class="badge badge-success">✓ Compliant</span>'
            : '<span class="badge badge-danger">✗ Non-Compliant</span>';
        
        // Anomaly badge
        const isAnomaly = row.is_anomaly === 'True' || row.is_anomaly === 'true';
        const anomalyBadge = isAnomaly
            ? '<span class="badge badge-warning">⚠ Anomaly</span>'
            : '<span class="badge badge-success">Normal</span>';
        
        tr.innerHTML = `
            <td>${row.tracking_number || '-'}</td>
            <td>${row.service_type || '-'}</td>
            <td>${row.total_transit_hours ? parseFloat(row.total_transit_hours).toFixed(1) : '-'}</td>
            <td>${row.num_facilities_visited || '0'}</td>
            <td>${slaBadge}</td>
            <td>${anomalyBadge}</td>
            <td>${row.origin_city || '-'}, ${row.origin_state || '-'}</td>
            <td>${row.destination_city || '-'}, ${row.destination_state || '-'}</td>
        `;
        tbody.appendChild(tr);
    });
    
    // Update pagination info
    const totalPages = Math.ceil(filteredData.length / rowsPerPage);
    document.getElementById('pageInfo').textContent = `Page ${currentPage} of ${totalPages}`;
}

// Get filtered data
function getFilteredData() {
    let filtered = [...detailedData];
    
    // Search filter
    const searchTerm = document.getElementById('searchBox').value.toLowerCase();
    if (searchTerm) {
        filtered = filtered.filter(row => 
            (row.tracking_number || '').toLowerCase().includes(searchTerm)
        );
    }
    
    // SLA filter
    const slaFilter = document.getElementById('filterSLA').value;
    if (slaFilter) {
        filtered = filtered.filter(row => {
            const slaStatus = row.sla_compliant === 'True' || row.sla_compliant === 'true';
            return slaFilter === 'true' ? slaStatus : !slaStatus;
        });
    }
    
    // Anomaly filter
    const anomalyFilter = document.getElementById('filterAnomaly').value;
    if (anomalyFilter) {
        filtered = filtered.filter(row => {
            const isAnomaly = row.is_anomaly === 'True' || row.is_anomaly === 'true';
            return anomalyFilter === 'true' ? isAnomaly : !isAnomaly;
        });
    }
    
    return filtered;
}

// Filter table
function filterTable() {
    currentPage = 1;
    populateDetailedTable();
}

// Sort table
function sortTable(columnIndex) {
    const columns = ['tracking_number', 'service_type', 'total_transit_hours', 'num_facilities_visited', 'sla_compliant', 'is_anomaly'];
    const column = columns[columnIndex];
    
    if (sortColumn === columnIndex) {
        sortAscending = !sortAscending;
    } else {
        sortColumn = columnIndex;
        sortAscending = true;
    }
    
    detailedData.sort((a, b) => {
        let aVal = a[column] || '';
        let bVal = b[column] || '';
        
        // Convert to numbers if numeric
        if (column === 'total_transit_hours' || column === 'num_facilities_visited') {
            aVal = parseFloat(aVal) || 0;
            bVal = parseFloat(bVal) || 0;
        }
        
        if (aVal < bVal) return sortAscending ? -1 : 1;
        if (aVal > bVal) return sortAscending ? 1 : -1;
        return 0;
    });
    
    populateDetailedTable();
}

// Pagination
function nextPage() {
    const totalPages = Math.ceil(getFilteredData().length / rowsPerPage);
    if (currentPage < totalPages) {
        currentPage++;
        populateDetailedTable();
    }
}

function previousPage() {
    if (currentPage > 1) {
        currentPage--;
        populateDetailedTable();
    }
}

// Tab switching
function showTab(tabName) {
    // Hide all tabs
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.remove('active');
    });
    
    // Remove active class from all buttons
    document.querySelectorAll('.tab-button').forEach(btn => {
        btn.classList.remove('active');
    });
    
    // Show selected tab
    if (tabName === 'summary') {
        document.getElementById('summaryTab').classList.add('active');
        document.querySelectorAll('.tab-button')[0].classList.add('active');
    } else {
        document.getElementById('detailedTab').classList.add('active');
        document.querySelectorAll('.tab-button')[1].classList.add('active');
    }
}
