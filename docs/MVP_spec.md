# BC02 Market Trends — MVP Specification

Phiên bản: 1.4. Ngày tổng hợp: 04/11/2026. Rà soát lại: 05/11/2026. Đồng bộ phạm vi đã chốt và cấu hình nguồn: 09/11/2026. Chốt các điểm lệch tài liệu/code: 10/11/2026.

Tài liệu này tổng hợp phạm vi, yêu cầu, thiết kế và trạng thái MVP để đọc tại một nơi.
Đây là bản tổng hợp của các quyết định hiện có, không tự bổ sung phê duyệt, thay đổi phạm vi
hoặc xác nhận hệ thống đã nghiệm thu. Trạng thái triển khai ở Mục 12 ghi rõ ngày kiểm tra;
số liệu crawl và thực nghiệm cũ được giữ theo đúng kỳ quan sát.

## 1. Nguồn và cách đọc

Khi có mâu thuẫn, giữ thứ tự ưu tiên do [AGENTS.md](../AGENTS.md) quy định:

1. [AGENTS.md](../AGENTS.md): an toàn, quyền hạn thay đổi và quy trình development.
2. [BRD_BC02_requirements.md](BRD_BC02_requirements.md): yêu cầu nghiệp vụ gốc, bản chính từ 10/11/2026; [bản PDF](BRD_BC02_requirements.pdf) giữ làm bản lưu.
3. [open_decisions.md](open_decisions.md): quyết định cập nhật, khác biệt với BRD, việc chờ chốt.
4. [requirements_traceability.md](requirements_traceability.md): mapping FR-01–07 và khoảng trống.
5. [research_evidence.md](research_evidence.md), [evaluation_protocol.md](evaluation_protocol.md): bằng chứng và cách kiểm chứng.
6. [implementation_instructions.md](implementation_instructions.md), [research_plan.md](research_plan.md): kế hoạch thực hiện.
7. [design.md](design.md): ảnh chụp thiết kế, xem lịch sử hệ thống.

File này không thay đổi thứ tự ưu tiên trên. Giá trị cấu hình được đối chiếu tại ngày rà soát;
khi cấu hình thay đổi hợp lệ, cần cập nhật lại bản tổng hợp. Hướng dẫn cài và chạy chi tiết ở
[README.md](../README.md); đề xuất search chưa duyệt ở [web_search_proposal.md](web_search_proposal.md).

Tài liệu chi tiết tách riêng, xếp cùng mức với tài liệu gốc của chúng trong thứ tự trên:

- [playwright.md](playwright.md): thu thập nguồn cần render JavaScript; chi tiết của `design.md`.
- [eda_plan.md](eda_plan.md): kế hoạch EDA kho thu thập; chi tiết của `research_plan.md`.
- [source_review_2026-11-04.md](source_review_2026-11-04.md): rà soát, bổ sung nguồn và kết quả crawl;
  chi tiết của `open_decisions.md`.

Trong tài liệu:

- **Bắt buộc**: quy tắc phải tuân thủ khi triển khai và vận hành.
- **Cấu hình khởi đầu**: giá trị đang dùng, chưa được chứng minh tối ưu bằng thực nghiệm.
- **Chờ chốt**: chưa được coi là quyết định đã duyệt hoặc điều kiện đã hoàn thành.
- **Đã có code** và **đã kiểm chứng chạy thật** là hai trạng thái khác nhau.

## 2. Mục tiêu và người sử dụng

BC02 thu thập tin công khai liên tục (2 giờ/lần), xử lý hằng tuần, gộp tin trùng, dùng AI tạo tóm tắt tiếng Việt và
xếp hạng tín hiệu thị trường cho Khối Kinh doanh. Người dùng đối chiếu link gốc trước khi sử dụng.
Hệ thống không đưa lời khuyên y khoa hoặc khuyến nghị chiến lược.

| Người sử dụng | Công việc |
| --- | --- |
| Khối Kinh doanh | Xem tin, lọc theo scope, đọc báo cáo, đối chiếu nguồn, phản hồi hữu ích/chọn dùng |
| Người vận hành | Thu thập, chạy AI, xem lỗi và chi phí, kiểm tra publish gate, chuẩn bị báo cáo |
| BO, DPO, VinSOC, IT | Chốt yêu cầu, nguồn, điều khoản, hạ tầng và kênh gửi theo trách nhiệm; blocklist đã bỏ theo quyết định của người dùng ngày 05/11/2026 |

Đây là các vai trò nghiệp vụ; không phải xác nhận repo đã có hệ thống tài khoản hoặc phân quyền.

## 3. Phạm vi MVP

Phạm vi được đối chiếu với toàn bộ BRD AI-RPT-BC02 bản 1.1 ngày 20/10/2026 (Mục 1–5; file thiếu
Mục 7.2 và Mục 11). Cột **Nguồn** ghi một trong ba loại:

- **BRD**: yêu cầu gốc, MVP làm theo.
- **BRD (điều chỉnh)**: BRD có, MVP làm khác; lý do ghi ngay trong dòng và trong `open_decisions.md`.
- **Thêm trong MVP**: BRD không có; dự án thêm vào và cần BO chốt nếu chưa có ghi chú đã duyệt.

Bảng này mô tả phạm vi, không phải bằng chứng đã chạy thật. Trạng thái triển khai ở Mục 12.

### 3.1. Luồng E2E

BRD Mục 4 có 6 bước. MVP giữ đủ 6 bước và chèn thêm các bước có đánh dấu `[+MVP]`:

```text
1. Thu thập → 2. Trích xuất → 3. Lọc (gồm gộp tin trùng) → 4. Tóm tắt + gắn chiều thông tin
→ 5. Xếp hạng → [+MVP] Publish gate → 6. Excel qua email; người dùng xem, phản hồi, chọn tin
                                     ├→ [+MVP] Dashboard (cùng snapshot với Excel)
                                     └→ [+MVP] Trang Xu hướng (đếm tin đã publish theo tuần)
Vòng ngoài, không chặn luồng tuần: [+MVP] EDA kho thu thập → đề xuất chỉnh nguồn/luật lọc → người duyệt
Ngoài MVP: chatbot hỏi đáp (BRD không có)
```

| Bước | BRD | MVP | Nguồn |
| --- | --- | --- | --- |
| 1. Thu thập | Tự động theo lịch, 4 luồng (Mục 3.4), ghi số tin theo từng luồng (FR-01) | Liên tục 2 giờ/lần với frontier link, 4 luồng: `newsletter_website`, `web_crawl`, `search_engine`, `social_community`; ghi số liệu theo nguồn và luồng | BRD (điều chỉnh): `social_community` chỉ có 4 trang cộng đồng công khai cho phép thử ngày 06/11, không có nền tảng mạng xã hội lớn, xem Mục 3.3 |
| 2. Trích xuất | Văn bản, ngày đăng, link gốc, thông số sản phẩm, phản hồi nổi bật; chỉ lấy text (FR-02) | Trafilatura/Readability theo ngôn ngữ; LLM trích thông số sản phẩm và phản hồi nổi bật theo schema; không lấy ảnh/video | BRD |
| 3. Lọc | Gộp tin trùng, loại tin rác, seeding, tin cũ, tin lạc chủ đề; áp blocklist DPO/VinSOC (FR-03, FR-04) | Không áp blocklist (bỏ ngày 05/11/2026, lệch FR-04); chặn host không public kể cả sau redirect; lọc tuổi tin, độ dài, URL chuẩn + hash; lọc scope và tín hiệu thị trường; gộp tin bằng embedding; giữ tin nghi seeding, gắn cờ/trừ điểm và không tính bài nghi seeding là nguồn độc lập | BRD (điều chỉnh): giữ nội dung nghi quảng cáo theo AGENTS.md; bộ lọc thị trường là cách thực hiện thêm, cần đo E4 |
| 4. Tóm tắt + chiều thông tin | Tóm tắt tiếng Việt chỉ dựa bài gốc, có link nguồn, gắn 1 trong 4 chiều (FR-05) | LLM trích xuất theo JSON schema rồi gọi lần hai để kiểm chứng với bài gốc; lưu model, phiên bản prompt, chi phí | BRD; bước kiểm chứng lần hai là cách thực hiện thêm trong MVP |
| 5. Xếp hạng | Điểm độ mới + điểm số nguồn độc lập − điểm trừ nguồn kém tin cậy (FR-06, Mục 3.5) | `0,4R + 0,3F + 0,3S − P` (V2), đa dạng hóa theo chiều; công thức gốc giữ làm V1 để so sánh | BRD (điều chỉnh): thêm điểm độ liên quan R, chờ D3 |
| Publish gate | Không có; BRD nhắc ngưỡng chất lượng D4 ở Mục 7.2 nhưng file thiếu mục này | Mỗi scope chỉ xuất bản khi đạt điều kiện (Mục 7); không đạt thì giữ kỳ cũ | Thêm trong MVP, tạm thay D4 |
| 6. Gửi | Email kèm Excel hằng tuần; người dùng xem, phản hồi, chọn tin dùng (FR-07, Mục 4) | Excel 2 sheet + email; phản hồi Hữu ích/Không hữu ích/Chọn dùng trên dashboard | BRD; kênh phản hồi trên dashboard là điều chỉnh |
| Dashboard | Ngoài phạm vi, để giai đoạn sau (Mục 2.3) | Streamlit nội bộ, đọc cùng snapshot đã publish với Excel; bắt buộc cùng với Excel/email, không thay thế email | Thêm trong MVP; người dùng chốt là đầu ra bắt buộc ngày 09/11/2026 |
| Trang Xu hướng | Không có bước phân tích xu hướng; "phân tích chuyên sâu" ngoài phạm vi (Mục 2.3) | Đếm tin đã publish theo tuần và `topics`; ghi "Chưa đủ dữ liệu" khi lịch sử ngắn; không kết luận hay khuyến nghị | Thêm trong MVP; thuộc dashboard bắt buộc. Nhãn Tăng/Giảm là thử nghiệm E6, không phải điều kiện nghiệm thu (chốt 10/11/2026) |
| EDA | Không có | Phân tích chỉ đọc kho để đề xuất chỉnh nguồn/luật lọc (`eda_plan.md`); không phải bước của kỳ chạy | Thêm trong MVP |

