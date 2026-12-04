"""Sanity check của phân tích final test (task-06 tuần 19).

Đọc artifact campaign, output pipeline và báo cáo kiểm. Với evaluation artifact chỉ đọc khung
(`final_test`, lineage, số run, `inclusion_status`), không đọc metric phát hiện hay RCA.
Mỗi mục trả `ok` và danh sách lỗi; script thoát 1 khi có lỗi. Không ghi gì ngoài stdout.

    python sanity_check.py --repo <checkout freeze> --runs-dir <32 run của dataset> \
      --work <work của final-analysis.sh> --check-dataset <check-dataset.json> \
      --campaign <campaign.jsonl> --leakage <check-leakage.json> --realism-dir <thư mục realism> \
      --evaluations <final-test-v1> --frozen-commit <merge commit freeze>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

CONDITIONS = [
    "rq4-trace-keep50",
    "rq4-trace-keep10",
    "rq4-log-no-trace-id",
    "rq4-drop-m",
    "rq4-drop-t",
    "rq4-drop-l",
]
E5_VARIANTS = [
    "e5-evidence-m",
    "e5-evidence-mt",
    "e5-no-graph",
    "e5-no-temporal",
    "e5-detector-robust-z",
]
DETECTORS = ["fused", "static", "robust_z", "iforest"]
METHODS = [
    "rca-engine",
    "base-manual-auto",
    "simplerca",
    "baro",
    "static-threshold",
    "max-anomaly",
    "earliest-anomaly",
    "graph-aware-simple",
]
# Config mà `analyze --with-baselines` ghi sha256 vào pipeline manifest (đường dẫn trong training/).
PIPELINE_CONFIGS = {
    "configs/detector-e1-v1.json",
    "configs/incident-e1-v1.json",
    "baselines/dataset-v0-w30.json",
    "configs/rca-engine-v1.json",
    "configs/rca-e2-v1.json",
    "configs/rca-engine-dev-v1.json",
}
COMPARE_FILES = [
    "e2-main",
    "e2-descriptive",
    "e3-variants-rca-engine",
    "e3-variants-base-manual-auto",
    "e3-variants-simplerca",
    "e3-variants-baro",
    "e3-family",
    "e5",
    "e4-engine",
]
# Bảng F mục 6.1.1 của protocol và eligibility.v1: lý do partial được nhận.
ACCEPTED_PARTIAL = ("duplicates", "telemetry_silent:", "truncated_modality:traces")
TRAINING = "aiops-platform/training"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def section(errors: list[str], **extra: Any) -> dict[str, Any]:
    return {"ok": not errors, "errors": errors, **extra}


def split_slots(dataset: dict[str, Any], split: str = "test") -> list[dict[str, Any]]:
    return [slot for slot in dataset["slots"] if slot["split"] == split]


def ground_truth(dataset, runs_dir: Path, campaign: dict[str, dict]) -> dict[str, Any]:
    errors, rows = [], []
    for slot in split_slots(dataset):
        run_id, case = slot["run_id"], slot.get("case")
        manifest = load(runs_dir / run_id / "run-manifest.json")
        truth = load(runs_dir / run_id / "ground-truth.json")
        gates = manifest["gates"]
        raw = (campaign.get(run_id) or {}).get("raw_verification")
        row = {
            "slot_id": slot["slot_id"],
            "run_id": run_id,
            "case": case,
            "ground_truth_gate": gates.get("ground_truth"),
            "run_status": truth.get("run_status"),
            "scenario_id": truth.get("scenario_id"),
            "fault_type": truth.get("fault_type"),
            "raw_verification": None if raw is None else raw.get("pass"),
        }
        rows.append(row)
        if gates.get("ground_truth") != "valid" or truth.get("run_status") != "valid":
            errors.append(
                f"{run_id}: ground truth {gates.get('ground_truth')}/{truth.get('run_status')}"
            )
        if truth.get("run_id") != run_id:
            errors.append(f"{run_id}: ground-truth.json thuộc run {truth.get('run_id')}")
        if case is None:
            fault_fields = ("fault_id", "fault_target", "fault_start", "fault_end")
            if manifest["spec"].get("fault") is not None or truth.get("fault_type") != "none":
                errors.append(f"{run_id}: run khỏe có fault trong spec hoặc ground truth")
            if any(truth.get(field) is not None for field in fault_fields):
                errors.append(f"{run_id}: run khỏe có trường fault khác null")
            if raw is not None:
                errors.append(f"{run_id}: run khỏe có verify-raw-ground-truth")
        else:
            if truth.get("scenario_id") != case or manifest["spec"]["fault"].get("case") != case:
                errors.append(f"{run_id}: case của ground truth/spec khác slot {case}")
            if not (raw and raw.get("pass") and raw.get("case_id") == case):
                errors.append(f"{run_id}: verify-raw-ground-truth không đạt hoặc thiếu")
    fault = sum(1 for row in rows if row["case"] is not None)
    return section(errors, fault_runs=fault, healthy_runs=len(rows) - fault, runs=rows)


def quality(dataset, runs_dir: Path, check: dict[str, Any], work: Path) -> dict[str, Any]:
    errors, rows = [], []
    eligibility = {row["run_id"]: row for row in check["eligibility"]}
    for slot in split_slots(dataset):
        run_id = slot["run_id"]
        report = load(runs_dir / run_id / "telemetry" / "quality-report.json")
        analysed = load(
            work / "pipeline" / run_id / "rq4-full" / "telemetry" / "quality-report.json"
        )
        row = eligibility.get(run_id) or {}
        reasons = report.get("reasons") or []
        status = report.get("overall_status")
        rows.append(
            {
                "slot_id": slot["slot_id"],
                "run_id": run_id,
                "align_peak": bool(slot.get("align_peak")),
                "status": status,
                "reasons": reasons,
                "analysis_status": analysed.get("overall_status"),
                "analysis_reasons": analysed.get("reasons") or [],
                "eligible": row.get("eligible"),
                "trace_variants": row.get("trace_variants"),
                "coverage": row.get("coverage"),
            }
        )
        if status not in ("pass", "partial"):
            errors.append(f"{run_id}: quality {status}")
        bad = [r for r in reasons if not r.startswith(ACCEPTED_PARTIAL)]
        if bad:
            errors.append(f"{run_id}: lý do partial ngoài bảng F: {bad}")
        if (analysed.get("overall_status"), analysed.get("reasons") or []) != (status, reasons):
            errors.append(f"{run_id}: quality của bản phân tích khác quality của runner")
        if not row.get("eligible"):
            errors.append(f"{run_id}: không eligible ({row.get('violations')})")
        if row.get("trace_variants") != "full":
            errors.append(f"{run_id}: trace_variants {row.get('trace_variants')}")
    peak = [r for r in rows if r["align_peak"]]
    if len(peak) != 4 or any(r["trace_variants"] != "full" for r in peak):
        errors.append("4 slot cao điểm không cùng giữ trace đầy đủ")
    if check.get("errors"):
        errors.append(f"check-dataset có lỗi: {check['errors']}")
    return section(errors, check_dataset_errors=check.get("errors"), runs=rows)


def frozen_hashes(repo: Path) -> dict[str, str]:
    manifest = load(repo / "aiops-platform/experiments/freeze/final-test-freeze-v1.json")
    return {f["path"]: f["sha256"] for item in manifest["items"] for f in item.get("files", [])}


def pipeline(dataset, repo: Path, work: Path, commit: str) -> dict[str, Any]:
    errors, rows = [], []
    frozen = frozen_hashes(repo)
    config_hashes: dict[str, set[str]] = {}
    for slot in split_slots(dataset):
        run_id = slot["run_id"]
        conditions = ["rq4-full"] + (CONDITIONS if slot.get("case") else [])
        statuses = {}
        for condition in conditions:
            path = work / "pipeline" / run_id / condition / "pipeline-manifest.json"
            if not path.exists():
                errors.append(f"{run_id} {condition}: thiếu pipeline-manifest")
                continue
            manifest = load(path)
            statuses[condition] = manifest.get("status")
            if manifest.get("status") != "completed" or manifest.get("exit_code") != 0:
                errors.append(f"{run_id} {condition}: {manifest.get('status')}")
            if manifest["code"].get("dirty") or not manifest["code"].get("commit"):
                errors.append(f"{run_id} {condition}: code dirty hoặc thiếu commit")
            configs = manifest.get("configs") or {}
            if set(configs) != PIPELINE_CONFIGS:
                errors.append(f"{run_id} {condition}: tập config {sorted(configs)} khác dự kiến")
            for name, digest in configs.items():
                config_hashes.setdefault(name, set()).add(digest)
                expected = frozen.get(f"{TRAINING}/{name}")
                if expected is None:
                    errors.append(f"{run_id} {condition}: {name} không có trong freeze manifest")
                elif expected != digest:
                    errors.append(f"{run_id} {condition}: sha256 {name} khác freeze manifest")
        run_root = work / "pipeline" / run_id
        anomalies = run_root / "rq4-full/telemetry/features-w30/anomalies"
        missing = [d for d in DETECTORS if not (anomalies / f"incidents-{d}.json").exists()]
        if missing:
            errors.append(f"{run_id}: thiếu incident của {missing}")
        e5_missing = []
        if slot.get("case"):
            for variant in E5_VARIANTS:
                manifest_path = work / "e5" / variant / run_id / "manifest.json"
                if not manifest_path.exists():
                    e5_missing.append(variant)
                    continue
                for result in load(manifest_path).get("results", []):
                    file = manifest_path.parent / f"{result['incident_id']}.json"
                    if not file.exists() or sha256(file) != result["sha256"]:
                        errors.append(
                            f"{run_id} {variant}: kết quả {file.name} thiếu hoặc sai sha256"
                        )
            if e5_missing:
                errors.append(f"{run_id}: thiếu kết quả E5 {e5_missing}")
        rows.append({"run_id": run_id, "conditions": statuses, "e5_missing": e5_missing})
    commits = set()
    for path in (work / "pipeline").glob("*/*/pipeline-manifest.json"):
        commits.add(load(path)["code"]["commit"])
    if commits != {commit}:
        errors.append(f"commit của pipeline {sorted(commits)} khác commit freeze {commit}")
    hashes = {name: sorted(values) for name, values in sorted(config_hashes.items())}
    return section(errors, code_commits=sorted(commits), config_sha256=hashes, runs=rows)


def leakage(
    dataset, repo: Path, runs_dir: Path, work: Path, report: dict[str, Any]
) -> dict[str, Any]:
    errors = []
    train = {s["run_id"] for s in dataset["slots"] if s["split"] == "train"}
    test_ids = [s["run_id"] for s in split_slots(dataset)]
    # Baseline z: run fit ghi trong output apply-baseline của mỗi lần analyze.
    fit_runs: set[str] = set()
    for run_id in test_ids:
        manifest = load(work / "pipeline" / run_id / "rq4-full" / "pipeline-manifest.json")
        for step in manifest["steps"]:
            if step["step"] == "apply_baseline":
                fit_runs |= set(step["output"]["baseline_fit_runs"])
    if not fit_runs or not fit_runs <= train:
        errors.append(f"baseline fit trên run ngoài train: {sorted(fit_runs - train)}")
    model_meta = load(
        repo / TRAINING / "evaluations/validation-v1/models/iforest-validation-v1-w30.joblib.json"
    )
    model_runs = set(model_meta.get("fit_runs") or [])
    if not model_runs or not model_runs <= train:
        errors.append(f"Isolation Forest fit trên run ngoài train: {sorted(model_runs - train)}")
    if report.get("errors"):
        errors.append(f"check-leakage: {report['errors']}")
    if not (set(test_ids) | train) <= set(report.get("runs_checked", [])):
        errors.append("check-leakage chưa phủ mọi run train và test")
    # Ngày log Moodle: ngày của từng kế hoạch thuộc đúng split, các split rời nhau, ngoài hold-out.
    split_days = dataset["day_split"]["days"]
    holdout = dataset["day_split"]["holdout_days"]
    used: dict[str, set[int]] = {}
    plans = []
    for split, by_profile in dataset["plans"].items():
        for profile, entries in by_profile.items():
            for entry in entries if isinstance(entries, list) else [entries]:
                path = repo / "aiops-platform/load" / entry["path"]
                plan = load(path)
                days = set(plan["days"])
                used.setdefault(split, set()).update(days)
                plans.append(
                    {
                        "split": split,
                        "profile": profile,
                        "plan_id": entry["plan_id"],
                        "days": plan["days"],
                    }
                )
                if sha256(path) != entry["sha256"]:
                    errors.append(f"{entry['plan_id']}: sha256 file khác dataset-v1")
                if not days <= set(split_days[split]):
                    errors.append(
                        f"{entry['plan_id']}: ngày {sorted(days - set(split_days[split]))}"
                        f" ngoài split {split}"
                    )
                if any(holdout[0] <= day <= holdout[1] for day in days):
                    errors.append(f"{entry['plan_id']}: dùng ngày hold-out")
    names = sorted(used)
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            if used[a] & used[b]:
                errors.append(f"ngày trùng giữa {a} và {b}: {sorted(used[a] & used[b])}")
    # Kế hoạch mỗi run đã chạy (sha256 trong workload-manifest) thuộc đúng split của run.
    for slot in dataset["slots"]:
        declared = {e["sha256"] for e in _plans_of(dataset, slot["split"])}
        params = _workload_parameters(runs_dir, slot["run_id"])
        if params.get("plan_sha256") not in declared:
            errors.append(
                f"{slot['run_id']}: kế hoạch {params.get('plan_id')} không thuộc {slot['split']}"
            )
    return section(
        errors,
        baseline_fit_runs=sorted(fit_runs),
        iforest_fit_runs=sorted(model_runs),
        check_leakage_runs=len(report.get("runs_checked", [])),
        plans=plans,
    )


def _plans_of(dataset, split: str) -> list[dict[str, Any]]:
    out = []
    for entries in dataset["plans"][split].values():
        out += entries if isinstance(entries, list) else [entries]
    return out


def _workload_parameters(runs_dir: Path, run_id: str) -> dict[str, Any]:
    manifest = load(runs_dir / run_id / "workload" / "workload-manifest.json")
    return manifest.get("workload_parameters") or {}


def realism(dataset, runs_dir: Path, realism_dir: Path) -> dict[str, Any]:
    errors, rows = [], []
    for slot in split_slots(dataset):
        run_id = slot["run_id"]
        profile = load(runs_dir / run_id / "run-manifest.json")["spec"]["workload"]["profile"]
        if profile != slot["profile"]:
            errors.append(f"{run_id}: profile của run {profile} khác slot {slot['profile']}")
        path = realism_dir / f"{run_id}.json"
        if not path.exists():
            errors.append(f"{run_id}: chưa chấm độ thực")
            continue
        source = load(path)["sources"][run_id]
        checks = source["checks"]
        v2 = source["v2"]
        worst = max(v2["ranks"], key=v2["ranks"].get)
        rows.append(
            {
                "slot_id": slot["slot_id"],
                "profile": slot["profile"],
                "case": slot.get("case"),
                "sessions": source["sessions"],
                "v1_passed": sum(1 for v in checks.values() if v == "đạt"),
                "v1_total": len(checks),
                "v1_failed": sorted(k for k, v in checks.items() if v != "đạt"),
                "v2_score": v2["score"],
                "v2_tau": v2["tau"],
                "v2_worst_metric": worst,
                "v2_passed": v2["passed"],
            }
        )

    def rate(selected: list[dict[str, Any]]) -> str:
        return f"{sum(r['v2_passed'] for r in selected)}/{len(selected)}"

    summary = {
        "v1_all_passed": sum(r["v1_passed"] == r["v1_total"] for r in rows),
        "v2_passed": rate(rows),
        "v2_passed_healthy": rate([r for r in rows if r["case"] is None]),
        "v2_passed_fault": rate([r for r in rows if r["case"] is not None]),
    }
    # Độ thực không phải gate (bản đăng ký mục 4): chỉ lỗi khi thiếu điểm, không lỗi khi trượt.
    return section(errors, summary=summary, runs=rows)


def _frame(path: Path, commit: str, runs: int, errors: list[str]) -> None:
    """Khung của một evaluation artifact: final_test, lineage, số run eligible; không đọc metric."""
    if not path.exists():
        errors.append(f"thiếu {path.name} ({path.parent.name})")
        return
    artifact = load(path)
    lineage = artifact.get("lineage") or {}
    rows = artifact.get("runs") or []
    label = f"{path.parent.name}/{path.name}"
    if artifact.get("final_test") is not True:
        errors.append(f"{label}: final_test khác true")
    if (
        lineage.get("analysis_code_commit") != commit
        or lineage.get("analysis_code_dirty") is not False
    ):
        errors.append(f"{label}: lineage khác commit freeze hoặc dirty")
    if len(rows) != runs or any(r.get("inclusion_status") != "eligible" for r in rows):
        errors.append(f"{label}: cần {runs} run eligible, có {len(rows)}")


def evaluations(dataset, root: Path, rca_runs: int, commit: str) -> dict[str, Any]:
    errors: list[str] = []
    test_runs = len(split_slots(dataset))
    for detector in DETECTORS:
        _frame(root / "e1" / f"{detector}.json", commit, test_runs, errors)
    conditions = ["rq4-full", *CONDITIONS]
    for condition in conditions:
        for name in ["detection", *METHODS]:
            _frame(root / "rca" / condition / f"{name}.json", commit, rca_runs, errors)
    for variant in E5_VARIANTS:
        _frame(root / "rca" / variant / "rca-engine.json", commit, rca_runs, errors)
    _frame(root / "rca" / "e5-detector-robust-z" / "detection.json", commit, rca_runs, errors)
    missing = [name for name in COMPARE_FILES if not (root / "compare" / f"{name}.json").exists()]
    if missing:
        errors.append(f"thiếu output so sánh {missing}")
    counts = {
        "e1": len(DETECTORS),
        "rca": len(conditions) * (len(METHODS) + 1) + len(E5_VARIANTS) + 1,
        "compare": len(COMPARE_FILES),
    }
    return section(errors, files=counts, rca_runs=rca_runs, test_runs=test_runs)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--runs-dir", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--check-dataset", type=Path, required=True)
    parser.add_argument("--campaign", type=Path, required=True)
    parser.add_argument("--leakage", type=Path, required=True)
    parser.add_argument("--realism-dir", type=Path, required=True)
    parser.add_argument("--evaluations", type=Path, required=True)
    parser.add_argument("--frozen-commit", required=True)
    args = parser.parse_args()
    dataset = load(args.repo / "aiops-platform/experiments/datasets/dataset-v1.json")
    campaign = {}
    for line in args.campaign.read_text(encoding="utf-8").splitlines():
        if line.strip():
            entry = json.loads(line)
            summary = entry.get("summary") or {}
            if summary.get("run_id"):
                campaign[summary["run_id"]] = entry
    check = load(args.check_dataset)
    # Tập run RCA theo bản đăng ký mục 1.1: fault slot test eligible có trace đầy đủ.
    rows = {row["run_id"]: row for row in check["eligibility"]}
    rca_runs = sum(
        1
        for slot in split_slots(dataset)
        if slot.get("case")
        and (rows.get(slot["run_id"]) or {}).get("eligible")
        and rows[slot["run_id"]]["trace_variants"] == "full"
    )
    result = {
        "schema": "final-test-sanity.v1",
        "dataset_sha256": sha256(args.repo / "aiops-platform/experiments/datasets/dataset-v1.json"),
        "ground_truth": ground_truth(dataset, args.runs_dir, campaign),
        "quality": quality(dataset, args.runs_dir, check, args.work),
        "pipeline": pipeline(dataset, args.repo, args.work, args.frozen_commit),
        "leakage": leakage(dataset, args.repo, args.runs_dir, args.work, load(args.leakage)),
        "realism": realism(dataset, args.runs_dir, args.realism_dir),
        "evaluations": evaluations(dataset, args.evaluations, rca_runs, args.frozen_commit),
    }
    result["ok"] = all(v["ok"] for v in result.values() if isinstance(v, dict) and "ok" in v)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
