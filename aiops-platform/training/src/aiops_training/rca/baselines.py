"""Baseline RCA nội bộ (blueprint mục 12.6) và baseline ngưỡng tĩnh (protocol mục 15.2).

Bốn baseline cùng đầu vào: incident record và bảng điểm bất thường (`anomalies-<detector>.parquet`)
của detector nuôi RCA, cùng candidate set `service-candidates.v1`; xuất `RcaIncidentResult` v0 đủ
10 candidate.

- **Max anomaly:** điểm lớn nhất của candidate trong cửa sổ phân tích.
- **Earliest anomaly:** `detected_at − window_start` của cửa sổ vượt ngưỡng sớm nhất.
- **Graph-aware simple:** Max anomaly + `propagation_weight × P(s)`, P lan truyền trên cạnh sync của
  dependency graph (blueprint mục 12.5 bỏ thành phần thời gian). `propagation_weight = 0` cho đúng
  ranking của Max anomaly.
- **Ngưỡng tĩnh:** số khóa tín hiệu khác nhau vượt ngưỡng tĩnh (`anomalies-static`).

Luật chung (config `rca-baselines.v1`): cửa sổ `[estimated_start_time − lookback, detected_at]`;
`gateway` không là candidate, tín hiệu cạnh của nó quy về candidate theo owner-map; cửa sổ
`telemetry_silent` là điểm vô cực; candidate không có điểm thì score null, xếp sau theo tie-break.
Không đọc ground truth (evaluation-protocol-v1 mục 3.3).
"""

from __future__ import annotations

import hashlib
import json
import math
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq

from ..anomaly.signals import SIGNALS
from ..graph.build import build_graph, write_graph
from ..graph.config import TRAINING_ROOT, GraphConfig, load_graph_config
from ..graph.ownership import OwnerMap, load_owner_map
from ..telemetry.availability import unavailable_modalities
from ..telemetry.window import parse_utc
from .candidates import load_candidate_set
from .schema import SCHEMA_VERSION, CandidateSet

DEFAULT_RCA_BASELINES_CONFIG = TRAINING_ROOT / "configs" / "rca-baselines-v1.json"
MAX_ANOMALY = "max-anomaly"
EARLIEST_ANOMALY = "earliest-anomaly"
GRAPH_AWARE = "graph-aware-simple"
STATIC_THRESHOLD = "static-threshold"
BASELINES = (MAX_ANOMALY, EARLIEST_ANOMALY, GRAPH_AWARE, STATIC_THRESHOLD)
SILENT_KEY_PREFIX = "telemetry_silent@"
_MODALITY = {signal.name: signal.modality for signal in SIGNALS}


class BaselineError(ValueError):
    pass


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def coerce_overrides(current: Any, overrides: dict[str, Any]) -> dict[str, Any]:
    """Bỏ override None và ép về kiểu của field hiện có (float/int như `load_*`), để cùng giá trị
    cho cùng `model.parameters` và `config_ref` dù truyền 600 (JSON) hay 600.0 (CLI)."""
    values = {}
    for key, value in overrides.items():
        if value is None:
            continue
        existing = getattr(current, key)
        if isinstance(existing, bool) or not isinstance(existing, int | float):
            values[key] = value
        elif isinstance(existing, int) and float(value) != int(value):
            raise BaselineError(f"{key} phải là số nguyên, nhận {value}")
        else:
            values[key] = type(existing)(value)
    return values


