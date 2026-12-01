"""Pipeline một lệnh `analyze` (task-07 tuần 18): nối đúng các lệnh đã có, mã thoát theo bước, lỗi
gốc được giữ, manifest lần chạy có sha256 khớp file, không đọc ground truth."""

from __future__ import annotations

import hashlib
import json
from datetime import timedelta
from pathlib import Path

import pyarrow.parquet as pq
import pytest
from test_degradation import START, source  # noqa: F401 - fixture artifact đầy đủ dựng tay
from test_graph import T0
from test_rca_baselines import row, write_anomalies

from aiops_training.cli import main
from aiops_training.pipeline import analyze as module
from aiops_training.pipeline.analyze import ALLOWED_COMMANDS, EXIT_CODES, flags
from aiops_training.telemetry.degradation import degrade, load_degradation_config


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _analyze(artifact: Path, out: Path, *extra: str) -> int:
    return main(["analyze", "--telemetry", str(artifact), "--out-root", str(out), *extra])


def test_analyze_runs_every_step_and_manifest_matches_files(source, tmp_path, capsys):  # noqa: F811
    out = tmp_path / "out"
    assert _analyze(source, out, "--analysis-id", "a1") == 0
    root = out / "r" / "a1"
    manifest = json.loads((root / "pipeline-manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "completed" and manifest["exit_code"] == 0
    steps = [step["step"] for step in manifest["steps"]]
    assert steps == [
        "input",
        "quality",
        "features",
        "apply_baseline",
        "detect",
        "detect",
        "incidents",
        "engine",
    ]
    for rel, digest in manifest["files_sha256"].items():
        assert _sha(root / rel) == digest, rel
    # Artifact nguồn được chép nguyên (sha256 theo manifest nguồn), nguồn không bị ghi thêm.
    source_manifest = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
    for entry in source_manifest["files"].values():
        assert manifest["files_sha256"][f"telemetry/{entry['path']}"] == entry["sha256"]
    assert not (source / "features-w30").exists()
    # Tham số ghi tương đối, không mang đường dẫn tuyệt đối của máy chạy.
    for step in manifest["steps"][1:]:
        assert not any(arg.startswith(str(tmp_path)) for arg in step["args"]), step
    assert manifest["config_refs"]["rca-engine"].startswith("rca-engine-dev.v1#")
    assert (root / "summary.md").is_file()
    assert "Kết quả phân tích" in capsys.readouterr().out
    # Lần chạy mới không ghi đè thư mục cũ.
    assert _analyze(source, out, "--analysis-id", "a1") == EXIT_CODES["input"]
    assert "đã tồn tại" in capsys.readouterr().err


def test_quality_fail_stops_unless_continue(source, tmp_path, capsys):  # noqa: F811
    path = source / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["modality_availability"]["logs"] = "error"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    out = tmp_path / "out"
    assert _analyze(source, out, "--analysis-id", "stop") == EXIT_CODES["quality_gate"]
    err = capsys.readouterr().err
    assert "quality_gate" in err and "missing_modality:logs" in err
    failed = json.loads((out / "r" / "stop" / "pipeline-manifest.json").read_text("utf-8"))
    assert failed["status"] == "failed" and failed["error"]["step"] == "quality_gate"
    assert not (out / "r" / "stop" / "results").exists()
    assert _analyze(source, out, "--analysis-id", "go", "--continue-on-quality-fail") == 0
    capsys.readouterr()


def test_input_error_keeps_original_message_and_writes_manifest(source, tmp_path, capsys):  # noqa: F811
    (source / "spans.parquet").unlink()
    assert _analyze(source, tmp_path / "out", "--analysis-id", "x") == EXIT_CODES["input"]
    assert "spans.parquet" in capsys.readouterr().err
    manifest = json.loads((tmp_path / "out" / "r" / "x" / "pipeline-manifest.json").read_text())
    assert manifest["status"] == "failed" and manifest["error"]["step"] == "input"


def test_command_exception_is_step_error_with_traceback(source, tmp_path, capsys):  # noqa: F811
    """Lệnh ném exception (parquet hỏng dù sha256 khớp manifest) ở bước nhận mã 1 là bình thường
    (quality): vẫn là lỗi của bước, giữ exception gốc, manifest có traceback."""
    path = source / "metrics.parquet"
    path.write_bytes(b"khong phai parquet")
    manifest = json.loads((source / "manifest.json").read_text())
    manifest["files"]["metrics"]["sha256"] = _sha(path)
    (source / "manifest.json").write_text(json.dumps(manifest))
    assert _analyze(source, tmp_path / "out", "--analysis-id", "q") == EXIT_CODES["quality"]
    assert "quality thoát mã 1" in capsys.readouterr().err
    written = json.loads((tmp_path / "out" / "r" / "q" / "pipeline-manifest.json").read_text())
    step = written["steps"][-1]
    assert step["step"] == "quality" and "Traceback" in step["traceback"]


def test_unsafe_analysis_id_is_refused(source, tmp_path, capsys):  # noqa: F811
    assert _analyze(source, tmp_path / "out", "--analysis-id", "../x") == EXIT_CODES["input"]
    assert "không hợp lệ" in capsys.readouterr().err
    assert not (tmp_path / "out" / "x").exists()


def test_only_allowed_commands():
    with pytest.raises(module.StepError, match="không thuộc pipeline"):
        module._cli(module.Analysis(Path("/tmp"), "r", "a"), "report", ["evaluate-rca"])
    assert "evaluate-rca" not in ALLOWED_COMMANDS and "ground-truth" not in ALLOWED_COMMANDS


def test_step_error_keeps_command_stderr(source, tmp_path, capsys, monkeypatch):  # noqa: F811
    monkeypatch.setattr(module, "BASELINE_FILE", "baselines/khong-co.json")
    assert _analyze(source, tmp_path / "out", "--analysis-id", "b") == EXIT_CODES["apply_baseline"]
    err = capsys.readouterr().err
    assert "apply-baseline" in err and "khong-co.json" in err


@pytest.mark.parametrize("variant", ["rq4-drop-m", "rq4-drop-t", "rq4-drop-l"])
def test_degraded_artifact_runs_with_remaining_modalities(source, tmp_path, variant, capsys):  # noqa: F811
    config = load_degradation_config()
    derived = tmp_path / f"telemetry-{variant}"
    degrade(source, derived, config.variants[variant], config)
    assert _analyze(derived, tmp_path / "out", "--analysis-id", variant) == 0
    capsys.readouterr()
    manifest = json.loads(
        (tmp_path / "out" / "r" / variant / "pipeline-manifest.json").read_text("utf-8")
    )
    assert manifest["steps"][0]["analysis_variant_id"] == variant
    assert manifest["quality_status"] == "partial"


def test_pipeline_outputs_equal_individual_commands(source, tmp_path, capsys):  # noqa: F811
    """Cùng run: feature, bảng z, anomalies trùng sha256; incident trùng trừ thời điểm sinh."""
    assert _analyze(source, tmp_path / "out", "--analysis-id", "p") == 0
    pipeline = tmp_path / "out" / "r" / "p" / "telemetry" / "features-w30"
    single = source / "features-w30"
    from aiops_training.graph.config import TRAINING_ROOT

    assert main(["features", str(source), "--window-s", "30"]) == 0
    baseline = TRAINING_ROOT / "baselines" / "dataset-v0-w30.json"
    assert main(["apply-baseline", str(single), "--baseline", str(baseline)]) == 0
    detector = TRAINING_ROOT / "configs" / "detector-e1-v1.json"
    for name in ("fused", "static"):
        assert main(["detect", str(single), "--detector", name, "--config", str(detector)]) == 0
    incident = TRAINING_ROOT / "configs" / "incident-e1-v1.json"
    anomalies = single / "anomalies" / "anomalies-fused.parquet"
    assert main(["incidents", str(anomalies), "--config", str(incident)]) == 0
    capsys.readouterr()
    for rel in (
        "service_windows.parquet",
        "edge_windows.parquet",
        "queue_windows.parquet",
        "service_windows_z.parquet",
        "edge_windows_z.parquet",
        "queue_windows_z.parquet",
    ):
        assert pq.read_table(pipeline / rel).equals(pq.read_table(single / rel)), rel
    for name in ("fused", "static"):
        rel = f"anomalies/anomalies-{name}.parquet"
        assert pq.read_table(pipeline / rel).equals(pq.read_table(single / rel)), rel

    def incidents(folder: Path) -> list:
        return json.loads((folder / "anomalies" / "incidents-fused.json").read_text())["incidents"]

    assert incidents(pipeline) == incidents(single)


def test_flags_match_selection_runner_format():
    assert flags({"weights": {"A": 0.3, "T": 0.2}, "max_path_length": 2}) == [
        "--weights=A=0.3,T=0.2",
        "--max-path-length=2",
    ]
    frozen = json.loads(
        (Path(__file__).parents[1] / "configs" / "rca-engine-v1.json").read_text("utf-8")
    )["engine"]
    assert flags(frozen["overrides"]) == frozen["cli_flags"]


# --- Có incident: chạy engine và baseline thật -------------------------------------------------

DETECTED = START + timedelta(seconds=250)


def _fake_detect(analysis) -> None:
    """Thay bước detect/incidents bằng anomalies và incident dựng tay của run `r` (fixture 5 phút
    không đủ để detector fused mở incident); các bước còn lại chạy thật."""
    shift = START - T0
    rows = [
        row("course", 200, 3.0, key="service.latency_p95@course"),
        row("media", 210, 2.0, key="service.error_rate@media"),
        row("gateway", 220, 6.0, key="edge.error_ratio@gateway|gateway-course"),
    ]
    for item in rows:
        item.update(
            run_id="r",
            window_start=item["window_start"] + shift,
            window_end=item["window_end"] + shift,
        )
    folder = analysis.anomalies_dir
    fused = write_anomalies(folder / "anomalies-fused.parquet", rows)
    write_anomalies(
        folder / "anomalies-static.parquet", [{**r, "detector": "static"} for r in rows]
    )
    record = {
        "schema": "incident-record.v1",
        "run_id": "r",
        "detector": "fused",
        "generated_at": "2026-11-30T12:00:00Z",
        "lineage": {"anomalies_sha256": _sha(fused)},
        "incidents": [
            {
                "incident_id": "inc-1",
                "detected_at": DETECTED.isoformat().replace("+00:00", "Z"),
                "estimated_start_time": (DETECTED - timedelta(seconds=40))
                .isoformat()
                .replace("+00:00", "Z"),
                "first_symptom": {
                    "service": "gateway",
                    "signal": "edge.error_ratio",
                    "window_start": (START + timedelta(seconds=220))
                    .isoformat()
                    .replace("+00:00", "Z"),
                },
            }
        ],
    }
    (folder / "incidents-fused.json").write_text(json.dumps(record), encoding="utf-8")


def _result(root: Path, variant: str) -> dict:
    return json.loads((root / "results" / variant / "r" / "inc-1.json").read_text("utf-8"))


def test_with_incident_engine_and_frozen_baselines(source, tmp_path, capsys, monkeypatch):  # noqa: F811
    pytest.importorskip("RCAEval")
    monkeypatch.setattr(module, "_detect", _fake_detect)
    assert _analyze(source, tmp_path / "out", "--analysis-id", "b", "--with-baselines") == 0
    out = capsys.readouterr().out
    assert "inc-1" in out and "RCA engine" in out
    root = tmp_path / "out" / "r" / "b"
    frozen = json.loads(
        (Path(__file__).parents[1] / "configs" / "rca-e2-v1.json").read_text("utf-8")
    )["baselines"]
    engine = json.loads(
        (Path(__file__).parents[1] / "configs" / "rca-engine-v1.json").read_text("utf-8")
    )["engine"]
    # config_ref đọc từ chính file kết quả (không phải từ bản ghi freeze mà pipeline đã chép).
    refs = {name: _result(root, name)["model"]["config_ref"] for name in frozen}
    assert refs == {name: entry["config_ref"] for name, entry in frozen.items()}
    assert _result(root, "rca-engine")["model"]["config_ref"] == engine["config_ref"]
    summary = json.loads((root / "summary.json").read_text("utf-8"))
    assert set(summary["incidents"][0]["top1_by_method"]) == {"rca-engine", *frozen}

    # Cùng đầu vào, chạy `rca-engine` riêng lẻ: kết quả trùng.
    single = tmp_path / "single"
    anomalies = root / "telemetry" / "features-w30" / "anomalies"
    args = ["rca-engine", "--incidents", str(anomalies / "incidents-fused.json")]
    args += ["--anomalies", str(anomalies / "anomalies-fused.parquet")]
    args += ["--telemetry", str(root / "telemetry"), "--out-root", str(single)]
    args += ["--features", str(root / "telemetry" / "features-w30"), *engine["cli_flags"]]
    assert main(args) == 0
    capsys.readouterr()
    alone = json.loads((single / "rca-engine" / "r" / "inc-1.json").read_text("utf-8"))
    assert alone == _result(root, "rca-engine")


def test_with_incident_on_degraded_and_failed_quality(source, tmp_path, capsys, monkeypatch):  # noqa: F811
    monkeypatch.setattr(module, "_detect", _fake_detect)
    config = load_degradation_config()
    derived = tmp_path / "telemetry-rq4-drop-t"
    degrade(source, derived, config.variants["rq4-drop-t"], config)
    assert _analyze(derived, tmp_path / "out", "--analysis-id", "t") == 0
    result = _result(tmp_path / "out" / "r" / "t", "rca-engine")
    assert result["model"]["inputs"]["telemetry"]["unavailable_modalities"] == ["traces"]
    assert result["model"]["graph_ref"] is None
    # Log khai `error` và file log vắng mặt, gate fail: chạy tiếp thì engine trả insufficient.
    (source / "logs.parquet").unlink()
    manifest = json.loads((source / "manifest.json").read_text())
    manifest["modality_availability"]["logs"] = "error"
    del manifest["files"]["logs"]
    (source / "manifest.json").write_text(json.dumps(manifest))
    assert _analyze(source, tmp_path / "out", "--analysis-id", "f") == EXIT_CODES["quality_gate"]
    assert (
        _analyze(source, tmp_path / "out", "--analysis-id", "g", "--continue-on-quality-fail") == 0
    )
    capsys.readouterr()
    failed = _result(tmp_path / "out" / "r" / "g", "rca-engine")
    assert failed["verdict"] == "insufficient_evidence" and failed["ranking"] == []


def test_export_gets_runner_timeout(monkeypatch, tmp_path):
    """`--k6-summary`: export nhận timeout 60 s như runner (15 s mặc định của export quá ngắn)."""
    seen = {}

    def fake_analyze(options):
        seen["args"] = options.export_args
        raise module.StepError("export", "dừng thử")

    monkeypatch.setattr("aiops_training.pipeline.cli.analyze", fake_analyze)
    summary = tmp_path / "k6-summary.json"
    summary.write_text("{}")
    code = main(["analyze", "--k6-summary", str(summary), "--out-root", str(tmp_path)])
    assert code == EXIT_CODES["export"]
    assert seen["args"][-2:] == ["--timeout-seconds", "60.0"]
