# Các case lỗi và workload mô phỏng người dùng

> **File này giải thích gì:** các "vụ án" mà đồ án dùng để thử AI, và "đám đông" người dùng ảo làm nền cho các vụ án đó. Bốn case đã chạy thật (C2, C3, C4, C6) được kể kỹ: người dùng thấy gì, lỗi được gây ra thế nào, đáp án là gì, lỗi lan đi đâu, nhìn thấy bằng tín hiệu nào. Phần workload giải thích vì sao học viên ảo phát lại phiên học thật thay vì bắn request đều. Mỗi chỗ đều đặt thiết kế ban đầu cạnh điều đã xảy ra khi chạy thật.
>
> **Nguồn gốc (canonical):**
>
> - Case theo thiết kế: [`../architecture/complex-case-catalogue-and-rca-result-v0.md`](../architecture/complex-case-catalogue-and-rca-result-v0.md) (mục 1–3), [`../architecture/data-ownership-and-fault-matrix-v2.md`](../architecture/data-ownership-and-fault-matrix-v2.md) (mục 5–6, fault FA–FH)
> - Case khi chạy thật: [`../architecture/fault-pilot-report-v1.md`](../architecture/fault-pilot-report-v1.md), [`fault-manifest-v2.json`](../../../aiops-platform/faults/manifests/fault-manifest-v2.json)
> - Workload: [`../architecture/workload-design-v1.md`](../architecture/workload-design-v1.md), [`../architecture/workload-realism-report-v1.md`](../architecture/workload-realism-report-v1.md), tham số ở [`../../../aiops-platform/load/params/`](../../../aiops-platform/load/params/)
> - Đánh giá và kết quả: [`../architecture/evaluation-protocol-v1.md`](../architecture/evaluation-protocol-v1.md) (mục 4.2, 5.2–5.5, 7.3, 8.4, 15), [`../architecture/final-test-findings-v1.md`](../architecture/final-test-findings-v1.md)
> - Quyết định: [`../adr/adr-006-trim-project-scope-v1.md`](../adr/adr-006-trim-project-scope-v1.md) (mục 3–5), [`../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md`](../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md), [`../adr/adr-004-service-access-token-and-api-surfaces-v1.md`](../adr/adr-004-service-access-token-and-api-surfaces-v1.md), [`../adr/adr-005-merge-auth-student-into-identity-v1.md`](../adr/adr-005-merge-auth-student-into-identity-v1.md)
> - Phạm vi và kế hoạch: [`../direction/project-scope-v2.md`](../direction/project-scope-v2.md) (mục 3.4), [`../plan/plan-v0.4-24-weeks.md`](../plan/plan-v0.4-24-weeks.md) (mục 0, giai đoạn 5, mục 8–9)
> - Code LMS đã đối chiếu: [`export-courses-csv.use-case.ts`](../../../lms/services/course/src/application/use-cases/courses/export-courses-csv.use-case.ts), [`run-job.use-case.ts`](../../../lms/services/ai/src/application/use-cases/jobs/run-job.use-case.ts), [`ai/env.schema.ts`](../../../lms/services/ai/src/config/env.schema.ts), [`cleanup-media.use-case.ts`](../../../lms/services/media/src/application/use-cases/cleanup/cleanup-media.use-case.ts), [`media/env.schema.ts`](../../../lms/services/media/src/config/env.schema.ts), [`service-token.provider.ts`](../../../lms/packages/common/src/auth/service-token.provider.ts)
>
> Khi ghi chú này khác code hoặc tài liệu gốc thì code và tài liệu gốc đúng.
>
> **Trạng thái:** viết 17/11/2026 như bản thiết kế. Soát lại 28/12/2026: thân bài đã ghi thực tế (pilot 20–23/11, dataset 23–25/11, đợt thi thật 02–03/12). Quá trình chi tiết đọc ở file [`12`](12-week-13-15-semi-real-workload.md) (workload) và [`13`](13-week-14-15-faults-runner-pilot-dataset.md) (gây lỗi, pilot).

Khái niệm nền (service, worker, queue, command, timeout, retry, token, JWKS, service token, trace, span, metric, log, k6) ở [khái niệm nền](02-basic-concepts.md). Các khái niệm thực nghiệm (run, ground truth, validation/test, campaign) ở [khái niệm thực nghiệm](07-experiment-concepts.md). Lịch sử vì sao có các case này ở [đợt tái cấu trúc](03-refactor-v1-to-v2.md).

---

## 0. Đọc nhanh trong một phút

**Ý chính:** muốn thử "thám tử AI", cần hai thứ:

1. **Vụ án có đáp án** (case): cố tình gây một lỗi ở một chỗ đã biết, ghi lại đáp án, rồi xem AI và các cách làm khác có tìm ra không.
2. **Đám đông giống thật** (workload): người dùng ảo đi lại, nghỉ, bỏ dở, thử lại như người thật. Nhờ vậy camera (telemetry) có cái để quay, và vụ án xảy ra giữa tiếng ồn bình thường của một ngày học.

**Đã làm tới đâu:**

- Bốn case C2, C3, C4, C6 đã chạy thật, đều tái lập được. Chạy thử (pilot) làm **3 trong 4 case phải sửa mô tả**, vì hệ thống không phản ứng đúng như dự đoán trên giấy. C1, C5, C7 không làm.
- Học viên ảo **phát lại phiên học thật** từ một log Moodle công khai. Giảng viên và admin theo mô hình tự đặt, vì không có log công khai cho hai vai này.
- Đợt thi thật có 16 lần chạy có lỗi (4 case × 4 lần) và 6 lần chạy khỏe.

---

## 1. Case là gì và bảy case C1–C7

### 1.1. Ba từ cần phân biệt

- **Fault** (FA–FH): cơ chế gây lỗi. Nó bật/tắt được, tái lập được, và không sửa code nghiệp vụ. Ví dụ "chèn trễ vào MinIO".
- **Case** (C1–C7): kịch bản gồm một fault, chuỗi nhân quả dự kiến và **ground truth** (đáp án: service nào là nguyên nhân gốc, thành phần nào, kiểu lỗi gì, bật lúc nào, tắt lúc nào).
- **Trạng thái kiểm chứng** của case: chuỗi nhân quả đã được thấy thật tới mức nào. Đánh giá dùng ba mức (evaluation-protocol-v1 mục 3.2):
  - `run`: chuỗi nhân quả đã chạy thật trong pilot, tín hiệu đã đo, tham số đã chốt.
  - `signals_measured`: telemetry đã có tín hiệu cần thiết, nhưng cơ chế gây lỗi chưa chạy.
  - `hypothesis`: chuỗi nhân quả chưa kiểm chứng.

**Tiêu chí "case phức tạp" ban đầu** (ADR-002) là nguyên nhân gốc nằm **ngoài đường đi của request bị lỗi**. ADR-006 nói thẳng một giới hạn của tiêu chí này: trace đã nối xuyên RabbitMQ, nên ở C3–C6 span chậm hoặc lỗi của nguyên nhân thường nằm ngay trong trace. Vì vậy đồ án không lập luận rằng "người không tìm ra", mà đo các cách chẩn đoán trên cùng một bộ lần chạy.

### 1.2. Bảng bảy case

