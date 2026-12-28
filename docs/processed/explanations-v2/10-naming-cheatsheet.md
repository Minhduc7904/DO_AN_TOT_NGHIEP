# Bảng tra tên định danh testbed v2

> **File này giải thích gì:** bảng tra nhanh các tên cố định của đồ án. Mục 1–9 là tên thấy trong metric, trace, log của testbed LMS v2 (service, dependency, queue, mã lỗi, biến môi trường). Mục 9b–9d là tên của phần thí nghiệm và phân tích (lỗi, run, config, biến thể, gói kết quả). Mục 10 đổi tên cũ sang tên mới. Đây là file để tra, không cần đọc từ đầu tới cuối.
>
> **Nguồn gốc (canonical):** [`../architecture/service-catalogue-and-topology-v2.md`](../architecture/service-catalogue-and-topology-v2.md) (mục 2, 6); [`../architecture/dependency-resilience-policy-v2.md`](../architecture/dependency-resilience-policy-v2.md) (mục 2, 8); [`../architecture/http-and-event-contracts-v2.md`](../architecture/http-and-event-contracts-v2.md) (mục 2, 6); [`../architecture/complex-case-catalogue-and-rca-result-v0.md`](../architecture/complex-case-catalogue-and-rca-result-v0.md) (mục 1, 2); [`../adr/adr-005-merge-auth-student-into-identity-v1.md`](../adr/adr-005-merge-auth-student-into-identity-v1.md); code [`../../../lms/test/observability/metrics-smoke.mjs`](../../../lms/test/observability/metrics-smoke.mjs), [`../../../lms/contracts/src/commands/`](../../../lms/contracts/src/commands/), [`../../../lms/packages/observability/src/http-client-span-attributes.ts`](../../../lms/packages/observability/src/http-client-span-attributes.ts), [`../../../docker-compose/compose.yaml`](../../../docker-compose/compose.yaml).
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng; khi tài liệu gốc mâu thuẫn nhau thì ADR-007, ADR-006 và plan-v0.4 được ưu tiên.
>
> **Trạng thái:** soát lại 28/12/2026 với code và config ở `main` (`1385e19`, 09/12/2026).

Đi kèm [kiến trúc testbed v2](04-testbed-architecture.md); khái niệm trace/span/metric/label xem [khái niệm nền](02-basic-concepts.md).

## 1. Nhận diện loại tên trong 5 giây

Mẹo: **nhìn dấu phân cách trước, rồi nhìn vế sau.**

| Dấu hiệu | Loại tên | Ví dụ |
| --- | --- | --- |
| Một từ, hoặc `<x>-worker` | `service.name` | `course`, `media-worker` |
| Vế sau là `postgres`, `minio`, `smtp`, `llm-provider`, `rabbitmq` | Dependency hạ tầng | `course-postgres` |
| Vế sau là tên service | Cạnh HTTP (bên gọi trước) | `course-media` |
| Đuôi `-identity-token` / `-identity-jwks` | Cạnh xác thực | `gateway-identity-token` |
| Có **hai gạch nối** `--` | Queue RabbitMQ | `ai-worker--run-ai-job-v1` |
| Có **dấu chấm** | Command | `ai.job.run` |
| Đuôi `_db` / `_user` | Database / role PostgreSQL | `course_db`, `course_user` |
| `eNN` | Mã cạnh trong catalogue | `e27` |

## 2. Mười một `service.name`

Thuộc tính `service.name` của OpenTelemetry, thành nhãn `service_name` trong Prometheus/Loki. Không dùng tên container thay thế.

| `service.name` | Loại | Cổng network (host) | Database |
| --- | --- | --- | --- |
| `gateway` | service | 3000 (3000) | không |
| `identity` | service | 3001 (3001) | `identity_db` |
| `course` | service | 3003 (3003) | `course_db` |
| `media` / `media-worker` | service / worker | 3004 / 3005 | `media_db` + MinIO |
| `notification` / `notification-worker` | service / worker | 3006 / 3007 | `notification_db` |
| `scheduler` / `scheduler-worker` | service / worker | 3008 (**host 3018**) / 3010 | `scheduler_db` |
| `ai` / `ai-worker` | service / worker | 3009 / 3011 | `ai_db` |

Candidate set RCA mặc định: 10 tên, bỏ `gateway` (nơi triệu chứng hiện ra).

