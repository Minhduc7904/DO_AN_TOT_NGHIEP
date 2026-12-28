# Đề cương báo cáo đồ án v1

> **Task:** `task-05_prepare-thesis-outline-and-references` (tuần 22).
>
> **Trạng thái:** bản nháp, 08/12/2026. Chưa có mẫu LaTeX của trường; khi có mẫu, đổi tên và thứ tự chương theo mẫu, giữ nội dung và nguồn. Báo cáo viết từ đầu bằng LaTeX trong [`docs/thesis/`](../../thesis/README.md).
>
> **Tài liệu liên quan:** [tổng quan hệ thống](../architecture/system-overview-v1.md) (nguồn chính của chương thiết kế), [findings final test](../architecture/final-test-findings-v1.md) (nguồn chính của chương kết quả), [gói `final-results-v1`](../../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md), [literature-matrix-v1](literature-matrix-v1.md), [`references.bib`](../../thesis/references.bib).

## 1. Cách dùng

- Mỗi mục ghi: nội dung chính, tài liệu nguồn trong repo, bảng và hình dùng, giới hạn và sai lệch phải nêu. Khi viết, mở nguồn, viết lại cho người đọc báo cáo; không chép nguyên tài liệu kỹ thuật.
- **Số liệu:** chỉ từ gói `final-results-v1`, qua macro (mục 5; công cụ `docs/thesis/tools/thesis_sources.py` của task-06). Không tính số mới.
- **Câu chữ:**
  - kết quả đăng ký, mô tả và khám phá viết tách nhau, theo [findings](../architecture/final-test-findings-v1.md) mục 1.1;
  - phép kiểm không đạt viết "không đủ bằng chứng để kết luận khác biệt"; không viết "tốt hơn", "ngang", "tương đương";
  - finding khám phá ghi mức bằng chứng (findings mục 1.2).
- **Ký hiệu nguồn:** `findings §6.2 L5` là findings mục 6.2, giới hạn L5. Trong đề cương, mã `L…` (giới hạn), `D…` (sai lệch, findings mục 7) và `F…` (finding khám phá, findings mục 5.1) **luôn là mã của findings**, không phải khóa tài liệu tham khảo; khóa tài liệu tham khảo viết dạng khóa BibTeX (`liu2008isolation`). Trong `references.bib`, khóa của literature-matrix ghi dạng `literature-matrix: L5`.

- **Trọng tâm (đề xuất, [ADR-008](../adr/adr-008-refocus-on-diagnosis-support-v1.md), chờ xác nhận):** hệ thống là công cụ hỗ trợ chẩn đoán, RQ6 là câu hỏi trọng tâm. Kiểm trạng thái ADR trước khi viết. Dòng nào ghi "nếu ADR-008 được chấp nhận" thì bỏ qua khi ADR chưa được chấp nhận. Giả thuyết chính E3 không đạt vẫn phải nêu trong tóm tắt, chương 5 và chương 6.
- **Không viết "giúp người nhanh hơn"**: đồ án chưa đo người nào.

## 2. Đề cương theo chương

### Mở đầu

| Mục | Nội dung chính | Nguồn | Bảng, hình |
| --- | --- | --- | --- |
| Bối cảnh và vấn đề | LMS chạy trên microservice; khi có sự cố, người trực phải tìm service gốc trong metric, trace, log của nhiều service. Nêu bằng chứng việc này tốn công (`zhou2021fault`) và việc truy vết đang được giao dần cho LLM (`xu2025openrca`, `jiang2026krca`) | [khung định hướng v1](../direction/khung-dinh-huong-tong-the-lms-microservice-ai-rca-v1.md), [ADR-002](../adr/adr-002-ai-primary-root-cause-analysis-v1.md) | — |
| Mục tiêu | Testbed LMS có observability, workload bán thực, tiêm lỗi; pipeline phát hiện và RCA kèm evidence; đánh giá có đăng ký trước | [project-scope-v2](../direction/project-scope-v2.md), [ADR-006](../adr/adr-006-trim-project-scope-v1.md), [ADR-007](../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md) | — |
| Câu hỏi nghiên cứu | RQ1 modality, RQ2 graph, RQ3 temporal, RQ4 robustness, RQ5 trade-off, RQ6 đối chứng ngưỡng, baseline, thủ công; ánh xạ sang E1–E8. Nếu ADR-008 được chấp nhận: nêu RQ6 trước và ghi rõ E9 là câu hỏi bổ sung đặt ra sau khi biết kết quả | [research-questions-and-metrics-v2](../direction/research-questions-and-metrics-v2.md) mục 1.1, 3–8 | Bảng RQ → E (vẽ từ tài liệu RQ) |
| Phạm vi | MVP đầy đủ, Target chọn lọc, Stretch không làm; 4 case C2, C3, C4, C6; E6 không làm, E7 không áp dụng; E9 chỉ nêu nếu ADR-008 được chấp nhận và đã chạy | ADR-006, [findings](../architecture/final-test-findings-v1.md) mục 0, §6.5 | — |
| Đóng góp | Testbed và bộ dữ liệu có ground truth kiểm độc lập; engine RCA có evidence; quy trình đánh giá đăng ký trước, freeze, gói kết quả băm | [tổng quan hệ thống](../architecture/system-overview-v1.md), findings | — |
| Cấu trúc báo cáo | Tóm tắt từng chương | Mục 2 của đề cương này | — |

### Chương 1. Cơ sở lý thuyết và nghiên cứu liên quan

