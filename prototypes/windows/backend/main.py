"""
IBVAP Backend - Intelligent Border Video Analytics Platform
FastAPI server with WebSocket streaming for real-time video analytics.
"""
import asyncio
import json
import base64
import time
import logging
from pathlib import Path
from uuid import uuid4
from fastapi.responses import Response
from contextlib import asynccontextmanager
from typing import Dict, List, Optional, Any

import cv2
import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, File, UploadFile, Form, Depends, Security, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import aiohttp

security = HTTPBearer()

def require_admin(credentials: HTTPAuthorizationCredentials = Security(security)):
    if credentials.credentials != "admin_secret":
        raise HTTPException(status_code=403, detail="Admin role required")
    return "admin"

def require_operator(credentials: HTTPAuthorizationCredentials = Security(security)):
    if credentials.credentials not in ["admin_secret", "operator_secret"]:
        raise HTTPException(status_code=403, detail="Operator or Admin role required")
    return "operator"

from camera_stream import CameraManager, CameraConfig, StreamSourceType, create_camera_from_source
from inference import LocateAnythingEngine
import local_models
from tracker import ObjectTracker

import os
import easyocr
import threading
import collections
# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global instances
camera_manager = CameraManager()
engine = None
engine_is_running = False
engine_logs: List[str] = []
tracker = ObjectTracker(iou_threshold=0.3, max_age=90, min_hits=2)
ocr_reader = None
ocr_lock = threading.Lock()

def read_plate(crop):
    global ocr_reader
    with ocr_lock:
        if ocr_reader is None:
            ocr_reader = easyocr.Reader(['en'])
        return ocr_reader.readtext(crop)

# Extracted metadata cache (obj_id -> extracted info)
extracted_metadata: Dict[str, str] = {}
processing_objects = set()
WATCHLIST_DIR = "backend/watchlist"
os.makedirs(WATCHLIST_DIR, exist_ok=True)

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
    "tripwires": [],
    "webhooks": [],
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

import hashlib

# Alert history
alert_history: List[Dict] = []
blockchain_last_hash = "GENESIS_BLOCK"
max_alert_history = 500
alert_last_seen: Dict[tuple, float] = {}
alert_cooldown_seconds = 2.0

# Statistics
stats = {
    "frames_processed": 0,
    "total_detections": 0,
    "total_alerts": 0,
    "avg_inference_time": 0.0,
    "inference_count": 0,
    "start_time": time.time()
}


import os
from datetime import datetime

LOGS_DIR = "logs"
os.makedirs(LOGS_DIR, exist_ok=True)

def save_detection_image(frame):
    folder = Path(LOGS_DIR) / "detections"
    folder.mkdir(exist_ok=True)
    name = datetime.now().strftime("%Y%m%d_%H%M%S_%f") + "_" + uuid4().hex[:8] + ".jpg"
    if not cv2.imwrite(str(folder / name), frame):
        raise OSError("Could not write detection image")
    return "logs/detections/" + name


def infer_live(detector, frame, prompt, **kwargs):
    start = time.perf_counter()
    rows = detector.process_frame(frame, prompt, **kwargs)
    return rows, time.perf_counter() - start


def save_alert_snapshot(alert, frame, tracked_objects):
    global blockchain_last_hash
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        alert_id = f"alert_{timestamp}_{alert.get('object_id', 'unknown')}"
        
        # Save frame
        img_filename = f"{LOGS_DIR}/{alert_id}.jpg"
        cv2.imwrite(img_filename, frame)
        alert["snapshot"] = f"logs/{alert_id}.jpg"
        
        # Construct payload
        payload = {
            "alert": alert,
            "tracked_objects": tracked_objects,
            "timestamp": timestamp,
            "previous_hash": blockchain_last_hash
        }
        
        # Calculate current hash (Blockchain Audit Trail)
        payload_str = json.dumps(payload, sort_keys=True)
        current_hash = hashlib.sha256(payload_str.encode()).hexdigest()
        payload["hash"] = current_hash
        blockchain_last_hash = current_hash
        
        # Save JSON
        log_filename = f"{LOGS_DIR}/{alert_id}.json"
        with open(log_filename, 'w') as f:
            json.dump(payload, f, indent=2)
    except Exception as e:
        logger.error(f"Error saving alert snapshot: {e}")


