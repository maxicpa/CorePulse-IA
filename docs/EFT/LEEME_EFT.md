# Evaluación Final Transversal · CorePulse IA

## Qué se entrega

- **Informe_EFT_CorePulse_IA.pdf**. El caso CETECOM y el cierre técnico están documentados. Antes de enviar, cada integrante completa su reflexión en la página 9, guarda el PDF y comprueba que el texto quedó registrado.
- **CorePulse_IA_EFT.ipynb**. En Colab, usa Archivo → Subir notebook y selecciona este archivo. En Jupyter, ábrelo con un kernel Python 3.12. Ejecuta las secciones 1 a 5 en orden. El código, los escenarios, las fuentes y las pruebas están incluidos. [Ayuda oficial de Colab](https://research.google.com/colaboratory/faq.html?hl=en). La primera preparación requiere conexión para instalar dependencias y descargar MiniLM. La demostración con el proveedor simulado funciona sin clave de API.
- Sube el PDF y el notebook a AVA y envía la copia al correo docente, según la pauta. Usa **Presentacion_EFT_CorePulse_IA.pptx** como apoyo de la defensa individual.

## Caso de referencia

Soporte de salas y laboratorios CETECOM en Duoc UC Valparaíso. La demo utiliza telemetría sintética. [Ficha del servicio](https://www2.duoc.cl/sites/default/files/salas_y_laboratorios_v2.pdf#page=1).

## Ensayo desde la carpeta principal

Abre la presentación en PowerPoint y **ABRIR_DASHBOARD.cmd** en el navegador. En la carpeta EFT, abre **DEMO_EFT.cmd**. Si prefieres reproducir el comando, ejecútalo desde PowerShell en la raíz del proyecto. Ambos usan el entorno de Python preparado según el README principal.

```powershell
$demo = Join-Path .corepulse_agent ("eft-demo-" + (Get-Date -Format 'yyyyMMdd-HHmmss'))
.\.venv\Scripts\python.exe tools/corepulse_agent_cli.py --framework langgraph --provider mock --scenario examples/agent/scenario_incidente_multietapa.json --memory-db "$demo/memoria.sqlite3" --output-dir "$demo/informes" --trace-log "$demo/trazas.jsonl" --evidence "$demo/turnos.json"
```

Espera tres turnos con validación correcta. El primero continúa el monitoreo. El segundo sube a prioridad alta y escala. El tercero recupera antecedentes y escribe el informe. Puedes usar la sección 3 del notebook para mostrar la misma ejecución.

| Tiempo | Acción |
| --- | --- |
| 0:00–1:35 | Láminas 1–3. Presenta el caso CETECOM, la necesidad de soporte y el ejemplo de temperatura N/A. |
| 1:35–2:15 | Lámina 4. Muestra la telemetría del turno 2 y distingue las fuentes internas de las externas. |
| 2:15–3:00 | Lámina 5. Explica qué hacen LangGraph, las reglas de Python, el LLM, el validador y SQLite. |
| 3:00–4:20 | Lámina 6. Pasa a la demo y muestra el escalamiento del turno 2 y el informe del turno 3. |
| 4:20–5:30 | Lámina 7. En el dashboard, usa **Perfil → Base** y alterna campañas. La precisión pasa de 40/48 a 48/48 y la consistencia queda en 168/168. |
| 5:30–6:25 | Lámina 8. En **Perfil → Salida inválida**, abre un turno y muestra **llm.validate** y **write_case_report**. |
| 6:25–7:10 | Lámina 9. Vuelve al PowerPoint. Compara los 68,7 y 190,3 ms de latencia mediana y los 117,2 ms de CPU en ambos casos. |
| 7:10–8:20 | Lámina 10. Explica qué mejora priorizarías, cómo la medirías y qué controles pedirías para un piloto. |
| 8:20–9:00 | Lámina 11. Cierra con continuidad, precisión y bloqueo de salidas inválidas. |

El encargo pesa 20 % y la defensa individual 80 % dentro de la EFT. La defensa dura un máximo de 10 minutos. Ensaya la exposición en unos 9:00 para dejar margen a las preguntas. Abre la consola y el navegador antes de exponer.

## Comprobación rápida antes de exponer

1. **Agente.** Abre **DEMO_EFT.cmd**. Debes ver prioridad **normal → alta → media**, memoria recuperada en los turnos 2 y 3, la ruta del informe en el turno 3 y **3/3 turnos con validación correcta**.
2. **Dashboard.** Abre **ABRIR_DASHBOARD.cmd** en la raíz. Selecciona **Perfil → Base**, con todos los escenarios y resultados. Cambia la campaña **Antes** a **Después de la corrección**. La precisión debe subir de **40/48 a 48/48**, con **168/168** pares consistentes en ambas.
3. **Traza.** En la campaña final, selecciona **Perfil → Salida inválida**. Abre un turno de la tabla y verifica el rechazo en **llm.validate** y el bloqueo en **write_case_report**.
4. **Prueba completa.** Si necesitas mostrar la reproducción, ejecuta el notebook hasta la sección 5. Debes ver **70 pruebas aprobadas** y **72/72 resultados esperados**. La campaña incluye los fallos inducidos. Los milisegundos pueden variar por equipo.

## Verificación del EFT

En el entorno local se obtuvieron 70 pruebas aprobadas, 3/3 turnos válidos en la demo y 72/72 resultados esperados en la campaña de verificación. **evidencia/metrics.json** se puede cargar en el dashboard y **evidencia/traces.jsonl** contiene la traza de esa corrida. Los tiempos de esa ejecución varían respecto de la campaña histórica usada para la comparación antes/después.

El anexo del informe incluye 12 bloques con 1, 2 y 4 procesos simultáneos. Los 1.728 turnos coincidieron con el resultado esperado. **evidencia/resumen_carga.json** muestra las 12 mediciones y la metodología. Se midieron campañas locales con memoria aislada y generación simulada.

## Dónde se comprueba cada parte de la rúbrica

| Indicadores | Busca esta evidencia |
| --- | --- |
| IE1–IE4. Prompt, RAG, arquitectura y decisiones | Informe pp. 3–4 y fundamento del equipo en p. 8. Notebook, huella del prompt y fuentes S# del segundo turno. |
| IE5–IE8. Herramientas, memoria, planificación y orquestación | Informe p. 5, salida de DEMO_EFT.cmd y pruebas de continuidad después de reiniciar. |
| IE9–IE10. Métricas y análisis de registros | Informe p. 6 y dashboard. Muestra 40/48 frente a 48/48 y selecciona una traza del perfil Salida inválida. |
| IE11–IE12. Seguridad y mejoras | Informe p. 7. Muestra el bloqueo del informe y explica qué experimento elegiría el equipo. |
| IE13–IE15. Evidencia, lenguaje técnico y respuestas | Defensa individual. Sustenta cada respuesta con un turno, una prueba o una métrica y explica su alcance. |

## Preguntas para practicar

- ¿Qué fuente decide los valores de sensores y qué autoridad tiene el texto del usuario?
- ¿Qué aporta la campaña mock y qué demuestra la prueba histórica de Groq? Revisa el informe p. 5 y los JSON de EP2 citados allí.
- ¿Por qué el turno 1 es normal, el turno 2 es alto y el turno 3 queda en medio? ¿Qué dato permite cada cambio?
- ¿Cómo muestras que la memoria sobrevive a un reinicio? ¿Cómo distingues memoria de sesión y RAG?
- ¿Por qué 168/168 pares consistentes es compatible con 40/48 aciertos?
- ¿Qué se preserva si la salida del proveedor es inválida? ¿Qué archivos requerirían permisos en un piloto?
- ¿Cómo medirías la mejora elegida y qué resultado te haría descartarla?

En el dashboard, **Rep./turno** indica el número de repetición y el turno dentro de ella. En una traza, la posición de la barra indica cuándo comenzó la etapa y su longitud representa su duración. El nombre indentado muestra una etapa hija. Usa el caso de tres turnos para enseñar la diferencia.
