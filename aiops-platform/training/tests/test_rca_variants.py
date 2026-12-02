"""So ghép cặp biến thể E3/E5 và họ giả thuyết khai báo trước (task-01 tuần 19).

RCA evaluation artifact dựng bằng `evaluate_rca` thật trên detection artifact và prediction dựng tay
(như test_rca_harness). Số kỳ vọng tính tay ở comment từng test.
"""

from __future__ import annotations

import copy
import dataclasses
import hashlib
import json
from pathlib import Path

import pytest

from aiops_training.cli import main
from aiops_training.evaluation.rca.config import load_rca_config
from aiops_training.evaluation.rca.harness import RcaEvaluationError, evaluate_rca
from aiops_training.evaluation.rca.stats import holm, mcnemar_exact
from aiops_training.evaluation.rca.variants import (
    compare_family,
    compare_variants,
    load_comparison_config,
)
from aiops_training.rca.results import write_result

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
ROOT = {"C2": "course", "C3": "ai"}
RUNS = [("test-c2-a", "C2"), ("test-c2-b", "C2"), ("test-c3-a", "C3"), ("test-c3-b", "C3")]
ARTIFACT = "artifact_quality_report"
E3 = [
    "rq4-trace-keep50",
    "rq4-trace-keep10",
    "rq4-log-no-trace-id",
    "rq4-drop-m",
    "rq4-drop-t",
    "rq4-drop-l",
]
E5_RCA = ["e5-evidence-m", "e5-evidence-mt", "e5-no-graph", "e5-no-temporal"]


@pytest.fixture(scope="module")
def config():
    return load_rca_config()


@pytest.fixture(scope="module")
def comparison():
    return load_comparison_config()


def _prediction(run_id, incident, *, model, config_ref, first=None, verdict="ranked"):
    order = []
    if verdict == "ranked":
        order = (
            list(CANDIDATES) if first is None else [first, *[s for s in CANDIDATES if s != first]]
        )
    return {
        "rca_result_schema_version": "0",
        "incident_id": incident,
        "run_id": run_id,
        "created_at": "2026-12-08T10:00:00Z",
        "window": {"start": "2026-12-08T09:40:00Z", "end": "2026-12-08T09:45:00Z"},
        "telemetry_quality": {"status": "partial"},
        "verdict": verdict,
        "model": {"name": model, "version": "1", "graph_ref": None, "config_ref": config_ref},
        "symptom": {"service": "gateway", "signal": "latency", "first_seen": None},
        "ranking": [
            {
                "rank": index + 1,
                "candidate": {"service": service, "component": None, "dependency_identity": None},
                "score": float(len(order) - index),
                "mechanism": None,
                "propagation_path": [],
                "evidence": [],
            }
            for index, service in enumerate(order)
        ],
    }


