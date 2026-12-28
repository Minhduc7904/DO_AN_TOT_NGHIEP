# Tuần 17: đồ thị "ai gọi ai", bộ chấm tìm nguyên nhân và bảy baseline

> **File này giải thích gì:** khi đã biết "có sự cố", làm sao đoán **service nào là gốc**, và chấm việc đoán đó cho công bằng. File gồm ba phần: đồ thị phụ thuộc dựng từ trace, bộ chấm xếp hạng nguyên nhân, và bảy baseline (phương pháp đối chứng) mà engine của đồ án phải so với. File cũng giải thích vì sao trên validation sáu baseline cùng trượt case C3, còn baseline mô phỏng kỹ sư thì đúng.
>
> **Nguồn gốc (canonical):**
>
> - [`../plan/weekly/week-17_2026-11-22_to_2026-11-28/weekly-overview.md`](../plan/weekly/week-17_2026-11-22_to_2026-11-28/weekly-overview.md) và các card task-01 → task-08 cùng thư mục
> - [`../architecture/rca-baseline-validation-report-v1.md`](../architecture/rca-baseline-validation-report-v1.md) (chọn baseline trên validation); [`../architecture/final-test-rca-report-v1.md`](../architecture/final-test-rca-report-v1.md) (kết quả test)
> - [`../architecture/evaluation-protocol-v1.md`](../architecture/evaluation-protocol-v1.md) mục 6.1.4, 15.1, 15.2, 15.2.1, 15.4, 16, 18; [`../architecture/analysis-anomaly-rca-blueprint-v1.md`](../architecture/analysis-anomaly-rca-blueprint-v1.md) mục 11, 12.5–12.6
> - Code: [`graph/`](../../../aiops-platform/training/src/aiops_training/graph/), [`rca/`](../../../aiops-platform/training/src/aiops_training/rca/) (`baselines.py`, `manual.py`, `simplerca.py`, `baro.py`), [`evaluation/rca/`](../../../aiops-platform/training/src/aiops_training/evaluation/rca/); [`README.md`](../../../aiops-platform/training/README.md) của `training/`
> - Config: [`configs/`](../../../aiops-platform/training/configs/) (`graph-v1.json`, `owner-map-v1.json`, `rca-evaluation-v1.json`, `service-candidates-v1.json`, `rca-baselines-v1.json`, `base-manual-auto-v1.json`, `simplerca-v1.json`, `baro-v1.json`, `rca-candidates-v1.json`, `rca-e2-v1.json`); bảng sinh tự động `aiops-platform/training/evaluations/rca-validation-v1/tables.md`
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng.
>
> **Trạng thái:** số validation chốt ngày 01/12/2026, số test công bố ngày 07/12/2026. Soát lại 28/12/2026. Tuần canonical là 22–28/11/2026; cả 8 task merge trong hai ngày 30/11 và 01/12/2026.

Đọc trước: [`02-basic-concepts.md`](02-basic-concepts.md) mục 6.2 (trace, span), 8.5 (Top-1, MRR), 8.7–8.8 (phép kiểm); [`08-ai-rca-design.md`](08-ai-rca-design.md) mục 2.6, 4, 5.2–5.4; [`07-experiment-concepts.md`](07-experiment-concepts.md) mục 11.4 (SimpleRCA, BARO, RCAEval); [`14-week-16-anomaly-detection.md`](14-week-16-anomaly-detection.md) (`fused`, incident, cửa sổ 30 s). Đọc sau: [`16-week-18-rca-engine-and-m4.md`](16-week-18-rca-engine-and-m4.md) (engine).

---

## 0. Đọc nhanh trong một phút

Tuần 16 đã có "chuông báo động": detector mở incident. Nhưng chuông chỉ nói "có chuyện", chưa nói **ai gây ra**. Việc đoán service gốc gọi là RCA (root cause analysis). Tuần 17 chuẩn bị mọi thứ để chấm phần đoán này công bằng, **trước khi** viết engine ở tuần 18:

1. **Đồ thị "ai gọi ai"**, vẽ lại từ trace và metric thật của từng run. Kèm theo là bảng `owner-map.v1`: "hạ tầng này là của service nào".
2. **Bộ chấm** (harness). Mỗi phương pháp nộp một bảng xếp hạng đủ 10 service nghi phạm. Bộ chấm so với đáp án niêm phong và tính điểm.
3. **Bảy baseline**, cộng hai cách "đoán mù" làm mốc.
4. **Khai báo trước** 27 tổ hợp tham số và luật chọn, đưa vào `main` 13 phút trước lần chấm đầu.
5. **Chấm trên validation** (4 run lỗi), chọn tham số cho từng baseline, rồi khóa vào `rca-e2-v1.json`.

```text
export của run ──► graph.v1 + owner-map.v1 ──┐
incident fused (tuần 16) ────────────────────┼──► 7 baseline + 2 mốc ──► bảng xếp hạng đủ 10 ứng viên
                                             │                                   │
rca-candidates.v1 (27 tổ hợp, khai trước) ───┘                                   ▼
                                              bộ chấm evaluate-rca (đọc đáp án) ──► chọn ──► rca-e2.v1 (khóa)
```

**Các từ dùng suốt file:**

| Từ | Nghĩa trong file này |
| --- | --- |
| Ứng viên | Một trong 10 service có thể bị chỉ là nguyên nhân (không có `gateway`, không có hạ tầng) |
| Onset | Lúc triệu chứng bắt đầu, do hệ thống ước lượng (`estimated_start_time`), không phải giờ bật lỗi thật |
| Top-1 | Tỉ lệ run mà service xếp hạng 1 đúng là đáp án |
| MRR | Trung bình của 1/hạng của đáp án: hạng 1 được 1, hạng 2 được 0,5, hạng 10 được 0,1 |
| Owner-map | Bảng tra hạ tầng nào thuộc service nào |
| Owner-level | Cách chấm phụ, gộp worker với service chủ (`ai-worker` tính là `ai`) |
| Span CLIENT / SERVER | Hai đầu của một lời gọi: bên gọi ghi CLIENT, bên nhận ghi SERVER |
| b, c | b: số run A đúng mà B sai; c: ngược lại |
| Validation / test | 4 run lỗi để chọn tham số / 16 run lỗi để thi thật |

**Kết quả đáng nhớ:**

| Phương pháp | Validation (4 run lỗi) | Test (16 run lỗi) |
| --- | --- | --- |
| `base-manual-auto` (mô phỏng kỹ sư đọc trace) | 4/4 | 16/16 |
| Max, Earliest, ngưỡng tĩnh, Graph-aware simple | 3/4 | 12/16 |
| SimpleRCA | 3/4 | 7/16 |
| BARO | 2/4 | 7/16 |
| Mốc hằng / ngẫu nhiên | 1/4; 0/4 | 4/16; 0/16 |

Một quy trình đọc trace thủ công, làm đúng bài bản, đã tìm ra nguyên nhân ở mọi run khi telemetry đầy đủ. Đây là lý do luận điểm của đồ án phải chuyển trọng tâm sang trường hợp thiếu dữ liệu (E3) ở tuần 19.

**Hồ sơ task.** Mọi task do Bách phụ trách, review bằng agent riêng, CI đạt rồi tự merge.

| Task | Nội dung | PR | Merge commit | Tổng test sau task |
| --- | --- | --- | --- | ---: |
| task-01 | Đồ thị động, owner-map, kiểm đồ thị | #115 | `476c7f6` | 248 |
| task-02 | Bộ chấm RCA | #116 | `26e5d27` | 269 |
| task-03 | Max, Earliest, Graph-aware simple, ngưỡng tĩnh | #117 | `8ef3df3` | 288 |
| task-04 | `base-manual-auto` và nhật ký thao tác | #118 | `7b15e2f` | 302 |
| task-05 | SimpleRCA | #119 | `c5a661b` | 313 |
| task-06 | BARO qua RCAEval | #120 | `cafa5fc` | 336 |
| task-07 | Khai báo `rca-candidates.v1` | #121 | `6229cd6` | 346 |
| task-08 | Chấm validation, chọn, khóa `rca-e2.v1` | #122 | `051fc01` (01/12) | 355 |

---

## 1. Task-01: đồ thị phụ thuộc động `graph.v1` (PR #115)

Phần này dựng bản đồ "service nào gọi service nào, bao nhiêu lần, lỗi bao nhiêu" từ dữ liệu thật của một run hoặc một khoảng thời gian. Bản vẽ kiến trúc (các cạnh `e01`–`e29` trong danh mục service) chỉ dùng để **kiểm tra** bản đồ, không thay nó.

Bản vẽ kiến trúc giống sơ đồ đường phố trên giấy. Đồ thị động giống bản đồ giao thông thật của một buổi chiều: đường nào có xe chạy, bao nhiêu xe, đường nào tắc.

### 1.1. Đầu vào, node và năm loại cạnh

**Đầu vào** chỉ gồm `manifest.json`, `spans.parquet` và `metrics.parquet`. Không đọc đáp án hay nhật ký tải (có test kiểm câu lệnh import).

**Node** gồm service, worker và hạ tầng (PostgreSQL, MinIO, SMTP, nhà cung cấp LLM, RabbitMQ). Hạ tầng và `gateway` **không bao giờ là nghi phạm**; chúng chỉ là nơi chứa bằng chứng.

