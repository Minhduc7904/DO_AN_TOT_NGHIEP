#!/usr/bin/env bash
# Chấm độ thực traffic học viên của 22 run test (bản đăng ký mục 4) bằng validate-realism.mjs của checkout freeze.
set -euo pipefail
B=$HOME/DATN/final-analysis-v1; F=$HOME/DATN/wt-frozen-final-test-v1
cd "$F/aiops-platform/load"
while read -r id; do
  p=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['spec']['workload']['profile'])" "../experiments/runs/$id/run-manifest.json")
  echo "$(date -u +%FT%TZ) $id $p"
  nice -n 10 node tools/validate-realism.mjs --profile "$p" --run "$id=../experiments/runs/$id/workload" --out "$B/realism/$id.json" >"$B/realism/$id.txt" 2>&1
done <"$B/test-run-ids.txt"
echo "$(date -u +%FT%TZ) xong"
