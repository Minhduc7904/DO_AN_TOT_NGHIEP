from __future__ import annotations

import json
import logging
import shutil

import pytest

from incident_viewer.errors import DataError, NotFoundError
from incident_viewer.store import Store

from .conftest import (
    ANALYSIS,
    C2,
    C3,
    C3_FIRST,
    C3_SECOND,
    C4,
    C6,
    EVALUATION,
    HEALTHY,
    SAMPLE,
    edit_json,
    result_path,
)

#: Bảng nghiệm thu của kế hoạch (incident-viewer-plan-v1 mục 9.2), chép tay từ file kết quả.
EXPECTED = [
    (C2, "inc-716c739f84b6e5d3", "course", "course", 0.967, ["course", "ai-worker"]),
    (C3, C3_FIRST, "ai-worker", "ai", 0.600, ["ai", "ai-worker"]),
    (C3, C3_SECOND, "ai-worker", "ai", 0.600, ["ai", "ai-worker"]),
    (C4, "inc-0343974baac6713f", "gateway", "media", 0.931, ["media", "ai-worker"]),
    (C6, "inc-6a49203a7afc6d8c", "gateway", "identity", 0.800, []),
]


def test_scan_reads_every_sample_and_keeps_the_healthy_run():
    found = Store(SAMPLE).scan()

    assert {analysis.run_id for analysis in found.analyses} == {C2, C3, C4, C6, HEALTHY}
    assert (found.skipped, found.not_completed) == (0, 0)
    healthy = next(analysis for analysis in found.analyses if analysis.run_id == HEALTHY)
    assert healthy.summaries == {}


@pytest.mark.parametrize("run_id,incident_id,symptom,service,score,path", EXPECTED)
def test_detail_matches_the_result_file(run_id, incident_id, symptom, service, score, path):
    detail = Store(SAMPLE).detail(run_id, ANALYSIS, incident_id)

    assert detail["symptom_service"] == symptom
    assert detail["top1"]["service"] == service
    assert round(detail["top1"]["score"], 3) == score
    assert detail["top1"]["propagation_path"] == path
    assert [entry["rank"] for entry in detail["ranking"]] == list(range(1, 11))
    assert detail["integrity"] == "ok"


@pytest.mark.parametrize("run_id,incident_id", [row[:2] for row in EXPECTED])
def test_score_is_the_weighted_sum_shown_on_the_page(run_id, incident_id):
    detail = Store(SAMPLE).detail(run_id, ANALYSIS, incident_id)

    assert set(detail["weights"]) == set("ATPEV")
    for entry in detail["ranking"]:
        total = sum(detail["weights"][key] * entry["components"][key] for key in "ATPEV")
        assert total == pytest.approx(entry["score"], abs=1e-5)


def test_weights_come_from_the_result_file(root):
    weights = {"A": 0.1, "T": 0.1, "P": 0.1, "E": 0.1, "V": 0.6}
    edit_json(
        result_path(root, C3, C3_FIRST),
        lambda data: data["model"]["parameters"]["ranker"].update(weights=weights),
    )

    assert Store(root).detail(C3, ANALYSIS, C3_FIRST)["weights"] == weights


def test_symptom_names_both_ends_of_the_connection():
    symptom = Store(SAMPLE).detail(C3, ANALYSIS, C3_FIRST)["symptom"]

    assert (symptom["service"], symptom["entity"]) == ("ai-worker", "ai-worker|ai-llm-provider")


def test_services_that_start_together_are_all_reported():
    rows = {row["incident_id"]: row for row in Store(SAMPLE).list_incidents()}

    tied = rows["inc-0343974baac6713f"]
    assert (tied["symptom_service"], tied["symptom_ties"]) == ("gateway", ["media"])
    assert rows[C3_FIRST]["symptom_ties"] == []


def test_quality_reasons_are_read_from_the_report(root):
    store = Store(root)
    assert store.detail(C6, ANALYSIS, "inc-6a49203a7afc6d8c")["quality_reasons"] == [
        "telemetry_silent:identity"
    ]
    assert store.detail(C3, ANALYSIS, C3_FIRST)["quality_reasons"] == []

    (root / C3 / ANALYSIS / "telemetry/quality-report.json").unlink()

    assert store.detail(C3, ANALYSIS, C3_FIRST)["quality_reasons"] is None


def test_duration_and_missing_modalities_are_passed_through(root):
    edit_json(
        root / C3 / ANALYSIS / "summary.json",
        lambda data: data.update(unavailable_modalities=["logs"]),
    )
    detail = Store(root).detail(C3, ANALYSIS, C3_FIRST)

    # Tính từ lúc phát hiện (20:17:10) tới lúc xác nhận đã hết (20:21:25).
    assert detail["duration_s"] == 255
    assert detail["unavailable_modalities"] == ["logs"]


