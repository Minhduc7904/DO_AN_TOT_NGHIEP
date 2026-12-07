"""Test của `simplerca_noise.py` (task-03, task-04 tuần 21); cần `pyarrow`.

Chạy: xem README.md (mục Test).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

pytest.importorskip("pyarrow")

import simplerca_noise  # noqa: E402

NOISY = [0.00475] * 17 + [0.004749999999999999, 0.004750000000000001]


def test_float_noise_hits_without_tolerance_only() -> None:
    window = [0.00475, 0.004749999999999999]
    assert simplerca_noise.first_hit(NOISY, window, 2.0, 0.0) == 0.004749999999999999
    assert simplerca_noise.first_hit(NOISY, window, 2.0, simplerca_noise.TOLERANCE) is None


def test_real_deviation_still_hits_with_tolerance() -> None:
    window = [0.004749999999999999, 0.7]
    assert simplerca_noise.first_hit(NOISY, window, 2.0, 0.0) == 0.004749999999999999
    assert simplerca_noise.first_hit(NOISY, window, 2.0, simplerca_noise.TOLERANCE) == 0.7


def test_missing_reference_or_window_never_hits() -> None:
    assert simplerca_noise.first_hit([], [1.0], 2.0, 0.0) is None
    assert simplerca_noise.first_hit([1.0], [], 2.0, 0.0) is None


def test_percentile_interpolates_like_code() -> None:
    assert simplerca_noise.percentile([1.0, 2.0, 3.0, 4.0], 0.5) == 2.5


def test_output_covers_every_matched_run_of_e2_and_e3() -> None:
    """`runs` là `rq4-full`, `conditions` đúng 6 điều kiện E3; mỗi điều kiện có đúng các fault run
    có incident matched trong artifact SimpleRCA của nó."""
    committed = json.loads((HERE / "out" / "simplerca-noise.json").read_text("utf-8"))
    assert list(committed["conditions"]) == list(simplerca_noise.E3)
    parts = [(simplerca_noise.FULL, committed["runs"]), *committed["conditions"].items()]
    for condition, runs in parts:
        artifact = json.loads(
            (simplerca_noise.FINAL / "rca" / condition / "simplerca.json").read_text("utf-8")
        )
        expected = [
            row["run_id"]
            for row in artifact["runs"]
            if row["matched_incident_id"] and row["case_id"] in simplerca_noise.CASES
        ]
        assert [run["run_id"] for run in runs] == expected, condition


@pytest.mark.skipif(not simplerca_noise.WORK.is_dir(), reason="thiếu ~/DATN/final-analysis-v1/work")
def test_noise_output_is_reproducible() -> None:
    committed = json.loads((HERE / "out" / "simplerca-noise.json").read_text("utf-8"))
    assert json.loads(json.dumps(simplerca_noise.build(simplerca_noise.WORK))) == committed