| Loại cạnh | Nghĩa | Lấy từ đâu |
| --- | --- | --- |
| `sync` | Gọi HTTP và chờ trả lời | Span CLIENT và metric đếm lời gọi |
| `async` | Gửi lệnh qua RabbitMQ | Span CONSUMER nối với span PRODUCER cha, cùng trace |
| `dependency` | Gọi hạ tầng | Span và metric tới hạ tầng |
| `auth` | Xin token, lấy khóa JWKS từ `identity` | Lời gọi `<bên gọi>-identity-token`, `<bên gọi>-identity-jwks` |
| `shared-resource` | Cùng dùng một PostgreSQL (10 thành viên) hay RabbitMQ (7 thành viên) | Chỉ từ bản vẽ, không có trọng số |

Hai cạnh `auth` thiết kế (`e25`, `e26`) luôn có trong đồ thị; khoảng nào không có lời gọi thì ghi `observed = false`.

### 1.2. Ai là "bên phát" của cạnh async

Muốn gửi lệnh, service ghi lệnh vào bảng "hộp thư đi" (outbox, [`02`](02-basic-concepts.md) mục 3.4) trong DB của nó. Một vòng lặp gọi là relay đọc bảng này và gửi lên RabbitMQ. Vì thế span PRODUCER mang tên **tiến trình relay**, chưa chắc là service đã ra lệnh. Lấy tên trên span làm bên phát thì có thể vẽ sai mũi tên.

Cách làm: `graph-v1.json` có danh mục **12 lệnh**, mỗi lệnh ghi chủ và bên nhận. Ví dụ `ai.job.run` là `ai` → `ai-worker`, `media.thumbnail.generate` là `media` → `media-worker`. Lệnh `notification.batch.dispatch` đi từ `notification-worker` về chính nó, là vòng tự nối hợp lệ duy nhất. Riêng `ai.document.extract` có thể do `ai` hoặc `media` phát, nên đồ thị lấy service đã ghi outbox.

Có một chỗ đặt tên lệch trong code: relay của `notification-worker` phát dưới tên `notification-rabbitmq` ([mục 9 của danh sách lệch](document-code-mismatches.md)). Đồ thị có luật `caller_aliases` để quy nó về đúng `notification-worker`.

### 1.3. Cạnh `scheduler → scheduler-worker` qua DB

`scheduler` tạo job trong DB, còn `scheduler-worker` thăm dò bảng đó để lấy việc. Hai bên **không bao giờ chung một trace**, nên trace không thấy cạnh này. Đồ thị thêm nó như cạnh thiết kế (`handoff_edges`, tài nguyên `scheduler_db`), không có trọng số và không tính vào độ phủ. Baseline Graph-aware simple không dùng cạnh này, vì nó chỉ đi trên cạnh `sync` đã quan sát.

### 1.4. Vòng `course → ai → course`

Ba cạnh sau tạo thành một vòng: `course → ai` (sync), `ai → ai-worker` (async), `ai-worker → course` (sync). Đồ thị giữ nguyên vòng. Thuật toán lan truyền chỉ đi trên **đường đơn**, tức không qua một node hai lần, và có giới hạn độ dài, nên luôn dừng.

Chi tiết quan trọng cho C3: nếu chỉ giữ cạnh sync thì vòng **không khép**, vì thiếu chặng async `ai → ai-worker`. Nói cách khác, trong đồ thị sync không có đường nào đi thẳng từ `ai-worker` tới `ai`.

### 1.5. Trọng số, lọc nhiễu và artifact

**Trọng số** `normalized_call_count` là tỉ lệ lưu lượng: số lời gọi của cạnh chia cho tổng lời gọi của các cạnh cùng bên gọi, cùng loại, cùng nguồn đếm.

**Ví dụ thật (C3, validation, 600 s trước lúc phát hiện):** `ai-worker` gọi `course` 4 lần và `media` 2 lần. Trọng số là 4/6 ≈ 0,667 và 2/6 ≈ 0,333. `course` gọi `ai` 27 lần và `media` 6 lần, nên trọng số là 27/33 ≈ 0,818 và 0,182. Các số này dùng lại ở mục 3.4.

Các luật còn lại:

- Nguồn đếm chính là metric, vì metric đếm đủ 100%. Riêng `async` đếm bằng trace. Không trộn hai nguồn trong một phép chia.
- Khoảng thời gian là `[start, end)`; hai khoảng liền nhau cộng lại đúng bằng đồ thị của cả đoạn.
- Lọc nhiễu: bỏ `ping`, bỏ các lần thăm dò DB **thành công** của `scheduler-worker`, nhưng **giữ lần lỗi**. Mỗi run bỏ khoảng 7.500 lời gọi `ping` và 12.300 lần thăm dò.
- Mỗi đồ thị có một mã tham chiếu kèm sha256 (`graph_ref`), ghi vào kết quả RCA để truy lại được đồ thị nào đã dùng.

### 1.6. Bảng quy về chủ sở hữu `owner-map.v1`

Tín hiệu ở hạ tầng được tính cho service **sở hữu** hạ tầng đó. Giống trong bệnh viện: kết quả xét nghiệm máu bất thường được ghi vào hồ sơ bệnh nhân, không ghi vào hồ sơ "máy xét nghiệm".

| Tên lời gọi | Quy về |
| --- | --- |
| `<service>-postgres` | `<service>`, kể cả khi worker cùng chủ dùng |
| `<service>-rabbitmq` | `<service>`; mỗi worker có tên riêng (`ai-worker-rabbitmq` → `ai-worker`) |
| `media-minio` | `media` |
| `notification-smtp` | `notification-worker` |
| `ai-llm-provider` | **`ai`**, dù tiến trình gọi thật là `ai-worker` |
| `<bên gọi>-<bên nhận>` (HTTP) | `<bên nhận>`, nếu là ứng viên |
| `<bên gọi>-identity-token`, `-identity-jwks` | `identity` |

Bảng liệt kê tường minh 16 tên hạ tầng. Gặp tên lạ thì trả `None`, không đoán. Đây là nguồn duy nhất cho đồ thị, baseline và engine. Dòng `ai-llm-provider` → `ai` quyết định case C3 (mục 4).

### 1.7. Kiểm đồ thị trên 20 run

Phép kiểm so đồ thị dựng được với bản vẽ. `fail` là lỗi cấu trúc, ví dụ cạnh đảo chiều. `warn` là có chỗ đáng chú ý, ví dụ metric thấy lời gọi mà trace không thấy. Độ phủ tính trên 44 cạnh của bản vẽ, không gồm auth.

Chạy trên 4 run train và 16 run pilot:

| Đo | Kết quả |
| --- | --- |
| Trạng thái | **17 `pass`, 3 `warn`**; 0 lỗi cấu trúc |
| Độ phủ bằng trace | **39/44** ở 19/20 run; run còn lại 32/44 (Tempo hết bộ nhớ lúc chạy) |
| Cạnh async | 38–314 cặp mỗi run, ghép được hết và đều quy đúng chủ |
| Liên thông | Mọi run là một khối gồm đủ 11 service |
| Cạnh auth (12) | 10 cạnh có trace ở hầu hết run |
| Khoảng ngắn khi `identity` bị dừng | 881/881 lời gọi auth `gateway → identity` lỗi; 87/87 lời gọi sync lỗi |
| Hiệu năng | 2,2–3,1 s, RSS tới 0,75 GB mỗi run |

**Năm cạnh chưa được tải kích hoạt:**

| Cạnh | Vì sao vắng |
| --- | --- |
| `e08` `gateway → ai` | Chỉ gọi ở bước chuẩn bị của k6 |
| `e22` `ai → ai-llm-provider` | Như trên; trong luồng job, `ai-worker` mới là bên gọi |
| `e12` `media → identity` | Chỉ khi đặt avatar |
| `e17` × 2, tới `media-worker` | Thông báo không đính kèm media |

Đây là **giới hạn của tải thử**, ghi vào giới hạn của RQ2, không phải lỗi đồ thị. Ở 17 run, cả năm cạnh vắng hẳn. Ở hai run khác, metric thấy đúng một cạnh trong số đó (`e08` hoặc `e22`).

**Trên 6 run validation:** 5 run pass, run `healthy-spike` warn vì trace của nó là mẫu 52,5%. Độ phủ là 35/44 ở run khỏe `normal-mixed` và C2 (vắng thêm hai luồng theo lịch), 39/44 ở bốn run còn lại. `e22` vắng ở mọi run, đúng vào chỗ khó của C3.

### 1.8. Đồ thị chỉ dùng cho RCA, không dùng để gộp incident

Chốt 25/11/2026. Nếu incident được gộp nhờ đồ thị thì khi so "có đồ thị" với "không có đồ thị" (RQ2), phía "không" cũng dính đồ thị. Thêm nữa, mỗi run chỉ có một lỗi nên không cần tách sự cố đồng thời, và đồ thị thiếu cạnh có thể tách nhầm một lỗi. Lý do đầy đủ ở file [`14`](14-week-16-anomaly-detection.md) mục 11.2.

---

## 2. Task-02: bộ chấm xếp hạng nguyên nhân (PR #116)

Bộ chấm là "giám khảo". Mọi phương pháp nộp bài theo cùng một mẫu, giám khảo kiểm bài đúng luật rồi mở đáp án và tính điểm. Chỉ giám khảo được đọc đáp án. Công thức Top-K và MRR ở [`02`](02-basic-concepts.md) mục 8.5.

