"""Hình của E1, E2, E3, E5 (overview tuần 20, task-01): chỉ vẽ số đã có trong artifact."""

from __future__ import annotations

from .load import (
    CASES,
    DETECTORS,
    E3_CONDITIONS,
    E3_METHODS,
    E5_CONDITIONS,
    FULL,
    METHOD_NAMES,
    METHODS,
    Artifacts,
)
from .svg import Interval, dot_whisker, strip


def _interval(name: str, node: dict | None) -> Interval:
    node = node or {}
    return Interval(name, node.get("point"), node.get("ci_low"), node.get("ci_high"))


def e2_methods(art: Artifacts, metric: str) -> str:
    rows = []
    for method in METHODS:
        doc = art.doc(f"rca/{FULL}/{method}.json")
        node = doc.value("statistics", "variant", "end_to_end", metric, default=None)
        rows.append(_interval(METHOD_NAMES[method], node))
    title = {"top1": "Top-1", "mrr": "MRR"}[metric]
    return dot_whisker(f"E2 ({FULL}): {title} end-to-end, CI 95%", title, rows)


def e3_deltas(art: Artifacts, metric: str) -> str:
    rows = []
    for method in E3_METHODS:
        doc = art.doc(f"compare/e3-variants-{method}.json")
        for condition in E3_CONDITIONS:
            node = doc.value("conditions", condition, "delta_ci", metric, default=None)
            rows.append(_interval(f"{METHOD_NAMES[method]} · {condition}", node))
    title = {"top1": "ΔTop-1", "mrr": "ΔMRR"}[metric]
    return dot_whisker(f"E3: {title} (biến thể − {FULL}), CI 95%", title, rows, include_zero=True)


def e5_deltas(art: Artifacts, metric: str) -> str:
    doc = art.doc("compare/e5.json")
    rows = [
        _interval(condition, doc.value("conditions", condition, "delta_ci", metric, default=None))
        for condition in E5_CONDITIONS
    ]
    title = {"top1": "ΔTop-1", "mrr": "ΔMRR"}[metric]
    return dot_whisker(f"E5: {title} (ablation − đầy đủ), CI 95%", title, rows, include_zero=True)


def e1_false_alarms(art: Artifacts) -> str:
    n_healthy = art.doc(f"e1/{DETECTORS[0]}.json").value("summary", "healthy", "n_runs")
    rows = [
        _interval(
            detector,
            art.doc(f"e1/{detector}.json").value(
                "bootstrap", "statistics", "fp_per_healthy_hour", default=None
            ),
        )
        for detector in DETECTORS
    ]
    return dot_whisker(
        f"E1: báo động giả mỗi giờ trên {n_healthy} run khỏe, CI 95%",
        "incident / giờ",
        rows,
        include_zero=True,
    )


def e1_delay(art: Artifacts) -> str:
    rows = []
    for detector in DETECTORS:
        doc = art.doc(f"e1/{detector}.json")
        for case in CASES:
            values = doc.value(
                "summary", "detection_delay", "by_case", case, "values_seconds", default=[]
            )
            rows.append((f"{detector} · {case}", list(values or [])))
    return strip("E1: độ trễ phát hiện từng fault run", "giây", rows)


def all_figures(art: Artifacts) -> dict[str, str]:
    return {
        "e1-false-alarms": e1_false_alarms(art),
        "e1-delay": e1_delay(art),
        "e2-top1": e2_methods(art, "top1"),
        "e2-mrr": e2_methods(art, "mrr"),
        "e3-delta-top1": e3_deltas(art, "top1"),
        "e3-delta-mrr": e3_deltas(art, "mrr"),
        "e5-delta-top1": e5_deltas(art, "top1"),
        "e5-delta-mrr": e5_deltas(art, "mrr"),
    }
