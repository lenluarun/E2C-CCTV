from __future__ import annotations

from typing import Any, Dict, List, Optional, Union
from enum import Enum
from datetime import datetime
from pydantic import BaseModel, Field

from .event import EventSeverity, EventType


class Event(BaseModel):
    """Backward-compatible Event class matching old schema."""
    event_id: str
    event_type: EventType
    severity: EventSeverity
    camera_id: str
    description: str = ""
    timestamp_utc: datetime
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        arbitrary_types_allowed = True


class EventCreate(BaseModel):
    """Backward-compatible EventCreate matching old schema."""
    event_type: Union[EventType, str]
    severity: Union[EventSeverity, str]
    camera_id: str
    description: str = ""
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        arbitrary_types_allowed = True


class EventUpdate(BaseModel):
    """Backward-compatible EventUpdate."""
    status: Optional[str] = None
    severity: Optional[Union[EventSeverity, str]] = None
    notes: Optional[str] = None

    class Config:
        arbitrary_types_allowed = True


class EventSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class EventType(str, Enum):
    INTRUSION = "intrusion"
    LOITERING = "loitering"
    WRONG_WAY = "wrong_way"
    ABANDONED_OBJECT = "abandoned_object"