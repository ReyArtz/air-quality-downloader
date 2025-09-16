
import os
from fastapi import FastAPI
import uvicorn
import requests

from controllers import AirQualityController, DeviceController

app = FastAPI()

if __name__ == '__main__':
    
    
    # Get port from environment variable (for cloud hosting)
    port = int(os.environ.get('PORT', 5000))
    debug_mode = os.environ.get('FASTAPI_ENV', 'production') == 'development'


    app.include_router(AirQualityController().router)
    app.include_router(DeviceController().router)

    uvicorn.run(app, host='0.0.0.0', port=port, log_level="info")