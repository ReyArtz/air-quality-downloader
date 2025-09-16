from pydantic import BaseModel


class WeeklyGridRequest(BaseModel):
    mac : str