## 3. Quy tắc đặt `dependency_identity`

| Loại | Dạng | Ghi chú |
| --- | --- | --- |
| Database | `<service chủ>-postgres` | Worker **mượn tên chủ**: `media-worker` ghi `media-postgres` |
| Hạ tầng khác | `media-minio`, `notification-smtp`, `ai-llm-provider` | Cố định, dùng chung cho service và worker cùng chủ |
| HTTP | `<caller>-<callee>` | Bên gọi ghi metric |
| Xin service token | `<caller>-identity-token` | |
| Tải JWKS | `<service>-identity-jwks` | |
| RabbitMQ | `<process>-rabbitmq` | Worker **dùng tên mình**: `media-worker-rabbitmq` |

## 4. `dependency_identity` theo runtime

`✓` = có trong `EXPECTED_DEPENDENCIES` của `metrics-smoke.mjs` (bắt buộc thấy sau traffic regression). RabbitMQ chỉ có span, không có metric `lms_dependency_*`.

| Runtime | Hạ tầng | HTTP | Xác thực | RabbitMQ |
| --- | --- | --- | --- | --- |
| `gateway` | — | `gateway-{identity,course,media,notification,scheduler,ai}` ✓ | `gateway-identity-token` ✓, `gateway-identity-jwks` ✓ | — |
| `identity` | `identity-postgres` ✓ | — | — (verify bằng khóa cục bộ) | — |
| `course` | `course-postgres` ✓ | `course-media` ✓, `course-ai` ✓ | `course-identity-token`, `course-identity-jwks` | `course-rabbitmq` |
| `media` | `media-postgres` ✓, `media-minio` ✓ | `media-identity` | `media-identity-token`, `media-identity-jwks` | `media-rabbitmq` |
| `media-worker` | `media-postgres` ✓, `media-minio` ✓ | — | — | `media-worker-rabbitmq` |
| `notification` | `notification-postgres` ✓ | — | `notification-identity-jwks` | `notification-rabbitmq` |
| `notification-worker` | `notification-postgres` ✓, `notification-smtp` ✓ | `notification-worker-identity` ✓ | `notification-worker-identity-token` | `notification-worker-rabbitmq`, `notification-rabbitmq` (relay, mục 9) |
| `scheduler` | `scheduler-postgres` ✓ | — | `scheduler-identity-jwks` | — |
| `scheduler-worker` | `scheduler-postgres` ✓ | `scheduler-worker-media` ✓ | `scheduler-worker-identity-token` | — |
| `ai` | `ai-postgres` ✓, `ai-llm-provider` ✓ | — | `ai-identity-jwks` | `ai-rabbitmq` |
| `ai-worker` | `ai-postgres` ✓, `ai-llm-provider` ✓ | `ai-worker-course` ✓, `ai-worker-media` ✓ | `ai-worker-identity-token` | `ai-worker-rabbitmq` |

Đếm nhanh: 13 cạnh HTTP, 6 bên xin token (bên gọi HTTP), 6 bên tải JWKS (bên nhận request; worker không tải), 6 database, 7 tên RabbitMQ. Lần đo 30/10/2026 thấy 38 cặp (`service_name`, `dependency_identity`) trong metric.

## 5. Queue và command

Command `<miền>.<đối tượng>.<hành động>`; queue `<worker>--<hành động>-<đối tượng>-v<n>`. Exchange duy nhất `lms.commands` (direct). Mỗi queue có `<queue>.error`: tổng 12 + 12 = **24 queue**.

| `command_name` | Producer | Queue |
| --- | --- | --- |
| `media.thumbnail.generate` | media | `media-worker--generate-media-thumbnail-v1` |
| `media.markdown-usage.synchronize` | course | `media-worker--synchronize-markdown-media-usage-v1` |
| `media.usages.delete-by-ids` | course | `media-worker--delete-media-usages-by-ids-v1` |
| `media.notification-usage.register` | notification | `media-worker--register-notification-media-usage-v1` |
| `media.notification-usage.register-batch` | notification-worker | `media-worker--register-notification-media-usages-v1` |
| `media.notification-usage.start-job` | notification | `media-worker--start-notification-media-usage-job-v1` |
| `media.notification-usage.complete-job` | notification-worker | `media-worker--complete-notification-media-usage-job-v1` |
| `notification.batch.snapshot` | notification | `notification-worker--snapshot-notification-batch-v1` |
| `notification.batch.dispatch` | notification-worker (tự gửi) | `notification-worker--dispatch-notification-batch-v1` |
| `notification.single.dispatch` | notification | `notification-worker--dispatch-single-notification-v1` |
| `ai.document.extract` | ai, media | `ai-worker--extract-ai-document-v1` |
| `ai.job.run` | ai | `ai-worker--run-ai-job-v1` |

