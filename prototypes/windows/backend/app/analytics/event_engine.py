import hashlib
import json
import time
import base64
import cv2
import numpy as np
from typing import List, Optional, Dict, Any
from pydantic import BaseModel
from pathlib import Path
from datetime import datetime, timezone

from ..schemas.event import EventSeverity, EventType, EventCreate, EventResponse


class EvidenceHasher:
    """Handles SHA-256 hashing of evidence snapshots and clips."""

    @staticmethod
    def hash_image(image: np.ndarray) -> str:
        """Compute SHA-256 hash of a numpy image array."""
        if image is None:
            return ""
        # Encode as JPEG
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 90]
        _, buffer = cv2.imencode('.jpg', image, encode_param)
        return hashlib.sha256(buffer.tobytes()).hexdigest()

    @staticmethod
    def hash_video_clip(video_path: str) -> str:
        """Compute SHA-256 hash of a video clip file."""
        try:
            hasher = hashlib.sha256()
            with open(video_path, 'rb') as f:
                while True:
                    chunk = f.read(8192)
                    if not chunk:
                        break
                    hasher.update(chunk)
            return hasher.hexdigest()
        except Exception:
            return ""


class SnapshotMetadata(BaseModel):
    """Metadata for an evidence snapshot."""
    snapshot_path: str
    timestamp_utc: datetime
    camera_id: str
    frame_number: int
    width: int
    height: int
    sha256: str
    encoding: str = "JPEG"


class ClipMetadata(BaseModel):
    """Metadata for an evidence video clip."""
    clip_path: str
    start_frame: int
    end_frame: int
    timestamp_utc: datetime
    camera_id: str
    sha256: str
    duration_seconds: float


class EventEngine:
    """
    Event generation engine: builds Event records from detections,
    handles snapshots, clips, SHA-256 hashing, and cooldown/deduplication.
    """

    def __init__(self):
        self._last_event_timestamps: Dict[str, float] = {}  # track_id -> last_event_ts
        self._event_cooldown: Dict[str, int] = {}  # track_id -> cooldown_seconds
        self._snapshot_counter = 0
        self._clip_counter = 0
        self._evidence_hasher = EvidenceHasher()

    def generate_event(
        self,
        event_type: EventType,
        rule_id: str,
        severity: EventSeverity,
        camera_id: str,
        camera_location: str,
        track_id: str,
        object_class: str,
        confidence: float,
        bbox: List[float],
        trajectory: Optional[List[List[float]]] = None,
        model_profile: str = "default",
        model_version: str = "unknown",
        source_type: str = "rgb",
        original_snapshot: Optional[np.ndarray] = None,
        annotated_snapshot: Optional[np.ndarray] = None,
        video_clip_path: Optional[str] = None,
    ) -> EventResponse:
        """
        Generate a full EventResponse from a detection event.
        """

        # Deduplication / cooldown check
        now = time.time()
        last_ts = self._last_event_timestamps.get(track_id, 0)
        # Get cooldown for this track; default 5s
        cooldown = self._event_cooldown.get(track_id, 5)
        if now - last_ts < cooldown:
            return None  # Suppress duplicate event

        # Compute SHA-256 hashes
        snapshot_sha256 = None
        clip_sha256 = None

        if original_snapshot is not None:
            snapshot_sha256 = self._evidence_hasher.hash_image(original_snapshot)

        if video_clip_path is not None:
            clip_sha256 = self._evidence_hasher.hash_video_clip(video_clip_path)

        # Build snapshot/clip paths
        snapshot_path = None
        annotated_path = None

        if original_snapshot is not None:
            self._snapshot_counter += 1
            snapshot_path = f"evidence/snapshots/{camera_id}_{int(now)}_{self._snapshot_counter}.jpg"
            # Save snapshot
            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 90]
            cv2.imwrite(snapshot_path, original_snapshot, encode_param)

        if annotated_snapshot is not None:
            self._snapshot_counter += 1
            annotated_path = f"evidence/annotated/{camera_id}_{int(now)}_{self._snapshot_counter}.jpg"
            cv2.imwrite(annotated_path, annotated_snapshot, encode_param if 'encode_param' in dir() else [int(cv2.IMWRITE_JPEG_QUALITY), 90])

        # Compute clip metadata if video clip path provided
        clip_metadata = None
        if video_clip_path is not None:
            try:
                cap = cv2.VideoCapture(video_clip_path)
                if cap.isOpened():
                    fps = cap.get(cv2.CAP_PROP_FPS)
                    n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                    duration = n_frames / fps if fps > 0 else 0
                    cap.release()
                    clip_metadata = {
                        "clip_path": video_clip_path,
                        "start_frame": 0,
                        "end_frame": n_frames,
                        "timestamp_utc": datetime.utcnow(),
                        "camera_id": camera_id,
                        "sha256": clip_sha256,
                        "duration_seconds": duration
                    }
            except Exception:
                clip_metadata = {
                    "clip_path": video_clip_path,
                    "start_frame": 0,
                    "end_frame": 0,
                    "timestamp_utc": datetime.utcnow(),
                    "camera_id": camera_id,
                    "sha256": clip_sha256,
                    "duration_seconds": 0.0
                }

        # Build operator action log entry
        operator_action = {
            "action": "generated",
            "timestamp_utc": datetime.utcnow().isoformat(),
            "operator_id": "system",
        }

        # Build event response
        event = EventResponse(
            event_id=f"evt_{int(now)}_{self._event_counter}",
            event_type=event_type,
            rule_id=rule_id,
            severity=severity,
            timestamp_utc=datetime.utcnow(),
            camera_id=camera_id,
            camera_location=camera_location,
            track_id=track_id,
            object_class=object_class,
            detection_confidence=confidence,
            bounding_box=bbox,
            trajectory_summary=trajectory,
            active_model_profile=model_profile,
            model_version=model_version,
            source_type=source_type,
            original_snapshot_path=snapshot_path,
            annotated_snapshot_path=annotated_path,
            video_evidence_clip_path=video_clip_path,
            evidence_sha256=snapshot_sha256,
            review_status="new",
            operator_action_log=[operator_action],
        )

        # Update cooldown timestamp
        self._last_event_timestamps[track_id] = now

        return event

    def suppress_event(self, track_id: str, cooldown: int = 5) -> None:
        """Set cooldown for a track to suppress duplicate events."""
        self._event_cooldown[track_id] = cooldown
        self._last_event_timestamps[track_id] = time.time() - cooldown - 0.1

    def extend_cooldown(self, track_id: str, additional_seconds: int) -> None:
        """Extend cooldown for a track."""
        current = self._event_cooldown.get(track_id, 5)
        self._event_cooldown[track_id] = current + additional_seconds

    def reset_track(self, track_id: str) -> None:
        """Reset cooldown and timestamps for a track."""
        self._event_cooldown.pop(track_id, None)
        self._last_event_timestamps.pop(track_id, None)