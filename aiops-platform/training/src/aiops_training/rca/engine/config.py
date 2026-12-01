"""Config của RCA engine (`rca-engine-dev.v1`): tham số thành phần điểm, cửa sổ, công tắc ablation.

Config là nguồn duy nhất của tham số; `ComponentParams.to_json()` trả tham số hiệu lực của thành
phần (task-03 ghi vào `model.parameters` và băm vào `config_ref`).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from ...graph.config import TRAINING_ROOT, GraphConfig, load_graph_config
from ...graph.ownership import OwnerMap, load_owner_map
from ..candidates import load_candidate_set
from ..schema import CandidateSet

DEFAULT_ENGINE_CONFIG = TRAINING_ROOT / "configs" / "rca-engine-dev-v1.json"
SYNC, ASYNC, AUTH, SHARED = "sync", "async", "auth", "shared-resource"
EXPLAINING_EDGE_TYPES = (SYNC, ASYNC, AUTH, SHARED)
EDGE_SIGNALS = ("edge.error_ratio", "edge.timeout_ratio", "edge.duration_p95")
COMPONENT_KEYS = ("A", "T", "P", "E", "V")
EVIDENCE_MODALITIES = ("metrics", "traces", "logs")


class EngineConfigError(ValueError):
    pass


@dataclass(frozen=True)
class ComponentParams:
    lookback_seconds: float
    temporal_tolerance_seconds: float
    graph_window_seconds: float
    max_path_length: int
    edge_type_prior: dict[str, float]
    path_tolerance_seconds: dict[str, float]
    mismatch_factor: float
    no_evidence_factor: float
    edge_signals: tuple[str, ...]
    edge_z_floor: float
    graph_enabled: bool
    temporal_enabled: bool

    def to_json(self) -> dict[str, Any]:
        return {
            "lookback_seconds": self.lookback_seconds,
            "temporal_tolerance_seconds": self.temporal_tolerance_seconds,
            "graph_window_seconds": self.graph_window_seconds,
            "max_path_length": self.max_path_length,
            "edge_type_prior": dict(sorted(self.edge_type_prior.items())),
            "path_tolerance_seconds": dict(sorted(self.path_tolerance_seconds.items())),
            "mismatch_factor": self.mismatch_factor,
            "no_evidence_factor": self.no_evidence_factor,
            "edge_signals": list(self.edge_signals),
            "edge_z_floor": self.edge_z_floor,
            "ablation": {"graph": self.graph_enabled, "temporal": self.temporal_enabled},
        }


@dataclass(frozen=True)
class EvidenceParams:
    per_candidate: int
    summary_max_chars: int
    z_saturation: float
    slow_expected_fraction: float
    trace_saturation: int
    log_saturation: int
    #: Modality evidence được dùng (ablation RQ1).
    modalities: tuple[str, ...] = EVIDENCE_MODALITIES

    def to_json(self) -> dict[str, Any]:
        return {**self.__dict__, "modalities": list(self.modalities)}


def _evidence(data: dict[str, Any]) -> EvidenceParams:
    section = data["evidence"]
    modalities = tuple((data.get("ablation") or {}).get("modalities", EVIDENCE_MODALITIES))
    params = EvidenceParams(
        per_candidate=int(section["per_candidate"]),
        summary_max_chars=int(section["summary_max_chars"]),
        z_saturation=float(section["z_saturation"]),
        slow_expected_fraction=float(section["slow_expected_fraction"]),
        trace_saturation=int(section["trace_saturation"]),
        log_saturation=int(section["log_saturation"]),
        modalities=modalities,
    )
    errors = []
    if params.per_candidate < 1 or params.summary_max_chars < 20:
        errors.append("per_candidate >= 1, summary_max_chars >= 20")
    if params.z_saturation <= 0:
        errors.append("z_saturation > 0")
    if not 0 <= params.slow_expected_fraction < 1:
        errors.append("0 <= slow_expected_fraction < 1")
    if params.trace_saturation < 1 or params.log_saturation < 1:
        errors.append("trace_saturation, log_saturation >= 1")
    if not params.modalities or set(params.modalities) - set(EVIDENCE_MODALITIES):
        errors.append(f"ablation.modalities phải là tập con khác rỗng của {EVIDENCE_MODALITIES}")
    if errors:
        raise EngineConfigError("evidence: " + "; ".join(errors))
    return params


@dataclass(frozen=True)
class RankerParams:
    weights: dict[str, float]
    fail_quality_status: tuple[str, ...]
    require_supporting_evidence: bool
    min_score: float
    min_gap_top1_top2: float

    def to_json(self) -> dict[str, Any]:
        return {
            "weights": {key: self.weights[key] for key in COMPONENT_KEYS},
            "fail_quality_status": list(self.fail_quality_status),
            "require_supporting_evidence": self.require_supporting_evidence,
            "min_score": self.min_score,
            "min_gap_top1_top2": self.min_gap_top1_top2,
        }


def _ranker(data: dict[str, Any]) -> RankerParams:
    verdict = data["verdict"]
    status = verdict["fail_quality_status"]
    if not isinstance(status, list) or not all(isinstance(item, str) for item in status):
        raise EngineConfigError("verdict.fail_quality_status phải là danh sách chuỗi")
    params = RankerParams(
        weights={str(k): float(v) for k, v in data["ranker"]["weights"].items()},
        fail_quality_status=tuple(verdict["fail_quality_status"]),
        require_supporting_evidence=bool(verdict["require_supporting_evidence"]),
        min_score=float(verdict["min_score"]),
        min_gap_top1_top2=float(verdict["min_gap_top1_top2"]),
    )
    validate_ranker(params)
    return params


def validate_ranker(params: RankerParams) -> None:
    errors = []
    if set(params.weights) != set(COMPONENT_KEYS):
        errors.append(f"weights phải có đúng {list(COMPONENT_KEYS)}")
    elif any(value < 0 for value in params.weights.values()) or not any(params.weights.values()):
        errors.append("weights phải >= 0 và có ít nhất một trọng số > 0")
    if params.min_score < 0 or params.min_gap_top1_top2 < 0:
        errors.append("min_score, min_gap_top1_top2 phải >= 0")
    if errors:
        raise EngineConfigError("ranker/verdict: " + "; ".join(errors))


@dataclass(frozen=True)
class EngineConfig:
    version: str
    sha256: str
    data: dict[str, Any]
    candidates: CandidateSet
    candidates_sha256: str
    owner_map: OwnerMap
    graph_config: GraphConfig
    components: ComponentParams
    evidence: EvidenceParams
    ranker: RankerParams
    #: Cạnh bàn giao qua DB của graph config (`handoff_edges`), dùng ngữ nghĩa async trong P.
    handoff_pairs: frozenset[tuple[str, str]] = frozenset()

    def with_overrides(
        self,
        *,
        weights: dict[str, float] | None = None,
        max_path_length: int | None = None,
        edge_type_prior: dict[str, float] | None = None,
        min_score: float | None = None,
        min_gap_top1_top2: float | None = None,
        require_supporting_evidence: bool | None = None,
    ) -> EngineConfig:
        """Ghi đè tham số còn mở (task-04 khai báo không gian, task-05 chọn trên validation, chạy
        qua cờ CLI như baseline); `config_ref` băm tham số hiệu lực nên khác theo tổ hợp."""
        components = self.components
        if max_path_length is not None or edge_type_prior is not None:
            components = replace(
                components,
                max_path_length=int(max_path_length)
                if max_path_length is not None
                else components.max_path_length,
                edge_type_prior={**components.edge_type_prior, **(edge_type_prior or {})},
            )
            validate(components)
        ranker = replace(
            self.ranker,
            weights={**self.ranker.weights, **(weights or {})},
            min_score=self.ranker.min_score if min_score is None else float(min_score),
            min_gap_top1_top2=self.ranker.min_gap_top1_top2
            if min_gap_top1_top2 is None
            else float(min_gap_top1_top2),
            require_supporting_evidence=self.ranker.require_supporting_evidence
            if require_supporting_evidence is None
            else bool(require_supporting_evidence),
        )
        validate_ranker(ranker)
        return replace(self, components=components, ranker=ranker)

    def parameters(self) -> dict[str, Any]:
        """Tham số hiệu lực (vào `model.parameters` và băm vào `config_ref`)."""
        return {
            "components": self.components.to_json(),
            "evidence": self.evidence.to_json(),
            "ranker": self.ranker.to_json(),
        }

    def config_ref(self) -> str:
        """`<rca_config_version>#rca-engine:<sha12>`; sha băm tham số hiệu lực và lineage, nên đổi
        tham số hay file config liên quan mà không bump version vẫn ra config_ref khác."""
        encoded = json.dumps(
            {"parameters": self.parameters(), "lineage": self.lineage()}, sort_keys=True
        ).encode()
        return f"{self.version}#rca-engine:{hashlib.sha256(encoded).hexdigest()[:12]}"

    def lineage(self) -> dict[str, str]:
        return {
            "rca_config_version": self.version,
            "engine_config_sha256": self.sha256,
            "candidate_set_version": self.candidates.version,
            "candidates_sha256": self.candidates_sha256,
            "owner_map_version": self.owner_map.version,
            "owner_map_sha256": self.owner_map.sha256,
            "graph_config_version": self.graph_config.version,
            "graph_config_sha256": self.graph_config.sha256,
        }


def _components(data: dict[str, Any]) -> ComponentParams:
    components = data["components"]
    propagation = components["propagation"]
    consistency = propagation["temporal_consistency"]
    prior = {str(k): float(v) for k, v in propagation["edge_type_prior"].items()}
    tolerance = {str(k): float(v) for k, v in consistency["tolerance_seconds"].items()}
    ablation = data.get("ablation") or {}
    params = ComponentParams(
        lookback_seconds=float(data["window"]["lookback_seconds"]),
        temporal_tolerance_seconds=float(components["temporal"]["tolerance_seconds"]),
        graph_window_seconds=float(propagation["graph_window_seconds"]),
        max_path_length=int(propagation["max_path_length"]),
        edge_type_prior=prior,
        path_tolerance_seconds=tolerance,
        mismatch_factor=float(consistency["mismatch_factor"]),
        no_evidence_factor=float(consistency["no_evidence_factor"]),
        edge_signals=tuple(components["edge_degradation"]["signals"]),
        edge_z_floor=float(components["edge_degradation"]["z_floor"]),
        graph_enabled=bool(ablation.get("graph", True)),
        temporal_enabled=bool(ablation.get("temporal", True)),
    )
    validate(params)
    return params


def validate(params: ComponentParams) -> None:
    errors = []
    if set(params.edge_type_prior) != set(EXPLAINING_EDGE_TYPES):
        errors.append(f"edge_type_prior phải có đúng {list(EXPLAINING_EDGE_TYPES)}")
    if set(params.path_tolerance_seconds) != set(EXPLAINING_EDGE_TYPES):
        errors.append(f"tolerance_seconds phải có đúng {list(EXPLAINING_EDGE_TYPES)}")
    if any(not 0 <= value <= 1 for value in params.edge_type_prior.values()):
        errors.append("edge_type_prior phải trong [0, 1] (P(s) là phần triệu chứng giải thích)")
    if any(value < 0 for value in params.path_tolerance_seconds.values()):
        errors.append("tolerance_seconds phải >= 0")
    if params.max_path_length < 1:
        errors.append("max_path_length phải >= 1")
    for name in ("mismatch_factor", "no_evidence_factor"):
        if not 0 <= getattr(params, name) <= 1:
            errors.append(f"{name} phải trong [0, 1]")
    if params.lookback_seconds < 0 or params.temporal_tolerance_seconds < 0:
        errors.append("lookback_seconds, temporal tolerance_seconds phải >= 0")
    if params.graph_window_seconds <= 0:
        errors.append("graph_window_seconds phải > 0")
    if params.edge_z_floor <= 0:
        errors.append("z_floor phải > 0")
    unknown = set(params.edge_signals) - set(EDGE_SIGNALS)
    if unknown or not params.edge_signals:
        errors.append(f"signals của edge_degradation phải là tập con khác rỗng của {EDGE_SIGNALS}")
    if errors:
        raise EngineConfigError("; ".join(errors))


def load_engine_config(path: Path = DEFAULT_ENGINE_CONFIG) -> EngineConfig:
    raw = path.read_bytes()
    data = json.loads(raw)
    try:
        return _load(raw, data)
    except KeyError as error:
        raise EngineConfigError(f"{path}: thiếu khóa {error}") from error


def _load(raw: bytes, data: dict[str, Any]) -> EngineConfig:
    candidates, candidates_sha = load_candidate_set(TRAINING_ROOT / data["candidates_config"])
    graph_path = TRAINING_ROOT / data["graph_config"]
    handoff = json.loads(graph_path.read_text(encoding="utf-8")).get("handoff_edges", [])
    return EngineConfig(
        version=data["rca_config_version"],
        sha256=hashlib.sha256(raw).hexdigest(),
        data=data,
        candidates=candidates,
        candidates_sha256=candidates_sha,
        owner_map=load_owner_map(TRAINING_ROOT / data["owner_map"]),
        graph_config=load_graph_config(graph_path),
        components=_components(data),
        evidence=_evidence(data),
        ranker=_ranker(data),
        handoff_pairs=frozenset(
            pair
            for entry in handoff
            for pair in ((entry["source"], entry["target"]), (entry["target"], entry["source"]))
        ),
    )
