"""Mốc tham chiếu của RCA (evaluation-protocol-v1 mục 15.2, 18.4): ranking hằng và ngẫu nhiên.

Hai mốc là diagnostic đọc cạnh mọi kết quả, không phải baseline. Chúng không đọc telemetry hay
ground truth: chỉ cần candidate set và định danh incident.
"""

from __future__ import annotations

import random
from fractions import Fraction

from ...rca.schema import CandidateSet

CONSTANT = "constant_ranking_reference"
RANDOM = "random_ranking_reference"


def constant_ranking(candidates: CandidateSet) -> list[str]:
    """Thứ tự tie-break (mục 18.1)."""
    return list(candidates.order)


def random_ranking(candidates: CandidateSet, seed: int, run_id: str, incident_id: str) -> list[str]:
    """Hoán vị đều, tất định theo (seed, run_id, incident_id).

    Seed là chuỗi: `random.Random` băm chuỗi bằng SHA-512 nên kết quả không phụ thuộc
    `PYTHONHASHSEED` hay máy.
    """
    order = list(candidates.order)
    random.Random(f"{seed}:{run_id}:{incident_id}").shuffle(order)
    return order


def random_expectation(size: int) -> dict[str, float]:
    """Kỳ vọng giải tích của hoán vị đều trên `size` candidate (root cause đều ở mọi vị trí)."""
    harmonic = sum(Fraction(1, rank) for rank in range(1, size + 1))
    return {
        "top1": 1 / size,
        "top3": min(3, size) / size,
        "mrr": float(harmonic / size),
        "average_rank": (size + 1) / 2,
    }