class Campaign:
    """Bốn fault run test (2 case × 2 run) dùng chung ground truth cho mọi điều kiện."""

    def __init__(self, tmp: Path, final_test: bool = True) -> None:
        self.tmp = tmp
        self.final_test = final_test
        self.split = "test" if final_test else "validation"
        self.runs = tmp / "runs"
        self.refs = {}
        for run_id, case in self._runs():
            directory = self.runs / run_id
            directory.mkdir(parents=True)
            (directory / "run-manifest.json").write_text(
                json.dumps({"run_id": run_id, "spec": {"split": self.split}}), encoding="utf-8"
            )
            path = directory / "ground-truth.json"
            path.write_text(
                json.dumps({"run_id": run_id, "root_cause_service": ROOT[case]}), encoding="utf-8"
            )
            self.refs[run_id] = {
                "path": str(path),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }

    def _runs(self):
        prefix = "test" if self.final_test else "val"
        return [(run_id.replace("test", prefix), case) for run_id, case in RUNS]

    def detection(
        self,
        name,
        *,
        condition="rq4-full",
        matched=None,
        excluded=None,
        detector="fused",
        source="artifact_quality_report",
        other_reasons=None,
        source_of=None,
        drop_runs=(),
    ):
        """`matched`: run → incident (mặc định `inc-<run>`); `excluded`: run → lý do loại;
        `condition`: `analysis_variant_id` của artifact được phân tích (`rq4-full` là đầy đủ)."""
        rows = []
        for run_id, case in self._runs():
            if run_id in drop_runs:
                continue
            incident = (matched or {}).get(run_id, f"inc-{run_id}")
            reasons = (excluded or {}).get(run_id, [])
            full_id = f"{run_id}--raw"
            identity = (
                {
                    "artifact_id": full_id,
                    "variant_kind": "full",
                    "analysis_variant_id": None,
                    "source_artifact_id": None,
                    "quality_reasons": ["truncated_modality:traces"],
                    "other_reasons": None,
                }
                if condition == "rq4-full"
                else {
                    "artifact_id": f"{full_id}--{condition}",
                    "variant_kind": "degraded",
                    "analysis_variant_id": condition,
                    "source_artifact_id": (source_of or {}).get(run_id, full_id),
                    "quality_reasons": ["truncated_modality:traces", "filtered_by_degradation:x"],
                    "other_reasons": other_reasons or ["truncated_modality:traces"],
                }
            )
            rows.append(
                {
                    "run_id": run_id,
                    "slot_id": run_id,
                    "split": self.split,
                    "scenario_id": case,
                    "case_id": case,
                    "case_verification_status": "run",
                    "repeat_index": 2,
                    "inclusion_status": "excluded" if reasons else "eligible",
                    "exclusion_reasons": reasons,
                    "matched_incident_id": incident,
                    "detected": incident is not None,
                    "telemetry_quality_status": "fail" if reasons else "partial",
                    "telemetry_quality_source": source,
                    "telemetry_artifact": identity if source == ARTIFACT else None,
                    "evaluation_start": "2026-12-08T09:00:00Z",
                    "evaluation_end": "2026-12-08T10:00:00Z",
                    "lineage": {"run_ground_truth_ref": self.refs[run_id]},
                }
            )
        data = {
            "schema": "detection-evaluation-artifact.v1",
            "evaluation_artifact_id": f"det-{name}",
            "split": self.split,
            "final_test": self.final_test,
            "detector": detector,
            "detector_config_version": "detector-e1.v1",
            "incident_config_version": "incident-e1.v1",
            "evaluation_config_version": "detection-evaluation.v1",
            "window_seconds": 30,
            "step_seconds": 15,
            "runs": rows,
        }
        path = self.tmp / f"detection-{name}.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def rca(
        self,
        detection: Path,
        name: str,
        outcomes: dict,
        *,
        model="rca-engine",
        config_ref="rca-engine-dev.v1#rca-engine:aaa",
        kind="rca_engine",
    ):
        """`outcomes`: run → service hạng 1, "insufficient", hoặc None (không có prediction)."""
        root = self.tmp / "results" / name
        root.mkdir(parents=True, exist_ok=True)
        for run_id, case in self._runs():
            value = outcomes.get(run_id, ROOT[case])
            if value is None:
                continue
            verdict = "insufficient_evidence" if value == "insufficient" else "ranked"
            write_result(
                _prediction(
                    run_id,
                    f"inc-{run_id}",
                    model=model,
                    config_ref=config_ref,
                    first=None if verdict != "ranked" else value,
                    verdict=verdict,
                ),
                root,
            )
        return evaluate_rca(
            detection_artifact_path=detection,
            predictions_root=root,
            runs_dir=self.runs,
            config=load_rca_config(),
            analyst_kind=kind,
            analysis_variant_id=name,
            final_test=self.final_test,
            code=CODE,
        )


def _e3(camp, overrides=None):
    """Mốc và đủ 6 biến thể E3. `overrides`: điều kiện → (kwargs của detection, outcomes)."""
    full = camp.rca(camp.detection("full"), "full", {})
    variants = {}
    for condition in E3:
        detection_kwargs, outcomes = (overrides or {}).get(condition, ({}, {}))
        detection = camp.detection(condition, condition=condition, **detection_kwargs)
        variants[condition] = camp.rca(detection, condition, outcomes)
    return full, variants


