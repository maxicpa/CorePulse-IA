\
from __future__ import annotations

from typing import Any

from ..context import REAL_OR_NA, normalize_telemetry
from ..routing import route_query
from .models import AgentPlan, PlanStep


def _number(value: Any) -> float | None:
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value).strip())
    except Exception:
        return None


class AdaptivePlanner:
    """Planificador determinista que adapta pasos ante condiciones cambiantes."""

    def assess_priority(self, telemetry: dict[str, Any]) -> tuple[str, str]:
        normalized = normalize_telemetry(telemetry)
        cpu_usage = _number(normalized["cpu_usage"]["value"])
        cpu_temp = _number(normalized["cpu_temperature"]["value"])
        gpu_temp = _number(normalized["gpu_temperature"]["value"])
        storage = _number(normalized["storage_usage"]["value"])

        if normalized["cpu_temperature"]["value"] == REAL_OR_NA and (cpu_usage or 0) >= 85:
            return "verification_required", "CPU alta sin temperatura verificable: no inferir estado térmico."
        if (cpu_temp or 0) >= 90 or (gpu_temp or 0) >= 90:
            return "high", "Temperatura crítica/alta detectada: escalar revisión y priorizar refrigeración."
        if (cpu_usage or 0) >= 90 or (storage or 0) >= 90:
            return "medium", "Uso elevado detectado: profundizar diagnóstico antes de concluir."
        return "normal", "No se detectan umbrales que requieran escalamiento automático."

    def build_plan(
        self,
        goal: str,
        telemetry: dict[str, Any],
        *,
        memory_available: bool,
        request_write: bool,
    ) -> AgentPlan:
        route = route_query(goal)
        priority, reason = self.assess_priority(telemetry)
        steps = [
            PlanStep("01", "memory_recall", "Recuperar contexto previo y continuidad de la tarea."),
            PlanStep("02", "consult_telemetry", "Consultar telemetría verificada sin inferir sensores."),
            PlanStep("03", "consult_knowledge", "Recuperar conocimiento RAG pertinente al dominio."),
            PlanStep("04", "reason_conditions", "Evaluar condiciones y decidir prioridad/adaptación."),
            PlanStep("05", "llm_interpretation", "Generar interpretación controlada y validarla."),
        ]
        if priority == "verification_required":
            steps.insert(
                4,
                PlanStep(
                    "04b",
                    "request_verification",
                    "Solicitar/verificar la métrica ausente antes de afirmar estado térmico.",
                ),
            )
        elif priority == "high":
            steps.insert(
                4,
                PlanStep(
                    "04b",
                    "escalate_case",
                    "Escalar el caso por condición térmica alta y registrar la decisión.",
                ),
            )
        if request_write:
            steps.append(PlanStep("06", "write_case_report", "Registrar un informe Markdown del caso."))
        steps.append(PlanStep("07", "memory_persist", "Persistir un resumen para continuidad futura."))

        adaptive_reason = reason
        if memory_available:
            adaptive_reason += " Se incorporó memoria recuperada de turnos previos."
        return AgentPlan(
            goal=goal,
            route=route,
            priority=priority,
            steps=steps,
            adaptive_reason=adaptive_reason,
        )