| Mục | Nội dung chính | Nguồn trong repo | Trích dẫn (khóa BibTeX) |
| --- | --- | --- | --- |
| 1.1 Microservice, observability | Ba modality metric, trace, log; tracing phân tán; OpenTelemetry | [explanations-v2/02](../explanations-v2/02-basic-concepts.md), [05](../explanations-v2/05-observability.md) | `sigelman2010dapper`, `mace2015pivot`, `opentelemetry`, `prometheus`, `grafanatempo`, `grafanaloki` |
| 1.2 Phát hiện bất thường | Ngưỡng tĩnh, robust z (MAD), Isolation Forest; đánh giá theo khoảng | [literature-matrix-v0](literature-matrix-v0.md) mục 2–4, [analysis blueprint v1](../architecture/analysis-anomaly-rca-blueprint-v1.md) | `chandola2009anomaly`, `rousseeuw1993alternatives`, `liu2008isolation`, `tatbul2018precision`, `lavin2015nab`, `schmidl2022anomaly`, `pedregosa2011scikit` |
| 1.3 Phân tích nguyên nhân gốc | Phương pháp dựa trên graph, nhân quả, đa modality; benchmark và vấn đề đánh giá | literature-matrix-v1 mục 3, [research-defense/01](../explanations-v2/research-defense/01-why-these-two-questions.md), [03](../explanations-v2/research-defense/03-proving-ai-contribution.md) | `wu2020microrca`, `liu2021microhecl`, `lee2023eadro`, `li2021tracerca`, `yu2021microrank`, `yu2023nezha`, `li2022circa`, `ikram2022rcd`, `pham2024baro`, `pham2024howfar`, `pham2025rcaeval`, `fang2025rethinking`, `zhang2025failure` |
| 1.4 AIOps và quản lý sự cố | Tự động hóa chẩn đoán, LLM cho RCA (bối cảnh, không thuộc phạm vi) | literature-matrix-v1 | `yu2024survey`, `chen2024rcacopilot`, `ahmed2023recommending`, `xu2025openrca`, `jha2025itbench`, `meta2024incident`, `jiang2026krca`; công sức chẩn đoán thủ công: `zhou2021fault` |
| 1.5 Mô hình hóa workload | Workload phiên, mô hình mở và đóng, think time, dữ liệu log học tập | [research-defense/02](../explanations-v2/research-defense/02-semi-real-data.md), [workload-design-v1](../architecture/workload-design-v1.md) | `vogele2018wessbas`, `vanhoorn2008generating`, `paxson1995wide`, `schroeder2006open`, `wilson2011think`, `feitelson2015workload`, `milani2022unistudium`, `kuzilek2017oulad`, `kizilcec2013deconstructing`, `k6` |
| 1.6 Thống kê cho so sánh cặp | McNemar, hiệu chỉnh Holm, bootstrap theo tầng | [evaluation-protocol-v1](../architecture/evaluation-protocol-v1.md), [bản đăng ký trước](../architecture/final-test-preregistration-v1.md) mục 1.3, 3 | `mcnemar1947note`, `holm1979simple`, `efron1979bootstrap` |

### Chương 2. Phân tích và thiết kế hệ thống

Nguồn chính: [tổng quan hệ thống](../architecture/system-overview-v1.md); chi tiết theo bảng phiên bản canonical ở mục 8 của tài liệu đó.

| Mục | Nội dung chính | Nguồn | Bảng, hình |
| --- | --- | --- | --- |
| 2.1 Yêu cầu và phạm vi testbed | Nghiệp vụ LMS cần có, vì sao thu gọn (ADR-001, 003, 005, 006) | [project-scope-v2](../direction/project-scope-v2.md), ADR-001–006, [business/](../business/README.md) | — |
| 2.2 Kiến trúc testbed | Luồng dữ liệu tổng thể; 11 runtime, 6 DB, RabbitMQ, MinIO; cạnh gọi, xác thực (ADR-004). Trích `rabbitmq`, `postgresql`, `dockercompose` | system-overview mục 1, 2; [service catalogue v2](../architecture/service-catalogue-and-topology-v2.md), [contracts v2](../architecture/http-and-event-contracts-v2.md), [resilience v2](../architecture/dependency-resilience-policy-v2.md) | H-flow, H-arch (mục 4.3, thiếu) |
| 2.3 Observability | Tín hiệu, Collector, lưu trữ, sampling 100%, dashboard. Trích `opentelemetry`, `prometheus`, `grafanatempo`, `grafanaloki`, `grafana` | system-overview mục 3; [data dictionary v2](../architecture/telemetry-data-dictionary-v2.md) | Bảng thành phần (từ system-overview) |
| 2.4 Workload bán thực | Phát lại phiên Moodle, giảng viên, admin, job; hai profile; tiêu chí độ thực đăng ký trước | system-overview mục 4; workload-design-v1; [criteria v2](../architecture/workload-realism-criteria-v2.md); [realism report v1](../architecture/workload-realism-report-v1.md) | `realism-summary`, `realism-measures` |
| 2.5 Tiêm lỗi và ground truth | C2, C3, C4, C6; lịch lỗi; ground truth từ nhật ký lỗi, kiểm trên telemetry và kiểm độc lập. Trích `toxiproxy` | system-overview mục 5; [fault-pilot-report-v1](../architecture/fault-pilot-report-v1.md); [schema v1](../architecture/telemetry-and-ground-truth-schema-v1.md) mục 8; [ma trận v2](../architecture/data-ownership-and-fault-matrix-v2.md) | T-cases, H-fault-timeline (mục 4.3, thiếu) |
| 2.6 Chỗ thiết kế khác code | Chỉ nêu các lệch ảnh hưởng tới cách đọc kết quả (cửa sổ feature của runner, `workload_parameters`) | system-overview mục 9 | — |

Giới hạn phải nêu (findings §6): L16 (log worker không được đo, cạnh `scheduler → scheduler-worker` không cùng trace), L11 (export trace khác nhau giữa split); ở mục 2.4: L1 và D14 (ngày log của kế hoạch test trùng dữ liệu phát triển), L3 (độ thực chỉ đo cho traffic học viên, kèm giới hạn ở realism report), L4 (ngoại lệ đỉnh tải), L34 (không có profile khỏe chuyên biệt).

### Chương 3. Phương pháp phát hiện và RCA

| Mục | Nội dung chính | Nguồn | Bảng, hình |
| --- | --- | --- | --- |
| 3.1 Feature và chuẩn hóa | Cửa sổ 30 s bước 15 s; robust z theo baseline train; cờ im lặng | system-overview mục 6.1; analysis blueprint v1 | — |
| 3.2 Detector và incident | Bốn detector, fused theo modality; luật incident | system-overview mục 6.2; [detection-validation-report-v1](../architecture/detection-validation-report-v1.md) | Bảng tham số (từ `detector-e1-v1.json`, `incident-e1-v1.json`) |
| 3.3 RCA engine | Điểm A, T, P, E, V; graph; evidence; mechanism; verdict | system-overview mục 6.3; [rca-engine-validation-report-v1](../architecture/rca-engine-validation-report-v1.md); [explanations-v2/16](../explanations-v2/16-week-18-rca-engine-and-m4.md) | Hình pipeline (mục 4.3, thiếu) |
| 3.4 Baseline | Bốn baseline điểm bất thường, `base-manual-auto`, SimpleRCA, BARO; chỗ lệch bài gốc. Trích `rcaeval`, `pham2024baro`, `fang2025rethinking` | system-overview mục 6.4; [rca-baseline-validation-report-v1](../architecture/rca-baseline-validation-report-v1.md) | — |
| 3.5 Chọn cấu hình trên validation | Cấu hình chọn trên validation rồi freeze trước test | ba báo cáo validation | — |