def _keep10_scenario(camp):
    """keep10: c2-a đúng; c2-b insufficient; c3-a không incident matched; c3-b bị loại vì quality
    fail do suy giảm (lý do ngoài suy giảm đã có ở bản đầy đủ)."""
    p = "test" if camp.final_test else "val"
    return {
        "rq4-trace-keep10": (
            {
                "matched": {f"{p}-c3-a": None},
                "excluded": {f"{p}-c3-b": ["telemetry_quality_fail"]},
            },
            {f"{p}-c2-b": "insufficient"},
        )
    }


def test_compare_variants_end_to_end_delta_and_statistics(tmp_path, config, comparison):
    camp = Campaign(tmp_path)
    full, variants = _e3(camp, _keep10_scenario(camp))
    result = compare_variants(full, variants, config, comparison)
    assert result["holm_family"] == {"name": "e3-telemetry", "size": 6, "conditions": sorted(E3)}
    entry = result["conditions"]["rq4-trace-keep10"]
    # Mốc đúng 4/4; keep10 chỉ test-c2-a đúng.
    assert entry["n_pairs"] == 4
    assert entry["reference"] == {"top1": 1.0, "top3": 1.0, "mrr": 1.0}
    assert entry["variant"] == {"top1": 0.25, "top3": 0.25, "mrr": 0.25}
    assert entry["delta"] == {"top1": -0.75, "top3": -0.75, "mrr": -0.75}
    assert (entry["reference_only_top1"], entry["variant_only_top1"]) == (3, 0)
    assert entry["variant_status_counts"] == {
        "excluded:telemetry_quality_fail": 1,
        "insufficient_evidence": 1,
        "no_matched_incident": 1,
        "ranked": 1,
    }
    pair = next(item for item in entry["pairs"] if item["run_id"] == "test-c2-b")
    assert (pair["variant_status"], pair["delta"]["mrr"], pair["repeat_index"]) == (
        "insufficient_evidence",
        -1.0,
        2,
    )
    assert entry["per_case"] == {
        "C2": {"n_pairs": 2, "delta_top1": -0.5, "delta_mrr": -0.5},
        "C3": {"n_pairs": 2, "delta_top1": -1.0, "delta_mrr": -1.0},
    }
    assert entry["reference_side"]["rca_coverage"] == 1.0
    # Coverage riêng của artifact biến thể: mẫu số là run eligible của nó (c3-b bị loại), 1/3.
    assert entry["variant_side"]["rca_coverage"] == pytest.approx(1 / 3)
    # McNemar (3, 0): 2 · 1/8 = 0,25; năm điều kiện còn lại không cặp bất đồng: p = 1.
    # Holm m = 6: 6 · 0,25 = 1,5 → 1; mọi p hiệu chỉnh bằng 1.
    assert entry["mcnemar_p"] == pytest.approx(0.25)
    assert {name: e["mcnemar_p_holm"] for name, e in result["conditions"].items()} == {
        name: pytest.approx(1.0) for name in E3
    }
    # Bootstrap ghép cặp phân tầng theo case (seed cố định): C2 có delta MRR {0, −1}, C3 {−1, −1}.
    ci = entry["delta_ci"]["mrr"]
    assert ci["point"] == pytest.approx(-0.75)
    assert ci["status"] == "partially_degenerate" or ci["status"] == "ok"
    assert -1.0 <= ci["ci_low"] < ci["point"] < ci["ci_high"] <= -0.5
    assert (
        ci
        == compare_variants(full, variants, config, comparison)["conditions"]["rq4-trace-keep10"][
            "delta_ci"
        ]["mrr"]
    )
    assert result["statistics"] == "computed"
    assert result["method"]["name"] == "rca-engine"
    assert result["comparison_config"]["path"] == "configs/rca-comparison-v1.json"


