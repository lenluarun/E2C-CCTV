import os
import math
import time
import json
import numpy as np
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)


@dataclass
class DetectionResult:
    """Standardized detection result format across all YOLO backends."""
    frame_id: int
    timestamp_utc: str
    detections: List[Dict[str, Any]]
    inference_ms: float
    input_width: int
    input_height: int
    backend: str
    model_profile: str
    detection_frame: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "frame_id": self.frame_id,
            "timestamp_utc": self.timestamp_utc,
            "detections": self.detections,
            "inference_ms": self.inference_ms,
            "input_width": self.input_width,
            "input_height": self.input_height,
            "backend": self.backend,
            "model_profile": self.model_profile,
            "detection_frame": self.detection_frame,
        }


@dataclass
class TrackResult:
    """Standardized tracking result format."""
    track_id: int
    class_name: str
    confidence: float
    bbox_xyxy: List[float]
    bbox_normalized: List[float]
    centroid: List[float]
    velocity: Optional[List[float]]
    direction_degrees: Optional[float]
    age_frames: int
    time_since_update: int
    first_seen_utc: str
    last_seen_utc: str
    zone_ids: List[str] = field(default_factory=list)
    state: str = "active"


@dataclass
class GeofenceCheckResult:
    """Result of geofence evaluation."""
    track_id: int
    in_zone: bool
    zone_ids: List[str]
    dwell_time_seconds: float
    crossing_direction: Optional[str] = None
    severity: str = "LOW"


@dataclass
class DetectionProfile:
    """Configuration-driven YOLO model profile."""
    profile_id: str
    model_path: str
    model_format: str  # pt | onnx | engine
    device: str  # cpu | cuda
    input_width: int
    input_height: int
    confidence_threshold: float
    iou_threshold: float
    max_detections: int
    inference_interval: int  # detect every N frames
    class_filter: List[str]  # allowed class names
    tracker_profile: str  # bytetrack, deepsort, etc.
    half_precision: bool
    int8_enabled: bool
    batch_size: int
    stream_buffer: int
    enabled_modules: Dict[str, bool] = field(default_factory=dict)


# Predefined model profiles
DEFAULT_PROFILES: Dict[str, DetectionProfile] = {
    "yolo_nano_fast": DetectionProfile(
        profile_id="yolo_nano_fast",
        model_path="yolov8n.pt",
        model_format="pt",
        device="cpu",
        input_width=640,
        input_height=640,
        confidence_threshold=0.50,
        iou_threshold=0.50,
        max_detections=20,
        inference_interval=1,
        class_filter=["person", "car", "truck", "bus", "motorcycle"],
        tracker_profile="bytetrack",
        half_precision=True,
        int8_enabled=False,
        batch_size=1,
        stream_buffer=2,
        enabled_modules={
            "person": True,
            "vehicle": True,
            "geofence": True,
            "tracking": True,
            "anpr": False,
            "face": False,
        },
    ),
    "yolo_small_balanced": DetectionProfile(
        profile_id="yolo_small_balanced",
        model_path="yolov8s.pt",
        model_format="pt",
        device="cuda" if True else "cpu",
        input_width=640,
        input_height=640,
        confidence_threshold=0.35,
        iou_threshold=0.45,
        max_detections=30,
        inference_interval=1,
        class_filter=["person", "car", "truck", "bus", "motorcycle", "backpack", "handbag"],
        tracker_profile="bytetrack",
        half_precision=True,
        int8_enabled=False,
        batch_size=1,
        stream_buffer=2,
        enabled_modules={
            "person": True,
            "vehicle": True,
            "bag": True,
            "geofence": True,
            "tracking": True,
            "anpr": False,
            "face": False,
        },
    ),
    "yolo_medium_accuracy": DetectionProfile(
        profile_id="yolo_medium_accuracy",
        model_path="yolov8m.pt",
        model_format="pt",
        device="cuda",
        input_width=1280,
        input_height=1280,
        confidence_threshold=0.35,
        iou_threshold=0.40,
        max_detections=50,
        inference_interval=1,
        class_filter=["person", "car", "truck", "bus", "motorcycle", "backpack", "handbag"],
        tracker_profile="deepsort",
        half_precision=False,
        int8_enabled=False,
        batch_size=1,
        stream_buffer=3,
        enabled_modules={
            "person": True,
            "vehicle": True,
            "bag": True,
            "geofence": True,
            "tracking": True,
            "anpr": True,
            "face": True,
        },
    ),
    "yolo_ultra_accurate": DetectionProfile(
        profile_id="yolo_ultra_accurate",
        model_path="yolov8m.pt",
        model_format="pt",
        device="cuda",
        input_width=1280,
        input_height=1280,
        confidence_threshold=0.25,
        iou_threshold=0.35,
        max_detections=100,
        inference_interval=1,
        class_filter=["person", "car", "truck", "bus", "motorcycle", "backpack", "handbag"],
        tracker_profile="deepsort",
        half_precision=False,
        int8_enabled=False,
        batch_size=2,
        stream_buffer=5,
        enabled_modules={
            "person": True,
            "vehicle": True,
            "bag": True,
            "geofence": True,
            "tracking": True,
            "anpr": True,
            "face": True,
        },
    ),
    "yolo_custom_border": DetectionProfile(
        profile_id="yolo_custom_border",
        model_path="",
        model_format="pt",
        device="cpu",
        input_width=640,
        input_height=640,
        confidence_threshold=0.50,
        iou_threshold=0.55,
        max_detections=20,
        inference_interval=1,
        class_filter=[],
        tracker_profile="bytetrack",
        half_precision=True,
        int8_enabled=False,
        batch_size=1,
        stream_buffer=2,
        enabled_modules={},
    ),
}


