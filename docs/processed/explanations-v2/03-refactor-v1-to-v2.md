# Đợt tái cấu trúc: từ testbed v1 sang testbed v2

> **File này giải thích gì:** vì sao hệ thống thử nghiệm (testbed) phải làm lại sau báo cáo giữa kỳ, Đức đã đổi gì, và Bách thu gọn phạm vi ra sao bằng ADR-006. File cũng có bảng đối chiếu tên cũ với tên mới, phần thiết kế AI nào còn giữ được, và trạng thái cổng nghiệm thu **Gate R**. Viết cho người chưa theo sát đợt refactor.
>
> **Nguồn gốc (canonical):**
>
> - Quyết định: [`../adr/adr-001-restructure-lms-testbed-v1.md`](../adr/adr-001-restructure-lms-testbed-v1.md) → [`../adr/adr-006-trim-project-scope-v1.md`](../adr/adr-006-trim-project-scope-v1.md); về sau thêm [`../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md`](../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md)
> - Kế hoạch: [`../plan/plan-v0.4-24-weeks.md`](../plan/plan-v0.4-24-weeks.md) (hiện hành; giai đoạn 4 và Gate R giữ nguyên từ v0.3, mục 9 nén lịch), [`../plan/plan-v0.3-24-weeks.md`](../plan/plan-v0.3-24-weeks.md) (mục 0, 4; lịch sử), [`../plan/plan-v0.2-24-weeks.md`](../plan/plan-v0.2-24-weeks.md) (lịch sử)
> - Bảng task: [`../plan/refactor/refactor-board-v1.md`](../plan/refactor/refactor-board-v1.md)
> - Testbed v1 (lịch sử): [`../architecture/backend_microservice_testbed_blueprint.md`](../architecture/backend_microservice_testbed_blueprint.md), [`../architecture/data-ownership-and-fault-matrix-v1.md`](../architecture/data-ownership-and-fault-matrix-v1.md), các file tuần cũ [`../weekly-explanations/week-06_2026-09-06_to_2026-09-12.md`](../weekly-explanations/week-06_2026-09-06_to_2026-09-12.md) → [`week-09`](../weekly-explanations/week-09_2026-09-27_to_2026-10-03.md)
> - Testbed v2: [`../architecture/service-catalogue-and-topology-v2.md`](../architecture/service-catalogue-and-topology-v2.md) (mục 12), [`../architecture/data-ownership-and-fault-matrix-v2.md`](../architecture/data-ownership-and-fault-matrix-v2.md) (mục 7)
> - Thiết kế AI: [`../architecture/analysis-anomaly-rca-blueprint.md`](../architecture/analysis-anomaly-rca-blueprint.md) (v0, lịch sử), [`../architecture/analysis-anomaly-rca-blueprint-v1.md`](../architecture/analysis-anomaly-rca-blueprint-v1.md) (mục 12, 27, 30)
> - Bằng chứng Gate R: mô tả PR #73 trên GitHub (merge 17/11/2026), commit `f6372ff` và `047050f`
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng; khi tài liệu gốc mâu thuẫn nhau thì ADR-007, ADR-006 và plan-v0.4 được ưu tiên.
>
> **Trạng thái:** soát lại 28/12/2026. Đợt refactor đóng ngày 17/11/2026, nên số đo của đợt đó (regression, Postman, số cặp dependency) là số tới ngày này. Trạng thái Gate R và phần việc tiếp theo cập nhật tới 09/12/2026.

**ADR** (architecture decision record) là văn bản ngắn ghi một quyết định kiến trúc: bối cảnh, chọn gì, vì sao, đã loại phương án nào. **Canonical** nghĩa là bản gốc được coi là đúng.

Khái niệm nền (service, worker, gateway, queue, outbox/inbox, token, JWKS, service token, MinIO, Mailpit, telemetry) đã giải thích ở [khái niệm nền](02-basic-concepts.md). File này chỉ nhắc ngắn.

---

## 0. Đọc nhanh trong một phút

**Ý chính:** testbed v1 chạy được nhưng "quá dễ đoán bệnh". Lỗi ở đâu thì triệu chứng hiện ngay ở đó, nên không chứng minh được AI giúp gì hơn người đọc trace. Đức dựng lại thành testbed v2 có chuỗi việc bất đồng bộ dài, dependency dùng chung và lỗi lộ ra muộn. Sau đó Bách cắt bớt phạm vi (ADR-006) để kịp làm phần AI.

Hình dung như **dựng đề thi cho thám tử**. Ở v1, mọi "vụ án" đều có hung thủ đứng ngay hiện trường: thám tử nào cũng bắt được. Muốn biết thám tử AI giỏi hơn người, phải có vụ án mà hung thủ ở phòng khác, gây án qua đường ống chung, và nạn nhân mấy phút sau mới ngã.

```text
Tuần 1–10   (02/08 → 10/10/2026)  Testbed v1 + observability. Báo cáo giữa kỳ sau tuần 10.
Tuần 13–14  (27/10 → 09/11/2026)  Đức refactor một mình: ADR-001 → ADR-005, task R-01 → R-13,
                                   PR #70, PR #71. Ngày 03/11 thêm R-18 (PR #72, sau bị hủy).
Tuần 16     (17/11/2026)           Bách: ADR-006 thu gọn phạm vi, hủy R-18, sửa 2 lỗi telemetry (PR #73);
                                   sửa chỗ tài liệu lệch code (PR #74).
                                   Cùng ngày bắt đầu phần AI/RCA, ADR-007 + plan v0.4.
17/11 → 09/12/2026                 Bách làm xong phần việc tuần 13–22 của plan trên testbed v2 đã đóng băng.
```

Lưu ý ký hiệu: bảng refactor viết "W13–W14" nghĩa là **tuần** 13–14. Còn W1–W7 trong testbed là **workflow** (luồng nghiệp vụ). Hai thứ khác nhau.

---

## 1. Testbed v1 trước refactor

**Ý chính:** trước refactor có 6 service nghiệp vụ + 1 gateway, một PostgreSQL, Redis, RabbitMQ với đúng một sự kiện, và một kho lưu file giả (Storage Mock). Năm kịch bản lỗi F1–F5.