Span: PRODUCER `lms.commands publish <command_name>`, CONSUMER `<queue> process`. Metric broker có nhãn `queue`, `service_name` = worker tiêu thụ, `dependency_identity` = `<worker>-rabbitmq`.

## 6. Metric và `operation_name`

| Metric (Prometheus) | Nhãn chính |
| --- | --- |
| `http_server_request_count_total`, `…_error_count_total`, `…_duration_seconds_*` | `service_name`, `http_method`, `http_route_template`, `http_status_class` |
| `lms_dependency_request_count_total`, `…_error_count_total`, `…_duration_seconds_*` | `service_name`, `dependency_identity`, `operation_name`, `status` |
| `process_cpu_time_seconds_total`, `process_memory_usage_bytes` | `service_name` |
| `rabbitmq_detailed_queue_messages[_ready/_unacked]`, `rabbitmq_detailed_queue_consumers` | `queue`, `service_name`, `dependency_identity` |

`status` chỉ có `ok`, `timeout`, `unavailable`, `expected_failure` (provider LLM từ chối hoặc sai xác thực). Span CLIENT tên `<dependency_identity> <operation_name>`.

| `dependency_identity` | Ví dụ `operation_name` |
| --- | --- |
| `gateway-<service>` | `GET`, `POST` (chỉ HTTP method) |
| HTTP nội bộ | `GET /internal/v1/students/:studentId`, `GET /internal/v1/ai/jobs/:jobId`, `GET /internal/v1/media/:mediaId/content` (route template, từ 17/11/2026) |
| `<caller>-identity-token` / `<service>-identity-jwks` | `POST /internal/v1/auth/service-token` / `GET jwks` |
| `<service>-postgres` | `quiz-attempt.create`, `account.create`, `job.claim` |
| `media-minio` | `presign-upload`, `stat-object`, `get-object`, `remove-object`, `ping` |
| `notification-smtp` / `ai-llm-provider` | `smtp.send` / `POST chat/completions`, `GET models` |
| `*-rabbitmq` (span) | `publish`, `consume` |

## 7. Mã lỗi hay gặp

| HTTP | `error.code` | Đọc thế nào |
| ---: | --- | --- |
| 503 | `DEPENDENCY_UNAVAILABLE` | Bên dưới mất kết nối, trả 5xx, sai khuôn, hoặc cầu dao mở; xem `details.dependency` |
| 504 | `DEPENDENCY_TIMEOUT` | Bên dưới quá hạn; xem `details.dependency` |
| 401 | `SERVICE_TOKEN_INVALID` | Token sai chữ ký/`aud`/hạn; nghi khóa ký đổi (C7) |
| 401 | `SERVICE_TOKEN_MISSING`, `TOKEN_TYPE_MISMATCH` | Thiếu token / dùng nhầm loại |
| 401 | `SERVICE_CLIENT_INVALID` | Sai `client_id`/`client_secret`: cấu hình, **không** phải `identity` chết |
| 403 | `SERVICE_SCOPE_FORBIDDEN` | Thiếu scope / xin ngoài sổ đăng ký |
| 400, 401, 403, 404, 409 | `VALIDATION_ERROR`, `UNAUTHORIZED`, `FORBIDDEN`, `NOT_FOUND`, `CONFLICT` | Lỗi nghiệp vụ, **không phải sự cố** |
| 500 / 502 | `INTERNAL_ERROR` / `AI_PROVIDER_ERROR` | Lỗi không phân loại / provider LLM lỗi |

Mã ghi trong bản ghi (không phải HTTP): `WORKER_INTERRUPTED` (job AI), `EXTRACTION_INTERRUPTED` (tài liệu AI), `RUN_LEASE_EXPIRED`, `MEDIA_CLEANUP_INCOMPLETE`, `MEDIA_CLEANUP_REJECTED` (run scheduler), `UPLOAD_ABANDONED` (media). `error.type` trên span: `timeout`, `unavailable`, `client_aborted`. Log lỗi dependency: `event=dependency.failure`.