### 3.2. Hạng mục phải có

| Hạng mục | Phạm vi MVP | Nguồn |
| --- | --- | --- |
| Chủ đề / scope | Hai scope: `o_cu` (Ở cữ) và `cham_soc_sau_sinh` (Chăm sóc sau sinh). Một tin có thể thuộc cả hai, điểm và snapshot riêng từng scope | BRD (điều chỉnh): pilot BRD chỉ có ở cữ; người dùng chốt hai scope ngày 09/11/2026 |
| Nội dung theo dõi | Tin, xu hướng mới về ở cữ, dịch vụ và sản phẩm chăm sóc sau sinh, trong nước và quốc tế | BRD Mục 2.3 |
| Ngôn ngữ | Đầu vào Việt, Anh, Trung, Hàn, Nhật; đầu ra tiếng Việt. Độ phủ nguồn thực tế báo cáo riêng | BRD Mục 2.3 |
| Chiều thông tin | Mỗi tin gắn 1 chiều chính: Dịch vụ mới; Nhu cầu khách hàng; Sản phẩm & công nghệ; Thị trường & chuyên môn | BRD Mục 3.3 (D1) |
| Nhóm nguồn | Website/blog qua RSS; web crawl qua sitemap và `web_list` (Playwright khi `render_js: true`); search engine qua Bing News RSS theo từ khóa, Naver Search API và một web search API được duyệt; cộng đồng công khai qua connector `community` (chỉ bài chính/câu hỏi) | BRD (điều chỉnh): 4/4 luồng có nguồn bật từ 06/11/2026; Naver/web search API còn tắt; không nhận email newsletter; danh sách nguồn cần người dùng xác nhận thay vì "không giới hạn danh sách cố định" |
| Nguồn kém tin cậy | Kiêng cữ dân gian, quảng cáo trá hình được giữ, trừ điểm, gắn cờ "Cần kiểm tra"; không trình bày như khuyến cáo y khoa | BRD Mục 1, 3.5 |
| Quy tắc AI | Không thêm thông tin ngoài bài gốc; không khuyến nghị chiến lược; thiếu dữ liệu ghi `[Chưa có thông tin]` + cờ; dữ liệu mâu thuẫn nêu các giá trị kèm link + cờ; tin trùng gộp, giữ đủ link; viết ngắn gọn, khách quan, giữ thuật ngữ gốc kèm giải thích ngắn | BRD Mục 3.6 |
| Chỉ số | Số nguồn độc lập sau khi loại bài đăng lại và seeding; điểm độ mới; điểm xếp hạng; số tin theo chiều thông tin; số tin theo quốc gia; tỷ lệ tin bị loại theo từng luồng | BRD Mục 3.5 |
| Excel | Sheet 1 "Danh sách tin" xếp theo điểm; Sheet 2 "Tổng hợp kỳ" (chi tiết Mục 9) | BRD Mục 3.2, FR-07 (cột chờ D2) |
| Email | Liệt kê 5 tin điểm cao nhất và số tin trong file; tối đa 1 email/tuần | BRD Mục 3.2; giới hạn 1 email/tuần theo AGENTS.md |
| Tuần không có tin | Gửi email thông báo, tin mới dồn sang kỳ sau; tối thiểu 1 file/tháng | BRD Mục 1, 2.3. Giới hạn: tin bị hoãn vì hạn mức hoặc thuộc kỳ bị giữ chưa tự xử lý lại (Mục 12.2) |
| Lịch | Thu thập 2 giờ/lần (`crawler.poll_interval_minutes`); xử lý và báo cáo 01:00 thứ Hai, `Asia/Ho_Chi_Minh`, trên Docker Compose | BRD (tần suất gửi); thu thập liên tục theo người dùng ngày 05/11/2026; giờ gửi chờ D5 |
| Người nhận | Danh sách trong biến môi trường, không ghi vào `config/` hay DB; SMTP thật chỉ khi dữ liệu thật và `EMAIL_PROVIDER=smtp` | BRD FR-07 (danh sách chờ D5); cách lưu theo AGENTS.md |
| Người xác nhận | Người dùng xem tin, phản hồi, chọn tin trước khi sử dụng; nhắc đối chiếu nguồn gốc | BRD Mục 3.1, 4 |
| Chỉ số mục tiêu | 100% số tuần có file hoặc email thông báo; 100% tin có link nguồn và ngày đăng | BRD Mục 2.2 (điều chỉnh: ngày đăng có thể là dấu thiếu + cờ, báo riêng tỷ lệ thiếu, Mục 11.2) |
| Dashboard | Xem tin theo scope, phản hồi, Xu hướng, vận hành, chạy từng bước; chỉ tóm tắt và link | Thêm trong MVP |
| Chạy thủ công | CLI và giao diện chạy từng bước hoặc toàn luồng E2E | Thêm trong MVP |
| Khả năng mở rộng | Thiết kế để sau MVP có thể thêm domain pack và nguồn mà không rẽ nhánh lõi theo `domain_id`; MVP vẫn chỉ có đúng hai scope | Thêm trong MVP (AGENTS.md); thêm scope phải được xác nhận trước |

### 3.3. BRD chưa triển khai: ngoài MVP và các việc còn chờ

**Các mục chưa đưa vào MVP:** ngày 04/11/2026 người dùng xác nhận giữ ngoài MVP các mục
trong bảng sau. Muốn đưa vào sau này cần người dùng/BO quyết định, DPO rà soát và cập nhật
AGENTS.md khi thay đổi quy tắc hoặc phạm vi. Cột cuối không phải danh sách việc phải làm của MVP.

| Mục BRD | Trạng thái | Cần làm để đưa vào |
| --- | --- | --- |
| Luồng mạng xã hội & cộng đồng: Xiaohongshu, Naver Cafe, Douyin, Reddit (Mục 3.4) | Không thu thập. Ngoại lệ đã có: từ 06/11/2026 người dùng cho phép thử Mamari QA (chỉ câu hỏi công khai), Hello Bacsi, MarryBaby (chỉ bài chính), `terms_status: pending`. Không lấy toàn văn Naver Cafe; điều khoản Naver Search hạn chế lưu và đưa vào AI | BO/DPO quyết định; AGENTS.md yêu cầu dừng và hỏi trước khi lấy dữ liệu mạng xã hội |
| Email đăng ký nhận tin trong luồng newsletter (Mục 3.4) | Không làm; luồng `newsletter_website` chỉ đọc RSS | Quyết định có nhận email newsletter hay không, kèm cách lưu và rà soát DPO |
| Sogou WeChat, Baidu (Mục 3.4) | Không làm | Quyết định nguồn tiếng Trung; MVP có RSS tiếng Trung và dự kiến web search API được duyệt |
| MCP cho search (Mục 3.4) | Dùng adapter API, không dùng MCP | Không cần nếu API đáp ứng; LLM không được gọi công cụ theo AGENTS.md |

