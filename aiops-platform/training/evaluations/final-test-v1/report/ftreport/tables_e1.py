"""Bảng E1 (phát hiện, chỉ mô tả; bản đăng ký mục 2.1) từ `e1/<detector>.json`."""

from __future__ import annotations

from .fmt import integer
from .load import CASES, DETECTORS, PROFILES, Artifacts, Doc, require
from .model import Table, cell, derived, label

SOURCE = "e1/<detector>.json"


def _e1(art: Artifacts, detector: str) -> Doc:
    """`e1/<detector>.json`; trường `detector` phải trùng tên file (nhãn cột lấy từ tên file)."""
    doc = art.doc(f"e1/{detector}.json")
    require(doc.value("detector") == detector, f"{doc.rel}: detector khác {detector}")
    return doc


def _ci(doc, name: str):
    base = ("bootstrap", "statistics", name)
    return (
        doc.get(*base, "point", default=None),
        doc.get(*base, "ci_low", default=None),
        doc.get(*base, "ci_high", default=None),
    )


def _rate(count, hours, rate) -> str:
    """`số / giờ h = tỉ lệ` cho báo động giả."""
    return f"{integer(count.value)} / {cell('num2', hours).text} h = {cell('num3', rate).text}"


def pooled(art: Artifacts) -> Table:
    table = Table(
        "e1-pooled",
        "E1: phát hiện gộp trên run test (CI 95% bootstrap)",
        [
            "Detector",
            "Fault run",
            "Run khỏe",
            "TP",
            "FP",
            "FN",
            "Recall",
            "Precision",
            "F1",
            "Báo động giả/giờ (mọi run)",
        ],
        sources=[f"{SOURCE}: `summary.pooled`, `bootstrap.statistics.<chỉ số>`"],
        notes=[
            "Chỉ mô tả: không kết luận detector nào tốt hơn (bản đăng ký mục 2.1).",
            "Báo động giả/giờ (mọi run) là `false_alarms_per_hour`: báo động giả trên tổng giờ"
            " giám sát của cả fault run lẫn run khỏe; số trên giờ khỏe ở bảng `e1-healthy`.",
        ],
    )
    for detector in DETECTORS:
        doc = _e1(art, detector)
        pooled_path = ("summary", "pooled")
        table.add(
            [
                label(detector),
                cell("int", doc.get(*pooled_path, "n_fault_runs")),
                cell("int", doc.get(*pooled_path, "n_healthy_runs")),
                cell("int", doc.get(*pooled_path, "tp")),
                cell("int", doc.get(*pooled_path, "fp")),
                cell("int", doc.get(*pooled_path, "fn")),
                cell("ci3", *_ci(doc, "recall")),
                cell("ci3", *_ci(doc, "precision")),
                cell("ci3", *_ci(doc, "f1")),
                cell("ci3", *_ci(doc, "false_alarms_per_hour")),
            ]
        )
    return table


def healthy(art: Artifacts) -> Table:
    columns = ["Detector", "Báo động giả/giờ khỏe (gộp)", "Healthy-run FPR (gộp)"]
    for profile in PROFILES:
        columns += [f"{profile}: incident FP / giờ", f"{profile}: run có FP"]
    columns += ["Cao điểm healthy-spike: báo động giả / giờ"]
    n_healthy = _e1(art, DETECTORS[0]).value("summary", "healthy", "n_runs")
    table = Table(
        "e1-healthy",
        f"E1: báo động giả trên {integer(n_healthy)} run khỏe test và đoạn cao điểm healthy-spike",
        columns,
        sources=[
            f"{SOURCE}: `summary.healthy`, `summary.healthy.by_profile`, `summary.peak`,"
            " `bootstrap.statistics.fp_per_healthy_hour`, `bootstrap.statistics.healthy_run_fpr`"
        ],
        notes=[
            "CI chỉ có ở số gộp; theo profile và cao điểm là số đo thô.",
            "3 run khỏe healthy-spike dùng chung một kế hoạch phiên (công bố trước điểm 5).",
        ],
    )
    for detector in DETECTORS:
        doc = _e1(art, detector)
        row = [
            label(detector),
            cell("ci3", *_ci(doc, "fp_per_healthy_hour")),
            cell("ci3", *_ci(doc, "healthy_run_fpr")),
        ]
        for profile in PROFILES:
            base = ("summary", "healthy", "by_profile", profile)
            fp = doc.get(*base, "fp_incidents", default=None)
            hours = doc.get(*base, "hours", default=None)
            rate = doc.get(*base, "fp_per_healthy_hour", default=None)
            row.append(
                derived(
                    _rate(fp, hours, rate),
                    "ghép",
                    fp.ref,
                    hours.ref,
                    rate.ref,
                )
            )
            with_fp = doc.get(*base, "n_runs_with_fp", default=None)
            n_runs = doc.get(*base, "n_runs", default=None)
            row.append(cell("hits", with_fp, n_runs))
        peak = ("summary", "peak", "healthy-spike")
        alarms = doc.get(*peak, "false_alarms", default=None)
        hours = doc.get(*peak, "hours", default=None)
        rate = doc.get(*peak, "per_hour", default=None)
        row.append(
            derived(
                _rate(alarms, hours, rate),
                "ghép",
                alarms.ref,
                hours.ref,
                rate.ref,
            )
        )
        table.add(row)
    return table


