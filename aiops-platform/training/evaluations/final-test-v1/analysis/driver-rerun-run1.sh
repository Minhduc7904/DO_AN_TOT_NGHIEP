#!/usr/bin/env bash
# Chạy lại run đầu bằng một tiến trình duy nhất (sau sự cố hai tiến trình chồng nhau) rồi evaluate lại toàn bộ.
set -euo pipefail
B=$HOME/DATN/final-analysis-v1; F=$HOME/DATN/wt-frozen-final-test-v1; X=$F/aiops-platform/experiments
FA=$X/freeze/final-analysis.sh; OUT=$F/aiops-platform/training/evaluations/final-test-v1
ts() { date -u +%Y-%m-%dT%H:%M:%SZ; }
cd "$F"; echo "$(ts) HEAD $(git rev-parse HEAD)"
echo "$(ts) prepare test-c2-normal-mixed-s3001-20261202t185200z"
"$FA" prepare "$X/runs" "$B/work" test-c2-normal-mixed-s3001-20261202t185200z
node "$X/check-dataset.mjs" "$X/datasets/dataset-v1.json" --runs-dir "$B/runs" >"$B/check-dataset.json"
"$FA" rca-runs "$B/check-dataset.json" "$X/datasets/dataset-v1.json" >"$B/rca-runs.txt" 2>"$B/rca-runs.stderr"
echo "$(ts) rca-runs: $(wc -l <"$B/rca-runs.txt") run"
"$FA" evaluate "$B/work" "$OUT" --rca-runs "$B/rca-runs.txt" --e1-dataset "$X/datasets/dataset-v1.json" --final-test
echo "$(ts) evaluate: xong"
