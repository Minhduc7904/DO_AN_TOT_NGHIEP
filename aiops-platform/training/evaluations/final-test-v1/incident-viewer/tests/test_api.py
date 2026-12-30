from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from incident_viewer.app import create_app
from incident_viewer.store import Store

from .conftest import ANALYSIS, C2, C3, C3_FIRST, SAMPLE, edit_json, result_path

INCIDENT = f"/api/v1/incidents/{C3}/{ANALYSIS}/{C3_FIRST}"


@pytest.fixture
def client(client_for):
    return client_for(Store(SAMPLE))


def test_health_counts_what_the_list_shows(client):
    assert client.get("/api/v1/system/health").json() == {
        "status": "ok",
        "analyses": 5,
        "incidents": 5,
        "skipped": 0,
        "not_completed": 0,
    }
    assert len(client.get("/api/v1/incidents").json()) == 5


def test_health_reports_unreadable_analyses(client_for, root):
    (root / C2 / ANALYSIS / "summary.json").write_text("{", encoding="utf-8")
    client = client_for(Store(root))

    body = client.get("/api/v1/system/health").json()
    assert (body["status"], body["skipped"], body["analyses"]) == ("degraded", 1, 4)
    assert client.get("/api/v1/incidents").status_code == 200


def test_health_counts_unfinished_analyses(client_for, root):
    edit_json(
        root / C2 / ANALYSIS / "pipeline-manifest.json", lambda data: data.update(status="failed")
    )

    body = client_for(Store(root)).get("/api/v1/system/health").json()
    assert (body["status"], body["not_completed"], body["analyses"]) == ("ok", 1, 4)


def test_unexpected_error_still_has_a_code(tmp_path):
    class BrokenStore(Store):
        def scan(self):
            raise RuntimeError("hỏng")

    client = TestClient(
        create_app(BrokenStore(tmp_path)),
        base_url="http://127.0.0.1",
        raise_server_exceptions=False,
    )
    response = client.get("/api/v1/incidents")

    assert (response.status_code, response.json()["code"]) == (500, "internal_error")


def test_analyses_include_runs_without_incident(client):
    rows = client.get("/api/v1/analyses").json()

    quiet = [row for row in rows if not row["incident_ids"]]
    assert [(row["run_id"], row["quality_reasons"]) for row in quiet] == [
        ("test-healthy-normal-mixed-s3005-20261203t075830z", ["duplicates"])
    ]


def test_detail_has_the_documented_fields(client):
    body = client.get(INCIDENT).json()

    assert body["estimated_start_time"] == "2026-12-02T20:16:00Z"
    assert body["detected_at"] == "2026-12-02T20:17:10Z"
    assert body["resolved_at"] == "2026-12-02T20:21:25Z"
    assert body["symptom"]["signal"] == "edge.duration_p95"
    assert body["top1"]["component"] == "ai-llm-provider"
    assert body["top1"]["mechanism"] == "dependency_latency"
    assert body["top1_by_method"]["simplerca"] == "media"
    assert body["ranking"][1]["missing_modalities"] == ["logs"]
    assert body["ranking"][1]["mechanism"] is None


def test_result_is_the_file_byte_for_byte(client):
    response = client.get(INCIDENT + "/result")

    assert response.headers["content-type"] == "application/json"
    assert response.content == result_path(SAMPLE, C3, C3_FIRST).read_bytes()


def test_evidence_endpoint_filters_by_candidate(client):
    rows = client.get(INCIDENT + "/evidence", params={"service": "ai-worker"}).json()

    assert [(row["candidate"], row["stance"]) for row in rows] == [("ai-worker", "refutes")]


@pytest.mark.parametrize("suffix", ["", "/result", "/evidence"])
def test_unknown_incident_is_404_with_a_code(client, suffix):
    response = client.get(f"/api/v1/incidents/{C3}/{ANALYSIS}/inc-khong-co{suffix}")

    assert response.status_code == 404
    assert response.json()["code"] == "incident_not_found"


@pytest.mark.parametrize(
    "path",
    [
        f"/api/v1/incidents/{C3}/{ANALYSIS}/manifest/result",
        f"/api/v1/incidents/{C3}/{ANALYSIS}/%2e%2e%2f%2e%2e%2fsummary/result",
        f"/api/v1/incidents/%2e%2e/{C3}/{C3_FIRST}/result",
        "/%2e%2e/store.py",
    ],
)
def test_paths_outside_the_index_are_not_served(client, path):
    response = client.get(path)

    assert response.status_code == 404
    assert set(response.json()) == {"code", "message"}


def test_unreadable_result_is_500_with_a_code(client_for, root):
    result_path(root, C3, C3_FIRST).write_text("{", encoding="utf-8")
    response = client_for(Store(root)).get(INCIDENT)

    assert (response.status_code, response.json()["code"]) == (500, "result_unreadable")


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
@pytest.mark.parametrize("path", ["/api/v1/incidents", INCIDENT])
def test_api_is_read_only(client, method, path):
    response = client.request(method, path)

    assert (response.status_code, response.json()["code"]) == (405, "method_not_allowed")


def test_openapi_lists_only_get_and_needs_no_cdn(client):
    paths = client.get("/openapi.json").json()["paths"]

    assert len(paths) == 8
    assert {method for operations in paths.values() for method in operations} == {"get"}
    assert client.get("/docs").status_code == 404
    assert client.get("/redoc").status_code == 404


def test_foreign_host_name_is_refused(client):
    response = client.get("/api/v1/incidents", headers={"host": "evil.example"})

    assert response.status_code == 400


def test_security_headers_are_set_on_errors_too(client):
    for path in ("/api/v1/incidents", "/api/v1/khong-co"):
        policy = client.get(path).headers["content-security-policy"]
        assert policy.startswith("default-src 'self'")


def test_page_and_assets_are_served(tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<title>trang</title>", encoding="utf-8")
    (tmp_path / "assets" / "app-1.js").write_text("1", encoding="utf-8")
    client = TestClient(create_app(Store(SAMPLE), static=tmp_path), base_url="http://127.0.0.1")

    page = client.get("/")
    assert (page.status_code, page.headers["cache-control"]) == (200, "no-cache")
    assert "trang" in page.text
    assert "cache-control" not in client.get("/assets/app-1.js").headers
    assert client.get("/api/v1/incidents").status_code == 200
