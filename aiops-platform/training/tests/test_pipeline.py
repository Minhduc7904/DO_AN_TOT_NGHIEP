"""Pipeline một lệnh `analyze` (task-07 tuần 18): nối đúng các lệnh đã có, mã thoát theo bước, lỗi
gốc được giữ, manifest lần chạy có sha256 khớp file, không đọc ground truth."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pyarrow.parquet as pq
import pytest
from test_degradation import source  # noqa: F401 - fixture artifact đầy đủ dựng tay

from aiops_training.cli import main
from aiops_training.pipeline.analyze import EXIT_CODES, flags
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


def test_input_error_keeps_original_message(source, tmp_path, capsys):  # noqa: F811
    (source / "spans.parquet").unlink()
    assert _analyze(source, tmp_path / "out") == EXIT_CODES["input"]
    assert "spans.parquet" in capsys.readouterr().err


def test_step_error_keeps_command_stderr(source, tmp_path, capsys, monkeypatch):  # noqa: F811
    from aiops_training.pipeline import analyze as module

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


def test_with_baselines_runs_frozen_methods(source, tmp_path, capsys):  # noqa: F811
    pytest.importorskip("RCAEval")
    assert _analyze(source, tmp_path / "out", "--analysis-id", "b", "--with-baselines") == 0
    capsys.readouterr()
    manifest = json.loads((tmp_path / "out" / "r" / "b" / "pipeline-manifest.json").read_text())
    frozen = json.loads(
        (Path(__file__).parents[1] / "configs" / "rca-e2-v1.json").read_text("utf-8")
    )["baselines"]
    assert {k: v for k, v in manifest["config_refs"].items() if k != "rca-engine"} == {
        name: entry["config_ref"] for name, entry in frozen.items()
    }
