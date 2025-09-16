from pydantic import BaseModel
from typing import Optional

class SaveDeviceRequest(BaseModel):
    mac: str
    name: Optional[str] = None
