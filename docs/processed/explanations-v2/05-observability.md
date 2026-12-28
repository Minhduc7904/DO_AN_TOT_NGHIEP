# Hệ thống quan sát (observability) của testbed v2

> **File này giải thích gì:** testbed phát ra dữ liệu quan sát nào (metric, trace, log), dữ liệu đi đường nào, và đọc nó thế nào. Nửa sau trả lời hai câu hỏi quan trọng khi bảo vệ: **dữ liệu còn thiếu gì** (mục 8), và dữ liệu của một run biến thành đầu vào cho bộ phát hiện lỗi và RCA engine ra sao (mục 9, 10).
>
> **Nguồn gốc (canonical):**
>
> - Phát telemetry: [`lms/packages/observability/`](../../../lms/packages/observability/README.md), [`observe-dependency.ts`](../../../lms/packages/common/src/telemetry/observe-dependency.ts), [`http-query-client.ts`](../../../lms/packages/common/src/clients/http-query-client.ts), [`messaging/`](../../../lms/packages/common/src/messaging/)
> - Thu và lưu: [`aiops-platform/observability/`](../../../aiops-platform/observability/) (compose, Collector, dashboard)
> - Export, chất lượng, feature: [`aiops-platform/training/README.md`](../../../aiops-platform/training/README.md), [`telemetry-data-dictionary-v2`](../architecture/telemetry-data-dictionary-v2.md) (định nghĩa từng cột)
> - Thiết kế và giới hạn: [`system-overview-v1`](../architecture/system-overview-v1.md), [`telemetry-and-ground-truth-schema-v1`](../architecture/telemetry-and-ground-truth-schema-v1.md), [`complex-case-catalogue-and-rca-result-v0`](../architecture/complex-case-catalogue-and-rca-result-v0.md) (mục 1, 2, 4), [`dependency-resilience-policy-v2`](../architecture/dependency-resilience-policy-v2.md)
> - Số đo: [`fault-pilot-report-v1`](../architecture/fault-pilot-report-v1.md), [`final-test-findings-v1`](../architecture/final-test-findings-v1.md)
> - Smoke: [`lms/test/observability/`](../../../lms/test/observability/)
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng; khi tài liệu gốc khác code thì code đúng.
>
> **Trạng thái:** viết 17/11/2026. **Soát lại 28/12/2026** với `main` `1385e19`. Phần phát telemetry không đổi từ 17/11; mục 8–10 đã viết lại theo pipeline thật. Mỗi số đo ghi kèm ngày đo hoặc tên run.

---

## 1. Vì sao đề tài cần observability

**Ý chính: RCA engine (phần mềm tìm nguyên nhân gốc) là thám tử chỉ được xem băng camera.** Nó không đọc code, không vào máy, không hỏi lập trình viên. Mọi kết luận "service nào có khả năng là nguyên nhân" đều rút ra từ dữ liệu testbed phát ra. Camera nào không gắn thì thám tử mù ở đó.

- Dữ liệu **có** quyết định AI làm được gì: nhờ trace nối xuyên RabbitMQ, lỗi ở `ai-worker` vẫn nằm cùng trace với request của giảng viên.
- Dữ liệu **thiếu** quyết định AI chắc chắn không làm được gì: không có metric về pool kết nối PostgreSQL thì không phân biệt được "DB chậm" với "hết chỗ kết nối" (mục 8).

Khái niệm trace, span, metric, label, log, OpenTelemetry, Collector, Prometheus, Tempo, Loki, Grafana đã có ở [khái niệm nền, nhóm 6](02-basic-concepts.md). Bốn case lỗi C2, C3, C4, C6 được nhắc trong file này có bảng tóm tắt ở [`04-testbed-architecture.md`](04-testbed-architecture.md) mục 1.3.

---

## 2. Ba loại tín hiệu, mỗi loại một ví dụ thật

**Ý chính: metric báo "có chuyện, từ lúc nào", trace chỉ "ở chặng nào", log kể "chuyện gì".** Ba loại nối nhau bằng `service.name`, thời gian và `trace_id`.

### 2.1. Metric

Cạnh `course` gọi PostgreSQL (tên thao tác lấy từ `prisma-lesson.repository.ts`), và RED (Rate = số request, Errors = số lỗi, Duration = thời gian) của `course` khi nhận request tạo job AI:

```text
lms_dependency_request_count_total{service_name="course", dependency_identity="course-postgres",
  operation_name="lesson.find-by-id", status="ok"}
http_server_request_count_total{service_name="course", http_method="POST",
  http_route_template="/api/v1/courses/:course_id/lessons/:lesson_id/ai-jobs", http_status_class="2xx"}
```

Mỗi runtime có đúng **8 instrument** (8 "đồng hồ đo"): 3 cho request nhận vào, 3 cho lời gọi ra ngoài (dependency), 1 cho CPU, 1 cho RAM. Ngoài ra có 4 gauge (đồng hồ đo giá trị hiện tại) về hàng đợi, do Collector lấy từ RabbitMQ.

Tên trong Prometheus dài hơn tên trong code. Exporter tự thêm đuôi `_total` cho bộ đếm và `_seconds` cho thời gian. Vì vậy `lms_dependency_request_count` trong code thành `lms_dependency_request_count_total` khi truy vấn.

### 2.2. Trace

Tên span theo đúng bốn mẫu, do bốn chỗ trong code đặt. Testbed giữ **100% trace** (`AlwaysOnSampler`).

| Loại | Mẫu tên | Ví dụ | Nơi tạo |
| --- | --- | --- | --- |
| `SERVER` | `<METHOD> <route template>` hoặc `<METHOD> unmatched` | `POST /internal/v1/ai/jobs` | `createHttpTelemetryMiddleware` |
| `CLIENT` | `<dependency_identity> <operation>` | `ai-llm-provider POST chat/completions` | `observeDependency` |
| `PRODUCER` | `lms.commands publish <command_name>` | `lms.commands publish ai.job.run` | `RabbitMqCommandPublisher` |
| `CONSUMER` | `<queue> process` | `ai-worker--run-ai-job-v1 process` | `RabbitMqCommandConsumer` |

### 2.3. Log

Dòng dưới là ví dụ dựng theo code cho case C6: `identity` bị treo nên `gateway` không lấy được service token. `trace_id` và `span_id` để trống vì không chép từ một lần chạy cụ thể.

```json
{
  "timestamp": "2026-11-17T07:30:12.345Z",
  "level": "ERROR",
  "message": "Dependency gateway-identity-token POST /internal/v1/auth/service-token lỗi timeout",
  "service.name": "gateway",
  "service.version": "0.1.0",
  "service.instance.id": "gateway-compose-1",
  "trace_id": "<32 ký tự hex>",
  "span_id": "<16 ký tự hex>",
  "dependency_identity": "gateway-identity-token",
  "error_type": "timeout",
  "event": "dependency.failure",
  "operation_name": "POST /internal/v1/auth/service-token"
}
```

Trường chẩn đoán chỉ được nằm trong allowlist (danh sách cho phép) 10 trường: `event`, `event_id`, `error_type`, `dependency_identity`, `operation_name`, `http_method`, `http_route`, `http_status_code`, `duration_ms`, `outcome`. Trường khác bị **bỏ hẳn** trước khi ghi.

### 2.4. Sợi chỉ nối ba loại

