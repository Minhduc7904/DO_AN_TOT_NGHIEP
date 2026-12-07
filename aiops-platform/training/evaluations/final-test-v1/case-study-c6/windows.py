"""Bảng cửa sổ `fused` mà engine thấy cho incident C6 (task-06 tuần 20).

    cd aiops-platform/training
    uv run --frozen python evaluations/final-test-v1/case-study-c6/windows.py

Đọc `files/rq4-full/anomalies-fused.parquet` (cần `pyarrow` của môi trường training),
`files/rq4-full/rca-engine.json` (cửa sổ phân tích, danh sách candidate) và
`configs/owner-map-v1.json`; ghi `out/windows.md`. Không import code của engine; hai luật dưới
chép lại từ code tại `599f9a0`:
- lọc cửa sổ như `window_rows` (`rca/baselines.py`): không thuộc warmup, bắt đầu không sớm hơn
  `window.start`, kết thúc không muộn hơn `window.end` (`detected_at`);
- quy cửa sổ như `attribute` (`rca/baselines.py`): cửa sổ của một candidate thuộc chính nó;
  cửa sổ `gateway` thuộc candidate phía sau khi `top_key` là cạnh `edge.*@gateway|<identity>` và
  `OwnerMap.resolve` (`graph/ownership.py`) cho identity đó một candidate; còn lại không quy được
  (với `gateway`: triệu chứng của chính `gateway`).
Bảng chỉ in cửa sổ vượt ngưỡng (`flagged`) hoặc im lặng.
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


class OwnerMap:
    """Bản chép `OwnerMap.canonical` và `OwnerMap.resolve(...).candidate` của owner-map.v1."""

    def __init__(self, data: dict, candidates: list[str]) -> None:
        self.data = data
        self.candidates = set(candidates)
        self.runtimes = self.candidates | {"gateway"}
        self.aliases = {
            (alias["caller"], alias["identity"]): alias["canonical"]
            for alias in data.get("caller_aliases", [])
        }

    def candidate(self, identity: str, caller: str) -> str | None:
        identity = self.aliases.get((caller, identity), identity)
        infra = self.data["infrastructure"].get(identity)
        if infra is not None:
            return infra["candidate"]
        for suffix in self.data["auth"]["suffixes"]:
            if identity.endswith(suffix) and identity[: -len(suffix)] in self.runtimes:
                return self.data["auth"]["candidate"]
        splits = [
            (identity[:index], identity[index + 1 :])
            for index, char in enumerate(identity)
            if char == "-"
            and identity[:index] in self.runtimes
            and identity[index + 1 :] in self.runtimes
        ]
        if len(splits) == 1 and splits[0][1] in self.candidates:
            return splits[0][1]
        return None


def attributed(service: str, top_key: str | None, owners: OwnerMap) -> str:
    if service in owners.candidates:
        return service
    if service == "gateway":
        signal, _, entity = (top_key or "").partition("@")
        if signal.startswith("edge.") and "|" in entity:
            caller, identity = entity.split("|", 1)
            if caller == "gateway":
                owner = owners.candidate(identity, "gateway")
                if owner:
                    return owner
        return "gateway (triệu chứng)"
    return "không quy được"


def escape_pipe(value: str | None) -> str:
    """`|` trong ô bảng Markdown phải thoát, kể cả trong code span (GitHub)."""
    return str(value).replace("|", "\\|")


def main() -> int:
    result = json.loads((FILES / "rca-engine.json").read_text(encoding="utf-8"))
    start, end = parse(result["window"]["start"]), parse(result["window"]["end"])
    candidates = [item["service"] for item in result["diagnostics"]["order"]]
    owners = OwnerMap(json.loads(OWNER_MAP.read_text(encoding="utf-8")), candidates)
    rows = pq.read_table(FILES / "anomalies-fused.parquet").to_pylist()
    picked = sorted(
        (
            row
            for row in rows
            if not row["warmup"]
            and row["window_start"] >= start
            and row["window_end"] <= end
            and (row["flagged"] or row["telemetry_silent"])
        ),
        key=lambda row: (row["window_start"], row["service_name"]),
    )
    lines = [
        f"**Cửa sổ `fused` vượt ngưỡng hoặc im lặng mà engine thấy: bắt đầu từ "
        f"{result['window']['start']}, kết thúc không muộn hơn `detected_at` "
        f"{result['window']['end']} (rq4-full)**",
        "",
        "| Cửa sổ (UTC) | Service | Điểm | Ngưỡng | Im lặng | `top_key` | Thuộc về |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in picked:
        score = "không" if row["score"] is None else f"{row['score']:.2f}".replace(".", ",")
        threshold = f"{row['threshold']:.3f}".replace(".", ",")
        lines.append(
            f"| {row['window_start']:%H:%M:%S}–{row['window_end']:%H:%M:%S} "
            f"| `{row['service_name']}` | {score} | {threshold} "
            f"| {'có' if row['telemetry_silent'] else 'không'} | `{escape_pipe(row['top_key'])}` "
            f"| {attributed(row['service_name'], row['top_key'], owners)} |"
        )
    lines += [
        "",
        "- Cửa sổ 30 s, bước 15 s. Nguồn: `files/rq4-full/anomalies-fused.parquet`; "
        "cửa sổ phân tích: `window` của `files/rq4-full/rca-engine.json`.",
        '- Cột "Thuộc về" dựng lại bằng luật quy cửa sổ của engine (chép trong `windows.py`); '
        "engine không ghi bước này vào output.",
    ]
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    (out / "windows.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(picked)} cửa sổ → {out / 'windows.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
