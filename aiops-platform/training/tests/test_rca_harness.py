"""RCA evaluation harness (task-02 tuần 17): schema, chỉ số, mốc tham chiếu, thống kê, lineage.

Prediction ghi bằng `write_result` thật; detection artifact dựng tay theo đúng các trường mà
`evaluate-detection` ghi; ground truth và run manifest là file JSON như runner ghi. Số kỳ vọng tính
tay ở comment từng test.
"""

from __future__ import annotations

import copy
import hashlib
import json
from fractions import Fraction
from pathlib import Path

import pytest

from aiops_training.cli import main
from aiops_training.evaluation.rca.config import load_rca_config
from aiops_training.evaluation.rca.harness import RcaEvaluationError, compare_rca, evaluate_rca
from aiops_training.evaluation.rca.references import random_expectation, random_ranking
from aiops_training.evaluation.rca.results import ResultStoreError, write_result
from aiops_training.evaluation.rca.schema import ranking_violations, schema_errors
from aiops_training.evaluation.rca.stats import (
    bootstrap_mean_ci,
    holm,
    mcnemar_exact,
    paired_difference_ci,
)

CANDIDATES = [
    "identity",
    "course",
    "media",
    "media-worker",
    "notification",
    "notification-worker",
    "scheduler",
    "scheduler-worker",
    "ai",
    "ai-worker",
]
CODE = {"commit": "test", "dirty": False}
ROOT = {"C2": "course", "C3": "ai", "C4": "media", "C6": "identity"}
FAULT_TYPE = {"C2": "dependency_latency", "C3": "dependency_latency", "C4": "dependency_latency"}


@pytest.fixture(scope="module")
def config():
    return load_rca_config()


def result(
    run_id: str,
    incident_id: str,
    order: list[str] | None = None,
    *,
    scores: list[float | None] | None = None,
    verdict: str = "ranked",
    mechanism: str | None = None,
    model: str = "max-anomaly",
) -> dict:
    order = list(CANDIDATES) if order is None and verdict == "ranked" else (order or [])
    scores = scores or [float(len(order) - index) for index in range(len(order))]
    return {
        "rca_result_schema_version": "0",
        "incident_id": incident_id,
        "run_id": run_id,
        "created_at": "2026-11-30T10:00:00Z",
        "window": {"start": "2026-11-23T18:40:00Z", "end": "2026-11-23T18:45:00Z"},
        "telemetry_quality": {"status": "pass"},
        "verdict": verdict,
        "model": {
            "name": model,
            "version": "1",
            "graph_ref": None,
            "config_ref": "rca-max-anomaly.v1",
        },
        "symptom": {"service": "gateway", "signal": "latency", "first_seen": None},
        "ranking": [
            {
                "rank": index + 1,
                "candidate": {"service": service, "component": None, "dependency_identity": None},
                "score": scores[index],
                "mechanism": mechanism if index == 0 else None,
                "propagation_path": [],
                "evidence": [{"kind": "metric", "service": service, "summary": "x"}],
            }
            for index, service in enumerate(order)
        ],
    }


def _run(runs: Path, run_id: str, case: str | None, split: str = "validation") -> dict:
    directory = runs / run_id
    directory.mkdir(parents=True)
    (directory / "run-manifest.json").write_text(
        json.dumps({"run_id": run_id, "spec": {"split": split}}), encoding="utf-8"
    )
    truth = {
        "run_id": run_id,
        "root_cause_service": ROOT.get(case),
        "fault_type": FAULT_TYPE.get(case),
    }
    path = directory / "ground-truth.json"
    path.write_text(json.dumps(truth), encoding="utf-8")
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def _row(
    run_id: str,
    case: str | None,
    ref: dict,
    matched: str | None,
    *,
    split: str = "validation",
    eligible: bool = True,
) -> dict:
    return {
        "run_id": run_id,
        "slot_id": run_id,
        "split": split,
        "scenario_id": case or "healthy",
        "case_id": case,
        "case_verification_status": "run",
        "repeat_index": 1,
        "inclusion_status": "eligible" if eligible else "excluded",
        "exclusion_reasons": [] if eligible else ["telemetry_quality_fail"],
        "matched_incident_id": matched,
        "detected": None if case is None else matched is not None,
        "evaluation_start": "2026-11-23T18:31:00Z",
        "evaluation_end": "2026-11-23T19:19:00Z",
        "lineage": {"run_ground_truth_ref": ref, "incident_artifact_ref": {"sha256": "abc"}},
    }


