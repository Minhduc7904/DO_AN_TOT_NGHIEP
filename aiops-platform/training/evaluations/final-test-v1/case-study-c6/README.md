# Case study C6 (E8): dữ liệu và script

Task-06 tuần 20 ([card](../../../../../docs/processed/plan/weekly/week-20_2026-12-13_to_2026-12-19/task-06_write-c6-case-study.md)). Báo cáo: [final-test-case-study-c6-v1](../../../../../docs/processed/architecture/final-test-case-study-c6-v1.md).

Slot chọn trước `test-c6-normal-mixed-r2` = run `test-c6-normal-mixed-s3001-20261202t220113z`, incident matched `inc-1db6987f07e74c9a` (bản đăng ký mục 8). Không chạy lại engine hay baseline.

## Lệnh

```bash
python3 collect.py                 # chép lại từ ~/DATN/final-analysis-v1/work vào files/, rồi kiểm
python3 collect.py --verify        # chỉ kiểm (không cần thư mục làm việc)
python3 timeline.py                # out/timeline.svg
cd ../../.. && uv run --frozen python evaluations/final-test-v1/case-study-c6/windows.py   # out/windows.md
```

`collect.py` và `timeline.py` chỉ dùng thư viện chuẩn. `windows.py` cần `pyarrow` của môi trường training để đọc Parquet; nó không import code của engine.

## File

| File | Nguồn | sha256 kiểm với |
| --- | --- | --- |
| `files/<điều kiện>/rca-engine.json` | `RcaIncidentResult` của engine cho incident matched, 3 điều kiện | `../pipeline/predictions-sha256.json` |
| `files/<điều kiện>/base-manual-auto.json` | `RcaIncidentResult` của `base-manual-auto` (có `operation_log`) | `../pipeline/predictions-sha256.json` |
| `files/{rq4-full,rq4-trace-keep10}/rca-engine-graph.json` | graph engine dựng cho incident (`rq4-drop-t` không có trace nên không có graph) | `../pipeline/predictions-sha256.json` |
| `files/ground-truth.json` | ground truth của run (`work/runs/<run>/`) | `lineage.run_ground_truth_ref` của `../rca/rq4-full/detection.json` |
| `files/rq4-full/anomalies-fused.parquet` | điểm `fused` từng cửa sổ, nguồn của bảng cửa sổ | `model.inputs.anomalies_sha256` của `../rca/rq4-full/rca-engine.json` |
| `files-sha256.json` | đường dẫn gốc trong `work/`, sha256, nguồn kiểm của từng file | sinh bởi `collect.py` |
| `out/windows.md`, `out/timeline.svg` | bảng cửa sổ và hình dòng thời gian của báo cáo | sinh bởi `windows.py`, `timeline.py` |

- Điều kiện: `rq4-full`, `rq4-trace-keep10`, `rq4-drop-t`.
- Incident record `fused` của 3 điều kiện đã commit sẵn ở `../pipeline/<run>/<điều kiện>/incidents-fused.json`, nên không chép lại. `collect.py` kiểm chúng với `lineage.incident_artifact_ref` của `../rca/<điều kiện>/detection.json`.
- File không giữ cấu trúc `results/` của thư mục làm việc, vì `.gitignore` của project bỏ qua `results/`.
