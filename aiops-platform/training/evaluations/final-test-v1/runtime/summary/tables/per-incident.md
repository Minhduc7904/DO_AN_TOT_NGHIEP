**`rca_runtime_per_incident` (giây)**

| Phương pháp | includes_io | count | mean | median | min | max |
| --- | --- | --- | --- | --- | --- | --- |
| RCA engine | đọc một phần input | 54 | 1,519 | 1,224 | 1,024 | 2,807 |
| base-manual-auto | đọc input | 54 | 0,370 | 0,345 | 0,264 | 0,729 |
| BARO | không | 54 | 0,0352 | 0,0338 | 0,0259 | 0,0639 |
| BARO: dựng ma trận metric, một lần mỗi run (`matrix_seconds`) | đọc input | 48 | 14,702 | 14,613 | 14,009 | 15,930 |

- Mỗi giá trị là `T_base_seconds` của một incident trong một lần lặp (18 incident × 3 lần lặp): `perf_counter` quanh phần RCA của incident; không gồm đọc config, incident record và ghi kết quả.
- I/O trong khoảng đo, theo code tại `599f9a0`: engine nạp span, log và bảng z trước vòng incident nhưng dựng graph từ `spans.parquet` và đọc `edge_windows_z.parquet` bên trong (`compute_components`); base-manual-auto đọc `metrics.parquet`, `spans.parquet`, `logs.parquet` bên trong (`run_manual`); BARO xếp hạng trên ma trận đã có trong bộ nhớ.
- BARO dựng ma trận từ `metrics.parquet` một lần mỗi run, trước vòng incident (`matrix_seconds`; chỉ ghi ở 16 run có incident × 3 lần lặp). Run không có incident vẫn dựng ma trận (bảng bước RCA). Năm phương pháp còn lại không ghi `timings.jsonl` tại `599f9a0`.
- Nguồn: `raw/rep<k>/<run>/timings/<phương pháp>.jsonl`.