def get_profile(profile_id: str, overrides: Optional[Dict[str, Any]] = None) -> DetectionProfile:
    """Get a detection profile by ID, with optional overrides."""
    profile = DEFAULT_PROFILES.get(profile_id)
    if profile is None:
        # Return custom border profile as fallback
        profile = DEFAULT_PROFILES["yolo_custom_border"]
    
    if overrides:
        # Apply overrides
        for key, value in overrides.items():
            if hasattr(profile, key):
                setattr(profile, key, value)
    
    return profile


def non_max_suppression(
    detections: List[DetectionResult], 
    iou_threshold: float = 0.45
) -> List[int]:
    """Apply Non-Maximum Suppression to deduplicate overlapping bounding boxes.
    
    Args:
        detections: List of DetectionResult objects
        iou_threshold: IoU threshold for suppression (default 0.45)
    
    Returns:
        List of indices to keep after NMS
    """
    if not detections:
        return []
    
    import numpy as np
    
    # Extract boxes and scores
    boxes = np.zeros((len(detections), 4))
    scores = np.zeros(len(detections))
    
    for i, det in enumerate(detections):
        bbox = det.bbox_xyxy if hasattr(det, 'bbox_xyxy') else [det.x1, det.y1, det.x2, det.y2]
        boxes[i] = bbox
        scores[i] = det.confidence if hasattr(det, 'confidence') else 0.5
    
    # Sort by confidence descending
    indices = scores.argsort()[::-1]
    
    keep = []
    suppressed = np.zeros(len(boxes), dtype=bool)
    
    while len(keep) < len(boxes) and not suppressed.all():
        # Pick highest confidence box
        idx = indices[len(keep)]
        
        if suppressed[idx]:
            continue
        
        keep.append(idx)
        
        if len(keep) >= len(boxes):
            break
        
        # Calculate IoU with remaining boxes
        current_box = boxes[idx]
        remaining = np.delete(boxes, keep, axis=0)
        
        # Intersection
        xx1 = np.maximum(current_box[0], remaining[:, 0])
        yy1 = np.maximum(current_box[1], remaining[:, 1])
        xx2 = np.minimum(current_box[2], remaining[:, 2])
        yy2 = np.minimum(current_box[3], remaining[:, 3])
        
        w = np.maximum(0, xx2 - xx1)
        h = np.maximum(0, yy2 - yy1)
        intersection = w * h
        
        # Union
        area_current = (current_box[2] - current_box[0]) * (current_box[3] - current_box[1])
        area_remaining = (remaining[:, 2] - remaining[:, 0]) * (remaining[:, 3] - remaining[:, 1])
        union = area_current + area_remaining - intersection
        
        iou = intersection / union if union > 0 else 0
        
        # Suppress boxes with IoU above threshold
        sup = iou > iou_threshold
        suppressed[keep] = sup  # Mark all kept as potentially suppressed for next iter
    
    return keep


