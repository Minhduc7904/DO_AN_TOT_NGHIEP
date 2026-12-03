#!/usr/bin/env bash
# Chạy campaign final test (task-05 tuần 19) từ worktree của merge commit freeze. Không thuộc repo: sau
# freeze không thêm code vào repo; script chỉ gọi runner, verify-raw-ground-truth và freeze.mjs đã ghim.
#
#   run-campaign.sh <slot_id | đường dẫn spec run thay>...
#
# - Trước khi chạy: HEAD của worktree = commit freeze; `freeze.mjs check --allow-test-runs
#   --require-external` không lỗi.
# - Mỗi slot (tuần tự): `free -h`; runner với spec `specs/dataset-v1/<slot>.json` (hoặc spec run thay ngoài
#   Git ở `runs/replacement-specs/`); fault run thì `verify-raw-ground-truth` ngay sau đó, trước khi run sau
#   reset stack; ghi một dòng JSON vào logs/campaign.jsonl (slot, run_id, trạng thái, gate, trace_check,
#   kết quả kiểm thô) và danh sách image của stack.
# - Run lỗi không dừng campaign (thay theo protocol mục 8.6 sau, bằng spec run thay).
set -uo pipefail
REPO=/home/maikhoabach/DATN/wt-frozen-final-test-v1
FROZEN=599f9a08f1ee998ffcf60f830a30b72f5c905fc0
HERE=$(cd "$(dirname "$0")" && pwd)
LOGS=$HERE/logs
mkdir -p "$LOGS"
cd "$REPO"
log() { echo "[campaign $(date -u +%FT%TZ)] $*" | tee -a "$LOGS/campaign.log" >&2; }

[[ $(git rev-parse HEAD) == "$FROZEN" ]] || { log "HEAD khác commit freeze"; exit 3; }
if ! node aiops-platform/experiments/freeze/freeze.mjs check --allow-test-runs --require-external >"$LOGS/freeze-check-start.json"; then
  log "freeze.mjs check lỗi (xem logs/freeze-check-start.json)"; exit 3
fi

for target in "$@"; do
  if [[ $target == *.json ]]; then spec=$target; slot=$(basename "$target" .json); else
    spec=aiops-platform/experiments/specs/dataset-v1/$target.json; slot=$target; fi
  [[ -f $spec ]] || { log "không có spec $spec"; exit 2; }
  free -m | sed -n 2p | tee -a "$LOGS/campaign.log" >&2
  log "bắt đầu $slot ($spec)"
  node aiops-platform/experiments/run-experiment.mjs "$spec" --compose-env-file docker-compose/.env \
    --confirm-reset aiops-lms >"$LOGS/$slot.runner.out" 2>>"$LOGS/$slot.runner.err"
  code=$?
  summary=$(tail -1 "$LOGS/$slot.runner.out")
  run_id=$(python3 -c "import json,sys;print(json.loads(sys.argv[1]).get('run_id',''))" "$summary" 2>/dev/null)
  run_dir=aiops-platform/experiments/runs/$run_id
  verify='null'
  if [[ -n $run_id && -f $run_dir/run-manifest.json ]] && python3 -c "import json,sys;sys.exit(0 if json.load(open(sys.argv[1]))['spec'].get('fault') else 1)" "$run_dir/run-manifest.json"; then
    node aiops-platform/experiments/verify-raw-ground-truth.mjs "$run_dir" >"$LOGS/$slot.verify.json" 2>>"$LOGS/$slot.verify.err"
    verify=$(cat "$LOGS/$slot.verify.json" 2>/dev/null || echo null)
  fi
  docker compose -p aiops-lms images --format json >"$LOGS/$slot.images.json" 2>/dev/null
  python3 - "$slot" "$run_dir" "$summary" "$verify" "$code" >>"$LOGS/campaign.jsonl" <<'EOF'
import json, sys, os
slot, run_dir, summary, verify, code = sys.argv[1:6]
manifest = {}
path = os.path.join(run_dir, "run-manifest.json")
if os.path.exists(path):
    manifest = json.load(open(path))
def parse(text):
    try:
        return json.loads(text)
    except Exception:
        return text or None
print(json.dumps({
    "slot_id": slot,
    "runner_exit": int(code),
    "summary": parse(summary),
    "trace_check": (manifest.get("artifacts") or {}).get("trace_check"),
    "traces": (json.load(open(os.path.join(run_dir, "telemetry", "manifest.json"))).get("stats") or {}).get("traces")
    if os.path.exists(os.path.join(run_dir, "telemetry", "manifest.json")) else None,
    "raw_verification": parse(verify),
}, ensure_ascii=False))
EOF
  log "xong $slot: run_id ${run_id:-?}, runner thoát $code"
done
log "đã chạy ${#} slot"
