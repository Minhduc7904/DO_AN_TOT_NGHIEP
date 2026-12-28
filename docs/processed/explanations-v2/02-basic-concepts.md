# Khái niệm nền: những từ cần biết trước khi đọc các file khác

> **File này giải thích gì:** các khái niệm nền xuất hiện khắp đồ án. Nhóm 1–7 nói về backend, hạ tầng và quan sát hệ thống (observability). Nhóm 8 nói về thống kê và học máy, dùng để đọc các bảng kết quả. Mỗi khái niệm có một phép so sánh hoặc ví dụ tính tay, lấy từ chính đồ án khi có thể. Các file khác chỉ nhắc ngắn rồi trỏ về đây.
>
> **Nguồn gốc (canonical):**
>
> - [`../architecture/backend-microservice-testbed-blueprint-v2.md`](../architecture/backend-microservice-testbed-blueprint-v2.md)
> - [`../architecture/service-catalogue-and-topology-v2.md`](../architecture/service-catalogue-and-topology-v2.md)
> - [`../architecture/dependency-resilience-policy-v2.md`](../architecture/dependency-resilience-policy-v2.md)
> - [`../architecture/http-and-event-contracts-v2.md`](../architecture/http-and-event-contracts-v2.md)
> - [`../../../lms/packages/observability/README.md`](../../../lms/packages/observability/README.md)
> - Nhóm 8: [`../architecture/evaluation-protocol-v1.md`](../architecture/evaluation-protocol-v1.md), [`../architecture/final-test-preregistration-v1.md`](../architecture/final-test-preregistration-v1.md), [`../architecture/final-test-detection-report-v1.md`](../architecture/final-test-detection-report-v1.md), [`../architecture/final-test-rca-report-v1.md`](../architecture/final-test-rca-report-v1.md), [`../architecture/workload-realism-report-v1.md`](../architecture/workload-realism-report-v1.md); code trong `aiops-platform/training/src/aiops_training/` và `aiops-platform/load/tools/`
> - Cách giải thích tận dụng từ folder cũ [`../weekly-explanations/`](../weekly-explanations/) (tuần 5–10, viết cho testbed v1).
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng; khi tài liệu gốc mâu thuẫn nhau thì ADR-007, ADR-006 và plan-v0.4 được ưu tiên.
>
> **Trạng thái:** soát lại 28/12/2026 với code và cấu hình trên `main` (`1385e19`). Số kết quả ở Nhóm 8 lấy từ 22 lần chạy thi thật ngày 02–03/12/2026.

---

## Cách đọc file này

Không cần đọc một mạch. Khái niệm được chia thành 8 nhóm, đi từ "hệ thống được xây thế nào", qua "làm sao nhìn được bên trong nó", tới "làm sao biết một con số kết quả có đáng tin không":

| Nhóm | Khái niệm | Khi nào cần |
| --- | --- | --- |
| 1. Hệ thống được chia nhỏ | microservice, service, worker, API, request/response, HTTP status, gateway | Đọc kiến trúc testbed |
| 2. Nơi lưu dữ liệu | database, PostgreSQL, logical DB, migration, object storage (MinIO) | Đọc kiến trúc, case lỗi |
| 3. Gửi việc cho nhau | đồng bộ/bất đồng bộ, queue, RabbitMQ, command, outbox/inbox | Đọc W2, W4, W5, W6, W7 |
| 4. Khi có trục trặc | timeout, retry, circuit breaker | Đọc case lỗi và RCA |
| 5. Ai được làm gì | token, JWT, JWKS, service token, scope | Đọc W1 và case C6 |
| 6. Nhìn vào bên trong | telemetry, trace, span, metric, log, label, OpenTelemetry, Collector, Prometheus, Tempo, Loki, Grafana | Đọc observability và AI/RCA |
| 7. Chạy và thử | Docker, image, container, Compose, volume, port, k6, seed | Đọc hướng dẫn dựng stack |
| 8. Thống kê và học máy | trung vị, p95, MAD, robust z, Isolation Forest, precision/recall, Top-1/MRR, bootstrap, McNemar, Holm, KS/JSD, đăng ký trước | Đọc file 07, 08 và 12–21, mọi bảng kết quả |

---

# Nhóm 1 — Hệ thống được chia nhỏ

## 1.1. Microservice: một công ty chia thành nhiều phòng ban

Một ứng dụng nhỏ thường được viết thành **một khối** (monolith): mọi chức năng nằm chung một chương trình, chung một database. Khi ứng dụng lớn lên, người ta tách nó thành **nhiều chương trình nhỏ**, mỗi chương trình lo một mảng việc và tự giữ dữ liệu của mình. Mỗi chương trình nhỏ đó là một **service**, và kiểu kiến trúc này gọi là **microservice**.

Hình dung một công ty:

| Công ty | Hệ thống microservice |
| --- | --- |
| Phòng nhân sự, phòng đào tạo, phòng hành chính… | Các service `identity`, `course`, `media`… |
| Mỗi phòng có tủ hồ sơ riêng, phòng khác không tự ý mở | Mỗi service có database riêng, service khác không đọc trực tiếp |
| Muốn hỏi phòng khác thì gọi điện hoặc gửi công văn | Muốn lấy dữ liệu của service khác thì gọi API của nó |
| Lễ tân ở cửa đón khách rồi chỉ đường | `gateway` nhận mọi request từ bên ngoài rồi chuyển vào đúng service |

**Vì sao đồ án cần microservice?** Đề tài là "tìm nguyên nhân sự cố trong hệ thống microservice". Khi một phòng ban làm chậm, các phòng khác phải chờ theo, và khách thấy "cả công ty chậm". Câu hỏi khó là **phòng nào gây ra**. Đó chính là bài toán RCA (Root Cause Analysis, phân tích nguyên nhân gốc) mà đồ án giải.

## 1.2. Service và worker: quầy giao dịch và phòng xử lý phía sau

Trong testbed v2 có hai kiểu chương trình:

- **Service**: có "quầy giao dịch" (API) để nhận request và trả lời ngay. Ví dụ `course` nhận yêu cầu "tạo khóa học" và trả về khóa học vừa tạo.
- **Worker**: không có quầy, ngồi "phòng phía sau" nhận việc rồi làm dần. Ví dụ `media-worker` nhận việc "tạo ảnh thumbnail cho file vừa upload". Ba worker nhận việc từ hàng đợi RabbitMQ (mục 3.2). Riêng `scheduler-worker` không dùng hàng đợi: cứ vài giây nó tự nhìn vào database xem có job nào tới giờ.

Mỗi worker chạy **cùng mã nguồn (cùng image)** với service chủ của nó, chỉ khởi động ở chế độ khác: `media` có `media-worker`, `notification` có `notification-worker`, `scheduler` có `scheduler-worker`, `ai` có `ai-worker`. Tổng cộng có **7 service + 4 worker = 11 chương trình đang chạy**, gọi chung là **11 runtime**.

Vì sao tách worker? Có những việc lâu (gửi 500 email, gọi AI soạn bài mất cả phút). Nếu bắt người dùng đứng chờ ở quầy thì request sẽ quá hạn. Tách ra worker thì quầy trả lời ngay "đã nhận việc", còn worker làm dần ở phía sau.

## 1.3. API, request, response, endpoint

- **API** là "cửa sổ giao dịch" mà một service mở ra cho người khác dùng.
- **Request** là "tờ yêu cầu" gửi vào cửa đó, **response** là "tờ trả lời".
- **Endpoint** là **một ô cửa cụ thể**, gồm *phương thức* và *đường dẫn*, ví dụ `POST /api/v1/courses` (tạo khóa học) hay `GET /api/v1/courses` (xem danh sách khóa học).

Phương thức hay gặp:

| Phương thức | Nghĩa | Ví dụ trong testbed |
| --- | --- | --- |
| `GET` | Lấy dữ liệu, không thay đổi gì | `GET /api/v1/auth/me` (xem thông tin tài khoản đang đăng nhập) |
| `POST` | Tạo mới hoặc ra lệnh | `POST /api/v1/auth/student/login` (đăng nhập) |
| `PUT` / `PATCH` | Sửa | sửa bài học, sắp xếp thứ tự bài học |
| `DELETE` | Xóa | xóa khóa học |

Testbed có **hai mặt API** tách bạch:

- `/api/v1/...`: **mặt công khai**, người dùng (qua `gateway`) gọi.
- `/internal/v1/...`: **mặt nội bộ**, chỉ các service gọi nhau, phải có service token (mục 5.3).

## 1.4. HTTP status code: con dấu trên tờ trả lời

Mỗi response có một **mã trạng thái** (status code) ba chữ số. Chỉ cần nhớ nhóm đầu:

| Nhóm | Nghĩa | Mã hay gặp trong testbed |
| --- | --- | --- |
| `2xx` | Thành công | `200` OK, `201` đã tạo, `202` đã nhận việc (làm sau) |
| `4xx` | **Người gọi** sai | `400` dữ liệu sai, `401` chưa đăng nhập/token sai, `403` không đủ quyền, `404` không tìm thấy, `409` xung đột (ví dụ email đã tồn tại) |
| `5xx` | **Bên trả lời** gặp sự cố | `503` `DEPENDENCY_UNAVAILABLE` (một dịch vụ phụ thuộc không dùng được), `504` `DEPENDENCY_TIMEOUT` (dịch vụ phụ thuộc trả lời quá hạn) |

Điểm quan trọng cho RCA: **`4xx` thường là lỗi nghiệp vụ bình thường** (ví dụ học viên nhập sai mật khẩu), không phải sự cố hệ thống. **`5xx` mới là dấu hiệu sự cố.** RCA engine phải phân biệt hai loại này, nếu không sẽ báo động giả.

## 1.5. Gateway: lễ tân ở cửa

`gateway` là **cửa vào duy nhất** từ bên ngoài. Nó:

1. nhận request của người dùng (cổng `3000`);
2. kiểm tra token đăng nhập (người dùng là ai, vai trò gì);
3. chuyển request tới đúng service bên trong (`identity`, `course`, `media`…);
4. trả lời của service được chuyển nguyên vẹn lại cho người dùng.

Vì mọi request của người dùng đều đi qua `gateway`, đây là nơi **dễ thấy triệu chứng nhất** khi có sự cố ("trang web báo lỗi 504"). Nhưng trong đồ án, không case lỗi nào có **nguyên nhân** nằm ở `gateway`. Vì vậy khi đánh giá RCA, `gateway` **không nằm trong danh sách nghi phạm** (gọi là *candidate set*, gồm 10 runtime còn lại).

---

# Nhóm 2 — Nơi lưu dữ liệu

## 2.1. Database, PostgreSQL và "logical DB": một tòa chung cư

**Database** (cơ sở dữ liệu) là nơi lưu dữ liệu lâu dài: tài khoản, khóa học, bài học, điểm số… Testbed dùng **PostgreSQL 17**.

Testbed chỉ chạy **một** máy chủ PostgreSQL (một container), nhưng bên trong chia thành **6 database riêng** (gọi là *logical DB*): `identity_db`, `course_db`, `media_db`, `notification_db`, `scheduler_db`, `ai_db`.

Hình dung **một tòa chung cư**:

- Tòa nhà = một máy chủ PostgreSQL.
- Mỗi căn hộ = một logical DB.
- Mỗi căn có **chìa khóa riêng** (mỗi DB một tài khoản đăng nhập riêng, ví dụ `course_user`). `course` không có chìa vào căn của `identity`.

Vì sao làm vậy? Để giữ đúng nguyên tắc "mỗi phòng ban một tủ hồ sơ" mà vẫn tiết kiệm máy. Hệ quả cho RCA: nếu **cả tòa nhà** bị chậm (ổ đĩa, CPU của máy chủ PostgreSQL), mọi service đều thấy DB chậm cùng lúc. Đây là kiểu "dùng chung tài nguyên" mà RCA phải cẩn thận khi kết luận.

`gateway` là service duy nhất **không có database**. Worker dùng chung DB với service chủ (ví dụ `media-worker` dùng `media_db`).

## 2.2. Migration: bản vẽ sửa nhà có đánh số

**Migration** là các file mô tả "thay đổi cấu trúc bảng" (thêm bảng, thêm cột…), đánh số theo thứ tự. Khi một service khởi động, nó chạy `prisma migrate deploy` để áp các migration chưa áp. Nhờ vậy một database trống được dựng đúng cấu trúc mà không ai phải gõ tay.

`Prisma` là thư viện mà các service dùng để làm việc với PostgreSQL.

## 2.3. Object storage (MinIO): kho chứa đồ có mã phiếu

File (ảnh, video, PDF, tài liệu) không lưu trong PostgreSQL mà trong **object storage**. Testbed dùng **MinIO** (giống dịch vụ Amazon S3 nhưng chạy cục bộ). MinIO chia thành 5 "ngăn" (bucket): `images`, `videos`, `documents`, `audios`, `other`.

Hình dung **kho gửi đồ**: bạn gửi đồ, nhận một mã phiếu; muốn lấy lại thì đưa mã phiếu. Service `media` giữ "sổ ghi chép" (trong `media_db`) cho biết mã nào ứng với file nào, của ai, đang được bài học nào dùng.

Điểm đặc biệt: khi upload file lớn, người dùng **gửi file thẳng vào MinIO** qua một đường dẫn tạm do `media` cấp. Nội dung file không đi qua `media`; service này chỉ kiểm lại sau khi file đã vào kho. Luồng W4 và traffic thí nghiệm dùng cách này. (`media` vẫn có thêm một cửa nhận file nhỏ trực tiếp.)

---

# Nhóm 3 — Gửi việc cho nhau

## 3.1. Đồng bộ và bất đồng bộ: gọi điện và gửi thư

Có hai cách để service A nhờ service B làm việc:

| | Đồng bộ (synchronous) | Bất đồng bộ (asynchronous) |
| --- | --- | --- |
| So sánh | **Gọi điện**: A gọi, đứng chờ B trả lời rồi mới làm tiếp | **Gửi thư**: A bỏ thư vào hòm, làm việc khác; B đọc thư và làm khi rảnh |
| Trong testbed | Gọi HTTP, ví dụ `course` hỏi `ai` "tạo job AI cho bài học này" | Gửi **command** qua RabbitMQ, ví dụ `notification` giao cho `notification-worker` "gửi đợt thông báo này" |
| Ưu điểm | Biết kết quả ngay | Không bắt người dùng chờ; B tạm hỏng thì thư vẫn nằm đợi |
| Nhược điểm | B chậm thì A chậm theo | Lỗi xảy ra **muộn và ở chỗ khác**, khó truy vết hơn |

Trong sơ đồ của bộ tài liệu này, `→` là gọi đồng bộ, `⇒` là gửi command bất đồng bộ.

Nhược điểm của cách bất đồng bộ chính là lý do đồ án quan tâm: khi lỗi xảy ra trong worker, người dùng đã nhận "OK" từ lâu. Triệu chứng hiện ra ở nơi khác, vào lúc khác. Truy vết thủ công vì thế tốn công hơn.

## 3.2. Queue và RabbitMQ: bưu điện

**Queue** (hàng đợi) là "hòm thư" giữ các message (thư) theo thứ tự cho tới khi có người lấy ra xử lý. **RabbitMQ** là phần mềm "bưu điện" quản lý các hòm thư đó.

Cách testbed dùng RabbitMQ:

- Mọi command được gửi tới một "bưu cục" chung tên `lms.commands` (gọi là *exchange*).
- Bưu cục chia thư vào đúng **hòm của worker nhận**, ví dụ hòm `notification-worker--snapshot-notification-batch-v1`. Tên hòm bắt đầu bằng tên worker sở hữu nó.
- Mỗi hòm có thêm một **hòm "thư lỗi"** cùng tên kèm đuôi `.error`. Thư xử lý thất bại nhiều lần sẽ bị chuyển sang đây để người vận hành xem, thay vì mất đi hoặc chặn cả hàng.
- Worker xử lý một thư bị lỗi thì làm lại sau 1 giây. Mỗi thư được xử lý **tối đa 5 lần, tính cả lần đầu**; vẫn lỗi thì chuyển sang `.error`.

RabbitMQ là "bưu điện", **không phải kho lưu trữ**: thư đã xử lý xong là biến mất.

## 3.3. Command: một yêu cầu "hãy làm việc này"

Testbed v2 gửi **command** (mệnh lệnh), không gửi *event* (thông báo "việc đã xảy ra"). Mỗi command có tên và một queue riêng của worker nhận, ví dụ `media.thumbnail.generate` (queue `media-worker--generate-media-thumbnail-v1`), `notification.batch.snapshot` (queue `notification-worker--snapshot-notification-batch-v1`) hay `ai.job.run` (queue `ai-worker--run-ai-job-v1`). Danh sách đầy đủ ở `lms/contracts/src/commands/`. Mỗi command đi kèm một "phong bì" (envelope) chứa:

- mã message duy nhất;
- ai gửi (service, phiên bản);
- `traceparent`: "số hồ sơ" để nối trace của người gửi với trace của người nhận (mục 6.3). Nhờ trường này, trace **không bị đứt** khi đi qua RabbitMQ.

## 3.4. Outbox và inbox: sổ thư đi và sổ thư đến

Có một vấn đề tinh tế: service vừa phải **lưu dữ liệu vào DB** vừa phải **gửi command vào RabbitMQ**. Nếu lưu DB xong mà gửi thư thất bại (RabbitMQ đang hỏng), dữ liệu và thư sẽ lệch nhau.

Cách giải quyết là **outbox** ("sổ thư đi"):

```text
1. Service ghi dữ liệu + ghi "thư cần gửi" vào bảng outbox  ← cùng một lần lưu, hoặc cả hai, hoặc không gì cả
2. Một vòng lặp chạy nền (relay) đọc sổ thư đi, gửi thư vào RabbitMQ
3. Gửi được → đánh dấu đã gửi; gửi lỗi → hẹn thử lại sau
```

Nhờ vậy request của người dùng **không bao giờ báo lỗi chỉ vì RabbitMQ đang hỏng**: thư vẫn nằm trong sổ, khi RabbitMQ sống lại sẽ được gửi.

Phía nhận có **inbox** ("sổ thư đến"): worker ghi lại mã của mọi thư đã xử lý. Nếu bưu điện lỡ giao **trùng** một thư, worker nhìn sổ thấy đã làm rồi thì bỏ qua. Tính chất "xử lý lặp lại không bị trùng" này rất quan trọng, vì RabbitMQ không cam kết mỗi thư chỉ giao đúng một lần.

---

# Nhóm 4 — Khi có trục trặc

## 4.1. Timeout: chờ tối đa bao lâu

**Timeout** là thời gian chờ tối đa khi gọi một dịch vụ khác. Quá thời gian đó thì bỏ cuộc và báo lỗi `DEPENDENCY_TIMEOUT` (`504`).

Không đặt timeout thì một dịch vụ treo sẽ kéo **mọi** request đang chờ nó treo theo, giống một cuộc gọi không ai nghe mà bạn cứ cầm máy mãi. Trong testbed, mỗi cạnh gọi HTTP nội bộ có biến timeout riêng, ví dụ `AI_COURSE_TIMEOUT_MS` (5 giây) cho `ai-worker` gọi `course`. `gateway` dùng chung một mức cho mọi service phía sau: `GATEWAY_UPSTREAM_TIMEOUT_MS`, 5 giây khi chạy bằng Compose.

## 4.2. Retry: gọi lại

