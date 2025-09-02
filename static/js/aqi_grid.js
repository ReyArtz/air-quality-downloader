// aqi_grid.js - AQI Grid Visualization JavaScript

// Global variables
let currentGridData = null;
let currentDevice = null;

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    loadDevices();
    setupEventListeners();
});

// Load saved devices
async function loadDevices() {
    try {
        const response = await fetch('/api/devices');
        const devices = await response.json();
        
        const deviceSelect = document.getElementById('deviceSelect');
        deviceSelect.innerHTML = '<option value="">Select a device...</option>';
        
        if (devices && devices.length > 0) {
            devices.forEach(device => {
                const option = document.createElement('option');
                option.value = device.mac;
                option.textContent = `${device.name} (${device.mac})`;
                deviceSelect.appendChild(option);
            });
        } else {
            deviceSelect.innerHTML = '<option value="">No devices available</option>';
        }
    } catch (error) {
        console.error('Error loading devices:', error);
        const deviceSelect = document.getElementById('deviceSelect');
        deviceSelect.innerHTML = '<option value="">Error loading devices</option>';
    }
}

// Setup event listeners
function setupEventListeners() {
    // Device selection change
    document.getElementById('deviceSelect').addEventListener('change', function() {
        currentDevice = this.value;
        if (!currentDevice) {
            clearGrid();
        }
    });

    // Tooltip handling
    document.addEventListener('mousemove', function(e) {
        const tooltip = document.getElementById('tooltip');
        if (tooltip.classList.contains('show')) {
            tooltip.style.left = e.pageX + 10 + 'px';
            tooltip.style.top = e.pageY + 10 + 'px';
        }
    });
}

// Load grid data
async function loadGridData() {
    const deviceSelect = document.getElementById('deviceSelect');
    const mac = deviceSelect.value;
    
    if (!mac) {
        alert('Please select a device first');
        return;
    }
    
    showLoading(true);
    
    try {
        const formData = new FormData();
        formData.append('mac', mac);
        
        const response = await fetch('/api/aqi/weekly_grid', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.success && result.data) {
            currentGridData = result.data;
            displayGrid(result.data);
            updateStatistics(result.data.statistics);
            
            // Load comparison data
            loadComparisonData(mac);
        } else {
            showError(result.error || 'Failed to load grid data');
        }
    } catch (error) {
        console.error('Error loading grid data:', error);
        showError('Network error occurred while loading data');
    } finally {
        showLoading(false);
    }
}

// Display the grid
function displayGrid(data) {
    const gridContent = document.getElementById('gridContent');
    
    if (!data || !data.grid) {
        gridContent.innerHTML = '<div class="error-message">No data available for this device</div>';
        return;
    }
    
    let html = '<table class="aqi-grid-table">';
    
    // Header row with days
    html += '<thead><tr>';
    html += '<th class="hour-header">Hour</th>';
    data.days.forEach(day => {
        html += `<th>${day}</th>`;
    });
    html += '</tr></thead>';
    
    // Data rows with hours
    html += '<tbody>';
    data.hours.forEach(hour => {
        html += '<tr>';
        html += `<td class="hour-header">${formatHour(hour)}</td>`;
        
        data.days.forEach((day, dayIndex) => {
            const value = data.grid[hour][dayIndex];
            const color = data.colors[hour][dayIndex];
            const category = data.categories[hour][dayIndex];
            const timestamp = data.timestamps[hour][dayIndex];
            
            html += createCell(value, color, category, timestamp, day, hour);
        });
        
        html += '</tr>';
    });
    html += '</tbody>';
    html += '</table>';
    
    gridContent.innerHTML = html;
    
    // Add cell event listeners
    addCellEventListeners();
}

