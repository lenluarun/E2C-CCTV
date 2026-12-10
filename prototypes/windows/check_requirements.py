"""Report unsatisfied desktop dependencies using the same Python paths as the app."""
import runpy
import sys
from importlib import metadata
from pathlib import Path

runpy.run_path("desktop.pyw")
from pip._vendor.packaging.requirements import Requirement

def check(path):
    missing = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("-r "):
            missing.extend(check(path.parent / line[3:].strip()))
            continue
        req = Requirement(line)
        try:
            version = metadata.version(req.name)
            if req.specifier.contains(version, prereleases=True):
                continue
        except metadata.PackageNotFoundError:
            pass
        missing.append(str(req))
    return missing

missing = check(Path("requirements-windows.txt"))
if missing:
    print("Packages to install: " + ", ".join(missing))
    sys.exit(2)
import main, webview
