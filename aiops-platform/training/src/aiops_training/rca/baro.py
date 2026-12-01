"""BARO (Pham, Ha, Zhang, FSE 2024, arXiv 2405.09330) qua mã của RCAEval (evaluation-protocol-v1 mục
15.2.1; mã: `RCAEval.e2e.baro.baro`, RCAEval 1.12.3, MIT).

BARO của RCAEval nhận một ma trận chuỗi thời gian (cột `time` + mỗi metric một cột) và thời điểm
chia `inject_time`: mỗi metric được chuẩn hóa bằng median/IQR (`RobustScaler`) của đoạn trước, điểm
của metric là z lớn nhất ở đoạn sau; điểm service là điểm lớn nhất trong các metric của service.
Module này chỉ là **adapter**, không sửa thuật toán:

1. `export_matrix` dựng ma trận từ `metrics.parquet` của export (lưới 5 s của export): mỗi
   candidate có `cpu` (tốc độ tăng `process_cpu_time_seconds_total`), `mem`, `workload`, `error`,
   `latency-90` (p90 từ hiệu bucket); cạnh dependency quy về bên gọi; gauge hàng đợi quy về worker
   tiêu thụ. Dùng lại đúng hàm của feature pipeline (`load_metric_index`, `increase`,
   `histogram_quantile`, lọc nhiễu `noise.v1`), không viết lại luật counter/histogram.
2. `prepare_frame` làm đúng các bước tiền xử lý của `main.py` RCAEval (bỏ `_latency-50`, inf → NaN,
   `ffill`, `fillna(0)`, cắt đoạn trước/sau `inject_time`, đổi `_latency-90` → `_latency`).
3. `run_baro` gọi `baro()` của RCAEval; `ranking` lấy điểm lớn nhất theo service.

`inject_time` là `estimated_start_time` của incident do detector khai báo (không dùng thời điểm bắt
đầu fault). Đoạn sau chỉ lấy dữ liệu có trước `detected_at` (baseline bắt đầu phân tích ở
`detected_at`, protocol mục 15.4). Chỗ khác bản gốc ghi ở `configs/baro-v1.json`.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from ..features.pipeline import (
    AVAILABLE_AFTER_S,
    HEARTBEAT,
    QUEUE_METRICS,
    FeatureConfig,
    NoiseFilter,
    SeriesData,
    _bucket_increase,
    _select,
    _sum_increase,
    histogram_quantile,
    last_value,
    load_metric_index,
)
from ..graph.config import TRAINING_ROOT
from ..telemetry.window import parse_utc
from .baselines import BaselineError, Incident, IncidentRecord, _iso, coerce_overrides
from .candidates import load_candidate_set
from .schema import SCHEMA_VERSION, CandidateSet
from .simplerca import prior_incidents

DEFAULT_BARO_CONFIG = TRAINING_ROOT / "configs" / "baro-v1.json"
NAME = "baro"
#: Đối số `dataset` của `baro()`: mọi giá trị khác None (trừ `causalrca-sock-shop`) cho cùng tiền xử
#: lý (`drop_constant(drop_time(...))` rồi `convert_mem_mb`); None thì cột `time` không bị bỏ.
TESTBED_DATASET = "aiops-testbed"


class BaroUnavailable(BaselineError):
    """RCAEval chưa được cài (nhóm dependency `baro`)."""


@dataclass(frozen=True)
class BaroConfig:
    version: str
    sha256: str
    candidates: CandidateSet
    candidates_sha256: str
    pre_seconds: float
    post_seconds: float
    min_pre_seconds: float
    step_seconds: float
    rcaeval_version: str
    evidence_per_candidate: int = 3
    noise_filter_version: str = "noise.v1"

    def parameters(self) -> dict[str, Any]:
        return {
            "pre_seconds": self.pre_seconds,
            "post_seconds": self.post_seconds,
            "min_pre_seconds": self.min_pre_seconds,
            "step_seconds": self.step_seconds,
            "dk_select_useful": False,
            "warmup_seconds": FeatureConfig().warmup_s,
            "exclude_prior_incidents": True,
            "rcaeval_version": self.rcaeval_version,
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

    def with_overrides(self, **overrides: Any) -> BaroConfig:
        values = coerce_overrides(self, overrides)
        updated = BaroConfig(**{**self.__dict__, **values})
        updated.validate()
        return updated

    def validate(self) -> None:
        if self.step_seconds <= 0:
            raise BaselineError("step_seconds phải > 0")
        if not 0 < self.min_pre_seconds <= self.pre_seconds:
            raise BaselineError("0 < min_pre_seconds <= pre_seconds")
        if self.post_seconds <= 0:
            raise BaselineError("post_seconds phải > 0")
        if self.evidence_per_candidate < 0:
            raise BaselineError("evidence_per_candidate phải >= 0")


def load_baro_config(path: Path = DEFAULT_BARO_CONFIG) -> BaroConfig:
    raw = path.read_bytes()
    data = json.loads(raw)
    candidates, candidates_sha = load_candidate_set(TRAINING_ROOT / data["candidates_config"])
    params = data["parameters"]
    config = BaroConfig(
        version=data["rca_config_version"],
        sha256=hashlib.sha256(raw).hexdigest(),
        candidates=candidates,
        candidates_sha256=candidates_sha,
        pre_seconds=float(params["pre_seconds"]),
        post_seconds=float(params["post_seconds"]),
        min_pre_seconds=float(params["min_pre_seconds"]),
        step_seconds=float(params["step_seconds"]),
        rcaeval_version=data["implementation"]["version"],
        evidence_per_candidate=int(params.get("evidence_per_candidate", 3)),
        noise_filter_version=data["inputs"]["noise_filter_version"],
    )
    if config.noise_filter_version != NoiseFilter().version:
        raise BaselineError(
            f"{path}: noise_filter_version {config.noise_filter_version}, feature pipeline có "
            f"{NoiseFilter().version}"
        )
    config.validate()
    return config


def require_rcaeval() -> None:
    """Báo lỗi rõ ngay đầu lệnh khi chưa cài nhóm dependency `baro` (pandas, RCAEval)."""
    try:
        import pandas  # noqa: F401
        from RCAEval.e2e.baro import baro  # noqa: F401
    except ImportError as error:
        raise BaroUnavailable(
            f"Chưa cài nhóm dependency baro ({error}): chạy `uv sync --group baro` trong "
            "aiops-platform/training"
        ) from error


# --- Ma trận metric -------------------------------------------------------------------------------


@dataclass
class MetricMatrix:
    """Lưới thời gian (giây unix, tăng dần) và các cột theo thứ tự; giá trị thiếu là None."""

    times: list[float]
    columns: dict[str, list[float | None]] = field(default_factory=dict)


def column_service(column: str) -> str:
    """Service của cột `<service>_<chỉ số>`: phần trước dấu `_` như `to_service` của RCAEval (không
    gộp đuôi `-db`; candidate của testbed không có đuôi này)."""
    return column.split("_", 1)[0]


def _grid(index: dict[str, Any], end: float | None, step: float) -> list[float]:
    """Hợp các mốc mẫu; phải là lưới đều đúng `step` (export dùng một `query_range` step cho mọi
    metric), không thì nhãn `(t − step, t]` sai nên báo lỗi."""
    times: set[float] = set()
    for groups in index.values():
        for items in groups.values():
            for item in items:
                times.update(item.times)
    grid = sorted(t for t in times if end is None or t <= end)
    gaps = {round(b - a, 6) for a, b in zip(grid, grid[1:], strict=False)}
    if gaps - {round(step, 6)}:
        raise BaselineError(
            f"Mốc metric không đều {step} s (khoảng cách {sorted(gaps)[:5]}): kiểm step của export"
        )
    return grid


def _per_step(
    grid: list[float], step: float, value: Callable[[float, float], float | None]
) -> list[float | None]:
    """Giá trị tại mốc `t` tính trên mẫu trong `[t, t + step)`: với counter là hiệu giữa mẫu ở `t`
    và mẫu trước nó, tức khoảng `(t − step, t]` đã kết thúc ở `t` (không dùng dữ liệu sau `t`)."""
    return [value(t, t + step) for t in grid]


def _rate(items: list[SeriesData], step: float) -> Callable[[float, float], float | None]:
    if not items:
        return lambda start, end: None
    return lambda start, end: _sum_increase(items, start, end) / step


def _quantile(items: list[SeriesData], q: float) -> Callable[[float, float], float | None]:
    return lambda start, end: histogram_quantile(q, _bucket_increase(items, start, end))


def _gauge(
    items: list[SeriesData], combine: Callable[[list[float]], float]
) -> Callable[[float, float], float | None]:
    def value(start: float, end: float) -> float | None:
        found = [last_value(item.times, item.values, start, end) for item in items]
        present = [v for v in found if v is not None]
        return combine(present) if present else None

    return value


def export_matrix(
    artifact_dir: Path,
    candidates: CandidateSet,
    step_seconds: float = 5.0,
    noise: NoiseFilter | None = None,
    end: float | None = None,
) -> MetricMatrix:
    """Ma trận metric theo service của một run (module docstring, bước 1).

    Bộ lọc nhiễu và quy tắc counter/histogram/gauge là của feature pipeline; bộ nhớ là max theo
    instance như `memory_usage`, gauge hàng đợi cộng theo series như `queue_windows`. Chỉ candidate
    có cột; runtime không phải candidate (`gateway`) bị bỏ vì không vào ranking.
    """
    manifest = json.loads((artifact_dir / "manifest.json").read_text(encoding="utf-8"))
    time_start = parse_utc(manifest["time_start"]).timestamp()
    index = load_metric_index(artifact_dir, time_start, step_s=step_seconds, noise=noise)
    grid = _grid(index, end, step_seconds)
    matrix = MetricMatrix(times=grid)
    step = step_seconds

    def add(name: str, value: Callable[[float, float], float | None]) -> None:
        series = _per_step(grid, step, value)
        if any(v is not None for v in series):
            matrix.columns[name] = series

    for service in candidates.order:
        add(f"{service}_cpu", _rate(_select(index, HEARTBEAT, service), step))
        add(f"{service}_mem", _gauge(_select(index, "process_memory_usage_bytes", service), max))
        add(
            f"{service}_workload",
            _rate(_select(index, "http_server_request_count_total", service), step),
        )
        add(
            f"{service}_error",
            _rate(_select(index, "http_server_request_error_count_total", service), step),
        )
        add(
            f"{service}_latency-90",
            _quantile(_select(index, "http_server_request_duration_seconds_bucket", service), 0.9),
        )
        identities = sorted(
            {
                identity
                for metric in (
                    "lms_dependency_request_count_total",
                    "lms_dependency_error_count_total",
                )
                for (caller, identity) in index.get(metric, {})
                if caller == service and identity
            }
        )
        for identity in identities:
            add(
                f"{service}_dep-workload@{identity}",
                _rate(
                    _select(index, "lms_dependency_request_count_total", service, identity), step
                ),
            )
            add(
                f"{service}_dep-error@{identity}",
                _rate(_select(index, "lms_dependency_error_count_total", service, identity), step),
            )
            add(
                f"{service}_dep-latency-90@{identity}",
                _quantile(
                    _select(index, "lms_dependency_duration_seconds_bucket", service, identity), 0.9
                ),
            )
        queues = sorted(
            {
                queue
                for metric in QUEUE_METRICS
                for (consumer, queue) in index.get(metric, {})
                if consumer == service and queue
            }
        )
        for queue in queues:
            for metric, column in QUEUE_METRICS.items():
                add(
                    f"{service}_queue-{column.replace('_', '-')}@{queue}",
                    _gauge(_select(index, metric, service, queue), sum),
                )
    return matrix


def passthrough_matrix(artifact_dir: Path) -> MetricMatrix:
    """Ma trận từ `metrics.parquet` mà mỗi dòng đã là một giá trị gauge (dùng cho case RE2 đã chuyển
    sang định dạng export): cột `<service_name>_<metric_name>` theo thứ tự xuất hiện đầu tiên."""
    import numpy as np

    table = pq.read_table(
        artifact_dir / "metrics.parquet",
        columns=["timestamp", "metric_name", "service_name", "value"],
    )
    moments = table.column("timestamp").cast(pa.int64()).to_numpy()
    keys = pc.binary_join_element_wise(
        table.column("service_name"), table.column("metric_name"), "_"
    )
    # dictionary_encode giữ thứ tự xuất hiện đầu tiên của khóa.
    encoded = pc.dictionary_encode(keys).combine_chunks()
    rows = encoded.indices.to_numpy()
    grid = np.unique(moments)
    data = np.full((len(encoded.dictionary), len(grid)), np.nan)
    positions = np.searchsorted(grid, moments)
    if len(np.unique(rows.astype(np.int64) * len(grid) + positions)) != len(rows):
        raise BaselineError(f"{artifact_dir}: trùng (cột, thời điểm) trong metrics.parquet")
    # Null (ô rỗng) thành NaN rồi None.
    data[rows, positions] = table.column("value").to_numpy(zero_copy_only=False).astype(float)
    matrix = MetricMatrix(times=(grid / 1e9).tolist())
    for name, series in zip(encoded.dictionary.to_pylist(), data, strict=True):
        matrix.columns[name] = [None if math.isnan(v) else v for v in series.tolist()]
    return matrix


# --- Tiền xử lý như main.py của RCAEval -------------------------------------------------------


@dataclass(frozen=True)
class FrameWindow:
    inject_time: float
    pre_start: float
    post_end: float
    pre_rows: int
    post_rows: int
    #: Đoạn trước ngắn hơn `pre_seconds` (đầu run hoặc warmup).
    truncated: bool
    #: Khoảng của incident trước đã bỏ khỏi đoạn trước.
    excluded: tuple[tuple[float, float], ...] = ()


def prepare_frame(
    matrix: MetricMatrix,
    inject_time: float,
    pre_seconds: float,
    post_seconds: float,
    floor: float | None = None,
    cap: float | None = None,
    exclude: tuple[tuple[float, float], ...] = (),
) -> tuple[Any, FrameWindow]:
    """DataFrame cho `baro()`, làm đúng các bước của `process()` trong `main.py` RCAEval 1.12.3:

    bỏ cột `_latency-50`; inf → NaN; `ffill` rồi `fillna(0)` trên cả chuỗi (chỉ lan giá trị quá khứ
    về sau); đoạn trước = `pre_seconds` cuối trước `inject_time`, đoạn sau = `post_seconds` đầu từ
    `inject_time`; đổi `_latency-90` → `_latency`. `main.py` cắt theo **số dòng** với dữ liệu 1 giây
    (`length × 60 // 2` dòng mỗi phía); ở đây cắt theo **thời gian** (bằng nhau khi lưới đều 1 s).
    `floor` (hết warmup) chặn đầu đoạn trước; `cap` (mốc dữ liệu có ở `detected_at`) chặn cuối đoạn
    sau; dòng của đoạn trước nằm trong `exclude` (khoảng `[đầu, cuối]` của incident trước) bị bỏ.
    """
    import numpy as np
    import pandas as pd

    data = pd.DataFrame(
        {
            "time": matrix.times,
            **{
                name: [math.nan if v is None else v for v in values]
                for name, values in matrix.columns.items()
            },
        }
    )
    data = data.loc[:, ~data.columns.str.endswith("_latency-50")]
    data = data.replace([np.inf, -np.inf], np.nan)
    data = data.ffill()
    data = data.fillna(0)
    pre_start = inject_time - pre_seconds
    if floor is not None:
        pre_start = max(pre_start, floor)
    post_end = inject_time + post_seconds
    if cap is not None:
        post_end = min(post_end, cap)
    normal = data[(data["time"] < inject_time) & (data["time"] >= pre_start)]
    for low, high in exclude:
        normal = normal[(normal["time"] < low) | (normal["time"] > high)]
    anomal = data[(data["time"] >= inject_time) & (data["time"] < post_end)]
    frame = pd.concat([normal, anomal], ignore_index=True)
    frame = frame.rename(
        columns={
            c: c.replace("_latency-90", "_latency")
            for c in frame.columns
            if c.endswith("_latency-90")
        }
    )
    window = FrameWindow(
        inject_time=inject_time,
        pre_start=pre_start,
        post_end=post_end,
        pre_rows=len(normal),
        post_rows=len(anomal),
        truncated=inject_time - pre_start < pre_seconds,
        excluded=tuple(exclude),
    )
    return frame, window


def run_baro(frame: Any, inject_time: float, dataset: str = TESTBED_DATASET) -> dict[str, Any]:
    """Gọi `baro()` của RCAEval đúng như `main.py` (dk_select_useful=False, anomalies=None)."""
    try:
        from RCAEval.e2e.baro import baro
    except ImportError as error:
        raise BaroUnavailable(
            f"Chưa cài RCAEval ({error}): chạy `uv sync --group baro` trong aiops-platform/training"
        ) from error
    return baro(
        frame,
        inject_time,
        dataset=dataset,
        anomalies=None,
        dk_select_useful=False,
        sli=None,
        verbose=False,
    )


# --- Kết quả --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class BaroRun:
    incident: Incident
    window: FrameWindow
    #: Điểm từng metric theo thứ tự của `baro()` (z lớn nhất ở đoạn sau).
    metric_scores: dict[str, float]
    insufficient: bool
    reason: str | None = None


def ranking(
    metric_scores: dict[str, float], candidates: CandidateSet
) -> list[tuple[str, float | None]]:
    """Điểm service = điểm lớn nhất trong các metric của service; service không còn metric nào (mọi
    cột hằng bị `drop_constant` bỏ, hoặc không có metric) có điểm None và xếp cuối. Hòa theo thứ tự
    tie-break của candidate set (mục 18.1)."""
    best: dict[str, float] = {}
    for column, score in metric_scores.items():
        service = column_service(column)
        if service in best:
            best[service] = max(best[service], score)
        else:
            best[service] = score
    known = sorted(
        (s for s in candidates.order if s in best),
        key=lambda s: (-best[s], candidates.position(s)),
    )
    rest = [s for s in candidates.order if s not in known]
    return [(s, best[s]) for s in known] + [(s, None) for s in rest]


def unavailable_run(incident: Incident, reason: str) -> BaroRun:
    """Incident không chạy được BARO vì metric không dùng được: insufficient_evidence, đoạn trước và
    sau rỗng tại `estimated_start_time`."""
    inject = incident.estimated_start_time.timestamp()
    return BaroRun(incident, FrameWindow(inject, inject, inject, 0, 0, False), {}, True, reason)


def run_incident(
    incident: Incident,
    matrix: MetricMatrix,
    config: BaroConfig,
    time_start: datetime,
    others: tuple[Incident, ...] = (),
) -> BaroRun:
    """BARO trên một incident. `others`: incident cùng record; khoảng `[onset, resolved_at]` của
    incident phát hiện trước bị bỏ khỏi đoạn trước như đoạn tham chiếu của SimpleRCA."""
    inject = incident.estimated_start_time.timestamp()
    floor = (time_start + timedelta(seconds=FeatureConfig().warmup_s)).timestamp()
    # Mẫu metric có thời điểm t chỉ chắc có trong Prometheus sau t + độ trễ thu thập.
    cap = incident.detected_at.timestamp() - AVAILABLE_AFTER_S["metrics"]
    frame, window = prepare_frame(
        matrix,
        inject,
        config.pre_seconds,
        config.post_seconds,
        floor=floor,
        cap=cap + 1e-6,
        exclude=tuple(
            (low.timestamp(), high.timestamp()) for low, high in prior_incidents(incident, others)
        ),
    )
    # Đếm theo dòng thật (export có khoảng trống, incident trước bị bỏ), không theo thời gian.
    if window.pre_rows * config.step_seconds < config.min_pre_seconds:
        return BaroRun(incident, window, {}, True, "đoạn trước ngắn hơn min_pre_seconds")
    if window.post_rows == 0:
        return BaroRun(
            incident, window, {}, True, "không có dữ liệu sau inject_time trước detected_at"
        )
    out = run_baro(frame, inject)
    scores = dict(out["scores"])
    bad = sorted(column for column, score in scores.items() if not math.isfinite(score))
    if bad:
        raise BaselineError(f"{incident.incident_id}: baro() trả điểm không hữu hạn ở {bad[:5]}")
    if not any(column_service(column) in config.candidates.order for column in scores):
        # Mọi cột bị drop_constant bỏ: thứ tự chỉ còn là tie-break, không phải kết luận (mục 18.1).
        return BaroRun(incident, window, {}, True, "không còn metric nào sau drop_constant")
    return BaroRun(incident, window, scores, False)


def _evidence(service: str, columns: list[tuple[str, float]], run: BaroRun) -> list[dict[str, Any]]:
    window = {
        "start": _iso(datetime.fromtimestamp(run.window.inject_time, tz=UTC)),
        # Mốc cuối có dữ liệu ở đoạn sau (detected_at − độ trễ thu thập, hoặc inject + post).
        "end": _iso(datetime.fromtimestamp(math.floor(run.window.post_end), tz=UTC)),
    }
    items = []
    for column, score in columns:
        indicator = column.split("_", 1)[1]
        metric, _, entity = indicator.partition("@")
        items.append(
            {
                "kind": "metric",
                "service": service,
                "metric": metric,
                "labels": {"column": column, "entity": entity or service},
                "window": window,
                "summary": f"BARO: z = {score:.2f} (median/IQR của đoạn trước inject_time)",
            }
        )
    return items


def to_result(
    run: BaroRun,
    record: IncidentRecord,
    config: BaroConfig,
    created_at: str,
    inputs: dict[str, Any],
) -> dict[str, Any]:
    window = run.window
    base = {
        "rca_result_schema_version": SCHEMA_VERSION,
        "incident_id": run.incident.incident_id,
        "run_id": record.run_id,
        "created_at": created_at,
        "window": {
            "start": _iso(run.incident.estimated_start_time),
            "end": _iso(run.incident.detected_at),
        },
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
                "start": _iso(datetime.fromtimestamp(window.pre_start, tz=UTC)),
                "end": _iso(datetime.fromtimestamp(window.inject_time, tz=UTC)),
                "rows": window.pre_rows,
                "excluded": [
                    [
                        _iso(datetime.fromtimestamp(low, tz=UTC)),
                        _iso(datetime.fromtimestamp(high, tz=UTC)),
                    ]
                    for low, high in window.excluded
                ],
                "truncated": window.truncated,
            },
            "analysis_rows": window.post_rows,
        },
        "symptom": dict(run.incident.symptom),
    }
    if run.insufficient:
        base["model"]["insufficient_reason"] = run.reason
        return {**base, "verdict": "insufficient_evidence", "ranking": []}
    by_service: dict[str, list[tuple[str, float]]] = {}
    for column, score in run.metric_scores.items():
        by_service.setdefault(column_service(column), []).append((column, score))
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
                "evidence": _evidence(
                    service,
                    sorted(by_service.get(service, []), key=lambda item: -item[1])[
                        : config.evidence_per_candidate
                    ],
                    run,
                )
                if score is not None
                else [],
            }
            for position, (service, score) in enumerate(
                ranking(run.metric_scores, config.candidates)
            )
        ],
    }
