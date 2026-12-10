from collections import deque
import threading
from typing import List, Any

class FrameBuffer:
    def __init__(self, size: int = 150):
        """
        Initialize a circular frame buffer.
        Default size of 150 frames corresponds to ~5 seconds at 30fps.
        """
        self.size = size
        self.buffer = deque(maxlen=self.size)
        self._lock = threading.Lock()

    def append(self, frame: Any):
        """Add a frame to the buffer in a thread-safe manner."""
        with self._lock:
            self.buffer.append(frame)

    def get_all(self) -> List[Any]:
        """Return all current frames in the buffer."""
        with self._lock:
            return list(self.buffer)

    def get_pre_event_frames(self, n: int) -> List[Any]:
        """Return the last n frames from the buffer."""
        with self._lock:
            # deque slicing is not supported, so convert to list first
            return list(self.buffer)[-n:]
