# Final test v1: artifact phân tích

Output của thủ tục phân tích đã đăng ký trước ([final-test-preregistration-v1](../../../../docs/processed/architecture/final-test-preregistration-v1.md) mục 1.3), chạy bằng `experiments/freeze/final-analysis.sh` trên checkout của merge commit freeze `599f9a0` (task-06 tuần 19). Sanity check ở [final-test-sanity-check-v1](../../../../docs/processed/architecture/final-test-sanity-check-v1.md). Đây là đường dẫn được phép sau freeze; `freeze.mjs check` đối chiếu `lineage.analysis_code_commit` của mọi JSON có lineage ở đây.

| Thư mục | Nội dung |
| --- | --- |
| `campaign/` | Bằng chứng campaign test (task-05; [README](campaign/README.md)) |
| `e1/` | `evaluate-detection` của 4 detector (`fused`, `static`, `robust_z`, `iforest`) trên 22 run test |
| `rca/<điều kiện>/` | `detection.json` (fused, tập run RCA 16 fault run) và `evaluate-rca` của 8 phương pháp; điều kiện `rq4-full` và 6 biến thể E3. `rca/e5-*/`: E5 (4 ablation, engine trên incident robust z) |
| `compare/` | `compare-rca` (E2: `e2-main`, `e2-descriptive`), `compare-variants` (E3 theo phương pháp, E5), `compare-family` (E3), `e4-engine.json`. Không ghi commit: kiểm lại bằng cách chạy lại lệnh `compare-*` tại commit freeze (đã làm, trùng output). `compare/e3-remaining/`: chạy bù `compare-rca` ở tuần 20 cho 4 điều kiện E3 ngoài họ giả thuyết, sai lệch so với thủ tục; lệnh và sha256 ở README của thư mục đó |
| `pipeline/<run>/<điều kiện>/` | `pipeline-manifest.json` của `analyze` và incident của các detector. `pipeline/predictions-sha256.json`: sha256 của mọi file prediction trong thư mục làm việc (ngoài Git) |
| `sanity/` | `sanity_check.py` và output `sanity-check.json`; `check-dataset.json`, `rca-runs.txt` (tập run RCA), `check-leakage.json`, `leakage-tests.txt`, `freeze-check.json` (worktree freeze sau khi có output), `realism/` (độ thực từng run) |
| `analysis/` | Script đã dùng (`setup.sh`, `driver.sh`, `driver-rerun-run1.sh`, `realism.sh`), `test-run-ids.txt` và log; `attempt1/`: log của lần chạy đầu bị chồng tiến trình ([sanity check](../../../../docs/processed/architecture/final-test-sanity-check-v1.md) mục 1) |
| `runtime/` | Benchmark runtime và tài nguyên của `analyze rq4-full` trên máy rảnh (task-05 tuần 20; [README](runtime/README.md)): script, số đo thô, tóm tắt |
| `case-study-c6/` | Case study C6 (task-06 tuần 20; [README](case-study-c6/README.md)): file prediction của `test-c6-normal-mixed-r2` chép nguyên văn, kiểm sha256; script bảng cửa sổ và hình dòng thời gian |
| `error-analysis/` | Phát lại có đo cho error analysis (task-01 tuần 21; [README](error-analysis/README.md)): chạy lại đúng lệnh engine/baseline bằng code freeze, kiểm trùng prediction đã freeze rồi mới ghi giá trị trung gian vào `out/`; script và test. Error analysis C3 (task-02 tuần 21): `c3_delay.py`, `c3_tables.py` và bảng của báo cáo. Error analysis C2, C4, C6 và suy giảm (task-03 tuần 21): `degradation.py`, `simplerca_noise.py`, `c246_tables.py`; task-04 tuần 21 thêm phát lại SimpleRCA ở 6 điều kiện E3 để đo ảnh hưởng của nhiễu dấu phẩy động. Tổng hợp findings, limitations và Gate M5: [final-test-findings-v1](../../../../docs/processed/architecture/final-test-findings-v1.md) |
| `results-freeze/` | Gói kết quả đóng băng `final-results-v1` (task-05 tuần 21; [README](results-freeze/README.md)): manifest sha256 của artifact, output script và tài liệu kết quả; `freeze_results.py check`; luật sau đóng băng. Số liệu của báo cáo đồ án chỉ lấy từ gói này |

Kết quả E1–E5 được đọc và viết thành bảng ở tuần 20, không viết ở đây. Thời gian chạy trong artifact (`T_engine_seconds` của `compare/e4-engine.json`, `timings.jsonl`) đo lúc máy đang bận, không dùng cho RQ5/E4; benchmark runtime chạy lại trên máy rảnh ở tuần 20.
