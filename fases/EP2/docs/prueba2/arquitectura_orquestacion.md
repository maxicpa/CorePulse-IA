# Arquitectura y orquestación EP2

LangGraph ejecuta etapas reales del agente, reutilizando la lógica funcional de `CorePulseAgent`. El ejecutor nativo llama las mismas etapas en secuencia para contrastar su comportamiento en pruebas.

```mermaid
flowchart TD
  A[intake] --> M[memory_recall]
  M --> P[planning]
  P --> T[consult_telemetry]
  T --> K[consult_knowledge]
  K --> R[reason_conditions]
  R --> D{Prioridad}
  D -->|high| H[high_review / escalate_case]
  D -->|verification_required| V[verification_review / request_verification]
  D -->|normal o medium| S[standard_review]
  H --> L[llm_interpretation y validator]
  V --> L
  S --> L
  L --> W{Solicitud de informe}
  W -->|sí| WR[write_case_report]
  W -->|no| PM[memory_persist]
  WR --> PM
  PM --> F[finalize / SHA256]
```

## Responsabilidades

- `LangGraphAgentRuntime`: nodos, estado compartido y ramas condicionales de ejecución.
- `CorePulseAgent`: implementa las etapas; conserva reglas y herramientas compartidas con el modo nativo.
- `AdaptivePlanner`: calcula prioridad y pasos según la telemetría actual; explica el motivo.
- `MemoryManager`: recupera eventos y resúmenes SQLite del mismo `session_id`; construye un contexto acotado para el LLM.
- Pipeline de EP1: sanitización, routing, fuentes RAG, prompt, LLM y validator.
- `CaseReportWriterTool`: escribe únicamente en el directorio configurado. Un resultado inválido no se presenta como informe final.

La rama de prioridad se ejecuta antes de interpretar. La escritura se decide después de generar y validar la respuesta. La traza conserva las herramientas ejecutadas y `orchestration_path` los nodos recorridos. El hash del turno se calcula después de incorporar todos los metadatos finales de LangGraph.

## Justificación

El caso necesita continuidad y reglas auditables. Python conserva autoridad sobre sensores, prioridad y rutas de archivos; Groq interpreta la información y el contexto. El framework permite hacer visibles las etapas y seleccionar ramas sin que el expositor elija cada herramienta manualmente. El escalamiento es lógico; no envía mensajes ni modifica el sistema.
