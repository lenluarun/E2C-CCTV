import asyncio
import logging
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.core.camera_manager import CameraManager
from backend.app.analytics.detector import YOLODetector, RTDETRDetector
from backend.app.analytics.tracker import ObjectTracker
from backend.app.analytics.geofence_engine import GeofenceEngine
from backend.app.analytics.event_engine import EventEngine
from backend.app.analytics.night_vision import NightVisionProcessor
from backend.app.analytics.anpr_service import ANPRService
from backend.app.analytics.face_service import FaceService
from backend.app.api.routes_v1 import router as v1_router

# Initialize components
camera_manager = CameraManager.get_instance()
detector_available = False
tracker = ObjectTracker(max_age=30, min_hits=3, iou_threshold=0.3)
geofence_engine = GeofenceEngine()
event_engine = EventEngine()
night_vision = NightVisionProcessor(mode="adaptive")
anpr_service = ANPRService(enabled=False)  # Feature flag controlled
face_service = FaceService(enabled=False)  # Feature flag controlled

# Try to load detector
try:
    import torch
    from backend.app.analytics.detector import YOLODetector
    detector = YOLODetector(model_size="n", device="cpu")
    detector_available = True
    logger.info("YOLO detector loaded successfully")
except Exception as e:
    logger.warning(f"Could not load YOLO detector: {e}")
    detector_available = False

try:
    from backend.app.analytics.detector import RTDETRDetector
    rtdetr_detector = RTDETRDetector(model_name="rtdetr-l", device="cpu")
    logger.info("RT-DETR detector loaded successfully")
except Exception as e:
    logger.warning(f"Could not load RT-DETR detector: {e}")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(
    title="CCTV Surveillance Platform - SIH 2026",
    description="Edge-to-cloud surveillance platform for Smart India Hackathon 2026, Problem Statement ID 26187",
    version="2.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include versioned API routes
app.include_router(v1_router)


@app.on_event("startup")
async def startup():
    logger.info("CCTV Surveillance Platform starting up...")
    logger.info(f"Detector available: {detector_available}")
    logger.info(f"Cameras registered: {len(camera_manager.cameras)}")
    logger.info(f"Geofence rules: {len(geofence_engine.rules)}")
    logger.info(f"Event engine initialized")


@app.on_event("shutdown")
async def shutdown():
    logger.info("Shutting down CCTV Surveillance Platform...")
    camera_manager.stop_all()
    logger.info("All camera streams stopped")


# Root endpoint
@app.get("/")
async def root():
    return {
        "message": "CCTV Surveillance Platform API",
        "version": "2.0.0",
        "status": "operational",
        "docs": "/docs",
        "health": "/api/v1/health"
    }


# Debug endpoint
@app.get("/debug/status")
async def debug_status():
    """Debug endpoint showing system status."""
    return {
        "detector_available": detector_available,
        "camera_count": len(camera_manager.cameras),
        "active_streams": sum(1 for c in camera_manager.cameras.values() if c.is_running),
        "geofence_rules": len(geofence_engine.rules),
        "event_engine": "initialized",
        "night_vision": "initialized",
        "anpr_service": anpr_service.enabled,
        "face_service": face_service.enabled
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)