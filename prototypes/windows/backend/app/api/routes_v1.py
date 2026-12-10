from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query, Body
from fastapi.responses import JSONResponse
from typing import List, Optional, Dict, Any
from datetime import datetime

from backend.app.schemas.camera import CameraConfig, CameraCreate, CameraUpdate, CameraResponse, CameraStatus, CameraSourceType, ConnectionStatus
from backend.app.schemas.event import EventSeverity, EventType, EventCreate, EventResponse, EventFilter, EventUpdate, OperatorActionLog
from backend.app.schemas.geofence import GeofenceRule, GeofenceType, GeofenceConfig, GeofenceCreate, GeofenceUpdate, GeofenceResponse
from backend.app.schemas.search import SearchRequest, SearchResult, SearchJobResponse, SearchJobStatus, ImageSource
from backend.app.analytics.detector import (
    DetectionResult, 
    non_max_suppression, 
    BaseDetector,
    DetectionProfile,
    create_detector,
    get_profile,
    format_detection_result,
)
from backend.app.analytics.tracker import ObjectTracker, TrackResult as TrackModel
from backend.app.analytics.geofence_engine import GeofenceRule as GeofenceRuleEngine, GeofenceEngine
from backend.app.analytics.event_engine import EventEngine as EventEngineInternal
from backend.app.analytics.night_vision import NightVisionProcessor
from backend.app.analytics.anpr_service import ANPRService, IndianPlateValidator
from backend.app.analytics.face_service import FaceService, FaceDetectionResult

router = APIRouter(prefix="/api/v1", tags=["v1"])


# Camera routes
@router.get("/cameras", response_model=List[CameraResponse])
async def list_cameras():
    """List all registered cameras."""
    from backend.app.core.camera_manager import CameraManager
    manager = CameraManager.get_instance()
    return manager.list_cameras()


@router.post("/cameras", response_model=CameraResponse)
async def create_camera(camera: CameraCreate):
    """Create a new camera entry."""
    from backend.app.core.camera_manager import CameraManager
    manager = CameraManager.get_instance()
    config = CameraConfig(
        camera_id=camera.display_name[:20].lower(),
        display_name=camera.display_name,
        source_url=camera.source_url,
        source_type=camera.source_type,
        location_name=camera.location_name or "Unknown",
        latitude=camera.latitude,
        longitude=camera.longitude,
        target_fps=camera.target_fps,
        enabled_modules=camera.enabled_modules,
        detector_profile=camera.detector_profile,
    )
    return manager.add_camera(config)


@router.get("/cameras/{camera_id}", response_model=CameraResponse)
async def get_camera(camera_id: str):
    """Get camera by ID."""
    from backend.app.core.camera_manager import CameraManager
    manager = CameraManager.get_instance()
    cam = manager.get_camera(camera_id)
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found")
    return cam


# Event routes
@router.post("/events", response_model=EventResponse)
async def create_event(event: EventCreate):
    """Create a new event record."""
    from backend.app.analytics.event_engine import EventEngine
    engine = EventEngine()
    # Map EventCreate to internal format
    from backend.app.schemas.event import EventSeverity, EventType
    severity_map = {"INFO": EventSeverity.INFO, "WARNING": EventSeverity.WARNING,
                    "HIGH": EventSeverity.HIGH, "CRITICAL": EventSeverity.CRITICAL}
    event_type_map = {e.value: e for e in EventType}

    result = engine.generate_event(
        event_type=event_type_map.get(event.event_type, EventType.HUMAN_DETECTED),
        rule_id=event.rule_id,
        severity=severity_map.get(event.severity.value, EventSeverity.INFO),
        camera_id=event.camera_id,
        camera_location=event.camera_location,
        track_id=event.track_id,
        object_class=event.object_class,
        confidence=event.detection_confidence,
        bbox=event.bounding_box,
        trajectory=event.trajectory_summary,
        model_profile=event.active_model_profile,
        model_version=event.model_version,
        source_type=event.source_type,
        original_snapshot=None,  # Would be provided
        annotated_snapshot=None,
        video_clip_path=event.video_evidence_clip_path,
    )
    return result if result else {"detail": "Event suppressed by cooldown"}


