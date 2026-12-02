# Final-test freeze (task-04 tuần 19)

Freeze manifest máy đọc của campaign test `final-test-v1` (evaluation-protocol-v1 mục 6.3), lệnh kiểm, thủ tục phân tích đã đăng ký và config ablation E5. Giả thuyết E1–E5, phép kiểm, luật tập run và công bố trước ở [final-test-preregistration-v1](../../../docs/processed/architecture/final-test-preregistration-v1.md).

| File | Nội dung |
| --- | --- |
| `final-test-freeze-v1.json` | `final-test-freeze.v1`: `analysis_code_commit`, mỗi mục của mục 6.3 với sha256 và version của config, tài liệu, file dữ liệu, code chính; giá trị suy từ `dataset-v1` (K, R, slot cao điểm, seed, kế hoạch, giờ khỏe dự kiến); sha256 của file ngoài Git (file phiên Moodle, kế hoạch phiên, model IForest); đường dẫn được sửa ở từng pha; file cố ý không ghim kèm lý do |
| `freeze.mjs` | `build` sinh manifest từ `ITEMS`; `check` đối chiếu repo với manifest |
| `freeze.test.mjs` | Test trên repo git tạm (merge commit, sửa sau freeze, working tree, ledger) và test phủ config thật |
| `final-analysis.sh` | Thủ tục phân tích final test: `prepare` (mỗi run), `rca-runs` (tập run RCA từ `check-dataset`), `evaluate` (E1–E5). Chạy `check` trước và đòi HEAD là commit freeze (`--no-freeze-check` chỉ để chạy thử trên pilot); cần `uv sync --group baro` |
| `e5/rca-engine-e5-*-v1.json` | 4 config ablation E5: bản chép `rca-engine-dev-v1.json`, chỉ đổi khối `ablation` và version |

```bash
# Sinh lại (chỉ trước frozen_at; cần file ngoài Git cục bộ)
node aiops-platform/experiments/freeze/freeze.mjs build --load-dir <thư mục load có data/> --models-dir <thư mục models>
# Sau khi PR freeze merge (bằng merge commit): in frozen_at, kiểm trước campaign (task-05) trên checkout của merge commit
node aiops-platform/experiments/freeze/freeze.mjs check --rev origin/main --require-external --load-dir … --models-dir …
# Trong và sau campaign
node aiops-platform/experiments/freeze/freeze.mjs check --allow-test-runs --ledger aiops-platform/experiments/ledger.jsonl
```

`check` (chi tiết ở đầu `freeze.mjs`):

- **Commit freeze** là merge commit của PR freeze: commit đầu tiên trên first-parent của `--rev` có manifest và có hai cha. PR phải merge bằng merge commit (`gh pr merge --merge`); trước khi merge chưa có `frozen_at`.
- **Pha A** (`analysis_code_commit` → commit freeze): chỉ được sửa `docs/` và thư mục này.
- **Luật lấy từ manifest tại commit freeze**; bản working tree khác là lỗi (không nới luật bằng cách sửa manifest).
- **Pha B** (commit freeze → HEAD; `--rev` chỉ dùng để tìm commit freeze): chỉ `docs/`, `experiments/ledger.jsonl`, `datasets/dataset-v1.json` (gắn `run_id`, kiểm bằng `declaration_sha256`), `training/evaluations/final-test-v1/`, `specs/dataset-v1/replacements/`. Sửa code hay manifest là lỗi.
- **Tài liệu đóng băng** (bản đăng ký trước, protocol): sửa sau freeze là lỗi. Tài liệu khác trong manifest (ghi kết quả) đọc tại commit freeze, sửa sau freeze chỉ cảnh báo.
- **Artifact chấm** trong `training/evaluations/final-test-v1/` phải ghi `analysis_code_commit` = commit freeze và `analysis_code_dirty` = false.
- **Working tree:** file sửa hoặc chưa track ngoài đường dẫn được phép của pha hiện tại là lỗi (file bị ignore như `runs/`, `load/data/`, `training/models/` không tính).
- **sha256:** file ngoài Git vắng là cảnh báo, `--require-external` thì là lỗi.
- **Ledger:** run `split: test` chỉ được có khi `--allow-test-runs`; khi đó mỗi run phải có `code_dirty` = false và `code_commit` = commit freeze.

**Giới hạn:** `check` tin chính `freeze.mjs` đang chạy. Kiểm sau campaign bằng bản tại commit freeze để bản bị sửa không che lỗi: `git show <frozen>:aiops-platform/experiments/freeze/freeze.mjs > /tmp/freeze-frozen.mjs && node /tmp/freeze-frozen.mjs check --repo . --allow-test-runs --load-dir … --models-dir …` (chạy ở gốc repo). Output so sánh (`compare/*.json`) và `e4-engine.json` không ghi commit; kiểm lại bằng cách chạy lại các lệnh `compare-*` của `final-analysis.sh` tại commit freeze trên các artifact `rca/*.json` (có `lineage.analysis_code_commit`).

**Phân tích (task-06):** checkout merge commit freeze, chép `dataset-v1.json` và `ledger.jsonl` của campaign (bản trên `main` sau task-05) vào working tree, rồi chạy `final-analysis.sh` theo bản đăng ký trước mục 1.3.

Sau `frozen_at` không sửa file trong manifest; thay đổi bắt buộc thành phiên bản mới kèm lý do (protocol mục 6.3, 6.4).
