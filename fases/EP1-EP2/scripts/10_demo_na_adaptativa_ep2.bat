@echo off
setlocal
cd /d "%~dp0.."
echo ============================================================
echo CorePulse-IA Agent EP2 - Demo condicion cambiante / N-A
echo ============================================================
python tools\corepulse_agent_cli.py --framework langgraph --provider mock --reset-memory --scenario examples\agent\scenario_sensor_na.json
pause