def test_counts_only_outside_test_split(tmp_path, config, comparison):
    camp = Campaign(tmp_path, final_test=False)
    full, variants = _e3(camp, _keep10_scenario(camp))
    result = compare_variants(full, variants, config, comparison)
    entry = result["conditions"]["rq4-trace-keep10"]
    assert result["statistics"] == "counts_only"
    assert (entry["reference_only_top1"], entry["variant_only_top1"]) == (3, 0)
    assert "mcnemar_p" not in entry and "delta_ci" not in entry


def test_variant_set_must_match_a_declared_family(tmp_path, config, comparison):
    camp = Campaign(tmp_path)
    full, variants = _e3(camp)
    # Chọn bớt điều kiện sau khi xem số làm đổi họ Holm: từ chối.
    with pytest.raises(RcaEvaluationError, match="không khớp họ"):
        compare_variants(
            full, {"rq4-trace-keep10": variants["rq4-trace-keep10"]}, config, comparison
        )
    with pytest.raises(RcaEvaluationError, match="chưa khai báo"):
        compare_variants(full, {**variants, "rq4-trace-keep25": full}, config, comparison)


def _replace(variants, condition, artifact):
    return {**variants, condition: artifact}


def test_variant_pairing_rules(tmp_path, config, comparison):
    camp = Campaign(tmp_path)
    full, variants = _e3(camp)

    def build(name, condition="rq4-trace-keep10", outcomes=None, **kwargs):
        return camp.rca(camp.detection(name, condition=condition, **kwargs), name, outcomes or {})

    def rejects(artifact, match, condition="rq4-trace-keep10", reference=full, cfg=config):
        with pytest.raises(RcaEvaluationError, match=match):
            compare_variants(reference, _replace(variants, condition, artifact), cfg, comparison)

    # Run của mốc vắng trong biến thể: ghép sai tập run.
    rejects(build("absent", drop_runs=("test-c3-b",)), "không có trong artifact biến thể")
    # Bị loại vì lý do không phải do suy giảm.
    rejects(build("missing", excluded={"test-c3-b": ["telemetry_quality_missing"]}), "bị loại vì")
    rejects(
        build(
            "new-reason",
            excluded={"test-c3-b": ["telemetry_quality_fail"]},
            other_reasons=["truncated_modality:traces", "partial_modality:traces"],
        ),
        "bị loại vì",
    )
    # Nhãn điều kiện khác artifact thật; artifact không dẫn xuất từ mốc.
    rejects(build("label", condition="rq4-trace-keep50"), "không phải rq4-trace-keep10")
    rejects(build("source", source_of={"test-c2-a": "other--raw"}), "không dẫn xuất")
    # Detection chấm bằng gate của runner (ở biến thể hoặc ở mốc).
    rejects(build("gate", source="run_manifest"), "quality-reports")
    runner_full = camp.rca(camp.detection("full-gate", source="run_manifest"), "fg", {})
    rejects(variants["rq4-trace-keep10"], "quality-reports", reference=runner_full)
    # Cùng detection artifact với mốc.
    rejects(full, "cùng detection artifact")
    # Engine khác cấu hình: hai yếu tố cùng đổi.
    other_config = camp.rca(
        camp.detection("cfg", condition="rq4-trace-keep10"),
        "cfg",
        {},
        config_ref="rca-engine-dev.v1#rca-engine:bbb",
    )
    rejects(other_config, "config_ref")
    # Có incident matched nhưng không có prediction nào (ví dụ --predictions sai thư mục).
    silent = build("no-pred", outcomes={run_id: None for run_id, _ in RUNS})
    assert silent["model"] is None
    rejects(silent, "kiểm --predictions")
    # Ground truth khác bản của mốc.
    shifted = copy.deepcopy(variants["rq4-trace-keep10"])
    shifted["runs"][0]["lineage"]["run_ground_truth_ref"] = {"sha256": "x"}
    rejects(shifted, "ground truth")
    # --config khác config đã chấm artifact (seed/số lần bootstrap sẽ sai).
    rejects(variants["rq4-trace-keep10"], "--config", cfg=dataclasses.replace(config, sha256="x"))
    # Khác phương pháp.
    manual = camp.rca(
        camp.detection("manual", condition="rq4-trace-keep10"),
        "manual",
        {},
        model="base-manual-auto",
        config_ref="base-manual-auto.v1#x",
        kind="manual_baseline_auto",
    )
    rejects(manual, "analyst_kind")


