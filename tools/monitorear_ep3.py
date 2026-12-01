"""Sirve un monitor local de los spans que escribe el agente."""
from __future__ import annotations

import argparse
from datetime import datetime
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
WINDOW_BYTES = 1024 * 1024
WINDOW_TRACES = 50
ASSETS = {
    "/": ("live.html", "text/html"),
    "/live.html": ("live.html", "text/html"),
    "/live.js": ("live.js", "text/javascript"),
    "/dashboard.css": ("dashboard.css", "text/css"),
    "/index.html": ("index.html", "text/html"),
    "/dashboard.js": ("dashboard.js", "text/javascript"),
    "/antes.js": ("antes.js", "text/javascript"),
    "/data.js": ("data.js", "text/javascript"),
}
IDENTIFIER = re.compile(r"[0-9a-f]{16}|[0-9a-f]{32}")
STAGES = frozenset({
    "agent.run", "intake", "memory_recall", "planning", "consult_telemetry",
    "consult_knowledge", "reason_conditions", "review", "high_review",
    "standard_review", "verification_review", "llm_interpretation", "rag.retrieve",
    "llm.generate", "llm.validate", "write_case_report", "memory_persist",
    "memory.embed", "memory.sqlite_insert", "finalize",
})
VALUES = {
    "framework": {"corepulse-native", "langgraph"},
    "provider": {"mock", "groq", "ollama", "fault_injected", "custom"},
    "route": {"cpu", "gpu", "memory", "storage", "network", "system", "general"},
    "priority": {"normal", "medium", "high", "verification_required"},
}
STATUSES = {"ok", "exception", "tool_error", "validation_rejected", "policy_blocked"}


def project_span(raw: dict) -> dict:
    """Construye la vista permitida por el monitor a partir de una línea JSONL."""
    if not isinstance(raw, dict) or raw.get("schema") != 1:
        raise ValueError("Esquema inválido")
    event = {}
    for key in ("trace_id", "span_id", "parent_span_id"):
        val = raw[key]
        if key == "parent_span_id" and val is None:
            event[key] = None
            continue
        if not isinstance(val, str) or not IDENTIFIER.fullmatch(val):
            raise ValueError("Identificador inválido")
        event[key] = val
    for key, allowed in (("stage", STAGES), ("status", STATUSES)):
        val = raw[key]
        if not isinstance(val, str) or val not in allowed:
            raise ValueError("Valor fuera del contrato")
        event[key] = val
    start = datetime.fromisoformat(raw["started_at_utc"])
    if start.tzinfo is None:
        raise ValueError("Hora sin zona")
    event["started_at_utc"] = start.isoformat()
    for key in ("duration_ms", "process_cpu_ms", "offset_ms"):
        val = raw.get(key)
        if isinstance(val, (float, int)) and not isinstance(val, bool) and math.isfinite(val) and val >= 0:
            event[key] = val
        elif key != "offset_ms":
            raise ValueError("Métrica inválida")
    for key, allowed in VALUES.items():
        val = raw.get(key)
        if isinstance(val, str) and val in allowed:
            event[key] = val
    for key in ("attempt", "error_count", "warning_count", "generation_attempts", "tool_failures"):
        val = raw.get(key)
        if type(val) is int and 0 <= val <= 10_000:
            event[key] = val
    return event


def read_window(path: Path, budget: int = WINDOW_BYTES) -> dict:
    try:
        with path.open("rb") as stream:
            end = stream.seek(0, 2)
            start = max(0, end - budget)
            if start:
                stream.seek(start - 1)
                at_boundary = stream.read(1) == b"\n"
            else:
                stream.seek(0)
                at_boundary = True
            lines = stream.read(end - start).split(b"\n")
    except FileNotFoundError:
        return {"source": "waiting", "traces": [], "discarded_lines": 0}
    # La última porción puede ser una escritura que todavía no se ha completado.
    traces = {}
    discarded = 0
    for line in lines[0 if at_boundary else 1:-1]:
        try:
            event = project_span(json.loads(line))
        except (ValueError, KeyError, TypeError, OverflowError):
            discarded += 1
            continue
        trace = traces.setdefault(event["trace_id"], {"trace_id": event["trace_id"], "root": None, "spans": []})
        if event["stage"] == "agent.run":
            trace["root"] = event
        else:
            trace["spans"].append(event)
    for trace in traces.values():
        trace["spans"].sort(key=lambda event: (event.get("offset_ms", 0), event["started_at_utc"]))
    return {"source": "ready", "traces": list(reversed(list(traces.values())[-WINDOW_TRACES:])),
            "discarded_lines": discarded}


class MonitorHandler(BaseHTTPRequestHandler):
    def __init__(self, *args, trace_file, **kwargs):
        self.trace_file = trace_file
        super().__init__(*args, **kwargs)

    def do_GET(self):
        if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
            self.send_error(403)
            return
        route = urlsplit(self.path).path
        if route == "/api/live":
            try:
                payload = read_window(self.trace_file)
            except OSError:
                self.send_error(503)
                return
            body = json.dumps(payload, allow_nan=False, separators=(",", ":")).encode()
            content_type = "application/json"
        elif route in ASSETS:
            filename, content_type = ASSETS[route]
            body = (ROOT / "dashboard" / filename).read_bytes()
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace-log", type=Path, default=ROOT / ".corepulse_agent/ep3-trace.jsonl")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Puerto fuera de rango.")
    with ThreadingHTTPServer(("127.0.0.1", args.port),
                             partial(MonitorHandler, trace_file=args.trace_log.resolve())) as server:
        print(f"Monitor local: http://127.0.0.1:{server.server_port}/", flush=True)
        print(f"Leyendo: {args.trace_log.resolve()}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
