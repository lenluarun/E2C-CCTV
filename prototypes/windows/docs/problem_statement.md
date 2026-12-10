# Smart India Hackathon (SIH) 2026 - Problem Statement Details

---

## 📌 Problem Statement Overview

| Field | Details |
| :--- | :--- |
| **Problem Statement ID** | 26187 |
| **Problem Statement Title** | AI-Based Intelligent Video Analytics Platform for Border Surveillance using existing CCTV Infrastructure |
| **Organization** | Ministry of Home Affairs (MHA) |
| **Department** | Sashastra Seema Bal (SSB), Police II Division |
| **Category** | Software |
| **Theme** | Blockchain & Cybersecurity / AI & Surveillance |
| **Possible Project Name** | **IBVAP** – Intelligent Border Video Analytics Platform |

---

## 📖 Background

Border security forces (such as Sashastra Seema Bal - SSB) deploy CCTV cameras at Border Out Posts (BOPs), check posts, border roads, and other strategic transit points for 24/7 surveillance and perimeter monitoring. 

However, conventional CCTV systems present key operational challenges:
* **Passive Monitoring**: Primarily offer basic video recording and passive live feeds, requiring round-the-clock human observation and manual intervention.
* **Human Fatigue & Blind Spots**: Continuous monitoring of dozens of concurrent feeds leads to operator fatigue, delayed incident detection, and human error.
* **Prohibitive Hardware Costs**: Advanced capabilities—such as Facial Recognition Systems (FRS), Automatic Number Plate Recognition (ANPR), virtual perimeter intrusion detection, and trajectory tracking—typically mandate expensive proprietary smart cameras and specialized edge hardware.
* **Remote Deployment Bottlenecks**: High-cost proprietary hardware makes wide-scale, dense deployments logistically challenging and fiscally prohibitive in rugged, remote border terrains.

---

## 🎯 Description & Objectives

The proposed solution aims to develop an **AI-driven, software-defined surveillance platform** capable of retrofitting and transforming existing legacy IP-based CCTV camera infrastructure into an intelligent surveillance network—eliminating the need for dedicated proprietary smart-camera hardware.

The platform will ingest real-time standard RTSP/ONVIF video streams from deployed IP cameras and execute state-of-the-art Computer Vision (CV) and Deep Learning models for real-time video analytics.

### Key Capabilities Required:
1. **Human Detection & Multi-Object Tracking**: Accurate localization, count, and path trajectory mapping of individuals crossing operational zones.
2. **Vehicle Detection & Classification**: Automated classification (e.g., trucks, light motor vehicles, two-wheelers, tractors) across diverse lighting conditions.
3. **Face Detection & Recognition (FRS)**: High-accuracy face detection and matching against watchlists/blacklists, even with partial occlusions or oblique camera angles.
4. **Automatic Number Plate Recognition (ANPR)**: High-speed OCR capable of recognizing non-standard, multilingual, dirty, or low-contrast license plates under varying weather conditions.
5. **Virtual Fence & Perimeter Intrusion Detection (Tripwire / Geofencing)**: Configurable virtual tripwires and restricted zone polygons triggering zero-latency breach alerts.
6. **Suspicious Activity & Anomaly Detection**: Detection of loitering, unattended baggage, unauthorized night gatherings, perimeter scaling, or erratic movement.
7. **Night-time & Low-Light Movement Detection**: Optimized infrared/thermal and low-light visual analytics capable of filtering out noise, foliage movement, and animal interference.
8. **Real-Time Alert Generation & Event Logging**: Instant push alerts with snapshot/short-clip evidence, priority grading, and automated audit logs for command centers.

---

## 💡 Expected Solution Architecture & Features

The proposed platform should leverage modern AI, Machine Learning, Computer Vision, and Video Analytics pipelines:

* **Hardware-Agnostic / Software-Defined**: Ingest standard H.264/H.265 video streams via RTSP/ONVIF over standard networking without requiring edge-device camera replacements.
* **Edge-to-Cloud / Distributed Architecture**: Capable of running lightweight edge inference at BOP nodes (local edge servers/mini-PCs) with centralized synchronization to the Command & Control Centre (CCC).
* **Cost-Effective & Scalable**: Drastically reduces CAPEX and OPEX by utilizing existing CCTV infrastructure and open-source-compatible deep learning stacks.
* **Command & Control Integration**: REST APIs and Webhook capabilities to feed events, alerts, and live metadata into integrated Border Management Systems (C4ISR / C2 dashboards).
* **Cybersecurity & Data Integrity**: End-to-end encrypted video streaming, tamper-proof logging (with blockchain-ready audit trail capabilities), and role-based access control (RBAC).
* **Situational Awareness & Mission Readiness**: Intuitive web dashboard providing live map GIS overlay, real-time alert popups, incident replay, and forensic search.

---

## 🛠️ Suggested Technology Stack

* **Computer Vision & AI/ML**: YOLOv8 / YOLOv10 / RT-DETR (Object Detection), DeepSORT / ByteTRACK (Tracking), PaddleOCR / EasyOCR (ANPR), ArcFace / InsightFace (Face Recognition), OpenCV.
* **Media Streaming & Ingestion**: GStreamer, FFmpeg, RTSP, WebRTC, Kafka / RabbitMQ.
* **Backend Frameworks**: Python (FastAPI / Flask), Go / C++ (High-throughput inference runtime - TensorRT / ONNX Runtime).
* **Database & Storage**: PostgreSQL (Relational metadata), Milvus / Qdrant (Vector database for embeddings), Redis (In-memory pub/sub & caching), MinIO / S3 (Event snapshot/clip storage).
* **Frontend / Dashboard**: React.js / Vue.js, TailwindCSS, Leaflet / Mapbox (GIS mapping).
* **Deployment & Containerization**: Docker, Docker Compose, Kubernetes, NVIDIA Container Toolkit.