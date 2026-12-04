"""Cây `final-test-v1/` dựng tay (số giả) theo schema của harness tại commit freeze.

Không chép từ artifact thật: mọi số là giá trị chọn để test kiểm đúng trường và đúng câu chữ.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CASES = ("C2", "C3", "C4", "C6")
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
DETECTORS = ("fused", "static", "robust_z", "iforest")
E3 = (
    "rq4-trace-keep50",
    "rq4-trace-keep10",
    "rq4-log-no-trace-id",
    "rq4-drop-m",
    "rq4-drop-t",
    "rq4-drop-l",
)
E5 = ("e5-evidence-m", "e5-evidence-mt", "e5-no-graph", "e5-no-temporal", "e5-detector-robust-z")


def fault_slots() -> list[dict[str, Any]]:
    slots = []
    for repeat in (2, 3, 4, 5):
        for index, case in enumerate(CASES):
            profile = "healthy-spike" if repeat == 5 else "normal-mixed"
            slots.append(
                {
                    "slot_id": f"test-{case.lower()}-{profile}-r{repeat}",
                    "split": "test",
                    "profile": profile,
                    "case": case,
                    "repeat_index": repeat,
                    "align_peak": repeat == 5,
                    "run_id": f"test-{case.lower()}-run{repeat}{index}",
                    "replaced_run_ids": [],
                }
            )
    return slots


def healthy_slots() -> list[dict[str, Any]]:
    slots = []
    for profile in ("normal-mixed", "healthy-spike"):
        for number in (1, 2, 3):
            slots.append(
                {
                    "slot_id": f"test-healthy-{profile}-{number}",
                    "split": "test",
                    "profile": profile,
                    "case": None,
                    "repeat_index": 0,
                    "align_peak": False,
                    "run_id": f"test-healthy-{profile}-run{number}",
                    "replaced_run_ids": [],
                }
            )
    return slots


def ci(point: float | None, low: float | None = None, high: float | None = None) -> dict:
    return {"point": point, "ci_low": low, "ci_high": high, "n": 16, "strata_sizes": [4] * 4}


def detection_artifact(detector: str, offset: float = 0.0) -> dict[str, Any]:
    faults, healthy = fault_slots(), healthy_slots()
    runs = []
    for slot in faults:
        runs.append(
            {
                "run_id": slot["run_id"],
                "slot_id": slot["slot_id"],
                "case_id": slot["case"],
                "align_peak": slot["align_peak"],
                "inclusion_status": "eligible",
                "exclusion_reasons": [],
                "detected": slot["case"] != "C3",
                "detection_delay_seconds": None if slot["case"] == "C3" else 30.0 + offset,
                "false_alarms": 0,
            }
        )
    for slot in healthy:
        runs.append(
            {
                "run_id": slot["run_id"],
                "slot_id": slot["slot_id"],
                "case_id": None,
                "align_peak": False,
                "inclusion_status": "eligible",
                "exclusion_reasons": [],
                "detected": False,
                "detection_delay_seconds": None,
                "false_alarms": 1 if slot["profile"] == "healthy-spike" else 0,
            }
        )
    pooled = {
        "n_runs": 22,
        "n_fault_runs": 16,
        "n_healthy_runs": 6,
        "n_incidents": 15,
        "tp": 12,
        "fp": 3,
        "fn": 4,
        "precision": 0.8,
        "recall": 0.75,
        "f1": 0.774,
    }
    delay = {
        "count": 12,
        "fn": 4,
        "mean_seconds": 30.0 + offset,
        "median_seconds": 30.0 + offset,
        "values_seconds": [30.0 + offset] * 12,
    }
    by_case = {
        case: (
            {**delay, "count": 0, "fn": 4, "mean_seconds": None, "median_seconds": None}
            | {"values_seconds": []}
            if case == "C3"
            else {**delay, "count": 4, "fn": 0, "values_seconds": [30.0 + offset] * 4}
        )
        for case in CASES
    }
    stats = {
        name: {"point": value, "ci_low": value / 2, "ci_high": min(1.0, value * 1.5)}
        for name, value in (
            ("recall", 0.75),
            ("precision", 0.8),
            ("f1", 0.774),
            ("false_alarms_per_hour", 0.25),
            ("fp_per_healthy_hour", 0.7),
            ("healthy_run_fpr", 0.5),
        )
    }
    return {
        "schema": "detection-evaluation-artifact.v1",
        "split": "test",
        "final_test": True,
        "detector": detector,
        "detector_config_version": "detector-e1.v1",
        "incident_config_version": "incident-e1.v1",
        "summary": {
            "pooled": pooled,
            "per_case": {
                case: {
                    "n_fault_runs": 4,
                    "tp": 0 if case == "C3" else 4,
                    "fp": 0,
                    "fn": 4 if case == "C3" else 0,
                    "precision": None if case == "C3" else 1.0,
                    "recall": 0.0 if case == "C3" else 1.0,
                    "f1": None if case == "C3" else 1.0,
                }
                for case in CASES
            },
            "healthy": {
                "n_runs": 6,
                "n_runs_with_fp": 3,
                "healthy_run_fpr": 0.5,
                "fp_incidents": 3,
                "hours": 4.3,
                "fp_per_healthy_hour": 0.7,
                "by_profile": {
                    "normal-mixed": {
                        "n_runs": 3,
                        "n_runs_with_fp": 0,
                        "fp_incidents": 0,
                        "hours": 2.15,
                        "fp_per_healthy_hour": 0.0,
                    },
                    "healthy-spike": {
                        "n_runs": 3,
                        "n_runs_with_fp": 3,
                        "fp_incidents": 3,
                        "hours": 2.15,
                        "fp_per_healthy_hour": 1.395,
                    },
                },
            },
            "peak": {
                "healthy-spike": {"n_runs": 3, "false_alarms": 2, "hours": 0.5, "per_hour": 4.0}
            },
            "detection_delay": {
                **delay,
                "by_case": by_case,
                "by_align_peak": {
                    "false": {**delay, "count": 9},
                    "true": {**delay, "count": 3, "values_seconds": [30.0 + offset] * 3},
                },
            },
            "K": 4,
            "R": {case: 5 for case in CASES},
            "n_slots": 22,
            "eligible_run_ids": [run["run_id"] for run in runs],
            "included_by_quality": {"pass": 20, "partial": 2},
            "excluded_count": 0,
            "replaced_runs": {"test-c2-normal-mixed-r4": ["test-c2-old"]},
        },
        "bootstrap": {"statistics": stats},
        "runs": runs,
        "lineage": {"analysis_code_commit": "f" * 40},
    }


def _hit(method: str, case: str, condition: str) -> bool:
    """Luật giả: engine đúng mọi run trừ C6 ở drop-t; baseline sai ở C3; manual sai ở keep10."""
    if method == "rca-engine":
        return not (condition == "rq4-drop-t" and case == "C6")
    if method == "base-manual-auto":
        return condition != "rq4-trace-keep10"
    return case != "C3"


def rca_artifact(method: str, condition: str) -> dict[str, Any]:
    runs = []
    for slot in fault_slots():
        hit = _hit(method, slot["case"], condition)
        run = {
            "run_id": slot["run_id"],
            "slot_id": None,
            "case_id": slot["case"],
            "repeat_index": slot["repeat_index"],
            "inclusion_status": "eligible",
            "exclusion_reasons": [],
            "end_to_end_top1_hit": hit,
            "predicted_rank": 1 if hit else 3,
        }
        if method == "base-manual-auto":
            run["diagnosis_cost"] = {
                "N_trace": 2,
                "N_metric_query": 1,
                "N_log_query": 0,
                "N_total": 3,
                "T_base_seconds": 0.5,
                "conclusion_correct": hit,
                "correct_at_artifact": 3 if hit else None,
            }
        runs.append(run)
    top1 = sum(run["end_to_end_top1_hit"] for run in runs) / 16
    end_to_end = {"n": 16, "top1": top1, "top3": 1.0, "mrr": top1, "top1_hits": round(top1 * 16)}
    coverage = {
        "eligible_fault_runs": 16,
        "matched_detected_runs": 16,
        "rca_output_runs": 16,
        "insufficient_evidence_runs": 0,
        "rca_output_missing_runs": 0,
        "diagnostic_only_runs": 0,
        "rca_coverage": 1.0,
    }
    summary: dict[str, Any] = {
        "n_runs": 16,
        "n_fault_runs": 16,
        "excluded_count": 0,
        "coverage": coverage,
        "end_to_end": end_to_end,
        "conditional": {**end_to_end, "average_rank": 1.5},
        "owner_level": {"n": 16, "top1_hits": 15, "top1": 0.9375},
        "per_case": {case: {"end_to_end": {"n": 4, "top1_hits": 4, "mrr": 1.0}} for case in CASES},
    }
    if method == "base-manual-auto":
        summary["diagnosis_cost"] = {
            case: {
                "runs": 4,
                "runs_without_cost": 0,
                "correct_runs": 4,
                "incorrect_runs": 0,
                "correct_at_artifact": {"n": 4, "median": 3.0, "min": 3, "max": 3},
                "artifacts_to_conclusion_correct": {"n": 4, "median": 3.0, "min": 3, "max": 4},
                "artifacts_to_conclusion_incorrect": {
                    "n": 0,
                    "median": None,
                    "min": None,
                    "max": None,
                },
                "t_base_seconds_correct": {"n": 4, "median": 0.5, "min": 0.4, "max": 0.6},
            }
            for case in CASES
        }
    artifact: dict[str, Any] = {
        "schema": "rca-evaluation-artifact.v1",
        "final_test": True,
        "model": {"name": method, "version": f"{method}.v1"},
        "statistics": {
            "variant": {
                scope: {
                    metric: ci(top1, top1 - 0.1, min(1.0, top1 + 0.1))
                    for metric in ("top1", "top3", "mrr")
                }
                for scope in ("end_to_end", "conditional")
            }
        },
        "summary": summary,
        "runs": runs,
    }
    if method == "rca-engine":
        reference = {
            "end_to_end": {"n": 16, "top1": 0.125, "top3": 0.3125, "mrr": 0.3, "top1_hits": 2},
            "coverage": coverage,
        }
        artifact["references"] = {
            "random_ranking_reference": {
                **reference,
                "expectation": {"top1": 0.1, "top3": 0.3, "mrr": 0.2929, "average_rank": 5.5},
            },
            "constant_ranking_reference": reference,
        }
    return artifact


def comparison(key_prefix: str, rows: dict[str, tuple[int, int, int, float, float]]) -> dict:
    """`rows`: tên → (n_pairs, b, c, p, p_holm) theo schema `rca-comparison.v1`."""
    return {
        "schema": "rca-comparison.v1",
        "final_test": True,
        "comparisons": {
            f"{key_prefix}-{name}": {
                "n_pairs": n,
                "primary_only_top1": b,
                "other_only_top1": c,
                "mcnemar_p": p,
                "mcnemar_p_holm": p_holm,
                "mrr_difference": {
                    "point": 0.25,
                    "ci_low": 0.05,
                    "ci_high": 0.45,
                    "n": n,
                    "strata_sizes": [4] * 4,
                    "status": "ok",
                },
            }
            for name, (n, b, c, p, p_holm) in rows.items()
        },
    }


def variants(conditions: tuple[str, ...], family: str) -> dict[str, Any]:
    body = {}
    for index, condition in enumerate(conditions):
        body[condition] = {
            "n_pairs": 16,
            "reference": {"top1": 1.0, "top3": 1.0, "mrr": 1.0},
            "variant": {"top1": 0.75, "top3": 1.0, "mrr": 0.8},
            "reference_side": {"rca_coverage": 1.0, "conditional_average_rank": 1.0},
            "variant_side": {"rca_coverage": 0.875, "conditional_average_rank": 1.5},
            "reference_only_top1": 4 + index,
            "variant_only_top1": 0,
            "variant_status_counts": {"ranked": 14, "insufficient_evidence": 2},
            "delta_ci": {metric: ci(-0.25, -0.45, -0.05) for metric in ("top1", "top3", "mrr")},
            "per_case": {
                case: {"n_pairs": 4, "delta_top1": -0.25, "delta_mrr": -0.2} for case in CASES
            },
            "mcnemar_p": 0.0625,
            "mcnemar_p_holm": 0.125 if index else 0.008,
        }
    return {
        "schema": "rca-variant-comparison.v1",
        "final_test": True,
        "holm_family": {"name": family, "size": len(conditions)},
        "conditions": body,
    }


def realism(slot: dict[str, Any], passed_v2: bool) -> dict[str, Any]:
    checks = {
        name: "đạt" if name != "duration_ks_d" else "không đạt"
        for name in (
            "action_mix_jsd",
            "actions_per_session_ks_d",
            "actions_per_session_median_rel",
            "duration_ks_d",
            "duration_median_rel",
            "think_ks_d",
            "think_median_rel",
        )
    }
    return {
        "sources": {
            slot["slot_id"]: {
                "run_id": slot["run_id"],
                "sessions": 400,
                "checks": checks,
                "passed": False,
                "v2": {"score": 900 if passed_v2 else 990, "tau": 950.0, "passed": passed_v2},
            }
        }
    }


def write_tree(root: Path, *, e3_remaining: dict[str, dict] | None = None) -> tuple[Path, Path]:
    """Ghi cây fixture; trả (thư mục final-test-v1, đường dẫn dataset)."""

    def put(rel: str, data: Any) -> None:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    root.mkdir(parents=True, exist_ok=True)
    dataset = root.parent / "dataset-v1.json"
    dataset.write_text(
        json.dumps({"slots": fault_slots() + healthy_slots()}, ensure_ascii=False),
        encoding="utf-8",
    )
    for offset, detector in enumerate(DETECTORS):
        put(f"e1/{detector}.json", detection_artifact(detector, float(offset)))
    for condition in ("rq4-full", *E3):
        put(f"rca/{condition}/detection.json", detection_artifact("fused"))
        for method in METHODS:
            put(f"rca/{condition}/{method}.json", rca_artifact(method, condition))
    put("rca/e5-detector-robust-z/detection.json", detection_artifact("robust_z", 5.0))
    put(
        "compare/e2-main.json",
        comparison(
            "rq4-full",
            {
                "static-threshold": (16, 9, 1, 0.02, 0.01),
                "max-anomaly": (16, 1, 9, 0.02, 0.01),
                "simplerca": (16, 4, 0, 0.125, 0.25),
                "baro": (16, 0, 0, 1.0, 1.0),
            },
        ),
    )
    put(
        "compare/e2-descriptive.json",
        comparison(
            "rq4-full",
            {
                "base-manual-auto": (16, 0, 0, 1.0, 1.0),
                "earliest-anomaly": (16, 4, 0, 0.125, 0.25),
                "graph-aware-simple": (16, 4, 0, 0.125, 0.25),
            },
        ),
    )
    family = comparison(
        "x", {"keep10": (16, 16, 0, 0.00003, 0.00006), "drop-t": (16, 0, 4, 0.125, 0.125)}
    )["comparisons"]
    put(
        "compare/e3-family.json",
        {
            "schema": "rca-comparison-family.v1",
            "family": "e3-engine-vs-manual",
            "final_test": True,
            "hypotheses": {
                "e3-trace-keep10": family["x-keep10"],
                "e3-drop-t": family["x-drop-t"],
            },
        },
    )
    for method in ("rca-engine", "base-manual-auto", "simplerca", "baro"):
        put(f"compare/e3-variants-{method}.json", variants(E3, "e3-telemetry"))
    put("compare/e5.json", variants(E5, "e5-ablation"))
    put(
        "compare/e4-engine.json",
        {
            "schema": "e4-engine-cost.v1",
            "runs": [
                {
                    "run_id": slot["run_id"],
                    "case_id": slot["case"],
                    "incident_id": "inc-1",
                    "evidence_top1": 2 + slot["repeat_index"],
                    "T_engine_seconds": 9.0,
                }
                for slot in fault_slots()
            ],
            "not_counted": [],
        },
    )
    for index, slot in enumerate(fault_slots() + healthy_slots()):
        put(f"sanity/realism/{slot['run_id']}.json", realism(slot, passed_v2=index != 0))
    for condition, data in (e3_remaining or {}).items():
        put(f"compare/e3-remaining/{condition}.json", data)
    return root, dataset
