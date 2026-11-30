"""Lệnh `evaluate-rca`, `compare-rca` của `aiops-training`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import DEFAULT_RCA_EVALUATION_CONFIG, RcaConfigError, load_rca_config
from .harness import RcaEvaluationError, compare_rca, evaluate_rca

COMMANDS = ("evaluate-rca", "compare-rca")


def register(sub: argparse._SubParsersAction) -> None:
    evaluate = sub.add_parser(
        "evaluate-rca", help="Chấm RcaIncidentResult của một phương pháp trên incident matched"
    )
    evaluate.add_argument(
        "--detection-artifact",
        type=Path,
        required=True,
        help="Evaluation artifact phát hiện của detector nuôi RCA (evaluate-detection)",
    )
    evaluate.add_argument(
        "--predictions",
        type=Path,
        required=True,
        help="Thư mục kết quả của phương pháp: <predictions>/<run_id>/<incident_id>.json",
    )
    evaluate.add_argument("--runs-dir", type=Path, required=True, help="experiments/runs")
    evaluate.add_argument("--analyst-kind", required=True, help="Enum mục 3.2")
    evaluate.add_argument("--variant", required=True, help="analysis_variant_id")
    evaluate.add_argument("--config", type=Path, default=DEFAULT_RCA_EVALUATION_CONFIG)
    evaluate.add_argument("--out", type=Path, required=True)
    evaluate.add_argument("--final-test", action="store_true", help="Chấm split test sau freeze")
    evaluate.add_argument("--allow-dirty", action="store_true")

    compare = sub.add_parser(
        "compare-rca", help="So sánh ghép cặp phương pháp chính với các phương pháp khác"
    )
    compare.add_argument("--primary", type=Path, required=True, help="RCA evaluation artifact")
    compare.add_argument("--others", type=Path, nargs="+", required=True)
    compare.add_argument("--config", type=Path, default=DEFAULT_RCA_EVALUATION_CONFIG)
    compare.add_argument("--out", type=Path, required=True)


def _write(data: dict, out: Path) -> None:
    """Không ghi đè artifact đã có (mục 21.4): kết quả mới là file mới."""
    if out.exists():
        raise RcaEvaluationError(f"{out} đã tồn tại; artifact không ghi đè, chọn --out mới")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def dispatch(args: argparse.Namespace) -> int:
    try:
        config = load_rca_config(args.config)
        if args.command == "evaluate-rca":
            artifact = evaluate_rca(
                detection_artifact_path=args.detection_artifact,
                predictions_root=args.predictions,
                runs_dir=args.runs_dir,
                config=config,
                analyst_kind=args.analyst_kind,
                analysis_variant_id=args.variant,
                final_test=args.final_test,
                allow_dirty=args.allow_dirty,
            )
            _write(artifact, args.out)
            summary = artifact["summary"]
            print(
                json.dumps(
                    {
                        "evaluation_artifact_id": artifact["evaluation_artifact_id"],
                        "coverage": summary["coverage"],
                        "end_to_end": {
                            key: summary["end_to_end"][key] for key in ("n", "top1", "top3", "mrr")
                        },
                        "diagnostic_only": summary["diagnostic_only_by_reason"],
                    },
                    ensure_ascii=False,
                )
            )
            return 0
        primary = json.loads(args.primary.read_text(encoding="utf-8"))
        others = [json.loads(path.read_text(encoding="utf-8")) for path in args.others]
        result = compare_rca(primary, others, config)
        _write(result, args.out)
        print(json.dumps(result["comparisons"], ensure_ascii=False))
        return 0
    except (RcaEvaluationError, RcaConfigError) as error:
        print(f"Lỗi: {error}", file=sys.stderr)
        return 2
