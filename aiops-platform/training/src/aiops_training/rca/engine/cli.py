"""Lệnh `rca-engine` của `aiops-training`: chạy RCA engine "Hướng 1" trên mọi incident của một run,
ghi `RcaIncidentResult` vào `<out-root>/<variant>/<run_id>/` (cùng bố cục với baseline) kèm
`timings.jsonl` (thời gian phân tích mỗi incident, đọc bởi harness cho E4/RQ5)."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any

from ...anomaly.signals import Z_FILES
from ...graph.build import GraphError, write_graph
from ..baselines import BaselineError, check_inputs, load_anomalies, load_incident_record
from ..cli import write_timings
from ..manual import telemetry_lineage
from ..results import ResultStoreError, write_result
from .config import (
    COMPONENT_KEYS,
    DEFAULT_ENGINE_CONFIG,
    EXPLAINING_EDGE_TYPES,
    EngineConfig,
    EngineConfigError,
    load_engine_config,
)
from .evidence import load_run_inputs
from .ranker import NAME, run_engine, to_result

COMMANDS = ("rca-engine",)
FEATURE_WINDOW_S = 30
NOISE_FILTER_VERSION = "noise.v1"


def _pairs(text: str, keys: tuple[str, ...], flag: str) -> dict[str, float]:
    """`K=v,K=v` → dict; khóa phải thuộc `keys`."""
    values: dict[str, float] = {}
    for part in text.split(","):
        key, sep, value = part.partition("=")
        if not sep or key.strip() not in keys:
            raise EngineConfigError(f"{flag}: '{part}' không phải <khóa>=<số> với khóa {keys}")
        values[key.strip()] = float(value)
    return values


def _bool(text: str) -> bool:
    if text not in ("true", "false"):
        raise argparse.ArgumentTypeError("true hoặc false")
    return text == "true"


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
    # Ghi đè tham số còn mở (tổ hợp của rca-candidates.v2, chạy như cờ của baseline).
    parser.add_argument("--weights", help="Ví dụ A=0.3,T=0.2,P=0.2,E=0.2,V=0.1 (khóa thiếu giữ)")
    parser.add_argument("--max-path-length", type=int)
    parser.add_argument(
        "--edge-type-prior", help="Ví dụ sync=1,auth=1,async=0.8,shared-resource=0.3"
    )
    parser.add_argument("--min-score", type=float)
    parser.add_argument("--min-gap", type=float)
    parser.add_argument("--require-supporting-evidence", type=_bool, help="true hoặc false")


def configure(args: argparse.Namespace) -> EngineConfig:
    return load_engine_config(args.config).with_overrides(
        weights=_pairs(args.weights, COMPONENT_KEYS, "--weights") if args.weights else None,
        max_path_length=args.max_path_length,
        edge_type_prior=_pairs(args.edge_type_prior, EXPLAINING_EDGE_TYPES, "--edge-type-prior")
        if args.edge_type_prior
        else None,
        min_score=args.min_score,
        min_gap_top1_top2=args.min_gap,
        require_supporting_evidence=args.require_supporting_evidence,
    )


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_features(features: Path, run_id: str) -> dict[str, Any]:
    """Thư mục feature phải là feature 30 s, `noise.v1`, của đúng run và có đủ bảng z: thiếu thì E,
    V và evidence metric im lặng về 0 và kết quả bất biến sai mà không ai biết."""
    manifest = features / "features-manifest.json"
    if not manifest.is_file():
        raise BaselineError(f"Thiếu {manifest}: chạy features --window-s 30 trước")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if data.get("run_id") != run_id:
        raise BaselineError(f"Feature của {data.get('run_id')}, incident của {run_id}: khác run")
    if data.get("window_s") != FEATURE_WINDOW_S or (
        data.get("noise_filter_version") != NOISE_FILTER_VERSION
    ):
        raise BaselineError(
            f"{features}: cần feature {FEATURE_WINDOW_S} s, {NOISE_FILTER_VERSION} (có "
            f"{data.get('window_s')} s, {data.get('noise_filter_version')})"
        )
    tables = {name: features / name for name in Z_FILES.values()}
    missing = sorted(name for name, path in tables.items() if not path.is_file())
    if missing:
        raise BaselineError(f"{features}: thiếu {missing}: chạy apply-baseline trước")
    applied = features / "baseline-apply.json"
    return {
        "features_manifest_sha256": _sha256(manifest),
        "z_tables_sha256": {name: _sha256(path) for name, path in sorted(tables.items())},
        "baseline_apply_sha256": _sha256(applied) if applied.is_file() else None,
    }


def _run(args: argparse.Namespace) -> int:
    config = configure(args)
    record = load_incident_record(args.incidents)
    anomalies = load_anomalies(args.anomalies)
    features = args.features or args.telemetry / "features-w30"
    created_at = args.created_at or record.generated_at
    if not created_at:
        raise BaselineError("Incident record không có generated_at: truyền --created-at")
    # Kiểm mọi điều kiện trước khi ghi kết quả nào.
    check_inputs(record, anomalies, NAME)
    if record.window_seconds is not None and config.components.lookback_seconds < float(
        record.window_seconds
    ):
        raise BaselineError("lookback_seconds nhỏ hơn độ dài cửa sổ của incident record")
    telemetry, _ = telemetry_lineage(args.telemetry, record.run_id)
    lineage = {"telemetry": telemetry, "features": check_features(features, record.run_id)}
    inputs = load_run_inputs(features, args.telemetry)
    root = args.out_root / args.variant
    # Tính mọi incident trước, ghi sau: lỗi giữa chừng không để lại kết quả bất biến dở dang.
    pending = []
    for incident in record.incidents:
        started = time.perf_counter()
        run = run_engine(
            incident,
            anomalies,
            config,
            inputs,
            features_dir=features,
            telemetry_dir=args.telemetry,
        )
        seconds = time.perf_counter() - started
        result = to_result(
            run,
            record,
            anomalies,
            config,
            telemetry_dir=args.telemetry,
            created_at=created_at,
            inputs=lineage,
        )
        pending.append((run, result, seconds))
    timings, summary = [], []
    for run, result, seconds in pending:
        write_result(result, root)
        if run.graph is not None:
            write_graph(
                run.graph, root / "graphs" / record.run_id / f"{run.incident.incident_id}.json"
            )
        timings.append(
            {
                "incident_id": run.incident.incident_id,
                "T_base_seconds": round(seconds, 4),
                "config_ref": config.config_ref(),
            }
        )
        summary.append(
            {
                "incident_id": run.incident.incident_id,
                "verdict": result["verdict"],
                "reason": run.verdict_reason,
                "top3": [entry["candidate"]["service"] for entry in result["ranking"][:3]],
                "seconds": round(seconds, 3),
            }
        )
    write_timings(root / record.run_id / "timings.jsonl", timings)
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
    except (
        BaselineError,
        EngineConfigError,
        ResultStoreError,
        GraphError,
        OSError,
        json.JSONDecodeError,
    ) as error:
        print(f"Lỗi: {error}", file=sys.stderr)
        return 2
