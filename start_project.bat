@echo off
setlocal EnableDelayedExpansion

echo ============================================================
echo   SENTINEL-3B C2 PLATFORM LAUNCHER
echo ============================================================

set PROJECT_ROOT=%~dp0
set BACKEND_DIR=%PROJECT_ROOT%backend

REM 1. Clean up ports
echo [1/5] Cleaning up ports 8000...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000') do (
    taskkill /F /PID %%a >nul 2>&1
)

REM 2. Python Environment
echo [2/5] Checking Python environment...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Please install Python 3.10+
    pause
    exit /b 1
)

REM 3. Install Dependencies
echo [3/5] Installing dependencies...
pip install -r "%BACKEND_DIR%\requirements.txt" --quiet
if errorlevel 1 (
    echo [WARN] Some dependencies failed to install.
)

REM 4. Start Backend
echo [4/5] Starting Sentinel Backend...
start "Sentinel Backend" cmd /k "cd /d "%PROJECT_ROOT%" && python backend/main.py"

REM 5. Launch Frontend
echo [5/5] Launching Tactical Dashboard...
echo Please wait while AI models are loaded into memory...
timeout /t 20 /nobreak >nul
REM start "" "http://localhost:8000/integrated_frontend.html"
echo Dashboard available over network host address at /integrated_frontend.html

echo.
echo ============================================================
echo   LAUNCH COMPLETE
echo ============================================================
echo   Backend: http://localhost:8000
echo   Frontend: http://localhost:8000/integrated_frontend.html (Access via Network Host)
echo.
echo   The backend is running in a separate window.
echo   Do not close the "Sentinel Backend" window.
echo ============================================================
echo.
pause