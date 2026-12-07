"""Test của `degradation.py` (task-03 tuần 21); cần `pyarrow`.

Chạy: xem README.md (mục Test).
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

pytest.importorskip("pyarrow")

import degradation  # noqa: E402

START = datetime(2026, 12, 2, 21, 16, 56, tzinfo=UTC)


def _row(service: str, seconds: float, **values) -> dict:  # noqa: ANN003
    row = {
        "service_name": service,
        "window_start": START + timedelta(seconds=seconds),
        "warmup": False,
        "flagged": False,
        "telemetry_silent": False,
        "score": 0.5,
        "score_metrics": 1.5,
        "score_traces": 0.0,
        "score_logs": 0.0,
        "threshold": 1.769,
        "top_key": None,
        "missing_modalities": [],
    }
    row.update(values)
    return row


def test_fault_windows_counts_only_the_fault_interval() -> None:
    rows = [
        _row("media", -30, flagged=True, score=9.0, top_key="k"),
        _row("media", 0, flagged=True, score=3.0, top_key="k"),
        _row("media", 15, flagged=True, score=4.0, top_key="k"),
        _row("identity", 30, telemetry_silent=True, flagged=True, score=None, top_key="s"),
        _row("gateway", 45, warmup=True, flagged=True, score=50.0, top_key="w"),
        _row("gateway", 700, flagged=True, score=8.0, top_key="late"),
    ]
    found = degradation.fault_windows(rows, START, START + timedelta(seconds=600))
    assert (found["windows"], found["flagged"], found["silent"]) == (3, 3, 1)
    assert (found["max_score"], found["max_service"]) == (4.0, "media")
    assert found["top_keys"] == [("k", 2), ("s", 1)]


def test_gateway_prefault_keeps_components_and_missing_modalities() -> None:
    rows = [
        _row("gateway", -311, score=2.125, score_metrics=4.25, score_traces=None, flagged=True,
             top_key="edge.duration_p95@gateway|gateway-identity", missing_modalities=["traces"]),
        _row("gateway", -100),
        _row("media", -311),
    ]  # fmt: skip
    [window] = degradation.gateway_prefault(rows, START)
    assert window["window_s"] == -311.0
    assert (window["metrics"], window["traces"], window["logs"]) == (4.25, None, 0.0)
    assert window["missing"] == ["traces"] and window["flagged"] is True


@pytest.mark.skipif(not degradation.WORK.is_dir(), reason="thiếu ~/DATN/final-analysis-v1/work")
def test_degradation_output_is_reproducible() -> None:
    committed = json.loads((HERE / "out" / "degradation-detector.json").read_text("utf-8"))
    assert json.loads(json.dumps(degradation.build(degradation.WORK))) == committed
