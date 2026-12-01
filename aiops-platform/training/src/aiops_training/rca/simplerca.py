"""SimpleRCA (Fang et al. 2025, arXiv 2510.04711v2, mục 3.1.2; evaluation-protocol-v1 mục 15.2.1).

Luật cảnh báo đơn giản trên ba modality, xếp service theo **số cảnh báo**:

- metric: mỗi metric của service (service × bảng × cột; cạnh quy về bên gọi, hàng đợi về worker)
  cảnh báo một lần nếu trong cửa sổ phân tích có giá trị lệch khỏi đoạn tham chiếu
  (`|x − mean| > k_sigma × std` và/hoặc `x > P95`, theo `metric_rule`); service im lặng
  (`telemetry_silent`) trong cửa sổ phân tích là một cảnh báo;
- trace: P95 thời lượng span SERVER/CONSUMER của service ≥ `m` × P95 ở đoạn tham chiếu;
- log: số log chứa từ khóa lỗi ≥ `log_threshold`.

Đoạn tham chiếu là phần ngay trước cửa sổ phân tích trong cùng run, bỏ warmup và bỏ khoảng của các
incident trước đó (do detector khai báo); cửa sổ phân
tích lấy từ incident của detector (`[onset − lookback, detected_at]`), không dùng thời điểm bắt
đầu fault (ground truth).
Chỗ khác bài gốc ghi ở `configs/simplerca-v1.json` (`deviations_from_paper`).
"""

from __future__ import annotations

import hashlib
import json
import math
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from ..graph.config import TRAINING_ROOT
from ..telemetry.availability import DROPPED_TRACE_FLAG, unavailable_modalities
from .baselines import BaselineError, Incident, IncidentRecord, _iso, coerce_overrides
from .candidates import load_candidate_set
from .schema import SCHEMA_VERSION, CandidateSet

DEFAULT_SIMPLERCA_CONFIG = TRAINING_ROOT / "configs" / "simplerca-v1.json"
NAME = "simplerca"
METRIC_RULES = ("3sigma", "p95", "either")
_ENTITY = {
    "service_windows": ("service_name",),
    "edge_windows": ("caller_service", "dependency_identity"),
    "queue_windows": ("consumer_service", "queue"),
}
_OWNER = {
    "service_windows": "service_name",
    "edge_windows": "caller_service",
    "queue_windows": "consumer_service",
}
_ENTRY_KINDS = ("server", "consumer")


@dataclass(frozen=True)
class SimpleRcaConfig:
    version: str
    sha256: str
    candidates: CandidateSet
    candidates_sha256: str
    k_sigma: float
    m: float
    reference_seconds: float
    min_reference_seconds: float
    lookback_seconds: float
    metric_rule: str
    log_threshold: int
    log_keywords: tuple[str, ...]
    metric_columns: dict[str, tuple[str, ...]]
    min_trace_spans: int = 5
    feature_window_s: int = 30
    noise_filter_version: str = "noise.v1"

    def parameters(self) -> dict[str, Any]:
        return {
            "k_sigma": self.k_sigma,
            "m": self.m,
            "reference_seconds": self.reference_seconds,
            "min_reference_seconds": self.min_reference_seconds,
            "lookback_seconds": self.lookback_seconds,
            "metric_rule": self.metric_rule,
            "log_threshold": self.log_threshold,
            "log_keywords": list(self.log_keywords),
            "min_trace_spans": self.min_trace_spans,
            "feature_window_s": self.feature_window_s,
            "noise_filter_version": self.noise_filter_version,
        }

    def lineage(self) -> dict[str, str]:
        return {
            "rca_config_sha256": self.sha256,
            "candidate_set_version": self.candidates.version,
            "candidates_sha256": self.candidates_sha256,
        }

    def config_ref(self) -> str:
        encoded = json.dumps(
            {"parameters": self.parameters(), "lineage": self.lineage()}, sort_keys=True
        ).encode()
        return f"{self.version}#{NAME}:{hashlib.sha256(encoded).hexdigest()[:12]}"

    def with_overrides(self, **overrides: Any) -> SimpleRcaConfig:
        values = coerce_overrides(self, overrides)
        updated = SimpleRcaConfig(**{**self.__dict__, **values})
        updated.validate()
        return updated

    def validate(self) -> None:
        if self.k_sigma <= 0 or self.m <= 0:
            raise BaselineError("k_sigma và m phải > 0")
        if self.metric_rule not in METRIC_RULES:
            raise BaselineError(f"metric_rule phải thuộc {METRIC_RULES}")
        if not 0 < self.min_reference_seconds <= self.reference_seconds:
            raise BaselineError("0 < min_reference_seconds <= reference_seconds")
        if self.min_trace_spans < 1:
            raise BaselineError("min_trace_spans phải >= 1")
        if self.lookback_seconds < 0 or self.log_threshold < 1 or not self.log_keywords:
            raise BaselineError("lookback_seconds >= 0, log_threshold >= 1, có từ khóa log")


