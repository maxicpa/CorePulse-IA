# Boceto de diseño · agente EP2

```text
┌─────────────────────────────────────────────────────────────────┐
│ COREPULSE-IA AGENT · Mesa de ayuda                              │
├─────────────────────────────────────────────────────────────────┤
│ Sesión: INC-2026-001     Ruta: CPU      Prioridad: HIGH         │
├─────────────────────────────────────────────────────────────────┤
│ Solicitud                                                       │
│ "La temperatura subió. Reevalúa la prioridad."                  │
├───────────────────────┬─────────────────────────────────────────┤
│ Memoria               │ Plan / Tools                            │
│ ✓ corto plazo: 2      │ ✓ memory_recall                        │
│ ✓ largo plazo: 1      │ ✓ consult_telemetry                    │
│                       │ ✓ consult_knowledge                    │
│                       │ ✓ reason_conditions                    │
│                       │ ✓ escalate_case                        │
│                       │ ✓ llm_interpretation                   │
│                       │ ✓ memory_persist                       │
├───────────────────────┴─────────────────────────────────────────┤
│ Decisión: escalar_y_diagnosticar                                │
│ Motivo: condición térmica alta detectada                        │
├─────────────────────────────────────────────────────────────────┤
│ Validator: PASS            REAL_OR_NA: activo                   │
└─────────────────────────────────────────────────────────────────┘
```

El boceto separa estado de sesión, memoria, plan, herramientas, decisión y validación para que el evaluador pueda seguir la orquestación.
