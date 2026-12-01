import json
from pathlib import Path

import pytest

from corepulse_ai.agent.langgraph_runtime import LangGraphAgentRuntime
from corepulse_ai.agent.orchestrator import CorePulseAgent
from corepulse_ai.observability import TraceRecorder
from corepulse_ai.providers import MockProvider, ProviderError
from corepulse_ai.routing import route_query


class FailingProvider(MockProvider):
    def generate(self, prompt):
        raise ProviderError("EXCEPTION_PAYLOAD_PRIVATE")


@pytest.mark.parametrize("runtime", [CorePulseAgent, LangGraphAgentRuntime])
@pytest.mark.parametrize("failure", [False, True])
def test_trace_links_and_privacy(tmp_path, runtime, failure):
    target = tmp_path / "traces.jsonl"
    agent = runtime(
        FailingProvider() if failure else MockProvider(),
        Path(__file__).resolve().parents[2] / "knowledge" / "corepulse_ai",
        memory_db=tmp_path / "memory.sqlite3",
        output_dir=tmp_path / "reports",
        observer=TraceRecorder(target),
    )
    query = "Revisa la CPU QUERY_PAYLOAD_PRIVATE"
    data = {"cpu_temperature": "N/A", "cpu_usage": 96, "private": "TELEMETRY_PAYLOAD_PRIVATE"}
    if failure:
        with pytest.raises(ProviderError):
            agent.run(query, data, session_id="SESSION_PAYLOAD_PRIVATE", write_report=True)
    else:
        assert agent.run(query, data, session_id="SESSION_PAYLOAD_PRIVATE")["pipeline"]["validation"]["valid"]
    raw = target.read_text(encoding="utf-8")
    events = [json.loads(line) for line in raw.splitlines()]
    root = events[-1]
    assert "PAYLOAD_PRIVATE" not in raw
    assert root["stage"] == "agent.run" and root["parent_span_id"] is None
    assert root["status"] == ("exception" if failure else "ok")
    assert len({event["trace_id"] for event in events}) == 1
    ids = {event["span_id"] for event in events}
    assert all(event["parent_span_id"] in ids for event in events[:-1])
    assert all(event["duration_ms"] >= 0 and event["offset_ms"] >= 0 for event in events)
    generation = next(event for event in events if event["stage"] == "llm.generate")
    assert generation["attempt"] == 1
    assert generation["status"] == ("exception" if failure else "ok")
    if failure:
        assert not (tmp_path / "reports").exists() or not list((tmp_path / "reports").iterdir())


@pytest.mark.parametrize(
    ("query", "expected"),
    [("El programa pierde conexión a internet.", "network"),
     ("Revisa el uso de RAM.", "memory"), ("Revisa la red.", "network"),
     ("El rendimiento se ha degradado.", "general")],
)
def test_short_routing_keywords_match_words(query, expected):
    assert route_query(query) == expected
