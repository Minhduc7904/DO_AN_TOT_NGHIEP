"""BARO qua RCAEval (task-06 tuần 17): adapter `metrics.parquet` → ma trận, tiền xử lý như
`main.py`, ranking theo service, đường kiểm RE2 và config.

Test cần RCAEval (nhóm dependency `baro`) bị bỏ qua khi chưa cài; CI cài nhóm này.
"""

from __future__ import annotations

import hashlib
import io
import json
import math
import re
import tomllib
import zipfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pyarrow.parquet as pq
import pytest

from aiops_training.cli import main
from aiops_training.evaluation.rca.rcaeval_re2 import (
    RE2_TT,
    Re2CheckError,
    Suite,
    adapter_ranks,
    convert_case,
    fetch_suite,
    reference_ranks,
)
from aiops_training.graph.config import TRAINING_ROOT
from aiops_training.rca.baro import (
    DEFAULT_BARO_CONFIG,
    MetricMatrix,
    export_matrix,
    load_baro_config,
    passthrough_matrix,
    prepare_frame,
    ranking,
    run_incident,
    to_result,
)
from aiops_training.rca.baselines import BaselineError, Incident, IncidentRecord
from aiops_training.rca.schema import ranking_violations, schema_errors
from aiops_training.telemetry.schema import METRIC_SCHEMA, to_table

T0 = datetime(2026, 11, 30, 9, 0, tzinfo=UTC)
STEP = 5
RUN_S = 1200
INJECT = T0 + timedelta(seconds=900)
DETECTED = T0 + timedelta(seconds=960)


@pytest.fixture(scope="module")
def config():
    return load_baro_config()


def _row(metric, kind, service, step, value, **labels):
    return {
        "run_id": "run-baro",
        "timestamp": T0 + timedelta(seconds=STEP * step),
        "metric_name": metric,
        "metric_kind": kind,
        "service_name": service,
        "service_instance_id": f"{service}-1",
        "value": value,
        "schema_version": "telemetry.v2",
        "quality_flags": [],
        **labels,
    }


def _counter(metric, service, increments, **labels):
    rows, total = [], 0.0
    for step, delta in enumerate(increments):
        total += delta
        rows.append(_row(metric, "counter", service, step, total, **labels))
    return rows


