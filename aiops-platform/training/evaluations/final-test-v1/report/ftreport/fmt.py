"""Định dạng số theo văn phong tài liệu (dấu phẩy thập phân) và câu kết luận của bản đăng ký.

Mọi formatter có tên trong `FORMATTERS` để `verify` gọi lại đúng hàm trên giá trị đọc từ JSON.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

MISSING = "—"
ALPHA = 0.05

PASS = "đạt"
NOT_ENOUGH = "không đủ bằng chứng để kết luận khác biệt"
REVERSED = "đạt ý nghĩa nhưng ngược hướng kỳ vọng"
NO_STATISTICS = "chưa có thống kê"


def _is_number(value: Any) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


def _decimal(value: float, digits: int) -> str:
    text = f"{value:.{digits}f}"
    if text.startswith("-") and float(text) == 0:
        text = text[1:]
    return text.replace(".", ",")


def num(value: Any, digits: int = 3) -> str:
    return _decimal(float(value), digits) if _is_number(value) else MISSING


def num3(value: Any) -> str:
    return num(value, 3)


def num2(value: Any) -> str:
    return num(value, 2)


def sec1(value: Any) -> str:
    return num(value, 1)


def signed3(value: Any) -> str:
    if not _is_number(value):
        return MISSING
    text = _decimal(float(value), 3)
    if text.startswith("-") or float(text.replace(",", ".")) == 0:
        return text
    return "+" + text


def integer(value: Any) -> str:
    if isinstance(value, bool) or value is None:
        return MISSING
    if isinstance(value, int):
        return str(value)
    if _is_number(value) and float(value).is_integer():
        return str(int(value))
    return num3(value)


def text(value: Any) -> str:
    return MISSING if value is None else str(value)


def mark(value: Any) -> str:
    if value is True:
        return "✓"
    if value is False:
        return "✗"
    return MISSING


def pvalue(value: Any) -> str:
    if not _is_number(value):
        return MISSING
    if value < 0.0001:
        return "<0,0001"
    return _decimal(float(value), 4)


def _ci(point: Any, low: Any, high: Any, point_fmt: Callable[[Any], str]) -> str:
    head = point_fmt(point)
    if _is_number(low) and _is_number(high):
        return f"{head} [{point_fmt(low)}; {point_fmt(high)}]"
    return f"{head} [{MISSING}]"


def ci3(point: Any, low: Any, high: Any) -> str:
    """Điểm kèm CI 95%: `0,500 [0,300; 0,700]`; thiếu CI thì `[—]`."""
    return _ci(point, low, high, num3)


def ci_signed3(point: Any, low: Any, high: Any) -> str:
    return _ci(point, low, high, signed3)


def hits(count: Any, total: Any) -> str:
    return f"{integer(count)}/{integer(total)}"


def seconds_list(values: Any) -> str:
    if not isinstance(values, list) or not values:
        return MISSING
    return "; ".join(sec1(value) for value in values)


def counts(mapping: Any) -> str:
    """`{"ranked": 14, "missing": 2}` → `missing 2; ranked 14` (theo tên)."""
    if not isinstance(mapping, dict) or not mapping:
        return MISSING
    return "; ".join(f"{key} {integer(mapping[key])}" for key in sorted(mapping))


def conclusion(p_holm: Any, b: Any, c: Any) -> str:
    """Câu kết luận của một giả thuyết trong họ đăng ký (bản đăng ký mục 1.3, 6).

    Đạt khi p Holm < α **và** b > c (b: số run phương pháp chính đúng Top-1 mà phía kia sai). Đạt
    ý nghĩa với b < c là ngược hướng kỳ vọng. Mọi trường hợp còn lại không đủ bằng chứng.
    """
    if not _is_number(p_holm) or not isinstance(b, int) or not isinstance(c, int):
        return NO_STATISTICS
    if p_holm < ALPHA and b > c:
        return PASS
    if p_holm < ALPHA and b < c:
        return REVERSED
    return NOT_ENOUGH


FORMATTERS: dict[str, Callable[..., str]] = {
    "num3": num3,
    "num2": num2,
    "sec1": sec1,
    "signed3": signed3,
    "int": integer,
    "text": text,
    "mark": mark,
    "p": pvalue,
    "ci3": ci3,
    "ci_signed3": ci_signed3,
    "hits": hits,
    "seconds_list": seconds_list,
    "counts": counts,
    "conclusion": conclusion,
}
