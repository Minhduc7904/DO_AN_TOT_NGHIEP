"""Ranker "Hướng 1", verdict và lệnh `rca-engine` (task-03 tuần 18).

Thành phần và evidence dựng tay để kiểm riêng luật ghép điểm và verdict; ca tích hợp chạy lệnh thật
trên artifact dựng tay của `test_graph` và bảng anomalies của `test_rca_baselines`.
"""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from test_graph import T0, Trace, _metric_rows, _write_artifact
from test_rca_baselines import SCENARIO, row, write_anomalies, write_record

from aiops_training.cli import main
from aiops_training.rca.baselines import (
    Incident,
    load_anomalies,
    load_baseline_config,
    load_incident_record,
    max_anomaly_scores,
    rank,
    window_rows,
)
from aiops_training.rca.candidates import load_candidate_set
from aiops_training.rca.engine.components import ComponentScores, score_components
from aiops_training.rca.engine.config import (
    EngineConfigError,
    load_engine_config,
    validate_ranker,
)
from aiops_training.rca.engine.evidence import (
    REFUTES,
    SUPPORTS,
    CandidateEvidence,
    EvidenceResult,
    collect_evidence,
    load_run_inputs,
)
from aiops_training.rca.engine.ranker import combine, decide, rank_incident, to_result
from aiops_training.rca.schema import (
    INSUFFICIENT_EVIDENCE,
    RANKED,
    ranking_violations,
    schema_errors,
)

START = datetime(2026, 11, 30, 9, 7, tzinfo=UTC)
INCIDENT = Incident("inc-1", START + timedelta(seconds=120), START, {"service": "course"})


@pytest.fixture(scope="module")
def config():
    return load_engine_config()


def with_ranker(config, **changes):
    return replace(config, ranker=replace(config.ranker, **changes))


def evidence_for(config, strengths=None, supported=()) -> EvidenceResult:
    strengths = strengths or {}
    return EvidenceResult(
        candidates={
            c: CandidateEvidence(
                items=[{"kind": "metric", "stance": SUPPORTS if c in supported else REFUTES}],
                support={"metrics": 0.0, "traces": 0.0, "logs": 0.0},
                strength=strengths.get(c, 0.0),
                missing_modalities=[],
                mechanism=None,
                component=c,
                dependency_identity=None,
                propagation_path=[],
            )
            for c in config.candidates.order
        },
        availability={},
        notes=[],
        baseline=None,
    )


def scores_for(config, values) -> ComponentScores:
    blank = {"A": None, "T": 0.0, "P": 0.0, "E": 0.0}
    return ComponentScores(
        incident_id="inc-1",
        window_start=START,
        detected_at=START + timedelta(seconds=120),
        values={c: {**blank, **values.get(c, {})} for c in config.candidates.order},
        onsets=dict.fromkeys(config.candidates.order),
        symptoms={},
    )


def _incident(tmp_path):
    anomalies = load_anomalies(write_anomalies(tmp_path / "anomalies-fused.parquet", SCENARIO))
    record = load_incident_record(write_record(tmp_path / "incidents-fused.json", anomalies.path))
    return record, anomalies


# --- Ghép điểm -------------------------------------------------------------------------------


def test_combine_weights_and_nulls(config):
    weights = config.ranker.weights
    full = {"A": 1.0, "T": 0.5, "P": 0.0, "E": 1.0, "V": 0.5}
    assert combine(full, weights) == pytest.approx(
        weights["A"] + 0.5 * weights["T"] + weights["E"] + 0.5 * weights["V"]
    )
    # Thành phần null góp 0; mọi thành phần có trọng số đều null thì điểm null.
    assert combine({**full, "A": None}, weights) == pytest.approx(
        0.5 * weights["T"] + weights["E"] + 0.5 * weights["V"]
    )
    only_a = {"A": 1.0, "T": 0.0, "P": 0.0, "E": 0.0, "V": 0.0}
    assert combine({**full, "A": None}, only_a) is None


