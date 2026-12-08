# Runbook tái lập v1

> **Task:** `task-02_write-reproducibility-runbook` (tuần 22).
>
> **Trạng thái:** viết và thử ngày 08/12/2026 trên clone sạch ở `e723fe3` (mục 6). Mức 1 và mức 2 đã chạy theo đúng các bước dưới đây; mức 3 chỉ mô tả.
>
> **Tài liệu liên quan:**
> - [mốc phát hành hệ thống](../architecture/system-release-baseline-v1.md): image, lockfile, phiên bản công cụ, file ngoài Git, lệnh kiểm mốc;
> - [docker-compose/README](../../../docker-compose/README.md): cổng, cấu hình, build image;
> - [experiments/README](../../../aiops-platform/experiments/README.md): runner, run spec, ledger;
> - [load/README](../../../aiops-platform/load/README.md): dữ liệu phiên Moodle;
> - [training/README](../../../aiops-platform/training/README.md): `aiops-training analyze`;
> - [experiments/freeze/README](../../../aiops-platform/experiments/freeze/README.md): thủ tục phân tích final test;
> - [gói kết quả `final-results-v1`](../../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md);
> - [checklist môi trường sạch M4](m4-clean-environment-checklist-v1.md): lần dựng từ clone sạch trước đây (01/12/2026).

Runbook này đi từ một bản clone tới kết quả, theo ba mức. Chọn mức theo việc cần làm:

| Mức | Để làm gì | Cần | Thời gian (lần thử 08/12/2026) |
| --- | --- | --- | --- |
| 1. Kiểm kết quả | Xác nhận số liệu, bảng và hình của báo cáo khớp gói kết quả đã đóng băng | Git, Python 3.12. Không cần Docker hay mạng (trừ lúc clone) | Dưới 1 phút |
| 2. Dựng hệ thống và chạy một run | Thấy toàn bộ chuỗi: testbed dưới tải, tiêm lỗi, phát hiện, RCA kèm evidence, đối chiếu ground truth | Docker, Node, pnpm, uv; khoảng 9 GB RAM trống; mạng | Khoảng 1 giờ 40 phút (build 14 phút, runner 65 phút, phân tích 18 phút) |
| 3. Chạy lại thủ tục phân tích final test | Sinh lại prediction và bảng của final test từ dữ liệu thô | Dữ liệu chỉ có trên máy Bách | Chỉ mô tả, không thử |

Mọi lệnh chạy từ gốc repo, trừ khi ghi khác. Lệnh viết cho Linux và Bash; chưa thử trên Windows (mục 5).

## 1. Mức 1: kiểm kết quả

### 1.1. Yêu cầu

- Git.
- Python 3.12 (`python3 --version`). Các script kiểm chỉ dùng thư viện chuẩn, không cần `uv sync`.

### 1.2. Các bước

```bash
git clone https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP.git datn && cd datn
git checkout <commit>              # commit main cần kiểm; lần thử dùng e723fe3
git status --short                 # phải rỗng

# 1. sha256 của toàn bộ gói kết quả, tài liệu tham chiếu, script kiểm bảng và dòng ledger của run test
(cd aiops-platform/training/evaluations/final-test-v1/results-freeze && python3 freeze_results.py check --hashes-only)

# 2. Bảng trong các báo cáo khớp output đã đóng băng
ARCH="$PWD/docs/processed/architecture"
FT=aiops-platform/training/evaluations/final-test-v1
(cd $FT/report && python3 render.py check "$ARCH"/final-test-{detection-report,rca-report,robustness-ablation-report,findings}-v1.md)
(cd $FT/report && python3 render.py verify)
(cd $FT/case-study-c6 && python3 collect.py --verify)
(cd $FT/error-analysis && python3 c3_tables.py --check "$ARCH/final-test-error-analysis-c3-v1.md")
(cd $FT/error-analysis && python3 c246_tables.py --check "$ARCH/final-test-error-analysis-c2-c4-c6-v1.md")
```

Đường dẫn tài liệu phải là đường dẫn tuyệt đối (`$PWD/…`) vì mỗi lệnh chạy trong thư mục script của nó.

### 1.3. Kết quả kỳ vọng