## 8. Biến môi trường quan trọng cho RCA

Giá trị là mặc định code; ghi "Compose" khi Compose đặt khác.

| Biến | Giá trị | Liên quan |
| --- | --- | --- |
| `IDENTITY_SERVICE_TOKEN_TTL_SECONDS` | 600; **60** ở stack thí nghiệm (đặt qua `FAULTS_SERVICE_TOKEN_TTL_SECONDS`) | Khoảng yên lặng của C6 |
| `IDENTITY_JWKS_CACHE_TTL_MS`, `IDENTITY_JWKS_MIN_REFETCH_MS` | 300.000; 10.000 | Độ trễ lộ lỗi C7 |
| `IDENTITY_ALLOW_EPHEMERAL_SIGNING_KEY` | `false`, Compose `true` | Khởi động lại `identity` = đổi khóa |
| `GATEWAY_UPSTREAM_TIMEOUT_MS` | 30.000, Compose **5.000** | Hạn chờ cửa ngoài |
| `COURSE_MEDIA_TIMEOUT_MS`, `COURSE_AI_TIMEOUT_MS` | 3.000; 5.000 | |
| `MEDIA_IDENTITY_TIMEOUT_MS`, `NOTIFICATION_IDENTITY_TIMEOUT_MS` | 3.000 | C5 |
| `SCHEDULER_MEDIA_TIMEOUT_MS` | 60.000 | Dọn media |
| `AI_COURSE_TIMEOUT_MS`, `AI_MEDIA_CONTENT_TIMEOUT_MS` | 5.000; 30.000 | |
| `IDENTITY_TOKEN_TIMEOUT_MS`, `IDENTITY_JWKS_TIMEOUT_MS` | 3.000 | |
| `<TIỀN_TỐ>_BREAKER_THRESHOLD`, `_BREAKER_COOLDOWN_MS` | 3; 5.000 | Cầu dao |
| `AI_COMPLETION_TIMEOUT_MS`, `AI_WORKER_LEASE_MS` | 240.000; 600.000 | C3 |
| `<SVC>_OUTBOX_POLL_MS`, `_BATCH_SIZE`, `_LEASE_MS` | 500; 20; 30.000 | Độ trễ phát command |
| `<WORKER>_PREFETCH`, `_MAX_ATTEMPTS`, `_RETRY_DELAY_MS` | 4/4/2; 5; 1.000 | Khi nào vào `.error` |
| `NOTIFICATION_ITEM_MAX_ATTEMPTS`, `NOTIFICATION_ITEM_RETRY_DELAY_MS` | 3; 1.000 | `PARTIAL_FAILED` |
| `SCHEDULER_RUN_LEASE_MS`, `SCHEDULER_RUN_MAX_ATTEMPTS` | 120.000; 3 | `RUN_LEASE_EXPIRED` |
| `MEDIA_CLEANUP_DEFAULT_RETENTION_HOURS`, `MEDIA_CLEANUP_PENDING_GRACE_MINUTES` | 168; 15 | C4 |
| `OTEL_METRIC_EXPORT_INTERVAL` | Compose 5.000 | Metric trễ ~4–10 giây |

## 9. Tên dễ nhầm

- **`identity` và `dependency_identity`:** service và tên nhãn; `dependency_identity="identity-postgres"` là DB của service `identity`.
- **`gateway-identity` và `gateway-identity-token`/`-jwks`:** thứ nhất là Gateway chuyển request đăng nhập/hồ sơ; hai cái sau là Gateway xin thẻ, tải khóa cho chính nó.
- **`notification-rabbitmq` trong span của `notification-worker`:** relay outbox của worker dùng chung lớp `OutboxRelayService` ghi cứng `notification-rabbitmq` (`lms/services/notification/src/adapters/messaging/outbox-relay.service.ts` dòng 34). Span PRODUCER do worker relay có `service_name=notification-worker` nhưng `dependency_identity=notification-rabbitmq`; phần consume/retry dùng `notification-worker-rabbitmq`.
- **`…register-notification-media-usage-v1` và `…usages-v1`:** số ít là thông báo đơn, số nhiều là theo lô.
- **`/api/v1/student/...` và `/api/v1/students/...`:** không "s" là route học (`course`); có "s" là hồ sơ (`identity`).
- **`EXTRACTING` và `PROCESSING`:** cùng trạng thái tài liệu AI; `course` hiển thị cái trước, `ai` lưu cái sau.
- **`http_route_template`, `operation_name`, `http_route`:** route phía server (metric), thao tác phía bên gọi (dependency), field trong log.
- **`e03`, `e09`:** đã bỏ ở R-13, giữ số.

