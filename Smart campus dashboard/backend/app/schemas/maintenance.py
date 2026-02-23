from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class MaintenanceBase(BaseModel):
    equipment_name: str
    equipment_type: str
    location: str
    health_score: int
    rul: int
    status: str
    last_maintenance: Optional[datetime] = None
    next_maintenance: Optional[datetime] = None
    failure_probability: Optional[float] = None

class MaintenanceCreate(MaintenanceBase):
    pass

class MaintenanceResponse(MaintenanceBase):
    id: int
    timestamp: datetime

    class Config:
        from_attributes = True