```text
Metric : lms_dependency_error_count_total{dependency_identity="gateway-identity-token"} tăng lúc 07:30
   │  lọc theo service_name + thời gian (metric KHÔNG mang trace_id)
   ▼
Trace  : span CLIENT lỗi "gateway-identity-token POST /internal/v1/auth/service-token"
   │  cùng trace_id + span_id
   ▼
Log    : event=dependency.failure, error_type=timeout
```

**Từ metric sang trace không có đường tắt.** Metric chưa có exemplar, tức một `trace_id` mẫu đính kèm số liệu. Vì vậy phải lọc trace theo service, route và thời gian.

---

## 3. Bên trong mỗi runtime

**Ý chính: mọi telemetry do hai package dùng chung tạo ra.** `@aiops-lms/observability` lo khởi động, span SERVER, RED, log; `@aiops-lms/common` lo span CLIENT/PRODUCER/CONSUMER và metric dependency. Như một chung cư mà mọi căn hộ lắp cùng loại camera ở cùng vị trí: hình ở mọi tầng so sánh được với nhau.

### 3.1. Khởi động: gắn "thẻ căn cước" trước khi mở cửa

`main.ts` mỗi runtime gọi `startTelemetry(...)` **trước khi** import ứng dụng. Hàm này (`telemetry-bootstrap.ts`):

- bắt `service.name` thuộc đúng 11 giá trị `RUNTIME_SERVICE_NAMES` (`telemetry-config.ts`), sai thì runtime không khởi động;
- gắn đúng ba thông tin danh tính `service.name`, `service.version`, `service.instance.id`; tắt tự dò môi trường để không gửi hostname, biến môi trường;
- bật trace 100% và lan truyền (propagation, tức chuyển "số hồ sơ" `traceparent` sang bước sau) theo W3C Trace Context;
- gửi metric mỗi 5 giây (`OTEL_METRIC_EXPORT_INTERVAL`), span và log theo lô chạy nền; đăng ký `process.cpu.time` và `process.memory.usage` (RSS, RAM thật process chiếm).

Nguyên tắc: **telemetry hỏng không được làm hỏng nghiệp vụ.** Collector chết thì request vẫn chạy, chỉ mất dữ liệu.

### 3.2. Middleware HTTP: span SERVER + RED + access log

`createHttpTelemetryMiddleware` bọc **mọi** request HTTP. Khi response xong, nó:

1. **Kết thúc span `SERVER`**, đặt tên `<METHOD> <route template>` (đường dẫn mẫu `/api/v1/courses/:course_id`, không phải đường dẫn thật chứa ID); không khớp route thì `unmatched`. 5xx hoặc client bỏ ngang thì span `ERROR` kèm `error.type`.
2. **Cộng 3 metric RED** với nhãn `http_method` (method lạ thành `_OTHER`), `http_route_template`, `http_status_class` (`1xx`…`5xx`, `client_aborted`, `exception`). Metric lỗi **chỉ** đếm 5xx và request bị ngắt; 4xx nghiệp vụ (sai mật khẩu, thiếu quyền) không phải lỗi hệ thống.
3. **Ghi đúng một dòng log** trong context của span: `http.server.error` (`ERROR`) khi lỗi, `http.server.request` cho còn lại (`INFO`, 4xx là `WARN`). Access log bỏ qua `/health`.

### 3.3. `observeDependency`: span CLIENT + 3 metric + log lỗi

**Ý chính: mọi lời gọi ra ngoài đi qua một cổng soát vé duy nhất.** `observeDependency(dependencyIdentity, operation, run)`:

- mở span `CLIENT` `<dependency_identity> <operation>`;
- cộng `lms_dependency_request_count_total`, `lms_dependency_error_count_total`, ghi `lms_dependency_duration_seconds`, nhãn `dependency_identity`, `operation_name`, `status`;
- khi lỗi: `error.type` = `timeout` hoặc `unavailable`, span `ERROR`, và ghi log `event=dependency.failure` **trong context của span lỗi**, nên `span_id` của log trỏ đúng span đó. Lỗi caller coi là kết quả nghiệp vụ thì `status=expected_failure`, không tính lỗi.

Nơi dùng: repository Prisma của 6 service (`<service>-postgres`), MinIO (`media-minio`), SMTP (`notification-smtp smtp.send`), LLM (`ai-llm-provider`), tải JWKS (`<service>-identity-jwks GET jwks`), `HttpQueryClient` (mọi cạnh HTTP giữa service, kể cả lấy token `<caller>-identity-token`) và proxy gateway (`gateway-<service>`, operation chỉ là method). Span của 13 cạnh HTTP nghiệp vụ có thêm `peer.service`, ghi tên service đích (bảng `HTTP_DEPENDENCY_PEERS`). Cạnh xin token và tải JWKS **không có** trường này, nên muốn biết đích phải suy từ tên cạnh. Đo 30/10/2026: **38 cặp (service, dependency_identity)**.

### 3.4. RabbitMQ: span PRODUCER/CONSUMER giữ trace không đứt

**Ý chính: "số hồ sơ" được kẹp trong phong bì command**, như hồ sơ gửi bưu điện vẫn giữ số dù người nhận mở thư sau vài giây.

```text
span SERVER của ai: use case ghi command vào outbox, kèm traceparent đang chạy (outbox.ts)
   ▼
relay outbox chạy nền (KHÔNG có span hoạt động): lấy traceparent trong phong bì làm cha
   → span PRODUCER "lms.commands publish ai.job.run", tiêm context vào header AMQP
   ▼
ai-worker đọc header → span CONSUMER "ai-worker--run-ai-job-v1 process" → span CLIENT của worker
```

- PRODUCER/CONSUMER mang `dependency_identity=<service.name của process>-rabbitmq`, `operation_name` `publish`/`consume`. Chỉ CONSUMER có `messaging.message.id`.
- **Span PRODUCER thuộc process chạy relay**: outbox của `notification` có thể do `notification` hoặc `notification-worker` phát (catalogue mục 2).
- Consumer lỗi thì publish lại (`x-attempt` tăng), hết lượt vào `<queue>.error`.
- **Không có metric `lms_dependency_*` cho RabbitMQ**, chỉ có span; độ sâu queue do Collector thu từ broker (mục 4).

### 3.5. Log có cấu trúc

`StructuredLogger` thay logger NestJS ở 11 runtime. Mỗi lần ghi tạo một dòng JSON ra stdout và một bản ghi OTel gửi tới Loki. Hai lớp bảo vệ: allowlist trường (mục 2.3) và bộ che token `Bearer`/`Basic`, JWT, mật khẩu trong URL, `password=…`, email. Chỉ có ba `event`: `http.server.request`, `http.server.error`, `dependency.failure`. **Worker không ghi log khi xử lý command**: lỗi worker chỉ thấy qua span CONSUMER và `dependency.failure`. Trong run khỏe, 4 worker không có dòng log nào ngoài access log của probe (mục 10.2). Probe là lời gọi `/ready` hoặc `/health` mà Docker gửi định kỳ để hỏi "còn sống không".

### 3.6. Không có auto-instrumentation ("tự gắn camera")

Gói auto-instrumentation của OpenTelemetry tự sinh span cho thư viện HTTP, driver DB… Testbed **không dùng**: `@aiops-lms/observability` không phụ thuộc gói `instrumentation-*` nào, `NodeSDK` dựng không có instrumentation. Mọi span do bốn chỗ trên tạo bằng tay.

