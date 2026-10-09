from pydantic import BaseModel, Field
from typing import List, Optional, Any
from enum import Enum
from datetime import datetime


class SearchJobStatus(str, Enum):
    queued = "queued"
    running = "running"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"


class ImageSource(str, Enum):
    live = "live"
    event = "event"
    upload = "upload"
    keyframe = "keyframe"


class SearchRequest(BaseModel):
    camera_id: Optional[str] = None
    event_id: Optional[str] = None
    query: str
    image_source: ImageSource
    date_range: Optional[List[datetime]] = None


class SearchResult(BaseModel):
    bounding_boxes: List[List[float]]
    confidence_scores: List[float]
    query: str


class SearchJobResponse(BaseModel):
    job_id: str
    status: SearchJobStatus
    results: List[SearchResult] = Field(default_factory=list)
    created_at: datetime
    completed_at: Optional[datetime] = None
    error: Optional[str] = None