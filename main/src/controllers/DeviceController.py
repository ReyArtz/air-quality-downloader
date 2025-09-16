from flask import Flask, render_template, request, jsonify, send_file, make_response
from fastapi import APIRouter, FastAPI, HTTPException
from models import DeviceDataRequest
from services import AirQualityService
from models import SaveDeviceRequest
from services import DeviceService
from config import settings
from utils.Utilities import Utilities
from datetime import datetime
import io

class DeviceController:

    def __init__(self):
        self.router = APIRouter(prefix="/api/device", tags=["Device Management"])
        self.deviceService = DeviceService(settings.API_BASE_URL)
        self.airQualityService = AirQualityService(settings.API_BASE_URL)

        self._register_routes()

    def _register_routes(self):
        @self.router.post('/{mac}/test')
        def test_device(mac: str):
            try:
                works, message = self.deviceService.test_device(mac)
                return jsonify({
                    'works': works,
                    'message': message,
                    'mac': mac
                })
            except Exception as e:
                raise HTTPException(status_code=500, detail=f'Error: {str(e)}')

        @self.router.post('/')
        def save_device(device : SaveDeviceRequest):
            try:
                # Test if the device works
                works, message = self.deviceService.test_device(device.mac)
                if not works:
                    raise HTTPException(status_code=400, detail=f'Device test failed: {message}')

                # Save the device
                success = self.deviceService.save_device(device.mac, device.name)
                if success:
                    return jsonify({
                        'success': True,
                        'message': f'Device {device.mac} saved successfully'
                    })
                else:
                    raise HTTPException(status_code=500, detail='Failed to save device')
            except Exception as e:
                raise HTTPException(status_code=500, detail=f'Error: {str(e)}')

        @self.router.delete('/{mac}')
        def remove_device(mac: str):
            try:
                success = self.deviceService.remove_device(mac)
                if success:
                    raise HTTPException(status_code=200, detail=f'Device {mac} removed')
                else:
                    raise HTTPException(status_code=404, detail='Device not found')
            except Exception as e:
                raise HTTPException(status_code=500, detail=f'Error: {str(e)}')

        @self.router.get('/{mac}/download')
        def download_data(mac: str, dataType : str):
            """Download data as CSV"""
            try:
                data_type = dataType

                data = None
                filename = f"air_quality_data_{mac}.csv"
                
                if data_type == 'time_range' or data_type == 'date_range':
                    start_date = request.form.get('start_date')
                    end_date = request.form.get('end_date')
                    start_hour = request.form.get('start_hour', '0')
                    end_hour = request.form.get('end_hour', '23')
                    
                    if not start_date or not end_date:
                        raise HTTPException(status_code=400, detail='Start date and end date are required')
                    
                    try:
                        # Validate date format
                        datetime.strptime(start_date, '%Y-%m-%d')
                        datetime.strptime(end_date, '%Y-%m-%d')
                        start_hour = int(start_hour)
                        end_hour = int(end_hour)
                        
                        if start_hour < 0 or start_hour > 23 or end_hour < 0 or end_hour > 23:
                            return jsonify({'error': 'Hours must be between 0 and 23'}), 400
                        
                    except ValueError:
                        return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400

                    data = self.airQualityService.get_date_range_data(mac, start_date, end_date, start_hour, end_hour)
                    filename = f"date_range_data_{mac}_{start_date}_to_{end_date}.csv"
                    
                    if len(data) == 0:
                        return jsonify({'error': f'No data found for dates {start_date} to {end_date}. Try different dates.'}), 404
                
                elif data_type == 'hourly':
                    hours_from = request.form.get('hours_from')
                    hours_to = request.form.get('hours_to')
                    
                    if not hours_from or not hours_to:
                        return jsonify({'error': 'Hours from and to are required'}), 400
                    
                    try:
                        hours_from = int(hours_from)
                        hours_to = int(hours_to)
                        
                        if hours_from < 0 or hours_from > 23 or hours_to < 0 or hours_to > 23:
                            return jsonify({'error': 'Hours must be between 0 and 23'}), 400
                        
                        if hours_from >= hours_to:
                            return jsonify({'error': 'Start hour must be less than end hour'}), 400
                        
                    except ValueError:
                        return jsonify({'error': 'Hours must be integers'}), 400
                    
                    data = self.airQualityService.get_hourly_data(mac, hours_from, hours_to)
                    filename = f"hourly_data_{mac}_{hours_from}h_to_{hours_to}h.csv"
                    
                    if len(data) == 0:
                        return jsonify({'error': f'No data found for hours {hours_from} to {hours_to}. Try a different time range.'}), 404
                
                elif data_type == 'latest':
                    data = self.deviceService.get_device_data(mac)
                    filename = f"latest_data_{mac}.csv"
                    
                    if not data or len(data) == 0:
                        return jsonify({'error': 'No latest data found'}), 404
                
                else:
                    return jsonify({'error': 'Invalid data type'}), 400
                
                # Convert to CSV
                csv_data = Utilities.convert_to_csv(data)
                if not csv_data:
                    return jsonify({'error': 'Failed to convert data to CSV or no valid data found'}), 500
                
                # Create file buffer
                csv_buffer = io.StringIO(csv_data)
                csv_bytes = io.BytesIO(csv_buffer.getvalue().encode('utf-8'))
                
                return send_file(
                    csv_bytes,
                    mimetype='text/csv',
                    as_attachment=True,
                    download_name=filename
                )
            
            except Exception as e:
                print(f"Download error: {e}")
                return jsonify({'error': f'Error: {str(e)}'}), 500

        @self.router.get('/{mac}/preview')
        def preview_data(mac: str, dataType: str):
            """Preview data without downloading"""
            try:
                data_type = dataType
                
                data = None
                
                if data_type == 'time_range' or data_type == 'date_range':
                    start_date = request.form.get('start_date')
                    end_date = request.form.get('end_date')
                    start_hour = request.form.get('start_hour', '0')
                    end_hour = request.form.get('end_hour', '23')
                    
                    if not start_date or not end_date:
                        raise HTTPException(status_code=400, detail='Start date and end date are required')
                    
                    try:
                        # Validate date format
                        datetime.strptime(start_date, '%Y-%m-%d')
                        datetime.strptime(end_date, '%Y-%m-%d')
                        start_hour = int(start_hour)
                        end_hour = int(end_hour)
                        
                        if start_hour < 0 or start_hour > 23 or end_hour < 0 or end_hour > 23:
                            raise HTTPException(status_code=400, detail='Hours must be between 0 and 23')

                    except ValueError:
                        raise HTTPException(status_code=400, detail='Invalid date format. Use YYYY-MM-DD')

                    data = self.airQualityService.get_date_range_data(mac, start_date, end_date, start_hour, end_hour)
                    
                    if len(data) == 0:
                        raise HTTPException(status_code=404, detail=f'No data found for dates {start_date} to {end_date}. Try different dates.')

                elif data_type == 'hourly':
                    hours_from = request.form.get('hours_from')
                    hours_to = request.form.get('hours_to')
                    
                    if not hours_from or not hours_to:
                        raise HTTPException(status_code=400, detail='Hours from and to are required')

                    try:
                        hours_from = int(hours_from)
                        hours_to = int(hours_to)
                        
                        if hours_from < 0 or hours_from > 23 or hours_to < 0 or hours_to > 23:
                            raise HTTPException(status_code=400, detail='Hours must be between 0 and 23')

                        if hours_from >= hours_to:
                            raise HTTPException(status_code=400, detail='Start hour must be less than end hour')

                    except ValueError:
                        raise HTTPException(status_code=400, detail='Hours must be integers')

                    data = self.airQualityService.get_hourly_data(mac, hours_from, hours_to)

                    if len(data) == 0:
                        raise HTTPException(status_code=404, detail=f'No data found for hours {hours_from} to {hours_to}. Try a different time range.')

                elif data_type == 'latest':
                    data = self.deviceService.get_device_data(mac)
                    
                    if not data or len(data) == 0:
                        raise HTTPException(status_code=404, detail='No latest data found')
                
                else:
                    raise HTTPException(status_code=400, detail='Invalid data type')

                # Return all data for preview
                preview_data = data if isinstance(data, list) else [data]
                total_records = len(data) if isinstance(data, list) else 1
                
                return jsonify({
                    'success': True,
                    'data': preview_data,
                    'total_records': total_records
                })
            
            except Exception as e:
                print(f"Preview error: {e}")
                raise HTTPException(status_code=500, detail=f'Error: {str(e)}')