def test_each_weight_can_change_the_order(config):
    """Mỗi thành phần đủ sức đổi thứ tự khi trọng số của nó lớn (không thành phần nào bị chuẩn
    hóa lấn át): course mạnh ở mọi thành phần trừ một, media chỉ mạnh ở thành phần đó."""
    keys = ("A", "T", "P", "E", "V")
    for key in keys:
        weights = {k: (1.0 if k == key else 0.01) for k in keys}
        cfg = with_ranker(config, weights=weights, require_supporting_evidence=False)
        course = {k: (0.0 if k == key else 1.0) for k in ("A", "T", "P", "E")}
        media = {k: (1.0 if k == key else 0.0) for k in ("A", "T", "P", "E")}
        strengths = {"course": 0.0 if key == "V" else 1.0, "media": 1.0 if key == "V" else 0.0}
        run = rank_incident(
            scores_for(config, {"course": course, "media": media}),
            evidence_for(config, strengths),
            cfg,
            incident=INCIDENT,
        )
        assert run.order[0][0] == "media", key


def test_only_anomaly_component_ranks_like_max_anomaly(tmp_path, config):
    """Chỉ còn A (mọi thành phần khác trọng số 0, không verdict chen vào): ranking trùng Max
    anomaly trên cùng đầu vào (so sánh severity-only, protocol mục 11)."""
    record, anomalies = _incident(tmp_path)
    incident = record.incidents[0]
    baseline = load_baseline_config()
    _, rows = window_rows(anomalies, incident, baseline.lookback_seconds)
    expected = [s for s, _ in rank(max_anomaly_scores(rows, baseline), baseline.candidates)]
    cfg = with_ranker(
        config,
        weights={"A": 1.0, "T": 0.0, "P": 0.0, "E": 0.0, "V": 0.0},
        require_supporting_evidence=False,
    )
    scores = score_components(incident, anomalies, cfg, edge_rows=[], graph={"edges": []})
    evidence = collect_evidence(scores, load_run_inputs(None, None), cfg)
    run = rank_incident(scores, evidence, cfg, incident)
    assert [s for s, _ in run.order] == expected
    assert run.verdict == RANKED


def test_ties_follow_candidate_order(config):
    cfg = with_ranker(config, require_supporting_evidence=False)
    values = {c: {"A": 0.5} for c in ("ai", "course", "identity")}
    run = rank_incident(scores_for(config, values), evidence_for(config), cfg, incident=INCIDENT)
    assert [s for s, _ in run.order[:3]] == ["identity", "course", "ai"]


# --- Verdict -------------------------------------------------------------------------------


def _order(*pairs):
    return list(pairs)


def test_verdict_rules_in_order(config):
    evidence = evidence_for(config, supported=("course",))
    good = _order(("course", 0.8), ("media", 0.3))
    assert decide(good, evidence, "pass", config) == (RANKED, None)
    assert decide(good, evidence, "fail", config)[0] == INSUFFICIENT_EVIDENCE
    assert decide(_order(("course", None)), evidence, None, config)[0] == INSUFFICIENT_EVIDENCE
    # Hạng 1 không có evidence nhưng candidate khác có: vẫn ranked (luật xét mọi candidate).
    other_top = _order(("media", 0.8), ("course", 0.3))
    assert decide(other_top, evidence, None, config) == (RANKED, None)
    nothing = evidence_for(config)
    verdict, reason = decide(other_top, nothing, None, config)
    assert verdict == INSUFFICIENT_EVIDENCE and "ủng hộ" in reason
    relaxed = with_ranker(config, require_supporting_evidence=False)
    assert decide(other_top, nothing, None, relaxed)[0] == RANKED
    # Hạng 2 không có điểm: bỏ qua luật khoảng cách.
    lone = _order(("course", 0.8), ("media", None))
    assert decide(lone, evidence, None, with_ranker(config, min_gap_top1_top2=0.9))[0] == RANKED
    strict = with_ranker(config, min_score=0.9)
    assert "min_score" in decide(good, evidence, None, strict)[1]
    gap = with_ranker(config, min_gap_top1_top2=0.6)
    assert decide(good, evidence, None, gap)[0] == INSUFFICIENT_EVIDENCE
    assert decide(good, evidence, None, with_ranker(config, min_gap_top1_top2=0.4))[0] == RANKED


