"""Bảng độ thực workload của run test (bản đăng ký mục 4) từ `sanity/realism/<run>.json`
(output `validate-realism.mjs`, task-06 tuần 19)."""

from __future__ import annotations

from .fmt import num
from .load import PROFILES, ArtifactError, Artifacts, require
from .model import Table, cell, derived, label

#: Giá trị `checks.<phép đo>` do `validate-realism.mjs` ghi (`verdict` trong
#: `load/tools/realism.mjs`): `n/a` khi số đo không tính được.
V1_PASS = "đạt"
V1_FAIL = "không đạt"
V1_NA = "n/a"
V1_STATES = (V1_PASS, V1_FAIL, V1_NA)
V1_CHECKS = (
    "action_mix_jsd",
    "actions_per_session_ks_d",
    "actions_per_session_median_rel",
    "duration_ks_d",
    "duration_median_rel",
    "think_ks_d",
    "think_median_rel",
)
#: Khóa ngưỡng (`thresholds` của file độ thực, ADR-007 mục 2) của từng phép đo v1.
V1_THRESHOLD_KEY = {
    "action_mix_jsd": "jsd",
    "actions_per_session_ks_d": "ks_d",
    "actions_per_session_median_rel": "median_rel",
    "duration_ks_d": "ks_d",
    "duration_median_rel": "median_rel",
    "think_ks_d": "ks_d",
    "think_median_rel": "median_rel",
}


def _sources(art: Artifacts):
    """(slot, profile, doc, source id) cho mọi nguồn trong mọi file độ thực, xếp theo slot."""
    items = []
    for rel in art.realism_files():
        doc = art.doc(rel)
        for source_id, source in doc.value("sources").items():
            # `validate-realism` đặt khóa theo run; thiếu `run_id` thì khóa là run hoặc slot.
            run_id = source.get("run_id") or (source_id if source_id in art.slots else None)
            slot = art.slot_of(run_id, slot_id=None if run_id else source_id)
            items.append((slot["slot_id"], slot.get("profile"), doc, source_id))
    return sorted(items, key=lambda item: (item[1] or "", item[0]))


def per_run(art: Artifacts) -> Table:
    items = _sources(art)
    table = Table(
        "realism-per-run",
        f"Độ thực traffic học viên của {len(items)} run test: v1 (ngưỡng ADR-007) và v2 (thứ"
        " hạng so với nhóm ngày tham chiếu)",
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
            "Phép đo trượt ghi tên; `n/a` là không tính được số đo (không tính là đạt).",
        ],
    )
    for slot_id, profile, doc, source_id in items:
        base = ("sources", source_id)
        checks = doc.get(*base, "checks")
        unknown = sorted({state for state in checks.value.values()} - set(V1_STATES))
        if unknown:
            raise ArtifactError(f"{doc.rel}: trạng thái phép đo v1 lạ {unknown}")
        require(
            set(checks.value) == set(V1_CHECKS),
            f"{doc.rel}: tập phép đo v1 {sorted(checks.value)} khác {sorted(V1_CHECKS)}",
        )
        passed = [name for name in V1_CHECKS if checks.value[name] == V1_PASS]
        failed = [
            name if checks.value[name] == V1_FAIL else f"{name} ({V1_NA})"
            for name in sorted(checks.value)
            if checks.value[name] != V1_PASS
        ]
        table.add(
            [
                label(slot_id),
                label(profile),
                cell("int", doc.get(*base, "sessions")),
                derived(f"{len(passed)}/{len(checks.value)}", "đếm", checks.ref),
                derived(", ".join(failed) or "không", "liệt kê", checks.ref),
                cell("mark", doc.get(*base, "passed")),
                cell("num3", doc.get(*base, "v2", "score")),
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


def measures(art: Artifacts) -> Table:
    """Số đo v1 từng run (`rows.<phép đo>`) cạnh ngưỡng chốt trước (`thresholds`)."""
    items = _sources(art)
    require(bool(items), "không có file độ thực trong sanity/realism/")
    thresholds = items[0][2].get("thresholds")
    for _slot, _profile, doc, _id in items:
        require(
            doc.value("thresholds") == thresholds.value,
            f"{doc.rel}: ngưỡng khác {items[0][2].rel}",
        )
    columns = ["Slot", "Profile"]
    for name in V1_CHECKS:
        limit = thresholds.value[V1_THRESHOLD_KEY[name]]
        columns.append(f"{name} (|x| < {num(limit, 2)})")
    table = Table(
        "realism-measures",
        "Độ thực v1: số đo từng run so với hold-out, cạnh ngưỡng ADR-007",
        columns,
        sources=[
            "sanity/realism/<run>.json: `sources.<id>.rows.<phép đo>`; ngưỡng: `thresholds`"
            f" ({thresholds.ref})"
        ],
        notes=["Đạt khi trị tuyệt đối của số đo nhỏ hơn ngưỡng (`verdict` của realism.mjs)."],
    )
    for slot_id, profile, doc, source_id in items:
        row = [label(slot_id), label(profile)]
        for name in V1_CHECKS:
            value = doc.get("sources", source_id, "rows", name, default=None)
            row.append(cell("measure", value, doc.get("thresholds", V1_THRESHOLD_KEY[name])))
        table.add(row)
    return table


TABLES = (per_run, measures, summary)
