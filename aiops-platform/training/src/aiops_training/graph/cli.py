"""Lệnh `build-graph`, `validate-graph` của `aiops-training`."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from ..telemetry.window import parse_utc
from .build import GraphError, build_graph, code_provenance, write_graph
from .config import DEFAULT_GRAPH_CONFIG, TRAINING_ROOT, GraphConfig, load_graph_config
from .ownership import OwnerMap, load_owner_map
from .validate import coverage_table, validate_graph

COMMANDS = ("build-graph", "validate-graph")


def register(sub: argparse._SubParsersAction) -> None:
    build = sub.add_parser("build-graph", help="Dựng dependency graph của một run/cửa sổ")
    build.add_argument("artifact_dir", type=Path, help="Thư mục telemetry (có manifest.json)")
    build.add_argument("--start", help="Đầu cửa sổ ISO-8601 (mặc định đầu export)")
    build.add_argument("--end", help="Cuối cửa sổ ISO-8601, không tính (mặc định cuối export)")
    _common(build)
    build.add_argument("--out", type=Path, help="Mặc định <artifact_dir>/graph/<tên theo cửa sổ>")

    validate = sub.add_parser(
        "validate-graph", help="Dựng graph cả run và kiểm với catalogue v2 (blueprint mục 11.6)"
    )
    validate.add_argument("artifact_dirs", type=Path, nargs="+", help="Thư mục telemetry")
    _common(validate)
    validate.add_argument(
        "--out-dir", type=Path, required=True, help="Nơi ghi báo cáo từng run, summary, coverage.md"
    )


def _common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--config", type=Path, default=DEFAULT_GRAPH_CONFIG)
    parser.add_argument("--owner-map", type=Path, help="Mặc định theo `owner_map` của config")


def _load(args: argparse.Namespace) -> tuple[GraphConfig, OwnerMap]:
    config = load_graph_config(args.config)
    owner_map = load_owner_map(args.owner_map or TRAINING_ROOT / config.owner_map_path)
    return config, owner_map


def _tag(moment: datetime) -> str:
    return moment.strftime("%Y%m%dT%H%M%S") + f"{moment.microsecond // 1000:03d}Z"


def _run_build(args: argparse.Namespace) -> int:
    config, owner_map = _load(args)
    start = parse_utc(args.start) if args.start else None
    end = parse_utc(args.end) if args.end else None
    record = build_graph(args.artifact_dir, config, owner_map, start, end)
    if args.out:
        out = args.out
    elif record["window"]["whole_run"]:
        out = args.artifact_dir / "graph" / f"graph-{config.version}-run.json"
    else:
        out = (
            args.artifact_dir
            / "graph"
            / f"graph-{config.version}-{_tag(parse_utc(record['window']['start']))}"
            f"-{_tag(parse_utc(record['window']['end']))}.json"
        )
    write_graph(record, out)
    print(
        json.dumps(
            {
                "graph_ref": record["graph_ref"],
                "out": str(out),
                "observed_edge_types": record["observed_edge_types"],
                "edges_observed": sum(1 for edge in record["edges"] if edge["observed"]),
            },
            ensure_ascii=False,
        )
    )
    return 0


def _summary_row(report: dict[str, Any]) -> dict[str, Any]:
    return {
        "run_id": report["run_id"],
        "status": report["status"],
        "errors": report["errors"],
        "warnings": report["warnings"],
        "observed_edge_types": report["observed_edge_types"],
        "coverage": report["coverage_summary"],
        "auth": report["auth_summary"],
        "async_pairs": report["async"]["pairs"],
        "components": len(report["connectivity"]["components"]),
        "trace_export": report["trace_export"],
    }


def _run_validate(args: argparse.Namespace) -> int:
    config, owner_map = _load(args)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    code = code_provenance()
    reports = []
    for artifact_dir in args.artifact_dirs:
        graph = build_graph(artifact_dir, config, owner_map, code=code)
        report = validate_graph(graph, config)
        reports.append(report)
        path = args.out_dir / f"{graph['run_id']}.json"
        path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps(_summary_row(report), ensure_ascii=False))
    summary = {
        "schema": "graph-validation-summary.v1",
        "graph_config_version": config.version,
        "graph_config_sha256": config.sha256,
        "owner_map_version": owner_map.version,
        "owner_map_sha256": owner_map.sha256,
        "code": code,
        "runs": [_summary_row(report) for report in reports],
    }
    (args.out_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    legend = "\n".join(
        f"{index + 1}. `{report['run_id']}` ({report['status']})"
        for index, report in enumerate(reports)
    )
    (args.out_dir / "coverage.md").write_text(
        f"# Coverage cạnh catalogue v2 ({config.version})\n\n"
        "T: có trong trace; M: chỉ có trong metric; ·: chưa quan sát. Cạnh auth (e25, e26) là cạnh "
        "thiết kế, tách khỏi tỉ lệ coverage trace (blueprint mục 11.6).\n\n"
        f"{legend}\n\n{coverage_table(reports)}\n",
        encoding="utf-8",
    )
    return 1 if any(report["status"] == "fail" for report in reports) else 0


def dispatch(args: argparse.Namespace) -> int:
    try:
        if args.command == "build-graph":
            return _run_build(args)
        return _run_validate(args)
    except GraphError as error:
        print(f"Lỗi: {error}", file=sys.stderr)
        return 2
