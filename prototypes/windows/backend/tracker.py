"""
Object Tracker for IBVAP
Implements a lightweight IOU-based tracker with Kalman filter prediction
for multi-object tracking (inspired by ByteTrack/DeepSORT).
"""
import numpy as np
import logging
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass, field
from collections import deque
import uuid

logger = logging.getLogger(__name__)


@dataclass
class Track:
    """Represents a tracked object."""
    id: str
    bbox: np.ndarray  # [x1, y1, x2, y2]
    label: str
    confidence: float
    age: int = 0
    hits: int = 0
    hit_streak: int = 0
    last_update: float = 0
    velocity: np.ndarray = field(default_factory=lambda: np.zeros(4))
    kalman: Optional['KalmanFilter'] = None
    history: List[np.ndarray] = field(default_factory=list)  # Centroid history
    is_loitering: bool = False
    is_erratic: bool = False

    def __post_init__(self):
        self.kalman = KalmanFilter(self.bbox)
        cx = (self.bbox[0] + self.bbox[2]) / 2.0
        cy = (self.bbox[1] + self.bbox[3]) / 2.0
        self.history.append(np.array([cx, cy]))
        
    def add_history(self, bbox):
        cx = (bbox[0] + bbox[2]) / 2.0
        cy = (bbox[1] + bbox[3]) / 2.0
        self.history.append(np.array([cx, cy]))
        if len(self.history) > 300:  # Keep max 10 seconds at 30fps
            self.history.pop(0)


@dataclass
class KalmanFilter:
    """Simple Kalman filter for bounding box tracking (constant velocity model)."""
    # State: [x1, y1, x2, y2, vx1, vy1, vx2, vy2]
    x: np.ndarray
    P: np.ndarray  # Covariance matrix
    F: np.ndarray  # State transition matrix
    H: np.ndarray  # Measurement matrix
    R: np.ndarray  # Measurement noise
    Q: np.ndarray  # Process noise

    def __init__(self, bbox: np.ndarray):
        # Initial state
        self.x = np.array([bbox[0], bbox[1], bbox[2], bbox[3], 0, 0, 0, 0], dtype=np.float32)

        # Covariance
        self.P = np.eye(8, dtype=np.float32) * 10.0

        # State transition (constant velocity)
        dt = 1.0
        self.F = np.eye(8, dtype=np.float32)
        self.F[0, 4] = dt
        self.F[1, 5] = dt
        self.F[2, 6] = dt
        self.F[3, 7] = dt

        # Measurement matrix (we measure position only)
        self.H = np.zeros((4, 8), dtype=np.float32)
        self.H[0, 0] = 1
        self.H[1, 1] = 1
        self.H[2, 2] = 1
        self.H[3, 3] = 1

        # Measurement noise
        self.R = np.eye(4, dtype=np.float32) * 10.0

        # Process noise
        self.Q = np.eye(8, dtype=np.float32)
        self.Q[4:, 4:] *= 0.01  # Velocity noise
        self.Q[:4, :4] *= 1.0   # Position noise

    def predict(self) -> np.ndarray:
        """Predict next state."""
        self.x = self.F @ self.x
        self.P = self.F @ self.P @ self.F.T + self.Q
        return self.x[:4]

    def update(self, bbox: np.ndarray):
        """Update with measurement."""
        z = np.array(bbox, dtype=np.float32)
        y = z - self.H @ self.x  # Innovation
        S = self.H @ self.P @ self.H.T + self.R  # Innovation covariance
        K = self.P @ self.H.T @ np.linalg.inv(S)  # Kalman gain
        self.x = self.x + K @ y
        self.P = (np.eye(8) - K @ self.H) @ self.P
        return self.x[:4]