def _iso(moment: datetime) -> str:
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class BaselineConfig:
    version: str
    sha256: str
    lookback_seconds: float
    candidates: CandidateSet
    owner_map: OwnerMap
    graph_config: GraphConfig
    baselines: dict[str, dict[str, Any]]
    evidence_per_candidate: int
    candidates_sha256: str = ""

    def parameters(self, name: str) -> dict[str, Any]:
        """Tham số hiệu lực của baseline (vào `model.parameters` và `config_ref`)."""
        params: dict[str, Any] = {"lookback_seconds": self.lookback_seconds}
        if name == GRAPH_AWARE:
            entry = self.baselines[GRAPH_AWARE]
            params.update(
                {
                    "edge_types": list(entry["edge_types"]),
                    "max_path_length": int(entry["max_path_length"]),
                    "propagation_weight": float(entry["propagation_weight"]),
                    "graph_window_seconds": float(entry["graph_window_seconds"]),
                }
            )
        return params

    def lineage(self) -> dict[str, str]:
        """sha256 các config quyết định kết quả: luật baseline, owner-map, candidate set, graph."""
        return {
            "rca_config_sha256": self.sha256,
            "owner_map_version": self.owner_map.version,
            "owner_map_sha256": self.owner_map.sha256,
            "candidate_set_version": self.candidates.version,
            "candidates_sha256": self.candidates_sha256,
            "graph_config_version": self.graph_config.version,
            "graph_config_sha256": self.graph_config.sha256,
        }

    def config_ref(self, name: str) -> str:
        """`<rca_config_version>#<baseline>:<sha>`; sha băm tham số hiệu lực và lineage config, nên
        đổi owner-map, luật hay tham số mà không bump version vẫn ra config_ref khác."""
        encoded = json.dumps(
            {"parameters": self.parameters(name), "lineage": self.lineage()}, sort_keys=True
        ).encode()
        return f"{self.version}#{name}:{hashlib.sha256(encoded).hexdigest()[:12]}"

    def with_overrides(self, **overrides: Any) -> BaselineConfig:
        """Ghi đè tham số còn mở (task-07 khai báo không gian, task-08 chọn trên validation)."""
        lookback = overrides.pop("lookback_seconds", None)
        baselines = json.loads(json.dumps(self.baselines))
        for key, value in overrides.items():
            if value is not None:
                baselines[GRAPH_AWARE][key] = value
        updated = BaselineConfig(
            version=self.version,
            sha256=self.sha256,
            lookback_seconds=self.lookback_seconds if lookback is None else float(lookback),
            candidates=self.candidates,
            owner_map=self.owner_map,
            graph_config=self.graph_config,
            baselines=baselines,
            evidence_per_candidate=self.evidence_per_candidate,
            candidates_sha256=self.candidates_sha256,
        )
        updated.validate()
        return updated

    def validate(self) -> None:
        params = self.parameters(GRAPH_AWARE)
        if self.lookback_seconds < 0:
            raise BaselineError("lookback_seconds phải >= 0")
        if params["max_path_length"] < 1:
            raise BaselineError("max_path_length phải >= 1")
        if params["propagation_weight"] < 0:
            raise BaselineError("propagation_weight phải >= 0")
        if params["graph_window_seconds"] <= 0:
            raise BaselineError("graph_window_seconds phải > 0")


def load_baseline_config(path: Path = DEFAULT_RCA_BASELINES_CONFIG) -> BaselineConfig:
    raw = path.read_bytes()
    data = json.loads(raw)
    candidates, candidates_sha = load_candidate_set(TRAINING_ROOT / data["candidates_config"])
    if set(data["baselines"]) != set(BASELINES):
        raise BaselineError(f"{path}: baselines phải là {list(BASELINES)}")
    if data["baselines"][GRAPH_AWARE]["edge_types"] != ["sync"]:
        raise BaselineError(f"{path}: Graph-aware simple chỉ dùng cạnh sync (blueprint mục 12.6)")
    config = BaselineConfig(
        version=data["rca_config_version"],
        sha256=hashlib.sha256(raw).hexdigest(),
        lookback_seconds=float(data["window"]["lookback_seconds"]),
        candidates=candidates,
        owner_map=load_owner_map(TRAINING_ROOT / data["owner_map"]),
        graph_config=load_graph_config(TRAINING_ROOT / data["graph_config"]),
        baselines=data["baselines"],
        evidence_per_candidate=int(data["evidence"]["per_candidate"]),
        candidates_sha256=candidates_sha,
    )
    config.validate()
    return config


# --- Đầu vào ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class AnomalyRow:
    service: str
    window_start: datetime
    window_end: datetime
    score: float | None
    flagged: bool
    silent: bool
    warmup: bool
    top_signal: str | None
    top_entity: str | None
    top_key: str | None
    evidence_keys: tuple[str, ...]


@dataclass(frozen=True)
class Anomalies:
    path: Path
    sha256: str
    detector: str
    run_id: str
    rows: tuple[AnomalyRow, ...]


