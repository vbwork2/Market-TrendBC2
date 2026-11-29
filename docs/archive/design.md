# BC02 – Thiết kế tool thu thập dữ liệu và kiến trúc MVP dashboard

> **HISTORICAL ARCHITECTURE SNAPSHOT — NOT AN APPROVED TARGET DESIGN (as reviewed 09/11/2026).** Tài liệu này phản ánh trạng thái kiến trúc 02–03/11/2026; không coi điểm số, giả định về source coverage/quality hay thứ tự triển khai là đã được research kiểm chứng. Tài liệu chuẩn điều hướng: [docs/README.md](../README.md), [requirements traceability](../requirements_traceability.md), [research evidence](../research_evidence.md), [evaluation protocol](../evaluation_protocol.md), [implementation instructions](../implementation_instructions.md). Không đổi production behavior chỉ theo bản thiết kế này.

> Bản xuất ngày 02/11/2026. Kế hoạch thực nghiệm nằm ở [research_plan.md](../research_plan.md). Quyết định còn mở nằm ở [open_decisions.md](../open_decisions.md).

> Cập nhật demo 03/11/2026: dashboard và job tuần dùng dữ liệu thật, không tự nạp fixture.
> Trang Thu thập dữ liệu hiển thị metadata bài đã thu để kiểm tra; tóm tắt, Excel và email vẫn qua
> publish gate. Phê duyệt nguồn trong phiên và quyết định bỏ blocklist ngày 05/11/2026 được ghi ở
> `open_decisions.md`. Từ 05/11/2026 thu thập chạy liên tục 2 giờ/lần; xử lý và gửi vẫn hằng tuần.

> Rà soát cộng đồng 06/11/2026: xem [kết quả 5 nền tảng](social_source_review_2026-11-06.md).
> Đề xuất Naver snippet bên dưới chưa đủ điều kiện bật: điều khoản Search hiện tại hạn chế
> lưu và sử dụng AI. Chưa có nguồn mạng xã hội trực tiếp nào được thêm qua lần rà soát này.

> Cập nhật sau rà soát cùng ngày: người dùng yêu cầu tiếp tục cào công khai và thêm nguồn Việt Nam.
> Đã thêm bốn nguồn thuộc luồng `social_community`: Mamari QA, hai mục Hello Bacsi, MarryBaby sau sinh.
> Adapter cộng đồng giữ đúng trường bài chính, không dùng extractor toàn trang và không giữ danh tính
> người bình luận. Đây là phê duyệt chạy thử của người dùng; chưa có bằng chứng giấy phép nền tảng.

> Phạm vi tổng hợp, trạng thái đã kiểm chứng và thứ tự hoàn thiện công cụ thu thập nằm ở
> [MVP_spec.md](../MVP_spec.md), Mục 3 và 12. Các bảng kiến trúc bên dưới mô tả thiết kế mục tiêu:
> hiện có 22 nguồn RSS bật; Naver/web search chưa tích hợp chạy thật hoàn chỉnh,
> chưa có nguồn `web_list` bật và chưa có snapshot thật xuất bản.

## Lộ trình triển khai bổ sung ngày 05/11/2026

Xem [hai hướng triển khai](../implementation/README.md): A hoàn thiện kiến trúc hiện tại với BGE-M3 local và OpenAI API; B nghiên cứu bộ lọc local từ nhãn người, sau đó mới cân nhắc SFT/DPO. Tài liệu bước triển khai và độ đo mô tả công việc tương lai; không xác nhận các nhánh mới đã có trong runtime. B không chặn nghiệm thu MVP A.

## Tóm tắt

Cập nhật web app 05/11/2026: Streamlit có mười trang (Luồng E2E, Kho bài đã cào, Tổng quan kỳ,
Thu thập dữ liệu, Xử lý AI, Kiểm tra xuất bản, Danh sách tin, Xu hướng, Báo cáo,
Vận hành). Thu thập, xử lý và xem gate có trang riêng, chỉ hiển thị thao tác tương ứng.
`dashboard/hub.py` đọc toàn bộ metadata thật qua `collected_documents(preview=False)`;
không truy vấn cột toàn văn. Tìm kiếm/bộ lọc chạy trước sắp xếp và phân trang; khoảng ngày
thu thập dùng múi giờ cấu hình, khu vực là khu vực nguồn. Dữ liệu đầu vào chưa phải snapshot
đã xuất bản. Các trang tin, báo cáo và email vẫn dùng truy vấn qua publish gate hiện có.
Chuyển trang chỉ điều hướng, không tự chạy job; gate không có nút bỏ qua hay publish thủ công.
Thao tác E2E trong dashboard giữ một khóa
suốt thu thập và xử lý; lỗi xử lý giữ bài đã thu. Thư viện hỗ trợ tìm kiếm không dấu,
sắp xếp, phân trang và phản hồi lưu DB. `dashboard/reports.py` chỉ truy vấn kỳ thật
đã xuất bản để tạo Excel và email xem trước; không gửi mail hay ghi ledger gửi tuần.
`compose.embedding.yml` là dịch vụ BGE-M3 CPU local tùy chọn, giao tiếp qua `/embed`
với adapter hiện có. Nút kiểm tra endpoint dùng đầu vào kiểm tra cố định, không gửi bài gốc.
Giới hạn hiện tại: thao tác web đồng bộ. Thu thập, xử lý AI và delivery có khóa DB riêng
dùng chung cho CLI, scheduler và dashboard; SQLite dùng lease, PostgreSQL dùng advisory lock.
Chưa kiểm chứng nhánh PostgreSQL thật. Thực thi A4/A5 và giới hạn nghiệm thu nằm ở
`implementation/06_a4_a5_execution.md`.

MVP BC02 là pipeline tự động: thu thập tin công khai liên tục cho 2 scope, xử lý bằng AI hằng tuần,
hiển thị trên dashboard nội bộ và tạo Excel hai sheet qua email từ cùng dữ liệu đã publish.
MVP gồm ở cữ và chăm sóc sau sinh; thiết kế domain pack hỗ trợ mở rộng sau MVP khi được duyệt.
Lộ trình gốc dự kiến 4 tuần, từ 03/11 đến 29/11/2026; đây không phải xác nhận tiến độ hay nghiệm thu.

