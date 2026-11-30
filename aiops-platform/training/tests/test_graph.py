"""Dynamic dependency graph v2, bảng quy về chủ sở hữu và graph validation (task-01 tuần 17).

Graph dựng thật từ `spans.parquet`/`metrics.parquet` ghi bằng schema export thật (`SPAN_SCHEMA`,
`METRIC_SCHEMA`) với trace dựng tay; config là `configs/graph-v1.json`, `owner-map-v1.json`.
"""

from __future__ import annotations

import ast
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from aiops_training.cli import main
from aiops_training.graph.build import GraphError, build_graph, write_graph
from aiops_training.graph.config import DEFAULT_GRAPH_CONFIG, DEFAULT_OWNER_MAP, load_graph_config
from aiops_training.graph.ownership import AUTH, HTTP, INFRASTRUCTURE, load_owner_map
from aiops_training.graph.validate import validate_graph
from aiops_training.telemetry.identity import CANDIDATE_SET, RUNTIMES
from aiops_training.telemetry.schema import METRIC_SCHEMA, SPAN_SCHEMA, to_table

T0 = datetime(2026, 11, 30, 9, 0, tzinfo=UTC)
RUN_S = 600
CODE = {"commit": "test", "dirty": False}


@pytest.fixture(scope="module")
def config():
    return load_graph_config(DEFAULT_GRAPH_CONFIG)


@pytest.fixture(scope="module")
def owner_map():
    return load_owner_map(DEFAULT_OWNER_MAP)


class Trace:
    """Dựng một trace: mỗi span có id tự sinh, cha theo tham số."""

    counter = 0

    def __init__(self, root_name: str = "GET /api/v1/courses", at: float = 60.0) -> None:
        Trace.counter += 1
        self.trace_id = f"{Trace.counter:032x}"
        self.root_name = root_name
        self.at = at
        self.rows: list[dict] = []

    def span(
        self,
        service: str,
        kind: str,
        parent: dict | None = None,
        *,
        identity: str | None = None,
        status: str = "ok",
        command: str | None = None,
        queue: str | None = None,
        route: str | None = None,
        end_offset: float = 0.5,
    ) -> dict:
        Trace.counter += 1
        start = T0 + timedelta(seconds=self.at)
        row = {
            "run_id": "run-graph",
            "trace_id": self.trace_id,
            "span_id": f"{Trace.counter:016x}",
            "parent_span_id": parent["span_id"] if parent else None,
            "service_name": service,
            "span_kind": kind,
            "span_name": f"{service} {kind}",
            "start_time": start,
            "end_time": start + timedelta(seconds=end_offset),
            "duration_ms": end_offset * 1000,
            "status": status,
            "dependency_identity": identity,
            "command_name": command,
            "queue": queue,
            "http_route": route,
            "trace_root_name": self.root_name,
            "schema_version": "telemetry.v2",
            "quality_flags": [],
        }
        self.rows.append(row)
        return row

    def call(self, caller: dict, callee: str, status: str = "ok", end_offset: float = 0.5) -> dict:
        """CLIENT `<caller>-<callee>` của span `caller` và SERVER con ở `callee`."""
        client = self.span(
            caller["service_name"],
            "client",
            caller,
            identity=f"{caller['service_name']}-{callee}",
            status=status,
            end_offset=end_offset,
        )
        return self.span(callee, "server", client, status=status, end_offset=end_offset)

    def command(
        self, writer: dict | None, relay: str, name: str, consumer: str, queue: str
    ) -> dict:
        # Như dữ liệu thật: relay outbox trong notification-worker phát identity của notification.
        relay_identity = "notification" if relay == "notification-worker" else relay
        producer = self.span(
            relay,
            "producer",
            writer,
            identity=f"{relay_identity}-rabbitmq",
            command=name,
            queue="lms.commands",
        )
        return self.span(
            consumer, "consumer", producer, identity=f"{consumer}-rabbitmq", queue=queue
        )


