"""Bảng E2 (bảng chính RCA), E4 (chi phí chẩn đoán) và ma trận theo run (độ ổn định).

Nguồn: `rca/<điều kiện>/<phương pháp>.json` (`evaluate-rca --final-test`), `compare/e2-*.json`
(`compare-rca`), `compare/e4-engine.json`. Bản đăng ký mục 2.2, 2.4.
"""

from __future__ import annotations

import statistics

from .fmt import integer, num
from .load import CASES, FULL, METHOD_NAMES, METHODS, Artifacts, Doc
from .model import Cell, Table, cell, derived, label

E2_MAIN = ("static-threshold", "max-anomaly", "simplerca", "baro")
E2_DESCRIPTIVE = ("base-manual-auto", "earliest-anomaly", "graph-aware-simple")


def _stat(doc: Doc, scope: str, metric: str) -> Cell:
    base = ("statistics", "variant", scope, metric)
    return cell(
        "ci3",
        doc.get(*base, "point", default=None),
        doc.get(*base, "ci_low", default=None),
        doc.get(*base, "ci_high", default=None),
    )


def methods(art: Artifacts, condition: str = FULL) -> Table:
    table = Table(
        f"e2-methods-{condition}" if condition != FULL else "e2-methods",
        f"E2: RCA end-to-end trên mọi eligible fault run ({condition}; CI 95% bootstrap)",
        [
            "Phương pháp",
            "n",
            "Top-1 đúng",
            "Top-1",
            "Top-3",
            "MRR",
            "rca_coverage",
            "insufficient_evidence",
            "Owner-level Top-1 (phụ)",
        ],
        sources=[
            f"rca/{condition}/<phương pháp>.json: `summary.end_to_end`,"
            " `statistics.variant.end_to_end`, `summary.coverage`, `summary.owner_level`;"
            " mốc: `references` của `rca-engine.json`"
        ],
        notes=[
            "End-to-end: không có incident matched, không có output hoặc insufficient_evidence là"
            " miss, reciprocal rank 0 (protocol mục 18.6).",
            "Owner-level là diagnostic phụ, không thuộc giả thuyết nào (bản đăng ký mục 9).",
        ],
    )
    for method in METHODS:
        doc = art.doc(f"rca/{condition}/{method}.json")
        table.add(
            [
                label(METHOD_NAMES[method]),
                cell("int", doc.get("summary", "end_to_end", "n")),
                cell(
                    "hits",
                    doc.get("summary", "end_to_end", "top1_hits"),
                    doc.get("summary", "end_to_end", "n"),
                ),
                _stat(doc, "end_to_end", "top1"),
                _stat(doc, "end_to_end", "top3"),
                _stat(doc, "end_to_end", "mrr"),
                cell("num3", doc.get("summary", "coverage", "rca_coverage")),
                cell("int", doc.get("summary", "coverage", "insufficient_evidence_runs")),
                cell(
                    "hits",
                    doc.get("summary", "owner_level", "top1_hits"),
                    doc.get("summary", "owner_level", "n"),
                ),
            ]
        )
    engine = art.doc(f"rca/{condition}/rca-engine.json")
    for key, name in (
        ("random_ranking_reference", "Random (mốc)"),
        ("constant_ranking_reference", "Xếp hạng hằng (mốc)"),
    ):
        base = ("references", key, "end_to_end")
        table.add(
            [
                label(name),
                cell("int", engine.get(*base, "n")),
                cell("hits", engine.get(*base, "top1_hits"), engine.get(*base, "n")),
                cell("num3", engine.get(*base, "top1")),
                cell("num3", engine.get(*base, "top3")),
                cell("num3", engine.get(*base, "mrr")),
                cell("num3", engine.get("references", key, "coverage", "rca_coverage")),
                cell(
                    "int",
                    engine.get("references", key, "coverage", "insufficient_evidence_runs"),
                ),
                label("—"),
            ]
        )
    expectation = ("references", "random_ranking_reference", "expectation")
    table.add(
        [
            label("Random (kỳ vọng giải tích)"),
            label("—"),
            label("—"),
            cell("num3", engine.get(*expectation, "top1", default=None)),
            cell("num3", engine.get(*expectation, "top3", default=None)),
            cell("num3", engine.get(*expectation, "mrr", default=None)),
            label("—"),
            label("—"),
            label("—"),
        ]
    )
    return table