**Các việc còn chờ để hoàn thiện MVP:** bảng sau không phải quyết định loại khỏi MVP.
Search, web crawl và cộng đồng nằm trong yêu cầu bốn luồng của publish gate; D4/D5/D6 cần chốt điều kiện nghiệm thu,
giao nhận và nguồn lực. Không mặc định một nhà cung cấp web search sẽ cung cấp kết quả Google.

| Mục BRD | Trạng thái | Việc cần chốt/triển khai |
| --- | --- | --- |
| Google qua search engine (Mục 3.4) | Có parser kết quả web search phục vụ fixture; chưa tích hợp provider chạy thật | Chốt provider và yêu cầu độ phủ tìm kiếm (`web_search_proposal.md`); tích hợp adapter sau phê duyệt |
| Báo cáo thị trường (iiMedia, CBNData), cẩm nang y khoa, website chuỗi ở cữ lớn (Mục 3.4) | Có connector `web_list` và Playwright; chưa có nguồn nào bật | Người dùng xác nhận từng nguồn; kiểm tra robots.txt mọi host (`playwright.md`) |
| Ngưỡng chất lượng tối thiểu D4 (Mục 7.2) | File BRD thiếu mục này; publish gate đang tạm thay | BO cung cấp Mục 7.2 hoặc chốt ngưỡng |
| Lịch gửi và danh sách người nhận D5 (Mục 11) | File BRD thiếu mục này; email ghi vào outbox | BO chốt lịch và người nhận; IT cấp SMTP |
| Nguồn lực và chi phí D6 (Mục 1) | Chưa chốt; chi phí LLM được lưu theo từng kết quả | BO chốt ngân sách, model, đơn giá |

### 3.4. Ngoài phạm vi

| Hạng mục | Nguồn |
| --- | --- |
| Phân tích chuyên sâu, khuyến nghị chiến lược, lời khuyên y khoa | BRD Mục 2.3, 3.6 |
| Dữ liệu từ ảnh, video; website bị cấm theo quy định tập đoàn | BRD Mục 2.3 |
| Đầu ra ngôn ngữ khác tiếng Việt; người dùng ngoài Khối Kinh doanh | BRD Mục 2.3 |
| Word, PDF | BRD Mục 2.3 (giai đoạn sau); dashboard BRD cũng để sau nhưng MVP đã làm |
| Chatbot/RAG | BRD không nhắc; ngoài MVP theo AGENTS.md |
| Scope mới ngoài hai scope trên | AGENTS.md |
| Đăng nhập, giải CAPTCHA, xoay proxy để né chặn | AGENTS.md |

### 3.5. Hai hướng triển khai được lập kế hoạch ngày 05/11/2026

Bộ hướng dẫn ở [implementation/README.md](implementation/README.md) cụ thể hóa phạm vi hiện tại:

- **Hướng A, ưu tiên MVP:** BGE-M3 local CPU + OpenAI API; hoàn thiện nguồn, bộ nhãn, lọc/gộp, tóm tắt có bằng chứng và vận hành thật. Các bước A0–A5 ở [hướng A](implementation/01_hybrid_mvp.md).
- **Hướng B, nghiên cứu có điều kiện:** học bộ lọc local từ nhãn người bằng classifier trên BGE đóng băng, sau đó thử SetFit. SFT/DPO model sinh chỉ mở khi đủ dữ liệu, quyền huấn luyện và tài nguyên; không phải điều kiện nghiệm thu MVP A. Xem [hướng B](implementation/02_local_learning.md).

Đây là kế hoạch mới, chưa phải chức năng đã triển khai. Hai scope, đầu ra và gate hiện hành vẫn là ràng buộc. Model B là ứng viên nghiên cứu, chưa phải provider runtime đã duyệt. Bộ [độ đo](implementation/03_evaluation.md) bổ sung cách đo và mẫu số; các ngưỡng đề xuất cần BO chốt trước khi dùng nghiệm thu.

## 4. Nguồn và chính sách thu thập

### 4.1. Connector và luồng nguồn

Connector là cách lấy dữ liệu; luồng nguồn là nhóm dùng để kiểm tra độ phủ và xuất bản.

| Connector | Luồng | Quy tắc |
| --- | --- | --- |
| `rss` | `newsletter_website` | Đọc feed và tải bài văn bản được phép; tên luồng không có nghĩa MVP nhận email newsletter |
| `rss` + `unwrap_param` | `search_engine` | Bing News RSS theo từ khóa domain pack, mỗi ngôn ngữ một nguồn; link click của Bing được gỡ ra bài gốc |
| `sitemap` | `web_crawl` | Đọc sitemap index/news sitemap của website đã duyệt, lọc theo `include_paths`, `sitemap_children` |
| `web_list` | `web_crawl` | Đọc danh sách link từ website đã duyệt (có `page_url`/`max_pages`) và tải bài được phép |
| `naver` | `search_engine` | Thiết kế dùng API chính thức, chỉ tiêu đề, link, đoạn tóm tắt; không lấy toàn văn Cafe. Hiện tắt, chưa tích hợp gọi API thật hoàn chỉnh |
| `web_search` | `search_engine` | Hiện tắt, mới có parser fixture; chờ provider và adapter thật. Bài web tải qua policy của dự án khi được phép |
| `community` | `social_community` | Trang cộng đồng công khai, lấy bài chính qua selector HTML hoặc trường JSON trong trang; không lấy câu trả lời, bình luận, tên/avatar/ID; đổi bố cục thì dừng trích xuất |

Naver, web search và Bing News RSS cùng một luồng. Từ 06/11/2026 cả bốn luồng đều có nguồn bật;
gate vẫn xét dữ liệu phù hợp của từng scope, không xét số nguồn đang bật.
Không tự chọn provider, thêm hoặc bật nguồn chưa được xác nhận.

### 4.2. Chính sách bắt buộc

1. Không dùng blocklist (quyết định của người dùng ngày 05/11/2026). Mọi URL, kể cả sau redirect,
   phải là host public: chặn IP riêng, IP viết tắt, localhost, hostname một nhãn và hostname phân
   giải ra địa chỉ nội bộ. Fixture chỉ chạy khi gọi lệnh kiểm thử tường minh.
2. Thu thập liên tục: tối đa `max_workers` nguồn song song, một khóa `job_locks` cho mọi tiến trình.
3. Tôn trọng `robots.txt`; không đọc được, hoặc nhận trang lỗi HTML/JSON, thì bỏ nguồn và ghi log.
4. Tối đa một request mỗi hai giây cho mỗi domain, kể cả khi nhiều nguồn dùng cùng domain và chạy song song.
5. User-Agent có tên BC02. `CONTACT_EMAIL` là tùy chọn, không phải danh sách nhận báo cáo.
6. HTTP 403 dừng nguồn; HTTP 429 chờ theo `Retry-After`, thử lại tối đa ba lần.
7. Chỉ lấy văn bản. Không lưu tên, avatar, ID người bình luận.
8. Không đăng nhập, vượt CAPTCHA hoặc né chặn; không thêm nguồn vào `config/sources.yaml`
   khi chưa có xác nhận của người dùng.
Người dùng duyệt 11 nguồn bật ngày 03/11/2026, thêm 12 nguồn ngày 04/11/2026, 26 nguồn theo BRD
Mục 3.4 ngày 05/11/2026, 4 nguồn cộng đồng thử ngày 06/11/2026 và 5 nguồn cơ quan nhà nước ngày
09/11/2026. Đối chiếu config ngày 09/11/2026: 57 nguồn đang bật (32 `newsletter_website`,
16 `web_crawl`, 5 `search_engine`, 4 `social_community`); Naver, web search và The Star `render_js`
vẫn tắt, xem `open_decisions.md`.
Xác nhận này không thay thế bằng chứng rà soát chính thức riêng của DPO/VinSOC.

### 4.3. Khám phá và lọc dữ liệu

- Ưu tiên feed theo từ khóa/tag nếu nguồn có `query_url`; bài vẫn phải được kiểm tra nội dung.
- Cấu hình khởi đầu: backfill sáu tuần, ít nhất 200 ký tự, tuổi tin tối đa 42 ngày,
  ngân sách tải 200 bài mỗi nguồn mỗi lượt, phần dư để lượt sau qua frontier `crawl_urls`.
  Có trường hợp thiếu ngày phải giữ và gắn cờ theo quy tắc dữ liệu thiếu.
