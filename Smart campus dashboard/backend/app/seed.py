"""
Seed script to generate sample data for the SmartCampus dashboard
"""
from datetime import datetime, timedelta
import random
from app.database import SessionLocal
from app.models.footfall import Footfall
from app.models.water import Water
from app.models.waste import Waste
from app.models.occupancy import Occupancy
from app.models.maintenance import Maintenance


def seed_footfall(db):
    """Generate footfall sample data"""
    gates = ["Gate 1", "Gate 2", "Gate 3", "Cafeteria", "Library"]
    
    # Check if data already exists
    existing = db.query(Footfall).first()
    if existing:
        print("Footfall data already exists, skipping...")
        return
    
    base_counts = [120, 180, 350, 520, 680, 730, 610, 590, 847, 760, 620, 450, 280, 95]
    
    for i, gate in enumerate(gates):
        for j, hour in enumerate(range(6, 20)):
            timestamp = datetime.utcnow() - timedelta(hours=j)
            count = base_counts[j] + random.randint(-50, 50)
            
            record = Footfall(
                timestamp=timestamp,
                count=count,
                gate=gate,
                density=random.uniform(0.2, 0.9),
                peak_hour=count > 600,
                zone=f"Zone {i+1}"
            )
            db.add(record)
    
    db.commit()
    print(f"Created footfall data for {len(gates)} gates")


def seed_water(db):
    """Generate water usage sample data"""
    buildings = ["Hostel A", "Hostel C", "Academic Block", "Cafeteria"]
    
    existing = db.query(Water).first()
    if existing:
        print("Water data already exists, skipping...")
        return
    
    base_usage = {
        "Hostel A": 18000,
        "Hostel C": 34000,
        "Academic Block": 12000,
        "Cafeteria": 22900
    }
    
    for building in buildings:
        for i in range(24):
            timestamp = datetime.utcnow() - timedelta(hours=i)
            usage = base_usage[building] / 24 + random.randint(-500, 500)
            
            record = Water(
                timestamp=timestamp,
                usage=usage,
                building=building,
                leakage=building == "Hostel C" and i < 3,
                flow_rate=random.uniform(10, 50),
                pressure=random.uniform(40, 80)
            )
            db.add(record)
    
    db.commit()
    print(f"Created water data for {len(buildings)} buildings")


def seed_waste(db):
    """Generate waste bin sample data"""
    bin_locations = [
        ("C1", "Cafeteria"), ("C2", "Cafeteria"),
        ("H1", "Hostel A"), ("H2", "Hostel A"), ("H3", "Hostel Block"),
        ("A1", "Academic"), ("A2", "Academic"),
        ("L1", "Library")
    ]
    
    existing = db.query(Waste).first()
    if existing:
        print("Waste data already exists, skipping...")
        return
    
    for bin_id, location in bin_locations:
        fill_level = random.randint(20, 95)
        status = "critical" if fill_level > 85 else "warning" if fill_level > 70 else "normal"
        
        record = Waste(
            bin_id=bin_id,
            fill_level=fill_level,
            status=status,
            location=location,
            last_pickup=datetime.utcnow() - timedelta(days=random.randint(1, 7))
        )
        db.add(record)
    
    db.commit()
    print(f"Created waste data for {len(bin_locations)} bins")


def seed_occupancy(db):
    """Generate room occupancy sample data"""
    rooms = [
        ("Lab 204", "Laboratory", 30),
        ("Seminar Hall B", "Seminar Hall", 80),
        ("Room 101", "Classroom", 40),
        ("Room 203", "Classroom", 40),
        ("Library", "Library", 100),
        ("Lab 105", "Laboratory", 25),
        ("Room 301", "Classroom", 35),
        ("Conference Room", "Meeting Room", 15)
    ]
    
    existing = db.query(Occupancy).first()
    if existing:
        print("Occupancy data already exists, skipping...")
        return
    
    for room_name, room_type, capacity in rooms:
        occupancy = random.randint(0, capacity)
        occupancy_status = "occupied" if occupancy > capacity * 0.7 else "available" if occupancy == 0 else "partial"
        
        record = Occupancy(
            room_name=room_name,
            room_type=room_type,
            capacity=capacity,
            current_occupancy=occupancy,
            occupancy_status=occupancy_status,
            timestamp=datetime.utcnow()
        )
        db.add(record)
    
    db.commit()
    print(f"Created occupancy data for {len(rooms)} rooms")


def seed_maintenance(db):
    """Generate maintenance equipment sample data"""
    equipment = [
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
    
    existing = db.query(Maintenance).first()
    if existing:
        print("Maintenance data already exists, skipping...")
        return
    
    for name, etype, location in equipment:
        health = random.randint(35, 100)
        status = "normal" if health >= 70 else "watch" if health >= 45 else "critical"
        
        record = Maintenance(
            equipment_name=name,
            equipment_type=etype,
            location=location,
            health_score=health,
            rul=int((health / 100) * 365),
            status=status,
            failure_probability=round((100 - health) / 100, 2),
            last_maintenance=datetime.utcnow() - timedelta(days=random.randint(1, 30)),
            next_maintenance=datetime.utcnow() + timedelta(days=random.randint(7, 90)),
            timestamp=datetime.utcnow()
        )
        db.add(record)
    
    db.commit()
    print(f"Created maintenance data for {len(equipment)} equipment")


def seed_all():
    """Run all seed functions"""
    db = SessionLocal()
    try:
        print("Seeding database...")
        seed_footfall(db)
        seed_water(db)
        seed_waste(db)
        seed_occupancy(db)
        seed_maintenance(db)
        print("Database seeding completed!")
    finally:
        db.close()


if __name__ == "__main__":
    seed_all()
