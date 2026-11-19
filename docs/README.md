# Tài liệu BC02

Bắt đầu từ [AGENTS.md](../AGENTS.md) để biết quy tắc bắt buộc và thẩm quyền. Sau đó mở tài liệu ứng với công việc.

## Tài liệu hiện hành

| Tài liệu | Dùng khi | Loại |
| --- | --- | --- |
| [BRD_BC02_requirements.md](BRD_BC02_requirements.md) | Tra yêu cầu nghiệp vụ gốc AI-RPT-BC02 v1.1 ([PDF lưu gốc](BRD_BC02_requirements.pdf)). Thiếu mục 7.2 và 11 | Yêu cầu nghiệp vụ |
| [MVP_spec.md](MVP_spec.md) | Cần bản tóm tắt phạm vi, luồng xử lý, gate và đầu ra của MVP | Tóm tắt nội bộ |
| [mvp_status.md](mvp_status.md) | Kiểm tra MVP đã đạt tới đâu, bằng chứng chạy thật, việc còn thiếu, đối soát email | Trạng thái |
| [open_decisions.md](open_decisions.md) | Tra quyết định đã chốt, chỗ MVP khác BRD, phần chờ phê duyệt và giả định | Quyết định |
| [requirements_traceability.md](requirements_traceability.md) | Nghiệm thu FR-01–07, D1–D6 | Truy vết |
| [ranking_rationale.md](ranking_rationale.md) | Hiểu công thức xếp hạng, giao thức E5, độ đo (NDCG@10, P@5, ERR@10) và kết quả benchmark trọng số | Nghiên cứu |
| [product_value_research.md](product_value_research.md) | Thiết kế giá trị người dùng, hồ sơ chủ đề qua thời gian, phân tích diễn ngôn, cải tiến chatbot và pilot PV-01–04 | Đề xuất nghiên cứu 14/11/2026, chưa đo hiệu quả |
| [product_implementation_instructions.md](product_implementation_instructions.md) | Giao việc sửa trực tiếp sản phẩm: UX/UI, hồ sơ chủ đề, chatbot, bản tổng hợp, các đợt triển khai và nghiệm thu | Instruction triển khai theo yêu cầu 14/11/2026; chưa phải trạng thái code |
| [product_value_v2.md](product_value_v2.md) | Chẩn đoán vì sao chưa thấy giá trị lớn, trang Số liệu thị trường, tab Luồng thông tin, cải tiến chatbot và đề xuất đầu ra P1–P8 | Triển khai 15/11/2026; đề xuất P1–P8 chờ duyệt |
| [product_workspace.md](product_workspace.md) | Sử dụng, chạy fixture, vận hành chỉ mục, rà soát PV-03 và rollback workspace chủ đề | Hướng dẫn triển khai local |
| [personal_assistant_spec.md](personal_assistant_spec.md) | Spec trợ lý thông tin cá nhân A1–A5 (hồ sơ quan tâm, tóm tắt vắng mặt, câu hỏi chờ, chuẩn bị nhanh, tình hình chủ đề) và TODO triển khai | Phase 0–1 đã triển khai ngày 18/11/2026. Tính năng mặc định tắt. |
| [market_intelligence_review.md](market_intelligence_review.md) | Phản biện brief "Postpartum Market Intelligence", persona và workflow giá trị cao, MVP 8 tuần có pilot, phân tích khoảng trống code | Đề xuất 19/11/2026, chờ BO duyệt ranh giới và pilot |
| [evaluation_protocol.md](evaluation_protocol.md), [research_plan.md](research_plan.md), [research_evidence.md](research_evidence.md) | Thiết kế thực nghiệm E1–E9, baseline, tài liệu tham khảo | Nghiên cứu, chưa phải yêu cầu đã duyệt |
| [implementation_instructions.md](implementation_instructions.md), [implementation/](implementation/README.md) | Sửa code theo gói triển khai; hai hướng A (MVP) và B (model local) | Kế hoạch |
| [eda_plan.md](eda_plan.md), [playwright.md](playwright.md), [web_search_proposal.md](web_search_proposal.md) | EDA chỉ đọc; nguồn `render_js`; đề xuất web search chờ duyệt | Tham chiếu kỹ thuật |
| [scope_expansion_research.md](scope_expansion_research.md), [chatbot_rag_research.md](chatbot_rag_research.md) | Đề xuất thêm 2 scope (E10); chatbot RAG, chunking, embedding, guardrail (E11–E13) | Nghiên cứu, chưa phải yêu cầu đã duyệt |

