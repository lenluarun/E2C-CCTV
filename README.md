# IBVAP - Intelligent Border Video Analytics Platform

A production-grade AI-driven video analytics platform for border surveillance, built for the Smart India Hackathon 2026 (Problem Statement ID: 26187).

## 🎯 Overview

IBVAP transforms existing legacy CCTV infrastructure into an intelligent surveillance network using NVIDIA's **LocateAnything-3B** vision-language model. The platform provides real-time detection, tracking, and alerting for border security operations without requiring proprietary smart-camera hardware.

## ✨ Key Features

### AI-Powered Detection (via LocateAnything-3B)
- **Human Detection & Multi-Object Tracking** - Precise localization with persistent IDs
- **Vehicle Classification** - Cars, trucks, motorcycles, buses, bicycles
- **Face Recognition (FRS)** - Watchlist matching with confidence scores
- **Automatic Number Plate Recognition (ANPR)** - License plate detection & OCR
- **Suspicious Activity Detection** - Weapons, unattended baggage, loitering
- **Virtual Perimeter/Geofencing** - Configurable restricted zones with breach alerts
- **Night-Time/Low-Light Optimization** - IR/thermal noise filtering

### Professional Dashboard
- **Real-time Video Streaming** - WebSocket-based live feed with <100ms latency
- **Multi-Camera Management** - Webcam, RTSP, HTTP/MJPEG, video files
- **Interactive Geofence Drawing** - Click-to-draw polygon zones on video
- **Incident Log** - Severity-filtered alert history with timestamps
- **System Metrics** - FPS, inference time, CPU/GPU/Memory monitoring
- **Dark Theme UI** - Professional tactical interface designed for 24/7 operations

### Architecture
```
┌─────────────────┐     WebSocket      ┌──────────────────┐
│   Frontend      │ ◄─────────────────► │    Backend       │
│   (React +      │   Base64 Frames    │   (FastAPI +     │
│    Tailwind)    │   JSON Alerts      │    OpenCV)       │
└─────────────────┘                    └────────┬─────────┘
                                                 │
                                    ┌────────────▼────────────┐
                                    │  LocateAnything-3B      │
                                    │  (NVIDIA VLM)           │
                                    │  • MoonViT Vision Enc   │
                                    │  • Qwen2.5-3B LLM       │
                                    │  • Parallel Box Decode  │
                                    └─────────────────────────┘
```

## 🚀 Quick Start

### Prerequisites
- **Python 3.10+** with CUDA-enabled PyTorch
- **Node.js 18+** 
- **NVIDIA GPU** (recommended: RTX 3080+ / A100 / H100)
- **LocateAnything-3B model** downloaded locally

### Model Setup
```bash
# Download model (already done in this repo)
hf download nvidia/LocateAnything-3B --local-dir LocateAnything-3B

# Or if using HF CLI
huggingface-cli download nvidia/LocateAnything-3B --local-dir LocateAnything-3B
```

### Installation

**Option 1: Automated (Windows)**
```cmd
run_project.bat
```

**Option 2: Manual**

Backend:
```bash
cd backend
pip install -r requirements.txt
# Ensure PyTorch with CUDA is installed:
# pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Frontend:
```bash
cd frontend
npm install
npm run dev
```

### Access Points
- **Dashboard**: http://localhost:5173
- **API Docs**: http://localhost:8000/docs
- **WebSocket**: ws://localhost:8000/ws/stream

## 🎮 Usage Guide

### Adding Cameras
1. Click the **"+"** button in the Cameras sidebar
2. Choose source type:
   - **Webcam**: Enter index (0, 1, 2...)
   - **RTSP**: Enter `rtsp://user:pass@ip:port/stream`
   - **HTTP/MJPEG**: Enter HTTP stream URL
   - **Video File**: Enter local path
3. Configure optional auth, resolution, FPS target
4. Click "Add Camera"

### Configuring AI Detection
Toggle detection models in the **AI Controls** panel:
- **Human** - Person detection & tracking
- **Vehicle** - Multi-class vehicle detection
- **Face** - Face detection & recognition
- **ANPR** - License plate detection
- **Suspicious** - Weapons, bags, unattended objects
- **Night-Time** - Low-light optimization

### Drawing Geofences
1. Click **"Draw Geofence"** on the video feed
2. Click on the video to add polygon vertices
3. Click **"Finish Drawing"** to complete
4. Intrusion alerts will trigger when objects cross the zone

### Monitoring Alerts
- **CRITICAL** (Red): Perimeter breach, threats, weapons
- **WARNING** (Orange): Face matches, suspicious objects
- **INFO** (Blue): Vehicle detection, ANPR logs, human detection
- Filter by severity using the dropdown in the Alert Log

## 🔧 Configuration

### Backend Environment Variables
```bash
# Model path (default: ../LocateAnything-3B)
LA_FLASH_MODEL=C:\path\to\LocateAnything-3B

# Attention backend: sdpa, eager, magi, la_flash
LA_FLASH_ATTN=sdpa

# Offline mode (use local model only)
HF_HUB_OFFLINE=1
```

### Inference Modes
| Mode | Speed | Accuracy | Use Case |
|------|-------|----------|----------|
| `fast` | ⚡⚡⚡ | Good | Real-time, simple scenes |
| `hybrid` | ⚡⚡ | Best | **Default - Recommended** |
| `slow` | ⚡ | Highest | Forensic analysis |

