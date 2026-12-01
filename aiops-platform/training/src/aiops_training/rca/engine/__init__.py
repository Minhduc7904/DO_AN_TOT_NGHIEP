"""RCA engine "Hướng 1" (analysis-anomaly-rca-blueprint-v1 mục 12.3–12.5, tuần 18).

- `config`: config `rca-engine-dev.v1` (tham số thành phần, cửa sổ, công tắc ablation).
- `paths`: mũi tên giải thích dựng từ graph v2 theo loại cạnh và phần duyệt đường đơn (dùng chung
  cho P(s) và `propagation_path`).
- `components`: bốn thành phần điểm A, T, P, E trong [0, 1] cho mỗi incident.

Chỉ đọc incident record, bảng điểm bất thường, bảng z của feature và graph; không đọc ground truth.
"""
