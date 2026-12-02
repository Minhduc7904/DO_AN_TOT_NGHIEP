# Kết quả phân tích `demo-c4-normal-mixed-s41-20261201`

Quality gate: `pass`; modality không dùng được: không có

## inc-d80fed24ddcd16d3 (phát hiện 2026-12-01T14:38:10Z, triệu chứng `gateway`)

RCA engine: `ranked`

1. `media` (điểm 0.947, cơ chế dependency_latency)
   - service.latency_p95 tại media: 2.225 (z 220), bắt đầu 2026-12-01T14:36:45Z
   - 7 span CLIENT chậm của gateway (gateway-media) trong 7 trace; chậm nhất 1911 ms
2. `media-worker` (điểm 0.489, cơ chế —)
   - Tín hiệu của media-worker trong cửa sổ đều dưới ngưỡng; lớn nhất service.trace_error_rate tại media-worker (z 0)
3. `ai-worker` (điểm 0.337, cơ chế —)
   - Tín hiệu của ai-worker trong cửa sổ đều dưới ngưỡng; lớn nhất service.log_error_rate tại ai-worker (z 0)

| Phương pháp | Hạng 1 |
| --- | --- |
| rca-engine | `media` |
| max-anomaly | `media` |
| earliest-anomaly | `media` |
| static-threshold | `media` |
| graph-aware-simple | `media` |
| base-manual-auto | `media` |
| simplerca | `media` |
| baro | `media-worker` |