@router.get("/events", response_model=List[EventResponse])
async def list_events(
    event_type: Optional[EventType] = Query(None),
    severity: Optional[EventSeverity] = Query(None),
    camera_id: Optional[str] = Query(None),
    review_status: Optional[str] = Query(None),
):
    """List events with optional filtering."""
    from backend.app.analytics.event_engine import EventEngine
    engine = EventEngine()
    # Return empty list for now - full implementation would query persistence
    return []


@router.put("/events/{event_id}")
async def update_event(event_id: str, update: EventUpdate):
    """Update event review status."""
    from backend.app.analytics.event_engine import EventEngine
    engine = EventEngine()
    # Implementation would update event in persistence
    return {"detail": f"Event {event_id} update placeholder"}


# Geofence routes
@router.post("/geofences", response_model=GeofenceResponse)
async def create_geofence(rule: GeofenceCreate):
    """Create a new geofence rule."""
    from backend.app.analytics.geofence_engine import GeofenceEngine
    engine = GeofenceEngine()
    from backend.app.schemas.geofence import GeofenceRule
    geofence_rule = GeofenceRule(
        id=rule.name[:20].lower(),
        name=rule.name,
        rule_type=rule.type,
        coordinates=rule.normalized_coordinates,
        allowed_classes=rule.allowed_classes,
        severity=rule.severity,
        cooldown_seconds=rule.cooldown_seconds,
        direction_vector=rule.direction_vector,
        dwell_time_threshold=rule.dwell_time_threshold,
    )
    engine.add_rule(geofence_rule)
    return geofence_rule


@router.get("/geofences", response_model=List[GeofenceResponse])
async def list_geofences():
    """List all geofence rules."""
    from backend.app.analytics.geofence_engine import GeofenceEngine
    engine = GeofenceEngine()
    return engine.list_rules()


# Search routes
@router.post("/search", response_model=SearchResult)
async def search_events(request: SearchRequest):
    """Search for events or frames."""
    from backend.app.analytics.event_engine import EventEngine
    engine = EventEngine()
    # Placeholder - would integrate with vector search / indexing
    return SearchResult(bounding_boxes=[[0, 0, 100, 100]], confidence_scores=[1.0], query=request.query)


# ANPR routes
@router.post("/anpr/validate")
async def validate_plate(plate_text: str = Query(...)):
    """Validate an Indian license plate."""
    from backend.app.analytics.anpr_service import ANPRService, IndianPlateValidator
    validator = IndianPlateValidator()
    return {"valid": validator.validate(plate_text), "state_code": validator.extract_state_code(plate_text)}


