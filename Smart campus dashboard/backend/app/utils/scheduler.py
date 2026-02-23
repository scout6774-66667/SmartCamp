"""
Background Scheduler
Automated data processing and model inference
"""

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# Global scheduler instance
scheduler: Optional[BackgroundScheduler] = None


def process_footfall():
    """Process footfall data from video streams"""
    try:
        from app.utils.video_stream import get_stream
        from app.services.detection_yolo import detect_people
        from app.database import SessionLocal
        from app.models.footfall import Footfall
        from datetime import datetime
        
        # Get video stream
        stream = get_stream("gate_1")
        if stream is None:
            logger.warning("No video stream available for footfall processing")
            return
        
        # Read frame and detect
        frame = stream.read()
        if frame is not None:
            count, _ = detect_people(frame)
            
            # Save to database
            db = SessionLocal()
            try:
                footfall = Footfall(
                    count=count,
                    gate="gate_1",
                    density=count / 100.0 if count > 0 else 0.0,
                    peak_hour=11 <= datetime.now().hour <= 14,
                    timestamp=datetime.utcnow()
                )
                db.add(footfall)
                db.commit()
                logger.info(f"Footfall recorded: {count}")
            finally:
                db.close()
        
        stream.release()
    except Exception as e:
        logger.error(f"Error processing footfall: {e}")


def process_water():
    """Process water usage data"""
    try:
        from app.database import SessionLocal
        from app.models.water import Water
        from app.services.isolation_forest import detect_leakage
        from datetime import datetime
        import random
        
        # Simulate water usage reading
        usage = random.uniform(500, 2000)  # Liters
        building = random.choice(["Block A", "Block B", "Block C"])
        
        # Get historical data for leak detection
        db = SessionLocal()
        try:
            recent_data = db.query(Water).filter(
                Water.building == building
            ).order_by(Water.timestamp.desc()).limit(10).all()
            
            historical = [r.usage for r in recent_data]
            historical.append(usage)
            
            # Detect leakage
            leakage = detect_leakage(historical) if len(historical) > 5 else False
            
            # Save reading
            water = Water(
                usage=usage,
                building=building,
                leakage=leakage,
                timestamp=datetime.utcnow()
            )
            db.add(water)
            db.commit()
            logger.info(f"Water usage recorded: {usage}L for {building}, leak={leakage}")
        finally:
            db.close()
    except Exception as e:
        logger.error(f"Error processing water data: {e}")


def process_waste():
    """Process waste bin data"""
    try:
        from app.database import SessionLocal
        from app.models.waste import Waste
        from datetime import datetime
        import random
        
        # Simulate bin reading
        bin_id = f"BIN-{random.randint(1, 42):03d}"
        fill_level = random.randint(0, 100)
        
        # Determine status
        if fill_level >= 80:
            status = "critical"
        elif fill_level >= 60:
            status = "warning"
        else:
            status = "normal"
        
        db = SessionLocal()
        try:
            waste = Waste(
                bin_id=bin_id,
                fill_level=fill_level,
                status=status,
                timestamp=datetime.utcnow()
            )
            db.add(waste)
            db.commit()
            logger.info(f"Waste recorded: {bin_id} - {fill_level}%")
        finally:
            db.close()
    except Exception as e:
        logger.error(f"Error processing waste data: {e}")


def process_maintenance():
    """Process equipment maintenance data"""
    try:
        from app.database import SessionLocal
        from app.models.maintenance import Maintenance
        from app.services.xgboost_model import get_health_score
        from datetime import datetime
        import random
        
        # Equipment list
        equipment_types = ["AC Unit", "Elevator", "Water Pump", "Generator", "HVAC"]
        locations = ["Block A", "Block B", "Block C", "Block D"]
        
        # Simulate sensor readings
        features = [random.uniform(0, 100) for _ in range(10)]
        
        # Get health prediction
        health = get_health_score(features)
        
        # Determine status
        if health >= 70:
            status = "normal"
        elif health >= 40:
            status = "watch"
        else:
            status = "critical"
        
        equipment_name = f"{random.choice(equipment_types)} {random.randint(1, 10)}"
        
        db = SessionLocal()
        try:
            maintenance = Maintenance(
                equipment_name=equipment_name,
                equipment_type=equipment_types[0],
                location=random.choice(locations),
                health_score=health,
                rul=random.randint(30, 365),
                status=status,
                timestamp=datetime.utcnow()
            )
            db.add(maintenance)
            db.commit()
            logger.info(f"Maintenance recorded: {equipment_name} - health={health}")
        finally:
            db.close()
    except Exception as e:
        logger.error(f"Error processing maintenance data: {e}")


def start_scheduler():
    """Start the background scheduler"""
    global scheduler
    
    if scheduler is not None:
        logger.warning("Scheduler already running")
        return
    
    scheduler = BackgroundScheduler()
    
    # Add jobs
    scheduler.add_job(
        process_footfall,
        trigger=IntervalTrigger(seconds=30),
        id="footfall_job",
        name="Process footfall data",
        replace_existing=True
    )
    
    scheduler.add_job(
        process_water,
        trigger=IntervalTrigger(seconds=60),
        id="water_job",
        name="Process water usage",
        replace_existing=True
    )
    
    scheduler.add_job(
        process_waste,
        trigger=IntervalTrigger(seconds=120),
        id="waste_job",
        name="Process waste data",
        replace_existing=True
    )
    
    scheduler.add_job(
        process_maintenance,
        trigger=IntervalTrigger(seconds=300),
        id="maintenance_job",
        name="Process maintenance data",
        replace_existing=True
    )
    
    scheduler.start()
    logger.info("Background scheduler started")


def stop_scheduler():
    """Stop the background scheduler"""
    global scheduler
    
    if scheduler is not None:
        scheduler.shutdown()
        scheduler = None
        logger.info("Background scheduler stopped")
