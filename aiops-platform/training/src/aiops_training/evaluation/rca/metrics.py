"""Chỉ số RCA (evaluation-protocol-v1 mục 18.3–18.6, 20.3, 20.6).

Mỗi run có một `RcaOutcome`. Từ đó:

- **Coverage** (mục 18.5): `eligible_fault_runs`, `matched_detected_runs`, `rca_output_runs`
  (verdict `ranked`), `insufficient_evidence_runs`, `rca_evaluable_runs`, `rca_coverage`.
- **Conditional** (mục 18.3): Top-1, Top-3, MRR, Average Rank trên run `rca_evaluable`.
- **End-to-end** (mục 18.6): Top-1, Top-3, MRR trên mọi eligible fault run; không có incident
  matched, không có output hay `insufficient_evidence` là miss và reciprocal rank 0.
- **Owner-level** (diagnostic phụ): như conditional nhưng trên ranking gộp theo owner.

Run `diagnostic_only` (prediction của incident matched sai schema/luật) **vẫn ở trong mẫu số**
`eligible_fault_runs` và end-to-end (miss, reciprocal rank 0), đếm riêng ở
`coverage.diagnostic_only_runs`; nó không vào conditional. Như vậy output sai không làm mẫu số
co lại (mục 18.5, 18.6, 20.6). Run bị detection loại không vào chỉ số nào. Tỉ lệ và trung bình
là null khi mẫu số 0.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any

ELIGIBLE = "eligible"
EXCLUDED = "excluded"
DIAGNOSTIC_ONLY = "diagnostic_only"
RANKED = "ranked"
INSUFFICIENT = "insufficient_evidence"
MISSING = "missing"


@dataclass(frozen=True)
class RcaOutcome:
    run_id: str | None
    case_id: str | None
    inclusion_status: str
    is_fault_run: bool
    matched: bool = False
    #: `ranked` | `insufficient_evidence` | `missing` (incident matched không có output); None khi
    #: không có incident matched.
    output: str | None = None
    rank: int | None = None
    owner_rank: int | None = None
    mechanism_match: bool | None = None

    @property
    def eligible_fault(self) -> bool:
        return self.inclusion_status in (ELIGIBLE, DIAGNOSTIC_ONLY) and self.is_fault_run

    @property
    def evaluable(self) -> bool:
        return (
            self.inclusion_status == ELIGIBLE
            and self.is_fault_run
            and self.matched
            and self.output == RANKED
        )

    def hit(self, k: int) -> bool:
        """End-to-end: miss khi không evaluable."""
        return self.evaluable and self.rank is not None and self.rank <= k

    @property
    def reciprocal_rank(self) -> float:
        return 1.0 / self.rank if self.evaluable and self.rank else 0.0

    @property
    def stratum(self) -> str:
        return self.case_id or "unknown"


def _mean(values: Sequence[float]) -> float | None:
    return sum(values) / len(values) if values else None


def _rank_stats(ranks: Sequence[int]) -> dict[str, Any]:
    return {
        "n": len(ranks),
        "top1": _mean([float(rank == 1) for rank in ranks]),
        "top3": _mean([float(rank <= 3) for rank in ranks]),
        "mrr": _mean([1.0 / rank for rank in ranks]),
        "average_rank": _mean([float(rank) for rank in ranks]),
        "top1_hits": sum(1 for rank in ranks if rank == 1),
        "top3_hits": sum(1 for rank in ranks if rank <= 3),
    }


def summarize_outcomes(outcomes: Iterable[RcaOutcome]) -> dict[str, Any]:
    items = list(outcomes)
    fault = [item for item in items if item.eligible_fault]
    evaluable = [item for item in fault if item.evaluable]
    ranks = [item.rank for item in evaluable if item.rank is not None]
    owner_ranks = [item.owner_rank for item in evaluable if item.owner_rank is not None]
    mechanisms = [item.mechanism_match for item in evaluable if item.mechanism_match is not None]
    eligible = len(fault)
    return {
        "coverage": {
            "eligible_fault_runs": eligible,
            "matched_detected_runs": sum(1 for item in fault if item.matched),
            "rca_output_runs": sum(1 for item in fault if item.matched and item.output == RANKED),
            "insufficient_evidence_runs": sum(
                1 for item in fault if item.matched and item.output == INSUFFICIENT
            ),
            "rca_output_missing_runs": sum(
                1 for item in fault if item.matched and item.output == MISSING
            ),
            "diagnostic_only_runs": sum(
                1 for item in fault if item.inclusion_status == DIAGNOSTIC_ONLY
            ),
            "rca_evaluable_runs": len(evaluable),
            "rca_coverage": len(evaluable) / eligible if eligible else None,
        },
        "conditional": _rank_stats(ranks),
        "end_to_end": {
            "n": eligible,
            "top1": _mean([float(item.hit(1)) for item in fault]),
            "top3": _mean([float(item.hit(3)) for item in fault]),
            "mrr": _mean([item.reciprocal_rank for item in fault]),
            "top1_hits": sum(1 for item in fault if item.hit(1)),
            "top3_hits": sum(1 for item in fault if item.hit(3)),
            "average_rank": None,
            "average_rank_note": "Chỉ có conditional (mục 18.6)",
        },
        "owner_level": {**_rank_stats(owner_ranks), "role": "diagnostic"},
        "mechanism_match": {
            "n": len(mechanisms),
            "matches": sum(1 for value in mechanisms if value),
            "role": "diagnostic",
        },
    }


def summarize_by_case(outcomes: Iterable[RcaOutcome]) -> dict[str, Any]:
    groups: dict[str, list[RcaOutcome]] = defaultdict(list)
    for item in outcomes:
        if item.eligible_fault:
            groups[item.stratum].append(item)
    return {case: summarize_outcomes(group) for case, group in sorted(groups.items())}


def owner_rank(ranking: Sequence[str], owners: dict[str, str], truth_owner: str) -> int | None:
    """Rank của owner `truth_owner` trên ranking gộp theo owner (giữ lần xuất hiện đầu)."""
    collapsed: list[str] = []
    for service in ranking:
        owner = owners.get(service, service)
        if owner not in collapsed:
            collapsed.append(owner)
    return collapsed.index(truth_owner) + 1 if truth_owner in collapsed else None
