"""Thành phần điểm A, T, P, E của RCA engine (task-01 tuần 18).

Incident và bảng anomalies dựng tay bằng helper của `test_rca_baselines` (schema thật của `detect`);
graph dựng tay theo dạng đầu ra của `build_graph`, kèm một ca dựng graph thật từ telemetry dựng tay
của `test_graph`; bảng z cạnh dựng tay theo cột của `apply-baseline`.
"""

from __future__ import annotations

import json
import random
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from test_graph import T0, Trace, _metric_rows, _write_artifact
from test_rca_baselines import SCENARIO, row, write_anomalies, write_record

from aiops_training.rca.baselines import (
    load_anomalies,
    load_baseline_config,
    load_incident_record,
    max_anomaly_scores,
    rank,
    window_rows,
)
from aiops_training.rca.engine.components import (
    SILENT_FINITE_CAP,
    compute_components,
    normalize,
    score_components,
)
from aiops_training.rca.engine.config import (
    EngineConfigError,
    load_engine_config,
    validate,
)
from aiops_training.rca.engine.paths import Arc, explain, explaining_arcs


@pytest.fixture(scope="module")
def config():
    return load_engine_config()


def _incident(tmp_path: Path, rows: list[dict]):
    anomalies = load_anomalies(write_anomalies(tmp_path / "anomalies-fused.parquet", rows))
    record = load_incident_record(write_record(tmp_path / "incidents-fused.json", anomalies.path))
    return record.incidents[0], anomalies


def _edge(source: str, target: str, kind: str, *, observed: bool = True, design: bool = False):
    return {
        "source": source,
        "target": target,
        "type": kind,
        "observed": observed,
        "design": design,
    }


def _graph(*edges: dict) -> dict:
    return {"graph_ref": "graph.v1/test", "edges": list(edges)}


def edge_row(
    caller: str,
    identity: str,
    offset: float,
    *,
    duration: float | None = None,
    error: float | None = None,
    warmup: bool = False,
    missing: bool = False,
    silent: bool = False,
) -> dict:
    start = T0 + timedelta(seconds=offset)
    return {
        "window_start": start,
        "window_end": start + timedelta(seconds=30),
        "warmup": warmup,
        "caller_service": caller,
        "dependency_identity": identity,
        "error_ratio_z": error,
        "timeout_ratio_z": None,
        "duration_p95_z": duration,
        "baseline_missing": missing,
        "caller_silent": silent,
    }


# --- A ---------------------------------------------------------------------------------------


def test_normalize_keeps_silence_on_top_and_handles_zero():
    assert normalize({"a": 2.0, "b": 1.0}) == {"a": 1.0, "b": 0.5}
    silent = normalize({"a": float("inf"), "b": 4.0, "c": 2.0})
    assert silent == {"a": 1.0, "b": SILENT_FINITE_CAP, "c": SILENT_FINITE_CAP / 2}
    assert normalize({"a": 0.0, "b": 0.0}) == {"a": 0.0, "b": 0.0}


def test_a_ranks_exactly_like_max_anomaly(tmp_path, config):
    """A đơn điệu theo điểm Max anomaly: chỉ còn A thì ranking trùng baseline (protocol mục 11)."""
    incident, anomalies = _incident(tmp_path, SCENARIO)
    baseline = load_baseline_config()
    _, rows = window_rows(anomalies, incident, baseline.lookback_seconds)
    expected = [
        service for service, _ in rank(max_anomaly_scores(rows, baseline), baseline.candidates)
    ]
    scores = score_components(incident, anomalies, config, edge_rows=[], graph=_graph())
    a_only = {c: v["A"] for c, v in scores.values.items() if v["A"] is not None}
    assert [service for service, _ in rank(a_only, config.candidates)] == expected
    assert scores.values["identity"]["A"] == 1.0  # im lặng
    assert scores.values["scheduler"]["A"] is None  # không có cửa sổ trong cửa sổ phân tích


