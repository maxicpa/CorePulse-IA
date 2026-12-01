\
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "core"))

from corepulse_ai.agent.langgraph_runtime import LangGraphAgentRuntime, LangGraphUnavailable  # noqa: E402
from corepulse_ai.agent.orchestrator import CorePulseAgent  # noqa: E402
from corepulse_ai.observability import TraceRecorder  # noqa: E402
from corepulse_ai.providers import GroqProvider, MockProvider, OllamaProvider  # noqa: E402
from corepulse_ai.runtime_config import load_shared_env  # noqa: E402


def make_provider(name: str):
    if name == "mock":
        return MockProvider()
    if name == "groq":
        return GroqProvider()
    if name == "ollama":
        return OllamaProvider()
    raise ValueError(name)


def load_scenario(path: str | Path) -> dict:
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict) or not isinstance(value.get("turns"), list):
        raise ValueError("El escenario debe contener un arreglo `turns`.")
    return value


def print_turn_summary(result: dict, index: int, total: int) -> None:
    plan = result["plan"]
    pipeline = result["pipeline"]
    validation = pipeline["validation"]
    memory = result["memory_context"]
    measured = pipeline["measured_data"]
    priorities = {
        "normal": "normal", "medium": "media", "high": "alta",
        "verification_required": "requiere verificación",
    }
    decisions = {
        "continuar_monitoreo": "Continuar monitoreo",
        "escalar_y_diagnosticar": "Escalar el caso y diagnosticar",
        "diagnosticar_antes_de_cambiar": "Diagnosticar antes de aplicar cambios",
        "verificar_sensor_antes_de_concluir": "Verificar el sensor antes de concluir",
    }
    decision = result["decision"]["decision"]
    print(f"\nTurno {index}/{total} | Ruta: {plan['route']} | Prioridad: {priorities.get(plan['priority'], plan['priority'])}")
    print(f"  Decisión: {decisions.get(decision, decision)}")
    print(textwrap.fill(str(result["decision"].get("reason", "")), width=100,
                        initial_indent="  Motivo: ", subsequent_indent="    "))
    labels = {
        "cpu_usage": "CPU", "cpu_temperature": "Temperatura CPU",
        "gpu_usage": "GPU", "gpu_temperature": "Temperatura GPU",
        "ram_usage": "RAM", "storage_usage": "Disco",
        "network_latency_ms": "Latencia", "system_status": "Sistema",
    }
    # Se muestran las métricas del escenario, incluso si el sensor está N/A.
    metrics = [f"{labels.get(key, key)}: {value}" for key, value in measured.items()
               if key in pipeline.get("telemetry_input", {}) or value != "N/A"]
    print(textwrap.fill(" | ".join(metrics), width=100,
                        initial_indent="  Datos: ", subsequent_indent="    "))
    print(f"  Memoria recuperada: {len(memory['short_term'])} eventos recientes; {len(memory['long_term'])} antecedentes persistentes.")
    tools = result["tool_trace"]
    print(textwrap.fill(" -> ".join(tool["tool"] for tool in tools), width=100,
                        initial_indent="  Herramientas: ", subsequent_indent="    "))
    response = pipeline.get("response", {})
    interpretation = textwrap.shorten(str(response.get("interpretation", "")), width=420, placeholder="…")
    if interpretation:
        print(textwrap.fill(interpretation, width=100,
                            initial_indent="  Interpretación: ", subsequent_indent="    "))
    for recommendation in response.get("recommendations", [])[:3]:
        print(textwrap.fill(textwrap.shorten(str(recommendation), width=220, placeholder="…"), width=100,
                            initial_indent="  - ", subsequent_indent="    "))
    print(f"  Fuentes RAG: {len(pipeline.get('retrieved_sources', []))} | Validación: {'PASS' if validation['valid'] else 'FAIL'}")
    for detail in validation.get("errors", []):
        print(f"  ERROR: {detail}")
    for detail in validation.get("warnings", []):
        print(f"  AVISO: {detail}")
    for tool in tools:
        if not tool["success"]:
            print(f"  ERROR herramienta {tool['tool']}: {tool.get('error')}")
    for artifact in result["artifacts"]:
        print(f"  Informe: {artifact['path']}")


