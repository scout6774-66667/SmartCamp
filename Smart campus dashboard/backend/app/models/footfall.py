from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime
from datetime import datetime
from app.database import Base

class Footfall(Base):
    __tablename__ = "footfall"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    count = Column(Integer)
    gate = Column(String, index=True)
    density = Column(Float)
    peak_hour = Column(Boolean, default=False)
    zone = Column(String, nullable=True)
    
    def __repr__(self):
        return f"<Footfall(gate={self.gate}, count={self.count}, timestamp={self.timestamp})>"