# --- Mũi tên giải thích và duyệt đường ----------------------------------------------------------


def test_explaining_arcs_follow_edge_semantics(config):
    graph = _graph(
        _edge("gateway", "course", "sync"),
        _edge("course", "media", "sync", observed=False),  # chưa quan sát: bỏ
        _edge("course", "identity", "auth", observed=False, design=True),  # thiết kế: giữ
        _edge("ai", "ai-worker", "async"),
        _edge("course", "notification", "shared-resource", observed=False, design=True),
        _edge("media", "media-minio", "dependency"),  # hạ tầng: E xử lý
        _edge("notification-worker", "notification-worker", "async"),  # tự vòng: bỏ
    )
    prior = config.components.edge_type_prior
    assert explaining_arcs(graph, config.components) == sorted(
        [
            Arc("course", "gateway", "sync", prior["sync"]),
            Arc("identity", "course", "auth", prior["auth"]),
            Arc("ai", "ai-worker", "async", prior["async"]),
            Arc("ai-worker", "ai", "async", prior["async"]),
            Arc("course", "notification", "shared-resource", prior["shared-resource"]),
            Arc("notification", "course", "shared-resource", prior["shared-resource"]),
        ]
    )


def _one(*_: object) -> float:
    return 1.0


def test_explain_cycles_length_and_symptomatic_intermediates():
    arcs = [
        Arc("media", "course", "sync", 1.0),
        Arc("course", "ai", "sync", 1.0),
        Arc("ai", "course", "sync", 1.0),  # vòng course ↔ ai
        Arc("course", "gateway", "sync", 1.0),
    ]
    found = explain("media", arcs, {"course", "ai", "gateway"}, 2, _one)
    assert found["course"].path == ("media", "course")
    assert found["ai"].path == ("media", "course", "ai")
    assert found["gateway"].path == ("media", "course", "gateway")
    # Giới hạn độ dài 1: chỉ tới course.
    assert set(explain("media", arcs, {"course", "ai", "gateway"}, 1, _one)) == {"course"}
    # course không phải triệu chứng: không được đi qua course.
    assert set(explain("media", arcs, {"ai", "gateway"}, 3, _one)) == set()


def test_explain_prefers_direct_over_shared_and_is_deterministic():
    arcs = [
        Arc("course", "media", "shared-resource", 0.3),
        Arc("course", "media", "async", 0.8),
        Arc("course", "ai", "shared-resource", 0.3),
        Arc("course", "notification", "sync", 1.0),
        Arc("notification", "media", "sync", 1.0),
    ]
    found = explain("course", arcs, {"media", "ai", "notification"}, 2, _one)
    # media có đường trực tiếp (giá trị 1 qua notification) nên không xét shared.
    assert found["media"].path == ("course", "notification", "media")
    assert found["media"].value == pytest.approx(1.0)
    # ai chỉ có shared.
    assert found["ai"].edge_types == ("shared-resource",)
    assert found["ai"].value == pytest.approx(0.3)
    shuffled = arcs[:]
    random.Random(7).shuffle(shuffled)
    assert explain("course", shuffled, {"media", "ai", "notification"}, 2, _one) == found


# --- T và P ------------------------------------------------------------------------------------

# Cửa sổ phân tích [430 s, 500 s]: estimated_start 490 s − lookback 60 s.
CASCADE = [
    row("course", 440, 4.0, key="service.latency_p95@course"),
    row("gateway", 445, 8.0, key="service.error_rate@gateway"),
    row("media", 465, 2.0, key="service.error_rate@media"),
    row("identity", 440, 0.2, key="service.latency_p95@identity", flagged=False),
]


