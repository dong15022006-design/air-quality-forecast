from datetime import datetime
from pydantic import BaseModel

class ForecastPoint(BaseModel):
    station: str
    source_datetime: datetime
    predicted_pm25: float
    horizon: int = 1

class ForecastResponse(BaseModel):
    generated_at: datetime
    horizon: int
    points: list[ForecastPoint]