def iou(box1: np.ndarray, box2: np.ndarray) -> float:
    """Calculate Intersection over Union between two boxes."""
    x1 = max(box1[0], box2[0])
    y1 = max(box1[1], box2[1])
    x2 = min(box1[2], box2[2])
    y2 = min(box1[3], box2[3])

    if x2 <= x1 or y2 <= y1:
        return 0.0

    intersection = (x2 - x1) * (y2 - y1)
    area1 = (box1[2] - box1[0]) * (box1[3] - box1[1])
    area2 = (box2[2] - box2[0]) * (box2[3] - box2[1])
    union = area1 + area2 - intersection

    return intersection / union if union > 0 else 0.0


def iou_matrix(boxes1: np.ndarray, boxes2: np.ndarray) -> np.ndarray:
    """Compute IoU matrix between two sets of boxes."""
    if len(boxes1) == 0 or len(boxes2) == 0:
        return np.zeros((len(boxes1), len(boxes2)))

    ious = np.zeros((len(boxes1), len(boxes2)))
    for i, box1 in enumerate(boxes1):
        for j, box2 in enumerate(boxes2):
            ious[i, j] = iou(box1, box2)
    return ious


class ObjectTracker:
    """
    Multi-object tracker using IOU association with Kalman filter prediction.
    Inspired by ByteTrack but simplified for real-time performance.
    """

    def __init__(
        self,
        iou_threshold: float = 0.3,
        max_age: int = 30,
        min_hits: int = 3,
        min_confidence: float = 0.3
    ):
        """
        Initialize tracker.

        Args:
            iou_threshold: Minimum IoU for association
            max_age: Maximum frames to keep track without detection
            min_hits: Minimum hits before track is confirmed
            min_confidence: Minimum detection confidence to consider
        """
        self.iou_threshold = iou_threshold
        self.max_age = max_age
        self.min_hits = min_hits
        self.min_confidence = min_confidence

        self.tracks: Dict[str, Track] = {}
        self.next_id = 1
        self.frame_count = 0

    def update(self, detections: List[List]) -> List[Dict]:
        """
        Update tracker with new detections.

        Args:
            detections: List of [x1, y1, x2, y2, label, confidence]

        Returns:
            List of tracked objects with IDs
        """
        self.frame_count += 1

        # Filter detections by confidence
        valid_detections = [
            det for det in detections
            if det[5] >= self.min_confidence
        ]

        if not valid_detections:
            # No detections - age all tracks
            self._age_tracks()
            self._remove_dead_tracks()
            return self._get_confirmed_tracks()

        # Convert to numpy arrays
        det_boxes = np.array([det[:4] for det in valid_detections], dtype=np.float32)
        det_labels = [det[4] for det in valid_detections]
        det_confidences = [det[5] for det in valid_detections]

        # Get predicted positions for existing tracks
        track_ids = list(self.tracks.keys())
        track_boxes = np.array([self.tracks[tid].kalman.predict() for tid in track_ids], dtype=np.float32)

        # Associate detections to tracks using IoU
        if len(track_boxes) > 0:
            ious = iou_matrix(track_boxes, det_boxes)
            matches, unmatched_tracks, unmatched_detections = self._associate(ious)
        else:
            matches = []
            unmatched_tracks = list(range(len(track_ids)))
            unmatched_detections = list(range(len(det_boxes)))

        # Update matched tracks
        for track_idx, det_idx in matches:
            track_id = track_ids[track_idx]
            track = self.tracks[track_id]
            track.kalman.update(det_boxes[det_idx])
            track.bbox = det_boxes[det_idx]
            track.label = det_labels[det_idx]
            track.confidence = det_confidences[det_idx]
            track.age = 0
            track.hits += 1
            track.hit_streak += 1
            track.last_update = self.frame_count
            track.add_history(det_boxes[det_idx])
            
            # Anomaly checks
            if len(track.history) > 150: # approx 5 seconds
                # Loitering: If max displacement over last 150 frames is very small
                history_array = np.array(track.history[-150:])
                max_disp = np.max(np.linalg.norm(history_array - history_array[0], axis=1))
                track.is_loitering = bool(max_disp < 0.05) # assuming normalized coordinates or small pixel movement depending on how detections are passed. Wait, det_boxes are pixel coords. 0.05 px is too small. Let's use 50 px.
                track.is_loitering = bool(max_disp < 50.0)
                
                # Erratic: check direction changes
                diffs = np.diff(history_array, axis=0)
                speeds = np.linalg.norm(diffs, axis=1)
                # Filter out stationary moments for angle calc
                moving = diffs[speeds > 1.0]
                if len(moving) > 10:
                    angles = np.arctan2(moving[:,1], moving[:,0])
                    angle_diffs = np.abs(np.diff(angles))
                    angle_diffs = np.where(angle_diffs > np.pi, 2*np.pi - angle_diffs, angle_diffs)
                    # If sum of angle changes is very high
                    track.is_erratic = bool(np.sum(angle_diffs) > 20.0)


        # Age unmatched tracks
        for track_idx in unmatched_tracks:
            track_id = track_ids[track_idx]
            track = self.tracks[track_id]
            track.age += 1
            track.hit_streak = 0
            # Update bbox with already-predicted state so they coast smoothly before dying
            pred_bbox = track.kalman.x[:4]
            track.bbox = pred_bbox
            track.add_history(pred_bbox)

        # Create new tracks for unmatched detections
        for det_idx in unmatched_detections:
            self._create_track(
                det_boxes[det_idx],
                det_labels[det_idx],
                det_confidences[det_idx]
            )

        # Remove dead tracks
        self._remove_dead_tracks()

        return self._get_confirmed_tracks()

    def _associate(self, ious: np.ndarray) -> Tuple[List[Tuple[int, int]], List[int], List[int]]:
        """
        Associate detections to tracks using greedy IoU matching.

        Returns:
            matches: List of (track_idx, detection_idx)
            unmatched_tracks: List of track indices
            unmatched_detections: List of detection indices
        """
        matches = []
        used_tracks = set()
        used_detections = set()

        # Sort by IoU descending
        indices = np.unravel_index(np.argsort(ious.ravel())[::-1], ious.shape)
        track_indices = indices[0]
        det_indices = indices[1]

        for t_idx, d_idx in zip(track_indices, det_indices):
            if ious[t_idx, d_idx] < self.iou_threshold:
                break
            if t_idx in used_tracks or d_idx in used_detections:
                continue
            matches.append((t_idx, d_idx))
            used_tracks.add(t_idx)
            used_detections.add(d_idx)

        unmatched_tracks = [i for i in range(ious.shape[0]) if i not in used_tracks]
        unmatched_detections = [i for i in range(ious.shape[1]) if i not in used_detections]

        return matches, unmatched_tracks, unmatched_detections

    def _create_track(self, bbox: np.ndarray, label: str, confidence: float):
        """Create a new track."""
        track_id = str(self.next_id)
        self.next_id += 1

        track = Track(
            id=track_id,
            bbox=bbox,
            label=label,
            confidence=confidence,
            last_update=self.frame_count
        )
        self.tracks[track_id] = track

    def _age_tracks(self):
        """Age all tracks when no detections."""
        for track in self.tracks.values():
            track.age += 1
            track.hit_streak = 0
            pred_bbox = track.kalman.predict()
            # Update the bounding box with the prediction so it moves smoothly
            track.bbox = pred_bbox
            # Add to history to show the predicted path
            track.add_history(pred_bbox)

    def _remove_dead_tracks(self):
        """Remove tracks that have exceeded max_age."""
        dead_ids = [
            tid for tid, track in self.tracks.items()
            if track.age > self.max_age
        ]
        for tid in dead_ids:
            del self.tracks[tid]

    def _get_confirmed_tracks(self) -> List[Dict]:
        """Get confirmed tracks (hits >= min_hits)."""
        results = []
        for track in self.tracks.values():
            if track.hits >= self.min_hits:
                x1, y1, x2, y2 = track.bbox.astype(int)
                results.append({
                    "id": track.id,
                    "bbox": [int(x1), int(y1), int(x2), int(y2)],
                    "label": track.label,
                    "confidence": float(track.confidence),
                    "age": track.age,
                    "hits": track.hits,
                    "is_loitering": track.is_loitering,
                    "is_erratic": track.is_erratic,
                    "history": [[int(x), int(y)] for x, y in track.history]
                })
        return results

    def get_all_tracks(self) -> List[Dict]:
        """Return all active tracks in dictionary format."""
        return [
            {
                "id": t.id,
                "bbox": [int(x) for x in t.bbox],
                "label": t.label,
                "confidence": float(t.confidence),
                "is_loitering": t.is_loitering,
                "is_erratic": t.is_erratic,
                "history": [[int(x), int(y)] for x, y in t.history]
            }
            for t in self.tracks.values()
        ]

    def reset(self):
        """Reset tracker state."""
        self.tracks.clear()
        self.next_id = 1
        self.frame_count = 0


