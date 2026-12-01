"""Tập ứng viên RCA cho validation: `rca-candidates.v1` (baseline, evaluation-protocol-v1 mục 6.1.4)
và `rca-candidates.v2` (v1 cộng RCA engine, mục 6.1.5).

Đọc file tập ứng viên, sinh tổ hợp của từng phương pháp và áp luật chọn:

- `tie_rank`: số tham số lệch mặc định (ít trước), rồi thứ tự tích Descartes theo thứ tự khóa và giá
  trị khai báo; tổ hợp `tie_rank` 1 là mặc định;
- chọn: số run trúng Top-1 end-to-end nhiều hơn, rồi tổng reciprocal rank lớn hơn (làm tròn 9 chữ
  số), rồi `tie_rank` nhỏ hơn; mọi tổ hợp khai báo phải có đúng một kết quả cùng lineage.
"""

from __future__ import annotations

import copy
import hashlib
import itertools
import json
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any

from ...graph.config import TRAINING_ROOT

DEFAULT_RCA_CANDIDATES = TRAINING_ROOT / "configs" / "rca-candidates-v1.json"
DEFAULT_RCA_CANDIDATES_V2 = TRAINING_ROOT / "configs" / "rca-candidates-v2.json"
ENGINE = "rca-engine"
BASELINES = (
    "max-anomaly",
    "earliest-anomaly",
    "static-threshold",
    "graph-aware-simple",
    "base-manual-auto",
    "simplerca",
    "baro",
)
INTERNAL = ("max-anomaly", "earliest-anomaly", "static-threshold", "graph-aware-simple")


class RcaCandidatesError(ValueError):
    pass


@dataclass(frozen=True)
class Combination:
    baseline: str
    combination_id: str
    tie_rank: int
    #: Tham số cho `with_overrides` của config baseline (gồm tham số ghép, ví dụ BARO
    #: `post_seconds` = `pre_seconds`); chỉ đọc.
    overrides: MappingProxyType = MappingProxyType({})

    @property
    def variant(self) -> str:
        """Thư mục analysis variant (`execution.variant`): `<baseline>-r<tie_rank>`."""
        return f"{self.baseline}-r{self.tie_rank}"


@dataclass(frozen=True)
class RcaCandidates:
    version: str
    sha256: str
    data: dict[str, Any]

    @property
    def methods(self) -> tuple[str, ...]:
        """Bảy baseline, cộng `rca-engine` khi tập có khai báo engine (v2)."""
        return BASELINES + ((ENGINE,) if ENGINE in self.data["spaces"] else ())

    def combinations(self, baseline: str) -> list[Combination]:
        if baseline not in self.methods:
            raise RcaCandidatesError(f"Phương pháp không có trong {self.version}: {baseline}")
        space = self.data["spaces"][baseline]
        presets = space.get("presets", {})
        keys = list(space["parameters"])
        default = space.get("default", {})
        coupled = space.get("coupled", {})
        product = list(itertools.product(*(space["parameters"][key] for key in keys)))
        ordered = sorted(
            enumerate(product),
            key=lambda item: (
                sum(value != default[key] for key, value in zip(keys, item[1], strict=True)),
                item[0],
            ),
        )
        result = []
        for rank, (_, values) in enumerate(ordered, start=1):
            named = dict(zip(keys, values, strict=True))
            # Giá trị dạng tên (preset, ví dụ bộ trọng số) dùng trong combination_id; overrides
            # mang giá trị thật để áp vào config.
            overrides = {
                key: copy.deepcopy(presets[key][value]) if key in presets else value
                for key, value in named.items()
            }
            for name, source in coupled.items():
                overrides[name] = overrides[source]
            suffix = "-".join(f"{key}{named[key]}" for key in keys)
            result.append(
                Combination(
                    baseline=baseline,
                    combination_id=f"{baseline}-{suffix}" if suffix else f"{baseline}-default",
                    tie_rank=rank,
                    overrides=MappingProxyType(overrides),
                )
            )
        return result

    def all_combinations(self) -> list[Combination]:
        return [combo for name in self.methods for combo in self.combinations(name)]


