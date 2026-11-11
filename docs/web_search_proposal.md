# Đề xuất luồng tìm kiếm cho BC02

> **PROPOSE ARCHIVE — dated vendor proposal 03/11/2026.** Chưa chọn nhà cung cấp chính thức, giá/điều khoản trong tài liệu là thông tin lịch sử phải kiểm chứng lại trước khi sử dụng. Không tự triển khai API từ đây. Định hướng thực nghiệm thay thế: [research evidence](research_evidence.md) E1 + [implementation instructions](implementation_instructions.md) WP1; lộ trình và các quyết định ở [requirements traceability](requirements_traceability.md). Chưa xóa file để giữ provenance.

> Bản đề xuất ngày 03/11/2026. Chưa chọn nhà cung cấp. Cần DPO đọc điều khoản và BO duyệt trước khi tích hợp, theo `AGENTS.md`.

> Rà soát 06/11/2026: đề xuất Naver ở mục 1 chưa đủ căn cứ để lưu kết quả và xử lý AI theo
> điều khoản Search hiện tại. Không coi Naver là chỉ còn thiếu key; xem
> [bản rà soát nguồn cộng đồng](archive/social_source_review_2026-11-06.md). Nội dung ngày 03/11 bên dưới
> giữ lại để đối chiếu lịch sử, không phải xác nhận quyền sử dụng hiện hành.

## Vì sao cần

Lần crawl thật ngày 03/11/2026 đọc 559 bài từ 11 nguồn RSS nhưng chỉ lưu được 2 bài đúng scope. Feed tổng hợp có 0/363 bài khớp. Tag feed thì đúng chủ đề, nhưng 50/60 bài đã quá 42 ngày. Chủ đề hậu sản đủ hẹp để RSS không đủ số tin hằng tuần cho trang Xu hướng.

Tìm theo từ khóa ở cấp toàn web giải quyết đúng chỗ này: mỗi truy vấn nhắm thẳng vào chủ đề, theo từng ngôn ngữ và trong khoảng thời gian của kỳ.

## Đề xuất

1. **Bật Naver Search API cho tiếng Hàn.** Đây là API chính thức, đã có trong MVP. Theo nguồn thứ cấp, API này miễn phí với hạn mức 25.000 lượt mỗi ngày. Chỉ lưu tiêu đề, link và đoạn tóm tắt, đúng quy tắc MVP. Cần khóa API và DPO duyệt điều khoản.
2. **Thử Tavily làm web search cho tiếng Việt, Anh, Trung, Nhật**, cùng Exa để so sánh. Firecrawl để làm phương án dự phòng. Lý do nằm ở bảng bên dưới.
3. **Chỉ dùng API để tìm URL, không lấy nội dung từ API.** Bài được tải bằng `PolicyClient` của dự án, nên vẫn qua blocklist, robots.txt và giới hạn 2 giây mỗi domain. Văn bản lưu trong kho thô là văn bản tự thu thập, không phải đầu ra của nhà cung cấp. Cách này cũng giảm rủi ro điều khoản lưu dữ liệu.
4. **Thêm ít nhất 1 nguồn `web_list`** (website chuỗi ở cữ hoặc trang báo cáo thị trường). Naver và web search cùng thuộc luồng `search_engine`. Cộng với RSS mới có 2 luồng, trong khi publish gate cần 3.

## So sánh nhà cung cấp

Giá lấy từ trang tổng hợp của bên thứ ba và tài liệu chính thức, đọc ngày 03/11/2026. Cần kiểm tra lại trước khi ký.

| Tiêu chí | Tavily | Exa | Firecrawl | Brave |
| --- | --- | --- | --- | --- |
| Lọc tin mới | `topic: news`, `time_range: week` hoặc `start_date`/`end_date` | `category: news`, `startPublishedDate`/`endPublishedDate` | `tbs: qdr:w`, `sources: news` | Có |
| Ngày đăng trong kết quả | `published_date` (beta) | `publishedDate` (ước tính từ HTML) | Không rõ | Có |
| Ngôn ngữ, thị trường | `language`, `country` (chỉ khi `topic: general`) | `userLocation` | `country`, `location` | Có |
| Loại trừ domain | `exclude_domains` (150) | `excludeDomains` | Không thấy trong tài liệu | Có |
| Giá ước tính | 1 credit mỗi truy vấn basic, khoảng 8 USD/1.000 | Khoảng 7 USD/1.000 truy vấn | 2 credit/10 kết quả; gói Hobby 19 USD/tháng | Không xét |
| Điều khoản lưu kết quả | Hạn chế áp cho "Services"; §1.7 nói Services không gồm Output. Dùng cho mục đích kinh doanh nội bộ (§2, §3.2) | §4.2(a) cấm sao chép, nhân bản thông tin lấy qua dịch vụ nếu không có văn bản cho phép | §5.d.1 dùng thương mại cần được cho phép rõ; §5.d.2 cấm tái tạo dịch vụ | Cấm lưu thành cơ sở dữ liệu (đã loại trong `design.md`) |
| Rủi ro khác | Có tin Nebius mua lại, điều khoản có thể đổi | Exa được quyền lưu và dùng truy vấn, kết quả của khách (§1.2(c)) | Tài liệu không nói việc scrape có tôn trọng robots.txt | — |

