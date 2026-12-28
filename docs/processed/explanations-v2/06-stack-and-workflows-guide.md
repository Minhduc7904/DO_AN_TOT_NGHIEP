# Hướng dẫn tự dựng testbed và hiểu 7 luồng W1–W7

> **File này giải thích gì:** cách tự dựng testbed (LMS + bộ quan sát) trên máy của bạn, rồi hiểu 7 luồng nghiệp vụ W1–W7 bằng **trace thật**. Phần A–F và phần I là những gì cần cho **điều kiện 5 của Gate R**: tự dựng stack từ máy sạch và tự giải thích được W1–W7. Phần J làm thêm: gây lỗi, tạo tải, export dữ liệu, chạy trọn một run.
>
> **Nguồn gốc (canonical):**
>
> - Dựng stack: [`../../../README.md`](../../../README.md), [`../../../lms/README.md`](../../../lms/README.md), [`../../../docker-compose/README.md`](../../../docker-compose/README.md), [`../../../postman/README.md`](../../../postman/README.md)
> - Tái lập và demo: [`../guides/reproducibility-runbook-v1.md`](../guides/reproducibility-runbook-v1.md), [`../guides/demo-script-v1.md`](../guides/demo-script-v1.md), [`../guides/m4-clean-environment-checklist-v1.md`](../guides/m4-clean-environment-checklist-v1.md)
> - Luồng W1–W7: [`../architecture/service-catalogue-and-topology-v2.md`](../architecture/service-catalogue-and-topology-v2.md) (mục 7), [`../../../lms/test/regression/`](../../../lms/test/regression/) (7 kịch bản), [`../../../lms/test/observability/support/flow-matrix.mjs`](../../../lms/test/observability/support/flow-matrix.mjs) (span bắt buộc của từng luồng)
> - Case: [`../architecture/complex-case-catalogue-and-rca-result-v0.md`](../architecture/complex-case-catalogue-and-rca-result-v0.md) (C1–C7), [`../architecture/fault-pilot-report-v1.md`](../architecture/fault-pilot-report-v1.md) (triệu chứng đo thật của C2, C3, C4, C6)
> - Phần J: README của [`faults/`](../../../aiops-platform/faults/README.md), [`load/`](../../../aiops-platform/load/README.md), [`training/`](../../../aiops-platform/training/README.md), [`experiments/`](../../../aiops-platform/experiments/README.md)
> - Gate R: [`../plan/plan-v0.4-24-weeks.md`](../plan/plan-v0.4-24-weeks.md)
>
> Khi ghi chú này khác code hoặc tài liệu gốc thì code đúng, rồi tới tài liệu gốc (thứ tự đầy đủ ở [`11-reading-guide.md`](11-reading-guide.md) mục 1).
>
> **Trạng thái:** viết 17/11/2026. Mọi lệnh và trace ở phần A–I đã chạy thật ngày đó, trên một bản clone mới của `main` (commit `a4545fb`). **Soát lại 28/12/2026** với `main` tại `1385e19` bằng cách đọc compose, `package.json`, script và README, không chạy lại stack. Số mili giây trong các trace vì vậy là số của ngày 17/11/2026; máy bạn sẽ ra số khác, nhưng hình dạng cây span phải giống. Lệnh ở phần J chép từ README và runbook.

---

## Cách dùng file này

Tổng thời gian dự kiến: **2–3 tiếng**, chia làm 3 chặng. Phần J tính riêng.

| Chặng | Việc | Thời gian ước lượng |
| --- | --- | --- |
| 1 | Phần A–C: chuẩn bị máy, dựng stack, kiểm tra stack sống | 30–60 phút (lần đầu build image lâu nhất) |
| 2 | Phần D–E: học cách tạo traffic và đọc trace | 20 phút |
| 3 | Phần F: đi qua W1–W7, mỗi luồng: chạy → mở trace → **tự giải thích bằng lời của mình** | 60–90 phút |
| (thêm) | Phần J: lớp gây lỗi, k6 mức 1, export và kiểm chất lượng; không thuộc Gate R | 30–45 phút, chưa tính J5 |

Ba điều cần biết trước khi bắt đầu:

1. **Bạn phải tự làm.** Điều kiện 5 của Gate R kiểm hiểu biết của người làm đồ án, không kiểm stack. Agent đã dựng stack từ môi trường sạch hai lần (Gate M4 ngày 01/12/2026 và thử runbook ngày 08/12/2026), nhưng cả hai lần đều được ghi rõ là không tính. Theo quyết định ngày 08/12/2026, bạn làm điều kiện này khi hoàn thiện đồ án; tới nay nó vẫn mở.
2. **File này để học, runbook để tái lập.** Ở đây bạn dựng stack rồi đi từng luồng để hiểu. Muốn kiểm lại kết quả đã công bố hoặc chạy trọn một run thí nghiệm thì theo [runbook tái lập](../guides/reproducibility-runbook-v1.md); mục J5 tóm tắt cách dùng.
3. **Trước khi xóa bất cứ thứ gì, đọc B7.** Mục đó nói lệnh nào xóa dữ liệu của stack, và dữ liệu campaign nằm ở đâu.

Các khái niệm như service, worker, trace, span, outbox, token… đã giải thích ở [`02-basic-concepts.md`](02-basic-concepts.md). Nếu gặp từ lạ, mở file đó.

Ký hiệu trong sơ đồ: `→` là gọi đồng bộ (HTTP, chờ trả lời); `⇒` là gửi command bất đồng bộ qua RabbitMQ; `[x]` là tên runtime (một chương trình đang chạy, là service hoặc worker). Tên dạng `media-minio` hay `course-postgres` là `dependency_identity`: tên của một kết nối, ghép từ bên gọi và thứ được gọi.

---

# Phần A — Chuẩn bị máy

## A1. Yêu cầu

| Thứ cần có | Ghi chú |
| --- | --- |
| Docker Engine + Docker Compose v2 | Lệnh `docker compose version` phải chạy được |
| RAM | Khoảng **8 GB** cho Docker. Kiểm `free -h` trước lệnh nặng; máy 15 GB thì đóng bớt trình duyệt, Discord… |
| Đĩa | Khoảng 14 GB cho image của stack đầy đủ cộng lớp gây lỗi (đo ngày 08/12/2026) |
| Git | Để lấy code |
| Node.js `22.13.1` | Cài qua `nvm` |
| pnpm `11.19.0` | Đi kèm Node qua Corepack, không cài riêng |
| Cổng trống | Xem bảng ở A4 |

Stack đầy đủ có 21 container; thêm lớp gây lỗi của phần J là 23.

## A2. Kiểm tra Docker đang trỏ đúng chỗ

Trên máy của bạn có **hai** Docker: Docker Desktop và Docker Engine cài thẳng trên Linux. Nếu đang chọn Docker Desktop mà Desktop lại không chạy, mọi lệnh `docker` sẽ báo lỗi kiểu:

```text
failed to connect to the docker API at unix:///home/<bạn>/.docker/desktop/docker.sock
```

Cách xử lý:

```bash
docker context ls            # xem đang chọn context nào (dấu *)
docker context use default   # chuyển sang Docker Engine của Linux
docker ps                    # phải chạy được, không báo lỗi
```

(Hoặc mở Docker Desktop lên, nếu bạn muốn dùng Desktop.)

## A3. Cài đúng phiên bản Node và pnpm

Repo ghim Node `22.13.1` và pnpm `11.19.0`. Sai bản pnpm thì lệnh bị từ chối với lỗi `ERR_PNPM_UNSUPPORTED_ENGINE`. Lệch bản Node trong cùng dòng 22 thì chưa chắc bị chặn: hai lần dựng ngày 01/12 và 08/12/2026 dùng Node `22.22.0` vẫn cài và chạy được. Vẫn nên dùng `22.13.1`, vì image của LMS cũng build bằng đúng bản đó.

```bash
cd <thư-mục-repo>/lms
nvm install 22.13.1     # chỉ cần lần đầu
nvm use                 # đọc file lms/.nvmrc → chuyển sang 22.13.1
hash -r                 # bắt shell quên đường dẫn node cũ (nếu không, node --version có thể vẫn báo bản cũ)
node --version          # phải là v22.13.1
corepack enable         # bật Corepack để nó tự chọn đúng pnpm
pnpm --version          # phải là 11.19.0 khi đang đứng trong lms/
```

**Luôn chạy lệnh `pnpm` từ bên trong thư mục `lms/`.** Corepack chọn phiên bản pnpm theo file `lms/package.json`. Đứng ở thư mục gốc repo (không có `package.json`) thì nó dùng pnpm mặc định của máy (trên máy bạn lúc viết là `9.15.9`) và sẽ bị chặn.

## A4. Các cổng sẽ bị chiếm

Kiểm tra không có chương trình nào khác đang dùng các cổng sau (`ss -ltn` để xem):

| Cổng | Thành phần | Cổng | Thành phần |
| --- | --- | --- | --- |
| `3000` | gateway | `5432` | PostgreSQL |
| `3001` | identity | `5672` / `15672` | RabbitMQ / trang quản trị RabbitMQ |
| `3003` | course | `9000` / `9001` | MinIO API / console |
| `3004` / `3005` | media / media-worker | `1025` / `8025` | Mailpit SMTP / giao diện Mailpit |
| `3006` / `3007` | notification / notification-worker | `4317` / `4318` | OTel Collector |
| `3009` / `3011` | ai / ai-worker | `9090` | Prometheus |
| `3018` / `3010` | scheduler / scheduler-worker | `3200` | Tempo |
| `3008` | **Grafana** (không phải scheduler) | `3100` | Loki |

`scheduler` bên trong mạng Docker dùng cổng `3008`, nhưng ra ngoài máy được đổi thành `3018`, vì `3008` đã dành cho Grafana.

Nếu một cổng đã bị chiếm, ví dụ Loki `3100`, đặt biến trước mọi lệnh compose: `LOKI_PORT=13100 docker compose ...`. Riêng cổng `3000` nên để trống: runner thí nghiệm (J5) luôn gọi gateway ở `127.0.0.1:3000`.

---

# Phần B — Dựng stack từng bước

Tất cả lệnh ở phần này chạy từ **thư mục gốc repo**, trừ khi ghi khác.

## B1. Lấy code mới nhất

Có hai cách. **Lấy bằng chứng Gate R thì dùng cách 1**, vì điều kiện ghi là "từ máy sạch".

```bash
# Cách 1: clone mới vào thư mục riêng
cd ~ && git clone https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP.git datn && cd datn
git status --short        # phải rỗng

# Cách 2: dùng lại thư mục đang có, để học
git switch main
git pull --ff-only
```

**Clone mới chưa đủ để gọi là sạch.** Dữ liệu của stack nằm trong Docker volume, và volume đi theo tên project (`aiops-lms`) chứ không theo thư mục code. Nếu máy còn volume từ lần dựng trước, clone mới sẽ dùng lại dữ liệu cũ. Bước kiểm nằm ở B5.

## B2. Cài thư viện

```bash
cd lms
pnpm install --frozen-lockfile    # --frozen-lockfile: cài đúng phiên bản trong lockfile, không tự nâng cấp
cd ..
```

Kết quả mong đợi: dòng cuối dạng `Done in …s using pnpm v11.19.0`.

## B3. Tạo file cấu hình `.env`

```bash
cp docker-compose/.env.example docker-compose/.env
```

File `.env` chứa mật khẩu dùng thử (không phải bí mật thật) và được Git bỏ qua. Biến `COMPOSE_PROJECT_NAME=aiops-lms` quyết định tiền tố tên container (`aiops-lms-course-1`), tên volume và tên mạng.

**Cẩn thận:** lệnh trên ghi đè `.env` đang có. Nếu bạn đã sửa `.env` (đổi cổng chẳng hạn) thì bỏ qua bước này.

## B4. Kiểm tra cấu hình Compose có hợp lệ không

```bash
docker compose --env-file docker-compose/.env -f docker-compose/compose.full.yaml config --quiet
```

Không in gì nghĩa là hợp lệ. File `compose.full.yaml` **ghép** LMS (`docker-compose/compose.yaml`) với bộ quan sát (`aiops-platform/observability/compose.yaml`).

## B5. Build và khởi động toàn bộ

Trước tiên, xem máy còn dữ liệu của lần dựng cũ không:

```bash
docker volume ls --filter name=aiops-lms_
```

Danh sách rỗng là sạch. Nếu có volume, hãy đọc B7 rồi quyết định: giữ để học tiếp trên dữ liệu cũ, hoặc xóa bằng `down --volumes` để bắt đầu lại từ đầu.

