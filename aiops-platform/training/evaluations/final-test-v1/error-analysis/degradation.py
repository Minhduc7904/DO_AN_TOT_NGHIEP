"""Incident và cửa sổ `fused` theo điều kiện E3 của 16 fault run (task-03 tuần 21).

Đọc dữ liệu đã freeze, không gọi code của pipeline:
- incident record `fused` đã commit (`../pipeline/<run>/<điều kiện>/incidents-fused.json`) và nhãn
  của `../rca/<điều kiện>/detection.json`;
- bảng `anomalies-fused.parquet` của từng điều kiện trong thư mục làm việc.

Ghi `out/degradation-detector.json`. Cần `pyarrow` (môi trường training):

    uv run --frozen --project ~/DATN/wt-frozen-final-test-v1/aiops-platform/training \\
        python degradation.py
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
FINAL = HERE.parent
WORK = Path.home() / "DATN/final-analysis-v1/work"
CONDITIONS = (
    "rq4-full",
    "rq4-trace-keep50",
    "rq4-trace-keep10",
    "rq4-log-no-trace-id",
    "rq4-drop-m",
    "rq4-drop-t",
    "rq4-drop-l",
)
CASES = ("C2", "C3", "C4", "C6")
#: Run C4 mất incident ở `keep10`, `drop-t`, `drop-l` (báo cáo robustness mục 3.2).
C4_R2 = "test-c4-normal-mixed-s3001-20261202t205807z"
#: Đoạn trước fault của C4 r2 có đợt `gateway` (giây tính từ `fault_start`).
PREFAULT = (-360.0, -180.0)
#: Cạnh của fault C4 (`media-minio`) trong bảng feature `edge_windows`, cho SimpleRCA (điểm 4).
MINIO_EDGES = (("media", "media-minio"), ("media-worker", "media-minio"))
MINIO_SPAN = (-700.0, 300.0)


def _time(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(UTC)


def _offset(moment: datetime | str | None, start: datetime) -> float | None:
    if moment is None:
        return None
    if isinstance(moment, str):
        moment = _time(moment)
    return round((moment.astimezone(UTC) - start).total_seconds(), 3)


def _round(value: float | None) -> float | None:
    return None if value is None else round(value, 4)


def incidents(run: str, condition: str, start: datetime, labels: dict[str, str]) -> list:
    record = json.loads(
        (FINAL / "pipeline" / run / condition / "incidents-fused.json").read_text("utf-8")
    )
    rows = []
    for item in record["incidents"]:
        if item["incident_id"] not in labels:
            raise SystemExit(f"{run}/{condition}: {item['incident_id']} không có nhãn")
        rows.append(
            {
                "incident_id": item["incident_id"],
                "label": labels[item["incident_id"]],
                "detected_s": _offset(item["detected_at"], start),
                "resolved_s": _offset(item["resolved_at"], start),
                "first_key": item["first_symptom"]["evidence_key"],
                "episodes": [
                    {
                        "service": episode["service"],
                        "opened_s": _offset(episode["opened_at"], start),
                        "resolved_s": _offset(episode.get("resolved_at"), start),
                        "key": episode.get("evidence_key"),
                    }
                    for episode in item["episodes"]
                ],
            }
        )
    return rows


def _anomalies(work: Path, run: str, condition: str) -> list[dict[str, Any]]:
    path = work / "pipeline" / run / condition / "telemetry/features-w30/anomalies"
    return pq.read_table(path / "anomalies-fused.parquet").to_pylist()


def fault_windows(rows: list[dict[str, Any]], start: datetime, end: datetime) -> dict[str, Any]:
    """Cửa sổ trong `[fault_start, fault_end]`: số cửa sổ vượt, im lặng, điểm lớn nhất."""
    inside = [r for r in rows if start <= r["window_start"] <= end and not r["warmup"]]
    flagged = [r for r in inside if r["flagged"]]
    scored = [r for r in inside if r["score"] is not None]
    best = max(scored, key=lambda r: r["score"]) if scored else None
    return {
        "windows": len(inside),
        "flagged": len(flagged),
        "silent": sum(1 for r in inside if r["telemetry_silent"]),
        "max_score": _round(best["score"]) if best else None,
        "max_service": best["service_name"] if best else None,
        "top_keys": Counter(r["top_key"] for r in flagged).most_common(3),
        "threshold": _round(inside[0]["threshold"]) if inside else None,
    }


def gateway_prefault(rows: list[dict[str, Any]], start: datetime) -> list[dict[str, Any]]:
    low, high = (start + timedelta(seconds=s) for s in PREFAULT)
    return [
        {
            "window_s": _offset(r["window_start"], start),
            "score": _round(r["score"]),
            "metrics": _round(r["score_metrics"]),
            "traces": _round(r["score_traces"]),
            "logs": _round(r["score_logs"]),
            "flagged": r["flagged"],
            "top_key": r["top_key"],
            "missing": list(r["missing_modalities"] or []),
        }
        for r in sorted(rows, key=lambda r: r["window_start"])
        if r["service_name"] == "gateway" and low <= r["window_start"] <= high
    ]


def minio_edges(work: Path, run: str, start: datetime) -> list[dict[str, Any]]:
    """Cửa sổ 30 s của cạnh `* → media-minio` (bảng feature, không phải điểm bất thường)."""
    path = work / "pipeline" / run / "rq4-full/telemetry/features-w30/edge_windows.parquet"
    low, high = (start + timedelta(seconds=s) for s in MINIO_SPAN)
    rows = pq.read_table(path).to_pylist()
    return [
        {
            "caller": r["caller_service"],
            "dependency": r["dependency_identity"],
            "window_s": _offset(r["window_start"], start),
            "call_count": r["call_count"],
            "duration_p95": _round(r["duration_p95"]),
        }
        for r in sorted(rows, key=lambda r: (r["caller_service"], r["window_start"]))
        if (r["caller_service"], r["dependency_identity"]) in MINIO_EDGES
        and low <= r["window_start"] <= high
        and not r["warmup"]
    ]


def build(work: Path) -> dict[str, Any]:
    detections = {
        c: json.loads((FINAL / "rca" / c / "detection.json").read_text("utf-8")) for c in CONDITIONS
    }
    runs = []
    for row in detections["rq4-full"]["runs"]:
        if row["case_id"] not in CASES:
            continue
        run = row["run_id"]
        start, end = _time(row["fault_start"]), _time(row["fault_end"])
        conditions = {}
        for condition, detection in detections.items():
            [entry] = [r for r in detection["runs"] if r["run_id"] == run]
            labels = {item["incident_id"]: item["label"] for item in entry["incidents"]}
            anomalies = _anomalies(work, run, condition)
            conditions[condition] = {
                "matched_incident_id": entry["matched_incident_id"],
                "detection_delay_s": entry["detection_delay_seconds"],
                "incidents": incidents(run, condition, start, labels),
                "fault_windows": fault_windows(anomalies, start, end),
            }
            if run == C4_R2:
                conditions[condition]["gateway_prefault"] = gateway_prefault(anomalies, start)
        extra = {"minio_edges": minio_edges(work, run, start)} if row["case_id"] == "C4" else {}
        runs.append(
            {
                **extra,
                "run_id": run,
                "case_id": row["case_id"],
                "repeat_index": row["repeat_index"],
                "fault_start": row["fault_start"],
                "fault_end": row["fault_end"],
                "conditions": conditions,
            }
        )
    return {
        "schema": "degradation-detector.v1",
        "note": "Mốc thời gian tính bằng giây từ fault_start. fault_windows: cửa sổ fused có "
        "window_start trong [fault_start, fault_end], bỏ warmup. gateway_prefault: chỉ C4 r2. "
        "minio_edges: chỉ C4, cửa sổ feature edge_windows của cạnh tới media-minio.",
        "runs": runs,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--work", type=Path, default=WORK)
    parser.add_argument("--out", type=Path, default=HERE / "out" / "degradation-detector.json")
    args = parser.parse_args()
    doc = build(args.work)
    args.out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"written": str(args.out.relative_to(HERE)), "runs": len(doc["runs"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
