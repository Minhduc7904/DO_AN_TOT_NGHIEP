"""Engine, graph và baseline khi artifact thiếu một modality (artifact suy giảm E3, task-07).

Từ review task-06: các consumer từng dừng khi file của modality vắng mặt. Modality khai
`filtered_by_degradation` thì phương pháp bỏ luật của modality đó, không điền 0, ghi modality thiếu
vào lineage telemetry; file vắng mặt mà manifest không khai thì vẫn là lỗi.
"""

from __future__ import annotations

import json
from pathlib import Path

import pyarrow.parquet as pq
import pytest
from test_graph import Trace, _metric_rows, _write_artifact
from test_rca_baselines import SCENARIO, write_anomalies, write_record
from test_rca_manual import _record, red_rows, sync_trace
from test_rca_manual import incident as manual_incident
from test_rca_simplerca import _scenario
from test_rca_simplerca import incident as simplerca_incident

from aiops_training.cli import main
from aiops_training.graph.build import build_graph
from aiops_training.graph.config import DEFAULT_GRAPH_CONFIG, DEFAULT_OWNER_MAP, load_graph_config
from aiops_training.graph.ownership import load_owner_map
from aiops_training.rca.baro import load_baro_config, unavailable_run
from aiops_training.rca.baro import to_result as baro_result
from aiops_training.rca.baselines import (
    GRAPH_AWARE,
    MAX_ANOMALY,
    load_anomalies,
    load_baseline_config,
    load_incident_record,
    run_baseline,
)
from aiops_training.rca.baselines import to_result as baseline_result
from aiops_training.rca.engine.components import compute_components
from aiops_training.rca.engine.config import load_engine_config
from aiops_training.rca.manual import TRACE, load_manual_config, run_manual
from aiops_training.rca.manual import to_result as manual_result
from aiops_training.rca.schema import schema_errors
from aiops_training.rca.simplerca import load_simplerca_config, run_simplerca
from aiops_training.telemetry.availability import (
    DROPPED_TRACE_FLAG,
    unavailable_modalities,
    undeclared_missing,
)
from aiops_training.telemetry.schema import LOG_SCHEMA, METRIC_SCHEMA, to_table

FILES = {"metrics": "metrics.parquet", "traces": "spans.parquet", "logs": "logs.parquet"}


def drop(telemetry: Path, modality: str, declare: bool = True) -> Path:
    """Bỏ file của modality; `declare` thì manifest ghi `filtered_by_degradation`."""
    (telemetry / FILES[modality]).unlink(missing_ok=True)
    if declare:
        path = telemetry / "manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest.setdefault("modality_availability", {})[modality] = "filtered_by_degradation"
        path.write_text(json.dumps(manifest), encoding="utf-8")
    return telemetry


def _traffic(tmp_path: Path) -> Path:
    traces = []
    for index in range(4):
        trace = Trace(at=420.0 + index * 10)
        trace.call(trace.span("gateway", "server"), "course")
        traces.append(trace)
    metrics = _metric_rows(
        [("gateway", "gateway-course", "GET", [float(min(i, 90)) for i in range(121)])]
    )
    return _write_artifact(tmp_path / "telemetry", traces, metrics)


def test_unavailable_modalities_reads_manifest_and_files(tmp_path):
    telemetry = _traffic(tmp_path)
    # logs.parquet chưa từng có trong artifact dựng tay và manifest không khai: không phải modality
    # thiếu có chủ đích, mà là file vắng mặt chưa khai (caller xử lý như trước).
    assert unavailable_modalities(telemetry) == []
    assert undeclared_missing(telemetry) == ["logs"]
    drop(telemetry, "metrics")
    assert unavailable_modalities(telemetry) == ["metrics"]
    assert undeclared_missing(telemetry) == ["logs"]


def test_graph_builds_from_spans_when_metrics_filtered(tmp_path):
    telemetry = drop(_traffic(tmp_path), "metrics")
    graph = build_graph(
        telemetry, load_graph_config(DEFAULT_GRAPH_CONFIG), load_owner_map(DEFAULT_OWNER_MAP)
    )
    assert graph["inputs"]["metrics.parquet"] is None
    assert any(edge["source"] == "gateway" for edge in graph["edges"])
    # Thiếu file metric mà manifest không khai: vẫn là lỗi.
    plain = _traffic(tmp_path / "plain")
    (plain / "metrics.parquet").unlink()
    with pytest.raises(Exception, match="metrics.parquet"):
        build_graph(
            plain, load_graph_config(DEFAULT_GRAPH_CONFIG), load_owner_map(DEFAULT_OWNER_MAP)
        )


