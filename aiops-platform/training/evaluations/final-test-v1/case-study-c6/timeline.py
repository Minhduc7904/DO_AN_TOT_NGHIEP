"""Hình dòng thời gian của case study C6 (task-06 tuần 20).

    python3 timeline.py        # ghi out/timeline.svg

Chỉ thư viện chuẩn. Mọi mốc đọc từ file đã chép trong `files/`:
- fault: `fault_start`, `fault_end` của `files/ground-truth.json`;
- detector: incident matched trong `final-test-v1/pipeline/<run>/rq4-full/incidents-fused.json`
  (`first_symptom`,
  `estimated_start_time`, `detected_at`, `resolved_at`, các `episodes`);
- engine: `window` của `files/rq4-full/rca-engine.json` (cửa sổ phân tích) và `window` của
  `files/rq4-full/rca-engine-graph.json` (cửa sổ graph 600 s);
- im lặng của `identity`: `first_observed_at` của evidence `telemetry_silent` ở hạng 1.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
FILES = HERE / "files"
RUN = "test-c6-normal-mixed-s3001-20261202t220113z"
INCIDENT = "inc-1db6987f07e74c9a"

WIDTH, LEFT, RIGHT = 900, 210, 30
LANE, TOP = 46, 60
COLORS = {"fault": "#c0392b", "detector": "#2c6fbb", "engine": "#3c8d5a", "muted": "#8a8f98"}


def parse(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def load(name: str) -> dict:
    return json.loads((FILES / name).read_text(encoding="utf-8"))


def main() -> int:
    truth = load("ground-truth.json")
    record = json.loads(
        (HERE.parent / "pipeline" / RUN / "rq4-full" / "incidents-fused.json").read_text(
            encoding="utf-8"
        )
    )
    incident = next(item for item in record["incidents"] if item["incident_id"] == INCIDENT)
    engine = load("rq4-full/rca-engine.json")
    graph = load("rq4-full/rca-engine-graph.json")
    silent = next(
        item["first_observed_at"]
        for item in engine["ranking"][0]["evidence"]
        if item.get("metric") == "telemetry_silent"
    )

    t_start = parse(engine["window"]["start"]) - timedelta(seconds=90)
    t_end = parse(incident["resolved_at"]) + timedelta(seconds=30)
    span = (t_end - t_start).total_seconds()

    def x(value: str | datetime) -> float:
        moment = parse(value) if isinstance(value, str) else value
        return LEFT + (moment - t_start).total_seconds() / span * (WIDTH - LEFT - RIGHT)

    lanes = [
        (
            "Fault (ground truth)",
            [
                (
                    "bar",
                    truth["fault_start"],
                    truth["fault_end"],
                    "fault",
                    f"{truth['fault_intensity']}, "
                    f"{truth['fault_parameters']['fault_duration_s']} s",
                )
            ],
        ),
        (
            "Cửa sổ fused đầu tiên",
            [
                (
                    "bar",
                    incident["first_symptom"]["window_start"],
                    incident["first_symptom"]["window_end"],
                    "muted",
                    incident["first_symptom"]["evidence_key"],
                )
            ],
        ),
    ]
    for episode in incident["episodes"]:
        lanes.append(
            (
                f"Episode {episode['service']}",
                [
                    (
                        "bar",
                        episode["estimated_start_time"],
                        episode["resolved_at"],
                        "detector",
                        episode["evidence_key"],
                    )
                ],
            )
        )
    lanes += [
        (
            "Incident (fused)",
            [
                (
                    "bar",
                    incident["estimated_start_time"],
                    incident["resolved_at"],
                    "detector",
                    "estimated_start → resolved",
                ),
                ("mark", incident["detected_at"], None, "detector", "detected_at"),
            ],
        ),
        (
            "Cửa sổ phân tích của engine",
            [
                (
                    "bar",
                    engine["window"]["start"],
                    engine["window"]["end"],
                    "engine",
                    "evidence, A, T, E, V",
                )
            ],
        ),
        ("identity im lặng", [("mark", silent, None, "fault", "telemetry_silent")]),
    ]

    height = TOP + LANE * len(lanes) + 70
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
        f'font-family="sans-serif" font-size="12">',
        f'<rect width="{WIDTH}" height="{height}" fill="white"/>',
        f'<text x="{LEFT}" y="24" font-size="14" font-weight="bold">'
        f"C6 test-c6-normal-mixed-r2: fault, phát hiện và cửa sổ evidence (UTC)</text>",
    ]
    for index, (label, items) in enumerate(lanes):
        y = TOP + index * LANE
        out.append(f'<text x="{LEFT - 10}" y="{y + 16}" text-anchor="end">{escape(label)}</text>')
        for kind, first, second, color, note in items:
            if kind == "bar":
                x1, x2 = x(first), x(second)
                out.append(
                    f'<rect x="{x1:.1f}" y="{y + 4}" width="{max(x2 - x1, 2):.1f}" '
                    f'height="16" fill="{COLORS[color]}" fill-opacity="0.75"/>'
                )
                out.append(f'<text x="{x1:.1f}" y="{y + 34}" fill="#333">{escape(note)}</text>')
            else:
                xm = x(first)
                out.append(
                    f'<line x1="{xm:.1f}" x2="{xm:.1f}" y1="{y}" y2="{y + 24}" '
                    f'stroke="{COLORS[color]}" stroke-width="3"/>'
                )
                out.append(
                    f'<text x="{xm + 5:.1f}" y="{y + 16}" fill="#333">'
                    f"{escape(note)} {parse(first):%H:%M:%S}</text>"
                )
    axis_y = TOP + LANE * len(lanes) + 10
    out.append(
        f'<line x1="{LEFT}" x2="{WIDTH - RIGHT}" y1="{axis_y}" y2="{axis_y}" stroke="#333"/>'
    )
    tick = t_start.replace(second=0, microsecond=0) + timedelta(minutes=1)
    while tick <= t_end:
        xt = x(tick)
        out.append(
            f'<line x1="{xt:.1f}" x2="{xt:.1f}" y1="{axis_y}" y2="{axis_y + 5}" stroke="#333"/>'
        )
        out.append(f'<text x="{xt:.1f}" y="{axis_y + 18}" text-anchor="middle">{tick:%H:%M}</text>')
        tick += timedelta(minutes=1)
    out.append(
        f'<text x="{LEFT}" y="{axis_y + 40}" fill="{COLORS["muted"]}">'
        f"Graph dựng từ span trong {escape(graph['window']['start'][11:19])}–"
        f"{escape(graph['window']['end'][11:19])} ({graph['window']['seconds']:.0f} s trước "
        f"detected_at); phần đầu nằm trước khung hình.</text>"
    )
    out.append("</svg>")
    target = HERE / "out" / "timeline.svg"
    target.parent.mkdir(exist_ok=True)
    target.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"→ {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
