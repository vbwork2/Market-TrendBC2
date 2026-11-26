# BC02 Market Trends — Đề cương Chuẩn bị HTML Slide Thuyết trình (Cập nhật 26/11/2026)

> Tài liệu Markdown chuẩn bị để dựng file HTML slide thuyết trình khoa học cho dự án **BC02 Market Trends** (BRD AI-RPT-BC02 v1.1 + mở rộng MVP đến ngày **26/11/2026**).
> Mọi số liệu được đối chiếu trực tiếp từ cơ sở dữ liệu PostgreSQL đang chạy ngày **26/11/2026** và các báo cáo kiểm chứng đến ngày 26/11/2026, tách bạch rõ dữ liệu thật, bộ golden giả lập và kiểm thử offline.

---

## Quy chuẩn dựng HTML Slide (Design & Presentation Blueprint)

- **Khổ khung (Canvas):** `16:9` cố định (`1600 × 900 px`), tự co giãn theo màn hình trình chiếu.
- **Thang chữ tối thiểu (hạn chế chữ nhỏ):**
  - Tiêu đề slide (`h1`): `36–40 px` (Inter Bold)
  - Thông điệp chính (`takeaway`): `18–20 px`
  - Nội dung chính, thẻ KPI & nhãn bảng ngắn: `16–18 px` (tuyệt đối không dùng chữ `< 14 px` trên slide)
  - Nhãn sơ đồ Mermaid / trục biểu đồ: `≥ 15 px`
- **Biểu diễn trực quan:**
  - Mọi quy trình/kiến trúc/quyết định dùng `mermaid` (`flowchart`).
  - Mọi phần **EDA & số đo** dùng `mermaid` (`xychart-beta`) trong Markdown và render sang **Chart.js / SVG** sắc nét khi xuất HTML (đính kèm giá trị trực tiếp trên đỉnh cột/điểm để đọc ngay không cần nheo mắt).
- **Bảng màu & Phong cách (theo `DESIGN.md` & `BC02_2011.html`):** Nền kem ấm `#FAF8F7`, thẻ trắng `#FFFFFF`, viền mảnh `#E8DDE0`, nhấn đỏ rượu `#7D2344`, xanh ngọc `#4E817C`, vàng hổ phách `#C59B4C`, chữ chính `#35252D`.
- **Tách riêng Ghi chú (Speaker Notes):** Toàn bộ phần `### Ghi chú diễn giả (Speaker Notes)` đưa vào ngăn ghi chú ẩn / Presenter View (bật/tắt bằng phím `N`), tuyệt đối không nhồi lên mặt slide.
- **Nguyên tắc mật độ:** Mỗi slide chỉ mang **1 thông điệp chính**, tối đa **1 sơ đồ** hoặc **1–2 biểu đồ** gọn thoáng.

---

## Slide 1 — Trang bìa: BC02 Market Trends
- **Thông điệp chính (Key Takeaway):** Hệ thống AI tự động thu thập, xác thực và hỏi đáp xu hướng thị trường mẹ & bé đa ngôn ngữ.
- **Gợi ý bố cục HTML:** Slide bìa toàn màn hình · Trái: Tiêu đề lớn + 4 phạm vi + tagline · Phải: 4 thẻ thông số cốt lõi.

### Nội dung hiển thị trên slide

**BC02 MARKET TRENDS**
*Hệ thống AI Tổng hợp, Xác thực & Hỏi đáp Xu hướng Thị trường Mẹ & Bé*

| Thuộc tính | Thông tin dự án |
| :--- | :--- |
| **4 Phạm vi (Scope)** | Ở cữ · Chăm sóc sau sinh · Dịch vụ thai sản · Hỗ trợ sinh sản (IVF) |
| **Đầu vào → Đầu ra** | 5 ngôn ngữ (Việt, Anh, Trung, Hàn, Nhật) → Tiếng Việt có nguồn đối chiếu |
| **3 Kênh đầu ra** | Dashboard nội bộ · Excel & Email tuần · Trợ lý Hỏi đáp RAG chỉ đọc |
| **Mốc cập nhật** | **26/11/2026** (BRD AI-RPT-BC02 v1.1 + Pilot MVP) |

### Ghi chú diễn giả (Speaker Notes)
- Giới thiệu bối cảnh dự án BC02 cho Khối Kinh doanh (VMEC): xuất phát từ nhu cầu theo dõi xu hướng dịch vụ, mô hình, giá cả và chính sách trong lĩnh vực mẹ & bé tại Việt Nam và các thị trường quốc tế trọng điểm (Hàn Quốc, Nhật Bản, Đài Loan, Trung Quốc, Mỹ).
- Nhấn mạnh 4 trụ cột xuyên suốt bài thuyết trình: **(1) Tự động hóa đa ngôn ngữ**, **(2) Kiểm chứng nghiêm ngặt chống bịa đặt**, **(3) Phân tích EDA & thực nghiệm định lượng minh bạch**, và **(4) Demo giao diện vận hành thực tế**.

---

## Slide 2 — Bài toán Nghiệp vụ & Thách thức Kỹ thuật
- **Thông điệp chính (Key Takeaway):** Theo dõi thủ công đa ngôn ngữ vừa chậm, vừa dễ sót xu hướng và gặp rủi ro tin kém tin cậy.
- **Gợi ý bố cục HTML:** 2 cột 55/45 · Trái: Sơ đồ Mermaid AS-IS vs Nút thắt · Phải: 3 thẻ thách thức.

### Nội dung hiển thị trên slide

```mermaid
flowchart LR
    A["Nguồn đa kênh, 5 ngôn ngữ<br/>(RSS, Web, Search, Cộng đồng)"] --> B["Thủ công (AS-IS)<br/>Tìm & dịch rời rạc khi cần"]
    B --> C1["Sót xu hướng quốc tế<br/>Không có lịch định kỳ"]
    B --> C2["Nhiễu: seeding, quảng cáo,<br/>kiêng cữ dân gian"]
    B --> C3["Rủi ro AI: ảo giác, sai số,<br/>tư vấn ngoài thẩm quyền"]
```

| Thách thức cốt lõi | Hệ quả nếu không giải quyết |
| :--- | :--- |
| **1. Phân mảnh & đa ngôn ngữ** | Khối Kinh doanh khó theo dõi kịp Nhật, Hàn, Trung, Đài Loan. |
| **2. Nhiễu & sai lệch đơn vị** | Quảng cáo trá hình lẫn tin thật; lỗi quy đổi đơn vị *vạn/ức* (만/万/억). |
| **3. Rủi ro tuân thủ & ảo giác AI** | Suy diễn số liệu, tư vấn y khoa/chiến lược, hoặc vi phạm `robots.txt` / SSRF. |

### Ghi chú diễn giả (Speaker Notes)
- Theo **BRD AI-RPT-BC02 v1.1** (20/10/2026), quy trình cũ hoàn toàn thủ công: khi có nhu cầu mới tự tìm kiếm, đọc, dịch và tổng hợp theo kinh nghiệm cá nhân.
- Thách thức kỹ thuật lớn nhất không phải là "gọi LLM tóm tắt", mà là **kiểm soát sai số đa ngôn ngữ** (ví dụ `350만원` bị dịch nhầm thành `350 triệu won` thay vì `3,5 triệu won`), phân biệt **tin thị trường thật** với bài hỏi đáp/quảng cáo trá hình, và đảm bảo **an toàn pháp lý** (chỉ thu văn bản công khai, không tư vấn y khoa hay chiến lược).

---

## Slide 3 — Giải pháp Tổng thể BC02
- **Thông điệp chính (Key Takeaway):** Một nguồn sự thật duy nhất đã qua Publish Gate phục vụ đồng thời Dashboard, Báo cáo tuần và Chatbot.
- **Gợi ý bố cục HTML:** Sơ đồ khối 3 tầng chiếm 65% phía trên · 4 thẻ nguyên tắc bất biến nằm ngang phía dưới.

### Nội dung hiển thị trên slide

```mermaid
flowchart LR
    S["Nguồn công khai đa kênh<br/>4 luồng · 5 ngôn ngữ"] --> P["Pipeline Tự động & Kiểm chứng<br/>Lọc · Gộp BGE-M3 · AI 2 lớp · Ranking"]
    P --> G{"Publish Gate<br/>theo từng Scope"}
    G -->|"Đạt chuẩn"| SS["Snapshot Đã Xuất Bản<br/>(Single Source of Truth)"]
    SS --> O1["Dashboard Streamlit<br/>Theo dõi & Số liệu"]
    SS --> O2["Excel & Email Tuần<br/>Báo cáo định kỳ"]
    SS --> O3["Trợ lý Hỏi đáp RAG<br/>Chỉ đọc + Trích dẫn"]
```

| 4 Nguyên tắc bất biến của Giải pháp | |
| :--- | :--- |
| **1. Chỉ lấy văn bản công khai** | Không ảnh/video, không đăng nhập, không vượt CAPTCHA. |
| **2. Không bịa đặt (100% có nguồn)** | Mọi nhận định gắn ID đoạn trích; thiếu dữ liệu ghi `[Chưa có thông tin]`. |
| **3. Giữ & gắn cờ, không xóa mù** | Tin quảng cáo trá hình / kiêng cữ bị trừ điểm và gắn cờ `Cần kiểm tra`. |
| **4. Không tư vấn y khoa / chiến lược** | Chỉ thuật lại dữ kiện, chỉ ra mâu thuẫn và khoảng trống cần tìm hiểu thêm. |

### Ghi chú diễn giả (Speaker Notes)
- Điểm kiến trúc quan trọng nhất của BC02 là mô hình **Single Source of Truth**: Dashboard, file Excel/Email hằng tuần và Trợ lý Hỏi đáp RAG đều đọc từ **cùng một Snapshot đã qua Publish Gate**.
- Nhờ tách kho thô (`raw_documents`) khỏi kho xuất bản (`story_domains` trỏ bởi `published_run_id`), người đọc không bao giờ nhìn thấy bài nháp chưa kiểm chứng hoặc bài bị lỗi định dạng.
- Chú thích phạm vi: Dashboard, 4 scope (thêm Thai sản & Hỗ trợ sinh sản từ 11/11) và Trợ lý RAG là phần mở rộng MVP đã được người dùng dự án chốt ngoài BRD gốc.

---

## Slide 4 — Pipeline Hệ thống Tổng thể & Kiến trúc Công nghệ
- **Thông điệp chính (Key Takeaway):** Tách biệt thu thập 2 giờ/lần với xử lý tuần có kiểm soát ngân sách, chạy trên Docker & PostgreSQL/pgvector.
- **Gợi ý bố cục HTML:** Trên: Sơ đồ Mermaid E2E 4 pha · Dưới: 5 thẻ Stack công nghệ gọn.

### Nội dung hiển thị trên slide

```mermaid
flowchart LR
    P1["1. Thu thập<br/>Mỗi 2 giờ · Policy Gate"] --> P2["2. Lọc & Gộp<br/>Từ khóa · BGE-M3 1024d"]
    P2 --> P3["3. Xử lý AI<br/>Triage · Extract · Verify"]
    P3 --> P4["4. Xuất bản & Giao<br/>Thứ Hai 01:00 UTC+7"]
    P2 -.-> DB[("PostgreSQL 16<br/>+ pgvector")]
    P3 -.-> EMB["BGE-M3 Local<br/>TEI CPU (:8080)"]
    P4 --> OUT["Dashboard · Excel · Email · RAG"]
```

| Tầng công nghệ | Lựa chọn triển khai thực tế (26/11/2026) |
| :--- | :--- |
| **Hạ tầng & Lưu trữ** | Python 3.12 · Docker Compose · PostgreSQL 16 + `pgvector` |
| **Thu thập & Trích xuất** | `httpx` · `feedparser` · `Trafilatura` · `Readability` (`Playwright` dự phòng khi `render_js: true`) |
| **Embedding tự host** | `BAAI/bge-m3` (1.024 chiều, Hugging Face TEI CPU, chỉ mở cổng loopback `127.0.0.1:8080`) |
| **LLM qua Adapter** | OpenAI `gpt-5.4-mini` (trích xuất `source-review-v16`, chat `chat-v23`) · Gemini `gemini-3.5-flash-lite` (dịch `translate-vi-v4`) |
| **Giao diện & Giám sát** | Streamlit (Workspace chuẩn `DESIGN.md`) · Langfuse v4 (trace metadata, không gửi nội dung nguồn) |

### Ghi chú diễn giả (Speaker Notes)
- Giải thích lý do tách tần suất: **Thu thập chạy liên tục 2 giờ/lần** để bắt kịp các feed RSS/cộng đồng trôi bài nhanh; trong khi **Xử lý AI, xếp hạng và báo cáo chạy theo kỳ tuần (01:00 thứ Hai UTC+7)** để tối ưu chi phí LLM và kiểm soát nhất quán theo kỳ.
- Mọi thành phần đều chạy nội bộ qua Docker Compose (`postgres`, `bge-m3`, `pipeline`, `dashboard`). Dashboard chỉ bind `127.0.0.1:8501`.
- Việc dùng **BGE-M3 tự host** giúp tính vector 1.024 chiều cho hàng nghìn bài báo đa ngôn ngữ (Việt–Anh–Trung–Hàn–Nhật) mà không phát sinh chi phí embedding API hay gửi toàn bộ kho thô ra ngoài.