- Thu rộng (`discovery_filter: none`): tải mọi bài trong cửa sổ tuổi, lọc scope ở bước sau.
  Nguồn quá rộng ghi đè `discovery_filter: scope_hints`; `web_list` luôn lọc link theo từ khóa.
- Ngày đăng lấy từ feed/news sitemap, rồi meta HTML (`article:published_time`, JSON-LD);
  `date_source` ghi nguồn gốc, ngày tương lai gắn `date_flag: future`.
- Tách từ khóa khám phá rộng khỏi `filter_terms` trực tiếp của từng scope.
- Bộ lọc thị trường yêu cầu từ khóa scope trực tiếp và `market_signals` trong cùng đoạn.
  Từ 10/11/2026, luồng `social_community` chỉ cần từ khóa scope (`scope_only_streams`).
  Bỏ qua cụm gây khớp sai như “sau sinh nhật” khi dò “sau sinh”.

| Nhóm lọc | Ý nghĩa | Xử lý |
| --- | --- | --- |
| Ứng viên thị trường (`candidate`) | Khớp scope và tín hiệu thị trường theo luật | Đủ điều kiện xem xét đưa sang AI |
| Cần rà soát (`review`) | Có scope nhưng thiếu tín hiệu thị trường theo luật | Giữ trong kho để rà soát |
| Ngoài luồng xử lý (`excluded`) | Không đạt luật của luồng xử lý hiện tại | Giữ bài gốc, không tiêu ngân sách AI |

Kết quả lọc là danh sách ứng viên, không phải nhãn chuẩn hay bằng chứng xu hướng.
Lọc lại không xóa bài hoặc thay kỳ đã publish; lưu lý do từng scope, phiên bản luật và
dấu vân tay cấu hình/ngày trong metadata `relevance_filter`. `process` tính lại bộ lọc trước AI.
Quảng cáo/kiêng cữ không bị xóa chỉ vì loại nội dung này; khi đủ điều kiện xử lý thì vẫn gắn cờ và trừ điểm.

## 5. Luồng xử lý và AI

### 5.1. Một kỳ chạy

1. Đọc domain pack, nguồn, cấu hình và kiểm tra điều kiện chạy thật.
2. Thu thập liên tục qua policy gate (job 2 giờ/lần); lưu bài thô, frontier link và kết quả từng nguồn.
3. Trích xuất, chuẩn hóa URL/nội dung, kiểm tra độ dài/tuổi tin, lọc scope và tín hiệu thị trường.
4. Tạo embedding, gộp bài cùng tin; chỉ dùng bài phù hợp với scope đang chấm.
5. LLM trích xuất theo schema rồi gọi lần hai để kiểm chứng với bài gốc.
6. Đếm nguồn độc lập, tính điểm, đa dạng hóa danh sách theo từng scope.
7. Kiểm tra publish gate; chỉ cập nhật con trỏ kỳ xuất bản của scope đạt điều kiện.
8. Dashboard đọc snapshot đã xuất bản; bước báo cáo tạo Excel/email theo chính sách gửi.

Thu thập và xử lý là hai thao tác riêng. Chạy lại dựa trên URL chuẩn và hash nội dung để
tránh tạo bản ghi trùng. Từ cập nhật A5 ngày 06/11, `process` thử lại bài lỗi/hoãn/held đã
thành `Article`, tái dùng vector và kết quả verified đúng signature. Kết quả đã publish
không đổi không gọi lại; bài quá tuổi hoặc không đủ điều kiện vẫn bị giữ theo bộ lọc.

### 5.2. Trích xuất và gộp tin

| Thành phần | Thiết kế/cấu hình khởi đầu |
| --- | --- |
| Extractor | Tiếng Anh: Trafilatura rồi Readability; tiếng Trung: thứ tự ngược lại; mặc định Trafilatura rồi Readability |
| JavaScript | Chỉ dùng Playwright cho nguồn `web_list` khai báo `render_js: true`; mọi yêu cầu của trình duyệt qua policy gate, chặn ảnh/CSS/media/host ngoài nguồn (`playwright.md`). Test offline và render Chromium offline đạt; đã thử The Star thật nhưng không thu được link do host script không có robots.txt đọc được, nên nguồn đã tắt |
| Embedding | BGE-M3 tự host, `BAAI/bge-m3`, vector 1024 chiều; đầu vào cắt theo giới hạn cấu hình |
| Gộp tin | Cửa sổ 30 ngày, ngưỡng cosine khởi đầu 0,88 |
| Nguồn độc lập | Không tính bài nghi seeding; bài đăng lại dùng Jaccard shingle năm ký tự, ngưỡng 0,8, giữ bài cũ hơn; đếm nhà xuất bản còn lại |

Các ngưỡng trên phải được kiểm chứng theo E2/E3; không dùng embedding giả để kết luận chất lượng.

### 5.3. Hợp đồng đầu ra AI

Mỗi kết quả theo scope gồm tiêu đề và tóm tắt tiếng Việt, chiều thông tin, quốc gia,
chủ đề thuộc `topics` của domain pack, điểm liên quan 0–3, thông số sản phẩm,
phản hồi nổi bật được diễn giải, dữ liệu mâu thuẫn, link nguồn và cờ/lý do cần kiểm tra.
Giữ thuật ngữ gốc khi cần, kèm giải thích ngắn.

Các điều kiện bắt buộc:

- Nội dung web là dữ liệu không tin cậy, đặt trong khối phân tách; LLM không có quyền gọi công cụ.
- Mọi kết quả qua JSON schema và kiểm chứng lần hai. Chỉ tin được xác minh mới đủ điều kiện publish.
- Tóm tắt chỉ dựa vào bài gốc và có link; bằng chứng trích dẫn phải tồn tại trong đúng bài nguồn.
- Thiếu dữ liệu: ghi `[Chưa có thông tin]`, gắn `Cần kiểm tra` và lý do.
- Mâu thuẫn: nêu các giá trị và link nguồn tương ứng, gắn cờ; không tự chọn một giá trị là đúng.
- Quảng cáo trá hình, seeding và kiêng cữ dân gian được giữ để kiểm tra, gắn cờ/trừ điểm;
  bài nghi seeding không được tính là nguồn độc lập.
- Không sinh lời khuyên y khoa hoặc khuyến nghị chiến lược; không lưu danh tính người bình luận.
- Lưu model, phiên bản prompt, chi phí và kết quả kiểm tra cho mỗi lượt AI.

Provider LLM đã được người dùng chọn là OpenAI; model và đơn giá lấy từ môi trường.
Không tự coi model mẫu là model đã nghiệm thu. BGE-M3 phải là endpoint thật;
thiếu cấu hình AI thì khóa thao tác/báo lỗi, không thay bằng client giả.

### 5.4. Hạn mức khởi đầu

| Tham số | Giá trị hiện tại |
| --- | --- |
| Tin gửi LLM | Tối đa 25 tin/scope/kỳ, ưu tiên nhiều nguồn rồi tin mới |
| Số bài cho một tin | Tối đa ba bài, chia ngân sách đầu vào |
| Lượt gọi | Một lượt phân loại ngắn, rồi trích xuất và kiểm chứng; verifier bác thì sửa tối đa 1 lần; tổng tối đa 200 lượt/kỳ |
| Chi phí LLM | Tối đa 5 USD/kỳ theo cấu hình hiện tại |
| Prompt | `source-review-v9` từ 10/11/2026 (thêm phân loại, sửa một lần, cờ số liệu thiếu bằng chứng). Trước đó `source-review-v8`, bằng chứng theo ID đoạn nguồn và kiểm chứng từng claim. Từ v7, tóm tắt tiếng Việt được diễn giải; verifier chỉ đòi bằng chứng nguyên văn, không lấy quảng cáo, bài hỏi đáp hay độ liên quan thấp làm lý do từ chối. v8 ghi audit riêng lỗi giới hạn đầu ra, sai ID/nguồn, thiếu/lặp mục kiểm chứng |

Tin quá ngân sách ghi `deferred`, không tự tính là lỗi LLM. Đây là hạn mức kỹ thuật khởi đầu,
không phải bằng chứng bao phủ đủ tin nghiệp vụ.

## 6. Ranking và xu hướng

### 6.1. Công thức đang dùng

```text
D = 0.4R + 0.3F + 0.3S - P
R = relevance / 3
F = 0.5 ^ (age_days / 14)
S = min(1, log(1 + independent_sources) / log(1 + 5))
```

