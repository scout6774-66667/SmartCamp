from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime
from datetime import datetime
from app.database import Base

class Water(Base):
    __tablename__ = "water"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    usage = Column(Float)  # in liters
    building = Column(String, index=True)
    leakage = Column(Boolean, default=False)
    flow_rate = Column(Float, nullable=True)
    pressure = Column(Float, nullable=True)
    
    def __repr__(self):
        return f"<Water(building={self.building}, usage={self.usage}L, timestamp={self.timestamp})>"
