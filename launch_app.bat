@echo off
title VendoX App & Live Deploy
echo ======================================================================
echo           VENDOX - AI CIVIC SCENARIO & FAIR ALLOCATION PLATFORM
echo ======================================================================
echo.
echo This launcher starts the backend and opens the local app. For a public
echo URL, use launch_desktop_app.bat instead, which starts the tunnel
echo supervisor and writes the current live address to LIVE_URL.txt (a tunnel
echo URL is assigned fresh on each connect and cannot be hardcoded here).
echo.

cd /d "%~dp0backend"

echo [1/2] Starting VendoX Backend Core...
start "VendoX Backend" /B "%~dp0.venv\Scripts\python.exe" -m uvicorn app.main:app --host 0.0.0.0 --port 8000

timeout /t 2 >nul

echo [2/2] Opening App in Browser...
start http://localhost:8000

echo.
echo ======================================================================
echo  VendoX is running!
echo  Local URL:  http://localhost:8000
echo  Demo Sign-ins: Committee (committee / demo1234) | Vendor (v-101 / demo1234)
echo ======================================================================
echo.
pause