def _baseline_inputs(tmp_path: Path):
    anomalies = load_anomalies(write_anomalies(tmp_path / "anomalies-fused.parquet", SCENARIO))
    record = load_incident_record(write_record(tmp_path / "inc.json", anomalies.path))
    return record, anomalies


def test_graph_aware_without_traces_equals_max_anomaly(tmp_path):
    record, anomalies = _baseline_inputs(tmp_path)
    config = load_baseline_config()
    telemetry = drop(_traffic(tmp_path), "traces")
    incident = record.incidents[0]
    aware = run_baseline(GRAPH_AWARE, incident, anomalies, config, telemetry_dir=telemetry)
    plain = run_baseline(MAX_ANOMALY, incident, anomalies, config)
    assert aware.graph_ref is None and aware.ranking == plain.ranking
    result = baseline_result(
        aware, record, anomalies, config, telemetry_dir=telemetry, created_at="2026-11-30T12:00:00Z"
    )
    assert result["model"]["inputs"]["telemetry"]["unavailable_modalities"] == ["traces"]
    plain_result = baseline_result(
        plain, record, anomalies, config, telemetry_dir=None, created_at="2026-11-30T12:00:00Z"
    )
    assert "telemetry" not in plain_result["model"]["inputs"]
    # Thiếu metric nhưng còn trace: graph dựng từ span, modality thiếu vẫn được ghi.
    no_metrics = drop(_traffic(tmp_path / "m"), "metrics")
    aware = run_baseline(GRAPH_AWARE, incident, anomalies, config, telemetry_dir=no_metrics)
    assert aware.graph_ref is not None and aware.unavailable_modalities == ["metrics"]
    # Thiếu file trace mà manifest không khai: vẫn là lỗi như trước.
    broken = _traffic(tmp_path / "b")
    (broken / "spans.parquet").unlink()
    with pytest.raises(Exception, match="spans.parquet"):
        run_baseline(GRAPH_AWARE, incident, anomalies, config, telemetry_dir=broken)


def test_engine_builds_no_graph_without_traces(tmp_path):
    record, anomalies = _baseline_inputs(tmp_path)
    telemetry = drop(_traffic(tmp_path), "traces")
    scores = compute_components(
        record.incidents[0],
        anomalies,
        load_engine_config(),
        features_dir=None,
        telemetry_dir=telemetry,
    )
    assert scores.graph is None
    assert "không có graph" in scores.notes["P"]


def test_manual_without_traces_uses_dashboard_and_without_anything_is_insufficient(tmp_path):
    config = load_manual_config()
    metrics = [
        *red_rows("media", "2xx", [float(i * 10) for i in range(121)]),
        *red_rows("media", "5xx", [float(i * 5) for i in range(121)]),
    ]
    telemetry = _write_artifact(tmp_path / "t", [sync_trace(420.0, slow=3.0)], [])
    pq.write_table(to_table(metrics, METRIC_SCHEMA), telemetry / "metrics.parquet")
    drop(telemetry, "traces")
    run = run_manual(manual_incident(), telemetry, config)
    assert TRACE not in [step["kind"] for step in run.steps] and run.fallback
    result = manual_result(run, _record(), config, "2026-11-30T12:00:00Z")
    assert result["verdict"] == "ranked"
    assert result["ranking"][0]["candidate"]["service"] == "media"
    # Không trace, không metric: không còn căn cứ.
    drop(telemetry, "metrics")
    run = run_manual(manual_incident(), telemetry, config)
    result = manual_result(run, _record(), config, "2026-11-30T12:00:00Z")
    assert result["verdict"] == "insufficient_evidence" and result["ranking"] == []
    assert schema_errors(result) == []


def test_manual_cli_accepts_declared_missing_file_only(tmp_path, capsys):
    record, _ = _baseline_inputs(tmp_path)
    telemetry = _write_artifact(tmp_path / "t", [sync_trace(420.0)], [])
    path = tmp_path / "inc.json"
    args = ["base-manual-auto", "--incidents", str(path), "--telemetry", str(telemetry)]
    args += ["--out-root", str(tmp_path / "results"), "--created-at", "2026-11-30T12:00:00Z"]
    # Manifest dựng tay khác run_id của record: chỉnh cho khớp.
    manifest = json.loads((telemetry / "manifest.json").read_text())
    manifest["run_id"] = record.run_id
    (telemetry / "manifest.json").write_text(json.dumps(manifest))
    drop(telemetry, "traces", declare=False)
    assert main(args) == 2
    assert "spans.parquet" in capsys.readouterr().err
    drop(telemetry, "traces")
    assert main(args) == 0
    capsys.readouterr()
    result = json.loads(
        next((tmp_path / "results" / "base-manual-auto").rglob("inc-*.json")).read_text()
    )
    assert result["model"]["inputs"]["telemetry"]["unavailable_modalities"] == ["traces"]


