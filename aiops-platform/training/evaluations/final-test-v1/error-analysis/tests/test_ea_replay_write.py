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
