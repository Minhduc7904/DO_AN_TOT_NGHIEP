# Bằng chứng campaign test (task-05 tuần 19)

Log điều phối và kết quả kiểm sau campaign của `dataset-v1` phần test ([dataset-v1](../../../../../docs/processed/architecture/dataset-v1.md) mục 6). Thư mục run (`aiops-platform/experiments/runs/`) không commit; file ở đây là phần cần giữ để kiểm lại.

| File | Nội dung |
| --- | --- |
| `run-campaign.sh` | Script điều phối ngoài repo dùng khi chạy (bản chép). Chạy từ worktree của merge commit freeze `599f9a0`. |
| `campaign.jsonl` | Mỗi slot một dòng: tóm tắt của runner, `artifacts.trace_check`, `stats.traces` của export được giữ, kết quả `verify-raw-ground-truth`. |
| `campaign.log` | Mốc bắt đầu/xong của từng slot và RAM trống trước mỗi slot. Run bị ngắt (`test-c2-normal-mixed-r4`, dataset-v1 mục 6.2) chỉ có dòng bắt đầu. |
| `images-summary.json` | `docker compose images` sau mỗi run: theo từng image, các giá trị `Created`, `Size`, số ID khác nhau và ID theo slot (dataset-v1 mục 6.3). |
| `healthy_signals.py`, `healthy-signals/` | Dựng lại p95 Gateway theo cửa sổ 60 s, CPU của service LMS và restart từ `metrics.parquet` của 6 run khỏe. |
| `healthy-criteria.mjs`, `healthy-criteria.json` | Chấm tiêu chí khỏe (workload-design-v1 mục 8.4) bằng `evaluateHealth` của `load/tools/health.mjs` (dataset-v1 mục 6.5). |

Chạy lại phần tiêu chí khỏe (trên checkout có thư mục `runs/` của campaign):

```bash
cd aiops-platform/training
for r in <6 run_id khỏe>; do
  uv run --frozen python evaluations/final-test-v1/campaign/healthy_signals.py ../experiments/runs/$r \
    > evaluations/final-test-v1/campaign/healthy-signals/$r.json
done
node evaluations/final-test-v1/campaign/healthy-criteria.mjs ../experiments/runs \
  evaluations/final-test-v1/campaign/healthy-signals/*.json > evaluations/final-test-v1/campaign/healthy-criteria.json
```
