@echo off
setlocal
cd /d "%~dp0.."
python -m pip install -r requirements.txt
python tools\preparar_memoria_semantica.py
pause