def test_incidents_are_listed_newest_first():
    detected = [row["detected_at"] for row in Store(SAMPLE).list_incidents()]

    assert len(detected) == 5
    assert detected == sorted(detected, reverse=True)


def test_list_filters_by_suspect_or_symptom_service():
    store = Store(SAMPLE)

    assert {row["run_id"] for row in store.list_incidents(service="media")} == {C4}
    assert {row["run_id"] for row in store.list_incidents(service="gateway")} == {C4, C6}
    assert {row["incident_id"] for row in store.list_incidents(run_id=C3)} == {C3_FIRST, C3_SECOND}


def test_same_incident_id_in_two_analyses_stays_separate(root):
    shutil.copytree(root / C3 / ANALYSIS, root / C3 / "rq4-drop-l")
    edit_json(
        result_path(root, C3, C3_FIRST, "rq4-drop-l"),
        lambda data: data["ranking"][0]["candidate"].update(service="media"),
    )
    store = Store(root)

    assert store.detail(C3, ANALYSIS, C3_FIRST)["top1"]["service"] == "ai"
    assert store.detail(C3, "rq4-drop-l", C3_FIRST)["top1"]["service"] == "media"
    keys = [(row["analysis_id"], row["incident_id"]) for row in store.list_incidents(run_id=C3)]
    assert len(keys) == len(set(keys)) == 4


def test_analysis_pattern_hides_other_variants(root):
    shutil.copytree(root / C3 / ANALYSIS, root / C3 / "rq4-drop-l")

    assert len(Store(root).scan().analyses) == 6
    assert {a.analysis_id for a in Store(root, ANALYSIS).scan().analyses} == {ANALYSIS}


def test_new_analysis_appears_without_restart(root):
    store = Store(root)
    assert len(store.list_incidents()) == 5

    shutil.copytree(root / C6 / ANALYSIS, root / C6 / "analyze-20261230T080000Z")

    assert len(store.list_incidents()) == 6


def test_changed_result_is_reported_as_mismatch(root):
    path = result_path(root, C3, C3_FIRST)
    path.write_bytes(path.read_bytes() + b"\n")

    assert Store(root).detail(C3, ANALYSIS, C3_FIRST)["integrity"] == "mismatch"
    assert Store(root).detail(C3, ANALYSIS, C3_SECOND)["integrity"] == "ok"


def test_missing_checksum_is_not_reported_as_ok(root):
    (result_path(root, C3, C3_FIRST).parent / "manifest.json").unlink()

    assert Store(root).detail(C3, ANALYSIS, C3_FIRST)["integrity"] == "unverified"


def test_result_without_its_own_checksum_is_unverified(root):
    edit_json(
        result_path(root, C3, C3_FIRST).parent / "manifest.json",
        lambda data: data.update(
            results=[item for item in data["results"] if item["incident_id"] != C3_FIRST]
        ),
    )
    store = Store(root)

    assert store.detail(C3, ANALYSIS, C3_FIRST)["integrity"] == "unverified"
    assert store.detail(C3, ANALYSIS, C3_SECOND)["integrity"] == "ok"


def test_one_broken_analysis_does_not_hide_the_others(root, caplog):
    (root / C2 / ANALYSIS / "summary.json").write_text("{", encoding="utf-8")
    store = Store(root)

    with caplog.at_level(logging.WARNING):
        found = store.scan()

    assert found.skipped == 1
    assert {analysis.run_id for analysis in found.analyses} == {C3, C4, C6, HEALTHY}
    assert "JSONDecodeError" in caplog.text


@pytest.mark.parametrize(
    "change",
    [
        lambda data: data["incidents"][0].pop("detected_at"),
        lambda data: data["incidents"][0].update(detected_at=None),
        lambda data: data["incidents"][0].update(verdict=None),
        lambda data: data["incidents"][0].update(incident_id="../manifest"),
        lambda data: data["incidents"][0].update(incident_id="inc-khong-co-trong-lifecycle"),
        lambda data: data.update(run_id=C3),
    ],
)
def test_invalid_summary_is_skipped_without_breaking_the_list(root, change):
    edit_json(root / C2 / ANALYSIS / "summary.json", change)

    assert Store(root).scan().skipped == 1
    assert len(Store(root).list_incidents()) == 4


def test_failed_analysis_is_counted_apart_from_broken_ones(root):
    edit_json(
        root / C2 / ANALYSIS / "pipeline-manifest.json",
        lambda data: data.update(status="failed"),
    )
    found = Store(root).scan()

    assert (found.not_completed, found.skipped, len(found.analyses)) == (1, 0, 4)


