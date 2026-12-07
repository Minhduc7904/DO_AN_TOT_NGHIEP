"""Test của `ftreport` trên cây artifact dựng tay (`fixtures.py`), không đọc artifact thật.

Kỳ vọng tính tay từ luật của fixture (không chép output của renderer).
Chạy: `cd aiops-platform/training && uv run pytest evaluations/final-test-v1/report/tests`.
"""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

REPORT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPORT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import fixtures  # noqa: E402
from ftreport import fmt, tables_rca  # noqa: E402
from ftreport.build import build_tables, check_documents, verify_index, write  # noqa: E402
from ftreport.load import ArtifactError, Artifacts  # noqa: E402

M = fmt.MINUS


@pytest.fixture
def tree(tmp_path: Path) -> Artifacts:
    root, dataset = fixtures.write_tree(tmp_path / "final-test-v1")
    return Artifacts(root, dataset)


def _tables(art: Artifacts) -> dict:
    return {table.table_id: table for table in build_tables(art)}


def _row(table, *first: str) -> list[str]:
    """Hàng đầu tiên có các ô đầu bằng `first`."""
    return next(
        [c.text for c in row]
        for row in table.rows
        if [c.text for c in row[: len(first)]] == list(first)
    )


def _edit(root: Path, rel: str, change: Callable[[Any], None]) -> None:
    path = root / rel
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def _edited(tmp_path: Path, rel: str, change: Callable[[Any], None]) -> Artifacts:
    root, dataset = fixtures.write_tree(tmp_path / "final-test-v1")
    _edit(root, rel, change)
    return Artifacts(root, dataset)


def _run(data: dict, run_id: str) -> dict:
    return next(run for run in data["runs"] if run["run_id"] == run_id)


def _run_id(case: str, repeat: int) -> str:
    return next(
        slot["run_id"]
        for slot in fixtures.fault_slots()
        if (slot["case"], slot["repeat_index"]) == (case, repeat)
    )


# ---------- định dạng và câu kết luận ----------


def test_number_formats_use_decimal_comma_unicode_minus_and_dash_for_missing():
    assert fmt.num3(0.5) == "0,500"
    assert fmt.num3(-0.25) == f"{M}0,250"
    assert fmt.num3(None) == fmt.MISSING
    assert fmt.num3(float("nan")) == fmt.MISSING
    assert fmt.signed3(0.25) == "+0,250"
    assert fmt.signed3(-0.25) == f"{M}0,250"
    assert fmt.signed3(-0.0001) == "0,000"
    assert fmt.signed3(0.0) == "0,000"
    assert fmt.signed(2.0, 1) == "+2,0"
    assert fmt.ci3(0.5, 0.3, 0.7) == "0,500 [0,300; 0,700]"
    assert fmt.ci3(0.5, None, None) == "0,500 [—]"
    assert fmt.integer(True) == fmt.MISSING
    assert fmt.hits(3, 4) == "3/4"


def test_pvalue_shows_which_side_of_alpha_when_rounding_hides_it():
    assert fmt.pvalue(0.00003) == "<0,0001"
    assert fmt.pvalue(0.03125) == "0,0312"
    assert fmt.pvalue(0.05) == "0,0500"
    assert fmt.pvalue(0.04996) == "0,049960"
    assert fmt.pvalue(0.05004) == "0,050040"


def test_measure_shows_which_side_of_threshold_when_rounding_hides_it():
    assert fmt.measure(0.05, 0.1) == "0,050"
    assert fmt.measure(0.09996, 0.1) == "0,099960"
    assert fmt.measure(-0.1, 0.1) == f"{M}0,100"
    assert fmt.measure(-0.09996, 0.1) == f"{M}0,099960"
    assert fmt.measure(None, 0.1) == fmt.MISSING


def test_run_lists_name_runs_by_reason():
    assert fmt.run_lists({}) == "không"
    assert fmt.run_lists({"b": ["r3"], "a": ["r1", "r2"]}) == "a (2): r1, r2; b (1): r3"
    assert fmt.run_lists(None) == fmt.MISSING


@pytest.mark.parametrize(
    ("p_holm", "b", "c", "expected"),
    [
        (0.01, 9, 1, fmt.PASS),
        (0.01, 1, 9, fmt.REVERSED),
        (0.25, 4, 0, fmt.NOT_ENOUGH),
        (1.0, 0, 0, fmt.NOT_ENOUGH),
        (0.05, 9, 0, fmt.NOT_ENOUGH),
        (None, 9, 0, fmt.NO_STATISTICS),
    ],
)
def test_conclusion_follows_preregistration(p_holm, b, c, expected):
    assert fmt.conclusion(p_holm, b, c) == expected


