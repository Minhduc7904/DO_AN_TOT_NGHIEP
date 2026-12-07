"""Đóng băng gói kết quả final test v1 (task-05 tuần 21). Chỉ dùng thư viện chuẩn.

    python3 freeze_results.py check                 # phiên bản mới nhất: sha256 + kiểm bảng
    python3 freeze_results.py check --hashes-only   # chỉ sha256 (không cần thư mục làm việc)
    python3 freeze_results.py build --version final-results-v2 --changelog thay-doi.json

`check` thoát 0 khi mọi file của gói và mọi tài liệu tham chiếu khớp sha256 của manifest, thư mục
của gói không có file thừa hay thiếu, các dòng ledger của campaign test không đổi, và các lệnh
kiểm bảng của tài liệu kết quả thoát 0. Xem README.md cùng thư mục.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
FINAL = HERE.parent
REPO = HERE.parents[4]
SCHEMA = "final-results-manifest.v1"
VERSION = "final-results-v1"
#: Merge commit freeze của code và config (`frozen_at` của bản đăng ký; worktree freeze).
FROZEN_CODE_COMMIT = "599f9a08f1ee998ffcf60f830a30b72f5c905fc0"
FT = "aiops-platform/training/evaluations/final-test-v1"
ARCH = "docs/processed/architecture"
#: Thư mục của gói: mọi file bên trong (trừ cache Python) vào manifest, và `check` báo file thừa.
DIRECTORIES = (
    f"{FT}/e1",
    f"{FT}/rca",
    f"{FT}/compare",
    f"{FT}/pipeline",
    f"{FT}/sanity",
    f"{FT}/campaign",
    f"{FT}/analysis",
    f"{FT}/report/out",
    f"{FT}/runtime/raw",
    f"{FT}/runtime/summary",
    f"{FT}/case-study-c6/files",
    f"{FT}/case-study-c6/out",
    f"{FT}/error-analysis/out",
)
#: File lẻ của gói: dataset, README mô tả artifact và cách sinh output, tài liệu kết quả.
FILES = (
    "aiops-platform/experiments/datasets/dataset-v1.json",
    f"{FT}/README.md",
    f"{FT}/report/README.md",
    f"{FT}/runtime/README.md",
    f"{FT}/case-study-c6/README.md",
    f"{FT}/case-study-c6/files-sha256.json",
    f"{FT}/error-analysis/README.md",
    f"{ARCH}/final-test-sanity-check-v1.md",
    f"{ARCH}/final-test-detection-report-v1.md",
    f"{ARCH}/final-test-rca-report-v1.md",
    f"{ARCH}/final-test-robustness-ablation-report-v1.md",
    f"{ARCH}/final-test-runtime-report-v1.md",
    f"{ARCH}/final-test-case-study-c6-v1.md",
    f"{ARCH}/final-test-error-analysis-c3-v1.md",
    f"{ARCH}/final-test-error-analysis-c2-c4-c6-v1.md",
    f"{ARCH}/final-test-findings-v1.md",
)
#: Tài liệu kết quả dựa vào hoặc đặt cạnh (đã freeze hoặc có trước test). Không thuộc gói, nhưng
#: `check` vẫn kiểm sha256 để biết nguồn được trích không đổi.
REFERENCES = (
    f"{ARCH}/final-test-preregistration-v1.md",
    f"{ARCH}/evaluation-protocol-v1.md",
    "aiops-platform/experiments/freeze/final-test-freeze-v1.json",
    f"{ARCH}/dataset-v1.md",
    f"{ARCH}/detection-validation-report-v1.md",
    f"{ARCH}/rca-engine-validation-report-v1.md",
    f"{ARCH}/rca-baseline-validation-report-v1.md",
    f"{ARCH}/rca-mvp-pilot-report-v1.md",
    f"{ARCH}/workload-realism-report-v1.md",
    f"{ARCH}/workload-realism-criteria-v2.md",
    "aiops-platform/training/evaluations/e3-pilot-dryrun-v1/README.md",
)
#: Script của lệnh kiểm bảng (ngoài gói, viết sau `599f9a0`): băm để một script bị sửa cho
#: "luôn đạt" cũng làm `check` lỗi.
TOOLS = (
    f"{FT}/report/render.py",
    *(
        f"{FT}/report/ftreport/{name}.py"
        for name in (
            "__init__",
            "build",
            "figures",
            "fmt",
            "load",
            "model",
            "svg",
            "tables_e1",
            "tables_e3e5",
            "tables_rca",
            "tables_realism",
        )
    ),
    f"{FT}/runtime/summarize.py",
    f"{FT}/case-study-c6/collect.py",
    f"{FT}/error-analysis/c3_tables.py",
    f"{FT}/error-analysis/c246_tables.py",
)
#: Ledger dùng chung còn được ghi thêm sau này; chỉ băm các dòng của run test. Lọc theo tiền tố
#: `run_id` vì dòng `run.finished` không có trường `split`.
LEDGER = "aiops-platform/experiments/ledger.jsonl"
LEDGER_SELECTOR = "run_id bắt đầu bằng test-"
SKIP_PARTS = {"__pycache__", ".pytest_cache"}
#: Khóa bắt buộc của mỗi mục changelog (từ v2).
CHANGELOG_KEYS = {"file", "reason", "numbers_changed", "previous_version"}


class FreezeError(Exception):
    pass


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def directory_files(repo: Path, directory: str) -> list[str]:
    root = repo / directory
    if not root.is_dir():
        raise FreezeError(f"thiếu thư mục {directory}")
    return sorted(
        path.relative_to(repo).as_posix()
        for path in root.rglob("*")
        if path.is_file()
        and not SKIP_PARTS & set(path.relative_to(root).parts)
        and path.suffix != ".pyc"
    )


def pack_files(repo: Path) -> list[str]:
    files = [rel for directory in DIRECTORIES for rel in directory_files(repo, directory)]
    files += list(FILES)
    if len(set(files)) != len(files):
        raise FreezeError("một file nằm hai lần trong ranh giới gói")
    return sorted(files)


def ledger_digest(repo: Path, path: str | None = None) -> dict[str, Any]:
    path = path or LEDGER
    lines = [
        line
        for line in (repo / path).read_text("utf-8").splitlines()
        if line.strip() and str(json.loads(line).get("run_id", "")).startswith("test-")
    ]
    if not lines:
        raise FreezeError(f"{path}: không có dòng nào của run test")
    digest = hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()
    runs = sorted({json.loads(line)["run_id"] for line in lines})
    return {
        "path": path,
        "selector": LEDGER_SELECTOR,
        "lines": len(lines),
        "run_ids": runs,
        "sha256": digest,
    }


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()


def clean_against(repo: Path, base: str, paths: list[str]) -> str:
    """Commit của `base`; dừng nếu file nào của gói khác `base` hoặc chưa commit."""
    commit = _git(repo, "rev-parse", base)
    diff = _git(repo, "diff", "--name-only", commit, "--", *paths)
    status = _git(repo, "status", "--porcelain", "--untracked-files=all", "--", *paths)
    if diff or status:
        raise FreezeError(
            f"file của gói khác {base} ({commit[:7]}) hoặc chưa commit:\n{diff}{status}"
        )
    return commit


def build(
    repo: Path,
    base: str | None = "HEAD",
    version: str = VERSION,
    changelog: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    files = pack_files(repo)
    missing = [rel for rel in [*files, *REFERENCES, *TOOLS] if not (repo / rel).is_file()]
    if missing:
        raise FreezeError(f"thiếu file: {missing}")
    source = clean_against(repo, base, [*files, *REFERENCES, *TOOLS]) if base else None
    main = None
    if base:
        try:
            main = _git(repo, "rev-parse", "--verify", "origin/main")
        except subprocess.CalledProcessError:
            main = None
    return {
        "schema": SCHEMA,
        "version": version,
        "created_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_commit": source,
        "main_at_freeze": main,
        "frozen_code_commit": FROZEN_CODE_COMMIT,
        "note": "Gói kết quả final test v1: số liệu của báo cáo đồ án chỉ lấy từ các file này. "
        "Đổi bất kỳ file nào (kể cả câu chữ) thì ra manifest phiên bản mới kèm changelog; "
        "không sửa manifest cũ. Xem README.md cùng thư mục.",
        "changelog": changelog or [],
        "directories": list(DIRECTORIES),
        "files": {rel: sha256(repo / rel) for rel in files},
        "references": {rel: sha256(repo / rel) for rel in REFERENCES},
        "tools": {rel: sha256(repo / rel) for rel in TOOLS},
        "ledger": ledger_digest(repo),
        "external": {
            "predictions": f"{FT}/pipeline/predictions-sha256.json",
            "note": "Prediction và thư mục làm việc ngoài Git (~/DATN/final-analysis-v1/work) "
            "vào gói qua sha256 đã ghi trong predictions-sha256.json, không chép.",
        },
    }


def check_hashes(repo: Path, manifest: dict[str, Any]) -> list[str]:
    errors = []
    for group in ("files", "references", "tools"):
        for rel, digest in manifest[group].items():
            path = repo / rel
            if not path.is_file():
                errors.append(f"thiếu: {rel}")
            elif sha256(path) != digest:
                errors.append(f"lệch sha256: {rel}")
    listed = set(manifest["files"])
    for directory in manifest["directories"]:
        try:
            present = directory_files(repo, directory)
        except FreezeError as error:
            errors.append(str(error))
            continue
        errors += [f"file thừa trong gói: {rel}" for rel in present if rel not in listed]
    recorded = manifest["ledger"]
    try:
        ledger = ledger_digest(repo, recorded["path"])
    except FreezeError as error:
        errors.append(str(error))
    else:
        added = sorted(set(ledger["run_ids"]) - set(recorded["run_ids"]))
        removed = sorted(set(recorded["run_ids"]) - set(ledger["run_ids"]))
        if added or removed:
            errors.append(f"run test trong ledger đổi: thêm {added}, mất {removed}")
        elif (ledger["lines"], ledger["sha256"]) != (recorded["lines"], recorded["sha256"]):
            errors.append(f"lệch dòng ledger của run test: {recorded['path']}")
    return errors


def latest_manifest(directory: Path | None = None) -> Path:
    """Manifest có số phiên bản lớn nhất (`final-results-v<n>.json`)."""
    directory = directory or HERE
    found = {}
    for path in directory.glob("final-results-v*.json"):
        number = path.stem.removeprefix("final-results-v")
        if number.isdigit():
            found[int(number)] = path
    if not found:
        raise FreezeError(f"không có manifest final-results-v*.json trong {directory}")
    return found[max(found)]


def validate_changelog(version: str, changelog: Any) -> list[dict[str, Any]]:
    if version == VERSION:
        if changelog:
            raise FreezeError(f"{VERSION} không có changelog")
        return []
    if not isinstance(changelog, list) or not changelog:
        raise FreezeError("phiên bản sau v1 cần changelog là danh sách không rỗng")
    for entry in changelog:
        if not isinstance(entry, dict) or CHANGELOG_KEYS - set(entry):
            raise FreezeError(f"mỗi mục changelog cần đủ khóa {sorted(CHANGELOG_KEYS)}")
    return changelog


def document_commands(work: Path) -> list[tuple[str, list[str], Path]]:
    py = sys.executable
    arch = REPO / ARCH
    return [
        (
            "render.py check",
            [
                py,
                "render.py",
                "check",
                *(
                    str(arch / f"final-test-{name}-v1.md")
                    for name in ("detection-report", "rca-report", "robustness-ablation-report")
                ),
                str(arch / "final-test-findings-v1.md"),
            ],
            FINAL / "report",
        ),
        ("render.py verify", [py, "render.py", "verify"], FINAL / "report"),
        (
            "summarize.py --check",
            [
                py,
                "summarize.py",
                "--work",
                str(work),
                "--check",
                str(arch / "final-test-runtime-report-v1.md"),
            ],
            FINAL / "runtime",
        ),
        ("collect.py --verify", [py, "collect.py", "--verify"], FINAL / "case-study-c6"),
        (
            "c3_tables.py --check",
            [py, "c3_tables.py", "--check", str(arch / "final-test-error-analysis-c3-v1.md")],
            FINAL / "error-analysis",
        ),
        (
            "c246_tables.py --check",
            [
                py,
                "c246_tables.py",
                "--check",
                str(arch / "final-test-error-analysis-c2-c4-c6-v1.md"),
            ],
            FINAL / "error-analysis",
        ),
    ]


def check_documents(work: Path) -> list[str]:
    errors = []
    for name, command, cwd in document_commands(work):
        result = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
        if result.returncode != 0:
            tail = (result.stdout + result.stderr).strip().splitlines()[-3:]
            errors.append(f"{name} thoát {result.returncode}: {' | '.join(tail)}")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("command", choices=("build", "check"))
    parser.add_argument(
        "--manifest",
        type=Path,
        help="check: mặc định manifest mới nhất; build: mặc định <phiên bản>.json cùng thư mục",
    )
    parser.add_argument("--version", default=VERSION, help="build: phiên bản manifest")
    parser.add_argument(
        "--base", default="HEAD", help="build: commit chứa đúng nội dung gói (đã commit, sạch)"
    )
    parser.add_argument(
        "--changelog", type=Path, help="build: JSON danh sách thay đổi (bắt buộc từ v2)"
    )
    parser.add_argument("--work", type=Path, default=Path.home() / "DATN/final-analysis-v1/work")
    parser.add_argument("--hashes-only", action="store_true", help="check: bỏ lệnh kiểm bảng")
    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            target = args.manifest or HERE / f"{args.version}.json"
            args.manifest = target
            if target.name != f"{args.version}.json":
                raise FreezeError(f"tên file manifest phải là {args.version}.json")
            if not args.version.removeprefix("final-results-v").isdigit():
                raise FreezeError("phiên bản phải có dạng final-results-v<số>")
            if target.exists():
                raise FreezeError(f"{target.name} đã có; không ghi đè phiên bản cũ")
            if not args.base:
                raise FreezeError("--base không được rỗng: gói phải trùng một commit sạch")
            changelog = json.loads(args.changelog.read_text("utf-8")) if args.changelog else None
            changelog = validate_changelog(args.version, changelog)
            manifest = build(REPO, args.base, args.version, changelog)
            args.manifest.write_text(
                json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
            )
            print(json.dumps({"written": args.manifest.name, "files": len(manifest["files"])}))
            return 0
        manifest = json.loads((args.manifest or latest_manifest()).read_text("utf-8"))
        errors = check_hashes(REPO, manifest)
        if not args.hashes_only:
            errors += check_documents(args.work)
    except FreezeError as error:
        print(f"Lỗi: {error}", file=sys.stderr)
        return 1
    print(
        json.dumps(
            {
                "manifest": manifest["version"],
                "files": len(manifest["files"]),
                "references": len(manifest["references"]),
                "tools": len(manifest["tools"]),
                "documents_checked": not args.hashes_only,
                "errors": errors,
            },
            ensure_ascii=False,
            indent=1,
        )
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
