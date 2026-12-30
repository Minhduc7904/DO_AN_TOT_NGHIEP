"""Dạng dữ liệu API trả ra; FastAPI dùng để sinh `/openapi.json`. Thiếu dữ liệu thì là null."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel


class ErrorBody(BaseModel):
    code: str
    message: str


class Health(BaseModel):
    status: Literal["ok", "degraded"]
    analyses: int
    incidents: int
    skipped: int
    not_completed: int


class AnalysisRow(BaseModel):
    run_id: str
    analysis_id: str
    finished_at: str | None
    quality_status: str | None
    unavailable_modalities: list[str]
    incident_ids: list[str]


class Suspect(BaseModel):
    service: str
    score: float | None
    mechanism: str | None


class IncidentRow(BaseModel):
    run_id: str
    analysis_id: str
    incident_id: str
    detected_at: str
    symptom_service: str | None
    verdict: str
    top1: Suspect | None
    quality_status: str | None


class RankedService(Suspect):
    rank: int
    component: str | None
    components: dict[str, float | None] | None
    propagation_path: list[str]
    missing_modalities: list[str]
    supporting_evidence: int
    refuting_evidence: int


class Evaluation(BaseModel):
    status: Literal["scored", "not_scored"]
    root_cause_service: str | None
    top1_correct: bool | None


class IncidentDetail(BaseModel):
    run_id: str
    analysis_id: str
    incident_id: str
    estimated_start_time: str | None
    detected_at: str
    resolved_at: str | None
    duration_s: float | None
    symptom_service: str | None
    symptom: dict[str, Any] | None
    verdict: str
    verdict_reason: str | None
    top1: RankedService | None
    ranking: list[RankedService]
    weights: dict[str, float] | None
    top1_by_method: dict[str, str | None]
    quality_status: str | None
    unavailable_modalities: list[str]
    analysis_finished_at: str | None
    result_sha256: str
    integrity: Literal["ok", "mismatch", "unverified"]
    evaluation: Evaluation | None