# ---------- E2 ----------


def test_e2_main_reads_family_and_writes_registered_wording(tree):
    table = _tables(tree)["e2-main"]
    assert "m = 4" in table.title
    assert _row(table, "Ngưỡng tĩnh") == [
        "Ngưỡng tĩnh",
        "16",
        "4",
        "2",
        "0,0200",
        "0,0100",
        "+0,250 [+0,050; +0,450]",
        fmt.PASS,
    ]
    assert _row(table, "Max anomaly")[1:] == [
        "16",
        "1",
        "2",
        "0,0210",
        "0,0110",
        "+0,260 [+0,060; +0,460]",
        fmt.REVERSED,
    ]
    assert _row(table, "SimpleRCA")[-1] == fmt.NOT_ENOUGH
    assert _row(table, "BARO")[-1] == fmt.NOT_ENOUGH


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: d.update(primary="rq4-full-baro"), "primary"),
        (lambda d: d["comparisons"].pop("rq4-full-baro"), "tập so sánh"),
        (
            lambda d: d["comparisons"]["rq4-full-baro"].update(mcnemar_p_holm=None),
            "thiếu mcnemar_p_holm",
        ),
        (lambda d: d["comparisons"]["rq4-full-baro"].update(other_only_top1=1), "khác số đếm"),
        (lambda d: d.update(primary_artifact_id="rca-eval-cũ"), "primary_artifact_id"),
        (lambda d: d.update(final_test=False), "final_test"),
    ],
)
def test_e2_main_refuses_wrong_family_or_missing_statistics(tmp_path, change, message):
    art = _edited(tmp_path, "compare/e2-main.json", change)
    with pytest.raises(ArtifactError, match=message):
        build_tables(art)


def test_descriptive_tables_have_no_conclusion_or_p(tree):
    tables = _tables(tree)
    for table_id in ("e2-descriptive", "e3-remaining", "e3-deltas-rca-engine", "e1-pooled"):
        columns = " ".join(tables[table_id].columns)
        assert "Kết luận" not in columns, table_id
    assert "p McNemar" not in tables["e2-descriptive"].columns
    assert _row(tables["e2-descriptive"], "base-manual-auto")[1:] == [
        "16",
        "1",
        "2",
        "+0,250 [+0,050; +0,450]",
    ]


def test_rca_methods_include_owner_level_references_and_expectation(tree):
    table = _tables(tree)["e2-methods"]
    assert len(table.rows) == 8 + 3
    assert "Owner-level Top-3 (conditional, phụ)" in table.columns
    engine = _row(table, "RCA engine")
    # 2 run engine trượt ở rq4-full (insufficient_evidence, không matched): 14/16.
    assert engine[1:] == [
        "16",
        "14/16",
        "0,875 [0,775; 0,925]",
        "0,925 [0,825; 0,975]",
        "0,905 [0,805; 0,955]",
        "0,750",
        "2",
        "11/13",
        "12/13",
    ]
    assert _row(table, "Random (mốc)")[2] == "2/16"
    assert _row(table, "Xếp hạng hằng (mốc)")[2] == "3/16"
    assert _row(table, "Random (kỳ vọng giải tích)")[3:6] == ["0,100", "0,300", "0,293"]


def test_method_without_results_renders_dashes(tmp_path):
    def empty(data):
        data["summary"]["end_to_end"].update(n=0, top1_hits=0)
        data["summary"]["owner_level"].update(n=0, top1_hits=0, top3_hits=0)
        for metric in data["statistics"]["variant"]["end_to_end"].values():
            metric.update(point=None, ci_low=None, ci_high=None)

    art = _edited(tmp_path, "rca/rq4-full/graph-aware-simple.json", empty)
    row = _row(_tables(art)["e2-methods"], "Graph-aware simple")
    assert row[1:6] == ["0", "0/0", "— [—]", "— [—]", "— [—]"]
    assert row[-2:] == ["0/0", "0/0"]


def test_e2_conditional_reads_conditional_scope(tree):
    table = _tables(tree)["e2-conditional"]
    assert _row(table, "RCA engine")[1:] == [
        "13",
        "0,875 [0,775; 0,925]",
        "0,925 [0,825; 0,975]",
        "0,905 [0,805; 0,955]",
        "1,50",
    ]
    assert _row(table, "BARO")[-1] == "1,90"


