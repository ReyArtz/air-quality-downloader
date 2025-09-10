# Air Quality Monitoring System 🌬️

A comprehensive web application for monitoring and analyzing air quality data from multiple devices and sources. Built with Flask and designed for easy device management, data visualization, and real-time monitoring.

## Features

### 📊 Data Management
- **Device Discovery**: Browse and add from 100+ available monitoring devices
- **Data Export**: Download air quality data in CSV format
- **Time Range Analysis**: Filter data by date ranges and specific hours
- **Real-time Preview**: View data before downloading

### 📈 Visualization
- **Weekly AQI Grid**: 24x7 heatmap showing air quality patterns
- **24-Hour Trends**: Real-time charts with hourly AQI monitoring
- **Interactive Maps**: Geographic visualization of all monitoring stations
- **Color-coded Categories**: Easy-to-understand AQI level indicators

### 🔧 Device Management
- **Auto-discovery**: Find all devices connected to the monitoring network
- **Device Testing**: Verify device connectivity and data availability
- **Saved Devices**: Manage your personal list of monitored devices
- **Bulk Operations**: Add multiple devices at once

## Quick Start

### Prerequisites
- Python 3.7+
- Flask
- pandas
- requests

### Installation

1. **Clone or download the project**
```bash
git clone <your-repository>
cd air-quality-monitoring
```

2. **Install dependencies**
```bash
pip install flask pandas requests
```

3. **Run the application**
```bash
python app.py
```

4. **Open your browser**
```
http://localhost:5000
```

## Project Structure

```
air-quality-monitoring/
├── app.py                          # Main application entry point
├── config.py                       # Configuration settings
├── saved_devices.json              # Local device storage (auto-created)
├── api/
│   ├── air_quality_api.py         # API client for data fetching
│   └── aqi_visualization.py       # Visualization processing
├── routes/
│   ├── main_routes.py             # Page routes
│   ├── device_routes.py           # Device management API
│   ├── data_routes.py             # Data export/preview API
│   └── visualization_routes.py    # Chart and grid data API
├── utils/
│   └── data_utils.py              # Helper functions
├── templates/
│   ├── index.html                 # Main data downloader page
│   ├── devices.html               # Device management page
│   ├── visualization.html         # AQI grid visualization
│   └── map.html                   # Interactive map
└── static/
    └── js/
        ├── app.js                 # Main page functionality
        └── aqi_grid.js            # Visualization scripts
```

## Usage Guide

### 1. Adding Your First Device

1. Go to the main page (`/`)
2. Enter a device MAC address (format: `aa:bb:cc:dd:ee:ff`)
3. Click "Test" to verify the device works
4. Click "Save" to add it to your list


### 2. Downloading Data

1. Select a saved device from the dropdown
2. Choose data type:
   - **Latest**: Most recent reading
   - **Time Range**: Historical data with date/hour filters
3. Click "Preview Data" to see what will be downloaded
4. Click "Download CSV" to save the file

### 3. Visualizing Data

**Weekly Grid View:**
1. Go to "Grid Visualization" (`/visualization`)
2. Select a device and click "Load Grid Data"
3. View 24x7 AQI heatmap for the current week

**Interactive Map:**
1. Visit "Interactive Map" (`/map`)
2. See all your devices on a geographic map
3. Click markers for detailed device information


## Understanding AQI Levels

| AQI Range | Level | Color | Health Impact |
|-----------|-------|-------|---------------|
| 0-50 | Good | Green | Air quality is satisfactory |
| 51-100 | Moderate | Yellow | Acceptable for most people |
| 101-150 | Unhealthy for Sensitive Groups | Orange | Sensitive individuals may experience problems |
| 151-200 | Unhealthy | Red | Everyone may experience health effects |
| 201-300 | Very Unhealthy | Purple | Health alert for everyone |
| 301+ | Hazardous | Maroon | Emergency conditions |

## Supported Pollutants

- **PM2.5** - Fine particulate matter
- **PM10** - Inhalable particulate matter  
- **CO** - Carbon monoxide
- **NO2** - Nitrogen dioxide
- **SO2** - Sulfur dioxide
- **O3** - Ground-level ozone


### Environment Variables
- `PORT` - Server port (default: 5000)
- `FLASK_ENV` - Set to `development` for debug mode



---

**Need Help?** Check the device management page to discover available monitoring stations, or use the visualization tools to explore air quality patterns in your area.