def main() -> int:
    load_shared_env(ROOT)
    parser = argparse.ArgumentParser(description="CorePulse-IA Agent · Evaluación Parcial 2")
    parser.add_argument("--provider", choices=["mock", "groq", "ollama"], default="mock")
    parser.add_argument("--framework", choices=["langgraph", "native"], default="langgraph")
    parser.add_argument(
        "--scenario",
        default=str(ROOT / "examples" / "agent" / "scenario_incidente_multietapa.json"),
    )
    parser.add_argument("--session-id")
    parser.add_argument(
        "--memory-db",
        default=str(ROOT / ".corepulse_agent" / "memory.sqlite3"),
    )
    parser.add_argument(
        "--output-dir",
        default=str(ROOT / ".corepulse_agent" / "reports"),
    )
    parser.add_argument("--reset-memory", action="store_true")
    parser.add_argument("--evidence", help="Ruta del JSON completo; por defecto se guarda en evidence/ep2/ejecuciones/.")
    parser.add_argument("--trace-log", type=Path, help="JSONL de observabilidad EP3, sin contenido del usuario.")
    parser.add_argument("--json", action="store_true", help="Muestra el JSON completo en lugar del resumen de consola.")
    args = parser.parse_args()

    memory_db = Path(args.memory_db)
    if args.reset_memory and memory_db.exists():
        memory_db.unlink()

    from corepulse_ai.agent.semantic import SemanticMemoryUnavailable, get_encoder
    try:
        get_encoder()
    except SemanticMemoryUnavailable as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 4

    provider = make_provider(args.provider)
    kwargs = dict(
        provider=provider,
        knowledge_dir=ROOT / "knowledge" / "corepulse_ai",
        memory_db=memory_db,
        output_dir=Path(args.output_dir),
        observer=TraceRecorder(args.trace_log) if args.trace_log else None,
    )
    try:
        runtime = LangGraphAgentRuntime(**kwargs) if args.framework == "langgraph" else CorePulseAgent(**kwargs)
    except LangGraphUnavailable as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 3

    scenario = load_scenario(args.scenario)
    session_id = args.session_id or scenario.get("session_id") or scenario.get("scenario_id") or "ep2-demo"
    if not args.json:
        print(f"CorePulse-IA | {args.framework} | {args.provider}")
        print(f"Caso: {scenario.get('description') or scenario.get('scenario_id', session_id)}")
    runs = []
    for index, turn in enumerate(scenario["turns"], start=1):
        result = runtime.run(
            turn.get("query", ""),
            dict(turn.get("telemetry") or {}),
            session_id=session_id,
            write_report=turn.get("write_report"),
        )
        runs.append(result)
        if not args.json:
            print_turn_summary(result, index, len(scenario["turns"]))

    aggregate = {
        "scenario_id": scenario.get("scenario_id"),
        "description": scenario.get("description"),
        "framework": args.framework,
        "provider": args.provider,
        "session_id": session_id,
        "turn_count": len(runs),
        "runs": runs,
    }
    serialized = json.dumps(aggregate, ensure_ascii=False, indent=2)
    target = Path(args.evidence) if args.evidence else (
        ROOT / "evidence" / "ep2" / "ejecuciones"
        / f"demo_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')}.json"
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(serialized, encoding="utf-8")
    if args.json:
        print(serialized)
        print(f"Evidencia completa: {target}", file=sys.stderr)
    else:
        valid_count = sum(bool(run['pipeline']['validation']['valid']) for run in runs)
        print(f"\nResultado: {valid_count}/{len(runs)} turnos con validación correcta.")
        print(f"Evidencia completa: {target}")

    valid = bool(runs) and all(run.get("pipeline", {}).get("validation", {}).get("valid")
                              and all(tool["success"] for tool in run["tool_trace"]) for run in runs)
    return 0 if valid else 2


if __name__ == "__main__":
    raise SystemExit(main())
