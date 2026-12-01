"""Ranker "Hướng 1" của RCA engine: điểm tuyến tính có giải thích, `verdict` và `RcaIncidentResult`
(blueprint mục 12.4, 12.7, 12.8, 14; catalogue v0 mục 5.2; protocol mục 16, 18.1–18.2).

R(s) = Σ w_k × c_k(s) trên năm thành phần A, T, P, E (task-01) và V (task-02); luật ở mục `ranker`
và `verdict` của `configs/rca-engine-dev-v1.json`. Không đọc ground truth.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..baselines import (
    Anomalies,
    Incident,
    IncidentRecord,
    _iso,
    rank,
    telemetry_quality,
)
from ..schema import INSUFFICIENT_EVIDENCE, RANKED, SCHEMA_VERSION
from .components import ComponentScores, compute_components
from .config import COMPONENT_KEYS, EngineConfig
from .evidence import SUPPORTS, EvidenceResult, RunInputs, collect_evidence

NAME = "rca-engine"
VERSION = "1"


@dataclass
class EngineRun:
    """Một lần chạy engine trên một incident."""

    incident: Incident
    scores: ComponentScores
    evidence: EvidenceResult
    #: candidate → {A, T, P, E, V}.
    components: dict[str, dict[str, float | None]]
    #: Thứ tự theo `rank` (đủ candidate), kể cả khi verdict là insufficient_evidence.
    order: list[tuple[str, float | None]]
    verdict: str
    verdict_reason: str | None

    @property
    def graph(self) -> dict[str, Any] | None:
        return self.scores.graph


def combine(components: dict[str, float | None], weights: dict[str, float]) -> float | None:
    """Σ w × c; thành phần null góp 0; null khi mọi thành phần có trọng số > 0 đều null."""
    used = [key for key in COMPONENT_KEYS if weights[key] > 0]
    if all(components[key] is None for key in used):
        return None
    return sum(weights[key] * (components[key] or 0.0) for key in used)


def component_table(
    scores: ComponentScores, evidence: EvidenceResult, config: EngineConfig
) -> dict[str, dict[str, float | None]]:
    return {
        candidate: {
            **scores.values[candidate],
            "V": evidence.candidates[candidate].strength,
        }
        for candidate in config.candidates.order
    }


def decide(
    order: list[tuple[str, float | None]],
    evidence: EvidenceResult,
    quality_status: str | None,
    config: EngineConfig,
) -> tuple[str, str | None]:
    """`ranked` hoặc `insufficient_evidence` theo thứ tự luật của blueprint mục 12.8."""
    params = config.ranker
    if quality_status in params.fail_quality_status:
        return INSUFFICIENT_EVIDENCE, f"telemetry_quality {quality_status}"
    top, top_score = order[0]
    if top_score is None:
        return INSUFFICIENT_EVIDENCE, "không candidate nào có điểm"
    if params.require_supporting_evidence and not any(
        item["stance"] == SUPPORTS
        for candidate in evidence.candidates.values()
        for item in candidate.items
    ):
        # Không candidate nào có bằng chứng của chính nó (ví dụ chỉ có triệu chứng ở gateway).
        # Xét mọi candidate, không chỉ hạng 1: luật theo hạng 1 làm biến thể ablation (tắt graph)
        # đổi thứ hạng rồi bị từ chối, thổi phồng đóng góp của thành phần bị tắt (review task-03).
        return INSUFFICIENT_EVIDENCE, "không candidate nào có evidence ủng hộ"
    if top_score < params.min_score:
        return INSUFFICIENT_EVIDENCE, f"điểm hạng 1 {top_score:.4g} < min_score"
    second = order[1][1] if len(order) > 1 else None
    if second is not None and top_score - second < params.min_gap_top1_top2:
        return INSUFFICIENT_EVIDENCE, f"khoảng cách hạng 1 − hạng 2 {top_score - second:.4g}"
    return RANKED, None


def _quality_status(telemetry_dir: Path | None) -> str | None:
    if telemetry_dir is None:
        return None
    path = telemetry_dir / "quality-report.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8")).get("overall_status")


def rank_incident(
    scores: ComponentScores,
    evidence: EvidenceResult,
    config: EngineConfig,
    incident: Incident,
    quality_status: str | None = None,
) -> EngineRun:
    """Ghép thành phần và evidence thành ranking + verdict (hàm thuần, dùng cho test)."""
    components = component_table(scores, evidence, config)
    combined = {
        candidate: combine(values, config.ranker.weights)
        for candidate, values in components.items()
    }
    order = rank(
        {candidate: value for candidate, value in combined.items() if value is not None},
        config.candidates,
    )
    verdict, reason = decide(order, evidence, quality_status, config)
    return EngineRun(incident, scores, evidence, components, order, verdict, reason)


def run_engine(
    incident: Incident,
    anomalies: Anomalies,
    config: EngineConfig,
    inputs: RunInputs,
    *,
    features_dir: Path | None,
    telemetry_dir: Path | None,
    graph_out: Path | None = None,
) -> EngineRun:
    scores = compute_components(
        incident,
        anomalies,
        config,
        features_dir=features_dir,
        telemetry_dir=telemetry_dir,
        graph_out=graph_out,
    )
    evidence = collect_evidence(scores, inputs, config)
    return rank_incident(scores, evidence, config, incident, _quality_status(telemetry_dir))


def _rounded(values: dict[str, float | None]) -> dict[str, float | None]:
    return {key: None if value is None else round(value, 6) for key, value in values.items()}


def to_result(
    run: EngineRun,
    record: IncidentRecord,
    anomalies: Anomalies,
    config: EngineConfig,
    *,
    telemetry_dir: Path | None,
    created_at: str,
    inputs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """`RcaIncidentResult` v0; `ranking` rỗng khi insufficient_evidence. Điểm, thành phần và lý do
    của mọi candidate ghi ở `diagnostics` để báo cáo tỷ lệ từ chối (blueprint mục 12.8)."""
    ranking = []
    if run.verdict == RANKED:
        for position, (service, score) in enumerate(run.order):
            found = run.evidence.candidates[service]
            ranking.append(
                {
                    "rank": position + 1,
                    "candidate": {
                        "service": service,
                        "component": found.component,
                        "dependency_identity": found.dependency_identity,
                    },
                    "score": score,
                    "mechanism": found.mechanism,
                    "propagation_path": found.propagation_path,
                    "evidence": found.items,
                    "components": _rounded(run.components[service]),
                }
            )
    return {
        "rca_result_schema_version": SCHEMA_VERSION,
        "incident_id": run.incident.incident_id,
        "run_id": record.run_id,
        "created_at": created_at,
        "window": {
            "start": _iso(run.scores.window_start),
            "end": _iso(run.incident.detected_at),
        },
        "telemetry_quality": telemetry_quality(telemetry_dir),
        "verdict": run.verdict,
        "model": {
            "name": NAME,
            "version": VERSION,
            "graph_ref": run.scores.graph_ref,
            "config_ref": config.config_ref(),
            "parameters": config.parameters(),
            "detector": anomalies.detector,
            "lineage": config.lineage(),
            "inputs": {
                "incident_record_sha256": record.sha256,
                "anomalies": anomalies.path.name,
                "anomalies_sha256": anomalies.sha256,
                "baseline": run.evidence.baseline,
                **(inputs or {}),
            },
        },
        "symptom": dict(run.incident.symptom),
        "ranking": ranking,
        "diagnostics": {
            "verdict_reason": run.verdict_reason,
            "order": [
                {
                    "service": service,
                    "score": score,
                    "components": _rounded(run.components[service]),
                    "missing_modalities": run.evidence.candidates[service].missing_modalities,
                }
                for service, score in run.order
            ],
            "notes": {
                "components": dict(run.scores.notes),
                "evidence": list(run.evidence.notes),
            },
        },
    }
