# Task tuần: Đóng băng gói kết quả final test v1

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-05_freeze-final-results` |
| Tuần | `week-21_2026-12-20_to_2026-12-26` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 26/12/2026 |
| Nhánh thực hiện | `feat/week-21/task-05-freeze-final-results` |

## Yêu cầu và phạm vi

### Cần thực hiện

Plan v0.4 tuần 21 kết thúc bằng "đóng băng kết quả", và tuần 22 (B) bắt đầu bằng "freeze figures/tables". Task này chốt một gói kết quả mà báo cáo đồ án chỉ được trích từ đó.

- **Manifest `final-results-v1`** (JSON, kèm README), ghi sha256 của:
  - evaluation artifact `final-test-v1/`: `e1/`, `rca/`, `compare/` (kể cả `e3-remaining/`), `pipeline/` (incident record, `pipeline-manifest.json`, `predictions-sha256.json`), `sanity/`, `campaign/`, `analysis/`;
  - dataset của campaign `experiments/datasets/dataset-v1.json`. Ledger dùng chung `experiments/ledger.jsonl` không băm cả file vì mọi lần chạy runner sau này (demo tuần 22) đều thêm dòng; chỉ băm các dòng `split: test` của campaign, hoặc dựa vào bản chụp `campaign/campaign.jsonl` đã có trong gói, chọn một và ghi trong README;
  - output renderer (`report/out/` bảng, hình, `index.json`);
  - số đo runtime (`runtime/raw/`, `runtime/summary/`);
  - dữ liệu và output của case study và error analysis (`case-study-c6/files/`, `case-study-c6/out/`, `error-analysis/out/`);
  - tài liệu kết quả: sanity check, 5 báo cáo tuần 20, 2 báo cáo error analysis, tài liệu findings.

  Script sinh output (`report/`, `runtime/*.py`, `case-study-c6/*.py`, `error-analysis/*.py`) không vào gói vì output của chúng đã băm; lệnh kiểm chạy lại chúng để kiểm khớp. Ba thư mục `analysis/`, `sanity/`, `campaign/` vào gói nguyên thư mục, kể cả script, vì đó là bằng chứng của campaign và thủ tục đã chạy. Mục nào ngoài danh sách trên mà báo cáo trích tới thì thêm vào gói hoặc ghi lý do loại trong README.

  Manifest ghi thêm commit `main` lúc đóng băng, commit freeze `599f9a0`, và các bản đăng ký, protocol mà kết quả dựa vào.
- **Lệnh kiểm** (script trong `final-test-v1/`, chỉ thư viện chuẩn):
  - tính lại sha256 và so manifest;
  - chạy kiểm khớp bảng của các tài liệu: `render.py check`, `summarize.py --check`, `collect.py --verify`;
  - thoát khác 0 khi lệch.
- **Luật sau đóng băng** (ghi trong README và overview):
  - số liệu trong báo cáo đồ án lấy từ gói;
  - mọi thay đổi file trong gói, kể cả sửa câu chữ, ra manifest phiên bản mới (`final-results-v2`, ...) kèm changelog: file đổi, lý do, có đổi số hay không;
  - sha256 của phiên bản cũ không bao giờ sửa tại chỗ.
- **Tag Git** `final-results-v1` trên merge commit: tag là ref dùng chung đẩy lên remote, nên theo luật quyền Git write của `AGENTS.md` chỉ tạo khi Bách đồng ý rõ trong yêu cầu hiện tại. Không có đồng ý thì manifest và commit là đủ.

### Không thực hiện

- Không đổi nội dung kết quả, bảng hay số; không chạy lại thủ tục.
- Không freeze code hệ thống, clean-machine setup hay demo (việc của tuần 22, phần A).

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-04 đã merge (mọi tài liệu kết quả của tuần 21 đã có trên `main`).
- Người hoặc phần việc cần phối hợp: không.
- Rủi ro/giả định:
  - **Ranh giới gói:** quá rộng thì mỗi lần sửa câu chữ phải ra phiên bản mới; quá hẹp thì báo cáo trích file ngoài gói. Gói gồm artifact, output script và tài liệu kết quả; không gồm card, overview, explanations.
  - **File lớn ngoài Git** (prediction, output benchmark) chỉ vào gói qua sha256 đã có (`predictions-sha256.json`), không chép.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Manifest, script kiểm, README | Code / Data | `aiops-platform/training/evaluations/final-test-v1/results-freeze/` |
| Luật sau đóng băng | Docs | README trên và overview tuần 21 |

## Definition of Done

- [x] Manifest liệt kê mọi file trong ranh giới gói với sha256, commit `main` lúc đóng băng và commit freeze.
- [x] Lệnh kiểm thoát 0 trên nhánh và sau merge trên `main`; test cho thấy nó thoát khác 0 khi một file trong gói bị sửa hoặc thiếu.
- [x] README ghi ranh giới gói, lệnh kiểm và luật sau đóng băng.
- [x] `freeze.mjs check --allow-test-runs` không lỗi; `ruff check .` và `ruff format --check .` đạt.
- [x] Tag `final-results-v1` đã tạo theo đồng ý của Bách, hoặc ghi rõ chưa tạo vì chưa có đồng ý.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#157](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/157).
- Kết quả review: review độc lập bằng agent (opus, high): 2 must-fix (lệnh ra v2 không chạy vì `--manifest` mặc định cố định v1; luật không nói gì khi tài liệu tham chiếu đổi), 8 should-fix, 6 nit; đã sửa, trừ thêm bước CI (`.github/` không được sửa sau freeze). Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). CI GitHub đạt trước khi merge. PR #157 được merge ngày 07/12/2026 theo chỉ thị của Bách ("tôi là Bách, merge #157") bằng merge commit `0221db4`; card chuyển `Hoàn thành` ở nhánh kết thúc tuần 21.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 07/12/2026 — đã merge PR #157 (merge commit `0221db489a4242f4f82501ffc96f762458f3d98c`). Trên `main` `0221db4`: `freeze_results.py check` (sha256 và 6 lệnh kiểm bảng) `errors: []`, `source_commit` `1d92d5d` là tổ tiên của `main`, `freeze.mjs check --allow-test-runs` không lỗi. Trước đó cùng ngày — mở PR #157. Gói `final-results-v1` ở [`final-test-v1/results-freeze/`](../../../../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md): 1.321 file của gói, 11 tài liệu tham chiếu, 16 script kiểm bảng, 46 dòng ledger của 23 run test; `source_commit` `1d92d5d`, `main_at_freeze` `d037dbb` (khác đúng một dòng mục lục ở `final-test-v1/README.md`), commit freeze `599f9a0`. sha256 của file manifest: `abbb284fb5bcd4347a8f217744333716c913d5db5811cf1a1d12a0cce2d84658`. `freeze_results.py check` (sha256 và 6 lệnh kiểm bảng) thoát 0 trên nhánh; thử sửa một ô bảng thì thoát 1. 18 test của script đạt; ruff sạch; `freeze.mjs check --allow-test-runs` không lỗi.
- Ghi chú/tồn đọng:
  - **DoD lệnh kiểm trên `main`:** đã chạy sau merge, đạt (dòng Cập nhật gần nhất).
  - **Tag `final-results-v1` chưa tạo:** Bách chưa đồng ý rõ trong yêu cầu (`AGENTS.md`). Manifest và `source_commit` đủ để định vị gói.
  - **Ngoài card:** băm thêm script của lệnh kiểm bảng (`tools`) và danh sách `run_id` của ledger; luật ghi rõ đổi tài liệu tham chiếu hay script kiểm cũng ra phiên bản mới. CI không chạy `check` (`.github/` không được sửa sau freeze); người review PR chạy tay `check --hashes-only`.
  - Manifest được dựng lại một lần trên nhánh sau review (chưa merge, chưa phải phiên bản đã công bố).
