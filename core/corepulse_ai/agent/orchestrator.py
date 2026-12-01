from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..observability import TraceRecorder, observed_run, span
from ..pipeline import CorePulseAIPipeline
from ..providers import LLMProvider
from ..sanitization import sanitize_query
from .memory import MemoryManager
from .models import ToolResult
from .planner import AdaptivePlanner
from .tools import CaseReportWriterTool, KnowledgeConsultTool, ReasoningTool, TelemetryConsultTool

WRITE_HINTS = ("informe", "report", "registr", "document", "escribe", "guardar", "write")


class CorePulseAgent:
    """Etapas reutilizadas por el ejecutor nativo y por nodos de LangGraph."""

    framework_name = "corepulse-native"

    def __init__(self, provider: LLMProvider, knowledge_dir: str | Path, *,
                 memory_db: str | Path, output_dir: str | Path,
                 observer: TraceRecorder | None = None):
        self.observer = observer
        self.pipeline = CorePulseAIPipeline(provider, knowledge_dir)
        self.memory = MemoryManager(memory_db)
        self.planner = AdaptivePlanner()
        self.telemetry_tool = TelemetryConsultTool()
        self.knowledge_tool = KnowledgeConsultTool(knowledge_dir)
        self.reasoning_tool = ReasoningTool()
        self.writer_tool = CaseReportWriterTool(output_dir)

    @staticmethod
    def _record(work: dict, result: ToolResult) -> None:
        work["tool_trace"].append(result.to_dict())
        for step in work.get("plan", {}).get("steps", []):
            if step["tool"] == result.tool:
                step["status"] = "done" if result.success else "failed"

    def intake(self, query: str, telemetry: dict, session_id: str,
               write_report: bool | None) -> dict:
        clean = sanitize_query(query)
        return {"query": clean, "telemetry": dict(telemetry), "session_id": session_id,
                "request_write": bool(write_report) if write_report is not None else
                any(hint in clean.casefold() for hint in WRITE_HINTS),
                "tool_trace": [], "artifacts": []}

    def recall(self, work: dict) -> None:
        context = self.memory.context(work["session_id"], work["query"])
        work["memory_context"] = context
        self._record(work, ToolResult("memory_recall", True, {
            "short_term_count": len(context["short_term"]),
            "long_term_count": len(context["long_term"]),
            "memory_ids": [item["memory_id"] for item in context["long_term"]],
            "retrieval": context["retrieval"]}))

    def plan(self, work: dict) -> None:
        context = work["memory_context"]
        work["plan"] = self.planner.build_plan(
            work["query"], work["telemetry"],
            memory_available=bool(context["short_term"] or context["long_term"]),
            request_write=work["request_write"]).to_dict()
        for step in work["plan"]["steps"]:
            if step["tool"] == "memory_recall":
                step["status"] = "done"

    def consult_telemetry(self, work: dict) -> None:
        result = self.telemetry_tool.run(work["telemetry"])
        work["telemetry_result"] = result.output
        self._record(work, result)

    def consult_knowledge(self, work: dict) -> None:
        self._record(work, self.knowledge_tool.run(
            work["query"], work["plan"]["route"], work["telemetry_result"]["hardware_context"]))

    def reason(self, work: dict) -> None:
        result = self.reasoning_tool.run(priority=work["plan"]["priority"],
                                         adaptive_reason=work["plan"]["adaptive_reason"])
        work["decision"] = result.output
        self._record(work, result)

    def review(self, work: dict) -> None:
        priority = work["plan"]["priority"]
        if priority == "verification_required":
            self._record(work, ToolResult("request_verification", True, {
                "decision": "mantener_N/A", "reason": "sensor crítico no verificable"}))
        elif priority == "high":
            self._record(work, ToolResult("escalate_case", True, {
                "decision": "prioridad_alta", "reason": work["plan"]["adaptive_reason"]}))

    def interpret(self, work: dict) -> None:
        history = self.memory.llm_history(work["memory_context"])
        work["pipeline"] = self.pipeline.run(work["query"], work["telemetry"], history=history)
        for step in work["plan"]["steps"]:
            if step["tool"] == "llm_interpretation":
                step["status"] = "done" if work["pipeline"]["validation"]["valid"] else "failed"

    def write(self, work: dict) -> None:
        if not work["request_write"]:
            return
        if not work["pipeline"]["validation"]["valid"]:
            self._record(work, ToolResult("write_case_report", False, {},
                                          "No se escribe un informe final con interpretación inválida."))
            return
        result = self.writer_tool.run(
            session_id=work["session_id"], query=work["query"], route=work["plan"]["route"],
            priority=work["plan"]["priority"], decision=work["decision"]["decision"],
            pipeline_result=work["pipeline"])
        self._record(work, result)
        work["artifacts"].append(result.output)

    def persist(self, work: dict) -> None:
        pipeline = work["pipeline"]
        summary = (str(pipeline["response"].get("interpretation", "")) + " Validación=PASS."
                   if pipeline["validation"]["valid"] else
                   "Interpretación rechazada por el validator. Requiere revisión. Validación=FAIL.")
        memory_id = self.memory.remember_turn(
            work["session_id"], user_query=work["query"], assistant_summary=summary,
            route=work["plan"]["route"], priority=work["plan"]["priority"],
            decision=work["decision"]["decision"])
        self._record(work, ToolResult("memory_persist", True, {
            "memory_id": memory_id, "db": str(self.memory.long_term.path)}))

    @staticmethod
    def run_stage(name, stage, work):
        with span(name) as fields:
            recorded = len(work["tool_trace"])
            stage(work)
            failures = sum(not entry["success"] for entry in work["tool_trace"][recorded:])
            if failures:
                blocked = name == "write_case_report" and not work["pipeline"]["validation"]["valid"]
                fields.update(status="policy_blocked" if blocked else "tool_error",
                              tool_failures=failures)

    def finalize(self, work: dict, *, framework: str | None = None,
                 path: list[str] | None = None, branch: str | None = None) -> dict:
        agent = {"name": "CorePulse-IA Agent", "framework": framework or self.framework_name,
                 "session_id": work["session_id"]}
        if path is not None:
            agent.update(orchestration_path=path, langgraph_branch=branch)
        result = {
            "schema_version": "2.2", "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "agent": agent, "goal": work["query"], "plan": work["plan"],
            "memory_context": work["memory_context"], "decision": work["decision"],
            "tool_trace": work["tool_trace"], "pipeline": work["pipeline"],
            "artifacts": work["artifacts"]}
        result["run_sha256"] = hashlib.sha256(json.dumps(
            result, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")).hexdigest()
        return result

    def run(self, query: str, telemetry: dict[str, Any], *, session_id: str = "default",
            write_report: bool | None = None) -> dict[str, Any]:
        def execute():
            with span("intake"):
                work = self.intake(query, telemetry, session_id, write_report)
            stages = {
                "memory_recall": self.recall, "planning": self.plan,
                "consult_telemetry": self.consult_telemetry,
                "consult_knowledge": self.consult_knowledge, "reason_conditions": self.reason,
                "review": self.review, "llm_interpretation": self.interpret,
                "write_case_report": self.write, "memory_persist": self.persist,
            }
            for name, stage in stages.items():
                if name == "write_case_report" and not work["request_write"]:
                    continue
                self.run_stage(name, stage, work)
            with span("finalize"):
                return self.finalize(work)

        return observed_run(self.observer, self.framework_name, self.pipeline.provider.provider_name, execute)
