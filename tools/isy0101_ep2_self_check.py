\
from __future__ import annotations

import json
import tempfile
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "core"))

from corepulse_ai.agent.orchestrator import CorePulseAgent
from corepulse_ai.agent.langgraph_runtime import LangGraphAgentRuntime
from corepulse_ai.agent.planner import AdaptivePlanner
from corepulse_ai.providers import MockProvider


def check(name: str, condition: bool, detail: str, results: list[dict]) -> None:
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {name}: {detail}")
    results.append({"name": name, "status": status, "detail": detail})


def main() -> int:
    results: list[dict] = []
    required = [
        ROOT / "core" / "corepulse_ai" / "agent" / "orchestrator.py",
        ROOT / "core" / "corepulse_ai" / "agent" / "memory.py",
        ROOT / "core" / "corepulse_ai" / "agent" / "planner.py",
        ROOT / "core" / "corepulse_ai" / "agent" / "tools.py",
        ROOT / "core" / "corepulse_ai" / "agent" / "langgraph_runtime.py",
        ROOT / "tools" / "corepulse_agent_cli.py",
        ROOT / "examples" / "agent" / "scenario_incidente_multietapa.json",
    ]
    check("estructura_ep2", all(p.is_file() for p in required), "agente, memoria, planner, tools, LangGraph y escenario", results)

    req = (ROOT / "requirements.txt").read_text(encoding="utf-8").lower()
    check("framework_langgraph", "langgraph" in req and "langchain-core" in req, "dependencias declaradas", results)

    planner = AdaptivePlanner()
    high = planner.build_plan(
        "Reevalúa CPU",
        {"cpu_usage": 97, "cpu_temperature": 96},
        memory_available=False,
        request_write=False,
    )
    check("planificacion_adaptativa_high", high.priority == "high" and any(s.tool == "escalate_case" for s in high.steps),
          f"priority={high.priority}", results)

    na = planner.build_plan(
        "Reevalúa CPU",
        {"cpu_usage": 96, "cpu_temperature": "N/A"},
        memory_available=False,
        request_write=False,
    )
    check("planificacion_adaptativa_na", na.priority == "verification_required" and any(s.tool == "request_verification" for s in na.steps),
          f"priority={na.priority}", results)

    scenario = json.loads((ROOT / "examples" / "agent" / "scenario_incidente_multietapa.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix="corepulse_ep2_") as tmp:
        tmp_path = Path(tmp)
        agent = CorePulseAgent(
            MockProvider(),
            ROOT / "knowledge" / "corepulse_ai",
            memory_db=tmp_path / "memory.sqlite3",
            output_dir=tmp_path / "reports",
        )
        runs = []
        for turn in scenario["turns"]:
            runs.append(
                agent.run(
                    turn["query"],
                    turn["telemetry"],
                    session_id=scenario["session_id"],
                    write_report=turn.get("write_report"),
                )
            )

        check("flujo_multietapa", len(runs) == 3 and all(r["pipeline"]["validation"]["valid"] for r in runs),
              f"turns={len(runs)}; valid={all(r['pipeline']['validation']['valid'] for r in runs)}", results)
        check("memoria_corto_plazo", bool(runs[1]["memory_context"]["short_term"]),
              f"events={len(runs[1]['memory_context']['short_term'])}", results)
        check("memoria_largo_plazo", bool(runs[1]["memory_context"]["long_term"]),
              f"memories={len(runs[1]['memory_context']['long_term'])}", results)
        check("decision_cambiante", runs[1]["plan"]["priority"] == "high" and runs[1]["decision"]["decision"] == "escalar_y_diagnosticar",
              f"{runs[1]['decision']['decision']}", results)
        tools = {item["tool"] for item in runs[2]["tool_trace"]}
        check("herramientas_consulta_razonamiento_escritura",
              {"consult_telemetry", "consult_knowledge", "reason_conditions", "write_case_report"}.issubset(tools),
              ",".join(sorted(tools)), results)
        report_ok = bool(runs[2]["artifacts"]) and Path(runs[2]["artifacts"][0]["path"]).is_file()
        check("escritura_registro", report_ok, str(runs[2]["artifacts"][0]["path"]) if report_ok else "sin archivo", results)

        na_agent = agent.run(
            "Analiza CPU sin inventar temperatura.",
            {"cpu_vendor": "AMD", "cpu_model": "AMD Ryzen 7 5800H", "cpu_usage": 96, "cpu_temperature": "N/A"},
            session_id="INC-NA-CHECK",
        )
        check("real_or_na_ep2",
              na_agent["pipeline"]["measured_data"]["cpu_temperature"] == "N/A"
              and na_agent["plan"]["priority"] == "verification_required",
              f"temp={na_agent['pipeline']['measured_data']['cpu_temperature']}; priority={na_agent['plan']['priority']}",
              results)

        graph = LangGraphAgentRuntime(MockProvider(), ROOT / "knowledge/corepulse_ai",
                                     memory_db=tmp_path / "graph.sqlite3", output_dir=tmp_path / "graph_reports")
        graph_result = graph.run("Analiza CPU", {"cpu_usage": 97, "cpu_temperature": 96}, session_id="GRAPH")
        path = graph_result["agent"]["orchestration_path"]
        check("langgraph_etapas_reales", {"planning", "consult_telemetry", "consult_knowledge",
              "high_review", "llm_interpretation", "memory_persist"}.issubset(path),
              " -> ".join(path), results)
        restarted = CorePulseAgent(MockProvider(), ROOT / "knowledge/corepulse_ai",
                                   memory_db=tmp_path / "memory.sqlite3", output_dir=tmp_path / "reports")
        resumed = restarted.run("Retoma el caso CPU", {"cpu_usage": 96, "cpu_temperature": "N/A"},
                                session_id=scenario["session_id"])
        history = resumed["pipeline"]["conversation_context"]
        check("memoria_persistente_en_contexto_llm", not resumed["memory_context"]["short_term"]
              and bool(resumed["memory_context"]["long_term"])
              and any("Antecedentes persistidos" in item["content"] for item in history),
              f"nueva instancia; mensajes_llm={len(history)}; temperatura=N/A", results)

    ok = all(item["status"] == "PASS" for item in results)
    evidence_dir = ROOT / "evidence" / "ep2" / "pruebas"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence_dir / "self_check.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    (evidence_dir / "self_check.txt").write_text(
        "\n".join(f"[{r['status']}] {r['name']}: {r['detail']}" for r in results)
        + f"\n\nRESULTADO: {'PASS' if ok else 'FAIL'}\n",
        encoding="utf-8",
    )
    print(f"\nRESULTADO: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
