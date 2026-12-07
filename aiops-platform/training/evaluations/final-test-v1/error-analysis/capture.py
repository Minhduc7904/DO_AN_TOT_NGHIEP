"""Bọc hàm để ghi đối số và giá trị trả về, và đổi giá trị Python thành JSON (task-01 tuần 21).

Chỉ dùng thư viện chuẩn. Hàm bọc gọi đúng hàm gốc với đúng đối số rồi trả nguyên giá trị của nó,
nên không đổi phép tính. Lời gọi lồng nhau (hàm bọc gọi trong hàm bọc khác) được ghi làm con của
lời gọi ngoài, để mỗi giá trị trung gian gắn đúng với incident đang chạy mà không phải tự dựng lại
thứ tự gọi.
"""

from __future__ import annotations

import contextlib
import dataclasses
import math
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from unittest import mock


@dataclass
class Call:
    name: str
    args: tuple[Any, ...]
    kwargs: dict[str, Any]
    result: Any = None
    children: list[Call] = field(default_factory=list)

    def find(self, name: str) -> list[Call]:
        """Mọi lời gọi `name` nằm dưới lời gọi này (theo thứ tự gọi, mọi độ sâu)."""
        found = []
        for child in self.children:
            if child.name == name:
                found.append(child)
            found += child.find(name)
        return found

    def only(self, name: str) -> Call:
        found = self.find(name)
        if len(found) != 1:
            raise RuntimeError(f"{self.name}: cần đúng một lời gọi {name}, có {len(found)}")
        return found[0]


class Recorder:
    """Ghi lời gọi của các hàm được bọc. Lời gọi ngoài cùng nằm ở `calls`."""

    def __init__(self) -> None:
        self.calls: list[Call] = []
        self._stack: list[Call] = []

    def wrapper(self, name: str, original: Any) -> Any:
        def wrapped(*args: Any, **kwargs: Any) -> Any:
            call = Call(name, args, kwargs)
            (self._stack[-1].children if self._stack else self.calls).append(call)
            self._stack.append(call)
            try:
                call.result = original(*args, **kwargs)
            finally:
                self._stack.pop()
            return call.result

        return wrapped

    @contextlib.contextmanager
    def wrap(self, targets: list[tuple[Any, str]]) -> Iterator[Recorder]:
        """Bọc `getattr(module, name)` trong khối `with`; tên ghi là `name`.

        Dùng `mock.patch.object(..., wraps=...)`: lời gọi đi qua `wrapped` tới đúng hàm gốc."""
        with contextlib.ExitStack() as stack:
            for module, name in targets:
                original = getattr(module, name)
                stack.enter_context(
                    mock.patch.object(module, name, wraps=self.wrapper(name, original))
                )
            yield self

    def top(self, name: str) -> list[Call]:
        return [call for call in self.calls if call.name == name]


def iso(moment: datetime | None) -> str | None:
    if moment is None:
        return None
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z")


def plain(value: Any, skip: frozenset[str] = frozenset()) -> Any:
    """Giá trị JSON được: datetime → ISO UTC, dataclass → dict (bỏ trường trong `skip`), tập →
    danh sách đã sắp, khóa không phải chuỗi → `str`, số vô cực hoặc NaN → chuỗi `"inf"`/`"nan"`."""
    if isinstance(value, datetime):
        return iso(value)
    if isinstance(value, float):
        if math.isnan(value):
            return "nan"
        if math.isinf(value):
            return "inf" if value > 0 else "-inf"
        return value
    if value is None or isinstance(value, str | int | bool):
        return value
    if isinstance(value, Path):
        return str(value)
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {
            item.name: plain(getattr(value, item.name), skip)
            for item in dataclasses.fields(value)
            if item.name not in skip
        }
    if isinstance(value, dict):
        return {
            (key if isinstance(key, str) else str(key)): plain(item, skip)
            for key, item in value.items()
        }
    if isinstance(value, set | frozenset):
        return sorted((plain(item, skip) for item in value), key=repr)
    if isinstance(value, list | tuple):
        return [plain(item, skip) for item in value]
    raise TypeError(f"Không đổi được sang JSON: {type(value).__name__}")
