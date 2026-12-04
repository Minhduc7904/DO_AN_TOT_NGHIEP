"""Test của `ftreport` trên cây artifact dựng tay (`fixtures.py`), không đọc artifact thật.

Chạy: `cd aiops-platform/training && uv run pytest evaluations/final-test-v1/report/tests`.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

REPORT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPORT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import fixtures  # noqa: E402
from ftreport import fmt  # noqa: E402
from ftreport.build import build_tables, check_documents, verify_index, write  # noqa: E402
from ftreport.load import ArtifactError, Artifacts  # noqa: E402


@pytest.fixture
def tree(tmp_path: Path) -> Artifacts:
    root, dataset = fixtures.write_tree(tmp_path / "final-test-v1")
    return Artifacts(root, dataset)


def _tables(art: Artifacts) -> dict:
    return {table.table_id: table for table in build_tables(art)}


def _row(table, first: str) -> list[str]:
    return next([c.text for c in row] for row in table.rows if row[0].text == first)


# ---------- định dạng và câu kết luận ----------


def test_number_formats_use_decimal_comma_and_dash_for_missing():
    assert fmt.num3(0.5) == "0,500"
    assert fmt.num3(None) == fmt.MISSING
    assert fmt.num3(float("nan")) == fmt.MISSING
    assert fmt.signed3(0.25) == "+0,250"
    assert fmt.signed3(-0.0001) == "0,000"
    assert fmt.ci3(0.5, 0.3, 0.7) == "0,500 [0,300; 0,700]"
    assert fmt.ci3(0.5, None, None) == "0,500 [—]"
    assert fmt.pvalue(0.00003) == "<0,0001"
    assert fmt.pvalue(0.03125) == "0,0312"
    assert fmt.integer(True) == fmt.MISSING
    assert fmt.hits(3, 4) == "3/4"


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


# ---------- bảng đọc đúng trường ----------


def test_e2_main_reads_family_and_writes_registered_wording(tree):
    table = _tables(tree)["e2-main"]
    assert _row(table, "Ngưỡng tĩnh") == [
        "Ngưỡng tĩnh",
        "16",
        "9",
        "1",
        "0,0200",
        "0,0100",
        "+0,250 [+0,050; +0,450]",
        fmt.PASS,
    ]
    assert _row(table, "Max anomaly")[-1] == fmt.REVERSED
    assert _row(table, "SimpleRCA")[-1] == fmt.NOT_ENOUGH
    assert _row(table, "BARO")[-1] == fmt.NOT_ENOUGH


def test_descriptive_tables_have_no_conclusion_or_p(tree):
    tables = _tables(tree)
    for table_id in ("e2-descriptive", "e3-remaining", "e3-deltas-rca-engine", "e1-pooled"):
        columns = " ".join(tables[table_id].columns)
        assert "Kết luận" not in columns, table_id
    assert "p McNemar" not in tables["e2-descriptive"].columns


def test_e3_family_and_e5_use_their_own_families(tree):
    tables = _tables(tree)
    keep10 = _row(tables["e3-family"], "rq4-trace-keep10")
    assert keep10[2:4] == ["16", "0"] and keep10[5] == "<0,0001" and keep10[-1] == fmt.PASS
    assert _row(tables["e3-family"], "rq4-drop-t")[-1] == fmt.NOT_ENOUGH
    first = _row(tables["e5-family"], "e5-evidence-m")
    assert first[2] == "1,000 → 0,750"
    assert first[6:8] == ["4", "0"]
    assert first[-1] == fmt.PASS
    assert _row(tables["e5-family"], "e5-evidence-mt")[-1] == fmt.NOT_ENOUGH


def test_e1_tables_read_pooled_case_delay_and_denominators(tree):
    tables = _tables(tree)
    fused = _row(tables["e1-pooled"], "fused")
    assert fused[1:6] == ["16", "6", "12", "3", "4"]
    assert fused[6] == "0,750 [0,375; 1,000]"
    healthy = _row(tables["e1-healthy"], "fused")
    assert healthy[3] == "0 / 2,15 h = 0,000" and healthy[6] == "3/3"
    assert healthy[7] == "2 / 0,50 h = 4,000"
    c3 = next(r for r in tables["e1-delay"].rows if r[0].text == "fused" and r[1].text == "C3")
    assert [c.text for c in c3[2:]] == ["0", "4", "—", "—", "—"]
    denominators = _row(tables["e1-denominators"], "fused")
    assert denominators[2] == "22" and denominators[4] == "không"
    assert "test-c2-normal-mixed-r4: test-c2-old" in denominators[6]


def test_excluded_run_reason_is_counted(tmp_path):
    root, dataset = fixtures.write_tree(tmp_path / "final-test-v1")
    path = root / "e1" / "fused.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["runs"][0]["inclusion_status"] = "excluded"
    data["runs"][0]["exclusion_reasons"] = ["telemetry_quality_fail"]
    path.write_text(json.dumps(data), encoding="utf-8")
    row = _row(_tables(Artifacts(root, dataset))["e1-denominators"], "fused")
    assert row[4] == "telemetry_quality_fail 1"


def test_rca_methods_include_references_and_expectation(tree):
    table = _tables(tree)["e2-methods"]
    assert len(table.rows) == 8 + 3
    engine = _row(table, "RCA engine")
    assert engine[1:3] == ["16", "16/16"]
    assert _row(table, "Random (mốc)")[2] == "2/16"
    assert _row(table, "Random (kỳ vọng giải tích)")[3:6] == ["0,100", "0,300", "0,293"]


def test_per_run_matrix_orders_by_case_then_repeat_and_marks_hits(tree):
    table = _tables(tree)["rca-per-run"]
    slots = [row[0].text for row in table.rows]
    assert slots[:4] == [f"test-c2-{p}-r{r}" for p, r in fixtures_order()]
    c3 = next(row for row in table.rows if row[1].text == "C3")
    engine, static = c3[4].text, c3[5].text
    assert engine == "✓ 1" and static == "✗ 3"


def fixtures_order():
    return [("normal-mixed", 2), ("normal-mixed", 3), ("normal-mixed", 4), ("healthy-spike", 5)]


def test_e4_tables_exclude_timing_and_split_right_wrong(tree):
    tables = _tables(tree)
    keep10 = next(
        row
        for row in tables["e4-manual-cost"].rows
        if row[0].text == "rq4-full" and row[1].text == "C2"
    )
    assert [c.text for c in keep10[2:]] == ["4", "0", "4", "0", "3,0 (3–4)", "—", "3,0 (3–3)"]
    engine = _row(tables["e4-engine-evidence"], "C2")
    assert engine[1] == "4" and engine[2].startswith("4 run: 5,5 (4–7)")
    for table in tables.values():
        for row in table.rows:
            for item in row:
                assert not any("T_engine" in ref or "t_base" in ref for ref in item.refs)


def test_e3_remaining_without_file_says_not_available(tree):
    row = _row(_tables(tree)["e3-remaining"], "rq4-trace-keep50")
    assert row[1:4] == ["16", "0", "0"]
    assert row[4] == "chưa có"
    drop_m = _row(_tables(tree)["e3-remaining"], "rq4-drop-m")
    assert drop_m[1:4] == ["16", "0", "0"]


def test_e3_remaining_reads_ci_and_rejects_mismatched_counts(tmp_path):
    good = fixtures.comparison("rq4-trace-keep50", {"base-manual-auto": (16, 0, 0, 1.0, 1.0)})
    root, dataset = fixtures.write_tree(
        tmp_path / "a" / "final-test-v1", e3_remaining={"rq4-trace-keep50": good}
    )
    row = _row(_tables(Artifacts(root, dataset))["e3-remaining"], "rq4-trace-keep50")
    assert row[4] == "+0,250 [+0,050; +0,450]"
    bad = fixtures.comparison("rq4-trace-keep50", {"base-manual-auto": (16, 3, 0, 0.25, 0.25)})
    root, dataset = fixtures.write_tree(
        tmp_path / "b" / "final-test-v1", e3_remaining={"rq4-trace-keep50": bad}
    )
    with pytest.raises(ArtifactError, match="primary_only_top1"):
        build_tables(Artifacts(root, dataset))


def test_missing_ci_renders_dash(tmp_path):
    root, dataset = fixtures.write_tree(tmp_path / "final-test-v1")
    path = root / "rca" / "rq4-full" / "baro.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["statistics"]["variant"]["end_to_end"]["top1"].update(ci_low=None, ci_high=None)
    path.write_text(json.dumps(data), encoding="utf-8")
    assert _row(_tables(Artifacts(root, dataset))["e2-methods"], "BARO")[3].endswith("[—]")


def test_missing_artifact_is_a_clear_error(tmp_path):
    root, dataset = fixtures.write_tree(tmp_path / "final-test-v1")
    (root / "rca" / "rq4-full" / "simplerca.json").unlink()
    with pytest.raises(ArtifactError, match="rq4-full/simplerca.json"):
        build_tables(Artifacts(root, dataset))


def test_realism_counts_by_profile(tree):
    tables = _tables(tree)
    assert _row(tables["realism-summary"], "Tổng")[1:] == ["22", "0/22", "21/22"]
    first = tables["realism-per-run"].rows[0]
    assert first[3].text == "6/7" and first[4].text == "duration_ks_d"


def test_realism_rejects_unknown_check_state(tmp_path):
    root, dataset = fixtures.write_tree(tmp_path / "final-test-v1")
    path = next((root / "sanity" / "realism").glob("*.json"))
    data = json.loads(path.read_text(encoding="utf-8"))
    source = next(iter(data["sources"].values()))
    source["checks"]["think_ks_d"] = "pass"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ArtifactError, match="trạng thái phép đo v1 lạ"):
        build_tables(Artifacts(root, dataset))


# ---------- build, verify, check ----------


def test_build_writes_tables_figures_and_verify_rereads_sources(tree, tmp_path):
    out = tmp_path / "out"
    index = write(tree, out)
    assert len(index["tables"]) == len(list((out / "tables").glob("*.md")))
    assert len(list((out / "figures").glob("*.svg"))) == 8
    for svg in (out / "figures").glob("*.svg"):
        assert svg.read_text(encoding="utf-8").startswith("<svg")
    checked, composite, errors = verify_index(tree.root, index)
    assert errors == [] and checked > 200 and composite > 0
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
