"""`rca-candidates.v1` (task-07 tuần 17): mọi tham số RCA còn mở có không gian chọn hoặc luật cố
định có lý do, khớp config thật của từng baseline; luật chọn, luật hòa và ghim config."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

from aiops_training.evaluation.rca.rca_candidates import (
    BASELINES,
    DEFAULT_RCA_CANDIDATES,
    RcaCandidatesError,
    Scored,
    apply,
    load_rca_candidates,
    select,
)
from aiops_training.graph.config import TRAINING_ROOT
from aiops_training.rca.baro import load_baro_config
from aiops_training.rca.baselines import BASELINES as INTERNAL
from aiops_training.rca.baselines import load_baseline_config
from aiops_training.rca.manual import load_manual_config
from aiops_training.rca.simplerca import load_simplerca_config


@pytest.fixture(scope="module")
def candidates():
    return load_rca_candidates()


def _defaults():
    """baseline → (config mặc định, tham số hiệu lực, config_ref)."""
    internal = load_baseline_config()
    result = {
        name: (internal, internal.parameters(name), internal.config_ref(name)) for name in INTERNAL
    }
    for name, config in (
        ("base-manual-auto", load_manual_config()),
        ("simplerca", load_simplerca_config()),
        ("baro", load_baro_config()),
    ):
        result[name] = (config, config.parameters(), config.config_ref())
    return result


def test_every_baseline_has_a_space(candidates):
    assert set(BASELINES) == set(INTERNAL) | {"base-manual-auto", "simplerca", "baro"}
    counts = {name: len(candidates.combinations(name)) for name in BASELINES}
    assert counts == {
        "max-anomaly": 1,
        "earliest-anomaly": 1,
        "static-threshold": 1,
        "graph-aware-simple": 6,
        "base-manual-auto": 8,
        "simplerca": 8,
        "baro": 2,
    }
    assert len(candidates.all_combinations()) == candidates.data["combinations"]["total"] == 27


def test_every_parameter_is_in_a_space_or_fixed_with_reason(candidates):
    """Mỗi khóa của model.parameters có quyết định; giá trị cố định khớp config; không khóa thừa."""
    fixed = candidates.data["fixed_parameters"]
    assert set(fixed) - {"*"} <= set(BASELINES)
    for name, (_, parameters, _) in _defaults().items():
        space = candidates.data["spaces"][name]
        decided = set(space["parameters"]) | set(space.get("coupled", {}))
        rules = {**fixed["*"], **fixed.get(name, {})}
        for key, value in parameters.items():
            if key in decided:
                continue
            assert key in rules, f"{name}.{key} chưa có không gian hay luật cố định"
            assert rules[key]["reason"], f"{name}.{key} thiếu lý do"
            assert rules[key]["value"] == value, f"{name}.{key}: {rules[key]['value']} != {value}"
        for key in fixed.get(name, {}):
            assert key in parameters, f"fixed_parameters.{name}.{key} không phải tham số của config"
        for key in space["parameters"]:
            assert key in parameters, f"{name}.{key} không phải tham số của config"
            assert key in space["reason"], f"{name}.{key} thiếu lý do"


def test_tie_rank_puts_default_first_then_fewer_changes(candidates):
    defaults = _defaults()
    for name in BASELINES:
        combos = candidates.combinations(name)
        assert [c.tie_rank for c in combos] == list(range(1, len(combos) + 1))
        # tie_rank 1 chính là config mặc định (cùng config_ref, kể cả kiểu số).
        assert apply(combos[0])[1] == defaults[name][2], name
        default = candidates.data["spaces"][name].get("default", {})
        changes = [sum(c.overrides[k] != v for k, v in default.items()) for c in combos]
        assert changes == sorted(changes), name
    simplerca = candidates.combinations("simplerca")
    assert dict(simplerca[1].overrides) == {"k_sigma": 3.0, "m": 3.0, "reference_seconds": 300}
    assert dict(simplerca[-1].overrides) == {"k_sigma": 2.0, "m": 2.0, "reference_seconds": 300}


def test_combinations_apply_like_cli_and_have_distinct_refs(candidates):
    """config_ref qua tổ hợp (số nguyên của JSON) bằng qua cờ CLI (float), khác nhau từng tổ hợp."""
    cli = {
        "base-manual-auto": lambda o: load_manual_config().with_overrides(
            **{k: float(v) if k != "max_traces" else int(v) for k, v in o.items()}
        ),
        "simplerca": lambda o: load_simplerca_config().with_overrides(
            **{k: float(v) for k, v in o.items()}
        ),
        "baro": lambda o: load_baro_config().with_overrides(**{k: float(v) for k, v in o.items()}),
    }
    for name in BASELINES:
        refs = []
        for combo in candidates.combinations(name):
            _, ref = apply(combo)
            refs.append(ref)
            if name in cli:
                assert cli[name](dict(combo.overrides)).config_ref() == ref, combo.combination_id
        assert len(set(refs)) == len(refs), name
    baro = candidates.combinations("baro")
    assert [dict(c.overrides) for c in baro] == [
        {"pre_seconds": 600, "post_seconds": 600},
        {"pre_seconds": 300, "post_seconds": 300},
    ]
    with pytest.raises(TypeError):
        baro[0].overrides["pre_seconds"] = 1  # chỉ đọc


def test_variant_names_are_safe(candidates):
    names = [combo.variant for combo in candidates.all_combinations()]
    assert len(set(names)) == len(names)
    assert all(re.fullmatch(r"[a-z-]+-r[0-9]+", name) for name in names)


def test_pinned_configs_and_incident_records_match_files(candidates):
    for path, pin in candidates.data["pinned_configs"].items():
        raw = (TRAINING_ROOT / path).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == pin["sha256"], (
            f"{path} đổi: cần rca-candidates.v2"
        )
    records = candidates.data["common_inputs"]["incident_records"]
    assert len(records) == 6
    for path, digest in records.items():
        assert hashlib.sha256((TRAINING_ROOT / path).read_bytes()).hexdigest() == digest


def _json(name: str) -> dict:
    return json.loads((TRAINING_ROOT / "configs" / name).read_text(encoding="utf-8"))


def test_fixed_rules_match_configs(candidates):
    rules = candidates.data["fixed_rules"]
    evaluation = _json("rca-evaluation-v1.json")
    assert rules["random_reference_seed"]["value"] == evaluation["references"]["random_seed"]
    baselines = _json("rca-baselines-v1.json")
    assert rules["evidence_per_candidate"]["value"] == baselines["evidence"]["per_candidate"]
    assert load_baro_config().evidence_per_candidate == rules["evidence_per_candidate"]["value"]
    assert rules["owner_map"]["value"].startswith(baselines["owner_map"])
    detector = _json("detector-e1-v1.json")
    detection = _json("detection-candidates-v2.json")
    loose = next(
        c for c in detection["step2b"]["static"]["candidates"] if c["id"] == "static-loose"
    )
    assert detector["detectors"]["static"]["thresholds"] == loose["thresholds"]
    assert "loose" in rules["static_threshold"]["value"]


def _scored(combo, hits, mrr, n=4, lineage=("det", "cfg")):
    return Scored(combo, n, hits, mrr, lineage)


def test_selection_order_and_completeness(candidates):
    combos = candidates.combinations("baro")
    best = select(candidates, "baro", [_scored(combos[0], 2, 0.6), _scored(combos[1], 3, 0.8)])
    assert best[0].combination.tie_rank == 2
    best = select(candidates, "baro", [_scored(combos[0], 2, 0.6), _scored(combos[1], 2, 0.7)])
    assert best[0].combination.tie_rank == 2
    # MRR bằng nhau về toán (0,3) nhưng lệch bit cuối: hòa, chọn theo tie_rank.
    tied = [_scored(combos[1], 1, 0.30000000000000004), _scored(combos[0], 1, 0.3)]
    assert select(candidates, "baro", tied)[0].combination.tie_rank == 1
    with pytest.raises(RcaCandidatesError, match="thiếu"):
        select(candidates, "baro", [_scored(combos[0], 2, 0.6)])
    with pytest.raises(RcaCandidatesError, match="lineage"):
        select(
            candidates,
            "baro",
            [_scored(combos[0], 2, 0.6), _scored(combos[1], 2, 0.6, lineage=("other",))],
        )
    with pytest.raises(RcaCandidatesError):
        select(candidates, "baro", [_scored(combos[0], 2, 0.6), _scored(combos[0], 2, 0.6)])


def test_loader_rejects_inconsistent_declarations(tmp_path: Path):
    data = json.loads(DEFAULT_RCA_CANDIDATES.read_text(encoding="utf-8"))
    data["combinations"]["simplerca"] = 7
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(RcaCandidatesError, match="simplerca"):
        load_rca_candidates(path)
    data = json.loads(DEFAULT_RCA_CANDIDATES.read_text(encoding="utf-8"))
    data["spaces"]["baro"]["parameters"]["pre_seconds"] = [300, 600]
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(RcaCandidatesError, match="mặc định"):
        load_rca_candidates(path)


def test_declaration_cites_no_validation_measurement(candidates):
    data = dict(candidates.data)
    data["common_inputs"] = {
        k: v for k, v in data["common_inputs"].items() if not k.startswith("incident_records")
    }
    assert "validation-c" not in json.dumps(data)  # chỉ ghim sha256, không trỏ số đo validation
    assert candidates.data["selection_rule"]["order"][-1] == "tie_rank nhỏ hơn"
