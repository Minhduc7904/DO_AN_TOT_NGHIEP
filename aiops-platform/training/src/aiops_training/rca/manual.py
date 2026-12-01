"""Baseline thủ công tự động `base-manual-auto` (ADR-006 mục 3.2, evaluation-protocol-v1 mục 15.2).

Mô phỏng SRE làm offline trên artifact export, chỉ với tín hiệu người có: dashboard RED theo
service, trace lỗi/chậm trong cửa sổ incident, log theo `trace_id`. Không dùng điểm bất thường,
mô hình đã học, graph model hay ground truth. Quy trình và quy ước đếm artifact (E4, mục 15.4) ở
`configs/base-manual-auto-v1.json`:

1. Mở dashboard RED (2 truy vấn PromQL): tỉ lệ 5xx và p95 theo service trong cửa sổ.
2. Tìm trace có span lỗi/chậm; mở theo thứ tự: chạm service triệu chứng, nhiều span lỗi, span dài.
3. Mỗi trace mở (1 artifact): đi theo **nhánh lỗi/chậm** của cây span (span lỗi, span chậm hơn
   ngưỡng, hoặc span chiếm ít nhất `dominant_fraction` thời lượng của cha đang nằm trên nhánh;
   gồm nhánh async và lời gọi auth trong cùng trace) tới span CLIENT **sâu nhất** → candidate sở hữu
   `dependency_identity` của span theo owner-map. Callee không có span SERVER phía sau (C6:
   `identity` bị dừng) vẫn kết luận được.
4. Trace không kết luận được từ span: truy vấn log theo `trace_id` (1 artifact); log lỗi sớm nhất
   (quy `dependency_identity` của log qua owner-map nếu có).
5. Mỗi kết luận một phiếu; dừng khi dẫn đầu đủ `confirm_votes` hoặc đã mở `max_traces`.
6. Không phiếu nào: xếp theo dashboard RED (tỉ lệ 5xx; mọi tỉ lệ bằng 0 thì p95).

Nhật ký thao tác ghi candidate dẫn đầu sau mỗi artifact; "kết luận đúng ở artifact thứ mấy" do
evaluator tính vì cần ground truth.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from ..features.pipeline import histogram_quantile, increase
from ..graph.config import TRAINING_ROOT
from ..graph.ownership import OwnerMap, load_owner_map
from ..telemetry.availability import unavailable_modalities
from ..telemetry.identity import PROBE_ROUTES
from .baselines import BaselineError, Incident, IncidentRecord, _iso, coerce_overrides
from .candidates import load_candidate_set
from .schema import SCHEMA_VERSION, CandidateSet

DEFAULT_MANUAL_CONFIG = TRAINING_ROOT / "configs" / "base-manual-auto-v1.json"
NAME = "base-manual-auto"
METRIC_QUERY = "metric_query"
TRACE = "trace"
LOG_QUERY = "log_query"
_REQUESTS = "http_server_request_count_total"
_DURATION = "http_server_request_duration_seconds_bucket"
_SPAN_COLUMNS = (
    "trace_id",
    "span_id",
    "parent_span_id",
    "service_name",
    "span_kind",
    "span_name",
    "status",
    "duration_ms",
    "dependency_identity",
)


@dataclass(frozen=True)
class ManualConfig:
    version: str
    sha256: str
    candidates: CandidateSet
    candidates_sha256: str
    owner_map: OwnerMap
    lookback_seconds: float
    slow_threshold_ms: float
    max_traces: int
    confirm_votes: int
    counting_version: str
    dominant_fraction: float = 0.5

    def parameters(self) -> dict[str, Any]:
        return {
            "lookback_seconds": self.lookback_seconds,
            "slow_threshold_ms": self.slow_threshold_ms,
            "dominant_fraction": self.dominant_fraction,
            "max_traces": self.max_traces,
            "confirm_votes": self.confirm_votes,
            "artifact_counting": self.counting_version,
        }

    def lineage(self) -> dict[str, str]:
        return {
            "rca_config_sha256": self.sha256,
            "owner_map_version": self.owner_map.version,
            "owner_map_sha256": self.owner_map.sha256,
            "candidate_set_version": self.candidates.version,
            "candidates_sha256": self.candidates_sha256,
        }

    def config_ref(self) -> str:
        encoded = json.dumps(
            {"parameters": self.parameters(), "lineage": self.lineage()}, sort_keys=True
        ).encode()
        return f"{self.version}#{NAME}:{hashlib.sha256(encoded).hexdigest()[:12]}"

    def with_overrides(self, **overrides: Any) -> ManualConfig:
        values = coerce_overrides(self, overrides)
        updated = ManualConfig(**{**self.__dict__, **values})
        updated.validate()
        return updated

    def validate(self) -> None:
        if self.lookback_seconds < 0 or self.slow_threshold_ms <= 0:
            raise BaselineError("lookback_seconds >= 0 và slow_threshold_ms > 0")
        if not 0 < self.dominant_fraction <= 1:
            raise BaselineError("dominant_fraction phải trong (0, 1]")
        if self.max_traces < 1 or self.confirm_votes < 1:
            raise BaselineError("max_traces và confirm_votes phải >= 1")


def load_manual_config(path: Path = DEFAULT_MANUAL_CONFIG) -> ManualConfig:
    raw = path.read_bytes()
    data = json.loads(raw)
    candidates, candidates_sha = load_candidate_set(TRAINING_ROOT / data["candidates_config"])
    params = data["parameters"]
    config = ManualConfig(
        version=data["rca_config_version"],
        sha256=hashlib.sha256(raw).hexdigest(),
        candidates=candidates,
        candidates_sha256=candidates_sha,
        owner_map=load_owner_map(TRAINING_ROOT / data["owner_map"]),
        lookback_seconds=float(data["window"]["lookback_seconds"]),
        slow_threshold_ms=float(params["slow_threshold_ms"]),
        max_traces=int(params["max_traces"]),
        confirm_votes=int(params["confirm_votes"]),
        dominant_fraction=float(params["dominant_fraction"]),
        counting_version=data["artifact_counting"]["version"],
    )
    config.validate()
    return config


# --- Đọc telemetry ---------------------------------------------------------------------------


def _ns(moment: datetime) -> int:
    return int(moment.timestamp()) * 1_000_000_000 + moment.microsecond * 1_000


def _spans(path: Path, start: datetime, end: datetime) -> dict[str, list[dict[str, Any]]]:
    """Span theo trace, chỉ trace có ít nhất một span kết thúc trong `[start, end)`; trong trace chỉ
    giữ span kết thúc trước `end` (dữ liệu có tới lúc phát hiện)."""
    table = pq.read_table(path, columns=[*_SPAN_COLUMNS, "end_time"])
    end_ns = table.column("end_time").cast(pa.int64())
    keep = pc.less(end_ns, pa.scalar(_ns(end), pa.int64()))
    table = table.filter(keep).append_column("end_ns", end_ns.filter(keep))
    in_window = pc.greater_equal(table.column("end_ns"), pa.scalar(_ns(start), pa.int64()))
    traces = pc.unique(table.filter(in_window).column("trace_id"))
    table = table.filter(pc.is_in(table.column("trace_id"), value_set=traces))
    by_trace: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in table.drop_columns(["end_time"]).to_pylist():
        by_trace[row["trace_id"]].append(row)
    return by_trace


def _error_logs(path: Path, trace_id: str, end: datetime) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    table = pq.read_table(
        path,
        columns=[
            "trace_id",
            "span_id",
            "service_name",
            "level",
            "timestamp",
            "event",
            "dependency_identity",
        ],
        filters=[("trace_id", "=", trace_id)],
    ).to_pylist()
    return sorted(
        (
            row
            for row in table
            if (row["level"] or "").lower() in ("error", "fatal") and row["timestamp"] < end
        ),
        key=lambda row: (row["timestamp"], row["service_name"] or ""),
    )


def red_dashboard(
    path: Path, start: datetime, end: datetime, time_start: datetime | None = None
) -> dict[str, dict[str, float | None]]:
    """Tỉ lệ 5xx và p95 (giây) theo service trong `[start, end)` từ counter/histogram thô.

    Chỉ đọc mẫu trong `[start − 60 s, end)`: mẫu trước `start` làm mốc của counter (series có mẫu
    trước `start`, hoặc có mẫu đầu trong một bước scrape từ đầu artifact `time_start`, coi là đã tồn
    tại: mẫu đầu chỉ là mốc, như quy tắc `carried` của feature pipeline).
    """
    margin = start - timedelta(seconds=60)
    table = pq.read_table(
        path,
        columns=[
            "metric_name",
            "service_name",
            "service_instance_id",
            "http_route_template",
            "http_method",
            "http_status_class",
            "status",
            "le",
            "timestamp",
            "value",
        ],
        filters=[
            ("metric_name", "in", [_REQUESTS, _DURATION]),
            ("timestamp", ">=", pa.scalar(margin, pa.timestamp("ns", tz="UTC"))),
            ("timestamp", "<", pa.scalar(end, pa.timestamp("ns", tz="UTC"))),
        ],
    ).to_pylist()
    series: dict[tuple, list[tuple[float, float]]] = defaultdict(list)
    for row in table:
        if row["value"] is None or row["http_route_template"] in PROBE_ROUTES:
            continue
        key = (
            row["metric_name"],
            row["service_name"],
            row["service_instance_id"],
            row["http_route_template"],
            row["http_method"],
            row["http_status_class"],
            row["status"],
            row["le"],
        )
        series[key].append((row["timestamp"].timestamp(), row["value"]))
    requests: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0])
    buckets: dict[str, dict[float, float]] = defaultdict(lambda: defaultdict(float))
    for key, points in series.items():
        points.sort()
        amount = increase(
            [p[0] for p in points],
            [p[1] for p in points],
            start.timestamp(),
            end.timestamp(),
            points[0][0] < start.timestamp()
            or (time_start is not None and points[0][0] <= time_start.timestamp() + 5.0),
        )
        service = key[1]
        if key[0] == _REQUESTS:
            requests[service][0] += amount
            if key[5] == "5xx":
                requests[service][1] += amount
        elif key[7] is not None:
            buckets[service][float(key[7])] += amount
    result: dict[str, dict[str, float | None]] = {}
    for service in sorted(set(requests) | set(buckets)):
        total, errors = requests.get(service, [0.0, 0.0])
        result[service] = {
            "error_ratio": errors / total if total > 0 else None,
            "p95_seconds": histogram_quantile(0.95, dict(buckets.get(service, {}))),
        }
    return result


# --- Luật ------------------------------------------------------------------------------------


def _flagged(span: dict[str, Any], config: ManualConfig) -> bool:
    return span["status"] == "error" or (span["duration_ms"] or 0.0) >= config.slow_threshold_ms


def _depths(spans: list[dict[str, Any]]) -> dict[str, int]:
    """Độ sâu trong cây span của trace.

    Gốc thật (không có cha) = 0. Span mồ côi (cha không có trong dữ liệu: trace bị cắt tại
    `detected_at` hoặc do ngân sách export) không biết vị trí thật, nên cây con của nó được đặt sâu
    hơn mọi span của cây gốc thật (cha của nó chắc chắn nằm dưới gốc). Vòng cha-con hỏng bị cắt.
    """
    by_id = {span["span_id"]: span for span in spans}
    children: dict[str, list[str]] = defaultdict(list)
    roots, orphans = [], []
    for span in spans:
        parent = span["parent_span_id"]
        if not parent:
            roots.append(span["span_id"])
        elif parent not in by_id:
            orphans.append(span["span_id"])
        else:
            children[parent].append(span["span_id"])
    depths: dict[str, int] = {}

    def walk(starts: list[str], base: int) -> int:
        deepest = base - 1
        stack = [(span_id, base) for span_id in sorted(starts)]
        while stack:
            span_id, depth = stack.pop()
            if span_id in depths:
                continue
            depths[span_id] = depth
            deepest = max(deepest, depth)
            stack.extend((child, depth + 1) for child in sorted(children.get(span_id, [])))
        return deepest

    deepest = walk(roots, 0)
    walk(orphans, deepest + 1)
    for span_id in by_id:  # vòng cha-con hỏng: không tới được từ gốc nào
        depths.setdefault(span_id, 0)
    return depths


def slow_path(spans: list[dict[str, Any]], config: ManualConfig) -> set[str]:
    """Span trên nhánh lỗi/chậm: lỗi, chậm hơn ngưỡng, hoặc chiếm ít nhất `dominant_fraction` thời
    lượng của cha đang ở trên nhánh (đi theo phần thời gian chiếm ưu thế như SRE đọc waterfall)."""
    by_id = {span["span_id"]: span for span in spans}
    children: dict[str, list[str]] = defaultdict(list)
    starts = []
    for span in spans:
        parent = span["parent_span_id"]
        if parent and parent in by_id:
            children[parent].append(span["span_id"])
        else:
            starts.append(span["span_id"])
    followed: set[str] = set()
    stack = [(span_id, None) for span_id in sorted(starts)]
    seen: set[str] = set()
    while stack:
        span_id, parent_duration = stack.pop()
        if span_id in seen:
            continue
        seen.add(span_id)
        span = by_id[span_id]
        duration = span["duration_ms"] or 0.0
        if _flagged(span, config) or (
            parent_duration is not None and duration >= config.dominant_fraction * parent_duration
        ):
            followed.add(span_id)
            next_duration = duration
        else:
            next_duration = None
        stack.extend((child, next_duration) for child in sorted(children.get(span_id, [])))
    # Span không tới được từ gốc nào (vòng cha-con hỏng): chỉ xét chính nó.
    followed |= {
        span_id for span_id, span in by_id.items() if span_id not in seen and _flagged(span, config)
    }
    return followed


def deepest_client(spans: list[dict[str, Any]], config: ManualConfig) -> dict[str, Any] | None:
    """Span CLIENT sâu nhất trên nhánh lỗi/chậm (hòa: dài hơn, rồi span_id)."""
    depths = _depths(spans)
    path = slow_path(spans, config)
    clients = [
        span
        for span in spans
        if span["span_kind"] == "client" and span["dependency_identity"] and span["span_id"] in path
    ]
    if not clients:
        return None
    return min(
        clients,
        key=lambda span: (-depths[span["span_id"]], -(span["duration_ms"] or 0.0), span["span_id"]),
    )


def trace_order(
    traces: dict[str, list[dict[str, Any]]], symptom: str | None, config: ManualConfig
) -> list[str]:
    """Trace có span lỗi/chậm, theo thứ tự SRE mở: chạm service triệu chứng, nhiều span lỗi, span
    dài nhất, trace_id."""
    keyed = []
    for trace_id, spans in traces.items():
        if not any(_flagged(span, config) for span in spans):
            continue
        keyed.append(
            (
                not any(span["service_name"] == symptom for span in spans),
                -sum(1 for span in spans if span["status"] == "error"),
                -max(span["duration_ms"] or 0.0 for span in spans),
                trace_id,
            )
        )
    return [key[-1] for key in sorted(keyed)]


@dataclass
class ManualRun:
    incident: Incident
    window_start: datetime
    votes: Counter = field(default_factory=Counter)
    touched: set[str] = field(default_factory=set)
    steps: list[dict[str, Any]] = field(default_factory=list)
    evidence: dict[str, list[dict[str, Any]]] = field(default_factory=lambda: defaultdict(list))
    dashboard: dict[str, dict[str, float | None]] = field(default_factory=dict)
    fallback: bool = False
    #: Modality không dùng được của artifact (suy giảm E3): luật của nó không chạy.
    unavailable: list[str] = field(default_factory=list)

    def leader(self, candidates: CandidateSet) -> str | None:
        if not self.votes:
            return None
        return min(self.votes, key=lambda c: (-self.votes[c], candidates.position(c)))

    def record(self, kind: str, ref: str, candidates: CandidateSet) -> None:
        self.steps.append(
            {
                "index": len(self.steps) + 1,
                "kind": kind,
                "ref": ref,
                "leader_after": self.leader(candidates),
            }
        )


def run_manual(
    incident: Incident,
    telemetry_dir: Path,
    config: ManualConfig,
    time_start: datetime | None = None,
) -> ManualRun:
    start = incident.estimated_start_time - timedelta(seconds=config.lookback_seconds)
    end = incident.detected_at
    run = ManualRun(
        incident=incident, window_start=start, unavailable=unavailable_modalities(telemetry_dir)
    )
    candidates = config.candidates
    # Panel vẫn được mở (đếm như người làm), nhưng không có dữ liệu khi metric không dùng được.
    if "metrics" not in run.unavailable:
        run.dashboard = red_dashboard(telemetry_dir / "metrics.parquet", start, end, time_start)
    run.record(METRIC_QUERY, "red:error_ratio_by_service", candidates)
    run.record(METRIC_QUERY, "red:latency_p95_by_service", candidates)
    traces = (
        {} if "traces" in run.unavailable else _spans(telemetry_dir / "spans.parquet", start, end)
    )
    for trace_id in trace_order(traces, incident.symptom.get("service"), config):
        leader = run.leader(candidates)
        if leader is not None and run.votes[leader] >= config.confirm_votes:
            break
        if sum(1 for step in run.steps if step["kind"] == TRACE) >= config.max_traces:
            break
        spans = traces[trace_id]
        run.touched |= {span["service_name"] for span in spans} & set(candidates.order)
        span = deepest_client(spans, config)
        conclusion = None
        if span is not None:
            resolution = config.owner_map.resolve(span["dependency_identity"], span["service_name"])
            conclusion = resolution.candidate if resolution else None
        if conclusion is not None and span is not None:
            run.votes[conclusion] += 1
            run.evidence[conclusion].append(
                {
                    "kind": "trace",
                    "service": span["service_name"],
                    "trace_id": trace_id,
                    "span_id": span["span_id"],
                    "summary": f"{span['span_name']}: {span['status']}, "
                    f"{(span['duration_ms'] or 0.0):.0f} ms (span CLIENT sâu nhất trên nhánh "
                    "lỗi/chậm)",
                }
            )
            run.record(TRACE, trace_id, candidates)
            continue
        run.record(TRACE, trace_id, candidates)
        logs = (
            []
            if "logs" in run.unavailable
            else _error_logs(telemetry_dir / "logs.parquet", trace_id, end)
        )
        for log in logs:
            resolution = config.owner_map.resolve(log["dependency_identity"], log["service_name"])
            conclusion = (
                resolution.candidate
                if resolution is not None and resolution.candidate is not None
                else log["service_name"]
                if log["service_name"] in candidates.order
                else None
            )
            if conclusion is not None:
                run.votes[conclusion] += 1
                run.evidence[conclusion].append(
                    {
                        "kind": "log",
                        "service": log["service_name"],
                        "trace_id": trace_id,
                        "span_id": log["span_id"],
                        "summary": f"log lỗi sớm nhất của trace: {log['event']}",
                    }
                )
                break
        run.record(LOG_QUERY, f"trace_id={trace_id}", candidates)
    run.fallback = not run.votes
    if run.fallback:
        # Kết luận đến từ dashboard (sau panel thứ hai) và giữ nguyên qua các trace không kết luận.
        top = ranking(run, config)[0]
        if top[1] is not None:
            for step in run.steps[1:]:
                step["leader_after"] = top[0]
    return run


def dashboard_metric(
    dashboard: dict[str, dict[str, float | None]], candidates: CandidateSet
) -> str:
    """Panel dùng để xếp khi không có phiếu: tỉ lệ 5xx nếu có candidate lỗi, không thì p95.
    Điểm bằng nhau chỉ phân xử theo tie-break (mục 18.1), để ranking khớp luật của harness."""
    if any(
        (values["error_ratio"] or 0.0) > 0
        for service, values in dashboard.items()
        if service in candidates.order
    ):
        return "error_ratio"
    return "p95_seconds"


def ranking(run: ManualRun, config: ManualConfig) -> list[tuple[str, float | None]]:
    candidates = config.candidates
    if run.fallback:
        metric = dashboard_metric(run.dashboard, candidates)
        scores = {
            service: round(values[metric], 9) + 0.0
            for service, values in run.dashboard.items()
            if service in candidates.order and values[metric] is not None
        }
        order = sorted(
            candidates.order,
            key=lambda s: (s not in scores, -scores.get(s, 0.0), candidates.position(s)),
        )
        return [(service, scores.get(service)) for service in order]
    scored = {service: float(run.votes.get(service, 0)) for service in run.touched | set(run.votes)}
    order = sorted(
        candidates.order,
        key=lambda s: (s not in scored, -scored.get(s, 0.0), candidates.position(s)),
    )
    return [(service, scored.get(service)) for service in order]


def to_result(
    run: ManualRun,
    record: IncidentRecord,
    config: ManualConfig,
    created_at: str,
    telemetry: dict[str, Any] | None = None,
) -> dict[str, Any]:
    counts = Counter(step["kind"] for step in run.steps)
    ranked = ranking(run, config)
    # Metric không dùng được, không phiếu nào và dashboard không có dữ liệu: không có căn cứ xếp
    # hạng; thứ tự còn lại chỉ là tie-break, nên trả insufficient_evidence (mục 18.1, 18.5).
    # Artifact đầy đủ giữ hành vi cũ (ranked theo tie-break) dù dashboard rỗng.
    insufficient = (
        "metrics" in run.unavailable and run.fallback and all(score is None for _, score in ranked)
    )
    if insufficient:
        ranked = []
    return {
        "rca_result_schema_version": SCHEMA_VERSION,
        "incident_id": run.incident.incident_id,
        "run_id": record.run_id,
        "created_at": created_at,
        "window": {"start": _iso(run.window_start), "end": _iso(run.incident.detected_at)},
        "telemetry_quality": None,
        "verdict": "insufficient_evidence" if insufficient else "ranked",
        "model": {
            "name": NAME,
            "version": "1",
            "graph_ref": None,
            "config_ref": config.config_ref(),
            "parameters": config.parameters(),
            "lineage": config.lineage(),
            "inputs": {"incident_record_sha256": record.sha256, "telemetry": telemetry},
        },
        "symptom": dict(run.incident.symptom),
        "ranking": [
            {
                "rank": position + 1,
                "candidate": {"service": service, "component": None, "dependency_identity": None},
                "score": score,
                "mechanism": None,
                "propagation_path": [],
                "evidence": run.evidence.get(service, [])[:3],
            }
            for position, (service, score) in enumerate(ranked)
        ],
        "operation_log": {
            "artifact_counting": config.counting_version,
            "N_trace": counts.get(TRACE, 0),
            "N_metric_query": counts.get(METRIC_QUERY, 0),
            "N_log_query": counts.get(LOG_QUERY, 0),
            "fallback_dashboard": run.fallback,
            "fallback_metric": dashboard_metric(run.dashboard, config.candidates)
            if run.fallback
            else None,
            "votes": dict(sorted(run.votes.items())),
            "steps": run.steps,
        },
    }


def telemetry_lineage(telemetry_dir: Path, run_id: str) -> tuple[dict[str, Any], datetime | None]:
    """Kiểm telemetry cùng run với incident; trả lineage (sha256 manifest và từng file) và
    `time_start` của artifact."""
    path = telemetry_dir / "manifest.json"
    if not path.is_file():
        raise BaselineError(f"Thiếu {path}")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest.get("run_id") != run_id:
        raise BaselineError(
            f"Telemetry của {manifest.get('run_id')}, incident của {run_id}: khác run"
        )
    files = {
        name: entry.get("sha256")
        for name, entry in sorted((manifest.get("files") or {}).items())
        if isinstance(entry, dict)
    }
    time_start = manifest.get("time_start")
    unavailable = unavailable_modalities(telemetry_dir)
    return (
        {
            "run_id": run_id,
            "manifest_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "files_sha256": files,
            # rca_coverage (protocol mục 8.2): chỉ có khi thiếu modality, artifact đầy đủ không đổi.
            **({"unavailable_modalities": unavailable} if unavailable else {}),
        },
        datetime.fromisoformat(time_start.replace("Z", "+00:00")) if time_start else None,
    )