## 9b. Tên của tuần 13: gây lỗi, workload, export

| Tên | Là gì | Ở đâu |
| --- | --- | --- |
| `toxiproxy` | Proxy TCP chèn trễ/cắt kết nối lúc đang chạy (API cổng 8474 trên máy) | `aiops-platform/faults/compose.faults.yaml` |
| `course-to-postgres` | Proxy `course` → PostgreSQL (C2), ảnh hưởng `course-postgres` | `toxiproxy.json` |
| `media-to-minio`, `media-worker-to-minio` | Proxy tới MinIO của `media` và `media-worker` (C4), ảnh hưởng `media-minio` | `toxiproxy.json` |
| `llm-stub` | Provider LLM giả chỉnh được trễ/lỗi (C3); trong network là `http://llm-stub:8080/v1`, trên máy cổng 18081 | `aiops-platform/faults/llm-stub/` |
| `fault-control.mjs` | CLI bật/tắt fault, in một dòng JSON có thời điểm | `aiops-platform/faults/` |
| `run-k6.sh level-1` | Chạy workload k6 mức 1 bằng image `grafana/k6:1.3.0` | `aiops-platform/load/` |
| `aiops-training export` / `quality` | Export telemetry ra Parquet; kiểm chất lượng (`quality-report.json`) | `aiops-platform/training/` |
| `telemetry.v2` | Phiên bản schema cột của artifact export | `telemetry-data-dictionary-v2.md` |
| `telemetry_silent` | Cờ: bộ đếm CPU của runtime không tăng quá 30 s (runtime chết/bị pause) | quality report |
| `not_instrumented` | Trạng thái: tín hiệu chưa được code phát (ví dụ log của 4 worker) | quality report |
| mức 2+ | Phát lại phiên thật của học viên từ log Moodle (ADR-007) | `workload-design-v1.md` mục 13 |
| E1–E8 | Tám nhóm bằng chứng về đóng góp của RCA engine (ADR-007); E6, E7 không làm | [`research-defense/03`](research-defense/03-proving-ai-contribution.md) |
| SimpleRCA, BARO | Hai baseline đã công bố, đã cài ở tuần 17 | `[L-Fang2025]`, `[L-BARO]` trong literature-matrix-v1 |

## 9c. Tên của tuần 14 → 19: thí nghiệm, phân tích, cấu hình

**Workload và lỗi**

| Tên | Là gì | Ở đâu / đọc |
| --- | --- | --- |
| `student-replay.js`, `profile.js`, `knee.js` | Kịch bản k6: phát lại phiên học viên; chạy một profile đầy đủ (học viên + giảng viên/admin/job); đo điểm gãy tải | `aiops-platform/load/scenarios/`; [`12`](12-week-13-15-semi-real-workload.md) |
| `normal-mixed@v1`, `healthy-spike@v1` | Hai profile tải khỏe đã đóng băng (ngày học thường, ngày cao điểm trước hạn quiz) | [`12`](12-week-13-15-semi-real-workload.md) |
| `moodle-…-k4-…` | Kế hoạch phát lại: 4 ngày log Moodle chồng vào một run | `aiops-platform/load/`; [`12`](12-week-13-15-semi-real-workload.md) |
| `fault-manifest-v1.json`, `fault-manifest-v2.json` | Khai báo 4 case MVP: loại lỗi, mục tiêu, cường độ, lịch; v2 là bản chốt sau pilot | `aiops-platform/faults/manifests/`; [`13`](13-week-14-15-faults-runner-pilot-dataset.md) |
| `fault-schedule.mjs` (`--align-peak`) | Bật/tắt lỗi theo lịch, ghi giờ UTC thật (nguồn của `fault_start`, `fault_end`); có thể đặt lỗi trùng đoạn đông nhất | `aiops-platform/faults/` |

