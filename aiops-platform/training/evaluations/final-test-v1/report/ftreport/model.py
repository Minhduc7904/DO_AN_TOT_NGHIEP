"""Mô hình bảng: ô có nguồn JSON, bảng Markdown có marker để lệnh `check` so khối."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .fmt import FORMATTERS


@dataclass(frozen=True)
class Ref:
    """Giá trị đọc từ JSON kèm đường dẫn `<file tương đối>#<JSON pointer>`."""

    value: Any
    ref: str | None


@dataclass(frozen=True)
class Cell:
    """`fmt` là tên trong `FORMATTERS` khi ô lấy trực tiếp từ `refs` (kiểm lại được bằng
    `verify`); `derived` khi ô được đếm hoặc tổng hợp (trung vị, hiệu số) từ `refs`; `None` khi là
    nhãn."""

    text: str
    refs: tuple[str, ...] = ()
    fmt: str | None = None
    derived: str | None = None


def label(value: Any) -> Cell:
    return Cell(str(value))


def cell(fmt: str, *values: Ref) -> Cell:
    """Ô định dạng trực tiếp từ một hoặc nhiều giá trị JSON. Thiếu nguồn (`ref` None) thì ô không
    kiểm lại được, nên ghi như ô tổng hợp."""
    text = FORMATTERS[fmt](*(item.value for item in values))
    refs = tuple(item.ref for item in values if item.ref is not None)
    if len(refs) != len(values):
        return Cell(text, refs, None, "thiếu nguồn")
    return Cell(text, refs, fmt)


def derived(text: str, how: str, *refs: str | None) -> Cell:
    return Cell(text, tuple(ref for ref in refs if ref is not None), None, how)


@dataclass
class Table:
    table_id: str
    title: str
    columns: list[str]
    rows: list[list[Cell]] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def add(self, row: list[Cell]) -> None:
        if len(row) != len(self.columns):
            raise ValueError(
                f"{self.table_id}: hàng có {len(row)} ô, bảng có {len(self.columns)} cột"
            )
        self.rows.append(row)

    def body(self) -> str:
        """Nội dung giữa hai marker (không gồm marker)."""

        def escape(value: str) -> str:
            return value.replace("|", "\\|").replace("\n", " ")

        lines = [f"**{self.title}**", ""]
        lines.append("| " + " | ".join(escape(column) for column in self.columns) + " |")
        lines.append("| " + " | ".join("---" for _ in self.columns) + " |")
        for row in self.rows:
            lines.append("| " + " | ".join(escape(item.text) for item in row) + " |")
        lines.append("")
        lines.extend(f"- {note}" for note in self.notes)
        lines.extend(f"- Nguồn: {source}" for source in self.sources)
        return "\n".join(lines).rstrip("\n") + "\n"

    def block(self) -> str:
        return f"<!-- table:{self.table_id} -->\n{self.body()}<!-- /table:{self.table_id} -->\n"

    def cells_index(self) -> list[dict[str, Any]]:
        return [
            {
                "row": row_index,
                "column": self.columns[column_index],
                "text": item.text,
                "refs": list(item.refs),
                "fmt": item.fmt,
                "derived": item.derived,
            }
            for row_index, row in enumerate(self.rows)
            for column_index, item in enumerate(row)
            if item.refs or item.fmt or item.derived
        ]