Giới hạn phải nêu: L8 (engine phát triển trên pilot cùng bốn case), L10 (validation nhỏ), L21–L24 (baseline), L36 (bộ ngưỡng tĩnh `loose` có biên hẹp ở C2, C4).

### Chương 4. Thực nghiệm

| Mục | Nội dung chính | Nguồn | Bảng, hình |
| --- | --- | --- | --- |
| 4.1 Bộ bằng chứng E1–E8 | Ánh xạ RQ → E; E6, E7 không làm. Nếu có E9: mục riêng "nghiên cứu bổ sung", nêu ngày đặt câu hỏi và cách đo theo [kế hoạch đo](../architecture/llm-diagnosis-study-protocol-v1.md) | research-questions-and-metrics-v2 mục 1.1; findings mục 0 | Bảng RQ → E |
| 4.2 Dataset | 32 slot: train, validation, test; seed theo split; chia ngày log | [dataset-v1](../architecture/dataset-v1.md); system-overview mục 7.2 | `rca-run-set`, `e1-denominators`, `rca-denominators` |
| 4.3 Thủ tục đánh giá | Metric (Top-k, MRR, báo động giả/giờ, độ trễ), giả thuyết, họ kiểm định, mức tối thiểu | [protocol v1](../architecture/evaluation-protocol-v1.md); bản đăng ký trước | — |
| 4.4 Freeze và tính tái lập | Freeze code, phân tích đã đăng ký, gói kết quả băm; runbook | system-overview mục 7.2; [mốc phát hành](../architecture/system-release-baseline-v1.md); [runbook](../guides/reproducibility-runbook-v1.md) | — |
| 4.5 Môi trường chạy | Máy, phiên bản, thời gian chạy campaign | mốc phát hành; [báo cáo runtime](../architecture/final-test-runtime-report-v1.md) | `stages`, `resources` |

Sai lệch phải nêu: D1–D16 (findings mục 7), L19 (protocol và bản đăng ký chưa được Đức xác nhận).

### Chương 5. Kết quả và thảo luận

Xem mục 3. Thêm hai mục thảo luận theo quyết định ở overview tuần 22:
- **Độ nhạy của thiết kế:** 16 fault run, khác biệt giữa engine và bốn baseline điểm bất thường chỉ nằm ở 4 run C3; mức tối thiểu cặp bất đồng của từng họ (findings §6.2 L6); C6 dễ với mốc xếp hạng hằng (L18). Nguồn: findings mục 0, 2.2, §6.2.
- **Hướng phát triển:** chuyển sang chương 6.

- **Kết quả bổ sung E9 (chỉ khi đã chạy):** mục riêng sau RQ6, không trộn vào ba tầng của RQ6. Số của E9 không nằm trong gói `final-results-v1`, nên cần nguồn macro riêng trước khi viết.

### Chương 6. Kết luận và hướng phát triển

| Mục | Nội dung chính | Nguồn |
| --- | --- | --- |
| 6.1 Kết luận | Trả lời RQ1–RQ6 ở mức tầng đăng ký, kèm mức bằng chứng | findings mục 0, 3 |
| 6.2 Hạn chế | Tóm tắt findings mục 6 theo nhóm: dữ liệu, thiết kế đánh giá, baseline, đo lường, phạm vi | findings §6.1–§6.5 |
| 6.3 Hướng phát triển | Nhiều case hơn và run độc lập để kiểm định có lực; case nhiều tín hiệu thay cho C3; người đánh giá thật (E7); LLM chẩn đoán có và không có báo cáo của engine (E9, nếu chưa chạy); nối async bằng `message_id`; log của worker; các mục Target, Stretch chưa làm | findings §6, F1, F3, L15, L16, L20; ADR-006 |

### Phụ lục

| Phụ lục | Nội dung | Nguồn |
| --- | --- | --- |
| A. Kết quả theo run | Bảng chi tiết từng run | `e1-per-run`, `rca-per-run`, `e4-per-run`, `realism-per-run` |
| B. Case study C6 (E8) | Chuỗi evidence của engine so với `base-manual-auto` | [case study C6](../architecture/final-test-case-study-c6-v1.md); `case-study-c6/out/timeline.svg`, `windows.md` |
| C. Phân tích lỗi | C3; C2, C4, C6 | [error analysis C3](../architecture/final-test-error-analysis-c3-v1.md), [C2, C4, C6](../architecture/final-test-error-analysis-c2-c4-c6-v1.md); `c3-tables.md`, `c246-tables.md` |
| D. Runtime | Thời gian và tài nguyên | báo cáo runtime; bảng `runtime/summary/tables/` |
| E. Tái lập và demo | Cách kiểm gói kết quả, dựng hệ thống, kịch bản demo | runbook, mốc phát hành, [kịch bản demo](../guides/demo-script-v1.md) |
| F. Sai lệch và giới hạn đầy đủ | D1–D16, L1–L36 | findings mục 6, 7 |

## 3. Chương kết quả theo RQ

Mỗi RQ ba tầng như overview tuần 22 (tầng cơ chế đọc kèm L29: một số giá trị trung gian của error analysis không lấy được): **đăng ký** (phép kiểm của bản đăng ký, chỉ câu chữ "đạt" hoặc "không đủ bằng chứng để kết luận khác biệt"), **mô tả** (theo case, delta, không kết luận), **cơ chế** (finding khám phá, ghi mức bằng chứng). Nguồn câu trả lời: findings mục 3.