// Create a grid cell
function createCell(value, color, category, timestamp, day, hour) {
    const cellClass = value !== null ? 'aqi-cell' : 'aqi-cell no-data';
    const displayValue = value !== null ? value : '—';
    const cellStyle = `background-color: ${color};`;
    
    let cellContent = `<div class="aqi-value">${displayValue}</div>`;
    if (value !== null && category !== 'No Data') {
        cellContent += `<div class="aqi-category">${category}</div>`;
    }
    
    return `<td class="${cellClass}" 
                style="${cellStyle}"
                data-value="${value}"
                data-category="${category}"
                data-timestamp="${timestamp || ''}"
                data-day="${day}"
                data-hour="${hour}">
                ${cellContent}
            </td>`;
}

// Add event listeners to cells
function addCellEventListeners() {
    const cells = document.querySelectorAll('.aqi-cell');
    const tooltip = document.getElementById('tooltip');
    
    cells.forEach(cell => {
        cell.addEventListener('mouseenter', function() {
            const value = this.dataset.value;
            const category = this.dataset.category;
            const day = this.dataset.day;
            const hour = this.dataset.hour;
            const timestamp = this.dataset.timestamp;
            
            if (value !== 'null' && value !== null) {
                let tooltipContent = `<strong>${day}, ${formatHour(hour)}</strong><br>`;
                tooltipContent += `AQI: ${value}<br>`;
                tooltipContent += `Category: ${category}`;
                
                if (timestamp && timestamp !== 'null') {
                    const date = new Date(timestamp);
                    tooltipContent += `<br>Date: ${date.toLocaleDateString()}`;
                }
                
                tooltip.innerHTML = tooltipContent;
                tooltip.classList.add('show');
            }
        });
        
        cell.addEventListener('mouseleave', function() {
            tooltip.classList.remove('show');
        });
        
        cell.addEventListener('click', function() {
            const value = this.dataset.value;
            if (value !== 'null' && value !== null) {
                showCellDetails(this.dataset);
            }
        });
    });
}

// Format hour display
function formatHour(hour) {
    if (hour === 0) return '12 AM';
    if (hour === 12) return '12 PM';
    if (hour < 12) return `${hour} AM`;
    return `${hour - 12} PM`;
}

// Update statistics display
function updateStatistics(stats) {
    if (!stats) {
        document.getElementById('statAvg').textContent = '—';
        document.getElementById('statMin').textContent = '—';
        document.getElementById('statMax').textContent = '—';
        return;
    }
    
    document.getElementById('statAvg').textContent = stats.average !== null ? stats.average : '—';
    document.getElementById('statMin').textContent = stats.min !== null ? stats.min : '—';
    document.getElementById('statMax').textContent = stats.max !== null ? stats.max : '—';
    
    // Apply color to stats based on values
    if (stats.average !== null) {
        document.getElementById('statAvg').style.color = getAQIColor(stats.average);
    }
    if (stats.min !== null) {
        document.getElementById('statMin').style.color = getAQIColor(stats.min);
    }
    if (stats.max !== null) {
        document.getElementById('statMax').style.color = getAQIColor(stats.max);
    }
}

// Get AQI color
function getAQIColor(value) {
    if (value <= 50) return '#00e400';
    if (value <= 100) return '#cccc00';
    if (value <= 150) return '#ff7e00';
    if (value <= 200) return '#ff0000';
    if (value <= 300) return '#8f3f97';
    return '#7e0023';
}

// Load comparison data
async function loadComparisonData(mac) {
    try {
        const formData = new FormData();
        formData.append('mac', mac);
        formData.append('days', '7');
        
        const response = await fetch('/api/aqi/daily_comparison', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.success && result.data) {
            displayComparisonChart(result.data);
        }
    } catch (error) {
        console.error('Error loading comparison data:', error);
    }
}

// Display comparison chart
function displayComparisonChart(data) {
    const chartContainer = document.getElementById('comparisonChart');
    const barsContainer = document.getElementById('dailyBars');
    
    if (!data || !data.daily_averages || data.daily_averages.length === 0) {
        chartContainer.style.display = 'none';
        return;
    }
    
    chartContainer.style.display = 'block';
    
    // Find max value for scaling
    const maxValue = Math.max(...data.daily_averages);
    
    // Create bars
    let html = '';
    data.dates.forEach((date, index) => {
        const value = data.daily_averages[index];
        const height = (value / maxValue) * 180; // Max height 180px
        const color = getAQIColor(value);
        
        html += `
            <div class="day-bar">
                <div class="bar" style="height: ${height}px; background: ${color};">
                    <span class="bar-value">${value}</span>
                </div>
                <div class="bar-label">${formatDate(date)}</div>
            </div>
        `;
    });
    
    barsContainer.innerHTML = html;
}

