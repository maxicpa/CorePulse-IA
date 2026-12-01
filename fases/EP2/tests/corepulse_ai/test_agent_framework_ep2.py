from pathlib import Path


def test_langgraph_is_declared_and_adapter_exists():
    root = Path(__file__).resolve().parents[2]
    requirements = (root / "requirements.txt").read_text(encoding="utf-8").lower()
    source = (root / "core" / "corepulse_ai" / "agent" / "langgraph_runtime.py").read_text(encoding="utf-8")
    assert "langgraph" in requirements
    assert "StateGraph" in source
    assert "START" in source and "END" in source
    assert "add_conditional_edges" in source
    assert "high_review" in source and "verification_review" in source
