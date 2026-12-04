"""Bảng độ thực workload của run test (bản đăng ký mục 4) từ `sanity/realism/<run>.json`
(output `validate-realism.mjs`, task-06 tuần 19)."""

from __future__ import annotations

from .load import PROFILES, ArtifactError, Artifacts
from .model import Table, cell, derived, label

#: Giá trị `checks.<phép đo>` do `validate-realism.mjs` ghi (`load/tools/realism.mjs`).
V1_PASS = "đạt"
V1_STATES = (V1_PASS, "không đạt")
V1_CHECKS = (
    "action_mix_jsd",
    "actions_per_session_ks_d",
    "actions_per_session_median_rel",
    "duration_ks_d",
    "duration_median_rel",
    "think_ks_d",
    "think_median_rel",
)


def _sources(art: Artifacts):
    """(slot, profile, doc, source id) cho mọi nguồn trong mọi file độ thực, xếp theo slot."""
    items = []
    for rel in art.realism_files():
        doc = art.doc(rel)
        for source_id, source in doc.value("sources").items():
            slot = art.slot_of(source.get("run_id") or source_id)
            items.append((slot["slot_id"], slot.get("profile"), doc, source_id))
    return sorted(items, key=lambda item: (item[1] or "", item[0]))


def per_run(art: Artifacts) -> Table:
    table = Table(
        "realism-per-run",
        "Độ thực traffic học viên của 22 run test: v1 (ngưỡng ADR-007) và v2 (thứ hạng so với"
        " 1.000 nhóm ngày tham chiếu)",
        [
            "Slot",
            "Profile",
            "Phiên",
            "v1: phép đo đạt",
            "v1: phép đo trượt",
            "v1 đạt",
            "v2: điểm",
            "v2: tau",
            "v2 đạt",
        ],
        sources=[
            "sanity/realism/<run>.json: `sources.<id>.checks`, `.passed`, `.sessions`,"
            " `.v2.score`, `.v2.tau`, `.v2.passed`"
        ],
        notes=[
            "Chỉ cho traffic học viên; giảng viên, admin, job lịch là mức 2 giả định (bản đăng ký"
            " mục 4).",
        ],
    )
    for slot_id, profile, doc, source_id in _sources(art):
        base = ("sources", source_id)
        checks = doc.get(*base, "checks")
        unknown = sorted({state for state in checks.value.values()} - set(V1_STATES))
        if unknown:
            raise ArtifactError(f"{doc.rel}: trạng thái phép đo v1 lạ {unknown}")
        passed = [name for name in V1_CHECKS if checks.value.get(name) == V1_PASS]
        failed = sorted(name for name, state in checks.value.items() if state != V1_PASS)
        table.add(
            [
                label(slot_id),
                label(profile),
                cell("int", doc.get(*base, "sessions")),
                derived(f"{len(passed)}/{len(checks.value)}", "đếm", checks.ref),
                derived(", ".join(failed) or "không", "liệt kê", checks.ref),
                cell("mark", doc.get(*base, "passed")),
                cell("int", doc.get(*base, "v2", "score")),
                cell("num3", doc.get(*base, "v2", "tau")),
                cell("mark", doc.get(*base, "v2", "passed")),
            ]
        )
    return table


def summary(art: Artifacts) -> Table:
    table = Table(
        "realism-summary",
        "Độ thực theo profile: số run đạt v1, v2",
        ["Profile", "Run", "Đạt v1", "Đạt v2"],
        sources=["sanity/realism/<run>.json: `sources.<id>.passed`, `sources.<id>.v2.passed`"],
    )
    items = _sources(art)
    for profile in (*PROFILES, None):
        chosen = [item for item in items if profile is None or item[1] == profile]
        refs = [f"{doc.rel}#/sources" for _slot, _profile, doc, _id in chosen]
        v1 = sum(bool(doc.value("sources", sid, "passed")) for _s, _p, doc, sid in chosen)
        v2 = sum(bool(doc.value("sources", sid, "v2", "passed")) for _s, _p, doc, sid in chosen)
        table.add(
            [
                label(profile or "Tổng"),
                derived(str(len(chosen)), "đếm", *refs),
                derived(f"{v1}/{len(chosen)}", "đếm", *refs),
                derived(f"{v2}/{len(chosen)}", "đếm", *refs),
            ]
        )
    return table


TABLES = (per_run, summary)
