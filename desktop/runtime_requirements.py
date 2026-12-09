"""Manage the optional reference analytics stack in an app-owned environment."""
import json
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


def run(args):
    result = subprocess.run(args, capture_output=True, text=True, errors="replace",
                            creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:
        details = (result.stderr or result.stdout).strip().splitlines()
        raise RuntimeError(f"{Path(args[0]).name} exited with {result.returncode}. " +
                           next((line for line in reversed(details) if line.startswith("ERROR:")),
                                details[-1] if details else "No diagnostic was returned."))
    return result.stdout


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
                     "--accept-source-agreements", "--disable-interactivity"])
                if not installed.is_file():
                    raise ValueError("Python 3.11 was not found after installation. Restart E2C and retry.")
                command = [str(installed)]
            run([*command, "-m", "venv", str(python.parents[1])])
        run([str(python), "-m", "pip", "install", "--disable-pip-version-check", "-r", str(MANIFEST)])
        run([str(python), "-m", "pip", "check"])
        return status(directory)
    finally:
        install_lock.release()
