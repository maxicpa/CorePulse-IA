@echo off
setlocal
cd /d "%~dp0.."
echo ============================================================
echo CorePulse-IA Agent EP2 - Demo orquestada con LangGraph
echo ============================================================
python tools\corepulse_agent_cli.py --framework langgraph --provider mock --reset-memory --scenario examples\agent\scenario_incidente_multietapa.json
pause