```bash
COMPOSE_PARALLEL_LIMIT=1 docker compose --env-file docker-compose/.env -f docker-compose/compose.full.yaml up --build -d --wait
```

Giải thích từng phần của lệnh:

| Phần | Nghĩa |
| --- | --- |
| `COMPOSE_PARALLEL_LIMIT=1` | Build từng image một, tránh tràn RAM (README khuyên khi máy hạn chế RAM) |
| `up` | Tạo và chạy container |
| `--build` | Build image từ code hiện tại trước khi chạy |
| `-d` | Chạy nền, trả lại terminal |
| `--wait` | Chỉ báo xong khi **mọi** container đã "healthy" (qua bài kiểm tra sức khỏe) |

Lần đầu trên máy chưa có cache, việc build image mất khá lâu (tải image nền, cài thư viện, biên dịch TypeScript). Số đo tham khảo ngày 08/12/2026: build tuần tự 16 image không dùng cache mất 14 phút 21 giây. Các lần sau nhanh hơn nhiều nhờ cache. Nếu vẫn hết RAM, build từng service bằng vòng lặp ở [runbook](../guides/reproducibility-runbook-v1.md) mục 2.4, rồi chạy lại lệnh trên.

Khi khởi động, mỗi service có database tự chạy `prisma migrate deploy` để tạo bảng, và `identity` tự tạo 3 tài khoản mẫu.

## B6. Xem trạng thái

```bash
docker compose --env-file docker-compose/.env -f docker-compose/compose.full.yaml ps
```

Phải thấy **21 thành phần**, tất cả `(healthy)`:

```text
LMS (11 runtime):  gateway, identity, course, media, media-worker, notification,
                   notification-worker, scheduler, scheduler-worker, ai, ai-worker
Hạ tầng LMS (5):   postgres, rabbitmq, minio, minio-init, mailpit
Quan sát (5):      otel-collector, prometheus, tempo, loki, grafana
```

`minio-init` là container phụ: nó tạo 5 bucket trong MinIO rồi nằm chờ. Nó không thoát, vì `--wait` coi container đã thoát là lỗi.

## B7. Dữ liệu nằm ở đâu, lệnh nào xóa nó

Máy bạn có hai loại dữ liệu, nằm ở hai chỗ khác nhau. Loại thứ nhất dựng lại được trong vài phút. Loại thứ hai mất là mất hẳn.

**Loại 1: dữ liệu của stack, trong Docker volume.** Project `aiops-lms` có 7 volume, tên thật có tiền tố `aiops-lms_`:

- nghiệp vụ: `postgres-data`, `minio-data`, `rabbitmq-data`;
- quan sát: `prometheus-data`, `tempo-data`, `loki-data`, `grafana-data`.

| Lệnh | Tác động lên volume |
| --- | --- |
| `docker compose … down` | Giữ nguyên |
| `docker compose … down --volumes` | **Xóa cả 7**: khóa học, tài khoản, trace, metric, log |
| Runner `run-experiment.mjs --confirm-reset aiops-lms` (J5) | **Tự xóa cả 7** rồi dựng lại |
| `pnpm run test:regression`, `test:observability`, `test:postman` | Xóa volume của project test riêng (`aiops-lms-test-*`), không đụng `aiops-lms` |
| `pnpm run testbed:reset` | Xóa volume của project `aiops-lms-local` |
| Seeder chạy lại (J3) | Giữ volume; xóa rồi nạp lại các dòng seed cũ |

Các lệnh `pnpm run test:…` và `testbed:reset` dùng cùng cổng với stack của bạn, nên phải `down` stack trước khi chạy. Hai clone trên cùng máy, nếu cùng tên project, dùng chung một bộ volume: xóa ở clone này là mất ở clone kia.

**Loại 2: dữ liệu campaign, là file trên đĩa.** Đây là bằng chứng của đồ án, không nằm trong Git và chỉ có trên máy bạn:

| Thư mục | Chứa gì |
| --- | --- |
| `~/DATN/wt-frozen-final-test-v1/aiops-platform/experiments/runs` | 23 run test thô (608 MB) |
| `~/DATN/wt-w15-t04/aiops-platform/experiments/runs` | Các run train và validation |
| `~/DATN/final-analysis-v1` | Thư mục làm việc của phân tích cuối (1,3 GB); trỏ tới hai thư mục trên bằng symlink |

Ngoài ra `~/DATN/runbook-clean-20261208` còn run thô của hai run pilot tuần 22; tổng quan tuần 23 khuyên giữ tới khi tập dượt demo xong.

`down --volumes` **không** xóa loại này. Những việc phải tránh là:

- xóa, đổi tên hoặc di chuyển ba thư mục trên;
- dựng stack hay chạy runner từ `wt-frozen-final-test-v1`: worktree đó giữ đúng code đã niêm phong;
- chạy nguyên trạng `driver.sh` của phân tích cuối: script ghi thẳng vào hai thư mục freeze và analysis (runbook mục 3).

---

# Phần C — Kiểm tra stack sống và các trang quản trị

## C1. Hai lệnh kiểm tra nhanh

```bash
curl --fail http://localhost:3003/ready     # course: sẵn sàng, đã nối được PostgreSQL
curl --fail http://localhost:3001/health    # identity: còn sống (gọi thẳng, không qua gateway)
```

Kết quả mẫu của `/ready` (đã chạy thật):

```json
{"success":true,"data":{"status":"ok","checks":{"postgres":"ok"},...},"error":null,
 "meta":{"trace_id":"83b1d0fa8d44a3846736fed3b67bb8b8",...}}
```

Để ý trường `meta.trace_id`: **mọi response đều trả kèm `trace_id`**. Bạn dán mã này vào Grafana là ra trace của chính request đó (mục D2).

`/health` chỉ hỏi "chương trình còn sống không". `/ready` hỏi thêm "đã sẵn sàng phục vụ chưa" (nối được database chưa).

## C2. Thử một luồng thật: đăng nhập rồi tạo khóa học

```bash
login=$(curl --fail --silent --show-error -H 'content-type: application/json' \
  -d '{"email":"instructor@example.test","password":"example-password"}' \
  http://localhost:3000/api/v1/auth/instructor/login)
token=$(printf '%s' "$login" | node -e 'let t="";process.stdin.on("data",c=>t+=c);process.stdin.on("end",()=>process.stdout.write(JSON.parse(t).data.access_token))')

curl --fail -H "Authorization: Bearer $token" -H 'content-type: application/json' \
  -d '{"name":"Khóa học thử"}' http://localhost:3000/api/v1/courses
curl --fail -H "Authorization: Bearer $token" http://localhost:3000/api/v1/courses
```

Kết quả: khóa học mới ở trạng thái `DRAFT`, có `instructor_id` là `22222222-2222-4222-8222-222222222222` (id cố định của tài khoản giảng viên mẫu).

Ba tài khoản mẫu (mật khẩu đều là `example-password`):

| Email | Vai trò | Cửa đăng nhập |
| --- | --- | --- |
| `admin@example.test` | admin | `POST /api/v1/auth/admin/login` |
| `instructor@example.test` | giảng viên | `POST /api/v1/auth/instructor/login` |
| `student@example.test` | học viên | `POST /api/v1/auth/student/login` |

Đăng nhập **sai cửa** (ví dụ học viên vào cửa giảng viên) sẽ bị từ chối với `401`.

## C3. Các trang quản trị nên mở thử

| Trang | Địa chỉ | Đăng nhập | Dùng để |
| --- | --- | --- | --- |
| **Grafana** | http://localhost:3008 | `admin` / `grafana-local-only` | Xem trace, metric, log (dùng nhiều nhất) |
| Mailpit | http://localhost:8025 | không cần | Xem email mà hệ thống "gửi" (W5) |
| RabbitMQ | http://localhost:15672 | `lms` / `lms-local-only` | Xem các queue, số message đang chờ |
| Prometheus | http://localhost:9090 | không cần | Gõ thẳng truy vấn metric |

**MinIO console (`9001`) không mở được, và đó là bình thường.** Compose vẫn mở cổng này, nhưng image MinIO đang dùng không còn giao diện web, chỉ còn API ở cổng `9000`.

---

# Phần D — Tạo traffic và đọc trace

## D1. Cách tạo traffic cho từng luồng

Cách dễ nhất là chạy **chính file regression của luồng đó** lên stack đang chạy. Mỗi file là một kịch bản người dùng hoàn chỉnh. Chuẩn bị một lần:

```bash
cd lms
pnpm --filter @aiops-lms/contracts build     # build bộ schema mà regression dùng để kiểm response
export REGRESSION_GATEWAY_URL=http://127.0.0.1:3000
export REGRESSION_MAILPIT_URL=http://127.0.0.1:8025
```

Rồi chạy từng luồng, ví dụ W1:

```bash
node --test test/regression/auth-register-login.regression.mjs
```

| Luồng | File regression | Cần chuẩn bị thêm |
| --- | --- | --- |
| W1 | `auth-register-login.regression.mjs` | không |
| W2 | `course-authoring.regression.mjs` | không |
| W3 | `enroll-and-learn.regression.mjs` | không |
| W4 | `media-upload.regression.mjs` | không |
| W5 | `notification-batch-email.regression.mjs` | không |
| W6 | `ai-lesson.regression.mjs` | **provider AI giả** (mục F6); thiếu thì test tự bỏ qua, không báo lỗi |
| W7 | `media-cleanup-scheduler.regression.mjs` | **khởi động lại `media` với thời gian giữ bằng 0** (mục F7) |

Các biến `export` chỉ có hiệu lực trong terminal đang mở; mở terminal mới thì đặt lại.

Đừng nhầm với `pnpm run test:regression`. Lệnh đó tự dựng một stack test riêng không có bộ quan sát, chạy cả 7 kịch bản rồi dọn đi, nên không để lại trace cho bạn xem.

Ngoài ra có thể tạo traffic bằng Postman/newman (`postman/README.md`), hoặc gõ `curl` tay như mục C2.

## D2. Tìm trace trong Grafana

Cách 1, theo `trace_id`: mọi response có `meta.trace_id`. Trong Grafana: menu trái **Explore** → chọn datasource **Tempo** → tab **TraceQL** → dán `trace_id` → **Run query**.

Cách 2, theo luồng: dùng truy vấn TraceQL "trace có đủ các service này". Mỗi luồng ở phần F có sẵn truy vấn, ví dụ W5:

```text
{ resource.service.name = "gateway" } && { resource.service.name = "notification" } && { resource.service.name = "notification-worker" } && { resource.service.name = "identity" }
```

Cách 3, theo tên span: `{ name = "POST /api/v1/auth/register" }`.

Bấm vào một trace để mở **biểu đồ thác nước** (waterfall): mỗi thanh ngang là một span, thanh càng dài thì càng tốn thời gian, thanh lùi vào trong là span con.

Từ một span, bấm biểu tượng **Logs for this span** để nhảy sang Loki và xem log của đúng span đó (Grafana đã cấu hình sẵn liên kết trace → log).

Dashboard có sẵn: **Dashboards → AIOps LMS — Service overview**, gồm 4 nhóm biểu đồ: RED theo service, RED theo route, dependency và hàng đợi (broker), trace lỗi và log lỗi gần đây.

**Lưu ý:** Tempo bị giới hạn 1536 MiB RAM. Nó từng bị tắt vì hết bộ nhớ khi phải trả hàng nghìn trace cùng lúc, ở cả hai mức giới hạn cũ (512 MiB và 1 GiB). Vì vậy đừng vừa chọn khoảng thời gian dài vừa đặt giới hạn số trace lớn.

## D3. Đọc một cây span: 6 mẹo

Các cây span trong phần F được in theo dạng:

```text
tên span  [runtime] LOẠI  thời gian
  span con  [runtime] LOẠI  thời gian
```