| Được | Mất |
| --- | --- |
| Tên span, tên thao tác hữu hạn, ổn định (`course-postgres lesson.find-by-id` thay vì câu SQL) | Chỗ không bọc thì **không có span**: lệnh ghi outbox, vòng relay, vòng lặp `scheduler-worker` |
| Không lộ SQL, URL chứa ID, header | Không có số liệu "miễn phí" như pool kết nối, event loop |
| Nhãn ít, khớp allowlist | Tín hiệu mới phải sửa code (ADR-006 cho phép loại thay đổi này) |

---

## 4. Đường đi của dữ liệu

**Ý chính: runtime chỉ biết một địa chỉ `otel-collector:4318`; Collector là bưu cục phân loại chia ba loại thư về ba kho.**

```text
11 runtime LMS (OTel SDK)                 RabbitMQ (không có SDK, cổng 15692)
   │ OTLP/HTTP /v1/traces,/v1/metrics,/v1/logs   │ Collector đi thu mỗi 5 giây
   ▼                                            ▼
OTel Collector (256 MiB): memory_limiter 192 MiB → batch (1 giây hoặc 512 bản ghi)
   ├─ traces           → Tempo :3200       (1536 MiB, giữ 24 giờ)
   ├─ metrics          → exporter :8889 ─┐
   ├─ metrics/rabbitmq → exporter :8889 ─┴→ Prometheus :9090 thu mỗi 5 giây (512 MiB, 24 giờ/512 MB)
   └─ logs             → Loki :3100        (512 MiB, giữ 24 giờ)
Grafana :3008 đọc cả ba kho, nhảy log ↔ trace
```

- **Chỉ ba danh tính** thành nhãn metric (`service_name`, `service_version`, `service_instance_id`). Loki chỉ đánh chỉ mục `service_name`; `trace_id`, `span_id`, mức log, trường chẩn đoán là structured metadata (đính kèm từng dòng, lọc được nhưng không làm chỉ mục).
- **Metric broker** `rabbitmq_detailed_queue_messages` (và hậu tố `_ready`, `_unacked`), `rabbitmq_detailed_queue_consumers`: Collector chỉ giữ queue mẫu `<worker>--<command>-v<n>` (và `.error`) của `media-worker`, `notification-worker`, `ai-worker`, gắn `service_name` = worker tiêu thụ và `dependency_identity=<worker>-rabbitmq`. Có 24 queue (12 chính, 12 `.error`). Queue thuộc **bên nhận**.
- Exporter trace/log của Collector thử lại tối đa 30 giây, hàng đợi 256 lô **trong RAM**: Collector khởi động lại là mất phần đang chờ. Bản một máy, không HA, không lưu trữ dài hạn.

---

## 5. Quy tắc nhãn

**Ý chính: nhãn chỉ mang giá trị hữu hạn.** Prometheus như tủ hồ sơ: mỗi tổ hợp nhãn là **một ngăn kéo**. Nhãn chứa mã học viên thì mỗi học viên một ngăn, tủ nổ tung. Đó là high cardinality, "nhãn có quá nhiều giá trị khác nhau" ([khái niệm nền 6.4](02-basic-concepts.md)).

Ba lớp chặn (`service-metrics.ts`, `metrics-smoke.mjs`):

1. **Allowlist 8 khóa** `METRIC_ATTRIBUTE_KEYS`: `http_method`, `http_route_template`, `http_status_class`, `dependency_identity`, `operation_name`, `status`, `exchange`, `routing_key` (hai khóa cuối chưa instrument nào dùng). Nhãn khác bị xóa trước khi gửi.
2. **Tối đa 512 tổ hợp** mỗi instrument; vượt thì dồn vào dãy "tràn", không giữ ID gốc.
3. **Danh sách cấm** trong smoke: `trace_id`, `span_id`, `request_id`, `user_id`, `principal_id`, `event_id`, `run_id`, `fault_type`, `fault_id`, `root_cause_service`, `url`, `path`… Cấm `fault_type`, `root_cause_service` còn vì **ground truth không được rò vào telemetry**, nếu không AI "nhìn đáp án".

### 5.1. Bản sửa 17/11/2026 (Gate R)

Gate R là cổng kiểm sau refactor. Hai lỗi nhãn dưới đây làm hỏng dữ liệu đầu vào của AI nên phải sửa trước khi qua cổng (commit `047050f`).

|  | Trước | Sau |
| --- | --- | --- |
| `operation_name` của `HttpQueryClient` | Đường dẫn thật chứa ID (`GET /internal/v1/courses/<uuid>/lessons/<uuid>/ai-context`): mỗi bài học một dãy số liệu | Route template `GET /internal/v1/courses/:courseId/lessons/:lessonId/ai-context`. Caller truyền `path` mẫu + `params`; `resolveRoutePath` thay giá trị và URL-encode khi gửi; thiếu tham số là lỗi lập trình, không gửi |
| Identity khi publish RabbitMQ lỗi | Chuỗi chung `rabbitmq`, không có trong danh mục | `<service>-rabbitmq` của process phát; span PRODUCER ghi lỗi gốc (`recordException`), `error.type` và log `dependency.failure` |

`metrics-smoke` thêm bước: mọi `operation_name` của `lms_dependency_*` không chứa UUID hay số ID, và phải có ít nhất một template `/:tham_so`. Lần chạy 17/11/2026: **186 tổ hợp, đạt** (resilience policy mục 9).

Lưu ý khi đọc code: tên tham số phía gọi và phía nhận khác nhau. Span CLIENT của `ai-worker` ghi `…/:courseId/lessons/:lessonId/ai-context`, span SERVER của `course` ghi `…/:course_id/lessons/:lesson_id/ai-context`. Ghép hai đầu một cạnh bằng quan hệ cha–con của span, không so chuỗi.

### 5.2. Histogram: vì sao p95 đọc được chỉ là xấp xỉ

Thời gian không được lưu từng giá trị mà được **đếm theo khoảng** (bucket). Có 11 biên, tính bằng giây: 0,005; 0,01; 0,025; 0,05; 0,1; 0,25; 0,5; 1; 2,5; 5; 10, cộng một khoảng "lớn hơn 10". p95 là mốc mà 95% lời gọi nhanh hơn ([file 02](02-basic-concepts.md) mục 8.1). Khi tính p95, công cụ chỉ biết mỗi khoảng có bao nhiêu lời gọi, nên nó giả định các lời gọi rải đều trong khoảng. Hai hệ quả, đều gặp trong số đo thật:

- **Sai lệch trong một khoảng.** Khi thêm 200 ms vào PostgreSQL, mọi lời gọi mất khoảng 204 ms và rơi vào khoảng 0,1–0,25. Trung vị tính ra 0,1 + 50% × 0,15 = **0,175 giây**, thấp hơn thực tế. Ở C6, lời gọi chậm nhất là 5,002 giây, vừa quá mốc 5 nên rơi vào khoảng 5–10, và p95 đọc ra tới **9,73 giây**.
- **Trần 10 giây.** Lời gọi LLM của C3 mất 30–35 giây, rơi vào khoảng "lớn hơn 10". p95 không thể vượt 10. Muốn thấy độ lớn thật phải xem trung bình (`duration_mean` = tổng thời gian chia số lời gọi): thử ngày 18/11/2026, nó tăng từ 1,2 ms lên 31,7 giây.

