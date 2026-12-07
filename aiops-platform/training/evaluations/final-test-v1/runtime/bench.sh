#!/usr/bin/env bash
# Đo runtime và tài nguyên của `analyze rq4-full` trên 22 run test (luật đo: card task-05 tuần 20).
#
#   RAW=<thư mục raw trong repo> bash bench.sh
#
# Chạy cả đợt trong một unit `systemd-run --user` (README). Mỗi lần đo: chờ load average 1 phút
# < LOAD_MAX, ghi tải máy, bọc lệnh bằng `/usr/bin/time -v`, chép manifest và timings vào RAW,
# kiểm output trùng bản tham chiếu (bước kiểm 2), đo kích thước artifact.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
FREEZE=${FREEZE:-$HOME/DATN/wt-frozen-final-test-v1}
WORK=${WORK:-$HOME/DATN/final-analysis-v1/work}
BENCH=${BENCH:-$HOME/DATN/runtime-bench-v1}
RAW=${RAW:?đặt RAW là thư mục raw trong repo}
LOAD_MAX=${LOAD_MAX:-2.0}
WAIT_STEP=15
WAIT_MAX=900
training="$FREEZE/aiops-platform/training"

log() { echo "$(date -u +%FT%TZ) $*" | tee -a "$RAW/bench.log" >&2; }

mapfile -t runs < <(ls "$WORK/runs" | sort)
[[ ${#runs[@]} -eq 22 ]] || { echo "cần 22 run, có ${#runs[@]}" >&2; exit 2; }

order() {
  local shift=$(( ($1 - 1) * 7 ))
  for ((i = 0; i < 22; i++)); do echo "${runs[$(( (i + shift) % 22 ))]}"; done
}

load_ok() { awk -v max="$LOAD_MAX" '{ exit !($1 < max) }' /proc/loadavg; }

measure() {
  local label=$1 run=$2 dir="$RAW/$1/$2" out="$BENCH/out/$1"
  mkdir -p "$dir" "$out"
  local waited=0
  until load_ok; do
    if (( waited >= WAIT_MAX )); then
      echo "load average 1 phút >= $LOAD_MAX sau $WAIT_MAX s: $(cat /proc/loadavg)" >"$dir/skipped.txt"
      log "$label $run bỏ qua (tải cao)"
      return 0
    fi
    sleep "$WAIT_STEP"; waited=$(( waited + WAIT_STEP ))
  done
  {
    echo "utc: $(date -u +%FT%TZ)"
    echo "waited_seconds: $waited"
    echo "loadavg: $(cat /proc/loadavg)"
    uptime
    free -h
    echo "docker_containers_running: $(docker info --format '{{.ContainersRunning}}' 2>/dev/null || echo unknown)"
    ps -eo pid,pcpu,pmem,comm --sort=-pcpu | head -11
  } >"$dir/env.txt"
  rm -rf "${out:?}/$run"
  local status=0
  (cd "$training" && /usr/bin/time -v -o "$dir/time-v.txt" uv run --frozen aiops-training analyze \
    --telemetry "$WORK/runs/$run/telemetry" --with-baselines --out-root "$out" --analysis-id rq4-full \
    >"$out/$run.analyze.log" 2>&1) || status=$?
  if (( status != 0 )); then
    echo "analyze exit $status (log: $out/$run.analyze.log)" >"$dir/failed.txt"
    log "$label $run lỗi exit $status"
    return 0
  fi
  local result="$out/$run/rq4-full"
  cp "$result/pipeline-manifest.json" "$dir/"
  mkdir -p "$dir/timings"
  # Chỉ rca-engine, base-manual-auto, baro ghi timings.jsonl (code tại 599f9a0); phương pháp khác
  # chỉ có thời gian bước trong pipeline-manifest.json.
  for method in "$result"/results/*/; do
    local name; name=$(basename "$method")
    [[ -f "$method/$run/timings.jsonl" ]] && cp "$method/$run/timings.jsonl" "$dir/timings/$name.jsonl"
  done
  python3 "$here/verify_output.py" "$WORK/pipeline/$run/rq4-full" "$result" >"$dir/verify.json" \
    || log "$label $run: output lệch bản tham chiếu (verify.json)"
  python3 "$here/sizes.py" "$WORK/runs/$run/telemetry" "$result" >"$dir/sizes.json" \
    || log "$label $run: sizes.py lỗi (không dừng đợt đo)"
  log "$label $run xong"
}

mkdir -p "$RAW"
log "bắt đầu; freeze $(git -C "$FREEZE" rev-parse HEAD)"
(cd "$FREEZE" && node aiops-platform/experiments/freeze/freeze.mjs check --allow-test-runs --require-external) \
  >"$RAW/freeze-check.json" || { log "freeze.mjs check lỗi"; exit 3; }
python3 "$here/check_index.py" "$WORK" "$here/../pipeline/predictions-sha256.json" >"$RAW/index-check.json" \
  || { log "bước kiểm 1 lỗi: work/ lệch predictions-sha256.json"; exit 4; }
{
  echo "cpu: $(lscpu | sed -n 's/^Model name: *//p')"
  echo "cores: $(nproc)"
  echo "ram: $(free -h | awk '/^Mem:/ {print $2}')"
  echo "os: $(. /etc/os-release && echo "$PRETTY_NAME"), kernel $(uname -r)"
  echo "python: $(cd "$training" && uv run --frozen python --version)"
  echo "uv: $(uv --version)"
  echo "time: $(dpkg -s time | sed -n 's/^Version: //p') (GNU time, /usr/bin/time -v)"
} >"$RAW/machine.txt"
measure warmup "${runs[0]}"
for k in 1 2 3; do
  while read -r run; do measure "rep$k" "$run"; done < <(order "$k")
done
log "kết thúc"
