**Thời gian theo bước chung (giây; 66 lần đo = 22 run × 3 lần lặp)**

| Bước | includes_io | count | mean | median | min | max |
| --- | --- | --- | --- | --- | --- | --- |
| Toàn lệnh `analyze` (wall-clock, GNU time) | có | 66 | 56,872 | 55,660 | 51,630 | 69,530 |
| `quality` (báo riêng) | có | 66 | 21,486 | 21,183 | 20,116 | 24,089 |
| `feature_extraction_time` (`features`) | có | 66 | 15,420 | 15,072 | 14,235 | 18,014 |
| `detector_inference_time` (`apply_baseline` + 2 × `detect`) | có | 66 | 0,707 | 0,700 | 0,659 | 0,843 |
| `incident_correlation_time` (`incidents`) | có | 66 | 0,063 | 0,057 | 0,053 | 0,091 |

- Mỗi bước là `perf_counter` quanh một lệnh `aiops-training` mà `analyze` gọi trong cùng tiến trình (`steps[].seconds` của `pipeline-manifest.json`): gồm đọc/ghi file và import lần đầu của lệnh, không gồm khởi động trình thông dịch.
- Toàn lệnh gồm thêm khởi động `uv` và Python, chép đầu vào, các bước RCA (bảng sau) và ghi manifest, tóm tắt.
- Nguồn: `raw/rep<k>/<run>/pipeline-manifest.json`, `time-v.txt`; giá trị thô ở `summary/raw-values.csv`.