def test_e2_per_case_reads_each_case_and_references(tree):
    table = _tables(tree)["e2-per-case"]
    assert _row(table, "RCA engine")[1:] == ["4/4; 0,900", "3/4; 0,800", "2/4; 0,700", "1/4; 0,600"]
    assert _row(table, "Random (mốc)")[1:] == [
        "0/4; 0,100",
        "1/4; 0,110",
        "2/4; 0,120",
        "3/4; 0,130",
    ]
    assert _row(table, "Xếp hạng hằng (mốc)")[4] == "3/4; 0,130"


def test_rca_per_run_orders_by_case_then_repeat_and_marks_hits(tree):
    table = _tables(tree)["rca-per-run"]
    slots = [row[0].text for row in table.rows]
    assert slots[:4] == [
        "test-c2-normal-mixed-r2",
        "test-c2-normal-mixed-r3",
        "test-c2-normal-mixed-r4",
        "test-c2-healthy-spike-r5",
    ]
    c3 = _row(table, "test-c3-normal-mixed-r2")
    assert c3[4:6] == ["✓ 1", "✗ 3"]
    insufficient = _row(table, "test-c4-normal-mixed-r3")
    assert insufficient[4] == "✗ —"


def test_rca_denominators_list_reasons_and_versions(tree, tmp_path):
    row = _row(_tables(tree)["rca-denominators"], "RCA engine")
    assert row[1:] == [
        "18",
        "17",
        "1",
        "quality_fail (1): test-old-run",
        "16",
        "15",
        "12",
        "2",
        "1",
        "3",
        "window_outside (3): test-d1, test-d2, test-d3",
        "rca-engine.v1#rca-engine:abc; rca-evaluation.v1; service-candidates.v1",
    ]
    art = _edited(tmp_path, "rca/rq4-full/baro.json", lambda d: d.update(model=None))
    version = _row(_tables(art)["rca-denominators"], "BARO")[-1]
    assert version == "—; rca-evaluation.v1; service-candidates.v1"


def test_rca_run_set_rows_and_mismatch(tree, tmp_path):
    table = _tables(tree)["rca-run-set"]
    assert [row[0].text for row in table.rows] == [
        "rq4-full",
        *fixtures.E3,
        "e5-detector-robust-z",
    ]
    assert _row(table, "rq4-full")[1:] == [
        "16",
        "16",
        "không",
        "không",
        "4",
        "C2 5; C3 6; C4 7; C6 8",
    ]
    root, dataset = fixtures.write_tree(tmp_path / "x" / "final-test-v1")
    listed = (root / "sanity" / "rca-runs.txt").read_text(encoding="utf-8").splitlines()
    (root / "sanity" / "rca-runs.txt").write_text("\n".join(listed[1:]) + "\n", encoding="utf-8")
    with pytest.raises(ArtifactError, match="tập run khác"):
        build_tables(Artifacts(root, dataset))


# ---------- E4 ----------


def test_e4_manual_cost_reads_case_blocks_without_timing(tree):
    tables = _tables(tree)
    assert _row(tables["e4-manual-cost"], "rq4-full", "C2")[2:] == [
        "4",
        "0",
        "3",
        "1",
        "4,0 (3–6)",
        "7,0 (7–8)",
        "3,0 (2–5)",
    ]
    assert _row(tables["e4-manual-cost"], "rq4-drop-t", "C6")[3] == "3"
    assert _row(tables["e4-manual-cost"], "rq4-drop-t", "C6")[7] == "—"
    for table in tables.values():
        for row in table.rows:
            for item in row:
                assert not any("T_engine" in ref or "t_base" in ref for ref in item.refs)