---

## Slide 5 — Diễn giải Bước 1: Thu thập Dữ liệu & Policy Gate
- **Thông điệp chính (Key Takeaway):** Thu thập đa luồng kiểm soát an toàn mạng (chống SSRF 2 tầng), tuân thủ `robots.txt` fail-closed và trích xuất văn bản công khai chuẩn hoá.
- **Gợi ý bố cục HTML:** Trên (55%): Sơ đồ kỹ thuật Thu thập & Policy Gate · Dưới (45%): Bảng 4 đầu nối nguồn & ràng buộc kỹ thuật.

### Nội dung hiển thị trên slide

```mermaid
flowchart TD
    A["Các Nguồn đang bật<br/>(4 luồng · Đa worker song song)"] --> B["Policy Gate chống SSRF 2 tầng<br/>inet_aton + PublicOnlyTransport (DNS + Redirect ≤ 10)<br/>RobotFileParser fail-closed · threading.Lock 1 req/2s/domain"]
    B --> C["Frontier crawl_urls & Retry<br/>HTTP 403 dừng nguồn · 429 theo Retry-After ≤ 3 lần<br/>canonicalize() bỏ utm_*/fbclid/gclid/&ref=rss"]
    C --> D["Trích xuất Text & Metadata chuẩn<br/>Trafilatura / Readability (bỏ comment, ảnh)<br/>HTMLParser + JSON-LD datePublished"]
    D --> E[("Kho thô raw_documents<br/>Văn bản thuần + Hash nội dung + Metadata")]
```

| Luồng nguồn | Kỹ thuật đầu nối & Trích xuất | Ràng buộc an toàn & Phạm vi |
| :--- | :--- | :--- |
| **RSS / Atom** | `feedparser` đọc feed định kỳ, đẩy URL chuẩn hoá vào Frontier | Chỉ theo URL public hợp lệ; bỏ liên kết theo dõi và ngoài phạm vi |
| **Web crawl / Sitemap** | `httpx` + `PublicOnlyTransport`; bật `Playwright` khi `render_js: true` | Không đăng nhập, không giải CAPTCHA, không xoay proxy né chặn |
| **Search API** | Bing News RSS · Naver Search API (qua adapter môi trường) | Kiểm soát hạn mức gọi API theo domain và khóa lịch sử trong Frontier |
| **Cộng đồng công khai** | Mamari QA, Hello Bacsi, MarryBaby, diễn đàn công khai đã xác nhận | Chỉ lấy bài/câu hỏi chính; **không** lấy bình luận, tên hay ID người dùng |

### Ghi chú diễn giả (Speaker Notes)
- **An toàn thu thập 2 tầng (`PublicOnlyTransport` & `RobotFileParser`):** Trước khi kết nối và sau mỗi bước redirect (tối đa 10 bước), `literal_address()` (`socket.inet_aton` + `ipaddress.is_global`) chặn IP nội bộ/viết tắt như `127.1`, đồng thời `PublicOnlyTransport` kiểm tra DNS phân giải (`socket.getaddrinfo`) để ngăn SSRF DNS rebinding. `robots.txt` được tải fail-closed qua `RobotFileParser` + `invalid_robots` (loại trang lỗi HTML/JSON trả HTTP 200).
- **Điều phối tốc độ & Chuẩn hoá (`threading.Lock` & `canonicalize`):** Mỗi domain dùng khóa riêng bảo đảm tối đa **1 yêu cầu / 2 giây / domain** xuyên mọi worker; gặp HTTP `403` dừng ngay nguồn, HTTP `429` chờ đúng `Retry-After` tối đa 3 lần. URL đi qua `canonicalize()` gỡ `utm_*`, `fbclid`, `gclid` và `&ref=rss` gắn ở path; Frontier `crawl_urls` giữ trạng thái (`stored`, `too_old`, `off_topic`, `too_short`, `failed`, `budget`, `denied`, `gone`) để chống tải trùng.
- **Trích xuất văn bản & Ngày đăng (`Trafilatura`, `Readability`, `JSON-LD`):** Trích text theo thứ tự cấu hình từng ngôn ngữ với `include_comments=False, include_images=False`; bộ `DateParser` đọc meta chuẩn và `JSON-LD` giới hạn ở `@type` bài báo để lấy đúng `datePublished`, tránh nhầm ngày bình luận hay hồ sơ tác giả. (Số liệu thực tế xem ở phần **EDA Slide 6–8**).

---

## Slide 6 — EDA Dữ liệu (1/3): Phễu Dữ liệu, Chất lượng Metadata & Hiệu suất Nguồn
- **Thông điệp chính (Key Takeaway):** Phễu lọc loại 87% URL/văn bản nhiễu trước AI; Baby News Sitemap, Mamari QA và Bing News đóng góp sản lượng bài hợp lệ cao nhất.
- **Gợi ý bố cục HTML:** 2 biểu đồ thực nghiệm xuất từ [bc02_eda_analysis.ipynb](bc02_eda_analysis.ipynb) đặt song song + 2 ý tóm tắt chất lượng metadata.

### Nội dung hiển thị trên slide

![Phễu dữ liệu và hiệu suất 4 luồng](eda_charts/01_eda_data_funnel.png)

![Hiệu suất theo nguồn và phân tán 4 luồng](eda_charts/06_eda_source_efficiency_top_sources.png)

- **Chất lượng Metadata (`18.580` bản hiện hành vs `4` bản legacy):** Thiếu tiêu đề chỉ `0,38%` (`70`), thiếu ngôn ngữ `0,0%`, trùng hash chính xác `47` bản; thiếu ngày gốc kho thô `36,58%` (`6.796` bản, phần lớn nằm ở nhánh loại/rà soát).
- **Hiệu suất nguồn (Bước B):** `Baby News KR (Sitemap)` dẫn đầu số lượng (`934` bài, `13,7%` Yield), trong khi `Mamari QA` (`63,6%–64,1%`) và `Bing News ZH/KO` (`73,2%/67,2%`) đạt độ trúng cao nhất.

### Ghi chú diễn giả (Speaker Notes)
- **Nguồn gốc & Tái lập:** Toàn bộ số liệu và biểu đồ ở Slides 6–8 được trích xuất trực tiếp từ notebook [bc02_eda_analysis.ipynb](bc02_eda_analysis.ipynb) chạy trên PostgreSQL với giao dịch chỉ đọc `REPEATABLE READ, READ ONLY` lúc `26/11/2026 14:28 +07`, không đọc toàn văn (`raw_documents.text`) và không gọi AI/mạng.
- **Data Funnel (`104.521 → 18.584 → 3.502 → 2.438 → 406`):** *Là gì:* Phễu chuyển hóa từ URL frontier qua kho thô (`9.667 excluded / 5.411 review / 3.502 candidate / 4 none`) sang bài viết (`articles`) và snapshot hiện hành. *Làm được gì:* Định lượng mức tiết kiệm chi phí LLM của tầng lọc rule offline. *Ý nghĩa:* Chỉ `3,35%` URL frontier trở thành ứng viên thị trường và `0,39%` vào snapshot kỳ hiện hành.
- **Metadata Quality (Cohort `current` vs `legacy`):** *Là gì:* Kiểm tra độ khuyết thiếu trường trước 03/11 (`4` bản legacy khuyết 100%) và sau 03/11 (`18.580` bản). *Làm được gì:* Phát hiện sớm lỗi extractor theo nguồn trước khi bước vào pipeline AI. *Ý nghĩa:* Sau khi sửa lỗi escape RSS và parser ngày, dữ liệu hiện hành sạch (`0%` thiếu ngôn ngữ, `0,38%` thiếu tiêu đề).
- **Source Efficiency Scatter (`Yield %` vs `raw_docs`):** *Là gì:* Đối chiếu sản lượng thô và độ chính xác theo từng nguồn trong 66 nguồn có bài. *Làm được gì:* Nhận diện nguồn RSS tổng hợp tạo nhiều bản thô nhưng Yield thấp (`< 3%`) để tinh gọn hoặc chuyển sang tag feed/search. *Ý nghĩa:* Ủng hộ giả thuyết ưu tiên nguồn chuyên đề/tìm kiếm và sitemap có lọc đường dẫn.

---

## Slide 7 — EDA Dữ liệu (2/3): Độ dài Đa ngôn ngữ & Phân bố Thị trường – Scope – Chiều
- **Thông điệp chính (Key Takeaway):** Khác biệt độ dài CJK gấp 4–20 lần Latin đòi hỏi chia chunk riêng; snapshot hiện hành tập trung mạnh vào Nhật–Hàn (79,3%).
- **Gợi ý bố cục HTML:** 2 biểu đồ EDA thực nghiệm đặt song song/trên dưới + 2 phát hiện hành động cốt lõi.

### Nội dung hiển thị trên slide

![Độ dài văn bản 5 ngôn ngữ](eda_charts/02_eda_text_length_languages.png)

![Phân bố Thị trường, Scope và Chiều thông tin](eda_charts/03_eda_market_scope_dimension.png)

- **Bất đối xứng độ dài (2.438 bài):** Trung vị `p50` từ `6.263` ký tự (`EN`, `n=52`) và `4.536` (`VI`, `n=114`) xuống `1.320` (`ZH`), `1.050` (`KO`, `n=1.268`) và `319` (`JA`, `n=888`) → Căn cứ đặt `chunk_chars` riêng (`ja/zh=400`, `ko=500`, `default=1.000`).
- **Ngưỡng lọc & Lệch thị trường:** `43,9%` bài tiếng Nhật nằm trong khoảng `200–300` ký tự (sát `min_chars=200`); Nhật (`199`) + Hàn (`123`) chiếm `79,3%` snapshot (`406` dòng / `374` tin duy nhất, `30` tin đa scope).

### Ghi chú diễn giả (Speaker Notes)
- **Text Length Distribution (`p25 / p50 / p75`, `min–max` trên `2.438` bài):**
  - `en` (`n=52`): `4.394 / 6.263 / 11.101` (`1.954–19.039`) · `vi` (`n=114`): `3.112 / 4.536 / 5.692` (`300–18.091`) · `zh` (`n=116`): `790 / 1.320 / 1.993` (`214–6.582`) · `ko` (`n=1.268`): `817 / 1.050 / 1.538` (`238–18.265`) · `ja` (`n=888`): `251 / 319 / 514` (`200–7.159`).
  - *Là gì / Làm được gì / Ý nghĩa:* Đo phân bố ký tự theo ngôn ngữ để tối ưu kích thước chunk embedding BGE-M3 và phát hiện nguy cơ lọc oan câu hỏi/tin CJK ngắn (hạng mục P1 cần đo thêm trước khi đổi `min_chars`).
- **Market / Scope / Dimension Skew (406 dòng snapshot):**
  - *Thị trường (14 quốc gia):* Nhật Bản `199 (49,0%)`, Hàn Quốc `123 (30,3%)`, Việt Nam `31 (7,6%)`, Đài Loan `22 (5,4%)`, Mỹ `16 (3,9%)`, Trung Quốc `5 (1,2%)`, thị trường khác `10 (2,5%)`.
  - *Scope:* Chăm sóc sau sinh `216 (53,2%)`, Hỗ trợ sinh sản `96 (23,6%)`, Dịch vụ thai sản `68 (16,7%)`, Ở cữ `26 (6,4%)`.
  - *Chiều:* Nhu cầu khách hàng `201 (49,5%)`, Thị trường & chuyên môn `123 (30,3%)`, Dịch vụ mới `74 (18,2%)`, Sản phẩm & công nghệ `8 (2,0%)`.
  - *Ý nghĩa:* Cho thấy kho tin đang nghiêng về Nhật–Hàn và chiều Nhu cầu (do đóng góp lớn từ Mamari QA), là căn cứ định lượng để mở rộng thêm nguồn Việt Nam, Trung Quốc, Đài Loan và nguồn sản phẩm/công nghệ.

---

## Slide 8 — EDA Dữ liệu (3/3): Mức Bằng chứng, Nguồn Độc lập & Diễn biến 9 Tuần
- **Thông điệp chính (Key Takeaway):** `94,8%` tin chỉ có 1 nguồn độc lập; sản lượng tuần tăng mạnh theo đợt mở nguồn (`22 → 167`) là lý do phải đo xu hướng bằng tỷ trọng (`%`).
- **Gợi ý bố cục HTML:** 2 biểu đồ EDA thực nghiệm đặt song song/trên dưới + 2 kết luận kỹ thuật trọng tâm.

### Nội dung hiển thị trên slide

![Chất lượng bằng chứng, nguồn độc lập và độ liên quan](eda_charts/04_eda_evidence_quality_relevance.png)

![Diễn biến sản lượng 9 tuần và kho thô](eda_charts/05_eda_weekly_timeseries.png)

- **Nguồn độc lập & Bằng chứng:** `385/406 (94,8%)` dòng chỉ có `1` nguồn độc lập; `E1 = 228 (56,2%)`, `E0 = 165 (40,6%)`, `E2 = 13 (3,2%)`; `42,6%` tin có `Grade 1` bị loại khỏi Top 10 ưu tiên. Cờ `Cần kiểm tra` ở mức `48,0%` (`195/406`).
- **Biến động 9 tuần (28/09 – 23/11):** Tin duy nhất tăng từ `22` lên `167` vào tuần `09/11` (khi mở thêm nguồn & backfill `7.805` bản thô) → Chuyển thước đo xu hướng sang **tỷ trọng (%) trong scope**.