@pytest.fixture
def campaign(tmp_path):
    """Năm fault run eligible, một run khỏe, một run bị loại.

    - v-c2: rank 1; v-c3: `ai` ở rank 4, `ai-worker` rank 1 (owner `ai` rank 1);
    - v-c4: insufficient_evidence; v-c6: không có incident matched (FN);
    - v-c2b: incident matched nhưng không có prediction.
    """
    runs = tmp_path / "runs"
    predictions = tmp_path / "results" / "max-anomaly"
    rows = []
    for run_id, case, matched in [
        ("v-c2", "C2", "inc-c2"),
        ("v-c3", "C3", "inc-c3"),
        ("v-c4", "C4", "inc-c4"),
        ("v-c6", "C6", None),
        ("v-c2b", "C2", "inc-c2b"),
        ("v-healthy", None, None),
    ]:
        rows.append(_row(run_id, case, _run(runs, run_id, case), matched))
    rows.append(_row("v-bad", "C3", _run(runs, "v-bad", "C3"), None, eligible=False))
    course_first = ["course", *[s for s in CANDIDATES if s != "course"]]
    write_result(
        result("v-c2", "inc-c2", course_first, mechanism="dependency_latency"), predictions
    )
    head = ["ai-worker", "identity", "course", "ai"]
    c3 = [*head, *[s for s in CANDIDATES if s not in head]]
    write_result(result("v-c3", "inc-c3", c3, mechanism="queue_backlog"), predictions)
    write_result(result("v-c4", "inc-c4", verdict="insufficient_evidence"), predictions)
    # Incident FP của run khỏe: được lưu, không chấm.
    write_result(result("v-healthy", "inc-fp"), predictions)
    detection = {
        "schema": "detection-evaluation-artifact.v1",
        "evaluation_artifact_id": "det-eval-x",
        "dataset_id": "dataset-v0",
        "split": "validation",
        "final_test": False,
        "detector": "fused",
        "runs": rows,
    }
    path = tmp_path / "detection.json"
    path.write_text(json.dumps(detection), encoding="utf-8")
    return {"runs": runs, "predictions": predictions, "detection": path, "tmp": tmp_path}


def _evaluate(campaign, config, **overrides):
    options = {
        "detection_artifact_path": campaign["detection"],
        "predictions_root": campaign["predictions"],
        "runs_dir": campaign["runs"],
        "config": config,
        "analyst_kind": "rca_engine",
        "analysis_variant_id": "max-anomaly",
        "code": CODE,
    }
    options.update(overrides)
    return evaluate_rca(**options)


# --- Chỉ số ----------------------------------------------------------------------------------


def test_coverage_conditional_and_end_to_end(campaign, config):
    artifact = _evaluate(campaign, config)
    summary = artifact["summary"]
    # 5 eligible fault run; 4 có incident matched; 2 ranked; 1 insufficient; 1 thiếu output.
    assert summary["coverage"] == {
        "eligible_fault_runs": 5,
        "matched_detected_runs": 4,
        "rca_output_runs": 2,
        "insufficient_evidence_runs": 1,
        "rca_output_missing_runs": 1,
        "rca_evaluable_runs": 2,
        "rca_coverage": 0.4,
    }
    # Conditional trên v-c2 (rank 1) và v-c3 (rank 4).
    conditional = summary["conditional"]
    assert (conditional["n"], conditional["top1"], conditional["top3"]) == (2, 0.5, 0.5)
    assert (conditional["mrr"], conditional["average_rank"]) == (0.625, 2.5)
    # End-to-end trên 5 run: chỉ v-c2 đúng; MRR = (1 + 1/4) / 5.
    end_to_end = summary["end_to_end"]
    assert (end_to_end["n"], end_to_end["top1"], end_to_end["top3"]) == (5, 0.2, 0.2)
    assert end_to_end["mrr"] == pytest.approx(0.25)
    assert end_to_end["average_rank"] is None
    # Owner-level: ai-worker đứng đầu nên owner `ai` rank 1.
    assert summary["owner_level"]["top1"] == 1.0
    assert summary["mechanism_match"] == {"n": 2, "matches": 1, "role": "diagnostic"}
    # Theo case: C2 gồm v-c2 (đúng) và v-c2b (thiếu output).
    c2 = summary["per_case"]["C2"]
    assert c2["coverage"]["eligible_fault_runs"] == 2 and c2["end_to_end"]["top1"] == 0.5
    assert summary["excluded_by_reason"] == {"telemetry_quality_fail": ["v-bad"]}
    assert (summary["n_runs"], summary["n_healthy_runs"], summary["excluded_count"]) == (7, 1, 1)
    rows = {row["run_id"]: row for row in artifact["runs"]}
    assert rows["v-c3"]["predicted_rank"] == 4 and rows["v-c3"]["conditional_top3_hit"] is False
    assert rows["v-c3"]["owner_level_top1_hit"] is True
    assert rows["v-c4"]["verdict"] == "insufficient_evidence"
    assert rows["v-c4"]["end_to_end_reciprocal_rank"] == 0.0
    assert rows["v-c4"]["conditional_top1_hit"] is None
    assert rows["v-c6"]["end_to_end_top1_hit"] is False and rows["v-c6"]["verdict"] is None
    assert rows["v-c2b"]["exclusion_reasons"] == ["rca_output_missing"]
    assert rows["v-c2"]["ground_truth_service"] == "course"
    assert "ground_truth_service" not in rows["v-healthy"]
    assert rows["v-c2"]["window_outside_evaluation_interval"] is False


