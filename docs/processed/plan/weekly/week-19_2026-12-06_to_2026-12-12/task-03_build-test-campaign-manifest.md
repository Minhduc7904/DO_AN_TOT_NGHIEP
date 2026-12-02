# Task tuần: Manifest campaign test phiên bản mới

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-03_build-test-campaign-manifest` |
| Tuần | `week-19_2026-12-06_to_2026-12-12` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 06/12/2026 |
| Nhánh thực hiện | `feat/week-19/task-03-build-test-campaign-manifest` |

## Yêu cầu và phạm vi

### Cần thực hiện

Theo quyết định ngày 25/11/2026 ở [plan v0.4](../../plan-v0.4-24-weeks.md) tuần 19 (mục 1–4) và [dataset-v0](../../../architecture/dataset-v0.md) mục 4:

- **Phần test của dataset manifest thành phiên bản mới** (file mới, không sửa `dataset-v0.json`, vì sha256 của nó nằm trong ledger chọn validation và lineage của `detector-e1.v1`):
  - 16 slot fault: C2, C3, C4, C6 × `repeat_index` 2–5, seed 3001–3004 theo lần lặp (cùng seed cho 4 case cùng lần lặp); lần lặp 2–4 trên `normal-mixed` lịch mặc định; **lần lặp 5 trên `healthy-spike`**, `align_peak` theo kế hoạch test `healthy-spike` (C2, C4 giây 1530–2130; C3 giây 1200–2100; C6 giây 1530–1830), kiểm lại bằng `fault-schedule.mjs plan --align-peak`;
  - 6 slot khỏe: 3 mỗi profile (seed 3005, 3006 và 3007–3010);
  - 2 kế hoạch `normal-mixed` mới dựng từ 8 trong 12 ngày test chưa dùng, cùng luật (`k` = 4, gần trung vị, rời nhau); 2 run khỏe `healthy-spike` thêm dùng lại kế hoạch spike test với seed mới; ghi luật chọn ngày và seed vào manifest;
  - ánh xạ kế hoạch: fault lần lặp 2–4 dùng kế hoạch test `normal-mixed` cũ, lần lặp 5 dùng kế hoạch test `healthy-spike`; khỏe `normal-mixed`: seed 3005 kế hoạch cũ, 2 seed mới mỗi seed một kế hoạch mới; khỏe `healthy-spike`: seed 3006 và 2 seed mới, cùng kế hoạch spike test;
  - tính độ thực ở mức kế hoạch (tiêu chí v2) cho 2 kế hoạch mới, vì protocol mục 6.3 yêu cầu kết quả độ thực đo trên bản workload được freeze;
  - fault manifest `fault-manifest-v2`; mọi slot ghi `split: test`.
- **Spec run** cho 22 slot và cập nhật `check-dataset.mjs` (độ phủ, seed, kế hoạch sha256, không trùng ngày giữa split; `--require-complete` cho manifest mới).
- **Export trace ở cao điểm `healthy-spike`:** chạy **một run pilot** C2 trên `healthy-spike` với `align_peak` (split `pilot`, seed chưa dùng) bằng runner hiện tại, đo độ phủ ứng viên, `dropped_by_budget`, số lần chạm giới hạn tìm kiếm của Tempo (run pilot tuần 15 với ngân sách 20.000: bỏ 14.828/34.828 trace ứng viên vì ngân sách, độ phủ 0,687, 291 lần chạm). Protocol mục 6.1.1 bảng F chỉ nhận fault run có độ phủ ứng viên ≥ 0,98 và `dropped_by_budget` = 0; điều kiện "full" của E3 cũng vậy. Luật quyết định:
  - **Đạt** (độ phủ ≥ 0,98, `dropped_by_budget` = 0) với export hiện tại: giữ nguyên.
  - **Không đạt vì giới hạn tìm kiếm của Tempo:** sửa export (ví dụ chia nhỏ cửa sổ tìm kiếm), kiểm lại bằng chính run pilot đó trước khi stack bị reset. Vì test sẽ export bằng code khác validation: chứng minh kết quả trùng code cũ khi không chạm giới hạn (test, hoặc export lại một run còn trong retention), ghi version export, ghi là sai lệch có lý do.
  - **Vẫn không đạt:** đổi luật eligibility trước freeze (bump version, ghi lý do), ghi hệ quả: 4 slot cao điểm chỉ dùng variant không có trace, bị loại khỏi E2 M+T+L và cặp E3, mẫu còn 12 fault run.
  - Ghi trước cho task-05: slot cao điểm có độ phủ trace thấp vì lỗi có hệ thống thì **không** rerun; xử lý theo luật trên (export lại trong 24 giờ hoặc loại theo variant). *Cập nhật 02/12/2026 (task-07): runner tự export lại một lần trong run (`trace-recheck`), vì campaign chạy liền nên không export lại được sau 24 giờ.*
- **Chốt các điểm còn mở về slot** (protocol mục 27): pre-fault tối thiểu của 4 slot cao điểm so với đoạn tham chiếu đã chọn của SimpleRCA/BARO (tối đa 10 phút), số phiên trong cửa sổ fault của C3 trên kế hoạch spike; đưa số vào manifest để task-04 chốt.
- Cập nhật [dataset-v0](../../../architecture/dataset-v0.md) mục 4 (hoặc tài liệu dataset mới) trỏ tới manifest test.

### Không thực hiện

- Không chạy run test nào (task-05); không sửa slot train/validation hay run đã có.
- Không đổi workload, fault manifest hay cường độ fault.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: `dataset-v0.json`, `build-replay-plan.mjs --split test`, `fault-schedule.mjs`, runner thí nghiệm; dữ liệu Moodle (không commit, kiểm sha256).
- Người hoặc phần việc cần phối hợp: task-04 ghim sha256 của manifest và kế hoạch.
- Rủi ro/giả định: run pilot chiếm máy khoảng 1,3 giờ; nếu sửa export thì phải chạy lại test của runner và Gate M3 (`verify-raw-ground-truth`) trên run pilot đó.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Manifest test phiên bản mới | Data | `aiops-platform/experiments/datasets/` |
| 22 spec run test | Data | `aiops-platform/experiments/specs/` |
| Kế hoạch phiên mới (sha256; file ngoài Git) | Data | `aiops-platform/load/README.md` (bảng kế hoạch) |
| `check-dataset.mjs` và test | Code | `aiops-platform/experiments/` |
| Kết quả run pilot cao điểm và quyết định trace | Docs | dataset doc, ledger |

## Definition of Done

- [x] Manifest test mới có 22 slot đúng seed, profile, `align_peak`, kế hoạch; `check-dataset.mjs` đạt và báo "test chưa chạy".
- [x] Hai kế hoạch `normal-mixed` mới dựng theo luật đã ghi, không trùng ngày với train, validation hay kế hoạch test cũ; sha256 ghi trong manifest.
- [x] Có số đo run pilot cao điểm (độ phủ ứng viên, `dropped_by_budget`, số lần chạm giới hạn) và quyết định theo đúng luật trên; nếu sửa export thì có bằng chứng trùng code cũ khi không chạm giới hạn.
- [x] Có pre-fault tối thiểu của 4 slot cao điểm và số phiên của cửa sổ C3; độ thực mức kế hoạch của 2 kế hoạch mới.
- [x] Test của experiments đạt.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#137](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/137).
- Kết quả review: Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). Đã review bằng agent riêng: 1 must-fix, 5 should-fix và các nit đã sửa (`824f380`, xem mô tả PR). CI GitHub đạt trước khi merge. PR #137 được Bách (người phụ trách) merge ngày 02/12/2026 (merge commit `1842ea8`); card chuyển `Hoàn thành` trên nhánh task-07.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 02/12/2026 — đã merge PR #137 (`1842ea8`), chuyển Hoàn thành. Trước đó cùng ngày — cài xong, chờ review:
  - Manifest `dataset-v1` (`dataset-manifest.v1`, [dataset-v1](../../../architecture/dataset-v1.md)): train/validation chép nguyên từ `dataset-v0` (kiểm sha256 qua `supersedes`), 22 slot test với `fault_schedule` của từng slot fault; sinh bằng `build-dataset-v1.mjs` (`--check` so bản sinh lại); 22 spec ở `specs/dataset-v1/`. `check-dataset.mjs` hỗ trợ v1: không lỗi, không cảnh báo, `pending` chỉ có "test chưa chạy: 22/22 slot".
  - Hai kế hoạch `normal-mixed` mới: `build-replay-plan.mjs --group 2|3` (nhóm 1 sinh lại đúng kế hoạch test cũ); nhóm 2 ngày 58, 4, 23, 21; nhóm 3 ngày 55, 3, 34, 53 (đỉnh 1,98 phiên/s, vượt 1,96 1%, ghi ngoại lệ có điều kiện). Độ thực v2 mức kế hoạch (`validate-realism.mjs --plan`) đạt cả ba.
  - Pre-fault sau warm-up của slot cao điểm: 1.170 s (C2, C4, C6), 840 s (C3); slot mặc định 720 s; cửa sổ C3 cao điểm 2.354 phiên.
  - Run pilot cao điểm `pilot-c2-healthy-spike-peak-s51-trace`: export v1 độ phủ ứng viên 0,703 (290 lần chạm giới hạn tìm kiếm của Tempo, `dropped_by_budget` = 0) → **không đạt vì giới hạn tìm kiếm**. Theo nhánh 2 của luật: export trace v2 (`tempo-export.v2`, gọi lại lát nhỏ nhất với `max_search_limit` 20.000); export lại cùng run trước khi reset: độ phủ 0,998, 0 lần chạm, quality `pass`, eligibility `full`; metric và log trùng số, mọi trace của v1 có trong v2; Gate M3 đạt 6/6. Ghi ở dataset-v1 mục 4 và protocol mục 6.1.1 bảng F.
  - Review bằng agent riêng: xác nhận manifest, spec, lịch fault, kế hoạch (sinh lại trùng sha256) và mọi số của run pilot; 1 must-fix, 5 should-fix và các nit đã sửa:
    - must-fix: `check-leakage` báo lỗi với `dataset-v1` vì baseline ghi `dataset-v0`; nay nhận lineage qua `supersedes` (sha256 khớp, phần train giống hệt), kiểm trên dữ liệu thật với 3 baseline;
    - `check-dataset` (v1) báo lỗi khi case thiếu lần lặp 2..R, slot cao điểm không ở `healthy-spike`, run khỏe dùng chung seed; run test phải export bằng `tempo-export.v2` và đúng lịch fault của slot;
    - export v2 hợp kết quả hai lần gọi, lời gọi lại lỗi thì giữ kết quả lần đầu; version suy từ cấu hình, có test manifest export ghi version;
    - công bố giới hạn của bằng chứng (export v2 chạy 1,5 giờ sau run), lưu bằng chứng ở `training/evaluations/trace-export-v2-pilot/`; sửa câu về metric (trùng tới `query_started_at` của runner, 26 s cuối khác) và các chỗ tài liệu cũ.
  - Test: `node --test` toàn bộ `aiops-platform` (129) đạt; test Python mới cho export v2 và lineage `check-leakage`; toàn bộ test gói training đạt.
- Ghi chú/tồn đọng:
  - Task-04 ghi vào bản freeze: sai lệch export v1 (train/validation) và v2 (test); ngoại lệ đỉnh tải của kế hoạch nhóm 3.
  - Task-05: run `test-healthy-normal-mixed-3` phải đạt tiêu chí khỏe (điều kiện của ngoại lệ nhóm 3); xem thống kê export của run cao điểm đầu tiên ngay khi runner xong (export v2 ngay sau run chưa được thử); export v2 ở cao điểm mất khoảng 74 phút (v1: 49 phút), tính vào lịch.
  - Task-04: 3 run khỏe `healthy-spike` dùng cùng kế hoạch (cùng ngày, khác seed), nên khoảng tin cậy của báo động giả/giờ không độc lập theo ngày.
  - Nhánh này chuyển card task-02 sang `Hoàn thành` (PR #136 đã merge), ngoài phạm vi task-03 theo quy ước finalization.