def test_temporal_precedence_and_tolerance(tmp_path, config):
    incident, anomalies = _incident(tmp_path, CASCADE)
    scores = score_components(incident, anomalies, config, edge_rows=[], graph=_graph())
    t = {c: v["T"] for c, v in scores.values.items()}
    assert t["course"] == 1.0  # onset sớm nhất (t0 = 440 s)
    # media: lag 25 s, vượt dung sai 15 s; horizon = 500 − 440 = 60 s.
    assert t["media"] == pytest.approx(1 - (25 - 15) / 60)
    assert t["identity"] == 0.0  # chưa từng vượt


def test_propagation_explains_symptoms_with_temporal_consistency(tmp_path, config):
    incident, anomalies = _incident(tmp_path, CASCADE)
    graph = _graph(_edge("gateway", "course", "sync"), _edge("gateway", "media", "sync"))
    scores = score_components(incident, anomalies, config, edge_rows=[], graph=graph)
    a = {u: item["a"] for u, item in scores.symptoms.items()}
    assert a == pytest.approx({"course": 0.5, "gateway": 1.0, "media": 0.25})
    # Mẫu số chỉ gồm triệu chứng của service khác. course (onset 440) giải thích gateway (445).
    assert scores.values["course"]["P"] == pytest.approx(1.0 / (1.0 + 0.25))
    assert scores.best_path("course") == ["course", "gateway"]
    # media (onset 465) muộn hơn gateway (445) quá 15 s: nhân mismatch_factor.
    factor = config.components.mismatch_factor
    assert scores.values["media"]["P"] == pytest.approx(factor * 1.0 / (0.5 + 1.0))
    # identity không có bằng chứng: không được cộng điểm lan truyền.
    assert scores.values["identity"]["P"] == 0.0


def test_root_with_largest_symptom_is_not_capped(tmp_path, config):
    """Review task-01: service có triệu chứng lớn nhất vẫn đạt P = 1 khi giải thích hết triệu chứng
    của service khác; service đứng xem chỉ nối qua shared-resource không vượt được nó."""
    rows = [
        row("course", 440, 10.0, key="service.latency_p95@course"),
        row("gateway", 450, 2.0, key="service.error_rate@gateway"),
        row("media", 450, 1.5, key="service.error_rate@media"),
    ]
    incident, anomalies = _incident(tmp_path, rows)
    graph = _graph(
        _edge("gateway", "course", "sync"),
        _edge("media", "course", "sync"),
        _edge("course", "media", "shared-resource", observed=False, design=True),
    )
    scores = score_components(incident, anomalies, config, edge_rows=[], graph=graph)
    assert scores.values["course"]["P"] == pytest.approx(1.0)
    assert scores.values["media"]["P"] < scores.values["course"]["P"]


def test_gateway_rows_attributed_to_a_candidate_do_not_set_gateway_onset(tmp_path, config):
    rows = [
        row("gateway", 440, 9.0, key="edge.error_ratio@gateway|gateway-notification"),
        row("course", 460, 3.0, key="service.latency_p95@course"),
        row("gateway", 470, 4.0, key="service.error_rate@gateway"),
    ]
    incident, anomalies = _incident(tmp_path, rows)
    graph = _graph(_edge("gateway", "course", "sync"))
    scores = score_components(incident, anomalies, config, edge_rows=[], graph=graph)
    assert scores.symptoms["gateway"]["onset"] == T0 + timedelta(seconds=470)
    # course (460) trước gateway (470): khớp thời gian, không bị nhân mismatch_factor.
    assert scores.explanations["course"]["gateway"].value == pytest.approx(1.0)