### 1.1. Các thành phần (trước refactor)

```text
Gateway
├── Auth ──────────> PostgreSQL: auth_db
├── Course ──> Redis
│          └─> PostgreSQL: course_db
├── Enrollment ──> Course
│              └─> PostgreSQL: enrollment_db
├── Submission ──> Course
│              ├─> Enrollment
│              ├─> Storage Mock
│              └─> PostgreSQL: submission_db
└── Grading ──> Submission
            ├─> PostgreSQL: grading_db
            └─> RabbitMQ ──(grade.completed)──> Notification
```

- 6 service nghiệp vụ + `gateway` + Storage Mock = **8 runtime**; **5 logical DB**; Redis làm cache cho `course`.
- Storage Mock là container riêng giả làm kho file, lưu trong bộ nhớ, chỉnh được độ trễ/lỗi.
- **Một chuỗi bất đồng bộ duy nhất:** `grading` phát `grade.completed`, `notification` nhận rồi chỉ ghi log.
- Gateway tự kiểm JWT tại chỗ; thiết kế v1 ghi rõ `auth` **không** phải dependency dùng chung của mọi API sau đăng nhập. Điều này sẽ đổi hẳn ở v2.
- Code: SQL viết tay bằng `pg`, bảng tạo bằng `CREATE TABLE IF NOT EXISTS`, mỗi service dồn logic vào một lớp (ADR-001).

Năm workflow v1 (trước refactor): W1 đăng nhập, W2 xem khóa học, W3 ghi danh, W4 nộp bài (qua Storage Mock), W5 chấm điểm và thông báo (qua RabbitMQ).

### 1.2. Năm kịch bản lỗi F1–F5 (trước refactor)

| Fault | Gây lỗi gì | Service gốc | Lỗi lan thế nào |
| --- | --- | --- | --- |
| F1 | Redis của Course chậm | `course` | Redis → `course` → `gateway` |
| F2 | Storage Mock chậm | `submission` | storage → `submission` → `gateway` |
| F3 | Submission tự trả lỗi | `submission` | `submission` → `gateway` |
| F4 | Consumer của Notification chậm, hàng đợi dồn | `notification` | `grading` → RabbitMQ → `notification` |
| F5 | Submission bị ép CPU | `submission` | `submission` → `gateway` |

Nguồn: [`data-ownership-and-fault-matrix-v1`](../architecture/data-ownership-and-fault-matrix-v1.md) mục 6. Cách giải thích chi tiết từng service v1 nằm ở các file tuần 6–9 trong [`../weekly-explanations/`](../weekly-explanations/).

---

## 2. Vì sao v1 chưa đủ

**Ý chính:** giảng viên đòi hai điều mà v1 không đáp ứng được. Rà lại v1 thì thấy ba thiếu sót làm mọi lỗi đều dễ đoán.

### 2.1. Hai yêu cầu sau báo cáo giữa kỳ (plan v0.3, mục 0)

1. **Chứng minh dùng ML/AI giúp chẩn đoán nhanh hơn hoặc hiệu quả hơn truy vết thủ công**, vì người đọc trace thủ công vẫn có thể tìm ra nguyên nhân.
2. **Traffic giả lập phải giống người dùng thật**, không chỉ k6 bắn request. Ba mức gợi ý: mức 1 chuỗi request, mức 2 mô phỏng hành vi, mức 3 AI agent đóng vai người dùng. Chi tiết ở [case và workload](09-cases-and-workload.md).

### 2.2. Ba thiếu sót của v1

| Thiếu sót | Hệ quả cho bài toán tìm nguyên nhân |
| --- | --- |
| Chỉ một chuỗi bất đồng bộ (`grade.completed`) | Gần như mọi lỗi nằm trên đường đi của chính request bị lỗi |
| Storage là mock | Không có hành vi thật của kho file (copy, xóa, thumbnail) để lỗi lan đi |
| Không có dependency dùng chung | Một nguyên nhân không thể tạo nhiều triệu chứng ở nhiều nơi cùng lúc |

Ví dụ F2: Storage chậm thì trace của request nộp bài có ngay một chặng `submission → storage` dài bất thường. Người mở trace thấy liền. AI có đúng cũng không chứng minh được gì thêm.

### 2.3. Tiêu chí thiết kế testbed v2 (plan v0.3, giai đoạn 4)

1. Có chuỗi bất đồng bộ nhiều bước (HTTP → command → worker → HTTP), để nguyên nhân và triệu chứng ở hai service khác nhau.
2. Có dependency dùng chung (xác thực, database, broker), để một nguyên nhân gây nhiều triệu chứng.
3. Có cơ chế làm lỗi lộ ra muộn (cache token, lease, quét định kỳ), để triệu chứng cách nguyên nhân về thời gian.
4. Telemetry phủ mọi cạnh; trace nối được qua RabbitMQ.
5. Không thêm tính năng nào không tạo ra ít nhất một điều kiện trên.

---

## 3. Những gì Đức đã làm

**Ý chính:** Đức ra năm quyết định kiến trúc (ADR-001 → ADR-005) và hoàn thành 17 task trên bảng refactor: R-01 → R-13, R-04b, R-05b, R-16, R-17. Task thứ 18 làm dở (R-18) sau này bị hủy. Theo bảng refactor, Đức làm một mình cả code lẫn tài liệu, không cần Bách review.

### 3.1. Năm quyết định, kể bằng lời đời thường

| ADR | Ngày | Nói gọn | Hiện còn hiệu lực? |
| --- | --- | --- | --- |
| [ADR-001](../adr/adr-001-restructure-lms-testbed-v1.md) | 27/10 | Đập đi xây lại bằng bộ service mới | Có (quyết định 1 và 5 đã được ADR-005 sửa) |
| [ADR-002](../adr/adr-002-ai-primary-root-cause-analysis-v1.md) | 27/10 | AI là bên truy vết chính, tự kết luận | Một phần: quyết định 1, 2, 3 bị ADR-006 thay |
| [ADR-003](../adr/adr-003-remove-admin-service-v1.md) | 27/10 | Bỏ service `admin` | Có |
| [ADR-004](../adr/adr-004-service-access-token-and-api-surfaces-v1.md) | 28/10 | Thẻ ra vào giữa các service, tách hai mặt API | Có (tên service phát token đổi thành `identity`) |
| [ADR-005](../adr/adr-005-merge-auth-student-into-identity-v1.md) | 30/10 | Gộp `auth` + `student` thành `identity` | Có |