def per_case(art: Artifacts) -> Table:
    table = Table(
        "e1-per-case",
        "E1: phát hiện theo case (fault run)",
        ["Detector", "Case", "Fault run", "TP", "FP", "FN", "Recall", "Precision", "F1"],
        sources=[f"{SOURCE}: `summary.per_case.<case>`"],
        notes=["Không có CI theo case trong artifact."],
    )
    for detector in DETECTORS:
        doc = _e1(art, detector)
        for case in CASES:
            base = ("summary", "per_case", case)
            table.add(
                [
                    label(detector),
                    label(case),
                    cell("int", doc.get(*base, "n_fault_runs")),
                    cell("int", doc.get(*base, "tp")),
                    cell("int", doc.get(*base, "fp")),
                    cell("int", doc.get(*base, "fn")),
                    cell("num3", doc.get(*base, "recall")),
                    cell("num3", doc.get(*base, "precision")),
                    cell("num3", doc.get(*base, "f1")),
                ]
            )
    return table


def delay(art: Artifacts) -> Table:
    table = Table(
        "e1-delay",
        "E1: độ trễ phát hiện `detected_at − fault_start` (giây) của fault run matched",
        ["Detector", "Nhóm", "Count", "FN", "Mean", "Median", "Giá trị từng run"],
        sources=[
            f"{SOURCE}: `summary.detection_delay`, `.by_case.<case>`, `.by_align_peak.<true|false>`"
        ],
        notes=["Config không có bootstrap cho độ trễ (bản đăng ký mục 2.1)."],
    )
    groups = [("Gộp", ())]
    groups += [(case, ("by_case", case)) for case in CASES]
    groups += [
        ("Không trùng cao điểm", ("by_align_peak", "false")),
        ("Trùng cao điểm", ("by_align_peak", "true")),
    ]
    for detector in DETECTORS:
        doc = _e1(art, detector)
        for name, sub in groups:
            base = ("summary", "detection_delay", *sub)
            table.add(
                [
                    label(detector),
                    label(name),
                    cell("int", doc.get(*base, "count", default=None)),
                    cell("int", doc.get(*base, "fn", default=None)),
                    cell("sec1", doc.get(*base, "mean_seconds", default=None)),
                    cell("sec1", doc.get(*base, "median_seconds", default=None)),
                    cell("seconds_list", doc.get(*base, "values_seconds", default=None)),
                ]
            )
    return table


def _slot_positions(doc: Doc) -> dict[str, int]:
    """`slot_id` → vị trí trong `runs` (run chưa thu thập không có `run_id` nhưng có slot)."""
    positions: dict[str, int] = {}
    for index, run in enumerate(doc.value("runs")):
        require(run.get("slot_id") is not None, f"{doc.rel}: run thứ {index} không có slot_id")
        slot_id = str(run["slot_id"])
        require(slot_id not in positions, f"{doc.rel}: trùng slot {slot_id}")
        positions[slot_id] = index
    return positions


