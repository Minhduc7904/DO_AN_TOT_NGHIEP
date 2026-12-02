# Kết quả phân tích `demo-c3-normal-mixed-s41-20261201`

Quality gate: `pass`; modality không dùng được: không có

## inc-bc58d2ba47d5394f (phát hiện 2026-12-01T13:24:10Z, triệu chứng `ai-worker`)

RCA engine: `ranked`

1. `ai` (điểm 0.600, cơ chế dependency_latency)
   - edge.duration_p95 tại ai-worker|ai-llm-provider: 10 (z 1e+03), bắt đầu 2026-12-01T13:22:30Z
   - 2 span CLIENT chậm của ai-worker (ai-llm-provider) trong 1 trace; chậm nhất 34845 ms
2. `ai-worker` (điểm 0.500, cơ chế —)
   - Tín hiệu của ai-worker trong cửa sổ đều dưới ngưỡng; lớn nhất queue.messages_unacked tại ai-worker|ai-worker--run-ai-job-v1 (z 1)
3. `course` (điểm 0.000, cơ chế —)
   - 1 span SERVER chậm của course (POST /api/v1/courses/:course_id/lessons/:lesson_id/ai-documents/sync) trong 1 trace; chậm nhất 81 ms
   - 1 span CLIENT chậm của gateway (gateway-course) trong 1 trace; chậm nhất 82 ms

| Phương pháp | Hạng 1 |
| --- | --- |
| rca-engine | `ai` |
| max-anomaly | `ai-worker` |
| earliest-anomaly | `ai-worker` |
| static-threshold | `ai-worker` |
| graph-aware-simple | `ai-worker` |
| base-manual-auto | `ai` |
| simplerca | `media` |
| baro | `scheduler-worker` |