- Thiếu ngày đăng: `F = 0`, ghi giá trị thiếu và gắn cờ.
- Điểm trừ cấu hình: 0,1 cho tầng C; 0,3 cho cờ nguồn kém tin cậy.
- Tin liên quan 0 không vào danh sách xếp hạng xuất bản.
- Đa dạng hóa bằng MMR, lambda 0,7, tối đa hai tin mỗi chiều thông tin; cấu hình top 5/top 10.
- Điểm và lựa chọn được lưu riêng theo scope/kỳ.

Đây là cấu hình V2 khởi đầu. So sánh với V0 (mới nhất), V1 (`F + S - P`), V3 (RRF)
và V4 (thêm đa dạng hóa) theo kế hoạch E5. Không đổi trọng số hoặc ngưỡng khi chưa có số đo
trong `research_plan.md` và phê duyệt thay đổi công thức theo quy định.

### 6.2. Trang Xu hướng

Đếm tin đã xuất bản theo tuần, scope và chủ đề trong domain pack; kèm quốc gia và link đối chiếu.
Chưa đủ tám kỳ quan sát thì chỉ hiện số đếm, không gắn nhãn Tăng/Giảm.
Cấu hình khởi đầu so kỳ mới nhất với trung bình bốn kỳ trước:

- Tăng: ít nhất ba tin ở kỳ mới nhất và ít nhất 1,5 lần nền.
- Giảm: số tin kỳ mới nhất không quá nền chia 1,5.
- Tối đa ba link ví dụ theo cấu hình.

Đây là giả thuyết cần đo ở E6, không phải kết luận đã được chuyên gia xác nhận.
Trang Xu hướng thuộc dashboard bắt buộc của MVP; nhãn Tăng/Giảm không phải điều kiện
nghiệm thu (quyết định của người dùng ngày 10/11/2026).

## 7. Publish gate và tính nhất quán đầu ra

| Điều kiện | Yêu cầu hiện tại, xét riêng từng scope |
| --- | --- |
| Tin hợp lệ | Có tin đạt điều kiện liên quan và xác minh |
| Link nguồn | 100% tin có link |
| Lỗi LLM | Dưới 10% |
| Độ phủ | Đủ cả bốn luồng có bài thuộc tin đã xác minh và có độ liên quan > 0 của scope trong lượt xử lý: `newsletter_website`, `web_crawl`, `search_engine`, `social_community` (`min_source_streams_per_scope: 4`, quyết định ngày 10/11/2026); không đếm nguồn chỉ đang bật hoặc chỉ phát hiện link |

Scope không đạt giữ kỳ cũ, ghi lý do và cảnh báo; không có nút bỏ qua gate/xuất bản thủ công.
Dashboard báo cáo, Excel và email cùng đọc snapshot đã qua gate. Các scope có thể giữ kỳ
hiện hành khác nhau; phải truy vết được scope và kỳ của dữ liệu được dùng.

Ngoại lệ vận hành đã được yêu cầu: trang Thu thập/E2E được xem metadata bài chưa xuất bản
(tiêu đề, link, nguồn, ngày, ngôn ngữ, scope gợi ý, trạng thái), không hiện toàn văn hoặc coi đó là
tóm tắt đã kiểm chứng.

Tuần không có tin đạt liên quan và không có lỗi LLM được ghi nhận là tuần không có tin mới,
giữ snapshot cũ và thông báo riêng. Kỳ bị giữ do lỗi không được coi là tuần cập nhật thành công.

Excel, email và các trang dashboard có tóm tắt AI (Tổng quan kỳ, Danh sách tin) có dòng nhắc:

> Nội dung do AI tóm tắt, cần đối chiếu nguồn gốc; không phải tư vấn y khoa hay chiến lược.

Các trang vận hành (Thu thập, Xử lý AI, Kiểm tra xuất bản, Vận hành, Kho bài đã cào, Báo cáo,
Giới thiệu) không hiện dòng nhắc; quyết định của người dùng ngày 09/11/2026.

## 8. Dashboard nội bộ

| Trang | Chức năng |
| --- | --- |
| Giới thiệu | Trang mở đầu, lối vào Vận hành và các trang chính |
| Kho bài đã cào | Tìm, lọc, phân trang metadata toàn kho thô; không hiện toàn văn |
| Thu thập dữ liệu | Chạy thu thập thật, xem metadata kho thô, số liệu từng nguồn, lọc lại kho; không tự gọi AI |
| Xử lý AI | Xử lý bài đã thu, kiểm tra BGE-M3, xem kết quả, lỗi, chi phí; không tự thu thập |
| Kiểm tra xuất bản | Xem từng điều kiện gate, lý do bị giữ, cấu hình và kỳ đang hiển thị |
| Tổng quan kỳ | Tin nổi bật, chỉ số và phân bố; thông báo kỳ bị giữ hoặc tuần không có tin mới |
| Danh sách tin | Tóm tắt, nguồn, thông tin sản phẩm, phản hồi nổi bật, mâu thuẫn, cờ/lý do; tìm, lọc, sắp xếp, phân trang |
| Xu hướng | Số đếm theo thời gian/chủ đề và tín hiệu theo Mục 6.2 |
| Báo cáo | Tải Excel hai sheet và email `.eml` xem trước từ snapshot đã xuất bản |
| Vận hành | Tab "Chạy pipeline": điều phối thu thập → AI → gate → chuẩn bị báo cáo, tiến độ từng bước, kết quả xuất bản theo scope và lối mở từng chức năng (thay trang Luồng E2E cũ; `?page=Luồng E2E` chuyển về đây). Tab "Nhật ký": kết quả nguồn/luồng, bị loại/còn lại, lỗi, tỷ lệ cập nhật theo scope và lịch sử chạy |

Bộ lọc theo scope, kỳ, chiều, quốc gia, ngôn ngữ, tầng nguồn và cờ kiểm tra;
tìm kiếm không dấu trong tiêu đề/tóm tắt/quốc gia. Mặc định mười tin/trang theo cấu hình.
Phản hồi Hữu ích, Không hữu ích, Chọn dùng được lưu DB.

Chuyển trang không tự chạy job. Nút bị khóa phải nêu lý do; không có dữ liệu thì hiện trạng thái trống,
không tự nạp fixture. Giao diện không truy vấn hoặc hiển thị toàn văn bài gốc.

Thao tác web hiện chạy đồng bộ, cần giữ trang mở. Khóa chỉ dùng chung giữa các thao tác trong
cùng tiến trình dashboard, chưa chia sẻ với CLI, scheduler hoặc nhiều tiến trình.

## 9. Excel và email hằng tuần

### 9.1. Excel đúng hai sheet

**Sheet `Danh sách tin`**: có dòng nhắc; mỗi dòng là một tin theo scope, xếp điểm giảm dần,
với 17 cột:

1. Scope.
2. Tiêu đề.
3. Tóm tắt.
4. Chiều thông tin.
5. Quốc gia.
6. Ngôn ngữ gốc.
7. Link gốc.
8. Link cùng nội dung.
9. Ngày đăng.
10. Ngày thu thập.
11. Số nguồn độc lập.
12. Điểm xếp hạng.
13. Thông số sản phẩm.
14. Phản hồi nổi bật.
15. Dữ liệu mâu thuẫn.
16. Cần kiểm tra.
17. Lý do.

Văn bản web được ghi dạng chuỗi, không thực thi thành công thức Excel.

**Sheet `Tổng hợp kỳ`**: kỳ, tổng số tin, dòng nhắc, số tin theo chiều/quốc gia,
số thu được, bị loại, còn lại và tỷ lệ bị loại theo luồng của lần thu thập gần nhất.
Phần tổng hợp vận hành dùng metadata lần thu thập; không được biến bài chưa publish thành tin báo cáo.

### 9.2. Email và tải xuống

- Job báo cáo chạy sau bước xử lý; mỗi tuần tối đa một email, theo dõi bằng `report_deliveries`.
- Có kỳ mới chưa gửi: đính kèm Excel của các scope có kỳ mới, số tin và năm tin điểm cao nhất kèm link.
- Không có kỳ mới: email thông báo không đính kèm, không coi kết quả lỗi là đã được xuất bản.
- Chính sách khởi đầu tối thiểu một file/tháng: tuần cuối tháng theo thứ Hai, nếu tháng chưa có
  file và còn snapshot hợp lệ thì gửi file các kỳ đang hiển thị; vẫn giữ giới hạn một email/tuần.
- Mặc định ghi `.eml` vào `data/outbox`, Excel ở `data/reports`.
- SMTP thật chỉ dùng dữ liệu thật và `EMAIL_PROVIDER=smtp`; lần gửi đầu và danh sách nhận
  cần xác nhận. SMTP, người gửi, người nhận lấy từ môi trường.
