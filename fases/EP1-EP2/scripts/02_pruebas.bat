@echo off
setlocal
cd /d "%~dp0.."
python -m pytest -q
python tools\isy0101_self_check.py
pause
