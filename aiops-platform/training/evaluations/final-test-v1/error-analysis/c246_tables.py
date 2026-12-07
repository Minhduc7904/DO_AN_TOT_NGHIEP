"""Bảng của error analysis C2, C4, C6 và các điều kiện suy giảm (task-03 tuần 21).

Chỉ dùng thư viện chuẩn. Đọc:
- `out/<đích>/<run>/<phương pháp>/<incident>.json` (`replay.py`, đã kiểm trùng prediction);
- `out/degradation-detector.json` (`degradation.py`);
- hạng và ứng viên xếp đầu trong `../rca/<điều kiện>/<phương pháp>.json`.

    python3 c246_tables.py                      # ghi out/c246-tables.md
    python3 c246_tables.py --check <tài liệu>   # bảng trong tài liệu phải trùng bảng sinh ra

Không tính chỉ số mới: chỉ chọn, sắp và định dạng giá trị đã có. Định dạng và phép kiểm dùng chung
với `c3_tables.py`.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from c3_tables import (
    FINAL,
    OUT,
    TableError,
    _read,
    artifact_row,
    code,
    components,
    matched,
    num,
    rank_of,
    table,
    values,
)

MARKER = re.compile(r"<!-- c246-table:([a-z0-9-]+) -->\n(.*?)<!-- /c246-table:\1 -->\n", re.S)
C4 = {
    "test-c4-normal-mixed-r2": "test-c4-normal-mixed-s3001-20261202t205807z",
    "test-c4-normal-mixed-r3": "test-c4-normal-mixed-s3002-20261203t011237z",
    "test-c4-normal-mixed-r4": "test-c4-normal-mixed-s3003-20261203t054856z",
    "test-c4-healthy-spike-r5": "test-c4-healthy-spike-s3004-20261202t153210z",
}
C6 = {
    "test-c6-normal-mixed-r2": "test-c6-normal-mixed-s3001-20261202t220113z",
    "test-c6-normal-mixed-r3": "test-c6-normal-mixed-s3002-20261203t021746z",
    "test-c6-normal-mixed-r4": "test-c6-normal-mixed-s3003-20261203t065726z",
    "test-c6-healthy-spike-r5": "test-c6-healthy-spike-s3004-20261202t172330z",
}
C2 = {
    "test-c2-normal-mixed-r2": "test-c2-normal-mixed-s3001-20261202t185200z",
    "test-c2-normal-mixed-r3": "test-c2-normal-mixed-s3002-20261202t230347z",
    "test-c2-normal-mixed-r4": "test-c2-normal-mixed-s3003-20261203t033850z",
    "test-c2-healthy-spike-r5": "test-c2-healthy-spike-s3004-20261202t114234z",
}
C3 = {
    "test-c3-normal-mixed-r2": "test-c3-normal-mixed-s3001-20261202t195552z",
    "test-c3-normal-mixed-r3": "test-c3-normal-mixed-s3002-20261203t000856z",
    "test-c3-normal-mixed-r4": "test-c3-normal-mixed-s3003-20261203t044250z",
    "test-c3-healthy-spike-r5": "test-c3-healthy-spike-s3004-20261202t133659z",
}
SLOT = {run: slot for group in (C2, C3, C4, C6) for slot, run in group.items()}
ROOT = {"C2": "course", "C4": "media", "C6": "identity"}
#: Dependency bị fault (C6 là pause của chính service, không có dependency).
FAULT_DEPENDENCY = {"C4": "media-minio", "C6": None}
C4_R2 = C4["test-c4-normal-mixed-r2"]
DEGRADED = ("rq4-trace-keep10", "rq4-drop-t", "rq4-drop-l")
#: `merge_gap_seconds`, `correlation_window_seconds` của `configs/incident-e1-v1.json`.
MERGE_GAP = 300.0
CORRELATION_WINDOW = 300.0
VALIDATION_C6 = "validation-c6-normal-mixed-s2001-20261123t213759z"


def _detector() -> dict[str, Any]:
    return _read(OUT / "degradation-detector.json")


def _run(data: dict[str, Any], run: str) -> dict[str, Any]:
    [row] = [item for item in data["runs"] if item["run_id"] == run]
    return row


def _slot(run: str, data: dict[str, Any]) -> str:
    if run not in SLOT:
        raise TableError(f"{run}: không có slot")
    return SLOT[run]


# --- Điểm 1: C4 r2 ------------------------------------------------------------------------------


def c4r2_incidents() -> str:
    data = _detector()
    row = _run(data, C4_R2)
    rows = []
    for condition, entry in row["conditions"].items():
        cells = []
        for item in entry["incidents"]:
            episodes = ", ".join(
                f"{code(e['service'])} {num(e['opened_s'], 0)}" for e in item["episodes"]
            )
            cells.append(
                f"{item['label']}: phát hiện {num(item['detected_s'], 0)}, "
                f"khóa đầu {code(item['first_key'])}; đợt (mở lúc): {episodes}"
            )
        rows.append([code(condition), "; ".join(cells) or "không có incident"])
    return table(
        "`test-c4-normal-mixed-r2`: incident `fused` theo điều kiện (giây tính từ `fault_start`)",
        ["Điều kiện", "Incident: nhãn, `detected_at`, khóa đầu; các đợt gộp vào incident"],
        rows,
        [
            "Nhãn của `rca/<điều kiện>/detection.json`: `tp`; `fp_before_fault` là incident có "
            "`detected_at` trước `fault_start`.",
            "Nguồn: `error-analysis/out/degradation-detector.json` (`incidents`).",
        ],
    )


def c4r2_gateway() -> str:
    data = _detector()
    row = _run(data, C4_R2)
    conditions = ("rq4-full", *DEGRADED)
    windows = [w["window_s"] for w in row["conditions"]["rq4-full"]["gateway_prefault"]]
    rows = []
    for index, start in enumerate(windows):
        cells = []
        for condition in conditions:
            w = row["conditions"][condition]["gateway_prefault"][index]
            if w["window_s"] != start:
                raise TableError(f"{condition}: cửa sổ gateway lệch nhau")
            parts = "/".join(num(w[m], 2) for m in ("metrics", "traces", "logs"))
            mark = " **vượt**" if w["flagged"] else ""
            cells.append(f"{num(w['score'], 2)} ({parts}){mark}")
        rows.append([num(start, 0), *cells])
    threshold = row["conditions"]["rq4-full"]["fault_windows"]["threshold"]
    return table(
        "`test-c4-normal-mixed-r2`: cửa sổ `gateway` trước fault, điểm `fused` (metric/trace/log)",
        ["Cửa sổ (giây từ `fault_start`)", *[code(c) for c in conditions]],
        rows,
        [
            f"Ngưỡng `fused` {num(threshold, 3)}. Điểm `fused` = trung bình có trọng số bằng nhau "
            "của điểm các modality có dữ liệu (`Fused.score`); `không` là modality không có dữ "
            "liệu trong cửa sổ.",
            "Nguồn: `gateway_prefault` của `error-analysis/out/degradation-detector.json`.",
        ],
    )


def _merge_branches(item: dict[str, Any], opened: float) -> list[str]:
    """Nhánh của `correlate` gộp một đợt mở lúc `opened` vào incident `item`, xét các đợt của
    incident mở trước nó: còn mở, `merge_gap` sau lúc kết thúc muộn nhất, cửa sổ tương quan sau
    `detected_at` của incident."""
    before = [e for e in item["episodes"] if e["opened_s"] < opened]
    ends = [e["resolved_s"] for e in before]
    branches = []
    if any(end is None for end in ends):
        branches.append("còn mở")
    # So theo mili giây: mốc trong file là giây lẻ, còn code so datetime đúng tới micro giây.
    elif ends and round(opened - max(ends), 3) <= MERGE_GAP:
        branches.append("merge_gap")
    if round(opened - item["detected_s"], 3) <= CORRELATION_WINDOW:
        branches.append("cửa sổ tương quan")
    return branches


def _max_score(windows: list[dict[str, Any]]) -> tuple[float | None, int]:
    scores = [w["score"] for w in windows if w["score"] is not None]
    return (max(scores) if scores else None, sum(1 for w in windows if w["flagged"]))


def prefault_fp() -> str:
    data = _detector()
    rows = []
    added: Counter = Counter()
    for row in data["runs"]:
        for condition, entry in row["conditions"].items():
            evidence = {w["incident_id"]: w for w in entry.get("prefault_windows", [])}
            for item in entry["incidents"]:
                if item["label"] != "fp_before_fault":
                    continue
                added[condition] += 1
                first = item["episodes"][0]
                later = [
                    e
                    for other in entry["incidents"]
                    for e in other["episodes"]
                    if e["opened_s"] is not None and e["opened_s"] >= 0
                ]
                fault_episode = min(later, key=lambda e: e["opened_s"]) if later else None
                merged = any(e["opened_s"] >= 0 for e in item["episodes"])
                branches = _merge_branches(item, fault_episode["opened_s"]) if fault_episode else []
                if merged != bool(branches):
                    raise TableError(f"{row['run_id']}/{condition}: gộp không theo `correlate`")
                windows = evidence[item["incident_id"]]
                full_max, full_flagged = _max_score(windows["full_windows"])
                cond_max, cond_flagged = _max_score(windows["condition_windows"])
                if full_flagged or not cond_flagged:
                    raise TableError(f"{row['run_id']}/{condition}: rq4-full cũng vượt")
                gap = (
                    fault_episode["opened_s"] - first["resolved_s"]
                    if fault_episode and first["resolved_s"] is not None
                    else None
                )
                rows.append(
                    [
                        _slot(row["run_id"], data),
                        code(condition),
                        f"{code(first['service'])}, {code(first['key'])}",
                        f"{num(full_max, 2)} → {num(cond_max, 2)} ({cond_flagged} cửa sổ vượt)",
                        f"{num(first['opened_s'], 0)}–{num(first['resolved_s'], 0)}",
                        num(fault_episode["opened_s"], 0) if fault_episode else "không",
                        num(gap, 0),
                        f"gộp ({', '.join(branches)}), fault thành FN"
                        if merged
                        else "tách, fault vẫn TP",
                    ]
                )
    for condition, n in added.items():
        fp = _fp(condition) - _fp("rq4-full")
        if n != fp:
            raise TableError(f"{condition}: {n} incident trước fault, FP tăng {fp}")
    return table(
        "Incident mở trước fault ở các điều kiện suy giảm",
        [
            "Run",
            "Điều kiện",
            "Đợt đầu: service, khóa",
            "Điểm `fused` lớn nhất của service trong 150 s tới lúc mở: `rq4-full` → điều kiện",
            "Đợt đầu: mở–kết thúc (giây)",
            "Đợt đầu tiên sau `fault_start` mở lúc",
            "Khoảng cách",
            "Kết quả",
        ],
        rows,
        [
            "`correlate` gộp một đợt vào incident trước nếu incident còn mở, hoặc đợt mở không quá "
            f"`merge_gap_seconds` ({num(MERGE_GAP, 0)} s) sau lúc kết thúc muộn nhất của incident, "
            f"hoặc không quá `correlation_window_seconds` ({num(CORRELATION_WINDOW, 0)} s) sau "
            "`detected_at` của incident. Script kiểm cột Kết quả khớp luật này, kiểm ở `rq4-full` "
            "không cửa sổ nào của service đó vượt trong cùng khoảng, và kiểm số incident trước "
            "fault của mỗi điều kiện bằng FP tăng so với `rq4-full` (`summary.pooled.fp` của "
            "`rca/<điều kiện>/detection.json`).",
            "Nguồn: `incidents`, `prefault_windows` của "
            "`error-analysis/out/degradation-detector.json`.",
        ],
    )


def _fp(condition: str) -> int:
    detection = _read(FINAL / "rca" / condition / "detection.json")
    return detection["summary"]["pooled"]["fp"]


# --- Điểm 2: drop-m ------------------------------------------------------------------------------


def dropm_detection() -> str:
    data = _detector()
    rows = []
    for row in sorted(data["runs"], key=lambda r: (r["case_id"], r["repeat_index"])):
        cells = [_slot(row["run_id"], data)]
        for condition in ("rq4-full", "rq4-drop-m"):
            w = row["conditions"][condition]["fault_windows"]
            keys = ", ".join(f"{code(k)} {n}" for k, n in w["top_keys"][:2]) or "không"
            cells.append(
                f"{w['flagged']} vượt, {w['silent']} im lặng; max {num(w['max_score'], 2)}; {keys}"
            )
        cells.append("có" if row["conditions"]["rq4-drop-m"]["matched_incident_id"] else "không")
        rows.append(cells)
    return table(
        "Cửa sổ `fused` trong khoảng fault: `rq4-full` so với `rq4-drop-m`",
        [
            "Run",
            "`rq4-full`: cửa sổ vượt, im lặng; điểm lớn nhất; khóa chính thường gặp",
            "`rq4-drop-m`: như cột trước",
            "Incident matched ở `rq4-drop-m`",
        ],
        rows,
        [
            "Cửa sổ có `window_start` trong `[fault_start, fault_end]`, mọi service, bỏ warmup.",
            "Nguồn: `fault_windows` của `error-analysis/out/degradation-detector.json`; incident "
            "matched: `rca/rq4-drop-m/detection.json`.",
        ],
    )


def _windows_summary(v: dict[str, Any]) -> str:
    seen = Counter(
        (w["service"], w["top_key"], w["attributed_to"])
        for w in v["windows"]
        if w["flagged"] or w["silent"]
    )
    return "; ".join(
        f"{n} {code(service)} {code(key)} → {code(owner) if owner else 'không quy'}"
        for (service, key, owner), n in sorted(seen.items())
    )


def dropm_engine() -> str:
    rows = []
    for slot, run in C6.items():
        for condition in ("rq4-full", "rq4-drop-m"):
            v = values(condition, run, "rca-engine", matched(condition, run))
            top = v["order"][0][0]
            cells = [
                code(slot),
                code(condition),
                f"{components(v['components']['identity'])}; "
                f"{num(v['combined_scores'].get('identity'))}",
                str(rank_of(v["order"], "identity")),
                "chính `identity`"
                if top == "identity"
                else f"{code(top)} {num(v['combined_scores'][top])} "
                f"({components(v['components'][top])})",
                _windows_summary(v),
            ]
            rows.append(cells)
    return table(
        "Engine ở C6: `rq4-full` so với `rq4-drop-m`",
        [
            "Slot",
            "Điều kiện",
            "`identity`: A, T, P, E, V; điểm",
            "Hạng `identity`",
            "Hạng 1 (nếu khác)",
            "Cửa sổ vượt hoặc im lặng trong cửa sổ phân tích của engine: số, service, `top_key` → "
            "candidate nhận",
        ],
        rows,
        [
            "Cửa sổ phân tích của engine kết thúc ở `detected_at`, nên chỉ gồm vài cửa sổ đầu của "
            "khoảng fault (bảng trước đếm cả khoảng fault).",
            "Nguồn: `components`, `combined_scores`, `order`, `windows` của "
            "`error-analysis/out/<điều kiện>/<run>/rca-engine/<incident>.json`.",
        ],
    )


def dropm_identity() -> str:
    data = _detector()
    rows = []
    for slot, run in C6.items():
        entry = _run(data, run)["conditions"]["rq4-drop-m"]
        [matched_item] = [
            i for i in entry["incidents"] if i["incident_id"] == entry["matched_incident_id"]
        ]
        flagged = entry["fault_windows"]["flagged_by_service"]
        rows.append(
            [
                code(slot),
                num(matched_item["detected_s"], 0),
                ", ".join(num(s, 0) for s in flagged.get("identity", [])) or "không",
                ", ".join(num(s, 0) for s in flagged.get("gateway", [])[:3]) + ", …",
            ]
        )
    return table(
        "`rq4-drop-m` ở C6: cửa sổ vượt của `identity` so với `detected_at` "
        "(giây từ `fault_start`)",
        [
            "Slot",
            "`detected_at` của incident matched",
            "Cửa sổ `identity` vượt (bắt đầu)",
            "Cửa sổ `gateway` vượt (3 cửa sổ đầu)",
        ],
        rows,
        [
            "Nguồn: `fault_windows.flagged_by_service`, `incidents` của "
            "`error-analysis/out/degradation-detector.json` (`rq4-drop-m`).",
        ],
    )


def simplerca_noise() -> str:
    data = _read(OUT / "simplerca-noise.json")
    rows = []
    for run in data["runs"]:
        if not run["noise_only"] and run["root_rank_before"] == run["root_rank_after"]:
            continue
        rows.append(
            [
                _slot(run["run_id"], _detector()),
                code(run["root"]),
                "; ".join(
                    f"{code(n['owner'])} {code(n['signal'] + '@' + n['entity'])} "
                    f"(`{n['trigger']!r}`)"
                    for n in run["noise_only"]
                ),
                ", ".join(code(s) for s in run["top3_before"])
                + " → "
                + ", ".join(code(s) for s in run["top3_after"]),
                f"{run['root_rank_before']} → {run['root_rank_after']}",
            ]
        )
    total = sum(r["metric_alerts"] for r in data["runs"])
    noise = sum(len(r["noise_only"]) for r in data["runs"])
    flips = [
        r["run_id"]
        for r in data["runs"]
        if (r["root_rank_before"] == 1) != (r["root_rank_after"] == 1)
    ]
    return table(
        "SimpleRCA (`rq4-full`): cảnh báo metric chỉ có do nhiễu dấu phẩy động",
        [
            "Run",
            "Root cause",
            "Cảnh báo chỉ do nhiễu: service, tín hiệu (giá trị kích hoạt)",
            "Top-3: ghi nhận → bỏ cảnh báo nhiễu",
            "Hạng root cause",
        ],
        rows,
        [
            f"{len(data['runs'])} fault run, {total} cảnh báo metric, {noise} cảnh báo chỉ do "
            f"nhiễu; số run đổi đúng/sai ở Top-1 khi bỏ chúng: {len(flips)}.",
            "Tính lại luật metric từ feature 30 s, không phải phát lại; mỗi cảnh báo đã ghi được "
            'kiểm khớp phép tính lại (cùng thực thể, cùng giá trị kích hoạt) trước khi so. "Chỉ do '
            f'nhiễu": không còn vượt khi thêm dung sai tương đối {data["tolerance"]:g}.',
            "Nguồn: `error-analysis/out/simplerca-noise.json` (`simplerca_noise.py`).",
        ],
    )


def simplerca_noise_e3() -> str:
    """Cùng phép tính của bảng trước, ở `rq4-full` và 6 điều kiện E3 (task-04, sau khi Bách chọn
    ghi nhiễu thành sai lệch đã đo, không chạy lại)."""
    data = _read(OUT / "simplerca-noise.json")
    rows = []
    for condition, runs in [("rq4-full", data["runs"]), *data["conditions"].items()]:
        before = [r["root_rank_before"] for r in runs]
        after = [r["root_rank_after"] for r in runs]
        top1 = sum((b == 1) != (a == 1) for b, a in zip(before, after, strict=True))
        top3 = sum((b <= 3) != (a <= 3) for b, a in zip(before, after, strict=True))
        leader = [r for r in runs if r["top3_before"][0] != r["top3_after"][0]]
        # Ghi chú "cả hai service đều không phải root cause" là điều kiện dừng.
        if any(r["root"] in (r["top3_before"][0], r["top3_after"][0]) for r in leader):
            raise TableError(f"{condition}: đổi service hạng 1 có root cause")
        if condition == "rq4-drop-m" and any(r["metric_alerts"] for r in runs):
            raise TableError("rq4-drop-m: có cảnh báo metric")
        changed = [
            f"{_slot(r['run_id'], {})} {r['root_rank_before']} → {r['root_rank_after']}"
            for r in runs
            if r["root_rank_before"] != r["root_rank_after"]
        ]
        rows.append(
            [
                code(condition),
                str(len(runs)),
                str(sum(r["metric_alerts"] for r in runs)),
                str(sum(len(r["noise_only"]) for r in runs)),
                str(top1),
                str(top3),
                str(len(leader)),
                "; ".join(changed) or "không",
            ]
        )
    return table(
        "SimpleRCA: ảnh hưởng của nhiễu dấu phẩy động theo điều kiện E2, E3",
        [
            "Điều kiện",
            "Fault run có incident matched",
            "Cảnh báo metric",
            "Chỉ do nhiễu",
            "Run đổi đúng/sai Top-1",
            "Run đổi đúng/sai Top-3",
            "Run đổi service hạng 1",
            "Hạng root cause: trước → sau khi bỏ nhiễu",
        ],
        rows,
        [
            "Cùng phép tính và dung sai với bảng trước. Run không có incident matched là miss ở "
            "mọi phương pháp (end-to-end), không có cảnh báo để xét; `rq4-drop-m` không có "
            "feature metric nên không có cảnh báo metric.",
            "Run đổi service hạng 1: service xếp đầu khác đi khi bỏ nhiễu; ở mọi run như vậy cả "
            "hai service đều không phải root cause (cột đổi đúng/sai Top-1).",
            "Nguồn: `runs`, `conditions` của `error-analysis/out/simplerca-noise.json` "
            "(`simplerca_noise.py`); cảnh báo đã ghi: `error-analysis/out/<điều kiện>/<run>/"
            "simplerca/<incident>.json`.",
        ],
    )


# --- Điểm 3: base-manual-auto ở C6 ---------------------------------------------------------------


def manual_c6() -> str:
    rows = []
    for condition in ("rq4-full", "rq4-drop-m", "rq4-drop-t"):
        cells = []
        for run in C6.values():
            v = values(condition, run, "base-manual-auto", matched(condition, run))
            row = artifact_row(condition, "base-manual-auto", run)
            top = row["candidate_ranking"][0]
            if v["fallback"]:
                panel = v["dashboard_metric"]
                shown = {
                    s: m[panel]
                    for s, m in v["dashboard"].items()
                    if m[panel] is not None and s in row["candidate_ranking"]
                }
                lead = sorted(shown, key=lambda s: -shown[s])[:2]
                if lead[0] != top:
                    raise TableError(f"{condition}/{run}: dashboard dẫn đầu khác hạng 1")
                if "identity" not in lead:
                    lead.append("identity")
                how = f"0 trace lỗi/chậm → `{panel}`: " + ", ".join(
                    f"{code(s)} {num(shown.get(s), 4)}" for s in lead
                )
            else:
                spans = Counter(
                    (t["conclusion_span"] or {}).get("dependency_identity")
                    for t in v["examined_traces"]
                )
                how = f"{v['flagged_traces']} trace lỗi/chậm; span kết luận " + ", ".join(
                    f"{code(k)} {n}" for k, n in spans.items()
                )
                how += "; phiếu " + ", ".join(f"{code(c)} {n}" for c, n in v["votes"].items())
            cells.append(f"{how}; hạng 1 {code(top)}")
        rows.append([code(condition), *cells])
    return table(
        "`base-manual-auto` ở C6 theo điều kiện",
        ["Điều kiện", *[code(slot) for slot in C6]],
        rows,
        [
            "Panel dashboard: `error_ratio` nếu có candidate có tỉ lệ lỗi > 0, không thì "
            "`p95_seconds` (`dashboard_metric` của `rca/manual.py`); chỉ xét candidate.",
            "Nguồn: `examined_traces`, `votes`, `fallback`, `dashboard`, `dashboard_metric` của "
            "`error-analysis/out/<điều kiện>/<run>/base-manual-auto/<incident>.json`; hạng 1: "
            "`rca/<điều kiện>/base-manual-auto.json`.",
        ],
    )


# --- Điểm 4: SimpleRCA và BARO ở C4, C6 ---------------------------------------------------------


def simplerca_c4_c6() -> str:
    rows = []
    for case, group in (("C4", C4), ("C6", C6)):
        root = ROOT[case]
        for slot, run in group.items():
            v = values("rq4-full", run, "simplerca", matched("rq4-full", run))
            row = artifact_row("rq4-full", "simplerca", run)
            alerts = {service: len(items) for service, items in v["alerts"].items()}
            top = row["candidate_ranking"][:3]
            mine = sorted({f"{a['signal']}@{a.get('entity')}" for a in v["alerts"].get(root, [])})
            rows.append(
                [
                    slot,
                    code(root),
                    str(row["predicted_rank"]),
                    ", ".join(f"{code(s)} {alerts.get(s, 0)}" for s in top),
                    f"{alerts.get(root, 0)}: " + ", ".join(code(m) for m in mine),
                    ", ".join(f"{code(s)} {n}" for s, n in sorted(v["error_log_counts"].items()))
                    or "không",
                ]
            )
    return table(
        "SimpleRCA ở C4, C6 (`rq4-full`): số cảnh báo theo service",
        [
            "Slot",
            "Root cause",
            "Hạng root cause",
            "Top-3 (số cảnh báo)",
            "Cảnh báo của root cause",
            "Số log lỗi theo service",
        ],
        rows,
        [
            "Điểm SimpleRCA = số cảnh báo; `gateway` không là candidate.",
            "Nguồn: `alerts`, `error_log_counts` của `error-analysis/out/rq4-full/<run>/simplerca/"
            "<incident>.json`; hạng: `rca/rq4-full/simplerca.json`.",
        ],
    )


def simplerca_minio() -> str:
    """Luật metric của SimpleRCA: chuỗi không có giá trị ở đoạn tham chiếu thì không cảnh báo."""
    data = _detector()
    rows = []
    for slot, run in C4.items():
        v = values("rq4-full", run, "simplerca", matched("rq4-full", run))
        spans = v["windows"]
        start = _run(data, run)["fault_start"]
        ref = (
            _offset_of(spans["reference_start"], start),
            _offset_of(spans["reference_end"], start),
        )
        ana = (_offset_of(spans["analysis_start"], start), _offset_of(spans["end"], start))
        cells = [slot, f"{num(ref[0], 0)}–{num(ref[1], 0)}", f"{num(ana[0], 0)}–{num(ana[1], 0)}"]
        for caller, dependency in (("media", "media-minio"), ("media-worker", "media-minio")):
            rows_edge = [
                w
                for w in _run(data, run)["minio_edges"]
                if (w["caller"], w["dependency"]) == (caller, dependency)
            ]
            in_ref = [
                w for w in rows_edge if ref[0] <= w["window_s"] and w["window_s"] + 30 <= ref[1]
            ]
            in_ana = [
                w for w in rows_edge if ana[0] <= w["window_s"] and w["window_s"] + 30 <= ana[1]
            ]
            with_ref = [w for w in in_ref if w["duration_p95"] is not None]
            with_ana = [w for w in in_ana if w["duration_p95"] is not None]
            hits = [
                a
                for a in v["alerts"].get(caller, [])
                if a.get("table") == "edge_windows"
                and a.get("entity") == f"{caller}|{dependency}"
                and a["signal"] == "duration_p95"
            ]
            alerted = bool(hits)
            if alerted and not (with_ref and with_ana):
                raise TableError(f"{run}: cảnh báo {caller}|{dependency} khi thiếu dữ liệu")
            ref_values = _distinct(with_ref)
            ana_values = _distinct(with_ana)
            cells.append(
                f"tham chiếu {len(with_ref)}/{len(in_ref)} cửa sổ có giá trị"
                + (f" ({ref_values} s)" if ref_values else "")
                + f"; phân tích {len(with_ana)}/{len(in_ana)}"
                + (f" ({ana_values} s)" if ana_values else "")
                + (
                    f"; cảnh báo `duration_p95` kích hoạt ở `{hits[0]['value']!r}` s"
                    if alerted
                    else "; không có cảnh báo `duration_p95`"
                )
            )
        rows.append(cells)
    return table(
        "SimpleRCA ở C4: dữ liệu `duration_p95` của cạnh tới `media-minio` trong hai đoạn",
        [
            "Slot",
            "Đoạn tham chiếu (giây từ `fault_start`)",
            "Cửa sổ phân tích",
            "`media → media-minio`",
            "`media-worker → media-minio`",
        ],
        rows,
        [
            "Cửa sổ 30 s nằm trọn trong đoạn; giá trị là `duration_p95` khác nhau của các cửa sổ "
            "có lời gọi. Cảnh báo ghi giá trị của cửa sổ phân tích đầu tiên vượt luật, ở thực thể "
            "đầu tiên (theo thứ tự) của (owner, bảng, cột) vượt luật. Luật metric của SimpleRCA "
            "không cảnh báo chuỗi không có giá trị ở đoạn "
            "tham chiếu hoặc ở cửa sổ phân tích (`rules.metric` của `configs/simplerca-v1.json`); "
            "script kiểm không có cảnh báo nào khi thiếu dữ liệu.",
            "Nguồn: `minio_edges` của `error-analysis/out/degradation-detector.json` (bảng "
            "`edge_windows` của feature 30 s); đoạn và cảnh báo: `windows`, `alerts` của "
            "`error-analysis/out/rq4-full/<run>/simplerca/<incident>.json`.",
        ],
    )


def _distinct(windows: list[dict[str, Any]]) -> str:
    """Các giá trị `duration_p95` khác nhau sau khi làm tròn 3 chữ số, tăng dần."""
    return ", ".join(sorted({num(w["duration_p95"], 3) for w in windows}, key=_number))


def _number(text: str) -> float:
    return float(text.replace(",", ".").replace("−", "-"))


def _offset_of(moment: str, start: str) -> float:
    def parse(text: str) -> datetime:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))

    return round((parse(moment) - parse(start)).total_seconds(), 3)


def baro_c4_c6() -> str:
    rows = []
    for case, group in (("C4", C4), ("C6", C6)):
        root = ROOT[case]
        for slot, run in group.items():
            v = values("rq4-full", run, "baro", matched("rq4-full", run))
            row = artifact_row("rq4-full", "baro", run)
            scores = sorted(v["metric_scores"].items(), key=lambda item: -item[1])
            mine = [(c, s) for c, s in scores if c.split("_", 1)[0] == root][:3]
            dependency = FAULT_DEPENDENCY[case]
            if dependency is None:
                fault_columns = "(không có dependency)"
            else:
                fault_columns = "; ".join(
                    f"{code(c)} {num(s, 2)}" for c, s in scores if c.endswith(f"@{dependency}")
                )
            rows.append(
                [
                    slot,
                    code(root),
                    str(row["predicted_rank"]),
                    "; ".join(f"{code(c)} {num(s, 1)}" for c, s in scores[:3]),
                    "; ".join(f"{code(c)} {num(s, 2)}" for c, s in mine) or "không",
                    fault_columns or "không có",
                ]
            )
    return table(
        "BARO ở C4, C6 (`rq4-full`): cột metric có điểm cao nhất",
        [
            "Slot",
            "Root cause",
            "Hạng root cause",
            "3 cột điểm cao nhất",
            "3 cột cao nhất của root cause",
            "Cột của dependency bị fault",
        ],
        rows,
        [
            "Điểm service của BARO là điểm cao nhất trong các cột của service.",
            "Nguồn: `metric_scores` của `error-analysis/out/rq4-full/<run>/baro/<incident>.json`; "
            "hạng: `rca/rq4-full/baro.json`.",
        ],
    )


# --- Điểm 5: P của C6 ở validation ---------------------------------------------------------------


def validation_p() -> str:
    [path] = (OUT / "validation" / VALIDATION_C6 / "rca-engine").glob("inc-*.json")
    cases = [
        ("validation C6", "validation", VALIDATION_C6, path.stem),
        (
            "test-c6-normal-mixed-r2",
            "rq4-full",
            C6["test-c6-normal-mixed-r2"],
            matched("rq4-full", C6["test-c6-normal-mixed-r2"]),
        ),
    ]
    rows = []
    for label, target, run, incident in cases:
        v = values(target, run, "rca-engine", incident)
        symptoms = "; ".join(
            f"{code(s)} a {num(x['a'], 3)}, onset {x['onset'][11:19]}"
            for s, x in v["symptoms"].items()
        )
        explained = "; ".join(
            f"{code(s)}: {num(e['value'], 2)} qua {e['edge_types'][0]}"
            for s, e in v["explanations"].get("identity", {}).items()
        )
        arcs = sorted(
            a["type"]
            for a in v["explaining_arcs"]
            if (a["source"], a["target"]) == ("identity", "gateway")
        )
        edges = sorted(
            f"{e['type']} ({'quan sát' if e['observed'] else 'thiết kế'})"
            for e in v["graph_edges"]
            if (e["source"], e["target"]) == ("gateway", "identity")
        )
        tolerance = v["path_consistency"]["tolerance_seconds"]
        rows.append(
            [
                label,
                symptoms,
                v["onsets"]["identity"][11:19],
                explained,
                ", ".join(edges),
                ", ".join(f"{a} {num(tolerance[a], 0)} s" for a in arcs),
                num(v["components"]["identity"]["P"], 2),
            ]
        )
    return table(
        "P(`identity`) ở C6: run validation so với run test của case study (`rq4-full`)",
        [
            "Run",
            "Triệu chứng: a(u), onset",
            "Onset `identity`",
            "Đường tốt nhất từ `identity`: giá trị, loại mũi tên",
            "Cạnh `gateway → identity` trong graph",
            "Mũi tên `identity → gateway`: dung sai",
            "P(`identity`)",
        ],
        rows,
        [
            "Validation phát lại bằng code `599f9a0`, trùng prediction sinh tại `2459c5c`.",
            "Nguồn: `symptoms`, `onsets`, `explanations`, `graph_edges`, `explaining_arcs`, "
            "`path_consistency`, `components` của `error-analysis/out/<đích>/<run>/rca-engine/"
            "<incident>.json`.",
        ],
    )


# --- Điểm 6: C2 ----------------------------------------------------------------------------------


def c2() -> str:
    data = _detector()
    rows = []
    for slot, run in C2.items():
        v = values("rq4-full", run, "rca-engine", matched("rq4-full", run))
        m = values("rq4-full", run, "base-manual-auto", matched("rq4-full", run))
        first, second = v["order"][0], v["order"][1]
        evidence = v["evidence"][first[0]]
        delay = _run(data, run)["conditions"]["rq4-full"]["detection_delay_s"]
        rows.append(
            [
                slot,
                num(delay, 1),
                f"{code(first[0])} {num(first[1])} ({components(v['components'][first[0]])})",
                f"{code(second[0])} {num(second[1])}",
                f"{code(evidence['mechanism'])}, {code(evidence['component'])}",
                ", ".join(code(s) for s in v["symptoms"]),
                ", ".join(f"{code(c)} {n}" for c, n in m["votes"].items()),
            ]
        )
    return table(
        "C2 ở `rq4-full`: engine và `base-manual-auto`",
        [
            "Slot",
            "Độ trễ (s)",
            "Engine hạng 1 (A, T, P, E, V)",
            "Hạng 2",
            "Mechanism, component",
            "Triệu chứng",
            "Phiếu `base-manual-auto`",
        ],
        rows,
        [
            "Nguồn: `error-analysis/out/rq4-full/<run>/{rca-engine,base-manual-auto}/"
            "<incident>.json`; độ trễ: `detection_delay_s` của `degradation-detector.json`.",
        ],
    )


BUILDERS = {
    "c4r2-incidents": c4r2_incidents,
    "c4r2-gateway": c4r2_gateway,
    "prefault-fp": prefault_fp,
    "dropm-detection": dropm_detection,
    "dropm-engine": dropm_engine,
    "dropm-identity": dropm_identity,
    "manual-c6": manual_c6,
    "simplerca": simplerca_c4_c6,
    "simplerca-minio": simplerca_minio,
    "simplerca-noise": simplerca_noise,
    "simplerca-noise-e3": simplerca_noise_e3,
    "baro": baro_c4_c6,
    "validation-p": validation_p,
    "c2": c2,
}


def build() -> dict[str, str]:
    return {name: builder() for name, builder in BUILDERS.items()}


def render(tables: dict[str, str]) -> str:
    return "".join(
        f"<!-- c246-table:{name} -->\n{text}<!-- /c246-table:{name} -->\n\n"
        for name, text in tables.items()
    )


def check(document: Path, tables: dict[str, str]) -> list[str]:
    found = {name: body for name, body in MARKER.findall(document.read_text("utf-8"))}
    problems = [f"{name}: thiếu trong tài liệu" for name in tables if name not in found]
    problems += [f"{name}: không có trong script" for name in found if name not in tables]
    problems += [
        f"{name}: khác bảng sinh ra"
        for name, body in found.items()
        if name in tables and body != tables[name]
    ]
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", type=Path, help="tài liệu cần kiểm")
    args = parser.parse_args()
    try:
        tables = build()
    except TableError as error:
        print(f"Lỗi: {error}", file=sys.stderr)
        return 1
    if args.check:
        problems = check(args.check, tables)
        print(json.dumps({"tables": len(tables), "problems": problems}, ensure_ascii=False))
        return 1 if problems else 0
    (OUT / "c246-tables.md").write_text(render(tables), encoding="utf-8")
    print(json.dumps({"written": "out/c246-tables.md", "tables": len(tables)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
