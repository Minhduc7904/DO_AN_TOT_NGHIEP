#!/usr/bin/env bash
# Driver task-06: gọi đúng các bước của final-analysis.sh (bản đăng ký mục 1.3) trên checkout freeze.
set -euo pipefail
B=$HOME/DATN/final-analysis-v1
F=$HOME/DATN/wt-frozen-final-test-v1
X=$F/aiops-platform/experiments
FA=$X/freeze/final-analysis.sh
OUT=$F/aiops-platform/training/evaluations/final-test-v1
ts() { date -u +%Y-%m-%dT%H:%M:%SZ; }
step() { echo "$(ts) $*"; }
cd "$F"
step "HEAD $(git rev-parse HEAD)"
mapfile -t ids <"$B/test-run-ids.txt"
step "prepare ${#ids[@]} run: bắt đầu"
for id in "${ids[@]}"; do
  step "prepare $id"
  "$FA" prepare "$X/runs" "$B/work" "$id"
done
step "prepare: xong"
node "$X/check-dataset.mjs" "$X/datasets/dataset-v1.json" --runs-dir "$B/runs" >"$B/check-dataset.json"
step "check-dataset: exit 0"
"$FA" rca-runs "$B/check-dataset.json" "$X/datasets/dataset-v1.json" >"$B/rca-runs.txt" 2>"$B/rca-runs.stderr"
step "rca-runs: $(wc -l <"$B/rca-runs.txt") run"
"$FA" evaluate "$B/work" "$OUT" --rca-runs "$B/rca-runs.txt" --e1-dataset "$X/datasets/dataset-v1.json" --final-test
step "evaluate: xong"
