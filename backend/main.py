"""
IBVAP Backend - Intelligent Border Video Analytics Platform
FastAPI server with WebSocket streaming for real-time video analytics.
"""
import asyncio
import json
import base64
import time
import logging
from contextlib import asynccontextmanager
from typing import Dict, List, Optional, Any

import cv2
import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, File, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from camera_stream import CameraManager, CameraConfig, StreamSourceType, create_camera_from_source
from inference import create_engine, LocateAnythingEngine
from tracker import ObjectTracker

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global instances
camera_manager = CameraManager()
engine = None
tracker = ObjectTracker(iou_threshold=0.3, max_age=30, min_hits=2)

# Configuration state
config = {
    "prompts": {
        "human": True,
        "vehicle": True,
        "face": True,
        "anpr": True,
        "suspicious": False,
        "night_time": False
    },
    "geofence": [],
    "camera_id": None,
    "inference_mode": "hybrid",
    "confidence_threshold": 0.5,
    "inference_enabled": True,
    "tracking_enabled": True,
    "alert_zones": [],
    "recording": False
}

# Active WebSocket connections
active_websockets: List[WebSocket] = []

# Alert history
alert_history: List[Dict] = []
max_alert_history = 500
alert_last_seen: Dict[tuple, float] = {}
alert_cooldown_seconds = 2.0

# Statistics
stats = {
    "frames_processed": 0,
    "total_detections": 0,
    "total_alerts": 0,
    "avg_inference_time": 0.0,
    "start_time": time.time()
}


import os
from datetime import datetime

LOGS_DIR = "logs"
os.makedirs(LOGS_DIR, exist_ok=True)

def save_alert_snapshot(alert, frame, tracked_objects):
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        alert_id = f"alert_{timestamp}_{alert.get('object_id', 'unknown')}"
        
        # Save image
        img_filename = os.path.join(LOGS_DIR, f"{alert_id}.jpg")
        cv2.imwrite(img_filename, frame)
        
        # Save log info
        log_filename = os.path.join(LOGS_DIR, f"{alert_id}.json")
        with open(log_filename, 'w') as f:
            json.dump({
                "alert": alert,
                "tracked_objects": tracked_objects,
                "timestamp": timestamp
            }, f, indent=2)
    except Exception as e:
        logger.error(f"Error saving alert snapshot: {e}")


def build_prompt_from_config(cfg: Dict) -> str:
    """Build inference prompt from feature toggles."""
    prompts = []
    p = cfg.get("prompts", {})

    if p.get("human"):
        prompts.append("person")
    if p.get("vehicle"):
        prompts.append("car</c>truck</c>motorcycle</c>bus</c>bicycle")
    if p.get("face"):
        prompts.append("face")
    if p.get("anpr"):
        prompts.append("license plate")
    if p.get("suspicious"):
        prompts.append("weapon</c>bag</c>suspicious object</c>unattended baggage")

    if not prompts:
        prompts.append("person")

    return "</c>".join(prompts)


def point_in_polygon(point: tuple, polygon: List[List[float]]) -> bool:
    """Ray casting algorithm to check if point is inside polygon."""
    if len(polygon) < 3:
        return False

    x, y = point
    inside = False
    j = len(polygon) - 1

    for i in range(len(polygon)):
        xi, yi = polygon[i]
        xj, yj = polygon[j]

        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
            inside = not inside
        j = i

    return inside


