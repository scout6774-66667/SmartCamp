"""
Space Occupancy Router
Room and area occupancy monitoring endpoints
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
import random

from app.database import get_db
from app.models.occupancy import Occupancy
from app.schemas.occupancy import OccupancyCreate, OccupancyResponse

router = APIRouter(prefix="/occupancy", tags=["Occupancy"])


@router.get("/", response_model=List[OccupancyResponse])
def get_occupancy_data(
    room_type: Optional[str] = Query(None, description="Filter by room type"),
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(50, ge=1, le=500, description="Number of records"),
    db: Session = Depends(get_db)
):
    """Get occupancy data with optional filtering"""
    query = db.query(Occupancy)
    
    if room_type:
        query = query.filter(Occupancy.room_type == room_type)
    if status:
        query = query.filter(Occupancy.status == status)
    
    data = query.order_by(Occupancy.timestamp.desc()).limit(limit).all()
    return data


@router.get("/rooms")
def get_room_occupancy(
    building: Optional[str] = Query(None, description="Filter by building"),
    db: Session = Depends(get_db)
):
    """Get current occupancy status of all rooms"""
    # Get latest reading for each room
    rooms = db.query(Occupancy.room_name).distinct().all()
    room_names = [r[0] for r in rooms]
    
    result = []
    for room_name in room_names:
        query = db.query(Occupancy).filter(Occupancy.room_name == room_name)
        if building:
            query = query.filter(Occupancy.building == building)
        
        latest = query.order_by(Occupancy.timestamp.desc()).first()
        
        if latest:
            result.append({
                "room_name": latest.room_name,
                "room_type": latest.room_type,
                "capacity": latest.capacity,
                "current_occupancy": latest.current_occupancy,
                "utilization": latest.utilization,
                "status": latest.status,
                "building": latest.building,
                "floor": latest.floor,
                "last_updated": latest.timestamp
            })
    
    return {"rooms": result, "total_rooms": len(result)}


@router.get("/stats")
def get_occupancy_stats(
    db: Session = Depends(get_db)
):
    """Get overall occupancy statistics"""
    # Get latest readings
    rooms = db.query(Occupancy.room_name).distinct().all()
    
    total_capacity = 0
    total_occupancy = 0
    occupied_count = 0
    available_count = 0
    underused_count = 0
    room_types = {}
    
    for room in rooms:
        latest = db.query(Occupancy).filter(
            Occupancy.room_name == room[0]
        ).order_by(Occupancy.timestamp.desc()).first()
        
        if latest:
            total_capacity += latest.capacity
            total_occupancy += latest.current_occupancy
            
            if latest.status == "occupied":
                occupied_count += 1
            elif latest.status == "available":
                available_count += 1
            elif latest.status == "underused":
                underused_count += 1
            
            # Track by room type
            if latest.room_type not in room_types:
                room_types[latest.room_type] = {
                    "count": 0,
                    "total_capacity": 0,
                    "total_occupancy": 0
                }
            room_types[latest.room_type]["count"] += 1
            room_types[latest.room_type]["total_capacity"] += latest.capacity
            room_types[latest.room_type]["total_occupancy"] += latest.current_occupancy
    
    return {
        "total_rooms": len(rooms),
        "total_capacity": total_capacity,
        "total_occupancy": total_occupancy,
        "overall_utilization": (total_occupancy / total_capacity * 100) if total_capacity > 0 else 0,
        "occupied": occupied_count,
        "available": available_count,
        "underused": underused_count,
        "by_type": room_types
    }


@router.get("/alerts")
def get_occupancy_alerts(db: Session = Depends(get_db)):
    """Get rooms requiring attention (underused or over capacity)"""
    since = datetime.utcnow() - timedelta(hours=2)
    
    alerts = []
    
    # Get latest for each room
    rooms = db.query(Occupancy.room_name).distinct().all()
    
    for room in rooms:
        latest = db.query(Occupancy).filter(
            Occupancy.room_name == room[0],
            Occupancy.timestamp >= since
        ).order_by(Occupancy.timestamp.desc()).first()
        
        if latest:
            # Alert if over capacity or underused
            if latest.current_occupancy > latest.capacity or latest.status == "underused":
                alerts.append({
                    "room_name": latest.room_name,
                    "room_type": latest.room_type,
                    "capacity": latest.capacity,
                    "current_occupancy": latest.current_occupancy,
                    "status": latest.status,
                    "timestamp": latest.timestamp
                })
    
    return {"alerts": alerts, "count": len(alerts)}


@router.get("/available")
def get_available_rooms(
    capacity_needed: int = Query(1, ge=1, description="Minimum capacity needed"),
    room_type: Optional[str] = Query(None, description="Filter by room type"),
    db: Session = Depends(get_db)
):
    """Get available rooms that can accommodate a given capacity"""
    since = datetime.utcnow() - timedelta(hours=1)
    
    query = db.query(Occupancy).filter(
        Occupancy.timestamp >= since,
        Occupancy.status == "available",
        Occupancy.capacity >= capacity_needed
    )
    
    if room_type:
        query = query.filter(Occupancy.room_type == room_type)
    
    rooms = query.order_by(Occupancy.capacity.desc()).all()
    
    return {
        "available_rooms": [
            {
                "room_name": r.room_name,
                "room_type": r.room_type,
                "capacity": r.capacity,
                "available_slots": r.capacity - r.current_occupancy,
                "building": r.building,
                "floor": r.floor
            }
            for r in rooms
        ],
        "count": len(rooms)
    }


@router.post("/", response_model=OccupancyResponse)
def create_occupancy_record(
    occupancy_data: OccupancyCreate,
    db: Session = Depends(get_db)
):
    """Create a new occupancy record"""
    db_occupancy = Occupancy(**occupancy_data.dict())
    db.add(db_occupancy)
    db.commit()
    db.refresh(db_occupancy)
    return db_occupancy


@router.post("/simulate")
def simulate_occupancy_data(db: Session = Depends(get_db)):
    """Generate simulated occupancy data for demo purposes"""
    room_templates = [
        ("Lab 101", "Laboratory", 30, "Block A", 1),
        ("Lab 102", "Laboratory", 25, "Block A", 1),
        ("Lab 201", "Laboratory", 35, "Block A", 2),
        ("Classroom 101", "Classroom", 50, "Block B", 1),
        ("Classroom 102", "Classroom", 45, "Block B", 1),
        ("Classroom 201", "Classroom", 60, "Block B", 2),
        ("Library", "Library", 200, "Block C", 1),
        ("Seminar Hall", "Auditorium", 100, "Block C", 1),
    ]
    
    created = []
    for room_name, room_type, capacity, building, floor in room_templates:
        occupancy = random.randint(0, capacity)
        
        if occupancy == 0:
            status = "available"
        elif occupancy / capacity < 0.3:
            status = "underused"
        else:
            status = "occupied"
        
        occ_record = Occupancy(
            room_name=room_name,
            room_type=room_type,
            capacity=capacity,
            current_occupancy=occupancy,
            utilization=(occupancy / capacity * 100) if capacity > 0 else 0,
            status=status,
            building=building,
            floor=floor,
            timestamp=datetime.utcnow()
        )
        db.add(occ_record)
        created.append(room_name)
    
    db.commit()
    return {"message": f"Created {len(created)} occupancy records", "rooms": created}
