"""Chấm RCA trên một tập run: ghép `RcaIncidentResult` với incident matched của evaluation artifact
phát hiện, đối chiếu `root_cause_service` của `RunGroundTruth`, ra RCA evaluation artifact.

- Tập run, eligibility và incident matched lấy từ `detection-evaluation-artifact.v1` của detector
  nuôi RCA (mục 16.2, 17.4): chỉ prediction của incident matched được chấm; incident khác là FP
  của detection, được lưu nhưng không chấm.
- Chặn split test (mục 6.3) trước khi đọc ground truth; chặn code chưa commit như harness phát hiện.
- Chỉ harness đọc `ground-truth.json` (mục 3.3); sha256 phải khớp `run_ground_truth_ref` mà
  detection artifact đã dùng.
- Mỗi artifact chấm một phương pháp: mọi prediction cùng `model.name`, `model.version`,
  `model.config_ref`; `analyst_kind` (trường của evaluation instance, mục 3.2) kiểm theo enum.
- Prediction của incident matched sai schema/luật: run `diagnostic_only` kèm lý do, vẫn nằm trong
  mẫu số end-to-end và coverage như một miss (output sai không được làm mẫu số co lại).
- Mốc constant và random (mục 18.4) chấm trên đúng các incident matched đó, kèm kỳ vọng giải tích.
- Khoảng tin cậy chỉ tính khi `final_test` (phải khớp cờ của detection artifact); trên validation
  chỉ báo số đếm.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ...rca.results import StoredResult, load_result
from ...rca.schema import ranking_violations, schema_errors, window_of
from ...telemetry.window import parse_utc
from ..detection.config import portable_path
from ..detection.harness import (
    GROUND_TRUTH_FILE,
    RUN_MANIFEST_FILE,
    TEST_SPLIT,
    code_provenance,
    sha256_file,
)
from .config import RcaEvaluationConfig
from .metrics import (
    DIAGNOSTIC_ONLY,
    ELIGIBLE,
    EXCLUDED,
    INSUFFICIENT,
    MISSING,
    RANKED,
    RcaOutcome,
    owner_rank,
    summarize_by_case,
    summarize_outcomes,
)
from .references import CONSTANT, RANDOM, constant_ranking, random_expectation, random_ranking
from .stats import bootstrap_mean_ci, holm, mcnemar_exact, paired_difference_ci

ARTIFACT_SCHEMA = "rca-evaluation-artifact.v1"
DETECTION_SCHEMA = "detection-evaluation-artifact.v1"
COMPARISON_SCHEMA = "rca-comparison.v1"


class RcaEvaluationError(ValueError):
    pass


def _iso(moment: datetime) -> str:
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _ref(path: Path) -> dict[str, str]:
    return {"path": portable_path(path), "sha256": sha256_file(path)}


def _guard_test(run_id: str | None, split: str | None, final_test: bool) -> None:
    if final_test:
        return
    if split == TEST_SPLIT or (run_id or "").startswith(f"{TEST_SPLIT}-"):
        raise RcaEvaluationError(
            f"{run_id or 'Tập run'} thuộc split test: chỉ chấm với final_test (sau freeze, mục 6.3)"
        )


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


class _Prediction:
    """Prediction đã kiểm của incident matched."""

    def __init__(self, data: dict[str, Any], ref: dict[str, str]) -> None:
        self.data = data
        self.ref = ref
        self.services = [entry["candidate"]["service"] for entry in data["ranking"]]

    @property
    def model(self) -> tuple[str, str, str]:
        model = self.data["model"]
        return model["name"], model["version"], model["config_ref"]


def _read_truth(
    row: dict[str, Any], runs_dir: Path, final_test: bool
) -> tuple[str, str | None, dict[str, str]]:
    """`root_cause_service`, `fault_type` và ref của ground truth; kiểm split trước khi đọc."""
    run_id = row["run_id"]
    run_manifest = _read_json(runs_dir / run_id / RUN_MANIFEST_FILE)
    if run_manifest is None:
        raise RcaEvaluationError(f"{run_id}: thiếu {RUN_MANIFEST_FILE}, không kiểm được split")
    spec_split = (run_manifest.get("spec") or {}).get("split")
    _guard_test(run_id, spec_split, final_test)
    if spec_split is None and not final_test:
        raise RcaEvaluationError(f"{run_id}: run manifest không ghi split; chỉ chấm với final_test")
    expected = ((row.get("lineage") or {}).get("run_ground_truth_ref") or {}).get("sha256")
    path = runs_dir / run_id / GROUND_TRUTH_FILE
    if not path.is_file():
        raise RcaEvaluationError(f"{run_id}: thiếu {GROUND_TRUTH_FILE}")
    ref = _ref(path)
    if expected is None or ref["sha256"] != expected:
        raise RcaEvaluationError(
            f"{run_id}: ground truth khác bản detection artifact đã dùng (sha256 lệch hoặc thiếu)"
        )
    truth = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(truth.get("root_cause_service"), str):
        raise RcaEvaluationError(f"{run_id}: ground truth của fault run thiếu root_cause_service")
    return truth["root_cause_service"], truth.get("fault_type"), ref


def _check_prediction(stored, config: RcaEvaluationConfig) -> tuple[_Prediction | None, list[str]]:
    if stored.error:
        return None, [stored.error]
    errors = schema_errors(stored.data)
    if errors:
        return None, [f"schema:{error}" for error in errors]
    violations = ranking_violations(stored.data, config.candidates)
    if violations:
        return None, [f"ranking:{violation}" for violation in violations]
    ref = {"path": portable_path(stored.path), "sha256": stored.sha256}
    return _Prediction(stored.data, ref), []


def _outcome_fields(outcome: RcaOutcome) -> dict[str, Any]:
    conditional = outcome.evaluable
    return {
        "verdict": outcome.output if outcome.output in (RANKED, INSUFFICIENT) else None,
        "ranking_produced": outcome.output == RANKED,
        "predicted_rank": outcome.rank,
        "rca_evaluable": conditional,
        "conditional_top1_hit": (outcome.rank == 1) if conditional else None,
        "conditional_top3_hit": (outcome.rank <= 3) if conditional and outcome.rank else None,
        "conditional_reciprocal_rank": (1.0 / outcome.rank)
        if conditional and outcome.rank
        else None,
        "end_to_end_top1_hit": outcome.hit(1) if outcome.eligible_fault else None,
        "end_to_end_top3_hit": outcome.hit(3) if outcome.eligible_fault else None,
        "end_to_end_reciprocal_rank": outcome.reciprocal_rank if outcome.eligible_fault else None,
        "owner_level_top1_hit": (outcome.owner_rank == 1) if conditional else None,
        "owner_level_top3_hit": (outcome.owner_rank is not None and outcome.owner_rank <= 3)
        if conditional
        else None,
        "mechanism_match": outcome.mechanism_match,
    }


def diagnosis_cost(
    data: dict[str, Any], truth: str, t_base_seconds: float | None = None
) -> dict[str, Any] | None:
    """Chi phí chẩn đoán E4 (mục 15.4) từ `operation_log` của baseline thủ công tự động.

    `correct_at_artifact`: thứ tự (từ 1) của artifact mà **từ đó tới hết** candidate dẫn đầu luôn là
    `root_cause_service` (kết luận đúng và không đổi nữa), chỉ khi kết luận cuối (rank 1) đúng; sai
    thì None. Chỉ evaluator tính vì cần ground truth. `T_base_seconds` đọc từ `timings.jsonl`.
    """
    log = data.get("operation_log")
    if not isinstance(log, dict) or data.get("verdict") != RANKED:
        return None
    counts = {key: int(log.get(key) or 0) for key in ("N_trace", "N_metric_query", "N_log_query")}
    correct = bool(data["ranking"]) and data["ranking"][0]["candidate"]["service"] == truth
    at = None
    steps = [step for step in log.get("steps") or [] if isinstance(step, dict)]
    if correct:
        for step in reversed(steps):
            if step.get("leader_after") != truth:
                break
            at = step.get("index")
    return {
        **counts,
        "N_total": sum(counts.values()),
        "T_base_seconds": t_base_seconds,
        "artifact_counting": log.get("artifact_counting"),
        "conclusion_correct": correct,
        "correct_at_artifact": at,
    }


def _t_base(predictions_root: Path, run_id: str, data: dict[str, Any]) -> float | None:
    """`T_base_seconds` của incident theo `timings.jsonl` (cùng `config_ref`); không có thì None."""
    path = predictions_root / run_id / "timings.jsonl"
    if not path.is_file():
        return None
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if entry.get("incident_id") == data.get("incident_id") and entry.get("config_ref") == (
            data.get("model") or {}
        ).get("config_ref"):
            value = entry.get("T_base_seconds")
            return float(value) if isinstance(value, int | float) else None
    return None


def summarize_cost(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Theo case: trung vị, min, max số artifact và thời gian tới kết luận đúng; run kết luận sai
    báo riêng; eligible fault run không có chi phí (thiếu output, không matched, diagnostic_only)
    đếm ở `runs_without_cost`. Rỗng khi không run nào có `operation_log`."""
    groups: dict[str, list[dict[str, Any]]] = {}
    missing: dict[str, int] = {}
    for row in rows:
        if row["case_id"] is None or row["inclusion_status"] == EXCLUDED:
            continue
        case = row["case_id"]
        cost = row.get("diagnosis_cost")
        if cost is not None and row["inclusion_status"] == ELIGIBLE:
            groups.setdefault(case, []).append(cost)
        else:
            missing[case] = missing.get(case, 0) + 1
    if not groups:
        return {}

    def describe(values: list[float]) -> dict[str, Any]:
        if not values:
            return {"n": 0, "median": None, "min": None, "max": None}
        ordered = sorted(values)
        middle = len(ordered) // 2
        median = (
            ordered[middle] if len(ordered) % 2 else (ordered[middle - 1] + ordered[middle]) / 2
        )
        return {"n": len(ordered), "median": median, "min": ordered[0], "max": ordered[-1]}

    result = {}
    for case in sorted(set(groups) | set(missing)):
        costs = groups.get(case, [])
        correct = [cost for cost in costs if cost["conclusion_correct"]]
        result[case] = {
            "runs": len(costs),
            "runs_without_cost": missing.get(case, 0),
            "correct_runs": len(correct),
            "incorrect_runs": len(costs) - len(correct),
            "correct_at_artifact": describe(
                [c["correct_at_artifact"] for c in correct if c["correct_at_artifact"] is not None]
            ),
            "artifacts_to_conclusion_correct": describe([c["N_total"] for c in correct]),
            "artifacts_to_conclusion_incorrect": describe(
                [c["N_total"] for c in costs if not c["conclusion_correct"]]
            ),
            "t_base_seconds_correct": describe(
                [c["T_base_seconds"] for c in correct if c.get("T_base_seconds") is not None]
            ),
        }
    return result


