"""
SmartCampus Backend - FastAPI Application Entry Point
AI-powered campus analytics backend with real-time processing
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import APP_TITLE, APP_VERSION
from app.database import init_db
from app.routers import footfall, waste, water, occupancy, maintenance
from app.utils.scheduler import start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler"""
    # Startup
    print("Starting SmartCampus Backend...")
    
    # Initialize database
    init_db()
    print("Database initialized")
    
    # Start background scheduler
    try:
        start_scheduler()
        print("Background scheduler started")
    except Exception as e:
        print(f"Warning: Could not start scheduler: {e}")
    
    yield
    
    # Shutdown
    print("Shutting down SmartCampus Backend...")
    try:
        stop_scheduler()
        print("Background scheduler stopped")
    except Exception as e:
        print(f"Warning: Error stopping scheduler: {e}")


# Create FastAPI app
app = FastAPI(
    title=APP_TITLE,
    description="AI-powered campus analytics backend with real-time footfall tracking, waste management, water consumption monitoring, space occupancy analysis, and predictive maintenance",
    version=APP_VERSION,
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(footfall.router)
app.include_router(waste.router)
app.include_router(water.router)
app.include_router(occupancy.router)
app.include_router(maintenance.router)


# Root endpoint
@app.get("/")
def home():
    """Root endpoint"""
    return {
        "message": "SmartCampus API Running 🚀",
        "version": APP_VERSION,
        "docs": "/docs",
        "redoc": "/redoc"
    }


# Health check endpoint
@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "SmartCampus Backend"
    }


# API info endpoint
@app.get("/api")
def api_info():
    """API information"""
    return {
        "title": APP_TITLE,
        "version": APP_VERSION,
        "endpoints": {
            "footfall": "/footfall",
            "waste": "/waste",
            "water": "/water",
            "occupancy": "/occupancy",
            "maintenance": "/maintenance"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
