# research-defense: chuẩn bị cho hai điểm quyết định phản biện

> **Thư mục này giải thích gì:** hai câu hội đồng chắc chắn hỏi là "AI/RCA đóng góp gì?" và "dữ liệu có thật không?". Thư mục gom phần nghiên cứu làm nền (bài báo, dữ liệu công khai), cách đồ án trả lời, kết quả thật, và câu trả lời mẫu.
>
> **Nguồn gốc:** kết quả ở [`final-test-findings-v1`](../../architecture/final-test-findings-v1.md); quyết định ở [ADR-007](../../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md); kế hoạch ở [plan-v0.4](../../plan/plan-v0.4-24-weeks.md); danh mục tài liệu chuẩn ở [literature-matrix-v1](../../plan/literature-matrix-v1.md). Khi ghi chú ở đây khác tài liệu gốc thì tài liệu gốc đúng.
>
> **Trạng thái:** nghiên cứu ngày 17/11/2026, kết quả ngày 07/12/2026. Soát lại 28/12/2026: cả bộ đã viết lại theo kết quả thật.

## Đọc theo thứ tự

| # | File | Đọc để biết |
| --- | --- | --- |
| 1 | [01-why-these-two-questions.md](01-why-these-two-questions.md) | Giảng viên góp ý gì, vì sao hai câu này quyết định, và chúng liên quan nhau thế nào |
| 2 | [02-semi-real-data.md](02-semi-real-data.md) | Traffic bán thực: lấy từ đâu, phát lại thế nào, đo độ giống thật ra sao |
| 3 | [03-proving-ai-contribution.md](03-proving-ai-contribution.md) | E1–E8: kỳ vọng, kết quả, lập luận nào đứng được và lập luận nào phải bỏ |
| 4 | [04-defense-qa.md](04-defense-qa.md) | 20 câu hội đồng dễ hỏi và gợi ý trả lời |
| 5 | [references.md](references.md) | Trích dẫn đầy đủ và các điểm dễ trích sai |
| — | [papers/](papers/README.md) | Bản PDF. Bản có giấy phép mở nằm trong Git; bản còn lại ở `papers/local-only/`, tải lại bằng `papers/fetch-papers.sh` |

Chỉ có 15 phút thì đọc file 04.

## Một trang tóm tắt

**Hai câu hỏi liên quan nhau.** Traffic đơn giản làm các phương pháp trông giỏi hơn thực tế (Fang và cs. 2025, `[L-Fang2025]`, https://arxiv.org/abs/2510.04711). Vì vậy muốn phép thử AI đáng tin thì dữ liệu phải giống thật.

**Dữ liệu.** Học viên là **phiên thật** phát lại từ log Moodle Unistudium 2022 (`[L-Unistudium]`, https://zenodo.org/records/13763175). Giảng viên, admin, job lịch là mô phỏng. So với phần log giữ kín: 21/22 run test đạt tiêu chí v2 đăng ký trước, 0/22 đạt ngưỡng cố định v1. Báo cả hai số.

**AI.** Trên 16 run lỗi của bốn case:

- phát hiện 16/16, không báo nhầm trên 6 run khỏe; bốn detector đều như vậy nên không phân biệt được chúng;
- engine đúng Top-1 16/16, đạt so với SimpleRCA và BARO (cùng 7/16);
- không đủ bằng chứng để kết luận khác biệt với ngưỡng tĩnh, Max anomaly (12/16) và với script thủ công (16/16);
- giả thuyết chính, engine đúng nhiều hơn script thủ công khi thiếu trace, **không đạt**;
- không làm: chạy trên bộ RCAEval (E6), thử với người (E7).

## Câu hội đồng có thể hỏi → trả lời ở đâu

| Câu hỏi | Xem |
| --- | --- |
| AI giúp gì khi thủ công vẫn tìm ra? | [03](03-proving-ai-contribution.md) mục 2; [04](04-defense-qa.md) câu 1 |
| Baseline có bị làm yếu cố ý không? | [04](04-defense-qa.md) câu 2 |
| Kết quả có chỉ đúng trên hệ thống tự dựng? | [04](04-defense-qa.md) câu 3 |
| Mẫu nhỏ có kết luận được không? | [03](03-proving-ai-contribution.md) mục 4; [04](04-defense-qa.md) câu 4 |
| Dữ liệu có thật không? | [02](02-semi-real-data.md) mục 2; [04](04-defense-qa.md) câu 8 |
| Sao biết traffic giống thật? | [02](02-semi-real-data.md) mục 3; [04](04-defense-qa.md) câu 9 |
| Sao không làm AI agent đóng vai người dùng? | [02](02-semi-real-data.md) mục 4; [04](04-defense-qa.md) câu 11 |
| Giả thuyết chính không đạt thì sao? | [03](03-proving-ai-contribution.md) mục 6; [04](04-defense-qa.md) câu 13 |
| Học máy nằm ở đâu? | [03](03-proving-ai-contribution.md) mục 3.1; [04](04-defense-qa.md) câu 15 |
