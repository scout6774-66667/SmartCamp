# SmartCampus Backend

FastAPI-powered backend for the SmartCampus AI analytics platform.

## Features

- **Real-time Footfall Detection** - YOLOv8 people detection from RTSP streams
- **Smart Waste Management** - Bin fill-level monitoring and alerts
- **Water Analytics** - ARIMA forecasting and leak detection
- **Space Occupancy** - Room utilization tracking
- **Predictive Maintenance** - XGBoost-based equipment failure prediction

## Requirements

- Python 3.8+
- See `requirements.txt` for dependencies

## Installation

1. Navigate to the backend directory:
```
bash
cd backend
```

2. Create a virtual environment:
```
bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```
bash
pip install -r requirements.txt
```

4. Copy environment variables:
```
bash
cp .env.example .env
```

5. (Optional) Download AI/ML models:
- YOLOv8: `yolov8n.pt` (auto-downloaded on first run)
- LSTM: Place `models/lstm_footfall.h5` in models directory
- XGBoost: Place `models/equipment_failure.json` in models directory

## Running the Server

### Development
```
bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Production
```
bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

## API Documentation

Once running, access:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## API Endpoints

| Module | Endpoint | Description |
|--------|----------|-------------|
| Footfall | `GET /footfall` | Get footfall data |
| Footfall | `GET /footfall/stats` | Get statistics |
| Footfall | `GET /footfall/forecast` | LSTM-based forecast |
| Waste | `GET /waste` | Get waste bin data |
| Waste | `GET /waste/bins` | Get bin status |
| Waste | `GET /waste/alerts` | Get critical alerts |
| Water | `GET /water` | Get water usage data |
| Water | `GET /water/forecast` | ARIMA-based forecast |
| Water | `GET /water/leakage` | Leak detection |
| Occupancy | `GET /occupancy` | Get occupancy data |
| Occupancy | `GET /occupancy/rooms` | Get room status |
| Occupancy | `GET /occupancy/available` | Find available rooms |
| Maintenance | `GET /maintenance` | Get maintenance data |
| Maintenance | `GET /maintenance/equipment` | Get equipment status |
| Maintenance | `GET /maintenance/predict/{name}` | Failure prediction |

## Background Processing

The scheduler runs automatically:
- Footfall: Every 30 seconds
- Water: Every 60 seconds
- Waste: Every 2 minutes
- Maintenance: Every 5 minutes

## Project Structure

```
backend/
├── app/
│   ├── main.py           # FastAPI entry point
│   ├── config.py         # Configuration
│   ├── database.py       # Database setup
│   ├── models/           # SQLAlchemy models
│   ├── schemas/          # Pydantic schemas
│   ├── routers/          # API routes
│   ├── services/         # AI/ML services
│   └── utils/            # Utilities
├── requirements.txt
└── .env.example
```

## License

MIT