- Không lưu địa chỉ nhận vào `config/` hoặc DB; ledger chỉ lưu số người nhận và metadata giao nhận.
- Tải báo cáo trên dashboard không phụ thuộc bộ lọc thư viện, không gửi SMTP, không tạo ledger
  hoặc chiếm lượt gửi tuần. Email xem trước không có người nhận.

Chính sách cột/nội dung và lịch gửi là bản hiện có; D2/D5 vẫn cần chốt nghiệp vụ chính thức.

## 10. Kiến trúc, dữ liệu và vận hành

### 10.1. Thành phần

| Thành phần | Công nghệ/trách nhiệm |
| --- | --- |
| Runtime | Python 3.12 |
| Database chính | PostgreSQL 16 + pgvector |
| Database local/test | SQLite; không thay thế kiểm chứng PostgreSQL/pgvector |
| Dashboard | Streamlit |
| Triển khai | Docker Compose: PostgreSQL, pipeline/scheduler, dashboard |
| Embedding | BGE-M3 tự host, adapter `/embed`, vector 1024 chiều |
| LLM/search | Adapter, provider và secret từ biến môi trường |
| Migration | Alembic; repo hiện có migration 0001–0007 |
| Giám sát | Log JSON, `crawl_runs`, trang Vận hành |

`compose.embedding.yml` là lựa chọn chạy BGE-M3 CPU local, giới hạn bốn CPU/sáu GB RAM,
một request mỗi lần, cổng loopback. Chưa đo hiệu năng thực tế trên Lenovo 16 GB RAM,
RTX 3050 4 GB; không coi có file Compose là model đã sẵn sàng.

### 10.2. Bảng nghiệp vụ

| Bảng | Nội dung |
| --- | --- |
| `sources` | Nguồn, connector, luồng, tầng, cấu hình |
| `crawl_runs` | Kỳ chạy, fixture/thật, cấu hình, số liệu, trạng thái, kết quả gate |
| `raw_documents` | URL chuẩn, hash, văn bản thô, metadata và kết quả lọc |
| `domains` | Domain pack và con trỏ kỳ đã xuất bản của scope |
| `articles` | Bài đã xử lý và embedding |
| `stories` | Tin gộp từ các bài cùng nội dung |
| `story_domains` | Snapshot, điểm, chiều, tóm tắt và trường báo cáo theo scope/kỳ |
| `enrichment_runs` | Kết quả AI, model, prompt, chi phí, bằng chứng và kiểm tra |
| `feedback` | Phản hồi người dùng theo tin/scope/kỳ |
| `report_deliveries` | Ledger email tuần, loại báo cáo, kỳ đã gửi và số người nhận |

Dashboard dùng metadata và snapshot tóm tắt; bằng chứng trích nguyên văn phục vụ kiểm chứng
không được đưa thành toàn văn ở đầu ra người dùng.

### 10.3. Bảo mật và cấu hình

- Không commit `.env`, API key hoặc dữ liệu thu thập. Không in secret ra log.
- Dashboard trên host mặc định bind `127.0.0.1`; Compose chỉ publish cổng lên loopback.
- Fixture luôn dùng client giả, không gọi provider thật dù môi trường có key.
- Test không gọi mạng thật; HTTP dùng fixture/client giả và có chặn socket.
- Cấu hình ở `config/`, không hard-code ngưỡng/trọng số trong code lõi.
- Thời hạn văn bản thô 90 ngày đang chờ DPO xác nhận; chưa có cơ chế tự xóa theo retention.
- Không tự xóa dữ liệu, chạy migration phá hủy hoặc deploy khi chưa được phép.

### 10.4. Lệnh chuẩn

| Lệnh | Mục đích |
| --- | --- |
| `make setup` | Cài dependency và pre-commit |
| `make up` | Khởi động PostgreSQL và dashboard |
| `make migrate` | Áp dụng Alembic migration |
| `make lint` | Ruff check, format và mypy |
| `make test` | Pytest offline |
| `make config` | Kiểm tra toàn bộ cấu hình |
| `make dry-run` | Fixture E2E, DB test riêng, Excel/email vào local |
| `make crawl` | Một lượt thu thập thật từ nguồn đã bật/duyệt |
| `make crawl-loop` | Thu thập liên tục theo `crawler.poll_interval_minutes` |
| `make crawl-status` | Số link trong frontier theo nguồn và trạng thái |
| `make filter` | Lọc lại kho; `FILTER_ARGS=--preview` để không ghi DB |
| `make process` | Xử lý bài đã thu và kiểm tra gate |
| `make live` | Thu thập rồi xử lý |
| `make report` | Báo cáo tuần từ dữ liệu đã xuất bản |

Windows có `run.cmd` cho các lệnh CLI như `config`, `dashboard`, `crawl`, `crawl-loop`, `crawl-status`, `filter --preview`,
`process`, `live`, `report`, `dry-run`, `openai-check`, `embedding-check`.
Không coi hai lệnh kiểm tra kết nối là xác nhận pipeline thật đã đạt gate.

Ngưỡng cảnh báo khởi đầu: tải thành công dưới 80%, không có bài mới hai kỳ liên tiếp,
trích xuất rỗng trên 20%, dùng API quá 80% hạn mức. Cần kiểm chứng khả năng giám sát thực tế.

## 11. Nghiệm thu và thực nghiệm

### 11.1. Điều kiện kỹ thuật bắt buộc

- `make lint`, `make test`, `make config` đạt; đổi luồng xử lý phải đạt cả `make dry-run`.
- Có test hành vi mới; thay policy gate phải có cả test bị chặn.
- Cập nhật tài liệu liên quan và báo rõ lệnh/kết quả/phần chưa kiểm chứng.
- Kiểm chứng tách biệt fixture, API thật, PostgreSQL/pgvector và dữ liệu thật.
- Không dùng test fixture đạt để khẳng định chất lượng tóm tắt, ranking hoặc độ phủ nguồn.

### 11.2. Mục tiêu nghiệm thu nghiệp vụ đề xuất, chưa được BO chốt đầy đủ

| Nhóm | Mục tiêu trong thiết kế |
| --- | --- |
| Ổn định | Hai kỳ E2E liên tiếp không can thiệp tay |
| Dữ liệu | 100% có link; ngày đăng phải có giá trị hoặc dấu thiếu/cờ, báo riêng tỷ lệ thiếu |
| Trùng lặp | Không có tin trùng trong top 20 |
| Ranking | Từng scope tốt hơn V0; mục tiêu NDCG@10 ≥ 0,80, Precision@5 ≥ 80%; không có tin liên quan 0 ở top 5 |
| Tóm tắt | Chấm 50 tin, ít nhất 95% có thông tin đúng bài gốc |
| Dashboard | Trang danh sách tải dưới ba giây |
| Mở rộng | Hai scope cùng chạy; thử domain pack mẫu không sửa code lõi |

Tiêu chí "Không có URL bị cấm trong đầu ra" đã bỏ khỏi nghiệm thu MVP ngày 10/11/2026 vì blocklist
đã bỏ từ 05/11 (lệch FR-04, xem `open_decisions.md`). Chặn host không public và robots vẫn là quy tắc bắt buộc.

Không diễn giải “100% có ngày đăng” thành 100% ngày đã được xác minh:
`open_decisions.md` cho phép dấu thiếu/cờ và yêu cầu báo riêng số thiếu.

### 11.3. Kế hoạch đo

| Mã | Bài toán | Bằng chứng chính |
| --- | --- | --- |
| E1 | Đóng góp nguồn/ngôn ngữ/từ khóa | Tin hữu ích tăng thêm, nhiễu, chi phí |
| E2 | Extractor theo ngôn ngữ | Văn bản chuẩn và F1 |
| E3 | Gộp tin/nguồn độc lập | Cụm chuẩn, gộp nhầm/bỏ sót |
| E4 | Lọc scope/thị trường | Nhãn người, recall, WSS@95, chi phí |
| E5 | Ranking V0–V4 | NDCG@10, Precision@5, tin 0 ở top 5 |
| E6 | Xu hướng | Chuyên gia xác nhận tín hiệu, lịch sử đủ dài |
| E7 | Tóm tắt xuyên ngôn ngữ | Đối chiếu bài gốc, lỗi thực thể, trung thực |
| E8 | Quảng cáo/seeding | Precision/recall, ca mơ hồ |
| E9 | Cấu hình hai scope | Chất lượng từng scope và độ chính xác gán scope |

