# Tổng quan hệ thống v1

> **Task:** `task-04_consolidate-system-documentation` (tuần 22).
>
> **Trạng thái:** viết ngày 08/12/2026, mô tả **hệ thống như đã chạy final test**: code và config tại commit freeze `599f9a0`, theo [mốc phát hành](system-release-baseline-v1.md). Mọi đường dẫn code trong tài liệu là đường dẫn tại mốc đó (code trên `main` hiện tại trùng ở mọi đường dẫn code; mốc phát hành mục 2).
>
> **Cách dùng:** đây là điểm vào. Mỗi mục tóm tắt và dẫn tới code, config hoặc tài liệu thiết kế canonical; chi tiết nằm ở nguồn. Khi tài liệu này khác code thì code đúng. Khẳng định không dẫn được tới code hay config ghi "theo tài liệu".
>
> **Tài liệu liên quan:** [mốc phát hành](system-release-baseline-v1.md) (image, phiên bản, file ngoài Git), [runbook tái lập](../guides/reproducibility-runbook-v1.md), [explanations-v2](../explanations-v2/README.md) (giải thích cho người đọc mới), [findings final test](final-test-findings-v1.md).

## 1. Tổng quan và luồng dữ liệu

Đồ án dựng một **testbed LMS microservice** có observability đầy đủ, phát tải bán thực, tiêm lỗi có lịch, rồi chạy một **pipeline phân tích** đi từ telemetry tới incident và xếp hạng service gốc kèm evidence (RCA). Một **pipeline thực nghiệm** điều khiển cả chuỗi theo run spec, ghi ground truth, và chấm kết quả theo thủ tục đã đăng ký trước.

```mermaid
flowchart LR
  subgraph Testbed["Testbed (Docker Compose, project aiops-lms)"]
    K6["k6: phát lại phiên Moodle<br/>(mức 2+)"] --> GW["gateway"]
    GW --> SVC["6 service + 4 worker<br/>PostgreSQL, RabbitMQ, MinIO"]
    FAULT["Lớp fault<br/>toxiproxy, llm-stub, docker pause"] -.-> SVC
  end
  SVC -- "OTLP: metric, trace, log" --> COL["OTel Collector"]
  COL --> PROM["Prometheus"] & TEMPO["Tempo"] & LOKI["Loki"]
  PROM & TEMPO & LOKI --> GRAF["Grafana"]
  PROM & TEMPO & LOKI -- "export theo run" --> ART["Artifact telemetry<br/>(parquet + quality report)"]
  FAULT -.-> FLOG["Nhật ký tiêm lỗi"]
  FLOG --> GT["Ground truth"]
  ART -. "kiểm trên telemetry" .-> GT
  ART --> FEAT["Feature 30 s / bước 15 s"] --> DET["Detector<br/>(fused, static;<br/>robust z, IForest cho E1, E5)"] --> INC["Incident"]
  INC --> RCA["RCA engine<br/>+ 7 baseline"]
  RCA --> EVAL["Đánh giá E1–E5, E8"]
  GT --> EVAL
```

| Bước | Làm gì | Code chính |
| --- | --- | --- |
| Tải | k6 phát lại phiên học viên từ log Moodle, cộng giảng viên, admin, job lịch | mục 4 |
| Tiêm lỗi | Lịch lỗi theo `fault-manifest-v2`, chạy song song với tải | mục 5 |
| Thu thập | 11 runtime phát OTLP; Collector chuyển tới Prometheus, Tempo, Loki | mục 3 |
| Export | Runner export telemetry của cửa sổ run, kiểm chất lượng | mục 7 |
| Phân tích | Feature → detector → incident → RCA engine và baseline | mục 6 |
| Đánh giá | So với ground truth theo protocol và bản đăng ký | mục 7 |

## 2. Kiến trúc testbed

### 2.1. Thành phần