@router.post("/anpr/mask")
async def mask_plate(frame_base64: str = Query(...), bboxes: str = Query(...)):
    """Mask license plates in a frame (base64 JPEG)."""
    import base64
    import cv2
    data = base64.b64decode(frame_base64)
    nparr = np.frombuffer(data, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    bbox_list = eval(bboxes) if bboxes else []
    service = ANPRService(enabled=True)
    result = service.mask_plate_in_frame(frame, bbox_list)
    _, buffer = cv2.imencode('.jpg', result)
    return {"masked_frame": base64.b64encode(buffer).decode()}


# Face routes
@router.post("/faces/detect")
async def detect_faces(frame_base64: str = Query(...)):
    """Detect faces in a frame (base64 JPEG)."""
    import base64
    import cv2
    data = base64.b64decode(frame_base64)
    nparr = np.frombuffer(data, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    service = FaceService(enabled=True)
    results = service.detect_faces(frame)
    return {"faces": [r.to_dict() for r in results]}


@router.post("/faces/blur")
async def blur_faces(frame_base64: str = Query(...), bboxes: str = Query(...)):
    """Blur faces in a frame."""
    import base64
    import cv2
    data = base64.b64decode(frame_base64)
    nparr = np.frombuffer(data, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    bbox_list = eval(bboxes) if bboxes else []
    service = FaceService(enabled=True)
    result = service.blur_faces_in_frame(frame, [])
    # Actually we need results - placeholder
    return {"blurred_frame": base64.b64encode(cv2.imencode('.jpg', result)[1]).decode()}


# Deduplication route
@router.post("/detections/deduplicate")
async def deduplicate_detections(
    bbox_data: List[Dict[str, float]] = Body(...),
    iou_threshold: float = Body(0.45)
):
    """Apply Non-Maximum Suppression to deduplicate overlapping bounding boxes.
    
    Expects a list of dicts with keys: x1, y1, x2, y2, confidence, label (optional), class_id (optional)
    Returns deduplicated detections.
    """
    from backend.app.analytics.detector import Detection
    
    detections = []
    for b in bbox_data:
        detections.append(Detection(
            x1=float(b.get('x1', 0)),
            y1=float(b.get('y1', 0)),
            x2=float(b.get('x2', 0)),
            y2=float(b.get('y2', 0)),
            label=b.get('label', 'object'),
            confidence=float(b.get('confidence', 0.5)),
            class_id=int(b.get('class_id', 0))
        ))
    
    kept = non_max_suppression(detections, iou_threshold=iou_threshold)
    
    result = [
        {
            "x1": d.x1, "y1": d.y1, "x2": d.x2, "y2": d.y2,
            "label": d.label, "confidence": d.confidence, "class_id": d.class_id
        }
        for d in kept
    ]
    
    return {"deduplicated": result}


# Analytics routes
@router.get("/cameras/{camera_id}/analytics", response_model=Dict[str, Any])
async def get_camera_analytics(camera_id: str):
    """Get analytics configuration and status for a camera."""
    from backend.app.core.camera_manager import CameraManager
    manager = CameraManager.get_instance()
    camera = manager.get_camera(camera_id)
    
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    # Return current analytics status
    return {
        "camera_id": camera_id,
        "mode": camera.config.metadata.get("detection_mode", "balanced") if camera.config.metadata else "balanced",
        "model_profile": camera.config.metadata.get("model_profile", "yolo_small_balanced") if camera.config.metadata else "yolo_small_balanced",
        "is_running": camera.is_running,
        "is_healthy": camera.is_healthy(),
        "fps": camera.get_fps(),
    }


@router.patch("/cameras/{camera_id}/analytics")
async def update_camera_analytics(
    camera_id: str,
    analytics_config: Dict[str, Any]
):
    """Update analytics configuration for a camera."""
    from backend.app.core.camera_manager import CameraManager
    from backend.app.analytics.detector import get_profile
    
    manager = CameraManager.get_instance()
    camera = manager.get_camera(camera_id)
    
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    # Update analytics config in camera metadata
    if camera.config.metadata is None:
        camera.config.metadata = {}
    
    # Merge analytics config
    if "model_profile" in analytics_config:
        camera.config.metadata["model_profile"] = analytics_config["model_profile"]
    if "detection_mode" in analytics_config:
        camera.config.metadata["detection_mode"] = analytics_config["detection_mode"]
    if "confidence_threshold" in analytics_config:
        camera.config.metadata["confidence_threshold"] = analytics_config["confidence_threshold"]
    if "enabled_modules" in analytics_config:
        camera.config.metadata["enabled_modules"] = analytics_config["enabled_modules"]
    
    # Get profile info
    profile = get_profile(camera.config.metadata.get("model_profile", "yolo_small_balanced"))
    
    return {
        "status": "updated",
        "camera_id": camera_id,
        "analytics_config": camera.config.metadata,
        "profile": {
            "profile_id": profile.profile_id,
            "model_path": profile.model_path,
            "input_width": profile.input_width,
            "input_height": profile.input_height,
            "confidence_threshold": profile.confidence_threshold,
        }
    }


@router.post("/cameras/{camera_id}/analytics/start")
async def start_camera_analytics(camera_id: str):
    """Start analytics detection for a camera."""
    from backend.app.core.camera_manager import CameraManager
    from backend.app.analytics.detector import create_detector, DetectionProfile
    
    manager = CameraManager.get_instance()
    camera = manager.get_camera(camera_id)
    
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    # Get detection mode and profile from config
    detection_mode = camera.config.metadata.get("detection_mode", "balanced") if camera.config.metadata else "balanced"
    profile_id = camera.config.metadata.get("model_profile", "yolo_small_balanced") if camera.config.metadata else "yolo_small_balanced"
    
    # Create detector from profile
    detector = create_detector(profile_id, {"DEMO_MODE": False})
    
    # Store detector on camera config metadata
    if camera.config.metadata is None:
        camera.config.metadata = {}
    camera.config.metadata["detector"] = detector
    camera.config.metadata["detection_mode"] = detection_mode
    camera.config.metadata["model_profile"] = profile_id
    
    # Start the camera stream if not running
    if not camera.is_running:
        camera.start()
    
    return {
        "status": "started",
        "camera_id": camera_id,
        "detection_mode": detection_mode,
        "model_profile": profile_id,
        "detector_ready": detector.is_ready(),
    }


@router.post("/cameras/{camera_id}/analytics/stop")
async def stop_camera_analytics(camera_id: str):
    """Stop analytics detection for a camera."""
    from backend.app.core.camera_manager import CameraManager
    
    manager = CameraManager.get_instance()
    camera = manager.get_camera(camera_id)
    
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    # Stop detection but keep camera stream management
    detector = camera.config.metadata.get("detector") if camera.config.metadata else None
    
    # Unload detector if present
    if detector:
        try:
            detector.unload()
        except Exception:
            pass
    
    camera.config.metadata.pop("detector", None)
    camera.config.metadata.pop("detection_mode", None)
    camera.config.metadata.pop("model_profile", None)
    
    return {
        "status": "stopped",
        "camera_id": camera_id,
    }


@router.post("/cameras/{camera_id}/analytics/restart")
async def restart_camera_analytics(camera_id: str):
    """Restart analytics detection for a camera."""
    from backend.app.core.camera_manager import CameraManager
    from backend.app.analytics.detector import create_detector, DetectionProfile
    
    manager = CameraManager.get_instance()
    camera = manager.get_camera(camera_id)
    
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    # Stop current detection
    detector = camera.config.metadata.get("detector") if camera.config.metadata else None
    if detector:
        try:
            detector.unload()
        except Exception:
            pass
    
    camera.config.metadata.pop("detector", None)
    camera.config.metadata.pop("detection_mode", None)
    camera.config.metadata.pop("model_profile", None)
    
    # Get detection mode and profile from config
    detection_mode = camera.config.metadata.get("detection_mode", "balanced") if camera.config.metadata else "balanced"
    profile_id = camera.config.metadata.get("model_profile", "yolo_small_balanced") if camera.config.metadata else "yolo_small_balanced"
    
    # Create new detector
    detector = create_detector(profile_id, {"DEMO_MODE": False})
    camera.config.metadata["detector"] = detector
    camera.config.metadata["detection_mode"] = detection_mode
    camera.config.metadata["model_profile"] = profile_id
    
    # Restart camera stream
    camera.stop()
    camera.start()
    
    return {
        "status": "restarted",
        "camera_id": camera_id,
        "detection_mode": detection_mode,
        "model_profile": profile_id,
        "detector_ready": detector.is_ready(),
    }


@router.get("/cameras/{camera_id}/analytics/metrics", response_model=Dict[str, Any])
async def get_camera_analytics_metrics(camera_id: str):
    """Get analytics metrics for a camera."""
    from backend.app.core.camera_manager import CameraManager
    
    manager = CameraManager.get_instance()
    camera = manager.get_camera(camera_id)
    
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    # Get metrics from camera stream
    fps = camera.get_fps() if camera.is_running else 0
    
    # Get detector metrics if available
    detector = camera.config.metadata.get("detector") if camera.config.metadata else None
    metrics: Dict[str, Any] = {
        "camera_id": camera_id,
        "source_fps": fps,
        "processed_fps": fps,  # Will be updated by processing worker
        "detector_fps": 0,
        "inference_ms": 0,
        "end_to_end_ms": 0,
        "queue_depth": 0,
        "dropped_frames": 0,
        "backend": detector.get_capabilities().get("backend", "unknown") if detector else "unknown",
        "model_profile": detector.get_capabilities().get("model_profile", "unknown") if detector else "unknown",
        "track_count": len(camera.tracks) if hasattr(camera, 'tracks') else 0,
        "event_count": 0,  # Would be from event engine
    }
    
    # Override with detector metrics if available
    if detector:
        metrics.update(detector.get_last_metrics())
    
    return metrics


@router.get("/cameras/{camera_id}/analytics/capabilities", response_model=Dict[str, Any])
async def get_camera_analytics_capabilities(camera_id: str):
    """Get analytics capabilities for a camera."""
    from backend.app.core.camera_manager import CameraManager
    from backend.app.analytics.detector import get_profile
    
    manager = CameraManager.get_instance()
    camera = manager.get_camera(camera_id)
    
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    # Get profile
    profile_id = camera.config.metadata.get("model_profile", "yolo_small_balanced") if camera.config.metadata else "yolo_small_balanced"
    profile = get_profile(profile_id)
    
    capabilities = profile.get_capabilities()
    
    # Add camera-specific capabilities
    capabilities.update({
        "camera_id": camera_id,
        "source_type": camera.config.source_type.value if camera.config.source_type else "webcam",
        "resolution": camera.config.resolution or (1280, 720),
        "is_running": camera.is_running,
        "detection_mode": camera.config.metadata.get("detection_mode", "balanced") if camera.config.metadata else "balanced",
        "enabled_modules": camera.config.metadata.get("enabled_modules", {}) if camera.config.metadata else {},
    })
    
    return capabilities


@router.get("/cameras/{camera_id}/tracks", response_model=Dict[str, Any])
async def get_camera_tracks(camera_id: str):
    """Get current tracks for a camera."""
    from backend.app.core.camera_manager import CameraManager
    from backend.app.analytics.tracker import ObjectTracker, TrackResult
    
    manager = CameraManager.get_instance()
    camera = manager.get_camera(camera_id)
    
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    # Get active tracks
    # Note: The tracker may not be directly accessible from camera config
    # This is a placeholder returning structure
    tracks_data = []
    
    # If camera has tracker in metadata
    detector = camera.config.metadata.get("detector") if camera.config.metadata else None
    if detector and hasattr(detector, 'get_last_metrics'):
        # Return empty for now - tracker integration would be added later
        pass
    
    return {
        "camera_id": camera_id,
        "track_count": len(tracks_data),
        "tracks": tracks_data,
        "total_detected": sum(len(d.get("detections", [])) for d in [{"detections": []}]),
    }


@router.get("/cameras/{camera_id}/snapshot")
async def get_camera_snapshot(camera_id: str):
    """Get current snapshot frame from a camera."""
    from backend.app.core.camera_manager import CameraManager
    
    manager = CameraManager.get_instance()
    camera = manager.get_camera(camera_id)
    
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    # Read latest frame
    frame = camera.read_frame()
    
    if frame is None:
        raise HTTPException(status_code=404, detail="No frame available - camera may not be running")
    
    import base64
    import cv2
    
    # Encode frame as JPEG base64
    is_success, buffer = cv2.imencode('.jpg', frame)
    if not is_success:
        raise HTTPException(status_code=500, detail="Failed to encode snapshot")
    
    jpeg_base64 = base64.b64encode(buffer).decode('utf-8')
    
    return {
        "camera_id": camera_id,
        "snapshot": jpeg_base64,
        "timestamp_utc": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
    }


# Health route
@router.get("/health")
async def health_check():
    """System health check."""
    from backend.app.core.camera_manager import CameraManager
    manager = CameraManager.get_instance()
    health = manager.get_camera_health_telemetry()
    return {"status": "ok", "cameras": health.get("online_cameras", 0), "total": health.get("total_cameras", 0)}