def _reference_outcome(
    base: RcaOutcome, ranking: list[str] | None, truth: str | None, owners: dict[str, str]
) -> RcaOutcome:
    if ranking is None or truth is None:
        return RcaOutcome(
            run_id=base.run_id,
            case_id=base.case_id,
            inclusion_status=base.inclusion_status,
            is_fault_run=base.is_fault_run,
            matched=base.matched,
        )
    return RcaOutcome(
        run_id=base.run_id,
        case_id=base.case_id,
        inclusion_status=base.inclusion_status,
        is_fault_run=base.is_fault_run,
        matched=True,
        output=RANKED,
        rank=ranking.index(truth) + 1,
        owner_rank=owner_rank(ranking, owners, owners[truth]),
    )


def _statistics(outcomes: list[RcaOutcome], config: RcaEvaluationConfig) -> dict[str, Any]:
    fault = [item for item in outcomes if item.eligible_fault]
    evaluable = [item for item in fault if item.evaluable]
    options = {
        "stratum": lambda item: item.stratum,
        "key": lambda item: str(item.run_id),
        "resamples": config.bootstrap_resamples,
        "seed": config.bootstrap_seed,
        "confidence": config.bootstrap_confidence,
    }
    return {
        "method": "percentile",
        "unit": "run",
        "strata": "case_id",
        "resamples": config.bootstrap_resamples,
        "seed": config.bootstrap_seed,
        "confidence": config.bootstrap_confidence,
        "end_to_end": {
            "top1": bootstrap_mean_ci(fault, lambda item: float(item.hit(1)), **options),
            "top3": bootstrap_mean_ci(fault, lambda item: float(item.hit(3)), **options),
            "mrr": bootstrap_mean_ci(fault, lambda item: item.reciprocal_rank, **options),
        },
        "conditional": {
            "top1": bootstrap_mean_ci(evaluable, lambda item: float(item.rank == 1), **options),
            "top3": bootstrap_mean_ci(
                evaluable, lambda item: float(item.rank is not None and item.rank <= 3), **options
            ),
            "mrr": bootstrap_mean_ci(evaluable, lambda item: 1.0 / item.rank, **options),
        },
    }


