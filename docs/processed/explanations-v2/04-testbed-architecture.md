# Kiến trúc testbed LMS v2: từ bức tranh tổng thể tới từng service

> **File này giải thích gì:** testbed LMS v2 (hệ thống học trực tuyến thu nhỏ mà đồ án cố ý gây lỗi để thử nghiệm) gồm những gì, mỗi service làm gì, và chúng nói chuyện với nhau ra sao. Phần quan trọng nhất là mục 8: những cơ chế làm nguyên nhân sự cố bị che đi hoặc lộ ra muộn. Đọc xong, bạn đủ nền để đọc trace và giải thích từng case lỗi.
>
> **Nguồn gốc (canonical):**
>
> - Bản hợp nhất mới nhất: [`../architecture/system-overview-v1.md`](../architecture/system-overview-v1.md) (mục 9 liệt kê chỗ tài liệu lệch code)
> - Thiết kế: [`service-catalogue-and-topology-v2`](../architecture/service-catalogue-and-topology-v2.md), [`backend-microservice-testbed-blueprint-v2`](../architecture/backend-microservice-testbed-blueprint-v2.md), [`http-and-event-contracts-v2`](../architecture/http-and-event-contracts-v2.md), [`dependency-resilience-policy-v2`](../architecture/dependency-resilience-policy-v2.md), [`data-ownership-and-fault-matrix-v2`](../architecture/data-ownership-and-fault-matrix-v2.md), [`complex-case-catalogue-and-rca-result-v0`](../architecture/complex-case-catalogue-and-rca-result-v0.md)
> - Quyết định: [ADR-004](../adr/adr-004-service-access-token-and-api-surfaces-v1.md), [ADR-005](../adr/adr-005-merge-auth-student-into-identity-v1.md), [ADR-006](../adr/adr-006-trim-project-scope-v1.md) (ADR-001→003 chỉ còn giá trị lịch sử)
> - Số đo khi gây lỗi thật: [`fault-pilot-report-v1`](../architecture/fault-pilot-report-v1.md), [`final-test-case-study-c6-v1`](../architecture/final-test-case-study-c6-v1.md)
> - Cấu hình và code: [`compose.yaml`](../../../docker-compose/compose.yaml), [`.env.example`](../../../docker-compose/.env.example), [`compose.faults.yaml`](../../../aiops-platform/faults/compose.faults.yaml), [`lms/services/`](../../../lms/services/), [`lms/packages/common/src/`](../../../lms/packages/common/src/)
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng; khi tài liệu gốc khác code thì code đúng.
>
> **Trạng thái:** viết 17/11/2026. **Soát lại 28/12/2026** với `main` `1385e19`. LMS đóng băng từ ADR-006 nên kiến trúc không đổi; phần gây lỗi nằm **bên ngoài** LMS (mục 3). Số đo ghi ngày 17/11 là smoke (chạy thử nhanh); số "pilot" đo ngày 20–23/11/2026; số "run test" đo ngày 02/12/2026.

Đọc kèm: [khái niệm nền](02-basic-concepts.md) (microservice, gateway, queue, outbox/inbox, token/JWKS, circuit breaker, trace…), [refactor v1 → v2](03-refactor-v1-to-v2.md) (so sánh với testbed trước refactor), [bảng tra tên](10-naming-cheatsheet.md).

---

## 1. Bức tranh tổng thể

**Ý chính:** testbed là một hệ thống học trực tuyến (LMS) thu nhỏ gồm **7 service + 4 worker = 11 runtime**. "Runtime" ở đây là một tiến trình chạy riêng trong một container. Tất cả chạy bằng Docker Compose và dùng chung hạ tầng: một PostgreSQL (6 database riêng), một RabbitMQ, một MinIO, một Mailpit và một nhà cung cấp LLM.

Testbed không phải sản phẩm thật. Nó là "sân tập có camera": nhóm cố ý gây sự cố ở một chỗ, camera (telemetry: metric, trace, log) ghi lại diễn biến, rồi RCA engine (phần mềm tìm nguyên nhân gốc, root cause analysis) phải chỉ ra chỗ đó.

### 1.1. Sơ đồ theo tầng

```text
TẦNG 1 - CỬA VÀO (HTTP /api/v1, chỉ Gateway gọi)
  Client ──▶ gateway ──▶ identity | course | media | notification | scheduler | ai

TẦNG 2 - SERVICE GỌI NHAU (HTTP /internal/v1, "gọi điện thoại", bên gọi phải chờ)
  course ──────────────▶ media        (usage, tệp đính kèm bài học)
  course ──────────────▶ ai           (tài liệu và job AI)
  media ───────────────▶ identity     (kiểm hồ sơ student khi đặt avatar)
  notification-worker ─▶ identity     (lấy danh sách người nhận)
  scheduler-worker ────▶ media        (dọn media không dùng)
  ai-worker ───────────▶ course       (đọc bài học, ghi nội dung/quiz)
  ai-worker ───────────▶ media        (tải byte tệp để trích văn bản)

TẦNG 3 - GIAO VIỆC CHO WORKER (command qua RabbitMQ, "gửi thư", bên gửi không chờ)
  course, media, notification, notification-worker ══▶ media-worker
  notification, notification-worker               ══▶ notification-worker
  ai, media                                       ══▶ ai-worker
  scheduler ┄┄▶ scheduler-worker   (ngoại lệ: không qua RabbitMQ, chung bảng trong scheduler_db)

TẦNG 4 - HẠ TẦNG
  mỗi service và worker ──▶ PostgreSQL (database của chủ)
  media, media-worker ────▶ MinIO          notification-worker ──▶ Mailpit (SMTP)
  ai, ai-worker ──────────▶ LLM provider   publisher/consumer ───▶ RabbitMQ

NỀN - XÁC THỰC (tần suất thấp, gần như vô hình)
  bên gọi HTTP ──▶ identity: xin service token     bên nhận request ──▶ identity: tải JWKS
```

Chuỗi dài nhất là W5 (thông báo hàng loạt): `notification` ⇒ `notification-worker` → `identity`, rồi `notification-worker` ⇒ `media-worker` → MinIO. Ngoài ra có một **vòng** được chấp nhận: `course → ai ⇒ ai-worker → course` (mục 2.7).

Quy ước mũi tên trong cả file: nét đơn (`→`) là gọi HTTP và chờ trả lời; nét đôi (`⇒`) là gửi command qua RabbitMQ rồi đi làm việc khác.

### 1.2. Service khác worker thế nào

**Ý chính:** service là **quầy giao dịch**, worker là **bếp phía sau**. Cùng một nhà hàng (cùng code, cùng database), nhưng hai người khác nhau làm hai việc khác nhau.

| | Service (API) | Worker |
| --- | --- | --- |
| Nhận việc từ đâu | Request HTTP từ Gateway hoặc service khác | Command trong queue RabbitMQ (riêng `scheduler-worker`: thăm dò bảng trong DB) |
| HTTP mở ra | `/api/v1/**`, `/internal/v1/**`, `/health`, `/ready` | Chỉ `/health`, `/ready` |
| Image và code | Image riêng của service, chạy `dist/main.js` | **Cùng image** với service chủ, chạy `node dist/worker.js` |
| Database | Database của mình | **Dùng chung** database với service chủ |
| `service.name` | `media` | `media-worker` (riêng) |
| Migration DB | Chạy `prisma migrate deploy` khi khởi động | Không; chờ service chủ `healthy` rồi mới chạy |

Vì sao tách `service.name` dù chung code? Để RCA phân biệt được triệu chứng nằm ở **quầy** (API chậm) hay ở **bếp** (worker xử lý chậm). Nếu gộp tên, hai loại sự cố rất khác nhau sẽ trông như một.

### 1.3. Bốn case lỗi được nhắc trong file này

"Case" là một kịch bản sự cố có nguyên nhân định trước. Thiết kế có bảy case C1–C7, nhưng chỉ bốn case thuộc phạm vi MVP được chạy thật. C1, C5, C7 chỉ có trên giấy.

| Case | Nguyên nhân cố ý gây ra | Tham số đã chạy | Kéo dài |
| --- | --- | --- | ---: |
| C2 | Đường `course` → PostgreSQL chậm | thêm 200 ± 20 ms | 600 s |
| C3 | Nhà cung cấp LLM trả lời chậm | 30–35 s mỗi lời gọi | 900 s |
| C4 | Đường `media` và `media-worker` → MinIO chậm | thêm 300 ± 30 ms | 600 s |
| C6 | `identity` đứng im | `docker pause` | 300 s |

Tham số lấy từ [`fault-manifest-v2.json`](../../../aiops-platform/faults/manifests/fault-manifest-v2.json). Mỗi run dài 48 phút và lỗi bắt đầu ở phút 18. Ý nghĩa đầy đủ của từng case ở [`09-cases-and-workload.md`](09-cases-and-workload.md) mục 2.

---

## 2. Mười một runtime và từng service

### 2.1. Bảng tổng hợp