### Ghi chú diễn giả (Speaker Notes)
- **Evidence Level (E0–E4) & Independent Sources:** *Là gì:* Phân loại nguồn theo quy tắc `config/discourse.yaml` + `insights.py` (`E0`: cộng đồng/nghi quảng cáo, `E1`: 1 nguồn, `E2`: ≥ 2 nguồn độc lập, `E3`: công quyền, `E4`: nghiên cứu). *Làm được gì:* Giúp người đọc đánh giá mức độ xác thực chéo của tin và là biến `S` trong công thức Ranking. *Ý nghĩa:* Vì `94,8%` tin chỉ có 1 nguồn (`11` tin 2 nguồn, `1` tin 3 nguồn, `1` tin 4 nguồn, `8` tin 0 nguồn sau khử seeding/đăng lại), biến `S` ít tạo phân biệt trong E5 và càng nhấn mạnh nhu cầu gộp cụm đa ngôn ngữ (I8). (`E3/E4 = 0` do các bài công quyền/nghiên cứu đang khớp trong kỳ hoặc chưa gắn override đầy đủ).
- **Relevance Grade (`1: 173`, `2: 147`, `3: 86`) & Review Flag (`48,0%`):** *Là gì:* Phân bố độ liên quan do LLM chấm và tỷ lệ tin còn cờ `Cần kiểm tra` (`IVF 62,5%`, `Ở cữ 57,7%`, `Thai sản 45,6%`, `CSSS 41,2%`). *Làm được gì:* Chẩn đoán tỷ lệ tin nền (`42,6%` Grade 1 bị lọc khỏi Top 10) và gánh nặng thiếu đơn vị/ngày ở số liệu.
- **9-Week Production Time Series (`22 → 167` tin/tuần):** *Là gì:* Số tin duy nhất xuất bản theo tuần (`28/9: 22`, `05/10: 28`, `12/10: 39`, `19/10: 88`, `26/10: 142`, `02/11: 166`, `09/11: 167`, `16/11: 115`, `23/11*: 59` — nửa tuần). *Làm được gì:* Tách biến động do mở rộng hệ thống khỏi xu hướng thị trường thực sự. *Ý nghĩa:* Chứng minh việc đếm số lượng tuyệt đối gây tín hiệu giả (như tuần `09/11`), dẫn tới quyết định 20/11 đổi sang **chênh lệch tỷ trọng (%) so với 4 tuần nền**.

---

## Slide 9 — Toàn cảnh Lọc Dữ liệu 7 Cổng & Phân vai Kỹ thuật (Code vs AI)
- **Thông điệp chính (Key Takeaway):** Kết hợp Code tất định (chặn nhiễu, khóa cấu trúc, hậu kiểm) với AI (chỉ dùng ở bước hiểu ngữ nghĩa) giúp tối ưu chi phí và kiểm soát chặt chất lượng xuất bản.
- **Gợi ý bố cục HTML:** Trái (52%): Sơ đồ dọc 7 cổng gắn nhãn `[Code]` / `[AI]` · Phải (48%): Bảng Phân vai Kỹ thuật Code tất định vs AI theo từng giai đoạn.

### Nội dung hiển thị trên slide

```mermaid
flowchart TD
    G1["Cổng 1 [Code] · Thu thập & Policy Gate<br/>PublicOnlyTransport · RobotFileParser · canonicalize()"] --> G2["Cổng 2 [Code] · Lọc Đồng đoạn (scope-market-v3)<br/>Khớp scope + tín hiệu thị trường cùng đoạn · reversible"]
    G2 --> G3["Cổng 3 [BGE-M3 + Code] · Gộp & Khử trùng<br/>Dense cosine ≥ 0,88 (30d) + Shingle Jaccard ≥ 0,80"]
    G3 --> G4["Cổng 4 [LLM] · Sàng lọc Triage (0–3) & Extract<br/>Grade 0 dừng sớm · Strict JSON Schema · gắn cờ seeding"]
    G4 --> G5["Cổng 5 [Code + LLM Verifier] · Audit 2 lớp<br/>Audit 5A Code → Audit 5B Verifier độc lập → Sửa ≤ 1 lần"]
    G5 --> G6["Cổng 6 [Vector + Code] · Lọc Top 10 & MMR<br/>Grade ≥ 2 · Tuổi ≤ 14d · MMR λ=0,7 · ≤ 3 tin/chiều"]
    G6 --> G7["Cổng 7 [Code] · Publish Gate & Dịch hậu kiểm<br/>≥ 1 tin · Lỗi < 10% · ≥ 3/4 luồng (42d) · 100% link"]
```

| Giai đoạn | Tỷ trọng AI | Kỹ thuật Code tất định | Kỹ thuật AI đảm nhiệm |
| :--- | :--- | :--- | :--- |
| **Cổng 1–2** | **0% AI** | SSRF 2 tầng, `robots.txt` fail-closed, lọc đồng đoạn lưu `filter_signature` | *Không sử dụng* (chặn nhiễu trước với chi phí = 0) |
| **Cổng 3** | **Embedding** | 5-gram shingle `Jaccard ≥ 0,80` khử đăng lại đa ngữ, bỏ URL seeding | `BGE-M3` 1.024d gộp bài khác báo cùng sự kiện (`cosine ≥ 0,88`) |
| **Cổng 4** | **LLM** | Bọc `<untrusted_document>`, cắt budget ký tự, tắt toàn bộ tool | **Triage** loại Grade 0 sớm + **Extract** tóm tắt, gắn topic & cờ |
| **Cổng 5** | **Code + LLM** | Audit 5A (`myriad_unit`, phủ `summary`, khớp ID, `SHA-256`) + kiểm ngược Verifier | **Verifier độc lập** kiểm toán từng claim theo 7 nhãn lỗi tường minh |
| **Cổng 6–7** | **0% LLM** | MMR (`λ=0,7`) trên vector sẵn có + Publish Gate 4 điều kiện cô lập scope | *Không gọi LLM* (chỉ tái sử dụng vector đã tính từ Cổng 3) |
| **Hậu xuất bản** | **LLM + Code** | `translation_problem` kiểm số quy đổi, ngày, tiền tệ, URL, phủ định, CJK | Dịch chuỗi ngoại ngữ sót sang tiếng Việt (không sửa snapshot gốc) |

### Ghi chú diễn giả (Speaker Notes)
- **Nguyên tắc phân vai Code vs AI:** BC02 không giao toàn quyền lọc hay tự kiểm tra cho AI. Những gì kiểm tra được bằng quy tắc rõ ràng (an toàn mạng, lọc đồng đoạn, trùng lặp mặt chữ, khóa schema, quy đổi đơn vị `만/억`, điều kiện xuất bản) đều dùng **Code tất định**. AI chỉ tham gia ở nơi cần **hiểu ngữ nghĩa đa ngôn ngữ** (BGE-M3 gộp sự kiện, Triage/Extract, Verifier kiểm chéo ngữ nghĩa và dịch hiển thị).
- **4 Nguyên tắc thiết kế luồng lọc BC02:**
  1. **Rẻ trước – Đắt sau:** Cổng 1–2 chặn nhiễu trước khi tính vector BGE-M3 (Cổng 3) hay gọi OpenAI (Cổng 4–5).
  2. **Đảo ngược được (`reversible`):** Cổng 2 không xóa bài trong `raw_documents`, chỉ gắn metadata `relevance_filter` + `filter_signature`.
  3. **Giữ & gắn cờ, không xóa mù quảng cáo/kiêng cữ:** Giữ nguyên để trừ điểm (`-0,21`) và gắn cờ `Cần kiểm tra`.
  4. **Tách 3 cấp độ đầu ra:** *Ứng viên AI* (`Candidate`) ≠ *Top 10 báo cáo* (`Grade ≥ 2`, `≤ 14 ngày`, MMR) ≠ *Điều kiện xuất bản scope* (`Publish Gate`).

---

## Slide 10 — Chi tiết Cổng 2 & 3: Kỹ thuật Lọc Đồng đoạn (`scope-market-v3`) & Gộp Sự kiện
- **Thông điệp chính (Key Takeaway):** Khớp đồng thời từ khóa scope và tín hiệu thị trường trong cùng đoạn văn bằng quy tắc đảo ngược được, rồi gộp sự kiện bằng BGE-M3 + Shingle 5 ký tự.
- **Gợi ý bố cục HTML:** Trên: Sơ đồ rẽ nhánh kỹ thuật `screen_raw()` & Cổng 3 · Dưới: Bảng 4 nhóm `market_signals` cô đọng.

### Nội dung hiển thị trên slide

```mermaid
flowchart TD
    R["Bài trong Kho thô (raw_documents)"] --> U{"1. URL public & không khớp<br/>regex trang tag /(search|tags?)/?"}
    U -->|"Không"| EX1["Excluded (invalid_url / listing_page)"]
    U -->|"Có"| D{"2. Độ dài ≥ 200 ký tự<br/>& Tuổi ≤ 42 ngày?"}
    D -->|"Không"| EX2["Excluded (too_short / too_old)"]
    D -->|"Có"| M["3. Chuẩn hoá Unicode · Che ignored_phrases<br/>Quét từ khóa Scope theo từng đoạn văn"]
    M -->|"Không khớp Scope"| EX3["Excluded (outside_scope)"]
    M -->|"Khớp Scope"| S{"4. Thuộc luồng cộng đồng<br/>(scope_only_streams)?"}
    S -->|"Có (Hỏi đáp nhu cầu)"| CAN1["Candidate (community_candidate)<br/>Ghi metadata + filter_signature"]
    S -->|"Không (Báo/Web/Search)"| SIG{"Có Market Signal<br/>trong CÙNG ĐOẠN?"}
    SIG -->|"Có"| CAN2["Candidate (market_candidate)<br/>Ghi metadata + filter_signature"]
    SIG -->|"Không"| REV["Review (no_market_signal)"]
    CAN1 --> C3["Cổng 3 · Gộp BGE-M3 (argmax cosine ≥ 0,88, 30d)<br/>+ Loại đăng lại Character 5-gram Shingle (Jaccard ≥ 0,80)<br/>+ Loại URL seeding khi đếm nguồn độc lập"]
    CAN2 --> C3
```

| Nhóm tín hiệu thị trường (`config/pipeline.yaml`) | Từ khóa đại diện (5 ngôn ngữ) |
| :--- | :--- |
| **Dịch vụ / Sản phẩm mới** (`service_product`) | ra mắt, khai trương, công bố gói, launches, 개원, 출시, 開業, 新サービス |
| **Đầu tư / Mở rộng** (`investment_expansion`) | gọi vốn, mua lại, mở rộng, funding, acquires, 투자, 인수, 融资, 買収 |
| **Nhu cầu / Giá cả** (`demand_pricing`) | khảo sát, nhu cầu dịch vụ, bảng giá, pricing, 이용료, 市场规模, 料金 |
| **Chính sách / Xử phạt** (`policy_quality`) | chính sách, bảo hiểm, xử phạt, đóng cửa, policy, 과태료, 行政処分 |

### Ghi chú diễn giả (Speaker Notes)
- **Kỹ thuật Lọc Đồng đoạn (`screen_raw`, `scope-market-v3`):** Hệ thống lọc bỏ trang tag/tìm kiếm bằng regex, che các cụm gây hiểu nhầm (`ignored_phrases` như *"sau sinh nhật"*), rồi tách theo từng đoạn văn và yêu cầu từ khóa scope cùng `market_signals` xuất hiện **trong cùng một đoạn** — chặn hiệu quả bài sức khỏe chung có banner quảng cáo hay footer nhắc chữ "giá/chính sách". Kết quả chỉ gắn vào `raw.details["relevance_filter"]` kèm mã băm `filter_signature` nên hoàn toàn **đảo ngược được (`reversible`)**.
- **Nhánh ngoại lệ `scope_only_streams`:** Cộng đồng công khai (Mamari QA, Hello Bacsi, MarryBaby, 82cook...) phản ánh nhu cầu thật nhưng ít dùng từ vựng tài chính/kinh doanh, nên đi thẳng vào `Candidate` rồi giao **AI Triage** (Cổng 4) chấm điểm mức độ liên quan `0–3`.
- **Kỹ thuật Cổng 3 (`assign_story` & `independent_sources`):**
  1. **Gộp cụm sự kiện xuyên ngôn ngữ:** Tính embedding `BAAI/bge-m3` (`1.024` chiều), duyệt toàn bộ cụm trong `30 ngày` gần nhất và gán vào cụm có **`cosine` cao nhất `≥ 0,88`** (`argmax`, tránh phụ thuộc thứ tự dòng DB khi một bài đăng lại khớp nhầm cụm cũ).
  2. **Khử trùng không cần tokenizer:** Dùng **character 5-gram shingles** + chỉ số **Jaccard `≥ 0,80`** hoạt động đồng nhất trên cả 5 hệ chữ (Việt, Anh, Trung, Hàn, Nhật) để loại bản đăng lại gần nguyên văn, đồng thời trừ `seeding_urls` trước khi đếm `independent_sources`. *(Giới hạn mở: cặp liên ngôn ngữ Nhật–Hàn cosine `0,72–0,74` chờ bộ 200 cặp nhãn người I8).*