**Thí nghiệm**

| Tên | Là gì | Ở đâu / đọc |
| --- | --- | --- |
| `run-experiment.mjs` | Runner: chạy trọn một run (reset, seed, k6, lỗi, export, chất lượng, đáp án, feature, ledger) | `aiops-platform/experiments/`; [`13`](13-week-14-15-faults-runner-pilot-dataset.md) |
| `ledger.jsonl` | Sổ cái chỉ ghi thêm: mỗi run có `run.started`, `run.finished` | `aiops-platform/experiments/` |
| `verify-raw-ground-truth.mjs` | Đối chiếu đáp án bằng truy vấn thẳng Prometheus/Tempo/Loki (Gate M3) | `aiops-platform/experiments/` |
| `dataset-v0.json`, `dataset-v1.json` | Danh sách slot: v0 có train/validation (10 run), v1 thêm 22 slot final test | `aiops-platform/experiments/datasets/`; [`13`](13-week-14-15-faults-runner-pilot-dataset.md), [`17`](17-week-19-freeze-and-preregistration.md) |
| `check-dataset.mjs` | Kiểm bộ đề và luật nhận run | `aiops-platform/experiments/` |
| `run_id` dạng `test-c6-normal-mixed-s3001-20261202t220113z` | Tập, case, profile, seed, giờ bắt đầu UTC; tiền tố `pilot-`, `demo-`, `train-`, `validation-`, `test-` | ledger |
| `tempo-export.v2`, `trace_check` | Export trace sửa lỗi giới hạn tìm kiếm của Tempo; runner tự kiểm trace sau export | [`17`](17-week-19-freeze-and-preregistration.md) |
| `final-test-freeze-v1.json`, `freeze.mjs`, `final-analysis.sh` | Freeze manifest, script kiểm sha256 hai pha, thủ tục phân tích tuần 20 | `aiops-platform/experiments/freeze/` |

**Phân tích (`aiops-training <lệnh>`)**

| Lệnh | Làm gì |
| --- | --- |
| `export`, `quality`, `ground-truth`, `symptoms` | Export, kiểm chất lượng, ghi đáp án, đo độ trễ từ lúc bật lỗi tới triệu chứng đầu tiên (pilot) |
| `features`, `fit-baseline`, `apply-baseline`, `check-leakage` | Tính feature, học mức bình thường trên train, đổi feature thành robust z, kiểm lộ đề |
| `detect`, `fit-iforest`, `incidents`, `select-detectors`, `evaluate-detection` | Phát hiện bất thường, mở incident, chọn và chấm detector |
| `build-graph`, `validate-graph` | Dựng và kiểm đồ thị phụ thuộc động |
| `rca-baselines`, `base-manual-auto`, `simplerca`, `baro`, `select-rca-baselines` | Chạy và chọn baseline RCA |
| `baro-re2-check` | Đối chiếu bản cài BARO với bộ dữ liệu RCAEval RE2 |
| `rca-engine`, `select-rca-engine`, `evaluate-rca`, `compare-rca` | Chạy, chọn, chấm engine |
| `degrade`, `degradation-feasibility`, `degradation-report` | Tạo biến thể suy giảm (E3), kiểm trước xem có làm được không, in bảng |
| `compare-variants`, `compare-family` | So ghép cặp biến thể với mốc, hoặc hai phương pháp (E3, E5) |
| `analyze` | Pipeline một lệnh (Gate M4): từ telemetry của một run ra kết quả RCA |

**Cấu hình đã khóa** (`aiops-platform/training/configs/`)