def test_e4_engine_separates_right_wrong_no_ranking_unmatched_and_not_eligible(tmp_path):
    wrong_run = _run_id("C6", 2)
    root, dataset = fixtures.write_tree(tmp_path / "final-test-v1")
    _edit(
        root,
        "rca/rq4-full/rca-engine.json",
        lambda d: _run(d, wrong_run).update(end_to_end_top1_hit=False, predicted_rank=2),
    )
    _edit(
        root,
        "compare/e4-engine.json",
        lambda d: d["not_counted"].append(
            {"run_id": _run_id("C6", 3), "inclusion_status": "excluded"}
        ),
    )
    # Gọi thẳng bảng E4: sửa kết quả engine làm b, c của E2 lệch (build_tables sẽ dừng đúng).
    table = tables_rca.engine_evidence(Artifacts(root, dataset))
    # C4: r5, r2 đúng (evidence 15, 12); r3 insufficient_evidence; r4 không matched.
    assert _row(table, "C4")[1:] == [
        "4",
        "2 run: 13,5 (12–15)",
        "0 run: —",
        "1 (insufficient_evidence 1)",
        "1",
        "0",
    ]
    # C6: r2 sai (evidence 12); not_counted chỉ tính cho C6.
    assert _row(table, "C6")[2:4] == ["3 run: 14,0 (13–15)", "1 run: 12,0 (12–12)"]
    assert _row(table, "C6")[-1] == "1" and _row(table, "C2")[-1] == "0"


def test_e4_per_run_reads_cost_and_evidence(tree):
    table = _tables(tree)["e4-per-run"]
    assert _row(table, "test-c2-normal-mixed-r3")[1:] == ["6", "1", "2", "9", "✓", "8", "13"]
    # base-manual-auto trượt C2 r2 ở rq4-full: không có artifact kết luận đúng.
    assert _row(table, "test-c2-normal-mixed-r2")[5:] == ["✗", "—", "12"]
    assert _row(table, "test-c4-normal-mixed-r3")[-1] == "không có ranking (insufficient_evidence)"
    assert _row(table, "test-c4-normal-mixed-r4")[-1] == "không có incident matched"


def test_e4_per_run_marks_runs_not_counted_by_e4_script(tmp_path):
    run_id = _run_id("C3", 3)
    root, dataset = fixtures.write_tree(tmp_path / "final-test-v1")
    for method in ("rca-engine", "base-manual-auto"):
        _edit(
            root,
            f"rca/rq4-full/{method}.json",
            lambda d: _run(d, run_id).update(inclusion_status="diagnostic_only"),
        )

    def move(data):
        data["runs"] = [run for run in data["runs"] if run["run_id"] != run_id]
        data["not_counted"].append({"run_id": run_id, "inclusion_status": "diagnostic_only"})

    _edit(root, "compare/e4-engine.json", move)
    table = tables_rca.cost_per_run(Artifacts(root, dataset))
    assert _row(table, "test-c3-normal-mixed-r3")[-1] == "không tính ở E4 (diagnostic_only)"
    _edit(root, "compare/e4-engine.json", lambda d: d.update(not_counted=[]))
    with pytest.raises(ArtifactError, match="thiếu run"):
        tables_rca.cost_per_run(Artifacts(root, dataset))


# ---------- E3, E5 ----------


def test_e3_family_and_e5_use_their_own_families(tree):
    tables = _tables(tree)
    assert "m = 2" in tables["e3-family"].title and "m = 5" in tables["e5-family"].title
    assert _row(tables["e3-family"], "rq4-trace-keep10")[1:] == [
        "16",
        "12",
        "1",
        "0,0030",
        "0,0060",
        "+0,250 [+0,050; +0,450]",
        fmt.PASS,
    ]
    # p thô < 0,05 nhưng p Holm ≥ 0,05: phải đọc p Holm (đọc p thô sẽ ra ngược hướng).
    assert _row(tables["e3-family"], "rq4-drop-t")[1:] == [
        "16",
        "0",
        "4",
        "0,0300",
        "0,0600",
        "+0,260 [+0,060; +0,460]",
        fmt.NOT_ENOUGH,
    ]
    assert _row(tables["e5-family"], "e5-evidence-m")[1:] == [
        "16",
        "1,000 → 0,750",
        f"{M}0,250 [{M}0,450; {M}0,050]",
        f"{M}0,125 [{M}0,300; 0,000]",
        f"{M}0,200 [{M}0,350; {M}0,040]",
        "4",
        "0",
        "0,0016",
        "0,0080",
        "1,000 → 0,875",
        "1,25 → 1,50",
        fmt.PASS,
    ]
    assert _row(tables["e5-family"], "e5-evidence-mt")[-1] == fmt.NOT_ENOUGH