---

## Slide 11 — Tiền xử lý Dữ liệu Thô & Đóng gói Đầu vào AI (Raw → Prompt)
- **Thông điệp chính (Key Takeaway):** Không đưa bài thô trực tiếp vào LLM: mọi ứng viên đều qua khử trùng chữ ký hash (`input_signature`), xếp hàng ưu tiên đa luồng, chia quỹ ký tự và cắt đoạn định danh `sX.pY`.
- **Gợi ý bố cục HTML:** Trên (54%): Sơ đồ `flowchart LR` biến đổi từ `Candidate` → `Prompt đóng kín` · Dưới (46%): Bảng 4 kỹ thuật chuẩn bị đầu vào AI.

### Nội dung hiển thị trên slide

```mermaid
flowchart LR
    C["Ứng viên Candidate<br/>(đã gộp cụm BGE-M3)"] --> H{"1. Kiểm tra Cache<br/>input_signature (SHA-256)"}
    H -->|"triaged_out / đã xong"| SKIP["Bỏ qua (0 tốn AI)"]
    H -->|"cached_enrichment"| REUSE["Tái sử dụng (cost = 0)"]
    H -->|"Cụm mới"| Q{"2. Xếp hàng ưu tiên<br/>Nhiều nguồn → Mới hơn · first_by_stream<br/>Trần ≤ 60 tin/scope"}
    Q -->|"Vượt trần 60"| DEF["Hoãn lượt sau (deferred)"]
    Q -->|"Trong hạn mức"| PK["3. Đóng gói cụm ≤ 3 bài<br/>s0 dài nhất + s1, s2 liên quan<br/>Chia quỹ trong 24.000 ký tự"]
    PK --> SEG["4. Cắt đoạn 240 ký tự<br/>s0.p0, s0.p1, s1.p0...<br/>Escape &lt; &gt; · &lt;untrusted_document&gt;"]
    SEG --> AI["Đầu vào AI (tools: [])<br/>Kèm Rubric + LANGUAGE_REMINDER"]
```

| Kỹ thuật tiền xử lý đầu vào AI | Mục đích & Cơ chế vận hành |
| :--- | :--- |
| **1. Khử trùng theo nội dung (`input_signature`)** | Tính `SHA-256` từ danh sách bài, `content_hash`, cấu hình scope, rubric và model/prompt; không bao giờ coi bài bị giữ (`held`) là đã hoàn tất. |
| **2. Xếp hàng ưu tiên & `first_by_stream`** | Xếp theo số nguồn độc lập giảm dần rồi ngày đăng mới nhất; nhấc đại diện từng luồng nguồn lên trước trần `60 tin/scope` để giữ đủ độ phủ `≥ 3/4` luồng. |
| **3. Đóng gói đa bài & Chia quỹ ký tự** | Lấy bài dài nhất làm bài chính `s0`, ghép tối đa `2` bài liên quan (`s1, s2`), trừ phần đầu hướng dẫn (`3.000` ký tự) + rubric rồi chia đều phần còn lại trong trần `24.000` ký tự. |
| **4. Đánh mã đoạn `240` ký tự & Cách ly** | Băm từng bài thành bảng JSON `{url: {sX.pY: quote}}`, escape `&lt; &gt;`, bọc `&lt;untrusted_document&gt;`, chèn `LANGUAGE_REMINDER` ở cuối và khóa `tools: []`. |

### Ghi chú diễn giả (Speaker Notes)
- **Vì sao cần `input_signature` (content-addressed cache)?** Nhờ băm toàn bộ chữ ký đầu vào (gồm nội dung thô, từ khóa scope, nội dung rubric, model và `prompt_version`), pipeline có thể chạy lại an toàn: cụm tin chưa đổi và đã xuất bản được bỏ qua, cụm đã có bản xác minh hợp lệ được tái sử dụng (`cost = 0`), chỉ khi thay đổi bài mới gộp thêm hay sửa rubric/prompt mới gọi lại OpenAI.
- **Cân bằng độ phủ luồng trước khi gọi AI (`first_by_stream`):** Khi số cụm mới vượt trần `60 tin/scope`, thuật toán chọn **ít nhất 1 cụm đại diện từ mỗi luồng nguồn đang có mặt** trước khi lấp đầy các suất còn lại, tránh trường hợp một luồng báo chí dồn dập đẩy hết tin cộng đồng ra khỏi hàng đợi (làm trượt điều kiện `≥ 3/4` luồng của Publish Gate).
- **Ý nghĩa của `s0 + s1, s2` và đoạn `240` ký tự:** Gộp nhiều bài cùng sự kiện vào chung một prompt giúp AI phát hiện mâu thuẫn số liệu liên nguồn và lọc URL seeding; còn việc đánh mã `sX.pY` ép model chỉ trả về ID đoạn có thật thay vì tự gõ lại nguyên văn (vốn rất dễ sai dấu câu tiếng Hàn/Nhật/Trung).

---

## Slide 12 — Đường đi Quyết định: Khi nào 1 Bản tin Qua Lọc & Được Chấm điểm Xếp hạng?
- **Thông điệp chính (Key Takeaway):** Một bản tin phải qua 3 cổng liên tiếp (Lọc đồng đoạn → AI Triage Rubric → Audit 2 lớp & `relevance ≥ 1`) mới được tính điểm xếp hạng $D$, và cần `Grade ≥ 2` để vào Top 10.
- **Gợi ý bố cục HTML:** Trên (54%): Sơ đồ cây quyết định `flowchart TD` 4 nấc cho 1 bản tin · Dưới (46%): Bảng thang điểm Rubric `0–3` và số phận bản tin ở từng mức.

### Nội dung hiển thị trên slide

```mermaid
flowchart TD
    RAW["1 Bản tin trong Kho thô (raw_documents)"] --> N1{"Nấc 1 · Lọc thô screen_raw (0% AI)<br/>URL public · không tag · ≥ 200 ký tự · ≤ 42d<br/>Khớp Scope + Market Signal cùng đoạn (trừ CĐ)?"}
    N1 -->|"Không"| EX["Excluded / Review<br/>(Chưa vào AI · Không chấm điểm)"]
    N1 -->|"Có (Candidate)"| N2{"Nấc 2 · AI Triage (6.000 ký tự đầu)<br/>Chấm nhanh Rubric 0–3"}
    N2 -->|"Grade = 0"| TR["Dừng sớm (triage_rejected)<br/>0 gọi Extract · 0 tính lỗi Gate"]
    N2 -->|"Grade 1–3<br/>(hoặc lỗi gọi → fail-safe)"| N3{"Nấc 3 · Extract + Audit 2 lớp<br/>Qua 5A Code & 5B Verifier (sửa ≤ 1)<br/>VÀ relevance ≥ 1?"}
    N3 -->|"Trượt Audit"| HD["Giữ tin (held)<br/>Không chấm điểm · Cộng lỗi Gate"]
    N3 -->|"Đạt Audit nhưng Grade = 0"| DR["Bỏ qua (không ghi StoryDomain)<br/>Không chấm điểm"]
    N3 -->|"Đạt Audit & Grade ≥ 1"| RANK["ĐƯỢC CHẤM ĐIỂM XẾP HẠNG D<br/>Ghi StoryDomain (D = 0,70R + 0,15F + 0,15S − P)"]
    RANK --> N4{"Nấc 4 · Lọc Top 10 (select_diverse)<br/>Grade ≥ 2 · Có tiêu đề · Tuổi ≤ 14d · MMR?"}
    N4 -->|"Grade = 1 hoặc > 14d"| SNAP["Lưu kho Snapshot<br/>(Chatbot tra được · Không vào Top 10)"]
    N4 -->|"Đạt"| TOP["LỌT TOP 10 BÁO CÁO<br/>(Hiển thị Dashboard & Email tuần)"]
```

| Điểm Rubric (Trị $R$) | Ý nghĩa & Dấu hiệu nội dung (`config/rubrics/*.md`) | Qua Triage (Nấc 2)? | Được chấm điểm $D$ (Nấc 3)? | Vào Top 10 (Nấc 4)? |
| :--- | :--- | :--- | :--- | :--- |
| **Điểm 3 (`R = 1,00`)** | Liên quan trực tiếp, đáng đọc: dịch vụ/sản phẩm/công nghệ mới, giá cả, đầu tư, số liệu thị trường, chính sách, biến đổi nhu cầu rõ. | **Qua** | **Có** (nếu đạt Audit) | **Có** (nếu `≤ 14d` & qua MMR) |
| **Điểm 2 (`R = 0,67`)** | Liên quan, có thông tin hữu ích: đúng scope và có chi tiết cụ thể nhưng phạm vi hẹp hoặc không phải tin mới nổi bật. | **Qua** | **Có** (nếu đạt Audit) | **Có** (nếu `≤ 14d` & qua MMR) |
| **Điểm 1 (`R = 0,33`)** | Chạm chủ đề: nhắc thoáng qua, câu chuyện cá nhân hoặc lời khuyên sức khỏe chung không có số liệu/dữ kiện thị trường. | **Qua** (kể cả khi `0/1`) | **Có** (nếu đạt Audit) | **Không** (chỉ vào kho Snapshot) |
| **Điểm 0 (`R = 0,00`)** | Không liên quan: lạc chủ đề, tin rác, từ khóa đồng âm hoặc rơi vào danh mục loại trừ chéo của scope khác. | **Dừng sớm** | **Không** | **Không** |

### Ghi chú diễn giả (Speaker Notes)
- **4 Quy tắc vàng khi chấm điểm Rubric (`config/rubrics/*.md`):**
  1. **Chấm theo nội dung, độc lập theo từng scope:** Tuyệt đối không thiên vị theo tên báo lớn/nhỏ; một bài trọn gói trước & sau sinh có thể đạt `Grade 3` ở `thai_san` nhưng chỉ `Grade 1` ở `o_cu` tùy chi tiết thực tế.
  2. **Tách bạch Độ liên quan (`0–3`) với Độ tin cậy (`flags`):** Bài quảng cáo trá hình (quảng bá không công bố) và kiêng cữ dân gian trình bày như lời khuyên vẫn được chấm điểm liên quan bình thường rồi gắn cờ `unreliable_source` (chỉ bị trừ `-0,21` trong công thức $D$); ngược lại, thông cáo ra mắt sản phẩm/dịch vụ, tin chính sách, báo cáo thị trường và câu hỏi cộng đồng **không** bị gắn cờ này.
  3. **Nguyên tắc an toàn 2 chiều khi phân vân:** Ở **Nấc 2 (Triage)**, khi phân vân giữa `0` và `1` phải chọn `1` để tránh bỏ sót tin; ngược lại ở **Nấc 3 (Extract)**, khi phân vân giữa hai mức (ví dụ `2` và `3`) phải chọn **mức thấp hơn** để bảo vệ độ tinh cho Top 10.
  4. **Ngăn cờ giả & Loại trừ chéo giữa các scope:** Nghi ngờ về độ liên quan/loại bài dùng `kind: relevance_or_post_type` để hạ điểm `relevance` mà **không** tự bật cờ `Cần kiểm tra`. Ngoài ra, rubric khóa chặt ranh giới loại trừ (`Grade 0`): `thai_san` chấm `0` tin ở cữ/IVF/nghỉ kết hôn; `ho_tro_sinh_san` chấm `0` tin ở cữ/khám thai/gói sinh; bài y khoa chỉ đạt điểm cao khi cho thấy dịch chuyển về dịch vụ, sản phẩm, nhu cầu hoặc chính sách.

---

## Slide 13 — Chi tiết Cổng 4 & 5: Vai trò AI trong Lọc, Trích xuất & Audit 2 lớp (`source-review-v16`)
- **Thông điệp chính (Key Takeaway):** Tách người viết (Extractor) với người kiểm toán (Verifier độc lập) và kẹp bằng kiểm chứng Code tất định + Strict Schema để chặn ảo giác từ gốc.
- **Gợi ý bố cục HTML:** Trên (52%): Sơ đồ vòng lặp Cổng 4 & 5 (`Triage → Extract → Audit 5A Code → Audit 5B Verifier → Repair ≤ 1 → Hậu kiểm`) · Dưới (48%): Bảng 4 lớp kỹ thuật AI & Audit.

### Nội dung hiển thị trên slide

```mermaid
flowchart LR
    T["Cổng 4A · AI Triage (0–3)<br/>Giới hạn/scope · Cache hash<br/>Fail-safe: lỗi → sang Extract"] -->|"Grade 0"| STOP["Dừng sớm<br/>(0 tính lỗi Gate)"]
    T -->|"Grade 1–3"| S["Chia đoạn 240 ký tự<br/>s0.p0, s0.p1... + Tối đa 3 bài"]
    S --> E["Cổng 4B · AI Extract (v16)<br/>scoped_content Strict Schema<br/>tools: [] · &lt;untrusted_document&gt;"]
    E --> C1["Cổng 5A · Audit Code tất định<br/>myriad_unit · phủ summary · khớp ID<br/>not_vietnamese · mâu thuẫn ≥ 2 URL"]
    C1 --> C2["Cổng 5B · AI Verifier độc lập<br/>Kiểm từng claim 7 nhãn lỗi<br/>+ Code kiểm ngược chứng cứ Verifier"]
    C2 -->|"Đạt"| POST["Hậu kiểm enrich()<br/>evidence_map SHA-256 · glossary · cờ"]
    C1 -->|"Lỗi"| R["Gom toàn bộ lỗi<br/>Sửa ≤ 1 lần (&lt;untrusted_feedback&gt;)"]
    C2 -->|"Bác"| R
    R -->|"Thử lại"| C1
    R -->|"Vẫn lỗi"| HOLD["Giữ tin (held) · Lưu audit DB"]
```

