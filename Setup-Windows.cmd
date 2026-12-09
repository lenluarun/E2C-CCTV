@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.11 -m venv .venv || exit /b 1
)
where nvidia-smi >nul 2>&1
if not errorlevel 1 (
  ".venv\Scripts\python.exe" -m pip install --index-url https://download.pytorch.org/whl/cu128 torch==2.11.0 torchvision==0.26.0 || exit /b 1
)
".venv\Scripts\python.exe" -m pip install -r requirements-windows.txt || exit /b 1
start "" "%~dp0Sentinel.exe"
