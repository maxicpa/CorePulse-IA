from __future__ import annotations

from pathlib import Path
from typing import Any, Literal, TypedDict
from ..observability import TraceRecorder, observed_run, span
from ..providers import LLMProvider
from .orchestrator import CorePulseAgent


class LangGraphUnavailable(RuntimeError):
    pass


class AgentGraphState(TypedDict, total=False):
    query: str
    telemetry: dict[str, Any]
    session_id: str
    write_report: bool | None
    work: dict[str, Any]
    orchestration_path: list[str]
    branch: str
    result: dict[str, Any]


class LangGraphAgentRuntime:
    """Cada etapa funcional es un nodo del StateGraph, con ramas adaptativas."""

    framework_name = "langgraph"

    def __init__(self, provider: LLMProvider, knowledge_dir: str | Path, *,
                 memory_db: str | Path, output_dir: str | Path,
                 observer: TraceRecorder | None = None):
        self.observer = observer
        try:
            from langgraph.graph import END, START, StateGraph
        except ImportError as exc:
            raise LangGraphUnavailable("Falta LangGraph. Ejecuta `python -m pip install -r requirements.txt`.") from exc
        self.agent = CorePulseAgent(provider, knowledge_dir, memory_db=memory_db, output_dir=output_dir)
        graph = StateGraph(AgentGraphState)
        graph.add_node("intake", self._timed_node("intake", self._intake_node))
        stages = {
            "memory_recall": self.agent.recall, "planning": self.agent.plan,
            "consult_telemetry": self.agent.consult_telemetry,
            "consult_knowledge": self.agent.consult_knowledge, "reason_conditions": self.agent.reason,
            "high_review": self.agent.review, "verification_review": self.agent.review,
            "standard_review": self.agent.review, "llm_interpretation": self.agent.interpret,
            "write_case_report": self.agent.write, "memory_persist": self.agent.persist}
        for name, method in stages.items():
            graph.add_node(name, self._stage_node(name, method))
        graph.add_node("finalize", self._timed_node("finalize", self._finalize_node))
        base = [START, "intake", "memory_recall", "planning", "consult_telemetry",
                "consult_knowledge", "reason_conditions"]
        for left, right in zip(base, base[1:]):
            graph.add_edge(left, right)
        graph.add_conditional_edges("reason_conditions", self._route_after_reasoning, {
            "high": "high_review", "verification_required": "verification_review",
            "standard": "standard_review"})
        for review in ("high_review", "verification_review", "standard_review"):
            graph.add_edge(review, "llm_interpretation")
        graph.add_conditional_edges("llm_interpretation", self._route_after_interpretation, {
            "write": "write_case_report", "persist": "memory_persist"})
        graph.add_edge("write_case_report", "memory_persist")
        graph.add_edge("memory_persist", "finalize")
        graph.add_edge("finalize", END)
        self.graph = graph.compile()

    def _intake_node(self, state: AgentGraphState) -> dict:
        return {"work": self.agent.intake(state["query"], state["telemetry"],
                                          state.get("session_id", "default"), state.get("write_report")),
                "orchestration_path": ["intake"]}

    @staticmethod
    def _timed_node(name, node):
        def execute(state: AgentGraphState) -> dict:
            with span(name):
                return node(state)
        return execute

    @staticmethod
    def _stage_node(name, method):
        def execute(state: AgentGraphState) -> dict:
            work = dict(state["work"])
            CorePulseAgent.run_stage(name, method, work)
            update = {"work": work, "orchestration_path": [*state["orchestration_path"], name]}
            if name.endswith("_review"):
                update["branch"] = {"high_review": "high", "verification_review": "verification_required",
                                    "standard_review": "standard"}[name]
            return update
        return execute

    @staticmethod
    def _route_after_reasoning(state: AgentGraphState) -> Literal["high", "verification_required", "standard"]:
        priority = state["work"]["plan"]["priority"]
        return priority if priority in {"high", "verification_required"} else "standard"

    @staticmethod
    def _route_after_interpretation(state: AgentGraphState) -> Literal["write", "persist"]:
        return "write" if state["work"]["request_write"] else "persist"

    def _finalize_node(self, state: AgentGraphState) -> dict:
        path = [*state["orchestration_path"], "finalize"]
        return {"orchestration_path": path, "result": self.agent.finalize(
            state["work"], framework=self.framework_name, path=path, branch=state["branch"])}

    def run(self, query: str, telemetry: dict[str, Any], *, session_id: str = "default",
            write_report: bool | None = None) -> dict[str, Any]:
        return observed_run(
            self.observer, self.framework_name, self.agent.pipeline.provider.provider_name,
            lambda: self.graph.invoke({"query": query, "telemetry": telemetry,
                                       "session_id": session_id, "write_report": write_report})["result"],
        )
