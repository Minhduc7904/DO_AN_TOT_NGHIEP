"""Test của `c3_tables.py` (error analysis C3, task-02 tuần 21).

Chạy: xem README.md (mục Test).
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import c3_tables  # noqa: E402

DOC = HERE.parents[4] / "docs/processed/architecture/final-test-error-analysis-c3-v1.md"


def test_number_format_uses_vietnamese_decimal_and_minus() -> None:
    assert c3_tables.num(0.6003) == "0,600"
    assert c3_tables.num(-0.125, 2) == "−0,12"
    assert c3_tables.num(None) == "không"
    assert c3_tables.code("a|b") == "`a\\|b`"


def test_document_tables_match_generated_tables() -> None:
    assert c3_tables.check(DOC, c3_tables.build()) == []


def test_check_reports_changed_missing_and_unknown_tables(tmp_path: Path) -> None:
    tables = {"one": "**A**\n\n| x |\n| --- |\n| 1 |\n", "two": "**B**\n"}
    doc = tmp_path / "doc.md"
    doc.write_text(c3_tables.render(tables), "utf-8")
    assert c3_tables.check(doc, tables) == []
    changed = c3_tables.render({**tables, "one": tables["one"].replace("| 1 |", "| 2 |")})
    doc.write_text(changed.replace("<!-- c3-table:two -->", "<!-- c3-table:three -->"), "utf-8")
    # Khối "two" mất cặp mở/đóng nên không được nhận; "three" không có cặp đóng.
    assert sorted(c3_tables.check(doc, tables)) == [
        "one: khác bảng sinh ra",
        "two: thiếu trong tài liệu",
    ]
    doc.write_text(
        c3_tables.render({**tables, "extra": "x\n"}),
        "utf-8",
    )
    assert c3_tables.check(doc, tables) == ["extra: không có trong script"]
