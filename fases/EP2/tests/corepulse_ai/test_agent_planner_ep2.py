from corepulse_ai.agent.planner import AdaptivePlanner


def test_planner_escalates_high_temperature():
    planner = AdaptivePlanner()
    plan = planner.build_plan(
        "Revisa CPU",
        {"cpu_usage": 97, "cpu_temperature": 96},
        memory_available=False,
        request_write=False,
    )
    assert plan.priority == "high"
    assert any(step.tool == "escalate_case" for step in plan.steps)


def test_planner_requires_verification_for_missing_temperature():
    planner = AdaptivePlanner()
    plan = planner.build_plan(
        "Revisa CPU",
        {"cpu_usage": 96, "cpu_temperature": "N/A"},
        memory_available=False,
        request_write=False,
    )
    assert plan.priority == "verification_required"
    assert any(step.tool == "request_verification" for step in plan.steps)


def test_planner_adds_writing_tool_when_requested():
    planner = AdaptivePlanner()
    plan = planner.build_plan(
        "Genera informe del caso",
        {"cpu_usage": 50, "cpu_temperature": 60},
        memory_available=True,
        request_write=True,
    )
    assert any(step.tool == "write_case_report" for step in plan.steps)
    assert "memoria" in plan.adaptive_reason.lower()