| `service.name` | Loại | Cổng trong network (host) | Database | Việc chính |
| --- | --- | --- | --- | --- |
| `gateway` | service | 3000 (3000) | không có | Cửa vào duy nhất, kiểm user token, gắn service token, chuyển request |
| `identity` | service | 3001 (3001) | `identity_db` | Tài khoản 3 role, đăng ký/đăng nhập, phát user token và service token, JWKS |
| `course` | service | 3003 (3003) | `course_db` | Khóa học, bài học, quiz, ghi danh, tiến độ, chấm quiz, facade AI |
| `media` | service | 3004 (3004) | `media_db` + MinIO | Upload, đọc nội dung, usage, thumbnail, dọn media |
| `media-worker` | worker | 3005 (3005) | `media_db` | Tạo thumbnail, đồng bộ usage |
| `notification` | service | 3006 (3006) | `notification_db` | Thông báo đơn, batch, hộp thư student |
| `notification-worker` | worker | 3007 (3007) | `notification_db` | Chụp danh sách người nhận, gửi email |
| `scheduler` | service | 3008 (**3018**) | `scheduler_db` | Quản lý job nền và lịch sử chạy |
| `scheduler-worker` | worker | 3010 (3010) | `scheduler_db` | Chạy job theo lịch CRON hoặc bấm tay |
| `ai` | service | 3009 (3009) | `ai_db` | Danh bạ provider/model LLM, completion, tài liệu và job AI |
| `ai-worker` | worker | 3011 (3011) | `ai_db` | Trích văn bản tài liệu, chạy job AI soạn bài/sinh quiz |

Cổng host của `scheduler` là 3018 vì host 3008 thuộc Grafana. Danh sách nghi phạm mặc định của RCA ("candidate set") gồm 10 runtime. `gateway` bị loại vì nó chỉ là nơi triệu chứng hiện ra.

### 2.2. `gateway`: người gác cổng tòa nhà

- **Đời thường:** bảo vệ ở cổng. Kiểm thẻ của khách (user token), **xé bỏ** mọi giấy tờ khách tự viết (`Authorization`, `x-principal-*`), rồi đeo cho khách thẻ của tòa nhà (service token của Gateway) kèm hai dòng "người này là ai, vai trò gì" (`x-principal-id`, `x-principal-role`).
- **Endpoint:** chỉ chuyển tiếp `/api/v1/**` theo tiền tố dài nhất, cộng `/health`. `/internal/**`, `/.well-known/**` và đường dẫn lạ trả `404`.

| Tiền tố | Đi tới |
| --- | --- |
| `/api/v1/auth`, `/api/v1/students` | `identity` |
| `/api/v1/courses`, `/api/v1/student` | `course` |
| `/api/v1/media` | `media` |
| `/api/v1/notifications`, `/api/v1/notification-batches` | `notification` |
| `/api/v1/scheduler` | `scheduler` |
| `/api/v1/ai` | `ai` |

- **Phân quyền ở cổng:** `/api/v1/scheduler`, `/api/v1/ai`, `/api/v1/notification-batches` chỉ cho `admin`; còn lại mọi người đã đăng nhập, service tự kiểm chi tiết. Không cần đăng nhập: đăng ký, ba cửa đăng nhập, refresh, và các route `GET` đọc media mà trình duyệt nhúng thẳng vào trang (nội dung, thumbnail, avatar, URL của usage, trạng thái job usage).
- **Dữ liệu:** không có.
- **Gọi ai:** 6 upstream (`gateway-<service>`), `identity` để xin token và tải JWKS. **Ai gọi:** client.
- **Điểm RCA:** Gateway **trả nguyên vẹn** mọi phản hồi của upstream (service phía sau), kể cả 4xx/5xx. Upstream trả 5xx vẫn được ghi là lỗi ở metric `gateway-<service>`. Gateway không retry và không có circuit breaker trên đường tới upstream. Nó chỉ tự sinh lỗi trong các trường hợp sau:

| Tình huống | Mã |
| --- | --- |
| Không có route / sai user token / sai role | `404` / `401` / `403` |
| Không kết nối được upstream | `503` |
| Upstream không trả header trong hạn (5 s) | `504` |
| Không xin được service token | `503` hoặc `504`, kèm `details.dependency=gateway-identity-token` |

Dòng cuối là dấu hiệu nhận ra C6: lỗi nằm ở việc xin token, chưa hề chạm tới service đích.

### 2.3. `identity`: phòng cấp thẻ và giữ con dấu

- **Đời thường:** phòng nhân sự kiêm phòng cấp thẻ. Giữ **con dấu duy nhất** (khóa ký Ed25519); ai cũng kiểm được dấu thật hay giả nhờ mẫu dấu công khai (JWKS), nhưng chỉ `identity` đóng được dấu.
- **Endpoint public:** `POST /api/v1/auth/register`, ba cửa đăng nhập `POST /api/v1/auth/{student,instructor,admin}/login`, `POST /api/v1/auth/refresh`, `GET /api/v1/auth/me`, `GET|POST /api/v1/auth/accounts` (admin), `GET /api/v1/students/me`, `GET /api/v1/students[/{id}]`, `GET /api/v1/students/summary`.
- **Endpoint nội bộ/mở:** `POST /internal/v1/auth/service-token` (cấp service token), `GET /internal/v1/students` và `GET /internal/v1/students/{id}` (scope `student:profile:read`), `GET /.well-known/jwks.json`.
- **Dữ liệu (`identity_db`):** `identity_users` (tài khoản 3 role), `identity_student_profiles` (hồ sơ student, khóa ngoại thật tới tài khoản), `identity_refresh_tokens`, `identity_service_clients` (sổ đăng ký client dịch vụ).
- **Gọi ai:** chỉ `identity-postgres`. Không gọi HTTP sang service nào, tự verify token bằng khóa cục bộ. **Ai gọi:** Gateway, `media`, `notification-worker`, và mọi bên xin token/tải JWKS.
- **Command:** không có.
- **Điểm RCA:** `identity` là **điểm lỗi chung của lớp xác thực**. Làm chậm `identity-postgres` sẽ ảnh hưởng cùng lúc tới đăng nhập, cấp service token và lấy người nhận thông báo. Ba case C5, C6, C7 đều đặt nguyên nhân gốc ở đây, khác nhau ở bộ phận hỏng: database, tiến trình, khóa ký. Chỉ C6 (tiến trình đứng im) được chạy thật.
- **Hạn service token khi thí nghiệm là 60 giây, không phải 600.** Code và Compose thường đặt 600 giây. Lớp gây lỗi `compose.faults.yaml` hạ xuống 60 giây, và mọi run thí nghiệm đều ghép lớp này, kể cả run khỏe. Nếu để 600 giây, `identity` dừng 5 phút có thể chưa đủ làm token hết hạn, nên triệu chứng có thể không kịp hiện ra (mục 8.1).
- **Bẫy khi khởi động lại `identity`:** Compose để trống `IDENTITY_SIGNING_KEY_PEM` và cho phép khóa tạm, nên mỗi lần khởi động `identity` sinh khóa ký mới và token cũ mất hiệu lực. Dừng rồi khởi động lại sẽ trộn thêm hiệu ứng đổi khóa kiểu C7. C6 dùng `docker pause`: tiến trình bị đóng băng rồi chạy tiếp, nên khóa không đổi.

### 2.4. `course`: phòng đào tạo

- **Đời thường:** phòng đào tạo quản lý khóa học, bài học, quiz, ghi danh, tiến độ và chấm bài trắc nghiệm.
- **Endpoint public:** `/api/v1/courses/**` (CRUD khóa học, bài học, quiz, export CSV, 5 route AI dưới `…/lessons/{lesson_id}/ai-documents|ai-jobs`) và `/api/v1/student/**` (ghi danh, tiến độ, làm quiz, nộp bài).
- **Endpoint nội bộ** (chỉ `ai-worker` gọi): `GET …/ai-context`, `PUT …/ai-content`, `POST …/ai-quizzes` dưới `/internal/v1/courses/{course_id}/lessons/{lesson_id}/`.
- **Dữ liệu (`course_db`):** `courses`, `lessons`, `enrollments`, `lesson_progresses`, `quizzes`, `quiz_questions`, `quiz_options`, `quiz_attempts`, `quiz_attempt_answers`, `outbox_messages`. Không có bảng AI nào.
- **Gọi ai:** `course-postgres`; `course-media` (lấy usage khi xóa, tệp đính kèm bài học); `course-ai` (tài liệu và job AI). **Ai gọi:** Gateway, `ai-worker`.
- **Command gửi:** `media.markdown-usage.synchronize` (khi markdown thay đổi), `media.usages.delete-by-ids` (khi xóa).
- **Điểm RCA:** case **C2** chèn trễ trên kết nối `course → course-postgres`. Đây là case đối chứng dễ, vì mọi thao tác của `course` chậm cùng lúc và chậm ngay. Xóa khóa học khi `media` chết thì trả `503` và không xóa gì. `ai` chết thì 5 route AI lỗi `DEPENDENCY_*`, các route khác vẫn chạy.

### 2.5. `media` và `media-worker`: kho lưu đồ và tổ đóng gói