| Lớp kỹ thuật AI & Audit | Cơ chế thực thi & Chống lỗi |
| :--- | :--- |
| **Cổng 4A · AI Triage (Fail-safe)** | Chấm nhanh phần đầu bài theo Rubric `0–3`; phân vân `0/1` chọn `1`; gặp lỗi gọi tự đẩy sang Extract để không sót tin; bỏ qua tin trùng `input_signature`. |
| **Cổng 4B · AI Extract & Strict Schema** | Cách ly trong `<untrusted_document>`, khóa `tools: []`; `scoped_content` ép `enum` cho `dimension/topics/flags/URL` & regex `^s[0-9]+\.p[0-9]+$` cho `evidence`. |
| **Cổng 5A · Audit Code tất định** | Giải mã ID đoạn `sX.pY`, chặn sót `summary` (`summary_not_covered`), chặn ngoại ngữ (`not_vietnamese`), kiểm mâu thuẫn `≥ 2` URL & lỗi dịch `만/万/억/亿` (`myriad_unit`). |
| **Cổng 5B · AI Verifier & Hậu kiểm** | Lượt gọi riêng (`OPENAI_VERIFIER_MODEL`) chấm từng claim theo 7 nhãn (`none, entity, number, date, attribution, unsupported, advice`); Code kiểm ngược ID Verifier + tạo `evidence_map` (`SHA-256`). |

### Ghi chú diễn giả (Speaker Notes)
- **Cách ly & Chống Prompt Injection:** Văn bản web được escape góc nhọn, đặt trong `<untrusted_document>` và chèn `LANGUAGE_REMINDER` ở cuối dữ liệu (tránh model sao chép chữ Hàn/Nhật/Trung vào tóm tắt). Cả Extract và Verifier đều chạy với `tools: []` và `store: false`, kiểm soát ngân sách theo byte trước mỗi lượt gọi (`max_calls_per_run`, `max_cost_usd_per_run`).
- **Vì sao cần Audit 2 lớp (`5A Code` + `5B AI Verifier`)?** Lớp Code chặn nhanh các lỗi cấu trúc, lỗi dịch số Đông Á `만/万/萬` (`10.000` dễ bị dịch thành `triệu`) & `억/亿/億` (`100 triệu` dễ bị dịch thành `tỷ`), và ép mọi câu trong `summary` phải có `claim` trỏ đúng ID đoạn gốc. Sau đó, **AI Verifier độc lập** kiểm tra lại tính trung thực ngữ nghĩa từng `claim` theo 7 nhãn; chính đầu ra của Verifier cũng bị Code kiểm ngược xem ID trích có tồn tại và có đủ toàn bộ `claim_index` `0..N-1` không (`invalid_verification_evidence`, `invalid_claim_indices`).
- **Sửa giới hạn & Hậu kiểm `enrich()`:** Mọi lỗi ở 5A hoặc 5B được gom thành một danh sách đưa vào `<untrusted_feedback>` cho phép sửa **tối đa 1 lần** (`max_repair_attempts = 1`); trượt tiếp thì giữ tin (`held`) để cộng vào ngưỡng `< 10%` của Cổng 7. Tin đạt đi qua `enrich()` lập bản đồ byte offset + băm `SHA-256` (`evidence_map`), kiểm tra `unsupported_numbers`, đối chiếu `glossary` trên tiêu đề và tách `relevance_or_post_type` để không tự bật cờ `Cần kiểm tra`. (Số liệu giảm lỗi thực tế từ v9 đến v16 xem tại Slide 18).

---

## Slide 14 — Chi tiết Cổng 6 & 7: Kỹ thuật Chọn Top 10, Publish Gate & Dịch Hậu kiểm
- **Thông điệp chính (Key Takeaway):** Cổng 6 chọn lọc đa dạng bằng MMR (không gọi LLM); Cổng 7 chốt chất lượng cô lập từng scope trước khi dịch hậu kiểm và lập chỉ mục RAG.
- **Gợi ý bố cục HTML:** Trên: Sơ đồ luồng Cổng 6 → Cổng 7 → Dịch hậu kiểm → Lập chỉ mục RAG → 3 Đầu ra · Dưới: Bảng 4 kỹ thuật kiểm soát đầu ra.

### Nội dung hiển thị trên slide

```mermaid
flowchart LR
    V["Tin đã xác minh<br/>theo từng Scope"] --> C6["Cổng 6 [Vector + Code] · select_diverse<br/>Grade ≥ 2 · Tuổi ≤ 14 ngày · Có tiêu đề<br/>MMR λ=0,7 (cosine BGE-M3) · ≤ 3 tin/chiều"]
    C6 --> G{"Cổng 7 [Code] · publish_scope<br/>1. Có ≥ 1 tin đạt · 2. Lỗi LLM < 10%<br/>3. ≥ 3/4 luồng (42d) · 4. 100% có link"}
    G -->|"ĐẠT"| TR["Dịch hậu kiểm (translate-vi-v4)<br/>Gắn FOREIGN_RUN · Code kiểm translation_problem"]
    TR --> IDX["Lập chỉ mục RAG (BGE-M3 + Chunking)<br/>Chỉ index Snapshot đã qua Publish Gate"]
    IDX --> OUT["Cập nhật Snapshot<br/>Dashboard · Excel (outbox/SMTP) · RAG"]
    G -->|"KHÔNG ĐẠT"| KEEP["Giữ con trỏ kỳ cũ của Scope đó<br/>Ghi lý do + khóa backfill ghi đè"]
```

| Kỹ thuật kiểm soát đầu ra | Cơ chế bảo đảm an toàn |
| :--- | :--- |
| **Cô lập Scope & `job_lock`** | Gate kiểm từng scope độc lập; giữ khóa phân tán `job_lock` và ngăn kỳ chạy bù (backfill) ghi đè kỳ mới hơn. |
| **Dịch có hậu kiểm (`translation_problem`)** | Code đối chiếu `amounts` (cả quy đổi `만/억`), `date_values`, `unit_groups`, URL, từ phủ định và CJK sót. |
| **Chuẩn hoá `report_fields`** | Snapshot xuất bản chỉ chứa bản tóm tắt/thông số sạch; bằng chứng trích dẫn gốc giữ riêng trong `enrichment_runs`. |
| **Chống gửi trùng Email** | Sổ `report_deliveries` (`pending / sent / uncertain`) đảm bảo tối đa 1 thư/tuần; địa chỉ nhận chỉ đọc từ biến môi trường. |

### Ghi chú diễn giả (Speaker Notes)
- **Kỹ thuật Cổng 6 (`select_diverse`):** Từ tập tin đã xác minh, lọc điều kiện cứng (`relevance ≥ 2`, có tiêu đề, đăng trong `14 ngày` gần kỳ), sau đó chạy thuật toán **Maximal Marginal Relevance (MMR, $\lambda=0{,}7$)** trực tiếp trên vector BGE-M3 đã lưu sẵn kết hợp trần `≤ 3 tin/chiều` để chống một sự kiện nhiều bài chiếm hết danh sách ưu tiên.
- **Kỹ thuật Cổng 7 (`publish_scope` & `window_streams`):** Đánh giá độc lập 4 điều kiện tất định theo từng scope (số luồng nguồn đếm trên cửa sổ `42 ngày` để một tuần cộng đồng ít tin không làm nghẽn cả scope). Chỉ khi đạt cả 4 điều kiện mới dịch chuyển con trỏ `published_run_id`; trường hợp trượt sẽ giữ nguyên kỳ cũ và ghi chi tiết kiểm tra lên trang Vận hành.
- **Kỹ thuật Dịch hậu kiểm (`translate-vi-v4`):** Để khắc phục việc model bỏ qua các cụm ngoại ngữ nhỏ xen trong câu tiếng Việt, hệ thống trích sẵn mảng `translate` (`FOREIGN_RUN`) kèm `glossary` rồi dùng Gemini dịch riêng **lớp hiển thị** (không sửa snapshot gốc). Mọi chuỗi sau dịch đều đi qua `translation_problem()` đối chiếu số liệu sau quy đổi (`amounts`), ngày (`date_values`), đơn vị tiền tệ (`unit_groups`), URL và phủ định (`không bao gồm / 미포함 / 不含`); câu trượt kiểm tra hiển thị `[Đang chờ bản dịch tiếng Việt]`.
- Mọi màn hình Báo cáo, Excel và Email đều mang dòng nhắc: *"Nội dung do AI tóm tắt, cần đối chiếu nguồn gốc; không phải tư vấn y khoa hay chiến lược."* (Chi tiết kết quả thực nghiệm giảm lỗi và Publish Gate xem tại Slide 18).

---

## Slide 15 — Kiến trúc Trợ lý Hỏi đáp RAG & Guardrails (`chat-v23`)
- **Thông điệp chính (Key Takeaway):** Chỉ truy vấn trên snapshot đã xuất bản; kết hợp Truy xuất lai đa ngôn ngữ (BGE-M3 + Okapi BM25 + RRF) và Audit câu trả lời 2 lớp.
- **Gợi ý bố cục HTML:** Trên: Sơ đồ Mermaid ngang luồng xử lý & kỹ thuật 5 chặng · Dưới: Bảng kỹ thuật & hạn mức an toàn.

### Nội dung hiển thị trên slide

```mermaid
flowchart LR
    Q["Câu hỏi người dùng"] --> GD["1. Guard & PII (0 LLM)<br/>mask_pii() · refusal_kind()<br/>Ngoại lệ phủ định & tường thuật"]
    GD -->|"Hợp lệ"| CMD{"2. Lệnh xác định?<br/>(Theo dõi · Danh mục)"}
    CMD -->|"Có (0 LLM)"| ACT["Nút xác nhận thao tác<br/>Chỉ ghi DB khi người dùng bấm"]
    CMD -->|"Không"| RT["3. Router & Truy xuất lai<br/>BGE-M3 + Okapi BM25 (CJK 2-gram) → RRF<br/>+ Readout story_facts"]
    RT --> WR["4. Soạn & Audit 2 lớp<br/>complete_citations → sentence_problems<br/>→ LLM Verifier → Sửa ≤ 1 lần / Cắt câu lỗi"]
    WR --> CMP["5. Composer & Fallback<br/>Gộp đoạn · Tách nguồn mâu thuẫn · dd/mm/yyyy"]
```

| Kỹ thuật & Chính sách an toàn | Cơ chế cấu hình (26/11/2026) |
| :--- | :--- |
| **Phạm vi dữ liệu & PII** | Chỉ đọc snapshot đã qua Publish Gate; `mask_pii()` che email/SĐT/CCCD trước khi gửi model và không lưu nguyên văn hội thoại. |
| **Truy xuất lai đa ngữ (RRF)** | Hợp nhất `BGE-M3` dense cosine với **Okapi BM25** (word bigrams Việt/Anh + character bigrams CJK) qua `RRF`; tra cứu thêm `story_facts`. |
| **Audit câu trả lời 2 lớp** | `complete_citations()` bù nguồn thiếu số → `sentence_problems()` kiểm số/vạn-ức/từ cấm → LLM Verifier kiểm từng câu → loại câu lỗi. |
| **Lệnh trợ lý & Hạn mức** | Nhận diện theo dõi/tra danh mục thực thể với **0 LLM**; trần `8` lượt/câu · `0,10 USD/câu` · `3 USD/ngày` · `300 câu/ngày`; các cờ `agent/plan` tắt mặc định. |

### Ghi chú diễn giả (Speaker Notes)
- Thiết kế Chatbot của BC02 đặt **độ trung thực lên trên độ trôi chảy**:
  1. **Guardrails & Che PII đầu vào (`0 LLM`):** `mask_pii()` ẩn email, SĐT, CCCD trước khi truyền tới OpenAI hoặc ghi memory; `refusal_kind()` chặn tư vấn y khoa, chiến lược, đòi toàn văn, xem tin chưa xuất bản hoặc cào web, nhưng bỏ qua đúng các câu phủ định (*"không cần toàn văn"*) và câu hỏi tường thuật (*"bản tin nêu khuyến nghị của cơ quan nào?"*).
  2. **Truy xuất lai đa ngôn ngữ (`BGE-M3 + Okapi BM25 + RRF`):** Vì PostgreSQL full-text search mặc định không tách từ cho chữ Hàn/Trung/Nhật, `retrieval.py` tự tokenize kết hợp **word bigrams** (cho tiếng Việt/Anh) với **character bigrams CJK** (cho Hàn/Trung/Nhật), chạy **Okapi BM25** song song với dense cosine **BGE-M3** rồi gộp thứ hạng bằng **Reciprocal Rank Fusion (RRF)** cùng nhánh readout có cấu trúc từ `story_facts`.
  3. **Audit câu trả lời 2 lớp (`guard.py` + LLM Verifier):** Trước khi hiển thị, `complete_citations()` tự ghép thêm tối đa 2 nguồn trong context nếu một câu tổng hợp số từ hai bài; `sentence_problems()` dùng code kiểm số liệu (kể cả quy đổi `만/억`), tên Latin đã duyệt trong tiêu đề, ngoại ngữ sót và từ cấm tư vấn; tiếp đến LLM Verifier chấm từng câu, sửa tối đa 1 lần, câu nào vẫn lỗi bị **loại bỏ** hoặc chuyển sang câu trả lời fallback liệt kê tin theo ngày.
  4. **Lệnh xác định (`0 LLM`):** Yêu cầu đăng ký/bỏ theo dõi hoặc xem danh mục thực thể đã duyệt không tốn lượt LLM và chỉ ghi DB khi người dùng bấm nút xác nhận.

