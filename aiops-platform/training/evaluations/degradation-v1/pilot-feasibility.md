# Kiểm khả thi `degradation.v1` (sinh tự động)

Sinh bằng `aiops-training degradation-report` từ báo cáo JSON cùng tên. Seed 20261201; split `—`; bắt đầu 2026-12-01T06:49:09.286654Z. Không dựng incident, không đọc ground truth, không chấm.

| Run | Biến thể | Trace giữ / nguồn | Log trỏ trace đã bỏ | Availability M/T/L | Trace không quan sát | Log không quan sát | Gate | Lý do do suy giảm | Lý do khác | Feature / z / detector | Cửa sổ không dữ liệu |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | --- | --- | --- | ---: |
| `pilot-c3-normal-mixed-s32-20261123t151656z` | `rq4-full` | 14142 / 14142 | — | available/truncated/available | 0 | 4 | partial | — | `truncated_modality:traces` | — | — |
| `pilot-c3-normal-mixed-s32-20261123t151656z` | `rq4-trace-keep50` | 7116 / 14142 | 14383 | available/truncated/available | 0 | 4 | partial | `filtered_by_degradation:trace_keep` | `truncated_modality:traces` | ok/ok/ok | 0 |
| `pilot-c3-normal-mixed-s32-20261123t151656z` | `rq4-trace-keep10` | 1431 / 14142 | 26069 | available/truncated/available | 2 | 4 | partial | `filtered_by_degradation:trace_keep` | `truncated_modality:traces` | ok/ok/ok | 0 |
| `pilot-c3-normal-mixed-s32-20261123t151656z` | `rq4-log-no-trace-id` | 14142 / 14142 | — | available/truncated/available | 0 | 4 | partial | `filtered_by_degradation:log_trace_context` | `truncated_modality:traces`, `duplicates` | ok/ok/ok | 0 |
| `pilot-c3-normal-mixed-s32-20261123t151656z` | `rq4-drop-m` | 14142 / 14142 | — | filtered_by_degradation/truncated/available | 0 | 4 | partial | `filtered_by_degradation:metrics` | `truncated_modality:traces` | ok/ok/ok | 0 |
| `pilot-c3-normal-mixed-s32-20261123t151656z` | `rq4-drop-t` | 0 / 14142 | — | available/filtered_by_degradation/available | 11 | 4 | partial | `filtered_by_degradation:traces` | — | ok/ok/ok | 0 |
| `pilot-c3-normal-mixed-s32-20261123t151656z` | `rq4-drop-l` | 14142 / 14142 | — | available/truncated/filtered_by_degradation | 0 | 11 | partial | `filtered_by_degradation:logs` | `truncated_modality:traces` | ok/ok/ok | 460 |

## Fallback async (protocol mục 13.4)

| Run | Span PRODUCER (có `message_id`) | Span CONSUMER (có `message_id`) | Log có `message_id` | Khả thi |
| --- | ---: | ---: | ---: | --- |
| `pilot-c3-normal-mixed-s32-20261123t151656z` | 302 (0) | 302 (302) | 0 | không |
