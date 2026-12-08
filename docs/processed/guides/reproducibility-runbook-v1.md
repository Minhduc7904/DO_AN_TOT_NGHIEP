# Runbook tái lập v1

> **Task:** `task-02_write-reproducibility-runbook` (tuần 22).
>
> **Trạng thái:** viết và thử ngày 08/12/2026 trên clone sạch ở `e723fe3` (mục 6). Mức 1 chạy đúng các lệnh dưới đây. Mức 2 chạy theo các bước dưới đây; script `run.sh` ở mục 2.6 đã sửa sau lần thử (khác biệt ở mục 6); bản công bố chạy trọn vẹn lần đầu cùng ngày ở task-03 (mục 6, cập nhật). Mức 3 chỉ mô tả.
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
| 2. Dựng hệ thống và chạy một run | Thấy toàn bộ chuỗi: testbed dưới tải, tiêm lỗi, phát hiện, RCA kèm evidence, đối chiếu ground truth | Docker, Node, pnpm, uv; khoảng 8 GB RAM trống; mạng | Khoảng 1 giờ 40 phút (build 14 phút, runner 65 phút, phân tích 18 phút; thêm khoảng 10 phút nếu runner phải export lại trace) |
| 3. Chạy lại thủ tục phân tích final test | Sinh lại prediction và bảng của final test từ dữ liệu thô | Dữ liệu chỉ có trên máy Bách | Chỉ mô tả, không thử |

Mọi lệnh chạy từ gốc repo, trừ khi ghi khác. Lệnh viết cho Linux và Bash; chưa thử trên Windows (mục 5).

## 1. Mức 1: kiểm kết quả

### 1.1. Yêu cầu

- Git.
- Python 3.12 (`python3 --version`). Các script kiểm chỉ dùng thư viện chuẩn, không cần `uv sync`.

### 1.2. Các bước

