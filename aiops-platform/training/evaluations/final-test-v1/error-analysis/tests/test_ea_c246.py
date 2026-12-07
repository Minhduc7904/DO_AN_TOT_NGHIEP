"""Test của `c246_tables.py` (error analysis C2, C4, C6, task-03 tuần 21).

Chạy: xem README.md (mục Test).
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import c246_tables  # noqa: E402

DOC = HERE.parents[4] / "docs/processed/architecture/final-test-error-analysis-c2-c4-c6-v1.md"


def test_document_tables_match_generated_tables() -> None:
    assert c246_tables.check(DOC, c246_tables.build()) == []


def test_check_reports_changed_table(tmp_path: Path) -> None:
    tables = c246_tables.build()
    doc = tmp_path / "doc.md"
    doc.write_text(c246_tables.render(tables).replace("fp_before_fault", "tp", 1), "utf-8")
    assert c246_tables.check(doc, tables) == ["c4r2-incidents: khác bảng sinh ra"]


def _patch_detector(monkeypatch: pytest.MonkeyPatch, change) -> None:  # noqa: ANN001
    data = copy.deepcopy(c246_tables._detector())
    change(data)
    monkeypatch.setattr(c246_tables, "_detector", lambda: data)


def test_prefault_result_must_follow_merge_gap(monkeypatch: pytest.MonkeyPatch) -> None:
    """Đợt sau fault nằm trong incident trước fault mà khoảng cách > merge_gap thì dừng."""

    def change(data: dict) -> None:
        run = c246_tables._run(data, c246_tables.C4_R2)
        for item in run["conditions"]["rq4-drop-t"]["incidents"]:
            if item["label"] == "fp_before_fault":
                item["episodes"][0]["resolved_s"] = -400.0

    _patch_detector(monkeypatch, change)
    with pytest.raises(c246_tables.TableError, match="correlate"):
        c246_tables.prefault_fp()


def test_simplerca_alert_requires_reference_data(monkeypatch: pytest.MonkeyPatch) -> None:
    def change(data: dict) -> None:
        run = c246_tables._run(data, c246_tables.C4_R2)
        for window in run["minio_edges"]:
            window["duration_p95"] = None

    _patch_detector(monkeypatch, change)
    with pytest.raises(c246_tables.TableError, match="thiếu dữ liệu"):
        c246_tables.simplerca_minio()


def test_dashboard_lead_must_be_artifact_top(monkeypatch: pytest.MonkeyPatch) -> None:
    real = c246_tables.values

    def fake(target: str, run: str, method: str, incident: str) -> dict:
        doc = real(target, run, method, incident)
        if method == "base-manual-auto" and doc["fallback"]:
            doc = json.loads(json.dumps(doc))
            panel = doc["dashboard_metric"]
            doc["dashboard"]["media"][panel] = 99.0
        return doc

    monkeypatch.setattr(c246_tables, "values", fake)
    with pytest.raises(c246_tables.TableError, match="dashboard dẫn đầu"):
        c246_tables.manual_c6()


def _patch_noise(monkeypatch: pytest.MonkeyPatch, change) -> None:  # noqa: ANN001
    real = c246_tables._read

    def fake(path: Path) -> dict:
        data = real(path)
        if path.name == "simplerca-noise.json":
            data = copy.deepcopy(data)
            change(data)
        return data

    monkeypatch.setattr(c246_tables, "_read", fake)


def test_noise_leader_change_must_not_involve_root(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ghi chú "cả hai service hạng 1 đều không phải root cause" là điều kiện dừng."""

    def change(data: dict) -> None:
        runs = data["conditions"]["rq4-trace-keep10"]
        run = next(r for r in runs if r["top3_before"][0] != r["root"])
        run["top3_after"] = [run["root"], *run["top3_after"][1:]]

    _patch_noise(monkeypatch, change)
    with pytest.raises(c246_tables.TableError, match="root cause"):
        c246_tables.simplerca_noise_e3()


def test_noise_drop_m_must_have_no_metric_alert(monkeypatch: pytest.MonkeyPatch) -> None:
    def change(data: dict) -> None:
        data["conditions"]["rq4-drop-m"][0]["metric_alerts"] = 1

    _patch_noise(monkeypatch, change)
    with pytest.raises(c246_tables.TableError, match="drop-m"):
        c246_tables.simplerca_noise_e3()