def test_c6_p_depends_on_unattributed_gateway_windows(tmp_path, config):
    """Task-02 tuần 19: P(identity) = 0 ở run demo C6 nhưng 1 ở validation C6 là đúng thiết kế.

    Cả cửa sổ `gateway` được quy theo `top_key`: cạnh tới `identity` thì cửa sổ thuộc `identity` và
    không thành triệu chứng để lan truyền (luật P của `rca-engine-dev-v1.json`, `node_scores`).
    Demo: cả 4 cửa sổ gateway đều quy về identity nên không còn triệu chứng nào ngoài identity, mẫu
    số bằng 0, P = 0. Validation: một cửa sổ gateway có `top_key` của chính gateway, sớm hơn onset
    của identity đúng 15 s (biên dung sai sync), nên gateway là triệu chứng và P = 1.
    """
    edge_key = "edge.duration_p95@gateway|gateway-identity"
    demo = [
        row("identity", 455, None, silent=True),
        *(row("gateway", 455 + 15 * i, 4.0, key=edge_key) for i in range(4)),
    ]
    graph = _graph(
        _edge("gateway", "identity", "sync"),
        _edge("gateway", "identity", "auth", observed=False, design=True),
    )
    incident, anomalies = _incident(tmp_path / "demo", demo)
    scores = score_components(incident, anomalies, config, edge_rows=[], graph=graph)
    assert set(scores.symptoms) == {"identity"}
    assert scores.values["identity"]["P"] == 0.0
    assert scores.best_path("identity") == []

    # Onset của identity là 455 (im lặng); cửa sổ gateway ở 440 sớm hơn đúng 15 s.
    validation = [*demo, row("gateway", 440, 3.0, key="service.log_error_rate@gateway")]
    incident, anomalies = _incident(tmp_path / "validation", validation)
    scores = score_components(incident, anomalies, config, edge_rows=[], graph=graph)
    assert set(scores.symptoms) == {"gateway", "identity"}
    assert scores.values["identity"]["P"] == pytest.approx(1.0)
    assert scores.best_path("identity") == ["identity", "gateway"]


def test_silent_candidate_has_onset_and_explains_auth_symptoms(tmp_path, config):
    rows = [
        row("identity", 440, None, silent=True),
        row("course", 450, 3.0, key="service.error_rate@course"),
    ]
    incident, anomalies = _incident(tmp_path, rows)
    graph = _graph(_edge("course", "identity", "auth", observed=False, design=True))
    scores = score_components(incident, anomalies, config, edge_rows=[], graph=graph)
    assert scores.values["identity"]["A"] == 1.0 and scores.values["identity"]["T"] == 1.0
    assert scores.values["identity"]["P"] == pytest.approx(
        config.components.edge_type_prior["auth"]
    )


def test_async_and_db_handoff_explain_worker_symptoms(tmp_path, config):
    rows = [
        row("ai-worker", 440, 5.0, key="edge.duration_p95@ai-worker|ai-llm-provider"),
        row("scheduler-worker", 450, 3.0, key="service.error_rate@scheduler-worker"),
    ]
    incident, anomalies = _incident(tmp_path, rows)
    edges = [
        edge_row("ai-worker", "ai-llm-provider", 440, duration=20.0),
        edge_row("scheduler-worker", "scheduler-postgres", 445, duration=8.0),
    ]
    # Graph thật của graph config: cạnh async ai → ai-worker, bàn giao scheduler → scheduler-worker
    # (graph gộp vào shared-resource) và lưới shared-resource đầy đủ.
    design = [
        _edge(e.source, e.target, "shared-resource", observed=False, design=True)
        for e in config.graph_config.design_edges
    ]
    graph = _graph(_edge("ai", "ai-worker", "async"), *design)
    scores = score_components(incident, anomalies, config, edge_rows=edges, graph=graph)
    prior = config.components.edge_type_prior
    mass = scores.symptoms["ai-worker"]["a"] + scores.symptoms["scheduler-worker"]["a"]
    explained_ai = scores.explanations["ai"]["ai-worker"]
    assert explained_ai.edge_types == ("async",) and explained_ai.value == pytest.approx(
        prior["async"]
    )
    handoff = scores.explanations["scheduler"]["scheduler-worker"]
    assert handoff.edge_types == ("async",) and handoff.value == pytest.approx(prior["async"])
    # ai (có bằng chứng ở provider) còn nối tới scheduler-worker qua shared-resource (postgres).
    a = {u: item["a"] for u, item in scores.symptoms.items()}
    assert scores.explanations["ai"]["scheduler-worker"].edge_types == ("shared-resource",)
    assert scores.values["ai"]["P"] == pytest.approx(
        (prior["async"] * a["ai-worker"] + prior["shared-resource"] * a["scheduler-worker"]) / mass
    )
    # Candidate không có bằng chứng (ví dụ notification) không ăn điểm qua lưới shared-resource.
    assert scores.values["notification"]["P"] == 0.0


