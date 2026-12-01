@echo off
setlocal
cd /d "%~dp0.."
echo ============================================================
echo CorePulse-IA Agent EP2 - Demo LangGraph + Groq real
echo ============================================================
if "%GROQ_API_KEY%"=="" (
  echo [INFO] Define GROQ_API_KEY en esta sesion de PowerShell o usa la configuracion persistente de CorePulse.
)
python tools\corepulse_agent_cli.py --framework langgraph --provider groq --reset-memory --scenario examples\agent\scenario_incidente_multietapa.json --evidence evidence\ep2\demo_agente_groq.json
pause
