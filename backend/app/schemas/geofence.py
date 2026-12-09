from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum


class GeofenceType(str, Enum):
    polygon = "polygon"
    line = "line"
    directional_line = "directional_line"
    corridor = "corridor"
    no_stop_zone = "no_stop_zone"
    observation_zone = "observation_zone"


class GeofenceConfig(BaseModel):
    geofence_id: str
    name: str
    type: GeofenceType
    normalized_coordinates: List[List[float]]
    allowed_classes: List[str]
    active_schedule: Dict[str, Any]
    minimum_confidence: float
    severity: str
    cooldown_seconds: int
    direction_vector: Optional[List[float]] = None
    dwell_time_threshold: Optional[float] = None
    enabled: bool = True


class GeofenceCreate(BaseModel):
    name: str
    type: GeofenceType
    normalized_coordinates: List[List[float]]
    allowed_classes: List[str] = Field(default_factory=list)
    active_schedule: Dict[str, Any] = Field(default_factory=dict)
    minimum_confidence: float = 0.5
    severity: str = "INFO"
    cooldown_seconds: int = 30
    direction_vector: Optional[List[float]] = None
    dwell_time_threshold: Optional[float] = None
    enabled: bool = True


class GeofenceUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[GeofenceType] = None
    normalized_coordinates: Optional[List[List[float]]] = None
    allowed_classes: Optional[List[str]] = None
    active_schedule: Optional[Dict[str, Any]] = None
    minimum_confidence: Optional[float] = None
    severity: Optional[str] = None
    cooldown_seconds: Optional[int] = None
    direction_vector: Optional[List[float]] = None
    dwell_time_threshold: Optional[float] = None
    enabled: Optional[bool] = None


class GeofenceResponse(GeofenceConfig):
    pass


class GeofenceRule(BaseModel):
    """Geofence rule for geofence engine compatibility."""
    id: str
    name: str
    rule_type: GeofenceType
    normalized_coordinates: List[List[float]]
    allowed_classes: List[str] = Field(default_factory=list)
    active_schedule: Dict[str, Any] = Field(default_factory=dict)
    minimum_confidence: float = 0.5
    severity: str = "INFO"
    cooldown_seconds: int = 30
    direction_vector: Optional[List[float]] = None
    dwell_time_threshold: Optional[float] = None
    enabled: bool = True