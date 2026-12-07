"""Bảng E2 (bảng chính RCA), E4 (chi phí chẩn đoán) và ma trận theo run (độ ổn định).

Nguồn: `rca/<điều kiện>/<phương pháp>.json` (`evaluate-rca --final-test`), `compare/e2-*.json`
(`compare-rca`), `compare/e4-engine.json`. Bản đăng ký mục 2.2, 2.4.
"""

from __future__ import annotations

import statistics

from .fmt import integer, num
from .fmt import text as fmt_text
from .load import (
    CASES,
    E3_CONDITIONS,
    E5_CONDITIONS,
    FULL,
    METHOD_NAMES,
    METHODS,
    ArtifactError,
    Artifacts,
    Doc,
    require,
    run_positions,
)
from .model import Cell, Ref, Table, cell, derived, label

E2_MAIN = ("static-threshold", "max-anomaly", "simplerca", "baro")
E2_DESCRIPTIVE = ("base-manual-auto", "earliest-anomaly", "graph-aware-simple")
PRIMARY = f"{FULL}-rca-engine"
#: Mọi thư mục `rca/<điều kiện>/` của campaign (E2, E3, E5).
RCA_CONDITIONS = (FULL, *E3_CONDITIONS, *E5_CONDITIONS)
#: Điều kiện có detection artifact riêng; ablation E5 khác dùng lại detection của `rq4-full`.
DETECTION_CONDITIONS = (FULL, *E3_CONDITIONS, "e5-detector-robust-z")
RUN_SET = "sanity/rca-runs.txt"


def fault_rows(doc: Doc) -> dict[str, int]:
    """Vị trí của fault run được chấm (`eligible` hoặc `diagnostic_only`), như
    `harness.eligible_fault_rows` của code đã freeze."""
    positions = run_positions(doc)
    return {
        run_id: index
        for run_id, index in positions.items()
        if doc.value("runs", index, "case_id", default=None) is not None
        and doc.value("runs", index, "inclusion_status") in ("eligible", "diagnostic_only")
    }


def counted_pairs(
    art: Artifacts, condition: str, other: str, primary: str = "rca-engine"
) -> tuple[int, int, int, str, str]:
    """(cặp, b, c) đếm từ `end_to_end_top1_hit` như `harness.paired_methods` của code đã freeze:
    fault run `eligible` hoặc `diagnostic_only`, hai phía phải cùng tập run."""
    mine_doc = art.doc(f"rca/{condition}/{primary}.json")
    their_doc = art.doc(f"rca/{condition}/{other}.json")
    mine_rows, their_rows = fault_rows(mine_doc), fault_rows(their_doc)
    if set(mine_rows) != set(their_rows):
        raise ArtifactError(
            f"{condition}: tập fault run được chấm của {primary} và {other} khác nhau"
        )
    b = c = 0
    for run_id in sorted(mine_rows):
        mine = bool(mine_doc.value("runs", mine_rows[run_id], "end_to_end_top1_hit"))
        theirs = bool(their_doc.value("runs", their_rows[run_id], "end_to_end_top1_hit"))
        b += mine and not theirs
        c += theirs and not mine
    return len(mine_rows), b, c, f"{mine_doc.rel}#/runs", f"{their_doc.rel}#/runs"


def check_counts(doc: Doc, base: tuple[str, ...], pairs: int, b: int, c: int) -> None:
    """Số cặp, b, c trong output `compare-*` phải bằng số đếm lại từ `runs` của hai artifact."""
    for key, counted in (("n_pairs", pairs), ("primary_only_top1", b), ("other_only_top1", c)):
        found = doc.value(*base, key)
        require(
            found == counted,
            f"{doc.rel}: {'/'.join(base)}/{key} = {found} khác số đếm từ artifact ({counted})",
        )


