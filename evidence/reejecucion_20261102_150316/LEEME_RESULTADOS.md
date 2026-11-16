# Reejecución CorePulse-IA · EP1 y EP2

Fecha: 2 de noviembre de 2026, America/Santiago.

Proyecto ejecutado: `C:\Users\maxim\Documents\Proyectos\CorePulse-IA_EP1             INGENIERÍA DE SOLUCIONES CON INTELIGENCIA ARTIFICIAL`.
Python: 3.12.10. Se usó el ejecutable Python instalado, porque el lanzador `py -3.12` no detectaba la instalación desde esta sesión.

## Resultado final

- 12 de 12 ejecuciones terminaron con código 0.
- Pytest: **46 passed** (44 pruebas anteriores y 2 regresiones nuevas).
- Self-check EP1 y EP2: PASS.
- EP1 mock CPU: PASS; las siete rutas se verifican además en el self-check EP1.
- EP1 Groq real CPU y N/A: PASS.
- EP2 nativo mock, escenarios multietapa y N/A: PASS.
- EP2 LangGraph mock, escenarios multietapa y N/A: PASS.
- EP2 LangGraph Groq real, escenarios multietapa y N/A: PASS.
- 12 turnos del agente válidos; herramientas sin errores; memorias SQLite íntegras y legibles desde otro proceso.
- Escalamiento `high` / `escalar_y_diagnosticar`, recuperación de memoria e informes comprobados.
- Sensor ausente conserva `N/A` y activa `verification_required` / `verificar_sensor_antes_de_concluir`.

## Corrección aplicada

La primera ejecución del self-check EP2 falló con WinError 32 al limpiar su directorio temporal: el contexto de sqlite3 confirma o revierte transacciones, pero no cierra conexiones. Se corrigió `LongTermMemory._connect` para cerrar la conexión en `finally`, preservando commit/rollback. Se añadieron pruebas del cierre en operaciones normales y ante errores.

Código modificado:

- `core/corepulse_ai/agent/memory.py`
- `tests/corepulse_ai/test_agent_memory_ep2.py`

## Evidencias

- `execution_results.json`: comandos exactos, duración, códigos de salida y logs.
- `pytest_final_console.txt` y `pytest_final.xml`: suite final.
- `self_check_ep1_final.json` y `self_check_ep2_final.json`: comprobaciones finales.
- `ep1_groq_cpu.json` y `ep1_groq_na.json`: salidas reales EP1.
- `ep2_langgraph_groq_multietapa.json` y `ep2_langgraph_groq_na.json`: salidas reales EP2.
- Carpetas de escenario: SQLite, export JSON de memoria e informes Markdown.
- `verificacion_evidencias.json`: comprobación de escenarios, memoria, herramientas, informes y REAL_OR_NA.
- `anteriores/`: respaldo de código y evidencias previas. Los logs iniciales conservan el fallo corregido; el resultado vigente está en archivos con sufijo `final`.
- `MANIFEST_SHA256.txt`: integridad de archivos de esta reejecución.

## Repetir las comprobaciones

Desde la carpeta del proyecto:

```powershell
python -m pytest -q
python tools\isy0101_self_check.py
python tools\isy0101_ep2_self_check.py
```

No se realizaron commits ni push a GitHub. Las pruebas usan escenarios JSON de ejemplo; no prueban sensores físicos ni la interfaz gráfica del programa principal CorePulse.
