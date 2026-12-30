"""Đọc thư mục kết quả của lệnh `aiops-training analyze`: `<data-root>/<run_id>/<analysis_id>/`.

Chỉ đọc, không tính lại điểm hay hạng. Mỗi lần gọi đọc lại thư mục, nên lần phân tích vừa chạy xong
hiện ra ngay khi tải lại trang.

Cùng một `incident_id` có mặt ở nhiều lần phân tích của một run, nên khóa của incident là bộ ba
(run_id, analysis_id, incident_id).
"""

from __future__ import annotations

import fnmatch
import hashlib
import io
import json
import logging
import math
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

from .errors import DataError, NotFoundError
from .models import Graph, IncidentDetail, IncidentRow, Timeline

logger = logging.getLogger(__name__)

ENGINE = "rca-engine"
MANIFEST = "pipeline-manifest.json"
INCIDENTS = Path("telemetry/features-w30/anomalies/incidents-fused.json")
QUALITY = Path("telemetry/quality-report.json")
ANOMALIES = Path("telemetry/features-w30/anomalies/anomalies-fused.parquet")
#: Dòng thời gian hiện thêm chừng này trước lúc bắt đầu và sau lúc hết sự cố.
CONTEXT_BEFORE = timedelta(minutes=5)
CONTEXT_AFTER = timedelta(minutes=2)
SAFE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


@dataclass(frozen=True)
class Analysis:
    path: Path
    run_id: str
    analysis_id: str
    finished_at: str | None
    quality_status: str | None
    unavailable_modalities: list[str]
    #: incident_id -> mục trong `summary.json` (top 3, hạng 1 từng phương pháp).
    summaries: dict[str, dict[str, Any]]
    #: incident_id -> mục trong `incidents-fused.json` (mốc thời gian, lý do mở).
    records: dict[str, dict[str, Any]]
    #: Đường dẫn file (tính từ `path`) -> sha256 ghi lúc phân tích xong.
    files_sha256: dict[str, str]


@dataclass
class Scan:
    analyses: list[Analysis] = field(default_factory=list)
    #: Lần phân tích `completed` nhưng không đọc được (đã ghi log).
    skipped: int = 0
    #: Lần phân tích có manifest nhưng dừng giữa chừng.
    not_completed: int = 0


@dataclass(frozen=True)
class Result:
    raw: bytes
    data: dict[str, Any]
    sha256: str
    integrity: str


def _read_json(path: Path) -> Any:
    return json.loads(path.read_bytes())


