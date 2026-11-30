"""Bảng quy `dependency_identity` về candidate (analysis-anomaly-rca-blueprint-v1 mục 11.3).

Bảng tra tĩnh, dùng chung cho graph và mọi baseline RCA (task-03 đến task-06 tuần 17). Sáu loại
identity của blueprint:

| Identity | Candidate |
| --- | --- |
| `<service>-postgres`, `<service>-rabbitmq` | `<service>` (kể cả khi worker cùng owner dùng) |
| `media-minio` | `media` |
| `notification-smtp` | `notification-worker` |
| `ai-llm-provider` | `ai` |
| `<caller>-<callee>` (HTTP) | `<callee>` |
| `<caller>-identity-token`, `<caller>-identity-jwks` | `identity` |

Hạ tầng liệt kê tường minh trong `configs/owner-map-v1.json` (không suy từ tên) nên identity lạ
trả `None` thay vì đoán.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..telemetry.identity import CANDIDATE_SET, RUNTIMES

INFRASTRUCTURE = "infrastructure"
HTTP = "http"
AUTH = "auth"


@dataclass(frozen=True)
class Resolution:
    """Kết quả tra một identity.

    `candidate` là service trong `service-candidates.v1`; `None` khi bên nhận không phải candidate
    (ví dụ `gateway`). `caller` là bên gọi đọc từ tên identity (HTTP, auth), `None` với hạ tầng.
    """

    identity: str
    kind: str
    candidate: str | None
    caller: str | None = None
    callee: str | None = None
    component: str | None = None
    auth_kind: str | None = None


@dataclass(frozen=True)
class OwnerMap:
    version: str
    sha256: str
    infrastructure: dict[str, dict[str, str]]
    auth_suffixes: dict[str, str]
    auth_candidate: str
    caller_aliases: dict[tuple[str, str], str]

    def canonical(self, identity: str | None, caller: str | None = None) -> str | None:
        """Identity đã sửa lệch đã biết theo bên phát (relay outbox của notification-worker)."""
        if identity is None or caller is None:
            return identity
        return self.caller_aliases.get((caller, identity), identity)

    def resolve(self, identity: str | None, caller: str | None = None) -> Resolution | None:
        identity = self.canonical(identity, caller)
        if not identity:
            return None
        infra = self.infrastructure.get(identity)
        if infra is not None:
            return Resolution(
                identity=identity,
                kind=INFRASTRUCTURE,
                candidate=infra["candidate"],
                component=infra["component"],
            )
        for suffix, auth_kind in self.auth_suffixes.items():
            if identity.endswith(suffix) and identity[: -len(suffix)] in RUNTIMES:
                return Resolution(
                    identity=identity,
                    kind=AUTH,
                    candidate=self.auth_candidate,
                    caller=identity[: -len(suffix)],
                    callee=self.auth_candidate,
                    auth_kind=auth_kind,
                )
        splits = [
            (identity[:index], identity[index + 1 :])
            for index, char in enumerate(identity)
            if char == "-" and identity[:index] in RUNTIMES and identity[index + 1 :] in RUNTIMES
        ]
        if len(splits) == 1:
            caller_name, callee = splits[0]
            return Resolution(
                identity=identity,
                kind=HTTP,
                candidate=callee if callee in CANDIDATE_SET else None,
                caller=caller_name,
                callee=callee,
            )
        return None

    def candidate(self, identity: str | None, caller: str | None = None) -> str | None:
        resolution = self.resolve(identity, caller)
        return resolution.candidate if resolution else None


def load_owner_map(path: Path) -> OwnerMap:
    raw = path.read_bytes()
    data: dict[str, Any] = json.loads(raw)
    infrastructure = data["infrastructure"]
    for identity, entry in infrastructure.items():
        if entry["candidate"] not in CANDIDATE_SET:
            raise ValueError(f"{path}: {identity} quy về {entry['candidate']} ngoài candidate set")
    auth = data["auth"]
    if auth["candidate"] not in CANDIDATE_SET:
        raise ValueError(f"{path}: candidate của cạnh auth phải thuộc candidate set")
    return OwnerMap(
        version=data["owner_map_version"],
        sha256=hashlib.sha256(raw).hexdigest(),
        infrastructure=infrastructure,
        auth_suffixes=dict(auth["suffixes"]),
        auth_candidate=auth["candidate"],
        caller_aliases={
            (alias["caller"], alias["identity"]): alias["canonical"]
            for alias in data.get("caller_aliases", [])
        },
    )
