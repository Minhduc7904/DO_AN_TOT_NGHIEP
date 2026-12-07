"""Kiểm kết quả phát lại trùng prediction đích (task-01 tuần 21).

Chỉ dùng thư viện chuẩn, không import code của pipeline, để test chạy được trên dữ liệu dựng tay.

- `verdict` và mọi phần tử `ranking[]` (`rank`, `candidate`, `score`, `components`) phải trùng chính
  xác.
- Các trường còn lại so bằng `differing` của `analysis/compare_rerun.py` (bỏ trường thời gian,
  sha256, `*_ref`, `*artifact_id`), như lần so chạy lại của task-06 tuần 19.
- `model.inputs` (đường dẫn, sha256 của đầu vào) phải trùng chính xác: chứng minh phát lại đọc đúng
  file đầu vào của prediction đích.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
RANKING_EXACT = ("rank", "candidate", "score", "components")
#: File không phải kết quả của một incident trong thư mục `<variant>/<run_id>/`.
NOT_RESULTS = frozenset({"manifest.json"})


def _load_compare_rerun() -> Any:
    path = HERE.parent / "analysis" / "compare_rerun.py"
    spec = importlib.util.spec_from_file_location("ft_compare_rerun", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Không nạp được {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


compare_rerun = _load_compare_rerun()


class ReplayMismatch(Exception):
    """Phát lại không trùng prediction đích: không ghi giá trị trung gian."""

    def __init__(self, problems: dict[str, list[str]]):
        self.problems = problems
        lines = [f"{key}: {', '.join(items)}" for key, items in sorted(problems.items())]
        super().__init__("phát lại khác prediction đích:\n  " + "\n  ".join(lines))


def compare_result(replayed: dict[str, Any], target: dict[str, Any]) -> list[str]:
    """Danh sách chỗ khác (rỗng khi trùng)."""
    problems: list[str] = []
    if replayed.get("verdict") != target.get("verdict"):
        problems.append(f"verdict ({target.get('verdict')!r} → {replayed.get('verdict')!r})")
    old, new = target.get("ranking"), replayed.get("ranking")
    if not isinstance(old, list) or not isinstance(new, list):
        problems.append("ranking (không phải danh sách)")
    elif len(old) != len(new):
        problems.append(f"ranking (số phần tử {len(old)} → {len(new)})")
    else:
        for index, (a, b) in enumerate(zip(old, new, strict=True)):
            for key in RANKING_EXACT:
                if (key in a) != (key in b) or a.get(key) != b.get(key):
                    problems.append(f"ranking[{index}].{key}")
    old_inputs = (target.get("model") or {}).get("inputs")
    new_inputs = (replayed.get("model") or {}).get("inputs")
    if old_inputs != new_inputs:
        problems.append("model.inputs (đầu vào khác)")
    # Gồm cả phần còn lại của từng phần tử ranking (evidence, mechanism, propagation_path).
    problems += [
        f"trường {path or '/'}"
        for path in sorted(set(compare_rerun.differing(target, replayed)))
        if path != "/verdict"
    ]
    return problems


def result_files(folder: Path) -> dict[str, Path]:
    """incident_id → file kết quả trong `<variant>/<run_id>/`."""
    if not folder.is_dir():
        return {}
    return {
        path.stem: path for path in sorted(folder.glob("*.json")) if path.name not in NOT_RESULTS
    }


def compare_folder(replayed: Path, target: Path) -> dict[str, list[str]]:
    """So mọi incident của một (variant, run): incident thiếu hoặc thừa cũng là lệch."""
    new, old = result_files(replayed), result_files(target)
    problems: dict[str, list[str]] = {}
    if not old:
        problems["<thư mục đích>"] = [f"không có kết quả nào ở {target}"]
    for incident in sorted(set(old) | set(new)):
        if incident not in new:
            problems[incident] = ["phát lại không có incident này"]
        elif incident not in old:
            problems[incident] = ["prediction đích không có incident này"]
        else:
            found = compare_result(_read(new[incident]), _read(old[incident]))
            if found:
                problems[incident] = found
    return problems


def require_match(replayed: Path, target: Path) -> list[str]:
    """Danh sách incident đã kiểm trùng; ném `ReplayMismatch` khi có lệch."""
    problems = compare_folder(replayed, target)
    if problems:
        raise ReplayMismatch(problems)
    return sorted(result_files(target))


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))
