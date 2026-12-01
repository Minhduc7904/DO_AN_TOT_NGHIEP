# Checklist môi trường sạch cho demo Gate M4 (v1)

| Trường | Nội dung |
| --- | --- |
| Phạm vi | Demo end-to-end 4 case (C2, C3, C4, C6) của Gate M4, [task-08 tuần 18](../plan/weekly/week-18_2026-11-29_to_2026-12-05/task-08_run-m4-demo-and-pilot-report.md) |
| Người thực hiện | Agent thực hiện theo ủy quyền của Bách (giai đoạn tự bắt kịp). Vì không phải Bách tự làm, lần chạy này **không** tính là bằng chứng Gate R điều kiện 5 |
| Commit | Commit chứa checklist này trên nhánh `docs/week-18/task-08-run-m4-demo-and-pilot-report` (code bằng `main` tại `f87f392`, merge PR #131, cộng cờ `--export-timeout-seconds` của `analyze`, spec và script demo). Hash ghi ở mục Kết quả. |
| Ngày lập | 01/12/2026, trước run demo đầu tiên |

Gate M4 của plan v0.4 yêu cầu "A chạy case do B chọn, B chạy case do A chọn". Giai đoạn tự bắt kịp không có người thứ hai, nên thay bằng chạy lại từ môi trường sạch theo checklist này. Đây là ngoại lệ giai đoạn tự bắt kịp, ghi ở overview tuần 18. Checklist chặt hơn mặc định của runner (runner đã `down --volumes`, `up --build`): không dùng worktree, thư mục `runs/` hay artifact có sẵn.

## 1. Chuẩn bị máy

1. Chỉ giữ tiến trình của đồ án: dừng dev server, container của dự án khác chiếm cổng hoặc RAM (cổng cần trống: [docker-compose/README](../../../docker-compose/README.md) mục Yêu cầu; k6 luôn gọi gateway ở `127.0.0.1:3000`).
2. `free -h`: `available` ≥ 4 GB (runner từ chối dưới 4.000 MB); `df -h`: ≥ 5 GB trống.
3. Ghi phiên bản: `docker --version`, `docker compose version`, `node --version`, `pnpm --version`, `uv --version`.

## 2. Clone sạch ở commit cố định

```bash
git clone https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP.git ~/DATN/m4-clean-20261201
cd ~/DATN/m4-clean-20261201
git checkout <commit>          # commit của mục Commit
git status --short             # phải rỗng
cp docker-compose/.env.example docker-compose/.env   # không sửa
```

Không chép `runs/`, `artifacts/`, `results/`, feature, model hay `.venv` từ worktree khác.

## 3. Dữ liệu không commit

Kế hoạch phiên Moodle không nằm trong Git ([load/README](../../../aiops-platform/load/README.md)); chép đúng một file kế hoạch pilot mặc định và kiểm sha256:

```bash
mkdir -p aiops-platform/load/data/plans
cp <worktree có kế hoạch>/aiops-platform/load/data/plans/moodle-normal-mixed-k4-v1.json aiops-platform/load/data/plans/
sha256sum aiops-platform/load/data/plans/moodle-normal-mixed-k4-v1.json
# 471ef74a84b9a955b64fb2218871269f8e37582c651fe2c59d29de301621515e (kế hoạch của các run pilot tuần 15)
```

## 4. Dependency

```bash
(cd lms && pnpm install --frozen-lockfile)                              # seeder cần `pg`
(cd aiops-platform/training && uv sync --frozen --group baro)          # có RCAEval cho BARO
```

## 5. Image

Build lại 7 image LMS không dùng cache, tuần tự (máy 15 GB RAM; [docker-compose/README](../../../docker-compose/README.md) mục Build lại image không dùng cache), rồi ghi image ID:

```bash
for service in gateway identity course media notification ai scheduler; do
  docker compose --env-file docker-compose/.env -f docker-compose/compose.full.yaml build --no-cache "$service"
done
docker compose --env-file docker-compose/.env -f docker-compose/compose.full.yaml images
```

Stack không cần dựng tay: bước reset của runner `down --volumes` rồi `up --build -d --wait` từ volume trống, reset/seed testbed (`reset.json`, `seed-report.json`).

> Ghi chú sau khi chạy (không sửa bước đã commit trước run): vòng trên bỏ sót 4 worker và 5 image observability; lần này build thêm cả 9 (mục 9), README đã sửa danh sách.

## 6. Config đã freeze

Pipeline `analyze` tự kiểm sha256 mọi config ghim trong `configs/rca-engine-v1.json` và `configs/rca-e2-v1.json` (detector, incident, baseline z, graph, owner-map, baseline RCA, tập ứng viên); lệch thì dừng mã 10. Kiểm thêm trước run đầu:

```bash
(cd aiops-platform/training && uv run pytest -q tests/test_pipeline.py tests/test_rca_candidates_v2.py)
```

## 7. Chạy

```bash
setsid nohup aiops-platform/experiments/specs/m4-demo/run-demo.sh > m4-demo.log 2>&1 &
```

4 spec ở `aiops-platform/experiments/specs/m4-demo/` (split `pilot`, seed 41 chưa dùng, `run_id` tiền tố `demo-`, `fault-manifest-v2`, kế hoạch pilot mặc định).

> Ghi chú sau khi chạy: ghi log ra ngoài clone (ví dụ `> ~/m4-demo.log`); log ở gốc clone làm `git status` không rỗng nên runner ghi `code_dirty = true` (mục 9). Mỗi case: runner → `verify-raw-ground-truth` → `analyze --k6-summary … --with-baselines` (pipeline tự export từ stack, không đọc export của runner). Chạy tuần tự, một run một lúc.

## 8. Sau khi chạy

- Ledger: chép 8 dòng `run.started`/`run.finished` của 4 run demo vào `aiops-platform/experiments/ledger.jsonl` của repo.
- Kết quả pipeline (`pipeline-manifest.json`, `summary.*`, `RcaIncidentResult`; không chép Parquet) vào `aiops-platform/training/evaluations/m4-demo-v1/`.
- Đối chiếu số trace/series/log giữa export của pipeline và của runner; đối chiếu offline với `RunGroundTruth` bằng lệnh của gói `evaluation`.

## 9. Kết quả thực hiện (01/12/2026)

Checklist commit `46b4ff2` lúc 11:24:32 UTC (18:24 giờ Việt Nam), trước run demo đầu tiên (11:40:09 UTC). Agent thực hiện theo ủy quyền của Bách; Bách cho phép dừng service không thuộc đồ án.

| Bước | Thời điểm (UTC) | Kết quả |
| --- | --- | --- |
| 1. Chuẩn bị máy | trước 11:24 | Cổng 3000 bị dev server Next.js của dự án khác chiếm (k6 luôn gọi `127.0.0.1:3000`); dừng nó, một service Node khác ở cổng 3092 và hai container Postgres/Redis của dự án khác. RAM khả dụng 7,1 GB → 8,6 GB, swap 3,2 GB → 1,5 GB. Docker 29.10.1, Compose v5.3.0, Node v22.22.0, pnpm 11.19.0 (Corepack trong `lms/`), uv 0.12.5 |
| 2. Clone sạch | 11:24:43 | `~/DATN/m4-clean-20261201`, commit `46b4ff2`, `git status` rỗng; `.env` chép từ `.env.example`, không sửa |
| 3. Dữ liệu không commit | 11:24:48 | Kế hoạch `moodle-normal-mixed-k4-v1.json`, sha256 `471ef74a…` khớp |
| 4. Dependency | 11:24:52–11:24:54 | `pnpm install --frozen-lockfile`, `uv sync --frozen --group baro` đạt |
| 5. Image | 11:25:01–11:39:50 | 7 image service build `--no-cache` (60–77 s mỗi image). Sau đó thấy image 4 worker (ngày 19/11) và 5 image observability (ngày 23/10) chưa được build lại vì vòng lặp của README chỉ có 7 service; build thêm cả 9 `--no-cache`. Cả 16 image tự build mang ngày 01/12/2026. Bước `up --build` của runner build lại từ cùng clone (có cache) nên image ID mà các run dùng khác ID của lượt build tay; ID sau run (12 ký tự): gateway `4de841867a48`, identity `f7bc867756db`, course `21b95e2eaf47`, media `cbc2d739337f`, notification `1d8bb26360f4`, ai `4be97ed2e9e9`, scheduler `3b96593654cb`, media-worker `a1c674396200`, notification-worker `e9eb985ced1d`, ai-worker `144932b641fb`, scheduler-worker `736d7d322900`, otel-collector `b0702c881ded`, prometheus `4accefde14bc`, tempo `4951640a695a`, loki `1acc0e030986`, grafana `f1bc8ac0af19`. Image bên thứ ba theo tag: `postgres:17.6-alpine`, `rabbitmq:4.1.4-management-alpine`, `bitnamilegacy/minio:2025.7.23-debian-12-r5`, `bitnamilegacy/minio-client:2025.7.21-debian-12-r3`, `axllent/mailpit:v1.31.6`, `ghcr.io/shopify/toxiproxy:2.12.0`, `node:22.13.1-alpine` |
| 6. Config đã freeze | 11:39:55 | `tests/test_pipeline.py`, `tests/test_rca_candidates_v2.py` đạt; `analyze` kiểm thêm sha256 config ghim ở mỗi run |
| 7. Chạy | 11:40:09–16:52:17 | 4 run tuần tự, mỗi run `completed`, gate thực thi `pass` (k6 của C6 thoát 99 do threshold khi `identity` bị pause, như mọi fault run C6), ground truth `valid`, `verify-raw-ground-truth` đạt, `analyze` thoát 0 (chi tiết ở [pilot report](../architecture/rca-mvp-pilot-report-v1.md)) |
| 8. Sau khi chạy | 16:52– | 8 dòng ledger chép vào repo; kết quả ở `aiops-platform/training/evaluations/m4-demo-v1/` |

Lỗi gặp phải và cách xử lý:

- **Cổng 3000 bị chiếm** (bước 1): dừng service không thuộc đồ án theo cho phép của Bách; không đổi code runner.
- **Vòng build của README bỏ sót 9 image** (bước 5): build thêm; lần sau build mọi service có `build` trong `compose.full.yaml` + `compose.faults.yaml`.
- **`code_dirty = true` trong ledger cả 4 run:** log `m4-demo.log` của bước 7 ghi ở gốc clone nên `git status` không rỗng. `diff_sha256` = null ở cả 4 run (không file được theo dõi nào khác commit); code đúng `46b4ff2`. Lần sau ghi log ra ngoài clone. Bằng chứng phụ: `m4-demo.log` sinh lúc 11:40:09, trước runner, là file chưa theo dõi duy nhất lúc chạy (script đối chiếu sinh sau mọi run); `pipeline-manifest.json` của 4 run ghi `code.dirty = false` (pipeline chỉ xét `src`, `configs`, `baselines`).
- **Đối chiếu offline lần đầu không thấy prediction:** `evaluate-demo.sh` (viết sau checklist) xóa `manifest.json` của result store khi gom prediction, harness báo `prediction_not_in_manifest`; sửa script, chạy lại. Không ảnh hưởng run hay pipeline.
- Trước khi chạy: `analyze` dùng timeout 15 s mặc định của export (runner dùng 60 s), đã thêm `--export-timeout-seconds` (mặc định 60) trong chính commit `46b4ff2`.