def test_ranker_config_validation(config):
    params = config.ranker
    for bad in (
        replace(params, weights={"A": 1.0}),
        replace(params, weights={k: 0.0 for k in params.weights}),
        replace(params, weights={**params.weights, "T": -0.1}),
        replace(params, min_score=-1.0),
    ):
        with pytest.raises(EngineConfigError):
            validate_ranker(bad)
    changed = with_ranker(config, weights={**params.weights, "A": 0.5})
    assert changed.config_ref() != config.config_ref()
    assert config.config_ref().startswith(f"{config.version}#rca-engine:")


# --- RcaIncidentResult ------------------------------------------------------------------------


def test_result_is_valid_when_ranked_and_insufficient(tmp_path, config):
    record, anomalies = _incident(tmp_path)
    incident = record.incidents[0]
    candidates, _ = load_candidate_set(_candidates_path())
    scores = score_components(incident, anomalies, config, edge_rows=[], graph={"edges": []})
    evidence = collect_evidence(scores, load_run_inputs(None, None), config)
    # Không có artifact evidence: hạng 1 không có item ủng hộ → insufficient_evidence.
    run = rank_incident(scores, evidence, config, incident)
    result = to_result(
        run, record, anomalies, config, telemetry_dir=None, created_at="2026-11-30T12:00:00Z"
    )
    assert schema_errors(result) == [] and result["verdict"] == INSUFFICIENT_EVIDENCE
    assert result["ranking"] == [] and result["diagnostics"]["verdict_reason"]
    assert len(result["diagnostics"]["order"]) == len(config.candidates.order)
    relaxed = with_ranker(config, require_supporting_evidence=False)
    run = rank_incident(scores, evidence, relaxed, incident)
    result = to_result(
        run, record, anomalies, relaxed, telemetry_dir=None, created_at="2026-11-30T12:00:00Z"
    )
    assert schema_errors(result) == [] and ranking_violations(result, candidates) == []
    entry = result["ranking"][0]
    assert set(entry["components"]) == {"A", "T", "P", "E", "V"}
    assert result["model"]["name"] == "rca-engine"
    assert result["model"]["config_ref"] == relaxed.config_ref()
    assert result["model"]["parameters"]["ranker"]["weights"] == relaxed.ranker.weights


def _candidates_path():
    from aiops_training.graph.config import TRAINING_ROOT

    return TRAINING_ROOT / "configs" / "service-candidates-v1.json"


def test_modality_ablation_restricts_evidence(tmp_path, config):
    telemetry = tmp_path / "telemetry"
    telemetry.mkdir()
    (telemetry / "manifest.json").write_text(
        json.dumps(
            {
                "modality_availability": {
                    "metrics": "available",
                    "traces": "available",
                    "logs": "available",
                }
            }
        ),
        encoding="utf-8",
    )
    record, anomalies = _incident(tmp_path)
    incident = record.incidents[0]
    metrics_only = replace(config, evidence=replace(config.evidence, modalities=("metrics",)))
    scores = score_components(incident, anomalies, metrics_only, edge_rows=[], graph={"edges": []})
    evidence = collect_evidence(scores, load_run_inputs(None, telemetry), metrics_only)
    course = evidence.candidates["course"]
    assert course.support["traces"] is None and course.support["logs"] is None
    assert course.missing_modalities == ["traces", "logs"]
    assert any("traces" in note for note in evidence.notes)


# --- Lệnh ------------------------------------------------------------------------------------


def _artifact(tmp_path):
    traces = []
    for index in range(6):
        trace = Trace(at=420.0 + index * 10)
        trace.call(trace.span("gateway", "server"), "course", status="error")
        traces.append(trace)
    metrics = _metric_rows(
        [("gateway", "gateway-course", "GET", [float(min(i, 90)) for i in range(121)])]
    )
    telemetry = _write_artifact(tmp_path / "telemetry", traces, metrics)
    anomalies = write_anomalies(
        tmp_path / "anomalies-fused.parquet",
        [
            row("course", 440, 4.0, key="service.latency_p95@course"),
            row("gateway", 450, 8.0, key="service.error_rate@gateway"),
        ],
    )
    incidents = write_record(tmp_path / "incidents-fused.json", anomalies)
    features = telemetry / "features-w30"
    features.mkdir()
    edge = {
        "run_id": "run-graph",
        "window_start": T0 + timedelta(seconds=445),
        "window_end": T0 + timedelta(seconds=475),
        "warmup": False,
        "caller_service": "gateway",
        "dependency_identity": "gateway-course",
        "error_ratio": 0.5,
        "error_ratio_z": 9.0,
        "timeout_ratio_z": None,
        "duration_p95_z": None,
        "caller_silent": False,
        "baseline_missing": False,
    }
    pq.write_table(pa.Table.from_pylist([edge]), features / "edge_windows_z.parquet")
    window = {
        "run_id": "run-graph",
        "window_start": T0 + timedelta(seconds=445),
        "window_end": T0 + timedelta(seconds=475),
        "warmup": False,
        "baseline_missing": False,
    }
    pq.write_table(
        pa.Table.from_pylist([{**window, "service_name": "course", "telemetry_silent": False}]),
        features / "service_windows_z.parquet",
    )
    pq.write_table(
        pa.Table.from_pylist([{**window, "consumer_service": "ai-worker", "queue": "q"}]),
        features / "queue_windows_z.parquet",
    )
    (features / "features-manifest.json").write_text(
        json.dumps({"run_id": "run-graph", "window_s": 30, "noise_filter_version": "noise.v1"}),
        encoding="utf-8",
    )
    return telemetry, anomalies, incidents


