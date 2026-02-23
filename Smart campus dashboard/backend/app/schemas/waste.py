from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class WasteBase(BaseModel):
    bin_id: str
    fill_level: int
    status: str
    location: Optional[str] = None
    last_pickup: Optional[datetime] = None

class WasteCreate(WasteBase):
    pass

class WasteResponse(WasteBase):
    id: int
    timestamp: datetime

    class Config:
        from_attributes = True
