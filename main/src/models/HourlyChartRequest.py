from typing import Optional
from pydantic import BaseModel

class HourlyChartRequest(BaseModel):
    mac: str
    hours: Optional[int] = 24