| Case | Người dùng thấy gì (khi chạy thật) | Fault | Nguyên nhân gốc (`root_cause_service` / component) | Mức (ADR-006) | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| C1 | (dự kiến) Upload xong mà bước hoàn tất chậm/timeout | FB | `notification-worker` / `notification-worker-rabbitmq` | Target | Không làm; chuỗi lan còn là giả thuyết |
| C2 | Mọi thao tác học chậm; vào cao điểm thì lỗi 504 hàng loạt | FC (viết lại) | `course` / `course-postgres` | **MVP** | `run` |
| C3 | Job AI soạn bài chậm hơn 30 giây nhưng vẫn xong | FD | `ai` / `ai-llm-provider` | **MVP** | `run` |
| C4 | Upload chậm, ảnh thu nhỏ (thumbnail) đến muộn | FA | `media` / `media-minio` | **MVP** | `run` |
| C5 | (dự kiến) Đợt thông báo hàng loạt thiếu người nhận | FE | `identity` / `identity-postgres` | Target | Không làm; mới đo tín hiệu |
| C6 | Đăng nhập lỗi ngay; sau 10–20 giây mọi trang lỗi 5xx | FG | `identity` / `identity` | **MVP** | `run` |
| C7 | (dự kiến) Nhiều service trả 401 cùng lúc | FH | `identity` / `identity-jwks` | Target | Không làm; mới đo tín hiệu |

FF (quá tải CPU/bộ nhớ) không có case riêng.

### 1.3. Vì sao bốn case MVP là C2, C3, C4, C6

- **Bốn nguyên nhân gốc ở bốn service khác nhau:** `course`, `ai`, `media`, `identity`. Nếu giữ cả C5 và C7 thì ba case cùng đáp án `identity`. Khi đó một bảng xếp hạng cố định "luôn đặt `identity` đầu" ăn điểm dễ (ADR-005 tính Top-3 khoảng 71% trên 7 case).
- **Tín hiệu đã sẵn:** lúc chọn, C6 đã chạy thử và ba case kia đã có tín hiệu trong telemetry.
- **Mỗi case lặp `R = 5` lần:** lần 1 cho validation (thi thử, để chỉnh ngưỡng và trọng số), lần 2–5 cho test (thi thật). Tổng 20 run có lỗi, trong đó 16 run test.

**Bốn case khác đáp án vẫn chưa đủ chặn việc ăn điểm nhờ đoán mò.** Đồ án luôn báo kèm một mốc gọi là **xếp hạng hằng**: một danh sách cố định, không nhìn dữ liệu, bắt đầu bằng `identity, course, media, …`. Danh sách này luôn có ba trong bốn đáp án ở ba hạng đầu, còn `ai` ở hạng 9. Vì vậy:

- Top-3 của nó là 3/4 = **75%**, dù nó không biết gì.
- Top-1 của nó chỉ là 1/4 = **25%** (đúng ở C6).
- MRR của nó là (1 + 1/2 + 1/3 + 1/9) / 4 = **0,486**.

Kết quả thi thật khớp với tính tay này: 4/16 ở Top-1, 0,750 ở Top-3. Bài học: với bộ bốn case này, **Top-1 và MRR phân biệt được các phương pháp, Top-3 thì không**. Ý nghĩa của Top-1, Top-3, MRR ở [khái niệm nền](02-basic-concepts.md) mục 8.5.

### 1.4. Điều kiện để một case được vào đợt chấm chính thức

Theo evaluation-protocol-v1 mục 5.2, phải đủ cả năm:

1. Fault injector bật/tắt được, tái lập được, có thời điểm bắt đầu/kết thúc và cách reset.
2. Triệu chứng dự kiến xuất hiện thật trong pilot. Không xảy ra thì phải sửa mô tả case hoặc loại, có ghi lý do.
3. Tín hiệu bắt buộc có mặt, hoặc chỗ thiếu được ghi là giới hạn của case.
4. Có ground truth hợp lệ theo schema `RunGroundTruth`.
5. Pilot đã chạy và đã chốt thời lượng các pha, cường độ lỗi, độ trễ lan truyền.

Cả bốn case MVP đạt đủ năm điều kiện sau pilot 20–23/11/2026. Điều kiện 2 là điều kiện có tác dụng nhất: C3, C4 phải sửa mô tả, C6 phải sửa số đo khoảng yên lặng.

---

## 2. Bốn case MVP

Mỗi case dưới đây kể theo cùng một trình tự: câu chuyện, cơ chế, đáp án, đường lan, tín hiệu, và việc truy vết thủ công khó dễ ra sao. Chỗ nào thực tế khác thiết kế thì cả hai được ghi cạnh nhau.

**Đối thủ "người truy vết thủ công".** Mỗi case so engine với một chương trình tên `base-manual-auto`. Nó làm theo một quy trình cố định bắt chước kỹ sư vận hành:

1. Xem 2 bảng dashboard: tỉ lệ lỗi 5xx và độ trễ p95 theo service.
2. Tìm các trace có span lỗi hoặc span dài từ 1 giây trở lên.
3. Mở từng trace, đi theo nhánh lỗi hoặc chậm tới span gọi ra ngoài (CLIENT) nằm sâu nhất. Nó được đi xuyên qua hàng đợi và lời gọi xin token.
4. Kết luận **chủ sở hữu** của thứ mà span đó gọi tới. Bảng tra chủ sở hữu (`owner-map`) nói, ví dụ, `course-postgres` thuộc `course`.
5. Dừng khi có 3 trace cùng cho kết luận, hoặc khi đã mở 10 trace. Không có trace nào kết luận được thì xem log, rồi xếp hạng theo dashboard.

Hình dung như một thám tử làm theo quy trình: luôn lần theo dấu chân sâu nhất trong hồ sơ. Nó **là chương trình, không phải người thật**. Thiết kế chi tiết ở [file 15](15-week-17-graph-and-rca-baselines.md).

**Kết quả thi thật theo case** (số run đặt đúng thủ phạm ở hạng 1, trên 4 run mỗi case):

| Phương pháp | C2 | C3 | C4 | C6 |
| --- | --- | --- | --- | --- |
| RCA engine | 4/4 | 4/4 | 4/4 | 4/4 |
| `base-manual-auto` | 4/4 | 4/4 | 4/4 | 4/4 |
| Bốn baseline chỉ dựa trên điểm bất thường | 4/4 | **0/4** | 4/4 | 4/4 |
| SimpleRCA (đã công bố) | 4/4 | 1/4 | 2/4 | 0/4 |
| BARO (đã công bố) | 4/4 | 2/4 | 1/4 | 0/4 |
| Xếp hạng hằng (mốc) | 0/4 | 0/4 | 0/4 | 4/4 |

"Bốn baseline chỉ dựa trên điểm bất thường" là Max anomaly, Earliest anomaly, ngưỡng tĩnh và Graph-aware simple. Bảng này chỉ mô tả; kết luận thống kê ở [file 20](20-week-20-final-test-results.md).

### 2.1. C2 — Mọi thao tác học chậm vì database của `course` chậm (case đối chứng dễ)

**Câu chuyện.** Giữa buổi học, sinh viên bấm "ghi danh", "làm quiz", "xem tiến độ": tất cả chậm hẳn. Ngày thường thì không có thông báo lỗi, chỉ là chờ lâu. Đúng giờ cao điểm thì khác hẳn: trang báo lỗi hàng loạt.