def test_references_constant_random_and_expectation(campaign, config):
    first = _evaluate(campaign, config)
    references = first["references"]
    constant = references["constant_ranking_reference"]
    # Thứ tự tie-break: course rank 2 (v-c2, v-c2b), ai rank 9 (v-c3), media rank 3 (v-c4).
    assert constant["coverage"]["rca_evaluable_runs"] == 4
    assert constant["end_to_end"]["top1"] == 0.0
    assert constant["end_to_end"]["top3"] == pytest.approx(3 / 5)
    assert constant["end_to_end"]["mrr"] == pytest.approx((1 / 2 + 1 / 9 + 1 / 3 + 1 / 2) / 5)
    randomized = references["random_ranking_reference"]
    assert randomized == _evaluate(campaign, config)["references"]["random_ranking_reference"]
    harmonic = sum(Fraction(1, rank) for rank in range(1, 11))
    assert randomized["expectation"] == {
        "top1": 0.1,
        "top3": 0.3,
        "mrr": float(harmonic / 10),
        "average_rank": 5.5,
    }
    assert random_expectation(10)["mrr"] == pytest.approx(0.2928968)
    # Random tất định theo seed, khác giữa incident.
    candidate_set = config.candidates
    assert random_ranking(candidate_set, 1, "r", "i") == random_ranking(candidate_set, 1, "r", "i")
    assert random_ranking(candidate_set, 1, "r", "i") != random_ranking(candidate_set, 2, "r", "i")
    assert sorted(random_ranking(candidate_set, 1, "r", "i")) == sorted(CANDIDATES)


# --- Schema và luật ranking --------------------------------------------------------------------


def test_schema_and_ranking_violations(config):
    candidates = config.candidates
    valid = result("r", "i")
    assert schema_errors(valid) == [] and ranking_violations(valid, candidates) == []
    broken = copy.deepcopy(valid)
    broken["verdict"] = "maybe"
    del broken["model"]["config_ref"]
    broken["ranking"][0]["score"] = "high"
    assert {"verdict_invalid", "model_invalid", "ranking[0].score_invalid"} <= set(
        schema_errors(broken)
    )
    assert "insufficient_evidence_with_ranking" in schema_errors(
        {**valid, "verdict": "insufficient_evidence"}
    )
    outside = result("r", "i", ["gateway", *CANDIDATES])
    assert ranking_violations(outside, candidates)[0] == "candidate_outside_set:gateway"
    duplicate = result("r", "i", [*CANDIDATES, "course"])
    assert "duplicate_candidate" in ranking_violations(duplicate, candidates)
    missing = result("r", "i", CANDIDATES[:9])
    assert ranking_violations(missing, candidates) == ["missing_candidates:ai-worker"]
    # Hòa điểm: theo thứ tự tie-break thì hợp lệ, ngược lại là vi phạm.
    tied = result("r", "i", scores=[1.0] * 10)
    assert ranking_violations(tied, candidates) == []
    swapped = result("r", "i", ["course", "identity", *CANDIDATES[2:]], scores=[1.0] * 10)
    assert ranking_violations(swapped, candidates) == ["tie_break_or_score_order"]
    rising = result("r", "i", scores=[1.0, 2.0, *[0.0] * 8])
    assert ranking_violations(rising, candidates) == ["tie_break_or_score_order"]
    gap = result("r", "i")
    gap["ranking"][1]["rank"] = 5
    assert "ranks_not_consecutive" in ranking_violations(gap, candidates)


