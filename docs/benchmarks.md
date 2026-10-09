# Performance Benchmarks

*Note: These benchmarks are templates and must be executed in the target deployment environment to get accurate numbers.*

## Methodology Description
Tests are conducted using standard 1080p 30FPS MP4 video files. 
FPS represents the end-to-end processing speed (decode -> inference -> tracking -> rules -> encode/display).
Latency is measured from frame acquisition to event generation.

## Hardware Template Table

| Device / Setup | CPU | GPU | RAM | Model | Resolution | End-to-End FPS | Latency (ms) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Laptop (Demo) | i7-12700H | None | 16GB | YOLOv8n (CPU) | 640 | NOT MEASURED | NOT MEASURED |
| Workstation | Ryzen 9 | RTX 4090 | 64GB | YOLOv8m (CUDA) | 1280 | NOT MEASURED | NOT MEASURED |
| Edge (Jetson Orin) | ARM Cortex | Ampere | 8GB | YOLOv8s (TRT) | 640 | NOT MEASURED | NOT MEASURED |
| Edge (Jetson Nano) | ARM Cortex | Maxwell | 4GB | YOLOv8n (TRT) | 320 | NOT MEASURED | NOT MEASURED |

## Performance Disclaimer
Results vary drastically based on the number of active geofences, the complexity of behavior rules, and the number of objects present in a single frame. The above numbers (once populated) represent a baseline average under normal conditions. 
