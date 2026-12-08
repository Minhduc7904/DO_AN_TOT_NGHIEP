# Mốc phát hành hệ thống v1

> **Task:** `task-01_record-system-release-baseline` (tuần 22).
>
> **Trạng thái:** ghi ngày 08/12/2026 trên `main` tại `78e1f7f` (merge PR #159). Mọi lệnh kiểm ở mục 8 đã chạy và cho đúng kết quả ghi ở đó.
>
> **Tài liệu liên quan:**
> - [`experiments/freeze/README.md`](../../../aiops-platform/experiments/freeze/README.md) và `final-test-freeze-v1.json`: freeze của final test, luật pha B;
> - [gói kết quả `final-results-v1`](../../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md);
> - [checklist môi trường sạch M4](../guides/m4-clean-environment-checklist-v1.md);
> - [docker-compose/README](../../../docker-compose/README.md);
> - [overview tuần 22](../plan/weekly/week-22_2026-12-27_to_2027-01-02/weekly-overview.md) (luật sau mốc, cách kiểm thay thế).

Tài liệu này trả lời: **hệ thống được phát hành là gì, và kiểm nó thế nào.** Phần lớn đã được giữ bằng cơ chế có sẵn: freeze manifest của final test giữ code và config; gói kết quả giữ số liệu. Tài liệu gom các phần đó vào một chỗ và thêm phần chưa được ghi ở đâu: image, lockfile, phiên bản công cụ, file ngoài Git mà demo dùng.

## 1. Tóm tắt

| Thành phần | Mốc | Giữ bằng | Mục |
| --- | --- | --- | --- |
| Code và config | Commit freeze `599f9a0` (merge PR #139, `frozen_at` 2026-12-02T18:12:52+07:00). Từ đó tới `78e1f7f` chỉ đổi đường dẫn được phép của pha B | `freeze.mjs check` | 2 |
| Image | 7 image kéo về cho runtime, 16 image build tại chỗ từ 7 image nền, tag cố định; image k6 gọi trong script | Tag trong Compose, Dockerfile, script; digest ghi ở mục 3 | 3 |
| Phụ thuộc | `lms/pnpm-lock.yaml`, `aiops-platform/training/uv.lock` | sha256 ở mục 4 (`uv.lock` còn trong freeze manifest) | 4 |
| Công cụ | Node 22.13.1 (container), pnpm 11.19.0, uv 0.12.5 (CI) ghim trong repo; Docker, Compose, Node của máy, Python đo trên máy | Phiên bản ghim, checklist M4, số đo 08/12 | 5 |
| File ngoài Git | Log Moodle, file phiên, kế hoạch phiên, model Isolation Forest, run thô và thư mục làm việc của campaign | sha256 trong freeze manifest, script tải, mục 6 | 6 |
| Config canonical | Các mục `detection`, `rca`, `degradation`, `evaluation`, … của freeze manifest | `freeze.mjs check` | 7 |
| Kết quả | Gói `final-results-v1` | `freeze_results.py check` | 8 |

## 2. Code

Code của hệ thống phát hành là code tại commit freeze `599f9a0`. Sau commit đó, `freeze.mjs check` (pha B) chỉ cho đổi:
- `docs/`;
- `aiops-platform/experiments/ledger.jsonl`;
- `aiops-platform/experiments/datasets/dataset-v1.json`;
- `aiops-platform/training/evaluations/final-test-v1/`;
- `aiops-platform/experiments/specs/dataset-v1/replacements/`.

File đổi từ `599f9a0` tới `78e1f7f` (`git diff --name-only 599f9a0..78e1f7f`), xếp theo đường dẫn được phép:

| Đường dẫn | Số file | Nội dung |
| --- | ---: | --- |
| `docs/` | 55 | Báo cáo, kế hoạch, explanations |
| `training/evaluations/final-test-v1/` | 1.355 | Artifact, bảng, script phân tích và gói kết quả |
| `experiments/ledger.jsonl` | 1 | Dòng của 23 run test và các run pilot |
| `experiments/datasets/dataset-v1.json` | 1 | Gắn `run_id` của campaign |
| `specs/dataset-v1/replacements/` | 1 | Spec run thay `test-c2-normal-mixed-r4-rep1` |
| Đường dẫn khác | **0** | |

Mọi commit `main` mà `freeze.mjs check --allow-test-runs` không báo lỗi đều có code và config trùng `599f9a0`. Tag phát hành `v1.0` thuộc tuần 23 và chỉ tạo khi Bách đồng ý.

## 3. Image

### 3.1. Image kéo về

Danh sách lấy từ `docker compose --env-file docker-compose/.env.example -f docker-compose/compose.full.yaml -f aiops-platform/faults/compose.faults.yaml config --images` (cách runner ghép stack, `run-experiment.mjs` dòng 67–68), cộng image nền trong Dockerfile và image gọi trong script.

**Cột digest:**
- *máy*: `RepoDigests` của image đã có trên máy Bách ngày 08/12/2026;
- *registry*: `docker buildx imagetools inspect` ngày 08/12/2026, cho image nền không còn tag trên máy (BuildKit kéo image nền khi build mà không gắn tag).

Cả hai đều là digest lúc ghi mốc. Không có bản ghi digest lúc campaign (mục 9).

| Image | Khai báo ở | Dùng cho | Digest (sha256) | Nguồn digest |
| --- | --- | --- | --- | --- |
| `postgres:17.6-alpine` | `docker-compose/compose.yaml:560` | 6 logical DB | `ef257d85f76e48da1c64832459b59fcaba1a4dac97bf5d7450c77753542eee94` | máy |
| `bitnamilegacy/minio:2025.7.23-debian-12-r5` | `docker-compose/compose.yaml:594` | Lưu trữ object | `6dabb4a2088c9a79908de3bc05f4586c23ad2182c8908e7e3acbf61c1467fb20` | máy |
| `bitnamilegacy/minio-client:2025.7.21-debian-12-r3` | `docker-compose/compose.yaml:617` | `minio-init` (tạo bucket) | `73bd39f7899a0cef12b8dd5df13aa93a3ed1aaa44236542442e9ac76819ac158` | máy |
| `axllent/mailpit:v1.31.6` | `docker-compose/compose.yaml:642` | SMTP | `23fe39e81bde596a918000b3135c0f85dc8bb4c9ea6be274b051143f3e300387` | máy |
| `rabbitmq:4.1.4-management-alpine` | `docker-compose/compose.yaml:659` | Message broker | `5cbd7145b0306399ad68422c3350b6cbd1bb95704b39f5896480e5b6d4238a04` | máy |
| `ghcr.io/shopify/toxiproxy:2.12.0` | `aiops-platform/faults/compose.faults.yaml:15` | Tiêm lỗi mạng | `9378ed52a28bc50edc1350f936f518f31fa95f0d15917d6eb40b8e376d1a214e` | máy |
| `node:22.13.1-alpine` | `aiops-platform/faults/compose.faults.yaml:36`; `FROM` của 7 Dockerfile LMS | LLM stub; image nền LMS | `e2b39f7b64281324929257d0f8004fb6cb4bf0fdfb9aa8cedb235a766aec31da` | máy |
| `grafana/k6:1.3.0` | `experiments/run-experiment.mjs:44`, `load/run-k6.sh:11` (`docker run`) | Sinh tải | `3ddc8b1a33a2c3d8edc6e99b6a762ae36cba08788463458f5e6a7703e14eb77d` | máy |
| `golang:1.25.8-alpine` | `aiops-platform/observability/Dockerfile:2` | Build health probe | `8e02eb337d9e0ea459e041f1ee5eece41cbb61f1d83e7d883a3e2fb4862063fa` | registry |
| `otel/opentelemetry-collector-contrib:0.163.1` | `aiops-platform/observability/compose.yaml:9` (`BASE_IMAGE`), mặc định của `Dockerfile:1` | Collector | `1175b03003053962012f5a231f5567f66a3e8fdb960c7835c0e48f7aa1555806` | registry |
| `prom/prometheus:v3.15.0` | `aiops-platform/observability/compose.yaml:30` | Metric | `efd719c99d83b060d9daefdcf00360461adf279f45ef5391f8d111892118753e` | registry |
| `grafana/tempo:3.1.0` | `aiops-platform/observability/compose.yaml:56` | Trace | `3076b8dcdfb32fd6bc5ccef85e7b7313e6199b9cb84366257fc17ecb696db5fd` | registry |
| `grafana/loki:3.7.9` | `aiops-platform/observability/compose.yaml:80` | Log | `0db216b630ae1f348a1584c67f3cead8b4c1fc839169a39501db664744158e28` | registry |
| `grafana/grafana:13.2.4` | `aiops-platform/observability/compose.yaml:101` | Dashboard | `dbbc38ea21103cefb50396340cd88afec779c7e070b0a7bf5a75b4ce46651d3f` | máy |

Không image nào dùng tag trôi (`latest` hay tag không có phiên bản). `lms/templates/service/Dockerfile.tpl` là template sinh service mới, không dùng khi dựng stack.

### 3.2. Image build tại chỗ

16 image tên `aiops-lms-*` build từ repo nên không có digest công bố.
- **11 runtime LMS** (7 service, 4 worker) build từ 7 Dockerfile `lms/services/<service>/Dockerfile`; worker dùng chung Dockerfile với service của nó. Image nền là `node:22.13.1-alpine`, dependency từ `lms/pnpm-lock.yaml` (`pnpm install --frozen-lockfile`).
- **5 thành phần observability** (`otel-collector`, `prometheus`, `tempo`, `loki`, `grafana`) build từ một `aiops-platform/observability/Dockerfile`, với `BASE_IMAGE` theo bảng trên và health probe build bằng `golang:1.25.8-alpine`.

Image build tại chỗ được xác định bởi code tại `599f9a0`, image nền và lockfile. Build lại không bảo đảm trùng từng byte (thời điểm build, cache).

## 4. Lockfile

| File | sha256 | Ghi chú |
| --- | --- | --- |
| `lms/pnpm-lock.yaml` | `cc47e00f4db5a01a03ab42f7b70373e03c5cc461fedc7d3bea5a028670b32043` | Dependency của 11 runtime LMS và seeder |
| `aiops-platform/training/uv.lock` | `fa2c2fd373b82fa98d6b5a6ef4bfaf51c9e4952e957c4ea2ab85ae86c22c2672` | Trùng mục `environment` của freeze manifest; nhóm `baro` cho RCAEval |

`aiops-platform/experiments/` và `aiops-platform/load/` chỉ dùng thư viện chuẩn của Node (`load/package.json` không có dependency). k6 chạy trong image `grafana/k6:1.3.0`, không cài trên máy.

## 5. Phiên bản công cụ

Ledger, runner và `pipeline-manifest.json` **không ghi phiên bản công cụ**, nên phiên bản dùng trong campaign test (02–03/12/2026) không có bản ghi trực tiếp (giới hạn, mục 9). Bảng ghi phiên bản ghim trong repo, phiên bản checklist M4 ghi ngày 01/12/2026 (một ngày trước campaign, cùng máy), và phiên bản đo ngày 08/12/2026.

| Công cụ | Ghim trong repo | Checklist M4 (01/12/2026) | Đo 08/12/2026 | Ghi chú |
| --- | --- | --- | --- | --- |
| Docker | Không ghim | 29.10.1 | 29.10.1 (build c48360f) | |
| Docker Compose | Không ghim | v5.3.0 | v5.3.0 | |
| Node (máy) | Không ghim cho máy | v22.22.0 | v22.22.0 | Chạy runner, công cụ tải, `freeze.mjs` |
| Node (container, CI) | 22.13.1: image `node:22.13.1-alpine`, `.github/actions/setup-lms` | | | Chạy 11 runtime LMS và LLM stub |
| pnpm | 11.19.0: `packageManager` của `lms/package.json`, `.github/actions/setup-lms` | 11.19.0 (Corepack trong `lms/`) | 11.19.0 trong `lms/` | Ngoài `lms/`, máy có pnpm 9.15.9; Corepack chọn 11.19.0 trong `lms/` |
| uv | 0.12.5 trong CI (`ci.yml`, `astral-sh/setup-uv` `version: 0.12.5`); máy không ghim | 0.12.5 | 0.12.5 | |
| Python | `>=3.12,<3.13` (`requires-python` của `training/pyproject.toml`) | | 3.12.3 | |
| k6 | 1.3.0 (image) | | | Chạy trong container |

## 6. File ngoài Git

Các file này nằm trong thư mục bị gitignore (`load/data/`, `training/models/`, `experiments/runs/`) hoặc ngoài repo.

**Cột cần cho** theo ba mức tái lập của runbook (task-02):
1. kiểm gói kết quả;
2. dựng stack và chạy một run pilot tới RCA;
3. chạy lại thủ tục phân tích final test.

**Cột đã kiểm 08/12:** sinh lại trong thư mục tạm từ code tại `78e1f7f`, so sha256.

| File | sha256 | Trong freeze manifest | Cần cho | Cách lấy lại | Đã kiểm 08/12 |
| --- | --- | --- | --- | --- | --- |
| `load/data/moodle/Unistudium_students_groups_logs_2022.zip` | `1b6abee439d669b4b101243e85cff5e778f11c22294385b8d84d5429b88863a1` (md5 `cdec50cd4a5fc3abf3204f06bf43ee25`) | Không (sha256 và md5 nằm trong `fetch-moodle-log.sh`) | 2, 3 | `aiops-platform/load/tools/fetch-moodle-log.sh` tải từ Zenodo (DOI 10.5281/zenodo.13763175, CC BY 4.0), từ chối khi lệch | Bản trên máy khớp sha256 và md5 |
| `load/data/sessions/moodle-build-v1.json` | `6d582ed8bc79cb8992aa68071d598d8f4f334fbc0ccb4f3f54b6bd3b81270e4e` | Có (`workload`) | 2, 3 | `node aiops-platform/load/tools/moodle-to-sessions.mjs` từ CSV trong zip | Sinh lại trùng sha256 |
| `load/data/sessions/moodle-holdout-v1.json` | `17c6afac6605ca3663394ee186e89472fea1d941c7dcf323bc2cb6da6d3d4b08` | Có (`workload`) | 3 | Như trên | Sinh lại trùng sha256 |
| `load/data/plans/moodle-normal-mixed-k4-v1.json` (kế hoạch pilot mặc định) | `471ef74a84b9a955b64fb2218871269f8e37582c651fe2c59d29de301621515e` | **Không** | 2 (run pilot `normal-mixed` không chỉ định `plan`, `experiments/lib/spec.mjs:111`) | `node aiops-platform/load/tools/build-replay-plan.mjs --source moodle --profile normal-mixed --k 4` | Sinh lại trùng sha256 |
| `load/data/plans/moodle-normal-mixed-k4-test-v1.json` | `3fb1e15ad4f6deb7d98731d4f9cf8e30d41e2b9c7248c95e6663af8e52ad4188` | Có | 3 | Như trên, thêm `--split test` | Sinh lại trùng sha256 |
| `load/data/plans/moodle-normal-mixed-k4-test-g2-v1.json` | `7324a9c9b8d27d29a235ddaa2de0ccde295b596f11c2d658840487a353ce06ed` | Có | 3 | Thêm `--split test --group 2` | Sinh lại trùng sha256 |
| `load/data/plans/moodle-normal-mixed-k4-test-g3-v1.json` | `0cd3381ba248c8f77a518a290051997d5e9f1c06369ceec585a1c39c19a338d2` | Có | 3 | Thêm `--split test --group 3` | Sinh lại trùng sha256 |
| `load/data/plans/moodle-healthy-spike-k4-test-v1.json` | `407cf1d763494125877fb8dd307a8df11e546115537564ab57fd29ceaee9eced` | Có | 3 | `--profile healthy-spike --k 4 --split test` | Sinh lại trùng sha256 |
| `training/models/iforest-validation-v1-w30.joblib` | `7df97006fd975fdce85296bb136d0e304d71b4db45e43492f4ee39b8b5fc44be` | Có (`detection`) | 3 (E1 của detector `iforest`) | Chỉ có trên máy Bách (`~/DATN/wt-frozen-final-test-v1/aiops-platform/training/models/`). Fit lại cần feature của các run train validation-v1 (ngoài Git) | Bản trên máy khớp sha256 (`freeze.mjs check --require-external`) |
| Run thô của campaign `experiments/runs/test-…` (23 thư mục, 608 MB) | Từng file theo `telemetry/manifest.json` của run | Không (ledger ghi run) | 3 | Chỉ có trên máy Bách (`~/DATN/wt-frozen-final-test-v1/aiops-platform/experiments/runs/`); chạy lại campaign không cho ra cùng dữ liệu | Không kiểm lại |
| Thư mục làm việc của thủ tục phân tích (1,3 GB) | Prediction kiểm bằng `final-test-v1/pipeline/predictions-sha256.json` | Không | 3 | Chỉ có trên máy Bách (`~/DATN/final-analysis-v1/work`); sinh lại từ run thô bằng `final-analysis.sh` | Không kiểm lại |

**Mức 2 không cần model Isolation Forest.** `aiops-training analyze` dùng detector `fused` và `static` của `detector-e1-v1.json` (`pipeline/analyze.py`, `DETECTOR_CONFIG`). `fused` gộp điểm z theo modality, không dùng model (`selected.fused.model_sha256` là `null`). Model chỉ cần khi chạy E1 cho detector `iforest`.

## 7. Config canonical

Config của final test được ghim sha256 trong `final-test-freeze-v1.json`. Không chép lại danh sách ở đây; các mục chính:

| Mục freeze manifest | Nội dung |
| --- | --- |
| `detection` | `configs/detector-e1-v1.json`, `configs/incident-e1-v1.json`, kết quả chọn ngưỡng và metadata model ở `evaluations/validation-v1/` |
| `features` | `baselines/dataset-v0-w30.json`; code feature |
| `candidate-sets` | `configs/service-candidates-v1.json`, `detection-candidates-v1/v2.json`, `rca-candidates-v1/v2.json` |
| `rca` | `configs/rca-engine-v1.json` (bản ghi), `rca-engine-dev-v1.json` (config), `rca-e2-v1.json`, `rca-baselines-v1.json`, `base-manual-auto-v1.json`, `simplerca-v1.json`, `baro-v1.json`, `graph-v1.json`, `owner-map-v1.json`; 4 config ablation E5 |
| `degradation` | `configs/degradation-v1.json` |
| `evaluation` | `configs/detection-evaluation-v1.json`, `rca-evaluation-v1.json`, `rca-comparison-v1.json` |
| `workload`, `faults` | Tham số tải, `faults/manifests/fault-manifest-v2.json`, code sinh tải và tiêm lỗi |
| `environment` | `training/pyproject.toml`, `training/uv.lock` |

`aiops-training analyze` tự kiểm sha256 các config ghim trong `rca-engine-v1.json` và `rca-e2-v1.json`, lệch thì dừng mã 10 (checklist M4 mục 6).

## 8. Lệnh kiểm mốc

Chạy từ gốc repo. Kết quả ghi là kết quả trên `78e1f7f` ngày 08/12/2026.

| # | Lệnh | Kiểm gì | Kết quả |
| --- | --- | --- | --- |
| 1 | `node aiops-platform/experiments/freeze/freeze.mjs check --allow-test-runs --ledger aiops-platform/experiments/ledger.jsonl` | Code và config trùng `599f9a0` (pha B), artifact gắn commit freeze, ledger của 23 run test | `"errors": []`, `frozen_at.commit` `599f9a08…`, `test_runs` 23. Thêm 2 cảnh báo: `dataset-v1.json` đã gắn run, `dataset-v1.md` sửa sau freeze (tài liệu ghi kết quả); đều được phép. Thiếu `--load-dir`, `--models-dir` thì có thêm cảnh báo file ngoài Git vắng |
| 2 | Lệnh 1 thêm `--require-external --load-dir <thư mục load có data/> --models-dir <thư mục models>` | sha256 file ngoài Git của campaign (mục 6, cột "Trong freeze manifest") | `"errors": []` với `~/DATN/wt-frozen-final-test-v1/aiops-platform/load` và `…/training/models` |
| 3 | `git diff --name-only 599f9a0..HEAD` lọc theo năm đường dẫn của mục 2 | Không file nào ngoài đường dẫn được phép | 0 file ngoài |
| 4 | `(cd aiops-platform/training/evaluations/final-test-v1/results-freeze && python3 freeze_results.py check --hashes-only)` | Gói `final-results-v1` không đổi | `"errors": []`, 1.321 file |
| 5 | `sha256sum lms/pnpm-lock.yaml aiops-platform/training/uv.lock` | Lockfile | Trùng mục 4 |
| 6 | `docker compose --env-file docker-compose/.env.example -f docker-compose/compose.full.yaml -f aiops-platform/faults/compose.faults.yaml config --images \| sort` | Image của stack | 16 image `aiops-lms-*` và 7 image có tag trùng mục 3.1 |
| 7 | `docker image inspect --format '{{join .RepoDigests " "}}' <image>` hoặc `docker buildx imagetools inspect <image>` | Digest của image | So với mục 3.1; khác thì tag đã bị đẩy lại (ghi lại, không phải lỗi của mốc) |
| 8 | `aiops-platform/load/tools/fetch-moodle-log.sh`, rồi `moodle-to-sessions.mjs`, `build-replay-plan.mjs` như mục 6, rồi `sha256sum` | File ngoài Git sinh lại được | Trùng mục 6 |

Lệnh 1–5 không cần Docker hay mạng. Lệnh 6–7 cần Docker; `imagetools` cần mạng. Lệnh 8 cần mạng để tải zip (968 KB).

**Khi `freeze.mjs check` lỗi vì một thay đổi sau mốc đã được Bách duyệt** (mục 10), lệnh 1 trên `HEAD` không còn dùng được. Kiểm thay thế (overview tuần 22, mục rủi ro):
- chạy lệnh 1 trên commit ngay trước thay đổi (worktree riêng);
- `git diff --stat <commit đó>..HEAD` chỉ ra đúng các đường dẫn ghi trong changelog phát hành (mục 10);
- lệnh 4 trên `HEAD`.

## 9. Giới hạn của việc tái lập

- **Tag image, không phải digest.** Compose và Dockerfile ghim tag; tag có thể bị đẩy lại. Digest ở mục 3.1 là digest lúc ghi mốc (08/12/2026), không phải lúc campaign. Không có bản ghi digest của image đã dùng trong campaign. Không sửa Compose để ghim digest (đổi code sau freeze).
- **Phiên bản công cụ của campaign không được ghi lại** (mục 5). Bản gần nhất là checklist M4 một ngày trước campaign trên cùng máy, và trùng với số đo 08/12/2026.
- **Image build tại chỗ** không bảo đảm trùng từng byte khi build lại.
- **File chỉ có trên máy của Bách:** model Isolation Forest, run thô của campaign (608 MB), thư mục làm việc (1,3 GB). Mất các file này thì không chạy lại được mức 3 trên cùng dữ liệu. Gói kết quả vẫn kiểm được (mức 1), và prediction kiểm bằng `predictions-sha256.json` nếu có bản sao.
- **Chạy lại campaign không cho ra cùng dữ liệu** (thời gian thực, lập lịch container, mạng); thủ tục và config thì giữ nguyên.
- **Chưa kiểm trên máy khác hay trên Windows.** Mọi số đo ở đây từ máy của Bách (Linux, 15 GB RAM).

## 10. Luật sau mốc

1. Code, Compose, Dockerfile, config, lockfile không đổi. Điều này đã được `freeze.mjs check` cưỡng chế từ `599f9a0`.
2. **Thay đổi ngoài `docs/` sau mốc**, ví dụ lỗi chặn khi dựng từ clone sạch ở task-02, task-03:
   - do Bách quyết, không sửa ngầm;
   - ghi vào mục "Changelog phát hành" bên dưới: commit, đường dẫn, lý do, có ảnh hưởng tới kết quả final test không;
   - kết quả final test vẫn gắn với `599f9a0`;
   - từ commit đó `freeze.mjs check` trên `HEAD` lỗi vĩnh viễn; dùng cách kiểm thay thế ở mục 8.
3. Không sửa Compose hay Dockerfile để ghim digest.
4. Tag phát hành `v1.0` thuộc tuần 23 (plan v0.4, "tag final planned release") và chỉ tạo khi Bách đồng ý rõ. Tag `final-results-v1` của gói kết quả cũng chờ Bách.
5. Tài liệu này đổi khi mốc đổi (ví dụ thêm thay đổi được duyệt, đo lại digest) thì ra `system-release-baseline-v2`, không sửa số đo cũ tại chỗ. Bổ sung changelog bên dưới không cần phiên bản mới.

### Changelog phát hành

Chưa có thay đổi nào sau mốc.
