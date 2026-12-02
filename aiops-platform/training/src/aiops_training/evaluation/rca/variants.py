"""So ghép cặp giữa biến thể phân tích và họ phép so khai báo trước (`rca-comparison.v1`).

- `compare_variants`: một phương pháp, artifact mốc (`rq4-full`) so với từng biến thể đã khai báo:
  E3 (điều kiện telemetry suy giảm, evaluation-protocol-v1 mục 13.3–13.5) và E5 (ablation cấu hình
  RCA hoặc detector, mục 10–12). Cặp là eligible fault run của mốc; biến thể không có kết quả dùng
  được là miss end-to-end (mục 13.5). Kiểm "chỉ một yếu tố khác" theo `factor` của điều kiện.
- `compare_family`: họ giả thuyết khai báo trước (ví dụ E3 engine so với `base-manual-auto` ở hai
  điều kiện), mỗi giả thuyết so hai phương pháp trong cùng điều kiện bằng `paired_methods`, Holm
  xuyên cả họ (mục 20.7).

CI và p chỉ tính khi `final_test` (như `rca-evaluation.v1`); ngoài split test chỉ báo số đếm.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..detection.config import TRAINING_ROOT, portable_path
from ..detection.harness import QUALITY_FROM_ARTIFACT
from .config import RcaEvaluationConfig
from .harness import RcaEvaluationError, eligible_fault_rows, paired_methods
from .metrics import DIAGNOSTIC_ONLY, ELIGIBLE
from .stats import holm, mcnemar_exact, paired_difference_ci

DEFAULT_COMPARISON_CONFIG = TRAINING_ROOT / "configs" / "rca-comparison-v1.json"
VARIANT_SCHEMA = "rca-variant-comparison.v1"
FAMILY_SCHEMA = "rca-comparison-family.v1"
FACTORS = ("telemetry", "rca_config", "detector")
#: (khóa báo cáo, khóa giá trị của cặp)
_METRICS = (("top1", "top1"), ("top3", "top3"), ("mrr", "rr"))


@dataclass(frozen=True)
class Hypothesis:
    """`primary`/`other` là `model.name`; `*_analyst_kind` dùng khi artifact của điều kiện không có
    prediction nào (không có `model`, mọi run là miss)."""

    id: str
    condition: str
    primary: str
    other: str
    primary_analyst_kind: str
    other_analyst_kind: str


@dataclass(frozen=True)
class ComparisonConfig:
    version: str
    path: Path
    sha256: str
    evaluation_config_version: str
    reference_condition: str
    conditions: dict[str, str]
    families: dict[str, tuple[Hypothesis, ...]]


def load_comparison_config(path: Path = DEFAULT_COMPARISON_CONFIG) -> ComparisonConfig:
    raw = path.read_bytes()
    data = json.loads(raw)
    conditions = {name: entry["factor"] for name, entry in data["conditions"].items()}
    for name, factor in conditions.items():
        if factor not in FACTORS:
            raise RcaEvaluationError(
                f"{path}: điều kiện {name} có factor {factor!r} ngoài {FACTORS}"
            )
    reference = data["reference_condition"]
    if reference in conditions:
        raise RcaEvaluationError(f"{path}: reference_condition {reference} không được là biến thể")
    families: dict[str, tuple[Hypothesis, ...]] = {}
    for family, entry in data["families"].items():
        hypotheses = tuple(Hypothesis(**item) for item in entry["hypotheses"])
        ids = [item.id for item in hypotheses]
        if not hypotheses or len(set(ids)) != len(ids):
            raise RcaEvaluationError(f"{path}: họ {family} rỗng hoặc trùng id giả thuyết")
        for item in hypotheses:
            if item.condition != reference and item.condition not in conditions:
                raise RcaEvaluationError(f"{path}: {item.id} dùng điều kiện chưa khai báo")
            if item.primary == item.other:
                raise RcaEvaluationError(f"{path}: {item.id} so một phương pháp với chính nó")
        families[family] = hypotheses
    return ComparisonConfig(
        version=data["rca_comparison_config_version"],
        path=path,
        sha256=hashlib.sha256(raw).hexdigest(),
        evaluation_config_version=data["evaluation_config_version"],
        reference_condition=reference,
        conditions=conditions,
        families=families,
    )


def _model(artifact: dict[str, Any], label: str) -> dict[str, str]:
    model = artifact.get("model")
    if not isinstance(model, dict):
        raise RcaEvaluationError(f"{label}: artifact không có model (không prediction nào hợp lệ)")
    return model


def _check_common(
    reference: dict[str, Any],
    variant: dict[str, Any],
    comparison: ComparisonConfig,
    label: str,
) -> None:
    for artifact in (reference, variant):
        if artifact["evaluation_config_version"] != comparison.evaluation_config_version:
            raise RcaEvaluationError(
                f"{label}: evaluation config {artifact['evaluation_config_version']} khác "
                f"{comparison.evaluation_config_version} của {comparison.version}"
            )
    for key in ("evaluation_config", "candidates_config"):
        if variant["lineage"][key]["sha256"] != reference["lineage"][key]["sha256"]:
            raise RcaEvaluationError(f"{label}: khác {key} của artifact mốc")
    if bool(variant["final_test"]) != bool(reference["final_test"]):
        raise RcaEvaluationError(f"{label}: khác final_test với artifact mốc")
    if variant["analyst_kind"] != reference["analyst_kind"]:
        raise RcaEvaluationError(f"{label}: khác analyst_kind với artifact mốc")


def _without_predictions(artifact: dict[str, Any], label: str) -> bool:
    """Artifact không có `model` vì không đọc được prediction nào (ví dụ biến thể làm detector
    không ra incident matched): hợp lệ, mọi run là miss. Có prediction mà không có `model` thì
    không xác định được phương pháp, từ chối."""
    if isinstance(artifact.get("model"), dict):
        return False
    for row in artifact["runs"]:
        if row["case_id"] is not None and "prediction_artifact_ref" in (row.get("lineage") or {}):
            raise RcaEvaluationError(
                f"{label}: {row['run_id']} có prediction nhưng artifact không có model"
            )
    return True


def _check_factor(
    reference: dict[str, Any], variant: dict[str, Any], factor: str, label: str
) -> bool:
    """Chỉ đúng yếu tố đã khai báo được khác (mục 13.3 cho telemetry). Trả False khi biến thể
    không có prediction nào nên không kiểm được `model` (phương pháp chỉ khớp theo
    `analyst_kind`)."""
    ref_model = _model(reference, label)
    unverified = _without_predictions(variant, label)
    var_model = ref_model if unverified else _model(variant, label)
    if ref_model["name"] != var_model["name"]:
        raise RcaEvaluationError(
            f"{label}: khác phương pháp ({ref_model['name']} / {var_model['name']})"
        )
    ref_det = reference["lineage"]["detection_artifact"]
    var_det = variant["lineage"]["detection_artifact"]
    same_detection = ref_det["sha256"] == var_det["sha256"]
    same_detector = (ref_det.get("detector"), ref_det.get("detector_config_version")) == (
        var_det.get("detector"),
        var_det.get("detector_config_version"),
    )
    same_incident = ref_det.get("incident_config_version") == var_det.get("incident_config_version")
    same_config = ref_model["config_ref"] == var_model["config_ref"]
    if factor == "telemetry":
        if not (same_config and same_detector and same_incident):
            raise RcaEvaluationError(
                f"{label}: biến thể telemetry phải cùng model.config_ref, detector, incident config"
            )
        if same_detection:
            raise RcaEvaluationError(
                f"{label}: cùng detection artifact với mốc, không phải biến thể"
            )
        for row in variant["runs"]:
            if row["case_id"] is not None and (
                row.get("telemetry_quality_source") != QUALITY_FROM_ARTIFACT
            ):
                raise RcaEvaluationError(
                    f"{label}: {row['run_id']}: detection của biến thể phải chấm với quality "
                    "report của chính artifact suy giảm (evaluate-detection --quality-reports)"
                )
    elif factor == "rca_config":
        if not same_detection:
            raise RcaEvaluationError(f"{label}: ablation RCA phải cùng detection artifact với mốc")
        if same_config and not unverified:
            raise RcaEvaluationError(f"{label}: model.config_ref trùng mốc, không có gì bị tắt")
    elif factor == "detector":
        if not (same_config and same_incident):
            raise RcaEvaluationError(
                f"{label}: biến thể detector phải cùng model.config_ref và incident config"
            )
        if same_detector:
            raise RcaEvaluationError(f"{label}: cùng detector với mốc, không phải biến thể")
    return not unverified


def _rate(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def _pair_condition(
    reference: dict[str, Any],
    variant: dict[str, Any],
    evaluation: RcaEvaluationConfig,
    label: str,
) -> dict[str, Any]:
    ref_rows = eligible_fault_rows(reference)
    var_rows = {row["run_id"]: row for row in variant["runs"] if row["case_id"] is not None}
    missing: dict[str, list[str]] = {}
    pairs: list[tuple[str, str, dict[str, float], dict[str, float]]] = []
    for run_id, row in sorted(ref_rows.items()):
        theirs = var_rows.get(run_id)
        truth = (row["lineage"].get("run_ground_truth_ref") or {}).get("sha256")
        if theirs is not None:
            their_truth = (theirs["lineage"].get("run_ground_truth_ref") or {}).get("sha256")
            if their_truth is not None and their_truth != truth:
                raise RcaEvaluationError(f"{label}: {run_id} khác ground truth với artifact mốc")
        mine = {
            "top1": float(bool(row["end_to_end_top1_hit"])),
            "top3": float(bool(row["end_to_end_top3_hit"])),
            "rr": float(row["end_to_end_reciprocal_rank"] or 0.0),
        }
        if theirs is None or theirs["inclusion_status"] not in (ELIGIBLE, DIAGNOSTIC_ONLY):
            # Mục 13.5: cặp vẫn ở mẫu số, phía biến thể là miss.
            reasons = ["run_absent"] if theirs is None else list(theirs["exclusion_reasons"])
            missing[str(run_id)] = reasons or ["excluded"]
            other = {"top1": 0.0, "top3": 0.0, "rr": 0.0}
        else:
            other = {
                "top1": float(bool(theirs["end_to_end_top1_hit"])),
                "top3": float(bool(theirs["end_to_end_top3_hit"])),
                "rr": float(theirs["end_to_end_reciprocal_rank"] or 0.0),
            }
        pairs.append((row["case_id"], str(run_id), mine, other))
    reference_only = sum(1 for _, _, a, b in pairs if a["top1"] and not b["top1"])
    variant_only = sum(1 for _, _, a, b in pairs if b["top1"] and not a["top1"])
    entry: dict[str, Any] = {
        "variant_artifact_id": variant["evaluation_artifact_id"],
        "n_pairs": len(pairs),
        "reference": {k: _rate([a[m] for _, _, a, _ in pairs]) for k, m in _METRICS},
        "variant": {k: _rate([b[m] for _, _, _, b in pairs]) for k, m in _METRICS},
        "reference_only_top1": reference_only,
        "variant_only_top1": variant_only,
        "variant_not_eligible": missing,
        "variant_only_runs": sorted(
            str(run_id)
            for run_id, row in var_rows.items()
            if run_id not in ref_rows and row["inclusion_status"] in (ELIGIBLE, DIAGNOSTIC_ONLY)
        ),
    }
    entry["delta"] = {
        key: (entry["variant"][key] - entry["reference"][key])
        if entry["variant"][key] is not None
        else None
        for key, _ in _METRICS
    }
    cases: dict[str, list[Any]] = {}
    for case, _, a, b in pairs:
        cases.setdefault(case, []).append((a, b))
    entry["per_case"] = {
        case: {
            "n_pairs": len(items),
            "delta_top1": _rate([b["top1"] - a["top1"] for a, b in items]),
            "delta_mrr": _rate([b["rr"] - a["rr"] for a, b in items]),
        }
        for case, items in sorted(cases.items())
    }
    if bool(reference["final_test"]):
        entry["mcnemar_p"] = mcnemar_exact(reference_only, variant_only)
        options = {
            "resamples": evaluation.bootstrap_resamples,
            "seed": evaluation.bootstrap_seed,
            "confidence": evaluation.bootstrap_confidence,
        }
        entry["delta_ci"] = {
            key: paired_difference_ci(
                [(case, run, b[metric], a[metric]) for case, run, a, b in pairs], **options
            )
            for key, metric in _METRICS
        }
    return entry


def compare_variants(
    reference: dict[str, Any],
    variants: dict[str, dict[str, Any]],
    evaluation: RcaEvaluationConfig,
    comparison: ComparisonConfig,
) -> dict[str, Any]:
    """Một phương pháp: artifact mốc so với từng biến thể (delta = biến thể − mốc)."""
    if not variants:
        raise RcaEvaluationError("Cần ít nhất một biến thể")
    final_test = bool(reference["final_test"])
    results: dict[str, dict[str, Any]] = {}
    for condition, variant in sorted(variants.items()):
        if condition not in comparison.conditions:
            raise RcaEvaluationError(
                f"Điều kiện {condition} chưa khai báo trong {comparison.version}"
            )
        label = f"{condition}"
        _check_common(reference, variant, comparison, label)
        verified = _check_factor(reference, variant, comparison.conditions[condition], label)
        results[condition] = {
            "factor": comparison.conditions[condition],
            "method_verified": verified,
            **_pair_condition(reference, variant, evaluation, label),
        }
    if final_test:
        adjusted = holm({name: entry["mcnemar_p"] for name, entry in results.items()})
        for name, value in adjusted.items():
            results[name]["mcnemar_p_holm"] = value
    model = _model(reference, "mốc")
    return {
        "schema": VARIANT_SCHEMA,
        "comparison_config": {
            "path": portable_path(comparison.path),
            "sha256": comparison.sha256,
            "rca_comparison_config_version": comparison.version,
        },
        "method": {"analyst_kind": reference["analyst_kind"], **model},
        "reference_condition": comparison.reference_condition,
        "reference_artifact_id": reference["evaluation_artifact_id"],
        "final_test": final_test,
        "statistics": "computed" if final_test else "counts_only",
        "delta_direction": "variant − reference; Top-1/Top-3/MRR: âm là giảm khi suy giảm",
        "conditions": results,
    }


def compare_family(
    family: str,
    artifacts: dict[str, list[dict[str, Any]]],
    evaluation: RcaEvaluationConfig,
    comparison: ComparisonConfig,
) -> dict[str, Any]:
    """Họ giả thuyết khai báo trước: mỗi giả thuyết so `primary` với `other` trong cùng điều kiện
    (theo `model.name`), Holm xuyên cả họ. `artifacts`: điều kiện → RCA evaluation artifact."""
    if family not in comparison.families:
        raise RcaEvaluationError(f"Họ {family} chưa khai báo trong {comparison.version}")
    hypotheses = comparison.families[family]

    def pick(condition: str, name: str, kind: str, label: str) -> tuple[dict[str, Any], bool]:
        given = artifacts.get(condition, [])
        found = [a for a in given if (a.get("model") or {}).get("name") == name]
        verified = True
        if not found:
            found = [
                a for a in given if a["analyst_kind"] == kind and _without_predictions(a, label)
            ]
            verified = False
        if len(found) != 1:
            raise RcaEvaluationError(
                f"{label}: cần đúng một artifact {name} ở điều kiện {condition}, có {len(found)}"
            )
        return found[0], verified

    results: dict[str, dict[str, Any]] = {}
    finals = set()
    for item in hypotheses:
        primary, primary_verified = pick(
            item.condition, item.primary, item.primary_analyst_kind, item.id
        )
        other, other_verified = pick(item.condition, item.other, item.other_analyst_kind, item.id)
        for artifact in (primary, other):
            if artifact["evaluation_config_version"] != comparison.evaluation_config_version:
                raise RcaEvaluationError(
                    f"{item.id}: evaluation config khác {comparison.evaluation_config_version}"
                )
        finals.add(bool(primary["final_test"]))
        results[item.id] = {
            "condition": item.condition,
            "primary": item.primary,
            "other": item.other,
            "primary_artifact_id": primary["evaluation_artifact_id"],
            "other_artifact_id": other["evaluation_artifact_id"],
            "method_verified": {"primary": primary_verified, "other": other_verified},
            **paired_methods(primary, other, evaluation, item.id),
        }
    if len(finals) != 1:
        raise RcaEvaluationError("Các giả thuyết trong họ phải cùng final_test")
    final_test = finals.pop()
    if final_test:
        adjusted = holm({name: entry["mcnemar_p"] for name, entry in results.items()})
        for name, value in adjusted.items():
            results[name]["mcnemar_p_holm"] = value
    return {
        "schema": FAMILY_SCHEMA,
        "family": family,
        "comparison_config": {
            "path": portable_path(comparison.path),
            "sha256": comparison.sha256,
            "rca_comparison_config_version": comparison.version,
        },
        "final_test": final_test,
        "statistics": "computed" if final_test else "counts_only",
        "holm_family_size": len(results),
        "difference_direction": "primary − other (reciprocal rank end-to-end)",
        "hypotheses": results,
    }
