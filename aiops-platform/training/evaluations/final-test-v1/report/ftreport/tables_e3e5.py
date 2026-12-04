"""Bảng E3 (quan sát suy giảm) và E5 (ablation); bản đăng ký mục 2.3, 2.5.

Nguồn: `compare/e3-family.json` (`compare-family`), `compare/e3-variants-<phương pháp>.json` và
`compare/e5.json` (`compare-variants`), `compare/e3-remaining/<điều kiện>.json` (`compare-rca` của
code đã freeze cho 4 điều kiện thủ tục bỏ sót; task-04 tuần 20 sinh), `rca/<điều kiện>/*.json`.
"""

from __future__ import annotations

from .fmt import integer, num
from .load import (
    CASES,
    E3_CONDITIONS,
    E3_HYPOTHESIS_CONDITIONS,
    E3_METHODS,
    E3_REMAINING,
    E5_CONDITIONS,
    FULL,
    METHOD_NAMES,
    ArtifactError,
    Artifacts,
    Doc,
)
from .model import Table, cell, derived, label

#: Khóa giả thuyết trong `rca-comparison.v1` theo điều kiện.
E3_HYPOTHESES = {"rq4-trace-keep10": "e3-trace-keep10", "rq4-drop-t": "e3-drop-t"}


def _ci_cell(doc: Doc, *base: str | int):
    return cell(
        "ci_signed3",
        doc.get(*base, "point", default=None),
        doc.get(*base, "ci_low", default=None),
        doc.get(*base, "ci_high", default=None),
    )


def e3_family(art: Artifacts) -> Table:
    doc = art.doc("compare/e3-family.json")
    table = Table(
        "e3-family",
        "E3 (đăng ký, giả thuyết chính): họ `e3-engine-vs-manual`, m = 2 — RCA engine so với"
        " base-manual-auto, Top-1 end-to-end",
        [
            "Điều kiện",
            "Cặp",
            "b (engine đúng, manual sai)",
            "c (manual đúng, engine sai)",
            "p McNemar",
            "p Holm",
            "Chênh lệch MRR (engine − manual)",
            "Kết luận",
        ],
        sources=[
            "compare/e3-family.json: `hypotheses.<id>` (`primary_only_top1`, `other_only_top1`,"
            " `mcnemar_p`, `mcnemar_p_holm`, `mrr_difference`)"
        ],
        notes=[
            "Đạt khi p Holm < 0,05 và b > c (bản đăng ký mục 1.3). McNemar exact hai phía.",
            "Mức tối thiểu: 7 cặp bất đồng cùng chiều (bản đăng ký mục 2.3).",
        ],
    )
    for condition in E3_HYPOTHESIS_CONDITIONS:
        base = ("hypotheses", E3_HYPOTHESES[condition])
        b = doc.get(*base, "primary_only_top1")
        c = doc.get(*base, "other_only_top1")
        p_holm = doc.get(*base, "mcnemar_p_holm", default=None)
        table.add(
            [
                label(condition),
                cell("int", doc.get(*base, "n_pairs")),
                cell("int", b),
                cell("int", c),
                cell("p", doc.get(*base, "mcnemar_p", default=None)),
                cell("p", p_holm),
                _ci_cell(doc, *base, "mrr_difference"),
                cell("conclusion", p_holm, b, c),
            ]
        )
    return table


def _counted_pairs(art: Artifacts, condition: str) -> tuple[int, int, int, str, str]:
    """(cặp, b, c) đếm từ `end_to_end_top1_hit` từng run của engine và base-manual-auto."""
    engine = art.doc(f"rca/{condition}/rca-engine.json")
    manual = art.doc(f"rca/{condition}/base-manual-auto.json")
    theirs = {
        run["run_id"]: run.get("end_to_end_top1_hit")
        for run in manual.value("runs")
        if run.get("case_id") is not None and run.get("inclusion_status") == "eligible"
    }
    pairs = b = c = 0
    for run in engine.value("runs"):
        if run.get("case_id") is None or run.get("inclusion_status") != "eligible":
            continue
        if run["run_id"] not in theirs:
            raise ArtifactError(f"{condition}: run {run['run_id']} thiếu ở base-manual-auto")
        pairs += 1
        mine, other = bool(run.get("end_to_end_top1_hit")), bool(theirs[run["run_id"]])
        b += mine and not other
        c += other and not mine
    return pairs, b, c, f"{engine.rel}#/runs", f"{manual.rel}#/runs"