- **Đời thường:** `media` là thủ kho: nhận đồ gửi, cấp "phiếu gửi đồ" (presigned URL) để khách tự mang đồ vào kho MinIO, trả đồ khi có người hỏi, giữ sổ "món đồ nào đang được dùng ở đâu" (usage). `media-worker` là tổ đóng gói phía sau: làm ảnh thu nhỏ (thumbnail) và cập nhật sổ usage theo yêu cầu gửi tới.
- **Endpoint public (`media`):** upload multipart `POST /api/v1/media`, upload trực tiếp `upload-intents` → client tải lên MinIO → `upload-complete`, `library`, `{id}/content`, `avatars/{user_id}`, `{id}/thumbnail`, `thumbnail/retry`, `usages/**`, `usage-jobs/{id}/status`, `summary`, `jobs`.
- **Endpoint nội bộ:** `usages/ids:query`, `usages/urls`, `usages/by-owner` (cho `course`); `{media_id}/content` (cho `ai-worker`); `cleanup` (cho `scheduler-worker`).
- **Dữ liệu (`media_db` + MinIO):** `media_objects` (trạng thái `PENDING`/`READY`/`FAILED`), `media_usages`, `media_background_jobs`, `outbox_messages` (của `media`), `inbox_states` (của `media-worker`). Năm bucket MinIO: `images`, `videos`, `documents`, `audios`, `other`.
- **Gọi ai:** `media`: `media-postgres`, `media-minio`, `media-identity` (chỉ khi student đặt avatar). `media-worker`: `media-postgres`, `media-minio`. **Ai gọi `media`:** Gateway, `course`, `scheduler-worker`, `ai-worker`.
- **Command:** `media` gửi `media.thumbnail.generate` (tới `media-worker`) và `ai.document.extract` (tới `ai-worker`, khi tệp có cờ `extract_text` chuyển `READY`). `media-worker` nhận 7 loại command (xem [bảng tra](10-naming-cheatsheet.md)); worker không publish, relay outbox chỉ chạy trong process `media`.
- **Điểm RCA:** case **C4** làm chậm đường tới MinIO bằng hai proxy `media-to-minio` và `media-worker-to-minio`. Triệu chứng đo được ở pilot là upload chậm và `media-worker` tạo thumbnail chậm. Hai bước upload không bị ảnh hưởng: `presign-upload` chỉ ký URL tại chỗ, không gọi MinIO; client tải tệp thẳng lên MinIO, không đi qua proxy. Lời gọi MinIO không có timeout riêng của ứng dụng. Chuỗi "tệp vừa upload biến mất" trong thiết kế của C4 có trong code nhưng không lộ ra trong run thật (mục 8.8).

### 2.6. `notification` và `notification-worker`: phòng văn thư và người phát thư

- **Đời thường:** `notification` là phòng văn thư nhận yêu cầu "gửi thông báo cho cả trường"; `notification-worker` là người phát thư: chép danh sách người nhận, gửi email từng lô, ghi vào hộp thư của student.
- **Endpoint public:** `/api/v1/notifications/**` (thông báo đơn của admin, hộp thư của student), `/api/v1/notification-batches/**` (batch, chỉ admin: tạo, xem trạng thái chụp danh sách, trạng thái gửi, danh sách lỗi, gửi lại phần lỗi).
- **Dữ liệu (`notification_db`):** `notifications`, `notification_batches`, `notification_batch_items` (từng người nhận, có lease), `outbox_messages`, `inbox_states`.
- **Gọi ai:** `notification`: `notification-postgres`. `notification-worker`: `notification-postgres`, `notification-worker-identity` (lấy người nhận theo trang, lấy email hiện tại cho thông báo đơn), `notification-smtp`. **Ai gọi:** Gateway (chỉ `notification`).
- **Command:** `notification` gửi `notification.batch.snapshot`, `notification.single.dispatch`, `media.notification-usage.register`, `…start-job`. `notification-worker` gửi `notification.batch.dispatch` (tự gửi cho chính mình đến khi hết người nhận), `…register-batch`, `…complete-job`. **Cả hai process đều chạy relay outbox** trên cùng bảng.
- **Điểm RCA:** W5 là chuỗi dài nhất. Hai case thiết kế trên chuỗi này là C1 (việc dồn ứ) và C5 (`identity` chậm đúng lúc chụp danh sách người nhận); cả hai không được chạy. Theo code, nếu một trang danh sách mất quá 3 giây thì command bị thử lại tối đa 5 lần, rồi cả đợt gửi thành `FAILED` ([`06`](06-stack-and-workflows-guide.md) mục F5). Vì hai process cùng relay một bảng outbox, span PRODUCER (span ghi lúc gửi message) có thể thuộc process nào cũng được.

### 2.7. `scheduler` và `scheduler-worker`: cuốn lịch và người trực ca

- **Đời thường:** `scheduler` là cuốn lịch công việc (admin ghi "mỗi ngày dọn kho lúc 2 giờ"); `scheduler-worker` là người trực ca cứ mỗi giây nhìn lịch, thấy việc đến hạn thì làm.
- **Endpoint public:** `GET|POST /api/v1/scheduler/jobs`, `GET|PATCH /api/v1/scheduler/jobs/{job_id}`, `GET|POST …/{job_id}/runs` (chỉ admin).
- **Dữ liệu (`scheduler_db`):** `background_jobs`, `background_job_runs` (vừa là lịch sử vừa là **hàng đợi**).
- **Gọi ai:** cả hai: `scheduler-postgres`. `scheduler-worker` thêm `scheduler-worker-media` (`POST /internal/v1/media/cleanup`). Loại job duy nhất hiện có: `MEDIA_UNUSED_CLEANUP`. Không có job nào được tạo sẵn khi dựng stack: admin phải tạo qua API (thủ công hoặc CRON).
- **Command:** không dùng RabbitMQ. Worker nhận run bằng lease `FOR UPDATE SKIP LOCKED` (khóa dòng, bỏ qua dòng đang bị người khác giữ); Compose đặt thăm dò mỗi 1.000 ms, tick CRON mỗi 5.000 ms.
- **Điểm RCA:** trace `scheduler → scheduler-worker` **không nối**, vì worker đọc việc từ DB và không nhận được `traceparent`. Mỗi lần thăm dò lại tạo một trace gốc nên gây nhiễu. Job dọn media là nơi hậu quả của C4 lộ ra *theo thiết kế*; trong run 48 phút thì không thấy (mục 8.8).

### 2.8. `ai` và `ai-worker`: phòng trợ lý AI

- **Đời thường:** `ai` giữ "danh bạ" các nhà cung cấp AI (provider, model, gán model cho từng việc) và chìa khóa API đã mã hóa; `ai-worker` là trợ lý ngồi đọc tài liệu và soạn bài, sinh quiz.
- **Endpoint public (chỉ admin):** `/api/v1/ai/providers[/{id}]`, `…/health-check(s)`, `/api/v1/ai/models[/{id}]`, `/api/v1/ai/service-bindings[/{task_key}]`, `/api/v1/ai/options`.
- **Endpoint nội bộ:** `POST /internal/v1/ai/completions` (client ngoài), `POST …/documents/sync|query`, `POST …/jobs`, `GET …/jobs[/{job_id}]` (cho `course`).
- **Dữ liệu (`ai_db`):** `ai_providers` (API key mã hóa AES-256-GCM), `ai_models`, `ai_service_bindings`, `ai_invocations` (nhật ký gọi, không lưu nội dung), `ai_documents`, `ai_jobs`, `outbox_messages`, `inbox_states`.
- **Gọi ai:** `ai`: `ai-postgres`, `ai-llm-provider` (health check, route completion). `ai-worker`: `ai-postgres`, `ai-llm-provider` (gọi **trong process**, không qua HTTP), `ai-worker-course`, `ai-worker-media`. **Ai gọi `ai`:** Gateway, `course`.
- **Command:** `ai` gửi `ai.document.extract` và `ai.job.run`; `media` cũng gửi `ai.document.extract`. `ai-worker` nhận cả hai.
- **Vòng `course → ai → course`:** `course` tạo job ở `ai`, nhận `202` rồi kết thúc, không bao giờ chờ `ai-worker`. Sau đó `ai-worker` gọi ngược `course` (`ai-worker-course`). Vòng được chấp nhận vì hai chiều là bất đồng bộ và `ai-worker` có tên riêng.
- **Điểm RCA:** case **C3** làm nhà cung cấp LLM chậm. Bên trong tham số đã chạy (30–35 giây mỗi lời gọi, dưới timeout 240 giây), job **không lỗi mà chỉ chậm**, và việc dồn lại ở `ai-worker` (mục 8.5). Smoke ngày 17/11/2026 cho thấy hai kết cục khác: trễ 2000 ± 500 ms thì job vẫn `COMPLETED`; provider lỗi 100% thì job `FAILED` với `AI_PROVIDER_ERROR`.
- **Provider thật và provider giả:** địa chỉ và API key của provider nằm trong `ai_db`, đặt qua API admin, không qua biến môi trường. Thí nghiệm dùng `llm-stub` của `aiops-platform/faults/`: một máy chủ giả nói cùng giao thức với OpenAI, trả lời cố định và cho đặt độ trễ.

---

## 3. Hạ tầng

| Thành phần | Cổng | Vai trò | Hình ảnh |
| --- | --- | --- | --- |
| PostgreSQL 17.6 | 5432 | 1 instance, 6 logical DB, 6 role | Chung cư 6 căn, mỗi căn một chìa |
| RabbitMQ 4.1.4 | 5672; quản trị 15672 | Chở command | Bưu điện |
| MinIO | 9000 (9001 có map nhưng image không còn console) | Lưu byte tệp | Kho gửi đồ |
| Mailpit 1.31.6 | SMTP 1025; giao diện 8025 | SMTP giả, giữ email để xem | Hộp thư giả |
| LLM provider | ngoài Compose; thí nghiệm dùng `llm-stub` | Mô hình ngôn ngữ chuẩn OpenAI | Chuyên gia thuê ngoài |