def filter_detections_by_classes(
    detections: List[Dict[str, Any]], 
    class_filter: List[str]
) -> List[Dict[str, Any]]:
    """Filter detections by allowed class names."""
    if not class_filter:
        return detections
    
    filtered = []
    for det in detections:
        label = det.get("label", "")
        if label in class_filter:
            filtered.append(det)
    
    return filtered


def format_detection_result(
    box_xyxy: List[float],
    label: str,
    confidence: float,
    class_id: int,
    input_width: int,
    input_height: int
) -> Dict[str, Any]:
    """Format a single detection result into the standard dict format."""
    x1, y1, x2, y2 = box_xyxy
    normalized = [
        x1 / input_width,
        y1 / input_height,
        x2 / input_width,
        y2 / input_height,
    ]
    
    return {
        "class_id": class_id,
        "class_name": label,
        "mapped_label": label,
        "confidence": round(confidence, 4),
        "bbox_xyxy": [round(x, 2) for x in box_xyxy],
        "bbox_normalized": [round(x, 4) for x in normalized],
        "mask": None,
        "keypoints": None,
    }


class BaseDetector(ABC):
    """Abstract base detector interface."""
    
    @abstractmethod
    def load(self) -> bool:
        """Load the model. Returns True if successful."""
        pass
    
    @abstractmethod
    def unload(self) -> None:
        """Unload the model and free resources."""
        pass
    
    @abstractmethod
    def predict(self, frame: np.ndarray) -> DetectionResult:
        """Run inference on a single frame."""
        pass
    
    @abstractmethod
    def predict_batch(self, frames: List[np.ndarray]) -> List[DetectionResult]:
        """Run inference on a batch of frames."""
        pass
    
    @abstractmethod
    def warmup(self) -> None:
        """Warm up the model with dummy inferences."""
        pass
    
    @abstractmethod
    def get_class_names(self) -> List[str]:
        """Return list of class names the model can detect."""
        pass
    
    @abstractmethod
    def get_capabilities(self) -> Dict[str, Any]:
        """Return detector capabilities dict."""
        pass
    
    @abstractmethod
    def get_last_metrics(self) -> Dict[str, Any]:
        """Return last inference metrics."""
        pass
    
    @abstractmethod
    def is_ready(self) -> bool:
        """Return True if detector is loaded and ready."""
        pass


