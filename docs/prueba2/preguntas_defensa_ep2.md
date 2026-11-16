# Preguntas probables de defensa EP2

**¿Por qué LangGraph?**  
Porque modela flujos de agentes como grafos de estado y está orientado a agentes stateful/long-running. Nos permite hacer explícita la orquestación y mantener el núcleo desacoplado.

**¿Qué parte decide el LLM y qué parte decide Python?**  
El LLM interpreta. Python controla telemetría, routing, herramientas, memoria persistente, prioridad, escritura permitida y validator.

**¿Cómo demuestran memoria de largo plazo?**  
SQLite persiste la solicitud y resúmenes por `session_id`. Una ejecución nueva incorpora antecedentes acotados al contexto del LLM aunque la memoria corta esté vacía; la demo recupera LAB-VALPO-17 sin que la nueva consulta lo repita.

**¿Qué cambia ante una condición cambiante?**  
El planner recalcula prioridad. Por ejemplo, al pasar a 96 °C agrega un paso de escalamiento. Con temperatura N/A agrega verificación y no concluye sobrecalentamiento.

**¿Dónde están las herramientas de consulta, escritura y razonamiento?**  
En `core/corepulse_ai/agent/tools.py` y se registran en `tool_trace`.

**¿Por qué no dejan que el LLM escriba cualquier archivo?**  
Para mantener control y seguridad. Solo `CaseReportWriterTool` puede escribir dentro del directorio definido por la aplicación.

**¿Qué limita la autonomía?**  
No ejecutamos acciones sensibles del sistema. La autonomía se restringe a consulta, planificación, interpretación, registro y escalamiento lógico.

**¿Qué evidencia que es reproducible?**  
Escenarios JSON, 58 pruebas, self-check, GitHub Actions, trazas y salidas de evidencia.


**¿Por qué el JSON es largo?**  
Conserva plan, fuentes, memoria, herramientas, respuestas y validaciones de todos los turnos. El resumen de consola y la presentación PowerPoint permiten exponerlo sin leer la traza completa. La pauta no fija un máximo para el JSON; el límite de cinco páginas es del informe.

**¿Por qué ahora la recuperación es semántica?**
MiniLM transforma textos en vectores reales. Comparamos su similitud coseno después de filtrar la sesión. El caso térmico se recupera con una paráfrasis que no comparte tokens; el script 12 registra puntuación, dimensión y contexto recibido por el agente.

**¿Qué significa escalabilidad en este prototipo?**
Las herramientas y proveedores tienen contratos compartidos y las etapas están desacopladas. Se pueden ampliar sin copiar el agente. SQLite y la búsqueda lineal por sesión son adecuados al laboratorio; no afirmamos capacidad distribuida ni carga masiva que no medimos.

**¿Qué se debe preparar sin internet el día de la demo?**
El modelo local debe estar descargado. `preparar_memoria_semantica.py --offline` comprueba su caché. Groq sí necesita conexión; mock permite repetir el flujo identificándolo como simulado.
