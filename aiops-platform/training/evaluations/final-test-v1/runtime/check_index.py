"""Bước kiểm 1 (luật đo task-05 tuần 20): thư mục làm việc khớp `pipeline/predictions-sha256.json`.

    python3 check_index.py <work> <predictions-sha256.json>

In JSON ra stdout; thoát 1 khi có file thiếu hoặc lệch sha256.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    work, index_path = Path(sys.argv[1]), Path(sys.argv[2])
    index = json.loads(index_path.read_text(encoding="utf-8"))
    missing, mismatched = [], []
    for rel, expected in sorted(index["files"].items()):
        path = work / rel
        if not path.is_file():
            missing.append(rel)
        elif sha256(path) != expected:
            mismatched.append(rel)
    result = {
        "index": str(index_path),
        "files": len(index["files"]),
        "missing": missing,
        "mismatched": mismatched,
        "ok": not missing and not mismatched,
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
