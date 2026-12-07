# Task tuần: Script phát lại có đo cho error analysis

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-01_build-error-analysis-replay` |
| Tuần | `week-21_2026-12-20_to_2026-12-26` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 21/12/2026 |
| Nhánh thực hiện | `feat/week-21/task-01-build-error-analysis-replay` |

## Yêu cầu và phạm vi

### Cần thực hiện

Error analysis cần giá trị trung gian mà engine và baseline không ghi vào output:
- triệu chứng a(u) và onset;
- onset từng candidate;
- đường giải thích tốt nhất cho từng cặp (candidate, triệu chứng);
- điểm từng candidate trước khi xếp hạng;
- cửa sổ đã quy về candidate nào;
- evidence ứng viên trước khi chọn;
- với `base-manual-auto`: span và nhánh từng trace.

Case study C6 (task-06 tuần 20) cho thấy dựng lại các giá trị này bằng tay dễ lệch. Task này viết script lấy chúng từ chính code đã freeze.

- **Script `replay`** trong `aiops-platform/training/evaluations/final-test-v1/error-analysis/`:
  - **Chạy và đầu vào:**
    - chạy bằng môi trường của worktree freeze (`uv run --frozen --project ~/DATN/wt-frozen-final-test-v1/aiops-platform/training`), import hàm của engine, baseline và `base-manual-auto` từ code tại `599f9a0`;
    - không sao chép hay sửa logic;
    - đầu vào và đích so sánh là tham số, đúng như lệnh của `experiments/freeze/final-analysis.sh` đã chạy:
      - điều kiện E3 và `rq4-full`: thư mục `work/pipeline/<run>/<điều kiện>/`, prediction trong `work/pipeline/<run>/<điều kiện>/results/`;
      - E5: prediction trong `work/e5/<biến thể>/<run>/`, config `experiments/freeze/e5/rca-engine-<biến thể>-v1.json`; `e5-detector-robust-z` dùng incident và anomaly `robust_z`;
      - cờ engine của thủ tục (`--weights=A=0.3,T=0.2,P=0.2,E=0.2,V=0.1 --max-path-length=2`) lấy từ `final-analysis.sh`, không gõ lại;
      - run validation C6 (cho task-03 điểm 5): prediction `evaluations/rca-engine-validation-v1/predictions/rca-engine-r1/validation-c6-normal-mixed-s2001-20261123t213759z/inc-d881874e2e09efd1.json`, sinh tại `2459c5c`, không phải `599f9a0`. Nếu phát lại bằng code `599f9a0` không trùng prediction đó, ghi là không so được; không sinh lại anomaly của run validation bằng `prepare`.
  - **Kiểm trùng trước khi ghi:** dựng lại `RcaIncidentResult` cho incident và so với file prediction đích. Phải trùng chính xác `verdict` và mọi phần tử `ranking[]` (candidate, `score`, `components`); các trường khác so bằng cách của `analysis/compare_rerun.py` (bỏ thời gian, sha256, `*_ref`, `*artifact_id`). Lệch thì dừng, không ghi giá trị trung gian.
  - **Gọi hàm công khai, không tái dựng thứ tự:** dùng giá trị hàm đã trả về (`run_engine`, `window_rows`, `attribute`), hoặc bọc hàm (`unittest.mock.patch(..., wraps=...)`) để ghi đối số và kết quả; không gọi lại các hàm con theo thứ tự tự dựng.
  - **Không ghi gì vào worktree freeze:** output chỉ nằm trong `error-analysis/out/` của nhánh task; JSON có `lineage.analysis_code_commit` phải ghi `599f9a0`.
  - **Ghi giá trị trung gian:** JSON cho mỗi (run, điều kiện, phương pháp, incident), gồm:
    - `ComponentScores` của engine: `symptoms`, `onsets`, `explanations`, `edge_peaks`, `notes` (đã có trong `EngineRun.scores` mà `run_engine` trả về);
    - cửa sổ trong `window_rows` và candidate nhận từng cửa sổ;
    - điểm từng candidate của các baseline điểm bất thường;
    - với `base-manual-auto`: trace đã chọn, nhánh lỗi/chậm, span kết luận.
- **Test:**
  - Trên dữ liệu dựng tay: kiểm phần ghi và phần so sánh, kể cả trường hợp lệch phải dừng.
  - Trên run C6 của case study (`test-c6-normal-mixed-r2`, `rq4-full`): giá trị trung gian phải khớp những gì case study đã dựng lại. Đó là:
    - triệu chứng `gateway` từ 22:19:45 và `ai-worker` từ 22:20:00;
    - onset của `identity` không muộn hơn 22:20:00;
    - P = 1 với đường tốt nhất `identity → ai-worker`.

  Chỗ nào khác thì ghi lại; nếu case study sai thì sửa ở task-03.
- README ghi lệnh, phạm vi, và vì sao đây không phải chạy lại thủ tục: không đổi phép tính, output phải trùng prediction đã freeze.

### Không thực hiện

- Không sửa code trong `aiops-platform/training/src`, config hay engine; không thêm dependency vào project.
- Không tính chỉ số hay kiểm định mới; không chạy lại `final-analysis.sh`.
- Không viết error analysis (task-02, task-03).

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước:
  - tuần 20 đã merge;
  - worktree freeze `~/DATN/wt-frozen-final-test-v1` và `~/DATN/final-analysis-v1/work` còn nguyên (kiểm bằng `runtime/check_index.py`).
- Người hoặc phần việc cần phối hợp: không.
- Rủi ro/giả định:
  - Giá trị nào chỉ có trong biến cục bộ, không lấy được bằng giá trị trả về hay bọc hàm mà không sửa code, ghi là "không lấy được".
  - Script đặt trong `final-test-v1/` (đường dẫn được phép sau freeze) và phải qua `ruff` của CI.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Script phát lại có đo, test, README | Code | `aiops-platform/training/evaluations/final-test-v1/error-analysis/` |
| Giá trị trung gian của run C6 case study (đối chiếu) | Data | `aiops-platform/training/evaluations/final-test-v1/error-analysis/out/` |

## Definition of Done

- [x] Script dừng khi thứ hạng hoặc điểm phát lại khác prediction đã freeze (test trên dữ liệu dựng tay chứng minh).
- [x] Phát lại run C6 case study trùng prediction ở `rq4-full`, `rq4-trace-keep10`, `rq4-drop-t` cho engine và `base-manual-auto`; giá trị trung gian được đối chiếu với mục 3.3 của case study, mọi chỗ khác nhau được ghi lại.
- [x] Phát lại một incident C3 trùng prediction ở `rq4-full`, `e5-no-graph`, `e5-evidence-m` (đường E5 chạy được).
- [x] Test chạy tay (CI chỉ chạy `tests/` của project): lệnh test ghi trong README, output dán vào PR.
- [x] Không file nào ngoài `final-test-v1/` thay đổi; `freeze.mjs check --allow-test-runs` không lỗi; `ruff check .` và `ruff format --check .` đạt.
- [x] README ghi lệnh, giới hạn (giá trị không lấy được) và cách kiểm trùng.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#153](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/153).
- Kết quả review: review độc lập bằng agent (opus, high): không có lỗi tính đúng; góp ý nhỏ (câu chữ README về giá trị không lấy được, bảng đối chiếu ghi "Có" cho dung sai và cờ đã quan sát chưa kiểm, thiếu test nhánh chặn, `--no-optional-locks`, vài nit) đã sửa ở `ce082dd`. Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). CI GitHub đạt trước khi merge. PR #153 được merge ngày 07/12/2026 theo chỉ thị của Bách ("tôi là Bách, merge #153") bằng merge commit `635bec1`; card chuyển `Hoàn thành` ở commit đầu nhánh task-02.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 07/12/2026 — đã merge PR #153 (merge commit `635bec17afcea78e9a7ce84eef94766ebb06ae09`). Trước đó cùng ngày — mở PR #153. Script, test, README và giá trị trung gian ở `aiops-platform/training/evaluations/final-test-v1/error-analysis/`. Mọi phép phát lại trùng prediction đã freeze: C6 case study ở `rq4-full` (8 phương pháp), `rq4-trace-keep10`, `rq4-drop-t` (engine, `base-manual-auto`); C3 `test-c3-normal-mixed-r2` (2 incident) ở `rq4-full`, `e5-no-graph`, `e5-evidence-m`; run validation C6 (code `599f9a0` trùng prediction sinh tại `2459c5c`). 47 test chạy tay đạt; `freeze.mjs check --allow-test-runs` không lỗi; ruff đạt.
- Ghi chú/tồn đọng:
  - **Đối chiếu case study mục 3.3:** mọi giá trị khớp. Một chỗ khác cách viết, không đổi số: đường engine ghi lại cho triệu chứng `gateway` là mũi tên sync (đúng biên 15 s), mũi tên auth cùng giá trị 1 nên hòa và không thay. Run validation C6 cùng mẫu. Câu chữ case study và kết luận về P ở validation để task-03 điểm 5.
  - **Lệch nhỏ so với card:** ngoài `final-test-v1/` chỉ card này và overview tuần 21 đổi (trạng thái theo quy trình); sửa nhầm "task-03 điểm 4" thành "điểm 5". Giá trị không lấy được hoặc chưa ghi liệt kê ở README.
