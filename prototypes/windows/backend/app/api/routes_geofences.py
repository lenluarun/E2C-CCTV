from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional

router = APIRouter(prefix="/api/v1")

class GeofenceCreate(BaseModel):
    name: str
    points: List[List[float]]
    severity: str = "WARNING"
    active: bool = True

class GeofenceStatus(GeofenceCreate):
    geofence_id: str

@router.get("/geofences", response_model=List[GeofenceStatus], description="List all geofences")
async def list_geofences():
    return []

@router.post("/geofences", response_model=GeofenceStatus, description="Create geofence")
async def create_geofence(geofence: GeofenceCreate):
    return GeofenceStatus(geofence_id="geo_1", **geofence.dict())

@router.patch("/geofences/{geofence_id}", response_model=GeofenceStatus, description="Update geofence")
async def update_geofence(geofence_id: str, geofence: GeofenceCreate):
    return GeofenceStatus(geofence_id=geofence_id, **geofence.dict())

@router.delete("/geofences/{geofence_id}", description="Delete geofence with confirmation required")
async def delete_geofence(geofence_id: str, confirm: bool = False):
    if not confirm:
        return {"status": "requires confirmation"}
    return {"status": "deleted"}