**Retry** là tự động gọi lại khi lần trước lỗi. Nghe thì có lợi, nhưng nếu dịch vụ đang quá tải thì retry làm nó **quá tải thêm**, và làm dữ liệu quan sát bị "nhân bản" khó đọc. Vì vậy:

- **Gọi HTTP giữa các service: không retry.** Lỗi một lần là báo lỗi ngay.
- **Worker xử lý command: có retry** (tối đa 5 lần xử lý, cách 1 giây), vì việc chạy nền không có người đứng chờ.
- **Relay của outbox: thử lại** cho tới khi gửi được.

## 4.3. Circuit breaker: cầu dao tự ngắt

**Circuit breaker** giống **cầu dao điện**: khi dịch vụ đích lỗi liên tục (mặc định 3 lần liên tiếp), "cầu dao" **ngắt**. Tính là lỗi: mất kết nối, quá hạn chờ, hoặc trả mã `5xx`; mã `4xx` không tính. Trong một khoảng thời gian (mặc định 5 giây), mọi lời gọi tới dịch vụ đó bị từ chối ngay tại chỗ (`503`), không gọi thật. Hết khoảng đó, cho **một** lời gọi thử; thử được thì đóng cầu dao lại, thử hỏng thì ngắt thêm 5 giây.

Lợi ích: không dồn thêm tải vào dịch vụ đang ốm, và người dùng nhận lỗi nhanh thay vì chờ timeout.

**Hệ quả quan trọng cho RCA:** khi cầu dao ngắt, request **không đi tới** dịch vụ đích, nên trong trace **không có span nào của dịch vụ đích**. Người truy vết thủ công nhìn trace sẽ thấy lỗi "ở bên gọi" và dễ kết luận sai. Span lúc đó có thuộc tính `circuit_breaker_open=true`, là manh mối cần biết để đọc.

---

# Nhóm 5 — Ai được làm gì

## 5.1. Token và JWT: thẻ ra vào có hạn

Khi đăng nhập thành công, `identity` cấp cho người dùng một **access token**, giống **thẻ ra vào tòa nhà**: trên thẻ ghi bạn là ai, vai trò gì, hết hạn lúc nào. Mỗi lần gọi API, người dùng đưa thẻ trong header `Authorization: Bearer <token>`.

Token trong testbed là **JWT** (JSON Web Token): một chuỗi chứa thông tin + **chữ ký** của `identity`. Chữ ký giúp bất kỳ ai cũng kiểm tra được thẻ là thật mà **không cần hỏi lại `identity`**.

- Token người dùng sống 3600 giây (1 giờ). Kèm theo là **refresh token** (24 giờ) để đổi lấy token mới mà không phải đăng nhập lại; mỗi lần đổi, refresh token cũ bị hủy (xoay vòng).
- Có **ba cửa đăng nhập** riêng: `/api/v1/auth/student/login`, `/api/v1/auth/instructor/login`, `/api/v1/auth/admin/login`.
- Chữ ký dùng thuật toán **EdDSA** (khóa Ed25519): `identity` giữ khóa bí mật để ký, mọi người dùng khóa công khai để kiểm tra.

## 5.2. JWKS: bảng mẫu chữ ký công khai

Để kiểm tra chữ ký, các service cần **khóa công khai** của `identity`. `identity` công bố khóa đó ở endpoint `GET /.well-known/jwks.json` (**JWKS** = JSON Web Key Set, "bộ khóa công khai").

Mỗi service nhận request (trừ chính `identity`) tải JWKS về và **giữ trong bộ nhớ đệm 5 phút** (cache), không hỏi lại mỗi request. Nếu không tải được bản mới, service tiếp tục dùng bản cũ đang có. Vì vậy `identity` chết không làm hỏng việc *kiểm* thẻ; nó chỉ làm hỏng việc *xin* thẻ mới.

## 5.3. Service token: thẻ nhân viên giữa các phòng ban

Không chỉ người dùng mà **các service gọi nhau cũng phải trình thẻ**. Mỗi service có một tài khoản dịch vụ (client id + secret, ví dụ `COURSE_CLIENT_SECRET`), dùng để xin `identity` cấp **service token** qua `POST /internal/v1/auth/service-token`.

- Service token sống mặc định **600 giây** (`IDENTITY_SERVICE_TOKEN_TTL_SECONDS=600`). Riêng **stack thí nghiệm rút xuống 60 giây** (`aiops-platform/faults/compose.faults.yaml`), áp cho mọi run khỏe lẫn lỗi, để khỏi phải chờ 10 phút mới thấy lỗi.
- Service tự **làm mới token ở nền** khi đã dùng được 50% thời hạn (sau 300 giây, hoặc 30 giây ở stack thí nghiệm).
- Nếu xin token mới bị lỗi, service **tạm dùng token cũ còn hạn**.
- Token có **scope** (phạm vi quyền), ví dụ `media:cleanup` cho phép `scheduler-worker` gọi job dọn media. Gọi sai scope thì bị `403`.

**Vì sao đây là "điểm lỗi chung có chủ đích" (ADR-004)?** Mọi cạnh nội bộ đều cần token do `identity` cấp. Khi `identity` chết, có hai kiểu lỗi:

- Request phải đi thẳng vào `identity` (đăng nhập, xem hồ sơ) lỗi **ngay**.
- Các lời gọi giữa những service khác **chưa lỗi ngay** vì còn token cũ. Chúng lần lượt lỗi khi token hết hạn, mỗi service một thời điểm. Lỗi hiện ở bước xin token của bên gọi, ví dụ dependency tên `gateway-identity-token` hay `ai-worker-identity-token`.

Kiểu thứ hai tạo ra triệu chứng **muộn**, **rải rác** và **ở nhiều chỗ**. Đây là case **C6** của đồ án. Khi làm thí nghiệm, C6 được tạo bằng cách đóng băng container `identity` trong 300 giây (`docker pause`).

---

# Nhóm 6 — Nhìn vào bên trong hệ thống

## 6.1. Observability và telemetry: camera gắn trong hệ thống

**Observability** (khả năng quan sát) là mức độ ta hiểu được bên trong hệ thống chỉ bằng dữ liệu nó phát ra. Dữ liệu đó gọi là **telemetry**. RCA engine của đồ án **không đọc code, không vào tận máy**: nó chỉ "nhìn" được hệ thống qua telemetry. Telemetry thiếu hay sai thì AI cũng mù.

Có ba loại telemetry, giống ba loại thiết bị theo dõi bệnh nhân:

| Loại       | So sánh                                    | Trả lời câu hỏi                               |
| ---------- | ------------------------------------------ | --------------------------------------------- |
| **Metric** | Máy đo nhịp tim: con số theo thời gian     | "Có gì bất thường không? Từ lúc nào?"         |
| **Trace**  | Camera theo dõi hành trình **một** request | "Request này đi qua đâu, chặng nào chậm/lỗi?" |
| **Log**    | Sổ nhật ký: từng dòng ghi chép             | "Chính xác đã xảy ra chuyện gì?"              |

## 6.2. Trace và span: hành trình và từng chặng

Một **trace** là toàn bộ hành trình của một request. Nó gồm nhiều **span**, mỗi span là **một chặng công việc** có thời điểm bắt đầu, độ dài và trạng thái (thành công/lỗi). Span lồng vào nhau thành cây:

```text
POST /api/v1/*path                                              [gateway]   SERVER
 └─ gateway-course POST                                         [gateway]   CLIENT
     └─ POST /api/v1/courses/:course_id/lessons/:lesson_id/ai-jobs  [course] SERVER
         ├─ course-postgres lesson.find-in-course               [course]    CLIENT
         └─ course-ai POST /internal/v1/ai/jobs                 [course]    CLIENT
             └─ POST /internal/v1/ai/jobs                       [ai]        SERVER
                 └─ lms.commands publish ai.job.run             [ai]        PRODUCER
                     └─ ai-worker--run-ai-job-v1 process        [ai-worker] CONSUMER
```

(Đây là phần đầu của một trace thật chụp ngày 17/11/2026, đã lược bớt span; trace đầy đủ ở hướng dẫn W6. Span gốc của gateway luôn tên `/api/v1/*path` vì gateway chỉ chuyển tiếp mọi đường dẫn.)

Bốn **loại span** (span kind) cần biết:

| Loại | Nghĩa | Ví dụ |
| --- | --- | --- |
| `SERVER` | "Tôi đang **nhận** một request" | span của `course` khi nhận `POST /api/v1/courses` |
| `CLIENT` | "Tôi đang **gọi** ra ngoài" (service khác, DB, MinIO, SMTP, LLM) | `course-postgres course.find-by-id` |
| `PRODUCER` | "Tôi đang **gửi** command vào RabbitMQ" | `lms.commands publish …` |
| `CONSUMER` | "Tôi đang **xử lý** command lấy từ RabbitMQ" | span của `notification-worker` khi gửi đợt thông báo |

Mỗi trace có một **`trace_id`** (32 ký tự hex), mỗi span có **`span_id`** (16 ký tự hex). Đây là "sợi chỉ" nối dữ liệu: một dòng log có `trace_id` thì tìm ra được trace tương ứng.

## 6.3. Trace context: số hồ sơ đi theo request

Để các service ghép span vào **cùng một** trace, "số hồ sơ" phải được chuyển theo request. Chuẩn W3C quy định số hồ sơ nằm trong header **`traceparent`**. Gọi HTTP thì `traceparent` nằm trong header của request; gửi command thì `traceparent` nằm trong header của message và trong phong bì command (mục 3.3).

Nếu một bước quên chuyển số hồ sơ, trace **bị đứt làm hai**. Người truy vết sẽ không thấy được mối liên hệ nhân quả giữa hai nửa.

## 6.4. Metric và label: bảng số liệu có nhiều cột phân loại

Một **metric** là một con số được đếm hoặc đo liên tục, ví dụ "số request", "thời gian xử lý". Mỗi metric có các **label** (nhãn) để chia nhóm, ví dụ:

```text
lms_dependency_request_count_total{
  service_name="course",                 ← ai gọi
  dependency_identity="course-postgres", ← gọi tới đâu
  operation_name="course.find-by-id",    ← thao tác gì
  status="ok"                            ← kết quả
} = 1532
```

Ba nhóm metric chính của testbed:

- **RED** của mỗi runtime: **R**ate (số request), **E**rrors (số lỗi), **D**uration (thời gian xử lý): `http_server_request_count`, `http_server_request_duration`, …
- **Dependency** của mỗi cạnh gọi ra ngoài: `lms_dependency_request_count`, `lms_dependency_error_count`, `lms_dependency_duration`.
- **Hàng đợi RabbitMQ**: số thư đang chờ trong từng queue, số consumer.

**Quy tắc vàng: label không được chứa ID.** Mỗi giá trị khác nhau của label tạo thêm **một dãy số liệu riêng**. Nếu label chứa mã người dùng hay mã khóa học thì mỗi người, mỗi khóa học sinh ra một dãy, và Prometheus phình to tới mức chậm hoặc sập. Hiện tượng "nhãn có quá nhiều giá trị khác nhau" này gọi là **high cardinality**. Vì vậy `operation_name` dùng **mẫu đường dẫn** như `GET /internal/v1/students/:studentId`, chứ không dùng đường dẫn thật chứa mã học viên. Đây là một lỗi đã được sửa ngày 17/11/2026 trong Gate R.

## 6.5. Log có cấu trúc

Mỗi runtime ghi log dạng **JSON một dòng**, các trường có tên cố định, ví dụ:

```json
{"timestamp":"2026-11-17T07:05:45.060Z","level":"INFO","message":"HTTP POST /internal/v1/auth/service-token 200",
 "service.name":"identity","trace_id":"f91aef06ac5e89a0a7b6b7e56c93c0ce","span_id":"3f2f87eae8e776de",
 "event":"http.server.request","http_route":"/internal/v1/auth/service-token","http_status_code":200}
```

"Có cấu trúc" nghĩa là máy đọc và lọc được theo từng trường. Log lỗi khi gọi ra ngoài có `event="dependency.failure"`, kèm `dependency_identity` và `error_type`. Mật khẩu, token và thông tin cá nhân bị che trước khi ghi.

## 6.6. Bộ công cụ quan sát: OpenTelemetry, Collector, Prometheus, Tempo, Loki, Grafana

```text
11 runtime LMS (mỗi runtime có OpenTelemetry SDK bên trong)
        │  gửi trace + metric + log qua giao thức OTLP (HTTP, cổng 4318)
        ▼
OTel Collector  ── trạm trung chuyển, phân loại và chuyển tiếp
        │
        ├── metric ──► Prometheus  (kho số liệu theo thời gian, cổng 9090)
        ├── trace  ──► Tempo       (kho trace, cổng 3200)
        └── log    ──► Loki        (kho log, cổng 3100)
                         ▲
Grafana (cổng 3008) ─────┘  màn hình xem cả ba kho, nhảy qua lại giữa log ↔ trace ↔ metric
```

| Công cụ | Vai trò, so sánh |
| --- | --- |
| **OpenTelemetry (OTel)** | "Tiêu chuẩn chung + bộ thư viện" để code phát ra trace/metric/log theo một định dạng thống nhất |
| **OTel Collector** | "Trạm bưu chính trung chuyển": nhận mọi telemetry, lọc, gắn thêm thông tin, chuyển tới đúng kho |
| **Prometheus** | Kho lưu **metric**, truy vấn bằng ngôn ngữ PromQL |
| **Tempo** | Kho lưu **trace**, tìm theo `trace_id` hoặc truy vấn TraceQL |
| **Loki** | Kho lưu **log**, truy vấn bằng LogQL; chỉ đánh chỉ mục theo `service_name` |
| **Grafana** | "Màn hình điều khiển": vẽ biểu đồ, xem trace, đọc log, có liên kết nhảy từ log sang trace |

Bộ công cụ này nằm ở `aiops-platform/observability/`, **tách riêng** khỏi LMS. LMS chỉ biết "gửi telemetry tới `otel-collector:4318`".

---

# Nhóm 7 — Chạy và thử

## 7.1. Docker, image, container, volume, port

| Khái niệm | So sánh | Trong testbed |
| --- | --- | --- |
| **Image** | "Hộp cơm đóng gói sẵn": chương trình + mọi thứ nó cần | `aiops-lms-course`, `postgres:17.6-alpine` |
| **Container** | "Hộp cơm đang được hâm nóng và ăn": một bản đang chạy của image | container `course`, container `postgres` |
| **Volume** | "Tủ lạnh" giữ dữ liệu khi container bị xóa | volume lưu dữ liệu PostgreSQL, Tempo, Loki… |
| **Port** | "Số cửa" để đi vào container từ máy của bạn | `3000` gateway, `3008` Grafana, `8025` Mailpit |
| **Docker** | Phần mềm chạy container | Docker Engine trên máy |

`docker compose ... down --volumes` **đổ hết tủ lạnh**: xóa sạch dữ liệu để bắt đầu lại từ đầu. Chỉ dùng khi chắc chắn không cần giữ dữ liệu.

## 7.2. Docker Compose: bản nhạc cho cả dàn nhạc

**Docker Compose** đọc một file YAML mô tả **nhiều container cùng lúc**: container nào, chạy image nào, biến môi trường nào, phụ thuộc container nào, khi nào coi là "khỏe" (healthcheck). Một lệnh `docker compose up` dựng cả dàn.

Testbed có ba file Compose chính, cộng một file "ghép thêm" chỉ dùng khi làm thí nghiệm:

- `docker-compose/compose.yaml`: chỉ LMS (11 runtime + PostgreSQL, RabbitMQ, MinIO, Mailpit).
- `aiops-platform/observability/compose.yaml`: chỉ bộ quan sát.
- `docker-compose/compose.full.yaml`: **ghép cả hai**. Đây là file dùng khi muốn xem trace/metric/log, tổng cộng 21 thành phần (20 chạy liên tục, còn `minio-init` tạo xong các ngăn chứa file rồi tự thoát).
- `aiops-platform/faults/compose.faults.yaml`: **lớp gây lỗi**, ghép **sau** `compose.full.yaml` bằng thêm một `-f`. Nó thêm `toxiproxy` (proxy chèn trễ vào đường nối tới PostgreSQL và MinIO) và `llm-stub` (nhà cung cấp AI giả, chỉnh được độ trễ), nâng stack lên 23 thành phần. Hình dung như lắp thêm "van điều chỉnh" vào vài đường ống có sẵn mà không sửa máy. Mọi run thí nghiệm, kể cả run khỏe, đều chạy với lớp này, để hai loại run chỉ khác nhau ở chỗ van có vặn hay không. Cách dùng ở [`06-stack-and-workflows-guide.md`](06-stack-and-workflows-guide.md) phần J.

## 7.3. Biến môi trường và file `.env`

Mỗi container đọc cấu hình từ **biến môi trường**, ví dụ `IDENTITY_SERVICE_TOKEN_TTL_SECONDS=600`. Các giá trị mặc định cho máy cá nhân nằm trong `docker-compose/.env.example`; bạn chép thành `.env` để dùng. Mật khẩu trong đó chỉ dùng thử ở máy, không phải bí mật thật.

## 7.4. Seed, workload và k6

- **Seed** là nạp sẵn dữ liệu mẫu vào database (tài khoản, khóa học…) để hệ thống "có gì mà chạy". Testbed tự tạo 3 tài khoản mẫu khi khởi động (`admin@example.test`, `instructor@example.test`, `student@example.test`, mật khẩu `example-password`), và có công cụ seeder nạp dữ liệu số lượng lớn.
- **Workload** là traffic giả lập người dùng đang dùng hệ thống. Không có workload thì "camera không quay được gì".
- **k6** là công cụ viết script đóng vai nhiều người dùng gửi request. Nhóm chạy k6 bằng image Docker nên máy không cần cài. Có hai kiểu kịch bản:
  - *Mức 1*: mỗi luồng W1–W7 là một chuỗi thao tác cố định. Dùng để thử nhanh xem stack có chạy không.
  - *Workload của thí nghiệm*: phần học viên **phát lại phiên học thật** lấy từ log Moodle (mức 2+), phần giảng viên và admin mô phỏng theo mô hình tự đặt (mức 2). Vì vậy traffic có lúc đông lúc vắng, không "bắn request đều đều". Xem [`12-week-13-15-semi-real-workload.md`](12-week-13-15-semi-real-workload.md).
- **Hai chữ "seed" khác nhau:** *dữ liệu seed* là dữ liệu nạp sẵn vào database; *seed ngẫu nhiên* là số khởi tạo bộ sinh số ngẫu nhiên, cùng seed thì cùng chuỗi số (mục 8.10).

---

# Nhóm 8 — Thống kê và học máy dùng trong đồ án

Nhóm này trả lời ba câu hỏi, theo đúng thứ tự của đồ án:

1. **Thế nào là "bất thường"?** (8.1–8.3)
2. **Phát hiện và tìm nguyên nhân giỏi tới đâu?** (8.4–8.5)
3. **Con số đó có đáng tin không, hay chỉ do may?** (8.6–8.10)

Vài từ dùng suốt nhóm: một **run** là một lần chạy thí nghiệm trọn vẹn (khoảng một giờ). **Fault run** là run có gây lỗi, **run khỏe** là run không gây lỗi. Một **incident** là một sự cố mà hệ thống tự mở ra khi thấy bất thường kéo dài. Kỳ thi thật (tập *test*) của đồ án có 22 run: 16 fault run (4 case × 4 run) và 6 run khỏe.

## 8.1. Trung bình, trung vị, percentile (p95), MAD

