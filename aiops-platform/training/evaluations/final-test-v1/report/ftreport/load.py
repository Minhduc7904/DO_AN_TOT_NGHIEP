"""Đọc artifact của `final-test-v1/` theo đường dẫn tương đối và JSON pointer."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .model import Ref

DETECTORS = ("fused", "static", "robust_z", "iforest")
#: Phương pháp RCA theo thứ tự bảng: engine, họ `e2-main`, rồi phần mô tả (bản đăng ký mục 2.2).
METHODS = (
    "rca-engine",
    "static-threshold",
    "max-anomaly",
    "simplerca",
    "baro",
    "base-manual-auto",
    "earliest-anomaly",
    "graph-aware-simple",
)
METHOD_NAMES = {
    "rca-engine": "RCA engine",
    "static-threshold": "Ngưỡng tĩnh",
    "max-anomaly": "Max anomaly",
    "simplerca": "SimpleRCA",
    "baro": "BARO",
    "base-manual-auto": "base-manual-auto",
    "earliest-anomaly": "Earliest anomaly",
    "graph-aware-simple": "Graph-aware simple",
}
FULL = "rq4-full"
#: Điều kiện E3 theo thứ tự protocol mục 13.1.
E3_CONDITIONS = (
    "rq4-trace-keep50",
    "rq4-trace-keep10",
    "rq4-log-no-trace-id",
    "rq4-drop-m",
    "rq4-drop-t",
    "rq4-drop-l",
)
#: Hai điều kiện của giả thuyết E3 (họ `e3-engine-vs-manual`).
E3_HYPOTHESIS_CONDITIONS = ("rq4-trace-keep10", "rq4-drop-t")
E3_REMAINING = tuple(c for c in E3_CONDITIONS if c not in E3_HYPOTHESIS_CONDITIONS)
#: Phương pháp có `compare-variants` cho E3 (`final-analysis.sh`).
E3_METHODS = ("rca-engine", "base-manual-auto", "simplerca", "baro")
E5_CONDITIONS = (
    "e5-evidence-m",
    "e5-evidence-mt",
    "e5-no-graph",
    "e5-no-temporal",
    "e5-detector-robust-z",
)
CASES = ("C2", "C3", "C4", "C6")
PROFILES = ("normal-mixed", "healthy-spike")


class ArtifactError(ValueError):
    pass


def _escape(token: str) -> str:
    return token.replace("~", "~0").replace("/", "~1")


def _unescape(token: str) -> str:
    return token.replace("~1", "/").replace("~0", "~")


def resolve(data: Any, pointer: str) -> Any:
    """JSON pointer (RFC 6901); thiếu khóa thì `KeyError`."""
    if pointer in ("", "/"):
        return data
    current = data
    for raw in pointer.lstrip("/").split("/"):
        token = _unescape(raw)
        if isinstance(current, list):
            current = current[int(token)]
        elif isinstance(current, dict):
            current = current[token]
        else:
            raise KeyError(pointer)
    return current


class Doc:
    """Một file JSON đã đọc; `get` trả `Ref` có đường dẫn nguồn."""

    def __init__(self, rel: str, data: Any) -> None:
        self.rel = rel
        self.data = data

    def get(self, *path: str | int, default: Any = KeyError) -> Ref:
        pointer = "/" + "/".join(_escape(str(part)) for part in path)
        try:
            value = resolve(self.data, pointer)
        except (KeyError, IndexError, ValueError) as error:
            if default is KeyError:
                raise ArtifactError(f"{self.rel}: thiếu {pointer}") from error
            return Ref(default, None)
        return Ref(value, f"{self.rel}#{pointer}")

    def value(self, *path: str | int, default: Any = KeyError) -> Any:
        return self.get(*path, default=default).value


class Artifacts:
    """Gốc là thư mục `final-test-v1/`; `dataset` là `dataset-v1.json` (gắn `run_id` vào slot)."""

    def __init__(self, root: Path, dataset: Path) -> None:
        self.root = root
        self.dataset_path = dataset
        self._cache: dict[str, Doc | None] = {}
        self.dataset = json.loads(dataset.read_text(encoding="utf-8"))
        self.slots: dict[str, dict[str, Any]] = {}
        for slot in self.dataset.get("slots", []):
            if slot.get("split") != "test":
                continue
            for run_id in [slot.get("run_id"), *slot.get("replaced_run_ids", [])]:
                if run_id:
                    self.slots[run_id] = slot

    def doc(self, rel: str) -> Doc:
        found = self.optional(rel)
        if found is None:
            raise ArtifactError(f"thiếu file {rel} trong {self.root}")
        return found

    def optional(self, rel: str) -> Doc | None:
        if rel not in self._cache:
            path = self.root / rel
            self._cache[rel] = (
                Doc(rel, json.loads(path.read_text(encoding="utf-8"))) if path.is_file() else None
            )
        return self._cache[rel]

    def realism_files(self) -> list[str]:
        folder = self.root / "sanity" / "realism"
        return sorted(f"sanity/realism/{path.name}" for path in folder.glob("*.json"))

    def slot_of(self, run_id: str) -> dict[str, Any]:
        if run_id not in self.slots:
            raise ArtifactError(f"run {run_id} không có trong slot test của dataset")
        return self.slots[run_id]

    def slot_id(self, run_id: str) -> str:
        return str(self.slot_of(run_id)["slot_id"])
