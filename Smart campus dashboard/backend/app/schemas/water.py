from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class WaterBase(BaseModel):
    usage: float
    building: str
    leakage: bool = False
    flow_rate: Optional[float] = None
    pressure: Optional[float] = None

class WaterCreate(WaterBase):
    pass

class WaterResponse(WaterBase):
    id: int
    timestamp: datetime

    class Config:
        from_attributes = True
