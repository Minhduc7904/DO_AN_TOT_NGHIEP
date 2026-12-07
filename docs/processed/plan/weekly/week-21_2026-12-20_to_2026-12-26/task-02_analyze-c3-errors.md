# Task tuần: Error analysis C3

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-02_analyze-c3-errors` |
| Tuần | `week-21_2026-12-20_to_2026-12-26` |
| Trạng thái | Đang thực hiện |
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
2. **Vì sao `e5-no-graph` và `e5-evidence-m` cùng làm cả 4 run C3 trượt trên test** (`ai` xuống hạng 2), trong khi ở validation engine đúng C3 nhờ E, không do graph ([báo cáo robustness và ablation](../../../architecture/final-test-robustness-ablation-report-v1.md) mục 4, 6). Cần trả lời:
   - P và evidence trace, log đóng góp bao nhiêu ở `rq4-full`;
   - candidate nào lên hạng 1 ở mỗi biến thể;
   - vì sao khác validation.
3. **Các run C3 trượt khi bớt trace** (báo cáo robustness mục 2, 3.3, 3.4), gồm các cặp bất đồng đứng sau câu trả lời RQ4:
   - `rq4-trace-keep10`: engine trượt lần lặp 3–5 (hạng 2); `base-manual-auto` trượt cả 4 run (hạng 4), kể cả lần lặp 2 nơi engine đúng;
   - `rq4-trace-keep50`: `base-manual-auto` trượt `test-c3-normal-mixed-r2` (hạng 4);
   - `rq4-drop-t`: cả 4 run, cả engine lẫn `base-manual-auto`.

   Trả lời: thành phần, evidence hay trace nào mất khi bớt trace, ở mỗi phương pháp.
4. **Độ trễ phát hiện C3 dao động 149, 265, 434 s ở lần lặp 2–4** ([báo cáo phát hiện](../../../architecture/final-test-detection-report-v1.md) mục 3). Kiểm giả thuyết đã ghi: job AI đến muộn như ở validation. Dùng cửa sổ `fused`, ground truth và log tải; không cần script task-01 nếu chỉ đọc cửa sổ.
5. **SimpleRCA và BARO ở C3** ([báo cáo RCA](../../../architecture/final-test-rca-report-v1.md) mục 2.3, bảng `rca-per-run`): SimpleRCA trượt lần lặp 2, 3, 5 (hạng 6, 7, 9); BARO đúng lần lặp 2, 3 (validation và demo đều trượt), trượt lần lặp 4, 5. Mô tả service được xếp trên `ai` và từ tín hiệu nào; ưu tiên thấp hơn bốn điểm trên.

Mỗi điểm trả lời theo dạng:
- cơ chế quan sát được, kèm giá trị trung gian, cửa sổ hoặc evidence dẫn chứng;
- chỗ chưa kiểm được;
- nhãn "phân tích khám phá".

Phát hiện có dấu hiệu lỗi cài đặt thì ghi lại, báo Bách và dừng phần bị ảnh hưởng. Bản đăng ký mục 12 yêu cầu bump version, chạy lại phần bị ảnh hưởng và viết `final-test-preregistration-v2`; đó là thay đổi phạm vi do Bách quyết, và chặn task-05. Không sửa ngầm.

### Không thực hiện

- Không đổi engine, config, giả thuyết hay kết luận đăng ký; không chạy lại thủ tục; không kiểm định mới.
- Không phân tích C2, C4, C6 hay `rq4-drop-m` (task-03).

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-01 đã merge; báo cáo tuần 20; `~/DATN/final-analysis-v1/work`, worktree freeze.
- Người hoặc phần việc cần phối hợp: không.
- Rủi ro/giả định:
  - **Bốn run không đủ để ước lượng tần suất cơ chế;** báo cáo mô tả đúng các run này. Run C3 lần lặp 2–4 cùng kế hoạch tải (công bố trước điểm 14).
  - **Giả thuyết job AI đến muộn cần log tải** của run: `~/DATN/wt-frozen-final-test-v1/aiops-platform/experiments/runs/<run>/workload/{k6-log.jsonl,actions.jsonl}`. Nếu không có trường cần, ghi là chưa kiểm được.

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

- Cập nhật gần nhất: 07/12/2026 — bắt đầu thực hiện trên nhánh `docs/week-21/task-02-analyze-c3-errors`.
- Ghi chú/tồn đọng: Chưa có.