def registered_statistics(doc: Doc, key: str, p_holm: Ref, b: Ref, c: Ref) -> None:
    """Họ đăng ký phải có p Holm và b, c nguyên; thiếu thì dừng, không in "chưa có thống kê"."""
    if not isinstance(p_holm.value, int | float) or isinstance(p_holm.value, bool):
        raise ArtifactError(f"{doc.rel}: {key} thiếu mcnemar_p_holm của họ đăng ký")
    for ref in (b, c):
        if not isinstance(ref.value, int) or isinstance(ref.value, bool):
            raise ArtifactError(f"{doc.rel}: {key} có số cặp bất đồng không nguyên ({ref.ref})")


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
            "Owner-level Top-1 (conditional, phụ)",
            "Owner-level Top-3 (conditional, phụ)",
        ],
        sources=[
            f"rca/{condition}/<phương pháp>.json: `summary.end_to_end`,"
            " `statistics.variant.end_to_end`, `summary.coverage`, `summary.owner_level`;"
            " mốc: `references` của `rca-engine.json`"
        ],
        notes=[
            "End-to-end: không có incident matched, không có output hoặc insufficient_evidence là"
            " miss, reciprocal rank 0 (protocol mục 18.6).",
            "Owner-level là diagnostic phụ, không thuộc giả thuyết nào (bản đăng ký mục 9); mẫu số"
            " là run conditional (incident matched có ranking), không phải mọi eligible fault run.",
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
                cell(
                    "hits",
                    doc.get("summary", "owner_level", "top3_hits"),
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


def _check_comparison(art: Artifacts, doc: Doc, others: tuple[str, ...]) -> None:
    """`compare-rca` của E2: đúng phương pháp chính (cả artifact id), đúng tập so sánh (họ Holm
    của artifact), số cặp và b, c khớp số đếm lại từ `runs` của hai phía."""
    require(doc.value("schema") == "rca-comparison.v1", f"{doc.rel}: schema lạ")
    require(doc.value("final_test") is True, f"{doc.rel}: final_test không phải true")
    require(doc.value("primary") == PRIMARY, f"{doc.rel}: primary khác {PRIMARY}")
    engine = art.doc(f"rca/{FULL}/rca-engine.json")
    require(
        doc.value("primary_artifact_id") == engine.value("evaluation_artifact_id"),
        f"{doc.rel}: primary_artifact_id khác {engine.rel}",
    )
    expected = {f"{FULL}-{method}" for method in others}
    found = set(doc.value("comparisons"))
    require(found == expected, f"{doc.rel}: tập so sánh {sorted(found)} khác {sorted(expected)}")
    for method in others:
        pairs, b, c, _mine, _theirs = counted_pairs(art, FULL, method)
        check_counts(doc, ("comparisons", f"{FULL}-{method}"), pairs, b, c)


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
            registered_statistics(doc, key, p_holm, b, c)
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
    _check_comparison(art, doc, E2_MAIN)
    table = Table(
        "e2-main",
        f"E2 (đăng ký): họ `e2-main`, m = {len(doc.value('comparisons'))} — RCA engine so với"
        " từng baseline, Top-1 end-to-end",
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
    _check_comparison(art, doc, E2_DESCRIPTIVE)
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
        sources=[
            f"rca/{FULL}/<phương pháp>.json: `summary.per_case.<case>.end_to_end`; mốc:"
            " `references.<mốc>.per_case.<case>.end_to_end` của `rca-engine.json`"
        ],
        notes=["Không có CI theo case trong artifact."],
    )
    engine = art.doc(f"rca/{FULL}/rca-engine.json")
    rows = [(METHOD_NAMES[m], art.doc(f"rca/{FULL}/{m}.json"), ("summary",)) for m in METHODS]
    rows += [
        ("Random (mốc)", engine, ("references", "random_ranking_reference")),
        ("Xếp hạng hằng (mốc)", engine, ("references", "constant_ranking_reference")),
    ]
    for name, doc, prefix in rows:
        row = [label(name)]
        for case in CASES:
            base = (*prefix, "per_case", case, "end_to_end")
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
    """Vị trí trong `runs` của mọi fault run được chấm, xếp theo case rồi lần lặp."""
    items = []
    for run_id, index in fault_rows(doc).items():
        run = doc.value("runs", index)
        slot = art.slot_of(run_id, slot_id=run.get("slot_id"))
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
    positions = {method: run_positions(doc) for method, doc in docs.items()}
    reference = set(fault_rows(docs["rca-engine"]))
    for doc in docs.values():
        require(
            set(fault_rows(doc)) == reference,
            f"{doc.rel}: tập fault run được chấm khác rca-engine.json",
        )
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
            position = positions[method][run_id]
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
            "Loại theo lý do",
            "Eligible",
            "Matched",
            "Có output",
            "insufficient_evidence",
            "Thiếu output",
            "Chỉ diagnostic",
            "Diagnostic theo lý do",
            "Version",
        ],
        sources=[
            f"rca/{FULL}/<phương pháp>.json: `summary.n_runs`, `summary.n_fault_runs`,"
            " `summary.excluded_count`, `summary.excluded_by_reason`, `summary.coverage`,"
            " `summary.diagnostic_only_by_reason`, `model.config_ref`,"
            " `evaluation_config_version`, `candidate_set_version`"
        ],
        notes=[
            "Theo lý do ghi `lý do (số run): tên run`. Version ghi config phương pháp; config"
            " đánh giá; tập ứng viên.",
        ],
    )
    for method in METHODS:
        doc = art.doc(f"rca/{FULL}/{method}.json")
        coverage = ("summary", "coverage")
        versions = [
            doc.get("model", "config_ref", default=None),
            doc.get("evaluation_config_version", default=None),
            doc.get("candidate_set_version", default=None),
        ]
        table.add(
            [
                label(METHOD_NAMES[method]),
                cell("int", doc.get("summary", "n_runs")),
                cell("int", doc.get("summary", "n_fault_runs")),
                cell("int", doc.get("summary", "excluded_count")),
                cell("run_lists", doc.get("summary", "excluded_by_reason")),
                cell("int", doc.get(*coverage, "eligible_fault_runs")),
                cell("int", doc.get(*coverage, "matched_detected_runs")),
                cell("int", doc.get(*coverage, "rca_output_runs")),
                cell("int", doc.get(*coverage, "insufficient_evidence_runs")),
                cell("int", doc.get(*coverage, "rca_output_missing_runs")),
                cell("int", doc.get(*coverage, "diagnostic_only_runs")),
                cell("run_lists", doc.get("summary", "diagnostic_only_by_reason")),
                derived(
                    "; ".join(fmt_text(item.value) for item in versions),
                    "ghép",
                    *(item.ref for item in versions),
                ),
            ]
        )
    return table


