from datetime import datetime, timedelta
import requests
import json
import os
from urllib.parse import quote

class AirQualityService:
    def __init__(self, base_url):
        self.base_url = base_url.rstrip('/')
        self.devices_file = 'saved_devices.json'
    
    
    def get_aqi_level(self, aqi_value):
        """Convert AQI numeric value to descriptive level"""
        if aqi_value is None or aqi_value < 0:
            return "No Data"
        elif aqi_value <= 50:
            return "Good"
        elif aqi_value <= 100:
            return "Moderate"
        elif aqi_value <= 150:
            return "Unhealthy for Sensitive Groups"
        elif aqi_value <= 200:
            return "Unhealthy"
        elif aqi_value <= 300:
            return "Very Unhealthy"
        else:
            return "Hazardous"
    
    def get_location_from_coords(self, lat, lng):
        """Get location name from coordinates using reverse geocoding"""
        try:
            if lat and lng and lat != 0 and lng != 0:
                # Try to get location from a free geocoding service
                url = f"https://api.bigdatacloud.net/data/reverse-geocode-client?latitude={lat}&longitude={lng}&localityLanguage=en"
                response = requests.get(url, timeout=5)
                
                if response.status_code == 200:
                    location_data = response.json()
                    
                    # Build location string from components
                    location_parts = []
                    
                    if 'locality' in location_data and location_data['locality']:
                        location_parts.append(location_data['locality'])
                    elif 'city' in location_data and location_data['city']:
                        location_parts.append(location_data['city'])
                    
                    if 'principalSubdivision' in location_data and location_data['principalSubdivision']:
                        location_parts.append(location_data['principalSubdivision'])
                    
                    if 'countryName' in location_data and location_data['countryName']:
                        location_parts.append(location_data['countryName'])
                    
                    if location_parts:
                        return ', '.join(location_parts)
                
            # Fallback to coordinates
            return f"Coordinates: {lat}, {lng}"
            
        except Exception as e:
            print(f"Error getting location from coords: {e}")
            return f"Coordinates: {lat}, {lng}"
    
    def get_device_coordinates(self, mac):
        """Get device coordinates from the latest data"""
        try:
            url = f"{self.base_url}/api/v1/data-intake/{quote(mac)}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, dict):
                    lat = data.get('lat') or data.get('latitude')
                    lng = data.get('lng') or data.get('longitude') 
                    
                    if lat and lng:
                        return float(lat), float(lng)
            
            # Fallback coordinates for Timișoara area if device doesn't provide them
            return 45.7613, 21.2513
            
        except Exception as e:
            print(f"Error getting device coordinates: {e}")
            return 45.7613, 21.2513
    
    def get_hourly_data(self, mac, hours_from, hours_to):
        """Get hourly data using the 24h endpoint with proper data processing"""
        print(f"Requesting hourly data for MAC {mac} from hour {hours_from} to {hours_to}")
        
        # Get device coordinates first
        lat, lng = self.get_device_coordinates(mac)
        location = self.get_location_from_coords(lat, lng)
        print(f"Device location: {location} ({lat}, {lng})")
        
        try:
            # Get enough hours to ensure we have data for the requested time range
            hours_needed = max(48, hours_to - hours_from + 48)  # Get enough data with buffer
            
            # Use the 24h endpoint that actually works
            url = f"{self.base_url}/api/v1/data-intake-24h/{quote(mac)}/{hours_needed}"
            print(f"Trying 24h endpoint: {url}")
            
            response = requests.get(url, timeout=30)
            print(f"24h endpoint response: Status {response.status_code}")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    print(f"24h endpoint returned: {type(data)} with {len(data) if isinstance(data, list) else 'N/A'} items")
                    
                    if isinstance(data, list) and len(data) > 0:
                        print(f"✅ SUCCESS! Found {len(data)} hourly values")
                        
                        # Count valid readings for debugging
                        valid_readings = [x for x in data if x != -1]
                        print(f"Valid readings: {len(valid_readings)} out of {len(data)}")
                        
                        # Process the hourly data array
                        enhanced_data = []
                        now = datetime.now()
                        
                        for i, aqi_value in enumerate(data):
                            if aqi_value != -1:  # Only include valid readings
                                # Calculate the timestamp (going backwards from now)
                                hours_ago = len(data) - 1 - i
                                timestamp = now - timedelta(hours=hours_ago)
                                hour = timestamp.hour
                                
                                # Check if this hour is in our requested range
                                if hours_from <= hour <= hours_to:
                                    reading = {
                                        'mac': mac,
                                        'timestamp': timestamp.isoformat() + 'Z',
                                        'date': timestamp.strftime('%Y-%m-%d'),
                                        'time': timestamp.strftime('%H:%M:%S'),
                                        'hour': hour,
                                        'day_of_week': timestamp.strftime('%A'),
                                        'aqi': aqi_value,
                                        'calculatedAqi': aqi_value,
                                        'aqi_level': self.get_aqi_level(aqi_value),
                                        'measurement_type': 'hourly_aqi',
                                        'data_source': '24h_endpoint_real',
                                        'location': location,
                                        'latitude': lat,
                                        'longitude': lng,
                                        'hours_ago': hours_ago,
                                        'real_timestamp': True,
                                        'note': f'Real hourly AQI reading from {timestamp.strftime("%Y-%m-%d %H:00")}'
                                    }
                                    enhanced_data.append(reading)
                        
                        if enhanced_data:
                            # Sort by timestamp (oldest first)
                            enhanced_data.sort(key=lambda x: x['timestamp'])
                            print(f"Processed {len(enhanced_data)} valid readings for hours {hours_from}-{hours_to}")
                            return enhanced_data
                        else:
                            print(f"No valid readings found for hours {hours_from}-{hours_to} in the last {hours_needed} hours")
                            return []
                            
                except Exception as json_error:
                    print(f"Error parsing 24h response: {json_error}")
                    return []
                    
            elif response.status_code == 400:
                print(f"Bad request (400): {response.text[:200]}")
                return []
            elif response.status_code == 404:
                print("24h endpoint not found (404)")
                return []
            else:
                print(f"Error {response.status_code}: {response.text[:100]}")
                return []
                
        except Exception as e:
            print(f"Exception with 24h endpoint: {e}")
            return []
    
    def get_date_range_data(self, mac, start_date, end_date, start_hour=0, end_hour=23):
        """Get data for specific date range using available endpoints"""
        print(f"Requesting date range data from {start_date} to {end_date}, hours {start_hour}-{end_hour}")
        
        # Get device coordinates first
        lat, lng = self.get_device_coordinates(mac)
        location = self.get_location_from_coords(lat, lng)
        print(f"Device location: {location} ({lat}, {lng})")
        
        try:
            # Calculate how many hours we need to go back to cover the date range
            start_dt = datetime.strptime(start_date, '%Y-%m-%d')
            end_dt = datetime.strptime(end_date, '%Y-%m-%d')
            now = datetime.now()
            
            # Calculate hours from now to the start of our date range
            time_diff = now - start_dt
            hours_to_fetch = int(time_diff.total_seconds() / 3600) + 48  # Add buffer
            
            # Cap at reasonable limit
            hours_to_fetch = min(hours_to_fetch, 168)  # Max 7 days
            
            print(f"Fetching {hours_to_fetch} hours of data to cover date range")
            
            # Use the 24h endpoint to get historical data
            url = f"{self.base_url}/api/v1/data-intake-24h/{quote(mac)}/{hours_to_fetch}"
            print(f"Trying 24h endpoint for date range: {url}")
            
            response = requests.get(url, timeout=30)
            print(f"24h endpoint response: Status {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Got {len(data)} hourly values")
                
                if isinstance(data, list) and len(data) > 0:
                    enhanced_data = []
                    
                    for i, aqi_value in enumerate(data):
                        if aqi_value != -1:  # Only process valid readings
                            # Calculate the timestamp (going backwards from now)
                            hours_ago = len(data) - 1 - i
                            timestamp = now - timedelta(hours=hours_ago)
                            
                            # Check if this timestamp falls within our date range and hour range
                            record_date = timestamp.strftime('%Y-%m-%d')
                            record_hour = timestamp.hour
                            
                            if (start_date <= record_date <= end_date and 
                                start_hour <= record_hour <= end_hour):
                                
                                reading = {
                                    'mac': mac,
                                    'timestamp': timestamp.isoformat() + 'Z',
                                    'date': record_date,
                                    'time': timestamp.strftime('%H:%M:%S'),
                                    'hour': record_hour,
                                    'day_of_week': timestamp.strftime('%A'),
                                    'aqi': aqi_value,
                                    'calculatedAqi': aqi_value,
                                    'aqi_level': self.get_aqi_level(aqi_value),
                                    'measurement_type': 'historical_aqi',
                                    'data_source': '24h_endpoint_historical',
                                    'location': location,
                                    'latitude': lat,
                                    'longitude': lng,
                                    'hours_ago': hours_ago,
                                    'real_timestamp': True,
                                    'note': f'Historical AQI reading from {timestamp.strftime("%Y-%m-%d %H:00")}'
                                }
                                enhanced_data.append(reading)
                    
                    if enhanced_data:
                        # Sort by timestamp (oldest first)
                        enhanced_data.sort(key=lambda x: x['timestamp'])
                        print(f"✅ Found {len(enhanced_data)} real historical readings for date range {start_date} to {end_date}")
                        return enhanced_data
                    else:
                        print(f"No data found in the specified date range {start_date} to {end_date}")
                        return []
                else:
                    print("No valid data in response")
                    return []
            else:
                print(f"Error {response.status_code}: {response.text[:100]}")
                return []
                
        except Exception as e:
            print(f"Error getting date range data: {e}")
            return []  