def load_anomalies(path: Path) -> Anomalies:
    table = pq.read_table(
        path,
        columns=[
            "run_id",
            "detector",
            "service_name",
            "window_start",
            "window_end",
            "score",
            "flagged",
            "reason",
            "telemetry_silent",
            "warmup",
            "top_signal",
            "top_entity",
            "top_key",
            "evidence_keys",
        ],
    ).to_pylist()
    detectors = {row["detector"] for row in table}
    runs = {row["run_id"] for row in table}
    if len(detectors) != 1 or len(runs) != 1:
        raise BaselineError(f"{path}: bảng anomalies phải của đúng một run và một detector")
    rows = tuple(
        AnomalyRow(
            service=row["service_name"],
            window_start=row["window_start"].astimezone(UTC),
            window_end=row["window_end"].astimezone(UTC),
            score=None if row["score"] is None or math.isnan(row["score"]) else float(row["score"]),
            flagged=bool(row["flagged"]),
            silent=bool(row["telemetry_silent"]) or row["reason"] == "telemetry_silent",
            warmup=bool(row["warmup"]),
            top_signal=row["top_signal"],
            top_entity=row["top_entity"],
            top_key=row["top_key"],
            evidence_keys=tuple(row["evidence_keys"] or ()),
        )
        for row in table
    )
    return Anomalies(
        path=path, sha256=_sha256(path), detector=detectors.pop(), run_id=runs.pop(), rows=rows
    )


@dataclass(frozen=True)
class Incident:
    incident_id: str
    detected_at: datetime
    #: Onset ước lượng chỉ từ episode đã mở tới `detected_at` (xem `causal_start`).
    estimated_start_time: datetime
    symptom: dict[str, Any]
    #: `resolved_at` của incident record (có thể sau `detected_at` của incident khác).
    resolved_at: datetime | None = None


@dataclass(frozen=True)
class IncidentRecord:
    path: Path
    sha256: str
    run_id: str
    detector: str
    generated_at: str | None
    anomalies_sha256: str | None
    window_seconds: float | None
    incidents: tuple[Incident, ...]


def load_incident_record(path: Path) -> IncidentRecord:
    data = json.loads(path.read_text(encoding="utf-8"))
    return IncidentRecord(
        path=path,
        sha256=_sha256(path),
        run_id=data["run_id"],
        detector=data["detector"],
        generated_at=data.get("generated_at"),
        anomalies_sha256=(data.get("lineage") or {}).get("anomalies_sha256"),
        window_seconds=data.get("window_seconds"),
        incidents=tuple(causal_incident(item) for item in data["incidents"]),
    )


def causal_incident(item: dict[str, Any]) -> Incident:
    """Incident nhìn từ thời điểm `detected_at`.

    `estimated_start_time` và `first_symptom` của incident record tính trên cả nhóm episode, kể cả
    episode mở sau `detected_at` (cửa sổ tương quan). Baseline chỉ được dùng thông tin có tới
    `detected_at`, nên onset và triệu chứng đầu lấy từ episode có `opened_at <= detected_at`; không
    có episode (record cũ) thì dùng trường của incident.
    """
    detected = parse_utc(item["detected_at"])
    episodes = [
        episode
        for episode in item.get("episodes") or []
        if parse_utc(episode["opened_at"]) <= detected
    ]
    if episodes:
        first = min(
            episodes,
            key=lambda episode: (parse_utc(episode["estimated_start_time"]), episode["service"]),
        )
        start = parse_utc(first["estimated_start_time"])
        signal = (first.get("evidence_key") or "").split("@", 1)[0] or None
        symptom = {"service": first["service"], "signal": signal, "first_seen": _iso(start)}
    else:
        start = parse_utc(item["estimated_start_time"])
        first_symptom = item.get("first_symptom") or {}
        symptom = {
            "service": first_symptom.get("service"),
            "signal": first_symptom.get("signal"),
            "first_seen": first_symptom.get("window_start"),
        }
    return Incident(
        incident_id=item["incident_id"],
        detected_at=detected,
        estimated_start_time=start,
        symptom=symptom,
        resolved_at=parse_utc(item["resolved_at"]) if item.get("resolved_at") else None,
    )


# --- Quy tín hiệu về candidate ---------------------------------------------------------------