def run_set(art: Artifacts) -> Table:
    """Tập run của RCA (16 fault run, `sanity/rca-runs.txt`) và mẫu số phía phát hiện của nó."""
    listed = art.lines(RUN_SET)
    table = Table(
        "rca-run-set",
        "RCA: tập run và mẫu số phía phát hiện theo điều kiện (detection artifact của tập run RCA)",
        ["Điều kiện", "Slot", "Run eligible", "Loại theo lý do", "Run bị thay", "K", "R theo case"],
        sources=[
            f"Tập run: {RUN_SET} ({len(listed)} run, phải trùng `runs[].run_id` của"
            " rca-engine.json mọi điều kiện và của detection.json);"
            " rca/<điều kiện>/detection.json: `summary.n_slots`, `summary.eligible_run_ids`,"
            " `summary.excluded_by_reason`, `summary.replaced_runs`, `summary.K`, `summary.R`"
        ],
    )
    for condition in RCA_CONDITIONS:
        engine = art.doc(f"rca/{condition}/rca-engine.json")
        require(set(run_positions(engine)) == set(listed), f"{engine.rel}: tập run khác {RUN_SET}")
    for condition in DETECTION_CONDITIONS:
        detection = art.doc(f"rca/{condition}/detection.json")
        found = set(run_positions(detection))
        require(found == set(listed), f"{detection.rel}: tập run khác {RUN_SET}")
        eligible = detection.get("summary", "eligible_run_ids")
        table.add(
            [
                label(condition),
                cell("int", detection.get("summary", "n_slots")),
                derived(str(len(eligible.value)), "đếm", eligible.ref),
                cell("run_lists", detection.get("summary", "excluded_by_reason")),
                cell("run_lists", detection.get("summary", "replaced_runs")),
                cell("int", detection.get("summary", "K")),
                cell("counts", detection.get("summary", "R")),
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
            "Run có chi phí",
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
            "Không có chi phí: fault run không bị loại nhưng thiếu output, không có incident"
            " matched hoặc diagnostic_only (`summarize_cost` của harness RCA).",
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
    """E4 phía engine: số evidence của `ranking[0]` (`e4-engine.json`), tách theo kết quả Top-1."""
    e4 = art.doc("compare/e4-engine.json")
    engine = art.doc(f"rca/{FULL}/rca-engine.json")
    positions = run_positions(engine)
    table = Table(
        "e4-engine-evidence",
        "E4: số evidence engine trả sẵn ở hạng 1 (incident matched) theo case, trung vị (min–max)",
        [
            "Case",
            "Run eligible",
            "Engine đúng Top-1",
            "Engine sai Top-1",
            "Không có ranking",
            "Không có incident matched",
            "Không eligible",
        ],
        sources=[
            "compare/e4-engine.json: `runs[].evidence_top1`, `.incident_id`, `not_counted`;"
            f" kết quả: rca/{FULL}/rca-engine.json `runs[].end_to_end_top1_hit`,"
            " `.ranking_produced`, `.verdict`"
        ],
        notes=[
            "Đếm `ranking[0].evidence`, không dùng `evidence_count` của artifact (bản đăng ký"
            " mục 11). Không báo `T_engine_seconds` (đo lúc máy bận).",
            "Không có ranking: incident matched nhưng engine trả insufficient_evidence hoặc không"
            " có output (script E4 ghi 0 evidence); tách riêng, không tính vào đúng/sai.",
        ],
    )
    refs = (f"{e4.rel}#/runs", f"{engine.rel}#/runs")
    for case in CASES:
        right: list[int] = []
        wrong: list[int] = []
        no_ranking: dict[str, int] = {}
        unmatched = eligible = 0
        for run in e4.value("runs"):
            if run.get("case_id") != case:
                continue
            eligible += 1
            require(run["run_id"] in positions, f"{e4.rel}: run {run['run_id']} thiếu ở engine")
            outcome = engine.value("runs", positions[run["run_id"]])
            if not run.get("incident_id"):
                require("evidence_top1" not in run, f"{e4.rel}: run không matched có evidence")
                unmatched += 1
            elif not outcome.get("ranking_produced"):
                verdict = outcome.get("verdict") or "không có output"
                no_ranking[verdict] = no_ranking.get(verdict, 0) + 1
            elif outcome.get("end_to_end_top1_hit"):
                right.append(run["evidence_top1"])
            else:
                wrong.append(run["evidence_top1"])
        not_counted = [
            item
            for item in e4.value("not_counted")
            if art.slot_of(item["run_id"]).get("case") == case
        ]
        no_ranking_text = (
            f"{sum(no_ranking.values())} ("
            + ", ".join(f"{key} {no_ranking[key]}" for key in sorted(no_ranking))
            + ")"
            if no_ranking
            else "0"
        )
        table.add(
            [
                label(case),
                derived(str(eligible), "đếm", *refs),
                derived(f"{len(right)} run: {_spread(right)}", "trung vị", *refs),
                derived(f"{len(wrong)} run: {_spread(wrong)}", "trung vị", *refs),
                derived(no_ranking_text, "đếm", *refs),
                derived(str(unmatched), "đếm", *refs),
                derived(str(len(not_counted)), "đếm", f"{e4.rel}#/not_counted"),
            ]
        )
    return table


def _engine_evidence_text(
    e4_run: dict | None, not_counted: dict | None, outcome: dict
) -> str | None:
    """Ô evidence của engine khi không in được số; None khi có ranking (in `evidence_top1`).

    Script E4 đưa run engine không eligible (kể cả `diagnostic_only`) vào `not_counted` và không đọc
    incident của chúng, nên các run đó ghi trạng thái, không ghi "không có incident matched".
    """
    if e4_run is None:
        if not_counted is None:
            raise ArtifactError(f"compare/e4-engine.json: thiếu run {outcome.get('run_id')}")
        return f"không tính ở E4 ({not_counted.get('inclusion_status') or 'không ghi trạng thái'})"
    if not e4_run.get("incident_id"):
        return "không có incident matched"
    if not outcome.get("ranking_produced"):
        return f"không có ranking ({outcome.get('verdict') or 'không có output'})"
    return None


def cost_per_run(art: Artifacts) -> Table:
    manual = art.doc(f"rca/{FULL}/base-manual-auto.json")
    engine = art.doc(f"rca/{FULL}/rca-engine.json")
    engine_positions = run_positions(engine)
    e4 = art.doc("compare/e4-engine.json")
    evidence = {run["run_id"]: index for index, run in enumerate(e4.value("runs"))}
    skipped = {item["run_id"]: index for index, item in enumerate(e4.value("not_counted"))}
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
            " compare/e4-engine.json: `runs[].evidence_top1`, `.incident_id`;"
            f" rca/{FULL}/rca-engine.json: `runs[].ranking_produced`, `.verdict`"
        ],
        notes=[
            "Run engine không trả ranking ghi lý do thay cho số (script E4 ghi 0 evidence cho"
            " các run này; bảng `e4-engine-evidence` cũng tách riêng).",
        ],
    )
    for index, run in _run_order(art, manual):
        run_id = run["run_id"]
        base = ("runs", index, "diagnosis_cost")
        position = evidence.get(run_id)
        e4_run = None if position is None else e4.value("runs", position)
        require(run_id in engine_positions, f"{engine.rel}: thiếu run {run_id}")
        outcome = engine.value("runs", engine_positions[run_id])
        skip = skipped.get(run_id)
        reason = _engine_evidence_text(
            e4_run, None if skip is None else e4.value("not_counted", skip), outcome
        )
        if reason is None:
            evidence_cell = cell("int", e4.get("runs", position, "evidence_top1"))
        else:
            refs = [f"{engine.rel}#/runs/{engine_positions[run_id]}"]
            if position is not None:
                refs.append(f"{e4.rel}#/runs/{position}")
            if skip is not None:
                refs.append(f"{e4.rel}#/not_counted/{skip}")
            evidence_cell = derived(reason, "lý do", *refs)
        table.add(
            [
                label(art.slot_id(run_id)),
                cell("int", manual.get(*base, "N_trace", default=None)),
                cell("int", manual.get(*base, "N_metric_query", default=None)),
                cell("int", manual.get(*base, "N_log_query", default=None)),
                cell("int", manual.get(*base, "N_total", default=None)),
                cell("mark", manual.get(*base, "conclusion_correct", default=None)),
                cell("int", manual.get(*base, "correct_at_artifact", default=None)),
                evidence_cell,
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
    run_set,
    manual_cost,
    engine_evidence,
    cost_per_run,
)
