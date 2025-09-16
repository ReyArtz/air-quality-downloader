from pydantic import BaseModel
from typing import Optional

class DeviceDataRequest(BaseModel):
    mac: str
    dataType: str