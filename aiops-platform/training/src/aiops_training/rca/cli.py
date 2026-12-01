"""Lệnh `rca-baselines` của `aiops-training`: chạy baseline RCA nội bộ và ngưỡng tĩnh trên mọi
incident của một run, ghi `RcaIncidentResult` vào `<out-root>/<baseline>/<run_id>/`."""

from __future__ import annotations

import argparse
import hashlib
import json
import resource
import sys
import time
from pathlib import Path

from ..graph.build import GraphError
from ..telemetry.availability import availability, is_unavailable
from .baro import (
    DEFAULT_BARO_CONFIG,
    export_matrix,
    load_baro_config,
    require_rcaeval,
    run_incident,
    unavailable_run,
)
from .baro import NAME as BARO_NAME
from .baro import to_result as baro_result
from .baselines import (
    BASELINES,
    DEFAULT_RCA_BASELINES_CONFIG,
    GRAPH_AWARE,
    STATIC_THRESHOLD,
    BaselineError,
    check_inputs,
    check_lookback,
    load_anomalies,
    load_baseline_config,
    load_incident_record,
    run_baseline,
    to_result,
)
from .manual import DEFAULT_MANUAL_CONFIG, load_manual_config, run_manual, telemetry_lineage
from .manual import NAME as MANUAL_NAME
from .manual import to_result as manual_result
from .results import ResultStoreError, write_result
from .simplerca import DEFAULT_SIMPLERCA_CONFIG, METRIC_RULES, load_simplerca_config, run_simplerca
from .simplerca import NAME as SIMPLERCA_NAME
from .simplerca import to_result as simplerca_result

COMMANDS = ("rca-baselines", "base-manual-auto", "simplerca", "baro")


def register(sub: argparse._SubParsersAction) -> None:
    _register_manual(sub)
    _register_simplerca(sub)
    _register_baro(sub)
    parser = sub.add_parser(
        "rca-baselines", help="Baseline RCA nội bộ và ngưỡng tĩnh trên incident của một run"
    )
    parser.add_argument("--incidents", type=Path, required=True, help="incidents-<detector>.json")
    parser.add_argument(
        "--anomalies", type=Path, required=True, help="anomalies-<detector>.parquet cùng detector"
    )
    parser.add_argument(
        "--static-anomalies", type=Path, help="anomalies-static.parquet (baseline ngưỡng tĩnh)"
    )
    parser.add_argument("--telemetry", type=Path, help="Thư mục export của run (graph, quality)")
    parser.add_argument(
        "--baseline", action="append", choices=BASELINES, help="Lặp lại; mặc định cả bốn"
    )
    parser.add_argument("--config", type=Path, default=DEFAULT_RCA_BASELINES_CONFIG)
    parser.add_argument("--out-root", type=Path, required=True, help="Ví dụ results/")
    parser.add_argument(
        "--variant-suffix",
        default="",
        help="Thêm vào tên thư mục variant; giá trị bắt đầu bằng '-' viết --variant-suffix=-w0",
    )
    parser.add_argument("--lookback-seconds", type=float)
    parser.add_argument("--max-path-length", type=int)
    parser.add_argument("--propagation-weight", type=float)
    parser.add_argument("--graph-window-seconds", type=float)
    parser.add_argument(
        "--created-at",
        help="Mặc định generated_at của incident record: kết quả tái lập được, file bất biến "
        "không bị từ chối khi chạy lại (không phải thời điểm chạy RCA)",
    )


