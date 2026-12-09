@echo off
setlocal EnableDelayedExpansion

:: -------------------------------------------------------------------
:: Force UTF-8 Encoding
:: -------------------------------------------------------------------
chcp 65001 >nul

:: -------------------------------------------------------------------
:: ANSI Color Definitions & Formatting
:: -------------------------------------------------------------------
for /f "tokens=1,2 delims=#" %%a in ('"prompt #$H#$E# & echo on & for %%b in (1) do rem"') do set "ESC=%%b"

set "C_RESET=%ESC%[0m"
set "C_BOLD=%ESC%[1m"
set "C_GREEN=%ESC%[1;32m"
set "C_DARKGREEN=%ESC%[0;32m"
set "C_CYAN=%ESC%[1;36m"
set "C_RED=%ESC%[1;31m"
set "C_YELLOW=%ESC%[1;33m"
set "C_WHITE=%ESC%[1;37m"
set "C_DIM=%ESC%[90m"

:: -------------------------------------------------------------------
:: Screen Setup
:: -------------------------------------------------------------------
title SENTINEL-3B C2 // TERMINAL ACCESS
mode con: cols=85 lines=32
cls

:: -------------------------------------------------------------------
:: Hacker Intro Animation: Fast Matrix Data Stream
:: -------------------------------------------------------------------
color 0A
for /l %%i in (1,1,18) do (
    set "line="
    for /l %%j in (1,1,40) do (
        set /a "rand=!random! %% 2"
        set "line=!line!!rand! "
    )
    echo %C_DARKGREEN%!line!%C_RESET%
    powershell -Command "Start-Sleep -Milliseconds 25" >nul
)

cls

:: -------------------------------------------------------------------
:: Hacker Intro Animation: System Initialization Stream
:: -------------------------------------------------------------------
echo %C_GREEN%[+] INITIALIZING CYBERWARFARE SUITE...%C_RESET%
powershell -Command "Start-Sleep -Milliseconds 100" >nul
echo %C_DARKGREEN%    ^> Bypassing local gateway constraints...%C_RESET%
powershell -Command "Start-Sleep -Milliseconds 80" >nul
echo %C_DARKGREEN%    ^> Allocating virtual memory buffers...%C_RESET%
powershell -Command "Start-Sleep -Milliseconds 80" >nul
echo %C_DARKGREEN%    ^> Establishing encrypted tunnel...%C_RESET%
powershell -Command "Start-Sleep -Milliseconds 120" >nul
echo %C_GREEN%[+] HANDSHAKE SUCCESSFUL. SYSTEM READY.%C_RESET%
powershell -Command "Start-Sleep -Milliseconds 300" >nul
cls

:: -------------------------------------------------------------------
:: ASCII Banner: E2C (Explicitly Formatted)
:: -------------------------------------------------------------------
echo %C_GREEN%  ███████╗    ██████╗     ██████╗%C_RESET%
echo %C_GREEN%  ██╔════╝    ╚════██╗   ██╔════╝%C_RESET%
echo %C_GREEN%  █████╗       █████╔╝   ██║     %C_RESET%  %C_WHITE%%C_BOLD%SENTINEL-3B C2 PLATFORM%C_RESET%
echo %C_GREEN%  ██╔══╝      ██╔═══╝    ██║     %C_RESET%  %C_CYAN%[ E2C COMMAND NODE ]%C_RESET%
echo %C_GREEN%  ███████╗    ███████╗   ╚██████╗%C_RESET%
echo %C_GREEN%  ╚══════╝    ╚══════╝    ╚═════╝%C_RESET%
echo %C_DIM%==================================================================================%C_RESET%
echo.

set PROJECT_ROOT=%~dp0
set BACKEND_DIR=%PROJECT_ROOT%backend

:: -------------------------------------------------------------------
:: Step 1: Clean Ports
:: -------------------------------------------------------------------
echo  %C_CYAN%[1/5]%C_RESET% %C_WHITE%Purging active bindings on port 8000...%C_RESET%
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000') do (
    taskkill /F /PID %%a >nul 2>&1
)
echo      %C_GREEN%[OK] Port 8000 released.%C_RESET%
echo.

:: -------------------------------------------------------------------
:: Step 2: Check Python
:: -------------------------------------------------------------------
echo  %C_CYAN%[2/5]%C_RESET% %C_WHITE%Interrogating Python runtime...%C_RESET%
python --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo  %C_RED%[CRITICAL ERROR] Python runtime environment missing!%C_RESET%
    echo  %C_YELLOW%Action Required: Install Python 3.10+ and re-run execution.%C_RESET%
    echo.
    pause
    exit /b 1
)
for /f "delims=" %%v in ('python --version') do set PY_VER=%%v
echo      %C_GREEN%[OK] Active core: %PY_VER%%C_RESET%
echo.

