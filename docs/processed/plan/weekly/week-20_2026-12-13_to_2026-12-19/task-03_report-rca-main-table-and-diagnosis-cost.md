# Task tuần: Báo cáo bảng chính RCA (E2), chi phí chẩn đoán (E4) và độ ổn định

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-03_report-rca-main-table-and-diagnosis-cost` |
| Tuần | `week-20_2026-12-13_to_2026-12-19` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 16/12/2026 |
| Nhánh thực hiện | `docs/week-20/task-03-report-rca-main-table-and-diagnosis-cost` |

## Yêu cầu và phạm vi

### Cần thực hiện

Viết báo cáo RCA trên artifact đầy đủ, phần khoanh vùng và chi phí của RQ6 (plan v0.4 tuần 20, phần A), theo [bản đăng ký](../../../architecture/final-test-preregistration-v1.md) mục 2.2, 2.4, 6:

- **E2, kết quả đăng ký:** họ `e2-main` (m = 4; engine so với ngưỡng tĩnh, Max anomaly, SimpleRCA, BARO): n, b, c, p thô, p Holm, CI chênh lệch MRR, đạt hay không theo mục 1.3 (p Holm < 0,05 **và** b > c). Top-1, Top-3, MRR end-to-end của mọi phương pháp kèm CI, gộp và theo case; `rca_coverage`, `insufficient_evidence_runs`; mốc random và xếp hạng hằng (thực và giải tích).
- **E2, phần mô tả:** `base-manual-auto`, Earliest anomaly, Graph-aware simple: b, c, CI chênh lệch MRR; p in trong artifact không dùng cho kết luận nào. Với `base-manual-auto` không viết "ngang", "tương đương" (mục 2.2).
- **E4 (chỉ mô tả):** `base-manual-auto` `N_total` và artifact kết luận đúng theo case; engine `evidence_top1` theo case; run đúng/sai báo riêng, run không có chi phí đếm riêng; số artifact của `base-manual-auto` ở `rq4-trace-keep10`, `rq4-drop-t` (cạnh E3). Không dùng `evidence_count` của artifact (tổng mọi entry, mục 11). **Thời gian của E4:** ghi sai lệch so với bản đăng ký mục 2.4: `T_engine`, `T_base` trong artifact đo lúc máy bận nên không báo, thay bằng số đo trên máy rảnh của task-05 (dẫn sang báo cáo runtime). Không quy đổi thành thời gian của người.
- **Độ ổn định giữa lần lặp (mô tả theo plan v0.4 tuần 20, không thuộc giả thuyết đăng ký):** phương pháp nào đúng Top-1 ở lần lặp nào của từng case (ma trận của task-01); ghi rằng lần lặp 2–4 chỉ khác seed, lần lặp 5 ở cao điểm (công bố trước điểm 14).
- **Đặt cạnh kết quả đã công bố:** validation và demo M4 (công bố trước điểm 7, 8) để người đọc thấy test lặp lại hay khác mẫu đã biết; không đổi cách đọc theo đó. Mức tối thiểu phát hiện được của `e2-main` (8 cặp bất đồng cùng chiều, mục 3) nêu cạnh kết quả.
- **Giới hạn bắt buộc nêu:** ngày log trùng dữ liệu phát triển ([sanity check](../../../architecture/final-test-sanity-check-v1.md) mục 6; engine phát triển trên pilot có nền tải trùng ngày 30, 43 của 13 run nhóm 1; 7 run `healthy-spike` trùng ngày 40 với kế hoạch pilot cao điểm); công bố trước điểm 8, 9, 14. Mức ảnh hưởng chưa đo.
- **Phần khám phá** (nếu có): tách riêng, có nhãn.
- **Trả lời RQ6 phần khoanh vùng và chi phí:** một đoạn dẫn tới bảng và hình.

### Không thực hiện

- Không thêm hay bớt phương pháp khỏi họ `e2-main`, không gộp họ, không đổi sang một phía (mục 1.3, 6).
- Không chạy lại `evaluate-rca`, `compare-rca`; không sửa engine hay baseline theo kết quả.
- Không viết error analysis theo case (vì sao engine sai ở run nào) hay kết luận tổng thể: tuần 21.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-01 đã merge; `final-test-v1/rca/rq4-full/`, `compare/e2-main.json`, `compare/e2-descriptive.json`, `compare/e4-engine.json`; [rca-engine-validation-report-v1](../../../architecture/rca-engine-validation-report-v1.md), [rca-baseline-validation-report-v1](../../../architecture/rca-baseline-validation-report-v1.md), [rca-mvp-pilot-report-v1](../../../architecture/rca-mvp-pilot-report-v1.md).
- Người hoặc phần việc cần phối hợp: task-05 lấy cột chất lượng của bảng trade-off RQ5 từ báo cáo này; task-06 dùng số của run C6.
- Rủi ro/giả định: nếu test lặp lại mẫu validation (engine chỉ khác Max anomaly, Earliest anomaly, ngưỡng tĩnh, Graph-aware simple, SimpleRCA ở C3; không gồm BARO), họ `e2-main` có thể không đạt dù engine thắng ở C3 (mục 2.2); báo đúng như vậy.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Báo cáo RCA trên artifact đầy đủ (E2, E4, độ ổn định) | Docs | `docs/processed/architecture/final-test-rca-report-v1.md` |

## Definition of Done

- [x] Mọi bảng trong báo cáo khớp output của task-01 (lệnh `check` thoát 0).
- [x] Họ `e2-main` báo đủ n, b, c, p thô, p Holm, CI chênh lệch MRR; câu kết luận đúng bản đăng ký mục 6; mốc random và xếp hạng hằng có mặt.
- [x] E4 báo theo case với run đúng/sai/không có chi phí tách riêng; không có số thời gian đo lúc máy bận; sai lệch so với bản đăng ký mục 2.4 được ghi và dẫn sang task-05.
- [x] Giới hạn ngày log trùng và công bố trước điểm 8, 9, 14 có trong báo cáo; phần khám phá (nếu có) có nhãn.
- [x] `freeze.mjs check --allow-test-runs` không lỗi trên nhánh.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#147](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/147).
- Kết quả review: Review độc lập bằng agent (opus), 2 vòng: vòng 1 có 2 must-fix (khẳng định cơ chế C3 trên test khi chưa kiểm; chưa nêu SimpleRCA lệch mặc định `k_sigma` 2), 5 should-fix (so với demo M4, điều kiện CI rộng 0, công bố trước điểm 3 và 6, giới hạn ở phần đọc nhanh, câu về độ ổn định) và nit; vòng 2 `APPROVED` trên commit `8b6afa6`. Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). CI GitHub đạt trước khi merge. PR #147 được merge ngày 07/12/2026 theo chỉ thị của Bách (người phụ trách) bằng merge commit `bcdc416`; card chuyển `Hoàn thành` trên nhánh task-04.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 07/12/2026 — đã merge PR #147 (merge commit `bcdc416bf8a3ab3288a85df95d1976608d231063`). Trước đó cùng ngày — chờ review (PR #147): báo cáo [final-test-rca-report-v1](../../../architecture/final-test-rca-report-v1.md); `render.py check` thoát 0; `freeze.mjs check --allow-test-runs` không lỗi; renderer đổi nhãn cột "Run có chi phí" của `e4-manual-cost`.
- Ghi chú/tồn đọng: thời gian E4 (sai lệch so với bản đăng ký mục 2.4) chờ báo cáo runtime của task-05; cơ chế C3 trên test để error analysis tuần 21.
