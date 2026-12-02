# training — RCA engine (Python)

Phần chính của đề tài: từ telemetry của một run thí nghiệm đi tới phát hiện bất thường và xếp hạng nguyên nhân gốc. Thiết kế: [analysis blueprint v1](../../docs/processed/architecture/analysis-anomaly-rca-blueprint-v1.md); schema dữ liệu: [telemetry and ground-truth schema v1](../../docs/processed/architecture/telemetry-and-ground-truth-schema-v1.md).

| Module | Trạng thái |
| --- | --- |
| `telemetry/adapters` — export Prometheus, Tempo, Loki theo run | **Có** (tuần 13) |
| `telemetry/validation` — data-quality check (`TelemetryQualityReport`) | **Có** (tuần 13) |
| `evaluation/detection` — evaluation harness cho phát hiện sự cố | **Có** (tuần 16) |
| `evaluation/rca` — RCA evaluation harness (Top-K, coverage, mốc tham chiếu) | **Có** (tuần 17) |
| `graph` — dynamic dependency graph v2, bảng quy về chủ sở hữu, graph validation | **Có** (tuần 17) |
| `rca` — schema `RcaIncidentResult`, lưu kết quả, baseline nội bộ và ngưỡng tĩnh | **Có** (tuần 17) |
| `features`, `anomaly`, `incident` | Tuần 14–16 |

## Cài đặt