def test_e3_deltas_read_descriptive_family_with_status_counts(tree):
    table = _tables(tree)["e3-deltas-baro"]
    assert [row[0].text for row in table.rows] == list(fixtures.E3)
    assert _row(table, "rq4-trace-keep50")[1:] == [
        "16",
        "1,000 → 0,750",
        f"{M}0,250 [{M}0,450; {M}0,050]",
        f"{M}0,125 [{M}0,300; 0,000]",
        f"{M}0,200 [{M}0,350; {M}0,040]",
        "4",
        "0",
        "0,0016",
        "0,0080",
        "insufficient_evidence 2; ranked 14",
    ]


@pytest.mark.parametrize(
    ("rel", "change", "message"),
    [
        ("compare/e3-family.json", lambda d: d.update(family="x"), "family"),
        (
            "compare/e3-family.json",
            lambda d: d["hypotheses"]["e3-drop-t"].update(condition="rq4-drop-m"),
            "không phải rca-engine",
        ),
        (
            "compare/e3-family.json",
            lambda d: d["hypotheses"]["e3-drop-t"].update(other_artifact_id="x"),
            "other_artifact_id",
        ),
        ("compare/e3-family.json", lambda d: d.update(holm_family_size=3), "holm_family_size"),
        ("compare/e5.json", lambda d: d["holm_family"].update(name="e3-telemetry"), "họ Holm"),
        ("compare/e5.json", lambda d: d["conditions"].pop("e5-no-graph"), "tập điều kiện"),
        ("compare/e3-variants-baro.json", lambda d: d["method"].update(name="x"), "method"),
        (
            "compare/e3-variants-baro.json",
            lambda d: d.update(reference_artifact_id="x"),
            "reference_artifact_id",
        ),
        (
            "compare/e5.json",
            lambda d: d["conditions"]["e5-no-graph"].update(mcnemar_p_holm=None),
            "thiếu mcnemar_p_holm",
        ),
        (
            "compare/e5.json",
            lambda d: d["conditions"]["e5-no-graph"].update(reference_only_top1=4.0),
            "không nguyên",
        ),
        (
            "compare/e5.json",
            lambda d: d["conditions"]["e5-no-graph"]["variant_side"].update(artifact_id="x"),
            "variant_side.artifact_id",
        ),
        (
            "compare/e3-variants-simplerca.json",
            lambda d: d["conditions"]["rq4-drop-m"]["reference_side"].update(artifact_id="x"),
            "reference_side.artifact_id",
        ),
        (
            "rca/rq4-drop-m/detection.json",
            lambda d: d.update(detector="static"),
            "detector khác fused",
        ),
        (
            "rca/e5-detector-robust-z/detection.json",
            lambda d: d.update(detector="fused"),
            "detector khác robust_z",
        ),
        (
            "e1/iforest.json",
            lambda d: d["runs"][0].update(run_id="test-khác"),
            "chấm run khác|không có trong slot test",
        ),
    ],
)
def test_registered_and_variant_families_are_checked(tmp_path, rel, change, message):
    art = _edited(tmp_path, rel, change)
    with pytest.raises(ArtifactError, match=message):
        build_tables(art)


def test_e3_remaining_counts_pairs_without_file(tree):
    table = _tables(tree)["e3-remaining"]
    # keep50: base-manual-auto trượt C2, C3 (8 run) → b = 8; drop-m: engine trượt C2 r2 → c = 1.
    assert _row(table, "rq4-trace-keep50")[1:] == ["16", "8", "0", "chưa có"]
    assert _row(table, "rq4-drop-m")[1:4] == ["16", "0", "1"]
    assert _row(table, "rq4-drop-l")[1:4] == ["16", "0", "0"]


def test_e3_remaining_counts_diagnostic_only_runs_like_harness(tmp_path):
    run_id = _run_id("C2", 2)
    root, dataset = fixtures.write_tree(tmp_path / "final-test-v1")
    for method in ("rca-engine", "base-manual-auto"):
        _edit(
            root,
            f"rca/rq4-trace-keep50/{method}.json",
            lambda d: _run(d, run_id).update(inclusion_status="diagnostic_only"),
        )
    row = _row(_tables(Artifacts(root, dataset))["e3-remaining"], "rq4-trace-keep50")
    assert row[1:3] == ["16", "8"]
    _edit(
        root,
        "rca/rq4-trace-keep50/rca-engine.json",
        lambda d: _run(d, run_id).update(inclusion_status="excluded"),
    )
    with pytest.raises(ArtifactError, match="tập fault run được chấm"):
        build_tables(Artifacts(root, dataset))