def test_diagnostic_only_variant_row_is_a_miss(tmp_path, config, comparison):
    camp = Campaign(tmp_path)
    full, variants = _e3(camp)
    broken = copy.deepcopy(variants["rq4-drop-l"])
    row = next(row for row in broken["runs"] if row["run_id"] == "test-c3-a")
    row.update(
        inclusion_status="diagnostic_only",
        end_to_end_top1_hit=False,
        end_to_end_top3_hit=False,
        end_to_end_reciprocal_rank=0.0,
    )
    entry = compare_variants(full, _replace(variants, "rq4-drop-l", broken), config, comparison)[
        "conditions"
    ]["rq4-drop-l"]
    assert entry["variant_status_counts"] == {"diagnostic_only": 1, "ranked": 3}
    assert entry["delta"]["top1"] == -0.25


def test_variant_without_matched_incidents_is_all_miss(tmp_path, config, comparison):
    """rq4-drop-m trên pilot C2: detector không ra incident nào nên không phương pháp nào có
    prediction; artifact không có `model`. Đó là kết quả hợp lệ (mọi run miss)."""
    camp = Campaign(tmp_path)
    none_matched = {run_id: None for run_id, _ in RUNS}
    full, variants = _e3(camp, {"rq4-drop-m": ({"matched": none_matched}, {})})
    assert variants["rq4-drop-m"]["model"] is None
    entry = compare_variants(full, variants, config, comparison)["conditions"]["rq4-drop-m"]
    assert entry["method_verified"] is False
    assert entry["delta"] == {"top1": -1.0, "top3": -1.0, "mrr": -1.0}
    assert entry["variant_status_counts"] == {"no_matched_incident": 4}


def test_rca_config_and_detector_factors(tmp_path, config, comparison):
    camp = Campaign(tmp_path)
    detection = camp.detection("full")
    full = camp.rca(detection, "full", {})
    variants = {
        name: camp.rca(detection, name, {}, config_ref=f"rca-engine-dev.v1#e:{name}")
        for name in E5_RCA
    }
    variants["e5-no-graph"] = camp.rca(
        detection, "no-graph", {"test-c3-a": "ai-worker"}, config_ref="rca-engine-dev.v1#e:ng"
    )
    robust = camp.detection("rz", detector="robust_z")
    variants["e5-detector-robust-z"] = camp.rca(robust, "rz", {})
    result = compare_variants(full, variants, config, comparison)
    assert result["holm_family"]["name"] == "e5-ablation"
    assert result["conditions"]["e5-no-graph"]["delta"]["top1"] == pytest.approx(-0.25)
    assert result["conditions"]["e5-detector-robust-z"]["delta"]["top1"] == 0.0

    def rejects(condition, artifact, match):
        with pytest.raises(RcaEvaluationError, match=match):
            compare_variants(full, _replace(variants, condition, artifact), config, comparison)

    rejects("e5-no-graph", camp.rca(detection, "same", {}), "không có gì bị tắt")
    rejects(
        "e5-no-graph",
        camp.rca(camp.detection("x"), "x", {}, config_ref="rca-engine-dev.v1#e:x"),
        "cùng detection artifact",
    )
    empty = camp.rca(
        detection, "empty", {r: None for r, _ in RUNS}, config_ref="rca-engine-dev.v1#e:y"
    )
    rejects("e5-no-graph", empty, "kiểm --predictions")
    rejects("e5-detector-robust-z", camp.rca(camp.detection("f2"), "f2", {}), "cùng detector")


