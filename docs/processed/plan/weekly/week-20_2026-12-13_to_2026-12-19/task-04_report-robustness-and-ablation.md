# Task tuần: Báo cáo robustness (E3) và ablation (E5), trả lời RQ1–RQ4

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-04_report-robustness-and-ablation` |
| Tuần | `week-20_2026-12-13_to_2026-12-19` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 17/12/2026 |
| Nhánh thực hiện | `docs/week-20/task-04-report-robustness-and-ablation` |

## Yêu cầu và phạm vi

### Cần thực hiện

Viết báo cáo robustness và ablation (plan v0.4 tuần 20, phần B: RQ1–RQ4), theo [bản đăng ký](../../../architecture/final-test-preregistration-v1.md) mục 2.3, 2.5, 3, 6, 11:

- **E3, giả thuyết chính (đăng ký):** họ `e3-engine-vs-manual` (m = 2: `rq4-trace-keep10`, `rq4-drop-t`), engine so với `base-manual-auto`: n, b, c, p thô, p Holm, CI chênh lệch MRR, đạt hay không theo mục 1.3; mức tối thiểu 7 cặp bất đồng cùng chiều (mục 2.3) nêu cạnh kết quả. Thắng, hòa hay thua đều báo.
- **E3, phần mô tả:** delta so với `rq4-full` (Top-1, Top-3, MRR; biến thể − mốc) của engine, `base-manual-auto`, SimpleRCA, BARO trên 6 điều kiện (`compare-variants`, họ `e3-telemetry`; p là mô tả); delta phát hiện (P/R/F1/Delay) của từng điều kiện; ở 4 điều kiện còn lại (`rq4-trace-keep50`, `rq4-log-no-trace-id`, `rq4-drop-m`, `rq4-drop-l`), engine so với `base-manual-auto` (b, c, CI chênh lệch MRR; mô tả). Số artifact của `base-manual-auto` ở hai điều kiện của giả thuyết dẫn tới báo cáo task-03.
- **Phần thủ tục bỏ sót (làm trước khi viết):** `final-analysis.sh` không gọi `compare-rca` cho 4 điều kiện E3 còn lại, nên artifact chưa có CI của mục trên. Theo quyết định của overview: từ checkout freeze `599f9a0`, mỗi điều kiện một lần `compare-rca --primary rq4-<điều kiện>/rca-engine.json --others rq4-<điều kiện>/base-manual-auto.json` trên evaluation artifact đã có, output `final-test-v1/compare/e3-remaining/<điều kiện>.json`; ghi lệnh, commit code và sha256 đầu vào trong README của thư mục; chạy lại renderer của task-01. Báo cáo ghi đây là sai lệch so với thủ tục đã freeze; p, p Holm là mô tả.
- **E5 (đăng ký):** họ `e5-ablation` (m = 5: `e5-evidence-m`, `e5-evidence-mt`, `e5-no-graph`, `e5-no-temporal`, `e5-detector-robust-z`): delta Top-1, MRR (ablation − đầy đủ), b = `reference_only_top1`, c = `variant_only_top1`, p thô, p Holm, CI; kèm Top-3, `rca_coverage`, Average Rank conditional; theo case (mô tả); delta phát hiện của `e5-detector-robust-z` (mô tả). p ≥ 0,05 không được đọc là "ablation không làm giảm".
- **Trả lời RQ1–RQ4 theo ánh xạ của overview** (quyết định đã chốt): RQ1 từ `e5-evidence-m`, `e5-evidence-mt` (ablation evidence của RCA trên cùng detection artifact) và `rq4-drop-t`, `rq4-drop-l` (mất modality end-to-end), nói rõ hai loại khác nhau (mục 2.5, 11); RQ2 từ `e5-no-graph`; RQ3 từ `e5-no-temporal`; RQ4 từ E3. `e5-detector-robust-z` không thuộc RQ1–RQ4: báo trong bảng E5, dẫn sang RQ6 phần phát hiện (task-02). Mỗi câu trả lời dẫn tới bảng hoặc hình, kể cả khi câu trả lời là "không đủ bằng chứng".
- **Giới hạn và điều đã biết trước phải nêu:** giới hạn E3 (mục 2.3: fallback `message_id` không khả thi, `rq4-drop-m` làm mất `telemetry_silent:identity` ở C6, BARO chỉ đổi ở `rq4-drop-m`); output E3 trên pilot C2 đã xem trước khi đăng ký (công bố trước điểm 1); C6 P có thể bằng 0 nên `e5-no-graph` có thể không đổi ở C6, C3 đúng nhờ thành phần E (mục 2.5, công bố trước điểm 2, 9); ngày log trùng dữ liệu phát triển ([sanity check](../../../architecture/final-test-sanity-check-v1.md) mục 6: nhóm 1 trùng ngày 30, 43; 7 run `healthy-spike` trùng ngày 40); fault run không độc lập (điểm 14); giới hạn RQ1/RQ2 của bản đăng ký mục 10 (log worker `not_instrumented`; cạnh `scheduler → scheduler-worker` không cùng trace).
- **Phần khám phá** (nếu có): tách riêng, có nhãn.

### Không thực hiện

- Không thêm phép kiểm cho SimpleRCA, BARO hay các điều kiện E3 ngoài họ đã đăng ký (mục 11); không đổi họ Holm.
- Không chạy lại `degrade`, `analyze`, `compare-variants`, `compare-family`, hay `compare-rca` ngoài 4 lần gọi của phần thủ tục bỏ sót; không thêm biến thể suy giảm hay ablation.
- Không giải thích nguyên nhân từng run sai (error analysis tuần 21).

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-01 và task-03 đã merge; `final-test-v1/rca/` (7 điều kiện, 5 thư mục E5), `compare/e3-family.json`, `compare/e3-variants-*.json`, `compare/e5.json`; báo cáo task-03 (mốc `rq4-full`).
- Người hoặc phần việc cần phối hợp: task-03 (dùng chung mốc `rq4-full`, phải khớp số).
- Rủi ro/giả định: với 16 fault run, mọi họ chỉ phát hiện được khác biệt lớn (mục 3). Biến thể có quality `fail` được chấm thành miss (mục 1.3), không loại khỏi mẫu số.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Báo cáo robustness và ablation, trả lời RQ1–RQ4 | Docs | `docs/processed/architecture/final-test-robustness-ablation-report-v1.md` |

## Definition of Done

- [x] Mọi bảng trong báo cáo khớp output của task-01 (lệnh `check` thoát 0).
- [x] `compare/e3-remaining/` có output của 4 điều kiện, chạy từ checkout freeze, kèm README ghi lệnh; báo cáo ghi sai lệch so với thủ tục.
- [x] Họ `e3-engine-vs-manual` và `e5-ablation` báo đủ n, b, c, p thô, p Holm, CI; câu kết luận đúng bản đăng ký mục 6; p của `e3-telemetry` ghi là mô tả.
- [x] RQ1, RQ2, RQ3, RQ4 mỗi câu có câu trả lời dẫn tới bảng hoặc hình; RQ1 tách ablation evidence với mất modality end-to-end.
- [x] Các giới hạn và công bố trước liệt kê ở trên có trong báo cáo; phần khám phá (nếu có) có nhãn.
- [x] `freeze.mjs check --allow-test-runs` không lỗi trên nhánh.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#148](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/148).
- Kết quả review: Review độc lập bằng agent (opus), 2 vòng: vòng 1 `APPROVED`, không có must-fix (đếm lại `runs[]` của 12 điều kiện × 4 phương pháp, khớp; sha256 phần chạy bù khớp), 4 should-fix (bỏ khẳng định cơ chế ở `drop-m` và C6, RQ1 không đọc b = c = 0 thành log không đóng góp, RQ4 ghi số thay câu so sánh, README `final-test-v1` nhắc `e3-remaining`) và nit; vòng 2 `APPROVED` trên commit `938bf97`. Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). CI GitHub đạt trước khi merge. PR #148 được merge ngày 07/12/2026 theo chỉ thị của Bách (người phụ trách) bằng merge commit `b9fd70b`; card chuyển `Hoàn thành` trên nhánh task-05.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 07/12/2026 — đã merge PR #148 (merge commit `b9fd70be823cdd69e733644490d27a6f4cdd127f`). Trước đó cùng ngày — chờ review (PR #148): chạy bù `compare-rca` cho 4 điều kiện E3 trên checkout freeze (`compare/e3-remaining/`, README ghi lệnh và sha256); báo cáo [final-test-robustness-ablation-report-v1](../../../architecture/final-test-robustness-ablation-report-v1.md); `render.py check` thoát 0; `freeze.mjs check --allow-test-runs` không lỗi.
- Ghi chú/tồn đọng: phần chạy bù là sai lệch so với thủ tục đã freeze (ghi trong báo cáo mục 1.2); cơ chế ở C3 (`e5-no-graph`, `e5-evidence-m`) và hai run C6 ở `rq4-drop-m` để error analysis tuần 21.