```bash
cd ~ && git clone https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP.git datn && cd datn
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

**Luôn giữ cờ kiểm** (`check`, `verify`, `--verify`, `--check`). Thiếu cờ, `render.py`, `collect.py`, `c3_tables.py` và `c246_tables.py` ghi lại output, đè lên file đã đóng băng trong gói `final-results-v1` (ví dụ `error-analysis/out/c3-tables.md`, `case-study-c6/files-sha256.json`).

### 1.3. Kết quả kỳ vọng

| Lệnh | Kết quả đúng | Khi sai |
| --- | --- | --- |
| `freeze_results.py check --hashes-only` | `"files": 1321`, `"errors": []`, thoát 0 | Mỗi lỗi ghi file lệch, thiếu hoặc thừa. File của gói bị đổi thì phải có phiên bản gói mới (luật ở README của gói) |
| `render.py check` | `check: 4 tài liệu, 0 lỗi` | In ô bảng lệch, thoát khác 0 |
| `render.py verify` | `verify: 1388 ô đọc lại khớp nguồn, 588 ô ghép/tổng hợp` | In ô không khớp nguồn, thoát khác 0 |
| `collect.py --verify` | `10 file chép, 3 incident record đã commit, 0 lỗi` | Số lỗi khác 0, thoát khác 0 |
| `c3_tables.py --check` | `{"tables": 8, "problems": []}` | `problems` không rỗng, thoát khác 0 |
| `c246_tables.py --check` | `{"tables": 14, "problems": []}` | `problems` không rỗng, thoát khác 0 |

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
| RAM | Runner từ chối khi `available` dưới 4.000 MB; stack đầy đủ cần khoảng 8 GB cho Docker. Lần thử: `available` 8.425 MB | `free -h` |
| Đĩa | Runner từ chối khi trống dưới 5.000 MB. 23 image của stack cộng lại khoảng 14 GB (`docker compose images`, lớp dùng chung tính lặp); mỗi run thêm khoảng 18 MB run thô và 6 MB kết quả phân tích; build `--no-cache` thêm vào build cache của Docker | `df -h` |
| Cổng trống | LMS `3000`, `3001`, `3003`–`3007`, `3009`–`3011`, `3018`; hạ tầng `5432`, `5672`, `15672`, `9000`, `9001`, `1025`, `8025`; observability `3008`, `3100`, `3200`, `4317`, `4318`, `9090`; lớp fault `8474`, `18081`. k6 luôn gọi gateway ở `127.0.0.1:3000` | `ss -ltn` |
| Node | Node 22 trên máy (repo ghim 22.13.1 bằng `lms/.nvmrc`; M4 (01/12/2026) và lần thử dùng 22.22.0; lúc campaign không có bản ghi) | `node --version` |
| pnpm | 11.19.0 qua Corepack (`corepack enable`; trong `lms/` Corepack tự chọn đúng phiên bản) | `(cd lms && pnpm --version)` |
| uv, Python | uv 0.12.5, Python 3.12 (lần thử 3.12.3) | `uv --version`, `python3 --version` |
| Mạng | Kéo image, tải log Moodle (968 KB từ Zenodo), cài dependency | |

Dừng dịch vụ khác đang chiếm cổng hay RAM trước khi chạy (trên máy dùng chung, hỏi chủ máy trước).

**Cảnh báo volume.** Runner (`--confirm-reset aiops-lms`) và lệnh dọn dẹp mục 2.8 chạy `down --volumes` trên project `aiops-lms`: mọi volume `aiops-lms_*` trên máy bị xóa, kể cả của clone hay worktree khác. Máy có stack `aiops-lms` cần giữ thì dừng ở đây và hỏi chủ máy.

### 2.2. Clone, cấu hình, dependency

Dùng lại clone `~/datn` của mức 1 nếu đã có (thay dòng `git clone` bằng `cd ~/datn`). Script ở mục 2.6 giả định clone ở `~/datn`.

```bash
cd ~ && git clone https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP.git datn && cd datn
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
mkdir -p ~/datn-run
for service in gateway identity course media notification ai scheduler \
  media-worker notification-worker ai-worker scheduler-worker \
  otel-collector prometheus tempo loki grafana; do
  docker compose --env-file docker-compose/.env -f docker-compose/compose.full.yaml build --no-cache "$service" \
    > "$HOME/datn-run/build-$service.log" 2>&1 || echo "LỖI build $service"
done
```

Log ghi ra ngoài clone (mục 2.5 giải thích vì sao). Lần thử: 16 image trong 14 phút 21 giây; mỗi image LMS 56–84 giây, mỗi image observability 6–8 giây.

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
- `fault.case` là `C2`, `C3`, `C4` hoặc `C6`; `null` là run không lỗi. Lịch lỗi theo `fault-manifest-v2`. Mục 2.6–2.7 viết cho run có lỗi; với run không lỗi, bước `verify-raw-ground-truth` và phần đối chiếu `root_cause_service` chưa được thử.
- Nếu đặt `run_id` tường minh thì phải khớp `^[a-z0-9][a-z0-9-]{2,95}$` và không bắt đầu bằng `test-`.

### 2.6. Chạy

Ba bước, chạy tuần tự, mỗi lúc một run. Runner chạy khoảng 65 phút (thêm khoảng 10 phút nếu phải export lại trace), phân tích thêm khoảng 18 phút, nên chạy trong `systemd-run --user`, `tmux` hoặc `setsid`, log ra ngoài clone:

```bash
cat > ~/datn-run/run.sh <<'EOF'
#!/usr/bin/env bash
set -uo pipefail
CLONE="$HOME/datn"                               # gốc clone (mục 2.2); sửa nếu clone ở chỗ khác
SPEC="$HOME/datn-run/pilot-c2.json"
cd "$CLONE" || exit 1
before=$(wc -l < aiops-platform/experiments/ledger.jsonl)
echo "== start $(date -u +%FT%TZ)"; free -m | sed -n 2p
node aiops-platform/experiments/run-experiment.mjs "$SPEC" --compose-env-file docker-compose/.env --confirm-reset aiops-lms
rc=$?; echo "== runner exit $rc $(date -u +%FT%TZ)"
[[ $rc == 0 ]] || exit 1
# run_id mà runner sinh: dòng đầu tiên runner thêm vào ledger
run_id=$(tail -n +$((before + 1)) aiops-platform/experiments/ledger.jsonl \
  | python3 -c "import json,sys; ids=[json.loads(l)['run_id'] for l in sys.stdin if l.strip()]; print(ids[0] if ids else '')")
