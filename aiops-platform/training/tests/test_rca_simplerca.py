"""SimpleRCA (task-05 tuần 17): ba loại cảnh báo trên chuỗi dựng tay, đoạn tham chiếu, kết quả.

Bảng feature ghi bằng pyarrow với đúng tên cột của feature pipeline; span và log bằng schema export
thật (`test_graph`, `LOG_SCHEMA`). Số kỳ vọng tính tay ở comment.
"""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from test_graph import T0, Trace, _write_artifact

from aiops_training.cli import main
from aiops_training.rca.baselines import IncidentRecord, causal_incident
from aiops_training.rca.schema import ranking_violations, schema_errors
from aiops_training.rca.simplerca import (
    load_simplerca_config,
    metric_alert,
    percentile,
    run_simplerca,
    to_result,
    windows,
)
from aiops_training.telemetry.schema import LOG_SCHEMA, to_table

DETECTED = T0 + timedelta(seconds=1200)
ONSET = T0 + timedelta(seconds=1110)  # cửa sổ phân tích [1050 s, 1200 s]


@pytest.fixture(scope="module")
def config():
    return load_simplerca_config()


def incident():
    return causal_incident(
        {
            "incident_id": "inc-1",
            "detected_at": DETECTED.isoformat().replace("+00:00", "Z"),
            "estimated_start_time": ONSET.isoformat().replace("+00:00", "Z"),
            "first_symptom": {"service": "gateway", "signal": "x", "window_start": "x"},
        }
    )


def record() -> IncidentRecord:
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


SERVICE_COLUMNS = (
    "request_rate",
    "error_rate",
    "latency_p50",
    "latency_p95",
    "latency_p99",
    "cpu_usage",
    "memory_usage",
    "downstream_latency_p95",
)


def write_features(
    directory: Path,
    series: dict[tuple[str, str], list[float | None]],
    warmup_s=360,
    silent: dict[str, range] | None = None,
):
    """service_windows (cửa sổ 30 s, bước 15 s từ T0): {(service, cột): giá trị theo cửa sổ}."""
    directory.mkdir(parents=True, exist_ok=True)
    rows = []
    services = sorted({service for service, _ in series})
    length = max(len(values) for values in series.values())
    for index in range(length):
        start = T0 + timedelta(seconds=15 * index)
        for service in services:
            row = {
                "run_id": "run-graph",
                "window_start": start,
                "window_end": start + timedelta(seconds=30),
                "warmup": 15 * index < warmup_s,
                "service_name": service,
                "telemetry_silent": index in (silent or {}).get(service, ()),
            }
            for column in SERVICE_COLUMNS:
                values = series.get((service, column))
                row[column] = values[index] if values and index < len(values) else None
            rows.append(row)
    schema = pa.schema(
        [
            ("run_id", pa.string()),
            ("window_start", pa.timestamp("ns", tz="UTC")),
            ("window_end", pa.timestamp("ns", tz="UTC")),
            ("warmup", pa.bool_()),
            ("service_name", pa.string()),
            ("telemetry_silent", pa.bool_()),
            *((column, pa.float64()) for column in SERVICE_COLUMNS),
        ]
    )
    pq.write_table(
        pa.table({name: [row[name] for row in rows] for name in schema.names}, schema=schema),
        directory / "service_windows.parquet",
    )
    (directory / "features-manifest.json").write_text(
        json.dumps({"run_id": "run-graph", "window_s": 30, "noise_filter_version": "noise.v1"}),
        encoding="utf-8",
    )
    return directory


# --- Luật cảnh báo ---------------------------------------------------------------------------


def test_percentile_is_linear_interpolation():
    # Vị trí 0,95 × 3 = 2,85: 3 + 0,85 × (4 − 3).
    assert percentile([4.0, 1.0, 3.0, 2.0], 0.95) == pytest.approx(3.85)
    assert percentile([5.0], 0.95) == 5.0


def test_metric_alert_rules_zero_std_and_missing_data(config):
    reference = [1.0, 2.0, 3.0]  # mean 2, std 0,8165, 3σ = 2,449; P95 = 2,9
    sigma = config.with_overrides(metric_rule="3sigma")
    p95 = config.with_overrides(metric_rule="p95")
    assert metric_alert(reference, [5.0], sigma) == (True, 5.0)
    assert metric_alert(reference, [3.0], sigma) == (False, None)
    assert metric_alert(reference, [3.0], p95) == (True, 3.0)
    assert metric_alert(reference, [3.0], config) == (True, 3.0)  # either
    assert metric_alert(reference, [-1.0], sigma) == (True, -1.0)  # hai phía
    # std = 0: mọi giá trị khác mean là vượt (đọc đúng nghĩa luật).
    assert metric_alert([0.0, 0.0, 0.0], [0.0], sigma) == (False, None)
    assert metric_alert([0.0, 0.0, 0.0], [0.01], sigma) == (True, 0.01)
    # Không có dữ liệu ở một trong hai đoạn: không cảnh báo.
    assert metric_alert([], [9.0], config) == (False, None)
    assert metric_alert(reference, [], config) == (False, None)