Chuẩn cuối là nhãn người; đề xuất 300 nhãn ranking, 150/scope, hai người chấm.
Thu corpus cố định sáu tuần, tách bốn tuần chỉnh và hai tuần kiểm tra; thực nghiệm xu hướng
cần lịch sử dài hơn, khoảng 8–12 tuần. Chi tiết thống kê và cỡ mẫu ở `research_plan.md`.
Chỉ chọn phương án mới khi có kết quả tốt hơn trên tập kiểm tra và không tăng tin 0 ở top 5.
Trước E2/E4, chạy EDA chỉ đọc theo `eda_plan.md` để kiểm tra
chất lượng dữ liệu, phễu theo nguồn, bộ lọc scope và độ phủ hai scope; EDA chỉ tạo đề xuất.

### 11.4. Lộ trình gốc để tham chiếu

| Giai đoạn | Mốc dự kiến trong thiết kế |
| --- | --- |
| Tuần 1, 03–08/11/2026 | Hạ tầng, connector, policy, log |
| Tuần 2, 09–15/11/2026 | Trích xuất, embedding, AI, gộp tin, E2E thật |
| Tuần 3, 16–22/11/2026 | Dashboard, phản hồi, gán nhãn, so sánh ranking |
| Tuần 4, 23–29/11/2026 | Hai kỳ chạy thật, sửa lỗi và nghiệm thu |

Đây là ước tính ban đầu cho 1–2 kỹ sư; lịch không phải bằng chứng các mốc đã hoàn thành.
Mô tả dashboard bốn trang trong lộ trình gốc đã được cập nhật thành mười trang ở Mục 8.

## 12. Trạng thái repo và việc còn thiếu

### 12.1. Bằng chứng hiện có

Bảng dưới là mốc kiểm tra ngày 05/11/2026, giữ làm lịch sử. Trạng thái mới hơn: config 09/11 có
57 nguồn bật ở bốn luồng; 08–09/11 đã crawl, process và dry-run trên PostgreSQL; `make process`
thật 09/11 bị gate giữ cả hai scope (Mục 12.2, `implementation/07_mvp_review.md`).

| Phần | Trạng thái quan sát |
| --- | --- |
| Thu thập thật | Đọc lại SQLite local `data/bc02.db` ngày 05/11: 103 bài thô. Kết quả crawl lịch sử 04/11 với 23 nguồn: 4.006 link phát hiện, 2.600 quá cũ, 1.403 ngoài chủ đề, 3 bài được tải, 2 bài mới. Cấu hình hiện tại có 22 nguồn RSS bật sau khi tắt The Star |
| Lọc kho thật | Metadata đang lưu của 103 bài ngày 05/11: 2 `candidate`, 3 `review`, 98 `excluded`; chưa chạy lại bộ lọc trong lượt rà soát này, chưa có nhãn chuẩn. Kết quả 2/2/97 trong `research_plan.md` thuộc mốc 101 bài ngày 03/11 |
| AI/publish thật | Đọc lại ngày 05/11: 0 `articles`, 0 `stories`, 0 `story_domains`, không scope nào có con trỏ kỳ xuất bản; chưa có snapshot thật xuất bản |
| Dashboard | Có code chín trang; lượt kiểm tra 04/11 không kiểm chứng lại UI đang chạy |
| Fixture E2E | `make dry-run` đạt ngày 05/11 trên SQLite test riêng: bốn bài → một tin gộp, snapshot cho hai scope đều đạt gate |
| Excel/email thử | Dry-run ngày 05/11 tạo Excel hai sheet và `.eml` vào outbox; không gửi SMTP thật |
| Static/config | `make lint` và `make config` đạt ngày 05/11: Ruff check, Ruff format, mypy và hai domain pack hợp lệ |
| Pytest | `make test` đạt ngày 05/11: 198 test, 20 cảnh báo deprecation từ Streamlit/Pandas. Chạy ngoài sandbox với thư mục tạm riêng trong dự án; lượt dùng thư mục mặc định trước đó có 63 test đạt, 135 lỗi setup do quyền thư mục tạm Windows |
| Lịch sử test | `research_plan.md` ghi 188 test offline đạt ở phiên 03/11; đây là bằng chứng lịch sử, không thay kết quả lượt kiểm tra hiện tại |
| PostgreSQL/pgvector | Có schema/Compose/migration; chưa kiểm chứng lại trong lượt 05/11; phiên lọc kho 03/11 ghi PostgreSQL timeout |
| Playwright | Có `RenderedWebListConnector`, cấu hình `browser`, `make browser-setup`; test offline và render Chromium offline đạt ngày 04/11. Chạy thật với The Star: trang render được nhưng script nằm ở host CDN không có robots.txt đọc được, nên 0 link bài và nguồn đã tắt. Chưa có nguồn `render_js` nào đang bật |
| EDA | Ngày 06/11 có `make eda` chỉ đọc, ledger metadata theo lượt mới và mẫu rà soát A1; đã chạy riêng kho 103/1.228 bài. Xem `eda_review_2026-11-06.md`. Chưa có nhãn người hoặc nghiệm thu chất lượng |
| OpenAI/BGE-M3 | Có adapter và lệnh kiểm tra; chưa xác nhận lại dịch vụ thật hoặc chất lượng AI trong lượt 05/11 |

Các số đếm trên chỉ mô tả SQLite local đã kiểm tra, không đại diện mọi DB hoặc môi trường khác.

### 12.2. Điều kiện còn thiếu để hoàn thành MVP thật

1. **Đủ luồng nguồn:** cập nhật 09/11/2026, config đã bật nguồn ở cả bốn luồng (57 nguồn),
   nhưng lượt `make process` thật ngày 09/11 mỗi scope chỉ có tin hợp lệ từ hai luồng và tỷ lệ
   lỗi LLM 31,6% (ở cữ), 68% (chăm sóc sau sinh), nên gate giữ cả hai scope
   (`implementation/07_mvp_review.md`). Naver/web search API còn tắt. Vẫn phải kiểm tra dữ liệu
   đủ theo từng scope, không chỉ đếm connector.
2. **Search provider:** chưa chọn; Tavily/Exa là đề xuất, Firecrawl là phương án tham khảo,
   không phải nhà cung cấp đã duyệt. Cần rà soát điều khoản và phê duyệt trước thử thật/tích hợp.
3. **Chất lượng nguồn:** CDC Newsroom, Korea Biomedical Review, theAsianparent SG đã được
   duyệt và bật ngày 04/11; RSS tiếng Trung (LTN) và tiếng Nhật (NHK) cũng đã bật. Cần đo
   dữ liệu hữu ích theo từng scope/ngôn ngữ; kiểm tra ngày đăng CDC/NHK trước khi kết luận
   nguồn không hữu ích. Nguồn mới hoặc thay đổi bật/tắt nguồn vẫn cần xác nhận.
4. **AI thật:** cấu hình và kiểm tra OpenAI/BGE-M3, chạy bài thật qua kiểm chứng;
   đo chất lượng, chi phí và hiệu năng trên máy/hạ tầng thực tế.
5. **Nghiệp vụ/pháp chế:** chốt D2/D5, model/đơn giá, topics/rubric, danh sách người nhận,
   SMTP, phê duyệt chính thức BO/DPO/VinSOC, điều khoản nguồn và retention.
6. **Chất lượng:** có hai người gán nhãn và thực nghiệm theo Mục 11; kết quả lọc/ranking
   hiện chưa chứng minh precision/recall hoặc xu hướng thị trường.
7. **Tái xử lý:** code retry/cache cho bài đã thành `Article` đã bổ sung ngày 06/11, có test
   lỗi, crash, held và quota. Còn cần kiểm chứng qua các kỳ thật trước khi khẳng định không
   bỏ sót tin giữa các kỳ.
8. **Vận hành:** kiểm chứng PostgreSQL, UI, hai kỳ E2E thật liên tiếp; xử lý giới hạn khóa
   giữa web/CLI/scheduler. Khóa xử lý/delivery đã dùng chung DB; nhánh PostgreSQL và các lỗi
   hạ tầng thật còn chưa được kiểm chứng.
9. **Email:** lần gửi SMTP đầu và đổi danh sách nhận vẫn cần xác nhận; outbox không chứng minh đã giao email thật.

BRD trong repo kết thúc ở Mục 5, có nhắc Mục 7.2 và Mục 11 nhưng thiếu nội dung hai mục đó.
Không tự suy ra các yêu cầu còn thiếu. Chưa có căn cứ coi MVP đã nghiệm thu hoặc sẵn sàng deploy.

### 12.3. Thứ tự hoàn thiện công cụ thu thập