def conditional(art: Artifacts) -> Table:
    table = Table(
        "e2-conditional",
        f"E2: RCA conditional (chỉ run có incident matched và output; {FULL})",
        ["Phương pháp", "n conditional", "Top-1", "Top-3", "MRR", "Average Rank"],
        sources=[
            f"rca/{FULL}/<phương pháp>.json: `summary.conditional`,"
            " `statistics.variant.conditional`"
        ],
        notes=["Chỉ số chính là end-to-end; conditional báo kèm (protocol mục 20.3)."],
    )
    for method in METHODS:
        doc = art.doc(f"rca/{FULL}/{method}.json")
        table.add(
            [
                label(METHOD_NAMES[method]),
                cell("int", doc.get("summary", "conditional", "n")),
                _stat(doc, "conditional", "top1"),
                _stat(doc, "conditional", "top3"),
                _stat(doc, "conditional", "mrr"),
                cell("num2", doc.get("summary", "conditional", "average_rank", default=None)),
            ]
        )
    return table


def _comparison_rows(table: Table, doc: Doc, others: tuple[str, ...], registered: bool) -> None:
    for method in others:
        key = f"{FULL}-{method}"
        base = ("comparisons", key)
        b = doc.get(*base, "primary_only_top1")
        c = doc.get(*base, "other_only_top1")
        row = [
            label(METHOD_NAMES[method]),
            cell("int", doc.get(*base, "n_pairs")),
            cell("int", b),
            cell("int", c),
        ]
        diff = ("comparisons", key, "mrr_difference")
        mrr = cell(
            "ci_signed3",
            doc.get(*diff, "point", default=None),
            doc.get(*diff, "ci_low", default=None),
            doc.get(*diff, "ci_high", default=None),
        )
        if registered:
            p_holm = doc.get(*base, "mcnemar_p_holm", default=None)
            row += [
                cell("p", doc.get(*base, "mcnemar_p", default=None)),
                cell("p", p_holm),
                mrr,
                cell("conclusion", p_holm, b, c),
            ]
        else:
            row.append(mrr)
        table.add(row)


def e2_main(art: Artifacts) -> Table:
    doc = art.doc("compare/e2-main.json")
    table = Table(
        "e2-main",
        "E2 (đăng ký): họ `e2-main`, m = 4 — RCA engine so với từng baseline, Top-1 end-to-end",
        [
            "Baseline",
            "Cặp",
            "b (engine đúng, baseline sai)",
            "c (baseline đúng, engine sai)",
            "p McNemar",
            "p Holm",
            "Chênh lệch MRR (engine − baseline)",
            "Kết luận",
        ],
        sources=[
            "compare/e2-main.json: `comparisons.rq4-full-<baseline>`"
            " (`primary_only_top1`, `other_only_top1`, `mcnemar_p`, `mcnemar_p_holm`,"
            " `mrr_difference`)"
        ],
        notes=[
            "Đạt khi p Holm < 0,05 và b > c (bản đăng ký mục 1.3). McNemar exact hai phía.",
            "Mức tối thiểu: 8 cặp bất đồng cùng chiều (bản đăng ký mục 3).",
        ],
    )
    _comparison_rows(table, doc, E2_MAIN, registered=True)
    return table


def e2_descriptive(art: Artifacts) -> Table:
    doc = art.doc("compare/e2-descriptive.json")
    table = Table(
        "e2-descriptive",
        "E2 (mô tả): RCA engine so với base-manual-auto, Earliest anomaly, Graph-aware simple",
        [
            "Phương pháp",
            "Cặp",
            "b (engine đúng, phía kia sai)",
            "c (phía kia đúng, engine sai)",
            "Chênh lệch MRR (engine − phía kia)",
        ],
        sources=["compare/e2-descriptive.json: `comparisons.rq4-full-<phương pháp>`"],
        notes=[
            "Không có hướng kỳ vọng, không kiểm định; p trong artifact không dùng cho kết luận"
            " (bản đăng ký mục 2.2).",
        ],
    )
    _comparison_rows(table, doc, E2_DESCRIPTIVE, registered=False)
    return table


