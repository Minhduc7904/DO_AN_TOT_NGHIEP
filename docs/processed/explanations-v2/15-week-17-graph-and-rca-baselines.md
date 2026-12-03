# Tuần 17: bản đồ "ai gọi ai", barem chấm đoán nguyên nhân và bảy đối thủ làm mốc

> **File này giải thích gì:** những gì đã làm ở tuần 17 của plan: đồ thị phụ thuộc động dựng từ trace (`graph.v1`) và bảng quy hạ tầng về service chủ sở hữu (`owner-map.v1`) (task-01); harness chấm xếp hạng nguyên nhân (task-02); bảy baseline RCA: Max anomaly, Earliest anomaly, Graph-aware simple, ngưỡng tĩnh (task-03), `base-manual-auto` mô phỏng kỹ sư trực sự cố (task-04), SimpleRCA (task-05), BARO (task-06); bản khai báo trước tập ứng viên `rca-candidates.v1` (task-07); chạy trên validation, chọn và freeze `rca-e2.v1` (task-08). File cũng giải thích luật C3 (`ai` hay `ai-worker`) đã được chốt thế nào và vì sao `base-manual-auto` mạnh như vậy.
>
> **Nguồn gốc (canonical):**
>
> - [`../plan/weekly/week-17_2026-11-22_to_2026-11-28/weekly-overview.md`](../plan/weekly/week-17_2026-11-22_to_2026-11-28/weekly-overview.md) và các card task-01 → task-08 cùng thư mục
> - [`../architecture/rca-baseline-validation-report-v1.md`](../architecture/rca-baseline-validation-report-v1.md) (báo cáo chọn baseline trên validation)
> - [`../architecture/evaluation-protocol-v1.md`](../architecture/evaluation-protocol-v1.md) mục 6.1.4, 15.1, 15.2, 15.2.1, 15.4, 16, 18
> - [`../architecture/analysis-anomaly-rca-blueprint-v1.md`](../architecture/analysis-anomaly-rca-blueprint-v1.md) mục 11 (graph), 12.5–12.6 (baseline)
> - Code: [`../../../aiops-platform/training/src/aiops_training/graph/`](../../../aiops-platform/training/src/aiops_training/graph/), [`../../../aiops-platform/training/src/aiops_training/rca/`](../../../aiops-platform/training/src/aiops_training/rca/) (`baselines.py`, `manual.py`, `simplerca.py`, `baro.py`), [`../../../aiops-platform/training/src/aiops_training/evaluation/rca/`](../../../aiops-platform/training/src/aiops_training/evaluation/rca/); README [`../../../aiops-platform/training/README.md`](../../../aiops-platform/training/README.md) các mục *Dependency graph*, *RCA evaluation harness*, *Baseline RCA nội bộ*, *Baseline thủ công tự động*, *SimpleRCA*, *BARO*, *Chọn baseline RCA trên validation*
> - Config: [`../../../aiops-platform/training/configs/`](../../../aiops-platform/training/configs/) (`graph-v1.json`, `owner-map-v1.json`, `rca-evaluation-v1.json`, `service-candidates-v1.json`, `rca-baselines-v1.json`, `base-manual-auto-v1.json`, `simplerca-v1.json`, `baro-v1.json`, `rca-candidates-v1.json`, `rca-e2-v1.json`); bảng sinh tự động `aiops-platform/training/evaluations/rca-validation-v1/tables.md`
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng.
>
> **Trạng thái tại:** 03/12/2026. Tuần canonical là 22–28/11/2026; bảng task lập 25/11, bắt đầu làm thật 30/11. Cả 8 task đã merge vào `main`: task-01 đến task-07 ngày 30/11/2026 (PR #115 → #121), task-08 ngày 01/12/2026 (PR #122). Gate R điều kiện 5 vẫn mở, không chặn tuần này.

Đọc trước: [`08-ai-rca-design.md`](08-ai-rca-design.md) mục 2.6 (graph), 4 (baseline), 5.2–5.4 (cách chấm); [`07-experiment-concepts.md`](07-experiment-concepts.md) mục 11.4 (SimpleRCA, BARO, RCAEval); [`14-week-16-anomaly-detection.md`](14-week-16-anomaly-detection.md) (detector `fused`, incident, cửa sổ 30 s). Đọc sau: [`16-week-18-rca-engine-and-m4.md`](16-week-18-rca-engine-and-m4.md) (engine được so với các baseline này), [`17-week-19-freeze-and-preregistration.md`](17-week-19-freeze-and-preregistration.md) (vì sao E3 thành giả thuyết chính).

---

## 0. Đọc nhanh trong một phút

Tuần 16 đã có "chuông báo động" (detector mở incident). Tuần 17 chuẩn bị mọi thứ để **chấm phần đoán thủ phạm** một cách công bằng, trước khi viết engine ở tuần 18:

1. **Bản đồ "ai gọi ai"** (graph động) vẽ lại từ trace và metric thật của từng run, kèm bảng "hạ tầng này thuộc về service nào" (`owner-map.v1`). Bảng này dùng chung cho mọi phương pháp, kể cả engine.
2. **Barem chấm** (harness): mỗi phương pháp nộp một bảng xếp hạng đủ 10 nghi phạm; harness so với đáp án niêm phong, tính Top-1, Top-3, MRR; run không phát hiện hoặc từ chối trả lời đều tính trượt.
3. **Bảy đối thủ làm mốc** (baseline) cộng hai cách "đoán mù" (xếp hạng hằng, xếp ngẫu nhiên).
4. **Khai báo trước** 27 tổ hợp tham số được thử và luật chọn, merge vào `main` **13 phút** trước lần chấm đầu tiên.
5. **Chấm trên validation** (4 run lỗi), chọn tổ hợp cho từng baseline, **freeze** vào `rca-e2-v1.json` để dùng nguyên ở test.

Kết quả đáng nhớ nhất: `base-manual-auto` (mô phỏng kỹ sư đọc trace) **đúng 4/4** ở cả 8 tổ hợp; bốn baseline dựa trên điểm bất thường đúng 3/4, cùng trượt C3 vì xếp `ai-worker` trên `ai`; SimpleRCA 3/4; BARO 2/4; xếp hạng hằng 1/4; ngẫu nhiên 0/4. Nghĩa là trên 4 case MVP, khi telemetry đầy đủ, một quy trình thủ công làm đúng bài bản đã tìm ra nguyên nhân. Đây là đầu vào trực tiếp cho thiết kế engine tuần 18 và cho việc chọn E3 làm giả thuyết chính ở tuần 19.

```text
export của run ──► graph.v1 + owner-map.v1 ──┐
incident fused (tuần 16) ────────────────────┼──► 7 baseline + 2 mốc ──► RcaIncidentResult (đủ 10 ứng viên)
                                             │                                   │
rca-candidates.v1 (27 tổ hợp, khai trước) ───┘                                   ▼
                                                     harness evaluate-rca (đọc đáp án) ──► chọn ──► rca-e2.v1 (freeze)
```

| Task | Nội dung | PR | Merge commit | Ngày merge |
| --- | --- | --- | --- | --- |
| task-01 | Graph động, owner-map, graph validation | #115 | `476c7f6` | 30/11 |
| task-02 | Harness chấm RCA | #116 | `26e5d27` | 30/11 |
| task-03 | Max, Earliest, Graph-aware simple, ngưỡng tĩnh | #117 | `8ef3df3` | 30/11 |
| task-04 | `base-manual-auto` + nhật ký thao tác E4 | #118 | `7b15e2f` | 30/11 |
| task-05 | SimpleRCA | #119 | `c5a661b` | 30/11 |
| task-06 | BARO qua RCAEval | #120 | `cafa5fc` | 30/11 |
| task-07 | Khai báo `rca-candidates.v1` | #121 | `6229cd6` | 30/11, 11:18:55 UTC |
| task-08 | Chấm validation, chọn, freeze `rca-e2.v1` | #122 | `051fc01` | 01/12 |

Cách làm việc: giai đoạn tự bắt kịp, mọi task do Bách phụ trách, không collaborator, không có GitHub `APPROVED`. Mỗi PR được review bằng một agent riêng, CI đạt rồi Bách tự merge. Mọi lần chấm đều trên tập **validation**; tập test chưa bị chạm (campaign ở tuần 19, chấm RCA chính thức ở tuần 20).

---

## 1. Task-01: đồ thị phụ thuộc động `graph.v1` (PR #115)

**Ý chính:** từ trace và metric đã export của một run (hoặc một khoảng thời gian bất kỳ trong run), dựng bản đồ "service nào gọi service nào, bao nhiêu lần, lỗi bao nhiêu". Bản vẽ kiến trúc (cạnh `e01–e29` của service catalogue v2) chỉ dùng để **kiểm tra** bản đồ, không thay nó.

Hình dung: bản vẽ kiến trúc là sơ đồ đường phố trên giấy; graph động là bản đồ giao thông thật của một buổi chiều, đường nào có xe chạy, bao nhiêu xe, đường nào tắc.

### 1.1. Đầu vào, node và năm loại cạnh

- **Đầu vào:** chỉ `manifest.json`, `spans.parquet`, `metrics.parquet` của export. Không đọc đáp án, fault manifest hay nhật ký workload (có test kiểm câu lệnh import).
- **Node:** service/worker và node hạ tầng (PostgreSQL, MinIO, SMTP, LLM provider, RabbitMQ). Mỗi node có cờ `candidate` và `owner`. Hạ tầng và `gateway` **không bao giờ là nghi phạm**; hạ tầng chỉ là nơi chứa bằng chứng.
- Lệnh: `uv run aiops-training build-graph <artifact_dir> [--start … --end …]` và `validate-graph`.

| Loại cạnh | Lấy từ đâu | Luật đáng chú ý |
| --- | --- | --- |
| `sync` (gọi HTTP chờ trả lời) | Span CLIENT có `dependency_identity` dạng `<bên gọi>-<bên nhận>` và metric `lms_dependency_request_count_total` | Bên gọi là `service_name` của span/series |
| `async` (gửi lệnh qua RabbitMQ) | Span CONSUMER nối với span PRODUCER cha (cùng trace, `parent_span_id`) | Bên phát là **chủ của lệnh** (xem 1.2), không phải tiến trình gửi |
| `dependency` (tới hạ tầng) | Span CLIENT/PRODUCER/CONSUMER và metric tới hạ tầng | Đích là node hạ tầng |
| `auth` (xin token, lấy khóa JWKS) | `<bên gọi>-identity-token`, `<bên gọi>-identity-jwks` | Cạnh thiết kế `e25`, `e26` **luôn có** trong graph; cửa sổ không có lời gọi thì ghi `observed = false` |
| `shared-resource` (dùng chung tài nguyên) | Bản vẽ thiết kế | Instance PostgreSQL chung (10 thành viên), broker RabbitMQ chung (7 thành viên); `design_only = true`, không trọng số |

### 1.2. Ai là "bên phát" của cạnh async

Testbed dùng **relay outbox**: service ghi lệnh vào bảng "hộp thư đi" trong DB của nó, rồi một vòng lặp relay đọc bảng và gửi lên RabbitMQ (khái niệm outbox ở [`02`](02-basic-concepts.md)). Vì thế span PRODUCER mang tên **tiến trình relay**, không nhất thiết là service đã ra lệnh. Nếu lấy `service_name` của PRODUCER làm bên phát thì có thể vẽ sai mũi tên.

Cách làm: `graph-v1.json` có **command catalogue** 12 lệnh, mỗi lệnh ghi chủ và bên nhận theo `http-and-event-contracts-v2` mục 6.3, ví dụ `ai.job.run` (`ai` → `ai-worker`), `media.thumbnail.generate` (`media` → `media-worker`), `notification.batch.dispatch` (`notification-worker` → `notification-worker`, self-loop hợp lệ duy nhất). Riêng `ai.document.extract` có hai bên phát (`ai`, `media`) nên graph lấy service đã ghi outbox (span cha của PRODUCER); không có thì lấy tiến trình relay.

Một luật sửa lệch đã biết (`caller_aliases`): relay trong `notification-worker` dùng chung `OutboxRelayService` với `notification`, nên phát identity `notification-rabbitmq` (điểm lệch #9 của [README](README.md)); graph quy nó về `notification-worker-rabbitmq`.

### 1.3. Cạnh `handoff` `scheduler → scheduler-worker` qua DB

`scheduler` tạo job, `scheduler-worker` thăm dò bảng job/run trong `scheduler_db` để lấy việc. Hai bên **không bao giờ cùng một trace**, nên trace không thấy cạnh này. Graph thêm nó dưới dạng `handoff_edges`: cạnh thiết kế loại `shared-resource`, `resource = scheduler_db`, `design_only = true`, không trọng số. Graph validation ghi nhận riêng, không tính vào tỉ lệ coverage trace.

Hệ quả (suy luận từ `rca-baselines-v1.json` và `rca-candidates-v1.json`): Graph-aware simple chỉ đi trên cạnh `sync` đã quan sát, nên **không dùng** cạnh này; nó để dành cho engine.

### 1.4. Vòng `course → ai → course`

Vòng gồm `course → ai` (e11, sync), `ai → ai-worker` (e29, async), `ai-worker → course` (e27, sync). Graph **không giả định không có vòng**: giữ cả vòng lẫn self-loop. Thuật toán lan truyền của Graph-aware simple đi trên **đường đơn** (không qua một node hai lần) và giới hạn `max_path_length`, nên luôn dừng và không đếm một đường hai lần. Có test với trace dựng tay chứa vòng và self-loop.

Chi tiết dễ nhầm: nếu chỉ giữ cạnh sync (như Graph-aware simple), vòng **không khép**, vì thiếu chặng async `ai → ai-worker`. Báo cáo validation ghi "graph sync-only không có cạnh `ai-worker → ai`".

### 1.5. Trọng số, lọc nhiễu và artifact

- **Cửa sổ `[start, end)`:** span tính theo thời điểm kết thúc, cặp async theo CONSUMER, metric theo mức tăng counter. Hai cửa sổ liền nhau cộng lại đúng bằng graph cả run.
- **Trọng số `normalized_call_count`:** số lời gọi của cạnh chia tổng lời gọi của các cạnh **cùng bên gọi, cùng loại, cùng nguồn đếm**. Metric (đếm đủ 100%) cho `sync`, `auth`, `dependency`; trace cho `async` (không có counter theo cặp). Cạnh không có series metric thì lùi về trace và chuẩn hóa trong nhóm trace riêng (`count_source`). Không trộn số đếm metric với số đếm trace (một should-fix của review).
- **Lọc nhiễu:** bỏ `ping` khỏi metric (`noise.v1`), bỏ series **thành công** của ba thao tác thăm dò `scheduler-postgres` (`polling.v1`) nhưng **giữ series lỗi**. Mỗi run graph bỏ khoảng 7.500 lời gọi `ping` và 12.300 lời gọi thăm dò thành công.
- **Artifact `dependency-graph.v1`:** node, cạnh (số gọi và số lỗi theo trace và metric), chẩn đoán, sha256 đầu vào. `graph_ref = graph.v1/<run_id>/<start>_<end>@sha256:<sha>` được ghi vào kết quả RCA để truy lại graph nào đã dùng. Tham số lan truyền không nằm trong graph mà thuộc config của phương pháp RCA.

### 1.6. Bảng quy về chủ sở hữu `owner-map.v1`

**Ý chính:** tín hiệu ở hạ tầng được tính cho service **sở hữu** hạ tầng đó. Giống trong bệnh viện: kết quả xét nghiệm máu bất thường thì ghi vào hồ sơ bệnh nhân, không ghi vào hồ sơ "máy xét nghiệm".

| Identity | Quy về ứng viên |
| --- | --- |
| `<service>-postgres` | `<service>`, kể cả khi worker cùng chủ dùng (ví dụ `scheduler-postgres` → `scheduler`) |
| `<service>-rabbitmq` | `<service>`; queue của worker là identity riêng: `ai-worker-rabbitmq` → `ai-worker`, `media-worker-rabbitmq` → `media-worker`, `notification-worker-rabbitmq` → `notification-worker` |
| `media-minio` | `media` |
| `notification-smtp` | `notification-worker` |
| `ai-llm-provider` | **`ai`**, dù tiến trình gọi thật là `ai-worker` |
| `<bên gọi>-<bên nhận>` (HTTP) | `<bên nhận>` nếu là ứng viên (`gateway` thì `None`) |
| `<bên gọi>-identity-token`, `-identity-jwks` | `identity` |

Hạ tầng liệt kê tường minh 16 identity; identity lạ trả `None`, không đoán. Bảng này mà [`08`](08-ai-rca-design.md) mục 2.6 gọi là "đề xuất chờ xác nhận" nay **đã cài** và là nguồn duy nhất cho graph, baseline và engine. Dòng `ai-llm-provider` → `ai` là chỗ quyết định case C3 (mục 4).

### 1.7. Kiểm graph trên 20 run và kết quả

Graph validation so graph với catalogue v2. `fail` khi có lỗi cấu trúc (self-loop sai, cạnh đảo chiều, async quy sai chủ, command lạ…); `warn` khi có cạnh ngoài catalogue, identity lạ, cạnh mất do trace (metric có, trace không), dependency ngoài luồng thiết kế, graph rời. Coverage theo từng cạnh catalogue có ba mức: `trace`, `metric_only`, `missing`; cạnh auth báo riêng.

Chạy trên 4 run train và 16 run pilot:

| Đo | Kết quả |
| --- | --- |
| Trạng thái | **17 `pass`, 3 `warn`** (trace bị lấy mẫu, cạnh mất do trace); 0 lỗi cấu trúc |
| Coverage trace (44 đơn vị, không tính auth) | **39/44** `trace`, 5 `missing` ở 18 run. Riêng `train-…-s1004`: `e08` chỉ có metric. Riêng `pilot-c3-…-s24` (Tempo hết bộ nhớ lúc chạy): 32 `trace`, 6 `metric_only`, 6 `missing` |
| Async | 0 cặp CONSUMER/PRODUCER không ghép được; 38–314 cặp mỗi run, đều quy đúng chủ |
| Liên thông | Mọi run là một khối liên thông gồm đủ 11 service |
| Cạnh auth (12 đơn vị) | 10 có trace ở hầu hết run; `media-identity-token` vắng mọi run; JWKS của `scheduler` vắng ở 16 run (chỉ 3 request tới `scheduler` ở `train-…-s1001`, khóa đã nằm trong cache) |
| Cửa sổ ngắn (`pilot-c6-…-s34`, `identity` bị dừng 5 phút) | Cạnh auth `gateway → identity` 881/881 lời gọi lỗi trong trace; cạnh sync `gateway → identity` 87/87 lỗi |
| Hiệu năng | `normal-mixed` 84 nghìn span: 2,2 s, RSS 0,70 GB; `healthy-spike` 206 nghìn span: 3,1 s, RSS 0,75 GB; `validate-graph` 20 run: 27,6 s, RSS tối đa 1,09 GB |

**Năm cạnh catalogue chưa được workload kích hoạt:**

| Cạnh | Vì sao vắng |
| --- | --- |
| `e08` `gateway → ai` | Chỉ gọi ở bước `setup()` của k6 |
| `e22` `ai → ai-llm-provider` | Như trên; lời gọi provider trong luồng job do `ai-worker` thực hiện |
| `e12` `media → identity` | Chỉ khi đặt avatar, chỉ có ở journey mức 1 |
| `e17` × 2 (`notification`, `notification-worker` → `media-worker`) | Thông báo không đính kèm media |

Đây là **giới hạn của workload**, ghi vào giới hạn của RQ2, không phải lỗi graph.

**Graph trên 6 run validation** (task-08): run khỏe `normal-mixed` và C2 pass với 35 `trace`/9 thiếu (vắng thêm `gateway → scheduler` và `scheduler-worker → media`, luồng theo lịch); `healthy-spike` warn (trace lấy mẫu 52,5%), 39/1/4; C3, C4, C6 pass 39/5. Mọi run thấy đủ bốn loại cạnh quan sát được. `e22` vắng ở mọi run; báo cáo ghi đây là chỗ đáng chú ý vì nó đúng điểm lệch chủ sở hữu của C3. Nguyên nhân từng cạnh vắng trên validation ghi "chưa kiểm".

Review: không must-fix; 6 should-fix đã sửa ở `5753968`. 248 test và ruff đạt.

### 1.8. Quyết định: graph chỉ dùng cho RCA, không dùng để gộp incident

Chốt 25/11/2026: giữ luật gộp incident **theo thời gian** của `incident-e1.v1`; graph chỉ dùng để xếp hạng nguyên nhân. Lý do:

1. **Cô lập đóng góp của graph cho RQ2:** phải so "chỉ điểm bất thường" với "có graph" trên **cùng** incident. Nếu incident đã được gộp nhờ graph thì phía "không graph" cũng mang dấu của graph.
2. Campaign chỉ có **một fault mỗi run**; trên validation mỗi fault run cho đúng một incident ở cả 4 detector. Lợi ích chính của gộp theo graph (tách nhiều sự cố đồng thời) không có ở đây.
3. Graph thiếu cạnh (auth tần suất thấp, `scheduler → scheduler-worker`) có thể **tách nhầm** một fault thành nhiều incident (C6).
4. `incident-e1.v1` đã freeze; đổi phải chọn lại trên validation.

---

## 2. Task-02: barem chấm xếp hạng nguyên nhân (PR #116)

**Ý chính:** harness là "giám khảo". Mọi phương pháp nộp bài theo cùng một mẫu (`RcaIncidentResult` v0); giám khảo kiểm bài đúng luật, mở đáp án niêm phong, tính điểm. Chỉ giám khảo được đọc đáp án.

Công thức Top-K, MRR, conditional/end-to-end đã giải thích ở [`08`](08-ai-rca-design.md) mục 5.2; dưới đây chỉ nêu cái mới và cái đã cài.

### 2.1. Mười ứng viên và luật bài nộp

Danh sách cố định (`service-candidates-v1.json`), cũng là **thứ tự hòa** (tie-break):

```text
identity < course < media < media-worker < notification < notification-worker
         < scheduler < scheduler-worker < ai < ai-worker
```

Thứ tự này chỉ để kết quả lặp lại được, không mang nghĩa "nghi ai trước". File còn có bảng `owners` (`media-worker` → `media`, `notification-worker` → `notification`, `scheduler-worker` → `scheduler`, `ai-worker` → `ai`) cho chỉ số theo chủ sở hữu.

Bài nộp hợp lệ khi: ứng viên thuộc danh sách, mỗi ứng viên tối đa một dòng, **đủ 10** khi `verdict = ranked`, hạng liên tiếp 1..n, điểm không tăng, hòa thì theo tie-break, điểm `null` đứng sau mọi điểm có giá trị; `insufficient_evidence` thì bảng rỗng; cấm có trường `ground_truth`.

### 2.2. Các con số được tính

| Nhóm | Gồm | Mẫu số |
| --- | --- | --- |
| Coverage | `eligible_fault_runs`, `matched_detected_runs`, `rca_output_runs`, `insufficient_evidence_runs`, `rca_output_missing_runs`, `rca_evaluable_runs`, `diagnostic_only_runs`, `rca_coverage` | `rca_coverage = rca_evaluable_runs / eligible_fault_runs` |
| Có điều kiện (conditional) | Top-1, Top-3, MRR, Average Rank | Chỉ run đã phát hiện và có bảng hợp lệ |
| Toàn trình (end-to-end) | Top-1, Top-3, MRR | **Mọi** fault run hợp lệ; không phát hiện, không có bài, `insufficient_evidence`, `diagnostic_only` đều là trượt, 1/hạng = 0 |
| Theo chủ sở hữu (owner-level) | Top-K sau khi gộp `X` với `X-worker` | Chỉ số **phụ** |
| Khớp cơ chế | `ranking[0].mechanism == fault_type` | Chỉ số phụ |

Mọi số báo theo từng case và gộp, kèm số đếm và mẫu số; mẫu số 0 thì `null`.

**Hai luật chống "co mẫu số":**

- `insufficient_evidence` ("tôi không đủ chứng cứ để trả lời") bị tính **trượt** ở end-to-end và giảm `rca_coverage`. Nếu không, một phương pháp có thể né case khó bằng cách từ chối.
- `diagnostic_only` (bài sai định dạng, sai luật xếp hạng, sha256 lệch…) **vẫn ở trong mẫu số** như một lần trượt, "để output sai không làm mẫu số co lại". Đây là must-fix duy nhất của review.

Giống kỳ thi: bỏ giấy trắng hay nộp bài sai mẫu đều là 0 điểm, không được trừ khỏi sĩ số lớp.

### 2.3. Hai mốc "đoán mù"

| Mốc | Cách làm | Trên 4 case MVP |
| --- | --- | --- |
| Xếp hạng hằng | Luôn nộp đúng thứ tự tie-break, không nhìn dữ liệu | Đáp án đứng hạng `identity` 1, `course` 2, `media` 3, `ai` 9 → Top-1 0,25; Top-3 0,75; **MRR = (1 + 0,5 + 0,333 + 0,111)/4 = 0,486** |
| Ngẫu nhiên | Hoán vị đều, seed `f"{seed}:{run_id}:{incident_id}"`, seed 20261130 | Kỳ vọng giải tích Top-1 0,1; Top-3 0,3; MRR ≈ 0,293 |

Chạy thử trên bản sao 5 run pilot với xếp hạng hằng ra đúng Top-1 0,25, Top-3 0,75, MRR 0,486 như tính tay ở protocol mục 18.4. Lưu ý: [`08`](08-ai-rca-design.md) mục 5.3 ghi "MRR ≈ 0,52" cho xếp cố định **tốt nhất** (đặt 4 đáp án ở 4 hạng đầu); mốc hằng thật của harness dùng thứ tự tie-break nên MRR là 0,486.

Ý nghĩa: mốc hằng đã có **Top-3 75%** mà không nhìn dữ liệu. Vì vậy Top-3 gần như không phân biệt được phương pháp; chỉ số chính phải là Top-1 và MRR.

### 2.4. Phần còn lại của harness

- **Thống kê** (bootstrap 10.000 lần phân tầng theo case, McNemar exact hai phía, Holm) **chỉ chạy với `--final-test`**. Trên validation chỉ báo số đếm, vì 4 run không đủ cho kiểm định.
- **Chặn lộ đề:** run split test chỉ chấm được với `--final-test`; code chưa commit bị từ chối trừ `--allow-dirty` (và artifact ghi `analysis_code_dirty`); đáp án phải khớp sha256 của `run_ground_truth_ref`.
- **E4:** mỗi run có `diagnosis_cost` với `correct_at_artifact` (mở tới artifact thứ mấy thì kết luận đúng và giữ đúng tới hết); tổng hợp theo case (trung vị, min, max số artifact và `T_base`).
- **Nơi lưu kết quả:** `results/<analysis_variant_id>/<run_id>/<incident_id>.json` kèm `manifest.json`, để nhiều phương pháp trên cùng run không ghi đè nhau. Schema v0 không đổi.
- `analyst_kind` phải thuộc enum: `rca_engine`, `manual_baseline_auto`, `simplerca_baseline`, `baro_baseline`, `static_threshold_baseline`, `constant_ranking_reference`, `random_ranking_reference`.

269 test, ruff đạt; `evaluate-rca` 0,8 s, RSS 164 MB. Tồn đọng: `evidence_traceable_count` để `null`, làm cùng phần bằng chứng tuần 18.

---

## 3. Bảy baseline, giải thích cho người không chuyên

**Luật chung cho mọi baseline** (protocol 6.1.4, `rca-candidates-v1.json` `common_inputs`): cùng incident của detector **`fused`** (`detector-e1.v1`, `incident-e1.v1`), như engine; cửa sổ phân tích `[onset − 60 s, detected_at]`, trong đó onset là thời điểm bắt đầu ước lượng sớm nhất của các đợt bất thường đã mở tới `detected_at`; **không** dùng `fault_start` (giờ bật lỗi thật là đáp án); dùng artifact đã lọc nhiễu; nộp đủ 10 ứng viên. Tức là mọi đối thủ cùng nhận một hồ sơ vụ án, chỉ khác cách suy luận.

Bảng tóm tắt trước, chi tiết sau:

| Baseline | Hình dung | Nhìn gì | Task |
| --- | --- | --- | --- |
| Max anomaly | "Ai kêu to nhất là thủ phạm" | Điểm bất thường của detector | 03 |
| Earliest anomaly | "Ai kêu đầu tiên là thủ phạm" | Thời điểm vượt ngưỡng | 03 |
| Ngưỡng tĩnh | "Ai vượt nhiều vạch đỏ cố định nhất" | Số tín hiệu vượt ngưỡng tĩnh | 03 |
| Graph-aware simple | "Kêu to cộng thêm điểm nếu người gọi tới mình cũng kêu" | Điểm bất thường + graph sync | 03 |
| `base-manual-auto` | "Kỹ sư trực mở trace, lần theo chỗ ăn thời gian" | Dashboard, trace, log | 04 |
| SimpleRCA | "Đếm số chuông báo động mỗi service" | Metric, trace, log | 05 |
| BARO | "Metric nào lệch xa thói quen nhất sau sự cố" | Chỉ metric | 06 |

### 3.1. Max anomaly (task-03)

- **Nguyên lý:** service có điểm bất thường cao nhất trong cửa sổ đứng đầu.
- **Cài:** điểm = điểm bất thường lớn nhất của ứng viên trong cửa sổ (kể cả cửa sổ chưa vượt ngưỡng). Service im lặng (`telemetry_silent`, mất tín hiệu) coi như điểm vô cực. Cửa sổ của `gateway` chỉ được tính cho ứng viên khi tín hiệu mạnh nhất là một **cạnh** (ví dụ `gateway-identity-token` → `identity` qua owner-map). Ứng viên không có điểm: `null`, xếp sau theo tie-break.
- **Điểm yếu đã biết:** chọn triệu chứng "kêu to" thay vì nguyên nhân. Điểm gắn theo `service` của dòng bất thường; owner-map chỉ dùng cho cửa sổ `gateway`. Vì vậy tín hiệu `edge.duration_p95@ai-worker|ai-llm-provider` ở C3 vẫn thuộc `ai-worker`.

### 3.2. Earliest anomaly (task-03)

- **Nguyên lý:** ai bất thường sớm nhất đứng đầu (như hỏi "ai ho trước tiên trong phòng").
- **Cài:** điểm = `detected_at − window_start` của cửa sổ **vượt ngưỡng** sớm nhất (lớn hơn là sớm hơn). Chưa từng vượt thì `null`.
- **Điểm yếu:** nguyên nhân im lặng hoặc không vượt ngưỡng thì không có điểm và rơi xuống cuối bảng.

### 3.3. Ngưỡng tĩnh (task-03)

- **Nguyên lý:** cách vận hành thủ công cổ điển, đặt vạch đỏ cố định cho tỉ lệ lỗi, độ trễ…, ai vượt nhiều vạch nhất là nghi phạm số một.
- **Cài:** điểm = số khóa tín hiệu khác nhau vượt bộ ngưỡng `loose` của `detector-e1.v1` (gồm `telemetry_silent`); không vượt thì 0. Dùng incident của `fused` chứ không phải incident của detector tĩnh, để chỉ phần xếp hạng khác nhau. `analyst_kind = static_threshold_baseline`.
- So với [`08`](08-ai-rca-design.md) mục 4: "Baseline A" nay vừa là baseline phát hiện (tuần 16) vừa là **baseline RCA**.

### 3.4. Graph-aware simple (task-03)

- **Nguyên lý:** nếu B có vấn đề và A gọi B cũng kêu, thì B có thể là gốc. B được cộng thêm "phần giải thích được" cho triệu chứng ở bên gọi nó.
- **Cài:**

```text
score(s) = a(s) + propagation_weight × P(s)
P(s)     = Σ_u Σ_{đường đơn u → … → s, dài 1..max_path_length cạnh sync đã quan sát} (Π normalized_call_count) × a(u)
```

`a(s)` là điểm Max anomaly của `s`; `u` là service có cửa sổ vượt ngưỡng (kể cả `gateway`). Graph dựng trên `[detected_at − 600 s, detected_at)`. Cửa sổ `gateway` đã quy về ứng viên thì không lan truyền lại (tránh đếm hai lần). `propagation_weight = 0` cho đúng Max anomaly (có test), nên phép so RQ2 giữa hai bên chỉ khác phần graph.

- **Điểm yếu lộ ra trên validation:** lan truyền chỉ **cộng** cho bên bị gọi, không trừ điểm của triệu chứng. Bên bị gọi chỉ vượt lên khi tự nó có bất thường đủ lớn (mục 6.5).
- Lan truyền theo tỉ lệ lưu lượng chia nhỏ điểm triệu chứng của `gateway`; đây là điểm yếu đã biết của luật đơn giản (blueprint 12.5).

Kết quả task-03 trên pilot (bản sao 5 run): cả bốn Top-1 0,75; Max và Graph-aware Top-3 1,0, MRR 0,833; Earliest và ngưỡng tĩnh Top-3 0,75, MRR 0,775; cả bốn trượt C3 (owner-level 1,0). Một run 2,2 s, RSS 0,66–0,70 GB, phần lớn là dựng graph. **Phát hiện bất ngờ:** chạy end-to-end bắt được lỗi làm tròn điểm làm sai thứ tự hòa; sửa bằng cách làm tròn 9 chữ số **trước** khi sắp. Review: 7 should-fix. 288 test.

### 3.5. `base-manual-auto`: mô phỏng kỹ sư trực sự cố (task-04)

**Ý chính:** mô phỏng đúng cách một SRE (kỹ sư vận hành) làm khi có báo động: xem dashboard, mở vài trace lỗi/chậm, lần theo chỗ thời gian bị "ăn" nhiều nhất xuống lời gọi sâu nhất, rồi đổ lỗi cho chủ của lời gọi đó. Mỗi trace là một lá phiếu. Chạy offline trên artifact đã export, không gọi Tempo/Prometheus/Loki thật. Định nghĩa theo ADR-006 mục 3.2 (xem [`08`](08-ai-rca-design.md) mục 4.1).

**Thủ tục đã cài** (`base-manual-auto-v1.json` `procedure`):

1. **Xem dashboard RED:** 2 truy vấn PromQL (tỉ lệ 5xx, p95 theo service) trong `[onset − 60 s, detected_at)`.
2. **Tìm trace** có span lỗi hoặc span dài ≥ `slow_threshold_ms` (1000 ms). Thứ tự mở: trace chạm service đang có triệu chứng trước, rồi trace nhiều span lỗi hơn, span dài hơn, cuối cùng theo `trace_id`. Bước tìm không tính là artifact.
3. **Mở từng trace** (mỗi trace 1 artifact): đi xuống theo **nhánh lỗi/chậm** (span lỗi, span chậm hơn ngưỡng, hoặc span chiếm ≥ `dominant_fraction` = 0,5 thời lượng của cha), kể cả qua nhánh async và lời gọi auth, tới **span CLIENT sâu nhất**. Kết luận: ứng viên sở hữu `dependency_identity` của span đó theo **`owner-map.v1`** (HTTP → bên nhận, hạ tầng → chủ, auth → `identity`). Bên nhận không có span SERVER (C6: `identity` đã dừng) vẫn kết luận được.
4. Trace không kết luận được: 1 truy vấn LogQL theo `trace_id`, lấy log lỗi sớm nhất.
5. **Dừng** khi ứng viên dẫn đầu có `confirm_votes` = 3 phiếu hoặc đã mở `max_traces` = 10 trace.
6. Không có phiếu nào: xếp theo panel 5xx (mọi tỉ lệ bằng 0 thì theo p95), hòa theo tie-break.

Bảng xếp hạng theo số phiếu; ứng viên chạm trace mà không có phiếu được điểm 0; không chạm trace thì `null`. Không dùng điểm bất thường, mô hình đã học, graph model hay đáp án; chỉ dữ liệu trước `detected_at`.

**Vì sao "nhánh chiếm ưu thế" mà không chỉ "ngưỡng chậm".** Span cha luôn dài hơn span con. Nếu chỉ dùng ngưỡng tuyệt đối, luật sẽ dừng ở span vượt ngưỡng **nông nhất** (thường là span ngoài cùng ở `gateway`), không phải chỗ gây chậm. Đi theo con chiếm phần lớn thời gian của cha là cách SRE đọc biểu đồ thác (waterfall) của trace. Review đã bắt đúng lỗi này (bản đầu cài thành "nông nhất vượt ngưỡng"). Quyết định chốt 30/11/2026 (Bách giao agent quyết theo best practice).

**Vì sao ngưỡng tuyệt đối mà không so theo từng route** như [`08`](08-ai-rca-design.md) mục 4.1 gợi ý: số đo pilot cho thấy khoảng cách rất lớn: span CLIENT khỏe p99,9 là 56 ms, SERVER 58 ms, trong khi run fault C2 có 930 span SERVER của `course` ≥ 1 s, C4 có 28 span SERVER của `media`, C3 có 23 span CLIENT của `ai-worker`. Ngưỡng 1000 hoặc 500 ms tách được rõ. Giới hạn đã ghi: span CONSUMER **khỏe** của `notification-worker` dài 1,05–1,13 s, vượt cả hai ngưỡng; được giảm nhẹ vì trace chạm service triệu chứng được mở trước.

**Đếm artifact cho E4** (quy ước `manual-artifacts.v1`): `N_trace` (mỗi trace mở), `N_metric_query` (mỗi panel, luôn 2), `N_log_query` (mỗi truy vấn log). `operation_log` ghi các con số này cùng `fallback_dashboard`, phiếu bầu, và ứng viên dẫn đầu sau mỗi artifact. `T_base` (thời gian máy chạy luật) ghi riêng ở `timings.jsonl`. `operation_log` là **trường thêm** của `RcaIncidentResult` v0, không bump phiên bản schema (trường thêm không đổi nghĩa trường cũ).

**Kết quả pilot** (4 fault run): Top-1 4/4 (C3 đúng qua span chậm `ai-worker → ai-llm-provider` quy về `ai`); 4–5 artifact mỗi incident, đúng từ artifact thứ 3; `T_base` 1,1–1,3 s, RSS khoảng 0,5 GB. Ép đi đường dashboard (`--slow-threshold-ms 100000`, không trace nào được coi là chậm): Top-1 3/4. Review: 1 must-fix (đường dashboard hòa tỉ lệ 5xx sắp theo p95 làm harness loại run) và 6 should-fix. 302 test.

### 3.6. SimpleRCA (task-05)

**Nguồn:** Fang et al. 2025, "Rethinking the Evaluation of Microservice RCA with a Fault Propagation-Aware Benchmark", arXiv 2510.04711v2 mục 3.1.2 (`[L-Fang2025]`). Bài cho thấy luật đếm cảnh báo rất đơn giản này thường ngang hoặc hơn các phương pháp phức tạp ([`07`](07-experiment-concepts.md) mục 11.4).

**Nguyên lý:** mỗi service có một bảng chuông. Chuông reo khi một metric lệch khỏi mức thường, khi trace chậm gấp nhiều lần mức thường, khi log có từ khóa lỗi. Service nhiều chuông reo nhất là nghi phạm số một.

**Cài** (`simplerca-v1.json`):

| Loại chuông | Luật |
| --- | --- |
| Metric | Mỗi (service, bảng, cột) của bảng feature 30 s (`service_windows` 8 cột; `edge_windows` 6 cột quy về **bên gọi**; `queue_windows` 3 cột quy về worker tiêu thụ) reo một lần nếu có cửa sổ trong vùng phân tích thỏa `|x − mean_ref| > k_sigma × std_ref` **hoặc** `x > P95_ref` |
| Im lặng | Service `telemetry_silent` reo một chuông |
| Trace | P95 thời lượng span SERVER/CONSUMER ≥ `m` × P95 tham chiếu, mỗi đoạn ≥ 5 span |
| Log | Có ≥ 1 log chứa `error`, `exception`, `fail`, `timeout` |

"Mức thường" lấy từ **đoạn tham chiếu** ngay trước cửa sổ phân tích (mặc định 600 s), bỏ warmup và khoảng của incident trước; đoạn dưới 60 s thì trả `insufficient_evidence`. Mặc định `k_sigma` 3, `m` 3.

**Tám chỗ khác hoặc bổ sung so với bài** (ghi ở `deviations_from_paper`):

1. Bài nêu "3-sigma hoặc P95" như ví dụ một phía; bản cài dùng công thức hai phía của protocol và reo nếu **bất kỳ** cửa sổ nào trong vùng phân tích vượt.
2. Bài không nêu đoạn tham chiếu; bản cài tự định nghĩa (600 s ngay trước, bỏ warmup và incident trước).
3. Bài không nêu danh sách metric; bản cài dùng mọi cột feature, mỗi (service, bảng, cột) tối đa một chuông.
4. Bài không nói metric thiếu; bản cài tính "im lặng" là một chuông (thêm sau review: thiếu luật này thì C6 đúng chỉ do trùng hợp).
5. P95 trace dùng span SERVER/CONSUMER, cần ≥ 5 span.
6. Thêm từ khóa `timeout`; ngưỡng log là 1.
7. Hòa theo tie-break.
8. **Bài không công bố mã SimpleRCA**; bản cài chỉ đối chiếu được với văn bản.

**Quy về chủ sở hữu:** theo `service.name` như protocol 15.2.1 quy định, không theo owner-map; cạnh quy về bên gọi. Hệ quả: lỗi ở `ai-llm-provider` (C3) tính cho `ai-worker`.

**Giới hạn:** nhiễu nền 20–30 chuông metric mỗi cửa sổ 70 s trên run khỏe (đo trên pilot); service có nhiều metric có điểm nền cao; một metric lệch mạnh không thắng nhiều metric lệch nhẹ.

Pilot: Top-1 0,75, MRR 0,80 (C3 xếp `media`, `ai-worker` trên `ai`); một run 2,2 s, RSS 0,28 GB. Review: 2 must-fix (lint; luật im lặng), 4 should-fix. 313 test.

### 3.7. BARO (task-06)

**Nguồn:** Pham, Ha, Zhang, FSE 2024 (`[L-BARO]`); mã nằm trong RCAEval (giấy phép MIT).

**Nguyên lý:** với mỗi chuỗi metric, so giai đoạn "sau sự cố" với "trước sự cố" bằng thước đo bền với giá trị cực đoan: lấy trung vị và khoảng tứ phân vị (IQR) của đoạn trước làm "thói quen", rồi đo xem đoạn sau lệch bao nhiêu lần độ rộng thói quen (giá trị z). Metric nào lệch xa nhất cho điểm cao nhất; điểm của service là z lớn nhất trong các metric của nó. Bài gốc còn tự tìm thời điểm "đổi trạng thái" bằng Bayesian online change point detection (BOCPD).

Hình dung: so nhiệt độ của từng bệnh nhân với nhiệt độ thường ngày của **chính người đó**, bất kể sốt kéo dài bao lâu; ai lệch xa nhất được khám trước.

**Cài:** gọi nguyên bản hàm `RCAEval.e2e.baro.baro` của RCAEval 1.12.3 (nhóm dependency tùy chọn `baro`, ghim phiên bản và sha256 wheel). Phần đồ án tự viết là **adapter** `export_matrix`, dựng ma trận lưới 5 s từ `metrics.parquet`: `cpu`, `mem`, `workload`, `error`, `latency-90` của service; `dep-workload/dep-error/dep-latency-90@<identity>` quy về **bên gọi**; `queue-messages-ready/unacked/consumers@<queue>` quy về worker. Tiền xử lý giống hàm `process()` của `main.py` gốc.

**Không chạy BOCPD.** Thời điểm chia lấy từ incident: `inject_time = estimated_start_time` (RCAEval vốn cũng nhận `inject_time` từ ngoài). Đoạn trước 600 s, chặn ở hết warmup, bỏ incident trước (giống SimpleRCA, để hai baseline đã công bố cùng luật tham chiếu). Đoạn sau chỉ tới `detected_at − 10 s` (trừ độ trễ thu thập), vì baseline phải phân tích tại `detected_at`, thường chỉ có 1–2 phút dữ liệu sau. Ma trận giữ **mọi** metric testbed export, không chọn nhóm metric theo kết quả.

**Kiểm adapter trên RCAEval RE2-TT** (phần Train-Ticket của bộ RE2, 90 case lỗi CPU, MEM, DISK, SOCKET, DELAY, LOSS):

| Đo | Kết quả |
| --- | --- |
| Ranking của `main.py` gốc so với đường adapter | **Giống hệt 90/90 case** |
| AC@1 / AC@3 / Avg@5 | **0,667 / 0,822 / 0,80**, khớp số công bố (0,67; 0,82; 0,80) |
| Avg@5 theo loại lỗi | CPU 0,72; MEM 0,99; DISK 1,0; SOCKET 0,83; DELAY 0,63; LOSS 0,64, khớp README RCAEval |
| Dữ liệu | Zip Zenodo 2,8 GB chỉ đọc phần cần bằng HTTP Range: 67 MB nén, 555 MB giải nén |
| Chi phí | `main.py` 19 s cho 90 case (0,2 s/case, RSS 0,23 GB); đường adapter 0,6–0,9 s/case |

(AC@k: tỉ lệ case có đáp án trong k hạng đầu; Avg@5: trung bình AC@1 tới AC@5.) Vì chạy đủ 90 case khá rẻ, **bước 1 của E6 (tái lập số của BARO) đã xong**; phần còn lại của E6 (chạy engine trên RCAEval) vẫn là Target. Phép kiểm RE2 đặt trong gói `evaluation` vì nó đọc đáp án RE2; gói `rca` không đọc đáp án (có test kiểm import).

**Phát hiện bất ngờ:** đọc CSV bằng pyarrow làm lệch bit cuối của vài giá trị, đủ đổi thứ tự cuối bảng; phải dùng `pandas.read_csv` như `main.py`. Lưu ý trung thực: phép so RE2 chỉ phủ phần tiền xử lý và lời gọi `baro()`; phần dựng ma trận từ counter/histogram của testbed chỉ có unit test.

**Bảy chỗ khác bài gốc/RCAEval** (`deviations_from_reference`): không BOCPD; đoạn sau ngắn; đoạn trước chặn ở warmup; cắt theo thời gian thay số dòng (lưới 5 s thay 1 s); ma trận khác RE2 (không có diskio, socket; thêm dependency và hàng đợi); bỏ incident trước; mọi cột hằng thì `insufficient_evidence`.

**Giới hạn đã biết:** chỉ bắt lệch **lên**; cột hằng ở đoạn trước bị bỏ (`drop_constant`), nên lỗi và hàng đợi bằng 0 lúc khỏe không bao giờ góp điểm; số cột lệch giữa service (pilot C4: `media-worker` 48 cột, `identity` 6); cột dependency đổ lỗi cho bên gọi (pilot C4: `media-worker_dep-latency-90@media-minio` z 200 trên `media` z 188,9); cột thưa bị điền 0 làm z phóng đại; service bị dừng thì metric thành hằng (Collector giữ giá trị cuối khoảng 5 phút); `T_base` không gồm dựng ma trận (khoảng 16–17 s mỗi run, RSS 1,7–2,0 GB).

Pilot 5 run: Top-1 0,25, Top-3 1,0, MRR 0,583. 336 test.

---

## 4. Luật C3 đã chốt: `ai` hay `ai-worker`

**Ý chính:** C3 làm chậm LLM provider. Tiến trình thật sự gọi provider là `ai-worker`, nhưng đáp án ghi `ai` (chủ của provider). Đây là điểm lệch #2 trong [README](README.md) (17/11/2026), ghi "còn mở". Nay **đã giải quyết**, và giải quyết bằng **luật cố định khai báo trước**, không bằng cách chọn trên validation.

**Luật:** mọi phương pháp dùng chung `owner-map.v1`, trong đó `ai-llm-provider` → `ai`. `base-manual-auto` kết luận theo `dependency_identity` của span CLIENT sâu nhất qua bảng này, nên ở C3 span chậm `ai-llm-provider` (do `ai-worker` phát) quy về `ai`. Đây đúng là phương án [`08`](08-ai-rca-design.md) mục 4.1 gợi ý ("cho baseline dùng cùng bảng quy đổi" với engine), để engine không "thắng nhờ quy ước".

**Dòng thời gian của quyết định:**

| Bước | Ở đâu |
| --- | --- |
| Cài `owner-map.v1` | task-01, PR #115 (30/11/2026) |
| Thủ tục bước 3 của `base-manual-auto.v1` kết luận qua owner-map | task-04, PR #118 (30/11/2026) |
| Khai là luật cố định (`fixed_rules.owner_map`, `fixed_rules.base_manual_auto_procedure`) | `rca-candidates.v1`, PR #121, trước lần chấm validation đầu tiên |
| Freeze | `rca-e2.v1` (PR #122) và bản đăng ký trước tuần 19 ([`final-test-preregistration-v1.md`](../architecture/final-test-preregistration-v1.md)); owner-level Top-K ghi là chỉ số **phụ**, không thay chỉ số chính |

**Vì sao các baseline khác trượt C3** (validation):

| Baseline | Xếp đầu ở C3 | Hạng của `ai` | Top-1 owner-level (4 run) | Vì sao |
| --- | --- | --- | --- | --- |
| Max, Earliest, ngưỡng tĩnh, Graph-aware simple | `ai-worker` | 3 / 10 / 10 / 3 | **4/4** | Tín hiệu `edge.duration_p95@ai-worker\|ai-llm-provider` gắn theo `service` của dòng bất thường; owner-map chỉ dùng cho cửa sổ `gateway`. Gộp `ai-worker` với `ai` thì đúng |
| SimpleRCA | `notification` | 7 | 3/4 | Theo `service.name` (nên dù có thấy provider chậm cũng tính cho `ai-worker`), **và** bị nhiễu nền: `notification` gom 9 chuông nhỏ |
| BARO | `media` | 4 | 2/4 | Theo bên gọi (như SimpleRCA), **và** một cột thưa `dep-workload@media-minio` cho z 48,0 |

Như vậy chỉ bốn baseline dựa trên điểm bất thường là "đúng theo chủ sở hữu nhưng sai theo tên tiến trình". SimpleRCA và BARO trượt C3 vì nhiễu, **không** đúng ở owner-level. SimpleRCA và BARO quy theo `service.name`/bên gọi là theo đúng quy định của protocol 15.2.1 cho baseline đã công bố, không phải sơ suất.

**Lưu ý trung thực cho bảo vệ** (thông tin tuần 18, protocol 6.1.5): engine cũng đúng C3 nhờ chính luật quy về chủ sở hữu này, "không có bằng chứng độc lập từ `ai`". Tức là nỗi lo "engine thắng nhờ quy ước" đã được tránh **giữa engine và `base-manual-auto`** (cả hai cùng luật), nhưng owner-map vẫn là nguồn khác biệt giữa engine với bốn baseline điểm bất thường. Khi báo cáo, phải đặt cột owner-level cạnh Top-1 để người đọc thấy điều này.

---

## 5. Task-07: khai báo trước tập ứng viên `rca-candidates.v1` (PR #121)

**Ý chính:** trước khi chấm bất kỳ baseline nào trên validation, viết sẵn **mọi giá trị tham số sẽ thử** và **luật chọn**, rồi merge vào `main`. Như nộp danh sách món dự thi trước khi ban giám khảo nếm, để không ai nấu thêm món sau khi biết khẩu vị giám khảo.

### 5.1. Vì sao và bằng chứng thời gian

Protocol 6.1.2: không gian ứng viên phải commit trong config có version **trước** lần chạy validation đầu tiên dùng nó. Kiểm bằng thời gian: merge `6229cd6` lúc **11:18:55 UTC** 30/11; dòng `setup` của ledger lúc 11:32:00 UTC; lần chấm đầu tiên (`score_started`) lúc **11:32:04 UTC** trên commit `bcebf88` (hậu duệ của `6229cd6`). Review PR #121 bằng agent riêng **không đọc số đo validation**.

### 5.2. Đầu vào chung và luật cố định

Detector nuôi RCA là `fused` của `detector-e1.v1` (ngưỡng phân vị 99,9%), incident `incident-e1.v1`. Lý do: protocol 15.2.1 yêu cầu baseline dùng cùng cửa sổ incident do detector của engine khai báo, và engine dùng điểm hợp nhất; không chọn detector theo kết quả.

Những thứ **cố định, không chọn**, kèm lý do:

| Luật cố định | Lý do |
| --- | --- |
| `lookback_seconds` 60 cho mọi baseline | Hai cửa sổ 30 s, giữ cửa sổ vượt đầu tiên; để chỉ phần xếp hạng khác nhau |
| Owner-map, tie-break, điểm thiếu, seed 20261130 | Không phải tham số hiệu năng |
| Graph-aware: chỉ cạnh sync, graph 600 s | Cạnh sync thưa nhất `ai-worker → course` chỉ 4–12 lời gọi / 600 s, `ai-worker → media` 2–4 / 600 s (pilot) |
| Ngưỡng tĩnh: bộ `loose` | Đã chọn ở tuần 16 |
| `base-manual-auto`: `confirm_votes` 3, đếm `manual-artifacts.v1`, thủ tục và luật xếp hạng | Mỗi biến thể thủ tục là một chiều mới trên chỉ 4 run |
| SimpleRCA: luật `either`, 4 từ khóa, ngưỡng log 1, ≥ 5 span, tham chiếu ≥ 60 s | Chọn thêm trên 4 run dễ khớp nhiễu |
| BARO: bước 5 s, đoạn sau = đoạn trước, RCAEval 1.12.3, `dk_select_useful` false | Giữ gần bản gốc |

### 5.3. Không gian chọn: 27 tổ hợp

Giá trị đứng đầu là mặc định.

| Baseline | Tham số | Ứng viên | Số tổ hợp |
| --- | --- | --- | ---: |
| Max anomaly, Earliest anomaly, ngưỡng tĩnh | không có | — | 1 + 1 + 1 |
| Graph-aware simple | `max_path_length` × `propagation_weight` | {2, 1, 3} × {0,5; 1,0} | 6 |
| `base-manual-auto` | `slow_threshold_ms` × `dominant_fraction` × `max_traces` | {1000, 500} × {0,5; 0,8} × {10, 5} | 8 |
| SimpleRCA | `k_sigma` × `m` × đoạn tham chiếu | {3, 2} × {3, 2} × {600, 300} s | 8 |
| BARO | đoạn trước = đoạn sau | {600, 300} s | 2 |
| **Tổng** | | | **27** |

Vài lý do chọn ứng viên: `max_path_length` 3 là mức bão hòa (đường sync đơn dài nhất trong catalogue là `ai-worker → course → media → identity` và `gateway → course → media → identity`); trọng số 0 không đưa vào vì trùng Max anomaly; `max_traces` 5 là số nhỏ nhất vẫn đủ đa số cho 3 phiếu.

### 5.4. Luật chọn

Mỗi baseline chọn độc lập trên 4 fault run validation:

1. Nhiều run trúng **Top-1 end-to-end** hơn thắng.
2. Hòa thì tổng reciprocal rank (tổng 1/hạng) lớn hơn thắng (làm tròn 9 chữ số).
3. Vẫn hòa thì `tie_rank` nhỏ hơn thắng. `tie_rank` xếp theo số tham số lệch mặc định (ít trước), rồi theo thứ tự liệt kê; `tie_rank` 1 là mặc định.

Lý do: Top-1 end-to-end là chỉ số chính của E2. Với 4 run, Top-1 chỉ có 5 mức (0/4 tới 4/4) nên hòa là chuyện thường; đẩy hòa về mặc định giảm nguy cơ khớp nhiễu. **Chi phí E4 không dùng để chọn.** Mỗi tổ hợp chấm đúng một lần; không thêm tổ hợp sau khi xem kết quả; muốn đổi phải ra `rca-candidates.v2`.

### 5.5. Ghim và công bố

- Ghim sha256 của 10 config (`rca-baselines`, `base-manual-auto`, `simplerca`, `baro`, `service-candidates`, `owner-map`, `graph`, `detector-e1`, `incident-e1`, `rca-evaluation`) và 6 incident record `fused` của validation. Test kiểm mọi khóa `model.parameters` của từng baseline phải nằm trong không gian chọn hoặc luật cố định.
- **Công bố trung thực** (`disclosure`): tác giả đã biết kết quả phát hiện trên validation (ví dụ độ trễ C3 khoảng 737 s) khi đặt lookback, đoạn tham chiếu, cửa sổ graph; một số luật (ví dụ `dominant_fraction`) được thêm khi đã có pilot, nên pilot không phải dữ liệu ngoài mẫu.
- **Rủi ro biết trước** (`known_risks`): 4 fault run nên chênh lệch không có ý nghĩa thống kê; ngân sách chọn không đều (8 tổ hợp so với 1); mọi baseline chịu cùng lỗi phát hiện của `fused`; span consumer khỏe của `notification-worker` vượt cả hai ngưỡng chậm.

10 ca test mới, tổng 346 test.

---

## 6. Task-08: chấm trên validation, chọn, freeze (PR #122)

### 6.1. Thực thi

Lệnh `select-rca-baselines` chạy các bước `setup → prepare → score → select → freeze → graph → report`. Ledger (sổ ghi chỉ thêm) chặn code chưa commit, chặn chấm lại, chặn commit không chứa `6229cd6`, chặn đầu vào lệch sha256. Bước `prepare` sinh lại bảng điểm bất thường `fused` và `static` từ feature 30 s; cả 12 bảng trùng sha256 với incident record của tuần 16.

Ledger 69 dòng: `setup`, `prepare`, 29 cặp `score_started`/`score` (27 tổ hợp + 2 mốc; không có `score_failed`), 7 `select`, `freeze`, `graph`. Bước `graph` lần đầu chạy sau `freeze` nên ghi "code bẩn"; đã chạy lại riêng bước này trên commit sạch `f9ff8ca` (dòng 69), nội dung graph không đổi. Một lượt khoảng 4 phút; BARO dựng ma trận khoảng 17 s và RSS khoảng 2 GB mỗi run.

### 6.2. Bảng kết quả (tổ hợp đã chọn, end-to-end, 4 fault run)

| Phương pháp | Top-1 | Top-3 | MRR | Hạng TB | Top-1 owner | C2 | C3 | C4 | C6 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **`base-manual-auto`** | **4/4** | 4/4 | **1** | 1 | 4/4 | 1 | **1** | 1 | 1 |
| Max anomaly | 3/4 | 4/4 | 0,833 | 1,5 | 4/4 | 1 | 3 | 1 | 1 |
| Graph-aware simple | 3/4 | 4/4 | 0,833 | 1,5 | 4/4 | 1 | 3 | 1 | 1 |
| SimpleRCA | 3/4 | 3/4 | 0,786 | 2,5 | 3/4 | 1 | 7 | 1 | 1 |
| Earliest anomaly | 3/4 | 3/4 | 0,775 | 3,25 | 4/4 | 1 | 10 | 1 | 1 |
| Ngưỡng tĩnh | 3/4 | 3/4 | 0,775 | 3,25 | 4/4 | 1 | 10 | 1 | 1 |
| BARO | 2/4 | 2/4 | 0,625 | 2,5 | 2/4 | 1 | 4 | 1 | 4 |
| Mốc hằng | 1/4 | 3/4 | 0,486 | 3,75 | 1/4 | 2 | 9 | 3 | 1 |
| Mốc ngẫu nhiên | 0/4 | 1/4 | 0,243 | 6 | 0/4 | 2 | 9 | 9 | 4 |

(Cột C2–C6 là hạng của đáp án. Ví dụ Max anomaly: hạng 1, 3, 1, 1 → MRR = (1 + 1/3 + 1 + 1)/4 = 0,833.)

- **Coverage = 1** cho mọi phương pháp: cả 4 fault run có incident khớp và mọi phương pháp đều ra bảng; không ai trả `insufficient_evidence`. Vì vậy conditional trùng end-to-end.
- Mốc ngẫu nhiên thấp hơn kỳ vọng giải tích (0,1; 0,293); với 4 run, độ lệch này không có nghĩa.
- **Ai xếp đầu:** C2 mọi phương pháp chọn `course` (đúng). C3 (đúng `ai`): bốn baseline điểm bất thường chọn `ai-worker`, `base-manual-auto` chọn `ai`, SimpleRCA chọn `notification`, BARO chọn `media`. C4 (đúng `media`): mọi phương pháp chọn `media`. C6 (đúng `identity`): mọi phương pháp chọn `identity` trừ BARO chọn `course`.

Nói gọn: **C3 là case duy nhất tách các phương pháp**, cộng thêm C6 tách BARO.

### 6.3. Kết quả chọn từng baseline

| Baseline | Kết quả | Quyết bởi |
| --- | --- | --- |
| Max, Earliest, ngưỡng tĩnh | 1 tổ hợp (mặc định) | Không có tham số |
| Graph-aware simple | `max_path_length` 2, `propagation_weight` 0,5 (mặc định). 4 tổ hợp hòa 3/4, MRR 0,833; `max_path_length` 1 có MRR 0,812 (C3 hạng 4) | `tie_rank` |
| `base-manual-auto` | 1000 ms, 0,5, 10 (mặc định). **Cả 8 tổ hợp 4/4, MRR 1** | `tie_rank` |
| SimpleRCA | **`k_sigma` 2**, `m` 3, tham chiếu 600 s (`simplerca-r4`, `tie_rank` 4): 3/4, MRR 0,786. Mặc định (`r1`) chỉ 2/4, MRR 0,619. `m` không đổi kết quả (`r4` hòa `r7`) | Top-1, rồi `tie_rank` giữa r4 và r7 |
| BARO | 600 s (mặc định). Hòa 2/4; 600 s MRR 0,625 so với 300 s MRR 0,598 (C6 hạng 4 so với 7) | MRR |

Tổng: mặc định ở **6/7 baseline**. SimpleRCA là **baseline duy nhất lệch mặc định**, và phải báo cạnh kết quả test (protocol 15.2.1).

**Vì sao SimpleRCA chọn `k_sigma` 2, và vì sao điều này mong manh.** Toàn bộ khác biệt nằm ở **một run, C6**. Với `k_sigma` 3, `identity` (đã bị dừng) chỉ có 2 chuông (im lặng và bộ nhớ), xếp sau `course` và `media` (hạng 3). Hạ xuống `k_sigma` 2 thì `identity` có thêm ít nhất chuông `call_count` của cạnh `identity-postgres` và `latency_p99`, đạt 5 chuông so với 4 của `course`, lên hạng 1. Một run lật được lựa chọn, sau khi thử 8 tổ hợp: đúng kiểu "ngân sách chọn không đều" đã ghi trong `known_risks`. Nhận xét của người viết: đây là lý do nên đọc kết quả test của SimpleRCA cùng ghi chú "đã chọn qua 8 tổ hợp, thắng mặc định nhờ một run".

### 6.4. Chi phí chẩn đoán E4 của `base-manual-auto`

| Case | N_trace | N_metric_query | N_log_query | Tổng artifact | Đúng từ artifact | T_base (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| C2 | 3 | 2 | 0 | 5 | 3 | 0,297 |
| C3 | 1 | 2 | 0 | 3 | 3 | 0,375 |
| C4 | 3 | 2 | 0 | 5 | 3 | 0,258 |
| C6 | 3 | 2 | 0 | 5 | 3 | 0,299 |

- **3–5 artifact**, đúng từ artifact thứ 3 ở cả 4 run. Artifact thứ 3 luôn là **trace đầu tiên** được mở sau hai panel dashboard: trace đầu đã cho kết luận đúng, hai trace sau chỉ xác nhận cho đủ 3 phiếu.
- C3 chỉ có **một** trace chậm trong cửa sổ, nên dừng sau 3 artifact (không đủ 3 phiếu nhưng hết trace để mở).
- Không case nào cần truy vấn log.
- `T_base` **0,26–0,38 s** mỗi incident: thời gian máy chạy luật trên artifact đã export, chưa gồm độ trễ thu thập. Đây là số của máy, **không** so trực tiếp với thời gian của người. (Pilot ghi 1,1–1,3 s; nguồn không giải thích chênh lệch.)

Hệ quả (nhận xét của người viết, khớp với 08 mục 5.4 đã cảnh báo): trên 4 case MVP, con số E4 của baseline gần như **không phân biệt case**, vì case nào cũng đúng ngay ở trace đầu.

### 6.5. Phân tích từng lần trượt (error analysis)

| Baseline | Run | Xếp đầu | Hạng đáp án | Giải thích |
| --- | --- | --- | --- | --- |
| Max anomaly | C3 | `ai-worker` (499,8) | 3 (`ai` 0,42) | Chủ sở hữu khác `service.name`: độ trễ provider hiện ở cạnh do `ai-worker` gọi |
| Graph-aware simple | C3 | `ai-worker` (499,8) | 3 (`ai` 136,7; `course` 167,0) | Lan truyền cộng điểm cho `course` và `ai` nhưng không trừ điểm `ai-worker`. Ngay cả trọng số 1: `ai` 273,0 vẫn sau `ai-worker` 499,8 và `course` 333,6. Thiếu cạnh `ai-worker → ai` trong graph sync chỉ là phụ |
| Earliest anomaly | C3 | `ai-worker` (vượt từ 85 s trước `detected_at`) | 10 | `ai` không có cửa sổ vượt nên không có điểm; ứng viên không điểm xếp sau mọi ứng viên có điểm, và `ai` đứng thứ 9 trong thứ tự hòa, chỉ trước `ai-worker` (vốn có điểm), nên rơi xuống cuối |
| Ngưỡng tĩnh | C3 | `ai-worker` (2 khóa vượt) | 10 (`ai` 0 khóa) | `service.downstream_latency_p95@ai-worker` vượt 2 s |
| SimpleRCA | C3 | `notification` (9 chuông) | 7 (`ai` 3) | Nhiễu nền: P95 span SERVER 9 ms so với 2 ms tham chiếu; `duration_mean` của `notification-postgres` |
| BARO | C3 | `media` (z 48,0) | 4 (`ai` 7,4; `ai-worker` 30,1 từ CPU) | Cột thưa `dep-workload@media-minio`, IQR tham chiếu nhỏ. Giả thuyết: cột latency `ai-llm-provider` bị `drop_constant` bỏ (chưa đối chiếu ma trận) |
| BARO | C6 | `course` (bộ nhớ z 6,4) | 4 (`identity` `mem` 4,7; `cpu` 2,0) | Giả thuyết chưa kiểm: BARO không có tín hiệu im lặng và chỉ bắt lệch lên; một phần triệu chứng ở `gateway` |

Bốn nhóm nguyên nhân:

1. **Chủ sở hữu khác `service.name` (C3):** làm trượt cả bốn baseline điểm bất thường; owner-level của chúng đều 4/4. Đây là chỗ engine tuần 18 có thể tách bằng quan hệ async và owner-map.
2. **Nhiễu nền khi gộp nhiều tín hiệu nhỏ** (SimpleRCA, BARO): service nhiều metric hoặc nhiều cạnh có lợi thế.
3. **Service im lặng (C6):** baseline nào xử lý `telemetry_silent` (Max, ngưỡng tĩnh, SimpleRCA) đều đúng; BARO không có luật này nên trượt.
4. **Triệu chứng ở `gateway`:** không làm trượt baseline điểm bất thường nào; ở C6 Max anomaly xếp `identity` đầu nhờ tín hiệu im lặng và cạnh `gateway-identity` quy về `identity`.

### 6.6. Freeze `rca-e2.v1` và tái lập

- `configs/rca-e2-v1.json` (`rca-e2.v1`), **một file cho cả 7 baseline**: mỗi baseline có `combination_id`, `tie_rank`, `overrides`, `config_ref`, `analyst_kind`, evaluation artifact và file lựa chọn kèm sha256. Lineage gồm sha256 của tập ứng viên và 10 config, detection artifact, evaluation config, dataset manifest, sha256 ledger lúc freeze (67 dòng đầu), commit.
- Ở test, mỗi baseline chạy bằng config gốc cộng `overrides`; `config_ref` phải bằng giá trị đã freeze. Dùng nguyên cho bảng E2 tuần 20, **không chọn lại**.
- **Tái lập:** lượt thứ hai trên commit `4a1e3ff` vào thư mục riêng: prediction của **29/29** tổ hợp cùng sha256, file lựa chọn của 7 baseline giống hệt; khác nhau chỉ ở `code_tree` vì `configs/rca-e2-v1.json` đã được thêm.
- **Lệch nhỏ đã ghi** so với phần `execution` của tập ứng viên (không sửa được vì đã ghim): dòng `score` không lặp sha256 tập ứng viên và detection artifact (có ở `setup`); prediction nằm ở `artifacts/rca-validation-v1/results/<variant>/` (không commit) và bản chép ở `evaluations/rca-validation-v1/predictions/<variant>/`; config freeze là một file cho cả 7 baseline; ledger và `rca-e2-v1.json` ghi đường dẫn tuyệt đối của dataset manifest (runner đã sửa để so theo sha256 và `dataset_id`); trường kiểm commit trong ledger vẫn mang tên `contains_candidates_v2_merge` (dùng lại hàm của phần phát hiện) nhưng giá trị là `6229cd6`.

355 test.

---

## 7. Vì sao `base-manual-auto` mạnh như vậy, và điều đó có nghĩa gì

**Ý chính:** baseline mô phỏng SRE đúng 4/4 ở cả 8 tổ hợp, với 3–5 thứ phải mở và kết luận đúng ngay từ trace đầu tiên. Điều này không phải lỗi thiết kế baseline, mà phản ánh đúng testbed: **trace đã nối xuyên RabbitMQ** và 4 case MVP có lỗi nằm ngay ở service gốc.

### 7.1. Lý do kỹ thuật

1. **Trace nối xuyên RabbitMQ.** Testbed v2 truyền ngữ cảnh trace qua message, nên một trace đi được từ request ban đầu, qua outbox và RabbitMQ, sang worker tiêu thụ lệnh và các lời gọi của worker. Protocol 15.1 ghi: ở các case MVP, span lỗi/chậm của nguyên nhân **nằm ngay trong trace**. Card task-04 gọi đây là baseline "gần TraceRCA" (phương pháp RCA dựa trên trace).
2. **Lỗi nằm ngay ở service gốc, và tạo span rất khác thường.** Khoảng cách giữa "khỏe" và "lỗi" lớn: span khỏe p99,9 khoảng 56–58 ms, còn run C2 có 930 span SERVER của `course` ≥ 1 s. Vì vậy ngưỡng 500 hay 1000 ms, `dominant_fraction` 0,5 hay 0,8, `max_traces` 5 hay 10 đều cho cùng kết luận; validation không phân biệt được tham số của nó.
3. **Kết luận theo cùng quan niệm với đáp án.** Luật đổ lỗi cho **chủ** của `dependency_identity` qua `owner-map.v1`, trùng quan niệm "hạ tầng thuộc về ai" của ground truth. C3 (có nguồn): span chậm `ai-llm-provider` do `ai-worker` phát → `ai`. C6 (luật có test riêng): span CLIENT tới `identity` lỗi, bên nhận không có span SERVER vì đã dừng, vẫn kết luận `identity`. C2 (minh họa của người viết, suy từ cơ chế chèn trễ `course → course-postgres`): span CLIENT chậm sâu nhất là `course-postgres` → `course`. Nhận xét của người viết: điểm 3 là lý do baseline này đúng C3 trong khi các baseline điểm bất thường trượt.

Trên pilot, khi ép baseline không dùng được trace (ngưỡng chậm 100.000 ms, chỉ còn dashboard), Top-1 rơi còn 3/4. Nghĩa là sức mạnh của nó đến **gần như hoàn toàn từ trace**.

### 7.2. Ý nghĩa với luận điểm của đồ án

- Câu "AI tìm ra nguyên nhân mà người truy vết thủ công không tìm ra" **không đứng được** trên 4 case MVP khi telemetry đầy đủ. Protocol 15.1 và ADR-007 đã lường trước: giá trị của engine phải chứng minh bằng chi phí, độ ổn định và độ bền, không bằng lập luận "người không tìm ra". Kết quả phải báo nguyên trạng.
- Quyết định chốt 30/11/2026: **không đổi case hay baseline để tạo khoảng cách**; ghi rủi ro "baseline mạnh" làm đầu vào cho tuần 18. Hướng cho engine: phân biệt chủ sở hữu (C3), chịu được telemetry suy giảm (RQ4/E3), chất lượng bằng chứng và lời giải thích; báo nguyên trạng nếu baseline ngang engine.
- Hệ quả ở tuần 19 (xem [`17`](17-week-19-freeze-and-preregistration.md) mục 5.3): luận điểm được chia ba vế: (1) ngang quy trình thủ công khi đủ telemetry (E2, mô tả); (2) **vượt quy trình thủ công khi quan sát thiếu**: E3 thành giả thuyết chính, có kiểm định; (3) tiết kiệm công sức: E4 (số thứ phải mở), không tuyên bố "nhanh hơn người X lần".
- Nhận xét của người viết: điểm yếu tự nhiên của `base-manual-auto` là phụ thuộc trace. Đó chính là chỗ E3 nhắm vào (giữ 10% trace, bỏ hẳn trace). Nhưng cũng cần nhớ: khi mất trace nó vẫn còn đường dashboard (pilot 3/4 khi ép fallback), nên không chắc engine sẽ thắng rõ.

---

## 8. Những gì đã thay đổi so với thiết kế ban đầu

Thiết kế ban đầu là [`08-ai-rca-design.md`](08-ai-rca-design.md) và [README](README.md) (trạng thái 17/11/2026).

| Thiết kế cũ | Thực tế sau tuần 17 | Lý do / nguồn |
| --- | --- | --- |
| 08 mục 2.6: "với mỗi run/ô, engine dựng graph" | Graph dựng cho cả run hoặc cửa sổ `[start, end)` bất kỳ; Graph-aware simple dùng 600 s trước `detected_at`. Module graph là code dùng chung, không riêng của engine | Cạnh sync thưa (vài lời gọi / 600 s); README training |
| 08 mục 2.6: `shared-resource` là "Target, cần cho C1" | **Đã có trong schema** `graph.v1` dưới dạng cạnh `design_only`, không trọng số; dùng làm prior vẫn là Target | `graph-v1.json`, blueprint 11.4 |
| 08 mục 2.6: async là "cặp PRODUCER → CONSUMER" | Thêm luật bên phát là **chủ của lệnh** theo command catalogue (vì relay outbox), luật riêng cho `ai.document.extract` | `graph-v1.json` |
| 08 mục 2.6: bảng quy về chủ sở hữu "là đề xuất chờ xác nhận" | **Đã cài** `owner-map.v1`: thêm identity RabbitMQ của worker, alias `notification-rabbitmq`, identity lạ trả `None` | task-01 |
| 08 mục 2.6: cạnh `scheduler → scheduler-worker` thêm như cạnh thiết kế | Đã cài như `handoff_edges` (`shared-resource`, `scheduler_db`); Graph-aware simple không dùng | `graph-v1.json` |
| 08 mục 2.6: vòng `course → ai → course` phải giới hạn độ dài đường | Đã cài: đường đơn, `max_path_length` ∈ {1, 2, 3}, chọn 2. Thêm: vòng có một chặng async nên trong graph sync vòng không khép | `baselines.py` `propagate` |
| 08 chưa có kết quả graph validation | 17 pass/3 warn trên 20 run, coverage 39/44, năm cạnh chưa kích hoạt, auth báo riêng | task-01 |
| 08 mục 4: ngưỡng cố định chỉ là baseline phát hiện | Cũng là **baseline RCA** (đếm khóa vượt bộ `loose`) | task-03 |
| 08 mục 4: BARO "tìm thời điểm đổi trạng thái (BOCPD)" | **Không chạy BOCPD**; thời điểm chia là `estimated_start_time`, đoạn sau chặn ở `detected_at − 10 s`. Đã tái lập 90/90 case RE2-TT, AC@1 0,667 | task-06; protocol 15.4 |
| 08 mục 4: SimpleRCA "3-sigma/P95, trace chậm ≥ 3 lần" | Đúng với mặc định, nhưng giá trị **đã chọn là `k_sigma` 2**; thêm luật im lặng và tám chỗ khác bài; bài không công bố mã | task-05, task-08 |
| 08 mục 4: Graph-aware simple yếu vì "không thấy cạnh bất đồng bộ" | Điểm yếu thật trên validation: lan truyền chỉ cộng, không trừ điểm triệu chứng | RPT mục 6 |
| 08 mục 4.1 (và README #2): quy về chủ sở hữu ở C3 "còn mở" | **Đã giải quyết**: dùng chung `owner-map.v1`, `ai-llm-provider` → `ai`; luật cố định trước validation, freeze ở `rca-e2.v1` và bản đăng ký trước | mục 4 của file này |
| 08 mục 4.1: "chậm" nên so theo từng route | Ngưỡng tuyệt đối 1000 ms (chọn trong {1000, 500}) cộng luật nhánh chiếm ưu thế `dominant_fraction` 0,5 | Khoảng cách khỏe/lỗi rất lớn; giới hạn: consumer `notification-worker` 1,05–1,13 s |
| 08 mục 4.1: "sâu nhất" | Định nghĩa cụ thể: span CLIENT sâu nhất **trên nhánh lỗi/chậm**; thêm dashboard RED, thứ tự mở trace, 3 phiếu, log fallback, dashboard fallback | task-04 |
| 08 mục 4.1: "nhiều khả năng baseline cũng tìm ra `identity` ở C6 (chưa kiểm chứng)" | **Đã kiểm**: hạng 1 trên pilot và validation | task-04, task-08 |
| 08 mục 5.2: chỉ có conditional và end-to-end | Thêm `diagnostic_only` (trượt, vẫn trong mẫu số), owner-level, khớp cơ chế, `rca_output_missing_runs`; thống kê chỉ chạy với `--final-test` | task-02 |
| 08 mục 5.3: mốc hằng MRR ≈ 0,52 | Mốc hằng thật (thứ tự tie-break) MRR **0,486**; Top-1 0,25, Top-3 0,75 khớp | task-02 |
| 08 mục 5.4: chưa có số artifact | `base-manual-auto` 3–5 artifact, đúng từ artifact thứ 3, `T_base` 0,26–0,38 s | task-08 |
| 08 mục 2.9: nơi lưu `results/<run_id hoặc ngày>/` | `results/<analysis_variant_id>/<run_id>/<incident_id>.json` + `manifest.json`; `operation_log` là trường thêm của schema v0 | task-02, task-04 |
| 08 mục 7.6: C4 "khó hơn cho baseline thủ công" | **Sai trên validation**: mọi phương pháp xếp `media` hạng 1 | task-08 |
| 08 mục 7.6: kỳ vọng "engine có lợi thế" | Baseline mạnh; validation chưa tách được; chuyển thành rủi ro cho tuần 18 | overview tuần 17 |

**Cập nhật bảng "Điểm lệch" của README:**

- **#2 (luật C3 của `base-manual-auto`): đã giải quyết.** Trạng thái cũ "Còn mở: chốt trên validation ở tuần 17, ghi vào bản đăng ký trước ở tuần 19". Thực tế: không chốt bằng cách chọn trên validation mà bằng luật cố định khai báo **trước** validation (PR #115, #118, #121), freeze ở `rca-e2.v1` (PR #122) và bản đăng ký trước tuần 19. Hệ quả đo được: `base-manual-auto` đúng C3; các baseline không dùng owner-map cho tín hiệu của worker đều trượt C3.
- **#7 (nhiễu `/ready`, thăm dò DB của `scheduler-worker`):** graph lọc thêm metric `polling.v1` (bỏ series thành công, giữ series lỗi), khoảng 12.300 lời gọi thăm dò bị bỏ mỗi run.
- **#9 (`notification-rabbitmq` do `notification-worker` phát):** vẫn là đặc điểm của code; graph và owner-map có luật alias để xử lý.

---

## 9. Nối với câu hỏi nghiên cứu và bằng chứng E1–E8

| Bằng chứng / RQ | Tuần 17 đóng góp gì |
| --- | --- |
| **E2** (so với baseline trên cùng run) | Đủ cả 7 baseline (gồm 2 baseline đã công bố), harness, luật end-to-end, config freeze `rca-e2.v1`. Trên test, họ kiểm định E2 so engine với ngưỡng tĩnh, Max anomaly, SimpleRCA, BARO |
| **E3** (quan sát thiếu) | `base-manual-auto` và số đo "mạnh nhờ trace" là lý do E3 thành giả thuyết chính ở tuần 19 |
| **E4** (chi phí chẩn đoán) | Quy ước đếm `manual-artifacts.v1`, `operation_log`, `correct_at_artifact`, `T_base`; số validation 3–5 artifact |
| **E6** (RCAEval) | Bước 1 xong: BARO tái lập 90/90 case RE2-TT, AC@1 0,667; phần còn lại vẫn Target |
| **E8** (case study C6) | Có sẵn graph cửa sổ ngắn của C6 (881/881 lời gọi auth lỗi) và cách các baseline xử lý service im lặng |
| **RQ2** (graph có giúp không) | Graph-aware simple với trọng số 0 trùng Max anomaly, nên phép so chỉ khác phần graph. Trên validation hai bên **bằng nhau** (3/4, MRR 0,833): lan truyền cộng điểm không đủ lật C3. Năm cạnh chưa kích hoạt là giới hạn của RQ2 |
| **RQ3** (thời gian) | Earliest anomaly là đối chứng; trượt nặng ở C3 (hạng 10) |
| **RQ6** (so với thủ công) | `base-manual-auto` là đối chứng chính; kết quả 4/4 buộc luận điểm phải đổi sang E3, E4 |

### Câu hội đồng có thể hỏi

1. **"Baseline thủ công đã đúng 4/4, vậy engine của em để làm gì?"**
   Gợi ý: đúng, và nhóm báo nguyên trạng. Lý do là trace của testbed nối xuyên RabbitMQ nên span của nguyên nhân nằm ngay trong trace (protocol 15.1). Khi ép không dùng trace, baseline còn 3/4 trên pilot. Vì vậy giá trị của engine được kiểm ở chỗ khác: E3 (giữ 10% trace, mất trace) là giả thuyết chính có kiểm định, E4 đo công sức, không tuyên bố "AI tìm ra cái người không tìm ra".

2. **"Ở C3, baseline thủ công đúng nhờ bảng quy `ai-llm-provider` → `ai`. Có phải em chỉnh luật cho khớp đáp án?"**
   Gợi ý: bảng là `owner-map.v1`, cài ở task-01 và dùng **chung** cho graph, mọi baseline và engine; khai báo là luật cố định trong `rca-candidates.v1` trước lần chấm validation đầu tiên (merge 11:18:55 UTC, chấm 11:32:04 UTC). Cho baseline dùng cùng bảng là để engine **không** thắng nhờ quy ước. Bốn baseline điểm bất thường không dùng bảng cho tín hiệu của worker nên trượt C3, nhưng owner-level của chúng 4/4; bảng kết quả luôn đặt cột owner-level cạnh Top-1.

3. **"SimpleRCA được chọn `k_sigma` 2, khác bài gốc. Có phải chọn cho đẹp?"**
   Gợi ý: không gian 8 tổ hợp và luật chọn khai trước; mỗi tổ hợp chấm một lần. Đúng là nó thắng mặc định nhờ đúng một run (C6: 5 chuông so với 4 của `course`), và nhóm đã ghi "ngân sách chọn không đều" là rủi ro biết trước. Lệch mặc định được báo cạnh kết quả test.

4. **"BARO của em có phải BARO thật không, hay bản tự viết?"**
   Gợi ý: gọi nguyên hàm `baro()` của RCAEval 1.12.3. Trên 90 case RE2-TT, đường adapter cho ranking giống hệt `main.py` gốc ở 90/90 case, AC@1 0,667, AC@3 0,822, Avg@5 0,80, khớp số công bố. Khác bài gốc: không chạy BOCPD (thời điểm chia lấy từ incident), ma trận metric của testbed khác RE2; đã ghi bảy chỗ khác.

5. **"4 run validation thì chọn tham số có nghĩa gì?"**
   Gợi ý: rất ít, và nhóm nói rõ: Top-1 chỉ 5 mức, chênh lệch không có ý nghĩa thống kê. Vì vậy luật hòa đẩy về mặc định: 6/7 baseline giữ mặc định. Validation chỉ để chọn; kết luận lấy ở test với McNemar và Holm.

6. **"Graph có giúp gì không?"**
   Gợi ý: với baseline đơn giản, trên validation **chưa**: Graph-aware simple bằng Max anomaly (3/4, MRR 0,833), vì lan truyền chỉ cộng điểm cho bên bị gọi, không trừ điểm triệu chứng; ngay cả trọng số 1 `ai` (273,0) vẫn sau `ai-worker` (499,8). Đây là đầu vào cho thiết kế thành phần P của engine tuần 18.

---

## Tóm tắt

- Tuần 17 (làm thật 30/11–01/12/2026, PR #115 → #122) chuẩn bị mọi thứ để chấm phần đoán nguyên nhân công bằng, trước khi có engine.
- `graph.v1` dựng bản đồ "ai gọi ai" từ trace và metric theo run hoặc cửa sổ bất kỳ, năm loại cạnh; bên phát async theo chủ của lệnh (vì relay outbox); `scheduler → scheduler-worker` là cạnh thiết kế qua `scheduler_db`; giữ vòng `course → ai → course`. Kiểm trên 20 run: 17 pass, 3 warn, coverage 39/44, năm cạnh chưa được workload kích hoạt.
- `owner-map.v1` quy hạ tầng về chủ, dùng chung cho mọi phương pháp; `ai-llm-provider` → `ai`.
- Harness chấm: 10 ứng viên, đủ 10 dòng mỗi bài; conditional và end-to-end; `insufficient_evidence` và `diagnostic_only` đều tính trượt, không làm co mẫu số; owner-level là chỉ số phụ; mốc hằng MRR 0,486, ngẫu nhiên kỳ vọng 0,293.
- Bảy baseline: Max, Earliest, ngưỡng tĩnh, Graph-aware simple, `base-manual-auto`, SimpleRCA (8 chỗ khác bài, bài không có mã), BARO (không BOCPD, tái lập RE2-TT 90/90, AC@1 0,667).
- Luật C3 đã chốt bằng luật cố định khai trước validation, không chọn trên validation; điểm lệch #2 của README đã giải quyết.
- `rca-candidates.v1`: 27 tổ hợp, luật chọn Top-1 end-to-end → tổng 1/hạng → `tie_rank`; merge 13 phút trước lần chấm đầu.
- Validation: `base-manual-auto` 4/4 (cả 8 tổ hợp); Max, Graph-aware, SimpleRCA, Earliest, ngưỡng tĩnh 3/4; BARO 2/4; hằng 1/4; ngẫu nhiên 0/4. C3 là case duy nhất tách các phương pháp.
- Mặc định ở 6/7 baseline; SimpleRCA chọn `k_sigma` 2 nhờ đúng một run (C6). E4: 3–5 artifact, đúng từ artifact 3, `T_base` 0,26–0,38 s. Freeze `rca-e2-v1.json`; tái lập 29/29 sha256 giống hệt.
- `base-manual-auto` mạnh vì trace nối xuyên RabbitMQ và lỗi nằm ngay ở service gốc; vì vậy luận điểm đồ án chuyển trọng tâm sang E3 (quan sát thiếu) và E4 (công sức).

## Câu hỏi tự kiểm tra

1. Graph động khác bản vẽ kiến trúc (cạnh `e01–e29`) thế nào, và bản vẽ dùng để làm gì?
   <details><summary>Đáp án</summary>Graph động vẽ lại từ trace và metric thật của một run hoặc một cửa sổ, kèm số lời gọi và số lỗi. Bản vẽ kiến trúc chỉ dùng để kiểm tra graph (cạnh lạ, đảo chiều, mất do trace, coverage), không thay graph trong phép so sánh chính.</details>

2. Vì sao bên phát của cạnh async không lấy theo `service_name` của span PRODUCER?
   <details><summary>Đáp án</summary>Vì testbed dùng relay outbox: span PRODUCER thuộc tiến trình relay đọc bảng outbox, không nhất thiết là service ra lệnh. Graph tra command catalogue (12 lệnh) để lấy chủ của lệnh; riêng <code>ai.document.extract</code> có hai bên phát nên lấy service ghi outbox.</details>

3. Cạnh `scheduler → scheduler-worker` được đưa vào graph thế nào, và Graph-aware simple có dùng nó không?
   <details><summary>Đáp án</summary>Hai bên không cùng trace, chỉ gặp nhau qua bảng job/run trong <code>scheduler_db</code>, nên cạnh được thêm thành <code>handoff_edges</code>: loại <code>shared-resource</code>, <code>design_only</code>, không trọng số, không tính vào coverage trace. Graph-aware simple chỉ dùng cạnh sync đã quan sát nên không dùng nó.</details>

4. Kiểm graph trên 20 run train/pilot cho kết quả gì? Năm cạnh nào chưa kích hoạt và vì sao đó không phải lỗi graph?
   <details><summary>Đáp án</summary>17 pass, 3 warn, không lỗi cấu trúc; coverage trace 39/44 ở 18 run. Năm cạnh chưa kích hoạt: <code>e08</code> và <code>e22</code> (chỉ gọi ở bước setup của k6), <code>e12</code> (chỉ khi đặt avatar), <code>e17</code> × 2 (thông báo không đính kèm media). Đó là giới hạn của workload, ghi vào giới hạn RQ2.</details>

5. Vì sao `insufficient_evidence` và `diagnostic_only` đều tính trượt ở end-to-end?
   <details><summary>Đáp án</summary>Để mẫu số không co lại: nếu từ chối trả lời hoặc nộp bài sai mẫu được loại khỏi mẫu số, một phương pháp có thể né case khó và trông chính xác hơn thực tế.</details>

6. Mốc hằng có MRR 0,486 ở 4 case MVP. Tính thế nào, và vì sao 08 ghi khoảng 0,52?
   <details><summary>Đáp án</summary>Thứ tự tie-break đặt <code>identity</code> hạng 1, <code>course</code> 2, <code>media</code> 3, <code>ai</code> 9, nên MRR = (1 + 0,5 + 0,333 + 0,111)/4 = 0,486. Con số 0,52 của 08 ứng với xếp cố định tốt nhất (đặt cả 4 đáp án ở 4 hạng đầu), không phải mốc harness dùng.</details>

7. `base-manual-auto` đi trong trace theo luật nào, và vì sao không chỉ dùng ngưỡng "chậm" tuyệt đối?
   <details><summary>Đáp án</summary>Đi theo nhánh lỗi/chậm: span lỗi, span vượt <code>slow_threshold_ms</code>, hoặc span chiếm ≥ 0,5 thời lượng của cha, kể cả qua async và auth, tới span CLIENT sâu nhất, rồi kết luận chủ của <code>dependency_identity</code> qua owner-map. Chỉ dùng ngưỡng tuyệt đối thì vì span cha luôn dài hơn con, luật sẽ dừng ở span vượt ngưỡng nông nhất thay vì chỗ gây chậm.</details>

8. Luật C3 được chốt thế nào, và vì sao Max anomaly trượt C3 nhưng owner-level vẫn đúng?
   <details><summary>Đáp án</summary>Mọi phương pháp dùng chung <code>owner-map.v1</code>, trong đó <code>ai-llm-provider</code> → <code>ai</code>; đây là luật cố định khai trong <code>rca-candidates.v1</code> trước validation và freeze ở <code>rca-e2.v1</code>. Max anomaly gắn điểm theo service của dòng bất thường, nên tín hiệu <code>edge.duration_p95@ai-worker|ai-llm-provider</code> thuộc <code>ai-worker</code> (499,8), xếp trên <code>ai</code>. Gộp <code>ai-worker</code> với chủ <code>ai</code> thì đúng, nên owner-level 4/4.</details>

9. SimpleRCA và BARO trượt C3 vì cùng lý do với Max anomaly không?
   <details><summary>Đáp án</summary>Không hẳn. Cả hai quy theo <code>service.name</code>/bên gọi (theo protocol 15.2.1), nhưng thứ làm chúng trượt là nhiễu: SimpleRCA chọn <code>notification</code> nhờ gom 9 chuông nhỏ; BARO chọn <code>media</code> vì cột thưa <code>dep-workload@media-minio</code> cho z 48,0. Owner-level của chúng cũng sai ở C3 (3/4 và 2/4).</details>

10. Vì sao `rca-candidates.v1` phải merge trước lần chấm đầu, và có bằng chứng gì?
    <details><summary>Đáp án</summary>Protocol 6.1.2 đòi không gian ứng viên commit trước lần chạy validation đầu tiên, để không chọn sau khi xem kết quả. Bằng chứng: merge <code>6229cd6</code> lúc 11:18:55 UTC 30/11; <code>score_started</code> đầu tiên lúc 11:32:04 UTC trên commit hậu duệ <code>bcebf88</code>; ledger chặn chấm lại và chặn commit không chứa <code>6229cd6</code>.</details>

11. SimpleRCA chọn `k_sigma` 2 nhờ đâu, và vì sao phải báo điều này cạnh kết quả test?
    <details><summary>Đáp án</summary>Nhờ đúng một run C6: với <code>k_sigma</code> 2, <code>identity</code> có 5 chuông so với 4 của <code>course</code>, lên hạng 1; mặc định <code>k_sigma</code> 3 chỉ 2/4. Đây là baseline duy nhất lệch mặc định, được chọn qua 8 tổ hợp so với 1 của một số baseline khác (ngân sách chọn không đều), nên protocol 15.2.1 đòi báo cạnh kết quả test.</details>

12. Vì sao `base-manual-auto` đúng 4/4, và điều đó thay đổi luận điểm của đồ án ra sao?
    <details><summary>Đáp án</summary>Trace nối xuyên RabbitMQ nên span lỗi/chậm của nguyên nhân nằm ngay trong trace; lỗi ở service gốc tạo span chậm hơn mức khỏe hàng chục lần; luật kết luận theo chủ qua owner-map trùng quan niệm của đáp án. Trace đầu tiên đã đúng ở cả 4 run. Vì vậy không thể nói "AI tìm ra cái người không tìm ra"; luận điểm chuyển sang: ngang khi đủ telemetry (E2), vượt khi quan sát thiếu (E3, giả thuyết chính), và đo công sức (E4).</details>
