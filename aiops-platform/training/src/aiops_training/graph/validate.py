"""Graph validation (blueprint v1 mục 11.6) so với cạnh `e01–e29` của catalogue v2.

Kiểm trên graph đã dựng (`build_graph`), không đọc ground truth:

- cạnh ngoài catalogue, self-loop sai (chỉ `notification-worker → notification-worker` hợp lệ),
  caller/callee đảo chiều;
- async: CONSUMER không nối được PRODUCER, PRODUCER không có CONSUMER, command lạ, quy sai owner
  (service ghi outbox khác owner của command), consumer/queue sai;
- span CLIENT HTTP có span SERVER con thuộc service khác callee; identity lệch bên gọi;
- trace sampling làm mất cạnh: metric có lời gọi, trace không có (cạnh sync, dependency; chỉ trên
  graph cả run vì metric trễ 5–10 s so với span nên cửa sổ ngắn lệch tự nhiên; không xét auth vì
  metric là nguồn chính của cạnh tần suất thấp này);
- graph rời: thành phần liên thông giữa service (cạnh sync, async, auth đã quan sát);
- nhiễu: span của trace `/ready`, thăm dò `scheduler-worker` đã bỏ và cạnh mà chúng sẽ thêm;
- dependency edge đúng workflow: SMTP, MinIO, LLM provider chỉ xuất hiện trong trace có service vào
  thuộc workflow của catalogue mục 7 (`workflow_entries` của graph config);
- coverage theo cạnh catalogue: `trace`, `metric_only`, `missing`. Cạnh auth (`e25`, `e26`) là
  cạnh thiết kế (blueprint mục 11.5–11.6): vẫn báo trạng thái nhưng tách khỏi chỉ số coverage
  trace (`coverage_summary`), thống kê riêng ở `auth_summary`. Cạnh `shared-resource` và bàn giao
  `scheduler → scheduler-worker` chỉ có trong thiết kế, không là đơn vị coverage.

`status`: `fail` khi có lỗi cấu trúc (`ERROR_KEYS`: self-loop sai, đảo chiều, quy sai owner,
không quy được owner, command lạ, consumer sai, span SERVER sai service, identity lệch bên gọi),
`warn` khi có cạnh ngoài catalogue, identity lạ, async không ghép được, cạnh mất do trace,
dependency ngoài workflow hoặc graph rời; còn lại `pass`. Cạnh catalogue chưa quan sát được
(`missing`) là coverage, không phải lỗi.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from ..telemetry.identity import RUNTIMES
from .config import ASYNC, AUTH, DEPENDENCY, SYNC, CatalogueEdge, GraphConfig

VALIDATION_SCHEMA = "graph-validation.v1"
TRACE = "trace"
METRIC_ONLY = "metric_only"
MISSING = "missing"
#: Lỗi cấu trúc: có thì `fail`.
ERROR_KEYS = (
    "invalid_self_loops",
    "reversed_edges",
    "owner_mismatch",
    "consumer_mismatch",
    "server_mismatch",
    "identity_caller_mismatch",
    "owner_unresolved",
    "unknown_commands",
)


def _unit_status(trace: float, metric: float) -> str:
    if trace > 0:
        return TRACE
    if metric > 0:
        return METRIC_ONLY
    return MISSING


def _coverage(graph: dict[str, Any], config: GraphConfig) -> list[dict[str, Any]]:
    edges = {(edge["source"], edge["target"], edge["type"]): edge for edge in graph["edges"]}
    diagnostics = graph["diagnostics"]
    rows = []
    for unit in config.catalogue_edges:
        trace, metric = _unit_counts(unit, edges, diagnostics)
        rows.append(
            {
                "id": unit.id,
                "source": unit.source,
                "target": unit.target,
                "type": unit.type,
                "identity": unit.identity,
                "trace_calls": trace,
                "metric_calls": metric,
                "status": _unit_status(trace, metric),
            }
        )
    return rows


def _unit_counts(
    unit: CatalogueEdge, edges: dict[tuple[str, str, str], dict], diagnostics: dict[str, Any]
) -> tuple[float, float]:
    if unit.observed_by == "gateway_root_server":
        return (
            float(diagnostics["gateway_root_requests_trace"]),
            float(diagnostics["gateway_requests_metric"]),
        )
    edge = edges.get((unit.source, unit.target, unit.type))
    if edge is None:
        return 0.0, 0.0
    if unit.identity is not None:
        evidence = edge.get("evidence_by_identity", {}).get(unit.identity, {})
        return float(evidence.get("trace_calls") or 0), float(evidence.get("metric_calls") or 0)
    return float(edge["trace_calls"]), float(edge["metric_calls"] or 0)


def _components(graph: dict[str, Any]) -> list[list[str]]:
    neighbours: dict[str, set[str]] = defaultdict(set)
    services = set(graph["diagnostics"]["services_with_spans"])
    for edge in graph["edges"]:
        if edge["observed"] and edge["type"] in (SYNC, ASYNC, AUTH):
            neighbours[edge["source"]].add(edge["target"])
            neighbours[edge["target"]].add(edge["source"])
            services |= {edge["source"], edge["target"]}
    seen: set[str] = set()
    components = []
    for service in sorted(services & set(RUNTIMES)):
        if service in seen:
            continue
        stack, component = [service], []
        seen.add(service)
        while stack:
            node = stack.pop()
            component.append(node)
            for other in sorted(neighbours[node]):
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        components.append(sorted(component))
    return sorted(components, key=lambda item: (-len(item), item))


def validate_graph(graph: dict[str, Any], config: GraphConfig) -> dict[str, Any]:
    diagnostics = graph["diagnostics"]
    observed = [edge for edge in graph["edges"] if edge["observed"]]
    catalogue_keys = {(edge.source, edge.target, edge.type) for edge in config.catalogue_edges}
    out_of_catalogue, reversed_edges, invalid_self_loops = [], [], []
    for edge in observed:
        key = (edge["source"], edge["target"], edge["type"])
        if edge["source"] == edge["target"] and key not in config.allowed_self_loops:
            invalid_self_loops.append(_edge_summary(edge))
        elif key not in catalogue_keys:
            if (edge["target"], edge["source"], edge["type"]) in catalogue_keys:
                reversed_edges.append(_edge_summary(edge))
            else:
                out_of_catalogue.append(_edge_summary(edge))
    whole_run = graph["window"]["whole_run"]
    sampling_loss = [
        _edge_summary(edge)
        for edge in observed
        if whole_run
        and edge["type"] in (SYNC, DEPENDENCY)
        and (edge["metric_calls"] or 0) > 0
        and edge["trace_calls"] == 0
    ]
    outside_workflow = []
    for edge in observed:
        expected = config.workflow_entries.get(edge["target"])
        if edge["type"] != DEPENDENCY or expected is None:
            continue
        unexpected = {
            entry: count
            for entry, count in edge.get("entry_services", {}).items()
            if entry not in expected and entry != "unknown"
        }
        if unexpected:
            outside_workflow.append(
                {**_edge_summary(edge), "expected": list(expected), "unexpected": unexpected}
            )
    coverage = _coverage(graph, config)
    counts = {status: 0 for status in (TRACE, METRIC_ONLY, MISSING)}
    auth_counts = {status: 0 for status in (TRACE, METRIC_ONLY, MISSING)}
    for row in coverage:
        (auth_counts if row["type"] == AUTH else counts)[row["status"]] += 1
    units = sum(counts.values())
    components = _components(graph)
    findings = {
        "invalid_self_loops": invalid_self_loops,
        "reversed_edges": reversed_edges,
        "owner_mismatch": diagnostics["owner_mismatch"],
        "consumer_mismatch": diagnostics["consumer_mismatch"],
        "server_mismatch": diagnostics["server_mismatch"],
        "identity_caller_mismatch": diagnostics["identity_caller_mismatch"],
        "owner_unresolved": diagnostics["owner_unresolved"],
        "unknown_commands": diagnostics["unknown_commands"],
        "out_of_catalogue": out_of_catalogue,
        "unknown_identities": diagnostics["unknown_identities"],
        "unpaired_consumers": diagnostics["unpaired_consumers"],
        "unpaired_producers": diagnostics["unpaired_producers"],
        "sampling_loss": sampling_loss,
        "dependency_outside_workflow": outside_workflow,
    }
    errors = [key for key in ERROR_KEYS if findings[key]]
    warnings = [
        key
        for key in (
            "out_of_catalogue",
            "unknown_identities",
            "unpaired_consumers",
            "unpaired_producers",
            "sampling_loss",
            "dependency_outside_workflow",
        )
        if findings[key]
    ]
    if len(components) > 1:
        warnings.append("disconnected")
    return {
        "schema": VALIDATION_SCHEMA,
        "run_id": graph["run_id"],
        "graph_ref": graph["graph_ref"],
        "graph_config_version": graph["graph_config_version"],
        "window": graph["window"],
        "status": "fail" if errors else "warn" if warnings else "pass",
        "errors": errors,
        "warnings": warnings,
        "observed_edge_types": graph["observed_edge_types"],
        "trace_export": graph["trace_export"],
        "coverage_summary": {
            "units": units,
            **counts,
            "trace_ratio": round(counts[TRACE] / units, 4) if units else None,
        },
        "auth_summary": {"units": sum(auth_counts.values()), **auth_counts},
        "sampling_loss_checked": whole_run,
        "coverage": coverage,
        "findings": findings,
        "async": {
            "pairs": diagnostics["async_pairs"],
            "relay_not_owner": diagnostics["relay_not_owner"],
        },
        "connectivity": {
            "components": components,
            "services_without_edges": sorted(
                service
                for service in diagnostics["services_with_spans"]
                if not any(
                    edge["observed"]
                    and edge["type"] in (SYNC, ASYNC, AUTH)
                    and service in (edge["source"], edge["target"])
                    for edge in graph["edges"]
                )
            ),
        },
        "noise": diagnostics["noise"],
        "dependency_entry_services": {
            f"{edge['source']}->{edge['target']}": edge.get("entry_services", {})
            for edge in observed
            if edge["type"] == DEPENDENCY and edge["target"] in config.workflow_entries
        },
        "design_only_edges": sum(1 for edge in graph["edges"] if edge["design_only"]),
    }


def _edge_summary(edge: dict[str, Any]) -> dict[str, Any]:
    return {
        "source": edge["source"],
        "target": edge["target"],
        "type": edge["type"],
        "trace_calls": edge["trace_calls"],
        "metric_calls": edge["metric_calls"],
        "identities": sorted(edge.get("evidence_by_identity", {})),
    }


def coverage_table(reports: list[dict[str, Any]]) -> str:
    """Bảng Markdown: mỗi cạnh catalogue một dòng, mỗi run một cột (T = trace, M = chỉ metric,
    · = chưa quan sát)."""
    symbol = {TRACE: "T", METRIC_ONLY: "M", MISSING: "·"}
    header = ["Cạnh", "Từ", "Tới", "Loại", *[str(index + 1) for index in range(len(reports))]]
    lines = ["| " + " | ".join(header) + " |", "|" + " --- |" * len(header)]
    for position, unit in enumerate(reports[0]["coverage"] if reports else []):
        target = unit["identity"] or unit["target"]
        cells = [symbol[report["coverage"][position]["status"]] for report in reports]
        lines.append(
            "| " + " | ".join([unit["id"], unit["source"], target, unit["type"], *cells]) + " |"
        )
    for label, key in (
        ("**T/M/· (trừ auth)**", "coverage_summary"),
        ("**Auth T/M/·**", "auth_summary"),
    ):
        totals = ["", "", "", label]
        for report in reports:
            summary = report[key]
            totals.append(f"{summary[TRACE]}/{summary[METRIC_ONLY]}/{summary[MISSING]}")
        lines.append("| " + " | ".join(totals) + " |")
    return "\n".join(lines)
