"""Baseline thủ công tự động `base-manual-auto` (task-04 tuần 17).

Trace dựng tay bằng helper của `test_graph` (schema span thật), log bằng `LOG_SCHEMA`, metric bằng
`METRIC_SCHEMA`; kết quả kiểm bằng schema/luật ranking và harness RCA (task-02).
"""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

import pyarrow.parquet as pq
import pytest
from test_graph import T0, Trace, _write_artifact

from aiops_training.cli import main
from aiops_training.evaluation.rca.harness import diagnosis_cost, summarize_cost
from aiops_training.rca.baselines import causal_incident
from aiops_training.rca.manual import (
    LOG_QUERY,
    METRIC_QUERY,
    TRACE,
    deepest_client,
    load_manual_config,
    run_manual,
    to_result,
    trace_order,
)
from aiops_training.rca.schema import ranking_violations, schema_errors
from aiops_training.telemetry.schema import LOG_SCHEMA, METRIC_SCHEMA, to_table

DETECTED = T0 + timedelta(seconds=500)


@pytest.fixture(scope="module")
def config():
    return load_manual_config()


def incident(symptom: str = "gateway"):
    return causal_incident(
        {
            "incident_id": "inc-1",
            "detected_at": DETECTED.isoformat().replace("+00:00", "Z"),
            "estimated_start_time": (T0 + timedelta(seconds=400))
            .isoformat()
            .replace("+00:00", "Z"),
            "first_symptom": {"service": symptom, "signal": "x", "window_start": "x"},
        }
    )


def write_logs(directory: Path, rows: list[dict]) -> None:
    pq.write_table(to_table(rows, LOG_SCHEMA), directory / "logs.parquet")


def log_row(service: str, trace_id: str, offset: float, level: str = "error") -> dict:
    return {
        "run_id": "run-graph",
        "timestamp": T0 + timedelta(seconds=offset),
        "level": level,
        "service_name": service,
        "trace_id": trace_id,
        "event": "job.failed",
        "schema_version": "telemetry.v2",
        "quality_flags": [],
    }


def red_rows(service: str, status_class: str, values: list[float]) -> list[dict]:
    return [
        {
            "run_id": "run-graph",
            "timestamp": T0 + timedelta(seconds=5 * step),
            "metric_name": "http_server_request_count_total",
            "metric_kind": "counter",
            "service_name": service,
            "service_instance_id": f"{service}-1",
            "http_route_template": "/api/v1/x",
            "http_method": "GET",
            "http_status_class": status_class,
            "value": value,
            "schema_version": "telemetry.v2",
            "quality_flags": [],
        }
        for step, value in enumerate(values)
    ]


def sync_trace(at: float, callee: str = "course", slow: float = 2.0) -> Trace:
    trace = Trace(at=at)
    gateway = trace.span("gateway", "server", end_offset=slow)
    trace.call(gateway, callee, end_offset=slow)
    return trace


# --- Đi theo span CLIENT lỗi/chậm sâu nhất ---------------------------------------------------


def test_deepest_client_per_edge_kind(config):
    # sync: gateway → course chậm 2 s.
    sync = sync_trace(420.0)
    assert deepest_client(sync.rows, config)["dependency_identity"] == "gateway-course"
    # async: course → (command) → media-worker → media-minio chậm; span minio sâu hơn span gateway.
    chain = Trace(at=430.0)
    course = chain.call(chain.span("gateway", "server", end_offset=1.5), "course", end_offset=1.5)
    worker = chain.command(
        course,
        "course",
        "media.markdown-usage.synchronize",
        "media-worker",
        "media-worker--synchronize-markdown-media-usage-v1",
    )
    chain.span("media-worker", "client", worker, identity="media-minio", end_offset=1.2)
    span = deepest_client(chain.rows, config)
    assert (span["service_name"], span["dependency_identity"]) == ("media-worker", "media-minio")
    # auth: lấy token lỗi, không có span SERVER phía sau (C6: identity bị dừng).
    auth = Trace(at=440.0)
    gateway = auth.span("gateway", "server", status="error")
    auth.span("gateway", "client", gateway, identity="gateway-identity-token", status="error")
    assert deepest_client(auth.rows, config)["dependency_identity"] == "gateway-identity-token"
    # Không span CLIENT nào lỗi/chậm.
    quiet = sync_trace(450.0, slow=0.1)
    assert deepest_client(quiet.rows, config) is None