def test_reference_window_truncation_and_insufficient(tmp_path, config):
    # 100 cửa sổ (tới 1515 s), warmup 360 s: tham chiếu 600 s đầy đủ [450, 1050).
    full = write_features(tmp_path / "a", {("course", "error_rate"): [0.0] * 100})
    span = windows(incident(), full, config)
    assert (span.reference_seconds, span.truncated) == (600.0, False)
    # Warmup tới 900 s: chỉ còn [900, 1050) = 150 s, có ghi truncated.
    short = write_features(tmp_path / "b", {("course", "error_rate"): [0.0] * 100}, warmup_s=900)
    span = windows(incident(), short, config)
    assert (span.reference_seconds, span.truncated) == (150.0, True)
    # Warmup tới 1020 s: 30 s < min_reference_seconds 60 → insufficient_evidence.
    tiny = write_features(tmp_path / "c", {("course", "error_rate"): [0.0] * 100}, warmup_s=1020)
    telemetry = _write_artifact(tmp_path / "t", [], [])
    run = run_simplerca(incident(), telemetry, tiny, config)
    result = to_result(run, record(), config, "2026-11-30T12:00:00Z", {})
    assert run.insufficient and result["verdict"] == "insufficient_evidence"
    assert result["ranking"] == [] and schema_errors(result) == []
    assert result["model"]["reference"]["truncated"] is True


def _scenario(tmp_path: Path):
    """course: error_rate tăng vọt; media: latency tăng; ai: cột rỗng ở cửa sổ phân tích."""

    def flat(value: float, spike: float | None = None) -> list[float | None]:
        values: list[float | None] = [value + 0.01 * (i % 3) for i in range(100)]
        if spike is not None:
            for index in range(70, 79):  # 1050–1200 s
                values[index] = spike
        return values

    features = write_features(
        tmp_path / "features",
        {
            ("course", "error_rate"): flat(0.01, 0.5),
            ("media", "latency_p95"): flat(0.2, 2.0),
            ("ai", "error_rate"): [*flat(0.01)[:70], *([None] * 30)],
            ("identity", "request_rate"): flat(5.0),
            ("gateway", "error_rate"): flat(0.01, 0.9),  # gateway không là candidate
        },
    )
    traces = []
    for at in (600.0, 650.0, 700.0, 800.0, 900.0, 950.0):  # tham chiếu: SERVER media 0,1 s
        trace = Trace(at=at)
        trace.span("media", "server", end_offset=0.1)
        traces.append(trace)
    for at in (1100.0, 1110.0, 1120.0, 1150.0, 1160.0):  # 0,5 s ≥ 3 × 0,1 s
        trace = Trace(at=at)
        trace.span("media", "server", end_offset=0.5)
        traces.append(trace)
    telemetry = _write_artifact(tmp_path / "telemetry", traces, [])
    logs = [
        {
            "run_id": "run-graph",
            "timestamp": T0 + timedelta(seconds=offset),
            "level": level,
            "service_name": service,
            "trace_id": "ab" * 16,
            "event": event,
            "message": message,
            "schema_version": "telemetry.v2",
            "quality_flags": [],
        }
        for offset, service, level, event, message in [
            (1100, "course", "info", "job.done", "Request TIMEOUT to db"),  # khớp "timeout"
            (1110, "gateway", "error", "http.server.error", "x"),  # không là candidate
            (900, "media", "error", "http.server.error", "x"),  # ngoài cửa sổ phân tích
            (1120, "media", "warn", "http.server.request", "HTTP 401"),  # không khớp
        ]
    ]
    pq.write_table(to_table(logs, LOG_SCHEMA), telemetry / "logs.parquet")
    return telemetry, features


