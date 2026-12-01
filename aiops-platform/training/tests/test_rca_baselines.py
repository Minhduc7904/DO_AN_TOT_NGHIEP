"""Baseline RCA nội bộ và ngưỡng tĩnh (task-03 tuần 17).

Bảng anomalies ghi bằng `ANOMALY_SCHEMA` thật của `detect`, incident record `incident-record.v1`
dựng tay; Graph-aware simple dựng graph thật từ telemetry dựng tay của `test_graph`. Kết quả kiểm
bằng schema và luật ranking của harness RCA (task-02).
"""

from __future__ import annotations

import ast
import json
import math
from datetime import timedelta
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from test_graph import T0, Trace, _metric_rows, _write_artifact

from aiops_training.anomaly.run import ANOMALY_SCHEMA
from aiops_training.cli import main
from aiops_training.rca.baselines import (
    BASELINES,
    EARLIEST_ANOMALY,
    GRAPH_AWARE,
    MAX_ANOMALY,
    STATIC_THRESHOLD,
    BaselineError,
    causal_incident,
    check_inputs,
    check_lookback,
    graph_aware_scores,
    load_anomalies,
    load_baseline_config,
    load_incident_record,
    max_anomaly_scores,
    node_scores,
    propagate,
    rank,
    run_baseline,
    to_result,
    window_rows,
)
from aiops_training.rca.schema import ranking_violations, schema_errors

RUN = "run-graph"
DETECTED = T0 + timedelta(seconds=500)
START = T0 + timedelta(seconds=430)


@pytest.fixture(scope="module")
def config():
    return load_baseline_config()


def row(
    service: str,
    offset: float,
    score: float | None,
    *,
    flagged: bool | None = None,
    silent: bool = False,
    key: str | None = None,
    evidence: tuple[str, ...] = (),
    detector: str = "fused",
    warmup: bool = False,
) -> dict:
    start = T0 + timedelta(seconds=offset)
    flagged = (score or 0) > 1.0 if flagged is None else flagged
    if silent:
        flagged, key = True, f"telemetry_silent@{service}"
    signal, entity = key.split("@", 1) if key else (None, None)
    return {
        "run_id": RUN,
        "detector": detector,
        "window_start": start,
        "window_end": start + timedelta(seconds=30),
        "warmup": warmup,
        "service_name": service,
        "score": None if silent else score,
        "threshold": 1.0,
        "flagged": flagged,
        "reason": "telemetry_silent" if silent else ("threshold" if flagged else "below"),
        "telemetry_silent": silent,
        "top_signal": None if silent else signal,
        "top_entity": entity,
        "top_key": key,
        "evidence_keys": list(evidence or ((key,) if flagged and key else ())),
        "observed_keys": [],
        "missing_modalities": [],
        "detector_config_version": "d1",
    }


