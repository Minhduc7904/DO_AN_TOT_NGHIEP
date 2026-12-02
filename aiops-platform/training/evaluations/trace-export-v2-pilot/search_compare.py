"""So phần tìm kiếm trace của export v1 và v2 trên cùng cửa sổ của một run (task-03 tuần 19).

Chạy trong `aiops-platform/training` khi stack của run còn (Tempo giữ dữ liệu 24 giờ):

    uv run python evaluations/trace-export-v2-pilot/search_compare.py <thư mục run>

Chỉ liệt kê trace (không tải); in số truy vấn, số lát chạm giới hạn, số trace ứng viên không nhiễu,
độ phủ ứng viên (÷ `http_reqs` của k6) của từng version và kiểm tập v1 ⊆ tập v2.
"""

import json
import sys
from pathlib import Path

import httpx

from aiops_training.telemetry.adapters.tempo import (
    NOISE_TRACE_ROOT_NAMES,
    TempoAdapter,
    TempoExportOptions,
    TraceExport,
)
from aiops_training.telemetry.window import ExportWindow

run = Path(sys.argv[1])
window = ExportWindow.from_k6_summary(run / "workload" / "k6-summary.json", grace_seconds=30)
requests = json.loads((run / "workload" / "workload-manifest.json").read_text())["http_reqs"]
found = {}
with httpx.Client(timeout=60) as client:
    adapter = TempoAdapter(client, "http://127.0.0.1:3200")
    for name, options in (
        ("v1", TempoExportOptions(max_search_limit=0)),
        ("v2", TempoExportOptions()),
    ):
        stats = TraceExport()
        refs = adapter.list_traces(window, options, stats)
        kept = [ref for ref in refs if ref.root_name not in NOISE_TRACE_ROOT_NAMES]
        found[name] = {ref.trace_id for ref in kept}
        print(
            json.dumps(
                {
                    "version": options.export_version,
                    "search_queries": stats.search_queries,
                    "search_limit_retries": stats.search_limit_retries,
                    "search_limit_hit": stats.search_limit_hit,
                    "candidates": len(refs),
                    "non_noise": len(kept),
                    "coverage": round(len(kept) / requests, 4),
                }
            )
        )
print(
    json.dumps(
        {
            "v1_subset_of_v2": found["v1"] <= found["v2"],
            "extra_in_v2": len(found["v2"] - found["v1"]),
        }
    )
)
