"""Dựng mọi bảng và hình; ghi ra thư mục output; kiểm tài liệu (`check`) và nguồn từng ô
(`verify`)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from . import tables_e1, tables_e3e5, tables_rca, tables_realism
from .figures import all_figures
from .fmt import FORMATTERS
from .load import ArtifactError, Artifacts, resolve
from .model import Table

BLOCK = re.compile(r"<!-- table:([a-z0-9-]+) -->\n(.*?)<!-- /table:\1 -->\n", re.DOTALL)
OPEN = re.compile(r"<!-- table:([a-z0-9-]+) -->")


def build_tables(art: Artifacts) -> list[Table]:
    tables: list[Table] = []
    for builder in (*tables_e1.TABLES, *tables_realism.TABLES, *tables_rca.TABLES):
        tables.append(builder(art))
    tables.extend(tables_e3e5.all_tables(art))
    ids = [table.table_id for table in tables]
    duplicates = sorted({table_id for table_id in ids if ids.count(table_id) > 1})
    if duplicates:
        raise ArtifactError(f"trùng table_id: {', '.join(duplicates)}")
    return tables


def index_of(tables: list[Table], figures: dict[str, str]) -> dict[str, Any]:
    return {
        "schema": "final-test-report-index.v1",
        "tables": {
            table.table_id: {
                "title": table.title,
                "file": f"tables/{table.table_id}.md",
                "sources": table.sources,
                "cells": table.cells_index(),
            }
            for table in tables
        },
        "figures": {name: f"figures/{name}.svg" for name in figures},
    }


def write(art: Artifacts, out: Path) -> dict[str, Any]:
    tables = build_tables(art)
    figures = all_figures(art)
    (out / "tables").mkdir(parents=True, exist_ok=True)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    expected = {f"{table.table_id}.md" for table in tables}
    for stale in (out / "tables").glob("*.md"):
        if stale.name not in expected:
            stale.unlink()
    for table in tables:
        (out / "tables" / f"{table.table_id}.md").write_text(table.block(), encoding="utf-8")
    for name, svg in figures.items():
        (out / "figures" / f"{name}.svg").write_text(svg, encoding="utf-8")
    index = index_of(tables, figures)
    (out / "index.json").write_text(
        json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return index


def check_documents(art: Artifacts, documents: list[Path]) -> list[str]:
    """So mọi khối `<!-- table:ID -->…<!-- /table:ID -->` trong tài liệu với bảng dựng lại từ
    artifact. Trả danh sách lỗi (rỗng là khớp)."""
    tables = {table.table_id: table for table in build_tables(art)}
    errors: list[str] = []
    for path in documents:
        content = path.read_text(encoding="utf-8")
        blocks = list(BLOCK.finditer(content))
        if len(blocks) != len(OPEN.findall(content)):
            errors.append(f"{path}: có marker mở không có marker đóng tương ứng")
        if not blocks:
            errors.append(f"{path}: không có khối bảng nào để kiểm")
        for match in blocks:
            table_id, body = match.group(1), match.group(2)
            if table_id not in tables:
                errors.append(f"{path}: bảng {table_id} không có trong output")
            elif body != tables[table_id].body():
                errors.append(f"{path}: bảng {table_id} khác output (chạy lại build và chép lại)")
    return errors


def verify_index(root: Path, index: dict[str, Any]) -> tuple[int, int, list[str]]:
    """Đọc lại nguồn của mọi ô có `fmt` và so text; trả (số ô đã kiểm, số ô tổng hợp, lỗi)."""
    cache: dict[str, Any] = {}

    def value_at(ref: str) -> Any:
        rel, _, pointer = ref.partition("#")
        if rel not in cache:
            cache[rel] = json.loads((root / rel).read_text(encoding="utf-8"))
        return resolve(cache[rel], pointer)

    checked, composite, errors = 0, 0, []
    for table_id, entry in index["tables"].items():
        for item in entry["cells"]:
            if item["fmt"] is None:
                composite += 1
                for ref in item["refs"]:
                    try:
                        value_at(ref)
                    except (KeyError, IndexError, ValueError, OSError):
                        errors.append(f"{table_id}: nguồn {ref} không đọc được")
                continue
            try:
                values = [value_at(ref) for ref in item["refs"]]
            except (KeyError, IndexError, ValueError, OSError) as error:
                errors.append(f"{table_id}: nguồn {item['refs']} không đọc được ({error})")
                continue
            text = FORMATTERS[item["fmt"]](*values)
            if text != item["text"]:
                errors.append(
                    f"{table_id} hàng {item['row']} cột {item['column']}: {item['text']!r} khác"
                    f" giá trị đọc lại {text!r}"
                )
            checked += 1
    return checked, composite, errors
