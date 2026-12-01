"""Lệnh `degrade` và `degradation-feasibility` của `aiops-training` (E3, task-06 tuần 18).

- `degrade <telemetry_dir>`: sinh các biến thể `degradation.v1` của một run (mặc định cả 6),
  mỗi biến thể một thư mục `telemetry-<analysis_variant_id>/` cạnh `telemetry/` (hoặc dưới
  `--out-root`).
- `degradation-feasibility`: kiểm khả thi trên một tập run (protocol mục 6.2, 13.1): sinh đủ biến
  thể, chạy feature pipeline 30 s, áp baseline đã fit, chạy detector `fused` đã freeze; ghi số trace
  giữ/bỏ, missingness, quality gate từng biến thể và kiểm fallback async (mục 13.4). Không dựng
  incident, không đọc ground truth, không chấm gì; số cửa sổ bị cờ của detector cũng không ghi.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..anomaly.detectors import build_detector
from ..anomaly.run import detect
from ..features.baseline import BaselineError, apply_baseline, sha256_file
from ..features.pipeline import FeatureConfig, FeatureError, write_features
from ..graph.config import TRAINING_ROOT
from .degradation import (
    DEFAULT_DEGRADATION_CONFIG,
    FULL_VARIANT,
    DegradationError,
    async_fallback_check,
    code_provenance,
    degrade,
    derived_dir,
    load_degradation_config,
)

COMMANDS = ("degrade", "degradation-feasibility", "degradation-report")
FEATURE_WINDOW_S = 30
DEFAULT_BASELINE = TRAINING_ROOT / "baselines" / "dataset-v0-w30.json"
DEFAULT_DETECTOR_CONFIG = TRAINING_ROOT / "configs" / "detector-e1-v1.json"
DEFAULT_DATASET = TRAINING_ROOT.parent / "experiments" / "datasets" / "dataset-v0.json"
#: Detector chính của bảng E3 (detector-e1.v1, đã freeze tuần 16).
DETECTOR = "fused"


def register(sub: argparse._SubParsersAction) -> None:
    one = sub.add_parser("degrade", help="Sinh artifact suy giảm E3 (degradation.v1) của một run")
    one.add_argument("telemetry_dir", type=Path, help="Thư mục artifact đầy đủ (có manifest.json)")
    one.add_argument(
        "--variant", action="append", help="analysis_variant_id; mặc định mọi biến thể"
    )
    one.add_argument("--config", type=Path, default=DEFAULT_DEGRADATION_CONFIG)
    one.add_argument(
        "--out-root",
        type=Path,
        help="Ghi vào <out-root>/<run_id>/telemetry-<variant>; mặc định cạnh telemetry_dir",
    )

    check = sub.add_parser(
        "degradation-feasibility",
        help="Kiểm khả thi degradation.v1 trên một tập run (không chấm, không đọc ground truth)",
    )
    check.add_argument("--runs-dir", type=Path, required=True, help="Thư mục runs/ của runner")
    runs = check.add_mutually_exclusive_group(required=True)
    runs.add_argument("--run", action="append", dest="runs", help="run_id (lặp lại được)")
    runs.add_argument("--split", help="Lấy mọi run của split trong --dataset, ví dụ validation")
    check.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    check.add_argument("--work-dir", type=Path, required=True, help="Nơi ghi artifact dẫn xuất")
    check.add_argument("--out", type=Path, required=True, help="File báo cáo JSON")
    check.add_argument("--config", type=Path, default=DEFAULT_DEGRADATION_CONFIG)
    check.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    check.add_argument("--detector-config", type=Path, default=DEFAULT_DETECTOR_CONFIG)
    render = sub.add_parser(
        "degradation-report", help="Sinh bảng Markdown từ báo cáo degradation-feasibility"
    )
    render.add_argument("report", type=Path, help="File JSON của degradation-feasibility")
    render.add_argument("--out", type=Path, help="Mặc định <report>.md")
    check.add_argument(
        "--after-commit",
        help="Commit phải đã merge trước lần chạy (ví dụ merge của task-04); ghi thời điểm để đối "
        "chiếu",
    )


def dispatch(args: argparse.Namespace) -> int:
    try:
        if args.command == "degrade":
            return _degrade(args)
        if args.command == "degradation-report":
            path = args.out or args.report.with_suffix(".md")
            report = json.loads(args.report.read_text("utf-8"))
            path.write_text(feasibility_tables(report), encoding="utf-8")
            print(path)
            return 0
        return _feasibility(args)
    except (
        DegradationError,
        FeatureError,
        BaselineError,
        OSError,
        KeyError,
        subprocess.CalledProcessError,
    ) as error:
        print(f"Lỗi: {error}", file=sys.stderr)
        return 2


def _variants(config, names: list[str] | None):
    if not names:
        return list(config.variants.values())
    unknown = sorted(set(names) - set(config.variants))
    if unknown:
        raise DegradationError(f"Biến thể không có trong {config.version}: {unknown}")
    return [config.variants[name] for name in names]


def _target(source: Path, run_id: str, variant: str, out_root: Path | None) -> Path:
    if out_root is None:
        return derived_dir(source, variant)
    return out_root / run_id / f"{source.name}-{variant}"


def _degrade(args: argparse.Namespace) -> int:
    config = load_degradation_config(args.config)
    run_id = json.loads((args.telemetry_dir / "manifest.json").read_text("utf-8"))["run_id"]
    summary = []
    for variant in _variants(config, args.variant):
        target = _target(args.telemetry_dir, run_id, variant.analysis_variant_id, args.out_root)
        manifest = degrade(args.telemetry_dir, target, variant, config)
        report = json.loads((target / "quality-report.json").read_text("utf-8"))
        summary.append(
            {
                "analysis_variant_id": variant.analysis_variant_id,
                "path": str(target),
                "modality_availability": manifest["modality_availability"],
                "overall_status": report["overall_status"],
                "reasons": report["reasons"],
            }
        )
    print(json.dumps({"run_id": run_id, "variants": summary}, ensure_ascii=False))
    return 0


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=TRAINING_ROOT, capture_output=True, text=True)


def _after_commit(commit: str) -> dict[str, str]:
    """Commit phải là tổ tiên của HEAD (đã merge vào nhánh đang chạy), ví dụ merge của task-04."""
    resolved = _git("rev-parse", "--verify", f"{commit}^{{commit}}")
    if resolved.returncode != 0:
        raise DegradationError(f"Không có commit {commit}")
    full = resolved.stdout.strip()
    if _git("merge-base", "--is-ancestor", full, "HEAD").returncode != 0:
        raise DegradationError(f"{commit} chưa nằm trong lịch sử của HEAD: chưa merge")
    when = _git("show", "-s", "--format=%cI", full).stdout.strip()
    return {"commit": full, "committed_at": when}


def _quality_row(telemetry: Path) -> dict[str, Any]:
    manifest = json.loads((telemetry / "manifest.json").read_text("utf-8"))
    report = json.loads((telemetry / "quality-report.json").read_text("utf-8"))
    runtimes = report["runtimes"]
    states = {
        modality: sorted(
            {name for name, info in runtimes.items() if info[f"{modality}_state"] != "observed"}
        )
        for modality in ("traces", "logs")
    }
    degradation = report.get("degradation") or {}
    return {
        "artifact_id": manifest["artifact_id"],
        "source_artifact_id": manifest.get("source_artifact_id"),
        "modality_availability": manifest["modality_availability"],
        "files": {
            name: {k: entry.get(k) for k in ("sha256", "record_count", "transformed")}
            for name, entry in manifest["files"].items()
        },
        "degradation": manifest.get("degradation"),
        "quality": {
            "overall_status": report["overall_status"],
            "reasons": report["reasons"],
            "expected_reasons": degradation.get("expected_reasons"),
            "other_reasons": degradation.get("other_reasons"),
            "trace_count": report["traces_quality"]["trace_count"],
            "span_count": report["traces_quality"]["span_count"],
            "missing_parent_relation_count": report["traces_quality"][
                "missing_parent_relation_count"
            ],
            "log_correlation_ratio": report["logs_quality"]["log_correlation_ratio"],
            "runtimes_not_observed": states,
        },
    }


def _pipeline(telemetry: Path, baseline: dict, baseline_sha: str, detector_cfg: Path) -> dict:
    """Feature 30 s → apply-baseline → detector `fused`; ghi bước nào chạy được."""
    steps: dict[str, Any] = {}
    features = telemetry / f"features-w{FEATURE_WINDOW_S}"
    try:
        meta = write_features(telemetry, features, config=FeatureConfig(window_s=FEATURE_WINDOW_S))
        steps["features"] = {
            "ok": True,
            **{k: meta[k] for k in ("windows", "service_rows", "edge_rows", "queue_rows")},
        }
        apply_baseline(features, baseline, baseline_sha256=baseline_sha)
        steps["apply_baseline"] = {"ok": True}
        config = json.loads(detector_cfg.read_text("utf-8"))
        section = config["detectors"][DETECTOR]
        manifest = detect(
            features,
            build_detector(DETECTOR, section),
            features / "anomalies",
            config={"detector_config_version": config.get("detector_config_version"), **section},
            config_path=detector_cfg,
        )
        counts = manifest["counts"]
        # Chỉ missingness (cửa sổ không dữ liệu, im lặng), không ghi số cửa sổ bị cờ.
        steps["detector"] = {
            "ok": True,
            "detector": DETECTOR,
            "service_windows": sum(counts.values()),
            "no_data": counts["no_data"],
            "telemetry_silent": counts["telemetry_silent"],
        }
    except (FeatureError, BaselineError, ValueError, KeyError, OSError) as error:
        failed = next(
            (s for s in ("features", "apply_baseline", "detector") if s not in steps), "?"
        )
        steps[failed] = {"ok": False, "error": f"{type(error).__name__}: {error}"}
    return steps


def _feasibility(args: argparse.Namespace) -> int:
    config = load_degradation_config(args.config)
    started_at = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    if args.split:
        dataset = json.loads(args.dataset.read_text("utf-8"))
        # Chỉ đọc run_id và split của slot (không đọc case hay trường truth nào).
        runs = sorted(
            slot["run_id"]
            for slot in dataset.get("slots", [])
            if slot.get("split") == args.split and slot.get("run_id")
        )
    else:
        runs = list(args.runs)
    baseline = json.loads(args.baseline.read_text("utf-8"))
    baseline_sha = sha256_file(args.baseline)
    report: dict[str, Any] = {
        "report": "degradation-feasibility",
        "degradation_config_version": config.version,
        "degradation_config_sha256": config.sha256,
        "seed": config.seed,
        "started_at": started_at,
        "after_commit": (_after_commit(args.after_commit) if args.after_commit else None),
        "code": code_provenance(),
        "split": args.split,
        "feature_window_s": FEATURE_WINDOW_S,
        "baseline_sha256": baseline_sha,
        "detector_config_sha256": sha256_file(args.detector_config),
        "detector": DETECTOR,
        "scope": "khả thi: sinh biến thể, quality gate, feature, detector; không dựng incident, "
        "không đọc ground truth, không chấm",
        "runs": {},
    }
    for run_id in runs:
        source = args.runs_dir / run_id / "telemetry"
        rows = {FULL_VARIANT: _quality_row(source)}
        for variant in config.variants.values():
            target = args.work_dir / run_id / f"telemetry-{variant.analysis_variant_id}"
            try:
                degrade(source, target, variant, config)
            except DegradationError as error:
                # Một biến thể không sinh được không chặn các biến thể khác; ghi lý do vào báo cáo.
                rows[variant.analysis_variant_id] = {"error": str(error)}
                print(json.dumps({"run_id": run_id, "error": str(error)}, ensure_ascii=False))
                continue
            row = _quality_row(target)
            row["pipeline"] = _pipeline(target, baseline, baseline_sha, args.detector_config)
            rows[variant.analysis_variant_id] = row
            print(
                json.dumps(
                    {
                        "run_id": run_id,
                        "variant": variant.analysis_variant_id,
                        "status": row["quality"]["overall_status"],
                        "pipeline": {k: v["ok"] for k, v in row["pipeline"].items()},
                    },
                    ensure_ascii=False,
                ),
                flush=True,
            )
        report["runs"][run_id] = {
            "variants": rows,
            "async_fallback": async_fallback_check(source),
        }
    report["finished_at"] = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


def _cell(values: list[str] | None) -> str:
    return ", ".join(f"`{v}`" for v in values) if values else "—"


def feasibility_tables(report: dict[str, Any]) -> str:
    """Bảng khả thi: mỗi (run, biến thể) một dòng: trace giữ/tổng, log trỏ trace đã bỏ,
    availability, runtime không quan sát được, quality gate (lý do do suy giảm và lý do khác),
    pipeline chạy được; cuối là kiểm fallback async."""
    lines = [
        f"# Kiểm khả thi `{report['degradation_config_version']}` (sinh tự động)",
        "",
        f"Sinh bằng `aiops-training degradation-report` từ báo cáo JSON cùng tên. Seed "
        f"{report['seed']}; split `{report.get('split') or '—'}`; bắt đầu {report['started_at']}"
        + (
            f", sau commit `{report['after_commit']['commit'][:7]}` "
            f"({report['after_commit']['committed_at']})"
            if report.get("after_commit")
            else ""
        )
        + ". Không dựng incident, không đọc ground truth, không chấm.",
        "",
        "| Run | Biến thể | Trace giữ / nguồn | Log trỏ trace đã bỏ | Availability M/T/L "
        "| Trace không quan sát | Log không quan sát | Gate | Lý do do suy giảm | Lý do khác "
        "| Feature / z / detector | Cửa sổ không dữ liệu |",
        "| --- | --- | ---: | ---: | --- | ---: | ---: | --- | --- | --- | --- | ---: |",
    ]
    for run_id, run in report["runs"].items():
        full_traces = run["variants"]["rq4-full"]["quality"]["trace_count"]
        for name, row in run["variants"].items():
            if "error" in row:
                lines.append(f"| `{run_id}` | `{name}` | lỗi: {row['error']} |" + " |" * 9)
                continue
            quality = row["quality"]
            stats = row.get("degradation") or {}
            availability = row["modality_availability"]
            pipeline = row.get("pipeline") or {}
            steps = (
                "/".join("ok" if pipeline[s]["ok"] else "lỗi" for s in pipeline)
                if pipeline
                else "—"
            )
            detector = pipeline.get("detector") or {}
            lines.append(
                "| "
                + " | ".join(
                    [
                        f"`{run_id}`",
                        f"`{name}`",
                        f"{quality['trace_count']} / {full_traces}",
                        str((stats.get("logs") or {}).get("logs_referencing_dropped_trace", "—")),
                        "/".join(availability.get(m, "—") for m in ("metrics", "traces", "logs")),
                        str(len(quality["runtimes_not_observed"]["traces"])),
                        str(len(quality["runtimes_not_observed"]["logs"])),
                        quality["overall_status"],
                        _cell(quality.get("expected_reasons")),
                        _cell(
                            quality.get("other_reasons")
                            if name != "rq4-full"
                            else quality.get("reasons")
                        ),
                        steps,
                        str(detector.get("no_data", "—")),
                    ]
                )
                + " |"
            )
    lines += [
        "",
        "## Fallback async (protocol mục 13.4)",
        "",
        "| Run | Span PRODUCER (có `message_id`) | Span CONSUMER (có `message_id`) "
        "| Log có `message_id` | Khả thi |",
        "| --- | ---: | ---: | ---: | --- |",
    ]
    for run_id, run in report["runs"].items():
        check = run["async_fallback"]
        if not check.get("checked"):
            lines.append(f"| `{run_id}` | — | — | — | không kiểm được |")
            continue
        lines.append(
            f"| `{run_id}` | {check['producer']['spans']} ({check['producer']['with_message_id']})"
            f" | {check['consumer']['spans']} ({check['consumer']['with_message_id']}) | "
            f"{check.get('logs_with_message_id', '—')} | {'có' if check['feasible'] else 'không'} |"
        )
    return "\n".join(lines) + "\n"
