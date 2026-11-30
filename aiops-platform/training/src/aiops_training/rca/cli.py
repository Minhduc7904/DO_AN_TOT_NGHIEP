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
from .results import ResultStoreError, write_result

COMMANDS = ("rca-baselines",)


def register(sub: argparse._SubParsersAction) -> None:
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


def dispatch(args: argparse.Namespace) -> int:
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