### 2.1. Mười ứng viên và luật bài nộp

Danh sách cố định, cũng là **thứ tự phá hòa** (tie-break):

```text
identity < course < media < media-worker < notification < notification-worker
         < scheduler < scheduler-worker < ai < ai-worker
```

Thứ tự này chỉ để kết quả lặp lại được, không có nghĩa "nghi ai trước". Một bài hợp lệ phải xếp **đủ 10** ứng viên, mỗi ứng viên một dòng, điểm giảm dần, hòa thì theo thứ tự trên, ứng viên không có điểm đứng cuối.

### 2.2. Các con số được tính

| Nhóm | Nghĩa | Mẫu số |
| --- | --- | --- |
| End-to-end (chỉ số chính) | Top-1, Top-3, MRR của cả chuỗi phát hiện + đoán | **Mọi** run lỗi hợp lệ |
| Conditional | Như trên, nhưng chỉ xét phần đoán | Run đã phát hiện và có bài hợp lệ |
| Coverage | Bao nhiêu run có bài chấm được | Mọi run lỗi hợp lệ |
| Owner-level (phụ) | Top-K sau khi gộp `X` với `X-worker` | Như conditional |
| Khớp cơ chế (phụ) | Hạng 1 nói đúng cả loại lỗi | |

**Hai luật chống "co mẫu số".** Một phương pháp có thể trả lời `insufficient_evidence` ("không đủ chứng cứ"). Bài đó tính là **trượt**; nếu không, phương pháp có thể né case khó. Bài sai định dạng (`diagnostic_only`) cũng tính trượt và vẫn nằm trong mẫu số. Giống kỳ thi: bỏ giấy trắng hay nộp sai mẫu đều 0 điểm, không được trừ khỏi sĩ số.

### 2.3. Hai mốc "đoán mù"

**Mốc hằng** luôn nộp đúng thứ tự phá hòa, không nhìn dữ liệu. Trên bốn case, đáp án rơi vào hạng `identity` 1, `course` 2, `media` 3, `ai` 9. Tính tay:

- Top-1 = 1/4 = 0,25; Top-3 = 3/4 = 0,75.
- MRR = (1 + 1/2 + 1/3 + 1/9) / 4 = **0,486**.

**Mốc ngẫu nhiên** xáo trộn 10 ứng viên với seed 20261130. Kỳ vọng tính bằng công thức là Top-1 0,1; Top-3 0,3; MRR khoảng 0,293.

Ý nghĩa: không nhìn dữ liệu mà đã có Top-3 75%. Vì vậy Top-3 gần như không phân biệt được phương pháp, và chỉ số chính phải là Top-1 và MRR. File [`08`](08-ai-rca-design.md) mục 5.3 ghi MRR khoảng 0,52; đó là cách xếp cố định **tốt nhất** (bốn đáp án ở bốn hạng đầu), không phải mốc mà bộ chấm dùng.

### 2.4. Phần còn lại của bộ chấm

- **Phép kiểm thống kê** (bootstrap 10.000 lần, McNemar, Holm; [`02`](02-basic-concepts.md) mục 8.6–8.8) chỉ chạy với cờ `--final-test`. Bốn run validation không đủ để kiểm định, nên ở đó chỉ báo số đếm.
- **Chặn lộ đề:** run test chỉ chấm được với `--final-test`; code chưa commit bị từ chối; đáp án phải khớp sha256.
- **E4 (công chẩn đoán):** ghi số thứ phải mở và mở tới thứ mấy thì kết luận đúng (`correct_at_artifact`).
- Kết quả lưu tách theo phương pháp, nên nhiều phương pháp trên cùng run không ghi đè nhau.

---

## 3. Bảy baseline, giải thích cho người không chuyên

**Mọi baseline nhận cùng một hồ sơ.** Đó là incident do `fused` mở (như engine), và khoảng thời gian phân tích từ **onset − 60 s** tới `detected_at`. Không ai được biết giờ bật lỗi thật, vì đó là đáp án. Không ai được nhìn dữ liệu sau `detected_at`. Như vậy khi so, chỉ có cách suy luận khác nhau.

| Baseline | Hình dung | Nhìn gì |
| --- | --- | --- |
| Max anomaly | "Ai kêu to nhất" | Điểm `fused` |
| Earliest anomaly | "Ai kêu đầu tiên" | Giờ vượt ngưỡng |
| Ngưỡng tĩnh | "Ai vượt nhiều vạch đỏ nhất" | Số tín hiệu vượt ngưỡng cố định |
| Graph-aware simple | "Kêu to, cộng thêm điểm nếu người gọi mình cũng kêu" | Điểm `fused` và đồ thị sync |
| `base-manual-auto` | "Kỹ sư trực mở trace, lần theo chỗ tốn thời gian" | Dashboard, trace, log |
| SimpleRCA | "Đếm số chuông của mỗi service" | Metric, trace, log |
| BARO | "Chỉ số nào lệch xa thói quen nhất" | Chỉ metric |

Bốn baseline đầu gọi chung là **baseline điểm bất thường**, vì chúng dùng lại kết quả của detector. Ví dụ ở các mục dưới đều là số thật của 4 run validation. Ở C3, incident mở lúc 20:03:25 với onset 20:02:15, và đáp án là `ai`.

### 3.1. Max anomaly (task-03)

**Ý tưởng trong một câu:** service có điểm bất thường cao nhất là thủ phạm.

**Đầu vào:** điểm `fused` của từng (ô 30 s, service).

**Các bước:** lấy điểm lớn nhất của mỗi service trong khoảng phân tích, kể cả ô chưa vượt ngưỡng, rồi xếp từ cao xuống. Service im lặng coi như điểm vô cùng. Điểm của `gateway` chỉ được chuyển cho ứng viên khi tín hiệu mạnh nhất là một cạnh, ví dụ `gateway-identity` thì chuyển cho `identity`.

**Ví dụ:** C2 xếp `course` 73,6, rồi `notification` 0,22: đúng. C3 xếp `ai-worker` 499,8, rồi `course` 0,42 và `ai` 0,42: `ai` hạng 3, **sai**.

**Điểm yếu:** chỉ ra nơi "kêu to", không phải nơi gây lỗi. Ở C3, tiến trình gọi nhà cung cấp là `ai-worker`, nên điểm nằm ở đó.

### 3.2. Earliest anomaly (task-03)

**Ý tưởng trong một câu:** ai bất thường sớm nhất là thủ phạm, như hỏi "ai ho trước trong phòng".

**Đầu vào:** các ô đã **vượt** ngưỡng `fused`.

**Các bước:** điểm = `detected_at` trừ giờ bắt đầu của ô vượt sớm nhất. Điểm lớn hơn là sớm hơn. Chưa từng vượt thì không có điểm và xếp cuối.

**Ví dụ:** C2 ô vượt đầu tiên của `course` bắt đầu 85 s trước `detected_at` (30 s của ô + 3 bước 15 s + 10 s chờ metric), không ai khác có điểm: đúng. C4 thì `media` và `media-worker` **cùng** 85 s; `media` đứng đầu chỉ nhờ thứ tự phá hòa.

**Điểm yếu:** nguyên nhân không vượt ngưỡng thì rơi xuống cuối bảng. Ở C3, `ai` không có điểm nên hạng 10.

### 3.3. Ngưỡng tĩnh (task-03)

**Ý tưởng trong một câu:** ai vượt nhiều vạch đỏ cố định nhất là thủ phạm, như cách vận hành cổ điển.

**Đầu vào:** bộ ngưỡng `loose` đã chọn ở tuần 16 (lỗi 10%, latency 2 s…).

**Các bước:** đếm số tín hiệu khác nhau vượt ngưỡng của mỗi service, tính cả im lặng. Dùng incident của `fused`, không dùng incident của detector tĩnh, để chỉ khác nhau ở phần xếp hạng.

**Ví dụ:** C2 thì `course` có 2 tín hiệu vượt, các service khác 0: đúng. C6 thì `identity` có 7: đúng. C3 thì `ai-worker` có 2, `ai` có 0 nên hạng 10: **sai**.

**Điểm yếu:** chỉ đếm, không xét lệch nhiều hay ít. Service không vượt vạch nào thì đều 0 và xếp theo thứ tự phá hòa.

### 3.4. Graph-aware simple (task-03)

**Ý tưởng trong một câu:** nếu A gọi B và A đang kêu, thì B có thể là gốc, nên cộng thêm điểm cho B.

**Đầu vào:** điểm Max anomaly và đồ thị `sync` của 600 s trước `detected_at`.

**Các bước:**

```text
điểm(s) = a(s) + w × P(s)
P(s)    = tổng, trên mọi đường đơn u → … → s dài tối đa L cạnh, của (tích trọng số các cạnh) × a(u)
```

`a(s)` là điểm Max anomaly. `u` là service đang vượt ngưỡng, kể cả `gateway`. `L` = 2 và `w` = 0,5 là giá trị đã chọn. Với `w` = 0 thì phương pháp trùng Max anomaly, nên khi so hai bên chỉ khác phần đồ thị.

**Ví dụ tính tay ở C3**, với trọng số ở mục 1.5:

- `ai-worker`: 499,8 (không ai cộng thêm).
- `course` (được `ai-worker` gọi): 0,42 + 0,5 × 0,667 × 499,8 ≈ **167,0**.
- `ai` (cách `ai-worker` hai bước, qua `course`): 0,42 + 0,5 × 0,667 × 0,818 × 499,8 ≈ **136,7**.

