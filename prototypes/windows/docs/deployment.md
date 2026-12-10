# Deployment Guide

## Prerequisites
- Operating System: Linux (Ubuntu 22.04 recommended) or Windows 11 with WSL2.
- Docker and Docker Compose installed.
- (Optional but recommended) NVIDIA GPU with CUDA toolkit 11.8+ for deep learning acceleration.

## Demo Mode (No GPU)
To run the platform for demonstration purposes on a standard laptop without a GPU:
1. Ensure `device: "cpu"` is set in `configs/model_profiles.yaml`.
2. Run `start_project.sh` or `start_project.bat`.
3. The system will use the `yolov8n` lightweight model.

## CUDA Mode
For high-performance deployments:
1. Install NVIDIA Drivers and NVIDIA Container Toolkit.
2. Ensure `device: "cuda"` is set in `configs/model_profiles.yaml`.
3. Use the `docker-compose.yml` file which exposes the GPU to the container:
   `docker-compose up --build -d`

## TensorRT/DeepStream (Optional)
For edge devices (like NVIDIA Jetson):
1. Export the YOLOv8 model to TensorRT engine format (`.engine`).
2. Update the `model_name` in profiles to point to the `.engine` file.
3. The platform will automatically utilize the TensorRT backend for inference.

## LocateAnything Setup
To use advanced LocateAnything tracking:
1. Download the pre-trained weights from the official repository into `models/weights/`.
2. Enable the tracking module in your camera configuration file.

## Docker Deployment
Using Docker ensures consistency across environments:
```bash
# Build and start services
docker-compose up --build -d

# View logs
docker-compose logs -f backend
```

## Environment Configuration
Copy `.env.example` to `.env` and adjust the following:
- `DB_CONNECTION_STRING`
- `SECRET_KEY`
- `LOG_LEVEL` (INFO/DEBUG)

## Troubleshooting
- **Cannot connect to RTSP:** Verify the camera IP is reachable. Try viewing the stream in VLC player.
- **Out of Memory (OOM):** Reduce the `resolution` or use a smaller `model_profile` (e.g., switch from `accurate` to `balanced`).
- **No events on frontend:** Check the WebSocket connection in the browser's developer console. Ensure the backend is running.
