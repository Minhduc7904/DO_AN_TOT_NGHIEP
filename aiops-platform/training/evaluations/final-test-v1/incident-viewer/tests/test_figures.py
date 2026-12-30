"""Dữ liệu của sơ đồ service và dòng thời gian."""

from __future__ import annotations

import hashlib
import io
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from incident_viewer.errors import DataError, NotFoundError
from incident_viewer.store import ANOMALIES, Store

from .conftest import ANALYSIS, C2, C3, C3_FIRST, C4, C6, SAMPLE, edit_json

C4_INCIDENT = "inc-0343974baac6713f"
C6_INCIDENT = "inc-6a49203a7afc6d8c"


def graph_path(root: Path, run_id: str, incident_id: str) -> Path:
    return root / run_id / ANALYSIS / "results/rca-engine/graphs" / run_id / f"{incident_id}.json"


def rewrite(root: Path, run_id: str, relative: Path, raw: bytes) -> None:
    """Sửa một file và cập nhật mã sha256 của nó trong manifest."""
    analysis = root / run_id / ANALYSIS
    (analysis / relative).write_bytes(raw)

    def update(manifest: dict[str, Any]) -> None:
        manifest["files_sha256"][relative.as_posix()] = hashlib.sha256(raw).hexdigest()

    edit_json(analysis / "pipeline-manifest.json", update)


def edit_anomalies(
    root: Path, run_id: str, change: Callable[[list[dict[str, Any]]], list[dict[str, Any]]]
) -> None:
    table = pq.read_table(root / run_id / ANALYSIS / ANOMALIES)
    buffer = io.BytesIO()
    pq.write_table(pa.Table.from_pylist(change(table.to_pylist()), schema=table.schema), buffer)
    rewrite(root, run_id, ANOMALIES, buffer.getvalue())


def cells_of(timeline: dict[str, Any], service: str) -> list[dict[str, Any]]:
    return next(row["cells"] for row in timeline["rows"] if row["service"] == service)


# --- Sơ đồ service --------------------------------------------------------------------------


def test_graph_keeps_only_measured_edges() -> None:
    source = json.loads(graph_path(SAMPLE, C4, C4_INCIDENT).read_bytes())
    graph = Store(SAMPLE).graph(C4, ANALYSIS, C4_INCIDENT)
    measured = [edge for edge in source["edges"] if edge["observed"]]
    assert 0 < len(measured) < len(source["edges"])
    assert [(e["source"], e["target"], e["type"]) for e in graph["edges"]] == [
        (e["source"], e["target"], e["type"]) for e in measured
    ]
    assert sum(node["kind"] == "service" for node in graph["nodes"]) == 11


def test_graph_covers_the_ten_minutes_before_detection() -> None:
    graph = Store(SAMPLE).graph(C4, ANALYSIS, C4_INCIDENT)
    assert (graph["window_start"], graph["window_end"]) == (
        "2026-12-03T01:23:55.000Z",
        "2026-12-03T01:33:55.000Z",
    )


def test_graph_takes_calls_and_errors_from_the_same_source(root: Path) -> None:
    path = graph_path(root, C6, C6_INCIDENT)
    data = json.loads(path.read_bytes())
    edge = next(e for e in data["edges"] if e["observed"] and e["count_source"] == "metric")
    edge.update(metric_calls=10.0, metric_errors=3.0, trace_calls=7, trace_errors=9)
    other = next(e for e in data["edges"] if e["observed"] and e is not edge)
    other.update(count_source="trace", metric_calls=None, trace_calls=7, trace_errors=2)
    relative = path.relative_to(root / C6 / ANALYSIS)
    rewrite(root, C6, relative, json.dumps(data).encode())
    found = {
        (e["source"], e["target"], e["type"]): (e["calls"], e["errors"])
        for e in Store(root).graph(C6, ANALYSIS, C6_INCIDENT)["edges"]
    }
    assert found[(edge["source"], edge["target"], edge["type"])] == (10.0, 3.0)
    assert found[(other["source"], other["target"], other["type"])] == (7, 2)