`ai` lên từ 0,42 tới 136,7 nhưng vẫn hạng 3: **sai**. Tăng `w` lên 1 thì `ai` được 273,0, vẫn sau `course` 333,6 và `ai-worker` 499,8.

**Điểm yếu:** chỉ **cộng** cho bên bị gọi, không **trừ** điểm của nơi chỉ là triệu chứng. Vì trọng số không quá 1, bên bị gọi khó vượt bên gọi nếu tự nó không bất thường.

### 3.5. `base-manual-auto`: mô phỏng kỹ sư trực sự cố (task-04)

**Ý tưởng trong một câu:** làm đúng như một kỹ sư trực: xem dashboard, mở vài trace lỗi hoặc chậm, lần xuống lời gọi sâu nhất đang tốn thời gian, rồi đổ lỗi cho chủ của lời gọi đó.

**Đầu vào:** metric, trace, log đã export, trước `detected_at`. Không dùng điểm bất thường, không dùng mô hình đã học. Định nghĩa theo ADR-006 mục 3.2.

**Các bước:**

1. **Xem dashboard:** 2 truy vấn, tỉ lệ lỗi 5xx và p95 theo service.
2. **Tìm trace** có span lỗi hoặc span dài từ 1000 ms (`slow_threshold_ms`). Mở trước những trace chạm service đang có triệu chứng.
3. **Đi trong từng trace** theo nhánh lỗi/chậm. Đi tiếp vào một span con khi nó lỗi, vượt 1000 ms, hoặc chiếm từ 0,5 thời gian của span cha (`dominant_fraction`). Dừng ở **span CLIENT sâu nhất**, tra `owner-map.v1` ra chủ. Mỗi trace là một phiếu.
4. Trace không kết luận được thì tra log theo `trace_id`, lấy log lỗi sớm nhất.
5. **Dừng** khi có ứng viên đủ 3 phiếu (`confirm_votes`), đã mở 10 trace (`max_traces`), hoặc hết trace.
6. Không có phiếu nào thì xếp theo dashboard: tỉ lệ 5xx, rồi p95.

**Ba ví dụ thật:**

*C2, học viên nộp quiz:*

```text
gateway nhận request                       2.481,9 ms
└─ gateway gọi course                      2.481,2 ms
   └─ course xử lý                         2.480,5 ms
      ├─ course-postgres (4 truy vấn)      198–589 ms mỗi cái
      └─ course-postgres (tạo bài làm)     1.054,7 ms   ← CLIENT sâu nhất vượt ngưỡng
kết luận: course-postgres → course (đúng)
```

*C3, nhờ trace nối qua hàng đợi.* Request ở `gateway` chỉ mất 23,2 ms vì hệ thống nhận việc rồi trả lời ngay. Nhưng trace đi tiếp: `course` → `ai` → gửi lệnh `ai.job.run` qua RabbitMQ → `ai-worker` xử lý 67,6 s. Bên trong có hai lời gọi `ai-llm-provider` dài 32,6 s và 34,8 s. Tra owner-map ra **`ai`**: đúng.

*C6, `identity` bị dừng.* `gateway` nhận request 5,0 s và lỗi; span CLIENT `gateway-identity` dài 5,0 s và lỗi. Phía `identity` chưa ghi được span SERVER nào, vì tiến trình đang bị dừng. Luật vẫn kết luận `identity` từ span CLIENT: đúng.

**Vì sao không chỉ dùng ngưỡng 1000 ms?** Vì span cha luôn dài hơn span con. Chỉ dùng ngưỡng thì luật có thể dừng ở lời gọi ngoài cùng của `gateway`. Đi theo con chiếm phần lớn thời gian của cha là cách kỹ sư đọc biểu đồ thác của trace. Bản cài đầu tiên mắc đúng lỗi này và review đã bắt được.

**Vì sao ngưỡng 1000 ms chung cho mọi route?** Vì trên pilot, khỏe và lỗi cách nhau rất xa: 99,9% span CLIENT lúc khỏe dưới 56 ms, còn run C2 có 930 span của `course` từ 1 giây trở lên.

**Đếm công cho E4:** mỗi trace mở, mỗi truy vấn dashboard và mỗi truy vấn log tính là một artifact.

**Điểm yếu:** sống nhờ trace. Khi ép không dùng trace trên pilot, kết quả rơi từ 4/4 còn 3/4. Ngoài ra span xử lý hàng đợi **khỏe** của `notification-worker` dài 1,05–1,13 s, đã vượt ngưỡng chậm; việc mở trước trace chạm service có triệu chứng làm giảm nguy cơ này.

### 3.6. SimpleRCA (task-05)

**Ý tưởng trong một câu:** mỗi service có một bảng chuông; ai có nhiều chuông reo nhất là thủ phạm. Nguồn: Fang et al. 2025, arXiv 2510.04711v2 mục 3.1.2; trong bài, luật đơn giản này có Top-1 cao hơn phương pháp mới nhất ở 7/11 bộ dữ liệu ([`07`](07-experiment-concepts.md) mục 11.4).

**Đầu vào:** bảng feature 30 s, trace, log. "Mức thường" lấy từ **đoạn tham chiếu** 600 s ngay trước khoảng phân tích, bỏ warm-up và incident trước.

**Các bước**, đếm bốn loại chuông:

| Chuông | Reo khi |
| --- | --- |
| Metric (mỗi cột tối đa một chuông) | Có ô lệch khỏi trung bình quá `k_sigma` độ lệch chuẩn, **hoặc** lớn hơn p95 của đoạn tham chiếu |
| Trace | p95 thời lượng span ≥ `m` lần p95 tham chiếu, mỗi đoạn từ 5 span |
| Log | Có dòng chứa `error`, `exception`, `fail` hoặc `timeout` |
| Im lặng | Service ngừng phát tín hiệu |

Tham số đã chọn: `k_sigma` 2, `m` 3, tham chiếu 600 s. Tín hiệu của cạnh tính cho **bên gọi**, không qua owner-map, đúng quy định của protocol 15.2.1 cho baseline đã công bố.

**Ví dụ:** C2 thì `course` có 12 chuông, `media` 6, `identity` 5: đúng. Một trong 12 chuông là p95 span 1.219 ms so với 12 ms tham chiếu, gấp khoảng 100 lần, vượt `m` = 3. C3 thì `notification` có 9 chuông, `ai-worker` 5, `ai` 3: **sai**, `ai` hạng 7. Cột "thời gian trung bình" của lời gọi nhà cung cấp là 32,64 s và được **một** chuông. Cũng cột đó của `notification-postgres` chỉ 1,3 ms, và cũng được một chuông.

**Điểm yếu:**

- Đếm chuông, không xét chuông to hay nhỏ. Service có nhiều metric dễ được nhiều chuông.
- Nhiễu nền lớn: trên run khỏe của pilot vẫn có 20–30 chuông metric trong một khoảng 70 s.
- Phép so số thực không có dung sai, nên một chuỗi "đứng yên" lệch ở chữ số cuối cũng reo (25/628 chuông metric trên test). Đã đo: không đổi đúng/sai ở Top-1, Top-3 của điều kiện nào ([mục 44 của danh sách lệch](document-code-mismatches.md)).

**Khác với bài gốc** (ghi ở `deviations_from_paper`): bài không công bố mã, không nêu đoạn tham chiếu và danh sách metric, nên nhóm tự định nghĩa. Nhóm cũng thêm chuông im lặng, từ khóa `timeout`, mức tối thiểu 5 span và cách phá hòa. Vì vậy phải gọi là "bản cài theo mô tả của bài", không phải bản gốc.

### 3.7. BARO (task-06)

**Ý tưởng trong một câu:** với mỗi chỉ số, xem sau sự cố nó lệch bao nhiêu lần "độ rộng thói quen" trước sự cố; chỉ số lệch xa nhất chỉ ra thủ phạm. Nguồn: Pham, Ha, Zhang, FSE 2024.

**Đầu vào:** chỉ metric, dạng ma trận mỗi 5 s một dòng: CPU, bộ nhớ, tải, lỗi, latency của service; tải, lỗi, latency của từng lời gọi phụ thuộc (tính cho bên gọi); hàng đợi.

**Các bước:**

1. Chia chuỗi tại onset: đoạn trước tối đa 600 s, đoạn sau tới `detected_at − 10 s`.
2. Bỏ các cột không đổi trong đoạn trước hoặc trong đoạn sau.
3. Với mỗi cột, lấy trung vị và khoảng tứ phân vị (IQR, độ rộng của 50% giá trị ở giữa) của đoạn trước. z = (giá trị lớn nhất đoạn sau − trung vị) / IQR.
4. Điểm của service là z lớn nhất trong các cột của nó.

*Ví dụ minh họa cách tính:* đoạn trước có trung vị 10 ms, IQR 2 ms, đoạn sau cao nhất 30 ms, thì z = (30 − 10) / 2 = 10.

**Ví dụ thật:** C2 thì `course` có z = 508,0 ở cột latency tới `course-postgres`, kế tiếp là `media-worker` 22,8: đúng. C3 thì `media` 48,0 đứng đầu nhờ một cột rất thưa (`dep-workload@media-minio`), `ai-worker` 30,1, `ai` 7,4: **sai**, `ai` hạng 4. C6 thì `course` 6,4 (bộ nhớ) đứng trên `identity` 4,7: **sai**.