- **PostgreSQL:** mỗi database `<service>_db` có role riêng `<service>_user`, tạo bằng script `docker-compose/postgres-init/`. Code của mỗi service chỉ dùng role của mình. Không có khóa ngoại xuyên DB; tham chiếu chéo là ID logic. Năm database có thêm lệnh `REVOKE ALL … FROM PUBLIC` để role khác không kết nối vào được; riêng `identity_db` thiếu lệnh này (system-overview mục 9 dòng 18), nên PUBLIC còn quyền kết nối mặc định của PostgreSQL.
- **Pool kết nối PostgreSQL:** pool là nhóm kết nối mở sẵn để các truy vấn dùng chung. LMS không đặt kích thước, nên mỗi process dùng mặc định của thư viện `pg-pool`: tối đa **10 kết nối**, và truy vấn đến sau phải chờ **không giới hạn thời gian**. Đây là lý do C2 có hai bộ mặt. Mỗi truy vấn đang mất khoảng 205 ms (số đo pilot), nên 10 kết nối chỉ phục vụ được khoảng 10 / 0,205 ≈ 49 truy vấn mỗi giây. Tải thường nằm dưới mức đó nên hệ thống chỉ chậm. Tải cao điểm 685 học viên cùng lúc vượt mức đó: truy vấn xếp hàng, Gateway hết 5 giây chờ, và 75–81% request lỗi `504`. (Con số 49 là phép tính của ghi chú này; 75–81% là số đo.) Hiện chưa có metric nào đo số kết nối đang dùng.
- **RabbitMQ:** một exchange `lms.commands` (direct), 12 queue canonical + 12 queue `.error` = 24 queue. Không có dead-letter exchange hay queue `.retry`. Kết nối dùng vhost mặc định `/` (URL trong Compose không ghi vhost). Metric hàng đợi do Collector của `aiops-platform` đọc từ broker (cổng 15692), không do runtime LMS gửi.
- **MinIO:** chỉ `media`/`media-worker` chạm; 5 bucket do container `minio-init` tạo. Service khác chỉ cầm `media_id`.
- **Mailpit:** chỉ `notification-worker` dùng; giữ tối đa 5.000 email (`MP_MAX_MESSAGES`).
- **LLM provider:** chỉ `ai`/`ai-worker` chạm; không retry, không circuit breaker; không theo redirect để API key không bị gửi sang host khác.
- **Observability** (bộ công cụ quan sát) nằm riêng ở `aiops-platform/observability/`: Collector, Prometheus, Tempo, Loki, Grafana. LMS chỉ gửi telemetry tới `otel-collector:4318`. `compose.full.yaml` ghép hai bên thành 21 thành phần: 11 runtime, 5 thành phần hạ tầng (PostgreSQL, MinIO, `minio-init`, Mailpit, RabbitMQ) và 5 thành phần quan sát.
- **Lớp gây lỗi** (`aiops-platform/faults/compose.faults.yaml`) được ghép **sau** `compose.full.yaml`. Nó thêm hai container, thành 23, và **không sửa code LMS**:
  - `toxiproxy` 2.12.0 là một trạm trung chuyển mạng có thể thêm độ trễ theo lệnh. `course` nối PostgreSQL qua proxy `course-to-postgres`; `media` và `media-worker` nối MinIO qua `media-to-minio` và `media-worker-to-minio`.
  - `llm-stub` đóng vai nhà cung cấp LLM.
  - Ngoài địa chỉ kết nối, lớp này còn hạ hạn service token xuống 60 giây (mục 2.3).

Proxy luôn nằm trên đường đi, kể cả trong run khỏe. Nhờ vậy run khỏe và run có lỗi đi qua cùng một kiểu mạng, nên bản thân proxy không tạo ra khác biệt giữa chúng. Cái giá của proxy rất nhỏ: đo bằng `pgbench`, mỗi truy vấn chỉ thêm khoảng 0,02 ms. Tên các proxy ở [`10-naming-cheatsheet.md`](10-naming-cheatsheet.md) mục 9b.

---

## 4. Hai mặt API và xác thực

### 4.1. Ba bề mặt HTTP

| Bề mặt | Tiền tố | Ai được gọi | Cần gì |
| --- | --- | --- | --- |
| Public | `/api/v1` | Chỉ Gateway | Service token của `gateway` (scope `gateway:proxy`) + danh tính user do Gateway đặt |
| Internal | `/internal/v1` | Service khác | Service token có đúng `aud` và scope của route |
| Mở | `/health`, `/ready`, `/.well-known/jwks.json`, `POST /internal/v1/auth/service-token` | Hạ tầng, mọi service | Không cần bearer (route xin token xác thực bằng `client_id`/`client_secret` trong body) |

Mỗi service tách controller thành hai thư mục `adapters/http/public/` và `adapters/http/internal/`, không import lẫn nhau. Có thể hình dung: **cửa trước** cho khách (qua bảo vệ), **cửa sau** cho nhân viên (cần thẻ nhân viên đúng phòng).

### 4.2. Hai loại token

| | User access token | Service access token |
| --- | --- | --- |
| Cấp bởi | Đăng nhập, refresh | `POST /internal/v1/auth/service-token` |
| Claim | `typ=user`, `sub`=user id, `role`, `aud=aiops-lms` | `typ=service`, `sub`=tên service, `aud`=service đích, `scope` |
| Hạn | 1 giờ (refresh token 24 giờ) | 600 giây ở stack thường, **60 giây ở mọi run thí nghiệm**; không có refresh token |

User token chứng minh "người dùng này là ai"; service token chứng minh "service đang gọi là ai và được làm gì". Hạn service token do biến `IDENTITY_SERVICE_TOKEN_TTL_SECONDS` quyết định.

Cả hai loại được ký bằng EdDSA (Ed25519), có `iss=aiops-lms-identity`, và header ghi `kid` (mã của khóa ký). Bên nhận kiểm chữ ký **tại chỗ** bằng JWKS, tức danh sách khóa công khai mà `identity` công bố ([file 02](02-basic-concepts.md) mục 5.2). Vì vậy không phải gọi `identity` cho mỗi request. Dùng nhầm loại token → `401 TOKEN_TYPE_MISMATCH`.

### 4.3. Sổ đăng ký client dịch vụ

`identity` nạp sổ này lúc khởi động từ biến `SERVICE_CLIENTS_BOOTSTRAP` (Compose). Client chỉ xin được token cho `audience` và `scope` có trong sổ; xin ngoài → `403 SERVICE_SCOPE_FORBIDDEN`.

| Client | Audience | Scope |
| --- | --- | --- |
| `gateway` | identity, course, media, notification, scheduler, ai | `gateway:proxy` |
| `media` | identity | `student:profile:read` |
| `notification-worker` | identity | `student:profile:read` |
| `course` | media, ai | `media:usage:read`, `ai:document:read`, `ai:document:write`, `ai:job:read`, `ai:job:write` |
| `ai-worker` | course, media | `course:lesson-ai:read`, `course:lesson-ai:write`, `media:content:read` |
| `scheduler-worker` | media | `media:cleanup` |

### 4.4. Một request người dùng đi qua những bước nào

```text
1. Client ── POST /api/v1/auth/student/login ──▶ gateway ──▶ identity ──▶ identity-postgres
                                               ◀── user token (1 giờ) ──┘
2. Client ── GET /api/v1/courses + user token ─▶ gateway
     gateway: verify user token bằng JWKS đã cache (không gọi identity)
     gateway: kiểm role, xóa Authorization và x-principal-* của client
     gateway: lấy service token aud=course từ cache (làm mới nền, không chờ)
3. gateway ── Bearer <service token> + x-principal-id/role ──▶ course
     course: verify service token (typ=service, aud=course, sub=gateway, scope gateway:proxy)
     course: chỉ khi đó mới tin x-principal-*
```

### 4.5. Ba cửa đăng nhập

Student, instructor và admin đăng nhập ở ba đường khác nhau nhưng dùng chung bảng `identity_users` và cùng body `{email, password}`. Sai email, sai mật khẩu, tài khoản khóa hay **đúng mật khẩu nhưng sai cửa** đều trả cùng một `401 UNAUTHORIZED`, và luôn băm mật khẩu một lần để thời gian phản hồi không lộ email có tồn tại hay không. Riêng student cần hồ sơ `ACTIVE` (không có hoặc `INACTIVE`/`BLOCKED` → `403`). Phần này giữ lại theo ADR-006 nhưng ít giá trị cho RCA (mục 9).

---

## 5. Gọi đồng bộ: `HttpQueryClient`

**Ý chính:** khi một service gọi HTTP sang service khác, hoặc xin service token, lời gọi đi qua một lớp dùng chung tên `HttpQueryClient` (`lms/packages/common/src/clients/`). Lớp này áp bốn luật: **timeout bắt buộc**, **circuit breaker**, **không retry**, và **`operation_name` là route template**. Nhờ dùng chung, mọi cạnh hỏng theo cùng một kiểu nên RCA dễ đọc.

Có hai lời gọi HTTP không đi qua lớp này. Gateway chuyển tiếp request bằng client proxy riêng (`FetchUpstreamClient`). Việc tải JWKS gọi `fetch` trực tiếp. Cả hai có timeout nhưng không có circuit breaker.

### 5.1. Timeout bắt buộc

| Cạnh | Biến | Giá trị |
| --- | --- | ---: |
| `gateway-<service>` | `GATEWAY_UPSTREAM_TIMEOUT_MS` | code 30.000 ms, Compose **5.000 ms** |
| `course-media` | `COURSE_MEDIA_TIMEOUT_MS` | 3.000 ms |
| `course-ai` | `COURSE_AI_TIMEOUT_MS` | 5.000 ms |
| `media-identity`, `notification-worker-identity` | `MEDIA_IDENTITY_TIMEOUT_MS`, `NOTIFICATION_IDENTITY_TIMEOUT_MS` | 3.000 ms |
| `scheduler-worker-media` | `SCHEDULER_MEDIA_TIMEOUT_MS` | 60.000 ms |
| `ai-worker-course` | `AI_COURSE_TIMEOUT_MS` | 5.000 ms |
| `ai-worker-media` | `AI_MEDIA_CONTENT_TIMEOUT_MS` | 30.000 ms |
| `<caller>-identity-token` | `IDENTITY_TOKEN_TIMEOUT_MS` | 3.000 ms |

