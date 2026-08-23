@echo off
title VendoX Native Desktop App
echo ======================================================================
echo           VENDOX - AI CIVIC SCENARIO & FAIR ALLOCATION PLATFORM
echo ======================================================================
echo.

cd /d "%~dp0backend"

echo [1/3] Ensuring VendoX Local Core is active...
start "VendoX Backend Core" /B "%~dp0.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000

echo [2/3] Ensuring Public Tunnel Supervisor is active...
start "VendoX Tunnel Supervisor" /B "%~dp0.venv\Scripts\python.exe" "%~dp0tunnel_service.py"

timeout /t 2 >nul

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
