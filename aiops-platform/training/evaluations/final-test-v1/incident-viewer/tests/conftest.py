from __future__ import annotations

import json
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from incident_viewer.app import create_app
from incident_viewer.store import Store

SAMPLE = Path(__file__).resolve().parent.parent / "sample-data"
EVALUATION = SAMPLE.parent.parent / "rca" / "rq4-full" / "rca-engine.json"
C2 = "test-c2-normal-mixed-s3001-20261202t185200z"
C3 = "test-c3-normal-mixed-s3001-20261202t195552z"
C4 = "test-c4-normal-mixed-s3002-20261203t011237z"
C6 = "test-c6-normal-mixed-s3003-20261203t065726z"
HEALTHY = "test-healthy-normal-mixed-s3005-20261203t075830z"
ANALYSIS = "rq4-full"
C3_FIRST = "inc-45e0b0b58573964a"
C3_SECOND = "inc-958250bac6855d04"


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """Bản sao sửa được của dữ liệu mẫu."""
    return Path(shutil.copytree(SAMPLE, tmp_path / "data"))


@pytest.fixture
def client_for() -> Callable[[Store], TestClient]:
    def build(store: Store) -> TestClient:
        return TestClient(create_app(store), base_url="http://127.0.0.1")

    return build


def edit_json(path: Path, change: Callable[[Any], None]) -> None:
    data = json.loads(path.read_bytes())
    change(data)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def result_path(root: Path, run_id: str, incident_id: str, analysis_id: str = ANALYSIS) -> Path:
    return root / run_id / analysis_id / "results/rca-engine" / run_id / f"{incident_id}.json"
