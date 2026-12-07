"""Bảng của error analysis C3 (task-02 tuần 21), sinh từ giá trị trung gian đã phát lại.

Chỉ dùng thư viện chuẩn. Đọc:
- `out/<đích>/<run>/<phương pháp>/<incident>.json` (`replay.py`, đã kiểm trùng prediction);
- `out/c3-detection-delay.json` (`c3_delay.py`);
- hạng của `ai` và ứng viên xếp đầu trong `../rca/<điều kiện>/<phương pháp>.json` (artifact E2–E5).

    python3 c3_tables.py                      # ghi out/c3-tables.md
    python3 c3_tables.py --check <tài liệu>   # bảng trong tài liệu phải trùng bảng sinh ra

Không tính chỉ số mới: chỉ chọn, sắp và định dạng giá trị đã có.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
FINAL = HERE.parent
OUT = HERE / "out"
ROOT = "ai"
WORKER = "ai-worker"
SLOTS = {
    "test-c3-normal-mixed-r2": "test-c3-normal-mixed-s3001-20261202t195552z",
    "test-c3-normal-mixed-r3": "test-c3-normal-mixed-s3002-20261203t000856z",
    "test-c3-normal-mixed-r4": "test-c3-normal-mixed-s3003-20261203t044250z",
    "test-c3-healthy-spike-r5": "test-c3-healthy-spike-s3004-20261202t133659z",
}
VALIDATION = "validation-c3-normal-mixed-s2001-20261123t193231z"
ENGINE_TARGETS = (
    "rq4-full",
    "e5-no-graph",
    "e5-evidence-m",
    "e5-evidence-mt",
    "rq4-trace-keep50",
    "rq4-trace-keep10",
    "rq4-drop-t",
)
MANUAL_TARGETS = ("rq4-full", "rq4-trace-keep50", "rq4-trace-keep10", "rq4-drop-t")
MARKER = re.compile(r"<!-- c3-table:([a-z0-9-]+) -->\n(.*?)<!-- /c3-table:\1 -->\n", re.S)


class TableError(Exception):
    pass


# --- Đọc --------------------------------------------------------------------------------------


def _read(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise TableError(f"Thiếu {path.relative_to(FINAL)}: chạy replay.py/c3_delay.py trước")
    return json.loads(path.read_text("utf-8"))


def artifact_row(condition: str, method: str, run: str) -> dict[str, Any]:
    data = _read(FINAL / "rca" / condition / f"{method}.json")
    [row] = [item for item in data["runs"] if item["run_id"] == run]
    return row


def values(target: str, run: str, method: str, incident: str) -> dict[str, Any]:
    doc = _read(OUT / target / run / method / f"{incident}.json")
    lineage = doc["lineage"]
    if (
        lineage["analysis_code_commit"] != "599f9a08f1ee998ffcf60f830a30b72f5c905fc0"
        or lineage.get("analysis_code_dirty") is not False
    ):
        raise TableError(f"{target}/{run}/{method}: không phải phát lại bằng code freeze sạch")
    return doc["values"]


def matched(condition: str, run: str) -> str:
    """Incident matched của điều kiện (artifact RCA của chính điều kiện đó)."""
    incident = artifact_row(condition, "rca-engine", run)["matched_incident_id"]
    if incident is None:
        raise TableError(f"{condition}/{run}: không có incident matched")
    return incident


def validation_incident() -> str:
    [path] = (OUT / "validation" / VALIDATION / "rca-engine").glob("inc-*.json")
    return path.stem


# --- Định dạng ---------------------------------------------------------------------------------


def num(value: Any, digits: int = 3) -> str:
    if value is None:
        return "không"
    if isinstance(value, str):
        return value
    return f"{value:.{digits}f}".replace(".", ",").replace("-", "−")


def code(text: str) -> str:
    return "`" + text.replace("|", "\\|") + "`"


def table(title: str, header: list[str], rows: list[list[str]], notes: list[str]) -> str:
    lines = [f"**{title}**", "", "| " + " | ".join(header) + " |"]
    lines.append("| " + " | ".join("---" for _ in header) + " |")
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    lines.append("")
    lines += [f"- {note}" for note in notes]
    return "\n".join(lines) + "\n"


def components(entry: dict[str, Any]) -> str:
    return ", ".join(f"{key} {num(entry[key], 2)}" for key in ("A", "T", "P", "E", "V"))


def rank_of(order: list[list[Any]], service: str) -> int:
    return [item[0] for item in order].index(service) + 1


# --- Bảng ---------------------------------------------------------------------------------------


def engine_full() -> str:
    rows = []
    cases = [(slot, "rq4-full", run, matched("rq4-full", run)) for slot, run in SLOTS.items()]
    cases.append(("validation C3", "validation", VALIDATION, validation_incident()))
    for label, target, run, incident in cases:
        v = values(target, run, "rca-engine", incident)
        seen = Counter(
            (w["service"], w["top_key"], w["attributed_to"])
            for w in v["windows"]
            if w["flagged"] or w["silent"]
        )
        windows = "; ".join(
            f"{n} ở {code(service)}, {code(key)} → {code(owner or service)}"
            for (service, key, owner), n in sorted(seen.items())
        )
        rows.append(
            [
                label,
                windows,
                components(v["components"][ROOT]),
                num(v["combined_scores"][ROOT]),
                components(v["components"][WORKER]),
                num(v["combined_scores"][WORKER]),
                str(rank_of(v["order"], ROOT)),
            ]
        )
    return table(
        "Engine ở `rq4-full`: cửa sổ vượt ngưỡng và thành phần điểm của `ai`, `ai-worker`",
        [
            "Run",
            "Cửa sổ vượt ngưỡng hoặc im lặng: service, `top_key` → candidate nhận",
            "`ai`: A, T, P, E, V",
            "Điểm `ai`",
            "`ai-worker`: A, T, P, E, V",
            "Điểm `ai-worker`",
            "Hạng `ai`",
        ],
        rows,
        [
            "Điểm = 0,3·A + 0,2·T + 0,2·P + 0,2·E + 0,1·V (cờ của `rca-engine.v1`); "
            "thành phần làm tròn 2 chữ số, điểm 3 chữ số.",
            "Nguồn: `error-analysis/out/<đích>/<run>/rca-engine/<incident>.json` (`windows`, "
            "`components`, `combined_scores`, `order`); validation: run "
            f"`{VALIDATION}`.",
        ],
    )


def ai_evidence() -> str:
    rows = []
    for slot, run in SLOTS.items():
        v = values("rq4-full", run, "rca-engine", matched("rq4-full", run))
        pool = v["evidence_pool"]
        metrics = "; ".join(
            f"{code(m['signal'] + '@' + m['entity'])} (bên báo {code(m['reporter'])}, "
            f"z {num(m['z'], 1)})"
            for m in sorted(pool["metrics"].get(ROOT, []), key=lambda m: -m["z"])
        )
        traces = "; ".join(
            f"span {g['key'][1]} của {code(g['key'][0])} tới {code(g['key'][2])}: "
            f"{g['traces']} trace"
            for g in pool["trace_groups"].get(ROOT, [])
        )
        if pool["log_groups"].get(ROOT):
            raise TableError(f"{slot}: có nhóm log quy về ai, ghi chú bảng sai")
        evidence = v["evidence"][ROOT]
        support = ", ".join(f"{k} {num(s, 2)}" for k, s in evidence["support"].items())
        rows.append(
            [
                slot,
                metrics or "không",
                traces or "không",
                support,
                f"{code(evidence['mechanism'])}, {code(evidence['dependency_identity'])}",
            ]
        )
    return table(
        "Evidence của `ai` ở `rq4-full` (kho evidence trước khi chọn)",
        [
            "Slot",
            "Metric vượt ngưỡng quy về `ai` (khóa, bên báo, z)",
            "Nhóm trace quy về `ai`",
            "Support theo modality",
            "Mechanism, dependency",
        ],
        rows,
        [
            "Không có nhóm log nào quy về `ai` ở 4 run.",
            "Nguồn: `evidence_pool`, `evidence` của `error-analysis/out/rq4-full/<run>/rca-engine/"
            "<incident>.json`.",
        ],
    )


def _p_cell(v: dict[str, Any]) -> str:
    found = v["explanations"].get(ROOT, {}).get(WORKER)
    if found is not None:
        return f"{num(v['components'][ROOT]['P'], 2)} (mũi tên {found['edge_types'][0]})"
    note = v["component_notes"].get("P", "")
    return f"{num(v['components'][ROOT]['P'], 2)} ({note.split(' (')[0]})"


def engine_variants() -> str:
    rows = []
    fixed: dict[str, set[tuple[Any, ...]]] = {}
    for target in ENGINE_TARGETS:
        cells = []
        for run in SLOTS.values():
            v = values(target, run, "rca-engine", matched(target, run))
            root, worker = v["components"][ROOT], v["components"][WORKER]
            fixed.setdefault(run, set()).add(
                (
                    root["A"] < 0.01,
                    root["T"],
                    root["E"],
                    worker["A"],
                    worker["E"],
                    worker["P"] or 0.0,
                    worker["T"],
                )
            )
            cells.append(
                f"P {_p_cell(v)}; V {num(v['components'][ROOT]['V'], 2)}; "
                f"{num(v['combined_scores'][ROOT])} so với {num(v['combined_scores'][WORKER])}; "
                f"hạng {rank_of(v['order'], ROOT)}"
            )
        rows.append([code(target), *cells])
    changed = [run for run, seen in fixed.items() if len(seen) != 1]
    if changed:
        raise TableError(
            f"A, T, E của ai hoặc A, T, E, P của ai-worker đổi giữa các đích: {changed}"
        )
    return table(
        "Engine theo đích: P và V của `ai`, điểm `ai` so với `ai-worker`, hạng `ai`",
        ["Đích", *[code(slot) for slot in SLOTS]],
        rows,
        [
            "Ở từng run, giữa các đích: A(`ai`) luôn dưới 0,01; T, E của `ai` và A, T, E của "
            "`ai-worker` không đổi; P(`ai-worker`) bằng 0 hoặc không tính được (script kiểm; giá "
            "trị ở bảng trước). Chỉ ghi phần đổi. P = 0 hoặc không tính được thì góp 0.",
            "`e5-evidence-mt`: bỏ log khỏi evidence, giữ metric và trace.",
            "Ở `rq4-trace-keep10` và `rq4-drop-t`, `test-c3-normal-mixed-r4` có incident matched "
            "khác `rq4-full` (incident của artifact suy giảm).",
            "Nguồn: `error-analysis/out/<đích>/<run>/rca-engine/<incident>.json`.",
        ],
    )


def async_edge() -> str:
    rows = []
    for target in ("rq4-full", "rq4-trace-keep50", "rq4-trace-keep10"):
        cells = []
        for run in SLOTS.values():
            v = values(target, run, "rca-engine", matched(target, run))
            edges = [
                e
                for e in v["graph_edges"]
                if (e["source"], e["target"], e["type"]) == (ROOT, WORKER, "async")
            ]
            if len(edges) > 1:
                raise TableError(f"{target}/{run}: nhiều cạnh async ai → ai-worker")
            cells.append(
                f"{edges[0]['trace_calls']} trace" if edges and edges[0]["observed"] else "không có"
            )
        rows.append([code(target), *cells])
    return table(
        "Cạnh async `ai → ai-worker` trong graph engine dựng cho incident matched",
        ["Điều kiện", *[code(slot) for slot in SLOTS]],
        rows,
        [
            "Graph dựng từ span trong 600 s trước `detected_at`; `trace_calls` là số trace "
            "quan sát được cạnh. `explaining_arcs` chỉ dùng cạnh async đã quan sát; không có cạnh "
            "thì đường giải thích dùng cạnh thiết kế shared-resource `ai ↔ ai-worker` (prior 0,3).",
            "Nguồn: `graph_edges` (`observed`, `trace_calls`) của "
            "`error-analysis/out/<điều kiện>/<run>/rca-engine/<incident>.json`.",
        ],
    )


def manual() -> str:
    rows = []
    durations: list[float] = []
    for target in MANUAL_TARGETS:
        cells = []
        for run in SLOTS.values():
            v = values(target, run, "base-manual-auto", matched(target, run))
            row = artifact_row(target, "base-manual-auto", run)
            for trace in v["examined_traces"]:
                span = trace["conclusion_span"] or {}
                if (
                    span.get("service_name"),
                    span.get("span_kind"),
                    span.get("dependency_identity"),
                ) != (WORKER, "client", "ai-llm-provider") or trace["voted_for"] != ROOT:
                    raise TableError(f"{target}/{run}: trace {trace['trace_id']} kết luận khác")
                durations.append(span["duration_ms"] / 1000)
            top = row["candidate_ranking"][0]
            if v["fallback"]:
                panel = v["dashboard_metric"]
                shown = {
                    s: m[panel]
                    for s, m in v["dashboard"].items()
                    if m[panel] is not None and s in row["candidate_ranking"]
                }
                lead = max(shown, key=lambda s: shown[s])
                if lead != top:
                    raise TableError(f"{target}/{run}: dashboard dẫn đầu {lead}, hạng 1 {top}")
                how = (
                    f"0 trace lỗi/chậm → dashboard `{panel}` ({code(lead)} "
                    f"{num(shown[lead])}, {code(ROOT)} {num(shown.get(ROOT))})"
                )
            else:
                read = len(v["examined_traces"])
                how = f"{v['flagged_traces']} trace lỗi/chậm, đọc {read}, phiếu " + ", ".join(
                    f"{code(c)} {n}" for c, n in sorted(v["votes"].items())
                )
            cells.append(f"{how}; hạng 1 {code(top)}; hạng `ai` {row['predicted_rank']}")
        rows.append([code(target), *cells])
    return table(
        "`base-manual-auto` theo điều kiện: trace đã đọc, phiếu và hạng",
        ["Điều kiện", *[code(slot) for slot in SLOTS]],
        rows,
        [
            "Mọi trace đã đọc có span kết luận là span CLIENT của `ai-worker` tới "
            f"`ai-llm-provider` (dài {num(min(durations), 1)}–{num(max(durations), 1)} s), "
            "phiếu cho `ai` theo owner-map (script kiểm).",
            "Nguồn: `examined_traces`, `votes`, `fallback`, `dashboard_metric` của "
            "`error-analysis/out/<điều kiện>/<run>/base-manual-auto/<incident>.json`; hạng: "
            "`runs[].candidate_ranking`, `.predicted_rank` của "
            "`rca/<điều kiện>/base-manual-auto.json`.",
        ],
    )


def _spans(values_s: list[float]) -> str:
    return ", ".join(num(x, 0) for x in values_s)


def delay() -> str:
    data = _read(OUT / "c3-detection-delay.json")
    rows = []
    for run in data["runs"]:
        calls = "; ".join(
            f"{num(c['start_s'], 0)}–{num(c['end_s'], 0)} ({c['trace'][:4]})"
            for c in run["llm_calls"]
        )
        rows.append(
            [
                run["label"],
                f"{run['workload_seed']}; {num(run['fault_after_workload_start_s'], 0)}",
                f"{num(run['first_job_after_workload_start_s'], 0)} ({run['first_job_session']})",
                num(run["detection_delay_s"], 1),
                _spans([p["at_s"] for p in run["ai_job_posts"]]),
                calls,
                _spans(run["flagged_windows_s"]),
                num(run["first_symptom_window_s"], 0),
            ]
        )
    return table(
        "Dòng thời gian phát hiện C3 (giây tính từ `fault_start`, tới `detected_at`)",
        [
            "Run",
            "Seed; `fault_start` sau `workload_start`",
            "Job AI đầu tiên của run: giây sau `workload_start` (phiên)",
            "Độ trễ",
            "Job AI tạo tới `detected_at` (`POST …/ai-jobs`)",
            "Lời gọi `ai-llm-provider`: bắt đầu–kết thúc (trace)",
            "Cửa sổ `ai-worker` vượt ngưỡng với khóa của incident (bắt đầu)",
            "Cửa sổ đầu của chuỗi mở incident",
        ],
        rows,
        [
            f"Khóa: `{data['key']}`. Incident mở khi chuỗi của khóa có 4 cửa sổ vượt, hai cửa "
            "sổ liên tiếp của chuỗi kết thúc cách nhau không quá 120 s "
            "(`persistence_windows`, `max_chain_gap_seconds` của `incident-e1-v1`); "
            "`detected_at` = cuối cửa sổ thứ 4 + 10 s.",
            "Lời gọi cùng trace là cùng một job. Độ trễ của 4 run test trùng "
            "`detection_delay_seconds` của `rca/rq4-full/detection.json` (script kiểm).",
            "Nguồn: `error-analysis/out/c3-detection-delay.json` (`c3_delay.py`).",
        ],
    )


def simplerca() -> str:
    rows = []
    for slot, run in SLOTS.items():
        v = values("rq4-full", run, "simplerca", matched("rq4-full", run))
        row = artifact_row("rq4-full", "simplerca", run)
        alerts = {service: len(items) for service, items in v["alerts"].items()}
        top = row["candidate_ranking"][:3]
        if any(item["modality"] != "metrics" for items in v["alerts"].values() for item in items):
            raise TableError(f"{slot}: có cảnh báo không phải metric, ghi chú bảng sai")
        p95 = v["entry_span_p95_ms"]
        if (
            WORKER in p95.get("reference", {})
            or WORKER in p95.get("analysis", {})
            or (v["error_log_counts"])
        ):
            raise TableError(f"{slot}: ai-worker có p95 span vào hoặc có log, ghi chú bảng sai")
        first = v["alerts"][top[0]]
        rows.append(
            [
                slot,
                str(row["predicted_rank"]),
                ", ".join(f"{code(s)} {alerts.get(s, 0)}" for s in top),
                str(alerts.get(ROOT, 0)),
                ", ".join(sorted({item["signal"] for item in first})),
                str(sum(1 for n in alerts.values() if n > 0)),
            ]
        )
    return table(
        "SimpleRCA ở `rq4-full`: số cảnh báo theo service",
        [
            "Slot",
            "Hạng `ai`",
            "Top-3 (số cảnh báo)",
            "Cảnh báo của `ai`",
            "Tín hiệu cảnh báo của hạng 1",
            "Số service có cảnh báo",
        ],
        rows,
        [
            "Điểm SimpleRCA của service là số cảnh báo (một cảnh báo mỗi metric của service). Mọi "
            "cảnh báo ở 4 run là metric: luật p95 span vào và luật log không cảnh báo service nào. "
            "`ai-worker` không có p95 span vào ở cả đoạn tham chiếu lẫn cửa sổ phân tích (cần "
            "ít nhất `min_trace_spans` = 5 span SERVER/CONSUMER mỗi đoạn), và không service nào "
            "có log khớp từ khóa (script kiểm).",
            "Nguồn: `alerts`, `entry_span_p95_ms`, `error_log_counts` của "
            "`error-analysis/out/rq4-full/<run>/simplerca/<incident>.json`; hạng: "
            "`rca/rq4-full/simplerca.json`.",
        ],
    )


def baro() -> str:
    rows = []
    for slot, run in SLOTS.items():
        v = values("rq4-full", run, "baro", matched("rq4-full", run))
        row = artifact_row("rq4-full", "baro", run)
        scores = sorted(v["metric_scores"].items(), key=lambda item: -item[1])
        best = {}
        for column, score in scores:
            best.setdefault(column.split("_", 1)[0], (column, score))
        llm = [c for c in v["metric_scores"] if "ai-llm-provider" in c]
        rows.append(
            [
                slot,
                str(row["predicted_rank"]),
                "; ".join(f"{code(c)} {num(s, 1)}" for c, s in scores[:3]),
                f"{code(best[ROOT][0])} {num(best[ROOT][1], 1)}",
                f"{code(best[WORKER][0])} {num(best[WORKER][1], 1)}",
                "; ".join(f"{code(c)} {num(v['metric_scores'][c], 1)}" for c in llm) or "không",
            ]
        )
    return table(
        "BARO ở `rq4-full`: cột metric có điểm cao nhất",
        [
            "Slot",
            "Hạng `ai`",
            "3 cột điểm cao nhất",
            "Cột cao nhất của `ai`",
            "Cột cao nhất của `ai-worker`",
            "Cột có `ai-llm-provider`",
        ],
        rows,
        [
            "Điểm service của BARO là điểm cao nhất trong các cột của service.",
            "Nguồn: `metric_scores` của `error-analysis/out/rq4-full/<run>/baro/<incident>.json`; "
            "hạng: `rca/rq4-full/baro.json`.",
        ],
    )


BUILDERS = {
    "engine-full": engine_full,
    "ai-evidence": ai_evidence,
    "engine-variants": engine_variants,
    "async-edge": async_edge,
    "manual": manual,
    "delay": delay,
    "simplerca": simplerca,
    "baro": baro,
}


def build() -> dict[str, str]:
    return {name: builder() for name, builder in BUILDERS.items()}


def render(tables: dict[str, str]) -> str:
    return "".join(
        f"<!-- c3-table:{name} -->\n{text}<!-- /c3-table:{name} -->\n\n"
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
    (OUT / "c3-tables.md").write_text(render(tables), encoding="utf-8")
    print(json.dumps({"written": "out/c3-tables.md", "tables": len(tables)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
