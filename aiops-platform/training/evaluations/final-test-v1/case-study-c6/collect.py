"""Chép nguyên file của case study C6 từ thư mục làm việc và kiểm sha256 (task-06 tuần 20).

    python3 collect.py [--work ~/DATN/final-analysis-v1/work]   # chép vào files/, rồi kiểm
    python3 collect.py --verify                                  # chỉ kiểm bản đã chép

Mỗi file được kiểm với một nguồn đã commit, không với chính nó:
- kết quả RCA và graph: `pipeline/predictions-sha256.json` (index của task-06 tuần 19);
- ground truth: `lineage.run_ground_truth_ref` của `rca/rq4-full/detection.json`;
- `anomalies-fused.parquet` của `rq4-full`: `model.inputs.anomalies_sha256` của
  `rca/rq4-full/rca-engine.json`.
File chép vào `files/<điều kiện>/<tên ngắn>` (không giữ thư mục `results/` của work, vì
`results/` bị `.gitignore` của project bỏ qua); `files-sha256.json` ghi đường dẫn gốc của từng file.
Incident record `fused` không chép: bản đã commit ở `final-test-v1/pipeline/<run>/<điều kiện>/`
được kiểm với `lineage.incident_artifact_ref` của `rca/<điều kiện>/detection.json`.
Chỉ thư viện chuẩn. Mã thoát 0 khi mọi file khớp.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FINAL = HERE.parent
FILES = HERE / "files"
RUN = "test-c6-normal-mixed-s3001-20261202t220113z"
SLOT = "test-c6-normal-mixed-r2"
INCIDENT = "inc-1db6987f07e74c9a"
CONDITIONS = ("rq4-full", "rq4-trace-keep10", "rq4-drop-t")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_entry(artifact: Path) -> dict:
    data = json.loads(artifact.read_text(encoding="utf-8"))
    return next(run for run in data["runs"] if run["run_id"] == RUN)


def local_name(rel: str) -> str:
    """Tên trong `files/` của một đường dẫn tương đối với `work/`."""
    if rel.startswith("runs/"):
        return "ground-truth.json"
    condition = rel.split("/")[2]
    if "/results/rca-engine/graphs/" in rel:
        name = "rca-engine-graph.json"
    elif "/results/rca-engine/" in rel:
        name = "rca-engine.json"
    elif "/results/base-manual-auto/" in rel:
        name = "base-manual-auto.json"
    else:
        name = rel.rsplit("/", 1)[1]
    return f"{condition}/{name}"


def expected() -> dict[str, tuple[str, str]]:
    """Đường dẫn tương đối với `work/` → (sha256 mong đợi, nguồn của sha256)."""
    index = json.loads((FINAL / "pipeline/predictions-sha256.json").read_text(encoding="utf-8"))
    files = index["files"]
    result: dict[str, tuple[str, str]] = {}
    for condition in CONDITIONS:
        base = f"pipeline/{RUN}/{condition}"
        for rel in (
            f"{base}/results/rca-engine/{RUN}/{INCIDENT}.json",
            f"{base}/results/base-manual-auto/{RUN}/{INCIDENT}.json",
            f"{base}/results/rca-engine/graphs/{RUN}/{INCIDENT}.json",
        ):
            if rel in files:
                result[rel] = (files[rel], "pipeline/predictions-sha256.json")
            elif "/graphs/" not in rel:
                raise SystemExit(f"index thiếu {rel}")
    detection = run_entry(FINAL / "rca/rq4-full/detection.json")
    result[f"runs/{RUN}/ground-truth.json"] = (
        detection["lineage"]["run_ground_truth_ref"]["sha256"],
        "rca/rq4-full/detection.json#lineage.run_ground_truth_ref",
    )
    engine = run_entry(FINAL / "rca/rq4-full/rca-engine.json")
    result[f"pipeline/{RUN}/rq4-full/telemetry/features-w30/anomalies/anomalies-fused.parquet"] = (
        engine["model"]["inputs"]["anomalies_sha256"],
        "rca/rq4-full/rca-engine.json#model.inputs.anomalies_sha256",
    )
    return result


def committed_incidents() -> list[str]:
    """Kiểm incident record `fused` đã commit của mỗi điều kiện; trả danh sách lỗi."""
    errors = []
    for condition in CONDITIONS:
        detection = run_entry(FINAL / f"rca/{condition}/detection.json")
        if detection["matched_incident_id"] != INCIDENT:
            errors.append(f"{condition}: incident matched là {detection['matched_incident_id']}")
        path = FINAL / "pipeline" / RUN / condition / "incidents-fused.json"
        if sha256(path) != detection["lineage"]["incident_artifact_ref"]["sha256"]:
            errors.append(f"lệch sha256: {path.relative_to(FINAL)}")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--work", type=Path, default=Path.home() / "DATN/final-analysis-v1/work")
    parser.add_argument("--verify", action="store_true", help="chỉ kiểm bản đã chép trong files/")
    args = parser.parse_args(argv)

    wanted = expected()
    if not args.verify:
        for rel in wanted:
            target = FILES / local_name(rel)
            target.parent.mkdir(parents=True, exist_ok=True)
            # resolve(): predictions/ của work là symlink; chép nội dung file thật.
            shutil.copyfile((args.work / rel).resolve(), target)

    errors = committed_incidents()
    manifest = {"run_id": RUN, "slot_id": SLOT, "incident_id": INCIDENT, "files": {}}
    for rel, (digest, source) in sorted(wanted.items()):
        path = FILES / local_name(rel)
        if not path.is_file():
            errors.append(f"thiếu {rel}")
            continue
        actual = sha256(path)
        if actual != digest:
            errors.append(f"lệch sha256: {rel}")
        manifest["files"][local_name(rel)] = {
            "source": rel,
            "sha256": actual,
            "verified_against": source,
        }
    extra = (
        sorted(str(path.relative_to(FILES)) for path in FILES.rglob("*") if path.is_file())
        if FILES.is_dir()
        else []
    )
    local = {local_name(rel) for rel in wanted}
    errors += [f"file thừa: {rel}" for rel in extra if rel not in local]
    text = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    target = HERE / "files-sha256.json"
    if args.verify:
        if not target.is_file() or target.read_text(encoding="utf-8") != text:
            errors.append("files-sha256.json khác danh sách dựng lại")
    elif not errors:
        target.write_text(text, encoding="utf-8")
    for error in errors:
        print(f"lỗi: {error}", file=sys.stderr)
    print(
        f"{len(wanted)} file chép, {len(CONDITIONS)} incident record đã commit, {len(errors)} lỗi"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
