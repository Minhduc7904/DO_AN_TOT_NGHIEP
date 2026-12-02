"""So ghép cặp biến thể E3/E5 và họ giả thuyết khai báo trước (task-01 tuần 19).

RCA evaluation artifact dựng bằng `evaluate_rca` thật trên detection artifact và prediction dựng tay
(như test_rca_harness). Số kỳ vọng tính tay ở comment từng test.
"""

from __future__ import annotations

import copy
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

    def detection(self, name, *, matched=None, excluded=(), detector="fused", source=None):
        """`matched`: run → incident (mặc định mọi run có incident `inc-<run>`)."""
        rows = []
        for run_id, case in self._runs():
            incident = (matched or {}).get(run_id, f"inc-{run_id}")
            row = {
                "run_id": run_id,
                "slot_id": run_id,
                "split": self.split,
                "scenario_id": case,
                "case_id": case,
                "case_verification_status": "run",
                "repeat_index": 2,
                "inclusion_status": "excluded" if run_id in excluded else "eligible",
                "exclusion_reasons": ["telemetry_quality_fail"] if run_id in excluded else [],
                "matched_incident_id": incident,
                "detected": incident is not None,
                "telemetry_quality_status": "partial",
                "telemetry_quality_source": source,
                "evaluation_start": "2026-12-08T09:00:00Z",
                "evaluation_end": "2026-12-08T10:00:00Z",
                "lineage": {"run_ground_truth_ref": self.refs[run_id]},
            }
            rows.append(row)
        data = {
            "schema": "detection-evaluation-artifact.v1",
            "evaluation_artifact_id": f"det-{name}",
            "split": self.split,
            "final_test": self.final_test,
            "detector": detector,
            "detector_config_version": "detector-e1.v1",
            "incident_config_version": "incident-e1.v1",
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


def _setup(tmp_path, final_test=True):
    camp = Campaign(tmp_path, final_test)
    full = camp.rca(camp.detection("full", source="run_manifest"), "full", {})
    prefix = "test" if final_test else "val"
    # keep10: a đúng; b insufficient; c3-a không có incident matched; c3-b bị detection loại.
    keep10_det = camp.detection(
        "keep10",
        matched={f"{prefix}-c3-a": None},
        excluded=(f"{prefix}-c3-b",),
        source="artifact_quality_report",
    )
    keep10 = camp.rca(keep10_det, "keep10", {f"{prefix}-c2-b": "insufficient"})
    drop_t = camp.rca(camp.detection("drop-t", source="artifact_quality_report"), "drop-t", {})
    return camp, full, keep10, drop_t


def test_compare_variants_end_to_end_delta_and_statistics(tmp_path, config, comparison):
    camp, full, keep10, drop_t = _setup(tmp_path)
    result = compare_variants(
        full, {"rq4-trace-keep10": keep10, "rq4-drop-t": drop_t}, config, comparison
    )
    entry = result["conditions"]["rq4-trace-keep10"]
    # Mốc đúng 4/4; keep10 chỉ test-c2-a đúng: insufficient, không matched, bị loại đều là miss.
    assert entry["n_pairs"] == 4
    assert entry["reference"] == {"top1": 1.0, "top3": 1.0, "mrr": 1.0}
    assert entry["variant"] == {"top1": 0.25, "top3": 0.25, "mrr": 0.25}
    assert entry["delta"] == {"top1": -0.75, "top3": -0.75, "mrr": -0.75}
    assert (entry["reference_only_top1"], entry["variant_only_top1"]) == (3, 0)
    assert entry["variant_not_eligible"] == {"test-c3-b": ["telemetry_quality_fail"]}
    assert entry["per_case"] == {
        "C2": {"n_pairs": 2, "delta_top1": -0.5, "delta_mrr": -0.5},
        "C3": {"n_pairs": 2, "delta_top1": -1.0, "delta_mrr": -1.0},
    }
    # McNemar (3, 0): 2 · 1/8 = 0,25; drop-t không cặp bất đồng: 1. Holm m = 2: 0,5 và 1.
    assert entry["mcnemar_p"] == pytest.approx(0.25)
    assert entry["mcnemar_p_holm"] == pytest.approx(0.5)
    assert result["conditions"]["rq4-drop-t"]["mcnemar_p_holm"] == pytest.approx(1.0)
    assert entry["delta_ci"]["mrr"]["point"] == pytest.approx(-0.75)
    assert result["statistics"] == "computed"
    assert result["method"]["name"] == "rca-engine"
    assert result["comparison_config"]["path"] == "configs/rca-comparison-v1.json"


def test_counts_only_outside_test_split(tmp_path, config, comparison):
    _, full, keep10, _ = _setup(tmp_path, final_test=False)
    result = compare_variants(full, {"rq4-trace-keep10": keep10}, config, comparison)
    entry = result["conditions"]["rq4-trace-keep10"]
    assert result["statistics"] == "counts_only"
    assert (entry["reference_only_top1"], entry["variant_only_top1"]) == (3, 0)
    assert "mcnemar_p" not in entry and "delta_ci" not in entry


def test_variant_pairing_rules(tmp_path, config, comparison):
    camp, full, keep10, _ = _setup(tmp_path)
    with pytest.raises(RcaEvaluationError, match="chưa khai báo"):
        compare_variants(full, {"rq4-trace-keep25": keep10}, config, comparison)
    # Telemetry: cùng detection artifact với mốc thì không phải biến thể.
    with pytest.raises(RcaEvaluationError, match="cùng detection artifact"):
        compare_variants(full, {"rq4-trace-keep10": full}, config, comparison)
    # Telemetry: model.config_ref khác (engine khác cấu hình) là hai yếu tố cùng đổi.
    other_config = camp.rca(
        camp.detection("k2", source="artifact_quality_report"),
        "k2",
        {},
        config_ref="rca-engine-dev.v1#rca-engine:bbb",
    )
    with pytest.raises(RcaEvaluationError, match="config_ref"):
        compare_variants(full, {"rq4-trace-keep10": other_config}, config, comparison)
    # Telemetry: detection của biến thể chấm bằng gate của runner (không phải artifact suy giảm).
    runner_gate = camp.rca(camp.detection("k3", source="run_manifest"), "k3", {})
    with pytest.raises(RcaEvaluationError, match="quality-reports"):
        compare_variants(full, {"rq4-trace-keep10": runner_gate}, config, comparison)
    # Ground truth khác bản của mốc.
    shifted = copy.deepcopy(keep10)
    shifted["runs"][0]["lineage"]["run_ground_truth_ref"] = {"sha256": "x"}
    with pytest.raises(RcaEvaluationError, match="ground truth"):
        compare_variants(full, {"rq4-trace-keep10": shifted}, config, comparison)
    # Khác phương pháp.
    manual = camp.rca(
        camp.detection("k4", source="artifact_quality_report"),
        "k4",
        {},
        model="base-manual-auto",
        config_ref="base-manual-auto.v1#x",
        kind="manual_baseline_auto",
    )
    with pytest.raises(RcaEvaluationError, match="analyst_kind|phương pháp"):
        compare_variants(full, {"rq4-trace-keep10": manual}, config, comparison)


def test_rca_config_and_detector_factors(tmp_path, config, comparison):
    camp = Campaign(tmp_path)
    detection = camp.detection("full", source="run_manifest")
    full = camp.rca(detection, "full", {})
    # Ablation RCA: cùng detection artifact, config_ref khác.
    no_graph = camp.rca(
        detection, "no-graph", {"test-c3-a": "ai-worker"}, config_ref="rca-engine-dev.v1#e:ng"
    )
    result = compare_variants(full, {"e5-no-graph": no_graph}, config, comparison)
    assert result["conditions"]["e5-no-graph"]["delta"]["top1"] == pytest.approx(-0.25)
    same = camp.rca(detection, "same", {})
    with pytest.raises(RcaEvaluationError, match="không có gì bị tắt"):
        compare_variants(full, {"e5-no-graph": same}, config, comparison)
    # Ablation RCA trên detection khác: hai yếu tố cùng đổi.
    with pytest.raises(RcaEvaluationError, match="cùng detection artifact"):
        compare_variants(
            full,
            {
                "e5-no-graph": camp.rca(
                    camp.detection("x"), "x", {}, config_ref="rca-engine-dev.v1#e:ng2"
                )
            },
            config,
            comparison,
        )
    # Detector: detector khác, cùng config RCA.
    robust = camp.rca(camp.detection("rz", detector="robust_z"), "rz", {})
    entry = compare_variants(full, {"e5-detector-robust-z": robust}, config, comparison)
    assert entry["conditions"]["e5-detector-robust-z"]["delta"]["top1"] == 0.0
    with pytest.raises(RcaEvaluationError, match="cùng detector"):
        compare_variants(
            full,
            {"e5-detector-robust-z": camp.rca(camp.detection("f2"), "f2", {})},
            config,
            comparison,
        )


def test_family_holm_across_conditions(tmp_path, config, comparison):
    camp = Campaign(tmp_path)
    artifacts = {}
    # keep10: engine đúng 3/4, manual sai cả 4 → (3, 0); drop-t: engine 4/4, manual 0/4 → (4, 0).
    for condition, engine_miss in (
        ("rq4-trace-keep10", {"test-c3-b": "ai-worker"}),
        ("rq4-drop-t", {}),
    ):
        detection = camp.detection(condition, source="artifact_quality_report")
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
    missing = {"rq4-trace-keep10": artifacts["rq4-trace-keep10"]}
    with pytest.raises(RcaEvaluationError, match="cần đúng một artifact"):
        compare_family("e3-engine-vs-manual", missing, config, comparison)
    doubled = {**artifacts, "rq4-drop-t": [*artifacts["rq4-drop-t"], artifacts["rq4-drop-t"][0]]}
    with pytest.raises(RcaEvaluationError, match="cần đúng một artifact"):
        compare_family("e3-engine-vs-manual", doubled, config, comparison)
    with pytest.raises(RcaEvaluationError, match="chưa khai báo"):
        compare_family("e9", artifacts, config, comparison)


def test_minimum_detectable_effect_of_e3_family():
    """Con số ghi ở bản đăng ký trước: Holm m = 2 cần ≥ 7 cặp bất đồng cùng chiều."""
    assert holm({"a": mcnemar_exact(6, 0), "b": 1.0})["a"] == pytest.approx(0.0625)
    assert mcnemar_exact(6, 0) == pytest.approx(0.03125) and mcnemar_exact(6, 0) > 0.025
    assert mcnemar_exact(7, 0) == pytest.approx(0.015625) and mcnemar_exact(7, 0) < 0.025


def test_comparison_config_declares_e3_family(comparison):
    family = comparison.families["e3-engine-vs-manual"]
    assert [(h.condition, h.primary, h.other) for h in family] == [
        ("rq4-trace-keep10", "rca-engine", "base-manual-auto"),
        ("rq4-drop-t", "rca-engine", "base-manual-auto"),
    ]
    assert comparison.evaluation_config_version == "rca-evaluation.v1"
    assert {c for c, f in comparison.conditions.items() if f == "telemetry"} == {
        "rq4-trace-keep50",
        "rq4-trace-keep10",
        "rq4-log-no-trace-id",
        "rq4-drop-m",
        "rq4-drop-t",
        "rq4-drop-l",
    }


def test_cli_compare_variants_and_family(tmp_path, capsys):
    camp, full, keep10, _ = _setup(tmp_path)
    paths = {}
    for name, artifact in (("full", full), ("keep10", keep10)):
        paths[name] = tmp_path / f"{name}.json"
        paths[name].write_text(json.dumps(artifact), encoding="utf-8")
    out = tmp_path / "variants.json"
    args = [
        "compare-variants",
        "--reference",
        str(paths["full"]),
        "--variant",
        f"rq4-trace-keep10={paths['keep10']}",
        "--out",
        str(out),
    ]
    assert main(args) == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed["rq4-trace-keep10"]["delta"]["top1"] == -0.75
    assert main(args) == 2  # không ghi đè artifact
    assert main([*args[:-1], str(tmp_path / "v2.json"), "--variant", "bad"]) == 2
    family_out = tmp_path / "family.json"
    assert (
        main(
            [
                "compare-family",
                "--family",
                "e3-engine-vs-manual",
                "--artifact",
                f"rq4-trace-keep10={paths['keep10']}",
                "--out",
                str(family_out),
            ]
        )
        == 2
    )
    assert "cần đúng một artifact" in capsys.readouterr().err


def test_variant_without_any_prediction_is_all_miss(tmp_path, config, comparison):
    """rq4-drop-m trên pilot C2: detector không ra incident nào, nên không phương pháp nào có
    prediction và artifact không có `model`. Đó là kết quả hợp lệ (mọi run miss)."""
    camp, full, _, _ = _setup(tmp_path)
    none_matched = {run_id: None for run_id, _ in RUNS}
    silent = camp.rca(
        camp.detection("drop-m", matched=none_matched, source="artifact_quality_report"),
        "drop-m",
        {},
    )
    assert silent["model"] is None
    entry = compare_variants(full, {"rq4-drop-m": silent}, config, comparison)["conditions"][
        "rq4-drop-m"
    ]
    assert entry["method_verified"] is False
    assert entry["delta"] == {"top1": -1.0, "top3": -1.0, "mrr": -1.0}
    assert (entry["reference_only_top1"], entry["variant_only_top1"]) == (4, 0)
    # Có prediction mà không có model: không xác định được phương pháp.
    broken = copy.deepcopy(silent)
    broken["runs"][0]["lineage"]["prediction_artifact_ref"] = {"sha256": "x"}
    with pytest.raises(RcaEvaluationError, match="không có model"):
        compare_variants(full, {"rq4-drop-m": broken}, config, comparison)

    # Họ giả thuyết: điều kiện không có prediction khớp phương pháp theo analyst_kind.
    detection = camp.detection("t-none", matched=none_matched, source="artifact_quality_report")
    artifacts = {
        "rq4-drop-t": [
            camp.rca(detection, "e", {}),
            camp.rca(
                detection,
                "m",
                {},
                model="base-manual-auto",
                config_ref="base-manual-auto.v1#x",
                kind="manual_baseline_auto",
            ),
        ]
    }
    keep10 = camp.detection("k-ok", source="artifact_quality_report")
    artifacts["rq4-trace-keep10"] = [
        camp.rca(keep10, "e2", {}),
        camp.rca(
            keep10,
            "m2",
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
    assert result["hypotheses"]["e3-trace-keep10"]["method_verified"] == {
        "primary": True,
        "other": True,
    }