class UltralyticsDetector(BaseDetector):
    """Ultralytics YOLO detector adapter."""
    
    def __init__(self, profile: DetectionProfile):
        self.profile = profile
        self.model = None
        self.backend_type = "pytorch"
        self._class_names = []
        self._frame_count = 0
        self._last_inference_ms = 0
        self._total_inference_ms = 0
    
    def load(self) -> bool:
        """Load the YOLO model from profile configuration."""
        try:
            from ultralytics import YOLO
            
            model_path = self.profile.model_path
            if not model_path or model_path == "":
                # Try auto-detection
                models_dir = os.path.join(
                    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
                    "models"
                )
                # Check for common model files
                for ext in [".pt", ".onnx", ".engine"]:
                    candidate = os.path.join(models_dir, f"yolov8{ext}")
                    if os.path.exists(candidate):
                        model_path = candidate
                        break
                
                if not model_path:
                    logger.warning("No model path specified and no model found auto-detecting")
                    return False
            
            self.model = YOLO(model_path)
            
            # Set backend type
            if model_path.endswith(".engine"):
                self.backend_type = "tensorrt"
            elif model_path.endswith(".onnx"):
                self.backend_type = "onnx"
            else:
                self.backend_type = "pytorch"
                # Try CUDA
                import torch
                if torch.cuda.is_available():
                    try:
                        self.model.to('cuda')
                        self.backend_type = "pytorch_cuda"
                    except Exception:
                        pass
            
            # Extract class names from model
            if hasattr(self.model, 'names'):
                self._class_names = list(self.model.names.values())
            elif hasattr(self.model, 'class_names'):
                self._class_names = self.model.class_names
            else:
                self._class_names = ["person", "bicycle", "car", "motorcycle", 
                                     "bus", "truck", "person", "dog", "cat"]  # fallback
            
            logger.info(f"Loaded YOLO model: {model_path} via {self.backend_type}")
            return True
            
        except ImportError:
            logger.error("ultralytics package not available")
            return False
        except Exception as e:
            logger.error(f"Failed to load YOLO model: {e}")
            return False
    
    def unload(self) -> None:
        """Unload the model and free GPU memory."""
        if self.model is not None:
            try:
                import torch
                if torch.cuda.is_available() and self.backend_type in ["pytorch_cuda", "tensorrt"]:
                    # Clear GPU cache
                    torch.cuda.empty_cache()
            except Exception:
                pass
            self.model = None
        self._class_names = []
        logger.info("YOLO model unloaded")
    
    def predict(self, frame: np.ndarray) -> DetectionResult:
        """Run YOLO inference on a single frame."""
        if self.model is None:
            # Return empty result
            return DetectionResult(
                frame_id=0,
                timestamp_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                detections=[],
                inference_ms=0.0,
                input_width=self.profile.input_width,
                input_height=self.profile.input_height,
                backend=self.backend_type,
                model_profile=self.profile.profile_id,
                detection_frame=False,
            )
        
        start_time = time.time()
        self._frame_count += 1
        
        try:
            # Run YOLO inference
            results = self.model(
                frame, 
                conf=self.profile.confidence_threshold,
                verbose=False,
                retina_masks=False,
            )
            
            inference_ms = (time.time() - start_time) * 1000
            self._last_inference_ms = inference_ms
            self._total_inference_ms += inference_ms
            
            detections = []
            
            for r in results:
                boxes = r.boxes
                for box in boxes:
                    cls_id = int(box.cls[0].item())
                    conf = float(box.conf[0].item())
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    
                    # Map class ID to label
                    class_name = self._class_names[cls_id] if cls_id < len(self._class_names) else f"class_{cls_id}"
                    
                    # Apply class filter
                    if class_name not in self.profile.class_filter:
                        continue
                    
                    # Format detection
                    det = format_detection_result(
                        [x1, y1, x2, y2],
                        class_name,
                        conf,
                        cls_id,
                        self.profile.input_width,
                        self.profile.input_height,
                    )
                    detections.append(det)
            
            # Apply NMS if we have detections
            if detections and self.profile.iou_threshold > 0:
                keep_indices = non_max_suppression(detections, self.profile.iou_threshold)
                detections = [detections[i] for i in keep_indices]
            
            # Limit max detections
            if len(detections) > self.profile.max_detections:
                detections = detections[:self.profile.max_detections]
            
            return DetectionResult(
                frame_id=self._frame_count,
                timestamp_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                detections=detections,
                inference_ms=round(inference_ms, 2),
                input_width=self.profile.input_width,
                input_height=self.profile.input_height,
                backend=self.backend_type,
                model_profile=self.profile.profile_id,
            )
            
        except Exception as e:
            logger.error(f"Error during YOLO prediction: {e}")
            return DetectionResult(
                frame_id=self._frame_count,
                timestamp_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                detections=[],
                inference_ms=self._last_inference_ms if self._last_inference_ms > 0 else 0.0,
                input_width=self.profile.input_width,
                input_height=self.profile.input_height,
                backend=self.backend_type,
                model_profile=self.profile.profile_id,
                detection_frame=False,
            )
    
    def predict_batch(self, frames: List[np.ndarray]) -> List[DetectionResult]:
        """Run inference on a batch of frames."""
        results = []
        for i, frame in enumerate(frames):
            result = self.predict(frame)
            result.frame_id = i + 1  # Use frame index as ID
            results.append(result)
        return results
    
    def warmup(self) -> None:
        """Warm up the model with a dummy inference."""
        if self.model is None:
            return
        
        try:
            # Create a dummy frame
            dummy = np.zeros((self.profile.input_height, self.profile.input_width, 3), dtype=np.uint8)
            for _ in range(3):  # Warm up with 3 inferences
                self.predict(dummy)
            logger.info("Detector warmup complete")
        except Exception as e:
            logger.warning(f"Detector warmup failed: {e}")
    
    def get_class_names(self) -> List[str]:
        """Return list of class names the model can detect."""
        return self._class_names.copy()
    
    def get_capabilities(self) -> Dict[str, Any]:
        """Return detector capabilities dict."""
        return {
            "backend": self.backend_type,
            "model_profile": self.profile.profile_id,
            "model_format": self.profile.model_format,
            "device": self.profile.device,
            "input_width": self.profile.input_width,
            "input_height": self.profile.input_height,
            "confidence_threshold": self.profile.confidence_threshold,
            "iou_threshold": self.profile.iou_threshold,
            "max_detections": self.profile.max_detections,
            "inference_interval": self.profile.inference_interval,
            "class_filter": self.profile.class_filter,
            "tracker_profile": self.profile.tracker_profile,
            "half_precision": self.profile.half_precision,
            "int8_enabled": self.profile.int8_enabled,
            "batch_size": self.profile.batch_size,
            "stream_buffer": self.profile.stream_buffer,
            "enabled_modules": self.profile.enabled_modules,
        }
    
    def get_last_metrics(self) -> Dict[str, Any]:
        """Return last inference metrics."""
        avg_ms = 0
        if self._frame_count > 0:
            avg_ms = self._total_inference_ms / self._frame_count
        
        return {
            "avg_inference_ms": round(avg_ms, 2),
            "last_inference_ms": self._last_inference_ms,
            "total_frames": self._frame_count,
            "backend": self.backend_type,
        }
    
    def is_ready(self) -> bool:
        """Return True if detector is loaded and ready."""
        return self.model is not None


