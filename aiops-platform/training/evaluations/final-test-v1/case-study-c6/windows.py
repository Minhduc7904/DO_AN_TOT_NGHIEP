"""Bảng cửa sổ `fused` trong cửa sổ phân tích của incident C6 (task-06 tuần 20).

    cd aiops-platform/training
    uv run --frozen python evaluations/final-test-v1/case-study-c6/windows.py

Đọc `files/rq4-full/anomalies-fused.parquet` (cần `pyarrow` của môi trường training) và
`files/rq4-full/rca-engine.json` (cửa sổ phân tích), ghi `out/windows.md`: mọi cửa sổ vượt
ngưỡng hoặc im lặng bắt đầu trong `[window.start, window.end)`, kèm candidate nhận cửa sổ theo
luật quy của engine (`attribute` trong `rca/baselines.py` tại `599f9a0`):
- cửa sổ của một candidate thuộc chính nó;
- cửa sổ `gateway` thuộc candidate phía sau khi `top_key` là cạnh `edge.*@gateway|<identity>`,
  quy theo `configs/owner-map-v1.json`;
- còn lại là triệu chứng của `gateway`.
Không gọi code của engine.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
FILES = HERE / "files" / "rq4-full"
OWNER_MAP = HERE.parents[2] / "configs" / "owner-map-v1.json"


def parse(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def owner_of_gateway_edge(identity: str, owner_map: dict) -> str | None:
    """Candidate của `dependency_identity` mà `gateway` gọi (owner-map.v1)."""
    for suffix in owner_map["auth"]["suffixes"]:
        if identity.endswith(suffix):
            return owner_map["auth"]["candidate"]
    if identity in owner_map["infrastructure"]:
        return owner_map["infrastructure"][identity]["candidate"]
    if identity.startswith("gateway-"):
        return identity.removeprefix("gateway-")
    return None


def escape_pipe(value: str | None) -> str:
    """`|` trong ô bảng Markdown phải thoát, kể cả trong code span (GitHub)."""
    return str(value).replace("|", "\\|")


def attributed(service: str, top_key: str | None, owner_map: dict) -> str:
    if service != "gateway":
        return service
    if top_key and top_key.startswith("edge.") and "@gateway|" in top_key:
        owner = owner_of_gateway_edge(top_key.split("@gateway|", 1)[1], owner_map)
        if owner:
            return owner
    return "gateway (triệu chứng)"


def main() -> int:
    result = json.loads((FILES / "rca-engine.json").read_text(encoding="utf-8"))
    start, end = parse(result["window"]["start"]), parse(result["window"]["end"])
    owner_map = json.loads(OWNER_MAP.read_text(encoding="utf-8"))
    rows = pq.read_table(FILES / "anomalies-fused.parquet").to_pylist()
    picked = sorted(
        (
            row
            for row in rows
            if start <= row["window_start"] < end and (row["flagged"] or row["telemetry_silent"])
        ),
        key=lambda row: (row["window_start"], row["service_name"]),
    )
    lines = [
        f"**Cửa sổ `fused` vượt ngưỡng hoặc im lặng, bắt đầu trong cửa sổ phân tích "
        f"{result['window']['start']}–{result['window']['end']} (rq4-full)**",
        "",
        "| Cửa sổ bắt đầu (UTC) | Service | Điểm | Ngưỡng | Im lặng | `top_key` | Thuộc về |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in picked:
        score = "không" if row["score"] is None else f"{row['score']:.2f}".replace(".", ",")
        threshold = f"{row['threshold']:.3f}".replace(".", ",")
        lines.append(
            f"| {row['window_start']:%H:%M:%S} | `{row['service_name']}` | {score} | {threshold} "
            f"| {'có' if row['telemetry_silent'] else 'không'} | `{escape_pipe(row['top_key'])}` "
            f"| {attributed(row['service_name'], row['top_key'], owner_map)} |"
        )
    lines += [
        "",
        "- Cửa sổ 30 s, bước 15 s. Nguồn: `files/rq4-full/anomalies-fused.parquet`; "
        "cửa sổ phân tích: `window` của `files/rq4-full/rca-engine.json`.",
        '- Cột "Thuộc về" dựng lại theo luật quy cửa sổ của engine; engine không ghi bước này '
        "vào output.",
    ]
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    (out / "windows.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(picked)} cửa sổ → {out / 'windows.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
