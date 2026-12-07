# Task tuần: Script sinh bảng và hình từ evaluation artifact final test

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-01_build-final-test-report-renderer` |
| Tuần | `week-20_2026-12-13_to_2026-12-19` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 14/12/2026 |
| Nhánh thực hiện | `feat/week-20/task-01-build-final-test-report-renderer` |

## Yêu cầu và phạm vi

### Cần thực hiện

Plan v0.4 tuần 20 bàn giao "bảng kết quả chính, plots". Bảng chép tay từ JSON dễ sai và không kiểm lại được, nên bảng và hình của E1–E5 (task-02 đến task-04, và bảng E4 dùng lại ở task-06) sinh bằng một script. Task-05 (runtime) và task-06 (hình dòng thời gian từ prediction) có script riêng trong `final-test-v1/runtime/` và `final-test-v1/case-study-c6/`.

- **Vị trí:** `aiops-platform/training/evaluations/final-test-v1/report/` (đường dẫn được phép sau freeze). Không sửa `aiops-platform/training/src`, `pyproject.toml`, `uv.lock`.
- **Đầu vào:** chỉ JSON đã có trong `final-test-v1/` (`e1/`, `rca/<điều kiện>/`, `compare/`, `sanity/`, `campaign/`) và `dataset-v1.json`. Không đọc prediction trong thư mục làm việc ngoài Git, không chạy lệnh `aiops-training`.
- **Bảng (Markdown), mỗi bảng một file:**
  - E1: TP, FP, FN gộp; recall, precision, F1 gộp và theo case; `false_alarms_per_hour`, `fp_per_healthy_hour` (gộp, theo profile), `healthy_run_fpr`, báo động giả trong đoạn cao điểm, mỗi số kèm CI 95% có sẵn trong artifact; độ trễ phát hiện count, mean, median và giá trị từng run, theo case và nhóm `align_peak`; `excluded_by_reason`; 4 detector cạnh nhau;
  - E2: họ `e2-main` (n, b, c, p thô, p Holm, CI chênh lệch MRR, đạt/không đạt theo bản đăng ký mục 1.3), phần mô tả, Top-1/Top-3/MRR của mọi phương pháp kèm CI, mốc random và xếp hạng hằng (thực và giải tích), `rca_coverage`, `insufficient_evidence_runs`, theo case; Top-1/Top-3/MRR và Average Rank dạng conditional kèm mẫu số conditional (`summary.conditional`, protocol mục 20.3); hạng thô từng run (`predicted_rank`); owner-level Top-K là diagnostic phụ;
  - E3: họ `e3-engine-vs-manual` như E2; delta so với `rq4-full` của 4 phương pháp trên 6 điều kiện; delta phát hiện của từng điều kiện; engine so với `base-manual-auto` ở 4 điều kiện còn lại (b, c, CI chênh lệch MRR) từ `compare/e3-remaining/` khi file có (task-04 sinh, cùng schema output `compare-rca`; xem overview, quyết định "Phần đăng ký mà thủ tục đã freeze bỏ sót"), không có thì bảng ghi "chưa có";
  - độ thực workload của 22 run test: v1 (từng phép đo so ngưỡng) và v2 (điểm, `tau`, đạt/trượt) từ `sanity/realism/`, theo profile;
  - E4: số artifact của `base-manual-auto` (`N_total`, artifact kết luận đúng) và `evidence_top1` của engine theo case (trung vị, min, max; run đúng/sai báo riêng; run không có chi phí đếm riêng). Không đưa `T_engine_seconds`, `T_base_seconds` của artifact vào bảng (đo lúc máy bận, README `final-test-v1`); thời gian lấy từ task-05;
  - E5: họ `e5-ablation` (5 biến thể) như E2, kèm delta Top-3, `rca_coverage`, Average Rank conditional; delta phát hiện của `e5-detector-robust-z`;
  - ma trận theo run: phương pháp nào đúng Top-1 ở run nào (case × lần lặp 2–5), cho độ ổn định giữa lần lặp (mô tả theo plan v0.4 tuần 20, RQ6; không thuộc giả thuyết đăng ký, không kiểm định);
  - mẫu số: `n_runs`, `n_pairs`, run bị loại và lý do, `replaced_runs` (run bị thay theo protocol mục 8.6), `K`, `R`, version config (protocol mục 20.6).
- **Không tính thống kê mới:** chỉ đọc và đổi dạng số đã có. Được đếm, sắp xếp, lấy trung vị/min/max và hiệu số mà bản đăng ký hoặc plan v0.4 tuần 20 gọi tên (trung vị của E4, số run đúng theo lần lặp, delta phát hiện giữa hai `detection.json`); không lấy mẫu lại, không kiểm định. Mỗi bảng ghi đường dẫn JSON nguồn của từng cột.
- **Câu chữ theo bản đăng ký mục 6:** cột kết luận chỉ có ở ba họ đăng ký (`e2-main`, `e3-engine-vs-manual`, `e5-ablation`) và chỉ nhận "đạt", "không đủ bằng chứng để kết luận khác biệt", "đạt ý nghĩa nhưng ngược hướng kỳ vọng". E1, E4, phần mô tả của E2, `e3-telemetry`, 4 điều kiện E3 còn lại và độ ổn định không có cột kết luận.
- **Hình (SVG hoặc PNG):** Top-1/MRR kèm CI theo phương pháp (E2); delta Top-1/MRR theo điều kiện (E3) và theo biến thể (E5); báo động giả/giờ kèm CI và độ trễ theo case (E1). Không thêm dependency vào project: script vẽ khai báo dependency riêng (PEP 723, `uv run --script`) hoặc ghi SVG trực tiếp.
- **Chế độ kiểm:** lệnh `check` so các khối bảng trong tài liệu báo cáo (giữa marker có tên bảng) với output hiện tại; lệch thì thoát khác 0. Task-02 đến task-06 dùng lệnh này trong DoD.
- **Thứ tự để tránh chọn trình bày theo kết quả:** viết và test toàn bộ trên artifact dựng tay (cùng schema, số giả) trước; chỉ khi test đạt mới chạy trên artifact thật. Bố cục bảng không đổi sau khi đã xem số; nếu phải đổi vì lỗi, ghi lý do trong PR.
- **Test:** đọc đúng trường (mỗi loại artifact một fixture), xử lý run bị loại, phương pháp không có kết quả, CI null; câu chữ kết luận đúng cho bốn trường hợp (đạt, không đạt, ngược chiều, b = c = 0); `check` bắt được bảng bị sửa một ô; không có import từ `aiops_training.rca` hay `aiops_training.pipeline`.

### Không thực hiện

- Không đọc kết quả để viết nhận định; task này chỉ sinh bảng, hình. Viết báo cáo là task-02 đến task-06.
- Không chạy lại `evaluate-*`, `compare-*`, không sửa artifact trong `final-test-v1/`.
- Không vẽ hình ngoài danh sách trên chỉ vì thấy số đáng chú ý; hình thêm thuộc phần khám phá của task báo cáo tương ứng.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-06 tuần 19 (artifact `final-test-v1/`); [bản đăng ký trước](../../../architecture/final-test-preregistration-v1.md) mục 1.3, 2, 6; protocol mục 20.6.
- Người hoặc phần việc cần phối hợp: task-02 đến task-06 dùng output và lệnh `check`.
- Rủi ro/giả định: schema artifact lấy từ code tại commit freeze: `evaluation/detection/harness.py`, `evaluation/rca/harness.py` (evaluate, `compare-rca`), `evaluation/rca/variants.py` (`compare_variants`, `compare_family`), đoạn Python nội tuyến sinh `e4-engine.json` trong `experiments/freeze/final-analysis.sh`, output của `validate-realism.mjs`; fixture dựng theo schema đó, không chép từ artifact thật.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Script sinh bảng, hình và lệnh `check`, kèm test | Code | `aiops-platform/training/evaluations/final-test-v1/report/` |
| Bảng Markdown và hình sinh trên artifact thật | Data | `aiops-platform/training/evaluations/final-test-v1/report/out/` |
| README ngắn: lệnh chạy, bảng nào lấy từ JSON nào | Docs | `aiops-platform/training/evaluations/final-test-v1/report/README.md` |

## Definition of Done

- [x] Test của script đạt trên fixture dựng tay; commit test và fixture có trước commit chạy trên artifact thật trong lịch sử PR.
- [x] Mỗi bảng của danh sách trên (kể cả TP/FP/FN, chỉ số theo case, phần conditional, hạng thô, `excluded_by_reason`, `replaced_runs`) có file output và ghi đường dẫn JSON nguồn; câu chữ kết luận đúng bản đăng ký mục 6.
- [x] `check` thoát 0 khi bảng khớp, khác 0 khi một ô bị sửa (có test).
- [x] `freeze.mjs check --allow-test-runs` không lỗi trên nhánh; không file nào ngoài đường dẫn được phép bị sửa.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#145](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/145).
- Kết quả review: Review độc lập bằng agent (opus), 4 vòng: vòng 1 có 2 must-fix (trạng thái độ thực v1 so nhầm chuỗi, mẫu số chưa ghi run theo lý do) và 8 should-fix (ghép cặp E3 chưa tính `diagnostic_only`, E4 xếp run không ranking vào nhóm sai, chưa kiểm danh tính họ Holm, fixture trùng giá trị…); vòng 2 có 3 should-fix (mutation chưa bị bắt, `e4-per-run` in 0 cho run không ranking, E2 chưa kiểm artifact id); vòng 3 có 1 should-fix (`e4-per-run` ghi nhầm run `diagnostic_only`); vòng 4 `APPROVED` trên commit `7ec8866`, còn một nit không chặn (kiểm `slot_id` null chưa có test riêng). Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). CI GitHub đạt trước khi merge. PR #145 được merge ngày 07/12/2026 theo chỉ thị của Bách (người phụ trách) bằng merge commit `994fd9e`; card chuyển `Hoàn thành` trên nhánh task-02.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 07/12/2026 — đã merge PR #145 (merge commit `994fd9eb0fc516aefc154d9e1386c3c498d96c19`); 68 test, 29 bảng, 8 hình, `verify` khớp 1.384 ô. Trước đó cùng ngày — chờ review (PR #145):
  - commit `aa4a00b`: gói `ftreport`, `render.py` (build, check, verify), test trên cây artifact dựng tay; commit này có trước mọi output từ artifact thật;
  - commit `dbb5271`, `ba87cfc`, `0945c21`, `7ec8866`: sửa theo review (trạng thái độ thực v1, mẫu số ghi run theo lý do, kiểm họ Holm, artifact id và tập run, E4 tách run không ranking, fixture cho mỗi trường một giá trị); 68 test;
  - chạy trên artifact thật: 29 bảng, 8 hình; `verify` đọc lại 1.384 ô khớp nguồn; `freeze.mjs check --allow-test-runs` không lỗi. Chưa đọc nội dung bảng (task-02 đến task-04 đọc).
- Ghi chú/tồn đọng: khi khảo sát schema đã lỡ in tập giá trị `verdict` của engine ở `rq4-full` (cả 16 run có xếp hạng); không lộ đúng/sai, không chọn gì theo đó (ghi trong PR).
