"""Manage the optional reference analytics stack in an app-owned environment."""
from collections import deque
import json
import re
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "requirements.txt"
if not getattr(sys, "frozen", False):
    MANIFEST = ROOT.parent / "backend" / "requirements.txt"
install_lock = threading.Lock()


log_lines = deque(maxlen=500)
log_lock = threading.Lock()


def append_log(line):
    # Package indexes can contain private paths, credentials and signed queries.
    line = re.sub(r"(?i)(?:https?|ftp)://[^\s]+", "[package URL]", line)
    with log_lock:
        log_lines.append(line[:4096])


def progress():
    with log_lock:
        return {"running": install_lock.locked(), "lines": list(log_lines)}


def run(args, stage=None):
    if stage is None:
        return subprocess.check_output(args, text=True, errors="replace",
                                       creationflags=subprocess.CREATE_NO_WINDOW)
    append_log(stage)
    with subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, errors="replace", creationflags=subprocess.CREATE_NO_WINDOW,
                          env={**os.environ, "PYTHONUNBUFFERED": "1"}) as process:
        for line in process.stdout:
            if line.strip():
                append_log(line.rstrip())
        if process.wait():
            raise RuntimeError(f"{stage} failed (exit {process.returncode}). See installation log.")


def interpreter(directory):
    return directory / "analytics-runtime" / "Scripts" / "python.exe"


def status(directory):
    python = interpreter(directory)
    specs = MANIFEST.read_text().splitlines()
    versions = {}
    if python.exists():
        versions = json.loads(run([str(python), "-c",
            "import importlib.metadata as m,json; print(json.dumps({d.metadata['Name'].lower():d.version for d in m.distributions()}))"]))
    from packaging.requirements import Requirement
    rows = []
    for spec in specs:
        req = Requirement(spec)
        version = versions.get(req.name.lower())
        rows.append(f"{spec} — " + (version if version and version in req.specifier else "missing or incompatible"))
    return rows


def install(directory):
    if not install_lock.acquire(blocking=False):
        raise ValueError("Installation already running.")
    with log_lock:
        log_lines.clear()
    append_log("Starting requirements installation.")
    try:
        python = interpreter(directory)
        if not python.exists():
            installed = Path(os.environ["LOCALAPPDATA"]) / "Programs/Python/Python311/python.exe"
            launcher = shutil.which("py")
            if installed.is_file():
                command = [str(installed)]
            elif launcher and subprocess.run([launcher, "-3.11", "--version"], capture_output=True,
                                             creationflags=subprocess.CREATE_NO_WINDOW).returncode == 0:
                command = [launcher, "-3.11"]
            else:
                winget = shutil.which("winget")
                if not winget:
                    raise ValueError("Install Python 3.11 or Windows App Installer, then retry.")
                run([winget, "install", "--id", "Python.Python.3.11", "--exact", "--scope", "user",
                     "--source", "winget", "--silent", "--accept-package-agreements",
                     "--accept-source-agreements", "--disable-interactivity"], "Install Python 3.11")
                if not installed.is_file():
                    raise ValueError("Python 3.11 was not found after installation. Restart E2C and retry.")
                command = [str(installed)]
            run([*command, "-m", "venv", str(python.parents[1])], "Create analytics environment")
        run([str(python), "-m", "pip", "install", "--disable-pip-version-check", "--progress-bar", "off", "-r", str(MANIFEST)], "Install Python packages")
        run([str(python), "-m", "pip", "check"], "Check installed dependencies")
        rows = status(directory)
        append_log("Requirements installation complete.")
        return rows
    except Exception as error:
        append_log(str(error))
        raise
    finally:
        install_lock.release()
