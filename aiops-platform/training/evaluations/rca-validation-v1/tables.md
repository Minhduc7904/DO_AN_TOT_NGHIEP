# Bảng chọn baseline RCA trên validation (sinh tự động)

Sinh bằng `aiops-training select-rca-baselines report`; số để chọn, không phải kết luận (4 fault run validation, mỗi case một run).

## Bảng chính (tổ hợp đã chọn, end-to-end trên 4 fault run)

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

## Candidate xếp đầu theo case

| Phương pháp | C2 (đúng: `course`) | C3 (đúng: `ai`) | C4 (đúng: `media`) | C6 (đúng: `identity`) |
| --- | --- | --- | --- | --- |
| Max anomaly | `course` | `ai-worker` | `media` | `identity` |
| Earliest anomaly | `course` | `ai-worker` | `media` | `identity` |
| Ngưỡng tĩnh | `course` | `ai-worker` | `media` | `identity` |
| Graph-aware simple | `course` | `ai-worker` | `media` | `identity` |
| base-manual-auto | `course` | `ai` | `media` | `identity` |
| SimpleRCA | `course` | `notification` | `media` | `identity` |
| BARO | `course` | `media` | `media` | `course` |
| Mốc hằng | `identity` | `identity` | `identity` | `identity` |
| Mốc ngẫu nhiên | `ai-worker` | `scheduler-worker` | `identity` | `notification` |

## Chi phí chẩn đoán của base-manual-auto đã chọn (E4)

| Case | N_trace | N_metric_query | N_log_query | N_total | Đúng | Đúng từ artifact | T_base (s) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C2 | 3 | 2 | 0 | 5 | có | 3 | 0,297 |
| C3 | 1 | 2 | 0 | 3 | có | 3 | 0,375 |
| C4 | 3 | 2 | 0 | 5 | có | 3 | 0,258 |
| C6 | 3 | 2 | 0 | 5 | có | 3 | 0,299 |

## Lựa chọn từng baseline

### Max anomaly

| Thứ tự | Variant | Tham số | Top-1 | MRR | Hạng C2 | Hạng C3 | Hạng C4 | Hạng C6 | tie_rank |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `max-anomaly-r1` | (không tham số) | 3/4 | 0,833 | 1 | 3 | 1 | 1 | 1 |

Chọn: `max-anomaly-r1`.

### Earliest anomaly

| Thứ tự | Variant | Tham số | Top-1 | MRR | Hạng C2 | Hạng C3 | Hạng C4 | Hạng C6 | tie_rank |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `earliest-anomaly-r1` | (không tham số) | 3/4 | 0,775 | 1 | 10 | 1 | 1 | 1 |

Chọn: `earliest-anomaly-r1`.

### Ngưỡng tĩnh

| Thứ tự | Variant | Tham số | Top-1 | MRR | Hạng C2 | Hạng C3 | Hạng C4 | Hạng C6 | tie_rank |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `static-threshold-r1` | (không tham số) | 3/4 | 0,775 | 1 | 10 | 1 | 1 | 1 |

Chọn: `static-threshold-r1`.

### Graph-aware simple

| Thứ tự | Variant | Tham số | Top-1 | MRR | Hạng C2 | Hạng C3 | Hạng C4 | Hạng C6 | tie_rank |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `graph-aware-simple-r1` | `max_path_length` 2, `propagation_weight` 0,5 | 3/4 | 0,833 | 1 | 3 | 1 | 1 | 1 |
| 2 | `graph-aware-simple-r2` | `max_path_length` 2, `propagation_weight` 1 | 3/4 | 0,833 | 1 | 3 | 1 | 1 | 2 |
| 3 | `graph-aware-simple-r4` | `max_path_length` 3, `propagation_weight` 0,5 | 3/4 | 0,833 | 1 | 3 | 1 | 1 | 4 |
| 4 | `graph-aware-simple-r6` | `max_path_length` 3, `propagation_weight` 1 | 3/4 | 0,833 | 1 | 3 | 1 | 1 | 6 |
| 5 | `graph-aware-simple-r3` | `max_path_length` 1, `propagation_weight` 0,5 | 3/4 | 0,812 | 1 | 4 | 1 | 1 | 3 |
| 6 | `graph-aware-simple-r5` | `max_path_length` 1, `propagation_weight` 1 | 3/4 | 0,812 | 1 | 4 | 1 | 1 | 5 |

Chọn: `graph-aware-simple-r1`.

### base-manual-auto

