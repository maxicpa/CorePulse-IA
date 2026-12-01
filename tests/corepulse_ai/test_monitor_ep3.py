import json

from tools.monitorear_ep3 import WINDOW_TRACES, read_window


def event(trace=1, stage="intake", **fields):
    return {
        "schema": 1, "trace_id": f"{trace:032x}", "span_id": f"{trace:016x}",
        "parent_span_id": None, "stage": stage, "status": "ok",
        "started_at_utc": "2026-11-30T01:56:31+00:00",
        "duration_ms": 2.1, "process_cpu_ms": 1.4, "offset_ms": 0,
        **fields,
    }


def line(record):
    return json.dumps(record).encode() + b"\n"


def test_waits_for_file_and_closes_only_after_completed_root(tmp_path):
    path = tmp_path / "traces.jsonl"
    assert read_window(path) == {"source": "waiting", "traces": [], "discarded_lines": 0}
    root = line(event(stage="agent.run", provider="mock"))
    path.write_bytes(line(event(span_id="abcdef0123456789")) + root[:-1])
    result = read_window(path)
    assert result["source"] == "ready" and result["discarded_lines"] == 0
    assert result["traces"][0]["root"] is None and len(result["traces"][0]["spans"]) == 1
    with path.open("ab") as stream:
        stream.write(b"\n")
    assert read_window(path)["traces"][0]["root"]["provider"] == "mock"


def test_bounded_window_recovers_lines_after_cut(tmp_path):
    path = tmp_path / "traces.jsonl"
    root = line(event(trace=2, stage="agent.run", status="exception"))
    path.write_bytes(line(event()) + root)
    traces = read_window(path, budget=len(root) + 7)["traces"]
    assert len(traces) == 1 and traces[0]["root"]["status"] == "exception"
    assert read_window(path, budget=len(root))["traces"] == traces


def test_allowlisted_projection_and_bad_line(tmp_path):
    path = tmp_path / "traces.jsonl"
    path.write_bytes(b"invalid json\n" +
                     line(event(stage="agent.run", prompt="PRIVATE", provider="PRIVATE")))
    output = read_window(path)
    assert output["discarded_lines"] == 1
    assert "PRIVATE" not in json.dumps(output)
    assert "provider" not in output["traces"][0]["root"]


def test_only_recent_traces_returned(tmp_path):
    path = tmp_path / "traces.jsonl"
    path.write_bytes(b"".join(line(event(trace=idx)) for idx in range(WINDOW_TRACES + 2)))
    traces = read_window(path)["traces"]
    assert len(traces) == WINDOW_TRACES
    assert traces[0]["trace_id"] == f"{WINDOW_TRACES + 1:032x}"
    assert traces[-1]["trace_id"] == f"{2:032x}"