def test_analysis_without_graph_is_not_found_but_detail_still_works(root: Path) -> None:
    graph_path(root, C4, C4_INCIDENT).unlink()
    store = Store(root)
    with pytest.raises(NotFoundError) as caught:
        store.graph(C4, ANALYSIS, C4_INCIDENT)
    assert caught.value.code == "graph_not_found"
    assert store.detail(C4, ANALYSIS, C4_INCIDENT)["top1"]["service"] == "media"


def test_changed_graph_is_refused(root: Path) -> None:
    edit_json(graph_path(root, C4, C4_INCIDENT), lambda data: data["edges"].pop())
    with pytest.raises(DataError) as caught:
        Store(root).graph(C4, ANALYSIS, C4_INCIDENT)
    assert caught.value.code == "file_changed"


def test_malformed_graph_is_refused(root: Path) -> None:
    path = graph_path(root, C4, C4_INCIDENT)
    rewrite(root, C4, path.relative_to(root / C4 / ANALYSIS), b'{"nodes": []}')
    with pytest.raises(DataError) as caught:
        Store(root).graph(C4, ANALYSIS, C4_INCIDENT)
    assert caught.value.code == "graph_invalid"


# --- Dòng thời gian -------------------------------------------------------------------------


def test_first_abnormal_window_is_where_the_incident_starts() -> None:
    timeline = Store(SAMPLE).timeline(C4, ANALYSIS, C4_INCIDENT)
    first = next(
        index
        for index, cell in enumerate(cells_of(timeline, "gateway"))
        if cell["state"] == "abnormal"
    )
    # `estimated_start_time` (01:32:00) là giữa cửa sổ này.
    assert timeline["windows"][first] == {
        "start": "2026-12-03T01:31:45Z",
        "end": "2026-12-03T01:32:15Z",
        "used": True,
    }


def test_used_windows_match_the_engine_window() -> None:
    """Engine đọc từ `window.start` tới `window.end` của kết quả, tức lúc phát hiện."""
    timeline = Store(SAMPLE).timeline(C4, ANALYSIS, C4_INCIDENT)
    used = [window for window in timeline["windows"] if window["used"]]
    assert (used[0]["start"], used[-1]["end"]) == ("2026-12-03T01:31:00Z", "2026-12-03T01:33:45Z")
    after = [w for w in timeline["windows"] if w["end"] > "2026-12-03T01:33:55Z"]
    assert after and not any(window["used"] for window in after)


def test_timeline_shows_context_before_and_after() -> None:
    windows = Store(SAMPLE).timeline(C4, ANALYSIS, C4_INCIDENT)["windows"]
    assert windows[0]["start"] >= "2026-12-03T01:27:00Z"
    assert "2026-12-03T01:42:40Z" < windows[-1]["end"] <= "2026-12-03T01:44:40Z"


def test_incident_never_resolved_is_drawn_to_the_end_of_data(root: Path) -> None:
    def reopen(data: dict[str, Any]) -> None:
        for incident in data["incidents"]:
            incident["resolved_at"] = None

    edit_json(
        root / C4 / ANALYSIS / "telemetry/features-w30/anomalies/incidents-fused.json", reopen
    )
    ends = pq.read_table(SAMPLE / C4 / ANALYSIS / ANOMALIES)["window_end"].to_pylist()
    windows = Store(root).timeline(C4, ANALYSIS, C4_INCIDENT)["windows"]
    assert windows[-1]["end"] == max(ends).isoformat().replace("+00:00", "Z")


def test_silent_service_is_not_drawn_as_missing_data() -> None:
    cells = cells_of(Store(SAMPLE).timeline(C6, ANALYSIS, C6_INCIDENT), "identity")
    silent = [cell for cell in cells if cell["state"] == "silent"]
    assert silent and all("ratio" not in cell for cell in silent)


