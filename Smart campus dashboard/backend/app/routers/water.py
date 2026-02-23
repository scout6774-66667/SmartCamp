"""
Water Analytics Router
Water consumption monitoring and forecasting endpoints
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta

from app.database import get_db
from app.models.water import Water
from app.schemas.water import WaterCreate, WaterResponse
from app.services.arima_predict import arima_predict, get_predictor
from app.services.isolation_forest import detect_leakage

router = APIRouter(prefix="/water", tags=["Water"])


@router.get("", response_model=List[WaterResponse])
def get_water_data(
    building: Optional[str] = Query(None, description="Filter by building"),
    limit: int = Query(50, ge=1, le=500, description="Number of records"),
    db: Session = Depends(get_db)
):
    """Get water usage data with optional filtering"""
    query = db.query(Water)
    
    if building:
        query = query.filter(Water.building == building)
    
    data = query.order_by(Water.timestamp.desc()).limit(limit).all()
    return data


@router.get("/latest")
def get_latest_water(
    building: Optional[str] = Query(None, description="Filter by building"),
    db: Session = Depends(get_db)
):
    """Get latest water usage reading"""
    query = db.query(Water)
    
    if building:
        query = query.filter(Water.building == building)
    
    latest = query.order_by(Water.timestamp.desc()).first()
    
    if not latest:
        return {
            "usage": 0,
            "building": building or "N/A",
            "leakage": False,
            "timestamp": None
        }
    
    return {
        "usage": latest.usage,
        "building": latest.building,
        "leakage": latest.leakage,
        "flow_rate": latest.flow_rate,
        "pressure": latest.pressure,
        "timestamp": latest.timestamp
    }


@router.get("/stats")
def get_water_stats(
    hours: int = Query(24, ge=1, le=168, description="Hours to look back"),
    building: Optional[str] = Query(None, description="Filter by building"),
    db: Session = Depends(get_db)
):
    """Get water usage statistics"""
    since = datetime.utcnow() - timedelta(hours=hours)
    
    query = db.query(Water).filter(Water.timestamp >= since)
    
    if building:
        query = query.filter(Water.building == building)
    
    data = query.all()
    
    if not data:
        return {
            "total_usage": 0,
            "average_usage": 0,
            "max_usage": 0,
            "min_usage": 0,
            "leakage_alerts": 0,
            "buildings": []
        }
    
    usage_values = [d.usage for d in data]
    leakage_alerts = sum(1 for d in data if d.leakage)
    
    # Get unique buildings
    buildings = list(set(d.building for d in data))
    
    # Per-building stats
    building_stats = {}
    for bld in buildings:
        bld_data = [d.usage for d in data if d.building == bld]
        building_stats[bld] = {
            "total": sum(bld_data),
            "average": sum(bld_data) / len(bld_data) if bld_data else 0,
            "max": max(bld_data) if bld_data else 0
        }
    
    return {
        "total_usage": sum(usage_values),
        "average_usage": sum(usage_values) / len(usage_values),
        "max_usage": max(usage_values),
        "min_usage": min(usage_values),
        "leakage_alerts": leakage_alerts,
        "buildings": buildings,
        "building_stats": building_stats,
        "period_hours": hours
    }


@router.get("/forecast")
def get_water_forecast(
    days: int = Query(7, ge=1, le=30, description="Days to forecast"),
    building: Optional[str] = Query(None, description="Filter by building"),
    db: Session = Depends(get_db)
):
    """Get water usage forecast using ARIMA"""
    # Get historical data
    since = datetime.utcnow() - timedelta(days=30)
    
    query = db.query(Water).filter(Water.timestamp >= since)
    if building:
        query = query.filter(Water.building == building)
    
    data = query.order_by(Water.timestamp.asc()).all()
    
    if len(data) < 10:
        return {"forecast": [], "message": "Insufficient historical data"}
    
    # Prepare daily totals
    daily_usage = {}
    for d in data:
        day = d.timestamp.date()
        daily_usage[day] = daily_usage.get(day, 0) + d.usage
    
    usage_list = list(daily_usage.values())
    
    # Fit and predict
    try:
        predictor = get_predictor()
        predictor.fit(usage_list)
        
        forecast = predictor.predict_with_confidence(days)
        
        return {
            "predictions": forecast['predictions'],
            "lower_bound": forecast['lower'],
            "upper_bound": forecast['upper'],
            "model": "ARIMA",
            "building": building
        }
    except Exception as e:
        return {"forecast": [], "error": str(e)}


@router.get("/leakage")
def get_leakage_status(
    building: Optional[str] = Query(None, description="Check specific building"),
    db: Session = Depends(get_db)
):
    """Check for water leakage in the system"""
    since = datetime.utcnow() - timedelta(hours=24)
    
    query = db.query(Water).filter(Water.timestamp >= since)
    if building:
        query = query.filter(Water.building == building)
    
    data = query.order_by(Water.timestamp.asc()).all()
    
    if len(data) < 5:
        return {"leakage_detected": False, "confidence": 0, "message": "Insufficient data"}
    
    # Prepare features for leak detection
    usage_values = [d.usage for d in data]
    
    try:
        is_leak = detect_leakage(usage_values)
        
        # Get confidence
        from app.services.isolation_forest import get_detector
        detector = get_detector()
        detector.fit([[u] for u in usage_values[:-1]])
        confidence = detector.predict_proba([usage_values[-1]])
        
        return {
            "leakage_detected": is_leak,
            "confidence": confidence,
            "building": building or "all",
            "recent_readings": usage_values[-5:]
        }
    except Exception as e:
        return {"leakage_detected": False, "error": str(e)}


@router.post("", response_model=WaterResponse)
def create_water_record(
    water_data: WaterCreate,
    db: Session = Depends(get_db)
):
    """Create a new water usage record"""
    db_water = Water(**water_data.dict())
    db.add(db_water)
    db.commit()
    db.refresh(db_water)
    return db_water


@router.get("/buildings")
def get_available_buildings(db: Session = Depends(get_db)):
    """Get list of available buildings"""
    buildings = db.query(Water.building).distinct().all()
    return {"buildings": [b[0] for b in buildings]}
