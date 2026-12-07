# Task tuần: Script phát lại có đo cho error analysis

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-01_build-error-analysis-replay` |
| Tuần | `week-21_2026-12-20_to_2026-12-26` |
| Trạng thái | Đã giao |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 21/12/2026 |
| Nhánh thực hiện | `feat/week-21/task-01-build-error-analysis-replay` |

## Yêu cầu và phạm vi

### Cần thực hiện

Error analysis cần giá trị trung gian mà engine và baseline không ghi vào output:
- triệu chứng a(u) và onset;
- onset từng candidate;
- đường giải thích tốt nhất cho từng cặp (candidate, triệu chứng);
- điểm từng candidate trước khi xếp hạng;
- cửa sổ đã quy về candidate nào;
- evidence ứng viên trước khi chọn;
- với `base-manual-auto`: span và nhánh từng trace.

Case study C6 (task-06 tuần 20) cho thấy dựng lại các giá trị này bằng tay dễ lệch. Task này viết script lấy chúng từ chính code đã freeze.

- **Script `replay`** trong `aiops-platform/training/evaluations/final-test-v1/error-analysis/`:
  - **Chạy và đầu vào:**
    - chạy bằng môi trường của worktree freeze (`uv run --frozen --project ~/DATN/wt-frozen-final-test-v1/aiops-platform/training`), import hàm của engine, baseline và `base-manual-auto` từ code tại `599f9a0`;
    - không sao chép hay sửa logic;
    - đầu vào là thư mục `work/pipeline/<run>/<điều kiện>/` đã có, cùng config đã freeze, đúng như lệnh của thủ tục đã chạy.
  - **Kiểm trùng trước khi ghi:** dựng lại `RcaIncidentResult` (hoặc thứ hạng và điểm) cho incident và so với file prediction trong `~/DATN/final-analysis-v1/work`, bằng cách so của `analysis/compare_rerun.py`. Lệch thì dừng, không ghi giá trị trung gian.
  - **Ghi giá trị trung gian:** JSON cho mỗi (run, điều kiện, phương pháp, incident), gồm:
    - `ComponentScores` của engine: `symptoms`, `onsets`, `explanations`, `edge_peaks`, `notes`;
    - cửa sổ trong `window_rows` và candidate nhận từng cửa sổ;
    - điểm từng candidate của các baseline điểm bất thường;
    - với `base-manual-auto`: trace đã chọn, nhánh lỗi/chậm, span kết luận.
- **Test:**
  - Trên dữ liệu dựng tay: kiểm phần ghi và phần so sánh, kể cả trường hợp lệch phải dừng.
  - Trên run C6 của case study (`test-c6-normal-mixed-r2`, `rq4-full`): giá trị trung gian phải khớp những gì case study đã dựng lại. Đó là:
    - triệu chứng `gateway` từ 22:19:45 và `ai-worker` từ 22:20:00;
    - onset của `identity` không muộn hơn 22:20:00;
    - P = 1 với đường tốt nhất `identity → ai-worker`.

  Chỗ nào khác thì ghi lại; nếu case study sai thì sửa ở task-03.
- README ghi lệnh, phạm vi, và vì sao đây không phải chạy lại thủ tục: không đổi phép tính, output phải trùng prediction đã freeze.

### Không thực hiện

- Không sửa code trong `aiops-platform/training/src`, config hay engine; không thêm dependency vào project.
- Không tính chỉ số hay kiểm định mới; không chạy lại `final-analysis.sh`.
- Không viết error analysis (task-02, task-03).

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước:
  - tuần 20 đã merge;
  - worktree freeze `~/DATN/wt-frozen-final-test-v1` và `~/DATN/final-analysis-v1/work` còn nguyên (kiểm bằng `runtime/check_index.py`).
- Người hoặc phần việc cần phối hợp: không.
- Rủi ro/giả định:
  - Một số giá trị trung gian chỉ có trong biến cục bộ của hàm, không trả ra ngoài. Khi đó gọi hàm con công khai theo đúng thứ tự của hàm cha và kiểm kết quả cuối vẫn trùng. Nếu không làm được mà không sửa code, ghi giá trị đó là "không lấy được".
  - Script đặt trong `final-test-v1/` (đường dẫn được phép sau freeze) và phải qua `ruff` của CI.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Script phát lại có đo, test, README | Code | `aiops-platform/training/evaluations/final-test-v1/error-analysis/` |
| Giá trị trung gian của run C6 case study (đối chiếu) | Data | `aiops-platform/training/evaluations/final-test-v1/error-analysis/out/` |

## Definition of Done

- [ ] Script dừng khi thứ hạng hoặc điểm phát lại khác prediction đã freeze (test trên dữ liệu dựng tay chứng minh).
- [ ] Phát lại run C6 case study trùng prediction ở `rq4-full`, `rq4-trace-keep10`, `rq4-drop-t` cho engine và `base-manual-auto`; giá trị trung gian được đối chiếu với mục 3.3 của case study, mọi chỗ khác nhau được ghi lại.
- [ ] Không file nào ngoài `final-test-v1/` thay đổi; `freeze.mjs check --allow-test-runs` không lỗi; `ruff check .` và `ruff format --check .` đạt.
- [ ] README ghi lệnh, giới hạn (giá trị không lấy được) và cách kiểm trùng.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: Chưa tạo.
- Kết quả review: Chưa review.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 07/12/2026 — lập card.
- Ghi chú/tồn đọng: Chưa có.
