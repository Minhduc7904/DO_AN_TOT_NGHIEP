# Task tuần: Đóng băng gói kết quả final test v1

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-05_freeze-final-results` |
| Tuần | `week-21_2026-12-20_to_2026-12-26` |
| Trạng thái | Đã giao |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 26/12/2026 |
| Nhánh thực hiện | `feat/week-21/task-05-freeze-final-results` |

## Yêu cầu và phạm vi

### Cần thực hiện

Plan v0.4 tuần 21 kết thúc bằng "đóng băng kết quả", và tuần 22 (B) bắt đầu bằng "freeze figures/tables". Task này chốt một gói kết quả mà báo cáo đồ án chỉ được trích từ đó.

- **Manifest `final-results-v1`** (JSON, kèm README), ghi sha256 của:
  - evaluation artifact `final-test-v1/` (`e1/`, `rca/`, `compare/`, `pipeline/predictions-sha256.json`, `sanity/`);
  - output renderer (`report/out/` bảng, hình, `index.json`);
  - số đo runtime (`runtime/raw/`, `runtime/summary/`);
  - dữ liệu case study và error analysis (`case-study-c6/`, `error-analysis/out/`);
  - tài liệu kết quả: 5 báo cáo tuần 20, 2 báo cáo error analysis, tài liệu findings.

  Manifest ghi thêm commit `main` lúc đóng băng, commit freeze `599f9a0`, và các bản đăng ký, protocol mà kết quả dựa vào.
- **Lệnh kiểm** (script trong `final-test-v1/`, chỉ thư viện chuẩn):
  - tính lại sha256 và so manifest;
  - chạy kiểm khớp bảng của các tài liệu: `render.py check`, `summarize.py --check`, `collect.py --verify`;
  - thoát khác 0 khi lệch.
- **Luật sau đóng băng** (ghi trong README và overview):
  - số liệu trong báo cáo đồ án lấy từ gói;
  - đổi file trong gói phải ra `final-results-v2` kèm lý do và danh sách file đổi;
  - sửa câu chữ không đổi số trong tài liệu kết quả thì cập nhật sha256 trong cùng PR, ghi rõ là sửa trình bày.
- **Tag Git** `final-results-v1` trên merge commit: chỉ tạo khi Bách đồng ý trong yêu cầu hiện tại, vì tag là thay đổi ra ngoài repo. Không có đồng ý thì manifest và commit là đủ.

### Không thực hiện

- Không đổi nội dung kết quả, bảng hay số; không chạy lại thủ tục.
- Không freeze code hệ thống, clean-machine setup hay demo (việc của tuần 22, phần A).

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-04 đã merge (mọi tài liệu kết quả của tuần 21 đã có trên `main`).
- Người hoặc phần việc cần phối hợp: không.
- Rủi ro/giả định:
  - **Ranh giới gói:** quá rộng thì mỗi lần sửa câu chữ phải ra phiên bản mới; quá hẹp thì báo cáo trích file ngoài gói. Gói gồm artifact, output script và tài liệu kết quả; không gồm card, overview, explanations.
  - **File lớn ngoài Git** (prediction, output benchmark) chỉ vào gói qua sha256 đã có (`predictions-sha256.json`), không chép.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Manifest, script kiểm, README | Code / Data | `aiops-platform/training/evaluations/final-test-v1/results-freeze/` |
| Luật sau đóng băng | Docs | README trên và overview tuần 21 |

## Definition of Done

- [ ] Manifest liệt kê mọi file trong ranh giới gói với sha256, commit `main` lúc đóng băng và commit freeze.
- [ ] Lệnh kiểm thoát 0 trên nhánh và sau merge trên `main`; test cho thấy nó thoát khác 0 khi một file trong gói bị sửa hoặc thiếu.
- [ ] README ghi ranh giới gói, lệnh kiểm và luật sau đóng băng.
- [ ] `freeze.mjs check --allow-test-runs` không lỗi; `ruff check .` và `ruff format --check .` đạt.
- [ ] Tag `final-results-v1` đã tạo theo đồng ý của Bách, hoặc ghi rõ chưa tạo vì chưa có đồng ý.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: Chưa tạo.
- Kết quả review: Chưa review.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 07/12/2026 — lập card.
- Ghi chú/tồn đọng: Chưa có.