def load_simplerca_config(path: Path = DEFAULT_SIMPLERCA_CONFIG) -> SimpleRcaConfig:
    raw = path.read_bytes()
    data = json.loads(raw)
    candidates, candidates_sha = load_candidate_set(TRAINING_ROOT / data["candidates_config"])
    params = data["parameters"]
    config = SimpleRcaConfig(
        version=data["rca_config_version"],
        sha256=hashlib.sha256(raw).hexdigest(),
        candidates=candidates,
        candidates_sha256=candidates_sha,
        k_sigma=float(params["k_sigma"]),
        m=float(params["m"]),
        reference_seconds=float(params["reference_seconds"]),
        min_reference_seconds=float(params["min_reference_seconds"]),
        lookback_seconds=float(params["lookback_seconds"]),
        metric_rule=params["metric_rule"],
        log_threshold=int(params["log_threshold"]),
        log_keywords=tuple(keyword.lower() for keyword in params["log_keywords"]),
        metric_columns={
            table: tuple(columns) for table, columns in data["rules"]["metric_columns"].items()
        },
        min_trace_spans=int(params["min_trace_spans"]),
        feature_window_s=int(data["inputs"]["feature_window_s"]),
        noise_filter_version=data["inputs"]["noise_filter_version"],
    )
    config.validate()
    return config


# --- Thống kê ---------------------------------------------------------------------------------


def percentile(values: list[float], q: float) -> float:
    """Nội suy tuyến tính tại `q × (n − 1)` của dãy đã sắp (như `numpy.percentile` mặc định)."""
    ordered = sorted(values)
    position = q * (len(ordered) - 1)
    low = math.floor(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def metric_alert(
    reference: list[float], window: list[float], config: SimpleRcaConfig
) -> tuple[bool, float | None]:
    """Cảnh báo của một chuỗi và giá trị gây cảnh báo; không đủ dữ liệu thì không cảnh báo."""
    if not reference or not window:
        return False, None
    mean = sum(reference) / len(reference)
    std = math.sqrt(sum((value - mean) ** 2 for value in reference) / len(reference))
    p95 = percentile(reference, 0.95)
    for value in window:
        sigma = abs(value - mean) > config.k_sigma * std
        over = value > p95
        hit = {"3sigma": sigma, "p95": over, "either": sigma or over}[config.metric_rule]
        if hit:
            return True, value
    return False, None


# --- Đầu vào ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class Windows:
    analysis_start: datetime
    end: datetime
    reference_start: datetime
    reference_end: datetime
    reference_seconds: float
    truncated: bool
    #: Khoảng của incident trước đó (detector khai báo) bị loại khỏi đoạn tham chiếu.
    excluded: tuple[tuple[datetime, datetime], ...] = ()

    def in_reference(self, start: datetime, end: datetime) -> bool:
        return (
            self.reference_start <= start
            and end <= self.reference_end
            and not any(start < high and low < end for low, high in self.excluded)
        )

    def in_analysis(self, start: datetime, end: datetime) -> bool:
        return self.analysis_start <= start and end <= self.end


def prior_incidents(
    incident: Incident, others: tuple[Incident, ...]
) -> tuple[tuple[datetime, datetime], ...]:
    """Khoảng `[onset, resolved_at]` của các incident phát hiện trước incident này; incident chưa
    kết thúc tới `detected_at` thì tính tới `detected_at` (chỉ dùng thông tin có tới lúc đó)."""
    intervals = []
    for other in others:
        if other.incident_id == incident.incident_id or other.detected_at > incident.detected_at:
            continue
        end = other.resolved_at if other.resolved_at is not None else incident.detected_at
        intervals.append((other.estimated_start_time, min(end, incident.detected_at)))
    return tuple(sorted(intervals))


def windows(
    incident: Incident,
    features_dir: Path,
    config: SimpleRcaConfig,
    others: tuple[Incident, ...] = (),
) -> Windows:
    """Cửa sổ phân tích và đoạn tham chiếu: `reference_seconds` ngay trước cửa sổ phân tích, chỉ
    phần không warmup, bỏ khoảng của incident trước đó; độ dài thật ghi ở `reference_seconds`."""
    start = incident.estimated_start_time - timedelta(seconds=config.lookback_seconds)
    desired = start - timedelta(seconds=config.reference_seconds)
    table = pq.read_table(
        features_dir / "service_windows.parquet", columns=["window_start", "window_end", "warmup"]
    )
    healthy = [
        row["window_start"]
        for row in table.to_pylist()
        if not row["warmup"] and row["window_end"] <= start
    ]
    earliest = min(healthy) if healthy else start
    reference_start = max(desired, earliest)
    excluded = prior_incidents(incident, others)
    seconds = max(0.0, (start - reference_start).total_seconds())
    for low, high in _merge(excluded):
        overlap = (min(high, start) - max(low, reference_start)).total_seconds()
        seconds -= max(0.0, overlap)
    return Windows(
        analysis_start=start,
        end=incident.detected_at,
        reference_start=reference_start,
        reference_end=start,
        reference_seconds=max(0.0, seconds),
        truncated=seconds < config.reference_seconds,
        excluded=excluded,
    )


def _merge(intervals: tuple[tuple[datetime, datetime], ...]) -> list[tuple[datetime, datetime]]:
    merged: list[tuple[datetime, datetime]] = []
    for low, high in sorted(intervals):
        if merged and low <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], high))
        else:
            merged.append((low, high))
    return merged


