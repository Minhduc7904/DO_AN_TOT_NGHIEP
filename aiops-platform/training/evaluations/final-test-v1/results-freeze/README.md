# Gói kết quả đóng băng `final-results-v1`

Task: `task-05_freeze-final-results` (tuần 21), [card](../../../../../docs/processed/plan/weekly/week-21_2026-12-20_to_2026-12-26/task-05_freeze-final-results.md).

Gói này là **nguồn duy nhất** cho số liệu, bảng và hình của báo cáo đồ án (tuần 22–23). Manifest [`final-results-v1.json`](final-results-v1.json) ghi sha256 của mọi file trong gói; `freeze_results.py check` kiểm lại.

## Manifest ghi gì

| Trường | Nội dung |
| --- | --- |
| `source_commit` | Commit chứa đúng nội dung gói, lúc build (nhánh task-05; vào `main` qua merge commit, nên là tổ tiên của `main`). Không rebase hay squash nhánh này khi merge, nếu không commit đó mất khỏi `main` |
| `main_at_freeze` | `origin/main` lúc build. Gói khác commit này đúng một dòng mục lục ở `final-test-v1/README.md` (thêm thư mục này) |
| `frozen_code_commit` | `599f9a0`: merge commit freeze của code, config và thủ tục phân tích (bản đăng ký, `frozen_at`) |
| `directories`, `files` | Ranh giới gói (mục dưới) và sha256 của từng file |
| `references` | Tài liệu kết quả dựa vào hoặc đặt cạnh: bản đăng ký, protocol, freeze manifest, dataset, các báo cáo validation và pilot. Không thuộc gói (đa số đã freeze từ trước), nhưng `check` vẫn kiểm sha256 để biết nguồn được trích không đổi |
| `tools` | Script của các lệnh kiểm bảng (`render.py`, `ftreport/`, `summarize.py`, `collect.py`, `c3_tables.py`, `c246_tables.py`). Không thuộc gói, nhưng băm để một script bị sửa (ví dụ cho luôn thoát 0) cũng làm `check` lỗi |
| `ledger` | sha256, số dòng và danh sách `run_id` của các dòng ledger của run test (xem dưới) |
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
| README được tài liệu kết quả trích | `final-test-v1/README.md`, `report/README.md`, `runtime/README.md` (ngoại lệ của bước kiểm 2), `case-study-c6/README.md`, `error-analysis/README.md` (giá trị không lấy được). Hệ quả: thêm một thư mục con vào `final-test-v1/` (và dòng mục lục của nó) hay sửa các README này là đổi gói, phải ra phiên bản mới |
| Tài liệu kết quả | `docs/processed/architecture/`: sanity check, 5 báo cáo tuần 20 (phát hiện, RCA, robustness và ablation, runtime, case study C6), 2 báo cáo error analysis, findings |

Loại khỏi gói, kèm lý do:
- **Script sinh output** (`report/render.py`, `report/ftreport/`, `runtime/*.py`, `runtime/bench.sh`, `case-study-c6/*.py`, `error-analysis/*.py`) và test của chúng: output đã băm; `check` chạy lại các lệnh kiểm của chúng để kiểm output và tài liệu khớp nhau.
- **Card, overview, explanations** mà tài liệu kết quả có trỏ tới: là hồ sơ tiến độ, còn được cập nhật.
- **Plan v0.4:** tài liệu kế hoạch, chỉ được trích cho ánh xạ RQ và dòng M5.
- **Code, config và spec của thủ tục** (`configs/*.json`, `baselines/dataset-v0-w30.json`, `experiments/freeze/final-analysis.sh`, `experiments/check-dataset.mjs`, `experiments/lib/spec.mjs`, …) mà tài liệu kết quả nhắc tới: định vị bằng `frozen_code_commit` `599f9a0`; config và thủ tục đã ghim sha256 trong `final-test-freeze-v1.json` (tham chiếu), kiểm bằng `freeze.mjs check`.
- **Ledger dùng chung** `experiments/ledger.jsonl`: mọi lần chạy runner sau này (demo tuần 22) đều thêm dòng, nên không băm cả file. Chọn băm **các dòng có `run_id` bắt đầu bằng `test-`**: 46 dòng, sự kiện bắt đầu và kết thúc của 23 run test (22 run cộng run bị thay). Không lọc theo `split: test` vì dòng `run.finished` không có trường `split`. Băm chuỗi các dòng đó, nối bằng `\n`, theo thứ tự trong file; manifest ghi thêm danh sách `run_id`. Thêm dòng của run khác không làm `check` lỗi; sửa, xóa dòng của run test, hay thêm run mới tên `test-…` thì lỗi. `campaign/campaign.jsonl` (log của driver campaign) đã nằm trong gói.
- **Cache Python** (`__pycache__`, `.pyc`, `.pytest_cache`) trong thư mục gói bị bỏ qua khi liệt kê.
- **Prediction và thư mục làm việc** `~/DATN/final-analysis-v1/work` (1,3 GB, ngoài Git): chỉ vào gói qua sha256 trong `pipeline/predictions-sha256.json`, không chép.

## Lệnh

Từ thư mục này, chỉ cần Python 3.12 (thư viện chuẩn):