def _metric_rows(series: list[tuple[str, str, str, list[float]]]) -> list[dict]:
    """`(service, identity, operation, values)`: counter tích lũy, mỗi 5 s một mẫu từ T0."""
    rows = []
    for service, identity, operation, values in series:
        for step, value in enumerate(values):
            rows.append(
                {
                    "run_id": "run-graph",
                    "timestamp": T0 + timedelta(seconds=5 * step),
                    "metric_name": "lms_dependency_request_count_total",
                    "metric_kind": "counter",
                    "service_name": service,
                    "service_instance_id": f"{service}-1",
                    "dependency_identity": identity,
                    "operation_name": operation,
                    "status": "ok",
                    "value": value,
                    "schema_version": "telemetry.v2",
                    "quality_flags": [],
                }
            )
    return rows


def _write_artifact(directory: Path, traces: list[Trace], metrics: list[dict]) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    rows = [row for trace in traces for row in trace.rows]
    pq.write_table(to_table(rows, SPAN_SCHEMA), directory / "spans.parquet")
    pq.write_table(to_table(metrics, METRIC_SCHEMA), directory / "metrics.parquet")
    manifest = {
        "run_id": "run-graph",
        "time_start": T0.isoformat().replace("+00:00", "Z"),
        "time_end": (T0 + timedelta(seconds=RUN_S)).isoformat().replace("+00:00", "Z"),
        "modality_availability": {"traces": "available"},
        "stats": {"traces": {"selected": len(traces), "dropped_by_budget": 0}},
    }
    (directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return directory


def _healthy_traces() -> list[Trace]:
    """Vòng `course → ai → course`, self-loop `notification-worker`, dependency, auth."""
    traces = []
    # gateway → course → ai (HTTP); ai ghi job, relay `ai` phát ai.job.run → ai-worker → course.
    job = Trace("POST /api/v1/courses/lessons/ai-jobs")
    gateway = job.span("gateway", "server")
    course = job.call(gateway, "course")
    job.span("course", "client", course, identity="course-postgres")
    ai = job.call(course, "ai")
    worker = job.command(ai, "ai", "ai.job.run", "ai-worker", "ai-worker--run-ai-job-v1")
    job.span("ai-worker", "client", worker, identity="ai-llm-provider")
    job.call(worker, "course")
    job.span("ai-worker", "client", worker, identity="ai-worker-identity-token")
    traces.append(job)
    # media phát ai.document.extract (command có hai producer: ai, media).
    extract = Trace("POST /api/v1/media/upload-complete", at=90.0)
    media = extract.call(extract.span("gateway", "server"), "media")
    extract.command(
        media, "media", "ai.document.extract", "ai-worker", "ai-worker--extract-ai-document-v1"
    )
    traces.append(extract)
    # notification: snapshot (relay notification-worker), dispatch tự enqueue lại do relay
    # `notification` phát (span PRODUCER thuộc relay, owner của command là notification-worker).
    batch = Trace("POST /api/v1/notifications/batches", at=120.0)
    notification = batch.call(batch.span("gateway", "server"), "notification")
    snapshot = batch.command(
        notification,
        "notification-worker",
        "notification.batch.snapshot",
        "notification-worker",
        "notification-worker--snapshot-notification-batch-v1",
    )
    batch.call(snapshot, "identity")
    dispatch = batch.command(
        snapshot,
        "notification",
        "notification.batch.dispatch",
        "notification-worker",
        "notification-worker--dispatch-notification-batch-v1",
    )
    batch.span("notification-worker", "client", dispatch, identity="notification-smtp")
    batch.command(
        dispatch,
        "notification-worker",
        "notification.batch.dispatch",
        "notification-worker",
        "notification-worker--dispatch-notification-batch-v1",
    )
    traces.append(batch)
    return traces


def _healthy_metrics() -> list[dict]:
    steps = RUN_S // 5 + 1
    return _metric_rows(
        [
            # gateway → course 30 lời gọi, gateway → identity 10 (xong trước giây 600): 0,75 / 0,25.
            ("gateway", "gateway-course", "GET", [float(min(i // 3, 30)) for i in range(steps)]),
            ("gateway", "gateway-identity", "POST", [float(min(i // 9, 10)) for i in range(steps)]),
            # JWKS của scheduler chỉ có trong metric: cạnh auth quan sát bằng metric.
            ("scheduler", "scheduler-identity-jwks", "GET jwks", [0.0] * 50 + [1.0] * 71),
            # Thăm dò của scheduler-worker và probe MinIO: bị bỏ khỏi đếm.
            (
                "scheduler-worker",
                "scheduler-postgres",
                "run.claim-next",
                [float(i) for i in range(121)],
            ),
            ("media", "media-minio", "ping", [float(i) for i in range(121)]),
        ]
    )


@pytest.fixture
def healthy(tmp_path):
    return _write_artifact(tmp_path / "healthy", _healthy_traces(), _healthy_metrics())


def _edges(graph: dict) -> dict[tuple[str, str, str], dict]:
    return {(edge["source"], edge["target"], edge["type"]): edge for edge in graph["edges"]}


# --- Bảng quy về chủ sở hữu (blueprint mục 11.3) ---------------------------------------------


@pytest.mark.parametrize(
    ("identity", "caller", "kind", "candidate"),
    [
        ("course-postgres", "course", INFRASTRUCTURE, "course"),
        ("scheduler-postgres", "scheduler-worker", INFRASTRUCTURE, "scheduler"),
        ("media-postgres", "media-worker", INFRASTRUCTURE, "media"),
        ("course-rabbitmq", "course", INFRASTRUCTURE, "course"),
        ("media-worker-rabbitmq", "media-worker", INFRASTRUCTURE, "media-worker"),
        ("media-minio", "media-worker", INFRASTRUCTURE, "media"),
        ("notification-smtp", "notification-worker", INFRASTRUCTURE, "notification-worker"),
        ("ai-llm-provider", "ai-worker", INFRASTRUCTURE, "ai"),
        ("gateway-course", "gateway", HTTP, "course"),
        ("ai-worker-course", "ai-worker", HTTP, "course"),
        ("notification-worker-identity", "notification-worker", HTTP, "identity"),
        ("scheduler-worker-media", "scheduler-worker", HTTP, "media"),
        ("gateway-identity-token", "gateway", AUTH, "identity"),
        ("notification-worker-identity-token", "notification-worker", AUTH, "identity"),
        ("media-identity-jwks", "media", AUTH, "identity"),
    ],
)
def test_owner_map_resolves_every_identity_kind(owner_map, identity, caller, kind, candidate):
    resolution = owner_map.resolve(identity, caller)
    assert (resolution.kind, resolution.candidate) == (kind, candidate)
    assert owner_map.candidate(identity, caller) == candidate


def test_owner_map_alias_unknown_and_non_candidate(owner_map):
    # Relay outbox trong notification-worker ghi identity của notification (mục 8.5).
    relay = owner_map.resolve("notification-rabbitmq", "notification-worker")
    assert (relay.identity, relay.candidate) == (
        "notification-worker-rabbitmq",
        "notification-worker",
    )
    assert owner_map.resolve("notification-rabbitmq", "notification").candidate == "notification"
    assert owner_map.resolve("redis-cache") is None
    assert owner_map.resolve("course-unknown") is None
    # `<x>-gateway` không có trong testbed; nếu có thì bên nhận không phải candidate.
    assert owner_map.resolve("course-gateway").candidate is None


def test_owner_map_covers_catalogue_identities(owner_map):
    """Mọi dependency identity canonical của catalogue v2 mục 2.2 quy về một candidate."""
    identities = [
        *(
            f"{s}-postgres"
            for s in ("identity", "course", "media", "notification", "scheduler", "ai")
        ),
        "media-minio",
        "notification-smtp",
        "ai-llm-provider",
        *(
            f"{s}-rabbitmq"
            for s in (
                "course",
                "media",
                "media-worker",
                "notification",
                "notification-worker",
                "ai",
                "ai-worker",
            )
        ),
    ]
    assert len(identities) == 16
    for identity in identities:
        assert owner_map.candidate(identity) in CANDIDATE_SET, identity


# --- Dựng graph ------------------------------------------------------------------------------


def test_graph_keeps_cycle_and_valid_self_loop(healthy, config, owner_map):
    graph = build_graph(healthy, config, owner_map, code=CODE)
    edges = _edges(graph)
    # Vòng course → ai → course: e11 (HTTP), e29 (command), e27 (HTTP ngược của ai-worker).
    assert edges[("course", "ai", "sync")]["catalogue_edges"] == ["e11"]
    assert edges[("ai", "ai-worker", "async")]["catalogue_edges"] == ["e29"]
    assert edges[("ai-worker", "course", "sync")]["catalogue_edges"] == ["e27"]
    loop = edges[("notification-worker", "notification-worker", "async")]
    assert loop["catalogue_edges"] == ["e19"]
    # Hai command dispatch: một do relay `notification`, một do relay `notification-worker`.
    assert loop["commands"] == {"notification.batch.dispatch": 2}
    assert edges[("ai-worker", "course", "sync")]["server_matched"] == 1
    report = validate_graph(graph, config)
    assert report["errors"] == []
    assert report["findings"]["invalid_self_loops"] == []
    assert len(report["connectivity"]["components"]) == 1
    # Relay outbox trong notification-worker phát identity `notification-rabbitmq`: quy về
    # `notification-worker-rabbitmq` (e24) theo alias của owner-map, không thành cạnh lạ.
    relay = edges[("notification-worker", "notification-worker-rabbitmq", "dependency")]
    assert relay["catalogue_edges"] == ["e24"]
    # 2 PRODUCER do relay notification-worker phát + 3 CONSUMER của notification-worker.
    assert relay["evidence_by_identity"]["notification-worker-rabbitmq"]["trace_calls"] == 5
    assert report["findings"]["out_of_catalogue"] == []


def test_async_owner_follows_command_catalogue_not_relay(healthy, config, owner_map):
    graph = build_graph(healthy, config, owner_map, code=CODE)
    edges = _edges(graph)
    # Snapshot do relay notification-worker phát nhưng owner là notification (e18).
    assert edges[("notification", "notification-worker", "async")]["commands"] == {
        "notification.batch.snapshot": 1
    }
    # Bên phát của mọi cạnh async là owner trong command catalogue, không phải relay.
    assert {key for key in edges if key[2] == "async"} == {
        ("ai", "ai-worker", "async"),
        ("media", "ai-worker", "async"),
        ("notification", "notification-worker", "async"),
        ("notification-worker", "notification-worker", "async"),
    }
    # Command hai producer: lấy service ghi outbox (media).
    assert edges[("media", "ai-worker", "async")]["commands"] == {"ai.document.extract": 1}
    relays = {
        (row["command"], row["relay"], row["owner"])
        for row in graph["diagnostics"]["relay_not_owner"]
    }
    assert relays == {
        ("notification.batch.snapshot", "notification-worker", "notification"),
        ("notification.batch.dispatch", "notification", "notification-worker"),
    }
    assert graph["diagnostics"]["owner_mismatch"] == []


def test_edge_types_weights_and_design_edges(healthy, config, owner_map):
    graph = build_graph(healthy, config, owner_map, code=CODE)
    edges = _edges(graph)
    assert graph["observed_edge_types"] == ["sync", "async", "dependency", "auth"]
    course = edges[("gateway", "course", "sync")]
    identity = edges[("gateway", "identity", "sync")]
    assert (course["metric_calls"], identity["metric_calls"]) == (30.0, 10.0)
    # gateway → media, gateway → notification không có series metric: lùi về đếm trace (1 lời gọi),
    # ghi ở `count_source`, và
    # chuẩn hóa trong nhóm trace riêng, không chia chung với số đếm metric.
    assert (course["count_source"], course["normalized_call_count"]) == ("metric", 0.75)
    assert identity["normalized_call_count"] == 0.25
    fallback = edges[("gateway", "media", "sync")]
    assert (fallback["count_source"], fallback["call_count"]) == ("trace", 1.0)
    assert fallback["normalized_call_count"] == 0.5
    assert edges[("gateway", "notification", "sync")]["normalized_call_count"] == 0.5
    # Async đếm theo trace, chuẩn hóa trong cùng nguồn và loại cạnh.
    assert edges[("ai", "ai-worker", "async")]["count_source"] == "trace"
    assert edges[("ai", "ai-worker", "async")]["normalized_call_count"] == 1.0
    # Dependency tới hạ tầng: node hạ tầng, không phải candidate.
    smtp = edges[("notification-worker", "notification-smtp", "dependency")]
    assert smtp["catalogue_edges"] == ["e20"]
    nodes = {node["id"]: node for node in graph["nodes"]}
    assert nodes["notification-smtp"] == {
        "id": "notification-smtp",
        "kind": "infrastructure",
        "candidate": False,
        "owner": "notification-worker",
    }
    assert {node["id"] for node in graph["nodes"] if node["candidate"]} <= set(CANDIDATE_SET)
    assert all(node["kind"] == "service" for node in graph["nodes"] if node["candidate"])
    assert not nodes["gateway"]["candidate"]
    # Auth: cạnh thiết kế luôn có; JWKS của scheduler chỉ quan sát qua metric.
    jwks = edges[("scheduler", "identity", "auth")]
    assert (jwks["observed"], jwks["count_source"], jwks["trace_calls"]) == (True, "metric", 0)
    media_auth = edges[("media", "identity", "auth")]
    assert (media_auth["observed"], media_auth["design"], media_auth["normalized_call_count"]) == (
        False,
        True,
        None,
    )
    assert not course["design"]
    # shared-resource và bàn giao scheduler → scheduler-worker chỉ từ thiết kế, không trọng số.
    handoff = edges[("scheduler", "scheduler-worker", "shared-resource")]
    assert handoff["design_only"] and handoff["resources"] == ["postgres-instance", "scheduler_db"]
    assert all(
        edge["normalized_call_count"] is None for edge in graph["edges"] if edge["design_only"]
    )
    # Thăm dò scheduler-worker và probe MinIO không thành cạnh.
    assert ("scheduler-worker", "scheduler-postgres", "dependency") not in edges
    assert ("media", "media-minio", "dependency") not in edges
    noise = graph["diagnostics"]["noise"]
    assert (noise["metric_polling_calls_dropped"], noise["metric_probe_calls_dropped"]) == (
        119.0,
        119.0,
    )


def test_window_counts_only_spans_ending_inside(healthy, config, owner_map):
    # Chỉ trace notification (t = 120 s) nằm trong [100, 200).
    graph = build_graph(
        healthy,
        config,
        owner_map,
        start=T0 + timedelta(seconds=100),
        end=T0 + timedelta(seconds=200),
        code=CODE,
    )
    edges = _edges(graph)
    assert ("course", "ai", "sync") not in edges
    assert edges[("notification", "notification-worker", "async")]["trace_calls"] == 1
    assert graph["window"]["seconds"] == 100.0 and not graph["window"]["whole_run"]
    # Metric gateway → course tăng 1 mỗi 15 s: mẫu 19 (giá trị 6) → mẫu 39 (13) = 7 lời gọi.
    assert edges[("gateway", "course", "sync")]["metric_calls"] == 7.0
    with pytest.raises(GraphError):
        build_graph(healthy, config, owner_map, start=T0 + timedelta(seconds=200), end=T0)


def test_graph_sha256_is_stable_and_artifact_immutable(healthy, tmp_path, config, owner_map):
    first = build_graph(healthy, config, owner_map, code=CODE)
    second = build_graph(healthy, config, owner_map, code={"commit": "other", "dirty": True})
    assert first["sha256"] == second["sha256"]
    assert first["graph_ref"].endswith(f"@sha256:{first['sha256']}")
    assert first["graph_config_sha256"] == config.sha256
    out = tmp_path / "graph.json"
    write_graph(first, out)
    write_graph(second, out)  # cùng nội dung: giữ file cũ
    changed = build_graph(healthy, config, owner_map, end=T0 + timedelta(seconds=300), code=CODE)
    with pytest.raises(GraphError):
        write_graph(changed, out)


# --- Graph validation ------------------------------------------------------------------------


def _broken_traces() -> list[Trace]:
    traces = []
    trace = Trace()
    gateway = trace.span("gateway", "server")
    course = trace.call(gateway, "course")
    trace.call(course, "course")  # self-loop sai
    media = trace.call(gateway, "media")
    trace.call(media, "course")  # đảo chiều của e10 course → media
    notification = trace.call(gateway, "notification")
    trace.call(notification, "ai")  # ngoài catalogue
    # Dispatch do notification ghi outbox: owner của command là notification-worker → quy sai.
    trace.command(
        notification,
        "notification",
        "notification.batch.dispatch",
        "notification-worker",
        "notification-worker--dispatch-notification-batch-v1",
    )
    # CONSUMER mồ côi và PRODUCER không có CONSUMER.
    trace.span(
        "media-worker",
        "consumer",
        None,
        identity="media-worker-rabbitmq",
        queue="media-worker--x-v1",
    )
    trace.span(
        "course",
        "producer",
        course,
        identity="course-rabbitmq",
        command="media.markdown-usage.synchronize",
        queue="lms.commands",
    )
    traces.append(trace)
    # Trace nhiễu `/ready`: cạnh của nó bị bỏ và ghi lại.
    ready = Trace("GET /ready", at=30.0)
    ready.span("media", "client", ready.span("media", "server"), identity="media-minio")
    traces.append(ready)
    return traces


def test_validation_reports_structural_errors(tmp_path, config, owner_map):
    artifact = _write_artifact(tmp_path / "broken", _broken_traces(), [])
    report = validate_graph(build_graph(artifact, config, owner_map, code=CODE), config)
    findings = report["findings"]
    assert report["status"] == "fail"
    assert {(e["source"], e["target"]) for e in findings["invalid_self_loops"]} == {
        ("course", "course")
    }
    assert {(e["source"], e["target"]) for e in findings["reversed_edges"]} == {("media", "course")}
    assert {(e["source"], e["target"]) for e in findings["out_of_catalogue"]} == {
        ("notification", "ai")
    }
    assert findings["owner_mismatch"] == [
        {
            "command": "notification.batch.dispatch",
            "writer": "notification",
            "owner": "notification-worker",
            "count": 1,
        }
    ]
    assert findings["unpaired_consumers"][0]["consumer"] == "media-worker"
    assert findings["unpaired_producers"][0]["command"] == "media.markdown-usage.synchronize"
    assert set(report["errors"]) == {"invalid_self_loops", "reversed_edges", "owner_mismatch"}
    assert {"out_of_catalogue", "unpaired_consumers", "unpaired_producers"} <= set(
        report["warnings"]
    )
    assert report["noise"]["spans_dropped"] == 2
    assert report["noise"]["edges_from_noise"] == [
        {"source": "media", "target": "media-minio", "type": "dependency"}
    ]


def test_validation_coverage_sampling_loss_and_disconnected(healthy, tmp_path, config, owner_map):
    report = validate_graph(build_graph(healthy, config, owner_map, code=CODE), config)
    coverage = {
        (row["id"], row["source"], row["identity"] or row["target"]): row
        for row in report["coverage"]
    }
    assert len(report["coverage"]) == len(config.catalogue_edges)
    assert coverage[("e11", "course", "ai")]["status"] == "trace"
    assert coverage[("e25", "scheduler", "scheduler-identity-jwks")]["status"] == "metric_only"
    assert coverage[("e12", "media", "identity")]["status"] == "missing"
    assert coverage[("e01", "client", "gateway")]["trace_calls"] == 3
    summary = report["coverage_summary"]
    assert summary["trace"] + summary["metric_only"] + summary["missing"] == summary["units"]
    # Metric có, trace không: cạnh mất do trace (gateway → identity chỉ có metric).
    lost = {(e["source"], e["target"], e["type"]) for e in report["findings"]["sampling_loss"]}
    assert ("gateway", "identity", "sync") in lost and "sampling_loss" in report["warnings"]
    # Graph rời: hai trace không chung service nào.
    lonely = Trace()
    lonely.call(lonely.span("scheduler-worker", "server"), "media")
    other = Trace()
    other.call(other.span("notification", "server"), "ai")
    split = _write_artifact(tmp_path / "split", [lonely, other], [])
    split_report = validate_graph(build_graph(split, config, owner_map, code=CODE), config)
    assert len(split_report["connectivity"]["components"]) == 2
    assert "disconnected" in split_report["warnings"]


# --- CLI và ranh giới leakage ----------------------------------------------------------------


def test_cli_build_and_validate(healthy, tmp_path, capsys):
    assert main(["build-graph", str(healthy)]) == 0
    built = json.loads(capsys.readouterr().out)
    assert Path(built["out"]) == healthy / "graph" / "graph-graph.v1-run.json"
    out = tmp_path / "validation"
    assert main(["validate-graph", str(healthy), "--out-dir", str(out)]) == 0
    capsys.readouterr()
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert summary["runs"][0]["run_id"] == "run-graph"
    assert "| e11 | course | ai | sync | T |" in (out / "coverage.md").read_text(encoding="utf-8")
    broken = _write_artifact(tmp_path / "broken", _broken_traces(), [])
    assert main(["validate-graph", str(broken), "--out-dir", str(tmp_path / "v2")]) == 1


def test_graph_never_reads_ground_truth_or_evaluation():
    root = Path(__file__).parents[1] / "src" / "aiops_training" / "graph"
    for path in sorted(root.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        imported = [
            node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
        ] + [
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        ]
        assert not any("ground_truth" in name or "evaluation" in name for name in imported), path
        assert "ground-truth.json" not in path.read_text(encoding="utf-8"), path


def test_catalogue_edges_reference_only_canonical_services(config):
    for edge in config.catalogue_edges:
        assert edge.source in RUNTIMES or edge.source == "client"
    ids = {edge.id for edge in config.catalogue_edges}
    expected = {f"e{index:02d}" for index in range(1, 30)} - {"e03", "e09"}
    assert ids == expected


# --- Các ca biên do review bổ sung -------------------------------------------------------------


def test_owner_fallbacks_and_structural_mismatches(tmp_path, config, owner_map):
    trace = Trace()
    gateway = trace.span("gateway", "server")
    ai = trace.call(gateway, "ai")
    # `ai` ghi outbox: owner ai (command hai producer).
    trace.command(ai, "ai", "ai.document.extract", "ai-worker", "ai-worker--extract-ai-document-v1")
    # Không có span cha của PRODUCER (trace bị cắt): lùi về relay `media`.
    trace.command(
        None, "media", "ai.document.extract", "ai-worker", "ai-worker--extract-ai-document-v1"
    )
    # Relay và writer đều không thuộc producer: không quy được owner.
    trace.command(
        gateway,
        "media-worker",
        "ai.document.extract",
        "ai-worker",
        "ai-worker--extract-ai-document-v1",
    )
    # Command lạ và consumer sai queue/catalogue.
    trace.command(ai, "ai", "ai.unknown.command", "ai-worker", "ai-worker--x-v1")
    trace.command(ai, "ai", "ai.job.run", "media-worker", "media-worker--run-ai-job-v1")
    # SERVER con không thuộc callee; span CLIENT mang identity của bên gọi khác.
    client = trace.span("gateway", "client", gateway, identity="gateway-course")
    trace.span("media", "server", client)
    trace.span("course", "client", ai, identity="gateway-media")
    artifact = _write_artifact(tmp_path / "edge", [trace], [])
    graph = build_graph(artifact, config, owner_map, code=CODE)
    edges = _edges(graph)
    assert edges[("ai", "ai-worker", "async")]["commands"] == {"ai.document.extract": 1}
    assert edges[("media", "ai-worker", "async")]["commands"] == {"ai.document.extract": 1}
    diagnostics = graph["diagnostics"]
    assert diagnostics["owner_unresolved"] == [
        {"command": "ai.document.extract", "writer": "gateway", "relay": "media-worker", "count": 1}
    ]
    assert diagnostics["unknown_commands"] == [{"command": "ai.unknown.command", "count": 1}]
    assert diagnostics["consumer_mismatch"][0]["consumer"] == "media-worker"
    assert diagnostics["server_mismatch"] == [
        {"caller": "gateway", "callee": "course", "server": "media", "count": 1}
    ]
    assert diagnostics["identity_caller_mismatch"] == [
        {"service": "course", "identity": "gateway-media", "count": 1}
    ]
    report = validate_graph(graph, config)
    assert {
        "owner_unresolved",
        "unknown_commands",
        "consumer_mismatch",
        "server_mismatch",
        "identity_caller_mismatch",
    } <= set(report["errors"])


def test_error_counts_window_boundary_and_polling_errors(tmp_path, config, owner_map):
    trace = Trace(at=60.0)
    gateway = trace.span("gateway", "server")
    trace.call(gateway, "identity", status="error")
    trace.call(gateway, "identity")
    # Span kết thúc đúng mốc `end` (120 s) không thuộc cửa sổ [60, 120).
    late = Trace(at=119.0)
    late.call(late.span("gateway", "server"), "identity", end_offset=1.0)
    steps = RUN_S // 5 + 1
    metrics = _metric_rows(
        [
            (
                "scheduler-worker",
                "scheduler-postgres",
                "run.claim-next",
                [float(i) for i in range(steps)],
            ),
        ]
    )
    # Thăm dò lỗi (DB của scheduler hỏng) vẫn là bằng chứng, không bị lọc.
    for row in _metric_rows(
        [
            (
                "scheduler-worker",
                "scheduler-postgres",
                "run.claim-next",
                [float(i) for i in range(steps)],
            )
        ]
    ):
        metrics.append({**row, "status": "error"})
    artifact = _write_artifact(tmp_path / "errors", [trace, late], metrics)
    graph = build_graph(
        artifact,
        config,
        owner_map,
        start=T0 + timedelta(seconds=60),
        end=T0 + timedelta(seconds=120),
        code=CODE,
    )
    edges = _edges(graph)
    sync = edges[("gateway", "identity", "sync")]
    assert (sync["trace_calls"], sync["trace_errors"]) == (2, 1)
    polling = edges[("scheduler-worker", "scheduler-postgres", "dependency")]
    assert (polling["metric_calls"], polling["metric_errors"]) == (12.0, 12.0)
    assert graph["diagnostics"]["noise"]["metric_polling_calls_dropped"] == 12.0
    # Cửa sổ ngắn: không kết luận mất do sampling (metric trễ so với span).
    report = validate_graph(graph, config)
    assert report["sampling_loss_checked"] is False and report["findings"]["sampling_loss"] == []


def test_dependency_outside_workflow_and_auth_coverage_split(tmp_path, config, owner_map):
    trace = Trace()
    course = trace.call(trace.span("gateway", "server"), "course")
    trace.span("course", "client", course, identity="gateway-course")  # bị bỏ qua: bên gọi lệch
    media = trace.call(course, "media")
    trace.span("media", "client", media, identity="media-minio")  # W2 qua course: ngoài W4/W7
    smtp = Trace()
    notification = smtp.call(smtp.span("gateway", "server"), "notification")
    worker = smtp.command(
        notification,
        "notification",
        "notification.single.dispatch",
        "notification-worker",
        "notification-worker--dispatch-single-notification-v1",
    )
    smtp.span("notification-worker", "client", worker, identity="notification-smtp")
    artifact = _write_artifact(tmp_path / "workflow", [trace, smtp], [])
    report = validate_graph(build_graph(artifact, config, owner_map, code=CODE), config)
    outside = report["findings"]["dependency_outside_workflow"]
    assert [(row["source"], row["target"], row["unexpected"]) for row in outside] == [
        ("media", "media-minio", {"course": 1})
    ]
    assert report["dependency_entry_services"]["notification-worker->notification-smtp"] == {
        "notification": 1
    }
    assert "dependency_outside_workflow" in report["warnings"]
    auth_units = sum(1 for edge in config.catalogue_edges if edge.type == "auth")
    assert report["auth_summary"]["units"] == auth_units == 12
    assert report["coverage_summary"]["units"] == len(config.catalogue_edges) - auth_units


def test_diagnostics_sort_handles_missing_attributes(tmp_path, config, owner_map):
    trace = Trace()
    trace.span("media-worker", "consumer", None, identity="media-worker-rabbitmq", queue=None)
    trace.span("media-worker", "consumer", None, identity="media-worker-rabbitmq", queue="q--x-v1")
    artifact = _write_artifact(tmp_path / "none", [trace], [])
    graph = build_graph(artifact, config, owner_map, code=CODE)
    queues = [row["queue"] for row in graph["diagnostics"]["unpaired_consumers"]]
    assert queues == [None, "q--x-v1"]


def test_cli_reports_graph_error_and_millisecond_names(healthy, tmp_path, capsys):
    assert main(["build-graph", str(tmp_path / "missing")]) == 2
    assert "Lỗi:" in capsys.readouterr().err
    start = (T0 + timedelta(seconds=100, milliseconds=250)).isoformat()
    end = (T0 + timedelta(seconds=200)).isoformat()
    assert main(["build-graph", str(healthy), "--start", start, "--end", end]) == 0
    out = Path(json.loads(capsys.readouterr().out)["out"])
    assert out.name == "graph-graph.v1-20261130T090140250Z-20261130T090320000Z.json"