def _metric_series(
    features_dir: Path, config: SimpleRcaConfig, span: Windows
) -> tuple[dict[tuple[str, str, str, str], dict[str, list[tuple[datetime, float]]]], set[str]]:
    """(owner, bảng, cột, thực thể) → giá trị không rỗng ở đoạn tham chiếu và cửa sổ phân tích;
    kèm tập service im lặng (`telemetry_silent`) trong cửa sổ phân tích."""
    series: dict[tuple[str, str, str, str], dict[str, list[tuple[datetime, float]]]] = defaultdict(
        lambda: {"reference": [], "window": []}
    )
    silent: set[str] = set()
    for table_name, columns in config.metric_columns.items():
        path = features_dir / f"{table_name}.parquet"
        if not path.is_file():
            continue
        keys = _ENTITY[table_name]
        extra = ["telemetry_silent"] if table_name == "service_windows" else []
        rows = pq.read_table(
            path, columns=["window_start", "window_end", "warmup", *keys, *columns, *extra]
        ).to_pylist()
        for row in rows:
            if row["warmup"]:
                continue
            if span.in_reference(row["window_start"], row["window_end"]):
                part = "reference"
            elif span.in_analysis(row["window_start"], row["window_end"]):
                part = "window"
                if row.get("telemetry_silent"):
                    silent.add(row["service_name"])
            else:
                continue
            entity = "|".join(str(row[key]) for key in keys)
            owner = row[_OWNER[table_name]]
            for column in columns:
                value = row[column]
                if value is not None and math.isfinite(value):
                    series[(owner, table_name, column, entity)][part].append(
                        (row["window_start"], float(value))
                    )
    return series, silent


def _entry_spans(spans_path: Path, start: datetime, end: datetime) -> list[dict[str, Any]]:
    table = pq.read_table(
        spans_path,
        columns=["service_name", "span_kind", "duration_ms", "end_time", "trace_id", "span_id"],
    )
    end_ns = table.column("end_time").cast(pa.int64())
    lower = int(start.timestamp() * 1e9)
    upper = int(end.timestamp() * 1e9)
    mask = pc.and_(
        pc.and_(pc.greater_equal(end_ns, lower), pc.less(end_ns, upper)),
        pc.is_in(table.column("span_kind"), value_set=pa.array(list(_ENTRY_KINDS))),
    )
    return [
        row
        for row in table.filter(mask).to_pylist()
        if row["duration_ms"] is not None and math.isfinite(row["duration_ms"])
    ]