| RQ | Tầng đăng ký | Tầng mô tả | Tầng cơ chế | Giới hạn, sai lệch (mã của findings) | Bảng, hình |
| --- | --- | --- | --- | --- | --- |
| RQ1 modality | E5 `e5-evidence-m`, `e5-evidence-mt`: không đủ bằng chứng để kết luận khác biệt | E3 `rq4-drop-t`, `rq4-drop-l` (delta end-to-end, họ `e3-telemetry`) | F2; F6 (run C4 trượt ở `drop-t`, `drop-l` do detector và luật gộp incident). Findings mục 3 đoạn RQ1 ghi "F2, F4" nhưng nội dung mô tả là F6; khi viết, trích F6 | L6, L13, L14, L16 | `e5-family`, `e3-deltas-rca-engine`, `e5-delta-top1`, `e5-delta-mrr` |
| RQ2 graph | E5 `e5-no-graph`: không đủ bằng chứng để kết luận khác biệt | Trượt cả 4 run C3, không đổi ở C2, C4, C6 | F2 (P giữ biên của `ai` ở C3), F13 (P của C6 ở validation) | L6, L9, L16; D9 (bản đăng ký tóm tắt sai báo cáo validation về C3) | `e5-family`, `e2-per-case`, `e3-e5-per-case`, `e5-delta-top1`, `e5-delta-mrr` |
| RQ3 temporal | E5 `e5-no-temporal`: không đủ bằng chứng để kết luận khác biệt | Không đổi run nào | — | L6; không đổi trên 16 run không có nghĩa T vô ích (findings mục 3) | `e5-family`, `e5-delta-top1`, `e5-delta-mrr` |
| RQ4 robustness | E3 họ `e3-engine-vs-manual` (`keep10`, `drop-t`): không đủ bằng chứng để kết luận khác biệt | Delta của từng phương pháp ở 6 điều kiện; `drop-m` nằm ngoài ánh xạ RQ1, đọc ở đây | F3, F4, F6, F7, F8, F9, F10 | L5, L6, L12 (output E3 trên pilot C2 đã xem trước khi đăng ký), L14, L15; D1 (chạy bù `e3-remaining`), D12 (ΔMRR của SimpleRCA) | `e3-family`, `e3-deltas-rca-engine`, `e3-deltas-base-manual-auto`, `e3-deltas-simplerca`, `e3-deltas-baro`, `e3-remaining`, `e3-e5-detection`, `e3-e5-per-case`, `e3-delta-top1`, `e3-delta-mrr` |
| RQ5 trade-off | Không có phép kiểm (mô tả) | Thời gian bước RCA, modality đọc, trường giải thích | — | L25 (máy dùng chung), L26 (ranh giới I/O khác nhau, `T_engine` và `T_base` không so trực tiếp), L27 (đếm tham số), L28 (cột giải thích chỉ đếm trường có mặt), L35 (overhead instrumentation chưa đo); D2, D3, D4 | `tradeoff`, `rca-steps`, `per-incident` |
| RQ6 đối chứng | E2 họ `e2-main`: đạt với SimpleRCA, BARO; không đủ bằng chứng để kết luận khác biệt với ngưỡng tĩnh, Max anomaly. E1 chỉ mô tả | E1 theo case (kể cả `e5-detector-robust-z` cho phần phát hiện); E2 theo case, conditional; E4 chi phí; ổn định giữa lần lặp | F1, F5, F11, F12 | L1 và D14, L5, L6, L7, L8, L9 (4 cặp bất đồng ở C3 đến từ luật quy về chủ sở hữu, không phải năng lực riêng của engine), L17, L18, L20, L21, L22, L23, L24, L34, L36; D2 (thời gian E4), D12 (MRR của SimpleRCA trong `e2-main`) | `e1-healthy`, `e1-pooled`, `e1-delay`, `e1-per-case`, `e2-main`, `e2-methods`, `e2-per-case`, `e2-conditional`, `e2-descriptive`, `e4-manual-cost`, `e4-engine-evidence`, `e2-top1`, `e2-mrr`, `e1-delay.svg`, `e1-false-alarms.svg` |
| E8 (case study) | Chỉ mô tả | Case study C6 | — | L33 (một run), L18 (mốc hằng cũng đúng ở C6), L26, L28 (theo findings mục 6.6) | `timeline.svg`, `windows.md` |

**Câu dễ viết sai nhất ở RQ6:** engine so với `base-manual-auto` ở điều kiện đầy đủ có b = c = 0 (bảng `e2-descriptive`): không có cặp bất đồng nào nên không có dữ liệu để phân biệt hai phương pháp. Câu này **không** có nghĩa là hai phương pháp "ngang" nhau (findings mục 2.2).

## 4. Danh mục bảng và hình

### 4.1. Có trong gói

Đường dẫn tính từ `aiops-platform/training/evaluations/final-test-v1/`. Cột "Báo cáo nguồn" là tài liệu đã nhúng bảng đó. Marker nhúng khác nhau theo nguồn: `<!-- table:<tên> -->` cho `report/out` (`report/render.py`), `runtime-table:` cho bảng runtime (`runtime/summarize.py`), `c3-table:` và `c246-table:` cho error analysis, `<!-- windows.md -->` cho case study C6.

