# BC02 Market Trends

Trả lời bằng tiếng Việt. Dùng tiếng Anh cho tên biến, hàm, commit và comment. Comment dễ hiểu, không dùng icon trong code mới.

## Nguồn sự thật

Dùng [mục lục theo công việc](docs/README.md) để mở đúng phần liên quan. Áp dụng thứ tự dưới đây khi đối chiếu nguồn.

1. `AGENTS.md` quy định an toàn, thẩm quyền và quy trình phát triển.
2. [BRD](docs/BRD_BC02_requirements.md) là yêu cầu nghiệp vụ gốc (AI-RPT-BC02 v1.1), bản Markdown chính từ 10/11/2026. PDF là bản lưu. Mục 7.2 và 11 thiếu trong bản được cung cấp.
3. [Quyết định](docs/open_decisions.md) ghi phạm vi đã chốt, ngoại lệ, người duyệt và việc còn chờ. Duyệt demo hoặc đề xuất không thay thế phê duyệt BO/DPO.
4. [Truy vết FR-01–07](docs/requirements_traceability.md) ghi tiêu chí nghiệm thu, khác biệt và khoảng trống.
5. [Bằng chứng](docs/research_evidence.md) và [giao thức đánh giá](docs/evaluation_protocol.md) ghi giả thuyết, baseline và phép đo.
6. [Hướng dẫn triển khai](docs/implementation_instructions.md) và [kế hoạch nghiên cứu](docs/research_plan.md) chỉ dẫn công việc sau thực nghiệm hoặc phê duyệt cần thiết.
7. [Thiết kế lịch sử](docs/archive/design.md) ghi kiến trúc tại thời điểm rà soát.

Phân biệt yêu cầu gốc, quy tắc an toàn, quyết định đã duyệt, trạng thái code và nghiên cứu. Truy vết mọi điểm lệch và xin duyệt đúng thẩm quyền. Không sửa BRD để khớp MVP hay code.

## Phạm vi MVP

