"""Lệnh `select-rca-baselines` của `aiops-training` (task-08 tuần 17)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

COMMANDS = ("select-rca-baselines",)
ACTIONS = ("setup", "prepare", "score", "select", "freeze", "graph", "report", "compare", "all")


def register(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser(
        "select-rca-baselines",
        help="Chấm 27 tổ hợp baseline RCA và hai mốc trên validation, chọn, freeze (mục 6.1.4)",
    )
    parser.add_argument("action", choices=ACTIONS, help="Bước cần chạy; all chạy hết theo thứ tự")
    parser.add_argument("--runs-dir", type=Path, help="Thư mục runs/ của runner (trừ report)")
    parser.add_argument(
        "--dataset", type=Path, help="Mặc định experiments/datasets/dataset-v0.json"
    )
    parser.add_argument("--out-dir", type=Path, help="Mặc định evaluations/rca-validation-v1")
    parser.add_argument("--work-dir", type=Path, help="Mặc định artifacts/rca-validation-v1")
    parser.add_argument("--against", type=Path, help="compare: thư mục kết quả của lượt kia")


def dispatch(args: argparse.Namespace) -> int:
    from .report import write_tables
    from .runner import (
        Context,
        compare,
        freeze,
        graph,
        prepare,
        score_all,
        select_all,
        setup,
    )

    if args.action not in ("report", "compare") and args.runs_dir is None:
        raise SystemExit("--runs-dir là bắt buộc khi chấm")
    ctx = Context(
        runs_dir=args.runs_dir or Path("."),
        dataset_path=args.dataset,
        out_dir=args.out_dir,
        work_dir=args.work_dir,
    )
    steps = {
        "setup": lambda: setup(ctx)["seq"],
        "prepare": lambda: prepare(ctx),
        "score": lambda: {e["combination_id"]: [e["top1_hits"], e["mrr"]] for e in score_all(ctx)},
        "select": lambda: {b: s["selected"] for b, s in select_all(ctx).items()},
        "freeze": lambda: freeze(ctx),
        "graph": lambda: graph(ctx),
        "report": lambda: {"tables": str(write_tables(ctx))},
        "compare": lambda: compare(ctx, args.against),
    }
    order = ["setup", "prepare", "score", "select", "freeze", "graph", "report"]
    if args.action == "compare" and args.against is None:
        raise SystemExit("compare cần --against")
    for action in order if args.action == "all" else [args.action]:
        print(json.dumps({action: steps[action]()}, ensure_ascii=False, default=str))
    return 0