class MockDetector(BaseDetector):
    """Mock detector for demo/fallback mode."""
    
    def __init__(self, profile_id: str = "demo"):
        self.profile_id = profile_id
        self.model = None
        self._frame_count = 0
        self._last_inference_ms = 0.0
        self._total_inference_ms = 0.0
        self._mock_objects = self._generate_mock_objects()
        self._class_names = ["person", "car", "truck", "bus", "motorcycle", "backpack"]
    
    def _generate_mock_objects(self) -> List[Dict[str, Any]]:
        """Generate deterministic mock detection data."""
        import random
        random.seed(42)  # Deterministic seed
        
        objects = []
        for i in range(3):  # 3 mock detections
            objects.append({
                "id": i,
                "class_id": random.choice([0, 1, 2, 3]),  # person, car, truck, bus
                "confidence": round(random.uniform(0.70, 0.98), 3),
                "x1": random.uniform(50, 400),
                "y1": random.uniform(50, 300),
                "x2": random.uniform(400, 800),
                "y2": random.uniform(300, 600),
            })
        return objects
    
    def load(self) -> bool:
        """Mock loader - always succeeds."""
        logger.info(f"Mock detector {self.profile_id} loaded (no model required)")
        return True
    
    def unload(self) -> None:
        """Mock unloader."""
        logger.info("Mock detector unloaded")
    
    def predict(self, frame: np.ndarray) -> DetectionResult:
        """Generate deterministic mock detections."""
        self._frame_count += 1
        
        detections = []
        img_h, img_w = frame.shape[:2] if frame is not None else (720, 1280)
        
        for obj in self._mock_objects:
            class_id = obj["class_id"]
            class_names = ["person", "bicycle", "car", "motorcycle", "bus", "truck"]
            label = class_names[class_id] if class_id < len(class_names) else "object"
            
            det = format_detection_result(
                [obj["x1"], obj["y1"], obj["x2"], obj["y2"]],
                label,
                obj["confidence"],
                class_id,
                img_w,
                img_h,
            )
            detections.append(det)
        
        inference_ms = 5.0 + (self._frame_count % 10) * 0.5  # Variable but bounded
        
        return DetectionResult(
            frame_id=self._frame_count,
            timestamp_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            detections=detections,
            inference_ms=round(inference_ms, 2),
            input_width=img_w,
            input_height=img_h,
            backend="mock",
            model_profile=self.profile_id,
        )
    
    def predict_batch(self, frames: List[np.ndarray]) -> List[DetectionResult]:
        """Run mock inference on batch."""
        return [self.predict(f) for f in frames]
    
    def warmup(self) -> None:
        """Mock warmup - just log."""
        logger.info("Mock detector warmup complete")
    
    def get_class_names(self) -> List[str]:
        return self._class_names.copy()
    
    def get_capabilities(self) -> Dict[str, Any]:
        return {
            "backend": "mock",
            "model_profile": self.profile_id,
            "device": "cpu",
            "input_width": 640,
            "input_height": 480,
            "confidence_threshold": 0.50,
            "iou_threshold": 0.50,
            "max_detections": 20,
            "inference_interval": 1,
            "class_filter": ["person", "car"],
            "tracker_profile": "bytetrack",
            "half_precision": False,
            "int8_enabled": False,
            "batch_size": 1,
            "stream_buffer": 2,
            "enabled_modules": {"person": True, "vehicle": True, "geofence": True, "tracking": True, "anpr": False, "face": False},
        }
    
    def get_last_metrics(self) -> Dict[str, Any]:
        avg_ms = self._total_inference_ms / self._frame_count if self._frame_count > 0 else 0
        return {
            "avg_inference_ms": round(avg_ms, 2),
            "last_inference_ms": self._last_inference_ms,
            "total_frames": self._frame_count,
            "backend": "mock",
        }
    
    def is_ready(self) -> bool:
        return True


