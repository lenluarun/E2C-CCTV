"""One video decoder per active source with a single-frame preview buffer."""
import math
import queue
import threading
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, simpledialog, ttk
from urllib.parse import urlsplit
from uuid import uuid4

import cv2


def decode(source, kind, stop, frames, messages, paused=None):
    capture = None
    try:
        if kind == "Network":
            options = [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 5000, cv2.CAP_PROP_READ_TIMEOUT_MSEC, 5000]
            capture = cv2.VideoCapture(source, cv2.CAP_FFMPEG, options)
        else:
            capture = cv2.VideoCapture(source)
        if not capture.isOpened():
            messages.put("Could not open this source. Check its address or device and try again.")
            return
        fps = capture.get(cv2.CAP_PROP_FPS)
        period = 1 / fps if math.isfinite(fps) and 0 < fps <= 240 else 1 / 25
        messages.put("Playing recording" if kind == "Recording" else "Camera connected")
        while not stop.is_set():
            if paused is not None and paused.is_set():
                stop.wait(0.05)
                continue
            start = time.monotonic()
            ok, frame = capture.read()
            if not ok:
                messages.put("End of recording" if kind == "Recording" else "Camera disconnected")
                break
            if frames.full():
                try:
                    frames.get_nowait()
                except queue.Empty:
                    pass
            frames.put_nowait(frame)
            if kind == "Recording":
                stop.wait(max(0, period - (time.monotonic() - start)))
    except (cv2.error, OSError):
        messages.put("Video decoding failed. Check that the source uses a supported codec.")
    finally:
        if capture is not None:
            capture.release()


class CameraView(ttk.Frame):
    def __init__(self, parent, directory, catalog_file):
        super().__init__(parent, padding=12)
        self.directory = directory
        self.catalog_file = catalog_file
        self.stop_event = threading.Event()
        self.frames = queue.Queue(maxsize=1)
        self.messages = queue.Queue()
        self.frame = self.photo = None
        self.received = 0
        self.rate = 0.0
        self.sample_count = 0
        self.sample_time = time.monotonic()
        self.telemetry = tk.StringVar(value="Preview 0 fps   •   Frames 0")
        bar = ttk.Frame(self)
        bar.pack(fill="x")
        for title, action in [("Open recording…", self.open_file), ("USB camera…", self.usb),
                              ("Network camera…", self.network), ("Stop", self.stop),
                              ("Save snapshot", self.snapshot)]:
            ttk.Button(bar, text=title, command=action).pack(side="left", padx=(0, 6))
        ttk.Label(self, textvariable=self.telemetry).pack(anchor="w", pady=(6,0))
        self.screen = tk.Canvas(self, bg="#101e33", highlightthickness=0, width=320, height=180)
        self.screen.pack(fill="both", expand=True, pady=8)
        self.picture = self.screen.create_image(0, 0)
        self.status = tk.StringVar(value="Choose a camera or a local recording.")
        ttk.Label(self, textvariable=self.status).pack(anchor="w")
        self.timer = self.after(33, self.poll)

    def open_file(self):
        path = filedialog.askopenfilename(title="Open recording")
        if path:
            self.play(path, "Recording")

    def usb(self):
        device = simpledialog.askinteger("USB camera", "Device number", initialvalue=0, minvalue=0)
        if device is not None:
            self.play(device, "USB")

    def network(self):
        url = simpledialog.askstring("Network camera", "Camera stream URL (RTSP, HTTP or HTTPS)")
        if url:
            try:
                parts = urlsplit(url.strip())
                valid = parts.scheme in {"rtsp", "http", "https"} and parts.hostname
            except ValueError:
                valid = False
            if valid:
                self.play(url.strip(), "Network")
            else:
                self.status.set("Enter an RTSP, HTTP or HTTPS camera URL including its host.")

    def play(self, source, kind):
        self.stop()
        self.status.set("Opening source…")
        self.stop_event = threading.Event()
        threading.Thread(target=decode, args=(source, kind, self.stop_event, self.frames,
                                               self.messages), daemon=True).start()

    def stop(self):
        self.stop_event.set()
        self.frames = queue.Queue(maxsize=1)
        self.messages = queue.Queue()
        self.frame = self.photo = None
        self.screen.itemconfigure(self.picture, image="")
        self.received = self.sample_count = 0
        self.rate = 0.0
        self.sample_time = time.monotonic()
        self.telemetry.set("Preview 0 fps   •   Frames 0")
        self.status.set("Stopped")

    def metrics(self):
        height, width = self.frame.shape[:2] if self.frame is not None else (0, 0)
        return dict(preview_fps=round(self.rate, 1), received_frames=self.received,
                    width=width, height=height, queue_depth=self.frames.qsize())

    def poll(self):
        while not self.messages.empty():
            self.status.set(self.messages.get_nowait())
        if not self.frames.empty():
            # The decoder can replace a buffered frame between polling and retrieval.
            try:
                self.frame = self.frames.get_nowait()
                self.received += 1
            except queue.Empty:
                pass
            if self.frame is not None and self.winfo_viewable():
                h, w = self.frame.shape[:2]
                width, height = self.screen.winfo_width(), self.screen.winfo_height()
                scale = min(width / w, height / h, 1)
                preview = cv2.resize(self.frame, (max(1, int(w*scale)), max(1, int(h*scale))),
                                     interpolation=cv2.INTER_AREA)
                ok, data = cv2.imencode(".ppm", preview)
                if ok:
                    self.photo = tk.PhotoImage(data=data.tobytes(), format="PPM")
                    self.screen.coords(self.picture, width//2, height//2)
                    self.screen.itemconfigure(self.picture, image=self.photo)
        elapsed = time.monotonic() - self.sample_time
        if elapsed >= 1:
            self.rate = (self.received - self.sample_count) / elapsed
            self.sample_count = self.received
            self.sample_time = time.monotonic()
            stats = self.metrics()
            self.telemetry.set(f"Preview {self.rate:.1f} fps   •   Frames {self.received:,}   •   "
                               f"{stats['width']} × {stats['height']}   •   Queue {stats['queue_depth']}")
        self.timer = self.after(33, self.poll)

    def snapshot(self):
        if self.frame is None:
            self.status.set("Open a recording or camera before saving a snapshot.")
            return
        path = self.directory / f"{datetime.now():%Y%m%d-%H%M%S}-{uuid4().hex[:12]}.png"
        try:
            self.directory.mkdir(parents=True, exist_ok=True)
            ok, image = cv2.imencode(".png", self.frame)
            if not ok:
                raise OSError("Could not encode PNG")
            with path.open("xb") as stream:
                stream.write(image.tobytes())
        except (OSError, cv2.error) as err:
            self.status.set(f"Snapshot failed: {err}")
            return
        self.catalog_file(str(path))
        self.status.set(f"Snapshot saved: {path.name}")

    def close(self):
        self.after_cancel(self.timer)
        self.stop()
