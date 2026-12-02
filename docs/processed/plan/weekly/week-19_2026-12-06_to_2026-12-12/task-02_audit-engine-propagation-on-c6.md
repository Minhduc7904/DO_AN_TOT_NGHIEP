# Task tuần: Soát thành phần lan truyền P của engine ở C6

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-02_audit-engine-propagation-on-c6` |
| Tuần | `week-19_2026-12-06_to_2026-12-12` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 05/12/2026 |
| Nhánh thực hiện | `fix/week-19/task-02-audit-engine-propagation-on-c6` |

## Yêu cầu và phạm vi

### Cần thực hiện

Ở run demo `demo-c6-normal-mixed-s41-20261201`, `identity` có P = 0 và `propagation_path` rỗng, trong khi ở validation C6 P = 1 ([rca-mvp-pilot-report-v1](../../../architecture/rca-mvp-pilot-report-v1.md) mục 4.2). Engine vẫn xếp đúng nhờ A, T, E, V. Freeze manifest ghim code phân tích, nên phải biết đây là lỗi cài đặt hay hành vi đúng thiết kế **trước** `frozen_at`:

- Tái hiện trên artifact của run demo (kết quả ở `evaluations/m4-demo-v1/`; export Parquet nằm ngoài Git, trong clone sạch của task-08 tuần 18 trên máy chạy): dựng graph, in cạnh tới/từ `identity` trong cửa sổ incident, giá trị từng bước của P (cạnh, `edge_type_prior`, `max_path_length`, triệu chứng hạ nguồn, `temporal_consistency`).
- So với validation C6 và với định nghĩa P ở [analysis-anomaly-rca-blueprint-v1](../../../architecture/analysis-anomaly-rca-blueprint-v1.md) mục 12.5 và code của task-01 tuần 18.
- Kết luận một trong hai:
  - **Lỗi cài đặt** (code làm khác blueprint/contract, ví dụ graph bỏ node đang im lặng): sửa, thêm test tái hiện, bump version code/config engine theo luật version, chấm lại validation với **đúng** `rca-candidates.v2` (không mở rộng không gian chọn), ghi vào ledger chấm validation; báo cáo nếu lựa chọn thay đổi.
  - **Đúng thiết kế** (ví dụ cửa sổ graph không có trace nào tới `identity` vì runtime bị pause): ghi giải thích vào báo cáo chọn engine trên validation và pilot report, không sửa code.

### Không thực hiện

- Nhánh `fix/` đặt theo trường hợp có lỗi; nếu kết luận "đúng thiết kế" thì PR chỉ có tài liệu, giữ tên nhánh.
- Không đổi công thức, trọng số, `edge_type_prior`, ngưỡng hay luật của engine để cải thiện kết quả; không thêm luật riêng cho C6.
- Không dùng kết quả demo làm căn cứ chọn config.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-01, task-05 tuần 18 (thành phần điểm, engine đã freeze `rca-engine.v1`), artifact run demo (task-08 tuần 18).
- Người hoặc phần việc cần phối hợp: kết luận của task này vào freeze manifest (task-04).
- Rủi ro/giả định: nếu sửa lỗi làm lựa chọn trên validation thay đổi, ghi là sai lệch có lý do và cập nhật `rca-engine.v1` thành phiên bản mới trước freeze.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Phân tích nguyên nhân P = 0 | Docs | `docs/processed/architecture/rca-engine-validation-report-v1.md` (mục bổ sung) và pilot report mục 4.2 |
| Sửa lỗi và test (nếu là lỗi) | Code | `aiops-platform/training/src/aiops_training/rca/engine/`, `tests/` |
| Chấm lại validation (nếu sửa) | Data | `aiops-platform/training/evaluations/rca-engine-validation-v1/` |

## Definition of Done

- [x] Có giá trị từng bước của P cho `identity` ở run demo C6 và validation C6, chỉ ra chỗ hai run khác nhau.
- [x] Kết luận lỗi cài đặt hay đúng thiết kế, dẫn chiếu blueprint mục 12.5.
- [x] Nếu là lỗi: có test tái hiện, đã sửa, đã chấm lại validation theo `rca-candidates.v2` và ghi ledger; nếu không: tài liệu ghi giải thích.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#136](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/136).
- Kết quả review: Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). Đã review bằng agent riêng: xác nhận kết luận; 1 must-fix và các should-fix/nit đã sửa (xem mô tả PR). CI GitHub đạt trước khi merge. PR #136 được Bách (người phụ trách) merge ngày 02/12/2026 (merge commit `c16a947`); card chuyển `Hoàn thành` trên nhánh task-03.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 02/12/2026 — đã merge PR #136 (`c16a947`), chuyển Hoàn thành. Trước đó cùng ngày — soát xong, kết luận **đúng thiết kế, không sửa code engine**:
  - Bằng chứng DoD: dựng lại thành phần của engine (config `rca-engine.v1`, cờ đã freeze) trên artifact của run demo C6 và validation C6. Graph hai run đều có cạnh sync và auth `gateway → identity`. Demo: cả 4 cửa sổ `gateway` vượt ngưỡng có `top_key` `edge.duration_p95@gateway|gateway-identity`, cả cửa sổ được quy về `identity` (luật P trong `configs/rca-engine-dev-v1.json`, `node_scores`; blueprint mục 12.5 không quy định điểm này), nên triệu chứng chỉ còn `identity`, mẫu số bằng 0, P = 0. Validation: thêm cửa sổ điểm 2,91 `service.log_error_rate@gateway` không quy được, `gateway` là triệu chứng, P = 1 (đúng biên dung sai sync 15 s).
  - Ghi ở [rca-engine-validation-report-v1](../../../architecture/rca-engine-validation-report-v1.md) mục 4.1 và [pilot report](../../../architecture/rca-mvp-pilot-report-v1.md) mục 4.2; test `test_c6_p_depends_on_unattributed_gateway_windows` cố định hai trường hợp.
  - Không chấm lại validation (không có thay đổi code engine); `rca-engine.v1` giữ nguyên cho freeze.
- Ghi chú/tồn đọng: P(`identity`) ở C6 phụ thuộc việc có cửa sổ gateway mà `top_key` không phải cạnh tới candidate (1/2 run C6 đã xem có; P = 1 ở validation mong manh); task-04 ghi vào phần diễn giải E5/RQ2 của bản đăng ký trước.
