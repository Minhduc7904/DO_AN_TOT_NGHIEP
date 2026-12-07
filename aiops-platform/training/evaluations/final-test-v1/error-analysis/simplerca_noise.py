"""Kiểm xấp xỉ: cảnh báo metric của SimpleRCA chỉ có do nhiễu dấu phẩy động (task-03, task-04
tuần 21).

Luật metric `either` của SimpleRCA (`metric_alert` của `rca/simplerca.py`): một chuỗi cảnh báo khi
một cửa sổ phân tích có `|x − mean| > k_sigma × std` hoặc `x > P95` của đoạn tham chiếu. Chuỗi hằng
ở đoạn tham chiếu nhưng giá trị khác nhau ở chữ số cuối (ví dụ 0,00475 và 0,004749999999999999) có
std cỡ 1e-19, nên một cửa sổ bình thường cũng vượt.

Script này **tính lại** luật (không phải phát lại) từ bảng feature 30 s:
1. Dựng chuỗi theo đúng thứ tự `(owner, bảng, cột, thực thể)` của `_metric_series`. Kiểm mỗi cảnh
   báo đã ghi trong `out/<điều kiện>/<run>/simplerca/<incident>.json` có cùng thực thể và giá trị
   kích hoạt với phép tính lại; lệch thì dừng.
2. Tính lại với dung sai tương đối 1e-9 trên cả hai vế. Cảnh báo "chỉ do nhiễu" là cảnh báo không
   còn thực thể nào của (owner, bảng, cột) vượt khi có dung sai.
3. Ghi số cảnh báo theo service trước và sau, hạng của root cause, vào `out/simplerca-noise.json`:
   `runs` cho `rq4-full` (task-03), `conditions` cho 6 điều kiện E3 (task-04, sau khi Bách chọn ghi
   nhiễu này thành sai lệch đã đo thay vì chạy lại).

Không đổi code hay kết quả nào; chỉ để báo mức ảnh hưởng. Cần `pyarrow`:

    uv run --frozen --project ~/DATN/wt-frozen-final-test-v1/aiops-platform/training \\
        python simplerca_noise.py
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
FULL = "rq4-full"
#: Điều kiện E3 của bản đăng ký mục 2.3 (cùng tập run RCA với `rq4-full`).
E3 = (
    "rq4-trace-keep50",
    "rq4-trace-keep10",
    "rq4-log-no-trace-id",
    "rq4-drop-m",
    "rq4-drop-t",
    "rq4-drop-l",
)
CASES = ("C2", "C3", "C4", "C6")
FINAL = HERE.parent
TRAINING = FINAL.parents[1]
WORK = Path.home() / "DATN/final-analysis-v1/work"
TOLERANCE = 1e-9
#: Khóa thực thể và owner theo bảng, như `_ENTITY`, `_OWNER` của `rca/simplerca.py`.
ENTITY = {
    "service_windows": ("service_name",),
    "edge_windows": ("caller_service", "dependency_identity"),
    "queue_windows": ("consumer_service", "queue"),
}
OWNER = {
    "service_windows": "service_name",
    "edge_windows": "caller_service",
    "queue_windows": "consumer_service",
}


def _time(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(UTC)


def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    position = q * (len(ordered) - 1)
    low = math.floor(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def first_hit(
    reference: list[float], window: list[float], k_sigma: float, tolerance: float
) -> float | None:
    """Giá trị đầu tiên của cửa sổ vượt luật `either`; `tolerance` tương đối (0 = đúng như code)."""
    if not reference or not window:
        return None
    mean = sum(reference) / len(reference)
    std = math.sqrt(sum((value - mean) ** 2 for value in reference) / len(reference))
    p95 = percentile(reference, 0.95)
    slack = tolerance * max(1.0, abs(mean))
    for value in window:
        if abs(value - mean) > k_sigma * std + slack or value > p95 + slack:
            return value
    return None


def _series(
    features: Path,
    columns: dict[str, list[str]],
    spans: dict[str, Any],
    manifest_files: dict[str, str],
) -> dict[tuple[str, str, str, str], dict[str, list[tuple[datetime, float]]]]:
    ref_start, ref_end = _time(spans["reference_start"]), _time(spans["reference_end"])
    ana_start, ana_end = _time(spans["analysis_start"]), _time(spans["end"])
    excluded = [(_time(low), _time(high)) for low, high in spans["excluded"]]
    series: dict = defaultdict(lambda: {"reference": [], "window": []})
    for table, names in columns.items():
        path = features / f"{table}.parquet"
        if not path.is_file():
            continue
        relative = f"telemetry/features-w30/{table}.parquet"
        if hashlib.sha256(path.read_bytes()).hexdigest() != manifest_files.get(relative):
            raise SystemExit(f"{path}: sha256 khác pipeline-manifest đã commit")
        for row in pq.read_table(path).to_pylist():
            if row["warmup"]:
                continue
            start, end = row["window_start"], row["window_end"]
            if (
                ref_start <= start
                and end <= ref_end
                and not any(start < high and low < end for low, high in excluded)
            ):
                part = "reference"
            elif ana_start <= start and end <= ana_end:
                part = "window"
            else:
                continue
            entity = "|".join(str(row[key]) for key in ENTITY[table])
            for column in names:
                value = row.get(column)
                if value is not None and math.isfinite(value):
                    series[(row[OWNER[table]], table, column, entity)][part].append(
                        (start, float(value))
                    )
    return series


def check_run(
    work: Path, row: dict[str, Any], config: dict[str, Any], condition: str = FULL
) -> dict[str, Any]:
    run, incident = row["run_id"], row["matched_incident_id"]
    doc = json.loads(
        (HERE / "out" / condition / run / "simplerca" / f"{incident}.json").read_text("utf-8")
    )
    values = doc["values"]
    k_sigma = float(row["model"]["parameters"]["k_sigma"])
    if row["model"]["parameters"]["metric_rule"] != "either":
        raise SystemExit(f"{condition}/{run}: luật metric khác either")
    features = work / "pipeline" / run / condition / "telemetry/features-w30"
    manifest = json.loads(
        (FINAL / "pipeline" / run / condition / "pipeline-manifest.json").read_text("utf-8")
    )
    series = _series(
        features, config["metric_columns"], values["windows"], manifest["files_sha256"]
    )
    recomputed: dict[tuple[str, str, str], tuple[str, float]] = {}
    tolerant: set[tuple[str, str, str]] = set()
    for (owner, table, column, entity), parts in sorted(series.items()):
        reference = [value for _, value in parts["reference"]]
        window = [value for _, value in sorted(parts["window"])]
        hit = first_hit(reference, window, k_sigma, 0.0)
        if hit is not None and (owner, table, column) not in recomputed:
            recomputed[(owner, table, column)] = (entity, hit)
        if first_hit(reference, window, k_sigma, TOLERANCE) is not None:
            tolerant.add((owner, table, column))
    recorded = {
        (owner, alert["table"], alert["signal"]): (alert["entity"], alert["value"])
        for owner, alerts in values["alerts"].items()
        for alert in alerts
        if alert["modality"] == "metrics" and "table" in alert
    }
    candidates = config["candidates"]
    recorded_for_candidates = {k: v for k, v in recomputed.items() if k[0] in candidates}
    if recorded_for_candidates != recorded:
        raise SystemExit(f"{condition}/{run}: tính lại không khớp cảnh báo đã ghi")
    noise = sorted(key for key in recorded if key not in tolerant)
    counts = {s: len(a) for s, a in values["alerts"].items()}
    after = dict(counts)
    for owner, _, _ in noise:
        after[owner] -= 1
    order = config["order"]

    def ranking(score: dict[str, int]) -> list[str]:
        return sorted(order, key=lambda s: (-score.get(s, 0), order.index(s)))

    root = row["ground_truth_service"]
    before_rank, after_rank = ranking(counts), ranking(after)
    if before_rank != row["candidate_ranking"]:
        raise SystemExit(f"{condition}/{run}: thứ hạng tính lại khác artifact")
    return {
        "run_id": run,
        "case_id": row["case_id"],
        "repeat_index": row["repeat_index"],
        "root": root,
        "metric_alerts": len(recorded),
        "noise_only": [
            {
                "owner": owner,
                "table": table,
                "signal": signal,
                "entity": recorded[(owner, table, signal)][0],
                "trigger": recorded[(owner, table, signal)][1],
            }
            for owner, table, signal in noise
        ],
        "top3_before": before_rank[:3],
        "top3_after": after_rank[:3],
        "root_rank_before": before_rank.index(root) + 1,
        "root_rank_after": after_rank.index(root) + 1,
    }


def _runs(work: Path, condition: str, config: dict[str, Any]) -> list[dict[str, Any]]:
    """Mọi fault run có incident matched của điều kiện (run không matched là miss ở mọi phương
    pháp, không có cảnh báo để xét)."""
    artifact = json.loads((FINAL / "rca" / condition / "simplerca.json").read_text("utf-8"))
    return [
        check_run(work, row, config, condition)
        for row in artifact["runs"]
        if row["matched_incident_id"] and row["case_id"] in CASES
    ]


def build(work: Path) -> dict[str, Any]:
    simplerca = json.loads((TRAINING / "configs/simplerca-v1.json").read_text("utf-8"))
    candidates = json.loads((TRAINING / "configs/service-candidates-v1.json").read_text("utf-8"))
    config = {
        "metric_columns": simplerca["rules"]["metric_columns"],
        "candidates": set(candidates["candidates"]),
        "order": list(candidates["candidates"]),
    }
    return {
        "schema": "simplerca-noise.v2",
        "tolerance": TOLERANCE,
        "note": "Tính lại luật metric của SimpleRCA từ feature 30 s (không phải phát lại); mỗi "
        "cảnh báo đã ghi được kiểm khớp phép tính lại trước khi so với dung sai. runs: rq4-full; "
        "conditions: 6 điều kiện E3, chỉ fault run có incident matched.",
        "runs": _runs(work, FULL, config),
        "conditions": {condition: _runs(work, condition, config) for condition in E3},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--work", type=Path, default=WORK)
    parser.add_argument("--out", type=Path, default=HERE / "out" / "simplerca-noise.json")
    args = parser.parse_args()
    doc = build(args.work)
    args.out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    counts = {FULL: len(doc["runs"])} | {c: len(r) for c, r in doc["conditions"].items()}
    print(json.dumps({"written": str(args.out.relative_to(HERE)), "runs": counts}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