1. **Span gốc của gateway luôn tên `POST /api/v1/*path`** (hoặc `GET`/`PATCH`…). `*path` nghĩa là "mọi đường dẫn", vì gateway chỉ chuyển tiếp. Muốn biết đường dẫn thật, nhìn span `SERVER` của service bên dưới, ví dụ `POST /api/v1/courses/:course_id/lessons`.
2. **Tên span CLIENT có dạng `<dependency_identity> <operation_name>`**, ví dụ `course-postgres lesson.create` = "`course` gọi `course-postgres`, thao tác tạo bài học". Bảng tra tên ở [`10-naming-cheatsheet.md`](10-naming-cheatsheet.md).
3. **`:course_id`, `:studentId`… là chỗ trống của mẫu đường dẫn**, không phải ID thật. Đây là cách giữ label metric không chứa ID (sửa ngày 17/11/2026).
4. **Span PRODUCER (gửi command) nằm *dưới* span ghi database**, ví dụ dưới `course-postgres lesson.create`. Command được ghi vào outbox **trong lúc** ghi database, kèm `traceparent` (số hồ sơ của trace) lúc đó. Relay, tiến trình nhỏ chuyển command từ outbox sang RabbitMQ, gửi đi **sau**, có khi sau khi người dùng đã nhận response. Nhờ `traceparent` đã lưu, span gửi vẫn gắn vào đúng chỗ trong trace.
5. **Span CONSUMER (worker xử lý) có thể kéo dài sau khi span gốc đã kết thúc.** Gateway trả lời trong 12 ms, nhưng worker gửi email mất thêm 140 ms. Trên waterfall, thanh của worker thò ra ngoài thanh gốc. Điều này bình thường với luồng bất đồng bộ.
6. **Span lấy token (`…-identity-token`) và JWKS (`…-identity-jwks`) chỉ thỉnh thoảng xuất hiện**, khi cache hết hạn và service phải xin lại. Phần lớn request không có chúng. Vì token còn trong cache, khi `identity` chết các request khác vẫn chạy thêm một lúc rồi mới lỗi (case C6).

---

# Phần E — Bản đồ chung của 7 luồng

```text
                           ┌──────────────────────── Người dùng (student / instructor / admin)
                           │
                           ▼
                       [gateway] ──── kiểm token người dùng (JWKS của identity)
       ┌──────────┬────────┼───────────┬──────────────┬─────────────┐
       ▼          ▼        ▼           ▼              ▼             ▼
  [identity]  [course]  [media]  [notification]  [scheduler]      [ai]
     W1       W2 W3 W6    W4 W7         W5            W7             W6
       ▲          │ ⇒       │ ⇒          │ ⇒            ┆ (đọc DB)      │ ⇒
       │          │  [media-worker]   [notification-  [scheduler-   [ai-worker]
       │          │       ▲              worker]        worker]        │
       │          └───────┘ (usage)   → identity       → media         → course, media,
       │                              → SMTP                           → nhà cung cấp LLM
       ├── tải JWKS (khóa công khai để kiểm token): gateway và mọi service có API
       └── xin service token: gateway, course, media, notification-worker, scheduler-worker, ai-worker
```

| ID | Luồng | Runtime tham gia | Đồng bộ / bất đồng bộ | Hạ tầng chạm tới |
| --- | --- | --- | --- | --- |
| **W1** | Đăng ký, đăng nhập | gateway, identity | đồng bộ | `identity-postgres` |
| **W2** | Soạn khóa học | gateway, course, media-worker | đồng bộ + 1 command | `course-postgres`, `media-postgres`, RabbitMQ |
| **W3** | Ghi danh và học | gateway, course | đồng bộ | `course-postgres` |
| **W4** | Upload media | gateway, media, media-worker | đồng bộ + 1 command | MinIO, `media-postgres`, RabbitMQ |
| **W5** | Thông báo hàng loạt + email | gateway, notification, notification-worker, identity | đồng bộ + chuỗi 2 command | `notification-postgres`, SMTP, RabbitMQ |
| **W6** | AI soạn bài, sinh quiz | gateway, course, media, ai, ai-worker, media-worker | đồng bộ + command + gọi ngược về course | `ai-postgres`, LLM, MinIO, RabbitMQ |
| **W7** | Dọn media không dùng | scheduler, scheduler-worker, media | đọc DB định kỳ + đồng bộ | `scheduler-postgres`, `media-postgres`, MinIO |

Từ W1 tới W7, độ phức tạp tăng dần. W3 đơn giản nhất (chỉ một service). W5 và W6 dài nhất, là "đất diễn" của các case lỗi khó.

---

# Phần F — Đi qua từng luồng

Mỗi luồng gồm: câu chuyện người dùng → đường đi → chạy thử → trace thật → đọc trace → điểm dễ hỏng và case liên quan → **tự giải thích** (phần bạn tự làm, có đáp án tham khảo để đối chiếu sau).

Các mã C1–C7 là **case**: kịch bản lỗi được thiết kế để thử engine (chi tiết ở [`09-cases-and-workload.md`](09-cases-and-workload.md)). Bốn case **MVP** (C2, C3, C4, C6) là phần bắt buộc và đã chạy thật: chạy thử ở *pilot* tháng 11/2026, rồi chạy lấy kết quả ở *final test* tháng 12/2026. Ba case **Target** (C1, C5, C7) là phần làm thêm; quyết định ngày 09/12/2026 là không làm, nên mọi điều nói về chúng ở đây là dự kiến. "Trung vị" là giá trị đứng giữa khi xếp các số theo thứ tự ([`02`](02-basic-concepts.md) mục 8.1).

## F1. W1 — Đăng ký và đăng nhập

### Câu chuyện

Một sinh viên mở trang web, **đăng ký** tài khoản bằng email và mật khẩu, rồi **đăng nhập** để nhận "thẻ ra vào" (access token). Từ đó mọi thao tác khác đều trình thẻ này. Giảng viên và admin cũng đăng nhập như vậy nhưng qua cửa riêng.

### Đường đi

```text
Người dùng → [gateway] → [identity] → identity-postgres
                                       (đăng ký: tạo tài khoản + hồ sơ student trong MỘT transaction)
                                       (đăng nhập: tìm tài khoản theo email, kiểm mật khẩu, lưu refresh token)
```

Các thao tác chính trong kịch bản regression:

| Bước | Endpoint | Kết quả |
| --- | --- | --- |
| Đăng ký | `POST /api/v1/auth/register` | `201`; đăng ký trùng email → `409` |
| Đăng nhập học viên | `POST /api/v1/auth/student/login` | access token + refresh token |
| Xem tài khoản | `GET /api/v1/auth/me`, `GET /api/v1/students/me` | cùng một id |
| Đổi token | `POST /api/v1/auth/refresh` | token mới; dùng lại refresh token cũ → `401` (xoay vòng) |
| Sai mật khẩu / sai cửa / email lạ | `POST /api/v1/auth/<cửa>/login` | cả ba đều `401` cùng một mã lỗi |
| Admin tạo giảng viên | `POST /api/v1/auth/accounts` | học viên gọi → `403` |
| Không token / token rác / tự khai danh tính | bất kỳ | không token → `401`; có token học viên mà tự khai là admin → vẫn `403` |

Ba kiểu đăng nhập hỏng trả về giống hệt nhau là cố ý: người dò mật khẩu không biết được email nào có tài khoản.

"Tự khai danh tính" là kẻ gian tự thêm header `x-principal-id`, `x-principal-role` để giả làm người khác. Gateway **xóa** các header này rồi tự điền lại từ token thật, nên không giả được.

### Chạy thử

```bash
node --test test/regression/auth-register-login.regression.mjs
```

Truy vấn TraceQL: `{ name = "POST /api/v1/auth/register" }` hoặc `{ name =~ "POST /api/v1/auth/.*/login" }`.

### Trace thật (17/11/2026)

Đăng nhập giảng viên, 5 span:

```text
POST /api/v1/*path                         [gateway]  SERVER  38.1ms
  gateway-identity POST                    [gateway]  CLIENT  37.2ms
    POST /api/v1/auth/instructor/login     [identity] SERVER  36.2ms
      identity-postgres account.find-by-email  [identity] CLIENT 1.3ms
      identity-postgres refresh-token.save     [identity] CLIENT 1.7ms
```

Đăng ký, 4 span:

```text
POST /api/v1/*path                         [gateway]  SERVER  38.1ms
  gateway-identity POST                    [gateway]  CLIENT  37.3ms
    POST /api/v1/auth/register             [identity] SERVER  36.4ms
      identity-postgres account.create-student  [identity] CLIENT 2.9ms
```

### Đọc trace

- Gần hết thời gian (~36 ms) nằm trong `identity`, nhưng hai lần gọi database chỉ tốn ~3 ms. Phần còn lại là **băm/kiểm mật khẩu** bằng thuật toán `scrypt`, một phép tính cố ý chậm để chống dò mật khẩu. Nó không có span riêng, nên trên trace là "khoảng trống" bên trong span `identity`.
- Đăng ký chỉ có **một** span database (`account.create-student`) dù tạo hai bản ghi (tài khoản + hồ sơ): cả hai nằm trong một transaction.

### Điểm dễ hỏng và case liên quan

- `identity` ngừng phản hồi → đăng nhập lỗi **ngay**: gateway chờ hết 5 giây rồi trả `504` ở `gateway-identity`. Các request khác vẫn chạy tới khi service token của gateway hết hạn, rồi mới lỗi hàng loạt. Đây là **C6** (MVP).
- `identity` đổi khóa ký mà không giữ khóa cũ → sau khi cache JWKS 5 phút hết hạn, nhiều service trả `401` cùng lúc: **C7** (Target, không làm; đây là dự kiến theo thiết kế, chưa chạy).

### Tự giải thích (phần của bạn)

Trả lời bằng lời của mình, rồi mới mở đáp án:

1. Vì sao đăng ký chỉ có một span database dù tạo hai bản ghi?
   <details><summary>Đáp án tham khảo</summary>Tài khoản và hồ sơ student được tạo trong cùng một transaction, được bọc chung trong một lời gọi <code>observeDependency</code> tên <code>account.create-student</code>.</details>
2. Nếu `identity-postgres` chậm thêm 2 giây, span nào dài ra? Người dùng thấy gì?
   <details><summary>Đáp án tham khảo</summary>Span <code>identity-postgres account.find-by-email</code> (hoặc <code>account.create-student</code>) dài ra, kéo theo span SERVER của identity, span <code>gateway-identity</code> và span gốc. Đăng nhập có <b>hai</b> thao tác database nên chậm thêm khoảng 4 giây; đăng ký có một nên chậm thêm ít nhất 2 giây. Gateway chỉ chờ 5 giây, nên đăng nhập đã sát ngưỡng: chậm thêm chút nữa là người dùng nhận <code>504</code>.</details>
3. Sau khi đăng nhập, khi học viên xem khóa học (W3), `identity` có tham gia không?
   <details><summary>Đáp án tham khảo</summary>Thường không: gateway kiểm token bằng JWKS đã cache, không hỏi identity. Identity chỉ xuất hiện khi gateway cần tải lại JWKS hoặc xin service token mới.</details>

---

## F2. W2 — Giảng viên soạn khóa học

### Câu chuyện

Giảng viên tạo khóa học (trạng thái `DRAFT`), thêm bài học, sắp xếp thứ tự, sửa nội dung bài học (viết bằng markdown, có thể chèn ảnh), tạo quiz, rồi **xuất bản** (`PUBLISHED`) để học viên thấy. Giảng viên còn xem thống kê và **xuất danh sách khóa học ra file CSV**.

### Đường đi

```text
Giảng viên → [gateway] → [course] → course-postgres
                            │
                            └─(outbox)⇒ RabbitMQ ⇒ [media-worker] → media-postgres
                                 command media.markdown-usage.synchronize
                                 "bài học này đang dùng những ảnh nào"
```

Vì sao lại có `media-worker`? Nội dung bài học có thể chứa ảnh (ảnh nằm ở `media`). `media` cần biết **ảnh nào đang được dùng ở đâu** (gọi là *usage*), để sau này không xóa nhầm ảnh đang dùng (W7). Mỗi khi bài học/khóa học/quiz được tạo hoặc sửa, `course` gửi command "đồng bộ usage" cho `media-worker`.

| Bước | Endpoint | Ghi chú |
| --- | --- | --- |
| Tạo khóa học | `POST /api/v1/courses` | `DRAFT`; học viên gọi → `403` |
| Thêm bài học | `POST /api/v1/courses/:course_id/lessons` | trùng thứ tự → `409` |
| Sắp xếp, sửa bài học | `PUT …/lessons/reorder`, `PATCH …/lessons/:lesson_id` | |
| Quiz | `…/lessons/:lesson_id/quizzes` | quiz `DRAFT`, sửa cây câu hỏi |
| Xuất bản | `PATCH /api/v1/courses/:course_id` | `PUBLISHED` |
| Tìm kiếm, tổng hợp, xuất CSV | `GET /api/v1/courses?search=…`, `GET /api/v1/courses/summary`, `GET /api/v1/courses/export` | CSV đọc từng khối 500 dòng |
| Xóa | `DELETE /api/v1/courses/:course_id` | sau đó `GET` → `404` |

### Chạy thử

```bash
node --test test/regression/course-authoring.regression.mjs
```

Truy vấn TraceQL: `{ resource.service.name = "gateway" } && { resource.service.name = "course" } && { resource.service.name = "media-worker" }`.

