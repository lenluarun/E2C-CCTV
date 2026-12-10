# E2C CCTV

[Download E2C CCTV for Windows x64](https://ogd.lenlu.me/app/e2c-cctv)

E2C CCTV is a Windows workspace from Lenlu Groups for reviewing cameras, recordings, and evidence. Open a USB camera, a network stream, or a video file. Save a frame to Evidence Desk, verify a file against its saved SHA-256 fingerprint, and export the review as CSV or JSON.

| Explore | What you’ll find |
| --- | --- |
| [Windows desktop app](desktop/) | Camera playback, snapshots, the evidence catalog, model settings, and software updates. |
| [Multicamera prototype](prototypes/windows/WINDOWS.md) | Local camera discovery, a camera grid, YOLO model selection, and annotated detection image logs. |
| [Project presentation](public/hackathon.html) | The original SIH 2026 project, its analytics pipeline, evaluation figures, and team portraits. |

**Project team** · Arunesh (team lead), Dinesh and Haris (research and development), Adithya (documentation), and Lithika and Nandhini (presentation).

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![React 19](https://img.shields.io/badge/React-19-61DAFB.svg)](https://react.dev/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## E2C CCTV for Windows

The Windows x64 app opens the React CCTV dashboard in a WebView2 window. It shares the browser dashboard’s camera registry, camera editor, branding header, zoom controls and Sentinel stylesheet. Evidence Desk and Model settings are dashboard pages. Windows requires the Microsoft Edge WebView2 Evergreen Runtime. Open a local recording, a numbered USB camera, or a direct RTSP/HTTP(S) stream. Save a full-resolution PNG from the current frame to add it to Evidence Desk. Add files to save baseline SHA-256 fingerprints, verify selected entries or audit the full catalog later, and export the results as CSV or JSON. The catalog stays under `%LOCALAPPDATA%\Lenlu Groups\E2C Evidence Desk`. An initial fingerprint records the bytes present at import. It does not authenticate the source of a recording.

The desktop app decodes video with OpenCV, reads evidence files in a background worker, and links to originals without copying recordings. The existing border analytics prototype and its launchers remain in the repository as a separate application.

- **Windows installer** — [Download E2C CCTV](https://ogd.lenlu.me/app/e2c-cctv).
- **Source launch:** With Python 3.11+ and Tk installed, install `desktop/requirements.txt` with pip. In `frontend`, run `npm ci` and `npx vite build --config vite.windows.js`. From the repository root run `python desktop/windows_app.py` on Windows.
- **Installer source:** [installer/E2C.iss](installer/E2C.iss). The workflow bundles the app, compiles the installer with Inno Setup 6, and exercises install, startup, and uninstall.
- **Website:** [Product landing page](public/index.html) and [original hackathon presentation](public/hackathon.html).
- **Publisher** — Lenlu Groups. The product landing page includes the publisher logo, original team portraits, and project gallery.

### Audit local evidence

Install [E2C CCTV 1.5.0 for Windows x64](https://github.com/lenluarun/E2C-CCTV/releases/tag/windows-v1.5.0). In **Evidence Desk**, select **Add files…** to record the original SHA-256 and byte count. **Audit all files** reopens each catalogued path. **Verify selected** checks only the selected entries. A file that cannot be read gets its own result and the audit continues. Open **Fingerprint** on a row to see the path or copy the digest.

**Export CSV…** and **Export JSON…** write the full catalog with its last recorded check times in UTC. The reports include the original size and SHA-256, the existing catalog status, and an `integrity` field. Its values are `BASELINE` (first import), `VERIFIED`, `MODIFIED`, `MISSING`, and `UNREADABLE`. Exporting takes a snapshot of the catalog. Run an audit first for current results. Choose a new filename for each Windows report to preserve older exports.

For browser review, run `npm ci` and `npm run dev` in `frontend`, then open the local URL and choose **Recordings and Evidence Desk**. The browser stores baselines by filename in local storage. Use **Verify evidence files** to select one or more originals. Reports include `batch_result` for the most recent selection in the open desk. `NOT_SELECTED` means a file was omitted from that batch. `NO_BATCH` means no current batch is available. The browser can only read files the reviewer supplies. Both desks hash evidence locally.

### Desktop models and updates

The Camera dashboard displays preview FPS, received frames, source dimensions and queue depth. Under **Models & updates**, choose a provider and model, save the configuration and select **Explain metrics**. Ollama runs locally. Its install button uses Windows Package Manager, and its download button pulls the selected model. OpenAI uses the signed-in Windows user's `OPENAI_API_KEY` environment variable after app restart. Only numeric playback and catalog metrics are sent. Model presets are editable. A local YOLO ONNX export can be tested with a synthetic RGB input to measure OpenCV CPU compatibility and latency.

The bundled runtime includes the camera and evidence dependencies. Optional models are installed separately. Update checks run at startup and daily while enabled, or on demand with **Check now**. The updater reads this repository’s public releases. If authentication is required, set `E2C_GITHUB_TOKEN` to a token with read-only Contents access and restart the app. A newer compatible stable release triggers a reminder. Accepting downloads the Windows installer, checks its size and SHA-256 against the GitHub release asset metadata, then starts the installer. Dismissing leaves the current version running.

Maintainers publish the tested installer by pushing a `windows-vX.Y.Z` tag matching the application and Inno Setup versions. PR build artifacts are available separately from the release channel.

## Problem Statement (SIH 2026 — PS ID 26187)

Border security forces use CCTV cameras at Border Out Posts (BOPs), check posts, border roads, and strategic locations. Conventional CCTV requires operators to watch feeds continuously. Dedicated Facial Recognition Systems, ANPR systems, smart cameras, and proprietary intrusion systems are expensive and difficult to scale, particularly in remote locations.

**IBVAP** is an AI-driven software platform that upgrades existing IP CCTV/video infrastructure into an intelligent surveillance network — **without requiring proprietary smart-camera hardware**.

---

## Architecture

```mermaid
flowchart TB
    subgraph EDGE["Edge Node (BOP/Checkpoint)"]
        CAM["IP CCTV / Thermal / IR / USB"]
        CM["Camera Manager<br/>RTSP • ONVIF • File • MJPEG"]
        DET["Real-Time Detector<br/>YOLO / RT-DETR"]
        TRK["Multi-Object Tracker<br/>Kalman + IoU"]
        GEO["Geofence Engine<br/>Polygons • Lines • Corridors"]
        BEH["Behavior Engine<br/>Rules-Based Analytics"]
        NV["Night Vision<br/>CLAHE • Gamma • IR/Thermal"]
        EVD["Evidence Service<br/>Snapshots • Clips • SHA-256"]
        EB["Event Bus<br/>Async Alert Pipeline"]
    end

    subgraph OPTIONAL["Optional Modules"]
        FACE["Face Detection<br/>+ Optional Recognition"]
        ANPR["ANPR Pipeline<br/>Plate Detection + OCR"]
        VLM["LocateAnything-3B<br/>Semantic Search"]
        DS["DeepStream / TensorRT<br/>GPU Acceleration"]
    end

    subgraph CLOUD["Central C2 Dashboard"]
        API["FastAPI REST/WS API"]
        DB["SQLite / PostgreSQL"]
        UI["React Tactical Dashboard"]
        MQTT["MQTT-Ready Adapter"]
    end

    CAM --> CM --> DET --> TRK --> GEO --> BEH --> EVD --> EB
    NV -.-> DET
    FACE -.-> EB
    ANPR -.-> EB
    VLM -.-> API
    DS -.-> DET
    EB --> API --> UI
    EB --> DB
    API --> MQTT
```

### Processing Pipeline

```
Camera Feed → Frame Ingestion → [Night Enhancement] → Object Detection (YOLO/RT-DETR)
    → Multi-Object Tracking (Kalman+IoU) → Geofence Evaluation → Behavior Analysis
    → Event Generation → Evidence Capture (SHA-256) → Alert Broadcast (WebSocket/REST/MQTT)
    → C2 Dashboard Display
```

### Hybrid Model Design

| Layer | Model | Role | Execution |
|-------|-------|------|-----------|
| **Primary Detector** | YOLOv8/v11 or RT-DETR | Per-frame object detection (person, vehicle, etc.) | Every frame, real-time |
| **Tracker** | Kalman Filter + IoU Association | Persistent object tracking with trajectory | Every frame |
| **Semantic Search** | NVIDIA LocateAnything-3B | Natural-language visual grounding & event verification | On-demand, async |

The real-time detector handles continuous per-frame analytics. LocateAnything-3B is reserved for operator-driven semantic queries, event verification, and periodic scans — **never on every frame from every camera by default**.

---

## Feature Status

| Feature | Status | Notes |
|---------|--------|-------|
| Human detection and tracking | ✅ Implemented | YOLO + Kalman tracker with trajectory, dwell time |
| Vehicle detection and classification | ✅ Implemented | car, truck, bus, motorcycle, bicycle + IBVAP mapping |
| Face detection | ✅ Implemented | OpenCV DNN cascade, quality checks, policy-controlled |
| Facial recognition | ⚙️ Optional | Disabled by default, watchlist matching with audit logs |
| ANPR | ✅ Implemented | EasyOCR + Indian plate normalization + review workflow |
| Virtual fence intrusion | ✅ Implemented | Polygons, lines, directional, corridors, no-stop zones |
| Suspicious activity detection | ✅ Implemented | Loitering, wrong-way, stopped vehicle, crowd, abandoned object |
| Night-time movement detection | ✅ Implemented | CLAHE, gamma, IR/thermal profiles, adaptive thresholds |
| Real-time alerts | ✅ Implemented | WebSocket, snapshots, clips, JSON metadata, SHA-256 hashes |
| CCTV integration | ✅ Implemented | RTSP, ONVIF, USB, MP4/file, MJPEG |
| C2 integration | ✅ Implemented | REST, WebSocket, MQTT-ready adapter, JSON schema |
| LocateAnything semantic search | ✅ Implemented | Async job queue, rate-limited, operator-verified |
| DeepStream/TensorRT acceleration | ⚙️ Optional Integration | Adapter interface, requires NVIDIA GPU + SDK |
| Multi-camera re-identification | 📋 Planned | Not implemented — placeholder for future |
| ONNX Runtime inference | ✅ Demo/Fallback | Auto-detected when .onnx model available |
| Demo mode (no GPU) | ✅ Implemented | MockDetector with simulated moving objects |

---

## Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+ (for frontend)
- (Optional) NVIDIA GPU with CUDA 11.8+ for accelerated inference
- (Optional) YOLOv8 weights (auto-downloaded on first run)

### Demo Mode (No GPU Required)

```bash
# Clone and enter project
git clone <repo-url>
cd "CCTV SURVILENCE"

# Backend
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt

# Set demo mode
copy .env.example .env
# Edit .env: DEMO_MODE=true

# Start backend
python -m app.main
# or: uvicorn app.main:app --host 0.0.0.0 --port 8000

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

Or use the one-click launcher:
```bash
# Windows
start_project.bat

# Linux/Mac
chmod +x start_project.sh
./start_project.sh
```

### CUDA Mode (GPU Accelerated)

```bash
# Set in .env:
DEMO_MODE=false
DETECTION_BACKEND=yolo
# YOLOv8n.pt will auto-download on first run

# Optional: specify custom model
DETECTION_MODEL_PATH=./models/yolov8s.pt
```

### LocateAnything-3B (Optional Semantic Search)

```bash
# Set in .env:
ENABLE_VLM=true
VLM_MODEL_ID=nvidia/LocateAnything-3B
VLM_DEVICE=cuda

# Download model to models/LocateAnything-3B/
# Requires ~7GB VRAM
```

### TensorRT/DeepStream (Optional GPU Pipeline)

```bash
# Set in .env:
ENABLE_DEEPSTREAM=true
ENABLE_TENSORRT=true
# Requires NVIDIA DeepStream SDK and TensorRT installed
```

---

## API Documentation

### REST Endpoints (v1)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/health` | System health check |
| `GET` | `/api/v1/system/capabilities` | Enabled features list |
| `GET` | `/api/v1/cameras` | List all cameras |
| `POST` | `/api/v1/cameras` | Add camera |
| `GET` | `/api/v1/cameras/{id}` | Camera details |
| `PATCH` | `/api/v1/cameras/{id}` | Update camera |
| `DELETE` | `/api/v1/cameras/{id}` | Remove camera |
| `POST` | `/api/v1/cameras/{id}/start` | Start camera stream |
| `POST` | `/api/v1/cameras/{id}/stop` | Stop camera stream |
| `POST` | `/api/v1/cameras/{id}/snapshot` | Capture snapshot |
| `GET` | `/api/v1/geofences` | List geofences |
| `POST` | `/api/v1/geofences` | Create geofence |
| `PATCH` | `/api/v1/geofences/{id}` | Update geofence |
| `DELETE` | `/api/v1/geofences/{id}` | Delete geofence |
| `GET` | `/api/v1/events` | List events (with filters) |
| `GET` | `/api/v1/events/{id}` | Event detail |
| `PATCH` | `/api/v1/events/{id}` | Update event |
| `POST` | `/api/v1/events/{id}/acknowledge` | Acknowledge event |
| `POST` | `/api/v1/events/{id}/escalate` | Escalate event |
| `POST` | `/api/v1/events/{id}/close` | Close event |
| `POST` | `/api/v1/search/ground` | Submit semantic search job |
| `GET` | `/api/v1/search/jobs/{id}` | Search job status |
| `POST` | `/api/v1/search/jobs/{id}/cancel` | Cancel search job |
| `GET` | `/api/v1/metrics` | System metrics |
| `GET` | `/api/v1/config/model-profiles` | Model profiles |
| `PATCH` | `/api/v1/config/model-profile` | Update model profile |

### WebSocket

```
WS /api/v1/ws/operations
WS /ws/stream              (legacy, backward-compatible)
```

Message format:
```json
{
  "version": "1.0",
  "type": "frame_update | alert_created | alert_updated | camera_status | search_status | system_metric",
  "timestamp_utc": "2026-10-08T12:58:00Z",
  "camera_id": "mast_north_04",
  "payload": {}
}
```

### Legacy Endpoints (Backward Compatible)

All original `/api/*` routes are preserved for backward compatibility and redirect to the v1 equivalents.

---

## Environment Configuration

See [`.env.example`](backend/.env.example) for all available settings. Key variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `DEMO_MODE` | `true` | Enable demo mode with simulated detections |
| `DETECTION_BACKEND` | `auto` | `auto`, `yolo`, `rtdetr`, `mock` |
| `DETECTION_CONFIDENCE` | `0.45` | Minimum detection confidence |
| `ENABLE_FACE_DETECTION` | `false` | Enable face detection module |
| `ENABLE_FACE_RECOGNITION` | `false` | Enable watchlist matching (requires explicit setup) |
| `ENABLE_ANPR` | `false` | Enable license plate recognition |
| `ENABLE_VLM` | `false` | Enable LocateAnything-3B semantic search |
| `PLATE_MASKING_ENABLED` | `true` | Mask plate numbers by default |
| `EVENT_COOLDOWN_SECONDS` | `30` | Alert deduplication window |

---

## C2 Integration

IBVAP provides standards-friendly integration points:

- **REST API**: Versioned JSON endpoints for all operations
- **WebSocket**: Real-time event streaming for dashboards
- **MQTT-Ready**: Event adapter interface for message broker integration
- **JSON Schema**: Versioned, documented event payloads
- **Exportable Reports**: Incident reports in JSON/CSV format

> **Note**: IBVAP does not claim direct integration with any specific government command-and-control platform. Integration requires approved APIs from the respective platforms.

---

## Security & Privacy

See [docs/privacy_and_governance.md](docs/privacy_and_governance.md) for the complete policy.

Key points:
- Face recognition is **disabled by default** and requires explicit configuration
- All biometric data handling follows privacy-first principles
- Plate numbers are **masked by default** on dashboard views
- Evidence files use **tamper-evident SHA-256 hashing** (not legal chain-of-custody certification)
- All watchlist matches are labeled: *"Potential match — operator verification required"*
- No autonomous enforcement decisions — **mandatory human review**
- Role-based access controls (operator, supervisor, administrator)
- Audit logging for all sensitive operations

---

## Benchmarks

Performance depends on camera resolution, stream count, GPU/CPU hardware, enabled analytics modules, detector engine, and network conditions. Benchmark results must be measured on the target deployment hardware.

See [docs/benchmarks.md](docs/benchmarks.md) for the benchmark template and methodology.

---

## SIH Compliance Matrix

| Problem-Statement Requirement | IBVAP Implementation |
|-------------------------------|---------------------|
| Human detection and tracking | Person detector + persistent tracker + trajectory/event logs |
| Vehicle detection and classification | Configurable vehicle detector/class taxonomy with optional fine-tuning |
| Face detection | Dedicated face detector, ROI quality checks, policy-controlled storage |
| Facial recognition | Optional, disabled-by-default watchlist matching with audit logs and mandatory human review |
| ANPR | Vehicle/plate detection + OCR/LPRNet-compatible recognition + confidence/review workflow |
| Virtual fence intrusion detection | Polygons and directional line fences with cooldown logic |
| Suspicious activity detection | Loitering, wrong-way movement, stopped vehicle, crowd threshold, abandoned-object candidate, repeat approach rule |
| Night-time movement detection | Low-light/IR/thermal profiles, enhancement, adaptive thresholds, motion-plus-detection validation |
| Real-time alerts and event logs | WebSocket alerts, persistent events, snapshots, clips, JSON metadata, evidence hashes |
| Existing CCTV integration | RTSP/ONVIF/file/USB/MJPEG-compatible ingestion |
| Command-and-control integration | REST/WebSocket/MQTT-ready event adapters and standard JSON schema |
| Cost-effective/scalable deployment | Software-first modular design, legacy CCTV reuse, optional GPU acceleration, edge-first operation |

---

## Known Limitations

1. **No real-world speed measurement** unless camera calibration and perspective transformation are implemented
2. **No cross-camera re-identification** — track IDs are per-camera
3. **No weapon/fight/fall detection** unless a specifically trained and tested model is deployed
4. **Weather robustness** not tested in fog, rain, dust, thermal crossover, or extreme conditions
5. **Face recognition accuracy** depends on lighting, angle, resolution — all matches require operator verification
6. **ANPR accuracy** varies with plate condition, angle, distance — low-confidence reads flagged for review
7. **LocateAnything-3B** requires significant GPU VRAM (~7GB) and runs asynchronously, not per-frame
8. **No legal chain-of-custody certification** — evidence hashing is tamper-evident but not legally certified

---

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI application
│   │   ├── config.py                  # Centralized configuration
│   │   ├── api/
│   │   │   ├── routes_cameras.py      # Camera management endpoints
│   │   │   ├── routes_events.py       # Event/alert endpoints
│   │   │   ├── routes_geofences.py    # Geofence CRUD endpoints
│   │   │   ├── routes_search.py       # LocateAnything search endpoints
│   │   │   ├── routes_health.py       # Health and metrics endpoints
│   │   │   └── websocket.py           # WebSocket handler
│   │   ├── analytics/
│   │   │   ├── detector.py            # Abstracted detector (YOLO/RT-DETR/Mock)
│   │   │   ├── tracker.py             # Multi-object tracker (Kalman+IoU)
│   │   │   ├── geofence_engine.py     # Geofence evaluation engine
│   │   │   ├── behavior_engine.py     # Suspicious activity rules
│   │   │   ├── night_vision.py        # Low-light enhancement
│   │   │   ├── face_service.py        # Face detection/recognition
│   │   │   ├── anpr_service.py        # License plate recognition
│   │   │   ├── vlm_service.py         # LocateAnything-3B wrapper
│   │   │   └── evidence_service.py    # Evidence collection + hashing
│   │   ├── core/
│   │   │   ├── camera_manager.py      # Camera stream management
│   │   │   ├── frame_buffer.py        # Circular frame buffer
│   │   │   ├── event_bus.py           # Async event bus
│   │   │   ├── storage.py             # Storage abstraction
│   │   │   └── metrics.py             # System metrics
│   │   ├── schemas/
│   │   │   ├── camera.py              # Camera Pydantic models
│   │   │   ├── event.py               # Event Pydantic models
│   │   │   ├── geofence.py            # Geofence Pydantic models
│   │   │   └── search.py              # Search Pydantic models
│   │   └── tests/
│   ├── logs/                          # Evidence storage
│   ├── .env.example
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                          # React tactical dashboard
├── configs/                           # Example YAML configurations
├── docs/                              # Architecture, deployment, privacy docs
├── models/                            # Model weights (git-ignored)
├── docker-compose.yml
├── start_project.bat                  # Windows launcher
├── start_project.sh                   # Linux/Mac launcher
└── README.md
```

---

## Running Tests

```bash
cd backend
python -m pytest app/tests/ -v
```

Test coverage includes:
- Geofence logic (point-in-polygon, line crossing, direction, dwell)
- Behavior rules (loitering, wrong-way, crowd, abandoned object)
- Event schema validation
- ANPR normalization and plate masking
- Evidence SHA-256 hashing
- API health endpoint
- Feature flag fallback behavior

---

## Team

Built for Smart India Hackathon 2026 (Problem Statement ID: 26187)

---

## License

MIT License — see [LICENSE](LICENSE) for details.

> **Disclaimer**: This is a research/prototype platform for demonstration purposes. It does not claim legal certification, government integration, or production-grade security without proper deployment hardening, testing, and compliance review.