| Thứ tự | Variant | Tham số | Top-1 | MRR | Hạng C2 | Hạng C3 | Hạng C4 | Hạng C6 | tie_rank |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `base-manual-auto-r1` | `slow_threshold_ms` 1000, `dominant_fraction` 0,5, `max_traces` 10 | 4/4 | 1 | 1 | 1 | 1 | 1 | 1 |
| 2 | `base-manual-auto-r2` | `slow_threshold_ms` 1000, `dominant_fraction` 0,5, `max_traces` 5 | 4/4 | 1 | 1 | 1 | 1 | 1 | 2 |
| 3 | `base-manual-auto-r3` | `slow_threshold_ms` 1000, `dominant_fraction` 0,8, `max_traces` 10 | 4/4 | 1 | 1 | 1 | 1 | 1 | 3 |
| 4 | `base-manual-auto-r4` | `slow_threshold_ms` 500, `dominant_fraction` 0,5, `max_traces` 10 | 4/4 | 1 | 1 | 1 | 1 | 1 | 4 |
| 5 | `base-manual-auto-r5` | `slow_threshold_ms` 1000, `dominant_fraction` 0,8, `max_traces` 5 | 4/4 | 1 | 1 | 1 | 1 | 1 | 5 |
| 6 | `base-manual-auto-r6` | `slow_threshold_ms` 500, `dominant_fraction` 0,5, `max_traces` 5 | 4/4 | 1 | 1 | 1 | 1 | 1 | 6 |
| 7 | `base-manual-auto-r7` | `slow_threshold_ms` 500, `dominant_fraction` 0,8, `max_traces` 10 | 4/4 | 1 | 1 | 1 | 1 | 1 | 7 |
| 8 | `base-manual-auto-r8` | `slow_threshold_ms` 500, `dominant_fraction` 0,8, `max_traces` 5 | 4/4 | 1 | 1 | 1 | 1 | 1 | 8 |

Chọn: `base-manual-auto-r1`.

### SimpleRCA

| Thứ tự | Variant | Tham số | Top-1 | MRR | Hạng C2 | Hạng C3 | Hạng C4 | Hạng C6 | tie_rank |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `simplerca-r4` | `k_sigma` 2, `m` 3, `reference_seconds` 600 | 3/4 | 0,786 | 1 | 7 | 1 | 1 | 4 |
| 2 | `simplerca-r7` | `k_sigma` 2, `m` 2, `reference_seconds` 600 | 3/4 | 0,786 | 1 | 7 | 1 | 1 | 7 |
| 3 | `simplerca-r2` | `k_sigma` 3, `m` 3, `reference_seconds` 300 | 2/4 | 0,633 | 1 | 5 | 1 | 3 | 2 |
| 4 | `simplerca-r5` | `k_sigma` 3, `m` 2, `reference_seconds` 300 | 2/4 | 0,633 | 1 | 5 | 1 | 3 | 5 |
| 5 | `simplerca-r6` | `k_sigma` 2, `m` 3, `reference_seconds` 300 | 2/4 | 0,625 | 1 | 4 | 1 | 4 | 6 |
| 6 | `simplerca-r8` | `k_sigma` 2, `m` 2, `reference_seconds` 300 | 2/4 | 0,625 | 1 | 4 | 1 | 4 | 8 |
| 7 | `simplerca-r1` | `k_sigma` 3, `m` 3, `reference_seconds` 600 | 2/4 | 0,619 | 1 | 7 | 1 | 3 | 1 |
| 8 | `simplerca-r3` | `k_sigma` 3, `m` 2, `reference_seconds` 600 | 2/4 | 0,619 | 1 | 7 | 1 | 3 | 3 |

Chọn: `simplerca-r4`.

### BARO

| Thứ tự | Variant | Tham số | Top-1 | MRR | Hạng C2 | Hạng C3 | Hạng C4 | Hạng C6 | tie_rank |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `baro-r1` | `pre_seconds` 600, `post_seconds` 600 | 2/4 | 0,625 | 1 | 4 | 1 | 4 | 1 |
| 2 | `baro-r2` | `pre_seconds` 300, `post_seconds` 300 | 2/4 | 0,598 | 1 | 4 | 1 | 7 | 2 |

Chọn: `baro-r1`.

## Graph validation trên run validation (catalogue e01–e29)

| Run | Trạng thái | Loại cạnh quan sát | Đơn vị | Trace | Chỉ metric | Thiếu | Cảnh báo |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `validation-healthy-normal-mixed-s2002-20261123t091816z` | pass | sync, async, dependency, auth | 44 | 35 | 0 | 9 | 0 |
| `validation-healthy-healthy-spike-s2003-20261123t123352z` | warn | sync, async, dependency, auth | 44 | 39 | 1 | 4 | 1 |
| `validation-c2-normal-mixed-s2001-20261123t182901z` | pass | sync, async, dependency, auth | 44 | 35 | 0 | 9 | 0 |
| `validation-c3-normal-mixed-s2001-20261123t193231z` | pass | sync, async, dependency, auth | 44 | 39 | 0 | 5 | 0 |
| `validation-c4-normal-mixed-s2001-20261123t203506z` | pass | sync, async, dependency, auth | 44 | 39 | 0 | 5 | 0 |
| `validation-c6-normal-mixed-s2001-20261123t213759z` | pass | sync, async, dependency, auth | 44 | 39 | 0 | 5 | 0 |

Chi tiết từng cạnh: `graph-validation/coverage.md` và file JSON từng run.

