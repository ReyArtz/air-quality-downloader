from typing import Optional
from pydantic import BaseModel

class DailyComparisonRequest(BaseModel):
    mac: str
    days: Optional[int] = 7