# Task tuần: Findings, limitations và Gate M5

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-04_write-findings-limitations-and-gate-m5` |
| Tuần | `week-21_2026-12-20_to_2026-12-26` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 25/12/2026 |
| Nhánh thực hiện | `docs/week-21/task-04-write-findings-limitations-and-gate-m5` |

## Yêu cầu và phạm vi

### Cần thực hiện

Kết quả final test v1 hiện nằm ở 5 báo cáo tuần 20 và 2 báo cáo error analysis tuần 21. Task này viết một tài liệu tổng hợp làm nguồn cho chương kết quả và limitation của báo cáo đồ án (tuần 22). Tài liệu không thêm số mới.

- **Câu trả lời RQ1–RQ6 và E1–E5, E8** theo ánh xạ của overview tuần 20:
  - mỗi câu một đoạn ngắn, dẫn tới bảng hoặc hình đã sinh;
  - câu chữ đúng bản đăng ký mục 6 ("không đủ bằng chứng để kết luận khác biệt" khi p Holm ≥ 0,05; E1, E4, runtime chỉ mô tả);
  - tách rõ ba phần: **kết quả đăng ký**, **phân tích mô tả theo plan** (RQ5, RQ6, độ ổn định), **phân tích khám phá** (error analysis).
- **Findings:** các cơ chế error analysis đã xác nhận, mỗi mục ghi mức bằng chứng (đo trực tiếp, phát lại, hay suy luận) và số run. Gồm phát hiện về P của C6 ở validation (task-03 điểm 5).
- **Limitations hợp nhất:** gộp mục giới hạn của mọi báo cáo thành một danh sách không trùng, nhóm theo:
  - dữ liệu và workload: ngày log trùng dữ liệu phát triển, kế hoạch tải dùng chung, run không độc lập;
  - thiết kế đánh giá: 4 run mỗi case, engine phát triển trên cùng bốn case, validation nhỏ, export trace v1/v2;
  - baseline: `base-manual-auto` không phải người, E7 không áp dụng;
  - đo lường: máy dùng chung, ranh giới I/O;
  - phạm vi: E6, C1, C5, C7 không làm.

  Nguồn gồm cả [sanity check](../../../architecture/final-test-sanity-check-v1.md). Mỗi mục ghi nguồn (tài liệu và mục) và ảnh hưởng tới cách đọc kết quả.
- **Kiểm Gate M5:** "Kết quả đủ trả lời RQ1–RQ6 và E1–E5, E8 mà không cần thêm tính năng mới". Ghi:
  - bảng từng RQ/E, có câu trả lời hay không, nguồn;
  - đối chiếu cả dòng M5 của bảng mốc plan v0.4 mục 4 ("error analysis hoàn tất; E6 nếu kịp");
  - kết luận gate.

  Mục nào thiếu thì ghi và nêu cách xử lý (không thêm tính năng).
- **Sai lệch so với thủ tục và bản đăng ký** của cả tuần 19–21, gom một chỗ:
  - chạy bù `compare-rca` cho E3;
  - thời gian E4 đo lại trên máy rảnh;
  - sửa mô tả luật đo task-05;
  - tiêu chí RQ5 chốt sau E2;
  - lệch so với card case study;
  - các sai lệch ở sanity check mục 1 (task-06 tuần 19 chạy E3/E5 dù card ghi không; lần chạy `attempt1` chồng tiến trình và đã mở log có kết quả hạng 1; đổi đường dẫn output);
  - ngày log trùng dữ liệu phát triển, mà báo cáo phát hiện, RCA, robustness và sanity check mục 6 ghi là sai lệch phát hiện sau khi đã có output.

### Không thực hiện

- Không tính số mới, không chạy lại gì; mọi số trích từ báo cáo và bảng đã sinh.
- Không viết chương báo cáo đồ án (tuần 22); không sửa tài liệu đã freeze.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-02 và task-03 đã merge; 5 báo cáo tuần 20.
- Người hoặc phần việc cần phối hợp: không.
- Rủi ro/giả định:
  - **Tổng hợp dễ làm số lệch nguồn.** Mỗi số trích kèm bảng hoặc mục nguồn; bảng chép từ output renderer thì dùng marker để `render.py check`, `summarize.py --check` kiểm được.
  - **Viết quá mức bằng chứng:** không viết "ngang", "tương đương", "tốt hơn" khi giả thuyết không đạt.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Findings, limitations và Gate M5 | Docs | `docs/processed/architecture/final-test-findings-v1.md` |

## Definition of Done

- [x] RQ1–RQ6, E1–E5, E8 mỗi mục có câu trả lời dẫn tới bảng, hình hoặc mục báo cáo; câu chữ khớp bản đăng ký mục 6.
- [x] Ba phần (đăng ký, mô tả theo plan, khám phá) tách rõ; findings ghi mức bằng chứng và số run.
- [x] Danh sách limitations hợp nhất có nguồn từng mục và không bỏ sót mục giới hạn nào của các báo cáo nguồn, kể cả sanity check (đối chiếu từng báo cáo).
- [x] Gate M5 có bảng kiểm và kết luận.
- [x] Bảng chép từ output script qua lệnh kiểm tương ứng; `freeze.mjs check --allow-test-runs` không lỗi trên nhánh.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#156](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/156).
- Kết quả review: review độc lập bằng agent (opus, high): 3 must-fix (F11 viết quá mức bằng chứng ở C4; số lệnh phát lại 98 thay vì 82; câu trả lời RQ thiếu bộ số của bản đăng ký mục 6), 7 should-fix, 7 nit; đã sửa ở commit thứ hai của PR. Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). CI GitHub đạt trước khi merge. PR #156 được merge ngày 07/12/2026 theo chỉ thị của Bách ("tôi là Bách, merge #156") bằng merge commit `d037dbb`; card chuyển `Hoàn thành` ở commit đầu nhánh task-05.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 07/12/2026 — đã merge PR #156 (merge commit `d037dbb204fc020305c480949f101fa43fe7b2d9`). Trước đó cùng ngày — mở PR #156. Tài liệu [final-test-findings-v1](../../../architecture/final-test-findings-v1.md): kết quả đăng ký (mục 2), câu trả lời RQ1–RQ6 (mục 3), phân tích mô tả (mục 4), 14 finding có mức bằng chứng và số run (mục 5), 36 giới hạn kèm bảng đối chiếu từng báo cáo nguồn (mục 6), 15 sai lệch tuần 19–21 (mục 7), Gate M5 **đạt** theo kiểm của task, chờ Bách xác nhận (mục 8). `render.py check` 0 lỗi trên tài liệu này và ba báo cáo tuần 20 có sửa; `c246_tables.py --check` 14 bảng, 0 lỗi; `collect.py --verify` 0 lỗi; test `error-analysis/` chạy tay đạt; ruff sạch; `freeze.mjs check --allow-test-runs` không lỗi.
- Ghi chú/tồn đọng:
  - **Quyết định SimpleRCA (D12):** Bách giao agent chọn hướng tốt nhất; chọn ghi nhiễu dấu phẩy động thành sai lệch đã đo, không chạy lại, không `final-test-preregistration-v2`, với điều kiện không kết luận nào đổi ở E2, E3. Kiểm ở 6 điều kiện E3: không run nào đổi đúng/sai Top-1 hay Top-3. Không chặn task-05.
  - **Lệch so với card (D13):** card ghi "không chạy lại gì"; để kiểm điều kiện của D12, task chạy 82 lệnh phát lại SimpleRCA (code freeze, kiểm trùng prediction) và mở rộng `simplerca_noise.py`, `c246_tables.py` (bảng `simplerca-noise-e3` ở báo cáo error analysis C2, C4, C6 mục 5.1). Tài liệu findings chỉ trích số đó.
  - **Ngoài sản phẩm của card:** thêm dòng "Bổ sung sau error analysis tuần 21" vào báo cáo phát hiện mục 3, RCA mục 0, 2.3, 4, 6, 7, robustness mục 6 và case study mục 6, chỗ còn ghi cơ chế chưa kiểm (không đổi bảng có marker); thêm dòng mục lục ở `final-test-v1/README.md`.