def _p95_by_service(
    rows: list[dict[str, Any]], minimum: int, keep=lambda row: True
) -> dict[str, float]:
    durations: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        if keep(row):
            durations[row["service_name"]].append(float(row["duration_ms"]))
    return {
        service: percentile(values, 0.95)
        for service, values in durations.items()
        if len(values) >= minimum
    }


def _log_hits(
    logs_path: Path, start: datetime, end: datetime, config: SimpleRcaConfig
) -> dict[str, list[dict[str, Any]]]:
    if not logs_path.is_file():
        return {}
    timestamp = pa.timestamp("ns", tz="UTC")
    rows = pq.read_table(
        logs_path,
        columns=[
            "service_name",
            "timestamp",
            "level",
            "event",
            "message",
            "trace_id",
            "span_id",
            "quality_flags",
        ],
        filters=[
            ("timestamp", ">=", pa.scalar(start, timestamp)),
            ("timestamp", "<", pa.scalar(end, timestamp)),
        ],
    ).to_pylist()
    hits: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        text = " ".join(str(row[key] or "") for key in ("level", "event", "message")).lower()
        if any(keyword in text for keyword in config.log_keywords):
            hits[row["service_name"]].append(row)
    for items in hits.values():
        items.sort(key=lambda row: (row["timestamp"], row["trace_id"] or ""))
    return hits


# --- Chạy ------------------------------------------------------------------------------------


@dataclass
class SimpleRcaRun:
    incident: Incident
    windows: Windows
    alerts: dict[str, list[dict[str, Any]]] = field(default_factory=lambda: defaultdict(list))
    insufficient: bool = False


def run_simplerca(
    incident: Incident,
    telemetry_dir: Path,
    features_dir: Path,
    config: SimpleRcaConfig,
    others: tuple[Incident, ...] = (),
) -> SimpleRcaRun:
    span = windows(incident, features_dir, config, others)
    run = SimpleRcaRun(incident=incident, windows=span)
    if span.reference_seconds < config.min_reference_seconds:
        run.insufficient = True
        return run
    candidates = set(config.candidates.order)
    series, silent = _metric_series(features_dir, config, span)
    for service in sorted(silent & candidates):
        run.alerts[service].append(
            {"modality": "metrics", "signal": "telemetry_silent", "entity": service, "value": None}
        )
    # Một cảnh báo cho mỗi metric của service (owner × bảng × cột), dù có nhiều thực thể.
    seen: set[tuple[str, str, str]] = set()
    for (owner, table, column, entity), parts in sorted(series.items()):
        if owner not in candidates or (owner, table, column) in seen:
            continue
        hit, value = metric_alert(
            [value for _, value in parts["reference"]],
            [value for _, value in sorted(parts["window"])],
            config,
        )
        if hit:
            seen.add((owner, table, column))
            run.alerts[owner].append(
                {
                    "modality": "metrics",
                    "table": table,
                    "entity": entity,
                    "signal": column,
                    "value": value,
                }
            )
    unavailable = unavailable_modalities(telemetry_dir)
    rows = (
        []
        if "traces" in unavailable
        else _entry_spans(telemetry_dir / "spans.parquet", span.reference_start, span.end)
    )
    reference = _p95_by_service(
        rows,
        config.min_trace_spans,
        lambda row: span.reference_start <= _end(row) < span.reference_end
        and span.in_reference(_end(row), _end(row)),
    )
    current_rows = [row for row in rows if span.analysis_start <= _end(row) < span.end]
    current = _p95_by_service(current_rows, config.min_trace_spans)
    for service in sorted(candidates & set(reference) & set(current)):
        if reference[service] > 0 and current[service] >= config.m * reference[service]:
            slowest = max(
                (row for row in current_rows if row["service_name"] == service),
                key=lambda row: (row["duration_ms"], row["span_id"] or ""),
            )
            run.alerts[service].append(
                {
                    "modality": "traces",
                    "signal": "entry_span_p95_ms",
                    "entity": service,
                    "value": current[service],
                    "reference": reference[service],
                    "trace_id": slowest["trace_id"],
                    "span_id": slowest["span_id"],
                }
            )
    hits = _log_hits(telemetry_dir / "logs.parquet", span.analysis_start, span.end, config)
    for service, logs in sorted(hits.items()):
        if service in candidates and len(logs) >= config.log_threshold:
            first = logs[0]
            # Trace của log đã bị bỏ (suy giảm E3) hoặc trace không dùng được: không giữ tham chiếu
            # mở tới trace không còn (protocol mục 13.2).
            linked = "traces" not in unavailable and DROPPED_TRACE_FLAG not in (
                first.get("quality_flags") or []
            )
            run.alerts[service].append(
                {
                    "modality": "logs",
                    "signal": "error_keyword_count",
                    "entity": service,
                    "value": len(logs),
                    "trace_id": first["trace_id"] if linked else None,
                    "span_id": first["span_id"] if linked else None,
                }
            )
    return run


