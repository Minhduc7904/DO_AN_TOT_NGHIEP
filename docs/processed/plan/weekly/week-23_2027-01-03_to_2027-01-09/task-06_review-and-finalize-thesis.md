# Task tuần: Review toàn bộ và hoàn thiện báo cáo

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-06_review-and-finalize-thesis` |
| Tuần | `week-23_2027-01-03_to_2027-01-09` |
| Trạng thái | Đã giao |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 08/01/2027 |
| Nhánh thực hiện | `docs/week-23/task-06-review-and-finalize-thesis` |

## Yêu cầu và phạm vi

### Cần thực hiện

Plan v0.4 tuần 23 ghi "review chéo toàn bộ báo cáo". Review của từng PR chương (task-02 đến task-05, task-10) chỉ thấy một phần; task này đọc cả báo cáo như hội đồng đọc, sửa, và ra bản hoàn chỉnh.

- **Review toàn bộ bằng agent độc lập** (không đọc ghi chú của agent viết), theo checklist viết trước khi review:
  - mỗi claim trong Mở đầu, đóng góp, kết luận có bằng chứng ở chương 5 hoặc findings, không nói quá tầng đăng ký;
  - số liệu: `check` không lỗi; số trong văn xuôi khớp bảng cùng chương;
  - câu chữ theo luật đề cương mục 1 trên toàn văn (tìm bằng lệnh và đọc);
  - trích dẫn: mọi `\cite` có mục, mục `chưa kiểm` được xử lý hoặc ghi;
  - nhất quán giữa chương (tên case, tên phương pháp, ký hiệu, nhãn), tham chiếu chéo, danh mục bảng và hình;
  - giới hạn và sai lệch: đủ mã đề cương yêu cầu ở đúng chương.
- **Bách đọc** bản biên dịch và ghi nhận xét; agent sửa theo nhận xét.
- **Sửa** mọi must-fix và should-fix; ghi các nit không sửa kèm lý do.
- **Ghép mẫu của trường** nếu Bách đã đưa: thay file phụ thuộc mẫu của task-01, chỉnh tên, thứ tự chương, trang bìa, style trích dẫn; trường `note` của 6 mục BibTeX `chưa kiểm` theo style (đổi sang trường không in hoặc lọc khi biên dịch, [đề cương](../../thesis-outline-v1.md) mục 6); soát lại viết hoa trong tiêu đề theo style của mẫu. Chưa có mẫu thì ghi việc ghép mẫu sang tuần 24.
- **Biên dịch bản hoàn chỉnh**: log không lỗi, không tham chiếu hay trích dẫn chưa giải quyết; lần đầu `references.bib` qua BibTeX hoặc biber thật (nếu task-01 chưa làm). PDF không commit (sinh lại được); ghi sha256, số trang, commit nguồn.

### Không thực hiện

- Không thêm nội dung mới ngoài đề cương; thiếu mục thì ghi và hỏi Bách.
- Không đổi kết luận theo cảm nhận của reviewer; chỉ sửa khi lệch findings hoặc gói.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-02, task-03, task-04, task-05, task-10 đã merge; [đề cương](../../thesis-outline-v1.md); [findings](../../../architecture/final-test-findings-v1.md).
- Người hoặc phần việc cần phối hợp: Bách đọc bản biên dịch; Bách đưa mẫu (nếu có).
- Rủi ro/giả định:
  - Không có thành viên thứ hai review (giai đoạn tự bắt kịp); đây là sai lệch so với plan, ghi ở chương 4 cùng L19.
  - Chưa cài TeX và Bách dùng Overleaf: Bách biên dịch, gửi log; agent sửa theo log. Bách chưa chọn cách biên dịch thì card ở `Chờ xử lý`.
  - Bách chưa đọc kịp bản biên dịch trong tuần: phần chưa đọc chuyển tuần 24, ghi rõ trong card; không tick DoD 2.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Checklist review và kết quả | Docs | Mô tả PR (hoặc file trong `docs/thesis/` nếu dài) |
| Bản sửa các chương | Docs | `docs/thesis/` |
| Bản biên dịch hoàn chỉnh | Khác | Ngoài Git; card ghi sha256, số trang, commit nguồn |

## Definition of Done

- [ ] Checklist review đã chạy trên toàn văn; kết quả (số mục theo mức) ghi trong PR; không còn must-fix.
- [ ] Bách đã đọc bản biên dịch; nhận xét đã xử lý hoặc ghi lý do không xử lý.
- [ ] Biên dịch không lỗi, không tham chiếu hay trích dẫn chưa giải quyết (nêu lệnh, engine; hoặc log Overleaf do Bách gửi).
- [ ] Mẫu của trường đã ghép, hoặc ghi rõ chưa có mẫu và chuyển tuần 24.
- [ ] `thesis_sources.py check`, `freeze_results.py check --hashes-only` và `freeze.mjs check --allow-test-runs` không lỗi; diff chỉ trong `docs/`.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: Chưa tạo.
- Kết quả review: Chưa review.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 09/12/2026 — lập card.
- Ghi chú/tồn đọng: không.
