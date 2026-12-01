@echo off
setlocal
cd /d "%~dp0.."
echo PRIMER PROCESO: guardar antecedente del caso
python tools\corepulse_agent_cli.py --provider mock --scenario examples\agent\scenario_memoria_inicio.json --memory-db .corepulse_agent\defensa_memoria.sqlite3 --reset-memory
if errorlevel 1 goto fin
echo SEGUNDO PROCESO: recuperar memoria persistente
python tools\corepulse_agent_cli.py --provider mock --scenario examples\agent\scenario_memoria_retomar.json --memory-db .corepulse_agent\defensa_memoria.sqlite3
:fin
pause