def test_empty_window(tmp_path, config):
    incident, anomalies = _incident(tmp_path, [row("course", 300, 3.0, key="service.x@course")])
    scores = score_components(incident, anomalies, config, edge_rows=[], graph=_graph())
    assert all(v == {"A": None, "T": 0.0, "P": 0.0, "E": 0.0} for v in scores.values.values())
    assert "course" in scores.notes["A"] and "triệu chứng" in scores.notes["P"]


def test_auth_tolerance_and_edge_evidence_give_onset(tmp_path, config):
    """identity không tự vượt nhưng cạnh token của course lỗi (bằng chứng thuộc identity theo
    owner-map) 70 s sau triệu chứng ở course: trong dung sai auth (TTL token), ngoài dung sai
    sync."""
    rows = [row("course", 400, 3.0, key="service.error_rate@course")]
    anomalies = load_anomalies(write_anomalies(tmp_path / "a.parquet", rows))
    record = load_incident_record(write_record(tmp_path / "i.json", anomalies.path))
    incident = replace(
        record.incidents[0],
        estimated_start_time=T0 + timedelta(seconds=400),
        detected_at=T0 + timedelta(seconds=520),
    )
    edges = [edge_row("course", "course-identity-token", 470, error=12.0)]
    auth = _graph(_edge("course", "identity", "auth", observed=False, design=True))
    params = config.components
    custom = replace(
        config,
        components=replace(params, edge_type_prior={**params.edge_type_prior, "auth": 0.7}),
    )
    scores = score_components(incident, anomalies, custom, edge_rows=edges, graph=auth)
    assert scores.onsets["identity"] == T0 + timedelta(seconds=470)
    assert scores.values["identity"]["E"] == 1.0
    assert scores.values["identity"]["P"] == pytest.approx(0.7)
    sync = _graph(_edge("course", "identity", "sync"))
    scores = score_components(incident, anomalies, config, edge_rows=edges, graph=sync)
    assert scores.values["identity"]["P"] == pytest.approx(params.mismatch_factor)
    # Tắt temporal: hết phạt thời gian, nhưng identity không có bằng chứng vẫn không được cộng.
    no_time = replace(config, components=replace(params, temporal_enabled=False))
    scores = score_components(incident, anomalies, no_time, edge_rows=edges, graph=sync)
    assert scores.values["identity"]["P"] == pytest.approx(1.0)
    scores = score_components(incident, anomalies, no_time, edge_rows=[], graph=auth)
    assert scores.values["identity"]["P"] == 0.0


# --- E -----------------------------------------------------------------------------------------