Bốn con số này dùng để tóm tắt một đống số đo. Khác nhau ở chỗ: con nào bị một giá trị quá lớn kéo lệch, con nào không.

Lấy năm request có thời gian xử lý 40, 42, 45, 48 và 900 mili giây (ví dụ minh họa):

- **Trung bình** (mean) = tổng chia số lượng = 1.075 / 5 = **215 ms**. Con số này không giống request nào cả, vì một request 900 ms đã kéo nó lên.
- **Trung vị** (median) = xếp từ nhỏ tới lớn rồi lấy số đứng giữa = **45 ms**. Request 900 ms có thành 9.000 ms thì trung vị vẫn là 45. Nếu có số chẵn phần tử thì lấy trung bình của hai số giữa.
- **MAD** (median absolute deviation) đo "thường dao động bao nhiêu quanh trung vị". Tính hai bước: lấy khoảng cách từ mỗi số tới trung vị (5, 3, 0, 3, 855), rồi lấy trung vị của các khoảng cách đó (xếp lại: 0, 3, **3**, 5, 855 → số giữa là 3). MAD = **3 ms**. Nó cũng không bị số 900 kéo lệch.
- **Percentile p95** (phân vị 95%) = mức mà 95% số đo nằm từ đó trở xuống. "p95 = 2 giây" nghĩa là cứ 100 request thì khoảng 95 cái xong trong 2 giây, còn 5 cái chậm hơn. Trung vị chính là p50.

**Ví dụ thật.** Độ trễ phát hiện của detector `fused` trên 16 fault run test, xếp tăng dần (giây): 62,4 · 64,6 · 66,2 · 67,4 · 67,5 · 75,1 · 79,2 · **81,6 · 82,1** · 88,9 · 148,6 · 149,1 · 158,6 · 264,9 · 434,4 · 454,5. Trung vị là (81,6 + 82,1) / 2 = **81,8 giây**. Trung bình là **146,6 giây**, gần gấp đôi, vì hai run C3 mất hơn 7 phút. Vì vậy khi đọc bảng độ trễ, phải nhìn cả hai con số và nhìn theo từng case.

**Trong đồ án dùng ở đâu.** p95 của thời gian xử lý là tín hiệu chính để thấy "chậm": một nhóm nhỏ request bị chậm đã làm p95 tăng, trong khi trung bình có thể chưa nhúc nhích. Trung vị và MAD dùng để học "mức bình thường" (mục 8.2), vì chúng không bị vài giá trị lạ làm hỏng.

## 8.2. Robust z: "lệch bao nhiêu so với bình thường"

Truy vấn database mất 0,78 giây là nhanh hay chậm? Phải biết lúc khỏe nó mất bao lâu, và thường dao động bao nhiêu. **Robust z** gói hai điều đó vào một con số: giá trị hiện tại cách mức bình thường mấy "bước dao động thường gặp". Chữ *robust* (bền) nghĩa là tính bằng trung vị và MAD nên không bị vài giá trị lạ làm lệch.

```text
z = (giá trị hiện tại − trung vị lúc khỏe) / thang đo
thang đo = 1,4826 × MAD, nhưng không nhỏ hơn một mức sàn
```

- **Vì sao có số 1,4826?** Với dữ liệu phân bố hình chuông, 1,4826 × MAD xấp xỉ độ lệch chuẩn (thước đo dao động quen dùng trong thống kê). Nhờ vậy z đọc được như z thông thường: 0 là đúng mức bình thường, 1–2 là dao động hay gặp, càng lớn càng lạ.
- **Vì sao cần mức sàn?** Có tín hiệu lúc khỏe gần như không đổi, MAD bằng 0 hoặc cực nhỏ. Chia cho số cực nhỏ thì thay đổi vô hại cũng ra z khổng lồ. Mức sàn chặn điều đó: 0,01 giây với thời gian, 0,01 (một điểm phần trăm) với tỉ lệ lỗi.
- **MAD đúng bằng 0** thì code dùng thước đo dao động khác (trung bình khoảng cách tới trung vị) trước, rồi vẫn áp mức sàn.

**Ví dụ thật** (case C2, run `test-c2-normal-mixed-s3001`): p95 của lời gọi `course → course-postgres`.

| Bước | Tính |
| --- | --- |
| Lúc khỏe, học từ 4 run train | trung vị 0,0067 giây; MAD 0,0015 giây |
| Thang đo | 1,4826 × 0,0015 = 0,0023 giây, nhỏ hơn sàn 0,01 → lấy **0,01 giây** |
| Một cửa sổ trước khi gây lỗi: 0,0081 giây | z = (0,0081 − 0,0067) / 0,01 = **0,14** |
| Một cửa sổ ngay sau khi gây lỗi: 0,784 giây | z = (0,784 − 0,0067) / 0,01 = **77,7** |

Nói thành lời: lúc khỏe chênh 0,14 bước, coi như không có gì; lúc lỗi lệch gần 78 bước, không thể là dao động thường ngày.

**Trong đồ án dùng ở đâu.** Đồ án có bốn detector. **Ngưỡng tĩnh** là cách đơn giản nhất: so thẳng giá trị đo được với một con số cố định, không cần z. Ba detector còn lại đều dùng z: `robust_z` báo bất thường khi có tín hiệu vượt z = 5; Isolation Forest và `fused` xem ở mục 8.3. Với mỗi tín hiệu, `robust_z` và `fused` chỉ tính chiều xấu, ví dụ độ trễ *tăng* mới là triệu chứng, giảm thì không.

## 8.3. Học không giám sát, Isolation Forest, fit / validation / test

**Học có giám sát** cần nhiều ví dụ đã gắn nhãn, kiểu "đây là lỗi, kia là khỏe". **Học không giám sát** không cần nhãn lỗi: chỉ cho máy xem dữ liệu bình thường, rồi nhờ nó chỉ ra cái gì trông khác. Đồ án dùng cách thứ hai, vì mỗi run mất khoảng một giờ nên không thể có đủ ví dụ lỗi để dạy; ngoài thực tế cũng không ai có sẵn ví dụ cho mọi loại sự cố.

**Isolation Forest** (rừng cô lập) là một thuật toán học không giám sát, dựa trên ý sau: **điểm lạ thì dễ tách riêng ra**. Tưởng tượng rải các chấm trên giấy rồi kẻ ngẫu nhiên các đường cắt. Chấm nằm xa đám đông chỉ cần một, hai nhát cắt là đứng một mình một ô. Chấm giữa đám đông phải cắt rất nhiều nhát. Mỗi "cây" là một lần cắt như vậy; thuật toán làm 200 cây rồi lấy trung bình. Điểm càng gần 1 thì càng lạ; quanh 0,5 trở xuống là không có gì đặc biệt.

Trong đồ án, mỗi service có một rừng riêng. Mỗi cửa sổ 30 giây của service là một "chấm" có 11 tọa độ, tức z của 11 loại tín hiệu. Ngưỡng báo là 0,7800.

**Một điểm yếu thật của cách này:** cây chỉ cắt trong khoảng giá trị đã thấy lúc học. Giá trị lạ vừa hay lạ khủng khiếp đều rơi vào ô ngoài cùng và nhận cùng một điểm. Vì vậy điểm của mỗi service có "trần". Trên các run train và validation, điểm cao nhất của `course` chỉ là 0,746, thấp hơn ngưỡng 0,7800. Vì vậy ở run C2 của validation, Isolation Forest không báo `course` dù chính `course` đang chậm; lỗi chỉ được bắt qua `gateway` và `ai-worker`. Chi tiết ở [file 14](14-week-16-anomaly-detection.md) mục 9.4.

**`fused`** là detector chính của đồ án, đơn giản hơn: trung bình của ba con số, mỗi số là z xấu nhất của một loại dữ liệu (metric, trace, log). Ví dụ minh họa: metric z = 24, trace 0, log 0 → (24 + 0 + 0) / 3 = 8, vượt ngưỡng 1,7691 nên bị đánh dấu. Loại nào không có dữ liệu trong cửa sổ đó thì bỏ khỏi phép trung bình.

**Fit / validation / test** là ba tập run tách rời nhau, giống học bài, thi thử và thi thật:

| Tập | Giống | Dùng để | Số run |
| --- | --- | --- | --- |
| **Train** (*fit* = cho máy học) | Học bài | Học mức bình thường: trung vị, MAD, 200 cây | 4 run khỏe |
| **Validation** | Thi thử | Chọn ngưỡng và cấu hình trong danh sách đã khai báo | 6 run (4 lỗi, 2 khỏe) |
| **Test** | Thi thật | Chấm một lần, sau khi mọi thứ đã khóa | 22 run (16 lỗi, 6 khỏe) |

Nếu chỉnh ngưỡng bằng chính đề thi thật thì điểm cao không còn ý nghĩa, như học sinh được xem đề trước. Lỗi đó gọi là **lộ đề** (data leakage). Cũng vì vậy phải chia theo *run*: hai cửa sổ cạnh nhau của cùng một run gần như giống hệt nhau, một cái ở train và một cái ở test thì cũng là lộ đề.

## 8.4. Precision, recall, báo động giả, độ trễ phát hiện

Bốn con số này chấm phần **phát hiện**: máy có báo khi có lỗi không, có báo bậy không, và báo nhanh cỡ nào. Trước hết phải đếm ba loại:

- **TP** (bắt đúng): fault có một incident khớp với nó.
- **FN** (bỏ sót): fault không có incident nào khớp.
- **FP** (báo thừa): incident không được ghép với fault nào.

Rồi tính:

- **Recall** = TP / (TP + FN): trong các lỗi có thật, bắt được bao nhiêu phần.
- **Precision** = TP / (TP + FP): trong các lần báo, bao nhiêu phần là đúng.
- **F1** = 2 × precision × recall / (precision + recall): một con số gộp cả hai, chỉ cao khi cả hai cùng cao.
- **Báo động giả mỗi giờ** = số báo động giả / số giờ hệ thống không có lỗi.
- **Độ trễ phát hiện** = lúc máy báo − lúc lỗi thật sự bật.