def build_prompt_from_config(cfg: Dict) -> str:
    """Build inference prompt from feature toggles and custom queries."""
    prompts = []
    
    # Add custom prompt from frontend if available
    custom = cfg.get("custom_prompt")
    if custom:
        # Split by comma and format for LocateAnything (using </c> separator)
        custom_parts = [p.strip() for p in custom.split(",") if p.strip()]
        if custom_parts:
            prompts.append("</c>".join(custom_parts))

    p = cfg.get("prompts", {})
    modules = cfg.get("enabled_modules", {})
    prompts.extend(cfg.get("enabled_classes", []))

    if p.get("human") and modules.get("person", True):
        prompts.append("person")
    if p.get("vehicle") and modules.get("vehicle", True):
        prompts.append("car</c>truck</c>motorcycle</c>bus</c>bicycle")
    if p.get("face") and modules.get("face", True):
        prompts.append("face")
    if p.get("anpr") and modules.get("anpr", True):
        prompts.append("license plate")
    if p.get("suspicious") and modules.get("bag", True):
        prompts.append("weapon</c>bag</c>suspicious object</c>unattended baggage</c>person climbing fence</c>person scaling wall")

    return "</c>".join(prompts)


def ccw(A, B, C):
    """Check if three points are listed in a counter-clockwise order."""
    return (C[1]-A[1]) * (B[0]-A[0]) > (B[1]-A[1]) * (C[0]-A[0])

def line_intersects(A, B, C, D):
    """Return true if line segments AB and CD intersect."""
    return ccw(A, C, D) != ccw(B, C, D) and ccw(A, B, C) != ccw(A, B, D)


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
    
async def process_crop_background(obj_id: str, frame: np.ndarray, bbox: list, label: str):
    """Run heavy OCR or Face Recognition in the background."""
    if obj_id in processing_objects or obj_id in extracted_metadata:
        return
    
    processing_objects.add(obj_id)
    x_min, y_min, x_max, y_max = [int(v) for v in bbox]
    # Ensure bounds
    h, w = frame.shape[:2]
    x_min, y_min = max(0, x_min), max(0, y_min)
    x_max, y_max = min(w, x_max), min(h, y_max)
    
    if x_max <= x_min or y_max <= y_min:
        processing_objects.remove(obj_id)
        return
        
    crop = frame[y_min:y_max, x_min:x_max]
    
    try:
        if "license plate" in label and easyocr:
            results = await asyncio.to_thread(read_plate, crop)
            text = " ".join([r[1] for r in results if r[2] > 0.3])
            if text:
                extracted_metadata[obj_id] = f"Plate: {text}"
                logger.info(f"ANPR Extracted: {text}")
        elif "face" in label:
            # Only search if watchlist has images
            if any(f.endswith(('.jpg', '.png', '.jpeg')) for f in os.listdir(WATCHLIST_DIR)):
                from deepface import DeepFace
                dfs = await asyncio.to_thread(
                    DeepFace.find, 
                    img_path=crop, 
                    db_path=WATCHLIST_DIR, 
                    enforce_detection=False,
                    silent=True
                )
                if dfs and len(dfs) > 0 and len(dfs[0]) > 0:
                    match_path = dfs[0].iloc[0]['identity']
                    name = os.path.basename(match_path).split('.')[0].upper()
                    extracted_metadata[obj_id] = f"MATCH: {name}"
                    logger.info(f"FRS Match: {name}")
    except Exception as e:
        logger.error(f"Background processing error for {label}: {e}")
    finally:
        processing_objects.remove(obj_id)


async def dispatch_webhook(alert_data: Dict):
    """Dispatch alert to configured webhooks."""
    urls = config.get("webhooks", [])
    if not urls:
        return
    async with aiohttp.ClientSession() as session:
        for url in urls:
            try:
                # Strip out large base64 snapshot string if present to keep payload light
                payload = {k: v for k, v in alert_data.items() if k != "snapshot_base64"}
                async with session.post(url, json=payload, timeout=5) as resp:
                    if resp.status >= 400:
                        logger.error(f"Webhook failed {url}: {resp.status}")
            except Exception as e:
                logger.error(f"Webhook error {url}: {e}")