[[ $run_id == pilot-* ]] || { echo "== không thấy run pilot mới trong ledger"; exit 1; }
echo "== run_id $run_id"
node aiops-platform/experiments/verify-raw-ground-truth.mjs "aiops-platform/experiments/runs/$run_id"
echo "== verify exit $? $(date -u +%FT%TZ)"
(cd aiops-platform/training && uv run --frozen aiops-training analyze \
  --k6-summary "../experiments/runs/$run_id/workload/k6-summary.json" \
  --with-baselines --out-root results/pipeline --analysis-id runbook)
echo "== analyze exit $? $(date -u +%FT%TZ)"
EOF
chmod +x ~/datn-run/run.sh
rm -f ~/datn-run/run.log
systemd-run --user --unit=datn-run --collect -p Environment="PATH=$PATH" \
  -p StandardOutput=append:$HOME/datn-run/run.log ~/datn-run/run.sh
```

- `systemd-run` không mang theo `PATH` của shell; thiếu `-p Environment="PATH=$PATH"` thì báo `node: command not found` (gặp ở lần thử). stderr mặc định đi cùng stdout vào `run.log`.
- Theo dõi bằng `tail -f ~/datn-run/run.log` và `systemctl --user is-active datn-run`. Unit `--user` có thể dừng khi đăng xuất nếu chưa bật linger (`loginctl enable-linger`); giữ phiên đăng nhập trong lúc chạy.
- Guard sau runner dừng script khi runner lỗi hoặc ledger không có run pilot mới. Runner thoát khác 0: đọc dòng JSON runner in ra trong `run.log` (có `run_id`, `error`), xem `runs/<run_id>/runner.log` và trường `error` của `run-manifest.json`; dọn dẹp theo mục 2.8 rồi chạy lại (runner tự sinh `run_id` mới). Bản script trước của lần thử không có guard và đã lấy nhầm `run_id` của một run test (dòng cuối ledger).
- **`verify-raw-ground-truth` và `analyze --k6-summary` truy vấn thẳng Prometheus, Tempo, Loki của stack vừa chạy run** (runner để stack chạy sau khi xong). Phải chạy trước khi dọn dẹp (mục 2.8) hay trước run sau. Muốn phân tích lại sau khi dọn, dùng telemetry đã export: `analyze --telemetry ../experiments/runs/$R/telemetry` với `--analysis-id` mới.

Runner tự làm: kiểm RAM, đĩa, `run_id`; `down --volumes` rồi `up --build --wait` stack đầy đủ cộng lớp fault (project `aiops-lms`, `--confirm-reset` phải khớp); nạp dữ liệu seed; chạy tải k6 và lịch lỗi; gỡ lỗi; export telemetry; quality report; ground truth; feature. Chi tiết từng bước ở [experiments/README](../../../aiops-platform/experiments/README.md).

### 2.7. Kiểm run và đọc kết quả

Log phải có đủ ba dòng `exit 0`:

```bash
grep '^== ' ~/datn-run/run.log
# == runner exit 0 … / == run_id pilot-… / == verify exit 0 … / == analyze exit 0 …
```

Rồi kiểm theo thứ tự, ở gốc clone:

```bash
R=$(sed -n 's/^== run_id //p' ~/datn-run/run.log)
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

RCA đúng khi hạng 1 của `rca-engine` trùng `root_cause_service`. Một run pilot chỉ là bằng chứng hệ thống chạy được; nó không thuộc dataset và không đổi kết quả final test.

### 2.8. Dọn dẹp

```bash
docker compose --env-file docker-compose/.env -p aiops-lms \
  -f docker-compose/compose.full.yaml -f aiops-platform/faults/compose.faults.yaml down --volumes
```