def test_suspect_can_have_no_abnormal_window() -> None:
    """C3: tín hiệu của kết nối nằm ở bên gọi (`ai-worker`), còn engine nghi `ai`."""
    store = Store(SAMPLE)
    timeline = store.timeline(C3, ANALYSIS, C3_FIRST)
    assert store.detail(C3, ANALYSIS, C3_FIRST)["top1"]["service"] == "ai"
    assert {cell["state"] for cell in cells_of(timeline, "ai")} == {"normal"}
    assert "abnormal" in {cell["state"] for cell in cells_of(timeline, "ai-worker")}


def test_ratio_is_score_over_threshold() -> None:
    rows = pq.read_table(SAMPLE / C4 / ANALYSIS / ANOMALIES).to_pylist()
    timeline = Store(SAMPLE).timeline(C4, ANALYSIS, C4_INCIDENT)
    index = next(i for i, w in enumerate(timeline["windows"]) if w["end"] == "2026-12-03T01:32:15Z")
    cell = cells_of(timeline, "media")[index]
    row = next(
        r
        for r in rows
        if r["service_name"] == "media"
        and r["window_end"].isoformat() == "2026-12-03T01:32:15+00:00"
    )
    assert cell["ratio"] == pytest.approx(row["score"] / row["threshold"])
    assert (cell["signal"], cell["entity"]) == (row["top_signal"], row["top_entity"])


def test_warmup_missing_and_infinite_scores(root: Path) -> None:
    def change(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        kept = []
        for row in rows:
            at = row["window_start"].isoformat()
            if row["service_name"] == "media" and at == "2026-12-03T01:31:45+00:00":
                row["warmup"] = True
            if row["service_name"] == "media" and at == "2026-12-03T01:32:00+00:00":
                continue
            if row["service_name"] == "gateway" and at == "2026-12-03T01:31:45+00:00":
                row["score"] = float("inf")
            kept.append(row)
        return kept

    edit_anomalies(root, C4, change)
    timeline = Store(root).timeline(C4, ANALYSIS, C4_INCIDENT)
    index = next(
        i for i, w in enumerate(timeline["windows"]) if w["start"] == "2026-12-03T01:31:45Z"
    )
    media, gateway = cells_of(timeline, "media"), cells_of(timeline, "gateway")
    assert [media[index]["state"], media[index + 1]["state"]] == ["no_data", "no_data"]
    assert (gateway[index]["state"], gateway[index]["ratio"]) == ("abnormal", None)
    json.dumps(timeline, allow_nan=False)


def test_missing_and_broken_anomalies(root: Path) -> None:
    (root / C2 / ANALYSIS / ANOMALIES).unlink()
    store = Store(root)
    incident = store.list_incidents(run_id=C2)[0]["incident_id"]
    with pytest.raises(NotFoundError) as missing:
        store.timeline(C2, ANALYSIS, incident)
    assert missing.value.code == "timeline_not_found"
    rewrite(root, C4, ANOMALIES, b"not parquet")
    with pytest.raises(DataError) as broken:
        store.timeline(C4, ANALYSIS, C4_INCIDENT)
    assert broken.value.code == "timeline_invalid"


def test_api_serves_both_figures(client_for: Callable[[Store], Any]) -> None:
    client = client_for(Store(SAMPLE))
    base = f"/api/v1/incidents/{C6}/{ANALYSIS}/{C6_INCIDENT}"
    assert client.get(base + "/graph").json()["edges"]
    timeline = client.get(base + "/timeline").json()
    assert {len(row["cells"]) for row in timeline["rows"]} == {len(timeline["windows"])}
    missing = client.get(f"/api/v1/incidents/{C6}/{ANALYSIS}/inc-khong-co/graph")
    assert (missing.status_code, missing.json()["code"]) == (404, "incident_not_found")
