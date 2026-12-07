"""Test phần so sánh của phát lại (`verify.py`) trên kết quả dựng tay.

Chạy: xem README.md (mục Test).
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import verify  # noqa: E402


def result(**changes: Any) -> dict[str, Any]:
    """Một `RcaIncidentResult` rút gọn, đủ các loại trường mà phép so phân biệt."""
    doc = {
        "rca_result_schema_version": "0",
        "incident_id": "inc-1",
        "run_id": "run-1",
        "created_at": "2026-12-02T22:30:00Z",
        "verdict": "ranked",
        "model": {
            "name": "rca-engine",
            "config_ref": "rca-engine-dev.v1#rca-engine:aaaa",
            "inputs": {"anomalies": "anomalies-fused.parquet", "anomalies_sha256": "11"},
        },
        "ranking": [
            {
                "rank": 1,
                "candidate": {"service": "identity", "component": "identity"},
                "score": 0.9,
                "components": {"A": 1.0, "T": 1.0, "P": 1.0, "E": 1.0, "V": 0.5},
                "evidence": [{"summary": "a", "trace_ref": "t-1"}],
                "propagation_path": ["identity", "ai-worker"],
            },
            {
                "rank": 2,
                "candidate": {"service": "ai-worker", "component": "ai-worker"},
                "score": 0.59,
                "components": {"A": 0.99, "T": 1.0, "P": 0.0, "E": 0.5, "V": 0.5},
                "evidence": [],
                "propagation_path": [],
            },
        ],
        "diagnostics": {"verdict_reason": None},
    }
    for path, value in changes.items():
        node = doc
        keys = path.split(".")
        for key in keys[:-1]:
            node = node[int(key)] if isinstance(node, list) else node[key]
        last = keys[-1]
        if isinstance(node, list):
            node[int(last)] = value
        else:
            node[last] = value
    return doc


def test_identical_results_match() -> None:
    assert verify.compare_result(result(), result()) == []


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({"verdict": "insufficient_evidence"}, "verdict"),
        ({"ranking.0.score": 0.9 + 1e-12}, "ranking[0].score"),
        ({"ranking.1.rank": 3}, "ranking[1].rank"),
        ({"ranking.0.candidate": {"service": "ai", "component": "ai"}}, "ranking[0].candidate"),
        ({"ranking.1.components": {"A": 0.99, "T": 1.0, "P": 0.1, "E": 0.5, "V": 0.5}}, None),
    ],
)
def test_ranking_and_verdict_must_be_exact(change: dict[str, Any], expected: str | None) -> None:
    problems = verify.compare_result(result(**change), result())
    want = expected or "ranking[1].components"
    assert any(problem.startswith(want) for problem in problems), problems


def test_ranking_length_and_missing_key_are_mismatches() -> None:
    shorter = result()
    shorter["ranking"] = shorter["ranking"][:1]
    assert "ranking (số phần tử 2 → 1)" in verify.compare_result(shorter, result())
    missing = result()
    del missing["ranking"][0]["components"]
    assert "ranking[0].components" in verify.compare_result(missing, result())


def test_other_fields_inside_ranking_are_compared() -> None:
    changed = result(**{"ranking.0.propagation_path": ["identity", "gateway"]})
    assert verify.compare_result(changed, result()) == ["trường /ranking[]/propagation_path[]"]


def test_volatile_fields_are_ignored_but_inputs_are_not() -> None:
    volatile = result(
        created_at="2027-01-01T00:00:00Z",
        **{"model.config_ref": "khác", "ranking.0.evidence": [{"summary": "a", "trace_ref": "x"}]},
    )
    assert verify.compare_result(volatile, result()) == []
    other_input = result(**{"model.inputs": {"anomalies": "x", "anomalies_sha256": "22"}})
    problems = verify.compare_result(other_input, result())
    assert "model.inputs (đầu vào khác)" in problems


def _write(folder: Path, docs: dict[str, dict[str, Any]]) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    for name, doc in docs.items():
        (folder / f"{name}.json").write_text(json.dumps(doc), encoding="utf-8")
    (folder / "manifest.json").write_text('{"files": []}', encoding="utf-8")
    return folder


def test_folder_match_lists_incidents(tmp_path: Path) -> None:
    target = _write(tmp_path / "target", {"inc-1": result(), "inc-2": result(incident_id="inc-2")})
    replayed = _write(tmp_path / "replayed", copy.deepcopy({"inc-1": result()}))
    _write(replayed, {"inc-2": result(incident_id="inc-2")})
    assert verify.require_match(replayed, target) == ["inc-1", "inc-2"]


def test_folder_mismatch_stops(tmp_path: Path) -> None:
    target = _write(tmp_path / "target", {"inc-1": result(), "inc-2": result(incident_id="inc-2")})
    replayed = _write(tmp_path / "replayed", {"inc-1": result(**{"ranking.0.score": 0.8})})
    _write(replayed, {"inc-3": result(incident_id="inc-3")})
    with pytest.raises(verify.ReplayMismatch) as caught:
        verify.require_match(replayed, target)
    problems = caught.value.problems
    assert problems["inc-1"] == ["ranking[0].score", "trường /ranking[]/score"]
    assert problems["inc-2"] == ["phát lại không có incident này"]
    assert problems["inc-3"] == ["prediction đích không có incident này"]


def test_empty_target_is_a_mismatch(tmp_path: Path) -> None:
    replayed = _write(tmp_path / "replayed", {"inc-1": result()})
    with pytest.raises(verify.ReplayMismatch) as caught:
        verify.require_match(replayed, tmp_path / "không-có")
    assert "<thư mục đích>" in caught.value.problems
