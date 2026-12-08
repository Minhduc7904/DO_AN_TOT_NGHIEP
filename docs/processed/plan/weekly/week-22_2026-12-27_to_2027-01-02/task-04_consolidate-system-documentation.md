# Task tuần: Hợp nhất tài liệu hệ thống

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-04_consolidate-system-documentation` |
| Tuần | `week-22_2026-12-27_to_2027-01-02` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Trung bình |
| Hạn dự kiến | 01/01/2027 |
| Nhánh thực hiện | `docs/week-22/task-04-consolidate-system-documentation` |

## Yêu cầu và phạm vi

### Cần thực hiện

Plan v0.4 tuần 22 (A) ghi "tài liệu kiến trúc, observability, workload, experiment". Tài liệu thiết kế hiện có nhiều phiên bản song song trong `docs/processed/architecture/`, ví dụ:
- `backend-microservice-testbed-blueprint-v2`;
- `service-catalogue-and-topology-v1/v2`;
- `telemetry-and-ground-truth-schema-v0/v1`;
- `analysis-anomaly-rca-blueprint` và `-v1`;
- `data-ownership-and-fault-matrix-v1/v2`, `dataset-v0/v1`;
- `evaluation-protocol-v0/v1`.

Thêm vào đó là các tài liệu một phiên bản nhưng lớn, như `workload-design-v1`.

Người đọc (và chương thiết kế của báo cáo) cần một điểm vào. Task này viết một tài liệu hệ thống hợp nhất, mô tả **hệ thống như đã chạy final test**, có các phần sau.

- **Tổng quan và luồng dữ liệu:** testbed LMS, telemetry, feature, anomaly và incident, RCA, evaluation. Có sơ đồ (Mermaid).
- **Kiến trúc testbed:** 11 runtime, 6 logical DB, RabbitMQ, MinIO, các cạnh gọi và xác thực, ADR liên quan.
- **Observability:** OpenTelemetry Collector, Prometheus, Tempo, Loki, Grafana; tín hiệu nào đi đâu, sampling, phiên bản lấy từ mốc của task-01.
- **Workload:** mức 2+ (phát lại phiên Moodle), mô hình giảng viên, admin và job lịch, profile `normal-mixed` và `healthy-spike`, kiểm chứng độ thực.
- **Fault và ground truth:** FA–FH, case C2, C3, C4, C6, toxiproxy, ghi ground truth.
- **Pipeline phân tích:**
  - feature;
  - detector (ngưỡng tĩnh, robust z, Isolation Forest, fused);
  - incident;
  - RCA engine: điểm E, P, T, evidence;
  - baseline (`base-manual-auto`, SimpleRCA, BARO, ...).
- **Pipeline thực nghiệm:** runner, dataset, ledger, freeze, phân tích đã đăng ký, gói kết quả.
- **Bảng phiên bản canonical:** mỗi chủ đề ghi tài liệu thiết kế canonical (phiên bản nào), phiên bản nào chỉ là lịch sử, và chỗ thiết kế khác code đã chạy.
- **Đối chiếu với code tại mốc phát hành** (commit của task-01):
  - mỗi khẳng định về hành vi (tên service, cạnh, tham số chính, cửa sổ, ngưỡng) dẫn tới file code hoặc config;
  - chỗ tài liệu thiết kế cũ khác code thì ghi theo code và nêu khác biệt;
  - không viết lại toàn bộ chi tiết của tài liệu nguồn, chỉ tóm tắt và dẫn link.

Tài liệu này là nguồn chính cho chương phân tích thiết kế hệ thống của báo cáo (task-05 trỏ tới nó).

### Không thực hiện

- Không sửa tài liệu thiết kế cũ, tài liệu đã đóng băng (protocol, bản đăng ký, các báo cáo validation) hay tài liệu thuộc gói kết quả.
- Không viết chương báo cáo LaTeX.
- Không sửa code hay config cho khớp tài liệu.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-01 (commit mốc, phiên bản thành phần); tài liệu trong `docs/processed/architecture/`, ADR trong `docs/processed/adr/`; README của `docker-compose/`, `observability/`, `load/`, `faults/`, `training/`, `experiments/`.
- Người hoặc phần việc cần phối hợp: không.
- Rủi ro/giả định:
  - Khối lượng đọc lớn (nhiều tài liệu trên 100 KB). Dùng codegraph cho code; với tài liệu chỉ đọc mục cần.
  - Khẳng định không dẫn được tới code hay config thì ghi là "theo tài liệu thiết kế, chưa đối chiếu code".

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Tài liệu hệ thống hợp nhất | Docs | `docs/processed/architecture/system-overview-v1.md` |

## Definition of Done

- [x] Tài liệu có đủ các phần đã nêu, có sơ đồ luồng dữ liệu và sơ đồ kiến trúc testbed.
- [x] Bảng phiên bản canonical phủ mọi tài liệu thiết kế có nhiều phiên bản trong `docs/processed/architecture/`.
- [x] Mỗi khẳng định về hành vi có link tới code, config hoặc tài liệu nguồn; chỗ thiết kế khác code được liệt kê.
- [x] Review độc lập đối chiếu mẫu ít nhất 10 khẳng định với code tại commit mốc, không có khẳng định sai.
- [x] `freeze_results.py check --hashes-only` không lỗi; `freeze.mjs check --allow-test-runs` không lỗi (hoặc cách kiểm thay thế ở overview tuần 22, mục rủi ro, nếu Bách đã duyệt sửa code).

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#163](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/163).
- Kết quả review: review độc lập bằng agent (opus, high), đối chiếu 51 khẳng định. Vòng 1: 1 must-fix (khẳng định sai về `REVOKE`), 6 should-fix, 11 nit. Vòng 2: 1 must-fix (câu JWKS mới viết sai), 1 should-fix, 6 nit. Đã sửa hết, trừ nit vẽ thêm cạnh Mailpit (chú thích đã nói chỉ vẽ cạnh tài nguyên có toxiproxy). Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). CI GitHub đạt trước khi merge. PR #163 được merge ngày 08/12/2026 theo chỉ thị của Bách ("tôi là Bách, merge #163") bằng merge commit `8989c81`; card chuyển `Hoàn thành` ở nhánh task-05 (ghi nhận hậu kiểm).

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 08/12/2026 — đã merge PR #163 (merge commit `8989c81f4d5aa84138a57e1e4c57b090991f36b9`); trên `main` `8989c81`: `freeze_results.py check --hashes-only` và `freeze.mjs check --allow-test-runs` `errors: []`. Trước đó cùng ngày — viết [`system-overview-v1.md`](../../../architecture/system-overview-v1.md):
  - 9 mục: luồng dữ liệu (Mermaid), testbed (11 runtime, hạ tầng, cạnh gọi và xác thực, sơ đồ Mermaid, ADR), observability, workload, fault và ground truth, pipeline phân tích, pipeline thực nghiệm, bảng phiên bản canonical, chỗ tài liệu khác code;
  - 273 link tới code, config, tài liệu; mọi link tồn tại và mọi anchor dòng nằm trong file (kiểm bằng script); dòng code sau mỗi anchor đã đọc lại;
  - bảng canonical phủ 13 chủ đề có nhiều phiên bản hoặc bản thay thế, ghi rõ bản cũ nào chưa có dòng "đã thay thế";
  - 18 chỗ tài liệu khác code, mỗi chỗ dẫn tới dòng code.
- Cách làm: ba agent chỉ đọc khảo sát song song (testbed và observability; workload, fault, ground truth; pipeline phân tích và thực nghiệm), mỗi khẳng định kèm `file:dòng`; các lệch quan trọng kiểm lại tại chỗ trước khi ghi.
- Khác card:
  - lệch Tempo 512 MiB ở `docker-compose/README.md` (task-02 định để task-04 sửa) không sửa được: README ngoài `docs/` nằm ngoài đường dẫn được phép sau freeze; ghi ở mục 9 của tài liệu;
  - codegraph chưa index worktree tuần 22, nên khảo sát code bằng đọc file trực tiếp.
- Review độc lập (agent opus, high):
  - vòng 1 đối chiếu 51 khẳng định với code: 1 sai (`REVOKE` trên cả 6 DB; thực tế `identity_db` không có); thiếu chính xác: `analyze` chạy 4 detector, định nghĩa T, luật thang đo; không có nguồn: số run k6 thoát 99 (nay dẫn runbook và dòng code chấp nhận mã 99). Đã sửa, thêm lệch `REVOKE` vào mục 9 (dòng 18);
  - vòng 2 kiểm lại mọi câu viết lại: 1 câu mới sai (ghi mọi runtime trừ `identity`, `media-worker` tải JWKS; thực tế chỉ `gateway` và 5 service API, worker chỉ lấy service token). Đã sửa theo code (`gateway/src/app.module.ts:75`, `service-auth.ts:22`, kiểm bằng grep các runtime dùng `createHttpServiceAuth`/`HttpJwksKeyProvider`). Các câu còn lại đúng.
- Kiểm freeze trên nhánh (sau khi sửa theo review): `freeze_results.py check --hashes-only` 1.321 file, `errors: []`; `freeze.mjs check --allow-test-runs` `errors: []`, `test_runs: 23`.
- Ghi chú/tồn đọng: sơ đồ Mermaid chưa xem bằng renderer (máy không có `mmdc`); xem preview trên GitHub ở PR.