def _split_key(key: str | None) -> tuple[str | None, str | None]:
    if not key or "@" not in key:
        return None, None
    signal, entity = key.split("@", 1)
    return signal, entity


def gateway_candidate(key: str | None, owner_map: OwnerMap) -> str | None:
    """Candidate phía sau của một khóa tín hiệu cạnh ở `gateway` (`edge.*@gateway|<identity>`)."""
    signal, entity = _split_key(key)
    if signal is None or not signal.startswith("edge.") or "|" not in (entity or ""):
        return None
    caller, identity = entity.split("|", 1)
    if caller != "gateway":
        return None
    return owner_map.candidate(identity, "gateway")


def attribute(row: AnomalyRow, config: BaselineConfig) -> str | None:
    """Candidate nhận điểm của một cửa sổ: chính service, hoặc candidate phía sau của `gateway`
    theo `top_key`; None khi không quy được."""
    if row.service in config.candidates.order:
        return row.service
    if row.service == "gateway":
        return gateway_candidate(row.top_key, config.owner_map)
    return None


def static_candidates(row: AnomalyRow, config: BaselineConfig) -> dict[str, set[str]]:
    """Candidate → khóa vượt ngưỡng của một cửa sổ (mọi `evidence_keys`; gateway quy theo khóa)."""
    found: dict[str, set[str]] = defaultdict(set)
    if not row.flagged:
        return found
    for key in row.evidence_keys:
        if row.service in config.candidates.order:
            found[row.service].add(key)
        elif row.service == "gateway":
            candidate = gateway_candidate(key, config.owner_map)
            if candidate is not None:
                found[candidate].add(key)
    return found


def window_rows(
    anomalies: Anomalies, incident: Incident, lookback_seconds: float
) -> tuple[datetime, list[AnomalyRow]]:
    start = incident.estimated_start_time - timedelta(seconds=lookback_seconds)
    rows = [
        row
        for row in anomalies.rows
        if not row.warmup and row.window_start >= start and row.window_end <= incident.detected_at
    ]
    return start, sorted(rows, key=lambda row: (row.window_start, row.service))


def _row_value(row: AnomalyRow) -> float | None:
    return math.inf if row.silent else row.score


# --- Điểm của từng baseline ------------------------------------------------------------------


def max_anomaly_scores(rows: list[AnomalyRow], config: BaselineConfig) -> dict[str, float]:
    scores: dict[str, float] = {}
    for row in rows:
        candidate = attribute(row, config)
        value = _row_value(row)
        if candidate is None or value is None:
            continue
        scores[candidate] = max(scores.get(candidate, -math.inf), value)
    return scores


def earliest_anomaly_scores(
    rows: list[AnomalyRow], config: BaselineConfig, detected_at: datetime
) -> dict[str, float]:
    earliest: dict[str, datetime] = {}
    for row in rows:
        candidate = attribute(row, config)
        if candidate is None or not row.flagged:
            continue
        if candidate not in earliest or row.window_start < earliest[candidate]:
            earliest[candidate] = row.window_start
    return {
        candidate: (detected_at - moment).total_seconds() for candidate, moment in earliest.items()
    }


def static_threshold_scores(rows: list[AnomalyRow], config: BaselineConfig) -> dict[str, float]:
    """Số khóa tín hiệu khác nhau vượt ngưỡng; mọi candidate có điểm (0 khi không vượt)."""
    keys: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        for candidate, found in static_candidates(row, config).items():
            keys[candidate] |= found
    return {candidate: float(len(keys.get(candidate, ()))) for candidate in config.candidates.order}


@dataclass
class Propagation:
    scores: dict[str, float] = field(default_factory=dict)
    #: Đường đóng góp lớn nhất của mỗi candidate, theo chiều lan của lỗi: từ candidate s (callee,
    #: nguồn) tới triệu chứng u (caller), như `propagation_path` của catalogue mục 5.2.
    best_path: dict[str, list[str]] = field(default_factory=dict)


