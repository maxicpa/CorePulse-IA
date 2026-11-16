from corepulse_ai.agent.orchestrator import CorePulseAgent
from corepulse_ai.providers import MockProvider


def make_agent(tmp_path):
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    return CorePulseAgent(
        MockProvider(),
        root / "knowledge" / "corepulse_ai",
        memory_db=tmp_path / "memory.sqlite3",
        output_dir=tmp_path / "reports",
    )


def test_multiturn_agent_recalls_memory_and_adapts(tmp_path):
    agent = make_agent(tmp_path)
    first = agent.run(
        "Diagnostica lentitud del equipo.",
        {"cpu_vendor": "AMD", "cpu_model": "AMD Ryzen 7 5800H", "cpu_usage": 88, "cpu_temperature": 82},
        session_id="INC-EP2",
    )
    second = agent.run(
        "La temperatura subió. Reevalúa.",
        {"cpu_vendor": "AMD", "cpu_model": "AMD Ryzen 7 5800H", "cpu_usage": 97, "cpu_temperature": 96},
        session_id="INC-EP2",
    )
    assert first["pipeline"]["validation"]["valid"] is True
    assert second["pipeline"]["validation"]["valid"] is True
    assert second["memory_context"]["short_term"]
    assert second["memory_context"]["long_term"]
    assert second["plan"]["priority"] == "high"
    assert second["decision"]["decision"] == "escalar_y_diagnosticar"


def test_agent_na_case_requests_verification(tmp_path):
    agent = make_agent(tmp_path)
    result = agent.run(
        "Analiza CPU sin inventar temperatura.",
        {"cpu_vendor": "AMD", "cpu_model": "AMD Ryzen 7 5800H", "cpu_usage": 96, "cpu_temperature": "N/A"},
        session_id="INC-NA",
    )
    assert result["plan"]["priority"] == "verification_required"
    assert result["decision"]["decision"] == "verificar_sensor_antes_de_concluir"
    assert result["pipeline"]["measured_data"]["cpu_temperature"] == "N/A"
    tools = [item["tool"] for item in result["tool_trace"]]
    assert "request_verification" in tools


def test_agent_writes_case_report(tmp_path):
    agent = make_agent(tmp_path)
    result = agent.run(
        "Genera un informe del caso.",
        {"cpu_vendor": "AMD", "cpu_model": "AMD Ryzen 7 5800H", "cpu_usage": 91, "cpu_temperature": 89},
        session_id="INC-WRITE",
        write_report=True,
    )
    assert result["artifacts"]
    from pathlib import Path
    assert Path(result["artifacts"][0]["path"]).is_file()