Vì vậy p95 ở testbed tốt để nói "có chậm bất thường", không tốt để nói "chậm chính xác bao nhiêu".

---

## 6. Đọc trace mẫu W6 và đi một vòng trong Grafana

### 6.1. Cây span W6 "AI soạn bài"

**Ý chính: một trace W6 đi qua 6 runtime và một quãng chờ hàng đợi.** Cây dưới **chụp từ Tempo** ngày 17/11/2026 trên stack dựng mới theo README (job sinh quiz, provider AI giả, 37 span); lược bớt vài span PostgreSQL và phần `media-worker`. Bản đầy đủ ở [`06-stack-and-workflows-guide.md`](06-stack-and-workflows-guide.md) mục F6.

```text
POST /api/v1/*path                                              [gateway]   SERVER 26.2ms  ← span gốc
  gateway-course POST                                           [gateway]   CLIENT 24.7ms
    POST /api/v1/courses/:course_id/lessons/:lesson_id/ai-jobs  [course]    SERVER 23.1ms
      course-postgres course.find-by-id / lesson.find-in-course [course]    CLIENT
      course-media GET /internal/v1/media/usages/by-owner       [course]    CLIENT  6.5ms
        GET /internal/v1/media/usages/by-owner                  [media]     SERVER  4.5ms
      course-ai POST /internal/v1/ai/jobs                       [course]    CLIENT 11.3ms
        POST /internal/v1/ai/jobs                               [ai]        SERVER  9.3ms  ← ghi job + outbox
          ai-postgres document.get-texts / job.create           [ai]        CLIENT
          lms.commands publish ai.job.run                       [ai]        PRODUCER 0.8ms ← relay gửi sau
            ai-worker--run-ai-job-v1 process                    [ai-worker] CONSUMER 45.4ms
              ai-postgres job.claim                             [ai-worker] CLIENT  2.1ms
              ai-worker-course GET /internal/v1/courses/:courseId/lessons/:lessonId/ai-context   [ai-worker] CLIENT
                GET /internal/v1/courses/:course_id/lessons/:lesson_id/ai-context              [course]    SERVER
              ai-llm-provider POST chat/completions             [ai-worker] CLIENT  2.2ms
              ai-postgres invocation.record                     [ai-worker] CLIENT  1.3ms
              ai-worker-course POST /internal/v1/courses/:courseId/lessons/:lessonId/ai-quizzes  [ai-worker] CLIENT 29.0ms
                POST /internal/v1/courses/:course_id/lessons/:lesson_id/ai-quizzes             [course]    SERVER 27.4ms
                  course-postgres quiz.create                   [course]    CLIENT 22.4ms
                    lms.commands publish media.markdown-usage.synchronize   [course] PRODUCER → [media-worker] CONSUMER
              ai-postgres job.complete                          [ai-worker] CLIENT  1.8ms
```

Cách đọc:

1. **Tìm span gốc.** `tracing-smoke` đòi đúng một span gốc thuộc `gateway`; hai span gốc nghĩa là trace bị đứt.
2. **Đi xuống theo chiều sâu, tìm span đỏ** (`ERROR`, có `error.type`). Đây cũng là cách `base-manual-auto` làm. Nó là phương pháp đối chứng mô phỏng quy trình của một kỹ sư trực: theo span `CLIENT` lỗi hoặc chậm **sâu nhất**, kết luận service sở hữu nó.
3. **Khoảng hở PRODUCER → CONSUMER là thời gian chờ trong queue.** Không có metric "tuổi message cũ nhất", nên catalogue mục 1.5 đề xuất suy thời gian chờ từ chính khoảng hở này.
4. **Trace dài hơn request.** Gateway trả 202 ngay; phần `ai-worker` chạy sau.
5. **Span PRODUCER thuộc process relay** (ở W6 là `ai`).

Span SERVER của gateway mang route bắt-tất-cả của proxy (`@All('*path')` dưới tiền tố `api/v1`); trên Tempo tên span là `POST /api/v1/*path` (đã kiểm ngày 17/11/2026). Hệ quả: RED theo route của gateway không tách từng API, phải xem span SERVER của service phía sau.

### 6.2. Metric → trace → log trong Grafana (sau khi chạy C6)

1. Mở `http://127.0.0.1:3008`, đăng nhập bằng `GRAFANA_ADMIN_USER`/`GRAFANA_ADMIN_PASSWORD` (mẫu local `admin`/`grafana-local-only`).
2. **Dashboards → "AIOps LMS" → "AIOps LMS — Service overview"** (giờ UTC), chọn biến `service`.
3. Panel **Error ratio** của `gateway` tăng. Bấm vào đường, chọn **"Trace lỗi của gateway"**: Grafana mở TraceQL (ngôn ngữ truy vấn trace) `{ resource.service.name = "gateway" && kind = server && status = error }`.
4. Mở một trace: span đỏ sâu nhất là `gateway-identity-token POST /internal/v1/auth/service-token`; **không có span nào của `course`** vì request chưa tới đích (G7, mục 8).
5. Trên span chọn **"Logs for this span"**: LogQL `{service_name="gateway"} | trace_id="<trace>"`, ±5 phút → thấy dòng `dependency.failure` như mục 2.3.
6. Đối chiếu số: panel **"Dependency lỗi"** có dãy `gateway / gateway-identity-token / timeout` (hoặc `unavailable`).

### 6.3. Đi ngược: log → trace → metric

Trong **Explore → Loki**: `{service_name=~".+"} | event="dependency.failure" | error_type="timeout"`. Bấm trường `trace_id` (link "Xem trace") để mở Tempo. Lấy `dependency_identity` và thời điểm sang **Explore → Prometheus**:

```promql
sum by(service_name,dependency_identity,status)(increase(lms_dependency_request_count_total{status=~"timeout|unavailable"}[1m]))
```

Không thêm `or vector(0)`: lúc khỏe, dãy lỗi **không tồn tại** chứ không bằng 0, và README dặn không che chỗ thiếu bằng số 0.

---

## 7. Smoke observability: mỗi bài chứng minh điều gì

**Ý chính: "camera có quay" phải chứng minh trên container thật.** Smoke là bài kiểm nhanh chạy trên cả hệ thống. `pnpm run test:observability` (từ `lms/`) dựng `docker-compose/compose.full.yaml` sạch với telemetry bật, TTL service token 60 giây, chạy 7 workflow regression làm traffic, chờ 15 giây, rồi chạy năm smoke theo thứ tự cố định (`tracing` tạo ra lỗi để `logs` và `acceptance` kiểm; `metrics` dừng worker nên chạy cuối).

