"""Thống kê cho RCA (evaluation-protocol-v1 mục 20.7): bootstrap CI phân tầng theo case, McNemar
exact cho Top-1 ghép cặp kèm Holm, bootstrap ghép cặp cho chênh lệch MRR.

Chỉ dùng khi chấm split test; trên validation harness chỉ báo số đếm.
"""

from __future__ import annotations

import random
from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from math import comb
from typing import Any, TypeVar

from ..detection.bootstrap import percentile

T = TypeVar("T")


def _strata(units: Sequence[T], stratum: Callable[[T], str], key: Callable[[T], str]) -> list:
    groups: dict[str, list[T]] = defaultdict(list)
    for unit in units:
        groups[stratum(unit)].append(unit)
    # Sắp theo tên tầng và khóa đơn vị để cùng seed luôn cho cùng chuỗi lấy mẫu.
    return [sorted(group, key=key) for _, group in sorted(groups.items())]


def _status(strata: list[list[Any]]) -> tuple[str, list[int]]:
    sizes = [len(group) for group in strata]
    single = sum(1 for size in sizes if size == 1)
    if not strata:
        return "undefined", sizes
    if single == len(strata):
        return "degenerate", sizes
    return ("partially_degenerate" if single else "ok"), sizes


def bootstrap_mean_ci(
    units: Sequence[T],
    value: Callable[[T], float],
    *,
    stratum: Callable[[T], str],
    key: Callable[[T], str],
    resamples: int,
    seed: int,
    confidence: float = 0.95,
) -> dict[str, Any]:
    """CI percentile của trung bình `value` khi lấy mẫu lại có hoàn lại trong từng tầng.

    Mọi tầng một đơn vị: `degenerate`, không có CI (mọi lần lấy mẫu như nhau).
    """
    strata = _strata(units, stratum, key)
    status, sizes = _status(strata)
    point = sum(value(unit) for unit in units) / len(units) if units else None
    entry: dict[str, Any] = {
        "point": point,
        "ci_low": None,
        "ci_high": None,
        "n": len(units),
        "strata_sizes": sizes,
        "status": status,
    }
    if status in ("undefined", "degenerate"):
        return entry
    rng = random.Random(seed)
    means = []
    for _ in range(resamples):
        sample = [group[rng.randrange(len(group))] for group in strata for _ in group]
        means.append(sum(value(unit) for unit in sample) / len(sample))
    means.sort()
    alpha = (1 - confidence) / 2
    entry["ci_low"] = percentile(means, alpha)
    entry["ci_high"] = percentile(means, 1 - alpha)
    return entry


def mcnemar_exact(b: int, c: int) -> float:
    """p-value hai phía: b, c là số cặp bất đồng (A đúng/B sai, A sai/B đúng)."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(comb(n, i) for i in range(min(b, c) + 1)) / 2**n
    return min(1.0, 2 * tail)


def holm(p_values: Mapping[str, float]) -> dict[str, float]:
    """Hiệu chỉnh Holm–Bonferroni; giữ tính đơn điệu của p đã hiệu chỉnh."""
    ordered = sorted(p_values.items(), key=lambda item: (item[1], item[0]))
    m = len(ordered)
    adjusted: dict[str, float] = {}
    running = 0.0
    for index, (name, p) in enumerate(ordered):
        running = max(running, min(1.0, (m - index) * p))
        adjusted[name] = running
    return adjusted


def paired_difference_ci(
    pairs: Sequence[tuple[str, str, float, float]],
    *,
    resamples: int,
    seed: int,
    confidence: float = 0.95,
) -> dict[str, Any]:
    """CI bootstrap ghép cặp của trung bình (a − b). `pairs`: (stratum, run_id, a, b)."""
    return bootstrap_mean_ci(
        pairs,
        lambda pair: pair[2] - pair[3],
        stratum=lambda pair: pair[0],
        key=lambda pair: pair[1],
        resamples=resamples,
        seed=seed,
        confidence=confidence,
    )
