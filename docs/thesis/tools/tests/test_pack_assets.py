"""Test của bảng và hình sinh từ gói (`pack_assets.py`, task-01 tuần 23) và các luật quét mới của
`thesis_sources.py` (file sinh, `tikzpicture`). Chạy như test_thesis_sources.py:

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
        ("**T**\n**U**\n| A |\n| --- |\n| 1 |\n", "đúng một dòng tiêu đề"),
        ("**T**\nchữ lạ\n| A |\n| --- |\n| 1 |\n", "không thuộc tiêu đề"),
        ("**T**\n| A |\n| 1 |\n", "dòng `| --- |`"),
        ("chữ ngoài\n<!-- t:a -->\n**T**\n| A |\n| --- |\n| 1 |\n<!-- /t:a -->\n", "ngoài"),
    ],
)
def test_parse_rejects_unknown_shapes(text: str, message: str) -> None:
    with pytest.raises(pa.AssetError, match=message):
        pa.parse_tables(text, "f.md")


# ---------------------------------------------------------------- Markdown sang LaTeX


def test_inline_escapes_and_code() -> None:
    assert pa.inline("a & b_c 50% #1 {x}") == r"a \& b\_\allowbreak{}c 50\% \#1 \{x\}"
    assert pa.inline("`x.y`") == r"\texttt{x.\allowbreak{}y}"
    assert pa.inline("**đậm** − Δ → ✓ ✗") == (
        r"\textbf{đậm} \ensuremath{-} \ensuremath{\Delta} \ensuremath{\rightarrow}"
        r" \ensuremath{\checkmark} \ding{55}"
    )
    assert pa.inline("Ngưỡng tĩnh – “x” …") == "Ngưỡng tĩnh – “x” …"


def test_unknown_symbol_rejected() -> None:
    with pytest.raises(pa.AssetError, match="U\\+2603"):
        pa.inline("☃")


def test_interval_on_two_lines_without_optional_argument() -> None:
    """`\\\\` trước `[` phải có `{}`, không thì LaTeX đọc `[0,000; …]` thành độ dài."""
    block = pa.Block(None, "T", ["A", "B"], [["x", "0,750 [0,500; 1,000]"]], [])
    tex = pa.table_tex("t", block, "nguon.md", "0" * 64)
    assert r"{0,750\\{}[0,500; 1,000]}" in tex


def test_cells_and_numbers_kept() -> None:
    """Mọi số trong bảng Markdown của gói có mặt trong file LaTeX sinh ra, đúng thứ tự."""
    md = (REPO / E2_MAIN).read_text("utf-8")
    tex = (REPO / TABLE).read_text("utf-8")
    body = pa.MARKER_RE.sub(lambda m: m.group(3), md).split("| --- |", 1)[1]  # bỏ marker
    numbers = [n for n in ts.NUMBER_RE.findall(body)]
    rendered = tex.split("\n}\n", 1)[1]  # sau đặc tả bảng: dòng đầu, số liệu, ghi chú
    assert numbers == [n for n in ts.NUMBER_RE.findall(rendered)][: len(numbers)]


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
    result = subprocess.run(
        [sys.executable, "-I", str(TOOL), "build", "--root", str(root)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout
    assert not stale.exists()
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


def test_figures_reproducible_on_same_tool() -> None:
    """Đổi lại trên cùng công cụ và phông ra cùng byte với bản đã commit (máy khác thì bỏ qua)."""
    if shutil.which("rsvg-convert") is None:
        pytest.skip("không có rsvg-convert")
    record = json.loads((REPO / pa.FIGURES_RECORD).read_text("utf-8"))
    info = pa.tool_info()
    if (info["tool"], info["font_sans_serif"]) != (record["tool"], record["font_sans_serif"]):
        pytest.skip("công cụ hoặc phông khác máy đã sinh")
    item = record["figures"]["e2-top1"]
    out = Path(pytest.importorskip("tempfile").mkdtemp()) / "e2-top1.png"
    pa.convert(REPO / item["source"], out, "png")
    assert pa.sha256(out) == item["png_sha256"]
    shutil.rmtree(out.parent)


# ---------------------------------------------------------------- luật quét mới


@pytest.mark.parametrize(
    "line",
    [
        "\\begin{tikzpicture}\\draw (0,0) -- (3.5,2); \\node at (1,1) {phút 18};\\end{tikzpicture}",
        r"Dấu \ding{55} và \ding{51}.",
    ],
)
def test_drawing_and_symbol_codes_not_scanned(root: Path, line: str) -> None:
    add_line(root, line)
    assert errors_of(root) == []


def test_number_after_tikzpicture_still_scanned(root: Path) -> None:
    add_line(root, "\\begin{tikzpicture}\\draw (0,0) -- (1,1);\\end{tikzpicture} Engine 16 run.")
    assert any("số gõ tay '16'" in e for e in errors_of(root))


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