**Ví dụ thật, detector `fused` trên 22 run test:** bắt được cả 16 fault nên TP = 16, FN = 0, recall = 16/16 = **1**. Có 2 incident thừa nên precision = 16/18 = **0,889**. F1 = 2 × 0,889 × 1 / 1,889 = **0,941**.

**Vì sao có 2 FP mà báo động giả lại bằng 0?** Vì đồ án đếm hai thứ khác nhau. Hai incident thừa đó nằm trong khoảng thời gian của lỗi C3: máy mở hai incident cho cùng một lỗi, chỉ một cái được ghép. Chúng là báo **trùng**, không phải báo lúc hệ thống đang khỏe. "Báo động giả mỗi giờ" chỉ tính loại sau. Với Isolation Forest thì có 2 báo động giả thật trên 12,72 giờ không lỗi: 2 / 12,72 = 0,157 lần mỗi giờ.

**Vì sao phát hiện không thể tức thì?** Máy chỉ mở incident khi thấy **4 cửa sổ liên tiếp** bất thường (gọi là *persistence*). Mỗi cửa sổ dài 30 giây, cách nhau 15 giây. Nhờ đợi như vậy mà một cú giật ngắn không gây báo động, đổi lại run nhanh nhất cũng mất khoảng một phút (62,4 giây).

Phần phát hiện (nhóm bằng chứng E1) chỉ **mô tả** các số này cạnh nhau, không làm phép kiểm thống kê. Xem [file 20](20-week-20-final-test-results.md).

## 8.5. Top-1, Top-3, MRR

Ba con số này chấm phần **tìm nguyên nhân**. RCA engine không trả một cái tên mà trả một **bảng xếp hạng nghi phạm** (10 service). Câu hỏi là: thủ phạm thật đứng ở hạng mấy?

- **Top-1** = tỉ lệ run mà thủ phạm thật đứng hạng 1.
- **Top-3** = tỉ lệ run mà thủ phạm thật nằm trong 3 hạng đầu.
- **MRR** (mean reciprocal rank) = trung bình của 1/hạng. Hạng 1 được 1 điểm, hạng 2 được 0,5, hạng 3 được 0,33, hạng 10 được 0,1. Nhờ vậy MRR phân biệt được "suýt đúng" với "sai xa", điều mà Top-1 không thấy.

**Ví dụ thật:** BARO (một phương pháp đã công bố, dùng để so sánh) ở 4 run C3 đặt thủ phạm `ai` ở hạng 1, 1, 3, 5.

- Top-1 = 2/4 = 0,5.
- Top-3 = 3/4 = 0,75.
- MRR = (1 + 1 + 1/3 + 1/5) / 4 = 2,533 / 4 = **0,633**.

**Luật "end-to-end" (tính từ đầu tới cuối):** nếu máy không phát hiện ra lỗi, không đưa ra bảng xếp hạng, hoặc tự nói "không đủ chứng cứ", thì run đó vẫn nằm trong mẫu số và bị tính 0 điểm. Không được bỏ ra để điểm đẹp hơn.

**Điểm bao nhiêu là cao?** Phải so với hai mốc không cần trí tuệ gì:

| Mốc | Top-1 | Top-3 | MRR | Vì sao |
| --- | --- | --- | --- | --- |
| Đoán bừa (kỳ vọng) | 0,1 | 0,3 | 0,293 | 1 thủ phạm trong 10 nghi phạm |
| Luôn trả một thứ tự cố định (`identity`, `course`, `media`…) | 4/16 = 0,25 | 12/16 = 0,75 | 0,486 | Đúng hạng 1 cả 4 run C6 mà không nhìn dữ liệu |

Mốc thứ hai cho thấy Top-3 dễ đạt cao, vì chỉ có 4 thủ phạm khác nhau. Do đó đồ án lấy Top-1 và MRR làm chỉ số chính.

Trên 16 fault run, engine và `base-manual-auto` (chương trình bắt chước cách kỹ sư lần theo trace) cùng đúng hạng 1 ở 16/16 run; ngưỡng tĩnh và Max anomaly đúng 12/16; SimpleRCA và BARO đúng 7/16.

## 8.6. Khoảng tin cậy và bootstrap

Đo 16 run được MRR 0,844. Nếu bốc phải 16 run khác thì con số có đổi nhiều không? **Khoảng tin cậy 95%** (confidence interval, viết tắt CI) trả lời câu đó bằng một khoảng, ví dụ `0,844 [0,833; 0,865]`: khoảng hẹp nghĩa là con số ít phụ thuộc vào việc bốc trúng run nào.

**Bootstrap** là cách tính khoảng đó mà không cần chạy thêm thí nghiệm. Ý tưởng: coi các run đã có như một túi bi, rồi **bốc lại nhiều lần, bốc xong bỏ lại vào túi**. Mỗi lần bốc đủ số bi như ban đầu và tính lại con số. Vì có bỏ lại nên lần này một run có thể xuất hiện hai lần, run khác vắng mặt. Làm 10.000 lần, xếp 10.000 kết quả từ nhỏ tới lớn, bỏ 2,5% nhỏ nhất và 2,5% lớn nhất; hai đầu còn lại là khoảng tin cậy 95%.

Đồ án bốc **theo từng case**: 4 run C2 chỉ thay cho nhau, 4 run C3 chỉ thay cho nhau… Nhờ vậy mỗi lần bốc vẫn đủ bốn case, mỗi case 4 run.

**Ví dụ thật, làm được bằng tay:** Max anomaly (cách xếp hạng chỉ nhìn service nào có tín hiệu lệch nhất) đặt thủ phạm hạng 1 ở 12 run C2, C4, C6. Ở 4 run C3 hạng là 3, 3, 2, 3, tức điểm 1/3, 1/3, 1/2, 1/3.

1. MRR đo được: (12 + 1/3 + 1/3 + 1/2 + 1/3) / 16 = 13,5 / 16 = **0,844**.
2. Bốc lại C2, C4, C6 bao nhiêu lần cũng ra điểm 1, nên chỉ C3 làm con số thay đổi.
3. Bốc 4 lần trong túi C3: số lần trúng run điểm 1/2 có thể là 0, 1, 2, 3 hoặc 4. Tương ứng MRR là 0,833; 0,844; 0,854; 0,865; 0,875.
4. Trúng cả 4 lần rất hiếm (0,25⁴ ≈ 0,4%), thuộc phần 2,5% bị bỏ. Trúng 0 lần thì hay gặp (0,75⁴ ≈ 32%). Vậy khoảng còn lại là **[0,833; 0,865]**, đúng như trong báo cáo.

**Bẫy cần nhớ: khoảng rộng bằng 0 không phải là chắc chắn tuyệt đối.** Engine có Top-1 = 1,000 [1,000; 1,000]. Lý do: cả 16 run đều đúng, nên bốc lại kiểu gì cũng ra 1. Bootstrap chỉ xáo lại dữ liệu đã có, nó không thể tưởng tượng ra một run sai chưa từng gặp. Trường hợp này gọi là khoảng **suy biến**. "0 báo động giả [0; 0]" cũng vậy: chỉ nói rằng chưa thấy cái nào trong số giờ đã đo.

## 8.7. Giá trị p, cặp bất đồng b/c, McNemar

Engine đúng 16/16, Max anomaly đúng 12/16. Hơn 4 run như vậy là khác biệt thật, hay chỉ do may? Phép kiểm **McNemar** trả lời câu này cho hai phương pháp chấm trên **cùng một bộ đề**.

**Bước 1: chỉ nhìn chỗ hai bên khác nhau.** Run mà cả hai cùng đúng hoặc cùng sai thì không cho biết ai hơn ai. Chỉ đếm **cặp bất đồng**:

- **b** = số run engine đúng, bên kia sai.
- **c** = số run engine sai, bên kia đúng.

**Bước 2: giả sử hai bên không khác gì nhau.** Khi đó mỗi run bất đồng giống một lần tung đồng xu: 50% nghiêng về bên này, 50% về bên kia.

**Bước 3: hỏi đồng xu.** Nếu đúng là đồng xu công bằng, thì khả năng thấy kết quả lệch **ít nhất như đã thấy** là bao nhiêu? Con số đó là **giá trị p**. p nhỏ nghĩa là "nếu chỉ do may thì khó mà ra thế này". Quy ước của đồ án: dưới 0,05 thì coi là đủ bằng chứng (sau khi đã hiệu chỉnh ở mục 8.8). Công thức nhân 2 vì tính cả khả năng lệch về phía ngược lại (*hai phía*).

**Ví dụ thật 1: engine và BARO, b = 9, c = 0.** Có 9 run bất đồng, cả 9 nghiêng về engine. Đồng xu ra cùng một mặt cả 9 lần có xác suất (1/2)⁹ = 1/512. Nhân 2: p = 2/512 = **0,0039**. Rất khó do may. Số b, c với SimpleRCA cũng là 9 và 0.

**Ví dụ thật 2: engine và Max anomaly, b = 4, c = 0.** Cả 4 run bất đồng nghiêng về engine (đều là run C3). Xác suất (1/2)⁴ = 1/16. Nhân 2: p = 2/16 = **0,125**. Tức là dù hai bên không khác gì nhau, cứ 8 lần thí nghiệm vẫn có 1 lần ra kết quả lệch cỡ này. Chưa đủ để kết luận. Số b, c với ngưỡng tĩnh cũng là 4 và 0.

| Số cặp bất đồng, tất cả cùng một chiều | 1 | 4 | 5 | 6 | 7 | 8 | 9 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| p | 1 | 0,125 | 0,0625 | 0,0313 | 0,0156 | 0,0078 | 0,0039 |

