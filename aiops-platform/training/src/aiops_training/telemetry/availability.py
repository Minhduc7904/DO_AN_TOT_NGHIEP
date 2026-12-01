"""Modality nào của một artifact telemetry dùng được (dùng chung cho graph, engine và baseline RCA).

Một modality không dùng được khi `modality_availability` của manifest là `missing`, `error` hoặc
`filtered_by_degradation` (artifact suy giảm E3, `telemetry/degradation.py`), hoặc file của nó
vắng mặt. Khi đó phương pháp RCA bỏ luật của modality đó (không điền 0) và ghi modality vào kết quả
(`rca_coverage`, evaluation-protocol-v1 mục 8.2, 13.2). Artifact đầy đủ có cả ba file nên mọi nhánh
xử lý thiếu không chạy, kết quả không đổi.
"""

from __future__ import annotations

import json
from pathlib import Path

MODALITY_FILES = {"metrics": "metrics.parquet", "traces": "spans.parquet", "logs": "logs.parquet"}
#: `modality_availability` làm modality không dùng được (`error` như `quality.py`).
UNAVAILABLE = frozenset({"missing", "filtered_by_degradation", "error"})
#: Cờ của log trỏ tới trace đã bị `trace_keep` bỏ: `trace_id` của log không còn là tham chiếu mở.
DROPPED_TRACE_FLAG = "trace_dropped_by_degradation"


def availability(telemetry_dir: Path) -> dict[str, str]:
    path = telemetry_dir / "manifest.json"
    if not path.is_file():
        return {}
    return dict(json.loads(path.read_text(encoding="utf-8")).get("modality_availability") or {})


def unavailable_modalities(telemetry_dir: Path) -> list[str]:
    """Modality không dùng được, theo thứ tự metrics, traces, logs."""
    states = availability(telemetry_dir)
    return [
        modality
        for modality, name in MODALITY_FILES.items()
        if states.get(modality) in UNAVAILABLE or not (telemetry_dir / name).is_file()
    ]
