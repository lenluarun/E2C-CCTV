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

REM 5. Launch React Frontend
echo [5/5] Launching Tactical Dashboard (React)...
start "Sentinel Frontend" cmd /k "cd /d "%PROJECT_ROOT%frontend" && npm install && npm run dev"

echo Please wait while AI models and React server are loaded...
timeout /t 15 /nobreak >nul

REM Get first Local IPv4 Address
set LOCAL_IP=
for /f "tokens=2 delims=:" %%A in ('ipconfig ^| findstr /c:"IPv4 Address"') do (
    if "!LOCAL_IP!"=="" set LOCAL_IP=%%A
)
REM Remove leading spaces
set LOCAL_IP=!LOCAL_IP: =!

REM Convert IP to 8-character Hex Code (e.g. 192.168.1.5 -> C0A80105)
for /f "delims=" %%I in ('powershell -NoProfile -Command "$ip=[int[]]'!LOCAL_IP!'.Split('.'); '{0:X2}{1:X2}{2:X2}{3:X2}' -f $ip[0],$ip[1],$ip[2],$ip[3]"') do set HEX_CODE=%%I

echo Dashboard Network Access Code: > network_link.txt
echo. >> network_link.txt
echo Enter this code on the landing page to connect to the server: >> network_link.txt
echo !HEX_CODE! >> network_link.txt
echo. >> network_link.txt
echo (Local access is still available at http://localhost:5173) >> network_link.txt
start notepad network_link.txt

echo.
echo ============================================================
echo   LAUNCH COMPLETE
echo ============================================================
echo   Backend: http://localhost:8000
echo   Frontend (Local): http://localhost:5173
echo   Frontend (Network): http://!LOCAL_IP!:5173
echo.
echo   Both backend and frontend are running in separate windows.
echo   Do not close those windows.
echo ============================================================
echo.
pause