def test_e3_remaining_reads_ci_and_rejects_mismatched_or_foreign_file(tmp_path):
    def build(name: str, data: dict) -> Artifacts:
        root, dataset = fixtures.write_tree(
            tmp_path / name / "final-test-v1", e3_remaining={"rq4-trace-keep50": data}
        )
        return Artifacts(root, dataset)

    good = fixtures.comparison("rq4-trace-keep50", {"base-manual-auto": (16, 8, 0, 0.008, 0.008)})
    row = _row(_tables(build("a", good))["e3-remaining"], "rq4-trace-keep50")
    assert row[4] == "+0,250 [+0,050; +0,450]"
    bad = fixtures.comparison("rq4-trace-keep50", {"base-manual-auto": (16, 3, 0, 0.25, 0.25)})
    with pytest.raises(ArtifactError, match="primary_only_top1"):
        build_tables(build("b", bad))
    foreign = fixtures.comparison(
        "rq4-trace-keep50", {"base-manual-auto": (16, 8, 0, 0.008, 0.008)}, primary="other"
    )
    with pytest.raises(ArtifactError, match="phương pháp chính"):
        build_tables(build("c", foreign))


def test_e3_e5_per_case_reads_case_deltas(tree):
    table = _tables(tree)["e3-e5-per-case"]
    rows = [r for r in table.rows if r[0].text == "RCA engine" and r[1].text == "e5-evidence-m"]
    assert len(rows) == 1
    assert rows[0][2].text == f"{M}0,062 / {M}0,100 (n 4)"
    assert rows[0][5].text == f"{M}0,250 / {M}0,130 (n 4)"
    assert len(table.rows) == 4 * 6 + 5


def test_e3_e5_detection_shows_value_and_signed_delta(tmp_path):
    root, dataset = fixtures.write_tree(tmp_path / "final-test-v1")
    table = _tables(Artifacts(root, dataset))["e3-e5-detection"]
    # Độ trễ rq4-full: 12 run phát hiện, tổng 602 → trung bình 50,2; trung vị (49 + 54) / 2.
    assert _row(table, "rq4-full")[1:] == [
        "16",
        "12",
        "3",
        "4",
        "0,750 (0,000)",
        "0,800 (0,000)",
        "0,774 (0,000)",
        "50,2 (0,0)",
        "51,5 (0,0)",
    ]
    robust = _row(table, "e5-detector-robust-z")
    assert robust[1:5] == ["16", "10", "9", "6"]
    assert robust[5] == f"0,625 ({M}0,125)"
    assert robust[8:] == ["52,2 (+2,0)", "53,5 (+2,0)"]
    _edit(root, "rca/rq4-drop-l/detection.json", lambda d: d["summary"]["pooled"].update(f1=None))
    drop_l = _row(_tables(Artifacts(root, dataset))["e3-e5-detection"], "rq4-drop-l")
    assert drop_l[7] == "— (—)"


# ---------- E1 ----------


def test_e1_pooled_healthy_and_case_read_their_fields(tree):
    tables = _tables(tree)
    assert _row(tables["e1-pooled"], "fused")[1:7] == [
        "16",
        "6",
        "12",
        "3",
        "4",
        "0,750 [0,375; 0,938]",
    ]
    assert _row(tables["e1-pooled"], "static")[3:6] == ["11", "6", "5"]
    assert "6 run khỏe" in tables["e1-healthy"].title
    assert _row(tables["e1-healthy"], "fused")[1:] == [
        "0,700 [0,350; 0,875]",
        "0,500 [0,250; 0,625]",
        "0 / 2,10 h = 0,000",
        "0/3",
        "6 / 2,20 h = 2,727",
        "2/3",
        "5 / 0,50 h = 10,000",
    ]
    assert _row(tables["e1-per-case"], "fused", "C6")[2:] == [
        "4",
        "3",
        "3",
        "1",
        "0,650",
        "0,750",
        "0,550",
    ]


def test_e1_delay_reads_groups(tree):
    table = _tables(tree)["e1-delay"]
    # C2: độ trễ 20 + lần lặp² → 45, 36, 29, 24 (theo thứ tự run trong artifact).
    assert _row(table, "fused", "C2")[2:] == ["4", "0", "33,5", "32,5", "45,0; 36,0; 29,0; 24,0"]
    assert _row(table, "fused", "C3")[2:] == ["0", "4", "—", "—", "—"]
    assert _row(table, "fused", "Trùng cao điểm")[2:4] == ["3", "1"]


