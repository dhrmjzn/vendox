@echo off
title VendoX App & Live Deploy
echo ======================================================================
echo           VENDOX - AI CIVIC SCENARIO & FAIR ALLOCATION PLATFORM
echo ======================================================================
echo.

cd /d "%~dp0backend"

echo [1/3] Starting VendoX Backend Core...
start "VendoX Backend" /B "%~dp0.venv\Scripts\python.exe" -m uvicorn app.main:app --host 0.0.0.0 --port 8000

timeout /t 2 >nul

echo [2/3] Connecting Live Public Cloud Tunnel...
start "VendoX Live Tunnel" /B ssh -o StrictHostKeyChecking=no -o ServerAliveInterval=30 -R 80:127.0.0.1:8000 nokey@localhost.run

timeout /t 3 >nul

echo [3/3] Opening App in Browser / App Window...
start https://a2e4234c3e1aec.lhr.life

echo.
echo ======================================================================
echo  VendoX is running!
echo  Local URL:  http://localhost:8000
echo  Public URL: https://a2e4234c3e1aec.lhr.life
echo  Demo Sign-ins: Committee (committee / demo1234) | Vendor (v-101 / demo1234)
echo ======================================================================
echo.
pause