| Tên phiên bản | File | Nội dung |
| --- | --- | --- |
| `detector-e1.v1`, `incident-e1.v1` | `detector-e1-v1.json`, `incident-e1-v1.json` | Detector và luật incident đã chọn (tuần 16) |
| `graph.v1`, `owner-map.v1` | `graph-v1.json`, `owner-map-v1.json` | Đồ thị và bảng quy về chủ sở hữu (tuần 17) |
| `rca-e2.v1` | `rca-e2-v1.json` | Cấu hình 7 baseline đã chọn (tuần 17) |
| `rca-engine.v1` | `rca-engine-v1.json` | Engine đã chọn (tuần 18) |
| `degradation.v1` | `degradation-v1.json` | 6 biến thể E3 (tuần 18) |
| `rca-comparison.v1` | `rca-comparison-v1.json` | Các họ so ghép cặp E3/E5 (tuần 19) |
| `detection-evaluation.v1`, `rca-evaluation.v1` | `detection-evaluation-v1.json`, `rca-evaluation-v1.json` | Luật chấm phát hiện (E1) và chấm RCA, gồm bootstrap, McNemar |
| `rca-baselines.v1`, `base-manual-auto.v1`, `simplerca.v1`, `baro.v1` | file cùng tên, đuôi `-v1.json` | Luật chạy của từng phương pháp đối chứng |
| `service-candidates.v1` | `service-candidates-v1.json` | 10 nghi phạm và thứ tự phá hòa |
| `*-candidates-v*` | `detection-candidates-v2.json`, `rca-candidates-v1.json`, `rca-candidates-v2.json` | Danh sách ứng viên khai báo trước khi chọn trên validation |

**Tên biến thể E3 và E5**

| Tên | Nghĩa |
| --- | --- |
| `rq4-full` | Dữ liệu đầy đủ (mốc) |
| `rq4-trace-keep50`, `rq4-trace-keep10` | Chỉ giữ 50% / 10% số trace (giữ hoặc bỏ cả trace) |
| `rq4-log-no-trace-id` | Log mất `trace_id`/`span_id` |
| `rq4-drop-m`, `rq4-drop-t`, `rq4-drop-l` | Bỏ hẳn metric / trace / log |
| `e5-evidence-m`, `e5-evidence-mt` | Engine chỉ dùng bằng chứng metric / metric + trace |
| `e5-no-graph`, `e5-no-temporal` | Engine bỏ đồ thị / bỏ thành phần thời gian |
| `e5-detector-robust-z` | Engine chạy trên incident của detector robust z thay vì `fused` |

**Họ phép kiểm** (nhiều phép so gom lại để hiệu chỉnh Holm, xem [`02`](02-basic-concepts.md) mục 8.8)

| Họ | Số phép (m) | So gì |
| --- | ---: | --- |
| `e2-main` | 4 | Engine với BARO, SimpleRCA, Max anomaly, ngưỡng tĩnh |
| `e3-engine-vs-manual` | 2 | Engine với `base-manual-auto` ở `rq4-trace-keep10` và `rq4-drop-t` |
| `e5-ablation` | 5 | Engine đầy đủ với năm biến thể `e5-*` |

## 9d. Tên của tuần 20 → 23: kết quả, phát hành, báo cáo

| Tên | Là gì | Ở đâu / đọc |
| --- | --- | --- |
| `final-test-v1/` | Mọi kết quả của 22 run test: `e1` (phát hiện), `rca`, `compare`, `runtime`, `sanity`, `error-analysis`, `case-study-c6` | `aiops-platform/training/evaluations/`; [`20`](20-week-20-final-test-results.md) |
| `render.py` (`build`, `verify`, `check`) | Sinh bảng từ kết quả; kiểm bảng trong báo cáo có khớp không | `final-test-v1/report/` |
| `final-results-v1` | Gói kết quả đã đóng băng, kèm sha256 từng file | `final-test-v1/results-freeze/`; [`21`](21-week-21-error-analysis-and-freeze.md) |
| `freeze_results.py check` | Kiểm gói kết quả chưa bị sửa (`--hashes-only`: chỉ cần Python) | `final-test-v1/results-freeze/` |
| `system-release-baseline-v1` | Mốc phát hành hệ thống: code, image, lockfile, file ngoài Git, cách kiểm | `docs/processed/architecture/`; [`22`](22-week-22-release-and-thesis-preparation.md) |
| `reproducibility-runbook-v1`, `demo-script-v1` | Cách dựng lại theo ba mức; kịch bản demo | `docs/processed/guides/` |
| `thesis_sources.py` (`build`, `figures`, `check`) | Sinh số liệu, bảng, hình cho báo cáo LaTeX; kiểm số trong báo cáo khớp gói | `docs/thesis/tools/` |

## 10. Tên cũ v1 (trước refactor) → v2