def per_case(art: Artifacts) -> Table:
    columns = ["Phương pháp"] + [f"{case}: Top-1 / MRR" for case in CASES]
    table = Table(
        "e2-per-case",
        f"E2 theo case: Top-1 đúng / n và MRR end-to-end ({FULL})",
        columns,
        sources=[f"rca/{FULL}/<phương pháp>.json: `summary.per_case.<case>.end_to_end`"],
        notes=["Không có CI theo case trong artifact."],
    )
    for method in METHODS:
        doc = art.doc(f"rca/{FULL}/{method}.json")
        row = [label(METHOD_NAMES[method])]
        for case in CASES:
            base = ("summary", "per_case", case, "end_to_end")
            top1 = doc.get(*base, "top1_hits", default=None)
            n = doc.get(*base, "n", default=None)
            mrr = doc.get(*base, "mrr", default=None)
            row.append(
                derived(
                    f"{integer(top1.value)}/{integer(n.value)}; {num(mrr.value)}",
                    "ghép",
                    top1.ref,
                    n.ref,
                    mrr.ref,
                )
            )
        table.add(row)
    return table


def _run_order(art: Artifacts, doc: Doc) -> list[tuple[int, dict]]:
    """Vị trí trong `runs` của mọi fault run eligible, xếp theo case rồi lần lặp."""
    items = []
    for index, run in enumerate(doc.value("runs")):
        if run.get("case_id") is None:
            continue
        slot = art.slot_of(run["run_id"])
        items.append((slot.get("case") or "", slot.get("repeat_index") or 0, index, run))
    return [(index, run) for _case, _repeat, index, run in sorted(items, key=lambda x: x[:3])]


def per_run(art: Artifacts, condition: str = FULL) -> Table:
    columns = ["Slot", "Case", "Lần lặp", "Cao điểm"] + [METHOD_NAMES[m] for m in METHODS]
    table = Table(
        "rca-per-run" if condition == FULL else f"rca-per-run-{condition}",
        f"RCA theo run ({condition}): ✓/✗ Top-1 end-to-end, kèm hạng của service gốc",
        columns,
        sources=[
            f"rca/{condition}/<phương pháp>.json: `runs[].end_to_end_top1_hit`,"
            " `runs[].predicted_rank`"
        ],
        notes=[
            "Hạng `—`: không có ranking đánh giá được (miss end-to-end).",
            "Lần lặp 2–4 cùng kế hoạch phiên và lịch fault, chỉ khác seed; lần lặp 5 ở cao điểm"
            " healthy-spike (công bố trước điểm 14). Mô tả theo plan v0.4 tuần 20.",
        ],
    )
    docs = {method: art.doc(f"rca/{condition}/{method}.json") for method in METHODS}
    for _index, run in _run_order(art, docs["rca-engine"]):
        run_id = run["run_id"]
        slot = art.slot_of(run_id)
        row = [
            label(slot["slot_id"]),
            label(slot.get("case")),
            label(slot.get("repeat_index")),
            label("có" if slot.get("align_peak") else "không"),
        ]
        for method in METHODS:
            doc = docs[method]
            position = next(
                (i for i, item in enumerate(doc.value("runs")) if item["run_id"] == run_id), None
            )
            if position is None:
                row.append(label("không có"))
                continue
            hit = doc.get("runs", position, "end_to_end_top1_hit")
            rank = doc.get("runs", position, "predicted_rank", default=None)
            row.append(
                derived(
                    f"{cell('mark', hit).text} {integer(rank.value)}", "ghép", hit.ref, rank.ref
                )
            )
        table.add(row)
    return table