| Lệnh | Kết quả đúng | Khi sai |
| --- | --- | --- |
| `freeze_results.py check --hashes-only` | `"files": 1321`, `"errors": []`, thoát 0 | Mỗi lỗi ghi file lệch, thiếu hoặc thừa. File của gói bị đổi thì phải có phiên bản gói mới (luật ở README của gói) |
| `render.py check` | `check: 4 tài liệu, 0 lỗi` | In ô bảng lệch |
| `render.py verify` | `verify: 1388 ô đọc lại khớp nguồn, 588 ô ghép/tổng hợp` | In ô không khớp nguồn |
| `collect.py --verify` | `10 file chép, 3 incident record đã commit, 0 lỗi` | |
| `c3_tables.py --check` | `{"tables": 8, "problems": []}` | |
| `c246_tables.py --check` | `{"tables": 14, "problems": []}` | |

**Lệnh không chạy được ở mức 1:** bảng của báo cáo runtime (`runtime/summarize.py --check`) đọc thư mục làm việc của thủ tục phân tích (`--work`, 1,3 GB, ngoài Git). Thiếu thư mục đó thì lệnh báo `FileNotFoundError` ở `<work>/runs/…/run-manifest.json`. Trên máy có thư mục làm việc, chạy toàn bộ bằng một lệnh:

```bash
(cd aiops-platform/training/evaluations/final-test-v1/results-freeze && python3 freeze_results.py check --work ~/DATN/final-analysis-v1/work)
```

## 2. Mức 2: dựng hệ thống và chạy một run pilot

Mức này dựng toàn bộ stack (11 runtime LMS, hạ tầng, observability, lớp tiêm lỗi), chạy một run pilot có tải và lỗi, rồi chạy pipeline phân tích tới RCA. Run pilot không thuộc dataset của final test và không đổi kết quả nào.

### 2.1. Yêu cầu máy

| Mục | Yêu cầu | Kiểm bằng |
| --- | --- | --- |
| Hệ điều hành | Linux (đã thử Ubuntu, kernel 7.0); Docker chạy không cần `sudo` | `docker ps` |
| Docker | Engine và Compose v2 có `up --wait`; đã thử Docker 29.10.1, Compose v5.3.0 | `docker --version`, `docker compose version` |
| RAM | Runner từ chối khi `available` dưới 4.000 MB; stack đầy đủ cần khoảng 8 GB cho Docker. Lần thử có 8,4 GB trống | `free -h` |
| Đĩa | Runner từ chối khi trống dưới 5.000 MB. 23 image của stack cộng lại khoảng 14 GB (`docker compose images`, lớp dùng chung tính lặp); mỗi run thêm khoảng 18 MB run thô và 6 MB kết quả phân tích; build `--no-cache` thêm vào build cache của Docker | `df -h` |
| Cổng trống | LMS `3000`–`3007`, `3009`–`3011`, `3018`; hạ tầng `5432`, `5672`, `15672`, `9000`, `9001`, `1025`, `8025`; observability `3008`, `3100`, `3200`, `4317`, `4318`, `9090`; lớp fault `8474`, `18081`. k6 luôn gọi gateway ở `127.0.0.1:3000` | `ss -ltn` |
| Node | Node 22 trên máy (repo ghim 22.13.1 bằng `lms/.nvmrc`; lần thử và campaign dùng 22.22.0) | `node --version` |
| pnpm | 11.19.0 qua Corepack (`corepack enable`; trong `lms/` Corepack tự chọn đúng phiên bản) | `(cd lms && pnpm --version)` |
| uv, Python | uv 0.12.5, Python 3.12 | `uv --version`, `python3 --version` |
| Mạng | Kéo image, tải log Moodle (968 KB từ Zenodo), cài dependency | |

Dừng dịch vụ khác đang chiếm cổng hay RAM trước khi chạy (trên máy dùng chung, hỏi chủ máy trước).

### 2.2. Clone, cấu hình, dependency

```bash
git clone https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP.git datn && cd datn
git checkout <commit>
git status --short                                         # phải rỗng
cp docker-compose/.env.example docker-compose/.env           # không sửa
(cd lms && pnpm install --frozen-lockfile)                   # seeder cần `pg`
(cd aiops-platform/training && uv sync --frozen --group baro) # nhóm baro: RCAEval cho baseline BARO
```