def test_cli_writes_valid_results_and_is_idempotent(tmp_path, capsys, config):
    telemetry, anomalies, incidents = _artifact(tmp_path)
    out = tmp_path / "results"
    argv = [
        "rca-engine",
        "--incidents",
        str(incidents),
        "--anomalies",
        str(anomalies),
        "--telemetry",
        str(telemetry),
        "--out-root",
        str(out),
    ]
    assert main(argv) == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["incidents"][0]["verdict"] == RANKED
    assert summary["incidents"][0]["top3"][0] == "course"
    result_path = out / "rca-engine" / "run-graph" / "inc-1.json"
    result = json.loads(result_path.read_text(encoding="utf-8"))
    candidates, _ = load_candidate_set(_candidates_path())
    assert schema_errors(result) == [] and ranking_violations(result, candidates) == []
    top = result["ranking"][0]
    assert top["candidate"]["dependency_identity"] == "gateway-course"
    assert top["propagation_path"] == ["course", "gateway"]
    assert result["model"]["graph_ref"].startswith("graph.v1/run-graph/")
    assert (out / "rca-engine" / "graphs" / "run-graph" / "inc-1.json").is_file()
    assert set(result["model"]["inputs"]["features"]["z_tables_sha256"]) == {
        "service_windows_z.parquet",
        "edge_windows_z.parquet",
        "queue_windows_z.parquet",
    }
    timing = json.loads((out / "rca-engine" / "run-graph" / "timings.jsonl").read_text("utf-8"))
    assert timing["incident_id"] == "inc-1" and timing["config_ref"] == config.config_ref()
    before = result_path.read_bytes()
    assert main(argv) == 0  # chạy lại: cùng kết quả, file bất biến không bị từ chối
    assert result_path.read_bytes() == before
    # Cờ ghi đè: config_ref theo tổ hợp, thư mục variant riêng không đụng kết quả cũ.
    override = [*argv[:-2], "--out-root", str(out), "--variant", "w2", "--weights", "A=0.5"]
    override += ["--max-path-length", "3", "--require-supporting-evidence", "false"]
    assert main(override) == 0
    expected = config.with_overrides(
        weights={"A": 0.5}, max_path_length=3, require_supporting_evidence=False
    ).config_ref()
    assert json.loads(capsys.readouterr().out.splitlines()[-1])["config_ref"] == expected
    assert expected != config.config_ref()