**Điểm yếu:** chỉ bắt lệch **lên**. Cột bằng 0 suốt lúc khỏe (lỗi, hàng đợi) bị bỏ ở bước 2, nên không bao giờ góp điểm. Không có khái niệm "im lặng", nên C6 khó. Cột thưa làm z phóng đại.

**Có đúng là BARO không?** Nhóm gọi nguyên hàm `baro()` của thư viện RCAEval 1.12.3. Phần tự viết là bộ chuyển (adapter) dựng ma trận từ metric của testbed. Để kiểm, nhóm chạy trên bộ công khai RE2-TT (90 case):

| Đo | Kết quả |
| --- | --- |
| Xếp hạng của chương trình gốc so với đường đi qua adapter | **Giống hệt 90/90 case** |
| AC@1 / AC@3 / Avg@5 | 0,667 / 0,822 / 0,80, khớp số công bố |

AC@k là tỉ lệ case có đáp án trong k hạng đầu; Avg@5 là trung bình AC@1 tới AC@5. Phép kiểm này chỉ phủ phần tiền xử lý và lời gọi `baro()`; phần dựng ma trận từ metric của testbed chỉ có unit test. Nhờ nó, bước 1 của E6 (tái lập số của BARO) đã xong.

**Khác với bài gốc** (bảy chỗ, ghi ở `deviations_from_reference`): đáng kể nhất là không chạy bước tự tìm thời điểm đổi trạng thái (BOCPD) mà lấy thời điểm từ incident. Đoạn sau cũng ngắn, thường 1–2 phút, vì phải kết luận ngay lúc phát hiện. Ma trận metric thì khác bộ RE2.

---

## 4. Luật C3 đã chốt: `ai` hay `ai-worker`

C3 làm chậm nhà cung cấp LLM. Tiến trình thật sự gọi nhà cung cấp là `ai-worker`, nhưng đáp án ghi `ai`, vì `ai` là chủ của mối phụ thuộc này. Nếu không thống nhất trước, engine có thể thắng chỉ nhờ quy ước.

**Luật:** `base-manual-auto` và engine dùng chung `owner-map.v1`, trong đó `ai-llm-provider` → `ai`. Luật được cài ở task-01, khai là **luật cố định** trong `rca-candidates.v1` trước lần chấm validation đầu tiên, rồi khóa trong `rca-e2.v1` và bản đăng ký trước tuần 19. Nó **không** được chọn dựa trên kết quả validation.

**Vì sao bốn baseline điểm bất thường cùng trượt C3?** Cả bốn dùng lại điểm của detector, và detector gắn tín hiệu của một cạnh cho **bên gọi** (file [`14`](14-week-16-anomaly-detection.md) mục 3). Tín hiệu `edge.duration_p95@ai-worker|ai-llm-provider` vì vậy thuộc `ai-worker`, với điểm 499,8. Bản thân `ai` vẫn khỏe: nó chỉ nhận job, đẩy vào hàng đợi rồi trả lời ngay, nên điểm chỉ 0,42. Owner-map có mặt trong các baseline này nhưng chỉ áp cho tín hiệu của `gateway`, không áp cho `ai-worker`. Graph-aware simple có đồ thị, nhưng chỉ đi trên cạnh sync và chỉ cộng điểm, nên `ai` không vượt được `ai-worker`.

SimpleRCA và BARO trượt C3 vì lý do khác nữa. Chúng cũng tính cho bên gọi, nhưng service đứng đầu lại là `notification` và `media`, tức là do **nhiễu**.

| Baseline (validation, C3) | Xếp đầu | Hạng của `ai` | Đúng ở owner-level? |
| --- | --- | --- | --- |
| Max, Graph-aware simple | `ai-worker` | 3 | Có |
| Earliest, ngưỡng tĩnh | `ai-worker` | 10 | Có |
| SimpleRCA | `notification` | 7 | Không |
| BARO | `media` | 4 | Không |

Trên test, bốn baseline điểm bất thường lặp lại đúng mẫu này: trượt cả 4 run C3, luôn xếp `ai-worker` đầu, và đạt 16/16 ở owner-level.

**Lưu ý trung thực khi bảo vệ.** Engine cũng đúng C3 một phần nhờ luật quy về chủ này; protocol 6.1.5 ghi rõ không có bằng chứng độc lập từ `ai`. Giữa engine và `base-manual-auto` thì công bằng, vì cả hai cùng luật. Nhưng giữa engine và bốn baseline điểm bất thường, owner-map vẫn là một nguồn khác biệt. Vì vậy bảng kết quả phải đặt cột owner-level cạnh Top-1.

---

## 5. Task-07: khai báo trước `rca-candidates.v1` (PR #121)

Trước khi chấm baseline nào trên validation, nhóm viết sẵn **mọi giá trị tham số sẽ thử** và **luật chọn**, rồi đưa vào `main`. Giống nộp danh sách món dự thi trước khi ban giám khảo nếm, để không ai nấu thêm món sau khi biết khẩu vị giám khảo.

### 5.1. Bằng chứng thời gian

Bản khai báo merge (`6229cd6`) lúc **11:18:55 UTC** ngày 30/11/2026. Lần chấm đầu bắt đầu lúc **11:32:04 UTC**, trên commit `bcebf88` có chứa bản khai báo. Người review bản khai báo không đọc số đo validation.

### 5.2. Đầu vào chung và luật cố định

Detector đầu vào là `fused`, vì engine dùng điểm này và protocol 15.2.1 buộc baseline dùng cùng incident. Không chọn detector theo kết quả.

Những thứ **cố định, không đem ra chọn**:

| Luật cố định | Lý do |
| --- | --- |
| Nhìn lùi 60 s trước onset, cho mọi baseline | Bằng hai ô 30 s; để chỉ phần xếp hạng khác nhau |
| Owner-map, thứ tự phá hòa, seed 20261130 | Không phải tham số hiệu năng |
| Graph-aware: chỉ cạnh sync, đồ thị 600 s | Cạnh sync thưa: `ai-worker → course` chỉ 4–12 lời gọi trong 600 s ở pilot |
| Ngưỡng tĩnh: bộ `loose` | Đã chọn ở tuần 16 |
| `base-manual-auto`: 3 phiếu, thủ tục, cách đếm artifact | Mỗi biến thể là một chiều chọn mới trên chỉ 4 run |
| SimpleRCA: 4 từ khóa, ngưỡng log 1, từ 5 span | Chọn thêm trên 4 run dễ khớp nhiễu |
| BARO: bước 5 s, RCAEval 1.12.3 | Giữ gần bản gốc |

### 5.3. Không gian chọn: 27 tổ hợp

Giá trị đứng đầu là mặc định.

| Baseline | Tham số | Ứng viên | Số tổ hợp |
| --- | --- | --- | ---: |
| Max, Earliest, ngưỡng tĩnh | không có | — | 1 + 1 + 1 |
| Graph-aware simple | `max_path_length` × `propagation_weight` | {2, 1, 3} × {0,5; 1,0} | 6 |
| `base-manual-auto` | `slow_threshold_ms` × `dominant_fraction` × `max_traces` | {1000, 500} × {0,5; 0,8} × {10, 5} | 8 |
| SimpleRCA | `k_sigma` × `m` × đoạn tham chiếu | {3, 2} × {3, 2} × {600, 300} s | 8 |
| BARO | đoạn trước = đoạn sau | {600, 300} s | 2 |
| **Tổng** | | | **27** |

### 5.4. Luật chọn

Mỗi baseline chọn riêng, trên 4 run lỗi của validation:

1. Nhiều run trúng **Top-1 end-to-end** hơn thì thắng.
2. Hòa thì tổng 1/hạng lớn hơn thắng.
3. Vẫn hòa thì `tie_rank` nhỏ hơn thắng. `tie_rank` là thứ tự ưu tiên viết sẵn, giá trị mặc định đứng đầu.

Với 4 run, Top-1 chỉ có 5 mức (0/4 tới 4/4) nên hòa là chuyện thường. Đẩy hòa về mặc định làm giảm nguy cơ khớp nhiễu. Mỗi tổ hợp chấm đúng một lần, và công chẩn đoán E4 không dùng để chọn.

### 5.5. Những gì đã công bố trước

- Tác giả đã biết kết quả **phát hiện** trên validation (ví dụ C3 trễ khoảng 737 s) khi đặt các khoảng thời gian. Vài luật, ví dụ `dominant_fraction`, được thêm khi đã xem pilot, nên pilot không phải dữ liệu độc lập.
- Rủi ro biết trước: chỉ 4 run nên chênh lệch không có ý nghĩa thống kê; ngân sách chọn không đều (8 tổ hợp so với 1); mọi baseline chịu chung lỗi phát hiện của `fused`.
- sha256 của 10 config và 6 incident record được ghim trong bản khai báo.

---

## 6. Task-08: chấm trên validation, chọn, khóa (PR #122)

### 6.1. Thực thi

