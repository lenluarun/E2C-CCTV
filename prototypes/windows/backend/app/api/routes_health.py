from fastapi import APIRouter
from pydantic import BaseModel
from typing import Dict, Any, List

router = APIRouter(prefix="/api/v1")

class HealthStatus(BaseModel):
    status: str
    model_loaded: bool
    cameras: Dict[str, int]
    uptime: float
    connected_clients: int
    gpu_available: bool
    detection_backend: str

class Capabilities(BaseModel):
    face_detection: bool
    face_recognition: bool
    anpr: bool
    vlm: bool
    deepstream: bool
    tensorrt: bool

class Metrics(BaseModel):
    frames_processed: int
    total_detections: int
    total_alerts: int
    avg_inference_ms: float
    camera_fps: float
    active_tracks: int
    uptime: float

class ModelProfileUpdate(BaseModel):
    profile: str

@router.get("/health", response_model=HealthStatus, description="System health check")
async def get_health():
    return HealthStatus(
        status="ok",
        model_loaded=False,
        cameras={"online": 1, "offline": 0, "reconnecting": 0},
        uptime=0.0,
        connected_clients=0,
        gpu_available=False,
        detection_backend="MockDetector"
    )

@router.get("/system/capabilities", response_model=Capabilities, description="List enabled features based on config flags")
async def get_capabilities():
    return Capabilities(
        face_detection=True,
        face_recognition=False,
        anpr=True,
        vlm=True,
        deepstream=False,
        tensorrt=False
    )

@router.get("/metrics", response_model=Metrics, description="System metrics from metrics collector")
async def get_metrics():
    return Metrics(
        frames_processed=0,
        total_detections=0,
        total_alerts=0,
        avg_inference_ms=0.0,
        camera_fps=0.0,
        active_tracks=0,
        uptime=0.0
    )

@router.get("/config/model-profiles", description="List available detection profiles")
async def get_model_profiles():
    return {"profiles": ["fast", "accurate"]}

@router.patch("/config/model-profile", description="Update active detection profile")
async def update_model_profile(update: ModelProfileUpdate):
    return {"status": "updated", "profile": update.profile}
