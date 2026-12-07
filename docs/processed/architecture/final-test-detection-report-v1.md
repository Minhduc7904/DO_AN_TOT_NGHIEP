# Kết quả phát hiện và độ thực workload trên test v1

> **Task:** `task-02_report-detection-and-test-workload` (tuần 20), [card](../plan/weekly/week-20_2026-12-13_to_2026-12-19/task-02_report-detection-and-test-workload.md).
>
> **Trạng thái:** viết ngày 07/12/2026 từ evaluation artifact đã freeze ở [`aiops-platform/training/evaluations/final-test-v1/`](../../../aiops-platform/training/evaluations/final-test-v1/README.md). Artifact sinh trên checkout của merge commit freeze `599f9a0` (task-06 tuần 19). Không chạy lại `evaluate-detection` hay `validate-realism.mjs`; không thêm phép kiểm.
>
> **Tài liệu liên quan:**
> - [Bản đăng ký trước](final-test-preregistration-v1.md): mục 2.1 (E1), 4 (độ thực), 6 (luật báo cáo), 7 (công bố trước), 11.
> - [Sanity check](final-test-sanity-check-v1.md): mục 4 (chất lượng), 6 (độ thực, hậu kiểm ngày log trùng).
> - [detection-validation-report-v1](detection-validation-report-v1.md) mục 7; [workload-realism-report-v1](workload-realism-report-v1.md) mục 11–12; [dataset-v1](dataset-v1.md).
>
> **Bảng:** mọi bảng chép nguyên văn từ output của script task-01 (`final-test-v1/report/out/tables/`), nằm giữa marker `<!-- table:… -->`. Lệnh `render.py check` dựng lại bảng từ artifact và so với tài liệu này (mục 8).

## 0. Đọc nhanh

- **Mẫu số:** 22 run test (16 fault run, 6 run khỏe), cả 22 eligible, không run nào bị loại. Một slot có run bị thay vì phiên điều khiển bị đóng trước khi fault bật (mục 1).
- **Kết quả phát hiện (E1):**
  - Cả bốn detector (`fused`, ngưỡng tĩnh `loose`, robust z, Isolation Forest) phát hiện 16/16 fault run.
  - Cả bốn có 0 báo động giả trên 6 run khỏe (4,29 giờ) và trong đoạn cao điểm của 3 run `healthy-spike` (0,5 giờ).
  - FP chỉ nằm trên fault run. `fused`, ngưỡng tĩnh, robust z: 2 incident trùng trong khoảng ghép của C3. Isolation Forest: thêm 2 incident trước khi fault bật (C3, C4).
  - Độ trễ phát hiện từ 62 s đến 454 s; C3 chậm nhất (149–454 s).
- **Chỉ mô tả:** bản đăng ký mục 2.1 không đặt phép kiểm cho E1. Tài liệu này không viết detector nào "tốt hơn", "kém hơn" hay "ngang" detector nào.
- **Độ thực traffic học viên:** v1 đạt 0/22 run, v2 đạt 21/22. Run trượt v2 là `test-c2-healthy-spike-r5`, vì fault C2 làm 46% phiên học viên dừng sớm.
- **Giới hạn chính:**
  - 16 fault run không độc lập (công bố trước điểm 14).
  - Không có báo động giả nào trên run khỏe, nên CI của báo động giả/giờ khỏe và healthy-run FPR suy biến về [0; 0]; CI recall [1; 1] cũng suy biến vì không có FN (mục 2.1, 2.2).
  - Kế hoạch tải test nhóm 1 và spike test chung một số ngày log với dữ liệu đã xem khi phát triển. Điều này chưa có trong công bố trước (mục 5).

## 1. Dữ liệu và mẫu số

- **Run:** phần test của `dataset-v1` gồm 16 fault run (C2, C3, C4, C6 × lần lặp 2–5; lần lặp 5 ở cao điểm `healthy-spike`) và 6 run khỏe (3 `normal-mixed`, 3 `healthy-spike`). E1 chấm mọi run eligible của phần test (bản đăng ký mục 1.1).
- **Loại và thay:**
  - Không run nào bị loại.
  - Slot `test-c2-normal-mixed-r4` có một run bị thay: `test-c2-normal-mixed-s3003-20261203t031910z`. Run này `aborted` sau 1.015 s workload, khi fault chưa bật (lịch bật ở giây 1.080), vì phiên terminal điều khiển campaign bị đóng.
  - Run thay cùng seed và cấu hình slot (dataset-v1 mục 6.2, protocol mục 8.6). Run bị thay không được chấm.
- **Chất lượng:** 16 run `pass`, 6 run `partial`. Lý do `partial` đều thuộc bảng F (sanity check mục 4):
  - `telemetry_silent:identity` ở 4 run C6;
  - một dòng log trùng ở `test-c3-healthy-spike-r5` và `test-healthy-normal-mixed-1`.
- **Trace:** cả 22 run có `trace_variants` = `full`, kể cả 4 slot cao điểm (sanity check mục 4). Vì vậy không có run nào có trace bị loại hay là mẫu, và không phải ghi tên run nào theo bản đăng ký mục 1.1.

<!-- table:e1-denominators -->
**E1: mẫu số (protocol mục 20.6)**

| Detector | Slot | Run eligible | Bị loại | Loại theo lý do | Quality | Run bị thay | K | R theo case | Version |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fused | 22 | 22 | 0 | không | partial 6; pass 16 | test-c2-normal-mixed-r4 (1): test-c2-normal-mixed-s3003-20261203t031910z | 4 | C2 4; C3 4; C4 4; C6 4 | detector-e1.v1, incident-e1.v1 |
| static | 22 | 22 | 0 | không | partial 6; pass 16 | test-c2-normal-mixed-r4 (1): test-c2-normal-mixed-s3003-20261203t031910z | 4 | C2 4; C3 4; C4 4; C6 4 | detector-e1.v1, incident-e1.v1 |
| robust_z | 22 | 22 | 0 | không | partial 6; pass 16 | test-c2-normal-mixed-r4 (1): test-c2-normal-mixed-s3003-20261203t031910z | 4 | C2 4; C3 4; C4 4; C6 4 | detector-e1.v1, incident-e1.v1 |
| iforest | 22 | 22 | 0 | không | partial 6; pass 16 | test-c2-normal-mixed-r4 (1): test-c2-normal-mixed-s3003-20261203t031910z | 4 | C2 4; C3 4; C4 4; C6 4 | detector-e1.v1, incident-e1.v1 |