## Theo công việc

| Việc đang làm | Đọc trước | Mở thêm khi cần |
| --- | --- | --- |
| Xác định yêu cầu hoặc nghiệm thu | [Truy vết BRD](requirements_traceability.md) | [BRD](BRD_BC02_requirements.md), [quyết định](open_decisions.md) |
| Sửa crawler, nguồn hoặc chính sách | [Quy tắc thu thập](../AGENTS.md#quy-tắc-bắt-buộc), [bốn luồng nguồn](MVP_spec.md#4-nguồn-và-chính-sách-thu-thập) | [sources.yaml](../config/sources.yaml), [Playwright](playwright.md) |
| Sửa trích xuất, lọc, gộp hoặc AI | [Luồng xử lý](MVP_spec.md#5-luồng-xử-lý-và-ai) | [Vị trí code](implementation_instructions.md), [giao thức đánh giá](evaluation_protocol.md) |
| Sửa publish gate, dashboard, Excel/email | [Publish gate](MVP_spec.md#7-publish-gate-và-tính-nhất-quán-đầu-ra), [Excel/email](MVP_spec.md#9-excel-và-email-hằng-tuần) | [Design system](../DESIGN.md), [trạng thái MVP](mvp_status.md) |
| Nghiên cứu ranking | [Ranking](ranking_rationale.md) | [Kế hoạch](research_plan.md), [bằng chứng](research_evidence.md) |
| Khởi động, vận hành | [Hướng dẫn chạy](../README.md#chạy-bằng-cmd-trên-windows) | [Lệnh dự án](../README.md#các-lệnh), [trạng thái MVP](mvp_status.md) |

Khi tài liệu xung đột với quy tắc bắt buộc, ghi rõ xung đột và xin phê duyệt. Mỗi thay đổi phương pháp cần hồ sơ theo [mẫu thí nghiệm](research_plan.md#6-experiment-card-bắt-buộc). Điểm từ bài nghiên cứu chỉ là tham chiếu.

## Lưu trữ

[archive/](archive/) giữ nguyên văn tài liệu lịch sử. Không dùng làm đặc tả hiện hành.

- [decision_log_2026-11.md](archive/decision_log_2026-11.md): diễn giải đầy đủ từng quyết định theo ngày.
- [ranking_experiments_2026-11-10.md](archive/ranking_experiments_2026-11-10.md): khảo sát cặp, nhãn LLM pointwise/listwise và các lần rà soát E5.
- [07_mvp_review.md](archive/07_mvp_review.md), [05_a1_a3_execution.md](archive/05_a1_a3_execution.md), [06_a4_a5_execution.md](archive/06_a4_a5_execution.md): bằng chứng chạy và rà soát 06–10/11.
- [source_review_2026-11-04.md](archive/source_review_2026-11-04.md), [crawler_review_2026-11-05.md](archive/crawler_review_2026-11-05.md), [eda_review_2026-11-06.md](archive/eda_review_2026-11-06.md), [social_source_review_2026-11-06.md](archive/social_source_review_2026-11-06.md), [source_review_2026-11-12.md](archive/source_review_2026-11-12.md): rà soát nguồn và crawler.
- [design.md](archive/design.md), [handoff.md](archive/handoff.md): thiết kế 02–03/11 và bối cảnh dựng repo ([prompt khởi tạo](../CODEX_START_PROMPT.md)). [Báo cáo mentor](../report-mentor/) nằm ngoài `docs/`.