class Store:
    def __init__(
        self, data_root: Path, analysis_pattern: str = "*", evaluation: Path | None = None
    ):
        self.data_root = data_root
        self.analysis_pattern = analysis_pattern
        self._truth = _load_evaluation(evaluation) if evaluation else None

    def scan(self) -> Scan:
        found = Scan()
        for manifest_path in sorted(self.data_root.glob(f"*/*/{MANIFEST}")):
            path = manifest_path.parent
            if not fnmatch.fnmatchcase(path.name, self.analysis_pattern):
                continue
            try:
                manifest = _read_json(manifest_path)
                if manifest["status"] != "completed":
                    found.not_completed += 1
                    continue
                found.analyses.append(_load_analysis(path, manifest))
            # Một lần phân tích hỏng không được làm mất cả danh sách.
            except (OSError, ValueError, KeyError, TypeError, AttributeError, DataError):
                found.skipped += 1
                logger.warning("Bỏ qua lần phân tích không đọc được: %s", path, exc_info=True)
        return found

    def list_incidents(
        self, run_id: str | None = None, service: str | None = None
    ) -> list[dict[str, Any]]:
        rows = [
            _row(analysis, incident_id)
            for analysis in self.scan().analyses
            for incident_id in analysis.summaries
            if run_id is None or analysis.run_id == run_id
        ]
        if service is not None:
            rows = [
                row
                for row in rows
                if service in (row["symptom_service"], (row["top1"] or {}).get("service"))
            ]
        # Khóa phụ giữ thứ tự cố định khi nhiều lần phân tích của một run có cùng detected_at.
        rows.sort(key=lambda row: (row["run_id"], row["analysis_id"], row["incident_id"]))
        rows.sort(key=lambda row: row["detected_at"], reverse=True)
        return rows

    def find(self, run_id: str, analysis_id: str, incident_id: str) -> Analysis:
        """Chỉ nhận khóa có trong thư mục đã quét; không ghép giá trị từ địa chỉ web vào đường
        dẫn file."""
        for analysis in self.scan().analyses:
            if (analysis.run_id, analysis.analysis_id) == (run_id, analysis_id):
                if incident_id in analysis.summaries:
                    return analysis
                break
        raise NotFoundError(
            "incident_not_found", f"Không có incident {incident_id} trong {run_id}/{analysis_id}"
        )

    def result(self, analysis: Analysis, incident_id: str) -> Result:
        folder = analysis.path / "results" / ENGINE / analysis.run_id
        path = folder / f"{incident_id}.json"
        try:
            raw = path.read_bytes()
            data = json.loads(raw)
        except (OSError, ValueError) as error:
            logger.exception("Không đọc được kết quả RCA %s", path)
            raise DataError(
                "result_unreadable", f"Không đọc được kết quả RCA của {incident_id}"
            ) from error
        digest = hashlib.sha256(raw).hexdigest()
        return Result(raw, data, digest, _integrity(folder / "manifest.json", incident_id, digest))

    def detail(self, run_id: str, analysis_id: str, incident_id: str) -> dict[str, Any]:
        analysis = self.find(run_id, analysis_id, incident_id)
        result = self.result(analysis, incident_id)
        try:
            detail = self._detail(analysis, incident_id, result)
            IncidentDetail.model_validate(detail)
            return detail
        # ValueError gồm cả lỗi kiểm kiểu của Pydantic.
        except (KeyError, TypeError, AttributeError, ValueError) as error:
            logger.exception("Kết quả RCA sai cấu trúc: %s/%s", analysis.path, incident_id)
            raise DataError(
                "result_invalid", f"Kết quả RCA của {incident_id} sai cấu trúc"
            ) from error

    def _detail(self, analysis: Analysis, incident_id: str, result: Result) -> dict[str, Any]:
        data = result.data
        record = analysis.records[incident_id]
        row = _row(analysis, incident_id)
        missing = {
            entry["service"]: entry.get("missing_modalities") or []
            for entry in (data.get("diagnostics") or {}).get("order") or []
        }
        ranking = [
            {
                "rank": entry["rank"],
                "service": entry["candidate"]["service"],
                "component": entry["candidate"].get("component"),
                "score": entry["score"],
                "components": entry.get("components"),
                "mechanism": entry.get("mechanism"),
                "propagation_path": entry.get("propagation_path") or [],
                "missing_modalities": missing.get(entry["candidate"]["service"], []),
            }
            for entry in data["ranking"]
        ]
        ranker = (data["model"].get("parameters") or {}).get("ranker") or {}
        return {
            **row,
            "duration_s": record.get("duration_s"),
            "symptom": _symptom(data, record),
            "verdict": data["verdict"],
            "verdict_reason": (data.get("diagnostics") or {}).get("verdict_reason"),
            "top1": ranking[0] if ranking else None,
            "ranking": ranking,
            "weights": ranker.get("weights"),
            "top1_by_method": analysis.summaries[incident_id].get("top1_by_method") or {},
            "quality_reasons": quality_reasons(analysis),
            "unavailable_modalities": analysis.unavailable_modalities,
            "analysis_finished_at": analysis.finished_at,
            "result_sha256": result.sha256,
            "integrity": result.integrity,
            "evaluation": self._evaluation(analysis.run_id, incident_id, ranking),
        }

    def evidence(
        self, run_id: str, analysis_id: str, incident_id: str, service: str | None = None
    ) -> list[dict[str, Any]]:
        analysis = self.find(run_id, analysis_id, incident_id)
        data = self.result(analysis, incident_id).data
        try:
            return [
                {"candidate": entry["candidate"]["service"], "rank": entry["rank"], **item}
                for entry in data["ranking"]
                if service is None or entry["candidate"]["service"] == service
                for item in entry.get("evidence") or []
            ]
        except (KeyError, TypeError, AttributeError) as error:
            logger.exception("Bằng chứng sai cấu trúc: %s/%s", analysis.path, incident_id)
            raise DataError(
                "result_invalid", f"Kết quả RCA của {incident_id} sai cấu trúc"
            ) from error

    def graph(self, run_id: str, analysis_id: str, incident_id: str) -> dict[str, Any]:
        """Đồ thị engine đã dùng cho incident này, chỉ giữ cạnh đo được (bỏ cạnh chỉ có trong thiết
        kế)."""
        analysis = self.find(run_id, analysis_id, incident_id)
        relative = Path("results") / ENGINE / "graphs" / run_id / f"{incident_id}.json"
        if not (analysis.path / relative).is_file():
            raise NotFoundError("graph_not_found", "Lần phân tích này không dựng đồ thị service")
        raw = _read_checked(analysis, relative)
        try:
            data = json.loads(raw)
            graph = {
                "window_start": data["window"]["start"],
                "window_end": data["window"]["end"],
                "nodes": [{"id": node["id"], "kind": node["kind"]} for node in data["nodes"]],
                "edges": [_edge(edge) for edge in data["edges"] if edge["observed"]],
            }
            Graph.model_validate(graph)
            return graph
        except (KeyError, TypeError, AttributeError, ValueError) as error:
            logger.exception("Đồ thị sai cấu trúc: %s", analysis.path / relative)
            raise DataError("graph_invalid", f"Đồ thị của {incident_id} sai cấu trúc") from error

    def timeline(self, run_id: str, analysis_id: str, incident_id: str) -> dict[str, Any]:
        """Điểm bất thường của từng service theo cửa sổ, quanh lúc xảy ra incident."""
        analysis = self.find(run_id, analysis_id, incident_id)
        if not (analysis.path / ANOMALIES).is_file():
            raise NotFoundError("timeline_not_found", "Lần phân tích này không có điểm bất thường")
        raw = _read_checked(analysis, ANOMALIES)
        window = self.result(analysis, incident_id).data.get("window")
        try:
            table = pq.read_table(io.BytesIO(raw), columns=ANOMALY_COLUMNS)
            timeline = _timeline(table.to_pylist(), analysis.records[incident_id], window)
            Timeline.model_validate(timeline)
            return timeline
        except (KeyError, TypeError, AttributeError, ValueError, pa.ArrowException) as error:
            logger.exception("Điểm bất thường sai cấu trúc: %s", analysis.path / ANOMALIES)
            raise DataError(
                "timeline_invalid", f"Điểm bất thường của {analysis_id} sai cấu trúc"
            ) from error

    def _evaluation(
        self, run_id: str, incident_id: str, ranking: list[dict[str, Any]]
    ) -> dict[str, Any] | None:
        """None khi không bật `--evaluation`. Incident ngoài tập chấm, và incident engine từ chối
        xếp hạng, không có đúng hay sai."""
        if self._truth is None:
            return None
        truth = self._truth.get((run_id, incident_id))
        if truth is None:
            return {"status": "not_scored", "root_cause_service": None, "top1_correct": None}
        return {
            "status": "scored",
            "root_cause_service": truth,
            "top1_correct": ranking[0]["service"] == truth if ranking else None,
        }


