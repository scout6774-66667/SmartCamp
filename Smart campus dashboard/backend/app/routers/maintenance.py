"""
Predictive Maintenance Router
Updated with bug fixes, optimized queries, and improved ML integration.
"""

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import List, Optional
from datetime import datetime, timedelta
import random

from app.database import get_db
from app.models.maintenance import Maintenance
from app.schemas.maintenance import MaintenanceCreate, MaintenanceResponse
from app.services.xgboost_model import get_predictor, predict_failure

router = APIRouter(prefix="/maintenance", tags=["Maintenance"])


# -------------------------------------------------------------------
# 1️⃣ GET: Maintenance Data List
# -------------------------------------------------------------------
@router.get("/", response_model=List[MaintenanceResponse])
def get_maintenance_data(
    status: Optional[str] = Query(None),
    equipment_type: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db)
):
    """Return filtered maintenance data with sorting."""
    query = db.query(Maintenance)

    if status:
        query = query.filter(Maintenance.status == status)
    if equipment_type:
        query = query.filter(Maintenance.equipment_type == equipment_type)

    return query.order_by(desc(Maintenance.timestamp)).limit(limit).all()


# -------------------------------------------------------------------
# 2️⃣ GET: Latest Status of All Equipment (Optimized — No N+1 Queries)
# -------------------------------------------------------------------
@router.get("/equipment")
def get_equipment_status(db: Session = Depends(get_db)):
    """Get latest record for every unique equipment (optimized)."""

    # Subquery: Find latest timestamp for each equipment
    subquery = (
        db.query(
            Maintenance.equipment_name,
            func.max(Maintenance.timestamp).label("max_time")
        )
        .group_by(Maintenance.equipment_name)
        .subquery()
    )

    # Join to get complete records
    results = (
        db.query(Maintenance)
        .join(
            subquery,
            (Maintenance.equipment_name == subquery.c.equipment_name) &
            (Maintenance.timestamp == subquery.c.max_time)
        )
        .all()
    )

    equipment = []
    for item in results:
        equipment.append({
            "id": item.id,
            "equipment_name": item.equipment_name,
            "equipment_type": item.equipment_type,
            "location": item.location,
            "health_score": item.health_score,
            "rul": item.rul,
            "status": item.status,
            "failure_probability": item.failure_probability,
            "last_maintenance": item.last_maintenance,
            "next_maintenance": item.next_maintenance,
            "last_updated": item.timestamp
        })

    return {"equipment": equipment, "total_equipment": len(equipment)}


# -------------------------------------------------------------------
# 3️⃣ GET: Maintenance Statistics
# -------------------------------------------------------------------
@router.get("/stats")
def get_maintenance_stats(db: Session = Depends(get_db)):
    """Compute global stats and per-equipment-type summaries."""

    subquery = (
        db.query(
            Maintenance.equipment_name,
            func.max(Maintenance.timestamp).label("max_time")
        ).group_by(Maintenance.equipment_name).subquery()
    )

    latest_records = (
        db.query(Maintenance)
        .join(
            subquery,
            (Maintenance.equipment_name == subquery.c.equipment_name) &
            (Maintenance.timestamp == subquery.c.max_time)
        )
        .all()
    )

    normal = watch = critical = 0
    total_health = 0
    by_type = {}

    for rec in latest_records:

        # Count by status
        if rec.status == "normal":
            normal += 1
        elif rec.status == "watch":
            watch += 1
        elif rec.status == "critical":
            critical += 1

        total_health += rec.health_score

        # Aggregate per equipment type
        et = rec.equipment_type
        if et not in by_type:
            by_type[et] = {"count": 0, "avg_health": 0}
        by_type[et]["count"] += 1

    # Compute averages
    total = len(latest_records)
    avg_health = total_health / total if total > 0 else 0

    return {
        "total_equipment": total,
        "normal": normal,
        "watch": watch,
        "critical": critical,
        "average_health": avg_health,
        "by_type": by_type
    }


