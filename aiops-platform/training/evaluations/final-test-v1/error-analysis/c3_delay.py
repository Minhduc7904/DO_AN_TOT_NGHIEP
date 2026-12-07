"""Dòng thời gian phát hiện của C3: job AI, lời gọi LLM, cửa sổ `fused`, incident (task-02 tuần 21).

Đọc dữ liệu đã freeze, không gọi code của pipeline:
- ground truth và log tải của run (`experiments/runs/<run>/` của worktree freeze; validation: của
  `wt-w15-t04`);
- span `ai-worker → ai-llm-provider` và bảng `anomalies-fused.parquet` của artifact đầy đủ;
- incident record `fused` đã commit (`../pipeline/<run>/rq4-full/`; validation:
  `evaluations/validation-v1/e1/incidents/fused/`).

Ghi `out/c3-detection-delay.json`. Cần `pyarrow` (môi trường training):

    uv run --frozen --project ~/DATN/wt-frozen-final-test-v1/aiops-platform/training \\
        python c3_delay.py
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
FINAL = HERE.parent
TRAINING = FINAL.parents[1]
HOME = Path.home()
WORK = HOME / "DATN/final-analysis-v1/work"
TEST_RUNS = HOME / "DATN/wt-frozen-final-test-v1/aiops-platform/experiments/runs"
VALIDATION_RUNS = HOME / "DATN/wt-w15-t04/aiops-platform/experiments/runs"
VALIDATION_ANOMALIES = (
    HOME / "DATN/wt-w18-t05/aiops-platform/training/artifacts/rca-engine-validation-v1/anomalies"
)
DEPENDENCY = "ai-llm-provider"
#: Khóa tín hiệu mở incident C3 ở mọi run (`first_symptom.evidence_key`).
KEY = "edge.duration_p95@ai-worker|ai-llm-provider"
JOB_POST = "POST /api/v1/courses/:course_id/lessons/:lesson_id/ai-jobs"
#: Slot test C3 (lần lặp 2–5) và run validation C3; incident matched đọc từ artifact.
TEST_SLOTS = {
    "test-c3-normal-mixed-r2": "test-c3-normal-mixed-s3001-20261202t195552z",
    "test-c3-normal-mixed-r3": "test-c3-normal-mixed-s3002-20261203t000856z",
    "test-c3-normal-mixed-r4": "test-c3-normal-mixed-s3003-20261203t044250z",
    "test-c3-healthy-spike-r5": "test-c3-healthy-spike-s3004-20261202t133659z",
}
VALIDATION_RUN = "validation-c3-normal-mixed-s2001-20261123t193231z"
VALIDATION_PREDICTION = (
    TRAINING / "evaluations/rca-engine-validation-v1/predictions/rca-engine-r1" / VALIDATION_RUN
)


def _time(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(UTC)


def _iso(moment: datetime) -> str:
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _offset(moment: datetime, start: datetime) -> float:
    return round((moment - start).total_seconds(), 3)


def timeline(
    label: str,
    run: str,
    *,
    runs_dir: Path,
    telemetry: Path,
    anomalies: Path,
    incidents: Path,
    incident_id: str,
    expected_delay: float | None,
) -> dict[str, Any]:
    truth = json.loads((runs_dir / run / "ground-truth.json").read_text("utf-8"))
    start, end = _time(truth["fault_start"]), _time(truth["fault_end"])
    record = json.loads(incidents.read_text("utf-8"))
    incident = next(item for item in record["incidents"] if item["incident_id"] == incident_id)
    detected = _time(incident["detected_at"])
    delay = _offset(detected, start)
    if expected_delay is not None and abs(delay - expected_delay) > 1e-6:
        raise SystemExit(f"{run}: độ trễ {delay} khác artifact {expected_delay}")
    workload_start = _time(truth["workload_start"])
    posts, first_job = [], None
    with (runs_dir / run / "workload" / "actions.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            if JOB_POST not in line:
                continue
            action = json.loads(line)
            if action["endpoint"] != JOB_POST:
                continue
            moment = _time(action["ts"])
            if first_job is None or moment < first_job[0]:
                first_job = (moment, action["session_key"])
            if start <= moment <= detected:
                posts.append({"at_s": _offset(moment, start), "status": action["status"]})
    spans = pq.read_table(
        telemetry / "spans.parquet",
        columns=["trace_id", "dependency_identity", "start_time", "end_time", "duration_ms"],
    ).to_pylist()
    calls = sorted(
        (
            {
                "start_s": _offset(span["start_time"], start),
                "end_s": _offset(span["end_time"], start),
                "duration_s": round(span["duration_ms"] / 1000, 1),
                "trace": span["trace_id"][:8],
            }
            for span in spans
            if span["dependency_identity"] == DEPENDENCY
            and start <= span["start_time"].astimezone(UTC) <= detected
        ),
        key=lambda call: call["start_s"],
    )
    rows = pq.read_table(
        anomalies,
        columns=["service_name", "window_start", "window_end", "flagged", "evidence_keys"],
    ).to_pylist()
    windows = sorted(
        _offset(row["window_start"], start)
        for row in rows
        if row["service_name"] == "ai-worker"
        and row["flagged"]
        and KEY in (row["evidence_keys"] or [])
        and start - timedelta(seconds=30) <= row["window_start"].astimezone(UTC) <= detected
    )
    first = incident["first_symptom"]
    if first["evidence_key"] != KEY:
        raise SystemExit(f"{run}: incident mở bởi {first['evidence_key']}, không phải {KEY}")
    # Kiểm nhất quán (không mô phỏng đủ luật persistence, gap 120 s hay việc cắt chuỗi): 4 cửa sổ
    # vượt đầu tiên kể từ cửa sổ đầu của incident cho đúng detected_at (cuối cửa sổ thứ 4 + 10 s).
    chain = [w for w in windows if w >= _offset(_time(first["window_start"]), start)][:4]
    if len(chain) != 4 or abs(chain[-1] + 30 + 10 - delay) > 1e-6:
        raise SystemExit(f"{run}: chuỗi {chain} không cho detected_at {delay}")
    return {
        "label": label,
        "run_id": run,
        "incident_id": incident_id,
        "fault_start": _iso(start),
        "fault_end": _iso(end),
        "detected_at": _iso(detected),
        "detection_delay_s": delay,
        "workload_profile": truth["workload_profile"],
        "workload_seed": truth["workload_seed"],
        "fault_after_workload_start_s": _offset(start, workload_start),
        "first_job_after_workload_start_s": _offset(first_job[0], workload_start)
        if first_job
        else None,
        "first_job_session": first_job[1] if first_job else None,
        "first_symptom_window_s": _offset(_time(first["window_start"]), start),
        "trigger_reason": incident["trigger_reason"],
        "ai_job_posts": posts,
        "llm_calls": calls,
        "flagged_windows_s": windows,
    }


def build(work: Path) -> dict[str, Any]:
    detection = json.loads((FINAL / "rca/rq4-full/detection.json").read_text("utf-8"))
    matched = {row["run_id"]: row for row in detection["runs"]}
    rows = []
    for slot, run in TEST_SLOTS.items():
        row = matched[run]
        telemetry = work / "pipeline" / run / "rq4-full" / "telemetry"
        rows.append(
            timeline(
                slot,
                run,
                runs_dir=TEST_RUNS,
                telemetry=telemetry,
                anomalies=telemetry / "features-w30/anomalies/anomalies-fused.parquet",
                incidents=FINAL / "pipeline" / run / "rq4-full" / "incidents-fused.json",
                incident_id=row["matched_incident_id"],
                expected_delay=row["detection_delay_seconds"],
            )
        )
    [prediction] = [p for p in VALIDATION_PREDICTION.glob("inc-*.json")]
    rows.append(
        timeline(
            "validation-c3",
            VALIDATION_RUN,
            runs_dir=VALIDATION_RUNS,
            telemetry=VALIDATION_RUNS / VALIDATION_RUN / "telemetry",
            anomalies=VALIDATION_ANOMALIES / "fused" / VALIDATION_RUN / "anomalies-fused.parquet",
            incidents=TRAINING
            / "evaluations/validation-v1/e1/incidents/fused"
            / f"{VALIDATION_RUN}.json",
            incident_id=prediction.stem,
            expected_delay=None,
        )
    )
    return {
        "schema": "c3-detection-delay.v1",
        "key": KEY,
        "note": "Mốc thời gian tính bằng giây từ fault_start. Lời gọi LLM và job AI chỉ lấy tới "
        "detected_at; cửa sổ là cửa sổ ai-worker vượt ngưỡng có KEY trong evidence_keys.",
        "runs": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--work", type=Path, default=WORK)
    parser.add_argument("--out", type=Path, default=HERE / "out" / "c3-detection-delay.json")
    args = parser.parse_args()
    doc = build(args.work)
    args.out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"written": str(args.out.relative_to(HERE)), "runs": len(doc["runs"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