### Trace thật (17/11/2026): thêm bài học, 12 span

```text
POST /api/v1/*path                                   [gateway]      SERVER   6.1ms
  gateway-course POST                                [gateway]      CLIENT   5.2ms
    POST /api/v1/courses/:course_id/lessons          [course]       SERVER   4.3ms
      course-postgres course.find-by-id              [course]       CLIENT   0.8ms
      course-postgres lesson.create                  [course]       CLIENT   2.4ms
        lms.commands publish media.markdown-usage.synchronize   [course] PRODUCER 0.5ms
          media-worker--synchronize-markdown-media-usage-v1 process  [media-worker] CONSUMER 7.2ms
            media-postgres job.ensure                [media-worker] CLIENT   2.3ms
            media-postgres usage.list-by-group       [media-worker] CLIENT   0.8ms
            media-postgres media.find-many           [media-worker] CLIENT   0.7ms
            media-postgres usage.next-position       [media-worker] CLIENT   0.5ms
            media-postgres job.update                [media-worker] CLIENT   0.7ms
```

### Đọc trace

- Phần đồng bộ (gateway → course → database) chỉ ~6 ms. Người dùng nhận `201` ngay.
- Command được gửi **từ trong** `lesson.create` (mẹo 4 ở D3): command được ghi vào outbox cùng lúc với bài học.
- `media-worker` làm việc sau, trong 7 ms: kiểm/ghi "job" đồng bộ (để không xử lý trùng), đọc danh sách usage hiện có, tìm các media được nhắc trong markdown, ghi usage mới.
- Đây là **chuỗi bất đồng bộ** đầu tiên mà RCA phải hiểu: lỗi ở `media-worker` **không** làm giảng viên thấy lỗi. Nó chỉ làm usage bị thiếu, và hậu quả lộ ra **rất muộn** ở W7.

### Điểm dễ hỏng và case liên quan

- Kết nối `course` → `course-postgres` chậm → mọi thao tác của `course` chậm theo, không có span lỗi: **C2** (MVP).
- Đồng bộ usage chỉ gắn những media đã `READY`. Ảnh còn `PENDING` (W4 chưa xong) bị bỏ qua: job đồng bộ ghi `PARTIAL_FAILED`, nhưng không có span lỗi nào. Hậu quả có thể có của việc này kể ở F7.

### Tự giải thích

1. Nếu `media-worker` dừng hẳn, giảng viên có thấy lỗi khi thêm bài học không? Lỗi lộ ra ở đâu?
   <details><summary>Đáp án tham khảo</summary>Không thấy lỗi: course vẫn trả 201 vì command chỉ được ghi vào outbox. Command nằm chờ trong queue <code>media-worker--synchronize-markdown-media-usage-v1</code> (backlog tăng, thấy trên metric hàng đợi). Hậu quả: usage không được cập nhật, có thể làm job dọn media (W7) coi ảnh là "không dùng".</details>
2. Vì sao span PRODUCER lại là con của `course-postgres lesson.create` chứ không phải con của span SERVER?
   <details><summary>Đáp án tham khảo</summary>Vì command được ghi vào outbox trong lúc thao tác database đó đang chạy, và <code>traceparent</code> lưu trong phong bì là của span database lúc ấy. Relay gửi sau và nối span PRODUCER vào đúng span đó.</details>

---

## F3. W3 — Học viên ghi danh và học

### Câu chuyện

Học viên tìm khóa học đã xuất bản, **ghi danh**, mở bài học, đánh dấu tiến độ, làm quiz (bắt đầu lượt làm, lưu đáp án, nộp bài) và nhận điểm ngay.

### Đường đi

```text
Học viên → [gateway] → [course] → course-postgres
```

Toàn bộ nằm trong **một service**. Đây là luồng đơn giản nhất, dùng làm "luồng đối chứng".

| Bước | Endpoint | Ghi chú |
| --- | --- | --- |
| Chưa ghi danh | `GET /api/v1/courses/:course_id/lessons` | bị chặn |
| Ghi danh | `POST /api/v1/student/courses/:course_id/enrollments` | `201`; ghi danh lại → `409` |
| Tiến độ | `…/student/lessons/:lesson_id/progress` | chỉ tăng, không giảm |
| Xem quiz | `GET /api/v1/student/quizzes/:quiz_id` | chỉ thấy khi quiz `PUBLISHED`; ẩn đáp án đúng |
| Làm bài | `POST …/quizzes/:quiz_id/attempts` → `PUT …/attempts/:attempt_id/answers` → `POST …/attempts/:attempt_id/submit` | chấm điểm ngay trong `course` |

### Chạy thử

```bash
node --test test/regression/enroll-and-learn.regression.mjs
```

Truy vấn TraceQL: `{ name = "POST /api/v1/student/courses/:course_id/enrollments" }`.

### Trace thật (17/11/2026): ghi danh, 5 span

```text
POST /api/v1/*path                                       [gateway] SERVER 4.7ms
  gateway-course POST                                    [gateway] CLIENT 3.7ms
    POST /api/v1/student/courses/:course_id/enrollments  [course]  SERVER 2.8ms
      course-postgres course.find-by-id                  [course]  CLIENT 0.8ms
      course-postgres enrollment.create                  [course]  CLIENT 1.1ms
```

### Đọc trace

Ngắn, thẳng, chỉ hai service. Nếu luồng này chậm, nghi phạm gần như chắc chắn là `course` hoặc `course-postgres`. Nhưng hãy cẩn thận: W2, W3 và một phần W6 **dùng chung** `course-postgres`, nên một nguyên nhân làm **cả ba** luồng chậm cùng lúc.

### Điểm dễ hỏng và case liên quan

- **C2** (MVP): chèn trễ 200 ms trên kết nối `course` → `course-postgres`. Mọi span `course-postgres …` dài ra đồng loạt, không có span lỗi. Đây là **case đối chứng dễ**: từ khi thiết kế đã kỳ vọng cả RCA engine lẫn baseline truy vết thủ công đều tìm ra. Final test đúng như vậy: engine và cả 7 baseline đều đúng 4/4 run C2.

### Tự giải thích

1. Vì sao C2 được gọi là "case đối chứng dễ"?
   <details><summary>Đáp án tham khảo</summary>Vì nguyên nhân nằm ngay trên đường đi của request: mở trace là thấy span <code>course-postgres …</code> dài bất thường. Người truy vết thủ công cũng tìm ra nhanh. Case này giúp chứng minh phép so sánh không bị dựng lên để AI luôn thắng.</details>
2. Khi `course-postgres` chậm, metric nào tăng? Nhãn `operation_name` có ích gì?
   <details><summary>Đáp án tham khảo</summary><code>lms_dependency_duration_seconds</code> với <code>dependency_identity="course-postgres"</code> tăng; tăng <b>đồng loạt theo mọi</b> <code>operation_name</code> (find-by-id, enrollment.create, …), là dấu hiệu "database chậm" chứ không phải một truy vấn cụ thể chậm.</details>

---

## F4. W4 — Upload media

### Câu chuyện

Người dùng tải một ảnh lên (ví dụ ảnh bìa khóa học, ảnh trong bài học, avatar). Hệ thống lưu file, kiểm tra, tạo ảnh thu nhỏ (thumbnail), và cho phép đọc lại nội dung.

### Đường đi: upload qua 3 bước, file **không đi qua** `media`

```text
1) Xin phép:     Người dùng → [gateway] → [media] → ký "phiếu tải lên" có hạn 15 phút (tính tại chỗ, không gọi MinIO)
                                             → media-postgres (tạo bản ghi PENDING)
2) Tải file:     Người dùng ───────POST biểu mẫu kèm phiếu, gửi thẳng───────→ MinIO   (KHÔNG có trace)
3) Xác nhận:     Người dùng → [gateway] → [media] → MinIO (kiểm, băm, nhận dạng, chép sang chỗ chính)
                                             → media-postgres (READY)
                                             → MinIO (xóa bản tạm)
                                             └─(outbox)⇒ [media-worker] → MinIO (đọc ảnh gốc, ghi thumbnail)
                                                                         → media-postgres
```

Vì sao file không đi qua `media`? File có thể lớn; đẩy thẳng vào kho (MinIO) đỡ tải cho service. `media` chỉ "cấp phiếu" và "nghiệm thu". Kỹ thuật này gọi là *presigned POST*: `media` ký sẵn một biểu mẫu, MinIO kiểm chữ ký rồi nhận file mà không cần hỏi lại `media`.

**Hệ quả cho RCA:** bước 2 (tải file vào MinIO) **không có span nào**, vì MinIO không gắn OpenTelemetry. Nếu bước này chậm, trace không cho thấy.

| Bước | Endpoint | Ghi chú |
| --- | --- | --- |
| Xin phép upload | `POST /api/v1/media/upload-intents` | trả URL của MinIO và các trường của biểu mẫu đã ký |
| Tải file | `POST <URL của MinIO>` | gửi thẳng, không qua gateway |
| Xác nhận | `POST /api/v1/media/:media_id/upload-complete` | `media` tự nhận dạng loại file (MIME) |
| Đọc nội dung | `GET /api/v1/media/:media_id/content` | công khai, đọc được từng đoạn (Range) |
| Avatar | đặt avatar cho từng vai trò | `/api/v1/auth/me` trả `avatar_url` |

Đọc nội dung không cần token: thứ bảo vệ file là id khó đoán. Response có `Cache-Control: public, max-age=300`, tức trình duyệt được giữ bản sao 5 phút.

### Chạy thử

```bash
node --test test/regression/media-upload.regression.mjs
```

Truy vấn TraceQL: `{ resource.service.name = "gateway" } && { resource.service.name = "media" } && { resource.service.name = "media-worker" }`.

### Trace thật (17/11/2026)

Bước 1, xin phép upload, 9 span:

```text
POST /api/v1/*path                                  [gateway]  SERVER 89.9ms
  gateway-identity-token POST /internal/v1/auth/service-token  [gateway] CLIENT 34.0ms
    POST /internal/v1/auth/service-token            [identity] SERVER 32.5ms
      identity-postgres service-client.find         [identity] CLIENT  0.8ms
  gateway-media POST                                [gateway]  CLIENT 54.5ms
    POST /api/v1/media/upload-intents               [media]    SERVER 52.4ms
      media-identity-jwks GET jwks                  [media]    CLIENT 12.9ms
      media-minio presign-upload                    [media]    CLIENT  0.5ms
      media-postgres media.create                   [media]    CLIENT 29.0ms
```

Bước 3, xác nhận upload, 23 span:

```text
POST /api/v1/*path                                       [gateway]      SERVER 16.7ms
  gateway-media POST                                     [gateway]      CLIENT 15.3ms
    POST /api/v1/media/:media_id/upload-complete         [media]        SERVER 14.1ms
      media-postgres media.find-by-id                    [media]        CLIENT  0.7ms
      media-minio stat-object                            [media]        CLIENT  0.8ms
      media-minio hash-object                            [media]        CLIENT  0.9ms
      media-minio get-object                             [media]        CLIENT  1.4ms
      media-minio copy-object                            [media]        CLIENT  2.7ms
      media-postgres media.update                        [media]        CLIENT  0.8ms
      media-postgres job.ensure                          [media]        CLIENT  2.5ms
      media-minio remove-object                          [media]        CLIENT  1.5ms
      lms.commands publish media.thumbnail.generate      [media]        PRODUCER 0.9ms
        media-worker--generate-media-thumbnail-v1 process  [media-worker] CONSUMER 16.7ms
          media-postgres media.find-by-id                [media-worker] CLIENT  0.9ms
          media-postgres media.update                    [media-worker] CLIENT  1.2ms
          media-minio get-object                         [media-worker] CLIENT  2.0ms
          media-postgres media.find-thumbnail            [media-worker] CLIENT  0.8ms
          media-minio put-object                         [media-worker] CLIENT  2.3ms
          media-postgres media.create                    [media-worker] CLIENT  1.3ms
          media-postgres usage.create                    [media-worker] CLIENT  1.7ms
          media-postgres media.update                    [media-worker] CLIENT  0.7ms
          media-postgres job.ensure                      [media-worker] CLIENT  1.6ms
          media-postgres job.update                      [media-worker] CLIENT  0.8ms
```

### Đọc trace

