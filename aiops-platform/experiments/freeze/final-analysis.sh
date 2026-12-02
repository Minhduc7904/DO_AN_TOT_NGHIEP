#!/usr/bin/env bash
# Thủ tục phân tích final test đã đăng ký trước (task-04 tuần 19; final-test-preregistration-v1).
# Chỉ gọi lệnh `aiops-training` của analysis_code_commit với config đã freeze; không chọn gì trên test.
#
#   final-analysis.sh prepare  <runs-dir> <work> <run_id>... [--no-freeze-check]
#   final-analysis.sh rca-runs <check-dataset.json> <dataset-v1.json>
#   final-analysis.sh evaluate <work> <out> --rca-runs <file> (--e1-dataset <dataset.json> | --e1-runs <file>)
#                              [--final-test] [--load-dir <dir>] [--no-freeze-check]
#
# Trước khi chạy, prepare và evaluate gọi `freeze.mjs check --allow-test-runs --require-external` và đòi
# HEAD là commit freeze (phân tích chạy từ checkout của merge commit freeze, code sạch). `--no-freeze-check`
# chỉ để chạy thử trên run pilot. Chạy lại được: điều kiện `analyze` đã `completed` và output đã có
# (incident, kết quả engine E5) thì bỏ qua; điều kiện `analyze` lỗi thì chạy lại sau khi xóa
# `<work>/pipeline/<run>/<điều kiện>`.
#
# prepare, mỗi run (tuần tự, một lệnh nặng một lúc):
#   - chép run-manifest.json, ground-truth.json, telemetry/ của run vào <work>/runs (không ghi vào run gốc);
#   - `analyze --with-baselines` trên artifact đầy đủ (rq4-full): feature, fused + static, incident, engine
#     rca-engine.v1, 7 baseline rca-e2.v1; thêm anomaly và incident của robust_z, iforest (E1, E5);
#   - fault run: `degrade` 6 biến thể E3 rồi `analyze --continue-on-quality-fail` từng biến thể (biến thể
#     có quality fail vẫn có incident và kết quả, chấm thành miss theo rca-comparison.v1; rq4-full giữ
#     mặc định: quality fail thì dừng); E5: engine với 4 config ablation của
#     freeze/e5/ và engine rca-engine.v1 trên incident robust_z (`e5-detector-robust-z`).
# evaluate:
#   - E1: `evaluate-detection` 4 detector trên mọi run của dataset (hoặc --e1-runs), quality report của
#     artifact phân tích;
#   - E2–E5: tập run RCA = file --rca-runs (mỗi dòng một run_id): fault run eligible có
#     `trace_variants = full` trong output `check-dataset.mjs` (lệnh `rca-runs`, bản đăng ký mục 1.1);
#     `evaluate-detection --run-id` từng điều kiện, `evaluate-rca` từng phương pháp, `compare-rca` (E2),
#     `compare-variants` (E3 theo phương pháp, E5), `compare-family` (E3), chi phí E4.
#   rca-runs: đọc output của `node aiops-platform/experiments/check-dataset.mjs
#     aiops-platform/experiments/datasets/dataset-v1.json --runs-dir <runs>` (JSON) và chính dataset đó;
#     dừng khi có `errors`, khi fault slot test có run mà không có artifact, hoặc khi tập rỗng; in tập run
#     ra stdout, slot bị loại hoặc chưa có run kèm lý do ra stderr.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
training=$(cd "$here/../../training" && pwd)
detector_config="$training/configs/detector-e1-v1.json"
incident_config="$training/configs/incident-e1-v1.json"
# Model IForest (ngoài Git, sha256 trong freeze manifest) và metadata đã commit; load_models đọc
# `<model>.json` cạnh model nên dựng một thư mục model trong <work>.
model_file="$training/models/iforest-validation-v1-w30.joblib"
model_metadata="$training/evaluations/validation-v1/models/iforest-validation-v1-w30.joblib.json"
conditions=(rq4-trace-keep50 rq4-trace-keep10 rq4-log-no-trace-id rq4-drop-m rq4-drop-t rq4-drop-l)
e5_configs=(e5-evidence-m e5-evidence-mt e5-no-graph e5-no-temporal)
methods=(rca-engine base-manual-auto simplerca baro static-threshold max-anomaly earliest-anomaly graph-aware-simple)
declare -A kind=(
  [rca-engine]=rca_engine [base-manual-auto]=manual_baseline_auto [simplerca]=simplerca_baseline
  [baro]=baro_baseline [static-threshold]=static_threshold_baseline [max-anomaly]=rca_engine
  [earliest-anomaly]=rca_engine [graph-aware-simple]=rca_engine
)  # analyst_kind theo configs/rca-e2-v1.json, configs/rca-engine-v1.json
# Cờ của rca-engine.v1 (configs/rca-engine-v1.json `engine.cli_flags`).
engine_flags=(--weights=A=0.3,T=0.2,P=0.2,E=0.2,V=0.1 --max-path-length=2)
at() { (cd "$training" && uv run --frozen aiops-training "$@"); }
freeze_check() {
  local result
  result=$(node "$here/freeze.mjs" check --allow-test-runs --require-external) || { echo "$result" >&2; log "freeze.mjs check lỗi"; exit 3; }
  local frozen head
  frozen=$(python3 -c "import json,sys;d=json.loads(sys.argv[1]);print((d.get('frozen_at') or {}).get('commit',''))" "$result")
  head=$(git -C "$here" rev-parse HEAD)
  [[ -n $frozen && $head == "$frozen" ]] || { log "HEAD $head khác commit freeze '${frozen}'"; exit 3; }
}
log() { echo "[final-analysis] $*" >&2; }

