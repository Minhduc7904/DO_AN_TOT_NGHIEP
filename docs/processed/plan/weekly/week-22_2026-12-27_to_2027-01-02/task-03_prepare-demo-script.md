# Task tuần: Kịch bản demo

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-03_prepare-demo-script` |
| Tuần | `week-22_2026-12-27_to_2027-01-02` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 31/12/2026 |
| Nhánh thực hiện | `docs/week-22/task-03-prepare-demo-script` |

## Yêu cầu và phạm vi

### Cần thực hiện

Plan v0.4 tuần 22 (A) ghi "demo script" và "recording demo dự phòng". Demo Gate M4 (tuần 18) đã chạy 4 case bằng `run-demo.sh` nhưng là chạy hàng loạt, không phải kịch bản trình bày trước hội đồng. Spec của demo đó không chạy lại nguyên trạng được (`run_id` cố định đã có trong ledger); kịch bản dùng đúng cách chạy run pilot của runbook task-02 (chép spec ra ngoài repo, bỏ `run_id`, `split: pilot`, gọi trực tiếp ba bước). Task này viết kịch bản trình bày.

- **Mục tiêu và thời lượng:** demo trực tiếp khoảng 10–15 phút, cho thấy đủ chuỗi giá trị của đồ án:
  1. testbed chạy dưới tải bán thực;
  2. tiêm lỗi theo case;
  3. phát hiện incident;
  4. RCA xếp hạng service kèm evidence;
  5. đối chiếu ground truth;
  6. nối với một kết quả của final test.
- **Chọn case:** chọn một case chính và một case dự phòng trong C2, C3, C4, C6, kèm lý do: lỗi lan qua nhiều service, evidence dễ đọc, thời gian chạy. C6 có case study riêng. Ghi thời gian từ tiêm lỗi tới incident theo số đo đã có trong gói kết quả.
- **Kịch bản từng bước:** mỗi bước có thời điểm, lệnh hoặc màn hình (terminal, Grafana dashboard, file kết quả), câu nói ngắn, điều hội đồng cần thấy, và số liệu được nhắc kèm nguồn trong gói `final-results-v1`.
- **Rút ngắn thời gian chờ:** dòng thời gian của run dài 48 phút (warm-up, fault, recovery); cả vòng ở demo M4 mất 75–83 phút mỗi run, gồm reset, build, export và phân tích. Thiết kế cách trình bày gọn mà không sửa code:
  - chạy run trước buổi demo và trình bày trên kết quả;
  - hoặc chạy trực tiếp và chỉ trình bày các đoạn chính;
  - ghi rõ phần nào chạy trực tiếp, phần nào chuẩn bị trước.
- **Chuẩn bị trước buổi demo:** checklist máy (RAM, cổng, image đã build, file ngoài Git), lệnh dựng sẵn, cách reset giữa hai lần chạy.
- **Phương án dự phòng:** stack không lên, run lỗi hoặc không ra incident, mất mạng. Dùng kết quả run đã chuẩn bị, rồi video dự phòng.
- **Chạy thử trọn vẹn** theo kịch bản trên clone sạch của task-02 (hoặc cùng điều kiện), ghi thời gian thực của từng bước, sửa kịch bản theo lần thử.
- **Video dự phòng:** Bách quay màn hình theo kịch bản. Card ghi link hoặc nơi lưu video (ngoài Git nếu lớn). Nếu Bách chọn quay ở tuần 23 cùng tập dượt thì ghi rõ.

### Không thực hiện

- Không sửa code, spec demo hay script có sẵn. Cần thêm bước thì viết trong kịch bản bằng lệnh có sẵn; lỗi chặn thì báo Bách (overview, mục rủi ro).
- Không làm slide (tuần 23).
- Không commit output run demo hay video vào Git.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-02 (đường dựng stack đã thử); [`specs/m4-demo/`](../../../../../aiops-platform/experiments/specs/m4-demo/); [case study C6](../../../architecture/final-test-case-study-c6-v1.md); gói `final-results-v1`.
- Người hoặc phần việc cần phối hợp: Bách quay video.
- Rủi ro/giả định:
  - Run demo nặng như mức 2 của task-02: kiểm `free -h`, một run mỗi lúc.
  - Spec chạy thử đặt ngoài repo, `split: pilot`, `run_id` không bắt đầu bằng `test-` (overview tuần 22, mục rủi ro).
  - Grafana và dashboard đúng như tài liệu observability; nếu thiếu panel cần cho demo thì dùng truy vấn Explore, không thêm dashboard (đổi code sau freeze).

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Kịch bản demo | Docs | `docs/processed/guides/demo-script-v1.md` |
| Nhật ký chạy thử | Docs | Mục cuối của kịch bản (ngày, commit, thời gian thực từng bước) |
| Video dự phòng | Khác | Bách quay; ghi nơi lưu trong card |

## Definition of Done

- [x] Kịch bản có case chính và case dự phòng kèm lý do, từng bước có thời điểm, lệnh hoặc màn hình, điều hội đồng cần thấy; mọi số liệu nhắc tới có nguồn trong gói `final-results-v1`.
- [x] Có checklist chuẩn bị trước buổi demo và phương án dự phòng cho từng sự cố đã nêu.
- [ ] Đã chạy thử trọn vẹn theo kịch bản; tổng thời lượng trình bày trong khoảng mục tiêu; nhật ký ghi thời gian thực.
- [x] Video dự phòng đã quay (ghi nơi lưu), hoặc ghi rõ Bách dời sang tuần 23.
- [x] `freeze_results.py check --hashes-only` không lỗi; `freeze.mjs check --allow-test-runs` không lỗi (hoặc cách kiểm thay thế ở overview tuần 22, mục rủi ro, nếu Bách đã duyệt sửa code); không có output nào được commit.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#162](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/162).
- Kết quả review: review độc lập bằng agent (opus, high). Vòng 1: 2 must-fix (B3 chạy ở tab thứ hai không có biến `R`; hướng dẫn hai run dễ làm viết lại `run.sh` về spec C2), 8 should-fix, 12 nit. Vòng 2: 0 must-fix, 1 should-fix mới (lệnh lấy run C6 dự phòng có thể chọn nhầm run vừa lỗi), 8 nit (một nit vòng 1 về retention mới sửa một phần). Đã sửa hết; vòng lặp hai run bỏ `${c^^}` nên chạy được cả trong zsh. Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). CI GitHub đạt trước khi merge. PR #162 được merge ngày 08/12/2026 theo chỉ thị của Bách ("tôi là Bách, merge #162") bằng merge commit `1f158d4`; card chuyển `Hoàn thành` ở nhánh task-04 (ghi nhận hậu kiểm). DoD 3 (thời lượng có lời nói) chuyển sang buổi tập dượt tuần 23 cùng video, theo quyết định của Bách ngày 08/12/2026.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 08/12/2026 — đã merge PR #162 (merge commit `1f158d495efd00ba213544ade3fcf9fee7f72cc6`); trên `main` `1f158d4`: `freeze_results.py check --hashes-only` và `freeze.mjs check --allow-test-runs` `errors: []`. Trước đó cùng ngày — viết [`demo-script-v1.md`](../../../guides/demo-script-v1.md):
  - case chính C6, dự phòng C2, kèm lý do và giới hạn (ở C6 mốc xếp hạng hằng và bốn baseline điểm bất thường cũng đúng 4/4, nên C6 chỉ cho thấy chuỗi evidence);
  - demo 13 phút: run chạy trước (C2 rồi C6, giữ stack cho Grafana), phần trực tiếp gồm stack, Grafana, pipeline một lệnh trên telemetry đã export (65 s), evidence, ground truth, nối với final test;
  - mọi số của final test có nguồn trong gói `final-results-v1`.
- Chạy thử trên clone sạch của runbook ở `ab70fca`: run `pilot-c6-normal-mixed-s41-20261208t071948z` bằng `run.sh` của runbook (lần đầu bản công bố chạy trọn), `completed`, `verify` `pass`, `analyze` thoát 0; engine hạng 1 `identity` đúng ground truth, độ trễ phát hiện 73,7 s. Tổng duyệt lệnh của mục 3.3 và 4.1 theo thứ tự: một lệnh lỗi (B4, sai cấu trúc file), đã sửa và chạy lại đạt; sau review chạy lại bản đã sửa, kể cả phương án dự phòng `AID`. Quy trình hai run của mục 3.2 chưa thử (chỉ thử vòng lặp sửa `SPEC` trên bản sao `run.sh`). Grafana kiểm bằng API, chưa xem bằng mắt.
- Kiểm freeze trên nhánh (08/12/2026, ở `275e0bc` và lại ở commit sửa vòng 2): `freeze_results.py check --hashes-only` 1.321 file, `errors: []`; `freeze.mjs check --allow-test-runs` `errors: []`, `test_runs: 23`. Không có output run nào trong diff.
- Khác card:
  - DoD 3 chưa tick: lệnh của kịch bản đã chạy trọn và đo được (khoảng 70 s máy), nhưng tổng thời lượng có lời nói và thao tác Grafana chưa tập có đồng hồ (để Bách tập khi quay video hoặc tuần 23);
  - `scripts/demo_analyze.sh --export` đọc sai đường dẫn `k6-summary.json` (runner ghi ở `workload/`). Không sửa code; kịch bản ghi không dùng cờ này.
- Ghi chú/tồn đọng:
  - **Video dự phòng dời sang tuần 23** theo quyết định của Bách ngày 08/12/2026 ("đồng ý, dời sang tuần 23 và dọn stack đi"): quay cùng buổi tập dượt có bấm giờ, trên run C6 chạy lại trước khi quay (khoảng 80 phút). DoD 3 (thời lượng có lời nói) cũng làm ở buổi đó.
  - Stack `aiops-lms` của clone thử đã dọn (`down --volumes`) cùng ngày theo quyết định trên; không còn container hay volume `aiops-lms_*`. Run thô và telemetry đã export của hai run pilot vẫn nằm trong clone thử (ngoài Git).