def denominators(art: Artifacts) -> Table:
    table = Table(
        "rca-denominators",
        f"RCA: mẫu số và độ phủ ({FULL})",
        [
            "Phương pháp",
            "Run",
            "Fault run",
            "Bị loại",
            "Eligible",
            "Matched",
            "Có output",
            "Thiếu output",
            "Chỉ diagnostic",
            "Version",
        ],
        sources=[
            f"rca/{FULL}/<phương pháp>.json: `summary.n_runs`, `summary.n_fault_runs`,"
            " `summary.excluded_count`, `summary.coverage`, `model.version`"
        ],
    )
    for method in METHODS:
        doc = art.doc(f"rca/{FULL}/{method}.json")
        coverage = ("summary", "coverage")
        table.add(
            [
                label(METHOD_NAMES[method]),
                cell("int", doc.get("summary", "n_runs")),
                cell("int", doc.get("summary", "n_fault_runs")),
                cell("int", doc.get("summary", "excluded_count")),
                cell("int", doc.get(*coverage, "eligible_fault_runs")),
                cell("int", doc.get(*coverage, "matched_detected_runs")),
                cell("int", doc.get(*coverage, "rca_output_runs")),
                cell("int", doc.get(*coverage, "rca_output_missing_runs")),
                cell("int", doc.get(*coverage, "diagnostic_only_runs")),
                cell("text", doc.get("model", "version", default=None)),
            ]
        )
    return table


def _spread(values: list[float]) -> str:
    if not values:
        return "—"
    return f"{num(statistics.median(values), 1)} ({integer(min(values))}–{integer(max(values))})"


def manual_cost(art: Artifacts) -> Table:
    """E4 phía `base-manual-auto`: số artifact mở (không gồm thời gian, đo lúc máy bận)."""
    table = Table(
        "e4-manual-cost",
        "E4: số artifact base-manual-auto mở tới khi kết luận, theo case — trung vị (min–max)",
        [
            "Điều kiện",
            "Case",
            "Run",
            "Không có chi phí",
            "Kết luận đúng",
            "Kết luận sai",
            "Artifact tới kết luận (đúng)",
            "Artifact tới kết luận (sai)",
            "Đúng ở artifact thứ",
        ],
        sources=[
            "rca/<điều kiện>/base-manual-auto.json: `summary.diagnosis_cost.<case>`"
            " (`runs`, `runs_without_cost`, `correct_runs`, `incorrect_runs`,"
            " `artifacts_to_conclusion_correct`, `artifacts_to_conclusion_incorrect`,"
            " `correct_at_artifact`)"
        ],
        notes=[
            "Không báo `t_base_seconds_*`: thời gian trong artifact đo lúc máy bận (README"
            " final-test-v1); thời gian E4 lấy từ benchmark task-05 tuần 20.",
            "Chỉ mô tả, không kiểm định (bản đăng ký mục 2.4).",
        ],
    )
    for condition in (FULL, "rq4-trace-keep10", "rq4-drop-t"):
        doc = art.doc(f"rca/{condition}/base-manual-auto.json")
        for case in CASES:
            base = ("summary", "diagnosis_cost", case)
            row = [
                label(condition),
                label(case),
                cell("int", doc.get(*base, "runs", default=None)),
                cell("int", doc.get(*base, "runs_without_cost", default=None)),
                cell("int", doc.get(*base, "correct_runs", default=None)),
                cell("int", doc.get(*base, "incorrect_runs", default=None)),
            ]
            for key in (
                "artifacts_to_conclusion_correct",
                "artifacts_to_conclusion_incorrect",
                "correct_at_artifact",
            ):
                median = doc.get(*base, key, "median", default=None)
                low = doc.get(*base, key, "min", default=None)
                high = doc.get(*base, key, "max", default=None)
                text = (
                    "—"
                    if median.value is None
                    else f"{num(median.value, 1)} ({integer(low.value)}–{integer(high.value)})"
                )
                row.append(derived(text, "ghép", median.ref, low.ref, high.ref))
            table.add(row)
    return table


