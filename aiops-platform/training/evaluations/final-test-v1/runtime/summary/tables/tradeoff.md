**Trade-off RQ5 theo phương pháp RCA (mô tả, không thuộc giả thuyết đăng ký)**

| Phương pháp | Top-1 end-to-end | MRR end-to-end | `rca_runtime_per_incident` trung vị (giây) | Bước RCA trung vị mỗi run có incident (giây, gồm I/O) | Tham số đã chọn (lá `overrides`) | Modality đọc trực tiếp | Fit riêng trên train | Trường giải thích của hạng 1 (trên incident matched) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| RCA engine | 16/16 | 1,000 | 1,2240 | 1,286 | 6 | điểm fused, z-score feature, trace, log, graph (từ trace) | không | evidence 16/16; đường lan truyền 13/16; mechanism 16/16; điểm thành phần 16/16 |
| Ngưỡng tĩnh | 12/16 | 0,775 | không ghi | 0,066 | 0 | điểm ngưỡng tĩnh | không | evidence 16/16 |
| Max anomaly | 12/16 | 0,844 | không ghi | 0,089 | 0 | điểm fused | không | evidence 16/16 |
| SimpleRCA | 7/16 | 0,558 | không ghi | 0,256 | 3 | feature metric, trace, log | không | evidence 16/16 |
| BARO | 7/16 | 0,571 | 0,0338 | 14,770 | 2 | metric | không | evidence 16/16 |
| base-manual-auto | 16/16 | 1,000 | 0,3452 | 0,352 | 3 | metric, trace, log | không | evidence 16/16; nhật ký thao tác 16/16 |
| Earliest anomaly | 12/16 | 0,775 | không ghi | 0,067 | 0 | điểm fused | không | evidence 16/16 |
| Graph-aware simple | 12/16 | 0,833 | không ghi | 1,087 | 2 | điểm fused, graph (từ trace) | không | evidence 16/16; đường lan truyền 7/16 |

- Chất lượng: `summary.end_to_end` của `rca/rq4-full/<phương pháp>.json` (n = 16 eligible fault run), cùng nguồn với bảng `e2-methods` của báo cáo RCA.
- Runtime: `T_base_seconds` (chỉ 3 phương pháp ghi) và `steps[].seconds` của bước RCA (48 lần đo trên 16 run có incident).
- Tham số: số giá trị lá trong `overrides` của khối phương pháp ở `configs/rca-engine-v1.json` (engine) hoặc `configs/rca-e2-v1.json` (baseline). Tham số cố định trong file config riêng của mỗi phương pháp không được đếm.
- Modality và fit: đọc từ code tại `599f9a0` (ghi nguồn ở `MODALITY` của `summarize.py`). Điểm fused và z-score dùng baseline chung fit trên train của detector; không phương pháp nào có bước fit riêng.
- Giải thích: số `RcaIncidentResult` (trên 16 incident matched) có trường không rỗng: `ranking[0].evidence`, `propagation_path`, `mechanism`, `components`, và `operation_log`. Chỉ đếm trường có mặt, không chấm chất lượng giải thích.
