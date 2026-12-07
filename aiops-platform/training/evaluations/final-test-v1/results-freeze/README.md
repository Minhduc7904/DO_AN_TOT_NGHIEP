# Gói kết quả đóng băng `final-results-v1`

Task: `task-05_freeze-final-results` (tuần 21), [card](../../../../../docs/processed/plan/weekly/week-21_2026-12-20_to_2026-12-26/task-05_freeze-final-results.md).

Gói này là **nguồn duy nhất** cho số liệu, bảng và hình của báo cáo đồ án (tuần 22–23). Manifest [`final-results-v1.json`](final-results-v1.json) ghi sha256 của mọi file trong gói; `freeze_results.py check` kiểm lại.

## Manifest ghi gì

| Trường | Nội dung |
| --- | --- |
| `source_commit` | Commit chứa đúng nội dung gói, lúc build (nhánh task-05; vào `main` qua merge commit, nên là tổ tiên của `main`) |
| `main_at_freeze` | `origin/main` lúc build. Gói khác commit này đúng một dòng mục lục ở `final-test-v1/README.md` (thêm thư mục này) |
| `frozen_code_commit` | `599f9a0`: merge commit freeze của code, config và thủ tục phân tích (bản đăng ký, `frozen_at`) |
| `directories`, `files` | Ranh giới gói (mục dưới) và sha256 của từng file |
| `references` | Tài liệu kết quả dựa vào hoặc đặt cạnh: bản đăng ký, protocol, freeze manifest, dataset, các báo cáo validation và pilot. Không thuộc gói (đa số đã freeze từ trước), nhưng `check` vẫn kiểm sha256 để biết nguồn được trích không đổi |
| `ledger` | sha256 của các dòng ledger của run test (xem dưới) |
| `external` | Prediction ngoài Git: vào gói qua `pipeline/predictions-sha256.json` |
| `changelog` | Rỗng ở v1; bắt buộc từ v2 |

## Ranh giới gói

Gồm artifact, output của script và tài liệu kết quả; không gồm card, overview, explanations hay script sinh output.

| Phần | Đường dẫn |
| --- | --- |
| Evaluation artifact (nguyên thư mục) | `final-test-v1/e1/`, `rca/`, `compare/` (kể cả `e3-remaining/`), `pipeline/` (incident record, `pipeline-manifest.json`, `predictions-sha256.json`) |
| Bằng chứng campaign và thủ tục (nguyên thư mục, kể cả script) | `final-test-v1/sanity/`, `campaign/`, `analysis/` |
| Output của script | `report/out/` (bảng, hình, `index.json`); `runtime/raw/`, `runtime/summary/`; `case-study-c6/files/`, `case-study-c6/out/`, `case-study-c6/files-sha256.json`; `error-analysis/out/` |
| Dataset của campaign | `aiops-platform/experiments/datasets/dataset-v1.json` |
| README được tài liệu kết quả trích | `final-test-v1/README.md`, `report/README.md`, `runtime/README.md` (ngoại lệ của bước kiểm 2), `case-study-c6/README.md`, `error-analysis/README.md` (giá trị không lấy được) |
| Tài liệu kết quả | `docs/processed/architecture/`: sanity check, 5 báo cáo tuần 20 (phát hiện, RCA, robustness và ablation, runtime, case study C6), 2 báo cáo error analysis, findings |