def test_simplerca_drops_trace_rule_and_dangling_trace_links(tmp_path):
    config = load_simplerca_config()
    telemetry, features = _scenario(tmp_path)
    base = run_simplerca(simplerca_incident(), telemetry, features, config)
    assert any(a["modality"] == "traces" for a in base.alerts["media"])
    # Log của course trỏ tới trace đã bị trace_keep bỏ: không giữ tham chiếu mở.
    logs = pq.read_table(telemetry / "logs.parquet").to_pylist()
    for row in logs:
        row["quality_flags"] = [DROPPED_TRACE_FLAG]
    pq.write_table(to_table(logs, LOG_SCHEMA), telemetry / "logs.parquet")
    flagged = run_simplerca(simplerca_incident(), telemetry, features, config)
    log_alert = next(a for a in flagged.alerts["course"] if a["modality"] == "logs")
    assert log_alert["trace_id"] is None and log_alert["span_id"] is None
    # Không còn trace: luật trace không phát, log không trỏ trace.
    drop(telemetry, "traces")
    run = run_simplerca(simplerca_incident(), telemetry, features, config)
    assert not any(a["modality"] == "traces" for alerts in run.alerts.values() for a in alerts)
    assert all(
        a["trace_id"] is None
        for alerts in run.alerts.values()
        for a in alerts
        if a["modality"] == "logs"
    )


def test_baro_without_metrics_is_insufficient(tmp_path):
    record, _ = _baseline_inputs(tmp_path)
    run = unavailable_run(record.incidents[0], "metric không dùng được")
    result = baro_result(run, record, load_baro_config(), "2026-11-30T12:00:00Z", {"telemetry": {}})
    assert result["verdict"] == "insufficient_evidence" and result["ranking"] == []
    assert result["model"]["insufficient_reason"] == "metric không dùng được"
    assert schema_errors(result) == []


def test_baro_cli_with_filtered_metrics(tmp_path, capsys):
    pytest.importorskip("RCAEval")
    record, _ = _baseline_inputs(tmp_path)
    telemetry = _write_artifact(tmp_path / "t", [], [])
    manifest = json.loads((telemetry / "manifest.json").read_text())
    manifest["run_id"] = record.run_id
    (telemetry / "manifest.json").write_text(json.dumps(manifest))
    drop(telemetry, "metrics")
    out = tmp_path / "results"
    args = ["baro", "--incidents", str(tmp_path / "inc.json"), "--telemetry", str(telemetry)]
    assert main([*args, "--out-root", str(out), "--created-at", "2026-11-30T12:00:00Z"]) == 0
    capsys.readouterr()
    results = sorted((out / "baro").rglob("inc-*.json"))
    assert results
    for path in results:
        result = json.loads(path.read_text())
        assert result["verdict"] == "insufficient_evidence"
        assert "metric" in result["model"]["insufficient_reason"]
        assert result["model"]["inputs"]["telemetry"]["unavailable_modalities"] == ["metrics"]


def test_full_artifact_lineage_has_no_unavailable_key(tmp_path):
    from aiops_training.rca.manual import telemetry_lineage

    telemetry = _traffic(tmp_path)
    pq.write_table(to_table([], LOG_SCHEMA), telemetry / "logs.parquet")
    lineage, _ = telemetry_lineage(telemetry, "run-graph")
    assert "unavailable_modalities" not in lineage


def test_unavailable_constant_is_shared():
    from aiops_training.rca.engine import evidence
    from aiops_training.telemetry import availability

    assert evidence.UNAVAILABLE is availability.UNAVAILABLE


def test_manual_full_artifact_with_empty_dashboard_stays_ranked(tmp_path):
    """Artifact đầy đủ (không modality nào thiếu), không phiếu, dashboard rỗng: hành vi cũ (ranked
    theo tie-break), không đổi thành insufficient_evidence."""
    config = load_manual_config()
    telemetry = _write_artifact(tmp_path / "t", [sync_trace(420.0, slow=0.1)], [])
    run = run_manual(manual_incident(), telemetry, config)
    assert run.fallback and run.dashboard == {}
    result = manual_result(run, _record(), config, "2026-11-30T12:00:00Z")
    assert result["verdict"] == "ranked" and len(result["ranking"]) == len(config.candidates.order)
