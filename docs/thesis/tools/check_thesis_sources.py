"""Kiểm nguồn của báo cáo đồ án: danh mục bảng/hình, macro số liệu, BibTeX.

Chạy từ gốc repo: python3 -I docs/thesis/tools/check_thesis_sources.py

1. Mọi đường dẫn ở mục 4.1 của docs/processed/plan/thesis-outline-v1.md có trong manifest gói final-results-v1.
2. Mọi macro ở mục 5 đi được tới một giá trị trong file JSON của gói (in giá trị để đối chiếu với findings).
3. references.bib: khóa không trùng, ngoặc cân, có title, không có & % # chưa escape; phủ đủ khóa của
   literature-matrix-v1; mọi khóa BibTeX được trích trong đề cương có trong .bib.

Thoát 1 nếu có lỗi. Chỉ đọc file, không ghi gì.
"""
import json
import re
import sys
from pathlib import Path

OUTLINE = Path("docs/processed/plan/thesis-outline-v1.md")
BIB = Path("docs/thesis/references.bib")
MATRIX = Path("docs/processed/plan/literature-matrix-v1.md")
PACK = "aiops-platform/training/evaluations/final-test-v1/"
MANIFEST = Path(PACK + "results-freeze/final-results-v1.json")


def section(text: str, start: str, end: str) -> str:
    return text[text.index(start) : text.index(end)]


def resolve(data, path: str):
    """Đi theo đường dẫn chấm; `name[*]` lấy mọi phần tử của danh sách."""
    values = [data]
    for seg in path.split("."):
        star = seg.endswith("[*]")
        key = seg[:-3] if star else seg
        values = [v[key] for v in values]
        if star:
            values = [item for v in values for item in v]
    return values if "[*]" in path else values[0]


def main() -> int:
    errors: list[str] = []
    outline = OUTLINE.read_text()
    files = json.loads(MANIFEST.read_text())["files"]

    sec41 = section(outline, "### 4.1", "### 4.2")
    catalog = re.findall(r"^\| [TH]-[^|]+\| `([^`]+)`", sec41, re.M)
    if len(catalog) != len(re.findall(r"^\| [TH]-", sec41, re.M)):
        errors.append("danh mục: có dòng `| T-…`/`| H-…` sai khuôn (thiếu đường dẫn trong backtick)")
    missing = [p for p in catalog if PACK + p not in files]
    errors += [f"danh mục: {p} không có trong manifest" for p in missing]
    print(f"danh mục: {len(catalog)} đường dẫn, thiếu {len(missing)}")

    sec5 = section(outline, "## 5.", "## 6.")
    rows = re.findall(r"^\| `(\\[^`]+)` \| `([^`]+)` \| `([^`]+)` \| ([^|]+)\|", sec5, re.M)
    if len(rows) != len(re.findall(r"^\| `\\", sec5, re.M)):
        errors.append("macro: có dòng `| \\…` sai khuôn (cần 4 cột: macro, file, trường, công thức)")
    errors += [f"macro: tên {m} có ký tự ngoài chữ cái" for m, *_ in rows if not re.fullmatch(r"\\[A-Za-z]+", m)]
    names = [r[0] for r in rows]
    errors += [f"macro trùng tên: {n}" for n in {n for n in names if names.count(n) > 1}]
    for macro, file, path, formula in rows:
        if PACK + file not in files:
            errors.append(f"{macro}: {file} không có trong manifest")
            continue
        try:
            value = resolve(json.loads(Path(PACK + file).read_text()), path)
        except (KeyError, TypeError) as error:
            errors.append(f"{macro}: không đi được tới {path} ({error!r})")
            continue
        if isinstance(value, list):
            if "min" in formula:
                value = min(value)
            elif "max" in formula:
                value = max(value)
            else:
                errors.append(f"{macro}: trường là danh sách nhưng công thức không có min/max")
        print(f"  {macro:28s} {value}")
    print(f"macro: {len(rows)}")

    bib = BIB.read_text()
    entries = re.findall(r"^@(\w+)\{([^,]+),(.*?)^\}", bib, re.S | re.M)
    keys = [k for _, k, _ in entries]
    errors += [f"bib: khóa trùng {k}" for k in {k for k in keys if keys.count(k) > 1}]
    if len(entries) != len(re.findall(r"^@", bib, re.M)):
        errors.append("bib: có mục không tách được (thiếu dấu } đóng ở đầu dòng)")
    for _, key, body in entries:
        depth = 0
        for ch in body:
            depth += (ch == "{") - (ch == "}")
            if depth < 0:
                break
        if depth != 0:
            errors.append(f"bib: {key} ngoặc không cân")
        if not re.search(r"^\s*title = ", body, re.M):
            errors.append(f"bib: {key} thiếu title")
        if re.search(r"(?<!\\)[&%#]", body):
            errors.append(f"bib: {key} có & % # chưa escape")
    mapped = set()
    for comment in re.findall(r"^% literature-matrix: (.*)$", bib, re.M):
        mapped |= {x.strip() for x in comment.split(",")}
    matrix_keys = set(re.findall(r"\*\*(L-[A-Za-z0-9-]+)\*\*", MATRIX.read_text())) | {f"L{i}" for i in range(1, 13)}
    errors += [f"bib: thiếu khóa literature-matrix {k}" for k in sorted(matrix_keys - mapped)]
    cited = set(re.findall(r"`([a-z]+[0-9]{4}[a-z]+|[a-z]+)`", section(outline, "### Chương 1.", "### Chương 2.")))
    cited |= set(re.findall(r"Trích ((?:`[a-z0-9]+`(?:, )?)+)", outline))
    flat = set()
    for c in cited:
        flat |= set(re.findall(r"[a-z0-9]+", c)) if "`" in c else {c}
    unknown = sorted(k for k in flat if re.fullmatch(r"[a-z]+[0-9]{4}[a-z]+|opentelemetry|prometheus|grafana\w*|k6|toxiproxy|rabbitmq|postgresql|dockercompose|rcaeval", k) and k not in keys)
    errors += [f"đề cương trích khóa không có trong bib: {k}" for k in unknown]
    unverified = re.findall(r"^@\w+\{([^,]+),[^@]*?note = \{chưa kiểm", bib, re.M)
    print(f"bib: {len(entries)} mục, phủ {len(mapped & matrix_keys)}/{len(matrix_keys)} khóa literature-matrix, còn phần chưa kiểm {len(unverified)}: {', '.join(unverified)}")

    for error in errors:
        print("LỖI:", error)
    print("đạt" if not errors else f"{len(errors)} lỗi")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
