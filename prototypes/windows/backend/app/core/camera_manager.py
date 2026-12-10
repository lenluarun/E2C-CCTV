import cv2
import time
import asyncio
import logging
import threading
from collections import deque
from typing import Optional, Union, List, Dict, Any
from dataclasses import dataclass
from enum import Enum
from urllib.parse import urlparse
import json

logger = logging.getLogger(__name__)


class StreamSourceType(Enum):
    WEBCAM = "webcam"
    RTSP = "rtsp"
    FILE = "file"
    ONVIF = "onvif"
    HTTP_MJPEG = "http_mjpeg"
    THERMAL = "thermal"
    IR = "ir"
    RGB = "rgb"


@dataclass
class CameraConfig:
    """Configuration for a camera stream."""
    id: str
    name: str
    source: Union[int, str]
    source_type: StreamSourceType
    username: Optional[str] = None
    password: Optional[str] = None
    enabled: bool = True
    fps_target: int = 30
    resolution: Optional[tuple] = None  # (width, height)
    buffer_size: int = 1
    reconnect_delay: float = 5.0
    metadata: Dict[str, Any] = None

    # New fields
    location_name: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    enabled_modules: List[str] = None
    detector_profile: Optional[str] = None
    active_geofences: List[dict] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        if self.enabled_modules is None:
            self.enabled_modules = []
        if self.active_geofences is None:
            self.active_geofences = []


class CameraStream:
    """
    Manages a single camera stream with automatic reconnection,
    bounded frame queue, and stale frame dropping.
    """

    def __init__(self, config: CameraConfig):
        self.config = config
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_running = False
        self._thread: Optional[threading.Thread] = None
        self._health_thread: Optional[threading.Thread] = None

        # Bounded frame queue
        self._frame_buffer = deque(maxlen=self.config.buffer_size)
        self._buffer_lock = threading.Lock()

        self._latest_frame_time = 0.0

        self._fps_counter = 0
        self._fps_start_time = time.time()
        self._current_fps = 0.0

        self._reconnect_attempts = 0
        self._max_reconnect_attempts = 20
        self._stop_event = threading.Event()

    @property
    def connection_status(self) -> str:
        if not self.is_running:
            return "offline"
        if self._latest_frame_time > 0 and time.time() - self._latest_frame_time > 5.0:
            return "error"
        if self._reconnect_attempts > 0:
            return "reconnecting"
        return "online"

    def start(self) -> bool:
        """Start the camera stream."""
        if self.is_running:
            logger.warning(f"Camera {self.config.id} already running")
            return True

        self._stop_event.clear()
        self._reconnect_attempts = 0

        if not self._open_capture():
            return False

        self.is_running = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()

        self._health_thread = threading.Thread(target=self._health_monitor_loop, daemon=True)
        self._health_thread.start()

        logger.info(f"Started camera stream: {self.config.name} ({self.config.id})")
        return True

    def _open_capture(self) -> bool:
        """Open the video capture with appropriate backend."""
        source = self.config.source

        if self.config.source_type == StreamSourceType.RTSP and isinstance(source, str):
            if self.config.username and self.config.password:
                parsed = urlparse(source)
                source = f"rtsp://{self.config.username}:{self.config.password}@{parsed.netloc}{parsed.path}"

        try:
            if self.config.source_type in [StreamSourceType.RTSP, StreamSourceType.HTTP_MJPEG]:
                self.cap = cv2.VideoCapture(source, cv2.CAP_FFMPEG)
            else:
                self.cap = cv2.VideoCapture(source)

            if not self.cap.isOpened():
                logger.error(f"Failed to open video source: {source}")
                return False

            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, self.config.buffer_size)

            if self.config.resolution:
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.config.resolution[0])
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.config.resolution[1])

            if self.config.fps_target > 0:
                self.cap.set(cv2.CAP_PROP_FPS, self.config.fps_target)

            logger.info(f"Opened camera: {self.config.name} - {self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)}x{self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)} @ {self.cap.get(cv2.CAP_PROP_FPS)} FPS")
            return True

        except Exception as e:
            logger.error(f"Error opening camera {self.config.id}: {e}", exc_info=True)
            return False

    def _capture_loop(self):
        """Background thread to continuously capture frames."""
        while self.is_running and not self._stop_event.is_set():
            if self.cap is None or not self.cap.isOpened():
                if not self._attempt_reconnect():
                    break
                continue

            ret, frame = self.cap.read()
            now = time.time()

            if not ret:
                logger.warning(f"Frame read failed for {self.config.id}")
                if isinstance(self.config.source, str) and (not str(self.config.source).startswith(("rtsp://", "http://")) or str(self.config.source).endswith(".mp4")):
                    # Demo video file source (loop MP4)
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    continue
                else:
                    if not self._attempt_reconnect():
                        break
                    continue

            self._reconnect_attempts = 0

            # FPS Calculation
            self._fps_counter += 1
            elapsed = now - self._fps_start_time
            if elapsed >= 1.0:
                self._current_fps = self._fps_counter / elapsed
                self._fps_counter = 0
                self._fps_start_time = now

            with self._buffer_lock:
                self._frame_buffer.append((now, frame))
                self._latest_frame_time = now

            # Sleep to prevent tight loop
            time.sleep(0.001)

    def _health_monitor_loop(self):
        """Monitor stream health and trigger reconnect if stalled."""
        while self.is_running and not self._stop_event.is_set():
            time.sleep(2.0)
            if self._latest_frame_time > 0 and time.time() - self._latest_frame_time > 5.0:
                logger.error(f"Camera {self.config.id} stream stalled. Forcing reconnect.")
                self._attempt_reconnect()

    def _attempt_reconnect(self) -> bool:
        """Attempt to reconnect to the stream with exponential backoff."""
        if self._reconnect_attempts >= self._max_reconnect_attempts:
            logger.error(f"Max reconnect attempts reached for {self.config.id}")
            return False

        self._reconnect_attempts += 1
        # Exponential backoff
        delay = self.config.reconnect_delay * (1.5 ** (self._reconnect_attempts - 1))
        delay = min(delay, 60.0)  # max 60s

        logger.info(f"Reconnecting to {self.config.id} in {delay:.1f}s (attempt {self._reconnect_attempts}/{self._max_reconnect_attempts})")

        if self.cap:
            self.cap.release()

        time.sleep(delay)
        return self._open_capture()

    def read_frame(self) -> Optional[Any]:
        """Read the latest frame, dropping stale frames."""
        with self._buffer_lock:
            while self._frame_buffer:
                frame_time, frame = self._frame_buffer.pop()
                if time.time() - frame_time <= 2.0:
                    # Clear rest of queue since we only want latest valid
                    self._frame_buffer.clear()
                    return frame.copy()
        return None

    def get_latest_frame(self) -> Optional[Any]:
        return self.read_frame()

    def get_fps(self) -> float:
        return self._current_fps

    def is_healthy(self) -> bool:
        return self.is_running and self.connection_status == "online"

    def stop(self):
        self.is_running = False
        self._stop_event.set()

        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)

        if self._health_thread and self._health_thread.is_alive():
            self._health_thread.join(timeout=2.0)

        if self.cap:
            self.cap.release()
            self.cap = None

        logger.info(f"Stopped camera stream: {self.config.id}")

    async def stream_generator(self):
        self.start()
        try:
            while self.is_running:
                frame = self.read_frame()
                if frame is not None:
                    yield frame
                await asyncio.sleep(0.001)
        finally:
            self.stop()