Timeout của Gateway chỉ tính **tới lúc nhận header phản hồi**, phần thân (tải video, CSV) stream tiếp không giới hạn thời gian.

### 5.2. Circuit breaker: cầu dao tự ngắt

Circuit breaker là "cầu dao": bên dưới lỗi liên tục thì bên gọi ngừng gọi một lúc và báo lỗi ngay ([file 02](02-basic-concepts.md) mục 4.3). Thông số ở testbed:

- **Mở** sau **3 lỗi liên tiếp**. Lỗi gồm timeout, lỗi mạng, 5xx, và body không phải JSON. Một phản hồi 2xx/3xx/4xx đặt bộ đếm về 0.
- **Mở trong 5 giây.** Request bị từ chối ngay bằng `DEPENDENCY_UNAVAILABLE`, không gọi mạng. Span ghi `circuit_breaker_open=true`.
- **Thử lại:** hết 5 giây thì cho đúng **một** request đi thử. Thành công thì đóng, thất bại thì mở tiếp 5 giây.

Mỗi client có **một cầu dao riêng trong bộ nhớ của process**, không chia sẻ giữa service và worker. Biến chỉnh là `<TIỀN_TỐ>_BREAKER_THRESHOLD` và `<TIỀN_TỐ>_BREAKER_COOLDOWN_MS`; Compose không đặt nên dùng mặc định.

**Không có** cầu dao ở: Gateway → upstream, tải JWKS, publish RabbitMQ, SMTP, MinIO, PostgreSQL, LLM provider.

### 5.3. Không retry

Không có retry HTTP ở bất kỳ đâu (kể cả `GET`, kể cả gọi LLM): mỗi lời gọi logic chỉ gọi mạng **đúng một lần**. Lý do: retry làm số lượt gọi phình lên gấp đôi, gấp ba, **méo hình dạng sự cố** mà RCA cần đo, và có thể ghi trùng dữ liệu.

### 5.4. Route template trong `operation_name`

Bên gọi truyền đường dẫn dạng mẫu và tham số riêng, ví dụ `{ path: '/internal/v1/students/:studentId', params: { studentId } }`. Client tự ghép URL, còn metric ghi `operation_name = "GET /internal/v1/students/:studentId"`. Nhờ vậy số giá trị của nhãn **hữu hạn**: 1.000 student vẫn chỉ là một nhãn. Trước ngày 17/11/2026 `operation_name` còn chứa ID thật; đã sửa để đạt Gate R (cổng kiểm sau refactor).

### 5.5. Quy đổi lỗi

| Bên dưới trả gì | Bên gọi nhận |
| --- | --- |
| Hết hạn chờ ở client, hoặc upstream trả 504 | `504 DEPENDENCY_TIMEOUT` |
| Lỗi mạng/DNS/kết nối; upstream 500–503 hoặc 505–599; body không phải JSON; 2xx sai schema; cầu dao đang mở | `503 DEPENDENCY_UNAVAILABLE` |
| 2xx/3xx/4xx khác | Trả cho bên gọi tự quyết theo nghiệp vụ; không tính vào cầu dao |

Mã `DEPENDENCY_*` luôn mang `details.dependency` là tên cạnh (ví dụ `course-media`). Mỗi cạnh tự quyết với 4xx: `media-identity`/`notification-worker-identity` đổi `404` thành "không có hồ sơ"; `course-media` coi mọi mã khác `200` là lỗi dependency; `course-ai`, `ai-worker-course`, `ai-worker-media` giữ nguyên mã nghiệp vụ của bên dưới; `scheduler-worker-media` biến 4xx thành run `FAILED` với `MEDIA_CLEANUP_REJECTED`.

---

## 6. Gọi bất đồng bộ: outbox → relay → RabbitMQ → consumer → inbox

**Ý chính:** service không gửi thẳng lên RabbitMQ. Nó **ghi lá thư vào sổ outbox trong chính database của mình, cùng transaction** với dữ liệu nghiệp vụ. Một vòng lặp nền (relay) đọc sổ và gửi ra bưu điện. Bên nhận ghi "đã xử lý thư số X" vào sổ inbox để không xử lý trùng.

```text
[course]  (ví dụ: sửa nội dung bài học có ảnh)
  1. BEGIN
       UPDATE lessons ...
       INSERT outbox_messages (envelope có traceparent của request)
     COMMIT                              ← dữ liệu và lá thư cùng sống hoặc cùng chết
  2. relay: lấy tối đa 20 thư, khóa FOR UPDATE SKIP LOCKED, lease 30 s
     (vừa phát được thư thì lặp ngay, không có thư thì nghỉ 500 ms)
  3. publish → exchange lms.commands (direct, persistent, chờ broker xác nhận ≤ 3 s)
                 │ routing key = tên queue
                 ▼
     media-worker--synchronize-markdown-media-usage-v1
                 │
[media-worker]   ▼
  4. consume (prefetch 4) → runOnce: INSERT inbox_states(message_id, consumer)
                                      + xử lý nghiệp vụ, cùng một transaction
  5. lỗi → chờ 1 s → publish lại vào cùng queue (header x-attempt + 1) → ack bản cũ
     sau 5 lần → chép nguyên message vào <queue>.error, gọi onFault nếu route có khai báo
                 (đặt job/batch → FAILED), rồi ack
```

Từng phần của sơ đồ:

- **Lease** là "quyền giữ việc có hạn". Relay nhận một lá thư thì giữ nó 30 giây. Nếu relay chết giữa chừng, hết hạn là process khác được nhận lại.
- **Outbox khi publish lỗi:** relay lùi lịch rồi thử lại, chờ `min(30.000, 500 × 2^attempts)` ms và **không giới hạn số lần**. `attempts` tăng ngay lúc nhận thư, nên lần lỗi đầu chờ 500 × 2 = 1.000 ms, lần hai 2.000 ms, và từ lần sáu trở đi luôn là 30.000 ms. RabbitMQ chết không làm service chết, nhưng thư dồn trong bảng DB.
- **Consumer khi xử lý lỗi:** chờ **cố định** 1 giây rồi thử lại, tối đa 5 lần. Message sai khuôn (JSON hỏng, sai schema) vào thẳng `.error` vì thử lại cũng vô ích. Nếu không ghi được vào `.error` thì consumer trả message về cho broker (`nack`), nên không mất thư.
- **Prefetch** là số message một consumer được cầm cùng lúc: 4 với `media-worker` và `notification-worker`, 2 với `ai-worker`.
- **Inbox:** RabbitMQ chỉ bảo đảm giao "ít nhất một lần", nên một thư có thể đến hai lần. Hàm `runOnce` ghi cặp `(message_id, consumer)` cùng transaction với kết quả. Thư đến lần hai thấy cặp đó đã có nên được bỏ qua. Một số handler (gửi batch, job AI) dùng lease và trạng thái của job thay cho inbox.
- **Ngoại lệ scheduler:** không dùng RabbitMQ. Bảng `background_job_runs` là hàng đợi; worker nhận việc bằng lease 120 giây, tối đa 3 lần.

**Trace nối qua hàng đợi thế nào?** Trace là toàn bộ hành trình của một yêu cầu, ghép từ nhiều span ([file 02](02-basic-concepts.md) mục 6.2). Muốn nối, bên sau phải biết mã trace của bên trước, gọi là `traceparent`. Mã này đi qua ba chặng:

1. Lúc ghi outbox, service cất `traceparent` của request vào phong bì của thư (`correlation.traceparent`).
2. Relay chạy ngoài request, nên nó lấy mã trong phong bì làm cha cho span gửi (PRODUCER, tên `lms.commands publish <command>`), rồi ghi mã mới vào **header AMQP** của message.
3. Consumer lấy cha **từ header**, không từ phong bì, cho span nhận (CONSUMER, tên `<queue> process`).

Kết quả là request của người dùng và việc nền của worker nằm **trong cùng một trace**. Tên các biến cấu hình: `<SVC>_OUTBOX_POLL_MS`, `_BATCH_SIZE`, `_LEASE_MS` cho relay; `<WORKER>_PREFETCH`, `_MAX_ATTEMPTS`, `_RETRY_DELAY_MS` cho consumer.

---

## 7. Đồ thị phụ thuộc: các cạnh `e01–e29`

Đồ thị phụ thuộc là bản đồ "ai gọi ai". RCA cần nó để lần từ nơi có triệu chứng về nơi có nguyên nhân. Mỗi mũi tên gọi là một **cạnh**. Mã `e01`, `e02`… chỉ là số thứ tự trên bản đồ thiết kế. `e03` và `e09` đã bỏ ở R-13 (gộp `auth` và `student`) nhưng giữ số để tài liệu khác không phải đánh lại, nên còn **27 cạnh**.

**Nhóm A: HTTP qua cửa vào**

| Mã | Cạnh | Tên trong telemetry |
| --- | --- | --- |
| `e01` | Client → gateway (W1–W7) | (route của Gateway) |
| `e02`, `e04`, `e05`, `e06`, `e07`, `e08` | gateway → identity, course, media, notification, scheduler, ai | `gateway-<service>` |

**Nhóm B: HTTP giữa service (`/internal/v1`)**

| Mã | Cạnh | Workflow | Tên trong telemetry |
| --- | --- | --- | --- |
| `e10` | course → media | W2, W6 | `course-media` |
| `e11` | course → ai | W6 | `course-ai` |
| `e12` | media → identity | W4 | `media-identity` |
| `e13` | notification-worker → identity | W5 | `notification-worker-identity` |
| `e14` | scheduler-worker → media | W7 | `scheduler-worker-media` |
| `e27` | ai-worker → course | W6 | `ai-worker-course` (đóng vòng `course → ai → course`) |
| `e28` | ai-worker → media | W6 | `ai-worker-media` |

