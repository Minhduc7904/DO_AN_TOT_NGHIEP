"""Test của `c3_tables.py` (error analysis C3, task-02 tuần 21).

Chạy: xem README.md (mục Test).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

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


def _patched(monkeypatch, method: str, change) -> None:  # noqa: ANN001
    real = c3_tables.values

    def fake(target: str, run: str, which: str, incident: str) -> dict:
        doc = real(target, run, which, incident)
        if which == method:
            doc = json.loads(json.dumps(doc))
            change(doc)
        return doc

    monkeypatch.setattr(c3_tables, "values", fake)


def test_notes_checked_by_script_stop_the_build(monkeypatch) -> None:  # noqa: ANN001
    """Ghi chú "script kiểm" là điều kiện dừng: dữ liệu trái ghi chú thì không sinh bảng."""
    _patched(monkeypatch, "rca-engine", lambda v: v["evidence_pool"]["log_groups"].update(ai=[1]))
    with pytest.raises(c3_tables.TableError, match="nhóm log"):
        c3_tables.ai_evidence()


def test_simplerca_note_requires_no_entry_span_p95_for_ai_worker(monkeypatch) -> None:  # noqa: ANN001
    _patched(
        monkeypatch,
        "simplerca",
        lambda v: v["entry_span_p95_ms"]["analysis"].update({"ai-worker": 55492.0}),
    )
    with pytest.raises(c3_tables.TableError, match="p95 span vào"):
        c3_tables.simplerca()


def test_values_require_clean_freeze_replay(tmp_path, monkeypatch) -> None:  # noqa: ANN001
    path = tmp_path / "rq4-full" / "r" / "rca-engine" / "inc.json"
    path.parent.mkdir(parents=True)
    lineage = {"analysis_code_commit": "599f9a08f1ee998ffcf60f830a30b72f5c905fc0"}
    path.write_text(json.dumps({"lineage": lineage, "values": {}}), "utf-8")
    monkeypatch.setattr(c3_tables, "OUT", tmp_path)
    with pytest.raises(c3_tables.TableError, match="code freeze sạch"):
        c3_tables.values("rq4-full", "r", "rca-engine", "inc")