def engine_evidence(art: Artifacts) -> Table:
    """E4 phía engine: số evidence của `ranking[0]` (`e4-engine.json`), tách run đúng/sai Top-1."""
    e4 = art.doc("compare/e4-engine.json")
    engine = art.doc(f"rca/{FULL}/rca-engine.json")
    hit_of = {run["run_id"]: run.get("end_to_end_top1_hit") for run in engine.value("runs")}
    table = Table(
        "e4-engine-evidence",
        "E4: số evidence engine trả sẵn ở hạng 1 (incident matched) theo case, trung vị (min–max)",
        ["Case", "Run có incident matched", "Engine đúng Top-1", "Engine sai Top-1", "Không đếm"],
        sources=[
            "compare/e4-engine.json: `runs[].evidence_top1`, `not_counted`;"
            f" đúng/sai: rca/{FULL}/rca-engine.json `runs[].end_to_end_top1_hit`"
        ],
        notes=[
            "Đếm `ranking[0].evidence`, không dùng `evidence_count` của artifact (bản đăng ký"
            " mục 11). Không báo `T_engine_seconds` (đo lúc máy bận).",
        ],
    )
    not_counted = len(e4.value("not_counted"))
    for case in CASES:
        right, wrong, without = [], [], 0
        for run in e4.value("runs"):
            if run.get("case_id") != case:
                continue
            if run.get("evidence_top1") is None:
                without += 1
            elif hit_of.get(run["run_id"]):
                right.append(run["evidence_top1"])
            else:
                wrong.append(run["evidence_top1"])
        table.add(
            [
                label(case),
                derived(str(len(right) + len(wrong)), "đếm", f"{e4.rel}#/runs"),
                derived(f"{len(right)} run: {_spread(right)}", "trung vị", f"{e4.rel}#/runs"),
                derived(f"{len(wrong)} run: {_spread(wrong)}", "trung vị", f"{e4.rel}#/runs"),
                derived(
                    f"{without} không matched; {not_counted} không eligible",
                    "đếm",
                    f"{e4.rel}#/runs",
                    f"{e4.rel}#/not_counted",
                ),
            ]
        )
    return table


def cost_per_run(art: Artifacts) -> Table:
    manual = art.doc(f"rca/{FULL}/base-manual-auto.json")
    e4 = art.doc("compare/e4-engine.json")
    evidence = {run["run_id"]: index for index, run in enumerate(e4.value("runs"))}
    table = Table(
        "e4-per-run",
        f"E4 theo run ({FULL}): artifact base-manual-auto mở và evidence engine trả sẵn",
        [
            "Slot",
            "N_trace",
            "N_metric_query",
            "N_log_query",
            "N_total",
            "base-manual-auto đúng",
            "Đúng ở artifact thứ",
            "Evidence engine (hạng 1)",
        ],
        sources=[
            f"rca/{FULL}/base-manual-auto.json: `runs[].diagnosis_cost`;"
            " compare/e4-engine.json: `runs[].evidence_top1`"
        ],
    )
    for index, run in _run_order(art, manual):
        base = ("runs", index, "diagnosis_cost")
        position = evidence.get(run["run_id"])
        table.add(
            [
                label(art.slot_id(run["run_id"])),
                cell("int", manual.get(*base, "N_trace", default=None)),
                cell("int", manual.get(*base, "N_metric_query", default=None)),
                cell("int", manual.get(*base, "N_log_query", default=None)),
                cell("int", manual.get(*base, "N_total", default=None)),
                cell("mark", manual.get(*base, "conclusion_correct", default=None)),
                cell("int", manual.get(*base, "correct_at_artifact", default=None)),
                cell("int", e4.get("runs", position, "evidence_top1", default=None))
                if position is not None
                else label("—"),
            ]
        )
    return table


TABLES = (
    methods,
    conditional,
    e2_main,
    e2_descriptive,
    per_case,
    per_run,
    denominators,
    manual_cost,
    engine_evidence,
    cost_per_run,
)
