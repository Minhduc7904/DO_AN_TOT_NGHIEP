"""Evidence aggregation của RCA engine (blueprint mục 12.3 thành phần V, 13, 14; catalogue v0
mục 5.2).

Mỗi candidate nhận một tập evidence đã chọn và nén (metric, trace, log), độ mạnh theo modality,
V(s), `mechanism`, `component`/`dependency_identity` và `propagation_path`. Luật chi tiết ở mục
`evidence` của `configs/rca-engine-dev-v1.json`.

Chỉ đọc artifact đã export (`spans.parquet`, `logs.parquet`, `manifest.json`) và thư mục feature
của run (`<bảng>_windows_z.parquet`, `baseline-apply.json`); không truy vấn backend, không đọc
ground truth. Chuỗi lấy từ log/trace là dữ liệu không tin cậy: `summary` dựng từ trường có cấu trúc
và bị cắt theo `summary_max_chars`, không chép message thô.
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

from ...anomaly.signals import NOT_FOR_DEAD_LETTER, SIGNALS, Z_FILES, Signal
from ...graph.config import TRAINING_ROOT
from ...graph.ownership import INFRASTRUCTURE
from ..baselines import _iso
from .components import ComponentScores
from .config import EngineConfig

MODALITIES = ("metrics", "traces", "logs")
#: Trạng thái `modality_availability` làm modality không dùng được (task-06 ghi
#: `filtered_by_degradation` cho modality bị bỏ do suy giảm).
UNAVAILABLE = frozenset({"missing", "filtered_by_degradation"})
SUPPORTS, REFUTES = "supports", "refutes"
SILENT_SIGNAL = "telemetry_silent"
#: Tín hiệu service đo phía gọi (độ trễ của downstream), không thuộc chính service.
_CALLER_SIDE = frozenset({"service.downstream_latency_p95"})
_ENTITY_COLUMNS = {
    "service": ("service_name",),
    "edge": ("caller_service", "dependency_identity"),
    "queue": ("consumer_service", "queue"),
}
_SPAN_COLUMNS = (
    "trace_id",
    "span_id",
    "service_name",
    "span_kind",
    "span_name",
    "operation_name",
    "duration_ms",
    "status",
    "error_type",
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
    "operation_name",
    "http_status",
)
MECHANISMS = {
    SILENT_SIGNAL: "service_unavailable",
    "edge.duration_p95": "dependency_latency",
    "edge.error_ratio": "dependency_error",
    "edge.timeout_ratio": "dependency_error",
    "queue.messages_ready": "queue_backlog",
    "queue.messages_unacked": "queue_backlog",
    "queue.consumers": "consumer_unavailable",
    "service.latency_p95": "service_latency",
    "service.error_rate": "service_error",
    "service.trace_error_rate": "service_error",
    "service.log_error_rate": "service_error",
}


def clip(text: str, limit: int) -> str:
    """Cắt chuỗi theo giới hạn (dữ liệu không tin cậy, blueprint mục 13.5)."""
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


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

    z_rows: dict[str, list[dict[str, Any]]]
    spans: pa.Table | None
    span_ids: frozenset[str]
    logs: pa.Table | None
    availability: dict[str, str]
    baseline: Baseline | None
    notes: list[str] = field(default_factory=list)

    def available(self, modality: str) -> bool:
        return self.availability.get(modality, "missing") not in UNAVAILABLE


def _read(path: Path, columns: tuple[str, ...]) -> pa.Table:
    names = set(pq.read_schema(path).names)
    return pq.read_table(path, columns=[c for c in columns if c in names])


def load_run_inputs(
    features_dir: Path | None,
    telemetry_dir: Path | None,
    *,
    baseline_search: Path | None = None,
) -> RunInputs:
    notes: list[str] = []
    z_rows: dict[str, list[dict[str, Any]]] = {}
    for table, name in Z_FILES.items():
        path = features_dir / name if features_dir else None
        if path is not None and path.is_file():
            z_rows[table] = pq.read_table(path).to_pylist()
        else:
            notes.append(f"thiếu {name}")
    availability: dict[str, str] = {}
    spans = logs = None
    span_ids: frozenset[str] = frozenset()
    if telemetry_dir is not None and (telemetry_dir / "manifest.json").is_file():
        manifest = json.loads((telemetry_dir / "manifest.json").read_text(encoding="utf-8"))
        availability = dict(manifest.get("modality_availability") or {})
    else:
        notes.append("thiếu manifest.json của artifact telemetry")
    if telemetry_dir is not None:
        span_path = telemetry_dir / "spans.parquet"
        if span_path.is_file() and availability.get("traces") not in UNAVAILABLE:
            spans = _read(span_path, (*_SPAN_COLUMNS, "end_time"))
            span_ids = frozenset(s for s in spans.column("span_id").to_pylist() if s)
        log_path = telemetry_dir / "logs.parquet"
        if log_path.is_file() and availability.get("logs") not in UNAVAILABLE:
            logs = _read(log_path, _LOG_COLUMNS)
    baseline = find_baseline(features_dir, baseline_search)
    if baseline is None:
        notes.append(
            "không tìm thấy baseline của thư mục feature: bỏ trường baseline, chỉ span lỗi"
        )
    return RunInputs(z_rows, spans, span_ids, logs, availability, baseline, notes)


def _between(table: pa.Table, column: str, start: datetime, end: datetime) -> list[dict]:
    values = table.column(column)
    unit = values.type.unit if pa.types.is_timestamp(values.type) else "ns"
    low = pa.scalar(start.astimezone(UTC), pa.timestamp(unit, tz="UTC"))
    high = pa.scalar(end.astimezone(UTC), pa.timestamp(unit, tz="UTC"))
    mask = pc.and_(pc.greater_equal(values, low), pc.less(values, high))
    return table.filter(mask).to_pylist()


# --- Kết quả ---------------------------------------------------------------------------------


@dataclass
class CandidateEvidence:
    items: list[dict[str, Any]]
    #: modality → độ mạnh trong [0, 1].
    support: dict[str, float]
    #: V(s) = Σ support / 3.
    strength: float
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
    entity: str
    reporter: str
    z: float
    row: dict[str, Any]
    first: datetime

    @property
    def name(self) -> str:
        return self.signal.name if self.signal else SILENT_SIGNAL


@dataclass
class _Group:
    key: tuple
    count: int
    sample: dict[str, Any]


# --- Thu thập --------------------------------------------------------------------------------


def _entity(row: dict[str, Any], table: str) -> str:
    return "|".join(str(row[column]) for column in _ENTITY_COLUMNS[table])


def _owner(row: dict[str, Any], table: str, config: EngineConfig) -> str | None:
    if table == "service":
        return row["service_name"]
    if table == "queue":
        return row["consumer_service"]
    return config.owner_map.candidate(row["dependency_identity"], row["caller_service"])


def _metrics(
    inputs: RunInputs, config: EngineConfig, start: datetime, end: datetime
) -> tuple[dict[str, dict[tuple[str, str], _Metric]], dict[str, float]]:
    """(candidate → (tín hiệu, thực thể) → cửa sổ z lớn nhất) và z lớn nhất quan sát được của
    candidate (kể cả dưới ngưỡng, cho item phản bác)."""
    floor = config.evidence.z_floor
    found: dict[str, dict[tuple[str, str], _Metric]] = defaultdict(dict)
    observed: dict[str, float] = {}
    candidates = set(config.candidates.order)
    for table in ("service", "edge", "queue"):
        signals = [s for s in SIGNALS if s.table == table and s.name not in _CALLER_SIDE]
        rows = sorted(
            inputs.z_rows.get(table, []),
            key=lambda r: (r["window_start"], _entity(r, table)),
        )
        for row in rows:
            if row["warmup"] or row["window_start"] < start or row["window_end"] > end:
                continue
            owner = _owner(row, table, config)
            if owner not in candidates:
                continue
            entity = _entity(row, table)
            if table == "service" and row.get("telemetry_silent"):
                key = (SILENT_SIGNAL, entity)
                if key not in found[owner]:
                    found[owner][key] = _Metric(
                        None, table, entity, owner, math.inf, row, row["window_start"]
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
                observed[owner] = max(observed.get(owner, -math.inf), z)
                if z < floor:
                    continue
                reporter = row[_ENTITY_COLUMNS[table][0]]
                key = (signal.name, entity)
                current = found[owner].get(key)
                if current is None:
                    found[owner][key] = _Metric(
                        signal, table, entity, reporter, z, row, row["window_start"]
                    )
                elif z > current.z:
                    current.z, current.row = z, row
    return found, observed


def _threshold_ms(
    baseline: Baseline | None, table: str, entity: str, column: str, floor: float
) -> float | None:
    if baseline is None:
        return None
    entry = baseline.entry(table, entity, column)
    if not entry or entry.get("median") is None or entry.get("scale") is None:
        return None
    return (float(entry["median"]) + floor * float(entry["scale"])) * 1000.0


def _traces(
    inputs: RunInputs, config: EngineConfig, start: datetime, end: datetime
) -> dict[str, dict[tuple, _Group]]:
    """Span bất thường thuộc candidate, gộp theo mẫu; mẫu giữ span chậm nhất."""
    if inputs.spans is None:
        return {}
    floor = config.evidence.z_floor
    candidates = set(config.candidates.order)
    groups: dict[str, dict[tuple, _Group]] = defaultdict(dict)
    spans = _between(inputs.spans, "end_time", start, end)
    spans.sort(key=lambda s: (s["trace_id"] or "", s["span_id"] or ""))
    for span in spans:
        kind, service = span["span_kind"], span["service_name"]
        identity = span.get("dependency_identity")
        if kind == "client" and identity:
            owner = config.owner_map.candidate(identity, service)
            threshold = _threshold_ms(
                inputs.baseline, "edge", f"{service}|{identity}", "duration_p95", floor
            )
        elif kind == "server" and service in candidates:
            owner = service
            threshold = _threshold_ms(inputs.baseline, "service", service, "latency_p95", floor)
        else:
            continue
        if owner not in candidates:
            continue
        failed = span["status"] == "error"
        slow = threshold is not None and (span["duration_ms"] or 0.0) > threshold
        if not (failed or slow):
            continue
        key = (service, kind, identity or "", span.get("operation_name") or "", span["status"])
        group = groups[owner].get(key)
        if group is None:
            groups[owner][key] = _Group(key, 1, {**span, "threshold_ms": threshold})
        else:
            group.count += 1
            if (span["duration_ms"] or 0.0) > (group.sample["duration_ms"] or 0.0):
                group.sample = {**span, "threshold_ms": threshold}
    return groups


def _logs(
    inputs: RunInputs, config: EngineConfig, start: datetime, end: datetime
) -> dict[str, dict[tuple, _Group]]:
    if inputs.logs is None:
        return {}
    candidates = set(config.candidates.order)
    groups: dict[str, dict[tuple, _Group]] = defaultdict(dict)
    records = _between(inputs.logs, "timestamp", start, end)
    records.sort(key=lambda r: (r["timestamp"], r["service_name"] or "", r["span_id"] or ""))
    for record in records:
        event, service = record.get("event"), record.get("service_name")
        status = record.get("http_status")
        if event == "dependency.failure" and record.get("dependency_identity"):
            owner = config.owner_map.candidate(record["dependency_identity"], service)
            status_class = None
        elif (
            event in ("http.server.request", "http.server.error")
            and service in candidates
            and status is not None
            and int(status) >= 500
        ):
            owner, status_class = service, "5xx"
        else:
            continue
        if owner not in candidates:
            continue
        key = (
            service,
            event,
            record.get("dependency_identity") or "",
            record.get("error_type") or "",
            status_class or "",
        )
        group = groups[owner].get(key)
        if group is None:
            groups[owner][key] = _Group(key, 1, record)
        else:
            group.count += 1
    return groups


# --- Item ------------------------------------------------------------------------------------


def _z_support(z: float, config: EngineConfig) -> float:
    params = config.evidence
    if math.isinf(z):
        return 1.0
    if z < params.z_floor:
        return 0.0
    return min(1.0, z / params.z_saturation)


def _metric_item(metric: _Metric, inputs: RunInputs, config: EngineConfig) -> dict[str, Any]:
    row = metric.row
    labels: dict[str, Any] = {"table": metric.table, "entity": metric.entity}
    item: dict[str, Any] = {
        "kind": "metric",
        "service": metric.reporter,
        "metric": metric.name,
        "labels": labels,
        "window": {"start": _iso(row["window_start"]), "end": _iso(row["window_end"])},
        "stance": SUPPORTS,
        "first_observed_at": _iso(metric.first),
    }
    if metric.signal is None:
        item["summary"] = clip(
            f"{metric.reporter} im lặng (không còn telemetry) từ {_iso(metric.first)}",
            config.evidence.summary_max_chars,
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
        item["baseline"] = {"median": median, "scale": entry.get("scale")}
        if median > 0 and value is not None:
            item["change_ratio"] = round(float(value) / median, 6)
    item["summary"] = clip(
        f"{metric.name} tại {metric.entity}: {value:.4g} (z {metric.z:.3g}), "
        f"bắt đầu {_iso(metric.first)}"
        if isinstance(value, int | float)
        else f"{metric.name} tại {metric.entity}: z {metric.z:.3g}",
        config.evidence.summary_max_chars,
    )
    return item


def _trace_item(group: _Group, config: EngineConfig) -> dict[str, Any]:
    span = group.sample
    service, kind, identity, operation, status = group.key
    target = " ".join(part for part in (identity, operation) if part) or span.get("span_name")
    reason = "lỗi" if status == "error" else "chậm"
    return {
        "kind": "trace",
        "service": service,
        "trace_id": span["trace_id"],
        "span_id": span["span_id"],
        "labels": {
            "span_kind": kind,
            "dependency_identity": identity or None,
            "operation_name": operation or None,
            "status": status,
            "span_count": group.count,
            "duration_ms": span["duration_ms"],
            "threshold_ms": span.get("threshold_ms"),
        },
        "stance": SUPPORTS,
        "summary": clip(
            f"{group.count} span {kind.upper()} {reason} của {service} ({target}); "
            f"chậm nhất {span['duration_ms']:.0f} ms",
            config.evidence.summary_max_chars,
        ),
    }


def _log_item(group: _Group, inputs: RunInputs, config: EngineConfig) -> dict[str, Any]:
    record = group.sample
    service, event, identity, error_type, status_class = group.key
    item: dict[str, Any] = {
        "kind": "log",
        "service": service,
        "labels": {
            "event": event,
            "dependency_identity": identity or None,
            "error_type": error_type or None,
            "status_class": status_class or None,
            "record_count": group.count,
            "timestamp": _iso(record["timestamp"]),
        },
        "stance": SUPPORTS,
    }
    # Trace bị bỏ (lấy mẫu, ngân sách export) không làm tham chiếu mở (protocol mục 13.2).
    if record.get("span_id") and record["span_id"] in inputs.span_ids:
        item["trace_id"], item["span_id"] = record["trace_id"], record["span_id"]
    detail = identity or status_class or event
    kind_text = f" ({error_type})" if error_type else ""
    item["summary"] = clip(
        f"{group.count} log {event} của {service}: {detail}{kind_text}",
        config.evidence.summary_max_chars,
    )
    return item


#: (độ mạnh trong [0, 1], độ lớn thô để phân hòa, khóa mẫu, item).
_Ranked = tuple[float, float, str, dict[str, Any]]


def _rank_key(item: _Ranked) -> tuple[float, float, str]:
    return (-item[0], -item[1], item[2])


def _select(groups: list[list[_Ranked]], limit: int) -> list[dict[str, Any]]:
    """Item mạnh nhất của mỗi modality trước, rồi phần còn lại theo độ mạnh; hòa theo độ lớn thô
    (z, số span, số log) rồi khóa mẫu."""
    ordered = [sorted(group, key=_rank_key) for group in groups]
    chosen = [group[0] for group in ordered if group]
    rest = sorted((item for group in ordered for item in group[1:]), key=_rank_key)
    return [item[3] for item in (chosen + rest)[:limit]]


def collect_evidence(
    scores: ComponentScores, inputs: RunInputs, config: EngineConfig
) -> EvidenceResult:
    """Evidence, độ mạnh và V(s) của mọi candidate cho một incident (cùng cửa sổ phân tích với
    các thành phần)."""
    start, end = scores.window_start, scores.detected_at
    params = config.evidence
    metrics, observed = _metrics(inputs, config, start, end)
    traces = _traces(inputs, config, start, end)
    logs = _logs(inputs, config, start, end)
    result: dict[str, CandidateEvidence] = {}
    for candidate in config.candidates.order:
        own = metrics.get(candidate, {})
        metric_items = [
            (_z_support(m.z, config), m.z, f"{m.name}|{m.entity}", _metric_item(m, inputs, config))
            for m in own.values()
        ]
        trace_groups = list(traces.get(candidate, {}).values())
        log_groups = list(logs.get(candidate, {}).values())
        trace_items = [
            (
                min(1.0, g.count / params.trace_saturation),
                float(g.count),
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
                _log_item(g, inputs, config),
            )
            for g in log_groups
        ]
        items = _select([metric_items, trace_items, log_items], params.per_candidate)

        by_modality: dict[str, float] = dict.fromkeys(MODALITIES, 0.0)
        for metric in own.values():
            modality = metric.signal.modality if metric.signal else "metrics"
            by_modality[modality] = max(by_modality[modality], _z_support(metric.z, config))
        span_count = sum(group.count for group in trace_groups)
        log_count = sum(group.count for group in log_groups)
        by_modality["traces"] = max(
            by_modality["traces"], min(1.0, span_count / params.trace_saturation)
        )
        by_modality["logs"] = max(by_modality["logs"], min(1.0, log_count / params.log_saturation))
        support = {
            modality: (by_modality[modality] if inputs.available(modality) else 0.0)
            for modality in MODALITIES
        }
        if not own and candidate in observed and len(items) < params.per_candidate:
            items.append(
                {
                    "kind": "metric",
                    "service": candidate,
                    "metric": "max_directional_z",
                    "labels": {"entity": candidate},
                    "window": {"start": _iso(start), "end": _iso(end)},
                    "stance": REFUTES,
                    "statistical_score": round(observed[candidate], 6),
                    "summary": clip(
                        f"Tín hiệu của {candidate} trong cửa sổ đều dưới ngưỡng "
                        f"(z lớn nhất {observed[candidate]:.3g})",
                        params.summary_max_chars,
                    ),
                }
            )
        strongest = max(own.values(), key=lambda m: (m.z, m.name, m.entity), default=None)
        mechanism = MECHANISMS.get(strongest.name) if strongest else None
        peak = scores.edge_peaks.get(candidate)
        component, identity = candidate, None
        if peak is not None:
            identity = peak.identity
            resolution = config.owner_map.resolve(peak.identity, peak.caller)
            if resolution is not None and resolution.kind == INFRASTRUCTURE:
                component = resolution.component or candidate
        result[candidate] = CandidateEvidence(
            items=items,
            support=support,
            strength=sum(support.values()) / len(MODALITIES),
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
    missing = [m for m in MODALITIES if not inputs.available(m)]
    if missing:
        notes.append("modality không dùng được (V chiết khấu): " + ", ".join(missing))
    return EvidenceResult(result, dict(inputs.availability), notes, baseline)
