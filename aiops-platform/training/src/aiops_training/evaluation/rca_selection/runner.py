"""Chọn tham số baseline RCA trên validation theo `rca-candidates.v1` (evaluation-protocol-v1 mục
6.1.4; task-08 tuần 17) và chọn RCA engine theo `rca-candidates.v2` (mục 6.1.5; task-05 tuần 18,
`EngineContext`: chỉ 4 tổ hợp engine, ledger `evaluations/rca-engine-validation-v1/`, code chấm
điểm đóng băng ở merge commit của v2, freeze ghi `configs/rca-engine-v1.json`).

Thứ tự: `setup` → `prepare` → `score` (27 tổ hợp và hai mốc tham chiếu) → `select` → `graph`
→ `freeze` → `report` (graph chạy trước freeze vì freeze ghi vào `configs/`, làm code bẩn).
Cơ chế giống `select-detectors` (task-06 tuần 16):

- mọi lần chấm chạy trên commit chứa merge commit của PR khai báo `rca-candidates.v1` (PR #121),
  code training không có thay đổi chưa commit, cùng nội dung code với lúc `setup`;
- mỗi lần chấm, chọn, freeze là một dòng ledger chỉ ghi thêm; tổ hợp đã chấm không chấm lại (đọc
  lại artifact và kiểm sha256);
- đầu vào cố định (tập ứng viên, config đã ghim, incident record, detection artifact, dataset) so
  sha256 với dòng `setup` ở mọi bước.

Mỗi tổ hợp chạy qua đúng lệnh CLI của baseline (`rca-baselines`, `base-manual-auto`, `simplerca`,
`baro`) với cờ tương ứng tham số của tổ hợp; `config_ref` của kết quả phải bằng `config_ref` của
tổ hợp (`rca_candidates.apply`). Bảng anomalies fused và static được sinh lại từ feature bằng
`detector-e1.v1` và phải trùng sha256 mà incident record đã commit ghi (`lineage.anomalies_sha256`).

Đầu ra nhỏ (ledger, evaluation artifact, prediction, lựa chọn, bảng) trong `out_dir` (mặc định
`evaluations/rca-validation-v1/`, commit); bảng anomalies và kết quả trung gian trong `work_dir`
(mặc định `artifacts/rca-validation-v1/`, không commit).
"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ...anomaly.detectors import build_detector
from ...anomaly.run import detect
from ...cli import main as cli_main
from ...rca.baselines import load_incident_record
from ...rca.results import write_result
from ...rca.schema import SCHEMA_VERSION
from ..detection.harness import sha256_file, slots_from_dataset
from ..detector_selection.ledger import Ledger, LedgerError, scoring_code
from ..rca.config import DEFAULT_RCA_EVALUATION_CONFIG, TRAINING_ROOT, load_rca_config
from ..rca.harness import evaluate_rca
from ..rca.rca_candidates import (
    BASELINES,
    ENGINE,
    INTERNAL,
    Combination,
    Scored,
    apply,
    load_rca_candidates,
    select,
)
from ..rca.references import CONSTANT, RANDOM, constant_ranking, random_ranking

#: Merge commit của PR #121 (task-07 tuần 17, `rca-candidates.v1`) trên `main`.
RCA_CANDIDATES_MERGE_COMMIT = "6229cd66bf57878824034827d0c1f4fd04f48f60"
#: Merge commit của PR #128 (task-04 tuần 18, `rca-candidates.v2`) trên `main`.
RCA_CANDIDATES_V2_MERGE_COMMIT = "000a67d130faea4c1972a35a1f8826d7ec3422a0"
#: Code chấm điểm đóng băng ở merge commit của v2 (`execution.change_rule`): mọi code và config
#: training, trừ chính runner chọn (thay đổi của task-05) và file ghi lựa chọn mà freeze sinh ra.
ENGINE_FROZEN_PATHS = (
    "src",
    "configs",
    "baselines",
    "pyproject.toml",
    "uv.lock",
    ":(exclude)src/aiops_training/evaluation/rca_selection",
    ":(exclude)configs/rca-engine-v1.json",
)
DETECTORS = ("fused", "static")
REFERENCES = {"constant-reference": CONSTANT, "random-reference": RANDOM}


class SelectionError(RuntimeError):
    pass


@dataclass
class Context:
    """Lượt chọn baseline (`rca-candidates.v1`, task-08 tuần 17)."""

    runs_dir: Path
    training_root: Path = TRAINING_ROOT
    dataset_path: Path | None = None
    out_dir: Path | None = None
    work_dir: Path | None = None
    required_commit: str = RCA_CANDIDATES_MERGE_COMMIT
    #: Thư mục kết quả mặc định, file tập ứng viên, nhãn của lượt.
    name: str = "rca-validation-v1"
    candidates_file: str = "rca-candidates-v1.json"
    label: str = "rca-candidates.v1"
    methods: tuple[str, ...] = BASELINES
    references: tuple[str, ...] = tuple(REFERENCES)

    def __post_init__(self) -> None:
        root = self.training_root
        self.dataset_path = self.dataset_path or (
            root.parent / "experiments" / "datasets" / "dataset-v0.json"
        )
        # Lượt chính ghi config đã freeze vào `configs/`; lượt tái lập ghi vào thư mục của nó.
        self.freeze_dir = root / "configs" if self.out_dir is None else self.out_dir / "frozen"
        self.out_dir = self.out_dir or root / "evaluations" / self.name
        self.work_dir = self.work_dir or root / "artifacts" / self.name
        self.candidates_path = root / "configs" / self.candidates_file
        self.candidates = load_rca_candidates(self.candidates_path)
        self.dataset = json.loads(self.dataset_path.read_text("utf-8"))
        self.evaluation_config_path = DEFAULT_RCA_EVALUATION_CONFIG
        self.evaluation_config = load_rca_config(self.evaluation_config_path)
        self.detector_config = json.loads(
            (root / "configs" / "detector-e1-v1.json").read_text("utf-8")
        )
        self.ledger = Ledger(self.out_dir / "ledger.jsonl")

    def code(self) -> dict[str, Any]:
        return scoring_code(self.training_root, self.required_commit, self.label)

    def validation_runs(self) -> list[str]:
        return [s.run_id for s in slots_from_dataset(self.dataset, "validation") if s.run_id]

    def telemetry(self, run_id: str) -> Path:
        return self.runs_dir / run_id / "telemetry"

    def incident_record(self, detector: str, run_id: str) -> Path:
        """Incident record của detector-e1.v1 trên validation (task-06 tuần 16, đã commit)."""
        return (
            self.training_root
            / "evaluations"
            / "validation-v1"
            / "e1"
            / "incidents"
            / detector
            / f"{run_id}.json"
        )

    def anomalies(self, detector: str, run_id: str) -> Path:
        return self.work_dir / "anomalies" / detector / run_id / f"anomalies-{detector}.parquet"

    def detection_artifact(self) -> Path:
        return self.training_root / self.detector_config["selected"]["fused"]["artifact"]

    def rel(self, path: Path) -> str:
        """Đường dẫn theo gốc training; ngoài đó thì theo gốc repo (dataset manifest), để ledger
        không phụ thuộc checkout."""
        resolved = path.resolve()
        for base, prefix in ((self.training_root, ""), (self.training_root.parents[1], "<repo>/")):
            try:
                return prefix + str(resolved.relative_to(base.resolve()))
            except ValueError:
                continue
        return str(path)

    def path(self, rel: str) -> Path:
        if rel.startswith("<repo>/"):
            return self.training_root.parents[1] / rel.removeprefix("<repo>/")
        return self.training_root / rel


@dataclass
class EngineContext(Context):
    """Lượt chọn RCA engine (`rca-candidates.v2`, task-05 tuần 18): chỉ tổ hợp của engine, không
    chấm lại baseline hay mốc tham chiếu (đã có ở `rca-validation-v1`)."""

    required_commit: str = RCA_CANDIDATES_V2_MERGE_COMMIT
    name: str = "rca-engine-validation-v1"
    candidates_file: str = "rca-candidates-v2.json"
    label: str = "rca-candidates.v2"
    methods: tuple[str, ...] = (ENGINE,)
    references: tuple[str, ...] = ()

    def code(self) -> dict[str, Any]:
        code = super().code()
        changed = subprocess.run(
            [
                "git",
                "-C",
                str(self.training_root),
                "diff",
                "--name-only",
                self.required_commit,
                "HEAD",
                "--",
                *ENGINE_FROZEN_PATHS,
            ],
            capture_output=True,
            text=True,
        )
        if changed.returncode != 0 or changed.stdout.strip():
            raise LedgerError(
                "Code chấm điểm của engine khác merge commit của rca-candidates.v2 "
                f"({self.required_commit[:7]}): {changed.stdout.split()[:5] or changed.stderr}; "
                "đổi code thì ra rca-candidates.v3"
            )
        return {**code, "engine_frozen_at": self.required_commit}


def _write_json(path: Path, data: Any) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return sha256_file(path)


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text("utf-8"))


def _verified(ctx: Context, rel: str, sha: str, what: str) -> Path:
    path = ctx.path(rel)
    if not path.exists() or sha256_file(path) != sha:
        raise LedgerError(f"{what}: {rel} thiếu hoặc khác sha256 đã ghi trong ledger")
    return path


# --- setup ---------------------------------------------------------------------------------------


def input_hashes(ctx: Context) -> dict[str, Any]:
    """sha256 của mọi đầu vào cố định; mỗi bước so lại với dòng `setup`."""

    def ref(path: Path) -> dict[str, str]:
        return {"path": ctx.rel(path), "sha256": sha256_file(path)}

    return {
        "rca_candidates": {**ref(ctx.candidates_path), "version": ctx.candidates.version},
        "evaluation_config": {
            **ref(ctx.evaluation_config_path),
            "version": ctx.evaluation_config.version,
        },
        "dataset_manifest": {**ref(ctx.dataset_path), "dataset_id": ctx.dataset.get("dataset_id")},
        "detection_artifact": ref(ctx.detection_artifact()),
        "incident_records": {
            detector: {
                run: sha256_file(ctx.incident_record(detector, run))
                for run in ctx.validation_runs()
            }
            for detector in DETECTORS
        },
    }


def _check_declared(ctx: Context, inputs: dict[str, Any]) -> None:
    """Đầu vào phải đúng như tập ứng viên ghim và như detector-e1.v1 đã chọn."""
    data = ctx.candidates.data
    for rel, pin in data["pinned_configs"].items():
        if sha256_file(ctx.path(rel)) != pin["sha256"]:
            raise SelectionError(f"{rel} khác sha256 ghim trong {ctx.candidates.version}")
    pinned = data["common_inputs"]["incident_records"]
    for run, sha in inputs["incident_records"]["fused"].items():
        rel = ctx.rel(ctx.incident_record("fused", run))
        if pinned.get(rel) != sha:
            raise SelectionError(f"{rel}: incident record khác bản ghim trong tập ứng viên")
    if len(pinned) != len(inputs["incident_records"]["fused"]):
        raise SelectionError("Tập run validation khác tập incident record đã ghim")
    expected = ctx.detector_config["selected"]["fused"]["artifact_sha256"]
    if inputs["detection_artifact"]["sha256"] != expected:
        raise SelectionError("Detection artifact khác bản detector-e1.v1 đã chọn cho fused")
    artifact = _read_json(ctx.detection_artifact())
    if artifact.get("split") != "validation" or artifact.get("final_test"):
        raise SelectionError("Detection artifact không phải validation")


def setup(ctx: Context) -> dict[str, Any]:
    code = ctx.code()
    if ctx.ledger.find("setup"):
        return _require_setup(ctx)
    inputs = input_hashes(ctx)
    _check_declared(ctx, inputs)
    slots = [s for s in ctx.dataset["slots"] if s.get("run_id") in ctx.validation_runs()]
    if any(slot["split"] != "validation" for slot in slots):
        raise SelectionError("Chỉ chấm run validation")
    return ctx.ledger.append("setup", code=code, **inputs, validation_runs=ctx.validation_runs())


def _require_setup(ctx: Context) -> dict[str, Any]:
    entries = ctx.ledger.find("setup")
    if not entries:
        raise SelectionError("Chưa chạy setup: ledger chưa có dòng setup")
    entry = entries[0]
    current = input_hashes(ctx)

    def identity(value: Any) -> Any:
        # So nội dung (sha256, version, dataset_id), không so đường dẫn: chạy lại từ checkout khác
        # vẫn dùng được ledger đã commit.
        if isinstance(value, dict) and "sha256" in value:
            return {k: v for k, v in value.items() if k != "path"}
        return value

    changed = sorted(
        name for name, value in current.items() if identity(entry.get(name)) != identity(value)
    )
    if changed:
        raise SelectionError(
            f"Đầu vào đã đổi so với lúc setup: {changed}; bắt đầu ledger mới (thư mục kết quả mới)"
        )
    return entry


def _require_same_code(ctx: Context, code: dict[str, Any]) -> None:
    expected = _require_setup(ctx)["code"]["code_tree"]
    if code["code_tree"] != expected:
        raise LedgerError(
            f"Code đã đổi so với lúc setup ({code['code_tree']} ≠ {expected}): bắt đầu ledger mới"
        )


# --- prepare: sinh lại anomalies của detector-e1.v1 --------------------------------------------


def prepare(ctx: Context) -> dict[str, Any]:
    """Sinh `anomalies-{fused,static}.parquet` từ feature 30 s của run validation bằng
    `detector-e1.v1`; sha256 phải trùng `lineage.anomalies_sha256` của incident record đã commit."""
    _require_setup(ctx)
    produced: dict[str, dict[str, str]] = {detector: {} for detector in DETECTORS}
    for detector in DETECTORS:
        section = ctx.detector_config["detectors"][detector]
        version = ctx.detector_config["selected"][detector]["detector_config_version"]
        for run in ctx.validation_runs():
            table = ctx.anomalies(detector, run)
            record = _read_json(ctx.incident_record(detector, run))
            expected = record["lineage"]["anomalies_sha256"]
            if not (table.exists() and sha256_file(table) == expected):
                detect(
                    ctx.telemetry(run) / "features-w30",
                    build_detector(detector, section),
                    table.parent,
                    config={"detector_config_version": version, **section},
                )
            actual = sha256_file(table)
            if actual != expected:
                raise SelectionError(
                    f"{run}: anomalies-{detector} sinh lại có sha256 {actual}, incident record ghi "
                    f"{expected}"
                )
            produced[detector][run] = actual
    if not ctx.ledger.find("prepare"):
        ctx.ledger.append("prepare", anomalies_sha256=produced)
    return {"anomalies_sha256": produced}


# --- chấm ---------------------------------------------------------------------------------------


def _flags(combo: Combination) -> list[str]:
    """Cờ CLI của tổ hợp; tham số dạng dict (trọng số của engine) thành `K=v,K=v`."""
    flags = []
    for key, value in combo.overrides.items():
        if isinstance(value, dict):
            value = ",".join(f"{k}={v}" for k, v in value.items())
        flags.append(f"--{key.replace('_', '-')}={value}")
    return flags


def _analyst_kind(ctx: Context, baseline: str) -> str:
    if baseline == ENGINE:
        return "rca_engine"
    if baseline in INTERNAL:
        data = _read_json(ctx.path("configs/rca-baselines-v1.json"))
        return data["baselines"][baseline]["analyst_kind"]
    name = {
        "base-manual-auto": "base-manual-auto-v1.json",
        "simplerca": "simplerca-v1.json",
        "baro": "baro-v1.json",
    }[baseline]
    return _read_json(ctx.path(f"configs/{name}"))["analyst_kind"]


def _run_cli(args: list[str]) -> dict[str, Any]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli_main(args)
    if code != 0:
        raise SelectionError(f"{args[0]} thoát mã {code}: {err.getvalue().strip()[-1500:]}")
    lines = [line for line in out.getvalue().splitlines() if line.startswith("{")]
    return json.loads(lines[-1]) if lines else {}


def _run_combination(ctx: Context, combo: Combination, results: Path) -> None:
    for run in ctx.validation_runs():
        telemetry = ctx.telemetry(run)
        incidents = str(ctx.incident_record("fused", run))
        if combo.baseline == ENGINE:
            args = [
                ENGINE,
                "--incidents",
                incidents,
                "--anomalies",
                str(ctx.anomalies("fused", run)),
                "--telemetry",
                str(telemetry),
                "--features",
                str(telemetry / "features-w30"),
                "--out-root",
                str(results),
                "--variant",
                combo.variant,
            ]
        elif combo.baseline in INTERNAL:
            args = [
                "rca-baselines",
                "--incidents",
                incidents,
                "--anomalies",
                str(ctx.anomalies("fused", run)),
                "--static-anomalies",
                str(ctx.anomalies("static", run)),
                "--telemetry",
                str(telemetry),
                "--baseline",
                combo.baseline,
                "--out-root",
                str(results),
                f"--variant-suffix=-r{combo.tie_rank}",
            ]
        else:
            args = [
                combo.baseline,
                "--incidents",
                incidents,
                "--telemetry",
                str(telemetry),
                "--out-root",
                str(results),
                "--variant",
                combo.variant,
            ]
            if combo.baseline == "simplerca":
                args += ["--features", str(telemetry / "features-w30")]
        _run_cli(args + _flags(combo))


def _refuse_orphan(ctx: Context, variant: str) -> None:
    """Artifact đã ghi mà ledger chưa có `score` (dừng giữa `_record_score`): số đã ra đĩa, không
    chấm lại âm thầm; xóa tay kèm ghi chú nếu thật sự cần."""
    path = ctx.out_dir / "scores" / f"{variant}.json"
    if path.exists():
        raise LedgerError(f"{path} có sẵn nhưng ledger không có dòng score: không ghi đè")


def _expected_incidents(ctx: Context) -> set[str]:
    return {
        f"{record.run_id}/{incident.incident_id}"
        for record in (
            load_incident_record(ctx.incident_record("fused", run)) for run in ctx.validation_runs()
        )
        for incident in record.incidents
    }


def _check_binding(
    ctx: Context, predictions: Path, expected_ref: str, model_name: str
) -> list[Path]:
    """Mỗi incident fused của run validation có đúng một prediction, đúng tổ hợp."""
    files = sorted(path for path in predictions.glob("*/*.json") if path.name != "manifest.json")
    found = {f"{path.parent.name}/{path.stem}" for path in files}
    expected = _expected_incidents(ctx)
    if found != expected:
        raise SelectionError(
            f"{predictions}: prediction không khớp incident (thiếu {sorted(expected - found)[:3]}, "
            f"thừa {sorted(found - expected)[:3]})"
        )
    for path in files:
        model = _read_json(path)["model"]
        if model["config_ref"] != expected_ref or model["name"] != model_name:
            raise SelectionError(
                f"{path}: model {model['name']} / config_ref {model['config_ref']} khác tổ hợp "
                f"{model_name} / {expected_ref}"
            )
    return files


def _evaluate(ctx: Context, variant: str, analyst_kind: str, code: dict[str, Any]) -> dict:
    return evaluate_rca(
        detection_artifact_path=ctx.detection_artifact(),
        predictions_root=ctx.work_dir / "results" / variant,
        runs_dir=ctx.runs_dir,
        config=ctx.evaluation_config,
        analyst_kind=analyst_kind,
        analysis_variant_id=variant,
        code=code,
    )


def _archive(ctx: Context, variant: str) -> dict[str, str]:
    """Chép prediction (đã kiểm theo manifest của result store) vào `out_dir/predictions/`."""
    source = ctx.work_dir / "results" / variant
    target = ctx.out_dir / "predictions" / variant
    if target.exists():
        shutil.rmtree(target)
    shas = {}
    for path in sorted(source.rglob("*")):
        if path.is_file() and path.suffix in (".json", ".jsonl"):
            dest = target / path.relative_to(source)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)
            relative = path.relative_to(source)
            # Prediction là <run_id>/<incident_id>.json; graph và timings không vào phép so.
            if len(relative.parts) == 2 and path.name not in ("manifest.json", "timings.jsonl"):
                shas[str(relative)] = sha256_file(path)
    return shas


def _record_score(
    ctx: Context, entry: dict[str, Any], variant: str, artifact: dict[str, Any], code: dict
) -> dict[str, Any]:
    path = ctx.out_dir / "scores" / f"{variant}.json"
    sha = _write_json(path, artifact)
    predictions = _archive(ctx, variant)
    end_to_end = artifact["summary"]["end_to_end"]
    return ctx.ledger.append(
        "score",
        **entry,
        variant=variant,
        artifact=ctx.rel(path),
        artifact_sha256=sha,
        predictions_sha256=predictions,
        n=end_to_end["n"],
        top1_hits=end_to_end["top1_hits"],
        top3_hits=end_to_end["top3_hits"],
        mrr=end_to_end["mrr"],
        code_commit=code["commit"],
    )


def score(ctx: Context, combo: Combination) -> dict[str, Any]:
    """Chấm một tổ hợp; tổ hợp đã có dòng `score` thì đọc lại (kiểm sha256), không chấm lại."""
    done = ctx.ledger.find("score", combination_id=combo.combination_id)
    if done:
        _verified(ctx, done[-1]["artifact"], done[-1]["artifact_sha256"], combo.combination_id)
        return done[-1]
    code = ctx.code()
    _require_same_code(ctx, code)
    if not ctx.ledger.find("prepare"):
        raise SelectionError("Chưa chạy prepare")
    _, expected_ref = apply(combo)
    _refuse_orphan(ctx, combo.variant)
    ctx.ledger.append(
        "score_started",
        combination_id=combo.combination_id,
        config_ref=expected_ref,
        code_commit=code["commit"],
    )
    try:
        results = ctx.work_dir / "results"
        stale = results / combo.variant
        if stale.exists():
            # Kết quả trung gian của lần chấm đã ghi score_failed: làm lại từ đầu.
            shutil.rmtree(stale)
        _run_combination(ctx, combo, results)
        # model.name của mọi baseline là tên baseline.
        _check_binding(ctx, results / combo.variant, expected_ref, combo.baseline)
        artifact = _evaluate(ctx, combo.variant, _analyst_kind(ctx, combo.baseline), code)
        return _record_score(
            ctx,
            {
                "baseline": combo.baseline,
                "combination_id": combo.combination_id,
                "tie_rank": combo.tie_rank,
                "overrides": dict(combo.overrides),
                "config_ref": expected_ref,
            },
            combo.variant,
            artifact,
            code,
        )
    except Exception as error:
        ctx.ledger.append(
            "score_failed",
            combination_id=combo.combination_id,
            error=f"{type(error).__name__}: {error}"[:2000],
            code_commit=code["commit"],
        )
        raise


def _reference_results(ctx: Context, variant: str, kind: str) -> None:
    """RcaIncidentResult của mốc hằng/ngẫu nhiên cho mọi incident fused của run validation; điểm
    giảm dần theo thứ hạng (10..1) để thỏa luật ranking."""
    candidates = ctx.evaluation_config.candidates
    seed = _read_json(ctx.evaluation_config_path)["references"]["random_seed"]
    root = ctx.work_dir / "results" / variant
    for run in ctx.validation_runs():
        record = load_incident_record(ctx.incident_record("fused", run))
        for incident in record.incidents:
            order = (
                constant_ranking(candidates)
                if kind == CONSTANT
                else random_ranking(candidates, seed, record.run_id, incident.incident_id)
            )
            write_result(
                {
                    "rca_result_schema_version": SCHEMA_VERSION,
                    "incident_id": incident.incident_id,
                    "run_id": record.run_id,
                    "created_at": record.generated_at,
                    "window": {
                        "start": incident.estimated_start_time.isoformat().replace("+00:00", "Z"),
                        "end": incident.detected_at.isoformat().replace("+00:00", "Z"),
                    },
                    "telemetry_quality": None,
                    "model": {
                        "name": variant,
                        "version": "1",
                        "graph_ref": None,
                        "config_ref": f"{ctx.evaluation_config.version}#{variant}",
                        "parameters": {"seed": seed} if kind == RANDOM else {},
                    },
                    "symptom": dict(incident.symptom),
                    "verdict": "ranked",
                    "ranking": [
                        {
                            "rank": position + 1,
                            "candidate": {
                                "service": service,
                                "component": None,
                                "dependency_identity": None,
                            },
                            "score": float(len(order) - position),
                            "mechanism": None,
                            "propagation_path": [],
                            "evidence": [],
                        }
                        for position, service in enumerate(order)
                    ],
                },
                root,
            )


def score_reference(ctx: Context, variant: str) -> dict[str, Any]:
    done = ctx.ledger.find("score", combination_id=variant)
    if done:
        _verified(ctx, done[-1]["artifact"], done[-1]["artifact_sha256"], variant)
        return done[-1]
    code = ctx.code()
    _require_same_code(ctx, code)
    kind = REFERENCES[variant]
    stale = ctx.work_dir / "results" / variant
    if stale.exists():
        shutil.rmtree(stale)
    ctx.ledger.append("score_started", combination_id=variant, code_commit=code["commit"])
    _reference_results(ctx, variant, kind)
    artifact = _evaluate(ctx, variant, kind, code)
    return _record_score(
        ctx,
        {"baseline": "reference", "combination_id": variant, "tie_rank": None},
        variant,
        artifact,
        code,
    )


def score_all(ctx: Context) -> list[dict[str, Any]]:
    entries = [
        score(ctx, combo) for method in ctx.methods for combo in ctx.candidates.combinations(method)
    ]
    entries += [score_reference(ctx, variant) for variant in ctx.references]
    return entries


# --- chọn và freeze -----------------------------------------------------------------------------


def select_all(ctx: Context) -> dict[str, Any]:
    _require_setup(ctx)
    selections = {}
    for baseline in ctx.methods:
        scored = []
        for combo in ctx.candidates.combinations(baseline):
            entries = ctx.ledger.find("score", combination_id=combo.combination_id)
            if not entries:
                raise SelectionError(f"{combo.combination_id} chưa chấm")
            entry = entries[-1]
            started = len(ctx.ledger.find("score_started", combination_id=combo.combination_id))
            failed = len(ctx.ledger.find("score_failed", combination_id=combo.combination_id))
            if len(entries) != 1 or started != failed + 1:
                raise SelectionError(
                    f"{combo.combination_id}: ledger có {len(entries)} score, {started} "
                    f"score_started, {failed} score_failed"
                )
            artifact = _read_json(
                _verified(ctx, entry["artifact"], entry["artifact_sha256"], combo.combination_id)
            )
            lineage = artifact["lineage"]
            key = (
                lineage["detection_artifact"]["sha256"],
                lineage["evaluation_config"]["sha256"],
                tuple(sorted(row["run_id"] for row in artifact["runs"])),
            )
            scored.append(Scored(combo, entry["n"], entry["top1_hits"], entry["mrr"], key))
        table = select(ctx.candidates, baseline, scored)
        doc = {
            "baseline": baseline,
            "candidate_set_version": ctx.candidates.version,
            "rule": ctx.candidates.data["selection_rule"]["order"],
            "selected": table[0].combination.combination_id,
            "selected_variant": table[0].combination.variant,
            "table": [
                {
                    "order": position + 1,
                    "combination_id": item.combination.combination_id,
                    "variant": item.combination.variant,
                    "tie_rank": item.combination.tie_rank,
                    "overrides": dict(item.combination.overrides),
                    "n": item.n,
                    "top1_hits": item.top1_hits,
                    "mrr": item.mrr,
                }
                for position, item in enumerate(table)
            ],
        }
        path = ctx.out_dir / "selections" / f"{baseline}.json"
        recorded = ctx.ledger.find("select", baseline=baseline)
        if recorded:
            _verified(ctx, recorded[-1]["file"], recorded[-1]["sha256"], f"select {baseline}")
            if _read_json(path) != doc:
                raise SelectionError(f"{baseline}: chọn lại cho kết quả khác ledger")
        else:
            sha = _write_json(path, doc)
            ctx.ledger.append(
                "select",
                baseline=baseline,
                file=ctx.rel(path),
                sha256=sha,
                selected=doc["selected"],
            )
        selections[baseline] = doc
    return selections


def freeze(ctx: Context) -> dict[str, Any]:
    """Ghi `rca-e2-v1.json`: tổ hợp đã chọn của từng baseline, config_ref và lineage."""
    done = ctx.ledger.find("freeze")
    if done:
        _verified(ctx, done[-1]["file"], done[-1]["sha256"], "freeze")
        return done[-1]
    if isinstance(ctx, EngineContext):
        return freeze_engine(ctx)
    setup_entry = _require_setup(ctx)
    code = ctx.code()
    _require_same_code(ctx, code)
    data = ctx.candidates.data
    baselines = {}
    for baseline in BASELINES:
        entry = ctx.ledger.find("select", baseline=baseline)
        if not entry:
            raise SelectionError(f"{baseline} chưa chọn")
        selection = _read_json(_verified(ctx, entry[-1]["file"], entry[-1]["sha256"], baseline))
        combo = next(
            c
            for c in ctx.candidates.combinations(baseline)
            if c.combination_id == selection["selected"]
        )
        score_entry = ctx.ledger.find("score", combination_id=combo.combination_id)[-1]
        baselines[baseline] = {
            "combination_id": combo.combination_id,
            "tie_rank": combo.tie_rank,
            "overrides": dict(combo.overrides),
            "config_ref": apply(combo)[1],
            "analyst_kind": _analyst_kind(ctx, baseline),
            "evaluation_artifact": {
                "file": score_entry["artifact"],
                "sha256": score_entry["artifact_sha256"],
            },
            "selection": {"file": entry[-1]["file"], "sha256": entry[-1]["sha256"]},
        }
    doc = {
        "rca_config_version": "rca-e2.v1",
        "candidate_set_version": ctx.candidates.version,
        "status": "Đã freeze sau khi chọn trên validation (task-08 tuần 17); dùng cho E2 ở test. "
        "Áp tổ hợp bằng rca_candidates.apply hoặc cờ CLI của baseline với overrides dưới đây.",
        "baselines": baselines,
        "lineage": {
            "rca_candidates": setup_entry["rca_candidates"],
            "pinned_configs": data["pinned_configs"],
            "detection_artifact": setup_entry["detection_artifact"],
            "evaluation_config": setup_entry["evaluation_config"],
            "dataset_manifest": setup_entry["dataset_manifest"],
            "ledger": {"file": ctx.rel(ctx.ledger.path), "sha256": sha256_file(ctx.ledger.path)},
            "code_commit": code["commit"],
        },
    }
    path = ctx.freeze_dir / "rca-e2-v1.json"
    sha = _write_json(path, doc)
    return ctx.ledger.append("freeze", file=ctx.rel(path), sha256=sha, code_commit=code["commit"])


def engine_flags(combo: Combination) -> list[str]:
    """Cờ của lệnh `rca-engine` cho tổ hợp (cùng `config_ref` với `apply`)."""
    return _flags(combo)


def freeze_engine(ctx: EngineContext) -> dict[str, Any]:
    """Ghi `rca-engine-v1.json` (file mới, không sửa `rca-e2-v1.json`): bản ghi lựa chọn như
    `rca-e2-v1`, gồm config dev (đường dẫn, sha256), tổ hợp đã chọn, cờ CLI và `config_ref`. Engine
    chạy ở test bằng config dev với đúng các cờ này, nên `config_ref` trùng lúc chọn."""
    setup_entry = _require_setup(ctx)
    code = ctx.code()
    _require_same_code(ctx, code)
    entry = ctx.ledger.find("select", baseline=ENGINE)
    if not entry:
        raise SelectionError(f"{ENGINE} chưa chọn")
    selection = _read_json(_verified(ctx, entry[-1]["file"], entry[-1]["sha256"], ENGINE))
    combo = next(
        c for c in ctx.candidates.combinations(ENGINE) if c.combination_id == selection["selected"]
    )
    _, config_ref = apply(combo)
    score_entry = ctx.ledger.find("score", combination_id=combo.combination_id)[-1]
    dev = ctx.training_root / "configs" / "rca-engine-dev-v1.json"
    doc = {
        "rca_config_version": "rca-engine.v1",
        "candidate_set_version": ctx.candidates.version,
        "status": "Đã freeze sau khi chọn trên validation (task-05 tuần 18); dùng cho E2 ở test "
        "cạnh baseline của rca-e2.v1. Chạy lệnh rca-engine với config dev dưới đây và đúng cờ "
        "cli_flags; config_ref của kết quả phải bằng config_ref ghi ở đây",
        "engine": {
            "config": {
                "path": ctx.rel(dev),
                "version": _read_json(dev)["rca_config_version"],
                "sha256": sha256_file(dev),
            },
            "combination_id": combo.combination_id,
            "tie_rank": combo.tie_rank,
            "overrides": json.loads(json.dumps(dict(combo.overrides))),
            "cli_flags": engine_flags(combo),
            "config_ref": config_ref,
            "analyst_kind": _analyst_kind(ctx, ENGINE),
            "evaluation_artifact": {
                "file": score_entry["artifact"],
                "sha256": score_entry["artifact_sha256"],
            },
            "selection": {"file": entry[-1]["file"], "sha256": entry[-1]["sha256"]},
        },
        "lineage": {
            "rca_candidates": setup_entry["rca_candidates"],
            "pinned_configs": ctx.candidates.data["pinned_configs"],
            "detection_artifact": setup_entry["detection_artifact"],
            "evaluation_config": setup_entry["evaluation_config"],
            "dataset_manifest": setup_entry["dataset_manifest"],
            "ledger": {"file": ctx.rel(ctx.ledger.path), "sha256": sha256_file(ctx.ledger.path)},
            "code_commit": code["commit"],
            "engine_frozen_at": ctx.required_commit,
        },
    }
    path = ctx.freeze_dir / "rca-engine-v1.json"
    sha = _write_json(path, doc)
    return ctx.ledger.append("freeze", file=ctx.rel(path), sha256=sha, code_commit=code["commit"])


# --- graph của run validation -------------------------------------------------------------------


def graph(ctx: Context) -> dict[str, Any]:
    """Graph cả run và graph validation với catalogue v2 cho run validation (không đọc ground
    truth; không phải lần chấm)."""
    out = ctx.out_dir / "graph-validation"
    recorded = ctx.ledger.find("graph")
    if recorded:
        _verified(ctx, recorded[-1]["summary"], recorded[-1]["sha256"], "graph")
        return recorded[-1]
    code = ctx.code()  # graph artifact ghi commit; code bẩn thì từ chối như lần chấm
    if out.exists():
        shutil.rmtree(out)
    _run_cli(
        [
            "validate-graph",
            *(str(ctx.telemetry(run)) for run in ctx.validation_runs()),
            "--out-dir",
            str(out),
        ]
    )
    summary = out / "summary.json"
    return ctx.ledger.append(
        "graph", summary=ctx.rel(summary), sha256=sha256_file(summary), code_commit=code["commit"]
    )


# --- so lượt tái lập ----------------------------------------------------------------------------


def compare(ctx: Context, other: Path) -> dict[str, Any]:
    """So lượt này với lượt khác: lựa chọn giống hệt và mọi prediction cùng sha256."""
    mine = {e["combination_id"]: e for e in ctx.ledger.find("score")}
    theirs = {e["combination_id"]: e for e in Ledger(other / "ledger.jsonl").find("score")}
    if set(mine) != set(theirs):
        raise SelectionError("Hai lượt không cùng tập tổ hợp")
    different = sorted(
        key
        for key in mine
        if mine[key]["predictions_sha256"] != theirs[key]["predictions_sha256"]
        or (mine[key]["top1_hits"], mine[key]["mrr"])
        != (theirs[key]["top1_hits"], theirs[key]["mrr"])
    )
    selections = {}
    for baseline in ctx.methods:
        a = _read_json(ctx.out_dir / "selections" / f"{baseline}.json")
        b = _read_json(other / "selections" / f"{baseline}.json")
        selections[baseline] = a == b
    return {
        "combinations": len(mine),
        "predictions_identical": not different,
        "different": different,
        "selections_identical": all(selections.values()),
        "selections": selections,
    }
