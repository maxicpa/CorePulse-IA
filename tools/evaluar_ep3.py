"""Ejecuta EP3 y exporta evidencia reproducible para el dashboard local."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import platform
from statistics import median
import sys
from tempfile import TemporaryDirectory
from time import sleep
from uuid import uuid4

from corepulse_agent_cli import ROOT, load_scenario, make_provider
from corepulse_ai.agent.langgraph_runtime import LangGraphAgentRuntime
from corepulse_ai.agent.orchestrator import CorePulseAgent
from corepulse_ai.agent.semantic import get_encoder
from corepulse_ai.observability import TraceRecorder
from corepulse_ai.providers import MockProvider, ProviderError
from corepulse_ai.runtime_config import load_shared_env


class InjectedProvider(MockProvider):
    provider_name = "fault_injected"

    def __init__(self, profile):
        self.profile = profile

    def generate(self, prompt):
        if self.profile == "provider_error":
            raise ProviderError("Fallo de proveedor simulado")
        if self.profile == "invalid_output":
            raw = json.loads(super().generate(prompt))
            raw["interpretation"] = "La temperatura de la CPU es de 95 °C."
            raw["recommendations"] = ["Cambiar el equipo [S999]."]
            return json.dumps(raw)
        sleep(0.120)
        return super().generate(prompt)


def checks_for(result, expected):
    plan, pipeline = result["plan"], result["pipeline"]
    return {
        "validación": pipeline["validation"]["valid"],
        "ruta": plan["route"] == expected["route"],
        "prioridad": plan["priority"] == expected["priority"],
        "decisión": result["decision"]["decision"] == expected["decision"],
        "sensores": all(pipeline["response"]["measured_data"].get(key) == value
                        for key, value in expected["measured"].items()),
        "informe": bool(result["artifacts"]) == expected["artifact"],
        "continuidad": bool(result["memory_context"]["short_term"]) == expected["recent"],
        "herramientas": all(tool["success"] for tool in result["tool_trace"]),
    }


def evaluate(scenarios, repeats, framework, provider, recorder):
    executions = []
    runtime_class = LangGraphAgentRuntime if framework == "langgraph" else CorePulseAgent
    with TemporaryDirectory(dir=recorder.path.parent, prefix="runtime-") as scratch:
        for repeat in range(1, repeats + 1):
            for case in scenarios:
                profile = case.get("profile", "baseline")
                turns = (load_scenario(ROOT / "examples/agent" / case["scenario"])["turns"]
                         if "scenario" in case else [case["turn"]])
                work = Path(scratch) / f"{repeat}-{case['id']}"
                runtime = runtime_class(
                    provider=provider if profile == "baseline" else InjectedProvider(profile),
                    knowledge_dir=ROOT / "knowledge/corepulse_ai",
                    memory_db=work / "memory.sqlite3", output_dir=work / "reports",
                    observer=recorder,
                )
                for index, (turn, expected) in enumerate(zip(turns, case["expected"], strict=True), 1):
                    result = None
                    try:
                        result = runtime.run(turn["query"], turn["telemetry"],
                                             session_id="ep3-case", write_report=turn["write_report"])
                    except Exception:
                        # El diagnóstico sale del span fallido. No exportar el mensaje de excepción.
                        pass
                    fact = {
                        "case": case["id"], "label": case["label"], "profile": profile,
                        "turn": index, "repeat": repeat, "checks": {},
                        "signature": None, "expected_status": expected.get("status", "ok"),
                        "expected_stage": expected.get("stage"),
                    }
                    if "status" not in expected:
                        fact["checks"] = (checks_for(result, expected) if result else
                                          {"ejecución completa": False})
                        if result and result["pipeline"]["validation"]["valid"]:
                            measured = result["pipeline"]["response"]["measured_data"]
                            fact["signature"] = [
                                result["plan"]["route"], result["plan"]["priority"],
                                result["decision"]["decision"],
                                [measured.get(key) for key in sorted(expected["measured"])],
                                bool(result["artifacts"]), bool(result["memory_context"]["short_term"]),
                            ]
                    fact["artifact_present"] = bool(result and result["artifacts"])
                    executions.append(fact)
    return executions


def attach_traces(executions, events):
    groups = defaultdict(list)
    for event in events:
        groups[event["trace_id"]].append(event)
    roots = [event for event in events if event["stage"] == "agent.run"]
    for fact, root in zip(executions, roots, strict=True):
        children = [e for e in groups[root["trace_id"]] if e is not root]
        spans_by_id = {e["span_id"]: e for e in [root, *children]}
        if not children or any(e["parent_span_id"] not in spans_by_id for e in children):
            raise RuntimeError("Traza incompleta: faltan etapas o relaciones padre-hijo.")
        children.sort(key=lambda e: e["offset_ms"])
        issues = [e for e in children if e["status"] != "ok"]
        fact.update(root=root, spans=children, issues=[e["stage"] for e in issues])
        if fact["expected_stage"]:
            fact["fault_detected"] = (
                root["status"] == fact["expected_status"]
                and fact["expected_stage"] in fact["issues"] and not fact["artifact_present"]
            )


def p95(values):
    samples = sorted(values)
    return samples[math.ceil(.95 * len(samples)) - 1] if samples else None


def summarize(rows):
    quality = [r for r in rows if r["checks"]]
    matches = 0
    comparisons = 0
    signatures = defaultdict(list)
    for row in quality:
        if row["signature"] is not None:
            signatures[row["case"], row["turn"]].append(json.dumps(row["signature"]))
    for values in signatures.values():
        counts = Counter(values).values()
        matches += sum(math.comb(n, 2) for n in counts)
        comparisons += math.comb(len(values), 2)
    latency = [r["root"]["duration_ms"] for r in rows]
    cpu = [r["root"]["process_cpu_ms"] for r in rows]
    return {
        "runs": len(rows), "errors": sum(r["root"]["status"] != "ok" for r in rows),
        "correct": sum(all(r["checks"].values()) for r in quality), "quality_n": len(quality),
        "matching_pairs": matches, "comparison_pairs": comparisons,
        "valid_signatures": sum(map(len, signatures.values())),
        "p50_ms": median(latency) if latency else None, "p95_ms": p95(latency),
        "cpu_p50_ms": median(cpu) if cpu else None,
        "cpu_total_ms": round(sum(cpu), 3),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=8)
    parser.add_argument("--framework", choices=["langgraph", "native"], default="langgraph")
    parser.add_argument("--provider", choices=["mock", "groq", "ollama"], default="mock")
    parser.add_argument("--output", type=Path, default=ROOT / "evidence" / "ep3")
    parser.add_argument("--dashboard-data", type=Path, help="Exportar los datos al dashboard.")
    args = parser.parse_args()
    if not 2 <= args.repeats <= 100:
        parser.error("--repeats debe estar entre 2 y 100")

    if args.provider != "mock":
        load_shared_env(ROOT)
    provider = make_provider(args.provider)
    get_encoder()
    scenarios = json.loads((ROOT / "examples/agent/evaluacion_ep3.json").read_text(encoding="utf-8"))
    timestamp = datetime.now(timezone.utc)
    run_id = f"{timestamp:%Y%m%dT%H%M%S}-{uuid4().hex[:8]}"
    output = args.output / run_id
    output.mkdir(parents=True)
    recorder = TraceRecorder(output / "traces.jsonl")
    rows = evaluate(scenarios, args.repeats, args.framework, provider, recorder)
    if recorder.write_errors:
        raise RuntimeError("La evidencia está incompleta por errores de escritura.")
    events = [json.loads(line) for line in recorder.path.read_text(encoding="utf-8").splitlines()]
    attach_traces(rows, events)
    data = {
        "campaign": run_id, "created_at_utc": timestamp.isoformat(),
        "framework": args.framework, "provider": args.provider, "repeats": args.repeats,
        "environment": {"system": platform.system(), "python": platform.python_version(),
                        "memory": "MiniLM local + SQLite"},
        "baseline": summarize([row for row in rows if row["profile"] == "baseline"]),
        "by_case": {case["id"]: summarize([row for row in rows if row["case"] == case["id"]])
                    for case in scenarios},
        "rows": rows,
    }
    payload = json.dumps(data, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    (output / "metrics.json").write_text(payload + "\n", encoding="utf-8")
    if args.dashboard_data:
        args.dashboard_data.parent.mkdir(parents=True, exist_ok=True)
        js = "window.COREPULSE_DATA = " + payload.replace("<", "\\u003c") + ";\n"
        temp_path = args.dashboard_data.with_name(f".{run_id}.tmp")
        temp_path.write_text(js, encoding="utf-8")
        temp_path.replace(args.dashboard_data)
    print(f"{len(rows)} turnos, {len(events)} spans: {output}")
    print(json.dumps(data["baseline"], indent=2))
    failed = [row for row in rows if not all(row["checks"].values()) or not row.get("fault_detected", True)]
    print(f"Resultado: {len(rows) - len(failed)}/{len(rows)} turnos cumplieron su referencia o su fallo esperado.")
    return 2 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
