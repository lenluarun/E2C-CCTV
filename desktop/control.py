import json
import queue
import shutil
import subprocess
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from models import benchmark, describe, pull_model
from updates import VERSION, download, latest


class ControlPanel(ttk.Frame):
    def __init__(self, parent, directory, metrics, close_app):
        super().__init__(parent, padding=14)
        self.metrics = metrics
        self.close_app = close_app
        self.path = directory / "preferences.json"
        try:
            prefs = json.loads(self.path.read_text(encoding="utf8"))
            if not isinstance(prefs, dict):
                prefs = {}
        except (OSError, ValueError):
            prefs = {}
        self.results = queue.Queue()
        self.active = set()
        self.provider = tk.StringVar(value=prefs.get("provider", "Ollama"))
        self.names = {"Ollama": "llama3.2:1b", "OpenAI": "gpt-4o-mini"}
        self.names.update({k: v for k, v in prefs.get("names", {}).items()
                           if k in self.names and isinstance(v, str)})
        self.model = tk.StringVar(value=self.names.get(self.provider.get(), ""))
        self.previous = self.provider.get()
        self.auto = tk.BooleanVar(value=prefs.get("updates", True))
        self.size = tk.StringVar(value=prefs.get("size", "640"))
        self.onnx = tk.StringVar(value=prefs.get("onnx", ""))
        self.status = tk.StringVar(value="Ready")
        settings = ttk.LabelFrame(self, text="Playback diagnostics model", padding=8)
        settings.pack(fill="x")
        row = ttk.Frame(settings)
        row.pack(fill="x")
        providers = ttk.Combobox(row, textvariable=self.provider, values=list(self.names),
                                 width=9, state="readonly")
        providers.pack(side="left")
        providers.bind("<<ComboboxSelected>>", self.switch)
        self.models = ttk.Combobox(row, textvariable=self.model, width=24)
        self.models.pack(side="left", padx=6)
        self.presets()
        ttk.Button(row, text="Save settings", command=self.save).pack(side="left")
        ttk.Button(row, text="Explain metrics", command=self.summary).pack(side="left")
        row = ttk.Frame(settings)
        row.pack(fill="x", pady=4)
        ttk.Button(row, text="Install Ollama runtime", command=self.install).pack(side="left")
        ttk.Button(row, text="Download local model", command=self.pull).pack(side="left")
        ttk.Label(settings, text="Cloud summaries send numeric health metrics to OpenAI.").pack(anchor="w")
        row = ttk.LabelFrame(self, text="Local YOLO / ONNX compatibility test", padding=8)
        row.pack(fill="x", pady=8)
        ttk.Button(row, text="Choose ONNX model…", command=self.choose).grid(row=0, column=0)
        ttk.Label(row, text="Input size").grid(row=0, column=1, padx=6)
        ttk.Combobox(row, values=["320","640","1280"], state="readonly",
                     textvariable=self.size, width=5).grid(row=0, column=2)
        ttk.Button(row, text="Test synthetic frame", command=self.test_model).grid(row=0, column=3)
        self.file_label = ttk.Label(row, text=Path(self.onnx.get()).name or "Choose a local model file")
        self.file_label.grid(row=1, column=0, columnspan=4, sticky="w")
        row = ttk.LabelFrame(self, text=f"Windows updates • version {VERSION}", padding=8)
        row.pack(fill="x")
        ttk.Checkbutton(row, text="Check at startup and daily", variable=self.auto,
                        command=self.save).pack(side="left")
        ttk.Button(row, text="Check now", command=self.check).pack(side="left")
        ttk.Label(self, textvariable=self.status, wraplength=640).pack(fill="x", pady=8)
        self.timer = self.after(150, self.poll)
        self.schedule = self.after(3000, self.scheduled_check)

    def presets(self):
        self.models.configure(values=(["llama3.2:1b", "gemma3:1b", "qwen2.5:3b"]
                                     if self.provider.get() == "Ollama" else ["gpt-4o-mini", "gpt-4.1-mini"]))

    def switch(self, event):
        self.names[self.previous] = self.model.get()
        self.previous = self.provider.get()
        self.model.set(self.names[self.previous])
        self.presets()

    def save(self):
        self.names[self.provider.get()] = self.model.get().strip()
        data = dict(names=self.names, provider=self.provider.get(), size=self.size.get(),
                    onnx=self.onnx.get(), updates=self.auto.get())
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data), encoding="utf8")
        tmp.replace(self.path)
        self.status.set("Settings saved.")

    def job(self, key, func, done=None, quiet=False):
        if key in self.active:
            return
        self.active.add(key)
        if not quiet:
            self.status.set(key + "…")
        def work():
            try:
                self.results.put((key, done, func(), None, quiet))
            except Exception as err:
                self.results.put((key, done, None, str(err), quiet))
        threading.Thread(target=work, daemon=True).start()

    def poll(self):
        while not self.results.empty():
            key, done, result, error, quiet = self.results.get_nowait()
            self.active.discard(key)
            if error:
                if not quiet:
                    self.status.set(key + " failed. " + error)
            elif done:
                done(result)
            else:
                self.status.set(result)
            if getattr(self, "closed", False):
                return
        self.timer = self.after(150, self.poll)

    def summary(self):
        provider, model, metrics = self.provider.get(), self.model.get(), self.metrics()
        self.job("Summarizing metrics", lambda: describe(provider, model, metrics))

    def choose(self):
        path = filedialog.askopenfilename(filetypes=[("ONNX weights", "*.onnx")])
        if path:
            self.onnx.set(path)
            self.file_label.configure(text=Path(path).name)
            self.save()

    def test_model(self):
        path, size = self.onnx.get(), int(self.size.get())
        if not Path(path).is_file():
            self.status.set("Choose a local ONNX model first.")
            return
        self.job("Testing model", lambda: benchmark(path, size))

    def pull(self):
        if self.provider.get() != "Ollama":
            self.status.set("Select Ollama to download a local model.")
            return
        name = self.model.get().strip()
        self.job("Downloading local model", lambda: pull_model(name))

    def install(self):
        winget = shutil.which("winget")
        if not winget:
            self.status.set("Install Windows App Installer (winget) to set up Ollama.")
            return
        def run():
            subprocess.run([winget, "install", "--id", "Ollama.Ollama", "--exact",
                            "--source", "winget"], check=True,
                           creationflags=subprocess.CREATE_NEW_CONSOLE)
            return "Ollama installer finished."
        self.job("Installing Ollama", run)

    def scheduled_check(self):
        if self.auto.get():
            self.check(quiet=True)
        self.schedule = self.after(86400000, self.scheduled_check)

    def check(self, quiet=False):
        def found(release):
            if not release:
                if not quiet:
                    self.status.set("No newer compatible release available.")
                return
            version, asset = release
            if messagebox.askyesno("E2C update available", f"Download and install E2C {version}?"):
                self.job("Downloading verified installer", lambda: download(asset), self.launch)
        self.job("Checking GitHub releases", latest, found, quiet)

    def launch(self, path):
        try:
            subprocess.Popen([str(path)])
        except OSError as err:
            self.status.set("Installer could not start. " + str(err))
            return
        self.close_app()

    def close(self):
        self.closed = True
        self.after_cancel(self.timer)
        self.after_cancel(self.schedule)