**Nhóm C: command qua RabbitMQ (cạnh logic; đường thật đi qua broker)**

| Mã | Cạnh | Workflow | Command |
| --- | --- | --- | --- |
| `e15` | course ⇒ media-worker | W2 | đồng bộ/xóa usage markdown |
| `e16` | media ⇒ media-worker | W4 | tạo thumbnail |
| `e17` | notification, notification-worker ⇒ media-worker | W5 | usage của thông báo |
| `e18` | notification ⇒ notification-worker | W5 | snapshot, dispatch đơn |
| `e19` | notification-worker ⇒ notification-worker | W5 | dispatch tự gửi lại |
| `e29` | ai, media ⇒ ai-worker | W6 | `ai.document.extract`, `ai.job.run` |

**Nhóm D: xác thực (nền, tần suất thấp)**

| Mã | Cạnh | Tên trong telemetry |
| --- | --- | --- |
| `e25` | gateway và các service nhận request → identity (tải JWKS) | `<service>-identity-jwks` |
| `e26` | các bên gọi HTTP → identity (xin service token) | `<caller>-identity-token` |

**Nhóm E: xuống hạ tầng**

| Mã | Cạnh | Tên trong telemetry |
| --- | --- | --- |
| `e20` | notification-worker → SMTP | `notification-smtp` |
| `e21` | media, media-worker → MinIO | `media-minio` |
| `e22` | ai, ai-worker → LLM provider | `ai-llm-provider` |
| `e23` | mọi service/worker → PostgreSQL | `<service chủ>-postgres` (6 tên) |
| `e24` | publisher/consumer → RabbitMQ | `<process>-rabbitmq` (chỉ span + metric broker) |

Không có mã cạnh cho `scheduler ┄ scheduler-worker` (chung bảng DB, không phải lời gọi). Bản đồ này là thiết kế, dùng để **đối chiếu** với đồ thị dựng từ trace thật chứ không thay thế nó. Cạnh nào không thấy trong trace thì ghi là thiếu dữ liệu, không tự vẽ bù.

---

## 8. Các cơ chế khiến nguyên nhân bị che hoặc đến muộn

**Ý chính:** testbed có nhiều "bộ giảm xóc" hợp lý về kỹ thuật: cache, cầu dao, lease, retry trong worker, thời gian lưu giữ. Chúng giúp hệ thống bền hơn. Cái giá là **triệu chứng xuất hiện ở chỗ khác, vào lúc khác** so với nguyên nhân. Đây là lý do truy vết thủ công khó, và cũng là chất liệu để thiết kế case. Mỗi mục dưới đây trả lời ba câu: nó là gì, vì sao có, gây khó gì.

### 8.1. Cache service token (stale-while-error)

- **Là gì:** mỗi service giữ sẵn service token trong bộ nhớ, một token cho mỗi service đích (lớp `ServiceTokenProvider`). Khi token qua **nửa hạn**, service xin token mới **ở nền** trong lúc request vẫn dùng token cũ. Xin lỗi thì **tiếp tục dùng token cũ còn hạn** (đó là "stale-while-error") và 5 giây sau mới thử lại. Chỉ khi token đã hết hạn thì request mới phải đứng chờ `identity`.
- **Vì sao có:** để `identity` không nằm trên đường đi của mọi request.
- **Gây khó:** `identity` chết nhưng phần lớn hệ thống chạy tiếp một lúc bằng token cũ. Khi lỗi lan rộng, nó lại được ghi ở **bên gọi** (cạnh `<caller>-identity-token`), không phải ở `identity`.

Diễn biến của C6 có ba giai đoạn. Số liệu dưới đây là của hai run pilot có hạn token 60 giây, tính từ lúc `identity` bị đóng băng:

| Giai đoạn | Chuyện gì xảy ra | Số đo |
| --- | --- | --- |
| 1. Ngay lập tức | Đăng nhập, đăng ký, refresh lỗi, vì phải gọi thẳng `identity`. Gateway chờ đủ 5 giây rồi trả `504` | 88 span lỗi `gateway-identity`, trung vị 5.000 ms (lịch mặc định) |
| 2. Vài giây sau | Việc xin token mới ở nền bắt đầu lỗi. Người đã đăng nhập chưa bị ảnh hưởng, vì token cũ còn hạn | span lỗi xin token đầu tiên ở giây 10 (lịch mặc định) và 1,2 (cao điểm); ở giây 17–36 vẫn có 3 request tới được `course` (lịch mặc định) |
| 3. Token hết hạn | Mọi route qua Gateway trả 5xx và dừng ngay ở Gateway | 889/892 và 1.158/1.163 trace lỗi không tới service đích |

Vì sao giai đoạn 3 không đến đúng giây 60? Token được làm mới lúc nửa hạn, nên khi `identity` dừng, mỗi token đã dùng được từ 0 tới khoảng 30 giây. Nếu có tải liên tục, nó còn sống thêm 30–60 giây (suy từ code). Với hạn 600 giây của stack thường, khoảng này là 300–600 giây. Mỗi cặp (bên gọi, service đích) có token riêng, nên các cặp hết hạn **lần lượt**, không cùng lúc.

Các file khác gọi thời gian từ lúc `identity` dừng tới lỗi xin token đầu tiên là "khoảng yên lặng". Pilot đo được 10–20 giây ở lịch mặc định và 1,2–10 giây ở cao điểm. Smoke ngày 17/11/2026 đo được 70–74 giây; đó là một lần rơi vào pha muộn, không phải hằng số.

Trong giai đoạn 3, vài lời gọi xin token đầu tiên chờ hết timeout 3 giây (`504`). Sau 3 lỗi liên tiếp cầu dao mở, nên các lời gọi tiếp theo bị từ chối ngay (`503`, trung vị dưới 0,2 ms). Người nhìn độ trễ trung bình sẽ thấy Gateway "nhanh lên" đúng lúc hệ thống hỏng.

Worker cũng cần service token. Ở pilot chỉ thấy một lỗi như vậy ở `ai-worker` nên chưa kết luận được. Ở run test `test-c6-normal-mixed-r2` đã thấy cửa sổ lỗi thật trên cạnh `ai-worker-identity-token` ([case study C6](../architecture/final-test-case-study-c6-v1.md) mục 3.3).

### 8.2. Cache JWKS

- **Là gì:** `HttpJwksKeyProvider` giữ bộ khóa công khai; tải lại khi cache quá **5 phút** (`IDENTITY_JWKS_CACHE_TTL_MS` 300.000) ở lần dùng kế tiếp hoặc khi gặp `kid` lạ, nhưng **tối đa một lần mỗi 10 giây** (`IDENTITY_JWKS_MIN_REFETCH_MS`). Tải lỗi mà đã có khóa thì **dùng khóa cũ không thời hạn**.
- **Vì sao có:** verify token cục bộ, không gọi mạng mỗi request.
- **Gây khó:** theo thiết kế của C7, đổi khóa ký ở `identity` chỉ lộ ra khi cache của từng service hết hạn, lệch nhau tới 5 phút. Triệu chứng là `401 SERVICE_TOKEN_INVALID` rải rác trong khi mọi hạ tầng đều khỏe. C7 không được chạy thật. Ngược lại, `identity` chết **không** làm việc kiểm chữ ký lỗi, chừng nào cache còn khóa. Vì vậy ở C6, thứ hỏng là việc *xin* token chứ không phải việc *kiểm* token.

### 8.3. Circuit breaker làm service đích "biến mất" khỏi trace

- **Là gì:** sau 3 lỗi liên tiếp, request tới cạnh đó bị từ chối ngay trong 5 giây mà **không gọi mạng**.
- **Vì sao có:** tránh dồn thêm tải lên service đang hỏng, trả lỗi nhanh.
- **Gây khó:**
  - Trong lúc cầu dao mở, trace vẫn có span CLIENT (span phía gọi) lỗi `DEPENDENCY_UNAVAILABLE`, kèm `circuit_breaker_open=true`. Nhưng **không có span SERVER nào ở service đích**. Ai chỉ đếm "service nào có span lỗi" sẽ thấy bên gọi lỗi còn bên đích sạch sẽ.
  - Metric có nhãn `status=unavailable` cho cả hai tình huống "bên dưới thật sự chết" và "cầu dao tự chặn". Phải đọc thuộc tính của span mới phân biệt được.
  - Cầu dao nằm trong bộ nhớ từng process, nên service và worker có thể ở trạng thái khác nhau cùng lúc.
  - Client lấy service token **trước** khi kiểm cầu dao. Vì vậy token hết hạn vẫn sinh lời gọi tới `identity`, kể cả khi cầu dao của cạnh đích đang mở.

### 8.4. Timeout của tầng ngoài không lớn hơn tầng trong

- **Là gì:** Gateway chờ 5 giây, và `course-ai` ở tầng trong cũng chờ 5 giây. Health check provider của `ai` còn chờ tới 6 giây (`AI_HEALTH_CHECK_TIMEOUT_MS`), lâu hơn cả Gateway.
- **Vì sao đáng để ý:** bình thường tầng ngoài nên chờ lâu hơn tầng trong, để tầng gần nguyên nhân nhất kịp báo lỗi trước. Testbed trước refactor làm như vậy.
- **Gây khó (suy luận từ cấu hình, chưa kiểm chứng bằng chạy thật):** giả sử `ai` chậm. Đồng hồ của Gateway bắt đầu sớm hơn đồng hồ của `course-ai`, nên Gateway có thể trả `504` với `details.dependency=gateway-course` **trước** khi `course` kịp ghi lỗi `course-ai`. Người chỉ đọc phản hồi của client sẽ nghi `course`.