Lệnh `select-rca-baselines` chấm 27 tổ hợp và 2 mốc, mỗi thứ đúng một lần, ghi vào ledger (sổ chỉ ghi thêm). Lệnh từ chối code chưa commit, từ chối chấm lại, và từ chối đầu vào lệch sha256. Ledger có 69 dòng, không có lần chấm nào hỏng. Bước dựng đồ thị lần đầu chạy khi code chưa commit hết nên đã chạy lại trên commit sạch; nội dung đồ thị không đổi. Một lượt mất khoảng 4 phút; tốn nhất là BARO, khoảng 17 s và 2 GB RAM mỗi run để dựng ma trận.

### 6.2. Bảng kết quả (tổ hợp đã chọn, end-to-end, 4 run lỗi)

Cột C2–C6 là **hạng của đáp án**; 1 là đúng.

| Phương pháp | Top-1 | Top-3 | MRR | Top-1 owner-level | C2 | C3 | C4 | C6 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **`base-manual-auto`** | **4/4** | 4/4 | **1** | 4/4 | 1 | **1** | 1 | 1 |
| Max anomaly | 3/4 | 4/4 | 0,833 | 4/4 | 1 | 3 | 1 | 1 |
| Graph-aware simple | 3/4 | 4/4 | 0,833 | 4/4 | 1 | 3 | 1 | 1 |
| SimpleRCA | 3/4 | 3/4 | 0,786 | 3/4 | 1 | 7 | 1 | 1 |
| Earliest anomaly | 3/4 | 3/4 | 0,775 | 4/4 | 1 | 10 | 1 | 1 |
| Ngưỡng tĩnh | 3/4 | 3/4 | 0,775 | 4/4 | 1 | 10 | 1 | 1 |
| BARO | 2/4 | 2/4 | 0,625 | 2/4 | 1 | 4 | 1 | 4 |
| Mốc hằng | 1/4 | 3/4 | 0,486 | 1/4 | 2 | 9 | 3 | 1 |
| Mốc ngẫu nhiên | 0/4 | 1/4 | 0,243 | 0/4 | 2 | 9 | 9 | 4 |

Cách tính MRR của Max anomaly: (1 + 1/3 + 1 + 1) / 4 = 0,833. Mọi phương pháp đều nộp bài ở cả 4 run, nên conditional trùng với end-to-end.

Nói gọn: **C3 là case tách các phương pháp**, cộng thêm C6 tách BARO.

### 6.3. Kết quả chọn từng baseline

| Baseline | Đã chọn | Quyết bởi |
| --- | --- | --- |
| Max, Earliest, ngưỡng tĩnh | Mặc định | Không có tham số |
| Graph-aware simple | Mặc định: 2; 0,5 | `tie_rank` (4 tổ hợp hòa) |
| `base-manual-auto` | Mặc định: 1000 ms; 0,5; 10 | `tie_rank` (**cả 8 tổ hợp đều 4/4**) |
| SimpleRCA | **`k_sigma` 2**; `m` 3; 600 s | Top-1: 3/4 so với 2/4 của mặc định |
| BARO | Mặc định: 600 s | MRR: 0,625 so với 0,598 |

SimpleRCA là **baseline duy nhất lệch mặc định**, và lựa chọn này mong manh. Khác biệt nằm ở **một run, C6**. Với `k_sigma` 3, `identity` chỉ có 2 chuông, xếp hạng 3 sau `course` và `media`. Hạ xuống 2 thì `identity` có 5 chuông so với 4 của `course`, lên hạng 1. Kết quả test cho thấy đúng sự mong manh đó: SimpleRCA trượt C6 ở **cả 4 run** (mục 6.7).

### 6.4. Công chẩn đoán E4 của `base-manual-auto`