anomalies_of() { echo "$1/pipeline/$2/$3/telemetry/features-w30/anomalies"; }

prepare_run() {
  local runs=$1 work=$2 run=$3 src="$1/$3"
  mkdir -p "$work/runs/$run"
  cp "$src/run-manifest.json" "$src/ground-truth.json" "$work/runs/$run/"
  [[ -d "$work/runs/$run/telemetry" ]] || cp -r "$src/telemetry" "$work/runs/$run/telemetry"
  local fault
  fault=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['spec'].get('fault') is not None)" "$src/run-manifest.json")
  local targets=(rq4-full)
  if [[ $fault == True ]]; then
    [[ -d "$work/degraded/$run" ]] || at degrade "$work/runs/$run/telemetry" --out-root "$work/degraded" >/dev/null
    targets+=("${conditions[@]}")
  fi
  for c in "${targets[@]}"; do
    local telemetry="$work/runs/$run/telemetry"
    [[ $c == rq4-full ]] || telemetry="$work/degraded/$run/telemetry-$c"
    local status=""
    [[ -f "$work/pipeline/$run/$c/pipeline-manifest.json" ]] && status=$(python3 -c \
      "import json,sys;print(json.load(open(sys.argv[1])).get('status'))" "$work/pipeline/$run/$c/pipeline-manifest.json")
    [[ $status == completed ]] && continue
    [[ -z $status ]] || { log "analyze $run $c đã có trạng thái $status: xóa $work/pipeline/$run/$c rồi chạy lại"; return 1; }
    local quality=()
    [[ $c == rq4-full ]] || quality=(--continue-on-quality-fail)
    free -m | sed -n 2p >&2
    at analyze --telemetry "$telemetry" --with-baselines "${quality[@]}" --out-root "$work/pipeline" --analysis-id "$c" \
      >"$work/logs/analyze-$run-$c.log" 2>&1 || { log "analyze $run $c lỗi (xem logs/)"; return 1; }
  done
  local full anomalies features
  full="$work/pipeline/$run/rq4-full/telemetry"
  anomalies=$(anomalies_of "$work" "$run" rq4-full)
  features="$full/features-w30"
  # analyze dựng anomaly fused, static và incident của fused; E1 cần incident của cả 4 detector.
  for d in static robust_z iforest; do
    local extra=()
    [[ $d == iforest ]] && extra=(--model "$work/models/$(basename "$model_file")")
    [[ -f "$anomalies/incidents-$d.json" ]] && continue
    [[ $d == static ]] || at detect "$features" --detector "$d" --config "$detector_config" "${extra[@]}" --out "$anomalies" >/dev/null
    at incidents "$anomalies/anomalies-$d.parquet" --config "$incident_config" >/dev/null
  done
  [[ $fault == True ]] || return 0
  local engine_inputs=(--telemetry "$full" --features "$features" --out-root "$work/e5")
  for c in "${e5_configs[@]}"; do
    # manifest.json ghi sau cùng: thiếu nghĩa là lần trước bị ngắt giữa chừng, chạy lại từ đầu.
    [[ -f "$work/e5/$c/$run/manifest.json" ]] && continue
    rm -rf "$work/e5/$c/$run"
    at rca-engine --incidents "$anomalies/incidents-fused.json" --anomalies "$anomalies/anomalies-fused.parquet" \
      "${engine_inputs[@]}" --config "$here/e5/rca-engine-$c-v1.json" "${engine_flags[@]}" --variant "$c" >/dev/null
  done
  [[ -f "$work/e5/e5-detector-robust-z/$run/manifest.json" ]] && return 0
  rm -rf "$work/e5/e5-detector-robust-z/$run"
  at rca-engine --incidents "$anomalies/incidents-robust_z.json" --anomalies "$anomalies/anomalies-robust_z.parquet" \
    "${engine_inputs[@]}" --config "$training/configs/rca-engine-dev-v1.json" "${engine_flags[@]}" \
    --variant e5-detector-robust-z >/dev/null
}

