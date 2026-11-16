# Herramientas del agente

La EP2 exige integrar herramientas de **consulta, escritura y razonamiento**.

| Herramienta | Tipo | Función |
|---|---|---|
| `consult_telemetry` | Consulta | Normaliza telemetría y aplica `REAL_OR_NA`. |
| `consult_knowledge` | Consulta | Ejecuta RAG interno/externo y devuelve fuentes + trace. |
| `reason_conditions` | Razonamiento | Evalúa prioridad y genera una decisión auditable. |
| `request_verification` | Razonamiento/Control | Evita afirmar estado térmico si falta una medición crítica. |
| `escalate_case` | Razonamiento/Control | Escala un caso cuando la condición cambia a prioridad alta. |
| `write_case_report` | Escritura | Genera un registro Markdown con datos, interpretación y validación. |
| `memory_recall` | Contexto | Recupera memoria corta/larga de la sesión. |
| `memory_persist` | Contexto/Escritura | Persiste un resumen seguro en SQLite. |

Toda ejecución genera `tool_trace`, permitiendo revisar qué herramienta se usó, con qué resultado y en qué orden.
