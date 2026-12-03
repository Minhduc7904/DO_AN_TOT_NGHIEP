"""Tín hiệu cho tiêu chí khỏe (workload-design-v1 mục 8.4) của run khỏe test, lấy từ export.

Campaign task-05 không lấy mẫu `docker stats`, và Prometheus của mỗi run bị xóa khi run sau
reset stack (`down --volumes`), nên `health-check.mjs` không chạy được. Script này dựng lại
từ `metrics.parquet`:

- p95 Gateway theo cửa sổ 60 s, như `GATEWAY_P95_QUERY` của `health-check.mjs`
  (`histogram_quantile(0.95, sum by (le) (increase(bucket{service_name="gateway"}[60s])))`,
  bước 60 s từ `workload_start` + 60 s). `increase` lấy hiệu của mẫu cuối ≤ t và mẫu cuối
  ≤ t − 60 s của từng chuỗi, không ngoại suy như Prometheus;
- CPU từng service LMS (% một core) từ `process_cpu_time_seconds_total`, cửa sổ 60 s trượt
  theo từng mẫu, kèm khoảng dài nhất liên tục > 80%;
- restart: bộ đếm `process_cpu_time_seconds_total` của một instance giảm.

  uv run --frozen --project <training> python healthy_signals.py <thư mục run> > signals.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

CPU_LIMIT_PERC = 80.0
WINDOW_S = 60


def _ts(value: str) -> pd.Timestamp:
    return pd.Timestamp(value).tz_convert("UTC")


def _last_at(series: pd.Series, at: pd.Timestamp) -> float | None:
    sub = series[series.index <= at]
    return None if sub.empty else float(sub.iloc[-1])


def gateway_p95(metrics: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp) -> list[list[float]]:
    rows = metrics[
        (metrics.metric_name == "http_server_request_duration_seconds_bucket")
        & (metrics.service_name == "gateway")
    ]
    key = ["service_instance_id", "http_method", "http_route_template", "http_status_class", "le"]
    series = {
        k: g.set_index("timestamp")["value"].sort_index()
        for k, g in rows.groupby(key, dropna=False)
    }
    out: list[list[float]] = []
    t = start + pd.Timedelta(WINDOW_S, unit="s")
    while t <= end:
        by_le: dict[float, float] = {}
        for k, s in series.items():
            now, before = _last_at(s, t), _last_at(s, t - pd.Timedelta(WINDOW_S, unit="s"))
            if now is None:
                continue
            inc = now if before is None or now < before else now - before
            le = float("inf") if k[-1] == "+Inf" else float(k[-1])
            by_le[le] = by_le.get(le, 0.0) + inc
        out.append([t.timestamp(), _quantile(0.95, by_le)])
        t += pd.Timedelta(WINDOW_S, unit="s")
    return [p for p in out if np.isfinite(p[1])]


def _quantile(q: float, buckets: dict[float, float]) -> float:
    """`histogram_quantile` của Prometheus (nội suy tuyến tính trong bucket)."""
    les = sorted(buckets)
    if not les or les[-1] != float("inf"):
        return float("nan")
    total = buckets[les[-1]]
    if total <= 0:
        return float("nan")
    rank = q * total
    prev_le, prev_count = 0.0, 0.0
    for le in les:
        count = buckets[le]
        if count >= rank:
            if le == float("inf"):
                return les[-2] if len(les) > 1 else float("nan")
            if count == prev_count:
                return le
            return prev_le + (le - prev_le) * (rank - prev_count) / (count - prev_count)
        prev_le, prev_count = le, count
    return float("nan")


def cpu_and_restarts(metrics: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp) -> dict:
    rows = metrics[metrics.metric_name == "process_cpu_time_seconds_total"]
    services: dict[str, dict] = {}
    restarts: list[str] = []
    for (service, instance), g in rows.groupby(
        ["service_name", "service_instance_id"], dropna=False
    ):
        s = g.set_index("timestamp")["value"].sort_index()
        s = s[~s.index.duplicated(keep="last")]
        if (s.diff().dropna() < 0).any():
            restarts.append(f"{service}/{instance}")
        w = s[(s.index >= start) & (s.index <= end)]
        best, longest_s, over_since = 0.0, 0.0, None
        times = list(w.index)
        for i, t in enumerate(times):
            j = i
            while j > 0 and (t - times[j - 1]).total_seconds() <= WINDOW_S:
                j -= 1
            span = (t - times[j]).total_seconds()
            if span < WINDOW_S / 2:
                continue
            perc = 100.0 * (w.iloc[i] - w.iloc[j]) / span
            best = max(best, perc)
            if perc > CPU_LIMIT_PERC:
                over_since = over_since or t
                longest_s = max(longest_s, (t - over_since).total_seconds() + span)
            else:
                over_since = None
        entry = services.setdefault(
            str(service), {"instances": 0, "cpu_max_perc_60s": 0.0, "cpu_over_80_longest_s": 0.0}
        )
        entry["instances"] += 1
        entry["cpu_max_perc_60s"] = round(max(entry["cpu_max_perc_60s"], best), 2)
        entry["cpu_over_80_longest_s"] = max(entry["cpu_over_80_longest_s"], longest_s)
    return {"services": services, "restarts": restarts}


def main(run_dir: str) -> None:
    root = Path(run_dir)
    summary = json.loads((root / "workload" / "k6-summary.json").read_text())
    start, end = _ts(summary["workload_start"]), _ts(summary["workload_end"])
    metrics = pd.read_parquet(
        root / "telemetry" / "metrics.parquet",
        columns=[
            "timestamp",
            "metric_name",
            "service_name",
            "service_instance_id",
            "http_method",
            "http_route_template",
            "http_status_class",
            "le",
            "value",
        ],
    )
    json.dump(
        {
            "run_id": summary["run_id"],
            "workload_start": summary["workload_start"],
            "workload_end": summary["workload_end"],
            "gateway_p95": gateway_p95(metrics, start, end),
            **cpu_and_restarts(metrics, start, end),
        },
        sys.stdout,
    )


if __name__ == "__main__":
    main(sys.argv[1])