def write_anomalies(path: Path, rows: list[dict]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = {name: [r.get(name) for r in rows] for name in ANOMALY_SCHEMA.names}
    pq.write_table(pa.table(columns, schema=ANOMALY_SCHEMA), path)
    return path


def write_record(path: Path, anomalies: Path, detector: str = "fused") -> Path:
    import hashlib

    record = {
        "schema": "incident-record.v1",
        "run_id": RUN,
        "detector": detector,
        "generated_at": "2026-11-30T12:00:00Z",
        "lineage": {"anomalies_sha256": hashlib.sha256(anomalies.read_bytes()).hexdigest()},
        "incidents": [
            {
                "incident_id": "inc-1",
                "detected_at": DETECTED.isoformat().replace("+00:00", "Z"),
                "estimated_start_time": (START + timedelta(seconds=60))
                .isoformat()
                .replace("+00:00", "Z"),
                "first_symptom": {
                    "service": "gateway",
                    "signal": "edge.error_ratio",
                    "window_start": START.isoformat().replace("+00:00", "Z"),
                },
            }
        ],
    }
    path.write_text(json.dumps(record), encoding="utf-8")
    return path


SCENARIO = [
    # Cửa sổ phân tích [START = 430 s, DETECTED = 500 s] (estimated_start 490 s − lookback 60 s).
    row("course", 440, 3.0, key="service.latency_p95@course"),
    row("media", 440, 3.0, key="service.error_rate@media"),  # hòa với course: course trước
    row("ai-worker", 460, 0.5, key="service.error_rate@ai-worker"),  # có điểm, chưa vượt
    row("identity", 470, None, silent=True),  # im lặng: điểm vô cực
    # gateway: tín hiệu cạnh quy về candidate phía sau; tín hiệu không phải cạnh bị bỏ.
    row("gateway", 450, 9.0, key="edge.error_ratio@gateway|gateway-notification"),
    row("gateway", 440, 20.0, key="service.error_rate@gateway"),
    row(
        "gateway",
        450,
        4.0,
        key="edge.duration_p95@gateway|gateway-identity-token",
        evidence=(
            "edge.duration_p95@gateway|gateway-identity-token",
            "edge.error_ratio@gateway|gateway-course",
        ),
    ),
    # Ngoài cửa sổ: trước đầu, sau detected_at, warmup.
    row("scheduler", 300, 50.0, key="service.error_rate@scheduler"),
    row("scheduler", 480, 50.0, key="service.error_rate@scheduler"),  # kết thúc 510 > 500
    row("scheduler-worker", 450, 50.0, key="service.error_rate@scheduler-worker", warmup=True),
]


@pytest.fixture
def inputs(tmp_path):
    anomalies = write_anomalies(tmp_path / "anomalies-fused.parquet", SCENARIO)
    record = write_record(tmp_path / "incidents-fused.json", anomalies)
    return load_incident_record(record), load_anomalies(anomalies), tmp_path


def _ranking(run) -> list[str]:
    return [service for service, _ in run.ranking]


def test_window_rows_respect_lookback_detected_at_and_warmup(inputs, config):
    record, anomalies, _ = inputs
    start, rows = window_rows(anomalies, record.incidents[0], config.lookback_seconds)
    assert start == START
    assert {r.service for r in rows} == {
        "course",
        "media",
        "ai-worker",
        "identity",
        "gateway",
    }


def test_max_anomaly_tie_break_silent_gateway_and_missing(inputs, config):
    record, anomalies, _ = inputs
    run = run_baseline(MAX_ANOMALY, record.incidents[0], anomalies, config)
    # identity: im lặng (vô cực) và 4,0 từ gateway-identity-token; notification: 9,0 từ gateway;
    # course = media = 3,0 (hòa: course trước theo tie-break); ai-worker 0,5; còn lại null.
    assert _ranking(run)[:5] == ["identity", "notification", "course", "media", "ai-worker"]
    scores = dict(run.ranking)
    assert scores["identity"] == 10.0  # điểm hữu hạn lớn nhất (9,0) + 1
    assert scores["ai-worker"] == 0.5
    tail = _ranking(run)[5:]
    assert tail == ["media-worker", "notification-worker", "scheduler", "scheduler-worker", "ai"]
    assert all(scores[service] is None for service in tail)
    # Tín hiệu service của gateway (20,0) không quy được nên không làm ai đạt 20.
    assert max(value for value in scores.values() if value is not None) == 10.0


def test_earliest_anomaly(inputs, config):
    record, anomalies, _ = inputs
    run = run_baseline(EARLIEST_ANOMALY, record.incidents[0], anomalies, config)
    scores = dict(run.ranking)
    # Vượt sớm nhất: course, media lúc 440 s (60 s trước detected_at); notification 450 s và
    # identity 450 s (qua gateway-identity-token, trước cửa sổ im lặng 470 s); ai-worker chưa vượt.
    assert _ranking(run)[:4] == ["course", "media", "identity", "notification"]
    assert (scores["course"], scores["identity"], scores["ai-worker"]) == (60.0, 50.0, None)


def test_static_threshold_counts_distinct_keys(tmp_path, config):
    rows = [
        row("course", 440, 2.0, key="service.latency_p95@course", detector="static"),
        row(
            "course",
            450,
            3.0,
            key="service.latency_p95@course",
            evidence=("service.latency_p95@course", "service.error_rate@course"),
            detector="static",
        ),
        row("identity", 470, None, silent=True, detector="static"),
        row(
            "gateway",
            450,
            5.0,
            key="edge.error_ratio@gateway|gateway-identity-token",
            evidence=(
                "edge.error_ratio@gateway|gateway-identity-token",
                "edge.error_ratio@gateway|gateway-media",
                "service.error_rate@gateway",
            ),
            detector="static",
        ),
    ]
    anomalies_path = write_anomalies(tmp_path / "anomalies-static.parquet", rows)
    record = load_incident_record(write_record(tmp_path / "inc.json", anomalies_path, "static"))
    anomalies = load_anomalies(anomalies_path)
    run = run_baseline(STATIC_THRESHOLD, record.incidents[0], anomalies, config)
    scores = dict(run.ranking)
    # course: 2 khóa khác nhau; identity: im lặng + token qua gateway = 2; media: 1 qua gateway.
    assert (scores["course"], scores["identity"], scores["media"], scores["ai"]) == (
        2.0,
        2.0,
        1.0,
        0.0,
    )
    assert _ranking(run)[:3] == ["identity", "course", "media"]


def test_rank_rounds_before_sorting(config):
    # Điểm nhỉnh hơn 0 sau chữ số thứ 9 hòa với 0 khi ghi ra: thứ tự phải theo tie-break.
    scores = {"scheduler-worker": 1e-12, "media": 0.0, "course": -0.0, "ai": 2.0}
    ranking = rank(scores, config.candidates)
    assert [service for service, _ in ranking[:4]] == ["ai", "course", "media", "scheduler-worker"]
    result = {
        "verdict": "ranked",
        "ranking": [
            {"rank": i + 1, "candidate": {"service": s}, "score": v}
            for i, (s, v) in enumerate(ranking)
        ],
    }
    assert ranking_violations(result, config.candidates) == []


def test_propagate_handles_cycles_and_path_length():
    # gateway → a → b → a (vòng a ↔ b); gateway bị ảnh hưởng điểm 10, a điểm 2.
    edges = [("gateway", "a", 0.5), ("a", "b", 1.0), ("b", "a", 1.0)]
    scores = {"gateway": 10.0, "a": 2.0, "b": 0.0}
    one = propagate(edges, scores, {"gateway", "a"}, ("a", "b"), max_path_length=1)
    # L = 1: a nhận gateway 0,5 × 10 = 5 (b → a: b không bị ảnh hưởng); b nhận a 1 × 2 = 2.
    assert one.scores == {"a": 5.0, "b": 2.0}
    two = propagate(edges, scores, {"gateway", "a"}, ("a", "b"), max_path_length=2)
    # L = 2: b thêm gateway → a → b = 0,5 × 1 × 10 = 5; a không đi vòng a → b → a.
    assert two.scores == {"a": 5.0, "b": 7.0}
    # Chiều lan của lỗi: từ candidate (callee) tới triệu chứng (caller), catalogue mục 5.2.
    assert two.best_path["b"] == ["b", "a", "gateway"]
    many = propagate(edges, scores, {"gateway", "a"}, ("a", "b"), max_path_length=10)
    assert many.scores == two.scores
    # Node im lặng đóng góp điểm hữu hạn lớn nhất.
    silent = propagate([("x", "y", 1.0)], {"x": math.inf, "z": 3.0}, {"x"}, ("y",), 1)
    assert silent.scores == {"y": 3.0}


def test_graph_off_equals_max_anomaly(inputs, config):
    record, anomalies, _ = inputs
    _, rows = window_rows(anomalies, record.incidents[0], config.lookback_seconds)
    base = max_anomaly_scores(rows, config)
    targets = config.candidates.order
    boosted = propagate([("gateway", "course", 1.0)], {"gateway": 9.0}, {"gateway"}, targets, 2)
    off = graph_aware_scores(base, boosted, 0.0, targets)
    assert rank(off, config.candidates) == rank(base, config.candidates)
    on = graph_aware_scores(base, boosted, 1.0, targets)
    assert rank(on, config.candidates) != rank(base, config.candidates)


def test_graph_aware_builds_real_graph(tmp_path, config):
    traces = []
    for index in range(6):
        trace = Trace(at=420.0 + index * 10)
        trace.call(trace.span("gateway", "server"), "course")
        traces.append(trace)
    probe = Trace(at=450.0)
    probe.call(probe.span("gateway", "server"), "identity")
    traces.append(probe)
    steps = 121
    metrics = _metric_rows(
        [
            ("gateway", "gateway-course", "GET", [float(min(i, 90)) for i in range(steps)]),
            ("gateway", "gateway-identity", "POST", [float(min(i // 3, 30)) for i in range(steps)]),
        ]
    )
    telemetry = _write_artifact(tmp_path / "telemetry", traces, metrics)
    rows = [
        row("gateway", 450, 8.0, key="service.error_rate@gateway"),
        row("course", 450, 0.5, key="service.latency_p95@course"),
        row("identity", 450, 0.5, key="service.latency_p95@identity"),
    ]
    anomalies = load_anomalies(write_anomalies(tmp_path / "anomalies-fused.parquet", rows))
    record = load_incident_record(write_record(tmp_path / "inc.json", anomalies.path))
    graph_out = tmp_path / "graph.json"
    run = run_baseline(
        GRAPH_AWARE,
        record.incidents[0],
        anomalies,
        config,
        telemetry_dir=telemetry,
        graph_out=graph_out,
    )
    assert run.graph_ref and run.graph_ref.startswith("graph.v1/run-graph/")
    assert json.loads(graph_out.read_text(encoding="utf-8"))["graph_ref"] == run.graph_ref
    scores = dict(run.ranking)
    # Trong [detected_at − 600 s, detected_at): gateway → course 90 lời gọi, → identity 30 (metric):
    # trọng số 0,75 / 0,25. course = 0,5 + 0,5 × 0,75 × 8 = 3,5;
    # identity = 0,5 + 0,5 × 0,25 × 8 = 1,5.
    assert scores["course"] == pytest.approx(3.5)
    assert scores["identity"] == pytest.approx(1.5)
    assert run.paths["course"] == ["course", "gateway"]
    result = to_result(run, record, anomalies, config, telemetry_dir=telemetry, created_at="x")
    assert result["model"]["graph_ref"] == run.graph_ref
    assert result["ranking"][0]["propagation_path"] == ["course", "gateway"]
    with pytest.raises(BaselineError):
        run_baseline(GRAPH_AWARE, record.incidents[0], anomalies, config)


def test_results_are_valid_and_config_ref_tracks_parameters(inputs, config, tmp_path):
    record, anomalies, _ = inputs
    candidates = load_baseline_config().candidates
    for name in (MAX_ANOMALY, EARLIEST_ANOMALY):
        run = run_baseline(name, record.incidents[0], anomalies, config)
        result = to_result(
            run, record, anomalies, config, telemetry_dir=None, created_at="2026-11-30T12:00:00Z"
        )
        assert schema_errors(result) == [] and ranking_violations(result, candidates) == []
        assert len(result["ranking"]) == 10
        assert result["model"]["name"] == name
    evidence = to_result(
        run_baseline(MAX_ANOMALY, record.incidents[0], anomalies, config),
        record,
        anomalies,
        config,
        telemetry_dir=None,
        created_at="2026-11-30T12:00:00Z",
    )["ranking"][1]["evidence"]
    # notification: bằng chứng là cửa sổ của gateway trên cạnh gateway-notification.
    assert evidence[0]["service"] == "gateway"
    assert evidence[0]["labels"]["entity"] == "gateway|gateway-notification"
    changed = config.with_overrides(max_path_length=3)
    assert changed.config_ref(GRAPH_AWARE) != config.config_ref(GRAPH_AWARE)
    assert changed.config_ref(MAX_ANOMALY) == config.config_ref(MAX_ANOMALY)


def test_check_inputs_rejects_mixed_detectors_and_runs(inputs, tmp_path):
    record, anomalies, _ = inputs
    check_inputs(record, anomalies, MAX_ANOMALY)
    with pytest.raises(BaselineError, match="ngưỡng tĩnh"):
        check_inputs(record, anomalies, STATIC_THRESHOLD)
    other = load_anomalies(
        write_anomalies(
            tmp_path / "x" / "anomalies-robust_z.parquet",
            [row("course", 440, 2.0, detector="robust_z")],
        )
    )
    with pytest.raises(BaselineError, match="không trộn"):
        check_inputs(record, other, MAX_ANOMALY)


def test_cli_runs_all_baselines_and_is_idempotent(tmp_path, capsys):
    telemetry = _write_artifact(tmp_path / "telemetry", [], [])
    fused = write_anomalies(tmp_path / "anomalies-fused.parquet", SCENARIO)
    static_rows = [
        {**r, "detector": "static"} for r in SCENARIO if r["service_name"] != "scheduler"
    ]
    static = write_anomalies(tmp_path / "anomalies-static.parquet", static_rows)
    record = write_record(tmp_path / "incidents-fused.json", fused)
    args = [
        "rca-baselines",
        "--incidents",
        str(record),
        "--anomalies",
        str(fused),
        "--static-anomalies",
        str(static),
        "--telemetry",
        str(telemetry),
        "--out-root",
        str(tmp_path / "results"),
    ]
    assert main(args) == 0
    summary = json.loads(capsys.readouterr().out)["baselines"]
    assert set(summary) == set(BASELINES)
    for name in BASELINES:
        result = json.loads(
            (tmp_path / "results" / name / RUN / "inc-1.json").read_text(encoding="utf-8")
        )
        assert result["created_at"] == "2026-11-30T12:00:00Z"
        assert result["telemetry_quality"] == {"status": "missing", "report": None}
    assert main(args) == 0  # cùng đầu vào, cùng created_at: không đổi file
    capsys.readouterr()
    no_static = [arg for arg in args if arg not in ("--static-anomalies", str(static))]
    assert main([*no_static, "--baseline", "static-threshold"]) == 2
    assert "--static-anomalies" in capsys.readouterr().err


@pytest.mark.parametrize("package", ["rca", "pipeline"])
def test_rca_package_never_reads_ground_truth_or_evaluation(package):
    """Gói `rca` và pipeline một lệnh (task-07 tuần 18) không đọc ground truth."""
    root = Path(__file__).parents[1] / "src" / "aiops_training" / package
    assert root.is_dir()
    for path in sorted(root.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        tree = ast.parse(text)
        imported = [
            node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
        ] + [
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        ]
        assert not any("ground_truth" in name or "evaluation" in name for name in imported), path
        for word in ("ground-truth.json", "root_cause_service", "fault_start", "fault_type"):
            assert word not in text, (path, word)


# --- Các ca do review bổ sung ------------------------------------------------------------------


def test_causal_incident_ignores_episodes_opened_after_detection():
    item = {
        "incident_id": "inc",
        "detected_at": "2026-11-30T09:10:00Z",
        "estimated_start_time": "2026-11-30T09:05:00Z",
        "first_symptom": {
            "service": "media",
            "signal": "x",
            "window_start": "2026-11-30T09:05:00Z",
        },
        "episodes": [
            {
                "service": "gateway",
                "evidence_key": "edge.error_ratio@gateway|gateway-course",
                "opened_at": "2026-11-30T09:10:00Z",
                "estimated_start_time": "2026-11-30T09:09:00Z",
            },
            # Mở sau detected_at (cửa sổ tương quan) nhưng onset sớm hơn: không được dùng.
            {
                "service": "media",
                "evidence_key": "service.error_rate@media",
                "opened_at": "2026-11-30T09:12:00Z",
                "estimated_start_time": "2026-11-30T09:05:00Z",
            },
        ],
    }
    incident = causal_incident(item)
    assert incident.estimated_start_time == T0 + timedelta(minutes=9)
    assert incident.symptom == {
        "service": "gateway",
        "signal": "edge.error_ratio",
        "first_seen": "2026-11-30T09:09:00Z",
    }


def test_evidence_follows_each_baseline_rule(inputs, config, tmp_path):
    record, anomalies, _ = inputs
    early = to_result(
        run_baseline(EARLIEST_ANOMALY, record.incidents[0], anomalies, config),
        record,
        anomalies,
        config,
        telemetry_dir=None,
        created_at="x",
    )
    identity = next(e for e in early["ranking"] if e["candidate"]["service"] == "identity")
    # Earliest: cửa sổ vượt sớm nhất của identity (450 s, qua gateway-identity-token) đứng đầu,
    # trước cửa sổ im lặng 470 s dù im lặng có điểm cao hơn.
    assert identity["evidence"][0]["window"]["start"] == "2026-11-30T09:07:30Z"
    rows = [
        row(
            "gateway",
            450,
            5.0,
            key="edge.error_ratio@gateway|gateway-identity-token",
            evidence=(
                "edge.error_ratio@gateway|gateway-identity-token",
                "edge.error_ratio@gateway|gateway-media",
            ),
            detector="static",
        )
    ]
    static_path = write_anomalies(tmp_path / "s" / "anomalies-static.parquet", rows)
    static = load_anomalies(static_path)
    static_record = load_incident_record(write_record(tmp_path / "s.json", static_path, "static"))
    result = to_result(
        run_baseline(STATIC_THRESHOLD, static_record.incidents[0], static, config),
        static_record,
        static,
        config,
        telemetry_dir=None,
        created_at="x",
    )
    media = next(e for e in result["ranking"] if e["candidate"]["service"] == "media")
    # media có điểm 1 từ khóa gateway-media nên phải có bằng chứng là cửa sổ đó.
    assert media["score"] == 1.0 and len(media["evidence"]) == 1


def test_parameters_are_validated(config, inputs):
    for overrides in (
        {"max_path_length": 0},
        {"propagation_weight": -0.1},
        {"lookback_seconds": -1},
        {"graph_window_seconds": 0},
    ):
        with pytest.raises(BaselineError):
            config.with_overrides(**overrides)
    record, _, _ = inputs
    record_30 = record.__class__(**{**record.__dict__, "window_seconds": 30})
    check_lookback(record_30, config)
    with pytest.raises(BaselineError, match="lookback"):
        check_lookback(record_30, config.with_overrides(lookback_seconds=15))


def test_config_ref_tracks_config_lineage(config):
    import dataclasses

    changed = dataclasses.replace(config, sha256="0" * 64)
    assert changed.config_ref(MAX_ANOMALY) != config.config_ref(MAX_ANOMALY)
    assert config.lineage()["owner_map_version"] == "owner-map.v1"


def test_graph_off_skips_graph_and_gateway_not_counted_twice(inputs, config):
    record, anomalies, _ = inputs
    off = config.with_overrides(propagation_weight=0.0)
    run = run_baseline(GRAPH_AWARE, record.incidents[0], anomalies, off)
    assert run.graph_ref is None and run.paths == {}
    assert run.ranking == run_baseline(MAX_ANOMALY, record.incidents[0], anomalies, config).ranking
    _, rows = window_rows(anomalies, record.incidents[0], config.lookback_seconds)
    nodes, affected = node_scores(rows, config)
    # Cửa sổ gateway trên cạnh (đã quy về notification, identity) không lan truyền lại; chỉ cửa sổ
    # service.error_rate của gateway (20,0) còn ở node gateway.
    assert nodes["gateway"] == 20.0


def test_several_silent_candidates_tie_by_tie_break(tmp_path, config):
    rows = [
        row("ai", 470, None, silent=True),
        row("course", 470, None, silent=True),
        row("media", 470, 4.0, key="service.error_rate@media"),
    ]
    path = write_anomalies(tmp_path / "anomalies-fused.parquet", rows)
    record = load_incident_record(write_record(tmp_path / "i.json", path))
    run = run_baseline(MAX_ANOMALY, record.incidents[0], load_anomalies(path), config)
    assert run.ranking[:3] == [("course", 5.0), ("ai", 5.0), ("media", 4.0)]


def test_cli_checks_everything_before_writing(tmp_path, capsys):
    fused = write_anomalies(tmp_path / "anomalies-fused.parquet", SCENARIO)
    record = write_record(tmp_path / "incidents-fused.json", fused)
    out = tmp_path / "results"
    args = ["rca-baselines", "--incidents", str(record), "--anomalies", str(fused)]
    assert (
        main(
            [
                *args,
                "--out-root",
                str(out),
                "--baseline",
                "max-anomaly",
                "--baseline",
                "graph-aware-simple",
            ]
        )
        == 2
    )
    assert "--telemetry" in capsys.readouterr().err
    assert not out.exists()
