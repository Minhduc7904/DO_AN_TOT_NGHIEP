"""`rca-candidates.v1` (task-07 tuần 17): mọi tham số RCA còn mở có không gian chọn hoặc luật cố
định có lý do, khớp config thật của từng baseline; luật chọn và luật hòa."""

from __future__ import annotations

import json

import pytest

from aiops_training.evaluation.rca.rca_candidates import (
    BASELINES,
    DEFAULT_RCA_CANDIDATES,
    Combination,
    RcaCandidatesError,
    Scored,
    load_rca_candidates,
    select,
)
from aiops_training.rca.baro import load_baro_config
from aiops_training.rca.baselines import BASELINES as INTERNAL
from aiops_training.rca.baselines import load_baseline_config
from aiops_training.rca.manual import load_manual_config
from aiops_training.rca.simplerca import load_simplerca_config


@pytest.fixture(scope="module")
def candidates():
    return load_rca_candidates()


def _configs():
    """baseline → (tham số hiệu lực của config mặc định, hàm áp override trả config_ref)."""
    internal = load_baseline_config()
    result = {
        name: (
            internal.parameters(name),
            lambda overrides, name=name: internal.with_overrides(**overrides).config_ref(name),
        )
        for name in INTERNAL
    }
    for name, config in (
        ("base-manual-auto", load_manual_config()),
        ("simplerca", load_simplerca_config()),
        ("baro", load_baro_config()),
    ):
        result[name] = (
            config.parameters(),
            lambda overrides, config=config: config.with_overrides(**overrides).config_ref(),
        )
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
    """Mỗi khóa của model.parameters phải có quyết định; giá trị cố định khớp config baseline."""
    fixed = candidates.data["fixed_parameters"]
    for name, (parameters, _) in _configs().items():
        space = candidates.data["spaces"][name]
        decided = set(space["parameters"]) | set(space.get("coupled", {}))
        rules = {**fixed["*"], **fixed.get(name, {})}
        for key, value in parameters.items():
            if key in decided:
                continue
            assert key in rules, f"{name}.{key} chưa có không gian hay luật cố định"
            assert rules[key]["reason"], f"{name}.{key} thiếu lý do"
            assert rules[key]["value"] == value, f"{name}.{key}: {rules[key]['value']} != {value}"
        for key in space["parameters"]:
            assert key in parameters, f"{name}.{key} không phải tham số của config"
            assert key in space["reason"], f"{name}.{key} thiếu lý do"


def test_default_is_tie_rank_one_and_matches_config(candidates):
    configs = _configs()
    for name in BASELINES:
        first = candidates.combinations(name)[0]
        assert first.tie_rank == 1
        parameters, _ = configs[name]
        for key, value in first.overrides.items():
            assert parameters[key] == value, (name, key)


def test_every_combination_applies_and_has_distinct_config_ref(candidates):
    configs = _configs()
    for name in BASELINES:
        _, apply = configs[name]
        refs = [apply(combo.overrides) for combo in candidates.combinations(name)]
        assert len(set(refs)) == len(refs), name
    baro = candidates.combinations("baro")
    assert [c.overrides for c in baro] == [
        {"pre_seconds": 600, "post_seconds": 600},
        {"pre_seconds": 300, "post_seconds": 300},
    ]


def test_selection_order_top1_then_mrr_then_tie_rank():
    combos = [Combination("simplerca", f"c{i}", i) for i in range(1, 4)]
    assert (
        select([Scored(combos[0], 0.5, 0.6), Scored(combos[1], 0.75, 0.8)]).combination.tie_rank
        == 2
    )
    assert (
        select([Scored(combos[0], 0.5, 0.6), Scored(combos[1], 0.5, 0.7)]).combination.tie_rank == 2
    )
    tied = [Scored(combos[2], 0.5, 0.7), Scored(combos[1], 0.5, 0.7)]
    assert select(tied).combination.tie_rank == 2
    with pytest.raises(RcaCandidatesError):
        select([Scored(combos[0], 0.5, 0.6), Scored(Combination("baro", "x", 1), 1.0, 1.0)])
    with pytest.raises(RcaCandidatesError):
        select([Scored(combos[0], None, 0.6)])


def test_loader_rejects_inconsistent_declarations(tmp_path):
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
    text = DEFAULT_RCA_CANDIDATES.read_text(encoding="utf-8")
    assert "validation-c" not in text  # không trỏ tới run validation nào
    assert candidates.data["selection_rule"]["order"][-1] == "tie_rank nhỏ hơn"
