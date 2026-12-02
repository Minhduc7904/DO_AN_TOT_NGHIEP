"""Pipeline một lệnh (`aiops-training analyze`): run → telemetry → quality → feature → z →
detector → incident → RCA engine (graph dựng trong engine) → các baseline đã freeze → Top-3 +
evidence.

Định nghĩa M4 (plan v0.4 tuần 18), blueprint mục 14, 17.1, 21.1; evaluation-protocol-v1 mục 8, 21.

- **Không cài chuỗi thứ hai:** mỗi bước gọi đúng lệnh CLI đã có (`export`, `quality`, `features`,
  `apply-baseline`, `detect`, `incidents`, `rca-engine`, `rca-baselines`, `base-manual-auto`,
  `simplerca`, `baro`) trong cùng tiến trình, với cùng tham số như khi chạy riêng lẻ; runner thí
  nghiệm gọi cùng các lệnh này. Kết quả vì vậy trùng với chạy từng lệnh.
- **Bất biến:** mỗi lần chạy một thư mục mới `<out-root>/<run_id>/<analysis_id>/`. Artifact nguồn
  được chép vào `telemetry/` (kiểm sha256 theo manifest) hoặc export mới từ stack; quality report,
  feature, anomalies, incident và kết quả RCA đều ghi trong thư mục đó, không ghi vào run nguồn.
- **Config đã freeze:** detector `fused`/`static` của `detector-e1.v1`, `incident-e1.v1`, baseline
  robust z `dataset-v0-w30`, engine theo bản ghi `rca-engine.v1` (config dev + cờ CLI),
  baseline theo `rca-e2.v1`; `config_ref` của mọi kết quả được kiểm khớp bản ghi freeze.
- **Thiếu telemetry:** quality gate `fail` thì dừng (mã `GATE_FAILED`) trừ khi truyền
  `--continue-on-quality-fail`, khi đó engine trả `insufficient_evidence` theo luật đã freeze.
  Modality vắng mặt (artifact suy giảm, `filtered_by_degradation`) thì chạy tiếp với modality còn
  lại; phương pháp nào không còn căn cứ trả `insufficient_evidence`, không điền 0.
- **Lỗi:** mỗi bước một mã thoát (`EXIT_CODES`); thông báo giữ lỗi gốc (stderr của lệnh hoặc kiểu và
  nội dung exception). Manifest được ghi cả khi dừng giữa chừng.
- **Không đọc ground truth:** lệnh không nhận tham số ground truth và gói không import `evaluation`
  hay `ground_truth` (test). Đối chiếu với `RunGroundTruth` là lệnh `evaluate-rca` riêng.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import re
import shutil
import subprocess
import time
import traceback
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..graph.config import TRAINING_ROOT
from ..telemetry.availability import unavailable_modalities

PIPELINE_VERSION = "pipeline-run.v1"
FEATURE_WINDOW_S = 30
DETECTOR_CONFIG = "configs/detector-e1-v1.json"
INCIDENT_CONFIG = "configs/incident-e1-v1.json"
BASELINE_FILE = "baselines/dataset-v0-w30.json"
ENGINE_RECORD = "configs/rca-engine-v1.json"
BASELINES_RECORD = "configs/rca-e2-v1.json"
ENGINE_VARIANT = "rca-engine"
#: Baseline nội bộ chạy chung một lệnh `rca-baselines`.
INTERNAL = ("max-anomaly", "earliest-anomaly", "static-threshold", "graph-aware-simple")
#: Mã thoát theo bước (2 là lỗi cú pháp của argparse).
EXIT_CODES = {
    "input": 10,
    "export": 11,
    "quality": 12,
    "quality_gate": 13,
    "features": 14,
    "apply_baseline": 15,
    "detect": 16,
    "incidents": 17,
    "engine": 18,
    "baselines": 19,
    "report": 20,
}
GATE_FAILED = EXIT_CODES["quality_gate"]
#: Lệnh duy nhất pipeline được gọi (không có lệnh đọc ground truth hay chấm điểm).
ALLOWED_COMMANDS = frozenset(
    {
        "export",
        "quality",
        "features",
        "apply-baseline",
        "detect",
        "incidents",
        "rca-engine",
        "rca-baselines",
        "base-manual-auto",
        "simplerca",
        "baro",
    }
)
#: run_id, analysis_id và tên file trong manifest: một thành phần đường dẫn an toàn.
SAFE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,159}")


class StepError(RuntimeError):
    def __init__(self, step: str, message: str):
        super().__init__(f"[{step}] {message}")
        self.step = step
        self.code = EXIT_CODES[step]


@dataclass
class Options:
    out_root: Path
    telemetry: Path | None = None
    k6_summary: Path | None = None
    with_baselines: bool = False
    continue_on_quality_fail: bool = False
    analysis_id: str | None = None
    export_args: list[str] = field(default_factory=list)


@dataclass
class Analysis:
    root: Path
    run_id: str
    analysis_id: str
    steps: list[dict[str, Any]] = field(default_factory=list)
    query_started_at: str | None = None

    @property
    def telemetry(self) -> Path:
        return self.root / "telemetry"

    @property
    def features(self) -> Path:
        return self.telemetry / f"features-w{FEATURE_WINDOW_S}"

    @property
    def anomalies_dir(self) -> Path:
        return self.features / "anomalies"

    @property
    def results(self) -> Path:
        return self.root / "results"

    def rel(self, path: Path) -> str:
        try:
            return str(path.relative_to(self.root))
        except ValueError:
            return str(path)


def _iso_now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _config(rel: str) -> Path:
    return TRAINING_ROOT / rel


def flags(overrides: dict[str, Any]) -> list[str]:
    """Cờ CLI của tổ hợp đã freeze; giá trị dict (trọng số engine) thành `K=v,K=v` (như runner chọn
    trên validation)."""
    result = []
    for key, value in overrides.items():
        if isinstance(value, dict):
            value = ",".join(f"{k}={v}" for k, v in value.items())
        result.append(f"--{key.replace('_', '-')}={value}")
    return result


def _last_json(text: str) -> Any:
    for line in reversed(text.splitlines()):
        if line.startswith("{"):
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                return None
    return None


def _cli(analysis: Analysis, step: str, args: list[str], *, ok_codes: tuple[int, ...] = (0,)):
    """Chạy một lệnh `aiops-training` (chỉ lệnh trong `ALLOWED_COMMANDS`) trong tiến trình; ghi bước
    (tham số tương đối với thư mục phân tích, mã thoát, thời gian, dòng JSON cuối của stdout).

    `ok_codes` chỉ áp cho mã lệnh **trả về**; lệnh ném exception luôn là lỗi của bước, traceback đầy
    đủ ghi vào bước và exception gốc giữ làm `__cause__`."""
    from ..cli import main  # trễ: cli.py đăng ký chính gói này

    if args[0] not in ALLOWED_COMMANDS:
        raise StepError(step, f"lệnh {args[0]} không thuộc pipeline")
    out, err = io.StringIO(), io.StringIO()
    started = time.perf_counter()
    failure: BaseException | None = None
    message: str | None = None
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(args)
        except SystemExit as exit_:
            if isinstance(exit_.code, int):
                code = exit_.code
            else:  # raise SystemExit("<thông báo>") của lệnh: lỗi có thông báo
                code, message = 1, str(exit_.code)
                failure = exit_
        except Exception as exc:  # noqa: BLE001 - chuyển thành StepError, giữ exception gốc
            code, failure = 1, exc
            message = "".join(traceback.format_exception_only(type(exc), exc)).strip()
    record = {
        "step": step,
        "command": args[0],
        "args": [_relative_arg(analysis, arg) for arg in args],
        "exit": code,
        "seconds": round(time.perf_counter() - started, 3),
        "output": _last_json(out.getvalue()),
    }
    analysis.steps.append(record)
    if failure is not None and not isinstance(failure, SystemExit):
        record["traceback"] = "".join(
            traceback.format_exception(type(failure), failure, failure.__traceback__)
        )
    if failure is not None or code not in ok_codes:
        detail = message or err.getvalue().strip()[-2000:] or f"thoát mã {code}"
        record["error"] = detail
        raise StepError(step, f"{args[0]} thoát mã {code}: {detail}") from failure
    return record


def _relative_arg(analysis: Analysis, arg: str) -> str:
    """Đường dẫn trong thư mục phân tích hoặc trong gói training ghi tương đối (manifest không mang
    đường dẫn tuyệt đối của máy chạy)."""
    if arg.startswith("--"):
        return arg
    path = Path(arg)
    if path.is_absolute():
        if path.is_relative_to(analysis.root):
            return str(path.relative_to(analysis.root))
        if path.is_relative_to(TRAINING_ROOT):
            return str(path.relative_to(TRAINING_ROOT))
    return arg


# --- Bước ---------------------------------------------------------------------------------------


def _open(options: Options) -> Analysis:
    """Chọn run và tạo thư mục mới của lần chạy (chưa chép gì)."""
    try:
        if options.telemetry is not None:
            run_id = _read_json(options.telemetry / "manifest.json")["run_id"]
        else:
            run_id = _read_json(options.k6_summary)["run_id"]
    except (OSError, KeyError, json.JSONDecodeError) as error:
        raise StepError("input", f"{type(error).__name__}: {error}") from error
    analysis_id = options.analysis_id or "analyze-" + _iso_now().replace("-", "").replace(":", "")
    for name, value in (("run_id", run_id), ("analysis_id", analysis_id)):
        # Tên thư mục: không cho `/`, `..` đưa kết quả ra ngoài out-root.
        if not isinstance(value, str) or not SAFE_NAME.fullmatch(value):
            raise StepError("input", f"{name} không hợp lệ làm tên thư mục: {value!r}")
    root = options.out_root / run_id / analysis_id
    root.parent.mkdir(parents=True, exist_ok=True)
    try:
        root.mkdir()
    except FileExistsError as error:
        raise StepError("input", f"{root} đã tồn tại: mỗi lần chạy một thư mục mới") from error
    return Analysis(root=root, run_id=run_id, analysis_id=analysis_id)


def _copy_artifact(source: Path, analysis: Analysis) -> None:
    from ..features.pipeline import FeatureError, resolve_query_start

    started = time.perf_counter()
    manifest = _read_json(source / "manifest.json")
    target = analysis.telemetry
    target.mkdir()
    copied = {}
    for modality, entry in (manifest.get("files") or {}).items():
        if not SAFE_NAME.fullmatch(entry["path"]):
            raise StepError("input", f"Đường dẫn file lạ trong manifest: {entry['path']!r}")
        path = source / entry["path"]
        if not path.is_file():
            raise StepError("input", f"Thiếu {path} ({modality}) mà manifest khai báo")
        shutil.copyfile(path, target / entry["path"])
        digest = _sha256(target / entry["path"])
        if digest != entry["sha256"]:
            raise StepError("input", f"{path}: sha256 khác manifest nguồn")
        copied[modality] = digest
    shutil.copyfile(source / "manifest.json", target / "manifest.json")
    # Mốc bắt đầu truy vấn backend của export (cắt cửa sổ theo độ trễ thu thập): từ manifest, hoặc
    # `run-manifest.json` cạnh `telemetry/` của run nguồn (không chép file đó: nó mô tả cả fault).
    try:
        moment, origin = resolve_query_start(source, manifest)
    except FeatureError as error:
        raise StepError("input", str(error)) from error
    # Chỉ truyền mốc cho `features` khi mốc nằm ngoài manifest (run-manifest.json của runner,
    # mốc sớm nhất), để thư mục phân tích (không chép run-manifest.json) cắt cửa sổ giống feature
    # của run; nguồn ghi là `cli`.
    moment_iso = moment.isoformat().replace("+00:00", "Z")
    analysis.query_started_at = None if origin == "export_manifest" else moment_iso
    analysis.steps.append(
        {
            "step": "input",
            "command": "copy-artifact",
            "source_artifact_id": manifest.get("artifact_id"),
            "variant_kind": manifest.get("variant_kind"),
            "analysis_variant_id": manifest.get("analysis_variant_id"),
            "files_sha256": copied,
            "query_started_at": moment_iso,
            "query_started_at_source": origin,
            "exit": 0,
            "seconds": round(time.perf_counter() - started, 3),
        }
    )


def _export(options: Options, analysis: Analysis) -> None:
    staging = analysis.root / ".export"
    _cli(
        analysis,
        "export",
        ["export", "--k6-summary", str(options.k6_summary), "--out", str(staging)]
        + options.export_args,
        # Mã 1: một nguồn lỗi, ghi `error` trong manifest export; quality gate quyết định tiếp.
        # Exception (cửa sổ sai, quá retention) vẫn là lỗi của bước.
        ok_codes=(0, 1),
    )
    exported = staging / analysis.run_id
    if not (exported / "manifest.json").is_file():
        raise StepError("export", "export không tạo manifest.json")
    exported.rename(analysis.telemetry)
    staging.rmdir()


def _quality(options: Options, analysis: Analysis) -> str:
    _cli(analysis, "quality", ["quality", str(analysis.telemetry)], ok_codes=(0, 1))
    status = _read_json(analysis.telemetry / "quality-report.json")["overall_status"]
    if status == "fail" and not options.continue_on_quality_fail:
        reasons = _read_json(analysis.telemetry / "quality-report.json")["reasons"]
        raise StepError(
            "quality_gate",
            f"quality gate fail ({', '.join(reasons)}): run không đủ điều kiện (protocol mục 8.3). "
            "Truyền --continue-on-quality-fail để chạy tiếp; engine sẽ trả insufficient_evidence.",
        )
    return status


def _features(analysis: Analysis) -> None:
    args = ["features", str(analysis.telemetry), "--window-s", str(FEATURE_WINDOW_S)]
    args += ["--out", str(analysis.features)]
    if analysis.query_started_at:
        args += ["--query-started-at", analysis.query_started_at]
    _cli(analysis, "features", args)
    _cli(
        analysis,
        "apply_baseline",
        ["apply-baseline", str(analysis.features), "--baseline", str(_config(BASELINE_FILE))],
    )


def _detect(analysis: Analysis) -> None:
    for detector in ("fused", "static"):
        _cli(
            analysis,
            "detect",
            ["detect", str(analysis.features), "--detector", detector]
            + ["--config", str(_config(DETECTOR_CONFIG)), "--out", str(analysis.anomalies_dir)],
        )
    _cli(
        analysis,
        "incidents",
        ["incidents", str(analysis.anomalies_dir / "anomalies-fused.parquet")]
        + ["--config", str(_config(INCIDENT_CONFIG))],
    )


def _incidents(analysis: Analysis) -> Path:
    return analysis.anomalies_dir / "incidents-fused.json"


def _engine(analysis: Analysis) -> dict[str, Any]:
    record = _read_json(_config(ENGINE_RECORD))["engine"]
    config = _config(record["config"]["path"])
    if _sha256(config) != record["config"]["sha256"]:
        raise StepError("engine", f"{config} khác sha256 của bản ghi freeze {ENGINE_RECORD}")
    _cli(
        analysis,
        "engine",
        ["rca-engine", "--incidents", str(_incidents(analysis))]
        + ["--anomalies", str(analysis.anomalies_dir / "anomalies-fused.parquet")]
        + ["--telemetry", str(analysis.telemetry), "--features", str(analysis.features)]
        + ["--config", str(config), "--out-root", str(analysis.results)]
        + ["--variant", ENGINE_VARIANT, *record["cli_flags"]],
    )
    return {ENGINE_VARIANT: record["config_ref"]}


def _baselines(analysis: Analysis) -> dict[str, str]:
    """Các baseline của `rca-e2.v1` với đúng tổ hợp đã freeze. Một baseline lỗi không chặn các
    baseline khác; bước báo lỗi sau khi chạy hết."""
    frozen = _read_json(_config(BASELINES_RECORD))["baselines"]
    common = ["--incidents", str(_incidents(analysis)), "--telemetry", str(analysis.telemetry)]
    common += ["--out-root", str(analysis.results)]
    expected: dict[str, str] = {}
    failures: list[str] = []
    for name, entry in frozen.items():
        if name in INTERNAL:
            args = ["rca-baselines", *common, "--baseline", name]
            args += ["--anomalies", str(analysis.anomalies_dir / "anomalies-fused.parquet")]
            args += ["--static-anomalies", str(analysis.anomalies_dir / "anomalies-static.parquet")]
        else:
            args = [name, *common, "--variant", name]
            if name == "simplerca":
                args += ["--features", str(analysis.features)]
        try:
            _cli(analysis, "baselines", args + flags(entry["overrides"]))
            expected[name] = entry["config_ref"]
        except StepError as error:
            failures.append(str(error))
    if failures:
        raise StepError("baselines", "; ".join(failures))
    return expected


# --- Kết quả ------------------------------------------------------------------------------------


def _results(analysis: Analysis, variant: str) -> dict[str, dict[str, Any]]:
    folder = analysis.results / variant / analysis.run_id
    return {
        path.stem: _read_json(path)
        for path in sorted(folder.glob("*.json"))
        if path.name != "manifest.json"
    }


def _check_pinned_configs() -> dict[str, str]:
    """Config ghim trong hai bản ghi freeze (`lineage.pinned_configs` của `rca-e2-v1.json` và
    `rca-engine-v1.json`: detector, incident, baseline z, graph, owner-map, baseline RCA, tập ứng
    viên) phải trùng sha256: `config_ref` của RCA không phủ detector hay incident config."""
    checked: dict[str, str] = {}
    for record in (ENGINE_RECORD, BASELINES_RECORD):
        lineage = _read_json(_config(record)).get("lineage") or {}
        pins = dict(lineage.get("pinned_configs") or {})
        if lineage.get("rca_candidates"):
            pins[lineage["rca_candidates"]["path"]] = lineage["rca_candidates"]
        for rel, pin in pins.items():
            path = _config(rel)
            digest = _sha256(path) if path.is_file() else None
            if digest != pin["sha256"]:
                raise StepError("input", f"{rel} khác sha256 ghim trong {record} (config đã đổi)")
            checked[rel] = digest
    return checked


def _check_config_refs(analysis: Analysis, expected: dict[str, str]) -> None:
    """Mỗi phương pháp có đúng một kết quả cho mỗi incident của record (không rơi incident nào,
    protocol mục 18.5) và `config_ref` khớp bản ghi freeze."""
    incidents = {item["incident_id"] for item in _read_json(_incidents(analysis))["incidents"]}
    for variant, ref in expected.items():
        results = _results(analysis, variant)
        if set(results) != incidents:
            raise StepError(
                "report",
                f"{variant}: kết quả {sorted(results)} khác incident {sorted(incidents)}",
            )
        for incident, result in results.items():
            if result["model"]["config_ref"] != ref:
                raise StepError(
                    "report",
                    f"{variant}/{incident}: config_ref {result['model']['config_ref']} khác bản "
                    f"ghi freeze {ref}",
                )


def summarize(analysis: Analysis, variants: list[str]) -> dict[str, Any]:
    """Top-3 + evidence tóm tắt của engine và hạng đầu của từng phương pháp, theo incident."""
    record = _read_json(_incidents(analysis))
    engine = _results(analysis, ENGINE_VARIANT)
    others = {variant: _results(analysis, variant) for variant in variants}
    incidents = []
    for incident in record["incidents"]:
        incident_id = incident["incident_id"]
        result = engine.get(incident_id) or {}
        top = []
        for entry in (result.get("ranking") or [])[:3]:
            evidence = entry.get("evidence") or []
            top.append(
                {
                    "rank": entry["rank"],
                    "service": entry["candidate"]["service"],
                    "score": entry["score"],
                    "mechanism": entry.get("mechanism"),
                    "evidence": [item.get("summary") for item in evidence[:2]],
                }
            )
        incidents.append(
            {
                "incident_id": incident_id,
                "detected_at": incident.get("detected_at"),
                "symptom_service": (incident.get("first_symptom") or {}).get("service"),
                "verdict": result.get("verdict"),
                "top3": top,
                "top1_by_method": {
                    variant: (
                        results[incident_id]["ranking"][0]["candidate"]["service"]
                        if incident_id in results and results[incident_id]["ranking"]
                        else None
                    )
                    for variant, results in {ENGINE_VARIANT: engine, **others}.items()
                },
            }
        )
    return {"run_id": analysis.run_id, "incidents": incidents}


def summary_markdown(summary: dict[str, Any]) -> str:
    lines = [f"# Kết quả phân tích `{summary['run_id']}`", ""]
    if "quality_status" in summary:
        missing = summary.get("unavailable_modalities") or []
        lines += [
            f"Quality gate: `{summary['quality_status']}`; modality không dùng được: "
            + (", ".join(f"`{m}`" for m in missing) if missing else "không có"),
            "",
        ]
    if not summary["incidents"]:
        lines.append("Không có incident nào (detector `fused` không vượt ngưỡng đủ lâu).")
    for item in summary["incidents"]:
        lines += [
            f"## {item['incident_id']} (phát hiện {item['detected_at']}, triệu chứng "
            f"`{item['symptom_service']}`)",
            "",
            f"RCA engine: `{item['verdict']}`",
            "",
        ]
        for entry in item["top3"]:
            score = f"{entry['score']:.3f}" if isinstance(entry["score"], int | float) else "—"
            lines.append(
                f"{entry['rank']}. `{entry['service']}` (điểm {score}, cơ chế "
                f"{entry['mechanism'] or '—'})"
            )
            lines += [f"   - {text}" for text in entry["evidence"] if text]
        methods = item["top1_by_method"]
        lines += ["", "| Phương pháp | Hạng 1 |", "| --- | --- |"]
        lines += [
            f"| {name} | `{top}` |" if top else f"| {name} | — |" for name, top in methods.items()
        ]
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _code() -> dict[str, Any]:
    def git(*args: str) -> str | None:
        try:
            out = subprocess.run(
                ["git", *args], cwd=TRAINING_ROOT, capture_output=True, text=True, check=True
            )
        except (OSError, subprocess.CalledProcessError):
            return None
        return out.stdout.strip()

    status = git("status", "--porcelain", "--", "src", "configs", "baselines")
    return {
        "commit": git("rev-parse", "HEAD"),
        "dirty": bool(status) if status is not None else None,
    }


def _write_manifest(analysis: Analysis, options: Options, status: str, code: int, extra: dict):
    """Ghi `pipeline-manifest.json`; không tự gây lỗi mới (đọc bản ghi freeze có bảo vệ)."""
    try:
        engine = _read_json(_config(ENGINE_RECORD))["engine"]["config"]["path"]
    except (OSError, KeyError, json.JSONDecodeError):
        engine = None
    files = {
        analysis.rel(path): _sha256(path)
        for path in sorted(analysis.root.rglob("*"))
        if path.is_file() and path.name != "pipeline-manifest.json"
    }
    configs = [DETECTOR_CONFIG, INCIDENT_CONFIG, BASELINE_FILE, ENGINE_RECORD, BASELINES_RECORD]
    configs += [engine] if engine else []
    manifest = {
        "pipeline_version": PIPELINE_VERSION,
        "analysis_id": analysis.analysis_id,
        "run_id": analysis.run_id,
        "finished_at": _iso_now(),
        "status": status,
        "exit_code": code,
        "source": "artifact" if options.telemetry is not None else "export",
        "options": {
            "with_baselines": options.with_baselines,
            "continue_on_quality_fail": options.continue_on_quality_fail,
        },
        "code": _code(),
        # Config vắng mặt (lỗi của chính lần chạy) ghi null, để manifest vẫn được ghi.
        "configs": {
            rel: _sha256(_config(rel)) if _config(rel).is_file() else None for rel in configs
        },
        "steps": analysis.steps,
        **extra,
        "files_sha256": files,
    }
    path = analysis.root / "pipeline-manifest.json"
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def analyze(options: Options) -> tuple[int, Analysis, dict[str, Any]]:
    """Chạy cả pipeline; trả (mã thoát, thư mục phân tích, tóm tắt). Mọi lỗi thành `StepError` có
    mã của bước đang chạy (exception gốc giữ làm `__cause__`, traceback ghi vào manifest); manifest
    được ghi cả khi dừng ở bất kỳ bước nào sau khi đã tạo thư mục."""
    analysis = _open(options)
    extra: dict[str, Any] = {}
    step = "input"
    try:
        extra["pinned_configs"] = _check_pinned_configs()
        if options.telemetry is not None:
            _copy_artifact(options.telemetry, analysis)
        else:
            step = "export"
            _export(options, analysis)
        step = "quality"
        extra["quality_status"] = _quality(options, analysis)
        extra["unavailable_modalities"] = unavailable_modalities(analysis.telemetry)
        step = "features"
        _features(analysis)
        step = "detect"
        _detect(analysis)
        step = "engine"
        expected = _engine(analysis)
        variants: list[str] = []
        if options.with_baselines:
            step = "baselines"
            baseline_refs = _baselines(analysis)
            expected.update(baseline_refs)
            variants = list(baseline_refs)
        step = "report"
        _check_config_refs(analysis, expected)
        extra["config_refs"] = expected
        summary = summarize(analysis, variants)
        summary["quality_status"] = extra["quality_status"]
        summary["unavailable_modalities"] = extra["unavailable_modalities"]
        (analysis.root / "summary.md").write_text(summary_markdown(summary), encoding="utf-8")
        (analysis.root / "summary.json").write_text(
            json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        _write_manifest(analysis, options, "completed", 0, extra)
        return 0, analysis, summary
    except Exception as exc:  # noqa: BLE001 - mọi lỗi thành mã của bước, ghi manifest rồi ném lại
        error = exc if isinstance(exc, StepError) else StepError(step, _describe(exc))
        extra["error"] = {"step": error.step, "message": str(error)}
        if not isinstance(exc, StepError):
            extra["error"]["traceback"] = "".join(
                traceback.format_exception(type(exc), exc, exc.__traceback__)
            )
        _write_manifest(analysis, options, "failed", error.code, extra)
        if error is exc:
            raise
        raise error from exc


def _describe(exc: BaseException) -> str:
    return "".join(traceback.format_exception_only(type(exc), exc)).strip()
