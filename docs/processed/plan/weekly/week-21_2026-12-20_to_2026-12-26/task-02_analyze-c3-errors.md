# Task tuần: Error analysis C3

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-02_analyze-c3-errors` |
| Tuần | `week-21_2026-12-20_to_2026-12-26` |
| Trạng thái | Đã giao |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 23/12/2026 |
| Nhánh thực hiện | `docs/week-21/task-02-analyze-c3-errors` |

## Yêu cầu và phạm vi

### Cần thực hiện

C3 là nơi tập trung các lần trượt và khác biệt so với validation mà báo cáo tuần 20 để cho tuần 21. Giải thích từng điểm dưới bằng giá trị trung gian từ script task-01, trên 4 run C3 (lần lặp 2–5):

1. **Vì sao engine và `base-manual-auto` xếp `ai` đầu, còn bốn baseline điểm bất thường xếp `ai-worker`** ([báo cáo RCA](../../../architecture/final-test-rca-report-v1.md) mục 4). Cần trả lời:
   - evidence và thành phần nào đưa `ai` lên hạng 1;
   - có đúng luật quy bằng chứng dependency về chủ sở hữu như ở validation không (công bố trước điểm 9);
   - có bằng chứng độc lập từ `ai` không.
2. **Vì sao tắt graph (`e5-no-graph`) làm cả 4 run C3 trượt trên test,** trong khi ở validation engine đúng C3 nhờ E, không do graph ([báo cáo robustness và ablation](../../../architecture/final-test-robustness-ablation-report-v1.md) mục 4). Cần trả lời:
   - P đóng góp bao nhiêu ở `rq4-full`;
   - candidate nào lên hạng 1 khi P = 0;
   - vì sao khác validation.
3. **Các run C3 trượt ở `rq4-trace-keep10`** (engine trượt lần lặp 3–5) **và `rq4-drop-t`** (cả 4 run, cả engine lẫn `base-manual-auto`; báo cáo robustness mục 3.1, 3.4): thành phần hoặc evidence nào mất khi bớt trace.
4. **Độ trễ phát hiện C3 dao động 149, 265, 434 s ở lần lặp 2–4** ([báo cáo phát hiện](../../../architecture/final-test-detection-report-v1.md) mục 3). Kiểm giả thuyết đã ghi: job AI đến muộn như ở validation. Dùng cửa sổ `fused`, ground truth và log tải; không cần script task-01 nếu chỉ đọc cửa sổ.
5. **BARO đúng C3 ở 2/4 run** (lần lặp 2, 3), trong khi validation và demo đều trượt: điểm của BARO theo service ở các run đúng và sai. Mô tả, ưu tiên thấp hơn bốn điểm trên.

Mỗi điểm trả lời theo dạng:
- cơ chế quan sát được, kèm giá trị trung gian, cửa sổ hoặc evidence dẫn chứng;
- chỗ chưa kiểm được;
- nhãn "phân tích khám phá".

Phát hiện có dấu hiệu lỗi cài đặt thì ghi lại và xử lý theo bản đăng ký mục 12, không sửa ngầm.

### Không thực hiện

- Không đổi engine, config, giả thuyết hay kết luận đăng ký; không chạy lại thủ tục; không kiểm định mới.
- Không phân tích C2, C4, C6 hay `rq4-drop-m` (task-03).

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-01 đã merge; báo cáo tuần 20; `~/DATN/final-analysis-v1/work`, worktree freeze.
- Người hoặc phần việc cần phối hợp: không.
- Rủi ro/giả định:
  - **Bốn run không đủ để ước lượng tần suất cơ chế;** báo cáo mô tả đúng các run này. Run C3 lần lặp 2–4 cùng kế hoạch tải (công bố trước điểm 14).
  - **Giả thuyết job AI đến muộn cần log tải** (k6) của run. Nếu artifact không có trường cần, ghi là chưa kiểm được.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Error analysis C3 | Docs | `docs/processed/architecture/final-test-error-analysis-c3-v1.md` |
| Giá trị trung gian của các run C3 dùng trong báo cáo | Data | `aiops-platform/training/evaluations/final-test-v1/error-analysis/out/` |

## Definition of Done

- [ ] Năm điểm trên mỗi điểm có câu trả lời kèm dẫn chứng, hoặc ghi rõ chưa kiểm được và vì sao.
- [ ] Mọi giá trị trung gian trích trong báo cáo có trong `error-analysis/out/` và đến từ phát lại đã kiểm trùng prediction.
- [ ] Số trích từ báo cáo tuần 20 khớp bảng đã sinh (renderer `check` hoặc trích kèm tên bảng).
- [ ] Kết luận có nhãn khám phá; không câu nào đổi kết luận của giả thuyết đăng ký.
- [ ] `freeze.mjs check --allow-test-runs` không lỗi trên nhánh.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: Chưa tạo.
- Kết quả review: Chưa review.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 07/12/2026 — lập card.
- Ghi chú/tồn đọng: Chưa có.
