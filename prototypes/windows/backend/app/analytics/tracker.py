import time
import math
import numpy as np
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass, field


def iou_matrix(bboxes1: np.ndarray, bboxes2: np.ndarray) -> np.ndarray:
    """Compute IoU matrix between two sets of bounding boxes."""
    if len(bboxes1) == 0 or len(bboxes2) == 0:
        return np.zeros((len(bboxes1), len(bboxes2)))

    x11, y11, x12, y12 = np.split(bboxes1, 4, axis=1)
    x21, y21, x22, y22 = np.split(bboxes2, 4, axis=1)

    xA = np.maximum(x11, np.transpose(x21))
    yA = np.maximum(y11, np.transpose(y21))
    xB = np.minimum(x12, np.transpose(x22))
    yB = np.minimum(y12, np.transpose(y22))

    interArea = np.maximum((xB - xA), 0) * np.maximum((yB - yA), 0)
    boxAArea = (x12 - x11) * (y12 - y11)
    boxBArea = (x22 - x21) * (y22 - y21)
    iou = interArea / (boxAArea + np.transpose(boxBArea) - interArea + 1e-6)

    return iou


class KalmanFilter:
    """A simple Kalman Filter for bounding box tracking."""
    def __init__(self, dt=1.0):
        # State: [cx, cy, a, h, vx, vy, va, vh]
        self.dt = dt
        self.F = np.eye(8)
        for i in range(4):
            self.F[i, i + 4] = dt

        self.H = np.eye(4, 8)
        self.Q = np.eye(8) * 0.01
        self.R = np.eye(4) * 0.1
        self.P = np.eye(8) * 10.0
        self.x = np.zeros(8)

    def initiate(self, bbox):
        cx = (bbox[0] + bbox[2]) / 2.0
        cy = (bbox[1] + bbox[3]) / 2.0
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        a = w / h if h > 0 else 0
        self.x[:4] = [cx, cy, a, h]
        self.P = np.eye(8) * 10.0

    def predict(self):
        self.x = np.dot(self.F, self.x)
        self.P = np.dot(np.dot(self.F, self.P), self.F.T) + self.Q
        return self._get_bbox()

    def update(self, bbox):
        cx = (bbox[0] + bbox[2]) / 2.0
        cy = (bbox[1] + bbox[3]) / 2.0
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        a = w / h if h > 0 else 0
        z = np.array([cx, cy, a, h])

        y = z - np.dot(self.H, self.x)
        S = np.dot(np.dot(self.H, self.P), self.H.T) + self.R
        K = np.dot(np.dot(self.P, self.H.T), np.linalg.inv(S))

        self.x = self.x + np.dot(K, y)
        I = np.eye(8)
        self.P = np.dot(I - np.dot(K, self.H), self.P)
        return self._get_bbox()

    def _get_bbox(self):
        cx, cy, a, h = self.x[:4]
        w = a * h
        return np.array([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2])


@dataclass
class Track:
    id: str
    bbox: np.ndarray
    label: str
    confidence: float
    last_update: int

    # Enhanced tracking fields
    first_seen: float = field(default_factory=time.time)
    last_seen: float = field(default_factory=time.time)
    dwell_time_seconds: float = 0.0
    zone_history: List[str] = field(default_factory=list)
    event_cooldown: Dict[str, float] = field(default_factory=dict)
    velocity: Tuple[float, float] = (0.0, 0.0)
    movement_direction: str = "UNKNOWN"
    previous_centroid: Optional[Tuple[float, float]] = None
    appearance_embedding: Optional[np.ndarray] = None
    class_id: Optional[int] = None

    def __post_init__(self):
        self.first_seen = time.time()

    def add_history(self, bbox: np.ndarray):
        cx = (bbox[0] + bbox[2]) / 2.0
        cy = (bbox[1] + bbox[3]) / 2.0
        new_centroid = (cx, cy)

        if self.history:
            prev_cx, prev_cy = self.history[-1]
            self.velocity = (cx - prev_cx, cy - prev_cy)
            self._update_direction()

        self.previous_centroid = self.history[-1] if self.history else None
        self.history.append(new_centroid)

        # Cap history
        if len(self.history) > 100:
            self.history.pop(0)

        # Update dwell time
        now = time.time()
        self.dwell_time_seconds = now - self.first_seen
        self.last_seen = now

    def _update_direction(self):
        dx, dy = self.velocity
        if abs(dx) < 1.0 and abs(dy) < 1.0:
            self.movement_direction = "STATIONARY"
            return

        angle = math.degrees(math.atan2(dy, dx))
        if angle < 0:
            angle += 360

        if 22.5 <= angle < 67.5:
            self.movement_direction = "SE"
        elif 67.5 <= angle < 112.5:
            self.movement_direction = "S"
        elif 112.5 <= angle < 157.5:
            self.movement_direction = "SW"
        elif 157.5 <= angle < 202.5:
            self.movement_direction = "W"
        elif 202.5 <= angle < 247.5:
            self.movement_direction = "NW"
        elif 247.5 <= angle < 292.5:
            self.movement_direction = "N"
        elif 292.5 <= angle < 337.5:
            self.movement_direction = "NE"
        else:
            self.movement_direction = "E"


