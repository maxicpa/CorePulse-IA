# Planificación y toma de decisiones adaptativa

`AdaptivePlanner` produce un plan explícito con pasos, herramienta asociada, propósito y estado.

## Plan base

1. `memory_recall`
2. `consult_telemetry`
3. `consult_knowledge`
4. `reason_conditions`
5. `llm_interpretation`
6. `write_case_report` cuando corresponde
7. `memory_persist`

## Condiciones cambiantes

| Condición | Prioridad | Adaptación |
|---|---|---|
| CPU ≥ 85 % y temperatura `N/A` | `verification_required` | agrega `request_verification` y mantiene N/A |
| CPU/GPU temperatura ≥ 90 °C | `high` | agrega `escalate_case` |
| CPU/Storage ≥ 90 % sin criterio térmico crítico | `medium` | profundiza diagnóstico antes de cambiar |
| Sin umbrales relevantes | `normal` | continúa monitoreo |

La toma de decisiones es determinista y auditable. El LLM no decide por sí solo cuándo escalar ni cuándo inventar/solicitar una medición.

## Evidencia

- `tests/corepulse_ai/test_agent_planner_ep2.py`
- `examples/agent/scenario_incidente_multietapa.json`
- `examples/agent/scenario_sensor_na.json`
- `evidence/ep2/ultima_validacion.json` y los archivos que identifica
