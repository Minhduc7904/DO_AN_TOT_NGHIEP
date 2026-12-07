**Cửa sổ `fused` vượt ngưỡng hoặc im lặng, bắt đầu trong cửa sổ phân tích 2026-12-02T22:19:00Z–2026-12-02T22:21:10Z (rq4-full)**

| Cửa sổ bắt đầu (UTC) | Service | Điểm | Ngưỡng | Im lặng | `top_key` | Thuộc về |
| --- | --- | --- | --- | --- | --- | --- |
| 22:19:45 | `gateway` | 8,82 | 1,769 | không | `service.log_error_rate@gateway` | gateway (triệu chứng) |
| 22:20:00 | `ai-worker` | 5,78 | 1,769 | không | `service.trace_error_rate@ai-worker` | ai-worker |
| 22:20:00 | `gateway` | 356,77 | 1,769 | không | `edge.duration_p95@gateway\|gateway-identity` | identity |
| 22:20:15 | `ai-worker` | 166,65 | 1,769 | không | `edge.duration_p95@ai-worker\|ai-worker-identity-token` | ai-worker |
| 22:20:15 | `gateway` | 409,96 | 1,769 | không | `edge.duration_p95@gateway\|gateway-identity` | identity |
| 22:20:15 | `identity` | không | 1,769 | có | `telemetry_silent@identity` | identity |
| 22:20:30 | `ai-worker` | 241,31 | 1,769 | không | `edge.duration_p95@ai-worker\|ai-worker-identity-token` | ai-worker |
| 22:20:30 | `gateway` | 415,97 | 1,769 | không | `edge.duration_p95@gateway\|gateway-identity` | identity |
| 22:20:30 | `identity` | không | 1,769 | có | `telemetry_silent@identity` | identity |
| 22:20:45 | `gateway` | 416,21 | 1,769 | không | `edge.duration_p95@gateway\|gateway-identity` | identity |
| 22:20:45 | `identity` | không | 1,769 | có | `telemetry_silent@identity` | identity |
| 22:21:00 | `gateway` | 426,69 | 1,769 | không | `edge.duration_p95@gateway\|gateway-identity` | identity |
| 22:21:00 | `identity` | không | 1,769 | có | `telemetry_silent@identity` | identity |

- Cửa sổ 30 s, bước 15 s. Nguồn: `files/rq4-full/anomalies-fused.parquet`; cửa sổ phân tích: `window` của `files/rq4-full/rca-engine.json`.
- Cột "Thuộc về" dựng lại theo luật quy cửa sổ của engine; engine không ghi bước này vào output.
