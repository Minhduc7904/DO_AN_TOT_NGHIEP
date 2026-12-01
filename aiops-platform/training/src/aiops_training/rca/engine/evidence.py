"""Evidence aggregation của RCA engine (blueprint mục 12.3 thành phần V, 13, 14; catalogue v0
mục 5.2).

Mỗi candidate nhận một tập evidence đã chọn và nén (metric, trace, log), độ mạnh theo modality,
V(s), `mechanism`, `component`/`dependency_identity` và `propagation_path`. Luật chi tiết ở mục
`evidence` của `configs/rca-engine-dev-v1.json`.

Chỉ đọc artifact đã export (`spans.parquet`, `logs.parquet`, `manifest.json`,
`quality-report.json`) và thư mục feature của run (`<bảng>_windows_z.parquet`,
`baseline-apply.json`); không truy vấn backend, không đọc ground truth. Chuỗi lấy từ log/trace là
dữ liệu không tin cậy: `summary` dựng từ trường có cấu trúc, mọi chuỗi (kể cả trong `labels`) bị cắt
theo `summary_max_chars`, không chép message thô.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from ...anomaly.signals import ENTITY, NOT_FOR_DEAD_LETTER, SIGNALS, Z_FILES, Signal
from ...graph.config import TRAINING_ROOT
from ...graph.ownership import AUTH, HTTP, INFRASTRUCTURE
from ..baselines import _iso
from .components import ComponentScores
from .config import EngineConfig

MODALITIES = ("metrics", "traces", "logs")
#: `modality_availability` của artifact làm modality không dùng được (task-06 ghi
#: `filtered_by_degradation` cho modality bị bỏ do suy giảm; `error` như `quality.py`).
UNAVAILABLE = frozenset({"missing", "filtered_by_degradation", "error"})
SUPPORTS, REFUTES = "supports", "refutes"
SILENT_SIGNAL = "telemetry_silent"
#: Tín hiệu service đo phía gọi (độ trễ của downstream), không thuộc chính service.
_CALLER_SIDE = frozenset({"service.downstream_latency_p95"})
_SPAN_COLUMNS = (
    "trace_id",
    "span_id",
    "service_name",
    "span_kind",
    "span_name",
    "operation_name",
    "duration_ms",
    "status",
    "dependency_identity",
)
_LOG_COLUMNS = (
    "timestamp",
    "service_name",
    "trace_id",
    "span_id",
    "event",
    "error_type",
    "dependency_identity",
    "http_status",
)
#: Từ vựng `mechanism`: loại lỗi dự đoán theo catalogue v0 mục 5.2 và protocol mục 4.2.
QUEUE_BACKLOG = "queue_backlog"
DEPENDENCY_LATENCY = "dependency_latency"
DEPENDENCY_UNAVAILABLE = "dependency_unavailable"
_SIGNAL_MECHANISM = {
    "edge.duration_p95": DEPENDENCY_LATENCY,
    "edge.error_ratio": DEPENDENCY_UNAVAILABLE,
    "edge.timeout_ratio": DEPENDENCY_UNAVAILABLE,
    "queue.messages_ready": QUEUE_BACKLOG,
    "queue.messages_unacked": QUEUE_BACKLOG,
    "queue.consumers": QUEUE_BACKLOG,
    "service.latency_p95": DEPENDENCY_LATENCY,
    "service.error_rate": DEPENDENCY_UNAVAILABLE,
    "service.trace_error_rate": DEPENDENCY_UNAVAILABLE,
    "service.log_error_rate": DEPENDENCY_UNAVAILABLE,
}
#: Thứ tự ưu tiên của cạnh khi chọn component (sau im lặng): hạ tầng của chính candidate, rồi cạnh
#: xác thực, rồi cạnh HTTP vào candidate (blueprint mục 11.3).
_KIND_PRIORITY = {INFRASTRUCTURE: 1, AUTH: 2, HTTP: 3}


def clip(text: Any, limit: int) -> Any:
    """Cắt chuỗi theo giới hạn (dữ liệu không tin cậy, blueprint mục 13.5); giá trị khác giữ
    nguyên."""
    if not isinstance(text, str):
        return text
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _status_code(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


# --- Đầu vào của một run ---------------------------------------------------------------------


@dataclass(frozen=True)
class Baseline:
    path: Path
    sha256: str
    stats: dict[str, dict[str, dict[str, dict[str, Any]]]]

    def entry(self, table: str, entity: str, column: str) -> dict[str, Any] | None:
        return ((self.stats.get(table) or {}).get(entity) or {}).get(column)


def find_baseline(features_dir: Path | None, search: Path | None = None) -> Baseline | None:
    """Baseline mà `baseline-apply.json` của thư mục feature trỏ tới, tìm theo sha256 trong
    `search` (mặc định `aiops-platform/training/baselines/`); None nếu không có hoặc không khớp."""
    if features_dir is None:
        return None
    applied = features_dir / "baseline-apply.json"
    if not applied.is_file():
        return None
    wanted = json.loads(applied.read_text(encoding="utf-8")).get("baseline_sha256")
    directory = search or TRAINING_ROOT / "baselines"
    for path in sorted(directory.glob("*.json")):
        if _sha256(path) == wanted:
            data = json.loads(path.read_text(encoding="utf-8"))
            return Baseline(path=path, sha256=wanted, stats=data.get("stats") or {})
    return None


@dataclass
class RunInputs:
    """Đầu vào evidence của một run, đọc một lần và lọc theo cửa sổ của từng incident."""

    z_tables: dict[str, pa.Table]
    spans: pa.Table | None
    logs: pa.Table | None
    availability: dict[str, str]
    #: runtime → modality → trạng thái của quality report (`observed`, `not_instrumented`, …).
    runtime_states: dict[str, dict[str, str]]
    baseline: Baseline | None
    notes: list[str] = field(default_factory=list)
    #: Có manifest.json: modality không được khai báo trong `modality_availability` (artifact cũ)
    #: coi là có; không có manifest thì mọi modality coi là thiếu.
    has_manifest: bool = False

    def available(self, modality: str) -> bool:
        default = "available" if self.has_manifest else "missing"
        return self.availability.get(modality, default) not in UNAVAILABLE

    def usable(self, modality: str, service: str) -> bool:
        """Modality dùng được cho evidence của `service`: có ở mức artifact và runtime đó có dữ
        liệu theo quality report (log của worker `not_instrumented`, runtime `no_traffic`)."""
        if not self.available(modality):
            return False
        state = self.runtime_states.get(service, {}).get(modality)
        return state is None or state == "observed"


def _read(path: Path, columns: tuple[str, ...]) -> pa.Table:
    names = set(pq.read_schema(path).names)
    table = pq.read_table(path, columns=[c for c in columns if c in names])
    for column in columns:
        if column not in table.column_names:  # artifact cũ thiếu cột: cột rỗng, không KeyError
            table = table.append_column(column, pa.nulls(table.num_rows))
    return table


def _utc_us(table: pa.Table, column: str) -> pa.Table:
    """Cột thời gian về timestamp[us, UTC]: `to_pylist` không ném lỗi với ns lẻ, so được với mốc
    UTC kể cả khi cột không có tz."""
    values = table.column(column)
    if not pa.types.is_timestamp(values.type):
        return table
    if values.type.tz is None:
        values = pc.assume_timezone(values, "UTC")
    values = pc.cast(values, pa.timestamp("us", tz="UTC"), safe=False)
    return table.set_column(table.schema.get_field_index(column), column, values)


def load_run_inputs(
    features_dir: Path | None,
    telemetry_dir: Path | None,
    *,
    baseline_search: Path | None = None,
) -> RunInputs:
    notes: list[str] = []
    z_tables: dict[str, pa.Table] = {}
    for table, name in Z_FILES.items():
        path = features_dir / name if features_dir else None
        if path is not None and path.is_file():
            z_tables[table] = _utc_us(_utc_us(pq.read_table(path), "window_start"), "window_end")
        else:
            notes.append(f"thiếu {name}")
    availability: dict[str, str] = {}
    runtime_states: dict[str, dict[str, str]] = {}
    spans = logs = None
    if telemetry_dir is not None and (telemetry_dir / "manifest.json").is_file():
        manifest = json.loads((telemetry_dir / "manifest.json").read_text(encoding="utf-8"))
        availability = dict(manifest.get("modality_availability") or {})
    else:
        notes.append("thiếu manifest.json của artifact telemetry")
    if telemetry_dir is not None:
        quality = telemetry_dir / "quality-report.json"
        if quality.is_file():
            report = json.loads(quality.read_text(encoding="utf-8"))
            for runtime, info in (report.get("runtimes") or {}).items():
                runtime_states[runtime] = {
                    modality: info[f"{modality}_state"]
                    for modality in ("traces", "logs")
                    if f"{modality}_state" in info
                }
        span_path = telemetry_dir / "spans.parquet"
        if span_path.is_file() and availability.get("traces") not in UNAVAILABLE:
            spans = _utc_us(_read(span_path, (*_SPAN_COLUMNS, "end_time")), "end_time")
        log_path = telemetry_dir / "logs.parquet"
        if log_path.is_file() and availability.get("logs") not in UNAVAILABLE:
            logs = _utc_us(_read(log_path, _LOG_COLUMNS), "timestamp")
    baseline = find_baseline(features_dir, baseline_search)
    if baseline is None:
        notes.append("không tìm thấy baseline của thư mục feature: không có trường baseline")
    has_manifest = telemetry_dir is not None and (telemetry_dir / "manifest.json").is_file()
    return RunInputs(
        z_tables, spans, logs, availability, runtime_states, baseline, notes, has_manifest
    )


def _between(table: pa.Table, column: str, start: datetime, end: datetime) -> pa.Table:
    values = table.column(column)
    low = pa.scalar(start.astimezone(UTC), pa.timestamp("us", tz="UTC"))
    high = pa.scalar(end.astimezone(UTC), pa.timestamp("us", tz="UTC"))
    return table.filter(pc.and_(pc.greater_equal(values, low), pc.less(values, high)))


# --- Kết quả ---------------------------------------------------------------------------------


@dataclass
class CandidateEvidence:
    items: list[dict[str, Any]]
    #: modality → độ mạnh trong [0, 1]; None khi modality không dùng được cho candidate.
    support: dict[str, float | None]
    #: V(s) = Σ support dùng được / 3 (modality thiếu góp 0, không chuẩn hóa lại).
    strength: float
    missing_modalities: list[str]
    mechanism: str | None
    component: str
    dependency_identity: str | None
    propagation_path: list[str]


@dataclass
class EvidenceResult:
    candidates: dict[str, CandidateEvidence]
    availability: dict[str, str]
    notes: list[str]
    baseline: dict[str, str] | None


@dataclass
class _Metric:
    signal: Signal | None
    table: str
    labels: dict[str, Any]
    entity: str
    reporter: str
    z: float
    row: dict[str, Any]
    first: datetime

    @property
    def name(self) -> str:
        return self.signal.name if self.signal else SILENT_SIGNAL

    @property
    def modality(self) -> str:
        return self.signal.modality if self.signal else "metrics"


@dataclass
class _Group:
    key: tuple
    traces: set[str]
    count: int
    sample: dict[str, Any]
    first: datetime
    last: datetime
    operations: set[str] = field(default_factory=set)


# --- Metric ----------------------------------------------------------------------------------


def _owner(row: dict[str, Any], table: str, config: EngineConfig) -> str | None:
    if table == "service":
        return row["service_name"]
    if table == "queue":
        return row["consumer_service"]
    return config.owner_map.candidate(row["dependency_identity"], row["caller_service"])


def _metrics(
    inputs: RunInputs, config: EngineConfig, start: datetime, end: datetime
) -> tuple[dict[str, dict[tuple[str, str], _Metric]], dict[str, _Metric]]:
    """(candidate → (tín hiệu, thực thể) → cửa sổ z lớn nhất ≥ z_floor) và cửa sổ có z lớn nhất của
    candidate kể cả dưới ngưỡng (căn cứ của item phản bác)."""
    floor = config.components.edge_z_floor
    found: dict[str, dict[tuple[str, str], _Metric]] = defaultdict(dict)
    peak: dict[str, _Metric] = {}
    candidates = set(config.candidates.order)
    low = pa.scalar(start, pa.timestamp("us", tz="UTC"))
    high = pa.scalar(end, pa.timestamp("us", tz="UTC"))
    for table in ("service", "edge", "queue"):
        source = inputs.z_tables.get(table)
        if source is None:
            continue
        source = source.filter(
            pc.and_(
                pc.greater_equal(source.column("window_start"), low),
                pc.less_equal(source.column("window_end"), high),
            )
        )
        signals = [s for s in SIGNALS if s.table == table and s.name not in _CALLER_SIDE]
        columns = ENTITY[table]
        rows = sorted(
            source.to_pylist(),
            key=lambda r: (r["window_start"], *(str(r[c]) for c in columns)),
        )
        for row in rows:
            if row.get("warmup"):
                continue
            owner = _owner(row, table, config)
            if owner not in candidates:
                continue
            entity = "|".join(str(row[c]) for c in columns)
            labels = {column: row[column] for column in columns}
            reporter = row[columns[0]]
            if table == "service" and row.get("telemetry_silent"):
                key = (SILENT_SIGNAL, entity)
                if key not in found[owner]:
                    found[owner][key] = _Metric(
                        None, table, labels, entity, owner, math.inf, row, row["window_start"]
                    )
                continue
            if row.get("baseline_missing") or row.get("caller_silent"):
                continue
            for signal in signals:
                if signal.name in NOT_FOR_DEAD_LETTER and row.get("dead_letter"):
                    continue
                z = row.get(f"{signal.column}_z")
                if z is None or not math.isfinite(z):
                    continue
                z = z if signal.direction == "up" else -z
                metric = _Metric(
                    signal, table, labels, entity, reporter, z, row, row["window_start"]
                )
                if owner not in peak or z > peak[owner].z:
                    peak[owner] = metric
                if z < floor:
                    continue
                current = found[owner].get((signal.name, entity))
                if current is None:
                    found[owner][(signal.name, entity)] = metric
                elif z > current.z:
                    current.z, current.row = z, row
    return found, peak


# --- Trace -----------------------------------------------------------------------------------


def _baseline_value(
    baseline: Baseline | None, table: str, entity: str, column: str
) -> tuple[float, float] | None:
    entry = baseline.entry(table, entity, column) if baseline else None
    if not entry or entry.get("median") is None or entry.get("scale") is None:
        return None
    return float(entry["median"]), float(entry["scale"])


@dataclass
class _EntitySpans:
    """Span của một thực thể (cạnh hoặc service) trong cửa sổ: tổng, số chậm, số lỗi."""

    total: int = 0
    slow: int = 0
    errors: int = 0
    expected_slow: float = 0.0
    expected_errors: float = 0.0


def _traces(
    inputs: RunInputs, config: EngineConfig, start: datetime, end: datetime
) -> tuple[dict[str, dict[tuple, _Group]], dict[str, int]]:
    """Span bất thường thuộc candidate, gộp theo mẫu `(service, kind, identity, status)`, và số
    trace bất thường vượt mức nền của candidate (độ mạnh trace)."""
    if inputs.spans is None:
        return {}, {}
    floor = config.components.edge_z_floor
    expected_slow = config.evidence.slow_expected_fraction
    candidates = set(config.candidates.order)
    groups: dict[str, dict[tuple, _Group]] = defaultdict(dict)
    entities: dict[str, dict[str, _EntitySpans]] = defaultdict(dict)
    anomalous: dict[str, set[str]] = defaultdict(set)
    spans = _between(inputs.spans, "end_time", start, end).to_pylist()
    spans.sort(key=lambda s: (s["trace_id"] or "", s["span_id"] or ""))
    for span in spans:
        kind, service = (span["span_kind"] or "").lower(), span["service_name"]
        identity = span["dependency_identity"]
        if kind == "client" and identity:
            owner = config.owner_map.candidate(identity, service)
            entity, table = f"{service}|{identity}", "edge"
            latency = _baseline_value(inputs.baseline, table, entity, "duration_p95")
            error = _baseline_value(inputs.baseline, table, entity, "error_ratio")
        elif kind == "server" and service in candidates:
            owner, entity, table = service, service, "service"
            latency = _baseline_value(inputs.baseline, table, entity, "latency_p95")
            error = _baseline_value(inputs.baseline, table, entity, "error_rate")
        else:
            continue
        if owner not in candidates or not inputs.usable("traces", service):
            continue
        stats = entities[owner].setdefault(entity, _EntitySpans())
        stats.total += 1
        if latency is not None:
            stats.expected_slow += expected_slow
        if error is not None:
            stats.expected_errors += error[0]
        threshold = None if latency is None else (latency[0] + floor * latency[1]) * 1000.0
        duration = span["duration_ms"] or 0.0
        failed = span["status"] == "error"
        slow = threshold is not None and duration > threshold
        if not (failed or slow):
            continue
        stats.errors += failed
        stats.slow += slow and not failed
        if span["trace_id"]:
            anomalous[owner].add(span["trace_id"])
        key = (service, kind, identity or "", span["status"] or "")
        moment = span["end_time"]
        group = groups[owner].get(key)
        if group is None:
            group = groups[owner][key] = _Group(
                key, set(), 0, {**span, "threshold_ms": threshold}, moment, moment
            )
        group.count += 1
        group.traces.add(span["trace_id"] or "")
        group.first, group.last = min(group.first, moment), max(group.last, moment)
        if span["operation_name"]:
            group.operations.add(span["operation_name"])
        if duration > (group.sample["duration_ms"] or 0.0):
            group.sample = {**span, "threshold_ms": threshold}
    counts: dict[str, int] = {}
    for owner, by_entity in entities.items():
        excess = sum(
            max(0.0, s.slow - s.expected_slow) + max(0.0, s.errors - s.expected_errors)
            for s in by_entity.values()
        )
        counts[owner] = int(min(len(anomalous[owner]), math.floor(excess)))
    return groups, counts


# --- Log -------------------------------------------------------------------------------------


def _logs(
    inputs: RunInputs, config: EngineConfig, start: datetime, end: datetime
) -> dict[str, dict[tuple, _Group]]:
    if inputs.logs is None:
        return {}
    candidates = set(config.candidates.order)
    groups: dict[str, dict[tuple, _Group]] = defaultdict(dict)
    records = _between(inputs.logs, "timestamp", start, end).to_pylist()
    records.sort(key=lambda r: (r["timestamp"], r["service_name"] or "", r["span_id"] or ""))
    span_ids = _span_ids(inputs, {r["span_id"] for r in records if r["span_id"]})
    for record in records:
        event, service = record["event"], record["service_name"]
        status = _status_code(record["http_status"])
        if event == "dependency.failure" and record["dependency_identity"]:
            owner = config.owner_map.candidate(record["dependency_identity"], service)
            status_class = ""
        elif (
            event in ("http.server.request", "http.server.error")
            and service in candidates
            and status is not None
            and status >= 500
        ):
            owner, status_class = service, "5xx"
        else:
            continue
        if owner not in candidates or not inputs.usable("logs", service):
            continue
        key = (
            service,
            event,
            record["dependency_identity"] or "",
            record["error_type"] or "",
            status_class,
        )
        moment = record["timestamp"]
        referenced = record["span_id"] in span_ids
        group = groups[owner].get(key)
        if group is None:
            group = groups[owner][key] = _Group(key, set(), 0, record, moment, moment)
        elif referenced and group.sample["span_id"] not in span_ids:
            # Ưu tiên bản ghi còn span trong artifact để giữ tham chiếu trace.
            group.sample = record
        group.count += 1
        group.last = max(group.last, moment)
    for by_key in groups.values():
        for group in by_key.values():
            group.sample = {**group.sample, "_referenced": group.sample["span_id"] in span_ids}
    return groups


def _span_ids(inputs: RunInputs, wanted: set[str]) -> set[str]:
    """Các span_id trong `wanted` còn có trong spans.parquet (trace bị bỏ không làm tham chiếu)."""
    if inputs.spans is None or not wanted:
        return set()
    column = inputs.spans.column("span_id")
    mask = pc.is_in(column, value_set=pa.array(sorted(wanted), type=column.type))
    return {s for s in column.filter(mask).to_pylist() if s}


# --- Item ------------------------------------------------------------------------------------


def _z_support(z: float, config: EngineConfig) -> float:
    if math.isinf(z):
        return 1.0
    if z < config.components.edge_z_floor:
        return 0.0
    return min(1.0, z / config.evidence.z_saturation)


def _metric_item(metric: _Metric, inputs: RunInputs, config: EngineConfig) -> dict[str, Any]:
    limit = config.evidence.summary_max_chars
    row = metric.row
    item: dict[str, Any] = {
        "kind": "metric",
        "service": metric.reporter,
        "metric": metric.name,
        "labels": {key: clip(value, limit) for key, value in metric.labels.items()},
        "window": {"start": _iso(row["window_start"]), "end": _iso(row["window_end"])},
        "stance": SUPPORTS,
        "first_observed_at": _iso(metric.first),
    }
    if metric.signal is None:
        item["summary"] = clip(
            f"{metric.reporter} im lặng (không còn telemetry) từ {_iso(metric.first)}", limit
        )
        return item
    value = row.get(metric.signal.column)
    item["value"] = value
    item["statistical_score"] = round(metric.z, 6)
    entry = (
        inputs.baseline.entry(metric.table, metric.entity, metric.signal.column)
        if inputs.baseline
        else None
    )
    if entry and entry.get("median") is not None:
        median = float(entry["median"])
        item["baseline"] = {
            "median": median,
            "scale": entry.get("scale"),
            "scale_basis": entry.get("scale_basis"),
        }
        if isinstance(value, int | float):
            item["delta"] = round(float(value) - median, 6)
            if median > 0:
                item["change_ratio"] = round(float(value) / median, 6)
    shown = f"{value:.4g}" if isinstance(value, int | float) else "?"
    item["summary"] = clip(
        f"{metric.name} tại {metric.entity}: {shown} (z {metric.z:.3g}), "
        f"bắt đầu {_iso(metric.first)}",
        limit,
    )
    return item


def _trace_item(group: _Group, config: EngineConfig) -> dict[str, Any]:
    limit = config.evidence.summary_max_chars
    span = group.sample
    service, kind, identity, status = group.key
    operations = sorted(group.operations)
    reason = "lỗi" if status == "error" else "chậm"
    duration = span["duration_ms"] or 0.0
    target = identity or (operations[0] if operations else span.get("span_name")) or service
    return {
        "kind": "trace",
        "service": service,
        "trace_id": span["trace_id"],
        "span_id": span["span_id"],
        "labels": {
            "span_kind": kind,
            "dependency_identity": clip(identity, limit) or None,
            "status": status or None,
            "span_count": group.count,
            "trace_count": len(group.traces),
            "operation_count": len(operations),
            "operations": [clip(op, limit) for op in operations[:3]],
            "duration_ms": duration,
            "threshold_ms": span.get("threshold_ms"),
        },
        "window": {"start": _iso(group.first), "end": _iso(group.last)},
        "stance": SUPPORTS,
        "summary": clip(
            f"{group.count} span {kind.upper()} {reason} của {service} ({target}) trong "
            f"{len(group.traces)} trace; chậm nhất {duration:.0f} ms",
            limit,
        ),
    }


def _log_item(group: _Group, config: EngineConfig) -> dict[str, Any]:
    limit = config.evidence.summary_max_chars
    record = group.sample
    service, event, identity, error_type, status_class = group.key
    item: dict[str, Any] = {
        "kind": "log",
        "service": service,
        "labels": {
            "event": clip(event, limit),
            "dependency_identity": clip(identity, limit) or None,
            "error_type": clip(error_type, limit) or None,
            "status_class": status_class or None,
            "record_count": group.count,
            "timestamp": _iso(record["timestamp"]),
        },
        "window": {"start": _iso(group.first), "end": _iso(group.last)},
        "stance": SUPPORTS,
    }
    # Trace bị bỏ (lấy mẫu, ngân sách export) không làm tham chiếu mở (protocol mục 13.2).
    if record["_referenced"]:
        item["trace_id"], item["span_id"] = record["trace_id"], record["span_id"]
    detail = identity or status_class or event
    kind_text = f" ({error_type})" if error_type else ""
    item["summary"] = clip(f"{group.count} log {event} của {service}: {detail}{kind_text}", limit)
    return item


def _select(groups: list[list[tuple[float, float, str, dict]]], limit: int) -> list[dict[str, Any]]:
    """Xoay vòng theo modality (metric, trace, log): mỗi lượt lấy item mạnh nhất còn lại của từng
    modality; trong một modality xếp theo độ mạnh, rồi độ lớn thô cùng đơn vị (z, số trace, số
    bản ghi), rồi khóa mẫu. Không so độ lớn thô giữa các modality khác đơn vị."""
    ordered = [sorted(group, key=lambda item: (-item[0], -item[1], item[2])) for group in groups]
    chosen: list[dict[str, Any]] = []
    for index in range(max((len(g) for g in ordered), default=0)):
        for group in ordered:
            if index < len(group) and len(chosen) < limit:
                chosen.append(group[index][3])
    return chosen


def _basis(own: dict[tuple[str, str], _Metric], config: EngineConfig) -> _Metric | None:
    """Item metric làm căn cứ cho `component`, `dependency_identity`, `mechanism`: im lặng (service
    không còn phục vụ là bằng chứng mạnh nhất), rồi cạnh thuộc candidate (hạ tầng, rồi xác thực, rồi
    HTTP vào), rồi hàng đợi, rồi tín hiệu service; cùng nhóm thì z lớn hơn, rồi khóa."""

    def rank(metric: _Metric) -> tuple:
        if metric.signal is None:
            group = 0
        elif metric.table == "edge":
            resolution = config.owner_map.resolve(
                metric.labels["dependency_identity"], metric.labels["caller_service"]
            )
            group = _KIND_PRIORITY.get(resolution.kind if resolution else "", 3)
        elif metric.table == "queue":
            group = 4
        else:
            group = 5
        return (group, -metric.z, metric.name, metric.entity)

    return min(own.values(), key=rank, default=None)


def collect_evidence(
    scores: ComponentScores, inputs: RunInputs, config: EngineConfig
) -> EvidenceResult:
    """Evidence, độ mạnh và V(s) của mọi candidate cho một incident (cùng cửa sổ phân tích với
    các thành phần)."""
    start, end = scores.window_start, scores.detected_at
    params = config.evidence
    metrics, peaks = _metrics(inputs, config, start, end)
    traces, trace_counts = _traces(inputs, config, start, end)
    logs = _logs(inputs, config, start, end)
    result: dict[str, CandidateEvidence] = {}
    enabled = set(params.modalities)
    for candidate in config.candidates.order:
        # Modality ngoài tập ablation (RQ1) coi như không dùng được cho mọi candidate.
        usable = {m: m in enabled and inputs.usable(m, candidate) for m in MODALITIES}
        # Tín hiệu lấy từ modality không dùng được (ví dụ service.log_error_rate khi log bị bỏ)
        # không thành evidence, không quyết định mechanism.
        own = {
            key: metric
            for key, metric in metrics.get(candidate, {}).items()
            if metric.modality in enabled and inputs.available(metric.modality)
        }
        trace_groups = list(traces.get(candidate, {}).values()) if "traces" in enabled else []
        log_groups = list(logs.get(candidate, {}).values()) if "logs" in enabled else []
        metric_items = [
            (
                _z_support(m.z, config),
                m.z,
                f"{m.name}|{m.entity}",
                _metric_item(m, inputs, config),
            )
            for m in own.values()
        ]
        trace_items = [
            (
                min(1.0, len(g.traces) / params.trace_saturation),
                float(len(g.traces)),
                repr(g.key),
                _trace_item(g, config),
            )
            for g in trace_groups
        ]
        log_items = [
            (
                min(1.0, g.count / params.log_saturation),
                float(g.count),
                repr(g.key),
                _log_item(g, config),
            )
            for g in log_groups
        ]
        items = _select([metric_items, trace_items, log_items], params.per_candidate)

        by_modality = dict.fromkeys(MODALITIES, 0.0)
        for metric in own.values():
            by_modality[metric.modality] = max(
                by_modality[metric.modality], _z_support(metric.z, config)
            )
        by_modality["traces"] = max(
            by_modality["traces"],
            min(1.0, trace_counts.get(candidate, 0) / params.trace_saturation),
        )
        log_count = sum(group.count for group in log_groups)
        by_modality["logs"] = max(by_modality["logs"], min(1.0, log_count / params.log_saturation))
        support: dict[str, float | None] = {
            m: (by_modality[m] if usable[m] else None) for m in MODALITIES
        }
        missing = [m for m in MODALITIES if not usable[m]]
        peak = peaks.get(candidate)
        if not items and peak is not None and peak.signal is not None:
            refute = _metric_item(peak, inputs, config)
            refute["stance"] = REFUTES
            refute["summary"] = clip(
                f"Tín hiệu của {candidate} trong cửa sổ đều dưới ngưỡng; lớn nhất "
                f"{peak.name} tại {peak.entity} (z {peak.z:.3g})",
                params.summary_max_chars,
            )
            items.append(refute)
        basis = _basis(own, config)
        component, identity, mechanism = candidate, None, None
        if basis is not None:
            mechanism = (
                DEPENDENCY_UNAVAILABLE if basis.signal is None else _SIGNAL_MECHANISM[basis.name]
            )
            if basis.table == "edge":
                identity = basis.labels["dependency_identity"]
                resolution = config.owner_map.resolve(identity, basis.labels["caller_service"])
                if resolution is not None and resolution.kind == INFRASTRUCTURE:
                    component = resolution.identity
        result[candidate] = CandidateEvidence(
            items=items,
            support=support,
            strength=sum(value or 0.0 for value in support.values()) / len(MODALITIES),
            missing_modalities=missing,
            mechanism=mechanism,
            component=component,
            dependency_identity=identity,
            propagation_path=scores.best_path(candidate),
        )
    baseline = (
        {"path": inputs.baseline.path.name, "sha256": inputs.baseline.sha256}
        if inputs.baseline
        else None
    )
    notes = list(inputs.notes)
    missing_run = [m for m in MODALITIES if not inputs.available(m)]
    if missing_run:
        notes.append("modality không dùng được (V chiết khấu): " + ", ".join(missing_run))
    excluded = [m for m in MODALITIES if m not in enabled]
    if excluded:
        # Tách khỏi modality mất do quan sát (E3): bảng RQ1 và RQ4 báo riêng (protocol mục 10.1).
        notes.append("ablation modality (không dùng theo config): " + ", ".join(excluded))
    return EvidenceResult(result, dict(inputs.availability), notes, baseline)