**Vì sao phải viết lại.** Bản cũ của C2 nói "nhiều lần xuất CSV khối lượng lớn giữ kết nối database làm cạn pool". Code không làm vậy: `export-courses-csv.use-case.ts` (dòng 8 và 14–16) đọc **từng khối 500 dòng** theo `id` tăng dần, chính là để không giữ một truy vấn dài. Vì cơ chế cũ không thể xảy ra, ADR-006 đổi sang chèn trễ có kiểm soát.

**Cơ chế gây lỗi.** Một proxy (trạm trung chuyển, dùng phần mềm toxiproxy) tên `course-to-postgres` đứng giữa `course` và PostgreSQL. Khi bật lỗi, mỗi lượt trả lời của database chậm thêm **200 ± 20 ms**, kéo dài **600 giây**. Proxy luôn nằm trên đường đi, kể cả ở run khỏe, để hai loại run chỉ khác nhau ở chỗ có bật lỗi hay không. Lúc không bật, nó chỉ thêm khoảng 0,02 ms mỗi truy vấn.

**Ground truth.** `fault_type=dependency_latency`, `root_cause_service=course`, `root_cause_component=course-postgres`.

**Đường lan.**

```text
proxy chèn trễ ──> course-postgres ──> course (mọi route) ──> gateway ──> người dùng thấy chậm
                                           │
                                           └─ ai-worker gọi course cũng chậm, nhưng chỉ khi có job AI đang chạy
```

**Chạy thật thấy gì.** Cùng một lỗi cho hai kết cục khác nhau tùy tải:

- **Tải thường** (`normal-mixed`): truy vấn trung bình từ 1,3 lên 289 ms, lộ sau khoảng 10 giây, **không có span lỗi**. Người dùng gần như không bỏ đi (2 phiên mất kiên nhẫn trong cả cửa sổ lỗi).
- **Trùng cao điểm** (`healthy-spike`): 75–81% request lỗi **504**. Lý do là database chỉ có một số kết nối cố định. Mỗi truy vấn giữ kết nối lâu thêm 200 ms, nên khi đông người thì mọi kết nối đều bận và truy vấn mới phải xếp hàng. Thời gian một truy vấn (tính cả chờ) nhảy từ 0,6 ms lên 60,7 giây, trong khi gateway chỉ chờ 5 giây rồi trả 504.

Đây là điều thiết kế không lường trước: "chậm 200 ms" không phải một mức lỗi cố định, mức độ nặng nhẹ phụ thuộc số người đang dùng.

**Tín hiệu nhìn thấy được.**

- `lms_dependency_duration_seconds{dependency_identity="course-postgres"}` tăng **đồng loạt ở mọi `operation_name`**.
- Trong trace của route `course`, các span `course-postgres *` dài ra.
- Độ trễ cạnh `gateway-course` tăng.

**Truy vết thủ công: dễ, và đó là chủ ý.** Mở trace chậm nhất của một route `course` là thấy ngay span `course-postgres …`. ADR-006 đặt C2 làm **case đối chứng dễ**, để phép so sánh có cả chỗ đối thủ được kỳ vọng làm đúng. Kết quả đúng như dự kiến: mọi phương pháp, kể cả SimpleRCA và BARO, đều đúng 4/4.

**Giới hạn còn lại.** Không có metric của pool kết nối, nên dữ liệu không phân biệt được "pool cạn" với "database chậm".

### 2.2. C3 — Job AI soạn bài chậm vì nhà cung cấp LLM chậm

**Câu chuyện.** Giảng viên bấm "AI soạn bài". Bình thường job xong trong chớp mắt (vì LLM là bản giả lập). Lần này màn hình hiện "đang chạy" hơn 30 giây rồi mới xong. Không ai thấy thông báo lỗi nào.

**Luồng liên quan (W6).**

```text
Giảng viên ─> gateway ─> course ─> ai ══(command)══> ai-worker ─> ai-llm-provider (LLM)
                                                         ├─> media  (đọc byte tài liệu)
                                                         └─> course (ai-context, ghi nội dung, tạo quiz)
Tài liệu: media ══(command extract)══> ai-worker; PDF và ảnh được trích qua LLM, TXT/MD đọc thẳng
```

(`─>` gọi HTTP đồng bộ, `══>` command qua RabbitMQ.)

**Cơ chế gây lỗi.** Một **LLM stub** (nhà cung cấp LLM giả, chạy trong Compose) được chỉnh để trả lời chậm **30 giây cộng ngẫu nhiên 0–5 giây**, không trả lỗi, trong **900 giây**.

**Ground truth.** `fault_type=dependency_latency`, `root_cause_service=ai`, `root_cause_component=ai-llm-provider`. Chú ý điểm mấu chốt của case này: **chủ sở hữu** của kết nối tới LLM là `ai`, nhưng **tiến trình** thực sự gọi LLM là `ai-worker`.

**Thiết kế dự đoán gì và thực tế ra sao.**

| | Thiết kế (catalogue) | Chạy thật |
| --- | --- | --- |
| Kết cục của job | Kẹt rồi thất bại (`FAILED` hoặc `WORKER_INTERRUPTED`) | **Vẫn hoàn tất** |
| Tài liệu đính kèm | Mãi "đang trích nội dung" | Không đổi (42 ms) |
| Đường lan | LLM → `ai-worker` → `ai` → `course` | Chỉ `ai-llm-provider → ai-worker` |
| Người dùng | Thấy lỗi muộn | Request lỗi 0,08%, chỉ chờ lâu hơn |

Lý do nằm ở các giới hạn thời gian trong code. Một lần gọi LLM được phép kéo dài tới 240 giây (`AI_COMPLETION_TIMEOUT_MS`), nên trễ 30–35 giây chưa chạm giới hạn và job không hỏng. Workload chỉ upload tệp TXT, mà TXT được đọc thẳng chứ không qua LLM, nên việc trích tài liệu cũng không chậm. Mô tả case và đáp án về đường lan đã được sửa theo số đo này.

**Triệu chứng đến muộn, và độ muộn do lịch người dùng quyết định.** Lỗi bật lên mà không có job AI nào thì không ai thấy gì. Mỗi phiên giảng viên dùng AI phải tạo khóa học, thêm bài, upload và đồng bộ tài liệu trước, mất 3–4 phút, rồi mới tạo job. Ở pilot, job AI đầu tiên tới sau khi bật lỗi từ 14 giây tới 329 giây tùy lần chạy. Vì vậy thời lượng lỗi được kéo từ 600 lên 900 giây, để cả lần chạy có job tới muộn vẫn kịp lộ. Ở đợt thi thật, detector báo sau 149, 265, 434 và 454 giây, chậm nhất trong bốn case.

**Tín hiệu nhìn thấy được.**

- Span CLIENT `ai-llm-provider POST chat/completions` dài hơn 30 giây.
- `lms_dependency_duration_seconds{dependency_identity="ai-llm-provider"}` tăng.
- Span CONSUMER `ai-worker--run-ai-job-v1` kéo dài; message `run-ai-job` chưa xác nhận xong dồn lại ở hàng đợi.