| Mã | File trong gói | Báo cáo nguồn | Dùng ở chương |
| --- | --- | --- | --- |
| T-e1-healthy | `report/out/tables/e1-healthy.md` | [phát hiện](../architecture/final-test-detection-report-v1.md) | 5 (RQ6) |
| T-e1-pooled | `report/out/tables/e1-pooled.md` | phát hiện | 5 (RQ6) |
| T-e1-delay | `report/out/tables/e1-delay.md` | phát hiện | 5 (RQ6) |
| T-e1-per-case | `report/out/tables/e1-per-case.md` | phát hiện | 5 (RQ6) |
| T-e1-per-run | `report/out/tables/e1-per-run.md` | phát hiện | Phụ lục A |
| T-e1-denominators | `report/out/tables/e1-denominators.md` | phát hiện | 4.2 |
| T-e2-main | `report/out/tables/e2-main.md` | [RCA](../architecture/final-test-rca-report-v1.md) | 5 (RQ6) |
| T-e2-methods | `report/out/tables/e2-methods.md` | RCA | 5 (RQ6) |
| T-e2-per-case | `report/out/tables/e2-per-case.md` | RCA | 5 (RQ2, RQ6) |
| T-e2-conditional | `report/out/tables/e2-conditional.md` | RCA | 5 (RQ6) |
| T-e2-descriptive | `report/out/tables/e2-descriptive.md` | RCA | 5 (RQ6) |
| T-rca-run-set | `report/out/tables/rca-run-set.md` | RCA | 4.2 |
| T-rca-denominators | `report/out/tables/rca-denominators.md` | RCA | 4.2 |
| T-rca-per-run | `report/out/tables/rca-per-run.md` | RCA | Phụ lục A |
| T-e4-manual-cost | `report/out/tables/e4-manual-cost.md` | RCA | 5 (RQ6) |
| T-e4-engine-evidence | `report/out/tables/e4-engine-evidence.md` | RCA | 5 (RQ6) |
| T-e4-per-run | `report/out/tables/e4-per-run.md` | RCA | Phụ lục A |
| T-e3-family | `report/out/tables/e3-family.md` | [robustness và ablation](../architecture/final-test-robustness-ablation-report-v1.md) | 5 (RQ4) |
| T-e3-deltas-rca-engine | `report/out/tables/e3-deltas-rca-engine.md` | robustness | 5 (RQ1, RQ4) |
| T-e3-deltas-base-manual-auto | `report/out/tables/e3-deltas-base-manual-auto.md` | robustness | 5 (RQ4) |
| T-e3-deltas-simplerca | `report/out/tables/e3-deltas-simplerca.md` | robustness | 5 (RQ4) |
| T-e3-deltas-baro | `report/out/tables/e3-deltas-baro.md` | robustness | 5 (RQ4) |
| T-e3-remaining | `report/out/tables/e3-remaining.md` | robustness | 5 (RQ4) |
| T-e3-e5-detection | `report/out/tables/e3-e5-detection.md` | robustness | 5 (RQ4) |
| T-e3-e5-per-case | `report/out/tables/e3-e5-per-case.md` | robustness | 5 (RQ2, RQ4) |
| T-e5-family | `report/out/tables/e5-family.md` | robustness | 5 (RQ1–RQ3) |
| T-realism-summary | `report/out/tables/realism-summary.md` | phát hiện mục 4 | 2.4 |
| T-realism-measures | `report/out/tables/realism-measures.md` | phát hiện mục 4 | 2.4 |
| T-realism-per-run | `report/out/tables/realism-per-run.md` | phát hiện mục 4 | Phụ lục A |
| T-tradeoff | `runtime/summary/tables/tradeoff.md` | [runtime](../architecture/final-test-runtime-report-v1.md) | 5 (RQ5) |
| T-rca-steps | `runtime/summary/tables/rca-steps.md` | runtime | 5 (RQ5) |
| T-per-incident | `runtime/summary/tables/per-incident.md` | runtime | Phụ lục D |
| T-stages | `runtime/summary/tables/stages.md` | runtime | 4.5 |
| T-resources | `runtime/summary/tables/resources.md` | runtime | 4.5 |
| T-e4-time | `runtime/summary/tables/e4-time.md` | runtime | Phụ lục D |
| T-export | `runtime/summary/tables/export.md` | runtime | Phụ lục D |
| T-sizes | `runtime/summary/tables/sizes.md` | runtime | Phụ lục D |
| T-stability | `runtime/summary/tables/stability.md` | runtime | Phụ lục D |
| T-c3 | `error-analysis/out/c3-tables.md` (8 bảng con: `delay`, `ai-evidence`, `async-edge`, `engine-full`, `engine-variants`, `manual`, `simplerca`, `baro`) | [error analysis C3](../architecture/final-test-error-analysis-c3-v1.md) | Phụ lục C; `delay` cho F5, `async-edge` và `engine-variants` cho F2, F3 |
| T-c246 | `error-analysis/out/c246-tables.md` (14 bảng con, ví dụ `c4r2-incidents`, `dropm-detection`, `dropm-engine`, `manual-c6`, `simplerca-noise`, `validation-p`) | [error analysis C2, C4, C6](../architecture/final-test-error-analysis-c2-c4-c6-v1.md) | Phụ lục C; `c4r2-*` cho F6, `dropm-*` cho F8, F9, `simplerca-noise` cho F12 |
| T-c6-windows | `case-study-c6/out/windows.md` | [case study C6](../architecture/final-test-case-study-c6-v1.md) | Phụ lục B |
| H-e1-delay | `report/out/figures/e1-delay.svg` | phát hiện | 5 (RQ6) |
| H-e1-false-alarms | `report/out/figures/e1-false-alarms.svg` | phát hiện | 5 (RQ6) |
| H-e2-top1 | `report/out/figures/e2-top1.svg` | RCA | 5 (RQ6) |
| H-e2-mrr | `report/out/figures/e2-mrr.svg` | RCA | 5 (RQ6) |
| H-e3-delta-top1 | `report/out/figures/e3-delta-top1.svg` | robustness | 5 (RQ4) |
| H-e3-delta-mrr | `report/out/figures/e3-delta-mrr.svg` | robustness | 5 (RQ4) |
| H-e5-delta-top1 | `report/out/figures/e5-delta-top1.svg` | robustness | 5 (RQ1–RQ3) |
| H-e5-delta-mrr | `report/out/figures/e5-delta-mrr.svg` | robustness | 5 (RQ1–RQ3) |
| H-c6-timeline | `case-study-c6/out/timeline.svg` | case study C6 | Phụ lục B |

### 4.2. Cách đưa vào LaTeX

Đã làm ở task-01 tuần 23 (cách dùng và luật ở [README `docs/thesis/`](../../thesis/README.md), mục Bảng và hình sinh từ gói):

- **Hình SVG:** `thesis_sources.py figures` đổi 9 hình sang PDF (báo cáo) và PNG (slide) bằng `rsvg-convert`, ở `docs/thesis/generated/figures/`. Không vẽ lại, không đổi số. `figures.json` ghi sha256 của SVG nguồn và của file ra; `check` so với gói và với file đã commit.
- **Bảng Markdown:** `thesis_sources.py build` đổi mọi bảng của mục 4.1 sang `docs/thesis/generated/tables/<tên>.tex` (61 bảng từ 41 file; `T-c3`, `T-c246` tách theo bảng con), đọc file trong gói, không gõ tay. Chú thích "Nguồn: …" và các ghi chú khác thành danh sách dưới bảng; tiêu đề thành caption, nhãn `tab:<tên>`. Bảng rộng (ví dụ `e2-methods`) in ngang trang hoặc chữ nhỏ hơn, bộ sinh tự chọn theo ước tính bề rộng. `check` so bảng đã commit với bảng sinh lại.