def per_run(art: Artifacts) -> Table:
    """Ma trận theo run: phát hiện và độ trễ (fault run), số báo động giả (run khỏe)."""
    columns = ["Slot", "Case", "Lần lặp", "Cao điểm"]
    columns += [f"{detector}" for detector in DETECTORS]
    table = Table(
        "e1-per-run",
        "E1 theo run: fault run ghi ✓/✗ phát hiện kèm độ trễ (giây); run khỏe ghi số báo động giả",
        columns,
        sources=[
            f"{SOURCE}: `runs[].detected`, `.detection_delay_seconds`, `.false_alarms`,"
            " `.inclusion_status`, `.exclusion_reasons`"
        ],
        notes=[
            "Lần lặp 2–4 của normal-mixed cùng kế hoạch phiên và lịch fault, chỉ khác seed;"
            " lần lặp 5 ở cao điểm healthy-spike (công bố trước điểm 14)."
            " Mô tả theo plan v0.4 tuần 20.",
            "Run không eligible ghi `bị loại` kèm lý do, không chấm.",
        ],
    )
    docs = {detector: _e1(art, detector) for detector in DETECTORS}
    positions = {detector: _slot_positions(doc) for detector, doc in docs.items()}
    for detector in DETECTORS[1:]:
        require(
            set(positions[detector]) == set(positions[DETECTORS[0]]),
            f"e1/{detector}.json: tập slot khác e1/{DETECTORS[0]}.json",
        )
        for slot_id, index in positions[detector].items():
            first = docs[DETECTORS[0]].value("runs", positions[DETECTORS[0]][slot_id], "run_id")
            require(
                docs[detector].value("runs", index, "run_id") == first,
                f"e1/{detector}.json: slot {slot_id} chấm run khác e1/{DETECTORS[0]}.json",
            )
    order = []
    for index, run in enumerate(docs[DETECTORS[0]].value("runs")):
        slot = art.slot_of(run.get("run_id"), slot_id=str(run["slot_id"]))
        case = slot.get("case")
        # Fault run theo case rồi lần lặp (2→5); run khỏe xếp cuối, theo profile rồi slot.
        key = (case is None, case or "", slot.get("repeat_index") or 0, slot.get("profile") or "")
        order.append((key, str(slot["slot_id"]), index, slot))
    for _key, slot_id, _index, slot in sorted(order, key=lambda item: item[:3]):
        case = slot.get("case")
        row = [
            label(slot_id),
            label(case if case is not None else f"khỏe ({slot.get('profile')})"),
            label(slot.get("repeat_index")),
            label("có" if slot.get("align_peak") else "không"),
        ]
        for detector in DETECTORS:
            doc = docs[detector]
            position = positions[detector][slot_id]
            run = doc.value("runs", position)
            if run.get("inclusion_status") != "eligible":
                reasons = ", ".join(run.get("exclusion_reasons") or []) or "không ghi lý do"
                row.append(derived(f"bị loại ({reasons})", "lý do", f"{doc.rel}#/runs/{position}"))
            elif case is None:
                row.append(cell("int", doc.get("runs", position, "false_alarms")))
            else:
                hit = doc.get("runs", position, "detected")
                lag = doc.get("runs", position, "detection_delay_seconds", default=None)
                row.append(
                    derived(
                        f"{cell('mark', hit).text} {cell('sec1', lag).text}",
                        "ghép",
                        hit.ref,
                        lag.ref,
                    )
                )
        table.add(row)
    return table


def denominators(art: Artifacts) -> Table:
    table = Table(
        "e1-denominators",
        "E1: mẫu số (protocol mục 20.6)",
        [
            "Detector",
            "Slot",
            "Run eligible",
            "Bị loại",
            "Loại theo lý do",
            "Quality",
            "Run bị thay",
            "K",
            "R theo case",
            "Version",
        ],
        sources=[
            f"{SOURCE}: `summary.n_slots`, `summary.eligible_run_ids`, `summary.excluded_count`,"
            " `summary.excluded_by_reason`, `summary.included_by_quality`,"
            " `summary.replaced_runs`, `summary.K`, `summary.R`, `detector_config_version`,"
            " `incident_config_version`"
        ],
        notes=["Loại theo lý do và run bị thay ghi `lý do/slot (số run): tên run`."],
    )
    for detector in DETECTORS:
        doc = _e1(art, detector)
        eligible = doc.get("summary", "eligible_run_ids")
        table.add(
            [
                label(detector),
                cell("int", doc.get("summary", "n_slots")),
                derived(str(len(eligible.value)), "đếm", eligible.ref),
                cell("int", doc.get("summary", "excluded_count")),
                cell("run_lists", doc.get("summary", "excluded_by_reason")),
                cell("counts", doc.get("summary", "included_by_quality")),
                cell("run_lists", doc.get("summary", "replaced_runs")),
                cell("int", doc.get("summary", "K")),
                cell("counts", doc.get("summary", "R")),
                derived(
                    ", ".join(
                        str(doc.value(key))
                        for key in ("detector_config_version", "incident_config_version")
                    ),
                    "ghép",
                    doc.get("detector_config_version").ref,
                    doc.get("incident_config_version").ref,
                ),
            ]
        )
    return table


TABLES = (pooled, healthy, per_case, delay, per_run, denominators)