detection() { # <out> <incidents template> <quality template> <run-id args...>
  local out=$1 incidents=$2 quality=$3
  shift 3
  at evaluate-detection "$@" --runs-dir "$work/runs" --incidents "$incidents" --quality-reports "$quality" \
    --load-dir "$load_dir" --out "$out" "${final[@]}" >/dev/null
}

case "${1:-}" in
  prepare)
    runs=$(realpath "$2"); work=$(realpath -m "$3"); shift 3
    ids=(); check=1
    for a in "$@"; do [[ $a == --no-freeze-check ]] && check=0 || ids+=("$a"); done
    set -- "${ids[@]}"
    [[ $check == 1 ]] && freeze_check
    mkdir -p "$work/logs" "$work/models"
    ln -sfn "$model_file" "$work/models/$(basename "$model_file")"
    ln -sfn "$model_metadata" "$work/models/$(basename "$model_metadata")"
    for run in "$@"; do prepare_run "$runs" "$work" "$run"; log "prepare $run xong"; done
    ;;
  rca-runs)
    python3 - "$2" "${3:?Cần dataset-v1.json}" <<'EOF'
import json, sys
report, dataset = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
if report.get("errors"):
    sys.exit("check-dataset có lỗi: " + "; ".join(report["errors"]))
missing = [w for w in report.get("warnings", []) if "không có artifact" in w]
if missing:
    sys.exit("run có trong manifest nhưng không có artifact trong --runs-dir: " + "; ".join(missing))
rows = {row["slot_id"]: row for row in report["eligibility"]}
selected = []
for slot in dataset["slots"]:
    if slot["split"] != "test" or slot.get("case") is None:
        continue
    row = rows.get(slot["slot_id"])
    if not slot.get("run_id") or row is None:
        print(f"slot thiếu {slot['slot_id']}: chưa có run đạt gate (bản đăng ký mục 5)", file=sys.stderr)
    elif row["eligible"] and row["trace_variants"] == "full":
        selected.append(row["run_id"])
    else:
        print(f"loại {row['slot_id']} ({row['run_id']}): eligible {row['eligible']}, trace {row['trace_variants']}, "
              f"{row.get('violations') or row.get('trace_exclusions')}", file=sys.stderr)