def _family_artifacts(camp, conditions_engine_miss):
    artifacts = {}
    for condition, engine_miss in conditions_engine_miss.items():
        detection = camp.detection(condition, condition=condition)
        engine = camp.rca(detection, f"{condition}-engine", engine_miss)
        manual = camp.rca(
            detection,
            f"{condition}-manual",
            {run_id: "identity" for run_id, _ in RUNS},
            model="base-manual-auto",
            config_ref="base-manual-auto.v1#x",
            kind="manual_baseline_auto",
        )
        artifacts[condition] = [engine, manual]
    return artifacts


def test_family_holm_across_conditions(tmp_path, config, comparison):
    camp = Campaign(tmp_path)
    # keep10: engine đúng 3/4, manual sai cả 4 → (3, 0); drop-t: engine 4/4, manual 0/4 → (4, 0).
    artifacts = _family_artifacts(
        camp, {"rq4-trace-keep10": {"test-c3-b": "ai-worker"}, "rq4-drop-t": {}}
    )
    result = compare_family("e3-engine-vs-manual", artifacts, config, comparison)
    keep10 = result["hypotheses"]["e3-trace-keep10"]
    drop_t = result["hypotheses"]["e3-drop-t"]
    assert (keep10["primary_only_top1"], keep10["other_only_top1"]) == (3, 0)
    assert (drop_t["primary_only_top1"], drop_t["other_only_top1"]) == (4, 0)
    # p: 2/8 = 0,25 và 2/16 = 0,125; Holm m = 2: 0,125 · 2 = 0,25; max(0,25; 0,25 · 1) = 0,25.
    assert keep10["mcnemar_p"] == pytest.approx(0.25)
    assert drop_t["mcnemar_p"] == pytest.approx(0.125)
    assert keep10["mcnemar_p_holm"] == drop_t["mcnemar_p_holm"] == pytest.approx(0.25)
    assert result["holm_family_size"] == 2
    assert keep10["mrr_difference"]["point"] > 0
    with pytest.raises(RcaEvaluationError, match="cần đúng một artifact"):
        compare_family(
            "e3-engine-vs-manual",
            {"rq4-trace-keep10": artifacts["rq4-trace-keep10"]},
            config,
            comparison,
        )
    doubled = {**artifacts, "rq4-drop-t": [*artifacts["rq4-drop-t"], artifacts["rq4-drop-t"][0]]}
    with pytest.raises(RcaEvaluationError, match="cần đúng một artifact"):
        compare_family("e3-engine-vs-manual", doubled, config, comparison)
    with pytest.raises(RcaEvaluationError, match="không thuộc họ"):
        compare_family("e3-engine-vs-manual", {**artifacts, "rq4-drop-l": []}, config, comparison)
    # Artifact gán nhầm điều kiện.
    swapped = {"rq4-trace-keep10": artifacts["rq4-drop-t"], "rq4-drop-t": artifacts["rq4-drop-t"]}
    with pytest.raises(RcaEvaluationError, match="không phải rq4-trace-keep10"):
        compare_family("e3-engine-vs-manual", swapped, config, comparison)
    with pytest.raises(RcaEvaluationError, match="chưa khai báo"):
        compare_family("e9", artifacts, config, comparison)


