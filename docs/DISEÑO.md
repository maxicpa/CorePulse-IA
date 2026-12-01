# Diseño y mapa de evidencia

```mermaid
flowchart LR
    A[CLI o campaña] --> B[Agente nativo o LangGraph]
    B --> C[Intake, memoria y planificación]
    C --> D[Telemetría, RAG y revisión]
    D --> E[Generación y validación]
    E --> F[Informe condicionado y memoria SQLite]
    B --> G[Span raíz de cada turno]
    C --> H[Spans de etapa]
    D --> H
    E --> H
    F --> H
    G --> I[JSONL técnico local]
    H --> I
    I --> J[Métricas y comprobaciones por escenario]
    J --> K[Dashboard con filtros y trazas]
```

Cada línea JSONL es un span finalizado. `trace_id` agrupa un turno y `parent_span_id` enlaza spans. El span raíz tiene padre nulo. `started_at_utc` permite ordenar por reloj civil y `offset_ms` usa el reloj monotónico de la ejecución. Los tiempos del padre incluyen a sus hijos. La campaña previa conserva el formato inicial, sin `offset_ms`.

El monitor en vivo lee el último MiB del JSONL cada vez que el navegador pide datos. Agrupa hasta 50 turnos y conserva los spans visibles de un turno pendiente hasta que llegue el span raíz. Al exportar la vista web aplica una segunda lista de campos permitidos. Solo acepta conexiones a la dirección local publicada en consola. La precisión funcional y la consistencia se calculan en el dashboard de campañas, donde existen referencias.

El registro es optativo y local. Cada proceso escritor debe usar una ruta propia. La campaña utiliza un directorio único por corrida, escribe evidencia por turno y emite una copia de métricas para el dashboard. El archivo JSONL excluye consultas, prompts, respuestas, payloads de excepción, rutas de disco, credenciales e identificadores de sesión. Los perfiles experimentales y las referencias se definen en `examples/agent/evaluacion_ep3.json`.

## Señales y denominadores

| Métrica | Cálculo |
| --- | --- |
| Precisión funcional | Turnos que satisfacen todas las comprobaciones / turnos con referencia funcional. Una excepción inesperada en un turno rotulado cuenta como fallo. |
| Consistencia | Pares con firma idéntica / pares comparables entre salidas válidas de un mismo escenario y turno. La firma combina ruta, prioridad, decisión, valores seleccionados, presencia de informe y memoria reciente. |
| Frecuencia de errores | Turnos con estado raíz distinto de `ok` / turnos intentados. Filtrar por perfil para interpretar por separado el escenario normal y la inyección. |
| Latencia | p50 como mediana y p95 por rango más próximo de la duración del span raíz en ms. Incluye éxito y fallo. |
| Recursos | Mediana y suma de los ms CPU del proceso durante los turnos. Los spans de generación muestran número de intento. Los contadores no cuantifican tokens ni memoria consumida. |

## Trazabilidad con la pauta

| Indicadores | Evidencia |
| --- | --- |
| IE1–IE2 | Oráculo de escenarios, métricas filtrables, evidencia antes y después. |
| IE3 | JSONL con árbol de spans y escenarios de fallo reproducibles. |
| IE4 | Dashboard local con filtros, gráficos, exploración de turnos e importación JSON. |
| IE5 | Informe técnico de cinco páginas con capturas y referencias. |
| IE6–IE9 | Defensa individual con demostración, comparación, seguridad y preguntas de ensayo. |
