# IBVAP System Architecture

## System Overview
The Intelligent Border Video Analytics Platform (IBVAP) is designed using an edge-to-cloud architecture to ensure resilient operation even in low-bandwidth or disconnected environments. Processing is distributed between local edge nodes (processing camera feeds directly) and a centralized command cloud (aggregating events and analytics).

## Processing Pipeline
```mermaid
flowchart TD
    A[Camera Feeds (RTSP/USB)] --> B[Frame Acquisition & Pre-processing]
    B --> C[Object Detection (YOLOv8)]
    C --> D[Object Tracking (ByteTrack)]
    D --> E[Geofence Engine]
    D --> F[Behavior Analysis Engine]
    E --> G[Event Aggregator]
    F --> G
    G --> H[Evidence Hashing & Storage]
    G --> I[Real-time WebSocket Push]
    I --> J[React Dashboard]
    H --> K[Command Center (Cloud Sync)]
```

## Module Dependency
- **Core Analytics:** Depends on OpenCV, PyTorch/TensorRT, Ultralytics YOLO.
- **Backend API:** FastAPI, Pydantic, SQLAlchemy, WebSockets.
- **Frontend UI:** React, Tailwind CSS, Leaflet/Mapbox for mapping.
- **Deployment:** Docker, Docker Compose.

## Data Flow
1. **Camera Input:** Raw video frames are fetched via RTSP.
2. **Detector & Tracker:** YOLO identifies objects (persons, vehicles), and the tracker assigns unique IDs across frames.
3. **Geofence & Rules:** Tracks are intersected with configured geofences and evaluated against behavioral rules (loitering, wrong way).
4. **Event Generation:** If a rule triggers, an event is created. Evidence (image frame) is hashed for tampering protection.
5. **Dashboard:** Events are pushed via WebSockets to the operator's React frontend.

## Technology Stack
- **Backend:** Python 3.11, FastAPI, PyTorch, OpenCV
- **Frontend:** Node.js, React, TypeScript, Tailwind
- **Database:** PostgreSQL (Cloud) / SQLite (Edge)
- **Messaging:** Redis (Optional for pub/sub)

## Deployment Modes
- **Demo Mode:** Runs on CPU, uses local video files, lightweight SQLite.
- **Development:** Uses local CUDA GPUs, hot-reloading enabled.
- **Edge Mode:** Deployed on NVIDIA Jetson devices, uses TensorRT optimized models.
- **Cloud Mode:** Centralized aggregation server, high availability PostgreSQL, receives minimal metadata from Edge nodes.