| Trước refactor | v2 |
| --- | --- |
| `auth`, `student`; `auth_db`, `student_db`; `auth-postgres`; `gateway-auth` | `identity`; `identity_db`; `identity-postgres`; `gateway-identity` (ADR-005) |
| `<caller>-auth-token`, `<caller>-auth-jwks` (bản đầu ADR-004); biến `AUTH_*`, `MEDIA_STUDENT_*`, `NOTIFICATION_STUDENT_*` | `<caller>-identity-token`, `<caller>-identity-jwks`; `IDENTITY_*`, `MEDIA_IDENTITY_*`, `NOTIFICATION_IDENTITY_*` |
| `enrollment`, `submission`, `grading`; `admin` (đề xuất ADR-001) | Ghi danh, quiz attempt vào `course`; admin chỉ là role (ADR-003) |
| `course-redis`; `submission-storage` (Storage Mock) | Bỏ Redis; `media-minio` (MinIO thật) |
| Event `grade.completed`, `event_id`; `grading-rabbitmq` | Command qua `lms.commands`, `message_id`; 7 tên `<process>-rabbitmq` |
| `operation_name` `exists`, `check`, `put`, `get` | `<METHOD> <route template>` |
| Mã cạnh `e01–e20`; fault F1–F5 | `e01–e29` (bỏ `e03`, `e09`); FA–FH, case C1–C7. **Cùng số, khác nghĩa**: v1 `e10` là submission → storage, v2 `e10` là course → media |

## Tóm tắt

- 11 `service.name`; candidate set RCA 10 (bỏ `gateway`).
- Dấu phân cách: `--` là queue, `.` là command, `_db` là database, `-` là tên telemetry.
- Sáu quy tắc `dependency_identity`: `<chủ>-postgres`, ba tên hạ tầng cố định, `<caller>-<callee>`, `<caller>-identity-token`, `<service>-identity-jwks`, `<process>-rabbitmq`.
- 13 cạnh HTTP, 6 bên xin token, 6 bên tải JWKS, 24 queue.
- `operation_name` là route template, không chứa ID; Gateway chỉ ghi HTTP method.
- `DEPENDENCY_*` luôn kèm `details.dependency`; 4xx nghiệp vụ không phải sự cố.
- Mã cạnh v1 và v2 trùng số khác nghĩa: luôn ghi phiên bản khi trích.
- Tiền tố của tên thí nghiệm: `rq4-` là dữ liệu bị làm thiếu (E3), `e5-` là engine bị tháo bớt (E5), `test-`/`validation-`/`train-`/`pilot-`/`demo-` ở đầu `run_id` là tập của run.

## Câu hỏi tự kiểm tra

1. `media-worker` truy cập PostgreSQL và RabbitMQ ghi `dependency_identity` gì?
<details><summary>Đáp án</summary>

`media-postgres` (mượn tên chủ) và `media-worker-rabbitmq` (tên của process).

</details>

2. `ai-worker` gọi LLM thì tên dependency là gì?
<details><summary>Đáp án</summary>

`ai-llm-provider`, giống `ai`; phân biệt bằng `service_name`.

</details>

3. Từ queue `notification-worker--dispatch-notification-batch-v1` đọc được gì?
<details><summary>Đáp án</summary>

Consumer `notification-worker`, command `notification.batch.dispatch`, schema phiên bản 1; queue lỗi là `…-v1.error`.

</details>

4. Runtime nào có `<service>-identity-jwks`, runtime nào có `<caller>-identity-token`?
<details><summary>Đáp án</summary>

JWKS: `gateway`, `course`, `media`, `notification`, `scheduler`, `ai`. Token: `gateway`, `course`, `media`, `notification-worker`, `scheduler-worker`, `ai-worker`.

</details>

5. Thấy `401 SERVICE_CLIENT_INVALID` có nghĩa `identity` chết không?
<details><summary>Đáp án</summary>

Không, đó là cấu hình client sai. `identity` chết thì thấy `DEPENDENCY_TIMEOUT`/`DEPENDENCY_UNAVAILABLE` với `details.dependency=<caller>-identity-token`.

</details>

6. `rq4-drop-t` và `e5-evidence-m` khác nhau thế nào?
<details><summary>Đáp án</summary>

`rq4-drop-t` làm thiếu **dữ liệu**: bỏ hẳn trace, mọi phương pháp cùng nhận dữ liệu thiếu. `e5-evidence-m` tháo bớt **engine**: dữ liệu vẫn đủ, engine chỉ được dùng bằng chứng từ metric.

</details>