async def process_video_loop():
    """Background task to process video frames continuously."""
    global engine, stats

    # Initialize engine
    if engine is None:
        engine = await asyncio.to_thread(create_engine)

    while True:
        try:
            # Get active camera
            camera = camera_manager.get_active_camera()
            if not camera or not camera.is_healthy():
                await asyncio.sleep(1)
                continue

            # Read frame
            frame = camera.read_frame()
            if frame is None:
                await asyncio.sleep(0.033)
                continue

            # Run inference
            detections = []
            inference_time = 0
            if config.get("inference_enabled", True):
                start_time = time.time()
                prompt = build_prompt_from_config(config)

                detections = await asyncio.to_thread(
                    engine.process_frame,
                    frame,
                    prompt,
                    generation_mode=config.get("inference_mode", "hybrid"),
                    max_new_tokens=128,
                    temperature=0.1
                )
                inference_time = time.time() - start_time


            # Update statistics
            stats["frames_processed"] += 1
            stats["total_detections"] += len(detections)
            stats["avg_inference_time"] = (
                (stats["avg_inference_time"] * (stats["frames_processed"] - 1) + inference_time)
                / stats["frames_processed"]
            )

            # Track objects
            tracked_objects = []
            if config.get("tracking_enabled", True) and detections:
                tracked_objects = tracker.update(detections)
            else:
                # Convert detections to tracked format without tracking
                for index, det in enumerate(detections, start=1):
                    x_min, y_min, x_max, y_max, label, conf = det
                    tracked_objects.append({
                        "id": f"det-{index}",
                        "bbox": [x_min, y_min, x_max, y_max],
                        "label": label,
                        "confidence": conf
                    })

            # Draw on frame
            annotated_frame = frame.copy()
            for obj in tracked_objects:
                x_min, y_min, x_max, y_max = obj["bbox"]
                label = obj["label"]
                obj_id = obj["id"]
                conf = obj.get("confidence", 0.0)

                # Color based on label type
                color = get_label_color(label)

                # Draw bbox
                cv2.rectangle(annotated_frame, (x_min, y_min), (x_max, y_max), color, 2)

                # Draw label background
                label_text = f"ID:{obj_id} {label} {conf:.2f}"
                (tw, th), _ = cv2.getTextSize(label_text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
                cv2.rectangle(annotated_frame, (x_min, y_min - th - 8), (x_min + tw + 4, y_min), color, -1)
                cv2.putText(annotated_frame, label_text, (x_min + 2, y_min - 4),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

            # Draw geofence
            geofence = config.get("geofence", [])
            if geofence and len(geofence) >= 3:
                h, w = frame.shape[:2]
                pts = np.array([[int(p[0] * w), int(p[1] * h)] for p in geofence], np.int32)
                pts = pts.reshape((-1, 1, 2))
                cv2.polylines(annotated_frame, [pts], True, (0, 0, 255), 2)
                cv2.fillPoly(annotated_frame, [pts], (0, 0, 255, 30))

            # Alert Logic
            alerts = []
            poly_pts = geofence

            for obj in tracked_objects:
                x_min, y_min, x_max, y_max = obj["bbox"]
                label = obj["label"].lower()
                obj_id = obj["id"]

                # Threat detection alerts
                if any(kw in label for kw in ["weapon", "bag", "suspicious", "unattended"]):
                    alerts.append({
                        "type": "THREAT DETECTED",
                        "severity": "CRITICAL",
                        "message": f"Suspicious object identified: {obj['label']}",
                        "object_id": obj_id,
                        "bbox": obj["bbox"],
                        "timestamp": time.time()
                    })

                # Vehicle classification
                elif any(v in label for v in ["car", "truck", "bus", "motorcycle", "bicycle"]):
                    alerts.append({
                        "type": "VEHICLE DETECTED",
                        "severity": "INFO",
                        "message": f"{obj['label'].title()} detected (ID: {obj_id})",
                        "object_id": obj_id,
                        "bbox": obj["bbox"],
                        "timestamp": time.time()
                    })

                # Human detection
                elif "person" in label or "human" in label:
                    alerts.append({
                        "type": "HUMAN DETECTED",
                        "severity": "INFO",
                        "message": f"Person detected (ID: {obj_id})",
                        "object_id": obj_id,
                        "bbox": obj["bbox"],
                        "timestamp": time.time()
                    })

                # Virtual fence / Geofencing
                if poly_pts and len(poly_pts) >= 3:
                    # Check bottom center of bounding box (feet position)
                    cx = (x_min + x_max) / 2.0 / frame.shape[1]
                    cy = y_max / frame.shape[0]

                    if point_in_polygon((cx, cy), poly_pts):
                        alerts.append({
                            "type": "PERIMETER BREACH",
                            "severity": "CRITICAL",
                            "message": f"Intrusion detected in restricted zone: {obj['label']} (ID: {obj_id})",
                            "object_id": obj_id,
                            "bbox": obj["bbox"],
                            "zone": "restricted_area",
                            "timestamp": time.time()
                        })

            # Add to alert history
            now = time.time()
            filtered_alerts = []
            for alert in alerts:
                alert_key = (alert.get("type"), alert.get("object_id"), alert.get("zone", ""))
                if now - alert_last_seen.get(alert_key, 0) < alert_cooldown_seconds:
                    continue
                alert_last_seen[alert_key] = now
                filtered_alerts.append(alert)
            alerts = filtered_alerts

            for alert in alerts:
                alert_history.insert(0, alert)
                stats["total_alerts"] += 1
                save_alert_snapshot(alert, annotated_frame, tracked_objects)
                
            if len(alert_history) > max_alert_history:
                alert_history[:] = alert_history[:max_alert_history]

            # Broadcast to WebSockets
            if active_websockets:
                ret, buffer = cv2.imencode('.jpg', annotated_frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
                if ret:
                    frame_base64 = base64.b64encode(buffer).decode('utf-8')

                    payload = {
                        "frame": frame_base64,
                        "objects": tracked_objects,
                        "alerts": alerts,
                        "stats": {
                            "fps": camera.get_fps(),
                            "inference_ms": round(inference_time * 1000, 1) if engine.is_loaded else 0,
                            "detections": len(detections),
                            "tracks": len(tracked_objects),
                            "inference_available": engine.is_loaded
                        },
                        "detections_report": {
                            "query": prompt,
                            "boxes": [
                                {
                                    "x1": round(det[0] / frame.shape[1] * 1000),
                                    "y1": round(det[1] / frame.shape[0] * 1000),
                                    "x2": round(det[2] / frame.shape[1] * 1000),
                                    "y2": round(det[3] / frame.shape[0] * 1000),
                                    "confidence": det[5],
                                    "label": det[4],
                                } for det in detections
                            ],
                            "count": len(detections),
                            "latency_ms": round(inference_time * 1000, 1),
                            "model_loaded": engine.is_loaded if engine else False,
                            "image": {"width": frame.shape[1], "height": frame.shape[0]},
                        },
                        "timestamp": time.time()
                    }

                    # Send to all connected clients
                    disconnected = []
                    for ws in active_websockets:
                        try:
                            await ws.send_json(payload)
                        except Exception:
                            disconnected.append(ws)

                    # Clean up disconnected
                    for ws in disconnected:
                        if ws in active_websockets:
                            active_websockets.remove(ws)

        except Exception as e:
            logger.error(f"Error in video processing loop: {e}")
            import traceback
            traceback.print_exc()

        # Remove hardcoded 33ms FPS limit, sleep only slightly to yield to event loop
        # or calculate remaining time for 30 FPS if user prefers, but we remove the arbitrary limit.
        await asyncio.sleep(0.001)


def get_label_color(label: str) -> tuple:
    """Get color for label type."""
    label_lower = label.lower()
    if any(kw in label_lower for kw in ["weapon", "suspicious", "unattended", "threat"]):
        return (0, 0, 255)  # Red
    elif "face" in label_lower:
        return (255, 165, 0)  # Orange
    elif "license" in label_lower or "plate" in label_lower:
        return (255, 255, 0)  # Cyan
    elif any(v in label_lower for v in ["car", "truck", "bus", "motorcycle", "bicycle", "vehicle"]):
        return (0, 255, 255)  # Yellow
    elif "person" in label_lower or "human" in label_lower:
        return (0, 255, 0)  # Green
    else:
        return (255, 0, 255)  # Magenta


# Pydantic models
class ConfigUpdate(BaseModel):
    prompts: Optional[Dict[str, bool]] = None
    geofence: Optional[List[List[float]]] = None
    camera_id: Optional[str] = None
    inference_mode: Optional[str] = None
    confidence_threshold: Optional[float] = None
    tracking_enabled: Optional[bool] = None
    alert_zones: Optional[List[Dict]] = None
    recording: Optional[bool] = None


class CameraAdd(BaseModel):
    source: Any  # int or str
    camera_id: Optional[str] = None
    name: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    fps_target: int = 30
    resolution: Optional[List[int]] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting IBVAP Backend...")

    # Add default camera (webcam 0)
    default_cam = create_camera_from_source(0, "cam_0", "BOP-ALPHA-CAM-01")
    camera_manager.add_camera(default_cam)
    camera_manager.set_active_camera("cam_0")
    camera_manager.get_camera("cam_0").start()

    # Start video processing loop
    asyncio.create_task(process_video_loop())

    logger.info("IBVAP Backend started successfully")
    yield

    # Shutdown
    logger.info("Shutting down IBVAP Backend...")
    camera_manager.stop_all()


app = FastAPI(
    title="IBVAP - Intelligent Border Video Analytics Platform",
    description="AI-driven video analytics for border surveillance using LocateAnything-3B",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# WebSocket endpoint
@app.websocket("/ws/stream")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    active_websockets.append(websocket)
    logger.info(f"Client connected. Total: {len(active_websockets)}")

    try:
        # Send initial config
        await websocket.send_json({
            "type": "config",
            "config": config,
            "cameras": camera_manager.list_cameras()
        })

        while True:
            data = await websocket.receive_text()
            message = json.loads(data)

            if "config" in message:
                config.update(message["config"])
                # Update camera if changed
                if "camera_id" in message["config"]:
                    camera_id = message["config"]["camera_id"]
                    if camera_id != camera_manager._active_camera_id and camera_manager.set_active_camera(camera_id):
                        tracker.reset()
                        alert_last_seen.clear()

            elif "prompts" in message:
                config["prompts"].update(message["prompts"])

            elif "geofence" in message:
                config["geofence"] = message["geofence"]

    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        if websocket in active_websockets:
            active_websockets.remove(websocket)
        logger.info(f"Client disconnected. Total: {len(active_websockets)}")


# REST API endpoints
@app.get("/health")
async def health_check_alias():
    return await health_check()


@app.post("/detect")
@app.post("/api/detect")
async def detect_image(query: str = Form("person"), image: UploadFile = File(...)):
    """Zero-shot detection on a single uploaded image (SENTINEL recon flow).

    Returns boxes in normalized [0, 1000] coordinates to match the frontend canvas.
    """
    global engine
    t0 = time.time()
    try:
        raw = await image.read()
        if not raw:
            logger.error("Image upload failed: Empty image")
            raise HTTPException(status_code=400, detail="Empty image upload")
        
        try:
            from PIL import Image
            import io
            pil_img = Image.open(io.BytesIO(raw)).convert("RGB")
            frame = np.array(pil_img)
            # Convert RGB to BGR for OpenCV compatibility
            frame = frame[:, :, ::-1].copy()
        except Exception as e:
            logger.error(f"Image decode failed: {e}")
            raise HTTPException(status_code=400, detail=f"Could not decode image: {e}")
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Unexpected error during image read: {e}")
        raise HTTPException(status_code=500, detail=str(e))

    if engine is None:
        engine = await asyncio.to_thread(create_engine)

    h, w = frame.shape[:2]
    prompt = (query or "person").strip() or "person"
    detections = await asyncio.to_thread(
        engine.process_frame,
        frame,
        prompt,
        generation_mode=config.get("inference_mode", "hybrid"),
        max_new_tokens=128,
        temperature=0.1,
    )

    boxes = []
    annotated_frame = frame.copy()
    for det in detections or []:
        try:
            x_min, y_min, x_max, y_max, label, conf = det
            
            # Color based on label type
            color = get_label_color(label)

            # Draw bbox
            cv2.rectangle(annotated_frame, (int(x_min), int(y_min)), (int(x_max), int(y_max)), color, 2)

            # Draw label background
            label_text = f"{label} {float(conf):.2f}"
            (tw, th), _ = cv2.getTextSize(label_text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(annotated_frame, (int(x_min), int(y_min) - th - 8), (int(x_min) + tw + 4, int(y_min)), color, -1)
            cv2.putText(annotated_frame, label_text, (int(x_min) + 2, int(y_min) - 4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

        except (TypeError, ValueError):
            continue
        boxes.append({
            "x1": max(0, min(1000, round(x_min / w * 1000))),
            "y1": max(0, min(1000, round(y_min / h * 1000))),
            "x2": max(0, min(1000, round(x_max / w * 1000))),
            "y2": max(0, min(1000, round(y_max / h * 1000))),
            "confidence": float(conf),
            "label": label,
        })

    ret, buffer = cv2.imencode('.jpg', annotated_frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
    output_image = None
    if ret:
        output_image = base64.b64encode(buffer).decode('utf-8')

    return {
        "query": prompt,
        "boxes": boxes,
        "count": len(boxes),
        "latency_ms": round((time.time() - t0) * 1000, 1),
        "model_loaded": bool(getattr(engine, "is_loaded", False)),
        "image": {"width": w, "height": h},
        "output_image": output_image,
    }


@app.get("/api/health")
async def health_check():
    camera = camera_manager.get_active_camera()
    return {
        "status": "healthy",
        "model_loaded": engine.is_loaded if engine else False,
        "camera_active": camera is not None and camera.is_healthy(),
        "camera_fps": camera.get_fps() if camera else 0,
        "connected_clients": len(active_websockets),
        "uptime": time.time() - stats["start_time"]
    }


@app.get("/api/config")
async def get_config():
    return {
        "config": config,
        "cameras": camera_manager.list_cameras(),
        "active_camera": camera_manager._active_camera_id
    }


@app.post("/api/config")
async def update_config(update: ConfigUpdate):
    update_dict = update.model_dump(exclude_unset=True)
    config.update(update_dict)

    # Handle camera switch
    if "camera_id" in update_dict and update_dict["camera_id"]:
        camera_id = update_dict["camera_id"]
        if camera_id != camera_manager._active_camera_id and camera_manager.set_active_camera(camera_id):
            tracker.reset()
            alert_last_seen.clear()

    # Broadcast config update to all clients
    for ws in active_websockets:
        try:
            await ws.send_json({"type": "config", "config": config})
        except Exception:
            pass

    return {"status": "success", "config": config}


@app.get("/api/cameras")
async def list_cameras():
    return {"cameras": camera_manager.list_cameras()}


@app.post("/api/cameras")
async def add_camera(camera_data: CameraAdd):
    cam_config = create_camera_from_source(
        source=camera_data.source,
        camera_id=camera_data.camera_id,
        name=camera_data.name,
        username=camera_data.username,
        password=camera_data.password,
        fps_target=camera_data.fps_target,
        resolution=tuple(camera_data.resolution) if camera_data.resolution else None
    )

    success = camera_manager.add_camera(cam_config)
    if not success:
        raise HTTPException(status_code=400, detail="Camera ID already exists")

    # Auto-switch to new camera if it's the first one
    if len(camera_manager.cameras) == 1:
        camera_manager.set_active_camera(cam_config.id)
    camera_manager.get_camera(cam_config.id).start()

    return {"status": "success", "camera": cam_config.id}


@app.delete("/api/cameras/{camera_id}")
async def remove_camera(camera_id: str):
    success = camera_manager.remove_camera(camera_id)
    if not success:
        raise HTTPException(status_code=404, detail="Camera not found")
    return {"status": "success"}

@app.post("/api/cameras/{camera_id}/start")
async def start_camera(camera_id: str):
    camera = camera_manager.get_camera(camera_id)
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    success = camera.start()
    if not success:
        raise HTTPException(status_code=500, detail="Failed to start camera")
    return {"status": "success", "camera": camera_id}

@app.post("/api/cameras/{camera_id}/stop")
async def stop_camera(camera_id: str):
    camera = camera_manager.get_camera(camera_id)
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    camera.stop()
    return {"status": "success", "camera": camera_id}


@app.put("/api/cameras/{camera_id}")
async def update_camera(camera_id: str, camera_data: CameraAdd):
    if camera_id not in camera_manager.cameras:
        raise HTTPException(status_code=404, detail="Camera not found")

    existing = camera_manager.cameras[camera_id].config
    was_active = camera_manager._active_camera_id == camera_id
    camera_manager.remove_camera(camera_id)
    cam_config = create_camera_from_source(
        source=camera_data.source,
        camera_id=camera_id,
        name=camera_data.name,
        username=camera_data.username or existing.username,
        password=camera_data.password or existing.password,
        fps_target=camera_data.fps_target,
        resolution=tuple(camera_data.resolution) if camera_data.resolution else None
    )
    camera_manager.add_camera(cam_config)
    camera_manager.get_camera(camera_id).start()
    if was_active:
        camera_manager.set_active_camera(camera_id)
    return {"status": "success", "camera": camera_id}


@app.post("/api/cameras/{camera_id}/activate")
async def activate_camera(camera_id: str):
    success = camera_manager.set_active_camera(camera_id)
    if not success:
        raise HTTPException(status_code=404, detail="Camera not found")
    return {"status": "success", "active_camera": camera_id}


@app.get("/api/alerts")
async def get_alerts(limit: int = 100, severity: Optional[str] = None):
    alerts = alert_history[:limit]
    if severity:
        alerts = [a for a in alerts if a.get("severity") == severity.upper()]
    return {"alerts": alerts, "total": len(alert_history)}


@app.get("/api/stats")
async def get_stats():
    camera = camera_manager.get_active_camera()
    return {
        "frames_processed": stats["frames_processed"],
        "total_detections": stats["total_detections"],
        "total_alerts": stats["total_alerts"],
        "avg_inference_ms": round(stats["avg_inference_time"] * 1000, 1),
        "camera_fps": camera.get_fps() if camera else 0,
        "active_tracks": len(tracker.tracks),
        "uptime_seconds": round(time.time() - stats["start_time"], 1),
        "connected_clients": len(active_websockets)
    }


@app.get("/api/tracks")
async def get_tracks():
    return {"tracks": tracker.get_all_tracks()}


@app.post("/api/reset")
async def reset_system():
    global stats, alert_history, alert_last_seen
    tracker.reset()
    alert_history.clear()
    alert_last_seen.clear()
    stats = {
        "frames_processed": 0,
        "total_detections": 0,
        "total_alerts": 0,
        "avg_inference_time": 0.0,
        "start_time": time.time()
    }
    return {"status": "success"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)