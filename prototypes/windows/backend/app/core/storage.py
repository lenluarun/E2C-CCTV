from abc import ABC, abstractmethod
import os
import hashlib
from typing import Any, Tuple
import datetime
import shutil

from app.config import get_settings

class AbstractStorage(ABC):
    @abstractmethod
    async def save_snapshot(self, filename: str, data: bytes) -> Tuple[str, str]:
        pass

    @abstractmethod
    async def save_clip(self, filename: str, data: bytes) -> Tuple[str, str]:
        pass

    @abstractmethod
    async def save_metadata(self, filename: str, data: str) -> str:
        pass

    @abstractmethod
    def get_evidence_path(self, filename: str, evidence_type: str) -> str:
        pass


class LocalDiskStorage(AbstractStorage):
    def __init__(self):
        self.settings = get_settings()
        self.base_dir = self.settings.DATA_DIR
        self.events_dir = os.path.join(self.base_dir, "logs", "events")
        self.snapshots_dir = os.path.join(self.base_dir, "logs", "snapshots")
        self.clips_dir = os.path.join(self.base_dir, "logs", "clips")

        os.makedirs(self.events_dir, exist_ok=True)
        os.makedirs(self.snapshots_dir, exist_ok=True)
        os.makedirs(self.clips_dir, exist_ok=True)

    def _hash_data(self, data: bytes) -> str:
        h = hashlib.new(self.settings.EVIDENCE_HASH_ALGORITHM)
        h.update(data)
        return h.hexdigest()

    async def save_snapshot(self, filename: str, data: bytes) -> Tuple[str, str]:
        path = os.path.join(self.snapshots_dir, filename)
        with open(path, "wb") as f:
            f.write(data)
        return path, self._hash_data(data)

    async def save_clip(self, filename: str, data: bytes) -> Tuple[str, str]:
        path = os.path.join(self.clips_dir, filename)
        with open(path, "wb") as f:
            f.write(data)
        return path, self._hash_data(data)

    async def save_metadata(self, filename: str, data: str) -> str:
        path = os.path.join(self.events_dir, filename)
        with open(path, "w") as f:
            f.write(data)
        return path

    def get_evidence_path(self, filename: str, evidence_type: str) -> str:
        if evidence_type == "snapshot":
            return os.path.join(self.snapshots_dir, filename)
        elif evidence_type == "clip":
            return os.path.join(self.clips_dir, filename)
        elif evidence_type == "metadata":
            return os.path.join(self.events_dir, filename)
        else:
            raise ValueError(f"Unknown evidence type: {evidence_type}")

    def cleanup_old_files(self):
        now = datetime.datetime.now()
        retention_delta = datetime.timedelta(days=self.settings.RETENTION_DAYS)
        for directory in [self.events_dir, self.snapshots_dir, self.clips_dir]:
            if not os.path.exists(directory):
                continue
            for filename in os.listdir(directory):
                filepath = os.path.join(directory, filename)
                if os.path.isfile(filepath):
                    mtime = datetime.datetime.fromtimestamp(os.path.getmtime(filepath))
                    if now - mtime > retention_delta:
                        os.remove(filepath)
