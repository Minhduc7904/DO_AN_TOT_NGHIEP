"""`select-rca-baselines` (task-08 tuần 17): cờ CLI của tổ hợp, ràng buộc config_ref, mốc tham
chiếu, kiểm đầu vào đã ghim, so lượt tái lập. Không chấm run validation nào."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import aiops_training.evaluation.rca_selection.runner as runner
from aiops_training.evaluation.detector_selection.ledger import Ledger
from aiops_training.evaluation.rca.rca_candidates import BASELINES, apply
from aiops_training.evaluation.rca.references import constant_ranking
from aiops_training.rca.schema import ranking_violations, schema_errors


@pytest.fixture()
def ctx(tmp_path):
    return runner.Context(runs_dir=tmp_path, out_dir=tmp_path / "out", work_dir=tmp_path / "work")


def test_flags_match_cli_options_of_each_baseline(ctx):
    from aiops_training.cli import build_parser

    parser = build_parser()
    for baseline in BASELINES:
        for combo in ctx.candidates.combinations(baseline):
            command = "rca-baselines" if baseline in runner.INTERNAL else baseline
            required = {
                "rca-baselines": ["--incidents", "x", "--anomalies", "y", "--out-root", "z"],
            }.get(command, ["--incidents", "x", "--telemetry", "t", "--out-root", "z"])
            args = parser.parse_args([command, *required, *runner._flags(combo)])
            for key, value in combo.overrides.items():
                assert float(getattr(args, key)) == float(value), (combo.combination_id, key)


def test_binding_rejects_results_of_another_combination(ctx, tmp_path):
    combo = ctx.candidates.combinations("simplerca")[1]
    _, ref = apply(combo)
    run = tmp_path / "pred" / "run-1"
    run.mkdir(parents=True)
    (run / "inc-1.json").write_text(
        json.dumps({"model": {"config_ref": ref, "name": "simplerca"}}), encoding="utf-8"
    )
    runner._check_binding(tmp_path / "pred", ref, "simplerca")
    _, other = apply(ctx.candidates.combinations("simplerca")[0])
    with pytest.raises(runner.SelectionError, match="config_ref"):
        runner._check_binding(tmp_path / "pred", other, "simplerca")


def test_reference_results_are_valid_and_constant_follows_tie_break(ctx, monkeypatch, tmp_path):
    record = {
        "run_id": "run-1",
        "detector": "fused",
        "window_seconds": 30,
        "generated_at": "2026-11-30T12:00:00Z",
        "incidents": [
            {
                "incident_id": "inc-1",
                "detected_at": "2026-11-30T09:16:00Z",
                "estimated_start_time": "2026-11-30T09:15:00Z",
                "first_symptom": {"service": "course"},
            }
        ],
    }
    path = tmp_path / "incidents.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    monkeypatch.setattr(runner.Context, "validation_runs", lambda self: ["run-1"])
    monkeypatch.setattr(runner.Context, "incident_record", lambda self, d, r: path)
    candidates = ctx.evaluation_config.candidates
    for variant, kind in runner.REFERENCES.items():
        runner._reference_results(ctx, variant, kind)
        result = json.loads(
            (ctx.work_dir / "results" / variant / "run-1" / "inc-1.json").read_text("utf-8")
        )
        assert schema_errors(result) == []
        assert ranking_violations(result, candidates) == []
    constant = json.loads(
        (ctx.work_dir / "results" / "constant-reference" / "run-1" / "inc-1.json").read_text(
            "utf-8"
        )
    )
    order = [entry["candidate"]["service"] for entry in constant["ranking"]]
    assert order == constant_ranking(candidates)


def test_declared_inputs_are_checked(ctx):
    inputs = runner.input_hashes(ctx)
    runner._check_declared(ctx, inputs)  # đúng như ghim
    run = next(iter(inputs["incident_records"]["fused"]))
    changed = json.loads(json.dumps(inputs))
    changed["incident_records"]["fused"][run] = "0" * 64
    with pytest.raises(runner.SelectionError, match="incident record"):
        runner._check_declared(ctx, changed)
    changed = json.loads(json.dumps(inputs))
    changed["detection_artifact"]["sha256"] = "0" * 64
    with pytest.raises(runner.SelectionError, match="Detection artifact"):
        runner._check_declared(ctx, changed)


def test_compare_reports_different_predictions(ctx, tmp_path):
    def write(directory: Path, sha: str) -> None:
        ledger = Ledger(directory / "ledger.jsonl")
        ledger.append(
            "score",
            combination_id="baro-pre_seconds600",
            predictions_sha256={"r/i.json": sha},
            top1_hits=1,
            mrr=0.5,
        )
        for baseline in BASELINES:
            selection = directory / "selections" / f"{baseline}.json"
            selection.parent.mkdir(parents=True, exist_ok=True)
            selection.write_text(json.dumps({"selected": baseline}), encoding="utf-8")

    write(ctx.out_dir, "a")
    write(tmp_path / "other", "a")
    assert runner.compare(ctx, tmp_path / "other")["predictions_identical"]
    write(tmp_path / "third", "b")
    result = runner.compare(ctx, tmp_path / "third")
    assert not result["predictions_identical"] and result["selections_identical"]
