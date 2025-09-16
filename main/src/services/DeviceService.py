from datetime import datetime
import requests
import json
import os
from urllib.parse import quote

class DeviceService:

    def __init__(self, base_url):
        self.base_url = base_url.rstrip('/')
        self.devices_file = 'saved_devices.json'

    def get_saved_devices(self):
        """Get list of saved devices from local file"""
        try:
            if os.path.exists(self.devices_file):
                with open(self.devices_file, 'r') as f:
                    return json.load(f)
            return []
        except Exception as e:
            print(f"Error loading saved devices: {e}")
            return []
    
    def save_device(self, mac, name=None):
        """Save a working device to the local file"""
        try:
            saved_devices = self.get_saved_devices()
            
            # Check if device already exists
            for device in saved_devices:
                if device['mac'].lower() == mac.lower():
                    # Update existing device
                    device['name'] = name or device.get('name', f"Device {mac}")
                    device['last_tested'] = datetime.now().isoformat()
                    break
            else:
                # Add new device
                new_device = {
                    'mac': mac,
                    'name': name or f"Device {mac}",
                    'added_date': datetime.now().isoformat(),
                    'last_tested': datetime.now().isoformat()
                }
                saved_devices.append(new_device)
            
            # Save to file
            with open(self.devices_file, 'w') as f:
                json.dump(saved_devices, f, indent=2)
            
            return True
        except Exception as e:
            print(f"Error saving device: {e}")
            return False
    
    def remove_device(self, mac):
        """Remove a device from saved list"""
        try:
            saved_devices = self.get_saved_devices()
            original_count = len(saved_devices)
            
            saved_devices = [d for d in saved_devices if d['mac'].lower() != mac.lower()]
            
            if len(saved_devices) < original_count:
                with open(self.devices_file, 'w') as f:
                    json.dump(saved_devices, f, indent=2)
                return True
            return False
        except Exception as e:
            print(f"Error removing device: {e}")
            return False
    
    def test_device(self, mac):
        """Test if a device MAC address works"""
        try:
            url = f"{self.base_url}/api/v1/data-intake/{mac}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data and isinstance(data, dict):
                    # Look for air quality data fields
                    air_quality_fields = [
                        'mac', 'timestamp', 't', 'pm25', 'pm10', 'co', 'no2', 'iaq'
                    ]
                    found_fields = [field for field in air_quality_fields if field in data]
                    
                    if len(found_fields) >= 2:
                        return True, f"Device working - found: {', '.join(found_fields[:3])}"
                    else:
                        return False, "Response doesn't contain expected air quality data"
                else:
                    return False, "No data available"
            elif response.status_code == 404:
                return False, "Device not found"
            else:
                return False, f"HTTP {response.status_code}"
        except Exception as e:
            return False, f"Connection error: {str(e)}"
        
    def get_device_data(self, mac):
        """Get latest data for a specific device"""
        try:
            url = f"{self.base_url}/api/v1/data-intake/{quote(mac)}"
            print(f"Requesting latest data: {url}")
            response = requests.get(url, timeout=10)
            print(f"Latest data response: Status {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Latest data received: {type(data)}")
                
                if isinstance(data, dict):
                    # Get coordinates from the data
                    lat = data.get('lat') or data.get('latitude') or 45.7613
                    lng = data.get('lng') or data.get('longitude') or 21.2513
                    
                    # Get location from coordinates
                    location = self.get_location_from_coords(lat, lng)
                    
                    # Enhance the data
                    data['location'] = location
                    data['latitude'] = lat
                    data['longitude'] = lng
                    data['data_source'] = 'latest_reading'
                    
                    # Add current date/time info if timestamp is missing
                    if 'timestamp' not in data or not data['timestamp']:
                        current_time = datetime.now()
                        data['timestamp'] = current_time.isoformat() + 'Z'
                        data['date'] = current_time.strftime('%Y-%m-%d')
                        data['time'] = current_time.strftime('%H:%M:%S')
                    
                    # Add AQI level
                    if 'calculatedAqi' in data and data['calculatedAqi'] and data['calculatedAqi'] > 0:
                        data['aqi_level'] = self.get_aqi_level(data['calculatedAqi'])
                    elif 'dustAqi' in data and data['dustAqi'] and data['dustAqi'] > 0:
                        data['aqi_level'] = self.get_aqi_level(data['dustAqi'])
                    elif 'iaq' in data and data['iaq'] and data['iaq'] > 0:
                        data['aqi_level'] = self.get_aqi_level(data['iaq'])
                    
                    return [data]
                elif isinstance(data, list):
                    return data
                else:
                    return []
            else:
                print(f"Error response: {response.text}")
                return []
        except Exception as e:
            print(f"Error fetching device data: {e}")
            return []