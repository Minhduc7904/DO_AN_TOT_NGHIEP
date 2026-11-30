"""Lưu `RcaIncidentResult` (catalogue mục 5.3): mỗi incident một file JSON bất biến cộng
`manifest.json` (`incident_id`, `run_id`, `created_at`, `sha256`).

Bố cục: `<predictions_root>/<run_id>/<incident_id>.json`. `predictions_root` là một thư mục cho mỗi
analysis variant (ví dụ `results/<analysis_variant_id>/`), nên nhiều phương pháp chấm trên cùng
run không ghi đè nhau. File đã ghi không sửa; ghi lại cùng nội dung thì bỏ qua, khác nội dung thì
từ chối.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .schema import schema_errors

MANIFEST_FILE = "manifest.json"
_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


class ResultStoreError(ValueError):
    pass


def _encode(result: dict[str, Any]) -> bytes:
    return (json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode()


def _safe(name: str, value: Any) -> str:
    if not isinstance(value, str) or not _SAFE_ID.match(value):
        raise ResultStoreError(f"{name} không dùng được làm tên file: {value!r}")
    return value


def write_result(result: dict[str, Any], predictions_root: Path) -> Path:
    errors = schema_errors(result)
    if errors:
        raise ResultStoreError(f"RcaIncidentResult sai schema: {errors}")
    run_dir = predictions_root / _safe("run_id", result["run_id"])
    path = run_dir / f"{_safe('incident_id', result['incident_id'])}.json"
    encoded = _encode(result)
    digest = hashlib.sha256(encoded).hexdigest()
    if path.exists():
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ResultStoreError(f"{path} đã có kết quả khác; kết quả đã ghi không sửa")
    else:
        run_dir.mkdir(parents=True, exist_ok=True)
        path.write_bytes(encoded)
    manifest_path = run_dir / MANIFEST_FILE
    entries = (
        json.loads(manifest_path.read_text(encoding="utf-8"))["results"]
        if manifest_path.exists()
        else []
    )
    if not any(entry["incident_id"] == result["incident_id"] for entry in entries):
        entries.append(
            {
                "incident_id": result["incident_id"],
                "run_id": result["run_id"],
                "created_at": result["created_at"],
                "sha256": digest,
            }
        )
        entries.sort(key=lambda entry: entry["incident_id"])
        manifest_path.write_text(
            json.dumps({"results": entries}, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    return path


@dataclass(frozen=True)
class StoredResult:
    path: Path
    sha256: str
    data: Any
    #: Lỗi đọc (sha256 lệch manifest, JSON hỏng, run_id/incident_id lệch); None là đọc được.
    error: str | None = None


def load_result(predictions_root: Path, run_id: str, incident_id: str) -> StoredResult | None:
    """Kết quả của một incident theo manifest; None khi manifest không liệt kê incident đó."""
    run_dir = predictions_root / run_id
    manifest_path = run_dir / MANIFEST_FILE
    path = run_dir / f"{incident_id}.json"
    entries: list[dict[str, Any]] = []
    if manifest_path.is_file():
        try:
            entries = json.loads(manifest_path.read_text(encoding="utf-8")).get("results", [])
        except (json.JSONDecodeError, AttributeError):
            return StoredResult(path, "", None, "prediction_manifest_invalid")
    entry = next((item for item in entries if item.get("incident_id") == incident_id), None)
    if entry is None:
        # File có trên đĩa mà manifest không liệt kê: có output nhưng không truy được lineage.
        if path.is_file():
            return StoredResult(
                path,
                hashlib.sha256(path.read_bytes()).hexdigest(),
                None,
                "prediction_not_in_manifest",
            )
        return None
    if not path.is_file():
        return StoredResult(path, "", None, "prediction_file_missing")
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != entry.get("sha256"):
        return StoredResult(path, digest, None, "prediction_sha256_mismatch")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return StoredResult(path, digest, None, "prediction_json_invalid")
    if not isinstance(data, dict) or data.get("run_id") != run_id:
        return StoredResult(path, digest, data, "prediction_run_id_mismatch")
    if data.get("incident_id") != incident_id:
        return StoredResult(path, digest, data, "prediction_incident_id_mismatch")
    return StoredResult(path, digest, data)
