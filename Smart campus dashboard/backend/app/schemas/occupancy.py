from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class OccupancyBase(BaseModel):
    room_name: str
    room_type: str
    capacity: int
    current_occupancy: int
    utilization: float
    status: str
    floor: Optional[int] = None
    building: Optional[str] = None

class OccupancyCreate(OccupancyBase):
    pass

class OccupancyResponse(OccupancyBase):
    id: int
    timestamp: datetime

    class Config:
        from_attributes = True