### 8.5. Timeout dài và lease của `ai-worker`

- **Là gì:** gọi LLM vốn chậm, nên mỗi lượt gọi được chờ tới **240 giây** (`AI_COMPLETION_TIMEOUT_MS`). Mỗi job được giữ bằng lease **600 giây** (`AI_WORKER_LEASE_MS`), gia hạn trước mỗi lượt. Một job gọi provider tối đa **6 lượt**.
- **Vì sao có:** gọi LLM tốn tiền, và chạy lại job có thể tạo trùng quiz hoặc ghi đè nội dung. Vì vậy job **không bao giờ tự chạy lại**.
- **Gây khó, theo số đo của C3:** provider chậm 30–35 giây vẫn dưới 240 giây, nên **không có lỗi nào**. Job hoàn tất, chỉ là lâu hơn. Dấu vết nằm ở `ai-worker`: lời gọi LLM kéo dài khoảng 32 giây, và message `run-ai-job` nằm lâu ở trạng thái chưa xác nhận. `gateway` và `course` không có triệu chứng; tỉ lệ request lỗi chỉ 0,08%.
- **Triệu chứng đến muộn vì phải chờ có người dùng AI.** Ở lịch mặc định, dấu hiệu đầu tiên hiện sau 275–305 giây; lúc cao điểm sau 70–100 giây. Đó là lý do lỗi C3 được giữ 900 giây, lâu hơn các case khác.

Hai tình huống xấu hơn có trong code nhưng không xảy ra trong run C3:

- **Job kẹt `RUNNING`.** Job chỉ bị đánh `FAILED`/`WORKER_INTERRUPTED` khi command của nó được giao lại *và* lease đã hết. Không có tiến trình quét định kỳ, nên nếu không có lần giao lại, job có thể nằm `RUNNING` mãi.
- **Tài liệu kẹt `PROCESSING`.** Tài liệu quá lease chỉ được nhận lại khi có command trích xuất mới, tối đa 3 lần rồi thành `EXTRACTION_INTERRUPTED`.

Lỗi thật sự của provider hay của `course` trong lúc chạy job được ghi thẳng vào job (`FAILED` kèm mã lỗi), không đi qua retry của consumer.

### 8.6. Outbox giữ thư trong database, broker không thấy

- **Là gì:** relay publish lỗi thì thư nằm lại trong `outbox_messages` và thử lại mãi (lùi tối đa 30 giây).
- **Vì sao có:** không mất command khi RabbitMQ chập chờn, service vẫn chạy.
- **Gây khó:** backlog nằm **trong DB của producer**, metric độ sâu queue ở broker vẫn bằng 0. Chưa có metric đếm thư chờ trong outbox. Người nhìn dashboard RabbitMQ sẽ kết luận "hàng đợi bình thường" trong khi việc nền đang đứng.

### 8.7. Retry trong consumer và queue `.error`

- **Là gì:** handler lỗi được thử lại 5 lần, mỗi lần cách 1 giây, trong lúc đó vẫn **giữ chỗ prefetch**; hết lượt mới vào `.error` và job/batch chuyển `FAILED`.
- **Vì sao có:** lỗi thoáng qua tự khỏi mà không cần người can thiệp.
- **Gây khó:** lỗi cuối cùng đến muộn vài giây. Trong lúc chờ thử lại, message vẫn chiếm một chỗ prefetch, nên các message khác **cùng queue** phải chờ. Queue khác của cùng worker không bị chặn theo cách này, vì mỗi queue có consumer và prefetch riêng (đọc từ code, chưa đo). Worker chưa có log riêng khi xử lý command; lỗi chỉ thấy ở span CONSUMER và log `dependency.failure`. Không có gì tự xử lý lại queue `.error`, nên kích thước của nó là một tín hiệu.

### 8.8. Thời gian lưu giữ và thời gian ân hạn của job dọn media

- **Là gì:** job `MEDIA_UNUSED_CLEANUP` gọi `POST /internal/v1/media/cleanup`. Mỗi lần chạy có ba pha, mỗi pha tối đa 200 media:
  1. **Upload bỏ dở:** media còn `PENDING` sau khi URL upload hết hạn (900 giây) và qua thêm **15 phút ân hạn** thì bị đánh `FAILED`/`UPLOAD_ABANDONED`, object bị xóa.
  2. **Không ai dùng:** media `READY` **không còn usage nào** và cũ hơn **168 giờ** (`retention_hours`) thì bị xóa. Tuổi tính từ lúc media được tạo hoặc cập nhật, không phải từ lúc usage cuối bị gỡ.
  3. **Thumbnail mồ côi:** thumbnail không còn ảnh gốc thì bị xóa.
- **Vì sao có:** dọn rác mà không xóa nhầm tệp vừa upload.
- **Gây khó:** hậu quả có thể xuất hiện sau hàng giờ, hàng ngày, và ở **service khác**, khi dấu vết của nguyên nhân đã trôi khỏi cửa sổ quan sát.

**Chuỗi của C4 theo thiết kế và theo số đo.** Thiết kế ban đầu của C4 dựa đúng vào cơ chế này: MinIO hỏng lúc xác nhận upload → media kẹt `PENDING` → usage không được gắn (mục 8.9) → job dọn coi là upload bỏ dở và xóa tệp. Pilot cho thấy chuỗi này **không lộ ra trong run 48 phút**, vì ba lý do. Trễ 300 ms chỉ làm upload chậm, không làm nó thất bại. Media chỉ bị coi là bỏ dở sau 900 giây cộng 15 phút, tức 30 phút. Và job dọn của workload chạy ở phút 4, trước khi lỗi bắt đầu ở phút 18.

Vì vậy mô tả của C4 đã được sửa theo số đo. Mỗi thao tác MinIO tăng từ khoảng 1 ms lên khoảng 300 ms (`get-object` khoảng 600 ms vì đọc hai lần), kéo `gateway → media` chậm theo. Việc tạo thumbnail ở `media-worker` cũng chậm, và đó là phần nằm ngoài đường request. Triệu chứng đầu tiên hiện sau 100–155 giây ở lịch mặc định vì phải chờ có người upload; lúc cao điểm chỉ 25–35 giây.

### 8.9. Đồng bộ usage markdown chỉ gắn media `READY`

- **Là gì:** khi `course` lưu nội dung bài học có ảnh, `media-worker` so danh sách media trong markdown với sổ usage rồi thêm hoặc xóa phần chênh. Chỉ media đã `READY` mới được gắn usage. Media chưa `READY` bị đếm là thất bại, và job đồng bộ trong `media_background_jobs` thành `PARTIAL_FAILED`. Nhưng command vẫn được coi là **thành công**: không retry, không log. Khi media đó `READY` sau này, **không có lần đồng bộ lại** nào tự chạy.
- **Vì sao có:** không gắn usage cho tệp chưa tải xong hoặc đã lỗi.
- **Gây khó:** nếu media còn `PENDING` lúc command được xử lý, dấu vết duy nhất là một dòng `PARTIAL_FAILED` trong database của `media`. Trace không có span lỗi, log cũng không có gì. Đây là ví dụ về hỏng hóc mà telemetry không thấy. Cơ chế này đọc từ code; báo cáo pilot không ghi nhận lần nào.

### 8.10. Các cơ chế nhỏ khác cần nhớ khi đọc telemetry

| Cơ chế | Hệ quả khi truy vết |
| --- | --- |
| Item thông báo retry tối đa 3 lần, chờ nhân đôi từ 1 giây | Gửi email lỗi cho một phần người nhận thì batch kết thúc `PARTIAL_FAILED` muộn, log không có lỗi rõ |
| Lease run scheduler 120 giây, tối đa 3 lần | Worker chết chỉ lộ ra sau vài phút dưới dạng `RUN_LEASE_EXPIRED` |
| Trace `scheduler → scheduler-worker` không nối; worker tạo trace gốc mỗi lần thăm dò | Không đi được từ thao tác admin tới run; nhiều trace rác |
| Span PRODUCER thuộc process relay, không nhất thiết thuộc service ghi command | `service_name` của span publish có thể là `notification-worker` dù `notification` ghi thư |
| Telemetry đến muộn: log ~2 giây, trace ~2,5 giây, metric ~4–10 giây | Pipeline chờ 10 giây sau khi cửa sổ kết thúc mới coi là đủ dữ liệu |
| Container bị `docker pause` mất lô span ~2 giây cuối của chính nó | Service gốc "im lặng" thay vì phát span lỗi; không suy thời điểm fault từ span cuối |
| Runtime ngừng mà Prometheus vẫn có mẫu của nó thêm ~5 phút, giá trị đứng yên | "Có mẫu" không có nghĩa là còn sống; phải xem bộ đếm CPU có tăng không ([`05-observability.md`](05-observability.md) mục 10.1) |
| Client ngắt kết nối giữa chừng: Gateway hủy lời gọi upstream và ghi `DEPENDENCY_UNAVAILABLE` cho `gateway-<service>` | Lỗi giả ở cạnh Gateway dù upstream không làm gì sai (đọc từ code, chưa đo) |
| Tạo thumbnail khi media gốc chưa `READY`: worker lặng lẽ không làm gì | Thumbnail thiếu mà không có span lỗi |
| Dispatch batch tự gửi lại cho chính mình, không giới hạn số lần | Một batch lỗi kéo dài sinh rất nhiều span CONSUMER cùng loại |
| `/ready` của ba worker dùng RabbitMQ đọc một cờ bật lúc khởi động, không tắt khi mất kênh (đọc từ code) | Worker vẫn báo sẵn sàng dù đang không nhận được message |
| Dữ liệu seed ghi thẳng bằng SQL (id bắt đầu `5eed`) | Không có trace/log/outbox cho các dòng đó |

