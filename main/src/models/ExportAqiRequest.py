from typing import Optional
from pydantic import BaseModel


class ExportAqiRequest(BaseModel):
    mac: str
    format: Optional[str] = 'csv'