```bash
python3 freeze_results.py check                 # manifest mới nhất: sha256 + lệnh kiểm bảng; cần ~/DATN/final-analysis-v1/work
python3 freeze_results.py check --hashes-only   # chỉ sha256, chạy được mọi checkout
python3 freeze_results.py check --manifest final-results-v1.json   # kiểm một phiên bản cụ thể
uv run --frozen --project ../../.. python -m pytest -p no:cacheprovider tests   # test của script
```

`check` (mặc định đọc manifest có số phiên bản lớn nhất) thoát khác 0 khi:
- một file của gói, tài liệu tham chiếu hay script kiểm bảng thiếu hoặc lệch sha256;
- thư mục của gói có file không có trong manifest (bỏ qua `__pycache__`);
- dòng ledger của run test đổi, hoặc tập run test trong ledger đổi;
- một lệnh kiểm bảng thoát khác 0 (bỏ qua với `--hashes-only`):
  - `report/render.py check` trên báo cáo phát hiện, RCA, robustness và findings; `render.py verify` (đọc lại nguồn của từng ô bảng);
  - `runtime/summarize.py --check` trên báo cáo runtime (cần thư mục làm việc);
  - `case-study-c6/collect.py --verify` (chỉ kiểm file đã chép với nguồn; bảng và hình của báo cáo C6, và sanity check, không có lệnh kiểm bảng nên chỉ được giữ bằng sha256);
  - `error-analysis/c3_tables.py --check`, `c246_tables.py --check` trên hai báo cáo error analysis.

`build` chỉ dùng khi ra phiên bản mới (mục dưới); manifest ghi vào `<phiên bản>.json` cùng thư mục. Nó dừng khi file đó đã có, khi tên file khác phiên bản, khi `--base` rỗng, khi một file của gói, tham chiếu hay script kiểm khác `--base` (mặc định `HEAD`) hoặc chưa commit, và khi phiên bản sau v1 không có changelog đủ khóa.

Không chạy script sinh output ở chế độ ghi (`render.py build`, `c3_tables.py`, `c246_tables.py`, `replay.py`, … không kèm `--check`/`--verify`): chúng ghi vào `out/` của gói. Output trùng nội dung thì `check` vẫn đạt, nhưng output khác là đổi gói.

## Luật sau đóng băng

1. **Số liệu, bảng và hình trong báo cáo đồ án lấy từ gói này.** Trích số thì dẫn file và mục trong gói. File ngoài gói (card, overview, explanations) không phải nguồn số.
2. **Đổi bất kỳ file nào trong gói, kể cả sửa câu chữ, phải ra manifest phiên bản mới** (`final-results-v2.json`, …): commit thay đổi, rồi `python3 freeze_results.py build --version final-results-v2 --changelog thay-doi.json` và commit manifest mới. Changelog là danh sách JSON, mỗi mục có các khóa `file`, `reason`, `numbers_changed` (có đổi số không), `previous_version`.
3. **Đổi tài liệu tham chiếu hay script kiểm bảng cũng phải ra phiên bản mới** theo cùng cách, changelog ghi rõ đó là tham chiếu hay script và có ảnh hưởng tới số nào trong gói không. Ví dụ: protocol hoặc bản đăng ký có phiên bản mới sau khi Đức review (findings L19).
4. **Không sửa manifest phiên bản cũ** và không sửa sha256 của nó tại chỗ. Phiên bản cũ giữ nguyên để đối chiếu; `check --manifest final-results-v1.json` khi đó sẽ báo lệch, đúng như mong đợi. sha256 của chính file manifest v1 ghi ở mục cuối để phát hiện sửa tại chỗ.
5. Thêm file mới vào thư mục của gói cũng là đổi gói (luật 2).
6. Không chạy lại thủ tục phân tích để thay số. Lỗi cài đặt rõ ràng xử lý theo bản đăng ký mục 12 (`final-test-preregistration-v2`), rồi ra phiên bản gói mới.

## Giới hạn của việc cưỡng chế

- CI của repo chỉ chạy `tests/` của project, và `.github/` không được sửa sau freeze, nên `check` và test ở đây **chạy tay**. Một PR đổi file trong gói không bị CI chặn; người review phải chạy `check --hashes-only` (khoảng 0,2 giây, không cần thư mục làm việc).
- Manifest nằm cùng repo nên có thể bị sửa cùng file nó băm. Đối chiếu sha256 của file manifest với mục cuối của README này (và overview tuần 21).

## Tag Git

Card đề xuất tag `final-results-v1` trên merge commit. Tag là ref dùng chung đẩy lên remote, nên chỉ tạo khi Bách đồng ý rõ trong yêu cầu hiện tại (`AGENTS.md`). **Chưa tạo:** khi bắt đầu task, Bách chưa có đồng ý đó. Manifest cùng `source_commit` đủ để định vị gói.

## sha256 của các file manifest

| Manifest | sha256 của file | `source_commit` |
| --- | --- | --- |
| `final-results-v1.json` | `abbb284fb5bcd4347a8f217744333716c913d5db5811cf1a1d12a0cce2d84658` | `1d92d5d` |

Phiên bản mới thì thêm dòng; không sửa dòng cũ.
