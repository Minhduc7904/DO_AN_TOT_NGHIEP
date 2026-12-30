"""Chép dữ liệu mẫu từ thư mục pipeline của final test (ngoài Git) vào `sample-data/`.

    uv run python scripts/copy_sample_data.py --source ~/DATN/final-analysis-v1/work/pipeline

Chỉ chép file mà incident-viewer đọc; không chép telemetry thô. Mỗi file chép ra được so sha256 với
`files_sha256` của `pipeline-manifest.json`, nên bản mẫu đúng là output của pipeline final test.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

ANALYSIS = "rq4-full"
#: Lý do chọn từng run: docs/processed/plan/incident-viewer-plan-v1.md mục 4.3.
RUNS = (
    "test-c2-normal-mixed-s3001-20261202t185200z",
    "test-c3-normal-mixed-s3001-20261202t195552z",
    "test-c4-normal-mixed-s3002-20261203t011237z",
    "test-c6-normal-mixed-s3003-20261203t065726z",
    "test-healthy-normal-mixed-s3005-20261203t075830z",
)
PATTERNS = (
    "summary.json",
    "telemetry/quality-report.json",
    "telemetry/features-w30/anomalies/incidents-fused.json",
    "telemetry/features-w30/anomalies/anomalies-fused.parquet",
    "results/rca-engine/test-*/*.json",
    "results/rca-engine/graphs/test-*/*.json",
)
TARGET = Path(__file__).resolve().parent.parent / "sample-data"


def copy_run(source: Path, target: Path) -> int:
    manifest = json.loads((source / "pipeline-manifest.json").read_bytes())
    files = sorted(path for pattern in PATTERNS for path in source.glob(pattern))
    for path in files:
        relative = path.relative_to(source).as_posix()
        if hashlib.sha256(path.read_bytes()).hexdigest() != manifest["files_sha256"][relative]:
            raise SystemExit(f"sha256 của {path} khác pipeline-manifest.json")
    for path in [source / "pipeline-manifest.json", *files]:
        destination = target / path.relative_to(source)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
    return len(files) + 1


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, required=True)
    source = parser.parse_args().source.expanduser()
    for run_id in RUNS:
        count = copy_run(source / run_id / ANALYSIS, TARGET / run_id / ANALYSIS)
        print(f"{run_id}: {count} file")


if __name__ == "__main__":
    main()
