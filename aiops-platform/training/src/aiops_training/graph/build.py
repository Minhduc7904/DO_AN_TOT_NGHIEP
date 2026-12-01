"""Dựng dynamic dependency graph v2 của một run và một cửa sổ (blueprint mục 11).

Đầu vào chỉ là artifact export (`manifest.json`, `spans.parquet`, `metrics.parquet`); không đọc
ground truth, fault manifest hay nhật ký workload.

Năm loại cạnh:

- `sync`: span CLIENT có `dependency_identity` dạng `<caller>-<callee>` và metric
  `lms_dependency_request_count_total` cùng identity. Bên gọi là `service_name` của span/series.
- `async`: span CONSUMER nối với span PRODUCER cha (cùng trace, `parent_span_id`). Bên phát quy về
  chủ sở hữu command theo command catalogue (http-and-event-contracts-v2 mục 6.3), **không** theo
  `service_name` của span PRODUCER (span đó thuộc tiến trình relay, evaluation-protocol-v1 mục 4.1).
  Command có nhiều producer (`ai.document.extract`: `ai`, `media`) lấy service của span cha của
  PRODUCER (nơi ghi outbox), không có thì tiến trình relay. Bên nhận là `service_name` của CONSUMER.
- `dependency`: span CLIENT/PRODUCER/CONSUMER và metric tới identity hạ tầng (PostgreSQL, MinIO,
  SMTP, LLM provider, RabbitMQ). Đích là node hạ tầng, không phải candidate.
- `auth`: `<caller>-identity-token`, `<caller>-identity-jwks` từ span CLIENT và metric. Cạnh của
  catalogue (`e25`, `e26`) luôn có trong graph, kể cả khi cửa sổ không có lời gọi nào (blueprint
  mục 11.5); khi đó `observed = false`.
- `shared-resource`: chỉ từ topology thiết kế (instance PostgreSQL, broker RabbitMQ chung; bàn giao
  `scheduler → scheduler-worker` qua `scheduler_db`), `design_only = true`, không có trọng số.

Cửa sổ `[start, end)`: span tính theo thời điểm kết thúc (như feature pipeline v1); cặp async tính
theo CONSUMER; metric tính mức tăng counter trong cửa sổ. Trace nhiễu (`NOISE_TRACE_ROOT_NAMES`)
bị bỏ trước khi dựng cạnh, số span bị bỏ và cạnh mà chúng sẽ thêm được ghi ở `diagnostics.noise`.

Trọng số `normalized_call_count` = số lời gọi của cạnh / tổng số lời gọi của các cạnh cùng nguồn,
cùng loại và cùng nguồn đếm. Nguồn đếm theo loại cạnh khai báo ở graph config (`count_source`):
metric đủ 100% nên dùng cho `sync`, `auth`, `dependency`; `async` không có counter theo cặp nên đếm
theo trace. Cạnh không có series metric (RabbitMQ) lùi về trace, chuẩn hóa trong nhóm trace riêng.

Nhiễu metric: `noise.v1` (bỏ `ping` của probe) cộng luật `metric_polling_filter` của graph config
(bỏ series **thành công** của thăm dò DB `scheduler-worker`, cùng thao tác mà export đã bỏ khỏi
trace); series thăm dò lỗi được giữ.
Graph có vòng (`course → ai`, `ai-worker → course`) và cạnh tự lặp hợp lệ
(`notification-worker → notification-worker`); không giả định DAG.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from ..features.pipeline import NoiseFilter, increase
from ..telemetry.availability import is_unavailable
from ..telemetry.identity import CANDIDATE_SET, NOISE_TRACE_ROOT_NAMES, PROBE_ROUTES, RUNTIMES
from ..telemetry.window import parse_utc
from .config import (
    ASYNC,
    AUTH,
    DEPENDENCY,
    EDGE_TYPES,
    SHARED_RESOURCE,
    SYNC,
    TRAINING_ROOT,
    GraphConfig,
)
from .ownership import AUTH as AUTH_KIND
from .ownership import HTTP, INFRASTRUCTURE, OwnerMap

GRAPH_SCHEMA = "dependency-graph.v1"
DEPENDENCY_COUNT_METRIC = "lms_dependency_request_count_total"
HTTP_COUNT_METRIC = "http_server_request_count_total"
#: Bước scrape của export (giây): series có mẫu đầu trong một bước từ `time_start` là có từ trước.
SCRAPE_STEP_S = 5.0
SPAN_COLUMNS = (
    "trace_id",
    "span_id",
    "parent_span_id",
    "service_name",
    "span_kind",
    "status",
    "dependency_identity",
    "command_name",
    "queue",
    "http_route",
    "trace_root_name",
)


class GraphError(RuntimeError):
    pass


@dataclass
class EdgeAccumulator:
    source: str
    target: str
    type: str
    trace_calls: int = 0
    trace_errors: int = 0
    metric_calls: float | None = None
    metric_errors: float = 0.0
    server_matched: int = 0
    by_identity: dict[str, dict[str, float]] = field(default_factory=dict)
    commands: Counter = field(default_factory=Counter)
    entry_services: Counter = field(default_factory=Counter)

    def identity(self, name: str) -> dict[str, float]:
        return self.by_identity.setdefault(name, {"trace_calls": 0, "metric_calls": 0.0})


@dataclass
class Spans:
    """Cột của `spans.parquet` dạng list; `end_ns` là số nguyên nano giây UTC."""

    columns: dict[str, list[Any]]
    end_ns: list[int]
    by_id: dict[str, int]
    children: dict[str, list[int]]
    #: trace_id → service vào của request (xem `_trace_entries`).
    entries: dict[str, str] = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.end_ns)

    def get(self, name: str, index: int) -> Any:
        return self.columns[name][index]


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _iso(ns: int) -> str:
    moment = datetime.fromtimestamp(ns / 1e9, tz=UTC)
    return moment.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _ns(moment: datetime) -> int:
    return int(moment.timestamp()) * 1_000_000_000 + moment.microsecond * 1_000


def load_spans(path: Path) -> Spans:
    table = pq.read_table(path, columns=[*SPAN_COLUMNS, "end_time"])
    end_ns = table.column("end_time").cast(pa.int64()).to_pylist()
    columns = table.select(list(SPAN_COLUMNS)).to_pydict()
    del table
    by_id: dict[str, int] = {}
    children: dict[str, list[int]] = defaultdict(list)
    for index, span_id in enumerate(columns["span_id"]):
        if span_id:
            by_id[span_id] = index
        parent = columns["parent_span_id"][index]
        if parent:
            children[parent].append(index)
    spans = Spans(columns=columns, end_ns=end_ns, by_id=by_id, children=dict(children))
    spans.entries = _trace_entries(spans)
    return spans


def _trace_entries(spans: Spans) -> dict[str, str]:
    """Service vào của mỗi trace, để đối chiếu workflow (catalogue v2 mục 7).

    `trace_root_name` của request qua gateway là route catch-all (`POST /api/v1/*path`) nên không
    phân biệt được workflow. Service vào là service của span SERVER sớm nhất có cha là span CLIENT
    HTTP của gateway (`gateway-<service>`; bỏ lời gọi lấy token `gateway-identity-token`); trace
    không qua gateway (job của `scheduler-worker`) lấy service của span gốc.
    """
    columns = spans.columns
    best: dict[str, tuple[int, str]] = {}
    roots: dict[str, str] = {}
    for index, trace_id in enumerate(columns["trace_id"]):
        parent = spans.by_id.get(columns["parent_span_id"][index] or "")
        if parent is None:
            roots.setdefault(trace_id, columns["service_name"][index])
            continue
        if (
            columns["span_kind"][index] == "server"
            and columns["service_name"][parent] == "gateway"
            and columns["span_kind"][parent] == "client"
            and columns["dependency_identity"][parent]
            == f"gateway-{columns['service_name'][index]}"
        ):
            moment = spans.end_ns[index]
            if trace_id not in best or moment < best[trace_id][0]:
                best[trace_id] = (moment, columns["service_name"][index])
    entries = {trace_id: service for trace_id, (_, service) in best.items()}
    for trace_id, service in roots.items():
        if trace_id not in entries and service != "gateway":
            entries[trace_id] = service
    return entries


@dataclass
class Diagnostics:
    """Bằng chứng phục vụ graph validation (blueprint mục 11.6)."""

    client_without_identity: Counter = field(default_factory=Counter)
    unknown_identities: Counter = field(default_factory=Counter)
    identity_caller_mismatch: Counter = field(default_factory=Counter)
    server_mismatch: Counter = field(default_factory=Counter)
    async_pairs: int = 0
    unpaired_consumers: Counter = field(default_factory=Counter)
    unpaired_producers: Counter = field(default_factory=Counter)
    unknown_commands: Counter = field(default_factory=Counter)
    owner_unresolved: Counter = field(default_factory=Counter)
    owner_mismatch: Counter = field(default_factory=Counter)
    consumer_mismatch: Counter = field(default_factory=Counter)
    relay_not_owner: Counter = field(default_factory=Counter)
    gateway_root_requests_trace: int = 0
    gateway_requests_metric: float = 0.0

    def to_json(self) -> dict[str, Any]:
        def rows(counter: Counter, keys: tuple[str, ...]) -> list[dict[str, Any]]:
            return [
                {**dict(zip(keys, key, strict=True)), "count": count}
                for key, count in sorted(
                    counter.items(),
                    key=lambda item: (
                        -item[1],
                        tuple("" if v is None else str(v) for v in item[0]),
                    ),
                )
            ]

        return {
            "client_without_identity": rows(self.client_without_identity, ("service",)),
            "unknown_identities": rows(self.unknown_identities, ("service", "identity")),
            "identity_caller_mismatch": rows(
                self.identity_caller_mismatch, ("service", "identity")
            ),
            "server_mismatch": rows(self.server_mismatch, ("caller", "callee", "server")),
            "async_pairs": self.async_pairs,
            "unpaired_consumers": rows(self.unpaired_consumers, ("consumer", "queue")),
            "unpaired_producers": rows(self.unpaired_producers, ("relay", "command")),
            "unknown_commands": rows(self.unknown_commands, ("command",)),
            "owner_unresolved": rows(self.owner_unresolved, ("command", "writer", "relay")),
            "owner_mismatch": rows(self.owner_mismatch, ("command", "writer", "owner")),
            "consumer_mismatch": rows(
                self.consumer_mismatch, ("command", "consumer", "queue", "expected")
            ),
            "relay_not_owner": rows(self.relay_not_owner, ("command", "relay", "owner")),
            "gateway_root_requests_trace": self.gateway_root_requests_trace,
            "gateway_requests_metric": self.gateway_requests_metric,
        }


class _Builder:
    def __init__(self, config: GraphConfig, owner_map: OwnerMap) -> None:
        self.config = config
        self.owner_map = owner_map
        self.edges: dict[tuple[str, str, str], EdgeAccumulator] = {}
        self.diagnostics = Diagnostics()

    def edge(self, source: str, target: str, edge_type: str) -> EdgeAccumulator:
        key = (source, target, edge_type)
        if key not in self.edges:
            self.edges[key] = EdgeAccumulator(source=source, target=target, type=edge_type)
        return self.edges[key]

    def _trace_call(
        self, source: str, target: str, edge_type: str, identity: str, spans: Spans, index: int
    ) -> EdgeAccumulator:
        edge = self.edge(source, target, edge_type)
        edge.trace_calls += 1
        edge.identity(identity)["trace_calls"] += 1
        if spans.get("status", index) == "error":
            edge.trace_errors += 1
        edge.entry_services[spans.entries.get(spans.get("trace_id", index), "unknown")] += 1
        return edge

    def add_spans(self, spans: Spans, indices: list[int]) -> None:
        diagnostics = self.diagnostics
        for index in indices:
            kind = spans.get("span_kind", index)
            service = spans.get("service_name", index)
            if kind == "server":
                parent = spans.get("parent_span_id", index)
                if service == "gateway" and (not parent or parent not in spans.by_id):
                    diagnostics.gateway_root_requests_trace += 1
                continue
            if kind not in ("client", "producer", "consumer"):
                continue
            raw_identity = spans.get("dependency_identity", index)
            resolution = self.owner_map.resolve(raw_identity, service) if raw_identity else None
            if not raw_identity:
                if kind == "client":
                    diagnostics.client_without_identity[(service,)] += 1
            elif resolution is None:
                diagnostics.unknown_identities[(service, raw_identity)] += 1
            elif resolution.kind == HTTP and kind == "client":
                if resolution.caller != service:
                    diagnostics.identity_caller_mismatch[(service, resolution.identity)] += 1
                edge = self._trace_call(
                    service, resolution.callee, SYNC, resolution.identity, spans, index
                )
                self._match_server(edge, spans, index)
            elif resolution.kind == AUTH_KIND and kind == "client":
                if resolution.caller != service:
                    diagnostics.identity_caller_mismatch[(service, resolution.identity)] += 1
                self._trace_call(service, "identity", AUTH, resolution.identity, spans, index)
            elif resolution.kind == INFRASTRUCTURE:
                self._trace_call(
                    service, resolution.identity, DEPENDENCY, resolution.identity, spans, index
                )
            else:
                diagnostics.unknown_identities[(service, raw_identity)] += 1
            if kind == "consumer":
                self._async(spans, index)
            elif kind == "producer" and not any(
                spans.get("span_kind", child) == "consumer"
                for child in spans.children.get(spans.get("span_id", index), [])
            ):
                diagnostics.unpaired_producers[(service, spans.get("command_name", index))] += 1

    def _match_server(self, edge: EdgeAccumulator, spans: Spans, index: int) -> None:
        for child in spans.children.get(spans.get("span_id", index), []):
            if spans.get("span_kind", child) != "server":
                continue
            server = spans.get("service_name", child)
            if server == edge.target:
                edge.server_matched += 1
                return
            self.diagnostics.server_mismatch[(edge.source, edge.target, server)] += 1
            return

    def _async(self, spans: Spans, index: int) -> None:
        diagnostics = self.diagnostics
        consumer = spans.get("service_name", index)
        queue = spans.get("queue", index)
        parent = spans.by_id.get(spans.get("parent_span_id", index) or "")
        if parent is None or spans.get("span_kind", parent) != "producer":
            diagnostics.unpaired_consumers[(consumer, queue)] += 1
            return
        command_name = spans.get("command_name", parent)
        command = self.config.commands.get(command_name)
        if command is None:
            diagnostics.unknown_commands[(command_name,)] += 1
            return
        relay = spans.get("service_name", parent)
        writer_index = spans.by_id.get(spans.get("parent_span_id", parent) or "")
        writer = spans.get("service_name", writer_index) if writer_index is not None else None
        if len(command.producers) == 1:
            owner = command.producers[0]
        elif writer in command.producers:
            owner = writer
        elif relay in command.producers:
            owner = relay
        else:
            diagnostics.owner_unresolved[(command_name, writer, relay)] += 1
            return
        if writer is not None and writer != owner:
            diagnostics.owner_mismatch[(command_name, writer, owner)] += 1
        if relay != owner:
            diagnostics.relay_not_owner[(command_name, relay, owner)] += 1
        queue_owner = self.config.queue_owner(queue)
        if consumer != command.consumer or (queue_owner is not None and queue_owner != consumer):
            diagnostics.consumer_mismatch[(command_name, consumer, queue, command.consumer)] += 1
        diagnostics.async_pairs += 1
        edge = self._trace_call(owner, consumer, ASYNC, command_name, spans, index)
        edge.commands[command_name] += 1

    def add_metric(self, service: str, raw_identity: str, calls: float, errors: float) -> None:
        resolution = self.owner_map.resolve(raw_identity, service)
        if resolution is None:
            if calls > 0:
                self.diagnostics.unknown_identities[(service, raw_identity)] += 1
            return
        if resolution.kind == HTTP:
            if resolution.caller != service and calls > 0:
                self.diagnostics.identity_caller_mismatch[(service, resolution.identity)] += 1
            key = (service, resolution.callee, SYNC)
        elif resolution.kind == AUTH_KIND:
            key = (service, "identity", AUTH)
        else:
            key = (service, resolution.identity, DEPENDENCY)
        edge = self.edge(*key)
        edge.metric_calls = (edge.metric_calls or 0.0) + calls
        edge.metric_errors += errors
        edge.identity(resolution.identity)["metric_calls"] += calls


#: Thao tác thăm dò DB của `scheduler-worker` (identity, operation), suy từ tên span gốc nhiễu của
#: export (`<identity> <operation>`): bỏ khỏi đếm metric như trace thăm dò bị bỏ khỏi trace.
POLLING_OPERATIONS: frozenset[tuple[str, str]] = frozenset(
    (name.split(" ", 1)[0], name.split(" ", 1)[1])
    for name in NOISE_TRACE_ROOT_NAMES
    if not name.startswith(("GET ", "POST "))
)
_METRIC_COLUMNS = (
    "metric_name",
    "service_name",
    "dependency_identity",
    "operation_name",
    "status",
    "service_instance_id",
    "http_route_template",
    "http_method",
    "http_status_class",
)
METRIC_BATCH_ROWS = 200_000


@dataclass
class MetricCounts:
    """Mức tăng counter trong cửa sổ, cộng theo metric → (service, identity) → [tổng, lỗi]."""

    totals: dict[str, dict[tuple[str | None, str | None], list[float]]]
    probe_calls: float = 0.0
    polling_calls: float = 0.0

    def get(self, metric: str) -> dict[tuple[str | None, str | None], list[float]]:
        return self.totals.get(metric, {})


def _metric_counts(
    path: Path,
    metrics: tuple[str, ...],
    start_ns: int,
    end_ns: int,
    time_start_ns: int,
    noise: NoiseFilter,
) -> MetricCounts:
    """Đọc theo batch, chỉ các metric cần (giữ RAM thấp: `metrics.parquet` vài triệu dòng)."""
    wanted = pa.array(list(metrics))
    series: dict[tuple, list[tuple[float, float]]] = defaultdict(list)
    parquet = pq.ParquetFile(path)
    for batch in parquet.iter_batches(
        batch_size=METRIC_BATCH_ROWS, columns=[*_METRIC_COLUMNS, "timestamp", "value"]
    ):
        batch = batch.filter(pc.is_in(batch.column("metric_name"), value_set=wanted))
        if batch.num_rows == 0:
            continue
        times = batch.column("timestamp").cast(pa.int64()).to_pylist()
        data = batch.select(list(_METRIC_COLUMNS) + ["value"]).to_pydict()
        for row, moment in enumerate(times):
            value = data["value"][row]
            if value is None:
                continue
            key = tuple(data[column][row] for column in _METRIC_COLUMNS)
            series[key].append((moment / 1e9, value))
    counts = MetricCounts(totals=defaultdict(lambda: defaultdict(lambda: [0.0, 0.0])))
    for key, points in series.items():
        metric, service, identity, operation, status = key[:5]
        route = key[6]
        points.sort()
        amount = increase(
            [point[0] for point in points],
            [point[1] for point in points],
            start_ns / 1e9,
            end_ns / 1e9,
            points[0][0] <= time_start_ns / 1e9 + SCRAPE_STEP_S,
        )
        if noise.drops(metric, route, operation):
            counts.probe_calls += amount
            continue
        # Chỉ bỏ thăm dò thành công: thăm dò lỗi (DB của scheduler hỏng) vẫn là bằng chứng.
        if (identity, operation) in POLLING_OPERATIONS and status in (None, "ok"):
            counts.polling_calls += amount
            continue
        bucket = counts.totals[metric][(service, identity)]
        bucket[0] += amount
        if status not in (None, "ok"):
            bucket[1] += amount
    return counts


def code_provenance(root: Path = TRAINING_ROOT) -> dict[str, Any]:
    def git(*args: str) -> str | None:
        try:
            result = subprocess.run(
                ["git", "-C", str(root), *args], capture_output=True, text=True, check=True
            )
        except (OSError, subprocess.CalledProcessError):
            return None
        return result.stdout.strip()

    commit = git("rev-parse", "HEAD")
    status = git("status", "--porcelain", "--", "src", "configs", "pyproject.toml", "uv.lock")
    return {"commit": commit, "dirty": None if status is None else bool(status)}


def canonical_sha256(record: dict[str, Any]) -> str:
    """sha256 nội dung graph; bỏ `code` (lineage) để dựng lại cùng dữ liệu, cùng config ra cùng
    sha dù commit khác."""
    body = {
        key: value for key, value in record.items() if key not in ("sha256", "graph_ref", "code")
    }
    encoded = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _round(value: float | None) -> float | None:
    return None if value is None else round(value, 6)


def build_graph(
    artifact_dir: Path,
    config: GraphConfig,
    owner_map: OwnerMap,
    start: datetime | None = None,
    end: datetime | None = None,
    code: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Graph của run trong `[start, end)`; mặc định cả phạm vi export của run."""
    manifest_path = artifact_dir / "manifest.json"
    if not manifest_path.is_file():
        raise GraphError(f"Không có {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    time_start = parse_utc(manifest["time_start"])
    time_end = parse_utc(manifest["time_end"])
    start = start or time_start
    end = end or time_end
    if end <= start:
        raise GraphError(f"Cửa sổ rỗng: {start} → {end}")
    start_ns, end_ns, time_start_ns = _ns(start), _ns(end), _ns(time_start)
    spans_path = artifact_dir / "spans.parquet"
    metrics_path = artifact_dir / "metrics.parquet"
    # Metric manifest khai không dùng được (artifact suy giảm E3, export lỗi): graph chỉ dựng từ
    # span, không có cạnh chỉ thấy ở metric. File vắng mặt mà manifest không khai vẫn là lỗi.
    metrics_filtered = is_unavailable((manifest.get("modality_availability") or {}).get("metrics"))
    for path in (spans_path, metrics_path):
        if not path.is_file() and not (path == metrics_path and metrics_filtered):
            raise GraphError(f"Không có {path}")

    builder = _Builder(config, owner_map)
    spans = load_spans(spans_path)
    in_window = [i for i, moment in enumerate(spans.end_ns) if start_ns <= moment < end_ns]
    roots = spans.columns["trace_root_name"]
    routes = spans.columns["http_route"]
    clean = [i for i in in_window if roots[i] not in NOISE_TRACE_ROOT_NAMES]
    noisy = [i for i in in_window if roots[i] in NOISE_TRACE_ROOT_NAMES]
    builder.add_spans(spans, clean)
    noise_builder = _Builder(config, owner_map)
    noise_builder.add_spans(spans, noisy)
    residual_probe = sum(1 for i in clean if routes[i] in PROBE_ROUTES)
    services_with_spans = sorted({spans.columns["service_name"][i] for i in clean} & set(RUNTIMES))
    span_count = len(spans)
    del spans

    counts = (
        MetricCounts(totals={})
        if metrics_filtered
        else _metric_counts(
            metrics_path,
            (DEPENDENCY_COUNT_METRIC, HTTP_COUNT_METRIC),
            start_ns,
            end_ns,
            time_start_ns,
            NoiseFilter(),
        )
    )
    dependency_counts = counts.get(DEPENDENCY_COUNT_METRIC)
    for service, identity in sorted(
        dependency_counts, key=lambda key: (key[0] or "", key[1] or "")
    ):
        if service and identity:
            calls, errors = dependency_counts[(service, identity)]
            builder.add_metric(service, identity, calls, errors)
    builder.diagnostics.gateway_requests_metric = (
        None
        if metrics_filtered
        else round(
            sum(
                value[0]
                for (service, _), value in counts.get(HTTP_COUNT_METRIC).items()
                if service == "gateway"
            ),
            6,
        )
    )

    edges = _edges(builder, config)
    nodes = _nodes(edges, owner_map)
    noise_edges = sorted(
        {
            (edge.source, edge.target, edge.type)
            for edge in noise_builder.edges.values()
            if edge.trace_calls > 0
        }
    )
    stats = (manifest.get("stats") or {}).get("traces") or {}
    record: dict[str, Any] = {
        "schema": GRAPH_SCHEMA,
        "graph_config_version": config.version,
        "graph_config_sha256": config.sha256,
        "owner_map_version": owner_map.version,
        "owner_map_sha256": owner_map.sha256,
        "run_id": manifest["run_id"],
        "window": {
            "start": _iso(start_ns),
            "end": _iso(end_ns),
            "seconds": (end_ns - start_ns) / 1e9,
            "whole_run": start == time_start and end == time_end,
        },
        "inputs": {
            "manifest.json": _sha256_file(manifest_path),
            "spans.parquet": _sha256_file(spans_path),
            "metrics.parquet": None if metrics_filtered else _sha256_file(metrics_path),
        },
        "trace_export": {
            "modality": (manifest.get("modality_availability") or {}).get("traces"),
            "selected": stats.get("selected"),
            "dropped_by_budget": stats.get("dropped_by_budget"),
            "search_limit_hit": stats.get("search_limit_hit"),
        },
        "observed_edge_types": [
            edge_type
            for edge_type in EDGE_TYPES
            if any(edge["type"] == edge_type and edge["observed"] for edge in edges)
        ],
        "nodes": nodes,
        "edges": edges,
        "diagnostics": {
            **builder.diagnostics.to_json(),
            "spans_total": span_count,
            "spans_in_window": len(in_window),
            "services_with_spans": services_with_spans,
            "noise": {
                "noise_filter_version": NoiseFilter().version,
                "metric_polling_filter": config.metric_polling_filter,
                "spans_dropped": len(noisy),
                "edges_from_noise": [
                    {"source": s, "target": t, "type": k} for s, t, k in noise_edges
                ],
                "residual_probe_spans": residual_probe,
                "metric_probe_calls_dropped": _round(counts.probe_calls),
                "metric_polling_calls_dropped": _round(counts.polling_calls),
            },
        },
        "code": code if code is not None else code_provenance(),
    }
    record["sha256"] = canonical_sha256(record)
    record["graph_ref"] = graph_ref(record)
    return record


def graph_ref(record: dict[str, Any]) -> str:
    """Giá trị cho `RcaIncidentResult.model.graph_ref`."""
    window = record["window"]
    return (
        f"{record['graph_config_version']}/{record['run_id']}/{window['start']}_{window['end']}"
        f"@sha256:{record['sha256']}"
    )


def _edges(builder: _Builder, config: GraphConfig) -> list[dict[str, Any]]:
    accumulators = dict(builder.edges)
    # Cạnh auth của catalogue luôn có (blueprint mục 11.5).
    for catalogue_edge in config.catalogue_edges:
        if catalogue_edge.type == AUTH:
            edge = builder.edge(catalogue_edge.source, catalogue_edge.target, AUTH)
            accumulators[(edge.source, edge.target, AUTH)] = edge
    rows: list[dict[str, Any]] = []
    for (source, target, edge_type), edge in accumulators.items():
        metric = edge.metric_calls or 0.0
        observed = edge.trace_calls > 0 or metric > 0
        if not observed and edge_type != AUTH:
            continue
        if config.count_source[edge_type] == "metric" and metric > 0:
            call_count, count_source = metric, "metric"
        else:
            call_count, count_source = float(edge.trace_calls), "trace"
        catalogue = config.catalogue_ids(source, target, edge_type)
        rows.append(
            {
                "source": source,
                "target": target,
                "type": edge_type,
                "observed": observed,
                # Cạnh auth là cạnh thiết kế luôn tồn tại (blueprint mục 11.5): có trong graph kể cả
                # khi cửa sổ không có lời gọi, không tính vào coverage trace (mục 11.6).
                "design": edge_type == AUTH,
                "design_only": False,
                "in_catalogue": bool(catalogue),
                "catalogue_edges": catalogue,
                "call_count": _round(call_count),
                "count_source": count_source if observed else None,
                "normalized_call_count": None,
                "trace_calls": edge.trace_calls,
                "trace_errors": edge.trace_errors,
                "metric_calls": _round(edge.metric_calls),
                "metric_errors": _round(edge.metric_errors),
                "server_matched": edge.server_matched if edge_type == SYNC else None,
                "evidence_by_identity": {
                    name: {key: _round(value) for key, value in item.items()}
                    for name, item in sorted(edge.by_identity.items())
                },
                "commands": dict(sorted(edge.commands.items())),
                "entry_services": dict(
                    sorted(edge.entry_services.items(), key=lambda item: (-item[1], item[0]))
                ),
            }
        )
    # Chuẩn hóa trong nhóm cùng nguồn, cùng loại cạnh và cùng nguồn đếm: không chia số đếm metric
    # (đủ 100%) cho tổng có lẫn số đếm trace (có thể bị cắt). Cạnh không có series metric (RabbitMQ
    # không có `lms_dependency_*`; cạnh có trace mà metric chưa tăng trong cửa sổ ngắn) lùi về trace
    # và được chuẩn hóa trong nhóm trace riêng, nên tổng trọng số theo (nguồn, loại) có thể > 1.
    totals: dict[tuple[str, str, str], float] = defaultdict(float)
    for row in rows:
        if row["observed"]:
            totals[(row["source"], row["type"], row["count_source"])] += row["call_count"]
    for row in rows:
        total = totals.get((row["source"], row["type"], row["count_source"]), 0.0)
        if row["observed"] and total > 0:
            row["normalized_call_count"] = _round(row["call_count"] / total)
    for design in config.design_edges:
        rows.append(
            {
                "source": design.source,
                "target": design.target,
                "type": SHARED_RESOURCE,
                "observed": False,
                "design": True,
                "design_only": True,
                "in_catalogue": False,
                "catalogue_edges": [],
                "resources": list(design.resources),
                "call_count": None,
                "count_source": None,
                "normalized_call_count": None,
            }
        )
    order = {edge_type: index for index, edge_type in enumerate(EDGE_TYPES)}
    rows.sort(key=lambda row: (order[row["type"]], row["source"], row["target"]))
    return rows


def _nodes(edges: list[dict[str, Any]], owner_map: OwnerMap) -> list[dict[str, Any]]:
    names = {edge["source"] for edge in edges} | {edge["target"] for edge in edges}
    nodes = []
    for name in sorted(names):
        if name in RUNTIMES:
            kind, owner = "service", name if name in CANDIDATE_SET else None
        elif name in owner_map.infrastructure:
            kind, owner = "infrastructure", owner_map.infrastructure[name]["candidate"]
        else:
            kind, owner = "unknown", None
        nodes.append({"id": name, "kind": kind, "candidate": name in CANDIDATE_SET, "owner": owner})
    return nodes


def write_graph(record: dict[str, Any], out: Path) -> None:
    if out.exists():
        existing = json.loads(out.read_text(encoding="utf-8"))
        if existing.get("sha256") != record["sha256"]:
            raise GraphError(f"{out} đã có graph khác (sha256 khác); artifact không ghi đè")
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