- Loại theo lý do và run bị thay ghi `lý do/slot (số run): tên run`.
- Nguồn: e1/<detector>.json: `summary.n_slots`, `summary.eligible_run_ids`, `summary.excluded_count`, `summary.excluded_by_reason`, `summary.included_by_quality`, `summary.replaced_runs`, `summary.K`, `summary.R`, `detector_config_version`, `incident_config_version`
<!-- /table:e1-denominators -->

**Đọc FP và báo động giả:** artifact có hai cách đếm, theo `evaluation/detection/matching.py`.
- **FP:** mọi incident trong evaluation interval không phải incident được ghép. Gồm cả incident thứ hai nằm trong khoảng ghép `[fault_start, fault_end + 75 s]`, nhãn `fp_duplicate`.
- **Báo động giả** (`false_alarms`, `false_alarms_per_hour`): chỉ đếm incident ngoài khoảng ghép (`fp_before_fault`, `fp_after_late_tolerance`). Mẫu số trừ đúng khoảng đó; tổng thời gian phơi nhiễm là 12,72 giờ trên 22 run.
- Hệ quả: precision giảm khi có `fp_duplicate`, còn báo động giả/giờ thì không. Trên run khỏe, mọi incident là FP và cũng là báo động giả.

## 2. E1: kết quả đăng ký

### 2.1. Báo động giả trên run khỏe và đoạn cao điểm

Chỉ số chính (1) của bản đăng ký mục 2.1.

<!-- table:e1-healthy -->
**E1: báo động giả trên 6 run khỏe test và đoạn cao điểm healthy-spike**

| Detector | Báo động giả/giờ khỏe (gộp) | Healthy-run FPR (gộp) | normal-mixed: incident FP / giờ | normal-mixed: run có FP | healthy-spike: incident FP / giờ | healthy-spike: run có FP | Cao điểm healthy-spike: báo động giả / giờ |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fused | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 / 2,14 h = 0,000 | 0/3 | 0 / 2,15 h = 0,000 | 0/3 | 0 / 0,50 h = 0,000 |
| static | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 / 2,14 h = 0,000 | 0/3 | 0 / 2,15 h = 0,000 | 0/3 | 0 / 0,50 h = 0,000 |
| robust_z | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 / 2,14 h = 0,000 | 0/3 | 0 / 2,15 h = 0,000 | 0/3 | 0 / 0,50 h = 0,000 |
| iforest | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 / 2,14 h = 0,000 | 0/3 | 0 / 2,15 h = 0,000 | 0/3 | 0 / 0,50 h = 0,000 |

- CI chỉ có ở số gộp; theo profile và cao điểm là số đo thô.
- 3 run khỏe healthy-spike dùng chung một kế hoạch phiên (công bố trước điểm 5).
- Nguồn: e1/<detector>.json: `summary.healthy`, `summary.healthy.by_profile`, `summary.peak`, `bootstrap.statistics.fp_per_healthy_hour`, `bootstrap.statistics.healthy_run_fpr`
<!-- /table:e1-healthy -->

![E1: báo động giả mỗi giờ trên run khỏe, CI 95%](../../../aiops-platform/training/evaluations/final-test-v1/report/out/figures/e1-false-alarms.svg)

- Cả bốn detector có 0 incident trên 6 run khỏe: 4,29 giờ evaluation interval, gồm 2,14 giờ `normal-mixed` và 2,15 giờ `healthy-spike`.
- Cả bốn cũng có 0 báo động giả trong đoạn cao điểm 600 s của 3 run `healthy-spike` (0,5 giờ). Healthy-run FPR 0/6 ở cả bốn.
- **CI [0; 0] là suy biến, không phải độ chính xác.** Bootstrap lấy mẫu lại theo run. Khi không run nào có sự kiện, mọi mẫu lại đều bằng 0, nên CI không thể hiện được bất định. Số đo chỉ nói rằng trong 4,29 giờ này không có báo động giả nào; nó không nói tỉ lệ thật bằng 0.
- Hai profile có số đo như nhau ở cả bốn detector.

### 2.2. Recall, precision, F1 và báo động giả trên mọi run

Chỉ số kèm của mục 2.1.

<!-- table:e1-pooled -->
**E1: phát hiện gộp trên run test (CI 95% bootstrap)**

| Detector | Fault run | Run khỏe | TP | FP | FN | Recall | Precision | F1 | Báo động giả/giờ (mọi run) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fused | 16 | 6 | 16 | 2 | 0 | 1,000 [1,000; 1,000] | 0,889 [0,800; 1,000] | 0,941 [0,889; 1,000] | 0,000 [0,000; 0,000] |
| static | 16 | 6 | 16 | 2 | 0 | 1,000 [1,000; 1,000] | 0,889 [0,800; 1,000] | 0,941 [0,889; 1,000] | 0,000 [0,000; 0,000] |
| robust_z | 16 | 6 | 16 | 2 | 0 | 1,000 [1,000; 1,000] | 0,889 [0,800; 1,000] | 0,941 [0,889; 1,000] | 0,000 [0,000; 0,000] |
| iforest | 16 | 6 | 16 | 4 | 0 | 1,000 [1,000; 1,000] | 0,800 [0,667; 0,941] | 0,889 [0,800; 0,970] | 0,157 [0,000; 0,315] |

- Chỉ mô tả: không kết luận detector nào tốt hơn (bản đăng ký mục 2.1).
- Báo động giả/giờ (mọi run) là `false_alarms_per_hour`: báo động giả trên tổng giờ giám sát của cả fault run lẫn run khỏe; số trên giờ khỏe ở bảng `e1-healthy`.
- Nguồn: e1/<detector>.json: `summary.pooled`, `bootstrap.statistics.<chỉ số>`
<!-- /table:e1-pooled -->