**Đây là case duy nhất tách được các phương pháp ở nhóm điểm bất thường.** Mọi triệu chứng đều hiện ở `ai-worker`, còn bản thân `ai` gần như không có gì bất thường. Phương pháp nào kết luận "ai kêu to nhất là thủ phạm" sẽ chọn `ai-worker` và trượt. Đó là điều xảy ra với cả bốn baseline dựa trên điểm bất thường, ở cả bốn run.

Thiết kế lo rằng `base-manual-auto` cũng sẽ trượt vì lý do này. Thực tế nó đúng 4/4, vì nó dùng chung bảng chủ sở hữu với engine: span chậm gọi tới `ai-llm-provider`, và bảng ghi `ai-llm-provider` thuộc `ai`. Vì vậy **không được nói engine đúng C3 nhờ một năng lực mà quy trình thủ công không có**.

**Giới hạn còn lại.** C3 dựa vào một tín hiệu duy nhất (cạnh `ai-worker → ai-llm-provider`), nên kết quả ở case này mong manh hơn ba case kia. Ảnh hưởng cụ thể ở [file 21](21-week-21-error-analysis-and-freeze.md).

### 2.3. C4 — Upload và thumbnail chậm vì MinIO chậm

**Câu chuyện.** Giảng viên upload ảnh bìa khóa học. Bước "hoàn tất upload" chậm thấy rõ, và ảnh thu nhỏ hiện ra muộn hơn thường lệ. Không có gì hỏng hay mất.

**Luồng liên quan (W4).**

```text
client ─> gateway ─> media (xin "ý định upload") ─> client đẩy thẳng file lên MinIO
       ─> media (upload-complete: kiểm kích thước + SHA-256, copy tmp/ → thư mục ngày, xóa tmp/)
       ─> media READY ══> media-worker tạo thumbnail
```

**Cơ chế gây lỗi.** Hai proxy `media-to-minio` và `media-worker-to-minio` chèn trễ **300 ± 30 ms** vào mỗi lượt trả lời của MinIO, trong **600 giây**. Client đẩy file thẳng lên MinIO không đi qua proxy, nên bước đó không chậm.

**Ground truth.** `fault_type=dependency_latency`, `root_cause_service=media`, `root_cause_component=media-minio`.

**Thiết kế dự đoán gì.** Tên cũ của case là "tệp vừa upload biến mất". Chuỗi dự kiến là: MinIO chậm → upload kẹt ở trạng thái `PENDING` → nhiều phút sau, job dọn media coi đó là upload bỏ dở và **xóa tệp**. Nếu xảy ra, đây sẽ là case khó truy vết nhất: lúc tệp biến mất thì MinIO đã khỏe lại, và trace của job dọn trông hoàn toàn bình thường.

**Vì sao chuỗi đó không xảy ra.** Pilot cho thấy ba lý do, và chuỗi này đã bị bỏ khỏi mô tả case:

- Trễ 300 ms chỉ làm upload **chậm**, không làm **hỏng**. Không có span lỗi nào, và không phiên nào kết thúc bất thường trong cửa sổ lỗi.
- Media chỉ bị coi là bỏ dở sau hạn upload 900 giây cộng 15 phút ân hạn, tức 30 phút. Sau khi lỗi bật ở phút 18, một run 48 phút không còn đủ thời gian cho việc đó.
- Job dọn chạy một lần lúc "2 giờ sáng" của ngày nén, tức phút thứ 4 của run, trước khi lỗi bật.

**Đường lan thật.**

```text
MinIO chậm ─┬─> media ─> gateway          (upload và đọc tệp chậm)
            └─> media-worker              (tạo thumbnail chậm, ngoài đường request)
```

**Chạy thật thấy gì.** Mỗi lời gọi MinIO từ khoảng 1–3 ms lên khoảng 300 ms; `get-object` lên 598 ms vì phải hỏi MinIO hai lượt. Triệu chứng lộ sau 100–155 giây ở tải thường, 25–35 giây vào cao điểm. Giống C3, độ trễ này do **lượt upload đầu tiên tới muộn**, không do lỗi. Tỉ lệ request lỗi chỉ 0,12%.

**Tín hiệu nhìn thấy được.**

- Span `media-minio *` chậm ở cả `media` và `media-worker`, không có span lỗi.
- `lms_dependency_duration_seconds{dependency_identity="media-minio"}` tăng.

**Truy vết thủ công: thực tế không khó.** Thiết kế từng ghi C4 là case khó nhất cho baseline thủ công. Dự đoán đó dựa trên chuỗi "tệp biến mất", nên khi chuỗi bị bỏ thì lý do khó cũng mất theo: span `media-minio` chậm nằm ngay trong trace upload. `base-manual-auto` đúng 4/4.

### 2.4. C6 — Cả hệ thống lỗi 5xx sau một khoảng yên lặng vì `identity` ngừng

**Câu chuyện.** Đột nhiên không ai đăng nhập được. Người đang dùng dở vẫn bấm được bình thường thêm vài giây tới vài chục giây. Rồi **mọi trang** báo lỗi cùng lúc, kể cả trang khóa học và upload, dù `course` và `media` vẫn khỏe.

**Cơ chế gây lỗi.** Lệnh `docker pause` đóng băng tiến trình `identity` trong **300 giây**.

**Vì sao có khoảng yên lặng.** Gateway cần một **service token** (thẻ ra vào) để gọi các service phía sau, và `identity` là nơi cấp thẻ. Code `service-token.provider.ts` xử lý như sau:

- Khi thẻ đã qua 50% thời hạn, gateway xin thẻ mới **ở nền**.
- Nếu xin không được, gateway **tạm dùng thẻ cũ** chừng nào nó còn hạn.
- Khi thẻ cũ hết hạn hẳn, mọi lời gọi ra phía sau đều thất bại.

Ví von: phòng cấp thẻ đã đóng cửa, nhưng thẻ trong túi bạn còn hạn nên bảo vệ vẫn cho qua. Hết hạn thì không ai qua được.

Thời hạn thẻ (TTL) mặc định là 600 giây. Đồ án đặt **60 giây cho mọi run**, cả run khỏe, để khoảng yên lặng đủ ngắn mà hai loại run vẫn cùng cấu hình.

**Vì sao khoảng yên lặng là 10–20 giây chứ không phải 70–74 giây.** Bản thiết kế ghi 70–74 giây, lấy từ một lần chạy thử nhanh. Pilot đo được 10–20 giây ở tải thường và 1,2–10 giây vào cao điểm. Hai con số không mâu thuẫn: lúc `identity` bị đóng băng, thẻ đang có của gateway còn lại bao nhiêu giây là chuyện ngẫu nhiên trong khoảng 0–60 giây. Lần chạy thử trúng lúc thẻ vừa mới cấp, còn pilot trúng lúc thẻ sắp hết hạn. Đáp án của case vì vậy ghi một khoảng cho phép là 0–90 giây.

**Ground truth.** `fault_type=dependency_unavailable`, `root_cause_service=identity`, `root_cause_component=identity`.

**Đường lan (đã đo).**

```text
identity bị pause
  ├─> đăng nhập: gateway ─> identity  ⟶ lỗi sau 5 giây chờ
  └─> (thẻ của gateway còn hạn: các trang khác vẫn chạy)
      … 10–20 giây sau …
      gateway không xin được thẻ mới (gateway-identity-token lỗi)
        ⟶ MỌI route qua gateway lỗi 5xx; request không tới service đích
unpause ⟶ phục hồi
```

