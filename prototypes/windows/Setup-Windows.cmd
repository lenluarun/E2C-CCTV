@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Install-Requirements.ps1" -Launch
exit /b %errorlevel%
