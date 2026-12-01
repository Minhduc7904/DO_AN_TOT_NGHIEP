# Bảng chọn RCA engine trên validation (sinh tự động)

Sinh bằng `aiops-training select-rca-engine report`; số để chọn, không phải kết luận (4 fault run validation, mỗi case một run). Baseline lấy từ `rca-validation-v1` (đã freeze, không chấm lại).

## Engine đã chọn cạnh baseline đã freeze (end-to-end, 4 fault run)

| Phương pháp | Top-1 | Top-3 | MRR | Hạng TB (cond.) | Top-1 owner | Coverage | insufficient / run | Hạng C2 | Hạng C3 | Hạng C4 | Hạng C6 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| RCA engine | 4/4 | 4/4 | 1 | 1 | 4/4 | 1 | 0/4 | 1 | 1 | 1 | 1 |
| Max anomaly | 3/4 | 4/4 | 0,833 | 1,5 | 4/4 | 1 | 0/4 | 1 | 3 | 1 | 1 |
| Earliest anomaly | 3/4 | 3/4 | 0,775 | 3,25 | 4/4 | 1 | 0/4 | 1 | 10 | 1 | 1 |
| Ngưỡng tĩnh | 3/4 | 3/4 | 0,775 | 3,25 | 4/4 | 1 | 0/4 | 1 | 10 | 1 | 1 |
| Graph-aware simple | 3/4 | 4/4 | 0,833 | 1,5 | 4/4 | 1 | 0/4 | 1 | 3 | 1 | 1 |
| base-manual-auto | 4/4 | 4/4 | 1 | 1 | 4/4 | 1 | 0/4 | 1 | 1 | 1 | 1 |
| SimpleRCA | 3/4 | 3/4 | 0,786 | 2,5 | 3/4 | 1 | 0/4 | 1 | 7 | 1 | 1 |
| BARO | 2/4 | 2/4 | 0,625 | 2,5 | 2/4 | 1 | 0/4 | 1 | 4 | 1 | 4 |
| Mốc hằng | 1/4 | 3/4 | 0,486 | 3,75 | 1/4 | 1 | 0/4 | 2 | 9 | 3 | 1 |
| Mốc ngẫu nhiên | 0/4 | 1/4 | 0,243 | 6 | 0/4 | 1 | 0/4 | 2 | 9 | 9 | 4 |

## Candidate xếp đầu theo case

| Phương pháp | C2 | C3 | C4 | C6 |
| --- | --- | --- | --- | --- |
| RCA engine | `course` | `ai` | `media` | `identity` |
| Max anomaly | `course` | `ai-worker` | `media` | `identity` |
| Earliest anomaly | `course` | `ai-worker` | `media` | `identity` |
| Ngưỡng tĩnh | `course` | `ai-worker` | `media` | `identity` |
| Graph-aware simple | `course` | `ai-worker` | `media` | `identity` |
| base-manual-auto | `course` | `ai` | `media` | `identity` |
| SimpleRCA | `course` | `notification` | `media` | `identity` |
| BARO | `course` | `media` | `media` | `course` |
| Mốc hằng | `identity` | `identity` | `identity` | `identity` |
| Mốc ngẫu nhiên | `ai-worker` | `scheduler-worker` | `identity` | `notification` |

## Các tổ hợp của engine

| Thứ tự | Variant | Trọng số A/T/P/E/V | max_path_length | Top-1 | MRR | insufficient | Hạng C2 | Hạng C3 | Hạng C4 | Hạng C6 | tie_rank |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `rca-engine-r1` | 0,3/0,2/0,2/0,2/0,1 | 2 | 4/4 | 1 | 0 | 1 | 1 | 1 | 1 | 1 |
| 2 | `rca-engine-r2` | 0,3/0,2/0,2/0,2/0,1 | 3 | 4/4 | 1 | 0 | 1 | 1 | 1 | 1 | 2 |
| 3 | `rca-engine-r3` | 0,2/0,2/0,2/0,2/0,2 | 2 | 4/4 | 1 | 0 | 1 | 1 | 1 | 1 | 3 |
| 4 | `rca-engine-r4` | 0,2/0,2/0,2/0,2/0,2 | 3 | 4/4 | 1 | 0 | 1 | 1 | 1 | 1 | 4 |

Chọn: `rca-engine-r1`.

## Thành phần của ba candidate đầu (engine đã chọn)

| Case | Hạng | Candidate | Điểm | A | T | P | E | V |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C2 | 1 | `course` (root cause) | 0,767 | 1 | 1 | 0 | 1 | 0,667 |
|  | 2 | `notification` | 0,001 | 0,003 | 0 | 0 | 0,003 | 0 |
|  | 3 | `identity` | 0,001 | 0,001 | 0 | 0 | 0,002 | 0 |
| C3 | 1 | `ai` (root cause) | 0,6 | 0,001 | 1 | 0,8 | 1 | 0,4 |
|  | 2 | `ai-worker` | 0,5 | 1 | 1 | 0 | 0 | 0 |
|  | 3 | `notification` | 0 | 0,001 | 0 | 0 | 0,001 | 0 |
| C4 | 1 | `media` (root cause) | 0,92 | 1 | 1 | 0,8 | 1 | 0,6 |
|  | 2 | `media-worker` | 0,486 | 0,42 | 1 | 0,8 | 0 | 0 |
|  | 3 | `identity` | 0 | 0 | 0 | 0 | 0,001 | 0 |
| C6 | 1 | `identity` (root cause) | 1 | 1 | 1 | 1 | 1 | 1 |
|  | 2 | `notification` | 0,297 | 0,99 | 0 | 0 | 0,002 | 0 |
|  | 3 | `course` | 0,034 | 0,114 | 0 | 0 | 0 | 0 |
