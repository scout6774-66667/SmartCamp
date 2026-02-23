from sqlalchemy import Column, Integer, String, Float, DateTime
from datetime import datetime
from app.database import Base

class Occupancy(Base):
    __tablename__ = "occupancy"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    room_name = Column(String, index=True)
    room_type = Column(String)  # 'laboratory', 'classroom', 'library', etc.
    capacity = Column(Integer)
    current_occupancy = Column(Integer)
    utilization = Column(Float)  # percentage
    status = Column(String)  # 'occupied', 'available', 'underused'
    floor = Column(Integer, nullable=True)
    building = Column(String, nullable=True)
    
    def __repr__(self):
        return f"<Occupancy(room={self.room_name}, occupancy={self.current_occupancy}/{self.capacity})>"
