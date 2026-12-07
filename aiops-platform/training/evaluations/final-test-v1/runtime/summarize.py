"""Tổng hợp số đo runtime của task-05 tuần 20 từ `raw/` (luật đo: card task-05).

    python3 summarize.py [--raw raw] [--out summary] [--work ~/DATN/final-analysis-v1/work]

Đọc mỗi lần đo `raw/rep<k>/<run>/` (`pipeline-manifest.json`, `timings/*.jsonl`, `time-v.txt`,
`env.txt`, `verify.json`, `sizes.json`). Chỉ lần đo có `verify.json` đạt mới được tính. Ghi:
- `summary/raw-values.csv`: mọi giá trị thô (lần lặp, run, đại lượng, giá trị);
- `summary/summary.json` và `summary/tables.md`: count, mean, median, min, max theo bước, phương
  pháp, tài nguyên; thời gian E4; kích thước artifact; thời gian export; bảng trade-off RQ5.
Không kiểm định, không tỉ số giữa phương pháp (protocol mục 19.4).
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
FINAL = HERE.parent
CONFIGS = FINAL.parents[1] / "configs"
REPS = ("rep1", "rep2", "rep3")
METHODS = (
    "rca-engine",
    "static-threshold",
    "max-anomaly",
    "simplerca",
    "baro",
    "base-manual-auto",
    "earliest-anomaly",
    "graph-aware-simple",
)
#: Bước của protocol mục 19.1 theo `step` trong `pipeline-manifest.json`.
STAGES = {
    "quality": ("quality",),
    "feature_extraction": ("features",),
    "detector_inference": ("apply_baseline", "detect"),
    "incident_correlation": ("incidents",),
}


def describe(values: list[float]) -> dict[str, Any]:
    if not values:
        return {"count": 0, "mean": None, "median": None, "min": None, "max": None}
    return {
        "count": len(values),
        "mean": statistics.fmean(values),
        "median": statistics.median(values),
        "min": min(values),
        "max": max(values),
    }


def method_of(step: dict[str, Any]) -> str | None:
    command = step.get("command")
    if command == "rca-engine":
        return "rca-engine"
    if command == "rca-baselines":
        args = step.get("args") or []
        return args[args.index("--baseline") + 1] if "--baseline" in args else None
    if command in ("base-manual-auto", "simplerca", "baro"):
        return command
    return None


def parse_time(path: Path) -> dict[str, float]:
    text = path.read_text(encoding="utf-8")

    def number(label: str) -> float:
        return float(re.search(rf"{re.escape(label)}: (.+)", text).group(1))

    elapsed = re.search(r"Elapsed \(wall clock\) time \(h:mm:ss or m:ss\): (.+)", text).group(1)
    parts = [float(part) for part in elapsed.split(":")]
    seconds = sum(value * 60**index for index, value in enumerate(reversed(parts)))
    return {
        "wall_seconds": seconds,
        "user_seconds": number("User time (seconds)"),
        "system_seconds": number("System time (seconds)"),
        "max_rss_mb": number("Maximum resident set size (kbytes)") / 1024,
    }


def load1(path: Path) -> float:
    return float(re.search(r"loadavg: (\S+)", path.read_text(encoding="utf-8")).group(1))


def measurements(raw: Path) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Mọi lần đo đạt bước kiểm 2; và danh sách lần thiếu kèm lý do."""
    rows, missing = [], []
    for rep in REPS:
        for folder in sorted((raw / rep).iterdir()) if (raw / rep).is_dir() else []:
            run = folder.name
            for marker in ("skipped.txt", "failed.txt"):
                if (folder / marker).is_file():
                    missing.append({"rep": rep, "run": run, "reason": (folder / marker).read_text().strip()})
                    break
            else:
                verify = json.loads((folder / "verify.json").read_text(encoding="utf-8"))
                if not verify.get("ok"):
                    missing.append({"rep": rep, "run": run, "reason": "bước kiểm 2 không đạt"})
                    continue
                manifest = json.loads((folder / "pipeline-manifest.json").read_text(encoding="utf-8"))
                timings = {
                    path.stem: [
                        json.loads(line)
                        for line in path.read_text(encoding="utf-8").splitlines()
                        if line.strip()
                    ]
                    for path in sorted((folder / "timings").glob("*.jsonl"))
                }
                rows.append(
                    {
                        "rep": rep,
                        "run": run,
                        "steps": manifest["steps"],
                        "timings": timings,
                        "time": parse_time(folder / "time-v.txt"),
                        "load1": load1(folder / "env.txt"),
                        "sizes": json.loads((folder / "sizes.json").read_text(encoding="utf-8")),
                    }
                )
    return rows, missing