def _read_checked(analysis: Analysis, relative: Path) -> bytes:
    """Đọc file phụ và so với sha256 trong manifest; file đã bị sửa thì không vẽ."""
    path = analysis.path / relative
    try:
        raw = path.read_bytes()
    except OSError as error:
        logger.exception("Không đọc được %s", path)
        raise DataError("file_unreadable", f"Không đọc được {relative.name}") from error
    expected = analysis.files_sha256.get(relative.as_posix())
    if expected is None:
        logger.warning("Không có sha256 để kiểm %s", path)
    elif hashlib.sha256(raw).hexdigest() != expected:
        raise DataError(
            "file_changed", f"{relative.name} khác với mã sha256 ghi lúc phân tích xong"
        )
    return raw


def _edge(edge: dict[str, Any]) -> dict[str, Any]:
    source = "metric" if edge.get("count_source") == "metric" else "trace"
    return {
        "source": edge["source"],
        "target": edge["target"],
        "type": edge["type"],
        "calls": edge.get(f"{source}_calls"),
        "errors": edge.get(f"{source}_errors"),
    }


ANOMALY_COLUMNS = [
    "window_start",
    "window_end",
    "warmup",
    "service_name",
    "score",
    "threshold",
    "flagged",
    "telemetry_silent",
    "top_signal",
    "top_entity",
]


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _timeline(
    rows: list[dict[str, Any]], record: dict[str, Any], used: dict[str, str]
) -> dict[str, Any]:
    start = datetime.fromisoformat(record["estimated_start_time"]) - CONTEXT_BEFORE
    resolved = record.get("resolved_at")
    end = datetime.fromisoformat(resolved) + CONTEXT_AFTER if resolved else None
    # Cùng điều kiện với `window_rows` của engine.
    used_start, used_end = (datetime.fromisoformat(used[key]) for key in ("start", "end"))
    kept = [
        row
        for row in rows
        if row["window_start"] >= start and (end is None or row["window_end"] <= end)
    ]
    windows = sorted({(row["window_start"], row["window_end"]) for row in kept})
    cells = {(row["service_name"], row["window_start"]): _cell(row) for row in kept}
    return {
        "windows": [
            {
                "start": _iso(opened),
                "end": _iso(closed),
                "used": opened >= used_start and closed <= used_end,
            }
            for opened, closed in windows
        ],
        "rows": [
            {
                "service": service,
                "cells": [
                    cells.get((service, opened), {"state": "no_data"}) for opened, _ in windows
                ],
            }
            for service in sorted({row["service_name"] for row in kept})
        ],
    }