Loại khỏi gói, kèm lý do:
- **Script sinh output** (`report/render.py`, `report/ftreport/`, `runtime/*.py`, `runtime/bench.sh`, `case-study-c6/*.py`, `error-analysis/*.py`) và test của chúng: output đã băm; `check` chạy lại các lệnh kiểm của chúng để kiểm output và tài liệu khớp nhau.
- **Card, overview, explanations** mà tài liệu kết quả có trỏ tới: là hồ sơ tiến độ, còn được cập nhật.
- **Plan v0.4:** tài liệu kế hoạch, chỉ được trích cho ánh xạ RQ và dòng M5.
- **Ledger dùng chung** `experiments/ledger.jsonl`: mọi lần chạy runner sau này (demo tuần 22) đều thêm dòng, nên không băm cả file. Chọn băm **các dòng có `run_id` bắt đầu bằng `test-`** (sự kiện bắt đầu và kết thúc của 23 run test, gồm run bị thay): chuỗi các dòng đó, nối bằng `\n`, theo thứ tự trong file. Thêm dòng của run khác không làm `check` lỗi; sửa hay xóa dòng của run test thì lỗi. `campaign/campaign.jsonl` (log của driver campaign) đã nằm trong gói.
- **Prediction và thư mục làm việc** `~/DATN/final-analysis-v1/work` (1,3 GB, ngoài Git): chỉ vào gói qua sha256 trong `pipeline/predictions-sha256.json`, không chép.

## Lệnh

Từ thư mục này, chỉ cần Python 3.12 (thư viện chuẩn):

```bash
python3 freeze_results.py check                 # sha256 + lệnh kiểm bảng; cần ~/DATN/final-analysis-v1/work
python3 freeze_results.py check --hashes-only   # chỉ sha256, chạy được mọi checkout
uv run --frozen --project ../../.. python -m pytest -p no:cacheprovider tests   # test của script
```

`check` thoát khác 0 khi:
- một file của gói hoặc tài liệu tham chiếu thiếu hay lệch sha256;
- thư mục của gói có file không có trong manifest (bỏ qua `__pycache__`);
- dòng ledger của run test đổi;
- một lệnh kiểm bảng thoát khác 0 (bỏ qua với `--hashes-only`):
  - `report/render.py check` trên báo cáo phát hiện, RCA, robustness và findings; `render.py verify` (đọc lại nguồn của từng ô bảng);
  - `runtime/summarize.py --check` trên báo cáo runtime (cần thư mục làm việc);
  - `case-study-c6/collect.py --verify`;
  - `error-analysis/c3_tables.py --check`, `c246_tables.py --check` trên hai báo cáo error analysis.

`build` chỉ dùng khi ra phiên bản mới (mục dưới). Nó dừng khi file manifest đã có, khi một file của gói khác `--base` (mặc định `HEAD`) hoặc chưa commit, và khi phiên bản sau v1 không có `--changelog`.

## Luật sau đóng băng

1. **Số liệu, bảng và hình trong báo cáo đồ án lấy từ gói này.** Trích số thì dẫn file và mục trong gói. File ngoài gói (card, overview, explanations) không phải nguồn số.
2. **Đổi bất kỳ file nào trong gói, kể cả sửa câu chữ, phải ra manifest phiên bản mới** (`final-results-v2.json`, …) bằng `build --version final-results-v2 --changelog <file>`. Changelog là danh sách JSON, mỗi mục ghi: file đổi, lý do, có đổi số hay không, và phiên bản trước.
3. **Không sửa manifest phiên bản cũ** và không sửa sha256 của nó tại chỗ. Phiên bản cũ giữ nguyên để đối chiếu; `check --manifest final-results-v1.json` khi đó sẽ báo lệch, đúng như mong đợi.
4. Thêm file mới vào thư mục của gói cũng là đổi gói (luật 2).
5. Không chạy lại thủ tục phân tích để thay số. Lỗi cài đặt rõ ràng xử lý theo bản đăng ký mục 12 (`final-test-preregistration-v2`), rồi ra phiên bản gói mới.

## Tag Git

Card đề xuất tag `final-results-v1` trên merge commit. Tag là ref dùng chung đẩy lên remote, nên chỉ tạo khi Bách đồng ý rõ trong yêu cầu hiện tại (`AGENTS.md`). **Chưa tạo:** khi bắt đầu task, Bách chưa có đồng ý đó. Manifest cùng `source_commit` đủ để định vị gói.
