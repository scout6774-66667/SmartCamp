"""
Footfall Analytics Router
People counting and mobility analytics endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta

from app.database import get_db
from app.models.footfall import Footfall
from app.schemas.footfall import FootfallCreate, FootfallResponse
from app.services.lstm_predictor import predict_footfall_lstm

router = APIRouter(prefix="/footfall", tags=["Footfall"])


@router.get("", response_model=List[FootfallResponse])
def get_footfall_data(
    gate: Optional[str] = Query(None, description="Filter by gate"),
    limit: int = Query(50, ge=1, le=1000, description="Number of records to return"),
    db: Session = Depends(get_db)
):
    """Get footfall data with optional filtering"""
    query = db.query(Footfall)
    
    if gate:
        query = query.filter(Footfall.gate == gate)
    
    data = query.order_by(Footfall.timestamp.desc()).limit(limit).all()
    return data


@router.get("/latest")
def get_latest_footfall(
    gate: Optional[str] = Query(None, description="Filter by gate"),
    db: Session = Depends(get_db)
):
    """Get latest footfall count"""
    query = db.query(Footfall)
    
    if gate:
        query = query.filter(Footfall.gate == gate)
    
    latest = query.order_by(Footfall.timestamp.desc()).first()
    
    if not latest:
        return {"count": 0, "gate": gate or "N/A", "timestamp": None}
    
    return {
        "count": latest.count,
        "gate": latest.gate,
        "density": latest.density,
        "peak_hour": latest.peak_hour,
        "timestamp": latest.timestamp
    }


@router.get("/stats")
def get_footfall_stats(
    hours: int = Query(24, ge=1, le=168, description="Hours to look back"),
    gate: Optional[str] = Query(None, description="Filter by gate"),
    db: Session = Depends(get_db)
):
    """Get footfall statistics for specified time period"""
    since = datetime.utcnow() - timedelta(hours=hours)
    
    query = db.query(Footfall).filter(Footfall.timestamp >= since)
    
    if gate:
        query = query.filter(Footfall.gate == gate)
    
    data = query.all()
    
    if not data:
        return {
            "total": 0,
            "average": 0,
            "max": 0,
            "min": 0,
            "peak_hours": []
        }
    
    counts = [d.count for d in data]
    peak_hours = list(set([d.timestamp.hour for d in data if d.peak_hour]))
    
    return {
        "total": sum(counts),
        "average": sum(counts) / len(counts),
        "max": max(counts),
        "min": min(counts),
        "peak_hours": sorted(peak_hours),
        "period_hours": hours
    }


@router.get("/forecast")
def get_footfall_forecast(
    hours: int = Query(24, ge=1, le=72, description="Hours to forecast"),
    db: Session = Depends(get_db)
):
    """Get footfall forecast using LSTM"""
    # Get historical data
    since = datetime.utcnow() - timedelta(hours=168)  # Last week
    data = db.query(Footfall).filter(
        Footfall.timestamp >= since
    ).order_by(Footfall.timestamp.asc()).all()
    
    if len(data) < 10:
        return {"forecast": [], "message": "Insufficient historical data"}
    
    # Prepare sequence
    sequence = [d.count for d in data[-168:]]  # Last 168 hours
    
    # Get prediction
    try:
        predictions = []
        current_seq = sequence[-24:]  # Use last 24 hours as base
        
        for i in range(hours):
            pred = predict_footfall_lstm(current_seq)
            predictions.append({
                "hour": i + 1,
                "predicted_count": pred
            })
            current_seq.append(pred)
            current_seq = current_seq[-24:]
        
        return {
            "forecast": predictions,
            "model": "LSTM"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Forecast error: {str(e)}")


@router.post("", response_model=FootfallResponse)
def create_footfall_record(
    footfall_data: FootfallCreate,
    db: Session = Depends(get_db)
):
    """Create a new footfall record"""
    db_footfall = Footfall(**footfall_data.dict())
    db.add(db_footfall)
    db.commit()
    db.refresh(db_footfall)
    return db_footfall


@router.get("/gates")
def get_available_gates(db: Session = Depends(get_db)):
    """Get list of available gates"""
    gates = db.query(Footfall.gate).distinct().all()
    return {"gates": [g[0] for g in gates]}
