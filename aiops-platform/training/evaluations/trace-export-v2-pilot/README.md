# Export trace v2 trên run pilot cao điểm (task-03 tuần 19)

Bằng chứng cho quyết định ở [dataset-v1](../../../../docs/processed/architecture/dataset-v1.md) mục 4: export trace v1 không đạt độ phủ ứng viên ≥ 0,98 ở cao điểm `healthy-spike` vì giới hạn tìm kiếm của Tempo; export trace v2 (`tempo-export.v2`) đạt trên cùng run.

- `results.json`: số đo của export của runner (v1), lần chạy lại riêng phần tìm kiếm (v1 và v2), export v2 đầy đủ, so sánh artifact, thăm dò một lát 2 s, trạng thái container Tempo, Gate M3. Artifact của run (`aiops-platform/experiments/runs/`) không commit.
- `search_compare.py`: script đã dùng cho lần chạy lại phần tìm kiếm.

Giới hạn của bằng chứng: export v2 chạy khoảng 1,5 giờ sau run, còn campaign export ngay sau run (lúc dữ liệu còn ở ingester của Tempo). Đường export ngay sau run bằng v2 chưa được thử; xem dataset-v1 mục 4.
