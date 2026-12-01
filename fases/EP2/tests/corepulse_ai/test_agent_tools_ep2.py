from pathlib import Path

from corepulse_ai.agent.tools import CaseReportWriterTool, TelemetryConsultTool


def test_telemetry_consult_tool_preserves_na():
    result = TelemetryConsultTool().run({"cpu_usage": 96, "cpu_temperature": "N/A"})
    assert result.success
    assert result.output["measured_data"]["cpu_temperature"] == "N/A"


def test_writer_tool_creates_markdown(tmp_path):
    tool = CaseReportWriterTool(tmp_path)
    result = tool.run(
        session_id="INC-TEST",
        query="Genera informe",
        route="cpu",
        priority="high",
        decision="escalar_y_diagnosticar",
        pipeline_result={
            "measured_data": {"cpu_usage": "96 %", "cpu_temperature": "94 °C"},
            "response": {
                "interpretation": "Carga elevada.",
                "recommendations": ["Revisar carga [S1]."],
            },
            "validation": {"valid": True, "errors": [], "warnings": []},
        },
    )
    target = Path(result.output["path"])
    assert target.is_file()
    text = target.read_text(encoding="utf-8")
    assert "INC-TEST" in text
    assert "escalar_y_diagnosticar" in text
