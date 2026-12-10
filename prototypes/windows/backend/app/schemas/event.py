from pydantic import BaseModel, Field
from typing import List, Optional, Any, Dict
from enum import Enum
from datetime import datetime


class EventSeverity(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class EventType(str, Enum):
    HUMAN_DETECTED = "HUMAN_DETECTED"
    VEHICLE_DETECTED = "VEHICLE_DETECTED"
    FACE_DETECTED = "FACE_DETECTED"
    ANPR_READ = "ANPR_READ"
    PERIMETER_BREACH = "PERIMETER_BREACH"
    TRIPWIRE_CROSSED = "TRIPWIRE_CROSSED"
    LOITERING = "LOITERING"
    ERRATIC_MOVEMENT = "ERRATIC_MOVEMENT"
    CROWD_THRESHOLD = "CROWD_THRESHOLD"
    ABANDONED_OBJECT = "ABANDONED_OBJECT"
    WRONG_WAY = "WRONG_WAY"
    STOPPED_VEHICLE = "STOPPED_VEHICLE"
    NIGHT_GATHERING = "NIGHT_GATHERING"
    WATCHLIST_MATCH = "WATCHLIST_MATCH"
    THREAT_DETECTED = "THREAT_DETECTED"


class EventCreate(BaseModel):
    event_type: EventType
    rule_id: str
    severity: EventSeverity
    camera_id: str
    camera_location: str
    zone_id: Optional[str] = None
    track_id: Optional[str] = None
    object_class: str
    detection_confidence: float
    bounding_box: List[float]
    trajectory_summary: Optional[List[List[float]]] = None
    active_model_profile: str
    model_version: str
    source_type: str
    original_snapshot_path: Optional[str] = None
    annotated_snapshot_path: Optional[str] = None
    video_evidence_clip_path: Optional[str] = None
    evidence_sha256: Optional[str] = None


class OperatorActionLog(BaseModel):
    action: str
    timestamp_utc: datetime
    operator_id: str
    notes: Optional[str] = None


class EventResponse(BaseModel):
    event_id: str
    event_type: EventType
    rule_id: str
    severity: EventSeverity
    timestamp_utc: datetime
    camera_id: str
    camera_location: str
    zone_id: Optional[str] = None
    track_id: Optional[str] = None
    object_class: str
    detection_confidence: float
    bounding_box: List[float]
    trajectory_summary: Optional[List[List[float]]] = None
    active_model_profile: str
    model_version: str
    source_type: str
    original_snapshot_path: Optional[str] = None
    annotated_snapshot_path: Optional[str] = None
    video_evidence_clip_path: Optional[str] = None
    evidence_sha256: Optional[str] = None
    review_status: str = Field(pattern="^(new|acknowledged|escalated|closed)$")
    operator_action_log: List[OperatorActionLog] = Field(default_factory=list)


class EventUpdate(BaseModel):
    review_status: Optional[str] = Field(None, pattern="^(acknowledged|escalated|closed)$")
    action_log: Optional[OperatorActionLog] = None


class EventFilter(BaseModel):
    event_type: Optional[EventType] = None
    severity: Optional[EventSeverity] = None
    camera_id: Optional[str] = None
    review_status: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None