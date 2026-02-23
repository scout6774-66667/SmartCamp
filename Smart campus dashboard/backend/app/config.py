import os
from dotenv import load_dotenv

load_dotenv()

# Database Configuration
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./smartcampus.db")

# RTSP Camera URLs
RTSP_URLS = {
    "gate_1": os.getenv("RTSP_GATE_1", "rtsp://camera1:554/stream"),
    "gate_2": os.getenv("RTSP_GATE_2", "rtsp://camera2:554/stream"),
    "gate_3": os.getenv("RTSP_GATE_3", "rtsp://camera3:554/stream"),
}

# AI/ML Model Paths
MODEL_PATHS = {
    "yolo": os.getenv("YOLO_MODEL", "yolov8n.pt"),
    "lstm_footfall": os.getenv("LSTM_FOOTFALL_MODEL", "models/lstm_footfall.h5"),
    "xgboost_maintenance": os.getenv("XGBOOST_MODEL", "models/equipment_failure.json"),
}

# Alert Thresholds
THRESHOLDS = {
    "footfall_alert": int(os.getenv("FOOTFALL_ALERT", "800")),
    "water_usage_alert": int(os.getenv("WATER_USAGE_ALERT", "100000")),
    "bin_alert_level": int(os.getenv("BIN_ALERT_LEVEL", "80")),
    "refresh_interval": int(os.getenv("REFRESH_INTERVAL", "30")),
}

# App Settings
APP_TITLE = "SmartCampus Backend"
APP_VERSION = "2.0"
DEBUG = os.getenv("DEBUG", "True").lower() == "true"