Cần [uv](https://docs.astral.sh/uv/) (repo dùng 0.12.5) và Python 3.12.

```bash
cd aiops-platform/training
uv sync            # tạo .venv từ uv.lock
uv run pytest      # test không cần stack
uv run ruff check . && uv run ruff format --check .
```

## Export telemetry của một run

Chạy **ngay sau run** vì Prometheus, Tempo, Loki của testbed chỉ giữ dữ liệu 24 giờ (lệnh từ chối cửa sổ đã quá 24 giờ).

```bash
cd aiops-platform/training
# Lấy cửa sổ từ tóm tắt k6 (cộng thêm 30 giây cuối vì telemetry tới trễ)
uv run aiops-training export --k6-summary ../load/results/<run_id>/k6-summary.json

# Hoặc tự khai báo cửa sổ
uv run aiops-training export --run-id r1 --start 2026-11-17T09:43:00Z --end 2026-11-17T09:45:40Z
```

Kết quả ở `artifacts/<run_id>/` (không commit):

| Tệp | Nội dung |
| --- | --- |
| `metrics.parquet` | Mỗi dòng một điểm của một series Prometheus, bước 5 giây: counter tích lũy, gauge, bucket/sum/count của histogram (giữ giá trị thô để tự tính rate và percentile) |
| `spans.parquet` | Mỗi dòng một span của các trace trong cửa sổ (trừ trace nhiễu) |
| `logs.parquet` | Mỗi dòng một log (trừ access log của probe `/ready`, `/health`) |
| `manifest.json` | `run_id`, cửa sổ UTC, sha256 và số dòng từng tệp, truy vấn đã dùng, thống kê cắt bớt và lỗi |

Cột của từng bảng khai báo ở `src/aiops_training/telemetry/schema.py` (`telemetry.v2`); ý nghĩa từng cột: [telemetry data dictionary v2](../../docs/processed/architecture/telemetry-data-dictionary-v2.md).

### Tùy chọn

| Tham số | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `--out` | `artifacts` | Thư mục kết quả |
| `--prometheus-url`, `--tempo-url`, `--loki-url` | `http://127.0.0.1:9090`, `:3200`, `:3100` | Backend (cổng loopback của stack) |
| `--step-seconds` | `5` | Bước lấy mẫu metric (bằng chu kỳ scrape) |
| `--max-traces` | `60000` | Giới hạn số trace tải về; vượt thì chọn cách đều theo thời gian và ghi số bị bỏ (`dropped_by_budget`). Trước 23/11/2026 là `20000`: run `healthy-spike` (~38.000 trace không nhiễu) bị bỏ 47% |
| `--trace-delay-ms` | `20` | Nghỉ giữa hai lần tải trace |
| `--include-noise-traces` | tắt | Giữ cả trace nhiễu (probe, thăm dò DB của `scheduler-worker`) |
| `--include-probe-logs` | tắt | Giữ cả access log của probe |
| `--timeout-seconds` | `15` | Timeout mỗi lời gọi HTTP |

## Kiểm chất lượng artifact

```bash
uv run aiops-training quality artifacts/<run_id>      # ghi artifacts/<run_id>/quality-report.json
```

In bảng mỗi runtime một dòng (số metric, nhịp tim, gap, span, log, cờ) và trả `pass`/`partial`/`fail` (mã thoát 1 chỉ khi `fail`). Định nghĩa từng trường, cờ `telemetry_silent` và quy tắc trạng thái: [telemetry data dictionary v2](../../docs/processed/architecture/telemetry-data-dictionary-v2.md) mục 8.

## Ground truth của run (`RunGroundTruth`)

```bash
uv run aiops-training ground-truth \
  --k6-summary ../load/results/<RUN_ID>/k6-summary.json \
  --case C2 --fault-log ../load/results/<RUN_ID>/faults.jsonl \
  --fault-manifest ../faults/manifests/fault-manifest-v2.json \
  --artifact artifacts/<RUN_ID> --out artifacts/<RUN_ID>/ground-truth.json
```

Bỏ `--case`, `--fault-log` cho run healthy. Bản ghi theo [telemetry-and-ground-truth-schema-v1](../../docs/processed/architecture/telemetry-and-ground-truth-schema-v1.md) mục 8; `fault_start`/`fault_end` lấy từ nhật ký của `fault-schedule.mjs` (không suy ra từ bất thường). Có `--artifact` thì chạy `verification_checks` (mục 9.2 của tài liệu): fault bật thành công mà không thấy triệu chứng tối thiểu thì `run_status = invalid`. Mã thoát 0 khi `valid`.

## Đặc trưng theo cửa sổ (feature pipeline v1)

```bash
uv run aiops-training features ../experiments/runs/<RUN_ID>/telemetry   # → .../telemetry/features/
# Baseline healthy: fit chỉ trên run train healthy của dataset, áp cho mọi run, kiểm leakage.
# Cửa sổ chỉ giữ tới (mốc bắt đầu truy vấn − 10 s): mốc từ query_started_at của manifest export,
# hoặc run-manifest.json của runner; không có thì truyền --query-started-at <ISO-8601>.
# fit/check đọc <runs-dir>/<run_id>/telemetry/features; manifest export phải nằm ở thư mục cha.
uv run aiops-training fit-baseline --dataset ../experiments/datasets/dataset-v0.json --runs-dir ../experiments/runs --out baselines/dataset-v0.json
uv run aiops-training apply-baseline ../experiments/runs/<RUN_ID>/telemetry/features --baseline baselines/dataset-v0.json
uv run aiops-training check-leakage --dataset ../experiments/datasets/dataset-v0.json --runs-dir ../experiments/runs --baseline baselines/dataset-v0.json
# Cửa sổ 30 s (tuần 16): thư mục riêng features-w30/, baseline riêng; baseline lệch cửa sổ bị từ chối.
uv run aiops-training features ../experiments/runs/<RUN_ID>/telemetry --window-s 30   # → .../telemetry/features-w30/
uv run aiops-training fit-baseline --dataset ../experiments/datasets/dataset-v0.json --runs-dir ../experiments/runs \
  --features-subdir telemetry/features-w30 --out baselines/dataset-v0-w30.json
uv run aiops-training check-leakage --dataset ../experiments/datasets/dataset-v0.json --runs-dir ../experiments/runs \
  --features-subdir telemetry/features-w30 --baseline baselines/dataset-v0-w30.json
```

Baseline dùng cho detector từ tuần 16: `baselines/dataset-v0-w60.json` và `baselines/dataset-v0-w30.json`, luật thang đo v2 (thang đo không nhỏ hơn sàn theo đơn vị). `baselines/dataset-v0.json` (luật v1) giữ để tái lập tuần 15.

Cửa sổ 60 s bước 15 s:

- `service_windows.parquet`: RED, CPU, bộ nhớ, tỉ lệ lỗi trace/log, cờ thiếu modality, `traces_truncated`, `telemetry_silent`, `warmup`;
- `edge_windows.parquet`: số lời gọi, tỉ lệ lỗi/timeout, độ trễ trung bình/p95/p99 theo cạnh;
- `queue_windows.parquet`: message sẵn sàng/chưa ack và consumer theo hàng đợi RabbitMQ (cạnh async).

`feature_config_version` (`feature.v1`) và `noise_filter_version` (`noise.v1`) ghi trong `features-manifest.json`, áp như nhau cho mọi run. `apply-baseline` ghi thêm `baseline-apply.json` (sha256 của baseline đã dùng). Cột `run_id` chỉ là khóa (tên run mã hóa split và case), detector phải bỏ. Cột, bộ lọc nhiễu, quy tắc thời điểm, baseline và kiểm leakage: [telemetry-data-dictionary-v2](../../docs/processed/architecture/telemetry-data-dictionary-v2.md) mục 9.

## Detector bất thường (`anomaly/`)

Bốn loại điểm theo (cửa sổ, service), cùng đầu ra, để E1 chỉ đổi detector (evaluation-protocol-v1 mục 17.8):

| `--detector` | Đầu vào | Điểm | Vượt ngưỡng khi |
| --- | --- | --- | --- |
| `static` | Giá trị thô | max(giá trị / ngưỡng) với tín hiệu tăng; max(ngưỡng / giá trị) với `consumers` | điểm > 1 |
| `robust_z` | z của baseline healthy | max z có hướng | điểm > `threshold` |
| `iforest` | Vector z theo service, model fit trên train khỏe | −`score_samples` ∈ (0, 1] | điểm > `threshold` |
| `fused` | z theo modality | trung bình có trọng số của max(0, max z) từng modality có dữ liệu | điểm > `threshold` |

```bash
# Isolation Forest: một model mỗi service, chỉ từ run train khỏe (case rỗng) của dataset.
uv run aiops-training fit-iforest --dataset ../experiments/datasets/dataset-v0.json --runs-dir ../experiments/runs \
  --features-subdir telemetry/features --config configs/detector-dev-v1.json \
  --out models/iforest-w60.joblib   # + models/iforest-w60.joblib.json
# Chạy trên thư mục feature đã apply-baseline; ghi anomalies-<detector>.parquet + .json (lineage).
uv run aiops-training detect ../experiments/runs/<RUN_ID>/telemetry/features --detector robust_z --config configs/detector-dev-v1.json
uv run aiops-training detect ../experiments/runs/<RUN_ID>/telemetry/features --detector iforest --config configs/detector-dev-v1.json --model models/iforest-w60.joblib
```

Quy tắc dùng chung (chi tiết ở docstring `anomaly/signals.py`, `anomaly/detectors.py`, `anomaly/iforest.py`):

- **Tín hiệu** (`signals.v1`): triệu chứng lỗi, độ trễ, hàng đợi ứ, mất consumer. Không dùng tín hiệu tải (`request_rate`, `call_count`, CPU, bộ nhớ). Trace chỉ dùng `trace_error_rate`, không dùng số đếm tuyệt đối (bảng F, hệ quả (c)).
- **Quy về service:** cạnh theo phía gọi, hàng đợi theo consumer. `consumers` chỉ xét hàng đợi thường; hàng đợi dead-letter không có consumer theo thiết kế.
- **`telemetry_silent`:** luôn vượt ngưỡng ở cả bốn loại điểm (`reason = telemetry_silent`), không đi qua z.
- **Cửa sổ không dữ liệu:** `flagged` rỗng chỉ khi service không có giá trị triệu chứng nào. Mỗi dòng ghi thêm `top_key` (tín hiệu làm cửa sổ vượt) và `observed_keys` (tín hiệu có giá trị) để lifecycle áp luật cửa sổ không dữ liệu theo từng tín hiệu.
- **Điểm hợp nhất:** chỉ fallback khi modality thật sự không có dữ liệu; trọng số chuẩn hóa lại trên modality còn lại.
- **Isolation Forest:** vector = max z có hướng của từng tín hiệu trên các thực thể của service; chiều thiếu điền 0 (median của train). Hyperparameter và seed đọc từ config detector (`detectors.iforest`). Artifact ghi thứ tự feature, baseline (scaler, phải fit trên đúng các run fit model), hyperparameter, seed, run fit, `window_s`, phiên bản và sha256 config, code commit, sha256 model. `detect` từ chối khi thiếu `baseline-apply.json`, khi bảng z sinh từ manifest feature khác bản hiện có, hoặc khi model khác `window_s`, khác baseline, khác bộ tín hiệu.

`configs/detector-dev-v1.json` chỉ là giá trị phát triển để kiểm code chạy đúng. Ngưỡng dùng cho validation và test khai báo ở `detection-candidates.v2` và chọn ở task-06 tuần 16.

Số đo (25/11/2026, `/usr/bin/time`, baseline luật thang đo v2): `fit-iforest` trên 4 run train 6,9–7,0 s, RSS 255–266 MB (cửa sổ 60 s: 668 cửa sổ mỗi service; 30 s: tương tự); `detect` trên một run 48 phút (2.101–2.123 cặp cửa sổ–service) 2–11 s, RSS 230–270 MB mỗi detector. Chạy hết chuỗi feature → detector → incident → harness trên 4 fault run pilot (C2, C3, C4, C6) và 1 run pilot khỏe với config phát triển: ngưỡng tĩnh, robust z, fused khớp 4/4 fault run, không báo giả; Isolation Forest ngưỡng 0,6 báo giả 4,4 lần/giờ. Pilot chỉ dùng để kiểm code, không để chọn ngưỡng.

## Incident lifecycle (`incident/`)

```bash
# Gom cửa sổ bất thường của một detector thành incident; ghi incidents-<detector>.json cạnh đầu vào.
uv run aiops-training incidents <dir>/anomalies-robust_z.parquet --config configs/incident-dev-v1.json
```

- **Máy trạng thái theo service** `NORMAL → SUSPECTED → OPEN → RECOVERING → RESOLVED`, persistence **theo từng khóa bằng chứng**: mỗi cửa sổ vượt cộng vào chuỗi của các tín hiệu mà detector coi là bất thường (`evidence_keys`); chuỗi của một tín hiệu chỉ đứt khi một cửa sổ quan sát được tín hiệu đó (`observed_keys`) mà nó bình thường. Cửa sổ không quan sát được tín hiệu (cạnh thưa của C3 giữa hai lời gọi) hay không có dữ liệu thì bỏ qua. Bằng chứng của các tín hiệu khác nhau không cộng dồn; hai cửa sổ vượt liên tiếp của cùng tín hiệu cách nhau quá `max_chain_gap_seconds` thì chuỗi bắt đầu lại. Đầu vào phải là `anomaly-record.v2` (có cột bằng chứng). Mở đợt khi một chuỗi đủ `persistence_windows`; hồi phục sau `recovery_windows` cửa sổ không vượt có dữ liệu.
- **Thời điểm:** `detected_at` = `window_end` của cửa sổ hoàn tất persistence + `available_after_s` (10 s); `estimated_start_time` = `window_end` của cửa sổ vượt đầu tiên − bước 15 s; `resolved_at` rỗng nếu chưa hồi phục tới cuối run.
- **Gộp (tạm thời, theo thời gian; đồ thị v2 thay ở tuần 17):** đợt mở trước khi incident đang xét hồi phục + `merge_gap_seconds`, hoặc trong `correlation_window_seconds` kể từ `detected_at` của incident, nhập vào incident đó.
- **Record `incident-record.v1`:** `threshold` của detector; `incident_id` xác định (băm run, detector, ngưỡng, phiên bản và sha256 nội dung config detector/incident, window/persistence, cửa sổ mở); `open_at_run_end`, `duration_s` để chẩn đoán incident gộp quá rộng, `affected_services`, `first_symptom`, `trigger_reason`, `peak_score` (vô cùng ghi `peak_score_infinite`), từng đợt và timeline trỏ tới (service, tín hiệu, thực thể, cửa sổ, điểm), lineage tới detector, feature, baseline, model.

`configs/incident-dev-v1.json` chỉ là giá trị phát triển; tham số incident khai báo ở `detection-candidates.v2`.

## Evaluation harness cho phát hiện sự cố

```bash
# Chấm một tổ hợp detector/config trên một split của dataset (incident record theo mẫu {run_id})
uv run aiops-training evaluate-detection --dataset ../experiments/datasets/dataset-v0.json \
  --split validation --runs-dir ../experiments/runs \
  --incidents '../experiments/runs/{run_id}/incidents.json' --out evaluations/<tên>.json
# Run ngoài dataset (pilot): thay --dataset/--split bằng --run-id lặp lại
# Incident dựng từ artifact khác export của runner (pipeline, artifact suy giảm E3): thêm
#   --quality-reports '<thư mục phân tích>/{run_id}/<id>/telemetry/quality-report.json'
```

Trạng thái chất lượng của run (`telemetry_quality_status`) mặc định lấy từ gate của run manifest (export của runner). Với `--quality-reports`, nó lấy từ quality report của chính artifact được phân tích (mục 8.2); thiếu report thì run bị loại `telemetry_quality_missing`, gate của runner vẫn ghi ở `runner_telemetry_quality_status`. Đường dẫn trong artifact ghi tương đối với `aiops-platform/training` khi file nằm trong repo.

Module `src/aiops_training/evaluation/detection/`. Trong đường chấm, chỉ harness đọc `ground-truth.json`; ngoài gói `evaluation` chỉ gói `ground_truth` và lệnh `ground-truth`, `symptoms` của `cli.py` chạm tới file này (evaluation-protocol-v1 mục 3.3, có test kiểm). Mọi luật nằm trong [`configs/detection-evaluation-v1.json`](configs/detection-evaluation-v1.json) (`detection-evaluation.v1`):

| Phần | Luật |
| --- | --- |
| Evaluation interval (mục 7.1) | `[workload_start + 360 s, workload_end]` của `RunGroundTruth`; incident ngoài khoảng chỉ ghi diagnostic |
| Ghép incident (mục 17.2–17.4) | Early tolerance 0; `late_tolerance` tra từ `detection-candidates-v1.json` theo cặp window/persistence của incident record; incident sớm nhất trong `[fault_start, fault_end + late_tolerance]` là TP (hòa theo `incident_id`), còn lại là FP; không có thì FN |
| Tổ hợp được chấm | Mọi incident record trong một artifact phải cùng detector, version detector/incident, window, persistence, step, `threshold` (trường top-level, không có thì `lineage.threshold`) và `lineage.detector_config_sha256`, `lineage.incident_config_sha256`, `lineage.model_sha256`; artifact ghi các khóa này ở cấp trên cùng. Định danh tổ hợp cho luật chọn gồm detector, window, persistence, threshold và ba sha256 (ngưỡng tĩnh luôn có threshold 1.0, các bộ ngưỡng chỉ khác ở sha config) |
| Precision/Recall/F1 | **Chỉ số chính** `summary.pooled`: mọi run eligible, FP của run khỏe tính vào (mục 17.6, 20.2). **Chỉ số phụ** `summary.pooled_fault_runs`: chỉ fault run. `null` khi mẫu số 0. Thêm `per_case` |
| Chỉ số khác | Healthy-run FPR và FP/giờ khỏe theo profile; Detection Delay count/mean/median theo case và theo `align_peak` (FN không có delay) |
| Báo động giả/giờ (luật chọn mục 6.1.2) | Tử: incident trên run khỏe + incident ngoài `[fault_start, fault_end + late_tolerance]` của fault run. Mẫu: evaluation interval của run khỏe + evaluation interval của fault run trừ `[fault_start, fault_end + late_tolerance]`. Đoạn `(fault_end, fault_end + late_tolerance]` bị trừ khỏi mẫu số vì tử số không đếm incident ở đó. Mẫu số lưu bằng micro giây nguyên; cap so bằng `alarms × 3600 s <= cap × exposure` |
| Đoạn cao điểm (`healthy-spike`) | Từ kế hoạch phát lại của run (`workload.plan_path`, kiểm `plan_sha256`): đoạn 600 s có nhiều lần bắt đầu phiên nhất, quét bước 30 s sau warm-up, hòa lấy sớm nhất (cùng luật `--align-peak` của `fault-schedule.mjs`) |
| Bootstrap CI (mục 20.7) | Percentile 95%, 10.000 lần, seed 20261125, lấy mẫu lại theo run trong tầng (fault run theo case, run khỏe theo profile). Mọi tầng của chỉ số đều một run: `degenerate`, không có CI. Chỉ một phần tầng một run: có CI nhưng `partially_degenerate` kèm `degenerate_strata` |
| Run bị loại (mục 20.6) | `summary.excluded_by_reason` theo lý do: `run_not_collected`, `run_manifest_missing`, `execution_gate_failed`, `telemetry_quality_fail`, `telemetry_quality_missing`, `ground_truth_missing`, `ground_truth_run_status_missing`, `ground_truth_<run_status>` (ví dụ `ground_truth_invalid`), `ground_truth_case_mismatch`, `incident_record_missing`, `evaluation_interval_invalid`. Kèm `included_by_quality` (`pass`/`partial`) và `replaced_runs` (run bị thay theo slot, không chấm) |

Kế hoạch phát lại cho đoạn cao điểm không được commit (`load/.gitignore` bỏ `data/`): dựng lại bằng `aiops-platform/load/tools/build-replay-plan.mjs` theo dataset manifest; harness kiểm sha256 với run manifest, và `--load-dir` (mặc định `../load`) phải trỏ tới thư mục có `data/plans` (worktree mới không có sẵn). Run khỏe `healthy-spike` không tính được đoạn cao điểm (`peak_plan_missing`, `peak_plan_sha256_missing`, `peak_plan_sha256_mismatch`, `peak_plan_invalid`) vẫn được chấm các chỉ số khác và được liệt kê ở `summary.peak_unavailable_by_reason`. Khi đó CLI **vẫn ghi artifact rồi trả mã 1** (trừ khi có `--allow-missing-peak`), nên script gọi CLI phải kiểm mã thoát chứ không chỉ kiểm file ra.

Artifact `detection-evaluation-artifact.v1` gồm từng run (phần detection của mục 22, `scenario_id`, trạng thái verification của case, `evaluation_config_version`, nhãn từng incident, lineage tới run manifest, ground truth, incident record kèm sha256), bảng tổng hợp, bootstrap và lineage tới evaluation config, `detection-candidates-v1.json` (sha256), dataset manifest, commit code. `evaluation_artifact_id` chỉ băm sha256 nội dung và `run_id`, không băm đường dẫn. Luật chọn của mục 6.1.2 là `selection.select_combination`: đầu vào lấy từ artifact bằng `combination_from_artifact` (ngưỡng và cap đọc từ artifact) và chỉ so các tổ hợp cùng tập run eligible, evaluation config, sha256 tập ứng viên, detector và cap; hai `combination_id` trùng toàn bộ định danh bị từ chối. Khi tập ứng viên khai báo thứ tự toàn phần, truyền `tie_rank={combination_id: số nguyên}` (1 ưu tiên nhất): khóa hòa cuối là `tie_rank` thay cho "ngưỡng lớn hơn" (vẫn xét sau cap, số fault run khớp, tỉ lệ báo động giả và `late_tolerance`); thiếu hoặc trùng `tie_rank` thì bị từ chối.

Chặn khi chấm:

- **Split test:** split của run lấy từ `spec.split` của run manifest, thiếu thì `slot.split` của dataset. Run thuộc split test hoặc có `run_id` bắt đầu bằng `test-` chỉ được chấm với `--final-test` (API: `final_test=True`), ở mọi cách gọi kể cả `--run-id`; không xác định được split cũng bị từ chối khi thiếu cờ. Bước kiểm chạy trước khi đọc ground truth (mục 6.3).
- **Code chưa commit:** `src`, `configs`, `pyproject.toml`, `uv.lock` của `training` có thay đổi chưa commit, hoặc không kiểm được bằng git, thì từ chối, trừ khi `--allow-dirty`; artifact ghi `analysis_code_dirty` và `allow_dirty`.

Rủi ro đã biết: test của dataset-v0 chỉ có một run khỏe mỗi profile, nên CI của FP/giờ khỏe và healthy-run FPR sẽ suy biến, CI của báo động giả/giờ chỉ `partially_degenerate`. Cần quyết trước campaign tuần 19 (thêm run khỏe test hoặc ghi giới hạn).

## Chọn cấu hình phát hiện trên validation (`evaluation/detector_selection/`)

Chạy đúng các bước đã khai báo ở `detection-candidates.v2` (evaluation-protocol-v1 mục 6.1.3), mỗi bước sau khi bước trước đã chọn:

```bash
R=<thư mục runs/ có 10 run dataset v0 đã apply baseline 30 s và 60 s>
L=<thư mục load/ có data/plans của run validation>
uv run aiops-training select-detectors setup  --runs-dir $R --load-dir $L  # kiểm commit, baseline; ghi sha đầu vào
uv run aiops-training select-detectors step1  --runs-dir $R --load-dir $L  # 12 tổ hợp robust z
uv run aiops-training select-detectors step2a --runs-dir $R --load-dir $L  # 4 bộ tham số incident
uv run aiops-training select-detectors step2b --runs-dir $R --load-dir $L  # ngưỡng tĩnh, Isolation Forest, fused
uv run aiops-training select-detectors freeze --runs-dir $R --load-dir $L  # configs/detector-e1-v1.json, incident-e1-v1.json
uv run aiops-training select-detectors archive                             # chép incident record mọi tổ hợp (kiểm sha256)
uv run aiops-training select-detectors report                              # sinh lại evaluations/validation-v1/tables.md
```

- **Chặn:** mọi lần chấm cần HEAD chứa merge commit `f57c322` của PR #103 (khai báo v2) và code training đã commit. Một tổ hợp đã có trong ledger không được chấm lại; bước bị dừng giữa chừng chạy lại thì đọc lại artifact đã ghi (kiểm sha256).
- **Ledger** `evaluations/validation-v1/ledger.jsonl` (setup, fit model, ngưỡng phân vị train, mỗi lần chấm, dùng lại, chọn, freeze). Nằm ngoài `configs/` vì harness coi thay đổi chưa commit trong `configs/` là code bẩn.
- **Config của từng tổ hợp** sinh tất định từ ứng viên (`evaluations/validation-v1/configs/`); trước khi chọn, sha256 config detector/incident trong artifact được đối chiếu với config sinh từ ứng viên (`candidate_binding`).
- **Ngưỡng phân vị** của Isolation Forest và fused tính trên 4 run train khỏe bằng baseline và model của cửa sổ chọn ở bước 1 (`train-thresholds-w<W>.json`). Model ghi ở `models/iforest-validation-v1-w<W>.joblib` (không commit; metadata chép vào `evaluations/validation-v1/models/`).
- Đầu ra trung gian (bảng anomalies, incident record của mọi tổ hợp) ở `artifacts/validation-v1/` (không commit). Incident record của 4 tổ hợp E1 được chép vào `evaluations/validation-v1/e1/incidents/` cho error analysis.
- Tái lập: chạy `all` với `--out-dir` và `--work-dir` mới rồi so bảng.

## Baseline RCA nội bộ và ngưỡng tĩnh (`rca/`)

```bash
# Bốn baseline trên mọi incident của một run (kết quả ở <out-root>/<baseline>/<run_id>/)
A=../experiments/runs/<run_id>/telemetry/features-w30/anomalies
uv run aiops-training rca-baselines --incidents $A/incidents-fused.json --anomalies $A/anomalies-fused.parquet \
  --static-anomalies $A/anomalies-static.parquet --telemetry ../experiments/runs/<run_id>/telemetry --out-root results
# Rồi chấm từng baseline bằng evaluate-rca (--predictions results/<baseline>)
```

Theo blueprint mục 12.6–12.7 và protocol mục 11, 15.2, 18.1–18.2. Luật trong [`configs/rca-baselines-v1.json`](configs/rca-baselines-v1.json) (`rca-baselines.v1`); giá trị mặc định chỉ để chạy, không gian chọn của tham số còn mở khai báo ở `rca-candidates.v1` (task-07), chọn trên validation (task-08). Lệnh nhận ghi đè `--lookback-seconds`, `--max-path-length`, `--propagation-weight`, `--graph-window-seconds`.

| Baseline (`model.name`) | `analyst_kind` | Điểm của candidate |
| --- | --- | --- |
| `max-anomaly` | `rca_engine` | Điểm bất thường lớn nhất trong cửa sổ phân tích |
| `earliest-anomaly` | `rca_engine` | `detected_at − window_start` của cửa sổ vượt ngưỡng sớm nhất; chưa vượt thì null |
| `graph-aware-simple` | `rca_engine` | Max anomaly + `propagation_weight × P(s)`; P cộng trên đường đơn tối đa `max_path_length` cạnh sync (tích `normalized_call_count` × điểm service bị ảnh hưởng phía gọi) của graph `[detected_at − 600 s, detected_at)`. `propagation_weight = 0` trùng Max anomaly (không dựng graph) |
| `static-threshold` | `static_threshold_baseline` | Số khóa tín hiệu khác nhau vượt ngưỡng tĩnh của `detector-e1.v1` (`anomalies-static`), gồm `telemetry_silent` |

- **Đầu vào:** incident record và bảng anomalies **cùng detector** nuôi RCA (kiểm sha256 với lineage của incident record, không trộn thang điểm); `anomalies-static` cho ngưỡng tĩnh; thư mục telemetry cho graph và `telemetry_quality`. Không đọc ground truth (có test kiểm import và chuỗi).
- **Cửa sổ phân tích:** `[onset − lookback (60 s), detected_at]`, onset lấy từ episode đã mở tới `detected_at`; chỉ cửa sổ anomalies kết thúc trước `detected_at`, bỏ warmup.
- **`gateway`:** không là candidate; tín hiệu cạnh `edge.*@gateway|<identity>` quy về candidate theo owner-map (`gateway-identity-token` → `identity`). Graph-aware không lan truyền lại cửa sổ đã quy (tránh đếm hai lần).
- **Điểm đặc biệt:** `telemetry_silent` là vô cực (ghi ra bằng điểm hữu hạn lớn nhất + 1); candidate không điểm thì null, xếp sau theo tie-break; điểm làm tròn 9 chữ số trước khi sắp.
- **Đầu ra:** `RcaIncidentResult` v0 đủ 10 candidate, `verdict = ranked`; `model.config_ref` băm tham số hiệu lực và sha256 các config (luật, owner-map, candidate set, graph); Graph-aware ghi `graph_ref` (graph lưu ở `<out-root>/graph-aware-simple/graphs/`) và `propagation_path` theo chiều lan của lỗi (candidate → triệu chứng). Evidence là tối đa 3 cửa sổ anomaly tạo ra điểm (truy về bảng anomalies; truy về span/log để tuần 18).

Chạy thử end-to-end trên bản sao 4 fault run pilot và 1 run pilot khỏe (detector fused của `detector-e1.v1`, `incident-e1.v1`): mỗi fault run một incident matched. Max anomaly và Graph-aware: Top-1 0,75, Top-3 1,0, MRR 0,833; Earliest và ngưỡng tĩnh: Top-1 0,75, Top-3 0,75, MRR 0,775. Cả bốn trượt C3 vì `ai-worker` đứng trên `ai` (owner-level Top-1 1,0 cho cả bốn). Mốc constant và random: Top-1 0,25. Một run 2,2 s, RSS 0,66–0,70 GB (gần hết là dựng graph). Pilot chỉ để kiểm code; chưa chạy validation (task-08).

## Baseline thủ công tự động (`rca/manual.py`, `base-manual-auto`)

```bash
T=../experiments/runs/<run_id>/telemetry
uv run aiops-training base-manual-auto --incidents $T/features-w30/anomalies/incidents-fused.json \
  --telemetry $T --out-root results   # kết quả ở results/base-manual-auto/<run_id>/, kèm timings.jsonl
uv run aiops-training evaluate-rca ... --predictions results/base-manual-auto --analyst-kind manual_baseline_auto ...
```

Theo ADR-006 mục 3.2 và protocol mục 15.2, 15.4; luật và quy ước đếm trong [`configs/base-manual-auto-v1.json`](configs/base-manual-auto-v1.json) (`base-manual-auto.v1`, đếm artifact `manual-artifacts.v1`). Mô phỏng SRE trên artifact export, chỉ dùng tín hiệu người có (dashboard RED, trace, log theo `trace_id`); không dùng điểm bất thường, mô hình đã học, graph model hay ground truth; chỉ dữ liệu trước `detected_at`.

1. **Dashboard RED** (2 truy vấn PromQL): tỉ lệ 5xx và p95 theo service trong cửa sổ `[onset − 60 s, detected_at)`.
2. **Mở trace** lỗi/chậm (`slow_threshold_ms` = 1000) theo thứ tự: chạm service triệu chứng của incident, nhiều span lỗi, span dài, `trace_id`. Mỗi trace mở là một artifact; bước tìm trace không tính.
3. **Mỗi trace:** đi theo nhánh lỗi/chậm (span lỗi, chậm hơn ngưỡng, hoặc chiếm ít nhất `dominant_fraction` = 0,5 thời lượng của cha trên nhánh), kể cả nhánh async và lời gọi auth, tới span CLIENT sâu nhất; kết luận là candidate sở hữu `dependency_identity` theo owner-map (callee không có span SERVER như C6 vẫn kết luận được). Span mồ côi do trace bị cắt tại `detected_at` đặt sâu hơn cây gốc thật.
4. **Trace không kết luận được:** truy vấn log theo `trace_id` (một truy vấn LogQL), log lỗi sớm nhất (quy `dependency_identity` qua owner-map).
5. **Dừng** khi candidate dẫn đầu có `confirm_votes` = 3 phiếu hoặc đã mở `max_traces` = 10 trace. Không phiếu nào: xếp theo dashboard (tỉ lệ 5xx; mọi tỉ lệ 0 thì p95), hòa theo tie-break.

Ranking: candidate có phiếu theo số phiếu; chạm trace đã mở nhưng không phiếu điểm 0; không chạm trace nào điểm null (theo tie-break). `operation_log` trong kết quả ghi `N_trace`, `N_metric_query`, `N_log_query` và candidate dẫn đầu sau mỗi artifact; `T_base` ở `timings.jsonl` (một dòng mỗi incident và `config_ref`). Telemetry phải cùng run với incident record; sha256 manifest và từng file ghi ở `model.inputs.telemetry`. Harness (`evaluate-rca`) tính `diagnosis_cost` cho mỗi run (`correct_at_artifact`: artifact mà từ đó tới hết candidate dẫn đầu luôn đúng) và `summary.diagnosis_cost` theo case: trung vị, min, max số artifact và `T_base` tới kết luận đúng, run sai và run không có chi phí báo riêng (E4, mục 15.4).

Chạy thử trên bản sao 4 fault run pilot (incident của detector fused): Top-1 4/4 (C3 qua span chậm `ai-worker → ai-llm-provider` quy về owner `ai`); mỗi incident 4–5 artifact (2 panel, 2–3 trace), kết luận đúng từ artifact thứ 3; `T_base` 1,1–1,3 s, RSS khoảng 0,5 GB. Ép fallback dashboard (`--slow-threshold-ms 100000`): Top-1 3/4, không run nào `diagnostic_only`. Đây là baseline mạnh, gần TraceRCA (protocol mục 15.2); kết quả báo nguyên trạng. Pilot chỉ để kiểm code; chưa chạy validation (task-08).

## SimpleRCA (`rca/simplerca.py`)

```bash
T=../experiments/runs/<run_id>/telemetry
uv run aiops-training simplerca --incidents $T/features-w30/anomalies/incidents-fused.json \
  --telemetry $T --out-root results   # đọc bảng feature $T/features-w30 (30 s, noise.v1)
uv run aiops-training evaluate-rca ... --predictions results/simplerca --analyst-kind simplerca_baseline ...
```

Theo Fang et al. 2025 (arXiv 2510.04711v2 mục 3.1.2) và protocol mục 15.2.1; luật, tham số và **danh sách chỗ khác bài gốc** (`deviations_from_paper`) cùng giới hạn đã biết ở [`configs/simplerca-v1.json`](configs/simplerca-v1.json) (`simplerca.v1`). Điểm của service là **số cảnh báo**, hòa theo tie-break:

| Cảnh báo | Luật (mặc định `k_sigma` 3, `m` 3, đoạn tham chiếu 600 s) |
| --- | --- |
| Metric | Mỗi (service, bảng, cột) của bảng feature 30 s (cạnh quy về bên gọi, hàng đợi về worker) một cảnh báo nếu trong cửa sổ phân tích có giá trị `|x − mean| > k_sigma × std` hoặc `x > P95` của đoạn tham chiếu (`metric_rule = either`, công thức protocol) |
| Im lặng | Service `telemetry_silent` trong cửa sổ phân tích: một cảnh báo (bài không nói cách xử lý metric thiếu; service bị dừng không còn metric, span, log) |
| Trace | P95 span SERVER/CONSUMER trong cửa sổ phân tích ≥ `m` × P95 tham chiếu, mỗi đoạn ít nhất 5 span |
| Log | Có log chứa từ khóa `error`, `exception`, `fail`, `timeout` (level, event, message) |

- **Cửa sổ:** `[onset − 60 s, detected_at]` từ incident (onset từ episode đã mở tới `detected_at`). **Đoạn tham chiếu** ngay trước đó, bỏ warmup và khoảng của incident trước trong cùng record; ngắn hơn thì ghi `model.reference.truncated` và độ dài thật, dưới 60 s thì `insufficient_evidence`.
- **Đầu vào được kiểm:** telemetry và bảng feature cùng run với incident, bảng feature đúng 30 s và `noise.v1`; sha256 manifest, từng parquet export và ba bảng feature ghi ở `model.inputs`.
- **Không dùng:** điểm bất thường, mô hình học từ train, graph, ground truth.

Chạy thử trên bản sao 4 fault run pilot (incident fused): Top-1 0,75, MRR 0,80 (C3 xếp `media`, `ai-worker` trên `ai`: nhiễu nền của luật đếm cảnh báo, ghi ở `known_limitations`); một run 2,2 s, RSS 0,28 GB. Pilot chỉ để kiểm code; chưa chạy validation (task-08).

## BARO (`rca/baro.py`, qua RCAEval)

```bash
uv sync --group baro   # nhóm dependency tùy chọn: RCAEval 1.12.3 (MIT), pandas, numpy, ...
T=../experiments/runs/<run_id>/telemetry
uv run aiops-training baro --incidents $T/features-w30/anomalies/incidents-fused.json \
  --telemetry $T --out-root results    # đọc $T/metrics.parquet
uv run aiops-training evaluate-rca ... --predictions results/baro --analyst-kind baro_baseline ...
# Kiểm adapter trên RCAEval RE2-TT (đọc từng phần zip Zenodo vào cache không commit)
uv run aiops-training baro-re2-check --cache artifacts/rcaeval --out evaluations/baro-re2-check-v1/report.json
```

BARO của Pham, Ha, Zhang (FSE 2024) qua mã RCAEval, không sửa thuật toán (`RCAEval.e2e.baro.baro`: mỗi metric chuẩn hóa bằng median/IQR của đoạn trước, điểm = z lớn nhất ở đoạn sau). Phiên bản, hash wheel, license và `main.py` tham chiếu ghim ở [`configs/baro-v1.json`](configs/baro-v1.json) (`baro.v1`); test kiểm config khớp `pyproject.toml` và `uv.lock`. Môi trường chính không cần nhóm `baro`; CI cài nhóm này để test chạy thật, thiếu thì test cần RCAEval/pandas tự bỏ qua.

- **Adapter (`export_matrix`):** `metrics.parquet` → ma trận lưới 5 s theo candidate: `cpu`, `mem`, `workload`, `error`, `latency-90` của service; `dep-workload/dep-error/dep-latency-90@<identity>` quy về bên gọi; `queue-messages-ready/unacked/consumers@<queue>` quy về worker tiêu thụ. Dùng lại `load_metric_index`, `increase`, `histogram_quantile` và lọc nhiễu `noise.v1` của feature pipeline. Mốc `t` đo khoảng `(t − 5 s, t]`.
- **Tiền xử lý (`prepare_frame`):** đúng các bước `process()` của `main.py` (bỏ `_latency-50`, inf → NaN, `ffill`, `fillna(0)`, đổi `_latency-90` → `_latency`), cắt theo thời gian thay số dòng.
- **Cửa sổ:** `inject_time` = `estimated_start_time` của incident (không dùng thời điểm fault); đoạn trước 600 s (mặc định RCAEval `--length 20`), chặn ở hết warmup và bỏ khoảng của incident trước trong cùng record (như SimpleRCA, ghi `model.reference.excluded`); đoạn sau chỉ tới `detected_at − 10 s` (baseline phân tích ở `detected_at`). `insufficient_evidence` khi đoạn trước dưới 60 s dữ liệu, không có dòng sau `inject_time`, hoặc `baro()` không còn metric nào (mọi cột hằng; khi đó thứ tự chỉ là tie-break). Mốc metric phải đều 5 s, không thì lệnh dừng.
- **Ranking:** điểm service = điểm lớn nhất trong các metric của service; service không còn metric (cột hằng bị `drop_constant` bỏ) có điểm null, xếp cuối. Evidence là 3 metric điểm cao nhất.
- **Vì sao giữ cột dependency và hàng đợi:** protocol mục 15.2.1 quy tín hiệu về service theo `service.name` (hàng đợi theo tiền tố queue), giống SimpleRCA; không chọn nhóm metric theo kết quả. "Chỉ dùng metric" là chỉ modality metric (không trace/log như multi-source BARO).
- Chỗ khác bản gốc (`deviations_from_reference`) và giới hạn đã biết (`known_limitations`) ở config, đáng chú ý: BARO chỉ bắt lệch lên; `drop_constant` bỏ cột hằng ở đoạn trước nên lỗi/hàng đợi bằng 0 lúc khỏe không bao giờ góp điểm; số cột lệch giữa service (worker nhiều hàng đợi có lợi thế của phép max); cột dependency đổ lỗi cho bên gọi (pilot C4: `media-worker` trên `media`); metric thưa bị `fillna(0)` nên z phóng đại.

**Kiểm trên RE2-TT** ([`evaluations/baro-re2-check-v1/report.json`](evaluations/baro-re2-check-v1/report.json); `fetch-manifest.json` ghi sha256 từng file và là mốc: lần chạy sau lệch sha256 thì dừng): đủ 90 case, `main.py` gốc của RCAEval 1.12.3 (sha256 ghim) và đường adapter (CSV → `metrics.parquet` schema export → `passthrough_matrix` → `prepare_frame` → `baro()`) cho **ranking metric giống hệt ở 90/90 case**. AC@1 0,667, AC@3 0,822, Avg@5 0,80 mức service, khớp số công bố (0,67; 0,82; 0,80; protocol mục 15.7 bước 1); Avg@5 theo lỗi khớp README RCAEval (CPU 0,72, MEM 0,99, DISK 1,0, SOCKET 0,83, DELAY 0,63, LOSS 0,64). Bước chuyển CSV dùng `pandas.read_csv` như `main.py`: đọc bằng pyarrow làm lệch bit cuối vài giá trị, đủ đổi thứ tự đuôi ranking. File zip Zenodo (2,8 GB) chỉ đọc bằng HTTP Range (central directory rồi `simple_metrics.csv`, `inject_time.txt` của từng case: 67 MB nén, 555 MB giải nén; lần tải đầu đọc khoảng 180 MB vì mỗi lần đọc Range 1 MB) và kiểm CRC-32 từng file; MD5 cả zip không kiểm được. **Phạm vi:** phép so chỉ phủ phần tiền xử lý và lời gọi `baro()` trên gauge 1 giây; dựng ma trận từ counter/histogram (`export_matrix`), cửa sổ incident và ranking mức service chỉ có unit test. Test CI chạy `main.py` nguyên văn (fixture `tests/fixtures/rcaeval-1.12.3/`, MIT, ghim sha256) trên case RE2 dựng tay, không cần mạng. Chi phí: `main.py` 19 s cho 90 case (0,2 s/case gồm khởi động, RSS 0,23 GB); đường adapter 0,6–0,9 s/case (gồm chuyển đổi).

Chạy thử trên bản sao 5 run pilot (incident fused): Top-1 0,25, Top-3 1,0, MRR 0,583 (C2 đúng; C3 xếp `scheduler-worker` trên `ai`, C4 `media-worker` trên `media`, C6 `identity` hạng 3). Mỗi run: dựng ma trận 16–18 s (một lần cho mọi incident của run, ghi `matrix_seconds`), mỗi incident 0,2 s (`T_base_seconds`, không gồm dựng ma trận), RSS 1,7–2,0 GB (đọc cả `metrics.parquet` qua `load_metric_index`). Pilot chỉ để kiểm code; chưa chạy validation (task-08).

## Tập ứng viên RCA cho validation (`rca-candidates.v1`)

[`configs/rca-candidates-v1.json`](configs/rca-candidates-v1.json) (protocol mục 6.1.4) khai báo, trước mọi lần chạy baseline RCA trên validation: detector nuôi RCA (fused của `detector-e1.v1`, incident `incident-e1.v1`), luật cố định có lý do (`fixed_parameters`), không gian chọn của từng baseline (27 tổ hợp) và luật chọn (số run trúng Top-1 end-to-end, rồi tổng reciprocal rank, rồi `tie_rank`; `tie_rank` xếp theo số tham số lệch mặc định, `tie_rank` 1 là mặc định). `evaluation/rca/rca_candidates.py` sinh tổ hợp (`combination_id`, `tie_rank`, variant `<baseline>-r<tie_rank>`, `overrides`), áp vào config baseline (`apply`, `with_overrides` ép kiểu theo field nên `config_ref` giống đường CLI) và chọn (`select`, đòi đủ mọi tổ hợp cùng lineage). Test kiểm: mọi khóa trong `model.parameters` của mỗi baseline nằm trong không gian chọn hoặc luật cố định với giá trị khớp config; sha256 của mười config đã ghim và sáu incident record fused của validation. Căn cứ pilot tái lập bằng `scripts/rca_candidate_evidence.py` (`evaluations/rca-candidates-v1/pilot-evidence.json`). `baro --pre-seconds` không kèm `--post-seconds` thì đoạn sau theo đoạn trước.

**`rca-candidates.v2`** ([`configs/rca-candidates-v2.json`](configs/rca-candidates-v2.json), protocol mục 6.1.5) chép nguyên phần baseline của v1 và thêm RCA engine: trọng số (tham chiếu, bằng nhau) × `max_path_length` {2, 3}, 4 tổ hợp; mọi tham số khác của engine cố định có lý do, ngưỡng `insufficient_evidence` là luật cố định (không chọn). `load_rca_candidates(DEFAULT_RCA_CANDIDATES_V2)`; tổ hợp engine áp qua `rca-engine --weights … --max-path-length …` (`apply` cho cùng `config_ref`).

## Chọn baseline RCA trên validation (`select-rca-baselines`)

```bash
uv sync --group baro
uv run aiops-training select-rca-baselines all --runs-dir ../experiments/runs
uv run aiops-training select-rca-baselines report   # sinh lại tables.md từ file đã commit
uv run aiops-training select-rca-baselines compare --against <thư mục lượt tái lập>
```

`evaluation/rca_selection/` (protocol mục 6.1.4, task-08 tuần 17). Các bước `setup` → `prepare` → `score` → `select` → `freeze` → `graph` → `report`, ledger chỉ ghi thêm như `select-detectors`:
- chặn code chưa commit, commit không chứa merge của `rca-candidates.v1` (`6229cd6`), chấm lại tổ hợp đã chấm, đầu vào lệch sha256 ghim;
- `prepare` sinh lại anomalies fused/static của `detector-e1.v1` và đòi trùng `anomalies_sha256` của incident record đã commit;
- mỗi tổ hợp chạy qua lệnh CLI của baseline (variant `<baseline>-r<tie_rank>`), `config_ref` phải bằng của tổ hợp; hai mốc hằng/ngẫu nhiên ghi thành `RcaIncidentResult`;
- chọn bằng `rca_candidates.select`, freeze `configs/rca-e2-v1.json` (`rca-e2.v1`).

Kết quả ở `evaluations/rca-validation-v1/` (ledger, evaluation artifact, prediction, lựa chọn, graph validation, `tables.md`, `reproduction.json`); báo cáo [rca-baseline-validation-report-v1](../../docs/processed/architecture/rca-baseline-validation-report-v1.md). Một lượt khoảng 4 phút.

## RCA engine "Hướng 1" (`rca/engine/`, `rca-engine`)

```bash
T=../experiments/runs/<run_id>/telemetry
uv run aiops-training rca-engine --incidents $T/features-w30/anomalies/incidents-fused.json \
  --anomalies $T/features-w30/anomalies/anomalies-fused.parquet --telemetry $T --out-root results
uv run aiops-training evaluate-rca ... --predictions results/rca-engine --analyst-kind rca_engine ...
```

Engine của blueprint mục 12–14 (tuần 18), config dev [`configs/rca-engine-dev-v1.json`](configs/rca-engine-dev-v1.json) (`rca-engine-dev.v1`; luật từng phần ghi trong file). Cùng cửa sổ incident, candidate set và tie-break với các baseline; chỉ đọc incident record, anomalies fused, bảng z của feature, baseline đã fit và artifact export; không đọc ground truth (test kiểm import quét cả gói con).

- **Thành phần A, T, P, E** (`components.py`, `paths.py`): A là điểm Max anomaly chuẩn hóa (chỉ còn A thì ranking trùng Max anomaly); T theo onset sớm (kể cả cạnh thuộc candidate vượt `z_floor`); P là phần triệu chứng của service khác mà candidate giải thích được qua graph v2, mỗi loại cạnh một ngữ nghĩa (sync, auth với dung sai TTL token, async và bàn giao qua DB hai chiều, shared-resource chỉ khi không có đường trực tiếp), node trung gian phải là triệu chứng, candidate không có bằng chứng của chính nó không được cộng; E là z cạnh quy về chủ sở hữu theo owner-map (kể cả khi worker cùng owner gọi).
- **Evidence và V** (`evidence.py`): item metric/trace/log thuộc candidate, truy ngược được (bảng z, `trace_id`/`span_id` còn trong artifact), summary dựng từ trường có cấu trúc và bị cắt; độ mạnh theo modality (trace trừ mức nền), modality không dùng được (artifact `missing`/`filtered_by_degradation`/`error`, quality report theo runtime) ghi null và làm V giảm; `mechanism`, `component`, `dependency_identity` từ item căn cứ (im lặng, rồi cạnh hạ tầng, xác thực, HTTP vào).
- **Ranker và verdict** (`ranker.py`): R(s) = Σ w × thành phần với trọng số tham chiếu 0,30/0,20/0,20/0,20/0,10; `insufficient_evidence` (ranking rỗng) khi telemetry `fail`, không candidate nào có evidence ủng hộ, hoặc dưới `min_score`/`min_gap_top1_top2` (mặc định tắt). Điểm, thành phần và lý do của mọi candidate ghi ở `diagnostics`.
- **Công tắc ablation** (mục `ablation`): `graph` (RQ2), `temporal` (RQ3), `modalities` (RQ1: không có trace thì không dựng graph, P = 0; A và T vẫn từ anomalies được truyền vào nên biến thể RQ1 phải đi cùng anomalies của detector chạy trên cùng tập modality).
- **Đầu vào được kiểm trước khi ghi:** incident và anomalies cùng run/detector, telemetry cùng run, thư mục feature 30 s `noise.v1` của đúng run có đủ ba bảng z (sha256 ghi ở `model.inputs.features`). Mọi incident tính xong mới ghi.
- **Cờ ghi đè** cho tổ hợp của tập ứng viên: `--weights A=…,T=…`, `--max-path-length`, `--edge-type-prior sync=…,async=…`, `--min-score`, `--min-gap`, `--require-supporting-evidence true|false`; `config_ref` băm tham số hiệu lực.
- Kết quả ghi bằng `write_result` (bất biến, `manifest.json`), `timings.jsonl` (`T_base_seconds` mỗi incident, như baseline), graph của từng incident ở `<out-root>/<variant>/graphs/<run_id>/`.

Trọng số và ngưỡng là mặc định để chạy code; không gian chọn khai báo ở `rca-candidates.v2` (task-04), chọn trên validation ở task-05. Chạy thử trên bản sao 4 run fault pilot (chỉ kiểm code, pilot là dữ liệu phát triển): hạng 1 là `course` (C2), `ai` (C3), `media` (C4), `identity` (C6), khoảng 2 s mỗi incident gồm dựng graph.

## Pipeline một lệnh (`pipeline/`, `analyze`)

```bash
uv run aiops-training analyze --telemetry ../experiments/runs/<run_id>/telemetry --with-baselines
uv run aiops-training analyze --k6-summary ../experiments/runs/<run_id>/k6-summary.json   # export mới
scripts/demo_analyze.sh ../experiments/runs/<run_id>            # demo: kèm baseline, in thời gian
```

Định nghĩa M4 (plan v0.4 tuần 18): từ một run ra incident, Top-3 và evidence của RCA engine, kèm các baseline đã freeze. Mỗi bước gọi đúng lệnh đã có trong cùng tiến trình (`quality` → `features --window-s 30` → `apply-baseline` (`baselines/dataset-v0-w30.json`) → `detect` `fused` và `static` (`detector-e1.v1`) → `incidents` (`incident-e1.v1`) → `rca-engine` (config dev và cờ của bản ghi freeze `rca-engine-v1.json`; graph dựng trong engine) → với `--with-baselines`: baseline nội bộ, `base-manual-auto`, SimpleRCA, BARO theo `rca-e2-v1.json`). Kết quả trùng với chạy từng lệnh riêng lẻ: trên pilot C3, feature, bảng z, anomalies, incident và ranking/evidence của 8 phương pháp giống hệt (chỉ khác sha256 của file có thời điểm sinh).

- **Bất biến:** mỗi lần chạy một thư mục `results/pipeline/<run_id>/<analysis_id>/`: `telemetry/` (artifact nguồn chép nguyên, kiểm sha256; hoặc export mới), quality report, `features-w30/` và `anomalies/`, `results/<phương pháp>/` (bố cục `write_result`), `summary.md`/`summary.json`, `pipeline-manifest.json` (từng bước: lệnh, tham số tương đối, mã thoát, thời gian; sha256 mọi file và config; commit). Không ghi vào run nguồn; `config_ref` của mọi kết quả được kiểm khớp bản ghi freeze.
- **Mã thoát theo bước:** 10 đầu vào, 11 export, 12 quality, 13 quality gate `fail`, 14 feature, 15 robust z, 16 detector/incident (17), 18 engine, 19 baseline, 20 tổng hợp; thông báo giữ stderr hoặc exception gốc của lệnh; manifest ghi cả khi dừng.
- **Config đã ghim:** trước khi chạy, sha256 của mọi config ghim trong `lineage.pinned_configs` của hai bản ghi freeze (detector, incident, baseline z, graph, owner-map, baseline RCA, tập ứng viên) phải khớp, khác thì dừng (10); mỗi phương pháp phải có đúng một kết quả cho mỗi incident. Pipeline chỉ gọi các lệnh trong `ALLOWED_COMMANDS` (không có lệnh chấm điểm hay ground truth).
- **Thiếu telemetry:** gate `fail` thì dừng (13), `--continue-on-quality-fail` chạy tiếp và engine trả `insufficient_evidence` theo luật đã freeze. Modality manifest khai không dùng được (`missing`, `error`, `filtered_by_degradation`; luật chung ở `telemetry/availability.py`, dùng cho cả feature và graph) thì chạy với modality còn lại; file vắng mặt mà manifest không khai vẫn là lỗi như trước: engine và Graph-aware simple không dựng graph khi thiếu trace (Graph-aware simple trùng Max anomaly), graph bỏ cạnh chỉ thấy ở metric khi thiếu metric, `base-manual-auto` bỏ panel/trace/log thiếu và trả `insufficient_evidence` khi không còn căn cứ, SimpleRCA bỏ luật trace và không gắn `trace_id` của trace đã bỏ, BARO trả `insufficient_evidence` khi thiếu metric; modality thiếu ghi ở `model.inputs.telemetry.unavailable_modalities` (mọi phương pháp, kể cả Graph-aware simple). Artifact đầy đủ cho kết quả như trước: chạy lại 8 tổ hợp đã freeze trên 6 run validation bằng code này cho prediction trùng từng byte với bản đã commit.
- **Mốc truy vấn của export:** như lệnh `features`: mốc sớm nhất giữa `query_started_at` của manifest và `steps.export.started_at` của `run-manifest.json` cạnh `telemetry/` (artifact cũ chỉ có nguồn sau); không chép `run-manifest.json` vào thư mục phân tích. Anomalies sinh trong pipeline ghi `detector_config_version` = `detector-e1.v1` (bản của runner chọn ghi phiên bản tổ hợp), chỉ khác metadata.
- **Không đọc ground truth** (test quét import của gói). Đối chiếu offline với `RunGroundTruth`: `evaluate-detection` trên incident của lần chạy rồi `evaluate-rca --predictions <thư mục phân tích>/results/<phương pháp>`.

## Quan sát suy giảm E3 (`telemetry/degradation.py`, `degrade`)

```bash
uv run aiops-training degrade ../experiments/runs/<run_id>/telemetry            # cả 6 biến thể
uv run aiops-training degrade <telemetry> --variant rq4-trace-keep10 --out-root <thư mục>
uv run aiops-training degradation-feasibility --runs-dir ../experiments/runs --split validation \
  --work-dir <thư mục ngoài Git> --out evaluations/degradation-v1/validation-feasibility.json \
  --after-commit 000a67d
uv run aiops-training degradation-report evaluations/degradation-v1/validation-feasibility.json
```

Config [`configs/degradation-v1.json`](configs/degradation-v1.json) (`degradation.v1`, protocol mục 13.1–13.4): `rq4-trace-keep50`/`rq4-trace-keep10` (giữ cả trace khi `u(seed, trace_id) < keep_ratio`, tập 10% là tập con của tập 50%), `rq4-log-no-trace-id` (`trace_id`, `span_id` của log thành null), `rq4-drop-m`/`-t`/`-l` (không ghi file của modality, `modality_availability` = `filtered_by_degradation`). Mỗi biến thể là artifact dẫn xuất `telemetry-<analysis_variant_id>/` cạnh `telemetry/`: `artifact_id` mới `<nguồn>--<biến thể>`, `source_artifact_id`, `transformation_*`, file không đổi chép nguyên byte (cùng sha256), `quality-report.json` mới. Không ghi đè thư mục đã có; nguồn phải là artifact đầy đủ khớp sha256 manifest.

Contract `filtered_by_degradation` (chi tiết ở docstring của `degradation.py`): quality report của artifact dẫn xuất tách lý do do suy giảm (`degradation.expected_reasons`, tiền tố `filtered_by_degradation:`) khỏi lý do khác (`other_reasons`, ví dụ trace `truncated` của nguồn); trạng thái runtime `filtered_by_degradation` (bỏ cả modality) hoặc `sampled_or_dropped` (mọi trace của runtime bị bỏ); log trỏ tới trace đã bỏ mang cờ `trace_dropped_by_degradation` trong `quality_flags`. Feature pipeline để rỗng (không phải 0) feature của modality bị bỏ. `degradation-feasibility` chạy feature 30 s, `apply-baseline`, detector `fused` trên từng biến thể và kiểm fallback async (span PRODUCER có `message_id` không); không dựng incident, không đọc ground truth. Kết quả trên pilot C3 và 6 run validation: `evaluations/degradation-v1/` (protocol mục 13.1, 13.4).

## Chọn RCA engine trên validation (`select-rca-engine`)

```bash
uv run aiops-training select-rca-engine all --runs-dir ../experiments/runs
uv run aiops-training select-rca-engine report   # sinh lại tables.md từ file đã commit
uv run aiops-training select-rca-engine compare --against <thư mục lượt tái lập>
```

`EngineContext` của `evaluation/rca_selection/` (protocol mục 6.1.5, task-05 tuần 18): cùng cơ chế ledger với `select-rca-baselines` nhưng chỉ chấm 4 tổ hợp engine của `rca-candidates.v2` (không chấm lại baseline), chặn chấm khi commit không chứa merge `000a67d` của v2 hoặc code chấm điểm (src, configs, baselines, pyproject, uv.lock, trừ runner chọn và file freeze) khác merge commit đó. Mỗi tổ hợp chạy `rca-engine` với `--weights`/`--max-path-length`; freeze ghi bản ghi lựa chọn `configs/rca-engine-v1.json` (config dev + sha256, cờ CLI, `config_ref`); `report` đặt engine cạnh baseline đã freeze (kiểm cùng lineage). Kết quả ở `evaluations/rca-engine-validation-v1/`; báo cáo [rca-engine-validation-report-v1](../../docs/processed/architecture/rca-engine-validation-report-v1.md).

## RCA evaluation harness (`evaluation/rca/`)

```bash
# Chấm kết quả RCA của một phương pháp trên incident matched của detector nuôi RCA
uv run aiops-training evaluate-rca --detection-artifact evaluations/<detection>.json \
  --predictions results/<analysis_variant_id> --runs-dir ../experiments/runs \
  --analyst-kind rca_engine --variant <analysis_variant_id> --out evaluations/<rca>.json
# So sánh ghép cặp phương pháp chính với các phương pháp khác (cùng detection artifact, cùng run)
uv run aiops-training compare-rca --primary evaluations/<engine>.json --others evaluations/<baseline>.json ... --out evaluations/<compare>.json
# E3/E5: một phương pháp, artifact đầy đủ so với các biến thể (delta = biến thể − mốc)
uv run aiops-training compare-variants --reference evaluations/<full>/<method>.json \
  --variant rq4-trace-keep10=evaluations/<keep10>/<method>.json ... --out evaluations/<variants>.json
# Họ giả thuyết khai báo trước (Holm xuyên họ), ví dụ E3 engine so với base-manual-auto
uv run aiops-training compare-family --family e3-engine-vs-manual \
  --artifact rq4-trace-keep10=<engine.json> --artifact rq4-trace-keep10=<manual.json> \
  --artifact rq4-drop-t=<engine.json> --artifact rq4-drop-t=<manual.json> --out evaluations/<family>.json
```

Điều kiện E3/E5, yếu tố được phép khác của từng điều kiện và họ giả thuyết nằm trong [`configs/rca-comparison-v1.json`](configs/rca-comparison-v1.json) (`rca-comparison.v1`, ghim vào freeze manifest tuần 19). `compare-variants` nhận đúng một họ biến thể đã khai báo (`variant_families`: `e3-telemetry`, `e5-ablation`), là họ Holm. Lệnh kiểm luật ghép cặp của protocol mục 13.3 (chi tiết ở protocol mục 13.5): cùng run, ground truth, config, phương pháp, chỉ đúng một yếu tố khác; với điều kiện telemetry, detection của cả mốc lẫn biến thể phải chấm với `--quality-reports` và nhãn điều kiện phải khớp `analysis_variant_id` của artifact. Run vắng, run bị loại vì lý do ngoài suy giảm, hay có incident matched mà không có prediction nào làm lệnh dừng thay vì tính là miss.

Theo evaluation-protocol-v1 mục 16, 18, 20.3, 20.6, 20.7 và catalogue case mục 5.2–5.3. Luật nằm trong [`configs/rca-evaluation-v1.json`](configs/rca-evaluation-v1.json) (`rca-evaluation.v1`); candidate set và thứ tự tie-break trong [`configs/service-candidates-v1.json`](configs/service-candidates-v1.json) (`service-candidates.v1`).

| Phần | Luật |
| --- | --- |
| Kết quả (`RcaIncidentResult` v0) | `rca/results.py` `write_result` kiểm schema rồi ghi `<predictions_root>/<run_id>/<incident_id>.json` bất biến kèm `manifest.json` (`incident_id`, `run_id`, `created_at`, `sha256`). `predictions_root` là một thư mục mỗi analysis variant (`results/<analysis_variant_id>/`, không commit) để nhiều phương pháp chấm trên cùng run không ghi đè nhau |
| Luật ranking | Candidate thuộc `service-candidates.v1`, tối đa một entry mỗi candidate, **đủ 10 candidate** (mục 18.2), rank 1..n liên tiếp, score không tăng, hòa theo thứ tự tie-break (mục 18.1); score null (không tính được điểm) chỉ đứng sau mọi entry có score, giữa chúng theo tie-break. `insufficient_evidence` thì ranking rỗng. Không được có trường `ground_truth` |
| Ghép prediction | Tập run, eligibility và incident matched lấy từ detection artifact (`evaluate-detection`) của detector nuôi RCA; chỉ prediction của incident matched được chấm. Prediction sai schema, vi phạm luật ranking, sha256 lệch manifest, manifest hỏng hoặc file không có trong manifest: run `diagnostic_only` kèm lý do (`summary.diagnostic_only_by_reason`), **vẫn ở trong mẫu số** end-to-end và coverage như một miss (đếm riêng `coverage.diagnostic_only_runs`), không vào conditional, để output sai không làm mẫu số co lại. Incident matched không có prediction: miss, ghi `rca_notes`. Mỗi artifact một phương pháp: mọi prediction (kể cả prediction lỗi) cùng `model.name/version/config_ref` |
| Ground truth | Chỉ harness đọc `root_cause_service`, `fault_type`, sau bước chặn split test; sha256 phải khớp `run_ground_truth_ref` của detection artifact |
| Chỉ số | Coverage (`eligible_fault_runs`, `matched_detected_runs`, `rca_output_runs`, `insufficient_evidence_runs`, `rca_output_missing_runs`, `rca_evaluable_runs`, `rca_coverage`); conditional Top-1/Top-3/MRR/Average Rank; end-to-end Top-1/Top-3/MRR trên mọi eligible fault run (miss/0 khi không matched, không output, `insufficient_evidence`); owner-level và khớp `mechanism` là diagnostic. Gộp và theo case, kèm số đếm và mẫu số; null khi mẫu số 0 |
| Mốc tham chiếu | Constant (thứ tự tie-break) và random (hoán vị đều, `random.Random(f"{seed}:{run_id}:{incident_id}")`, seed 20261130) chấm trên đúng incident matched, kèm kỳ vọng giải tích (Top-1 0,1; Top-3 0,3; MRR H₁₀/10 ≈ 0,293) |
| Thống kê (mục 20.7) | Chỉ khi `--final-test` (phải khớp cờ của detection artifact): bootstrap percentile 10.000 lần, phân tầng theo case (tầng một run: `partially_degenerate`, mọi tầng một run: `degenerate`); `compare-rca`: McNemar exact hai phía cho Top-1 end-to-end ghép cặp, Holm cho cả họ (phương pháp chính `rca_engine`; phương pháp so sánh là baseline, kể cả baseline nội bộ; mốc constant/random không vào họ; mọi artifact cùng detection artifact, config, candidate set và tập run), bootstrap ghép cặp CI của chênh lệch reciprocal rank. Validation chỉ báo số đếm (số cặp bất đồng) |
| `analyst_kind` | Trường của evaluation instance (mục 3.2), kiểm theo enum `rca_engine`, `manual_baseline_auto`, `simplerca_baseline`, `baro_baseline`, `static_threshold_baseline`, `constant_ranking_reference`, `random_ranking_reference`; phương pháp cùng loại phân biệt bằng `model.name` |
| Chặn | Run split test (run manifest, dataset, tiền tố `test-`) chỉ chấm với `--final-test`; code chưa commit bị từ chối trừ `--allow-dirty` (artifact ghi `analysis_code_dirty`) |

Artifact `rca-evaluation-artifact.v1` gồm từng run (phần RCA của mục 22: `ground_truth_service`, `ground_truth_owner`, `verdict`, `predicted_rank`, các cờ hit conditional/end-to-end/owner-level, `rca_evaluable`, ranking ứng viên, cửa sổ và cờ nằm ngoài evaluation interval), tổng hợp, mốc tham chiếu, thống kê và lineage (sha256 detection artifact, ground truth, incident artifact, từng prediction kể cả prediction lỗi, config). `evaluation_artifact_id` băm nội dung và cờ code dirty, không băm đường dẫn; CLI không ghi đè `--out` đã có. `evidence_traceable_count` để null, làm cùng evidence aggregation tuần 18.

Chạy thử end-to-end trên bản sao 5 run pilot (`pilot-c{2,3,4,6}-normal-mixed-s31..34`, `pilot-healthy-normal-mixed-s21`; feature 30 s → baseline → ngưỡng tĩnh `detector-e1.v1` → `incident-e1.v1` → `evaluate-detection` → prediction xếp hạng hằng → `evaluate-rca`): 4/4 fault run có incident matched; Top-1 0,25, Top-3 0,75, MRR 0,486, đúng mốc ranking hằng của bộ case MVP (protocol mục 18.4). `evaluate-rca` 0,8 s, RSS 164 MB. Pilot chỉ để kiểm code; chưa chấm validation (task-08).

## Dependency graph (`graph/`)

```bash
# Graph cả run (mặc định ghi <artifact_dir>/graph/graph-graph.v1-run.json, không ghi đè)
uv run aiops-training build-graph ../experiments/runs/<run_id>/telemetry
# Graph một cửa sổ [start, end) (ví dụ cửa sổ phân tích của incident)
uv run aiops-training build-graph <artifact_dir> --start 2026-11-23T17:44:23Z --end 2026-11-23T17:49:23Z
# Graph validation với cạnh e01–e29 của catalogue v2 (báo cáo từng run, summary.json, coverage.md)
uv run aiops-training validate-graph <artifact_dir>... --out-dir evaluations/graph-validation-v1
```

Theo [blueprint v1](../../docs/processed/architecture/analysis-anomaly-rca-blueprint-v1.md) mục 11 và 17.5. Đầu vào chỉ là `manifest.json`, `spans.parquet`, `metrics.parquet` của export; không đọc ground truth (có test kiểm import). Config [`configs/graph-v1.json`](configs/graph-v1.json) (`graph.v1`: cạnh catalogue, command catalogue, tài nguyên dùng chung, luật lọc, workflow của dependency) và bảng quy về chủ sở hữu [`configs/owner-map-v1.json`](configs/owner-map-v1.json) (`owner-map.v1`).

| Loại cạnh | Nguồn | Luật |
| --- | --- | --- |
| `sync` | Span CLIENT `<caller>-<callee>` và `lms_dependency_request_count_total` | Bên gọi là `service_name` của span/series; đếm span SERVER con khớp callee (`server_matched`) |
| `async` | CONSUMER nối PRODUCER cha (cùng trace, `parent_span_id`) | Bên phát là **owner của command** theo http-and-event-contracts-v2 mục 6.3, không theo `service_name` của PRODUCER (tiến trình relay). `ai.document.extract` (hai producer) lấy service ghi outbox (span cha của PRODUCER), không có thì relay |
| `dependency` | Span CLIENT/PRODUCER/CONSUMER và metric tới hạ tầng | Đích là node hạ tầng (không phải candidate); identity `notification-rabbitmq` do relay của `notification-worker` phát được quy về `notification-worker-rabbitmq` |
| `auth` | `<caller>-identity-token`, `-jwks` (span và metric) | Cạnh thiết kế `e25`, `e26` luôn có trong graph (`design = true`), kể cả khi cửa sổ không có lời gọi (`observed = false`) |
| `shared-resource` | Topology thiết kế | Instance PostgreSQL, broker RabbitMQ chung; bàn giao `scheduler → scheduler-worker` qua `scheduler_db`. `design_only = true`, không trọng số |

- **Cửa sổ `[start, end)`:** span tính theo thời điểm kết thúc (như feature pipeline v1), cặp async theo CONSUMER, metric theo mức tăng counter (quy tắc `carried` như feature pipeline). Hai cửa sổ liền nhau cộng lại bằng graph cả run.
- **Trọng số `normalized_call_count`:** số lời gọi / tổng số lời gọi của các cạnh cùng nguồn, cùng loại và cùng nguồn đếm. Metric (đủ 100%) cho `sync`, `auth`, `dependency`; trace cho `async`. Cạnh không có series metric (RabbitMQ; cạnh có trace mà metric chưa tăng trong cửa sổ ngắn) lùi về trace và được chuẩn hóa trong nhóm trace riêng, ghi ở `count_source`. Graph có vòng (`course → ai`, `ai-worker → course`) và self-loop hợp lệ `notification-worker → notification-worker`; không giả định DAG.
- **Nhiễu:** trace `/ready`, `/health` và thăm dò DB của `scheduler-worker` đã bị export bỏ; graph bỏ thêm trace nhiễu còn sót (ghi cạnh mà chúng sẽ thêm), `ping` khỏi metric (`noise.v1`) và series **thành công** của thao tác thăm dò `scheduler-postgres` (`polling.v1`; series lỗi được giữ).
- **Artifact** `dependency-graph.v1`: node (service/hạ tầng, `candidate`, `owner`), cạnh (số lời gọi và lỗi theo trace và metric, bằng chứng theo identity, command, service vào), `observed_edge_types`, chẩn đoán, sha256 của input. `sha256` băm nội dung (bỏ `code`), `graph_ref` = `graph.v1/<run_id>/<start>_<end>@sha256:<sha>` dùng cho `RcaIncidentResult.model.graph_ref`. Tham số lan truyền (prior theo loại cạnh, `max_path_length`) thuộc RCA config, khai báo ở `rca-candidates.v1`.
- **Bảng quy về chủ sở hữu** (`graph/ownership.py`, blueprint mục 11.3): `<service>-postgres`, `<service>-rabbitmq` → `<service>`; `media-minio` → `media`; `notification-smtp` → `notification-worker`; `ai-llm-provider` → `ai`; `<caller>-<callee>` → `<callee>`; `<caller>-identity-token|jwks` → `identity`. Hạ tầng liệt kê tường minh; identity lạ trả `None`. Dùng chung cho mọi baseline RCA.

**Graph validation** (blueprint mục 11.6): `fail` khi có self-loop sai, cạnh đảo chiều, async quy sai/không quy được owner, command lạ, consumer sai, span SERVER sai service hoặc identity lệch bên gọi; `warn` khi có cạnh ngoài catalogue, identity lạ, async không ghép được, cạnh mất do trace (metric có, trace không; chỉ xét graph cả run, không xét auth), dependency ngoài workflow (SMTP chỉ từ `notification`, MinIO từ `media`/`scheduler-worker`, LLM provider từ `course`/`ai`/`media`) hoặc graph rời. Coverage theo cạnh catalogue: `trace`, `metric_only`, `missing`; cạnh auth báo riêng (`auth_summary`), không tính vào tỉ lệ coverage trace.

**Kết quả trên 4 run train và 16 run pilot** (30/11/2026, commit `5753968`, [`evaluations/graph-validation-v1/`](evaluations/graph-validation-v1/coverage.md)):

- Không run nào có lỗi cấu trúc: 17 `pass`, 3 `warn` (`sampling_loss`). Không có cạnh ngoài catalogue, identity lạ, cạnh đảo chiều hay dependency ngoài workflow. 0 CONSUMER/PRODUCER không ghép được; 38–314 cặp async mỗi run, đều quy đúng owner. Có `relay_not_owner` (ví dụ `notification.batch.dispatch` do relay `notification` phát), đúng quy ước mục 4.1 của protocol. Mọi run một thành phần liên thông gồm đủ 11 service.
- Coverage trace (44 đơn vị không tính auth): 39 `trace`, 5 `missing` ở 18 run. Riêng `train-…-s1004`: `e08` chỉ có metric. Riêng `pilot-c3-…-s24` (Tempo OOM lúc run): 32 `trace`, 6 `metric_only`, 6 `missing`.
- Năm cạnh catalogue chưa được workload kích hoạt (coverage, không phải lỗi):
  - `e08` `gateway → ai` và `e22` `ai → ai-llm-provider`: chỉ được gọi ở bước setup của k6 (đăng ký provider, model, binding, health-check; `load/scenarios/profile.js`), trước hoặc ngay đầu cửa sổ. 6 lời gọi `gateway → ai` của `s1004` rơi vào 10 s đầu và chỉ có trong metric. Luồng AI của workload đi qua facade của `course` (`e11`).
  - `e12` `media → identity`: chỉ khi học viên đặt avatar; thao tác này chỉ có ở journey mức 1 (`journeys/w4-media-upload.js`), không có ở profile mức 2.
  - `e17` (`notification`, `notification-worker` → `media-worker`): thông báo của workload không đính kèm media nên không có command usage.
- Cạnh auth (12 đơn vị): 10 `trace` ở hầu hết run. `media-identity-token` không có ở mọi run (chỉ cần cho `e12`). JWKS của `scheduler` không có ở 16 run, chỉ có trong metric ở 4 run: `scheduler` nhận rất ít request (3 request ở `train-…-s1001`) nên JWKS thường đã được tải từ trước cửa sổ và còn trong cache.
- Cạnh mất do trace: `s1004` (`gateway → ai`), `pilot-c3-…-s24` (6 cạnh của luồng AI, Tempo OOM), `pilot-c6-…-s22` (`ai → ai-llm-provider` 1 lời gọi metric). Graph dùng metric cho cạnh sync/dependency nên các cạnh này vẫn có trong graph với `count_source = metric`.
- Nhiễu: export đã bỏ hết trace probe/thăm dò (0 span nhiễu còn sót); mỗi run graph bỏ khoảng 7.500 lời gọi `ping` và 12.300 lời gọi thăm dò thành công khỏi metric.
- Kiểm cửa sổ ngắn trên `pilot-c6-normal-mixed-s34` (5 phút fault, `identity` bị dừng): cạnh auth `gateway → identity` 881/881 lời gọi lỗi trong trace, cạnh sync `gateway → identity` 87/87 lỗi.

Số đo (`/usr/bin/time`, một run): `normal-mixed` 84 nghìn span 2,2 s, RSS 0,70 GB; `healthy-spike` 206 nghìn span 3,1 s, RSS 0,75 GB. `validate-graph` 20 run trong một tiến trình: 27,6 s, RSS tối đa 1,09 GB. RAM chủ yếu do cột span ở dạng list Python.

## Cách export bảo vệ Tempo

Tempo của testbed bị giới hạn bộ nhớ (nay 1,5 GiB; từng OOM ở 512 MiB và 1 GiB, `observability/compose.yaml`) và từng bị OOM khi nhận truy vấn dồn dập. Adapter:

1. tìm trace theo lát 30 giây, chia đôi lát khi kết quả chạm giới hạn 1000; lát nhỏ nhất (2 giây) vẫn chạm thì gọi lại đúng lát đó với giới hạn 20.000 và hợp kết quả hai lần gọi (lời gọi lại lỗi thì giữ kết quả lần đầu; `max_search_limit`, export trace v2 `tempo-export.v2` từ task-03 tuần 19: Tempo trả mọi trace *chồng* lên lát, không chỉ trace bắt đầu trong lát, nên ở cao điểm có trace dài thì chia nhỏ hơn không giúp). Lát không chạm giới hạn thì v2 gửi đúng truy vấn của v1;
2. loại trace nhiễu theo tên span gốc ngay ở bước tìm, không tải về (số bị loại ghi ở `stats.traces.noise_excluded`);
3. tải từng trace **tuần tự**, nghỉ 20 ms giữa hai lần;
4. trace lỗi (thường do Tempo khựng vài giây) được dời xuống cuối và tải lại một lượt sau 10 giây; 5 lỗi liên tiếp thì dừng hẳn (`aborted`) để không dội thêm tải;
5. mọi trường hợp cắt bớt đều ghi trong manifest (`dropped_by_budget`, `search_limit_hit` là số lát vẫn bị cắt sau khi gọi lại, `search_limit_retries`, `fetch_errors`, `error_samples`), không bỏ âm thầm; version export ghi ở `export_config.tempo.export_version` (manifest không có trường này là v1).

Một nguồn lỗi không chặn hai nguồn còn lại: modality đó có trạng thái `error` trong `modality_availability`, thông điệp lỗi ở `errors`, và lệnh trả mã 1.

## Bằng chứng (17/11/2026)

Run `k6-level1-evidence-20261117` (k6 mức 1, 2 phút, stack đầy đủ + lớp fault), cửa sổ 09:43:01–09:45:37 UTC:

| Modality | Bản ghi | Ghi chú |
| --- | ---: | --- |
| Metrics | 152 608 | 16 họ metric, 4 769 series; 11/11 runtime |
| Traces | 8 943 span | 1 725 trace ứng viên, 1 004 trace nhiễu bị loại, 721/721 trace tải về; 11/11 runtime |
| Logs | 1 649 | 1 trang; 307 access log probe bị loại; 7 runtime (4 worker chỉ có log probe) |

Thời gian chạy 82 giây; Tempo không khởi động lại. Ở một lần chạy trước, 4/721 trace bị `ReadTimeout` do Tempo khựng (gọi lại thủ công chỉ mất 0,1 s) — từ đó có cơ chế tải lại ở cuối.

## Giới hạn

- Tải trace mất khoảng 0,1 s mỗi trace: run 30 phút với tải mức 1 (~6 trace/s không tính nhiễu) cần khoảng 15–20 phút export.
- Chưa chuẩn hóa sang bảng feature (tuần 14).
- Bộ đếm lỗi mới xuất hiện giữa cửa sổ có điểm đầu không nằm trong `rate()` của Prometheus; artifact giữ giá trị thô nên feature stage tự xử lý.