def e3_remaining(art: Artifacts) -> Table:
    table = Table(
        "e3-remaining",
        "E3 (mô tả): RCA engine so với base-manual-auto ở 4 điều kiện còn lại",
        [
            "Điều kiện",
            "Cặp",
            "b (engine đúng, manual sai)",
            "c (manual đúng, engine sai)",
            "Chênh lệch MRR (engine − manual)",
        ],
        sources=[
            "Cặp, b, c: đếm từ `runs[].end_to_end_top1_hit` của rca/<điều kiện>/rca-engine.json và"
            " base-manual-auto.json; CI: compare/e3-remaining/<điều kiện>.json"
            " (`comparisons.<điều kiện>-base-manual-auto.mrr_difference`)"
        ],
        notes=[
            "Không kiểm định (bản đăng ký mục 2.3). CI lấy từ `compare-rca` của code đã freeze"
            " chạy riêng vì `final-analysis.sh` không gọi cho các điều kiện này (sai lệch so với"
            " thủ tục; overview tuần 20). Chưa chạy thì ghi `chưa có`.",
        ],
    )
    for condition in E3_REMAINING:
        pairs, b, c, engine_ref, manual_ref = _counted_pairs(art, condition)
        doc = art.optional(f"compare/e3-remaining/{condition}.json")
        if doc is None:
            mrr = label("chưa có")
        else:
            base = ("comparisons", f"{condition}-base-manual-auto")
            checks = (("n_pairs", pairs), ("primary_only_top1", b), ("other_only_top1", c))
            for key, counted in checks:
                if doc.value(*base, key) != counted:
                    raise ArtifactError(
                        f"{doc.rel}: {key} = {doc.value(*base, key)} khác số đếm từ artifact"
                        f" ({counted})"
                    )
            mrr = _ci_cell(doc, *base, "mrr_difference")
        table.add(
            [
                label(condition),
                derived(str(pairs), "đếm", engine_ref, manual_ref),
                derived(str(b), "đếm", engine_ref, manual_ref),
                derived(str(c), "đếm", engine_ref, manual_ref),
                mrr,
            ]
        )
    return table


def _variants_table(table: Table, doc: Doc, conditions: tuple[str, ...], registered: bool):
    for condition in conditions:
        base = ("conditions", condition)
        b = doc.get(*base, "reference_only_top1")
        c = doc.get(*base, "variant_only_top1")
        top1 = derived(
            f"{num(doc.value(*base, 'reference', 'top1'))} → "
            f"{num(doc.value(*base, 'variant', 'top1'))}",
            "ghép",
            doc.get(*base, "reference", "top1").ref,
            doc.get(*base, "variant", "top1").ref,
        )
        row = [
            label(condition),
            cell("int", doc.get(*base, "n_pairs")),
            top1,
            _ci_cell(doc, *base, "delta_ci", "top1"),
            _ci_cell(doc, *base, "delta_ci", "top3"),
            _ci_cell(doc, *base, "delta_ci", "mrr"),
            cell("int", b),
            cell("int", c),
            cell("p", doc.get(*base, "mcnemar_p", default=None)),
            cell("p", doc.get(*base, "mcnemar_p_holm", default=None)),
        ]
        if registered:
            row += [
                derived(
                    f"{num(doc.value(*base, 'reference_side', 'rca_coverage'))} → "
                    f"{num(doc.value(*base, 'variant_side', 'rca_coverage'))}",
                    "ghép",
                    doc.get(*base, "reference_side", "rca_coverage").ref,
                    doc.get(*base, "variant_side", "rca_coverage").ref,
                ),
                derived(
                    f"{num(doc.value(*base, 'reference_side', 'conditional_average_rank'), 2)} → "
                    f"{num(doc.value(*base, 'variant_side', 'conditional_average_rank'), 2)}",
                    "ghép",
                    doc.get(*base, "reference_side", "conditional_average_rank").ref,
                    doc.get(*base, "variant_side", "conditional_average_rank").ref,
                ),
                cell("conclusion", doc.get(*base, "mcnemar_p_holm", default=None), b, c),
            ]
        else:
            row.append(cell("counts", doc.get(*base, "variant_status_counts", default=None)))
        table.add(row)


_DELTA_COLUMNS = [
    "Cặp",
    "Top-1 (mốc → biến thể)",
    "ΔTop-1",
    "ΔTop-3",
    "ΔMRR",
    "b (mốc đúng, biến thể sai)",
    "c (biến thể đúng, mốc sai)",
]


def e3_deltas(art: Artifacts) -> list[Table]:
    tables = []
    for method in E3_METHODS:
        doc = art.doc(f"compare/e3-variants-{method}.json")
        table = Table(
            f"e3-deltas-{method}",
            f"E3 (mô tả): {METHOD_NAMES[method]}, biến thể − {FULL} (Top-1/Top-3/MRR"
            " end-to-end, CI 95% bootstrap ghép cặp)",
            ["Điều kiện", *_DELTA_COLUMNS, "p (mô tả)", "p Holm (mô tả)", "Trạng thái biến thể"],
            sources=[
                f"compare/e3-variants-{method}.json: `conditions.<điều kiện>` (`reference`,"
                " `variant`, `delta_ci`, `reference_only_top1`, `variant_only_top1`, `mcnemar_p`,"
                " `mcnemar_p_holm`, `variant_status_counts`)"
            ],
            notes=[
                "Họ `e3-telemetry` (m = 6) chỉ mô tả: p không dùng cho kết luận (bản đăng ký"
                " mục 2.3). Delta âm là giảm khi suy giảm.",
            ],
        )
        _variants_table(table, doc, E3_CONDITIONS, registered=False)
        tables.append(table)
    return tables


