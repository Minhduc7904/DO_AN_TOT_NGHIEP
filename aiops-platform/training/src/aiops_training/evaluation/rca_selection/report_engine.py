"""Sinh lại bảng của báo cáo chọn RCA engine trên validation (`tables.md` của
`rca-engine-validation-v1`) từ file đã commit: ledger, lựa chọn, evaluation artifact, prediction
của engine, và artifact của baseline đã freeze (`rca-validation-v1`, task-08 tuần 17). Không chấm
lại."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..rca.rca_candidates import BASELINES, ENGINE
from .report import CASES, NAMES, _artifact, _fault_rows, _read, _table, fmt
from .runner import REFERENCES, Context, EngineContext, SelectionError


def _lineage_key(artifact: dict[str, Any]) -> tuple:
    lineage = artifact["lineage"]
    return (
        lineage["detection_artifact"]["sha256"],
        lineage["evaluation_config"]["sha256"],
        tuple(sorted(row["run_id"] for row in artifact["runs"])),
    )


def _engine_selection(ctx: EngineContext) -> dict[str, Any]:
    return _read(ctx.out_dir / "selections" / f"{ENGINE}.json")


def combination_table(ctx: EngineContext) -> list[str]:
    selection = _engine_selection(ctx)
    rows = []
    for item in selection["table"]:
        entry, artifact = _artifact(ctx, item["combination_id"])
        ranks = _fault_rows(artifact)
        coverage = artifact["summary"]["coverage"]
        weights = item["overrides"]["weights"]
        rows.append(
            [
                item["order"],
                f"`{item['variant']}`",
                "/".join(fmt(weights[k], 2) for k in ("A", "T", "P", "E", "V")),
                item["overrides"]["max_path_length"],
                f"{item['top1_hits']}/{item['n']}",
                item["mrr"],
                coverage["insufficient_evidence_runs"],
                *[ranks[c]["predicted_rank"] if c in ranks else None for c in CASES],
                item["tie_rank"],
            ]
        )
    header = ["Thứ tự", "Variant", "Trọng số A/T/P/E/V", "max_path_length", "Top-1", "MRR"]
    header += ["insufficient", *[f"Hạng {c}" for c in CASES], "tie_rank"]
    return [
        "## Các tổ hợp của engine",
        "",
        *_table(header, rows),
        "",
        f"Chọn: `{selection['selected_variant']}`.",
        "",
    ]


def comparison_table(ctx: EngineContext, baseline_ctx: Context) -> list[str]:
    """Engine đã chọn cạnh baseline đã freeze trên cùng 4 fault run (số để chọn, không phải kết
    luận)."""
    selection = _engine_selection(ctx)
    variants: list[tuple[str, Context, str]] = [("RCA engine", ctx, selection["selected"])]
    for baseline in BASELINES:
        chosen = _read(baseline_ctx.out_dir / "selections" / f"{baseline}.json")["selected"]
        variants.append((NAMES[baseline], baseline_ctx, chosen))
    variants += [(NAMES[name], baseline_ctx, name) for name in REFERENCES]
    rows, tops = [], []
    reference_key = None
    for label, source, combination_id in variants:
        _, artifact = _artifact(source, combination_id)
        # Chỉ đặt cạnh nhau khi cùng detection artifact, evaluation config và tập run.
        key = _lineage_key(artifact)
        if reference_key is None:
            reference_key = key
        elif key != reference_key:
            raise SelectionError(f"{label}: lineage khác engine, không so cùng bảng")
        summary = artifact["summary"]
        e2e, owner, coverage = summary["end_to_end"], summary["owner_level"], summary["coverage"]
        ranks = _fault_rows(artifact)
        insufficient = coverage["insufficient_evidence_runs"]
        rows.append(
            [
                label,
                f"{e2e['top1_hits']}/{e2e['n']}",
                f"{e2e['top3_hits']}/{e2e['n']}",
                e2e["mrr"],
                summary["conditional"]["average_rank"],
                f"{owner['top1_hits']}/{owner['n']}",
                coverage["rca_coverage"],
                f"{insufficient}/{coverage['eligible_fault_runs']}",
                *[ranks[c]["predicted_rank"] if c in ranks else None for c in CASES],
            ]
        )
        tops.append(
            [
                label,
                *[
                    f"`{ranks[c]['candidate_ranking'][0]}`"
                    if ranks.get(c, {}).get("candidate_ranking")
                    else "—"
                    for c in CASES
                ],
            ]
        )
    header = ["Phương pháp", "Top-1", "Top-3", "MRR", "Hạng TB (cond.)", "Top-1 owner"]
    header += ["Coverage", "insufficient / run", *[f"Hạng {c}" for c in CASES]]
    return [
        "## Engine đã chọn cạnh baseline đã freeze (end-to-end, 4 fault run)",
        "",
        *_table(header, rows),
        "",
        "## Candidate xếp đầu theo case",
        "",
        *_table(["Phương pháp", *CASES], tops),
        "",
    ]


def component_table(ctx: EngineContext) -> list[str]:
    """Ba candidate đầu của engine đã chọn ở từng case, kèm thành phần; root cause của case (theo
    evaluation artifact) thêm một dòng nếu nằm ngoài ba hạng đầu (error analysis, chỉ mô tả)."""
    selection = _engine_selection(ctx)
    entry, artifact = _artifact(ctx, selection["selected"])
    rows = []
    for case, run in sorted(_fault_rows(artifact).items()):
        incident = run.get("matched_incident_id")
        if not incident:
            continue
        path = ctx.out_dir / "predictions" / entry["variant"] / run["run_id"] / f"{incident}.json"
        result = json.loads(Path(path).read_text("utf-8"))
        order = result["diagnostics"]["order"]
        truth = run.get("ground_truth_service")
        shown = [(position, item) for position, item in enumerate(order, start=1) if position <= 3]
        shown += [
            (position, item)
            for position, item in enumerate(order, start=1)
            if position > 3 and item["service"] == truth
        ]
        for index, (position, item) in enumerate(shown):
            values = item["components"]
            mark = " (root cause)" if item["service"] == truth else ""
            rows.append(
                [
                    case if index == 0 else "",
                    position,
                    f"`{item['service']}`{mark}",
                    item["score"],
                    *[values[k] for k in ("A", "T", "P", "E", "V")],
                ]
            )
    header = ["Case", "Hạng", "Candidate", "Điểm", "A", "T", "P", "E", "V"]
    return [
        "## Thành phần của ba candidate đầu (engine đã chọn)",
        "",
        *_table(header, rows),
        "",
    ]


def write_engine_tables(ctx: EngineContext, baseline_ctx: Context | None = None) -> Path:
    baseline_ctx = baseline_ctx or Context(runs_dir=ctx.runs_dir)
    lines = [
        "# Bảng chọn RCA engine trên validation (sinh tự động)",
        "",
        "Sinh bằng `aiops-training select-rca-engine report`; số để chọn, không phải kết luận "
        "(4 fault run validation, mỗi case một run). Baseline lấy từ `rca-validation-v1` (đã "
        "freeze, không chấm lại).",
        "",
    ]
    lines += comparison_table(ctx, baseline_ctx) + combination_table(ctx) + component_table(ctx)
    path = ctx.out_dir / "tables.md"
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return path
