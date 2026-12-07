"""Test của `freeze_results.py` (task-05 tuần 21). Chạy bằng môi trường của project (cần pytest).

cd aiops-platform/training/evaluations/final-test-v1/results-freeze
uv run --frozen --project ../../.. python -m pytest -p no:cacheprovider tests
"""

from __future__ import annotations

import json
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
    (tmp_path / "ledger.jsonl").write_text(
        "".join(json.dumps(line) + "\n" for line in LEDGER_LINES), "utf-8"
    )
    monkeypatch.setattr(fr, "DIRECTORIES", ("pack",))
    monkeypatch.setattr(fr, "FILES", ("doc.md",))
    monkeypatch.setattr(fr, "REFERENCES", ("ref.md",))
    monkeypatch.setattr(fr, "LEDGER", "ledger.jsonl")
    return tmp_path


def _manifest(repo: Path) -> dict:
    return fr.build(repo, base=None)


def test_manifest_lists_pack_without_python_cache(repo: Path) -> None:
    manifest = _manifest(repo)
    assert sorted(manifest["files"]) == ["doc.md", "pack/a.json", "pack/sub/b.md"]
    assert list(manifest["references"]) == ["ref.md"]
    assert manifest["ledger"]["lines"] == 2
    assert manifest["frozen_code_commit"] == fr.FROZEN_CODE_COMMIT
    assert fr.check_hashes(repo, manifest) == []


def test_modified_file_fails(repo: Path) -> None:
    manifest = _manifest(repo)
    (repo / "pack/sub/b.md").write_text("b sửa", "utf-8")
    assert fr.check_hashes(repo, manifest) == ["lệch sha256: pack/sub/b.md"]


def test_modified_reference_fails(repo: Path) -> None:
    manifest = _manifest(repo)
    (repo / "ref.md").write_text("đã sửa", "utf-8")
    assert fr.check_hashes(repo, manifest) == ["lệch sha256: ref.md"]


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
