\
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..context import compact_measured_data, extract_hardware_context, normalize_telemetry
from ..retriever import CorePulseRetriever
from .models import ToolResult


def _slug(value: str) -> str:
    text = re.sub(r"[^a-zA-Z0-9_-]+", "-", value.strip()).strip("-").lower()
    return text[:80] or "case"


class TelemetryConsultTool:
    name = "consult_telemetry"

    def run(self, telemetry: dict[str, Any]) -> ToolResult:
        normalized = normalize_telemetry(telemetry)
        return ToolResult(
            tool=self.name,
            success=True,
            output={
                "measured_data": compact_measured_data(normalized),
                "hardware_context": extract_hardware_context(telemetry),
            },
        )


class KnowledgeConsultTool:
    name = "consult_knowledge"

    def __init__(self, knowledge_dir: str | Path):
        self.retriever = CorePulseRetriever(knowledge_dir)

    def run(
        self,
        query: str,
        route: str,
        hardware_context: dict[str, str],
        limit: int = 4,
    ) -> ToolResult:
        chunks, trace = self.retriever.retrieve_with_trace(
            query,
            route=route,
            limit=limit,
            hardware_context=hardware_context,
        )
        sources = [
            {
                "chunk_id": chunk.chunk_id,
                "topic": chunk.topic,
                "type": chunk.source_type,
                "title": chunk.title,
                "source": chunk.source,
            }
            for chunk in chunks
        ]
        return ToolResult(
            tool=self.name,
            success=True,
            output={"sources": sources, "retrieval_trace": trace},
        )


class ReasoningTool:
    name = "reason_conditions"

    def run(self, *, priority: str, adaptive_reason: str) -> ToolResult:
        decision_map = {
            "high": "escalar_y_diagnosticar",
            "medium": "diagnosticar_antes_de_cambiar",
            "verification_required": "verificar_sensor_antes_de_concluir",
            "normal": "continuar_monitoreo",
        }
        return ToolResult(
            tool=self.name,
            success=True,
            output={
                "priority": priority,
                "decision": decision_map.get(priority, "diagnosticar"),
                "reason": adaptive_reason,
            },
        )


class CaseReportWriterTool:
    name = "write_case_report"

    def __init__(self, output_dir: str | Path):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def run(
        self,
        *,
        session_id: str,
        query: str,
        route: str,
        priority: str,
        decision: str,
        pipeline_result: dict[str, Any],
    ) -> ToolResult:
        target = self.output_dir / f"{_slug(session_id)}_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.md"
        response = pipeline_result.get("response", {})
        lines = [
            "# Registro de caso CorePulse-IA",
            "",
            f"- Sesión: `{session_id}`",
            f"- Fecha UTC: `{datetime.now(timezone.utc).isoformat()}`",
            f"- Ruta: `{route}`",
            f"- Prioridad: `{priority}`",
            f"- Decisión: `{decision}`",
            "",
            "## Solicitud",
            query,
            "",
            "## Datos medidos",
            "```json",
            json.dumps(pipeline_result.get("measured_data", {}), ensure_ascii=False, indent=2),
            "```",
            "",
            "## Interpretación",
            str(response.get("interpretation", "")),
            "",
            "## Recomendaciones",
        ]
        for item in response.get("recommendations", []):
            lines.append(f"- {item}")
        lines.extend(["", "## Validación", "```json"])
        lines.append(json.dumps(pipeline_result.get("validation", {}), ensure_ascii=False, indent=2))
        lines.append("```")
        target.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return ToolResult(
            tool=self.name,
            success=True,
            output={"path": str(target), "format": "markdown"},
        )