def _register_manual(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser(
        "base-manual-auto", help="Baseline thủ công tự động trên incident của một run (E4)"
    )
    parser.add_argument("--incidents", type=Path, required=True, help="incidents-<detector>.json")
    parser.add_argument("--telemetry", type=Path, required=True, help="Thư mục export của run")
    parser.add_argument("--config", type=Path, default=DEFAULT_MANUAL_CONFIG)
    parser.add_argument("--out-root", type=Path, required=True, help="Ví dụ results/")
    parser.add_argument("--variant", default=MANUAL_NAME, help="Tên thư mục analysis variant")
    parser.add_argument("--lookback-seconds", type=float)
    parser.add_argument("--slow-threshold-ms", type=float)
    parser.add_argument("--max-traces", type=int)
    parser.add_argument("--confirm-votes", type=int)
    parser.add_argument("--dominant-fraction", type=float)
    parser.add_argument("--created-at", help="Mặc định generated_at của incident record")


def _run_manual(args: argparse.Namespace) -> int:
    config = load_manual_config(args.config).with_overrides(
        lookback_seconds=args.lookback_seconds,
        slow_threshold_ms=args.slow_threshold_ms,
        max_traces=args.max_traces,
        confirm_votes=args.confirm_votes,
        dominant_fraction=args.dominant_fraction,
    )
    record = load_incident_record(args.incidents)
    created_at = args.created_at or record.generated_at
    if not created_at:
        raise BaselineError("Incident record không có generated_at: truyền --created-at")
    # File vắng mặt chỉ chấp nhận khi manifest khai modality đó không dùng được (artifact suy giảm).
    declared = availability(args.telemetry)
    for modality, name in (("traces", "spans.parquet"), ("metrics", "metrics.parquet")):
        if not (args.telemetry / name).is_file() and not is_unavailable(declared.get(modality)):
            raise BaselineError(f"Thiếu {args.telemetry / name}")
    telemetry, time_start = telemetry_lineage(args.telemetry, record.run_id)
    root = args.out_root / args.variant
    timings = []
    for incident in record.incidents:
        started = time.perf_counter()
        run = run_manual(incident, args.telemetry, config, time_start)
        seconds = time.perf_counter() - started
        result = manual_result(run, record, config, created_at, telemetry)
        write_result(result, root)
        timings.append(
            {
                "incident_id": incident.incident_id,
                "T_base_seconds": round(seconds, 4),
                "config_ref": config.config_ref(),
                **{
                    key: result["operation_log"][key]
                    for key in ("N_trace", "N_metric_query", "N_log_query")
                },
            }
        )
    write_timings(root / record.run_id / "timings.jsonl", timings)
    print(json.dumps({"run_id": record.run_id, "incidents": timings}, ensure_ascii=False))
    return 0


def write_timings(path: Path, timings: list[dict]) -> None:
    """Một dòng cho mỗi (incident, config_ref): chạy lại thay dòng cũ, không cộng dồn."""
    if not timings:
        return
    keys = {(entry["incident_id"], entry["config_ref"]) for entry in timings}
    kept = []
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            entry = json.loads(line)
            if (entry.get("incident_id"), entry.get("config_ref")) not in keys:
                kept.append(entry)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(
            json.dumps(entry, ensure_ascii=False) + "\n"
            for entry in sorted(
                [*kept, *timings], key=lambda item: (item["incident_id"], item["config_ref"])
            )
        ),
        encoding="utf-8",
    )


