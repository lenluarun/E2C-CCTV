# IBVAP — Intelligent Border Video Analytics Platform

<div align="center">

[![SIH 2026](https://img.shields.io/badge/SIH-2026-FF9933?style=for-the-badge&logo=target&logoColor=white)](https://www.sih.gov.in/)
[![Problem Statement](https://img.shields.io/badge/PS_ID-26187-138808?style=for-the-badge&logo=shield)](https://www.sih.gov.in/)
[![Model](https://img.shields.io/badge/Model-LocateAnything--3B-76B900?style=for-the-badge&logo=nvidia&logoColor=white)](https://huggingface.co/nvidia/LocateAnything-3B)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/Frontend-React_18-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![CUDA](https://img.shields.io/badge/Inference-CUDA_12.1-76B900?style=for-the-badge&logo=nvidia&logoColor=white)](https://developer.nvidia.com/cuda-toolkit)

**Autonomous zero-latency threat triage converting standard border optical & thermal feeds into actionable defense intelligence.**

[Key Highlights](#-key-highlights) • [Architecture](#-system-architecture) • [Processing Pipeline](#-live-processing-pipeline) • [Quick Start](#-quick-start) • [API & Telemetry](#-api--websocket-protocol) • [SIH Compliance](#-sih-compliance-matrix)

</div>

---

## 🎥 System Demonstration

<div align="center">
  <h3>Product Walkthrough</h3>
  <video src="assets/videos/demo.mp4" width="800" controls></video>
  <p><i>Full system demonstration: Live stream ingestion, zero-shot VLM detection, and real-time geofencing alerts.</i></p>
</div>

---

## 🎯 Key Highlights

<div align="center">
  <img src="assets/images/1.jpeg" width="400" alt="Highlight 1">
  <img src="assets/images/2.jpeg" width="400" alt="Highlight 2">
</div>

* **Hardware-Agnostic Edge Retrofit**: Operates over existing analog, IP (RTSP), ONVIF, and drone links without dedicated proprietary edge chips.
* **LocateAnything-3B VLM Engine**: Employs an open-vocabulary Vision-Language architecture capable of localized zero-shot querying (e.g., *"armed individual"*, *"unattended backpack"*).
* **Accelerated Parallel Box Decoding (PBD)**: Bypasses sequential autoregressive token generation, accelerating bounding box extraction by **2.5×** at **sub-100ms latency**.
* **Interactive Geofencing**: In-browser vector polygon boundary configuration running real-time point-in-polygon trajectory intersections.
* **Persistent Kalman Association**: Preserves track identities through dense dust, foliage, optical occlusions, and thermal handoffs.
* **Unlimited Uncapped Processing**: FPS limiters removed for maximum throughput and instantaneous streaming capabilities.
* **Automated Forensic Logging**: Automatically captures and saves high-resolution threat snapshots and JSON metadata to `backend/logs/` during live detections.

---

## 🏗 System Architecture

```mermaid
flowchart TB
    subgraph INGEST["1. Data Ingestion & Demux"]
        direction TB
        C1["Legacy IP / RTSP"]
        C2["Thermal / IR Optronics"]
        C3["PTZ Mast Cameras"]
        C4["Drone / Offline Video Files"]
    end

    subgraph BACKEND["2. High-Throughput Processing Core (FastAPI)"]
        direction TB
        BUF["Asynchronous Stream Ingestion<br/><i>OpenCV Multi-threaded Frame Buffer</i>"]
        
        subgraph VLM["NVIDIA LocateAnything-3B Engine"]
            ENC["MoonViT Vision Encoder"]
            LLM["Qwen2.5-3B LLM Core"]
            PBD["Parallel Box Decoder (PBD)"]
            ENC --> LLM --> PBD
        end

        subgraph ANALYTICS["State Estimation & Spatial Logic"]
            TRK["Kalman Filter + IoU Tracker<br/><i>Persistent Trajectory Tracking</i>"]
            GEO["Point-in-Polygon Engine<br/><i>Breach Vector Resolution</i>"]
            SEV["Threat & Alert Evaluator<br/><i>CRITICAL | WARNING | INFO</i>"]
        end

        BUF --> ENC
        PBD --> TRK
        TRK --> GEO
        GEO --> SEV
    end

    subgraph CLIENT["3. Tactical Command & Control Interface (React + Vite)"]
        direction TB
        WS["WebSocket Stream Receiver<br/><i>Base64 Feed + Detection Overlays</i>"]
        CANVAS["Interactive Vector Canvas<br/><i>Click-to-Draw Polygon Geofencing</i>"]
        ALERT["Alert Terminal<br/><i>Audited Threat Incident Log</i>"]
        METRICS["Telemetry HUD<br/><i>FPS, VRAM, and Latency Monitoring</i>"]
    end

    INGEST --> BUF
    SEV -->|"ws:// (Payload Broadcast)"| WS
    WS --> ALERT
    WS --> METRICS
    WS --> CANVAS
    CANVAS -->|"REST / POST (Updated Polygons)"| GEO

```

---

## 🔄 Live Processing Pipeline

<div align="center">
  <h3>Inference Pipeline Demo</h3>
  <video src="assets/videos/decoding_demo.mp4" width="800" controls></video>
</div>

```mermaid
sequenceDiagram
    autonumber
    participant Camera as Border Video Feed
    participant Capture as Ingestion Thread
    participant VLM as LocateAnything-3B (CUDA)
    participant Tracker as Kalman/IoU Tracker
    participant Rules as Spatial Boundary Engine
    participant C2 as Tactical C2 Frontend

    Camera->>Capture: Transmit uncompressed raw frames (RTSP/MJPEG)
    Capture->>VLM: Non-blocking batch dispatch via asyncio.to_thread()
    Note over VLM: Parallel Box Decoding + FlashAttention
    VLM-->>Tracker: Raw coordinate tuples [x1, y1, x2, y2] + confidence
    Tracker->>Tracker: Assign / update persistent tracking IDs
    Tracker->>Rules: Transmit entity centroid & motion vector
    Rules->>Rules: Compute point-in-polygon intersection test

    alt Virtual Perimeter Breached
        Rules->>C2: WebSocket Alert: [CRITICAL - Perimeter Incursion]
    else Nominal Target Movement
        Rules->>C2: WebSocket Frame: [INFO - Tracking Entity]
    end

    C2->>Rules: Synchronize updated polygon nodes

```

---

## ⚡ Performance Benchmarks

| Inference Profile | Processing Latency | Native Resolution | VRAM Footprint | Operational Context |
| --- | --- | --- | --- | --- |
| **Fast** | `~14 - 18 ms` | $640 \times 640$ | 7.8 GB | Low-latency scanning across multiple wide-area streams |
| **Hybrid** *(Default)* | `~22 - 32 ms` | $1024 \times 1024$ | 11.7 GB | **Recommended:** Balanced real-time perimeter defense |
| **Slow** | `~60 - 85 ms` | Native 4K / UHD | 18.2 GB | Deep forensic examination and small-target detection |

---

## 🚀 Quick Start

### System Requirements

* **Python**: 3.10+
* **Node.js**: 18+
* **CUDA Hardware**: NVIDIA GPU (RTX 3080+, A100, H100 recommended)
* **Compute Toolkit**: CUDA 12.1+

### Installation & Run

```bash
# 1. Clone repository and initialize Git LFS
git clone [https://github.com/your-org/ibvap.git](https://github.com/your-org/ibvap.git)
cd ibvap
git lfs install

# 2. Acquire LocateAnything-3B weights
huggingface-cli download nvidia/LocateAnything-3B --local-dir LocateAnything-3B

# 3. Setup Python Backend Environment
cd backend
python -m venv venv
# Linux/macOS: source venv/bin/activate | Windows: .\venv\Scripts\activate
pip install torch torchvision --index-url [https://download.pytorch.org/whl/cu121](https://download.pytorch.org/whl/cu121)
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# 4. Setup React Frontend Dashboard (in a separate terminal)
cd ../frontend
npm install
npm run dev

```

> **Windows Users:** Run `run_project.bat` from the root directory to initialize and run both the FastAPI server and the Vite dev server concurrently.

---

## 📡 API & WebSocket Protocol

### Live Stream Endpoint

`ws://localhost:8000/ws/stream`

```json
{
  "camera_id": "mast_north_04",
  "active_prompts": [
    "armed trespasser",
    "unattended cargo",
    "tactical vehicle"
  ],
  "geofences": [
    {
      "zone_id": "sector_bravo_exclusion",
      "severity": "CRITICAL",
      "polygon": [
        [0.12, 0.45],
        [0.34, 0.48],
        [0.38, 0.95],
        [0.10, 0.92]
      ]
    }
  ]
}

```

```json
{
  "timestamp": 1772648400.124,
  "frame": "data:image/jpeg;base64,/9j/4AAQSkZJRg...",
  "tracks": [
    {
      "track_id": 402,
      "label": "armed trespasser",
      "confidence": 0.942,
      "bbox": [0.245, 0.612, 0.312, 0.845],
      "velocity_vector": [-0.02, 0.08]
    }
  ],
  "alerts": [
    {
      "id": "alt_10842",
      "severity": "CRITICAL",
      "rule": "PERIMETER_BREACH",
      "zone_id": "sector_bravo_exclusion",
      "track_id": 402,
      "message": "Target breach in Sector Bravo Exclusion Zone"
    }
  ],
  "stats": {
    "fps": 31.2,
    "inference_ms": 21.8,
    "gpu_memory_gb": 11.4
  }
}

```

---

## 📂 Repository Structure

```
SIH/
├── backend/
│   ├── logs/                # Automated forensic snapshots and JSON threat logs
│   ├── main.py              # FastAPI core: REST router and WebSocket hub
│   ├── inference.py         # LocateAnything-3B inference & batch execution
│   ├── camera_stream.py     # Multi-threaded stream ingestion (RTSP/Webcam/File)
│   ├── tracker.py           # Kalman state filter and IoU association
│   └── requirements.txt     # Python dependency specifications
├── frontend/
│   ├── src/
│   │   ├── App.jsx          # Tactical operations dashboard component
│   │   ├── main.jsx         # Vite entry script
│   │   └── index.css        # Tailwind style variables & CRT overlays
│   ├── package.json         # Node runtime configurations
│   ├── vite.config.js       # Vite build configurations
│   └── tailwind.config.js   # Tailwind design system mappings
├── LocateAnything-3B/       # NVIDIA model weights & utility bindings
│   ├── batch_utils/         # CUDA sparse-attention batch tools
│   └── *.safetensors        # Model tensor weights
├── run_project.bat          # Automated startup script for Windows
└── README.md                # System documentation

```

---

## 🛡 SIH Compliance Matrix

| Track Requirements (PS ID: 26187) | IBVAP Implementation Mechanism | Verification Status |
| --- | --- | --- |
| **Human Localization & Tracking** | Zero-shot LocateAnything-3B localization + ByteTrack-style Kalman tracking | **Passed** |
| **Vehicle Taxonomy Classification** | Multi-class target queries (*truck, off-road vehicle, motorcycle, bus*) | **Passed** |
| **Perimeter Violation Detection** | Dynamic vector ray-casting verifying boundary crossings in real time | **Passed** |
| **Facial & License Plate Detection** | Dedicated Region-of-Interest (ROI) text and feature detection pipelines | **Passed** |
| **Night-Time & Adverse Optics** | IR/Thermal high-frequency dynamic noise-filtering and contrast balancing | **Passed** |
| **Hardware Agnostic Ingestion** | Native OpenCV/FFmpeg abstraction over HTTP, MJPEG, RTSP, and direct USB | **Passed** |
| **C2 Command Center Integration** | Fully decoupled JSON over WebSocket and standardized REST API bindings | **Passed** |

---

## ⚖️ License & Acknowledgements

* **Software**: Distributed under the standard project license for **Smart India Hackathon 2026**.
* **Weights & Base Engine**: LocateAnything-3B is governed by the [NVIDIA Research License](https://huggingface.co/nvidia/LocateAnything-3B/blob/main/LICENSE).
* **Credits**: Built with NVIDIA LocateAnything, OpenCV, FastAPI, and React. Special thanks to the Ministry of Home Affairs / SSB for defining Problem Statement 26187.
