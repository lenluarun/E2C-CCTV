from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional

router = APIRouter(prefix="/api/v1")

class CameraCreate(BaseModel):
    name: str
    source: str
    username: Optional[str] = None
    password: Optional[str] = None
    fps_target: int = 30
    resolution: Optional[List[int]] = None

class CameraStatus(BaseModel):
    camera_id: str
    name: str
    status: str
    fps: float

@router.get("/cameras", response_model=List[CameraStatus], description="List all cameras with status")
async def list_cameras():
    return []

@router.post("/cameras", response_model=CameraStatus, description="Add camera")
async def add_camera(camera: CameraCreate):
    return CameraStatus(camera_id="cam_1", name=camera.name, status="offline", fps=0.0)

@router.get("/cameras/{camera_id}", response_model=CameraStatus, description="Get camera details")
async def get_camera(camera_id: str):
    return CameraStatus(camera_id=camera_id, name="Unknown", status="offline", fps=0.0)

@router.patch("/cameras/{camera_id}", response_model=CameraStatus, description="Update camera")
async def update_camera(camera_id: str, camera: CameraCreate):
    return CameraStatus(camera_id=camera_id, name=camera.name, status="offline", fps=0.0)

@router.delete("/cameras/{camera_id}", description="Remove camera")
async def remove_camera(camera_id: str):
    return {"status": "deleted"}

@router.post("/cameras/{camera_id}/start", description="Start camera stream")
async def start_camera(camera_id: str):
    return {"status": "started"}

@router.post("/cameras/{camera_id}/stop", description="Stop camera stream")
async def stop_camera(camera_id: str):
    return {"status": "stopped"}

@router.post("/cameras/{camera_id}/snapshot", description="Capture and return current frame as JPEG")
async def snapshot_camera(camera_id: str):
    return {"snapshot": "base64_encoded_jpeg_here"}