def test_family_without_matched_incidents(tmp_path, config, comparison):
    camp = Campaign(tmp_path)
    artifacts = _family_artifacts(camp, {"rq4-trace-keep10": {}})
    none = camp.detection("t-none", condition="rq4-drop-t", matched={r: None for r, _ in RUNS})
    artifacts["rq4-drop-t"] = [
        camp.rca(none, "e", {}),
        camp.rca(
            none,
            "m",
            {},
            model="base-manual-auto",
            config_ref="base-manual-auto.v1#x",
            kind="manual_baseline_auto",
        ),
    ]
    result = compare_family("e3-engine-vs-manual", artifacts, config, comparison)
    drop_t = result["hypotheses"]["e3-drop-t"]
    assert drop_t["method_verified"] == {"primary": False, "other": False}
    assert (drop_t["n_pairs"], drop_t["primary_only_top1"], drop_t["other_only_top1"]) == (4, 0, 0)
    # Có incident matched mà manual không có prediction: không được coi là miss hợp lệ.
    matched = camp.detection("t-m", condition="rq4-drop-t")
    artifacts["rq4-drop-t"] = [
        camp.rca(matched, "e2", {}),
        camp.rca(
            matched,
            "m2",
            {r: None for r, _ in RUNS},
            model="base-manual-auto",
            config_ref="base-manual-auto.v1#x",
            kind="manual_baseline_auto",
        ),
    ]
    with pytest.raises(RcaEvaluationError, match="kiểm --predictions"):
        compare_family("e3-engine-vs-manual", artifacts, config, comparison)


def test_minimum_detectable_effect_of_e3_family():
    """Con số ghi ở bản đăng ký trước: với Holm m = 2, giả thuyết có p nhỏ nhất cần p thô
    < 0,025; khi mọi cặp bất đồng cùng chiều cần ít nhất 7 cặp."""
    assert mcnemar_exact(6, 0) == pytest.approx(0.03125) and mcnemar_exact(6, 0) > 0.025
    assert mcnemar_exact(7, 0) == pytest.approx(0.015625) and mcnemar_exact(7, 0) < 0.025
    # Có cặp ngược chiều thì cần nhiều hơn: (8, 1) cho p ≈ 0,039.
    assert mcnemar_exact(8, 1) == pytest.approx(0.0390625)
    assert holm({"a": 0.015625, "b": 0.03125}) == pytest.approx({"a": 0.03125, "b": 0.03125})


def test_comparison_config_declares_families(comparison):
    family = comparison.families["e3-engine-vs-manual"]
    assert [(h.condition, h.primary, h.other) for h in family] == [
        ("rq4-trace-keep10", "rca-engine", "base-manual-auto"),
        ("rq4-drop-t", "rca-engine", "base-manual-auto"),
    ]
    assert comparison.evaluation_config_version == "rca-evaluation.v1"
    assert comparison.variant_families["e3-telemetry"] == frozenset(E3)
    assert {c for c, f in comparison.conditions.items() if f == "telemetry"} == set(E3)
    assert comparison.variant_families["e5-ablation"] == frozenset(
        [*E5_RCA, "e5-detector-robust-z"]
    )


def test_cli_compare_variants_and_family(tmp_path, capsys):
    camp = Campaign(tmp_path)
    full, variants = _e3(camp, _keep10_scenario(camp))
    paths = {}
    for name, artifact in [("full", full), *variants.items()]:
        paths[name] = tmp_path / f"{name}.json"
        paths[name].write_text(json.dumps(artifact), encoding="utf-8")
    variants_args = []
    for condition in E3:
        variants_args += ["--variant", f"{condition}={paths[condition]}"]
    base = ["compare-variants", "--reference", str(paths["full"])]
    out = tmp_path / "variants.json"
    assert main([*base, *variants_args, "--out", str(out)]) == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed["rq4-trace-keep10"]["delta"]["top1"] == -0.75
    assert main([*base, *variants_args, "--out", str(out)]) == 2  # không ghi đè artifact
    other = ["--out", str(tmp_path / "v2.json")]
    assert main([*base, *variants_args, "--variant", "bad", *other]) == 2
    broken = [item.replace(str(paths["rq4-drop-l"]), "/khong/co.json") for item in variants_args]
    assert main([*base, *broken, *other]) == 2
    assert "không đọc được" in capsys.readouterr().err
    family_out = tmp_path / "family.json"
    family = [
        "compare-family",
        "--family",
        "e3-engine-vs-manual",
        "--artifact",
        f"rq4-trace-keep10={paths['rq4-trace-keep10']}",
        "--out",
        str(family_out),
    ]
    assert main(family) == 2
    assert "cần đúng một artifact" in capsys.readouterr().err
