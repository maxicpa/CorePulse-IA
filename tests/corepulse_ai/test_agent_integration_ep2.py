import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from corepulse_ai.agent.langgraph_runtime import LangGraphAgentRuntime
from corepulse_ai.agent.orchestrator import CorePulseAgent
from corepulse_ai.providers import MockProvider

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("temperature,priority,branch,tool,write", [
    (55, "normal", "standard_review", None, False),
    (96, "high", "high_review", "escalate_case", True),
    ("N/A", "verification_required", "verification_review", "request_verification", False),
])
def test_graph_executes_adaptive_stages_and_hashes_final_result(tmp_path, temperature, priority, branch, tool, write):
    runtime = LangGraphAgentRuntime(MockProvider(), ROOT / "knowledge/corepulse_ai",
                                   memory_db=tmp_path / "memory.db", output_dir=tmp_path / "reports")
    result = runtime.run("Analiza CPU", {"cpu_usage": 96 if temperature != 55 else 30,
                                         "cpu_temperature": temperature}, write_report=write)
    path = result["agent"]["orchestration_path"]
    assert path[:6] == ["intake", "memory_recall", "planning", "consult_telemetry",
                        "consult_knowledge", "reason_conditions"]
    assert path[6] == branch and path[7] == "llm_interpretation"
    assert ("write_case_report" in path) == write
    assert path[-2:] == ["memory_persist", "finalize"]
    assert result["plan"]["priority"] == priority
    assert all(step["status"] == "done" for step in result["plan"]["steps"])
    if tool:
        assert tool in {t["tool"] for t in result["tool_trace"]}
    if write:
        assert Path(result["artifacts"][0]["path"]).is_file()
    digest = result.pop("run_sha256")
    assert digest == hashlib.sha256(json.dumps(result, ensure_ascii=False, sort_keys=True,
                                               default=str).encode("utf-8")).hexdigest()


def test_persistent_context_survives_process_restart_and_stays_in_its_session(tmp_path):
    env_file = tmp_path / "config.env"
    env_file.write_text("GROQ_API_KEY=\nGROQ_MODEL=openai/gpt-oss-120b\n", encoding="utf-8")
    env = dict(os.environ, COREPULSE_AI_ENV_FILE=str(env_file), GROQ_API_KEY="", PYTHONUTF8="1")

    def run(query, session, telemetry):
        scenario = tmp_path / "scenario.json"
        scenario.write_text(json.dumps({"session_id": session, "turns": [
            {"query": query, "telemetry": telemetry, "write_report": False}]}), encoding="utf-8")
        process = subprocess.run([sys.executable, str(ROOT / "tools/corepulse_agent_cli.py"),
            "--framework", "native", "--provider", "mock", "--scenario", str(scenario),
            "--memory-db", str(tmp_path / "shared.db"), "--output-dir", str(tmp_path / "reports"),
            "--evidence", str(tmp_path / "evidence.json"), "--json"],
            env=env, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=30)
        assert process.returncode == 0, process.stderr
        return json.loads(process.stdout)["runs"][0]

    run("Diagnostica CPU del equipo LAB-VALPO-17", "A", {"cpu_usage": 30, "cpu_temperature": 55})
    resumed = run("Retoma el caso de CPU", "A", {"cpu_usage": 96, "cpu_temperature": "N/A"})
    assert not resumed["memory_context"]["short_term"]
    assert resumed["memory_context"]["long_term"]
    history = resumed["pipeline"]["conversation_context"]
    assert "LAB-VALPO-17" in json.dumps(history)
    assert resumed["pipeline"]["measured_data"]["cpu_temperature"] == "N/A"
    assert resumed["plan"]["priority"] == "verification_required"
    isolated = run("Retoma el caso de CPU", "B", {"cpu_usage": 30, "cpu_temperature": 55})
    assert not isolated["pipeline"]["conversation_context"]


def test_memory_context_is_bounded_and_keeps_persistent_antecedents(tmp_path):
    agent = CorePulseAgent(MockProvider(), ROOT / "knowledge/corepulse_ai",
                           memory_db=tmp_path / "memory.db", output_dir=tmp_path / "reports")
    context = {"long_term": [{"content": "equipo LAB-17 " + "x" * 5000}] * 4,
               "short_term": [{"role": "user", "content": "turno"}] * 12}
    history = agent.memory.llm_history(context)
    assert len(history) == 6
    assert "LAB-17" in history[0]["content"]
    assert len(history[0]["content"]) <= 1200


def test_invalid_generation_cannot_be_written_as_a_final_report(tmp_path):
    class InvalidProvider(MockProvider):
        def generate(self, prompt):
            return '{}'

    agent = CorePulseAgent(InvalidProvider(), ROOT / "knowledge/corepulse_ai",
                           memory_db=tmp_path / "memory.db", output_dir=tmp_path / "reports")
    result = agent.run("Genera informe CPU", {"cpu_usage": 30, "cpu_temperature": 55})
    assert not result["pipeline"]["validation"]["valid"]
    assert not result["artifacts"] and not list((tmp_path / "reports").glob("*.md"))
    assert any(t["tool"] == "write_case_report" and not t["success"] for t in result["tool_trace"])


def test_native_and_graph_keep_the_same_business_decision(tmp_path):
    telemetry = {"cpu_usage": 97, "cpu_temperature": 96}
    results = []
    for index, cls in enumerate((CorePulseAgent, LangGraphAgentRuntime)):
        runtime = cls(MockProvider(), ROOT / "knowledge/corepulse_ai", memory_db=tmp_path / f"{index}.db",
                      output_dir=tmp_path / f"reports{index}")
        results.append(runtime.run("Analiza CPU", telemetry))
    assert results[0]["decision"] == results[1]["decision"]
    assert results[0]["pipeline"]["measured_data"] == results[1]["pipeline"]["measured_data"]
