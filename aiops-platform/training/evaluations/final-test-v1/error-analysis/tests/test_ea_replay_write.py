"""Test phần không cần code freeze của `replay.py`: ghi output, đọc thủ tục, thay đường dẫn.

Chạy: xem README.md (mục Test).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import replay  # noqa: E402

SCRIPT = """#!/usr/bin/env bash
conditions=(rq4-trace-keep50 rq4-drop-t)
e5_configs=(e5-evidence-m e5-no-graph)
methods=(rca-engine baro)
engine_flags=(--weights=A=0.3,T=0.2,P=0.2,E=0.2,V=0.1 --max-path-length=2)
"""


def _freeze(tmp_path: Path, script: str, flags: list[str]) -> Path:
    root = tmp_path / "freeze"
    (root / "aiops-platform/experiments/freeze").mkdir(parents=True)
    (root / "aiops-platform/training/configs").mkdir(parents=True)
    (root / "aiops-platform/experiments/freeze/final-analysis.sh").write_text(script, "utf-8")
    record = {"engine": {"cli_flags": flags}}
    (root / "aiops-platform/training/configs/rca-engine-v1.json").write_text(
        json.dumps(record), "utf-8"
    )
    return root


def test_procedure_reads_conditions_variants_and_flags(tmp_path: Path) -> None:
    flags = ["--weights=A=0.3,T=0.2,P=0.2,E=0.2,V=0.1", "--max-path-length=2"]
    steps = replay.procedure(_freeze(tmp_path, SCRIPT, flags))
    assert steps == {
        "conditions": ["rq4-full", "rq4-trace-keep50", "rq4-drop-t"],
        "e5": ["e5-evidence-m", "e5-no-graph", "e5-detector-robust-z"],
        "engine_flags": flags,
    }


def test_procedure_stops_when_flags_disagree(tmp_path: Path) -> None:
    with pytest.raises(replay.ReplayError, match="khác cli_flags"):
        replay.procedure(_freeze(tmp_path, SCRIPT, ["--max-path-length=3"]))
    twice = SCRIPT + "engine_flags=(--max-path-length=2)\n"
    with pytest.raises(replay.ReplayError, match="đúng một dòng engine_flags"):
        replay.procedure(_freeze(tmp_path / "b", twice, []))


def test_write_outputs_refuses_changed_files_before_writing_any(tmp_path: Path) -> None:
    out = tmp_path / "out"
    first = {Path("a/x.json"): '{"v": 1}\n', Path("b/y.json"): '{"v": 2}\n'}
    assert replay.write_outputs(first, out, force=False) == ["a/x.json", "b/y.json"]
    # Ghi lại cùng nội dung: được.
    replay.write_outputs(first, out, force=False)
    changed = {Path("a/x.json"): '{"v": 1}\n', Path("b/y.json"): '{"v": 3}\n', Path("c.json"): "{}"}
    with pytest.raises(replay.ReplayError, match="b/y.json"):
        replay.write_outputs(changed, out, force=False)
    assert not (out / "c.json").exists()
    assert (out / "b/y.json").read_text("utf-8") == '{"v": 2}\n'
    replay.write_outputs(changed, out, force=True)
    assert (out / "b/y.json").read_text("utf-8") == '{"v": 3}\n'


def test_placeholders_hide_machine_paths() -> None:
    home = str(Path.home())
    places = {f"{home}/DATN/work": "<work>", f"{home}/DATN/work/pipeline/r": "<run>"}
    assert replay._placeholders(f"{home}/DATN/work/pipeline/r/x", places) == "<run>/x"
    assert replay._placeholders(f"{home}/DATN/work/e5", places) == "<work>/e5"
    assert replay._placeholders(f"{home}/khác", places) == "~/khác"


def test_placeholders_respect_path_boundaries() -> None:
    places = {"/data/work": "<work>"}
    assert replay._placeholders("/data/work2/x", places) == "/data/work2/x"
    assert replay._placeholders("/data/work", places) == "<work>"


def test_check_freeze_requires_freeze_head_and_clean_code(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    answers = {"rev-parse": replay.FREEZE_COMMIT + "\n", "status": ""}
    monkeypatch.setattr(replay, "_git", lambda _root, command, *_: answers[command])
    replay.check_freeze(tmp_path)
    answers["status"] = " M aiops-platform/training/src/aiops_training/rca/engine/ranker.py\n"
    with pytest.raises(replay.ReplayError, match="khác commit freeze"):
        replay.check_freeze(tmp_path)
    answers["rev-parse"] = "2459c5c8d7d8a88527ae8ae02996cf4497f8c9ee\n"
    with pytest.raises(replay.ReplayError, match="cần 599f9a0"):
        replay.check_freeze(tmp_path)


# --- Điều phối trên dữ liệu dựng tay: lệnh thay bằng hàm ghi kết quả có sẵn ---------------------


class _Incident:
    def __init__(self, incident_id: str) -> None:
        self.incident_id = incident_id


class _Run:
    def __init__(self, incident_id: str) -> None:
        self.incident = _Incident(incident_id)


def _result(score: float) -> dict:
    return {
        "incident_id": "inc-1",
        "verdict": "ranked",
        "model": {"inputs": {"anomalies_sha256": "11"}},
        "ranking": [{"rank": 1, "candidate": {"service": "identity"}, "score": score}],
    }


def _stub(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, replayed_score: float) -> list[str]:
    """Đích có score 0,9; lệnh giả ghi `replayed_score`. Trả các bước đã chạy."""
    predictions = tmp_path / "predictions"
    (predictions / "rca-engine" / "run-1").mkdir(parents=True)
    (predictions / "rca-engine" / "run-1" / "inc-1.json").write_text(json.dumps(_result(0.9)))
    job = replay.Job("rca-engine", "rca-engine", ["rca-engine", "--out-root", "R"], "R",
                     predictions, replay.FREEZE_COMMIT)  # fmt: skip
    seen: list[str] = []

    def execute(job_: replay.Job, out_root: Path) -> list:
        seen.append("execute")
        folder = out_root / job_.variant / "run-1"
        folder.mkdir(parents=True)
        (folder / "inc-1.json").write_text(json.dumps(_result(replayed_score)))
        return [replay.Call("run_engine", (), {}, result=_Run("inc-1"))]

    snapshots = iter(["trước", "trước"])
    monkeypatch.setattr(replay, "freeze_root", lambda: tmp_path / "freeze")
    monkeypatch.setattr(replay, "freeze_snapshot", lambda _root: next(snapshots))
    monkeypatch.setattr(
        replay,
        "procedure",
        lambda _f: {"conditions": ["rq4-full"], "e5": [], "engine_flags": []},
    )
    monkeypatch.setattr(replay, "resolve_run", lambda name, _work: (name, None))
    monkeypatch.setattr(replay, "pipeline_jobs", lambda *_: [job])
    monkeypatch.setattr(replay, "execute", execute)
    monkeypatch.setattr(replay, "values_of", lambda method, call: {"method": method})
    return seen


def _main(tmp_path: Path) -> int:
    return replay.main(["--target", "rq4-full", "--run", "run-1", "--out", str(tmp_path / "out")])


def test_main_writes_values_only_after_match(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _stub(monkeypatch, tmp_path, 0.9)
    assert _main(tmp_path) == 0
    doc = json.loads((tmp_path / "out/rq4-full/run-1/rca-engine/inc-1.json").read_text("utf-8"))
    assert doc["values"] == {"method": "rca-engine"}
    assert doc["lineage"]["analysis_code_commit"] == replay.FREEZE_COMMIT
    assert doc["lineage"]["analysis_code_dirty"] is False
    assert doc["lineage"]["prediction"]["path"] == "<predictions>/rca-engine/run-1/inc-1.json"


def test_main_stops_without_writing_on_mismatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    seen = _stub(monkeypatch, tmp_path, 0.9 + 1e-12)
    assert _main(tmp_path) == 1
    assert seen == ["execute"]
    assert "ranking[0].score" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


def test_main_stops_when_freeze_worktree_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _stub(monkeypatch, tmp_path, 0.9)
    snapshots = iter(["trước", "sau"])
    monkeypatch.setattr(replay, "freeze_snapshot", lambda _root: next(snapshots))
    assert _main(tmp_path) == 1
    assert "trạng thái worktree freeze đổi" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()
