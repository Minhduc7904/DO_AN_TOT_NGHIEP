#!/usr/bin/env bash
# Demo Gate M4 tuần 18 (task-08): 4 run demo chạy tuần tự trong clone sạch.
#
#   aiops-platform/experiments/specs/m4-demo/run-demo.sh [c2 c3 c4 c6]
#
# Mỗi case: runner thí nghiệm (reset stack, workload, fault, export của runner, ground truth,
# feature) → đối chiếu ground truth với dữ liệu thô của backend (Gate M3) → pipeline một lệnh tự
# export từ stack (`analyze --k6-summary`, kèm baseline đã freeze). Phải xong pipeline trước run sau
# vì reset của run sau xóa volume Prometheus/Tempo/Loki. Một case lỗi không chặn case sau; mã thoát
# từng bước ghi vào log. Chạy từ thư mục gốc của clone sạch, trong tmux hoặc setsid.
set -uo pipefail
cd "$(git rev-parse --show-toplevel)"
cases=("$@")
[[ ${#cases[@]} -eq 0 ]] && cases=(c2 c3 c4 c6)
for c in "${cases[@]}"; do
  spec="aiops-platform/experiments/specs/m4-demo/demo-$c-normal-mixed.json"
  run_id=$(node -e "console.log(JSON.parse(require('fs').readFileSync('$spec','utf8')).run_id)")
  echo "== $run_id bắt đầu $(date -u +%FT%TZ)"
  free -m | sed -n 2p
  node aiops-platform/experiments/run-experiment.mjs "$spec" \
    --compose-env-file docker-compose/.env --confirm-reset aiops-lms
  echo "== $run_id runner exit $? $(date -u +%FT%TZ)"
  node aiops-platform/experiments/verify-raw-ground-truth.mjs "aiops-platform/experiments/runs/$run_id"
  echo "== $run_id verify exit $? $(date -u +%FT%TZ)"
  (
    cd aiops-platform/training &&
      uv run aiops-training analyze \
        --k6-summary "../experiments/runs/$run_id/workload/k6-summary.json" \
        --with-baselines --out-root results/pipeline --analysis-id m4-demo
  )
  echo "== $run_id analyze exit $? $(date -u +%FT%TZ)"
done
echo "== xong $(date -u +%FT%TZ)"
