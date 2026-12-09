@echo off
setlocal
pushd "%~dp0..\.." || exit /b 1
if not exist ".venv\Scripts\python.exe" (
  echo Falta el entorno .venv. Sigue la seccion Reproducir en Windows del README principal.
  popd
  pause
  exit /b 1
)
set "EFT_RUN="
set "PYTHONUTF8=1"
for /f "delims=" %%I in ('.venv\Scripts\python.exe -c "from uuid import uuid4; print(uuid4().hex)"') do set "EFT_RUN=%%I"
if not defined EFT_RUN (
  echo No se pudo iniciar Python. Revisa el entorno .venv del proyecto.
  popd
  pause
  exit /b 1
)
set "EFT_DEMO=.corepulse_agent\eft-demo-%EFT_RUN%"
set "COREPULSE_AI_ENV_FILE=%CD%\%EFT_DEMO%\demo.env"
set "LANGSMITH_TRACING=false"
set "LANGCHAIN_TRACING_V2=false"
set "GROQ_API_KEY="
set "LANGSMITH_API_KEY="
set "LANGCHAIN_API_KEY="
".venv\Scripts\python.exe" tools\corepulse_agent_cli.py --framework langgraph --provider mock --scenario examples\agent\scenario_incidente_multietapa.json --memory-db "%EFT_DEMO%\memoria.sqlite3" --output-dir "%EFT_DEMO%\informes" --trace-log "%EFT_DEMO%\trazas.jsonl" --evidence "%EFT_DEMO%\turnos.json"
set "EFT_STATUS=%ERRORLEVEL%"
echo.
if "%EFT_STATUS%"=="0" (
  echo Demostracion finalizada. Archivos en %EFT_DEMO%.
) else (
  echo La demostracion termino con codigo %EFT_STATUS%.
)
popd
pause
exit /b %EFT_STATUS%
