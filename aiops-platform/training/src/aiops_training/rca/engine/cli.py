"""Lệnh `rca-engine` của `aiops-training`: chạy RCA engine "Hướng 1" trên mọi incident của một run,
ghi `RcaIncidentResult` vào `<out-root>/<variant>/<run_id>/` (cùng bố cục với baseline)."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

from ...graph.build import GraphError
from ..baselines import BaselineError, check_inputs, load_anomalies, load_incident_record
from ..results import ResultStoreError, write_result
from .config import DEFAULT_ENGINE_CONFIG, EngineConfigError, load_engine_config
from .evidence import load_run_inputs
from .ranker import NAME, run_engine, to_result

COMMANDS = ("rca-engine",)


def register(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("rca-engine", help="RCA engine Hướng 1 trên incident của một run")
    parser.add_argument("--incidents", type=Path, required=True, help="incidents-<detector>.json")
    parser.add_argument(
        "--anomalies", type=Path, required=True, help="anomalies-<detector>.parquet cùng detector"
    )
    parser.add_argument("--telemetry", type=Path, required=True, help="Thư mục export của run")
    parser.add_argument(
        "--features", type=Path, help="Thư mục feature 30 s (mặc định <telemetry>/features-w30)"
    )
    parser.add_argument("--config", type=Path, default=DEFAULT_ENGINE_CONFIG)
    parser.add_argument("--out-root", type=Path, required=True, help="Ví dụ results/")
    parser.add_argument("--variant", default=NAME, help="Tên thư mục analysis variant")
    parser.add_argument("--created-at", help="Mặc định generated_at của incident record")


def _check(args: argparse.Namespace, record, anomalies, features: Path, config) -> None:
    """Kiểm mọi điều kiện trước khi ghi kết quả nào (không để lại kết quả dở dang)."""
    check_inputs(record, anomalies, NAME)
    if record.window_seconds is not None and config.components.lookback_seconds < float(
        record.window_seconds
    ):
        raise BaselineError("lookback_seconds nhỏ hơn độ dài cửa sổ của incident record")
    manifest = features / "features-manifest.json"
    if manifest.is_file():
        feature_run = json.loads(manifest.read_text(encoding="utf-8")).get("run_id")
        if feature_run != record.run_id:
            raise BaselineError(f"Feature của {feature_run}, incident của {record.run_id}")
    telemetry_manifest = args.telemetry / "manifest.json"
    if not telemetry_manifest.is_file():
        raise BaselineError(f"Thiếu {telemetry_manifest}")
    telemetry_run = json.loads(telemetry_manifest.read_text(encoding="utf-8")).get("run_id")
    if telemetry_run != record.run_id:
        raise BaselineError(f"Telemetry của {telemetry_run}, incident của {record.run_id}")


def _run(args: argparse.Namespace) -> int:
    config = load_engine_config(args.config)
    record = load_incident_record(args.incidents)
    anomalies = load_anomalies(args.anomalies)
    features = args.features or args.telemetry / "features-w30"
    created_at = args.created_at or record.generated_at
    if not created_at:
        raise BaselineError("Incident record không có generated_at: truyền --created-at")
    _check(args, record, anomalies, features, config)
    inputs = load_run_inputs(features, args.telemetry)
    lineage = {
        "telemetry_manifest_sha256": hashlib.sha256(
            (args.telemetry / "manifest.json").read_bytes()
        ).hexdigest()
    }
    root = args.out_root / args.variant
    summary = []
    for incident in record.incidents:
        started = time.perf_counter()
        run = run_engine(
            incident,
            anomalies,
            config,
            inputs,
            features_dir=features,
            telemetry_dir=args.telemetry,
            graph_out=root / "graphs" / record.run_id / f"{incident.incident_id}.json",
        )
        result = to_result(
            run,
            record,
            anomalies,
            config,
            telemetry_dir=args.telemetry,
            created_at=created_at,
            inputs=lineage,
        )
        write_result(result, root)
        summary.append(
            {
                "incident_id": incident.incident_id,
                "verdict": result["verdict"],
                "reason": run.verdict_reason,
                "top3": [entry["candidate"]["service"] for entry in result["ranking"][:3]],
                "seconds": round(time.perf_counter() - started, 3),
            }
        )
    print(
        json.dumps(
            {"run_id": record.run_id, "config_ref": config.config_ref(), "incidents": summary},
            ensure_ascii=False,
        )
    )
    return 0


def dispatch(args: argparse.Namespace) -> int:
    try:
        return _run(args)
    except (BaselineError, EngineConfigError, ResultStoreError, GraphError) as error:
        print(f"Lỗi: {error}", file=sys.stderr)
        return 2