def stage_seconds(steps: list[dict[str, Any]]) -> dict[str, float]:
    result = {}
    for stage, names in STAGES.items():
        result[stage] = sum(step["seconds"] for step in steps if step["step"] in names)
    for step in steps:
        method = method_of(step)
        if method:
            result[f"rca_step:{method}"] = result.get(f"rca_step:{method}", 0.0) + step["seconds"]
    return result


def count_leaves(value: Any) -> int:
    if isinstance(value, dict):
        return sum(count_leaves(item) for item in value.values())
    if isinstance(value, list):
        return sum(count_leaves(item) for item in value)
    return 1


def complexity() -> dict[str, dict[str, Any]]:
    """Tiêu chí (a) của card: số giá trị lá trong `overrides` của khối phương pháp ở config đã
    freeze (phần còn lại của khối là định danh: combination_id, tie_rank, config_ref, lineage của
    lựa chọn). Kèm số lá của file config đầy đủ mà engine nạp (bổ sung, ngoài tiêu chí)."""
    engine = json.loads((CONFIGS / "rca-engine-v1.json").read_text(encoding="utf-8"))["engine"]
    baselines = json.loads((CONFIGS / "rca-e2-v1.json").read_text(encoding="utf-8"))["baselines"]
    dev = json.loads((CONFIGS.parent / engine["config"]["path"]).read_text(encoding="utf-8"))
    result = {"rca-engine": {"overrides": count_leaves(engine["overrides"]),
                             "engine_config_leaves": count_leaves(dev)}}
    for method, block in baselines.items():
        result[method] = {"overrides": count_leaves(block.get("overrides", {}))}
    return result