| Quyết định | Lựa chọn cho MVP | Lý do |
| --- | --- | --- |
| Đầu ra | Dashboard web nội bộ và file Excel 2 sheet qua email hằng tuần | Excel và email theo FR-07; dashboard là phần thêm so với BRD |
| Nguồn đợt đầu | RSS, website cho phép thu thập, Naver API, web search API | Có đường truy cập rõ ràng, ít rủi ro chặn |
| Nguồn tạm hoãn | Xiaohongshu, Reddit, Douyin | Chưa có đường truy cập phù hợp cho mục đích thương mại |
| Lưu trữ | PostgreSQL + pgvector | Một cơ sở dữ liệu cho cả dashboard và chatbot sau này |
| Xếp hạng | Phân tầng nguồn + LLM chấm độ liên quan + điểm trọng số | Phiên bản V2 đã đề xuất; cần đối chiếu với V0 và V1 |
| Nhiều scope | Domain pack dạng YAML | Từ khóa, nguồn, tiêu chí đổi theo scope; lõi dùng chung |

**Giả định:** nhóm có 1–2 kỹ sư, được dùng một LLM API đã duyệt và một máy chủ nội bộ chạy Docker. BC02 hiện chỉ có một chủ đề pilot và xếp dashboard vào giai đoạn sau, nên BO cần duyệt thay đổi này.

**Việc cần chốt trước khi làm:**

- [ ] BO duyệt đưa dashboard và 2 scope vào phạm vi MVP
- [ ] DPO và VinSOC cung cấp danh sách website bị cấm
- [ ] DPO xác nhận cách dùng dữ liệu công khai và điều khoản từng nguồn
- [ ] Khối Kinh doanh cử 2 người gán nhãn tin

## Phần 1 – Phạm vi tool thu thập

Tool chỉ thu thập văn bản công khai, không cần đăng nhập, từ các nguồn đã có đường truy cập rõ ràng. MVP chạy đủ 3 luồng đầu của BC02. Luồng mạng xã hội chỉ có đoạn tóm tắt từ Naver Cafe, chưa thu thập trực tiếp từ các nền tảng khó truy cập.

**Trong phạm vi:** văn bản, ngày đăng, link gốc, nhà xuất bản, thông số sản phẩm và phản hồi nổi bật nếu bài có.

**Ngoài phạm vi:** ảnh, video, nội dung cần đăng nhập, nội dung trả phí, website trong danh sách cấm.

