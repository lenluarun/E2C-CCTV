"""Native operations exposed to the bundled React dashboard."""
import base64
import json
import os
import queue
import shutil
import subprocess
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

import cv2
import webview

from catalog import Catalog
from models import benchmark, describe, pull_model
from updates import VERSION, download, latest
from viewer import decode
import runtime_requirements


class DashboardAPI:
    def __init__(self, directory):
        self._dir = directory
        self._lock = threading.RLock()
        self._catalog_lock = threading.Lock()
        self._stop = threading.Event()
        self._pause = threading.Event()
        self._frames = queue.Queue(1)
        self._messages = queue.Queue()
        self._frame = None
        self._source = None
        self._received = 0
        self._since = time.monotonic()
        self._status = "Ready"
        self._release = None

    def _read(self, name, default):
        with self._lock:
            path = self._dir / name
            return json.loads(path.read_text(encoding="utf8")) if path.exists() else default

    def _write(self, name, value):
        with self._lock:
            path = self._dir / name
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(value), encoding="utf8")
            tmp.replace(path)

    @contextmanager
    def _catalog(self):
        with self._catalog_lock:
            catalog = Catalog(self._dir / "catalog.sqlite3")
            try:
                yield catalog
            finally:
                catalog.db.close()

    def state(self):
        return dict(cameras=self._read("cameras.json", []), settings=self.settings(),
                    version=VERSION, evidence=self.evidence())

    def requirements(self):
        return runtime_requirements.status(self._dir)

    def installation_progress(self):
        return runtime_requirements.progress()

    def install_requirements(self):
        return runtime_requirements.install(self._dir)

    def settings(self):
        return self._read("preferences.json", {"provider": "Ollama", "names": {"Ollama": "llama3.2:1b",
                          "OpenAI": "gpt-4o-mini"}, "onnx": "", "size": "640", "updates": True})

    def save_settings(self, value):
        if value["provider"] not in ("Ollama", "OpenAI") or str(value["size"]) not in ("320", "640", "1280"):
            raise ValueError("Choose a supported provider and resolution.")
        self._write("preferences.json", value)

    def pick(self, kind):
        types = ("ONNX (*.onnx)",) if kind == "onnx" else ("All files (*.*)",)
        paths = self._window.create_file_dialog(webview.OPEN_DIALOG, file_types=types)
        return paths[0] if paths else ""

    def save_camera(self, form, previous):
        kind = {"webcam":"usb", "rtsp":"rtsp", "http":"http_mjpeg", "file":"file"}[form["sourceType"]]
        source = str(form["source"]).strip() or ("0" if kind == "usb" else "")
        if kind == "usb" and (not source.isdecimal() or int(source) > 255):
            raise ValueError("Enter a camera index between 0 and 255.")
        if kind == "file" and not Path(source).is_file():
            raise ValueError("Choose an existing recording or still image.")
        if kind in ("rtsp", "http_mjpeg"):
            parts = urlsplit(source)
            if not parts.hostname or parts.scheme not in (["rtsp"] if kind == "rtsp" else ["http","https"]):
                raise ValueError("Enter a valid stream URL for the selected source type.")
        key = form["camera_id"].strip() or previous or uuid4().hex[:10]
        fps = int(form["fps_target"])
        if not 1 <= fps <= 120:
            raise ValueError("Preview FPS must be between 1 and 120.")
        item = dict(id=key, source=source, source_type=kind, name=form["name"].strip() or key, fps_target=fps)
        with self._lock:
            cameras = self._read("cameras.json", [])
            if any(c["id"] == key and key != previous for c in cameras):
                raise ValueError("That camera ID already exists.")
            cameras = [c for c in cameras if c["id"] != previous] + [item]
            self._write("cameras.json", cameras)
        return item

    def remove_camera(self, key):
        with self._lock:
            if self._source and self._source["id"] == key:
                self.stop()
            self._write("cameras.json", [c for c in self._read("cameras.json", []) if c["id"] != key])

    def play(self, key):
        with self._lock:
            source = next(c for c in self._read("cameras.json", []) if c["id"] == key)
            self.stop()
            self._source = source
            self._status = "Opening source"
            kind = {"file":"Recording","usb":"USB"}.get(source["source_type"], "Network")
            value = int(source["source"]) if kind == "USB" else source["source"]
            args = (value, kind, self._stop, self._frames, self._messages, self._pause)
            threading.Thread(target=decode, args=args, daemon=True).start()

    def stop(self):
        with self._lock:
            self._stop.set()
            self._stop = threading.Event()
            self._pause = threading.Event()
            self._frames = queue.Queue(1)
            self._messages = queue.Queue()
            self._frame = self._source = None
            self._received = 0
            self._since = time.monotonic()
            self._status = "Stopped"

    def pause(self):
        with self._lock:
            if self._source and self._source["source_type"] == "file":
                if self._pause.is_set():
                    self._pause.clear()
                else:
                    self._pause.set()

    def preview(self):
        with self._lock:
            while not self._messages.empty():
                self._status = self._messages.get_nowait()
            image = None
            try:
                frame = self._frames.get_nowait()
            except queue.Empty:
                pass
            else:
                self._frame = frame
                self._received += 1
                h, w = frame.shape[:2]
                scale = min(1, 960/w, 640/h)
                preview = cv2.resize(frame, (max(1,int(w*scale)), max(1,int(h*scale))))
                ok, jpg = cv2.imencode(".jpg", preview, [cv2.IMWRITE_JPEG_QUALITY, 78])
                if ok:
                    image = "data:image/jpeg;base64," + base64.b64encode(jpg).decode()
            height, width = self._frame.shape[:2] if self._frame is not None else (0,0)
            return dict(image=image, width=width, height=height, count=self._received,
                        average_preview_fps=round(self._received / max(time.monotonic() - self._since, 0.001), 1),
                        status=self._status, paused=self._pause.is_set(),
                        id=self._source["id"] if self._source else "",
                        interval=max(16, 1000/self._source["fps_target"]) if self._source else 300)

    def snapshot(self):
        with self._lock:
            frame = self._frame
        if frame is None:
            raise ValueError("Open a source and wait for a frame.")
        path = self._dir / "Snapshots" / (uuid4().hex + ".png")
        path.parent.mkdir(exist_ok=True)
        ok, data = cv2.imencode(".png", frame)
        if not ok:
            raise ValueError("Snapshot encoding failed.")
        path.write_bytes(data.tobytes())
        with self._catalog() as catalog:
            catalog.inspect(path)

    def evidence(self):
        with self._catalog() as catalog:
            return [dict(row) for row in catalog.records()]

    def add_files(self):
        paths = self._window.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=True)
        with self._catalog() as catalog:
            for path in paths or []:
                catalog.inspect(path)

    def verify(self, paths=None):
        with self._catalog() as catalog:
            return catalog.audit(paths)

    def export(self, report_format="csv"):
        if report_format not in ("csv", "json"):
            raise ValueError("Choose CSV or JSON.")
        paths = self._window.create_file_dialog(
            webview.SAVE_DIALOG, save_filename=f"evidence.{report_format}",
            file_types=(f"{report_format.upper()} files (*.{report_format})",))
        if paths:
            target = paths[0] if isinstance(paths, (list, tuple)) else paths
            with self._catalog() as catalog:
                catalog.export(target, report_format)
            return f"Saved {report_format.upper()} report to {target}"

    def model_action(self, task, config):
        name = config["names"][config["provider"]]
        if task == "test":
            return benchmark(config["onnx"], int(config["size"]))
        if task == "pull":
            return pull_model(name)
        if task == "install":
            exe = shutil.which("winget")
            if not exe:
                raise ValueError("Windows App Installer (winget) is required.")
            subprocess.run([exe,"install","--id","Ollama.Ollama","--exact","--source","winget"],
                           check=True, creationflags=subprocess.CREATE_NEW_CONSOLE)
            return "Ollama installer finished."
        if task == "summary":
            with self._lock:
                count = self._received
            return describe(config["provider"], name, {"received_frames":count, "catalog_entries":len(self.evidence())})
        raise ValueError("Unsupported model operation.")

    def check_update(self):
        release = latest()
        with self._lock:
            self._release = release
        return release[0] if release else ""

    def install_update(self, version):
        with self._lock:
            release = self._release
        if not release or release[0] != version:
            raise ValueError("Check for updates again.")
        path = download(release[1])
        subprocess.Popen([str(path)])
        self._window.destroy()