- Runner đã thêm hai dòng vào `aiops-platform/experiments/ledger.jsonl` của clone. Không commit dòng đó; muốn clone sạch lại thì `git checkout -- aiops-platform/experiments/ledger.jsonl`.
- Tùy chọn, kiểm clone vẫn hợp lệ với freeze: `node aiops-platform/experiments/freeze/freeze.mjs check --allow-test-runs` phải ra `"errors": []` (chỉ có cảnh báo thiếu file ngoài Git). Lần thử: đạt, `test_runs: 23`.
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

Rồi:
1. `final-test-v1/analysis/setup.sh <checkout freeze> <thư mục run train/validation> <base mới>`: dựng `<base>/test-run-ids.txt`, `<base>/runs` (symlink tới 32 run) và `<base>/leak-runs`. `<base>` ứng với `B` của `driver.sh`; thư mục làm việc của phân tích là `<base>/work`.
2. Chạy `final-analysis.sh` theo thứ tự `prepare` (mỗi run), `rca-runs`, `evaluate`. Driver đã dùng ở `final-test-v1/analysis/driver.sh`.
3. Prediction sinh ra kiểm bằng `final-test-v1/pipeline/predictions-sha256.json`.

**Không chạy `driver.sh` nguyên trạng.** Script ghi cứng `B=$HOME/DATN/final-analysis-v1` (thư mục làm việc mà `freeze_results.py check --work` dựa vào) và `F=$HOME/DATN/wt-frozen-final-test-v1` (worktree freeze; `evaluate` ghi vào `$F/…/evaluations/final-test-v1`). Chép script ra ngoài và đổi `B`, `F` sang thư mục mới trước khi chạy.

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
| Tempo bị OOM-kill khi tự truy vấn nhiều trace | Tempo giới hạn 1536 MiB (`observability/compose.yaml`; 512 MiB và 1 GiB từng bị OOM-kill lúc export) | Truy vấn tuần tự, giới hạn số trace |
| Export trace thiếu lát cuối hay lỗi tìm kiếm | Lỗi export có hệ thống | Runner tự kiểm và export lại một lần (`trace-recheck`, chờ 600 s); xem `run-manifest.json` |
| k6 thoát mã 99 | Threshold của k6 vượt khi lỗi làm request chậm hoặc lỗi nhiều (campaign test: cả 4 run C6 và 1 run C2 `healthy-spike`) | Runner chấp nhận mã 99 với mọi run; run vẫn `completed` |
| `analyze` thoát mã 10 | Bước `input` lỗi: thư mục `--analysis-id` đã tồn tại; file đầu vào thiếu hoặc lệch sha256; config ghim lệch sha256 | Đọc stderr. Chạy lại thì đổi `--analysis-id`; config lệch thì không sửa config, kiểm checkout đúng commit |

## 5. Chưa kiểm

- Chạy trên Windows hoặc macOS.
- Chạy trên máy khác máy của Bách. Lần thử dùng cùng máy, nên cache của Docker (image nền), pnpm và uv đã có sẵn; thời gian kéo image và cài dependency trên máy mới sẽ dài hơn.
- Mức 3.

## 6. Nhật ký lần thử (08/12/2026)

Clone mới từ `main` tại `e723fe3` vào `~/DATN/runbook-clean-20261208`, cùng máy với campaign (cache Docker, pnpm, uv có sẵn). Spec, script và log đặt ở `~/DATN/runbook-work/`, ngoài clone.

Phiên bản: Ubuntu, kernel 7.0; Docker 29.10.1; Compose v5.3.0; Node 22.22.0; pnpm 11.19.0; uv 0.12.5; Python 3.12.3.

