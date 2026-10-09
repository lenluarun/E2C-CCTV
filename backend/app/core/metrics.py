import threading
import time
from typing import Dict, Any

class SystemMetrics:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._init_state()
            return cls._instance
    
    def _init_state(self):
        self.start_time = time.time()
        self.frames_processed = 0
        self.total_detections = 0
        self.total_alerts = 0
        self.avg_inference_time_ms = 0.0
        self.camera_fps: Dict[str, float] = {}
        self.active_tracks = 0
        self.connected_clients = 0
        
        # Internal tracking for moving average
        self._inference_count = 0
        self._total_inference_time_ms = 0.0
        self._metrics_lock = threading.Lock()

    def increment_frames(self, count: int = 1):
        with self._metrics_lock:
            self.frames_processed += count

    def increment_detections(self, count: int = 1):
        with self._metrics_lock:
            self.total_detections += count

    def increment_alerts(self, count: int = 1):
        with self._metrics_lock:
            self.total_alerts += count

    def update_inference_time(self, time_ms: float):
        with self._metrics_lock:
            self._inference_count += 1
            self._total_inference_time_ms += time_ms
            self.avg_inference_time_ms = self._total_inference_time_ms / self._inference_count

    def update_camera_fps(self, camera_id: str, fps: float):
        with self._metrics_lock:
            self.camera_fps[camera_id] = fps

    def set_active_tracks(self, count: int):
        with self._metrics_lock:
            self.active_tracks = count

    def set_connected_clients(self, count: int):
        with self._metrics_lock:
            self.connected_clients = count
            
    def update_connected_clients(self, delta: int):
        with self._metrics_lock:
            self.connected_clients = max(0, self.connected_clients + delta)

    @property
    def uptime_seconds(self) -> float:
        return time.time() - self.start_time

    def to_dict(self) -> Dict[str, Any]:
        with self._metrics_lock:
            return {
                "frames_processed": self.frames_processed,
                "total_detections": self.total_detections,
                "total_alerts": self.total_alerts,
                "avg_inference_time_ms": self.avg_inference_time_ms,
                "camera_fps": self.camera_fps.copy(),
                "active_tracks": self.active_tracks,
                "connected_clients": self.connected_clients,
                "uptime_seconds": self.uptime_seconds
            }

metrics = SystemMetrics()