| Smoke | Chứng minh |
| --- | --- |
| `stack-smoke` | Ống dẫn thông, không cần LMS: gửi thẳng vào Collector một span, metric, log giả có mã đánh dấu, tìm thấy ở Tempo, Prometheus, Loki; Grafana có 3 datasource |
| `tracing-smoke` | (a) 9 luồng (đăng nhập, đăng ký, soạn khóa học, upload media, usage markdown, thông báo hàng loạt, job AI, trích văn bản, dọn media): mỗi luồng một trace đủ service, đúng một span gốc đúng chủ, đủ span bắt buộc, không span lỗi. (b) C6: pause `identity` → login 5xx tại `gateway-identity`, không span `identity`; token người dùng còn hạn vẫn 200; sau TTL + 5 giây lỗi tại `gateway-identity-token`, không span `course`; `unpause` thì phục hồi |
| `logs-smoke` | Loki chỉ có nhãn `service_name`; 11 runtime có log; `trace_id`/`span_id` của log trỏ tới span thật đúng service; `dependency.failure` trỏ tới span **lỗi**; không lộ token/mật khẩu; đo độ trễ request → log |
| `acceptance-smoke` | Qua Grafana: datasource khỏe, liên kết trace ↔ log; dashboard provision, UTC, ≥ 10 panel; biến `service` đúng 11 runtime; mọi panel có dữ liệu; link "Dependency lỗi" → TraceQL → Loki chạy được; độ trễ ba tín hiệu ≤ 60 giây |
| `metrics-smoke` | RED, CPU, RSS 11 runtime; không nhãn cấm; đủ cạnh dependency của từng service, có histogram; `operation_name` không chứa ID; 24 queue đúng chủ, mỗi queue chính 1 consumer; dừng `notification-worker` → consumer 0, command sai làm backlog tăng, bật lại → drain và command sai vào `.error`; đo độ trễ request → metric |
| `queue-scrape.test.mjs` | Không cần Docker: regex giữ queue trong `otel-collector.yaml` khớp mọi queue của `contracts` và `.error`, loại queue lạ |

---

## 8. Giới hạn và khoảng trống

**Ý chính: camera có góc chết, và RCA engine phải được thiết kế biết trước chúng.** Bảng dưới tóm tắt; giải thích từng dòng ở sau bảng.

| # | Góc chết | Đụng tới case | Hiện trạng (28/12/2026) |
| --- | --- | --- | --- |
| G1 | Không thấy pool kết nối và phía máy chủ PostgreSQL | C2 | Chưa làm |
| G2 | `scheduler-worker` không có span gốc cho mỗi lần chạy job | C4 | Chưa làm |
| G3 | Trace nhiễu từ probe và vòng thăm dò | mọi case | Đã lọc ở export và feature |
| G4 | Telemetry đến muộn tới ~10 giây | mọi case | Pipeline đã tính vào |
| G5 | Tempo hết RAM khi truy vấn nhiều trace | mọi case | Đã nâng RAM, tải tuần tự |
| G6 | Container bị pause mất lô span cuối | C6 | Dùng cờ im lặng thay thế |
| G7 | Cầu dao làm service đích biến mất khỏi trace | C6 | Đã dịch tên cạnh sang service đích |
| G8 | Runtime ngừng mà metric vẫn "còn" ~5 phút | C6 | Dùng bộ đếm CPU để nhận ra |

- **G1 — pool PostgreSQL.** Không có metric "bao nhiêu kết nối đang dùng, chờ bao lâu", và không có `postgres-exporter`. C2 chỉ hiện ra dưới dạng mọi thao tác `course-postgres` cùng chậm. Telemetry không phân biệt được "database chậm" với "hết chỗ trong pool". Pilot C2 ở tải cao điểm cho thấy khác biệt này có thật: 75–81% request lỗi `504` vì cạn pool ([file 04](04-testbed-architecture.md) mục 3).
- **G2 — job của scheduler.** Vòng lặp của `scheduler-worker` không mở span, nên mỗi câu truy vấn và lời gọi dọn media là một **trace riêng**. `scheduler` và `scheduler-worker` cũng không nối nhau, vì worker nhận việc qua DB. Không có trace nào kể trọn "một lần dọn media"; phải ghép bằng thời gian.
- **G3 — nhiễu.** Docker gọi `/ready` mỗi 5 giây ở 10/11 runtime (gateway dùng `/health`), mỗi lần sinh một trace. `scheduler-worker` thăm dò DB mỗi giây, thêm khoảng 3 trace mỗi giây (data dictionary v2; tính từ code ra ít nhất 4, chưa đo riêng). Nếu không lọc, số trace và tốc độ request bị thổi phồng. Phải lọc theo tên route hoặc thao tác, **không** bỏ cả service.
- **G4 — độ trễ thu thập.** Log đến sau khoảng 2 giây, trace 2,5 giây, metric 4–10 giây (5 giây runtime gửi, cộng 5 giây Prometheus đi thu). Bộ phát hiện vì vậy luôn biết muộn hơn thực tế tới 10 giây.
- **G5 — Tempo hết RAM.** Tempo từng bị hệ điều hành giết ở mức 512 MiB (18/11) và 1 GiB (20/11/2026, khi tải 14.016 trace của pilot C3). Nay là 1536 MiB, và export tải trace tuần tự (mục 10.4). Mọi kho chỉ giữ dữ liệu 24 giờ, nên phải export ngay sau run.
- **G6 — mất span cuối.** Khi `identity` bị `docker pause`, span của khoảng 2 giây trước đó không tới Tempo, dù log cùng lúc đã vào Loki. Cơ chế chưa kiểm chứng. Vì vậy không suy thời điểm lỗi từ "span cuối của `identity`"; đáp án lấy thời điểm từ bộ gây lỗi.
- **G7 — cầu dao.** Sau 3 lỗi liên tiếp, `HttpQueryClient` từ chối ngay mà không gọi mạng. Trace chỉ còn span phía gọi, có `circuit_breaker_open=true`, không có span nào của service đích. Muốn quy lỗi đúng chỗ phải dịch tên cạnh sang service đích, ví dụ `gateway-identity-token` → `identity`. RCA engine làm việc này bằng một bảng tra cố định (`owner-map-v1.json`).
- **G8 — metric đứng yên.** Collector giữ giá trị cuối của một runtime đã ngừng thêm khoảng 5 phút. "Vẫn có mẫu" không chứng minh runtime còn sống. Chi tiết ở mục 10.1.

Khoảng trống phụ: không có metric publish/consume RabbitMQ ở runtime, độ trễ outbox, tuổi message cũ nhất; worker không log khi xử lý command; `message_id` chỉ trên span CONSUMER; không có metric nghiệp vụ, network, disk, event loop; ghi outbox không có span.

---

## 9. Bộ phát hiện và RCA engine đọc gì

**Ý chính: chúng không đọc thẳng Prometheus, Tempo hay Loki.** Mỗi run được đóng gói thành file (mục 10.5). Pipeline cắt file đó thành các **cửa sổ thời gian**, rồi tính cho mỗi cửa sổ vài con số tóm tắt gọi là **feature**. Bộ phát hiện (detector) và RCA engine chỉ nhìn các con số này, cộng với trace và log để trích bằng chứng.

### 9.1. Ba bảng feature

Cửa sổ dài 30 giây, trượt mỗi 15 giây. Một run 48 phút cho khoảng 190 cửa sổ.

| Bảng | Một dòng là | Các cột chính |
| --- | --- | --- |
| `service_windows` | một service trong một cửa sổ | tốc độ request, tỉ lệ lỗi, p50/p95/p99, CPU, RAM, tỉ lệ trace lỗi, tỉ lệ log lỗi |
| `edge_windows` | một cạnh (bên gọi → dependency) | số lời gọi, tỉ lệ lỗi, tỉ lệ timeout, thời gian trung bình và p95 |
| `queue_windows` | một queue của một worker | số message chờ, số message đang xử lý, số consumer |

