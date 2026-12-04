# Sanity check phân tích final test v1

> **Task:** `task-06_analyze-test-runs-and-sanity-check` (tuần 19).
>
> **Trạng thái:** chạy ngày 04/12/2026 trên checkout của merge commit freeze `599f9a0`, sau campaign test (task-05, PR #141). Mọi mục kiểm đạt; độ thực chỉ được chấm và báo, không phải gate (mục 6). Tài liệu này không báo kết quả phát hiện hay RCA; bảng kết quả và phân tích RQ thuộc tuần 20.
>
> **Tài liệu liên quan:** [final-test-preregistration-v1](final-test-preregistration-v1.md) mục 1.1, 1.3, 4; [dataset-v1](dataset-v1.md) mục 6; [evaluation-protocol-v1](evaluation-protocol-v1.md) mục 6.1.1 bảng F, 6.3, 6.4. Artifact và bằng chứng ở [`aiops-platform/training/evaluations/final-test-v1/`](../../../aiops-platform/training/evaluations/final-test-v1/README.md).

## 1. Thủ tục đã chạy

Theo bản đăng ký trước mục 1.3 và `experiments/freeze/README.md` (phần "Phân tích (task-06)"):

1. Checkout `~/DATN/wt-frozen-final-test-v1` (detached tại `599f9a0`, môi trường `uv sync --frozen --group baro`). Chép `dataset-v1.json` của `main` sau PR #141 vào working tree. `ledger.jsonl` ở đó đã trùng từng byte với bản trên `main`. Thư mục `runs/` của campaign không bị sửa: `prepare` chép artifact sang thư mục làm việc ngoài repo.
2. `final-analysis.sh prepare` lần lượt cho 22 run test. Bắt đầu 02:26Z, xong 04:40:46Z; run đầu chạy lại lúc 04:57Z sau sự cố bên dưới.
3. `check-dataset.mjs` → `final-analysis.sh rca-runs`: **16 fault run**, không slot nào bị loại (stderr rỗng).
4. `final-analysis.sh evaluate … --rca-runs … --e1-dataset dataset-v1.json --final-test`: E1, chấm RCA 7 điều kiện × 8 phương pháp, E5, `compare-rca`, `compare-variants`, `compare-family`, E4. Bản giữ là lần evaluate sau khi chạy lại run đầu (05:04:56–05:06:47Z, mục "Sự cố vận hành").

`prepare` và `evaluate` tự chạy `freeze.mjs check --allow-test-runs --require-external` và kiểm HEAD là commit freeze trước khi làm. Driver gọi các bước trên ở `final-test-v1/analysis/driver.sh`, log ở `analysis/driver.log`.

**Phạm vi so với card.** Card task-06 (lập trước bản đăng ký) ghi "không chạy E3/E5". Thủ tục đã freeze lại là một khối: `prepare` dựng luôn biến thể E3 và kết quả engine E5, `evaluate` chấm luôn E3–E5. Muốn tách thì phải sửa `final-analysis.sh` sau freeze. Vì vậy task-06 chạy trọn thủ tục: cùng code và cùng config thì chạy bây giờ hay ở tuần 20 cho cùng output. Bản đăng ký mục 5 điểm 5 cũng viết "khi task-06 tổng hợp E1–E5". Rủi ro chọn trên test thấp: code và config khóa bằng commit và sha256, seed bootstrap cố định, `freeze.mjs` kiểm lineage của artifact. Task-06 chỉ kiểm thủ tục chạy trọn và đọc khung artifact (mục 2), không báo kết quả E1–E5. Log `work/logs/analyze-*.log` và `summary.md` trong thư mục làm việc (ngoài Git) in sẵn hạng 1 của từng phương pháp; xem phần sự cố bên dưới về lần duy nhất một log như vậy được mở. Card ghi đường dẫn `evaluations/test-v1/`; output đặt ở `evaluations/final-test-v1/`, vì đó là đường dẫn bản đăng ký chỉ định và là đường dẫn được phép sau freeze (pha B của `freeze.mjs check`).

**Sự cố vận hành: hai tiến trình chồng nhau ở run đầu.**

- 02:26:21Z, driver lần 1 (chạy bằng `setsid nohup`) bắt đầu `prepare` run `test-c2-normal-mixed-s3001-20261202t185200z`. Lệnh chờ của người chạy theo dõi nhầm PID (tiến trình shell bao ngoài, không phải driver), nên báo driver đã dừng trong khi nó vẫn chạy. Log của driver lúc đó chưa có dòng lỗi.
- Người chạy tưởng driver đã dừng, nên chạy tay `prepare` cho cùng run (`bash -x`). Hai tiến trình chạy song song, trái quy ước một lệnh nặng mỗi lúc:
  - driver lần 1 sinh 6 biến thể E3 (`degrade`, 02:26:44–02:28:14Z);
  - lần chạy tay bỏ qua `degrade` vì thư mục đã có, chạy `analyze` `rq4-full` (xong 02:27:34Z), rồi tới các biến thể.
- Khoảng 02:28:14Z, driver lần 1 tới bước `analyze rq4-trace-keep50` thì bị chặn ở bước input (`mã 10: … rq4-trace-keep50 đã tồn tại`, bước này không cho ghi đè) và thoát với lỗi `analyze … rq4-trace-keep50 lỗi`. Log `analyze` của điều kiện đó bị hai tiến trình ghi chồng.
- **Xử lý:**
  - cất mọi output của run này (bản chép, biến thể E3, pipeline, E5, log) và bản evaluate đầu ra ngoài Git;
  - chạy lại `prepare` cho run này bằng một tiến trình duy nhất, rồi `rca-runs` và `evaluate` toàn bộ (`analysis/driver-rerun-run1.sh`).
  - Kết quả so với bản cũ ở mục 2. Các run còn lại chạy qua `systemd-run --user` bằng một tiến trình (`analysis/driver.log`); script bỏ qua điều kiện đã `completed`.
  - Log của lần 1 và log `analyze` bị ghi chồng ở `analysis/attempt1/`.
- **Mở log có kết quả:** khi điều tra sự cố, log `analyze` bị ghi chồng nói trên được mở. Log này in sẵn hạng 1 của các phương pháp cho một incident của run này. Không có gì được chọn hay đổi theo nội dung đó: code và config đã khóa, và thủ tục chạy lại đúng như đăng ký.
- Chấm độ thực (`analysis/realism.sh`, mục 6) chạy song song với `prepare` (02:30–02:37Z), cũng trái quy ước một lệnh nặng mỗi lúc. Hai việc không dùng chung file. Ảnh hưởng duy nhất là thời gian chạy, và thời gian đo ở đây không dùng cho RQ5.

## 2. Kết quả pipeline

| Kiểm | Kết quả |
| --- | --- |
| Pipeline manifest (`analyze`) | 118/118 `completed`, `exit_code` 0 (22 `rq4-full` + 16 × 6 biến thể E3). Lần `analyze` lỗi duy nhất là của driver lần 1 ở run đầu (mục 1), đã chạy lại |
| Commit, code sạch | mọi manifest: `599f9a0`, `dirty` = false |
| sha256 config trong manifest so với freeze manifest | mọi manifest có đúng 6 file, khớp cả 6: `detector-e1-v1.json`, `incident-e1-v1.json`, `baselines/dataset-v0-w30.json`, `rca-engine-v1.json`, `rca-e2-v1.json`, `rca-engine-dev-v1.json` |
| Incident của 4 detector (`rq4-full`) | đủ cho 22 run; biến thể E3 có incident `fused` |
| Kết quả engine E5 (4 ablation + robust z) | đủ cho 16 fault run; file kết quả khớp sha256 ghi trong manifest E5 |
| Evaluation artifact (script đọc khung, không đọc metric) | E1: 4 detector × 22 run eligible; RCA: 69 artifact (7 điều kiện × (detection + 8 phương pháp), 4 ablation E5, detection và engine của E5 robust z), mỗi artifact 16 run eligible; mọi artifact `final_test` = true, `lineage.analysis_code_commit` = `599f9a0`, `analysis_code_dirty` = false; đủ 9 output so sánh |
| Chạy lại run đầu so với bản cũ (`analysis/compare_rerun.py`, output `analysis/rerun-run1-compare.json`) | bản chép telemetry và 6 biến thể E3: trùng từng byte (manifest JSON trùng nội dung, chỉ khác mốc thời gian). Pipeline, E5, 82 file evaluate: trùng nội dung, kể cả incident, xếp hạng, kết quả chấm, CI, p. Chỉ khác số đo thời gian/bộ nhớ (`T_base_seconds`, `matrix_seconds`, `max_rss_mb`, `T_engine_seconds`, `t_base_seconds` trong chi phí E4) và sha256/ID suy từ manifest có mốc thời gian. Output cũ không bị hỏng; bản giữ là bản chạy lại |
| Output so sánh (`compare/*.json`, không ghi commit) | chạy lại 8 lệnh `compare-*` tại commit freeze trên các artifact `rca/*.json`: trùng output (bỏ trường thời gian), như cách kiểm ở `freeze/README.md` |
| `freeze.mjs check --allow-test-runs` | worktree freeze sau khi có output (`--require-external`): không lỗi. Nhánh task-06: không lỗi, cả với bản `freeze.mjs` lấy từ commit freeze |

**Thời gian chạy** đo ở đây (stack Docker đã dừng, nhưng máy đang chạy việc khác, có lúc chấm độ thực chạy song song) **không dùng cho RQ5/E4**. Benchmark runtime chạy lại trên máy rảnh ở tuần 20 (card task-06, mục rủi ro).

## 3. Ground truth

- 16 fault run: `RunGroundTruth` `valid` (gate của runner và `run_status` trong `ground-truth.json`, `run_id` khớp); `scenario_id` của ground truth và `spec.fault.case` khớp case của slot; `verify-raw-ground-truth` (Gate M3) đạt ở cả 16, kiểm ngay sau từng run trong campaign (`campaign/campaign.jsonl`).
- 6 run khỏe: `RunGroundTruth` `valid`; `spec.fault` = null, `fault_type` = `none`; `fault_id`, `fault_target`, `fault_start`, `fault_end` đều null; không có bước kiểm Gate M3.

## 4. Chất lượng dữ liệu

- 22/22 run có quality `pass` (16 run) hoặc `partial` (6 run). Mọi lý do `partial` thuộc bảng F mục 6.1.1:
  - `telemetry_silent:identity`: 4 run C6, khoảng im lặng nằm trong biên của `eligibility.v1` (dataset-v1 mục 6);
  - `duplicates`: `test-c3-healthy-spike-r5` và `test-healthy-normal-mixed-1`, mỗi run 1 dòng log trùng.
- Bước `quality` do `analyze` chạy lại trên bản chép cho đúng trạng thái và đúng lý do như quality report của runner ở cả 22 run.
- `eligibility.v1`: 22/22 eligible, `trace_variants` = `full`. **4 slot cao điểm** (`align_peak`) giữ trace đầy đủ theo nhánh "sửa export" của luật task-03 (dataset-v1 mục 4.1). Độ phủ ứng viên 0,997–0,998, nên tập run RCA không phải thu về 12 fault run.

## 5. Leakage

| Kiểm | Cách kiểm | Kết quả |
| --- | --- | --- |
| Pipeline không đọc ground truth | Test trên code freeze: `test_only_evaluation_and_ground_truth_read_ground_truth`, `test_detector_and_lifecycle_never_import_ground_truth`, `test_graph_never_reads_ground_truth_or_evaluation`, `test_truth_fields_only_inside_evaluation_and_ground_truth`, `test_api_refuses_test_run_without_final_test_before_reading_truth` và `test_baseline_leakage.py` | 21/21 test đạt (`sanity/leakage-tests.txt`) |
| | Giới hạn: `prepare` chép `ground-truth.json` vào `work/runs/<run>/`, ngay cạnh thư mục `telemetry/` mà `analyze` nhận. `analyze` có đọc `run-manifest.json` ở thư mục cha (file này chứa `spec.fault`), nhưng code chỉ lấy `run_id` và `steps.export.started_at` (mốc truy vấn). Không kiểm được điều này bằng cách soi thư mục output; bằng chứng là các test ở dòng trên, chạy trên đúng code freeze | — |
| Baseline z fit trên train | `apply-baseline` của mọi lần `analyze` ghi `baseline_fit_runs` | 4 run train của dataset v0; Isolation Forest cũng fit trên đúng 4 run đó (metadata model) |
| Feature, baseline theo dataset | `aiops-training check-leakage --dataset dataset-v1.json --baseline baselines/dataset-v0-w30.json --features-subdir telemetry/features-w30` trên 32 run (10 train/validation, 22 test; feature test của `rq4-full`) | không lỗi: không run nào thuộc nhiều split, không cột truth trong feature, cùng version feature và cửa sổ 30 s, mốc thời gian theo `query_started_at` |
| Không có config chọn sau `frozen_at` | sha256 trong pipeline manifest so với freeze manifest; `freeze.mjs check` (config, code, tài liệu đóng băng không đổi sau freeze) | khớp, không lỗi |
| Ngày log Moodle không trùng giữa split | Đọc ngày từ chính file kế hoạch (sha256 khớp `dataset-v1.json`), so với `day_split` | mỗi kế hoạch chỉ dùng ngày của split mình; ba split rời nhau; không kế hoạch nào dùng ngày hold-out (60–90); kế hoạch của cả 32 run (sha256 trong `workload-manifest.json`) thuộc đúng split của run. Ngày test trùng với kế hoạch đã chấm độ thực hoặc đã dùng ở pilot: giới hạn ở mục 6 |

Ngày theo kế hoạch: train `normal-mixed` 36, 42, 31, 48; train `healthy-spike` 39, 26, 33, 20; validation `normal-mixed` 6, 52, 29, 13; validation `healthy-spike` 46, 41, 19, 44; test `normal-mixed` nhóm 1: 30, 43, 35, 28; nhóm 2: 58, 4, 23, 21; nhóm 3: 55, 3, 34, 53; test `healthy-spike` 40, 32, 45, 37.

Lần chạy `check-leakage` đầu tiên báo lỗi ở 10 run train/validation: thư mục kiểm dựng bằng symlink chỉ có telemetry, mà feature của các run này lấy mốc truy vấn từ `run-manifest.json`. Thêm `run-manifest.json` vào thư mục kiểm thì không còn lỗi. Đây là lỗi cách dựng thư mục kiểm, không phải lỗi dữ liệu.

## 6. Độ thực workload của run test

Chấm traffic học viên của cả 22 run bằng `validate-realism.mjs` của checkout freeze, theo profile của từng run, cùng hold-out và mã chấm như workload-realism-report-v1 mục 11 (bản đăng ký mục 4). Không chọn run để báo. Ngưỡng v1, v2 không đổi.

| Nhóm | Run | V1 (đạt cả 7) | V2 đạt |
| --- | ---: | ---: | ---: |
| Run khỏe | 6 | 0/6 | **6/6** |
| Fault run | 16 | 0/16 | 15/16 |
| Tổng | 22 | 0/22 | **21/22** |

| Slot | Phiên | V1 (đạt/7) | V2 điểm / `tau` (đại lượng có thứ hạng cao nhất) | V2 |
| --- | ---: | --- | --- | --- |
| `test-c2/c3/c4-normal-mixed-r2…r4` (9 run, nhóm 1) | 1.149–1.150 | 5/7 (trượt: JSD, trung vị thời lượng) | 0,646–0,649 / 0,987–0,988 (JSD) | đạt |
| `test-c6-normal-mixed-r2`, `-r3`, `-r4` | 841 | 4/7 (thêm KS thao tác/phiên) | 0,647–0,657 / 0,988 (JSD) | đạt |
| `test-c2-healthy-spike-r5` | 3.746 | 2/7 | **1,000 / 0,987** (KS thao tác/phiên) | **không** |
| `test-c3-healthy-spike-r5`, `test-c4-healthy-spike-r5` | 3.746 | 5/7 (trượt: trung vị thời lượng, trung vị think) | 0,707 / 0,987 (KS think) | đạt |
| `test-c6-healthy-spike-r5` | 2.878 | 5/7 | 0,711 / 0,989 (KS think) | đạt |
| `test-healthy-normal-mixed-1` (nhóm 1) | 1.149 | 5/7 (trượt: JSD, trung vị thời lượng) | 0,649 / 0,988 (JSD) | đạt |
| `test-healthy-normal-mixed-2` (nhóm 2) | 1.279 | 4/7 (trượt: JSD, KS và trung vị thời lượng) | 0,871 / 0,988 (KS think) | đạt |
| `test-healthy-normal-mixed-3` (nhóm 3) | 1.258 | 5/7 (trượt: trung vị thời lượng, trung vị think) | 0,948 / 0,988 (trung vị think) | đạt |
| `test-healthy-healthy-spike-1…3` | 3.746–3.747 | 5/7 (trượt: trung vị thời lượng, trung vị think) | 0,707–0,710 / 0,987 (KS think) | đạt |

Điểm từng run ở `sanity/realism/<run_id>.json` và `sanity/sanity-check.json`.

Đọc kết quả:

- **V1: 0/22**, đúng như đã biết trước (0/10 run train/validation, bản đăng ký mục 4): ngưỡng cố định của v1 chặt hơn dao động của chính log thật (workload-realism-report-v1 mục 10).
- **Run khỏe đạt v2 6/6**, kể cả hai kế hoạch `normal-mixed` mới (nhóm 2, 3). Điểm của nhóm 3 (0,948) sát `tau` nhất; nhóm 3 cũng là nhóm có tỉ số đỉnh/trung bình cao (dataset-v1 mục 3).
- **Fault làm đổi hành vi phiên, nên điểm của fault run phản ánh cả tác động của fault:**
  - `test-c2-healthy-spike-r5` trượt v2: 1.734/3.747 phiên học viên (46%) kết thúc vì `too_many_errors` (ở run khỏe `healthy-spike`: 0), vì C2 làm cạn pool `course` đúng đoạn cao điểm. Phiên dừng sớm làm lệch số thao tác và thời lượng phiên. Run này vẫn thuộc dataset: độ thực không phải gate của mục 8.6 (bản đăng ký mục 4).
  - Run C6 có ít phiên quan sát được hơn (841 so với 1.149; 2.878 so với 3.746): identity bị pause nên đăng nhập lỗi (`auth_failed`: 309/1.150 phiên học viên ở `test-c6-normal-mixed-r2`, đúng bằng 1.150 − 841). Phiên không có thao tác sau bước đăng nhập rơi khỏi tập quan sát (workload-realism-criteria-v2 mục 4, điểm 3). Phần còn lại vẫn đạt v2.
- Kết luận "giống thật theo v2" chỉ áp cho traffic học viên, đo trên run khỏe, kèm các giới hạn của workload-realism-report-v1 mục 12. Hai nguồn đơn giản đã đo trước (điểm 1,000 ở cả hai profile), không chạy lại.

**Hậu kiểm 04/12/2026 (sau khi merge PR #142): ngày log trùng với dữ liệu đã xem hoặc đã dùng để phát triển.** Phát hiện khi viết explanations-v2 (README mục 35) và review sau đó; kiểm bằng file kế hoạch và `workload-manifest.json` của run.

- **Độ thực.** Theo định nghĩa ở workload-realism-report-v1 mục 11 (giới hạn "Một số ngày đã được xem trước"), một ngày là "đã xem" nếu nó thuộc một nhóm 4 ngày đã được đo độ thực trước khi đăng ký v2.
  - Kế hoạch `normal-mixed` test nhóm 1 (ngày 30, 43, 35, 28) có chung ngày 30 và 43 với `moodle-normal-mixed-k4-v1` (ngày 30, 43, 52, 42; chấm ở `r2`, report mục 2, 4, 10).
  - Kế hoạch `healthy-spike` test (ngày 40, 32, 45, 37) có chung ngày 40 với `moodle-healthy-spike-k4-v1` (ngày 40, 46, 39, 26; đo v1 ở report mục 5).
  - Vì vậy "chấm trên nhóm ngày chưa ai xem" đúng với 4/4 ngày của nhóm 2 và nhóm 3 (`test-healthy-normal-mixed-2`, `-3`, cả hai đạt v2), 2/4 ngày với 13 run dùng nhóm 1, 3/4 ngày với 7 run `healthy-spike`. Điểm v2 mức kế hoạch của cả ba kế hoạch `normal-mixed` test thì đã biết trước khi chạy (bản đăng ký mục 7 điểm 11).
- **Nền tải trùng với run dùng để phát triển.** Spec không ghi `plan` thì runner dùng mặc định `moodle-<profile>-k4-v1` (`experiments/lib/spec.mjs`, `planPath`).
  - Các run pilot (gồm `pilot-c2-normal-mixed-s23-20261120t075709z`, run có output E3 đã xem trước khi đăng ký, bản đăng ký điểm 1) và run demo M4 phát lại `moodle-normal-mixed-k4-v1`; run pilot cao điểm phát lại `moodle-healthy-spike-k4-v1`.
  - Engine được phát triển trên các run pilot (bản đăng ký điểm 8). Vì vậy 13 run test dùng nhóm 1 phát lại một phần đúng những phiên Moodle đã có trong dữ liệu phát triển: 2/4 ngày; phiên đầu tiên của `pilot-c2-normal-mixed-s23` và `test-c6-normal-mixed-r2` cùng là `user195#13@d30`. 7 run `healthy-spike` trùng 1/4 ngày.
  - Detector, baseline z và Isolation Forest không fit trên ngày nào của phần test: baseline và model fit trên 4 run train (mục 5), và không cấu hình nào được chọn sau `frozen_at`. Nhưng nền tải của tập test không hoàn toàn mới so với lúc phát triển engine. Seed, `run_id`, thời điểm chạy khác nhau, còn lịch lỗi mặc định và case thì có thể trùng (C2 `normal-mixed` ở pilot và test). Mức ảnh hưởng tới kết quả RCA chưa đo được.
- **Công bố trước:** bản đăng ký mục 7 điểm 10 đã ghi kế hoạch pilot cao điểm chung ngày 40 với spike test, nhưng ở góc export trace. Việc nhóm 1 trùng ngày 30, 43 và việc nền tải trùng dữ liệu phát triển **chưa có** trong 15 điểm công bố trước. Đây là sai lệch phát hiện sau khi đã có output (chưa đọc kết quả E1–E5), và phải nêu khi viết kết quả ở tuần 20, cả cho độ thực lẫn cho E2–E5.

## 7. Tái lập

```bash
# Trên checkout của merge commit freeze, sau khi chép dataset-v1.json của main (bản đăng ký mục 1.3).
A=aiops-platform/training/evaluations/final-test-v1/analysis
$A/setup.sh <checkout freeze> <runs train/validation> ~/DATN/final-analysis-v1  # runs/, leak-runs/, test-run-ids.txt
$A/driver.sh       # prepare 22 run, rca-runs, evaluate (đường dẫn ~/DATN/... ghi cứng)
$A/realism.sh      # độ thực 22 run
cd aiops-platform/training
uv run --frozen aiops-training check-leakage --dataset ../experiments/datasets/dataset-v1.json \
  --runs-dir ~/DATN/final-analysis-v1/leak-runs --baseline baselines/dataset-v0-w30.json \
  --features-subdir telemetry/features-w30
uv run --frozen pytest -p no:cacheprovider -v tests/test_baseline_leakage.py \
  "tests/test_detection_harness.py::test_only_evaluation_and_ground_truth_read_ground_truth" \
  "tests/test_detection_harness.py::test_api_refuses_test_run_without_final_test_before_reading_truth" \
  "tests/test_anomaly.py::test_detector_and_lifecycle_never_import_ground_truth" \
  "tests/test_graph.py::test_graph_never_reads_ground_truth_or_evaluation" \
  "tests/test_rca_harness.py::test_truth_fields_only_inside_evaluation_and_ground_truth"
# Sanity check: đọc output, in JSON, thoát 1 khi có mục không đạt
uv run --frozen python evaluations/final-test-v1/sanity/sanity_check.py --repo <checkout freeze> \
  --runs-dir ~/DATN/final-analysis-v1/runs --work ~/DATN/final-analysis-v1/work \
  --check-dataset <check-dataset.json> --campaign evaluations/final-test-v1/campaign/campaign.jsonl \
  --leakage <check-leakage.json> --realism-dir <realism> --evaluations evaluations/final-test-v1 \
  --frozen-commit 599f9a08f1ee998ffcf60f830a30b72f5c905fc0
```

`runs/` gồm symlink tới 32 run của `dataset-v1.json`: 22 run test ở `runs/` của checkout freeze, 10 run train/validation ở checkout của task-04 tuần 15. `check-dataset.mjs` cần đủ 32 run thì `rca-runs` mới chạy. Thư mục làm việc đầy đủ (1,3 GB: bản chép telemetry, biến thể E3, prediction) giữ ngoài Git cho tuần 20. sha256 của mọi file prediction (`RcaIncidentResult`, `timings.jsonl`, manifest E5) ở `final-test-v1/pipeline/predictions-sha256.json`.
