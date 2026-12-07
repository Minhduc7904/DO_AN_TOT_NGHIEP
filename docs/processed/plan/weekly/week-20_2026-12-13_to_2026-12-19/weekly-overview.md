# Tổng quan tuần 20 — Đánh giá RQ1–RQ6, ablation và robustness

## Thông tin tuần

| Trường | Nội dung |
| --- | --- |
| Tuần | `week-20_2026-12-13_to_2026-12-19` |
| Nguồn plan canonical | [Plan v0.4 — Tuần 20](../../plan-v0.4-24-weeks.md#tuần-20--đánh-giá-rq1rq6-ablation-và-robustness) |
| Mục tiêu tuần | Đọc evaluation artifact E1–E5 đã sinh ở tuần 19 (`aiops-platform/training/evaluations/final-test-v1/`) và viết kết quả theo đúng luật của [bản đăng ký trước](../../../architecture/final-test-preregistration-v1.md): bảng và hình sinh bằng script từ artifact; báo cáo phát hiện (E1) và độ thực workload của run test; bảng chính RCA (E2), chi phí chẩn đoán (E4), độ ổn định giữa các lần lặp; robustness (E3) và ablation (E5) trả lời RQ1–RQ4; benchmark runtime/tài nguyên trên máy rảnh và trade-off của RQ5; case study C6 (E8) |
| Trạng thái tuần | Hoàn thành phần task (07/12/2026) — bảng task lập ngày 04/12/2026 (PR #144, `ef19813`), sau khi tuần 19 xong phần task; task-01 hoàn thành (PR #145, `994fd9e`); task-02 hoàn thành (PR #146, `dae6438`); task-03 hoàn thành (PR #147, `bcdc416`); task-04 hoàn thành (PR #148, `b9fd70b`); task-05 hoàn thành (PR #149, `8987035`); task-06 hoàn thành (PR #150, `4e1f799`); bảng task tuần 21 đã lập (PR #151, `15f5a15`); Gate R điều kiện 5 vẫn mở |

> Tuần canonical là 13/12/2026–19/12/2026. Bảng được lập ngày 04/12/2026; task có thể bắt đầu sớm vì mọi đầu vào đã có trên `main`. Hạn task là mốc dự kiến. Theo quyết định của Bách (19/11/2026), phạm vi MVP làm đầy đủ, không áp dụng phương án nén lịch của plan v0.4 mục 9 chỉ vì trễ lịch.

> **Gate R điều kiện 5 vẫn mở** (mang từ tuần 13): Bách tự dựng stack theo README và giải thích W1–W7, làm khi có thời gian. Không thuộc task nào, không chặn việc đọc kết quả.

## Danh sách task

| Mã task | Task | Người phụ trách | Collaborator | Ưu tiên | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| [task-01_build-final-test-report-renderer](task-01_build-final-test-report-renderer.md) | Script sinh bảng Markdown và hình từ evaluation artifact final test (chỉ đổi dạng trình bày, không tính thống kê mới), viết và test trên dữ liệu dựng tay trước khi chạy trên artifact thật; chế độ kiểm bảng trong báo cáo khớp output | Bách | Không có | Cao | Hoàn thành |
| [task-02_report-detection-and-test-workload](task-02_report-detection-and-test-workload.md) | Báo cáo E1 (phát hiện của 4 detector, báo động giả trên run khỏe và đoạn cao điểm, độ trễ theo case) và độ thực workload của 22 run test, kèm giới hạn ngày log trùng dữ liệu phát triển | Bách | Không có | Cao | Hoàn thành |
| [task-03_report-rca-main-table-and-diagnosis-cost](task-03_report-rca-main-table-and-diagnosis-cost.md) | Báo cáo E2 (họ `e2-main`, phần mô tả, mốc random và xếp hạng hằng, theo case), E4 (số artifact của `base-manual-auto` so với evidence của engine) và độ ổn định giữa lần lặp 2–5 | Bách | Không có | Cao | Hoàn thành |
| [task-04_report-robustness-and-ablation](task-04_report-robustness-and-ablation.md) | Báo cáo E3 (họ `e3-engine-vs-manual`, delta 6 điều kiện suy giảm cho 4 phương pháp) và E5 (họ `e5-ablation`); chạy `compare-rca` đã freeze cho 4 điều kiện E3 mà thủ tục bỏ sót; trả lời RQ1–RQ4 theo ánh xạ của overview | Bách | Không có | Cao | Hoàn thành |
| [task-05_benchmark-runtime-and-resources](task-05_benchmark-runtime-and-resources.md) | Đo lại thời gian và tài nguyên của pipeline phân tích trên 22 run test khi máy rảnh, kiểm output trùng prediction đã freeze; bảng trade-off RQ5 (chất lượng, runtime, độ phức tạp, khả năng giải thích) | Bách | Không có | Cao | Hoàn thành |
| [task-06_write-c6-case-study](task-06_write-c6-case-study.md) | Case study C6 (E8) trên run chọn trước `test-c6-normal-mixed-r2`: chuỗi evidence của engine cạnh đường truy vết và số artifact của `base-manual-auto` | Bách | Không có | Cao | Hoàn thành |

> Khi đọc tiến độ project-wide, chỉ coi hàng có trạng thái `Hoàn thành` trên nhánh canonical là hoàn thành; trạng thái đã finalization trên task branch chưa thay thế nguồn này.

## Phụ thuộc, rủi ro và quyết định

- Phụ thuộc:
  - Đầu vào từ tuần 19 trên `main`:
    - evaluation artifact `final-test-v1/` (`e1/`, `rca/`, `compare/`), pipeline manifest và sha256 prediction, sanity check (task-06 tuần 19, PR #142);
    - [bản đăng ký trước](../../../architecture/final-test-preregistration-v1.md) (giả thuyết, họ Holm, luật báo cáo mục 6, công bố trước mục 7);
    - [dataset-v1](../../../architecture/dataset-v1.md), [sanity check](../../../architecture/final-test-sanity-check-v1.md) (mục 6: ngày log trùng).
  - Prediction đầy đủ ở `~/DATN/final-analysis-v1/work` (ngoài Git, 1,3 GB; sha256 ở `final-test-v1/pipeline/predictions-sha256.json`); worktree freeze `~/DATN/wt-frozen-final-test-v1` giữ nguyên. Task-05 và task-06 cần hai thư mục này.
  - Task-02, task-03, task-04 cần task-01 đã merge (bảng sinh bằng script). Task-04 làm sau task-03 (dùng chung mốc `rq4-full`, số phải khớp).
  - Task-05: phần đo không phụ thuộc task nào, chạy khi máy rảnh (có thể trước task-01); luật đo và tiêu chí hai cột định tính của bảng trade-off ghi vào card trước khi đo và trước khi task-03 merge; bảng trade-off RQ5 cần task-03 đã merge (cột chất lượng lấy từ E2).
  - Task-06 cần task-01; số của run C6 phải khớp báo cáo task-03 và task-04.
- Rủi ro:
  - **Sửa sau khi đã xem kết quả:** sau `frozen_at` không đổi giả thuyết, họ Holm, phép kiểm, tập run, config hay engine (protocol mục 6.4; bản đăng ký mục 12). Kết quả xấu không phải lỗi cài đặt. Lỗi cài đặt rõ ràng phát hiện khi đọc thì ghi lại, xử lý theo bản đăng ký mục 12 (bump version, chạy lại phần bị ảnh hưởng, `final-test-preregistration-v2`) và dừng báo cáo phần đó tới khi xong.
  - **Viết quá mức bằng chứng:** p Holm ≥ 0,05 chỉ được viết "không đủ bằng chứng để kết luận khác biệt" kèm n, b, c, p thô, p Holm, CI chênh lệch MRR; không viết "ngang", "tương đương"; E1, E4 và runtime chỉ mô tả (bản đăng ký mục 6). 16 fault run không độc lập như con số gợi ý (công bố trước điểm 14): kết quả đọc trên đúng tập kế hoạch này.
  - **Chép số bằng tay:** bảng chép tay dễ sai và không kiểm được. Bảng trong báo cáo lấy nguyên văn từ output script của task-01, có lệnh kiểm khớp.
  - **Đường dẫn được phép sau freeze:** `freeze.mjs check` lỗi khi diff từ commit freeze chạm đường dẫn ngoài `ALLOWED_AFTER_FREEZE` (tài liệu, ledger, `dataset-v1.json`, `training/evaluations/final-test-v1/`, spec run thay). Script mới của tuần này đặt trong `final-test-v1/`, không sửa `aiops-platform/training/src`, `pyproject.toml`, `uv.lock`, `aiops-platform/training/README.md`, `.gitignore` gốc hay `agent-resources/` (đều ngoài đường dẫn được phép); cần bỏ qua file sinh ra (`__pycache__`, output tạm) thì đặt `.gitignore` bên trong `final-test-v1/`. JSON có `lineage.analysis_code_commit` trong `final-test-v1/` phải ghi commit freeze.
  - **Benchmark trên máy dùng chung:** máy có VS Code, trình duyệt, Discord mở; "máy rảnh" chỉ kiểm soát được phần của đồ án (stack Docker tắt, không lệnh nặng nào khác chạy). Task-05 ghi tải máy trước mỗi lần đo và báo số đo là mô tả, không so với số đo lúc bận.
  - **RAM:** benchmark chạy lại `analyze` trên 22 run, một tiến trình mỗi lúc, bằng `systemd-run --user` (không `setsid nohup`, xem [sanity check](../../../architecture/final-test-sanity-check-v1.md) mục 1); kiểm `free -h` trước khi chạy.
- Quyết định cần chốt: không còn mục nào ngoài các mục giao cho task (luật đo của benchmark: task-05 ghi vào card trước khi đo).
- Quyết định đã chốt (Bách giao agent quyết theo best practice, chốt ngày 04/12/2026):
  - **Chỉ đọc, không chạy lại thủ tục.** Tuần 20 không chạy lại `final-analysis.sh`, không viết code chấm mới (overview tuần 19, quyết định "Code phân tích đủ trước freeze"). Script của tuần chỉ đọc JSON đã có và đổi dạng trình bày: được đếm, sắp xếp, lấy trung vị/min/max và hiệu số mà bản đăng ký hoặc plan gọi tên; không lấy mẫu lại, không kiểm định. Ngoại lệ, mỗi cái ghi lệnh và lý do trong PR:
    - task-05 chạy lại `analyze` từ worktree freeze chỉ để đo thời gian, kiểm output trùng bản cũ;
    - lỗi cài đặt rõ ràng xử lý theo bản đăng ký mục 12;
    - phần bị thủ tục bỏ sót ở dưới.
  - **Phần đăng ký mà thủ tục đã freeze bỏ sót: engine so với `base-manual-auto` ở 4 điều kiện E3 còn lại** (`rq4-trace-keep50`, `rq4-log-no-trace-id`, `rq4-drop-m`, `rq4-drop-l`; bản đăng ký mục 2.3 ghi "b, c, CI chênh lệch MRR", mô tả). `final-analysis.sh` không gọi `compare-rca` cho bốn điều kiện này nên artifact không có CI. Chọn chạy đúng lệnh `compare-rca` của code đã freeze, từ checkout `599f9a0`, trên evaluation artifact đã có (mỗi điều kiện một lần gọi, `--others` chỉ `base-manual-auto`), output riêng ở `final-test-v1/compare/e3-remaining/`, thay vì bỏ một đại lượng đã đăng ký hay tự tính bootstrap bằng code mới. Không đổi tập run, phương pháp hay config; p và p Holm lệnh in ra là mô tả. Báo cáo task-04 ghi đây là sai lệch so với thủ tục (không phải so với giả thuyết). Task-04 làm việc này.
  - **Thời gian của E4 là sai lệch so với bản đăng ký mục 2.4.** Mục 2.4 đăng ký `T_engine`, `T_base` từ artifact, nhưng các số đó đo lúc máy bận (README `final-test-v1`, sanity check mục 2). Báo cáo task-03 ghi sai lệch này và dẫn sang task-05; task-05 đo lại `T_engine`, `T_base` từng incident trên máy rảnh và báo theo đúng cách của mục 2.4.
  - **Độ ổn định giữa lần lặp và RQ5 là mô tả theo plan v0.4 tuần 20**, không thuộc giả thuyết đăng ký, không kiểm định.
  - **Bố cục bảng chốt trước khi xem số.** Script sinh bảng được viết và test trên artifact dựng tay, rồi mới chạy trên artifact thật; bố cục và nội dung bảng không đổi theo kết quả. Mỗi ô ghi được về đường dẫn JSON nguồn.
  - **Kết quả đăng ký tách khỏi phân tích khám phá.** Mỗi báo cáo có phần kết quả theo bản đăng ký (đúng họ, đúng phép kiểm, đúng câu chữ của mục 6) và phần khám phá riêng có nhãn; phân tích khám phá không dùng để kết luận giả thuyết.
  - **Ánh xạ RQ** (RQ1–RQ4 theo bản đăng ký mục 2.5, 11; RQ5, RQ6 theo plan v0.4 tuần 20):
    - RQ1 (modality): `e5-evidence-m`, `e5-evidence-mt` (ablation evidence trên cùng detection artifact) và `rq4-drop-t`, `rq4-drop-l` của E3 (mất modality end-to-end), bản đăng ký mục 2.5 và 11;
    - RQ2 (graph): `e5-no-graph`; RQ3 (temporal): `e5-no-temporal`; RQ4: E3;
    - `e5-detector-robust-z` không thuộc RQ1–RQ4: báo trong bảng E5 (họ `e5-ablation`), delta phát hiện của nó là mô tả, dẫn sang RQ6 phần phát hiện;
    - RQ5: benchmark task-05 cùng chất lượng từ E2;
    - RQ6: E1 (phát hiện), E2 (khoanh vùng), E4 (chi phí), độ ổn định giữa lần lặp.
  - **Giới hạn ngày log trùng** (sanity check mục 6) được nêu ở báo cáo độ thực (task-02) và ở E2–E5 (task-03, task-04), kèm mức ảnh hưởng là chưa đo; không tự dựng phép đo mới cho nó trong tuần này.
  - **Hình:** không thêm dependency vào project `aiops-platform/training`; script vẽ hình khai báo dependency riêng (PEP 723, `uv run --script`) hoặc ghi SVG trực tiếp.
  - **Không thuộc tuần 20:** error analysis theo case, findings, limitations tổng thể và Gate M5 (tuần 21); E6 trên RCAEval (Target, tuần 21 nếu còn thời gian, dùng config đã freeze, báo mô tả); thêm case C1, C5, C7.
  - Giai đoạn tự bắt kịp: mọi task do Bách phụ trách, không collaborator; review bằng agent riêng, merge theo ngoại lệ Bách xác nhận (plan v0.4 mục 0.1, dòng "Nhân sự").
  - Tồn đọng mang từ tuần 15–19 (không thành task tuần này):
    - cơ chế Tempo nhận lát cuối với `start` = `end` chưa kiểm; cải tiến export (ghi nội dung phản hồi lỗi, không gửi lát sau lúc bắt đầu truy vấn) để sau nghiên cứu;
    - campaign sau phải chạy kèm `sample-docker-stats.mjs` (tiêu chí khỏe phần bộ nhớ);
    - export chờ tới `time_end` + 10 s; bộ ngưỡng tĩnh `loose` biên hẹp ở C2/C4;
    - chạy thử trên Windows (máy đã rảnh sau campaign; không làm trong lúc task-05 đo);
    - Gate R điều kiện 5 (Bách).

## Thứ tự thực hiện đề xuất

1. Task-01 (script sinh bảng, hình). Phần đo của task-05 chạy khi máy rảnh, có thể song song với việc viết code nhẹ, không song song với test hay lệnh nặng khác.
2. Task-02, task-03, task-04 lần lượt, sau khi task-01 merge.
3. Task-05 mở PR sau khi task-03 merge (bảng trade-off RQ5).
4. Task-06.
5. Kết thúc tuần: cập nhật overview, bổ sung explanations-v2 (file 20) như tuần 19.

## Tiêu chí kết thúc tuần

- [x] Các task ưu tiên cao có trạng thái và bằng chứng được cập nhật.
- [x] Các task hoàn thành đã liên kết đến PR và bằng chứng DoD.
- [x] Có bảng kết quả chính và hình cho E1–E5, sinh từ artifact `final-test-v1/` bằng script, bảng trong báo cáo khớp output script. Renderer task-01 (`final-test-v1/report/`, 68 test chạy tay); `render.py check` thoát 0 trên báo cáo [phát hiện](../../../architecture/final-test-detection-report-v1.md), [RCA](../../../architecture/final-test-rca-report-v1.md), [robustness và ablation](../../../architecture/final-test-robustness-ablation-report-v1.md); `summarize.py --check` thoát 0 trên [báo cáo runtime](../../../architecture/final-test-runtime-report-v1.md) (kiểm lại ngày 07/12/2026 trên nhánh kết thúc tuần).
- [x] Mỗi giả thuyết E2, E3, E5 báo đúng họ Holm, phép kiểm và câu chữ của bản đăng ký mục 6; E1, E4 chỉ mô tả; phân tích khám phá có nhãn riêng. E2 họ `e2-main` (đạt với SimpleRCA và BARO, không đủ bằng chứng với ngưỡng tĩnh và Max anomaly); E3 họ `e3-engine-vs-manual` và E5 họ `e5-ablation`: không đủ bằng chứng để kết luận khác biệt; E3 bốn điều kiện còn lại chạy bù `compare-rca`, ghi là sai lệch so với thủ tục.
- [x] RQ1–RQ6 mỗi câu có câu trả lời dẫn tới bảng hoặc hình (kể cả câu trả lời "không đủ bằng chứng"): RQ1–RQ4 ở báo cáo robustness và ablation mục 5; RQ5 ở báo cáo runtime mục 6; RQ6 ở báo cáo phát hiện mục 6 và báo cáo RCA mục 7 (kèm độ ổn định giữa lần lặp ở mục 3 của hai báo cáo).
- [x] Benchmark runtime/tài nguyên đo trên máy rảnh, output trùng prediction đã freeze; case study C6 (E8) có. Benchmark 66 lần đo cộng 1 lần khởi động, cả 67 lần đạt bước kiểm 2 (task-05); [case study C6](../../../architecture/final-test-case-study-c6-v1.md) trên đúng slot chọn trước, `collect.py --verify` 0 lỗi (task-06).
- [x] `freeze.mjs check --allow-test-runs` không lỗi trên `main` sau mọi PR của tuần (kiểm trên `15f5a15` cộng commit card của nhánh kết thúc tuần, 07/12/2026).
- [ ] Gate R điều kiện 5 có bằng chứng của Bách (đóng ngoại lệ từ tuần 13). Không thuộc task nào; chưa có, chuyển tuần 21.
- [x] Tồn đọng và việc chuyển sang tuần 21 (error analysis, findings, limitations, Gate M5) đã được ghi rõ; bảng task tuần 21 lập ở PR #151:
  - **Error analysis theo case** (các báo cáo tuần 20 để lại): C3 (kiểm luật quy về chủ sở hữu có phải là thứ đưa `ai` lên đầu trên test không; `e5-no-graph`, `e5-evidence-m` làm trượt cả 4 run, khác validation; các lần trượt khi bớt trace; độ trễ phát hiện 149–454 s; SimpleRCA, BARO); `test-c4-normal-mixed-r2` không có incident ở `keep10`, `drop-t`, `drop-l`; `rq4-drop-m` (detector 5/16, engine trượt 2 run C6); `base-manual-auto` trượt `test-c6-healthy-spike-r5` ở `drop-t`; SimpleRCA và BARO ở C4, C6. Task-02, task-03 tuần 21.
  - **Phát hiện từ case study C6** (dựng lại từ code, chưa phát lại): mũi tên auth `identity → gateway` (dung sai 90 s) cũng có ở run validation, nên nhận định "P = 1 ở validation mong manh vì đúng biên 15 s" (rca-engine-validation-report-v1 mục 4.1, bản đăng ký mục 7 điểm 2) không đứng vững về phần biên. Không sửa tài liệu đã freeze; task-03 tuần 21 kiểm bằng phát lại.
  - **Findings, limitations hợp nhất, Gate M5 và đóng băng gói kết quả:** task-04, task-05 tuần 21.
  - **Thời gian máy:** benchmark task-05 đo trên máy có ứng dụng cá nhân mở và swap gần đầy; toàn lệnh lệch trung vị 1,5 % giữa 3 lần lặp, nhưng không có lần đo đối chứng khi swap trống. Ghi ở giới hạn, không đo lại.
  - Mang tiếp từ tuần 15–19: cơ chế Tempo nhận lát cuối với `start` = `end`; campaign sau chạy kèm `sample-docker-stats.mjs`; export chờ tới `time_end` + 10 s; bộ ngưỡng tĩnh `loose` biên hẹp ở C2/C4; chạy thử trên Windows; Gate R điều kiện 5; ảnh hưởng của ngày log trùng dữ liệu phát triển chưa đo.