### 2.3. Dữ liệu ngoài Git

Run pilot `normal-mixed` không chỉ định `plan` dùng kế hoạch phiên mặc định `aiops-platform/load/data/plans/moodle-normal-mixed-k4-v1.json`. Kế hoạch này sinh lại được từ log Moodle công khai:

```bash
aiops-platform/load/tools/fetch-moodle-log.sh             # tải zip từ Zenodo, kiểm md5 + sha256, giải nén
node aiops-platform/load/tools/moodle-to-sessions.mjs      # → load/data/sessions/
node aiops-platform/load/tools/build-replay-plan.mjs --source moodle --profile normal-mixed --k 4
sha256sum aiops-platform/load/data/plans/moodle-normal-mixed-k4-v1.json
# 471ef74a84b9a955b64fb2218871269f8e37582c651fe2c59d29de301621515e
```

`load/data/` bị gitignore; `git status --short` vẫn rỗng. Mức 2 không cần model Isolation Forest ([mốc phát hành](../architecture/system-release-baseline-v1.md) mục 6).

### 2.4. Build image

Runner tự `up --build` khi reset stack, nhưng trên máy chưa có cache, build song song 16 image dễ hết RAM. Build trước, tuần tự:

```bash
for service in gateway identity course media notification ai scheduler \
  media-worker notification-worker ai-worker scheduler-worker \
  otel-collector prometheus tempo loki grafana; do
  docker compose --env-file docker-compose/.env -f docker-compose/compose.full.yaml build --no-cache "$service" \
    > "$HOME/build-$service.log" 2>&1 || echo "LỖI build $service"
done
```

Log ghi ra ngoài clone (mục 2.5 giải thích vì sao). Lần thử: 16 image trong 14 phút 21 giây; mỗi image LMS 56–84 giây, mỗi image observability 6–7 giây.

### 2.5. Spec của run, đặt ngoài clone

**Mọi file chưa theo dõi (spec, log, ghi chú) đặt ngoài clone.** File chưa theo dõi trong clone làm runner ghi `code_dirty: true` vào ledger, và làm `freeze.mjs check` lỗi. Demo M4 bị đúng lỗi này vì log ghi ở gốc clone.

Spec trong `aiops-platform/experiments/specs/m4-demo/` **không chạy lại được nguyên trạng**: `run_id` của chúng đã có trong `ledger.jsonl`, và runner từ chối `run_id` đã dùng. Chép một spec ra ngoài clone và bỏ trường `run_id`; runner tự sinh `pilot-<case>-<profile>-s<seed>-<UTC>`:

```bash
mkdir -p ~/datn-run
cat > ~/datn-run/pilot-c2.json <<'EOF'
{
  "schema": "run-spec.v1",
  "split": "pilot",
  "repeat_index": 0,
  "workload": { "profile": "normal-mixed", "seed": 41 },
  "fault": { "case": "C2", "align_peak": false },
  "notes": "Run pilot theo runbook tái lập. Không thuộc dataset."
}
EOF
```

Quy tắc:
- `split` phải là `pilot`, `workload.seed` trong khoảng 1–999. Run `split: test` làm `freeze.mjs check --allow-test-runs` lỗi.
- `fault.case` là `C2`, `C3`, `C4` hoặc `C6`; `null` là run không lỗi. Lịch lỗi theo `fault-manifest-v2`.
- Nếu đặt `run_id` tường minh thì phải khớp `^[a-z0-9][a-z0-9-]{2,95}$` và không bắt đầu bằng `test-`.

### 2.6. Chạy

Ba bước, chạy tuần tự, mỗi lúc một run. Runner chạy khoảng 65 phút, phân tích thêm khoảng 18 phút, nên chạy trong `systemd-run --user`, `tmux` hoặc `setsid`, log ra ngoài clone:

```bash
cat > ~/datn-run/run.sh <<'EOF'
#!/usr/bin/env bash
set -uo pipefail
cd "$HOME/datn"                                  # gốc clone
spec="$HOME/datn-run/pilot-c2.json"
before=$(wc -l < aiops-platform/experiments/ledger.jsonl)
node aiops-platform/experiments/run-experiment.mjs "$spec" --compose-env-file docker-compose/.env --confirm-reset aiops-lms
echo "== runner exit $?"
# run_id mà runner sinh: dòng đầu tiên runner thêm vào ledger
run_id=$(tail -n +$((before + 1)) aiops-platform/experiments/ledger.jsonl \
  | python3 -c "import json,sys; print(json.loads(sys.stdin.readline())['run_id'])")
echo "== run_id $run_id"
node aiops-platform/experiments/verify-raw-ground-truth.mjs "aiops-platform/experiments/runs/$run_id"
echo "== verify exit $?"
(cd aiops-platform/training && uv run aiops-training analyze \
  --k6-summary "../experiments/runs/$run_id/workload/k6-summary.json" \
  --with-baselines --out-root results/pipeline --analysis-id runbook)
echo "== analyze exit $?"
EOF
chmod +x ~/datn-run/run.sh
systemd-run --user --unit=datn-run --collect -p Environment="PATH=$PATH" \
  -p StandardOutput=file:$HOME/datn-run/run.log -p StandardError=file:$HOME/datn-run/run.log ~/datn-run/run.sh
```

`systemd-run` không mang theo `PATH` của shell; thiếu `-p Environment="PATH=$PATH"` thì báo `node: command not found` (gặp ở lần thử). Theo dõi bằng `tail -f ~/datn-run/run.log` và `systemctl --user is-active datn-run`.

Runner tự làm: kiểm RAM, đĩa, `run_id`; `down --volumes` rồi `up --build --wait` stack đầy đủ cộng lớp fault (project `aiops-lms`, `--confirm-reset` phải khớp); nạp dữ liệu seed; chạy tải k6 và lịch lỗi; gỡ lỗi; export telemetry; quality report; ground truth; feature. Chi tiết từng bước ở [experiments/README](../../../aiops-platform/experiments/README.md).

### 2.7. Kiểm run và đọc kết quả

Log phải có đủ ba dòng `exit 0`:

```bash
grep '^== ' ~/datn-run/run.log
# == runner exit 0 / == run_id pilot-... / == verify exit 0 / == analyze exit 0
```

Rồi kiểm theo thứ tự (chạy ở gốc clone, `R` là `run_id` trong log):

```bash
R=pilot-c2-normal-mixed-s41-...
RUN=aiops-platform/experiments/runs/$R
python3 -c "import json; m=json.load(open('$RUN/run-manifest.json')); print(m['status'], m['gates'])"
# completed {'execution': {'result': 'pass', ...}, 'data_quality': 'pass', 'ground_truth': 'valid'}
python3 -c "import json; print(json.load(open('$RUN/raw-verification.json'))['pass'])"            # True
python3 -c "import json; q=json.load(open('$RUN/telemetry/quality-report.json')); print(q['overall_status'])"  # pass
python3 -c "import json; g=json.load(open('$RUN/ground-truth.json')); print(g['root_cause_service'], g['fault_target'])"
cat aiops-platform/training/results/pipeline/$R/runbook/summary.md
git status --short   # chỉ còn ' M aiops-platform/experiments/ledger.jsonl'
```

| File | Ý nghĩa |
| --- | --- |
| `run-manifest.json` | `status` phải `completed`; ba cổng: execution `pass`, data_quality `pass`, ground_truth `valid`. Cổng nào khác thì run không dùng được |
| `raw-verification.json` | Kiểm độc lập ground truth so với log tiêm lỗi và telemetry thô: thời điểm bắt đầu, kết thúc lỗi; root cause khớp lịch lỗi và manifest; Prometheus và Tempo thấy thành phần bị lỗi chậm đi trong cửa sổ lỗi |
| `telemetry/quality-report.json` | `overall_status` phải `pass`; metrics, traces, logs đều `available`; kiểm định danh, trùng lặp và độ phủ từng modality |
| `ground-truth.json` | `root_cause_service` là đáp án; `fault_target` là thành phần bị tiêm lỗi |
| `results/pipeline/<run_id>/runbook/summary.md` | Mỗi incident: top 3 của RCA engine kèm bằng chứng, và hạng 1 của từng phương pháp so sánh |

**Smoke check: cả 11 runtime có telemetry.** Runner đã `up --wait` (mọi container healthy) trước khi chạy tải. Kiểm thêm từng modality có đủ runtime:

```bash
(cd aiops-platform/training && uv run --frozen python -c "
import pandas as pd
for m in ['metrics', 'spans', 'logs']:
    d = pd.read_parquet('../experiments/runs/$R/telemetry/' + m + '.parquet')
    print(m, len(d), d['service_name'].nunique(), sorted(d['service_name'].unique()))")
```

Kỳ vọng: `metrics` và `spans` có 11 runtime; `logs` có 7 (`gateway` và 6 service API). 4 worker không ghi log khi xử lý command, nên chỉ có access log của probe, và export đã lọc phần đó ([explanations-v2/05](../explanations-v2/05-observability.md) mục 3.5). `quality-report.json` ghi `metrics_quality.covered_runtimes: 11`. Lần thử: 1.870.529 dòng metric, 82.087 span, 28.508 log; tỷ lệ log nối được trace 1,0.

Run đúng khi hạng 1 của `rca-engine` trùng `root_cause_service`. Một run pilot chỉ là bằng chứng hệ thống chạy được; nó không thuộc dataset và không đổi kết quả final test.

### 2.8. Dọn dẹp

```bash
docker compose --env-file docker-compose/.env -p aiops-lms \
  -f docker-compose/compose.full.yaml -f aiops-platform/faults/compose.faults.yaml down --volumes
```

- Runner đã thêm hai dòng vào `aiops-platform/experiments/ledger.jsonl` của clone. Không commit dòng đó; muốn clone sạch lại thì `git checkout -- aiops-platform/experiments/ledger.jsonl`.
- `aiops-platform/experiments/runs/` và `aiops-platform/training/results/` bị gitignore; xóa khi không cần.
- **Không chạy** `specs/m4-demo/run-demo.sh` (spec đã dùng `run_id`) hay `specs/m4-demo/evaluate-demo.sh` (ghi đè `aiops-platform/training/evaluations/m4-demo-v1/` đã commit).

## 3. Mức 3: chạy lại thủ tục phân tích final test (chỉ mô tả)

Thủ tục đã đăng ký ở [`experiments/freeze/README.md`](../../../aiops-platform/experiments/freeze/README.md), mục "Phân tích (task-06)", và [bản đăng ký trước](../architecture/final-test-preregistration-v1.md) mục 1.3. Runbook không thử mức này.

Cần:
- **Checkout đúng commit freeze `599f9a0`.** `final-analysis.sh` dừng (mã 3) khi `HEAD` khác commit freeze.
- `(cd aiops-platform/training && uv sync --frozen --group baro)`.
- **File ngoài Git của freeze manifest** trong `aiops-platform/load/data` và `aiops-platform/training/models` của checkout: file phiên, 4 kế hoạch phiên test (sinh lại được, mục 2.3 và mốc phát hành mục 6), model Isolation Forest (chỉ có trên máy Bách). `final-analysis.sh` chạy `freeze.mjs check --allow-test-runs --require-external` và dừng nếu thiếu.
- **Run thô** của 23 run test (608 MB) và 10 run train, validation của dataset-v1 (khoảng 270 MB). Chỉ có trên máy Bách.
- `dataset-v1.json` và `ledger.jsonl` của `main` chép vào working tree của checkout freeze.

Rồi chạy `final-analysis.sh` theo thứ tự `prepare` (mỗi run), `rca-runs`, `evaluate`. Driver đã dùng ở `final-test-v1/analysis/driver.sh`. Prediction sinh ra kiểm bằng `final-test-v1/pipeline/predictions-sha256.json`.

**Chạy lại campaign** (sinh run thô mới) là việc nhiều giờ, và không cho ra cùng dữ liệu (thời gian thực, lập lịch container, mạng). Thủ tục và config thì giữ nguyên.

## 4. Xử lý sự cố