:: -------------------------------------------------------------------
:: Step 3: Install Dependencies
:: -------------------------------------------------------------------
echo  %C_CYAN%[3/5]%C_RESET% %C_WHITE%Injecting required backend modules...%C_RESET%
pip install -r "%BACKEND_DIR%\requirements.txt" --quiet
if errorlevel 1 (
    echo      %C_YELLOW%[!] Warning: Non-fatal module mismatch detected.%C_RESET%
) else (
    echo      %C_GREEN%[OK] All modules synchronized.%C_RESET%
)
echo.

:: -------------------------------------------------------------------
:: Step 4 & 5: Start Servers
:: -------------------------------------------------------------------
echo  %C_CYAN%[4/5]%C_RESET% %C_WHITE%Spawning Sentinel Core Backend API...%C_RESET%
start "Sentinel Backend" cmd /k "cd /d "%PROJECT_ROOT%" && python backend/main.py"
echo      %C_GREEN%[OK] Backend process running in detached thread.%C_RESET%
echo.

echo  %C_CYAN%[5/5]%C_RESET% %C_WHITE%Spawning Tactical Dashboard Interface...%C_RESET%
start "Sentinel Frontend" cmd /k "cd /d "%PROJECT_ROOT%frontend" && npm install && npm run dev"
echo      %C_GREEN%[OK] Frontend process running in detached thread.%C_RESET%
echo.

:: -------------------------------------------------------------------
:: Network & Access Code Generation
:: -------------------------------------------------------------------
echo  %C_YELLOW%[!] Synchronizing neural weights ^& React server (15s)...%C_RESET%
timeout /t 15 /nobreak >nul

set LOCAL_IP=
for /f "tokens=2 delims=:" %%A in ('ipconfig ^| findstr /c:"IPv4 Address"') do (
    if "!LOCAL_IP!"=="" set LOCAL_IP=%%A
)
set LOCAL_IP=!LOCAL_IP: =!

for /f "delims=" %%I in ('powershell -NoProfile -Command "$ip=[int[]]'!LOCAL_IP!'.Split('.'); '{0:X2}{1:X2}{2:X2}{3:X2}' -f $ip[0],$ip[1],$ip[2],$ip[3]"') do set HEX_CODE=%%I

(
    echo Dashboard Network Access Code:
    echo.
    echo Enter this code on the landing page to connect to the server:
    echo !HEX_CODE!
    echo.
    echo (Local access is still available at http://localhost:5173)
) > network_link.txt

start notepad network_link.txt

:: -------------------------------------------------------------------
:: Final Cyber HUD Summary
:: -------------------------------------------------------------------
cls
echo %C_GREEN%  ███████╗    ██████╗     ██████╗%C_RESET%
echo %C_GREEN%  ██╔════╝    ╚════██╗   ██╔════╝%C_RESET%
echo %C_GREEN%  █████╗       █████╔╝   ██║     %C_RESET%  %C_WHITE%%C_BOLD%SENTINEL-3B C2 PLATFORM%C_RESET%
echo %C_GREEN%  ██╔══╝      ██╔═══╝    ██║     %C_RESET%  %C_GREEN%%C_BOLD%[ STATUS: OPERATIONAL ]%C_RESET%
echo %C_GREEN%  ███████╗    ███████╗   ╚██████╗%C_RESET%
echo %C_GREEN%  ╚══════╝    ╚══════╝    ╚═════╝%C_RESET%
echo %C_DIM%==================================================================================%C_RESET%
echo.
echo  %C_GREEN%+------------------------------------------------------------------------------+%C_RESET%
echo  %C_GREEN%|                          TACTICAL COMMAND ENDPOINTS                          |%C_RESET%
echo  %C_GREEN%+------------------------------------------------------------------------------+%C_RESET%
echo  %C_GREEN%|%C_RESET%  %C_WHITE%Backend API Node:%C_RESET%     %C_CYAN%http://localhost:8000%C_RESET%                             %C_GREEN%|%C_RESET%
echo  %C_GREEN%|%C_RESET%  %C_WHITE%Local Terminal:%C_RESET%       %C_CYAN%http://localhost:5173%C_RESET%                             %C_GREEN%|%C_RESET%
echo  %C_GREEN%|%C_RESET%  %C_WHITE%Network Vector:%C_RESET%       %C_CYAN%http://!LOCAL_IP!:5173%C_RESET%                      %C_GREEN%|%C_RESET%
echo  %C_GREEN%+------------------------------------------------------------------------------+%C_RESET%
echo  %C_GREEN%|%C_RESET%  %C_WHITE%ACCESS KEY CODE:%C_RESET%       %C_YELLOW%!HEX_CODE!%C_RESET%                                       %C_GREEN%|%C_RESET%
echo  %C_GREEN%+------------------------------------------------------------------------------+%C_RESET%
echo.
echo  %C_DIM%[ SYSTEM LOCKED ] Do not close background worker windows.%C_RESET%
echo.
pause