"""Đối chiếu giá trị trung gian đã phát lại của run C6 case study (`rq4-full`) với những gì case
study dựng lại (final-test-case-study-c6-v1 mục 3.3; bảng `case-study-c6/out/windows.md`).

Đọc `out/` đã commit (sinh bằng `replay.py`, test tích hợp kiểm tái lập được). Chạy: xem README.md.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

HERE = Path(__file__).resolve().parents[1]
RUN = "test-c6-normal-mixed-s3001-20261202t220113z"
INCIDENT = "inc-1db6987f07e74c9a"
WINDOWS_MD = HERE.parent / "case-study-c6" / "out" / "windows.md"


@pytest.fixture(scope="module")
def engine() -> dict[str, Any]:
    path = HERE / "out" / "rq4-full" / RUN / "rca-engine" / f"{INCIDENT}.json"
    return json.loads(path.read_text("utf-8"))["values"]


def test_symptom_onsets(engine: dict[str, Any]) -> None:
    symptoms = engine["symptoms"]
    assert symptoms["gateway"]["onset"] == "2026-12-02T22:19:45Z"
    assert symptoms["ai-worker"]["onset"] == "2026-12-02T22:20:00Z"


def test_identity_onset_not_later_than_first_attributed_window(engine: dict[str, Any]) -> None:
    assert engine["onsets"]["identity"] <= "2026-12-02T22:20:00Z"
    assert engine["onsets"]["identity"] == "2026-12-02T22:20:00Z"


def test_p_is_one_with_best_path_identity_to_ai_worker(engine: dict[str, Any]) -> None:
    assert round(engine["components"]["identity"]["P"], 6) == 1.0
    assert engine["best_paths"]["identity"] == ["identity", "ai-worker"]
    explained = engine["explanations"]["identity"]
    assert set(explained) == {"ai-worker", "gateway"}
    assert all(item["value"] == 1.0 for item in explained.values())


def test_gateway_explained_by_sync_arc_while_auth_arc_ties(engine: dict[str, Any]) -> None:
    """Khác cách viết của case study: đường ghi lại cho `gateway` là mũi tên sync (dung sai 15 s,
    đúng biên); mũi tên auth `identity → gateway` có cùng giá trị 1 nên hòa và không thay."""
    assert engine["explanations"]["identity"]["gateway"]["edge_types"] == ["sync"]
    assert engine["explanations"]["identity"]["ai-worker"]["edge_types"] == ["auth"]
    arcs = {(a["source"], a["target"], a["type"]): a["prior"] for a in engine["explaining_arcs"]}
    assert arcs[("identity", "gateway", "auth")] == 1.0
    assert arcs[("identity", "gateway", "sync")] == 1.0
    tolerance = engine["path_consistency"]["tolerance_seconds"]
    assert (tolerance["auth"], tolerance["sync"]) == (90.0, 15.0)


def test_auth_edges_to_identity_were_observed(engine: dict[str, Any]) -> None:
    edges = {(e["source"], e["target"], e["type"]): e for e in engine["graph_edges"]}
    for caller in ("gateway", "ai-worker"):
        assert edges[(caller, "identity", "auth")]["observed"] is True


def _md_rows() -> list[tuple[str, str, str, str]]:
    rows = []
    for line in WINDOWS_MD.read_text("utf-8").splitlines():
        if not re.match(r"\| \d\d:\d\d:\d\d", line):
            continue
        cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", line)[1:-1]]
        window, service, top_key, owner = cells[0], cells[1], cells[5], cells[6]
        rows.append((window, service.strip("`"), top_key.strip("`").replace("\\|", "|"), owner))
    return rows


def test_windows_match_case_study_table(engine: dict[str, Any]) -> None:
    replayed = []
    for row in engine["windows"]:
        if not (row["flagged"] or row["silent"]):
            continue
        window = f"{row['window_start'][11:19]}–{row['window_end'][11:19]}"
        owner = row["attributed_to"] or f"{row['service']} (triệu chứng)"
        replayed.append((window, row["service"], row["top_key"], owner))
    assert len(replayed) == 9
    assert replayed == _md_rows()