def create_detector(profile_id: str, config: Optional[Dict[str, Any]] = None) -> BaseDetector:
    """Factory function to create a detector from a profile ID."""
    profile = get_profile(profile_id, config or {})
    
    # Check if we should use mock/demo mode
    if config and config.get("DEMO_MODE", False):
        logger.info(f"Creating MockDetector in DEMO_MODE")
        return MockDetector(profile_id)
    
    # Try to create ultralytics detector
    detector = UltralyticsDetector(profile)
    
    if not detector.load():
        logger.warning(f"Failed to load detector for profile {profile_id}, falling back to mock")
        return MockDetector(profile_id)
    
    return detector


# Convenience functions for common operations

def create_detection_result_from_yolo(
    frame_id: int,
    timestamp_utc: str,
    results,
    profile: DetectionProfile,
    frame: Optional[np.ndarray] = None
) -> DetectionResult:
    """Convert raw YOLO results to standardized DetectionResult."""
    import numpy as np
    
    detections = []
    img_h, img_w = (frame.shape[:2] if frame is not None else (profile.input_height, profile.input_width))
    
    for r in results:
        boxes = r.boxes
        for box in boxes:
            cls_id = int(box.cls[0].item())
            conf = float(box.conf[0].item())
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            
            # Map class
            class_name = profile.class_filter[cls_id] if cls_id < len(profile.class_filter) else f"class_{cls_id}"
            
            det = format_detection_result(
                [x1, y1, x2, y2],
                class_name,
                conf,
                cls_id,
                img_w,
                img_h,
            )
            detections.append(det)
    
    # Apply NMS
    if detections and profile.iou_threshold > 0:
        keep_indices = non_max_suppression(detections, profile.iou_threshold)
        detections = [detections[i] for i in keep_indices]
    
    # Apply class filter
    detections = filter_detections_by_classes(detections, profile.class_filter)
    
    # Limit max detections
    if len(detections) > profile.max_detections:
        detections = detections[:profile.max_detections]
    
    return DetectionResult(
        frame_id=frame_id,
        timestamp_utc=timestamp_utc,
        detections=detections,
        inference_ms=0.0,  # Would be calculated from actual inference
        input_width=img_w,
        input_height=img_h,
        backend=profile.model_format,
        model_profile=profile.profile_id,
    )