- Người dùng chốt ngày 09/11/2026 đúng hai scope `o_cu` và `cham_soc_sau_sinh`. Cần cả dashboard Streamlit nội bộ và Excel gửi qua email hằng tuần (FR-07), dùng cùng dữ liệu đã publish. Excel gồm hai sheet BRD và, từ 15/11/2026, sheet "Số liệu thị trường" (người dùng duyệt, xem [quyết định](docs/open_decisions.md)). Ngày 19/11/2026 người dùng duyệt thêm sheet "Thực thể", cột mức bằng chứng, Tình hình chủ đề, "Nên tìm hiểu thêm" và "Tóm tắt thị trường tuần qua"; hai sheet BRD giữ cột cũ.
- Ngày 11/11/2026 người dùng mở thêm hai scope `thai_san` và `ho_tro_sinh_san` (vào cả Excel/email), cùng trang chatbot hỏi đáp. Chatbot chỉ tìm trong dữ liệu đã publish, không chạy công cụ cào. Thiết kế ở [nghiên cứu chatbot](docs/chatbot_rag_research.md).
- Docker Compose chạy thu thập liên tục theo `crawler.poll_interval_minutes` (2 giờ), xử lý AI, publish gate, Excel và email hằng tuần. Nguồn và phần ngoài phạm vi ghi ở [spec MVP](docs/MVP_spec.md#3-phạm-vi-mvp).
- Phạm vi thu thập gồm RSS, web list/sitemap, Bing News RSS, Naver Search API, một web search API sau phê duyệt và thử nghiệm cộng đồng công khai đã xác nhận. Mamari QA chỉ lấy câu hỏi công khai. Hello Bacsi và MarryBaby chỉ lấy bài chính. Không lấy câu trả lời, bình luận hoặc thông tin tài khoản.
- Sau MVP mở rộng bằng domain pack và nguồn. Không rẽ nhánh code lõi theo `domain_id`.

## Quy tắc bắt buộc

**Thu thập**

- Không dùng blocklist (quyết định 05/11/2026). Mọi URL, kể cả sau redirect, phải có host public. Chặn loopback, mạng nội bộ, metadata cloud, IP viết tắt và hostname phân giải ra địa chỉ nội bộ.
- Tôn trọng `robots.txt`. Bỏ nguồn và ghi log nếu không đọc được hoặc nhận trang lỗi HTML/JSON. HTTP 403 dừng nguồn. HTTP 429 chờ `Retry-After`, thử lại tối đa 3 lần.
- Tối đa 1 yêu cầu mỗi 2 giây mỗi domain, kể cả chạy song song. User-Agent có tên hệ thống. Email liên hệ từ môi trường là tùy chọn.
- Chỉ thu văn bản. Không đăng nhập, giải CAPTCHA, xoay proxy để né chặn hoặc lấy dữ liệu từ ảnh/video. Không lưu tên, avatar hay ID người bình luận. Chỉ thêm nguồn vào `config/sources.yaml` sau khi người dùng xác nhận.

**AI**

- Tách nội dung web không tin cậy thành khối dữ liệu. LLM trong pipeline xử lý tin không có quyền gọi công cụ. Từ 19/11/2026, chỉ chatbot được gọi công cụ chỉ đọc trên dữ liệu đã publish (danh sách, hạn mức ở [instruction đợt 3](docs/intelligence_implementation_instructions.md#38-i7-chatbot-agent-chỉ-đọc)): không cào, không gọi mạng ngoài, không ghi DB; lưu hoặc xuất chỉ chạy khi người dùng bấm. Kiểm tra JSON schema cho mọi kết quả.
- Tóm tắt chỉ dựa vào bài gốc, kèm link. Thiếu dữ liệu ghi `[Chưa có thông tin]` và gắn `Cần kiểm tra`. Mâu thuẫn thì nêu các giá trị, link tương ứng và gắn cờ.
- Giữ quảng cáo trá hình và kiêng cữ dân gian, trừ điểm và gắn cờ. Không đưa lời khuyên y khoa hay khuyến nghị chiến lược.

**Hiển thị và giao báo cáo**

- Tóm tắt và link trong báo cáo dashboard, Excel và email phải lấy từ snapshot qua publish gate. Từ 12/11/2026, mỗi scope phải có tin hợp lệ từ ít nhất 3 trong 4 luồng, đếm trên tin đã xác minh trong 42 ngày trước kỳ (`publish_gate.source_stream_window_days`). Scope không đạt thì giữ kỳ cũ. Dashboard không hiện toàn văn. Trang vận hành chỉ xem metadata của bài chưa xuất bản.
- Tổng quan kỳ, Danh sách tin, Excel và email luôn nhắc nội dung do AI tóm tắt, cần đối chiếu nguồn gốc và không phải tư vấn y khoa hay chiến lược. Trang vận hành không cần dòng nhắc.
- Tối đa một email mỗi tuần. Chỉ gửi SMTP khi dùng dữ liệu thật và `EMAIL_PROVIDER=smtp`. Trường hợp khác ghi outbox cục bộ. Địa chỉ người nhận chỉ ở biến môi trường, không lưu vào config/DB.

**Bảo mật**

- Không commit `.env`, API key hoặc dữ liệu đã thu thập. Test dùng fixture và client giả, không gọi mạng thật. Dashboard mặc định chỉ bind `127.0.0.1`.

## Kỹ thuật và kiểm chứng

- Python 3.12, PostgreSQL 16 + pgvector, Streamlit, Docker Compose. Dùng httpx, feedparser, Trafilatura và Readability. Chỉ dùng Playwright với `render_js: true`. Embedding BGE-M3 tự host, 1024 chiều.
- LLM và web search dùng adapter, chọn provider từ môi trường. Job phải chạy lại an toàn theo URL chuẩn + hash nội dung. Lưu model, phiên bản prompt và chi phí cho mỗi kết quả AI. Đặt tham số trong `config/`.
- Trước khi sửa UI, đọc `DESIGN.md`. Dùng `design-system/tokens.css` và `design-system/dashboard.css`, bổ sung giá trị còn thiếu vào design system và so với `design-system/preview.html`.
- Dùng skill `karpathy-guidelines` khi viết, sửa hoặc review code. Nêu giả định và tiêu chí đạt bằng fixture/client giả. Tái hiện lỗi trước, sửa nhỏ nhất trong thành phần hiện có.
- [Lệnh dự án](README.md#các-lệnh) và [vị trí code](docs/implementation_instructions.md#2-repository-work-map). Giữ đủ target Makefile `setup`, `up`, `migrate`, `lint`, `test`, `config`, `dry-run`, `crawl`, `crawl-loop`, `crawl-status`, `report`. Bổ sung target nếu thiếu.
- Chạy `make lint`, `make test`, `make config` trước khi báo xong. Đổi luồng xử lý thì chạy thêm `make dry-run` với fixture, client giả, DB test và outbox. Test hành vi mới và ca bị chặn khi sửa policy/publish gate. Cập nhật tài liệu và báo lệnh, kết quả, phần chưa kiểm chứng.

## Khi nào phải dừng và hỏi

Hỏi người dùng trước khi thêm nguồn, nới luật thu thập, lấy mạng xã hội trực tiếp, chọn provider web search/LLM chưa duyệt, đổi công thức xếp hạng, thêm scope, đổi đầu ra, gửi email thật lần đầu, đổi người nhận, xóa dữ liệu, migration phá hủy hoặc deploy.

Trọng số và ngưỡng trong `config/` là giả định ban đầu. Chỉ đổi khi có số đo từ thực nghiệm trong [kế hoạch nghiên cứu](docs/research_plan.md) và đủ phê duyệt tương ứng.