- Trace bước 1 có thêm hai span "thỉnh thoảng mới có" (mẹo 6 ở D3): gateway xin **service token** mới (`gateway-identity-token`, 34 ms) và `media` tải **JWKS** (`media-identity-jwks`, 13 ms). Đây là lần gọi đầu sau khi stack khởi động, cache còn trống.
- Span `media-minio presign-upload` chỉ 0,5 ms vì `media` tự tính chữ ký, không gửi gì sang MinIO. Khi MinIO chậm, span này không dài ra.
- Bước 3 mới thật sự làm việc với MinIO: kiểm file có thật (`stat-object`), tính mã băm (`hash-object`), đọc vài byte đầu để nhận dạng loại file (`get-object`), chép từ chỗ tạm sang chỗ chính (`copy-object`), xóa bản tạm (`remove-object`).
- Thumbnail được tạo **sau**, trong `media-worker`: đọc ảnh gốc, ghi ảnh thu nhỏ (`put-object`), tạo bản ghi media cho thumbnail và usage nối thumbnail với ảnh gốc.

### Điểm dễ hỏng và case liên quan

- **C4** (MVP): MinIO trả lời chậm thêm 300 ms cho cả `media` và `media-worker`, kéo dài 600 giây. Upload chậm đi nhưng không hỏng: không có span lỗi. Dấu hiệu hiện ở hai nơi. Trên đường request, span `media-minio …` dài ra và `gateway → media` chậm theo. Ngoài đường request, `media-worker` tạo thumbnail chậm. Pilot tháng 11/2026 đo span `media → MinIO` từ trung vị 1,2 ms lên 302 ms.
- **C1** (Target, không làm): giả thuyết là một đợt thông báo khổng lồ ở W5 giành tài nguyên dùng chung, khiến `upload-complete` của W4 chậm dù `media` không có lỗi gì. Chưa chạy để kiểm.

### Tự giải thích

1. Vì sao trace của W4 không cho biết việc tải file lên MinIO mất bao lâu?
   <details><summary>Đáp án tham khảo</summary>Vì người dùng gửi file thẳng vào MinIO bằng biểu mẫu đã ký, không qua service nào có OpenTelemetry; MinIO không phát span. Chỉ bước xin phép và bước xác nhận có trace.</details>
2. Ở C4, giảng viên có thấy lỗi không? Bạn sẽ tìm dấu hiệu ở đâu?
   <details><summary>Đáp án tham khảo</summary>Không thấy lỗi, chỉ thấy bước xác nhận upload lâu hơn. Mở trace <code>upload-complete</code>: mọi span <code>media-minio …</code> dài thêm khoảng 300 ms, còn <code>media-postgres …</code> vẫn nhanh. Nhìn tiếp xuống <code>media-worker</code>: span đọc và ghi MinIO cũng dài. Hai runtime khác nhau cùng chậm ở một phụ thuộc chung là MinIO.</details>

---

## F5. W5 — Thông báo hàng loạt và email

### Câu chuyện

Admin gửi một thông báo cho **toàn bộ học viên** (một "đợt gửi", batch). Hệ thống lấy danh sách học viên, tạo từng mục gửi, gửi email cho từng người, ghi thông báo vào hộp thư trong ứng dụng (inbox), và cập nhật trạng thái đợt gửi. Ngoài ra có thông báo đơn lẻ cho một người.

### Đường đi: chuỗi bất đồng bộ dài nhất

```text
Admin → [gateway] → [notification] → notification-postgres (tạo đợt gửi)
                         └─(outbox)⇒ ① snapshot  ⇒ [notification-worker]
                                         → [identity] GET /internal/v1/students (lấy danh sách học viên)
                                         → notification-postgres (tạo các mục gửi)
                                         └─⇒ ② dispatch ⇒ [notification-worker]
                                                  → SMTP (Mailpit) gửi từng email
                                                  → notification-postgres (ghi inbox, đánh dấu thành công)
```

Hai command nối tiếp: **snapshot** ("chụp" danh sách người nhận tại thời điểm gửi) rồi **dispatch** ("phát" email). Mỗi command có queue riêng của `notification-worker`. Nếu thông báo có ảnh, `notification` còn gửi các command `media.notification-usage.*` cho `media-worker` để đăng ký usage của ảnh (riêng bước "hoàn tất" do `notification-worker` gửi).

| Bước | Endpoint | Ghi chú |
| --- | --- | --- |
| Thông báo đơn | `POST /api/v1/notifications` | vào inbox `UNREAD`, email tới Mailpit |
| Đợt gửi | `POST /api/v1/notification-batches` | học viên gọi → `403` |
| Inbox | đánh dấu đã đọc, đọc tất cả | |

### Chạy thử

```bash
node --test test/regression/notification-batch-email.regression.mjs
```

