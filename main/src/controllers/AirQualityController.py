from fastapi import APIRouter, FastAPI, HTTPException
from services import AirQualityService,AqiVisualizationService
from models import WeeklyGridRequest, DailyComparisonRequest, ExportAqiRequest, HourlyChartRequest
from config import settings
from datetime import datetime, timedelta
import requests
from flask import jsonify
from urllib.parse import quote

class AirQualityController:
    def __init__(self):
        self.router = APIRouter(prefix="/api/aqi", tags=["Air Quality"])
        self.airQualityService = AirQualityService(settings.API_BASE_URL)
        self.aqi_processor = AqiVisualizationService(self.airQualityService)

        self._register_routes()

    def _register_routes(self):
        @self.router.post('/weekly_grid')
        def get_weekly_grid(request: WeeklyGridRequest):
            """Get weekly AQI grid data"""
            try:
                mac = request.mac
                
                grid_data = self.aqi_processor.generate_weekly_grid(mac)
                
                if grid_data:
                    return jsonify({
                        'success': True,
                        'data': grid_data
                    })
                else:
                    raise HTTPException(status_code=500, detail='Failed to generate grid data')
                    
            except Exception as e:
                print(f"Error in weekly grid endpoint: {e}")
                raise HTTPException(status_code=500, detail=f'Error: {str(e)}')

        @self.router.post('/daily_comparison')
        def get_daily_comparison(request: DailyComparisonRequest):
            """Get daily comparison data"""
            try:
                mac = request.mac
                days = request.days

                comparison_data = self.aqi_processor.generate_daily_comparison(mac, days)
                
                if comparison_data:
                    return jsonify({
                        'success': True,
                        'data': comparison_data
                    })
                else:
                    raise HTTPException(status_code=500, detail='Failed to generate comparison data')

            except Exception as e:
                print(f"Error in daily comparison endpoint: {e}")
                raise HTTPException(status_code=500, detail=f'Error: {str(e)}')

        @self.router.post('/export')
        def export_aqi_data(request: ExportAqiRequest):
            """Export AQI grid data as CSV or JSON"""
            try:
                mac = request.mac
                format_type = request.format

                # Generate grid data
                grid_data = self.aqi_processor.generate_weekly_grid(mac)
                
                if not grid_data:
                    raise HTTPException(status_code=500, detail='Failed to generate grid data')

                if format_type == 'json':
                    json_data = self.aqi_processor.export_grid_to_json(grid_data)
                    if json_data:
                        response = make_response(json_data)
                        response.headers['Content-Type'] = 'application/json'
                        response.headers['Content-Disposition'] = f'attachment; filename=aqi_grid_{mac}_{datetime.now().strftime("%Y%m%d")}.json'
                        return response
                else:
                    csv_data = self.aqi_processor.export_grid_to_csv(grid_data)
                    if csv_data:
                        response = make_response(csv_data)
                        response.headers['Content-Type'] = 'text/csv'
                        response.headers['Content-Disposition'] = f'attachment; filename=aqi_grid_{mac}_{datetime.now().strftime("%Y%m%d")}.csv'
                        return response
                
                return jsonify({'error': 'Failed to export data'}), 500
                
            except Exception as e:
                print(f"Error in export endpoint: {e}")
                return jsonify({'error': f'Error: {str(e)}'}), 500

        @self.router.post('/hourly_chart')
        def get_hourly_chart_data(request : HourlyChartRequest):
            """Get hourly data for the 24-hour chart"""
            try:
                mac = request.mac
                hours = request.hours
                
                # Get the last 24 hours of data using the API endpoint
                url = f"{settings.API_BASE_URL}/api/v1/data-intake-24h/{quote(mac)}/{hours}"
                response = requests.get(url, timeout=30)
                
                hourly_data = []
                
                if response.status_code == 200:
                    data = response.json()
                    
                    if isinstance(data, list) and len(data) > 0:
                        now = datetime.now()
                        
                        # Process the data array
                        for i, aqi_value in enumerate(data):
                            if aqi_value != -1:  # Valid reading
                                hours_ago = len(data) - 1 - i
                                timestamp = now - timedelta(hours=hours_ago)
                                
                                hourly_data.append({
                                    'hour': timestamp.hour,
                                    'timestamp': timestamp.isoformat(),
                                    'aqi': aqi_value,
                                    'date': timestamp.strftime('%Y-%m-%d'),
                                    'time': timestamp.strftime('%H:%M'),
                                    'day': timestamp.strftime('%A')
                                })
                
                return jsonify({
                    'success': True,
                    'data': hourly_data,
                    'count': len(hourly_data)
                })
                
            except Exception as e:
                print(f"Error in hourly chart endpoint: {e}")
                raise HTTPException(status_code=500, detail=f"Error: {str(e)}")
