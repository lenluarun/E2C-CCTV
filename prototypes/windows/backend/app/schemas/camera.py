from pydantic import BaseModel, Field, HttpUrl
from typing import List, Optional
from enum import Enum


class CameraSourceType(str, Enum):
    rgb = "rgb"
    ir = "ir"
    thermal = "thermal"


class ConnectionStatus(str, Enum):
    online = "online"
    offline = "offline"
    reconnecting = "reconnecting"
    error = "error"


class CameraConfig(BaseModel):
    camera_id: str
    display_name: str
    source_url: str
    source_type: CameraSourceType
    location_name: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    target_fps: int = 30
    enabled_modules: List[str] = Field(default_factory=list)
    detector_profile: str
    connection_status: ConnectionStatus = ConnectionStatus.offline
    active_geofences: List[str] = Field(default_factory=list)


class CameraCreate(BaseModel):
    display_name: str
    source_url: str
    source_type: CameraSourceType
    location_name: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    target_fps: int = 30
    enabled_modules: List[str] = Field(default_factory=list)
    detector_profile: str


class CameraUpdate(BaseModel):
    display_name: Optional[str] = None
    source_url: Optional[str] = None
    source_type: Optional[CameraSourceType] = None
    location_name: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    target_fps: Optional[int] = None
    enabled_modules: Optional[List[str]] = None
    detector_profile: Optional[str] = None
    active_geofences: Optional[List[str]] = None


class CameraResponse(CameraConfig):
    pass


class CameraStatus(BaseModel):
    connection_status: ConnectionStatus