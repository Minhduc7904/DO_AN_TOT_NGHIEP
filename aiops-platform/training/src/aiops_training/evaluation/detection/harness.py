"""Chấm detection trên một tập run: đọc incident record và ground truth, ra evaluation artifact.

Evaluation artifact giữ phần detection của evaluation-protocol-v1 mục 22 cho từng run, bảng tổng
hợp mục 20.2, run bị loại theo lý do (mục 20.6), bootstrap CI (mục 20.7) và lineage.

Chặn split test (mục 6.3): run có `spec.split = test` trong run manifest chỉ được chấm khi
`final_test=True`, ở mọi cách gọi (dataset, `--run-id`, Python API); ground truth của run đó không
được đọc trước khi qua bước kiểm này.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from .bootstrap import bootstrap_ci
from .config import (
    TRAINING_ROOT,
    EvaluationConfig,
    late_tolerance_seconds,
    load_candidates,
    portable_path,
)
from .matching import OUTSIDE_INTERVAL, Interval, RunDetection, evaluate_run
from .metrics import RunUnit, summarize
from .peak import PeakPlanError, load_plan_peak
from .records import IncidentRecord, RunTruth, load_incident_record, parse_run_truth

ARTIFACT_SCHEMA = "detection-evaluation-artifact.v1"
GROUND_TRUTH_FILE = "ground-truth.json"
RUN_MANIFEST_FILE = "run-manifest.json"
TEST_SPLIT = "test"
#: Nguồn của `telemetry_quality_status`: gate của run manifest (bản export của runner) hoặc
#: quality report của chính artifact được phân tích (mục 8.2, variant-aware gate).
QUALITY_FROM_RUN_MANIFEST = "run_manifest"
QUALITY_FROM_ARTIFACT = "artifact_quality_report"
#: Đường dẫn (tương đối với `aiops-platform/training`) quyết định kết quả chấm; có thay đổi chưa
#: commit ở đây thì commit ghi trong artifact không mô tả đúng code đã chạy.
CODE_PATHSPEC = ("src", "configs", "pyproject.toml", "uv.lock")


class EvaluationError(ValueError):
    pass


@dataclass(frozen=True)
class RunSlot:
    """Run cần chấm; `run_id` None là slot chưa thu."""

    run_id: str | None
    split: str | None
    case: str | None
    profile: str | None
    align_peak: bool | None = None
    slot_id: str | None = None
    repeat_index: int | None = None
    replaced_run_ids: tuple[str, ...] = ()


def slots_from_dataset(manifest: dict[str, Any], split: str) -> list[RunSlot]:
    return [
        RunSlot(
            run_id=slot.get("run_id"),
            split=slot["split"],
            case=slot.get("case"),
            profile=slot.get("profile"),
            align_peak=slot.get("align_peak"),
            slot_id=slot.get("slot_id"),
            repeat_index=slot.get("repeat_index"),
            replaced_run_ids=tuple(slot.get("replaced_run_ids") or ()),
        )
        for slot in manifest.get("slots", [])
        if slot.get("split") == split
    ]


def slot_from_run_manifest(run_id: str, run_manifest: dict[str, Any]) -> RunSlot:
    """Run ngoài dataset manifest (ví dụ pilot): nhãn phân tầng lấy từ spec của runner."""
    spec = run_manifest.get("spec", {})
    fault = spec.get("fault") or {}
    return RunSlot(
        run_id=run_id,
        split=spec.get("split"),
        case=fault.get("case"),
        profile=(spec.get("workload") or {}).get("profile"),
        align_peak=fault.get("align_peak") if fault else None,
        repeat_index=spec.get("repeat_index"),
    )


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def code_provenance(root: Path = TRAINING_ROOT) -> dict[str, Any]:
    """Commit của code; `dirty` khi `CODE_PATHSPEC` có thay đổi chưa commit (None: không rõ)."""
    try:
        commit = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        status = subprocess.run(
            ["git", "-C", str(root), "status", "--porcelain", "--", *CODE_PATHSPEC],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return {"commit": None, "dirty": None}
    return {"commit": commit, "dirty": bool(status.strip())}


def _iso(moment: datetime | None) -> str | None:
    if moment is None:
        return None
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _read_json(path: Path) -> dict[str, Any] | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def _file_ref(path: Path) -> dict[str, str]:
    return {"path": portable_path(path), "sha256": sha256_file(path)}


_COMBINATION_KEYS = (
    "detector",
    "detector_config_version",
    "incident_config_version",
    "window_seconds",
    "persistence_windows",
    "step_seconds",
    "threshold",
    "detector_config_sha256",
    "incident_config_sha256",
    "model_sha256",
)


def _check_consistent(records: dict[str, IncidentRecord]) -> IncidentRecord:
    first = next(iter(records.values()))
    for run_id, record in records.items():
        for key in _COMBINATION_KEYS:
            if getattr(record, key) != getattr(first, key):
                raise EvaluationError(
                    f"Incident record của {run_id} có {key}={getattr(record, key)!r}, "
                    f"khác {getattr(first, key)!r}: một artifact chỉ chấm một tổ hợp"
                )
    return first


def _expected_scenario(slot: RunSlot) -> str:
    return slot.case if slot.case is not None else "healthy"


def _run_row(
    slot: RunSlot,
    detection: RunDetection | None,
    *,
    config_version: str,
    reasons: list[str],
    gates: dict[str, Any],
    lineage: dict[str, Any],
    truth: RunTruth | None,
    peak: dict[str, Any] | None = None,
    telemetry_artifact: dict[str, Any] | None = None,
) -> dict[str, Any]:
    row: dict[str, Any] = {
        "run_id": slot.run_id,
        "slot_id": slot.slot_id,
        "split": slot.split,
        "scenario_id": truth.scenario_id if truth else None,
        "case_id": slot.case,
        "case_verification_status": truth.verification_result if truth else None,
        "profile": slot.profile,
        "repeat_index": slot.repeat_index,
        "align_peak": slot.align_peak,
        "evaluation_config_version": config_version,
        "inclusion_status": "eligible" if not reasons else "excluded",
        "exclusion_reasons": reasons,
        "execution_status": gates.get("execution"),
        "telemetry_quality_status": gates.get("data_quality"),
        "telemetry_quality_source": gates.get("data_quality_source"),
        "runner_telemetry_quality_status": gates.get("runner_data_quality"),
        "telemetry_artifact": telemetry_artifact,
        "ground_truth_run_status": gates.get("ground_truth"),
    }
    if detection is not None:
        interval = detection.evaluation_interval
        fault = detection.fault_window
        matching = detection.matching_interval
        row.update(
            {
                "evaluation_start": _iso(interval.start),
                "evaluation_end": _iso(interval.end),
                "fault_start": _iso(fault.start) if fault else None,
                "fault_end": _iso(fault.end) if fault else None,
                "matching_interval_end": _iso(matching.end) if matching else None,
                **detection.detection_fields(),
                "false_alarms": detection.false_alarms,
                "false_alarm_exposure_seconds": detection.exposure_s,
                "incidents": [
                    {
                        "incident_id": incident.incident_id,
                        "detected_at": _iso(incident.detected_at),
                        "label": detection.labels[incident.incident_id],
                    }
                    for incident in detection.incidents
                ],
                "diagnostic_outside_interval": sum(
                    1 for label in detection.labels.values() if label == OUTSIDE_INTERVAL
                ),
            }
        )
        if detection.peak is not None:
            row["peak_segment"] = {
                "start": _iso(detection.peak["start"]),
                "end": _iso(detection.peak["end"]),
                "false_alarms": detection.peak["false_alarms"],
                "exposure_seconds": detection.peak["exposure_s"],
            }
    if peak is not None:
        row["peak_status"] = peak
    row["lineage"] = lineage
    return row


def _guard_test_split(run_id: str | None, split: str | None, final_test: bool) -> None:
    if final_test:
        return
    if split == TEST_SPLIT or (run_id or "").startswith(f"{TEST_SPLIT}-"):
        raise EvaluationError(
            f"{run_id or 'Tập run'} thuộc split test: chỉ chấm với final_test (sau freeze, mục 6.3)"
        )


def _resolve_split(slot: RunSlot, spec_split: str | None, final_test: bool) -> str | None:
    """Split của run: `spec.split` của run manifest, thiếu thì `slot.split` của dataset.

    Mọi nguồn (kể cả tiền tố `test-` của `run_id`) đều được kiểm chặn test. Không xác định được
    split thì không loại trừ được khả năng là run test, nên từ chối khi không có `final_test`.
    """
    for candidate in (spec_split, slot.split):
        _guard_test_split(slot.run_id, candidate, final_test)
    resolved = spec_split if spec_split is not None else slot.split
    if resolved is None and not final_test:
        raise EvaluationError(
            f"{slot.run_id}: không xác định được split (run manifest và dataset đều không ghi); "
            "chỉ chấm với final_test"
        )
    return resolved


def _prepare(
    slot: RunSlot,
    *,
    runs_dir: Path,
    incidents_template: str,
    config: EvaluationConfig,
    split: str | None,
    final_test: bool,
    quality_reports_template: str | None = None,
) -> dict[str, Any]:
    """Đọc run manifest, ground truth, incident record của một slot và ghi lý do loại.

    `quality_reports_template` (có `{run_id}`): trạng thái chất lượng lấy từ quality report của
    artifact được phân tích (export của pipeline, artifact suy giảm) thay cho gate của run manifest;
    gate của runner vẫn ghi lại ở `runner_telemetry_quality_status`.
    """
    reasons: list[str] = []
    entry: dict[str, Any] = {"slot": slot, "reasons": reasons, "gates": {}, "lineage": {}}
    gates, lineage = entry["gates"], entry["lineage"]
    _guard_test_split(slot.run_id, slot.split, final_test)
    if slot.run_id is None:
        reasons.append("run_not_collected")
        return entry
    run_dir = runs_dir / slot.run_id
    manifest_path = run_dir / RUN_MANIFEST_FILE
    run_manifest = _read_json(manifest_path)
    if run_manifest is None:
        # Không biết split của run nên không đọc ground truth.
        reasons.append("run_manifest_missing")
        return entry
    run_split = _resolve_split(slot, (run_manifest.get("spec") or {}).get("split"), final_test)
    if split is not None and run_split != split:
        raise EvaluationError(
            f"{slot.run_id}: run thuộc split {run_split!r}, đang chấm split {split!r}"
        )
    lineage["run_manifest_ref"] = _file_ref(manifest_path)
    entry["run_manifest"] = run_manifest
    manifest_gates = run_manifest.get("gates") or {}
    gates["execution"] = (manifest_gates.get("execution") or {}).get("result")
    gates["runner_data_quality"] = manifest_gates.get("data_quality")
    gates["data_quality"] = manifest_gates.get("data_quality")
    gates["data_quality_source"] = QUALITY_FROM_RUN_MANIFEST
    if quality_reports_template is not None:
        gates["data_quality_source"] = QUALITY_FROM_ARTIFACT
        gates["data_quality"] = None
        report_path = Path(quality_reports_template.format(run_id=slot.run_id))
        report = _read_json(report_path)
        if report is not None:
            if not isinstance(report, dict) or report.get("run_id") != slot.run_id:
                raise EvaluationError(
                    f"{report_path}: không phải quality report của run {slot.run_id!r}"
                )
            lineage["quality_report_ref"] = _file_ref(report_path)
            gates["data_quality"] = report.get("overall_status")
            degradation = report.get("degradation") or {}
            # Danh tính artifact được phân tích: để so biến thể kiểm đúng điều kiện và đúng nguồn.
            entry["telemetry_artifact"] = {
                "artifact_id": report.get("artifact_id"),
                "variant_kind": report.get("variant_kind"),
                "analysis_variant_id": degradation.get("analysis_variant_id"),
                "source_artifact_id": degradation.get("source_artifact_id"),
                "quality_reasons": list(report.get("reasons") or []),
                "other_reasons": degradation.get("other_reasons"),
            }
    if gates["execution"] != "pass":
        reasons.append("execution_gate_failed")
    if gates["data_quality"] not in config.accepted_quality_statuses:
        reasons.append(
            "telemetry_quality_fail"
            if gates["data_quality"] == "fail"
            else "telemetry_quality_missing"
        )

    truth_path = run_dir / GROUND_TRUTH_FILE
    truth_data = _read_json(truth_path)
    if truth_data is None:
        reasons.append("ground_truth_missing")
    else:
        lineage["run_ground_truth_ref"] = _file_ref(truth_path)
        status = truth_data.get("run_status")
        gates["ground_truth"] = status
        if status is None:
            reasons.append("ground_truth_run_status_missing")
        elif status != "valid":
            reasons.append(f"ground_truth_{status}")
        else:
            truth = parse_run_truth(truth_data)
            entry["truth"] = truth
            if truth.scenario_id != _expected_scenario(slot) or truth.is_fault_run != (
                slot.case is not None
            ):
                reasons.append("ground_truth_case_mismatch")

    incident_path = Path(incidents_template.format(run_id=slot.run_id))
    if not incident_path.is_file():
        reasons.append("incident_record_missing")
    else:
        record = load_incident_record(incident_path)
        if record.run_id != slot.run_id:
            raise EvaluationError(
                f"{incident_path}: run_id {record.run_id!r} khác run {slot.run_id!r}"
            )
        lineage["incident_artifact_ref"] = _file_ref(incident_path)
        lineage["incident_record_lineage"] = record.lineage
        entry["record"] = record
    return entry


def _peak_for(
    entry: dict[str, Any], truth: RunTruth, config: EvaluationConfig, load_dir: Path
) -> tuple[Any, dict[str, Any]]:
    workload = entry["run_manifest"].get("workload") or {}
    plan = workload.get("plan_path")
    try:
        plan_peak, reference = load_plan_peak(
            load_dir / plan if plan else None,
            workload.get("plan_sha256"),
            warmup_s=config.warmup_s,
            duration_s=config.peak_duration_s,
            step_s=config.peak_scan_step_s,
        )
    except PeakPlanError as error:
        return None, {"status": "unavailable", "reason": error.reason, "detail": str(error)}
    entry["lineage"]["peak_plan_ref"] = reference
    return plan_peak.anchor(truth.workload_start), {"status": "ok"}


def evaluate_detection(
    slots: list[RunSlot],
    *,
    runs_dir: Path,
    incidents_template: str,
    config: EvaluationConfig,
    config_path: Path,
    load_dir: Path,
    quality_reports_template: str | None = None,
    dataset: dict[str, Any] | None = None,
    dataset_path: Path | None = None,
    split: str | None = None,
    final_test: bool = False,
    allow_dirty: bool = False,
    bootstrap: bool = True,
    generated_at: datetime | None = None,
    code: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if "{run_id}" not in incidents_template:
        raise EvaluationError("Mẫu đường dẫn incident record phải chứa {run_id}")
    if quality_reports_template is not None and "{run_id}" not in quality_reports_template:
        raise EvaluationError("Mẫu đường dẫn quality report phải chứa {run_id}")
    _guard_test_split(None, split, final_test)
    code = code if code is not None else code_provenance()
    # dirty None (không gọi được git) coi như dirty: không chứng minh được code đã commit.
    if code.get("dirty") is not False and not allow_dirty:
        raise EvaluationError(
            "Code training có thay đổi chưa commit hoặc không kiểm được bằng git: commit trước khi "
            "chấm (hoặc allow_dirty; artifact ghi analysis_code_dirty)"
        )
    candidates_path = config.candidates_path
    candidates = load_candidates(candidates_path)

    prepared = [
        _prepare(
            slot,
            runs_dir=runs_dir,
            incidents_template=incidents_template,
            config=config,
            split=split,
            final_test=final_test,
            quality_reports_template=quality_reports_template,
        )
        for slot in slots
    ]
    records = {e["slot"].run_id: e["record"] for e in prepared if "record" in e}
    if not records:
        raise EvaluationError("Không có incident record nào để xác định tổ hợp được chấm")
    combo = _check_consistent(records)
    if combo.step_seconds != candidates.get("step_seconds"):
        raise EvaluationError(
            f"step_seconds {combo.step_seconds} khác tập ứng viên "
            f"({candidates.get('step_seconds')})"
        )
    tolerance = late_tolerance_seconds(candidates, combo.window_seconds, combo.persistence_windows)

    units: list[RunUnit] = []
    rows: list[dict[str, Any]] = []
    for entry in prepared:
        slot: RunSlot = entry["slot"]
        reasons = entry["reasons"]
        truth: RunTruth | None = entry.get("truth")
        detection = None
        peak_status = None
        if not reasons and truth is not None:
            start = truth.workload_start + timedelta(seconds=config.warmup_s)
            interval = Interval(start, truth.workload_end) if start <= truth.workload_end else None
            fault_window = (
                Interval(truth.fault_start, truth.fault_end) if truth.is_fault_run else None
            )
            if interval is None or (
                fault_window is not None
                and not (
                    interval.start <= fault_window.start
                    and fault_window.end + timedelta(seconds=tolerance) <= interval.end
                )
            ):
                reasons.append("evaluation_interval_invalid")
            peak = None
            if not reasons and not truth.is_fault_run and slot.profile in config.peak_profiles:
                peak, peak_status = _peak_for(entry, truth, config, load_dir)
            if not reasons:
                detection = evaluate_run(
                    slot.run_id,
                    entry["record"].incidents,
                    interval,
                    fault_window=fault_window,
                    late_tolerance_s=tolerance,
                    exclude_late_tolerance_tail=config.exclude_late_tolerance_tail,
                    peak=peak,
                )
                units.append(
                    RunUnit(
                        detection=detection,
                        case=slot.case,
                        profile=str(slot.profile),
                        align_peak=slot.align_peak,
                    )
                )
        rows.append(
            _run_row(
                slot,
                detection,
                config_version=config.version,
                reasons=reasons,
                gates=entry["gates"],
                lineage=entry["lineage"],
                truth=truth,
                peak=peak_status,
                telemetry_artifact=entry.get("telemetry_artifact"),
            )
        )

    excluded: dict[str, list[str]] = {}
    for row in rows:
        for reason in row["exclusion_reasons"]:
            excluded.setdefault(reason, []).append(str(row["run_id"] or row["slot_id"]))
    peak_unavailable: dict[str, list[str]] = {}
    for row in rows:
        status = row.get("peak_status")
        if status and status["status"] != "ok":
            peak_unavailable.setdefault(status["reason"], []).append(row["run_id"])
    eligible = [row for row in rows if row["inclusion_status"] == "eligible"]

    summary = summarize(units, config.false_alarm_cap_per_hour)
    summary["n_slots"] = len(rows)
    summary["eligible_run_ids"] = sorted(row["run_id"] for row in eligible)
    summary["included_by_quality"] = dict(
        sorted(Counter(str(row["telemetry_quality_status"]) for row in eligible).items())
    )
    summary["telemetry_quality_source"] = (
        QUALITY_FROM_ARTIFACT if quality_reports_template is not None else QUALITY_FROM_RUN_MANIFEST
    )
    summary["excluded_count"] = sum(1 for row in rows if row["exclusion_reasons"])
    summary["excluded_by_reason"] = {k: sorted(v) for k, v in sorted(excluded.items())}
    # Run bị thay theo mục 8.6: giữ trong dataset để audit, không chấm.
    summary["replaced_runs"] = {
        str(slot.slot_id): list(slot.replaced_run_ids) for slot in slots if slot.replaced_run_ids
    }
    summary["peak_unavailable_by_reason"] = peak_unavailable

    lineage = {
        "evaluation_config": {
            **_file_ref(config_path),
            "evaluation_config_version": config.version,
        },
        "candidates_config": {
            **_file_ref(candidates_path),
            "candidate_set_version": candidates.get("candidate_set_version"),
        },
        "dataset_manifest": (
            {**_file_ref(dataset_path), "dataset_id": (dataset or {}).get("dataset_id")}
            if dataset_path
            else None
        ),
        "analysis_code_commit": code.get("commit"),
        "analysis_code_dirty": code.get("dirty"),
        "allow_dirty": allow_dirty,
    }
    # Id chỉ băm nội dung (sha256) và run_id, không băm đường dẫn: cùng đầu vào ở máy khác cùng id.
    identity = json.dumps(
        {
            "config": lineage["evaluation_config"]["sha256"],
            "candidates": lineage["candidates_config"]["sha256"],
            "dataset": lineage["dataset_manifest"]["sha256"] if dataset_path else None,
            "code": code.get("commit"),
            "final_test": final_test,
            "quality_source": summary["telemetry_quality_source"],
            "runs": [
                {
                    "run_id": row["run_id"],
                    "slot_id": row["slot_id"],
                    **{
                        name: ref["sha256"]
                        for name, ref in row["lineage"].items()
                        if isinstance(ref, dict) and "sha256" in ref
                    },
                }
                for row in rows
            ],
        },
        sort_keys=True,
    )
    return {
        "schema": ARTIFACT_SCHEMA,
        "evaluation_artifact_id": "det-eval-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
        "protocol_version": config.raw.get("protocol_version"),
        "evaluation_config_version": config.version,
        "generated_at": _iso(generated_at or datetime.now(UTC)),
        "dataset_id": (dataset or {}).get("dataset_id"),
        "split": split,
        "final_test": final_test,
        "detector": combo.detector,
        "detector_config_version": combo.detector_config_version,
        "incident_config_version": combo.incident_config_version,
        "threshold": combo.threshold,
        "detector_config_sha256": combo.detector_config_sha256,
        "incident_config_sha256": combo.incident_config_sha256,
        "model_sha256": combo.model_sha256,
        "window_seconds": combo.window_seconds,
        "persistence_windows": combo.persistence_windows,
        "step_seconds": combo.step_seconds,
        "late_tolerance_seconds": tolerance,
        "early_tolerance_seconds": config.early_tolerance_s,
        "summary": summary,
        "bootstrap": (
            bootstrap_ci(
                units,
                resamples=config.bootstrap_resamples,
                seed=config.bootstrap_seed,
                confidence=config.bootstrap_confidence,
            )
            if bootstrap
            else None
        ),
        "runs": rows,
        "lineage": lineage,
    }