def evaluate_rca(
    *,
    detection_artifact_path: Path,
    predictions_root: Path,
    runs_dir: Path,
    config: RcaEvaluationConfig,
    analyst_kind: str,
    analysis_variant_id: str,
    final_test: bool = False,
    allow_dirty: bool = False,
    generated_at: datetime | None = None,
    code: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if analyst_kind not in config.analyst_kinds:
        raise RcaEvaluationError(
            f"analyst_kind {analyst_kind!r} không thuộc enum mục 3.2: {list(config.analyst_kinds)}"
        )
    detection = _read_json(detection_artifact_path)
    if not isinstance(detection, dict) or detection.get("schema") != DETECTION_SCHEMA:
        raise RcaEvaluationError(f"{detection_artifact_path}: không phải {DETECTION_SCHEMA}")
    _guard_test(None, detection.get("split"), final_test)
    if bool(detection.get("final_test")) != final_test:
        raise RcaEvaluationError(
            "final_test phải khớp detection artifact: RCA chỉ chấm final test trên detection "
            "artifact final test và ngược lại"
        )
    code = code if code is not None else code_provenance()
    if code.get("dirty") is not False and not allow_dirty:
        raise RcaEvaluationError(
            "Code training có thay đổi chưa commit hoặc không kiểm được bằng git: commit trước khi "
            "chấm (hoặc allow_dirty; artifact ghi analysis_code_dirty)"
        )
    rows_in = detection["runs"]
    for row in rows_in:
        _guard_test(row.get("run_id"), row.get("split"), final_test)

    owners = config.candidates.owners
    outcomes: list[RcaOutcome] = []
    rows: list[dict[str, Any]] = []
    truths: dict[str, str] = {}
    models: set[tuple[str, str, str]] = set()
    for row in rows_in:
        run_id = row.get("run_id")
        is_fault = row.get("case_id") is not None
        base = {
            "run_id": run_id,
            "slot_id": row.get("slot_id"),
            "split": row.get("split"),
            "scenario_id": row.get("scenario_id"),
            "case_id": row.get("case_id"),
            "case_verification_status": row.get("case_verification_status"),
            "repeat_index": row.get("repeat_index"),
            "analysis_variant_id": analysis_variant_id,
            "analyst_kind": analyst_kind,
            "matched_incident_id": row.get("matched_incident_id"),
            "detected": row.get("detected"),
            "telemetry_quality_status": row.get("telemetry_quality_status"),
            "telemetry_quality_source": row.get("telemetry_quality_source"),
            "telemetry_artifact": row.get("telemetry_artifact"),
        }
        lineage = {
            name: ref
            for name, ref in (row.get("lineage") or {}).items()
            if name in ("run_manifest_ref", "run_ground_truth_ref", "incident_artifact_ref")
        }
        if row.get("inclusion_status") != ELIGIBLE:
            outcome = RcaOutcome(run_id, row.get("case_id"), EXCLUDED, is_fault)
            reasons = list(row.get("exclusion_reasons") or [])
        elif not is_fault:
            outcome = RcaOutcome(run_id, None, ELIGIBLE, False)
            reasons = []
        else:
            truth, fault_type, truth_ref = _read_truth(row, runs_dir, final_test)
            if truth not in config.candidates.order:
                raise RcaEvaluationError(
                    f"{run_id}: root_cause_service {truth!r} ngoài {config.candidates.version}"
                )
            lineage["run_ground_truth_ref"] = truth_ref
            base["ground_truth_service"] = truth
            base["ground_truth_owner"] = owners.get(truth)
            outcome, reasons, prediction, stored = _score_fault_run(
                row, truth, fault_type, predictions_root, config
            )
            truths[str(run_id)] = truth
            if stored is not None and stored.sha256:
                # Lineage của mọi prediction đọc được, kể cả prediction làm run diagnostic_only.
                lineage["prediction_artifact_ref"] = {
                    "path": portable_path(stored.path),
                    "sha256": stored.sha256,
                }
            model = _model_of(stored.data if stored is not None else None)
            if model is not None:
                models.add(model)
            if prediction is not None:
                base["rca_candidate_list_ref"] = config.candidates.version
                base["model"] = dict(prediction.data["model"])
                start, end = window_of(prediction.data)
                interval = (row.get("evaluation_start"), row.get("evaluation_end"))
                base["window"] = {"start": _iso(start), "end": _iso(end)}
                # Diagnostic (mục 16.1): cửa sổ phân tích có thể bắt đầu trước evaluation interval
                # (nhìn lùi), nên chỉ ghi lại, không loại run.
                base["window_outside_evaluation_interval"] = (
                    None
                    if None in interval
                    else not (parse_utc(interval[0]) <= start and end <= parse_utc(interval[1]))
                )
                base["candidate_ranking"] = prediction.services
                base["evidence_count"] = sum(
                    len(entry.get("evidence", [])) for entry in prediction.data["ranking"]
                )
                # Truy ngược evidence về telemetry (mục 22) làm cùng evidence aggregation (tuần 18).
                base["evidence_traceable_count"] = None
                cost = diagnosis_cost(
                    prediction.data,
                    truth,
                    _t_base(predictions_root, str(run_id), prediction.data),
                )
                if cost is not None:
                    base["diagnosis_cost"] = cost
        outcomes.append(outcome)
        diagnostic = outcome.inclusion_status in (EXCLUDED, DIAGNOSTIC_ONLY)
        rows.append(
            {
                **base,
                "inclusion_status": outcome.inclusion_status,
                "exclusion_reasons": reasons if diagnostic else [],
                "rca_notes": [] if diagnostic else reasons,
                **_outcome_fields(outcome),
                "lineage": lineage,
            }
        )
    if len(models) > 1:
        raise RcaEvaluationError(
            f"Prediction thuộc nhiều phương pháp {sorted(models)}: mỗi artifact chấm một "
            "model.name/version/config_ref"
        )

    references = _references(outcomes, truths, rows, config)
    by_reason: dict[str, list[str]] = {}
    for row in rows:
        if row["inclusion_status"] == DIAGNOSTIC_ONLY:
            for reason in row["exclusion_reasons"]:
                by_reason.setdefault(reason, []).append(str(row["run_id"]))
    excluded: dict[str, list[str]] = {}
    for row in rows:
        if row["inclusion_status"] == EXCLUDED:
            for reason in row["exclusion_reasons"]:
                excluded.setdefault(reason, []).append(str(row["run_id"] or row["slot_id"]))
    per_case = summarize_by_case(outcomes)
    for case, entry in per_case.items():
        case_rows = [row for row in rows if (row["case_id"] or "unknown") == case]
        entry["n_runs"] = len(case_rows)
        entry["excluded_runs"] = sum(1 for row in case_rows if row["inclusion_status"] == EXCLUDED)
        entry["repeat_indices"] = sorted(
            {row["repeat_index"] for row in case_rows if row["repeat_index"] is not None}
        )
        entry["case_verification_status"] = sorted(
            {str(row["case_verification_status"]) for row in case_rows}
        )
    summary = {
        **summarize_outcomes(outcomes),
        "per_case": per_case,
        "n_runs": len(rows),
        "n_fault_runs": sum(1 for row in rows if row["case_id"] is not None),
        "n_healthy_runs": sum(1 for row in rows if row["case_id"] is None),
        "excluded_count": sum(1 for row in rows if row["inclusion_status"] == EXCLUDED),
        "diagnostic_only_count": sum(
            1 for row in rows if row["inclusion_status"] == DIAGNOSTIC_ONLY
        ),
        "excluded_by_reason": {k: sorted(v) for k, v in sorted(excluded.items())},
        "diagnostic_only_by_reason": {k: sorted(v) for k, v in sorted(by_reason.items())},
        "cases": sorted({row["case_id"] for row in rows if row["case_id"]}),
        "diagnosis_cost": summarize_cost(rows),
    }
    statistics: dict[str, Any]
    if final_test:
        statistics = {
            "status": "computed",
            "variant": _statistics(outcomes, config),
        }
    else:
        statistics = {
            "status": "not_computed",
            "reason": "CI chỉ tính trên split test (final_test); validation chỉ báo số đếm",
        }
    lineage = {
        "detection_artifact": {
            **_ref(detection_artifact_path),
            "evaluation_artifact_id": detection.get("evaluation_artifact_id"),
            "detector": detection.get("detector"),
            "detector_config_version": detection.get("detector_config_version"),
            "incident_config_version": detection.get("incident_config_version"),
            "evaluation_config_version": detection.get("evaluation_config_version"),
            "window_seconds": detection.get("window_seconds"),
            "step_seconds": detection.get("step_seconds"),
            "persistence_windows": detection.get("persistence_windows"),
        },
        "evaluation_config": {**_ref(config.path), "evaluation_config_version": config.version},
        "candidates_config": {
            **_ref(config.candidates_path),
            "candidate_set_version": config.candidates.version,
        },
        "predictions_root": portable_path(predictions_root),
        "analysis_code_commit": code.get("commit"),
        "analysis_code_dirty": code.get("dirty"),
        "allow_dirty": allow_dirty,
    }
    identity = json.dumps(
        {
            "detection": lineage["detection_artifact"]["sha256"],
            "config": lineage["evaluation_config"]["sha256"],
            "candidates": lineage["candidates_config"]["sha256"],
            "code": code.get("commit"),
            "code_dirty": code.get("dirty"),
            "variant": analysis_variant_id,
            "analyst_kind": analyst_kind,
            "final_test": final_test,
            "predictions": [
                (row["run_id"], (row["lineage"].get("prediction_artifact_ref") or {}).get("sha256"))
                for row in rows
            ],
        },
        sort_keys=True,
    )
    model = next(iter(models)) if models else None
    return {
        "schema": ARTIFACT_SCHEMA,
        "evaluation_artifact_id": "rca-eval-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
        "protocol_version": config.protocol_version,
        "evaluation_config_version": config.version,
        "rca_result_schema_version": config.raw["rca_result_schema_version"],
        "candidate_set_version": config.candidates.version,
        "generated_at": _iso(generated_at or datetime.now(UTC)),
        "dataset_id": detection.get("dataset_id"),
        "split": detection.get("split"),
        "final_test": final_test,
        "analysis_variant_id": analysis_variant_id,
        "analyst_kind": analyst_kind,
        "model": (
            {"name": model[0], "version": model[1], "config_ref": model[2]} if model else None
        ),
        "detector": detection.get("detector"),
        "summary": summary,
        "references": references,
        "statistics": statistics,
        "runs": rows,
        "lineage": lineage,
    }


def _model_of(data: Any) -> tuple[str, str, str] | None:
    model = data.get("model") if isinstance(data, dict) else None
    if not isinstance(model, dict):
        return None
    values = tuple(model.get(key) for key in ("name", "version", "config_ref"))
    return values if all(isinstance(value, str) for value in values) else None  # type: ignore[return-value]


def _score_fault_run(
    row: dict[str, Any],
    truth: str,
    fault_type: str | None,
    predictions_root: Path,
    config: RcaEvaluationConfig,
) -> tuple[RcaOutcome, list[str], _Prediction | None, StoredResult | None]:
    run_id, case_id = row["run_id"], row.get("case_id")
    incident_id = row.get("matched_incident_id")
    if incident_id is None:
        return RcaOutcome(run_id, case_id, ELIGIBLE, True), [], None, None
    stored = load_result(predictions_root, run_id, incident_id)
    if stored is None:
        return (
            RcaOutcome(run_id, case_id, ELIGIBLE, True, matched=True, output=MISSING),
            ["rca_output_missing"],
            None,
            None,
        )
    prediction, problems = _check_prediction(stored, config)
    if prediction is None:
        return (
            RcaOutcome(run_id, case_id, DIAGNOSTIC_ONLY, True, matched=True),
            problems,
            None,
            stored,
        )
    data = prediction.data
    if data["verdict"] == INSUFFICIENT:
        return (
            RcaOutcome(run_id, case_id, ELIGIBLE, True, matched=True, output=INSUFFICIENT),
            [],
            prediction,
            stored,
        )
    owners = config.candidates.owners
    mechanism = data["ranking"][0].get("mechanism")
    return (
        RcaOutcome(
            run_id,
            case_id,
            ELIGIBLE,
            True,
            matched=True,
            output=RANKED,
            rank=prediction.services.index(truth) + 1,
            owner_rank=owner_rank(prediction.services, owners, owners[truth]),
            mechanism_match=(mechanism == fault_type)
            if mechanism is not None and fault_type is not None
            else None,
        ),
        [],
        prediction,
        stored,
    )


def _references(
    outcomes: list[RcaOutcome],
    truths: dict[str, str],
    rows: list[dict[str, Any]],
    config: RcaEvaluationConfig,
) -> dict[str, Any]:
    """Constant và random trên đúng các incident matched của artifact (run diagnostic_only của
    phương pháp vẫn có prediction tham chiếu hợp lệ, nên được chấm như eligible)."""
    candidates = config.candidates
    constant, randomized = [], []
    for outcome, row in zip(outcomes, rows, strict=True):
        base = outcome
        if outcome.inclusion_status == DIAGNOSTIC_ONLY:
            # Mốc tham chiếu có prediction hợp lệ cho mọi incident matched.
            base = RcaOutcome(outcome.run_id, outcome.case_id, ELIGIBLE, True, matched=True)
        truth = truths.get(str(outcome.run_id))
        incident = row.get("matched_incident_id")
        constant.append(
            _reference_outcome(
                base, constant_ranking(candidates) if incident else None, truth, candidates.owners
            )
        )
        randomized.append(
            _reference_outcome(
                base,
                random_ranking(candidates, config.random_seed, str(outcome.run_id), incident)
                if incident
                else None,
                truth,
                candidates.owners,
            )
        )
    return {
        CONSTANT: {
            "ranking": list(candidates.order),
            **summarize_outcomes(constant),
            "per_case": summarize_by_case(constant),
        },
        RANDOM: {
            "seed": config.random_seed,
            **summarize_outcomes(randomized),
            "per_case": summarize_by_case(randomized),
            "expectation": random_expectation(len(candidates.order)),
        },
    }


#: Họ so sánh của bảng chính E2 (mục 15.5, 20.7): phương pháp chính là RCA engine; phương pháp
#: so sánh là baseline (gồm baseline nội bộ của engine, phân biệt bằng `model.name`). Mốc constant
#: và random đã có trong từng artifact, không vào họ kiểm định.
PRIMARY_KIND = "rca_engine"
COMPARISON_KINDS = frozenset(
    {
        "rca_engine",
        "manual_baseline_auto",
        "simplerca_baseline",
        "baro_baseline",
        "static_threshold_baseline",
    }
)


def eligible_fault_rows(artifact: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        row["run_id"]: row
        for row in artifact["runs"]
        if row["case_id"] is not None and row["inclusion_status"] in (ELIGIBLE, DIAGNOSTIC_ONLY)
    }


def paired_methods(
    primary: dict[str, Any],
    other: dict[str, Any],
    config: RcaEvaluationConfig,
    label: str,
) -> dict[str, Any]:
    """So ghép cặp hai phương pháp trên cùng run (mục 20.7), chưa hiệu chỉnh Holm.

    Hai artifact phải cùng detection artifact, evaluation config, candidate set, cờ `final_test` và
    cùng tập eligible fault run. Trả số cặp bất đồng Top-1 end-to-end; khi `final_test` thêm
    McNemar exact hai phía và bootstrap ghép cặp của chênh lệch reciprocal rank (primary − other).
    """
    if (
        other["lineage"]["detection_artifact"]["sha256"]
        != (primary["lineage"]["detection_artifact"]["sha256"])
    ):
        raise RcaEvaluationError(f"{label}: khác detection artifact, không ghép cặp được")
    for key in ("evaluation_config", "candidates_config"):
        if other["lineage"][key]["sha256"] != primary["lineage"][key]["sha256"]:
            raise RcaEvaluationError(f"{label}: khác {key} của phương pháp chính")
    final_test = bool(primary["final_test"])
    if bool(other["final_test"]) != final_test:
        raise RcaEvaluationError(f"{label}: khác final_test với phương pháp chính")
    base_rows, other_rows = eligible_fault_rows(primary), eligible_fault_rows(other)
    if set(other_rows) != set(base_rows):
        raise RcaEvaluationError(f"{label}: tập eligible fault run khác phương pháp chính")
    b = c = 0
    pairs = []
    for run_id, row in sorted(base_rows.items()):
        mine, theirs = row["end_to_end_top1_hit"], other_rows[run_id]["end_to_end_top1_hit"]
        b += int(mine and not theirs)
        c += int(theirs and not mine)
        pairs.append(
            (
                row["case_id"],
                run_id,
                row["end_to_end_reciprocal_rank"],
                other_rows[run_id]["end_to_end_reciprocal_rank"],
            )
        )
    entry: dict[str, Any] = {
        "analyst_kind": other["analyst_kind"],
        "n_pairs": len(pairs),
        "primary_only_top1": b,
        "other_only_top1": c,
    }
    if final_test:
        entry["mcnemar_p"] = mcnemar_exact(b, c)
        entry["mrr_difference"] = paired_difference_ci(
            pairs,
            resamples=config.bootstrap_resamples,
            seed=config.bootstrap_seed,
            confidence=config.bootstrap_confidence,
        )
    return entry


def compare_rca(
    primary: dict[str, Any],
    others: list[dict[str, Any]],
    config: RcaEvaluationConfig,
) -> dict[str, Any]:
    """So sánh ghép cặp phương pháp chính với từng phương pháp khác trên cùng run (mục 20.7).

    Mọi artifact phải cùng detection artifact và cùng tập eligible fault run (không ghép run khác
    nhau). McNemar exact cho Top-1 end-to-end, Holm cho cả họ, bootstrap ghép cặp cho chênh lệch
    reciprocal rank. Không phải split test thì chỉ báo số cặp bất đồng.
    """
    if primary["analyst_kind"] != PRIMARY_KIND:
        raise RcaEvaluationError(f"Phương pháp chính phải có analyst_kind {PRIMARY_KIND}")
    final_test = bool(primary["final_test"])
    comparisons: dict[str, dict[str, Any]] = {}
    for other in others:
        name = other["analysis_variant_id"]
        if name in comparisons or name == primary["analysis_variant_id"]:
            raise RcaEvaluationError(f"analysis_variant_id trùng: {name}")
        if other["analyst_kind"] not in COMPARISON_KINDS:
            raise RcaEvaluationError(
                f"{name}: analyst_kind {other['analyst_kind']} không thuộc họ so sánh "
                f"{sorted(COMPARISON_KINDS)} (mốc constant/random đã có trong artifact)"
            )
        comparisons[name] = paired_methods(primary, other, config, name)
    if final_test and comparisons:
        adjusted = holm({name: entry["mcnemar_p"] for name, entry in comparisons.items()})
        for name, value in adjusted.items():
            comparisons[name]["mcnemar_p_holm"] = value
    return {
        "schema": COMPARISON_SCHEMA,
        "primary": primary["analysis_variant_id"],
        "primary_artifact_id": primary["evaluation_artifact_id"],
        "final_test": final_test,
        "statistics": "computed" if final_test else "counts_only",
        "comparisons": comparisons,
    }