def test_invalid_predictions_make_run_diagnostic_only(campaign, config):
    predictions = campaign["predictions"]
    # v-c2b: candidate ngoài set (ghi thẳng file + manifest để vượt kiểm của write_result).
    outside = result("v-c2b", "inc-c2b", ["gateway", *CANDIDATES])
    run_dir = predictions / "v-c2b"
    run_dir.mkdir(parents=True)
    encoded = json.dumps(outside).encode()
    (run_dir / "inc-c2b.json").write_bytes(encoded)
    (run_dir / "manifest.json").write_text(
        json.dumps(
            {
                "results": [
                    {
                        "incident_id": "inc-c2b",
                        "run_id": "v-c2b",
                        "created_at": "2026-11-30T10:00:00Z",
                        "sha256": hashlib.sha256(encoded).hexdigest(),
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    # v-c3: file bị sửa sau khi ghi (sha256 lệch manifest).
    (predictions / "v-c3" / "inc-c3.json").write_text("{}", encoding="utf-8")
    artifact = _evaluate(campaign, config)
    reasons = artifact["summary"]["diagnostic_only_by_reason"]
    assert reasons == {
        "prediction_sha256_mismatch": ["v-c3"],
        "ranking:candidate_outside_set:gateway": ["v-c2b"],
    }
    rows = {row["run_id"]: row for row in artifact["runs"]}
    assert rows["v-c3"]["inclusion_status"] == "diagnostic_only"
    # Run diagnostic_only không vào chỉ số: còn v-c2, v-c4, v-c6 eligible.
    assert artifact["summary"]["coverage"]["eligible_fault_runs"] == 3
    assert (
        artifact["references"]["constant_ranking_reference"]["coverage"]["eligible_fault_runs"] == 5
    )


def test_write_result_is_immutable_and_validates(tmp_path):
    root = tmp_path / "results"
    path = write_result(result("r-1", "inc-1"), root)
    write_result(result("r-1", "inc-1"), root)  # cùng nội dung: bỏ qua
    manifest = json.loads((root / "r-1" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["results"] == [
        {
            "incident_id": "inc-1",
            "run_id": "r-1",
            "created_at": "2026-11-30T10:00:00Z",
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    ]
    with pytest.raises(ResultStoreError):
        write_result(result("r-1", "inc-1", list(reversed(CANDIDATES))), root)
    with pytest.raises(ResultStoreError):
        write_result({**result("r-1", "inc-2"), "verdict": "maybe"}, root)
    with pytest.raises(ResultStoreError):
        write_result(result("../escape", "inc-3"), root)


# --- Chặn và lineage -------------------------------------------------------------------------


def test_guards_analyst_kind_split_dirty_truth_and_models(campaign, config):
    with pytest.raises(RcaEvaluationError, match="analyst_kind"):
        _evaluate(campaign, config, analyst_kind="llm_agent")
    with pytest.raises(RcaEvaluationError, match="chưa commit"):
        _evaluate(campaign, config, code={"commit": "x", "dirty": True})
    assert _evaluate(campaign, config, code={"commit": "x", "dirty": True}, allow_dirty=True)[
        "lineage"
    ]["analysis_code_dirty"]
    # Run manifest ghi split test: chặn trước khi đọc ground truth.
    manifest = campaign["runs"] / "v-c2" / "run-manifest.json"
    manifest.write_text(json.dumps({"spec": {"split": "test"}}), encoding="utf-8")
    with pytest.raises(RcaEvaluationError, match="split test"):
        _evaluate(campaign, config)
    manifest.write_text(json.dumps({"spec": {"split": "validation"}}), encoding="utf-8")
    # Ground truth khác bản detection artifact đã dùng.
    truth = campaign["runs"] / "v-c3" / "ground-truth.json"
    original = truth.read_text(encoding="utf-8")
    truth.write_text(original.replace("ai", "course"), encoding="utf-8")
    with pytest.raises(RcaEvaluationError, match="ground truth"):
        _evaluate(campaign, config)
    truth.write_text(original, encoding="utf-8")
    # Hai phương pháp trộn trong một thư mục kết quả.
    write_result(result("v-c2b", "inc-c2b", model="other"), campaign["predictions"])
    with pytest.raises(RcaEvaluationError, match="nhiều phương pháp"):
        _evaluate(campaign, config)


def test_test_split_requires_final_test_and_computes_statistics(tmp_path, config):
    runs = tmp_path / "runs"
    predictions = tmp_path / "results"
    rows = []
    for index, case in enumerate(["C2", "C2", "C3", "C3"]):
        run_id = f"test-{case.lower()}-{index}"
        rows.append(_row(run_id, case, _run(runs, run_id, case, "test"), f"i{index}", split="test"))
        order = [ROOT[case], *[s for s in CANDIDATES if s != ROOT[case]]]
        write_result(result(run_id, f"i{index}", order if index % 2 == 0 else None), predictions)
    path = tmp_path / "detection.json"
    detection = {
        "schema": "detection-evaluation-artifact.v1",
        "split": "test",
        "final_test": True,
        "runs": rows,
    }
    path.write_text(json.dumps(detection), encoding="utf-8")
    options = {
        "detection_artifact_path": path,
        "predictions_root": predictions,
        "runs_dir": runs,
        "config": config,
        "analyst_kind": "rca_engine",
        "analysis_variant_id": "engine",
        "code": CODE,
    }
    with pytest.raises(RcaEvaluationError, match="final"):
        evaluate_rca(**options)
    artifact = evaluate_rca(**options, final_test=True)
    statistics = artifact["statistics"]
    assert statistics["status"] == "computed"
    top1 = statistics["variant"]["end_to_end"]["top1"]
    # Mỗi case 2 run: một đúng rank 1, một theo thứ tự tie-break (course rank 2, ai rank 9).
    assert (top1["point"], top1["strata_sizes"], top1["status"]) == (0.5, [2, 2], "ok")
    assert 0.0 <= top1["ci_low"] <= 0.5 <= top1["ci_high"] <= 1.0


def test_lineage_and_identity(campaign, config):
    artifact = _evaluate(campaign, config)
    lineage = artifact["lineage"]
    assert (
        lineage["detection_artifact"]["sha256"]
        == hashlib.sha256(campaign["detection"].read_bytes()).hexdigest()
    )
    assert lineage["evaluation_config"]["evaluation_config_version"] == "rca-evaluation.v1"
    assert lineage["candidates_config"]["candidate_set_version"] == "service-candidates.v1"
    row = next(row for row in artifact["runs"] if row["run_id"] == "v-c2")
    prediction = campaign["predictions"] / "v-c2" / "inc-c2.json"
    assert (
        row["lineage"]["prediction_artifact_ref"]["sha256"]
        == hashlib.sha256(prediction.read_bytes()).hexdigest()
    )
    assert row["lineage"]["incident_artifact_ref"] == {"sha256": "abc"}
    assert artifact["statistics"]["status"] == "not_computed"
    assert artifact["model"]["name"] == "max-anomaly"
    assert (
        artifact["evaluation_artifact_id"] == _evaluate(campaign, config)["evaluation_artifact_id"]
    )


# --- Thống kê (ví dụ tính tay) ---------------------------------------------------------------


def test_mcnemar_exact_and_holm():
    assert mcnemar_exact(0, 0) == 1.0
    # n = 5, min = 0: P(X ≤ 0) = 1/32; hai phía 2/32.
    assert mcnemar_exact(5, 0) == pytest.approx(0.0625)
    # n = 4, min = 1: P(X ≤ 1) = (1 + 4)/16 = 5/16; hai phía 10/16.
    assert mcnemar_exact(3, 1) == pytest.approx(0.625)
    assert mcnemar_exact(2, 2) == 1.0
    # Holm: a 0,01 × 3 = 0,03; c 0,03 × 2 = 0,06; b 0,04 × 1 = 0,04 → giữ đơn điệu 0,06.
    assert holm({"a": 0.01, "b": 0.04, "c": 0.03}) == pytest.approx(
        {"a": 0.03, "c": 0.06, "b": 0.06}
    )


def test_bootstrap_hand_examples():
    # Tầng A toàn 1, tầng B toàn 0: mọi mẫu lấy lại có trung bình 0,5.
    units = [("A", "a1", 1.0), ("A", "a2", 1.0), ("B", "b1", 0.0), ("B", "b2", 0.0)]
    options = {"stratum": lambda u: u[0], "key": lambda u: u[1], "resamples": 200, "seed": 7}
    ci = bootstrap_mean_ci(units, lambda u: u[2], **options)
    assert (ci["point"], ci["ci_low"], ci["ci_high"], ci["status"]) == (0.5, 0.5, 0.5, "ok")
    # Mọi tầng một đơn vị: suy biến, không có CI.
    single = bootstrap_mean_ci(units[::2], lambda u: u[2], **options)
    assert (single["status"], single["ci_low"]) == ("degenerate", None)
    mixed = [("A", "a1", 1.0), ("A", "a2", 0.0), ("B", "b1", 1.0)]
    first = bootstrap_mean_ci(mixed, lambda u: u[2], **options)
    assert first == bootstrap_mean_ci(mixed, lambda u: u[2], **options)
    assert first["status"] == "partially_degenerate"
    # Ghép cặp: chênh lệch luôn 0,5 thì CI là [0,5; 0,5].
    pairs = [("C2", "r1", 1.0, 0.5), ("C2", "r2", 0.5, 0.0), ("C3", "r3", 1.0, 0.5)]
    diff = paired_difference_ci(pairs, resamples=100, seed=3)
    assert (diff["point"], diff["ci_low"], diff["ci_high"]) == (0.5, 0.5, 0.5)


def test_compare_rca_counts_and_final_test_statistics(campaign, config):
    primary = _evaluate(campaign, config)
    other_root = campaign["tmp"] / "results" / "constant"
    for run_id, incident in [("v-c2", "inc-c2"), ("v-c3", "inc-c3"), ("v-c4", "inc-c4")]:
        write_result(result(run_id, incident, model="constant"), other_root)
    other = _evaluate(
        campaign,
        config,
        predictions_root=other_root,
        analyst_kind="constant_ranking_reference",
        analysis_variant_id="constant",
    )
    comparison = compare_rca(primary, [other], config)
    # Chỉ v-c2 khác: phương pháp chính đúng Top-1, constant (course rank 2) sai.
    assert comparison["comparisons"]["constant"] == {
        "analyst_kind": "constant_ranking_reference",
        "n_pairs": 5,
        "primary_only_top1": 1,
        "other_only_top1": 0,
    }
    assert comparison["statistics"] == "counts_only"
    final_primary = {**primary, "final_test": True}
    final_other = {**other, "final_test": True}
    final = compare_rca(final_primary, [final_other], config)["comparisons"]["constant"]
    assert final["mcnemar_p"] == 1.0 and final["mcnemar_p_holm"] == 1.0
    assert final["mrr_difference"]["n"] == 5
    with pytest.raises(RcaEvaluationError, match="trùng"):
        compare_rca(primary, [primary], config)
    shifted = copy.deepcopy(other)
    shifted["runs"] = [row for row in shifted["runs"] if row["run_id"] != "v-c6"]
    with pytest.raises(RcaEvaluationError, match="tập eligible"):
        compare_rca(primary, [shifted], config)


def test_cli_evaluate_and_compare(campaign, capsys):
    out = campaign["tmp"] / "rca.json"
    base = [
        "evaluate-rca",
        "--detection-artifact",
        str(campaign["detection"]),
        "--predictions",
        str(campaign["predictions"]),
        "--runs-dir",
        str(campaign["runs"]),
        "--variant",
        "max-anomaly",
        "--out",
        str(out),
        "--allow-dirty",
    ]
    assert main([*base, "--analyst-kind", "rca_engine"]) == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed["coverage"]["rca_coverage"] == 0.4
    assert json.loads(out.read_text(encoding="utf-8"))["analyst_kind"] == "rca_engine"
    assert main([*base, "--analyst-kind", "human"]) == 2
    assert "analyst_kind" in capsys.readouterr().err
    compare_out = campaign["tmp"] / "compare.json"
    assert (
        main(
            ["compare-rca", "--primary", str(out), "--others", str(out), "--out", str(compare_out)]
        )
        == 2
    )


def test_rca_harness_reads_ground_truth_only_inside_evaluation():
    """Ranh giới mục 3.3: `ground-truth.json` chỉ đọc trong gói `evaluation`."""
    root = Path(__file__).parents[1] / "src" / "aiops_training" / "evaluation" / "rca"
    readers = [
        path.name
        for path in sorted(root.glob("*.py"))
        if "GROUND_TRUTH_FILE" in path.read_text(encoding="utf-8")
    ]
    assert readers == ["harness.py"]
