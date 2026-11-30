"""`RcaIncidentResult` v0 (complex-case-catalogue-and-rca-result-v0 mục 5.2) và luật ranking.

Hai mức kiểm:

- **Schema** (`schema_errors`): trường bắt buộc, kiểu, `verdict`, phiên bản. Dùng khi ghi kết quả
  (`write_result` từ chối) và khi chấm (run thành `diagnostic_only`).
- **Luật ranking** (`ranking_violations`, evaluation-protocol-v1 mục 16.2, 18.1, 18.2): candidate
  thuộc `service-candidates.v1`, tối đa một entry mỗi candidate, đủ candidate, rank liên tiếp,
  score không tăng và hòa theo thứ tự tie-break.

`summary` và mọi chuỗi trích từ log/trace là dữ liệu không tin cậy: chỉ kiểm kiểu, không diễn giải.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from ...telemetry.window import parse_utc

SCHEMA_VERSION = "0"
RANKED = "ranked"
INSUFFICIENT_EVIDENCE = "insufficient_evidence"
VERDICTS = (RANKED, INSUFFICIENT_EVIDENCE)
EVIDENCE_KINDS = ("trace", "log", "metric")


@dataclass(frozen=True)
class CandidateSet:
    version: str
    #: Thứ tự tie-break (mục 18.1).
    order: tuple[str, ...]
    owners: dict[str, str]

    def position(self, service: str) -> int:
        return self.order.index(service)


def _is_time(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parse_utc(value)
    except ValueError:
        return False
    return True


def _is_number(value: Any) -> bool:
    return (
        isinstance(value, int | float)
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def schema_errors(data: Any) -> list[str]:
    """Lỗi schema v0; rỗng là hợp lệ."""
    if not isinstance(data, dict):
        return ["not_an_object"]
    errors: list[str] = []
    if data.get("rca_result_schema_version") != SCHEMA_VERSION:
        errors.append("schema_version")
    for name in ("incident_id",):
        if not isinstance(data.get(name), str) or not data.get(name):
            errors.append(f"{name}_invalid")
    if "run_id" not in data or not (data["run_id"] is None or isinstance(data["run_id"], str)):
        errors.append("run_id_invalid")
    if not _is_time(data.get("created_at")):
        errors.append("created_at_invalid")
    window = data.get("window")
    if not isinstance(window, dict) or not (
        _is_time(window.get("start")) and _is_time(window.get("end"))
    ):
        errors.append("window_invalid")
    elif parse_utc(window["end"]) < parse_utc(window["start"]):
        errors.append("window_reversed")
    if "telemetry_quality" not in data:
        errors.append("telemetry_quality_missing")
    model = data.get("model")
    if (
        not isinstance(model, dict)
        or not all(
            isinstance(model.get(key), str) and model.get(key)
            for key in ("name", "version", "config_ref")
        )
        or not (model.get("graph_ref") is None or isinstance(model.get("graph_ref"), str))
    ):
        errors.append("model_invalid")
    # Ground truth không được nằm trong RcaIncidentResult (catalogue mục 5.2, protocol mục 16.2).
    if "ground_truth" in data:
        errors.append("ground_truth_present")
    symptom = data.get("symptom")
    if symptom is not None and not isinstance(symptom, dict):
        errors.append("symptom_invalid")
    verdict = data.get("verdict")
    if verdict not in VERDICTS:
        errors.append("verdict_invalid")
    ranking = data.get("ranking")
    if not isinstance(ranking, list):
        errors.append("ranking_not_list")
        return errors
    if verdict == INSUFFICIENT_EVIDENCE and ranking:
        errors.append("insufficient_evidence_with_ranking")
    if verdict == RANKED and not ranking:
        errors.append("ranked_without_ranking")
    for position, entry in enumerate(ranking):
        errors.extend(f"ranking[{position}].{error}" for error in _entry_errors(entry))
    return errors


def _entry_errors(entry: Any) -> list[str]:
    if not isinstance(entry, dict):
        return ["not_an_object"]
    errors = []
    if not isinstance(entry.get("rank"), int) or isinstance(entry.get("rank"), bool):
        errors.append("rank_invalid")
    candidate = entry.get("candidate")
    if not isinstance(candidate, dict) or not isinstance(candidate.get("service"), str):
        errors.append("candidate_invalid")
    if "score" not in entry or not (entry["score"] is None or _is_number(entry["score"])):
        errors.append("score_invalid")
    if not (entry.get("mechanism") is None or isinstance(entry.get("mechanism"), str)):
        errors.append("mechanism_invalid")
    if not isinstance(entry.get("propagation_path", []), list):
        errors.append("propagation_path_invalid")
    evidence = entry.get("evidence", [])
    if not isinstance(evidence, list):
        errors.append("evidence_invalid")
    else:
        for item in evidence:
            if not isinstance(item, dict) or item.get("kind") not in EVIDENCE_KINDS:
                errors.append("evidence_invalid")
                break
    return errors


def ranking_violations(data: dict[str, Any], candidates: CandidateSet) -> list[str]:
    """Vi phạm luật ranking (giả định schema đã hợp lệ)."""
    ranking = data["ranking"]
    if data["verdict"] != RANKED:
        return []
    violations: list[str] = []
    services = [entry["candidate"]["service"] for entry in ranking]
    outside = sorted({service for service in services if service not in candidates.order})
    if outside:
        violations.append("candidate_outside_set:" + ",".join(outside))
    if len(services) != len(set(services)):
        violations.append("duplicate_candidate")
    missing = [service for service in candidates.order if service not in services]
    if missing:
        violations.append("missing_candidates:" + ",".join(missing))
    if [entry["rank"] for entry in ranking] != list(range(1, len(ranking) + 1)):
        violations.append("ranks_not_consecutive")
    if not outside and not _ordered(ranking, candidates):
        violations.append("tie_break_or_score_order")
    return violations


def _ordered(ranking: list[dict[str, Any]], candidates: CandidateSet) -> bool:
    """Score không tăng, hòa theo tie-break; score null (candidate không tính được điểm, mục 18.2)
    chỉ được đứng sau mọi entry có score và giữa chúng theo thứ tự tie-break."""
    for upper, lower in zip(ranking, ranking[1:], strict=False):
        a, b = upper["score"], lower["score"]
        if a is None and b is not None:
            return False
        tied = a == b or (a is None and b is None)
        if (b is not None and a is not None and b > a) or (
            tied
            and candidates.position(lower["candidate"]["service"])
            < candidates.position(upper["candidate"]["service"])
        ):
            return False
    return True


def window_of(data: dict[str, Any]) -> tuple[datetime, datetime]:
    return parse_utc(data["window"]["start"]), parse_utc(data["window"]["end"])
