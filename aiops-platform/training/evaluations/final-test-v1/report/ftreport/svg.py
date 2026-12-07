"""Hình SVG tối giản (không thêm dependency): điểm kèm khoảng CI, và dải giá trị từng run."""

from __future__ import annotations

from dataclasses import dataclass
from html import escape

ROW_HEIGHT = 22
LABEL_WIDTH = 230
PLOT_WIDTH = 420
MARGIN = 16
TOP = 40
BOTTOM = 40


@dataclass(frozen=True)
class Interval:
    label: str
    point: float | None
    low: float | None
    high: float | None


def _ticks(low: float, high: float, count: int = 5) -> list[float]:
    step = (high - low) / (count - 1)
    return [low + step * index for index in range(count)]


def _range(values: list[float], include_zero: bool) -> tuple[float, float]:
    low, high = min(values), max(values)
    if include_zero:
        low, high = min(low, 0.0), max(high, 0.0)
    if high == low:
        low, high = low - 1.0, high + 1.0
    pad = (high - low) * 0.05
    return low - pad, high + pad


def _number(value: float) -> str:
    return f"{value:.2f}".replace(".", ",")


def _frame(title: str, axis: str, rows: int, low: float, high: float) -> tuple[list[str], int]:
    height = TOP + rows * ROW_HEIGHT + BOTTOM
    width = MARGIN * 2 + LABEL_WIDTH + PLOT_WIDTH
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"'
        f' viewBox="0 0 {width} {height}" font-family="sans-serif" font-size="12">',
        f'<rect width="{width}" height="{height}" fill="white"/>',
        f'<text x="{MARGIN}" y="20" font-size="13" font-weight="bold">{escape(title)}</text>',
    ]
    bottom = TOP + rows * ROW_HEIGHT
    for tick in _ticks(low, high):
        x = _x(tick, low, high)
        parts.append(
            f'<line x1="{x:.1f}" y1="{TOP - 6}" x2="{x:.1f}" y2="{bottom}" stroke="#e5e5e5"/>'
        )
        parts.append(
            f'<text x="{x:.1f}" y="{bottom + 14}" text-anchor="middle">{_number(tick)}</text>'
        )
    parts.append(
        f'<text x="{MARGIN + LABEL_WIDTH + PLOT_WIDTH / 2:.1f}" y="{bottom + 32}"'
        f' text-anchor="middle">{escape(axis)}</text>'
    )
    return parts, bottom


def _x(value: float, low: float, high: float) -> float:
    return MARGIN + LABEL_WIDTH + (value - low) / (high - low) * PLOT_WIDTH


def dot_whisker(title: str, axis: str, rows: list[Interval], include_zero: bool = False) -> str:
    """Mỗi hàng một điểm và đoạn CI; hàng thiếu số ghi `không có`."""
    values = [
        value for row in rows for value in (row.point, row.low, row.high) if value is not None
    ]
    low, high = _range(values or [0.0, 1.0], include_zero)
    parts, bottom = _frame(title, axis, len(rows), low, high)
    if include_zero and low < 0 < high:
        x = _x(0.0, low, high)
        parts.append(
            f'<line x1="{x:.1f}" y1="{TOP - 6}" x2="{x:.1f}" y2="{bottom}" stroke="#888"'
            ' stroke-dasharray="3,3"/>'
        )
    for index, row in enumerate(rows):
        y = TOP + index * ROW_HEIGHT + ROW_HEIGHT / 2
        parts.append(f'<text x="{MARGIN}" y="{y + 4:.1f}">{escape(row.label)}</text>')
        if row.point is None:
            parts.append(
                f'<text x="{MARGIN + LABEL_WIDTH}" y="{y + 4:.1f}" fill="#888">không có</text>'
            )
            continue
        if row.low is not None and row.high is not None:
            parts.append(
                f'<line x1="{_x(row.low, low, high):.1f}" y1="{y:.1f}"'
                f' x2="{_x(row.high, low, high):.1f}" y2="{y:.1f}" stroke="#1f4e79"'
                ' stroke-width="2"/>'
            )
        parts.append(
            f'<circle cx="{_x(row.point, low, high):.1f}" cy="{y:.1f}" r="4" fill="#1f4e79"/>'
        )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def strip(title: str, axis: str, rows: list[tuple[str, list[float]]]) -> str:
    """Mỗi hàng các giá trị từng run (ví dụ độ trễ phát hiện)."""
    values = [value for _label, items in rows for value in items]
    low, high = _range(values or [0.0, 1.0], include_zero=True)
    parts, _bottom = _frame(title, axis, len(rows), low, high)
    for index, (name, items) in enumerate(rows):
        y = TOP + index * ROW_HEIGHT + ROW_HEIGHT / 2
        parts.append(f'<text x="{MARGIN}" y="{y + 4:.1f}">{escape(name)}</text>')
        if not items:
            parts.append(
                f'<text x="{MARGIN + LABEL_WIDTH}" y="{y + 4:.1f}" fill="#888">không có</text>'
            )
        for value in items:
            parts.append(
                f'<circle cx="{_x(value, low, high):.1f}" cy="{y:.1f}" r="3.5"'
                ' fill="#1f4e79" fill-opacity="0.6"/>'
            )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"
