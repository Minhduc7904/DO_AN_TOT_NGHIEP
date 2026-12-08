# Task tuần: Ghi mốc phát hành hệ thống

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-01_record-system-release-baseline` |
| Tuần | `week-22_2026-12-27_to_2027-01-02` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 28/12/2026 |
| Nhánh thực hiện | `docs/week-22/task-01-record-system-release-baseline` |

## Yêu cầu và phạm vi

### Cần thực hiện

Plan v0.4 tuần 22 (A) ghi "freeze code/config". Code và config của final test đã bị giữ từ commit freeze `599f9a0` (`freeze.mjs check`, pha B), nhưng chưa có một chỗ nói "hệ thống phát hành là gì và kiểm nó thế nào". Task này viết tài liệu đó, gồm các phần sau.

- **Code:** commit freeze `599f9a0` và commit `main` lúc ghi mốc. Lệnh chứng minh khác biệt giữa hai commit chỉ nằm trong đường dẫn được phép của pha B: `freeze.mjs check --allow-test-runs`, kèm `git diff --stat 599f9a0..<mốc>` lọc theo đường dẫn.
- **Runtime:** mọi image trong `docker-compose/compose.full.yaml` (điểm vào của stack đầy đủ) và các file nó `include`, `docker-compose/compose.yaml`, `aiops-platform/observability/compose.yaml`, `aiops-platform/faults/compose.faults.yaml`, các Dockerfile (image nền, `BASE_IMAGE`), và image chỉ gọi trong script (ví dụ `grafana/k6:1.3.0` ở `run-experiment.mjs`, `load/run-k6.sh`; tìm bằng `rg -n 'image[:=]|_IMAGE|docker run'` trong `aiops-platform/`, `lms/scripts/`). Mỗi image ghi tag và nơi khai báo. Ghi thêm digest của image nền đã kéo trên máy (`docker image inspect --format '{{.RepoDigests}}'`), kèm ngày ghi. Image của 11 runtime LMS được build tại chỗ từ Dockerfile, nên ghi image nền và lockfile thay cho digest.
- **Phụ thuộc và công cụ:**
  - sha256 của lockfile: `pnpm-lock.yaml` của LMS, `uv.lock` của `training/`, lockfile của `experiments/` và `load/` nếu có;
  - phiên bản công cụ: Docker, Compose, Node, pnpm, uv, Python, k6. Ledger, runner và `pipeline-manifest.json` không ghi phiên bản công cụ, nên phiên bản đã dùng trong campaign **không được ghi lại**; đây là giới hạn phải nêu. Nguồn có thật:
    - checklist M4 (01/12/2026, trước campaign; máy của Bách): Docker, Compose, Node, pnpm, uv;
    - phiên bản ghim: Node 22.13.1 và pnpm 11.19.0 (`.github/actions/setup-lms`, `packageManager` của `lms/package.json`, image `node:22.13.1-alpine`); uv trong `ci.yml`; Python `requires-python` và `uv.lock` của `training/`; k6 qua image `grafana/k6:1.3.0`;
    - đo trên máy lúc ghi mốc, ghi ngày.
- **File ngoài Git:** hai nhóm.
  - File của campaign test: dẫn tới các mục sha256 đã có trong `final-test-freeze-v1.json` (file phiên Moodle, kế hoạch phiên test, model Isolation Forest), không chép danh sách.
  - File mà runbook mức 2 và demo dùng nhưng freeze manifest không có, ví dụ kế hoạch phiên pilot `load/data/plans/moodle-normal-mixed-k4-v1.json` (sha256 `471ef74a…` ở checklist M4 mục 3): ghi đủ đường dẫn và sha256. Xác định danh sách bằng cách đọc đường chạy của runner và `analyze`, không đoán.

  Với mỗi file ghi cách lấy lại: tải và kiểm (`fetch-moodle-log.sh`), sinh lại bằng lệnh (kế hoạch phiên, model), hoặc chỉ có trên máy của Bách. Mục nào chỉ có trên máy thì ghi đó là giới hạn của tái lập. Ghi rõ bước nào cần file nào, ví dụ `analyze` của demo có cần model Isolation Forest không.
- **Config canonical** dùng cho final test (detector, incident, RCA engine, baseline, E5): dẫn tới mục tương ứng của freeze manifest.
- **Luật sau mốc:**
  - thay đổi ngoài `docs/` sau mốc (ví dụ lỗi chặn khi dựng từ clone sạch) do Bách quyết, ghi changelog phát hành, kết quả final test vẫn gắn với `599f9a0`; hệ quả với `freeze.mjs check` và cách kiểm thay thế theo overview tuần 22, mục rủi ro;
  - không sửa Compose hay Dockerfile để ghim digest;
  - tag phát hành `v1.0` thuộc tuần 23 và cần Bách đồng ý.
- **Lệnh kiểm mốc:** chuỗi lệnh có sẵn chạy từ gốc repo: `freeze.mjs check --allow-test-runs`, `freeze_results.py check --hashes-only`, `sha256sum -c` cho lockfile, so tag image với Compose. Ghi output kỳ vọng của từng lệnh. Tài liệu mô tả cả cách kiểm thay thế khi `freeze.mjs check` lỗi vì một thay đổi sau mốc đã được Bách duyệt (overview tuần 22, mục rủi ro).

### Không thực hiện

- Không sửa code, Compose, Dockerfile, config, lockfile.
- Không viết manifest máy đọc mới hay script kiểm mới: lệnh có sẵn và `sha256sum` là đủ (quyết định ở overview).
- Không tạo tag Git.
- Không viết runbook (task-02).

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: tuần 21 đã đóng (`27354d1`); [`freeze/README.md`](../../../../../aiops-platform/experiments/freeze/README.md), `final-test-freeze-v1.json`; [checklist M4](../../../guides/m4-clean-environment-checklist-v1.md) (phiên bản công cụ của demo M4).
- Người hoặc phần việc cần phối hợp: không.
- Rủi ro/giả định:
  - Digest của image nền đo trên máy hiện tại có thể khác bản đã kéo lúc campaign nếu tag bị đẩy lại. Ghi ngày đo và nói rõ đây là digest lúc ghi mốc.
  - Image chưa có trên máy thì ghi "chưa kéo". Không kéo image chỉ để lấy digest nếu `free -h`/`df -h` không đủ.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Tài liệu mốc phát hành | Docs | `docs/processed/architecture/system-release-baseline-v1.md` |

## Definition of Done

- [x] Tài liệu ghi:
  - commit code;
  - mọi image kèm tag và nơi khai báo, đối chiếu đủ với mọi dòng `image:`, `FROM`, `BASE_IMAGE` trong repo, `compose.full.yaml` và image gọi trong script;
  - sha256 lockfile;
  - phiên bản công cụ, mỗi phiên bản có nguồn;
  - mọi file ngoài Git mà campaign, runbook và demo dùng, kèm sha256 và cách lấy lại;
  - config canonical.
- [x] Mỗi mục trong danh sách trên có lệnh kiểm hoặc ghi rõ là chỉ ghi nhận.
- [x] Mọi lệnh kiểm chạy trên nhánh cho đúng output đã ghi; `freeze_results.py check --hashes-only` không lỗi; `freeze.mjs check --allow-test-runs` không lỗi (hoặc cách kiểm thay thế ở overview tuần 22, mục rủi ro, nếu Bách đã duyệt sửa code).
- [x] Luật sau mốc được ghi. Giới hạn tái lập được ghi: file chỉ có trên máy Bách, tag image không phải digest, phiên bản công cụ của campaign không được ghi lại.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#160](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/160).
- Kết quả review: review độc lập bằng agent (opus, high), 2 vòng. Vòng 1: 3 must-fix (dòng ledger; digest lúc campaign có trong `runner.log`; thiếu 10 run train/validation), 8 should-fix, 8 nit. Vòng 2: 1 must-fix (chỉ 25/51 script thêm sau freeze được băm), 1 should-fix, 4 nit. Tất cả đã sửa. Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). CI GitHub đạt trước khi merge. PR #160 được merge ngày 08/12/2026 theo chỉ thị của Bách ("tôi là Bách, merge #160") bằng merge commit `e723fe3`; card chuyển `Hoàn thành` ở nhánh task-02.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 08/12/2026 — đã merge PR #160 (merge commit `e723fe377aa08e63c9abb116b168827217d21b39`); trên `main` `e723fe3`: `freeze_results.py check --hashes-only` và `freeze.mjs check --allow-test-runs` `errors: []`. Trước đó cùng ngày — mở PR #160. Tài liệu [`system-release-baseline-v1.md`](../../../architecture/system-release-baseline-v1.md):
  - code tại `599f9a0`, 0 file đổi ngoài đường dẫn pha B;
  - 14 image của bên thứ ba kèm digest (7 image nền có digest lúc campaign từ `runner.log`, trùng số đo 08/12), 16 image build tại chỗ;
  - sha256 lockfile; phiên bản công cụ có nguồn;
  - file ngoài Git kèm cách lấy lại: file phiên và 5 kế hoạch phiên sinh lại trùng sha256;
  - 10 lệnh kiểm, đã chạy cho đúng kết quả ghi.
- Ghi chú/tồn đọng:
  - **Giới hạn mới phát hiện:** 26/51 script phân tích thêm sau freeze trong `final-test-v1/` không được băm ở đâu (pha B cho phép sửa, gói kết quả không chứa). Output của chúng đã băm nên số liệu không bị ảnh hưởng. Ghi ở giới hạn của tài liệu, không ra gói v2.
  - Phiên bản Docker, Compose và Node của máy lúc campaign không có bản ghi.
  - Lệnh 8 và lệnh kiểm file ngoài Git cần dữ liệu chỉ có trên máy Bách.