### 4.3. Thiếu trong gói

Báo cáo cần nhưng gói chưa có. Không cái nào cần tính số mới.

| Mã | Nội dung | Cách có |
| --- | --- | --- |
| H-arch | Kiến trúc testbed | Vẽ từ sơ đồ Mermaid ở system-overview mục 2.2 (cần `mmdc` hoặc vẽ lại bằng TikZ) |
| H-flow | Luồng dữ liệu từ testbed tới đánh giá | Vẽ từ sơ đồ Mermaid ở system-overview mục 1 |
| H-pipeline | Pipeline phân tích và RCA engine | Vẽ theo system-overview mục 6 |
| H-fault-timeline | Dòng thời gian một run: warm-up, lỗi, recovery | Vẽ từ tham số `fault-manifest-v2.json` (không phải số kết quả) |
| T-rq-e | Ánh xạ RQ → E1–E8 | Chép từ research-questions-and-metrics-v2 mục 1.1 |
| T-params | Tham số detector, incident, engine | Chép từ config đã freeze (`detector-e1-v1.json`, `incident-e1-v1.json`, `rca-engine-v1.json`) |
| T-cases | Bốn case và cơ chế lỗi | Chép từ system-overview mục 5.1 |

## 5. Số liệu dùng trong văn bản (nguồn của macro)

Mỗi dòng là một macro của `docs/thesis/generated/numbers.tex`, do `docs/thesis/tools/thesis_sources.py build` sinh từ bảng này (cách dùng ở [README của `docs/thesis/`](../../thesis/README.md)). Bảng này là danh sách canonical: thêm macro thì thêm dòng ở đây rồi chạy `build`.

- **Tên macro:** chỉ gồm chữ cái.
- **File:** tính từ `aiops-platform/training/evaluations/final-test-v1/` và phải có trong manifest của gói. File có `*` (ví dụ `sanity/realism/*.json`) là mọi file khớp, gộp giá trị của mọi file. `—` là số suy ra từ macro khác.
- **Trường JSON:** đường dẫn viết bằng dấu chấm. `*` là mọi giá trị của dict hoặc mọi phần tử của danh sách; `tên[*]` là mọi phần tử của danh sách `tên`. Với số suy ra, cột này ghi công thức `\A − \B` hoặc `\A + \B` theo hai macro ở dòng trước, dùng giá trị gốc chưa làm tròn.
- **Công thức** (các phần cách nhau bởi dấu phẩy; phần lạ thì công cụ báo lỗi):
  - `—`: số nguyên in nguyên;
  - phép gộp, bắt buộc khi trường hay file có `*`: `min`, `max`, `đếm true`, `số phần tử`;
  - `làm tròn N chữ số`; `có dấu` là in cả `+` cho số dương như findings (+0,442);
  - `p`: định dạng p của bảng trong gói (4 chữ số; dưới 0,0001 in `<0,0001`; làm tròn ra đúng 0,0500 mà p khác 0,05 thì in 6 chữ số).

Định dạng dùng chính `report/ftreport/fmt.py` của gói (hàm sinh bảng của `report/out/tables/`), nên số trong văn bản in giống số trong các bảng đó: dấu phẩy thập phân (0,0156), f-string Python (giá trị nằm đúng giữa làm tròn về số chẵn, ví dụ 0,0625 in 0,062), số âm dùng dấu U+2212. Trong `numbers.tex`, dấu phẩy viết `{,}`, dấu trừ và `<` viết `\ensuremath{…}`, để macro dùng được cả trong math mode.

Đây là danh sách cho các số chắc chắn xuất hiện trong chương kết quả; thêm macro khi viết, theo cùng luật. Các macro `\EOne…` (trừ `\EOneIforest…`) là số của detector `fused`; detector khác cần macro riêng, tên ghi rõ detector.