| Luồng BC02 | Nguồn | Đợt | Cách thu thập | Lưu ý |
| --- | --- | --- | --- | --- |
| Newsletter & website | Substack, blog femtech | MVP | RSS | [Substack có feed `/feed`](https://finder.wprssaggregator.com/rss-feeds/platform/substack), khoảng 20 bài mới nhất; bài trả phí chỉ có đoạn xem trước |
| Web crawl định kỳ | Website chuỗi ở cữ, cẩm nang y khoa, trang báo cáo thị trường | MVP | Danh sách URL + HTML | Kiểm tra robots.txt và điều khoản từng website |
| Search engine | Naver | MVP | Search API chính thức | [API HUB đang miễn phí tạm thời, giới hạn 775.000 lượt/tháng](https://guide.ncloud-docs.com/docs/en/apihub-overview); kiểm tra lại điều khoản lưu dữ liệu |
| Search engine | Web toàn cầu (Việt, Anh, Trung, Nhật) | MVP | Web search API có quyền lưu kết quả | [Google Custom Search đã đóng với khách mới](https://www.firecrawl.dev/blog/google-search-json-api-alternative), không dùng được |
| Newsletter & website | Email chuỗi bán lẻ | Sau MVP | Hộp thư đăng ký nhận tin | Cần hộp thư riêng và đồng ý của IT |
| Search engine | Baidu, Sogou WeChat | Sau MVP | Chưa chọn | Chưa kiểm tra API và điều khoản |
| Mạng xã hội & cộng đồng | Mamari QA, Naver Cafe toàn văn | Sau MVP | Chưa chọn | Chưa kiểm tra điều khoản; MVP chỉ lấy đoạn tóm tắt từ Naver API |
| Mạng xã hội & cộng đồng | Reddit | Tạm hoãn | Data API có hợp đồng | [Dùng thương mại cần thỏa thuận riêng với Reddit](https://www.socialcrawl.dev/blog/reddit-data-api-2026) |
| Mạng xã hội & cộng đồng | Xiaohongshu | Tạm hoãn | Nhà cung cấp dữ liệu được phê duyệt | [Được mô tả là không có API công khai và có cơ chế chống bot mạnh](https://dev.to/sami_8858131362756585e4f4/how-to-scrape-rednote-xiaohongshu-data-in-2026-the-complete-guide-25hk); nguồn này do nhà bán scraper viết nên cần xác minh |
| Mạng xã hội & cộng đồng | Douyin | Tạm hoãn | Chưa chọn | Chủ yếu là video, trong khi BC02 chỉ lấy văn bản |

**Chọn web search API:** Brave không phù hợp vì [điều khoản cấm lưu kết quả thành cơ sở dữ liệu](https://www.beri.net/article/tavily-vs-exa-vs-brave-vs-perplexity-search-api-agent-cost-2026). Tui đề xuất so sánh Exa và Firecrawl bằng 100 truy vấn thật, sau khi DPO đọc điều khoản lưu dữ liệu của cả hai. Connector được thiết kế để đổi nhà cung cấp mà không sửa pipeline. Cập nhật 03/11/2026: đề xuất đổi sang so sánh Tavily và Exa, Firecrawl làm dự phòng; xem [web_search_proposal.md](../web_search_proposal.md).

**Từ khóa khởi tạo:**

| Ngôn ngữ | Ở cữ | Chăm sóc sau sinh |
| --- | --- | --- |
| Tiếng Việt | ở cữ, trung tâm ở cữ | chăm sóc sau sinh, phục hồi sau sinh, dịch vụ hậu sản |
| Tiếng Anh | confinement center, postnatal retreat | postpartum care, postnatal care |
| Tiếng Trung | 月子中心, 坐月子 | 产后护理, 产后修复 |
| Tiếng Hàn | 산후조리원 | 산후 관리 |
| Tiếng Nhật | 産後ケア施設 | 産後ケア |

Danh sách này là điểm khởi đầu để Khối Kinh doanh rà soát, chưa phải bộ từ khóa cuối. Scope mở rộng sau MVP sẽ có bộ từ khóa riêng.

## Phần 1 – Thiết kế tool thu thập

Mỗi nguồn là một connector riêng, nhưng tất cả đi qua cùng một lớp kiểm tra chính sách trước khi tải trang. Nhờ vậy, thêm nguồn mới chỉ cần viết connector và khai báo cấu hình, không sửa phần xử lý phía sau.

```mermaid
flowchart TD
    A[URL từ connector] --> B{Qua policy gate?<br/>Host public, robots.txt, điều khoản nguồn}
    B -- Không --> C[Dừng và ghi log]
    B -- Có --> D[Tải trang<br/>HTTP trước, Playwright khi nguồn khai báo]
    D --> E[Trích xuất văn bản và ngày đăng]
    E --> F[Chuẩn hóa<br/>URL, ngôn ngữ, loại trang quá ngắn]
    F --> G{Bài mới?<br/>URL chuẩn + hash nội dung}
    G -- Không --> H[Bỏ qua, ghi số lần trùng]
    G -- Có --> I[Lưu raw_documents]
```

URL không đạt policy gate dừng ngay và được ghi log; chỉ bài mới mới đi vào kho thô.

### Giao diện connector

```python
class SourceConnector(Protocol):
    def discover(self, plan: QueryPlan) -> Iterable[Candidate]:
        """Discover URLs or feed entries using source keywords."""

    def fetch(self, candidate: Candidate) -> FetchedDocument:
        """Fetch content after checking the URL against the policy gate."""
```

| Connector MVP | `discover` | `fetch` |
| --- | --- | --- |
| `RssConnector` | Đọc feed trong danh mục nguồn | Tải bài qua policy; mô tả feed phục vụ lọc trước khi tải |
| `WebListConnector` | Đọc link từ trang danh sách đã khai báo | Tải HTML; dùng Playwright khi nguồn khai báo `render_js: true` |
| `NaverConnector` | Thiết kế gọi Search API; code hiện là parser fixture, chưa có tích hợp API thật hoàn chỉnh | Giữ tiêu đề, link, đoạn tóm tắt; không lấy toàn văn Cafe |
| `WebSearchConnector` | Thiết kế gọi web search API qua adapter; parser fixture hiện có, provider thật chờ duyệt | Tải trang nếu nguồn cho phép |

### Xử lý từng trang

1. **Kiểm tra chính sách:** loại URL nếu nằm trong danh sách cấm, bị robots.txt chặn hoặc nguồn đã tắt.
2. **Tải trang:** dùng HTTP trước. Playwright chỉ dùng cho nguồn `web_list` khai báo `render_js: true` (xem [playwright.md](../playwright.md)).
3. **Trích xuất:** tiếng Anh dùng Trafilatura, tiếng Trung thử Readability trước; lấy lại ngày đăng từ metadata.
4. **Chuẩn hóa:** làm sạch URL, nhận diện ngôn ngữ, loại trang quá ngắn. Thiếu ngày đăng thì ghi "[Chưa có thông tin]" và gắn cờ "Cần kiểm tra".
5. **Loại trùng đơn giản:** so URL chuẩn và hash nội dung. Trùng thì chỉ cập nhật lần thấy gần nhất.
6. **Lưu kho thô:** ghi văn bản, metadata, trạng thái và mã lần chạy.

Chọn extractor theo ngôn ngữ vì [đánh giá tại SIGIR 2025](https://dias.users.greyc.fr/publications/sigir2025.pdf) cho thấy kết quả chênh mạnh: Trafilatura đạt F1 0,883 với tiếng Anh nhưng chỉ 0,555 với tiếng Trung, còn Readability đạt 0,672 với tiếng Trung. Nghiên cứu chưa kiểm tra tiếng Việt, Hàn và Nhật, nên cần tự chấm 30 trang cho mỗi ngôn ngữ.

### Nguồn cần render JavaScript

Nguồn `web_list` khai báo `render_js: true` được mở bằng Chromium headless qua `RenderedWebListConnector`. Mọi yêu cầu của trình duyệt vẫn đi qua policy gate; ảnh, CSS, media và host ngoài nguồn bị chặn. Chi tiết, cách thêm nguồn và kết quả chạy thật ở [playwright.md](../playwright.md).

### Quy tắc tuân thủ

| Quy tắc | Thiết lập đề xuất |
| --- | --- |
| Danh sách cấm | Kiểm tra mọi URL, gồm cả URL sau chuyển hướng |
| Robots.txt | Tôn trọng; không đọc được thì bỏ qua nguồn và ghi log |
| Tốc độ | Tối đa 1 yêu cầu mỗi 2 giây cho mỗi domain |
| Danh tính | User-Agent ghi rõ tên hệ thống; email liên hệ tùy chọn theo quyết định ngày 03/11/2026 |
| Đăng nhập, CAPTCHA | Không đăng nhập, không giải CAPTCHA, không xoay proxy để né chặn |
| HTTP 403 hoặc 429 | 403 dừng nguồn; 429 chờ theo `Retry-After` rồi thử lại tối đa 3 lần |
| Dữ liệu cá nhân | Không lưu tên người dùng, avatar hay ID tài khoản từ bình luận |
| Hiển thị | Dashboard chỉ hiện tóm tắt và link, không hiện toàn văn bài gốc |

### Dữ liệu của tool

| Bảng | Trường chính |
| --- | --- |
| `sources` | Tên, loại connector, domain, tầng tin cậy, trạng thái, cấu hình |
| `crawl_runs` | Mã lần chạy, thời gian, số URL tìm thấy, tải được, bị loại, lỗi |
| `raw_documents` | URL, URL chuẩn, hash, tiêu đề, văn bản, ngày đăng, ngôn ngữ, nguồn, lần chạy |

Văn bản thô giữ 90 ngày để kiểm tra lỗi và chấm lại; thời hạn này chờ DPO xác nhận.

### Vận hành

Tool chạy lúc 01:00 thứ Hai theo giờ Việt Nam để có dữ liệu đầu tuần. Lần chạy lặp lại không tạo bản ghi trùng vì khóa chính dựa trên URL chuẩn và hash.

| Theo dõi | Cảnh báo khi |
| --- | --- |
| Tỷ lệ tải thành công theo nguồn | Dưới 80% |
| Số bài mới theo nguồn | Bằng 0 trong 2 kỳ liên tiếp |
| Tỷ lệ trích xuất rỗng | Trên 20% |
| Lượng gọi API | Vượt 80% hạn mức |

Các ngưỡng này là giá trị khởi đầu, cần chỉnh sau 2 kỳ chạy thật.

### Chiến thuật nguồn quốc tế (cập nhật 03/11/2026)

Lần crawl thử ngày 02/11 đọc 100 bài từ feed sức khỏe tổng hợp nhưng gần như không có bài nào khớp scope. Ngày 03/11, feed tổng hợp của báo châu Á (Straits Times, SCMP, Korea Herald, CNA) cũng có 0 bài khớp từ khóa trong một lần đọc, còn tag feed theo chủ đề cho tỷ lệ cao nhất: Femtech World `tag/postpartum` đạt 7/10 và TechCrunch `tag/postpartum` đạt 2/2. Chủ đề hậu sản quá hẹp với feed tổng hợp, nên chiến thuật đổi như sau:

1. **Feed theo từ khóa trước.** Nguồn có thể khai báo `query_url` chứa `{query}` (tag feed hoặc search feed của chính nguồn) và `query_terms`. Collector đọc các feed này trước feed chính để dùng ngân sách tải bài cho tin trúng chủ đề. `query_terms` trống thì lấy `queries` của domain pack theo ngôn ngữ nguồn. Mỗi URL vẫn qua policy gate như mọi request khác.
   Năm feed Bing News RSS đã duyệt giữ các truy vấn rộng và có thêm truy vấn về mở trung tâm,
   giá dịch vụ và hỗ trợ chi phí. Các trang phân trang của danh sách thường dùng cùng bộ lọc
   khám phá như trang đầu.
2. **Lọc 2 lớp.** Bài từ feed theo từ khóa được tải dù tiêu đề không chứa từ khóa, vì nguồn đã lọc theo tag. Sau đó toàn văn vẫn phải khớp scope mới được lưu. Bài từ feed chính phải khớp từ khóa ngay ở tiêu đề hoặc đoạn mô tả.
   Với nguồn bật `scope_hints`, một URL bị loại vì metadata khám phá thiếu tín hiệu vẫn có thể
   được tải nếu nguồn hoặc lượt sau cung cấp tín hiệu phù hợp. Frontier giữ một bản ghi cho mỗi
   URL và cập nhật nguồn khi một đường khám phá khác đưa URL vào xử lý. Link đã qua bước khám phá
   nhưng còn chờ ngân sách hoặc retry của cùng nguồn vẫn được thử lại khi rời feed, trong giới hạn
   tuổi và số lần thử hiện hành. Lượt crawl ghi `frontier-v2` trong nhật ký quyết định từng link.

   Cập nhật theo yêu cầu lọc kho ngày 03/11: sau lớp khám phá, `pipeline/filtering.py`
   dò `filter_terms` trực tiếp của từng domain pack và `market_signals` cùng đoạn.
   Kết quả có ba nhóm: ứng viên thị trường, cần rà soát, ngoài luồng xử lý; toàn văn
   gốc vẫn giữ trong DB. `ignored_phrases` xử lý trùng nghĩa như “sau sinh nhật”.
   CLI `filter` và nút Lọc lại dữ liệu đã cào áp dụng cho mọi bài thật, kể cả metadata cũ
   rỗng; preview không ghi DB. Lưu lý do theo scope, phiên bản luật và hash cấu hình/ngày
   trong `raw_documents.details.relevance_filter`, không cần migration. Dashboard chỉ đọc
   metadata, lọc nhóm/scope/tiêu đề/URL trước giới hạn số hàng, mặc định xem ứng viên.
   `process` tính lại từ nội dung trước embedding, không tin scope gợi ý cũ; khi gộp tin
   chỉ dùng bài đủ điều kiện của scope đang chấm làm đầu vào và đếm nguồn cho scope đó.
   Bộ lọc chưa có nhãn người, không chứng minh xu hướng; E4/E9 phải đo bỏ sót và nhiễu.
   Công thức ranking, điểm relevance 0–3 và publish gate không đổi.
3. **Đo hiệu quả nguồn.** Mỗi nguồn ghi `feeds_read`, `feeds_failed` và `topical_rate` (tỷ lệ bài giữ lại trên bài tìm thấy) lên trang Vận hành. Nguồn có tỷ lệ thấp kéo dài là ứng viên loại ở thực nghiệm E1.
4. **Gắn khu vực nhà xuất bản.** `region` của nguồn được lưu cùng bài thô. Quốc gia trên dashboard là thị trường bài viết nói đến, do LLM trích từ bài và được kiểm chứng.
5. **Feed tổng hợp chỉ để đo.** Feed tổng hợp của báo châu Á vẫn bật để đo tỷ lệ trúng chủ đề qua nhiều kỳ. Nếu sau 4 kỳ vẫn gần 0 thì tắt.

Lượt crawl thật ngày 09/11/2026 (`2a4b3c12-0238-443e-8832-6822f59c9a4d`) lưu 243 bài
mới. Bộ lọc giữ 16 ứng viên chăm sóc sau sinh, trong đó 12 bài đồng thời là ứng viên ở cữ.
Có 14 ứng viên từ tìm kiếm và 2 từ RSS. Đối chiếu nhật ký trước đó thấy 57 bài có URL từng
bị loại ở bước khám phá, trong đó 1 bài thành ứng viên. Đây là số đếm của một lượt thu thập
và lọc, chưa đo hiệu quả riêng của từng truy vấn hay kết quả AI.

Kết quả thử feed và robots.txt ngày 03/11/2026 qua `PolicyClient`. Thử bằng một lần đọc feed, không tải bài:

| Nguồn | Kết quả | Trạng thái |
| --- | --- | --- |
| Straits Times Life, SCMP Lifestyle, Korea Herald | Đọc được; 0 bài khớp trong lần đọc | Bật, để đo E1 |
| Femtech World (feed + tag) | Đọc được; tag postpartum 7/10 khớp | Bật |
| TechCrunch femtech (feed + tag) | Đọc được; tag postpartum 2/2 khớp | Bật |
| CDC Newsroom, Korea Biomedical Review, theAsianparent SG | Đọc được | Chưa bật, chờ người dùng xác nhận |
| WHO, NIH, Japan Times, Focus Taiwan, Medical Xpress, Korea Times, GlobeNewswire, PR Newswire, Sixth Tone | Không đọc được robots.txt | Bỏ qua theo quy tắc |
| MobiHealthNews, ParentData search feed, FemTech Insider search feed | HTTP 403 | Bỏ qua theo quy tắc |
| FemTech Insider feed, UNICEF | Feed rỗng hoặc 404 | Bỏ qua |

Luồng thật hiện chỉ có `newsletter_website`. Publish gate cần ít nhất 3 luồng nguồn, nên các kỳ thật sẽ bị giữ lại cho đến khi bật thêm Naver hoặc web search API và nguồn `web_list`.

## Phần 2 – Kiến trúc E2E của MVP

Hệ thống gồm 4 lớp chạy trên một cụm Docker Compose: thu thập, xử lý, lưu trữ và hiển thị. Thu thập là job 2 giờ/lần với frontier `crawl_urls` trong DB; xử lý, publish gate và báo cáo là job hằng tuần. Chưa cần hàng đợi hay microservice. Dashboard chỉ đọc dữ liệu đã xử lý, nên lỗi pipeline không làm mất dữ liệu kỳ trước.

```mermaid
flowchart LR
    subgraph N[Nguồn công khai]
        N1[RSS]
        N2[Website cho phép thu thập]
        N3[Naver Search API]
        N4[Web search API]
    end
    subgraph T[Thu thập]
        T1[Scheduler] --> T2[Connector]
        T2 --> T3[Policy gate]
    end
    subgraph X[Xử lý]
        X1[Trích xuất] --> X2[Gộp tin]
        X2 --> X3[LLM: tóm tắt, chiều thông tin, độ liên quan]
        X3 --> X4[Xếp hạng]
        X4 --> X5[Publish gate]
    end
    subgraph L[Lưu trữ]
        L1[(PostgreSQL + pgvector)]
    end
    subgraph H[Hiển thị]
        H1[Dashboard Streamlit]
    end
    DP[Domain pack YAML] --> T1
    DP --> X3
    DP --> X4
    N1 & N2 & N3 & N4 --> T2
    T3 --> L1
    L1 --> X1
    X5 --> L1
    L1 --> H1
    H1 -- Phản hồi --> L1
```

Domain pack quyết định lấy gì; policy gate quyết định được lấy hay không; cổng xuất bản quyết định dữ liệu nào lên dashboard.

| Lớp | Thành phần | Công nghệ đề xuất | Lý do |
| --- | --- | --- | --- |
| Thu thập | Scheduler, connector, policy gate | Python, cron, httpx, feedparser, Playwright khi cần | Đủ cho danh mục nguồn nhỏ |
| Xử lý | Trích xuất, gộp tin, làm giàu, xếp hạng | Python, Trafilatura, Readability, LLM API | Dễ thay từng bước |
| Embedding | Vector đa ngôn ngữ | [BGE-M3](https://web3.arxiv.org/abs/2402.03216v3) tự host | [Giấy phép MIT](https://www.promptlayer.com/models/bge-m3/), hơn 100 ngôn ngữ, văn bản dài đến 8.192 token |
| Lưu trữ | Kho tin, vector, phản hồi | PostgreSQL + pgvector | Một nơi lưu cho dashboard và chatbot |
| Hiển thị | Dashboard nội bộ | Streamlit | Làm nhanh, phù hợp nhóm nhỏ |
| Giám sát | Log và trang vận hành | Log JSON + bảng `crawl_runs` | Không cần thêm hệ thống riêng |

### Luồng một kỳ chạy

1. Scheduler tạo kế hoạch chạy từ các domain pack đang bật.
2. Connector tìm và tải nội dung mới, rồi lưu vào `raw_documents`.
3. Pipeline lọc nội dung, tạo embedding và gộp các bài cùng nội dung thành một tin.
4. LLM tạo tóm tắt tiếng Việt, gắn chiều thông tin và chấm độ liên quan.
5. Bộ xếp hạng tính điểm cho từng tin theo từng scope.
6. Kỳ chạy chỉ được xuất bản khi vượt qua kiểm tra chất lượng tối thiểu.
7. Dashboard chuyển sang kỳ mới; người dùng xem tin và gửi phản hồi.
8. Phản hồi được lưu lại để chấm chất lượng và chỉnh trọng số kỳ sau.

### Dữ liệu dùng chung

| Bảng | Mục đích |
| --- | --- |
| `domains` | Danh sách scope và phiên bản domain pack |
| `articles` | Bài đã làm sạch, gồm tiêu đề, tóm tắt, ngôn ngữ, quốc gia, embedding |
| `stories` | Một tin gộp từ nhiều bài cùng nội dung |
| `story_domains` | Điểm, chiều thông tin và các trường Sheet 1 của tin theo từng scope: ngày thu thập, số nguồn độc lập, lý do gắn cờ, thông số sản phẩm, phản hồi nổi bật, dữ liệu mâu thuẫn. Không lưu trích dẫn nguyên văn; trích dẫn chỉ nằm trong `enrichment_runs` |
| `enrichment_runs` | Model, phiên bản prompt, chi phí, kết quả kiểm tra |
| `feedback` | Hữu ích, không hữu ích, chọn dùng, người gửi, thời gian |

### Mở sẵn cho chatbot

Chatbot sau MVP sẽ dùng lại `articles`, `stories` và embedding, chỉ thêm một API đọc dữ liệu và lớp RAG. Việc thêm chatbot vì vậy không đổi pipeline thu thập. Tìm kiếm từ khóa cho tiếng Việt, Trung, Hàn và Nhật cần được thử riêng, vì tách từ khác nhau giữa các ngôn ngữ.

## Phần 2 – Xử lý, ranking và dashboard

Bước xử lý biến bài thô thành danh sách tin đã xếp hạng, có nguồn và có thể kiểm tra lại. LLM chỉ làm giàu dữ liệu theo khuôn định sẵn, còn điểm cuối do công thức tính để kết quả nhất quán.

### Làm giàu dữ liệu

| Bước | Cách làm | Kết quả |
| --- | --- | --- |
| Lọc sơ bộ | So từ khóa, độ dài, ngày đăng và ngôn ngữ | Bỏ bài lạc đề rõ ràng trước khi gọi LLM |
| Gộp tin | So embedding trong cửa sổ 30 ngày; ngưỡng cosine khởi đầu 0,88 | Một `story` với nhiều link |
| Trích xuất LLM | Trả JSON theo schema, kiểm tra tự động. Gửi bài dài nhất cùng tối đa `max_documents_per_story - 1` bài khác của cùng tin, chia đều ngân sách ký tự | Tiêu đề và tóm tắt tiếng Việt (giữ thuật ngữ gốc kèm giải thích ngắn), chiều thông tin, quốc gia, chủ đề trong danh sách `topics` của domain pack, độ liên quan 0–3, thông số sản phẩm, phản hồi nổi bật (diễn giải, không có tên người), dữ liệu mâu thuẫn giữa các bài, URL nghi seeding, lý do gắn cờ |
| Kiểm chứng LLM | Lần gọi thứ hai đối chiếu bản nháp với bài gốc. Claim đạt khi bằng chứng được trích nêu cùng ý; tiêu đề, tóm tắt và phản hồi nổi bật là diễn giải tiếng Việt, không cần trùng nguyên văn. Trích dẫn bằng chứng phải có nguyên văn trong bài (bỏ qua dấu ngoặc kép bao ngoài). Verifier phải chấm đủ mọi claim. Quảng cáo, bài hỏi đáp, ý kiến hay độ liên quan thấp đi qua cờ và điểm, không phải lý do từ chối. Lý do của verifier được lưu trong `audit.verification_reason` | Chỉ tin `verified` được publish; tin bị từ chối được lưu `valid=false` để chấm lại |
| Giới hạn chi phí | Mỗi scope gọi LLM tối đa `max_stories_per_scope` tin, ưu tiên tin nhiều nguồn rồi tin mới | Tin vượt hạn mức được ghi `deferred`, không tính là lỗi |
| Gắn cờ | LLM và luật cùng phát hiện; mỗi cờ "Cần kiểm tra" có lý do | Nghi quảng cáo trá hình, kiêng cữ dân gian, seeding, thiếu ngày đăng hoặc quốc gia, dữ liệu mâu thuẫn |
| Dữ liệu mâu thuẫn | Mỗi giá trị phải có trích dẫn nguyên văn từ đúng bài và link của bài đó; cần ít nhất 2 bài | Dashboard hiện các giá trị kèm link, gắn cờ |
| Đếm nguồn độc lập | Bỏ bài nghi seeding; bỏ bài đăng lại (Jaccard shingle 5 ký tự ≥ 0,8 với bài đã đếm, bài cũ hơn được giữ); đếm nhà xuất bản còn lại | Số nguồn độc lập, dùng cho S và hiện trên dashboard |

**An toàn LLM:** nội dung web được xem là dữ liệu không tin cậy, đặt trong khối phân tách và không được quyền gọi công cụ. Mọi kết quả phải trích được đoạn bằng chứng từ bài gốc; thiếu thì ghi "[Chưa có thông tin]" và gắn cờ "Cần kiểm tra".

### Ranking

Tin đi qua 3 bước: lọc, tính điểm, đa dạng hóa. Công thức thêm độ liên quan so với BC02, nên cần BO chốt cùng nội dung D3.

**Bước 1 – Lọc và phân tầng.** Loại tin có độ liên quan 0, tin rác và seeding rõ ràng. Nguồn được chia tầng A, B, C do người quản lý. Tin nghi quảng cáo hoặc kiêng cữ dân gian vẫn được giữ, nhưng bị trừ điểm và gắn cờ theo đúng BC02.

**Bước 2 – Tính điểm.**

```text
D = 0.4R + 0.3F + 0.3S - P
```

| Thành phần | Cách tính khởi đầu |
| --- | --- |
| R – Độ liên quan | Điểm LLM chia 3 |
| F – Độ mới | Giảm một nửa sau mỗi 14 ngày kể từ ngày đăng: `0.5^(số_ngày / 14)` |
| S – Số nguồn độc lập | Chuẩn hóa theo log, đạt tối đa ở 5 nguồn: `min(1, log(1+n) / log(1+5))` |
| P – Điểm trừ | 0,1 với nguồn tầng C; 0,3 với tin bị gắn cờ nguồn kém tin cậy |

**Bước 3 – Đa dạng hóa.** Dùng MMR với λ = 0,7 khi chọn top 5 và top 10, tối đa 2 tin cho mỗi chiều thông tin.

Mọi trọng số trên là điểm khởi đầu. Hệ thống phải so sánh V0, V1, V2 và phiên bản có MMR trên cùng bộ nhãn trước khi chốt. Chỉ số chính là NDCG@10, cùng Precision@5 và số tin 0 điểm ở top 5.

[Cơ sở hình thành và giao thức kiểm chứng](../ranking_rationale.md) phân biệt yêu cầu
nghiệp vụ, cơ sở phương pháp và tham số chưa được hiệu chỉnh. D là điểm ưu tiên đọc,
không phải xác suất tin đúng. Chưa có bằng chứng nội bộ suy ra bộ số 0,4/0,3/0,3;
R có hệ số lớn nhất cũng không bảo đảm tin liên quan hơn luôn đứng trước. E5 cần
kiểm tra cả đóng góp từng thành phần, đánh đổi và độ nhạy trước khi đề xuất đổi cấu hình.

### Dashboard

Giao diện ngày 06/11/2026 lấy cảm hứng từ phần công khai của `demo.edufun.ai`:
nền kem `#f5efe0`, chữ xanh mực `#35426e`, nhấn đỏ `#c83538`, Inter Tight và
Bricolage Grotesque. Chi tiết phép đo và các điều chỉnh cho BC02 ở [DESIGN.md](../../DESIGN.md).
Ba đường dẫn nguồn đều chuyển về cùng trang đăng nhập; không coi đó là ba màn hình
dashboard đã đo. Không sử dụng tài khoản, sao chép logo, nội dung hay texture của nguồn.
Token, CSS và font OFL được đóng gói cùng wheel; dashboard nạp CSS tin cậy từ package,
không cần tải font qua mạng. Các khối HTML chứa bài/AI tiếp tục escape như trước.
Sidebar dùng các hàng điều hướng rộng đều, chia khoảng cách theo nhóm chức năng.
Mục đang mở có nền xanh mực và viền đỏ; chỉ báo radio được ẩn về mặt hiển thị,
giữ input cho điều hướng bàn phím và viền focus. CSS menu chỉ áp dụng lên `navigation`.

Bảng thu thập và kho bài hiển thị mốc thời gian theo giờ Hà Nội (UTC+7), với định
dạng `DD/MM/YYYY HH:mm:ss` và đồng hồ 24 giờ. Bài có dữ liệu chỉ đến ngày hiển thị
`DD/MM/YYYY`. Bảng thu thập lấy bài đăng mới nhất trước khi giới hạn số dòng;
kho bài có lựa chọn **Đăng mới nhất** áp dụng trước khi phân trang. Bài thiếu
ngày đăng nằm cuối khi xếp theo ngày đăng mới nhất.

| Trang | Nội dung | Thay cho |
| --- | --- | --- |
| Luồng E2E | Tiến trình tổng thể, nút chạy toàn bộ và lối mở từng chức năng | Mở rộng so với BC02 |
| Thu thập dữ liệu | Chạy thu thập, metadata bài đã lưu, phễu theo nguồn và danh sách nguồn; không hiện toàn văn hoặc gọi AI | Đầu vào pipeline |
| Xử lý AI | Chạy xử lý bài đã thu, kiểm tra kết nối BGE-M3, số tin, lỗi và chi phí; không tự thu thập lại | Xử lý pipeline |
| Kiểm tra xuất bản | Kết quả từng điều kiện của publish gate, điều kiện cấu hình và kỳ đang hiển thị; chỉ đọc, không có nút bỏ qua gate | Kiểm soát chất lượng |
| Tổng quan kỳ | 5 tin điểm cao nhất của từng scope, số tin mới, phân bố theo scope, chiều thông tin và quốc gia. Thông báo khi tuần không có tin mới hoặc kỳ bị publish gate giữ lại | Nội dung email BC02 |
| Danh sách tin | Bảng tin theo điểm, bộ lọc. Chi tiết gồm tóm tắt, chiều thông tin, quốc gia, ngôn ngữ gốc, ngày đăng, ngày thu thập, số nguồn độc lập, link gốc và link đã gộp, thông số sản phẩm, phản hồi nổi bật, dữ liệu mâu thuẫn, cờ "Cần kiểm tra" kèm lý do | Sheet 1 |
| Xu hướng | Số tin theo tuần và chủ đề cho từng scope; bảng tín hiệu so kỳ mới nhất với trung bình 4 kỳ trước, kèm quốc gia và link đối chiếu. Nhãn Tăng/Giảm chỉ hiện khi đủ 8 kỳ | Mở rộng so với BC02 |
| Báo cáo | Tải Excel hai sheet và email xem trước từ kỳ đã xuất bản; không gửi SMTP khi tải | Bàn giao báo cáo |
| Vận hành | Theo từng luồng: số tin thu được, bị loại (kèm lý do), còn lại, tỷ lệ bị loại; số bài vào bước xử lý theo luồng; tỷ lệ tuần có cập nhật của từng scope; lỗi theo nguồn | Sheet 2, chỉ số Mục 2.2 |

**Bộ lọc chung:** scope, kỳ, chiều thông tin, quốc gia, ngôn ngữ gốc, tầng nguồn, cờ cần kiểm tra.

**Phản hồi:** mỗi tin có nút Hữu ích, Không hữu ích và Chọn dùng. Đây là dữ liệu để đo tỷ lệ chọn dùng và chỉnh ranking.

**Lưu ý hiển thị:** dashboard ghi rõ nội dung do AI tóm tắt, cần đối chiếu nguồn gốc trước khi sử dụng. Nội dung không phải khuyến cáo y khoa hay khuyến nghị chiến lược.

### Điều kiện xuất bản kỳ mới

Dashboard chỉ chuyển sang kỳ mới khi đạt đủ các điều kiện sau; nếu không, hệ thống giữ kỳ cũ và báo cho người vận hành:

- URL là host public; blocklist đã bỏ theo quyết định ngày 05/11 trong `open_decisions.md`
- 100% tin có link nguồn
- Tỷ lệ LLM lỗi dưới 10%
- Có ít nhất 3 luồng nguồn trả dữ liệu; xét riêng từng scope, scope không đạt thì giữ kỳ cũ

Tuần không có tin mới (scope không có tin đạt độ liên quan và không có lỗi LLM), dashboard hiện thông báo, giữ kỳ cũ và tin mới vào kỳ sau. Tuần đó vẫn tính là tuần có cập nhật. Kỳ bị giữ vì lỗi thì có cảnh báo riêng và không được tính.

### File Excel và email hằng tuần (FR-07)

Bước gửi chạy sau bước xử lý, đọc cùng dữ liệu đã qua publish gate với dashboard (`src/bc02/delivery/`).

| Thành phần | Nội dung |
| --- | --- |
| Sheet "Danh sách tin" | Dòng nhắc ở dòng 1. Mỗi dòng là một tin, xếp theo điểm giảm dần: scope, tiêu đề, tóm tắt, chiều thông tin, quốc gia, ngôn ngữ gốc, link gốc, link cùng nội dung, ngày đăng, ngày thu thập, số nguồn độc lập, điểm, thông số sản phẩm, phản hồi nổi bật, dữ liệu mâu thuẫn, cờ "Cần kiểm tra" và lý do. Ô văn bản luôn là chuỗi, không thành công thức |
| Sheet "Tổng hợp kỳ" | Số tin theo chiều thông tin, theo quốc gia; thu được, bị loại, còn lại, tỷ lệ bị loại theo luồng của lần thu thập gần nhất |
| Email | Số tin trong file, 5 tin điểm cao nhất kèm link, dòng nhắc, file đính kèm |
| Tuần không có tin mới | Email thông báo, không đính kèm; tin mới gộp sang kỳ sau |
| Tối thiểu 1 file/tháng | Tuần cuối tháng chưa có file thì gửi file các kỳ đang hiển thị |
| Chạy lại | Mỗi tuần tối đa 1 email; bảng `report_deliveries` lưu loại, kỳ đã gửi, số tin, số người nhận (không lưu địa chỉ) |
| Kênh gửi | Mặc định ghi `.eml` vào `data/outbox`. SMTP nội bộ chỉ bật với dữ liệu thật và `EMAIL_PROVIDER=smtp`; người nhận lấy từ `REPORT_RECIPIENTS` |

Rà soát ngày 06/11: `dry-run`/`fixture` chỉ chạy trên DB test riêng, khác DB vận hành;
DB chứa lượt thật bị từ chối. Gộp tin không trộn Article fixture với Article thật.
Dữ liệu fixture luôn dùng outbox, kể cả môi trường đặt `EMAIL_PROVIDER=smtp`.
Ledger `pending`/`uncertain` không tự gửi lại; `report-status` chỉ đọc trạng thái,
trang Vận hành có cảnh báo đối soát. Quy trình ở `implementation/07_mvp_review.md`.
Crawler giữ tổng số bài đã commit và loại lỗi khi xuất metadata thất bại; chỉ ghi trạng thái
thu thập thành công sau khi xuất metadata xong. Lượt bị hủy ghi `interrupted`.

## Hai scope của MVP và cách mở rộng

Mỗi scope là một domain pack: một file cấu hình, không phải một pipeline mới. MVP bật 2 pack trên cùng pipeline, gồm `o_cu` và `cham_soc_sau_sinh`; toàn bộ bảng dữ liệu và dashboard đều có trường `domain_id`. Các scope mở rộng chưa được BO xác định và sẽ làm sau khi xong luồng MVP.

| Scope | Domain pack | Kế hoạch |
| --- | --- | --- |
| Ở cữ | `o_cu` | Bật từ tuần 1 |
| Chăm sóc sau sinh | `cham_soc_sau_sinh` | Bật từ tuần 1 |
| Scope mở rộng | Theo tên scope | Làm sau khi xong luồng MVP |

```yaml
domain_id: o_cu
name: Ở cữ
status: active
languages: [vi, en, zh, ko, ja]
dimensions:
  - dich_vu_moi
  - nhu_cau_khach_hang
  - san_pham_cong_nghe
  - thi_truong_chuyen_mon
queries:
  vi: ["ở cữ", "trung tâm ở cữ"]
  ko: ["산후조리원"]
  zh: ["月子中心", "坐月子"]
source_groups: [global_health, o_cu_vendors]
relevance_rubric: rubrics/o_cu_v1.md
ranking: {relevance: 0.4, freshness: 0.3, sources: 0.3, half_life_days: 14}
schedule: "0 1 * * 1"
```

| Thành phần | Dùng chung | Riêng theo scope |
| --- | --- | --- |
| Connector, policy gate, trích xuất | Có | Không |
| Danh mục nguồn | Có thể dùng lại | Nhóm nguồn riêng |
| Từ khóa, chiều thông tin | Không | Có |
| Prompt khung và schema đầu ra | Có | Tiêu chí liên quan riêng |
| Trọng số ranking | Công thức chung | Giá trị riêng |
| Bộ nhãn đánh giá | Quy trình chung | Bộ nhãn riêng |
| Dashboard | Giao diện chung | Bộ lọc scope |

**Một tin có thể thuộc nhiều scope.** Bảng `story_domains` lưu điểm riêng cho từng cặp tin và scope, nên một bài không phải thu thập hai lần. Điều này quan trọng vì ở cữ và chăm sóc sau sinh có thể chồng lấn nhiều.

**Quy trình bật một scope:**

1. Tạo domain pack và danh mục nguồn.
2. Chạy thử ở chế độ không xuất bản.
3. Gán nhãn tối thiểu 50 tin và chỉnh tiêu chí liên quan.
4. Bật `status: active` khi đạt ngưỡng chất lượng.

Ước tính khoảng 3–5 ngày làm việc cho mỗi scope, nếu không cần connector mới.

## Triển khai và nghiệm thu

MVP chia 4 tuần, với mốc kiểm tra cuối tuần 2 và tuần 4. Kế hoạch này là ước tính cho nhóm 1–2 kỹ sư, vì BC02 chưa nêu mốc hoàn thành. Tuần 4 dành cho chạy thật và sửa lỗi thay vì thêm tính năng.

| Tuần | Ngày | Việc chính | Mốc |
| --- | --- | --- | --- |
| 1 | 03/11–08/11 | Docker, PostgreSQL, 4 connector, policy gate, log | |
| 2 | 09/11–15/11 | Trích xuất, gộp tin, LLM JSON, embedding, Ranking V1 | Mốc 1, 15/11: pipeline E2E chạy trên dữ liệu thật |
| 3 | 16/11–22/11 | Kiểm chứng chín trang dashboard và luồng thật, phản hồi, gán nhãn, so sánh V0–V2 | |
| 4 | 23/11–29/11 | Chạy thật 23/11, sửa lỗi, tinh chỉnh, kiểm tra cả 2 scope | Mốc 2, 29/11: nghiệm thu |

Lần thu thập đầu lấy lùi 6 tuần để có đủ dữ liệu gán nhãn. Hai kỳ chạy thật 16/11 và 23/11 là căn cứ cho tiêu chí ổn định. MVP chạy ở cữ và chăm sóc sau sinh từ đầu; các scope khác làm sau khi xong luồng MVP.

### Tiêu chí nghiệm thu

| Nhóm | Tiêu chí | Mục tiêu đề xuất |
| --- | --- | --- |
| Ổn định | Pipeline chạy E2E không can thiệp tay | 2 kỳ liên tiếp |
| Tuân thủ | URL thuộc danh sách cấm trong dữ liệu đã xuất bản | 0 |
| Dữ liệu | Tin có link nguồn và ngày đăng | 100% |
| Dữ liệu | Tin trùng trong top 20 | 0 |
| Ranking | NDCG@10 và Precision@5 của từng scope | Tốt hơn V0; mục tiêu 0,80 và 80% |
| Ranking | Tin 0 điểm trong top 5 | 0 |
| Tóm tắt | Thông tin trong tóm tắt có trong bài gốc | Chấm 50 tin, ≥ 95% đạt |
| Dashboard | Thời gian tải trang danh sách tin | Dưới 3 giây |
| Mở rộng | Cả 2 scope cùng chạy; domain pack mẫu không cần sửa lõi | Đạt |

### Rủi ro chính

| Rủi ro | Mức | Cách xử lý |
| --- | --- | --- |
| Chưa có danh sách website bị cấm | Cao | Chỉ chạy dữ liệu thử, chưa mở dashboard cho người dùng |
| Thiếu tiếng nói từ mạng xã hội | Trung bình | Hiển thị rõ phạm vi nguồn; đánh giá nhà cung cấp dữ liệu sau MVP |
| Trích xuất kém với tiếng Trung, Hàn, Nhật | Trung bình | Chấm riêng từng ngôn ngữ; dùng extractor theo ngôn ngữ |
| LLM tóm tắt sai hoặc bị bài viết dẫn dắt | Trung bình | Bắt buộc bằng chứng, kiểm tra schema, chấm mẫu hằng kỳ |
| Điều khoản hoặc giá API thay đổi | Trung bình | Bọc API trong adapter; kiểm tra lại mỗi quý |
| Thiếu người gán nhãn | Trung bình | Chốt 2 người ngay tuần đầu; dùng LLM gán nhãn phụ khi đủ bộ nhãn người |

### Nguồn tham khảo

Cập nhật đến ngày 02/11/2026. Giá và điều khoản cần kiểm tra lại với tài liệu gốc trước khi ký hoặc tích hợp.

- [NAVER API HUB overview](https://guide.ncloud-docs.com/docs/en/apihub-overview)
- [Google Search JSON API alternative – Firecrawl](https://www.firecrawl.dev/blog/google-search-json-api-alternative)
- [So sánh Tavily, Exa, Brave và Perplexity – The Daily Brief](https://www.beri.net/article/tavily-vs-exa-vs-brave-vs-perplexity-search-api-agent-cost-2026)
- [Reddit API in 2026 – SocialCrawl](https://www.socialcrawl.dev/blog/reddit-data-api-2026)
- [Xiaohongshu scraping guide – DEV Community](https://dev.to/sami_8858131362756585e4f4/how-to-scrape-rednote-xiaohongshu-data-in-2026-the-complete-guide-25hk)
- [Substack RSS Feed – Aggregator](https://finder.wprssaggregator.com/rss-feeds/platform/substack)
- [Multilingual Evaluation of Main Content Extractors – SIGIR 2025](https://dias.users.greyc.fr/publications/sigir2025.pdf)
- [BGE M3-Embedding – arXiv](https://web3.arxiv.org/abs/2402.03216v3)
- [BGE-M3 model details – PromptLayer](https://www.promptlayer.com/models/bge-m3/)

Paper và kế hoạch thử nghiệm: xem [research_plan.md](../research_plan.md).
