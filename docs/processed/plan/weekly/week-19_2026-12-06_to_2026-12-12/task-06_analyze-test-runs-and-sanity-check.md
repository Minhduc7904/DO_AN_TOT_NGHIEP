# Task tuần: Chạy pipeline trên run test và sanity check

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-06_analyze-test-runs-and-sanity-check` |
| Tuần | `week-19_2026-12-06_to_2026-12-12` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 12/12/2026 |
| Nhánh thực hiện | `feat/week-19/task-06-analyze-test-runs-and-sanity-check` |

## Yêu cầu và phạm vi

### Cần thực hiện

Theo plan v0.4 tuần 19 phần B ("chạy pipeline trên toàn bộ run; tính metric; sanity check ground truth, data quality và leakage"):

- Chạy pipeline `aiops-training analyze` (đọc artifact runner đã export) từ merge commit freeze, với config đã freeze, trên mọi run giữ slot: quality → feature → detector (`fused` và `static`) → incident → engine và mọi baseline của `rca-e2.v1`, cộng random và xếp hạng hằng; manifest lần chạy có sha256 config khớp freeze manifest.
- Sinh evaluation artifact chính trên **artifact đầy đủ**: phát hiện (`evaluate-detection` cho cả `fused` và `static`, trên mọi run giữ slot, đầu vào E1) và RCA end-to-end cho từng phương pháp (`evaluate-rca`), bằng harness ở commit freeze. Không đọc kết quả để đổi bất cứ thứ gì.
- **Sanity check** (báo cáo ngắn):
  - ground truth: mọi fault run có `RunGroundTruth` `valid`, `verify-raw-ground-truth` đạt; run khỏe không có fault;
  - chất lượng: lý do `partial` từng run thuộc loại được nhận (bảng F mục 6.1.1); trace ở 4 slot cao điểm theo quyết định của task-03;
  - leakage: pipeline không đọc ground truth (test import, manifest lần chạy), baseline z fit trên train, không có config nào chọn sau `frozen_at`; ngày log Moodle không trùng giữa split;
  - độ thực workload của run test theo tiêu chí v2 (chỉ chấm và báo, không đổi ngưỡng).

### Không thực hiện

- Không chạy E3/E5, không viết bảng kết quả hay phân tích RQ (tuần 20).
- Không sửa engine, baseline hay config theo kết quả; bug cài đặt rõ ràng xử lý theo protocol mục 6.4 (ghi bug, bump version, chạy lại toàn bộ phần bị ảnh hưởng).

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-05 (run test); task-01 (harness), task-04 (freeze manifest).
- Người hoặc phần việc cần phối hợp: tuần 20 dùng predictions và evaluation artifact của task này.
- Rủi ro/giả định: chạy xen campaign thì chỉ giữa hai run, một lệnh nặng mỗi lúc. Thời gian đo ở task này (máy đang chạy stack) không dùng cho RQ5/E4; benchmark runtime chạy lại trên máy rảnh ở tuần 20.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Kết quả pipeline (manifest lần chạy, incident, `RcaIncidentResult`) | Data | `aiops-platform/training/evaluations/final-test-v1/pipeline/` (prediction: sha256 trong repo, file ngoài Git) |
| Evaluation artifact phát hiện và RCA trên artifact đầy đủ | Data | `aiops-platform/training/evaluations/final-test-v1/` (`e1/`, `rca/`, `compare/`) |
| Báo cáo sanity check | Docs | [`final-test-sanity-check-v1`](../../../architecture/final-test-sanity-check-v1.md) |

## Definition of Done

- [x] Mọi run giữ slot có kết quả pipeline, mọi bước thoát 0 hoặc lỗi được ghi; sha256 config khớp freeze manifest.
- [x] Có evaluation artifact phát hiện và RCA cho mọi phương pháp của E2 trên artifact đầy đủ.
- [x] Báo cáo sanity check phủ ground truth, chất lượng, leakage, độ thực; không mục nào bị bỏ ngỏ.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: #142.
- Kết quả review: Review độc lập bằng agent (opus): 1 must-fix (sự cố hai tiến trình chồng nhau ở run đầu bị kể sai, chưa chứng minh biến thể E3 đúng), 8 should-fix (kiểm lỏng trong `sanity_check.py`, lập luận "không đọc ground truth", mẫu số phiên học viên, thiếu bước tái lập, tách commit hoàn thành task-05), nit. Đã sửa hết. Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). CI GitHub đạt trước khi merge. PR #142 được Bách (người phụ trách) merge ngày 04/12/2026 bằng merge commit `156a330`; card chuyển `Hoàn thành` trên nhánh kết thúc tuần 19.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 04/12/2026 — đã merge PR #142 (merge commit `156a33011cfe058c2fdee4846ee610bcf546d90b`). Hậu kiểm sau merge: báo cáo sanity check mục 6 bổ sung giới hạn ngày log trùng dữ liệu đã xem hoặc dữ liệu phát triển (kế hoạch test nhóm 1 chung ngày 30, 43 với `moodle-normal-mixed-k4-v1`, kế hoạch đã chấm ở `r2` và là nền tải của run pilot, demo M4; spike test chung ngày 40 với `moodle-healthy-spike-k4-v1`), phát hiện khi viết explanations-v2 (README mục 35) và review. Trước đó cùng ngày — làm xong, chờ review:
  - Chạy `final-analysis.sh` trên checkout freeze `599f9a0` sau khi chép `dataset-v1.json` của `main` (PR #141): `prepare` 22 run (02:26Z–04:40Z), `rca-runs` cho 16 fault run (không slot bị loại), `evaluate --final-test`; 118/118 pipeline manifest `completed`, commit freeze, code sạch, sha256 config khớp freeze manifest.
  - **Sự cố:** ở run đầu, driver lần 1 (`setsid nohup`) vẫn chạy trong khi bị tưởng là đã dừng (lệnh chờ theo dõi nhầm PID). Lần chạy tay chạy chồng lên nó, trái quy ước một lệnh nặng mỗi lúc. Driver lần 1 thoát với lỗi ở `analyze rq4-trace-keep50` (bước input chặn ghi đè). Đã cất output của run này, chạy lại bằng một tiến trình rồi `evaluate` lại toàn bộ (xong 05:06Z). So với bản cũ: biến thể E3 trùng từng byte, kết quả chấm trùng nội dung, chỉ khác số đo thời gian (báo cáo mục 1, 2). Khi điều tra đã mở một log `analyze` có in hạng 1 của một run; không có gì được chọn theo đó.
  - Evaluation artifact: E1 4 detector × 22 run; RCA 7 điều kiện × 8 phương pháp và 5 artifact E5, mỗi artifact 16 run; `compare-*` chạy lại tại commit freeze trùng output. `freeze.mjs check` không lỗi (worktree freeze với `--require-external`, nhánh này với cả bản `freeze.mjs` của commit freeze).
  - Sanity check ([final-test-sanity-check-v1](../../../architecture/final-test-sanity-check-v1.md)): ground truth, chất lượng, leakage đạt (21/21 test chống leakage, `check-leakage` 32 run không lỗi, baseline z và IForest fit trên 4 run train, ngày Moodle của ba split rời nhau). Độ thực: v1 0/22 (như dự báo), v2 21/22 (run khỏe 6/6; `test-c2-healthy-spike-r5` trượt vì 46% phiên dừng do lỗi trong lúc fault).
- Ghi chú/tồn đọng:
  - **Phạm vi:** card ghi "không chạy E3/E5", nhưng `final-analysis.sh` đã freeze là một khối (prepare dựng biến thể E3, engine E5; evaluate chấm E1–E5), tách ra phải sửa script sau freeze. Đã chạy trọn thủ tục; task-06 không đọc, không báo kết quả E1–E5 (tuần 20 viết bảng). Output đặt ở `final-test-v1/` (đường dẫn của bản đăng ký, được phép sau freeze) thay cho `test-v1/` ghi trong card.
  - Thời gian chạy đo ở task này không dùng cho RQ5/E4; benchmark runtime chạy lại trên máy rảnh ở tuần 20.
  - Thư mục làm việc đầy đủ (1,3 GB) ở `~/DATN/final-analysis-v1/work` (ngoài Git) cho tuần 20.