| Macro | File trong gói | Trường JSON | Công thức |
| --- | --- | --- | --- |
| `\EOneDetected` | `e1/fused.json` | `summary.detection_delay.count` | — |
| `\EOneMissed` | `e1/fused.json` | `summary.detection_delay.fn` | — |
| `\EOneDelayMedian` | `e1/fused.json` | `summary.detection_delay.median_seconds` | làm tròn 1 chữ số |
| `\EOneDelayCSixMin` | `e1/fused.json` | `summary.detection_delay.by_case.C6.values_seconds` | min, làm tròn 1 chữ số |
| `\EOneDelayCSixMax` | `e1/fused.json` | `summary.detection_delay.by_case.C6.values_seconds` | max, làm tròn 1 chữ số |
| `\EOneDelayCThreeMin` | `e1/fused.json` | `summary.detection_delay.by_case.C3.values_seconds` | min, làm tròn 1 chữ số |
| `\EOneDelayCThreeMax` | `e1/fused.json` | `summary.detection_delay.by_case.C3.values_seconds` | max, làm tròn 1 chữ số |
| `\EOneHealthyRuns` | `e1/fused.json` | `summary.healthy.n_runs` | — |
| `\EOneHealthyHours` | `e1/fused.json` | `summary.healthy.hours` | làm tròn 2 chữ số |
| `\EOneHealthyFp` | `e1/fused.json` | `summary.healthy.fp_incidents` | — |
| `\ETwoEngineTopOneHits` | `rca/rq4-full/rca-engine.json` | `summary.end_to_end.top1_hits` | — |
| `\ETwoManualTopOneHits` | `rca/rq4-full/base-manual-auto.json` | `summary.end_to_end.top1_hits` | — |
| `\ETwoStaticTopOneHits` | `rca/rq4-full/static-threshold.json` | `summary.end_to_end.top1_hits` | — |
| `\ETwoMaxTopOneHits` | `rca/rq4-full/max-anomaly.json` | `summary.end_to_end.top1_hits` | — |
| `\ETwoSimpleTopOneHits` | `rca/rq4-full/simplerca.json` | `summary.end_to_end.top1_hits` | — |
| `\ETwoBaroTopOneHits` | `rca/rq4-full/baro.json` | `summary.end_to_end.top1_hits` | — |
| `\ETwoFaultRuns` | `rca/rq4-full/rca-engine.json` | `summary.end_to_end.n` | — |
| `\ETwoStaticCThreeHits` | `rca/rq4-full/static-threshold.json` | `summary.per_case.C3.end_to_end.top1_hits` | — |
| `\ETwoSimpleB` | `compare/e2-main.json` | `comparisons.rq4-full-simplerca.primary_only_top1` | — |
| `\ETwoSimpleC` | `compare/e2-main.json` | `comparisons.rq4-full-simplerca.other_only_top1` | — |
| `\ETwoSimplePHolm` | `compare/e2-main.json` | `comparisons.rq4-full-simplerca.mcnemar_p_holm` | p |
| `\ETwoBaroB` | `compare/e2-main.json` | `comparisons.rq4-full-baro.primary_only_top1` | — |
| `\ETwoBaroPHolm` | `compare/e2-main.json` | `comparisons.rq4-full-baro.mcnemar_p_holm` | p |
| `\ETwoStaticB` | `compare/e2-main.json` | `comparisons.rq4-full-static-threshold.primary_only_top1` | — |
| `\ETwoStaticPHolm` | `compare/e2-main.json` | `comparisons.rq4-full-static-threshold.mcnemar_p_holm` | p |
| `\ETwoMaxB` | `compare/e2-main.json` | `comparisons.rq4-full-max-anomaly.primary_only_top1` | — |
| `\ETwoMaxPHolm` | `compare/e2-main.json` | `comparisons.rq4-full-max-anomaly.mcnemar_p_holm` | p |
| `\ETwoSimpleMrrDiff` | `compare/e2-main.json` | `comparisons.rq4-full-simplerca.mrr_difference.point` | làm tròn 3 chữ số, có dấu |
| `\EThreeKeepTenB` | `compare/e3-family.json` | `hypotheses.e3-trace-keep10.primary_only_top1` | — |
| `\EThreeKeepTenC` | `compare/e3-family.json` | `hypotheses.e3-trace-keep10.other_only_top1` | — |
| `\EThreeKeepTenPHolm` | `compare/e3-family.json` | `hypotheses.e3-trace-keep10.mcnemar_p_holm` | p |
| `\EThreeDropTB` | `compare/e3-family.json` | `hypotheses.e3-drop-t.primary_only_top1` | — |
| `\EThreeDropTPHolm` | `compare/e3-family.json` | `hypotheses.e3-drop-t.mcnemar_p_holm` | p |
| `\EFiveNoGraphB` | `compare/e5.json` | `conditions.e5-no-graph.reference_only_top1` | — |
| `\EFiveNoGraphPHolm` | `compare/e5.json` | `conditions.e5-no-graph.mcnemar_p_holm` | p |
| `\EFiveEvidenceMB` | `compare/e5.json` | `conditions.e5-evidence-m.reference_only_top1` | — |
| `\EFiveNoTemporalB` | `compare/e5.json` | `conditions.e5-no-temporal.reference_only_top1` | — |
| `\ETwoStaticC` | `compare/e2-main.json` | `comparisons.rq4-full-static-threshold.other_only_top1` | — |
| `\ETwoMaxC` | `compare/e2-main.json` | `comparisons.rq4-full-max-anomaly.other_only_top1` | — |
| `\ETwoBaroC` | `compare/e2-main.json` | `comparisons.rq4-full-baro.other_only_top1` | — |
| `\ETwoSimplePRaw` | `compare/e2-main.json` | `comparisons.rq4-full-simplerca.mcnemar_p` | p |
| `\ETwoStaticPRaw` | `compare/e2-main.json` | `comparisons.rq4-full-static-threshold.mcnemar_p` | p |
| `\ETwoSimpleMrrDiffLow` | `compare/e2-main.json` | `comparisons.rq4-full-simplerca.mrr_difference.ci_low` | làm tròn 3 chữ số, có dấu |
| `\ETwoSimpleMrrDiffHigh` | `compare/e2-main.json` | `comparisons.rq4-full-simplerca.mrr_difference.ci_high` | làm tròn 3 chữ số, có dấu |
| `\EThreeDropTC` | `compare/e3-family.json` | `hypotheses.e3-drop-t.other_only_top1` | — |
| `\EThreeKeepTenMrrDiff` | `compare/e3-family.json` | `hypotheses.e3-trace-keep10.mrr_difference.point` | làm tròn 3 chữ số, có dấu |
| `\EThreeKeepTenMrrDiffLow` | `compare/e3-family.json` | `hypotheses.e3-trace-keep10.mrr_difference.ci_low` | làm tròn 3 chữ số, có dấu |
| `\EThreeKeepTenMrrDiffHigh` | `compare/e3-family.json` | `hypotheses.e3-trace-keep10.mrr_difference.ci_high` | làm tròn 3 chữ số, có dấu |
| `\EThreeDropTMrrDiff` | `compare/e3-family.json` | `hypotheses.e3-drop-t.mrr_difference.point` | làm tròn 3 chữ số, có dấu |
| `\EThreeDropTMrrDiffLow` | `compare/e3-family.json` | `hypotheses.e3-drop-t.mrr_difference.ci_low` | làm tròn 3 chữ số, có dấu |
| `\EThreeDropTMrrDiffHigh` | `compare/e3-family.json` | `hypotheses.e3-drop-t.mrr_difference.ci_high` | làm tròn 3 chữ số, có dấu |
| `\EFiveNoGraphC` | `compare/e5.json` | `conditions.e5-no-graph.variant_only_top1` | — |
| `\EFiveNoGraphPRaw` | `compare/e5.json` | `conditions.e5-no-graph.mcnemar_p` | p |
| `\EFourEngineEvidenceMin` | `compare/e4-engine.json` | `runs[*].evidence_top1` | min |
| `\EFourEngineEvidenceMax` | `compare/e4-engine.json` | `runs[*].evidence_top1` | max |
| `\EOneIforestFpPerHour` | `e1/iforest.json` | `summary.false_alarm_rate.per_hour` | làm tròn 3 chữ số |
| `\ETwoSimpleTopOneMisses` | — | `\ETwoFaultRuns − \ETwoSimpleTopOneHits` | — |
| `\EFourManualArtifactsMin` | `rca/rq4-full/base-manual-auto.json` | `summary.diagnosis_cost.*.artifacts_to_conclusion_correct.min` | min |
| `\EFourManualArtifactsMax` | `rca/rq4-full/base-manual-auto.json` | `summary.diagnosis_cost.*.artifacts_to_conclusion_correct.max` | max |
| `\EFourManualCorrectAtMin` | `rca/rq4-full/base-manual-auto.json` | `summary.diagnosis_cost.*.correct_at_artifact.min` | min |
| `\EFourManualCorrectAtMax` | `rca/rq4-full/base-manual-auto.json` | `summary.diagnosis_cost.*.correct_at_artifact.max` | max |
| `\EFourTEngineMedian` | `runtime/summary/summary.json` | `e4.rca-engine.median_of_repeats.all.median` | làm tròn 2 chữ số |
| `\EFourTEngineMin` | `runtime/summary/summary.json` | `e4.rca-engine.median_of_repeats.all.min` | làm tròn 2 chữ số |
| `\EFourTEngineMax` | `runtime/summary/summary.json` | `e4.rca-engine.median_of_repeats.all.max` | làm tròn 2 chữ số |
| `\EFourTBaseMedian` | `runtime/summary/summary.json` | `e4.base-manual-auto.median_of_repeats.all.median` | làm tròn 2 chữ số |
| `\EFourTBaseMin` | `runtime/summary/summary.json` | `e4.base-manual-auto.median_of_repeats.all.min` | làm tròn 2 chữ số |
| `\EFourTBaseMax` | `runtime/summary/summary.json` | `e4.base-manual-auto.median_of_repeats.all.max` | làm tròn 2 chữ số |
| `\RFiveEngineStepMedian` | `runtime/summary/summary.json` | `metrics.rca_step:rca-engine.median` | làm tròn 2 chữ số |
| `\RFiveBaseStepMedian` | `runtime/summary/summary.json` | `metrics.rca_step:base-manual-auto.median` | làm tròn 2 chữ số |
| `\RFiveBaroStepMedian` | `runtime/summary/summary.json` | `metrics.rca_step:baro.median` | làm tròn 1 chữ số |
| `\RealismRuns` | `sanity/realism/*.json` | `sources.*.passed` | số phần tử |
| `\RealismVOnePassed` | `sanity/realism/*.json` | `sources.*.passed` | đếm true |
| `\RealismVTwoPassed` | `sanity/realism/*.json` | `sources.*.v2.passed` | đếm true |

