"""Lệnh `analyze` của `aiops-training`: pipeline một lệnh từ run tới Top-3 + evidence."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .analyze import EXIT_CODES, Options, StepError, analyze, summary_markdown

COMMANDS = ("analyze",)


def register(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser(
        "analyze",
        help="Pipeline một lệnh: telemetry → quality → feature → detector → incident → RCA engine "
        "(+ baseline đã freeze) → Top-3 + evidence",
        description="Mã thoát theo bước: "
        + ", ".join(f"{code} {step}" for step, code in EXIT_CODES.items()),
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument(
        "--telemetry",
        type=Path,
        help="Artifact đã export của run (thư mục có manifest.json), ví dụ "
        "../experiments/runs/<run_id>/telemetry; artifact suy giảm E3 cũng được",
    )
    source.add_argument(
        "--k6-summary",
        type=Path,
        help="k6-summary.json của run: export mới từ stack (stack còn giữ dữ liệu, 24 giờ)",
    )
    parser.add_argument(
        "--out-root", type=Path, default=Path("results/pipeline"), help="Mỗi lần chạy một thư mục"
    )
    parser.add_argument("--analysis-id", help="Tên thư mục lần chạy (mặc định analyze-<UTC>)")
    parser.add_argument(
        "--with-baselines",
        action="store_true",
        help="Chạy kèm baseline đã freeze của rca-e2.v1 trên cùng incident",
    )
    parser.add_argument(
        "--continue-on-quality-fail",
        action="store_true",
        help="Quality gate fail vẫn chạy tiếp (engine trả insufficient_evidence theo luật)",
    )
    parser.add_argument("--prometheus-url", help="Truyền cho export")
    parser.add_argument("--tempo-url", help="Truyền cho export")
    parser.add_argument("--loki-url", help="Truyền cho export")
    parser.add_argument(
        "--export-timeout-seconds",
        type=float,
        default=60.0,
        help="Timeout mỗi lời gọi HTTP của export (mặc định 60 như runner thí nghiệm; mặc định 15 "
        "của lệnh export quá ngắn cho truy vấn log cả run)",
    )


def dispatch(args: argparse.Namespace) -> int:
    export_args = []
    for name in ("prometheus_url", "tempo_url", "loki_url"):
        value = getattr(args, name)
        if value:
            export_args += [f"--{name.replace('_', '-')}", value]
    export_args += ["--timeout-seconds", str(args.export_timeout_seconds)]
    options = Options(
        out_root=args.out_root,
        telemetry=args.telemetry,
        k6_summary=args.k6_summary,
        with_baselines=args.with_baselines,
        continue_on_quality_fail=args.continue_on_quality_fail,
        analysis_id=args.analysis_id,
        export_args=export_args,
    )
    try:
        code, analysis, summary = analyze(options)
    except StepError as error:
        print(f"Lỗi ở bước {error.step} (mã {error.code}): {error}", file=sys.stderr)
        return error.code
    print(summary_markdown(summary))
    print(json.dumps({"analysis_dir": str(analysis.root), "exit": code}, ensure_ascii=False))
    return code