def test_alerts_ranking_and_result(tmp_path, config):
    telemetry, features = _scenario(tmp_path)
    run = run_simplerca(incident(), telemetry, features, config)
    modalities = {s: sorted(a["modality"] for a in alerts) for s, alerts in run.alerts.items()}
    # course: metric error_rate + log "TIMEOUT"; media: metric latency_p95 + trace P95.
    assert modalities == {"course": ["logs", "metrics"], "media": ["metrics", "traces"]}
    result = to_result(run, record(), config, "2026-11-30T12:00:00Z", {"x": 1})
    assert schema_errors(result) == [] and ranking_violations(result, config.candidates) == []
    order = [entry["candidate"]["service"] for entry in result["ranking"]]
    # course và media hòa 2 cảnh báo: course trước theo tie-break; còn lại 0 theo tie-break.
    assert order[:4] == ["course", "media", "identity", "media-worker"]
    assert result["ranking"][0]["score"] == 2.0 and result["ranking"][2]["score"] == 0.0
    log_evidence = [e for e in result["ranking"][0]["evidence"] if e["kind"] == "log"]
    assert log_evidence[0]["trace_id"] == "ab" * 16
    # m = 6: 0,5 s < 6 × 0,1 s nên mất cảnh báo trace của media.
    strict = run_simplerca(incident(), telemetry, features, config.with_overrides(m=6.0))
    assert sorted(a["modality"] for a in strict.alerts["media"]) == ["metrics"]


def test_config_validation_and_ref(config):
    with pytest.raises(Exception, match="metric_rule"):
        config.with_overrides(metric_rule="mad")
    with pytest.raises(Exception, match="min_reference"):
        config.with_overrides(reference_seconds=30.0)
    assert config.with_overrides(k_sigma=2.0).config_ref() != config.config_ref()


def test_cli_runs_and_rejects_other_run(tmp_path, capsys):
    telemetry, features = _scenario(tmp_path)
    incidents = tmp_path / "incidents-fused.json"
    payload = {
        "run_id": "run-graph",
        "detector": "fused",
        "window_seconds": 30,
        "generated_at": "2026-11-30T12:00:00Z",
        "incidents": [
            {
                "incident_id": "inc-1",
                "detected_at": DETECTED.isoformat().replace("+00:00", "Z"),
                "estimated_start_time": ONSET.isoformat().replace("+00:00", "Z"),
                "first_symptom": {"service": "gateway"},
            }
        ],
    }
    incidents.write_text(json.dumps(payload), encoding="utf-8")
    args = [
        "simplerca",
        "--incidents",
        str(incidents),
        "--telemetry",
        str(telemetry),
        "--features",
        str(features),
        "--out-root",
        str(tmp_path / "results"),
    ]
    assert main(args) == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed["incidents"][0]["top"] == "course"
    result = json.loads(
        (tmp_path / "results" / "simplerca" / "run-graph" / "inc-1.json").read_text(
            encoding="utf-8"
        )
    )
    assert set(result["model"]["inputs"]["features_sha256"]) == {"service_windows"}
    assert len(result["model"]["inputs"]["features_manifest_sha256"]) == 64
    (features / "features-manifest.json").write_text(
        json.dumps({"run_id": "other"}), encoding="utf-8"
    )
    assert main([*args[:-2], "--out-root", str(tmp_path / "r2")]) == 2
    assert "khác run" in capsys.readouterr().err


# --- Các ca do review bổ sung ------------------------------------------------------------------


def _edge_queue_tables(directory: Path) -> None:
    """edge_windows của course (hai cạnh) và queue_windows của media-worker, 100 cửa sổ."""

    def table(name: str, keys: dict[str, list], columns: dict[str, list]) -> None:
        rows = len(next(iter(columns.values())))
        base = {
            "run_id": ["run-graph"] * rows,
            "window_start": [T0 + timedelta(seconds=15 * (i % 100)) for i in range(rows)],
            "window_end": [T0 + timedelta(seconds=15 * (i % 100) + 30) for i in range(rows)],
            "warmup": [15 * (i % 100) < 360 for i in range(rows)],
        }
        pq.write_table(pa.table({**base, **keys, **columns}), directory / f"{name}.parquet")

    calm = [0.01 + 0.001 * (i % 3) for i in range(100)]
    spike = [*calm[:70], *([0.9] * 9), *calm[79:]]
    empty = [None] * 200
    table(
        "edge_windows",
        {
            "caller_service": ["course"] * 200,
            "dependency_identity": ["course-postgres"] * 100 + ["course-media"] * 100,
        },
        {
            "error_ratio": spike + spike,  # hai cạnh cùng cột: một cảnh báo
            "call_count": pa.array(empty, pa.float64()),
            "timeout_ratio": pa.array(empty, pa.float64()),
            "duration_mean": pa.array(empty, pa.float64()),
            "duration_p95": pa.array(empty, pa.float64()),
            "duration_p99": pa.array(empty, pa.float64()),
        },
    )
    table(
        "queue_windows",
        {"consumer_service": ["media-worker"] * 100, "queue": ["media-worker--x-v1"] * 100},
        {
            "messages_ready": [*[1.0 + (i % 2) for i in range(70)], *([50.0] * 30)],
            "messages_unacked": pa.array([None] * 100, pa.float64()),
            "consumers": pa.array([None] * 100, pa.float64()),
        },
    )