<!-- table:e1-per-case -->
**E1: phát hiện theo case (fault run)**

| Detector | Case | Fault run | TP | FP | FN | Recall | Precision | F1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fused | C2 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| fused | C3 | 4 | 4 | 2 | 0 | 1,000 | 0,667 | 0,800 |
| fused | C4 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| fused | C6 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| static | C2 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| static | C3 | 4 | 4 | 2 | 0 | 1,000 | 0,667 | 0,800 |
| static | C4 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| static | C6 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| robust_z | C2 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| robust_z | C3 | 4 | 4 | 2 | 0 | 1,000 | 0,667 | 0,800 |
| robust_z | C4 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| robust_z | C6 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| iforest | C2 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| iforest | C3 | 4 | 4 | 3 | 0 | 1,000 | 0,571 | 0,727 |
| iforest | C4 | 4 | 4 | 1 | 0 | 1,000 | 0,800 | 0,889 |
| iforest | C6 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |

- Không có CI theo case trong artifact.
- Nguồn: e1/<detector>.json: `summary.per_case.<case>`
<!-- /table:e1-per-case -->

- **Phát hiện:** 16/16 fault run ở cả bốn detector, ở mọi case; recall 1,000. CI recall [1,000; 1,000] suy biến như ở mục 2.1: mọi fault run được phát hiện, nên mọi mẫu lại đều cho 1; điều đó không có nghĩa recall thật bằng 1.
- **FP chung của ba detector:** `fused`, ngưỡng tĩnh và robust z có cùng 2 FP. Cả hai đều là `fp_duplicate` ở C3:
  - `test-c3-normal-mixed-r2`: incident thứ hai lúc 20:28:25Z, khoảng 11 phút sau incident được ghép;
  - `test-c3-healthy-spike-r5`: incident thứ hai lúc 14:14:10Z, khoảng 8 phút sau.
  - Nguồn: `e1/<detector>.json`, `runs[].incidents[].label`. Vì nằm trong khoảng ghép, hai FP này làm precision còn 0,889 nhưng không vào báo động giả/giờ (0,000).
- **Isolation Forest:** có 2 FP trùng như trên, thêm 2 incident `fp_before_fault`:
  - `test-c3-normal-mixed-r2` lúc 20:11:10Z, khoảng 3,5 phút trước `fault_start`;
  - `test-c4-normal-mixed-r4` lúc 06:04:10Z, khoảng 3,6 phút trước `fault_start`.
  - Hai incident này cho `false_alarms_per_hour` 0,157 trên 12,72 giờ, CI [0,000; 0,315]. Precision là 0,800 [0,667; 0,941].
- **So với validation** (detection-validation-report-v1 mục 7): validation cũng có 4/4 fault run khớp ở cả bốn detector và 1 báo động giả của Isolation Forest, ở run khỏe `normal-mixed`. Trên test, báo động giả của Isolation Forest nằm trên fault run, không nằm trên run khỏe. Validation chỉ có 1 fault run mỗi case (công bố trước điểm 6).

### 2.3. Độ trễ phát hiện

Chỉ số chính (2) của mục 2.1: `detected_at − fault_start` của fault run matched; chỉ báo count, mean, median và giá trị từng run.

<!-- table:e1-delay -->
**E1: độ trễ phát hiện `detected_at − fault_start` (giây) của fault run matched**

| Detector | Nhóm | Count | FN | Mean | Median | Giá trị từng run |
| --- | --- | --- | --- | --- | --- | --- |
| fused | Gộp | 16 | 0 | 146,6 | 81,8 | 62,4; 64,6; 66,2; 67,4; 67,5; 75,1; 79,2; 81,6; 82,1; 88,9; 148,6; 149,1; 158,6; 264,9; 434,4; 454,5 |
| fused | C2 | 4 | 0 | 75,5 | 77,2 | 66,2; 75,1; 79,2; 81,6 |
| fused | C3 | 4 | 0 | 325,7 | 349,7 | 149,1; 264,9; 434,4; 454,5 |
| fused | C4 | 4 | 0 | 119,6 | 118,8 | 82,1; 88,9; 148,6; 158,6 |
| fused | C6 | 4 | 0 | 65,5 | 66,0 | 62,4; 64,6; 67,4; 67,5 |
| fused | Không trùng cao điểm | 12 | 0 | 138,7 | 84,1 | 64,6; 66,2; 67,4; 67,5; 75,1; 79,2; 88,9; 148,6; 149,1; 158,6; 264,9; 434,4 |
| fused | Trùng cao điểm | 4 | 0 | 170,1 | 81,8 | 62,4; 81,6; 82,1; 454,5 |
| static | Gộp | 16 | 0 | 160,6 | 89,7 | 67,5; 75,1; 77,4; 79,2; 79,6; 81,2; 81,6; 82,4; 97,1; 148,6; 149,1; 188,6; 208,9; 264,9; 434,4; 454,5 |
| static | C2 | 4 | 0 | 79,3 | 80,2 | 75,1; 79,2; 81,2; 81,6 |
| static | C3 | 4 | 0 | 325,7 | 349,7 | 149,1; 264,9; 434,4; 454,5 |
| static | C4 | 4 | 0 | 160,8 | 168,6 | 97,1; 148,6; 188,6; 208,9 |
| static | C6 | 4 | 0 | 76,7 | 78,5 | 67,5; 77,4; 79,6; 82,4 |
| static | Không trùng cao điểm | 12 | 0 | 155,0 | 115,5 | 67,5; 75,1; 79,2; 79,6; 81,2; 82,4; 148,6; 149,1; 188,6; 208,9; 264,9; 434,4 |
| static | Trùng cao điểm | 4 | 0 | 177,6 | 89,3 | 77,4; 81,6; 97,1; 454,5 |
| robust_z | Gộp | 16 | 0 | 146,6 | 81,8 | 62,4; 64,6; 66,2; 67,4; 67,5; 75,1; 79,2; 81,6; 82,1; 88,9; 148,6; 149,1; 158,6; 264,9; 434,4; 454,5 |
| robust_z | C2 | 4 | 0 | 75,5 | 77,2 | 66,2; 75,1; 79,2; 81,6 |
| robust_z | C3 | 4 | 0 | 325,7 | 349,7 | 149,1; 264,9; 434,4; 454,5 |
| robust_z | C4 | 4 | 0 | 119,6 | 118,8 | 82,1; 88,9; 148,6; 158,6 |
| robust_z | C6 | 4 | 0 | 65,5 | 66,0 | 62,4; 64,6; 67,4; 67,5 |
| robust_z | Không trùng cao điểm | 12 | 0 | 138,7 | 84,1 | 64,6; 66,2; 67,4; 67,5; 75,1; 79,2; 88,9; 148,6; 149,1; 158,6; 264,9; 434,4 |
| robust_z | Trùng cao điểm | 4 | 0 | 170,1 | 81,8 | 62,4; 81,6; 82,1; 454,5 |
| iforest | Gộp | 16 | 0 | 149,4 | 85,7 | 66,2; 75,1; 77,4; 79,2; 79,6; 81,6; 82,4; 82,5; 88,9; 97,1; 148,6; 149,1; 158,6; 264,9; 404,4; 454,5 |
| iforest | C2 | 4 | 0 | 75,5 | 77,2 | 66,2; 75,1; 79,2; 81,6 |
| iforest | C3 | 4 | 0 | 318,2 | 334,7 | 149,1; 264,9; 404,4; 454,5 |
| iforest | C4 | 4 | 0 | 123,3 | 122,8 | 88,9; 97,1; 148,6; 158,6 |
| iforest | C6 | 4 | 0 | 80,5 | 81,0 | 77,4; 79,6; 82,4; 82,5 |
| iforest | Không trùng cao điểm | 12 | 0 | 140,0 | 85,7 | 66,2; 75,1; 79,2; 79,6; 82,4; 82,5; 88,9; 148,6; 149,1; 158,6; 264,9; 404,4 |
| iforest | Trùng cao điểm | 4 | 0 | 177,6 | 89,3 | 77,4; 81,6; 97,1; 454,5 |