def _register_baro(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("baro", help="BARO (RCAEval) trên incident của một run")
    parser.add_argument("--incidents", type=Path, required=True, help="incidents-<detector>.json")
    parser.add_argument("--telemetry", type=Path, required=True, help="Thư mục export của run")
    parser.add_argument("--config", type=Path, default=DEFAULT_BARO_CONFIG)
    parser.add_argument("--out-root", type=Path, required=True, help="Ví dụ results/")
    parser.add_argument("--variant", default=BARO_NAME, help="Tên thư mục analysis variant")
    parser.add_argument("--pre-seconds", type=float)
    parser.add_argument("--post-seconds", type=float, help="Mặc định bằng --pre-seconds nếu có")
    parser.add_argument("--created-at", help="Mặc định generated_at của incident record")


def _run_baro(args: argparse.Namespace) -> int:
    require_rcaeval()
    # Đoạn sau theo đoạn trước khi chỉ truyền --pre-seconds (RCAEval có một --length cho hai phía).
    post = args.post_seconds if args.post_seconds is not None else args.pre_seconds
    config = load_baro_config(args.config).with_overrides(
        pre_seconds=args.pre_seconds, post_seconds=post
    )
    record = load_incident_record(args.incidents)
    created_at = args.created_at or record.generated_at
    if not created_at:
        raise BaselineError("Incident record không có generated_at: truyền --created-at")
    metrics_unavailable = is_unavailable(availability(args.telemetry).get("metrics"))
    if not (args.telemetry / "metrics.parquet").is_file() and not metrics_unavailable:
        raise BaselineError(f"Thiếu {args.telemetry / 'metrics.parquet'}")
    telemetry, time_start = telemetry_lineage(args.telemetry, record.run_id)
    if time_start is None:
        raise BaselineError(f"{args.telemetry / 'manifest.json'} không có time_start")
    started = time.perf_counter()
    # BARO chỉ dùng metric: metric không dùng được (artifact suy giảm) thì mọi incident là
    # insufficient_evidence, vẫn nằm trong mẫu số (protocol mục 13.1, 13.5).
    matrix = (
        None
        if metrics_unavailable
        else export_matrix(args.telemetry, config.candidates, config.step_seconds)
    )
    matrix_seconds = time.perf_counter() - started
    root = args.out_root / args.variant
    timings = []
    summary = []
    for incident in record.incidents:
        started = time.perf_counter()
        run = (
            unavailable_run(incident, "metric không dùng được (modality_availability)")
            if matrix is None
            else run_incident(incident, matrix, config, time_start, record.incidents)
        )
        seconds = time.perf_counter() - started
        result = baro_result(run, record, config, created_at, {"telemetry": telemetry})
        write_result(result, root)
        timings.append(
            {
                "incident_id": incident.incident_id,
                "T_base_seconds": round(seconds, 4),
                "matrix_seconds": round(matrix_seconds, 4),
                "config_ref": config.config_ref(),
            }
        )
        summary.append(
            {
                "incident_id": incident.incident_id,
                "verdict": result["verdict"],
                "top": result["ranking"][0]["candidate"]["service"] if result["ranking"] else None,
            }
        )
    write_timings(root / record.run_id / "timings.jsonl", timings)
    print(
        json.dumps(
            {
                "run_id": record.run_id,
                "columns": len(matrix.columns) if matrix is not None else 0,
                "matrix_seconds": round(matrix_seconds, 2),
                "max_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
                "incidents": summary,
            },
            ensure_ascii=False,
        )
    )
    return 0


def _register_simplerca(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser(
        "simplerca", help="SimpleRCA (Fang et al. 2025) trên incident của một run"
    )
    parser.add_argument("--incidents", type=Path, required=True, help="incidents-<detector>.json")
    parser.add_argument("--telemetry", type=Path, required=True, help="Thư mục export của run")
    parser.add_argument(
        "--features", type=Path, help="Bảng feature 30 s (mặc định <telemetry>/features-w30)"
    )
    parser.add_argument("--config", type=Path, default=DEFAULT_SIMPLERCA_CONFIG)
    parser.add_argument("--out-root", type=Path, required=True, help="Ví dụ results/")
    parser.add_argument("--variant", default=SIMPLERCA_NAME, help="Tên thư mục analysis variant")
    parser.add_argument("--k-sigma", type=float)
    parser.add_argument("--m", type=float)
    parser.add_argument("--reference-seconds", type=float)
    parser.add_argument("--metric-rule", choices=METRIC_RULES)
    parser.add_argument("--created-at", help="Mặc định generated_at của incident record")


def _run_simplerca(args: argparse.Namespace) -> int:
    config = load_simplerca_config(args.config).with_overrides(
        k_sigma=args.k_sigma,
        m=args.m,
        reference_seconds=args.reference_seconds,
        metric_rule=args.metric_rule,
    )
    record = load_incident_record(args.incidents)
    created_at = args.created_at or record.generated_at
    if not created_at:
        raise BaselineError("Incident record không có generated_at: truyền --created-at")
    telemetry, _ = telemetry_lineage(args.telemetry, record.run_id)
    features = args.features or args.telemetry / "features-w30"
    manifest = features / "features-manifest.json"
    if not manifest.is_file():
        raise BaselineError(f"Thiếu {manifest}: chạy features --window-s 30 trước")
    feature_manifest = json.loads(manifest.read_text(encoding="utf-8"))
    feature_run = feature_manifest.get("run_id")
    if feature_run != record.run_id:
        raise BaselineError(f"Feature của {feature_run}, incident của {record.run_id}: khác run")
    if feature_manifest.get("window_s") != config.feature_window_s or (
        feature_manifest.get("noise_filter_version") != config.noise_filter_version
    ):
        raise BaselineError(
            f"{features}: cần feature {config.feature_window_s} s, {config.noise_filter_version} "
            f"(có {feature_manifest.get('window_s')} s, "
            f"{feature_manifest.get('noise_filter_version')})"
        )
    inputs = {
        "telemetry": telemetry,
        "features_manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
        "features_sha256": {
            name: hashlib.sha256((features / f"{name}.parquet").read_bytes()).hexdigest()
            for name in ("service_windows", "edge_windows", "queue_windows")
            if (features / f"{name}.parquet").is_file()
        },
    }
    root = args.out_root / args.variant
    summary = []
    for incident in record.incidents:
        run = run_simplerca(incident, args.telemetry, features, config, record.incidents)
        result = simplerca_result(run, record, config, created_at, inputs)
        write_result(result, root)
        summary.append(
            {
                "incident_id": incident.incident_id,
                "verdict": result["verdict"],
                "top": result["ranking"][0]["candidate"]["service"] if result["ranking"] else None,
                "alerts": {service: len(items) for service, items in sorted(run.alerts.items())},
            }
        )
    print(json.dumps({"run_id": record.run_id, "incidents": summary}, ensure_ascii=False))
    return 0


def dispatch(args: argparse.Namespace) -> int:
    if args.command == "baro":
        try:
            return _run_baro(args)
        except (BaselineError, ResultStoreError) as error:
            print(f"Lỗi: {error}", file=sys.stderr)
            return 2
    if args.command == "simplerca":
        try:
            return _run_simplerca(args)
        except (BaselineError, ResultStoreError) as error:
            print(f"Lỗi: {error}", file=sys.stderr)
            return 2
    if args.command == "base-manual-auto":
        try:
            return _run_manual(args)
        except (BaselineError, ResultStoreError) as error:
            print(f"Lỗi: {error}", file=sys.stderr)
            return 2
    try:
        config = load_baseline_config(args.config).with_overrides(
            lookback_seconds=args.lookback_seconds,
            max_path_length=args.max_path_length,
            propagation_weight=args.propagation_weight,
            graph_window_seconds=args.graph_window_seconds,
        )
        record = load_incident_record(args.incidents)
        anomalies = load_anomalies(args.anomalies)
        static = load_anomalies(args.static_anomalies) if args.static_anomalies else None
        created_at = args.created_at or record.generated_at
        if not created_at:
            raise BaselineError("Incident record không có generated_at: truyền --created-at")
        names = args.baseline or list(BASELINES)
        # Kiểm mọi điều kiện trước khi ghi kết quả nào (không để lại kết quả dở dang).
        check_lookback(record, config)
        for name in names:
            source = static if name == STATIC_THRESHOLD else anomalies
            if source is None:
                raise BaselineError("Baseline ngưỡng tĩnh cần --static-anomalies")
            check_inputs(record, source, name)
            if (
                name == GRAPH_AWARE
                and args.telemetry is None
                and config.parameters(GRAPH_AWARE)["propagation_weight"] > 0
            ):
                raise BaselineError("Graph-aware simple cần --telemetry để dựng graph")
        summary = {}
        for name in names:
            source = static if name == STATIC_THRESHOLD else anomalies
            variant = f"{name}{args.variant_suffix}"
            root = args.out_root / variant
            started = time.perf_counter()
            for incident in record.incidents:
                graph_out = (
                    root / "graphs" / record.run_id / f"{incident.incident_id}.json"
                    if name == GRAPH_AWARE
                    else None
                )
                run = run_baseline(
                    name,
                    incident,
                    source,
                    config,
                    telemetry_dir=args.telemetry,
                    graph_out=graph_out,
                )
                result = to_result(
                    run,
                    record,
                    source,
                    config,
                    telemetry_dir=args.telemetry,
                    created_at=created_at,
                )
                write_result(result, root)
            summary[variant] = {
                "incidents": len(record.incidents),
                "seconds": round(time.perf_counter() - started, 3),
                "config_ref": config.config_ref(name),
            }
        print(json.dumps({"run_id": record.run_id, "baselines": summary}, ensure_ascii=False))
        return 0
    except (BaselineError, ResultStoreError, GraphError) as error:
        print(f"Lỗi: {error}", file=sys.stderr)
        return 2
