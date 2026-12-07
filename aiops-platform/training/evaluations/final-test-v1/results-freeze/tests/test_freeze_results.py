"""Test của `freeze_results.py` (task-05 tuần 21). Chạy bằng môi trường của project (cần pytest).

cd aiops-platform/training/evaluations/final-test-v1/results-freeze
uv run --frozen --project ../../.. python -m pytest -p no:cacheprovider tests
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import freeze_results as fr  # noqa: E402

LEDGER_LINES = [
    {"event": "run.started", "run_id": "pilot-a", "split": "pilot"},
    {"event": "run.started", "run_id": "test-a", "split": "test"},
    {"event": "run.finished", "run_id": "test-a"},
]


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Repo dựng tay: một thư mục gói, một file lẻ, một tài liệu tham chiếu, một ledger."""
    (tmp_path / "pack/sub").mkdir(parents=True)
    (tmp_path / "pack/a.json").write_text("{}", "utf-8")
    (tmp_path / "pack/sub/b.md").write_text("b", "utf-8")
    (tmp_path / "pack/__pycache__").mkdir()
    (tmp_path / "pack/__pycache__/x.pyc").write_bytes(b"\0")
    (tmp_path / "doc.md").write_text("tài liệu", "utf-8")
    (tmp_path / "ref.md").write_text("tham chiếu", "utf-8")
    (tmp_path / "tool.py").write_text("print('kiểm')", "utf-8")
    (tmp_path / "ledger.jsonl").write_text(
        "".join(json.dumps(line) + "\n" for line in LEDGER_LINES), "utf-8"
    )
    monkeypatch.setattr(fr, "DIRECTORIES", ("pack",))
    monkeypatch.setattr(fr, "FILES", ("doc.md",))
    monkeypatch.setattr(fr, "REFERENCES", ("ref.md",))
    monkeypatch.setattr(fr, "TOOLS", ("tool.py",))
    monkeypatch.setattr(fr, "LEDGER", "ledger.jsonl")
    return tmp_path


def _manifest(repo: Path) -> dict:
    return fr.build(repo, base=None)


def test_manifest_lists_pack_without_python_cache(repo: Path) -> None:
    manifest = _manifest(repo)
    assert sorted(manifest["files"]) == ["doc.md", "pack/a.json", "pack/sub/b.md"]
    assert list(manifest["references"]) == ["ref.md"]
    assert list(manifest["tools"]) == ["tool.py"]
    assert manifest["ledger"]["lines"] == 2
    assert manifest["ledger"]["run_ids"] == ["test-a"]
    assert fr.check_hashes(repo, manifest) == []


def test_modified_file_fails(repo: Path) -> None:
    manifest = _manifest(repo)
    (repo / "pack/sub/b.md").write_text("b sửa", "utf-8")
    assert fr.check_hashes(repo, manifest) == ["lệch sha256: pack/sub/b.md"]


def test_modified_reference_fails(repo: Path) -> None:
    manifest = _manifest(repo)
    (repo / "ref.md").write_text("đã sửa", "utf-8")
    assert fr.check_hashes(repo, manifest) == ["lệch sha256: ref.md"]


def test_modified_tool_fails(repo: Path) -> None:
    """Script kiểm bảng bị sửa (ví dụ cho luôn thoát 0) cũng làm `check` lỗi."""
    manifest = _manifest(repo)
    (repo / "tool.py").write_text("raise SystemExit(0)", "utf-8")
    assert fr.check_hashes(repo, manifest) == ["lệch sha256: tool.py"]


def test_missing_directory_fails(repo: Path) -> None:
    manifest = _manifest(repo)
    for path in sorted((repo / "pack").rglob("*"), reverse=True):
        path.unlink() if path.is_file() else path.rmdir()
    (repo / "pack").rmdir()
    errors = fr.check_hashes(repo, manifest)
    assert "thiếu thư mục pack" in errors
    assert "thiếu: pack/a.json" in errors


def test_missing_file_fails(repo: Path) -> None:
    manifest = _manifest(repo)
    (repo / "doc.md").unlink()
    assert fr.check_hashes(repo, manifest) == ["thiếu: doc.md"]


def test_extra_file_in_pack_directory_fails(repo: Path) -> None:
    manifest = _manifest(repo)
    (repo / "pack/sub/c.md").write_text("mới", "utf-8")
    assert fr.check_hashes(repo, manifest) == ["file thừa trong gói: pack/sub/c.md"]


def test_ledger_ignores_new_non_test_lines_but_not_edits(repo: Path) -> None:
    manifest = _manifest(repo)
    ledger = repo / "ledger.jsonl"
    with ledger.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"event": "run.started", "run_id": "demo-a"}) + "\n")
    assert fr.check_hashes(repo, manifest) == []
    ledger.write_text(ledger.read_text("utf-8").replace("run.finished", "run.failed"), "utf-8")
    assert fr.check_hashes(repo, manifest) == ["lệch dòng ledger của run test: ledger.jsonl"]


