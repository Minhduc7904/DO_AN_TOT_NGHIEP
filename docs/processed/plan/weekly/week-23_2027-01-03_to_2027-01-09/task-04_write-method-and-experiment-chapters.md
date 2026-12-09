# Task tuần: Chương 3 và chương 4 — Phương pháp và thực nghiệm

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-04_write-method-and-experiment-chapters` |
| Tuần | `week-23_2027-01-03_to_2027-01-09` |
| Trạng thái | Đã giao |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 06/01/2027 |
| Nhánh thực hiện | `docs/week-23/task-04-write-method-and-experiment-chapters` |

## Yêu cầu và phạm vi

### Cần thực hiện

Viết bằng LaTeX Chương 3 (Phương pháp phát hiện và RCA) và Chương 4 (Thực nghiệm) theo [đề cương](../../thesis-outline-v1.md) mục 2. Hai chương cùng một task vì chương 4 mô tả thủ tục đánh giá đúng các thành phần chương 3 định nghĩa.

- **Chương 3** (mục 3.1–3.5): feature và chuẩn hóa; bốn detector và luật incident; RCA engine (điểm A, T, P, E, V; graph; evidence; mechanism; verdict); các baseline và chỗ lệch bài gốc; chọn cấu hình trên validation rồi freeze trước test.
  - Hình H-pipeline và bảng T-params (đề cương mục 4.3): tham số chép từ config đã freeze (`detector-e1-v1.json`, `incident-e1-v1.json`, `rca-engine-v1.json`), không đổi giá trị. Tham số cấu hình không phải số kết quả, nhưng `check` vẫn báo là số gõ tay. Cách ưu tiên: sinh bảng bằng script đọc config đã freeze và `check` kiểm bằng sinh lại, như bảng của task-01. Nếu dùng `tex-allowlist.json` thì mỗi số một mục có ngữ cảnh và lý do ([README](../../../../thesis/README.md) mục Số gõ tay).
  - Giới hạn phải nêu: L8, L10, L21–L24, L36.
- **Chương 4** (mục 4.1–4.5): bộ bằng chứng E1–E8 và bảng RQ → E (nếu đã có ở Mở đầu thì trỏ về); dataset 32 slot, seed theo split, chia ngày log; metric, giả thuyết, họ kiểm định, mức tối thiểu; freeze và tính tái lập (mốc phát hành, runbook); môi trường chạy.
  - Bảng từ gói: `rca-run-set`, `e1-denominators`, `rca-denominators`, `stages`, `resources`.
  - Sai lệch phải nêu: D1–D16 (findings mục 7), L19. Thêm sai lệch của tuần 23: review toàn bộ không có thành viên thứ hai, Gate M6 làm theo ngoại lệ một người (overview tuần 23).
  - Mục 4.4, 4.5 nêu thêm các giới hạn mới của tuần 22 (không có mã L trong findings): 26 script phân tích thêm sau freeze không được băm; không có bản ghi phiên bản Docker, Compose, Node lúc campaign; image ghim bằng tag, không bằng digest; chưa kiểm trên máy khác hay trên Windows ([mốc phát hành](../../../architecture/system-release-baseline-v1.md) mục 9); lần thử runbook và demo của agent cùng máy với campaign, không tính là bằng chứng Gate R hay Gate M6 ([overview tuần 22](../week-22_2026-12-27_to_2027-01-02/weekly-overview.md), tiêu chí kết thúc tuần).
- Câu chữ của bản đăng ký giữ đúng nghĩa: giả thuyết, phép kiểm, ngưỡng viết như [bản đăng ký trước](../../../architecture/final-test-preregistration-v1.md), không diễn đạt lại theo kết quả.

### Không thực hiện

- Không viết kết quả (task-05). Chương 4 chỉ mô tả thiết kế thực nghiệm.
- Không đổi phép kiểm hay mô tả khác bản đăng ký; sai lệch đã có thì nêu như findings mục 7.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-01; task-03 (mềm: nhãn chương 2); system-overview mục 6, 7; [analysis blueprint v1](../../../architecture/analysis-anomaly-rca-blueprint-v1.md); ba báo cáo validation ([detection](../../../architecture/detection-validation-report-v1.md), [RCA engine](../../../architecture/rca-engine-validation-report-v1.md), [baseline](../../../architecture/rca-baseline-validation-report-v1.md)); [protocol v1](../../../architecture/evaluation-protocol-v1.md); bản đăng ký trước; [dataset-v1](../../../architecture/dataset-v1.md); [mốc phát hành](../../../architecture/system-release-baseline-v1.md); [báo cáo runtime](../../../architecture/final-test-runtime-report-v1.md).
- Người hoặc phần việc cần phối hợp: không.
- Rủi ro/giả định: chương 3 dễ dài; công thức điểm viết đủ để tái hiện, chi tiết cài đặt trỏ code ở mốc phát hành.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Chương 3 | Docs | File chương tương ứng trong `docs/thesis/` |
| Chương 4 | Docs | File chương tương ứng trong `docs/thesis/` |
| Hình H-pipeline, bảng T-params (và T-rq-e nếu chưa có) | Khác | `docs/thesis/` |

## Definition of Done

- [ ] Đủ các mục 3.1–3.5 và 4.1–4.5 của đề cương; mọi giới hạn và sai lệch đề cương yêu cầu được nêu, kèm mã.
- [ ] Tham số trong bảng T-params khớp config đã freeze (sinh lại bằng script, hoặc nêu cách đã đối chiếu); giả thuyết và phép kiểm khớp bản đăng ký; giới hạn của mốc phát hành mục 9 đã nêu.
- [ ] `thesis_sources.py check` không lỗi; biên dịch được cùng khung (hoặc ghi rõ chưa biên dịch và lý do).
- [ ] Review độc lập không còn must-fix.
- [ ] `freeze_results.py check --hashes-only` và `freeze.mjs check --allow-test-runs` không lỗi; diff chỉ trong `docs/`.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: Chưa tạo.
- Kết quả review: Chưa review.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 09/12/2026 — lập card.
- Ghi chú/tồn đọng: không.
