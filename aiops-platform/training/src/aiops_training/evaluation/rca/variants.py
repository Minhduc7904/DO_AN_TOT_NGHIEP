"""So ghép cặp giữa biến thể phân tích và họ phép so khai báo trước (`rca-comparison.v1`).

- `compare_variants`: một phương pháp, artifact mốc (`rq4-full`) so với **đúng một họ biến thể đã
  khai báo** (`variant_families`): E3 (telemetry suy giảm, evaluation-protocol-v1 mục 13.3–13.5)
  hoặc E5 (ablation cấu hình RCA hoặc detector, mục 10–12). Cặp là eligible fault run của mốc. Phía
  biến thể chỉ được tính miss khi đó là kết quả hợp lệ của điều kiện (không incident matched, không
  output, `insufficient_evidence`, `diagnostic_only`, hoặc bị loại vì quality `fail` do chính phép
  suy giảm); mọi trường hợp khác (run vắng, loại vì lý do ngoài suy giảm, có incident matched mà
  không prediction nào) là lỗi ghép cặp và dừng (mục 8.3, 18.6).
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
from .metrics import DIAGNOSTIC_ONLY, ELIGIBLE, EXCLUDED, INSUFFICIENT
from .stats import holm, mcnemar_exact, paired_difference_ci

DEFAULT_COMPARISON_CONFIG = TRAINING_ROOT / "configs" / "rca-comparison-v1.json"
VARIANT_SCHEMA = "rca-variant-comparison.v1"
FAMILY_SCHEMA = "rca-comparison-family.v1"
FACTORS = ("telemetry", "rca_config", "detector")
#: (khóa báo cáo, khóa giá trị của cặp)
_METRICS = (("top1", "top1"), ("top3", "top3"), ("mrr", "rr"))
#: Lý do loại duy nhất được tính là miss ở biến thể telemetry (khi do chính phép suy giảm).
_DEGRADATION_FAIL = "telemetry_quality_fail"
#: Trường của detection mà mọi điều kiện phải giống nhau (luật ghép cặp mục 13.3).
_DETECTION_POLICY = ("evaluation_config_version", "window_seconds", "step_seconds")


@dataclass(frozen=True)
class Hypothesis:
    """`primary`/`other` là `model.name`; `*_analyst_kind` dùng khi artifact của điều kiện không có
    incident matched nào (không có prediction, không có `model`, mọi run là miss)."""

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
    variant_families: dict[str, frozenset[str]]
    families: dict[str, tuple[Hypothesis, ...]]


def load_comparison_config(path: Path = DEFAULT_COMPARISON_CONFIG) -> ComparisonConfig:
    try:
        raw = path.read_bytes()
        data = json.loads(raw)
        conditions = {name: entry["factor"] for name, entry in data["conditions"].items()}
        reference = data["reference_condition"]
        variant_families = {
            name: frozenset(members) for name, members in data["variant_families"].items()
        }
        hypothesis_families = {
            family: tuple(Hypothesis(**item) for item in entry["hypotheses"])
            for family, entry in data["families"].items()
        }
        version = data["rca_comparison_config_version"]
        evaluation_version = data["evaluation_config_version"]
    except (OSError, json.JSONDecodeError, KeyError, TypeError, AttributeError) as error:
        raise RcaEvaluationError(f"{path}: config so sánh không hợp lệ ({error!r})") from error
    for name, factor in conditions.items():
        if factor not in FACTORS:
            raise RcaEvaluationError(
                f"{path}: điều kiện {name} có factor {factor!r} ngoài {FACTORS}"
            )
    if reference in conditions:
        raise RcaEvaluationError(f"{path}: reference_condition {reference} không được là biến thể")
    for name, members in variant_families.items():
        if not members or not members <= set(conditions):
            raise RcaEvaluationError(f"{path}: họ biến thể {name} rỗng hoặc có điều kiện lạ")
    for family, hypotheses in hypothesis_families.items():
        ids = [item.id for item in hypotheses]
        if not hypotheses or len(set(ids)) != len(ids):
            raise RcaEvaluationError(f"{path}: họ {family} rỗng hoặc trùng id giả thuyết")
        for item in hypotheses:
            if item.condition != reference and item.condition not in conditions:
                raise RcaEvaluationError(f"{path}: {item.id} dùng điều kiện chưa khai báo")
            if item.primary == item.other:
                raise RcaEvaluationError(f"{path}: {item.id} so một phương pháp với chính nó")
    return ComparisonConfig(
        version=version,
        path=path,
        sha256=hashlib.sha256(raw).hexdigest(),
        evaluation_config_version=evaluation_version,
        reference_condition=reference,
        conditions=conditions,
        variant_families=variant_families,
        families=hypothesis_families,
    )


def _model(artifact: dict[str, Any], label: str) -> dict[str, str]:
    model = artifact.get("model")
    if not isinstance(model, dict):
        raise RcaEvaluationError(f"{label}: artifact không có model (không prediction nào hợp lệ)")
    return model


def _fault_rows(artifact: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {str(row["run_id"]): row for row in artifact["runs"] if row["case_id"] is not None}


def _without_matched_incidents(artifact: dict[str, Any], label: str) -> bool:
    """Artifact không có `model` chỉ hợp lệ khi không fault run nào có incident matched: khi đó mọi
    phương pháp đều miss như nhau, kết quả không phụ thuộc phương pháp. Có incident matched mà
    không có prediction nào (ví dụ `--predictions` sai thư mục) thì dừng."""
    if isinstance(artifact.get("model"), dict):
        return False
    matched = [
        run_id
        for run_id, row in _fault_rows(artifact).items()
        if row.get("matched_incident_id") is not None
    ]
    if matched:
        raise RcaEvaluationError(
            f"{label}: {len(matched)} run có incident matched nhưng artifact không có prediction "
            f"nào ({matched[0]}…); kiểm --predictions của evaluate-rca"
        )
    return True


def _check_common(
    reference: dict[str, Any],
    variant: dict[str, Any],
    evaluation: RcaEvaluationConfig,
    comparison: ComparisonConfig,
    label: str,
) -> None:
    for artifact in (reference, variant):
        if artifact["evaluation_config_version"] != comparison.evaluation_config_version:
            raise RcaEvaluationError(
                f"{label}: evaluation config {artifact['evaluation_config_version']} khác "
                f"{comparison.evaluation_config_version} của {comparison.version}"
            )
        # Seed và số lần bootstrap lấy từ config đang nạp: phải đúng config đã chấm artifact.
        if artifact["lineage"]["evaluation_config"]["sha256"] != evaluation.sha256:
            raise RcaEvaluationError(f"{label}: --config khác evaluation config đã chấm artifact")
    if (
        variant["lineage"]["candidates_config"]["sha256"]
        != (reference["lineage"]["candidates_config"]["sha256"])
    ):
        raise RcaEvaluationError(f"{label}: khác candidates_config của artifact mốc")
    for key in ("final_test", "split", "dataset_id", "analyst_kind"):
        if variant.get(key) != reference.get(key):
            raise RcaEvaluationError(f"{label}: khác {key} với artifact mốc")
    ref_det = reference["lineage"]["detection_artifact"]
    var_det = variant["lineage"]["detection_artifact"]
    for key in _DETECTION_POLICY:
        if ref_det.get(key) != var_det.get(key):
            raise RcaEvaluationError(f"{label}: khác {key} của detection (mục 13.3)")


def _check_factor(
    reference: dict[str, Any], variant: dict[str, Any], factor: str, label: str
) -> bool:
    """Chỉ đúng yếu tố đã khai báo được khác. Trả False khi biến thể không có incident matched nào
    nên không có `model` để kiểm (phương pháp chỉ khớp theo `analyst_kind`)."""
    ref_model = _model(reference, label)
    unverified = _without_matched_incidents(variant, label)
    if unverified and factor == "rca_config":
        raise RcaEvaluationError(f"{label}: ablation RCA trên cùng incident phải có prediction")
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
    elif factor == "rca_config":
        if not same_detection:
            raise RcaEvaluationError(f"{label}: ablation RCA phải cùng detection artifact với mốc")
        if same_config:
            raise RcaEvaluationError(f"{label}: model.config_ref trùng mốc, không có gì bị tắt")
    elif factor == "detector":
        if not (same_config and same_incident):
            raise RcaEvaluationError(
                f"{label}: biến thể detector phải cùng model.config_ref và incident config"
            )
        if same_detector:
            raise RcaEvaluationError(f"{label}: cùng detector với mốc, không phải biến thể")
    return not unverified


def _telemetry_identity(row: dict[str, Any], label: str) -> dict[str, Any]:
    """Danh tính artifact được phân tích của một run (detection chấm với --quality-reports)."""
    artifact = row.get("telemetry_artifact")
    if row.get("telemetry_quality_source") != QUALITY_FROM_ARTIFACT or not isinstance(
        artifact, dict
    ):
        raise RcaEvaluationError(
            f"{label}: {row['run_id']}: detection phải chấm với quality report của chính artifact "
            "được phân tích (evaluate-detection --quality-reports), ở cả mốc lẫn biến thể"
        )
    return artifact


def _check_condition_label(
    row: dict[str, Any], condition: str, reference_condition: str, label: str
) -> dict[str, Any]:
    """Artifact của run đúng là điều kiện được gán nhãn: mốc là artifact đầy đủ, biến thể có
    `analysis_variant_id` bằng tên điều kiện."""
    identity = _telemetry_identity(row, label)
    if condition == reference_condition:
        if identity.get("analysis_variant_id") is not None or identity.get("variant_kind") not in (
            None,
            "full",
        ):
            raise RcaEvaluationError(f"{label}: {row['run_id']}: mốc không phải artifact đầy đủ")
    elif identity.get("analysis_variant_id") != condition:
        raise RcaEvaluationError(
            f"{label}: {row['run_id']}: artifact là {identity.get('analysis_variant_id')!r}, "
            f"không phải {condition}"
        )
    return identity


def _variant_status(theirs: dict[str, Any]) -> str:
    if theirs["inclusion_status"] == EXCLUDED:
        return f"excluded:{_DEGRADATION_FAIL}"
    if theirs["inclusion_status"] == DIAGNOSTIC_ONLY:
        return "diagnostic_only"
    if theirs.get("matched_incident_id") is None:
        return "no_matched_incident"
    if theirs.get("verdict") == INSUFFICIENT:
        return INSUFFICIENT
    if "rca_output_missing" in (theirs.get("rca_notes") or []):
        return "rca_output_missing"
    return "ranked"


def _values(row: dict[str, Any]) -> dict[str, float]:
    return {
        "top1": float(bool(row["end_to_end_top1_hit"])),
        "top3": float(bool(row["end_to_end_top3_hit"])),
        "rr": float(row["end_to_end_reciprocal_rank"] or 0.0),
    }


def _rate(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def _side(artifact: dict[str, Any]) -> dict[str, Any]:
    summary = artifact["summary"]
    return {
        "artifact_id": artifact["evaluation_artifact_id"],
        "rca_coverage": (summary.get("coverage") or {}).get("rca_coverage"),
        "conditional_average_rank": (summary.get("conditional") or {}).get("average_rank"),
    }


def _pair_condition(
    reference: dict[str, Any],
    variant: dict[str, Any],
    condition: str,
    factor: str,
    comparison: ComparisonConfig,
    evaluation: RcaEvaluationConfig,
) -> dict[str, Any]:
    label = condition
    ref_rows = eligible_fault_rows(reference)
    var_rows = _fault_rows(variant)
    pairs: list[tuple[str, str, dict[str, float], dict[str, float]]] = []
    rows: list[dict[str, Any]] = []
    for run_id, row in sorted(ref_rows.items()):
        theirs = var_rows.get(str(run_id))
        if theirs is None:
            raise RcaEvaluationError(
                f"{label}: {run_id} của mốc không có trong artifact biến thể (ghép sai tập run)"
            )
        truth = (row["lineage"].get("run_ground_truth_ref") or {}).get("sha256")
        their_truth = (theirs["lineage"].get("run_ground_truth_ref") or {}).get("sha256")
        if their_truth != truth:
            raise RcaEvaluationError(f"{label}: {run_id} khác ground truth với artifact mốc")
        if factor == "telemetry":
            ref_identity = _check_condition_label(
                row, comparison.reference_condition, comparison.reference_condition, label
            )
            identity = _check_condition_label(
                theirs, condition, comparison.reference_condition, label
            )
            if identity.get("source_artifact_id") != ref_identity.get("artifact_id"):
                raise RcaEvaluationError(
                    f"{label}: {run_id}: artifact suy giảm không dẫn xuất từ artifact của mốc"
                )
        if theirs["inclusion_status"] == EXCLUDED:
            # Mục 8.3, 18.6: chỉ quality fail do chính phép suy giảm mới là miss của điều kiện.
            reasons = list(theirs.get("exclusion_reasons") or [])
            allowed = factor == "telemetry" and reasons == [_DEGRADATION_FAIL]
            if allowed:
                other = set(identity.get("other_reasons") or [])
                allowed = other <= set(ref_identity.get("quality_reasons") or [])
            if not allowed:
                raise RcaEvaluationError(
                    f"{label}: {run_id} của biến thể bị loại vì {reasons}, không phải do phép "
                    "suy giảm (mục 8.3): không ghép cặp"
                )
            mine, other_values = _values(row), {"top1": 0.0, "top3": 0.0, "rr": 0.0}
        else:
            mine, other_values = _values(row), _values(theirs)
        pairs.append((row["case_id"], str(run_id), mine, other_values))
        rows.append(
            {
                "run_id": run_id,
                "scenario_id": row.get("scenario_id"),
                "case_id": row["case_id"],
                "repeat_index": row.get("repeat_index"),
                "variant_status": _variant_status(theirs),
                "reference": {key: mine[metric] for key, metric in _METRICS},
                "variant": {key: other_values[metric] for key, metric in _METRICS},
                "delta": {key: other_values[metric] - mine[metric] for key, metric in _METRICS},
            }
        )
    reference_only = sum(1 for _, _, a, b in pairs if a["top1"] and not b["top1"])
    variant_only = sum(1 for _, _, a, b in pairs if b["top1"] and not a["top1"])
    entry: dict[str, Any] = {
        "n_pairs": len(pairs),
        "reference": {k: _rate([a[m] for _, _, a, _ in pairs]) for k, m in _METRICS},
        "variant": {k: _rate([b[m] for _, _, _, b in pairs]) for k, m in _METRICS},
        "reference_side": _side(reference),
        "variant_side": _side(variant),
        "reference_only_top1": reference_only,
        "variant_only_top1": variant_only,
        "variant_status_counts": {
            status: sum(1 for item in rows if item["variant_status"] == status)
            for status in sorted({item["variant_status"] for item in rows})
        },
        "variant_only_runs": sorted(
            run_id
            for run_id, row in var_rows.items()
            if run_id not in {str(key) for key in ref_rows}
            and row["inclusion_status"] in (ELIGIBLE, DIAGNOSTIC_ONLY)
        ),
        "pairs": rows,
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


def _variant_family(conditions: set[str], comparison: ComparisonConfig) -> str:
    """Họ Holm là họ biến thể khai báo trước, không phải tập `--variant` chọn khi chạy."""
    for name, members in sorted(comparison.variant_families.items()):
        if members == conditions:
            return name
    declared = {name: sorted(members) for name, members in comparison.variant_families.items()}
    raise RcaEvaluationError(
        f"Tập điều kiện {sorted(conditions)} không khớp họ biến thể nào đã khai báo: {declared}"
    )


def _config_ref(comparison: ComparisonConfig) -> dict[str, str]:
    return {
        "path": portable_path(comparison.path),
        "sha256": comparison.sha256,
        "rca_comparison_config_version": comparison.version,
    }


def compare_variants(
    reference: dict[str, Any],
    variants: dict[str, dict[str, Any]],
    evaluation: RcaEvaluationConfig,
    comparison: ComparisonConfig,
) -> dict[str, Any]:
    """Một phương pháp: artifact mốc so với một họ biến thể (delta = biến thể − mốc)."""
    unknown = sorted(set(variants) - set(comparison.conditions))
    if unknown:
        raise RcaEvaluationError(f"Điều kiện {unknown} chưa khai báo trong {comparison.version}")
    family = _variant_family(set(variants), comparison)
    final_test = bool(reference["final_test"])
    detections: dict[str, str] = {}
    results: dict[str, dict[str, Any]] = {}
    for condition, variant in sorted(variants.items()):
        factor = comparison.conditions[condition]
        _check_common(reference, variant, evaluation, comparison, condition)
        verified = _check_factor(reference, variant, factor, condition)
        if factor != "rca_config":
            sha = variant["lineage"]["detection_artifact"]["sha256"]
            if sha in detections:
                raise RcaEvaluationError(
                    f"{condition}: cùng detection artifact với {detections[sha]}"
                )
            detections[sha] = condition
        results[condition] = {
            "factor": factor,
            "method_verified": verified,
            **_pair_condition(reference, variant, condition, factor, comparison, evaluation),
        }
    if final_test:
        adjusted = holm({name: entry["mcnemar_p"] for name, entry in results.items()})
        for name, value in adjusted.items():
            results[name]["mcnemar_p_holm"] = value
    model = _model(reference, "mốc")
    return {
        "schema": VARIANT_SCHEMA,
        "comparison_config": _config_ref(comparison),
        "method": {"analyst_kind": reference["analyst_kind"], **model},
        "reference_condition": comparison.reference_condition,
        "reference_artifact_id": reference["evaluation_artifact_id"],
        "final_test": final_test,
        "statistics": "computed" if final_test else "counts_only",
        "holm_family": {"name": family, "size": len(results), "conditions": sorted(results)},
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
    extra = sorted(set(artifacts) - {item.condition for item in hypotheses})
    if extra:
        raise RcaEvaluationError(f"Điều kiện {extra} không thuộc họ {family}")

    def pick(condition: str, name: str, kind: str, label: str) -> tuple[dict[str, Any], bool]:
        given = artifacts.get(condition, [])
        found = [a for a in given if (a.get("model") or {}).get("name") == name]
        verified = True
        if not found:
            found = [
                a
                for a in given
                if a["analyst_kind"] == kind and _without_matched_incidents(a, label)
            ]
            verified = False
        if len(found) != 1:
            raise RcaEvaluationError(
                f"{label}: cần đúng một artifact {name} ở điều kiện {condition}, có {len(found)}"
            )
        return found[0], verified

    def check_label(artifact: dict[str, Any], condition: str, label: str) -> None:
        if condition != comparison.reference_condition and (
            comparison.conditions[condition] != "telemetry"
        ):
            return
        for row in eligible_fault_rows(artifact).values():
            _check_condition_label(row, condition, comparison.reference_condition, label)

    results: dict[str, dict[str, Any]] = {}
    finals = set()
    for item in hypotheses:
        primary, primary_verified = pick(
            item.condition, item.primary, item.primary_analyst_kind, item.id
        )
        other, other_verified = pick(item.condition, item.other, item.other_analyst_kind, item.id)
        if primary is other:
            raise RcaEvaluationError(f"{item.id}: primary và other là cùng một artifact")
        for artifact in (primary, other):
            if artifact["evaluation_config_version"] != comparison.evaluation_config_version:
                raise RcaEvaluationError(
                    f"{item.id}: evaluation config khác {comparison.evaluation_config_version}"
                )
            if artifact["lineage"]["evaluation_config"]["sha256"] != evaluation.sha256:
                raise RcaEvaluationError(f"{item.id}: --config khác config đã chấm artifact")
            check_label(artifact, item.condition, item.id)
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
        "comparison_config": _config_ref(comparison),
        "final_test": final_test,
        "statistics": "computed" if final_test else "counts_only",
        "holm_family_size": len(results),
        "difference_direction": "primary − other (reciprocal rank end-to-end)",
        "hypotheses": results,
    }
