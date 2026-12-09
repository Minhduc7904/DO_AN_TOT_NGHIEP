"""Nguồn số liệu và kiểm nguồn của báo cáo đồ án (task-06 tuần 22). Chỉ dùng thư viện chuẩn.

    python3 -I docs/thesis/tools/thesis_sources.py build   # sinh docs/thesis/generated/numbers.tex
    python3 -I docs/thesis/tools/thesis_sources.py check   # thoát 1 nếu có lệch, in vị trí

`build` đọc danh sách macro ở mục 5 của đề cương (docs/processed/plan/thesis-outline-v1.md), đi
theo trường JSON trong file của gói `final-results-v1`, định dạng bằng `report/ftreport/fmt.py`
của gói (cùng hàm sinh bảng) và ghi một `\\newcommand` cho mỗi số, kèm comment nguồn.

`check` (chỉ đọc, không ghi file):
1. sinh lại macro trong bộ nhớ và so với `numbers.tex` đã commit;
2. gói khớp manifest: `freeze_results.py check --hashes-only`;
3. quét `.tex` của báo cáo tìm số gõ tay không qua macro (luật và allowlist ở README);
4. `references.bib`: cú pháp (parser riêng, thư viện chuẩn), khóa trùng, trường bắt buộc theo loại
   mục, `& % #` chưa escape, phủ khóa của literature-matrix, khóa đề cương trích có trong bib;
5. danh mục bảng và hình (đề cương mục 4.1) có trong manifest của gói.

`--root` chỉ dùng cho test trên bản chép tạm; mặc định là gốc repo chứa script.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

REPO = Path(__file__).resolve().parents[3]
OUTLINE = "docs/processed/plan/thesis-outline-v1.md"
MATRIX = "docs/processed/plan/literature-matrix-v1.md"
THESIS = "docs/thesis"
BIB = THESIS + "/references.bib"
NUMBERS = THESIS + "/generated/numbers.tex"
ALLOWLIST = THESIS + "/tools/tex-allowlist.json"
PACK = "aiops-platform/training/evaluations/final-test-v1/"
FREEZE_DIR = PACK + "results-freeze"
FMT = PACK + "report/ftreport/fmt.py"

MINUS_SIGNS = {"−": -1, "-": -1, "+": 1}


# ---------------------------------------------------------------- macro số liệu


@dataclass(frozen=True)
class Row:
    """Một dòng bảng ở đề cương mục 5."""

    macro: str
    file: str  # tương đối với PACK; "—" là số suy ra từ macro khác
    field: str
    formula: str
    line: int


@dataclass(frozen=True)
class Formula:
    aggregate: str | None  # min | max | đếm true | số phần tử
    digits: int | None
    signed: bool
    pvalue: bool


AGGREGATES = ("min", "max", "đếm true", "số phần tử")
ROW_RE = re.compile(r"^\| `(\\[^`]+)` \| (`[^`]+`|—) \| `([^`]+)` \| ([^|]+?) \|$")
DERIVED_RE = re.compile(r"^(\\[A-Za-z]+) ([−+-]) (\\[A-Za-z]+)$")


def parse_formula(text: str) -> Formula:
    """Cột công thức: `—`, hoặc các phần cách nhau bởi `, `: một phép gộp (`min`, `max`,
    `đếm true`, `số phần tử`), `làm tròn N chữ số`, `có dấu`, `p`. Phần lạ thì lỗi."""
    aggregate, digits, signed, pvalue = None, None, False, False
    if text == "—":
        return Formula(None, None, False, False)
    for part in text.split(", "):
        if part in AGGREGATES and aggregate is None:
            aggregate = part
        elif (m := re.fullmatch(r"làm tròn (\d) chữ số", part)) and digits is None:
            digits = int(m.group(1))
        elif part == "có dấu" and not signed:
            signed = True
        elif part == "p" and not pvalue:
            pvalue = True
        else:
            raise ValueError(f"công thức không hiểu: {part!r} trong {text!r}")
    if signed and digits is None:
        raise ValueError(f"`có dấu` cần `làm tròn N chữ số`: {text!r}")
    if pvalue and (digits is not None or signed):
        raise ValueError(f"`p` đã có số chữ số riêng, không ghép với làm tròn hay dấu: {text!r}")
    return Formula(aggregate, digits, signed, pvalue)


def section(text: str, start: str, end: str) -> tuple[str, int]:
    """Đoạn từ `start` tới `end` và số dòng (đếm từ 1) của dòng đầu đoạn."""
    i = text.index(start)
    return text[i : text.index(end, i)], text.count("\n", 0, i) + 1


def parse_rows(root: Path) -> tuple[list[Row], list[str]]:
    errors: list[str] = []
    sec, first = section((root / OUTLINE).read_text("utf-8"), "## 5.", "## 6.")
    rows: list[Row] = []
    for offset, line in enumerate(sec.splitlines()):
        if not line.startswith("| `\\"):
            continue
        where = f"{OUTLINE}:{first + offset}"
        m = ROW_RE.match(line)
        if not m:
            errors.append(f"{where}: dòng macro sai khuôn (4 cột: macro, file, trường, công thức)")
            continue
        macro, file, field, formula = m.groups()
        if not re.fullmatch(r"\\[A-Za-z]+", macro):
            errors.append(f"{where}: tên macro {macro} có ký tự ngoài chữ cái")
            continue
        rows.append(Row(macro, file.strip("`"), field, formula.strip(), first + offset))
    names = [r.macro for r in rows]
    errors += [
        f"{OUTLINE}: macro trùng tên {n}" for n in sorted({n for n in names if names.count(n) > 1})
    ]
    return rows, errors


def resolve(data: Any, path: str) -> tuple[list[Any], bool]:
    """Đi theo đường dẫn chấm. `*` là mọi giá trị của dict hoặc mọi phần tử của danh sách;
    `tên[*]` là mọi phần tử của danh sách `tên`. Trả (giá trị, có đi qua `*` không)."""
    values, multi = [data], False
    for seg in path.split("."):
        star = seg.endswith("[*]")
        key = seg[:-3] if star else seg
        if key == "*":
            multi = True
            values = [item for v in values for item in (v.values() if isinstance(v, dict) else v)]
            continue
        values = [v[key] for v in values]
        if star:
            multi = True
            values = [item for v in values for item in v]
    return values, multi


def load_fmt(root: Path) -> ModuleType:
    """`fmt.py` của gói (cùng hàm định dạng với bảng). Không ghi `__pycache__` vào thư mục gói."""
    spec = importlib.util.spec_from_file_location("thesis_pack_fmt", root / FMT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    saved, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = saved
    return module


def latest_manifest(root: Path) -> Path:
    found = sorted(
        (root / FREEZE_DIR).glob("final-results-v*.json"),
        key=lambda p: int(re.search(r"v(\d+)\.json$", p.name).group(1)),  # type: ignore[union-attr]
    )
    if not found:
        raise FileNotFoundError(f"không có manifest final-results-v*.json trong {FREEZE_DIR}")
    return found[-1]


def is_number(value: Any) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def row_value(
    row: Row, formula: Formula, root: Path, pack_files: set[str], raw: dict[str, Any]
) -> Any:
    if row.file == "—":
        m = DERIVED_RE.match(row.field)
        if not m:
            raise ValueError(
                f"số suy ra viết dạng `\\A − \\B` hoặc `\\A + \\B`, không phải {row.field!r}"
            )
        left, op, right = m.groups()
        for name in (left, right):
            if name not in raw:
                raise ValueError(f"{name} chưa có ở dòng trước trong bảng")
        if formula.aggregate:
            raise ValueError("số suy ra không có phép gộp")
        return raw[left] + MINUS_SIGNS[op] * raw[right]
    paths = sorted(root.glob(PACK + row.file)) if "*" in row.file else [root / PACK / row.file]
    if not paths:
        raise ValueError(f"không có file nào khớp {row.file}")
    values: list[Any] = []
    multi = "*" in row.file
    for path in paths:
        rel = path.relative_to(root).as_posix()
        if rel not in pack_files:
            raise ValueError(f"{rel} không có trong manifest của gói")
        try:
            got, star = resolve(json.loads(path.read_text("utf-8")), row.field)
        except (KeyError, TypeError, IndexError) as error:
            raise ValueError(f"không đi được tới {row.field} trong {rel} ({error!r})") from error
        values += got
        multi = multi or star
    if not multi and isinstance(values[0], list):
        values, multi = values[0], True  # trường là danh sách: gộp trên các phần tử của nó
    if multi != bool(formula.aggregate):
        raise ValueError(
            "trường nhiều giá trị cần đúng một phép gộp"
            if multi
            else "trường một giá trị không có phép gộp"
        )
    if not multi:
        return values[0]
    if formula.aggregate == "số phần tử":
        return len(values)
    if formula.aggregate == "đếm true":
        if not all(isinstance(v, bool) for v in values):
            raise ValueError("`đếm true` cần mọi giá trị là true/false")
        return sum(v is True for v in values)
    if not values or not all(is_number(v) for v in values):
        raise ValueError(f"`{formula.aggregate}` cần danh sách số khác rỗng")
    return min(values) if formula.aggregate == "min" else max(values)


def render(value: Any, formula: Formula, fmt: ModuleType) -> str:
    if not is_number(value):
        raise ValueError(f"giá trị không phải số: {value!r}")
    if formula.pvalue:
        text = fmt.pvalue(value)
    elif formula.digits is not None:
        text = (
            fmt.signed(value, formula.digits) if formula.signed else fmt.num(value, formula.digits)
        )
    elif isinstance(value, int):
        text = str(value)
    else:
        raise ValueError(
            f"giá trị {value!r} không phải số nguyên: ghi `làm tròn N chữ số` ở cột công thức"
        )
    if not re.fullmatch(r"<?[+−]?\d+(,\d+)?", text):
        raise ValueError(f"định dạng ra chuỗi lạ {text!r}")
    return text.replace("<", "\\textless{}")


def describe(value: Any) -> str:
    return repr(value) if not isinstance(value, float) else repr(round(value, 10))


def build_numbers(root: Path) -> tuple[str, list[str]]:
    """Nội dung `numbers.tex` và danh sách lỗi (có lỗi thì nội dung không dùng được)."""
    rows, errors = parse_rows(root)
    manifest_path = latest_manifest(root)
    manifest = json.loads(manifest_path.read_text("utf-8"))
    pack_files = set(manifest["files"])
    fmt = load_fmt(root)
    sha = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    lines = [
        "% Sinh tự động bởi docs/thesis/tools/thesis_sources.py build. Không sửa tay:"
        " sửa đề cương mục 5 rồi build lại.",
        f"% Gói: {manifest['version']}, manifest {manifest_path.relative_to(root).as_posix()}"
        f" (sha256 {sha}).",
        f"% File nguồn tính từ {PACK}. Định dạng: {FMT} (dấu phẩy thập phân, dấu trừ U+2212).",
        "% Mỗi macro: comment `file : trường : công thức (giá trị gốc)` rồi \\newcommand.",
        "",
    ]
    raw: dict[str, Any] = {}
    for row in rows:
        where = f"{OUTLINE}:{row.line}: {row.macro}"
        try:
            formula = parse_formula(row.formula)
            value = row_value(row, formula, root, pack_files, raw)
            text = render(value, formula, fmt)
        except (ValueError, OSError, json.JSONDecodeError) as error:
            errors.append(f"{where}: {error}")
            continue
        raw[row.macro] = value
        if row.file == "—":
            left, _, right = row.field.split(" ")
            op = row.field.split(" ")[1]
            origin = f"{describe(raw[left])} {op} {describe(raw[right])} = {describe(value)}"
            lines.append(f"% số suy ra : {row.field} : {row.formula} ({origin})")
        else:
            lines.append(f"% {row.file} : {row.field} : {row.formula} ({describe(value)})")
        lines.append(f"\\newcommand{{{row.macro}}}{{{text}}}")
    return "\n".join(lines) + "\n", errors


def check_numbers(root: Path) -> list[str]:
    content, errors = build_numbers(root)
    if errors:
        return errors
    target = root / NUMBERS
    if not target.exists():
        return [f"{NUMBERS}: chưa có file, chạy `build`"]
    committed = target.read_text("utf-8").splitlines()
    fresh = content.splitlines()
    out = []
    for i in range(max(len(committed), len(fresh))):
        old = committed[i] if i < len(committed) else "<hết file>"
        new = fresh[i] if i < len(fresh) else "<hết file>"
        if old != new:
            out.append(f"{NUMBERS}:{i + 1}: file có {old!r}, sinh lại từ gói ra {new!r}")
    if out:
        out.append(
            f"{NUMBERS}: lệch {len(out)} dòng với gói; nếu đề cương mục 5 vừa đổi thì chạy"
            " `build`, nếu không thì có sửa tay hoặc nguồn đổi"
        )
    return out


# ---------------------------------------------------------------- gói khớp manifest


def check_manifest(root: Path) -> list[str]:
    proc = subprocess.run(
        [sys.executable, "-I", "freeze_results.py", "check", "--hashes-only"],
        cwd=root / FREEZE_DIR,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode == 0:
        return []
    tail = (proc.stdout + proc.stderr).strip().splitlines()[-15:]
    return [
        f"{FREEZE_DIR}/freeze_results.py check --hashes-only thoát {proc.returncode}:",
        *("    " + t for t in tail),
    ]


# ---------------------------------------------------------------- số gõ tay trong .tex

# Lệnh có đối số không phải văn bản: bỏ đối số tùy chọn `[…]` và N đối số `{…}`
# (None: mọi nhóm liền nhau).
ALL_GROUPS = (
    "label ref eqref pageref autoref cref Cref nameref",
    "cite citep citet citeauthor citeyear nocite parencite textcite autocite",
    "input include includegraphics includesvg includepdf",
    "usepackage RequirePackage documentclass bibliography bibliographystyle addbibresource",
    "url path nolinkurl",
    "setlength addtolength setcounter addtocounter vspace hspace vskip hskip rule cline cmidrule",
    "newcommand renewcommand providecommand linespread fontsize",
)
NON_PROSE: dict[str, int | None] = {
    **dict.fromkeys(" ".join(ALL_GROUPS).split(), None),
    "begin": 1,  # tên môi trường; đối số của môi trường bảng, khung ở ENV_ARGS
    "end": 1,
    "href": 1,
    "scalebox": 1,
    "resizebox": 2,
    "multicolumn": 2,
    "multirow": 2,
}
ENV_ARGS = {
    "tabular": 1,
    "tabular*": 2,
    "tabularx": 2,
    "tabulary": 2,
    "longtable": 1,
    "array": 1,
    "minipage": 1,
    "multicols": 1,
    "wrapfigure": 2,
    "subfigure": 1,
}
VERBATIM_ENVS = ("verbatim", "verbatim*", "lstlisting", "minted", "Verbatim")
NUMBER_RE = re.compile(r"\d+(?:(?:\{,\}|[.,])\d+)*")
YEAR_RE = re.compile(r"(?:19|20)\d\d")


def blank(text: str, start: int, end: int) -> str:
    """Thay đoạn bằng khoảng trắng, giữ xuống dòng để số dòng và cột không đổi."""
    return text[:start] + re.sub(r"[^\n]", " ", text[start:end]) + text[end:]


def group_end(text: str, i: int, open_: str, close: str) -> int:
    """Vị trí sau nhóm cân bắt đầu ở `text[i] == open_`; -1 nếu không đóng."""
    depth = 0
    while i < len(text):
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        depth += (ch == open_) - (ch == close)
        i += 1
        if depth == 0:
            return i
    return -1


def strip_tex(text: str) -> str:
    """Xóa (thay bằng khoảng trắng) phần không phải văn bản: preamble, comment, verbatim,
    đối số của lệnh trong `NON_PROSE`, đối số tùy chọn của `\\\\`."""
    if (m := re.search(r"\\begin\{document\}", text)) is not None:
        text = blank(text, 0, m.end())
    text = re.sub(r"(?<!\\)%[^\n]*", lambda m: " " * len(m.group()), text)
    for env in VERBATIM_ENVS:
        pattern = re.compile(
            r"\\begin\{" + re.escape(env) + r"\}.*?\\end\{" + re.escape(env) + r"\}", re.S
        )
        while (m := pattern.search(text)) is not None:
            text = blank(text, m.start(), m.end())
    while (m := re.search(r"\\verb\*?([^A-Za-z\s])", text)) is not None:
        close = text.find(m.group(1), m.end())
        text = blank(text, m.start(), close + 1 if close >= 0 else len(text))
    text = re.sub(r"\\\\\*?\[[^\]\n]*\]", lambda m: " " * len(m.group()), text)
    pos = 0
    cmd = re.compile(
        r"\\(" + "|".join(sorted(NON_PROSE, key=len, reverse=True)) + r")(?![A-Za-z])\*?"
    )
    while (m := cmd.search(text, pos)) is not None:
        limit = NON_PROSE[m.group(1)]
        if m.group(1) == "begin" and (env := re.match(r"\s*\{([^{}]*)\}", text[m.end() :])):
            limit = 1 + ENV_ARGS.get(env.group(1), 0)
        i, taken = m.end(), 0
        while True:
            j = i
            while j < len(text) and text[j] in " \t":
                j += 1
            if j < len(text) and text[j] == "[":
                end = group_end(text, j, "[", "]")
            elif j < len(text) and text[j] == "{" and (limit is None or taken < limit):
                end = group_end(text, j, "{", "}")
                taken += 1
            else:
                break
            if end < 0:
                break
            i = end
        text = blank(text, m.start(), i)
        pos = m.start() + 1
    return text


def load_allowlist(root: Path) -> tuple[list[dict[str, str]], list[str]]:
    path = root / ALLOWLIST
    if not path.exists():
        return [], []
    try:
        entries = json.loads(path.read_text("utf-8"))
    except json.JSONDecodeError as error:
        return [], [f"{ALLOWLIST}: JSON lỗi ({error})"]
    errors = []
    if not isinstance(entries, list):
        return [], [f"{ALLOWLIST}: cần danh sách"]
    for i, e in enumerate(entries):
        if (
            not isinstance(e, dict)
            or set(e) - {"text", "file", "reason"}
            or not e.get("text")
            or not e.get("reason")
        ):
            errors.append(
                f"{ALLOWLIST}[{i}]: mỗi mục cần `text` và `reason` (lý do), `file` tùy chọn"
            )
    return [e for e in entries if isinstance(e, dict)], errors


def scan_tex(root: Path) -> list[str]:
    allow, errors = load_allowlist(root)
    for path in sorted((root / THESIS).rglob("*.tex")):
        rel = path.relative_to(root).as_posix()
        if rel.startswith(THESIS + "/generated/"):
            continue
        original = path.read_text("utf-8")
        text = strip_tex(original)
        for m in NUMBER_RE.finditer(text):
            token, start = m.group(), m.start()
            before = text[start - 1] if start else " "
            before2 = text[start - 2] if start > 1 else " "
            if (
                before.isalnum()
                or before == "_"
                or (before in "-./_" and (before2.isalnum() or before2 == "_"))
            ):
                continue  # định danh: RQ1, C6, Top-1, e1/fused.json, v1.0, test-…-s3001-20261202t…
            if YEAR_RE.fullmatch(token):
                continue
            if any(e.get("text") == token and e.get("file", rel) == rel for e in allow):
                continue
            line = original.count("\n", 0, start) + 1
            col = start - (original.rfind("\n", 0, start) + 1) + 1
            errors.append(
                f"{rel}:{line}:{col}: số gõ tay {token!r}; dùng macro của numbers.tex"
                f" hoặc thêm vào {ALLOWLIST} kèm lý do"
            )
    return errors


# ---------------------------------------------------------------- BibTeX


@dataclass
class BibEntry:
    type: str
    key: str
    fields: dict[str, str]
    line: int


# Trường bắt buộc theo loại mục của BibTeX chuẩn (btxdoc); `a|b` là một trong hai.
REQUIRED: dict[str, tuple[str, ...]] = {
    "article": ("author", "title", "journal", "year"),
    "book": ("author|editor", "title", "publisher", "year"),
    "booklet": ("title",),
    "inbook": ("author|editor", "title", "chapter|pages", "publisher", "year"),
    "incollection": ("author", "title", "booktitle", "publisher", "year"),
    "inproceedings": ("author", "title", "booktitle", "year"),
    "conference": ("author", "title", "booktitle", "year"),
    "manual": ("title",),
    "mastersthesis": ("author", "title", "school", "year"),
    "phdthesis": ("author", "title", "school", "year"),
    "misc": (),
    "proceedings": ("title", "year"),
    "techreport": ("author", "title", "institution", "year"),
    "unpublished": ("author", "title", "note"),
}
MONTHS = {"jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"}
VERBATIM_FIELDS = {"url", "doi", "eprint", "file"}


class BibError(Exception):
    def __init__(self, pos: int, message: str) -> None:
        super().__init__(message)
        self.pos = pos


class BibParser:
    """Parser BibTeX tối thiểu: `@type{key, field = value, …}` với value là `{…}`, `"…"`, số hoặc
    tên `@string`, nối bằng `#`. Văn bản ngoài mục là comment (như BibTeX)."""

    def __init__(self, text: str) -> None:
        self.text, self.i = text, 0
        self.strings: dict[str, str] = {m: m for m in MONTHS}

    def line(self, pos: int) -> int:
        return self.text.count("\n", 0, pos) + 1

    def ws(self) -> None:
        while self.i < len(self.text) and self.text[self.i].isspace():
            self.i += 1

    def expect(self, chars: str) -> str:
        self.ws()
        if self.i >= len(self.text) or self.text[self.i] not in chars:
            got = self.text[self.i] if self.i < len(self.text) else "hết file"
            raise BibError(self.i, f"cần một trong {chars!r}, gặp {got!r}")
        self.i += 1
        return self.text[self.i - 1]

    def name(self, what: str) -> str:
        self.ws()
        m = re.compile(r"[A-Za-z][\w:.+/-]*").match(self.text, self.i)
        if not m:
            raise BibError(self.i, f"thiếu {what}")
        self.i = m.end()
        return m.group()

    def braced(self) -> str:
        start = self.i
        end = group_end(self.text, self.i, "{", "}")
        if end < 0 or re.search(r"\n\s*@", self.text[start:end]):
            raise BibError(start, "ngoặc `{` không đóng (giá trị chạy sang mục kế tiếp)")
        self.i = end
        return self.text[start + 1 : end - 1]

    def quoted(self) -> str:
        start, depth = self.i, 0
        self.i += 1
        while self.i < len(self.text):
            ch = self.text[self.i]
            if ch == "\\":
                self.i += 2
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth < 0:
                    raise BibError(self.i, "`}` thừa trong giá trị trong ngoặc kép")
            elif ch == '"' and depth == 0:
                self.i += 1
                if re.search(r"\n\s*@", self.text[start : self.i]):
                    break
                return self.text[start + 1 : self.i - 1]
            self.i += 1
        raise BibError(
            start, 'ngoặc kép `"` hoặc `{` bên trong không đóng (giá trị chạy sang mục kế tiếp)'
        )

    def value(self) -> str:
        parts = []
        while True:
            self.ws()
            ch = self.text[self.i] if self.i < len(self.text) else ""
            if ch == "{":
                parts.append(self.braced())
            elif ch == '"':
                parts.append(self.quoted())
            elif ch.isdigit():
                m = re.compile(r"\d+").match(self.text, self.i)
                assert m
                parts.append(m.group())
                self.i = m.end()
            else:
                pos = self.i
                ref = self.name("giá trị").lower()
                if ref not in self.strings:
                    raise BibError(pos, f"tên {ref!r} chưa khai báo bằng @string")
                parts.append(self.strings[ref])
            self.ws()
            if self.i < len(self.text) and self.text[self.i] == "#":
                self.i += 1
                continue
            return "".join(parts)

    def after_value(self, closer: str) -> str:
        try:
            return self.expect("," + closer)
        except BibError as error:
            raise BibError(
                error.pos, f"{error}; mục chưa đóng, thường do ngoặc `{{` không cân trong mục"
            ) from error

    def entries(self) -> tuple[list[BibEntry], list[str]]:
        out: list[BibEntry] = []
        errors: list[str] = []
        while (at := self.text.find("@", self.i)) >= 0:
            self.i = at + 1
            try:
                kind = self.name("loại mục").lower()
                if kind == "comment":
                    self.ws()
                    if self.i < len(self.text) and self.text[self.i] == "{":
                        self.braced()
                    continue
                opener = self.expect("{(")
                closer = "}" if opener == "{" else ")"
                if kind == "preamble":
                    self.value()
                    self.expect(closer)
                    continue
                if kind == "string":
                    ref = self.name("tên @string").lower()
                    self.expect("=")
                    self.strings[ref] = self.value()
                    self.expect(closer)
                    continue
                self.ws()
                m = re.compile(r"[^,\s{}()\"#%'=]+").match(self.text, self.i)
                if not m:
                    raise BibError(self.i, "thiếu khóa")
                key, self.i = m.group(), m.end()
                fields: dict[str, str] = {}
                while self.after_value(closer) == ",":
                    self.ws()
                    if self.i < len(self.text) and self.text[self.i] == closer:
                        self.i += 1
                        break
                    field_pos = self.i
                    field = self.name("tên trường").lower()
                    self.expect("=")
                    value = self.value()
                    if field in fields:
                        errors.append(f"{BIB}:{self.line(field_pos)}: {key}: trường {field} lặp")
                    fields[field] = value
                out.append(BibEntry(kind, key, fields, self.line(at)))
            except BibError as error:
                errors.append(
                    f"{BIB}:{self.line(error.pos)}: {error} (mục bắt đầu ở dòng {self.line(at)})"
                )
                # Bỏ qua tới mục kế tiếp ở đầu dòng để báo được lỗi sau đó.
                nxt = re.compile(r"^@", re.M).search(self.text, error.pos + 1)
                self.i = nxt.start() if nxt else len(self.text)
        return out, errors


def check_bib(root: Path) -> tuple[list[BibEntry], list[str]]:
    text = (root / BIB).read_text("utf-8")
    entries, errors = BibParser(text).entries()
    seen: dict[str, BibEntry] = {}
    for e in entries:
        where = f"{BIB}:{e.line}: {e.key}"
        if (other := seen.get(e.key.lower())) is not None:
            errors.append(f"{where}: khóa trùng với dòng {other.line}")
        seen.setdefault(e.key.lower(), e)
        if e.type not in REQUIRED:
            errors.append(f"{where}: loại mục @{e.type} không thuộc BibTeX chuẩn")
            continue
        for need in (*REQUIRED[e.type], "title"):
            if not any(e.fields.get(f, "").strip() for f in need.split("|")):
                errors.append(f"{where}: @{e.type} thiếu trường {need.replace('|', ' hoặc ')}")
        for field, value in e.fields.items():
            if field not in VERBATIM_FIELDS and re.search(r"(?<!\\)[&%#]", value):
                errors.append(f"{where}: trường {field} có & % # chưa escape")
    return entries, errors


def check_references(root: Path, entries: list[BibEntry]) -> list[str]:
    """Phủ khóa literature-matrix và khóa đề cương trích (luật của task-05)."""
    bib = (root / BIB).read_text("utf-8")
    keys = {e.key for e in entries}
    errors = []
    mapped: set[str] = set()
    for comment in re.findall(r"^% literature-matrix: (.*)$", bib, re.M):
        mapped |= {x.strip() for x in comment.split(",")}
    matrix_keys = set(re.findall(r"\*\*(L-[A-Za-z0-9-]+)\*\*", (root / MATRIX).read_text("utf-8")))
    matrix_keys |= {f"L{i}" for i in range(1, 13)}
    errors += [f"{BIB}: thiếu khóa literature-matrix {k}" for k in sorted(matrix_keys - mapped)]
    outline = (root / OUTLINE).read_text("utf-8")
    ch1, _ = section(outline, "### Chương 1.", "### Chương 2.")
    cited = set(re.findall(r"`([a-z]+[0-9]{4}[a-z]+|[a-z]+)`", ch1))
    for group in re.findall(r"Trích ((?:`[a-z0-9]+`(?:, )?)+)", outline):
        cited |= set(re.findall(r"[a-z0-9]+", group))
    pattern = (
        r"[a-z]+[0-9]{4}[a-z]+|opentelemetry|prometheus|grafana\w*|k6|toxiproxy|rabbitmq"
        r"|postgresql|dockercompose|rcaeval"
    )
    unknown = sorted(k for k in cited if re.fullmatch(pattern, k) and k not in keys)
    errors += [f"{OUTLINE}: trích khóa {k} không có trong {BIB}" for k in unknown]
    unverified = [e.key for e in entries if e.fields.get("note", "").startswith("chưa kiểm")]
    print(
        f"bib: {len(entries)} mục, phủ {len(mapped & matrix_keys)}/{len(matrix_keys)}"
        " khóa literature-matrix, "
        f"note bắt đầu bằng `chưa kiểm` {len(unverified)}: {', '.join(unverified)}"
    )
    return errors


# ---------------------------------------------------------------- danh mục bảng và hình


def check_catalog(root: Path) -> list[str]:
    files = set(json.loads(latest_manifest(root).read_text("utf-8"))["files"])
    sec, first = section((root / OUTLINE).read_text("utf-8"), "### 4.1", "### 4.2")
    errors = []
    count = 0
    for offset, line in enumerate(sec.splitlines()):
        if not re.match(r"^\| [TH]-", line):
            continue
        m = re.match(r"^\| [TH]-[^|]+\| `([^`]+)`", line)
        if not m:
            errors.append(
                f"{OUTLINE}:{first + offset}: dòng danh mục thiếu đường dẫn trong backtick"
            )
            continue
        count += 1
        if PACK + m.group(1) not in files:
            errors.append(
                f"{OUTLINE}:{first + offset}: {m.group(1)} không có trong manifest của gói"
            )
    print(f"danh mục: {count} đường dẫn")
    return errors


# ---------------------------------------------------------------- lệnh


def check(root: Path) -> list[str]:
    errors = check_numbers(root)
    print(f"macro: {len(parse_rows(root)[0])} dòng ở đề cương mục 5, so với {NUMBERS}")
    errors += check_manifest(root)
    errors += scan_tex(root)
    entries, bib_errors = check_bib(root)
    errors += bib_errors
    errors += check_references(root, entries)
    errors += check_catalog(root)
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("build", "check"))
    parser.add_argument(
        "--root", type=Path, default=REPO, help="gốc repo (chỉ đổi khi test trên bản chép tạm)"
    )
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if args.command == "build":
        content, errors = build_numbers(root)
        if not errors:
            (root / NUMBERS).parent.mkdir(parents=True, exist_ok=True)
            (root / NUMBERS).write_text(content, "utf-8")
            count = sum(line.startswith("\\newcommand") for line in content.splitlines())
            print(f"đã ghi {NUMBERS}: {count} macro")
    else:
        errors = check(root)
    for error in errors:
        print("LỖI:", error)
    print("đạt" if not errors else f"{len(errors)} lỗi")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