def test_unreadable_result_keeps_the_original_error(root, caplog):
    result_path(root, C3, C3_FIRST).unlink()

    with caplog.at_level(logging.ERROR), pytest.raises(DataError) as error:
        Store(root).detail(C3, ANALYSIS, C3_FIRST)

    assert error.value.code == "result_unreadable"
    assert isinstance(error.value.__cause__, FileNotFoundError)
    assert "FileNotFoundError" in caplog.text


@pytest.mark.parametrize("read", [Store.detail, Store.evidence])
def test_result_with_wrong_structure_has_its_own_code(root, read):
    edit_json(result_path(root, C3, C3_FIRST), lambda data: data.pop("ranking"))

    with pytest.raises(DataError) as error:
        read(Store(root), C3, ANALYSIS, C3_FIRST)

    assert error.value.code == "result_invalid"


def test_result_with_wrong_type_has_its_own_code(root):
    edit_json(result_path(root, C3, C3_FIRST), lambda data: data["ranking"][0].update(score="cao"))

    with pytest.raises(DataError) as error:
        Store(root).detail(C3, ANALYSIS, C3_FIRST)

    assert error.value.code == "result_invalid"


def test_insufficient_evidence_has_no_suspect(root):
    edit_json(
        root / C3 / ANALYSIS / "summary.json",
        lambda data: data["incidents"][0].update(verdict="insufficient_evidence", top3=[]),
    )
    edit_json(
        result_path(root, C3, C3_FIRST),
        lambda data: data.update(
            verdict="insufficient_evidence",
            ranking=[],
            diagnostics={"verdict_reason": "không candidate nào có điểm"},
        ),
    )
    store = Store(root, evaluation=EVALUATION)

    detail = store.detail(C3, ANALYSIS, C3_FIRST)
    assert (detail["verdict"], detail["top1"], detail["ranking"]) == (
        "insufficient_evidence",
        None,
        [],
    )
    assert detail["verdict_reason"] == "không candidate nào có điểm"
    # Không có nghi ngờ nào thì cũng không có đúng hay sai.
    assert detail["evaluation"]["top1_correct"] is None
    row = next(row for row in store.list_incidents() if row["incident_id"] == C3_FIRST)
    assert row["top1"] is None


@pytest.mark.parametrize("incident_id", ["manifest", "../manifest", "inc-khong-co", ""])
def test_only_indexed_incidents_can_be_read(incident_id):
    # `manifest.json` có thật trong cùng thư mục: ghép thẳng tên vào đường dẫn thì sẽ đọc được.
    assert (result_path(SAMPLE, C3, "manifest")).is_file()

    with pytest.raises(NotFoundError):
        Store(SAMPLE).detail(C3, ANALYSIS, incident_id)


def test_evidence_can_be_limited_to_one_candidate():
    store = Store(SAMPLE)
    rows = store.evidence(C3, ANALYSIS, C3_FIRST, service="ai")

    assert [row["kind"] for row in rows] == ["metric", "trace", "metric"]
    # Bằng chứng về `ai` do `ai-worker` quan sát: hai trường khác nhau.
    assert {(row["candidate"], row["service"]) for row in rows} == {("ai", "ai-worker")}
    assert len(store.evidence(C3, ANALYSIS, C3_FIRST)) > len(rows)


def test_evaluation_is_absent_unless_requested():
    assert Store(SAMPLE).detail(C3, ANALYSIS, C3_FIRST)["evaluation"] is None


def test_evaluation_marks_only_scored_incidents():
    store = Store(SAMPLE, evaluation=EVALUATION)

    assert store.detail(C3, ANALYSIS, C3_FIRST)["evaluation"] == {
        "status": "scored",
        "root_cause_service": "ai",
        "top1_correct": True,
    }
    assert store.detail(C3, ANALYSIS, C3_SECOND)["evaluation"] == {
        "status": "not_scored",
        "root_cause_service": None,
        "top1_correct": None,
    }


def test_wrong_top1_is_marked_wrong(root):
    edit_json(
        result_path(root, C3, C3_FIRST),
        lambda data: data["ranking"][0]["candidate"].update(service="media"),
    )
    detail = Store(root, evaluation=EVALUATION).detail(C3, ANALYSIS, C3_FIRST)

    assert detail["evaluation"]["top1_correct"] is False


def test_invalid_evaluation_file_is_refused(tmp_path):
    path = tmp_path / "evaluation.json"
    path.write_text(json.dumps({"runs": [{"matched_incident_id": "inc-1"}]}), encoding="utf-8")

    with pytest.raises(DataError) as error:
        Store(SAMPLE, evaluation=path)

    assert error.value.code == "evaluation_invalid"