def _cell(row: dict[str, Any]) -> dict[str, Any]:
    # Giai đoạn khởi động chưa có mức bình thường ổn định, engine cũng bỏ qua.
    if row["warmup"]:
        return {"state": "no_data"}
    if row["telemetry_silent"]:
        return {"state": "silent"}
    if row["score"] is None:
        return {"state": "no_data"}
    return {
        "state": "abnormal" if row["flagged"] else "normal",
        # JSON không ghi được số vô hạn.
        "ratio": row["score"] / row["threshold"]
        if row["threshold"] and math.isfinite(row["score"])
        else None,
        "signal": row["top_signal"],
        "entity": row["top_entity"],
    }


def _symptom(data: dict[str, Any], record: dict[str, Any]) -> dict[str, Any] | None:
    """Thêm `entity` (ví dụ `ai-worker|ai-llm-provider`): với tín hiệu của kết nối, `service` chỉ là
    bên gọi, còn bên chậm hoặc lỗi nằm ở đầu kia."""
    symptom = data.get("symptom")
    if symptom is None:
        return None
    return {**symptom, "entity": (record.get("first_symptom") or {}).get("entity")}


def _symptom_ties(record: dict[str, Any], symptom_service: str | None) -> list[str]:
    """Service bắt đầu cùng lúc với triệu chứng đầu tiên. Khi hòa, lifecycle lấy tên đứng trước theo
    bảng chữ cái, nên chỉ nêu một tên là nói quá."""
    episodes = record.get("episodes") or []
    first = min((episode["estimated_start_time"] for episode in episodes), default=None)
    return sorted(
        {episode["service"] for episode in episodes if episode["estimated_start_time"] == first}
        - {symptom_service}
    )