def _end(row: dict[str, Any]) -> datetime:
    return row["end_time"]


def ranking(run: SimpleRcaRun, candidates: CandidateSet) -> list[tuple[str, float]]:
    scores = {service: float(len(run.alerts.get(service, []))) for service in candidates.order}
    order = sorted(candidates.order, key=lambda s: (-scores[s], candidates.position(s)))
    return [(service, scores[service]) for service in order]


#: Thứ tự trình bày evidence: tín hiệu ít và mạnh trước (im lặng, trace, log), metric sau.
_EVIDENCE_ORDER = {"telemetry_silent": 0, "entry_span_p95_ms": 1, "error_keyword_count": 2}


def _evidence(alert: dict[str, Any], service: str, span: Windows) -> dict[str, Any]:
    window = {"start": _iso(span.analysis_start), "end": _iso(span.end)}
    if alert["signal"] == "telemetry_silent":
        return {
            "kind": "metric",
            "service": service,
            "metric": "telemetry_silent",
            "labels": {"entity": service, "modality": "metrics"},
            "window": window,
            "summary": f"{service} im lặng (nhịp tim CPU không tăng) trong cửa sổ",
        }
    if alert["modality"] == "traces":
        return {
            "kind": "trace",
            "service": service,
            "trace_id": alert["trace_id"],
            "span_id": alert["span_id"],
            "summary": f"P95 span SERVER/CONSUMER {alert['value']:.0f} ms, tham chiếu "
            f"{alert['reference']:.0f} ms (span chậm nhất làm ví dụ)",
        }
    if alert["modality"] == "logs":
        return {
            "kind": "log",
            "service": service,
            "trace_id": alert["trace_id"],
            "span_id": alert["span_id"],
            "summary": f"{alert['value']} log chứa từ khóa lỗi trong cửa sổ",
        }
    return {
        "kind": "metric",
        "service": service,
        "metric": alert["signal"],
        "labels": {
            "entity": alert["entity"],
            "modality": alert["modality"],
            "table": alert.get("table"),
        },
        "window": window,
        "summary": f"{alert['signal']} của {alert['entity']} = {alert['value']:.4g} "
        "vượt tham chiếu",
    }


def to_result(
    run: SimpleRcaRun,
    record: IncidentRecord,
    config: SimpleRcaConfig,
    created_at: str,
    inputs: dict[str, Any],
) -> dict[str, Any]:
    span = run.windows
    base = {
        "rca_result_schema_version": SCHEMA_VERSION,
        "incident_id": run.incident.incident_id,
        "run_id": record.run_id,
        "created_at": created_at,
        "window": {"start": _iso(span.analysis_start), "end": _iso(span.end)},
        "telemetry_quality": None,
        "model": {
            "name": NAME,
            "version": "1",
            "graph_ref": None,
            "config_ref": config.config_ref(),
            "parameters": config.parameters(),
            "lineage": config.lineage(),
            "inputs": {"incident_record_sha256": record.sha256, **inputs},
            "reference": {
                "start": _iso(span.reference_start),
                "end": _iso(span.reference_end),
                "seconds": span.reference_seconds,
                "truncated": span.truncated,
            },
        },
        "symptom": dict(run.incident.symptom),
    }
    if run.insufficient:
        return {**base, "verdict": "insufficient_evidence", "ranking": []}
    return {
        **base,
        "verdict": "ranked",
        "ranking": [
            {
                "rank": position + 1,
                "candidate": {"service": service, "component": None, "dependency_identity": None},
                "score": score,
                "mechanism": None,
                "propagation_path": [],
                "evidence": [
                    _evidence(alert, service, span)
                    for alert in sorted(
                        run.alerts.get(service, []),
                        key=lambda item: _EVIDENCE_ORDER.get(item["signal"], 3),
                    )[:3]
                ],
            }
            for position, (service, score) in enumerate(ranking(run, config.candidates))
        ],
    }
