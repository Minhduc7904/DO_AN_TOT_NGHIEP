# Task tuần: Ghi mốc phát hành hệ thống

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-01_record-system-release-baseline` |
| Tuần | `week-22_2026-12-27_to_2027-01-02` |
| Trạng thái | Đã giao |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 28/12/2026 |
| Nhánh thực hiện | `docs/week-22/task-01-record-system-release-baseline` |

## Yêu cầu và phạm vi

### Cần thực hiện

Plan v0.4 tuần 22 (A) ghi "freeze code/config". Code và config của final test đã bị giữ từ commit freeze `599f9a0` (`freeze.mjs check`, pha B), nhưng chưa có một chỗ nói "hệ thống phát hành là gì và kiểm nó thế nào". Task này viết tài liệu đó, gồm các phần sau.

- **Code:** commit freeze `599f9a0` và commit `main` lúc ghi mốc. Lệnh chứng minh khác biệt giữa hai commit chỉ nằm trong đường dẫn được phép của pha B: `freeze.mjs check --allow-test-runs`, kèm `git diff --stat 599f9a0..<mốc>` lọc theo đường dẫn.
- **Runtime:** mọi image trong `docker-compose/compose.yaml`, `aiops-platform/observability/compose.yaml`, `aiops-platform/faults/compose.faults.yaml` và các Dockerfile (image nền, `BASE_IMAGE`). Mỗi image ghi tag và nơi khai báo. Ghi thêm digest của image nền đã kéo trên máy (`docker image inspect --format '{{.RepoDigests}}'`), kèm ngày ghi. Image của 11 runtime LMS được build tại chỗ từ Dockerfile, nên ghi image nền và lockfile thay cho digest.
- **Phụ thuộc và công cụ:**
  - sha256 của lockfile: `pnpm-lock.yaml` của LMS, `uv.lock` của `training/`, lockfile của `experiments/` và `load/` nếu có;
  - phiên bản công cụ đã dùng trong campaign: Docker, Compose, Node, pnpm, uv, Python, k6. Lấy từ ledger, `pipeline-manifest.json` hoặc checklist M4 khi có; đo trên máy nếu không có, và ghi rõ nguồn.
- **File ngoài Git:** dẫn tới các mục sha256 đã có trong `final-test-freeze-v1.json` (file phiên Moodle, kế hoạch phiên, model Isolation Forest), không chép danh sách. Với mỗi file ghi cách lấy lại: tải và kiểm (`fetch-moodle-log.sh`), sinh lại bằng lệnh (kế hoạch phiên, model), hoặc chỉ có trên máy của Bách. Mục nào chỉ có trên máy thì ghi đó là giới hạn của tái lập.
- **Config canonical** dùng cho final test (detector, incident, RCA engine, baseline, E5): dẫn tới mục tương ứng của freeze manifest.
- **Luật sau mốc:**
  - thay đổi ngoài `docs/` sau mốc (ví dụ lỗi chặn khi dựng từ clone sạch) do Bách quyết, ghi changelog phát hành, kết quả final test vẫn gắn với `599f9a0`;
  - không sửa Compose hay Dockerfile để ghim digest;
  - tag phát hành `v1.0` thuộc tuần 23 và cần Bách đồng ý.
- **Lệnh kiểm mốc:** chuỗi lệnh có sẵn chạy từ gốc repo: `freeze.mjs check --allow-test-runs`, `freeze_results.py check --hashes-only`, `sha256sum -c` cho lockfile, so tag image với Compose. Ghi output kỳ vọng của từng lệnh.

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

- [ ] Tài liệu ghi commit code, mọi image kèm tag và nơi khai báo (đối chiếu đủ với mọi dòng `image:`, `FROM`, `BASE_IMAGE` trong repo), sha256 lockfile, phiên bản công cụ có nguồn, file ngoài Git trỏ freeze manifest kèm cách lấy lại, config canonical.
- [ ] Mỗi mục trong danh sách trên có lệnh kiểm hoặc ghi rõ là chỉ ghi nhận.
- [ ] Mọi lệnh kiểm chạy trên nhánh cho đúng output đã ghi; `freeze.mjs check --allow-test-runs` và `freeze_results.py check --hashes-only` không lỗi.
- [ ] Luật sau mốc được ghi; giới hạn tái lập (file chỉ có trên máy Bách, tag image không phải digest) được ghi.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: Chưa tạo.
- Kết quả review: Chưa review.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 08/12/2026 — lập card.
- Ghi chú/tồn đọng: không.