def test_edge_degradation_follows_owner_map_and_window(tmp_path, config):
    incident, anomalies = _incident(tmp_path, CASCADE)
    edges = [
        # ai-worker gọi provider của ai: bằng chứng thuộc ai (owner), không thuộc ai-worker.
        edge_row("ai-worker", "ai-llm-provider", 440, duration=30.0),
        # HTTP về callee; token về identity.
        edge_row("gateway", "gateway-course", 450, duration=6.0),
        edge_row("gateway", "gateway-identity-token", 450, error=1.5),
        # Worker cùng owner gọi DB của media: thuộc media.
        edge_row("media-worker", "media-postgres", 445, error=3.0),
        # Bỏ: warmup, thiếu baseline, ngoài cửa sổ phân tích, sau detected_at.
        edge_row("course", "course-postgres", 440, duration=99.0, warmup=True),
        edge_row("course", "course-postgres", 445, duration=99.0, missing=True),
        edge_row("media", "media-minio", 300, duration=99.0),
        edge_row("media", "media-minio", 480, duration=99.0),
        edge_row("course", "course-postgres", 450, duration=99.0, silent=True),
    ]
    scores = score_components(incident, anomalies, config, edge_rows=edges, graph=_graph())
    e = {c: v["E"] for c, v in scores.values.items()}
    assert e["ai"] == 1.0 and e["ai-worker"] == 0.0
    assert e["course"] == pytest.approx(6.0 / 30.0)
    assert e["identity"] == pytest.approx(1.5 / 30.0)
    assert e["media"] == pytest.approx(3.0 / 30.0) and e["media-worker"] == 0.0
    peak = scores.edge_peaks["ai"]
    assert (peak.caller, peak.identity, peak.signal) == (
        "ai-worker",
        "ai-llm-provider",
        "edge.duration_p95",
    )
    # Dưới z_floor: không chuẩn hóa thành 1.
    low = score_components(
        incident,
        anomalies,
        config,
        edge_rows=[edge_row("gateway", "gateway-course", 450, duration=1.5)],
        graph=_graph(),
    )
    assert low.values["course"]["E"] == pytest.approx(1.5 / config.components.edge_z_floor)


def test_missing_inputs_are_null_with_reason(tmp_path, config):
    incident, anomalies = _incident(tmp_path, CASCADE)
    scores = score_components(incident, anomalies, config, edge_rows=None, graph=None)
    assert all(v["E"] is None and v["P"] is None for v in scores.values.values())
    assert "edge_windows_z" in scores.notes["E"] and "graph" in scores.notes["P"]


def test_ablation_switches(tmp_path, config):
    incident, anomalies = _incident(tmp_path, CASCADE)
    graph = _graph(_edge("gateway", "course", "sync"), _edge("gateway", "media", "sync"))
    params = config.components
    no_graph = replace(config, components=replace(params, graph_enabled=False))
    scores = score_components(incident, anomalies, no_graph, edge_rows=[], graph=graph)
    assert all(v["P"] == 0.0 for v in scores.values.values()) and scores.explanations == {}
    no_time = replace(config, components=replace(params, temporal_enabled=False))
    scores = score_components(incident, anomalies, no_time, edge_rows=[], graph=graph)
    assert all(v["T"] == 0.0 for v in scores.values.values())
    # So thời gian tắt: media không còn bị phạt vì muộn hơn gateway.
    assert scores.values["media"]["P"] == pytest.approx(1.0 / (0.5 + 1.0))
    assert "T" in scores.notes and "P" not in scores.notes


def test_order_of_inputs_does_not_change_scores(tmp_path, config):
    incident, anomalies = _incident(tmp_path, CASCADE)
    edges = [
        edge_row("gateway", "gateway-course", 450, duration=6.0),
        edge_row("gateway", "gateway-media", 450, duration=6.0),
        edge_row("course", "course-postgres", 440, duration=6.0),
    ]
    graph_edges = [
        _edge("gateway", "course", "sync"),
        _edge("gateway", "media", "sync"),
        _edge("course", "media", "sync"),
        _edge("course", "notification", "shared-resource", observed=False, design=True),
    ]
    first = score_components(
        incident, anomalies, config, edge_rows=edges, graph=_graph(*graph_edges)
    )
    rng = random.Random(3)
    for _ in range(5):
        rng.shuffle(edges)
        rng.shuffle(graph_edges)
        again = score_components(
            incident, anomalies, config, edge_rows=list(edges), graph=_graph(*graph_edges)
        )
        assert again.values == first.values
        assert again.edge_peaks == first.edge_peaks
        assert {c: again.best_path(c) for c in again.values} == {
            c: first.best_path(c) for c in first.values
        }


# --- Config và ca tích hợp ---------------------------------------------------------------------


