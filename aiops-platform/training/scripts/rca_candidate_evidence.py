"""Căn cứ pilot cho rca-candidates.v1 (evaluation-protocol-v1 mục 6.1.4): thời lượng span theo loại
và service sau warmup, số span vượt 500 ms / 1000 ms; số lời gọi của cạnh sync thưa trong 600 s.

Chỉ đọc run pilot (split pilot của tuần 15), không chạm validation:
  uv run python scripts/rca_candidate_evidence.py <runs_dir> pilot-healthy-normal-mixed-s21-... \
    pilot-c2-normal-mixed-s31-... pilot-c4-normal-mixed-s33-...
In JSON ra stdout.
"""

import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

WARMUP_S = 360
SPARSE_SYNC = ("ai-worker-course", "ai-worker-media", "scheduler-worker-media")


def _summary(run_dir: Path) -> dict:
    telemetry = run_dir / "telemetry"
    manifest = json.loads((telemetry / "manifest.json").read_text(encoding="utf-8"))
    start = datetime.fromisoformat(manifest["time_start"].replace("Z", "+00:00")).timestamp()
    table = pq.read_table(
        telemetry / "spans.parquet",
        columns=["span_kind", "service_name", "duration_ms", "start_time", "dependency_identity"],
    )
    begin = np.array([t.timestamp() for t in table.column("start_time").to_pylist()])
    keep = begin >= start + WARMUP_S
    kinds = np.array(table.column("span_kind").to_pylist())[keep]
    services = np.array(table.column("service_name").to_pylist())[keep]
    duration = np.array(table.column("duration_ms").to_pylist(), dtype=float)[keep]
    identities = np.array(table.column("dependency_identity").to_pylist(), dtype=object)[keep]
    by_kind = {}
    for kind in sorted(set(kinds)):
        values = duration[kinds == kind]
        by_kind[kind] = {
            "spans": int(len(values)),
            "p99_ms": round(float(np.percentile(values, 99)), 1),
            "p99_9_ms": round(float(np.percentile(values, 99.9)), 1),
            "max_ms": round(float(values.max()), 1),
        }
    slow = {}
    for threshold in (500, 1000):
        counts = Counter(
            f"{kind}:{service}"
            for kind, service, value in zip(kinds, services, duration, strict=True)
            if value >= threshold
        )
        slow[str(threshold)] = dict(sorted(counts.items()))
    minutes = (manifest_end(manifest) - start - WARMUP_S) / 60
    sparse = {
        identity: round(
            float(np.sum((identities == identity) & (kinds == "client"))) / minutes * 10, 1
        )
        for identity in SPARSE_SYNC
    }
    return {"by_kind": by_kind, "spans_at_or_over_ms": slow, "sparse_sync_calls_per_600s": sparse}


def manifest_end(manifest: dict) -> float:
    return datetime.fromisoformat(manifest["time_end"].replace("Z", "+00:00")).timestamp()


def main() -> None:
    runs_dir = Path(sys.argv[1])
    report = {}
    for run_id in sys.argv[2:]:
        if not run_id.startswith("pilot-"):
            raise SystemExit(f"Chỉ đọc run pilot: {run_id}")
        report[run_id] = _summary(runs_dir / run_id)
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