def load_rca_candidates(path: Path = DEFAULT_RCA_CANDIDATES) -> RcaCandidates:
    raw = path.read_bytes()
    data = json.loads(raw)
    candidates = RcaCandidates(
        version=data["candidate_set_version"], sha256=hashlib.sha256(raw).hexdigest(), data=data
    )
    if set(data["spaces"]) not in (set(BASELINES), {*BASELINES, ENGINE}):
        raise RcaCandidatesError(f"{path}: spaces phải gồm đúng {BASELINES} (v2: thêm {ENGINE})")
    declared = data["combinations"]
    for name in candidates.methods:
        space = data["spaces"][name]
        if space["parameters"]:
            first = {key: values[0] for key, values in space["parameters"].items()}
            if first != space.get("default"):
                raise RcaCandidatesError(f"{path}: giá trị đầu của {name} phải là mặc định")
        for key, names in space.get("presets", {}).items():
            unknown = set(space["parameters"].get(key, [])) - set(names)
            if unknown:
                raise RcaCandidatesError(f"{path}: {name}.{key} thiếu preset {sorted(unknown)}")
        count = len(candidates.combinations(name))
        if declared.get(name) != count:
            raise RcaCandidatesError(f"{path}: {name} khai báo {declared.get(name)}, sinh {count}")
    if declared.get("total") != sum(declared[name] for name in candidates.methods):
        raise RcaCandidatesError(f"{path}: combinations.total không bằng tổng")
    return candidates


def apply(combination: Combination) -> tuple[Any, str]:
    """Config baseline đã áp tổ hợp và `config_ref` của nó (cùng đường với cờ CLI)."""
    from ...rca.baro import load_baro_config
    from ...rca.baselines import load_baseline_config
    from ...rca.manual import load_manual_config
    from ...rca.simplerca import load_simplerca_config

    overrides = dict(combination.overrides)
    if combination.baseline == ENGINE:
        from ...rca.engine.config import load_engine_config

        config = load_engine_config().with_overrides(
            weights=dict(overrides["weights"]), max_path_length=int(overrides["max_path_length"])
        )
        return config, config.config_ref()
    if combination.baseline in INTERNAL:
        config = load_baseline_config().with_overrides(**overrides)
        return config, config.config_ref(combination.baseline)
    loader = {
        "base-manual-auto": load_manual_config,
        "simplerca": load_simplerca_config,
        "baro": load_baro_config,
    }[combination.baseline]
    config = loader().with_overrides(**overrides)
    return config, config.config_ref()


@dataclass(frozen=True)
class Scored:
    combination: Combination
    #: Số eligible fault run, số run trúng Top-1 và MRR end-to-end của evaluation artifact.
    n: int
    top1_hits: int
    mrr: float
    #: Khóa lineage phải giống nhau giữa các tổ hợp (sha256 detection artifact, evaluation config,
    #: tập run).
    lineage: tuple = ()


def select(candidates: RcaCandidates, baseline: str, scored: list[Scored]) -> list[Scored]:
    """Bảng xếp hạng theo `selection_rule` (phần tử đầu là tổ hợp được chọn)."""
    declared = {combo.combination_id: combo for combo in candidates.combinations(baseline)}
    seen = [item.combination.combination_id for item in scored]
    if sorted(seen) != sorted(declared) or len(set(seen)) != len(seen):
        missing = sorted(set(declared) - set(seen))
        extra = sorted(set(seen) - set(declared))
        raise RcaCandidatesError(
            f"{baseline}: cần đúng một kết quả mỗi tổ hợp khai báo (thiếu {missing}, thừa {extra})"
        )
    for item in scored:
        if item.combination != declared[item.combination.combination_id]:
            raise RcaCandidatesError(f"{item.combination.combination_id}: khác tổ hợp khai báo")
    if len({(item.n, item.lineage) for item in scored}) != 1:
        raise RcaCandidatesError(f"{baseline}: các tổ hợp không cùng tập run hoặc lineage")
    if any(item.n <= 0 or item.mrr is None for item in scored):
        raise RcaCandidatesError(f"{baseline}: mẫu số end-to-end bằng 0")
    return sorted(
        scored,
        key=lambda item: (
            -item.top1_hits,
            -round(item.mrr * item.n, 9),
            item.combination.tie_rank,
        ),
    )