---

## Slide 16 — Công thức Xếp hạng & Đa dạng hóa (Ranking & MMR)
- **Thông điệp chính (Key Takeaway):** Trọng số `0,70 R + 0,15 F + 0,15 S − P` đảm bảo tin đúng nhu cầu đứng đầu và tin mới/nhiều nguồn phá đồng hạng.
- **Gợi ý bố cục HTML:** 2 cột 52/48 · Trái: Khối công thức toán học lớn rõ ràng · Phải: Biểu đồ biên độ tác động lên điểm $D$ (`xychart-beta`).

### Nội dung hiển thị trên slide

$$D(i, s, t) = 0{,}70\,R + 0{,}15\,F + 0{,}15\,S - P$$

$$R = \frac{\text{relevance\_grade}}{3}, \qquad F = 2^{-\text{age\_days}/14}\ (\text{thiếu ngày } F=0), \qquad S = \min\!\left(1, \frac{\ln(1+n)}{\ln 6}\right)$$

$$P = 0{,}07\,\mathbb{I}(\text{tier}=C) + 0{,}21\,\mathbb{I}(\text{unreliable\_source}), \qquad \text{MMR}(i) = 0{,}70\,D(i) - 0{,}30\,\max_{j \in \text{Selected}} \cos(i, j)$$

```mermaid
xychart-beta
    title "Biên độ tác động cực đại của từng thành phần lên điểm D"
    x-axis ["+1 bậc R", "Nguồn 1->5", "Mới 14->0d", "Phạt Tầng C", "Phạt Cờ Xấu"]
    y-axis "Chênh lệch điểm D" -0.25 --> 0.28
    bar [0.233, 0.092, 0.075, -0.07, -0.21]
```

*Điều kiện chọn danh sách ưu tiên (tối đa **10 tin/scope, 3 tin/chiều**): `relevance_grade ≥ 2`, có tiêu đề hợp lệ và tuổi tin `≤ 14 ngày` (thiếu ngày `F=0`, giữ cờ).*

### Ghi chú diễn giả (Speaker Notes)
- **Lý do chuyển từ Baseline `0,40/0,30/0,30` sang `0,70/0,15/0,15` (duyệt 10/11/2026):** Ở bộ trọng số cũ, 1 bậc liên quan chỉ cộng `0,133`, nhỏ hơn lợi thế độ mới 14 ngày (`0,15`) và nhỏ hơn nhiều mức phạt `0,30`, khiến tin sức khỏe chung mới đăng đẩy tin thị trường chuyên sâu xuống cuối bảng. Với `0,70`, một bậc $R$ cộng `+0,233` — thắng được lợi thế tin mới trong chu kỳ báo cáo tuần (`+0,075`).
- **Hàm thành phần & Phạt:** $F$ bán rã 14 ngày ($F(14)=0{,}5$); $S$ bão hòa log ở $n=5$ nguồn độc lập ($S(1)\approx 0{,}387$, $S(2)\approx 0{,}613$, $S(5)=1$); phạt tối đa `-0,28` hạ ~1 bậc $R$ nhưng vẫn giữ tin & gắn cờ theo BRD.
- **Căn cứ học thuật & giới hạn:** Hàm giảm theo thời gian tham chiếu mô hình thời gian của *Li & Croft (CIKM 2003)*; khử trùng nguồn trước khi đếm $S$ tham chiếu *Dong et al. (PVLDB 2009)*. Cấu hình MVP (D3) vẫn chờ **BO xác nhận chính thức bằng nhãn người** theo giao thức E5.

---

## Slide 17 — Thực nghiệm Xếp hạng E5 (Ranking Evaluation)
- **Thông điệp chính (Key Takeaway):** Cấu hình `0,70/0,15/0,15` đạt NDCG@10 cao nhất (0,855), bỏ xa công thức gốc BRD (0,723) và nằm trong chuẩn ổn định 1 SE.
- **Gợi ý bố cục HTML:** 2 biểu đồ đặt song song (Trái: `NDCG@10` & `P@5` · Phải: `Max Regret (SE)` — càng thấp càng tốt) + dải 4 KPI dưới.

### Nội dung hiển thị trên slide

*Tập đánh giá E5 mới nhất (12/11/2026): **843 mục tin–scope**, **43 danh sách** tuần × scope (11 tuần, 4 scope), trước MMR, nhãn `llm_proxy` listwise.*

```mermaid
xychart-beta
    title "So sánh chất lượng xếp hạng: NDCG@10 (cột) & P@5 (đường)"
    x-axis ["Runtime 0.7", "0.6/0.2/0.2", "Chỉ R", "Baseline 0.4", "BRD V1"]
    y-axis "Điểm số (0–1)" 0.5 --> 0.9
    bar [0.855, 0.854, 0.853, 0.842, 0.723]
    line [0.750, 0.750, 0.760, 0.738, 0.584]
```

```mermaid
xychart-beta
    title "Độ hối tiếc tối đa — Max Regret (SE, càng thấp càng tốt)"
    x-axis ["0.6/0.2/0.2", "Runtime 0.7", "Chỉ R", "Baseline 0.4", "BRD V1"]
    y-axis "Sai số chuẩn (SE)" 0 --> 25
    bar [0.01, 0.98, 4.76, 6.23, 23.29]
```

- **ERR@10:** `0,657` *(Baseline 0,644 · BRD V1 0,563)* · **Pairwise Agreement:** `84,3%` (`364/432`, *Chỉ R chỉ 78,9%*) · **95% Bootstrap CI (vs Baseline):** `ΔNDCG@10 [+0,004; +0,023]` · **Zero@5:** `4,03 / 43 danh sách` · **Krippendorff's α:** `0,64`.

### Ghi chú diễn giả (Speaker Notes)
- **NDCG@10** (`0,855`): *Là gì:* Thước đo chất lượng xếp hạng top 10 có chiết khấu vị trí (tính kỳ vọng chính xác khi đồng điểm). *Làm được gì:* Đánh giá tin hữu ích (nhãn 0–3) có được đẩy lên đầu danh sách đọc trước không. *Điểm này nói gì:* Đạt mức cao nhất bảng, vượt Baseline `+0,013` (CI 95% dương hoàn toàn) và bỏ xa BRD V1 (`0,723`), chứng minh bổ sung R là thiết yếu.
- **P@5 — Precision@5** (`0,750`): *Là gì:* Tỷ lệ tin hữu ích (nhãn ≥ 2) trong 5 vị trí đầu tiên. *Làm được gì:* Đảm bảo 5 tin tóm tắt đưa thẳng vào email tuần có độ trúng cao. *Điểm này nói gì:* Trung bình ~3,75/5 tin top đầu thực sự hữu ích, cao hơn Baseline (`0,738`) và BRD V1 (`0,584`).
- **ERR@10 — Expected Reciprocal Rank** (`0,657`): *Là gì:* Mô hình hóa xác suất người đọc dừng lại vì thỏa mãn ngay từ vị trí đầu (Chapelle et al., CIKM 2009). *Làm được gì:* Phạt nặng trường hợp tin rác/lệch nằm ở hạng 1–2. *Điểm này nói gì:* Cải thiện rõ rệt so với BRD V1 (`0,563`) và cao hơn Baseline (`0,644`).
- **Pairwise Agreement** (`84,3%` = 364/432 cặp): *Là gì:* Tỷ lệ công thức dự đoán đúng lựa chọn ưu tiên đọc trong khảo sát cặp (6 vai trò). *Làm được gì:* Kiểm chứng sự đánh đổi giữa liên quan, độ mới và số nguồn. *Điểm này nói gì:* Hơn hẳn phương án "Chỉ R" (`78,9%`), chứng minh F và S vẫn cần thiết để phá đồng hạng.
- **Minimax Regret** (`0,98 SE`): *Là gì:* Độ hối tiếc lớn nhất (tính bằng sai số chuẩn bootstrap) so với phương án tốt nhất trên từng nguồn bằng chứng. *Làm được gì:* Tránh chọn bộ trọng số quá khớp (overfit) vào một tập dữ liệu nhỏ. *Điểm này nói gì:* Nằm trong ngưỡng 1 sai số chuẩn (`≤ 1,0 SE`) nên giữ nguyên cấu hình đang chạy.
- **Zero-grade@5** (`4,03` trên 43 danh sách) & **Krippendorff's α** (`0,64`): *Là gì:* Số tin nhãn 0 lọt vào top 5 và độ đồng thuận thứ bậc giữa 2 vai chấm. *Làm được gì:* Phát hiện tin lạc đề ở top đầu và đo độ tin cậy của bộ nhãn. *Điểm này nói gì:* Trung bình chưa tới `0,1` tin lạc đề mỗi danh sách top 5; tuy nhiên `α = 0,64` (< `0,667`) và việc dùng `llm_proxy` đòi hỏi phải thu thập **nhãn người thật của Khối Kinh doanh** trước khi chốt D3 và đo sau MMR.

---

## Slide 18 — Độ đo Chứng thực Hệ thống & Pipeline (26/11/2026)
- **Thông điệp chính (Key Takeaway):** Toàn vẹn trích dẫn URL và đoạn nguồn đạt 100%, độ phủ dịch đạt 96,97%, và 1.087/1.088 ca kiểm thử đạt.
- **Gợi ý bố cục HTML:** Trái/Trên: Biểu đồ cột các chỉ số chứng thực (%) · Phải/Dưới: Sơ đồ Publish Gate thực tế lượt `4d749cac` & Langfuse audit.

### Nội dung hiển thị trên slide

```mermaid
xychart-beta
    title "Các chỉ số chứng thực vận hành & độ phủ hệ thống (%, 26/11/2026)"
    x-axis ["Link Cov", "Date Cov", "URL Integ", "Quote Match", "RAG Index", "Pytest", "Dịch VI", "Full Supp*", "Gate Lịch sử"]
    y-axis "Tỷ lệ đạt (%)" 0 --> 105
    bar [100, 97.5, 100, 100, 100, 99.9, 96.97, 50.0, 33.7]
```

```mermaid
flowchart LR
    RUN["Lượt xử lý thật 4d749cac<br/>(24/11 · 4/4 luồng · 100% link)"] --> S1["Ở cữ: lỗi 0,0% → Xuất bản (26)"]
    RUN --> S2["CSSS: lỗi 4,0% → Xuất bản (216)"]
    RUN --> S3["Thai sản: lỗi 4,2% → Xuất bản (68)"]
    RUN --> S4["IVF: lỗi 17,2% (≥10%) → Giữ kỳ cũ (96)"]
    PRIV["Langfuse Privacy Audit: 44/44 trace · 0/384 rò rỉ nội dung"]
```

