# Validación técnica EP2

Validación ejecutada sobre la versión empaquetada:

- **Pytest:** 44 passed.
- **Self-check EP2:** PASS.
- **Agente multietapa:** 3 turnos válidos.
- **Memoria corta:** recuperada en el segundo turno.
- **Memoria larga:** SQLite recupera el resumen previo.
- **Plan adaptativo:** 96 °C produce prioridad `high`.
- **Condición N/A:** produce `verification_required`, conserva `N/A`.
- **Tools:** consulta de telemetría, RAG, razonamiento y escritura presentes en `tool_trace`.
- **Escritura:** genera registro Markdown dentro del directorio configurado.
- **EP1:** pipeline LLM+RAG y validator se conservan.

La ejecución de LangGraph requiere instalar `requirements.txt`; el workflow de GitHub Actions contiene un smoke test específico del grafo.