def propagate(
    edges: list[tuple[str, str, float]],
    node_scores: dict[str, float],
    affected: set[str],
    targets: tuple[str, ...],
    max_path_length: int,
) -> Propagation:
    """P(s) = Σ_u Σ_{đường đơn u → … → s, 1..L cạnh} (Π trọng số cạnh) × a(u), u ∈ `affected`.

    Đi ngược cạnh từ s, không lặp node (graph có vòng vẫn dừng, không đếm một đường hai lần).
    a(u) vô cực (u im lặng) đóng góp điểm hữu hạn lớn nhất của các node.
    """
    incoming: dict[str, list[tuple[str, float]]] = defaultdict(list)
    for source, target, weight in sorted(edges):
        incoming[target].append((source, weight))
    finite = [value for value in node_scores.values() if math.isfinite(value)]
    silent_value = max(finite) if finite else 0.0

    def value(node: str) -> float:
        score = node_scores.get(node, 0.0)
        return score if math.isfinite(score) else silent_value

    result = Propagation()
    for target in targets:
        total = 0.0
        best: tuple[float, list[str]] = (0.0, [])
        stack: list[tuple[str, float, list[str]]] = [(target, 1.0, [target])]
        while stack:
            node, product, path = stack.pop()
            for source, weight in incoming.get(node, []):
                if source in path:
                    continue
                weight_product = product * weight
                route = [source, *path]
                if source in affected:
                    contribution = weight_product * value(source)
                    total += contribution
                    if contribution > best[0]:
                        best = (contribution, route)
                if len(route) - 1 < max_path_length:
                    stack.append((source, weight_product, route))
        result.scores[target] = total
        if best[1]:
            result.best_path[target] = list(reversed(best[1]))
    return result


def node_scores(
    rows: list[AnomalyRow], config: BaselineConfig
) -> tuple[dict[str, float], set[str]]:
    """Điểm Max anomaly theo service thô (kể cả `gateway`) và tập service có cửa sổ vượt.

    Cửa sổ của `gateway` đã quy về candidate phía sau (qua `top_key` cạnh) đã nằm trong điểm của
    candidate đó, nên không lan truyền lại (tránh đếm một triệu chứng hai lần, blueprint mục 12.5).
    """
    scores: dict[str, float] = {}
    affected: set[str] = set()
    for row in rows:
        if row.service == "gateway" and attribute(row, config) is not None:
            continue
        value = _row_value(row)
        if value is not None:
            scores[row.service] = max(scores.get(row.service, -math.inf), value)
        if row.flagged:
            affected.add(row.service)
    return scores, affected


def graph_aware_scores(
    base: dict[str, float], propagation: Propagation, weight: float, targets: tuple[str, ...]
) -> dict[str, float]:
    scores: dict[str, float] = {}
    for target in targets:
        extra = weight * propagation.scores.get(target, 0.0)
        if target in base:
            scores[target] = base[target] + extra
        elif extra > 0:
            scores[target] = extra
    return scores


# --- Xếp hạng --------------------------------------------------------------------------------


def rank(scores: dict[str, float], candidates: CandidateSet) -> list[tuple[str, float | None]]:
    """Có điểm trước (giảm dần), hòa theo tie-break; không điểm sau, theo tie-break (mục 18.1–18.2).

    Điểm vô cực ghi ra bằng điểm hữu hạn lớn nhất + 1 (giữ thứ tự; JSON không có vô cực). Điểm làm
    tròn 9 chữ số **trước** khi sắp, để hai điểm chỉ khác nhau sau chữ số thứ 9 hòa theo tie-break
    đúng như giá trị ghi ra.
    """
    scores = {
        service: value if math.isinf(value) else round(value, 9) + 0.0
        for service, value in scores.items()
    }
    order = sorted(
        candidates.order,
        key=lambda service: (
            service not in scores,
            -scores.get(service, 0.0),
            candidates.position(service),
        ),
    )
    finite = [value for value in scores.values() if math.isfinite(value)]
    ceiling = (max(finite) if finite else 0.0) + 1.0
    return [
        (
            service,
            None
            if service not in scores
            else (ceiling if math.isinf(scores[service]) else scores[service]),
        )
        for service in order
    ]


# --- RcaIncidentResult -----------------------------------------------------------------------


