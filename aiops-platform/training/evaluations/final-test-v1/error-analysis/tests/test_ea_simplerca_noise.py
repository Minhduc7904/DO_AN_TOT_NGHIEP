"""Test của `simplerca_noise.py` (task-03 tuần 21); cần `pyarrow`.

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


@pytest.mark.skipif(not simplerca_noise.WORK.is_dir(), reason="thiếu ~/DATN/final-analysis-v1/work")
def test_noise_output_is_reproducible() -> None:
    committed = json.loads((HERE / "out" / "simplerca-noise.json").read_text("utf-8"))
    assert json.loads(json.dumps(simplerca_noise.build(simplerca_noise.WORK))) == committed
