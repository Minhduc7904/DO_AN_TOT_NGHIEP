"""Modality nào của một artifact telemetry dùng được (một nguồn cho feature, graph, engine và
baseline RCA).

Một modality không dùng được khi `modality_availability` của manifest là `missing`, `error` hoặc
`filtered_by_degradation` (artifact suy giảm E3, `telemetry/degradation.py`). Khi đó phương pháp RCA
bỏ luật của modality đó (không điền 0) và ghi modality vào `model.inputs.telemetry.
unavailable_modalities` của kết quả (`rca_coverage`, evaluation-protocol-v1 mục 8.2, 13.2).

File vắng mặt mà manifest **không** khai là lỗi của artifact, không phải modality thiếu: hàm
`undeclared_missing` trả các modality đó để caller báo lỗi như trước (riêng log, các phương pháp vốn
coi thiếu file log là không có log). Artifact đầy đủ khai `available`/`truncated` và có đủ file nên
mọi nhánh xử lý thiếu không chạy, kết quả không đổi.
"""

from __future__ import annotations

import json
from pathlib import Path

MODALITY_FILES = {"metrics": "metrics.parquet", "traces": "spans.parquet", "logs": "logs.parquet"}
#: `modality_availability` làm modality không dùng được (`error` như `quality.py`).
UNAVAILABLE = frozenset({"missing", "filtered_by_degradation", "error"})
FILTERED = "filtered_by_degradation"
#: Cờ của log trỏ tới trace đã bị `trace_keep` bỏ: `trace_id` của log không còn là tham chiếu mở.
DROPPED_TRACE_FLAG = "trace_dropped_by_degradation"


def availability(telemetry_dir: Path) -> dict[str, str]:
    path = telemetry_dir / "manifest.json"
    if not path.is_file():
        return {}
    return dict(json.loads(path.read_text(encoding="utf-8")).get("modality_availability") or {})


def is_unavailable(state: str | None) -> bool:
    return state in UNAVAILABLE


def unavailable_modalities(telemetry_dir: Path) -> list[str]:
    """Modality manifest khai không dùng được, theo thứ tự metrics, traces, logs."""
    states = availability(telemetry_dir)
    return [modality for modality in MODALITY_FILES if is_unavailable(states.get(modality))]


def undeclared_missing(telemetry_dir: Path) -> list[str]:
    """Modality vắng file mà manifest không khai không dùng được (artifact hỏng hoặc chép thiếu)."""
    states = availability(telemetry_dir)
    return [
        modality
        for modality, name in MODALITY_FILES.items()
        if not (telemetry_dir / name).is_file() and not is_unavailable(states.get(modality))
    ]
