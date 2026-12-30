"""Dạng dữ liệu API trả ra; FastAPI dùng để sinh `/openapi.json`. Thiếu dữ liệu thì là null."""

from __future__ import annotations

from typing import Literal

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
    quality_reasons: list[str] | None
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
    estimated_start_time: str | None
    detected_at: str
    resolved_at: str | None
    symptom_service: str | None
    symptom_ties: list[str]
    verdict: str
    top1: Suspect | None
    quality_status: str | None


class RankedService(Suspect):
    rank: int
    component: str | None
    components: dict[str, float | None] | None
    propagation_path: list[str]
    missing_modalities: list[str]


class Symptom(BaseModel):
    service: str | None
    signal: str | None
    entity: str | None
    first_seen: str | None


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
    symptom_ties: list[str]
    symptom: Symptom | None
    verdict: str
    verdict_reason: str | None
    top1: RankedService | None
    ranking: list[RankedService]
    weights: dict[str, float] | None
    top1_by_method: dict[str, str | None]
    quality_status: str | None
    quality_reasons: list[str] | None
    unavailable_modalities: list[str]
    analysis_finished_at: str | None
    result_sha256: str
    integrity: Literal["ok", "mismatch", "unverified"]
    evaluation: Evaluation | None


class GraphNode(BaseModel):
    id: str
    kind: Literal["service", "infrastructure"]


class GraphEdge(BaseModel):
    """Cạnh đo được. `calls` và `errors` cùng lấy từ một nguồn (`count_source`)."""

    source: str
    target: str
    type: str
    calls: float | None
    errors: float | None


class Graph(BaseModel):
    window_start: str
    window_end: str
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class TimelineCell(BaseModel):
    """`silent`: service ngừng gửi số liệu, engine coi là bất thường dù không có điểm."""

    state: Literal["normal", "abnormal", "silent", "no_data"]
    #: Điểm bất thường (trung bình các nguồn có dữ liệu) chia cho ngưỡng; null khi không có điểm.
    ratio: float | None = None
    #: Tín hiệu mạnh nhất trong cửa sổ; điểm riêng của nó thường cao hơn điểm trung bình.
    signal: str | None = None
    entity: str | None = None


class TimelineRow(BaseModel):
    service: str
    cells: list[TimelineCell]


class TimelineWindow(BaseModel):
    start: str
    end: str
    #: Engine có dùng cửa sổ này để chấm điểm không.
    used: bool


class Timeline(BaseModel):
    windows: list[TimelineWindow]
    rows: list[TimelineRow]
