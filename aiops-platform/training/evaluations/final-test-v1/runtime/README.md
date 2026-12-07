# Benchmark runtime và tài nguyên trên máy rảnh (task-05 tuần 20)

[Card task-05](../../../../../docs/processed/plan/weekly/week-20_2026-12-13_to_2026-12-19/task-05_benchmark-runtime-and-resources.md) ghi luật đo, chốt và commit trước lần đo đầu tiên (commit `ccebbaf`). Thời gian trong artifact của tuần 19 đo lúc máy bận, nên không dùng; thư mục này đo lại `analyze rq4-full` của 22 run test trên máy rảnh. Báo cáo: `docs/processed/architecture/final-test-runtime-report-v1.md`.

## Lệnh

```bash
RT=aiops-platform/training/evaluations/final-test-v1/runtime   # đường dẫn tuyệt đối khi chạy
systemd-run --user --unit=w20-runtime-bench --collect --setenv=RAW=$RT/raw \
  --setenv=PATH=$PATH --setenv=HOME=$HOME --working-directory=$RT bash $RT/bench.sh
python3 $RT/summarize.py          # đọc raw/, ghi summary/
python3 $RT/summarize.py --check docs/processed/architecture/final-test-runtime-report-v1.md
```

`bench.sh` chạy theo thứ tự:
1. `freeze.mjs check --allow-test-runs --require-external` trên worktree freeze (`raw/freeze-check.json`).
2. Bước kiểm 1: `check_index.py` so `~/DATN/final-analysis-v1/work` với `../pipeline/predictions-sha256.json` (`raw/index-check.json`).
3. Ghi cấu hình máy (`raw/machine.txt`).
4. Một lần khởi động (`raw/warmup/`, không tính), rồi 3 lần lặp × 22 run, thứ tự xoay vòng 0, 7, 14 vị trí.

Mỗi lần đo (`raw/rep<k>/<run>/`):
- `env.txt`: tải máy trước khi đo (load average, `free -h`, 10 tiến trình CPU cao nhất, số container Docker), số giây đã chờ tải giảm dưới 2,0;
- `time-v.txt`: output `/usr/bin/time -v` (GNU time 1.9) của `uv run --frozen aiops-training analyze … --analysis-id rq4-full`;
- `pipeline-manifest.json`: thời gian từng lệnh con (`steps[].seconds`);
- `timings/<phương pháp>.jsonl`: `T_base_seconds` từng incident. Chỉ `rca-engine`, `base-manual-auto`, `baro` ghi file này tại `599f9a0`;
- `verify.json`: bước kiểm 2 (`verify_output.py`);
- `sizes.json`: kích thước artifact (`sizes.py`).

Output đầy đủ của lần đo (prediction, telemetry chép) ở `~/DATN/runtime-bench-v1/out/` ngoài Git. `pipeline-manifest.json` chép vào `raw/` có dòng JSON cuối của mỗi lệnh (`steps[].output`), gồm hạng đầu của từng incident; thông tin này đã có trong `../rca/rq4-full/*.json`.

`summarize.py` (chỉ thư viện chuẩn) chỉ tính lần đo có `verify.json` đạt và ghi:
- `summary/raw-values.csv`: mọi giá trị thô (lần lặp, run, đại lượng, giá trị);
- `summary/summary.json`: count, mean, median, min, max và số liệu của bảng trade-off RQ5;
- `summary/tables/<id>.md`: bảng chép nguyên văn vào báo cáo, giữa marker `<!-- runtime-table:<id> -->`. `--check` dựng lại bảng từ `raw/` và artifact (không đọc `summary/`) rồi so với khối trong tài liệu.

Ngoài `raw/`, script đọc `../rca/rq4-full/*.json` (chất lượng, incident matched, đúng/sai của E4), config đã freeze (số tham số) và `~/DATN/final-analysis-v1/work` (prediction tham chiếu cho cột giải thích, `run-manifest.json` cho thời gian export). Modality và bước fit của từng phương pháp là hằng trong script, kèm nguồn code tại `599f9a0`.

## Bước kiểm 2

`verify_output.py` so output của lần đo với `work/pipeline/<run>/rq4-full/` bằng `compare()` của `../analysis/compare_rerun.py`. Hai bên phải trùng byte, hoặc trùng nội dung sau khi bỏ trường thời gian, sha256 và ID suy từ mốc thời gian. Có hai ngoại lệ:
- Trường còn khác chỉ được là số đo của chính lần chạy: `T_base_seconds`, `matrix_seconds`, `max_rss_mb`.
- Bản tham chiếu có thêm đúng 7 file: incident `static`; anomaly và incident `robust_z`, `iforest`. Vòng `detect` riêng của `final-analysis.sh prepare` sinh các file này sau `analyze`; lần đo chỉ chạy `analyze` nên không có.

Lần khởi động của lần chạy thứ hai (lần chạy đầu dừng trước bước kiểm 2) cho thấy hai ngoại lệ này. Bản đầu của script chưa biết ngoại lệ thứ hai nên ghi "lệch". `summarize.py` chỉ tính lần đo có `verify.json` đạt, và trước khi tổng hợp mọi `verify.json` được chạy lại bằng bản hiện tại (README mục "Sự cố").

## Sự cố

- Lần chạy đầu của `bench.sh` (04:11Z) dừng ở bước chép `timings.jsonl` của lần khởi động, vì bốn baseline điểm bất thường và SimpleRCA không ghi file này. Khi đó chưa có lần đo nào được tính. Đã sửa script (commit `c01d45d`), xóa `raw/` và chạy lại cả đợt từ 04:28Z.
- Lần chạy thứ hai (04:28Z) dừng sau 17 lần đo của lần lặp 1, ở `sizes.py` của run khỏe đầu tiên: run khỏe không có incident nên `analyze` không tạo `results/`. Đã sửa `sizes.py`, xóa `raw/` và chạy lại cả đợt, để đợt đo liền mạch với đúng một lần khởi động như luật đo.
- Lần chạy thứ ba (04:49Z–05:55Z) chạy hết: lần khởi động và 66 lần đo, không lần nào bị bỏ. Mọi số đo trong `summary/` lấy từ lần này.
- `verify_output.py` được sửa (commit `5d0b104`) khi đợt đo đang chạy, để chấp nhận 7 file của bước sau `analyze`. Script được gọi lại cho mỗi lần đo, nên các lần đo sau dùng bản mới. Lần chạy lại cả đợt sau đó dùng bản mới từ đầu; mọi `verify.json` vẫn được chạy lại trước khi tổng hợp.
