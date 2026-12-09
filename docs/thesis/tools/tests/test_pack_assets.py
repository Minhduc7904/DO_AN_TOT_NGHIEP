"""Test của bảng và hình sinh từ gói (`pack_assets.py`, task-01 tuần 23) và các luật quét mới của
`thesis_sources.py` (file sinh, `tikzpicture` trong `figures/`). Chạy như test_thesis_sources.py:

uv run --frozen --project aiops-platform/training \
    python -m pytest -p no:cacheprovider docs/thesis/tools/tests

Fixture `root` (bản chép tạm) nạp qua conftest.py; không ghi vào repo.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from test_thesis_sources import REPO, TOOL, add_line, errors_of, ts

pa = ts.assets
TABLE = pa.TABLES_DIR + "/e2-main.tex"
E2_MAIN = ts.PACK + "report/out/tables/e2-main.md"


# ---------------------------------------------------------------- đọc Markdown


def test_parse_marked_blocks() -> None:
    text = (
        "<!-- c3-table:a -->\n**Bảng A**\n\n| X | Y |\n| --- | --- |\n| 1 | `a\\|b` |\n\n"
        "- Nguồn: a\n  tiếp dòng\n<!-- /c3-table:a -->\n\n"
        "<!-- c3-table:b -->\n**Bảng B**\n\n| X |\n| --- |\n"
        "| 2 |\n<!-- /c3-table:b -->\n"
    )
    blocks = pa.parse_tables(text, "f.md")
    assert [b.marker for b in blocks] == ["c3-table:a", "c3-table:b"]
    assert blocks[0].rows == [["1", "`a|b`"]]
    assert blocks[0].notes == ["Nguồn: a tiếp dòng"]
    assert blocks[1].title == "Bảng B"


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("**T**\n| A | B |\n| --- | --- |\n| 1 |\n", "có 1 ô"),
        ("| A |\n| --- |\n| 1 |\n", "đúng một dòng tiêu đề"),
        ("**T**\n**U**\n| A |\n| --- |\n| 1 |\n", "tiêu đề thứ hai"),
        ("**T**\nchữ lạ\n| A |\n| --- |\n| 1 |\n", "không thuộc tiêu đề"),
        ("**T**\n| A |\n| 1 |\n", "dòng `| --- |`"),
        ("chữ ngoài\n<!-- t:a -->\n**T**\n| A |\n| --- |\n| 1 |\n<!-- /t:a -->\n", "ngoài"),
        ("**T**\n| A |\n| --- |\n| 1 |\n\n| B |\n| --- |\n| 2 |\n", "bảng thứ hai"),
        ("**T**\n| A |\n| --- |\n| 1 |\n| --- |\n| 2 |\n", "dòng `| --- |` thứ hai"),
        ("- Nguồn: a\n**T**\n| A |\n| --- |\n| 1 |\n", "ghi chú nằm trước bảng"),
        ("| A |\n| --- |\n| 1 |\n**T**\n", "nằm sau bảng"),
    ],
)
def test_parse_rejects_unknown_shapes(text: str, message: str) -> None:
    with pytest.raises(pa.AssetError, match=message):
        pa.parse_tables(text, "f.md")


# ---------------------------------------------------------------- Markdown sang LaTeX


def test_inline_escapes_and_code() -> None:
    assert pa.inline("a & b_c 50% #1 {x}") == r"a \& b\_\allowbreak{}c 50\% \#1 \{x\}"
    assert pa.inline("`x.y_z`") == r"\texttt{x.\allowbreak{}y\_\allowbreak{}z}"
    assert pa.inline("**đậm** − Δ → ✓ ✗") == (
        r"\textbf{đậm} \ensuremath{-} \ensuremath{\Delta} \ensuremath{\rightarrow}"
        r" \ensuremath{\checkmark} \ding{55}"
    )
    assert pa.inline("Ngưỡng tĩnh – “x” …") == "Ngưỡng tĩnh – “x” …"


def test_inline_blocks_tex_ligatures() -> None:
    """Nháy ASCII và các cặp `--`, `,,` in đúng như nguồn, không thành ký tự khác."""
    assert pa.inline('Cột "Thuộc về"') == r"Cột \textquotedbl{}Thuộc về\textquotedbl{}"
    assert pa.inline("it's a--b,,c") == r"it\textquotesingle{}s a-{}-b,{},c"
    assert pa.inline("`a--b`") == r"\texttt{a-\allowbreak{}{}-\allowbreak{}b}"


def test_inline_breaks_paths_not_fractions() -> None:
    assert pa.inline("compare/e3") == r"compare/\allowbreak{}e3"
    assert pa.inline("0/3") == "0/3"


def test_wrap_keeps_code_and_bold() -> None:
    assert pa.wrap("**đậm dài** x", 3) == ["**đậm dài**", "x"]
    assert pa.wrap("`a b` normal-mixed", 6) == ["`a b`", "normal-", "mixed"]


def test_unknown_symbol_rejected() -> None:
    with pytest.raises(pa.AssetError, match="U\\+2603"):
        pa.inline("☃")


def test_interval_on_two_lines_without_optional_argument() -> None:
    """`\\\\` trước `[` phải có `{}`, không thì LaTeX đọc `[0,000; …]` thành độ dài."""
    block = pa.Block(None, "T", ["A", "B"], [["x", "0,750 [0,500; 1,000]"]], [])
    tex = pa.table_tex("t", block, "nguon.md", "0" * 64)
    assert r"{0,750\\{}[0,500; 1,000]}" in tex


# Gỡ LaTeX của bảng sinh, viết tay độc lập với bộ sinh: ký tự escape về ký tự gốc (qua ký hiệu
# tạm để không lẫn với dấu cú pháp), bỏ lệnh định dạng, ngoặc, dấu ô.
UNESCAPE = {
    r"\textbackslash{}": "\ue000",
    r"\{": "\ue001",
    r"\}": "\ue002",
    r"\&": "\ue003",
    r"\textbar{}": "\ue004",
    r"\$": "$",
    r"\#": "#",
    r"\%": "%",
    r"\_": "_",
    r"\textasciicircum{}": "^",
    r"\textasciitilde{}": "~",
    r"\textless{}": "<",
    r"\textgreater{}": ">",
    r"\textquotedbl{}": '"',
    r"\textquotesingle{}": "'",
    r"\ensuremath{-}": "−",
    r"\ensuremath{\rightarrow}": "→",
    r"\ensuremath{\leftarrow}": "←",
    r"\ensuremath{\leftrightarrow}": "↔",
    r"\ensuremath{\checkmark}": "✓",
    r"\ding{55}": "✗",
    r"\ensuremath{\Delta}": "Δ",
    r"\ensuremath{\geq}": "≥",
    r"\ensuremath{\leq}": "≤",
    r"\ensuremath{\approx}": "≈",
    r"\ensuremath{\times}": "×",
    r"\ensuremath{\cdot}": "·",
    r"\ensuremath{\sigma}": "σ",
}
RESTORE = {"\ue000": "\\", "\ue001": "{", "\ue002": "}", "\ue003": "&", "\ue004": "|"}


def tex_visible(tex: str) -> str:
    caption = tex.split("caption = {", 1)[1].split("},\n  label", 1)[0]
    body = tex.split("\n}\n", 1)[1].split("\\end{longtblr}", 1)[0]
    notes = [line[len("  \\item ") :] for line in tex.splitlines() if line.startswith("  \\item ")]
    text = "\n".join([caption, body, *notes])
    text = text.replace(r"\\{}", "")  # xuống dòng trong ô; làm trước để không lẫn với `\{`
    for latex, ch in UNESCAPE.items():
        text = text.replace(latex, ch)
    for command in (r"\allowbreak", r"\texttt", r"\textbf", "\\\\"):
        text = text.replace(command, "")
    for ch in "{}&":
        text = text.replace(ch, "")
    for placeholder, ch in RESTORE.items():
        text = text.replace(placeholder, ch)
    return "".join(text.split())


def md_visible(block_text: str) -> str:
    lines = []
    for line in block_text.splitlines():
        if pa.SEPARATOR_RE.match(line.strip()) or line.startswith("<!--"):
            continue
        if line.startswith("|"):  # dấu `|` chỉ là ranh giới ô trong dòng bảng
            line = line.replace("\\|", "\ue004").replace("|", "")
        line = line.removeprefix("- ")
        lines.append(line.replace("**", "").replace("`", "").replace("\ue004", "|"))
    return "".join("".join(lines).split())


def test_every_generated_table_keeps_text() -> None:
    """Mọi bảng sinh (61 file) giữ nguyên mọi chữ và số của khối Markdown nguồn: tiêu đề, dòng
    đầu, ô, ghi chú (so sau khi bỏ khoảng trắng và cú pháp)."""
    entries, errors = ts.parse_catalog(REPO)
    assert not errors
    checked = 0
    for entry in entries:
        if not entry.code.startswith("T-"):
            continue
        text = (REPO / ts.PACK / entry.path).read_text("utf-8")
        found = list(pa.MARKER_RE.finditer(text))
        blocks = [(m.group(2), m.group(3)) for m in found] if found else [(None, text)]
        for sub, block_text in blocks:
            name = entry.name if len(blocks) == 1 else f"{entry.name}-{sub}"
            tex = (REPO / pa.TABLES_DIR / f"{name}.tex").read_text("utf-8")
            assert tex_visible(tex) == md_visible(block_text), name
            checked += 1
    assert checked == len(list((REPO / pa.TABLES_DIR).glob("*.tex")))


def test_layout_switches_to_landscape_for_wide_tables() -> None:
    narrow = [pa.Column(True, "r", 5, 5)] * 4
    wide = [pa.Column(True, "r", 20, 20)] * 12
    assert pa.layout(narrow) == (r"\small", False)
    assert pa.layout(wide)[1] is True


# ---------------------------------------------------------------- check của bảng sinh


def test_generated_table_edited_by_hand(root: Path) -> None:
    path = root / TABLE
    path.write_text(path.read_text("utf-8").replace("0,0156", "0,0150", 1), "utf-8")
    assert any(e.startswith(TABLE) and "0,0150" in e for e in errors_of(root))


def test_pack_table_changed(root: Path) -> None:
    path = root / E2_MAIN
    path.write_text(path.read_text("utf-8").replace("| 9 | 0 |", "| 8 | 0 |", 1), "utf-8")
    assert any(e.startswith(TABLE) and "sinh lại từ gói" in e for e in errors_of(root))


def test_extra_or_missing_generated_table(root: Path) -> None:
    (root / pa.TABLES_DIR / "tu-viet.tex").write_text("Engine 16 run.\n", "utf-8")
    (root / TABLE).unlink()
    errors = errors_of(root)
    assert any("tu-viet.tex: không do `build` sinh ra" in e for e in errors)
    assert any(e.startswith(TABLE) and "chưa có file" in e for e in errors)


def test_generated_tables_not_scanned(root: Path) -> None:
    """Bảng sinh đầy số nhưng không bị báo số gõ tay (đã kiểm bằng sinh lại)."""
    assert not any("số gõ tay" in e for e in errors_of(root))


def test_build_removes_stale_tables(root: Path) -> None:
    stale = root / pa.TABLES_DIR / "cu.tex"
    stale.write_text("% cũ\n", "utf-8")
    other = root / pa.TABLES_DIR / "ghi-chu.txt"
    other.write_text("x\n", "utf-8")
    result = subprocess.run(
        [sys.executable, "-I", str(TOOL), "build", "--root", str(root)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout
    assert not stale.exists() and not other.exists()
    assert errors_of(root) == []


# ---------------------------------------------------------------- hình


def test_figure_output_edited(root: Path) -> None:
    png = root / pa.FIGURES_DIR / "e2-top1.png"
    png.write_bytes(png.read_bytes() + b"x")
    assert any("e2-top1.png: sha256 khác bản ghi" in e for e in errors_of(root))


def test_figure_source_changed(root: Path) -> None:
    svg = root / ts.PACK / "report/out/figures/e2-top1.svg"
    svg.write_text(svg.read_text("utf-8").replace("0,28", "0,29", 1), "utf-8")
    assert any("e2-top1.svg: sha256 khác bản ghi" in e for e in errors_of(root))


def test_figure_record_and_folder(root: Path) -> None:
    record = root / pa.FIGURES_RECORD
    data = json.loads(record.read_text("utf-8"))
    del data["figures"]["e1-delay"]
    record.write_text(json.dumps(data), "utf-8")
    (root / pa.FIGURES_DIR / "ve-tay.pdf").write_bytes(b"%PDF")
    errors = errors_of(root)
    assert any("thiếu hình e1-delay" in e for e in errors)
    assert any("ve-tay.pdf: file lạ" in e for e in errors)


def test_figures_reproducible_on_same_tool(tmp_path: Path) -> None:
    """Đổi lại cả 9 hình, PDF lẫn PNG, trên cùng công cụ và phông ra cùng byte với bản đã commit
    (máy khác công cụ hoặc phông thì bỏ qua)."""
    if shutil.which("rsvg-convert") is None:
        pytest.skip("không có rsvg-convert")
    record = json.loads((REPO / pa.FIGURES_RECORD).read_text("utf-8"))
    info = pa.tool_info()
    if (info["tool"], info["font_sans_serif"]) != (record["tool"], record["font_sans_serif"]):
        pytest.skip("công cụ hoặc phông khác máy đã sinh")
    assert len(record["figures"]) == 9
    for name, item in record["figures"].items():
        for kind in ("pdf", "png"):
            out = tmp_path / f"{name}.{kind}"
            pa.convert(REPO / item["source"], out, kind)
            assert pa.sha256(out) == item[f"{kind}_sha256"], out.name


def test_convert_error_keeps_tool_message(tmp_path: Path) -> None:
    if shutil.which("rsvg-convert") is None:
        pytest.skip("không có rsvg-convert")
    bad = tmp_path / "hong.svg"
    bad.write_text("<svg", "utf-8")
    with pytest.raises(pa.AssetError, match="rsvg-convert lỗi") as caught:
        pa.convert(bad, tmp_path / "hong.pdf", "pdf")
    assert str(caught.value).rstrip().split(": ", 1)[1]  # có thông điệp gốc của công cụ


# ---------------------------------------------------------------- luật quét mới


FIGURE = ts.THESIS + "/figures/ve-tay.tex"


def test_tikzpicture_skipped_only_in_figures_folder(root: Path) -> None:
    drawing = (
        "\\begin{tikzpicture}\\draw (0,0) -- (3.5,2); \\node at (1,1) {phút 18};"
        "\\end{tikzpicture}\n"
    )
    path = root / FIGURE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(drawing, "utf-8")
    assert errors_of(root) == []
    line_no = add_line(root, drawing.strip().replace("phút 18", "MRR 0,82"))
    errors = errors_of(root)
    assert any(f"ket-qua.tex:{line_no}:" in e and "'0,82'" in e for e in errors), errors


def test_commented_tikzpicture_does_not_hide_text(root: Path) -> None:
    """`\\begin{tikzpicture}` trong comment không ghép với `\\end` thật và nuốt đoạn văn."""
    path = root / FIGURE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "% bản cũ: \\begin{tikzpicture}\nEngine đúng 16 run, MRR 0,82.\n"
        "\\begin{tikzpicture}\\draw (0,0);\\end{tikzpicture}\n",
        "utf-8",
    )
    errors = errors_of(root)
    assert any(e.startswith(f"{FIGURE}:2:") and "'16'" in e for e in errors), errors
    assert any(e.startswith(f"{FIGURE}:2:") and "'0,82'" in e for e in errors), errors


def test_symbol_codes_not_scanned(root: Path) -> None:
    add_line(root, r"Dấu \ding{55} và \ding{51}.")
    assert errors_of(root) == []


@pytest.mark.parametrize(
    "rel", ["generated/khac.tex", "chapters/generated/tables/x.tex", "generated/tables-cu/x.tex"]
)
def test_exemption_only_for_generated_files(root: Path, rel: str) -> None:
    path = root / ts.THESIS / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("Engine 16 run.\n", "utf-8")
    assert any(e.startswith(f"{ts.THESIS}/{rel}:1:") for e in errors_of(root))


def test_newenvironment_argument_count_not_scanned(root: Path) -> None:
    add_line(root, r"\newenvironment{Khung}[1]{\par#1}{\par}", preamble=True)
    assert errors_of(root) == []


# ---------------------------------------------------------------- references.bib


def test_references_bib_regenerates_identically(tmp_path: Path) -> None:
    """`generate_bib.py` từ metadata đã lưu ra đúng `references.bib` đã commit (không cần mạng)."""
    out = tmp_path / "references.bib"
    result = subprocess.run(
        [sys.executable, "-I", "generate_bib.py", str(out)],
        cwd=REPO / "docs/thesis/tools/references",
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert out.read_text("utf-8") == (REPO / ts.BIB).read_text("utf-8")


def test_bib_titles_protect_acronyms() -> None:
    bib = (REPO / ts.BIB).read_text("utf-8")
    for title in ("{BARO}:", "{A/B} Testing", "{LLM}", "{NASA-TLX}", "{Python}"):
        assert title in bib
