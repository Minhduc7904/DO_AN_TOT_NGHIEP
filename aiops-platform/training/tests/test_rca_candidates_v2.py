"""`rca-candidates.v2` (task-04 tuần 18): phần baseline giữ nguyên v1, mọi tham số của RCA engine
nằm ở không gian chọn hoặc luật cố định có lý do khớp config thật, tổ hợp engine áp như cờ CLI, ghim
sha256, không trích số đo validation của engine."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from aiops_training.cli import build_parser
from aiops_training.evaluation.rca.rca_candidates import (
    BASELINES,
    DEFAULT_RCA_CANDIDATES,
    DEFAULT_RCA_CANDIDATES_V2,
    ENGINE,
    RcaCandidatesError,
    apply,
    load_rca_candidates,
)
from aiops_training.graph.config import TRAINING_ROOT
from aiops_training.rca.engine.cli import configure
from aiops_training.rca.engine.config import load_engine_config

#: Phần chép nguyên từ v1 (không chọn lại baseline).
BASELINE_SECTIONS = ("common_inputs", "fixed_rules", "tie_rank_rule")


@pytest.fixture(scope="module")
def v1():
    return load_rca_candidates(DEFAULT_RCA_CANDIDATES)


@pytest.fixture(scope="module")
def v2():
    return load_rca_candidates(DEFAULT_RCA_CANDIDATES_V2)


def test_baseline_part_is_unchanged_from_v1(v1, v2):
    assert v2.version == "rca-candidates.v2" and v1.version == "rca-candidates.v1"
    for section in BASELINE_SECTIONS:
        assert v2.data[section] == v1.data[section], section
    for name in BASELINES:
        assert v2.data["spaces"][name] == v1.data["spaces"][name], name
        assert v2.data["fixed_parameters"].get(name) == v1.data["fixed_parameters"].get(name)
        assert [(c.combination_id, c.tie_rank, apply(c)[1]) for c in v2.combinations(name)] == [
            (c.combination_id, c.tie_rank, apply(c)[1]) for c in v1.combinations(name)
        ]
    assert v2.data["fixed_parameters"]["*"] == v1.data["fixed_parameters"]["*"]
    rule = {k: v for k, v in v2.data["selection_rule"].items() if k not in ("engine", "no_retry")}
    assert rule == {k: v for k, v in v1.data["selection_rule"].items() if k != "no_retry"}
    assert "rca-candidates.v3" in v2.data["selection_rule"]["no_retry"]
    supersedes = v2.data["supersedes"]
    assert supersedes["sha256"] == hashlib.sha256(DEFAULT_RCA_CANDIDATES.read_bytes()).hexdigest()
    assert v1.methods == BASELINES and v2.methods == (*BASELINES, ENGINE)


def _flatten(parameters: dict, prefix: str = "") -> dict:
    """`model.parameters` của engine thành khóa `<nhóm>.<tham số>` (giá trị dict giữ nguyên)."""
    flat = {}
    for group, values in parameters.items():
        for key, value in values.items():
            flat[f"{prefix}{group}.{key}"] = value
    return flat


def test_every_engine_parameter_is_declared(v2):
    """Mỗi tham số hiệu lực của engine nằm ở không gian chọn hoặc luật cố định có lý do, giá trị cố
    định khớp config dev; không khai báo thừa."""
    config = load_engine_config()
    parameters = _flatten(config.parameters())
    space = v2.data["spaces"][ENGINE]
    fixed = v2.data["fixed_parameters"][ENGINE]
    chosen = set(space["parameter_paths"].values())
    assert chosen | set(fixed) == set(parameters)
    assert not chosen & set(fixed)
    for path, rule in fixed.items():
        assert rule["reason"], path
        assert rule["value"] == parameters[path], path
    for key, path in space["parameter_paths"].items():
        default = space["default"][key]
        value = space["presets"][key][default] if key in space.get("presets", {}) else default
        assert value == parameters[path], path
        assert space["reason"][key], key


def test_engine_combinations_and_tie_rank(v2):
    combos = v2.combinations(ENGINE)
    assert [c.tie_rank for c in combos] == [1, 2, 3, 4]
    assert combos[0].variant == "rca-engine-r1"
    # tie_rank 1 là config dev (trọng số tham chiếu, max_path_length 2).
    assert apply(combos[0])[1] == load_engine_config().config_ref()
    refs = [apply(c)[1] for c in combos]
    assert len(set(refs)) == len(refs)
    assert dict(combos[-1].overrides) == {
        "weights": {"A": 0.2, "T": 0.2, "P": 0.2, "E": 0.2, "V": 0.2},
        "max_path_length": 3,
    }
    assert v2.data["combinations"][ENGINE] == 4 and v2.data["combinations"]["total"] == 31


def test_engine_combinations_apply_like_cli(v2):
    """`config_ref` qua tổ hợp bằng qua cờ của lệnh `rca-engine` (đường task-05 dùng)."""
    parser = build_parser()
    for combo in v2.combinations(ENGINE):
        weights = ",".join(f"{k}={v}" for k, v in combo.overrides["weights"].items())
        args = parser.parse_args(
            [
                "rca-engine",
                "--incidents",
                "x",
                "--anomalies",
                "y",
                "--telemetry",
                "t",
                "--out-root",
                "o",
                "--weights",
                weights,
                "--max-path-length",
                str(combo.overrides["max_path_length"]),
            ]
        )
        assert configure(args).config_ref() == apply(combo)[1], combo.combination_id


def test_pinned_files_match(v2):
    pins = v2.data["pinned_configs"]
    assert {
        "configs/rca-engine-dev-v1.json",
        "configs/rca-candidates-v1.json",
        "baselines/dataset-v0-w30.json",
    } <= set(pins)
    v1_pins = json.loads(DEFAULT_RCA_CANDIDATES.read_text(encoding="utf-8"))["pinned_configs"]
    assert {path: pins[path] for path in v1_pins} == v1_pins  # pin của v1 giữ nguyên
    for path, pin in pins.items():
        digest = hashlib.sha256((TRAINING_ROOT / path).read_bytes()).hexdigest()
        assert digest == pin["sha256"], f"{path} đổi: cần rca-candidates.v3"


def test_provenance_covers_rules_and_marks_pilot(v2):
    rules = v2.data["provenance"]["rules"]
    assert all(rule["source"] for rule in rules)
    # Mỗi luật đặt sau pilot có một dòng ở bảng của protocol mục 6.1.5.
    protocol = (
        TRAINING_ROOT.parents[1] / "docs/processed/architecture/evaluation-protocol-v1.md"
    ).read_text(encoding="utf-8")
    begin = protocol.index("**Truy nguồn luật**")
    section = protocol[begin : protocol.index("**Không gian chọn**", begin)]
    table = [line for line in section.splitlines() if line.startswith("| ") and "---" not in line]
    assert len(table) - 1 == sum(rule["after_pilot"] for rule in rules)
    assert any("insufficient_evidence" in text for text in v2.data["disclosure"])


def test_declaration_cites_no_engine_validation_measurement(v2):
    data = dict(v2.data)
    # common_inputs chỉ ghim sha256 incident record (chép từ v1), không phải số đo.
    data["common_inputs"] = {
        k: v for k, v in data["common_inputs"].items() if not k.startswith("incident_records")
    }
    assert "validation-c" not in json.dumps(data, ensure_ascii=False)
    assert "rca-engine-validation-v1/" not in json.dumps(v2.data["evidence_used"])


def test_loader_rejects_wrong_engine_count(tmp_path: Path):
    data = json.loads(DEFAULT_RCA_CANDIDATES_V2.read_text(encoding="utf-8"))
    data["combinations"][ENGINE] = 3
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(RcaCandidatesError, match=ENGINE):
        load_rca_candidates(path)
    data = json.loads(DEFAULT_RCA_CANDIDATES_V2.read_text(encoding="utf-8"))
    data["spaces"]["other"] = data["spaces"][ENGINE]
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(RcaCandidatesError, match="spaces"):
        load_rca_candidates(path)
