# Kết quả phân tích `demo-c6-normal-mixed-s41-20261201`

Quality gate: `partial`; modality không dùng được: không có

## inc-599dabcce096f8ca (phát hiện 2026-12-01T15:55:25Z, triệu chứng `gateway`)

RCA engine: `ranked`

1. `identity` (điểm 0.800, cơ chế dependency_unavailable)
   - identity im lặng (không còn telemetry) từ 2026-12-01T15:54:30Z
   - 128 span CLIENT lỗi của gateway (gateway-identity) trong 128 trace; chậm nhất 5003 ms
2. `notification` (điểm 0.297, cơ chế —)
   - Tín hiệu của notification trong cửa sổ đều dưới ngưỡng; lớn nhất edge.duration_p95 tại gateway|gateway-notification (z 1.25)
3. `course` (điểm 0.244, cơ chế —)
   - Tín hiệu của course trong cửa sổ đều dưới ngưỡng; lớn nhất service.latency_p95 tại course (z 0.272)

| Phương pháp | Hạng 1 |
| --- | --- |
| rca-engine | `identity` |
| max-anomaly | `identity` |
| earliest-anomaly | `identity` |
| static-threshold | `identity` |
| graph-aware-simple | `identity` |
| base-manual-auto | `identity` |
| simplerca | `media` |
| baro | `ai` |
