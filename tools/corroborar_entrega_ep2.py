"""Comprueba las evidencias guardadas y los archivos finales, sin llamar al LLM."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def local_path(recorded):
    """Resuelve también las rutas históricas de una entrega copiada a otro equipo."""
    value = str(recorded).replace("\\", "/")
    if "/evidence/" in value:
        return ROOT / "evidence" / value.split("/evidence/", 1)[1]
    path = Path(recorded)
    return path if path.is_absolute() else ROOT / path


def main():
    latest = json.loads((ROOT / "evidence/ep2/ultima_validacion.json").read_text(encoding="utf-8"))
    assert latest["all_passed"] and all(s["exit_code"] == 0 for s in latest["steps"]), "La última ejecución contiene fallos."
    folder = ROOT / latest["evidence_directory"]
    test_log = (folder / "pytest.txt").read_text(encoding="utf-8")
    tests = re.search(r"(\d+) passed", test_log)
    assert tests, "No se encontró un resultado de pytest aprobado."
    ep1 = json.loads((folder / "self_check_ep1.json").read_text(encoding="utf-8"))
    ep2 = json.loads((folder / "self_check_ep2.json").read_text(encoding="utf-8"))
    assert ep1["all_passed"] and all(c["status"] == "PASS" for c in ep2), "Self-check incompleto."
    print(f"[PASS] Pruebas: {tests.group(1)} aprobadas; self-checks EP1 y EP2 correctos.")

    providers = [p for p in ("mock", "groq") if (folder / f"{p}_multietapa.json").exists()]
    assert "mock" in providers
    turns = 0
    cases = []
    for provider in providers:
        for case in ("multietapa", "na", "memoria_inicio", "memoria_retomar"):
            source = folder / f"{provider}_{case}.json"
            data = json.loads(source.read_text(encoding="utf-8"))
            assert data["framework"] == "langgraph" and data["provider"] == provider
            runs = data["runs"]
            assert data["turn_count"] == len(runs) and runs
            for run in runs:
                assert run["pipeline"]["validation"]["valid"], source.name
                assert all(t["success"] for t in run["tool_trace"]), source.name
                assert all(s["status"] == "done" for s in run["plan"]["steps"]), source.name
                assert run["pipeline"]["provider"]["real_llm"] == (provider == "groq")
                payload = {k: v for k, v in run.items() if k != "run_sha256"}
                digest = hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")).hexdigest()
                assert digest == run["run_sha256"], f"Hash alterado: {source.name}"
                path = run["agent"]["orchestration_path"]
                assert path[:3] == ["intake", "memory_recall", "planning"] and path[-1] == "finalize"
                for artifact in run["artifacts"]:
                    assert local_path(artifact["path"]).is_file(), f"Falta informe: {artifact['path']}"
                db = next(t["output"]["db"] for t in run["tool_trace"] if t["tool"] == "memory_persist")
                with closing(sqlite3.connect(local_path(db).as_uri() + "?mode=ro", uri=True)) as con:
                    assert con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            if case == "multietapa":
                assert [r["plan"]["priority"] for r in runs] == ["normal", "high", "medium"]
                assert runs[1]["memory_context"]["short_term"] and runs[2]["artifacts"]
            if case in {"na", "memoria_retomar"}:
                assert runs[0]["pipeline"]["measured_data"]["cpu_temperature"] == "N/A"
                assert runs[0]["plan"]["priority"] == "verification_required"
            if case == "memoria_retomar":
                assert not runs[0]["memory_context"]["short_term"] and runs[0]["memory_context"]["long_term"]
                assert "LAB-VALPO-17" in json.dumps(runs[0]["pipeline"]["conversation_context"])
            turns += len(runs)
            cases.append({"file": source.name, "turns": len(runs), "bytes": source.stat().st_size})
            print(f"[PASS] {provider} / {case}: decisiones, memoria, herramientas, artefactos y SHA256.")

    semantic_path = folder / "semantic_retrieval.json"
    assert semantic_path.is_file(), "Falta la evidencia de recuperación semántica de IE4."
    semantic = json.loads(semantic_path.read_text(encoding="utf-8"))
    assert semantic["valid"] and not semantic["shared_tokens"] and semantic["process_restart"]
    sem_run = semantic["run"]
    assert not sem_run["memory_context"]["short_term"]
    retrieval = sem_run["memory_context"]["retrieval"]
    assert retrieval["method"] == "semantic" and retrieval["dimensions"] == 384
    assert sem_run["memory_context"]["long_term"][0]["memory_id"] == semantic["expected_memory_id"]
    assert "TALLER-SEM-01" in json.dumps(sem_run["pipeline"]["conversation_context"])
    assert sem_run["pipeline"]["measured_data"]["cpu_temperature"] == "N/A"
    payload = {k:v for k,v in sem_run.items() if k != "run_sha256"}
    assert hashlib.sha256(json.dumps(payload,ensure_ascii=False,sort_keys=True,default=str).encode()).hexdigest() == sem_run["run_sha256"]
    for artifact in sem_run["artifacts"]:
        assert local_path(artifact["path"]).is_file()
    print("[PASS] IE4: embeddings reales, paráfrasis sin palabras comunes y reinicio de proceso.")

    pdf = ROOT / "documentos/Informe_EP2_CorePulse_IA.pdf"
    content = pdf.read_bytes()
    assert content.startswith(b"%PDF-")
    # El generador ReportLab conserva sus objetos /Page sin object streams.
    pages = len(re.findall(rb"/Type\s*/Page\b", content))
    assert 1 <= pages <= 5, f"El informe tiene {pages} páginas."
    ppt = ROOT / "documentos/Presentacion_EP2_CorePulse_IA.pptx"
    with ZipFile(ppt) as archive:
        assert archive.testzip() is None
        slides = [n for n in archive.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
        notes = [n for n in archive.namelist() if re.fullmatch(r"ppt/notesSlides/notesSlide\d+\.xml", n)]
        assert len(slides) == 12 and len(notes) == 12, "Presentación o notas incompletas."
    print(f"[PASS] Informe PDF: {pages} páginas. PPTX: {len(slides)} diapositivas con notas.")
    required = ["README.md", "COMO_CORROBORAR_EP2.md", "docs/prueba2/matriz_pauta_codigo_ep2.md",
                "docs/prueba2/arquitectura_orquestacion.md", "docs/prueba2/referencias_apa.md",
                "docs/prueba2/boceto_agente.md", "docs/prueba2/guion_presentacion_10_min.md"]
    assert all((ROOT / name).is_file() for name in required), "Falta documentación de entrega."
    result = {"all_passed": True, "tests_passed": int(tests.group(1)), "providers": providers,
              "cases": cases, "turns": turns, "pdf_pages": pages, "pptx_slides": len(slides), "semantic_retrieval": True,
              "validation_directory": latest["evidence_directory"],
              "scope": "Evidencias y estructura de archivos; revisión visual y ensayo oral son comprobaciones adicionales."}
    (ROOT / "evidence/ep2/corroboracion_entrega.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nRESULTADO: PASS ({len(cases)} escenarios, {turns} turnos).")
    if "groq" not in providers:
        print("La última validación fue mock. Para incluir Groq: python tools\\validar_entrega_ep2.py --real")


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, OSError, ValueError, KeyError, StopIteration, sqlite3.Error) as exc:
        print(f"RESULTADO: FAIL — {exc}", file=sys.stderr)
        raise SystemExit(2)
