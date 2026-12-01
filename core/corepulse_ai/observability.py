"""Trazas locales optativas. El registro contiene exclusivamente campos técnicos."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
import json
from pathlib import Path
from threading import Lock
from time import perf_counter_ns, process_time_ns
from uuid import uuid4
import warnings


class TraceRecorder:
    """Un archivo por ejecución de la CLI o campaña, compartido por sus turnos."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = Lock()
        self.write_errors = 0

    def write(self, event: dict) -> None:
        with self.lock:
            try:
                with self.path.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps(event, ensure_ascii=True, allow_nan=False) + "\n")
            except OSError:
                self.write_errors += 1
                if self.write_errors == 1:
                    warnings.warn("El registro de observabilidad no está disponible.", RuntimeWarning)


_active: ContextVar[tuple[TraceRecorder, str, int] | None] = ContextVar("ep3_trace", default=None)
_parent: ContextVar[str | None] = ContextVar("ep3_parent", default=None)


@contextmanager
def span(name: str):
    active = _active.get()
    if active is None:
        yield {}
        return
    recorder, active_id, trace_start = active
    span_id = uuid4().hex[:16]
    parent_id = _parent.get()
    parent_token = _parent.set(span_id)
    started_at = datetime.now(timezone.utc).isoformat()
    started = perf_counter_ns()
    cpu_started = process_time_ns()
    fields = {}
    try:
        yield fields
    except Exception:
        fields["status"] = "exception"
        raise
    finally:
        duration = (perf_counter_ns() - started) / 1e6
        cpu_ms = (process_time_ns() - cpu_started) / 1e6
        _parent.reset(parent_token)
        recorder.write({
            "schema": 1, "trace_id": active_id, "span_id": span_id,
            "parent_span_id": parent_id, "stage": name, "started_at_utc": started_at,
            "offset_ms": round((started - trace_start) / 1e6, 4),
            "duration_ms": round(duration, 4), "process_cpu_ms": round(cpu_ms, 4),
            "status": "ok", **fields,
        })


def observed_run(recorder, framework, provider, execute):
    if recorder is None:
        return execute()
    trace_id = uuid4().hex
    token = _active.set((recorder, trace_id, perf_counter_ns()))
    parent_token = _parent.set(None)
    try:
        with span("agent.run") as fields:
            fields.update(framework=framework, provider=provider if provider in
                          {"mock", "groq", "ollama", "fault_injected"} else "custom")
            result = execute()
            pipeline = result["pipeline"]
            failures = sum(not tool["success"] for tool in result["tool_trace"])
            valid = pipeline["validation"]["valid"]
            fields.update(
                route=result["plan"]["route"], priority=result["plan"]["priority"],
                validation_ok=valid, tool_failures=failures,
                generation_attempts=pipeline["generation_attempts"],
                status="validation_rejected" if not valid else "tool_error" if failures else "ok",
            )
        return result
    finally:
        _parent.reset(parent_token)
        _active.reset(token)
