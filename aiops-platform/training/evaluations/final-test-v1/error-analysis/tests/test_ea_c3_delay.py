"""Test của `c3_delay.py` (error analysis C3, task-02 tuần 21); cần `pyarrow`.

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

pa = pytest.importorskip("pyarrow")
pq = pytest.importorskip("pyarrow.parquet")

import c3_delay  # noqa: E402

START = datetime(2026, 12, 2, 20, 14, 40, tzinfo=UTC)


def _at(seconds: float) -> datetime:
    return START + timedelta(seconds=seconds)


def _iso(seconds: float) -> str:
    return _at(seconds).isoformat().replace("+00:00", "Z")


def _write_run(root: Path, windows: list[float], detected: float) -> dict[str, Path]:
    """Một run giả: job AI ở giây 40, hai lời gọi LLM, cửa sổ vượt ở `windows`."""
    run = root / "runs" / "run-1"
    (run / "workload").mkdir(parents=True)
    (run / "ground-truth.json").write_text(
        json.dumps(
            {
                "fault_start": _iso(0),
                "fault_end": _iso(900),
                "workload_start": _iso(-1080),
                "workload_profile": "p",
                "workload_seed": 1,
            }
        ),
        "utf-8",
    )
    actions = [
        {"ts": _iso(-500), "endpoint": "GET /x", "status": 200, "session_key": "s0"},
        {"ts": _iso(40), "endpoint": c3_delay.JOB_POST, "status": 202, "session_key": "i-2"},
        {"ts": _iso(999), "endpoint": c3_delay.JOB_POST, "status": 202, "session_key": "i-3"},
    ]
    (run / "workload" / "actions.jsonl").write_text(
        "".join(json.dumps(a) + "\n" for a in actions), "utf-8"
    )
    telemetry = root / "telemetry"
    telemetry.mkdir()
    spans = [
        {
            "trace_id": "abcdef0123",
            "dependency_identity": "ai-llm-provider",
            "start_time": _at(start),
            "end_time": _at(start + 33),
            "duration_ms": 33000.0,
        }
        for start in (41, 74)
    ]
    spans.append({**spans[0], "dependency_identity": "ai-postgres"})
    pq.write_table(pa.Table.from_pylist(spans), telemetry / "spans.parquet")
    rows = [
        {
            "service_name": "ai-worker",
            "window_start": _at(start),
            "window_end": _at(start + 30),
            "flagged": True,
            "evidence_keys": [c3_delay.KEY],
        }
        for start in windows
    ]
    rows.append({**rows[0], "service_name": "gateway"})
    pq.write_table(pa.Table.from_pylist(rows), telemetry / "anomalies.parquet")
    record = {
        "incidents": [
            {
                "incident_id": "inc-1",
                "detected_at": _iso(detected),
                "first_symptom": {"evidence_key": c3_delay.KEY, "window_start": _iso(windows[0])},
                "trigger_reason": "4 cửa sổ vượt liên tiếp ở ai-worker",
            }
        ]
    }
    (root / "incidents.json").write_text(json.dumps(record), "utf-8")
    return {
        "runs_dir": root / "runs",
        "telemetry": telemetry,
        "anomalies": telemetry / "anomalies.parquet",
        "incidents": root / "incidents.json",
    }


def test_timeline_reads_jobs_calls_and_windows(tmp_path: Path) -> None:
    paths = _write_run(tmp_path, [64, 79, 94, 109], 149)
    row = c3_delay.timeline("slot", "run-1", incident_id="inc-1", expected_delay=149.0, **paths)
    assert row["detection_delay_s"] == 149.0
    assert row["ai_job_posts"] == [{"at_s": 40.0, "status": 202}]
    assert [c["start_s"] for c in row["llm_calls"]] == [41.0, 74.0]
    assert row["flagged_windows_s"] == [64.0, 79.0, 94.0, 109.0]
    assert row["fault_after_workload_start_s"] == 1080.0
    assert (row["first_job_after_workload_start_s"], row["first_job_session"]) == (1120.0, "i-2")


def test_timeline_stops_when_chain_does_not_give_detected_at(tmp_path: Path) -> None:
    paths = _write_run(tmp_path, [64, 79, 94, 109], 164)
    with pytest.raises(SystemExit, match="không cho detected_at"):
        c3_delay.timeline("slot", "run-1", incident_id="inc-1", expected_delay=None, **paths)


def test_timeline_stops_when_delay_differs_from_artifact(tmp_path: Path) -> None:
    paths = _write_run(tmp_path, [64, 79, 94, 109], 149)
    with pytest.raises(SystemExit, match="khác artifact"):
        c3_delay.timeline("slot", "run-1", incident_id="inc-1", expected_delay=150.0, **paths)


@pytest.mark.skipif(not c3_delay.WORK.is_dir(), reason="thiếu ~/DATN/final-analysis-v1/work")
def test_delay_output_is_reproducible() -> None:
    committed = json.loads((HERE / "out" / "c3-detection-delay.json").read_text("utf-8"))
    assert c3_delay.build(c3_delay.WORK) == committed
