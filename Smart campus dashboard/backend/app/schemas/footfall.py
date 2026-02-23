from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class FootfallBase(BaseModel):
    count: int
    gate: str
    density: float
    peak_hour: bool = False
    zone: Optional[str] = None

class FootfallCreate(FootfallBase):
    pass

class FootfallResponse(FootfallBase):
    id: int
    timestamp: datetime

    class Config:
        from_attributes = True
