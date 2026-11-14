\
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class PlanStep:
    step_id: str
    tool: str
    purpose: str
    required: bool = True
    status: str = "pending"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AgentPlan:
    goal: str
    route: str
    priority: str
    steps: list[PlanStep] = field(default_factory=list)
    adaptive_reason: str = "plan_inicial"

    def to_dict(self) -> dict[str, Any]:
        return {
            "goal": self.goal,
            "route": self.route,
            "priority": self.priority,
            "adaptive_reason": self.adaptive_reason,
            "steps": [step.to_dict() for step in self.steps],
        }


@dataclass
class ToolResult:
    tool: str
    success: bool
    output: dict[str, Any]
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
