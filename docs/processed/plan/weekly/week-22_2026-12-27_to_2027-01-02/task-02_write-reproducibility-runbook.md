# Task tuần: Viết runbook tái lập

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-02_write-reproducibility-runbook` |
| Tuần | `week-22_2026-12-27_to_2027-01-02` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 30/12/2026 |
| Nhánh thực hiện | `docs/week-22/task-02-write-reproducibility-runbook` |

## Yêu cầu và phạm vi

### Cần thực hiện

Plan v0.4 tuần 22 (A) ghi "clean-machine setup", và Gate M6 (tuần 23) đòi một người fresh setup và demo theo tài liệu. Hướng dẫn dựng hiện rải ở `docker-compose/README.md`, `load/README.md`, `training/README.md`, `freeze/README.md` và checklist M4. Task này viết một runbook đi từ clone tới kết quả, chia ba mức. Đây cũng là tài liệu Bách dùng cho Gate R điều kiện 5 và Gate M6.

- **Mức 1 — kiểm kết quả** (mọi checkout, không cần Docker):
  - `freeze_results.py check --hashes-only`;
  - môi trường Python (`uv sync --frozen`) và các lệnh kiểm bảng chạy được không cần thư mục làm việc (`render.py check` trên các báo cáo, `render.py verify`, `c3_tables.py --check`, `c246_tables.py --check`; kiểm trước lệnh nào cần prediction);
  - ghi lệnh nào cần thư mục làm việc ngoài Git và vì sao.
- **Mức 2 — dựng hệ thống và chạy một run:**
  - yêu cầu máy: RAM, đĩa, cổng, phiên bản công cụ lấy từ mốc của task-01;
  - clone ở commit mốc; `.env`; `uv sync --frozen --group baro` trong `training/` (`analyze --with-baselines` cần BARO);
  - lấy file ngoài Git mà mức 2 thật sự cần, theo danh sách của task-01, mỗi file kèm sha256 kỳ vọng. Ví dụ: tải Moodle log, kế hoạch phiên pilot. Kiểm xem `analyze` có cần model Isolation Forest không; không cần thì chuyển model sang mức 3;
  - dựng stack và smoke check (11 runtime có trace, metric, log);
  - chạy một run pilot tới incident và RCA. Spec `specs/m4-demo/` không chạy lại nguyên trạng được: `run_id` cố định đã có trong `ledger.jsonl`, runner từ chối `run_id` đã dùng. Runbook:
    - chép một spec demo ra ngoài repo, bỏ trường `run_id` để runner tự sinh `pilot-…`, giữ `split: pilot` (seed 1–999). Mọi file chưa track (spec, log của `systemd-run` hay tmux, ghi chú) đặt ngoài clone: file chưa track trong repo làm `freeze.mjs check` lỗi và runner ghi `code_dirty: true` (demo M4 bị đúng lỗi này vì `m4-demo.log` ghi ở gốc clone);
    - lấy `run_id` runner sinh ra (output của runner hoặc dòng `run.started` cuối của `ledger.jsonl`) để truyền cho hai bước sau; hoặc đặt `run_id` mới tường minh khớp `^[a-z0-9][a-z0-9-]{2,95}$`, ví dụ `runbook-c3-…`;
    - gọi trực tiếp ba bước của `run-demo.sh`: runner (`run-experiment.mjs`), `verify-raw-ground-truth.mjs`, `analyze --k6-summary … --with-baselines`;
  - đọc kết quả: incident, Top-k, evidence, đối chiếu ground truth;
  - dọn dẹp (`down --volumes`).
- **Mức 3 — chạy lại thủ tục phân tích final test:** chỉ mô tả, không thử.
  - Checkout commit freeze `599f9a0`, `uv sync --frozen --group baro`, chép dataset và ledger, rồi `final-analysis.sh`, theo `freeze/README.md` mục "Phân tích".
  - Cần thư mục run thô của campaign test (`experiments/runs/test-…`, ngoài Git) và thư mục làm việc 1,3 GB (ngoài Git); prediction kiểm bằng `predictions-sha256.json`.
  - Chạy lại campaign là việc nhiều giờ và cần đúng file ngoài Git của freeze manifest; chỉ mô tả.
- **Thử trên clone sạch:**
  - agent chạy mức 1 và mức 2 theo đúng chữ của runbook, trong một clone mới ở thư mục riêng (không dùng worktree, `runs/` hay artifact có sẵn);
  - ghi thời gian từng bước, phiên bản công cụ, chỗ phải đoán hay sửa;
  - sửa runbook tới khi chạy được không cần đoán;
  - lần thử của agent không tính là bằng chứng Gate R điều kiện 5 hay Gate M6.
- **Xử lý sự cố:** lỗi đã gặp ở tuần 13–21 và lúc thử (cổng bận, RAM, export Tempo, volume cũ), mỗi lỗi kèm cách nhận biết và cách xử lý.
- **Chưa kiểm:** chạy trên Windows; máy khác máy của Bách.

### Không thực hiện

- Không sửa code, Compose, script hay config. Lỗi chặn thì ghi lại, báo Bách và dừng phần bị ảnh hưởng (overview, mục rủi ro).
- Không chạy lại campaign hay thủ tục phân tích final test.
- Không commit `runs/`, `results/`, output của run thử.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-01 (commit mốc, danh sách image, file ngoài Git, phiên bản công cụ).
- Người hoặc phần việc cần phối hợp: Bách nếu cần dừng dịch vụ không thuộc đồ án để giải phóng cổng hoặc RAM.
- Rủi ro/giả định:
  - Mức 2 nặng: kiểm `free -h` (`available` ≥ 4 GB) và `df -h` trước. Một run mỗi lúc, chạy bằng `systemd-run --user`.
  - Run thử có `split: pilot` và `run_id` không bắt đầu bằng `test-` (để runner tự sinh). Run `split: test` khác commit freeze làm `freeze.mjs check --allow-test-runs` lỗi. Dòng ledger mới trong clone sạch không cần commit.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Runbook tái lập | Docs | `docs/processed/guides/reproducibility-runbook-v1.md` |
| Nhật ký lần thử trên clone sạch | Docs | Mục cuối của runbook (ngày, commit, thời gian từng bước, chỗ đã sửa) |

## Definition of Done

- [x] Runbook có ba mức; mỗi bước có lệnh, kết quả kỳ vọng và cách nhận biết lỗi.
- [x] Mức 1 chạy trên clone sạch theo đúng runbook, mọi lệnh thoát 0; lệnh cần thư mục làm việc được ghi rõ.
- [x] Mức 2 chạy trên clone sạch theo đúng runbook: stack lên, smoke check đạt, một run pilot ra incident và RCA đọc được. Nếu không chạy được thì có lỗi chặn kèm quyết định của Bách.
- [x] Nhật ký lần thử ghi commit, ngày, thời gian, phiên bản công cụ và các chỗ đã sửa trong runbook.
- [x] `freeze_results.py check --hashes-only` không lỗi sau lần thử; `freeze.mjs check --allow-test-runs` không lỗi (hoặc cách kiểm thay thế ở overview tuần 22, mục rủi ro, nếu Bách đã duyệt sửa code).
- [x] Working tree của repo chính sạch: không có `runs/`, `results/` hay output nào được commit.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#161](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/161).
- Kết quả review: review độc lập bằng agent (opus, high), 2 vòng. Vòng 1: 2 must-fix (giới hạn RAM Tempo ghi sai; `run.sh` công bố khác script đã chạy và bỏ guard `run_id`), 8 should-fix, 14 nit. Vòng 2: 0 must-fix, 0 should-fix, 4 nit. Đã sửa hết, trừ 2 nit để lại có lý do (message commit `93fb030` theo tiền lệ tuần 21; README docker-compose ghi Tempo 512 MiB, chuyển task-04). Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). CI GitHub đạt trước khi merge. PR #161 được merge ngày 08/12/2026 theo chỉ thị của Bách ("tôi là Bách, merge #161") bằng merge commit `ab70fca`; card chuyển `Hoàn thành` ở nhánh task-03 (ghi nhận hậu kiểm).

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 08/12/2026 — đã merge PR #161 (merge commit `ab70fcacd2a58c32155be8c800e8b7d4242b68e0`); trên `main` `ab70fca`: `freeze_results.py check --hashes-only` và `freeze.mjs check --allow-test-runs` `errors: []`. Trước đó cùng ngày — viết [`reproducibility-runbook-v1.md`](../../../guides/reproducibility-runbook-v1.md) và thử trên clone mới từ `main` tại `e723fe3` (`~/DATN/runbook-clean-20261208`, cùng máy với campaign):
  - mức 1: mọi lệnh kiểm thoát 0, `freeze_results.py check --hashes-only` 1.321 file, 0 lỗi; `runtime/summarize.py --check` cần thư mục làm việc ngoài Git nên ghi riêng;
  - mức 2: build tuần tự 16 image (14 phút 21 giây), run `pilot-c2-normal-mixed-s41-20261208t045200z` `completed` với ba cổng đạt (runner 64 phút 49 giây), `verify-raw-ground-truth` đạt, `analyze --with-baselines` thoát 0 (18 phút 23 giây); 1 incident, RCA engine hạng 1 `course` trùng ground truth; dọn `down --volumes`;
  - mức 3 chỉ mô tả.
- Kiểm freeze trên clone sau run (ledger có 2 dòng pilot): `freeze.mjs check --allow-test-runs` `errors: []`, `test_runs: 23`; `freeze_results.py check --hashes-only` 1.321 file, 0 lỗi. Trên nhánh: cả hai lệnh `errors: []`.
- Chỗ đã sửa trong runbook sau lần thử: `systemd-run` phải truyền `PATH` (lần chạy đầu báo `node: command not found`); lấy `run_id` từ dòng ledger đầu tiên runner thêm, có guard `pilot-*` (script lúc đầu lấy nhầm `run_id` của một run test); đường dẫn tài liệu trong lệnh kiểm bảng phải tuyệt đối.
- Sau review, `run.sh` trong runbook khác script đã chạy (đường dẫn `~/datn`, dừng khi runner lỗi, `uv run --frozen`, log `append:`). Script công bố chưa chạy lại trọn vẹn; phần lấy `run_id` và guard đã thử riêng trên ledger của clone. Runbook mục 6 ghi rõ.
- Khác card:
  - DoD 3 "theo đúng runbook": run thật dùng script `run-level2.sh`; `run.sh` công bố sửa sau review (guard, đường dẫn, `--frozen`, `append:`) và chưa chạy lại trọn vẹn, chỉ thử riêng phần lấy `run_id` và guard;
  - mức 1 không cần `uv sync`: các script kiểm chỉ dùng thư viện chuẩn của Python;
  - smoke check không làm thành bước riêng mà kiểm trên telemetry của run (runner đã `up --wait`): metric và span có đủ 11 runtime, log có 7 runtime vì 4 worker không ghi log khi xử lý command (đã biết, explanations-v2/05 mục 3.5).
- Ghi chú/tồn đọng:
  - `docker-compose/README.md` mục xử lý sự cố còn ghi Tempo giới hạn 512 MiB; compose hiện là 1536 MiB. Ngoài phạm vi task này, để task-04 (gom tài liệu hệ thống) sửa.
  - Lần thử của agent không tính là bằng chứng Gate R điều kiện 5 hay Gate M6. Clone thử giữ ở `~/DATN/runbook-clean-20261208` (ngoài repo chính; ledger của clone có 2 dòng của run pilot, không commit).
