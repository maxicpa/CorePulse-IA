@echo off
setlocal
cd /d "%~dp0.."
echo ============================================================
echo CorePulse-IA - EP2 - Pruebas y self-check
echo ============================================================
python -m pytest -q
if errorlevel 1 exit /b 1
python tools\isy0101_ep2_self_check.py
exit /b %errorlevel%
