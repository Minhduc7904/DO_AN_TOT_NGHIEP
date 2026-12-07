"""Test tích hợp của `replay.py` trên code freeze và dữ liệu thật của thủ tục.

Cần môi trường của worktree freeze và thư mục làm việc `~/DATN/final-analysis-v1/work`; thiếu một
trong hai thì bỏ qua. Chạy: xem README.md (mục Test).
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import replay  # noqa: E402

C6 = "test-c6-normal-mixed-s3001-20261202t220113z"
C6_INCIDENT = "inc-1db6987f07e74c9a"
C3 = "test-c3-normal-mixed-s3001-20261202t195552z"
VALIDATION_C6 = "validation-c6-normal-mixed-s2001-20261123t213759z"
VALIDATION_C3 = "validation-c3-normal-mixed-s2001-20261123t193231z"
C6_SLOTS = [
    "test-c6-normal-mixed-r2",
    "test-c6-normal-mixed-r3",
    "test-c6-normal-mixed-r4",
    "test-c6-healthy-spike-r5",
]
C4_SLOTS = [
    "test-c4-normal-mixed-r2",
    "test-c4-normal-mixed-r3",
    "test-c4-normal-mixed-r4",
    "test-c4-healthy-spike-r5",
]
#: Slot `test-c2-normal-mixed-r4` là run thay (`-rep1`) nên dùng run_id.
C2_RUNS = [
    "test-c2-normal-mixed-r2",
    "test-c2-normal-mixed-r3",
    "test-c2-normal-mixed-s3003-20261203t033850z",
    "test-c2-healthy-spike-r5",
]
C3_SLOTS = [
    "test-c3-normal-mixed-r2",
    "test-c3-normal-mixed-r3",
    "test-c3-normal-mixed-r4",
    "test-c3-healthy-spike-r5",
]
ALL_METHODS = list(replay.METHODS)
#: Điều kiện E3 có phát lại SimpleRCA cho mọi fault run có incident matched (task-04 tuần 21).
E3 = (
    "rq4-trace-keep50",
    "rq4-trace-keep10",
    "rq4-log-no-trace-id",
    "rq4-drop-m",
    "rq4-drop-t",
    "rq4-drop-l",
)


def _matched_runs(condition: str) -> list[str]:
    artifact = json.loads(
        (HERE.parent / "rca" / condition / "simplerca.json").read_text(encoding="utf-8")
    )
    return [row["run_id"] for row in artifact["runs"] if row["matched_incident_id"]]


#: Mọi lệnh đã sinh `out/` (README.md, mục Lệnh).
INVOCATIONS = [
    ("rq4-full", "test-c6-normal-mixed-r2", ALL_METHODS),
    ("rq4-trace-keep10", "test-c6-normal-mixed-r2", ["rca-engine", "base-manual-auto"]),
    ("rq4-drop-t", "test-c6-normal-mixed-r2", ["rca-engine", "base-manual-auto"]),
    ("validation", VALIDATION_C6, ["rca-engine"]),
    # Error analysis C2, C4, C6 và suy giảm (task-03 tuần 21).
    *[("rq4-full", slot, ALL_METHODS) for slot in C6_SLOTS[1:] + C4_SLOTS],
    *[
        ("rq4-drop-m", slot, ["rca-engine", "base-manual-auto"])
        for slot in [*C6_SLOTS, "test-c2-healthy-spike-r5"]
    ],
    *[("rq4-drop-t", slot, ["rca-engine", "base-manual-auto"]) for slot in C6_SLOTS[1:]],
    *[("rq4-full", slot, ["rca-engine", "base-manual-auto", "simplerca"]) for slot in C2_RUNS],
    # Ảnh hưởng của nhiễu dấu phẩy động ở SimpleRCA theo điều kiện E3 (task-04 tuần 21).
    *[(condition, run, ["simplerca"]) for condition in E3 for run in _matched_runs(condition)],
    # Error analysis C3 (task-02 tuần 21).
    ("validation", VALIDATION_C3, ["rca-engine"]),
    *[
        item
        for slot in C3_SLOTS
        for item in [
            ("rq4-full", slot, ALL_METHODS),
            ("e5-no-graph", slot, ["rca-engine"]),
            ("e5-evidence-m", slot, ["rca-engine"]),
            ("e5-evidence-mt", slot, ["rca-engine"]),
            ("rq4-trace-keep50", slot, ["rca-engine", "base-manual-auto"]),
            ("rq4-trace-keep10", slot, ["rca-engine", "base-manual-auto"]),
            ("rq4-drop-t", slot, ["rca-engine", "base-manual-auto"]),
        ]
    ],
]


def _available() -> str | None:
    try:
        replay.freeze_root()
    except (ImportError, replay.ReplayError) as error:
        return f"không chạy trong môi trường freeze: {error}"
    if not (replay.DEFAULT_WORK / "pipeline" / C6).is_dir():
        return f"thiếu {replay.DEFAULT_WORK}"
    return None


SKIP = _available()
pytestmark = pytest.mark.skipif(SKIP is not None, reason=SKIP or "")


def _args(target: str, run: str, methods: list[str], out: Path) -> list[str]:
    args = ["--target", target, "--run", run, "--out", str(out)]
    for method in methods:
        args += ["--method", method]
    return args


def _files(root: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(root)): path.read_bytes()
        for path in sorted(root.rglob("*.json"))
        if path.is_file()
    }


@pytest.mark.parametrize(("target", "run", "methods"), INVOCATIONS)
def test_replay_reproduces_committed_outputs(
    tmp_path: Path, target: str, run: str, methods: list[str]
) -> None:
    assert replay.main(_args(target, run, methods, tmp_path)) == 0
    produced = _files(tmp_path)
    committed = _files(HERE / "out")
    assert produced
    for name, content in produced.items():
        assert committed.get(name) == content, name
    # Lệnh không sinh thiếu file nào đã commit cho (đích, run, phương pháp) của nó.
    resolved = next(iter(produced)).split("/")[1]
    expected = {
        name
        for name in committed
        if name.startswith(f"{target}/{resolved}/") and name.split("/")[2] in methods
    }
    assert set(produced) == expected


def test_every_committed_output_has_an_invocation() -> None:
    """Mọi file phát lại đã commit thuộc một lệnh trong INVOCATIONS (lệnh ghi ở README)."""
    runs = {}
    for _target, run, _methods in INVOCATIONS:
        runs[run] = replay.resolve_run(run, replay.DEFAULT_WORK)[0]
    covered = {
        (target, runs[run], method) for target, run, methods in INVOCATIONS for method in methods
    }
    committed = {
        tuple(name.split("/")[:3]) for name in _files(HERE / "out") if name.count("/") == 3
    }
    assert committed <= covered, sorted(committed - covered)


def _tampered(tmp_path: Path, method: str, edit) -> Path:
    source = replay.DEFAULT_WORK / "pipeline" / C6 / "rq4-full" / "results" / method / C6
    root = tmp_path / "predictions"
    shutil.copytree(source, root / method / C6)
    edit(root / method / C6 / f"{C6_INCIDENT}.json")
    return root


def _edit_json(change):
    def edit(path: Path) -> None:
        doc = json.loads(path.read_text("utf-8"))
        change(doc)
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), "utf-8")

    return edit


def _bump_score(doc: dict) -> None:
    doc["ranking"][0]["score"] += 1e-9


def _swap_top(doc: dict) -> None:
    first, second = doc["ranking"][0], doc["ranking"][1]
    first["candidate"], second["candidate"] = second["candidate"], first["candidate"]


def _verdict(doc: dict) -> None:
    doc["verdict"] = "insufficient_evidence"


def _component(doc: dict) -> None:
    doc["ranking"][0]["components"]["P"] = 0.5


def _evidence(doc: dict) -> None:
    doc["ranking"][0]["evidence"] = doc["ranking"][0]["evidence"][:-1]


def _remove(path: Path) -> None:
    path.unlink()


@pytest.mark.parametrize(
    ("method", "edit", "message"),
    [
        ("rca-engine", _edit_json(_bump_score), "ranking[0].score"),
        ("rca-engine", _edit_json(_swap_top), "ranking[0].candidate"),
        ("rca-engine", _edit_json(_verdict), "verdict"),
        ("rca-engine", _edit_json(_component), "ranking[0].components"),
        ("rca-engine", _edit_json(_evidence), "/ranking[]/evidence"),
        ("rca-engine", _remove, "prediction đích không có incident này"),
        ("base-manual-auto", _edit_json(_bump_score), "ranking[0].score"),
    ],
)
def test_replay_stops_without_writing_when_prediction_differs(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], method: str, edit, message: str
) -> None:
    predictions = _tampered(tmp_path, method, edit)
    out = tmp_path / "out"
    args = _args("rq4-full", C6, [method], out) + ["--predictions-root", str(predictions)]
    assert replay.main(args) == 1
    assert message in capsys.readouterr().err
    assert not out.exists() or not any(out.rglob("*"))


def test_pipeline_command_must_match_manifest(tmp_path: Path) -> None:
    """Lệnh dựng lại khác `steps[].args` đã ghi trong `pipeline-manifest.json` thì dừng."""
    source = replay.DEFAULT_WORK / "pipeline" / C6 / "rq4-full" / "pipeline-manifest.json"
    manifest = json.loads(source.read_text("utf-8"))
    engine = next(step for step in manifest["steps"] if step["step"] == "engine")
    engine["args"] = [
        arg.replace("--max-path-length=2", "--max-path-length=3") for arg in engine["args"]
    ]
    folder = tmp_path / "pipeline" / C6 / "rq4-full"
    folder.mkdir(parents=True)
    (folder / "pipeline-manifest.json").write_text(json.dumps(manifest), "utf-8")
    with pytest.raises(replay.ReplayError, match="khác lệnh đã ghi trong manifest"):
        replay.pipeline_jobs(tmp_path, C6, "rq4-full", None)
    assert len(replay.pipeline_jobs(replay.DEFAULT_WORK, C6, "rq4-full", None)) == 8
