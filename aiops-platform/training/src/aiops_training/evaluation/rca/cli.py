"""Lệnh `evaluate-rca`, `compare-rca`, `compare-variants`, `compare-family` của `aiops-training`."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import httpx

from ...graph.config import TRAINING_ROOT
from ...rca.baro import DEFAULT_BARO_CONFIG, load_baro_config
from ...rca.baselines import BaselineError
from .config import DEFAULT_RCA_EVALUATION_CONFIG, RcaConfigError, load_rca_config
from .harness import RcaEvaluationError, compare_rca, evaluate_rca
from .rcaeval_re2 import RE2_TT, Re2CheckError, run_check
from .variants import (
    DEFAULT_COMPARISON_CONFIG,
    compare_family,
    compare_variants,
    load_comparison_config,
)

COMMANDS = ("evaluate-rca", "compare-rca", "compare-variants", "compare-family", "baro-re2-check")
DEFAULT_RE2_FETCH_MANIFEST = (
    TRAINING_ROOT / "evaluations" / "baro-re2-check-v1" / "fetch-manifest.json"
)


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

    variants = sub.add_parser(
        "compare-variants",
        help="Một phương pháp: artifact đầy đủ so với biến thể E3/E5 (delta, cặp bất đồng)",
    )
    variants.add_argument("--reference", type=Path, required=True, help="RCA artifact rq4-full")
    variants.add_argument(
        "--variant",
        action="append",
        required=True,
        metavar="CONDITION=PATH",
        help="Điều kiện đã khai báo trong rca-comparison config và RCA artifact của nó; lặp được",
    )
    variants.add_argument("--config", type=Path, default=DEFAULT_RCA_EVALUATION_CONFIG)
    variants.add_argument("--comparison-config", type=Path, default=DEFAULT_COMPARISON_CONFIG)
    variants.add_argument("--out", type=Path, required=True)

    family = sub.add_parser(
        "compare-family",
        help="Họ giả thuyết khai báo trước (ví dụ E3 engine so với base-manual-auto), Holm cả họ",
    )
    family.add_argument("--family", required=True, help="Tên họ trong rca-comparison config")
    family.add_argument(
        "--artifact",
        action="append",
        required=True,
        metavar="CONDITION=PATH",
        help="RCA artifact của một phương pháp ở một điều kiện; lặp được",
    )
    family.add_argument("--config", type=Path, default=DEFAULT_RCA_EVALUATION_CONFIG)
    family.add_argument("--comparison-config", type=Path, default=DEFAULT_COMPARISON_CONFIG)
    family.add_argument("--out", type=Path, required=True)

    check = sub.add_parser(
        "baro-re2-check",
        help="Kiểm adapter BARO trên RCAEval RE2-TT: main.py gốc và adapter cho cùng ranking",
    )
    check.add_argument("--config", type=Path, default=DEFAULT_BARO_CONFIG, help="baro-v1.json")
    check.add_argument(
        "--cache", type=Path, required=True, help="Thư mục dữ liệu RE2 tải về (không commit)"
    )
    check.add_argument("--limit", type=int, help="Chỉ N case đầu (sắp theo tên); mặc định cả 90")
    check.add_argument(
        "--out",
        type=Path,
        required=True,
        help="File báo cáo JSON; fetch-manifest.json (sha256 từng file) ghi cạnh nó",
    )
    check.add_argument(
        "--expected-manifest",
        type=Path,
        default=DEFAULT_RE2_FETCH_MANIFEST,
        help="Fetch manifest đã commit: sha256 lệch thì dừng (mặc định của baro-re2-check-v1)",
    )


def _run_baro_re2_check(args: argparse.Namespace) -> int:
    config = load_baro_config(args.config)
    raw = json.loads(args.config.read_text(encoding="utf-8"))
    main = raw["implementation"]["reference_main"]
    expected = (
        json.loads(args.expected_manifest.read_text(encoding="utf-8"))
        if args.expected_manifest and args.expected_manifest.is_file()
        else None
    )
    with httpx.Client(timeout=120.0) as client:
        report = run_check(
            client,
            RE2_TT,
            config,
            main["url"],
            main["sha256"],
            args.cache,
            args.limit,
            expected,
        )
    # Báo cáo kiểm tái lập: chạy lại ghi đè (không phải evaluation artifact bất biến).
    args.out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(
        args.cache / RE2_TT.name / "fetch-manifest.json", args.out.parent / "fetch-manifest.json"
    )
    args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {key: report[key] for key in ("suite", "equality", "cost")}
            | {"metrics": {k: report["metrics"][k] for k in ("reference", "adapter", "published")}},
            ensure_ascii=False,
        )
    )
    return 0 if not report["equality"]["mismatches"] else 1


def _write(data: dict, out: Path) -> None:
    """Không ghi đè artifact đã có (mục 21.4): kết quả mới là file mới."""
    if out.exists():
        raise RcaEvaluationError(f"{out} đã tồn tại; artifact không ghi đè, chọn --out mới")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _pairs(values: list[str]) -> list[tuple[str, dict]]:
    result = []
    for value in values:
        condition, sep, path = value.partition("=")
        if not sep or not condition or not path:
            raise RcaEvaluationError(f"{value!r}: cần dạng CONDITION=PATH")
        result.append((condition, _read_artifact(Path(path))))
    return result


def _read_artifact(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RcaEvaluationError(
            f"{path}: không đọc được RCA evaluation artifact ({error})"
        ) from error
    if not isinstance(data, dict) or data.get("schema") != "rca-evaluation-artifact.v1":
        raise RcaEvaluationError(f"{path}: không phải rca-evaluation-artifact.v1")
    return data


def dispatch(args: argparse.Namespace) -> int:
    if args.command == "baro-re2-check":
        try:
            return _run_baro_re2_check(args)
        except (BaselineError, Re2CheckError, httpx.HTTPError) as error:
            print(f"Lỗi: {error}", file=sys.stderr)
            return 2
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
        if args.command == "compare-variants":
            comparison = load_comparison_config(args.comparison_config)
            reference = _read_artifact(args.reference)
            given = _pairs(args.variant)
            conditions = [condition for condition, _ in given]
            if len(set(conditions)) != len(conditions):
                raise RcaEvaluationError("Mỗi điều kiện chỉ một --variant")
            result = compare_variants(reference, dict(given), config, comparison)
            _write(result, args.out)
            print(
                json.dumps(
                    {
                        name: {key: entry[key] for key in ("n_pairs", "delta")}
                        for name, entry in result["conditions"].items()
                    },
                    ensure_ascii=False,
                )
            )
            return 0
        if args.command == "compare-family":
            comparison = load_comparison_config(args.comparison_config)
            grouped: dict[str, list[dict]] = {}
            for condition, artifact in _pairs(args.artifact):
                grouped.setdefault(condition, []).append(artifact)
            result = compare_family(args.family, grouped, config, comparison)
            _write(result, args.out)
            print(json.dumps(result["hypotheses"], ensure_ascii=False))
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
