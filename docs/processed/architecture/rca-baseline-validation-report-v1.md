# Báo cáo chọn baseline RCA trên validation v1

> **Task:** `task-08_select-rca-baselines-on-validation` (tuần 17).
>
> **Trạng thái:** chọn và freeze xong ngày 30/11/2026. Mọi số trong báo cáo là **số để chọn trên validation, không phải kết luận**: validation chỉ có 4 fault run (một mỗi case C2, C3, C4, C6) và 2 run khỏe. Top-1 trên 4 run chỉ có 5 mức; kết luận của E2 lấy ở test (evaluation-protocol-v1 mục 6.1.2, 6.3).
>
> **Tài liệu liên quan:**
> - [evaluation-protocol-v1](evaluation-protocol-v1.md) mục 6.1.4, 15.2, 15.2.1, 15.4, 18;
> - tập ứng viên [`rca-candidates-v1.json`](../../../aiops-platform/training/configs/rca-candidates-v1.json);
> - config đã freeze [`rca-e2-v1.json`](../../../aiops-platform/training/configs/rca-e2-v1.json);
> - báo cáo phát hiện [detection-validation-report-v1](detection-validation-report-v1.md).
>
> **Bảng sinh tự động:** [`evaluations/rca-validation-v1/tables.md`](../../../aiops-platform/training/evaluations/rca-validation-v1/tables.md) (lệnh `uv run aiops-training select-rca-baselines report`). Các bảng dưới chép từ đó.

## 0. Đọc nhanh

| Phần | Kết quả |
| --- | --- |
| Chấm | 27 tổ hợp của `rca-candidates.v1` và hai mốc tham chiếu, mỗi tổ hợp một lần, trên incident fused của `detector-e1.v1` |
| Lựa chọn | Mặc định ở 6/7 baseline. SimpleRCA chọn `k_sigma` 2 (`m` 3, tham chiếu 600 s): Top-1 3/4, mặc định `k_sigma` 3 chỉ 2/4 |
| Mạnh nhất | `base-manual-auto` 4/4 ở cả 8 tổ hợp |
| Nhóm dựa trên điểm bất thường | Max anomaly, Graph-aware simple 3/4 (MRR 0,833); Earliest anomaly, ngưỡng tĩnh 3/4 (MRR 0,775). Cả bốn trượt C3 vì `ai-worker` xếp trên `ai` (owner-level 4/4) |
| Baseline đã công bố | SimpleRCA 3/4 (MRR 0,786); BARO 2/4 (MRR 0,625) |
| Mốc | Hằng 1/4 (MRR 0,486), ngẫu nhiên 0/4 (MRR 0,243) |
| E4 của `base-manual-auto` | 3–5 artifact (1–3 trace + 2 panel), kết luận đúng từ artifact thứ 3 ở cả 4 run, 0,26–0,38 s mỗi incident |
| Tái lập | Lượt thứ hai vào thư mục riêng: prediction của 29/29 tổ hợp cùng sha256, lựa chọn giống hệt |

## 1. Thực thi và chống rò rỉ