**"Không đủ bằng chứng" khác "hai cách như nhau".** Giống một phiên tòa: tuyên "chưa đủ chứng cứ buộc tội" không có nghĩa là đã chứng minh bị cáo vô tội. Ở ví dụ 2:

- *Không được nói* "engine tốt hơn Max anomaly": 4 run chưa loại được khả năng do may.
- *Cũng không được nói* "hai cách ngang nhau": dữ liệu đang nghiêng 4–0 về engine. Có thể khác biệt là thật mà 16 run quá ít để chứng minh.
- *Câu đúng:* "không đủ bằng chứng để kết luận khác biệt". Kèm số đếm thì được: "engine đúng 16/16, Max anomaly đúng 12/16, 4 run khác nhau đều là C3".

**Trường hợp b = 0, c = 0:** engine và `base-manual-auto` cùng đúng 16/16. Không có run bất đồng nào nên không có gì để tung đồng xu; p được đặt bằng 1 theo quy ước. Điều này nghĩa là bộ đề này **không phân biệt được** hai bên. Nó không chứng minh hai bên bằng nhau: một khác biệt chỉ lộ ra ở một phần nhỏ số run, hoặc ở loại lỗi không có trong đề, sẽ không hiện trong 16 run.

Hai điều p **không** nói: nó không phải "xác suất hai cách như nhau", và nó không cho biết khác biệt lớn hay nhỏ. Muốn biết lớn nhỏ thì nhìn chênh lệch Top-1, MRR và khoảng tin cậy.

**Giới hạn phải nêu khi bảo vệ:** phép tung đồng xu giả định các run độc lập với nhau. Ở đây 12 fault run dùng chung một kế hoạch tải, chỉ khác seed, nên p và khoảng tin cậy có thể lạc quan hơn thực tế.

## 8.8. Nhiều phép kiểm cùng lúc: Holm

Mỗi phép kiểm ở mức 0,05 chấp nhận 5% khả năng báo nhầm. Làm một phép thì không sao. Làm 4 phép độc lập thì khả năng có **ít nhất một** lần báo nhầm là 1 − 0,95⁴ ≈ 18,5%. Mua càng nhiều vé số thì càng dễ trúng một vé, và trúng đó không chứng tỏ mình giỏi.

**Phép hiệu chỉnh Holm** sửa điều này bằng cách đòi bằng chứng mạnh hơn khi có nhiều phép kiểm. Các phép kiểm trả lời cùng một câu hỏi được gom thành một **họ** có m phép. Cách làm:

1. Xếp các p từ nhỏ tới lớn.
2. Nhân p nhỏ nhất với m, p tiếp theo với m − 1, rồi m − 2, …, p cuối nhân 1.
3. Đi từ trên xuống, nếu một số nhỏ hơn số đứng trước thì nâng lên bằng số đứng trước. Số nào quá 1 thì ghi 1.

Kết quả gọi là **p Holm**. So p Holm với 0,05.

**Ví dụ thật: họ `e2-main`**, so engine với 4 phương pháp nên m = 4:

| Thứ tự | Engine so với | b, c | p | Nhân với | Ra | p Holm (sau bước 3) | Kết luận |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | BARO | 9, 0 | 0,0039 | 4 | 0,0156 | **0,0156** | đạt |
| 2 | SimpleRCA | 9, 0 | 0,0039 | 3 | 0,0117 | **0,0156** (nâng lên) | đạt |
| 3 | Max anomaly | 4, 0 | 0,125 | 2 | 0,25 | **0,25** | không đủ bằng chứng để kết luận khác biệt |
| 4 | Ngưỡng tĩnh | 4, 0 | 0,125 | 1 | 0,125 | **0,25** (nâng lên) | không đủ bằng chứng để kết luận khác biệt |

Một phép so được ghi "đạt" khi p Holm < 0,05 **và** b > c, tức khác biệt phải đúng chiều đã dự đoán.

**Hệ quả với 16 run.** Trong họ 4 hoặc 5 phép, p nhỏ nhất phải nhân 4 hoặc 5, nên cần ít nhất **8** run bất đồng cùng chiều (0,0078 × 4 = 0,031; còn 7 run thì 0,0156 × 4 = 0,063). Nhóm biết trước điều này và đã ghi vào bản đăng ký. Ở hai họ còn lại, không phép nào đạt:

- Họ E3 (m = 2, engine so với `base-manual-auto` khi trace bị thiếu): mỗi phép chỉ có b = 1, c = 0, nên p = 1.
- Họ E5 (m = 5, engine đầy đủ so với engine bị tháo bớt bộ phận): hai phép có b = 4, c = 0, p = 0,125, p Holm = 0,125 × 5 = 0,625; ba phép còn lại không có run bất đồng nào.

## 8.9. So hai phân phối: KS, JSD

Muốn nói "traffic giả lập giống người thật", so mỗi trung bình là chưa đủ: hai lớp cùng điểm trung bình 6 có thể rất khác nhau, một lớp toàn 6, một lớp nửa 2 nửa 10. Phải so cả **phân phối**, tức cách các giá trị trải ra. Đồ án dùng hai thước đo. Cả hai bằng 0 khi giống hệt và tiến tới 1 khi khác hoàn toàn.

**KS D** (Kolmogorov–Smirnov) dùng cho đại lượng là số, như thời lượng phiên học. Với mỗi mốc x, hỏi "bao nhiêu phần trăm phiên dài không quá x?" cho từng bên. D là chỗ hai câu trả lời **chênh nhau nhiều nhất**.

Ví dụ minh họa: bên A có 4 phiên dài 2, 4, 6, 8 phút; bên B có 2, 4, 10, 12 phút. Tại mốc 8 phút, 4/4 phiên của A đã xong nhưng mới 2/4 phiên của B xong. Chênh 1 − 0,5 = 0,5, và không mốc nào chênh hơn. Vậy D = **0,5**, rất khác nhau.

**JSD** (Jensen–Shannon divergence) dùng cho tỉ lệ các loại, như "bao nhiêu phần thao tác là đọc bài, bao nhiêu là làm quiz". Nó so mỗi bên với **mức trung bình của hai bên**, rồi lấy trung bình hai độ lệch.

Ví dụ minh họa: thật là đọc bài 50%, làm quiz 50%; giả lập là 80%, 20%.

1. Trung bình hai bên: 65% và 35%.
2. Độ lệch của bên thật: 0,5 × log₂(0,5/0,65) + 0,5 × log₂(0,5/0,35) = −0,189 + 0,257 = 0,068.
3. Độ lệch của bên giả lập: 0,8 × log₂(0,8/0,65) + 0,2 × log₂(0,2/0,35) = 0,240 − 0,161 = 0,078.
4. JSD = (0,068 + 0,078) / 2 = **0,073**.

**Trong đồ án dùng ở đâu.** So ba nguồn traffic với 31 ngày log thật được giữ kín (*hold-out*), run `r2`:

| Thước đo | Kịch bản cố định (mức 1) | Người ảo theo xác suất tự đặt (mức 2) | Phát lại phiên thật (mức 2+) |
| --- | --- | --- | --- |
| KS D số thao tác mỗi phiên | 0,423 | 0,158 | **0,087** |
| JSD tỉ lệ loại thao tác | 0,300 | 0,132 | **0,019** |

Càng nhỏ càng gần dữ liệu thật. Còn "nhỏ tới đâu thì gọi là giống" là một câu hỏi khác, và nhóm đã phải làm hai bộ tiêu chí:

- **Bản v1** đặt ngưỡng cố định: KS D < 0,1, JSD < 0,05, trung vị lệch dưới 10%. Bán thực trượt ở trung vị thời lượng phiên. Nhưng khi đem **chính dữ liệu thật** ra so (60 ngày đầu với 31 ngày cuối), trung vị thời lượng cũng lệch 37%. Vì vậy ngưỡng 10% chặt hơn cả mức lệch giữa hai giai đoạn của chính người thật.
- **Bản v2** hỏi khác đi: khoảng cách của traffic giả lập có nằm trong mức mà các nhóm ngày thật vẫn thường lệch không? Nhóm rút 1.000 nhóm ngày thật để biết mức dao động đó.

Trên 22 run test: v1 đạt 0/22, v2 đạt 21/22. Phải báo cả hai con số. Chi tiết ở [file 12](12-week-13-15-semi-real-workload.md) mục 6.

## 8.10. Baseline, ablation, đăng ký trước, niêm phong, seed, sha256

Đây là các biện pháp để người khác tin được kết quả, kể cả khi người làm và người chấm là cùng một người.

**Baseline** trong bộ tài liệu này có **hai nghĩa**, cần nhìn ngữ cảnh:

- *Baseline khỏe* (healthy baseline): mức bình thường học từ run khỏe, tức trung vị và MAD ở mục 8.2.
- *Baseline so sánh*: phương pháp khác chạy trên cùng đề để có cái mà so. Ví dụ ngưỡng tĩnh, Max anomaly, SimpleRCA, BARO, `base-manual-auto`. Nói "engine đúng 16/16" mà không có baseline thì không ai biết đề dễ hay khó.

**Ablation** (tháo bớt từng bộ phận) là tắt một bộ phận của engine rồi chấm lại, để biết bộ phận đó góp bao nhiêu. Giống tháo từng linh kiện xe xem xe còn chạy không. Ví dụ thật: tắt đồ thị phụ thuộc (`e5-no-graph`) thì Top-1 từ 16/16 xuống 12/16, trượt đúng 4 run C3.

**Đăng ký trước** (pre-registration) là viết ra giả thuyết, chỉ số, phép kiểm và cả câu chữ sẽ dùng **trước khi có kết quả**. Nếu xem kết quả rồi mới chọn cách chấm thì luôn tìm được một cách chấm có lợi. Giống vẽ bia trước khi bắn, thay vì bắn xong rồi vẽ bia quanh lỗ đạn.