def test_e1_per_run_orders_repeats_and_puts_healthy_last(tree):
    table = _tables(tree)["e1-per-run"]
    slots = [row[0].text for row in table.rows]
    assert slots[:4] == [
        "test-c2-normal-mixed-r2",
        "test-c2-normal-mixed-r3",
        "test-c2-normal-mixed-r4",
        "test-c2-healthy-spike-r5",
    ]
    assert slots[-6:] == [
        *(f"test-healthy-healthy-spike-{n}" for n in (1, 2, 3)),
        *(f"test-healthy-normal-mixed-{n}" for n in (1, 2, 3)),
    ]
    assert _row(table, "test-c2-normal-mixed-r2")[4] == "✓ 24,0"
    assert _row(table, "test-healthy-healthy-spike-2")[1] == "khỏe (healthy-spike)"
    assert _row(table, "test-healthy-healthy-spike-2")[4] == "2"


def test_e1_per_run_marks_excluded_and_runs_without_run_id(tmp_path):
    excluded, missing = _run_id("C2", 3), _run_id("C3", 2)
    root, dataset = fixtures.write_tree(tmp_path / "final-test-v1")
    _edit(
        root,
        "e1/fused.json",
        lambda d: _run(d, excluded).update(
            inclusion_status="excluded", exclusion_reasons=["quality_fail"], detected=None
        ),
    )
    for detector in fixtures.DETECTORS:
        _edit(root, f"e1/{detector}.json", lambda d: _run(d, missing).update(run_id=None))
    table = _tables(Artifacts(root, dataset))["e1-per-run"]
    assert _row(table, "test-c2-normal-mixed-r3")[4:6] == ["bị loại (quality_fail)", "✓ 30,0"]
    assert _row(table, "test-c3-normal-mixed-r2")[4] == "✗ —"


def test_detector_field_must_match_file(tmp_path):
    art = _edited(tmp_path, "e1/static.json", lambda d: d.update(detector="fused"))
    with pytest.raises(ArtifactError, match="detector khác"):
        build_tables(art)


def test_e1_denominators_and_excluded_reason(tree, tmp_path):
    assert _row(_tables(tree)["e1-denominators"], "fused")[1:] == [
        "22",
        "22",
        "0",
        "không",
        "partial 2; pass 20",
        "test-c2-normal-mixed-r4 (1): test-c2-old",
        "4",
        "C2 5; C3 6; C4 7; C6 8",
        "detector-fused.v1, incident-e1.v1",
    ]

    def exclude(data):
        data["summary"]["excluded_count"] = 1
        data["summary"]["excluded_by_reason"] = {"telemetry_quality_fail": ["test-c2-run50"]}

    row = _row(_tables(_edited(tmp_path, "e1/fused.json", exclude))["e1-denominators"], "fused")
    assert row[3:5] == ["1", "telemetry_quality_fail (1): test-c2-run50"]


# ---------- độ thực ----------


def test_realism_counts_by_profile_and_lists_failed_checks(tree):
    tables = _tables(tree)
    assert _row(tables["realism-summary"], "Tổng")[1:] == ["22", "0/22", "21/22"]
    assert "22 run test" in tables["realism-per-run"].title
    assert _row(tables["realism-per-run"], "test-c2-healthy-spike-r5")[1:] == [
        "healthy-spike",
        "400",
        "6/7",
        "duration_ks_d",
        "✗",
        "1,000",
        "0,987",
        "✗",
    ]
    assert _row(tables["realism-per-run"], "test-c3-healthy-spike-r5")[6] == "0,610"


def test_realism_measures_show_values_beside_thresholds(tree, tmp_path):
    table = _tables(tree)["realism-measures"]
    assert table.columns[2] == "action_mix_jsd (|x| < 0,05)"
    assert table.columns[5] == "duration_ks_d (|x| < 0,10)"
    row = _row(table, "test-c2-healthy-spike-r5")
    assert row[2] == "0,010" and row[5] == "0,200" and row[8] == "0,070"
    root, dataset = fixtures.write_tree(tmp_path / "x" / "final-test-v1")
    rel = f"sanity/realism/{_run_id('C3', 2)}.json"
    _edit(root, rel, lambda d: d["thresholds"].update(jsd=0.1))
    with pytest.raises(ArtifactError, match="ngưỡng khác"):
        build_tables(Artifacts(root, dataset))