Thiết kế còn một nhánh: các worker cũng hỏng dần khi thẻ của chúng hết hạn. Nhánh này **chưa được xác nhận**: ở pilot chỉ `ai-worker` lỗi đúng một lần.

**Tín hiệu nhìn thấy được.**

- Span CLIENT lỗi `gateway-identity-token POST /internal/v1/auth/service-token` ngay trong span gốc của gateway. 889 trên 892 trace lỗi **không có** span của service đích.
- `lms_dependency_error_count_total{dependency_identity="gateway-identity-token"}` tăng.
- Log `dependency.failure` có `span_id` khớp đúng span lỗi (892/892).
- **`identity` im lặng**: bộ đếm CPU của nó đứng yên suốt thời gian pause. Đây là dấu hiệu trực tiếp nhất, và hệ thống có cờ riêng cho nó là `telemetry_silent`.

**Service bị pause mất lô span cuối.** Khi chạy thử, mọi span của `identity` trong khoảng 2 giây trước lúc pause không tới được kho trace, dù log cùng thời điểm đã tới. Cách giải thích hợp lý (chưa kiểm chứng trong tài liệu) là span được gom thành lô rồi mới gửi, và tiến trình bị đóng băng trước khi kịp gửi lô cuối. Hai hệ quả:

- Không dùng "span cuối cùng của `identity`" để đoán lúc lỗi bắt đầu. Mốc này lấy từ nhật ký của bộ gây lỗi.
- RCA phải coi **sự im lặng** của một service là bất thường, thay vì chờ nó phát ra span lỗi.

**Truy vết thủ công: nhiều triệu chứng nhưng manh mối rõ.** Triệu chứng lan ra mọi route, và nơi có nhiều lỗi nhất là `gateway`. Tuy vậy span lỗi `gateway-identity-token` nằm ngay trong trace và chỉ thẳng về `identity`, nên `base-manual-auto` đúng 4/4.

Thiết kế còn dự đoán cách "ai bất thường nhất là thủ phạm" sẽ chỉ nhầm vào `gateway`. Điều này **không xảy ra**, vì hai lý do: `gateway` không nằm trong danh sách ứng viên, và detector tính sự im lặng của `identity` là bất thường. Max anomaly đúng 4/4.

**Giới hạn cần nói khi bảo vệ.** Đáp án của C6 là `identity`, cũng là hạng 1 của xếp hạng hằng. Một danh sách không nhìn dữ liệu cũng đúng 4/4 ở case này, nên đúng ở C6 một mình không chứng minh được gì nhiều.

---

## 3. Ba case Target: C1, C5, C7

**Ý chính:** ba case này được để dành cho lúc còn thời gian, và cuối cùng **không làm**. Quyết định ngày 09/12/2026 là dừng ở phạm vi MVP.

| Case | Nói gọn | Vì sao không vào MVP |
| --- | --- | --- |
| C1 | Đợt thông báo cực lớn (100.000 người nhận) làm `notification-worker` dồn việc, được cho là kéo theo `media-worker` chậm | Chuỗi lan là **giả thuyết**: mỗi worker có hàng đợi riêng, nên chỉ xảy ra khi RabbitMQ hoặc PostgreSQL bị tranh chấp |
| C5 | `identity-postgres` chậm lúc `notification-worker` lấy danh sách người nhận. Thiết kế dự kiến đợt gửi thiếu người; đọc code thì cả đợt thành `FAILED` sau 5 lần thử | Gốc là `identity`, trùng C6 |
| C7 | Đổi khóa ký của `identity` mà không giữ khóa cũ; hết cache thì nhiều service trả 401 | Gốc là `identity`, trùng C6; cơ chế chưa chạy |

---

## 4. Workload: mô phỏng người dùng thật

### 4.1. Vì sao "k6 bắn request đều" chưa đủ

**Ý chính:** người thật không gõ cửa đều đặn như máy đếm nhịp. Nếu tải nền phẳng, AI học sai "thế nào là bình thường" và phép thử không giống đời thật. k6 là công cụ tạo người dùng ảo gửi request ([khái niệm nền](02-basic-concepts.md) mục 7.4).

Góp ý giữa kỳ yêu cầu traffic gần hành vi người dùng thật. Người thật có những điều tải đều không có:

- **Đi theo phiên và mục tiêu:** đăng nhập, xem khóa, học vài bài, làm quiz, thoát. Thao tác sau phụ thuộc thao tác trước.
- **Có lúc nghỉ:** đọc bài vài phút rồi mới bấm tiếp.
- **Phản ứng với lỗi:** thử lại, bỏ khi chờ quá lâu, đăng nhập lại khi bị 401. Các phản ứng này **đổi tải đúng lúc có sự cố**.
- **Đông vắng theo giờ:** detector phải học rằng cao điểm là **bình thường**, không được báo động.

### 4.2. Ba mức gợi ý và lựa chọn của nhóm

| Mức | Giảng viên gợi ý | Nhóm làm? | Dùng cho ai |
| --- | --- | --- | --- |
| 1 | Giả lập **chuỗi request** theo luồng nghiệp vụ | Có | Kiểm nhanh và làm đối thủ khi so độ thực |
| 2 | Mô phỏng hành vi: tính cách → mục tiêu → chọn thao tác → xem phản hồi → cập nhật trạng thái | Có | Giảng viên, admin, job lịch |
| **2+** | (nhóm thêm, ADR-007) **Phát lại phiên thật** từ log công khai | Có | **Học viên**, tức phần lớn tải |
| 3 | AI agent (LLM) đóng vai người dùng | Không | — |

