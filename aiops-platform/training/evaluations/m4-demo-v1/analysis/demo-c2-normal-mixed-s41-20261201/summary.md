# Kết quả phân tích `demo-c2-normal-mixed-s41-20261201`

Quality gate: `pass`; modality không dùng được: không có

## inc-55ea9908815df57d (phát hiện 2026-12-01T12:00:10Z, triệu chứng `course`)

RCA engine: `ranked`

1. `course` (điểm 0.767, cơ chế dependency_latency)
   - service.latency_p95 tại course: 2.299 (z 228), bắt đầu 2026-12-01T11:58:45Z
   - 800 span CLIENT chậm của course (course-postgres) trong 345 trace; chậm nhất 2451 ms
2. `identity` (điểm 0.003, cơ chế —)
   - Tín hiệu của identity trong cửa sổ đều dưới ngưỡng; lớn nhất edge.duration_p95 tại gateway|gateway-identity (z 1.75)
3. `media` (điểm 0.001, cơ chế —)
   - Tín hiệu của media trong cửa sổ đều dưới ngưỡng; lớn nhất edge.duration_p95 tại media|media-postgres (z 0.575)

| Phương pháp | Hạng 1 |
| --- | --- |
| rca-engine | `course` |
| max-anomaly | `course` |
| earliest-anomaly | `course` |
| static-threshold | `course` |
| graph-aware-simple | `course` |
| base-manual-auto | `course` |
| simplerca | `course` |
| baro | `course` |