def test_edge_and_queue_attribution_one_alert_per_service_metric(tmp_path, config):
    features = write_features(tmp_path / "f", {("identity", "request_rate"): [5.0] * 100})
    _edge_queue_tables(features)
    telemetry = _write_artifact(tmp_path / "t", [], [])
    run = run_simplerca(incident(), telemetry, features, config)
    signals = {
        service: [(alert.get("table"), alert["signal"]) for alert in alerts]
        for service, alerts in run.alerts.items()
    }
    assert signals == {
        "course": [("edge_windows", "error_ratio")],
        "media-worker": [("queue_windows", "messages_ready")],
    }


def test_silent_service_is_an_alert(tmp_path, config):
    features = write_features(
        tmp_path / "f",
        {("identity", "request_rate"): [5.0] * 100, ("course", "request_rate"): [5.0] * 100},
        silent={"identity": range(72, 100)},  # im lặng trong cửa sổ phân tích
    )
    telemetry = _write_artifact(tmp_path / "t", [], [])
    run = run_simplerca(incident(), telemetry, features, config)
    assert [alert["signal"] for alert in run.alerts["identity"]] == ["telemetry_silent"]
    result = to_result(run, record(), config, "2026-11-30T12:00:00Z", {})
    assert result["ranking"][0]["candidate"]["service"] == "identity"
    assert result["ranking"][0]["evidence"][0]["metric"] == "telemetry_silent"


def _iso(offset: float) -> str:
    return (T0 + timedelta(seconds=offset)).isoformat().replace("+00:00", "Z")


def test_reference_excludes_prior_incident(tmp_path, config):
    features = write_features(tmp_path / "f", {("course", "error_rate"): [0.0] * 100})
    prior = causal_incident(
        {
            "incident_id": "inc-0",
            "detected_at": _iso(700),
            "estimated_start_time": _iso(600),
            "resolved_at": _iso(800),
        }
    )
    later = causal_incident(
        {"incident_id": "inc-2", "detected_at": _iso(1300), "estimated_start_time": _iso(1250)}
    )
    span = windows(incident(), features, config, (prior, incident(), later))
    # Tham chiếu [450, 1050) bỏ [600, 800]: còn 400 s; incident phát hiện sau không ảnh hưởng.
    assert span.reference_seconds == 400.0 and span.truncated
    assert span.excluded == ((T0 + timedelta(seconds=600), T0 + timedelta(seconds=800)),)
    assert not span.in_reference(T0 + timedelta(seconds=690), T0 + timedelta(seconds=720))
    assert span.in_reference(T0 + timedelta(seconds=900), T0 + timedelta(seconds=930))


def test_trace_rule_needs_min_spans_and_ignores_client_spans(tmp_path, config):
    features = write_features(tmp_path / "f", {("media", "request_rate"): [5.0] * 100})
    traces = []
    for at in (600.0, 700.0):  # chỉ 2 span SERVER tham chiếu < min_trace_spans 5
        trace = Trace(at=at)
        trace.span("media", "server", end_offset=0.1)
        traces.append(trace)
    for at in (1100.0, 1150.0, 1160.0, 1170.0, 1180.0):
        trace = Trace(at=at)
        trace.span("media", "client", None, identity="media-minio", end_offset=5.0)
        traces.append(trace)
    telemetry = _write_artifact(tmp_path / "t", traces, [])
    run = run_simplerca(incident(), telemetry, features, config)
    assert "media" not in run.alerts
    loose = run_simplerca(incident(), telemetry, features, config.with_overrides(min_trace_spans=1))
    assert "media" not in loose.alerts  # span CLIENT không tính vào độ trễ của service


def test_cli_rejects_wrong_feature_window(tmp_path, capsys):
    telemetry, features = _scenario(tmp_path)
    (features / "features-manifest.json").write_text(
        json.dumps({"run_id": "run-graph", "window_s": 60, "noise_filter_version": "noise.v1"}),
        encoding="utf-8",
    )
    incidents = tmp_path / "inc.json"
    incidents.write_text(
        json.dumps(
            {
                "run_id": "run-graph",
                "detector": "fused",
                "generated_at": "2026-11-30T12:00:00Z",
                "incidents": [
                    {
                        "incident_id": "inc-1",
                        "detected_at": DETECTED.isoformat().replace("+00:00", "Z"),
                        "estimated_start_time": ONSET.isoformat().replace("+00:00", "Z"),
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    args = [
        "simplerca",
        "--incidents",
        str(incidents),
        "--telemetry",
        str(telemetry),
        "--features",
        str(features),
        "--out-root",
        str(tmp_path / "r"),
    ]
    assert main(args) == 2
    assert "cần feature 30 s" in capsys.readouterr().err