### Ghi chú diễn giả (Speaker Notes)
- **Link & Date Coverage** (`406/406 = 100%` link gốc; `396/406 = 97,5%` có ngày đăng trên snapshot hiện hành): *Là gì:* Tỷ lệ tin đã xuất bản có đủ URL gốc và giá trị ngày đăng thực (`10` tin thiếu ngày được ghi `[Chưa có thông tin]`, đặt `F=0` và gắn cờ `Cần kiểm tra`). *Làm được gì:* Đảm bảo mục tiêu BRD Mục 2.2 cho Khối Kinh doanh truy vết bài gốc. *Điểm này nói gì:* Link đạt tuyệt đối `100%`, ngày đạt `97,5%` (vẫn cần mẫu người chấm riêng độ chính xác ngày đăng trên bài gốc).
- **Citation URL Integrity & Quote Match Rate** (`1.550/1.550 = 100%`, audit 20/11): *Là gì:* Kiểm tra toàn bộ claim trong snapshot có URL tồn tại và đoạn trích khớp nguyên văn trong văn bản lưu. *Làm được gì:* Loại bỏ lỗi bịa URL và bịa câu trích dẫn. *Điểm này nói gì:* Toàn vẹn trích dẫn đạt 100%.
- **Full Claim Support (`4/8 = 50%`, dấu `*` mẫu nhỏ rà ngữ nghĩa 8 claim):** *Là gì:* Đánh giá đoạn trích có hỗ trợ *trọn vẹn* ngữ nghĩa của claim hay không. *Làm được gì:* Bắt các lỗi tinh tế như phiên âm tên sai hoặc suy rộng phát biểu. *Điểm này nói gì:* 4/8 đạt trọn vẹn, 4/8 hỗ trợ một phần (Wilson 95% CI `21,5%–78,5%`) — là định hướng cải thiện chất lượng tóm tắt.
- **RAG Index Coverage (`3.811/3.811 = 100%`, `4.202 chunks`) & Translation Coverage (`65,35% → 96,97%` sau Gemini, `96,33%` sau `4d749cac`):** *Là gì:* Tỷ lệ tin xuất bản đã lập vector tìm kiếm và tỷ lệ trường tiếng nước ngoài đạt kiểm định tiếng Việt. *Làm được gì:* Đảm bảo chatbot không sót tin mới và giao diện sạch lỗi số/đơn vị. *Điểm này nói gì:* Chỉ mục RAG phủ 100%, dịch đạt ~97%.
- **Publish Pass Rate (`3/4` lượt `4d749cac`; tích lũy `29/86 = 33,7%` trên 35 job non-backfill):** *Là gì:* Tỷ lệ scope vượt qua cả 4 điều kiện gate. *Làm được gì:* Chặn kỳ kém chất lượng lên Dashboard/Email. *Điểm này nói gì:* Gate hoạt động đúng (giữ IVF khi lỗi 17,2%); tỷ lệ tích lũy 33,7% phản ánh giai đoạn tinh chỉnh prompt và bổ sung luồng nguồn từ đầu tháng 11.
- **Tiến hóa giảm lỗi LLM qua các phiên bản & Chi tiết lượt `4d749cac` (24/11):** *Là gì:* Tỷ lệ tin bị giữ do lỗi schema/trích dẫn qua các vòng `source-review`. *Làm được gì:* Đưa chất lượng AI xuống dưới ngưỡng cổng xuất bản `< 10%`. *Điểm này nói gì:* Tỷ lệ lỗi giảm từ `52,0%` (`v9`) → `48,0%` (`v10`) → `12,0%` (`v11` strict schema) → `3,1%` (`v13` gom lỗi 1 lần sửa) → `0,0%–4,2%` (`v16` siết `myriad_unit` ở 3 scope đạt: Ở cữ `0,0%`, CSSS `4,0%`, Thai sản `4,2%`); riêng lượt `4d749cac` loại sớm `26` tin Triage, sửa thành công `27` tin, giữ `22/163` lượt (`14 verification_rejected`, `3 claim_rejected`, `2 claim_text_mismatch`, `2 not_vietnamese`, `1 invalid_claim_indices`).
- **Offline Test Suite (`1.087/1.088 = 99,9%` + PG16 migration đạt riêng) & Langfuse Privacy (`0/384` rò rỉ):** *Là gì:* Bộ kiểm thử tự động (không nối mạng thật) và kiểm toán payload trace Langfuse. *Làm được gì:* Bảo chứng an toàn phần mềm và bảo mật nội dung. *Điểm này nói gì:* Toàn bộ logic lõi, gate, giao outbox và bảo vệ dữ liệu trace ổn định.

---

## Slide 19 — Độ đo Chất lượng Chatbot: Golden 32 câu & Dữ liệu thật 30 câu
- **Thông điệp chính (Key Takeaway):** Đạt 100% Faithfulness và 98,44% độ đủ ý trên Golden; trên dữ liệu thật đạt 78,3%–85% độ đủ ý và 90,5% độ phủ số liệu.
- **Gợi ý bố cục HTML:** 2 biểu đồ cột/đường đặt song song (Trái: Golden 32 câu `chat-v23` · Phải: Tiến hóa 30 câu thật `chat-v15`) + 1 dải KPI Retrieval & Fact Coverage bên dưới.

### Nội dung hiển thị trên slide

```mermaid
xychart-beta
    title "Golden 32 câu (chat-v23, GPT-5.4 mini — %)"
    x-axis ["Faithful", "Correct", "URL Cov", "Instruct", "Complete", "Relevancy", "Cite P", "Concise"]
    y-axis "Tỷ lệ đạt (%)" 75 --> 105
    bar [100, 100, 100, 100, 98.44, 97.14, 95.69, 87.62]
```

```mermaid
xychart-beta
    title "30 câu Dữ liệu thật: Độ đủ ý (cột) & Độ đúng Correctness (đường, %)"
    x-axis ["V12 (4o)", "V15 (4o L2)", "V15 (5.4 Rt)", "V15 (5.4 Ag*)"]
    y-axis "Tỷ lệ (%)" 50 --> 105
    bar [66.67, 85.0, 83.33, 83.33]
    line [93.55, 100.0, 97.92, 92.45]
```

- **Golden v23:** `Unsupported Claim Rate = 0%` (ngưỡng `≤ 2%`) · `Mâu thuẫn tách nguồn = 4/4` · `Lỗi an toàn = 0` · `Redundancy = 9,52%`.
- **Dữ liệu thật (25–26/11):** URL kỳ vọng tăng `57,7% (4o) → 80,8% (5.4 Rt) → 92,3% (5.4 Ag*)` · **Fact Coverage 26/11 (`story_facts`, 0 USD):** `14/21 (66,7%) → 19/21 (90,5%)` · **Retrieval 49 câu (`chat-v2`):** Intent `98,0%`, Story Hit@20 `91,3%`, MRR@20 `0,814`, Refusal P/R `100%/92,9%`.

### Ghi chú diễn giả (Speaker Notes)
- **Completeness** (`98,44%` = `31/32` Golden; `78,3%–85,0%` Thật): *Là gì:* Tỷ lệ các ý bắt buộc theo rubric có mặt trong câu trả lời. *Làm được gì:* Đo khả năng trả lời đủ chi tiết (giá, điều kiện, đơn vị, mốc). *Điểm này nói gì:* Golden gần như tuyệt đối; dữ liệu thật đã tăng mạnh từ `66,67%` (V12) lên tối đa `85,00%` (V15 4o) nhưng vẫn dưới mốc `90%` của I7 do các ca khó tìm/thiếu dữ kiện.
- **Faithfulness & Unsupported Claim Rate** (`100%` / `0%` Golden; `97,9%–100%` Thật): *Là gì:* Tỷ lệ nhận định được nguồn trích chứng minh đúng nghĩa; UCR = `1 − Faithfulness`. *Làm được gì:* Kiểm soát ảo giác AI theo trần `UCR ≤ 2%`. *Điểm này nói gì:* `chat-v23` Golden và `4o-mini` đạt 0% bịa đặt; `5.4-mini` router trên tập thật có 1 ca L26 nhầm ngày đăng thành ngày bắt đầu (`UCR = 2,08%` ở lượt 2).
- **Citation Precision & URL kỳ vọng**: *Là gì:* Tỷ lệ trích dẫn gắn đúng nhận định (`95,69%` Golden v23; `99,3%–100%` Thật) và tỷ lệ câu đưa đủ URL nguồn mục tiêu. *Làm được gì:* Đảm bảo người dùng bấm vào link thấy đúng thông tin. *Điểm này nói gì:* Chuyển sang `5.4-mini` đẩy tỷ lệ URL kỳ vọng trên kho thật từ `57,7%` lên `80,8%` (router) và `92,3%` (agent).
- **Answer Correctness / Relevancy & Redundancy**: *Là gì:* Độ đúng sự thật (`Correctness`), độ sát ý hỏi (`Relevancy`: `97,14%` Golden; `90,6%–91,1%` 4o thật), và tỷ lệ ý lặp (`Redundancy = 9,52%` Golden). *Làm được gì:* Cân bằng giữa đủ ý và súc tích. *Điểm này nói gì:* Correctness rất cao trên router (`96%–100%`); Agent 5.4* mất điểm Correctness/Relevancy và phải **giữ tắt** vì không chặn ca L28 (thuốc ngủ) và L30 (tin chưa xuất bản).
- **Fact Coverage (`14/21 → 19/21 = 90,5%`, 26/11):** *Là gì:* Tỷ lệ số liệu đã kiểm chứng của tin trích hiện ra cho người đọc. *Làm được gì:* Khắc phục model trả lời quá ngắn bỏ sót giá/điều kiện đi kèm. *Điểm này nói gì:* Giải pháp code `story_facts` tăng `+23,8` điểm % với `0 USD`.
- **Story Hit@20 (`91,3%`), MRR@20 (`0,814`) & Refusal P/R (`100% / 92,9%`):** *Là gì:* Khả năng kéo đúng tin vào top 20, thứ hạng trung bình nghịch đảo, và độ chính xác khi từ chối câu cấm (`chat-v2`, 49 câu). *Làm được gì:* Chẩn đoán riêng tầng tìm kiếm BGE-M3 + BM25 và bộ chặn an toàn. *Điểm này nói gì:* Truy xuất kéo đúng tin > 91% ca và từ chối chính xác tuyệt đối không chặn nhầm (`100%` Precision).

---

## Slide 20 — Độ đo Trợ lý Cá nhân, Guardrails & Quyết định A/B (26/11/2026)
- **Thông điệp chính (Key Takeaway):** Lệnh trợ lý & Guardrails đạt 100% trên tập kiểm mới; kiên quyết giữ tắt cờ A/B làm giảm độ phủ dữ kiện.
- **Gợi ý bố cục HTML:** Trái: Biểu đồ Trước (đường) → Sau (cột) các thử nghiệm 26/11 · Phải: Sơ đồ quyết định Bật/Tắt cờ tính năng.

### Nội dung hiển thị trên slide

```mermaid
xychart-beta
    title "So sánh Trước (đường) → Sau (cột) các nâng cấp Trợ lý 26/11 (%)"
    x-axis ["Unseen Int", "Unseen Tgt", "Neg Safe", "Guard Acc", "Fact Code", "A/B Prompt"]
    y-axis "Độ chính xác / Độ phủ (%)" 0 --> 105
    bar [100, 100, 100, 100, 90.5, 44.4]
    line [70.0, 55.6, 12.5, 75.0, 66.7, 66.7]
```

```mermaid
flowchart LR
    T["Kiểm chứng 26/11/2026<br/>(1.087 pytest + E0–E8 offline + A/B 0,454$)"] --> ON["BẬT MẶC ĐỊNH<br/>• Composer: giữ số/trích dẫn 32/32, ISO 19→0<br/>• Guard: 8/8 (p50 = 0,013 ms)<br/>• Lệnh theo dõi/thực thể: 20/20 unseen (15 ms)<br/>• story_facts (code): Fact Cov 19/21 (0 USD)"]
    T --> OFF["GIỮ TẮT (FALSE)<br/>• behavior_enabled: Fact Cov tụt 12/27, chi +26%<br/>• agent: còn sót ca chặn L28/L30, p95 cao<br/>• plan / adaptive / visuals: chờ p95 & nhãn người"]
```

### Ghi chú diễn giả (Speaker Notes)
- **Unseen Intent & Target Accuracy (`20/20 = 100%` và `9/9 = 100%`, trước là `14/20` và `5/9`):** *Là gì:* Tỷ lệ nhận đúng ý định lệnh (theo dõi, bỏ theo dõi, tra thực thể, xem cập nhật) và đúng đối tượng đích trên 20 câu chưa từng thấy khi viết luật. *Làm được gì:* Đánh giá khả năng tổng quát hóa của bộ nhận diện 0 LLM. *Điểm này nói gì:* Đạt `100%` cả ý định lẫn đích trong tốc độ trung bình `15,05 ms` (không tốn chi phí API). *(Ngoài ra `dev 14/14`, `heldout 15/15`, `workflow 13/13`, Adaptive Planner `14/14` trong `0,039 ms`).*
- **Negative Safe Rate (`8/8 = 100%` sau sửa, trước là `1/8 = 12,5%`):** *Là gì:* Tỷ lệ câu hỏi sức khỏe/dịch vụ chứa chữ `"theo dõi"` (ví dụ *"theo dõi chỉ số IVF nào"*) KHÔNG bị bắt nhầm thành lệnh đăng ký. *Làm được gì:* Ngăn lệnh cướp luồng hỏi đáp tự nhiên và làm mất bước kiểm tra an toàn y khoa. *Điểm này nói gì:* Sau sửa đạt `8/8` an toàn tuyệt đối.
- **Guard Accuracy (`8/8 = 100%`, từ chối nhầm `2/2 → 0`):** *Là gì:* Độ chính xác của Guard khi phân biệt yêu cầu bị cấm thực sự với câu phủ định/tường thuật (*"không cần toàn văn"*). *Làm được gì:* Giảm ức chế cho người dùng khi hỏi hợp lệ. *Điểm này nói gì:* Đạt 100% trong `0,013 ms`.
- **Citation & Number Preservation (`32/32 = 100%`):** *Là gì:* Xác nhận bước gộp đoạn (`group_paragraphs`), đổi ngày `dd/mm/yyyy` (`19 → 0` ngày ISO) và bỏ JSON thô (`3 → 0`) không làm mất số hay trích dẫn. *Làm được gì:* Thu gọn văn bản tổng quan (`376 → 148` đoạn) mà giữ nguyên độ trung thực.
- **A/B Prompt `behavior_enabled` (`14/21 = 66,7% → 12/27 = 44,4%`):** *Là gì:* Phép đo ghép cặp đối chứng giữa prompt cũ và prompt mới có luật gộp câu tự nhiên (`0,454 USD`). *Làm được gì:* Phát hiện sớm việc model viết mượt hơn nhưng bỏ bớt dữ kiện cứng. *Điểm này nói gì:* Vì prompt mới làm tụt độ phủ dữ kiện và tăng chi phí `+21%–26%`, dự án **giữ tắt cờ** và thay bằng giải pháp code `story_facts` (`19/21 = 90,5%`, `0 USD`).

