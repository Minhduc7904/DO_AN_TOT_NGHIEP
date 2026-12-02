"""Phép biến đổi quan sát suy giảm E3 (`degradation.v1`, evaluation-protocol-v1 mục 13.1–13.4).

Biến artifact export đầy đủ của một run thành artifact dẫn xuất, offline, cùng `run_id` (không chạy
lại workload hay fault). Ba loại, cấu hình ở `configs/degradation-v1.json`:

- `trace_keep`: giữ hoặc bỏ **cả trace** theo `u(trace_id, seed) < keep_ratio` (`keep_fraction`);
  cùng seed thì tập giữ 10% là tập con của tập giữ 50%. `metrics.parquet` chép nguyên byte; log giữ
  mọi cột, chỉ thêm cờ `trace_dropped_by_degradation` vào `quality_flags` của log có `trace_id`
  thuộc trace đã bỏ (mục 13.2: log tham chiếu trace không còn phải được ghi nhận).
- `log_trace_context_drop`: `trace_id`, `span_id` của mọi log thành null; các cột khác giữ nguyên;
  metrics và traces chép nguyên byte.
- `modality_drop` (M, T, L): không ghi file của modality bị bỏ; `modality_availability` của nó là
  `filtered_by_degradation`, không điền 0.

**Contract `filtered_by_degradation`** (task-06 tuần 18 sở hữu; telemetry-and-ground-truth-schema-v1
mục 6.1, 7.1):

- manifest dẫn xuất: `artifact_kind = derived`, `variant_kind = degraded`, `artifact_id` mới
  (`<source_artifact_id>--<analysis_variant_id>`), `source_artifact_id`, `analysis_variant_id`,
  `transformation_type` (= `degradation_type` của protocol), `transformation_config_version`,
  `transformation_config_sha256`, `transformation_seed`, `transformation_parameters`, và
  `degradation` (số bản ghi trước/sau, trace giữ/bỏ, span theo runtime của nguồn);
- modality bị bỏ cả khối: `modality_availability.<modality> = filtered_by_degradation`;
- `TelemetryQualityReport` mới cho artifact dẫn xuất (`quality.evaluate`): lý do do suy giảm có tiền
  tố `filtered_by_degradation:` và nằm ở `degradation.expected_reasons`; lý do khác (kể cả lý do đã
  có ở nguồn, ví dụ trace `truncated`) ở `degradation.other_reasons`. Trạng thái theo runtime:
  `filtered_by_degradation` khi cả modality bị bỏ, `sampled_or_dropped` khi runtime có span ở nguồn
  nhưng mọi trace chứa span đó đều bị bỏ.

`RunGroundTruth`, workload, thời điểm fault không nằm trong artifact telemetry nên không bị đụng.
Artifact đã ghi không bị ghi đè (protocol mục 21.4): thư mục đích phải chưa tồn tại; ghi vào thư mục
tạm rồi đổi tên.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from types import MappingProxyType
from typing import Any

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from ..graph.config import TRAINING_ROOT
from .availability import DROPPED_TRACE_FLAG, FILTERED
from .validation.quality import CONTEXT_LOG_EVENTS, QualityConfig, evaluate

CONFIG_VERSION = "degradation.v1"
DEFAULT_DEGRADATION_CONFIG = TRAINING_ROOT / "configs" / "degradation-v1.json"
MODALITY_FILES = {"metrics": "metrics.parquet", "traces": "spans.parquet", "logs": "logs.parquet"}
MODALITY_CODES = {"M": "metrics", "T": "traces", "L": "logs"}
TYPES = ("trace_keep", "log_trace_context_drop", "modality_drop")
LOG_TRACE_FIELDS = ("trace_id", "span_id")
#: Khóa trong `attributes` của log có thể nối log sang trace (traceId, otel.trace_id, traceparent…).
TRACE_LINK_KEY = re.compile(r"trace|span", re.IGNORECASE)
#: Mốc `rq4-full` của protocol mục 13.1: artifact đầy đủ, không biến đổi.
FULL_VARIANT = "rq4-full"


class DegradationError(ValueError):
    pass


@dataclass(frozen=True)
class Variant:
    analysis_variant_id: str
    degradation_type: str
    parameters: MappingProxyType

    @property
    def dropped_modality(self) -> str | None:
        if self.degradation_type != "modality_drop":
            return None
        return MODALITY_CODES[self.parameters["modality"]]


@dataclass(frozen=True)
class DegradationConfig:
    version: str
    sha256: str
    seed: int
    variants: MappingProxyType  # analysis_variant_id -> Variant
    data: MappingProxyType


def _check_variant(name: str, spec: dict[str, Any]) -> Variant:
    kind = spec.get("degradation_type")
    params = dict(spec.get("parameters") or {})
    if kind not in TYPES:
        raise DegradationError(f"{name}: degradation_type {kind!r} không thuộc {TYPES}")
    if kind == "trace_keep":
        ratio = params.get("keep_ratio")
        if not isinstance(ratio, int | float) or not 0 < ratio < 1:
            raise DegradationError(f"{name}: keep_ratio phải trong (0, 1)")
        if params.get("granularity") != "whole_trace":
            raise DegradationError(f"{name}: chỉ hỗ trợ granularity whole_trace (mục 13.2)")
    elif kind == "log_trace_context_drop":
        if tuple(params.get("fields") or ()) != LOG_TRACE_FIELDS:
            raise DegradationError(f"{name}: fields phải là {list(LOG_TRACE_FIELDS)}")
    elif params.get("modality") not in MODALITY_CODES:
        raise DegradationError(f"{name}: modality phải thuộc {sorted(MODALITY_CODES)}")
    return Variant(name, kind, MappingProxyType(params))


def load_degradation_config(path: Path = DEFAULT_DEGRADATION_CONFIG) -> DegradationConfig:
    raw = path.read_bytes()
    data = json.loads(raw)
    if data.get("degradation_config_version") != CONFIG_VERSION:
        raise DegradationError(f"{path}: cần degradation_config_version {CONFIG_VERSION}")
    seed = data.get("seed")
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise DegradationError(f"{path}: seed phải là số nguyên")
    variants = {name: _check_variant(name, spec) for name, spec in data["variants"].items()}
    if FULL_VARIANT in variants:
        raise DegradationError(f"{FULL_VARIANT} là artifact gốc, không phải biến thể")
    return DegradationConfig(
        version=CONFIG_VERSION,
        sha256=hashlib.sha256(raw).hexdigest(),
        seed=seed,
        variants=MappingProxyType(variants),
        data=MappingProxyType(data),
    )


def keep_fraction(trace_id: str, seed: int) -> float:
    """u ∈ [0, 1) xác định theo (seed, trace_id); giữ trace khi u < keep_ratio."""
    digest = hashlib.sha256(f"{seed}:{trace_id}".encode()).digest()
    return int.from_bytes(digest[:8], "big") / 2**64


def kept_traces(trace_ids: list[str], seed: int, keep_ratio: float) -> set[str]:
    return {t for t in trace_ids if keep_fraction(t, seed) < keep_ratio}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _iso_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _write(table: pa.Table, path: Path) -> None:
    # Cùng cách nén với export (`telemetry/export.py`).
    pq.write_table(table, path, compression="zstd")


def _resolve_query_start(source_dir: Path, manifest: dict[str, Any]) -> str:
    """Mốc export bắt đầu truy vấn backend của nguồn (feature pipeline cần nó để cắt cửa sổ theo độ
    trễ thu thập). Ghi thẳng vào manifest dẫn xuất để artifact dẫn xuất không phụ thuộc vị trí
    `run-manifest.json`. Import trễ: feature pipeline import ngược `telemetry`."""
    from ..features.pipeline import FeatureError, resolve_query_start

    try:
        value, _source = resolve_query_start(source_dir, manifest)
    except FeatureError as error:
        # Không có mốc thì feature pipeline sẽ từ chối artifact dẫn xuất; báo ngay tại đây.
        raise DegradationError(f"Không tạo được artifact dẫn xuất: {error}") from error
    return value.isoformat().replace("+00:00", "Z")


def _check_source(source_dir: Path) -> dict[str, Any]:
    path = source_dir / "manifest.json"
    if not path.is_file():
        raise DegradationError(f"Thiếu {path}")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    # Mục 13.2: nguồn phải là artifact đầy đủ của run, không biến đổi chồng lên artifact dẫn xuất.
    if manifest.get("variant_kind") != "full" or manifest.get("source_artifact_id"):
        raise DegradationError(f"{source_dir}: nguồn phải là artifact đầy đủ (variant_kind full)")
    for modality, entry in (manifest.get("files") or {}).items():
        file = source_dir / entry["path"]
        if not file.is_file():
            raise DegradationError(f"{source_dir}: thiếu file {entry['path']} của {modality}")
        if _sha256(file) != entry["sha256"]:
            raise DegradationError(f"{file}: sha256 khác manifest nguồn")
    return manifest


def _trace_keep(
    source_dir: Path, target: Path, variant: Variant, seed: int, stats: dict[str, Any]
) -> None:
    spans = pq.read_table(source_dir / MODALITY_FILES["traces"])
    trace_ids = sorted(t for t in pc.unique(spans["trace_id"]).to_pylist() if t)
    keep = kept_traces(trace_ids, seed, float(variant.parameters["keep_ratio"]))
    dropped = set(trace_ids) - keep
    mask = pc.is_in(spans["trace_id"], value_set=pa.array(sorted(keep), pa.string()))
    mask = pc.fill_null(mask, False)
    kept = spans.filter(mask)
    _write(kept, target / MODALITY_FILES["traces"])
    source_by_runtime = Counter(spans["service_name"].to_pylist())
    kept_by_runtime = Counter(kept["service_name"].to_pylist())
    stats["traces"] = {
        "source_traces": len(trace_ids),
        "kept_traces": len(keep),
        "dropped_traces": len(dropped),
        "source_spans": spans.num_rows,
        "kept_spans": kept.num_rows,
        "kept_trace_ratio": round(len(keep) / len(trace_ids), 4) if trace_ids else None,
        "spans_by_runtime": {
            runtime: {"source": count, "kept": kept_by_runtime.get(runtime, 0)}
            for runtime, count in sorted(source_by_runtime.items())
        },
    }
    del spans, kept
    logs_path = source_dir / MODALITY_FILES["logs"]
    if logs_path.is_file():
        logs = pq.read_table(logs_path)
        hit = pc.fill_null(
            pc.is_in(logs["trace_id"], value_set=pa.array(sorted(dropped), pa.string())), False
        )
        flags = [
            [*(old or []), DROPPED_TRACE_FLAG] if is_hit else old
            for old, is_hit in zip(logs["quality_flags"].to_pylist(), hit.to_pylist(), strict=True)
        ]
        index = logs.schema.get_field_index("quality_flags")
        logs = logs.set_column(
            index, logs.schema.field(index), pa.array(flags, logs.schema.field(index).type)
        )
        _write(logs, target / MODALITY_FILES["logs"])
        stats["logs"] = {
            "logs": logs.num_rows,
            "logs_referencing_dropped_trace": int(pc.sum(hit.cast(pa.int64())).as_py() or 0),
        }


def _source_log_quality(logs: pa.Table) -> dict[str, Any]:
    """Số log trùng (khóa như `quality.evaluate`, còn `trace_id`) và tương quan log–trace của nguồn,
    tính trước khi xóa `trace_id`: sau khi xóa, hai log khác trace có thể trùng khóa, và tỉ lệ
    tương quan luôn 0. Quality report của biến thể dùng số này để không sinh lý do giả và không
    che thiếu hụt của nguồn."""
    seen: set[tuple[Any, ...]] = set()
    duplicates = 0
    columns = ("timestamp", "service_name", "message", "trace_id")
    for row in logs.select(list(columns)).to_pylist():
        key = tuple(row[c] for c in columns)
        duplicates += key in seen
        seen.add(key)
    context = logs.filter(
        pc.fill_null(pc.is_in(logs["event"], value_set=pa.array(sorted(CONTEXT_LOG_EVENTS))), False)
    )
    correlated = context.num_rows - context["trace_id"].null_count
    return {
        "duplicate_log_record_count": duplicates,
        "context_logs": context.num_rows,
        "trace_correlated_context_logs": correlated,
        "log_correlation_ratio": round(correlated / context.num_rows, 4)
        if context.num_rows
        else None,
    }


def _check_attributes(logs: pa.Table) -> None:
    """`attributes` không được mang liên kết trace (nếu có, phép biến đổi mất ý nghĩa)."""
    for text in pc.unique(logs["attributes"]).to_pylist():
        if not text:
            continue
        try:
            keys = json.loads(text)
        except json.JSONDecodeError as error:
            raise DegradationError(f"attributes của log không phải JSON: {text[:80]}") from error
        leaked = (
            sorted(k for k in keys if TRACE_LINK_KEY.search(k)) if isinstance(keys, dict) else []
        )
        if leaked:
            raise DegradationError(f"attributes của log chứa {leaked}: cần bỏ cả ở đó")


def _log_trace_context_drop(source_dir: Path, target: Path, stats: dict[str, Any]) -> None:
    logs = pq.read_table(source_dir / MODALITY_FILES["logs"])
    _check_attributes(logs)
    source_quality = _source_log_quality(logs)
    before = {name: logs.num_rows - logs[name].null_count for name in LOG_TRACE_FIELDS}
    for name in LOG_TRACE_FIELDS:
        index = logs.schema.get_field_index(name)
        field = logs.schema.field(index)
        logs = logs.set_column(index, field, pa.nulls(logs.num_rows, field.type))
    _write(logs, target / MODALITY_FILES["logs"])
    stats["logs"] = {
        "logs": logs.num_rows,
        "cleared": before,
        # Log còn `message_id` vẫn nối được sang span CONSUMER; protocol chỉ bỏ trace_id/span_id.
        "logs_with_message_id": logs.num_rows - logs["message_id"].null_count,
        "source": source_quality,
    }


def degrade(
    source_dir: Path,
    out_dir: Path,
    variant: Variant,
    config: DegradationConfig,
    *,
    quality_config: QualityConfig | None = None,
) -> dict[str, Any]:
    """Sinh một biến thể; trả manifest dẫn xuất. `out_dir` phải chưa tồn tại."""
    if out_dir.exists():
        raise DegradationError(f"{out_dir} đã tồn tại: không ghi đè artifact (mục 21.4)")
    source = _check_source(source_dir)
    files = source.get("files") or {}
    needed = {
        "trace_keep": "traces",
        "log_trace_context_drop": "logs",
        "modality_drop": variant.dropped_modality,
    }[variant.degradation_type]
    if needed not in files:
        raise DegradationError(
            f"{source_dir}: không có {needed} ({source['modality_availability'].get(needed)})"
        )
    out_dir.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=f".{out_dir.name}-", dir=out_dir.parent))
    try:
        stats: dict[str, Any] = {}
        if variant.degradation_type == "trace_keep":
            _trace_keep(source_dir, work, variant, config.seed, stats)
        elif variant.degradation_type == "log_trace_context_drop":
            _log_trace_context_drop(source_dir, work, stats)
        changed = {name for name in MODALITY_FILES if (work / MODALITY_FILES[name]).is_file()}
        dropped = variant.dropped_modality
        new_files: dict[str, Any] = {}
        for modality, entry in files.items():
            if modality == dropped:
                continue
            path = work / entry["path"]
            if modality not in changed:
                shutil.copyfile(source_dir / entry["path"], path)
            count = (
                entry["record_count"]
                if modality not in changed
                else pq.read_metadata(path).num_rows
            )
            new_files[modality] = {
                "path": entry["path"],
                "sha256": _sha256(path),
                "record_count": count,
                "source_sha256": entry["sha256"],
                "transformed": modality in changed,
            }
        availability = dict(source["modality_availability"])
        if dropped:
            availability[dropped] = FILTERED
            stats[dropped] = {"dropped_records": files[dropped]["record_count"]}
        artifact_id = f"{source['artifact_id']}--{variant.analysis_variant_id}"
        manifest = {
            **source,
            "artifact_id": artifact_id,
            "artifact_kind": "derived",
            "variant_kind": "degraded",
            "source_artifact_id": source["artifact_id"],
            "source_manifest_sha256": _sha256(source_dir / "manifest.json"),
            "analysis_variant_id": variant.analysis_variant_id,
            "modality_availability": availability,
            "files": new_files,
            "record_count": sum(entry["record_count"] for entry in new_files.values()),
            "generated_at": _iso_now(),
            # Cùng mốc mà feature pipeline dùng cho artifact nguồn (mốc sớm nhất), để cặp (full,
            # biến thể) của E3 cắt cửa sổ như nhau dù artifact dẫn xuất nằm ở đâu.
            "query_started_at": _resolve_query_start(source_dir, source),
            "transformation_type": variant.degradation_type,
            "transformation_config_version": config.version,
            "transformation_config_sha256": config.sha256,
            "transformation_seed": config.seed,
            "transformation_parameters": dict(variant.parameters),
            "transformation_code": code_provenance(),
            "degradation": stats,
            "quality_report_id": None,
        }
        _dump(work / "manifest.json", manifest)
        report = evaluate(work, quality_config)
        _dump(work / "quality-report.json", report)
        manifest["quality_report_id"] = report["quality_report_id"]
        _dump(work / "manifest.json", manifest)
        # mkdtemp tạo 0700; artifact dẫn xuất mang quyền như thư mục thường (theo umask).
        umask = os.umask(0)
        os.umask(umask)
        work.chmod(0o777 & ~umask)
        work.rename(out_dir)
    except BaseException:
        shutil.rmtree(work, ignore_errors=True)
        raise
    return manifest


def code_provenance() -> dict[str, Any]:
    """Commit của code biến đổi và phiên bản pyarrow (sha256 của parquet phụ thuộc writer)."""

    def git(*args: str) -> str | None:
        try:
            out = subprocess.run(
                ["git", *args], cwd=TRAINING_ROOT, capture_output=True, text=True, check=True
            )
        except (OSError, subprocess.CalledProcessError):
            return None
        return out.stdout.strip()

    status = git("status", "--porcelain", "--", "src", "configs")
    return {
        "commit": git("rev-parse", "HEAD"),
        "dirty": bool(status) if status is not None else None,
        "pyarrow": pa.__version__,
    }


def _dump(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def derived_dir(source_dir: Path, analysis_variant_id: str) -> Path:
    """Vị trí mặc định: cạnh `telemetry/` của run (`<run>/telemetry-<analysis_variant_id>/`), để
    `run-manifest.json` vẫn ở thư mục cha như artifact gốc."""
    return source_dir.parent / f"{source_dir.name}-{analysis_variant_id}"


def async_fallback_check(source_dir: Path) -> dict[str, Any]:
    """Mục 13.4: span PRODUCER có `message_id` không, để nối async bằng `message_id` khi trace bị
    bỏ. Chỉ ghi kết quả; không tổng hợp liên kết trace."""
    path = source_dir / MODALITY_FILES["traces"]
    if not path.is_file():
        return {"checked": False}
    spans = pq.read_table(path, columns=["span_kind", "message_id"])
    result: dict[str, Any] = {"checked": True}
    for kind in ("producer", "consumer"):
        part = spans.filter(pc.fill_null(pc.equal(spans["span_kind"], kind), False))
        result[kind] = {
            "spans": part.num_rows,
            "with_message_id": part.num_rows - part["message_id"].null_count,
        }
    logs_path = source_dir / MODALITY_FILES["logs"]
    if logs_path.is_file():
        logs = pq.read_table(logs_path, columns=["message_id"])
        result["logs_with_message_id"] = logs.num_rows - logs["message_id"].null_count
    result["feasible"] = result["producer"]["with_message_id"] > 0
    return result