class SimpleTracker:
    """
    Simplified tracker for backwards compatibility.
    Assigns consistent IDs based on spatial proximity.
    """

    def __init__(self, iou_threshold: float = 0.5):
        self.iou_threshold = iou_threshold
        self.tracks = {}  # id -> {bbox, label, confidence, frames_since_seen}
        self.next_id = 1

    def update(self, detections: List[List]) -> List[Dict]:
        """Simple IOU-based tracking."""
        results = []

        if not detections:
            # Age existing tracks
            to_remove = []
            for tid, track in self.tracks.items():
                track['frames_since_seen'] += 1
                if track['frames_since_seen'] > 10:
                    to_remove.append(tid)
            for tid in to_remove:
                del self.tracks[tid]
            return results

        det_boxes = np.array([det[:4] for det in detections])
        det_labels = [det[4] for det in detections]
        det_confidences = [det[5] for det in detections]

        track_ids = list(self.tracks.keys())
        track_boxes = np.array([self.tracks[tid]['bbox'] for tid in track_ids]) if track_ids else np.empty((0, 4))

        matched_tracks = set()
        matched_detections = set()

        if len(track_boxes) > 0 and len(det_boxes) > 0:
            ious = iou_matrix(track_boxes, det_boxes)

            # Greedy matching
            while True:
                if ious.size == 0:
                    break
                max_idx = np.unravel_index(np.argmax(ious), ious.shape)
                max_iou = ious[max_idx]
                if max_iou < self.iou_threshold:
                    break

                t_idx, d_idx = max_idx
                track_id = track_ids[t_idx]

                # Update track
                self.tracks[track_id]['bbox'] = det_boxes[d_idx]
                self.tracks[track_id]['label'] = det_labels[d_idx]
                self.tracks[track_id]['confidence'] = det_confidences[d_idx]
                self.tracks[track_id]['frames_since_seen'] = 0

                matched_tracks.add(track_id)
                matched_detections.add(d_idx)

                # Remove matched from consideration
                ious[t_idx, :] = 0
                ious[:, d_idx] = 0

        # Create new tracks for unmatched detections
        for i, det in enumerate(detections):
            if i not in matched_detections:
                track_id = str(self.next_id)
                self.next_id += 1
                self.tracks[track_id] = {
                    'bbox': det[:4],
                    'label': det[4],
                    'confidence': det[5],
                    'frames_since_seen': 0
                }
                matched_tracks.add(track_id)

        # Age unmatched tracks
        for track_id in list(self.tracks.keys()):
            if track_id not in matched_tracks:
                self.tracks[track_id]['frames_since_seen'] += 1

        # Remove old tracks
        to_remove = [tid for tid, t in self.tracks.items() if t['frames_since_seen'] > 15]
        for tid in to_remove:
            del self.tracks[tid]

        # Build results
        for track_id, track in self.tracks.items():
            if track['frames_since_seen'] == 0:  # Only return currently tracked
                x1, y1, x2, y2 = track['bbox'].astype(int)
                results.append({
                    "id": track_id,
                    "bbox": [int(x1), int(y1), int(x2), int(y2)],
                    "label": track['label'],
                    "confidence": float(track['confidence'])
                })

        return results