def test_run_votes_by_owner_and_stops_at_confirm_votes(tmp_path, config):
    traces = [sync_trace(410.0 + i * 5, "course", slow=1.5 + i * 0.1) for i in range(5)]
    c6 = Trace(at=460.0)
    gateway = c6.span("gateway", "server", status="error")
    c6.span("gateway", "client", gateway, identity="gateway-identity-token", status="error")
    traces.append(c6)
    telemetry = _write_artifact(tmp_path / "t", traces, [])
    run = run_manual(incident(), telemetry, config)
    # Trace lỗi mở trước (identity), rồi trace chậm dài nhất; dừng khi course đủ 3 phiếu.
    kinds = [step["kind"] for step in run.steps]
    assert kinds == [METRIC_QUERY, METRIC_QUERY, TRACE, TRACE, TRACE, TRACE]
    assert dict(run.votes) == {"identity": 1, "course": 3}
    assert [step["leader_after"] for step in run.steps] == [
        None,
        None,
        "identity",
        "identity",
        "course",
        "course",
    ]
    result = to_result(run, _record(), config, "2026-11-30T12:00:00Z")
    assert schema_errors(result) == []
    assert ranking_violations(result, config.candidates) == []
    services = [entry["candidate"]["service"] for entry in result["ranking"]]
    assert services[:2] == ["course", "identity"]
    scores = {entry["candidate"]["service"]: entry["score"] for entry in result["ranking"]}
    # Không chạm trace nào: null, xếp sau theo tie-break.
    assert scores["media"] is None and scores["ai-worker"] is None
    log = result["operation_log"]
    assert (log["N_trace"], log["N_metric_query"], log["N_log_query"]) == (4, 2, 0)
    assert result["ranking"][0]["evidence"][0]["kind"] == "trace"
    # max_traces = 2: dừng sau hai trace dù chưa đủ phiếu.
    short = run_manual(incident(), telemetry, config.with_overrides(max_traces=2))
    assert sum(1 for step in short.steps if step["kind"] == TRACE) == 2


def test_log_query_when_no_client_span_is_flagged(tmp_path, config):
    trace = Trace(at=420.0)
    worker = trace.span("ai-worker", "consumer", end_offset=0.2, status="ok")
    trace.span("ai-worker", "internal", worker, status="error")
    telemetry = _write_artifact(tmp_path / "t", [trace], [])
    write_logs(telemetry, [log_row("ai-worker", trace.trace_id, 420.1)])
    run = run_manual(incident("ai-worker"), telemetry, config)
    assert [step["kind"] for step in run.steps][2:] == [TRACE, LOG_QUERY]
    assert dict(run.votes) == {"ai-worker": 1}
    assert run.steps[-1]["leader_after"] == "ai-worker"
    result = to_result(run, _record(), config, "x")
    assert result["operation_log"]["N_log_query"] == 1
    assert result["ranking"][0]["evidence"][0]["kind"] == "log"


def test_dashboard_fallback_without_flagged_traces(tmp_path, config):
    metrics = [
        *red_rows("media", "2xx", [float(i * 10) for i in range(121)]),
        *red_rows("media", "5xx", [float(i * 5) for i in range(121)]),
        *red_rows("course", "2xx", [float(i * 10) for i in range(121)]),
        *red_rows("course", "5xx", [float(i) for i in range(121)]),
    ]
    telemetry = _write_artifact(tmp_path / "t", [sync_trace(420.0, slow=0.1)], [])
    pq.write_table(to_table(metrics, METRIC_SCHEMA), telemetry / "metrics.parquet")
    run = run_manual(incident(), telemetry, config)
    assert run.fallback and run.votes == {}
    result = to_result(run, _record(), config, "x")
    # Tỉ lệ 5xx: media 5/15 = 1/3, course 1/11.
    assert [entry["candidate"]["service"] for entry in result["ranking"][:2]] == ["media", "course"]
    assert result["ranking"][0]["score"] == pytest.approx(1 / 3)
    assert ranking_violations(result, config.candidates) == []
    assert result["operation_log"]["fallback_dashboard"] is True


def test_trace_order_prefers_symptom_then_errors(config):
    slow_course = sync_trace(410.0, "course", slow=3.0)
    error_media = Trace(at=420.0)
    error_media.call(error_media.span("gateway", "server"), "media", status="error")
    worker = Trace(at=430.0)
    worker.span("ai-worker", "client", None, identity="ai-llm-provider", end_offset=30.0)
    traces = {t.trace_id: t.rows for t in (slow_course, error_media, worker)}
    assert trace_order(traces, "gateway", config) == [
        error_media.trace_id,
        slow_course.trace_id,
        worker.trace_id,
    ]
    assert trace_order(traces, "ai-worker", config)[0] == worker.trace_id