def _evidence(
    name: str,
    rows: list[AnomalyRow],
    candidate: str,
    config: BaselineConfig,
    detector: str,
    artifact: str,
) -> list[dict[str, Any]]:
    """Cửa sổ vượt ngưỡng tạo ra điểm của candidate, theo đúng luật của từng baseline: Earliest
    lấy cửa sổ vượt sớm nhất; ngưỡng tĩnh lấy cửa sổ có khóa được đếm; còn lại lấy điểm cao nhất."""
    if name == STATIC_THRESHOLD:
        mine = [row for row in rows if candidate in static_candidates(row, config)]
    else:
        mine = [row for row in rows if row.flagged and attribute(row, config) == candidate]
    if name == EARLIEST_ANOMALY:
        mine.sort(key=lambda row: (row.window_start, row.service))
    else:
        mine.sort(
            key=lambda row: (
                -(math.inf if row.silent else (row.score if row.score is not None else -math.inf)),
                row.window_start,
                row.service,
            )
        )
    items = []
    for row in mine[: config.evidence_per_candidate]:
        signal = "telemetry_silent" if row.silent else row.top_signal
        items.append(
            {
                "kind": "metric",
                "service": row.service,
                "metric": signal,
                "labels": {
                    "entity": row.top_entity,
                    "modality": _MODALITY.get(signal or "", "metrics"),
                    "detector": detector,
                    "artifact": artifact,
                },
                "window": {"start": _iso(row.window_start), "end": _iso(row.window_end)},
                "summary": f"{signal} tại {row.top_entity or row.service}: điểm "
                + ("im lặng" if row.silent else f"{row.score:.4g}"),
            }
        )
    return items


def telemetry_quality(telemetry_dir: Path | None) -> dict[str, Any] | None:
    if telemetry_dir is None:
        return None
    path = telemetry_dir / "quality-report.json"
    if not path.is_file():
        return {"status": "missing", "report": None}
    report = json.loads(path.read_text(encoding="utf-8"))
    return {
        "status": report.get("overall_status"),
        "report": "quality-report.json",
        "sha256": _sha256(path),
    }


@dataclass
class BaselineRun:
    """Một lần chạy một baseline trên một incident."""

    name: str
    incident: Incident
    window_start: datetime
    ranking: list[tuple[str, float | None]]
    rows: list[AnomalyRow]
    graph_ref: str | None = None
    paths: dict[str, list[str]] = field(default_factory=dict)
    #: Modality thiếu làm baseline bỏ luật của nó (Graph-aware simple không có trace để dựng graph).
    unavailable_modalities: list[str] = field(default_factory=list)


def run_baseline(
    name: str,
    incident: Incident,
    anomalies: Anomalies,
    config: BaselineConfig,
    *,
    telemetry_dir: Path | None = None,
    graph_out: Path | None = None,
) -> BaselineRun:
    if name not in BASELINES:
        raise BaselineError(f"Baseline lạ: {name}")
    start, rows = window_rows(anomalies, incident, config.lookback_seconds)
    targets = config.candidates.order
    graph_ref = None
    paths: dict[str, list[str]] = {}
    missing: list[str] = []
    if name == MAX_ANOMALY:
        scores = max_anomaly_scores(rows, config)
    elif name == EARLIEST_ANOMALY:
        scores = earliest_anomaly_scores(rows, config, incident.detected_at)
    elif name == STATIC_THRESHOLD:
        scores = static_threshold_scores(rows, config)
    else:
        params = config.parameters(GRAPH_AWARE)
        base = max_anomaly_scores(rows, config)
        if params["propagation_weight"] == 0:
            # Tắt graph: đúng ranking và điểm của Max anomaly, không dựng graph.
            return BaselineRun(name, incident, start, rank(base, config.candidates), rows)
        if telemetry_dir is None:
            raise BaselineError("Graph-aware simple cần thư mục telemetry để dựng graph")
        missing = unavailable_modalities(telemetry_dir)
        if "traces" in missing:
            # Không có trace thì không dựng được graph (như engine): graph rỗng, không lan truyền,
            # ranking trùng Max anomaly; modality thiếu ghi ở `model.inputs.telemetry`.
            return BaselineRun(
                name,
                incident,
                start,
                rank(base, config.candidates),
                rows,
                unavailable_modalities=missing,
            )
        graph = build_graph(
            telemetry_dir,
            config.graph_config,
            config.owner_map,
            start=incident.detected_at - timedelta(seconds=params["graph_window_seconds"]),
            end=incident.detected_at,
        )
        if graph_out is not None:
            write_graph(graph, graph_out)
        graph_ref = graph["graph_ref"]
        edges = [
            (edge["source"], edge["target"], float(edge["normalized_call_count"]))
            for edge in graph["edges"]
            if edge["type"] in params["edge_types"]
            and edge["observed"]
            and edge["normalized_call_count"] is not None
        ]
        nodes, affected = node_scores(rows, config)
        propagation = propagate(edges, nodes, affected, targets, params["max_path_length"])
        scores = graph_aware_scores(base, propagation, params["propagation_weight"], targets)
        paths = propagation.best_path
    return BaselineRun(
        name=name,
        incident=incident,
        window_start=start,
        ranking=rank(scores, config.candidates),
        rows=rows,
        graph_ref=graph_ref,
        paths=paths,
        # Graph dựng thiếu một modality (ví dụ không có cạnh metric khi metric bị lọc).
        unavailable_modalities=missing,
    )


