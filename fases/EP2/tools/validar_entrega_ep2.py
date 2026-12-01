"""Genera pruebas y evidencias reproducibles para las instrucciones visibles de EP2."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--real", action="store_true", help="Incluye demos Groq con la configuración existente.")
    args = parser.parse_args()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output = ROOT / "evidence/ep2" / f"entrega_{stamp}"
    output.mkdir(parents=True, exist_ok=True)
    config = output / "mock_config.env"
    config.write_text("GROQ_API_KEY=\nGROQ_MODEL=openai/gpt-oss-120b\n", encoding="utf-8")
    steps = []

    def execute(name, arguments, *, real=False, timeout=180):
        env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        if not real:
            env.update(COREPULSE_AI_ENV_FILE=str(config), GROQ_API_KEY="")
        print(f"Ejecutando {name}...", flush=True)
        process = subprocess.run([sys.executable, *map(str, arguments)], cwd=ROOT, env=env,
                                 capture_output=True, timeout=timeout)
        (output / f"{name}.txt").write_bytes(process.stdout + process.stderr)
        steps.append({"name": name, "exit_code": process.returncode, "arguments": list(map(str, arguments))})
        print(f"  {'PASS' if process.returncode == 0 else 'FAIL'}", flush=True)
        if process.returncode:
            print((process.stdout + process.stderr).decode("utf-8", errors="replace")[-2000:])
        return process.returncode == 0

    if not execute("semantic_model", [ROOT / "tools/preparar_memoria_semantica.py", "--offline"]):
        return 2

    execute("pytest", ["-m", "pytest", "-q", "--basetemp", ROOT / ".corepulse_agent" / f"pytest_{stamp}"])
    for label, script, source in [
        ("self_check_ep1", "isy0101_self_check.py", "evidence/pruebas/self_check.json"),
        ("self_check_ep2", "isy0101_ep2_self_check.py", "evidence/ep2/pruebas/self_check.json")]:
        if execute(label, [ROOT / "tools" / script]):
            (output / f"{label}.json").write_bytes((ROOT / source).read_bytes())

    for provider in (["mock", "groq"] if args.real else ["mock"]):
        for case, scenario in [
            ("multietapa", "scenario_incidente_multietapa.json"), ("na", "scenario_sensor_na.json"),
            ("memoria_inicio", "scenario_memoria_inicio.json"), ("memoria_retomar", "scenario_memoria_retomar.json")]:
            name = f"{provider}_{case}"
            db_name = f"{provider}_memoria" if case.startswith("memoria_") else name
            target = output / f"{name}.json"
            success = execute(name, [ROOT / "tools/corepulse_agent_cli.py", "--framework", "langgraph",
                "--provider", provider, "--scenario", ROOT / "examples/agent" / scenario,
                "--memory-db", output / db_name / "memory.sqlite3", "--output-dir", output / name / "reports",
                "--evidence", target], real=provider == "groq")
            if success:
                data = json.loads(target.read_text(encoding="utf-8"))
                for run in data["runs"]:
                    assert run["pipeline"]["validation"]["valid"]
                    content = {k: v for k, v in run.items() if k != "run_sha256"}
                    assert run["run_sha256"] == hashlib.sha256(json.dumps(
                        content, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")).hexdigest()
                if case == "memoria_retomar":
                    resumed = data["runs"][0]
                    assert not resumed["memory_context"]["short_term"]
                    assert "LAB-VALPO-17" in json.dumps(resumed["pipeline"]["conversation_context"])
                    assert resumed["pipeline"]["measured_data"]["cpu_temperature"] == "N/A"

    execute("semantic_retrieval", [ROOT / "tools/demo_memoria_semantica_ep2.py", "--evidence", output / "semantic_retrieval.json"])

    result = {"generated_at_utc": datetime.now(timezone.utc).isoformat(),
              "all_passed": all(s["exit_code"] == 0 for s in steps), "steps": steps,
              "evidence_directory": str(output.relative_to(ROOT))}
    (output / "resultados.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if result["all_passed"]:
        (ROOT / "evidence/ep2/ultima_validacion.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nResultado: {'PASS' if result['all_passed'] else 'FAIL'}\nEvidencias: {output}")
    return 0 if result["all_passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
