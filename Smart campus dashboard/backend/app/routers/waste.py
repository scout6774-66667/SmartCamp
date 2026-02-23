"""
Waste Management Router
Smart waste bin monitoring endpoints
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta

from app.database import get_db
from app.models.waste import Waste
from app.schemas.waste import WasteCreate, WasteResponse

router = APIRouter(prefix="/waste", tags=["Waste"])


@router.get("/", response_model=List[WasteResponse])
def get_waste_data(
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(50, ge=1, le=500, description="Number of records"),
    db: Session = Depends(get_db)
):
    """Get waste bin data with optional filtering"""
    query = db.query(Waste)
    
    if status:
        query = query.filter(Waste.status == status)
    
    data = query.order_by(Waste.timestamp.desc()).limit(limit).all()
    return data


@router.get("/bins")
def get_bin_status(
    db: Session = Depends(get_db)
):
    """Get current status of all bins"""
    # Get latest reading for each bin
    bins = db.query(Waste.bin_id).distinct().all()
    bin_ids = [b[0] for b in bins]
    
    result = []
    for bin_id in bin_ids:
        latest = db.query(Waste).filter(
            Waste.bin_id == bin_id
        ).order_by(Waste.timestamp.desc()).first()
        
        if latest:
            result.append({
                "bin_id": latest.bin_id,
                "fill_level": latest.fill_level,
                "status": latest.status,
                "location": latest.location,
                "last_updated": latest.timestamp
            })
    
    return {"bins": result, "total_bins": len(result)}


@router.get("/stats")
def get_waste_stats(db: Session = Depends(get_db)):
    """Get waste management statistics"""
    since = datetime.utcnow() - timedelta(days=1)
    
    data = db.query(Waste).filter(Waste.timestamp >= since).all()
    
    if not data:
        return {
            "total_bins": 0,
            "critical": 0,
            "warning": 0,
            "normal": 0,
            "average_fill": 0
        }
    
    critical = sum(1 for d in data if d.status == "critical")
    warning = sum(1 for d in data if d.status == "warning")
    normal = sum(1 for d in data if d.status == "normal")
    avg_fill = sum(d.fill_level for d in data) / len(data)
    
    return {
        "total_bins": len(bin_ids) if (bin_ids := db.query(Waste.bin_id).distinct().all()) else 0,
        "critical": critical,
        "warning": warning,
        "normal": normal,
        "average_fill": avg_fill,
        "alerts": critical
    }


@router.get("/alerts")
def get_waste_alerts(db: Session = Depends(get_db)):
    """Get bins requiring attention"""
    since = datetime.utcnow() - timedelta(hours=2)
    
    # Get bins with critical or warning status
    alerts = db.query(Waste).filter(
        Waste.timestamp >= since,
        Waste.status.in_(["critical", "warning"])
    ).order_by(Waste.fill_level.desc()).all()
    
    return {
        "alerts": [
            {
                "bin_id": a.bin_id,
                "fill_level": a.fill_level,
                "status": a.status,
                "timestamp": a.timestamp
            }
            for a in alerts
        ],
        "count": len(alerts)
    }


@router.post("/", response_model=WasteResponse)
def create_waste_record(
    waste_data: WasteCreate,
    db: Session = Depends(get_db)
):
    """Create a new waste record"""
    db_waste = Waste(**waste_data.dict())
    db.add(db_waste)
    db.commit()
    db.refresh(db_waste)
    return db_waste