- Config không có bootstrap cho độ trễ (bản đăng ký mục 2.1).
- Nguồn: e1/<detector>.json: `summary.detection_delay`, `.by_case.<case>`, `.by_align_peak.<true|false>`
<!-- /table:e1-delay -->

![E1: độ trễ phát hiện từng fault run theo case](../../../aiops-platform/training/evaluations/final-test-v1/report/out/figures/e1-delay.svg)

- **Theo case:**
  - C3 có độ trễ lớn nhất và trải rộng nhất ở cả bốn detector: 149–454 s.
  - C2 và C6 trong khoảng 62–83 s; C4 trong khoảng 82–209 s.
  - Validation có độ trễ C3 là 737 s, do job AI đến muộn (detection-validation-report-v1 mục 8.3).
- **Theo detector:**
  - `fused` và robust z có độ trễ trùng nhau ở cả 16 run.
  - Ngưỡng tĩnh trùng `fused` ở 9/16 run. 7 run còn lại chênh 15–120 s; chênh lớn nhất ở `test-c4-normal-mixed-r2` (`fused` 88,9 s, ngưỡng tĩnh 208,9 s).
  - Isolation Forest trùng `fused` ở 10/16 run. Chênh 15 s ở 4 run C6 và `test-c4-healthy-spike-r5`; chênh 30 s ở `test-c3-normal-mixed-r4` (`fused` 434,4 s, Isolation Forest 404,4 s).
  - Bảng `e1-per-run` (mục 3) có giá trị từng run. Đây là chênh lệch đo trên 16 run không độc lập (công bố trước điểm 14) và không qua phép kiểm. Vì vậy không kết luận được detector nào phát hiện sớm hơn nói chung.
- **Theo `align_peak`:** nhóm trùng cao điểm có 4 run, mỗi case 1 run; nhóm không trùng có 12 run, mỗi case 3 run.
  - Median của `fused` là 81,8 s (trùng) và 84,1 s (không trùng). Mean là 170,1 s và 138,7 s.
  - Mean của nhóm trùng cao điểm bị kéo lên bởi run C3 r5 (454,5 s). Với 4 run, khác biệt giữa hai nhóm không đọc được thành tác động của cao điểm.

## 3. Độ ổn định giữa lần lặp (mô tả)

Mô tả theo plan v0.4 tuần 20; không thuộc giả thuyết đăng ký, không kiểm định. Lần lặp 2–4 khác nhau chỉ ở seed (3001–3003); lần lặp 5 ở cao điểm `healthy-spike`, seed 3004.

<!-- table:e1-per-run -->
**E1 theo run: fault run ghi ✓/✗ phát hiện kèm độ trễ (giây); run khỏe ghi số báo động giả**

