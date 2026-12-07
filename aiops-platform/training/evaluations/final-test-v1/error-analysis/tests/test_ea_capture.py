"""Test phần bọc hàm và đổi sang JSON (`capture.py`) trên module dựng tay.

Chạy: xem README.md (mục Test).
"""

from __future__ import annotations

import json
import sys
import types
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import capture  # noqa: E402


def _module() -> types.ModuleType:
    """Module giả: `outer` gọi `inner` qua tên của module (như code engine gọi hàm cùng module)."""
    module = types.ModuleType("fake")

    def inner(value: int) -> int:
        return value * 10

    def outer(values: list[int]) -> int:
        return sum(module.inner(value) for value in values)

    def broken() -> None:
        raise ValueError("hỏng")

    module.inner, module.outer, module.broken = inner, outer, broken
    return module


def test_wrapped_functions_return_original_values_and_nest_calls() -> None:
    module = _module()
    recorder = capture.Recorder()
    with recorder.wrap([(module, "outer"), (module, "inner")]):
        assert module.outer([1, 2]) == 30
        assert module.outer([3]) == 30
    outer = recorder.top("outer")
    assert [call.args for call in outer] == [([1, 2],), ([3],)]
    assert [child.result for child in outer[0].children] == [10, 20]
    assert outer[1].only("inner").result == 30
    assert recorder.top("inner") == []


def test_wrap_restores_functions_and_keeps_exceptions() -> None:
    module = _module()
    original = module.inner
    recorder = capture.Recorder()
    with recorder.wrap([(module, "broken"), (module, "inner")]):
        with pytest.raises(ValueError, match="hỏng"):
            module.broken()
        assert module.inner(1) == 10
    assert module.inner is original
    assert [call.name for call in recorder.calls] == ["broken", "inner"]
    assert recorder.calls[1].children == []


def test_only_requires_exactly_one_call() -> None:
    module = _module()
    recorder = capture.Recorder()
    with recorder.wrap([(module, "outer"), (module, "inner")]):
        module.outer([1, 2])
    with pytest.raises(RuntimeError, match="đúng một lời gọi inner, có 2"):
        recorder.top("outer")[0].only("inner")


@dataclass
class _Item:
    moment: datetime
    tags: set[str]
    pair: tuple[str, float]
    big: list[int] = field(default_factory=list)


def test_plain_makes_json_values() -> None:
    local = timezone(timedelta(hours=7))
    item = _Item(datetime(2026, 12, 3, 5, 19, 45, tzinfo=local), {"b", "a"}, ("x", float("inf")))
    value = capture.plain(
        {("gateway", "identity"): item, "nan": float("nan"), "path": Path("/a")},
        skip=frozenset({"big"}),
    )
    assert value == {
        "('gateway', 'identity')": {
            "moment": "2026-12-02T22:19:45Z",
            "tags": ["a", "b"],
            "pair": ["x", "inf"],
        },
        "nan": "nan",
        "path": "/a",
    }
    json.dumps(value, allow_nan=False)
    assert capture.iso(datetime(2026, 12, 2, 22, 19, 45, 500000, tzinfo=UTC)) == (
        "2026-12-02T22:19:45.500000Z"
    )


def test_plain_rejects_unknown_types() -> None:
    with pytest.raises(TypeError):
        capture.plain(object())