// Format date for display
function formatDate(dateStr) {
    const date = new Date(dateStr);
    const month = date.toLocaleDateString('en', { month: 'short' });
    const day = date.getDate();
    return `${month} ${day}`;
}

// Show cell details
function showCellDetails(data) {
    const details = `
        Day: ${data.day}
        Hour: ${formatHour(parseInt(data.hour))}
        AQI Value: ${data.value}
        Category: ${data.category}
        ${data.timestamp && data.timestamp !== 'null' ? `\nTimestamp: ${new Date(data.timestamp).toLocaleString()}` : ''}
    `;
    
    console.log('Cell Details:', details);
}

// Export data
async function exportData(format) {
    if (!currentDevice) {
        alert('Please select a device and load data first');
        return;
    }
    
    if (!currentGridData) {
        alert('Please load grid data first');
        return;
    }
    
    showLoading(true, `Exporting as ${format.toUpperCase()}...`);
    
    try {
        const formData = new FormData();
        formData.append('mac', currentDevice);
        formData.append('format', format);
        
        const response = await fetch('/api/aqi/export', {
            method: 'POST',
            body: formData
        });
        
        if (response.ok) {
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            
            const date = new Date().toISOString().split('T')[0];
            const filename = `aqi_grid_${currentDevice}_${date}.${format}`;
            
            a.download = filename;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);
            
            showSuccess(`Data exported successfully as ${format.toUpperCase()}`);
        } else {
            const error = await response.json();
            showError(error.error || 'Failed to export data');
        }
    } catch (error) {
        console.error('Error exporting data:', error);
        showError('Network error occurred during export');
    } finally {
        showLoading(false);
    }
}

// Clear grid
function clearGrid() {
    document.getElementById('gridContent').innerHTML = `
        <div style="text-align: center; padding: 60px; color: #666;">
            <h3>Select a device and click "Load Grid Data" to visualize AQI patterns</h3>
            <p style="margin-top: 10px;">The grid will show hourly AQI values for the current week</p>
        </div>
    `;
    
    document.getElementById('statAvg').textContent = '—';
    document.getElementById('statMin').textContent = '—';
    document.getElementById('statMax').textContent = '—';
    
    document.getElementById('comparisonChart').style.display = 'none';
    
    currentGridData = null;
}

// Show loading overlay
function showLoading(show, message = 'Loading AQI data...') {
    const overlay = document.getElementById('loadingOverlay');
    const loadingText = overlay.querySelector('.loading-text');
    
    loadingText.textContent = message;
    
    if (show) {
        overlay.classList.add('show');
    } else {
        overlay.classList.remove('show');
    }
}

// Show error message
function showError(message) {
    const gridContent = document.getElementById('gridContent');
    gridContent.innerHTML = `<div class="error-message">❌ ${message}</div>`;
}

// Show success message
function showSuccess(message) {
    // Create temporary success message
    const successDiv = document.createElement('div');
    successDiv.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: #d4edda;
        color: #155724;
        padding: 15px 20px;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        z-index: 2000;
        font-weight: 500;
        border: 1px solid #c3e6cb;
    `;
    successDiv.textContent = `✅ ${message}`;
    
    document.body.appendChild(successDiv);
    
    setTimeout(() => {
        successDiv.remove();
    }, 3000);
}

// Keyboard shortcuts
document.addEventListener('keydown', function(e) {
    if (e.ctrlKey && e.key === 'r') {
        e.preventDefault();
        loadGridData();
    } else if (e.ctrlKey && e.key === 'e') {
        e.preventDefault();
        exportData('csv');
    }
});