| Slot | Case | Lần lặp | Cao điểm | fused | static | robust_z | iforest |
| --- | --- | --- | --- | --- | --- | --- | --- |
| test-c2-normal-mixed-r2 | C2 | 2 | không | ✓ 66,2 | ✓ 81,2 | ✓ 66,2 | ✓ 66,2 |
| test-c2-normal-mixed-r3 | C2 | 3 | không | ✓ 79,2 | ✓ 79,2 | ✓ 79,2 | ✓ 79,2 |
| test-c2-normal-mixed-r4 | C2 | 4 | không | ✓ 75,1 | ✓ 75,1 | ✓ 75,1 | ✓ 75,1 |
| test-c2-healthy-spike-r5 | C2 | 5 | có | ✓ 81,6 | ✓ 81,6 | ✓ 81,6 | ✓ 81,6 |
| test-c3-normal-mixed-r2 | C3 | 2 | không | ✓ 149,1 | ✓ 149,1 | ✓ 149,1 | ✓ 149,1 |
| test-c3-normal-mixed-r3 | C3 | 3 | không | ✓ 264,9 | ✓ 264,9 | ✓ 264,9 | ✓ 264,9 |
| test-c3-normal-mixed-r4 | C3 | 4 | không | ✓ 434,4 | ✓ 434,4 | ✓ 434,4 | ✓ 404,4 |
| test-c3-healthy-spike-r5 | C3 | 5 | có | ✓ 454,5 | ✓ 454,5 | ✓ 454,5 | ✓ 454,5 |
| test-c4-normal-mixed-r2 | C4 | 2 | không | ✓ 88,9 | ✓ 208,9 | ✓ 88,9 | ✓ 88,9 |
| test-c4-normal-mixed-r3 | C4 | 3 | không | ✓ 148,6 | ✓ 148,6 | ✓ 148,6 | ✓ 148,6 |
| test-c4-normal-mixed-r4 | C4 | 4 | không | ✓ 158,6 | ✓ 188,6 | ✓ 158,6 | ✓ 158,6 |
| test-c4-healthy-spike-r5 | C4 | 5 | có | ✓ 82,1 | ✓ 97,1 | ✓ 82,1 | ✓ 97,1 |
| test-c6-normal-mixed-r2 | C6 | 2 | không | ✓ 67,4 | ✓ 82,4 | ✓ 67,4 | ✓ 82,4 |
| test-c6-normal-mixed-r3 | C6 | 3 | không | ✓ 64,6 | ✓ 79,6 | ✓ 64,6 | ✓ 79,6 |
| test-c6-normal-mixed-r4 | C6 | 4 | không | ✓ 67,5 | ✓ 67,5 | ✓ 67,5 | ✓ 82,5 |
| test-c6-healthy-spike-r5 | C6 | 5 | có | ✓ 62,4 | ✓ 77,4 | ✓ 62,4 | ✓ 77,4 |
| test-healthy-healthy-spike-1 | khỏe (healthy-spike) | 0 | không | 0 | 0 | 0 | 0 |
| test-healthy-healthy-spike-2 | khỏe (healthy-spike) | 0 | không | 0 | 0 | 0 | 0 |
| test-healthy-healthy-spike-3 | khỏe (healthy-spike) | 0 | không | 0 | 0 | 0 | 0 |
| test-healthy-normal-mixed-1 | khỏe (normal-mixed) | 0 | không | 0 | 0 | 0 | 0 |
| test-healthy-normal-mixed-2 | khỏe (normal-mixed) | 0 | không | 0 | 0 | 0 | 0 |
| test-healthy-normal-mixed-3 | khỏe (normal-mixed) | 0 | không | 0 | 0 | 0 | 0 |

- Lần lặp 2–4 của normal-mixed cùng kế hoạch phiên và lịch fault, chỉ khác seed; lần lặp 5 ở cao điểm healthy-spike (công bố trước điểm 14). Mô tả theo plan v0.4 tuần 20.
- Run không eligible ghi `bị loại` kèm lý do, không chấm.
- Nguồn: e1/<detector>.json: `runs[].detected`, `.detection_delay_seconds`, `.false_alarms`, `.inclusion_status`, `.exclusion_reasons`
<!-- /table:e1-per-run -->

- **Phát hiện ổn định:** mọi fault run được cả bốn detector phát hiện ở mọi lần lặp. Mọi run khỏe có 0 báo động giả ở cả bốn detector.
- **Độ trễ theo case (`fused`):**
  - Dao động ít ở C2 (66–82 s) và C6 (62–68 s).
  - C4 dao động 82–159 s.
  - C3 dao động rộng: lần lặp 2, 3, 4 lần lượt 149, 265, 434 s. Ba lần lặp này cùng kế hoạch và lịch fault, chỉ seed và thời điểm chạy khác nhau; nguyên nhân cụ thể để tuần 21. Lần lặp 5 ở cao điểm là 454 s.
- **Giả thuyết cần kiểm ở error analysis tuần 21:** job AI đến muộn, như ở validation (mục 8.3 của báo cáo đó). Chưa kiểm trên test.
  - **Bổ sung sau error analysis tuần 21** (phân tích khám phá; [error analysis C3](final-test-error-analysis-c3-v1.md) mục 5, [findings](final-test-findings-v1.md) F5): giả thuyết đúng; điều kiện cụ thể là hai lời gọi LLM gần nhau, cộng luật persistence 4 cửa sổ của incident.

## 4. Độ thực workload của 22 run test

Bản đăng ký mục 4.
- Traffic học viên của cả 22 run được chấm bằng `validate-realism.mjs` theo profile của run (task-06 tuần 19). Không chọn run để báo.
- Bảng dưới sinh từ cùng nguồn `sanity/realism/` với sanity check mục 6. Số trùng với bảng ở đó.

<!-- table:realism-summary -->
**Độ thực theo profile: số run đạt v1, v2**

| Profile | Run | Đạt v1 | Đạt v2 |
| --- | --- | --- | --- |
| normal-mixed | 15 | 0/15 | 15/15 |
| healthy-spike | 7 | 0/7 | 6/7 |
| Tổng | 22 | 0/22 | 21/22 |

- Nguồn: sanity/realism/<run>.json: `sources.<id>.passed`, `sources.<id>.v2.passed`
<!-- /table:realism-summary -->

<!-- table:realism-per-run -->
**Độ thực traffic học viên của 22 run test: v1 (ngưỡng ADR-007) và v2 (thứ hạng so với nhóm ngày tham chiếu)**

