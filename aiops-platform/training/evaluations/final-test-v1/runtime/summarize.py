"""Tổng hợp số đo runtime của task-05 tuần 20 từ `raw/` (luật đo: card task-05).

    python3 summarize.py [--raw raw] [--out summary] [--work ~/DATN/final-analysis-v1/work]
    python3 summarize.py --check <tài liệu.md>...

Đọc mỗi lần đo `raw/rep<k>/<run>/` (`pipeline-manifest.json`, `timings/*.jsonl`, `time-v.txt`,
`env.txt`, `verify.json`, `sizes.json`). Chỉ lần đo có `verify.json` đạt mới được tính. Ghi:
- `summary/raw-values.csv`: mọi giá trị thô (lần lặp, run, đại lượng, giá trị);
- `summary/summary.json`: count, mean, median, min, max theo bước, phương pháp, tài nguyên; thời
  gian E4; kích thước artifact; thời gian export; số liệu của bảng trade-off RQ5;
- `summary/tables/<id>.md`: bảng Markdown dựng từ `summary.json`.

`--check` dựng lại bảng (không đọc `summary/`) và so với khối giữa `<!-- runtime-table:<id> -->`
và `<!-- /runtime-table:<id> -->` trong tài liệu; mã thoát 0 là khớp.
Không kiểm định, không tỉ số giữa phương pháp (protocol mục 19.4).
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
import sys
from collections import defaultdict
from datetime import datetime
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
LABELS = {
    "rca-engine": "RCA engine",
    "static-threshold": "Ngưỡng tĩnh",
    "max-anomaly": "Max anomaly",
    "simplerca": "SimpleRCA",
    "baro": "BARO",
    "base-manual-auto": "base-manual-auto",
    "earliest-anomaly": "Earliest anomaly",
    "graph-aware-simple": "Graph-aware simple",
}
#: Phương pháp ghi `timings.jsonl` tại `599f9a0`.
TIMED_METHODS = ("rca-engine", "base-manual-auto", "baro")
#: Bước của protocol mục 19.1 theo `step` trong `pipeline-manifest.json`.
STAGES = {
    "quality": ("quality",),
    "feature_extraction": ("features",),
    "detector_inference": ("apply_baseline", "detect"),
    "incident_correlation": ("incidents",),
}
#: Tiêu chí (b), (c) của cột độ phức tạp (card task-05), đọc từ code tại `599f9a0`:
#: `rca/engine/cli.py`, `rca/engine/evidence.py` (`find_baseline`), `rca/baselines.py`
#: (`run_baseline`: graph-aware dựng graph từ span), `rca/manual.py` (`run_manual`),
#: `rca/simplerca.py` (`_metric_series` đọc bảng feature, `_entry_spans`, `_log_hits`),
#: `rca/baro.py` (`export_matrix` chỉ đọc `metrics.parquet`).
MODALITY = {
    "rca-engine": "điểm fused, z-score feature, trace, log, graph (từ trace)",
    "static-threshold": "điểm ngưỡng tĩnh",
    "max-anomaly": "điểm fused",
    "simplerca": "feature metric, trace, log",
    "baro": "metric",
    "base-manual-auto": "metric, trace, log",
    "earliest-anomaly": "điểm fused",
    "graph-aware-simple": "điểm fused, graph (từ trace)",
}
#: Không phương pháp nào fit riêng trên train. Detector chung (`apply-baseline` với baseline fit
#: trên train) nuôi incident cho mọi phương pháp; engine đọc thêm thống kê của chính baseline đó
#: (`find_baseline`), Max/Earliest/Graph-aware đọc điểm fused tính từ nó.
OWN_FIT = {method: "không" for method in METHODS}
SHARED_BASELINE = {
    "rca-engine": "điểm fused, thống kê baseline",
    "static-threshold": "không",
    "max-anomaly": "điểm fused",
    "simplerca": "không",
    "baro": "không",
    "base-manual-auto": "không",
    "earliest-anomaly": "điểm fused",
    "graph-aware-simple": "điểm fused",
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
        "major_page_faults": number("Major (requiring I/O) page faults"),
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
                    missing.append(
                        {"rep": rep, "run": run, "reason": (folder / marker).read_text().strip()}
                    )
                    break
            else:
                verify = json.loads((folder / "verify.json").read_text(encoding="utf-8"))
                if not verify.get("ok"):
                    missing.append({"rep": rep, "run": run, "reason": "bước kiểm 2 không đạt"})
                    continue
                manifest = json.loads(
                    (folder / "pipeline-manifest.json").read_text(encoding="utf-8")
                )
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


def incident_count(steps: list[dict[str, Any]]) -> int:
    return sum(
        (step.get("output") or {}).get("incidents", 0)
        for step in steps
        if step["step"] == "incidents"
    )


def stage_seconds(steps: list[dict[str, Any]]) -> dict[str, float]:
    """Bước chung, và bước RCA của từng phương pháp tách theo run có/không có incident."""
    result = {}
    for stage, names in STAGES.items():
        result[stage] = sum(step["seconds"] for step in steps if step["step"] in names)
    prefix = "rca_step" if incident_count(steps) else "rca_step_no_incident"
    for step in steps:
        method = method_of(step)
        if method:
            key = f"{prefix}:{method}"
            result[key] = result.get(key, 0.0) + step["seconds"]
    return result


def count_leaves(value: Any) -> int:
    if isinstance(value, dict):
        return sum(count_leaves(item) for item in value.values())
    if isinstance(value, list):
        return sum(count_leaves(item) for item in value)
    return 1


def complexity() -> dict[str, int]:
    """Tiêu chí (a) của card: số giá trị lá trong `overrides` của khối phương pháp ở config đã
    freeze. Phần còn lại của khối là định danh và lineage (`config`, `combination_id`,
    `tie_rank`, `config_ref`, `analyst_kind`, `evaluation_artifact`, `selection`), hoặc lặp lại
    `overrides` (`cli_flags` của engine)."""
    engine = json.loads((CONFIGS / "rca-engine-v1.json").read_text(encoding="utf-8"))["engine"]
    baselines = json.loads((CONFIGS / "rca-e2-v1.json").read_text(encoding="utf-8"))["baselines"]
    result = {"rca-engine": count_leaves(engine["overrides"])}
    for method, block in baselines.items():
        result[method] = count_leaves(block.get("overrides", {}))
    return result


def explainability(work: Path, matched: dict[str, str]) -> dict[str, dict[str, int]]:
    """Tiêu chí khả năng giải thích: đếm trường có mặt trong `RcaIncidentResult` của incident
    matched ở `rq4-full` (bản tham chiếu `work/predictions/rq4-full`)."""
    result = {}
    for method in METHODS:
        counts = {
            key: 0
            for key in (
                "results",
                "evidence",
                "propagation_path",
                "mechanism",
                "components",
                "operation_log",
            )
        }
        for run_id, incident in sorted(matched.items()):
            path = work / "predictions" / "rq4-full" / method / run_id / f"{incident}.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            top = (data.get("ranking") or [{}])[0]
            counts["results"] += 1
            counts["evidence"] += bool(top.get("evidence"))
            counts["propagation_path"] += bool(top.get("propagation_path"))
            counts["mechanism"] += top.get("mechanism") is not None
            counts["components"] += bool(top.get("components"))
            counts["operation_log"] += bool(data.get("operation_log"))
        result[method] = counts
    return result


def export_seconds(work: Path, runs: list[str]) -> dict[str, float]:
    result = {}
    for run in runs:
        manifest = json.loads(
            (work / "runs" / run / "run-manifest.json").read_text(encoding="utf-8")
        )
        step = manifest["steps"]["export"]
        start = datetime.fromisoformat(step["started_at"].replace("Z", "+00:00"))
        end = datetime.fromisoformat(step["finished_at"].replace("Z", "+00:00"))
        result[run] = (end - start).total_seconds()
    return result


#: Đại lượng báo độ ổn định giữa các lần lặp (mục giới hạn "máy dùng chung" của báo cáo).
STABILITY_METRICS = (
    "wall_seconds",
    "quality",
    "feature_extraction",
    "rca_step:rca-engine",
    "rca_step:base-manual-auto",
    "rca_step:baro",
)
#: Ngưỡng "nhiều" major page fault khi so thời gian toàn lệnh của lần đo với trung vị của run.
MANY_MAJOR_FAULTS = 100


def stability(by_run: dict[tuple[str, str], dict[str, float]]) -> dict[str, Any]:
    """Độ lệch giữa các lần lặp của cùng một run: (max − min) / trung vị, theo phần trăm; và thời
    gian toàn lệnh của lần đo chia cho trung vị của run, tách theo số major page fault."""
    spread = {}
    for metric in STABILITY_METRICS:
        values = []
        for (_run, name), reps in sorted(by_run.items()):
            if name == metric and len(reps) == len(REPS) and statistics.median(reps.values()) > 0:
                middle = statistics.median(reps.values())
                values.append((max(reps.values()) - min(reps.values())) / middle * 100)
        spread[metric] = describe(values)
    ratio: dict[str, list[float]] = {"many": [], "few": []}
    for (run, name), walls in sorted(by_run.items()):
        if name != "wall_seconds":
            continue
        middle = statistics.median(walls.values())
        for rep_name, wall in walls.items():
            faults = by_run[(run, "major_page_faults")][rep_name]
            ratio["many" if faults >= MANY_MAJOR_FAULTS else "few"].append(wall / middle)
    return {
        "spread_percent": spread,
        "wall_ratio_to_run_median": {key: describe(vals) for key, vals in ratio.items()},
    }


def build(raw: Path, work: Path) -> tuple[dict[str, Any], list[tuple[str, str, str, float]]]:
    rows, missing = measurements(raw)
    engine_artifact = json.loads(
        (FINAL / "rca/rq4-full/rca-engine.json").read_text(encoding="utf-8")
    )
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
    by_run: dict[tuple[str, str], dict[str, float]] = defaultdict(dict)
    per_incident: dict[str, list[float]] = defaultdict(list)
    e4: dict[str, dict[str, list[float]]] = {
        "rca-engine": defaultdict(list),
        "base-manual-auto": defaultdict(list),
    }
    for row in rows:
        values = {**stage_seconds(row["steps"]), **row["time"], "load1_before": row["load1"]}
        for metric, value in values.items():
            raw_values.append((row["rep"], row["run"], metric, value))
            by_metric[metric].append(value)
            by_run[(row["run"], metric)][row["rep"]] = value
        for method, entries in row["timings"].items():
            for entry in entries:
                raw_values.append(
                    (row["rep"], row["run"], f"T_base:{method}", entry["T_base_seconds"])
                )
                per_incident[method].append(entry["T_base_seconds"])
                if method in e4 and matched.get(row["run"]) == entry["incident_id"]:
                    e4[method][f"{row['run']}|{entry['incident_id']}"].append(
                        entry["T_base_seconds"]
                    )
            # BARO dựng ma trận một lần mỗi run, trước vòng incident, rồi chép cùng giá trị vào
            # mọi dòng: lấy một giá trị mỗi lần đo (`rca/cli.py` `_run_baro` tại `599f9a0`).
            matrix = {entry["matrix_seconds"] for entry in entries if "matrix_seconds" in entry}
            if len(matrix) > 1:
                raise ValueError(
                    f"{row['rep']}/{row['run']}: matrix_seconds khác nhau giữa incident"
                )
            for value in matrix:
                raw_values.append((row["rep"], row["run"], f"matrix:{method}", value))
                per_incident[f"{method}:matrix_per_run"].append(value)

    # Kiểm đủ dữ liệu: bảng ghi chú số lượng nên thiếu dữ liệu phải dừng, không in bảng rỗng.
    reps_seen = {row["rep"] for row in rows}
    expected_incidents = sum(incident_count(row["steps"]) for row in rows)
    for method in TIMED_METHODS:
        if len(per_incident[method]) != expected_incidents:
            raise ValueError(
                f"{method}: {len(per_incident[method])} T_base_seconds, cần {expected_incidents}"
            )
    for method in e4:
        if set(e4[method]) != {f"{run}|{inc}" for run, inc in matched.items()}:
            raise ValueError(f"E4 {method}: incident matched thiếu hoặc thừa")
        if {len(v) for v in e4[method].values()} != {len(reps_seen)}:
            raise ValueError(f"E4 {method}: số lần lặp mỗi incident khác {len(reps_seen)}")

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
    export = export_seconds(work, sorted({row["run"] for row in rows}))
    incidents = {run: incident_count(row["steps"]) for run, row in sorted(first.items())}

    quality = {}
    for method in METHODS:
        artifact = json.loads((FINAL / f"rca/rq4-full/{method}.json").read_text(encoding="utf-8"))
        e2e = artifact["summary"]["end_to_end"]
        quality[method] = {
            "top1": e2e["top1"],
            "mrr": e2e["mrr"],
            "top1_hits": e2e["top1_hits"],
            "n": e2e["n"],
        }

    summary = {
        "schema": "final-test-runtime-summary.v1",
        "measurements": len(rows),
        "missing": missing,
        "incidents_per_run": incidents,
        "metrics": {metric: describe(values) for metric, values in sorted(by_metric.items())},
        "rca_runtime_per_incident": {m: describe(v) for m, v in sorted(per_incident.items())},
        "e4": {
            "rca-engine": e4_summary("rca-engine", engine_hit),
            "base-manual-auto": e4_summary("base-manual-auto", manual_hit),
        },
        "sizes_rep1": sizes,
        "telemetry_query_export_seconds": {"per_run": export, **describe(list(export.values()))},
        "complexity": {
            method: {
                "overrides": leaves,
                "modality": MODALITY[method],
                "own_train_fit": OWN_FIT[method],
                "shared_train_baseline": SHARED_BASELINE[method],
            }
            for method, leaves in complexity().items()
        },
        "explainability": explainability(work, matched),
        "quality_rq4_full": quality,
        "stability": stability(by_run),
    }
    return summary, raw_values


# ---- bảng Markdown ------------------------------------------------------------------------------


def num(value: float | None, digits: int = 3) -> str:
    if value is None:
        return "không"
    return f"{value:,.{digits}f}".replace(",", " ").replace(".", ",")


def stat_cells(stat: dict[str, Any], digits: int = 3, scale: float = 1.0) -> list[str]:
    def scaled(key: str) -> float | None:
        return None if stat[key] is None else stat[key] * scale

    return [str(stat["count"])] + [
        num(scaled(key), digits) for key in ("mean", "median", "min", "max")
    ]


def table(title: str, header: list[str], body: list[list[str]], notes: list[str]) -> str:
    lines = [
        f"**{title}**",
        "",
        "| " + " | ".join(header) + " |",
        "| " + " | ".join("---" for _ in header) + " |",
    ]
    lines += ["| " + " | ".join(row) + " |" for row in body]
    lines.append("")
    lines += [f"- {note}" for note in notes]
    return "\n".join(lines)


STAT_HEADER = ["count", "mean", "median", "min", "max"]


def assert_notes(summary: dict[str, Any]) -> None:
    """Ghi chú của bảng viết số lượng thành chữ; dữ liệu khác các số đó thì dừng, không in sai."""
    per_run = [count for count in summary["incidents_per_run"].values() if count]
    facts = {
        "66 lần đo": summary["measurements"] == 66,
        "16 run có incident: 14 run 1 incident, 2 run 2 incident": sorted(per_run)
        == [1] * 14 + [2] * 2,
        "18 incident × 3 lần lặp": all(
            summary["rca_runtime_per_incident"][m]["count"] == 54 for m in TIMED_METHODS
        ),
        "matrix_seconds 16 run × 3 lần lặp": summary["rca_runtime_per_incident"][
            "baro:matrix_per_run"
        ]["count"]
        == 48,
        "E4: 16 incident matched, cả hai đúng 16/16": all(
            summary["e4"][m]["incidents"] == 16
            and summary["e4"][m]["median_of_repeats"]["correct"]["count"] == 16
            and summary["e4"][m]["repeats_per_incident"] == [3]
            for m in summary["e4"]
        ),
        "giải thích trên 16 incident matched": all(
            e["results"] == 16 for e in summary["explainability"].values()
        ),
    }
    wrong = [name for name, ok in facts.items() if not ok]
    if wrong:
        raise ValueError(f"ghi chú bảng không còn đúng với dữ liệu: {wrong}")


def tables(summary: dict[str, Any]) -> dict[str, str]:
    assert_notes(summary)
    metrics = summary["metrics"]
    n = summary["measurements"]
    out: dict[str, str] = {}

    stage_rows = [
        ("Toàn lệnh `analyze` (wall-clock, GNU time)", "wall_seconds", "có"),
        ("`quality` (báo riêng)", "quality", "có"),
        ("`feature_extraction_time` (`features`)", "feature_extraction", "có"),
        ("`detector_inference_time` (`apply_baseline` + 2 × `detect`)", "detector_inference", "có"),
        ("`incident_correlation_time` (`incidents`)", "incident_correlation", "có"),
    ]
    out["stages"] = table(
        f"Thời gian theo bước chung (giây; {n} lần đo = 22 run × 3 lần lặp)",
        ["Bước", "includes_io", *STAT_HEADER],
        [[label, io, *stat_cells(metrics[key])] for label, key, io in stage_rows],
        [
            (
                "Mỗi bước là `perf_counter` quanh một lệnh `aiops-training` mà `analyze` gọi trong "
                "cùng tiến trình (`steps[].seconds` của `pipeline-manifest.json`): gồm đọc/ghi "
                "file và import lần đầu của lệnh, không gồm khởi động trình thông dịch."
            ),
            (
                "Toàn lệnh gồm thêm khởi động `uv` và Python, chép đầu vào, các bước RCA (bảng "
                "sau) và ghi manifest, tóm tắt."
            ),
            (
                "Nguồn: `raw/rep<k>/<run>/pipeline-manifest.json`, `time-v.txt`; giá trị thô ở "
                "`summary/raw-values.csv`."
            ),
        ],
    )

    fault = metrics["rca_step:rca-engine"]["count"]
    healthy = metrics["rca_step_no_incident:rca-engine"]["count"]
    out["rca-steps"] = table(
        f"Thời gian bước RCA theo phương pháp (giây, gồm I/O; {fault} lần đo trên run có incident)",
        ["Phương pháp", *STAT_HEADER, f"median khi không có incident ({healthy} lần đo)"],
        [
            [
                LABELS[m],
                *stat_cells(metrics[f"rca_step:{m}"]),
                num(metrics[f"rca_step_no_incident:{m}"]["median"]),
            ]
            for m in METHODS
        ],
        [
            (
                "Một số mỗi lần đo: tổng thời gian lệnh của phương pháp cho mọi incident của run "
                "(16 run fault: 14 run 1 incident, 2 run C3 2 incident). Bốn baseline điểm bất "
                "thường chạy qua `rca-baselines --baseline <tên>`."
            ),
            (
                "Cột cuối: 6 run khỏe không có incident. Lệnh đọc input và incident record rỗng "
                "rồi thoát; BARO vẫn dựng ma trận metric trước khi xét incident."
            ),
            (
                "Lệnh chạy trong tiến trình của `analyze` (không khởi động trình thông dịch mới); "
                "lệnh đầu tiên dùng một thư viện chịu thời gian import của thư viện đó."
            ),
            "Nguồn: `steps[].seconds` của `pipeline-manifest.json`.",
        ],
    )

    per = summary["rca_runtime_per_incident"]
    out["per-incident"] = table(
        "`rca_runtime_per_incident` (giây)",
        ["Phương pháp", "includes_io", *STAT_HEADER],
        [
            [LABELS["rca-engine"], "đọc một phần input", *stat_cells(per["rca-engine"])],
            [LABELS["base-manual-auto"], "đọc input", *stat_cells(per["base-manual-auto"])],
            [LABELS["baro"], "không", *stat_cells(per["baro"], 4)],
            [
                "BARO: dựng ma trận metric, một lần mỗi run (`matrix_seconds`)",
                "đọc input",
                *stat_cells(per["baro:matrix_per_run"]),
            ],
        ],
        [
            (
                "Mỗi giá trị là `T_base_seconds` của một incident trong một lần lặp (18 incident × "
                "3 lần lặp): `perf_counter` quanh phần RCA của incident; không gồm đọc config, "
                "incident record và ghi kết quả."
            ),
            (
                "I/O trong khoảng đo, theo code tại `599f9a0`: engine nạp span, log và bảng z "
                "trước vòng incident nhưng dựng graph từ `spans.parquet` và đọc "
                "`edge_windows_z.parquet` bên trong (`compute_components`); base-manual-auto đọc "
                "`metrics.parquet`, `spans.parquet`, `logs.parquet` bên trong (`run_manual`); BARO "
                "xếp hạng trên ma trận đã có trong bộ nhớ."
            ),
            (
                "BARO dựng ma trận từ `metrics.parquet` một lần mỗi run, trước vòng incident "
                "(`matrix_seconds`; chỉ ghi ở 16 run có incident × 3 lần lặp). Run không có "
                "incident vẫn dựng ma trận (bảng bước RCA). Năm phương pháp còn lại không ghi "
                "`timings.jsonl` tại `599f9a0`."
            ),
            "Nguồn: `raw/rep<k>/<run>/timings/<phương pháp>.jsonl`.",
        ],
    )

    e4_rows = []
    for method, label in (
        ("rca-engine", "`T_engine` (RCA engine)"),
        ("base-manual-auto", "`T_base` (base-manual-auto)"),
    ):
        block = summary["e4"][method]
        for group, name in (
            ("all", "mọi incident"),
            ("correct", "kết luận đúng"),
            ("incorrect", "kết luận sai"),
        ):
            e4_rows.append([label, name, *stat_cells(block["median_of_repeats"][group], 4)])
    out["e4-time"] = table(
        "Thời gian E4 mỗi incident matched (giây; trung vị 3 lần lặp của mỗi incident)",
        ["Đại lượng", "Nhóm", *STAT_HEADER],
        e4_rows,
        [
            (
                "16 incident matched của tập run RCA (`matched_incident_id` trong "
                "`rca/rq4-full/rca-engine.json`), mỗi incident 3 lần lặp."
            ),
            (
                "Đúng/sai lấy từ artifact đã freeze: `end_to_end_top1_hit` (engine), "
                "`diagnosis_cost.conclusion_correct` (base-manual-auto). Cả hai đúng 16/16 nên "
                "nhóm sai rỗng."
            ),
            (
                "Không quy đổi thành thời gian của người (bản đăng ký mục 2.4). Giá trị từng lần "
                "lặp ở `e4.<phương pháp>.per_incident` của `summary/summary.json`."
            ),
        ],
    )

    out["resources"] = table(
        f"Tài nguyên của toàn lệnh `analyze` ({n} lần đo; GNU time 1.9)",
        ["Đại lượng", *STAT_HEADER],
        [
            ["Peak RSS (MiB)", *stat_cells(metrics["max_rss_mb"], 1)],
            ["CPU user (giây)", *stat_cells(metrics["user_seconds"], 2)],
            ["CPU system (giây)", *stat_cells(metrics["system_seconds"], 2)],
            ["Major page fault", *stat_cells(metrics["major_page_faults"], 0)],
            ["Load average 1 phút trước khi đo", *stat_cells(metrics["load1_before"], 2)],
        ],
        [
            (
                "Peak RSS là `Maximum resident set size` của tiến trình lớn nhất trong cây tiến "
                "trình mà GNU time chờ; CPU user + system gồm mọi tiến trình con. Không có peak "
                "RSS từng lệnh con."
            ),
            "Nguồn: `raw/rep<k>/<run>/time-v.txt`, `env.txt`.",
        ],
    )

    stab = summary["stability"]
    names = {
        "wall_seconds": "Toàn lệnh `analyze` (wall-clock)",
        "quality": "`quality`",
        "feature_extraction": "`feature_extraction_time`",
        "rca_step:rca-engine": "Bước RCA: RCA engine",
        "rca_step:base-manual-auto": "Bước RCA: base-manual-auto",
        "rca_step:baro": "Bước RCA: BARO",
    }
    ratio = stab["wall_ratio_to_run_median"]
    out["stability"] = table(
        "Độ ổn định giữa 3 lần lặp của cùng một run",
        ["Đại lượng", "Số run hoặc lần đo", "median", "max"],
        [
            [
                names[m],
                str(stab["spread_percent"][m]["count"]),
                num(stab["spread_percent"][m]["median"], 1) + " %",
                num(stab["spread_percent"][m]["max"], 1) + " %",
            ]
            for m in STABILITY_METRICS
        ]
        + [
            [
                f"Toàn lệnh / trung vị của run, lần đo có ≥ {MANY_MAJOR_FAULTS} major page fault",
                str(ratio["many"]["count"]),
                num(ratio["many"]["median"]),
                num(ratio["many"]["max"]),
            ],
            [
                f"Toàn lệnh / trung vị của run, lần đo có < {MANY_MAJOR_FAULTS} major page fault",
                str(ratio["few"]["count"]),
                num(ratio["few"]["median"]),
                num(ratio["few"]["max"]),
            ],
        ],
        [
            (
                "Sáu dòng đầu: với mỗi run, (max − min) / trung vị của 3 lần lặp, theo phần trăm; "
                "cột median và max lấy trên các run. Bước RCA chỉ tính 16 run có incident."
            ),
            (
                "Hai dòng cuối: thời gian toàn lệnh của từng lần đo chia cho trung vị 3 lần lặp "
                "của run đó (cột thứ hai là số lần đo), tách theo số major page fault của lần đo "
                "(`time-v.txt`)."
            ),
            (
                "Chỉ cho biết mức dao động giữa các lần lặp; không có lần đo đối chứng khi swap "
                "trống, nên không tách được phần chậm đều do tải nền."
            ),
            "Nguồn: `summary/raw-values.csv`.",
        ],
    )

    sizes = summary["sizes_rep1"]
    mib = 1 / (1024 * 1024)
    size_rows = [
        ("Đầu vào: thư mục telemetry của run (gồm feature của campaign)", "input_telemetry"),
        ("Output `rq4-full`: tổng", "output_total"),
        ("Output: telemetry chép từ đầu vào (trừ feature mới)", "output_telemetry_copy"),
        ("Output: feature 30 s", "output_features"),
        ("Output: anomaly và incident", "output_anomalies_and_incidents"),
    ]
    body = [
        [label, *stat_cells(describe([s[key] for s in sizes.values()]), 3, mib)]
        for label, key in size_rows
    ]
    for method in METHODS:
        values = [
            s["output_results"][method] for s in sizes.values() if method in s["output_results"]
        ]
        body.append([f"Output: kết quả {LABELS[method]}", *stat_cells(describe(values), 3, mib)])
    out["sizes"] = table(
        "Kích thước artifact theo run (MiB; lần lặp 1)",
        ["Phần", *STAT_HEADER],
        body,
        [
            (
                "Số byte của file thật (protocol mục 19.3). Kết quả RCA chỉ có ở 16 run có "
                "incident; run khỏe không có thư mục `results/`."
            ),
            (
                "Output trùng nội dung bản tham chiếu `work/pipeline/<run>/rq4-full/` (bước kiểm "
                "2), nên kích thước không đổi giữa các lần lặp."
            ),
            "Nguồn: `raw/rep1/<run>/sizes.json`.",
        ],
    )

    export = summary["telemetry_query_export_seconds"]
    out["export"] = table(
        "`telemetry_query_export_time` (giây; 22 run, campaign test)",
        ["Đại lượng", *STAT_HEADER],
        [
            [
                "Bước `export` của runner",
                *stat_cells({k: export[k] for k in ("count", "mean", "median", "min", "max")}, 1),
            ]
        ],
        [
            (
                "`finished_at − started_at` của `steps.export` trong `run-manifest.json` của "
                "campaign: truy vấn Prometheus, Tempo, Loki và ghi Parquet lúc stack còn chạy. "
                "Không đo lại trên máy rảnh; không cộng vào thời gian phân tích."
            ),
            (
                "Nguồn: `~/DATN/final-analysis-v1/work/runs/<run>/run-manifest.json` (bản chép "
                "artifact campaign); từng run ở `telemetry_query_export_seconds.per_run` của "
                "`summary/summary.json`."
            ),
        ],
    )

    quality = summary["quality_rq4_full"]
    complexity_ = summary["complexity"]
    explain = summary["explainability"]
    trade = []
    for m in METHODS:
        q = quality[m]
        per_m = per.get(m)
        e = explain[m]
        fields = [
            name
            for name, key in (
                ("evidence", "evidence"),
                ("đường lan truyền", "propagation_path"),
                ("mechanism", "mechanism"),
                ("điểm thành phần", "components"),
                ("nhật ký thao tác", "operation_log"),
            )
            if e[key]
        ]
        explain_cell = (
            "; ".join(
                f"{name} {e[key]}/{e['results']}"
                for name, key in (
                    ("evidence", "evidence"),
                    ("đường lan truyền", "propagation_path"),
                    ("mechanism", "mechanism"),
                    ("điểm thành phần", "components"),
                    ("nhật ký thao tác", "operation_log"),
                )
                if e[key]
            )
            if fields
            else "chỉ thứ hạng"
        )
        trade.append(
            [
                LABELS[m],
                f"{q['top1_hits']}/{q['n']}",
                num(q["mrr"]),
                num(per_m["median"], 4) if per_m else "không ghi",
                num(metrics[f"rca_step:{m}"]["median"]),
                str(complexity_[m]["overrides"]),
                complexity_[m]["modality"],
                complexity_[m]["own_train_fit"],
                explain_cell,
            ]
        )
    out["tradeoff"] = table(
        "Trade-off RQ5 theo phương pháp RCA (mô tả, không thuộc giả thuyết đăng ký)",
        [
            "Phương pháp",
            "Top-1 end-to-end",
            "MRR end-to-end",
            "`rca_runtime_per_incident` trung vị (giây)",
            "Bước RCA trung vị mỗi run có incident (giây, gồm I/O)",
            "Tham số đã chọn (lá `overrides`)",
            "Modality đọc trực tiếp",
            "Fit riêng trên train",
            "Trường giải thích của hạng 1 (trên incident matched)",
        ],
        trade,
        [
            (
                "Chất lượng: `summary.end_to_end` của `rca/rq4-full/<phương pháp>.json` (n = 16 "
                "eligible fault run), cùng nguồn với bảng `e2-methods` của báo cáo RCA."
            ),
            (
                "Runtime: `T_base_seconds` (chỉ 3 phương pháp ghi) và `steps[].seconds` của bước "
                "RCA (48 lần đo trên 16 run có incident)."
            ),
            (
                "Tham số: số giá trị lá trong `overrides` của khối phương pháp ở "
                "`configs/rca-engine-v1.json` (engine) hoặc `configs/rca-e2-v1.json` (baseline). "
                "Tham số cố định trong file config riêng của mỗi phương pháp không được đếm."
            ),
            (
                "Modality và fit: đọc từ code tại `599f9a0` (ghi nguồn ở `MODALITY` của "
                "`summarize.py`). Điểm fused và z-score dùng baseline chung fit trên train của "
                "detector; không phương pháp nào có bước fit riêng."
            ),
            (
                "Giải thích: số `RcaIncidentResult` (trên 16 incident matched) có trường không "
                "rỗng: `ranking[0].evidence`, `propagation_path`, `mechanism`, `components`, và "
                "`operation_log`. Chỉ đếm trường có mặt, không chấm chất lượng giải thích."
            ),
        ],
    )
    return out


# ---- check --------------------------------------------------------------------------------------


def check(documents: list[Path], built: dict[str, str]) -> list[str]:
    errors = []
    pattern = re.compile(
        r"<!-- runtime-table:(?P<id>[\w-]+) -->\n(?P<body>.*?)\n<!-- /runtime-table:(?P=id) -->",
        re.S,
    )
    for document in documents:
        text = document.read_text(encoding="utf-8")
        opened = re.findall(r"<!-- runtime-table:([\w-]+) -->", text)
        found = {match["id"]: match["body"] for match in pattern.finditer(text)}
        if not opened:
            errors.append(f"{document}: không có khối runtime-table nào")
        for table_id in opened:
            if table_id not in found:
                errors.append(f"{document}: khối {table_id} không đóng")
            elif table_id not in built:
                errors.append(f"{document}: không có bảng {table_id}")
            elif found[table_id].strip() != built[table_id].strip():
                errors.append(f"{document}: khối {table_id} khác bảng dựng lại")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, default=HERE / "raw")
    parser.add_argument("--out", type=Path, default=HERE / "summary")
    parser.add_argument("--work", type=Path, default=Path.home() / "DATN/final-analysis-v1/work")
    parser.add_argument("--check", nargs="+", type=Path, metavar="DOC")
    args = parser.parse_args(argv)

    summary, raw_values = build(args.raw, args.work)
    built = tables(summary)
    if args.check:
        errors = check(args.check, built)
        for error in errors:
            print(f"lỗi: {error}", file=sys.stderr)
        print(f"check: {len(args.check)} tài liệu, {len(errors)} lỗi")
        return 1 if errors else 0

    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "raw-values.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["rep", "run", "metric", "value"])
        writer.writerows(sorted(raw_values))
    (args.out / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (args.out / "tables").mkdir(exist_ok=True)
    for table_id, text in built.items():
        (args.out / "tables" / f"{table_id}.md").write_text(text + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "measurements": summary["measurements"],
                "missing": len(summary["missing"]),
                "tables": len(built),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
