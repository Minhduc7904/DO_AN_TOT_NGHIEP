#!/usr/bin/env bash
# Chạy thử chuỗi E3 trên một run (task-01 tuần 19): degrade 6 biến thể → analyze (engine và
# baseline đã freeze) → evaluate-detection (--quality-reports) → evaluate-rca → compare-variants
# cho engine, base-manual-auto, SimpleRCA, BARO → compare-family e3-engine-vs-manual.
#
#   scripts/e3_dryrun.sh <thư mục run của runner> <thư mục làm việc> [<load-dir của kế hoạch phiên>]
#
# Chỉ dùng trên run pilot (dữ liệu phát triển). Không dùng trên validation trước khi giả thuyết E3
# được đăng ký, không dùng trên test (lệnh chấm chặn split test nếu thiếu --final-test).
# Mọi lệnh nặng chạy tuần tự; kiểm `free -h` trước khi chạy.
set -uo pipefail
src=$(realpath "${1:?Cần thư mục run, ví dụ ../experiments/runs/<run_id>}")
work=$(realpath -m "${2:?Cần thư mục làm việc (ngoài repo hoặc trong artifacts/)}")
load_arg=${3:-}
[[ -n "$load_arg" ]] && load_arg=$(realpath -m "$load_arg")
cd "$(dirname "$0")/.."
load_dir=${load_arg:-$(realpath -m ../load)}
run=$(basename "$src")
conditions=(rq4-trace-keep50 rq4-trace-keep10 rq4-log-no-trace-id rq4-drop-m rq4-drop-t rq4-drop-l)
declare -A kind=(
  [rca-engine]=rca_engine [base-manual-auto]=manual_baseline_auto
  [simplerca]=simplerca_baseline [baro]=baro_baseline
)
mkdir -p "$work/runs/$run" "$work/eval" "$work/compare"
cp "$src/run-manifest.json" "$src/ground-truth.json" "$work/runs/$run/"
[[ -d "$work/runs/$run/telemetry" ]] || cp -r "$src/telemetry" "$work/runs/$run/telemetry"
uv run aiops-training degrade "$work/runs/$run/telemetry" --out-root "$work/degraded"
echo "degrade exit $?"
declare -A dir=([rq4-full]="$work/runs/$run/telemetry")
for c in "${conditions[@]}"; do dir[$c]="$work/degraded/$run/telemetry-$c"; done
for c in rq4-full "${conditions[@]}"; do
  free -m | sed -n 2p
  uv run aiops-training analyze --telemetry "${dir[$c]}" --with-baselines \
    --out-root "$work/pipeline" --analysis-id "$c" > "$work/analyze-$c.log" 2>&1
  echo "analyze $c exit $?"
  base="$work/pipeline/{run_id}/$c/telemetry"
  uv run aiops-training evaluate-detection --run-id "$run" --runs-dir "$work/runs" \
    --incidents "$base/features-w30/anomalies/incidents-fused.json" \
    --quality-reports "$base/quality-report.json" --load-dir "$load_dir" \
    --out "$work/eval/$c/detection.json" --no-bootstrap > /dev/null
  echo "evaluate-detection $c exit $?"
  for m in "${!kind[@]}"; do
    uv run aiops-training evaluate-rca --detection-artifact "$work/eval/$c/detection.json" \
      --predictions "$work/pipeline/$run/$c/results/$m" --runs-dir "$work/runs" \
      --analyst-kind "${kind[$m]}" --variant "$c-$m" --out "$work/eval/$c/$m.json" > /dev/null
    echo "evaluate-rca $c $m exit $?"
  done
done
for m in "${!kind[@]}"; do
  args=()
  for c in "${conditions[@]}"; do args+=(--variant "$c=$work/eval/$c/$m.json"); done
  uv run aiops-training compare-variants --reference "$work/eval/rq4-full/$m.json" "${args[@]}" \
    --out "$work/compare/variants-$m.json" > /dev/null
  echo "compare-variants $m exit $?"
done
family=()
for c in rq4-trace-keep10 rq4-drop-t; do
  family+=(--artifact "$c=$work/eval/$c/rca-engine.json" --artifact "$c=$work/eval/$c/base-manual-auto.json")
done
uv run aiops-training compare-family --family e3-engine-vs-manual "${family[@]}" \
  --out "$work/compare/family-e3.json" > /dev/null
echo "compare-family exit $?"