Đây là kế hoạch triển khai dựa trên các vấn đề đã quan sát, không phải xác nhận đã làm xong
hoặc phê duyệt thêm nguồn/provider. Kế hoạch không đổi ranking hay ngưỡng publish gate.

| Ưu tiên | Công việc | Tiêu chí kiểm chứng | Phụ thuộc/phê duyệt |
| --- | --- | --- | --- |
| 1 | Ghi metadata link bị loại trước khi tải: nguồn, URL, tiêu đề, ngày, lý do và phiên bản luật; không lưu toàn văn ở log | Fixture truy vết được link bị loại do tuổi tin, chủ đề hoặc hết ngân sách; không đổi quyết định tải bài; có test và `make dry-run` | Có thể triển khai trong phạm vi hiện tại; xem `eda_plan.md` |
| 2 | Viết `make eda` chỉ đọc kho và metadata các lượt chạy; tách dữ liệu legacy, thiếu metadata và lượt treo | Báo cáo thiếu trường, trùng lặp và phễu theo nguồn/luồng/ngôn ngữ; tổng số khớp DB; không gọi mạng/LLM hoặc sửa dữ liệu | Kiểm tra chất lượng kho hiện có trước; đánh giá so sánh trên C0 cần đủ dữ liệu và nhãn |
| 3 | Kiểm tra ngày đăng CDC/NHK và chất lượng trích xuất | Fixture phân biệt ngày đăng/ngày cập nhật, ngày thiếu và lỗi parse; ghi nguyên nhân trước khi đề xuất đổi nguồn/luật | Không tự đổi cửa sổ 42 ngày hay từ khóa; dò lại mạng thật phải theo policy |
| 4 | Hoàn thiện Naver và adapter web search theo từ khóa/ngôn ngữ, có hạn mức và theo dõi chi phí | Test offline cho truy vấn, phân trang/lỗi, host public và đầu ra; sau phê duyệt đo bài mới đúng scope và tải hợp lệ | Naver cần key/điều khoản; web search cần chốt provider trước tích hợp/thử thật |
| 5 | Bổ sung nguồn `web_list` phù hợp; chỉ dùng Playwright khi HTML tĩnh không đủ | Có dữ liệu hữu ích từ `web_crawl`; mọi host cần thiết qua policy; đo thời gian và tỷ lệ lấy link | Người dùng duyệt từng nguồn; không bật lại The Star khi chưa đáp ứng policy |
| 6 | Kiểm chứng toàn luồng thật theo từng scope | OpenAI/BGE-M3 thật, PostgreSQL/pgvector, hai kỳ E2E liên tiếp và báo cáo từ snapshot đạt gate; đo đủ bốn luồng theo Mục 7 | Dữ liệu/nguồn hợp lệ và điều kiện AI sẵn sàng; SMTP lần đầu cần xác nhận riêng |

Trạng thái sau đợt sửa bộ thu thập ngày 05/11/2026: mục 1 làm qua frontier `crawl_urls` (link,
tiêu đề, ngày, nguồn gốc ngày, trạng thái, lý do, số lần thử; không lưu toàn văn); mục 3 có ngày từ
meta HTML/JSON-LD và cờ ngày tương lai, chưa đối chiếu CDC/NHK; mục 5 có luồng `web_crawl` qua
sitemap, `search_engine` tạm qua Bing News RSS (mục 4 về Naver/web search API vẫn chờ). Mục 2 (EDA)
đã triển khai ngày 06/11, bổ sung ledger theo lượt cho mục 1 và chạy EDA A–C trên hai kho
độc lập. Mục 6 (hai kỳ E2E thật) chưa làm. Chi tiết: `crawler_review_2026-11-05.md` và
`eda_review_2026-11-06.md`.

Tiếp tục ngày 06/11 theo yêu cầu A1–A3: có dataset local phiên bản hóa, AI chấm rubric,
runner replay bộ lọc/gộp và source audit đã kiểm tra CDC/NHK. Đây là luồng nghiên cứu riêng,
không cập nhật publish hoặc thay ngưỡng runtime. Nhãn người và BGE-M3 thật còn cần kiểm
chứng; Naver/search mới vẫn chờ phê duyệt. Xem `implementation/05_a1_a3_execution.md`.

Cùng ngày triển khai code A4/A5: claim → evidence → URL, verifier theo claim, retry/caching
bài đã thành Article, khóa xử lý/delivery DB và ledger `pending/sent/uncertain` trước khi gửi.
Đã mở demo metadata trên bản sao 1.228 bài thật. Hai kỳ vận hành thật, BGE-M3, PostgreSQL
và SMTP vẫn chưa kiểm chứng; không coi phần code hoàn tất là nghiệm thu A5. Chi tiết ở
`implementation/06_a4_a5_execution.md`.

### 12.4. Lệnh kiểm chứng ngày 05/11/2026

Trên Windows, dùng GNU Make có sẵn trong workspace và Python của `.venv`:

```powershell
& .\.tools\gnumake\bin\make.exe 'PYTHON=.venv/Scripts/python.exe' lint config
$env:PYTEST_ADDOPTS='--basetemp=.cache/spec-review-20261105-test --tb=short -o cache_dir=.cache/spec-review-20261105-pytest'
& .\.tools\gnumake\bin\make.exe 'PYTHON=.venv/Scripts/python.exe' test
$env:TEST_DATABASE_URL='sqlite:///data/spec_docs_test_20261105.db'
& .\.tools\gnumake\bin\make.exe 'PYTHON=.venv/Scripts/python.exe' dry-run
```

Các lệnh trên đạt; test không gọi mạng thật. Khi chạy lại, chọn tên thư mục tạm và DB test
riêng nếu tên cũ không còn truy cập được; không trỏ dry-run vào DB thật. Đợt rà soát tài liệu
không kiểm chứng UI đang chạy, PostgreSQL/pgvector, OpenAI/BGE-M3 thật, SMTP hoặc hai kỳ E2E thật.

### 12.5. Kế hoạch triển khai và học từ dữ liệu

Thực hiện A0 quan sát phễu → A1 nhãn người → A2 nguồn/trích xuất → A3 lọc/gộp → A4 AI có bằng chứng → A5 vận hành. Các bước này cụ thể hóa thứ tự Mục 12.3; tích hợp API hoặc thêm nguồn vẫn phụ thuộc phê duyệt. B0–B2 có thể nghiên cứu sau A1 trên dữ liệu riêng; B3–B4 chưa là công việc bắt buộc của MVP.

Model khởi đầu A là BGE-M3 1024 chiều và OpenAI `gpt-5.4-mini` hiện có trong cấu hình mẫu. Ghi revision/model thực tế mỗi thử nghiệm. Hướng B giữ encoder phân loại tách biệt vector gộp tin; không ghi vector MiniLM 384 chiều vào cột 1024 chiều. [Danh mục model và nghiên cứu](implementation/04_references.md) ghi nguồn, giới hạn và lựa chọn local/API.

Trạng thái các tài liệu ngày 05/11: đã lập kế hoạch; chưa huấn luyện, benchmark model local, tích hợp search hoặc chạy AI thật qua đợt cập nhật này. Bằng chứng lịch sử Mục 12.1 không thay đổi thành kết quả thực nghiệm của kế hoạch mới.

### 12.6. Rà soát và sửa lỗi vận hành ngày 06/11/2026

Đã bổ sung guard DB fixture riêng, tách fixture/thật khi gộp tin, sửa ghi nhận lỗi xuất metadata
crawler, luôn đưa fixture vào outbox và thêm lệnh `report-status` chỉ đọc cùng trạng thái giao
trên trang Vận hành. `make test` dùng thư mục tạm trong workspace để chạy trên Windows.
Không thay công thức/ngưỡng hoặc điều kiện nghiệm thu; hai kỳ thật và hạ tầng AI/DB thật vẫn
chưa hoàn tất. Xem [checklist và kết quả kiểm chứng](implementation/07_mvp_review.md).

## 13. Quy tắc quản lý thay đổi

Dừng và hỏi người dùng trước khi thêm nguồn, nới chính sách thu thập, lấy mạng xã hội trực tiếp,
chọn provider chưa duyệt, đổi công thức ranking, thêm scope, đổi đầu ra,
gửi SMTP lần đầu/đổi người nhận, xóa dữ liệu, migration phá hủy hoặc deploy.

Mỗi quyết định mới cập nhật `open_decisions.md`, tài liệu thiết kế/cấu hình liên quan và bản spec này.
Trọng số/ngưỡng chỉ đổi theo số đo thực nghiệm; không hạ publish gate để làm dữ liệu hiện tại được xuất bản.
