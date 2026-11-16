# Elección de componentes (IE2 e IE9)

| Necesidad del caso | Elección y motivo | Alternativa considerada | Límite práctico |
|---|---|---|---|
| Encadenar herramientas y cambiar la revisión según datos | LangGraph StateGraph: nodos por etapa, estado compartido y ramas explícitas | Un único script secuencial; se conserva ejecutor nativo para contrastar comportamiento | El grafo local ejecuta un turno completo; no se implementó recuperación de un proceso interrumpido a mitad del turno |
| Continuar el mismo incidente después de reiniciar | SQLite: transacciones, índice por sesión y resúmenes con vectores persistentes | Memoria sólo en RAM perdería antecedentes al cerrar | Búsqueda local lineal; no se presenta como base distribuida |
| Recuperar expresiones con otras palabras | FastEmbed con MiniLM multilingüe: embeddings reales de 384 dimensiones en CPU | Coincidencia de palabras omite paráfrasis; un servicio externo añadiría una llamada y otra credencial | Descarga inicial de unos 220 MB y truncamiento a 128 tokens por entrada |
| Interpretar datos y fuentes en español | Groq mediante el SDK ya utilizado en EP1 | Mock para pruebas repetibles sin generación externa | Groq depende de red, credenciales y límites del proveedor |
| Priorizar y escribir de forma revisable | Reglas Python, REAL_OR_NA y validación antes del archivo Markdown | Delegar al LLM todos los permisos haría menos reproducible el recorrido | Umbrales internos del prototipo; acciones sobre el equipo quedan a cargo de una persona |
| Ampliar el agente sin duplicar la lógica | Etapas desacopladas, contratos ToolResult/AgentPlan, proveedores con la misma interfaz y sesiones aisladas | Copiar un agente distinto por cada caso o proveedor | Escalabilidad funcional y compatibilidad probadas; no se midió carga masiva de producción |

## Compatibilidad y extensión

Entorno de referencia: Windows, Python 3.12, LangGraph 1.x y FastEmbed 0.9.1. La suite contrasta ramas, proveedores simulados y ejecución nativa/grafo. El workflow instala dependencias, prepara el modelo local y ejecuta pruebas y self-checks.

Para añadir una herramienta: definir su contrato y resultado en `tools.py`, conectarla en las etapas de `CorePulseAgent`, registrar el nodo/rama en `LangGraphAgentRuntime` y añadir un escenario que pruebe su efecto y sus errores. No exige cambiar la persistencia o el proveedor LLM.

Fuentes oficiales: [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview), [FastEmbed](https://qdrant.tech/documentation/embeddings/fastembed/), [Groq](https://console.groq.com/docs/text-chat) y [SQLite](https://docs.python.org/3.12/library/sqlite3.html).
