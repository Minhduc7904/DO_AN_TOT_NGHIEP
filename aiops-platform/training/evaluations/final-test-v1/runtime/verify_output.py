"""Bước kiểm 2 (luật đo task-05 tuần 20): output một lần đo trùng nội dung bản tham chiếu.

    python3 verify_output.py <work/pipeline/<run>/rq4-full> <out/<lần>/<run>/rq4-full>

Dùng `compare()` của `analysis/compare_rerun.py` (tuần 19): trùng byte, hoặc trùng nội dung sau khi
bỏ trường thời gian, sha256 và ID suy từ mốc thời gian. Trường còn khác chỉ được là số đo thời
gian/bộ nhớ của chính lần chạy (`TIMING_FIELDS`); file chỉ có ở bản tham chiếu chỉ được là file của
bước sau `analyze` (`REFERENCE_ONLY`). In JSON; thoát 1 khi lệch.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis"))

from compare_rerun import compare  # noqa: E402

#: Số đo thời gian, bộ nhớ ghi trong output (`timings.jsonl`, manifest), khác nhau mỗi lần chạy.
TIMING_FIELDS = {"T_base_seconds", "matrix_seconds", "max_rss_mb"}
#: File chỉ có ở bản tham chiếu: `final-analysis.sh prepare` sinh chúng sau `analyze`, trong vòng
#: `for d in static robust_z iforest` (incident của static, anomaly và incident của robust z,
#: Isolation Forest). Lần đo chỉ chạy `analyze` nên không có.
REFERENCE_ONLY = {
    f"telemetry/features-w30/anomalies/{name}"
    for name in (
        "incidents-static.json",
        "anomalies-robust_z.json",
        "anomalies-robust_z.parquet",
        "incidents-robust_z.json",
        "anomalies-iforest.json",
        "anomalies-iforest.parquet",
        "incidents-iforest.json",
    )
}


def leaf(field: str) -> str:
    return field.rstrip("[]").rsplit("/", 1)[-1].rstrip("[]")


def main() -> int:
    reference, measured = Path(sys.argv[1]), Path(sys.argv[2])
    result = compare(reference, measured)
    unexpected = {
        rel: fields
        for rel, fields in result["different_fields"].items()
        if any(leaf(field) not in TIMING_FIELDS for field in fields)
    }
    result["unexpected_fields"] = unexpected
    result["unexpected_only_old"] = sorted(set(result["only_old"]) - REFERENCE_ONLY)
    result["ok"] = (
        not result["unexpected_only_old"] and not result["only_new"] and not unexpected
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
