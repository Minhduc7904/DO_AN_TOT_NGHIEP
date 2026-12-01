"""Sinh lại mọi bảng của báo cáo chọn baseline RCA trên validation (`tables.md`) từ file đã commit
(ledger, lựa chọn, evaluation artifact, prediction, graph validation); không chấm lại."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..rca.rca_candidates import BASELINES
from .runner import REFERENCES, Context

CASES = ("C2", "C3", "C4", "C6")
NAMES = {
    "max-anomaly": "Max anomaly",
    "earliest-anomaly": "Earliest anomaly",
    "static-threshold": "Ngưỡng tĩnh",
    "graph-aware-simple": "Graph-aware simple",
    "base-manual-auto": "base-manual-auto",
    "simplerca": "SimpleRCA",
    "baro": "BARO",
    "constant-reference": "Mốc hằng",
    "random-reference": "Mốc ngẫu nhiên",
}


def fmt(value: Any, digits: int = 3) -> str:
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "có" if value else "không"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if value.is_integer():
            return str(int(value))
        text = f"{value:.{digits}f}".rstrip("0").rstrip(".")
        return ("0" if text in ("", "-0") else text).replace(".", ",")
    return str(value)


def _read(path: Path) -> Any:
    return json.loads(path.read_text("utf-8"))


def _table(header: list[str], rows: list[list[Any]]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
    lines += [
        "| " + " | ".join(c if isinstance(c, str) else fmt(c) for c in r) + " |" for r in rows
    ]
    return lines


def _artifact(ctx: Context, combination_id: str) -> tuple[dict, dict]:
    entry = ctx.ledger.find("score", combination_id=combination_id)[-1]
    return entry, _read(ctx.path(entry["artifact"]))


def _fault_rows(artifact: dict) -> dict[str, dict]:
    return {row["case_id"]: row for row in artifact["runs"] if row.get("case_id")}


def _overrides(overrides: dict) -> str:
    return ", ".join(f"`{k}` {fmt(v)}" for k, v in overrides.items()) or "(không tham số)"


def selection_tables(ctx: Context) -> list[str]:
    lines = ["## Lựa chọn từng baseline", ""]
    for baseline in BASELINES:
        selection = _read(ctx.out_dir / "selections" / f"{baseline}.json")
        lines += [f"### {NAMES[baseline]}", ""]
        rows = []
        for item in selection["table"]:
            _, artifact = _artifact(ctx, item["combination_id"])
            ranks = _fault_rows(artifact)
            rows.append(
                [
                    item["order"],
                    f"`{item['variant']}`",
                    _overrides(item["overrides"]),
                    f"{item['top1_hits']}/{item['n']}",
                    item["mrr"],
                    *[ranks[c]["predicted_rank"] if c in ranks else None for c in CASES],
                    item["tie_rank"],
                ]
            )
        header = ["Thứ tự", "Variant", "Tham số", "Top-1", "MRR"]
        header += [f"Hạng {c}" for c in CASES] + ["tie_rank"]
        lines += _table(header, rows) + ["", f"Chọn: `{selection['selected_variant']}`.", ""]
    return lines


def main_table(ctx: Context) -> list[str]:
    variants = [
        (baseline, _read(ctx.out_dir / "selections" / f"{baseline}.json")["selected"])
        for baseline in BASELINES
    ] + [(variant, variant) for variant in REFERENCES]
    rows, tops = [], []
    for name, combination_id in variants:
        _, artifact = _artifact(ctx, combination_id)
        summary = artifact["summary"]
        e2e, cond, owner = summary["end_to_end"], summary["conditional"], summary["owner_level"]
        ranks = _fault_rows(artifact)
        rows.append(
            [
                NAMES[name],
                f"{e2e['top1_hits']}/{e2e['n']}",
                f"{e2e['top3_hits']}/{e2e['n']}",
                e2e["mrr"],
                cond["average_rank"],
                f"{owner['top1_hits']}/{owner['n']}",
                summary["coverage"]["rca_coverage"],
                *[ranks[c]["predicted_rank"] if c in ranks else None for c in CASES],
            ]
        )
        tops.append(
            [
                NAMES[name],
                *[
                    f"`{ranks[c]['candidate_ranking'][0]}`"
                    if ranks.get(c, {}).get("candidate_ranking")
                    else "—"
                    for c in CASES
                ],
            ]
        )
    truth = {
        c: row["ground_truth_service"]
        for c, row in _fault_rows(_artifact(ctx, "constant-reference")[1]).items()
    }
    header = ["Phương pháp", "Top-1", "Top-3", "MRR", "Hạng TB (cond.)", "Top-1 owner", "Coverage"]
    header += [f"Hạng {c}" for c in CASES]
    lines = ["## Bảng chính (tổ hợp đã chọn, end-to-end trên 4 fault run)", ""]
    lines += _table(header, rows)
    lines += ["", "## Candidate xếp đầu theo case", ""]
    lines += _table(["Phương pháp", *[f"{c} (đúng: `{truth.get(c)}`)" for c in CASES]], tops)
    return lines + [""]


def cost_table(ctx: Context) -> list[str]:
    selection = _read(ctx.out_dir / "selections" / "base-manual-auto.json")
    entry, artifact = _artifact(ctx, selection["selected"])
    timings = {}
    for path in (ctx.out_dir / "predictions" / entry["variant"]).glob("*/timings.jsonl"):
        for line in path.read_text("utf-8").splitlines():
            item = json.loads(line)
            timings[item["incident_id"]] = item["T_base_seconds"]
    rows = []
    for case, row in sorted(_fault_rows(artifact).items()):
        cost = row.get("diagnosis_cost") or {}
        rows.append(
            [
                case,
                cost.get("N_trace"),
                cost.get("N_metric_query"),
                cost.get("N_log_query"),
                cost.get("N_total"),
                cost.get("conclusion_correct"),
                cost.get("correct_at_artifact"),
                timings.get(row.get("matched_incident_id")),
            ]
        )
    header = ["Case", "N_trace", "N_metric_query", "N_log_query", "N_total", "Đúng"]
    header += ["Đúng từ artifact", "T_base (s)"]
    return (
        ["## Chi phí chẩn đoán của base-manual-auto đã chọn (E4)", ""] + _table(header, rows) + [""]
    )


def graph_table(ctx: Context) -> list[str]:
    path = ctx.out_dir / "graph-validation" / "summary.json"
    if not path.exists():
        return []
    summary = _read(path)
    rows = []
    for run in summary["runs"]:
        coverage = run.get("coverage") or {}
        rows.append(
            [
                f"`{run['run_id']}`",
                run["status"],
                ", ".join(run.get("observed_edge_types") or []),
                coverage.get("units"),
                coverage.get("trace"),
                coverage.get("metric_only"),
                coverage.get("missing"),
                len(run.get("warnings") or []),
            ]
        )
    header = ["Run", "Trạng thái", "Loại cạnh quan sát", "Đơn vị", "Trace", "Chỉ metric"]
    header += ["Thiếu", "Cảnh báo"]
    lines = ["## Graph validation trên run validation (catalogue e01–e29)", ""]
    lines += _table(header, rows)
    lines += ["", "Chi tiết từng cạnh: `graph-validation/coverage.md` và file JSON từng run.", ""]
    return lines


def write_tables(ctx: Context) -> Path:
    lines = [
        "# Bảng chọn baseline RCA trên validation (sinh tự động)",
        "",
        "Sinh bằng `aiops-training select-rca-baselines report`; số để chọn, không phải kết luận "
        "(4 fault run validation, mỗi case một run).",
        "",
    ]
    lines += main_table(ctx) + cost_table(ctx) + selection_tables(ctx) + graph_table(ctx)
    path = ctx.out_dir / "tables.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path
