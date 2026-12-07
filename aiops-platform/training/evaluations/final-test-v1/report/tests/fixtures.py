"""Cây `final-test-v1/` dựng tay (số giả) theo schema của harness tại commit freeze.

Không chép từ artifact thật: mọi số là giá trị chọn để test kiểm đúng trường và đúng câu chữ. Các
trường cạnh nhau mang giá trị khác nhau, để đọc nhầm trường thì test thấy số sai.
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
V1_CHECKS = (
    "action_mix_jsd",
    "actions_per_session_ks_d",
    "actions_per_session_median_rel",
    "duration_ks_d",
    "duration_median_rel",
    "think_ks_d",
    "think_median_rel",
)
#: Run của engine ở rq4-full: insufficient_evidence (có incident, không ranking), không matched.
INSUFFICIENT_RUN = ("C4", 3)
UNMATCHED_RUN = ("C4", 4)


def fault_slots() -> list[dict[str, Any]]:
    slots = []
    for repeat in (5, 4, 3, 2):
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
                    "replaced_run_ids": ["test-c2-old"] if (case, repeat) == ("C2", 4) else [],
                }
            )
    return slots


def healthy_slots() -> list[dict[str, Any]]:
    slots = []
    for profile in ("healthy-spike", "normal-mixed"):
        for number in (1, 2, 3):
            slots.append(
                {
                    "slot_id": f"test-healthy-{profile}-{number}",
                    "split": "test",
                    "profile": profile,
                    "case": None,
                    "repeat_index": None,
                    "align_peak": False,
                    "run_id": f"test-healthy-{profile}-run{number}",
                    "replaced_run_ids": [],
                }
            )
    return slots


def ci(point: float | None, low: float | None = None, high: float | None = None) -> dict:
    return {"point": point, "ci_low": low, "ci_high": high, "n": 16, "strata_sizes": [4] * 4}


def _delay(values: list[float], runs: int) -> dict[str, Any]:
    """Khối độ trễ của `runs` fault run, trong đó `values` là độ trễ của run phát hiện được."""
    ordered = sorted(values)
    middle = len(ordered) // 2
    if not ordered:
        median = None
    elif len(ordered) % 2:
        median = ordered[middle]
    else:
        median = (ordered[middle - 1] + ordered[middle]) / 2
    return {
        "count": len(values),
        "fn": runs - len(values),
        "mean_seconds": round(sum(values) / len(values), 4) if values else None,
        "median_seconds": median,
        "values_seconds": values,
    }


def detection_artifact(detector: str, offset: int = 0, *, fault_only: bool = False) -> dict:
    """Detection artifact; `fault_only` cho tập run RCA (16 fault run, không run khỏe)."""
    faults, healthy = fault_slots(), [] if fault_only else healthy_slots()
    runs = []
    values_by_case: dict[str, list[float]] = {case: [] for case in CASES}
    by_peak: dict[bool, list[float]] = {True: [], False: []}
    for slot in faults:
        detected = slot["case"] != "C3"
        lag = 20.0 + 10 * CASES.index(slot["case"]) + slot["repeat_index"] ** 2 + offset
        if detected:
            values_by_case[slot["case"]].append(lag)
            by_peak[slot["align_peak"]].append(lag)
        runs.append(
            {
                "run_id": slot["run_id"],
                "slot_id": slot["slot_id"],
                "case_id": slot["case"],
                "align_peak": slot["align_peak"],
                "inclusion_status": "eligible",
                "exclusion_reasons": [],
                "detected": detected,
                "detection_delay_seconds": lag if detected else None,
                "false_alarms": 0,
            }
        )
    for number, slot in enumerate(healthy):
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
                "false_alarms": number + 1 if slot["profile"] == "healthy-spike" else 0,
            }
        )
    tp, fn = 12 - offset, 4 + offset
    fp = 3 + 3 * offset
    pooled = {
        "n_runs": len(runs),
        "n_fault_runs": 16,
        "n_healthy_runs": len(healthy),
        "n_incidents": tp + fp,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(tp / (tp + fp), 4),
        "recall": round(tp / 16, 4),
        "f1": round(2 * tp / (2 * tp + fp + fn), 4),
    }
    every = [value for case in CASES for value in values_by_case[case]]
    stats = {
        name: {"point": value, "ci_low": round(value * 0.5, 4), "ci_high": round(value * 1.25, 4)}
        for name, value in (
            ("recall", pooled["recall"]),
            ("precision", pooled["precision"]),
            ("f1", pooled["f1"]),
            ("false_alarms_per_hour", 0.25 + offset / 100),
            ("fp_per_healthy_hour", 0.7 + offset / 100),
            ("healthy_run_fpr", 0.5 + offset / 100),
        )
    }
    return {
        "schema": "detection-evaluation-artifact.v1",
        "split": "test",
        "final_test": True,
        "detector": detector,
        "detector_config_version": f"detector-{detector}.v1",
        "incident_config_version": "incident-e1.v1",
        "summary": {
            "pooled": pooled,
            "per_case": {
                case: {
                    "n_fault_runs": 4,
                    "tp": 0 if case == "C3" else 4 - index % 2,
                    "fp": index,
                    "fn": 4 if case == "C3" else index % 2,
                    "precision": None if case == "C3" else round(0.9 - index / 20, 4),
                    "recall": 0.0 if case == "C3" else round(0.8 - index / 20, 4),
                    "f1": None if case == "C3" else round(0.7 - index / 20, 4),
                }
                for index, case in enumerate(CASES)
            },
            "healthy": {
                "n_runs": len(healthy),
                "n_runs_with_fp": 3,
                "healthy_run_fpr": 0.5,
                "fp_incidents": 6,
                "hours": 4.3,
                "fp_per_healthy_hour": 1.395,
                "by_profile": {
                    "normal-mixed": {
                        "n_runs": 3,
                        "n_runs_with_fp": 0,
                        "fp_incidents": 0,
                        "hours": 2.1,
                        "fp_per_healthy_hour": 0.0,
                    },
                    "healthy-spike": {
                        "n_runs": 3,
                        "n_runs_with_fp": 2,
                        "fp_incidents": 6,
                        "hours": 2.2,
                        "fp_per_healthy_hour": 2.727,
                    },
                },
            },
            "peak": {
                "healthy-spike": {"n_runs": 3, "false_alarms": 5, "hours": 0.5, "per_hour": 10.0}
            },
            "detection_delay": {
                **_delay(every, 16),
                "by_case": {case: _delay(values_by_case[case], 4) for case in CASES},
                "by_align_peak": {
                    "false": _delay(by_peak[False], 12),
                    "true": _delay(by_peak[True], 4),
                },
            },
            "K": 4,
            "R": {case: 5 + index for index, case in enumerate(CASES)},
            "n_slots": len(runs),
            "eligible_run_ids": sorted(run["run_id"] for run in runs),
            "included_by_quality": {"pass": len(runs) - 2, "partial": 2},
            "excluded_count": 0,
            "excluded_by_reason": {},
            "replaced_runs": {} if fault_only else {"test-c2-normal-mixed-r4": ["test-c2-old"]},
        },
        "bootstrap": {"statistics": stats},
        "runs": runs,
        "lineage": {"analysis_code_commit": "f" * 40},
    }


#: Run mỗi baseline trượt Top-1 (mọi điều kiện), để b, c của E2 khác nhau giữa các baseline.
BASELINE_MISSES = {
    "static-threshold": lambda case, repeat: case == "C3",
    "max-anomaly": lambda case, repeat: (case, repeat) == ("C2", 2),
    "simplerca": lambda case, repeat: case == "C3" or (case, repeat) == ("C6", 5),
    "baro": lambda case, repeat: (case, repeat) in (INSUFFICIENT_RUN, UNMATCHED_RUN),
    "earliest-anomaly": lambda case, repeat: case in ("C2", "C3"),
    "graph-aware-simple": lambda case, repeat: case == "C6",
}
#: (n_pairs, b, c) của engine so với từng phương pháp ở rq4-full, đếm tay từ `_hit`
#: (engine trượt C4 r3, C4 r4).
E2_COUNTS = {
    "static-threshold": (16, 4, 2),
    "max-anomaly": (16, 1, 2),
    "simplerca": (16, 5, 2),
    "baro": (16, 0, 0),
    "base-manual-auto": (16, 1, 2),
    "earliest-anomaly": (16, 8, 2),
    "graph-aware-simple": (16, 4, 2),
}


def _hit(method: str, case: str, repeat: int, condition: str) -> bool:
    """Luật giả: mỗi điều kiện E3 cho b, c khác nhau giữa engine và base-manual-auto."""
    if method == "rca-engine":
        if condition == "rq4-full" and (case, repeat) in (INSUFFICIENT_RUN, UNMATCHED_RUN):
            return False
        if condition == "rq4-drop-m" and (case, repeat) == ("C2", 2):
            return False
        return not (condition == "rq4-drop-t" and case == "C6")
    if method == "base-manual-auto":
        if condition == "rq4-full":
            return (case, repeat) != ("C2", 2)
        if condition == "rq4-trace-keep50":
            return case not in ("C2", "C3")
        return condition != "rq4-trace-keep10"
    return not BASELINE_MISSES[method](case, repeat)


def artifact_id(method: str, condition: str) -> str:
    return f"rca-eval-{condition}-{method}"


def rca_artifact(method: str, condition: str) -> dict[str, Any]:
    method_index = METHODS.index(method)
    runs = []
    for slot in fault_slots():
        key = (slot["case"], slot["repeat_index"])
        hit = _hit(method, slot["case"], slot["repeat_index"], condition)
        engine_full = method == "rca-engine" and condition == "rq4-full"
        unmatched = engine_full and key == UNMATCHED_RUN
        insufficient = engine_full and key == INSUFFICIENT_RUN
        ranked = not (unmatched or insufficient)
        verdict = None if unmatched else ("insufficient_evidence" if insufficient else "ranked")
        run = {
            "run_id": slot["run_id"],
            "slot_id": None,
            "case_id": slot["case"],
            "repeat_index": slot["repeat_index"],
            "inclusion_status": "eligible",
            "exclusion_reasons": [],
            "matched_incident_id": None if unmatched else f"inc-{slot['run_id']}",
            "verdict": verdict,
            "ranking_produced": ranked,
            "end_to_end_top1_hit": hit,
            "predicted_rank": (1 if hit else 2 + method_index) if ranked else None,
        }
        if method == "base-manual-auto":
            run["diagnosis_cost"] = {
                "N_trace": 2 * slot["repeat_index"],
                "N_metric_query": 1,
                "N_log_query": 2,
                "N_total": 2 * slot["repeat_index"] + 3,
                "T_base_seconds": 0.5,
                "conclusion_correct": hit,
                "correct_at_artifact": 2 * slot["repeat_index"] + 2 if hit else None,
            }
        runs.append(run)
    hits = sum(run["end_to_end_top1_hit"] for run in runs)
    top1 = hits / 16
    end_to_end = {
        "n": 16,
        "top1": top1,
        "top3": round(min(1.0, top1 + 0.05), 4),
        "mrr": round(top1 + 0.03, 4),
        "top1_hits": hits,
    }
    coverage = {
        "eligible_fault_runs": 16,
        "matched_detected_runs": 15,
        "rca_output_runs": 12,
        "insufficient_evidence_runs": 2,
        "rca_output_missing_runs": 1,
        "diagnostic_only_runs": 3,
        "rca_coverage": 0.75,
    }
    per_case = {
        case: {
            "end_to_end": {"n": 4, "top1_hits": 4 - index, "mrr": round(0.9 - index / 10, 4)},
        }
        for index, case in enumerate(CASES)
    }
    summary: dict[str, Any] = {
        "n_runs": 18,
        "n_fault_runs": 17,
        "excluded_count": 1,
        "excluded_by_reason": {"quality_fail": ["test-old-run"]},
        "diagnostic_only_count": 3,
        "diagnostic_only_by_reason": {"window_outside": ["test-d1", "test-d2", "test-d3"]},
        "coverage": coverage,
        "end_to_end": end_to_end,
        "conditional": {**end_to_end, "n": 13, "average_rank": 1.5 + method_index / 10},
        "owner_level": {"n": 13, "top1_hits": 11, "top3_hits": 12, "top1": 0.846},
        "per_case": per_case,
    }
    if method == "base-manual-auto":
        summary["diagnosis_cost"] = {
            case: {
                "runs": 4,
                "runs_without_cost": index,
                "correct_runs": 3,
                "incorrect_runs": 1,
                "correct_at_artifact": {"n": 3, "median": 3.0, "min": 2, "max": 5},
                "artifacts_to_conclusion_correct": {"n": 3, "median": 4.0, "min": 3, "max": 6},
                "artifacts_to_conclusion_incorrect": {
                    "n": 1 if case != "C6" else 0,
                    "median": 7.0 if case != "C6" else None,
                    "min": 7 if case != "C6" else None,
                    "max": 8 if case != "C6" else None,
                },
                "t_base_seconds_correct": {"n": 3, "median": 0.5, "min": 0.4, "max": 0.6},
            }
            for index, case in enumerate(CASES)
        }
    artifact: dict[str, Any] = {
        "schema": "rca-evaluation-artifact.v1",
        "final_test": True,
        "analysis_variant_id": f"{condition}-{method}",
        "evaluation_artifact_id": artifact_id(method, condition),
        "evaluation_config_version": "rca-evaluation.v1",
        "candidate_set_version": "service-candidates.v1",
        "model": {"name": method, "version": "1", "config_ref": f"{method}.v1#{method}:abc"},
        "statistics": {
            "variant": {
                scope: {
                    metric: ci(point, round(point - 0.1, 4), round(min(1.0, point + 0.05), 4))
                    for metric, point in (
                        ("top1", end_to_end["top1"]),
                        ("top3", end_to_end["top3"]),
                        ("mrr", end_to_end["mrr"]),
                    )
                }
                for scope in ("end_to_end", "conditional")
            }
        },
        "summary": summary,
        "runs": runs,
    }
    if method == "rca-engine":

        def reference(top1_hits: int) -> dict[str, Any]:
            return {
                "end_to_end": {
                    "n": 16,
                    "top1": top1_hits / 16,
                    "top3": 0.3125,
                    "mrr": 0.3,
                    "top1_hits": top1_hits,
                },
                "coverage": coverage,
                "per_case": {
                    case: {"end_to_end": {"n": 4, "top1_hits": index, "mrr": 0.1 + index / 100}}
                    for index, case in enumerate(CASES)
                },
            }

        artifact["references"] = {
            "random_ranking_reference": {
                **reference(2),
                "expectation": {"top1": 0.1, "top3": 0.3, "mrr": 0.2929, "average_rank": 5.5},
            },
            "constant_ranking_reference": reference(3),
        }
    return artifact


def comparison(
    condition: str, rows: dict[str, tuple[int, int, int, float, float]], *, primary: str = ""
) -> dict:
    """`rows`: tên phương pháp → (n_pairs, b, c, p, p_holm) theo schema `rca-comparison.v1`."""
    return {
        "schema": "rca-comparison.v1",
        "primary": f"{condition}-rca-engine",
        "primary_artifact_id": primary or artifact_id("rca-engine", condition),
        "final_test": True,
        "comparisons": {
            f"{condition}-{name}": {
                "n_pairs": n,
                "primary_only_top1": b,
                "other_only_top1": c,
                "mcnemar_p": p,
                "mcnemar_p_holm": p_holm,
                "mrr_difference": {
                    "point": 0.25 + index / 100,
                    "ci_low": 0.05 + index / 100,
                    "ci_high": 0.45 + index / 100,
                    "n": n,
                    "strata_sizes": [4] * 4,
                    "status": "ok",
                },
            }
            for index, (name, (n, b, c, p, p_holm)) in enumerate(rows.items())
        },
    }


def variants(method: str, conditions: tuple[str, ...], family: str) -> dict[str, Any]:
    body = {}
    for index, condition in enumerate(conditions):
        body[condition] = {
            "n_pairs": 16,
            "reference": {"top1": 1.0, "top3": 1.0, "mrr": 1.0},
            "variant": {"top1": 0.75, "top3": 0.875, "mrr": 0.8},
            "reference_side": {
                "artifact_id": artifact_id(method, "rq4-full"),
                "rca_coverage": 1.0,
                "conditional_average_rank": 1.25,
            },
            "variant_side": {
                "artifact_id": artifact_id(method, condition),
                "rca_coverage": 0.875,
                "conditional_average_rank": 1.5,
            },
            "reference_only_top1": 4 + index,
            "variant_only_top1": 0,
            "variant_status_counts": {"ranked": 14, "insufficient_evidence": 2},
            "delta_ci": {
                "top1": ci(-0.25, -0.45, -0.05),
                "top3": ci(-0.125, -0.3, 0.0),
                "mrr": ci(-0.2, -0.35, -0.04),
            },
            "per_case": {
                case: {
                    "n_pairs": 4,
                    "delta_top1": -0.25 * (case_index + 1) / 4,
                    "delta_mrr": -0.1 - case_index / 100,
                }
                for case_index, case in enumerate(CASES)
            },
            "mcnemar_p": 0.03 if index else 0.0016,
            "mcnemar_p_holm": 0.125 if index else 0.008,
        }
    return {
        "schema": "rca-variant-comparison.v1",
        "final_test": True,
        "method": {"analyst_kind": "x", "name": method, "version": "1"},
        "reference_condition": "rq4-full",
        "reference_artifact_id": artifact_id(method, "rq4-full"),
        "holm_family": {"name": family, "size": len(conditions), "conditions": sorted(conditions)},
        "conditions": body,
    }


def family_artifact() -> dict[str, Any]:
    # p thô và p Holm nằm hai phía 0,05 ở drop-t: đọc nhầm p thô thì kết luận thành ngược hướng.
    rows = comparison("x", {"keep10": (16, 12, 1, 0.003, 0.006), "drop-t": (16, 0, 4, 0.03, 0.06)})[
        "comparisons"
    ]
    hypotheses = {}
    for key, condition, row in (
        ("e3-trace-keep10", "rq4-trace-keep10", rows["x-keep10"]),
        ("e3-drop-t", "rq4-drop-t", rows["x-drop-t"]),
    ):
        hypotheses[key] = {
            **row,
            "condition": condition,
            "primary": "rca-engine",
            "other": "base-manual-auto",
            "primary_artifact_id": artifact_id("rca-engine", condition),
            "other_artifact_id": artifact_id("base-manual-auto", condition),
        }
    return {
        "schema": "rca-comparison-family.v1",
        "family": "e3-engine-vs-manual",
        "final_test": True,
        "holm_family_size": 2,
        "hypotheses": hypotheses,
    }


def e4_engine() -> dict[str, Any]:
    runs = []
    for slot in fault_slots():
        key = (slot["case"], slot["repeat_index"])
        row = {"run_id": slot["run_id"], "case_id": slot["case"]}
        if key == UNMATCHED_RUN:
            row["incident_id"] = None
        else:
            row["incident_id"] = f"inc-{slot['run_id']}"
            row["evidence_top1"] = 0 if key == INSUFFICIENT_RUN else 10 + slot["repeat_index"]
            row["T_engine_seconds"] = 9.0
        runs.append(row)
    return {"schema": "e4-engine-cost.v1", "source": "x", "runs": runs, "not_counted": []}


def realism(slot: dict[str, Any], index: int) -> dict[str, Any]:
    checks = {name: "không đạt" if name == "duration_ks_d" else "đạt" for name in V1_CHECKS}
    rows: dict[str, Any] = {
        name: round(0.01 * (number + 1) + index / 1000, 4) for number, name in enumerate(V1_CHECKS)
    }
    rows["duration_ks_d"] = 0.2
    rows.update(hurst={"source": 0.7, "reference": 0.8})
    return {
        "thresholds": {"jsd": 0.05, "ks_d": 0.1, "median_rel": 0.1},
        "sources": {
            slot["run_id"]: {
                "run_id": slot["run_id"],
                "sessions": 400 + index,
                "checks": checks,
                "rows": rows,
                "passed": False,
                # Điểm v2 là thứ hạng chuẩn hóa trong [0, 1]; run đầu có điểm đúng bằng 1.
                "v2": {
                    "score": 1 if index == 0 else round(0.6 + index / 100, 3),
                    "tau": 0.987,
                    "passed": index != 0,
                },
            }
        },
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
        put(f"e1/{detector}.json", detection_artifact(detector, offset))
    for condition in ("rq4-full", *E3):
        put(f"rca/{condition}/detection.json", detection_artifact("fused", fault_only=True))
        for method in METHODS:
            put(f"rca/{condition}/{method}.json", rca_artifact(method, condition))
    for condition in E5:
        put(f"rca/{condition}/rca-engine.json", rca_artifact("rca-engine", condition))
    put(
        "rca/e5-detector-robust-z/detection.json",
        detection_artifact("robust_z", 2, fault_only=True),
    )
    (root / "sanity").mkdir(parents=True, exist_ok=True)
    (root / "sanity" / "rca-runs.txt").write_text(
        "".join(f"{slot['run_id']}\n" for slot in fault_slots()), encoding="utf-8"
    )
    put(
        "compare/e2-main.json",
        comparison(
            "rq4-full",
            {
                name: (*E2_COUNTS[name], p, p_holm)
                for name, p, p_holm in (
                    ("static-threshold", 0.02, 0.01),
                    ("max-anomaly", 0.021, 0.011),
                    ("simplerca", 0.125, 0.25),
                    ("baro", 1.0, 1.0),
                )
            },
        ),
    )
    put(
        "compare/e2-descriptive.json",
        comparison(
            "rq4-full",
            {
                name: (*E2_COUNTS[name], p, p_holm)
                for name, p, p_holm in (
                    ("base-manual-auto", 1.0, 1.0),
                    ("earliest-anomaly", 0.125, 0.25),
                    ("graph-aware-simple", 0.0625, 0.25),
                )
            },
        ),
    )
    put("compare/e3-family.json", family_artifact())
    for method in ("rca-engine", "base-manual-auto", "simplerca", "baro"):
        put(f"compare/e3-variants-{method}.json", variants(method, E3, "e3-telemetry"))
    put("compare/e5.json", variants("rca-engine", E5, "e5-ablation"))
    put("compare/e4-engine.json", e4_engine())
    for index, slot in enumerate(fault_slots() + healthy_slots()):
        put(f"sanity/realism/{slot['run_id']}.json", realism(slot, index))
    for condition, data in (e3_remaining or {}).items():
        put(f"compare/e3-remaining/{condition}.json", data)
    return root, dataset