| Bước | Kết quả | Thời gian |
| --- | --- | --- |
| Mức 1, toàn bộ lệnh mục 1 | Đạt; `freeze_results check --hashes-only` 1.321 file, 0 lỗi; `git status` rỗng | dưới 1 phút |
| Clone, `pnpm install --frozen-lockfile`, `uv sync --frozen --group baro` | Đạt (cache ấm) | 6 s, 2 s, 0 s |
| Tải log Moodle, sinh phiên và kế hoạch | sha256 kế hoạch khớp `471ef74a…` | 4 s |
| Build tuần tự 16 image `--no-cache` | Cả 16 thoát 0 | 14 phút 21 giây |
| Lần chạy đầu bằng `systemd-run` | Lỗi `node: command not found` (thiếu `PATH`); runner không chạy, ledger không đổi. Script lúc đó lấy `run_id` từ dòng cuối ledger nên lấy nhầm `run_id` của một run test; không bước nào chạy được trên run đó | |
| Runner, spec pilot C2 seed 41 | `pilot-c2-normal-mixed-s41-20261208t045200z`, `completed`, ba cổng đạt; ledger thêm 2 dòng (`run.started`, `run.finished`) | 64 phút 49 giây |
| `verify-raw-ground-truth` | `pass: true` | dưới 1 s |
| `analyze --with-baselines` | Thoát 0; 1 incident, phát hiện lúc 05:11:55Z, triệu chứng `course` | 18 phút 23 giây |
| Đối chiếu | Ground truth `root_cause_service = course` (lỗi `dependency_latency` ở `course-postgres`). RCA engine hạng 1 `course` (điểm 0,767, cơ chế `dependency_latency`); 7 phương pháp so sánh cũng hạng 1 `course` | |
| Dọn dẹp `down --volumes` | Không còn container; `git status` chỉ còn `ledger.jsonl` | 13 s |
| Kiểm freeze trên clone sau run (ledger có 2 dòng pilot) | `freeze.mjs check --allow-test-runs` `errors: []`, `test_runs: 23`; `freeze_results.py check --hashes-only` 1.321 file, 0 lỗi | |

RAM trước run: `available` 8.425 MB. Một run C2 dễ: mọi phương pháp đều đúng, nên lần thử chỉ chứng minh hệ thống chạy được từ đầu tới cuối, không nói gì thêm về độ chính xác.

**Chỗ đã sửa trong runbook sau lần thử:**
- `systemd-run` phải truyền `PATH`.
- Lấy `run_id` từ dòng ledger đầu tiên runner thêm, có guard `pilot-*`.
- Đường dẫn tài liệu trong lệnh kiểm bảng mức 1 phải tuyệt đối.

**`run.sh` ở mục 2.6 khác script đã chạy** (`~/DATN/runbook-work/run-level2.sh`) ở các điểm sau. Lúc viết, script công bố chưa chạy lại trọn vẹn (xem cập nhật cuối mục):
- đường dẫn: `~/datn` và `~/datn-run` thay cho `~/DATN/runbook-clean-20261208` và `~/DATN/runbook-work`;
- thêm `cd … || exit 1` và dừng khi runner thoát khác 0;
- `uv run --frozen` thay cho `uv run`;
- log bằng `StandardOutput=append:` sau `rm -f`.

Phần lấy `run_id` và guard đã thử riêng trên ledger của clone: đếm từ 126 dòng ra `pilot-c2-normal-mixed-s41-20261208t045200z`; đếm từ 128 dòng (không có dòng mới) thì guard dừng.

**Cập nhật 08/12/2026 (task-03 tuần 22):** `run.sh` công bố chạy trọn vẹn lần đầu trên cùng clone, đã chuyển lên `main` tại `ab70fca`, với spec C6. Chỉ đổi `CLONE`, `SPEC` và `--analysis-id`. Run `pilot-c6-normal-mixed-s41-20261208t071948z`: runner thoát 0 (62 phút 10 giây), `verify` thoát 0, `analyze` thoát 0 (14 phút 50 giây); guard lấy đúng `run_id`. Run C6 có `data_quality: partial` vì `telemetry_silent:identity`, đúng bản chất lỗi (`identity` bị pause); các cổng khác đạt. Chi tiết ở [kịch bản demo](demo-script-v1.md) mục 7.
