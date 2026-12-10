"""Pack the Windows launcher, dashboard, runtime files and bundled detectors."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[2]
FILES = (
    "Sentinel.exe", "desktop.pyw", "Setup-Windows.cmd", "Install-Requirements.ps1",
    "check_requirements.py", "requirements-windows.txt", "WINDOWS.md", "README.md",
    "backend/*.py", "backend/requirements.txt", "docs/*.md", "models/yolov8[nsm].pt",
    "public/*.html", "public/assets/logo.png", "public/assets/brand/*", "windows-ui/**/*",
)


def build():
    output = ROOT / "Sentinel-Windows-x64.zip"
    temporary = output.with_suffix(".zip.tmp")
    with ZipFile(temporary, "w", compression=ZIP_DEFLATED, compresslevel=4) as archive:
        for pattern in FILES:
            paths = sorted(path for path in ROOT.glob(pattern) if path.is_file())
            if not paths:
                raise FileNotFoundError(pattern)
            for path in paths:
                archive.write(path, path.relative_to(ROOT))
    with ZipFile(temporary) as archive:
        if archive.testzip():
            raise ValueError("Portable ZIP failed verification")
    temporary.replace(output)


if __name__ == "__main__":
    build()
