"""RCA evaluation config (`configs/rca-evaluation-v1.json`) và `service-candidates.v1`."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ...rca.candidates import CandidateSetError, load_candidate_set
from ...rca.schema import SCHEMA_VERSION, CandidateSet
from ..detection.config import TRAINING_ROOT

DEFAULT_RCA_EVALUATION_CONFIG = TRAINING_ROOT / "configs" / "rca-evaluation-v1.json"


class RcaConfigError(ValueError):
    pass


@dataclass(frozen=True)
class RcaEvaluationConfig:
    version: str
    path: Path
    sha256: str
    protocol_version: str
    analyst_kinds: tuple[str, ...]
    candidates: CandidateSet
    candidates_path: Path
    candidates_sha256: str
    random_seed: int
    bootstrap_resamples: int
    bootstrap_seed: int
    bootstrap_confidence: float
    raw: dict[str, Any]


def load_rca_config(path: Path = DEFAULT_RCA_EVALUATION_CONFIG) -> RcaEvaluationConfig:
    raw = path.read_bytes()
    data = json.loads(raw)
    if data.get("rca_result_schema_version") != SCHEMA_VERSION:
        raise RcaConfigError(f"{path}: chỉ hỗ trợ rca_result_schema_version {SCHEMA_VERSION}")
    candidates_path = TRAINING_ROOT / data["candidates_config"]
    try:
        candidates, candidates_sha = load_candidate_set(candidates_path)
    except CandidateSetError as error:
        raise RcaConfigError(str(error)) from error
    statistics = data["statistics"]["bootstrap"]
    return RcaEvaluationConfig(
        version=data["evaluation_config_version"],
        path=path,
        sha256=hashlib.sha256(raw).hexdigest(),
        protocol_version=data["protocol_version"],
        analyst_kinds=tuple(data["analyst_kinds"]),
        candidates=candidates,
        candidates_path=candidates_path,
        candidates_sha256=candidates_sha,
        random_seed=int(data["references"]["random_seed"]),
        bootstrap_resamples=int(statistics["resamples"]),
        bootstrap_seed=int(statistics["seed"]),
        bootstrap_confidence=float(statistics["confidence"]),
        raw=data,
    )
