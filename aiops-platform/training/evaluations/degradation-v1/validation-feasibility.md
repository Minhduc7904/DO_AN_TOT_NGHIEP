# Kiểm khả thi `degradation.v1` (sinh tự động)

Sinh bằng `aiops-training degradation-report` từ báo cáo JSON cùng tên. Seed 20261201; split `validation`; bắt đầu 2026-12-01T07:14:50.858806Z, sau commit `000a67d` (2026-12-01T11:45:29+07:00). Không dựng incident, không đọc ground truth, không chấm.

| Run | Biến thể | Trace giữ / nguồn | Log trỏ trace đã bỏ | Availability M/T/L | Trace không quan sát | Log không quan sát | Gate | Lý do do suy giảm | Lý do khác | Feature / z / detector | Cửa sổ không dữ liệu |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | --- | --- | --- | ---: |
| `validation-c2-normal-mixed-s2001-20261123t182901z` | `rq4-full` | 12868 / 12868 | — | available/truncated/available | 2 | 5 | partial | — | `truncated_modality:traces` | — | — |
| `validation-c2-normal-mixed-s2001-20261123t182901z` | `rq4-trace-keep50` | 6529 / 12868 | 12881 | available/truncated/available | 2 | 5 | partial | `filtered_by_degradation:trace_keep` | `truncated_modality:traces` | ok/ok/ok | 0 |
| `validation-c2-normal-mixed-s2001-20261123t182901z` | `rq4-trace-keep10` | 1310 / 12868 | 23499 | available/truncated/available | 2 | 5 | partial | `filtered_by_degradation:trace_keep` | `truncated_modality:traces` | ok/ok/ok | 0 |
| `validation-c2-normal-mixed-s2001-20261123t182901z` | `rq4-log-no-trace-id` | 12868 / 12868 | — | available/truncated/available | 2 | 5 | partial | `filtered_by_degradation:log_trace_context` | `truncated_modality:traces` | ok/ok/ok | 0 |
| `validation-c2-normal-mixed-s2001-20261123t182901z` | `rq4-drop-m` | 12868 / 12868 | — | filtered_by_degradation/truncated/available | 2 | 5 | partial | `filtered_by_degradation:metrics` | `truncated_modality:traces` | ok/ok/ok | 0 |
| `validation-c2-normal-mixed-s2001-20261123t182901z` | `rq4-drop-t` | 0 / 12868 | — | available/filtered_by_degradation/available | 11 | 5 | partial | `filtered_by_degradation:traces` | — | ok/ok/ok | 0 |
| `validation-c2-normal-mixed-s2001-20261123t182901z` | `rq4-drop-l` | 12868 / 12868 | — | available/truncated/filtered_by_degradation | 2 | 11 | partial | `filtered_by_degradation:logs` | `truncated_modality:traces` | ok/ok/ok | 511 |
| `validation-c3-normal-mixed-s2001-20261123t193231z` | `rq4-full` | 12902 / 12902 | — | available/truncated/available | 0 | 4 | partial | — | `truncated_modality:traces` | — | — |
| `validation-c3-normal-mixed-s2001-20261123t193231z` | `rq4-trace-keep50` | 6496 / 12902 | 13052 | available/truncated/available | 0 | 4 | partial | `filtered_by_degradation:trace_keep` | `truncated_modality:traces` | ok/ok/ok | 0 |
| `validation-c3-normal-mixed-s2001-20261123t193231z` | `rq4-trace-keep10` | 1287 / 12902 | 23634 | available/truncated/available | 3 | 4 | partial | `filtered_by_degradation:trace_keep` | `truncated_modality:traces` | ok/ok/ok | 0 |
| `validation-c3-normal-mixed-s2001-20261123t193231z` | `rq4-log-no-trace-id` | 12902 / 12902 | — | available/truncated/available | 0 | 4 | partial | `filtered_by_degradation:log_trace_context` | `truncated_modality:traces` | ok/ok/ok | 0 |
| `validation-c3-normal-mixed-s2001-20261123t193231z` | `rq4-drop-m` | 12902 / 12902 | — | filtered_by_degradation/truncated/available | 0 | 4 | partial | `filtered_by_degradation:metrics` | `truncated_modality:traces` | ok/ok/ok | 0 |
| `validation-c3-normal-mixed-s2001-20261123t193231z` | `rq4-drop-t` | 0 / 12902 | — | available/filtered_by_degradation/available | 11 | 4 | partial | `filtered_by_degradation:traces` | — | ok/ok/ok | 0 |
| `validation-c3-normal-mixed-s2001-20261123t193231z` | `rq4-drop-l` | 12902 / 12902 | — | available/truncated/filtered_by_degradation | 0 | 11 | partial | `filtered_by_degradation:logs` | `truncated_modality:traces` | ok/ok/ok | 485 |
| `validation-c4-normal-mixed-s2001-20261123t203506z` | `rq4-full` | 12845 / 12845 | — | available/truncated/available | 0 | 4 | partial | — | `truncated_modality:traces` | — | — |
| `validation-c4-normal-mixed-s2001-20261123t203506z` | `rq4-trace-keep50` | 6408 / 12845 | 13107 | available/truncated/available | 0 | 4 | partial | `filtered_by_degradation:trace_keep` | `truncated_modality:traces` | ok/ok/ok | 0 |
| `validation-c4-normal-mixed-s2001-20261123t203506z` | `rq4-trace-keep10` | 1277 / 12845 | 23499 | available/truncated/available | 1 | 4 | partial | `filtered_by_degradation:trace_keep` | `truncated_modality:traces` | ok/ok/ok | 0 |
| `validation-c4-normal-mixed-s2001-20261123t203506z` | `rq4-log-no-trace-id` | 12845 / 12845 | — | available/truncated/available | 0 | 4 | partial | `filtered_by_degradation:log_trace_context` | `truncated_modality:traces` | ok/ok/ok | 0 |
| `validation-c4-normal-mixed-s2001-20261123t203506z` | `rq4-drop-m` | 12845 / 12845 | — | filtered_by_degradation/truncated/available | 0 | 4 | partial | `filtered_by_degradation:metrics` | `truncated_modality:traces` | ok/ok/ok | 0 |
| `validation-c4-normal-mixed-s2001-20261123t203506z` | `rq4-drop-t` | 0 / 12845 | — | available/filtered_by_degradation/available | 11 | 4 | partial | `filtered_by_degradation:traces` | — | ok/ok/ok | 0 |
| `validation-c4-normal-mixed-s2001-20261123t203506z` | `rq4-drop-l` | 12845 / 12845 | — | available/truncated/filtered_by_degradation | 0 | 11 | partial | `filtered_by_degradation:logs` | `truncated_modality:traces` | ok/ok/ok | 490 |
| `validation-c6-normal-mixed-s2001-20261123t213759z` | `rq4-full` | 11349 / 11349 | — | available/truncated/available | 0 | 4 | partial | — | `truncated_modality:traces`, `telemetry_silent:identity` | — | — |
| `validation-c6-normal-mixed-s2001-20261123t213759z` | `rq4-trace-keep50` | 5625 / 11349 | 11688 | available/truncated/available | 0 | 4 | partial | `filtered_by_degradation:trace_keep` | `truncated_modality:traces`, `telemetry_silent:identity` | ok/ok/ok | 0 |
| `validation-c6-normal-mixed-s2001-20261123t213759z` | `rq4-trace-keep10` | 1159 / 11349 | 20774 | available/truncated/available | 2 | 4 | partial | `filtered_by_degradation:trace_keep` | `truncated_modality:traces`, `telemetry_silent:identity` | ok/ok/ok | 0 |
| `validation-c6-normal-mixed-s2001-20261123t213759z` | `rq4-log-no-trace-id` | 11349 / 11349 | — | available/truncated/available | 0 | 4 | partial | `filtered_by_degradation:log_trace_context` | `truncated_modality:traces`, `telemetry_silent:identity` | ok/ok/ok | 0 |
| `validation-c6-normal-mixed-s2001-20261123t213759z` | `rq4-drop-m` | 11349 / 11349 | — | filtered_by_degradation/truncated/available | 0 | 4 | partial | `filtered_by_degradation:metrics` | `truncated_modality:traces` | ok/ok/ok | 0 |
| `validation-c6-normal-mixed-s2001-20261123t213759z` | `rq4-drop-t` | 0 / 11349 | — | available/filtered_by_degradation/available | 11 | 4 | partial | `filtered_by_degradation:traces` | `telemetry_silent:identity` | ok/ok/ok | 0 |
| `validation-c6-normal-mixed-s2001-20261123t213759z` | `rq4-drop-l` | 11349 / 11349 | — | available/truncated/filtered_by_degradation | 0 | 11 | partial | `filtered_by_degradation:logs` | `truncated_modality:traces`, `telemetry_silent:identity` | ok/ok/ok | 552 |
| `validation-healthy-healthy-spike-s2003-20261123t123352z` | `rq4-full` | 20000 / 20000 | — | available/truncated/available | 0 | 4 | partial | — | `truncated_modality:traces` | — | — |
| `validation-healthy-healthy-spike-s2003-20261123t123352z` | `rq4-trace-keep50` | 10157 / 20000 | 19833 | available/truncated/available | 0 | 4 | partial | `filtered_by_degradation:trace_keep` | `truncated_modality:traces` | ok/ok/ok | 0 |
| `validation-healthy-healthy-spike-s2003-20261123t123352z` | `rq4-trace-keep10` | 2072 / 20000 | 36143 | available/truncated/available | 2 | 4 | partial | `filtered_by_degradation:trace_keep` | `truncated_modality:traces` | ok/ok/ok | 0 |
| `validation-healthy-healthy-spike-s2003-20261123t123352z` | `rq4-log-no-trace-id` | 20000 / 20000 | — | available/truncated/available | 0 | 4 | partial | `filtered_by_degradation:log_trace_context` | `truncated_modality:traces` | ok/ok/ok | 0 |
| `validation-healthy-healthy-spike-s2003-20261123t123352z` | `rq4-drop-m` | 20000 / 20000 | — | filtered_by_degradation/truncated/available | 0 | 4 | partial | `filtered_by_degradation:metrics` | `truncated_modality:traces` | ok/ok/ok | 0 |
| `validation-healthy-healthy-spike-s2003-20261123t123352z` | `rq4-drop-t` | 0 / 20000 | — | available/filtered_by_degradation/available | 11 | 4 | partial | `filtered_by_degradation:traces` | — | ok/ok/ok | 0 |
| `validation-healthy-healthy-spike-s2003-20261123t123352z` | `rq4-drop-l` | 20000 / 20000 | — | available/truncated/filtered_by_degradation | 0 | 11 | partial | `filtered_by_degradation:logs` | `truncated_modality:traces` | ok/ok/ok | 428 |
| `validation-healthy-normal-mixed-s2002-20261123t091816z` | `rq4-full` | 12852 / 12852 | — | available/truncated/available | 2 | 5 | partial | — | `truncated_modality:traces`, `duplicates` | — | — |
| `validation-healthy-normal-mixed-s2002-20261123t091816z` | `rq4-trace-keep50` | 6428 / 12852 | 13124 | available/truncated/available | 2 | 5 | partial | `filtered_by_degradation:trace_keep` | `truncated_modality:traces`, `duplicates` | ok/ok/ok | 0 |
| `validation-healthy-normal-mixed-s2002-20261123t091816z` | `rq4-trace-keep10` | 1280 / 12852 | 23650 | available/truncated/available | 2 | 5 | partial | `filtered_by_degradation:trace_keep` | `truncated_modality:traces`, `duplicates` | ok/ok/ok | 0 |
| `validation-healthy-normal-mixed-s2002-20261123t091816z` | `rq4-log-no-trace-id` | 12852 / 12852 | — | available/truncated/available | 2 | 5 | partial | `filtered_by_degradation:log_trace_context` | `truncated_modality:traces`, `duplicates` | ok/ok/ok | 0 |
| `validation-healthy-normal-mixed-s2002-20261123t091816z` | `rq4-drop-m` | 12852 / 12852 | — | filtered_by_degradation/truncated/available | 2 | 5 | partial | `filtered_by_degradation:metrics` | `truncated_modality:traces`, `duplicates` | ok/ok/ok | 0 |
| `validation-healthy-normal-mixed-s2002-20261123t091816z` | `rq4-drop-t` | 0 / 12852 | — | available/filtered_by_degradation/available | 11 | 5 | partial | `filtered_by_degradation:traces` | `duplicates` | ok/ok/ok | 0 |
| `validation-healthy-normal-mixed-s2002-20261123t091816z` | `rq4-drop-l` | 12852 / 12852 | — | available/truncated/filtered_by_degradation | 2 | 11 | partial | `filtered_by_degradation:logs` | `truncated_modality:traces` | ok/ok/ok | 488 |

## Fallback async (protocol mục 13.4)

| Run | Span PRODUCER (có `message_id`) | Span CONSUMER (có `message_id`) | Log có `message_id` | Khả thi |
| --- | ---: | ---: | ---: | --- |
| `validation-c2-normal-mixed-s2001-20261123t182901z` | 273 (0) | 273 (273) | 0 | không |
| `validation-c3-normal-mixed-s2001-20261123t193231z` | 267 (0) | 267 (267) | 0 | không |
| `validation-c4-normal-mixed-s2001-20261123t203506z` | 263 (0) | 263 (263) | 0 | không |
| `validation-c6-normal-mixed-s2001-20261123t213759z` | 215 (0) | 215 (215) | 0 | không |
| `validation-healthy-healthy-spike-s2003-20261123t123352z` | 179 (0) | 179 (179) | 0 | không |
| `validation-healthy-normal-mixed-s2002-20261123t091816z` | 302 (0) | 302 (302) | 0 | không |
