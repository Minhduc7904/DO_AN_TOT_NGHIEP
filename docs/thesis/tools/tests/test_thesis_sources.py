"""Test của `thesis_sources.py` (task-06 tuần 22). Chạy từ gốc repo bằng môi trường của `training/`:

uv run --frozen --project aiops-platform/training \
    python -m pytest -p no:cacheprovider docs/thesis/tools/tests

Test sửa đổi chỉ làm trên bản chép tạm trong `tmp_path`; không ghi gì vào repo hay vào gói.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

TOOL = Path(__file__).resolve().parents[1] / "thesis_sources.py"
_spec = importlib.util.spec_from_file_location("thesis_sources", TOOL)
assert _spec and _spec.loader
ts = importlib.util.module_from_spec(_spec)
sys.modules["thesis_sources"] = ts  # dataclass cần module có trong sys.modules
_spec.loader.exec_module(ts)
REPO = ts.REPO

SAMPLE_TEX = r"""\documentclass[13pt]{report}
\usepackage[left=3cm,right=2cm]{geometry}
\begin{document}
% Comment có số 0,0156 không bị quét.
\chapter{Kết quả}\label{ch:ket-qua-5}
Engine đúng Top-1 ở \ETwoEngineTopOneHits/\ETwoFaultRuns{} run; RQ1--RQ4, C2--C6, E1, Top-3.
Nguồn \texttt{e1/fused.json}, run \texttt{test-c2-normal-mixed-s3001-20261202t185200z}, gói v1.0.
Năm 2026, xem Bảng~\ref{tab:e2-main} và \cite{liu2008isolation}.
\begin{figure}[htbp]
  \includegraphics[width=0.8\textwidth]{figures/e1-delay.pdf}
\end{figure}
\begin{tabular}{|p{3cm}|r|}
  \multicolumn{2}{c}{Tiêu đề} \\[2pt]
