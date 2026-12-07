"""Phát lại có đo cho error analysis (task-01 tuần 21).

Chạy đúng lệnh `aiops-training` mà thủ tục đã chạy (engine, baseline, `base-manual-auto`) bằng code
của commit freeze, trên đúng đầu vào đã freeze, với vài hàm được bọc để ghi giá trị trung gian. Kết
quả của lệnh ghi vào thư mục tạm, rồi so với prediction đích (`verify.py`); chỉ khi mọi incident
trùng mới ghi giá trị trung gian vào `out/`. Không đổi phép tính, không ghi gì vào worktree freeze.

    uv run --frozen --project ~/DATN/wt-frozen-final-test-v1/aiops-platform/training \\
        python replay.py --target rq4-full --run test-c6-normal-mixed-r2 --method rca-engine

Xem README.md cùng thư mục.
"""

from __future__ import annotations

import sys

# Không ghi `__pycache__` vào worktree freeze khi import code của nó.
sys.dont_write_bytecode = True

import argparse  # noqa: E402
import contextlib  # noqa: E402
import hashlib  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import shlex  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
from dataclasses import dataclass  # noqa: E402
from pathlib import Path  # noqa: E402
from typing import Any  # noqa: E402
from unittest import mock  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import capture  # noqa: E402
import verify  # noqa: E402
from capture import Call, iso, plain  # noqa: E402

SCHEMA = "error-analysis-replay.v1"
#: Merge commit freeze (`frozen_at.commit` của `experiments/freeze/final-test-v1.json`).
FREEZE_COMMIT = "599f9a08f1ee998ffcf60f830a30b72f5c905fc0"
DEFAULT_WORK = Path.home() / "DATN" / "final-analysis-v1" / "work"
DEFAULT_OUT = HERE / "out"
CAMPAIGN = HERE.parent / "campaign" / "campaign.jsonl"
#: Thư mục mà `git status` của worktree freeze phải sạch (code, config, bản ghi freeze).
FROZEN_PATHS = (
    "aiops-platform/training/src",
    "aiops-platform/training/configs",
    "aiops-platform/training/baselines",
    "aiops-platform/experiments/freeze",
)
ENGINE = "rca-engine"
INTERNAL = ("max-anomaly", "earliest-anomaly", "static-threshold", "graph-aware-simple")
MANUAL, SIMPLERCA, BARO = "base-manual-auto", "simplerca", "baro"
METHODS = (ENGINE, *INTERNAL, MANUAL, SIMPLERCA, BARO)
FULL = "rq4-full"
E5_ROBUST_Z = "e5-detector-robust-z"
VALIDATION = "validation"
VALIDATION_VARIANT = "rca-engine-r1"
DEFAULT_VALIDATION_ANOMALIES = (
    Path.home() / "DATN/wt-w18-t05/aiops-platform/training/artifacts/rca-engine-validation-v1"
)
DEFAULT_VALIDATION_RUNS = Path.home() / "DATN/wt-w15-t04/aiops-platform/experiments/runs"
#: Cửa sổ của `fused` ghi ra (cột của `AnomalyRow`).
WINDOW_FIELDS = (
    "service",
    "window_start",
    "window_end",
    "score",
    "flagged",
    "silent",
    "warmup",
    "top_signal",
    "top_entity",
    "top_key",
    "evidence_keys",
)
GRAPH_EDGE_FIELDS = (
    "source",
    "target",
    "type",
    "observed",
    "design",
    "call_count",
    "trace_calls",
    "count_source",
)
SPAN_FIELDS = (
    "trace_id",
    "span_id",
    "parent_span_id",
    "service_name",
    "span_kind",
    "span_name",
    "status",
    "duration_ms",
    "dependency_identity",
)
CHECKED = (
    "verdict và ranking[] (rank, candidate, score, components) trùng chính xác; model.inputs trùng "
    "chính xác; trường khác trùng theo differing của analysis/compare_rerun.py"
)


class ReplayError(Exception):
    pass


@dataclass
class Job:
    """Một lệnh `aiops-training` của thủ tục, cho một phương pháp trên một (run, đích)."""

    method: str
    variant: str
    #: Tham số của lệnh; `--out-root` trỏ tới thư mục kết quả của thủ tục, thay bằng thư mục tạm.
    args: list[str]
    out_root: str
    predictions: Path
    prediction_commit: str