---

## 9. Phần giữ lại nhưng ít liên quan RCA

ADR-006 (mục 1.3) đóng băng LMS: không thêm nghiệp vụ, chỉ nhận thay đổi phục vụ telemetry, gây lỗi và workload. Các phần dưới đây đã xong và có test. Chúng được **giữ lại** vì gỡ ra tốn công và rủi ro hơn, nhưng báo cáo đồ án **không cần mô tả**:

- Ba cửa đăng nhập riêng cho student/instructor/admin.
- CRUD provider/model/binding của `ai`.
- Avatar người dùng và việc server tự nhận MIME từ nội dung tệp (PR #71).
- Tách API chi tiết khóa học và danh sách bài học (PR #70).
- Giao diện terminal của seeder.
- Export CSV khóa học.

Có một phần đã làm rồi **hủy**: R-18, URL ký có hạn cho media. Route đọc nội dung media hiện công khai, chỉ được bảo vệ bằng UUID khó đoán. Phản hồi có `Cache-Control: public, max-age=300` (`lms/services/media/src/adapters/http/shared/stream-media.ts`), nên trình duyệt có thể giữ nội dung tới 5 phút.

---

## 10. Đọc tiếp

- So sánh với testbed trước refactor (auth, enrollment, submission, grading, Storage Mock, Redis): [03-refactor-v1-to-v2.md](03-refactor-v1-to-v2.md).
- Bảy workflow W1–W7 chạy thế nào trên stack và cách vận hành: [06-stack-and-workflows-guide.md](06-stack-and-workflows-guide.md).
- Tra nhanh tên service, dependency, queue, mã lỗi: [10-naming-cheatsheet.md](10-naming-cheatsheet.md).

---

## Tóm tắt

- Testbed v2 là LMS thu nhỏ để cố ý gây lỗi. Nó có 7 service + 4 worker = 11 `service.name`; worker cùng image, cùng database với service chủ nhưng có tên riêng để RCA phân biệt API với việc nền.
- Hạ tầng: PostgreSQL 17 (6 database, 6 role), RabbitMQ (exchange `lms.commands`, 24 queue), MinIO (5 bucket), Mailpit, LLM provider; observability và lớp gây lỗi (`toxiproxy`, `llm-stub`) tách riêng ở `aiops-platform`, không sửa code LMS.
- Hai bề mặt API: `/api/v1` chỉ Gateway gọi, `/internal/v1` giữa service; mọi request nghiệp vụ vào service đều cần service token do `identity` cấp, kiểm tại chỗ bằng JWKS. Hạn token là 600 giây ở stack thường và 60 giây ở mọi run thí nghiệm.
- Gọi đồng bộ qua `HttpQueryClient`: timeout bắt buộc, cầu dao 3 lỗi/5 giây, không retry, `operation_name` là route template; lỗi quy về `DEPENDENCY_TIMEOUT`/`DEPENDENCY_UNAVAILABLE`.
- Gọi bất đồng bộ qua outbox → relay → RabbitMQ → consumer → inbox; retry 5 lần trong consumer rồi vào `.error`; trace nối nhờ `traceparent` trong envelope và header.
- Bản đồ thiết kế có 27 cạnh (`e01–e29`, bỏ `e03`, `e09`), chia 5 nhóm: HTTP cửa vào, HTTP giữa service, command, xác thực, hạ tầng.
- Cache token/JWKS, cầu dao, timeout dài của AI, outbox, retry consumer và thời gian lưu giữ của job dọn làm triệu chứng xuất hiện muộn hoặc ở service khác. Đây là chất liệu của case RCA.
- Bốn case đã chạy thật: C2 (chậm PostgreSQL của `course`), C3 (LLM chậm), C4 (MinIO chậm), C6 (`identity` đứng im). Số đo khác thiết kế ở hai chỗ lớn: C6 không có khoảng yên lặng cố định 70 giây, và chuỗi "tệp biến mất" của C4 không lộ ra trong run 48 phút.
- `identity` là điểm lỗi chung của lớp xác thực; C5, C6, C7 cùng đặt nguyên nhân ở đó, nhưng chỉ C6 được chạy.

## Câu hỏi tự kiểm tra

1. Worker khác service ở những điểm nào, và vì sao phải tách `service.name`?
<details><summary>Đáp án</summary>

Worker không nhận request nghiệp vụ (chỉ `/health`, `/ready`), nhận việc từ queue (hoặc bảng DB với `scheduler-worker`), chạy cùng image và cùng database với service chủ. Tách tên để RCA biết triệu chứng nằm ở API hay ở việc nền.

</details>

2. `identity` chết thì cái gì hỏng ngay, cái gì hỏng sau, và vì sao?
<details><summary>Đáp án</summary>

Hỏng ngay: đăng nhập, đăng ký, refresh, vì các route này gọi thẳng `identity` (Gateway trả `504` sau 5 giây). Hỏng sau: mọi route khác qua Gateway. Chúng chạy tiếp bằng service token đã cache, và chỉ lỗi khi token hết hạn. Với hạn 60 giây của thí nghiệm, token còn sống 30–60 giây nếu có tải liên tục; với hạn 600 giây là 300–600 giây. Lỗi được ghi ở cạnh `<caller>-identity-token` của bên gọi. Việc kiểm token không hỏng vì JWKS đã cache được dùng không thời hạn.

</details>

3. Trong lúc circuit breaker của `course-media` mở, trace trông thế nào?
<details><summary>Đáp án</summary>

Có span CLIENT `course-media` lỗi `DEPENDENCY_UNAVAILABLE` với `circuit_breaker_open=true`, nhưng không có span SERVER nào của `media`, vì không có lời gọi mạng.

</details>

4. RabbitMQ chết thì command của `course` đi đâu, và dashboard broker cho thấy gì?
<details><summary>Đáp án</summary>

Command nằm lại trong bảng `outbox_messages` của `course_db` và được thử lại mãi. Dashboard broker không thấy backlog vì thư chưa tới broker.

</details>

5. Một command lỗi liên tục trong `media-worker` thì được thử mấy lần và đi đâu?
<details><summary>Đáp án</summary>

Sau 5 lần xử lý, mỗi lần cách 1 giây, message được chép vào `<queue>.error`, `onFault` đặt job sang `FAILED`, rồi ack.

</details>

6. Thiết kế C4 nói "tệp vừa upload biến mất". Run thật cho thấy gì, và vì sao khác?
<details><summary>Đáp án</summary>

Thiết kế: MinIO hỏng lúc xác nhận upload → media kẹt `PENDING` → usage không được gắn (chỉ ghi `PARTIAL_FAILED` trong DB) → job dọn coi là upload bỏ dở và xóa tệp. Run thật chỉ thấy upload chậm và tạo thumbnail chậm. Lý do: trễ 300 ms không làm upload thất bại; media chỉ bị coi bỏ dở sau 900 giây cộng 15 phút; job dọn của workload chạy ở phút 4, trước khi lỗi bắt đầu.

</details>

7. Vì sao `scheduler` không dùng RabbitMQ, và hệ quả cho trace là gì?
<details><summary>Đáp án</summary>

Bảng `background_job_runs` vừa là lịch sử vừa là hàng đợi; tạo run chỉ là một câu `INSERT`, worker nhận bằng lease. Hệ quả: không có `traceparent` đi từ `scheduler` sang `scheduler-worker`, nên hai bên không cùng trace.

</details>

8. Cạnh nào tạo vòng phụ thuộc, và vì sao vòng đó được chấp nhận?
<details><summary>Đáp án</summary>

`course → ai` (`e11`) và `ai-worker → course` (`e27`). Chấp nhận vì `course` chỉ nhận `202` rồi kết thúc, không chờ `ai-worker`; chiều ngược do worker gọi bất đồng bộ và có `service.name` riêng.

</details>

9. Cùng một lỗi C2 (thêm 200 ms vào đường tới PostgreSQL), vì sao có run chỉ chậm mà có run 75–81% request lỗi `504`?
<details><summary>Đáp án</summary>

Vì pool kết nối của `course` chỉ có 10 kết nối. Khi mỗi truy vấn mất khoảng 205 ms, pool phục vụ được khoảng 49 truy vấn mỗi giây. Dưới mức đó hệ thống chỉ chậm. Tải cao điểm (`healthy-spike`, 685 học viên cùng lúc) vượt mức đó, truy vấn xếp hàng không giới hạn thời gian, và Gateway hết 5 giây chờ nên trả `504`.

</details>

10. Thí nghiệm hạ hạn service token xuống 60 giây. Làm vậy có phải là "dàn xếp" cho dễ phát hiện không?
<details><summary>Đáp án</summary>

Đây là một điều chỉnh có thật và phải nói rõ khi báo cáo. Nó rút ngắn thời gian chờ để triệu chứng của C6 kịp lộ ra trong 300 giây lỗi; với hạn 600 giây, token có thể sống 300–600 giây nên lỗi có thể kết thúc trước khi triệu chứng xuất hiện. Nó không đổi cơ chế: vẫn là cache, làm mới ở nền, rồi hết hạn. Điều chỉnh áp cho mọi run, kể cả run khỏe, nên không phải là dấu hiệu riêng giúp nhận ra run có lỗi. Giới hạn: số giây đo được ở C6 không mang thẳng sang hệ thống dùng hạn 600 giây.

</details>
