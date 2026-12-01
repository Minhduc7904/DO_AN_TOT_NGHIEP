"""Mũi tên giải thích trên graph v2 và duyệt đường đơn (blueprint mục 11, 12.5).

Mũi tên `X → Y` nghĩa là lỗi ở X giải thích được triệu chứng ở Y; chiều ngược với chiều gọi ở cạnh
sync/auth. Phần duyệt đường ở đây là nguồn duy nhất cho P(s) (task-01) và `propagation_path`
(task-02), để hai nơi không lệch nhau.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

from .config import ASYNC, AUTH, SHARED, SYNC, ComponentParams


@dataclass(frozen=True, order=True)
class Arc:
    source: str
    target: str
    type: str
    prior: float


def explaining_arcs(
    graph: dict[str, Any],
    params: ComponentParams,
    handoff_pairs: frozenset[tuple[str, str]] = frozenset(),
) -> list[Arc]:
    """Mũi tên giải thích từ các cạnh của graph (`build_graph`, graph.v1).

    - sync `u → v` (đã quan sát): `v → u`;
    - auth `u → identity` (cạnh thiết kế, có cả khi chưa quan sát): `identity → u`;
    - async `p → c` (đã quan sát): `p → c` và `c → p`;
    - bàn giao qua DB (`handoff_edges` của graph config, graph gộp vào loại shared-resource): ngữ
      nghĩa async (blueprint mục 11.5: cạnh thiết kế, không cùng trace), hai chiều;
    - shared-resource còn lại (cạnh thiết kế): hai chiều;
    - dependency tới hạ tầng: bỏ (thành phần E xử lý). Mũi tên có prior 0 bị bỏ.
    """
    prior = params.edge_type_prior
    arcs: set[Arc] = set()
    for edge in graph.get("edges", []):
        kind, source, target = edge["type"], edge["source"], edge["target"]
        if source == target:
            continue
        if kind == SYNC and edge.get("observed"):
            arcs.add(Arc(target, source, SYNC, prior[SYNC]))
        elif kind == AUTH and (edge.get("observed") or edge.get("design")):
            arcs.add(Arc(target, source, AUTH, prior[AUTH]))
        elif kind == ASYNC and edge.get("observed"):
            arcs.add(Arc(source, target, ASYNC, prior[ASYNC]))
            arcs.add(Arc(target, source, ASYNC, prior[ASYNC]))
        elif kind == SHARED and edge.get("design"):
            semantics = ASYNC if (source, target) in handoff_pairs else SHARED
            arcs.add(Arc(source, target, semantics, prior[semantics]))
            arcs.add(Arc(target, source, semantics, prior[semantics]))
    return sorted(arc for arc in arcs if arc.prior > 0)


@dataclass(frozen=True)
class Explanation:
    """Đường tốt nhất để candidate giải thích triệu chứng ở một service."""

    symptom: str
    #: Tích prior của đường × temporal_consistency.
    value: float
    #: Theo chiều lan của lỗi: candidate → … → symptom.
    path: tuple[str, ...]
    edge_types: tuple[str, ...]


def _walk(
    start: str, outgoing: dict[str, list[Arc]], max_length: int, via: set[str]
) -> Iterable[tuple[tuple[str, ...], tuple[Arc, ...]]]:
    """Mọi đường đơn từ `start`, dài 1..max_length, chỉ đi tiếp qua node thuộc `via`; thứ tự xác
    định (DFS, mũi tên đã sắp)."""
    stack: list[tuple[tuple[str, ...], tuple[Arc, ...]]] = [((start,), ())]
    while stack:
        nodes, arcs = stack.pop()
        for arc in reversed(outgoing.get(nodes[-1], [])):
            if arc.target in nodes:
                continue
            path = (*nodes, arc.target)
            used = (*arcs, arc)
            yield path, used
            if len(used) < max_length and arc.target in via:
                stack.append((path, used))


def explain(
    candidate: str,
    arcs: list[Arc],
    symptoms: Iterable[str],
    max_length: int,
    consistency: Callable[[str, str, tuple[Arc, ...]], float],
) -> dict[str, Explanation]:
    """Đường tốt nhất từ `candidate` tới từng triệu chứng (không gồm chính nó).

    Giá trị một đường = tích prior × `consistency(candidate, symptom, arcs)`. Node trung gian của
    đường phải là triệu chứng: lỗi lan qua một service không có dấu hiệu bất thường thì chuỗi lan
    truyền không được quan sát (đồ thị con bất thường). Cặp có đường không qua shared-resource thì
    chỉ xét các đường đó (blueprint mục 12.5: shared chỉ cộng khi không có đường sync/async giải
    thích); hòa giá trị thì đường ngắn hơn, rồi thứ tự từ điển của node.
    """
    affected = set(symptoms)
    targets = affected - {candidate}
    direct = [arc for arc in arcs if arc.type != SHARED]
    found = _best(candidate, direct, targets, max_length, consistency, affected)
    remaining = targets - set(found)
    if remaining and any(arc.type == SHARED for arc in arcs):
        found.update(_best(candidate, arcs, remaining, max_length, consistency, affected))
    return dict(sorted(found.items()))


def _best(
    candidate: str,
    arcs: list[Arc],
    targets: set[str],
    max_length: int,
    consistency: Callable[[str, str, tuple[Arc, ...]], float],
    via: set[str],
) -> dict[str, Explanation]:
    outgoing: dict[str, list[Arc]] = defaultdict(list)
    for arc in arcs:
        outgoing[arc.source].append(arc)
    best: dict[str, tuple[tuple[float, int, tuple[str, ...]], Explanation]] = {}
    for path, used in _walk(candidate, outgoing, max_length, via):
        symptom = path[-1]
        if symptom not in targets:
            continue
        value = consistency(candidate, symptom, used)
        for arc in used:
            value *= arc.prior
        # Khóa sắp: giá trị lớn hơn, đường ngắn hơn, thứ tự từ điển nhỏ hơn.
        key = (-value, len(path), path)
        if symptom not in best or key < best[symptom][0]:
            best[symptom] = (
                key,
                Explanation(symptom, value, path, tuple(arc.type for arc in used)),
            )
    return {symptom: item[1] for symptom, item in best.items()}
