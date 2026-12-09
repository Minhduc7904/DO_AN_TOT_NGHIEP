# Task tuần: Gate M6 và phát hành v1.0

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-09_run-gate-m6-and-release-v1` |
| Tuần | `week-23_2027-01-03_to_2027-01-09` |
| Trạng thái | Đã giao |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 09/01/2027 |
| Nhánh thực hiện | `docs/week-23/task-09-run-gate-m6-and-release-v1` |

## Yêu cầu và phạm vi

### Cần thực hiện

Plan v0.4 tuần 23: bàn giao **Planned Final Release v1.0** (source, Compose và config, manifest dataset và thực nghiệm, runbook, báo cáo, slide, kịch bản và video demo, gói kết quả) và **Gate M6** ("một thành viên thực hiện fresh setup và demo theo tài liệu; thành viên còn lại đóng vai hội đồng kiểm tra claim, số liệu và reproducibility").

- **Checklist Gate M6** (viết trước buổi):
  - dựng mới: các bước runbook mức 2 trên clone sạch tại `main` lúc buổi Gate (ghi commit), ai làm, máy nào; commit phát hành sau đó chỉ thêm thay đổi trong `docs/` so với commit này;
  - demo: theo kịch bản, bấm giờ;
  - claim: danh sách claim chính của báo cáo và slide, mỗi claim trỏ bằng chứng (findings, gói);
  - số liệu: `thesis_sources.py check`, script kiểm số trên slide, `freeze_results.py check --hashes-only`;
  - tái lập: lệnh kiểm mốc ở [mốc phát hành](../../../architecture/system-release-baseline-v1.md) mục 8, runbook mức 1.
- **Buổi Gate M6:** Bách dựng mới và demo theo tài liệu. Theo [plan v0.4](../../plan-v0.4-24-weeks.md) mục 0.1 (giai đoạn tự bắt kịp), Bách chạy lại từ môi trường sạch theo checklist và ghi trung thực là ngoại lệ của quy trình hai người; có thêm người kiểm hay không do Bách quyết (overview, Quyết định cần chốt). Ghi biên bản: từng mục đạt hay không, lỗi gặp, thời gian.
- **Cập nhật báo cáo theo biên bản:** chương 4 (sai lệch Gate M6) và phụ lục E (tái lập, demo) nhắc kết quả Gate M6 và buổi tập; sửa trong PR của task này, chạy lại `thesis_sources.py check`, biên dịch lại và ghi sha256, số trang, commit nguồn mới của bản biên dịch (thay số task-06 đã ghi; dùng Overleaf thì Bách biên dịch).
- **Gate R điều kiện 5** (Bách tự dựng stack từ máy sạch theo README và giải thích W1–W7, mở từ tuần 13): nếu Bách làm cùng buổi, ghi bằng chứng và đóng điều kiện ở overview tuần 13. Không thì giữ mở, ghi rõ.
- **Ghi chú phát hành v1.0:** liệt kê từng thành phần bàn giao của plan kèm vị trí, commit, cách kiểm; thay đổi từ mốc `599f9a0` tới commit phát hành (chỉ trong năm đường dẫn được phép của pha B, [mốc phát hành](../../../architecture/system-release-baseline-v1.md) mục 2 và lệnh 3 mục 8, nếu không có thay đổi được duyệt); giới hạn đã biết.
- **Commit phát hành:** merge commit của PR task này (gồm ghi chú phát hành). Buổi Gate M6 dựng ở `main` trước đó. Code và config ngoài năm đường dẫn pha B trùng `599f9a0` (lệnh 1, lệnh 3 mục 8 của mốc phát hành); `final-test-v1/` có thêm script sau freeze (mốc phát hành mục 2). Ghi cả hai commit.
- **Lệnh kiểm mốc:** lệnh 7 và 9 là đo lại; số đo khác bản đã ghi thì ra `system-release-baseline-v2` (luật 5 mục 10), không sửa tại chỗ. Lệnh 8 cần run thô chỉ có trên máy của Bách. Nếu có thay đổi sau mốc thì ghi vào changelog phát hành của mốc (mục 10).
- **Tag:** chuẩn bị lệnh tag `v1.0` (commit phát hành) và `final-results-v1` (commit đích theo [README của gói](../../../../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md): merge commit của PR gói). Chỉ tạo và push khi Bách đồng ý rõ; chưa đồng ý thì ghi đang chờ.

### Không thực hiện

- Không sửa code hay Compose để buổi dựng chạy được; lỗi chặn thì ghi và báo Bách (luật sau mốc, mục 10 của mốc phát hành).
- Không tạo tag khi chưa có đồng ý rõ của Bách.
- Lần dựng của agent không thay cho buổi của Bách.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-06 (báo cáo hoàn chỉnh), task-07 (slide, Q&A), task-08 (kịch bản sau buổi tập, video); [runbook](../../../guides/reproducibility-runbook-v1.md); [kịch bản demo](../../../guides/demo-script-v1.md); mốc phát hành.
- Người hoặc phần việc cần phối hợp: Bách dựng và demo; người đóng vai hội đồng; Bách đồng ý tag.
- Rủi ro/giả định:
  - Buổi dựng mới và run khoảng 80 phút, việc nặng: kiểm `free -h`, một việc nặng mỗi lúc.
  - "Máy sạch": cùng máy với campaign thì ghi là giới hạn (như tuần 22); máy khác thì ghi cấu hình.
  - Không có buổi của Bách trong tuần, hoặc task-06, task-07 xong sát hạn: Gate M6 chưa đạt, chuyển tuần 24 (buffer), ghi rõ.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Checklist và biên bản Gate M6 | Docs | `docs/processed/guides/gate-m6-checklist-v1.md` (biên bản là mục cuối) |
| Ghi chú phát hành v1.0 | Docs | `docs/processed/architecture/release-notes-v1.0.md` |
| Tag `v1.0`, `final-results-v1` | Khác | GitHub, chỉ khi Bách đồng ý |
| Overview tuần 13 (Gate R điều kiện 5) | Docs | Chỉ khi Bách làm điều kiện 5 |

## Definition of Done

- [ ] Checklist Gate M6 viết trước buổi, mỗi claim trỏ bằng chứng.
- [ ] Biên bản Gate M6: Bách dựng và demo theo tài liệu, từng mục đạt hoặc không, lỗi gặp; kết luận đạt hoặc chưa đạt kèm việc còn thiếu.
- [ ] Báo cáo đã cập nhật theo biên bản (chương 4, phụ lục E); `thesis_sources.py check` không lỗi; bản biên dịch mới có sha256, số trang, commit nguồn.
- [ ] Ghi chú phát hành liệt kê đủ thành phần bàn giao của plan v0.4 tuần 23, mỗi thành phần có vị trí và cách kiểm.
- [ ] Tag đã tạo theo đồng ý của Bách (nêu lời đồng ý, commit), hoặc ghi rõ đang chờ.
- [ ] Gate R điều kiện 5 đã đóng có bằng chứng, hoặc ghi rõ vẫn mở.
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
