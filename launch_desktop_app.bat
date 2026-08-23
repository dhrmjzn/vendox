@echo off
title VendoX Native Desktop App
echo ======================================================================
echo           VENDOX - AI CIVIC SCENARIO & FAIR ALLOCATION PLATFORM
echo ======================================================================
echo.

cd /d "%~dp0backend"

echo [1/3] Ensuring VendoX Local Core is active...
curl -s -o nul -m 2 http://127.0.0.1:8000/health
if %errorlevel% equ 0 (
    echo       Already running on port 8000 - reusing it.
) else (
    start "VendoX Backend Core" /B "%~dp0.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
    echo       Waiting for backend to come up...
    for /l %%i in (1,1,30) do (
        curl -s -o nul -m 1 http://127.0.0.1:8000/health && goto backend_ready
        timeout /t 1 >nul
    )
    :backend_ready
)

echo [2/3] Ensuring Public Tunnel Supervisor is active...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0check_tunnel_running.ps1"
if %errorlevel% equ 0 (
    echo       Already running - reusing it.
) else (
    start "VendoX Tunnel Supervisor" /B "%~dp0.venv\Scripts\python.exe" "%~dp0tunnel_service.py"
)

echo [3/3] Launching VendoX in Dedicated Desktop App Window...
if exist "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" (
    start "" "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" --app="http://localhost:8000"
) else if exist "C:\Program Files\Google\Chrome\Application\chrome.exe" (
    start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" --app="http://localhost:8000"
) else (
    start http://localhost:8000
)

echo.
echo ======================================================================
echo  VendoX Application is Running!
echo  Local Desktop App: http://localhost:8000 (0ms Latency, Always Online)
echo  Public Mobile URL: Check LIVE_URL.txt
echo ======================================================================
echo.