| Triệu chứng | Nguyên nhân | Xử lý |
| --- | --- | --- |
| Runner báo `run_id … đã dùng` | Chạy lại spec có `run_id` cố định (ví dụ `specs/m4-demo/`) | Bỏ `run_id` khỏi spec (mục 2.5) |
| Ledger ghi `code_dirty: true` | Có file chưa theo dõi trong clone (log, spec) | Đặt mọi file ngoài clone; kiểm `git status --short` rỗng trước khi chạy |
| `node: command not found` khi chạy bằng `systemd-run` | `systemd-run` không mang `PATH` | Thêm `-p Environment="PATH=$PATH"` |
| Runner từ chối vì RAM hoặc đĩa | `available` < 4.000 MB hoặc đĩa trống < 5.000 MB | Đóng ứng dụng khác; không hạ ngưỡng |
| Build lỗi `cannot allocate memory` | Build song song nhiều image | Build tuần tự (mục 2.4); hoặc `COMPOSE_PARALLEL_LIMIT=1` |
| Cổng bị chiếm, `up --wait` lỗi | Dịch vụ khác dùng cổng (lần dựng M4: dev server ở cổng 3000) | Dừng dịch vụ đó; k6 luôn gọi `127.0.0.1:3000` nên không đổi được cổng gateway |
| Volume cũ, migrate lỗi | Volume của project `aiops-lms` từ phiên bản cũ | Runner đã `down --volumes` khi reset; chạy tay thì thêm `--volumes` |
| Tempo bị OOM-kill khi tự truy vấn nhiều trace | Tempo giới hạn 512 MiB | Truy vấn tuần tự, giới hạn số trace |
| Export trace thiếu lát cuối hay lỗi tìm kiếm | Lỗi export có hệ thống | Runner tự kiểm và export lại một lần (`trace-recheck`, chờ 600 s); xem `run-manifest.json` |
| k6 thoát mã 99 ở run C6 | Threshold của k6 vượt khi `identity` bị pause | Bình thường với C6; runner vẫn `completed` |
| `analyze` thoát mã 10 | sha256 của config ghim lệch | Không sửa config; kiểm checkout đúng commit |

## 5. Chưa kiểm

- Chạy trên Windows hoặc macOS.
- Chạy trên máy khác máy của Bách. Lần thử dùng cùng máy, nên cache của Docker (image nền), pnpm và uv đã có sẵn; thời gian kéo image và cài dependency trên máy mới sẽ dài hơn.
- Mức 3.

## 6. Nhật ký lần thử (08/12/2026)

Clone mới từ `main` tại `e723fe3` vào `~/DATN/runbook-clean-20261208`, cùng máy với campaign (cache Docker, pnpm, uv có sẵn). Mọi log và spec đặt ngoài clone.

| Bước | Kết quả | Thời gian |
| --- | --- | --- |
| Mức 1, toàn bộ lệnh mục 1 | Đạt; `freeze_results check --hashes-only` 1.321 file, 0 lỗi; `git status` rỗng | dưới 1 phút |
| Clone, `pnpm install --frozen-lockfile`, `uv sync --frozen --group baro` | Đạt (cache ấm) | 6 s, 2 s, 0 s |
| Tải log Moodle, sinh phiên và kế hoạch | sha256 kế hoạch khớp `471ef74a…` | 4 s |
| Build tuần tự 16 image `--no-cache` | Cả 16 thoát 0 | 14 phút 21 giây |
| Lần chạy đầu bằng `systemd-run` | Lỗi `node: command not found` (thiếu `PATH`); không chạy gì, ledger không đổi | |
| Runner, spec pilot C2 seed 41 | `pilot-c2-normal-mixed-s41-20261208t045200z`, `completed`, ba cổng đạt; ledger thêm 2 dòng (`run.started`, `run.finished`) | 64 phút 49 giây |
| `verify-raw-ground-truth` | `pass: true` | dưới 1 s |
| `analyze --with-baselines` | Thoát 0; 1 incident, phát hiện lúc 05:11:55Z, triệu chứng `course` | 18 phút 23 giây |
| Đối chiếu | Ground truth `root_cause_service = course` (lỗi `dependency_latency` ở `course-postgres`). RCA engine hạng 1 `course` (điểm 0,767, cơ chế `dependency_latency`); 7 phương pháp so sánh cũng hạng 1 `course` | |
| Dọn dẹp `down --volumes` | Không còn container; `git status` chỉ còn `ledger.jsonl` | 13 s |

RAM trống trước run khoảng 8,4–8,7 GB. Một run C2 dễ: mọi phương pháp đều đúng, nên lần thử chỉ chứng minh hệ thống chạy được từ đầu tới cuối, không nói gì thêm về độ chính xác.