Ba luật tính, đều nhằm tránh đọc sai dữ liệu:

- **Thiếu dữ liệu thì để trống, không điền 0.** Không có lời gọi nào nghĩa là không biết nhanh hay chậm; điền 0 giây sẽ thành "rất nhanh".
- **Bỏ nhiễu theo một bộ luật cố định** (`noise.v1`): route `/ready`, `/health` và thao tác `ping` tới MinIO không được tính.
- **Chỉ dùng cửa sổ đã đủ dữ liệu.** Pipeline bỏ các cửa sổ kết thúc sau mốc "lúc bắt đầu export trừ 10 giây", vì metric có thể chưa tới kịp. Cái giá là mất 2–3 cửa sổ cuối mỗi run.

### 9.2. Mười một tín hiệu mà detector xem

Không phải feature nào cũng là triệu chứng. Detector chỉ xem 11 tín hiệu (`signals.v1`):

| Nguồn | Tín hiệu |
| --- | --- |
| Metric, theo service (3) | tỉ lệ lỗi; p95 của request; p95 của các lời gọi ra ngoài |
| Metric, theo cạnh (3) | tỉ lệ lỗi; tỉ lệ timeout; p95 |
| Metric, theo queue (3) | message chờ; message đang xử lý; số consumer (bất thường khi **giảm**) |
| Trace (1) | tỉ lệ span lỗi |
| Log (1) | tỉ lệ log lỗi |

**Tốc độ request, số lời gọi, CPU và RAM không nằm trong danh sách.** Lý do: tải tăng vào giờ cao điểm là chuyện hợp lệ. Nếu coi đó là triệu chứng, detector sẽ báo động mỗi khi có đông người học. CPU chỉ được dùng làm "nhịp tim" để biết runtime còn sống (mục 10.1).

9 trên 11 tín hiệu đến từ metric, và cờ im lặng cũng suy từ metric. Vì vậy metric là nguồn không thể thiếu. Thí nghiệm bỏ hẳn metric (`drop-m`) xác nhận điều này: detector chỉ còn bắt được 5/16 run có lỗi (findings F8). Các lỗi chỉ gây chậm mất hết dấu vết, vì trace và log chỉ góp tín hiệu *tỉ lệ lỗi*, không góp tín hiệu *độ trễ*.

### 9.3. Quy triệu chứng về service nào

Một triệu chứng phải được gắn cho một service cụ thể. Có bốn quy ước:

- Cạnh chậm hoặc lỗi được gắn cho **bên gọi**, vì đó là nơi đo được. Ví dụ `course-postgres` chậm thì gắn cho `course`.
- Queue được gắn cho **worker tiêu thụ** nó.
- Span PRODUCER thuộc process chạy relay, không nhất thiết là service ra lệnh.
- Lỗi xác thực hiện ở cạnh `<caller>-identity-token` của bên gọi; RCA engine dịch nó về `identity`.

Danh sách nghi phạm gồm 10 `service.name`, không có `gateway`. Tên như `course-postgres` không phải nghi phạm, chỉ là bằng chứng. Mỗi nghi phạm được kèm tối đa 5 bằng chứng, mỗi cái trỏ tới một `trace_id`/`span_id`, hoặc một metric với nhãn và thời gian. Cách tính điểm ở [`08-ai-rca-design.md`](08-ai-rca-design.md) và [`14-week-16-anomaly-detection.md`](14-week-16-anomaly-detection.md) mục 3.

---

## 10. Đóng gói telemetry của một run và các phát hiện khi làm

**Ý chính:** các kho chỉ giữ dữ liệu 24 giờ, nên mỗi run phải được "đóng gói đoạn phim" thành file rồi kiểm xem phim có đủ không. Phần này dựng ở tuần 13 và được sửa tiếp tới tuần 19. Trong lúc làm, nhóm phát hiện thêm vài góc chết; mỗi mục dưới đây nói phát hiện đó và cách pipeline đang xử lý. Lệnh chạy ở [`06-stack-and-workflows-guide.md`](06-stack-and-workflows-guide.md) phần J.

### 10.1. Runtime ngừng mà metric vẫn còn ~5 phút

Khi một runtime chết hoặc bị `docker pause`, Collector vẫn xuất **giá trị cuối** của nó thêm khoảng 5 phút. Prometheus vì vậy vẫn có mẫu mỗi 5 giây, chỉ là giá trị **đứng yên**. Giống như camera hỏng nhưng màn hình vẫn hiện khung hình cuối cùng: nhìn thì tưởng mọi thứ ổn.

**Cách nhận ra.** Process đang sống luôn tốn một chút CPU, khoảng 0,004 giây mỗi 5 giây. Vì vậy bộ đếm CPU phải luôn tăng. Bộ đếm đứng yên nghĩa là runtime đã ngừng. Thử ngày 17/11/2026: dừng `scheduler` 70 giây, bộ đếm đứng ở `7.484935` suốt lúc dừng rồi tăng lại khi chạy tiếp.

Cờ `telemetry_silent` (im lặng) được tính ở hai nơi, và hai nơi có nghĩa hơi khác nhau:

| Nơi | Bật khi | Dùng để |
| --- | --- | --- |
| Phiếu chất lượng của run | CPU không tăng lâu hơn 30 giây, ở bất kỳ đâu trong run | Ghi nhận run có runtime ngừng |
| Mỗi cửa sổ feature | CPU không tăng trong cả cửa sổ | Đầu vào của detector và RCA engine |

**Ảnh hưởng tới kết quả.** Ở cửa sổ im lặng, các feature khác của service để trống, vì service không làm gì để mà đo. Bản thân cờ im lặng được coi là bất thường: mọi detector luôn tính nó là vượt ngưỡng, và RCA engine cho thành phần "mức bất thường" điểm tối đa. Đây là bằng chứng trực tiếp nhất của C6.

**Đã kiểm trên `identity`.** Trong 22 run test, đúng 4 run C6 có `telemetry_silent:identity`, và không run nào khác có cờ này.

### 10.2. Log của worker là `not_instrumented`

Bốn worker không ghi log khi xử lý command. Dòng log duy nhất của chúng trong run khỏe là access log của probe, mà export đã bỏ. Kiểm chất lượng ghi trạng thái này là `not_instrumented`, tức "chưa gắn camera log". Nó khác `no_traffic`, tức "có camera nhưng không ai đi qua". Trạng thái này không làm phiếu chất lượng xấu đi.

Hệ quả: ở phía worker, lỗi chủ yếu thấy qua span và metric. Log chỉ có khi một lời gọi ra ngoài của worker thất bại (`dependency.failure`).

### 10.3. Bộ đếm lỗi "mới sinh" giữa run

Lúc khỏe, bộ đếm lỗi **chưa tồn tại**. Lỗi đầu tiên mới tạo ra nó. Hàm `increase()` của Prometheus cần hai mẫu để tính hiệu, nên có thể bỏ sót đúng đợt lỗi đầu tiên. Pipeline vì vậy lưu giá trị thô và tự tính mức tăng, theo ba luật:

1. Mức tăng là tổng các hiệu dương giữa hai mẫu liên tiếp.
2. Bộ đếm xuất hiện **giữa** run thì coi giá trị trước đó là 0. Bộ đếm có **từ đầu** run thì lấy mẫu đầu làm mốc.
3. Giá trị tụt xuống nghĩa là process khởi động lại, nên đếm tiếp từ 0.

Ví dụ minh họa: giữa run xuất hiện bộ đếm lỗi với các mẫu 3, 7, 7. Lấy hiệu các mẫu có sẵn chỉ được 7 − 3 = 4 lỗi. Pipeline tính (3 − 0) + (7 − 3) = 7 lỗi, đúng với thực tế.

### 10.4. Tải trace từ Tempo: nặng và dễ mất dữ liệu

Tempo không có lệnh "xuất hết". Export phải *tìm* danh sách trace, rồi *tải* từng cái, mỗi cái khoảng 0,1 giây. Hai rủi ro là làm Tempo hết RAM (G5) và bỏ sót trace mà không biết. Cách làm hiện tại:

1. **Tìm theo lát 30 giây.** Lát nào chạm giới hạn 1.000 kết quả thì chia đôi, nhỏ nhất 2 giây.
2. **Lát 2 giây vẫn chạm giới hạn** thì hỏi lại với giới hạn 20.000. Bước này thêm ở tuần 19. Lý do: Tempo trả về mọi trace *đang diễn ra* trong lát, không chỉ trace bắt đầu trong lát. Ở cao điểm, một lát 2 giây có 4.238 trace đang diễn ra nhưng chỉ 111 trace bắt đầu trong đó, nên chia nhỏ hơn không giúp gì.
3. **Bỏ trace nhiễu** ngay khi tìm, theo tên span gốc (probe và các câu thăm dò của `scheduler-worker`).
4. **Tải tuần tự**, nghỉ 20 ms giữa hai trace, tối đa **60.000** trace. Trước 23/11/2026 giới hạn là 20.000, và một run cao điểm có khoảng 38.000 trace đã bị bỏ 47%.
5. **Trace tải lỗi** được dời xuống cuối và thử lại sau 10 giây. Năm lỗi liên tiếp thì dừng.
6. **Mọi chỗ bị cắt bớt đều ghi vào `manifest.json`**, không bỏ âm thầm. Nếu export trace có vấn đề, bộ chạy thí nghiệm chờ rồi export lại một lần và giữ bản ít vấn đề hơn.

Một giới hạn cần nói khi bảo vệ: dữ liệu train và validation được export bằng bản trước bước 2 (`tempo-export.v1`), còn 22 run test bằng bản có bước 2 (`v2`). Vì vậy mọi phép so test với validation có dùng trace đều là so giữa hai cách export (findings L11). Để giảm ảnh hưởng, detector chỉ dùng *tỉ lệ* lỗi của trace, không dùng *số* trace.

### 10.5. Artifact của một run

```text
<thư mục telemetry của run>/
├── metrics.parquet      mỗi dòng một điểm của một series, bước 5 giây, giá trị thô
├── spans.parquet        mỗi dòng một span (trừ trace nhiễu)
├── logs.parquet         mỗi dòng một log (trừ access log của probe)
├── manifest.json        cửa sổ UTC, sha256 + số dòng từng file, truy vấn đã dùng, thống kê cắt bớt
├── quality-report.json  phiếu chất lượng (mục 10.6)
└── features/            ba bảng feature (mục 9.1)
```

Run thí nghiệm nằm ở `aiops-platform/experiments/runs/<run_id>/telemetry/`. Chạy lệnh export bằng tay thì kết quả ở `aiops-platform/training/artifacts/<run_id>/`. Thư mục `features/` dùng cửa sổ 60 giây; lệnh phân tích sinh thêm `features-w30/` với cửa sổ 30 giây, và đây mới là bản dùng để chấm kết quả. Artifact không commit vào Git.

Mọi dòng có `run_id`, thời gian UTC, `service_name`, `source`, `schema_version = telemetry.v2` và `quality_flags`. Giá trị được giữ thô: tốc độ và phân vị chỉ được tính ở bước feature, nên đổi cách tính không cần chạy lại run.

Để hình dung độ lớn, run thử `k6-level1-evidence-20261117` dài 2 phút có 152.608 điểm metric, 8.943 span của 721 trace (đã loại 1.004 trace nhiễu) và 1.649 log.

### 10.6. Phiếu kiểm chất lượng

Lệnh `quality` trả lời câu "phim có đủ để phân tích không", bằng một trong ba kết quả:

| Kết quả | Khi nào | Phân tích tiếp? |
| --- | --- | --- |
| `pass` | Không có vấn đề nào | Có |
| `partial` | Có runtime im lặng, nguồn bị cắt bớt, span mất cha, dưới 95% log khớp trace, hoặc bản ghi trùng | Có, kèm ghi chú |
| `fail` | Một nguồn lỗi hoặc thiếu file; runtime không có metric nào; `service_name` thiếu hoặc lạ | Dừng |

`partial` **không** có nghĩa là run hỏng. Run C6 **phải** ra `partial`, vì `identity` im lặng chính là lỗi được gây ra. Trên 22 run test: 16 `pass`, 6 `partial`, 0 `fail`. Trong 6 run `partial`, 4 run là C6 với lý do duy nhất `telemetry_silent:identity`; 2 run còn lại có bản ghi trùng (`test-c3-healthy-spike-r5` và `test-healthy-normal-mixed-1`).

### 10.7. Lỗi telemetry đã biết: tên cạnh của relay `notification-worker`

Khi `notification-worker` phát lại command từ outbox, span ghi `dependency_identity=notification-rabbitmq` thay vì `notification-worker-rabbitmq` (`lms/services/notification/src/adapters/messaging/outbox-relay.service.ts`). Code LMS chưa sửa. Pipeline xử lý ở phía mình: khi dựng cạnh, nó đổi tên này về đúng tên (`IDENTITY_ALIASES`, ghi trong `features-manifest.json`). File `spans.parquet` vẫn giữ giá trị gốc, nên ai đọc thẳng file phải nhớ điều này (xem [`10-naming-cheatsheet.md`](10-naming-cheatsheet.md) mục 9).

---

## Tóm tắt

