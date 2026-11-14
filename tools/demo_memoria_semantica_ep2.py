"""Demuestra recuperación por significado entre procesos, con embeddings locales reales."""
from pathlib import Path
import argparse
import json
import subprocess
import sys
import uuid
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "core"))
from corepulse_ai.agent.memory import LongTermMemory, _tokens
from corepulse_ai.agent.langgraph_runtime import LangGraphAgentRuntime
from corepulse_ai.providers import MockProvider

CASE = "La portátil se apaga por sobrecalentamiento durante cargas intensivas. Equipo: TALLER-SEM-01."
QUERY = "El ordenador se calienta demasiado y termina apagándose."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", default=str(ROOT / "evidence/ep2/semantica/demo_semantica.json"))
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--db")
    parser.add_argument("--session")
    parser.add_argument("--expected-id", type=int)
    args = parser.parse_args()
    target = Path(args.evidence).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    if args.resume:
        runtime = LangGraphAgentRuntime(MockProvider(), ROOT / "knowledge/corepulse_ai",
                    memory_db=args.db, output_dir=target.parent / "reports")
        run = runtime.run(QUERY, {"cpu_usage": 96, "cpu_temperature": "N/A"},
                          session_id=args.session, write_report=True)
        context = run["memory_context"]
        assert not context["short_term"]
        assert context["long_term"][0]["memory_id"] == args.expected_id
        assert "TALLER-SEM-01" in json.dumps(run["pipeline"]["conversation_context"])
        assert run["pipeline"]["measured_data"]["cpu_temperature"] == "N/A"
        assert run["pipeline"]["validation"]["valid"]
        assert not (_tokens(CASE) & _tokens(QUERY))
        assert context["retrieval"]["method"] == "semantic"
        result = {"valid": True, "case": CASE, "query": QUERY, "shared_tokens": [],
                  "expected_memory_id": args.expected_id, "process_restart": True,
                  "embedding_provider": "fastembed_local_real", "interpretation_provider": "mock", "run": run}
        target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Proceso nuevo: 0 eventos recientes; antecedente TALLER-SEM-01 recuperado.")
        print(f"Palabras comunes: 0. Similitud coseno: {context['long_term'][0]['similarity_score']:.3f}.")
        print("Temperatura actual N/A conservada; informe Markdown generado.")
        print("PASS: embeddings reales locales y contexto incorporado al agente.")
        return 0
    token = uuid.uuid4().hex[:10]
    db = target.parent / f"memoria_semantica_{token}.sqlite3"
    session = f"SEM-{token}"
    memory = LongTermMemory(db)
    expected = memory.add(session, "case_turn", CASE)
    memory.add(session, "case_turn", "La impresora atasca papel al recibir documentos.")
    memory.add("OTRA-SESION", "case_turn", CASE)
    print("Primer proceso: se guardó el caso térmico y un antecedente distractor.", flush=True)
    process = subprocess.run([sys.executable, __file__, "--resume", "--db", str(db),
            "--session", session, "--expected-id", str(expected), "--evidence", str(target)],
            cwd=ROOT, timeout=90)
    if process.returncode == 0:
        print(f"Evidencia: {target}")
    return process.returncode


if __name__ == "__main__":
    raise SystemExit(main())
