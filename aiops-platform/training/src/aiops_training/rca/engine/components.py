"""Bốn thành phần điểm A, T, P, E của RCA engine (blueprint mục 12.3, 12.5), mỗi thành phần trong
[0, 1]. Luật chi tiết ở `configs/rca-engine-dev-v1.json` (mục `components`).

- **A(s)** anomaly severity: điểm Max anomaly của candidate chia cho điểm lớn nhất; đơn điệu theo
  điểm của baseline Max anomaly (cùng cửa sổ, cùng luật quy gateway), nên ranker chỉ còn A cho
  ranking của Max anomaly (so sánh severity-only, protocol mục 11), trừ khi hai điểm chỉ khác nhau
  ở chữ số thứ 9 sau khi chia (làm tròn của `rank`).
- **T(s)** temporal precedence: onset sớm so với onset sớm nhất của incident. Onset của candidate là
  cửa sổ vượt sớm nhất đã quy về nó hoặc cửa sổ sớm nhất có cạnh thuộc nó với z >= `z_floor`.
- **P(s)** propagation compatibility: phần triệu chứng **của service khác** mà candidate giải thích
  được qua đường trên graph v2 (theo loại cạnh), có `temporal_consistency`.
- **E(s)** edge degradation: z lớn nhất của tín hiệu cạnh có `dependency_identity` thuộc candidate
  theo owner-map, kể cả khi worker cùng owner gọi (blueprint mục 11.3, 12.3).

Giá trị null nghĩa là không tính được (kèm lý do trong `notes`), không phải 0.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq

from ...anomaly.signals import Z_FILES
from ...graph.build import build_graph, write_graph
from ...telemetry.availability import unavailable_modalities
from ..baselines import (
    Anomalies,
    AnomalyRow,
    Incident,
    attribute,
    earliest_anomaly_scores,
    max_anomaly_scores,
    node_scores,
    window_rows,
)
from .config import EngineConfig
from .paths import Arc, Explanation, explain, explaining_arcs

COMPONENTS = ("A", "T", "P", "E")
#: Khi có candidate im lặng (điểm vô cực), điểm hữu hạn lớn nhất nhận 0,99 để im lặng vẫn đứng trên,
#: đúng thứ tự của Max anomaly.
SILENT_FINITE_CAP = 0.99
_EDGE_COLUMNS = (
    "window_start",
    "window_end",
    "warmup",
    "caller_service",
    "dependency_identity",
    "error_ratio_z",
    "timeout_ratio_z",
    "duration_p95_z",
    "baseline_missing",
    "caller_silent",
)


def normalize(scores: dict[str, float]) -> dict[str, float]:
    """Chia cho điểm hữu hạn lớn nhất; vô cực = 1; có vô cực thì điểm hữu hạn nhân 0,99."""
    finite = [value for value in scores.values() if math.isfinite(value)]
    top = max(finite, default=0.0)
    cap = SILENT_FINITE_CAP if any(math.isinf(value) for value in scores.values()) else 1.0
    result = {}
    for name, value in scores.items():
        if math.isinf(value):
            result[name] = 1.0
        elif top > 0:
            result[name] = cap * max(value, 0.0) / top
        else:
            result[name] = 0.0
    return result


def load_edge_z(features_dir: Path | None) -> list[dict[str, Any]] | None:
    """Dòng của `edge_windows_z.parquet`; None khi không có file (E không tính được)."""
    if features_dir is None:
        return None
    path = features_dir / Z_FILES["edge"]
    if not path.is_file():
        return None
    return pq.read_table(path, columns=list(_EDGE_COLUMNS)).to_pylist()


@dataclass(frozen=True)
class EdgePeak:
    """Cạnh có z lớn nhất của một candidate (căn cứ của E, dùng lại cho evidence)."""

    caller: str
    identity: str
    signal: str
    z: float
    window_start: datetime
    window_end: datetime


@dataclass
class ComponentScores:
    incident_id: str
    window_start: datetime
    detected_at: datetime
    #: candidate → {"A", "T", "P", "E"} → giá trị trong [0, 1] hoặc None.
    values: dict[str, dict[str, float | None]]
    #: Onset của từng candidate (cửa sổ vượt hoặc cạnh thuộc nó vượt `z_floor`); None nếu không có.
    onsets: dict[str, datetime | None]
    #: Triệu chứng (service thô bị ảnh hưởng) → a(u) đã chuẩn hóa và onset.
    symptoms: dict[str, dict[str, Any]]
    #: candidate → triệu chứng → đường giải thích tốt nhất.
    explanations: dict[str, dict[str, Explanation]] = field(default_factory=dict)
    #: candidate → cạnh có z lớn nhất thuộc candidate.
    edge_peaks: dict[str, EdgePeak] = field(default_factory=dict)
    #: Thành phần → lý do khi không tính được hoặc bị tắt.
    notes: dict[str, str] = field(default_factory=dict)
    graph_ref: str | None = None
    #: Graph đã dùng (đích của `graph_ref`), để ghi kèm kết quả; không tham gia so sánh.
    graph: dict[str, Any] | None = field(default=None, compare=False, repr=False)

    def best_path(self, candidate: str) -> list[str]:
        """Đường đóng góp nhiều nhất vào P(s) (theo chiều lan của lỗi: candidate → triệu chứng)."""
        best: tuple[float, tuple[str, ...]] | None = None
        for symptom, explanation in self.explanations.get(candidate, {}).items():
            contribution = explanation.value * self.symptoms[symptom]["a"]
            key = (-contribution, explanation.path)
            if contribution > 0 and (best is None or key < (-best[0], best[1])):
                best = (contribution, explanation.path)
        return list(best[1]) if best else []


def _onsets(
    rows: list[AnomalyRow],
    config: EngineConfig,
    detected_at: datetime,
    edge_onsets: dict[str, datetime],
) -> dict[str, datetime | None]:
    """Onset của candidate: sớm nhất của cửa sổ vượt đã quy về candidate (luật Earliest anomaly) và
    cửa sổ có cạnh thuộc candidate với z >= `z_floor` (bằng chứng ở dependency do worker cùng owner
    gọi, blueprint mục 12.3)."""
    elapsed = earliest_anomaly_scores(rows, config, detected_at)  # type: ignore[arg-type]
    onsets: dict[str, datetime | None] = {}
    for candidate in config.candidates.order:
        found = [edge_onsets[candidate]] if candidate in edge_onsets else []
        if candidate in elapsed:
            found.append(detected_at - timedelta(seconds=elapsed[candidate]))
        onsets[candidate] = min(found) if found else None
    return onsets


def _symptoms(rows: list[AnomalyRow], config: EngineConfig) -> dict[str, dict[str, Any]]:
    """Service thô có cửa sổ vượt (kể cả gateway; cửa sổ gateway đã quy về candidate không tính lại,
    như Graph-aware simple) cùng a(u) chuẩn hóa và onset."""
    scores, affected = node_scores(rows, config)  # type: ignore[arg-type]
    onset: dict[str, datetime] = {}
    for row in rows:
        if row.service == "gateway" and attribute(row, config) is not None:  # type: ignore[arg-type]
            continue  # đã nằm trong điểm của candidate phía sau, như `node_scores`
        if (
            row.service in affected
            and row.flagged
            and (row.service not in onset or row.window_start < onset[row.service])
        ):
            onset[row.service] = row.window_start
    weights = normalize({service: scores.get(service, 0.0) for service in affected})
    return {
        service: {"a": weights[service], "onset": onset.get(service)}
        for service in sorted(affected)
    }


def _temporal(
    onsets: dict[str, datetime | None],
    rows: list[AnomalyRow],
    detected_at: datetime,
    tolerance: float,
) -> dict[str, float]:
    flagged = [row.window_start for row in rows if row.flagged]
    flagged += [onset for onset in onsets.values() if onset is not None]
    if not flagged:
        return dict.fromkeys(onsets, 0.0)
    t0 = min(flagged)
    horizon = max((detected_at - t0).total_seconds(), 0.0)
    values = {}
    for candidate, onset in onsets.items():
        if onset is None:
            values[candidate] = 0.0
            continue
        lag = (onset - t0).total_seconds()
        if lag <= tolerance or horizon <= tolerance:
            values[candidate] = 1.0
        else:
            values[candidate] = max(0.0, 1.0 - (lag - tolerance) / horizon)
    return values


def _edge_degradation(
    edge_rows: list[dict[str, Any]],
    config: EngineConfig,
    start: datetime,
    detected_at: datetime,
) -> tuple[dict[str, float], dict[str, EdgePeak], dict[str, datetime]]:
    """E(s), cạnh có z lớn nhất và onset theo cạnh (cửa sổ sớm nhất có z >= `z_floor`)."""
    params = config.components
    columns = [(signal, signal.split(".", 1)[1] + "_z") for signal in params.edge_signals]
    raw: dict[str, float] = {}
    peaks: dict[str, EdgePeak] = {}
    onsets: dict[str, datetime] = {}
    ordered = sorted(
        edge_rows,
        key=lambda r: (
            r["window_start"],
            r["caller_service"] or "",
            r["dependency_identity"] or "",
        ),
    )
    for row in ordered:
        if row["warmup"] or row["baseline_missing"] or row.get("caller_silent"):
            continue
        if row["window_start"] < start or row["window_end"] > detected_at:
            continue
        owner = config.owner_map.candidate(row["dependency_identity"], row["caller_service"])
        if owner not in config.candidates.order:
            continue
        for signal, column in columns:
            z = row.get(column)
            if z is None or not math.isfinite(z):
                continue
            if z >= params.edge_z_floor and owner not in onsets:
                onsets[owner] = row["window_start"]
            if z > raw.get(owner, 0.0):
                raw[owner] = z
                peaks[owner] = EdgePeak(
                    caller=row["caller_service"],
                    identity=row["dependency_identity"],
                    signal=signal,
                    z=z,
                    window_start=row["window_start"],
                    window_end=row["window_end"],
                )
    scale = max(max(raw.values(), default=0.0), params.edge_z_floor)
    values = {candidate: raw.get(candidate, 0.0) / scale for candidate in config.candidates.order}
    return values, peaks, onsets


def score_components(
    incident: Incident,
    anomalies: Anomalies,
    config: EngineConfig,
    *,
    edge_rows: list[dict[str, Any]] | None,
    graph: dict[str, Any] | None,
) -> ComponentScores:
    """Bốn thành phần cho một incident từ đầu vào đã đọc (hàm thuần, dùng cho test)."""
    params = config.components
    start, rows = window_rows(anomalies, incident, params.lookback_seconds)
    order = config.candidates.order
    detected = incident.detected_at
    notes: dict[str, str] = {}

    e_values: dict[str, float | None]
    peaks: dict[str, EdgePeak] = {}
    edge_onsets: dict[str, datetime] = {}
    if edge_rows is None:
        e_values = dict.fromkeys(order, None)
        notes["E"] = "thiếu edge_windows_z.parquet"
    else:
        e_values, peaks, edge_onsets = _edge_degradation(  # type: ignore[assignment]
            edge_rows, config, start, detected
        )

    max_scores = max_anomaly_scores(rows, config)  # type: ignore[arg-type]
    a_values = normalize(max_scores)
    onsets = _onsets(rows, config, detected, edge_onsets)
    symptoms = _symptoms(rows, config)

    if params.temporal_enabled:
        t_values = _temporal(onsets, rows, detected, params.temporal_tolerance_seconds)
    else:
        t_values = dict.fromkeys(order, 0.0)
        notes["T"] = "ablation: temporal tắt (T = 0, temporal_consistency = 1)"

    explanations: dict[str, dict[str, Explanation]] = {}
    p_values: dict[str, float | None]
    if not params.graph_enabled:
        p_values = dict.fromkeys(order, 0.0)
        notes["P"] = "ablation: graph tắt (P = 0, không có đường)"
    elif "traces" not in config.evidence.modalities:
        # Graph dựng từ span (cạnh async chỉ có ở trace): biến thể modality không có trace thì P
        # không được dùng trace (protocol mục 10.1).
        p_values = dict.fromkeys(order, 0.0)
        notes["P"] = "ablation modality: không có trace để dựng graph (P = 0)"
    elif graph is None:
        p_values = dict.fromkeys(order, None)
        notes["P"] = "không có graph (thiếu telemetry để dựng graph)"
    else:
        arcs = explaining_arcs(graph, params, config.handoff_pairs)
        total = sum(item["a"] for item in symptoms.values())

        def consistency(candidate: str, symptom: str, used: tuple[Arc, ...]) -> float:
            onset = onsets.get(candidate)
            if onset is None:
                # Chốt bằng chứng độc lập với ablation temporal: tắt temporal không được làm
                # identity/service chung tài nguyên giải thích mọi triệu chứng qua cạnh thiết kế.
                return params.no_evidence_factor
            if not params.temporal_enabled:
                return 1.0
            observed = symptoms[symptom]["onset"]
            if observed is None:
                return 1.0
            tolerance = max(params.path_tolerance_seconds[arc.type] for arc in used)
            if onset <= observed + timedelta(seconds=tolerance):
                return 1.0
            return params.mismatch_factor

        p_values = {}
        for candidate in order:
            found = explain(candidate, arcs, symptoms, params.max_path_length, consistency)
            explanations[candidate] = found
            explained = sum(item.value * symptoms[item.symptom]["a"] for item in found.values())
            # Mẫu số chỉ gồm triệu chứng của service khác: triệu chứng của chính s thuộc về A, và
            # nếu tính vào mẫu số thì service có triệu chứng lớn nhất bị chặn trên P.
            mass = total - symptoms.get(candidate, {}).get("a", 0.0)
            p_values[candidate] = explained / mass if mass > 1e-12 else 0.0
        if total <= 0:
            notes["P"] = "không có triệu chứng có điểm > 0 trong cửa sổ phân tích"

    values = {
        candidate: {
            "A": a_values.get(candidate),
            "T": t_values[candidate],
            "P": p_values[candidate],
            "E": e_values[candidate],
        }
        for candidate in order
    }
    missing = [candidate for candidate in order if candidate not in a_values]
    if missing:
        notes["A"] = "không có cửa sổ có điểm trong cửa sổ phân tích: " + ", ".join(missing)
    return ComponentScores(
        incident_id=incident.incident_id,
        window_start=start,
        detected_at=detected,
        values=values,
        onsets=onsets,
        symptoms=symptoms,
        explanations=explanations,
        edge_peaks=peaks,
        notes=notes,
        graph_ref=graph.get("graph_ref") if graph else None,
        graph=graph,
    )


def build_incident_graph(
    incident: Incident,
    config: EngineConfig,
    telemetry_dir: Path,
    graph_out: Path | None = None,
) -> dict[str, Any]:
    """Graph trên `[detected_at − graph_window_seconds, detected_at)` (như Graph-aware simple)."""
    graph = build_graph(
        telemetry_dir,
        config.graph_config,
        config.owner_map,
        start=incident.detected_at - timedelta(seconds=config.components.graph_window_seconds),
        end=incident.detected_at,
    )
    if graph_out is not None:
        write_graph(graph, graph_out)
    return graph


def compute_components(
    incident: Incident,
    anomalies: Anomalies,
    config: EngineConfig,
    *,
    features_dir: Path | None,
    telemetry_dir: Path | None,
    graph_out: Path | None = None,
) -> ComponentScores:
    """Đọc bảng z cạnh và dựng graph (khi graph bật và có telemetry) rồi tính bốn thành phần."""
    graph = None
    if (
        config.components.graph_enabled
        and "traces" in config.evidence.modalities
        and telemetry_dir is not None
        # Trace không dùng được (artifact suy giảm, thiếu file): không dựng graph, P không tính
        # được (nhánh "không có graph" của `score_components`), như biến thể modality không trace.
        and "traces" not in unavailable_modalities(telemetry_dir)
    ):
        graph = build_incident_graph(incident, config, telemetry_dir, graph_out)
    return score_components(
        incident,
        anomalies,
        config,
        edge_rows=load_edge_z(features_dir),
        graph=graph,
    )