- RCA engine chỉ "nhìn" testbed qua telemetry; tín hiệu thiếu là góc chết AI không bù được.
- 11 runtime phát telemetry qua hai package dùng chung, không auto-instrumentation: middleware HTTP (SERVER, RED, access log), `observeDependency` (CLIENT, `lms_dependency_*`, `dependency.failure`), publisher/consumer RabbitMQ (PRODUCER/CONSUMER).
- Trace bất đồng bộ không đứt nhờ `traceparent` trong phong bì command; span PRODUCER thuộc process relay.
- Đường dữ liệu: runtime → OTel Collector → Prometheus/Tempo/Loki → Grafana; metric queue do Collector thu từ broker, gán cho worker tiêu thụ.
- Nhãn: allowlist 8 khóa, ≤ 512 tổ hợp, cấm ID và ground truth; Loki chỉ index `service_name`.
- Thời gian lưu theo khoảng, cao nhất 10 giây, nên p95 là xấp xỉ và không vượt được 10 giây.
- Gate R 17/11/2026: `operation_name` của client HTTP là route template (186 tổ hợp không ID); lỗi publish mang `<service>-rabbitmq`.
- Metric → trace phải lọc theo service/thời gian (chưa có exemplar); trace ↔ log nhảy thẳng bằng `trace_id`.
- Năm smoke trên container thật chứng minh ống dẫn, trace 9 luồng + C6, log khớp span, dashboard, metric và backlog.
- Góc chết: không thấy pool PostgreSQL, `scheduler-worker` không có span gốc mỗi lần chạy, trace nhiễu, trễ thu thập tới ~10 giây, Tempo dễ hết RAM, `docker pause` nuốt lô span cuối, circuit breaker giấu đích, runtime ngừng mà metric vẫn "đứng yên" ~5 phút.
- Mỗi run được export thành ba file Parquet cùng `manifest.json`, rồi chấm chất lượng `pass`/`partial`/`fail`. 22 run test: 16 `pass`, 6 `partial`, 0 `fail`.
- Pipeline cắt cửa sổ 30 giây, bước 15 giây, thành ba bảng service, cạnh, queue. Detector chỉ xem 11 tín hiệu về lỗi, độ trễ, hàng đợi; không coi tải và CPU là triệu chứng.
- Runtime im lặng được nhận ra bằng bộ đếm CPU đứng yên, và luôn được tính là bất thường. Đó là dấu hiệu trực tiếp nhất của C6.

## Câu hỏi tự kiểm tra

1. Vì sao `http_server_request_error_count_total` không tăng khi học viên nhập sai mật khẩu?

<details><summary>Đáp án</summary>

Metric lỗi chỉ đếm 5xx, `client_aborted`, `exception`. Sai mật khẩu là 4xx nghiệp vụ, chỉ sinh access log mức `WARN`.

</details>

2. Span `lms.commands publish notification.batch.snapshot` có `service.name="notification-worker"`. Có kết luận được `notification-worker` đã ghi command này không?

<details><summary>Đáp án</summary>

Không. Span PRODUCER thuộc process chạy relay; outbox của `notification` có thể do `notification` hoặc `notification-worker` phát. Chủ command suy từ `producer.service_name` trong phong bì hoặc queue đích.

</details>

3. Trước 17/11/2026 `operation_name` của `HttpQueryClient` sai ở đâu, hậu quả gì?

<details><summary>Đáp án</summary>

Dùng đường dẫn thật chứa ID, mỗi ID một dãy số liệu (high cardinality) và feature theo thao tác không gộp được. Nay là route template như `GET /internal/v1/students/:studentId`.

</details>

4. Từ panel "Error ratio" có nhảy thẳng tới đúng trace gây ra điểm số liệu đó không?

<details><summary>Đáp án</summary>

Không. Metric chưa có exemplar; data link chỉ mở TraceQL lọc theo service và trạng thái trong khoảng thời gian. Trace sang log thì nhảy thẳng bằng `trace_id`.

</details>

5. Vì sao pipeline chờ 10 giây sau khi cửa sổ kết thúc mới coi là đủ dữ liệu?

<details><summary>Đáp án</summary>

Vì ba nguồn đến lệch nhau: log khoảng 2 giây, trace 2,5 giây, metric 4–10 giây. Metric chậm nhất vì phải chờ runtime gửi (mỗi 5 giây) rồi chờ Prometheus đi thu (mỗi 5 giây). Đọc sớm hơn sẽ thấy cửa sổ thiếu dữ liệu và tưởng nhầm là tải tụt.

</details>

6. Trong C6, vì sao không dùng "span cuối của `identity`" để xác định lúc lỗi bắt đầu?

<details><summary>Đáp án</summary>

Container bị `docker pause` mất lô span cuối (~2 giây trước pause). `fault_start` lấy từ injector; RCA phải chịu được service gốc im lặng.

</details>

7. Trace có span CLIENT `course-media …` lỗi với `circuit_breaker_open=true`, không có span nào của `media`. `media` có vô can không?

<details><summary>Đáp án</summary>

Không suy ra vậy được. Cầu dao đã ngắt sau các lỗi trước nên request không được gửi. Phải dịch tên cạnh (`dependency_identity`, `peer.service`) sang `media` và xem các trace trước lúc ngắt.

</details>

8. Vì sao testbed không dùng auto-instrumentation, và đổi lại mất gì?

<details><summary>Đáp án</summary>

Để tên span/thao tác hữu hạn, ổn định, không lộ SQL/URL/ID. Đổi lại, chỗ không bọc bằng tay thì không có span (vòng lặp `scheduler-worker`, ghi outbox) và không có số liệu sẵn như pool kết nối.

</details>

9. `identity` bị pause 2 phút, nhưng Prometheus vẫn có mẫu `process_cpu_time_seconds_total{service_name="identity"}` mỗi 5 giây. Có kết luận `identity` còn sống không?

<details><summary>Đáp án</summary>

Không. Collector giữ giá trị cuối của mọi series thêm khoảng 5 phút, nên "có mẫu" không chứng minh gì. Phải xem giá trị có **tăng** không: process còn sống luôn tốn một ít CPU; giá trị đứng yên hơn 30 giây thì kiểm chất lượng gắn cờ `telemetry_silent`.

</details>

10. Vì sao log của 4 worker được ghi là `not_instrumented` chứ không phải `no_traffic`?

<details><summary>Đáp án</summary>

Worker không ghi log khi xử lý command; log duy nhất của chúng là access log probe, mà export đã bỏ. Không có log không phải do không có việc (`no_traffic`), mà do chưa có "camera log" ở đó (`not_instrumented`). Thiếu log này không làm phiếu chất lượng xấu đi.

</details>

11. LLM trả lời sau 32 giây nhưng p95 của cạnh `ai-llm-provider` không bao giờ quá 10 giây. Số liệu sai à?

<details><summary>Đáp án</summary>

Không sai, mà bị chặn trần. Thời gian được đếm theo khoảng, và khoảng cuối là "lớn hơn 10 giây". p95 chỉ nói được là "từ 10 giây trở lên". Muốn biết độ lớn thật thì xem trung bình (tổng thời gian chia số lời gọi) hoặc xem thời lượng span. Với phát hiện lỗi thì không sao, vì bình thường cạnh này chỉ vài mili giây khi dùng `llm-stub`.

</details>

12. Vì sao detector không dùng tốc độ request và CPU, dù chúng có sẵn?

<details><summary>Đáp án</summary>

Vì chúng đo tải, không đo hỏng hóc. Giờ cao điểm làm cả hai tăng mạnh trong khi hệ thống vẫn khỏe, nên dùng chúng sẽ sinh báo động giả. Detector chỉ xem lỗi, độ trễ và hàng đợi. CPU vẫn có ích ở một việc: bộ đếm CPU đứng yên cho biết runtime đã ngừng.

</details>

13. Nếu chỉ được giữ một trong ba nguồn metric, trace, log thì nên giữ nguồn nào để phát hiện lỗi?

<details><summary>Đáp án</summary>

Với thiết kế hiện tại là metric. 9/11 tín hiệu của detector và cờ im lặng đều từ metric; trace và log chỉ góp tỉ lệ lỗi. Khi bỏ metric, detector chỉ còn bắt được 5/16 run có lỗi. Đây là đặc điểm của bộ tín hiệu đã chọn, không phải kết luận rằng trace hay log vô ích: trace là nguồn để dựng đồ thị phụ thuộc và trích bằng chứng cho RCA.

</details>
