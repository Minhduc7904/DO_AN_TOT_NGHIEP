"""`service-candidates.v1` (evaluation-protocol-v1 mục 4.1, 18.1): candidate set, thứ tự tie-break,
owner (gộp `X` và `X-worker` cho owner-level Top-K)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from ..graph.config import TRAINING_ROOT
from ..telemetry.identity import CANDIDATE_SET
from .schema import CandidateSet

DEFAULT_CANDIDATES = TRAINING_ROOT / "configs" / "service-candidates-v1.json"


class CandidateSetError(ValueError):
    pass


def load_candidate_set(path: Path = DEFAULT_CANDIDATES) -> tuple[CandidateSet, str]:
    """Candidate set và sha256 của file config."""
    raw = path.read_bytes()
    data = json.loads(raw)
    order = tuple(data["candidates"])
    if set(order) != set(CANDIDATE_SET) or len(order) != len(CANDIDATE_SET):
        raise CandidateSetError(f"{path}: candidate set phải đúng 10 service của mục 4.1")
    owners = dict(data["owners"])
    if set(owners) != set(order):
        raise CandidateSetError(f"{path}: owners phải phủ đúng candidate set")
    return CandidateSet(version=data["candidate_set_version"], order=order, owners=owners), (
        hashlib.sha256(raw).hexdigest()
    )
