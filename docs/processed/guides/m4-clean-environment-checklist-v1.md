# Checklist môi trường sạch cho demo Gate M4 (v1)

| Trường | Nội dung |
| --- | --- |
| Phạm vi | Demo end-to-end 4 case (C2, C3, C4, C6) của Gate M4, [task-08 tuần 18](../plan/weekly/week-18_2026-11-29_to_2026-12-05/task-08_run-m4-demo-and-pilot-report.md) |
| Người thực hiện | Bách (agent thực hiện theo ủy quyền, giai đoạn tự bắt kịp) |
| Commit | Commit chứa checklist này trên nhánh `docs/week-18/task-08-run-m4-demo-and-pilot-report` (code bằng `main` tại `f87f392`, merge PR #131, cộng cờ `--export-timeout-seconds` của `analyze`, spec và script demo). Hash ghi ở mục Kết quả. |
| Ngày lập | 01/12/2026, trước run demo đầu tiên |

Gate M4 của plan v0.4 yêu cầu "A chạy case do B chọn, B chạy case do A chọn". Giai đoạn tự bắt kịp không có người thứ hai, nên thay bằng chạy lại từ môi trường sạch theo checklist này. Đây là ngoại lệ giai đoạn tự bắt kịp, ghi ở overview tuần 18. Checklist chặt hơn mặc định của runner (runner đã `down --volumes`, `up --build`): không dùng worktree, thư mục `runs/` hay artifact có sẵn.

## 1. Chuẩn bị máy

1. Chỉ giữ tiến trình của đồ án: dừng dev server, container của dự án khác chiếm cổng hoặc RAM (cổng cần trống: [docker-compose/README](../../../docker-compose/README.md) mục Yêu cầu; k6 luôn gọi gateway ở `127.0.0.1:3000`).
2. `free -h`: `available` ≥ 4 GB (runner từ chối dưới 4.000 MB); `df -h`: ≥ 5 GB trống.
3. Ghi phiên bản: `docker --version`, `docker compose version`, `node --version`, `pnpm --version`, `uv --version`.

## 2. Clone sạch ở commit cố định

```bash
git clone https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP.git ~/DATN/m4-clean-20261201
cd ~/DATN/m4-clean-20261201
git checkout <commit>          # commit của mục Commit
git status --short             # phải rỗng
cp docker-compose/.env.example docker-compose/.env   # không sửa
```

Không chép `runs/`, `artifacts/`, `results/`, feature, model hay `.venv` từ worktree khác.

## 3. Dữ liệu không commit

Kế hoạch phiên Moodle không nằm trong Git ([load/README](../../../aiops-platform/load/README.md)); chép đúng một file kế hoạch pilot mặc định và kiểm sha256:

```bash
mkdir -p aiops-platform/load/data/plans
cp <worktree có kế hoạch>/aiops-platform/load/data/plans/moodle-normal-mixed-k4-v1.json aiops-platform/load/data/plans/
sha256sum aiops-platform/load/data/plans/moodle-normal-mixed-k4-v1.json
# 471ef74a84b9a955b64fb2218871269f8e37582c651fe2c59d29de301621515e (kế hoạch của các run pilot tuần 15)
```

## 4. Dependency

```bash
(cd lms && pnpm install --frozen-lockfile)                              # seeder cần `pg`
(cd aiops-platform/training && uv sync --frozen --group baro)          # có RCAEval cho BARO
```

## 5. Image

Build lại 7 image LMS không dùng cache, tuần tự (máy 15 GB RAM; [docker-compose/README](../../../docker-compose/README.md) mục Build lại image không dùng cache), rồi ghi image ID:

```bash
for service in gateway identity course media notification ai scheduler; do
  docker compose --env-file docker-compose/.env -f docker-compose/compose.full.yaml build --no-cache "$service"
done
docker compose --env-file docker-compose/.env -f docker-compose/compose.full.yaml images
```

Stack không cần dựng tay: bước reset của runner `down --volumes` rồi `up --build -d --wait` từ volume trống, reset/seed testbed (`reset.json`, `seed-report.json`).

## 6. Config đã freeze

Pipeline `analyze` tự kiểm sha256 mọi config ghim trong `configs/rca-engine-v1.json` và `configs/rca-e2-v1.json` (detector, incident, baseline z, graph, owner-map, baseline RCA, tập ứng viên); lệch thì dừng mã 10. Kiểm thêm trước run đầu:

```bash
(cd aiops-platform/training && uv run pytest -q tests/test_pipeline.py tests/test_rca_candidates_v2.py)
```

## 7. Chạy

```bash
setsid nohup aiops-platform/experiments/specs/m4-demo/run-demo.sh > m4-demo.log 2>&1 &
```

4 spec ở `aiops-platform/experiments/specs/m4-demo/` (split `pilot`, seed 41 chưa dùng, `run_id` tiền tố `demo-`, `fault-manifest-v2`, kế hoạch pilot mặc định). Mỗi case: runner → `verify-raw-ground-truth` → `analyze --k6-summary … --with-baselines` (pipeline tự export từ stack, không đọc export của runner). Chạy tuần tự, một run một lúc.

## 8. Sau khi chạy

- Ledger: chép 8 dòng `run.started`/`run.finished` của 4 run demo vào `aiops-platform/experiments/ledger.jsonl` của repo.
- Kết quả pipeline (`pipeline-manifest.json`, `summary.*`, `RcaIncidentResult`; không chép Parquet) vào `aiops-platform/training/evaluations/m4-demo-v1/`.
- Đối chiếu số trace/series/log giữa export của pipeline và của runner; đối chiếu offline với `RunGroundTruth` bằng lệnh của gói `evaluation`.

## 9. Kết quả thực hiện

Ghi sau khi chạy: thời điểm từng bước, phiên bản, image ID, lỗi gặp phải và cách xử lý.
