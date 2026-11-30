"""Graph config có version (analysis-anomaly-rca-blueprint-v1 mục 17.5): `configs/graph-v1.json`."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..telemetry.identity import RUNTIMES

TRAINING_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_GRAPH_CONFIG = TRAINING_ROOT / "configs" / "graph-v1.json"
DEFAULT_OWNER_MAP = TRAINING_ROOT / "configs" / "owner-map-v1.json"

SYNC = "sync"
ASYNC = "async"
DEPENDENCY = "dependency"
AUTH = "auth"
SHARED_RESOURCE = "shared-resource"
EDGE_TYPES = (SYNC, ASYNC, DEPENDENCY, AUTH, SHARED_RESOURCE)
#: Loại cạnh dựng từ telemetry; `shared-resource` chỉ có trong topology thiết kế.
OBSERVABLE_TYPES = (SYNC, ASYNC, DEPENDENCY, AUTH)
COUNT_SOURCES = ("metric", "trace")


@dataclass(frozen=True)
class CatalogueEdge:
    id: str
    source: str
    target: str
    type: str
    #: Chỉ cạnh auth: identity cụ thể (`<caller>-identity-token` hoặc `-jwks`).
    identity: str | None = None
    #: Cách quan sát đặc biệt (`gateway_root_server` cho `e01` client → gateway).
    observed_by: str | None = None


@dataclass(frozen=True)
class Command:
    name: str
    producers: tuple[str, ...]
    consumer: str


@dataclass(frozen=True)
class DesignEdge:
    """Cạnh chỉ có trong topology thiết kế (`shared-resource`, bàn giao qua DB)."""

    source: str
    target: str
    resources: tuple[str, ...]


@dataclass(frozen=True)
class GraphConfig:
    version: str
    sha256: str
    path: str
    count_source: dict[str, str]
    allowed_self_loops: frozenset[tuple[str, str, str]]
    commands: dict[str, Command]
    catalogue_edges: tuple[CatalogueEdge, ...]
    design_edges: tuple[DesignEdge, ...]
    owner_map_path: str
    metric_polling_filter: str
    #: Identity hạ tầng → service vào hợp lệ (workflow catalogue v2 mục 7).
    workflow_entries: dict[str, tuple[str, ...]]

    def catalogue_ids(self, source: str, target: str, edge_type: str) -> list[str]:
        return sorted(
            {
                edge.id
                for edge in self.catalogue_edges
                if (edge.source, edge.target, edge.type) == (source, target, edge_type)
            }
        )

    def queue_owner(self, queue: str | None) -> str | None:
        """Worker sở hữu queue: tiền tố trước `--` (http-and-event-contracts-v2 mục 6.1)."""
        if not queue or "--" not in queue:
            return None
        return queue.split("--", 1)[0]


def _design_edges(data: dict[str, Any]) -> tuple[DesignEdge, ...]:
    pairs: dict[tuple[str, str], set[str]] = {}
    for resource, entry in data.get("shared_resources", {}).items():
        members = entry["members"]
        for source in members:
            for target in members:
                if source != target:
                    pairs.setdefault((source, target), set()).add(resource)
    for entry in data.get("handoff_edges", []):
        pairs.setdefault((entry["source"], entry["target"]), set()).add(entry["resource"])
    return tuple(
        DesignEdge(source=source, target=target, resources=tuple(sorted(resources)))
        for (source, target), resources in sorted(pairs.items())
    )


def load_graph_config(path: Path = DEFAULT_GRAPH_CONFIG) -> GraphConfig:
    raw = path.read_bytes()
    data: dict[str, Any] = json.loads(raw)
    if list(data["edge_types"]) != list(EDGE_TYPES):
        raise ValueError(f"{path}: edge_types phải là {list(EDGE_TYPES)}")
    count_source = dict(data["count_source"])
    if set(count_source) != set(OBSERVABLE_TYPES) or not set(count_source.values()) <= set(
        COUNT_SOURCES
    ):
        raise ValueError(f"{path}: count_source phải khai báo {OBSERVABLE_TYPES} bằng metric|trace")
    commands = {
        name: Command(name=name, producers=tuple(entry["producers"]), consumer=entry["consumer"])
        for name, entry in data["commands"].items()
    }
    edges = tuple(CatalogueEdge(**entry) for entry in data["catalogue_edges"])
    for edge in edges:
        if edge.type not in EDGE_TYPES:
            raise ValueError(f"{path}: {edge.id} có loại cạnh lạ {edge.type}")
        if edge.source not in RUNTIMES and edge.observed_by is None:
            raise ValueError(f"{path}: {edge.id} có nguồn {edge.source} ngoài service catalogue")
    return GraphConfig(
        version=data["graph_config_version"],
        sha256=hashlib.sha256(raw).hexdigest(),
        path=str(path),
        count_source=count_source,
        allowed_self_loops=frozenset(tuple(item) for item in data["allowed_self_loops"]),
        commands=commands,
        catalogue_edges=edges,
        design_edges=_design_edges(data),
        owner_map_path=data["owner_map"],
        metric_polling_filter=data["metric_polling_filter"],
        workflow_entries={
            identity: tuple(entry["entry_services"])
            for identity, entry in data["workflow_entries"].items()
        },
    )