def _write_run(directory: Path, rows: list[dict]) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    pq.write_table(to_table(rows, METRIC_SCHEMA), directory / "metrics.parquet")
    manifest = {
        "run_id": "run-baro",
        "time_start": T0.isoformat().replace("+00:00", "Z"),
        "time_end": (T0 + timedelta(seconds=RUN_S)).isoformat().replace("+00:00", "Z"),
        "files": {"metrics": {"sha256": "x"}},
    }
    (directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return directory


STEPS = RUN_S // STEP + 1


def _scenario(tmp_path: Path, fault_service: str = "ai-worker") -> Path:
    """Mọi candidate trừ `media` có nhịp CPU dao động nhẹ; `fault_service` tăng CPU gấp 5 sau
    `INJECT`; `gateway` cũng có CPU (không phải candidate)."""
    rows: list[dict] = []
    fault_step = int((INJECT - T0).total_seconds()) // STEP
    for index, service in enumerate(
        [
            "identity",
            "course",
            "media-worker",
            "notification",
            "notification-worker",
            "scheduler",
            "scheduler-worker",
            "ai",
            "ai-worker",
            "gateway",
        ]
    ):
        increments = [
            0.5
            + 0.01
            * ((step + index) % 4)
            * (5 if service == fault_service and step >= fault_step else 1)
            + (2.0 if service == fault_service and step >= fault_step else 0.0)
            for step in range(STEPS)
        ]
        rows += _counter("process_cpu_time_seconds_total", service, increments)
    return _write_run(tmp_path / "run", rows)


def _incident(onset=INJECT, detected=DETECTED) -> Incident:
    return Incident(
        incident_id="inc-1",
        detected_at=detected,
        estimated_start_time=onset,
        symptom={"service": "ai-worker", "signal": "service.latency_p95", "first_seen": None},
    )


def _record() -> IncidentRecord:
    return IncidentRecord(
        path=Path("incidents-fused.json"),
        sha256="0" * 64,
        run_id="run-baro",
        detector="fused",
        generated_at="2026-11-30T12:00:00Z",
        anomalies_sha256=None,
        window_seconds=30,
        incidents=(_incident(),),
    )


# --- Ma trận từ metrics.parquet --------------------------------------------------------------


def test_testbed_matrix_derives_indicators_and_owners(tmp_path, config):
    n = 20
    rows: list[dict] = []
    rows += _counter("process_cpu_time_seconds_total", "identity", [0.5] * n)
    rows += [_row("process_memory_usage_bytes", "gauge", "identity", s, 1e8 + s) for s in range(n)]
    rows += _counter(
        "http_server_request_count_total", "identity", [10] * n, http_route_template="/x"
    )
    # Route probe bị noise.v1 bỏ: không làm tăng workload.
    rows += _counter(
        "http_server_request_count_total", "identity", [100] * n, http_route_template="/ready"
    )
    rows += _counter(
        "http_server_request_error_count_total", "identity", [1] * n, http_route_template="/x"
    )
    for le, per_step in (("0.1", 5), ("0.5", 9), ("+Inf", 10)):
        rows += _counter(
            "http_server_request_duration_seconds_bucket",
            "identity",
            [per_step] * n,
            le=le,
            http_route_template="/x",
        )
    rows += _counter(
        "lms_dependency_request_count_total",
        "course",
        [4] * n,
        dependency_identity="course-postgres",
        operation_name="query",
        status="ok",
    )
    rows += [
        _row(
            "rabbitmq_detailed_queue_messages_ready",
            "gauge",
            "ai-worker",
            s,
            float(s),
            queue="ai-worker--run-ai-job-v1",
        )
        for s in range(n)
    ]
    rows += _counter("process_cpu_time_seconds_total", "gateway", [1.0] * n)
    matrix = export_matrix(_write_run(tmp_path / "run", rows), config.candidates)

    assert matrix.times[1] - matrix.times[0] == STEP
    assert list(matrix.columns) == [
        "identity_cpu",
        "identity_mem",
        "identity_workload",
        "identity_error",
        "identity_latency-90",
        "course_dep-workload@course-postgres",
        "ai-worker_queue-messages-ready@ai-worker--run-ai-job-v1",
    ]
    # Mốc t đo khoảng (t − 5 s, t]: series có từ đầu artifact nên mốc đầu chỉ là mốc (0).
    assert matrix.columns["identity_cpu"][0] == 0.0
    assert matrix.columns["identity_cpu"][5] == pytest.approx(0.1)
    assert matrix.columns["identity_workload"][5] == pytest.approx(2.0)
    assert matrix.columns["identity_error"][5] == pytest.approx(0.2)
    assert matrix.columns["identity_mem"][5] == 1e8 + 5
    # p90 của 10 request/bước: 5 ≤ 0.1, 4 trong (0.1, 0.5], 1 > 0.5 → hạng 9 rơi đúng biên 0.5.
    assert matrix.columns["identity_latency-90"][5] == pytest.approx(0.5)
    assert matrix.columns["course_dep-workload@course-postgres"][5] == pytest.approx(0.8)
    assert matrix.columns["ai-worker_queue-messages-ready@ai-worker--run-ai-job-v1"][7] == 7.0
    assert not any(name.startswith(("gateway_", "media_")) for name in matrix.columns)


def test_testbed_matrix_end_cuts_grid(tmp_path, config):
    rows = _counter("process_cpu_time_seconds_total", "identity", [0.5] * 20)
    end = (T0 + timedelta(seconds=40)).timestamp()
    matrix = export_matrix(_write_run(tmp_path / "run", rows), config.candidates, end=end)
    assert matrix.times[-1] == end


# --- Tiền xử lý như main.py ------------------------------------------------------------------


def test_prepare_frame_mirrors_main_py_steps():
    pytest.importorskip("pandas")
    times = [float(t) for t in range(100, 130)]
    matrix = MetricMatrix(
        times=times,
        columns={
            "a_latency-50": [1.0] * 30,
            "a_latency-90": [None, 2.0, *([None] * 28)],
            "b_cpu": [None, None, 1.0, math.inf, *[float(i) for i in range(26)]],
        },
    )
    frame, window = prepare_frame(matrix, inject_time=120, pre_seconds=10, post_seconds=5)
    assert list(frame.columns) == ["time", "a_latency", "b_cpu"]
    assert window.pre_rows == 10 and window.post_rows == 5 and not window.truncated
    assert frame["time"].tolist() == [*range(110, 125)]
    # ffill lan 2.0 về sau; inf → NaN → giá trị trước (1.0); đầu chuỗi rỗng → 0.
    assert set(frame["a_latency"]) == {2.0}
    full, _ = prepare_frame(matrix, inject_time=120, pre_seconds=20, post_seconds=5)
    assert full["b_cpu"].tolist()[:4] == [0.0, 0.0, 1.0, 1.0]

    floored, window = prepare_frame(
        matrix, inject_time=120, pre_seconds=10, post_seconds=5, floor=115, cap=122
    )
    assert window.pre_rows == 5 and window.truncated
    assert window.post_rows == 2
    assert floored["time"].tolist() == [115, 116, 117, 118, 119, 120, 121]


# --- Ranking -------------------------------------------------------------------------------------


def test_ranking_takes_service_max_and_puts_missing_last(config):
    scores = {
        "ai_cpu": 3.0,
        "ai_dep-latency-90@ai-postgres": 9.0,
        "course_cpu": 9.0,
        "identity_mem": -1.0,
        "gateway_cpu": 50.0,
    }
    ordered = ranking(scores, config.candidates)
    assert [service for service, _ in ordered[:3]] == ["course", "ai", "identity"]
    assert ordered[0][1] == 9.0 and ordered[1][1] == 9.0
    assert len(ordered) == 10
    assert all(score is None for _, score in ordered[3:])
    rest = [service for service, _ in ordered[3:]]
    assert rest == [s for s in config.candidates.order if s not in ("course", "ai", "identity")]


# --- Chạy với RCAEval --------------------------------------------------------------------------


def test_run_incident_ranks_fault_service_and_result_is_valid(tmp_path, config):
    pytest.importorskip("RCAEval")
    run_dir = _scenario(tmp_path)
    matrix = export_matrix(run_dir, config.candidates)
    run = run_incident(_incident(), matrix, config, T0)
    assert not run.insufficient
    # Đoạn trước bị chặn ở hết warmup (T0 + 360 s), đoạn sau chỉ tới detected_at − 10 s.
    assert run.window.pre_start == (T0 + timedelta(seconds=360)).timestamp()
    assert run.window.truncated
    # Mốc 900..950 s: mẫu ở 950 s đã có ở detected_at (960 s) sau độ trễ 10 s.
    assert run.window.post_rows == 11
    result = to_result(run, _record(), config, "2026-11-30T12:00:00Z", {"telemetry": {}})
    assert schema_errors(result) == []
    assert ranking_violations(result, config.candidates) == []
    assert result["ranking"][0]["candidate"]["service"] == "ai-worker"
    assert result["ranking"][0]["evidence"][0]["labels"]["column"] == "ai-worker_cpu"
    assert result["ranking"][-1]["candidate"]["service"] == "media"
    assert result["ranking"][-1]["score"] is None
    assert result["model"]["config_ref"].startswith("baro.v1#baro:")


def test_short_pre_window_is_insufficient(tmp_path, config):
    pytest.importorskip("pandas")
    matrix = export_matrix(_scenario(tmp_path), config.candidates)
    early = T0 + timedelta(seconds=380)
    run = run_incident(_incident(early, early + timedelta(seconds=60)), matrix, config, T0)
    assert run.insufficient and "min_pre_seconds" in run.reason
    result = to_result(run, _record(), config, "2026-11-30T12:00:00Z", {})
    assert result["verdict"] == "insufficient_evidence" and result["ranking"] == []
    assert schema_errors(result) == []
    # Không có mẫu nào giữa inject_time và detected_at − 10 s.
    quick = run_incident(_incident(INJECT, INJECT + timedelta(seconds=9)), matrix, config, T0)
    assert quick.insufficient and "detected_at" in quick.reason


def test_config_overrides_validate_and_change_ref(config):
    assert config.with_overrides(pre_seconds=300).config_ref() != config.config_ref()
    with pytest.raises(BaselineError):
        config.with_overrides(min_pre_seconds=700)
    with pytest.raises(BaselineError):
        config.with_overrides(step_seconds=0)


def test_config_pins_match_lockfile_and_installed_package():
    """Phiên bản và hash wheel trong config phải khớp pyproject/uv.lock (một nguồn ghim)."""
    data = json.loads(DEFAULT_BARO_CONFIG.read_text(encoding="utf-8"))
    implementation = data["implementation"]
    pyproject = tomllib.loads((TRAINING_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert f"rcaeval=={implementation['version']}" in pyproject["dependency-groups"]["baro"]
    lock = (TRAINING_ROOT / "uv.lock").read_text(encoding="utf-8")
    wheel = re.escape(implementation["wheel"])
    assert re.search(rf'{wheel}", hash = "sha256:{implementation["wheel_sha256"]}"', lock)
    assert implementation["reference_main"]["url"].endswith(f"/{implementation['version']}/main.py")
    try:
        from importlib.metadata import version

        installed = version("rcaeval")
    except Exception:  # noqa: BLE001 - chưa cài nhóm baro
        return
    assert installed == implementation["version"]


def test_cli_writes_results_and_timings(tmp_path, capsys):
    pytest.importorskip("RCAEval")
    run_dir = _scenario(tmp_path)
    incidents = tmp_path / "incidents-fused.json"
    payload = {
        "run_id": "run-baro",
        "detector": "fused",
        "window_seconds": 30,
        "generated_at": "2026-11-30T12:00:00Z",
        "incidents": [
            {
                "incident_id": "inc-1",
                "detected_at": DETECTED.isoformat().replace("+00:00", "Z"),
                "estimated_start_time": INJECT.isoformat().replace("+00:00", "Z"),
                "first_symptom": {"service": "ai-worker"},
            }
        ],
    }
    incidents.write_text(json.dumps(payload), encoding="utf-8")
    args = [
        "baro",
        "--incidents",
        str(incidents),
        "--telemetry",
        str(run_dir),
        "--out-root",
        str(tmp_path / "results"),
    ]
    assert main(args) == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed["incidents"][0]["top"] == "ai-worker"
    root = tmp_path / "results" / "baro" / "run-baro"
    result = json.loads((root / "inc-1.json").read_text(encoding="utf-8"))
    assert result["model"]["inputs"]["telemetry"]["run_id"] == "run-baro"
    assert main(args) == 0  # chạy lại: file bất biến giống hệt, timings không nhân đôi
    capsys.readouterr()
    lines = (root / "timings.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1 and json.loads(lines[0])["T_base_seconds"] >= 0
    payload["run_id"] = "other"
    incidents.write_text(json.dumps(payload), encoding="utf-8")
    assert main(args) == 2
    assert "khác run" in capsys.readouterr().err


# --- RE2: chuyển đổi và hai đường ------------------------------------------------------------


def _re2_case(directory: Path, rows: int = 240, inject_at: int = 120) -> Path:
    """Case RE2 dựng tay (1 giây/dòng): `svc-b` tăng mạnh sau inject; có ô rỗng, inf, latency-50."""
    case = directory / "RE2-TT" / "svc-b_cpu" / "1"
    case.mkdir(parents=True)
    start = 1_706_145_604
    header = ["time", "svc-a_cpu", "svc-b_cpu", "svc-a_latency-50", "svc-a_latency-90", "svc-b_mem"]
    lines = [",".join(header)]
    for i in range(rows):
        a_cpu = f"{0.1 + 0.013 * (i % 7):.6f}"
        b_cpu = f"{0.2 + 0.011 * (i % 5) + (0.9 if i >= inject_at else 0):.6f}"
        lat90 = "" if i % 9 == 0 else ("inf" if i == 50 else f"{0.05 + 0.001 * (i % 3):.4f}")
        lines.append(f"{start + i},{a_cpu},{b_cpu},0.01,{lat90},{1e8 + 1000 * (i % 4)}")
    (case / "simple_metrics.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (case / "inject_time.txt").write_text(f"{start + inject_at}\n", encoding="utf-8")
    return case


MAIN_PY = Path(__file__).parent / "fixtures" / "rcaeval-1.12.3" / "main.py"


def test_main_py_fixture_is_the_pinned_file():
    data = json.loads(DEFAULT_BARO_CONFIG.read_text(encoding="utf-8"))
    pinned = data["implementation"]["reference_main"]["sha256"]
    assert hashlib.sha256(MAIN_PY.read_bytes()).hexdigest() == pinned


def test_re2_case_two_paths_give_same_ranking(tmp_path, config):
    pytest.importorskip("RCAEval")
    case = _re2_case(tmp_path)
    small = config.with_overrides(pre_seconds=60, post_seconds=60, min_pre_seconds=30)
    got = adapter_ranks(case, tmp_path / "work", RE2_TT, small)
    # Loader gốc: main.py nguyên văn (fixture ghim sha256); --length 2 = 60 dòng mỗi phía.
    reference, summary, _ = reference_ranks(
        MAIN_PY, {"svc-b_cpu_1": case}, RE2_TT, tmp_path / "reference", 2
    )
    assert reference == {"svc-b_cpu_1": got}
    assert summary == ["Avg@5-CPU:   1.0"]
    assert got[0] == "svc-b_cpu"
    artifact = tmp_path / "work" / "svc-b_cpu_1"
    manifest = json.loads((artifact / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["time_start"] == "2024-01-25T01:20:04Z"
    matrix = passthrough_matrix(artifact)
    assert list(matrix.columns) == [
        "svc-a_cpu",
        "svc-b_cpu",
        "svc-a_latency-50",
        "svc-a_latency-90",
        "svc-b_mem",
    ]
    assert matrix.columns["svc-a_latency-90"][0] is None
    assert math.isinf(matrix.columns["svc-a_latency-90"][50])


def test_convert_case_rows_follow_csv_column_order(tmp_path):
    pytest.importorskip("pandas")
    case = _re2_case(tmp_path, rows=3, inject_at=1)
    path = convert_case(case, tmp_path / "out", "run-x")
    table = pq.read_table(path)
    assert table.schema == METRIC_SCHEMA
    assert table.num_rows == 3 * 5
    assert table.column("metric_name").to_pylist()[:4] == ["cpu", "cpu", "cpu", "cpu"]
    assert set(table.column("metric_kind").to_pylist()) == {"gauge"}


# --- Tải RE2 bằng HTTP Range -----------------------------------------------------------------


def _zip_bytes() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("RE2-TT/", "")
        for case in ("ts-a-service_cpu/1", "ts-a-service_cpu/2", "ts-b-service_mem/1"):
            archive.writestr(f"RE2-TT/{case}/simple_metrics.csv", f"time,x_cpu\n1,{case}\n")
            archive.writestr(f"RE2-TT/{case}/inject_time.txt", "1\n")
            archive.writestr(f"RE2-TT/{case}/traces.csv", "big" * 1000)
    return buffer.getvalue()


def _range_server(payload: bytes, honour_range: bool = True):
    calls = {"n": 0}

    def handle(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        header = request.headers.get("Range")
        if not honour_range or header is None:
            return httpx.Response(200, content=payload)
        start, end = (int(x) for x in header.removeprefix("bytes=").split("-"))
        return httpx.Response(206, content=payload[start : end + 1])

    return httpx.Client(transport=httpx.MockTransport(handle)), calls


def _suite(payload: bytes) -> Suite:
    return Suite(
        name="RE2-TT",
        dataset="re2-tt",
        url="https://example.test/RE2-TT.zip",
        size=len(payload),
        md5="-",
        published={},
        published_avg5_by_fault={},
    )


def test_fetch_suite_reads_only_needed_members_and_reuses_cache(tmp_path):
    payload = _zip_bytes()
    client, calls = _range_server(payload)
    manifest = fetch_suite(client, _suite(payload), tmp_path, limit=2)
    assert manifest["cases"] == ["ts-a-service_cpu_1", "ts-a-service_cpu_2"]
    assert set(manifest["files"]) == {
        f"RE2-TT/ts-a-service_cpu/{n}/{name}"
        for n in (1, 2)
        for name in ("simple_metrics.csv", "inject_time.txt")
    }
    target = tmp_path / "RE2-TT" / "ts-a-service_cpu" / "1" / "simple_metrics.csv"
    assert target.read_text() == "time,x_cpu\n1,ts-a-service_cpu/1\n"
    entry = manifest["files"]["RE2-TT/ts-a-service_cpu/1/simple_metrics.csv"]
    assert entry["sha256"] == hashlib.sha256(target.read_bytes()).hexdigest()
    assert not (tmp_path / "RE2-TT" / "ts-a-service_cpu" / "1" / "traces.csv").exists()
    assert manifest["zip_md5_verified"] is False
    before = target.stat().st_mtime_ns
    fetch_suite(client, _suite(payload), tmp_path, limit=2)
    assert target.stat().st_mtime_ns == before  # khớp sha256 nên không ghi lại
    assert calls["n"] > 0


def test_fetch_suite_requires_range_support(tmp_path):
    payload = _zip_bytes()
    client, _ = _range_server(payload, honour_range=False)
    with pytest.raises(Re2CheckError, match="206"):
        fetch_suite(client, _suite(payload), tmp_path)


def test_service_metrics_use_rcaeval_evaluator():
    pytest.importorskip("RCAEval")
    from aiops_training.evaluation.rca.rcaeval_re2 import service_metrics

    metrics = service_metrics(
        {
            "ts-a-service_cpu_1": ["ts-a-service_cpu", "ts-b-service_mem"],
            "ts-a-service_mem_1": ["ts-b-service_cpu", "ts-a-mongo_mem", "ts-a-service_mem"],
        }
    )
    assert metrics["cases"] == 2
    assert metrics["AC@1"] == 0.5
    assert metrics["AC@3"] == 1.0
    assert metrics["Avg@5"] == pytest.approx((0.5 + 0.5 + 1 + 1 + 1) / 5)
    assert set(metrics["Avg@5_by_fault"]) == {"cpu", "mem"}


# --- Các ca do review bổ sung ------------------------------------------------------------------


def test_data_after_detected_at_does_not_change_scores(tmp_path, config):
    pytest.importorskip("RCAEval")
    matrix = export_matrix(_scenario(tmp_path), config.candidates)
    base = run_incident(_incident(), matrix, config, T0)
    cap = DETECTED.timestamp() - 10
    for values in matrix.columns.values():
        for i, moment in enumerate(matrix.times):
            if moment > cap:
                values[i] = 1e9
    changed = run_incident(_incident(), matrix, config, T0)
    assert changed.metric_scores == base.metric_scores


def test_constant_pre_segment_column_is_dropped_by_baro():
    """Hành vi của baro() (known_limitations): cột hằng ở đoạn trước bị bỏ dù đoạn sau tăng vọt."""
    pytest.importorskip("RCAEval")
    from aiops_training.rca.baro import run_baro

    times = [float(t) for t in range(0, 200, 5)]
    matrix = MetricMatrix(
        times=times,
        columns={
            "course_error": [0.0 if t < 100 else 50.0 for t in times],
            "course_cpu": [
                0.1 + 0.01 * (i % 3) + (1.0 if t >= 100 else 0) for i, t in enumerate(times)
            ],
        },
    )
    frame, _ = prepare_frame(matrix, 100, 100, 100)
    scores = run_baro(frame, 100)["scores"]
    assert "course_cpu" in scores and "course_error" not in scores


def test_all_constant_matrix_is_insufficient(config):
    pytest.importorskip("RCAEval")
    start = T0.timestamp()
    times = [start + 5 * i for i in range(STEPS)]
    matrix = MetricMatrix(times=times, columns={"identity_mem": [1.0] * STEPS})
    run = run_incident(_incident(), matrix, config, T0)
    assert run.insufficient and "drop_constant" in run.reason


def test_prior_incident_is_removed_from_pre_segment(tmp_path, config):
    pytest.importorskip("RCAEval")
    matrix = export_matrix(_scenario(tmp_path), config.candidates)
    prior = Incident(
        incident_id="inc-0",
        detected_at=T0 + timedelta(seconds=720),
        estimated_start_time=T0 + timedelta(seconds=700),
        symptom={},
        resolved_at=T0 + timedelta(seconds=800),
    )
    alone = run_incident(_incident(), matrix, config, T0)
    run = run_incident(_incident(), matrix, config, T0, (prior, _incident()))
    # Mốc 700..800 s (21 mốc 5 s) bị bỏ khỏi đoạn trước.
    assert alone.window.pre_rows - run.window.pre_rows == 21
    result = to_result(run, _record(), config, "2026-11-30T12:00:00Z", {})
    assert result["model"]["reference"]["excluded"] == [
        ["2026-11-30T09:11:40Z", "2026-11-30T09:13:20Z"]
    ]


def test_irregular_grid_is_rejected(tmp_path, config):
    rows = _counter("process_cpu_time_seconds_total", "identity", [0.5] * 10)
    shifted = _counter("process_cpu_time_seconds_total", "course", [0.5] * 10)
    for row in shifted:
        row["timestamp"] += timedelta(seconds=2)
    with pytest.raises(BaselineError, match="không đều"):
        export_matrix(_write_run(tmp_path / "run", rows + shifted), config.candidates)


def test_passthrough_rejects_duplicate_cells(tmp_path):
    rows = [_row("cpu", "gauge", "svc-a", 0, 1.0), _row("cpu", "gauge", "svc-a", 0, 2.0)]
    with pytest.raises(BaselineError, match="trùng"):
        passthrough_matrix(_write_run(tmp_path / "run", rows))


def test_fetch_suite_rejects_bad_crc_and_changed_files(tmp_path):
    buffer = io.BytesIO()
    content = b"time,x_cpu\n1,2\n"
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        archive.writestr("RE2-TT/ts-a-service_cpu/1/simple_metrics.csv", content)
        archive.writestr("RE2-TT/ts-a-service_cpu/1/inject_time.txt", "1\n")
    good = buffer.getvalue()
    bad = good.replace(content, b"time,x_cpu\n1,3\n", 1)
    client, _ = _range_server(bad)
    with pytest.raises(Re2CheckError, match="CRC"):
        fetch_suite(client, _suite(bad), tmp_path / "bad")
    client, _ = _range_server(good)
    expected = {"files": {"RE2-TT/ts-a-service_cpu/1/simple_metrics.csv": {"sha256": "0" * 64}}}
    with pytest.raises(Re2CheckError, match="sha256"):
        fetch_suite(client, _suite(good), tmp_path / "good", expected=expected)


def test_fetch_suite_limit_keeps_earlier_cases_in_cache_manifest(tmp_path):
    payload = _zip_bytes()
    client, _ = _range_server(payload)
    fetch_suite(client, _suite(payload), tmp_path, limit=3)
    run = fetch_suite(client, _suite(payload), tmp_path, limit=1)
    assert run["cases"] == ["ts-a-service_cpu_1"]
    saved = json.loads((tmp_path / "RE2-TT" / "fetch-manifest.json").read_text(encoding="utf-8"))
    assert len(saved["cases"]) == 3 and len(saved["files"]) == 6
