"""Sinh bảng và hình kết quả final test v1; kiểm tài liệu báo cáo khớp output.

    python render.py build  [--root R] [--dataset D] [--out O]
    python render.py check  [--root R] [--dataset D] <tài liệu.md>...
    python render.py verify [--root R] [--out O]

Mặc định `--root` là thư mục `final-test-v1/`, `--dataset` là
`aiops-platform/experiments/datasets/dataset-v1.json`, `--out` là `report/out/`. Mã thoát 0 khi
không có lỗi.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from ftreport.build import check_documents, verify_index, write  # noqa: E402
from ftreport.load import ArtifactError, Artifacts  # noqa: E402

ROOT = HERE.parent
DATASET = HERE.parents[3] / "experiments" / "datasets" / "dataset-v1.json"
OUT = HERE / "out"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("build", "check", "verify"))
    parser.add_argument("documents", nargs="*", type=Path)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--dataset", type=Path, default=DATASET)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    try:
        if args.command == "verify":
            index = json.loads((args.out / "index.json").read_text(encoding="utf-8"))
            checked, composite, errors = verify_index(args.root, index)
            for error in errors:
                print(f"lỗi: {error}", file=sys.stderr)
            print(f"verify: {checked} ô đọc lại khớp nguồn, {composite} ô ghép/tổng hợp")
            return 1 if errors else 0
        art = Artifacts(args.root, args.dataset)
        if args.command == "build":
            index = write(art, args.out)
            print(f"build: {len(index['tables'])} bảng, {len(index['figures'])} hình → {args.out}")
            return 0
        if not args.documents:
            parser.error("check cần ít nhất một tài liệu")
        errors = check_documents(art, args.documents)
        for error in errors:
            print(f"lỗi: {error}", file=sys.stderr)
        print(f"check: {len(args.documents)} tài liệu, {len(errors)} lỗi")
        return 1 if errors else 0
    except ArtifactError as error:
        print(f"lỗi: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
