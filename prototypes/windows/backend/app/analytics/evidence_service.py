import os
import cv2
import json
import hashlib
import numpy as np
from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import asdict

def compute_sha256(data: bytes) -> str:
    """Compute SHA-256 hash of bytes data."""
    return hashlib.sha256(data).hexdigest()

class EvidenceService:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        
    def _get_event_dir(self, event: Any) -> str:
        date_str = datetime.now().strftime("%Y-%m-%d")
        
        # Determine event_id depending on whether it's a dict or an object
        if isinstance(event, dict):
            event_id = event.get('id', str(int(datetime.now().timestamp() * 1000)))
        else:
            event_id = getattr(event, 'id', str(int(datetime.now().timestamp() * 1000)))
            
        path = os.path.join(self.data_dir, "events", date_str, event_id)
        os.makedirs(path, exist_ok=True)
        return path

    def save_snapshot(self, frame: np.ndarray, event: Any, annotated: bool = False) -> str:
        event_dir = self._get_event_dir(event)
        suffix = "_annotated" if annotated else ""
        filename = f"snapshot{suffix}.jpg"
        filepath = os.path.join(event_dir, filename)
        
        cv2.imwrite(filepath, frame)
        return filepath

    def save_annotated_snapshot(self, frame: np.ndarray, event: Any, detections: List[Any], geofences: List[Dict[str, Any]]) -> str:
        annotated_frame = frame.copy()
        
        # Draw geofences
        for gf in geofences:
            coords = gf.get("coordinates", [])
            if len(coords) >= 2:
                pts = np.array(coords, np.int32)
                pts = pts.reshape((-1, 1, 2))
                if gf.get("type") == "polygon":
                    cv2.polylines(annotated_frame, [pts], True, (0, 255, 0), 2)
                else:
                    cv2.polylines(annotated_frame, [pts], False, (0, 0, 255), 2)
                    
        # Draw detections
        for det in detections:
            if hasattr(det, 'x1'):
                x1, y1, x2, y2 = int(det.x1), int(det.y1), int(det.x2), int(det.y2)
                label = det.label
            elif isinstance(det, dict) and 'bbox' in det:
                x1, y1, x2, y2 = map(int, det['bbox'])
                label = det.get('label', 'unknown')
            else:
                continue
                
            cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
            cv2.putText(annotated_frame, label, (x1, max(10, y1 - 10)), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 2)
                        
        return self.save_snapshot(annotated_frame, event, annotated=True)

    def save_clip(self, frame_buffer: List[np.ndarray], event: Any, pre_seconds: int = 5, post_seconds: int = 10, fps: int = 30) -> str:
        if not frame_buffer:
            return ""
            
        event_dir = self._get_event_dir(event)
        filepath = os.path.join(event_dir, "clip.mp4")
        
        height, width = frame_buffer[0].shape[:2]
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(filepath, fourcc, fps, (width, height))
        
        # Calculate how many frames to keep
        total_frames_needed = (pre_seconds + post_seconds) * fps
        frames_to_write = frame_buffer[-total_frames_needed:] if len(frame_buffer) > total_frames_needed else frame_buffer
        
        for frame in frames_to_write:
            out.write(frame)
            
        out.release()
        return filepath

    def get_evidence_hash(self, file_path: str) -> str:
        if not os.path.exists(file_path):
            return ""
        with open(file_path, 'rb') as f:
            return compute_sha256(f.read())

    def save_event_metadata(self, event: Any, metadata_dict: Dict[str, Any]) -> str:
        event_dir = self._get_event_dir(event)
        filepath = os.path.join(event_dir, "metadata.json")
        
        # Add hashes for any evidence files mentioned in metadata
        if "snapshot_path" in metadata_dict:
            metadata_dict["snapshot_hash"] = self.get_evidence_hash(metadata_dict["snapshot_path"])
            
        if "annotated_snapshot_path" in metadata_dict:
            metadata_dict["annotated_snapshot_hash"] = self.get_evidence_hash(metadata_dict["annotated_snapshot_path"])
            
        if "clip_path" in metadata_dict:
            metadata_dict["clip_hash"] = self.get_evidence_hash(metadata_dict["clip_path"])
            
        event_dict = event if isinstance(event, dict) else (asdict(event) if hasattr(event, '__dataclass_fields__') else str(event))
        
        final_data = {
            "event": event_dict,
            "metadata": metadata_dict,
            "timestamp": datetime.now().isoformat()
        }
        
        with open(filepath, 'w') as f:
            json.dump(final_data, f, indent=4)
            
        return filepath