def quality_reasons(analysis: Analysis) -> list[str] | None:
    path = analysis.path / QUALITY
    try:
        return list(_read_json(path)["reasons"])
    except (OSError, ValueError, KeyError, TypeError):
        logger.warning("Không đọc được báo cáo chất lượng dữ liệu: %s", path, exc_info=True)
        return None


def _load_analysis(path: Path, manifest: dict[str, Any]) -> Analysis:
    run_id, analysis_id = path.parent.name, path.name
    summary = _read_json(path / "summary.json")
    if summary["run_id"] != run_id:
        raise DataError("analysis_invalid", f"summary.json thuộc run {summary['run_id']}")
    summaries = {item["incident_id"]: item for item in summary["incidents"]}
    records = {item["incident_id"]: item for item in _read_json(path / INCIDENTS)["incidents"]}
    for incident_id in summaries:
        if not SAFE_NAME.fullmatch(incident_id):
            raise DataError("analysis_invalid", f"incident_id không hợp lệ: {incident_id!r}")
        if incident_id not in records:
            raise DataError("analysis_invalid", f"{incident_id} không có trong {INCIDENTS}")
    analysis = Analysis(
        path=path,
        run_id=run_id,
        analysis_id=analysis_id,
        finished_at=manifest.get("finished_at"),
        quality_status=summary.get("quality_status"),
        unavailable_modalities=summary.get("unavailable_modalities") or [],
        summaries=summaries,
        records=records,
        files_sha256=manifest.get("files_sha256") or {},
    )
    for incident_id in summaries:
        # Thiếu trường hoặc sai kiểu thì lộ ra ở đây, không làm hỏng cả danh sách.
        IncidentRow.model_validate(_row(analysis, incident_id))
    return analysis


def _row(analysis: Analysis, incident_id: str) -> dict[str, Any]:
    summary = analysis.summaries[incident_id]
    top = summary["top3"][0] if summary["top3"] else None
    record = analysis.records[incident_id]
    return {
        "run_id": analysis.run_id,
        "analysis_id": analysis.analysis_id,
        "incident_id": incident_id,
        "estimated_start_time": record.get("estimated_start_time"),
        "detected_at": summary["detected_at"],
        "resolved_at": record.get("resolved_at"),
        "symptom_service": summary["symptom_service"],
        "symptom_ties": _symptom_ties(record, summary["symptom_service"]),
        "verdict": summary["verdict"],
        "top1": None
        if top is None
        else {
            "service": top["service"],
            "score": top["score"],
            "mechanism": top.get("mechanism"),
        },
        "quality_status": analysis.quality_status,
    }


def _integrity(manifest_path: Path, incident_id: str, digest: str) -> str:
    """`unverified`: không có sha256 để so, khác với `mismatch` (có và lệch)."""
    try:
        entries = {
            entry["incident_id"]: entry["sha256"] for entry in _read_json(manifest_path)["results"]
        }
    except (OSError, ValueError, KeyError, TypeError):
        logger.warning("Không đọc được sha256 của kết quả: %s", manifest_path, exc_info=True)
        return "unverified"
    expected = entries.get(incident_id)
    if expected is None:
        return "unverified"
    return "ok" if expected == digest else "mismatch"


def _load_evaluation(path: Path) -> dict[tuple[str, str], str]:
    """Artifact của `evaluate-rca`: (run_id, incident được chấm) -> service gốc thật."""
    try:
        return {
            (run["run_id"], run["matched_incident_id"]): run["ground_truth_service"]
            for run in _read_json(path)["runs"]
            if run.get("matched_incident_id")
        }
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise DataError("evaluation_invalid", f"Không đọc được file chấm điểm {path}") from error