def to_result(
    run: BaselineRun,
    record: IncidentRecord,
    anomalies: Anomalies,
    config: BaselineConfig,
    *,
    telemetry_dir: Path | None,
    created_at: str,
) -> dict[str, Any]:
    artifact = anomalies.path.name
    return {
        "rca_result_schema_version": SCHEMA_VERSION,
        "incident_id": run.incident.incident_id,
        "run_id": record.run_id,
        "created_at": created_at,
        "window": {"start": _iso(run.window_start), "end": _iso(run.incident.detected_at)},
        "telemetry_quality": telemetry_quality(telemetry_dir),
        "verdict": "ranked",
        "model": {
            "name": run.name,
            "version": "1",
            "graph_ref": run.graph_ref,
            "config_ref": config.config_ref(run.name),
            "parameters": config.parameters(run.name),
            "detector": anomalies.detector,
            "lineage": config.lineage(),
            "inputs": {
                "incident_record_sha256": record.sha256,
                "anomalies": artifact,
                "anomalies_sha256": anomalies.sha256,
                # rca_coverage: cùng vị trí với engine và baseline khác (model.inputs.telemetry).
                **(
                    {"telemetry": {"unavailable_modalities": run.unavailable_modalities}}
                    if run.unavailable_modalities
                    else {}
                ),
            },
        },
        "symptom": dict(run.incident.symptom),
        "ranking": [
            {
                "rank": position + 1,
                "candidate": {"service": service, "component": None, "dependency_identity": None},
                "score": score,
                "mechanism": None,
                "propagation_path": run.paths.get(service, []),
                "evidence": _evidence(
                    run.name, run.rows, service, config, anomalies.detector, artifact
                ),
            }
            for position, (service, score) in enumerate(run.ranking)
        ],
    }


def check_lookback(record: IncidentRecord, config: BaselineConfig) -> None:
    """Onset ước lượng nằm trong cửa sổ đầu tiên vượt ngưỡng; lookback ngắn hơn một cửa sổ thì
    cửa sổ đó (bắt đầu trước onset) bị loại khỏi cửa sổ phân tích."""
    if record.window_seconds is not None and config.lookback_seconds < float(record.window_seconds):
        raise BaselineError(
            f"lookback_seconds {config.lookback_seconds} < độ dài cửa sổ {record.window_seconds} s "
            "của incident record: mất cửa sổ vượt ngưỡng đầu tiên"
        )


def check_inputs(record: IncidentRecord, anomalies: Anomalies, name: str) -> None:
    """Incident record và bảng anomalies phải khớp (cùng run, cùng sha256 bảng anomalies)."""
    if anomalies.run_id != record.run_id:
        raise BaselineError(f"Bảng anomalies của {anomalies.run_id}, incident của {record.run_id}")
    if name == STATIC_THRESHOLD:
        if anomalies.detector != "static":
            raise BaselineError("Baseline ngưỡng tĩnh cần anomalies-static.parquet")
        return
    if anomalies.detector != record.detector:
        raise BaselineError(
            f"Bảng anomalies của {anomalies.detector}, incident record của {record.detector}: "
            "baseline dùng đúng detector nuôi RCA, không trộn thang điểm"
        )
    if record.anomalies_sha256 and record.anomalies_sha256 != anomalies.sha256:
        raise BaselineError("sha256 bảng anomalies khác lineage của incident record")