def test_config_validation(config):
    params = config.components
    for bad in (
        replace(params, max_path_length=0),
        replace(params, edge_type_prior={**params.edge_type_prior, "sync": 1.5}),
        replace(params, edge_type_prior={"sync": 1.0}),
        replace(params, mismatch_factor=-0.1),
        replace(params, edge_signals=("edge.call_count",)),
        replace(params, edge_z_floor=0.0),
    ):
        with pytest.raises(EngineConfigError):
            validate(bad)
    lineage = config.lineage()
    assert lineage["graph_config_version"] == "graph.v1"
    assert lineage["owner_map_version"] == "owner-map.v1"
    assert ("scheduler", "scheduler-worker") in config.handoff_pairs
    # Prior 0 bỏ mũi tên: shared không bị chặn bởi đường trực tiếp giá trị 0.
    zero = replace(params, edge_type_prior={**params.edge_type_prior, "sync": 0.0})
    assert explaining_arcs(_graph(_edge("gateway", "course", "sync")), zero) == []


def test_compute_components_builds_real_graph_and_reads_edge_z(tmp_path, config):
    traces = []
    for index in range(6):
        trace = Trace(at=420.0 + index * 10)
        trace.call(trace.span("gateway", "server"), "course")
        traces.append(trace)
    metrics = _metric_rows(
        [("gateway", "gateway-course", "GET", [float(min(i, 90)) for i in range(121)])]
    )
    telemetry = _write_artifact(tmp_path / "telemetry", traces, metrics)
    rows = [
        row("course", 440, 4.0, key="service.latency_p95@course"),
        row("gateway", 450, 8.0, key="service.error_rate@gateway"),
    ]
    incident, anomalies = _incident(tmp_path, rows)
    features = tmp_path / "features"
    features.mkdir()
    edges = [edge_row("gateway", "gateway-course", 445, duration=9.0)]
    pq.write_table(pa.Table.from_pylist(edges), features / "edge_windows_z.parquet")
    graph_out = tmp_path / "graph.json"
    scores = compute_components(
        incident,
        anomalies,
        config,
        features_dir=features,
        telemetry_dir=telemetry,
        graph_out=graph_out,
    )
    assert scores.graph_ref and scores.graph_ref.startswith("graph.v1/run-graph/")
    assert json.loads(graph_out.read_text(encoding="utf-8"))["graph_ref"] == scores.graph_ref
    assert scores.values["course"]["E"] == 1.0
    assert scores.best_path("course") == ["course", "gateway"]
    assert scores.values["course"]["P"] > 0
    # Không có bảng z cạnh trong thư mục feature: E null.
    empty = tmp_path / "empty"
    empty.mkdir()
    scores = compute_components(
        incident, anomalies, config, features_dir=empty, telemetry_dir=telemetry
    )
    assert scores.values["course"]["E"] is None


def test_a_is_monotone_in_max_anomaly_on_random_scores(tmp_path, config):
    rng = random.Random(11)
    baseline = load_baseline_config()
    services = list(config.candidates.order)
    for trial in range(10):
        rows = []
        for service in rng.sample(services, 6):
            kind = rng.random()
            if kind < 0.15:
                rows.append(row(service, 440, None, silent=True))
            else:
                score = 0.0 if kind < 0.3 else round(rng.uniform(0.1, 9.0), 3)
                rows.append(row(service, 440, score, key=f"service.error_rate@{service}"))
        incident, anomalies = _incident(tmp_path / str(trial), rows)
        _, window = window_rows(anomalies, incident, baseline.lookback_seconds)
        expected = rank(max_anomaly_scores(window, baseline), baseline.candidates)
        scores = score_components(incident, anomalies, config, edge_rows=[], graph=_graph())
        a_only = {c: v["A"] for c, v in scores.values.items() if v["A"] is not None}
        assert [s for s, _ in rank(a_only, config.candidates)] == [s for s, _ in expected]
