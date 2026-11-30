# Task tuần: Khai báo tập ứng viên RCA trước validation (`rca-candidates.v1`)

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-07_declare-rca-candidates-v1` |
| Tuần | `week-17_2026-11-22_to_2026-11-28` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 02/12/2026 (mốc bù tiến độ) |
| Nhánh thực hiện | `docs/week-17/task-07-declare-rca-candidates-v1` |

## Yêu cầu và phạm vi

### Cần thực hiện

[Evaluation-protocol-v1](../../../architecture/evaluation-protocol-v1.md) mục 6.1.2 ("Còn lại cho validation") yêu cầu không gian ứng viên của từng giá trị RCA phải được commit trong versioned config **trước** lần chạy validation đầu tiên dùng nó. Task này làm cho phần RCA việc mà task-05 tuần 16 đã làm cho phần phát hiện. File `rca-candidates.v1` và protocol cập nhật gồm:

- **Đầu vào chung của mọi baseline:**
  - Detector và incident nuôi RCA (một trong bốn detector đã freeze ở `detector-e1.v1`; đề xuất fused, có lý do).
  - Cửa sổ phân tích lấy từ incident (`estimated_start_time`/`detected_at`).
  - Artifact đã lọc nhiễu.
  - Candidate set `service-candidates.v1`.
- **Luật cố định:** bảng quy về chủ sở hữu (task-01), tie-break (mục 18.1), policy điểm thiếu (mục 18.2), seed của random ranking. Danh sách từ khóa lỗi và luật P95 của SimpleRCA được khai báo cố định có lý do: mục 9.2 coi chúng là tham số chọn được, còn mục 15.2.1 cố định chúng.
- **Không gian chọn của từng baseline:**
  - SimpleRCA: `k_sigma` ∈ {2, 3}, `m` ∈ {2, 3}, đoạn tham chiếu ∈ {5, 10} phút (mục 15.2.1).
  - BARO: độ dài dữ liệu trước/sau ∈ {5, 10} phút.
  - `base-manual-auto`: ngưỡng "chậm", số trace tối đa, quy ước đếm artifact (mục 15.2, 15.4).
  - Graph-aware simple: `max_path_length` ∈ {…} và hệ số lan truyền ∈ {…} của luật cố định ở task-03 (blueprint mục 17.5).
  - Ngưỡng tĩnh: bộ ngưỡng lấy từ `detector-e1.v1`, cố định.
- **Luật chọn và luật hòa** trên 4 fault run validation, ví dụ Top-1 nhiều nhất, rồi MRR, rồi `tie_rank` khai báo trước, kèm lý do. Ghi tổng số tổ hợp và vì sao vừa với validation nhỏ.
- **Lý do của từng ứng viên:** từ bài gốc, tài liệu hoặc số đo train/pilot; không từ validation.
- Ghi rõ incident nuôi RCA dùng `incident-e1` nào. Quyết định về tương quan incident bằng graph là của phần phát hiện, ghi ở blueprint mục 10.3 và detection-validation-report-v1, không ở tập ứng viên RCA.
- Merge vào `main` trước lần chấm RCA đầu tiên trên validation của task-08.

### Không thực hiện

- Không khai báo trọng số và ngưỡng của proposed ranker "Hướng 1" và ngưỡng `insufficient_evidence`; làm ở tuần 18 (phiên bản sau của tập ứng viên).
- Không chạy baseline nào trên validation.
- Không đổi `detector-e1.v1`, `incident-e1.v1`.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: interface và tham số thực của task-01 đến task-06; protocol mục 6.1.2, 15.2, 15.2.1, 15.4, 18.
- Người hoặc phần việc cần phối hợp: Bách xác nhận quyết định về tương quan incident; task-08 chỉ chấm từ commit có tập ứng viên này trong lịch sử.
- Rủi ro/giả định:
  - Validation chỉ có 4 fault run, nên nhiều tổ hợp sẽ hòa. Giữ không gian nhỏ và luật hòa toàn phần.
  - Đổi sau khi đã chấm validation thì ra phiên bản mới, ghi lý do và thứ tự thời gian.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| `rca-candidates-v1.json` | Config | `aiops-platform/training/configs/` |
| Protocol mục 6.1.2 và mục mới cho tập ứng viên RCA | Docs | `docs/processed/architecture/evaluation-protocol-v1.md` |

## Definition of Done

- [x] Mọi giá trị RCA "còn lại cho validation" thuộc phạm vi tuần 17 có tập ứng viên, hoặc được khai báo là luật cố định có lý do.
- [x] Detector nuôi RCA, cửa sổ phân tích và candidate set ghi rõ.
- [x] Luật chọn, luật hòa và tổng số tổ hợp ghi đủ; không trích số đo nào của validation.
- [x] PR được merge vào `main` trước lần chấm RCA đầu tiên của task-08 (đối chiếu bằng ledger và timeline PR): merge commit `6229cd6` lúc 11:18:55 UTC, lần chấm đầu tiên 11:32:04 UTC ngày 30/11/2026.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#121](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/121).
- Kết quả review: Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). Đã review bằng agent riêng (không đọc số đo validation); must-fix và should-fix đã sửa trong PR (xem mô tả PR). CI GitHub đạt trước khi merge. PR #121 được Bách (người phụ trách) merge ngày 30/11/2026 (merge commit `6229cd6`) trước khi finalization; card chuyển `Hoàn thành` bằng commit ghi nhận hậu kiểm trên nhánh task-08.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 30/11/2026 — đã merge PR #121 (`6229cd6`) trước lần chấm đầu tiên của task-08; ghi nhận hậu kiểm, chuyển Hoàn thành. Trước đó cùng ngày — khai báo `rca-candidates.v1` (`aiops-platform/training/configs/rca-candidates-v1.json`, protocol mục 6.1.4), trước mọi lần chạy baseline RCA trên validation:
  - Detector nuôi RCA: fused của `detector-e1.v1`, incident `incident-e1.v1` (protocol mục 15.2.1: cùng incident với engine). Cửa sổ phân tích từ incident; artifact `noise.v1`; candidate set `service-candidates.v1`.
  - Luật cố định có lý do: lookback 60 s chung, owner-map, tie-break, điểm thiếu, seed random, cạnh sync và graph 600 s, ngưỡng tĩnh `loose`, thủ tục và luật xếp hạng của `base-manual-auto`, `confirm_votes` 3, quy ước đếm artifact, luật P95 và từ khóa log của SimpleRCA, các hằng số của BARO. Test kiểm mọi khóa `model.parameters` của từng baseline có quyết định và khớp config.
  - Không gian chọn: Graph-aware simple 6, `base-manual-auto` 8, SimpleRCA 8, BARO 2, Max/Earliest/ngưỡng tĩnh mỗi baseline 1; tổng 27 tổ hợp. Căn cứ từ bài gốc, RCAEval, catalogue và số đo pilot (tái lập bằng `scripts/rca_candidate_evidence.py`).
  - Luật chọn: số run trúng Top-1 end-to-end, rồi tổng reciprocal rank, rồi `tie_rank` (ít tham số lệch mặc định trước; `tie_rank` 1 là mặc định). Cài ở `evaluation/rca/rca_candidates.py`.
  - Ghim sha256 mười config liên quan và sáu incident record fused của validation.
  - Test 10 ca (tổng 346 test), ruff sạch.
- Ghi chú/tồn đọng: trọng số và ngưỡng của proposed ranker, `max_path_length`/`edge_type_prior` của graph engine, ngưỡng `insufficient_evidence` của engine khai báo ở phiên bản sau (tuần 18). Tên nhánh theo card: `docs/week-17/task-07-declare-rca-candidates-v1`.
