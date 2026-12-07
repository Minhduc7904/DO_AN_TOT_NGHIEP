# `compare-rca` cho 4 điều kiện E3 ngoài họ giả thuyết

Task-04 tuần 20 ([card](../../../../../../docs/processed/plan/weekly/week-20_2026-12-13_to_2026-12-19/task-04_report-robustness-and-ablation.md)). Bản đăng ký mục 2.3 yêu cầu báo b, c và CI chênh lệch MRR của engine so với `base-manual-auto` ở cả 4 điều kiện E3 còn lại. Nhưng `final-analysis.sh` đã freeze chỉ gọi `compare-family` cho hai điều kiện của giả thuyết (`rq4-trace-keep10`, `rq4-drop-t`), nên artifact chưa có CI của 4 điều kiện này. Overview tuần 20 quyết định chạy bù đúng 4 lần gọi dưới đây. Đây là **sai lệch so với thủ tục đã freeze**; p và p Holm trong output chỉ là mô tả, không dùng cho kết luận.

## Lệnh đã chạy

Ngày 07/12/2026, trên checkout của merge commit freeze `599f9a08f1ee998ffcf60f830a30b72f5c905fc0` (`~/DATN/wt-frozen-final-test-v1`, detached HEAD, môi trường `uv sync --frozen --group baro`).

Trước khi chạy:
- `node aiops-platform/experiments/freeze/freeze.mjs check --allow-test-runs --require-external` không lỗi (`errors: []`, `frozen_at.commit` = `599f9a0`).
- Working tree chỉ có `dataset-v1.json` và `ledger.jsonl` chép từ `main`, cùng output phân tích ngoài Git, như thủ tục task-06 tuần 19.

Từ `aiops-platform/training` của checkout đó, với `R` là `aiops-platform/training/evaluations/final-test-v1/rca` của checkout freeze (output gốc của `final-analysis.sh evaluate`):

```bash
for c in rq4-trace-keep50 rq4-log-no-trace-id rq4-drop-m rq4-drop-l; do
  uv run --frozen aiops-training compare-rca \
    --primary "$R/$c/rca-engine.json" --others "$R/$c/base-manual-auto.json" \
    --out "<thư mục tạm>/$c.json"
done
```

- Mỗi điều kiện là một lần gọi riêng, nên Holm trong mỗi file có m = 1 (`compare_rca` hiệu chỉnh theo đúng tập `--others` của một lần gọi).
- Config mặc định của lệnh là `configs/rca-evaluation-v1.json`, sha256 `b2d66778951c83a500cbe82a82a795dcb5435de1d8dcc15215cb2015d732ad1e`. Bootstrap 10.000 lần, seed 20261130, tầng case.
- Cả 4 lần thoát 0. Output được chép nguyên văn vào thư mục này.

## Đầu vào

Đầu vào trong checkout freeze trùng từng byte với bản đã commit ở `final-test-v1/rca/` (đã so sha256 trước khi chạy):

| sha256 | File (tương đối với `final-test-v1/`) |
| --- | --- |
| `9ece40d56bc8e5590283e9b68860e7f6d4fc8114db88a28708a329aa0ba11e83` | `rca/rq4-trace-keep50/rca-engine.json` |
| `9d9ee1e2347d66f231ab01a1b282187c1f3350b2fafa2a4d7c3a03709317230e` | `rca/rq4-trace-keep50/base-manual-auto.json` |
| `aaf0d2a6e9b4705466bbec384e3d0dc98419e2636515808d28ee9a6ba245e752` | `rca/rq4-log-no-trace-id/rca-engine.json` |
| `9201e73231b5e79f2b60d76deff8dfc59ab6c8bead589fc0007eb7f32b6d70be` | `rca/rq4-log-no-trace-id/base-manual-auto.json` |
| `a00fbf04735035bf5acb3c5bc57afc92b1dcfeeb47b4fdfb2efaecb6da3165a4` | `rca/rq4-drop-m/rca-engine.json` |
| `de4a7f49e5f6db37fc6026e5139d448863e863e1365b1f885d7930760bc4dfaf` | `rca/rq4-drop-m/base-manual-auto.json` |
| `c4d9ec09e5e31f4dde41e4a89022ca286a069b833e119a3d720967f340276c83` | `rca/rq4-drop-l/rca-engine.json` |
| `a2509c0c35bea2389b19e115eda7ac0c430e5eb766654e981e5f806ee560da69` | `rca/rq4-drop-l/base-manual-auto.json` |

## Output

| File | sha256 |
| --- | --- |
| `rq4-trace-keep50.json` | `6afcec0321bace753275950733d7055cdf597a582b9ba7390cdb6d0769a33f07` |
| `rq4-log-no-trace-id.json` | `b4e9fa3b9a9f8b5f9cdde0c982ef94a43a1ad0f366785a9e23e81b3c4433e01d` |
| `rq4-drop-m.json` | `b6440926e7c02b5b8af1261eb36eb7c78e5a8852a21b6ac4320f94eb5fa9cc9d` |
| `rq4-drop-l.json` | `0ed7336bee123f103040fe58eec2077b60a09a2c0591052dab62fb963fcf0723` |

Schema `rca-comparison.v1`, như `compare/e2-*.json`: không ghi commit, nên commit được ghi ở README này. Renderer của task-01 (`report/`) đọc các file này cho bảng `e3-remaining`. Trước khi in, renderer kiểm hai điều:
- `primary`, `primary_artifact_id` khớp `rca/<điều kiện>/rca-engine.json`;
- số cặp, b, c khớp số đếm lại từ `runs` của hai artifact.
