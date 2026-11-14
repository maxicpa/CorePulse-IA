@echo off
setlocal
cd /d "%~dp0.."
echo CorePulse-IA EP2 - Memoria semantica real entre procesos
python tools\demo_memoria_semantica_ep2.py
pause