def test_spans_after_detected_at_are_ignored(tmp_path, config):
    late = sync_trace(499.5, slow=2.0)  # kết thúc 501,5 s > detected_at 500 s
    telemetry = _write_artifact(tmp_path / "t", [late], [])
    run = run_manual(incident(), telemetry, config)
    assert run.fallback and not any(step["kind"] == TRACE for step in run.steps)


def _record():
    from aiops_training.rca.baselines import IncidentRecord

    return IncidentRecord(
        path=Path("inc.json"),
        sha256="0" * 64,
        run_id="run-graph",
        detector="fused",
        generated_at="2026-11-30T12:00:00Z",
        anomalies_sha256=None,
        window_seconds=30,
        incidents=(incident(),),
    )


# --- E4 ở harness ----------------------------------------------------------------------------


def test_diagnosis_cost_correct_at_artifact_and_summary():
    steps = [
        {"index": 1, "kind": METRIC_QUERY, "leader_after": None},
        {"index": 2, "kind": METRIC_QUERY, "leader_after": None},
        {"index": 3, "kind": TRACE, "leader_after": "identity"},
        {"index": 4, "kind": TRACE, "leader_after": "course"},
    ]
    data = {
        "verdict": "ranked",
        "ranking": [{"candidate": {"service": "course"}}],
        "operation_log": {
            "N_trace": 2,
            "N_metric_query": 2,
            "N_log_query": 0,
            "artifact_counting": "manual-artifacts.v1",
            "steps": steps,
        },
    }
    assert diagnosis_cost(data, "course")["correct_at_artifact"] == 4
    wrong = diagnosis_cost(data, "media")
    assert (wrong["conclusion_correct"], wrong["correct_at_artifact"]) == (False, None)
    assert diagnosis_cost({"verdict": "ranked", "ranking": []}, "course") is None
    rows = [
        {
            "case_id": "C2",
            "inclusion_status": "eligible",
            "diagnosis_cost": diagnosis_cost(data, "course"),
        },
        {"case_id": "C2", "inclusion_status": "eligible", "diagnosis_cost": wrong},
        {
            "case_id": "C2",
            "inclusion_status": "eligible",
            "diagnosis_cost": {
                **diagnosis_cost(data, "course"),
                "N_total": 6,
                "correct_at_artifact": 3,
            },
        },
    ]
    summary = summarize_cost(rows)["C2"]
    assert (summary["runs"], summary["correct_runs"], summary["incorrect_runs"]) == (3, 2, 1)
    assert summary["correct_at_artifact"] == {"n": 2, "median": 3.5, "min": 3, "max": 4}
    assert summary["artifacts_to_conclusion_correct"] == {"n": 2, "median": 5.0, "min": 4, "max": 6}
    assert summary["artifacts_to_conclusion_incorrect"]["n"] == 1


def test_cli_writes_results_and_timings(tmp_path, capsys):
    telemetry = _write_artifact(tmp_path / "t", [sync_trace(420.0)], [])
    record = tmp_path / "incidents-fused.json"
    record.write_text(
        json.dumps(
            {
                "run_id": "run-graph",
                "detector": "fused",
                "window_seconds": 30,
                "generated_at": "2026-11-30T12:00:00Z",
                "incidents": [
                    {
                        "incident_id": "inc-1",
                        "detected_at": DETECTED.isoformat().replace("+00:00", "Z"),
                        "estimated_start_time": (T0 + timedelta(seconds=400))
                        .isoformat()
                        .replace("+00:00", "Z"),
                        "first_symptom": {"service": "gateway"},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    args = [
        "base-manual-auto",
        "--incidents",
        str(record),
        "--telemetry",
        str(telemetry),
        "--out-root",
        str(tmp_path / "results"),
    ]
    assert main(args) == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed["incidents"][0]["N_trace"] == 1
    root = tmp_path / "results" / "base-manual-auto" / "run-graph"
    result = json.loads((root / "inc-1.json").read_text(encoding="utf-8"))
    assert result["model"]["name"] == "base-manual-auto"
    assert result["ranking"][0]["candidate"]["service"] == "course"
    timing = json.loads((root / "timings.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert timing["T_base_seconds"] >= 0 and timing["N_metric_query"] == 2
    assert main(args) == 0  # kết quả bất biến, chạy lại cùng đầu vào không lỗi
    capsys.readouterr()
    assert main([*args[:-2], "--out-root", str(tmp_path / "r"), "--max-traces", "0"]) == 2
