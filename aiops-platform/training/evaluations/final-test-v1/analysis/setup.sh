#!/usr/bin/env bash
# Dựng thư mục làm việc của phân tích final test (task-06 tuần 19) trước driver.sh.
#
#   setup.sh <checkout freeze> <thư mục runs của train/validation> <thư mục làm việc>
#
# - <work>/test-run-ids.txt: run_id của 22 slot test theo dataset-v1.json (thứ tự của manifest).
# - <work>/runs/<run_id>: symlink tới thư mục run của 32 run trong dataset-v1.json. Run test nằm ở
#   runs/ của checkout freeze (campaign task-05); train/validation (dataset v0) nằm ở checkout khác
#   (task-04 tuần 15). check-dataset.mjs cần đủ 32 run, nếu không `final-analysis.sh rca-runs` dừng
#   vì cảnh báo "không có artifact".
# - <work>/leak-runs/<run_id>: đầu vào của `aiops-training check-leakage`: `telemetry` trỏ tới
#   feature đã dựng (run test: telemetry của `rq4-full` trong <work>/work/pipeline; train/validation:
#   telemetry của run) và `run-manifest.json` của run (feature lấy mốc truy vấn từ file này).
#   Chỉ dùng được sau khi driver.sh chạy xong `prepare`.
set -euo pipefail
frozen=$(realpath "$1"); trainval=$(realpath "$2"); work=$(realpath -m "$3")
mkdir -p "$work/runs" "$work/leak-runs"
python3 - "$frozen" "$trainval" "$work" <<'EOF'
import json, os, sys
frozen, trainval, work = sys.argv[1:]
dataset = json.load(open(f"{frozen}/aiops-platform/experiments/datasets/dataset-v1.json"))
test = []
for slot in dataset["slots"]:
    run_id = slot["run_id"]
    root = f"{frozen}/aiops-platform/experiments/runs" if slot["split"] == "test" else trainval
    source = f"{root}/{run_id}"
    if not os.path.isdir(source):
        sys.exit(f"thiếu thư mục run {source}")
    link = f"{work}/runs/{run_id}"
    if not os.path.islink(link):
        os.symlink(source, link)
    leak = f"{work}/leak-runs/{run_id}"
    os.makedirs(leak, exist_ok=True)
    telemetry = (f"{work}/work/pipeline/{run_id}/rq4-full/telemetry" if slot["split"] == "test"
                 else f"{source}/telemetry")
    for name, target in (("telemetry", telemetry), ("run-manifest.json", f"{source}/run-manifest.json")):
        if not os.path.islink(f"{leak}/{name}"):
            os.symlink(target, f"{leak}/{name}")
    if slot["split"] == "test":
        test.append(run_id)
open(f"{work}/test-run-ids.txt", "w").write("\n".join(test) + "\n")
print(f"{len(test)} run test, {len(os.listdir(f'{work}/runs'))} run trong runs/")
EOF
