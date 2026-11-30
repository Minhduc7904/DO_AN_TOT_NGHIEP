"""Lệnh `rca-baselines` của `aiops-training`: chạy baseline RCA nội bộ và ngưỡng tĩnh trên mọi
incident của một run, ghi `RcaIncidentResult` vào `<out-root>/<baseline>/<run_id>/`."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from ..graph.build import GraphError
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

COMMANDS = ("rca-baselines", "base-manual-auto")


def register(sub: argparse._SubParsersAction) -> None:
    _register_manual(sub)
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
    for name in ("spans.parquet", "metrics.parquet"):
        if not (args.telemetry / name).is_file():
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
    if timings:
        # Một dòng cho mỗi (incident, config_ref): chạy lại thay dòng cũ, không cộng dồn.
        path = root / record.run_id / "timings.jsonl"
        keys = {(entry["incident_id"], entry["config_ref"]) for entry in timings}
        kept = []
        if path.is_file():
            for line in path.read_text(encoding="utf-8").splitlines():
                entry = json.loads(line)
                if (entry.get("incident_id"), entry.get("config_ref")) not in keys:
                    kept.append(entry)
        path.write_text(
            "".join(
                json.dumps(entry, ensure_ascii=False) + "\n"
                for entry in sorted(
                    [*kept, *timings], key=lambda item: (item["incident_id"], item["config_ref"])
                )
            ),
            encoding="utf-8",
        )
    print(json.dumps({"run_id": record.run_id, "incidents": timings}, ensure_ascii=False))
    return 0


def dispatch(args: argparse.Namespace) -> int:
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
