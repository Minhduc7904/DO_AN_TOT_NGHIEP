"""So output của lần chạy đầu (hai tiến trình chồng nhau ở run đầu) với lần chạy lại run đó.

    python compare_rerun.py <bản sao lưu run đầu> <work> <run_id> <evaluate cũ> <evaluate mới>

So từng file: trùng byte, hoặc trùng nội dung sau khi bỏ trường thời gian, sha256 và ID suy từ
manifest có mốc thời gian. File còn khác thì liệt kê đường dẫn các trường khác (không in giá trị,
để không lộ kết quả). In JSON ra stdout.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

TIME_FIELDS = {"generated_at", "created_at", "finished_at", "started_at", "seconds"}


def volatile(key: str) -> bool:
    return (
        key in TIME_FIELDS
        or "sha256" in key
        or key.endswith("artifact_id")
        or key == "quality_report_id"
        or key.endswith("_ref")
    )


def read(path: Path) -> Any:
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".jsonl":
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    return json.loads(text)


def differing(a: Any, b: Any, prefix: str = "") -> list[str]:
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for key in sorted(set(a) | set(b)):
            if not volatile(key) and a.get(key) != b.get(key):
                out += differing(a.get(key), b.get(key), f"{prefix}/{key}")
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        out = []
        for x, y in zip(a, b, strict=True):
            if x != y:
                out += differing(x, y, f"{prefix}[]")
        return out
    return [prefix]


def compare(old: Path, new: Path) -> dict[str, Any]:
    old_files = {p.relative_to(old) for p in old.rglob("*") if p.is_file()}
    new_files = {p.relative_to(new) for p in new.rglob("*") if p.is_file()}
    identical, equivalent, different = 0, 0, {}
    for rel in sorted(old_files & new_files):
        a, b = old / rel, new / rel
        if a.read_bytes() == b.read_bytes():
            identical += 1
            continue
        fields = differing(read(a), read(b)) if rel.suffix in (".json", ".jsonl") else ["<binary>"]
        if fields:
            different[str(rel)] = sorted({re.sub(r"\[\]", "[]", f) for f in fields})
        else:
            equivalent += 1
    return {
        "only_old": sorted(map(str, old_files - new_files)),
        "only_new": sorted(map(str, new_files - old_files)),
        "identical_bytes": identical,
        "equivalent": equivalent,
        "different_fields": different,
    }


def main() -> int:
    backup, work, run_id, old_eval, new_eval = sys.argv[1:6]
    backup_root, work_root = Path(backup), Path(work)
    result = {
        "run_id": run_id,
        "runs_copy": compare(backup_root / "runs", work_root / "runs" / run_id),
        "degraded": compare(backup_root / "degraded", work_root / "degraded" / run_id),
        "pipeline": compare(backup_root / "pipeline", work_root / "pipeline" / run_id),
        "e5": {
            v.name: compare(v / run_id, work_root / "e5" / v.name / run_id)
            for v in sorted((backup_root / "e5").iterdir())
        },
        "evaluate": compare(Path(old_eval), Path(new_eval)),
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