| Case | Trace | Dashboard | Log | Tổng artifact | Đúng từ artifact thứ | Thời gian máy (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| C2 | 3 | 2 | 0 | 5 | 3 | 0,297 |
| C3 | 1 | 2 | 0 | 3 | 3 | 0,375 |
| C4 | 3 | 2 | 0 | 5 | 3 | 0,258 |
| C6 | 3 | 2 | 0 | 5 | 3 | 0,299 |

Artifact thứ 3 luôn là **trace đầu tiên**, mở sau hai panel dashboard. Tức là trace đầu đã cho kết luận đúng, hai trace sau chỉ xác nhận cho đủ 3 phiếu. C3 chỉ có một trace chậm nên dừng sớm.

Cột thời gian là thời gian **máy** chạy luật trên dữ liệu đã xuất. Không được so nó với thời gian của người. Trên test, con số vẫn là 3–5 artifact và đúng từ artifact thứ 3 ở cả 16 run (file [`20`](20-week-20-final-test-results.md) mục 3.2).

### 6.5. Phân tích từng lần trượt (error analysis)

| Baseline | Run | Xếp đầu | Hạng đáp án | Giải thích |
| --- | --- | --- | --- | --- |
| Max anomaly | C3 | `ai-worker` 499,8 | 3 (`ai` 0,42) | Tín hiệu nằm ở tiến trình gọi |
| Graph-aware simple | C3 | `ai-worker` 499,8 | 3 (`ai` 136,7) | Chỉ cộng điểm, không trừ; tính tay ở mục 3.4 |
| Earliest anomaly | C3 | `ai-worker` 85 s | 10 | `ai` không có ô vượt ngưỡng |
| Ngưỡng tĩnh | C3 | `ai-worker`, 2 tín hiệu | 10 | `ai` có 0 tín hiệu vượt |
| SimpleRCA | C3 | `notification`, 9 chuông | 7 (`ai` 3) | Nhiễu nền |
| BARO | C3 | `media` z 48,0 | 4 (`ai` 7,4) | Cột thưa. Giả thuyết chưa kiểm: cột latency của nhà cung cấp bị bỏ vì không đổi |
| BARO | C6 | `course` z 6,4 | 4 (`identity` 4,7) | Giả thuyết chưa kiểm: BARO không có tín hiệu im lặng và chỉ bắt lệch lên |

Gom lại thành ba nguyên nhân. Thứ nhất, **chủ sở hữu khác tiến trình gọi**: làm bốn baseline điểm bất thường trượt C3. Thứ hai, **nhiễu nền** khi gộp nhiều tín hiệu nhỏ: SimpleRCA và BARO. Thứ ba, **service im lặng**: baseline nào có luật im lặng thì đúng C6 trên validation, BARO không có nên trượt.

### 6.6. Khóa `rca-e2.v1` và tái lập

Một file `rca-e2-v1.json` khóa cấu hình của cả 7 baseline, kèm sha256 của mọi đầu vào. Trên test dùng nguyên, **không chọn lại**. Chạy lại lượt thứ hai trên commit `4a1e3ff` cho 29/29 kết quả cùng sha256. Báo cáo validation ghi vài lệch nhỏ về nơi lưu file và tên trường so với bản khai báo; không lệch nào đổi kết quả.

### 6.7. Các baseline trên test (công bố 07/12/2026)

Test có 16 run lỗi, 4 run mỗi case. Bảng ghi số run đúng Top-1:

| Phương pháp | C2 | C3 | C4 | C6 | Tổng | MRR |
| --- | --- | --- | --- | --- | --- | --- |
| Engine | 4/4 | 4/4 | 4/4 | 4/4 | 16/16 | 1,000 |
| `base-manual-auto` | 4/4 | 4/4 | 4/4 | 4/4 | 16/16 | 1,000 |
| Max anomaly | 4/4 | 0/4 | 4/4 | 4/4 | 12/16 | 0,844 |
| Graph-aware simple | 4/4 | 0/4 | 4/4 | 4/4 | 12/16 | 0,833 |
| Earliest anomaly, ngưỡng tĩnh | 4/4 | 0/4 | 4/4 | 4/4 | 12/16 | 0,775 |
| SimpleRCA | 4/4 | 1/4 | 2/4 | 0/4 | 7/16 | 0,558 |
| BARO | 4/4 | 2/4 | 1/4 | 0/4 | 7/16 | 0,571 |

**Bốn phép kiểm đã đăng ký** so engine với bốn baseline (họ `e2-main`). b là số run engine đúng mà baseline sai:

| Engine so với | b | c | p Holm | Kết luận |
| --- | ---: | ---: | ---: | --- |
| SimpleRCA | 9 | 0 | 0,0156 | đạt |
| BARO | 9 | 0 | 0,0156 | đạt |
| Ngưỡng tĩnh | 4 | 0 | 0,2500 | không đủ bằng chứng để kết luận khác biệt |
| Max anomaly | 4 | 0 | 0,2500 | không đủ bằng chứng để kết luận khác biệt |

Với ngưỡng tĩnh và Max anomaly, chỉ 4 run C3 có kết quả khác nhau. Họ có 4 phép kiểm nên cần ít nhất 8 run bất đồng cùng chiều mới có thể đạt. Phép so engine với `base-manual-auto` không thuộc họ này; khi đủ telemetry, cả hai đúng 16/16. Cách đọc đầy đủ ở file [`20`](20-week-20-final-test-results.md) mục 3.1.

---

## 7. Vì sao `base-manual-auto` mạnh như vậy, và điều đó có nghĩa gì

Baseline này đúng 4/4 ở cả 8 tổ hợp trên validation và 16/16 trên test, thường ngay từ trace đầu tiên. Đây không phải lỗi thiết kế baseline. Nó phản ánh đúng testbed.

### 7.1. Lý do kỹ thuật

1. **Trace nối xuyên RabbitMQ.** Testbed truyền ngữ cảnh trace theo message, nên một trace đi được từ request ban đầu, qua hàng đợi, tới worker và các lời gọi của worker. Protocol 15.1 ghi: ở C2–C4, span lỗi/chậm của nguyên nhân **nằm ngay trong trace**. Ví dụ C3 ở mục 3.5 là minh chứng. C6 khác một chút: span của `identity` không có vì tiến trình bị dừng, nhưng span phía bên gọi đã đủ để kết luận.
2. **Lỗi tạo span rất khác thường.** Lúc khỏe 99,9% span dưới 56–58 ms; lúc lỗi có span trên 1 giây. Vì vậy ngưỡng 500 hay 1000 ms, mở 5 hay 10 trace đều ra cùng kết luận.
3. **Cùng quan niệm về "chủ" với đáp án.** Luật đổ lỗi cho chủ của lời gọi qua owner-map, đúng cách đáp án được ghi. Đây là lý do nó đúng C3 trong khi bốn baseline điểm bất thường trượt.

### 7.2. Ý nghĩa với luận điểm của đồ án

Câu "AI tìm ra nguyên nhân mà người truy vết thủ công không tìm ra" **không đứng được** trên bốn case này khi telemetry đầy đủ. Protocol 15.1 và ADR-007 đã lường trước điều đó. Ngày 30/11/2026 nhóm chốt: **không đổi case hay baseline để tạo khoảng cách**, và báo nguyên trạng.

Hệ quả là ở tuần 19, luận điểm được chia ba vế (file [`17`](17-week-19-freeze-and-preregistration.md) mục 5.3). Kết quả test của từng vế:

| Vế | Kỳ vọng khi đăng ký | Kết quả test |
| --- | --- | --- |
| Đủ telemetry (E2) | Mô tả, không kiểm định với `base-manual-auto` | Cả hai đúng 16/16 |
| Thiếu telemetry (E3), giả thuyết chính | Engine đúng nhiều hơn khi giữ 10% trace hoặc mất trace | 12/16 so với 11/16; 11/16 so với 10/16. p Holm = 1,0 ở cả hai: **không đủ bằng chứng để kết luận khác biệt** |
| Công chẩn đoán (E4) | Mô tả số thứ phải mở | `base-manual-auto` mở 3–5 artifact |

Ý tưởng của E3 là đánh vào chỗ phụ thuộc trace của `base-manual-auto`. Kết quả không ủng hộ kỳ vọng đó: khi mất trace, cả hai cùng giảm và chủ yếu cùng trượt C3. Phân tích ở file [`20`](20-week-20-final-test-results.md) mục 4.1.

---

## 8. Những gì đã thay đổi so với thiết kế ban đầu

Thiết kế ban đầu là [`08-ai-rca-design.md`](08-ai-rca-design.md) (trạng thái 17/11/2026).

| Thiết kế (08) | Thực tế | Lý do |
| --- | --- | --- |
| 2.6: engine dựng đồ thị cho mỗi run | Đồ thị cho khoảng bất kỳ; Graph-aware simple dùng 600 s trước `detected_at`; code dùng chung | Cạnh sync thưa |
| 2.6: `shared-resource` là mức Target | Đã có trong schema, không trọng số | Dùng làm bằng chứng vẫn là Target |
| 2.6: async là cặp PRODUCER → CONSUMER | Thêm luật bên phát là **chủ của lệnh** | Relay outbox |
| 2.6: bảng quy về chủ "chờ xác nhận" | Đã cài `owner-map.v1` | Task-01 |
| 2.6: cạnh `scheduler → scheduler-worker` | Đã cài như cạnh thiết kế; Graph-aware simple không dùng | Hai bên không chung trace |
| 4: ngưỡng cố định chỉ để phát hiện | Cũng là **baseline RCA** | Task-03 |
| 4: BARO tự tìm thời điểm đổi trạng thái | Lấy thời điểm từ incident | Mọi baseline dùng cùng incident |
| 4: SimpleRCA "3-sigma/P95" | Đã chọn `k_sigma` **2**; thêm luật im lặng | Validation |
| 4: Graph-aware simple yếu vì "không thấy cạnh bất đồng bộ" | Lý do chính: chỉ cộng điểm, không trừ điểm triệu chứng | Báo cáo validation mục 6 |
| 4.1: C3 quy về ai "còn mở" | Đã giải quyết bằng owner-map dùng chung, khai trước | Mục 4 |
| 4.1: "chậm" so theo từng route | Ngưỡng chung 1000 ms và luật nhánh chiếm ưu thế | Khỏe và lỗi cách nhau rất xa |
| 4.1: C6 "nhiều khả năng" đúng, chưa kiểm | Đúng trên pilot, validation và cả 4 run test | Đã đo |
| 5.2: chỉ conditional và end-to-end | Thêm `diagnostic_only`, owner-level, khớp cơ chế | Chống co mẫu số |
| 5.3: mốc hằng MRR 0,52 | 0,486 | Mốc dùng thứ tự phá hòa |
| 7.6: C4 "khó hơn cho baseline thủ công" | `base-manual-auto` đúng C4 ở validation và cả 4 run test | Đã đo |
| 7.6: kỳ vọng engine có lợi thế | `base-manual-auto` đúng ở mọi run khi đủ telemetry | Mục 7 |

Ba mục trong [danh sách chỗ tài liệu lệch code](document-code-mismatches.md) liên quan tới tuần này. Mục 2 (C3 tính cho ai) đã giải quyết. Mục 9 (`notification-worker` phát tên hàng đợi của `notification`) còn mở trong code đã đóng băng, đồ thị xử lý bằng luật alias. Mục 44 (SimpleRCA so số thực không dung sai) ghi là sai lệch, không chạy lại.

---

## 9. Nối với câu hỏi nghiên cứu và bằng chứng E1–E8

| Bằng chứng / RQ | Tuần 17 đóng góp gì |
| --- | --- |
| **E2** (so với baseline) | Đủ 7 baseline, bộ chấm, cấu hình khóa. Kết quả test ở mục 6.7 |
| **E3** (thiếu dữ liệu) | Phát hiện "`base-manual-auto` mạnh nhờ trace" là lý do E3 thành giả thuyết chính |
| **E4** (công chẩn đoán) | Quy ước đếm artifact và số của `base-manual-auto` |
| **E6** (RCAEval) | Bước 1 xong: tái lập BARO 90/90 case; phần còn lại là Target, không làm |
| **E8** (case study C6) | Đồ thị khoảng ngắn của C6 và cách các baseline xử lý service im lặng |
| **RQ2** (đồ thị có giúp không) | Graph-aware simple và Max anomaly cùng đúng 3/4 trên validation và 12/16 trên test: cộng điểm theo đồ thị không lật được C3. RQ2 chính thức trả lời bằng ablation của engine (file [`20`](20-week-20-final-test-results.md) mục 4.2) |
| **RQ3** (thời gian) | Earliest anomaly là đối chứng; ở C3 đáp án rơi xuống hạng 10 |
| **RQ6** (so với thủ công) | `base-manual-auto` là đối chứng chính |

### Câu hội đồng có thể hỏi

1. **"Baseline thủ công đã đúng hết, vậy engine của em để làm gì?"**
   Gợi ý: đúng, và nhóm báo nguyên trạng: khi đủ telemetry cả hai đúng 16/16. Lý do là trace của testbed nối xuyên RabbitMQ, nên nguyên nhân lộ ngay trong trace. Nhóm kiểm giá trị của engine ở chỗ thiếu dữ liệu (E3), và kết quả là không đủ bằng chứng để kết luận khác biệt. Phần khẳng định được bằng phép kiểm là so với hai phương pháp đã công bố, SimpleRCA và BARO.

2. **"Ở C3, baseline thủ công đúng nhờ bảng quy `ai-llm-provider` → `ai`. Có phải em chỉnh luật cho khớp đáp án?"**
   Gợi ý: bảng được cài ở task-01, dùng chung cho đồ thị, baseline và engine, và khai là luật cố định trước lần chấm validation đầu tiên (11:18:55 so với 11:32:04 UTC). Cho `base-manual-auto` dùng cùng bảng là để engine **không** thắng nhờ quy ước. Với bốn baseline điểm bất thường, bảng kết quả luôn có cột owner-level (16/16 trên test) để người đọc thấy phần khác biệt do quy ước.

3. **"SimpleRCA chọn `k_sigma` 2, khác bài gốc. Có phải chọn cho đẹp?"**
   Gợi ý: 8 tổ hợp và luật chọn được khai trước. Lựa chọn này có lợi cho **baseline** trên validation, không phải cho engine. Nó thắng mặc định nhờ đúng một run C6, và trên test SimpleRCA vẫn trượt cả 4 run C6. Cả hai điều đều được báo cạnh nhau.

4. **"BARO của em có phải BARO thật không?"**
   Gợi ý: gọi nguyên hàm `baro()` của RCAEval 1.12.3. Trên 90 case RE2-TT, đường qua adapter cho xếp hạng giống hệt chương trình gốc, AC@1 0,667 khớp số công bố. Khác biệt: thời điểm chia lấy từ incident thay vì tự tìm, và ma trận metric là của testbed. Phần dựng ma trận chỉ có unit test.

5. **"4 run validation thì chọn tham số có nghĩa gì?"**
   Gợi ý: rất ít, và nhóm nói rõ. Top-1 chỉ có 5 mức. Vì vậy luật hòa đẩy về mặc định, và 6/7 baseline giữ mặc định. Validation chỉ để chọn; kết luận lấy ở test với McNemar và Holm.

6. **"Đồ thị có giúp gì không?"**
   Gợi ý: với baseline đơn giản thì không đổi số run đúng (3/4 trên validation, 12/16 trên test, như Max anomaly), vì lan truyền chỉ cộng điểm cho bên bị gọi. Trong engine, tắt đồ thị làm trượt cả 4 run C3, nhưng 4 cặp là chưa đủ để kết luận khác biệt.

7. **"Vì sao bốn baseline cùng trượt C3, có phải em dựng case để chúng thua?"**
   Gợi ý: bốn case được chốt trong ADR-006, trước khi các baseline này được cài. Chúng trượt vì điểm nằm ở tiến trình gọi (`ai-worker`), trong khi đáp án là service chủ (`ai`). Ở owner-level chúng đúng, và nhóm báo cả hai con số.

---

## Tóm tắt

- Tuần 17 chuẩn bị mọi thứ để chấm phần đoán nguyên nhân công bằng, trước khi có engine.
- **Đồ thị `graph.v1`** vẽ lại "ai gọi ai" từ trace và metric, có năm loại cạnh. Bên phát của cạnh async là chủ của lệnh. Kiểm trên 20 run: 17 pass, 3 warn, không lỗi cấu trúc; năm cạnh chưa được tải kích hoạt.
- **`owner-map.v1`** quy hạ tầng về service chủ; `ai-llm-provider` → `ai`.
- **Bộ chấm:** mỗi bài xếp đủ 10 ứng viên; từ chối trả lời hay sai mẫu đều tính trượt. Mốc hằng có MRR 0,486 và Top-3 75%, nên chỉ số chính là Top-1 và MRR.
- **Bảy baseline:** ai kêu to nhất (Max), kêu đầu tiên (Earliest), vượt nhiều vạch nhất (ngưỡng tĩnh), kêu to cộng điểm theo đồ thị (Graph-aware simple), đọc trace như kỹ sư (`base-manual-auto`), đếm chuông (SimpleRCA), lệch xa thói quen nhất (BARO).
- **Vì sao trượt C3:** bốn baseline điểm bất thường gắn điểm cho tiến trình gọi `ai-worker`, còn đáp án là chủ `ai`; ở owner-level chúng đúng. SimpleRCA và BARO trượt vì nhiễu.
- **Chọn:** 27 tổ hợp khai trước 13 phút; 6/7 baseline giữ mặc định; SimpleRCA chọn `k_sigma` 2 nhờ đúng một run.
- **Validation:** `base-manual-auto` 4/4; bốn baseline điểm bất thường và SimpleRCA 3/4; BARO 2/4.
- **Test:** engine và `base-manual-auto` cùng đúng 16/16; bốn baseline điểm bất thường 12/16; SimpleRCA và BARO 7/16. Engine so với SimpleRCA, BARO: đạt. So với ngưỡng tĩnh, Max anomaly: không đủ bằng chứng để kết luận khác biệt.

## Câu hỏi tự kiểm tra

1. Đồ thị động khác bản vẽ kiến trúc thế nào, và bản vẽ dùng để làm gì?
   <details><summary>Đáp án</summary>Đồ thị động vẽ lại từ trace và metric thật của một run hoặc một khoảng thời gian, kèm số lời gọi và số lỗi. Bản vẽ chỉ dùng để kiểm tra đồ thị (cạnh lạ, đảo chiều, độ phủ), không thay nó.</details>

2. Vì sao bên phát của cạnh async không lấy theo tên trên span PRODUCER?
   <details><summary>Đáp án</summary>Vì span đó thuộc tiến trình relay đọc bảng outbox, chưa chắc là service ra lệnh. Đồ thị tra danh mục 12 lệnh để lấy chủ của lệnh; riêng <code>ai.document.extract</code> có hai bên phát nên lấy service đã ghi outbox.</details>

3. Cạnh `scheduler → scheduler-worker` được đưa vào đồ thị thế nào, và Graph-aware simple có dùng nó không?
   <details><summary>Đáp án</summary>Hai bên không chung trace, chỉ gặp nhau qua bảng job trong <code>scheduler_db</code>, nên cạnh được thêm như cạnh thiết kế, không trọng số. Graph-aware simple chỉ dùng cạnh sync đã quan sát nên không dùng nó.</details>

4. Kiểm đồ thị trên 20 run cho kết quả gì? Vì sao năm cạnh vắng không phải lỗi đồ thị?
   <details><summary>Đáp án</summary>17 pass, 3 warn, không lỗi cấu trúc; độ phủ bằng trace 39/44 ở 19/20 run. Năm cạnh vắng là <code>e08</code>, <code>e22</code> (chỉ gọi ở bước chuẩn bị của k6), <code>e12</code> (chỉ khi đặt avatar) và hai cạnh <code>e17</code> (thông báo không đính kèm media). Tải thử không đi qua chúng, nên đó là giới hạn của tải, ghi vào giới hạn RQ2.</details>

5. Vì sao từ chối trả lời (`insufficient_evidence`) và nộp sai mẫu (`diagnostic_only`) đều tính trượt?
   <details><summary>Đáp án</summary>Để mẫu số không co lại. Nếu loại các bài đó khỏi mẫu số, một phương pháp có thể né case khó và trông chính xác hơn thực tế.</details>

6. Tính MRR của mốc hằng trên bốn case.
   <details><summary>Đáp án</summary>Thứ tự phá hòa đặt <code>identity</code> hạng 1, <code>course</code> 2, <code>media</code> 3, <code>ai</code> 9. MRR = (1 + 1/2 + 1/3 + 1/9) / 4 = 0,486. Số 0,52 ở file 08 là cách xếp cố định tốt nhất, không phải mốc này.</details>

7. Ở C3, `ai-worker` có điểm 499,8; trọng số `ai-worker → course` là 0,667 và `course → ai` là 0,818. Graph-aware simple với `w` = 0,5 cho `ai` bao nhiêu điểm? Đúng hay sai?
   <details><summary>Đáp án</summary>0,42 + 0,5 × 0,667 × 0,818 × 499,8 ≈ 136,7. Vẫn thua <code>ai-worker</code> 499,8 và <code>course</code> 167,0 nên <code>ai</code> hạng 3, sai. Lan truyền chỉ cộng cho bên bị gọi, không trừ điểm của triệu chứng.</details>

8. `base-manual-auto` đi trong trace theo luật nào, và vì sao không chỉ dùng ngưỡng 1000 ms?
   <details><summary>Đáp án</summary>Đi tiếp vào span con khi nó lỗi, vượt 1000 ms, hoặc chiếm từ 0,5 thời gian của cha, tới span CLIENT sâu nhất, rồi tra owner-map ra chủ. Span cha luôn dài hơn con, nên chỉ dùng ngưỡng thì có thể dừng ở lời gọi ngoài cùng thay vì chỗ gây chậm.</details>

9. Vì sao Max anomaly trượt C3 nhưng owner-level vẫn đúng? SimpleRCA và BARO có trượt vì cùng lý do không?
   <details><summary>Đáp án</summary>Detector gắn tín hiệu của cạnh cho bên gọi, nên điểm 499,8 thuộc <code>ai-worker</code>, còn <code>ai</code> chỉ 0,42. Gộp worker với chủ thì đúng. SimpleRCA và BARO trượt vì nhiễu: chúng xếp <code>notification</code> và <code>media</code> đầu, nên owner-level cũng sai.</details>

10. Vì sao `rca-candidates.v1` phải vào `main` trước lần chấm đầu, và bằng chứng là gì?
    <details><summary>Đáp án</summary>Để không ai thêm tham số sau khi xem kết quả. Bản khai báo merge lúc 11:18:55 UTC ngày 30/11; lần chấm đầu lúc 11:32:04 UTC, trên commit có chứa nó; ledger chặn chấm lại.</details>

11. SimpleRCA chọn `k_sigma` 2 nhờ đâu, và trên test thì sao?
    <details><summary>Đáp án</summary>Nhờ đúng một run C6 của validation: <code>identity</code> có 5 chuông so với 4 của <code>course</code>. Trên test, SimpleRCA trượt C6 ở cả 4 run. Lựa chọn qua 8 tổ hợp trên 4 run rất dễ khớp nhiễu.</details>

12. Vì sao `base-manual-auto` đúng ở mọi run khi đủ telemetry, và điều đó thay đổi luận điểm của đồ án ra sao?
    <details><summary>Đáp án</summary>Trace nối xuyên RabbitMQ nên nguyên nhân lộ ngay trong trace; span lỗi dài hơn lúc khỏe hàng chục lần; luật quy về chủ trùng cách ghi đáp án. Vì vậy không thể nói "AI tìm ra cái người không tìm ra". Trọng tâm chuyển sang E3 (thiếu dữ liệu), nhưng test cho kết quả không đủ bằng chứng để kết luận khác biệt (p Holm = 1,0).</details>

13. Trên test, engine 16/16 và Max anomaly 12/16. Vì sao vẫn không được kết luận khác biệt?
    <details><summary>Đáp án</summary>Chỉ 4 run C3 có kết quả khác nhau (b = 4, c = 0), p Holm = 0,25. Họ có 4 phép kiểm nên cần ít nhất 8 run bất đồng cùng chiều. Câu được phép viết: "không đủ bằng chứng để kết luận khác biệt".</details>
