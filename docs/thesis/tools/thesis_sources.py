"""Nguồn số liệu và kiểm nguồn của báo cáo đồ án (task-06 tuần 22, mở rộng ở task-01 tuần 23).

    python3 -I docs/thesis/tools/thesis_sources.py build    # sinh numbers.tex và bảng LaTeX
    python3 -I docs/thesis/tools/thesis_sources.py figures  # đổi hình SVG sang PDF, PNG
    python3 -I docs/thesis/tools/thesis_sources.py check    # thoát 1 nếu có lệch, in vị trí

`build` (chỉ thư viện chuẩn):
- đọc danh sách macro ở mục 5 của đề cương (docs/processed/plan/thesis-outline-v1.md), đi theo
  trường JSON trong file của gói `final-results-v1`, định dạng bằng `report/ftreport/fmt.py` của
  gói (cùng hàm sinh bảng) và ghi một `\\newcommand` cho mỗi số, kèm comment nguồn;
- đổi mọi bảng Markdown của danh mục (đề cương mục 4.1) sang `generated/tables/<tên>.tex`
  (`pack_assets.py`), kèm `generated/pack-catalog.tex` để xem trước.
Có lỗi thì không ghi file nào.

`figures` gọi `rsvg-convert` đổi mọi hình SVG của danh mục sang `generated/figures/<tên>.pdf`
(báo cáo) và `.png` (slide), ghi sha256 vào `generated/figures/figures.json`.

`check` (chỉ đọc, không ghi file, không cần `rsvg-convert`):
1. sinh lại macro trong bộ nhớ và so với `numbers.tex` đã commit;
2. gói khớp manifest: `freeze_results.py check --hashes-only`;
3. quét `.tex` của báo cáo tìm số gõ tay không qua macro (luật và allowlist ở README); file sinh
   (`numbers.tex`, `pack-catalog.tex`, `generated/tables/`) không quét vì đã kiểm bằng sinh lại;
   `tikzpicture` trong `figures/` không quét;
4. `references.bib`: cú pháp (parser riêng, thư viện chuẩn), khóa trùng, trường bắt buộc theo loại
   mục, `& % #` chưa escape;
5. phủ khóa của literature-matrix, khóa đề cương trích có trong bib;
6. danh mục bảng và hình (đề cương mục 4.1) có trong manifest của gói;
7. bảng sinh ra trùng bảng sinh lại từ gói, không thiếu, không thừa file;
8. hình: sha256 của SVG trong gói và của PDF, PNG đã commit trùng `figures.json`.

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
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

REPO = Path(__file__).resolve().parents[3]


def _load_assets() -> ModuleType:
    """`pack_assets.py` cùng thư mục. Nạp theo đường dẫn vì `python3 -I` không thêm thư mục của
    script vào `sys.path`."""
    name = "thesis_pack_assets"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name("pack_assets.py"))
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # dataclass cần module có trong sys.modules
    saved, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = saved
    return module


assets = _load_assets()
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
    i = text.find(start)
    j = text.find(end, i) if i >= 0 else -1
    if i < 0 or j < 0:
        raise ValueError(f"không thấy đoạn từ {start!r} tới {end!r}")
    return text[i:j], text.count("\n", 0, i) + 1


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
    """Manifest có số phiên bản lớn nhất, cùng luật với `freeze_results.latest_manifest`."""
    found = {}
    for path in (root / FREEZE_DIR).glob("final-results-v*.json"):
        number = path.stem.removeprefix("final-results-v")
        if number.isdigit():
            found[int(number)] = path
    if not found:
        raise FileNotFoundError(f"không có manifest final-results-v<n>.json trong {FREEZE_DIR}")
    return found[max(found)]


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
    # Dùng được cả trong văn bản lẫn math mode: `{,}` không thêm khoảng sau dấu phẩy trong math.
    return text.replace(",", "{,}").replace("<", "\\ensuremath{<}").replace("−", "\\ensuremath{-}")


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
        f"% File nguồn tính từ {PACK}. Định dạng: {FMT}; dấu phẩy viết {{,}},",
        "% dấu trừ và < viết \\ensuremath{…} để dùng được cả trong văn bản lẫn math mode.",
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
# (None: mọi nhóm liền nhau). Lệnh định nghĩa macro xử lý riêng: bỏ tên, quét thân.
ALL_GROUPS = (
    "label ref eqref pageref autoref cref Cref nameref",
    "cite citep citet citeauthor citeyear nocite parencite textcite autocite",
    "input include includegraphics includesvg includepdf",
    "usepackage RequirePackage documentclass bibliography bibliographystyle addbibresource",
    "url path nolinkurl",
    "setlength addtolength setcounter addtocounter vspace hspace vskip hskip rule cline cmidrule",
    "linespread fontsize setstretch definecolor",
    "ding",  # mã ký hiệu của pifont (\ding{55})
)
NON_PROSE: dict[str, int | None] = {
    **dict.fromkeys(" ".join(ALL_GROUPS).split(), None),
    "begin": 1,  # tên môi trường; đối số của môi trường bảng, khung ở ENV_ARGS
    "end": 1,
    "href": 1,
    "newenvironment": 1,  # tên môi trường; `[số đối số]` sau đó bị bỏ, thân vẫn quét
    "renewenvironment": 1,
    "scalebox": 1,
    "resizebox": 2,
    "multicolumn": 2,
    "multirow": 2,
    "color": 1,  # đặc tả màu `[RGB]{0,51,102}`; chữ của \textcolor ở nhóm sau vẫn quét
    "textcolor": 1,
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
# Hình vẽ tay: tọa độ, kích thước và nhãn tham số trong `tikzpicture` không phải số liệu kết quả.
# Chỉ bỏ khi quét file trong FIGURES_DIR (luật ở figures/README.md: số kết quả trong hình vẫn phải
# qua macro); `tikzpicture` đặt thẳng trong chương vẫn bị quét.
DRAWING_ENVS = ("tikzpicture",)
FIGURES_DIR = THESIS + "/figures/"
NUMBER_RE = re.compile(r"\d+(?:(?:\{,\}|[.,])\d+)*")
YEAR_RE = re.compile(r"(?:19|20)\d\d")
DEFINE_RE = re.compile(
    r"\\(?:(?:(?:re)?new|provide)command\*?|DeclareRobustCommand\*?"
    r"|(?:New|Renew|Provide|Declare)(?:Expandable)?DocumentCommand|[gex]?def|let)(?![A-Za-z])"
)
# Thân của các lệnh này là hệ số dàn trang của mẫu, không phải số liệu.
LAYOUT_MACROS = {"\\baselinestretch", "\\arraystretch"}
# Độ dài TeX: số dính đơn vị (3cm, 2pt) hay hệ số của một độ dài (0.8\textwidth).
LENGTH_RE = re.compile(
    r"(?:pt|mm|cm|em|ex|in|bp|pc|sp|mu)(?![A-Za-z])"
    r"|\s*\\(?:textwidth|linewidth|columnwidth|textheight|paperwidth|paperheight|baselineskip)"
    r"(?![A-Za-z])"
)


@dataclass(frozen=True)
class Definition:
    name: str
    start: int  # đầu lệnh định nghĩa
    head_end: int  # sau tên và đối số tùy chọn
    body: tuple[int, int] | None  # vị trí thân `{…}` (kể cả ngoặc); `\let` không có thân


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


def definitions(text: str) -> list[Definition]:
    r"""`\newcommand{\X}[1]{thân}`, `\renewcommand\X{…}`, `\def\X#1{…}`, `\let\X=\Y`."""
    out = []
    for m in DEFINE_RE.finditer(text):
        i = m.end()
        name = re.compile(r"\s*\{?\s*(\\[A-Za-z]+|\\.)\s*\}?").match(text, i)
        if not name:
            continue
        i = name.end()
        if m.group().startswith("\\let"):
            out.append(Definition(name.group(1), m.start(), i, None))
            continue
        if "DocumentCommand" in m.group():  # xparse: nhóm sau tên là đặc tả đối số
            spec = re.compile(r"\s*\{").match(text, i)
            end = group_end(text, spec.end() - 1, "{", "}") if spec else -1
            i = end if end > 0 else i
        elif "command" in m.group().lower():
            while (opt := re.compile(r"\s*\[").match(text, i)) is not None:
                end = group_end(text, opt.end() - 1, "[", "]")
                if end < 0:
                    break
                i = end
        else:
            param = re.compile(r"[^{]*").match(text, i)
            i = param.end() if param else i
        head_end = i
        brace = re.compile(r"\s*\{").match(text, i)
        end = group_end(text, brace.end() - 1, "{", "}") if brace else -1
        body = (brace.end() - 1, end) if brace and end > 0 else None
        out.append(Definition(name.group(1), m.start(), head_end, body))
    return out


def strip_verbatim(text: str) -> str:
    r"""Xóa môi trường verbatim, `\verb`, URL của `\url`, `\nolinkurl`, `\href`. Làm trước khi bỏ
    comment, vì `%` trong các đoạn này không mở comment (`\url{…a%20b}`, `\verb|%|`)."""
    for env in VERBATIM_ENVS:
        pattern = re.compile(
            r"\\begin\{" + re.escape(env) + r"\}.*?\\end\{" + re.escape(env) + r"\}", re.S
        )
        while (m := pattern.search(text)) is not None:
            text = blank(text, m.start(), m.end())
    while (m := re.search(r"\\verb\*?([^A-Za-z\s])", text)) is not None:
        close = text.find(m.group(1), m.end())
        text = blank(text, m.start(), close + 1 if close >= 0 else len(text))
    pos = 0
    while (m := re.compile(r"\\(?:url|nolinkurl|href)\s*\{").search(text, pos)) is not None:
        depth, i = 0, m.end() - 1
        while i < len(text):  # trong URL, `\` không escape ngoặc; chỉ đếm `{` `}`
            depth += (text[i] == "{") - (text[i] == "}")
            i += 1
            if depth == 0:
                break
        text = blank(text, m.start(), i)
        pos = m.start() + 1
    return text


def strip_comments(text: str) -> str:
    return re.sub(r"(?<!\\)%[^\n]*", lambda m: " " * len(m.group()), text)


def strip_drawings(text: str) -> str:
    """Xóa môi trường `tikzpicture`. Làm sau khi bỏ comment, để `\\begin{tikzpicture}` trong
    comment không ghép với `\\end{tikzpicture}` thật và xóa mất đoạn văn ở giữa."""
    for env in DRAWING_ENVS:
        pattern = re.compile(
            r"\\begin\{" + re.escape(env) + r"\}.*?\\end\{" + re.escape(env) + r"\}", re.S
        )
        while (m := pattern.search(text)) is not None:
            text = blank(text, m.start(), m.end())
    return text


def strip_tex(text: str) -> str:
    """Xóa (thay bằng khoảng trắng) phần không phải văn bản: preamble trừ thân của lệnh định
    nghĩa macro, đối số của lệnh trong `NON_PROSE`, đối số tùy chọn của `\\`, tên và đối số
    tùy chọn của lệnh định nghĩa macro. `text` đã qua `strip_verbatim` và `strip_comments`."""
    defs = definitions(text)
    if (m := re.search(r"\\begin\{document\}", text)) is not None:
        keep = sorted(
            d.body
            for d in defs
            if d.body and d.body[1] <= m.start() and d.name not in LAYOUT_MACROS
        )
        cursor, out = 0, ""
        for body_start, body_end in keep:
            if body_start < cursor:
                continue  # thân lồng trong thân đã giữ
            out += blank(text[cursor:body_start], 0, body_start - cursor)
            out += text[body_start:body_end]
            cursor = body_end
        text = out + blank(text[cursor : m.end()], 0, m.end() - cursor) + text[m.end() :]
    for d in defs:  # bỏ tên và đối số tùy chọn, giữ thân để quét
        if d.name in LAYOUT_MACROS and d.body:
            text = blank(text, d.start, d.body[1])
        else:
            text = blank(text, d.start, d.body[0] if d.body else d.head_end)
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


@dataclass(frozen=True)
class Allow:
    text: str
    context: str
    reason: str
    file: str | None
    index: int


def load_allowlist(root: Path) -> tuple[list[Allow], list[str]]:
    path = root / ALLOWLIST
    if not path.exists():
        return [], []
    try:
        entries = json.loads(path.read_text("utf-8"))
    except json.JSONDecodeError as error:
        return [], [f"{ALLOWLIST}: JSON lỗi ({error})"]
    if not isinstance(entries, list):
        return [], [f"{ALLOWLIST}: cần danh sách"]
    out, errors = [], []
    for i, e in enumerate(entries):
        keys = {"text", "context", "reason", "file"}
        if (
            not isinstance(e, dict)
            or set(e) - keys
            or not all(isinstance(e.get(k), str) and e[k] for k in ("text", "context", "reason"))
        ):
            errors.append(
                f"{ALLOWLIST}[{i}]: mỗi mục cần `text`, `context` (đoạn chữ quanh số) và"
                " `reason` (lý do); `file` tùy chọn"
            )
            continue
        if not re.search(r"[^\W\d_]", e["context"]):
            errors.append(f"{ALLOWLIST}[{i}]: `context` cần có chữ quanh số, không chỉ số")
            continue
        if e["text"] not in [m.group() for m in NUMBER_RE.finditer(e["context"])]:
            errors.append(f"{ALLOWLIST}[{i}]: `context` phải chứa nguyên số {e['text']!r}")
            continue
        out.append(Allow(e["text"], e["context"], e["reason"], e.get("file"), i))
    return out, errors


def allowed_at(entry: Allow, original: str, start: int, rel: str) -> bool:
    """Số ở `start` nằm đúng chỗ của `text` trong một lần xuất hiện của `context`."""
    if entry.file not in (None, rel):
        return False
    offsets = [m.start() for m in NUMBER_RE.finditer(entry.context) if m.group() == entry.text]
    lo = max(0, start - len(entry.context))
    for occ in re.finditer(re.escape(entry.context), original[lo : start + len(entry.context)]):
        if any(lo + occ.start() + k == start for k in offsets):
            return True
    return False


def is_identifier(text: str, start: int) -> bool:
    r"""Chữ số dính sau chữ cái, chữ số, `_`; sau `-`, `.` mà trước đó là chữ cái, chữ số; sau `/`
    mà trước đó là chữ cái (`16/16` là phân số):
    RQ1, C6, Top-1, e1/fused.json, v1.0, test-…-s3001-20261202t…. Không tính khi chữ cái
    đó là đuôi tên lệnh (`\ETwoFaultRuns/16`, `\EOneDelayCThreeMin-454,5`)."""
    before = text[start - 1] if start else " "
    before2 = text[start - 2] if start > 1 else " "
    if before.isalnum() or before == "_":
        prefix = text[:start]
    elif (before in "-." and (before2.isalnum() or before2 == "_")) or (
        before == "/" and (before2.isalpha() or before2 == "_")
    ):
        prefix = text[: start - 1]
    else:
        return False
    return re.search(r"\\[A-Za-z]+$", prefix) is None


def is_generated(rel: str) -> bool:
    """File `.tex` do `build` sinh: không quét số vì `check` đã so từng dòng với bản sinh lại."""
    return rel in (NUMBERS, assets.CATALOG_TEX) or rel.startswith(assets.TABLES_DIR + "/")


def scan_tex(root: Path, generated: set[str]) -> list[str]:
    allow, errors = load_allowlist(root)
    used: set[int] = set()
    for path in sorted((root / THESIS).rglob("*.tex")):
        rel = path.relative_to(root).as_posix()
        if is_generated(rel):
            continue
        try:
            original = strip_comments(strip_verbatim(path.read_text("utf-8")))
            if rel.startswith(FIGURES_DIR):
                original = strip_drawings(original)
        except (OSError, UnicodeDecodeError) as error:
            errors.append(f"{rel}: không đọc được ({error})")
            continue

        def where(pos: int, src: str = original, name: str = rel) -> str:
            line = src.count("\n", 0, pos) + 1
            return f"{name}:{line}:{pos - (src.rfind(chr(10), 0, pos) + 1) + 1}"

        for d in definitions(original):
            if d.name in generated:
                errors.append(
                    f"{where(d.start)}: định nghĩa lại {d.name} (macro sinh từ gói);"
                    f" sửa đề cương mục 5 rồi chạy `build`"
                )
        text = strip_tex(original)
        for m in NUMBER_RE.finditer(text):
            token, start = m.group(), m.start()
            if is_identifier(text, start) or (
                text[start - 1 : start] == "#" and text[start - 2 : start - 1] != "\\"
            ):
                continue  # `#1` là tham số của macro
            if LENGTH_RE.match(text, m.end()):
                continue
            if YEAR_RE.fullmatch(token) and re.search(r"(?i)năm[\s~]+$", text[:start]):
                continue
            hit = next((e for e in allow if allowed_at(e, original, start, rel)), None)
            if hit is not None:
                used.add(hit.index)
                continue
            errors.append(
                f"{where(start)}: số gõ tay {token!r}; dùng macro của numbers.tex"
                f" hoặc thêm vào {ALLOWLIST} kèm ngữ cảnh và lý do"
            )
    errors += [
        f"{ALLOWLIST}[{e.index}]: không còn khớp chỗ nào ({e.text!r} trong {e.context!r}); xóa mục"
        for e in allow
        if e.index not in used
    ]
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
            # URL trong `\url{…}`, `\href{…}` (ví dụ howpublished của @misc) là verbatim.
            prose = re.sub(r"\\(?:url|nolinkurl|href)\{[^{}]*\}", "", value)
            if field not in VERBATIM_FIELDS and re.search(r"(?<!\\)[&%#]", prose):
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


def parse_catalog(root: Path) -> tuple[list[Any], list[str]]:
    """Dòng `| T-… |` hoặc `| H-… |` ở đề cương mục 4.1: mã và đường dẫn trong gói."""
    sec, first = section((root / OUTLINE).read_text("utf-8"), "### 4.1", "### 4.2")
    entries, errors = [], []
    for offset, line in enumerate(sec.splitlines()):
        if not re.match(r"^\| [TH]-", line):
            continue
        m = re.match(r"^\| ([TH]-[A-Za-z0-9-]+) \| `([^`]+)`", line)
        if not m:
            errors.append(
                f"{OUTLINE}:{first + offset}: dòng danh mục cần mã [TH]-… và đường dẫn"
                " trong backtick"
            )
            continue
        entries.append(assets.CatalogEntry(m.group(1), m.group(2), first + offset))
    codes = [e.code for e in entries]
    errors += [
        f"{OUTLINE}: mã danh mục trùng {c}"
        for c in sorted({c for c in codes if codes.count(c) > 1})
    ]
    return entries, errors


def pack_file_set(root: Path) -> set[str]:
    return set(json.loads(latest_manifest(root).read_text("utf-8"))["files"])


def check_catalog(root: Path) -> list[str]:
    files = pack_file_set(root)
    entries, errors = parse_catalog(root)
    for e in entries:
        if PACK + e.path not in files:
            errors.append(f"{OUTLINE}:{e.line}: {e.path} không có trong manifest của gói")
    print(f"danh mục: {len(entries)} đường dẫn")
    return errors


def build_tables(root: Path) -> tuple[dict[str, str], list[str]]:
    entries, errors = parse_catalog(root)
    if errors:
        return {}, errors
    return assets.build_tables(root, PACK, entries, pack_file_set(root))


def check_tables(root: Path) -> list[str]:
    entries, errors = parse_catalog(root)
    if errors:
        return errors
    tables = [e for e in entries if e.code.startswith("T-")]
    print(f"bảng sinh: {len(tables)} mục danh mục, so với {assets.TABLES_DIR}/")
    return assets.check_tables(root, PACK, entries, pack_file_set(root))


def check_figures(root: Path) -> list[str]:
    entries, errors = parse_catalog(root)
    if errors:
        return errors
    figures = [e for e in entries if e.code.startswith("H-")]
    print(f"hình: {len(figures)} mục danh mục, so với {assets.FIGURES_RECORD}")
    return assets.check_figures(root, PACK, entries)


# ---------------------------------------------------------------- lệnh


Stage = Callable[[], list[str]]


def run_stage(name: str, stage: Stage) -> list[str]:
    """Một bước kiểm; lỗi cấu trúc (file thiếu, tiêu đề đổi, JSON hỏng) thành dòng lỗi có tên
    bước thay vì traceback, và các bước sau vẫn chạy."""
    try:
        return stage()
    except (OSError, ValueError, KeyError, TypeError) as error:
        return [f"{name}: {type(error).__name__}: {error}"]


def check(root: Path) -> list[str]:
    def numbers() -> list[str]:
        print(f"macro: {len(parse_rows(root)[0])} dòng ở đề cương mục 5, so với {NUMBERS}")
        return check_numbers(root)

    def tex() -> list[str]:
        generated = {r.macro for r in parse_rows(root)[0]}
        return scan_tex(root, generated)

    def bib() -> list[str]:
        entries, errors = check_bib(root)
        return errors + check_references(root, entries)

    errors: list[str] = []
    for name, stage in (
        ("macro", numbers),
        ("manifest", lambda: check_manifest(root)),
        ("số gõ tay", tex),
        ("bib", bib),
        ("danh mục", lambda: check_catalog(root)),
        ("bảng sinh", lambda: check_tables(root)),
        ("hình", lambda: check_figures(root)),
    ):
        errors += run_stage(name, stage)
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("build", "figures", "check"))
    parser.add_argument(
        "--root", type=Path, default=REPO, help="gốc repo (chỉ đổi khi test trên bản chép tạm)"
    )
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if args.command == "build":
        try:
            content, errors = build_numbers(root)
            tables, table_errors = build_tables(root)
            errors += table_errors
        except (OSError, ValueError, KeyError, TypeError) as error:
            errors = [f"build: {type(error).__name__}: {error}"]
        if not errors:
            (root / NUMBERS).parent.mkdir(parents=True, exist_ok=True)
            (root / NUMBERS).write_text(content, "utf-8")
            count = sum(line.startswith("\\newcommand") for line in content.splitlines())
            print(f"đã ghi {NUMBERS}: {count} macro")
            assets.write_files(root, tables)
            print(f"đã ghi {len(tables) - 1} bảng vào {assets.TABLES_DIR}/ và {assets.CATALOG_TEX}")
    elif args.command == "figures":
        try:
            entries, errors = parse_catalog(root)
            if not errors:
                record = assets.build_figures(root, PACK, entries)
                print(f"đã ghi {len(record['figures'])} hình (PDF, PNG) vào {assets.FIGURES_DIR}/")
        except (OSError, ValueError) as error:
            errors = [f"figures: {type(error).__name__}: {error}"]
    else:
        errors = check(root)
    for error in errors:
        print("LỖI:", error)
    print("đạt" if not errors else f"{len(errors)} lỗi")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