# -------------------------------------------------------------------
# 4️⃣ GET: Alerts (Watch + Critical)
# -------------------------------------------------------------------
@router.get("/alerts")
def get_maintenance_alerts(db: Session = Depends(get_db)):
    """Return watch/critical equipments based on latest records."""
    two_hours_ago = datetime.utcnow() - timedelta(hours=2)

    subquery = (
        db.query(
            Maintenance.equipment_name,
            func.max(Maintenance.timestamp).label("max_time")
        ).group_by(Maintenance.equipment_name).subquery()
    )

    latest = (
        db.query(Maintenance)
        .join(
            subquery,
            (Maintenance.equipment_name == subquery.c.equipment_name) &
            (Maintenance.timestamp == subquery.c.max_time)
        )
        .filter(Maintenance.timestamp >= two_hours_ago)
        .filter(Maintenance.status.in_(["watch", "critical"]))
        .all()
    )

    alerts = [{
        "equipment_name": rec.equipment_name,
        "equipment_type": rec.equipment_type,
        "location": rec.location,
        "health_score": rec.health_score,
        "rul": rec.rul,
        "status": rec.status,
        "timestamp": rec.timestamp
    } for rec in latest]

    alerts.sort(key=lambda x: x["health_score"])
    return {"alerts": alerts, "count": len(alerts)}


# -------------------------------------------------------------------
# 5️⃣ GET: ML Prediction for a Specific Equipment
# -------------------------------------------------------------------
@router.get("/predict/{equipment_name}")
def predict_equipment_failure(equipment_name: str, db: Session = Depends(get_db)):
    """Predict equipment failure using XGBoost with safer logic."""

    history = (
        db.query(Maintenance)
        .filter(Maintenance.equipment_name == equipment_name)
        .order_by(desc(Maintenance.timestamp))
        .limit(10)
        .all()
    )

    if len(history) < 3:
        raise HTTPException(400, "Not enough historical data to predict failure.")

    latest = history[0]

    # Build feature vector (normalized)
    features = [
        latest.health_score / 100,
        latest.rul / 365,
        1 if latest.status == "critical" else 0,
        1 if latest.status == "watch" else 0
    ]

    try:
        predictor = get_predictor()

        # Get failure probability (method returns float directly)
        prob = predictor.predict_proba(features)
        fail = predict_failure(features)

        # Optional extended model support
        health_pred = getattr(predictor, "predict_health_score", lambda x: None)([features])
        rul_pred = getattr(predictor, "predict_rul", lambda x: None)([features])

        return {
            "equipment_name": equipment_name,
            "will_fail": bool(fail),
            "failure_probability": float(prob),
            "predicted_health_score": health_pred,
            "predicted_rul_days": rul_pred,
            "recommendation": "⚠️ Maintenance Required" if fail else "✔ Stable — Keep Monitoring"
        }

    except Exception as e:
        raise HTTPException(500, f"ML Prediction Error: {str(e)}")


# -------------------------------------------------------------------
# 6️⃣ POST: Create New Maintenance Record
# -------------------------------------------------------------------
@router.post("/", response_model=MaintenanceResponse)
def create_maintenance_record(maintenance_data: MaintenanceCreate, db: Session = Depends(get_db)):
    record = Maintenance(**maintenance_data.dict())
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


# -------------------------------------------------------------------
# 7️⃣ POST: Simulate Data (Demo)
# -------------------------------------------------------------------
@router.post("/simulate")
def simulate_maintenance_data(db: Session = Depends(get_db)):
    """Generate demo records with realistic conditions."""

    equipment_templates = [
        ("AC Unit A", "AC", "Block A"),
        ("AC Unit B", "AC", "Block A"),
        ("AC Unit C", "AC", "Block B"),
        ("Elevator 1", "Elevator", "Block A"),
        ("Elevator 2", "Elevator", "Block B"),
        ("Water Pump 1", "Pump", "Block C"),
        ("Water Pump 2", "Pump", "Block C"),
        ("Generator 1", "Generator", "Block A"),
        ("HVAC Unit 1", "HVAC", "Block B"),
        ("HVAC Unit 2", "HVAC", "Block C"),
    ]

    created = []

    for name, etype, loc in equipment_templates:
        health = random.randint(35, 100)

        status = (
            "normal" if health >= 70 else
            "watch" if health >= 45 else
            "critical"
        )

        rul_days = int((health / 100) * 365)
        failure_prob = round((100 - health) / 100, 2)

        record = Maintenance(
            equipment_name=name,
            equipment_type=etype,
            location=loc,
            health_score=health,
            rul=rul_days,
            status=status,
            failure_probability=failure_prob,
            timestamp=datetime.utcnow()
        )

        db.add(record)
        created.append(name)

    db.commit()
    return {"created_count": len(created), "equipment": created}