def explainability(work: Path, matched: dict[str, str]) -> dict[str, dict[str, int]]:
    """Tiêu chí khả năng giải thích: đếm trường có mặt trong `RcaIncidentResult` của incident
    matched ở `rq4-full` (bản tham chiếu `work/predictions/rq4-full`)."""
    result = {}
    for method in METHODS:
        counts = defaultdict(int)
        for run_id, incident in matched.items():
            path = work / "predictions" / "rq4-full" / method / run_id / f"{incident}.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            top = (data.get("ranking") or [{}])[0]
            counts["results"] += 1
            counts["evidence"] += bool(top.get("evidence"))
            counts["propagation_path"] += bool(top.get("propagation_path"))
            counts["mechanism"] += top.get("mechanism") is not None
            counts["components"] += bool(top.get("components"))
            counts["operation_log"] += bool(data.get("operation_log"))
        result[method] = dict(counts)
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, default=HERE / "raw")
    parser.add_argument("--out", type=Path, default=HERE / "summary")
    parser.add_argument("--work", type=Path, default=Path.home() / "DATN/final-analysis-v1/work")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    rows, missing = measurements(args.raw)
    engine_artifact = json.loads((FINAL / "rca/rq4-full/rca-engine.json").read_text(encoding="utf-8"))
    manual_artifact = json.loads(
        (FINAL / "rca/rq4-full/base-manual-auto.json").read_text(encoding="utf-8")
    )
    matched = {
        run["run_id"]: run["matched_incident_id"]
        for run in engine_artifact["runs"]
        if run.get("case_id") and run.get("matched_incident_id")
    }
    engine_hit = {run["run_id"]: run["end_to_end_top1_hit"] for run in engine_artifact["runs"]}
    manual_hit = {
        run["run_id"]: (run.get("diagnosis_cost") or {}).get("conclusion_correct")
        for run in manual_artifact["runs"]
    }

    raw_values: list[tuple[str, str, str, float]] = []
    by_metric: dict[str, list[float]] = defaultdict(list)
    per_incident: dict[str, list[float]] = defaultdict(list)
    e4: dict[str, dict[str, list[float]]] = {"rca-engine": defaultdict(list),
                                            "base-manual-auto": defaultdict(list)}
    for row in rows:
        values = {**stage_seconds(row["steps"]), **row["time"], "load1_before": row["load1"]}
        for metric, value in values.items():
            raw_values.append((row["rep"], row["run"], metric, value))
            by_metric[metric].append(value)
        for method, entries in row["timings"].items():
            for entry in entries:
                raw_values.append((row["rep"], row["run"], f"T_base:{method}", entry["T_base_seconds"]))
                per_incident[method].append(entry["T_base_seconds"])
                if "matrix_seconds" in entry:
                    raw_values.append((row["rep"], row["run"], f"matrix:{method}", entry["matrix_seconds"]))
                    per_incident[f"{method}:matrix"].append(entry["matrix_seconds"])
                if method in e4 and matched.get(row["run"]) == entry["incident_id"]:
                    e4[method][f"{row['run']}|{entry['incident_id']}"].append(entry["T_base_seconds"])

    with (args.out / "raw-values.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["rep", "run", "metric", "value"])
        writer.writerows(sorted(raw_values))

    def e4_summary(method: str, hits: dict[str, Any]) -> dict[str, Any]:
        medians = {key: statistics.median(values) for key, values in e4[method].items()}
        groups = {"all": list(medians.values())}
        groups["correct"] = [v for k, v in medians.items() if hits.get(k.split("|")[0]) is True]
        groups["incorrect"] = [v for k, v in medians.items() if hits.get(k.split("|")[0]) is False]
        return {
            "incidents": len(medians),
            "repeats_per_incident": sorted({len(v) for v in e4[method].values()}),
            "median_of_repeats": {name: describe(vals) for name, vals in groups.items()},
            "per_incident": {k: e4[method][k] for k in sorted(e4[method])},
        }

    first = {row["run"]: row for row in rows if row["rep"] == "rep1"}
    sizes = {run: row["sizes"] for run, row in sorted(first.items())}
    export = {}
    for run in sorted({row["run"] for row in rows}):
        manifest = json.loads((args.work / "runs" / run / "run-manifest.json").read_text())
        step = manifest["steps"]["export"]
        from datetime import datetime

        start = datetime.fromisoformat(step["started_at"].replace("Z", "+00:00"))
        end = datetime.fromisoformat(step["finished_at"].replace("Z", "+00:00"))
        export[run] = (end - start).total_seconds()

    quality = {}
    for method in METHODS:
        artifact = json.loads((FINAL / f"rca/rq4-full/{method}.json").read_text(encoding="utf-8"))
        e2e = artifact["summary"]["end_to_end"]
        quality[method] = {"top1": e2e["top1"], "mrr": e2e["mrr"], "top1_hits": e2e["top1_hits"],
                           "n": e2e["n"]}

    summary = {
        "schema": "final-test-runtime-summary.v1",
        "measurements": len(rows),
        "missing": missing,
        "metrics": {metric: describe(values) for metric, values in sorted(by_metric.items())},
        "rca_runtime_per_incident": {m: describe(v) for m, v in sorted(per_incident.items())},
        "e4": {
            "rca-engine": e4_summary("rca-engine", engine_hit),
            "base-manual-auto": e4_summary("base-manual-auto", manual_hit),
        },
        "sizes_rep1": sizes,
        "telemetry_query_export_seconds": {"per_run": export, **describe(list(export.values()))},
        "complexity": complexity(),
        "explainability": explainability(args.work, matched),
        "quality_rq4_full": quality,
    }
    (args.out / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps({"measurements": len(rows), "missing": len(missing)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
