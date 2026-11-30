"""Tập ứng viên RCA cho validation `rca-candidates.v1` (evaluation-protocol-v1 mục 6.1.4).

Đọc `configs/rca-candidates-v1.json`, sinh tổ hợp của từng baseline (tích Descartes theo thứ tự khóa
và giá trị khai báo; `tie_rank` là thứ tự đó, tổ hợp đầu là mặc định) và áp luật chọn: Top-1
end-to-end lớn hơn, rồi MRR end-to-end lớn hơn, rồi `tie_rank` nhỏ hơn.
"""

from __future__ import annotations

import hashlib
import itertools
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ...graph.config import TRAINING_ROOT

DEFAULT_RCA_CANDIDATES = TRAINING_ROOT / "configs" / "rca-candidates-v1.json"
BASELINES = (
    "max-anomaly",
    "earliest-anomaly",
    "static-threshold",
    "graph-aware-simple",
    "base-manual-auto",
    "simplerca",
    "baro",
)


class RcaCandidatesError(ValueError):
    pass


@dataclass(frozen=True)
class Combination:
    baseline: str
    combination_id: str
    tie_rank: int
    #: Tham số truyền vào `with_overrides` của config baseline (gồm tham số ghép, ví dụ BARO
    #: `post_seconds` = `pre_seconds`).
    overrides: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class RcaCandidates:
    version: str
    sha256: str
    data: dict[str, Any]

    def combinations(self, baseline: str) -> list[Combination]:
        if baseline not in BASELINES:
            raise RcaCandidatesError(f"Baseline không có trong {self.version}: {baseline}")
        space = self.data["spaces"][baseline]
        keys = list(space["parameters"])
        coupled = space.get("coupled", {})
        result = []
        for rank, values in enumerate(
            itertools.product(*(space["parameters"][key] for key in keys)), start=1
        ):
            overrides = dict(zip(keys, values, strict=True))
            for name, source in coupled.items():
                overrides[name] = overrides[source]
            suffix = ",".join(f"{key}={overrides[key]}" for key in keys)
            result.append(
                Combination(
                    baseline=baseline,
                    combination_id=f"{baseline}:{suffix}" if suffix else f"{baseline}:default",
                    tie_rank=rank,
                    overrides=overrides,
                )
            )
        return result

    def all_combinations(self) -> list[Combination]:
        return [combo for name in BASELINES for combo in self.combinations(name)]


def load_rca_candidates(path: Path = DEFAULT_RCA_CANDIDATES) -> RcaCandidates:
    raw = path.read_bytes()
    data = json.loads(raw)
    candidates = RcaCandidates(
        version=data["candidate_set_version"], sha256=hashlib.sha256(raw).hexdigest(), data=data
    )
    if set(data["spaces"]) != set(BASELINES):
        raise RcaCandidatesError(f"{path}: spaces phải gồm đúng {BASELINES}")
    declared = data["combinations"]
    for name in BASELINES:
        space = data["spaces"][name]
        count = len(candidates.combinations(name))
        if declared.get(name) != count:
            raise RcaCandidatesError(f"{path}: {name} khai báo {declared.get(name)}, sinh {count}")
        if space["parameters"]:
            first = {key: values[0] for key, values in space["parameters"].items()}
            if first != space.get("default"):
                raise RcaCandidatesError(f"{path}: giá trị đầu của {name} phải là mặc định")
    if declared.get("total") != sum(declared[name] for name in BASELINES):
        raise RcaCandidatesError(f"{path}: combinations.total không bằng tổng")
    return candidates


@dataclass(frozen=True)
class Scored:
    combination: Combination
    top1: float
    mrr: float


def select(scored: list[Scored]) -> Scored:
    """Luật chọn của `selection_rule`: Top-1 end-to-end, rồi MRR end-to-end, rồi `tie_rank`."""
    if not scored:
        raise RcaCandidatesError("Không có tổ hợp nào để chọn")
    baselines = {item.combination.baseline for item in scored}
    if len(baselines) != 1:
        raise RcaCandidatesError(f"Mỗi baseline chọn độc lập, nhận {sorted(baselines)}")
    if any(item.top1 is None or item.mrr is None for item in scored):
        raise RcaCandidatesError("Top-1/MRR end-to-end không được rỗng (mẫu số 0)")
    return min(scored, key=lambda item: (-item.top1, -item.mrr, item.combination.tie_rank))