**Niêm phong** (freeze) là khóa toàn bộ code, cấu hình, bộ đề tại một commit trước run test đầu tiên. Mốc của đồ án là commit `599f9a0`, ngày 02/12/2026 lúc 18:12 (giờ Việt Nam). Run test đầu tiên bắt đầu lúc 18:42 cùng ngày.

**sha256** là "dấu vân tay" của một file: một chuỗi 64 ký tự tính từ nội dung. Sửa một ký tự thì chuỗi đổi hẳn. Bản niêm phong ghi sha256 của từng file, nên ai cũng tính lại được để biết file có bị sửa hay không. Ví dụ thật với file cấu hình detector `detector-e1-v1.json`:

```text
bản niêm phong (ngưỡng z = 5)        79a363b3042c991b…
sửa thử ngưỡng z từ 5 thành 4        2b5aafae0fa2a833…
```

**Seed** (ở đây là seed ngẫu nhiên) là số khởi đầu của bộ sinh số ngẫu nhiên. Máy tính không tung xúc xắc thật; cùng một seed thì ra cùng một dãy "ngẫu nhiên". Nhờ ghi lại seed, người khác chạy lại bootstrap hay Isolation Forest sẽ ra đúng con số cũ. Với traffic, cùng kế hoạch và cùng seed thì ra cùng các phiên và gần như cùng chuỗi thao tác (đo được 265/269 phiên trùng hoàn toàn; 4 phiên lệch vì phải thử lại sau lỗi mạng). Telemetry đo được vẫn khác đôi chút vì máy thật không bao giờ chạy giống hệt hai lần.

Chi tiết về niêm phong và bản đăng ký ở [file 17](17-week-19-freeze-and-preregistration.md).

---

## Tóm tắt

- Testbed là một LMS chia thành **7 service + 4 worker** (11 runtime); service có API trả lời ngay, worker làm việc nền nhận từ RabbitMQ (riêng `scheduler-worker` tự xem lịch trong database).
- Mỗi service có **database riêng** trong một máy chủ PostgreSQL chung (6 logical DB); file lưu ở **MinIO**.
- Gọi **đồng bộ** = HTTP (chờ trả lời, có timeout, có circuit breaker, không retry); gọi **bất đồng bộ** = command qua RabbitMQ (có outbox/inbox, có retry, có queue `.error`).
- `4xx` là lỗi người gọi (thường bình thường), `5xx` mới là dấu hiệu sự cố.
- Người dùng và cả các service đều phải có **token** do `identity` ký. Service token sống 600 giây (60 giây ở stack thí nghiệm) và tự làm mới ở nền, nên khi `identity` chết, lỗi giữa các service đến **muộn và rải rác**.
- Telemetry gồm **metric** (con số), **trace/span** (hành trình request) và **log** (nhật ký), nối với nhau bằng `trace_id`.
- Label của metric **không được chứa ID**.
- Telemetry đi: runtime → OTel Collector → Prometheus/Tempo/Loki → xem bằng Grafana.
- **Robust z** = (giá trị − trung vị lúc khỏe) / thang đo dựa trên MAD, có mức sàn. Nó cho biết giá trị hiện tại lệch bao nhiêu so với bình thường.
- Ba tập run tách rời: **train** để học mức bình thường, **validation** để chọn cấu hình, **test** để chấm một lần.
- Chấm phát hiện bằng recall, precision, báo động giả mỗi giờ, độ trễ. Chấm tìm nguyên nhân bằng Top-1, Top-3, MRR.
- **McNemar** chỉ đếm các run hai phương pháp khác nhau (b và c); **Holm** siết lại khi có nhiều phép kiểm. b = 9, c = 0 thì đạt; b = 4, c = 0 thì "không đủ bằng chứng để kết luận khác biệt", và câu này **không** có nghĩa là hai cách như nhau.

## Câu hỏi tự kiểm tra

1. Vì sao `gateway` không nằm trong danh sách nghi phạm của RCA?
   <details><summary>Đáp án</summary>Vì gateway là nơi thấy triệu chứng đầu tiên (mọi request đi qua nó) nhưng không có fault nào có nguyên nhân gốc ở gateway; candidate set gồm 10 runtime còn lại.</details>

2. Khác nhau giữa service và worker là gì? Kể tên 4 worker.
   <details><summary>Đáp án</summary>Service có API trả lời request ngay; worker không có API công khai và làm việc nền. Ba worker nhận command từ RabbitMQ, riêng <code>scheduler-worker</code> tự xem lịch trong database. Bốn worker: <code>media-worker</code>, <code>notification-worker</code>, <code>scheduler-worker</code>, <code>ai-worker</code>.</details>

3. Outbox giải quyết vấn đề gì?
   <details><summary>Đáp án</summary>Vấn đề "lưu DB xong nhưng gửi thư vào RabbitMQ thất bại" làm dữ liệu và message lệch nhau. Outbox ghi thư cần gửi vào DB cùng lúc với dữ liệu, rồi relay gửi dần; RabbitMQ hỏng thì thư vẫn nằm đợi.</details>

4. Khi circuit breaker đang ngắt, trace của request trông khác gì so với bình thường?
   <details><summary>Đáp án</summary>Không có span nào của dịch vụ đích vì request bị chặn ngay ở bên gọi; span CLIENT ở bên gọi lỗi <code>503</code> và có thuộc tính <code>circuit_breaker_open=true</code>.</details>

5. Vì sao khi `identity` chết, các service khác không lỗi ngay lập tức?
   <details><summary>Đáp án</summary>Vì chúng còn service token đã xin trước đó (sống 600 giây, hoặc 60 giây ở stack thí nghiệm) và JWKS đã cache; chúng chỉ lỗi khi token hết hạn mà không xin được token mới, mỗi service một thời điểm. Riêng request phải đi thẳng vào <code>identity</code>, như đăng nhập, thì lỗi ngay.</details>

6. Vì sao `operation_name` phải là mẫu đường dẫn như `/students/:studentId` chứ không phải đường dẫn thật?
   <details><summary>Đáp án</summary>Vì <code>operation_name</code> là label của metric; mỗi giá trị khác nhau tạo một dãy số liệu riêng. Đưa ID vào label làm số dãy tăng không giới hạn (high cardinality), làm Prometheus phình to.</details>

7. `trace_id` dùng để làm gì?
   <details><summary>Đáp án</summary>Là mã chung của mọi span trong một request; dùng để gom các span thành một trace và để nối log với trace (log có <code>trace_id</code> thì tìm ra trace tương ứng).</details>

8. `docker compose down --volumes` khác `docker compose down` thế nào?
   <details><summary>Đáp án</summary><code>down</code> chỉ dừng và xóa container; <code>down --volumes</code> xóa luôn volume, tức toàn bộ dữ liệu (database, telemetry). Dùng khi muốn bắt đầu lại từ trạng thái sạch.</details>

9. Lúc khỏe, một tín hiệu có trung vị 0,020 giây và MAD 0,010 giây. Bây giờ đo được 0,095 giây. Robust z là bao nhiêu, và detector `robust_z` có đánh dấu không?
   <details><summary>Đáp án</summary>Thang đo = 1,4826 × 0,010 = 0,0148 giây, lớn hơn mức sàn 0,01 nên giữ nguyên. z = (0,095 − 0,020) / 0,0148 ≈ 5,06. Vượt ngưỡng 5 nên cửa sổ này bị đánh dấu. Muốn mở incident còn phải có 4 cửa sổ liên tiếp như vậy.</details>

10. Engine đúng 16/16, Max anomaly đúng 12/16. Vì sao không được viết "engine tốt hơn Max anomaly"?
    <details><summary>Đáp án</summary>Chỉ có 4 run hai bên khác nhau (b = 4, c = 0). Dù hai bên không khác gì, vẫn có 12,5% khả năng thấy lệch như vậy (p = 0,125; p Holm = 0,25), lớn hơn mức 0,05. Câu đúng là "không đủ bằng chứng để kết luận khác biệt", kèm số đếm 16/16 và 12/16. Cũng không được viết "ngang nhau", vì dữ liệu không chứng minh điều đó.</details>

11. Engine và `base-manual-auto` cùng đúng 16/16. Kết luận được gì?
    <details><summary>Đáp án</summary>Chỉ kết luận được rằng bộ đề này không phân biệt được hai bên: không có run bất đồng nào (b = c = 0) nên phép kiểm không có thông tin. Muốn biết có khác biệt hay không thì cần đề khó hơn, nhiều run hơn, hoặc so ở mặt khác như chi phí chẩn đoán.</details>

12. Vì sao cần ít nhất 8 run bất đồng cùng chiều mới đạt trong họ 4 phép so?
    <details><summary>Đáp án</summary>Holm nhân p nhỏ nhất với 4. Với 7 run: p = 2/2<sup>7</sup> = 0,0156, nhân 4 thành 0,063, vượt 0,05. Với 8 run: p = 2/2<sup>8</sup> = 0,0078, nhân 4 thành 0,031, đạt.</details>

13. Khoảng tin cậy của Top-1 là [1,000; 1,000]. Có phải engine chắc chắn luôn đúng?
    <details><summary>Đáp án</summary>Không. Bootstrap chỉ bốc lại các run đã có. Khi mọi run đều đúng thì bốc kiểu gì cũng ra 1, nên khoảng rộng 0 là suy biến. Nó không nói gì về những run hoặc loại lỗi chưa thử.</details>

14. Vì sao phải đăng ký trước và niêm phong, khi mọi thứ do chính nhóm làm?
    <details><summary>Đáp án</summary>Chính vì nhóm tự ra đề và tự chấm. Viết trước giả thuyết, phép kiểm và khóa code bằng sha256 trước run test đầu tiên thì người khác kiểm được rằng nhóm không chỉnh cách chấm sau khi thấy điểm.</details>
