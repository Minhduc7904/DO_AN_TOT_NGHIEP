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
    của mọi macro, một chương mẫu và `freeze_results.py` giả thoát 0 (kiểm manifest thật ở test
    trên repo)."""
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
    assert any(ts.NUMBERS in e and "EOneDelayMedian}{81,8}" in e and "{90,0}" in e for e in errors)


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


@pytest.mark.parametrize(
    ("line", "token"),
    [
        ("Engine đúng 16/16 run.", "16"),
        ("p Holm là 0,0156.", "0,0156"),
        ("p Holm là $0{,}0156$.", "0{,}0156"),
        ("Chênh 15--120 s.", "120"),
        ("Python 3.12 chạy.", "3.12"),
    ],
)
def test_hand_typed_number(root: Path, line: str, token: str) -> None:
    chapter = root / ts.THESIS / "chapters/ket-qua.tex"
    chapter.write_text(SAMPLE_TEX.replace("\\end{document}", line + "\n\\end{document}"), "utf-8")
    line_no = SAMPLE_TEX.count("\n", 0, SAMPLE_TEX.index("\\end{document}")) + 1
    errors = errors_of(root)
    assert any(
        e.startswith(f"{ts.THESIS}/chapters/ket-qua.tex:{line_no}:") and repr(token) in e
        for e in errors
    ), errors


def test_allowlist_is_exact_and_scoped(root: Path) -> None:
    chapter = root / ts.THESIS / "chapters/ket-qua.tex"
    chapter.write_text(
        SAMPLE_TEX.replace("\\end{document}", "Mức ý nghĩa 0,05 và 0,06.\n\\end{document}"), "utf-8"
    )
    allow = [
        {"text": "0,05", "reason": "α của bản đăng ký", "file": f"{ts.THESIS}/chapters/ket-qua.tex"}
    ]
    (root / ts.ALLOWLIST).write_text(json.dumps(allow), "utf-8")
    errors = errors_of(root)
    assert not any("'0,05'" in e for e in errors)
    assert any("'0,06'" in e for e in errors)
    allow[0]["file"] = f"{ts.THESIS}/chapters/khac.tex"
    (root / ts.ALLOWLIST).write_text(json.dumps(allow), "utf-8")
    assert any("'0,05'" in e for e in errors_of(root))


def test_allowlist_needs_reason(root: Path) -> None:
    (root / ts.ALLOWLIST).write_text(json.dumps([{"text": "0,05"}]), "utf-8")
    assert any("reason" in e for e in errors_of(root))


def test_generated_dir_not_scanned(root: Path) -> None:
    """`numbers.tex` có số nhưng là file sinh, không bị quét."""
    assert not any(ts.NUMBERS in e and "số gõ tay" in e for e in errors_of(root))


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
    assert ts.render(0.0625, ts.parse_formula("làm tròn 3 chữ số"), fmt) == "0,062"
    assert ts.render(-0.125, ts.parse_formula("làm tròn 3 chữ số, có dấu"), fmt) == "−0,125"
    assert ts.render(0.00001, ts.parse_formula("p"), fmt) == "\\textless{}0,0001"
    assert ts.render(0.04996, ts.parse_formula("p"), fmt) == "0,049960"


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
    built = run_cli("build", "--root", str(root))
    assert built.returncode == 0, built.stdout
    assert (root / ts.NUMBERS).read_text("utf-8") == (REPO / ts.NUMBERS).read_text("utf-8")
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