def test_realism_marks_not_available_and_rejects_unknown_state(tmp_path):
    rel = f"sanity/realism/{_run_id('C2', 5)}.json"

    def state(value):
        def change(data):
            next(iter(data["sources"].values()))["checks"]["think_ks_d"] = value

        return change

    art = _edited(tmp_path / "a", rel, state("n/a"))
    row = _row(_tables(art)["realism-per-run"], "test-c2-healthy-spike-r5")
    assert row[3:5] == ["5/7", "duration_ks_d, think_ks_d (n/a)"]
    with pytest.raises(ArtifactError, match="trạng thái phép đo v1 lạ"):
        build_tables(_edited(tmp_path / "b", rel, state("pass")))


def test_realism_source_without_run_id_falls_back_to_key(tmp_path):
    run_id = _run_id("C2", 5)
    rel = f"sanity/realism/{run_id}.json"

    def by_run(data):
        data["sources"][run_id].pop("run_id")

    def by_slot(data):
        source = data["sources"].pop(run_id)
        source.pop("run_id")
        data["sources"]["test-c2-healthy-spike-r5"] = source

    for name, change in (("a", by_run), ("b", by_slot)):
        art = _edited(tmp_path / name, rel, change)
        assert _row(_tables(art)["realism-per-run"], "test-c2-healthy-spike-r5")[2] == "400"


# ---------- build, verify, check ----------


def test_missing_ci_renders_dash(tmp_path):
    def drop(data):
        data["statistics"]["variant"]["end_to_end"]["top1"].update(ci_low=None, ci_high=None)

    art = _edited(tmp_path, "rca/rq4-full/baro.json", drop)
    assert _row(_tables(art)["e2-methods"], "BARO")[3].endswith("[—]")


def test_missing_artifact_is_a_clear_error(tmp_path):
    root, dataset = fixtures.write_tree(tmp_path / "final-test-v1")
    (root / "rca" / "rq4-full" / "simplerca.json").unlink()
    with pytest.raises(ArtifactError, match="rq4-full/simplerca.json"):
        build_tables(Artifacts(root, dataset))


def test_build_writes_tables_figures_and_verify_rereads_sources(tree, tmp_path):
    out = tmp_path / "out"
    index = write(tree, out)
    assert len(index["tables"]) == len(list((out / "tables").glob("*.md")))
    assert len(list((out / "figures").glob("*.svg"))) == 8
    for svg in (out / "figures").glob("*.svg"):
        assert svg.read_text(encoding="utf-8").startswith("<svg")
    checked, composite, errors = verify_index(tree.root, index)
    assert errors == [] and checked > 300 and composite > 0
    again = write(tree, out)
    assert again == index


def test_verify_detects_a_tampered_cell(tree, tmp_path):
    index = write(tree, tmp_path / "out")
    cell = next(c for c in index["tables"]["e2-main"]["cells"] if c["fmt"] == "int")
    cell["text"] = "99"
    _checked, _composite, errors = verify_index(tree.root, index)
    assert len(errors) == 1 and "e2-main" in errors[0]


def test_check_accepts_exact_blocks_and_rejects_edits(tree, tmp_path):
    table = _tables(tree)["e2-main"]
    doc = tmp_path / "report.md"
    doc.write_text(f"# Báo cáo\n\n{table.block()}\nKết thúc.\n", encoding="utf-8")
    assert check_documents(tree, [doc]) == []
    doc.write_text(table.block().replace("| 16 |", "| 15 |", 1), encoding="utf-8")
    assert "khác output" in check_documents(tree, [doc])[0]


def test_check_rejects_unknown_missing_and_unclosed_blocks(tree, tmp_path):
    unknown = tmp_path / "unknown.md"
    unknown.write_text("<!-- table:no-such -->\nx\n<!-- /table:no-such -->\n", encoding="utf-8")
    assert "không có trong output" in check_documents(tree, [unknown])[0]
    empty = tmp_path / "empty.md"
    empty.write_text("không có bảng\n", encoding="utf-8")
    assert "không có khối bảng" in check_documents(tree, [empty])[0]
    unclosed = tmp_path / "unclosed.md"
    unclosed.write_text("<!-- table:e2-main -->\n", encoding="utf-8")
    assert any("marker" in error for error in check_documents(tree, [unclosed]))


def test_package_does_not_import_pipeline_or_rca_code():
    pattern = re.compile(r"^\s*(from|import)\s+aiops_training", re.MULTILINE)
    for path in (REPORT / "ftreport").glob("*.py"):
        assert not pattern.search(path.read_text(encoding="utf-8")), path.name