def e5_family(art: Artifacts) -> Table:
    doc = art.doc("compare/e5.json")
    table = Table(
        "e5-family",
        "E5 (đăng ký): họ `e5-ablation`, m = 5 — bản engine đầy đủ so với từng ablation",
        [
            "Biến thể",
            *_DELTA_COLUMNS,
            "p McNemar",
            "p Holm",
            "rca_coverage (mốc → biến thể)",
            "Average Rank conditional (mốc → biến thể)",
            "Kết luận",
        ],
        sources=[
            "compare/e5.json: `conditions.<biến thể>` (`reference`, `variant`, `delta_ci`,"
            " `reference_only_top1`, `variant_only_top1`, `mcnemar_p`, `mcnemar_p_holm`,"
            " `reference_side`, `variant_side`)"
        ],
        notes=[
            "Delta = ablation − đầy đủ; hướng kỳ vọng b > c (bản đăng ký mục 2.5). Đạt khi p Holm"
            " < 0,05 và b > c. p ≥ 0,05 không có nghĩa ablation không làm giảm.",
            "Mức tối thiểu: 8 cặp bất đồng cùng chiều (bản đăng ký mục 3).",
        ],
    )
    _variants_table(table, doc, E5_CONDITIONS, registered=True)
    return table


def per_case_deltas(art: Artifacts) -> Table:
    table = Table(
        "e3-e5-per-case",
        "E3, E5 theo case: ΔTop-1 / ΔMRR (biến thể − mốc), số cặp",
        ["Phương pháp", "Điều kiện"] + list(CASES),
        sources=[
            "compare/e3-variants-<phương pháp>.json, compare/e5.json:"
            " `conditions.<điều kiện>.per_case.<case>` (`n_pairs`, `delta_top1`, `delta_mrr`)"
        ],
        notes=["Mô tả, không có CI theo case."],
    )
    groups = [
        (method, f"compare/e3-variants-{method}.json", E3_CONDITIONS) for method in E3_METHODS
    ]
    groups.append(("rca-engine", "compare/e5.json", E5_CONDITIONS))
    for method, rel, conditions in groups:
        doc = art.doc(rel)
        for condition in conditions:
            row = [label(METHOD_NAMES[method]), label(condition)]
            for case in CASES:
                base = ("conditions", condition, "per_case", case)
                top1 = doc.get(*base, "delta_top1", default=None)
                mrr = doc.get(*base, "delta_mrr", default=None)
                pairs = doc.get(*base, "n_pairs", default=None)
                row.append(
                    derived(
                        f"{cell('signed3', top1).text} / {cell('signed3', mrr).text}"
                        f" (n {integer(pairs.value)})",
                        "ghép",
                        top1.ref,
                        mrr.ref,
                        pairs.ref,
                    )
                )
            table.add(row)
    return table


def _delay_median(doc: Doc):
    return doc.get("summary", "detection_delay", "median_seconds", default=None)


def detection_deltas(art: Artifacts) -> Table:
    """Phát hiện của từng điều kiện (detection artifact `fused` trên tập run RCA) và hiệu so với
    `rq4-full`; thêm `e5-detector-robust-z`."""
    table = Table(
        "e3-e5-detection",
        "Phát hiện theo điều kiện trên tập run RCA (fused; e5-detector-robust-z: robust z)",
        [
            "Điều kiện",
            "Fault run",
            "TP",
            "FN",
            "Recall (Δ)",
            "Precision (Δ)",
            "F1 (Δ)",
            "Độ trễ trung vị, giây (Δ)",
        ],
        sources=[
            "rca/<điều kiện>/detection.json: `summary.pooled`, `summary.detection_delay`;"
            f" Δ = điều kiện − {FULL}"
        ],
        notes=["Mô tả (bản đăng ký mục 2.3 dòng Kèm, mục 2.5 dòng Chỉ mô tả)."],
    )
    reference = art.doc(f"rca/{FULL}/detection.json")
    for condition in (FULL, *E3_CONDITIONS, "e5-detector-robust-z"):
        doc = art.doc(f"rca/{condition}/detection.json")
        row = [
            label(condition),
            cell("int", doc.get("summary", "pooled", "n_fault_runs")),
            cell("int", doc.get("summary", "pooled", "tp")),
            cell("int", doc.get("summary", "pooled", "fn")),
        ]
        for metric in ("recall", "precision", "f1"):
            mine = doc.get("summary", "pooled", metric, default=None)
            base = reference.get("summary", "pooled", metric, default=None)
            row.append(_with_delta(mine, base, 3))
        row.append(_with_delta(_delay_median(doc), _delay_median(reference), 1))
        table.add(row)
    return table


def _with_delta(mine, base, digits: int):
    if mine.value is None or base.value is None:
        delta = "—"
    else:
        value = mine.value - base.value
        delta = ("+" if value > 0 else "") + num(value, digits)
    return derived(f"{num(mine.value, digits)} ({delta})", "hiệu số", mine.ref, base.ref)


def all_tables(art: Artifacts) -> list[Table]:
    return [
        e3_family(art),
        e3_remaining(art),
        *e3_deltas(art),
        e5_family(art),
        per_case_deltas(art),
        detection_deltas(art),
    ]