Task-06 đã thêm: số artifact `base-manual-auto` mở (E4), thời gian `T_engine`, `T_base` (E4, cùng nguồn với bảng `e4-time`), thời gian bước RCA trung vị mỗi run có incident của engine, `base-manual-auto`, BARO (RQ5, cùng ranh giới I/O; findings mục 3), độ thực workload (bảng `realism-summary`) và một số suy ra (số run SimpleRCA trượt Top-1).

Chưa đặt macro, lúc viết xác định trường:
- các số runtime khác của RQ5: báo cáo runtime đo theo nhiều ranh giới (mỗi run, mỗi incident; L26), chọn đúng ranh giới khi viết;
- Top-1 theo điều kiện E3 và các delta còn lại: bảng `e3-deltas-*`.

## 6. Danh mục trích dẫn

[`docs/thesis/references.bib`](../../thesis/references.bib): 60 mục, sinh từ metadata chính thức ngày 08/12/2026, thêm 2 mục ngày 28/12/2026 (Crossref theo DOI, DataCite cho bộ log Moodle, arXiv API, trang dự án hoặc nhà xuất bản). Cách sinh lại và lệnh kiểm ở [README của thư mục](../../thesis/README.md).

- 43 mục phủ đủ 44 khóa của [literature-matrix-v1](literature-matrix-v1.md) (L1–L12 và khóa `L-…`; L8 và `L-Eadro` là cùng một bài), giữ khóa cũ ở dòng chú thích. Bốn bài trước đây chỉ có link GitHub (TraceRCA, MicroRank, Nezha, CIRCA) nay có DOI, tìm theo đúng tiêu đề trên Crossref. OpenRCA, trước đây ghi "chưa xác minh", nay lấy trích dẫn từ README chính thức.
- 4 mục phương pháp: McNemar, Holm, bootstrap (Efron), thư viện scikit-learn.
- Phần mềm (11 mục): OpenTelemetry, Prometheus, Tempo, Loki, Grafana, k6, Toxiproxy, RabbitMQ, PostgreSQL, Docker Compose, RCAEval; phiên bản theo mốc phát hành.
- **Còn phần chưa kiểm (6 mục, `note` bắt đầu bằng `chưa kiểm`):** tác giả của NASA-TLX (Hart, Staveland) và SUS (Brooke), vì Crossref không có trường tác giả và literature-matrix lấy từ trang tổng quan; Holm 1979 (không có DOI, JSTOR chặn truy cập tự động); Wilson (năm suy từ đường dẫn); số trang của Schroeder 2006; nơi đăng NeurIPS của Tatbul 2018.
- **Luật năm:** bài có số tập lấy năm của bản in, ghi năm bản online vào `note`. Hai mục bị ảnh hưởng: WESSBAS (bản in 2018, online 2016) và khảo sát của Zhang và cs. (bản in 2026, online 2025; khóa vẫn là `zhang2025failure`). Fang và cs.: Crossref ghi 2026 (vol. 3, FSE); repo gọi Fang2025 theo bản arXiv.
- Chưa dùng ở đề cương nhưng giữ trong `.bib` để không mất nguồn đã kiểm: NASA-TLX, SUS, LogAssist (đánh giá với người dùng; E7 không áp dụng) và UXAgent, AgentA/B, SimGym, LLMNondet (LLM đóng vai người dùng).
- **Tồn đọng cho lúc biên dịch:** style BibTeX và biblatex chuẩn in trường `note`, nên dòng "Đã kiểm: …" sẽ hiện trong danh mục tham khảo; cần đổi sang trường không in (ví dụ `annote`) hoặc lọc khi biên dịch. Tiêu đề chưa bọc `{}` cho từ viết tắt (BARO, RCA, LLM) nên style có thể hạ chữ thường; `version`, `url`, `eid` bị BibTeX cổ điển bỏ qua; chữ `ı` trong "Atıl" cần gói hỗ trợ khi dùng pdflatex. Quyết khi có mẫu (tuần viết). Task-06 chỉ kiểm cú pháp, khóa và trường bắt buộc bằng parser thư viện chuẩn (`thesis_sources.py check`), chưa biên dịch thật.
