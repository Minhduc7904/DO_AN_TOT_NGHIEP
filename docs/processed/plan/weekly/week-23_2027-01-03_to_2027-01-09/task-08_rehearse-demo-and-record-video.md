# Task tuần: Tập dượt demo và quay video dự phòng

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-08_rehearse-demo-and-record-video` |
| Tuần | `week-23_2027-01-03_to_2027-01-09` |
| Trạng thái | Đã giao |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 07/01/2027 |
| Nhánh thực hiện | `docs/week-23/task-08-rehearse-demo-and-record-video` |

## Yêu cầu và phạm vi

### Cần thực hiện

Hoàn tất phần demo còn mở từ tuần 22: DoD 3 của [task-03 tuần 22](../week-22_2026-12-27_to_2027-01-02/task-03_prepare-demo-script.md) (tập có bấm giờ) và video dự phòng (Bách dời sang tuần 23 ngày 08/12/2026).

- **Chuẩn bị (agent):**
  - chạy trên clone sạch ngoài repo tại `main` mới nhất (hoặc dùng lại `~/DATN/runbook-clean-20261208` nếu Bách chọn giữ, overview mục Quyết định cần chốt); dòng runner ghi thêm vào `ledger.jsonl` nằm trong clone, không commit;
  - chạy trọn quy trình hai run của [kịch bản demo](../../../guides/demo-script-v1.md) mục 3.2 (C2 rồi C6, giữ stack cho Grafana), lần đầu thử trọn quy trình này;
  - thử phương án dự phòng khi mất mạng ở kịch bản mục 5 (`demo_analyze.sh` gọi `uv run` không có `--offline`): ghi kết quả, và nếu cần thì ghi lệnh thay thế trong kịch bản, không sửa script;
  - ghi thời gian thực của từng bước vào nhật ký của kịch bản (mục 7).
- **Buổi tập (Bách, agent hỗ trợ):**
  - tập trọn phần trình bày theo kịch bản mục 4 với lời nói và thao tác Grafana, bấm giờ từng bước; tổng thời lượng trong khoảng mục tiêu (10–15 phút);
  - xem Grafana bằng mắt (tuần 22 mới kiểm bằng API); panel thiếu hay khó đọc thì dùng Explore, không thêm dashboard;
  - sửa kịch bản theo buổi tập.
- **Video dự phòng (Bách quay):** quay màn hình theo kịch bản trên run C6 vừa chạy, trong 24 giờ sau run (Prometheus, Loki, Tempo chỉ giữ dữ liệu 24 giờ, kịch bản mục 1). Lưu ngoài Git; card này ghi nơi lưu, thời lượng, sha256; kịch bản mục 6 (đang ghi nơi lưu ở card task-03 tuần 22) sửa để trỏ về card này.
- **Clone thử tuần 22** (`~/DATN/runbook-clean-20261208`): xử lý theo quyết định của Bách (overview, Quyết định cần chốt).

### Không thực hiện

- Không sửa code, spec, script hay dashboard (đổi code sau freeze).
- Không commit run thô, telemetry đã export hay video.
- Lần chạy này không phải Gate M6 (task-09) và không tính là bằng chứng Gate R điều kiện 5.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: kịch bản demo; [runbook](../../../guides/reproducibility-runbook-v1.md) mức 2; [mốc phát hành](../../../architecture/system-release-baseline-v1.md) (file ngoài Git).
- Người hoặc phần việc cần phối hợp: Bách tập và quay; chọn thời điểm không có việc nặng khác.
- Rủi ro/giả định:
  - Hai run khoảng 160 phút máy, việc nặng: kiểm `free -h` (`available` ≥ 4 GB), chạy bằng `systemd-run --user`, không chạy cùng biên dịch LaTeX hay đổi hình. Dừng dịch vụ không thuộc đồ án cần Bách cho phép.
  - Run là run pilot: spec chép ra ngoài repo, bỏ `run_id`, `split: pilot` (overview tuần 22, mục rủi ro).
  - Run lỗi hay không ra incident: theo phương án dự phòng của kịch bản; ghi nguyên nhân, không sửa code.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Kịch bản demo sửa theo buổi tập, nhật ký có thời gian thực | Docs | `docs/processed/guides/demo-script-v1.md` mục 7 (hoặc `demo-script-v2` nếu đổi nội dung kịch bản đáng kể) |
| Video dự phòng | Khác | Ngoài Git; card ghi nơi lưu, sha256 |
| Card task-03 tuần 22 (DoD 3) | Docs | Ghi bằng chứng của buổi tập, trỏ về task này |

## Definition of Done

- [ ] Quy trình hai run của kịch bản mục 3.2 đã chạy trọn; cả hai run `completed`, `verify` `pass`, `analyze` thoát 0 (hoặc ghi lỗi và phương án đã dùng).
- [ ] Phương án mất mạng đã thử, kết quả ghi trong kịch bản.
- [ ] Buổi tập có bấm giờ đã làm; tổng thời lượng trong khoảng mục tiêu; nhật ký ghi thời gian từng bước; Grafana đã xem bằng mắt.
- [ ] Video đã quay (nơi lưu, thời lượng, sha256), hoặc ghi rõ lý do chưa quay và kế hoạch.
- [ ] `freeze_results.py check --hashes-only` và `freeze.mjs check --allow-test-runs` không lỗi; không có output nào được commit; diff chỉ trong `docs/`.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: Chưa tạo.
- Kết quả review: Chưa review.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 09/12/2026 — lập card.
- Ghi chú/tồn đọng: không.