**ADR-001 — xây lại.** Bỏ `enrollment`, `submission`, `grading`, Storage Mock, Redis. Ghi danh, tiến độ, làm quiz vào `course`; file lưu ở MinIO thật qua `media`; thêm `notification` gửi email thật, `scheduler` chạy job theo lịch, `ai` làm cổng gọi LLM. Prisma + PostgreSQL 17, mỗi service một database; việc bất đồng bộ là command qua RabbitMQ có outbox/inbox; observability tách sang `aiops-platform/`.

**ADR-002 — AI làm thám tử chính.** Hệ thống AI (gọi là **RCA engine**, khác service `ai` của LMS) tự phát hiện, tự xếp hạng và **tự kết luận không cần người**; thêm MCP/agent, đối chứng thủ công, thử nghiệm người thật và danh mục "case phức tạp". Phần lớn ý này về sau bị ADR-006 hạ xuống (mục 4).

**ADR-003 — bỏ `admin`.** Service này không có database, không có nghiệp vụ. Admin giờ chỉ là tài khoản có role `admin`.

**ADR-004 — thẻ ra vào và hai cửa.** Trước đó các service tin nhau vì "cùng mạng nội bộ". ADR-004 đổi thành:

- Hai mặt API: `/api/v1` (công khai, chỉ gateway gọi) và `/internal/v1` (giữa các service, không bao giờ đi qua gateway).
- Service muốn gọi service khác phải xin **service token** (thẻ nhân viên) từ service xác thực. Token ký bằng EdDSA, ai cũng kiểm được chữ ký bằng khóa công khai lấy từ JWKS.
- **Mọi request vào service đều cần service token, kể cả route công khai** (phương án "P1").
- Token sống 10 phút, được làm mới chủ động khi qua nửa đời. Nếu lấy token mới bị lỗi thì tạm dùng token cũ còn hạn ("stale-while-error").

Vì sao quan trọng cho RCA: dịch vụ xác thực trở thành **dependency dùng chung của mọi service**, và lỗi của nó lộ ra **muộn** (đợi token cũ hết hạn). Đây chính là nguồn của case C6 và C7. Thiết kế v1 cố ý tránh điều này; v2 cố ý tạo ra nó.

**ADR-005 — gộp `auth` + `student` thành `identity`.** Hai service gần như trùng dữ liệu; tách đôi buộc đăng ký ghi vào hai database và dễ lệch. Gộp lại thì đăng ký chỉ còn một transaction. Hệ quả:

- 12 → 11 runtime, 7 → 6 logical DB, candidate set của RCA 11 → 10.
- Mất chuỗi `gateway → auth → student` trong luồng đăng ký.
- Ba case C5, C6, C7 cùng có nguyên nhân gốc là `identity`. Một bảng xếp hạng cố định (luôn đặt `identity` đầu) đã đúng Top-3 ở 5/7 case, khoảng 71%.

### 3.2. Task R-01 → R-17, gom theo nhóm

| Nhóm | Task | Làm gì | PR |
| --- | --- | --- | --- |
| Nền móng | R-01 | ADR, bộ tài liệu kiến trúc v2, chốt `service.name` | #51 |
| | R-02 | Tách observability sang `aiops-platform/observability/`, network `aiops-net` | #52 |
| | R-03 | `packages/common`, khung service mẫu, luật ranh giới ESLint, Compose v2 (PostgreSQL, RabbitMQ, MinIO, Mailpit), Prisma | #53 |
| Cửa vào và danh tính | R-04 | `auth` (3 role, 3 cửa đăng nhập), `student`, `gateway` | #53, #54, #57, #58 |
| | R-04b | DTO dùng chung, khung phản hồi thống nhất, phân trang | #55 |
| | R-05b | Hai mặt API, user token và service token (ADR-004) | #61 |
| Service nghiệp vụ | R-05 | `course` v2: khóa học, bài học, quiz, ghi danh, tiến độ, làm bài, export CSV | #61 |
| | R-06 | `media` + `media-worker`: upload thẳng MinIO, thumbnail, usage | #62 |
| | R-07 | `notification` + worker: gửi đơn, gửi hàng loạt, email thật, hộp thư | #63 |
| | R-08 | `ai` + worker và luồng AI trong `course` | #65 |
| | R-09 | `scheduler` + worker: job dọn media không dùng | #64 |
| Dữ liệu và kiểm chứng | R-10 | Seeder dữ liệu lớn | #66 |
| | R-11 | Regression 7 luồng, Postman v2, viết lại CI | #67 |
| | R-12 | Viết lại 5 smoke observability, viết lại tài liệu, danh mục case C1–C7 | #68 |
| | R-13 | Gộp `identity` (ADR-005) | #69 |
| Bổ sung sau cùng | R-16 | `media` tự nhận diện loại file, thêm avatar (mục 3.3) | #71 |
| | R-17 | Tách chi tiết khóa học khỏi danh sách bài học (mục 3.3) | #70 |

Vài con số thật trên bảng (**regression** là bộ test chạy lại các luồng cũ để chắc không có gì hỏng; **Postman** là bộ request mẫu gọi thẳng vào API):

- R-10 nạp 5.057.612 dòng trong 156,1 giây (profile `large`).
- R-11: regression 46/46; Postman 90 request, 223 phép kiểm.
- R-12: 9/9 luồng trace đủ service; sửa lỗi trace bị đứt khi đi qua RabbitMQ.
- R-13 đo lại sau khi gộp `identity`: 38 cặp (service, dependency), 24 queue, C6 bắt đầu lộ lỗi sau 70–74 giây (số của lần chạy thử nhanh này; pilot tuần 15 đo được 10–20 giây).

Cần biết khi đọc bảng:

- Nhiều task R-03 → R-10 ghi "bỏ qua CI theo chỉ thị của Đức", tức chỉ có bằng chứng chạy ở máy. Từ R-11 mới kiểm bằng CI GitHub (**CI** là hệ thống tự chạy test mỗi khi có thay đổi).
- PR của R-05 và R-05b, cùng hai dòng R-16, R-17, được bổ sung vào bảng ngày 17/11/2026 theo lịch sử Git. Bảng không có R-14 và R-15.

### 3.3. Hai PR bổ sung (R-16, R-17)

- **PR #70 (30/10):** tách chi tiết khóa học khỏi danh sách bài học. `GET /courses/{id}` chỉ trả thông tin khóa học kèm trạng thái ghi danh; thêm `GET /courses/{id}/lessons` (học viên phải đã ghi danh).
- **PR #71 (30/10):** `media` tự nhận diện loại file (MIME) bằng cách đọc 64 KiB đầu, không tin loại file client khai báo; thêm avatar cho mọi role và trường `avatar_url`.

ADR-006 giữ cả hai vì đã xong, có test, gỡ ra tốn công hơn giữ, dù chúng ít giá trị cho RCA.

### 3.4. R-18: URL ký cho media, đã hủy

R-18 muốn ảnh riêng tư chỉ xem được qua link có chữ ký và hạn dùng, như vé xem phim có giờ. Phần đầu (commit `a1ea944`, PR #72, 03/11) mới làm phía `media`. `course` và `notification` chưa biết dựng link có chữ ký, nên **ảnh trong bài học, quiz và thông báo trả `404`**.

ADR-006 hủy R-18 và gỡ phần đã làm, vì hai lý do: đây là tính năng bảo mật, không tạo đường lan lỗi nào cho RCA; và nó đang làm hỏng chức năng có sẵn. `media` quay về cách cũ: ai biết mã UUID của file thì đọc được, trình duyệt được giữ bản sao 5 phút.

---

## 4. Bách thu gọn phạm vi bằng ADR-006

**Ý chính:** đến tuần 16, LMS đã dựng xong nhưng phần AI/RCA chưa có dòng code nào, trong khi phạm vi vẫn phình thêm. ADR-006 cắt bớt như người cắt hành lý trước chuyến đi: giữ cái cần để tới đích, bỏ cái "có thì hay". Từ đây công việc chia ba mức: **MVP** (bắt buộc phải có), **Target** (làm nếu còn thời gian), **Stretch** (mở rộng, không hứa).

### 4.1. Bối cảnh (ADR-006, mục "Bối cảnh")

**Tiến độ.** Lúc đó chưa có công cụ gây lỗi, chưa có workload, chưa có dataset, chưa có RCA engine. Theo plan v0.2, tuần 16 lẽ ra đã có đồ thị phụ thuộc và RCA baseline. Mô tả PR #73 ước tính phần AI/RCA trễ khoảng 6 tuần.

**Phạm vi phình ở cả hai phía.** LMS thêm tính năng không tạo đường lan lỗi (R-18). Tài liệu v2 thì đưa vào MVP cả MCP/agent (để AI ngoài gọi vào hệ thống), ranker học có giám sát, thử nghiệm người thật và bảy case, trong khi mới chỉ C6 đã chạy thật.

**Ba điểm lệch trong thiết kế:**

1. Đề tài đăng ký là "**hỗ trợ** phân tích nguyên nhân", còn ADR-002 đổi thành "AI tự kết luận".
2. ADR-002 nói "phần chính là huấn luyện mô hình". Nhưng phương pháp thật là detector không giám sát ([`02`](02-basic-concepts.md) mục 8.3) và một công thức cộng điểm, còn quy trình đánh giá lại cấm huấn luyện bằng run có lỗi.
3. `base-manual-auto` là chương trình đóng vai kỹ sư truy vết thủ công, dùng làm đối thủ so sánh. Bản cũ cấm nó nhìn ra ngoài đường đi của request, đúng chỗ mà các case khai thác. So với đối thủ bị bịt mắt thì thắng cũng không có nghĩa gì, hội đồng dễ bác.

### 4.2. Các quyết định và lý do

**Đóng băng LMS.** Không thêm nghiệp vụ mới. LMS chỉ nhận thay đổi phục vụ telemetry, gây lỗi hoặc workload, để dồn sức cho phần AI đang trễ. R-18 bị hủy. Những phần đã xong mà ít giá trị cho RCA (ba cửa đăng nhập, quản lý provider/model của `ai`, avatar, tách chi tiết khóa học, seeder, export CSV) thì giữ lại, vì gỡ ra tốn công và rủi ro hơn giữ.

**Vai trò của RCA engine: hỗ trợ người vận hành.** Engine tự phát hiện incident và tự xếp hạng nghi phạm kèm bằng chứng; người vận hành là người quyết định. Bỏ câu "kết luận không cần người" để khớp tên đề tài. Phần học máy cũng được gọi đúng tên: detector không giám sát học trên run khỏe. Công thức cộng điểm có trọng số cố định ("Hướng 1") nằm trong MVP. Bộ xếp hạng học từ dữ liệu ("Hướng 2") xuống Stretch, vì có quá ít run lỗi để học.

**Đối chứng với truy vết thủ công (câu hỏi nghiên cứu RQ6).** Giá trị của engine được đo bằng **chi phí và độ ổn định**: độ chính xác Top-K, thời gian tới kết luận đúng, số thứ phải mở ra xem, kết quả khi có nhiều triệu chứng và nhiễu. Không dựa vào lập luận "người không tìm ra". Đối thủ cũng được làm công bằng: `base-manual-auto` mô phỏng kỹ sư thật, lấy trace lỗi hoặc chậm nhất, đi theo chặng gọi lỗi hoặc chậm sâu nhất, và được đi qua cả cạnh bất đồng bộ lẫn cạnh xác thực.

**Bộ case.**

| Quyết định | Lý do |
| --- | --- |
| MVP gồm **C2, C3, C4, C6**; C1, C5, C7 xuống Target | Bốn nguyên nhân gốc ở bốn service khác nhau; C5, C7 cùng gốc `identity` với C6 |
| Viết lại C2: chèn trễ trên kết nối `course` → `course-postgres` | Cơ chế cũ "export CSV giữ kết nối" không khớp code |
| `R = 5` lần lặp mỗi case: 1 validation + 4 test, tổng 20 run lỗi | Ít case nhưng nhiều lần lặp để thấy độ dao động |

**Ngoài phạm vi hoặc hạ mức.** MCP server và agent LLM ra khỏi phạm vi. Thử nghiệm người thật, và phép tháo bớt (ablation) theo từng loại cạnh, xuống Target.

**Kết cục của các mức (tới 09/12/2026).** Phần thí nghiệm của MVP đã làm đủ: 4 case, 20 run lỗi. Target và Stretch không làm: thử nghiệm người thật (E7) ra khỏi kế hoạch ngày 19/11/2026 vì không có người tham gia hợp lệ; ngày 09/12/2026 Bách chốt dừng ở MVP, kể cả E6 (chạy engine trên bộ dữ liệu công khai RCAEval).

Chi tiết từng case và vì sao chọn bốn case này: [case và workload](09-cases-and-workload.md). Vai trò RCA engine và `base-manual-auto`: [thiết kế AI/RCA](08-ai-rca-design.md).

### 4.3. Phương án đã loại (ADR-006)

- **Gỡ CRUD provider/model của `ai` và gộp ba cửa đăng nhập:** phải sửa test, regression, Postman, seeder trong lúc AI đang trễ; lợi ích cho nghiên cứu gần bằng không.
- **Làm nốt R-18:** thêm endpoint, scope, script mà không tạo tín hiệu mới cho RCA.
- **Giữ bảy case với `R = 3`:** mỗi case chỉ còn 2 run test. Thêm nữa, ba case cùng gốc `identity`, nên một bảng xếp hạng cố định, không nhìn dữ liệu, đã đạt Top-3 ở 5/7 case (khoảng 71%).

Cần nói thẳng khi bảo vệ: bộ bốn case cũng **không** xóa được vấn đề này. Bốn thủ phạm khác nhau thì bảng cố định đặt ba tên trong số đó lên đầu vẫn đạt Top-3 = 75%, Top-1 = 25% (ADR-006, đính chính 17/11/2026). Lợi ích thật của bộ mới là nhiều run test hơn cho mỗi case. Vì vậy báo cáo dùng Top-1 và MRR làm chỉ số chính và luôn đặt cạnh mốc xếp hạng cố định ([`02`](02-basic-concepts.md) mục 8.5).

---

## 5. Bảng đối chiếu tên cũ → tên mới

**Ý chính:** gần như mọi tên đều đổi. Khi đọc tài liệu cũ, tra bảng này để biết nó ứng với cái gì bây giờ.

### 5.1. Service

| v1 (trước refactor) | Trạng thái giữa chừng | v2 (hiện tại) |
| --- | --- | --- |
| `gateway` | — | `gateway` (chuyển tiếp stream, gắn service token) |
| `auth` | `auth` (R-04) | `identity` (R-13) |
| — | `student` (R-04) | `identity` (R-13) |
| — | `admin` (ADR-001) | bỏ (ADR-003) |
| `course` | — | `course` (thêm ghi danh, tiến độ, làm và chấm quiz) |
| `enrollment` | — | nhập vào `course` |
| `submission`, `grading` | — | bỏ (gỡ ở R-05); chấm quiz nằm trong `course` |
| `notification` (chỉ ghi log) | — | `notification` + `notification-worker` (email thật, hộp thư) |
| Storage Mock | — | MinIO thật, do `media` + `media-worker` dùng |
| Redis | — | bỏ |
| — | — | mới: `media`, `media-worker`, `scheduler`, `scheduler-worker`, `ai`, `ai-worker` |

Kết quả: **7 service + 4 worker = 11 `service.name`**. Candidate set của RCA là 10 (bỏ `gateway`, vì gateway là nơi thấy triệu chứng chứ không có fault nào gốc ở đó).

### 5.2. Database

| v1 | Giữa chừng (trước R-13) | v2 |
| --- | --- | --- |
| `auth_db`, `course_db`, `enrollment_db`, `submission_db`, `grading_db` (5 DB) | `auth_db`, `student_db`, `course_db`, `media_db`, `notification_db`, `scheduler_db`, `ai_db` (7 DB) | `identity_db`, `course_db`, `media_db`, `notification_db`, `scheduler_db`, `ai_db` (**6 DB**) |

### 5.3. Fault và case: F1–F5 → FA–FH → C1–C7

**Fault** là cơ chế gây lỗi (ví dụ "chèn trễ vào MinIO"); **case** là kịch bản + chuỗi nhân quả + đáp án dùng để chấm (project-scope-v2 mục 3.4; giải thích kỹ ở [case và workload](09-cases-and-workload.md)). Bảng dưới ghép theo **ý tưởng**. Đây là cách đọc của ghi chú này; tài liệu gốc không có bảng ánh xạ F → FA chính thức.

| v1 | Gần giống ở v2 | Case v2 | Mức (ADR-006) |
| --- | --- | --- | --- |
| F1 Redis chậm | không còn (Redis đã bỏ) | — | — |
| F2 Storage chậm | FA: MinIO chậm/ngắt | C4 | MVP |
| F3 Submission tự lỗi | không còn tương ứng | — | — |
| F4 Consumer chậm, queue dồn | FB: backlog hàng đợi của `notification-worker` | C1 | Target |
| F5 CPU | FF: quá tải tài nguyên | không có case riêng | — |
| — | FC: kết nối tới `course-postgres` chậm | C2 | MVP |
| — | FD: nhà cung cấp LLM chậm | C3 | MVP |
| — | FE: `identity-postgres` chậm khi lấy danh sách người nhận | C5 | Target |
| — | FG: `identity` chậm/chết | C6 | MVP |
| — | FH: đổi khóa ký mà không giữ khóa cũ | C7 | Target |

### 5.4. Cạnh, dependency, workflow

| Mục | v1 | v2 |
| --- | --- | --- |
| Cạnh trong sơ đồ thiết kế | `e01–e20` | `e01–e29`, bỏ `e03` và `e09` ở R-13 |
| Dependency identity | 9 (ví dụ `course-redis`, `submission-storage`) | 16 hạ tầng + cạnh HTTP `<caller>-<callee>` + cạnh xác thực `<caller>-identity-token`, `<caller>-identity-jwks` |
| Đo thật | — | 38 cặp (service, dependency), 24 queue (đo 30/10/2026) |
| Workflow | W1–W5 | W1–W7 |

**Cẩn thận:** W1–W5 của v1 và W1–W7 của v2 trùng ký hiệu nhưng **khác nội dung**. Ví dụ W4 v1 là "nộp bài", W4 v2 là "upload media". W1–W7 v2 được giải thích ở [hướng dẫn dựng stack và workflow](06-stack-and-workflows-guide.md).

### 5.5. Tài liệu v1 → v2

Quy ước của R-12: viết bản mới, giữ bản cũ kèm dòng "Đã được thay thế".

| Bản cũ (lịch sử) | Bản hiện hành |
| --- | --- |
| `backend_microservice_testbed_blueprint` | `backend-microservice-testbed-blueprint-v2` |
| `service-catalogue-and-topology-v1`, `http-and-event-contracts-v1`, `data-ownership-and-fault-matrix-v1`, `dependency-resilience-policy-v1`, `project-scope-v1`, `research-questions-and-metrics-v1` | cùng tên, đuôi `-v2` |
| `telemetry-and-ground-truth-schema-v0`, `evaluation-protocol-v0` | cùng tên, đuôi `-v1` |
| `analysis-anomaly-rca-blueprint`, `khung_dinh_huong_tong_the_lms_microservice_ai_rca` | `analysis-anomaly-rca-blueprint-v1`, `khung-dinh-huong-tong-the-lms-microservice-ai-rca-v1` |
| `plan-v0.2-24-weeks`, `plan-v0.3-24-weeks` | `plan-v0.4-24-weeks` (17/11/2026, ADR-007) |
| `literature-matrix-v0` | `literature-matrix-v1` |
| — | mới: `adr-001…adr-007`, `refactor-board-v1`, `complex-case-catalogue-and-rca-result-v0`, `workload-design-v1`, `telemetry-data-dictionary-v2`. Các tài liệu dataset, đăng ký trước và kết quả thi thật (`dataset-v1`, `final-test-*`) xem file [`17`](17-week-19-freeze-and-preregistration.md) → [`22`](22-week-22-release-and-thesis-preparation.md) |

---

## 6. Thiết kế phần model ban đầu còn giữ được bao nhiêu

**Ý chính:** "luật chơi" của phần AI giữ gần nguyên; thứ phải làm lại là mọi chỗ gắn với sân cũ (tên service, cạnh, fault, metric). Vai trò AI đi một vòng: hỗ trợ (v0) → tự kết luận (v1, ADR-002) → **quay về hỗ trợ** (ADR-006).

Giống đổi sân thi đấu: luật bóng đá không đổi, nhưng phải đo lại sân, kẻ lại vạch, xếp lại vị trí.

```text
Blueprint v0 (tuần 4–10)        Blueprint v1 (R-12, ADR-002)          Sau ADR-006 (17/11)
AI hỗ trợ, trả Top-K      ──>   AI là bên truy vết chính,       ──>   AI hỗ trợ người vận hành,
cho người đọc                    tự kết luận; Hướng 1 + Hướng 2        MVP dùng Hướng 1; Hướng 2 là Stretch
```

**Giữ nguyên ý nghĩa** (blueprint-v1 mục 30):

- Chia dữ liệu theo run: không để hai đoạn của cùng một run rơi vào hai tập ([`02`](02-basic-concepts.md) mục 8.3).
- Detector chỉ học trên run khỏe; dùng ngưỡng cố định, robust z, Isolation Forest và cách gộp ba loại dữ liệu.
- Vòng đời của incident; xử lý dữ liệu thiếu có chủ đích; chạy lại phải ra cùng kết quả.
- Năm thành phần điểm của RCA, giải thích ở [`08`](08-ai-rca-design.md): **A** (mức bất thường), **T** (ai lệch trước), **P** (có giải thích được đường lan không), **E** (bằng chứng), **V** (độ phủ của bằng chứng).

**Giữ cả con số:** công thức "Hướng 1" cộng năm thành phần với trọng số A/T/P/E/V = `0,30 / 0,20 / 0,20 / 0,20 / 0,10`. Ở tuần 18, nhóm khai báo trước hai bộ trọng số (bộ này và bộ chia đều) kết hợp hai độ dài đường lan, thành 4 tổ hợp. Cả 4 đều đúng 4/4 trên validation, nên luật hòa giữ bộ gốc và niêm phong thành `rca-engine.v1`. Nói cách khác, trọng số được **chọn trước**, không phải học được từ dữ liệu.

**Phải làm lại**, vì gắn với sân cũ:

| Phần | v1 | v2 |
| --- | --- | --- |
| Danh sách nghi phạm | 6 service | 10 service/worker |
| Đồ thị phụ thuộc | 5 cạnh cùng loại | Nhiều loại cạnh: đồng bộ, bất đồng bộ, dependency, xác thực |
| Metric đầu vào | Có metric chưa tồn tại, như `redis_latency` | Metric có thật: `http_server_*`, `lms_dependency_*`, `process_*`, `rabbitmq_detailed_queue_*` |
| Kịch bản lỗi | F1–F5 | C2, C3, C4, C6 |
| Số run lỗi tối thiểu | 5 × 3 = 15 | 4 × 5 = 20 |

**Thêm mới:** đối chứng `base-manual-auto` và câu hỏi RQ6; đo chi phí chẩn đoán; dấu hiệu "service im lặng" (ngừng phát telemetry); đặc trưng của hàng đợi; quyền trả lời `insufficient_evidence` khi không đủ chứng cứ; khuôn đầu ra `RcaIncidentResult`.

**Bị hạ hoặc bỏ** (ADR-006): "kết luận không cần người", bộ xếp hạng học có giám sát, MCP/agent, cạnh tài nguyên dùng chung, ablation theo loại cạnh.

Nhận xét: sau ADR-006, phần AI gần với thiết kế v0 hơn là với ADR-002. Cái thực sự mới so với v0 là **đối chứng thủ công** và **case có nguyên nhân ở xa triệu chứng**. Chi tiết: [thiết kế AI/RCA](08-ai-rca-design.md).

---

## 7. Kế hoạch tuần 11–12 trong plan v0.3 và Gate R

**Ý chính:** plan v0.3 gói toàn bộ đợt refactor vào "tuần 11–12" và kết thúc bằng **Gate R**, một cổng nghiệm thu gồm sáu điều kiện. Mục đích: không thu dữ liệu trên một testbed còn đang đổi. Năm điều kiện đã đạt ngày 17/11/2026. Điều kiện 5 (Bách tự dựng stack và giải thích W1–W7) **vẫn mở** tới 09/12/2026; Bách quyết định ngày 08/12 sẽ làm khi hoàn thiện đồ án.

### 7.1. Tuần 11–12 trong plan và cách đọc số tuần

- **Tuần 11:** chốt ADR-001 → 004 và tài liệu v2 trước khi code; tách observability; nền tảng chung, `gateway`, service xác thực, `course` v2.
- **Tuần 12:** các service bất đồng bộ cùng worker, seeder, regression/Postman/CI, smoke telemetry, ADR-005, sửa nhãn telemetry; rồi ADR-006, plan v0.3, rà tài liệu, nghiệm thu Gate R.

**Cách đọc số tuần.** Số tuần trong plan là **thứ tự công việc**, không phải ngày tháng. Theo lịch thật, refactor diễn ra ở tuần 13–14 (27/10 → 09/11/2026) và ADR-006 ra ngày 17/11 (tuần 16).

**Có phải nén lịch không?** Ngày 17/11/2026 còn 8 tuần lịch cho 11 tuần việc (tuần 13–23 của plan), nên plan v0.4 mục 9 ghi sẵn thứ tự cắt: bỏ Stretch và Target trước, rồi mới tới gộp tuần, giảm số lần lặp `R`, bỏ C3. Thực tế không phải cắt vào MVP: vẫn đủ 4 case, `R = 5`. Tới 09/12/2026 phần việc của tuần 22 đã xong, sớm khoảng ba tuần so với lịch.

### 7.2. Sáu điều kiện của Gate R

| # | Điều kiện | Trạng thái | Bằng chứng chính |
| --- | --- | --- | --- |
| 1 | ADR-001 → 006 có hiệu lực; tài liệu khớp nhau và khớp code | **Đạt** | Không còn tên `auth`/`student` ngoài phần lịch sử; 10 nghi phạm; 6 logical DB (commit `f6372ff`) |
| 2 | LMS đóng băng, không còn tính năng dở trên `main` | **Đạt** | R-18 đã gỡ; PR #73 merge 17/11/2026 |
| 3 | CI xanh; regression, Postman, smoke đạt trên stack sạch | **Đạt bằng kiểm tra ở máy** | Regression 52/52; Postman 226 phép kiểm, 0 lỗi; 5 smoke observability đạt |
| 4 | 11/11 runtime có trace, metric, log; trace nối qua RabbitMQ; nhãn không chứa ID | **Đạt** | Commit `047050f`; kiểm 186 tổ hợp `operation_name` |
| 5 | Bách tự dựng stack từ máy sạch theo README và giải thích được W1–W7 | **Chưa đạt** | Cách làm ở [file 06](06-stack-and-workflows-guide.md) |
| 6 | Issue của topology v1 (#44, #50) đã đóng; bảng refactor đã đóng | **Đạt** | Đóng 17/11/2026 |

**Điều kiện 3 đạt theo nghĩa nào?** Ngày 17/11, GitHub Actions không chạy được vì tài khoản chủ repo bị khóa do vấn đề thanh toán. Nhóm chạy lại mọi bước của CI ở máy, với cùng image và biến môi trường. CI GitHub hoạt động lại sau đó: các PR merge từ ngày 25/11/2026 ghi "CI GitHub đạt".

**Điều kiện 4 sửa hai lỗi telemetry:**

- `operation_name` từng chứa đường dẫn thật có mã học viên. Nay dùng mẫu đường dẫn như `GET /internal/v1/students/:studentId` (vì sao quan trọng: [`02`](02-basic-concepts.md) mục 6.4).
- Lỗi khi gửi thư vào RabbitMQ nay mang tên dependency `<service>-rabbitmq`, để biết ai gửi hỏng.

### 7.3. Vì sao vẫn làm tiếp khi Gate R chưa đủ

Theo plan, Gate R là cổng cứng: chưa đạt thì không bắt đầu tuần 13. Ngày 17/11/2026, sau khi được cảnh báo, Bách quyết định **làm tiếp theo ngoại lệ**. Lý do: điều kiện 5 kiểm **hiểu biết của người làm**, không kiểm testbed. Testbed đã đóng băng và năm điều kiện kỹ thuật đã đạt, nên dữ liệu thu sau đó không bị ảnh hưởng. Ngoại lệ ghi ở [tổng quan tuần 13](../plan/weekly/week-13_2026-10-25_to_2026-10-31/weekly-overview.md) và được nhắc lại ở các tuần sau. Ban đầu điều kiện 5 phải xong trước khi đóng tuần 13; sau đó Bách dời tới lúc hoàn thiện đồ án (quyết định 08/12/2026).

Agent đã dựng stack từ bản sạch vài lần (tuần 18, tuần 22), nhưng những lần đó **không tính** cho điều kiện 5, vì người phải tự làm và tự giải thích được là Bách.

Các bước tiếp theo sau Gate R: workload, gây lỗi và dataset ở file [`12`](12-week-13-15-semi-real-workload.md), [`13`](13-week-14-15-faults-runner-pilot-dataset.md); phát hiện và RCA ở [`14`](14-week-16-anomaly-detection.md) → [`16`](16-week-18-rca-engine-and-m4.md); thi thật ở [`17`](17-week-19-freeze-and-preregistration.md) → [`21`](21-week-21-error-analysis-and-freeze.md).

---

## Tóm tắt

- Testbed v1 (trước refactor) có 6 service + gateway, 5 DB, Redis, Storage Mock, một chuỗi bất đồng bộ `grade.completed` và năm fault F1–F5. Lỗi nào cũng hiện ngay trên đường request, nên không chứng minh được giá trị của AI.
- Sau giữa kỳ, giảng viên đòi chứng minh AI giúp chẩn đoán nhanh/hiệu quả hơn thủ công và đòi traffic giống người thật.
- Đức refactor một mình (27/10 → 09/11/2026): ADR-001 xây lại, ADR-002 AI tự kết luận, ADR-003 bỏ `admin`, ADR-004 service token + hai mặt API, ADR-005 gộp thành `identity`; 17 task hoàn thành (R-01 → R-13, R-04b, R-05b, R-16, R-17).
- Testbed v2: 7 service + 4 worker = 11 `service.name`, 6 DB, RabbitMQ chở command, MinIO, Mailpit, LLM provider; candidate set RCA là 10.
- ADR-004 làm `identity` thành dependency dùng chung có lỗi lộ muộn, nguồn của C6 và C7.
- ADR-006 (Bách, 17/11/2026): đóng băng LMS, hủy R-18, AI quay về vai "hỗ trợ", "Hướng 2" (xếp hạng học có giám sát) xuống Stretch, MCP/agent ngoài phạm vi, case MVP C2 (viết lại)/C3/C4/C6 với `R = 5`, `base-manual-auto` mô phỏng SRE thật.
- Phần lớn "luật chơi" của thiết kế AI ban đầu giữ nguyên (chia theo run, detector fit trên run khỏe, điểm A/T/P/E/V với trọng số cũ, niêm phong nguyên giá trị ở tuần 18); phải làm lại mọi chỗ gắn với topology.
- Gate R: năm điều kiện kỹ thuật đạt ngày 17/11/2026. Điều kiện 5 (Bách tự dựng stack và giải thích W1–W7) vẫn mở, làm khi hoàn thiện đồ án; các tuần sau chạy theo ngoại lệ đã ghi.
- MVP không bị cắt: đủ 4 case, `R = 5`. Target và Stretch không làm (Bách chốt 09/12/2026).

## Câu hỏi tự kiểm tra

1. Vì sao testbed v1 khó dùng để chứng minh AI giúp ích hơn truy vết thủ công?
   <details><summary>Đáp án</summary>Vì chỉ có một chuỗi bất đồng bộ, storage là mock và không có dependency dùng chung. Nguyên nhân gần như luôn nằm trên đường đi của request bị lỗi, nên người mở trace thấy ngay.</details>

2. ADR-004 tạo ra điều gì có ích cho bài toán RCA, dù nó là quyết định bảo mật?
   <details><summary>Đáp án</summary>Biến service xác thực (nay là `identity`) thành dependency dùng chung của mọi service, với lỗi lộ ra muộn vì token cũ còn dùng được tới khi hết hạn. Đây là nguồn của case C6 và C7.</details>

3. Gộp `auth` + `student` thành `identity` có mặt trái gì cho việc đánh giá?
   <details><summary>Đáp án</summary>Mất chuỗi `gateway → auth → student`, và ba case C5, C6, C7 cùng nguyên nhân gốc `identity`, nên một xếp hạng cố định đã đúng Top-3 khoảng 71% (5/7 case).</details>

4. Vì sao R-18 bị hủy?
   <details><summary>Đáp án</summary>Là tính năng bảo mật không tạo đường lan lỗi mới cho RCA, làm dở nên ảnh trong markdown bài học, quiz, thông báo trả `404`, và làm nốt tốn thêm endpoint, scope, script.</details>

5. ADR-006 đổi vai trò của RCA engine thế nào và vì sao?
   <details><summary>Đáp án</summary>Từ "tự kết luận không cần người" (ADR-002) về "hỗ trợ người vận hành": tự phát hiện và xếp hạng ứng viên kèm bằng chứng. Lý do: khớp tên đề tài đã đăng ký và khớp phương pháp thật (detector không giám sát, điểm tuyến tính).</details>

6. `base-manual-auto` mới khác bản cũ ở điểm nào?
   <details><summary>Đáp án</summary>Bản cũ bị cấm nhìn ra ngoài đường request, nên so sánh tự chứng minh. Bản mới mô phỏng SRE thật: đi theo span CLIENT lỗi/chậm sâu nhất và được đi theo cạnh bất đồng bộ và xác thực.</details>

7. Phần nào của thiết kế AI ban đầu được giữ cả con số?
   <details><summary>Đáp án</summary>Công thức điểm tuyến tính "Hướng 1" với trọng số 0,30 / 0,20 / 0,20 / 0,20 / 0,10. Trên validation, 4 tổ hợp khai báo trước đều đúng 4/4 nên luật hòa giữ bộ này. Vì vậy phải nói là trọng số được chọn trước, không phải học được.</details>

8. Điều kiện 3 của Gate R "đạt" theo nghĩa nào?
   <details><summary>Đáp án</summary>Lúc đó GitHub Actions không chạy được do tài khoản chủ repo bị khóa vì thanh toán. Nhóm chạy lại toàn bộ bước CI ở máy, cộng regression 52/52, Postman 226 phép kiểm 0 lỗi và 5 smoke observability trên stack sạch. CI GitHub chạy lại được từ các PR merge ngày 25/11/2026.</details>

9. Gate R còn thiếu gì, và vì sao các tuần sau vẫn được làm?
   <details><summary>Đáp án</summary>Còn điều kiện 5: Bách tự dựng stack từ máy sạch và giải thích W1–W7. Điều kiện này kiểm hiểu biết của người làm, không kiểm testbed. Testbed đã đóng băng và năm điều kiện kỹ thuật đã đạt, nên dữ liệu không bị ảnh hưởng. Bách ghi ngoại lệ có lý do và sẽ làm khi hoàn thiện đồ án.</details>

10. Chọn bốn case có bốn thủ phạm khác nhau thì có hết chuyện "đoán cố định cũng đúng" không?
    <details><summary>Đáp án</summary>Không. Một bảng xếp hạng cố định vẫn đạt Top-3 = 75% và Top-1 = 25%. Vì vậy báo cáo dùng Top-1 và MRR làm chỉ số chính, và luôn đặt cạnh mốc xếp hạng cố định.</details>