**Vì sao thêm mức 2+.** Ở mức 2, xác suất "sau khi đọc bài thì làm quiz" là con số nhóm tự đặt. Hội đồng có thể hỏi: ai nói người thật làm vậy? Mức 2+ trả lời bằng cách không tự đặt nữa: học viên ảo đi đúng chuỗi thao tác và đúng khoảng nghỉ của một người học thật. Nguồn là log Moodle công khai Unistudium 2022 (1.234 người, 208.109 sự kiện, ghi tới giây, CC BY 4.0, `[L-Unistudium]` https://zenodo.org/records/13763175).

**Vì sao giảng viên và admin vẫn ở mức 2.** Không có log công khai nào cho hai vai này, nên tham số của họ là giả định và được ghi rõ là giả định.

**Vì sao không làm mức 3.** LLM trả lời mỗi lần một khác nên không tái lập được (`[L-LLMNondet]` https://arxiv.org/abs/2408.04667). Nó chậm, khoảng 8 giây mỗi bước (`[L-UXAgent]` https://arxiv.org/abs/2504.09407), nên không tạo được tải cho hàng trăm người. Nó còn lệch người thật: 6,05 so với 15,96 thao tác mỗi phiên (`[L-AgentAB]` https://arxiv.org/abs/2504.09723).

### 4.3. Mức 1: chuỗi request theo luồng

Mỗi kịch bản k6 đi trọn một hành trình trên dữ liệu có sẵn: đăng ký/đăng nhập (W1), soạn khóa học (W2), ghi danh và học (W3), upload media (W4), thông báo hàng loạt (W5), AI soạn bài (W6), dọn media (W7). Ý nghĩa từng luồng ở [hướng dẫn dựng stack và workflow](06-stack-and-workflows-guide.md).

Lệnh chạy là `aiops-platform/load/run-k6.sh level-1` (PR #76). Mức 1 không dùng để chạy thí nghiệm có lỗi. Nó dùng để kiểm nhanh hệ thống còn chạy đúng, và làm "đối thủ đơn giản" khi so độ thực ở cuối mục 4.4.

### 4.4. Mức 2 và mức 2+: người dùng ảo có phiên và phản ứng

**Ý chính:** cả hai mức đều chạy theo **phiên** và đều phản ứng với hệ thống. Khác nhau ở chỗ "bước tiếp theo là gì" lấy từ đâu: mức 2+ lấy từ phiên thật đã ghi, mức 2 lấy từ bảng xác suất tự đặt.

**Mức 2+, học viên: phát lại phiên thật.** Cách biến log thành người dùng ảo:

1. Cắt log của mỗi người thành **phiên**: nghỉ quá 30 phút thì tính là phiên mới. Được 34.248 phiên, phiên giữa danh sách (trung vị) có 3 thao tác.
2. Đổi mỗi sự kiện Moodle thành thao tác của LMS, ví dụ "xem trang bài học" thành "đọc bài". Đổi được 95,2% số dòng.
3. Mỗi run chồng 4 ngày của log lên nhau để đủ đông, rồi nén một ngày 24 giờ còn **48 phút**.
4. Mỗi người dùng ảo nhận một phiên, làm đúng chuỗi thao tác và nghỉ đúng số giây như người thật.

Chỉ **giờ bắt đầu phiên** bị nén. Khoảng nghỉ giữa hai thao tác giữ nguyên, vì nén nó thì người dùng ảo sẽ bấm nhanh gấp 30 lần người thật.

Ban đầu thiết kế định rải giờ bắt đầu phiên bằng công thức ngẫu nhiên (Poisson) theo một đường cong trong ngày. Sau đó đổi sang dùng thẳng giờ thật trong log, vì đã có số thật thì không cần công thức mô phỏng nó ([file 12](12-week-13-15-semi-real-workload.md) mục 3.1).

**Mức 2, giảng viên và admin: máy trạng thái.** Mỗi trạng thái là một thao tác, mỗi mũi tên có một xác suất. Bảng xác suất phụ thuộc **mục tiêu** của phiên. Ví dụ thật, giảng viên có mục tiêu "upload tài liệu" (`I2` trong `staff-assumed-v1.json`):

```text
[Đăng nhập] ─0,5─> [Thư viện media] ─0,8─> [Upload] ─0,6──> [Gắn vào bài] ─0,4─> [Thoát]
            ─0,5─> [Danh sách khóa] ─0,9─>    │  ▲               │
                                              │  └─────0,3───────┘
                                              ├─0,25─> [Upload] thêm tệp nữa
                                              ├─0,10─> [Thư viện media]
                                              └─0,05─> [Thoát]
```

(Các mũi tên phụ bị lược cho gọn.) Giảng viên có 90 phiên mỗi ngày nén, chia theo bốn mục tiêu: soạn bài 0,45, upload 0,30, dùng AI 0,20, xem tổng quan 0,05. Tỉ lệ dùng AI cố ý đặt cao hơn ước đoán để C3 có đủ job trong lúc lỗi bật.

**Tính cách và độ kiên nhẫn.** Mỗi phiên rút một mức kiên nhẫn, là số giây chờ tối đa trước khi thấy "chậm":

| Vai | Kiểu | Kiên nhẫn (trung vị) | Tỉ lệ phiên học viên, ngày thường / sát hạn |
| --- | --- | --- | --- |
| Học viên | Chăm chỉ | 8 s | 0,69 / 0,53 |
| Học viên | Nước rút trước hạn | 6 s, sát hạn 12 s | 0,22 / 0,38 |
| Học viên | Xem lướt rồi bỏ dở | 4 s | 0,09 / 0,09 |
| Giảng viên | — | 10 s | |
| Admin | — | 15 s | |

Tỉ lệ ba kiểu học viên suy từ dữ liệu công khai OULAD. Số giây kiên nhẫn là giả định.

**Thời gian nghỉ giữa thao tác.** Học viên dùng khoảng nghỉ thật của log (trung vị 15 giây, cắt trần 300 giây). Giảng viên và admin rút từ **phân phối log-normal**: đa số lần nghỉ ngắn, thỉnh thoảng có lần rất dài. Trung vị khoảng 7 giây khi chỉ chuyển trang và 43 giây khi soạn nội dung.

**Phản ứng khi hệ thống trả lời.** Áp dụng cho cả hai mức:

| Hệ thống trả | Người dùng ảo làm gì |
| --- | --- |
| Thành công | Đi bước tiếp theo |
| Chậm hơn mức kiên nhẫn | Ghi một lần "chậm"; đủ 2–4 lần tùy kiểu người thì bỏ phiên |
| Chậm hơn **hai lần** mức kiên nhẫn | Bỏ phiên ngay |
| Lỗi tạm thời (mất kết nối, 429, 502, 503, 504) | Thử lại tối đa 2 lần, khoảng chờ tăng dần. Thao tác ghi dữ liệu không tự lặp; người dùng có 50% khả năng tự bấm lại một lần |
| Lỗi 500 | Không thử lại. Một nửa bỏ qua thao tác, một nửa thoát |
| 401 | Xin token mới; không được thì đăng nhập lại; vẫn không được thì phiên kết thúc |
| Đủ 3 thao tác lỗi | Bỏ phiên |

Ví dụ ở C6: `identity` bị đóng băng nên không đăng nhập được, và 295 phiên kết thúc với lý do `auth_failed`. Ở C2 lúc cao điểm: các request 504 thử lại vẫn hỏng, nên 2.054 phiên kết thúc vì đủ 3 lỗi. Đây chính là "tải đổi theo sự cố" mà mục 4.1 nói tới.

**Tái lập và nhật ký.** Mỗi run có một `workload_seed`. Cùng seed thì cùng kế hoạch phiên (ai, lúc nào, làm gì): thử hai lần, kế hoạch trùng 269/269 phiên. Chuỗi thao tác chạy thật trùng 265/269 phiên (98,5%), không phải 100%, vì người dùng ảo còn phản ứng với phản hồi thật; bốn phiên lệch là do thử lại sau lỗi mạng. Mọi request thật đều được ghi nhật ký. Seed của test không dùng lại từ train hay validation.

**Kiểm tra traffic có giống thật không.** Ban đầu định so với "phân phối mục tiêu" do nhóm tự đặt. Sau đó đổi sang so với **hold-out**: 31 ngày cuối của log được cất riêng, không dùng để sinh tải. Đo ba nguồn trên cùng thước:

| Nguồn | Đạt tiêu chí v1 (7 ngưỡng cố định) | Đạt tiêu chí v2 (so với dao động của ngày thật) |
| --- | --- | --- |
| Mức 1 | 0/7 | Không |
| Mức 2 thuần | 1/7 | Không |
| Mức 2+ | 6/7, trượt trung vị thời lượng phiên | Đạt ở 10/10 run train/validation, 21/22 run test |

v2 được thêm vì v1 có một ngưỡng quá chặt: hai nửa của **chính log thật** đã lệch nhau 37% ở đại lượng bị trượt, trong khi v1 chỉ cho lệch 10%. v2 được viết và chốt **trước** khi chạy các run dùng làm bằng chứng, và kết quả v1 vẫn báo kèm. Hai điều phải nói cùng kết quả này:

- "Giống thật" chỉ đúng theo tiêu chí v2 và **chỉ cho học viên**.
- Nó không chứng minh người học trong log Moodle giống người dùng của LMS đồ án. LMS này không có người dùng thật để so.

Cách đo và các giới hạn đầy đủ ở [file 12](12-week-13-15-semi-real-workload.md) mục 5 và 6. Cách trả lời hội đồng ở [`research-defense/02-semi-real-data.md`](research-defense/02-semi-real-data.md).

### 4.5. Các profile workload dùng khi chạy thí nghiệm

**Profile** là một cấu hình tải có phiên bản, đóng băng trước khi chạy. Có hai profile, cả hai đều "khỏe" (tự chúng không gây lỗi):

| Profile | Hình dung | Quy mô một run | Dùng để |
| --- | --- | --- | --- |
| `normal-mixed@v1` | Một ngày học bình thường, trộn mọi luồng | khoảng 1.200 phiên học viên, 4,8 request/giây | Tải nền của phần lớn run |
| `healthy-spike@v1` | Một ngày sát hạn nộp bài | khoảng 4.200 phiên học viên, 17,8 request/giây | Đo báo động giả lúc đông, và đặt lỗi trùng cao điểm |

Ở đợt thi thật, mỗi case có 3 run trên `normal-mixed` và 1 run đặt lỗi trùng cao điểm của `healthy-spike`. Sáu run khỏe chia đều hai profile.

**Làm sao biết hai profile chưa làm hệ thống quá tải.** Nhóm tăng tải dần để tìm điểm gãy. Tới 5,6 phiên mỗi giây hệ thống vẫn chưa gãy, và máy tạo tải hết RAM trước. Vì vậy 5,6 là cận dưới của điểm gãy thật. Đỉnh của hai profile là 1,18 và 4,3 phiên mỗi giây, đều dưới mức đó.

Ban đầu protocol đề xuất thêm ba profile khỏe đối chứng (batch thông báo lớn, upload cao điểm, job AI khỏe), để detector không học "đông việc = bất thường". Sau đó **không thêm**: batch thông báo lớn chỉ phục vụ C1, còn `normal-mixed` đã có sẵn 16–31 lượt upload và 7–11 lời gọi LLM trong cửa sổ đối chứng mà bộ đo không báo nhầm.

### 4.6. Những gì về workload đã chốt, và chỗ nào vẫn là giả định

Ngày 17/11 mọi tham số còn để ngỏ. Nay tất cả đã chốt trong `workload-design-v1` và các file `params/*.json`. Điều cần nhớ khi bảo vệ là **độ tin của từng nhóm số khác nhau**:

| Nhóm tham số | Lấy từ đâu |
| --- | --- |
| Chuỗi thao tác, khoảng nghỉ, giờ bắt đầu phiên của học viên | **Log thật** |
| Tỉ lệ ba kiểu học viên | Suy từ dữ liệu công khai OULAD |
| Mức kiên nhẫn, số lần thử lại, ngưỡng bỏ phiên | **Giả định**, dựa vào các mốc 1 s và 10 s của Nielsen |
| Mọi hành vi của giảng viên, admin | **Giả định** |
| Mức tải | Đo điểm gãy rồi chọn thấp hơn |

---

## 5. Ghép workload và case để thử AI

**Ý chính:** mỗi run có lỗi = tải nền giống thật + một case bật/tắt có đáp án. Trên cùng run đó, engine và mọi baseline cùng chẩn đoán từ **cùng một incident**, rồi so kết quả.

```text
reset + seed ──> workload (seed cố định) ──> bật fault ──> tắt fault ──> xuất telemetry + ground truth
                                                                              │
                                    ┌─────────────────────────────────────────┴──────────────┐
                                    ▼                                                        ▼
                              RCA engine                              7 baseline (gồm base-manual-auto)
                                    └──────────────> so trên cùng run <──────────────────────┘
```

Thiết kế đặt bốn thước đo cho câu hỏi "AI có hỗ trợ được gì" (RQ6). Bảng dưới ghi điều đo được ở đợt thi thật:

| Thước đo | Đo gì | Kết quả |
| --- | --- | --- |
| Độ chính xác | Thủ phạm có ở hạng 1 không | Engine 16/16, `base-manual-auto` 16/16; không có run nào hai bên khác nhau |
| Thời gian | Máy mất bao lâu từ khi có incident tới khi ra kết luận | Trung vị 1,20 s và 0,34 s; hai số có phạm vi đo khác nhau, và không phải thời gian của người |
| Số artifact phải mở | Bao nhiêu trace, panel, truy vấn log | `base-manual-auto` mở 3–5; engine trả sẵn 2–5 bằng chứng |
| Độ bền khi thiếu dữ liệu | Kết quả khi bỏ bớt trace, metric, log | Không đủ bằng chứng để kết luận khác biệt |

**So kỳ vọng với thực tế theo case.** Trước khi chạy, nhóm kỳ vọng C2 dễ cho cả hai bên, C6 qua được, còn C3 và C4 là nơi engine có cơ hội hơn quy trình thủ công. Kết quả là `base-manual-auto` đúng ở cả bốn case, kể cả C3 và C4. Với C4, lý do khó đã mất khi chuỗi "tệp biến mất" không xảy ra. Với C3, bảng chủ sở hữu dùng chung đã giúp cả hai bên.

Vì vậy dữ liệu này **không cho phép nói engine hơn quy trình thủ công**. Chỗ engine khác các phương pháp còn lại nằm ở C3 (so với baseline điểm bất thường) và ở C3, C4, C6 (so với SimpleRCA và BARO). Cách trình bày trước hội đồng ở [thiết kế AI/RCA](08-ai-rca-design.md) mục 7.

---

## 6. Lịch tuần 13–15 và mốc M3

**Ý chính:** ba tuần này của plan biến thiết kế thành thứ chạy được. Kế hoạch chia việc cho hai người; thực tế Bách làm toàn bộ theo ngoại lệ một người.

| Tuần (plan) | Kế hoạch bàn giao | Thực tế (2026) |
| --- | --- | --- |
| 13 | Thiết kế workload v1, k6 mức 1, công cụ xuất telemetry, LLM stub và proxy | Xong 17/11, PR #75–#78, #80, #81 |
| 14 | k6 mức 2, hai profile khỏe, fault manifest 4 case, schema đáp án, feature v0 | Xong 18–19/11, PR #82–#91. Học viên đổi sang mức 2+ theo ADR-007 |
| 15 | Runner một lệnh, pilot 4 case, dataset, feature v1 chống lộ đề | Xong 19–25/11, PR #92–#101, #108. Thêm tiêu chí độ thực v2 |

**Gate M3** hỏi: workload đã có chưa, 4 case có tái lập được không, đáp án có tin được không. Plan yêu cầu hai thành viên đổi case cho nhau để kiểm chéo. Thay vào đó, các case được chạy lại từ môi trường sạch và đáp án được đối chiếu bằng một script viết độc lập. Gate đạt ngày 23/11/2026 (PR #96, [file 13](13-week-14-15-faults-runner-pilot-dataset.md) mục 9). Khi bảo vệ cần nói rõ đây là ngoại lệ một người, không phải kiểm chéo hai người.

Plan có sẵn phương án cắt bớt nếu trễ (gộp tuần 13–14, bỏ C3). Không phương án nào phải dùng.

---

## Tóm tắt

- Case = fault + chuỗi nhân quả + đáp án. Bốn case C2, C3, C4, C6 đã chạy thật, mỗi case 1 run validation và 4 run test. C1, C5, C7 không làm.
- Bốn đáp án ở bốn service khác nhau, nhưng một danh sách cố định vẫn đạt Top-3 75%. Vì vậy nhìn Top-1 và MRR.
- **C2:** database của `course` chậm thêm 200 ms. Ngày thường chỉ chậm; trùng cao điểm thì cạn kết nối và 75–81% request lỗi 504.
- **C3:** LLM chậm 30–35 giây, job vẫn hoàn tất. Mọi triệu chứng ở `ai-worker` nhưng đáp án là `ai`; đây là case làm bốn baseline điểm bất thường trượt cả 4 run.
- **C4:** upload và thumbnail chậm. Chuỗi "tệp biến mất" trong thiết kế không xảy ra và đã bị bỏ.
- **C6:** `identity` bị đóng băng. Đăng nhập lỗi ngay, mọi trang lỗi sau 10–20 giây vì thẻ của gateway hết hạn. Xếp hạng hằng cũng đúng ở case này.
- **Workload:** học viên phát lại phiên thật từ log Moodle (mức 2+); giảng viên và admin theo máy trạng thái với tham số giả định (mức 2). Người dùng ảo biết chờ, thử lại, đăng nhập lại và bỏ đi.
- Traffic học viên đạt tiêu chí độ thực v2, không đạt v1. Kết luận chỉ cho học viên.
- `base-manual-auto` đúng ở cả 16 run test, kể cả C3 và C4, trái với kỳ vọng lúc thiết kế.

## Câu hỏi tự kiểm tra

1. Vì sao C2 phải viết lại, và cơ chế mới là gì?
   <details><summary>Đáp án</summary>Bản cũ nói xuất CSV giữ kết nối database lâu, nhưng code đọc từng khối 500 dòng để không giữ truy vấn dài, nên cơ chế đó không thể xảy ra. Cơ chế mới là proxy chèn trễ 200 ± 20 ms giữa `course` và `course-postgres`.</details>

2. Vì sao gọi C2 là "case đối chứng dễ", và có hại gì không?
   <details><summary>Đáp án</summary>Span chậm `course-postgres` nằm ngay trong trace của `course`, nên baseline thủ công được kỳ vọng tìm đúng. Không hại: nó làm phép so sánh trung thực, vì bộ đề có cả chỗ đối thủ được kỳ vọng làm đúng. Ở đợt thi thật mọi phương pháp đều đúng 4/4.</details>

3. Ở C3, vì sao bốn baseline dựa trên điểm bất thường trượt, còn `base-manual-auto` thì không?
   <details><summary>Đáp án</summary>Triệu chứng nằm hết ở `ai-worker` (tiến trình gọi LLM), còn đáp án là `ai` (chủ sở hữu kết nối LLM). Baseline chọn "ai bất thường nhất" nên ra `ai-worker`. `base-manual-auto` tra bảng chủ sở hữu, thấy `ai-llm-provider` thuộc `ai`, nên ra đúng. Engine cũng dùng bảng này.</details>

4. Vì sao thiết kế nói C4 khó truy vết nhất, mà thực tế `base-manual-auto` đúng 4/4?
   <details><summary>Đáp án</summary>Dự đoán dựa trên chuỗi "tệp biến mất nhiều phút sau, khi MinIO đã khỏe lại". Chuỗi đó không xảy ra: trễ 300 ms không làm hỏng upload, media chỉ bị coi là bỏ dở sau 30 phút, và job dọn chạy trước khi lỗi bật. Còn lại chỉ là upload chậm, với span `media-minio` chậm nằm ngay trong trace.</details>

5. Vì sao ở C6 các trang khác vẫn chạy được một lúc sau khi `identity` bị pause, và vì sao con số lúc thì 10–20 giây, lúc thì 70–74 giây?
   <details><summary>Đáp án</summary>Gateway còn service token chưa hết hạn và được phép dùng tiếp khi xin mới thất bại. Hết hạn thì mọi route lỗi. Khoảng chờ phụ thuộc lúc pause thì token còn lại bao nhiêu giây, nên mỗi lần chạy một khác. Pilot đo 10–20 giây; 70–74 giây là số của lần chạy thử nhanh.</details>

6. `docker pause` ảnh hưởng gì tới telemetry của C6?
   <details><summary>Đáp án</summary>Span của `identity` trong khoảng 2 giây trước pause không tới kho trace, rồi `identity` im lặng hoàn toàn. Vì vậy mốc bắt đầu lỗi lấy từ nhật ký bộ gây lỗi, và detector phải coi im lặng là bất thường (`telemetry_silent`).</details>

7. Vì sao nhóm không làm mức 3 (AI agent đóng vai người dùng)?
   <details><summary>Đáp án</summary>Không tái lập được (cùng đầu vào LLM có thể hành xử khác), quá chậm để tạo tải cho hàng trăm người, và số thao tác mỗi phiên lệch xa người thật.</details>

8. Kể các cách người dùng ảo phản ứng với hệ thống.
   <details><summary>Đáp án</summary>Thành công thì đi tiếp. Lỗi tạm thời (429, 502, 503, 504, mất kết nối) thì thử lại tối đa 2 lần, giãn cách tăng dần. Lỗi 500 thì bỏ qua thao tác hoặc thoát. Chậm nhiều lần, hoặc chậm quá hai lần mức kiên nhẫn, thì bỏ phiên. 401 thì xin token mới rồi đăng nhập lại. Đủ 3 thao tác lỗi thì bỏ phiên.</details>

9. Làm sao biết traffic sinh ra "giống thật"?
   <details><summary>Đáp án</summary>So với 31 ngày log cất riêng (hold-out), về số thao tác, thời lượng, khoảng nghỉ và tỉ lệ loại thao tác. Học viên bán thực đạt tiêu chí v2 ở 10/10 run train/validation và 21/22 run test, trong khi mức 1 và mức 2 thuần không đạt. Không run nào đạt tiêu chí v1. Kết luận chỉ cho học viên và không chứng minh log Moodle giống người dùng của LMS này.</details>

10. Hội đồng hỏi: "Bốn case này do các bạn tự chọn, có phải chọn case dễ cho AI không?"
    <details><summary>Đáp án</summary>Tiêu chí chọn được ghi trước khi có engine: bốn nguyên nhân gốc ở bốn service khác nhau và tín hiệu đã sẵn (ADR-006). C2 được đưa vào có chủ ý làm case dễ cho đối thủ. Kết quả cũng không nghiêng một phía: quy trình thủ công tự động đúng cả 16 run. Giới hạn phải nhận là chỉ có bốn case, và engine được phát triển trên chính bốn dạng lỗi này, nên không suy rộng sang loại lỗi khác được.</details>