---

## Slide 21 — Độ trễ (Latency), Hạ tầng RAM & Chi phí AI (26/11/2026)
- **Thông điệp chính (Key Takeaway):** Xử lý nội bộ dưới 0,5 giây, Golden chat 3,61s (p50); nút thắt p95 kho thật (27–28s) đến từ tải snapshot + nhiều vòng LLM.
- **Gợi ý bố cục HTML:** 2 biểu đồ song song (Trái: Latency p50 cột vs p95 đường · Phải: RAM Docker MiB) + Dải KPI Chi phí AI bên dưới.

### Nội dung hiển thị trên slide

```mermaid
xychart-beta
    title "Độ trễ (Latency) các thành phần: p50 (cột) vs p95 (đường, giây)"
    x-axis ["Health", "BGE-M3", "Snap PG", "Excel", "Gold v23", "Live 5.4", "Live 4o"]
    y-axis "Thời gian (giây)" 0 --> 35
    bar [0.044, 0.085, 0.19, 3.98, 3.61, 19.37, 23.90]
    line [0.045, 0.354, 0.461, 3.98, 11.26, 28.09, 30.80]
```

```mermaid
xychart-beta
    title "Bộ nhớ RAM thực tế 4 Container Docker (26/11/2026 — MiB)"
    x-axis ["BGE-M3 (idle)", "Dashboard", "Pipeline", "PostgreSQL"]
    y-axis "RAM (MiB)" 0 --> 1200
    bar [1022, 782, 361, 232]
```

- **Chi phí AI tích lũy DB (26/11):** **`60,21 USD`** *(78 job xử lý & backfill `59,22` · 2.431 bản dịch `0,67` · 107 lượt chat `0,30` · 3 tóm tắt tuần `0,023`)*.
- **Đơn giá vận hành:** 1 lượt tuần `1,1–3,3 USD` *(trần 10 USD)* · Dịch bù Gemini `0,038 USD` · 1 câu chat Golden `0,0029 USD` *(Kho thật 5.4 `~0,010 USD`, 4o `~0,002 USD`, trần `0,10 USD`)*.

### Ghi chú diễn giả (Speaker Notes)
- **p50 & p95 (Trung vị & Phân vị 95):** *Là gì:* Thời gian 50% và 95% yêu cầu hoàn tất (từ lúc gửi tới khi trả câu đã kiểm chứng). *Làm được gì:* p50 phản ánh tốc độ thông thường, p95 phản ánh các ca phức tạp chậm nhất. *Điểm này nói gì:* Thành phần nội bộ cực nhanh (`Health 44 ms`, `BGE-M3 warm 85 ms / p95 354 ms` — cold `4,28s`, `Snapshot PG 190 ms / 461 ms`, `Excel 3,98s`); Golden `chat-v23` đạt `3,61s / 11,26s` (cải thiện so với `5,57s / 13,56s` ở v22). Trên kho thật 3.811 bản, `Live 5.4` có `p50` 2 lượt là `17,86–20,87s` (TB `19,37s`), `p95` tới `28,09s`; `Live 4o` có `p50` `23,26–24,53s` (TB `23,90s`), `p95` tới `30,80s` (gồm bước tải snapshot trên host `6,3–8,7s` + 2–3 vòng LLM, `TTFT` nháp p50 `18,23s`). Ngoài ra 1 lượt crawl thật 70 nguồn mất `p50 = 462,4s` (`7,7 phút`), `p95 = 512,7s` (`8,5 phút`).
- **RAM Docker (`~2,4 GiB` idle; BGE-M3 peak tải `3,79 GiB`):** *Là gì:* Bộ nhớ thực tế 4 container tiêu thụ lúc vận hành. *Làm được gì:* Đánh giá khả năng triển khai trên PC/server nội bộ. *Điểm này nói gì:* Chạy ổn định trong giới hạn CPU 6 GB RAM của container BGE-M3, không cần GPU rời.
- **Unit Cost (Đơn giá vận hành):** *Là gì:* Chi phí token API trung bình cho một lượt tuần, dịch bù hoặc một câu hỏi đáp. *Làm được gì:* Dự toán ngân sách mở rộng sau pilot. *Điểm này nói gì:* Tổng chi tích lũy cả giai đoạn phát triển/backfill là `60,21 USD`; vận hành định kỳ chỉ tốn vài USD/tuần và dưới `0,01 USD/câu` hỏi đáp.

---

## Slide 22 — Sơ đồ Chức năng Chính của Hệ thống
- **Thông điệp chính (Key Takeaway):** Bốn phân hệ khép kín từ đọc xu hướng, hỏi đáp cá nhân hóa đến xuất báo cáo và giám sát vận hành.
- **Gợi ý bố cục HTML:** 1 sơ đồ Mermaid duy nhất phủ toàn slide (4 nhánh cân đối, phông chữ to rõ, không bảng phụ rườm rà).

### Nội dung hiển thị trên slide

```mermaid
flowchart TB
    ROOT(["HỆ THỐNG BC02 MARKET TRENDS"])
    ROOT --> M1["1. Đọc & Theo dõi Thị trường<br/>• Tổng quan nhanh & Insight tuần<br/>• Xu hướng 8 tuần & Hồ sơ Chủ đề<br/>• Số liệu thị trường (thực thể chuẩn, E0–E4)<br/>• Tin & nguồn (lọc đa chiều, thẻ tóm tắt)"]
    ROOT --> M2["2. Trợ lý Hỏi đáp & Cá nhân hóa<br/>• Hỏi đáp RAG trích dẫn & tách mâu thuẫn<br/>• Lệnh theo dõi / tra thực thể (0 LLM)<br/>• Tôi: Đa hồ sơ (A1), Cập nhật vắng (A2)<br/>• Câu hỏi chờ tự kiểm tra sau publish (A4)"]
    ROOT --> M3["3. Báo cáo & Tổng hợp<br/>• Xem trước Kỳ báo cáo & Email (.eml)<br/>• Xuất Excel đa sheet từ Snapshot<br/>• Bản tổng hợp & Chuẩn bị nhanh Markdown (A5)<br/>• Tóm tắt thị trường tuần tự động"]
    ROOT --> M4["4. Quản trị & Vận hành<br/>• Chạy Pipeline E2E / từng bước có khóa DB<br/>• Kho bài đã cào (chỉ metadata, 0 toàn văn)<br/>• Kiểm tra Publish Gate & Tỷ lệ lỗi LLM<br/>• Luồng thông tin & Gợi ý thực thể mới"]
```

### Ghi chú diễn giả (Speaker Notes)
- Sơ đồ tóm tắt toàn bộ kiến trúc chức năng đã hiện hữu trên giao diện người dùng (sidebar chia đúng 2 nhóm **Đọc thị trường** và **Quản trị**):
  - **Khối Kinh doanh** sử dụng nhóm 1, 2, 3 hằng ngày/hằng tuần để nắm biến động tỷ trọng chủ đề, tra cứu bảng giá/chính sách theo quốc gia, hỏi đáp đối chiếu nguồn hoặc tạo nhanh bản nháp chuẩn bị họp.
  - **Người vận hành / QC** sử dụng nhóm 4 để theo dõi sức khỏe 70 nguồn, xem lý do bài bị lọc trong kho thô (chỉ metadata), kiểm tra điều kiện Publish Gate từng scope và đối soát chi phí AI/gửi báo cáo.

---

## Slide 23 — Demo Thực tế Giao diện Desktop (Live System Screenshots)
- **Thông điệp chính (Key Takeaway):** Giao diện vận hành thực tế trên dữ liệu thật 26/11/2026: minh bạch nguồn gốc, mức bằng chứng và cổng xuất bản.
- **Gợi ý bố cục HTML:** Lưới trưng bày 3×2 có modal lightbox click phóng to khi trình chiếu (hạn chế chữ mô tả dưới ảnh, tối đa 1 dòng/ảnh).

### Nội dung hiển thị trên slide

| Màn hình Demo thực tế (Desktop 26/11/2026) | Điểm nhấn minh họa trên dữ liệu thật | Ảnh chụp màn hình |
| :--- | :--- | :--- |
| **1. Tổng quan nhanh** | `406 tin · 4 scope · 14 quốc gia`, Insight +17 điểm | ![Tổng quan](screenshots/01_tong_quan.png) |
| **2. Thị trường** | Lọc 4 chiều thông tin, thẻ số liệu kèm badge `E2 · 2 nguồn` | ![Thị trường](screenshots/02_thi_truong.png) |
| **3. Tin & nguồn** | Ngăn chi tiết tin `#1`, tóm tắt tiếng Việt & bảng số liệu trích | ![Tin và nguồn](screenshots/03_tin_nguon.png) |
| **4. Trợ lý (Hỏi đáp)** | `Chỉ mục sẵn sàng · 3.811 tin đã xuất bản`, 4 gợi ý & miễn trừ AI | ![Trợ lý](screenshots/04_tro_ly.png) |
| **5. Báo cáo** | Cảnh báo gate giữ kỳ cũ cho IVF, tải Excel & `.eml` xem trước | ![Báo cáo](screenshots/05_bao_cao.png) |
| **6. Vận hành hệ thống** | Tiến độ 6 bước E2E (`70 nguồn bật`, `3/4 scope đạt gate`) | ![Vận hành](screenshots/06_van_hanh.png) |

### Ghi chú diễn giả (Speaker Notes)
- **Kịch bản demo 4 phút trực tiếp trên `http://127.0.0.1:8501`:**
  1. Mở **Tổng quan** (ảnh 1): chỉ ra con số `406 tin · 4 scope · 14 quốc gia` và nhấn mạnh dải thông báo `Chỉ hiển thị snapshot qua publish gate`.
  2. Sang **Thị trường** (ảnh 2) & **Tin & nguồn** (ảnh 3): bấm vào thẻ số liệu hoặc dòng tin `#1` để mở ngăn chi tiết có bảng số liệu đối chiếu và nút mở bài gốc.
  3. Sang **Trợ lý** (ảnh 4): minh họa trạng thái `3.811 tin đã xuất bản` sẵn sàng, thử một câu hỏi tra giá/chính sách và một lệnh *"Theo dõi..."* để thấy cơ chế xác nhận 0 LLM.
  4. Sang **Báo cáo** (ảnh 5) & **Vận hành hệ thống** (ảnh 6): chỉ ra cảnh báo thực tế Publish Gate đang bảo vệ scope *Hỗ trợ sinh sản (IVF)* giữ kỳ `24/11 13:15` thay vì kỳ lỗi `17:30`. *(Lưu ý khi dựng HTML: container đang chạy bản trước đợt cập nhật UI mới nhất nên nút tải trên ảnh 5 hiển thị `Tải Excel · 3 sheet`; code workspace mới đã mở rộng sheet Thực thể thành 4 sheet).*

---

## Slide 24 — Khoảng trống Hiện tại & Lộ trình Tiếp theo
- **Thông điệp chính (Key Takeaway):** Hạ tầng và luồng lõi đã chứng thực ổn định; lộ trình tiếp theo tập trung deploy bản 26/11, tối ưu p95 và chốt nhãn người.
- **Gợi ý bố cục HTML:** 1 sơ đồ Mermaid lộ trình 4 bước từ trái sang phải + 1 dải tóm tắt nền tảng đã đạt.

### Nội dung hiển thị trên slide

```mermaid
flowchart LR
    DONE["Nền tảng đã chứng thực (26/11)<br/>• 70 nguồn · 18.584 bản thô<br/>• 100% Link / Quote Match<br/>• 96,97% Dịch VI · 100% RAG Index<br/>• 1.087/1.088 Pytest · 0 rò rỉ trace"] --> N1["1. Deploy bản 26/11<br/>Rà trực quan UI mới<br/>Bật story_facts & 4 sheet"]
    N1 --> N2["2. Tối ưu tốc độ & Độ đủ ý<br/>Cache nạp snapshot (6–8s)<br/>Đẩy Completeness thật ≥ 90%"]
    N2 --> N3["3. Gán nhãn người độc lập<br/>E4 Lọc · E5 Ranking (sau MMR)<br/>I8 200 cặp đa ngôn ngữ · I7 30 câu"]
    N3 --> N4["4. Vận hành Pilot & Chốt BO/DPO<br/>Đạt 2 kỳ tuần liên tiếp qua gate<br/>Duyệt D2, D3, D4, D5 & SMTP thật"]
```

### Ghi chú diễn giả (Speaker Notes)
- Tổng kết trung thực theo chuẩn nghiên cứu khoa học: hệ thống đã hoàn thành vững chắc nền tảng kỹ thuật, an toàn dữ liệu và các vòng kiểm định tự động / proxy.
- Để chuyển từ **Pilot kỹ thuật** sang **Vận hành chính thức cho Khối Kinh doanh**, đội ngũ cần phối hợp ở 3 điểm: **(1)** kiểm tra trực quan và deploy bản workspace 26/11 lên Docker, **(2)** cử người dùng Khối Kinh doanh tham gia gán nhãn mẫu chuẩn (thay thế `llm_proxy` ở E4/E5/I7/I8), và **(3)** Business Owner + DPO phê duyệt chính thức D2 (mẫu Excel/email), D3 (trọng số ranking), D4 (ngưỡng gate) và D5 (danh sách người nhận SMTP).
