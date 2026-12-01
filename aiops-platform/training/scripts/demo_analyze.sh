#!/usr/bin/env bash
# Demo pipeline một lệnh (task-07 tuần 18; dùng ở task-08 và buổi trình bày tuần 22).
#
#   scripts/demo_analyze.sh <thư mục run của runner> [--export]
#
# Mặc định đọc artifact đã export (<run>/telemetry). `--export` export mới từ stack bằng
# <run>/k6-summary.json (stack chỉ giữ dữ liệu 24 giờ). Chạy kèm baseline đã freeze, in Top-3 +
# evidence của RCA engine và hạng đầu của từng phương pháp; kết quả ở results/pipeline/<run_id>/.
# Không đọc ground truth: đối chiếu với RunGroundTruth là lệnh evaluate-rca riêng.
set -euo pipefail
run_dir=$(realpath "${1:?Cần thư mục run, ví dụ ../experiments/runs/<run_id>}")
cd "$(dirname "$0")/.."
if [[ "${2:-}" == "--export" ]]; then
  source=(--k6-summary "$run_dir/k6-summary.json")
else
  source=(--telemetry "$run_dir/telemetry")
fi
free -h | sed -n 2p
started=$(date +%s)
set +e
uv run aiops-training analyze "${source[@]}" --with-baselines --out-root results/pipeline
code=$?
set -e
echo "Thời gian: $(( $(date +%s) - started )) s, mã thoát $code"
exit $code