def test_ledger_deleted_line_or_new_test_run_fails(repo: Path) -> None:
    manifest = _manifest(repo)
    ledger = repo / "ledger.jsonl"
    lines = ledger.read_text("utf-8").splitlines(keepends=True)
    ledger.write_text("".join(lines[:-1]), "utf-8")
    assert fr.check_hashes(repo, manifest) == ["lệch dòng ledger của run test: ledger.jsonl"]
    ledger.write_text("".join(lines) + json.dumps({"run_id": "test-b"}) + "\n", "utf-8")
    assert fr.check_hashes(repo, manifest) == ["run test trong ledger đổi: thêm ['test-b'], mất []"]


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


@pytest.fixture
def git_repo(repo: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Repo dựng tay đã commit; manifest nằm ở `results/` (ngoài gói)."""
    _git(repo, "init", "-q")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "add", "-A")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "gói")
    (repo / "results").mkdir()
    monkeypatch.setattr(fr, "REPO", repo)
    monkeypatch.setattr(fr, "HERE", repo / "results")
    return repo


def test_build_refuses_dirty_or_uncommitted_pack(git_repo: Path) -> None:
    (git_repo / "doc.md").write_text("sửa chưa commit", "utf-8")
    with pytest.raises(fr.FreezeError, match="chưa commit"):
        fr.build(git_repo, base="HEAD")
    _git(git_repo, "checkout", "--", "doc.md")
    (git_repo / "pack/new.json").write_text("{}", "utf-8")
    with pytest.raises(fr.FreezeError, match="chưa commit"):
        fr.build(git_repo, base="HEAD")


def test_v2_flow_as_documented(git_repo: Path, tmp_path: Path) -> None:
    """Đúng lệnh của README: build v1, đổi một file, build v2 kèm changelog, check chọn v2."""
    assert fr.main(["build"]) == 0
    v1 = git_repo / "results" / "final-results-v1.json"
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=git_repo, capture_output=True, text=True
    ).stdout.strip()
    assert json.loads(v1.read_text("utf-8"))["source_commit"] == head
    assert fr.main(["check", "--hashes-only"]) == 0
    (git_repo / "doc.md").write_text("tài liệu sửa câu chữ", "utf-8")
    _git(git_repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "sửa")
    assert fr.main(["check", "--hashes-only"]) == 1
    changelog = tmp_path / "thay-doi.json"
    entry = {
        "file": "doc.md",
        "reason": "sửa câu chữ",
        "numbers_changed": False,
        "previous_version": "final-results-v1",
    }
    changelog.write_text(json.dumps([entry]), "utf-8")
    command = ["build", "--version", "final-results-v2", "--changelog", str(changelog)]
    assert fr.main(command) == 0
    assert fr.latest_manifest(git_repo / "results").name == "final-results-v2.json"
    assert fr.main(["check", "--hashes-only"]) == 0
    assert fr.main(["check", "--hashes-only", "--manifest", str(v1)]) == 1


@pytest.mark.parametrize(
    "changelog",
    [[], [{"file": "doc.md"}], {"file": "doc.md"}],
)
def test_v2_changelog_must_be_complete(changelog: object) -> None:
    with pytest.raises(fr.FreezeError, match="changelog"):
        fr.validate_changelog("final-results-v2", changelog)


def test_build_refuses_empty_base_and_wrong_file_name(git_repo: Path) -> None:
    assert fr.main(["build", "--base", ""]) == 1
    other = git_repo / "results" / "khac.json"
    assert fr.main(["build", "--manifest", str(other)]) == 1
    assert not other.exists()
    assert not (git_repo / "results" / "final-results-v1.json").exists()


def test_build_refuses_to_overwrite_existing_version(tmp_path: Path) -> None:
    target = tmp_path / "final-results-v1.json"
    target.write_text("{}", "utf-8")
    assert fr.main(["build", "--manifest", str(target)]) == 1
    assert target.read_text("utf-8") == "{}"


def test_build_after_v1_requires_changelog(tmp_path: Path) -> None:
    target = tmp_path / "final-results-v2.json"
    assert fr.main(["build", "--manifest", str(target), "--version", "final-results-v2"]) == 1
    assert not target.exists()


def test_check_exits_nonzero_on_mismatch(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = _manifest(repo)
    path = tmp_path / "m.json"
    path.write_text(json.dumps(manifest), "utf-8")
    monkeypatch.setattr(fr, "REPO", repo)
    assert fr.main(["check", "--manifest", str(path), "--hashes-only"]) == 0
    (repo / "pack/a.json").write_text('{"x": 1}', "utf-8")
    assert fr.main(["check", "--manifest", str(path), "--hashes-only"]) == 1


def test_committed_manifest_matches_repository() -> None:
    """Gói đã đóng băng khớp checkout hiện tại (chỉ sha256; lệnh kiểm bảng chạy bằng `check`)."""
    manifest = json.loads((HERE / f"{fr.VERSION}.json").read_text("utf-8"))
    assert manifest["directories"] == list(fr.DIRECTORIES)
    assert fr.check_hashes(fr.REPO, manifest) == []


def test_failing_document_check_is_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    commands = [
        ("ok", [sys.executable, "-c", "pass"], tmp_path),
        ("hỏng", [sys.executable, "-c", "import sys; print('bảng lệch'); sys.exit(1)"], tmp_path),
    ]
    monkeypatch.setattr(fr, "document_commands", lambda work: commands)
    assert fr.check_documents(tmp_path) == ["hỏng thoát 1: bảng lệch"]