- **Thứ tự thời gian:** tập ứng viên vào `main` bằng merge commit `6229cd6` (PR #121) lúc 11:18:55 UTC ngày 30/11/2026. Dòng `setup` của ledger ghi lúc 11:32:00 UTC và `score_started` đầu tiên lúc 11:32:04 UTC, trên commit `bcebf88`, là hậu duệ của `6229cd6`. Trước đó không có baseline RCA nào chạy trên run validation.
- **Ledger:** [`evaluations/rca-validation-v1/ledger.jsonl`](../../../aiops-platform/training/evaluations/rca-validation-v1/ledger.jsonl), 69 dòng: `setup`, `prepare`, 29 cặp `score_started`/`score` (không `score_failed`), 7 `select`, `freeze` (sha256 ledger tại lúc freeze ghi ở config, ứng với 67 dòng đầu), và `graph`. Bước `graph` lần đầu chạy sau `freeze` nên graph artifact ghi code bẩn (`configs/rca-e2-v1.json` chưa commit); đã chạy lại riêng bước này trên commit sạch `f9ff8ca` (dòng 69). Bước này không đọc ground truth, không phải lần chấm; nội dung graph không đổi.
  - Cơ chế giống `select-detectors`: chặn code chưa commit, chặn chấm lại, mọi bước phải cùng nội dung code với lúc `setup`.
  - Ledger dùng lại hàm `scoring_code` của phần phát hiện, nên trường kiểm commit vẫn mang tên `contains_candidates_v2_merge`; giá trị ghi trong đó là `6229cd6`.
- **Đầu vào đã ghim:**
  - `setup` kiểm sha256 của mười config mà `rca-candidates.v1` ghim, cùng sáu incident record fused của validation;
  - detection artifact là bản fused mà `detector-e1.v1` đã chọn (`step2b-fused/fused-equal-q0.999.json`);
  - `prepare` sinh lại bảng anomalies fused và static từ feature 30 s bằng `detector-e1.v1`. Cả 12 bảng trùng `lineage.anomalies_sha256` của incident record đã commit ở tuần 16.
- **Ràng buộc tổ hợp:** mỗi tổ hợp chạy qua đúng lệnh CLI của baseline với cờ tương ứng. `config_ref` của mọi prediction phải bằng `config_ref` của tổ hợp (`rca_candidates.apply`).
- **Ground truth và test:** chỉ harness `evaluate-rca` đọc ground truth; baseline không đọc. Không run test nào bị chạm.

## 2. Bảng chính (tổ hợp đã chọn, end-to-end trên 4 fault run)

| Phương pháp | Top-1 | Top-3 | MRR | Hạng TB (cond.) | Top-1 owner | Coverage | Hạng C2 | Hạng C3 | Hạng C4 | Hạng C6 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Max anomaly | 3/4 | 4/4 | 0,833 | 1,5 | 4/4 | 1 | 1 | 3 | 1 | 1 |
| Earliest anomaly | 3/4 | 3/4 | 0,775 | 3,25 | 4/4 | 1 | 1 | 10 | 1 | 1 |
| Ngưỡng tĩnh | 3/4 | 3/4 | 0,775 | 3,25 | 4/4 | 1 | 1 | 10 | 1 | 1 |
| Graph-aware simple | 3/4 | 4/4 | 0,833 | 1,5 | 4/4 | 1 | 1 | 3 | 1 | 1 |
| base-manual-auto | 4/4 | 4/4 | 1 | 1 | 4/4 | 1 | 1 | 1 | 1 | 1 |
| SimpleRCA | 3/4 | 3/4 | 0,786 | 2,5 | 3/4 | 1 | 1 | 7 | 1 | 1 |
| BARO | 2/4 | 2/4 | 0,625 | 2,5 | 2/4 | 1 | 1 | 4 | 1 | 4 |
| Mốc hằng | 1/4 | 3/4 | 0,486 | 3,75 | 1/4 | 1 | 2 | 9 | 3 | 1 |
| Mốc ngẫu nhiên | 0/4 | 1/4 | 0,243 | 6 | 0/4 | 1 | 2 | 9 | 9 | 4 |

Cả 4 fault run có incident matched và mọi phương pháp đều ra ranking (coverage 1), nên conditional trùng end-to-end. Mốc hằng đạt đúng mức của bộ case MVP (protocol mục 18.4). Mốc ngẫu nhiên trên 4 run nằm dưới kỳ vọng giải tích (Top-1 0,1; MRR 0,293); với 4 run, độ lệch này không có nghĩa.

Candidate xếp đầu theo case:

| Phương pháp | C2 (đúng: `course`) | C3 (đúng: `ai`) | C4 (đúng: `media`) | C6 (đúng: `identity`) |
| --- | --- | --- | --- | --- |
| Max anomaly | `course` | `ai-worker` | `media` | `identity` |
| Earliest anomaly | `course` | `ai-worker` | `media` | `identity` |
| Ngưỡng tĩnh | `course` | `ai-worker` | `media` | `identity` |
| Graph-aware simple | `course` | `ai-worker` | `media` | `identity` |
| base-manual-auto | `course` | `ai` | `media` | `identity` |
| SimpleRCA | `course` | `notification` | `media` | `identity` |
| BARO | `course` | `media` | `media` | `course` |

## 3. Lựa chọn từng baseline

Luật chọn của `rca-candidates.v1`: số run trúng Top-1 end-to-end, rồi tổng reciprocal rank, rồi `tie_rank`. Bảng đầy đủ của từng baseline (mọi tổ hợp, hạng theo case) ở `tables.md`, mục *Lựa chọn từng baseline*.

| Baseline | Tổ hợp | Kết quả chọn | Ghi chú |
| --- | --- | --- | --- |
| Max anomaly, Earliest anomaly, ngưỡng tĩnh | 1 mỗi baseline | Mặc định | Không có tham số riêng |
| Graph-aware simple | 6 | `max_path_length` 2, `propagation_weight` 0,5 (mặc định) | 4 tổ hợp hòa Top-1 3/4, MRR 0,833; `max_path_length` 1 có MRR 0,812 (C3 hạng 4). Chọn theo `tie_rank` |
| `base-manual-auto` | 8 | `slow_threshold_ms` 1000, `dominant_fraction` 0,5, `max_traces` 10 (mặc định) | Cả 8 tổ hợp 4/4, MRR 1; chọn theo `tie_rank` |
| SimpleRCA | 8 | `k_sigma` 2, `m` 3, tham chiếu 600 s (`tie_rank` 4) | `k_sigma` 2 với tham chiếu 600 s đưa C6 từ hạng 3 lên 1 (3/4); mặc định 2/4. `m` không đổi kết quả (hòa giữa `m` 3 và 2) |
| BARO | 2 | Đoạn trước/sau 600 s (mặc định) | Hòa Top-1 2/4; 600 s có MRR 0,625, 300 s có 0,598 (C6 hạng 4 so với 7) |

SimpleRCA là baseline duy nhất lệch mặc định. Lệch này được báo cáo cạnh kết quả test như protocol mục 15.2.1 yêu cầu. Lý do: ở C6, với `k_sigma` 2, `identity` (đã ngừng) có thêm ít nhất cảnh báo `call_count` của cạnh `identity-postgres` và `latency_p99` (evidence chỉ hiện tối đa 3 mục), đạt 5 cảnh báo so với 4 của `course`; với `k_sigma` 3, `identity` chỉ có cảnh báo im lặng và bộ nhớ (2), xếp sau `course` và `media`.

## 4. Chi phí chẩn đoán của `base-manual-auto` đã chọn (E4)

| Case | N_trace | N_metric_query | N_log_query | N_total | Đúng | Đúng từ artifact | T_base (s) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C2 | 3 | 2 | 0 | 5 | có | 3 | 0,297 |
| C3 | 1 | 2 | 0 | 3 | có | 3 | 0,375 |
| C4 | 3 | 2 | 0 | 5 | có | 3 | 0,258 |
| C6 | 3 | 2 | 0 | 5 | có | 3 | 0,299 |

Artifact thứ 3 là trace đầu tiên được mở, sau hai panel dashboard. Ở cả 4 run, trace đầu tiên đã cho kết luận đúng và các trace sau chỉ xác nhận. Ở C3 chỉ có một trace chậm trong cửa sổ, nên baseline dừng sau 3 artifact.

`T_base` là thời gian chạy luật trên artifact đã export, chưa gồm độ trễ thu thập (protocol mục 15.4). Đây là số cho máy, không so trực tiếp với thời gian của người.

## 5. Graph của run validation

Graph cả run và graph validation với catalogue e01–e29 ở [`evaluations/rca-validation-v1/graph-validation/`](../../../aiops-platform/training/evaluations/rca-validation-v1/graph-validation/): mỗi run một file JSON, kèm `summary.json` và `coverage.md`. Graph của từng incident mà Graph-aware simple dùng nằm trong `predictions/graph-aware-simple-r*/graphs/`.

| Run | Trạng thái | Loại cạnh quan sát | Đơn vị | Trace | Chỉ metric | Thiếu | Cảnh báo |
| --- | --- | --- | --- | --- | --- | --- | --- |
| healthy `normal-mixed` | pass | sync, async, dependency, auth | 44 | 35 | 0 | 9 | 0 |
| healthy `healthy-spike` | warn | sync, async, dependency, auth | 44 | 39 | 1 | 4 | 1 |
| C2 | pass | sync, async, dependency, auth | 44 | 35 | 0 | 9 | 0 |
| C3 | pass | sync, async, dependency, auth | 44 | 39 | 0 | 5 | 0 |
| C4 | pass | sync, async, dependency, auth | 44 | 39 | 0 | 5 | 0 |
| C6 | pass | sync, async, dependency, auth | 44 | 39 | 0 | 5 | 0 |

Cảnh báo của `healthy-spike` là trace bị lấy mẫu (52,5%, protocol bảng F). Đơn vị "thiếu" là cạnh của catalogue không xuất hiện trong run: `gateway → scheduler` và `scheduler-worker → media` vắng ở run khỏe `normal-mixed` và C2 (luồng theo lịch); `gateway → ai` (chỉ thấy qua metric ở `healthy-spike`), `media → identity`, `notification → media-worker`, `notification-worker → media-worker` và `ai → ai-llm-provider` (e22) vắng ở mọi run. Nguyên nhân của từng cạnh vắng chưa kiểm; e22 đáng chú ý vì lời gọi provider ở testbed do `ai-worker` thực hiện (cạnh `ai-worker → ai-llm-provider` có), đúng điểm lệch owner của C3. Chi tiết ở `coverage.md`.

## 6. Error analysis ban đầu

Mỗi dòng là một run bị xếp sai của tổ hợp đã chọn (tổ hợp không được chọn có hạng theo case ở `tables.md`). `base-manual-auto` không có run sai.

| Baseline | Run | Xếp đầu | Hạng của đáp án | Bằng chứng | Giả thuyết |
| --- | --- | --- | --- | --- | --- |
| Max anomaly | C3 | `ai-worker` (điểm 499,8) | 3 (`ai` 0,42) | `edge.duration_p95@ai-worker\|ai-llm-provider` | **Owner khác `service.name`:** độ trễ provider LLM hiện ở cạnh do `ai-worker` gọi, còn ground truth ghi `ai` (owner của provider). Owner-level đúng |
| Graph-aware simple | C3 | `ai-worker` (499,8) | 3 (`ai` 136,7, `course` 167,0) | Như trên; lan truyền qua cạnh sync cộng điểm cho `course` và `ai` nhưng không vượt được `ai-worker` | Như trên. Lan truyền chỉ **cộng** `propagation_weight` × trọng số cạnh × điểm của service bị ảnh hưởng cho bên bị gọi (cả hai ≤ 1) và không giảm điểm của chính triệu chứng, nên bên bị gọi chỉ vượt được khi có bất thường riêng: ngay cả với trọng số 1 (`graph-aware-simple-r2`), `ai` 273,0 vẫn sau `ai-worker` 499,8 và `course` 333,6. Việc graph sync-only không có cạnh `ai-worker → ai` chỉ là phụ |
| Earliest anomaly | C3 | `ai-worker` (cửa sổ vượt đầu tiên bắt đầu 85 s trước `detected_at`) | 10 (`ai` không có cửa sổ vượt) | Như trên | Như trên; `ai` không có điểm nên xếp cuối theo tie-break (`ai` đứng thứ 9 trong thứ tự, sau tất cả trừ `ai-worker`) |
| Ngưỡng tĩnh | C3 | `ai-worker` (2 khóa vượt) | 10 (`ai` 0 khóa) | `service.downstream_latency_p95@ai-worker` vượt 2 s | Như trên |
| SimpleRCA | C3 | `notification` (9 cảnh báo) | 7 (`ai` 3) | P95 span SERVER 9 ms so với tham chiếu 2 ms; `duration_mean` của `notification-postgres` | **Nhiễu nền của luật đếm cảnh báo:** `notification` có nhiều metric và cạnh nên tích lũy cảnh báo nhỏ, nhiều hơn `ai` và `ai-worker`. Đã ghi ở `known_limitations` của `simplerca.v1` (pilot cũng trượt C3 vì `media`) |
| BARO | C3 | `media` (z 48,0) | 4 (`ai` 7,4; `ai-worker` 30,1) | `dep-workload@media-minio` của `media` tăng (z 48) | **Cột thưa và tải biến động:** lượng gọi MinIO của `media` dao động theo tải, nên một bước nhảy cho z lớn vì IQR tham chiếu nhỏ. z 30 của `ai-worker` đến từ CPU; cột latency của cạnh `ai-llm-provider` không nằm trong 3 bằng chứng đầu của `ai-worker` (giả thuyết: cột thưa bị `drop_constant` bỏ, xem `known_limitations` của `baro.v1`; chưa đối chiếu ma trận) |
| BARO | C6 | `course` (bộ nhớ z 6,4) | 4 (`identity` 4,7) | `course_mem`, `ai_*`; `identity` chỉ có `mem` 4,7 và `cpu` 2,0 | **Service bị dừng (giả thuyết, chưa kiểm):** BARO không có tín hiệu im lặng và chỉ bắt lệch lên. Metric của `identity` không hằng hoàn toàn (`mem` z 4,7; `workload` z 1,75) nhưng nhỏ hơn biến động của `course` và `ai`; một phần triệu chứng có thể nằm ở `gateway` (lỗi xác thực, không là candidate) |

Nhóm nguyên nhân:
- **Owner khác `service.name` (C3):** làm trượt cả bốn baseline dựa trên điểm bất thường. Owner-level của chúng đều 4/4. Đây là chỗ ranker đề xuất (tuần 18) có thể tách bằng quan hệ async và owner map, như overview tuần 17 đã ghi.
- **Nhiễu nền khi gộp nhiều tín hiệu nhỏ (SimpleRCA, BARO):** service có nhiều metric hoặc nhiều cạnh có lợi thế.
- **Service im lặng (C6):** baseline nào xử lý `telemetry_silent` (Max anomaly, ngưỡng tĩnh, SimpleRCA) đều đúng; BARO thì không.
- **Triệu chứng ở `gateway`:** không baseline dựa trên điểm bất thường nào trượt vì `gateway`; ở C6, Max anomaly xếp `identity` đầu nhờ tín hiệu im lặng và cạnh `gateway-identity` (quy về `identity` qua owner map). BARO trượt C6 có thể một phần vì triệu chứng nằm ở `gateway` (giả thuyết ở trên).

## 7. Config đã freeze

[`configs/rca-e2-v1.json`](../../../aiops-platform/training/configs/rca-e2-v1.json) (`rca-e2.v1`). Với mỗi baseline, file ghi:
- tổ hợp đã chọn (`combination_id`, `tie_rank`, `overrides`);
- `config_ref`, `analyst_kind`;
- evaluation artifact và file lựa chọn kèm sha256.

Lineage gồm:
- sha256 của tập ứng viên và mười config đã ghim;
- detection artifact, evaluation config, dataset manifest;
- sha256 ledger tại lúc freeze, commit.

Ở test, mỗi baseline chạy bằng config gốc cộng `overrides` (`rca_candidates.apply` hoặc cờ CLI tương ứng). `config_ref` phải bằng giá trị đã freeze.

## 8. Giới hạn

- 4 fault run, một mỗi case: Top-1 chỉ có 5 mức, và hầu hết tổ hợp hòa. 6/7 lựa chọn là mặc định: `tie_rank` quyết định ở 3 baseline (Graph-aware simple, `base-manual-auto`, và SimpleRCA giữa `simplerca-r4` và `simplerca-r7`), BARO quyết bằng MRR, 3 baseline không có tham số. Chênh lệch giữa các baseline không có ý nghĩa thống kê.
- SimpleRCA được chọn qua 8 tổ hợp và thắng mặc định nhờ đúng một run (C6). Đây là ngân sách chọn không đều đã ghi ở `known_risks` của tập ứng viên.
- `base-manual-auto` đúng 4/4 ở mọi tổ hợp, nên validation không phân biệt được các tham số của nó. Rủi ro "baseline mạnh" của overview tuần 17 được xác nhận trên validation.
- Mọi baseline dùng cùng incident fused. Onset của fused quyết định cửa sổ và đoạn tham chiếu, nên chất lượng phát hiện ảnh hưởng mọi baseline như nhau.
- Dòng `setup` của ledger và `configs/rca-e2-v1.json` ghi đường dẫn tuyệt đối của dataset manifest (lúc chấm, runner chưa ghi đường dẫn theo gốc repo). Runner đã sửa để so dataset theo sha256 và `dataset_id`, nên đọc lại ledger từ checkout khác vẫn được; file đã commit không sửa vì sha256 của chúng nằm trong ledger.
- Lệch nhỏ so với `execution` của tập ứng viên (không đổi được vì tập đã ghim):
  - dòng `score` của ledger không lặp sha256 tập ứng viên và detection artifact; hai giá trị này có ở dòng `setup` và mọi bước so lại với `setup`;
  - prediction nằm ở `artifacts/rca-validation-v1/results/<variant>/` (không commit) và bản chép ở `evaluations/rca-validation-v1/predictions/<variant>/`, thay vì `results/rca-validation-v1/` như `execution.variant` ghi;
  - config freeze là một file `rca-e2.v1` cho cả 7 baseline, mỗi baseline có `config_ref` riêng.

## 9. Tái lập

Ba lệnh, chạy trong `aiops-platform/training`:

```bash
uv sync --group baro
uv run aiops-training select-rca-baselines all --runs-dir <experiments/runs>
# Lượt tái lập vào thư mục riêng rồi so:
uv run aiops-training select-rca-baselines all --runs-dir <experiments/runs> \
  --out-dir artifacts/rca-validation-v1-repro --work-dir artifacts/rca-validation-v1-repro-work
uv run aiops-training select-rca-baselines compare --against artifacts/rca-validation-v1-repro
```

`report` sinh lại `tables.md` chỉ từ file đã commit. Mỗi lượt mất khoảng 4 phút; BARO dựng ma trận khoảng 17 s và tốn RSS khoảng 2 GB mỗi run.

## 10. Kết quả tái lập

[`evaluations/rca-validation-v1/reproduction.json`](../../../aiops-platform/training/evaluations/rca-validation-v1/reproduction.json): lượt tái lập chạy trên commit `4a1e3ff`, sau khi commit kết quả lượt chính.
- Prediction của 29/29 tổ hợp (kể cả hai mốc) cùng sha256, Top-1 và MRR giống nhau.
- File lựa chọn của 7 baseline giống hệt.
- Hai lượt khác nhau ở `code_tree`, vì `configs/rca-e2-v1.json` đã được thêm vào `configs/`. Code baseline và runner giống nhau.
- Thời gian chạy (`T_base`) và graph không đưa vào phép so.