class ObjectTracker:
    def __init__(self, max_age: int = 30, min_hits: int = 3, iou_threshold: float = 0.3):
        self.max_age = max_age
        self.min_hits = min_hits
        self.iou_threshold = iou_threshold
        self.tracks: Dict[str, Track] = {}
        self.next_id = 1
        self.frame_count = 0

    def update(self, detections: List[List]) -> List[Dict]:
        """
        Update tracker with detections: [x1, y1, x2, y2, label, confidence, ...]
        """
        self.frame_count += 1

        if not detections:
            self._age_tracks()
            self._remove_dead_tracks()
            return self._get_confirmed_tracks()

        det_boxes = np.array([d[:4] for d in detections])
        det_labels = [d[4] for d in detections]
        det_confidences = [d[5] for d in detections]

        track_ids = list(self.tracks.keys())
        track_boxes = []
        track_labels = []

        for tid in track_ids:
            t = self.tracks[tid]
            pred_bbox = t.kalman.predict()
            track_boxes.append(pred_bbox)
            track_labels.append(t.label)

        track_boxes = np.array(track_boxes) if track_boxes else np.empty((0, 4))

        if len(track_boxes) > 0 and len(det_boxes) > 0:
            ious = iou_matrix(track_boxes, det_boxes)
            matches, unmatched_tracks, unmatched_detections = self._associate(
                ious, track_labels, det_labels
            )
        else:
            matches = []
            unmatched_tracks = list(range(len(track_boxes)))
            unmatched_detections = list(range(len(det_boxes)))

        # Update matched
        for t_idx, d_idx in matches:
            tid = track_ids[t_idx]
            track = self.tracks[tid]
            bbox = det_boxes[d_idx]

            track.bbox = track.kalman.update(bbox)
            track.confidence = det_confidences[d_idx]
            track.label = det_labels[d_idx]
            track.class_id = det.get(6) if len(det) > 6 else None
            track.age = 0
            track.hits += 1
            track.hit_streak += 1
            track.last_update = self.frame_count
            track.add_history(bbox)

        # Age unmatched
        for t_idx in unmatched_tracks:
            tid = track_ids[t_idx]
            track = self.tracks[tid]
            track.age += 1
            track.hit_streak = 0
            pred_bbox = track.kalman.x[:4]
            track.bbox = pred_bbox
            track.add_history(pred_bbox)

        # Create new
        for det_idx in unmatched_detections:
            self._create_track(
                det_boxes[det_idx],
                det_labels[det_idx],
                det_confidences[det_idx]
            )

        self._remove_dead_tracks()
        return self._get_confirmed_tracks()

    def _associate(self, ious: np.ndarray, track_labels: List[str], det_labels: List[str]) -> Tuple[List[Tuple[int, int]], List[int], List[int]]:
        matches = []
        used_tracks = set()
        used_detections = set()

        indices = np.unravel_index(np.argsort(ious.ravel())[::-1], ious.shape)
        track_indices = indices[0]
        det_indices = indices[1]

        for t_idx, d_idx in zip(track_indices, det_indices):
            if ious[t_idx, d_idx] < self.iou_threshold:
                break
            if t_idx in used_tracks or d_idx in used_detections:
                continue
                
            # Prevent label mismatch
            if track_labels[t_idx] != det_labels[d_idx]:
                continue
                
            matches.append((t_idx, d_idx))
            used_tracks.add(t_idx)
            used_detections.add(d_idx)

        unmatched_tracks = [i for i in range(ious.shape[0]) if i not in used_tracks]
        unmatched_detections = [i for i in range(ious.shape[1]) if i not in used_detections]

        return matches, unmatched_tracks, unmatched_detections

    def _create_track(self, bbox: np.ndarray, label: str, confidence: float):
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
        for track in self.tracks.values():
            track.age += 1
            track.hit_streak = 0
            pred_bbox = track.kalman.predict()
            track.bbox = pred_bbox
            track.add_history(pred_bbox)

    def _remove_dead_tracks(self):
        dead_ids = [tid for tid, track in self.tracks.items() if track.age > self.max_age]
        for tid in dead_ids:
            del self.tracks[tid]

    def _get_confirmed_tracks(self) -> List[Dict[str, Any]]:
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
                    "is_loitering": track.is_loitering if hasattr(track, 'is_loitering') else False,
                    "is_erratic": track.is_erratic if hasattr(track, 'is_erratic') else False,
                    "history": [[float(x), float(y)] for x, y in track.history],
                    "velocity": track.velocity,
                    "movement_direction": track.movement_direction,
                    "dwell_time_seconds": track.dwell_time_seconds,
                    "zone_history": track.zone_history,
                    "event_cooldown": track.event_cooldown,
                    "class_id": track.class_id
                })
        return results

    def get_all_tracks(self) -> List[Dict]:
        return [
            {
                "id": t.id,
                "bbox": [int(x) for x in t.bbox],
                "label": t.label,
                "confidence": float(t.confidence),
                "is_loitering": t.is_loitering if hasattr(t, 'is_loitering') else False,
                "is_erratic": t.is_erratic if hasattr(t, 'is_erratic') else False,
                "history": [[float(x), float(y)] for x, y in t.history],
                "velocity": t.velocity,
                "movement_direction": t.movement_direction,
                "dwell_time_seconds": t.dwell_time_seconds,
                "zone_history": t.zone_history
            }
            for t in self.tracks.values()
        ]

    def reset(self):
        self.tracks.clear()
        self.next_id = 1
        self.frame_count = 0


# Standardized tracking result format
TrackResult = Dict[str, Any]