11 runtime: 7 service, 4 worker. Worker dùng chung image với service chủ và chạy `node dist/worker.js` ([compose.yaml:225](../../../docker-compose/compose.yaml#L225), [:317](../../../docker-compose/compose.yaml#L317), [:419](../../../docker-compose/compose.yaml#L419), [:514](../../../docker-compose/compose.yaml#L514)). Danh mục `service.name` hợp lệ kiểm ở [telemetry-config.ts:12](../../../lms/packages/observability/src/telemetry-config.ts#L12).

| Runtime | Cổng (host) | DB | Việc chính | Nguồn |
| --- | --- | --- | --- | --- |
| `gateway` | 3000 | — | Cửa vào; proxy tới 6 service, timeout upstream 5000 ms | [compose.yaml:8](../../../docker-compose/compose.yaml#L8) |
| `identity` | 3001 | `identity_db` | Đăng nhập, user token, service token (Ed25519), JWKS | [compose.yaml:64](../../../docker-compose/compose.yaml#L64) |
| `course` | 3003 | `course_db` | Khóa học, bài học, quiz, ghi danh; gọi `media`, `ai` | [compose.yaml:119](../../../docker-compose/compose.yaml#L119) |
| `media` | 3004 | `media_db`, MinIO | Upload (presigned POST), lưu media | [compose.yaml:167](../../../docker-compose/compose.yaml#L167) |
| `media-worker` | 3005 | `media_db`, MinIO | Command RabbitMQ: thumbnail, đồng bộ usage | [compose.yaml:224](../../../docker-compose/compose.yaml#L224) |
| `notification` | 3006 | `notification_db` | Thông báo, batch, inbox | [compose.yaml:276](../../../docker-compose/compose.yaml#L276) |
| `notification-worker` | 3007 | `notification_db` | Snapshot người nhận, gửi SMTP qua Mailpit | [compose.yaml:316](../../../docker-compose/compose.yaml#L316) |
| `scheduler` | 3008 (host 3018) | `scheduler_db` | Quản lý job, lịch sử run | [compose.yaml:475](../../../docker-compose/compose.yaml#L475) |
| `scheduler-worker` | 3010 | `scheduler_db` | Nhận run bằng lease, gọi `media` dọn file (timeout 60 s) | [compose.yaml:513](../../../docker-compose/compose.yaml#L513) |
| `ai` | 3009 | `ai_db` | Provider, model, completion; mã hóa API key | [compose.yaml:374](../../../docker-compose/compose.yaml#L374) |
| `ai-worker` | 3011 | `ai_db` | Trích văn bản tài liệu, chạy job AI | [compose.yaml:418](../../../docker-compose/compose.yaml#L418) |

Hạ tầng:
- **PostgreSQL** `postgres:17.6-alpine`, một instance, 6 logical DB, mỗi DB một role làm owner; 5 DB do script 02 tạo còn `REVOKE ALL … FROM PUBLIC`, `identity_db` (script 00) thì không ([compose.yaml:560](../../../docker-compose/compose.yaml#L560); [00-create-identity-database.sh](../../../docker-compose/postgres-init/00-create-identity-database.sh), [02-create-v2-databases.sh](../../../docker-compose/postgres-init/02-create-v2-databases.sh)). Không service nào đọc DB của service khác (theo tài liệu: [service catalogue v2](service-catalogue-and-topology-v2.md) mục quy tắc sở hữu).
- **RabbitMQ** `rabbitmq:4.1.4-management-alpine` ([compose.yaml:659](../../../docker-compose/compose.yaml#L659)). Một exchange direct `lms.commands` ([command-envelope.ts:5](../../../lms/packages/common/src/messaging/command-envelope.ts#L5)); 12 queue chính của 3 worker cộng 12 queue `.error` = 24 queue ([ai.ts](../../../lms/contracts/src/commands/ai.ts), [media.ts](../../../lms/contracts/src/commands/media.ts), [notification.ts](../../../lms/contracts/src/commands/notification.ts); [rabbitmq-command-consumer.ts:76](../../../lms/packages/common/src/messaging/rabbitmq-command-consumer.ts#L76)). Trace đi qua broker không đứt: publisher chèn ngữ cảnh W3C vào header AMQP, consumer đọc lại làm parent ([rabbitmq-command-publisher.ts:73](../../../lms/packages/common/src/messaging/rabbitmq-command-publisher.ts#L73), [rabbitmq-command-consumer.ts:118](../../../lms/packages/common/src/messaging/rabbitmq-command-consumer.ts#L118)). Trường `correlation.traceparent` của phong bì giữ ngữ cảnh lúc ghi outbox ([command-envelope.ts:14](../../../lms/packages/common/src/messaging/command-envelope.ts#L14)).
- **MinIO** (5 bucket, tạo bởi `minio-init`, [compose.yaml:617](../../../docker-compose/compose.yaml#L617)), chỉ `media` và `media-worker` dùng. **Mailpit** cho SMTP, chỉ `notification-worker` dùng ([compose.yaml:642](../../../docker-compose/compose.yaml#L642)).
- `scheduler` và `scheduler-worker` không đi qua RabbitMQ: worker thăm dò bảng run trong DB ([compose.yaml:475](../../../docker-compose/compose.yaml#L475) không có URL RabbitMQ; [explanations-v2/04](../explanations-v2/04-testbed-architecture.md)).

### 2.2. Cạnh gọi và xác thực

```mermaid
flowchart LR
  GW[gateway] --> ID[identity] & CO[course] & ME[media] & NO[notification] & SC[scheduler] & AI[ai]
  CO --> ME & AI
  ME --> ID
  NW[notification-worker] --> ID
  AW[ai-worker] --> CO & ME
  SW[scheduler-worker] --> ME
  ME -. command .-> MW[media-worker]
  CO -. command .-> MW
  NO -. command .-> MW & NW
  NW -. command .-> MW & NW
  AI -. command .-> AW
  ME -. command .-> AW
  AI --> LLM[(llm-stub)]
  AW --> LLM
  CO --> PG[(PostgreSQL)]
  ME & MW --> MINIO[(MinIO)]
```

Nét liền: HTTP đồng bộ, lấy từ biến URL trong Compose ([compose.yaml:8](../../../docker-compose/compose.yaml#L8), [:121](../../../docker-compose/compose.yaml#L121), [:180](../../../docker-compose/compose.yaml#L180), [:322](../../../docker-compose/compose.yaml#L322), [:426](../../../docker-compose/compose.yaml#L426), [:518](../../../docker-compose/compose.yaml#L518)); khớp các cạnh nghiệp vụ của [service catalogue v2](service-catalogue-and-topology-v2.md). Nét đứt: command RabbitMQ (bên publish và consume ở các file contract đã dẫn). Sơ đồ chỉ vẽ hai cạnh tới tài nguyên dùng chung mà lớp fault chèn toxiproxy: `course → PostgreSQL` (C2) và `media`, `media-worker` → MinIO (C4); mọi service còn gọi PostgreSQL của chính nó. **Cạnh xác thực không vẽ:** `gateway` và 5 service API (`course`, `media`, `notification`, `scheduler`, `ai`) tải JWKS từ `identity` (cạnh e25; [gateway app.module.ts:75](../../../lms/services/gateway/src/app.module.ts#L75), [service-auth.ts:22](../../../lms/packages/common/src/auth/service-auth.ts#L22)); `gateway`, `course`, `media`, `notification-worker`, `scheduler-worker`, `ai-worker`, tức các runtime gọi HTTP tới service LMS khác, lấy service token (cạnh e26). Đây là các cạnh RCA thấy ở C6.

Xác thực ([ADR-004](../adr/adr-004-service-access-token-and-api-surfaces-v1.md)):
- Hai bề mặt API: `/api/v1` cho người dùng, `/internal/v1` cho service ([prefix.ts:3](../../../lms/contracts/src/http/common/prefix.ts#L3)).
- Service lấy service token từ `identity` qua `POST /internal/v1/auth/service-token` ([http-service-token-source.ts:21](../../../lms/packages/common/src/auth/http-service-token-source.ts#L21)); token cache theo audience, làm mới ở khoảng 50% TTL ([service-token.provider.ts:30](../../../lms/packages/common/src/auth/service-token.provider.ts#L30)). Client và scope khai báo ở `SERVICE_CLIENTS_BOOTSTRAP` ([compose.yaml:70](../../../docker-compose/compose.yaml#L70)).
- JWT ký EdDSA/Ed25519, bên nhận kiểm bằng JWKS ([jwt.ts:9](../../../lms/packages/common/src/auth/jwt.ts#L9), [token-verifier.ts:31](../../../lms/packages/common/src/auth/token-verifier.ts#L31)).
- TTL service token 600 s ở stack thường ([compose.yaml:68](../../../docker-compose/compose.yaml#L68)), **60 s khi ghép lớp fault** ([compose.faults.yaml:89](../../../aiops-platform/faults/compose.faults.yaml#L89)), áp cho mọi run của thực nghiệm để khoảng yên lặng của C6 ngắn lại.
- Mã dependency cho xác thực là `<caller>-identity-token` và `<caller>-identity-jwks` ([app.module.ts:57](../../../lms/services/gateway/src/app.module.ts#L57), [service-auth.ts:30](../../../lms/packages/common/src/auth/service-auth.ts#L30)). Đây là cạnh mà RCA thấy khi `identity` bị pause (C6).

### 2.3. ADR

| ADR | Quyết định | Trạng thái |
| --- | --- | --- |
| [001](../adr/adr-001-restructure-lms-testbed-v1.md) | Tái cấu trúc testbed: bỏ service enrollment, submission, grading (nghiệp vụ ghi danh chuyển vào `course`) và Redis; command RabbitMQ có outbox/inbox | Đề xuất |
| [002](../adr/adr-002-ai-primary-root-cause-analysis-v1.md) | AI/ML cùng đồ thị phụ thuộc là phần RCA chính | Đề xuất |
| [003](../adr/adr-003-remove-admin-service-v1.md) | Bỏ service admin; admin chỉ là role | Đề xuất |
| [004](../adr/adr-004-service-access-token-and-api-surfaces-v1.md) | Hai bề mặt API, service token EdDSA phân biệt bằng claim `typ` | Đề xuất |
| [005](../adr/adr-005-merge-auth-student-into-identity-v1.md) | Gộp auth và student thành `identity`: 7 service, 4 worker, 6 DB | Đề xuất |
| [006](../adr/adr-006-trim-project-scope-v1.md) | Thu hẹp phạm vi, đóng băng LMS: chỉ nhận thay đổi phục vụ telemetry, fault, workload | Chấp nhận |
| [007](../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md) | Workload bán thực và bộ bằng chứng RCA | Chấp nhận |

ADR-001 tới 005 vẫn ghi "Đề xuất" dù code đã theo đúng quyết định; đây là trạng thái giấy tờ, không phải khác biệt hành vi.

## 3. Observability

### 3.1. Thành phần

| Thành phần | Image | Bộ nhớ | Vai trò | Nguồn |
| --- | --- | --- | --- | --- |
| OTel Collector | `otel/opentelemetry-collector-contrib:0.163.1` | 256 MiB | Nhận OTLP gRPC 4317, HTTP 4318; scrape RabbitMQ; chuyển tiếp | [observability/compose.yaml:9](../../../aiops-platform/observability/compose.yaml#L9), [otel-collector.yaml](../../../aiops-platform/observability/otel-collector.yaml) |
| Prometheus | `prom/prometheus:v3.15.0` | 512 MiB | Scrape Collector mỗi 5 s; giữ 24 giờ hoặc 512 MB | [compose.yaml:30](../../../aiops-platform/observability/compose.yaml#L30), [:35](../../../aiops-platform/observability/compose.yaml#L35); [prometheus.yaml](../../../aiops-platform/observability/prometheus.yaml) |
| Tempo | `grafana/tempo:3.1.0` | 1536 MiB | Trace; giữ 24 giờ | [compose.yaml:56](../../../aiops-platform/observability/compose.yaml#L56), [:72](../../../aiops-platform/observability/compose.yaml#L72); [tempo.yaml](../../../aiops-platform/observability/tempo.yaml) |
| Loki | `grafana/loki:3.7.9` | 512 MiB | Log; giữ 24 giờ; chỉ index `service.name` | [compose.yaml:80](../../../aiops-platform/observability/compose.yaml#L80); [loki.yaml](../../../aiops-platform/observability/loki.yaml) |
| Grafana | `grafana/grafana:13.2.4` | 768 MiB | Một dashboard provision từ repo, không sửa trên UI | [compose.yaml:101](../../../aiops-platform/observability/compose.yaml#L101); [service-overview.json](../../../aiops-platform/observability/dashboards/service-overview.json) |

Tempo được nâng 512 MiB → 1 GiB → 1536 MiB sau hai lần OOM lúc export ([compose.yaml:69](../../../aiops-platform/observability/compose.yaml#L69)). Phiên bản mọi image ở [mốc phát hành](system-release-baseline-v1.md) mục 3.

### 3.2. Tín hiệu đi đâu

- **Trace:** SDK lấy mẫu 100% (`AlwaysOnSampler`, [telemetry-bootstrap.ts:95](../../../lms/packages/observability/src/telemetry-bootstrap.ts#L95)), propagator W3C; Collector không lấy mẫu thêm, gửi Tempo qua OTLP HTTP ([otel-collector.yaml:70](../../../aiops-platform/observability/otel-collector.yaml#L70)). Bốn loại span: SERVER mỗi request, CLIENT mỗi lời gọi phụ thuộc, PRODUCER và CONSUMER mỗi command ([http-telemetry-middleware.ts:90](../../../lms/packages/observability/src/http-telemetry-middleware.ts#L90), [observe-dependency.ts:39](../../../lms/packages/common/src/telemetry/observe-dependency.ts#L39), [rabbitmq-command-publisher.ts:54](../../../lms/packages/common/src/messaging/rabbitmq-command-publisher.ts#L54), [rabbitmq-command-consumer.ts:119](../../../lms/packages/common/src/messaging/rabbitmq-command-consumer.ts#L119)).
- **Metric:** SDK export mỗi 5 s ([compose.yaml:20](../../../docker-compose/compose.yaml#L20)); Collector mở endpoint Prometheus ở 8889 và đưa `service.name` thành label ([otel-collector.yaml:79](../../../aiops-platform/observability/otel-collector.yaml#L79)). Họ metric:
  - HTTP server: `http.server.request.count`, `.error.count` (5xx, client abort, exception), `.duration` ([http-telemetry-middleware.ts:82](../../../lms/packages/observability/src/http-telemetry-middleware.ts#L82));
  - phụ thuộc: `lms.dependency.request.count`, `.error.count`, `.duration`, status `ok`/`timeout`/`unavailable`/`expected_failure` ([observe-dependency.ts:8](../../../lms/packages/common/src/telemetry/observe-dependency.ts#L8));
  - tiến trình: `process.cpu.time`, `process.memory.usage` ([service-metrics.ts:41](../../../lms/packages/observability/src/service-metrics.ts#L41));
  - hàng đợi: `rabbitmq_detailed_queue_*` do Collector scrape từ broker mỗi 5 s, gán `service.name` là worker tiêu thụ ([otel-collector.yaml:10](../../../aiops-platform/observability/otel-collector.yaml#L10), [:46](../../../aiops-platform/observability/otel-collector.yaml#L46)).
  
  Tên sau khi vào Prometheus (hậu tố `_total`, `_seconds`) ở [data dictionary v2](telemetry-data-dictionary-v2.md).
- **Log:** log JSON có cấu trúc, ba event: `http.server.request` (access log, bỏ `/health`), `http.server.error`, `dependency.failure` ([http-telemetry-middleware.ts:44](../../../lms/packages/observability/src/http-telemetry-middleware.ts#L44), [structured-logger.ts:150](../../../lms/packages/observability/src/structured-logger.ts#L150)); gửi Loki qua OTLP ([otel-collector.yaml:86](../../../aiops-platform/observability/otel-collector.yaml#L86)), có `trace_id` để nối với trace. 4 worker không ghi log khi xử lý command (theo tài liệu: [explanations-v2/05](../explanations-v2/05-observability.md) mục 3.5).
- **Grafana:** datasource Prometheus, Tempo, Loki có liên kết trace ↔ log ([grafana-datasources.yaml](../../../aiops-platform/observability/grafana-datasources.yaml)); dashboard "AIOps LMS — Service overview" gồm RED theo service, RED theo route, dependency và broker, trace và log ([service-overview.json](../../../aiops-platform/observability/dashboards/service-overview.json)).

## 4. Workload

Mức 2+ (bán thực): phiên học viên phát lại từ log Moodle thật, cộng giảng viên, admin và job lịch theo tham số giả định ([ADR-007](../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md); thiết kế canonical [workload-design-v1](workload-design-v1.md)).

### 4.1. Từ log Moodle tới kế hoạch phiên

- **Nguồn:** log Moodle Unistudium 2022, Zenodo DOI 10.5281/zenodo.13763175, CC BY 4.0 ([moodle-to-sessions.mjs:27](../../../aiops-platform/load/tools/moodle-to-sessions.mjs#L27)); tải và kiểm md5, sha256 bằng [fetch-moodle-log.sh](../../../aiops-platform/load/tools/fetch-moodle-log.sh).
- **Cắt phiên** khi nghỉ quá 30 phút ([sessionize.mjs:18](../../../aiops-platform/load/tools/moodle/sessionize.mjs#L18)). Ngày 0–59 là đoạn xây kế hoạch, ngày từ 60 là hold-out chỉ dùng để kiểm độ thực ([moodle-to-sessions.mjs:57](../../../aiops-platform/load/tools/moodle-to-sessions.mjs#L57)).
- **Kế hoạch phiên** ([build-replay-plan.mjs](../../../aiops-platform/load/tools/build-replay-plan.mjs), [replay-plan.mjs](../../../aiops-platform/load/tools/replay-plan.mjs)): chồng k = 4 ngày vào một run 2.880 s (48 phút), nén lịch 30 lần; chỉ thời điểm bắt đầu phiên bị nén, think time giữ nguyên, kẹp trần 300 s ([replay-plan.mjs:86](../../../aiops-platform/load/tools/replay-plan.mjs#L86)).
  - `normal-mixed`: k ngày gần trung vị số phiên/ngày nhất;
  - `healthy-spike`: ngày đông nhất và k − 1 ngày đông kế tiếp ([replay-plan.mjs:56](../../../aiops-platform/load/tools/replay-plan.mjs#L56)).
  
  Ngày được chia cho train, validation, test để run test không dùng ngày của dữ liệu phát triển ([replay-plan.mjs:25](../../../aiops-platform/load/tools/replay-plan.mjs#L25)). Kế hoạch nằm ngoài Git, sinh lại được và kiểm bằng sha256 ([mốc phát hành](system-release-baseline-v1.md) mục 6).

### 4.2. Kịch bản k6

- Một run gồm học viên (phát lại kế hoạch, `ramping-arrival-rate` theo ô 30 s), giảng viên, admin ad hoc và các việc một lần (gửi thông báo hàng loạt, dọn media) trên "ngày nén 48 phút" ([profile.js:39](../../../aiops-platform/load/scenarios/profile.js#L39), [reaction.js:105](../../../aiops-platform/load/lib/reaction.js#L105)).
- Hành trình học viên: đăng nhập, dashboard, duyệt và xem khóa học, ghi danh, đọc bài, xem media, làm quiz, thông báo, hồ sơ ([student-replay.js:226](../../../aiops-platform/load/model/student-replay.js#L226)).
- Giảng viên và admin theo [staff-assumed-v1.json](../../../aiops-platform/load/params/staff-assumed-v1.json): 90 phiên giảng viên mỗi ngày; chuỗi AI tải tài liệu, đồng bộ trích xuất, chạy job AI (`SYNTHESIZE_LESSON`, `GENERATE_QUIZ`) ([staff.js:285](../../../aiops-platform/load/model/staff.js#L285)); admin chạy job `MEDIA_UNUSED_CLEANUP` qua scheduler ([staff.js:525](../../../aiops-platform/load/model/staff.js#L525)).
- Setup tạo provider AI trỏ tới `llm-stub` ([profile.js:135](../../../aiops-platform/load/scenarios/profile.js#L135)). k6 in dòng `workload_start`; runner chờ dòng này rồi mới bật lịch lỗi ([run-experiment.mjs:395](../../../aiops-platform/experiments/run-experiment.mjs#L395)).
- Threshold: không rơi iteration, `http_req_failed` < 0,5% ([profile.js:118](../../../aiops-platform/load/scenarios/profile.js#L118)). Run lỗi có thể vượt threshold, khi đó k6 thoát mã 99; runner chấp nhận mã này ([run-experiment.mjs:128](../../../aiops-platform/experiments/run-experiment.mjs#L128)). Ở final test có 5 run như vậy: 4 run C6 và một run C2 `healthy-spike` (theo [runbook tái lập](../guides/reproducibility-runbook-v1.md) mục 4, đếm từ manifest của run thô ngoài Git).

### 4.3. Kiểm chứng độ thực

[validate-realism.mjs](../../../aiops-platform/load/tools/validate-realism.mjs) so traffic với hold-out theo tiêu chí v2 đăng ký trước khi chấm, ngày 19/11/2026 ([workload-realism-criteria-v2](workload-realism-criteria-v2.md); mã chấm [realism-v2.mjs:31](../../../aiops-platform/load/tools/realism-v2.mjs#L31)). Kết quả trên dữ liệu phát triển ở [workload-realism-report-v1](workload-realism-report-v1.md); trên 22 run test ở [báo cáo phát hiện](final-test-detection-report-v1.md) mục 4.

## 5. Fault và ground truth

### 5.1. Lỗi và case

Lịch lỗi theo [fault-manifest-v2.json](../../../aiops-platform/faults/manifests/fault-manifest-v2.json): run 2.880 s, warm-up 360 s, lỗi mặc định bắt đầu ở giây 1.080 (phút 18), sau khi gỡ còn ít nhất 600 s recovery ([:5](../../../aiops-platform/faults/manifests/fault-manifest-v2.json#L5)).

| Case | Fault | Cơ chế | Thời lượng | Root cause (service / thành phần) |
| --- | --- | --- | --- | --- |
| C2 | FC | toxiproxy: trễ 200 ms ± 20 trên `course-to-postgres` | 600 s | `course` / `course-postgres` |
| C3 | FD | `llm-stub`: trễ 30–35 s mỗi lời gọi | 900 s | `ai` / `ai-llm-provider` |
| C4 | FA | toxiproxy: trễ 300 ms ± 30 trên `media-to-minio` và `media-worker-to-minio` | 600 s | `media` / `media-minio` |
| C6 | FG | `docker pause identity` | 300 s | `identity` / `identity` |

Nguồn: [fault-manifest-v2.json:13–166](../../../aiops-platform/faults/manifests/fault-manifest-v2.json#L13). FB, FE, FF, FH ngoài MVP, không có trong manifest; bảng FA–FH đầy đủ ở [data-ownership-and-fault-matrix-v2](data-ownership-and-fault-matrix-v2.md).

- **Lớp fault** [compose.faults.yaml](../../../aiops-platform/faults/compose.faults.yaml) ghép sau stack đầy đủ: toxiproxy với 3 proxy ([toxiproxy.json](../../../aiops-platform/faults/toxiproxy.json)) nằm trên đường đi ở **mọi** run, kể cả run khỏe; `llm-stub` giả API kiểu OpenAI ([server.mjs](../../../aiops-platform/faults/llm-stub/server.mjs)); TTL service token 60 s.
- **Điều khiển:** [fault-control.mjs](../../../aiops-platform/faults/fault-control.mjs) (toxic, stub, `pause` chỉ cho 11 runtime LMS); [fault-schedule.mjs](../../../aiops-platform/faults/fault-schedule.mjs) kiểm manifest (không bật trong warm-up, đủ recovery), bật và gỡ đúng giờ, ghi `faults.jsonl` với `drift_ms`, gỡ lỗi cả khi bị ngắt ([:189](../../../aiops-platform/faults/fault-schedule.mjs#L189)). Tùy chọn `align_peak` đặt cửa sổ lỗi vào đoạn nhiều phiên bắt đầu nhất ([:83](../../../aiops-platform/faults/fault-schedule.mjs#L83)).

### 5.2. Ground truth

- Runner sinh `ground-truth.json` sau mỗi run bằng `aiops-training ground-truth` ([run-experiment.mjs:592](../../../aiops-platform/experiments/run-experiment.mjs#L592), [cli.py:190](../../../aiops-platform/training/src/aiops_training/cli.py#L190)). Schema `ground-truth.v1` ([build.py:20](../../../aiops-platform/training/src/aiops_training/ground_truth/build.py#L20); tài liệu [telemetry-and-ground-truth-schema-v1](telemetry-and-ground-truth-schema-v1.md) mục 8).
- `fault_start`, `fault_end` lấy từ thời điểm bật, gỡ thành công trong `faults.jsonl`, không bao giờ suy từ anomaly ([build.py:1](../../../aiops-platform/training/src/aiops_training/ground_truth/build.py#L1)). Root cause, triệu chứng và đường lan kỳ vọng theo case ở [cases.py](../../../aiops-platform/training/src/aiops_training/ground_truth/cases.py).
- **Kiểm trên telemetry:** C2, C3, C4 phải thấy độ trễ phụ thuộc tăng ≥ 2 lần; C6 phải thấy `identity` ngừng nhịp CPU và `gateway-identity-token` lỗi trong khoảng trễ kỳ vọng ([validate.py:128](../../../aiops-platform/training/src/aiops_training/ground_truth/validate.py#L128)). Trượt thì `run_status = invalid`.
- **Đối chiếu độc lập** (Gate M3): [verify-raw-ground-truth.mjs](../../../aiops-platform/experiments/verify-raw-ground-truth.mjs) không dùng code ground truth mà truy vấn thẳng Prometheus, Tempo, Loki; phải chạy tay ngay sau run, trước khi run sau reset stack.

## 6. Pipeline phân tích

Gói Python `aiops-training` ([training/README](../../../aiops-platform/training/README.md)). Lệnh một bước `aiops-training analyze` chạy chuỗi dưới đây cho một run (detector `fused` và ngưỡng tĩnh; robust z và Isolation Forest chỉ chạy trong thủ tục phân tích đã đăng ký, mục 7.2), theo thứ tự ở [analyze.py:605](../../../aiops-platform/training/src/aiops_training/pipeline/analyze.py#L605).

### 6.1. Feature

- Cửa sổ 30 s, bước 15 s trong pipeline phân tích (`FEATURE_WINDOW_S = 30`, [analyze.py:47](../../../aiops-platform/training/src/aiops_training/pipeline/analyze.py#L47); bước 15 s mặc định ở [pipeline.py:103](../../../aiops-platform/training/src/aiops_training/features/pipeline.py#L103)).
- Ba bảng ([baseline.py:78](../../../aiops-platform/training/src/aiops_training/features/baseline.py#L78)):
  - `service_windows`: request rate, error rate, latency p50/p95/p99, CPU, bộ nhớ, tỉ lệ trace lỗi, latency p95 phía downstream, tỉ lệ log lỗi;
  - `edge_windows` theo (bên gọi, `dependency_identity`): số lời gọi, tỉ lệ lỗi, tỉ lệ timeout, duration trung bình và p95;
  - `queue_windows` theo (worker, queue): messages ready, unacked, consumers.
- Cờ im lặng `telemetry_silent` (và `caller_silent`, `consumer_silent`) khi một runtime ngừng phát telemetry ([baseline.py:100](../../../aiops-platform/training/src/aiops_training/features/baseline.py#L100)).
- Robust z theo baseline fit chỉ trên run train khỏe: z = (x − median)/scale; scale = 1,4826 × MAD, nếu MAD = 0 thì 1,2533 × độ lệch tuyệt đối trung bình, không nhỏ hơn sàn theo đơn vị ([baseline.py:34](../../../aiops-platform/training/src/aiops_training/features/baseline.py#L34)). Baseline đã freeze: `baselines/dataset-v0-w30.json` ([analyze.py:50](../../../aiops-platform/training/src/aiops_training/pipeline/analyze.py#L50)).

### 6.2. Detector và incident

- 11 tín hiệu có hướng (`signals.v1`) thuộc ba modality M (metric), T (trace), L (log) ([signals.py:60](../../../aiops-platform/training/src/aiops_training/anomaly/signals.py#L60)).
- Bốn detector, config đã freeze `detector-e1.v1`. `analyze` chỉ chạy `fused` và ngưỡng tĩnh ([analyze.py:358](../../../aiops-platform/training/src/aiops_training/pipeline/analyze.py#L358)); robust z và Isolation Forest chạy thêm trong `final-analysis.sh prepare` cho E1 và E5 ([final-analysis.sh:97](../../../aiops-platform/experiments/freeze/final-analysis.sh#L97)) ([detector-e1-v1.json](../../../aiops-platform/training/configs/detector-e1-v1.json)):
  - **ngưỡng tĩnh** trên giá trị thô, ví dụ p95 2,0 s, tỉ lệ lỗi 0,1;
  - **robust z**, ngưỡng 5;
  - **Isolation Forest** fit theo service trên vector z (model ngoài Git, mốc phát hành mục 6);
  - **fused**: trung bình có trọng số 1/3 mỗi modality trên modality có dữ liệu ([detectors.py:160](../../../aiops-platform/training/src/aiops_training/anomaly/detectors.py#L160)).
  
  Cửa sổ `telemetry_silent` luôn bị coi là vượt ngưỡng ([detectors.py:16](../../../aiops-platform/training/src/aiops_training/anomaly/detectors.py#L16)).
- **Incident** (`incident-e1.v1`, [incident-e1-v1.json](../../../aiops-platform/training/configs/incident-e1-v1.json)): mở khi vượt ngưỡng 4 cửa sổ liên tiếp, đóng sau 3 cửa sổ bình thường; gộp theo thời gian (merge gap 300 s, correlation window 300 s) ([lifecycle.py](../../../aiops-platform/training/src/aiops_training/incident/lifecycle.py)). Pipeline phân tích chỉ dựng incident từ detector `fused` ([analyze.py:358](../../../aiops-platform/training/src/aiops_training/pipeline/analyze.py#L358)).

### 6.3. RCA engine `rca-engine.v1`

Bản ghi freeze [rca-engine-v1.json](../../../aiops-platform/training/configs/rca-engine-v1.json), config chi tiết [rca-engine-dev-v1.json](../../../aiops-platform/training/configs/rca-engine-dev-v1.json). Mỗi service ứng viên có điểm R = Σ w·c trên năm thành phần, trọng số A 0,3; T 0,2; P 0,2; E 0,2; V 0,1 ([ranker.py:51](../../../aiops-platform/training/src/aiops_training/rca/engine/ranker.py#L51)):

| Thành phần | Ý nghĩa |
| --- | --- |
| A | Độ bất thường lớn nhất của service, chuẩn hóa; service im lặng có A = 1 |
| T | Bất thường của service bắt đầu sớm: so onset của service với t0, onset sớm nhất của mọi service (kể cả cạnh). T = 1 khi chậm hơn t0 không quá 15 s, rồi giảm tuyến tính tới `detected_at`; không có onset thì T = 0 (`components.temporal` trong config dev) |
| P | Đồ thị phụ thuộc ([graph-v1.json](../../../aiops-platform/training/configs/graph-v1.json)) giải thích được triệu chứng ở service khác; prior theo loại cạnh sync 1,0, auth 1,0, async 0,8, shared 0,3; đường dài tối đa 2 |
| E | Cạnh gọi tới service bất thường (lỗi, timeout, p95), quy về chủ sở hữu |
| V | Số modality (M, T, L) ủng hộ |

Kết quả: Top-k kèm tối đa 5 evidence mỗi ứng viên, chọn xoay vòng theo modality; `mechanism` (`dependency_latency`, `dependency_unavailable`, `queue_backlog`); verdict `ranked` hoặc `insufficient_evidence` ([ranker.py:71](../../../aiops-platform/training/src/aiops_training/rca/engine/ranker.py#L71), [evidence.py:65](../../../aiops-platform/training/src/aiops_training/rca/engine/evidence.py#L65)). Trọng số và độ dài đường chọn trên validation ([rca-engine-validation-report-v1](rca-engine-validation-report-v1.md)).

### 6.4. Baseline `rca-e2.v1`

Bảy phương pháp so sánh, freeze ở [rca-e2-v1.json](../../../aiops-platform/training/configs/rca-e2-v1.json), luật chung ở [rca-baselines-v1.json](../../../aiops-platform/training/configs/rca-baselines-v1.json):
- Max anomaly, Earliest anomaly, ngưỡng tĩnh, Graph-aware simple: bốn baseline dựa trên điểm bất thường;
- `base-manual-auto`: mô phỏng quy trình điều tra thủ công của SRE (dashboard RED, rồi trace) ([manual.py](../../../aiops-platform/training/src/aiops_training/rca/manual.py));
- SimpleRCA ([simplerca.py](../../../aiops-platform/training/src/aiops_training/rca/simplerca.py)) và BARO qua RCAEval 1.12.3 ([baro.py](../../../aiops-platform/training/src/aiops_training/rca/baro.py)).

### 6.5. Lệnh `analyze` và suy giảm E3

- Bước: kiểm sha256 config ghim → export hoặc chép telemetry → quality → feature → detector → incident → RCA engine → (tùy chọn) 7 baseline → báo cáo. Mỗi bước có mã thoát riêng, 10 tới 20 ([analyze.py:57](../../../aiops-platform/training/src/aiops_training/pipeline/analyze.py#L57)). Không đọc ground truth.
- Quality `fail` thì dừng (mã 13), trừ khi có `--continue-on-quality-fail` ([analyze.py:332](../../../aiops-platform/training/src/aiops_training/pipeline/analyze.py#L332)).
- Suy giảm cho E3 (`degradation.v1`, [degradation-v1.json](../../../aiops-platform/training/configs/degradation-v1.json)): giữ 50% hoặc 10% trace, bỏ `trace_id` trong log, bỏ hẳn metric, trace hoặc log. Giữ trace theo băm của `seed:trace_id`, nên tái lập được ([degradation.py:136](../../../aiops-platform/training/src/aiops_training/telemetry/degradation.py#L136)).

## 7. Pipeline thực nghiệm

### 7.1. Runner và run spec

`run-experiment.mjs` chạy một run từ đầu tới cuối ([run-experiment.mjs:11](../../../aiops-platform/experiments/run-experiment.mjs#L11)):
1. preflight: `run_id` chưa dùng, không có k6 đang chạy, RAM trống ≥ 4.000 MB, đĩa trống ≥ 5.000 MB ([:184](../../../aiops-platform/experiments/run-experiment.mjs#L184), [:832](../../../aiops-platform/experiments/run-experiment.mjs#L832));
2. reset stack (`down --volumes`, `up --build --wait`), nạp seed;
3. tải k6 (`grafana/k6:1.3.0`) song song với lịch lỗi ([:44](../../../aiops-platform/experiments/run-experiment.mjs#L44), [:381](../../../aiops-platform/experiments/run-experiment.mjs#L381)); gỡ lỗi;
4. export telemetry, quality report; nếu export trace có lỗi thì chờ 600 s và export lại một lần, giữ bản có mức vấn đề nhẹ hơn (`rank`), hòa thì bản có độ phủ ứng viên cao hơn ([eligibility.mjs:172](../../../aiops-platform/experiments/lib/eligibility.mjs#L172); [:533](../../../aiops-platform/experiments/run-experiment.mjs#L533));
5. ground truth, feature ([:595](../../../aiops-platform/experiments/run-experiment.mjs#L595), [:614](../../../aiops-platform/experiments/run-experiment.mjs#L614)).

Run spec `run-spec.v1` ([spec.mjs](../../../aiops-platform/experiments/lib/spec.mjs)): split và dải seed (pilot 1–999, train 1000–1999, validation 2000–2999, test 3000–3999), profile `normal-mixed` hoặc `healthy-spike`, case C2/C3/C4/C6 hoặc không lỗi. Ledger `experiment-ledger.v1` chỉ ghi thêm, mỗi run hai dòng `run.started`, `run.finished` ([ledger.mjs](../../../aiops-platform/experiments/lib/ledger.mjs)).

### 7.2. Dataset, freeze và phân tích đã đăng ký

- **Dataset** [dataset-v1.json](../../../aiops-platform/experiments/datasets/dataset-v1.json), 32 slot ([dataset-v1](dataset-v1.md)): train 4 run khỏe; validation 4 fault run và 2 run khỏe; test 16 fault run (4 case × lần lặp 2–5, lần lặp 5 trùng cao điểm `healthy-spike`) và 6 run khỏe.
- **Freeze** ([freeze/README](../../../aiops-platform/experiments/freeze/README.md), [freeze.mjs](../../../aiops-platform/experiments/freeze/freeze.mjs)): commit freeze `599f9a0`. Sau freeze (pha B) chỉ được sửa `docs/`, `ledger.jsonl`, `dataset-v1.json` (phần gắn run), `training/evaluations/final-test-v1/` và `specs/dataset-v1/replacements/`; riêng protocol v1 và bản đăng ký trước vẫn bị khóa dù nằm trong `docs/` ([freeze.mjs:47](../../../aiops-platform/experiments/freeze/freeze.mjs#L47), [:55](../../../aiops-platform/experiments/freeze/freeze.mjs#L55)).
- **Phân tích đã đăng ký** [final-analysis.sh](../../../aiops-platform/experiments/freeze/final-analysis.sh): `prepare` (chạy `analyze` cho mỗi run, sinh 6 biến thể suy giảm và 4 biến thể ablation), `rca-runs`, `evaluate` (E1–E5). Thủ tục theo [bản đăng ký trước](final-test-preregistration-v1.md) và [protocol v1](evaluation-protocol-v1.md).
- **Gói kết quả** `final-results-v1`: 1.321 file băm sha256, kiểm bằng `freeze_results.py check` ([results-freeze/README](../../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md)).

## 8. Bảng phiên bản canonical

Tài liệu thiết kế có nhiều phiên bản trong `docs/processed/architecture/`. Cột "Bản cũ ghi đã thay thế" cho biết người đọc mở nhầm bản cũ có được báo hay không.

| Chủ đề | Canonical | Bản lịch sử | Bản cũ ghi đã thay thế? | Ghi chú |
| --- | --- | --- | --- | --- |
| Blueprint testbed | [backend-microservice-testbed-blueprint-v2](backend-microservice-testbed-blueprint-v2.md) | [backend_microservice_testbed_blueprint](backend_microservice_testbed_blueprint.md) | Có (dòng 3), nhưng dòng 5 vẫn ghi "Canonical source of truth" | v2 còn ghi trạng thái "Đề xuất" |
| Service catalogue và topology | [v2](service-catalogue-and-topology-v2.md) | [v1](service-catalogue-and-topology-v1.md) | Không; v1 vẫn ghi "Vị trí canonical" | |
| Hợp đồng HTTP và event | [v2](http-and-event-contracts-v2.md) | [v1](http-and-event-contracts-v1.md) | Không; v1 vẫn ghi "Vị trí canonical" | |
| Chính sách resilience phụ thuộc | [v2](dependency-resilience-policy-v2.md) | [v1](dependency-resilience-policy-v1.md) | Có | v2 mô tả hành vi code ngày 29/10/2026 |
| Sở hữu dữ liệu và ma trận fault | [v2](data-ownership-and-fault-matrix-v2.md) | [v1](data-ownership-and-fault-matrix-v1.md) | Không | |
| Schema telemetry và ground truth | [v1](telemetry-and-ground-truth-schema-v1.md) | [v0](telemetry-and-ground-truth-schema-v0.md) | Có | Tên cột vật lý theo [data dictionary v2](telemetry-data-dictionary-v2.md) |
| Blueprint phân tích, anomaly, RCA | [v1](analysis-anomaly-rca-blueprint-v1.md) | [bản không số](analysis-anomaly-rca-blueprint.md) | Có (dòng 3), nhưng dòng 5 vẫn ghi "Canonical source of truth" | v1 còn ghi "chờ Đức tự xác nhận" dù config đã freeze |
| Protocol đánh giá | [v1](evaluation-protocol-v1.md) | [v0](evaluation-protocol-v0.md) | Có | Thủ tục final test theo [bản đăng ký trước](final-test-preregistration-v1.md) |
| Dataset | [v1](dataset-v1.md) | [v0](dataset-v0.md) | Một phần: chỉ mục test của v0 nói đã thay bằng v1 | Train và validation của v0 vẫn là dữ liệu phát triển |
| Workload | [workload-design-v1](workload-design-v1.md) | — | — | Không có v0 |
| Tiêu chí độ thực | [workload-realism-criteria-v2](workload-realism-criteria-v2.md) | Tiêu chí v1 nằm trong [workload-realism-report-v1](workload-realism-report-v1.md) mục 1 | — | Đăng ký trước khi chấm, ngày 19/11/2026 |
| Fault manifest | [fault-manifest-v2.json](../../../aiops-platform/faults/manifests/fault-manifest-v2.json) | [fault-manifest-v1.json](../../../aiops-platform/faults/manifests/fault-manifest-v1.json) | Không; v2 khai `supersedes` | Run pilot cũ ghi `manifest_version` 1.0.0 |
| Case phức tạp | [complex-case-catalogue-and-rca-result-v0](complex-case-catalogue-and-rca-result-v0.md) | — | — | Phần đã đo ở [fault-pilot-report-v1](fault-pilot-report-v1.md) được ưu tiên |

Báo cáo một phiên bản dùng để chốt config (không có bản thay thế):

| Báo cáo | Chốt gì |
| --- | --- |
| [fault-pilot-report-v1](fault-pilot-report-v1.md) | Tham số lỗi của `fault-manifest-v2` |
| [detection-validation-report-v1](detection-validation-report-v1.md) | `detector-e1.v1`, `incident-e1.v1` |
| [rca-baseline-validation-report-v1](rca-baseline-validation-report-v1.md) | `rca-e2.v1` |
| [rca-engine-validation-report-v1](rca-engine-validation-report-v1.md) | `rca-engine.v1` |
| [rca-mvp-pilot-report-v1](rca-mvp-pilot-report-v1.md) | Demo Gate M4, không chốt config |

## 9. Chỗ tài liệu khác code

Theo nguyên tắc ở đầu tài liệu: code đúng. Tài liệu cũ và tài liệu đóng băng không sửa ở task này; README ngoài `docs/` nằm ngoài đường dẫn được phép sửa sau freeze ([mốc phát hành](system-release-baseline-v1.md) mục 10).

| # | Tài liệu ghi | Code hoặc config | Ảnh hưởng |
| --- | --- | --- | --- |
| 1 | Tempo giới hạn 512 MiB: [docker-compose/README.md:225](../../../docker-compose/README.md#L225); [explanations-v2/05](../explanations-v2/05-observability.md) sơ đồ mục 4 và G5; [06](../explanations-v2/06-stack-and-workflows-guide.md), [08](../explanations-v2/08-ai-rca-design.md) (ba file explanations-v2 đã sửa ngày 09/12/2026, khi đóng tuần 22) | 1536 MiB ([observability/compose.yaml:72](../../../aiops-platform/observability/compose.yaml#L72)); [observability README](../../../aiops-platform/observability/README.md) ghi đúng | Chỉ là ghi chú vận hành |
| 2 | Feature dùng cửa sổ 30 s | Pipeline phân tích dùng 30 s ([analyze.py:47](../../../aiops-platform/training/src/aiops_training/pipeline/analyze.py#L47)); bước `features` của runner dùng mặc định 60 s ([run-experiment.mjs:615](../../../aiops-platform/experiments/run-experiment.mjs#L615), [pipeline.py:102](../../../aiops-platform/training/src/aiops_training/features/pipeline.py#L102)) | `runs/<run_id>/telemetry/features/` là cửa sổ 60 s; E1–E5 dùng `features-w30` do `analyze` sinh |
| 3 | Docstring gom incident: "đồ thị phụ thuộc v2 thay ở tuần 17" ([lifecycle.py:39](../../../aiops-platform/training/src/aiops_training/incident/lifecycle.py#L39)) | Gom incident chỉ theo thời gian; đồ thị chỉ dùng trong RCA | Không; đúng như đã chạy final test |
| 4 | [dataset-v1](dataset-v1.md) ghi đã freeze | `"status": "draft"` ([dataset-v1.json:4](../../../aiops-platform/experiments/datasets/dataset-v1.json#L4)) | Nhãn; nội dung khai báo được kiểm bằng `declaration_sha256` |
| 5 | Lineage ghim `detector-e1-v1.json`, `incident-e1-v1.json` | Trường `version` ghi `detection-candidates.v2` (phiên bản tập ứng viên) trong [rca-engine-v1.json:73](../../../aiops-platform/training/configs/rca-engine-v1.json#L73), [rca-e2-v1.json:161](../../../aiops-platform/training/configs/rca-e2-v1.json#L161) | Nhãn; sha256 ghim đúng file |
| 6 | Đường dẫn dataset manifest | Đường dẫn tuyệt đối sang worktree cũ ở [detector-e1-v1.json:57](../../../aiops-platform/training/configs/detector-e1-v1.json#L57), [rca-e2-v1.json:185](../../../aiops-platform/training/configs/rca-e2-v1.json#L185) | Chỉ là provenance |
| 7 | Luật 6 của [results-freeze README](../../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md) nhắc `final-test-preregistration-v2` | Chỉ có [v1](final-test-preregistration-v1.md) | File thuộc gói kết quả, không sửa; đọc là v1 |
| 8 | Lớp fault "PR #75, chưa merge": [explanations-v2/04](../explanations-v2/04-testbed-architecture.md) mục lớp gây lỗi; [blueprint v2](backend-microservice-testbed-blueprint-v2.md) dòng 5 | Lớp fault có trong repo ([aiops-platform/faults/](../../../aiops-platform/faults/README.md)) | Lỗi thời |
| 9 | Metric `lms_dependency_request_count` … ([dependency-resilience-policy-v2:222](dependency-resilience-policy-v2.md)) | Tên trong Prometheus có hậu tố: `lms_dependency_request_count_total`, `lms_dependency_duration_seconds_*` ([data dictionary v2](telemetry-data-dictionary-v2.md)) | Truy vấn theo tên cũ không ra dữ liệu |
| 10 | TTL service token 10 phút ([explanations-v2/04](../explanations-v2/04-testbed-architecture.md)) | 600 s ở stack thường, 60 s khi ghép lớp fault, tức mọi run thực nghiệm ([compose.faults.yaml:89](../../../aiops-platform/faults/compose.faults.yaml#L89)) | Giải thích khoảng yên lặng của C6 |
| 11 | `gracefulStop` 2 phút ([workload-design-v1](workload-design-v1.md) mục profile) | 60 s ([student-scenario.js:33](../../../aiops-platform/load/model/student-scenario.js#L33)) | Không |
| 12 | `workload_profile` của ground truth có dạng `normal-mixed@v1` ([workload-design-v1](workload-design-v1.md)) | Ghi `plan_id`, ví dụ `moodle-normal-mixed-k4-test-v1` ([build.py:146](../../../aiops-platform/training/src/aiops_training/ground_truth/build.py#L146)) | Không; `plan_id` chính xác hơn |
| 13 | `workload_parameters` của ground truth có `plan_path`, `run_seconds`, … | `build.py` đọc khóa cấp cao nhất, còn k6 đặt chúng lồng trong `workload_parameters`, nên bị rơi ([build.py:148](../../../aiops-platform/training/src/aiops_training/ground_truth/build.py#L148), [profile.js:381](../../../aiops-platform/load/scenarios/profile.js#L381)) | Thông tin kế hoạch chỉ còn ở `workload-manifest.json` và `k6-summary.json` của run |
| 14 | Mức 2+ phát phiên bằng các hàm ở `journeys/` ([workload-design-v1](workload-design-v1.md)) | `journeys/` chỉ dùng ở mức 1 ([level-1.js](../../../aiops-platform/load/scenarios/level-1.js)); mức 2+ dùng `model/student-replay.js`, `model/staff.js` | Không |
| 15 | Mọi fault run chạy `normal mixed` ([workload-design-v1](workload-design-v1.md) mục lịch fault) | Lần lặp 5 của mỗi case chạy trên `healthy-spike`, trùng cao điểm ([dataset-v1](dataset-v1.md)) | Thiết kế dataset sau đó (ADR-007) đã đổi |
| 16 | "Chưa kiểm chứng (fault manifest làm ở tuần 14)" ([telemetry-and-ground-truth-schema-v1](telemetry-and-ground-truth-schema-v1.md) dòng 998) | Đã hiện thực: `fault_start` lấy từ log của `fault-schedule` ([build.py](../../../aiops-platform/training/src/aiops_training/ground_truth/build.py)) | Lỗi thời |
| 17 | `demo_analyze.sh --export` export lại từ stack ([script](../../../aiops-platform/training/scripts/demo_analyze.sh)) | Cờ đọc `<run>/k6-summary.json`, runner ghi ở `<run>/workload/k6-summary.json` | Cờ không dùng được; [kịch bản demo](../guides/demo-script-v1.md) đã ghi |
| 18 | Comment của script tạo DB: mỗi role không đọc được DB khác ([02-create-v2-databases.sh:2](../../../docker-compose/postgres-init/02-create-v2-databases.sh#L2)) | Chỉ 5 DB của [02-create-v2-databases.sh:28](../../../docker-compose/postgres-init/02-create-v2-databases.sh#L28) có `REVOKE ALL … FROM PUBLIC`; `identity_db` ([00-create-identity-database.sh](../../../docker-compose/postgres-init/00-create-identity-database.sh)) không có, PUBLIC giữ quyền CONNECT và TEMP mặc định | Không ảnh hưởng thực nghiệm |