| Slot | Profile | Phiên | v1: phép đo đạt | v1: phép đo trượt | v1 đạt | v2: điểm | v2: tau | v2 đạt |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| test-c2-healthy-spike-r5 | healthy-spike | 3746 | 2/7 | actions_per_session_ks_d, actions_per_session_median_rel, duration_ks_d, duration_median_rel, think_median_rel | ✗ | 1,000 | 0,987 | ✗ |
| test-c3-healthy-spike-r5 | healthy-spike | 3746 | 5/7 | duration_median_rel, think_median_rel | ✗ | 0,707 | 0,987 | ✓ |
| test-c4-healthy-spike-r5 | healthy-spike | 3746 | 5/7 | duration_median_rel, think_median_rel | ✗ | 0,707 | 0,987 | ✓ |
| test-c6-healthy-spike-r5 | healthy-spike | 2878 | 5/7 | duration_median_rel, think_median_rel | ✗ | 0,711 | 0,989 | ✓ |
| test-healthy-healthy-spike-1 | healthy-spike | 3747 | 5/7 | duration_median_rel, think_median_rel | ✗ | 0,710 | 0,987 | ✓ |
| test-healthy-healthy-spike-2 | healthy-spike | 3746 | 5/7 | duration_median_rel, think_median_rel | ✗ | 0,707 | 0,987 | ✓ |
| test-healthy-healthy-spike-3 | healthy-spike | 3746 | 5/7 | duration_median_rel, think_median_rel | ✗ | 0,707 | 0,987 | ✓ |
| test-c2-normal-mixed-r2 | normal-mixed | 1149 | 5/7 | action_mix_jsd, duration_median_rel | ✗ | 0,649 | 0,988 | ✓ |
| test-c2-normal-mixed-r3 | normal-mixed | 1149 | 5/7 | action_mix_jsd, duration_median_rel | ✗ | 0,649 | 0,988 | ✓ |
| test-c2-normal-mixed-r4 | normal-mixed | 1149 | 5/7 | action_mix_jsd, duration_median_rel | ✗ | 0,649 | 0,988 | ✓ |
| test-c3-normal-mixed-r2 | normal-mixed | 1150 | 5/7 | action_mix_jsd, duration_median_rel | ✗ | 0,646 | 0,987 | ✓ |
| test-c3-normal-mixed-r3 | normal-mixed | 1149 | 5/7 | action_mix_jsd, duration_median_rel | ✗ | 0,649 | 0,988 | ✓ |
| test-c3-normal-mixed-r4 | normal-mixed | 1149 | 5/7 | action_mix_jsd, duration_median_rel | ✗ | 0,649 | 0,988 | ✓ |
| test-c4-normal-mixed-r2 | normal-mixed | 1149 | 5/7 | action_mix_jsd, duration_median_rel | ✗ | 0,649 | 0,988 | ✓ |
| test-c4-normal-mixed-r3 | normal-mixed | 1149 | 5/7 | action_mix_jsd, duration_median_rel | ✗ | 0,649 | 0,988 | ✓ |
| test-c4-normal-mixed-r4 | normal-mixed | 1149 | 5/7 | action_mix_jsd, duration_median_rel | ✗ | 0,649 | 0,988 | ✓ |
| test-c6-normal-mixed-r2 | normal-mixed | 841 | 4/7 | action_mix_jsd, actions_per_session_ks_d, duration_median_rel | ✗ | 0,647 | 0,988 | ✓ |
| test-c6-normal-mixed-r3 | normal-mixed | 841 | 4/7 | action_mix_jsd, actions_per_session_ks_d, duration_median_rel | ✗ | 0,647 | 0,988 | ✓ |
| test-c6-normal-mixed-r4 | normal-mixed | 841 | 4/7 | action_mix_jsd, actions_per_session_ks_d, duration_median_rel | ✗ | 0,657 | 0,988 | ✓ |
| test-healthy-normal-mixed-1 | normal-mixed | 1149 | 5/7 | action_mix_jsd, duration_median_rel | ✗ | 0,649 | 0,988 | ✓ |
| test-healthy-normal-mixed-2 | normal-mixed | 1279 | 4/7 | action_mix_jsd, duration_ks_d, duration_median_rel | ✗ | 0,871 | 0,988 | ✓ |
| test-healthy-normal-mixed-3 | normal-mixed | 1258 | 5/7 | duration_median_rel, think_median_rel | ✗ | 0,948 | 0,988 | ✓ |

- Chỉ cho traffic học viên; giảng viên, admin, job lịch là mức 2 giả định (bản đăng ký mục 4).
- Phép đo trượt ghi tên; `n/a` là không tính được số đo (không tính là đạt).
- Nguồn: sanity/realism/<run>.json: `sources.<id>.checks`, `.passed`, `.sessions`, `.v2.score`, `.v2.tau`, `.v2.passed`
<!-- /table:realism-per-run -->

<!-- table:realism-measures -->
**Độ thực v1: số đo từng run so với hold-out, cạnh ngưỡng ADR-007**

