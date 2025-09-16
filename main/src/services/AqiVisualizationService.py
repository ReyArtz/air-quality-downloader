# aqi_visualization.py
# AQI Grid Visualization Backend

from flask import Blueprint, jsonify, render_template
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
import json

aqi_bp = Blueprint('aqi', __name__)

class AqiVisualizationService:
    """Process AQI data for 24x7 grid visualization"""
    
    def __init__(self, api_client):
        self.api_client = api_client
        self.aqi_thresholds = {
            'good': {'max': 50, 'color': '#00e400', 'label': 'Good'},
            'moderate': {'max': 100, 'color': '#ffff00', 'label': 'Moderate'},
            'unhealthy_sensitive': {'max': 150, 'color': '#ff7e00', 'label': 'Unhealthy for Sensitive'},
            'unhealthy': {'max': 200, 'color': '#ff0000', 'label': 'Unhealthy'},
            'very_unhealthy': {'max': 300, 'color': '#8f3f97', 'label': 'Very Unhealthy'},
            'hazardous': {'max': float('inf'), 'color': '#7e0023', 'label': 'Hazardous'}
        }
    
    def get_aqi_color(self, aqi_value):
        """Get color based on AQI value"""
        if aqi_value is None or aqi_value < 0:
            return '#cccccc'  # Gray for no data
        
        for category, info in self.aqi_thresholds.items():
            if aqi_value <= info['max']:
                return info['color']
        
        return '#7e0023'  # Default to hazardous
    
    def get_aqi_category(self, aqi_value):
        """Get category name based on AQI value"""
        if aqi_value is None or aqi_value < 0:
            return 'No Data'
        
        for category, info in self.aqi_thresholds.items():
            if aqi_value <= info['max']:
                return info['label']
        
        return 'Hazardous'
    
    def generate_weekly_grid(self, mac_address):
        """Generate 24x7 grid data for the current week"""
        try:
            # Get current date and calculate week boundaries
            now = datetime.now()
            current_weekday = now.weekday()  # Monday is 0, Sunday is 6
            
            # Calculate start of the week (Monday)
            start_of_week = now - timedelta(days=current_weekday, hours=now.hour, minutes=now.minute, seconds=now.second, microseconds=now.microsecond)
            
            # Initialize grid structure (24 hours x 7 days)
            grid_data = {
                'hours': list(range(24)),
                'days': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'],
                'grid': [[None for _ in range(7)] for _ in range(24)],
                'colors': [[None for _ in range(7)] for _ in range(24)],
                'categories': [[None for _ in range(7)] for _ in range(24)],
                'timestamps': [[None for _ in range(7)] for _ in range(24)]
            }
            
            # Calculate how many hours to fetch (from start of week to now)
            hours_since_week_start = int((now - start_of_week).total_seconds() / 3600)
            hours_to_fetch = min(hours_since_week_start + 24, 168)  # Max 1 week
            
            # Fetch data using the 24h endpoint
            print(f"Fetching {hours_to_fetch} hours of data for weekly grid")
            hourly_data = self.api_client.get_hourly_data(mac_address, 0, 23)
            
            # Also try to get historical data for the full week
            end_date = now.strftime('%Y-%m-%d')
            start_date = start_of_week.strftime('%Y-%m-%d')
            
            date_range_data = self.api_client.get_date_range_data(
                mac_address, start_date, end_date, 0, 23
            )
            
            # Combine both data sources
            all_data = []
            if hourly_data:
                all_data.extend(hourly_data)
            if date_range_data:
                all_data.extend(date_range_data)
            
            # Process data into grid
            for item in all_data:
                if 'timestamp' in item and item['timestamp']:
                    try:
                        # Parse timestamp
                        if isinstance(item['timestamp'], str):
                            timestamp = datetime.fromisoformat(item['timestamp'].replace('Z', '+00:00').replace('+00:00', ''))
                        else:
                            timestamp = item['timestamp']
                        
                        # Check if this timestamp is within current week
                        if timestamp >= start_of_week and timestamp < start_of_week + timedelta(days=7):
                            hour = timestamp.hour
                            day_index = (timestamp - start_of_week).days
                            
                            # Get AQI value (try multiple fields)
                            aqi_value = None
                            for field in ['aqi', 'calculatedAqi', 'iaq', 'dustAqi']:
                                if field in item and item[field] is not None and item[field] >= 0:
                                    aqi_value = float(item[field])
                                    break
                            
                            if aqi_value is not None and 0 <= day_index < 7 and 0 <= hour < 24:
                                grid_data['grid'][hour][day_index] = round(aqi_value, 1)
                                grid_data['colors'][hour][day_index] = self.get_aqi_color(aqi_value)
                                grid_data['categories'][hour][day_index] = self.get_aqi_category(aqi_value)
                                grid_data['timestamps'][hour][day_index] = timestamp.isoformat()
                    
                    except Exception as e:
                        print(f"Error processing timestamp: {e}")
                        continue
            
            # Fill empty cells with gray color
            for hour in range(24):
                for day in range(7):
                    if grid_data['colors'][hour][day] is None:
                        grid_data['colors'][hour][day] = '#cccccc'
                        grid_data['categories'][hour][day] = 'No Data'
            
            # Add metadata
            grid_data['metadata'] = {
                'mac_address': mac_address,
                'week_start': start_of_week.isoformat(),
                'week_end': (start_of_week + timedelta(days=6, hours=23, minutes=59, seconds=59)).isoformat(),
                'generated_at': now.isoformat(),
                'total_readings': sum(1 for hour in range(24) for day in range(7) if grid_data['grid'][hour][day] is not None)
            }
            
            # Add statistics
            all_values = [grid_data['grid'][h][d] for h in range(24) for d in range(7) if grid_data['grid'][h][d] is not None]
            if all_values:
                grid_data['statistics'] = {
                    'average': round(np.mean(all_values), 1),
                    'min': round(min(all_values), 1),
                    'max': round(max(all_values), 1),
                    'median': round(np.median(all_values), 1)
                }
            else:
                grid_data['statistics'] = {
                    'average': None,
                    'min': None,
                    'max': None,
                    'median': None
                }
            
            return grid_data
            
        except Exception as e:
            print(f"Error generating weekly grid: {e}")
            return None
    
    def generate_daily_comparison(self, mac_address, days=7):
        """Generate comparison data for multiple days"""
        try:
            comparison_data = {
                'dates': [],
                'daily_averages': [],
                'daily_max': [],
                'daily_min': [],
                'hourly_data': {}
            }
            
            now = datetime.now()
            
            for day_offset in range(days):
                date = now - timedelta(days=day_offset)
                date_str = date.strftime('%Y-%m-%d')
                
                # Get data for this specific day
                day_data = self.api_client.get_date_range_data(
                    mac_address, date_str, date_str, 0, 23
                )
                
                if day_data:
                    # Extract AQI values
                    aqi_values = []
                    hourly_values = [None] * 24
                    
                    for item in day_data:
                        aqi_value = None
                        for field in ['aqi', 'calculatedAqi', 'iaq', 'dustAqi']:
                            if field in item and item[field] is not None and item[field] >= 0:
                                aqi_value = float(item[field])
                                break
                        
                        if aqi_value is not None:
                            aqi_values.append(aqi_value)
                            
                            # Try to get hour from item
                            if 'hour' in item:
                                hour = item['hour']
                            elif 'timestamp' in item:
                                try:
                                    ts = datetime.fromisoformat(item['timestamp'].replace('Z', '+00:00').replace('+00:00', ''))
                                    hour = ts.hour
                                except:
                                    continue
                            else:
                                continue
                            
                            if 0 <= hour < 24:
                                hourly_values[hour] = aqi_value
                    
                    if aqi_values:
                        comparison_data['dates'].append(date_str)
                        comparison_data['daily_averages'].append(round(np.mean(aqi_values), 1))
                        comparison_data['daily_max'].append(round(max(aqi_values), 1))
                        comparison_data['daily_min'].append(round(min(aqi_values), 1))
                        comparison_data['hourly_data'][date_str] = hourly_values
            
            return comparison_data
            
        except Exception as e:
            print(f"Error generating daily comparison: {e}")
            return None
    
    def export_grid_to_csv(self, grid_data):
        """Export grid data to CSV format"""
        if not grid_data or 'grid' not in grid_data:
            return None
        
        try:
            # Create DataFrame with hours as index and days as columns
            df = pd.DataFrame(
                grid_data['grid'],
                index=[f"{h:02d}:00" for h in grid_data['hours']],
                columns=grid_data['days']
            )
            
            # Add metadata as comments
            csv_string = f"# AQI Weekly Grid Data\n"
            csv_string += f"# MAC Address: {grid_data['metadata']['mac_address']}\n"
            csv_string += f"# Week: {grid_data['metadata']['week_start']} to {grid_data['metadata']['week_end']}\n"
            csv_string += f"# Generated: {grid_data['metadata']['generated_at']}\n"
            
            if grid_data['statistics']['average'] is not None:
                csv_string += f"# Average AQI: {grid_data['statistics']['average']}\n"
                csv_string += f"# Min AQI: {grid_data['statistics']['min']}\n"
                csv_string += f"# Max AQI: {grid_data['statistics']['max']}\n"
            
            csv_string += "\n" + df.to_csv()
            
            return csv_string
            
        except Exception as e:
            print(f"Error exporting to CSV: {e}")
            return None
    
    def export_grid_to_json(self, grid_data):
        """Export grid data to JSON format"""
        if not grid_data:
            return None
        
        try:
            # Create structured JSON
            export_data = {
                'metadata': grid_data['metadata'],
                'statistics': grid_data['statistics'],
                'legend': {
                    category: {
                        'label': info['label'],
                        'color': info['color'],
                        'range': f"{'0' if category == 'good' else list(self.aqi_thresholds.values())[i-1]['max']+1}-{info['max'] if info['max'] != float('inf') else '500+'}"
                    }
                    for i, (category, info) in enumerate(self.aqi_thresholds.items())
                },
                'data': []
            }
            
            # Structure data by day and hour
            for day_idx, day_name in enumerate(grid_data['days']):
                day_data = {
                    'day': day_name,
                    'hours': []
                }
                
                for hour_idx in range(24):
                    hour_data = {
                        'hour': f"{hour_idx:02d}:00",
                        'aqi': grid_data['grid'][hour_idx][day_idx],
                        'category': grid_data['categories'][hour_idx][day_idx],
                        'color': grid_data['colors'][hour_idx][day_idx]
                    }
                    
                    if grid_data['timestamps'][hour_idx][day_idx]:
                        hour_data['timestamp'] = grid_data['timestamps'][hour_idx][day_idx]
                    
                    day_data['hours'].append(hour_data)
                
                export_data['data'].append(day_data)
            
            return json.dumps(export_data, indent=2)
            
        except Exception as e:
            print(f"Error exporting to JSON: {e}")
            return None