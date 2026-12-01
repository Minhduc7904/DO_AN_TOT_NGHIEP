"""`select-rca-baselines` (task-08 tuần 17): cờ CLI của tổ hợp, ràng buộc config_ref, mốc tham
chiếu, kiểm đầu vào đã ghim, so lượt tái lập. Không chấm run validation nào."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

import aiops_training.evaluation.rca_selection.runner as runner
from aiops_training.evaluation.detector_selection.ledger import Ledger
from aiops_training.evaluation.rca.rca_candidates import BASELINES, apply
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


def _record(tmp_path: Path, run: str = "run-1", incident: str = "inc-1") -> Path:
    path = tmp_path / f"incidents-{run}.json"
    path.write_text(
        json.dumps(
            {
                "run_id": run,
                "detector": "fused",
                "window_seconds": 30,
                "generated_at": "2026-11-30T12:00:00Z",
                "incidents": [
                    {
                        "incident_id": incident,
                        "detected_at": "2026-11-30T09:16:00Z",
                        "estimated_start_time": "2026-11-30T09:15:00Z",
                        "first_symptom": {"service": "course"},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    return path


def test_binding_rejects_other_combination_and_missing_predictions(ctx, monkeypatch, tmp_path):
    record = _record(tmp_path)
    monkeypatch.setattr(runner.Context, "validation_runs", lambda self: ["run-1"])
    monkeypatch.setattr(runner.Context, "incident_record", lambda self, d, r: record)
    combo = ctx.candidates.combinations("simplerca")[1]
    _, ref = apply(combo)
    with pytest.raises(runner.SelectionError, match="thiếu"):
        runner._check_binding(ctx, tmp_path / "pred", ref, "simplerca")  # không có file nào
    run = tmp_path / "pred" / "run-1"
    run.mkdir(parents=True)
    (run / "inc-1.json").write_text(
        json.dumps({"model": {"config_ref": ref, "name": "simplerca"}}), encoding="utf-8"
    )
    runner._check_binding(ctx, tmp_path / "pred", ref, "simplerca")
    _, other = apply(ctx.candidates.combinations("simplerca")[0])
    with pytest.raises(runner.SelectionError, match="config_ref"):
        runner._check_binding(ctx, tmp_path / "pred", other, "simplerca")


def test_reference_results_are_valid_and_deterministic(ctx, monkeypatch, tmp_path):
    record = _record(tmp_path)
    monkeypatch.setattr(runner.Context, "validation_runs", lambda self: ["run-1"])
    monkeypatch.setattr(runner.Context, "incident_record", lambda self, d, r: record)
    candidates = ctx.evaluation_config.candidates

    def order(variant: str) -> list[str]:
        path = ctx.work_dir / "results" / variant / "run-1" / "inc-1.json"
        result = json.loads(path.read_text("utf-8"))
        assert schema_errors(result) == []
        assert ranking_violations(result, candidates) == []
        return [entry["candidate"]["service"] for entry in result["ranking"]]

    for variant, kind in runner.REFERENCES.items():
        runner._reference_results(ctx, variant, kind)
    # Mốc hằng là thứ tự khai báo của service-candidates.v1 (mục 18.1).
    assert order("constant-reference") == [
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
    first = order("random-reference")
    assert sorted(first) == sorted(candidates.order)
    shutil.rmtree(ctx.work_dir / "results" / "random-reference")
    runner._reference_results(ctx, "random-reference", runner.REFERENCES["random-reference"])
    assert order("random-reference") == first  # cùng seed, cùng incident: cùng hoán vị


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


def _setup_ledger(ctx, code_tree: str = "tree-a"):
    ctx.ledger.append(
        "setup", code={"commit": "c", "code_tree": code_tree}, **runner.input_hashes(ctx)
    )


def test_score_reads_back_and_refuses_changed_code_or_orphan(ctx, monkeypatch, tmp_path):
    combo = ctx.candidates.combinations("baro")[0]
    artifact = tmp_path / "artifact.json"
    artifact.write_text("{}", encoding="utf-8")
    _setup_ledger(ctx)
    entry = ctx.ledger.append(
        "score",
        combination_id=combo.combination_id,
        artifact=str(artifact),
        artifact_sha256=runner.sha256_file(artifact),
    )
    assert runner.score(ctx, combo) == entry  # không chấm lại
    artifact.write_text("{ }", encoding="utf-8")
    with pytest.raises(runner.LedgerError, match="sha256"):
        runner.score(ctx, combo)
    other = ctx.candidates.combinations("baro")[1]
    monkeypatch.setattr(runner.Context, "code", lambda self: {"commit": "d", "code_tree": "b"})
    with pytest.raises(runner.LedgerError, match="Code đã đổi"):
        runner.score(ctx, other)
    monkeypatch.setattr(runner.Context, "code", lambda self: {"commit": "d", "code_tree": "tree-a"})
    ctx.ledger.append("prepare", anomalies_sha256={})
    orphan = ctx.out_dir / "scores" / f"{other.variant}.json"
    orphan.parent.mkdir(parents=True)
    orphan.write_text("{}", encoding="utf-8")
    with pytest.raises(runner.LedgerError, match="không ghi đè"):
        runner.score(ctx, other)


def test_setup_ignores_dataset_path_but_not_content(ctx):
    _setup_ledger(ctx)
    lines = ctx.ledger.path.read_text("utf-8").splitlines()
    entry = json.loads(lines[0])
    entry["dataset_manifest"]["path"] = "/khác/dataset-v0.json"
    ctx.ledger.path.write_text(json.dumps(entry) + "\n", encoding="utf-8")
    runner._require_setup(ctx)
    entry["dataset_manifest"]["sha256"] = "0" * 64
    ctx.ledger.path.write_text(json.dumps(entry) + "\n", encoding="utf-8")
    with pytest.raises(runner.SelectionError, match="dataset_manifest"):
        runner._require_setup(ctx)


def test_select_refuses_missing_combination(ctx):
    _setup_ledger(ctx)
    with pytest.raises(runner.SelectionError, match="chưa chấm"):
        runner.select_all(ctx)


def test_frozen_config_reproduces_selected_config_refs(ctx):
    frozen = json.loads((runner.TRAINING_ROOT / "configs" / "rca-e2-v1.json").read_text("utf-8"))
    assert set(frozen["baselines"]) == set(BASELINES)
    for baseline, entry in frozen["baselines"].items():
        combo = next(
            c
            for c in ctx.candidates.combinations(baseline)
            if c.combination_id == entry["combination_id"]
        )
        assert dict(combo.overrides) == entry["overrides"]
        assert apply(combo)[1] == entry["config_ref"], baseline


# --- Chọn RCA engine (task-05 tuần 18) ---------------------------------------------------------


@pytest.fixture()
def engine_ctx(tmp_path):
    return runner.EngineContext(
        runs_dir=tmp_path, out_dir=tmp_path / "out", work_dir=tmp_path / "work"
    )


def test_engine_context_uses_v2_and_only_engine(engine_ctx):
    from aiops_training.evaluation.rca.rca_candidates import ENGINE

    assert engine_ctx.candidates.version == "rca-candidates.v2"
    assert engine_ctx.methods == (ENGINE,) and engine_ctx.references == ()
    assert engine_ctx.required_commit == runner.RCA_CANDIDATES_V2_MERGE_COMMIT
    assert runner._analyst_kind(engine_ctx, ENGINE) == "rca_engine"


def test_engine_flags_reproduce_config_ref(engine_ctx):
    from aiops_training.cli import build_parser
    from aiops_training.rca.engine.cli import configure

    parser = build_parser()
    for combo in engine_ctx.candidates.combinations("rca-engine"):
        args = parser.parse_args(
            ["rca-engine", "--incidents", "x", "--anomalies", "y", "--telemetry", "t"]
            + ["--out-root", "o", *runner._flags(combo)]
        )
        assert configure(args).config_ref() == apply(combo)[1], combo.combination_id


def test_engine_code_must_match_frozen_commit(engine_ctx, monkeypatch):
    import subprocess

    monkeypatch.setattr(
        runner.Context, "code", lambda self: {"commit": "c", "code_tree": "t", "dirty": False}
    )
    real = subprocess.run

    def fake(args, **kwargs):
        if "diff" in args:
            return subprocess.CompletedProcess(args, 0, "src/aiops_training/rca/engine/x.py\n", "")
        return real(args, **kwargs)

    monkeypatch.setattr(runner.subprocess, "run", fake)
    with pytest.raises(runner.LedgerError, match="đóng băng|rca-candidates.v3"):
        engine_ctx.code()
    monkeypatch.setattr(
        runner.subprocess, "run", lambda args, **kw: subprocess.CompletedProcess(args, 0, "", "")
    )
    assert engine_ctx.code()["engine_frozen_at"] == runner.RCA_CANDIDATES_V2_MERGE_COMMIT


def test_engine_select_and_freeze_reproduce_combination(engine_ctx, monkeypatch):
    from aiops_training.evaluation.rca.rca_candidates import ENGINE
    from aiops_training.rca.engine.config import load_engine_config

    code = {"commit": "c", "code_tree": "tree", "dirty": False}
    monkeypatch.setattr(runner.EngineContext, "code", lambda self: code)
    engine_ctx.ledger.append("setup", code=code, **runner.input_hashes(engine_ctx))
    hits = {1: (3, 0.8), 2: (3, 0.8), 3: (4, 1.0), 4: (4, 1.0)}  # hòa ở 3 và 4: chọn tie_rank 3
    for combo in engine_ctx.candidates.combinations(ENGINE):
        artifact = engine_ctx.out_dir / "scores" / f"{combo.variant}.json"
        sha = runner._write_json(
            artifact,
            {
                "lineage": {
                    "detection_artifact": {"sha256": "d"},
                    "evaluation_config": {"sha256": "e"},
                },
                "runs": [{"run_id": "r1"}],
            },
        )
        engine_ctx.ledger.append("score_started", combination_id=combo.combination_id)
        top1, mrr = hits[combo.tie_rank]
        engine_ctx.ledger.append(
            "score",
            combination_id=combo.combination_id,
            artifact=engine_ctx.rel(artifact),
            artifact_sha256=sha,
            n=4,
            top1_hits=top1,
            mrr=mrr,
        )
    selections = runner.select_all(engine_ctx)
    chosen = selections[ENGINE]["selected"]
    combo = next(
        c for c in engine_ctx.candidates.combinations(ENGINE) if c.combination_id == chosen
    )
    assert combo.tie_rank == 3
    entry = runner.freeze(engine_ctx)
    frozen = engine_ctx.path(entry["file"])
    assert frozen.parent == engine_ctx.out_dir / "frozen"
    doc = json.loads(frozen.read_text("utf-8"))["engine"]
    assert doc["combination_id"] == combo.combination_id
    # Chạy lại theo bản ghi (config dev + cờ CLI) cho đúng config_ref lúc chọn.
    from aiops_training.cli import build_parser
    from aiops_training.rca.engine.cli import configure

    args = build_parser().parse_args(
        ["rca-engine", "--incidents", "x", "--anomalies", "y", "--telemetry", "t"]
        + ["--out-root", "o", "--config", str(engine_ctx.path(doc["config"]["path"]))]
        + doc["cli_flags"]
    )
    assert configure(args).config_ref() == doc["config_ref"] == apply(combo)[1]
    assert load_engine_config().sha256 == doc["config"]["sha256"]


def _git(*args):
    import subprocess

    return subprocess.run(
        ["git", "-C", str(runner.TRAINING_ROOT), *args], capture_output=True, text=True
    )


def test_engine_frozen_pathspec_on_real_history():
    """Pathspec đóng băng: bắt thay đổi code engine, bỏ qua runner chọn và file freeze."""
    if _git("cat-file", "-e", runner.RCA_CANDIDATES_MERGE_COMMIT).returncode != 0:
        pytest.skip("Lịch sử git không đủ sâu")
    since_v1 = _git(
        "diff",
        "--name-only",
        runner.RCA_CANDIDATES_MERGE_COMMIT,
        "HEAD",
        "--",
        *runner.ENGINE_FROZEN_PATHS,
    ).stdout.split()
    assert any("rca/engine/" in path for path in since_v1)
    assert not any("rca_selection" in path or "rca-engine-v1.json" in path for path in since_v1)


def test_committed_engine_freeze_reproduces_config_ref():
    """`configs/rca-engine-v1.json` đã commit: config dev + cờ CLI cho đúng `config_ref` đã ghi."""
    from aiops_training.cli import build_parser
    from aiops_training.evaluation.detection.harness import sha256_file
    from aiops_training.rca.engine.cli import configure

    doc = json.loads((runner.TRAINING_ROOT / "configs" / "rca-engine-v1.json").read_text("utf-8"))
    engine = doc["engine"]
    config_path = runner.TRAINING_ROOT / engine["config"]["path"]
    assert sha256_file(config_path) == engine["config"]["sha256"]
    args = build_parser().parse_args(
        ["rca-engine", "--incidents", "x", "--anomalies", "y", "--telemetry", "t"]
        + ["--out-root", "o", "--config", str(config_path), *engine["cli_flags"]]
    )
    assert configure(args).config_ref() == engine["config_ref"]


def test_fmt_edge_cases():
    from aiops_training.evaluation.rca_selection.report import fmt

    assert [fmt(v) for v in (0.0002, -0.0002, 1.9996, 0.5, 0.8333, 2.0, None, True)] == [
        "0",
        "0",
        "2",
        "0,5",
        "0,833",
        "2",
        "—",
        "có",
    ]