async def process_video_loop():
    """Background task to process video frames continuously."""
    global engine, stats



    last_frame_time = time.monotonic()
    last_inference_task = None
    last_detections = []
    inference_time = 0
    last_saved = {}
    result_times = collections.deque()
    inference_frame = None
    inference_camera = None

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

            # Low-light enhancement (Night Time)
            if config.get("prompts", {}).get("night_time", False) and config.get("enabled_modules", {}).get("night_enhancement", True):
                # Convert to LAB space and apply CLAHE to L-channel
                lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
                l, a, b = cv2.split(lab)
                clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
                cl = clahe.apply(l)
                limg = cv2.merge((cl,a,b))
                frame = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)

            # Run inference asynchronously to avoid blocking the video loop
            new_detections_available = False
            prompt = build_prompt_from_config(config)
            detections = []
            if engine and engine.is_loaded and config.get("inference_enabled", True):
                detections = last_detections

                if last_inference_task is None or last_inference_task.done():
                    if last_inference_task is not None:
                        try:
                            rows, inference_time = last_inference_task.result()
                            result_times.append(time.monotonic())
                            stats["inference_count"] += 1
                            stats["avg_inference_time"] += (inference_time - stats["avg_inference_time"]) / stats["inference_count"]
                            last_detections = [row for row in rows if row[5] >= config.get("confidence_threshold", 0.5)]
                            last_inference_task = None
                            detections = last_detections
                            new_detections_available = True
                            if inference_camera != camera.config.id:
                                last_detections = detections = []
                            elif detections and time.monotonic() - last_saved.get(inference_camera, -10) >= 5:
                                snapshot = inference_frame.copy()
                                for x1, y1, x2, y2, label, confidence in detections:
                                    cv2.rectangle(snapshot, (int(x1), int(y1)), (int(x2), int(y2)), (0, 220, 0), 2)
                                    cv2.putText(snapshot, f"{label} {confidence:.2f}", (int(x1), max(20, int(y1))), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 220, 0), 2)
                                await asyncio.to_thread(save_detection_image, snapshot)
                                last_saved[inference_camera] = time.monotonic()
                        except Exception as e:
                            last_inference_task = None
                            last_detections = detections = []
                            logger.error(f"Inference error: {e}")
                    
                    if not prompt:
                        # If no prompts are selected, clear detections and skip inference
                        last_detections = []
                        detections = []
                        new_detections_available = True
                    elif stats["frames_processed"] % max(1, int(config.get("detection_interval", 1))) == 0:
                        inference_frame = frame.copy()
                        inference_camera = camera.config.id
                        # Use generation_mode="fast" and max_new_tokens=512 for much faster response
                        last_inference_task = asyncio.create_task(
                            asyncio.to_thread(
                                infer_live, engine,
                                inference_frame,
                                prompt,
                                generation_mode=config.get("inference_mode", "fast"),
                                max_new_tokens=512,
                                temperature=0.1,
                                **({"imgsz": {"fast": 416, "balanced": 640, "accurate": 768, "forensic": 960, "demo": 320}.get(config.get("analytics_mode"), 640)} if isinstance(engine, local_models.YoloEngine) else {})
                            )
                        )


            now_frame = time.monotonic()
            processed_fps = 1 / max(now_frame - last_frame_time, 0.0001)
            last_frame_time = now_frame
            # Update statistics
            stats["frames_processed"] += 1
            stats["total_detections"] += len(detections) if new_detections_available else 0
            while result_times and result_times[0] <= time.monotonic() - 1:
                result_times.popleft()

            # Track objects
            tracked_objects = []
            if config.get("tracking_enabled", True):
                if new_detections_available:
                    tracked_objects = tracker.update(detections)
                else:
                    # When waiting for inference, feed empty detections to trigger prediction and smooth movement
                    tracked_objects = tracker.update([])
            elif detections:
                # Convert detections to tracked format without tracking
                for index, det in enumerate(detections, start=1):
                    x_min, y_min, x_max, y_max, label, conf = det
                    tracked_objects.append({
                        "id": f"det-{index}",
                        "bbox": [x_min, y_min, x_max, y_max],
                        "label": label,
                        "confidence": conf,
                        "is_loitering": False,
                        "is_erratic": False,
                        "history": []
                    })
            annotated_frame = frame.copy()
            for obj in tracked_objects:
                x_min, y_min, x_max, y_max = obj["bbox"]
                label = obj["label"]
                obj_id = obj["id"]
                conf = obj.get("confidence", 0.0)

                # Trigger background OCR/FRS on first few hits
                if obj.get("hits", 0) > 2 and obj.get("hits", 0) < 10:
                    if "license plate" in label.lower() or "face" in label.lower():
                        asyncio.create_task(process_crop_background(obj_id, frame, obj["bbox"], label.lower()))

                # Append extracted metadata if available
                ext_meta = extracted_metadata.get(obj_id)
                display_label = f"ID:{obj_id} {label} {conf:.2f}"
                if ext_meta:
                    display_label += f" [{ext_meta}]"

                # Color based on label type
                color = get_label_color(label)

                # Draw bbox with custom styles
                style = config.get("detection_style", "standard")
                if style == "blinking":
                    if int(time.time() * 6) % 2 == 0:
                        pass # blink off
                    else:
                        cv2.rectangle(annotated_frame, (int(x_min), int(y_min)), (int(x_max), int(y_max)), color, 3)
                elif style == "highlight":
                    overlay = annotated_frame.copy()
                    cv2.rectangle(overlay, (int(x_min), int(y_min)), (int(x_max), int(y_max)), color, -1)
                    cv2.addWeighted(overlay, 0.4, annotated_frame, 0.6, 0, annotated_frame)
                    cv2.rectangle(annotated_frame, (int(x_min), int(y_min)), (int(x_max), int(y_max)), color, 2)
                elif style == "cube":
                    offset = int((x_max - x_min) * 0.15)
                    cv2.rectangle(annotated_frame, (int(x_min) + offset, int(y_min) - offset), (int(x_max) + offset, int(y_max) - offset), color, 1)
                    cv2.rectangle(annotated_frame, (int(x_min), int(y_min)), (int(x_max), int(y_max)), color, 2)
                    cv2.line(annotated_frame, (int(x_min), int(y_min)), (int(x_min) + offset, int(y_min) - offset), color, 1)
                    cv2.line(annotated_frame, (int(x_max), int(y_min)), (int(x_max) + offset, int(y_min) - offset), color, 1)
                    cv2.line(annotated_frame, (int(x_min), int(y_max)), (int(x_min) + offset, int(y_max) - offset), color, 1)
                    cv2.line(annotated_frame, (int(x_max), int(y_max)), (int(x_max) + offset, int(y_max) - offset), color, 1)
                elif style == "skeleton":
                    cx, cy = int((x_min + x_max)/2), int((y_min + y_max)/2)
                    cv2.line(annotated_frame, (cx, int(y_min)), (cx, int(y_max)), color, 2)
                    cv2.line(annotated_frame, (int(x_min), cy), (int(x_max), cy), color, 2)
                    cv2.circle(annotated_frame, (cx, cy), 5, color, -1)
                else: # standard
                    cv2.rectangle(annotated_frame, (int(x_min), int(y_min)), (int(x_max), int(y_max)), color, 2)
                
                # Draw trajectory path
                history = obj.get("history", [])
                if len(history) > 1:
                    pts = np.array(history, np.int32).reshape((-1, 1, 2))
                    cv2.polylines(annotated_frame, [pts], False, color, 2)

                # Draw label background
                (tw, th), _ = cv2.getTextSize(display_label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
                cv2.rectangle(annotated_frame, (int(x_min), int(y_min) - th - 8), (int(x_min) + tw + 4, int(y_min)), color, -1)
                cv2.putText(annotated_frame, display_label, (int(x_min) + 2, int(y_min) - 4),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

            # Draw geofence
            geofence = config.get("geofence", []) if config.get("enabled_modules", {}).get("geofence", True) else []
            if geofence and len(geofence) >= 3:
                h, w = frame.shape[:2]
                pts = np.array([[int(p[0] * w), int(p[1] * h)] for p in geofence], np.int32)
                pts = pts.reshape((-1, 1, 2))
                cv2.polylines(annotated_frame, [pts], True, (0, 0, 255), 2)
                cv2.fillPoly(annotated_frame, [pts], (0, 0, 255, 30))

            # Draw tripwires
            tripwires = config.get("tripwires", [])
            for tw in tripwires:
                if len(tw) == 2:
                    h, w = frame.shape[:2]
                    pt1 = (int(tw[0][0] * w), int(tw[0][1] * h))
                    pt2 = (int(tw[1][0] * w), int(tw[1][1] * h))
                    cv2.line(annotated_frame, pt1, pt2, (0, 255, 255), 2)

            # Alert Logic
            alerts = []
            poly_pts = geofence

            for obj in tracked_objects:
                x_min, y_min, x_max, y_max = obj["bbox"]
                label = obj["label"].lower()
                obj_id = obj["id"]
                ext_meta = extracted_metadata.get(obj_id, "")
                is_loitering = obj.get("is_loitering", False)
                is_erratic = obj.get("is_erratic", False)

                alert = None

                # Threat detection alerts
                if any(kw in label for kw in ["weapon", "bag", "suspicious", "unattended"]):
                    alert = {
                        "type": "THREAT DETECTED",
                        "severity": "CRITICAL",
                        "message": f"Suspicious object identified: {obj['label']} {ext_meta}",
                    }
                elif any(kw in label for kw in ["climbing", "scaling"]):
                    alert = {
                        "type": "PERIMETER SCALING",
                        "severity": "CRITICAL",
                        "message": f"Scaling activity identified: {obj['label']} {ext_meta}",
                    }

                # Face Recognition Watchlist
                elif "face" in label and "MATCH:" in ext_meta:
                    alert = {
                        "type": "WATCHLIST MATCH",
                        "severity": "CRITICAL",
                        "message": f"Watchlist subject identified: {ext_meta}",
                    }
                    
                # Loitering
                elif is_loitering and ("person" in label or "vehicle" in label or "car" in label):
                    alert = {
                        "type": "LOITERING DETECTED",
                        "severity": "WARNING",
                        "message": f"Loitering suspected for {obj['label']} (ID: {obj_id})",
                    }
                    
                # Erratic Movement
                elif is_erratic and ("person" in label or "vehicle" in label or "car" in label):
                    alert = {
                        "type": "ERRATIC MOVEMENT",
                        "severity": "WARNING",
                        "message": f"Erratic trajectory for {obj['label']} (ID: {obj_id})",
                    }

                # Vehicle / ANPR
                elif any(v in label for v in ["car", "truck", "bus", "motorcycle", "bicycle", "license plate"]):
                    alert = {
                        "type": "VEHICLE DETECTED",
                        "severity": "INFO",
                        "message": f"{obj['label'].title()} detected (ID: {obj_id}) {ext_meta}",
                    }

                # Human detection
                elif "person" in label or "human" in label:
                    alert = {
                        "type": "HUMAN DETECTED",
                        "severity": "INFO",
                        "message": f"Person detected (ID: {obj_id}) {ext_meta}",
                    }

                if alert:
                    alert.update({
                        "object_id": obj_id,
                        "bbox": obj["bbox"],
                        "timestamp": time.time()
                    })
                    alerts.append(alert)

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

                # Tripwire intersection
                history = obj.get("history", [])
                if len(history) >= 2 and tripwires:
                    p1 = history[-2]
                    p2 = history[-1]
                    for tw_idx, tw in enumerate(tripwires):
                        if len(tw) == 2:
                            h, w = frame.shape[:2]
                            tw_p1 = (tw[0][0] * w, tw[0][1] * h)
                            tw_p2 = (tw[1][0] * w, tw[1][1] * h)
                            if line_intersects(p1, p2, tw_p1, tw_p2):
                                alerts.append({
                                    "type": "TRIPWIRE CROSSED",
                                    "severity": "CRITICAL",
                                    "message": f"Tripwire breached by: {obj['label']} (ID: {obj_id})",
                                    "object_id": obj_id,
                                    "bbox": obj["bbox"],
                                    "zone": f"tripwire_{tw_idx}",
                                    "timestamp": time.time()
                                })

            # Unauthorized Night Gathering
            if config.get("prompts", {}).get("night_time", False) and config.get("enabled_modules", {}).get("night_enhancement", True):
                human_count = sum(1 for obj in tracked_objects if "person" in obj["label"].lower() or "human" in obj["label"].lower())
                if human_count >= 3:
                    alerts.append({
                        "type": "UNAUTHORIZED GATHERING",
                        "severity": "WARNING",
                        "message": f"Unauthorized night gathering detected ({human_count} persons)",
                        "object_id": "group",
                        "bbox": [0,0,0,0],
                        "zone": "global",
                        "timestamp": time.time()
                    })

            # Add to alert history
            now = time.time()
            filtered_alerts = []
            for alert in alerts:
                alert_key = (alert.get("type"), alert.get("object_id"), alert.get("zone", ""))
                if now - alert_last_seen.get(alert_key, 0) < config.get("event_cooldown_seconds", alert_cooldown_seconds):
                    continue
                alert_last_seen[alert_key] = now
                filtered_alerts.append(alert)
            alerts = filtered_alerts

            # Frame buffer for video evidence (5 seconds before)
            if 'frame_buffer' not in locals():
                frame_buffer = collections.deque(maxlen=150)
                record_frames_left = 0
                video_writer = None

            encoded, jpeg = cv2.imencode('.jpg', annotated_frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
            if encoded:
                frame_buffer.append(jpeg)
            
            for alert in alerts:
                alert_history.insert(0, alert)
                stats["total_alerts"] += 1
                save_alert_snapshot(alert, annotated_frame, tracked_objects)
                if alert.get("severity") == "CRITICAL":
                    asyncio.create_task(dispatch_webhook(alert))
                    if record_frames_left == 0:
                        record_frames_left = 150 # record next 5 seconds
                    filename = f"logs/clip_{int(time.time())}.mp4"
                    h, w = annotated_frame.shape[:2]
                    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
                    video_writer = cv2.VideoWriter(filename, fourcc, 30.0, (w, h))
                    for f in frame_buffer:
                        video_writer.write(cv2.imdecode(f, cv2.IMREAD_COLOR))
                    alert["video_clip"] = filename

            if record_frames_left > 0 and video_writer:
                video_writer.write(annotated_frame)
                record_frames_left -= 1
                if record_frames_left == 0:
                    video_writer.release()
                    video_writer = None
                
            if len(alert_history) > max_alert_history:
                alert_history[:] = alert_history[:max_alert_history]

            # Broadcast to WebSockets
            if active_websockets and encoded:
                frame_base64 = base64.b64encode(jpeg).decode('utf-8')

                payload = {
                    "frame": frame_base64,
                    "objects": tracked_objects,
                    "alerts": alerts,
                    "stats": {
                        "fps": camera.get_fps(),
                        "processed_fps": processed_fps,
                        "detector_fps": len(result_times),
                        "total_alerts": stats["total_alerts"],
                        "frames_processed": stats["frames_processed"],
                        "total_detections": stats["total_detections"],
                        "queue_depth": int(last_inference_task is not None and not last_inference_task.done()),
                        "inference_ms": round(inference_time * 1000, 1) if engine and engine.is_loaded else 0,
                        "detections": len(detections),
                        "tracks": len(tracked_objects),
                        "inference_available": bool(engine and engine.is_loaded)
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
    tripwires: Optional[List[List[List[float]]]] = None
    webhooks: Optional[List[str]] = None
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

    devices = await scan_cameras()
    for device in devices["available_cameras"]:
        index = device["id"]
        camera = create_camera_from_source(index, f"cam_{index}", f"Local camera {index}")
        if camera_manager.add_camera(camera):
            if not await asyncio.to_thread(camera_manager.get_camera(camera.id).start):
                camera_manager.remove_camera(camera.id)

    if local_models.installed("yolov8n"):
        try:
            await manage_model("yolov8n", "start")
        except HTTPException as exc:
            logger.warning("Default YOLO detector could not start: %s", exc.detail)
    video_task = asyncio.create_task(process_video_loop())
    yield

    # Shutdown
    logger.info("Shutting down IBVAP Backend...")
    video_task.cancel()
    camera_manager.stop_all()
    # Optionally stop engine on shutdown
    global engine_is_running
    engine_is_running = False


app = FastAPI(
    title="IBVAP - Intelligent Border Video Analytics Platform",
    description="AI-driven video analytics for border surveillance using LocateAnything-3B",
    version="1.0.0",
    lifespan=lifespan
)

import os
from fastapi.responses import FileResponse
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

from fastapi.staticfiles import StaticFiles

PUBLIC_DIR = os.path.join(PROJECT_ROOT, "public")

@app.get("/")
async def serve_landing():
    return FileResponse(os.path.join(PUBLIC_DIR, "index.html"), headers={"Cache-Control": "no-cache, no-store, must-revalidate"})

@app.get("/integrated_frontend.html")
async def serve_dashboard():
    return FileResponse(os.path.join(PUBLIC_DIR, "integrated_frontend.html"), headers={"Cache-Control": "no-cache, no-store, must-revalidate"})

@app.get("/README.md")
async def serve_readme():
    return FileResponse(os.path.join(PROJECT_ROOT, "README.md"))

app.mount("/assets", StaticFiles(directory=os.path.join(PUBLIC_DIR, "assets")), name="assets")
app.mount("/docs", StaticFiles(directory=os.path.join(PROJECT_ROOT, "docs")), name="docs")
app.mount("/logs", StaticFiles(directory=os.path.join(PROJECT_ROOT, "logs")), name="logs")

@app.middleware("http")
async def add_pna_headers(request: Request, call_next):
    if request.method == "OPTIONS":
        if "access-control-request-private-network" in request.headers:
            from fastapi import Response
            response = Response()
            response.headers["Access-Control-Allow-Private-Network"] = "true"
            response.headers["Access-Control-Allow-Origin"] = "*"
            response.headers["Access-Control-Allow-Methods"] = "*"
            response.headers["Access-Control-Allow-Headers"] = "*"
            return response
    response = await call_next(request)
    response.headers["Access-Control-Allow-Private-Network"] = "true"
    return response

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
async def detect_image(
    query: str = Form("person"), 
    image: UploadFile = File(...),
    detection_style: str = Form("standard"),
    inference_mode: str = Form("fast")
):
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

    if not engine or not engine.is_loaded:
        raise HTTPException(409, "Start a detector from Local models first")

    h, w = frame.shape[:2]
    prompt = (query or "person").strip() or "person"
    detections = await asyncio.to_thread(
        engine.process_frame,
        frame,
        prompt,
        generation_mode=inference_mode,
        max_new_tokens=512 if inference_mode == "fast" else 2048,
        temperature=0.1,
    )

    boxes = []
    annotated_frame = frame.copy()
    for det in detections or []:
        try:
            x_min, y_min, x_max, y_max, label, conf = det
            
            # Color based on label type
            color = get_label_color(label)

            # Draw bbox with custom styles
            style = detection_style
            if style == "blinking":
                if int(time.time() * 6) % 2 == 0:
                    pass # blink off
                else:
                    cv2.rectangle(annotated_frame, (int(x_min), int(y_min)), (int(x_max), int(y_max)), color, 3)
            elif style == "highlight":
                overlay = annotated_frame.copy()
                cv2.rectangle(overlay, (int(x_min), int(y_min)), (int(x_max), int(y_max)), color, -1)
                cv2.addWeighted(overlay, 0.4, annotated_frame, 0.6, 0, annotated_frame)
                cv2.rectangle(annotated_frame, (int(x_min), int(y_min)), (int(x_max), int(y_max)), color, 2)
            elif style == "cube":
                offset = int((x_max - x_min) * 0.15)
                cv2.rectangle(annotated_frame, (int(x_min) + offset, int(y_min) - offset), (int(x_max) + offset, int(y_max) - offset), color, 1)
                cv2.rectangle(annotated_frame, (int(x_min), int(y_min)), (int(x_max), int(y_max)), color, 2)
                cv2.line(annotated_frame, (int(x_min), int(y_min)), (int(x_min) + offset, int(y_min) - offset), color, 1)
                cv2.line(annotated_frame, (int(x_max), int(y_min)), (int(x_max) + offset, int(y_min) - offset), color, 1)
                cv2.line(annotated_frame, (int(x_min), int(y_max)), (int(x_min) + offset, int(y_max) - offset), color, 1)
                cv2.line(annotated_frame, (int(x_max), int(y_max)), (int(x_max) + offset, int(y_max) - offset), color, 1)
            elif style == "skeleton":
                cx, cy = int((x_min + x_max)/2), int((y_min + y_max)/2)
                cv2.line(annotated_frame, (cx, int(y_min)), (cx, int(y_max)), color, 2)
                cv2.line(annotated_frame, (int(x_min), cy), (int(x_max), cy), color, 2)
                cv2.circle(annotated_frame, (cx, cy), 5, color, -1)
            else: # standard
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
        "snapshot": await asyncio.to_thread(save_detection_image, annotated_frame) if boxes else None,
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
async def get_config(role: str = Depends(require_operator)):
    return {
        "config": config,
        "cameras": camera_manager.list_cameras(),
        "active_camera": camera_manager._active_camera_id
    }


@app.post("/api/config")
async def update_config(update: ConfigUpdate, role: str = Depends(require_admin)):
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
async def list_cameras(role: str = Depends(require_operator)):
    return {"cameras": camera_manager.list_cameras()}

@app.get("/api/detection-images")
def detection_images(role: str = Depends(require_operator)):
    files = sorted((Path(LOGS_DIR) / "detections").glob("*.jpg"), reverse=True)
    return [{"name": path.stem, "url": "logs/detections/" + path.name,
             "timestamp": path.stat().st_mtime} for path in files[:200]]


@app.get("/api/cameras/{camera_id}/preview")
def camera_preview(camera_id: str, role: str = Depends(require_operator)):
    camera = camera_manager.get_camera(camera_id)
    frame = camera.get_latest_frame() if camera and camera.is_running else None
    if frame is None:
        raise HTTPException(404, "Waiting for camera")
    if frame.shape[1] > 640:
        frame = cv2.resize(frame, (640, max(1, round(frame.shape[0] * 640 / frame.shape[1]))))
    ok, encoded = cv2.imencode(".jpg", frame)
    if not ok:
        raise HTTPException(503, "Camera preview unavailable")
    return Response(encoded.tobytes(), media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@app.get("/api/cameras/scan")
async def scan_cameras(role: str = Depends(require_admin)):
    return await asyncio.to_thread(probe_cameras)


def probe_cameras():
    available = []
    # Test indices 0 to 4
    for i in range(5):
        # Skip if already in use by our manager to prevent conflict
        if any(c.get("source") == i for c in camera_manager.list_cameras()):
            available.append({"id": i, "status": "in_use"})
            continue
            
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW if os.name == "nt" else cv2.CAP_ANY)
        if not cap.isOpened() and os.name == "nt":
            cap.release()
            cap = cv2.VideoCapture(i)
        if cap.isOpened():
            ret, frame = cap.read()
            if ret:
                available.append({"id": i, "status": "available"})
            cap.release()
    return {"available_cameras": available}


@app.post("/api/cameras")
async def add_camera(camera_data: CameraAdd, role: str = Depends(require_admin)):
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
async def remove_camera(camera_id: str, role: str = Depends(require_admin)):
    success = camera_manager.remove_camera(camera_id)
    if not success:
        raise HTTPException(status_code=404, detail="Camera not found")
    return {"status": "success"}

@app.post("/api/cameras/{camera_id}/start")
async def start_camera(camera_id: str, role: str = Depends(require_admin)):
    camera = camera_manager.get_camera(camera_id)
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    success = camera.start()
    if not success:
        raise HTTPException(status_code=500, detail="Failed to start camera")
    return {"status": "success", "camera": camera_id}

@app.post("/api/cameras/{camera_id}/stop")
async def stop_camera(camera_id: str, role: str = Depends(require_admin)):
    camera = camera_manager.get_camera(camera_id)
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    camera.stop()
    return {"status": "success", "camera": camera_id}


@app.put("/api/cameras/{camera_id}")
async def update_camera(camera_id: str, camera_data: CameraAdd, role: str = Depends(require_admin)):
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
async def activate_camera(camera_id: str, role: str = Depends(require_admin)):
    success = camera_manager.set_active_camera(camera_id)
    if not success:
        raise HTTPException(status_code=404, detail="Camera not found")
    return {"status": "success", "active_camera": camera_id}


@app.get("/api/alerts")
async def get_alerts(limit: int = 100, severity: Optional[str] = None, query: Optional[str] = None, start_time: Optional[float] = None, end_time: Optional[float] = None, role: str = Depends(require_operator)):
    alerts = alert_history
    
    if severity:
        alerts = [a for a in alerts if a.get("severity") == severity.upper()]
        
    if query:
        q = query.lower()
        alerts = [a for a in alerts if q in a.get("message", "").lower() or q in a.get("type", "").lower() or q in str(a.get("object_id", "")).lower()]
        
    if start_time is not None:
        alerts = [a for a in alerts if a.get("timestamp", 0) >= start_time]
        
    if end_time is not None:
        alerts = [a for a in alerts if a.get("timestamp", 0) <= end_time]
        
    return {"alerts": alerts[:limit], "total": len(alerts)}


@app.get("/api/stats")
async def get_stats(role: str = Depends(require_operator)):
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
async def get_tracks(role: str = Depends(require_operator)):
    return {"tracks": tracker.get_all_tracks()}


model_lock = asyncio.Lock()
active_model = None

@app.post("/api/v1/detections/deduplicate")
async def deduplicate(payload: dict, role: str = Depends(require_operator)):
    groups = collections.defaultdict(list)
    for box in payload.get("detections", []):
        groups[box.get("label")].append(box)
    kept = []
    for boxes in groups.values():
        rects = [[b["x1"], b["y1"], b["x2"] - b["x1"], b["y2"] - b["y1"]] for b in boxes]
        indices = cv2.dnn.NMSBoxes(rects, [float(b.get("confidence", 1)) for b in boxes], 0, 0.45)
        kept.extend(boxes[i] for i in np.asarray(indices).flatten())
    return {"deduplicated": kept}

@app.get("/api/models")
async def model_catalog():
    return [{"id": key, "name": name, "installed": local_models.installed(key),
             "active": active_model == key and bool(engine and engine.is_loaded)}
            for key, name in local_models.catalog().items()]

@app.post("/api/models/{key}/{action}")
async def manage_model(key: str, action: str, role: str = Depends(require_operator)):
    global engine, active_model
    if key not in local_models.catalog() or action not in {"download", "start", "stop"}:
        raise HTTPException(404, "Unknown model or action")
    async with model_lock:
        try:
            if action == "download":
                await asyncio.to_thread(local_models.download, key)
                return {"message": f"{key} downloaded"}
            if action == "stop":
                if active_model == key:
                    active_model = engine = None
                return {"message": f"{key} stopped"}
            if not local_models.installed(key):
                raise HTTPException(409, f"Download {key} from Local models first")
            if active_model != key or not engine or not engine.is_loaded:
                if key == local_models.LOCATE:
                    loaded = await asyncio.to_thread(LocateAnythingEngine, str(local_models.ROOT / key))
                else:
                    loaded = await asyncio.to_thread(local_models.YoloEngine, key)
                if not loaded.is_loaded:
                    raise RuntimeError(getattr(loaded, "load_error", "Model failed to initialize"))
                engine, active_model = loaded, key
            config["inference_enabled"] = True
            return {"status": "success", "message": f"{key} running locally"}
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(503, str(exc)) from exc

@app.post("/api/v1/engine/start")
async def start_engine(role: str = Depends(require_operator)):
    return await manage_model(local_models.LOCATE, "start", role)

@app.post("/api/v1/engine/stop")
async def stop_engine(role: str = Depends(require_operator)):
    return await manage_model(local_models.LOCATE, "stop", role)

@app.post("/api/reset")
async def reset_system(role: str = Depends(require_admin)):
    global stats, alert_history, alert_last_seen
    tracker.reset()
    alert_history.clear()
    alert_last_seen.clear()
    stats = {
        "frames_processed": 0,
        "total_detections": 0,
        "total_alerts": 0,
        "avg_inference_time": 0.0,
        "inference_count": 0,
        "start_time": time.time()
    }
    return {"status": "success"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)