Sau đó mở Mailpit (http://localhost:8025) để thấy các email "đã gửi".

Truy vấn TraceQL: `{ resource.service.name = "gateway" } && { resource.service.name = "notification" } && { resource.service.name = "notification-worker" } && { resource.service.name = "identity" }`.

### Trace thật (17/11/2026): một đợt gửi 10 học viên, 53 span (rút gọn)

```text
POST /api/v1/*path                                           [gateway]             SERVER   12.4ms
  gateway-notification POST                                  [gateway]             CLIENT   11.4ms
    POST /api/v1/notification-batches                        [notification]        SERVER   10.4ms
      notification-postgres batch.create                     [notification]        CLIENT    6.2ms
      lms.commands publish notification.batch.snapshot       [notification]        PRODUCER  1.0ms
        notification-worker--snapshot-notification-batch-v1 process  [notification-worker] CONSUMER 45.9ms
          notification-postgres batch.find-by-id             [notification-worker] CLIENT    2.7ms
          notification-postgres batch.transition             [notification-worker] CLIENT    6.7ms
          notification-worker-identity GET /internal/v1/students     [notification-worker] CLIENT 6.2ms
            GET /internal/v1/students                        [identity]            SERVER    4.7ms
              identity-postgres student.list                 [identity]            CLIENT    3.2ms
          notification-postgres item.insert-many             [notification-worker] CLIENT   12.4ms
          notification-postgres item.count                   [notification-worker] CLIENT    6.4ms
          notification-postgres batch.transition             [notification-worker] CLIENT    1.7ms
          lms.commands publish notification.batch.dispatch   [notification-worker] PRODUCER 47.4ms
            notification-worker--dispatch-notification-batch-v1 process [notification-worker] CONSUMER 143.5ms
              notification-postgres batch.find-by-id / batch.transition / item.claim
              notification-smtp smtp.send     × 10 lần, mỗi lần ~50ms
              notification-postgres notification.create-for-batch + item.mark-success × 10
              notification-postgres item.count-by-status / batch.update / batch.transition
```

### Đọc trace

- Admin nhận trả lời sau **12 ms**, nhưng công việc thật kéo dài thêm **~190 ms** trong worker (snapshot 46 ms + dispatch 144 ms). Với 10 người thì nhẹ; một đợt tối đa được 100.000 người thì kéo dài rất lâu.
- `identity` xuất hiện **giữa chừng**, được gọi bởi worker chứ không phải bởi admin. Nếu `identity` chậm, đợt gửi bị ảnh hưởng dù admin không hề gọi `identity`.
- Mỗi email là một span `notification-smtp smtp.send` (~50 ms). Đây là chỗ tốn thời gian nhất. 10 email mà cả bước dispatch chỉ mất 144 ms, vì worker gửi 5 email một lúc (`NOTIFICATION_DISPATCH_CONCURRENCY=5`): hai lượt × 50 ms ≈ 100 ms, phần còn lại là ghi database.
- Hai lượt PRODUCER → CONSUMER nối tiếp nhau trong **cùng một trace**: "số hồ sơ" `traceparent` đã đi qua RabbitMQ hai lần mà không đứt.

Thông báo đơn lẻ (19 span) còn cho thấy worker **xin service token** (`notification-worker-identity-token`) và gọi `GET /internal/v1/students/:studentId`, mẫu đường dẫn có tham số, đúng với bản sửa `operation_name`.

### Điểm dễ hỏng và case liên quan

- **C5** (Target, không làm): `identity-postgres` chậm đúng lúc worker lấy danh sách học viên. Nguyên nhân ở `identity`, triệu chứng ở `notification`. Trong trace trên, đó là span `notification-worker-identity GET /internal/v1/students` và `identity-postgres student.list` dài ra. Việc chèn trễ chưa từng chạy.
- **C1** (Target, không làm): đợt gửi rất lớn làm dồn hàng trong RabbitMQ và giành tài nguyên dùng chung, có thể ảnh hưởng tới W4. Đây cũng là giả thuyết chưa kiểm.
- `notification-worker` cũng cần service token. Theo code, khi `identity` chết (C6), worker lỗi vào thời điểm token **của chính nó** hết hạn, không cùng lúc với gateway. Hai run C6 của pilot chưa thấy worker này lỗi trong 300 giây gây lỗi.

### Tự giải thích

1. Vì sao admin nhận "OK" rất nhanh dù việc gửi email chưa xong?
   <details><summary>Đáp án tham khảo</summary>Vì <code>notification</code> chỉ ghi đợt gửi và ghi command vào outbox rồi trả lời; việc lấy danh sách và gửi email do <code>notification-worker</code> làm sau qua hai command snapshot và dispatch.</details>
2. Theo code, nếu `identity-postgres` chậm đúng lúc worker lấy danh sách học viên thì đợt gửi ra sao? Người truy vết dễ đi nhầm hướng nào?
   <details><summary>Đáp án tham khảo</summary>Worker lấy danh sách theo trang 100 người và chờ mỗi trang tối đa 3 giây. Chậm dưới 3 giây thì đợt gửi vẫn đủ người, chỉ lâu hơn. Quá 3 giây thì lời gọi lỗi, command được thử lại tới 5 lần, rồi cả đợt thành <code>FAILED</code>. Người truy vết dễ nghi <code>notification-worker</code> hoặc SMTP, vì triệu chứng nằm ở đợt gửi. (Danh mục case dự kiến kết cục là <code>PARTIAL_FAILED</code>, thiếu người nhận; theo code, trạng thái đó chỉ xuất hiện khi một phần <b>email</b> gửi lỗi. C5 chưa chạy nên chưa kiểm được.)</details>
3. Đếm xem W5 chạm tới bao nhiêu runtime và bao nhiêu loại hạ tầng.
   <details><summary>Đáp án tham khảo</summary>4 runtime (gateway, notification, notification-worker, identity), cộng media-worker nếu thông báo có ảnh; hạ tầng: notification-postgres, identity-postgres, RabbitMQ, SMTP (Mailpit).</details>

---

## F6. W6 — AI soạn bài và sinh quiz

### Câu chuyện

Admin cấu hình **nhà cung cấp AI** (địa chỉ, khóa API, model) và gán cho từng loại việc. Giảng viên đính kèm tài liệu (ví dụ file TXT) vào bài học và yêu cầu **trích văn bản** từ tài liệu. Sau đó giảng viên yêu cầu AI **soạn nội dung bài học** hoặc **sinh quiz**. AI làm việc ở nền, và kết quả được ghi ngược vào bài học.

### Đường đi: có "vòng" course → ai → course

```text
Giảng viên → [gateway] → [course] → [media]  (tài liệu nào đang gắn với bài học)
                            └──→ [ai] → ai-postgres (tạo job)
                                   └─(outbox)⇒ ai.job.run ⇒ [ai-worker]
                                                  → [course]  lấy ngữ cảnh bài học (ai-context)
                                                  → nhà cung cấp LLM  (POST chat/completions)
                                                  → [course]  ghi kết quả (ai-content / ai-quizzes)
                                                        └─(outbox)⇒ [media-worker] (đồng bộ usage)

Trích văn bản, hai đường vào cùng một queue:
  a) ngay lúc upload:  [media] (upload-complete, nếu upload bật extract_text) ⇒ ai.document.extract ⇒ [ai-worker]
  b) yêu cầu sau:      [course] POST …/ai-documents/sync → [ai]               ⇒ ai.document.extract ⇒ [ai-worker]
  rồi [ai-worker] → [media] (đọc nội dung file) → trích → ai-postgres
```

`course` gọi `ai`, rồi `ai-worker` lại gọi **ngược** về `course`. Vòng này được chấp nhận vì một chiều là bất đồng bộ (`course` chỉ tạo job, không đứng chờ). Nhưng nó làm việc truy vết khó hơn: lỗi ở `ai-worker → course` có thể do `course`, cũng có thể do `ai-worker` giữ việc quá lâu.

Hai cấu hình thời gian quan trọng: `AI_COMPLETION_TIMEOUT_MS` (chờ LLM tối đa bao lâu, mặc định 240 giây) và `AI_WORKER_LEASE_MS` (worker "giữ chỗ" một job tối đa bao lâu, mặc định 600 giây). Lease phải lớn hơn timeout của LLM; nếu không, job bị giao cho lượt khác khi lượt đầu còn đang chờ LLM. Chi tiết ở [`04-testbed-architecture.md`](04-testbed-architecture.md) mục 8.5.

### Chạy thử: cần provider AI giả

Testbed không gọi AI thật khi thử. Dựng một **provider giả** (giả lập API kiểu OpenAI) trong cùng mạng Docker:

```bash
# Từ thư mục gốc repo
docker run -d --name aiops-lms-ai-provider --network aiops-lms_lms-network \
  -p 127.0.0.1:18081:8080 \
  -v "$PWD/lms/test/regression/support/fake-ai-provider.mjs:/app/provider.mjs:ro" \
  node:22.13.1-alpine node /app/provider.mjs

cd lms
REGRESSION_AI_PROVIDER_URL=http://aiops-lms-ai-provider:8080/v1 \
REGRESSION_AI_PROVIDER_STATS_URL=http://127.0.0.1:18081/__seen \
node --test test/regression/ai-lesson.regression.mjs
```

`aiops-lms_lms-network` là tên mạng Docker của stack (tiền tố là `COMPOSE_PROJECT_NAME`). Xong thì xóa provider: `docker rm -f aiops-lms-ai-provider`.

**Đọc kỹ dòng kết quả.** Thiếu biến `REGRESSION_AI_PROVIDER_URL` thì test tự **bỏ qua** (`skipped`) chứ không báo lỗi. Nhìn lướt tưởng đã qua, nhưng không có trace W6 nào được tạo.

Nếu đang chạy lớp gây lỗi (phần J), **không** dựng provider giả này (trùng cổng `18081`); dùng `llm-stub` có sẵn theo mục J1.

Truy vấn TraceQL: `{ resource.service.name = "gateway" } && { resource.service.name = "course" } && { resource.service.name = "ai" } && { resource.service.name = "ai-worker" }`.

### Trace thật (17/11/2026): tạo job sinh quiz, 37 span (rút gọn phần media-worker)

```text
POST /api/v1/*path                                                [gateway]   SERVER 26.2ms
  gateway-course POST                                             [gateway]   CLIENT 24.7ms
    POST /api/v1/courses/:course_id/lessons/:lesson_id/ai-jobs    [course]    SERVER 23.1ms
      course-postgres course.find-by-id / lesson.find-in-course   [course]    CLIENT
      course-media GET /internal/v1/media/usages/by-owner         [course]    CLIENT  6.5ms
        GET /internal/v1/media/usages/by-owner                    [media]     SERVER  4.5ms
      course-ai POST /internal/v1/ai/jobs                         [course]    CLIENT 11.3ms
        POST /internal/v1/ai/jobs                                 [ai]        SERVER  9.3ms
          ai-postgres document.get-texts / job.create             [ai]        CLIENT
          lms.commands publish ai.job.run                         [ai]        PRODUCER 0.8ms
            ai-worker--run-ai-job-v1 process                      [ai-worker] CONSUMER 45.4ms
              ai-postgres job.claim                               [ai-worker] CLIENT  2.1ms
              ai-worker-course GET /internal/v1/courses/:courseId/lessons/:lessonId/ai-context  [ai-worker] CLIENT 2.7ms
                GET /internal/v1/courses/:course_id/lessons/:lesson_id/ai-context            [course]    SERVER 1.8ms
              ai-postgres document.get-texts / job.begin-step / binding.find-target           [ai-worker] CLIENT
              ai-llm-provider POST chat/completions               [ai-worker] CLIENT  2.2ms
              ai-postgres invocation.record                       [ai-worker] CLIENT  1.3ms
              ai-worker-course POST /internal/v1/courses/:courseId/lessons/:lessonId/ai-quizzes [ai-worker] CLIENT 29.0ms
                POST /internal/v1/courses/:course_id/lessons/:lesson_id/ai-quizzes           [course]    SERVER 27.4ms
                  course-postgres quiz.create                     [course]    CLIENT 22.4ms
                    lms.commands publish media.markdown-usage.synchronize   [course] PRODUCER
                      media-worker--synchronize-markdown-media-usage-v1 process  [media-worker] CONSUMER 7.5ms
              ai-postgres job.complete                            [ai-worker] CLIENT  1.8ms
```

### Đọc trace

- Một trace chạm **6 runtime**: gateway, course, media, ai, ai-worker, media-worker.
- `course` xuất hiện **hai lần ở hai vai**: đầu trace là bên nhận yêu cầu của giảng viên, cuối trace là bên được `ai-worker` gọi ngược để lấy ngữ cảnh và ghi quiz.
- Lời gọi LLM ở đây chỉ 2 ms vì là provider giả. Với AI thật, đây là span dài nhất (vài giây tới vài chục giây). Ở **C3**, chính span này bị làm chậm.
- Hai cách viết tham số trong cùng một trace: `:courseId` ở span CLIENT (mẫu do caller khai) và `:course_id` ở span SERVER (mẫu route của service nhận). Cả hai đều là mẫu, không có ID thật.

Trace trích văn bản tài liệu (34 span) còn cho thấy `course` xin service token **hai lần** trong cùng một request, và `ai-worker` đọc nội dung file qua `GET /internal/v1/media/:mediaId/content` → MinIO.

### Điểm dễ hỏng và case liên quan

- **C3** (MVP): provider LLM trả chậm. Cấu hình đã chốt là mỗi lời gọi chậm thêm 30–35 giây (30 giây cố định cộng 0–5 giây ngẫu nhiên), kéo dài 900 giây.
  - *Chuyện gì xảy ra:* 30 giây vẫn dưới timeout 240 giây, nên job **vẫn hoàn tất**, chỉ là rất lâu. Ở pilot, span xử lý job của `ai-worker` tăng từ 53 ms lên trung vị 33,3 giây, và job dồn lại ở `ai-worker`.
  - *Ai thấy gì:* giảng viên thấy job đứng `RUNNING`. `gateway`, `course` và `ai` không có triệu chứng; chỉ 0,08% request lỗi trong run đó.
  - *Nguyên nhân gốc ghi trong đáp án:* `root_cause_service=ai`, thành phần `ai-llm-provider`. `ai` là service sở hữu kết nối tới provider, dù tiến trình thật sự gọi là `ai-worker`.
  - *Khi nào thành lỗi thật:* provider trả lỗi 100% thì job `FAILED` với `AI_PROVIDER_ERROR` (đã thử 17/11/2026). Trễ vượt 240 giây thì lời gọi hết giờ; cấu hình thí nghiệm không dùng mức này.

### Tự giải thích

1. Ở C3, giảng viên thấy gì và thấy khi nào? Vì sao lúc bấm "tạo job" không thấy gì lạ?
   <details><summary>Đáp án tham khảo</summary>Lúc bấm, course trả lời ngay, vì job chỉ được ghi lại và giao cho ai-worker qua RabbitMQ. Sau đó, khi xem trạng thái, giảng viên thấy job <code>RUNNING</code> hơn 30 giây rồi mới <code>COMPLETED</code>. Chỉ khi provider trả lỗi thì job mới <code>FAILED</code>, ví dụ với mã <code>AI_PROVIDER_ERROR</code>.</details>
2. Vì sao vòng `course → ai ⇒ ai-worker → course` làm truy vết thủ công khó hơn?
   <details><summary>Đáp án tham khảo</summary>Vì <code>course</code> đóng hai vai trong cùng một trace: bên nhận yêu cầu ở đầu, bên bị gọi ngược ở cuối. Thấy cạnh <code>ai-worker → course</code> có vấn đề thì chưa biết course chậm thật hay ai-worker tới muộn vì LLM chậm. Thêm nữa, việc xảy ra sau khi giảng viên đã nhận trả lời, nên nhìn response thì không thấy gì.</details>

---

## F7. W7 — Dọn media không còn dùng

### Câu chuyện

Theo thời gian, kho media tích tụ file không ai dùng (ảnh đã gỡ khỏi bài học, upload dở dang). Admin tạo một **job định kỳ** `MEDIA_UNUSED_CLEANUP`. Đến giờ (hoặc khi admin bấm chạy tay), hệ thống tìm media không còn usage và quá thời gian giữ, rồi xóa khỏi MinIO và database.

### Đường đi: không bắt đầu từ người dùng

```text
Admin → [gateway] → [scheduler] → scheduler-postgres   (tạo job, tạo "lần chạy")

[scheduler-worker]  hỏi scheduler-postgres mỗi 1 giây: "có lần chạy nào đến hạn không?"
        └→ [media] POST /internal/v1/media/cleanup   (service token, scope media:cleanup)
                 → media-postgres: tìm media PENDING quá hạn, media READY không có usage
                 → khóa từng media, xóa usage, cập nhật trạng thái
                 → MinIO: xóa file gốc và thumbnail
```

Điểm khác các luồng trước: **không dùng RabbitMQ**. `scheduler-worker` tự **hỏi database định kỳ** (mỗi 1 giây theo `SCHEDULER_WORKER_POLL_MS=1000`). Vì vậy trace dọn dẹp **không nối** với trace của request admin bấm "chạy". Nó là một trace riêng, bắt đầu từ `scheduler-worker`.

Hai mốc thời gian bảo vệ dữ liệu khỏi bị dọn nhầm:

- Media `PENDING` (upload dở) chỉ bị dọn khi đã quá hạn upload 15 phút cộng thêm 15 phút ân hạn.
- Media `READY` không có usage chỉ bị dọn khi quá **thời gian giữ** (`retention_hours`, mặc định 168 giờ). Thời gian giữ tối thiểu là **1 giờ** (`MEDIA_CLEANUP_MIN_RETENTION_HOURS=1`), nên trên stack bình thường không thể yêu cầu "dọn ngay".

### Chạy thử: phải hạ thời gian giữ tối thiểu xuống 0

Kịch bản regression tạo job với `retention_hours: 0` để dọn ngay. Trên stack bình thường yêu cầu này bị `media` từ chối, lần chạy job kết thúc `FAILED` (đã thử ngày 17/11/2026: 2 bước kiểm tra fail). Khởi động lại riêng `media` với biến ghi đè:

```bash
# Từ thư mục gốc repo
MEDIA_CLEANUP_MIN_RETENTION_HOURS=0 docker compose --env-file docker-compose/.env \
  -f docker-compose/compose.full.yaml up -d --wait media

cd lms
node --test test/regression/media-cleanup-scheduler.regression.mjs
```

Biến môi trường gõ trên dòng lệnh **được ưu tiên hơn** giá trị trong `.env`. **Xong W7 nhớ trả lại như cũ:** chạy lại lệnh `up -d --wait media` không có biến đó. Quên bước này thì một job dọn đặt thời gian giữ 0 giờ sẽ xóa ngay mọi media chưa gắn vào đâu.

Truy vấn TraceQL: `{ resource.service.name = "scheduler-worker" && name =~ "scheduler-worker-media.*" }`.

### Trace thật (17/11/2026): một lần dọn 4 media, 41 span (rút gọn)

```text
scheduler-worker-media POST /internal/v1/media/cleanup   [scheduler-worker] CLIENT 51.8ms   ← span GỐC
  POST /internal/v1/media/cleanup                        [media]            SERVER 49.5ms
    media-postgres media.list-stale-pending              [media]            CLIENT  5.7ms
    media-postgres media.list-unused-ready               [media]            CLIENT  2.6ms
    ── lặp lại cho mỗi media (4 lần) ──
    media-postgres media.lock-for-cleanup / usage.count-by-media / media.find-thumbnail
    media-postgres media.update / usage.list-by-owners / usage.delete-by-ids / media.update
    media-minio remove-object      (file gốc)
    media-minio remove-object      (thumbnail)
    ── hết vòng lặp ──
    media-postgres media.list-orphan-thumbnails          [media]            CLIENT  1.5ms
```

### Đọc trace

- **Span gốc là span CLIENT của `scheduler-worker`**, không có span "lần chạy job" bao ngoài. Đây là khoảng trống đã biết: `scheduler-worker` chưa có span gốc cho mỗi lần chạy, nên khó biết một lần chạy gồm những gì.
- Trước khi xóa, `media` **khóa** từng media và **đếm lại usage** (`usage.count-by-media`) để không xóa nhầm media vừa được gắn vào bài học.
- Ngoài trace dọn dẹp, `scheduler-worker` còn tạo **rất nhiều trace ngắn** cho mỗi lần hỏi database (mỗi giây). Đó là **trace nhiễu**, RCA engine phải lọc bỏ.

### Điểm dễ hỏng và case liên quan

W7 không phải nơi gây lỗi của case MVP nào, nhưng nó có thể là nơi **hậu quả của một lỗi khác** lộ ra. Đọc code sẽ thấy một chuỗi như sau:

1. Kết nối `media` ↔ MinIO hỏng đúng lúc xác nhận upload (W4), nên ảnh kẹt ở `PENDING`.
2. Đồng bộ usage (W2) bỏ qua ảnh chưa `READY`, không báo lỗi nào.
3. Quá 30 phút, job dọn coi ảnh là upload bỏ dở: chuyển `FAILED` với lý do `UPLOAD_ABANDONED` và xóa file trong MinIO.
4. Bài học mất ảnh. Người truy vết thấy job dọn xóa ảnh và dễ kết luận "lỗi ở job dọn".

**Chuỗi này chưa từng xảy ra trong thí nghiệm.** Ban đầu nó nằm trong mô tả của C4, sau pilot thì bị bỏ, vì ba lý do. Lỗi của C4 chỉ làm MinIO chậm 300 ms, upload vẫn xong nên không ảnh nào kẹt. Từ lúc gây lỗi tới hết run không đủ 30 phút để ảnh bị coi là bỏ dở. Và job dọn chạy ở phút 4, trước khi lỗi bắt đầu ở phút 18. C4 thật là "upload chậm và thumbnail chậm" như mô tả ở F4.

### Tự giải thích

1. Vì sao trace dọn dẹp không nối với request admin bấm "chạy job"?
   <details><summary>Đáp án tham khảo</summary>Vì request của admin chỉ ghi một "lần chạy" vào scheduler-postgres; scheduler-worker tự hỏi DB định kỳ rồi mới gọi media. Không có traceparent nào được chuyển từ request admin sang worker, và worker không có span gốc cho mỗi lần chạy.</details>
2. Trong chuỗi "upload hỏng → job dọn xóa ảnh", nơi thấy triệu chứng và nơi có nguyên nhân cách nhau bao xa? Vì sao thí nghiệm C4 không tạo ra chuỗi này?
   <details><summary>Đáp án tham khảo</summary>Triệu chứng ở luồng dọn (<code>scheduler-worker → media</code>), nguyên nhân ở luồng upload (<code>media</code> ↔ MinIO): khác luồng, và cách nhau ít nhất 30 phút. C4 không tạo ra nó vì trễ 300 ms không làm upload hỏng, cửa sổ lỗi chỉ 10 phút, và job dọn đã chạy từ phút 4 của run.</details>

---

# Phần G — Dọn dẹp sau khi học xong

```bash
# Từ thư mục gốc repo
docker rm -f aiops-lms-ai-provider 2>/dev/null                                       # provider AI giả (nếu đã dựng)
docker compose --env-file docker-compose/.env -f docker-compose/compose.full.yaml down            # dừng, GIỮ dữ liệu
docker compose --env-file docker-compose/.env -f docker-compose/compose.full.yaml down --volumes  # dừng và XÓA SẠCH dữ liệu
```

Dùng `down` nếu mai muốn học tiếp với dữ liệu cũ.

**Cảnh báo:** `down --volumes` xóa cả 7 volume của `aiops-lms`, gồm mọi trace bạn vừa ghi `trace_id` làm bằng chứng. Chụp màn hình các trace cần giữ trước khi chạy. Lệnh này không đụng tới dữ liệu campaign (B7).

Nếu đang ghép lớp gây lỗi (J1), thêm `-f aiops-platform/faults/compose.faults.yaml` vào lệnh `down`, nếu không `toxiproxy` và `llm-stub` sẽ còn lại.

---

# Phần H — Lỗi hay gặp

| Triệu chứng | Nguyên nhân | Cách xử lý |
| --- | --- | --- |
| `failed to connect to the docker API at …/desktop/docker.sock` | Đang chọn Docker Desktop nhưng Desktop không chạy | `docker context use default` (A2) |
| `ERR_PNPM_UNSUPPORTED_ENGINE` | Chạy `pnpm` ngoài thư mục `lms/` nên sai bản pnpm, hoặc sai bản Node | `cd lms`, `nvm use`, `hash -r` (A3) |
| `node --version` vẫn báo bản cũ sau `nvm use` | Shell nhớ đường dẫn cũ | `hash -r` |
| `port is already allocated` | Cổng bị chương trình khác chiếm | Tắt chương trình đó hoặc đổi cổng qua biến, ví dụ `LOKI_PORT=13100` (A4) |
| Build báo `cannot allocate memory` | Build song song nhiều image, thiếu RAM | `COMPOSE_PARALLEL_LIMIT=1`, đóng bớt ứng dụng (B5) |
| Container báo lỗi bảng/database cũ | Volume còn dữ liệu từ lần dựng cũ | Đọc B7, rồi `down --volumes` và `up` lại |
| W6 báo `skipped`, không có trace | Chưa đặt `REGRESSION_AI_PROVIDER_URL` | F6 |
| W6 fail | Provider AI giả chưa chạy hoặc sai tên mạng Docker | F6 |
| W7 fail 2 bước | Thời gian giữ tối thiểu là 1 giờ | Khởi động lại `media` với `MEDIA_CLEANUP_MIN_RETENTION_HOURS=0` (F7) |
| Grafana không ra trace | Chưa có traffic, khoảng thời gian chọn sai, hoặc trace đã quá 24 giờ | Chạy một regression, chọn "Last 15 minutes" |
| Tempo đột nhiên không trả lời | Tempo hết bộ nhớ (giới hạn 1536 MiB) khi bị truy vấn quá nhiều | Truy vấn ít trace hơn; `up -d --wait tempo` để chạy lại |
| Mọi thứ chậm hoặc lỗi lạ sau khi chơi phần J | Quên gỡ lỗi đã bật | `clear`, `llm reset`, `container unpause identity` (J2) |
| `port is already allocated` ở cổng `18081` | Provider AI giả (F6) và `llm-stub` (J1) cùng dùng cổng này | Chỉ dùng một trong hai; khi có lớp fault thì dùng `llm-stub` |
| `fault-control.mjs` báo không kết nối được `127.0.0.1:8474` | Chưa ghép `compose.faults.yaml`, hoặc ghép sai thứ tự `-f` | Làm lại J1 |
| `aiops-training export` từ chối cửa sổ | Cửa sổ đã quá 24 giờ, kho telemetry đã xóa | Chạy run mới rồi export ngay |

---

# Phần I — Mẫu ghi chú bằng chứng cho Gate R, điều kiện 5

Sau khi đi hết các phần trên, ghi một file ngắn (ví dụ trong `workspace/bach/`) theo mẫu dưới. **Viết bằng lời của bạn**, không chép từ file này: mục đích là chứng minh *bạn* hiểu.

```markdown
# Bằng chứng Gate R, điều kiện 5

- Ngày thực hiện: …
- Máy/cách dựng: clone mới / pull `main` tại commit …; Docker context …; Node …; pnpm …
- Volume trước khi dựng (`docker volume ls --filter name=aiops-lms_`): rỗng / đã xóa / dùng lại
- Thời gian từ lúc bắt đầu tới khi 21 thành phần healthy: …
- Chỗ README thiếu hoặc sai mà tôi gặp: …

## W1 … W7 (mỗi luồng 3–6 câu)
- Luồng làm gì (góc nhìn người dùng):
- Đi qua runtime nào, cạnh nào đồng bộ, cạnh nào bất đồng bộ:
- Chạm hạ tầng nào:
- Kết quả regression (W6 phải là pass, không phải skipped):
- trace_id tôi đã mở trong Grafana:
- Nếu <một thành phần> hỏng thì triệu chứng hiện ở đâu, khi nào:
```

---

# Phần J — Làm thêm: gây lỗi, tạo tải, export và kiểm chất lượng

Phần này dùng các công cụ của mảng AIOps, nằm trong `aiops-platform/` trên `main`. J1–J4 cho bạn thử từng công cụ bằng tay. J5 chỉ cách chạy trọn một run như lúc làm thí nghiệm. Phần này **không** thuộc điều kiện 5 của Gate R; làm sau khi đã quen phần A–F.

Trước mỗi bước nặng (dựng stack, chạy k6), kiểm `free -h`: cột `available` nên còn từ 4 GB. Không chạy k6 cùng lúc với build hay test.

## J1. Ghép lớp gây lỗi vào stack

Từ thư mục gốc repo:

```bash
docker compose --env-file docker-compose/.env \
  -f docker-compose/compose.full.yaml -f aiops-platform/faults/compose.faults.yaml up -d --wait
```

- File fault phải đứng **sau** `compose.full.yaml`: Compose tính đường dẫn tương đối theo thư mục của file đầu tiên. Mọi lệnh `ps`, `down` sau đó cũng phải kèm đủ hai `-f`.
- Lệnh ghép thêm vào stack đang chạy, dùng tiếp volume cũ, không xóa gì. Kết quả: **23 container** healthy (21 cũ + `toxiproxy` + `llm-stub`).
- Thêm hai cổng trên loopback: `8474` (API điều khiển toxiproxy), `18081` (LLM stub).
- Không cần sửa LMS: file này chỉ đổi địa chỉ kết nối của `course` (PostgreSQL) và `media`, `media-worker` (MinIO) sang toxiproxy, một proxy biết giữ gói tin lại để tạo trễ. Proxy luôn nằm trên đường đi, kể cả lúc không gây lỗi.
- File này cũng rút hạn của service token từ 600 giây xuống **60 giây**, để C6 lộ ra nhanh. Stack thường không đổi.

Kiểm nhanh (Node 22 như A3):

```bash
node aiops-platform/faults/fault-control.mjs status
```

Phải thấy ba proxy `course-to-postgres`, `media-to-minio`, `media-worker-to-minio` đang bật và cấu hình LLM stub (không trễ, không lỗi). Muốn chạy regression W6 bằng `llm-stub` thay cho provider giả của F6 (từ `lms/`, đã đặt biến ở D1):

```bash
REGRESSION_AI_PROVIDER_URL=http://llm-stub:8080/v1 \
REGRESSION_AI_PROVIDER_STATS_URL=http://127.0.0.1:18081/__seen \
node --test test/regression/ai-lesson.regression.mjs
```

## J2. Bật và tắt lỗi bằng `fault-control.mjs`

Từ thư mục gốc repo. Mỗi lệnh in **một dòng JSON** có `ts` (giờ UTC), là dấu vết của thời điểm gây lỗi thật. Khi chạy thí nghiệm, `fault-schedule.mjs` làm việc này theo lịch và ghi các dòng đó vào nhật ký run, để tính `fault_start` và `fault_end`.

```bash
CLI=aiops-platform/faults/fault-control.mjs

# C2: PostgreSQL của course chậm
node $CLI latency course-to-postgres 200 --jitter 20

# C4: MinIO chậm ở cả hai phía
node $CLI latency media-to-minio 300 --jitter 30
node $CLI latency media-worker-to-minio 300 --jitter 30

# C3: provider LLM chậm
node $CLI llm set --latency-ms 30000 --jitter-ms 5000

# C6: identity ngừng phản hồi (docker pause)
node $CLI container pause identity
node $CLI container unpause identity

# Gỡ lỗi: luôn chạy sau khi thử xong
node $CLI clear            # gỡ mọi lỗi ở proxy, bật lại mọi proxy
node $CLI llm reset        # LLM stub về mặc định
```

Bốn cường độ trên là cường độ đã chốt cho thí nghiệm. CLI còn vài lệnh không dùng trong thí nghiệm nhưng đáng thử: `disconnect <proxy>` và `reconnect <proxy>` cắt rồi nối lại hẳn một kết nối; `llm set --error-rate 0.3 --error-status 503` làm provider thỉnh thoảng trả lỗi.

**Thử C2.** Bật lệnh C2, chạy regression W3 (F3), mở trace ghi danh: mỗi span `course-postgres …` dài thêm khoảng 200 ms. Số đo ngày 17/11/2026: `GET /api/v1/courses` từ trung vị 2 ms lên 204 ms. Xong thì `clear`.

**Thử C6.** Pause `identity`, rồi đăng nhập: lỗi `504` sau 5 giây. Gọi tiếp `GET /api/v1/courses` bằng token đã lấy từ trước: vẫn chạy, rồi bắt đầu lỗi trong khoảng một phút, khi service token 60 giây của gateway hết hạn. Xong thì `unpause`.

Bước người dùng gửi file thẳng lên MinIO (W4 bước 2) **không** đi qua proxy, nên lỗi MinIO chỉ tác động phía `media` và `media-worker`.

## J3. Chạy k6 mức 1

Mức 1 là tải đơn giản nhất: vài người dùng ảo lặp lại đúng 7 hành trình W1–W7. Nó để kiểm stack có tải, không dùng trong final test.

Nạp dữ liệu seed profile `small` một lần (1 000 học viên, 10 giảng viên; mật khẩu `seed-password`). Làm xong phần F rồi hãy nạp, vì sau đó mỗi đợt thông báo ở W5 sẽ gửi cho cả nghìn học viên:

```bash
cd lms
pnpm run seed:data -- --environment local --compose-env-file ../docker-compose/.env \
  --non-interactive --yes --profile small --seed 42
cd ..
```

Chạy (từ thư mục gốc repo; máy **không cần cài k6**, script chạy image `grafana/k6:1.3.0`):

```bash
aiops-platform/load/run-k6.sh level-1                               # 2 phút, 1 người dùng ảo mỗi hành trình
RUN_ID=thu-level1-r1 SEED=7 aiops-platform/load/run-k6.sh level-1    # tự đặt tên run và seed
```

- Mỗi hành trình W1–W7 là một nhóm người dùng ảo cố định, nghỉ đều 1–3 giây giữa hai thao tác.
- Kết quả: `aiops-platform/load/results/<RUN_ID>/k6-summary.json`, gồm `started_at`, `finished_at` (cửa sổ thời gian UTC của run), số lượt, số request, tỉ lệ lỗi ngoài mong đợi, p95 của từng hành trình, `thresholds_ok`.
- Số đo tham khảo ngày 17/11/2026: 7/7 hành trình, 737 request, 0 lỗi ngoài mong đợi.
- Dùng lại một `RUN_ID` đã có kết quả thì script từ chối; đặt tên mới.
- Dữ liệu do k6 tạo không bị xóa sau run; mỗi đợt thông báo hàng loạt gửi khoảng 1 000 email vào Mailpit.
- W7 trong k6 dùng thời gian giữ 168 giờ (`W7_RETENTION_HOURS`), nên **không** cần hạ `MEDIA_CLEANUP_MIN_RETENTION_HOURS` như F7.

## J4. Export telemetry và kiểm chất lượng

Cần [uv](https://docs.astral.sh/uv/) (repo dùng 0.12.5) và Python 3.12. Chạy **ngay sau run**, vì kho telemetry chỉ giữ 24 giờ:

```bash
cd aiops-platform/training
uv sync                                                              # lần đầu: tạo môi trường Python
uv run aiops-training export --k6-summary ../load/results/<RUN_ID>/k6-summary.json
uv run aiops-training quality artifacts/<RUN_ID>
```

- `export` lấy cửa sổ từ `started_at`/`finished_at` của k6, cộng thêm 30 giây cuối vì telemetry tới trễ; ghi `artifacts/<RUN_ID>/` gồm `metrics.parquet`, `spans.parquet`, `logs.parquet`, `manifest.json`. Run 2 phút mất khoảng 1–2 phút export (tải trace tuần tự để Tempo không bị quá tải).
- `quality` ghi `quality-report.json`, in mỗi runtime một dòng và trả `pass`/`partial`/`fail`. Run khỏe nên ra `pass`; log của 4 worker hiện `not_instrumented` là bình thường.
- Ý nghĩa từng file và từng cờ: [`05-observability.md`](05-observability.md) mục 10.

## J5. Chạy trọn một run thí nghiệm, hoặc chỉ kiểm lại kết quả

J1–J4 là từng mảnh. Lúc làm thí nghiệm, **runner** (`aiops-platform/experiments/run-experiment.mjs`) tự nối chúng lại: dựng stack sạch, nạp seed, chạy tải bán thực, gây lỗi đúng lịch, export, kiểm chất lượng, ghi đáp án. Đừng tự ghép lệnh; theo [runbook tái lập](../guides/reproducibility-runbook-v1.md), chọn mức hợp với mục đích:

| Bạn muốn | Dùng | Thời gian |
| --- | --- | --- |
| Kiểm bảng số trong báo cáo khớp gói kết quả | Runbook mức 1; không cần Docker | dưới 1 phút |
| Dựng hệ thống và chạy một run thử có lỗi | Runbook mức 2 | khoảng 1 giờ 40 phút (build 14, run 65, phân tích 18) |
| Chạy lại phân tích final test | Runbook mức 3, chỉ mô tả, chưa thử | — |
| Trình bày trước hội đồng | [Kịch bản demo](../guides/demo-script-v1.md): chạy run trước, trình bày 13 phút | hai run trước buổi demo |

**Cảnh báo trước khi chạy mức 2:**

- Runner **tự xóa mọi volume của `aiops-lms`** (B7). Đang giữ trace làm bằng chứng Gate R thì chụp lại trước.
- Chạy từ một clone sạch, đặt spec và log ở ngoài clone. File lạ trong clone làm run bị ghi là `code_dirty`.
- Spec phải là `split: pilot` và không đặt `run_id` bắt đầu bằng `test-`. Run thử không được lẫn vào bộ dữ liệu final test.
- Runner thêm hai dòng vào `ledger.jsonl`. Không commit hai dòng đó.
- Runner từ chối chạy khi RAM `available` dưới 4 000 MB hoặc đĩa trống dưới 5 000 MB. Đóng bớt ứng dụng, đừng hạ ngưỡng.

**Cảnh báo ở mức 1:** luôn giữ cờ kiểm (`check`, `verify`, `--verify`, `--check`). Thiếu cờ, cùng script đó sẽ **ghi đè** file kết quả đã đóng băng.

---

## Tóm tắt

- Dựng stack: `docker context` đúng → Node `22.13.1` + pnpm `11.19.0` (chạy trong `lms/`) → `pnpm install` → `.env` → kiểm volume cũ → `compose.full.yaml up --build -d --wait` → 21 thành phần healthy.
- `down` giữ dữ liệu; `down --volumes` và runner xóa mọi volume của `aiops-lms`. Dữ liệu campaign là file trên đĩa, không nằm trong volume (B7).
- Mọi response có `meta.trace_id`; dán vào Grafana (Explore → Tempo) để xem trace của chính request đó.
- W1, W3 đơn giản, đồng bộ; W2, W4 có một command bất đồng bộ; W5, W6 là chuỗi dài nhiều runtime; W7 không đi qua RabbitMQ mà dùng worker hỏi database định kỳ, và trace không nối với request của admin.
- Trace thật xác nhận: `traceparent` đi qua RabbitMQ không đứt (W5 qua hai lần); `operation_name` dùng mẫu đường dẫn, không có ID.
- Những nơi trace "mù": file tải thẳng vào MinIO (W4), thời gian băm mật khẩu (W1), mỗi lần chạy job của `scheduler-worker` (W7).
- Case MVP gắn với luồng: C2 ↔ W2/W3, C3 ↔ W6, C4 ↔ W4 (`media` và `media-worker`), C6 ↔ mọi luồng qua token của `identity`. C1, C5, C7 không làm.
- Khi chạy thử phải nhớ hai điều kiện riêng: provider AI giả cho W6, `MEDIA_CLEANUP_MIN_RETENTION_HOURS=0` cho W7.
- Phần J: ghép `compose.faults.yaml` sau `compose.full.yaml` (23 container), bật/tắt lỗi bằng `fault-control.mjs`, chạy `run-k6.sh level-1`, rồi `aiops-training export` và `quality` ngay sau run. Chạy trọn một run thì theo runbook.

## Câu hỏi tự kiểm tra

1. Kể tên 21 thành phần theo 3 nhóm.
   <details><summary>Đáp án</summary>11 runtime LMS (gateway, identity, course, media, media-worker, notification, notification-worker, scheduler, scheduler-worker, ai, ai-worker); 5 hạ tầng LMS (postgres, rabbitmq, minio, minio-init, mailpit); 5 thành phần quan sát (otel-collector, prometheus, tempo, loki, grafana).</details>

2. Vì sao span gốc của gateway luôn là `POST /api/v1/*path`?
   <details><summary>Đáp án</summary>Vì gateway khai một route "bắt mọi đường dẫn" để chuyển tiếp; tên span lấy theo mẫu route nên là <code>*path</code>. Đường dẫn cụ thể nằm ở span SERVER của service bên dưới.</details>

3. Luồng nào không dùng RabbitMQ mà vẫn có worker? Worker đó nhận việc bằng cách nào?
   <details><summary>Đáp án</summary>W7: <code>scheduler-worker</code> tự hỏi <code>scheduler-postgres</code> mỗi giây để tìm lần chạy đến hạn, rồi gọi HTTP sang <code>media</code>.</details>

4. Ở luồng nào `identity` bị gọi bởi một worker, không phải bởi người dùng?
   <details><summary>Đáp án</summary>W5: <code>notification-worker</code> gọi <code>GET /internal/v1/students</code> (và <code>/students/:studentId</code> cho thông báo đơn). Ngoài ra các worker gọi HTTP sang service khác (<code>notification-worker</code>, <code>scheduler-worker</code>, <code>ai-worker</code>) đều gọi identity để xin service token; <code>media-worker</code> thì không.</details>

5. Một ảnh bị xóa khỏi khóa học. Kể 3 nơi bạn sẽ nhìn theo thứ tự, và vì sao.
   <details><summary>Đáp án</summary>(1) Trace dọn dẹp của scheduler-worker → media, để xác nhận ảnh bị job dọn xóa; (2) lịch sử ảnh đó ở W4: có kẹt PENDING không, span media-minio lúc upload-complete có chậm/lỗi không; (3) trace đồng bộ usage ở W2: media-worker có gắn usage cho ảnh không. Chuỗi này đọc được từ code; thí nghiệm C4 chưa tạo ra nó (F7).</details>

6. Vì sao C6 làm lỗi xuất hiện "rải rác" ở nhiều service, mỗi nơi một thời điểm?
   <details><summary>Đáp án</summary>Vì 6 runtime có service token riêng, xin vào thời điểm khác nhau và tự làm mới ở 50% thời hạn. Token sống 600 giây ở stack thường, 60 giây khi ghép lớp gây lỗi. Khi identity chết, mỗi bên chỉ lỗi khi token của chính nó hết hạn. Đây là cơ chế theo code; hai run C6 của pilot thấy rõ ở gateway, còn nhánh worker chưa xác nhận.</details>

7. Khi ghép lớp gây lỗi, vì sao `compose.faults.yaml` phải đứng sau `compose.full.yaml`, và stack có bao nhiêu container?
   <details><summary>Đáp án</summary>Compose tính đường dẫn tương đối theo thư mục của file đầu tiên (<code>docker-compose/</code>); bind mount trong file fault viết theo quy ước đó, và file sau ghi đè địa chỉ kết nối của <code>course</code>, <code>media</code>, <code>media-worker</code>. Stack có 23 container: 21 cũ cộng <code>toxiproxy</code> và <code>llm-stub</code>.</details>

8. Vì sao phải export telemetry ngay sau khi chạy k6?
   <details><summary>Đáp án</summary>Prometheus, Tempo, Loki của testbed chỉ giữ dữ liệu 24 giờ; lệnh export từ chối cửa sổ đã quá 24 giờ. Export đọc cửa sổ từ <code>started_at</code>/<code>finished_at</code> trong <code>k6-summary.json</code>.</details>

9. `down` và `down --volumes` khác nhau thế nào? Lệnh nào có thể làm mất dữ liệu 22 run final test?
   <details><summary>Đáp án</summary><code>down</code> chỉ dừng và gỡ container, giữ dữ liệu; <code>down --volumes</code> xóa thêm 7 volume của stack. Không lệnh nào trong hai lệnh làm mất run final test, vì chúng là file ở <code>~/DATN/wt-frozen-final-test-v1</code>. Chỉ xóa hoặc di chuyển thư mục đó mới mất.</details>

10. Bạn clone repo vào thư mục mới trên cùng máy rồi dựng stack. Vì sao vẫn có thể chưa phải "máy sạch"?
    <details><summary>Đáp án</summary>Vì volume đi theo tên project <code>aiops-lms</code>, không theo thư mục. Clone mới dùng cùng tên project nên dùng lại database cũ. Phải kiểm <code>docker volume ls --filter name=aiops-lms_</code>.</details>

11. Hội đồng hỏi: "Agent đã dựng được stack từ môi trường sạch, sao Gate R điều kiện 5 vẫn mở?"
    <details><summary>Đáp án</summary>Vì điều kiện này đòi chính người làm đồ án tự dựng và tự giải thích W1–W7. Lần dựng của agent chứng minh tài liệu chạy được, không chứng minh người làm hiểu hệ thống. Tài liệu của hai lần đó đều ghi rõ là không tính.</details>