**Kết luận tạm:** Tavily có điều khoản thuận nhất cho việc lưu URL và đoạn mô tả vào kho nội bộ, và có đủ bộ lọc tin mới cùng ngày đăng. Exa có bộ lọc ngày tốt nhưng §4.2(a) cần văn bản cho phép của Exa, ví dụ hợp đồng Enterprise. Firecrawl cần Firecrawl cho phép dùng thương mại. Đây là đọc hiểu kỹ thuật, không phải ý kiến pháp lý; DPO cần xác nhận.

## Thiết kế khi được duyệt

- **Truy vấn:** lấy `queries` của domain pack theo ngôn ngữ. Tiếng Hàn đi qua Naver, các ngôn ngữ khác đi qua web search, đúng giả định trong `open_decisions.md`. Hiện có 15 truy vấn mỗi kỳ cho 2 scope.
- **Khoảng thời gian:** 7 ngày gần nhất; lần đầu lấy lùi 6 tuần bằng `start_date`.
- **Kết quả:** mỗi truy vấn tối đa 20 kết quả. Domain trong blocklist được đưa vào `exclude_domains` và vẫn bị kiểm tra lại khi tải.
- **Tải bài:** `WebSearchConnector.fetch` tải qua `PolicyClient`. Nguồn không cho phép thì bỏ, chỉ giữ link và đoạn mô tả nếu điều khoản cho phép.
- **Adapter:** `WEB_SEARCH_PROVIDER` chọn nhà cung cấp. Khóa API lấy từ biến môi trường. Test dùng client giả, không gọi mạng.
- **Hạn mức:** thêm `max_queries_per_run` vào `config/pipeline.yaml`, cảnh báo khi dùng quá 80% (theo `alerts.api_quota_warning_rate`).
- **Chi phí:** khoảng 15–45 truy vấn mỗi tuần, tức dưới 2 USD mỗi tháng với Tavily hoặc Exa. Chi phí LLM cho các bài tìm được sẽ lớn hơn chi phí search.

## Thử nghiệm so sánh (một phần E1)

Chạy cùng 100 truy vấn thật trên Tavily và Exa, sau khi DPO duyệt điều khoản thử:

| Chỉ số | Cách đo |
| --- | --- |
| Tỷ lệ trúng scope | Bài qua `scope_hints` trên toàn văn, rồi LLM chấm độ liên quan ≥ 2 |
| Bài mới mỗi kỳ | Bài trong 7 ngày, không trùng URL chuẩn và hash |
| Tải được hợp lệ | Tỷ lệ URL qua robots.txt và không bị 403 |
| Có ngày đăng | Tỷ lệ kết quả có ngày, đối chiếu với ngày trích từ trang |
| Đa dạng nguồn | Số nhà xuất bản khác nhau, phân bố theo quốc gia và ngôn ngữ |
| Chi phí mỗi tin hữu ích | Chi phí search cộng LLM, chia cho số tin được chấm hữu ích |
| Trùng lặp giữa 2 nhà cung cấp | Tỷ lệ URL chung |

Chi phí thử khoảng 1–2 USD mỗi nhà cung cấp.

## Cần quyết định

- [ ] DPO đọc điều khoản Tavily (bản 04/05/2026) và Exa (§4.2(a), §1.2(c)) cho việc lưu URL, tiêu đề, đoạn mô tả.
- [ ] BO duyệt chạy thử 100 truy vấn trên Tavily và Exa.
- [ ] Cấp khóa Naver Search API, Tavily và Exa qua biến môi trường.
- [ ] Khối Kinh doanh chọn 1–3 website `web_list` (chuỗi ở cữ, báo cáo thị trường) để đủ 3 luồng nguồn.

## Nguồn tham khảo

- [Tavily Terms of Service](https://www.tavily.com/terms), cập nhật 04/05/2026
- [Tavily Search API reference](https://docs.tavily.com/documentation/api-reference/endpoint/search)
- [Exa Terms of Service](https://exa.ai/terms)
- [Exa Search API reference](https://docs.exa.ai/reference/search)
- [Firecrawl Terms of Service](https://www.firecrawl.dev/terms-of-service), cập nhật 07/10/2026
- [Firecrawl Search API reference](https://docs.firecrawl.dev/api-reference/endpoint/search)
- [Firecrawl Billing](https://docs.firecrawl.dev/billing)
- [Exa pricing 2026 – Keirolabs](https://keirolabs.cloud/blog/exa-api-pricing-2026)
- [Tavily pricing 2026 – ColdIQ](https://coldiq.com/blog/tavily-pricing)
- [Naver search scraping guide – Scrapfly](https://scrapfly.io/blog/posts/how-to-scrape-naver) (nguồn thứ cấp cho hạn mức 25.000 lượt/ngày)
