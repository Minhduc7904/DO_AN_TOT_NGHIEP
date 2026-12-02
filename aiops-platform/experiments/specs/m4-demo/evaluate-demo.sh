#!/usr/bin/env bash
# Đối chiếu offline kết quả pipeline của 4 run demo M4 với RunGroundTruth (task-08 tuần 18).
#
#   aiops-platform/experiments/specs/m4-demo/evaluate-demo.sh
#
# Chạy từ gốc clone sạch sau run-demo.sh. Gom RcaIncidentResult của từng phương pháp từ thư mục
# phân tích `results/pipeline/<run_id>/m4-demo/` về evaluations/m4-demo-v1/predictions/, chấm phát
# hiện trên incident của pipeline (`evaluate-detection --run-id`), rồi chấm RCA từng phương pháp
# (`evaluate-rca`). Pipeline `analyze` không đọc ground truth; chỉ bước này đọc.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)/aiops-platform/training"
out=evaluations/m4-demo-v1
runs=()
for spec in ../experiments/specs/m4-demo/demo-*.json; do
  runs+=("$(node -e "console.log(JSON.parse(require('fs').readFileSync('$spec','utf8')).run_id)")")
done
rm -rf "$out/predictions" "$out/rca" "$out/analysis" "$out/detection.json"
mkdir -p "$out/predictions" "$out/analysis"
for run in "${runs[@]}"; do
  root="results/pipeline/$run/m4-demo"
  [[ -f "$root/pipeline-manifest.json" ]] || { echo "thiếu $root"; continue; }
  for variant_dir in "$root"/results/*/; do
    variant=$(basename "$variant_dir")
    mkdir -p "$out/predictions/$variant/$run"
    # Giữ manifest.json của result store: harness chỉ chấm prediction có trong manifest.
    cp "$variant_dir/$run"/*.json "$out/predictions/$variant/$run/"
    if compgen -G "$variant_dir/$run/*.jsonl" >/dev/null; then
      cp "$variant_dir/$run"/*.jsonl "$out/predictions/$variant/$run/"
    fi
  done
  mkdir -p "$out/analysis/$run"
  cp "$root/pipeline-manifest.json" "$root/summary.json" "$root/summary.md" "$out/analysis/$run/"
  cp "$root/telemetry/manifest.json" "$out/analysis/$run/telemetry-manifest.json"
  cp "$root/telemetry/quality-report.json" "$out/analysis/$run/"
  cp "$root/telemetry/features-w30/anomalies/incidents-fused.json" "$out/analysis/$run/"
done
args=()
for run in "${runs[@]}"; do args+=(--run-id "$run"); done
uv run aiops-training evaluate-detection "${args[@]}" --runs-dir ../experiments/runs \
  --incidents "results/pipeline/{run_id}/m4-demo/telemetry/features-w30/anomalies/incidents-fused.json" \
  --out "$out/detection.json" --no-bootstrap
declare -A kind=(
  [rca-engine]=rca_engine [max-anomaly]=rca_engine [earliest-anomaly]=rca_engine
  [graph-aware-simple]=rca_engine [static-threshold]=static_threshold_baseline
  [base-manual-auto]=manual_baseline_auto [simplerca]=simplerca_baseline [baro]=baro_baseline
)
for variant in "${!kind[@]}"; do
  [[ -d "$out/predictions/$variant" ]] || continue
  uv run aiops-training evaluate-rca --detection-artifact "$out/detection.json" \
    --predictions "$out/predictions/$variant" --runs-dir ../experiments/runs \
    --analyst-kind "${kind[$variant]}" --variant "$variant" --out "$out/rca/$variant.json"
done
echo "xong: $out"
