"""Bảng LaTeX và hình sinh từ gói `final-results-v1` (task-01 tuần 23).

Module này do `thesis_sources.py` nạp; không chạy riêng. Phần bảng chỉ dùng thư viện chuẩn. Phần
đổi hình gọi `rsvg-convert` (gói `librsvg2-bin`), chỉ cần khi chạy `thesis_sources.py figures`;
`check` không cần công cụ này.

Bảng: mỗi file Markdown trong danh mục (đề cương mục 4.1) gồm một hoặc nhiều khối
`<!-- loại:tên --> … <!-- /loại:tên -->` (không có marker thì cả file là một khối). Mỗi khối có
đúng một dòng tiêu đề `**…**`, một bảng `| … |` và các dòng ghi chú `- …`. Dòng khác thì lỗi, không
đoán. Mỗi khối thành một file `generated/tables/<tên>.tex` (môi trường `longtblr` của
`tabularray`): tiêu đề thành caption, ghi chú thành danh sách dưới bảng. Không đổi chữ hay số
nào trong ô; chỉ đổi cú pháp Markdown sang LaTeX.

Hình: mỗi SVG trong danh mục đổi sang PDF (báo cáo) và PNG (slide) bằng `rsvg-convert`, với
`SOURCE_DATE_EPOCH=0` để cùng máy cho ra cùng byte. `generated/figures/figures.json` ghi sha256
của SVG nguồn và của file ra; `check` so các sha256 đó với gói và với file đã commit.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import unicodedata
from dataclasses import dataclass
from pathlib import Path

GENERATED = "docs/thesis/generated"
TABLES_DIR = GENERATED + "/tables"
FIGURES_DIR = GENERATED + "/figures"
FIGURES_RECORD = FIGURES_DIR + "/figures.json"
CATALOG_TEX = GENERATED + "/pack-catalog.tex"
PNG_DPI = 192
HEADER = "% Sinh tự động bởi docs/thesis/tools/thesis_sources.py build. Không sửa tay."


class AssetError(ValueError):
    """Lỗi định dạng của bảng hay hình trong gói: dừng, không đoán."""


@dataclass(frozen=True)
class CatalogEntry:
    """Một dòng ở đề cương mục 4.1."""

    code: str  # T-e2-main, H-e1-delay
    path: str  # tương đối với thư mục gói
    line: int

    @property
    def name(self) -> str:
        return self.code[2:]


@dataclass(frozen=True)
class Block:
    marker: str | None  # `table:e2-main`, `c3-table:engine-full`; None khi file không có marker
    title: str
    header: list[str]
    rows: list[list[str]]
    notes: list[str]


# ---------------------------------------------------------------- đọc Markdown

MARKER_RE = re.compile(r"<!-- ([\w-]+):([\w-]+) -->\n(.*?)\n<!-- /\1:\2 -->", re.S)
SEPARATOR_RE = re.compile(r"^\|(?: *:?-{3,}:? *\|)+$")


def split_cells(line: str) -> list[str]:
    r"""`| a | b \| c |` → ["a", "b | c"]. `\|` là `|` trong ô (kể cả trong `code`)."""
    if not (line.startswith("|") and line.endswith("|")):
        raise AssetError(f"dòng bảng phải mở và đóng bằng `|`: {line!r}")
    cells = re.split(r"(?<!\\)\|", line[1:-1])
    return [c.strip().replace("\\|", "|") for c in cells]


def parse_block(text: str, marker: str | None, where: str) -> Block:
    """Đúng thứ tự: một dòng tiêu đề, một bảng (các dòng `|` liền nhau), rồi ghi chú. Dòng trống
    chỉ được nằm giữa các phần, không nằm trong bảng."""
    titles, table, notes = [], [], []
    stage = "title"  # title → table → notes
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line:
            if stage == "table" and table:
                stage = "after-table"
            continue
        if line.startswith("**") and line.endswith("**") and len(line) > 4:
            if stage != "title" or titles:
                raise AssetError(f"{where}: dòng tiêu đề thứ hai hoặc nằm sau bảng: {line!r}")
            titles.append(line[2:-2])
        elif line.startswith("|"):
            if stage == "title":
                stage = "table"
            if stage != "table":
                raise AssetError(f"{where}: bảng thứ hai hoặc bảng bị dòng trống cắt: {line!r}")
            table.append(line)
        elif line.startswith("- "):
            if not table:
                raise AssetError(f"{where}: ghi chú nằm trước bảng: {line!r}")
            stage = "notes"
            notes.append(line[2:])
        elif line.startswith("  ") and stage == "notes":
            notes[-1] += " " + line.strip()
        else:
            raise AssetError(f"{where}: dòng không thuộc tiêu đề, bảng hay ghi chú: {line!r}")
    if len(titles) != 1:
        raise AssetError(f"{where}: cần đúng một dòng tiêu đề `**…**`, có {len(titles)}")
    if len(table) < 3 or not SEPARATOR_RE.match(table[1]):
        raise AssetError(f"{where}: bảng cần dòng đầu, dòng `| --- |` và ít nhất một dòng số liệu")
    header = split_cells(table[0])
    if len(split_cells(table[1])) != len(header):
        raise AssetError(f"{where}: dòng `| --- |` khác số cột của dòng đầu")
    rows = []
    for i, line in enumerate(table[2:], start=1):
        if SEPARATOR_RE.match(line):
            raise AssetError(f"{where}: dòng {i} là dòng `| --- |` thứ hai (hai bảng dính nhau?)")
        row = split_cells(line)
        if len(row) != len(header):
            raise AssetError(f"{where}: dòng {i} có {len(row)} ô, dòng đầu có {len(header)}")
        rows.append(row)
    return Block(marker, titles[0], header, rows, notes)


def parse_tables(text: str, where: str) -> list[Block]:
    """Các khối của một file. Có marker thì ngoài marker chỉ được là dòng trống."""
    found = list(MARKER_RE.finditer(text))
    if not found:
        return [parse_block(text, None, where)]
    rest = MARKER_RE.sub("", text)
    if rest.strip():
        raise AssetError(f"{where}: có chữ ngoài các khối marker: {rest.strip()[:60]!r}")
    return [
        parse_block(
            m.group(3), f"{m.group(1)}:{m.group(2)}", f"{where} ({m.group(1)}:{m.group(2)})"
        )
        for m in found
    ]


def block_name(entry: CatalogEntry, block: Block, count: int) -> str:
    """Tên file và nhãn: mã danh mục bỏ `T-`; file nhiều khối thêm tên trong marker."""
    if count == 1:
        return entry.name
    assert block.marker is not None  # parse_tables: file nhiều khối thì mọi khối có marker
    return f"{entry.name}-{block.marker.split(':', 1)[1]}"


# ---------------------------------------------------------------- Markdown sang LaTeX

ESCAPES = {
    "\\": r"\textbackslash{}",
    "{": r"\{",
    "}": r"\}",
    "$": r"\$",
    "&": r"\&",
    "#": r"\#",
    "%": r"\%",
    "_": r"\_\allowbreak{}",  # tên trường dài như action_mix_jsd ngắt được sau `_`
    "^": r"\textasciicircum{}",
    "~": r"\textasciitilde{}",
    "<": r"\textless{}",
    ">": r"\textgreater{}",
    "|": r"\textbar{}",
    # Dấu nháy ASCII: in thẳng thì ligature TeX của phông (fontspec mặc định) đổi thành nháy cong.
    '"': r"\textquotedbl{}",
    "'": r"\textquotesingle{}",
}
# Ký hiệu có thể thiếu trong phông chữ của mẫu: in bằng math hoặc pifont.
SYMBOLS = {
    "−": r"\ensuremath{-}",
    "→": r"\ensuremath{\rightarrow}",
    "←": r"\ensuremath{\leftarrow}",
    "↔": r"\ensuremath{\leftrightarrow}",
    "✓": r"\ensuremath{\checkmark}",
    "✗": r"\ding{55}",
    "Δ": r"\ensuremath{\Delta}",
    "≥": r"\ensuremath{\geq}",
    "≤": r"\ensuremath{\leq}",
    "≈": r"\ensuremath{\approx}",
    "×": r"\ensuremath{\times}",
    "·": r"\ensuremath{\cdot}",
    "σ": r"\ensuremath{\sigma}",
}
# Ký tự in thẳng: dấu câu Unicode phổ biến có trong mọi phông văn bản.
PLAIN = set("–—…“”‘’")
BREAK_AFTER = set("./-|@:=,")  # trong `code`; `_` đã có chỗ ngắt ở ESCAPES
# Hai ký tự liền nhau mà ligature TeX ghép thành ký tự khác (`--` thành gạch dài, `,,` thành „):
# chèn `{}` giữa để in đúng như nguồn.
LIGATURE_PAIRS = {"--", ",,", "!`", "?`", "``"}


def escape_char(ch: str) -> str:
    if ch in ESCAPES:
        return ESCAPES[ch]
    if ch in SYMBOLS:
        return SYMBOLS[ch]
    if ch.isascii() or ch in PLAIN or unicodedata.category(ch).startswith(("L", "M")):
        return ch
    raise AssetError(f"ký tự {ch!r} (U+{ord(ch):04X}) chưa có cách in; thêm vào SYMBOLS")


def escape(text: str) -> str:
    """Chữ thường: escape từng ký tự, chặn ligature TeX, cho ngắt dòng sau `/` đứng trước chữ cái
    (đường dẫn như `compare/e3-remaining/<điều kiện>.json`; phân số `0/3` không ngắt)."""
    out = []
    for i, ch in enumerate(text):
        if i and text[i - 1] + ch in LIGATURE_PAIRS:
            out.append("{}")
        out.append(escape_char(ch))
        if ch == "/" and i + 1 < len(text) and text[i + 1].isalpha():
            out.append(r"\allowbreak{}")
    return "".join(out)


def code(text: str) -> str:
    """`code` → \\texttt{…} có chỗ ngắt dòng sau `.`, `_`, `-`, `/`, `|`, `@`, `:`, `=`, `,`."""
    out = []
    for i, ch in enumerate(text):
        if i and text[i - 1] + ch in LIGATURE_PAIRS:
            out.append("{}")
        out.append(escape_char(ch) + (r"\allowbreak{}" if ch in BREAK_AFTER else ""))
    return r"\texttt{" + "".join(out) + "}"


INLINE_RE = re.compile(r"`([^`]*)`|\*\*(.+?)\*\*")


def inline(text: str) -> str:
    """Ô hay câu Markdown: `code`, **đậm**, còn lại là chữ thường."""
    out, pos = [], 0
    for m in INLINE_RE.finditer(text):
        out.append(escape(text[pos : m.start()]))
        if m.group(1) is not None:
            out.append(code(m.group(1)))
        else:
            out.append(r"\textbf{" + inline(m.group(2)) + "}")
        pos = m.end()
    out.append(escape(text[pos:]))
    if "`" in text[pos:]:
        raise AssetError(f"dấu ` không đóng: {text!r}")
    return "".join(out)


def visible(text: str) -> str:
    return re.sub(r"`|\*\*", "", text)


def is_numeric(cell: str) -> bool:
    """Ô chỉ có số, khoảng tin cậy, mũi tên, phân số; không có chữ cái."""
    text = visible(cell)
    return any(ch.isdigit() for ch in text) and not any(ch.isalpha() for ch in text)


def words(text: str) -> list[str]:
    """Tách theo khoảng trắng, không cắt trong `code` hay **đậm**."""
    out, current, in_code, in_bold = [], "", False, False
    for i, ch in enumerate(text):
        if ch == "`" and not in_bold:
            in_code = not in_code
        if ch == "*" and text[i : i + 2] == "**" and not in_code and not current.endswith("*"):
            in_bold = not in_bold
        if ch == " " and not in_code and not in_bold:
            if current:
                out.append(current)
            current = ""
        else:
            current += ch
    return [*out, current] if current else out


def pieces(text: str) -> list[tuple[str, str]]:
    """Từ, rồi tách tiếp sau dấu `-` ngoài `code` (TeX ngắt được sau gạch nối): (mảnh, cách nối
    với mảnh trước: " " hoặc "")."""
    out: list[tuple[str, str]] = []
    for word in words(text):
        protected = "`" in word or "**" in word
        parts = [word] if protected else re.split(r"(?<=[^-\s]-)(?=[^-])", word)
        out += [(part, " " if i == 0 else "") for i, part in enumerate(parts)]
    return out


def wrap(text: str, width: int) -> list[str]:
    """Ngắt dòng tham lam theo số ký tự nhìn thấy; chỉ ngắt ở khoảng trắng hoặc sau gạch nối."""
    lines: list[str] = []
    for part, sep in pieces(text):
        if lines and len(visible(lines[-1])) + len(sep) + len(visible(part)) <= width:
            lines[-1] += sep + part
        else:
            lines.append(part)
    return lines or [""]


INTERVAL_RE = re.compile(r"(\S.*?) (\[[^\]]*\])")


def body_lines(cell: str, numeric: bool) -> list[str]:
    """Ô số dạng `giá trị [CI]`: in giá trị và khoảng tin cậy trên hai dòng, không cắt giữa số."""
    if numeric and (m := INTERVAL_RE.fullmatch(cell)):
        return [m.group(1), m.group(2)]
    return [cell]


@dataclass(frozen=True)
class Column:
    fixed: bool  # True: cột Q, rộng theo nội dung; False: cột X, chia phần bề rộng còn lại
    align: str
    width: int  # số ký tự: cột Q là dòng dài nhất; cột X là hệ số tương đối
    min_width: int  # số ký tự tối thiểu (từ dài nhất), để ước tính bảng có vừa trang không


FIXED_MAX = 10  # cột chữ có ô dài hơn chừng này ký tự thì cho xuống dòng (cột X)
# Ước tính bề rộng: ký tự ≈ 0,45 em (trung bình chữ và số của phông có chân); hai bên mỗi
# cột 4pt. Vùng chữ của template.tex trung tính: dọc 15,5 cm ≈ 441pt, ngang 23,7 cm ≈ 672pt.
# SIZES là cỡ chữ (pt) của \small, \footnotesize, \scriptsize khi chữ thân 13pt. Chỉ để chọn
# cỡ chữ và chiều trang; LaTeX vẫn tự dàn bảng.
SIZES = ((r"\small", 12.0), (r"\footnotesize", 11.0), (r"\scriptsize", 9.0))
PORTRAIT_PT, LANDSCAPE_PT, COLSEP_PT = 441.0, 672.0, 8.0


def columns(block: Block) -> list[Column]:
    out = []
    for j, head in enumerate(block.header):
        cells = [row[j] for row in block.rows]
        blank = {"", "—", "-"}
        numeric = any(is_numeric(c) for c in cells) and all(
            is_numeric(c) or visible(c).strip() in blank for c in cells
        )
        lines = [line for c in cells for line in body_lines(c, numeric)]
        longest = max((len(visible(line)) for line in lines), default=1)
        longest_word = max(
            (len(visible(w)) for text in [head, *lines] for w, _ in pieces(text)), default=1
        )
        head_word = max((len(visible(w)) for w, _ in pieces(head)), default=1)
        # Tiêu đề có một mảnh dài hơn hẳn ô (thường là `code`, không ngắt được trong cột Q):
        # cho cột xuống dòng như cột X để tiêu đề không kéo rộng cả cột.
        long_head = head_word > 12 and head_word > 1.5 * max(longest, 3)
        if (numeric or longest <= FIXED_MAX) and not long_head:
            width = max(longest, longest_word, 3)
            out.append(Column(True, "r" if numeric else "l", width, width))
        elif long_head:
            out.append(Column(False, "r" if numeric else "l", max(longest, 8), max(longest, 8)))
        else:
            out.append(Column(False, "l", min(longest, 60), max(longest_word, 8)))
    return out


def layout(cols: list[Column]) -> tuple[str, bool]:
    """Cỡ chữ và có in ngang trang không: cỡ lớn nhất mà bảng ước tính vừa trang dọc, rồi mới
    tới trang ngang."""
    start = 0 if len(cols) <= 5 else 1 if len(cols) <= 8 else 2
    for landscape, available in ((False, PORTRAIT_PT), (True, LANDSCAPE_PT)):
        for size, points in SIZES[start:]:
            need = sum(c.min_width * 0.45 * points + COLSEP_PT for c in cols)
            if need <= available:
                return size, landscape
    return SIZES[-1][0], True


def column_spec(cols: list[Column]) -> str:
    # Hệ số cột X: không dưới từ dài nhất (để từ không tràn sang cột bên), tăng theo độ dài ô.
    flex = [max(c.min_width, c.width / 2.5) for c in cols if not c.fixed]
    mean = sum(flex) / len(flex) if flex else 1
    out, k = [], 0
    for c in cols:
        if c.fixed:
            out.append(f"Q[{c.align}]")
        else:
            out.append(f"X[{flex[k] / mean:.2f},{c.align}]")
            k += 1
    return " ".join(out)


def cell(lines: list[str]) -> str:
    if len(lines) == 1:
        return inline(lines[0])
    # `{}` sau `\\`: dòng sau bắt đầu bằng `[` (khoảng tin cậy) không bị đọc thành `\\[độ dài]`.
    return "{" + r"\\{}".join(inline(line) for line in lines) + "}"


def table_tex(name: str, block: Block, source: str, sha: str) -> str:
    where = f", bảng `{block.marker}`" if block.marker else ""
    cols = columns(block)
    size, landscape = layout(cols)
    head = [
        cell(wrap(h, c.width)) if c.fixed else inline(h)
        for h, c in zip(block.header, cols, strict=True)
    ]
    lines = [
        HEADER,
        f"% Nguồn: {source} (sha256 {sha}){where}.",
        "% Chỉ đổi cú pháp Markdown sang LaTeX; chữ và số trong ô giữ nguyên.",
    ]
    if landscape:
        lines.append(r"\begin{landscape}")
    lines += [
        r"\begin{PackTable}{" + size + "}",
        r"\begin{longtblr}[",
        "  caption = {" + inline(block.title) + "},",
        "  label = {tab:" + name + "},",
        "]{",
        "  colspec = {" + column_spec(cols) + "},",
        "  colsep = 4pt,",
        "  rowhead = 1,",
        r"  row{1} = {font=\bfseries},",
        "  hline{1,Z} = {0.08em},",
        "  hline{2} = {0.05em},",
        "}",
        " & ".join(head) + r" \\",
    ]
    for row in block.rows:
        rendered = [cell(body_lines(c, col.align == "r")) for c, col in zip(row, cols, strict=True)]
        lines.append(" & ".join(rendered) + r" \\")
    lines.append(r"\end{longtblr}")
    if block.notes:
        lines.append(r"\begin{PackTableNotes}")
        lines += [r"  \item " + inline(n) for n in block.notes]
        lines.append(r"\end{PackTableNotes}")
    lines.append(r"\end{PackTable}")
    if landscape:
        lines.append(r"\end{landscape}")
    return "\n".join(lines) + "\n"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_tables(
    root: Path, pack: str, entries: list[CatalogEntry], pack_files: set[str]
) -> tuple[dict[str, str], list[str]]:
    """Nội dung mọi file `.tex` sinh từ bảng (đường dẫn tương đối gốc repo → nội dung), cùng
    `pack-catalog.tex` liệt kê mọi bảng và hình để xem trước."""
    out: dict[str, str] = {}
    errors: list[str] = []
    catalog = [
        HEADER,
        "% Danh mục để xem trước mọi bảng và hình sinh từ gói (catalog.tex); không thuộc báo cáo.",
    ]
    for entry in entries:
        rel = pack + entry.path
        if entry.code.startswith("H-"):
            catalog += [
                r"\PackCatalogFigure{" + entry.code + "}{" + entry.name + "}{" + code(rel) + "}",
            ]
            continue
        if rel not in pack_files:
            errors.append(f"{rel}: không có trong manifest của gói")
            continue
        try:
            blocks = parse_tables((root / rel).read_text("utf-8"), rel)
            for block in blocks:
                name = block_name(entry, block, len(blocks))
                target = f"{TABLES_DIR}/{name}.tex"
                if target in out:
                    raise AssetError(f"{rel}: tên bảng trùng {name}")
                out[target] = table_tex(name, block, rel, sha256(root / rel))
                catalog.append(r"\PackCatalogTable{" + entry.code + "}{" + name + "}")
        except (AssetError, OSError) as error:
            errors.append(str(error))
    out[CATALOG_TEX] = "\n".join(catalog) + "\n"
    return out, errors


def check_tables(
    root: Path, pack: str, entries: list[CatalogEntry], pack_files: set[str]
) -> list[str]:
    """Bảng đã commit trùng từng dòng với bảng sinh lại; không thiếu, không thừa file."""
    fresh, errors = build_tables(root, pack, entries, pack_files)
    if errors:
        return errors
    on_disk = {p.relative_to(root).as_posix() for p in (root / TABLES_DIR).glob("*") if p.is_file()}
    if (root / CATALOG_TEX).exists():
        on_disk.add(CATALOG_TEX)
    for rel in sorted(on_disk - set(fresh)):
        errors.append(f"{rel}: không do `build` sinh ra; xóa hoặc chạy `build`")
    for rel in sorted(set(fresh) - on_disk):
        errors.append(f"{rel}: chưa có file, chạy `build`")
    for rel in sorted(set(fresh) & on_disk):
        old = (root / rel).read_text("utf-8").splitlines()
        new = fresh[rel].splitlines()
        for i in range(max(len(old), len(new))):
            a = old[i] if i < len(old) else "<hết file>"
            b = new[i] if i < len(new) else "<hết file>"
            if a != b:
                errors.append(f"{rel}:{i + 1}: file có {a[:80]!r}, sinh lại từ gói ra {b[:80]!r}")
                break
    return errors


def write_files(root: Path, files: dict[str, str]) -> None:
    """Ghi bảng sinh ra; xóa mọi file khác trong `generated/tables/` (chỉ chứa file sinh)."""
    tables = root / TABLES_DIR
    tables.mkdir(parents=True, exist_ok=True)
    for old in tables.iterdir():
        if old.is_file() and old.relative_to(root).as_posix() not in files:
            old.unlink()
    for rel, content in files.items():
        (root / rel).write_text(content, "utf-8")


# ---------------------------------------------------------------- hình


def tool_info() -> dict[str, str]:
    """Phiên bản `rsvg-convert` và phông `sans-serif` mà fontconfig chọn (SVG của gói dùng
    `font-family="sans-serif"`); hai thứ này quyết định byte của file ra."""
    if shutil.which("rsvg-convert") is None:
        raise AssetError("không có rsvg-convert (cài gói librsvg2-bin)")
    version = subprocess.run(
        ["rsvg-convert", "--version"], capture_output=True, text=True, check=True
    ).stdout.strip()
    font = ""
    if shutil.which("fc-match"):
        font = subprocess.run(
            ["fc-match", "sans-serif"], capture_output=True, text=True, check=False
        ).stdout.strip()
    return {"tool": version, "font_sans_serif": font}


def convert(svg: Path, target: Path, kind: str) -> None:
    args = ["rsvg-convert", "-f", kind, "-o", str(target)]
    if kind == "png":
        args += ["-d", str(PNG_DPI), "-p", str(PNG_DPI)]
    env = {**os.environ, "SOURCE_DATE_EPOCH": "0"}
    try:
        subprocess.run([*args, str(svg)], check=True, env=env, capture_output=True, text=True)
    except subprocess.CalledProcessError as error:
        raise AssetError(
            f"rsvg-convert lỗi ({error.returncode}) với {svg.name}: {error.stderr.strip()}"
        ) from error


def build_figures(root: Path, pack: str, entries: list[CatalogEntry]) -> dict[str, object]:
    """Đổi mọi SVG của danh mục sang PDF và PNG, ghi `figures.json`. Ghi vào thư mục tạm rồi
    mới thay thư mục `generated/figures/`, để lỗi giữa chừng không để lại bộ hình lẫn lộn."""
    info = tool_info()
    record: dict[str, object] = {
        "note": "Sinh tự động bởi docs/thesis/tools/thesis_sources.py figures. Không sửa tay.",
        **info,
        "source_date_epoch": 0,
        "png_dpi": PNG_DPI,
        "figures": {},
    }
    figures: dict[str, dict[str, str]] = {}
    target = root / FIGURES_DIR
    target.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=".figures-", dir=target.parent))
    try:
        for entry in entries:
            if not entry.code.startswith("H-"):
                continue
            svg = root / pack / entry.path
            if svg.suffix != ".svg":
                raise AssetError(f"{entry.code}: hình phải là SVG, không phải {svg.name}")
            item = {"source": pack + entry.path, "source_sha256": sha256(svg)}
            for kind in ("pdf", "png"):
                out = work / f"{entry.name}.{kind}"
                convert(svg, out, kind)
                item[f"{kind}_sha256"] = sha256(out)
            figures[entry.name] = item
        record["figures"] = figures
        (work / "figures.json").write_text(
            json.dumps(record, ensure_ascii=False, indent=1) + "\n", "utf-8"
        )
        work.chmod(0o755)
        if target.exists():
            shutil.rmtree(target)
        work.rename(target)
    finally:
        if work.exists():
            shutil.rmtree(work)
    return record


def check_figures(root: Path, pack: str, entries: list[CatalogEntry]) -> list[str]:
    """Mỗi hình của danh mục có bản ghi; SVG trong gói trùng sha256 đã ghi; PDF, PNG đã commit
    trùng sha256 đã ghi (không sửa tay); thư mục không có file lạ."""
    path = root / FIGURES_RECORD
    wanted = {e.name: e for e in entries if e.code.startswith("H-")}
    if not path.exists():
        return [f"{FIGURES_RECORD}: chưa có, chạy `figures`"] if wanted else []
    try:
        figures = json.loads(path.read_text("utf-8"))["figures"]
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        return [f"{FIGURES_RECORD}: hỏng ({error!r})"]
    errors = []
    for name in sorted(set(figures) - set(wanted)):
        errors.append(f"{FIGURES_RECORD}: hình {name} không có trong danh mục; chạy `figures`")
    expected_files = {"figures.json"}
    for name, entry in sorted(wanted.items()):
        item = figures.get(name)
        if not isinstance(item, dict):
            errors.append(f"{FIGURES_RECORD}: thiếu hình {name}; chạy `figures`")
            continue
        source = pack + entry.path
        if item.get("source") != source:
            errors.append(f"{FIGURES_RECORD}: {name} ghi nguồn {item.get('source')}, cần {source}")
        elif not (root / source).exists():
            errors.append(f"{source}: không có trong gói")
        elif sha256(root / source) != item.get("source_sha256"):
            errors.append(f"{source}: sha256 khác bản ghi; gói đổi thì chạy lại `figures`")
        for kind in ("pdf", "png"):
            out = root / FIGURES_DIR / f"{name}.{kind}"
            expected_files.add(out.name)
            if not out.exists():
                errors.append(f"{FIGURES_DIR}/{out.name}: chưa có, chạy `figures`")
            elif sha256(out) != item.get(f"{kind}_sha256"):
                errors.append(
                    f"{FIGURES_DIR}/{out.name}: sha256 khác bản ghi (sửa tay?); chạy `figures`"
                )
    for extra in sorted(
        p.name for p in (root / FIGURES_DIR).iterdir() if p.name not in expected_files
    ):
        errors.append(f"{FIGURES_DIR}/{extra}: file lạ, không do `figures` sinh ra")
    return errors