class CameraManager:
    """Manages multiple camera streams."""

    def __init__(self):
        self.cameras: Dict[str, CameraStream] = {}
        self._active_camera_id: Optional[str] = None
        self.telemetry: Dict[str, Any] = {}

    def add_camera(self, config: CameraConfig) -> bool:
        if config.id in self.cameras:
            logger.warning(f"Camera {config.id} already exists")
            return False

        camera = CameraStream(config)
        self.cameras[config.id] = camera

        if self._active_camera_id is None:
            self._active_camera_id = config.id

        return True

    def remove_camera(self, camera_id: str) -> bool:
        if camera_id not in self.cameras:
            return False

        self.cameras[camera_id].stop()
        del self.cameras[camera_id]

        if self._active_camera_id == camera_id:
            self._active_camera_id = next(iter(self.cameras)) if self.cameras else None

        return True

    def get_camera(self, camera_id: str) -> Optional[CameraStream]:
        return self.cameras.get(camera_id)

    def get_active_camera(self) -> Optional[CameraStream]:
        if self._active_camera_id:
            return self.cameras.get(self._active_camera_id)
        return None

    def set_active_camera(self, camera_id: str) -> bool:
        if camera_id in self.cameras:
            self._active_camera_id = camera_id
            return True
        return False

    def list_cameras(self) -> List[Dict[str, Any]]:
        return [
            {
                "id": cam.config.id,
                "name": cam.config.name,
                "source": cam.config.source,
                "source_type": cam.config.source_type.value,
                "location_name": cam.config.location_name,
                "latitude": cam.config.latitude,
                "longitude": cam.config.longitude,
                "enabled": cam.config.enabled,
                "running": cam.is_running,
                "status": cam.connection_status,
                "healthy": cam.is_healthy(),
                "fps": cam.get_fps(),
                "enabled_modules": cam.config.enabled_modules,
                "detector_profile": cam.config.detector_profile,
                "active_geofences": cam.config.active_geofences
            }
            for cam in self.cameras.values()
        ]
        
    def get_camera_health_telemetry(self) -> Dict[str, Any]:
        """Camera health telemetry dict."""
        self.telemetry = {
            "total_cameras": len(self.cameras),
            "online_cameras": sum(1 for c in self.cameras.values() if c.connection_status == "online"),
            "offline_cameras": sum(1 for c in self.cameras.values() if c.connection_status != "online"),
            "cameras": self.list_cameras()
        }
        return self.telemetry

    def start_all(self):
        for cam in self.cameras.values():
            if cam.config.enabled:
                cam.start()

    def stop_all(self):
        for cam in self.cameras.values():
            cam.stop()

    def restart_camera(self, camera_id: str) -> bool:
        """Restart a specific camera."""
        cam = self.get_camera(camera_id)
        if cam:
            cam.stop()
            import time as time_mod
            time_mod.sleep(1.0) # brief pause
            return cam.start()
        return False


def create_camera_from_source(source: Union[int, str], camera_id: str = None, name: str = None, **kwargs) -> CameraConfig:
    if camera_id is None:
        camera_id = f"cam_{int(time.time() * 1000)}"

    if name is None:
        if isinstance(source, int):
            name = f"Webcam {source}"
        else:
            name = str(source).split("/")[-1][:50]

    if isinstance(source, int):
        source_type = StreamSourceType.WEBCAM
    elif isinstance(source, str):
        source_lower = source.lower()
        if source_lower.startswith("rtsp://"):
            source_type = StreamSourceType.RTSP
        elif source_lower.startswith("http://") or source_lower.startswith("https://"):
            if "mjpeg" in source_lower or source_lower.endswith(".mjpeg"):
                source_type = StreamSourceType.HTTP_MJPEG
            else:
                source_type = StreamSourceType.RTSP
        else:
            source_type = StreamSourceType.FILE
    else:
        source_type = StreamSourceType.WEBCAM

    return CameraConfig(
        id=camera_id,
        name=name,
        source=source,
        source_type=source_type,
        **kwargs
    )