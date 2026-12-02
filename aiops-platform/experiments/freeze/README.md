# Final-test freeze (task-04 tuần 19)

Freeze manifest máy đọc của campaign test `final-test-v1` (evaluation-protocol-v1 mục 6.3) và lệnh kiểm. Bản đăng ký trước (giả thuyết E1–E5, phép kiểm, công bố trước) ở [final-test-preregistration-v1](../../../docs/processed/architecture/final-test-preregistration-v1.md).

| File | Nội dung |
| --- | --- |
| `final-test-freeze-v1.json` | `final-test-freeze.v1`: `analysis_code_commit`, mỗi mục của mục 6.3 với sha256 và version của config, tài liệu, file dữ liệu; giá trị suy từ `dataset-v1` (K, R, slot cao điểm, seed, kế hoạch); sha256 của file ngoài Git (file phiên Moodle, kế hoạch phiên, model IForest) |
| `freeze.mjs` | `build` sinh manifest từ danh sách `ITEMS`; `check` đối chiếu repo với manifest đã commit |
| `freeze.test.mjs` | Test trên repo git tạm |

```bash
# Sinh lại (chỉ trước frozen_at; cần file ngoài Git cục bộ)
node aiops-platform/experiments/freeze/freeze.mjs build --load-dir <thư mục load có data/> --models-dir <thư mục models>
# Kiểm trước campaign (task-05) trên checkout của merge commit freeze
node aiops-platform/experiments/freeze/freeze.mjs check --require-external --load-dir … --models-dir …
```

`check` báo lỗi khi:

- sha256 của file trong Git khác manifest. Riêng `dataset-v1.json`: khi campaign gắn `run_id`, chỉ cần trùng phần khai báo (`declaration_sha256`, slot bỏ `run_id`, `replaced_run_ids`);
- file ngoài Git có mặt nhưng khác sha256; vắng mặt là cảnh báo, với `--require-external` là lỗi;
- `analysis_code_commit` không phải tổ tiên của `--rev`, hoặc `git diff` từ commit đó chạm file ngoài `docs/` và thư mục này;
- ledger đã có run `split: test` (sau khi campaign bắt đầu thì thêm `--allow-test-runs`).

`frozen_at` là thời điểm merge commit của PR freeze lên `main`; `check` in commit đầu tiên trên first-parent của `--rev` có manifest này. Sau `frozen_at` không sửa file trong manifest; thay đổi bắt buộc thành phiên bản mới kèm lý do (protocol mục 6.3, 6.4).
