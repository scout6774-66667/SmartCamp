from sqlalchemy import Column, Integer, String, Float, DateTime
from datetime import datetime
from app.database import Base

class Waste(Base):
    __tablename__ = "waste"

    id = Column(Integer, primary_key=True, index=True)
    bin_id = Column(String, index=True)
    fill_level = Column(Integer)  # 0-100 percentage
    status = Column(String)  # 'normal', 'warning', 'critical'
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    location = Column(String, nullable=True)
    last_pickup = Column(DateTime, nullable=True)
    
    def __repr__(self):
        return f"<Waste(bin_id={self.bin_id}, fill_level={self.fill_level}%, status={self.status})>"
