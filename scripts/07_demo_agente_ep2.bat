@echo off
setlocal
cd /d "%~dp0.."
echo ============================================================
echo CorePulse-IA Agent EP2 - Demo reproducible (mock)
echo ============================================================
python tools\corepulse_agent_cli.py --framework native --provider mock --reset-memory --scenario examples\agent\scenario_incidente_multietapa.json
pause