def test_cli_rejects_mismatched_inputs(tmp_path, capsys):
    telemetry, anomalies, incidents = _artifact(tmp_path)
    manifest = json.loads((telemetry / "manifest.json").read_text(encoding="utf-8"))
    manifest["run_id"] = "other-run"
    (telemetry / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    code = main(
        [
            "rca-engine",
            "--incidents",
            str(incidents),
            "--anomalies",
            str(anomalies),
            "--telemetry",
            str(telemetry),
            "--out-root",
            str(tmp_path / "results"),
        ]
    )
    assert code == 2 and "other-run" in capsys.readouterr().err
    assert not (tmp_path / "results").exists()


@pytest.mark.parametrize("broken", ["manifest", "z-table", "window", "config"])
def test_cli_refuses_broken_features_or_config(tmp_path, capsys, broken):
    telemetry, anomalies, incidents = _artifact(tmp_path)
    features = telemetry / "features-w30"
    extra = []
    if broken == "manifest":
        (features / "features-manifest.json").unlink()
    elif broken == "z-table":
        (features / "queue_windows_z.parquet").unlink()
    elif broken == "window":
        (features / "features-manifest.json").write_text(
            json.dumps({"run_id": "run-graph", "window_s": 60, "noise_filter_version": "noise.v1"}),
            encoding="utf-8",
        )
    else:
        bad = tmp_path / "bad-config.json"
        bad.write_text(json.dumps({"rca_config_version": "x"}), encoding="utf-8")
        extra = ["--config", str(bad)]
    code = main(
        [
            "rca-engine",
            "--incidents",
            str(incidents),
            "--anomalies",
            str(anomalies),
            "--telemetry",
            str(telemetry),
            "--out-root",
            str(tmp_path / "results"),
            *extra,
        ]
    )
    assert code == 2 and "Lỗi" in capsys.readouterr().err
    assert not (tmp_path / "results").exists()


# --- Ablation ở mức ranker, determinism ---------------------------------------------------


def test_ablation_switches_at_ranker_level(tmp_path, config):
    telemetry, anomalies_path, incidents = _artifact(tmp_path)
    record = load_incident_record(incidents)
    anomalies = load_anomalies(anomalies_path)
    features = telemetry / "features-w30"
    inputs = load_run_inputs(features, telemetry)

    def run(cfg):
        from aiops_training.rca.engine.ranker import run_engine

        return run_engine(
            record.incidents[0],
            anomalies,
            cfg,
            inputs,
            features_dir=features,
            telemetry_dir=telemetry,
        )

    full = run(config)
    assert full.scores.graph_ref and full.evidence.candidates["course"].propagation_path
    no_graph = run(replace(config, components=replace(config.components, graph_enabled=False)))
    assert no_graph.scores.graph_ref is None
    assert all(c.propagation_path == [] for c in no_graph.evidence.candidates.values())
    assert all(v["P"] == 0.0 for v in no_graph.components.values())
    no_time = run(replace(config, components=replace(config.components, temporal_enabled=False)))
    assert all(v["T"] == 0.0 for v in no_time.components.values())
    metrics = run(replace(config, evidence=replace(config.evidence, modalities=("metrics",))))
    # Không có trace: không dựng graph, không item trace/log; A và E giữ nguyên.
    assert metrics.scores.graph_ref is None and "P" in metrics.scores.notes
    kinds = {i["kind"] for c in metrics.evidence.candidates.values() for i in c.items}
    assert kinds <= {"metric"}
    assert {c: v["A"] for c, v in metrics.components.items()} == {
        c: v["A"] for c, v in full.components.items()
    }
    assert {c: v["E"] for c, v in metrics.components.items()} == {
        c: v["E"] for c, v in full.components.items()
    }
    assert any("ablation modality" in note for note in metrics.evidence.notes)
    with_traces = run(
        replace(config, evidence=replace(config.evidence, modalities=("metrics", "traces")))
    )
    assert with_traces.scores.graph_ref == full.scores.graph_ref
    assert any(
        i["kind"] == "trace" for c in with_traces.evidence.candidates.values() for i in c.items
    )


def test_ranking_is_deterministic_and_float_noise_ties(config):
    cfg = with_ranker(config, require_supporting_evidence=False)
    values = {"course": {"A": 0.1, "T": 0.2}, "identity": {"A": 0.3}, "media": {"T": 0.3}}
    weights = {"A": 1.0, "T": 1.0, "P": 0.0, "E": 0.0, "V": 0.0}
    cfg = with_ranker(cfg, weights=weights)
    first = rank_incident(scores_for(config, values), evidence_for(config), cfg, INCIDENT)
    # 0,1 + 0,2 = 0,30000000000000004: làm tròn 9 chữ số rồi hòa theo thứ tự candidate.
    assert [s for s, _ in first.order[:3]] == ["identity", "course", "media"]
    reordered = dict(reversed(list(scores_for(config, values).values.items())))
    scores = scores_for(config, values)
    scores.values = reordered
    again = rank_incident(scores, evidence_for(config), cfg, INCIDENT)
    assert again.order == first.order