# --- Môi trường freeze -----------------------------------------------------------------------


def _git(root: Path, *args: str) -> str:
    done = subprocess.run(
        # Không lấy khóa tùy chọn (index.lock) trong thư mục git của worktree freeze.
        ["git", "--no-optional-locks", "-C", str(root), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return done.stdout


def freeze_root() -> Path:
    """Worktree của code đang import; HEAD phải là commit freeze và code, config sạch."""
    import aiops_training

    root = Path(aiops_training.__file__).resolve().parents[4]
    check_freeze(root)
    return root


def check_freeze(root: Path) -> None:
    head = _git(root, "rev-parse", "HEAD").strip()
    if head != FREEZE_COMMIT:
        raise ReplayError(f"aiops_training ở {root} có HEAD {head}, cần {FREEZE_COMMIT}")
    dirty = _git(root, "status", "--porcelain", "--", *FROZEN_PATHS)
    if dirty.strip():
        raise ReplayError(f"{root}: code hoặc config khác commit freeze:\n{dirty}")


def freeze_snapshot(root: Path) -> str:
    """Trạng thái worktree freeze (kể cả file bị ignore) để kiểm không ghi gì vào đó."""
    return _git(root, "status", "--porcelain", "--ignored", "--untracked-files=all")


# --- Dựng lệnh từ thủ tục ----------------------------------------------------------------------


def _bash_array(script: str, name: str) -> list[str]:
    found = re.findall(rf"^{name}=\((.*)\)\s*$", script, flags=re.MULTILINE)
    if len(found) != 1:
        raise ReplayError(f"final-analysis.sh: cần đúng một dòng {name}=(...)")
    return shlex.split(found[0])


def procedure(freeze: Path) -> dict[str, list[str]]:
    """Điều kiện E3, biến thể E5 và cờ engine của `experiments/freeze/final-analysis.sh`."""
    script = (freeze / "aiops-platform/experiments/freeze/final-analysis.sh").read_text("utf-8")
    flags = _bash_array(script, "engine_flags")
    record = json.loads(
        (freeze / "aiops-platform/training/configs/rca-engine-v1.json").read_text("utf-8")
    )
    if flags != record["engine"]["cli_flags"]:
        raise ReplayError("engine_flags của final-analysis.sh khác cli_flags của rca-engine-v1")
    return {
        "conditions": [FULL, *_bash_array(script, "conditions")],
        "e5": [*_bash_array(script, "e5_configs"), E5_ROBUST_Z],
        "engine_flags": flags,
    }


def pipeline_commit(manifest_path: Path) -> str:
    """Commit đã sinh output của `analyze` (`code` của `pipeline-manifest.json`); phải là commit
    freeze với code sạch, như `final-analysis.sh` đã đòi."""
    manifest = json.loads(manifest_path.read_text("utf-8"))
    code = manifest.get("code") or {}
    if code.get("commit") != FREEZE_COMMIT or code.get("dirty") is not False:
        raise ReplayError(f"{manifest_path}: sinh từ code {code}, cần {FREEZE_COMMIT} sạch")
    return FREEZE_COMMIT


def _value(args: list[str], flag: str) -> str:
    if args.count(flag) != 1:
        raise ReplayError(f"{args[0]}: cần đúng một {flag}")
    return args[args.index(flag) + 1]


def _method(args: list[str]) -> str:
    return _value(args, "--baseline") if args[0] == "rca-baselines" else args[0]


def pipeline_jobs(work: Path, run: str, condition: str, predictions: Path | None) -> list[Job]:
    """Lệnh của `analyze --with-baselines` cho một điều kiện: dựng bằng chính `_engine` và
    `_baselines` của `pipeline/analyze.py` (gọi `_cli` bị thay bằng hàm chỉ ghi tham số), rồi đối
    chiếu với tham số đã ghi trong `pipeline-manifest.json` của lần chạy thật."""
    from aiops_training.pipeline import analyze

    root = work / "pipeline" / run / condition
    manifest_path = root / "pipeline-manifest.json"
    if not manifest_path.is_file():
        raise ReplayError(f"Thiếu {manifest_path}")
    manifest = json.loads(manifest_path.read_text("utf-8"))
    if manifest.get("status") != "completed":
        raise ReplayError(f"{manifest_path}: status {manifest.get('status')}")
    analysis = analyze.Analysis(root=root, run_id=run, analysis_id=condition)
    built: list[list[str]] = []

    def record_only(_analysis: Any, _step: str, args: list[str], **_: Any) -> dict[str, Any]:
        built.append(list(args))
        return {}

    with mock.patch.object(analyze, "_cli", record_only):
        analyze._engine(analysis)
        analyze._baselines(analysis)
    ran = [step["args"] for step in manifest["steps"] if step["step"] in ("engine", "baselines")]
    relative = [[analyze._relative_arg(analysis, arg) for arg in args] for args in built]
    if relative != ran:
        raise ReplayError(f"{manifest_path}: lệnh dựng lại khác lệnh đã ghi trong manifest")
    out_root = str(analysis.results)
    commit = pipeline_commit(manifest_path)
    jobs = []
    for args in built:
        method = _method(args)
        variant = method if args[0] == "rca-baselines" else _value(args, "--variant")
        if _value(args, "--out-root") != out_root:
            raise ReplayError(f"{method}: --out-root khác {out_root}")
        jobs.append(Job(method, variant, args, out_root, predictions or analysis.results, commit))
    return jobs


def e5_jobs(
    freeze: Path, work: Path, run: str, variant: str, flags: list[str], predictions: Path | None
) -> list[Job]:
    """Lệnh `rca-engine` của `prepare_run` (final-analysis.sh) cho một biến thể E5."""
    full = work / "pipeline" / run / FULL / "telemetry"
    features = full / "features-w30"
    anomalies = features / "anomalies"
    detector = "robust_z" if variant == E5_ROBUST_Z else "fused"
    config = (
        freeze / "aiops-platform/training/configs/rca-engine-dev-v1.json"
        if variant == E5_ROBUST_Z
        else freeze / f"aiops-platform/experiments/freeze/e5/rca-engine-{variant}-v1.json"
    )
    root = work / "e5"
    if not (root / variant / run / "manifest.json").is_file():
        raise ReplayError(f"Thiếu {root / variant / run / 'manifest.json'}")
    args = [
        ENGINE,
        "--incidents",
        str(anomalies / f"incidents-{detector}.json"),
        "--anomalies",
        str(anomalies / f"anomalies-{detector}.parquet"),
        "--telemetry",
        str(full),
        "--features",
        str(features),
        "--out-root",
        str(root),
        "--config",
        str(config),
        *flags,
        "--variant",
        variant,
    ]
    # Manifest của E5 không ghi commit; E5 chạy trong cùng `prepare_run` với `rq4-full` của run.
    commit = pipeline_commit(work / "pipeline" / run / FULL / "pipeline-manifest.json")
    return [Job(ENGINE, variant, args, str(root), predictions or root, commit)]


def validation_jobs(
    freeze: Path, run: str, anomalies_root: Path, runs: Path, predictions: Path | None
) -> list[Job]:
    """Lệnh `rca-engine` của `_run_combination` (chọn engine trên validation, tuần 18) cho tổ hợp
    `rca-engine-r1`; cờ lấy từ `engine_flags` của chính tổ hợp đó."""
    from aiops_training.evaluation.rca.rca_candidates import load_rca_candidates
    from aiops_training.evaluation.rca_selection.runner import engine_flags

    training = freeze / "aiops-platform/training"
    combos = [
        combo
        for combo in load_rca_candidates(training / "configs/rca-candidates-v2.json").combinations(
            ENGINE
        )
        if combo.variant == VALIDATION_VARIANT
    ]
    if len(combos) != 1:
        raise ReplayError(f"rca-candidates-v2 cần đúng một tổ hợp {VALIDATION_VARIANT}")
    evaluation = training / "evaluations/rca-engine-validation-v1"
    reproduction = json.loads((evaluation / "reproduction.json").read_text("utf-8"))
    telemetry = runs / run / "telemetry"
    out_root = "<results>"
    args = [
        ENGINE,
        "--incidents",
        str(training / "evaluations/validation-v1/e1/incidents/fused" / f"{run}.json"),
        "--anomalies",
        str(anomalies_root / "anomalies/fused" / run / "anomalies-fused.parquet"),
        "--telemetry",
        str(telemetry),
        "--features",
        str(telemetry / "features-w30"),
        "--out-root",
        out_root,
        "--variant",
        VALIDATION_VARIANT,
        *engine_flags(combos[0]),
    ]
    return [
        Job(
            ENGINE,
            VALIDATION_VARIANT,
            args,
            out_root,
            predictions or evaluation / "predictions",
            reproduction["main_code_commit"],
        )
    ]


# --- Chạy và ghi lại ---------------------------------------------------------------------------


def wrap_targets(method: str) -> tuple[str, list[tuple[Any, str]]]:
    """Hàm lệnh gọi mỗi incident (lời gọi ngoài cùng) và các hàm bọc thêm của phương pháp."""
    from aiops_training.rca import baselines, manual, simplerca
    from aiops_training.rca import cli as rca_cli
    from aiops_training.rca.engine import cli as engine_cli
    from aiops_training.rca.engine import components, evidence, ranker

    if method == ENGINE:
        return "run_engine", [
            (engine_cli, "run_engine"),
            (components, "window_rows"),
            (components, "explaining_arcs"),
            (evidence, "_metrics"),
            (evidence, "_traces"),
            (evidence, "_logs"),
            (ranker, "rank"),
        ]
    if method in INTERNAL:
        return "run_baseline", [
            (rca_cli, "run_baseline"),
            (baselines, "window_rows"),
            (baselines, "rank"),
            (baselines, "node_scores"),
            (baselines, "propagate"),
        ]
    if method == MANUAL:
        return "run_manual", [
            (rca_cli, "run_manual"),
            (manual, "trace_order"),
            (manual, "deepest_client"),
            (manual, "slow_path"),
            (manual, "_error_logs"),
        ]
    if method == SIMPLERCA:
        return "run_simplerca", [
            (rca_cli, "run_simplerca"),
            (simplerca, "_p95_by_service"),
            (simplerca, "_log_hits"),
        ]
    if method == BARO:
        return "run_incident", [(rca_cli, "run_incident")]
    raise ReplayError(f"Phương pháp lạ: {method}")


def execute(job: Job, out_root: Path) -> list[Call]:
    """Chạy lệnh với `--out-root` là thư mục tạm; trả lời gọi ngoài cùng của từng incident."""
    from aiops_training.cli import main

    args = list(job.args)
    args[args.index("--out-root") + 1] = str(out_root)
    top, targets = wrap_targets(job.method)
    recorder = capture.Recorder()
    stdout, stderr = io.StringIO(), io.StringIO()
    with (
        recorder.wrap(targets),
        contextlib.redirect_stdout(stdout),
        contextlib.redirect_stderr(stderr),
    ):
        code = main(args)
    if code != 0:
        raise ReplayError(f"{job.method}: {args[0]} thoát mã {code}: {stderr.getvalue()[-1500:]}")
    stray = [call.name for call in recorder.calls if call.name != top]
    if stray:
        raise ReplayError(f"{job.method}: lời gọi ngoài {top}: {sorted(set(stray))}")
    return recorder.top(top)


# --- Giá trị trung gian -----------------------------------------------------------------------


def _window(row: Any, owner: Any) -> dict[str, Any]:
    entry = {name: plain(getattr(row, name)) for name in WINDOW_FIELDS}
    entry["attributed_to"] = plain(owner)
    return entry


def _span(span: dict[str, Any] | None) -> dict[str, Any] | None:
    return None if span is None else {name: plain(span.get(name)) for name in SPAN_FIELDS}


def _metric(metric: Any) -> dict[str, Any]:
    return {
        "signal": metric.name,
        "modality": metric.modality,
        "table": metric.table,
        "entity": metric.entity,
        "reporter": metric.reporter,
        "labels": plain(metric.labels),
        "z": plain(metric.z),
        "first": iso(metric.first),
    }


def _group(group: Any) -> dict[str, Any]:
    return {
        "key": plain(group.key),
        "traces": len(group.traces),
        "trace_ids": sorted(group.traces),
        "count": group.count,
        "first": iso(group.first),
        "last": iso(group.last),
        "operations": sorted(group.operations),
        "sample": plain(group.sample),
    }


def engine_values(call: Call) -> dict[str, Any]:
    from aiops_training.rca.baselines import attribute

    run, config = call.result, call.args[2]
    scores = run.scores
    _, rows = call.only("window_rows").result
    arcs = call.find("explaining_arcs")
    metrics, peaks = call.only("_metrics").result
    traces, trace_counts = call.only("_traces").result
    logs = call.only("_logs").result
    order = list(config.candidates.order)
    return {
        "analysis_window": {"start": iso(scores.window_start), "end": iso(scores.detected_at)},
        "windows": [_window(row, attribute(row, config)) for row in rows],
        "symptoms": plain(scores.symptoms),
        "onsets": plain(scores.onsets),
        "explaining_arcs": plain(arcs[0].result) if arcs else None,
        # Cạnh của graph engine đã dựng (nguồn của mũi tên): loại, đã quan sát hay chỉ thiết kế.
        "graph_edges": [
            {name: edge.get(name) for name in GRAPH_EDGE_FIELDS}
            for edge in (scores.graph or {}).get("edges", [])
        ]
        if scores.graph is not None
        else None,
        # Dung sai thời gian và hệ số của đường (config đã dùng, `ComponentParams`).
        "path_consistency": {
            "tolerance_seconds": plain(config.components.path_tolerance_seconds),
            "mismatch_factor": config.components.mismatch_factor,
            "no_evidence_factor": config.components.no_evidence_factor,
        },
        "explanations": plain(scores.explanations),
        "best_paths": {candidate: scores.best_path(candidate) for candidate in order},
        "edge_peaks": plain(scores.edge_peaks),
        "component_notes": plain(scores.notes),
        "graph_ref": scores.graph_ref,
        "components": plain(run.components),
        "combined_scores": plain(call.only("rank").args[0]),
        "order": plain(run.order),
        "verdict": run.verdict,
        "verdict_reason": run.verdict_reason,
        "evidence": {
            candidate: {
                **plain(found, skip=frozenset({"items"})),
                "selected_items": len(found.items),
            }
            for candidate, found in run.evidence.candidates.items()
        },
        "evidence_notes": plain(run.evidence.notes),
        "availability": plain(run.evidence.availability),
        "evidence_pool": {
            "metrics": {
                candidate: [_metric(metric) for metric in found.values()]
                for candidate, found in sorted(metrics.items())
            },
            "metric_peaks": {
                candidate: _metric(metric) for candidate, metric in sorted(peaks.items())
            },
            "trace_groups": {
                candidate: [_group(group) for group in found.values()]
                for candidate, found in sorted(traces.items())
            },
            "trace_counts": plain(dict(sorted(trace_counts.items()))),
            "log_groups": {
                candidate: [_group(group) for group in found.values()]
                for candidate, found in sorted(logs.items())
            },
        },
    }


def baseline_values(call: Call) -> dict[str, Any]:
    from aiops_training.rca.baselines import STATIC_THRESHOLD, attribute, static_candidates

    run, config = call.result, call.args[3]
    if run.name == STATIC_THRESHOLD:
        windows = [_window(row, static_candidates(row, config)) for row in run.rows]
    else:
        windows = [_window(row, attribute(row, config)) for row in run.rows]
    nodes = call.find("node_scores")
    propagation = call.find("propagate")
    return {
        "analysis_window": {"start": iso(run.window_start), "end": iso(run.incident.detected_at)},
        "windows": windows,
        "scores": plain(call.only("rank").args[0]),
        "ranking": plain(run.ranking),
        "node_scores": {
            "scores": plain(nodes[0].result[0]),
            "affected": plain(nodes[0].result[1]),
        }
        if nodes
        else None,
        "propagation": plain(propagation[0].result) if propagation else None,
        "paths": plain(run.paths),
        "graph_ref": run.graph_ref,
        "unavailable_modalities": plain(run.unavailable_modalities),
    }


def manual_values(call: Call) -> dict[str, Any]:
    from aiops_training.rca.manual import dashboard_metric

    run, config = call.result, call.args[2]
    voted = {
        (item["kind"], item["trace_id"]): candidate
        for candidate, items in run.evidence.items()
        for item in items
    }
    examined = []
    for inner in call.find("deepest_client"):
        spans = inner.args[0]
        branch = inner.only("slow_path").result
        trace_id = spans[0]["trace_id"] if spans else None
        examined.append(
            {
                "trace_id": trace_id,
                "spans": len(spans),
                "branch": [_span(span) for span in spans if span["span_id"] in branch],
                "conclusion_span": _span(inner.result),
                "voted_for": voted.get(("trace", trace_id)),
            }
        )
    logs = [
        {
            "trace_id": inner.args[1],
            "error_logs": plain(inner.result),
            "voted_for": voted.get(("log", inner.args[1])),
        }
        for inner in call.find("_error_logs")
    ]
    order = call.only("trace_order").result
    return {
        "analysis_window": {"start": iso(run.window_start), "end": iso(run.incident.detected_at)},
        "unavailable": plain(run.unavailable),
        "dashboard": plain(run.dashboard),
        "dashboard_metric": dashboard_metric(run.dashboard, config.candidates)
        if run.fallback
        else None,
        "flagged_traces": len(order),
        "trace_order_head": order[: max(config.max_traces, len(examined))],
        "examined_traces": examined,
        "trace_logs": logs,
        "votes": plain(dict(run.votes)),
        "touched": plain(run.touched),
        "steps": plain(run.steps),
        "evidence": plain(dict(run.evidence)),
        "fallback": run.fallback,
    }


def simplerca_values(call: Call) -> dict[str, Any]:
    """`SimpleRcaRun` cùng p95 span vào của mọi service (đoạn tham chiếu: lời gọi có bộ lọc; cửa sổ
    phân tích: lời gọi không có) và số log lỗi của mọi service."""
    p95 = {
        "reference" if len(inner.args) > 2 or inner.kwargs else "analysis": plain(inner.result)
        for inner in call.find("_p95_by_service")
    }
    logs = call.find("_log_hits")
    return {
        **plain(call.result, skip=frozenset({"incident"})),
        "entry_span_p95_ms": p95,
        "error_log_counts": {
            service: len(items) for service, items in sorted(logs[0].result.items())
        }
        if logs
        else None,
    }


def baro_values(call: Call) -> dict[str, Any]:
    return plain(call.result, skip=frozenset({"incident"}))


def values_of(method: str, call: Call) -> dict[str, Any]:
    if method == ENGINE:
        return engine_values(call)
    if method in INTERNAL:
        return baseline_values(call)
    if method == MANUAL:
        return manual_values(call)
    if method == SIMPLERCA:
        return simplerca_values(call)
    return baro_values(call)


# --- Điều phối ---------------------------------------------------------------------------------


def resolve_run(name: str, work: Path) -> tuple[str, str | None]:
    """`run_id`, hoặc slot của campaign (`test-c6-normal-mixed-r2`) → (run_id, slot_id)."""
    rows = [json.loads(line) for line in CAMPAIGN.read_text("utf-8").splitlines() if line.strip()]
    slots = {
        row["summary"]["run_id"]: row["slot_id"]
        for row in rows
        if (row.get("summary") or {}).get("run_id")
        and (work / "pipeline" / row["summary"]["run_id"]).is_dir()
    }
    if name in slots:
        return name, slots[name]
    found = [run for run, slot in slots.items() if slot == name]
    if len(found) == 1:
        return found[0], name
    if found:
        raise ReplayError(f"Slot {name} có nhiều run trong work/pipeline: {found}")
    return name, None


def _placeholders(text: str, places: dict[str, str]) -> str:
    """Thay tiền tố đường dẫn bằng nhãn khi trùng nguyên thành phần (sau nó là `/` hoặc hết)."""
    for path, label in sorted(places.items(), key=lambda item: -len(item[0])):
        text = re.sub(rf"{re.escape(path)}(?=/|$)", label, text)
    return re.sub(rf"{re.escape(str(Path.home()))}(?=/|$)", "~", text)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replay(
    jobs: list[Job],
    *,
    run: str,
    slot: str | None,
    target: str,
    places: dict[str, str],
) -> dict[Path, str]:
    """Chạy, kiểm trùng và dựng nội dung file output (đường dẫn tương đối → JSON)."""
    outputs: dict[Path, str] = {}
    with tempfile.TemporaryDirectory(prefix="ea-replay-") as tmp:
        tmp_root = Path(tmp)
        for job in jobs:
            calls = execute(job, tmp_root / job.method)
            replayed = tmp_root / job.method / job.variant / run
            expected = job.predictions / job.variant / run
            incidents = verify.require_match(replayed, expected)
            by_incident = {call.result.incident.incident_id: call for call in calls}
            if sorted(by_incident) != incidents or len(by_incident) != len(calls):
                raise ReplayError(f"{job.method}: lời gọi không khớp incident của kết quả")
            command = [
                _placeholders(arg, {**places, job.out_root: "<results>"}) for arg in job.args
            ]
            for incident in incidents:
                doc = {
                    "schema": SCHEMA,
                    "run_id": run,
                    "slot_id": slot,
                    "target": target,
                    "method": job.method,
                    "variant": job.variant,
                    "incident_id": incident,
                    "lineage": {
                        "analysis_code_commit": FREEZE_COMMIT,
                        # `freeze_root` đã kiểm code, config sạch; freeze.mjs check đọc trường này.
                        "analysis_code_dirty": False,
                        "prediction": {
                            "path": _placeholders(
                                str(expected / f"{incident}.json"),
                                {**places, str(job.predictions): "<predictions>"},
                            ),
                            "sha256": _sha256(expected / f"{incident}.json"),
                            "code_commit": job.prediction_commit,
                        },
                        "command": command,
                        "checked": CHECKED,
                    },
                    "values": values_of(job.method, by_incident[incident]),
                }
                rel = Path(target) / run / job.method / f"{incident}.json"
                outputs[rel] = json.dumps(doc, ensure_ascii=False, indent=1) + "\n"
    return outputs


def write_outputs(outputs: dict[Path, str], out: Path, *, force: bool) -> list[str]:
    """Ghi mọi file sau khi đã kiểm hết; file đã có với nội dung khác chỉ ghi đè khi `force`."""
    changed = [
        str(rel)
        for rel, text in outputs.items()
        if (out / rel).is_file() and (out / rel).read_text("utf-8") != text
    ]
    if changed and not force:
        raise ReplayError(f"Output đã có với nội dung khác (dùng --force): {changed}")
    for rel, text in sorted(outputs.items()):
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        (out / rel).write_text(text, encoding="utf-8")
    return sorted(str(rel) for rel in outputs)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--target",
        required=True,
        help=f"điều kiện E3 (rq4-*), biến thể E5 (e5-*) hoặc {VALIDATION}",
    )
    parser.add_argument("--run", required=True, help="run_id hoặc slot của campaign")
    parser.add_argument(
        "--method", action="append", choices=METHODS, help="lặp lại; mặc định rca-engine"
    )
    parser.add_argument("--work", type=Path, default=DEFAULT_WORK, help="thư mục làm việc")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument(
        "--predictions-root",
        type=Path,
        help="thay gốc prediction đích (<gốc>/<variant>/<run_id>/); dùng cho test",
    )
    parser.add_argument("--validation-anomalies", type=Path, default=DEFAULT_VALIDATION_ANOMALIES)
    parser.add_argument("--validation-runs", type=Path, default=DEFAULT_VALIDATION_RUNS)
    parser.add_argument("--force", action="store_true", help="ghi đè output khác nội dung")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    methods = args.method or [ENGINE]
    try:
        freeze = freeze_root()
        before = freeze_snapshot(freeze)
        steps = procedure(freeze)
        work = args.work.resolve()
        places = {str(work): "<work>", str(freeze): "<freeze>"}
        if args.target == VALIDATION:
            if methods != [ENGINE]:
                raise ReplayError("Đích validation chỉ có prediction của rca-engine")
            run, slot = args.run, None
            jobs = validation_jobs(
                freeze,
                run,
                args.validation_anomalies.resolve(),
                args.validation_runs.resolve(),
                args.predictions_root,
            )
        elif args.target in steps["e5"]:
            if methods != [ENGINE]:
                raise ReplayError("E5 chỉ chạy rca-engine")
            run, slot = resolve_run(args.run, work)
            jobs = e5_jobs(
                freeze, work, run, args.target, steps["engine_flags"], args.predictions_root
            )
        elif args.target in steps["conditions"]:
            run, slot = resolve_run(args.run, work)
            built = pipeline_jobs(work, run, args.target, args.predictions_root)
            jobs = [job for method in methods for job in built if job.method == method]
            if len(jobs) != len(methods):
                raise ReplayError(f"Thiếu lệnh cho {methods} trong pipeline-manifest")
        else:
            raise ReplayError(f"Đích lạ: {args.target}")
        outputs = replay(jobs, run=run, slot=slot, target=args.target, places=places)
        if freeze_snapshot(freeze) != before:
            raise ReplayError(f"{freeze}: trạng thái worktree freeze đổi trong lúc phát lại")
        written = write_outputs(outputs, args.out, force=args.force)
    except (ReplayError, verify.ReplayMismatch, RuntimeError, TypeError) as error:
        print(f"Lỗi: {error}", file=sys.stderr)
        return 1
    print(
        json.dumps({"run_id": run, "target": args.target, "written": written}, ensure_ascii=False)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