if not selected:
    sys.exit("tập run RCA rỗng: kiểm dataset-v1.json và ledger của campaign đã có trong checkout chưa")
print("\n".join(selected))
EOF
    ;;
  evaluate)
    work=$(realpath "$2"); out=$(realpath -m "$3"); shift 3
    final=(); e1=(); rca_file=""; skip_check=0; load_dir=$(realpath -m "$here/../../load")
    while [[ $# -gt 0 ]]; do
      case $1 in
        --final-test) final=(--final-test); shift ;;
        --rca-runs) rca_file=$(realpath "$2"); shift 2 ;;
        --e1-dataset) e1=(--dataset "$(realpath "$2")" --split test); shift 2 ;;
        --e1-runs) mapfile -t ids <"$2"; for id in "${ids[@]}"; do e1+=(--run-id "$id"); done; shift 2 ;;
        --load-dir) load_dir=$(realpath "$2"); shift 2 ;;
        --no-freeze-check) skip_check=1; shift ;;
        *) echo "Tham số lạ: $1" >&2; exit 2 ;;
      esac
    done
    [[ -n $rca_file && ${#e1[@]} -gt 0 ]] || { echo "Cần --rca-runs và --e1-dataset hoặc --e1-runs" >&2; exit 2; }
    [[ $skip_check == 1 ]] || freeze_check
    mapfile -t rca_runs <"$rca_file"
    run_args=(); for id in "${rca_runs[@]}"; do run_args+=(--run-id "$id"); done
    # Symlink prediction nằm trong <work> (không đưa vào thư mục kết quả được commit).
    mkdir -p "$out/e1" "$out/rca" "$out/compare" "$work/predictions"
    full_q="$work/pipeline/{run_id}/rq4-full/telemetry/quality-report.json"
    # E1: 4 detector của detector-e1.v1, cùng incident-e1.v1.
    for d in fused static robust_z iforest; do
      detection "$out/e1/$d.json" "$work/pipeline/{run_id}/rq4-full/telemetry/features-w30/anomalies/incidents-$d.json" \
        "$full_q" "${e1[@]}"
      log "E1 $d xong"
    done
    # E2, E3: mỗi điều kiện một detection artifact (fused) trên tập run RCA, mọi phương pháp chấm trên đó.
    for c in rq4-full "${conditions[@]}"; do
      mkdir -p "$out/rca/$c"
      detection "$out/rca/$c/detection.json" "$work/pipeline/{run_id}/$c/telemetry/features-w30/anomalies/incidents-fused.json" \
        "$work/pipeline/{run_id}/$c/telemetry/quality-report.json" "${run_args[@]}"
      for m in "${methods[@]}"; do
        root="$work/predictions/$c/$m"
        mkdir -p "$root"
        for id in "${rca_runs[@]}"; do ln -sfn "$work/pipeline/$id/$c/results/$m/$id" "$root/$id"; done
        at evaluate-rca --detection-artifact "$out/rca/$c/detection.json" --predictions "$root" \
          --runs-dir "$work/runs" --analyst-kind "${kind[$m]}" --variant "$c-$m" --out "$out/rca/$c/$m.json" \
          "${final[@]}" >/dev/null
      done
      log "RCA $c xong"
    done
    # E5: 4 ablation trên detection rq4-full; robust_z có detection artifact riêng.
    for c in "${e5_configs[@]}"; do
      mkdir -p "$out/rca/$c"
      at evaluate-rca --detection-artifact "$out/rca/rq4-full/detection.json" --predictions "$work/e5/$c" \
        --runs-dir "$work/runs" --analyst-kind rca_engine --variant "$c" --out "$out/rca/$c/rca-engine.json" \
        "${final[@]}" >/dev/null
    done
    mkdir -p "$out/rca/e5-detector-robust-z"
    detection "$out/rca/e5-detector-robust-z/detection.json" \
      "$work/pipeline/{run_id}/rq4-full/telemetry/features-w30/anomalies/incidents-robust_z.json" "$full_q" "${run_args[@]}"
    at evaluate-rca --detection-artifact "$out/rca/e5-detector-robust-z/detection.json" \
      --predictions "$work/e5/e5-detector-robust-z" --runs-dir "$work/runs" --analyst-kind rca_engine \
      --variant e5-detector-robust-z --out "$out/rca/e5-detector-robust-z/rca-engine.json" "${final[@]}" >/dev/null
    log "E5 xong"
    # So sánh. Họ e2-main (m = 4) và phần mô tả của E2 là hai lần gọi compare-rca riêng.
    full_eval="$out/rca/rq4-full"
    at compare-rca --primary "$full_eval/rca-engine.json" --others "$full_eval/static-threshold.json" \
      "$full_eval/max-anomaly.json" "$full_eval/simplerca.json" "$full_eval/baro.json" --out "$out/compare/e2-main.json" >/dev/null
    at compare-rca --primary "$full_eval/rca-engine.json" --others "$full_eval/base-manual-auto.json" \
      "$full_eval/earliest-anomaly.json" "$full_eval/graph-aware-simple.json" --out "$out/compare/e2-descriptive.json" >/dev/null
    for m in rca-engine base-manual-auto simplerca baro; do
      args=(); for c in "${conditions[@]}"; do args+=(--variant "$c=$out/rca/$c/$m.json"); done
      at compare-variants --reference "$full_eval/$m.json" "${args[@]}" --out "$out/compare/e3-variants-$m.json" >/dev/null
    done
    family=()
    for c in rq4-trace-keep10 rq4-drop-t; do
      family+=(--artifact "$c=$out/rca/$c/rca-engine.json" --artifact "$c=$out/rca/$c/base-manual-auto.json")
    done
    at compare-family --family e3-engine-vs-manual "${family[@]}" --out "$out/compare/e3-family.json" >/dev/null
    e5=(); for c in "${e5_configs[@]}" e5-detector-robust-z; do e5+=(--variant "$c=$out/rca/$c/rca-engine.json"); done
    at compare-variants --reference "$full_eval/rca-engine.json" "${e5[@]}" --out "$out/compare/e5.json" >/dev/null
    log "so sánh xong"
    # E4: chi phí base-manual-auto (diagnosis_cost trong artifact) và số evidence ranking[0] của engine
    # cho incident matched của từng run trong tập run RCA, cùng T_engine từ timings.jsonl.
    python3 - "$full_eval/rca-engine.json" "$work/predictions/rq4-full/rca-engine" >"$out/compare/e4-engine.json" <<'EOF'
import json, sys
from pathlib import Path
artifact, root = json.load(open(sys.argv[1])), Path(sys.argv[2])
rows, not_counted = [], []
for row in artifact["runs"]:
    if row.get("case_id") is None:
        continue
    if row.get("inclusion_status") != "eligible":
        not_counted.append({"run_id": row["run_id"], "inclusion_status": row.get("inclusion_status")})
        continue
    item = {"run_id": row["run_id"], "case_id": row.get("case_id"), "incident_id": row.get("matched_incident_id")}
    if item["incident_id"]:
        result = json.loads((root / row["run_id"] / f"{item['incident_id']}.json").read_text())
        ranking = result.get("ranking") or []
        item["evidence_top1"] = len(ranking[0].get("evidence") or []) if ranking else 0
        timings = [json.loads(line) for line in (root / row["run_id"] / "timings.jsonl").read_text().splitlines() if line.strip()]
        item["T_engine_seconds"] = next((t.get("T_base_seconds") for t in timings if t.get("incident_id") == item["incident_id"]), None)
    rows.append(item)
print(json.dumps({"schema": "e4-engine-cost.v1", "source": sys.argv[1], "runs": rows, "not_counted": not_counted}, indent=2, ensure_ascii=False))
EOF
    log "E4 xong; kết quả ở $out"
    ;;
  *)
    sed -n "2,/^set -euo/p" "$0" | sed "\$d"; exit 2 ;;
esac