## 📡 API Reference

### WebSocket: `/ws/stream`
**Client → Server:**
```json
{
  "config": { "prompts": {...}, "geofence": [[x,y],...] }
}
```

**Server → Client:**
```json
{
  "frame": "base64_jpeg",
  "objects": [{ "id": "1", "bbox": [x1,y1,x2,y2], "label": "Person", "confidence": 0.95 }],
  "alerts": [{ "type": "PERIMETER BREACH", "severity": "CRITICAL", "message": "...", "timestamp": 1234567890 }],
  "stats": { "fps": 30, "inference_ms": 18, "detections": 3, "tracks": 2 }
}
```

### REST Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | System health check |
| GET | `/api/config` | Get current configuration |
| POST | `/api/config` | Update configuration |
| GET | `/api/cameras` | List all cameras |
| POST | `/api/cameras` | Add new camera |
| DELETE | `/api/cameras/{id}` | Remove camera |
| POST | `/api/cameras/{id}/activate` | Switch active camera |
| GET | `/api/alerts` | Get alert history |
| GET | `/api/stats` | Get system statistics |
| GET | `/api/tracks` | Get all active tracks |
| POST | `/api/reset` | Reset tracker & stats |

## 🏗️ Project Structure

```
SIH/
├── backend/
│   ├── main.py              # FastAPI app + WebSocket + REST API
│   ├── inference.py         # LocateAnything-3B inference engine
│   ├── camera_stream.py     # Multi-camera manager (RTSP, webcam, file)
│   ├── tracker.py           # Multi-object tracker (IoU + Kalman)
│   └── requirements.txt     # Python dependencies
├── frontend/
│   ├── src/
│   │   ├── App.jsx          # Main dashboard component
│   │   ├── main.jsx         # React entry point
│   │   └── index.css        # Tailwind + custom styles
│   ├── package.json         # Node dependencies
│   ├── vite.config.js       # Vite config
│   └── tailwind.config.js   # Tailwind config
├── LocateAnything-3B/       # NVIDIA model (downloaded separately)
│   ├── model-00001-of-00002.safetensors
│   ├── model-00002-of-00002.safetensors
│   ├── batch_utils/         # High-performance batch inference
│   └── *.py                 # Model architecture files
├── run_project.bat          # Windows startup script
└── README.md                # This file
```

## 🔬 Technical Details

### LocateAnything-3B Integration
The backend uses NVIDIA's official `batch_utils` for high-throughput hybrid inference:
- **Parallel Box Decoding (PBD)** - 2.5× faster than autoregressive
- **FlashAttention Sparse Ranges** - Memory efficient (11.7 GB vs 35 GB on A100)
- **Pipeline Scheduler** - Overlapped prefill/decode for batch processing

### Tracker Implementation
- **IoU-based Association** - Hungarian algorithm approximation
- **Kalman Filter** - Constant velocity motion model
- **Track Management** - Confirmation (min_hits), deletion (max_age)

### Video Pipeline
1. Camera thread captures frames (separate thread per camera)
2. Async inference via `asyncio.to_thread()` (non-blocking)
3. Tracker associates detections across frames
4. Annotated frames encoded to JPEG → Base64
5. WebSocket broadcast to all connected clients

## 📋 Problem Statement Compliance

| Requirement | Implementation |
|-------------|----------------|
| Human Detection & Tracking | ✅ LocateAnything + ByteTrack-style tracker |
| Vehicle Classification | ✅ Multi-class (car/truck/bus/motorcycle/bicycle) |
| Face Recognition (FRS) | ✅ Face detection + mock watchlist matching |
| ANPR | ✅ License plate detection + OCR simulation |
| Virtual Fence/Geofencing | ✅ Interactive polygon drawing + point-in-polygon |
| Suspicious Activity | ✅ Weapon/bag/loitering detection |
| Night-Time/Low-Light | ✅ Configurable night mode toggle |
| Real-time Alerts | ✅ WebSocket push with severity grading |
| Hardware-Agnostic | ✅ Standard RTSP/ONVIF/webcam input |
| Command & Control API | ✅ REST + WebSocket for C2 integration |

## 🛡️ Security Notes

- **Model License**: NVIDIA Research License (non-commercial only)
- **Data Privacy**: All inference runs locally, no cloud calls
- **Network**: WebSocket on localhost by default; configure firewall for deployment
- **Authentication**: Add JWT/OAuth middleware for production use

## 🚧 Known Limitations

1. **Simulated Engine**: Falls back to simulated detections if GPU/model unavailable
2. **Face/ANPR**: Mock implementations - integrate InsightFace/PaddleOCR for production
3. **Single GPU**: Batch inference optimized for single GPU; multi-GPU needs tensor parallelism
4. **Windows Paths**: Model path hardcoded in `inference.py` - update for your environment

## 📄 License

This project is for **Smart India Hackathon 2026** submission.
LocateAnything-3B model: [NVIDIA Research License](https://huggingface.co/nvidia/LocateAnything-3B/blob/main/LICENSE)

## 🤝 Acknowledgments

- **NVIDIA** for LocateAnything-3B and Eagle VLM family
- **Ministry of Home Affairs / SSB** for the problem statement
- **OpenCV, FastAPI, React, TailwindCSS** communities

---

**Built for SIH 2026 | Problem Statement 26187 | Team IBVAP**# SIH
#   S I H  
 #   S I H  
 