\end{tabular}
\vspace{4mm}
\begin{verbatim}
port 9090
\end{verbatim}
\end{document}
"""


def copy(src_root: Path, dst_root: Path, rel: str) -> None:
    dst = dst_root / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_root / rel, dst)


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """Bản chép tối thiểu của repo: đề cương, bib, matrix, numbers.tex, fmt.py, manifest, file nguồn
    của mọi macro, nguồn và file sinh của bảng, hình trong danh mục, một chương mẫu và
    `freeze_results.py` giả thoát 0 (kiểm manifest thật ở test trên repo)."""
    for rel in (ts.OUTLINE, ts.MATRIX, ts.BIB, ts.NUMBERS, ts.FMT, ts.ALLOWLIST):
        copy(REPO, tmp_path, rel)
    copy(REPO, tmp_path, ts.latest_manifest(REPO).relative_to(REPO).as_posix())
    rows, errors = ts.parse_rows(REPO)
    assert not errors
    for row in rows:
        if row.file == "—":
            continue
        for path in REPO.glob(ts.PACK + row.file):
            copy(REPO, tmp_path, path.relative_to(REPO).as_posix())
    entries, errors = ts.parse_catalog(REPO)
    assert not errors
    for entry in entries:  # nguồn của bảng và hình sinh (task-01 tuần 23)
        copy(REPO, tmp_path, ts.PACK + entry.path)
    for path in (REPO / ts.assets.GENERATED).rglob("*"):
        if path.is_file() and path.relative_to(REPO).as_posix() != ts.NUMBERS:
            copy(REPO, tmp_path, path.relative_to(REPO).as_posix())
    stub = tmp_path / ts.FREEZE_DIR / "freeze_results.py"
    stub.write_text("import sys\nsys.exit(0)\n", "utf-8")
    chapter = tmp_path / ts.THESIS / "chapters/ket-qua.tex"
    chapter.parent.mkdir(parents=True)
    chapter.write_text(SAMPLE_TEX, "utf-8")
    return tmp_path


def errors_of(root: Path) -> list[str]:
    return ts.check(root)


def test_check_passes_on_repo() -> None:
    """Gói, macro và bib hiện tại đạt, kể cả `freeze_results.py check --hashes-only` thật."""
    assert errors_of(REPO) == []


def test_fixture_passes(root: Path) -> None:
    """Bản chép chưa sửa đạt: lỗi ở các test dưới là do đúng chỗ đã sửa."""
    assert errors_of(root) == []


def test_source_value_changed(root: Path) -> None:
    path = root / ts.PACK / "e1/fused.json"
    data = json.loads(path.read_text("utf-8"))
    data["summary"]["detection_delay"]["median_seconds"] = 90.04
    path.write_text(json.dumps(data), "utf-8")
    errors = errors_of(root)
    assert any(
        ts.NUMBERS in e and "EOneDelayMedian}{81{,}8}" in e and "{90{,}0}" in e for e in errors
    )


def test_macro_edited_by_hand(root: Path) -> None:
    path = root / ts.NUMBERS
    path.write_text(
        path.read_text("utf-8").replace("\\ETwoSimpleTopOneHits}{7}", "\\ETwoSimpleTopOneHits}{8}"),
        "utf-8",
    )
    errors = errors_of(root)
    assert any("ETwoSimpleTopOneHits}{8}" in e and "ETwoSimpleTopOneHits}{7}" in e for e in errors)


def test_numbers_file_missing(root: Path) -> None:
    (root / ts.NUMBERS).unlink()
    assert any("chưa có file" in e for e in errors_of(root))


def add_line(root: Path, line: str, preamble: bool = False) -> int:
    """Thêm một dòng vào chương mẫu (cuối thân, hoặc cuối preamble); trả số dòng của nó."""
    anchor = "\\begin{document}" if preamble else "\\end{document}"
    chapter = root / ts.THESIS / "chapters/ket-qua.tex"
    chapter.write_text(SAMPLE_TEX.replace(anchor, line + "\n" + anchor), "utf-8")
    return SAMPLE_TEX.count("\n", 0, SAMPLE_TEX.index(anchor)) + 1


@pytest.mark.parametrize(
    ("line", "token"),
    [
        ("Engine đúng 16/16 run.", "16"),
        ("p Holm là 0,0156.", "0,0156"),
        ("p Holm là $0{,}0156$.", "0{,}0156"),
        ("Chênh 15--120 s.", "120"),
        ("Python 3.12 chạy.", "3.12"),
        (r"Engine đúng \ETwoEngineTopOneHits/16 run.", "16"),
        (r"Độ trễ C3 \EOneDelayCThreeMin-454,5 s.", "454,5"),
        ("Tổng 2048 MiB.", "2048"),
        ("Từ 2026 tới nay.", "2026"),
        (r"\newcommand{\Hits}{16}Engine \Hits{} run.", "16"),
        (r"\def\Hits{16}", "16"),
        (r"\DeclareRobustCommand{\Hits}{16}", "16"),
        (r"\NewDocumentCommand{\Hits}{m}{16 #1}", "16"),
        (r"Theo PR \#161.", "161"),
        (r"Xem \url{https://x.org/a%20b} và 16 run.", "16"),
        (r"Xem \href{https://x.org/a%20b}{trang} và 16 run.", "16"),
        (r"Dùng \verb|%| với 16 run.", "16"),
    ],
)
def test_hand_typed_number(root: Path, line: str, token: str) -> None:
    """Báo đúng dòng và cột (cột tính theo ký tự, kể cả chữ có dấu)."""
    line_no = add_line(root, line)
    column = line.rindex(token) + 1
    errors = errors_of(root)
    where = f"{ts.THESIS}/chapters/ket-qua.tex:{line_no}:{column}:"
    assert any(e.startswith(where) and repr(token) in e for e in errors), errors


@pytest.mark.parametrize(
    "line",
    [
        r"\newcommand{\Hits}{16}",
        r"\DeclareRobustCommand{\Hits}{16}",
        r"\NewDocumentCommand{\Hits}{}{16}",
    ],
)
def test_number_in_preamble_definition(root: Path, line: str) -> None:
    line_no = add_line(root, line, preamble=True)
    assert any(
        e.startswith(f"{ts.THESIS}/chapters/ket-qua.tex:{line_no}:") for e in errors_of(root)
    )


@pytest.mark.parametrize("preamble", [True, False])
@pytest.mark.parametrize(
    "line",
    [
        r"\renewcommand{\ETwoSimpleB}{\ETwoBaroB}",
        r"\let\ETwoSimpleB\relax",
        r"\DeclareRobustCommand{\ETwoSimpleB}{\ETwoBaroB}",
        r"\RenewDocumentCommand{\ETwoSimpleB}{}{\ETwoBaroB}",
    ],
)
def test_redefining_generated_macro(root: Path, line: str, preamble: bool) -> None:
    line_no = add_line(root, line, preamble=preamble)
    errors = errors_of(root)
    where = f"{ts.THESIS}/chapters/ket-qua.tex:{line_no}:1:"
    assert any(e.startswith(where) and "định nghĩa lại \\ETwoSimpleB" in e for e in errors), errors


@pytest.mark.parametrize(
    "line",
    [
        r"\newcommand{\w}{0.5\textwidth}",
        r"\newcommand{\pair}[2]{#1 và #2}",
        r"\newcommand{\gap}{\vspace{3mm}}",
        r"\setlength{\parindent}{1.27cm}",
        r"\renewcommand{\baselinestretch}{1.5}",
        r"\newcommand{\U}{\setstretch{1.5}\fontsize{13}{15.6}\selectfont}",
        r"\definecolor{x}{RGB}{0,51,102}\color[RGB]{0,51,102}",
    ],
)
def test_layout_numbers_allowed(root: Path, line: str) -> None:
    add_line(root, line, preamble=True)
    add_line(root, line.replace("\\setlength", "\\hspace*{2em}\\setlength"))
    assert errors_of(root) == []


def write_allow(root: Path, entries: list[dict[str, str]]) -> None:
    (root / ts.ALLOWLIST).write_text(json.dumps(entries, ensure_ascii=False), "utf-8")


def test_allowlist_matches_only_its_context(root: Path) -> None:
    rel = f"{ts.THESIS}/chapters/ket-qua.tex"
    add_line(root, "Mức ý nghĩa 0,05; đo 3 lần lặp. Kết luận đúng ở artifact thứ 3 và 0,05.")
    write_allow(
        root,
        [
            {"text": "0,05", "context": "Mức ý nghĩa 0,05", "reason": "α đăng ký", "file": rel},
            {"text": "3", "context": "đo 3 lần lặp", "reason": "số lần lặp của benchmark"},
        ],
    )
    errors = [e for e in errors_of(root) if "số gõ tay" in e]
    assert len(errors) == 2, errors  # `3` sau "artifact thứ" và `0,05` cuối câu
    assert any("'3'" in e for e in errors) and any("'0,05'" in e for e in errors)


def test_allowlist_file_scope(root: Path) -> None:
    add_line(root, "Mức ý nghĩa 0,05.")
    entry = {"text": "0,05", "context": "Mức ý nghĩa 0,05", "reason": "α"}
    write_allow(root, [{**entry, "file": f"{ts.THESIS}/chapters/khac.tex"}])
    assert any("'0,05'" in e for e in errors_of(root))
    write_allow(root, [entry])
    assert errors_of(root) == []


@pytest.mark.parametrize(
    ("entries", "message"),
    [
        ([{"text": "0,05", "context": "Mức ý nghĩa 0,05"}], "reason"),
        ([{"text": "0,05", "reason": "α"}], "context"),
        ([{"text": "5", "context": "Mức ý nghĩa 0,05", "reason": "α"}], "phải chứa nguyên số"),
        ([{"text": "3", "context": "3", "reason": "x"}], "cần có chữ quanh số"),
        ([{"text": "0,05", "context": "Mức ý nghĩa 0,05", "reason": "α"}], "không còn khớp"),
    ],
)
def test_bad_or_unused_allowlist(root: Path, entries: list[dict[str, str]], message: str) -> None:
    write_allow(root, entries)
    assert any(ts.ALLOWLIST in e and message in e for e in errors_of(root))


def test_only_numbers_tex_skipped(root: Path) -> None:
    """`numbers.tex` là file sinh, không bị quét; file khác trong `generated/` thì có."""
    assert not any(ts.NUMBERS in e and "số gõ tay" in e for e in errors_of(root))
    extra = root / ts.THESIS / "generated/extra.tex"
    extra.write_text("Engine 16 run.\n", "utf-8")
    assert any(e.startswith(f"{ts.THESIS}/generated/extra.tex:1:8:") for e in errors_of(root))


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        (
            "@article{chandola2009anomaly,",
            "@article{chandola2009anomaly,\n  keywords = {Mở ngoặc {không đóng},",
            "không cân",
        ),
        ("@article{chandola2009anomaly,", "@article{rousseeuw1993alternatives,", "khóa trùng"),
        ("@article{chandola2009anomaly,", "@article{Rousseeuw1993Alternatives,", "khóa trùng"),
        (
            "@article{chandola2009anomaly,",
            "@article{chandola2009anomaly,\n  year = {2008},",
            "trường year lặp",
        ),
        ("@article{chandola2009anomaly,", "@webpage{liu2008isolation,", "không thuộc BibTeX chuẩn"),
        (
            "@article{chandola2009anomaly,",
            "@article{chandola2009anomaly,\n  publisher2 = abc,",
            "chưa khai báo bằng @string",
        ),
        (
            "@article{chandola2009anomaly,",
            "@article{chandola2009anomaly,\n  keywords = {A & B},",
            "chưa escape",
        ),
        (
            "@article{chandola2009anomaly,",
            '@article{chandola2009anomaly,\n  keywords = "không đóng,',
            "ngoặc kép",
        ),
        ("@article{chandola2009anomaly,", "@article{chandola2009anomaly", "cần một trong"),
    ],
)
def test_broken_bib(root: Path, old: str, new: str, message: str) -> None:
    path = root / ts.BIB
    text = path.read_text("utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), "utf-8")
    errors = errors_of(root)
    assert any(message in e for e in errors), errors


def test_bib_missing_required_field(root: Path) -> None:
    path = root / ts.BIB
    text = path.read_text("utf-8")
    start = text.index("@article{chandola2009anomaly,")
    end = text.index("\n}", start)
    entry = text[start:end]
    journal = next(line for line in entry.splitlines() if line.strip().startswith("journal"))
    path.write_text(text[:start] + entry.replace(journal + "\n", "") + text[end:], "utf-8")
    assert any("chandola2009anomaly: @article thiếu trường journal" in e for e in errors_of(root))


def test_bib_parser_accepts_valid_forms() -> None:
    text = (
        '@string{ieee = "IEEE"}\n% chú thích\n@comment{bỏ qua @article{x,}}\n'
        '@misc(paren, title = "Ngoặc {kép} " # ieee, month = jan, year = 2020,)\n'
        "@techreport{tr, author = {A}, title = {T}, institution = ieee, year = {2001}}\n"
    )
    entries, errors = ts.BibParser(text).entries()
    assert errors == []
    assert [(e.type, e.key) for e in entries] == [("misc", "paren"), ("techreport", "tr")]
    assert entries[0].fields["title"] == "Ngoặc {kép} IEEE"
    assert entries[1].fields["institution"] == "IEEE"


def test_manifest_failure_reported(root: Path) -> None:
    stub = root / ts.FREEZE_DIR / "freeze_results.py"
    stub.write_text("print('lệch sha256: e1/fused.json')\nraise SystemExit(1)\n", "utf-8")
    errors = errors_of(root)
    assert any("thoát 1" in e for e in errors)
    assert any("lệch sha256" in e for e in errors)


def test_catalog_path_not_in_manifest(root: Path) -> None:
    path = root / ts.OUTLINE
    text = path.read_text("utf-8")
    sec, _ = ts.section(text, "### 4.1", "### 4.2")
    first = next(line for line in sec.splitlines() if line.startswith("| T-"))
    bad = first.replace("`report/out/tables/", "`report/out/tables/khong-co-", 1)
    path.write_text(text.replace(first, bad, 1), "utf-8")
    assert any("không có trong manifest" in e and "khong-co-" in e for e in errors_of(root))


def set_row(root: Path, macro: str, new_row: str) -> None:
    path = root / ts.OUTLINE
    lines = path.read_text("utf-8").splitlines(keepends=True)
    index = next(i for i, line in enumerate(lines) if line.startswith(f"| `{macro}` |"))
    lines[index] = new_row + "\n"
    path.write_text("".join(lines), "utf-8")


DELAY = r"`summary.detection_delay.median_seconds`"
FUSED = r"`e1/fused.json`"


@pytest.mark.parametrize(
    ("row", "message"),
    [
        (rf"| `\EOneDelayMedian` | {FUSED} | {DELAY} | — |", "không phải số nguyên"),
        (
            rf"| `\EOneDelayMedian` | {FUSED} | {DELAY} | làm tròn 1 chữ số, trung bình |",
            "công thức không hiểu",
        ),
        (
            rf"| `\EOneDelayMedian` | {FUSED} | `summary.detection_delay.by_case.C6.values_seconds`"
            r" | làm tròn 1 chữ số |",
            "cần đúng một phép gộp",
        ),
        (
            rf"| `\EOneDelayMedian` | {FUSED} | `summary.detection_delay.khong_co` | — |",
            "không đi được tới",
        ),
        (
            r"| `\EOneDelayMedian` | `../results-freeze/README.md` | `a` | — |",
            "không có trong manifest",
        ),
        (r"| `\EOneDelayMedian` | — | `\EOneDetected * \EOneMissed` | — |", "số suy ra viết dạng"),
        (
            r"| `\EOneDelayMedian` | — | `\EOneMissed − \ETwoFaultRuns` | — |",
            "chưa có ở dòng trước",
        ),
        (rf"| `\EOne2` | {FUSED} | `summary.healthy.n_runs` | — |", "ngoài chữ cái"),
        (rf"| `\EOneDelayMedian` | {FUSED} | thiếu backtick | — |", "sai khuôn"),
    ],
)
def test_bad_outline_row(root: Path, row: str, message: str) -> None:
    set_row(root, "\\EOneDelayMedian", row)
    errors = errors_of(root)
    assert any(message in e for e in errors), errors


def test_formula_grammar() -> None:
    assert ts.parse_formula("—") == ts.Formula(None, None, False, False)
    assert ts.parse_formula("max, làm tròn 1 chữ số") == ts.Formula("max", 1, False, False)
    assert ts.parse_formula("làm tròn 3 chữ số, có dấu") == ts.Formula(None, 3, True, False)
    for bad in ("có dấu", "p, làm tròn 2 chữ số", "min, max", "làm tròn 12 chữ số"):
        with pytest.raises(ValueError):
            ts.parse_formula(bad)


def test_render_matches_pack_formatter() -> None:
    fmt = ts.load_fmt(REPO)
    assert ts.render(0.0625, ts.parse_formula("làm tròn 3 chữ số"), fmt) == "0{,}062"
    signed = ts.parse_formula("làm tròn 3 chữ số, có dấu")
    assert ts.render(-0.125, signed, fmt) == "\\ensuremath{-}0{,}125"
    assert ts.render(0.4418, signed, fmt) == "+0{,}442"
    assert ts.render(-0.0001, signed, fmt) == "0{,}000"
    assert ts.render(0.00001, ts.parse_formula("p"), fmt) == "\\ensuremath{<}0{,}0001"
    assert ts.render(0.04996, ts.parse_formula("p"), fmt) == "0{,}049960"
    assert ts.render(16, ts.parse_formula("—"), fmt) == "16"


def test_derived_and_wildcards_in_repo_numbers() -> None:
    text = (REPO / ts.NUMBERS).read_text("utf-8")
    assert "% số suy ra : \\ETwoFaultRuns − \\ETwoSimpleTopOneHits : — (16 − 7 = 9)" in text
    assert "\\newcommand{\\RealismVTwoPassed}{21}" in text
    assert "\\newcommand{\\EFourManualArtifactsMax}{5}" in text


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", str(TOOL), *args], capture_output=True, text=True, check=False
    )


def test_cli_build_then_check(root: Path) -> None:
    (root / ts.NUMBERS).unlink()
    shutil.rmtree(root / ts.assets.TABLES_DIR)
    built = run_cli("build", "--root", str(root))
    assert built.returncode == 0, built.stdout
    assert (root / ts.NUMBERS).read_text("utf-8") == (REPO / ts.NUMBERS).read_text("utf-8")
    table = ts.assets.TABLES_DIR + "/e2-main.tex"
    assert (root / table).read_text("utf-8") == (REPO / table).read_text("utf-8")
    assert run_cli("check", "--root", str(root)).returncode == 0
    chapter = root / ts.THESIS / "chapters/ket-qua.tex"
    chapter.write_text(
        chapter.read_text("utf-8").replace("\\end{document}", "16 run.\n\\end{document}"), "utf-8"
    )
    failed = run_cli("check", "--root", str(root))
    assert failed.returncode == 1
    assert "số gõ tay '16'" in failed.stdout


def test_cli_build_refuses_on_error(root: Path) -> None:
    set_row(
        root,
        "\\EOneDelayMedian",
        r"| `\EOneDelayMedian` | `e1/fused.json` | `summary.khong_co` | — |",
    )
    before = (root / ts.NUMBERS).read_text("utf-8")
    result = run_cli("build", "--root", str(root))
    assert result.returncode == 1
    assert (root / ts.NUMBERS).read_text("utf-8") == before


def test_derived_sum(root: Path) -> None:
    set_row(
        root, "\\EOneDelayMedian", r"| `\EOneDelayMedian` | — | `\EOneDetected + \EOneMissed` | — |"
    )
    content, errors = ts.build_numbers(root)
    assert errors == []
    assert "% số suy ra : \\EOneDetected + \\EOneMissed : — (16 + 0 = 16)" in content
    assert "\\newcommand{\\EOneDelayMedian}{16}" in content


def test_newest_manifest_selected(root: Path) -> None:
    """Manifest có số phiên bản lớn nhất được chọn (tên lạ bị bỏ qua, như freeze_results)."""
    freeze = root / ts.FREEZE_DIR
    v1 = json.loads((freeze / "final-results-v1.json").read_text("utf-8"))
    (freeze / "final-results-v2-draft.json").write_text("{}", "utf-8")
    assert errors_of(root) == []
    (freeze / "final-results-v2.json").write_text(json.dumps({**v1, "version": "final-results-v2"}))
    errors = errors_of(root)
    assert any(e.startswith(f"{ts.NUMBERS}:2:") and "final-results-v2" in e for e in errors)


@pytest.mark.parametrize(
    ("change", "stage"),
    [
        (lambda r: (r / ts.BIB).unlink(), "bib: FileNotFoundError"),
        (
            lambda r: (r / ts.OUTLINE).write_text(
                (r / ts.OUTLINE).read_text("utf-8").replace("## 5.", "## Năm."), "utf-8"
            ),
            "macro: ValueError",
        ),
    ],
)
def test_structural_error_reported_not_raised(root: Path, change, stage: str) -> None:
    change(root)
    errors = errors_of(root)
    assert any(e.startswith(stage) for e in errors), errors
    result = run_cli("check", "--root", str(root))
    assert result.returncode == 1
    assert "Traceback" not in result.stderr


def test_bib_url_in_howpublished_allowed(root: Path) -> None:
    path = root / ts.BIB
    text = path.read_text("utf-8").replace(
        "@article{chandola2009anomaly,",
        "@article{chandola2009anomaly,\n  howpublished = {\\url{https://x.org/a#sec?b=1&c=%20}},",
        1,
    )
    path.write_text(text, "utf-8")
    assert errors_of(root) == []


def test_check_writes_nothing(root: Path) -> None:
    def snapshot() -> dict[str, tuple[int, int]]:
        return {
            p.relative_to(root).as_posix(): (p.stat().st_size, p.stat().st_mtime_ns)
            for p in root.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts
        }

    before = snapshot()
    assert errors_of(root) == []
    assert run_cli("check", "--root", str(root)).returncode == 0
    assert snapshot() == before


def test_unreadable_tex_reported_by_name(root: Path) -> None:
    bad = root / ts.THESIS / "chapters/hong.tex"
    bad.write_bytes(b"Engine \xff 16 run.\n")
    add_line(root, "Engine 16 run.")
    errors = errors_of(root)
    assert any(e.startswith(f"{ts.THESIS}/chapters/hong.tex: không đọc được") for e in errors)
    assert any(e.startswith(f"{ts.THESIS}/chapters/ket-qua.tex:") for e in errors)  # vẫn quét tiếp
