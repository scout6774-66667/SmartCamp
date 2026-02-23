from sqlalchemy import Column, Integer, String, Float, DateTime
from datetime import datetime
from app.database import Base

class Maintenance(Base):
    __tablename__ = "maintenance"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    equipment_name = Column(String, index=True)
    equipment_type = Column(String)  # 'AC', 'elevator', 'light', 'pump', etc.
    location = Column(String)
    health_score = Column(Integer)  # 0-100
    rul = Column(Integer)  # Remaining useful life in days
    status = Column(String)  # 'normal', 'watch', 'critical'
    last_maintenance = Column(DateTime, nullable=True)
    next_maintenance = Column(DateTime, nullable=True)
    failure_probability = Column(Float, nullable=True)
    
    def __repr__(self):
        return f"<Maintenance(equipment={self.equipment_name}, health={self.health_score}, status={self.status})>"
