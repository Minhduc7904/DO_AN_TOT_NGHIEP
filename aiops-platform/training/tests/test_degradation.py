"""Phép biến đổi suy giảm E3 `degradation.v1` (task-06 tuần 18, evaluation-protocol-v1 mục 13)."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from aiops_training.features.pipeline import FeatureConfig, build_features
from aiops_training.telemetry.degradation import (
    DEFAULT_DEGRADATION_CONFIG,
    DROPPED_TRACE_FLAG,
    FILTERED,
    DegradationError,
    async_fallback_check,
    degrade,
    keep_fraction,
    load_degradation_config,
)
from aiops_training.telemetry.identity import RUNTIMES
from aiops_training.telemetry.schema import LOG_SCHEMA, METRIC_SCHEMA, SPAN_SCHEMA, to_table
from aiops_training.telemetry.validation.quality import evaluate

START = datetime(2026, 11, 17, 10, 0, 0, tzinfo=UTC)
WINDOW_S = 300
N_TRACES = 400
#: Runtime chỉ có một trace: bị bỏ thì trạng thái trace của nó là sampled_or_dropped.
LONELY = "scheduler-worker"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _metrics():
    rows = []
    for runtime in RUNTIMES:
        value = 1.0
        for second in range(0, WINDOW_S + 1, 5):
            value += 0.004
            base = {
                "run_id": "r",
                "timestamp": START + timedelta(seconds=second),
                "service_name": runtime,
                "service_version": "0.1.0",
                "service_instance_id": f"{runtime}-compose-1",
                "quality_flags": [],
            }
            rows.append(
                {
                    **base,
                    "metric_name": "process_cpu_time_seconds_total",
                    "metric_kind": "counter",
                    "value": value,
                }
            )
            rows.append(
                {
                    **base,
                    "metric_name": "http_server_request_count_total",
                    "metric_kind": "counter",
                    "http_route_template": "/x",
                    "value": float(second),
                }
            )
    return rows


def _trace_id(index: int) -> str:
    return f"{index:032x}"


def _spans():
    """`N_TRACES` trace gateway → course (2 span, cha-con), xoay vòng runtime cho span con, cộng một
    trace riêng của `LONELY`."""
    rows = []
    others = [r for r in RUNTIMES if r not in ("gateway", LONELY)]
    for index in range(N_TRACES):
        trace = _trace_id(index)
        at = START + timedelta(seconds=1 + index * WINDOW_S / N_TRACES * 0.9)
        for span_id, parent, runtime in (
            (f"{index:08x}00000000", None, "gateway"),
            (f"{index:08x}00000001", f"{index:08x}00000000", others[index % len(others)]),
        ):
            rows.append(
                {
                    "run_id": "r",
                    "trace_id": trace,
                    "span_id": span_id,
                    "parent_span_id": parent,
                    "service_name": runtime,
                    "service_version": "0.1.0",
                    "service_instance_id": f"{runtime}-compose-1",
                    "span_kind": "server" if parent is None else "producer",
                    "start_time": at,
                    "end_time": at + timedelta(milliseconds=20),
                    "status": "ok",
                    "quality_flags": [],
                }
            )
    rows.append({**rows[1], "trace_id": "f" * 32, "span_id": "f" * 16, "parent_span_id": None})
    rows[-1]["service_name"] = LONELY
    rows[-1]["span_kind"] = "consumer"
    rows[-1]["message_id"] = "m-1"
    return rows


def _logs():
    rows = []
    for index in range(N_TRACES):
        rows.append(
            {
                "run_id": "r",
                "timestamp": START + timedelta(seconds=2 + index * WINDOW_S / N_TRACES * 0.9),
                "level": "error" if index % 7 == 0 else "info",
                "service_name": "gateway",
                "service_version": "0.1.0",
                "service_instance_id": "gateway-compose-1",
                "trace_id": _trace_id(index),
                "span_id": f"{index:08x}00000000",
                "event": "http.server.request",
                "message": f"HTTP GET /x {index}",
                "attributes": '{"flags": "1"}',
                "quality_flags": [],
            }
        )
    # Hai access log cùng mili giây, cùng nội dung, khác trace: không phải bản ghi trùng.
    # Cả attributes cũng trùng: chỉ trace_id phân biệt hai log.
    rows.append({**rows[1], "trace_id": _trace_id(2)})
    # Log trỏ tới trace chưa từng có trong export (không do suy giảm): không gắn cờ.
    rows.append({**rows[0], "trace_id": "e" * 32, "message": "trace ngoài export"})
    return rows


@pytest.fixture
def source(tmp_path: Path) -> Path:
    target = tmp_path / "run" / "telemetry"
    target.mkdir(parents=True)
    files = {}
    for key, name, rows, schema in (
        ("metrics", "metrics.parquet", _metrics(), METRIC_SCHEMA),
        ("traces", "spans.parquet", _spans(), SPAN_SCHEMA),
        ("logs", "logs.parquet", _logs(), LOG_SCHEMA),
    ):
        path = target / name
        pq.write_table(to_table(rows, schema), path, compression="zstd")
        files[key] = {"path": name, "sha256": _sha(path), "record_count": len(rows)}
    manifest = {
        "artifact_manifest_version": "telemetry-artifact.v1",
        "artifact_id": "r--raw--x",
        "run_id": "r",
        "artifact_kind": "raw",
        "modality": "multimodal",
        "variant_kind": "full",
        "source_artifact_id": None,
        "modality_availability": {
            "metrics": "available",
            "traces": "truncated",
            "logs": "available",
        },
        "time_start": "2026-11-17T10:00:00Z",
        "time_end": "2026-11-17T10:05:00Z",
        "query_started_at": "2026-11-17T10:06:00Z",
        "export_config": {"exclude_probe_logs": True},
        "stats": {"traces": {"noise_excluded": 7}, "logs": {"probe_logs_excluded": 3}},
        "files": files,
        "record_count": sum(f["record_count"] for f in files.values()),
    }
    (target / "manifest.json").write_text(json.dumps(manifest))
    (target / "quality-report.json").write_text(json.dumps(evaluate(target)))
    return target


@pytest.fixture(scope="module")
def config():
    return load_degradation_config()


def _run(source: Path, config, name: str, out: Path | None = None) -> Path:
    target = out or source.parent / f"telemetry-{name}"
    degrade(source, target, config.variants[name], config)
    return target


def _rows(path: Path) -> list[dict]:
    return pq.read_table(path).to_pylist()


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_committed_config_matches_protocol(config):
    assert config.version == "degradation.v1" and isinstance(config.seed, int)
    kinds = {name: (v.degradation_type, dict(v.parameters)) for name, v in config.variants.items()}
    assert kinds == {
        "rq4-trace-keep50": ("trace_keep", {"keep_ratio": 0.5, "granularity": "whole_trace"}),
        "rq4-trace-keep10": ("trace_keep", {"keep_ratio": 0.1, "granularity": "whole_trace"}),
        "rq4-log-no-trace-id": ("log_trace_context_drop", {"fields": ["trace_id", "span_id"]}),
        "rq4-drop-m": ("modality_drop", {"modality": "M"}),
        "rq4-drop-t": ("modality_drop", {"modality": "T"}),
        "rq4-drop-l": ("modality_drop", {"modality": "L"}),
    }


@pytest.mark.parametrize(
    ("variant", "patch"),
    [
        ("rq4-trace-keep50", {"keep_ratio": 1.0}),
        ("rq4-trace-keep50", {"granularity": "span"}),
        ("rq4-log-no-trace-id", {"fields": ["trace_id"]}),
        ("rq4-drop-m", {"modality": "X"}),
    ],
)
def test_config_rejects_invalid_parameters(tmp_path, variant, patch):
    data = json.loads(DEFAULT_DEGRADATION_CONFIG.read_text(encoding="utf-8"))
    data["variants"][variant]["parameters"].update(patch)
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(data))
    with pytest.raises(DegradationError, match=variant):
        load_degradation_config(path)


def test_trace_keep_is_whole_trace_and_nested(source, config):
    spans = _rows(source / "spans.parquet")
    per_trace = Counter(row["trace_id"] for row in spans)
    kept = {}
    for name in ("rq4-trace-keep50", "rq4-trace-keep10"):
        out = _run(source, config, name)
        rows = _rows(out / "spans.parquet")
        kept[name] = set(Counter(row["trace_id"] for row in rows))
        # Cả trace: mọi span của trace giữ lại đều còn, không có span mồ côi.
        assert Counter(row["trace_id"] for row in rows) == {t: per_trace[t] for t in kept[name]}
        ratio = config.variants[name].parameters["keep_ratio"]
        assert kept[name] == {t for t in per_trace if keep_fraction(t, config.seed) < ratio}
        report = _json(out / "quality-report.json")
        assert report["traces_quality"]["missing_parent_relation_count"] == 0
        assert f"{FILTERED}:trace_keep" in report["degradation"]["expected_reasons"]
        # `truncated` là thiếu hụt của nguồn, không phải do suy giảm.
        assert report["degradation"]["other_reasons"] == ["truncated_modality:traces"]
        assert report["overall_status"] == "partial"
    assert kept["rq4-trace-keep10"] < kept["rq4-trace-keep50"] < set(per_trace)
    assert 0.35 < len(kept["rq4-trace-keep50"]) / len(per_trace) < 0.65
    assert len(kept["rq4-trace-keep10"]) / len(per_trace) < 0.2


def test_trace_keep_leaves_metrics_and_marks_logs_of_dropped_traces(source, config):
    out = _run(source, config, "rq4-trace-keep10")
    assert _sha(out / "metrics.parquet") == _sha(source / "metrics.parquet")
    kept = {row["trace_id"] for row in _rows(out / "spans.parquet")}
    exported = {row["trace_id"] for row in _rows(source / "spans.parquet")}
    before, after = _rows(source / "logs.parquet"), _rows(out / "logs.parquet")
    assert len(before) == len(after)
    marked = 0
    for old, new in zip(before, after, strict=True):
        flags = new.pop("quality_flags")
        old.pop("quality_flags")
        assert new == old  # mọi cột khác giữ nguyên, kể cả trace_id/span_id
        dropped = old["trace_id"] in exported and old["trace_id"] not in kept
        assert (DROPPED_TRACE_FLAG in flags) == dropped
        marked += dropped
    manifest = _json(out / "manifest.json")
    assert manifest["degradation"]["logs"]["logs_referencing_dropped_trace"] == marked > 0
    assert manifest["files"]["metrics"]["transformed"] is False
    report = _json(out / "quality-report.json")
    assert report["degradation"]["logs_referencing_dropped_trace"] == marked
    # Runtime có span ở nguồn nhưng trace duy nhất bị bỏ: sampled_or_dropped, không phải no_traffic.
    # Tiền điều kiện: với seed của config, trace duy nhất của LONELY bị bỏ ở keep10.
    assert "f" * 32 not in kept
    assert report["runtimes"][LONELY]["traces_state"] == "sampled_or_dropped"


def test_log_trace_context_drop_clears_only_trace_fields(source, config):
    out = _run(source, config, "rq4-log-no-trace-id")
    for name in ("metrics.parquet", "spans.parquet"):
        assert _sha(out / name) == _sha(source / name)
    before, after = _rows(source / "logs.parquet"), _rows(out / "logs.parquet")
    for old, new in zip(before, after, strict=True):
        assert new["trace_id"] is None and new["span_id"] is None
        for key in ("trace_id", "span_id"):
            old.pop(key), new.pop(key)
        assert new == old  # nội dung, thời điểm, service_name và cột khác giữ nguyên
    report = _json(out / "quality-report.json")
    assert report["logs_quality"]["log_correlation_ratio"] == 0
    assert "low_log_trace_correlation" not in report["reasons"]
    assert report["duplicate_quality"]["duplicate_log_record_count"] == 0
    assert report["degradation"]["other_reasons"] == ["truncated_modality:traces"]
    assert f"{FILTERED}:log_trace_context" in report["degradation"]["expected_reasons"]
    assert report["overall_status"] == "partial"


def test_log_trace_context_drop_refuses_trace_ids_in_attributes(source, config, tmp_path):
    path = source / "logs.parquet"
    rows = _logs()
    rows[0]["attributes"] = '{"trace_id": "abc"}'
    pq.write_table(to_table(rows, LOG_SCHEMA), path, compression="zstd")
    manifest = _json(source / "manifest.json")
    manifest["files"]["logs"]["sha256"] = _sha(path)
    (source / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(DegradationError, match="attributes"):
        _run(source, config, "rq4-log-no-trace-id")
    assert not (source.parent / "telemetry-rq4-log-no-trace-id").exists()


@pytest.mark.parametrize(
    ("name", "modality", "file"),
    [
        ("rq4-drop-m", "metrics", "metrics.parquet"),
        ("rq4-drop-t", "traces", "spans.parquet"),
        ("rq4-drop-l", "logs", "logs.parquet"),
    ],
)
def test_modality_drop_is_filtered_not_zero(source, config, name, modality, file):
    out = _run(source, config, name)
    manifest = _json(out / "manifest.json")
    assert not (out / file).exists() and modality not in manifest["files"]
    assert manifest["modality_availability"][modality] == FILTERED
    for other, entry in manifest["files"].items():
        assert entry["sha256"] == _json(source / "manifest.json")["files"][other]["sha256"]
    report = _json(out / "quality-report.json")
    assert report["overall_status"] == "partial", report["reasons"]
    assert report["degradation"]["expected_reasons"] == [f"{FILTERED}:{modality}"]
    assert all("telemetry_silent" not in r for r in report["reasons"])
    if modality != "metrics":
        assert {info[f"{modality}_state"] for info in report["runtimes"].values()} == {FILTERED}
    # Feature: modality bị bỏ để rỗng, không phải 0.
    service = build_features(out, FeatureConfig(window_s=30)).service_rows
    column = {"metrics": "request_rate", "traces": "span_count", "logs": "log_count"}[modality]
    assert service and all(row[column] is None for row in service)
    kept = {"metrics": "span_count", "traces": "log_count", "logs": "span_count"}[modality]
    assert any(row[kept] for row in service)


def test_derived_artifact_lineage_and_reproducible(source, config, tmp_path):
    first = _run(source, config, "rq4-trace-keep50")
    second = _run(source, config, "rq4-trace-keep50", out=tmp_path / "again")
    a, b = _json(first / "manifest.json"), _json(second / "manifest.json")
    assert a["files"] == b["files"] and a["artifact_id"] == b["artifact_id"]
    assert a["artifact_id"] == "r--raw--x--rq4-trace-keep50"
    assert a["source_artifact_id"] == "r--raw--x" and a["run_id"] == "r"
    assert a["artifact_kind"] == "derived" and a["variant_kind"] == "degraded"
    assert a["source_manifest_sha256"] == _sha(source / "manifest.json")
    assert a["transformation_type"] == "trace_keep"
    assert a["transformation_seed"] == config.seed
    assert a["transformation_config_sha256"] == config.sha256
    assert a["transformation_parameters"] == {"keep_ratio": 0.5, "granularity": "whole_trace"}
    assert a["query_started_at"] == "2026-11-17T10:06:00Z"
    report = _json(first / "quality-report.json")
    assert (
        report["artifact_id"]
        == a["artifact_id"]
        == report["quality_report_id"][: -len("--quality")]
    )
    assert a["quality_report_id"] == report["quality_report_id"]
    assert report["variant_kind"] == "degraded"


def test_refuses_overwrite_and_degraded_source(source, config):
    out = _run(source, config, "rq4-drop-l")
    with pytest.raises(DegradationError, match="đã tồn tại"):
        _run(source, config, "rq4-drop-l")
    with pytest.raises(DegradationError, match="đầy đủ"):
        _run(out, config, "rq4-drop-t", out=source.parent / "chained")
    # Nguồn bị sửa sau khi export: sha256 khác manifest.
    with (source / "metrics.parquet").open("ab") as handle:
        handle.write(b"x")
    with pytest.raises(DegradationError, match="sha256"):
        _run(source, config, "rq4-drop-t")


def test_full_quality_report_has_no_degradation_block(source):
    report = _json(source / "quality-report.json")
    assert "degradation" not in report and not any(FILTERED in r for r in report["reasons"])


def test_async_fallback_check(source):
    result = async_fallback_check(source)
    assert result["producer"] == {"spans": N_TRACES, "with_message_id": 0}
    assert result["consumer"] == {"spans": 1, "with_message_id": 1}
    assert result["feasible"] is False


def test_log_drop_keeps_low_correlation_of_source(source, config):
    """Thiếu hụt của nguồn (log không có trace_id dưới ngưỡng) không bị che bởi phép biến đổi."""
    path = source / "logs.parquet"
    rows = _logs()
    for row in rows[: len(rows) // 5]:
        row["trace_id"] = None
    pq.write_table(to_table(rows, LOG_SCHEMA), path, compression="zstd")
    manifest = _json(source / "manifest.json")
    manifest["files"]["logs"]["sha256"] = _sha(path)
    (source / "manifest.json").write_text(json.dumps(manifest))
    assert "low_log_trace_correlation" in evaluate(source)["reasons"]
    report = _json(_run(source, config, "rq4-log-no-trace-id") / "quality-report.json")
    assert "low_log_trace_correlation" in report["degradation"]["other_reasons"]
    assert f"{FILTERED}:log_trace_context" in report["degradation"]["expected_reasons"]


@pytest.mark.parametrize("key", ["traceId", "otel.span_id", "traceparent"])
def test_log_drop_refuses_other_trace_link_keys(source, config, key):
    path = source / "logs.parquet"
    rows = _logs()
    rows[3]["attributes"] = json.dumps({key: "x"})
    pq.write_table(to_table(rows, LOG_SCHEMA), path, compression="zstd")
    manifest = _json(source / "manifest.json")
    manifest["files"]["logs"]["sha256"] = _sha(path)
    (source / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(DegradationError, match=key):
        _run(source, config, "rq4-log-no-trace-id")


def test_features_manifest_records_variant_lineage(source, config):
    out = _run(source, config, "rq4-drop-t")
    meta = build_features(out, FeatureConfig(window_s=30)).meta
    assert meta["input_artifact"] == {
        "artifact_id": "r--raw--x--rq4-drop-t",
        "source_artifact_id": "r--raw--x",
        "analysis_variant_id": "rq4-drop-t",
    }
    assert "input_artifact" not in build_features(source, FeatureConfig(window_s=30)).meta


def test_degrade_cli_and_feasibility(source, tmp_path, capsys):
    from aiops_training.cli import main

    assert main(["degrade", str(source), "--variant", "rq4-drop-l"]) == 0
    assert (source.parent / "telemetry-rq4-drop-l" / "quality-report.json").is_file()
    assert main(["degrade", str(source), "--variant", "khong-co"]) == 2
    runs = source.parent.parent
    (runs / "r").mkdir()
    (runs / "r" / "telemetry").symlink_to(source)
    out = tmp_path / "report.json"
    code = main(
        ["degradation-feasibility", "--runs-dir", str(runs), "--run", "r"]
        + ["--work-dir", str(tmp_path / "work"), "--out", str(out), "--after-commit", "HEAD"]
    )
    assert code == 0
    report = _json(out)
    variants = report["runs"]["r"]["variants"]
    assert set(variants) == {"rq4-full", *load_degradation_config().variants}
    for name, row in variants.items():
        if name == "rq4-full":
            continue
        assert row["quality"]["overall_status"] == "partial", name
        assert all(step["ok"] for step in row["pipeline"].values()), (name, row["pipeline"])
        # Không ghi số cửa sổ bị cờ của detector (không đọc kết quả phát hiện).
        assert "flagged" not in json.dumps(row["pipeline"])
    assert report["after_commit"]["commit"] and report["code"]["pyarrow"]
    assert report["runs"]["r"]["async_fallback"]["feasible"] is False
    assert main(["degradation-report", str(out)]) == 0
    tables = out.with_suffix(".md").read_text(encoding="utf-8")
    assert tables.count("| `r` |") == 1 + 6 + 1  # rq4-full, 6 biến thể, dòng fallback async
    # Commit không có trong lịch sử thì từ chối.
    assert (
        main(
            ["degradation-feasibility", "--runs-dir", str(runs), "--run", "r"]
            + ["--work-dir", str(tmp_path / "w2"), "--out", str(out), "--after-commit", "0" * 40]
        )
        == 2
    )