| Slot | Profile | action_mix_jsd (\|x\| < 0,05) | actions_per_session_ks_d (\|x\| < 0,10) | actions_per_session_median_rel (\|x\| < 0,10) | duration_ks_d (\|x\| < 0,10) | duration_median_rel (\|x\| < 0,10) | think_ks_d (\|x\| < 0,10) | think_median_rel (\|x\| < 0,10) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| test-c2-healthy-spike-r5 | healthy-spike | 0,022 | 0,346 | −0,667 | 0,351 | −1,000 | 0,086 | 0,143 |
| test-c3-healthy-spike-r5 | healthy-spike | 0,006 | 0,055 | 0,000 | 0,039 | −0,215 | 0,086 | 0,143 |
| test-c4-healthy-spike-r5 | healthy-spike | 0,006 | 0,055 | 0,000 | 0,039 | −0,215 | 0,087 | 0,143 |
| test-c6-healthy-spike-r5 | healthy-spike | 0,009 | 0,060 | 0,000 | 0,047 | −0,200 | 0,088 | 0,143 |
| test-healthy-healthy-spike-1 | healthy-spike | 0,006 | 0,056 | 0,000 | 0,040 | −0,215 | 0,089 | 0,143 |
| test-healthy-healthy-spike-2 | healthy-spike | 0,006 | 0,055 | 0,000 | 0,039 | −0,215 | 0,086 | 0,143 |
| test-healthy-healthy-spike-3 | healthy-spike | 0,006 | 0,055 | 0,000 | 0,039 | −0,215 | 0,088 | 0,143 |
| test-c2-normal-mixed-r2 | normal-mixed | 0,087 | 0,081 | 0,000 | 0,084 | −0,338 | 0,082 | 0,000 |
| test-c2-normal-mixed-r3 | normal-mixed | 0,087 | 0,081 | 0,000 | 0,084 | −0,338 | 0,084 | 0,000 |
| test-c2-normal-mixed-r4 | normal-mixed | 0,087 | 0,081 | 0,000 | 0,084 | −0,338 | 0,080 | 0,000 |
| test-c3-normal-mixed-r2 | normal-mixed | 0,087 | 0,081 | 0,000 | 0,084 | −0,338 | 0,079 | 0,000 |
| test-c3-normal-mixed-r3 | normal-mixed | 0,087 | 0,081 | 0,000 | 0,084 | −0,338 | 0,079 | 0,000 |
| test-c3-normal-mixed-r4 | normal-mixed | 0,087 | 0,081 | 0,000 | 0,084 | −0,338 | 0,081 | 0,000 |
| test-c4-normal-mixed-r2 | normal-mixed | 0,087 | 0,081 | 0,000 | 0,084 | −0,338 | 0,081 | 0,000 |
| test-c4-normal-mixed-r3 | normal-mixed | 0,087 | 0,081 | 0,000 | 0,084 | −0,338 | 0,084 | 0,000 |
| test-c4-normal-mixed-r4 | normal-mixed | 0,087 | 0,081 | 0,000 | 0,084 | −0,338 | 0,084 | 0,000 |
| test-c6-normal-mixed-r2 | normal-mixed | 0,087 | 0,108 | 0,000 | 0,099871 | −0,338 | 0,078 | 0,000 |
| test-c6-normal-mixed-r3 | normal-mixed | 0,087 | 0,108 | 0,000 | 0,099871 | −0,338 | 0,080 | 0,000 |
| test-c6-normal-mixed-r4 | normal-mixed | 0,087 | 0,107 | 0,000 | 0,099 | −0,338 | 0,082 | 0,000 |
| test-healthy-normal-mixed-1 | normal-mixed | 0,087 | 0,081 | 0,000 | 0,084 | −0,338 | 0,080 | 0,000 |
| test-healthy-normal-mixed-2 | normal-mixed | 0,089 | 0,099 | 0,000 | 0,124 | −0,523 | 0,060 | 0,000 |
| test-healthy-normal-mixed-3 | normal-mixed | 0,002 | 0,068 | 0,000 | 0,053 | 0,208 | 0,081 | 0,143 |

- Đạt khi trị tuyệt đối của số đo nhỏ hơn ngưỡng (`verdict` của realism.mjs).
- Nguồn: sanity/realism/<run>.json: `sources.<id>.rows.<phép đo>`; ngưỡng: `thresholds` (sanity/realism/test-c2-healthy-spike-s3004-20261202t114234z.json#/thresholds)
<!-- /table:realism-measures -->

- **v1: 0/22**, như đã biết trước: 0/10 run train/validation đạt v1 (bản đăng ký mục 4). Trung vị thời lượng phiên trượt ở cả 22 run.
  - `test-c6-normal-mixed-r2` và `-r3` có `duration_ks_d` sát ngưỡng (0,099871 < 0,10), nên phép đo đó đạt.
  - Bảng ghi 6 chữ số ở các ô này vì làm tròn 3 chữ số sẽ ra đúng bằng ngưỡng.
- **v2: 21/22.** Run khỏe đạt 6/6, kể cả hai kế hoạch `normal-mixed` mới (nhóm 2, nhóm 3).
  - `test-healthy-normal-mixed-3` có điểm 0,948, sát `tau` 0,988 nhất. Run này cũng là điều kiện của ngoại lệ đỉnh tải nhóm 3 (công bố trước điểm 4). Nó đạt tiêu chí khỏe (dataset-v1 mục 6.5).
- **Run trượt v2:** `test-c2-healthy-spike-r5`, điểm 1,000 so với `tau` 0,987.
  - Theo sanity check mục 6: 1.734/3.747 phiên học viên (46%) kết thúc vì `too_many_errors`, do C2 làm cạn pool `course` đúng đoạn cao điểm. Phiên dừng sớm làm lệch số thao tác và thời lượng phiên. (3.747 là tổng phiên học viên của run; bảng ghi 3.746 phiên quan sát được.)
  - Điểm này đo tác động của fault lên hành vi phiên, không đo bộ phát tải. Run vẫn thuộc dataset: độ thực không phải gate của mục 8.6.
- **Run C6 có ít phiên quan sát hơn** (841 so với 1.149 ở `normal-mixed`). Lý do: identity bị pause nên đăng nhập lỗi, và phiên không có thao tác sau đăng nhập rơi khỏi tập quan sát (sanity check mục 6). Ba run C6 `normal-mixed` vẫn đạt v2.
- **Điểm v2 mức kế hoạch** của ba kế hoạch `normal-mixed` test đã biết (đạt) trước khi chạy (công bố trước điểm 11).
- **Phạm vi kết luận:**
  - Chỉ cho traffic học viên; giảng viên, admin, job lịch là mức 2 giả định.
  - Câu "giống thật theo v2" chỉ dùng được khi run đạt v2 và có điểm thấp hơn hai nguồn đơn giản (1,000; bản đăng ký mục 4). 21 run đạt có điểm ≤ 0,948; `test-c2-healthy-spike-r5` có điểm 1,000, bằng nguồn đơn giản.
  - Câu đó phải kèm đủ bốn giới hạn của từng profile ở workload-realism-report-v1 mục 12: nghĩa của v2 với bán thực; dáng theo giờ của nhóm validation nằm ngoài dải ngày thật (`normal-mixed`) và pool tham chiếu chỉ 16 ngày (`healthy-spike`); một số ngày đã xem trước; chỉ có 2 nhóm ngày độc lập, và phép so với nguồn đơn giản chấm sau khi xem dữ liệu (mỗi nguồn một run).
  - Cộng thêm giới hạn ngày log trùng ở mục 5 dưới đây.

## 5. Giới hạn

- **Ngày log trùng với dữ liệu đã xem hoặc dữ liệu phát triển** (sanity check mục 6, hậu kiểm 04/12/2026):
  - Kế hoạch `normal-mixed` test nhóm 1 (13 run) chung ngày 30, 43 với `moodle-normal-mixed-k4-v1`. Kế hoạch đó là nền tải của các run pilot dùng để phát triển engine, của lần chạy thử E3 trên pilot C2, và của demo M4.
  - Kế hoạch `healthy-spike` test (7 run) chung ngày 40 với `moodle-healthy-spike-k4-v1`.
  - Detector, baseline z và Isolation Forest không fit trên ngày nào của phần test: chúng fit trên 4 run train, và không cấu hình nào được chọn sau `frozen_at`.
  - Mức ảnh hưởng của phần trùng tới kết quả phát hiện và độ thực chưa đo được.
  - Phần trùng của nhóm 1 **không có** trong 15 điểm công bố trước. Bản đăng ký mục 7 điểm 10 chỉ ghi ngày 40 ở góc export trace. Đây là sai lệch phát hiện sau khi đã có output, trước khi đọc kết quả E1–E5.
- **Fault run không độc lập** (công bố trước điểm 14):
  - 12 fault run `normal-mixed` dùng chung kế hoạch và lịch fault, chỉ khác seed.
  - 4 fault run cao điểm dùng chung kế hoạch và seed 3004.
  - Bootstrap theo run giả định các run độc lập, nên CI của recall, precision, F1 có thể hẹp hơn thực tế. Kết quả đọc trên đúng tập kế hoạch này, không suy rộng theo ngày log.
- **3 run khỏe `healthy-spike` cùng một kế hoạch phiên** (công bố trước điểm 5): CI gộp của báo động giả trên run khỏe (bootstrap theo run, có tầng profile) có thể hẹp hơn thực tế. Ở đây không có báo động giả nào trên run khỏe, nên CI đó vốn đã suy biến (mục 2.1).
- **Không có báo động giả trên run khỏe:** báo động giả trên run khỏe và đoạn cao điểm bằng 0 ở cả bốn detector, nên E1 không cho số đo nào phân biệt được các detector ở chỉ số chính (1). Bản đăng ký mục 2.1 đã nêu trước khả năng này.
- **Export trace khác nhau giữa split** (công bố trước điểm 3):
  - Test export bằng `tempo-export.v2` và cả 22 run giữ trace đầy đủ. Validation export bằng v1, và run validation `healthy-spike` có trace là mẫu 52,5%.
  - Cả bốn detector dùng `service.trace_error_rate`. Vì vậy so sánh với validation (mục 2.2, 2.3) là so giữa hai cách export.
- **Ngoại lệ đỉnh tải nhóm 3** (công bố trước điểm 4): kế hoạch được giữ. Run khỏe `test-healthy-normal-mixed-3` đạt tiêu chí khỏe (dataset-v1 mục 6.5) và có 0 báo động giả ở cả bốn detector.
- **Validation nhỏ** (công bố trước điểm 6): 1 fault run mỗi case, không fault run validation nào trên `healthy-spike`. Các so sánh với validation ở mục 2 chỉ để đặt cạnh, không dùng để kết luận.

## 6. Trả lời RQ6, phần phát hiện

RQ6 phần phát hiện hỏi về detector ML so với cảnh báo ngưỡng cố định (plan v0.4 tuần 20, phần A). Số liệu ở bảng `e1-healthy`, `e1-pooled`, `e1-delay` và hai hình ở mục 2.
- **Kết quả đo:** trên 22 run test, `fused` và ngưỡng tĩnh `loose` có cùng số đo ở mọi chỉ số đăng ký trừ độ trễ:
  - phát hiện 16/16 fault run;
  - 0 báo động giả trên 4,29 giờ khỏe và 0,5 giờ cao điểm;
  - 2 FP, đều là incident trùng của C3.
- **Độ trễ:** trùng nhau ở 9/16 run; 7 run còn lại chênh 15–120 s (mục 2.3).
- **Hai detector còn lại:** robust z có số đo trùng `fused` ở mọi chỉ số. Isolation Forest có thêm 2 incident trước khi fault bật, nên `false_alarms_per_hour` là 0,157 [0,000; 0,315].
- **Giới hạn của câu trả lời:**
  - Không có phép kiểm (bản đăng ký mục 2.1, 11).
  - Không có báo động giả nào ở run khỏe để so.
  - 16 fault run không độc lập.
  - Vì vậy E1 trên test **không cho đủ thông tin để phân biệt** `fused` với ngưỡng tĩnh ở báo động giả. Khác biệt duy nhất đo được là độ trễ ở 7 run, chỉ đọc qua giá trị từng run.
- Detector nuôi RCA vẫn là `fused` như đã freeze. Task-03 dẫn tới báo cáo này khi nói về phát hiện ở đầu pipeline RCA.

## 7. Phần khám phá

Không có. Các số ở mục 2.2 về vị trí FP (nhãn incident, thời điểm) đọc từ `runs[].incidents` của chính artifact E1 để giải thích chỉ số đăng ký, không phải phép phân tích mới.

## 8. Tái lập

```bash
cd aiops-platform/training/evaluations/final-test-v1/report
uv run --project ../../.. python render.py build    # sinh lại out/ từ artifact
uv run --project ../../.. python render.py check ../../../../../docs/processed/architecture/final-test-detection-report-v1.md
```

`check` thoát 0 khi mọi khối bảng trong tài liệu khớp bảng dựng lại từ artifact. Phần văn bản không được `check` kiểm:
- số FP theo nhãn và thời điểm incident ở mục 2.2 đọc từ `e1/<detector>.json` (`runs[].incidents`, `fault_start`);
- tổng thời gian phơi nhiễm từ `summary.false_alarm_rate.hours`;
- số run trùng/chênh độ trễ ở mục 2.3 và mục 6 đếm tay từ bảng `e1-per-run`.
