# BC02 Market Trends — Đề cương Chuẩn bị HTML Slide Thuyết trình (Cập nhật 27/11/2026)

> Tài liệu Markdown chuẩn bị để dựng file HTML slide thuyết trình khoa học cho dự án **BC02 Market Trends** (BRD AI-RPT-BC02 v1.1 + mở rộng MVP đến ngày **27/11/2026**).
> Mọi số liệu được đối chiếu trực tiếp từ cơ sở dữ liệu PostgreSQL đang chạy ngày **26/11/2026** cùng đợt đánh giá & triển khai Chatbot cập nhật ngày **27/11/2026**, tách bạch rõ dữ liệu thật, bộ golden giả lập và kiểm thử offline.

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

## Bản đồ Hành trình Xây dựng Sản phẩm (7 Chặng · 27 Slide · Bước 0 → Bước 21)

> Toàn bộ bài thuyết trình được kể theo **trình tự xây dựng một sản phẩm AI từ con số 0 đến khi chạy thật và nghiệm thu** — mỗi chặng kế tiếp sinh ra để giải quyết bài toán mà chặng trước đặt ra.

| Chặng & Câu hỏi cốt lõi | Bước thực hiện | Slide | Nội dung chuyển giao sang chặng tiếp theo |
| :--- | :--- | :--- | :--- |
| **Chặng 1 · Khởi điểm**<br/>*Giải bài toán gì & bằng kiến trúc nào?* | Bước 0 → Bước 2 | `1–4` | Bài toán đa ngôn ngữ + Khung kiến trúc 4 tầng an toàn |
| **Chặng 2 · Nền móng Dữ liệu**<br/>*Lấy tin hợp chuẩn & kho thật ra sao?* | Bước 3 → Bước 4 | `5–8` | Cổng thu thập an toàn + Phát hiện EDA *(tỷ lệ nhiễu, lệch độ dài CJK/VI, mất cân đối nguồn)* |
| **Chặng 3 · Phễu Lọc Sơ cấp**<br/>*Chặn rác 0 USD & chuẩn hóa đầu vào AI?* | Bước 5 → Bước 7 | `9–11` | Phễu 7 cổng + Lọc ngữ cảnh/gom cụm đa ngôn ngữ + Đóng gói bảng đoạn công bằng |
| **Chặng 4 · Lõi Trí tuệ AI**<br/>*AI lọc, trích xuất, kiểm toán & xuất bản ra sao?* | Bước 8 → Bước 10B | `12–15` | Cây chấm điểm qua lọc + Hợp đồng AI 4 bước + Kiểm toán 2 lớp + Publish Gate ra Snapshot |
| **Chặng 5 · Trợ lý RAG & Cá nhân hóa**<br/>*Người dùng cuối hỏi đáp không ảo giác thế nào?* | Bước 11 → Bước 12B | `16–18` | RAG thuần đọc trên Snapshot + Chatbot 4 lượt AI + Tham số runtime & ma trận tính năng |
| **Chặng 6 · Kiểm chứng & Tối ưu**<br/>*Số liệu thật chứng minh & A/B chọn gì?* | Bước 13 → Bước 18 | `19–24` | Thực nghiệm E5 Ranking + Chứng thực pipeline + Golden/kho thật + Quyết định A/B + Cache 0s |
| **Chặng 7 · Về Đích**<br/>*Sản phẩm hoàn thiện & cần gì để Go-Live?* | Bước 19 → Bước 21 | `25–27` | Bản đồ 4 phân hệ + Demo Desktop dữ liệu thật 26/11 + 4 bước Go-Live |

---

# Chặng 1 — Khởi điểm: Từ Bài toán Nghiệp vụ đến Kiến trúc Nền tảng (Slide 1–4)
> **Mạch dẫn Chặng 1:** Mọi sản phẩm đều bắt đầu từ nỗi đau của người dùng và các giới hạn không được phép vi phạm; từ **Bước 0** (bài toán) suy ra **Bước 1** (nguyên tắc thiết kế giải pháp) rồi **Bước 2** (kiến trúc kỹ thuật 4 tầng).

## Slide 1 — Trang bìa: Hành trình Xây dựng Hệ thống BC02 Market Trends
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
| **Mốc cập nhật** | **27/11/2026** (BRD AI-RPT-BC02 v1.1 + Pilot MVP & Chatbot mới nhất) |

### Ghi chú diễn giả (Speaker Notes)
- Giới thiệu bối cảnh dự án BC02 cho Khối Kinh doanh (VMEC): xuất phát từ nhu cầu theo dõi xu hướng dịch vụ, mô hình, giá cả và chính sách trong lĩnh vực mẹ & bé tại Việt Nam và các thị trường quốc tế trọng điểm (Hàn Quốc, Nhật Bản, Đài Loan, Trung Quốc, Mỹ).
- Nhấn mạnh 4 trụ cột xuyên suốt bài thuyết trình: **(1) Tự động hóa đa ngôn ngữ**, **(2) Kiểm chứng nghiêm ngặt chống bịa đặt**, **(3) Phân tích EDA & thực nghiệm định lượng minh bạch**, và **(4) Demo giao diện vận hành thực tế**.

---

## Slide 2 — Bước 0 · Bài toán Nghiệp vụ & Thách thức Kỹ thuật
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
- **Mở sang Bước 1 (`Slide 3`):** Từ 3 thách thức này, yêu cầu đặt ra cho thiết kế giải pháp là phải vừa tự động hóa trên kho tin đa ngôn ngữ, vừa dựng hàng rào chống ảo giác và bảo vệ tuân thủ ngay từ kiến trúc gốc.

---

## Slide 3 — Bước 1 · Giải pháp Tổng thể BC02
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
- Nhờ **kiến trúc tách đôi kho dữ liệu** — tách biệt **Kho lưu trữ văn bản thô** khỏi **Kho dữ liệu đã xuất bản (Snapshot)** thông qua **con trỏ phiên bản nguyên tử (*atomic version pointer*)** — người đọc không bao giờ nhìn thấy bài nháp chưa kiểm chứng hoặc bài bị lỗi định dạng.
- Chú thích phạm vi: Dashboard, 4 scope (thêm Thai sản & Hỗ trợ sinh sản từ 11/11) và Trợ lý RAG là phần mở rộng MVP đã được người dùng dự án chốt ngoài BRD gốc.

---

## Slide 4 — Bước 2 · Pipeline Hệ thống Tổng thể & Kiến trúc Công nghệ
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
| **Thu thập & Trích xuất** | `httpx` · `feedparser` · `Trafilatura` · `Readability` (`Playwright` dự phòng khi trang dùng kết xuất động JavaScript) |
| **Embedding tự host** | `BAAI/bge-m3` (1.024 chiều, Hugging Face TEI CPU, chỉ mở cổng loopback `127.0.0.1:8080`) |
| **LLM qua Adapter** | OpenAI `gpt-5.4-mini` (trích xuất & kiểm chứng, hỏi đáp RAG) · Gemini `gemini-3.5-flash-lite` (dịch lớp hiển thị) |
| **Giao diện & Giám sát** | Streamlit (Workspace chuẩn `DESIGN.md`) · Langfuse v4 (trace metadata, không gửi nội dung nguồn) |

### Ghi chú diễn giả (Speaker Notes)
- Giải thích lý do tách tần suất: **Thu thập chạy liên tục 2 giờ/lần** để bắt kịp các feed RSS/cộng đồng trôi bài nhanh; trong khi **Xử lý AI, xếp hạng và báo cáo chạy theo kỳ tuần (01:00 thứ Hai UTC+7)** để tối ưu chi phí LLM và kiểm soát nhất quán theo kỳ.
- Mọi thành phần đều chạy nội bộ qua Docker Compose (`postgres`, `bge-m3`, `pipeline`, `dashboard`). Dashboard chỉ bind `127.0.0.1:8501`.
- Việc dùng **BGE-M3 tự host** giúp tính vector 1.024 chiều cho hàng nghìn bài báo đa ngôn ngữ (Việt–Anh–Trung–Hàn–Nhật) mà không phát sinh chi phí embedding API hay gửi toàn bộ kho thô ra ngoài.

---

# Chặng 2 — Nền móng Dữ liệu: Thu thập An toàn & Khám phá Thực tế (Slide 5–8)
> **Mạch dẫn Chặng 2:** Có bản thiết kế 4 tầng ở Chặng 1, bước triển khai đầu tiên (**Bước 3**) là mở **Cổng 1** thu thập văn bản an toàn từ mạng công khai, sau đó dùng **Bước 4 (EDA)** đo đạc kho dữ liệu thô thực tế — chính các nút thắt nhiễu, độ dài CJK/Việt và phân tán nguồn ở đây quyết định toàn bộ thiết kế phễu lọc 7 cổng ở Chặng 3.

## Slide 5 — Bước 3 · Thu thập Dữ liệu Đa luồng & Cổng Chính sách An toàn (Cổng 1)
- **Thông điệp chính (Key Takeaway):** Thu thập đa luồng kiểm soát an toàn mạng bằng phòng chống SSRF 2 tầng, tuân thủ `robots.txt` đóng khi lỗi (*fail-closed*) và trích xuất văn bản công khai chuẩn hoá.
- **Gợi ý bố cục HTML:** Trên (55%): Sơ đồ phương pháp Thu thập & Kiểm soát an toàn · Dưới (45%): Bảng 4 đầu nối nguồn & hướng giải quyết kỹ thuật.

### Nội dung hiển thị trên slide

```mermaid
flowchart TD
    A["Các Nguồn đang bật<br/>(4 luồng · Đa luồng song song)"] --> B["Cổng Chính sách An toàn<br/>Phòng chống SSRF 2 tầng (URL + DNS trước socket · Redirect ≤ 10)<br/>Tuân thủ robots.txt fail-closed · Giới hạn 1 req/2s/domain"]
    B --> C["Hàng đợi biên URL có trạng thái & Retry<br/>HTTP 403 dừng nguồn · 429 chờ Retry-After ≤ 3 lần<br/>URL Canonicalization (gỡ tham số theo dõi)"]
    C --> D["Trích xuất Nội dung chính & Thời gian<br/>Boilerplate Removal theo ngôn ngữ (bỏ comment, ảnh)<br/>Phân tích thẻ Meta + JSON-LD lấy đúng ngày đăng"]
    D --> E[("Kho lưu trữ văn bản thô<br/>Văn bản thuần + Hash nội dung + Metadata")]
```

| Luồng nguồn | Phương pháp đầu nối & Trích xuất | Ràng buộc an toàn & Phạm vi |
| :--- | :--- | :--- |
| **RSS / Atom** | Bộ đọc feed `feedparser` định kỳ, chuẩn hoá URL vào hàng đợi biên | Chỉ theo URL công khai hợp lệ; bỏ tham số theo dõi quảng cáo |
| **Web crawl / Sitemap** | Truy vấn bất đồng bộ qua `httpx`; dự phòng trình duyệt không đầu `Playwright` khi trang kết xuất JS động | Không đăng nhập, không giải CAPTCHA, không xoay proxy né chặn |
| **Search API** | Tổng hợp nguồn tìm kiếm tin tức công khai qua tầng adapter cấu hình | Kiểm soát hạn mức gọi API theo domain và chống tải trùng ở biên URL |
| **Cộng đồng công khai** | Mamari QA, Hello Bacsi, MarryBaby, diễn đàn công khai đã xác nhận | Chỉ lấy bài/câu hỏi chính; **không** lấy bình luận, tên hay ID người dùng |

### Ghi chú diễn giả (Speaker Notes)
- **Phòng chống SSRF 2 tầng & `robots.txt` *fail-closed*:** Trước khi gửi yêu cầu và tại mỗi bước chuyển hướng (*redirect*, tối đa 10 bước), hệ thống chuẩn hoá địa chỉ để chặn IP nội bộ/viết tắt (như `127.1`), đồng thời kiểm tra kết quả phân giải DNS bảo đảm là IP công khai trước khi mở socket để chống tấn công *DNS rebinding*. Tệp `robots.txt` được lưu đệm theo gốc (*Origin Caching*) theo cơ chế **fail-closed** và tự động loại trừ các trang lỗi HTML/JSON trả giả mã HTTP 200.
- **Điều phối tốc độ xuyên đa luồng (*Per-Domain Rate Limiting*) & Chuẩn hoá URL (*URL Canonicalization*):** Áp dụng khóa đồng bộ theo từng tên miền giữ trần **1 yêu cầu / 2 giây / domain** dù chạy nhiều worker song song; gặp HTTP `403` dừng ngay nguồn, gặp `429` chờ theo `Retry-After` tối đa 3 lần. URL đi qua bước **Canonicalization** gỡ tham số theo dõi (`utm_*`, `fbclid`, `gclid`, `&ref=rss`), đưa vào **Hàng đợi biên URL có trạng thái (*Stateful URL Frontier*)** để chống tải trùng và quản lý thử lại link lỗi.
- **Loại bỏ nhiễu trang (*Boilerplate Removal*) & Bóc tách ngày có cấu trúc:** Sử dụng `Trafilatura` và `Readability` theo thứ tự ưu tiên từng ngôn ngữ (chỉ lấy văn bản chính, loại bình luận/ảnh/video), kết hợp phân tích thẻ meta và `JSON-LD` giới hạn ở thực thể bài báo để lấy đúng ngày xuất bản thay vì ngày bình luận. *(Số liệu thực tế xem ở phần EDA Slide 6–8).*

---

## Slide 6 — Bước 4 · EDA Dữ liệu (1/3): Phễu Dữ liệu, Chất lượng Metadata & Hiệu suất Nguồn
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

## Slide 7 — Bước 4 · EDA Dữ liệu (2/3): Độ dài Đa ngôn ngữ & Phân bố Thị trường – Scope – Chiều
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

## Slide 8 — Bước 4 · EDA Dữ liệu (3/3): Mức Bằng chứng, Nguồn Độc lập & Diễn biến 9 Tuần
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

# Chặng 3 — Sàng lọc Sơ cấp: Phễu Lọc Phân tầng & Chuẩn hóa Đầu vào AI (Slide 9–11)
> **Mạch dẫn Chặng 3:** Dữ liệu thô sau Chặng 2 có tỷ lệ loại bỏ lớn, nhiều tin lặp từ nhiều báo và chênh lệch độ dài tới `~3×` giữa văn bản tiếng Việt và tiếng Trung/Nhật/Hàn. Chặng 3 xây **phễu lọc quy tắc `0 USD`** (**Bước 5–6**) và **bộ chuẩn hóa đoạn đầu vào công bằng** (**Bước 7**) trước khi đưa sang lõi AI ở Chặng 4.

## Slide 9 — Bước 5 · Toàn cảnh Lọc Dữ liệu 7 Cổng & Phân vai Phương pháp (Quy tắc vs AI)
- **Thông điệp chính (Key Takeaway):** Kết hợp phương pháp Quy tắc Tất định (chặn nhiễu, khóa cấu trúc, hậu kiểm) với AI (chỉ dùng ở bước hiểu ngữ nghĩa) giúp tối ưu chi phí và kiểm soát chặt chất lượng xuất bản.
- **Gợi ý bố cục HTML:** Trái (52%): Sơ đồ dọc 7 cổng gắn nhãn `[Quy tắc]` / `[AI]` · Phải (48%): Bảng Phân vai Phương pháp kỹ thuật theo từng giai đoạn.

### Nội dung hiển thị trên slide

```mermaid
flowchart TD
    G1["Cổng 1 [Quy tắc] · Thu thập & Kiểm soát an toàn<br/>Chống SSRF 2 tầng · robots.txt fail-closed · URL Canonicalization"] --> G2["Cổng 2 [Quy tắc] · Lọc Đồng đoạn theo ngữ cảnh<br/>Same-Paragraph Co-occurrence · Gắn nhãn đảo ngược được"]
    G2 --> G3["Cổng 3 [BGE-M3 + Quy tắc] · Gộp cụm & Khử trùng<br/>Argmax cosine ≥ 0,88 (30d) + Character 5-gram Shingling (Jaccard ≥ 0,80)"]
    G3 --> G4["Cổng 4 [LLM] · Sàng lọc sớm Triage (0–3) & Trích xuất<br/>Grade 0 dừng sớm · Dynamic Strict JSON Schema · Gắn cờ rủi ro"]
    G4 --> G5["Cổng 5 [Quy tắc + LLM Verifier] · Kiểm toán 2 lớp<br/>Hậu kiểm tất định → Kiểm toán AI độc lập → Sửa ≤ 1 lần"]
    G5 --> G6["Cổng 6 [Vector + Quy tắc] · Chọn lọc Top 10 & Đa dạng hóa<br/>Grade ≥ 2 · Tuổi ≤ 14d · Thuật toán MMR λ=0,7 · ≤ 3 tin/chiều"]
    G6 --> G7["Cổng 7 [Quy tắc] · Cổng Xuất bản & Dịch hậu kiểm<br/>≥ 1 tin · Lỗi < 10% · ≥ 3/4 luồng (42d) · 100% link"]
```

| Giai đoạn | Tỷ trọng AI | Phương pháp Quy tắc Tất định | Phương pháp AI đảm nhiệm |
| :--- | :--- | :--- | :--- |
| **Cổng 1–2** | **0% AI** | Chống SSRF 2 tầng, `robots.txt` fail-closed, lọc đồng đoạn lưu chữ ký quy tắc | *Không sử dụng* (chặn nhiễu trước với chi phí = 0) |
| **Cổng 3** | **Embedding** | **Character 5-gram Shingling** (`Jaccard ≥ 0,80`) khử đăng lại, loại URL seeding | **Dense Vector Clustering** (`BGE-M3` 1.024d) gộp bài cùng sự kiện (`cosine ≥ 0,88`) |
| **Cổng 4** | **LLM** | Cách ly ngữ cảnh (*Prompt-Injection Isolation*), phân bổ ngân sách, tắt toàn bộ tool | **AI Triage** loại Grade 0 sớm + **AI Extract** tóm tắt, gắn chủ đề & cờ rủi ro |
| **Cổng 5** | **Quy tắc + LLM** | Kiểm toán Lớp 1 (độ phủ tóm tắt, quy đổi vạn/ức, ánh xạ `SHA-256`) + kiểm ngược Verifier | **Independent LLM Verifier** kiểm toán từng nhận định theo 7 nhãn lỗi tường minh |
| **Cổng 6–7** | **0% LLM** | **Maximal Marginal Relevance (MMR)** trên vector sẵn có + Cổng Xuất bản cô lập lĩnh vực | *Không gọi LLM* (chỉ tái sử dụng vector đã tính từ Cổng 3) |
| **Hậu xuất bản** | **LLM + Quy tắc** | Hậu kiểm định lượng bảo toàn số quy đổi, ngày, tiền tệ, URL, phủ định, CJK | Dịch tách lớp hiển thị phần ngoại ngữ còn sót (giữ nguyên Snapshot gốc) |

### Ghi chú diễn giả (Speaker Notes)
- **Nguyên tắc phân vai Quy tắc Tất định vs AI:** BC02 không giao toàn quyền lọc hay tự kiểm tra cho AI. Những gì kiểm tra được bằng quy tắc tất định (an toàn mạng, đồng xuất hiện từ khóa, trùng lặp mặt chữ, ép lược đồ JSON, quy đổi đơn vị số Đông Á `만/억`, điều kiện cổng xuất bản) đều giải quyết bằng **thuật toán và quy tắc xác định**. AI chỉ tham gia ở khâu cần **hiểu ngữ nghĩa đa ngôn ngữ** (gộp cụm sự kiện xuyên ngôn ngữ, sàng lọc/trích xuất ngữ nghĩa, kiểm toán đối chiếu câu nghĩa và dịch hiển thị).
- **4 Nguyên tắc thiết kế luồng lọc BC02:**
  1. **Rẻ trước – Đắt sau:** Cổng 1–2 chặn nhiễu trước khi tính vector BGE-M3 (Cổng 3) hay gọi mô hình ngôn ngữ lớn (Cổng 4–5).
  2. **Đảo ngược được (*Reversible Screening*):** Cổng 2 không xóa dữ liệu trong kho thô, chỉ gắn nhãn đánh dấu kèm chữ ký quy tắc để có thể lọc lại tức thì khi thay đổi từ khóa.
  3. **Giữ & gắn cờ, không xóa mù quảng cáo/kiêng cữ:** Giữ nguyên để trừ điểm (`-0,21`) và gắn cờ cần rà soát.
  4. **Tách 3 cấp độ đầu ra:** *Ứng viên AI* ≠ *Top 10 báo cáo* (`Grade ≥ 2`, `≤ 14 ngày`, MMR) ≠ *Điều kiện xuất bản toàn lĩnh vực* (Cổng Xuất bản).

---

## Slide 10 — Bước 6 · Cổng 2 & 3: Lọc Đồng đoạn Ngữ cảnh & Gộp Cụm Sự kiện Đa ngôn ngữ
- **Thông điệp chính (Key Takeaway):** Áp dụng khớp đồng xuất hiện trong cùng một đoạn văn (*Same-Paragraph Co-occurrence*) không phá hủy dữ liệu, sau đó gộp sự kiện bằng Vector dày đặc + Shingle 5 ký tự.
- **Gợi ý bố cục HTML:** Trên: Sơ đồ rẽ nhánh phương pháp lọc & gộp cụm · Dưới: Bảng 4 nhóm từ vựng tín hiệu thị trường.

### Nội dung hiển thị trên slide

```mermaid
flowchart TD
    R["Bài trong Kho lưu trữ thô"] --> U{"1. URL Pattern Filtering<br/>Host công khai & không phải trang tìm kiếm/thẻ?"}
    U -->|"Không"| EX1["Loại trừ (URL không hợp lệ / trang danh mục)"]
    U -->|"Có"| D{"2. Kiểm tra kích thước & độ mới<br/>Độ dài ≥ 200 ký tự & Tuổi ≤ 42 ngày?"}
    D -->|"Không"| EX2["Loại trừ (Quá ngắn / Quá cũ)"]
    D -->|"Có"| M["3. Chuẩn hoá Unicode · Ambiguous Phrase Masking<br/>Quét từ khóa lĩnh vực theo từng đoạn văn"]
    M -->|"Không khớp lĩnh vực"| EX3["Loại trừ (Ngoài phạm vi)"]
    M -->|"Khớp lĩnh vực"| S{"4. Thuộc luồng Hỏi đáp<br/>cộng đồng công khai?"}
    S -->|"Có (Nhu cầu trực tiếp)"| CAN1["Ứng viên (Luồng cộng đồng)<br/>Gắn nhãn đảo ngược + chữ ký quy tắc"]
    S -->|"Không (Báo/Web/Tìm kiếm)"| SIG{"Same-Paragraph Co-occurrence<br/>Có Tín hiệu thị trường CÙNG ĐOẠN?"}
    SIG -->|"Có"| CAN2["Ứng viên (Tin thị trường)<br/>Gắn nhãn đảo ngược + chữ ký quy tắc"]
    SIG -->|"Không"| REV["Giữ lại rà soát (Thiếu tín hiệu thị trường)"]
    CAN1 --> C3["Cổng 3 · Argmax Dense Clustering (BGE-M3 cosine ≥ 0,88, 30d)<br/>+ Tokenizer-free 5-gram Shingling (Jaccard ≥ 0,80)<br/>+ Loại nguồn quảng cáo trá hình (seeding) khi đếm báo độc lập"]
    CAN2 --> C3
```

| Nhóm tín hiệu thị trường (5 ngôn ngữ) | Từ khóa đại diện |
| :--- | :--- |
| **Dịch vụ / Sản phẩm mới** | ra mắt, khai trương, công bố gói, launches, 개원, 출시, 開業, 新サービス |
| **Đầu tư / Mở rộng** | gọi vốn, mua lại, mở rộng, funding, acquires, 투자, 인수, 融资, 買収 |
| **Nhu cầu / Giá cả** | khảo sát, nhu cầu dịch vụ, bảng giá, pricing, 이용료, 市场规模, 料金 |
| **Chính sách / Xử phạt** | chính sách, bảo hiểm, xử phạt, đóng cửa, policy, 과태료, 行政処分 |

### Ghi chú diễn giả (Speaker Notes)
- **Phương pháp Lọc Đồng đoạn (*Same-Paragraph Co-occurrence & Ambiguous Phrase Masking*):** Trước khi tách đoạn, hệ thống chuẩn hoá văn bản và che các cụm từ đồng âm gây nhiễu (như *"sau sinh nhật"*), loại trang danh mục bằng biểu thức chính quy (*URL Pattern Filtering*), rồi bắt buộc từ khóa lĩnh vực và tín hiệu thị trường phải cùng xuất hiện **trong một đoạn văn** — chặn triệt để bài sức khỏe phổ thông dính chữ "giá/chính sách" ở chân trang quảng cáo. Kết quả chỉ gắn nhãn siêu dữ liệu không phá hủy (*Reversible Metadata Tagging*) kèm mã băm quy tắc nên chạy lại tức thì không cần thu thập lại.
- **Nhánh ngoại lệ cho Cộng đồng công khai:** Bài hỏi đáp cộng đồng (Mamari QA, Hello Bacsi, MarryBaby, 82cook...) phản ánh trực tiếp nhu cầu khách hàng nhưng ít dùng thuật ngữ kinh doanh, nên đi thẳng thành Ứng viên để bước **AI Triage** đánh giá độ liên quan.
- **Phương pháp Cổng 3 (*Argmax Dense Clustering* & *Tokenizer-free Shingling*):**
  1. **Gộp cụm sự kiện xuyên ngôn ngữ:** Dùng vector `BAAI/bge-m3` (`1.024` chiều) duyệt toàn bộ cụm trong cửa sổ `30 ngày` và gán vào cụm có **`cosine` lớn nhất `≥ 0,88`** (*Argmax*), khắc phục lỗi phụ thuộc thứ tự dữ liệu khi bài đăng lại bám nhầm vào cụm cũ cùng chủ đề.
  2. **Khử trùng lặp đa ngữ không cần bộ tách từ (*Tokenizer-free Character 5-gram Shingling*):** Đo độ tương đồng mặt chữ **Jaccard `≥ 0,80`** trên tập shingle 5 ký tự để hoạt động đồng nhất cho cả tiếng Việt, Anh, Trung, Hàn, Nhật và loại trừ URL quảng cáo trá hình (*seeding*) khi đếm số nguồn độc lập. *(Giới hạn mở: cụm liên ngôn ngữ Nhật–Hàn cosine `0,72–0,74` chờ bộ 200 cặp nhãn người).*

---

## Slide 11 — Bước 7 · Tiền xử lý Dữ liệu Thô & Đóng gói Đầu vào AI (Raw → Prompt)
- **Thông điệp chính (Key Takeaway):** Không đưa bài thô trực tiếp vào LLM: mọi ứng viên đều qua **Content-Addressed Caching (`SHA-256`)**, lập lịch bảo toàn độ phủ luồng, chia ngân sách ngữ cảnh và phân đoạn định danh vị trí.
- **Gợi ý bố cục HTML:** Trên (54%): Sơ đồ `flowchart LR` biến đổi từ Ứng viên thô → Đầu vào đóng kín cho AI · Dưới (46%): Bảng 4 phương pháp tiền xử lý dữ liệu trước LLM.

### Nội dung hiển thị trên slide

```mermaid
flowchart LR
    C["Cụm Ứng viên<br/>(đã gộp từ BGE-M3)"] --> H{"1. Content-Addressed Caching<br/>Kiểm tra mã băm SHA-256"}
    H -->|"Đã loại / Đã xuất bản"| SKIP["Bỏ qua (0 tốn AI)"]
    H -->|"Đã có bản xác minh"| REUSE["Tái sử dụng (Chi phí = 0)"]
    H -->|"Cụm mới"| Q{"2. Stream-Stratified Priority Queuing<br/>Nhiều nguồn → Mới hơn · Giữ đủ luồng<br/>Trần ≤ 60 cụm/lĩnh vực"}
    Q -->|"Vượt trần 60"| DEF["Hoãn sang kỳ kế tiếp"]
    Q -->|"Trong hạn mức"| PK["3. Multi-Document Context Packing<br/>Bài dài nhất làm gốc + ≤ 2 bài liên quan<br/>Phân bổ đều trong trần 24.000 ký tự"]
    PK --> SEG["4. Indexed Passage Chunking & Cách ly<br/>Cắt đoạn 240 ký tự (s0.p0...) · Escape đánh dấu<br/>Chống Prompt-Injection · Tắt tool ngoài"]
    SEG --> AI["Ngữ cảnh đóng kín gửi LLM<br/>(Kèm Rubric & Nhắc tiếng Việt cuối khối)"]
```

| Phương pháp tiền xử lý đầu vào AI | Hướng giải quyết & Cơ chế hoạt động |
| :--- | :--- |
| **1. Bộ nhớ đệm định địa chỉ theo nội dung (*Content-Addressed Caching*)** | Tạo mã băm `SHA-256` từ nội dung cụm bài, cấu hình lĩnh vực, thang Rubric và phiên bản mô hình/lời nhắc; không bao giờ coi bài từng trượt kiểm toán là đã hoàn tất. |
| **2. Hàng đợi ưu tiên phân tầng theo luồng (*Stream-Stratified Priority Queuing*)** | Ưu tiên cụm nhiều nguồn độc lập hơn rồi ngày đăng mới hơn; nhấc đại diện từng luồng nguồn lên trước khi cắt trần `60 cụm/lĩnh vực` để giữ độ phủ `≥ 3/4` luồng. |
| **3. Đóng gói đa nguồn & Chia ngân sách (*Context Packing & Budget Allocation*)** | Chọn bài đầy đủ nhất làm nguồn chính (`s0`), ghép tối đa `2` bài liên quan (`s1, s2`), trừ phần đầu hướng dẫn (`3.000` ký tự) + Rubric rồi chia đều quỹ trong trần `24.000` ký tự. |
| **4. Phân đoạn định danh & Cách ly (*Indexed Chunking & Prompt-Injection Isolation*)** | Băm từng bài thành bảng đoạn `240` ký tự gắn mã vị trí (`s0.p0`...), thoát ký tự đánh dấu, bọc dữ liệu tách khỏi chỉ dẫn, tắt quyền gọi tool và lặp lại yêu cầu tiếng Việt ở cuối. |

### Ghi chú diễn giả (Speaker Notes)
- **Tiết kiệm & Chạy lại an toàn (*Content-Addressed Caching*, `SHA-256`):** Bằng cách băm toàn bộ chữ ký đầu vào (gồm nội dung thô, từ khóa lĩnh vực, Rubric, mô hình và phiên bản lời nhắc), pipeline có thể chạy lại an toàn tuyệt đối: cụm tin không đổi đã xuất bản được bỏ qua, cụm đã có kết quả kiểm chứng hợp lệ được tái sử dụng không tốn thêm chi phí AI, và chỉ gọi lại LLM khi có bài mới gộp vào cụm hoặc thay đổi cấu hình.
- **Bảo toàn cân bằng đa luồng (*Stream-Stratified Priority Queuing*):** Khi lượng ứng viên vượt trần `60 cụm/lĩnh vực`, thay vì chỉ lấy các tin mới nhất dễ khiến một luồng báo chí dồn dập chiếm hết hàng đợi, hệ thống ưu tiên nhặt ít nhất một cụm đại diện cho mỗi luồng nguồn hiện có trước khi phân bổ phần suất còn lại.
- **Đóng gói đa nguồn & Phân đoạn định danh vị trí:** Gộp nhiều bài cùng sự kiện giúp AI tự đối chiếu phát hiện mâu thuẫn số liệu liên nguồn và lọc quảng cáo trá hình; còn kỹ thuật **Indexed Passage Chunking** (`240` ký tự) buộc mô hình trả về mã đoạn có thật thay vì tự chép lại nguyên văn dễ sai dấu câu tiếng Hàn/Nhật/Trung. Chèn **nhắc lại ngôn ngữ tiếng Việt ở cuối khối dữ liệu (*Recency Prompt Reinforcement*)** để khắc phục hiện tượng mô hình sao chép nguyên chữ nguồn CJK.

---

# Chặng 4 — Lõi Trí tuệ AI: Chấm điểm, Trích xuất, Kiểm toán & Xuất bản (Slide 12–15)
> **Mạch dẫn Chặng 4:** Sau khi dữ liệu thô được lọc sạch và chia đoạn công bằng ở Chặng 3, Chặng 4 giải thích trọn vẹn **lõi trí tuệ AI**: quy tắc quyết định bài nào được chấm điểm xếp hạng (**Bước 8**), đặc tả từng bước AI làm việc và kiểm toán 2 lớp (**Bước 9**), đến Cổng Xuất bản trước khi sang Trợ lý RAG (**Bước 10–10B**).

## Slide 12 — Bước 8 · Đường đi Quyết định: Khi nào 1 Bản tin Qua Lọc & Được Chấm điểm Xếp hạng?
- **Thông điệp chính (Key Takeaway):** Một bản tin phải qua 3 tầng gạn lọc liên tiếp (Lọc đồng đoạn → Sàng lọc sớm AI Triage → Kiểm toán 2 lớp & `Grade ≥ 1`) mới được tính điểm xếp hạng $D$, và cần `Grade ≥ 2` để vào Top 10.
- **Gợi ý bố cục HTML:** Trên (54%): Sơ đồ cây quyết định `flowchart TD` 4 nấc cho 1 bản tin · Dưới (46%): Bảng thang điểm Rubric `0–3` và kết quả đầu ra ở từng mức.

### Nội dung hiển thị trên slide

```mermaid
flowchart TD
    RAW["1 Bản tin trong Kho lưu trữ thô"] --> N1{"Nấc 1 · Lọc Quy tắc Đồng đoạn (0% AI)<br/>URL công khai · không phải trang tag · ≥ 200 ký tự · ≤ 42d<br/>Khớp lĩnh vực + Tín hiệu thị trường cùng đoạn (trừ CĐ)?"}
    N1 -->|"Không"| EX["Loại trừ / Giữ rà soát<br/>(Chưa vào AI · Không chấm điểm)"]
    N1 -->|"Có (Ứng viên)"| N2{"Nấc 2 · AI Triage (6.000 ký tự đầu)<br/>Chấm nhanh Rubric 0–3"}
    N2 -->|"Grade = 0"| TR["Dừng sớm (Loại ở Triage)<br/>0 gọi Extract · Không tính lỗi cổng xuất bản"]
    N2 -->|"Grade 1–3<br/>(hoặc lỗi gọi → fail-safe)"| N3{"Nấc 3 · Trích xuất + Kiểm toán 2 lớp<br/>Qua Lớp 1 Quy tắc & Lớp 2 Verifier (sửa ≤ 1)<br/>VÀ điểm liên quan ≥ 1?"}
    N3 -->|"Trượt kiểm toán"| HD["Giữ lại (Không xuất bản)<br/>Không chấm điểm · Cộng vào tỷ lệ lỗi LLM"]
    N3 -->|"Đạt kiểm toán nhưng Grade = 0"| DR["Loại khỏi bảng xuất bản<br/>Không chấm điểm xếp hạng"]
    N3 -->|"Đạt kiểm toán & Grade ≥ 1"| RANK["ĐƯỢC CHẤM ĐIỂM XẾP HẠNG D<br/>(D = 0,70R + 0,15F + 0,15S − P)"]
    RANK --> N4{"Nấc 4 · Chọn lọc Top 10 (MMR)<br/>Grade ≥ 2 · Có tiêu đề · Tuổi ≤ 14d · ≤ 3 tin/chiều?"}
    N4 -->|"Grade = 1 hoặc > 14d"| SNAP["Lưu kho Snapshot<br/>(Chatbot tra cứu được · Không vào Top 10)"]
    N4 -->|"Đạt"| TOP["LỌT TOP 10 BÁO CÁO<br/>(Hiển thị Dashboard & Email tuần)"]
```

| Điểm Rubric (Trị $R$) | Tiêu chí đánh giá nội dung theo từng lĩnh vực | Qua Triage (Nấc 2)? | Được chấm điểm $D$ (Nấc 3)? | Vào Top 10 (Nấc 4)? |
| :--- | :--- | :--- | :--- | :--- |
| **Điểm 3 (`R = 1,00`)** | Liên quan trực tiếp, đáng đọc: dịch vụ/sản phẩm/công nghệ mới, giá cả, đầu tư, số liệu thị trường, chính sách, biến đổi nhu cầu rõ. | **Qua** | **Có** (nếu đạt kiểm toán) | **Có** (nếu `≤ 14d` & qua MMR) |
| **Điểm 2 (`R = 0,67`)** | Liên quan, có thông tin hữu ích: đúng lĩnh vực và có chi tiết cụ thể nhưng phạm vi hẹp hoặc không phải tin mới nổi bật. | **Qua** | **Có** (nếu đạt kiểm toán) | **Có** (nếu `≤ 14d` & qua MMR) |
| **Điểm 1 (`R = 0,33`)** | Chạm chủ đề: nhắc thoáng qua, câu chuyện cá nhân hoặc lời khuyên sức khỏe chung không có số liệu/dữ kiện thị trường. | **Qua** (kể cả khi `0/1`) | **Có** (nếu đạt kiểm toán) | **Không** (chỉ lưu kho Snapshot) |
| **Điểm 0 (`R = 0,00`)** | Không liên quan: lạc chủ đề, tin rác, từ khóa đồng âm hoặc rơi vào danh mục loại trừ chéo của lĩnh vực khác. | **Dừng sớm** | **Không** | **Không** |

### Ghi chú diễn giả (Speaker Notes)
- **4 Quy tắc vàng khi chấm điểm theo Rubric:**
  1. **Chấm theo nội dung thực chất, độc lập từng lĩnh vực:** Không thiên vị theo tên cơ quan báo chí; một bài gói dịch vụ trọn gói trước và sau sinh có thể đạt `Grade 3` ở *Dịch vụ thai sản* nhưng chỉ `Grade 1` ở *Ở cữ* tùy mức độ chi tiết.
  2. **Tách bạch Độ liên quan (`0–3`) với Cờ độ tin cậy:** Quảng cáo trá hình (nội dung quảng bá không công bố) và kiêng cữ dân gian trình bày như lời khuyên vẫn được chấm điểm liên quan bình thường rồi gắn **cờ nguồn chưa đáng tin cậy** (bị trừ `-0,21` trong công thức $D$); ngược lại, thông cáo ra mắt dịch vụ, tin chính sách, báo cáo thị trường và câu hỏi cộng đồng **không** bị gắn cờ này.
  3. **Nguyên tắc an toàn 2 chiều khi phân vân:** Ở **Nấc 2 (Triage)**, phân vân giữa `0` và `1` phải chọn `1` (*fail-safe* tránh bỏ sót tin, lỗi gọi cũng đẩy sang Extract); ngược lại ở **Nấc 3 (Trích xuất)**, phân vân giữa hai mức (ví dụ `2` và `3`) phải chọn **mức thấp hơn** để bảo vệ độ tinh cho Top 10.
  4. **Ngăn cờ kiểm tra giả & Ranh giới loại trừ chéo:** Nghi ngờ về mức độ liên quan hay dạng bài chỉ dùng để hạ điểm `relevance`, **không** tự bật cờ `Cần kiểm tra`. Ngoài ra, bộ tiêu chí khóa chặt ranh giới loại trừ (`Grade 0`): *Dịch vụ thai sản* chấm `0` tin ở cữ/IVF/nghỉ kết hôn; *Hỗ trợ sinh sản (IVF)* chấm `0` tin ở cữ/khám thai/gói sinh; bài y khoa thuần túy chỉ đạt điểm cao khi cho thấy dịch chuyển dịch vụ, sản phẩm, nhu cầu hoặc chính sách.

---

## Slide 13 — Bước 9 · Đặc tả Vận hành AI Trích xuất & Kiểm toán Bản tin 2 Lớp (Cổng 4 & 5)
- **Thông điệp chính (Key Takeaway):** Quy định rõ từng bước AI làm việc (*Nhúng → Sàng lọc → Trích xuất ép Schema → Kiểm toán 2 lớp & Tự sửa*) với đầu vào cách ly, tắt công cụ ngoài và hợp đồng JSON chặt để triệt tiêu ảo giác.
- **Gợi ý bố cục HTML:** Trên (44%): Sơ đồ vòng lặp Cổng 4 & 5 (`Triage → Extract → Kiểm toán Lớp 1 → Verifier Lớp 2 → Tự sửa ≤ 1 → Bản đồ SHA-256`) · Dưới (56%): Bảng Đặc tả Hợp đồng AI 4 bước (`Input Spec | AI làm gì & Quy tắc | Output Contract`).

### Nội dung hiển thị trên slide

```mermaid
flowchart LR
    T["Cổng 4A · Fail-Safe Semantic Triage<br/>Rubric 0–3 · Cache hash · Lỗi → sang Extract"] -->|"Grade 0"| STOP["Dừng sớm<br/>(0 tính lỗi cổng)"]
    T -->|"Grade 1–3"| S["Chia đoạn định danh 240 ký tự<br/>s0.p0, s0.p1... + Tối đa 3 bài"]
    S --> E["Cổng 4B · Structured Extraction<br/>Dynamic Constrained JSON Schema<br/>Cách ly ngữ cảnh · Tắt toàn bộ tool"]
    E --> C1["Cổng 5A · Kiểm toán Lớp 1 (Quy tắc tất định)<br/>Quy đổi vạn/ức · Phủ 100% tóm tắt · Khớp ID<br/>Chặn ngoại ngữ sót · Mâu thuẫn ≥ 2 URL"]
    C1 --> C2["Cổng 5B · Kiểm toán Lớp 2 (Independent LLM Verifier)<br/>Chấm từng nhận định theo 7 nhãn lỗi<br/>+ Kiểm ngược chứng cứ & độ đủ của Verifier"]
    C2 -->|"Đạt"| POST["Gắn Bản đồ truy vết SHA-256<br/>Đối chiếu từ điển thuật ngữ & cờ"]
    C1 -->|"Lỗi"| R["Gom toàn bộ lỗi thành phản hồi<br/>Tự sửa có giới hạn (≤ 1 lần)"]
    C2 -->|"Bác"| R
    R -->|"Thử lại"| C1
    R -->|"Vẫn lỗi"| HOLD["Giữ tin (Không xuất bản) · Lưu nhật ký lỗi"]
```

| Tầng / Lượt AI | Đầu vào (*Input Spec*) | AI đang làm gì & Quy tắc bắt buộc | Đầu ra Schema (*Output Contract*) & Cổng lỗi |
| :--- | :--- | :--- | :--- |
| **Bước AI 1 · Nhúng Ngữ nghĩa (`BAAI/bge-m3` tự host)** | Tối đa `8.000` ký tự văn bản ứng viên đã vượt qua lọc đồng đoạn (`0%` AI). | Chuyển văn bản `5` ngôn ngữ sang không gian vector chung để gộp các bài khác báo/khác ngôn ngữ nói cùng một sự kiện (`cosine` lớn nhất `≥ 0,88` trong `30` ngày) và phục vụ đa dạng hóa MMR. | Vector `1.024` chiều cố định; kiểm tra đúng số chiều, chạy hoàn toàn cục bộ trên CPU, không gửi toàn văn kho thô ra API ngoài. |
| **Bước AI 2 · Sàng lọc Sớm (*AI Triage*, `gpt-5.4-mini`)** | `6.000` ký tự đầu của bài chính + tên lĩnh vực + thang chấm Rubric `0–3` (cách ly dữ liệu, tắt công cụ). | Đọc ngữ cảnh để chặn sớm bài dùng đúng từ khóa nhưng lạc chủ đề thị trường; chỉ chấm `0` khi chắc chắn không liên quan; phân vân `0/1` bắt buộc chọn `1` để tránh bỏ sót. | JSON `{điểm liên quan (0–3), lý do 1 câu}` (`≤ 300` token). Điểm `0` dừng sớm (`0` gọi trích xuất, không tính lỗi cổng); lỗi kỹ thuật đẩy sang trích xuất (*fail-safe*). |
| **Bước AI 3 · Trích xuất Cấu trúc (*AI Extract*, `gpt-5.4-mini`)** | Cụm `≤ 3` bài (`s0` dài nhất + `s1, s2`) chia đều quỹ `24.000` ký tự thành bảng đoạn `240` ký tự mã `sX.pY` + Rubric + thuật ngữ chuẩn + nhắc tiếng Việt cuối khối. | Tóm tắt tiếng Việt `≤ 3` câu + tiêu đề chuẩn thuật ngữ; chọn `1` chiều chính, `0–3` chủ đề, quốc gia thị trường, chấm lại `0–3`; trích `7` loại số liệu, thông số, nổi bật khách hàng (ẩn danh); chỉ ra mâu thuẫn `≥ 2` nguồn; gắn cờ quảng cáo trá hình/kiêng cữ; tách tóm tắt thành nhận định nguyên tử, mỗi nhận định đúng `1` mã đoạn. | JSON Schema động khóa cứng danh mục (`enum` chiều/chủ đề/cờ/URL đầu vào/URL seeding) + regex mã đoạn (`≤ 2.500` token, tắt tool); thiếu dữ kiện ghi `[Chưa có thông tin]` + cờ kiểm tra. |
| **Bước AI 4 · Kiểm toán Độc lập & Dịch Hiển thị (`Verifier` + `Gemini`)** | Verifier nhận toàn văn bảng đoạn gốc + bản nháp đã giải mã nguyên văn trích dẫn; mô hình dịch (`Gemini`) nhận lô `≤ 20` chuỗi ngoại ngữ còn sót + từ điển thuật ngữ. | **Verifier độc lập** đối chiếu tính nhất quán nguồn cho từng nhận định `0..N-1` theo **7 nhãn lỗi** (*đạt, thực thể, số, ngày, nguồn gán, suy diễn, tư vấn*). **Dịch hiển thị** chỉ chạy sau Cổng Xuất bản để chuyển chữ ngoại văn sang tiếng Việt mà không sửa Snapshot gốc. | Verifier xuất JSON `{đạt tổng thể, lý do, mã đoạn chứng cứ, bảng chấm từng nhận định}`; hệ thống kiểm ngược chứng cứ của Verifier, gom lỗi cho **tự sửa `≤ 1` lần**, trượt tiếp thì **giữ tin**. Bản dịch trượt hậu kiểm giữ nhãn chờ bản dịch. |

### Ghi chú diễn giả (Speaker Notes)
- **Vì sao tách AI Pipeline thành các bước độc lập (*Triage → Extract → Verifier*) và cách ly ngữ cảnh?** Một prompt gộp duy nhất dễ khiến mô hình vừa bịa dữ kiện vừa tự chấm "đạt". Do đó văn bản web luôn được thoát ký tự thẻ đánh dấu, bọc riêng khỏi chỉ dẫn hệ thống, tắt toàn bộ công cụ ngoài (`tools` rỗng), kiểm soát chi phí theo byte trước khi gọi và chèn lời nhắc tiếng Việt cuối khối dữ liệu để chống sót chữ CJK. Tách **Triage** (`≤ 300` token) loại rẻ tin lạc đề; tách **Extract** khóa chặt `enum` danh mục/URL ngay trong JSON Schema; tách **Verifier** giúp kiểm chéo khách quan từng nhận định nguyên tử.
- **Quy chuẩn trích xuất `7` nhóm số liệu & `5` loại lý do kiểm tra:** Mô hình trích xuất phân loại số liệu vào `7` nhóm (*giá cả, công suất/quy mô, nhu cầu, gọi vốn, chính sách/trợ cấp, gói dịch vụ, công nghệ*), giữ riêng phần nổi bật ẩn danh của khách hàng và chỉ ghi mâu thuẫn khi có `≥ 2` URL đầu vào khác nhau. Đồng thời tách biệt nhóm nghi ngờ độ liên quan/loại bài (chỉ hạ điểm, không bật cờ giả `Cần kiểm tra`) khỏi nhóm *thiếu dữ kiện, mâu thuẫn liên nguồn, nguồn chưa đáng tin cậy, số liệu nguồn tự ghi chưa kiểm chứng*.
- **Kiểm toán 2 lớp, Tự sửa `≤ 1` lần & Bản đồ truy vết `SHA-256`:** **Lớp 1 (Quy tắc tất định)** chặn nhanh lỗi cấu trúc và lỗi dịch sai bậc `10.000` (`만/万/萬` vs `triệu`) / `100 triệu` (`억/亿/億` vs `tỷ`), bắt buộc `100%` câu tóm tắt khớp nhận định gốc. **Lớp 2 (AI Kiểm toán độc lập)** chấm từng nhận định theo `7` nhãn lỗi và bị hệ thống kiểm ngược xem đoạn trích có nằm trong bài gốc hay không. Mọi lỗi được gom phản hồi cho AI sửa tối đa `1` lần; trượt tiếp thì giữ tin cộng vào ngưỡng `< 10%` của Cổng Xuất bản (`Slide 14`), đạt chuẩn thì gắn bản đồ vị trí byte + mã băm `SHA-256`. *(Số liệu giảm lỗi thực tế qua các phiên bản xem tại Slide 21).*

---

## Slide 14 — Bước 10 · Cổng 6 & 7: Chọn lọc Top 10, Cổng Xuất bản & Dịch Hậu kiểm
- **Thông điệp chính (Key Takeaway):** Cổng 6 tối ưu đa dạng tin bằng **Maximal Marginal Relevance (MMR)** (không gọi LLM); Cổng 7 khóa chất lượng cô lập từng lĩnh vực trước khi dịch hiển thị hậu kiểm và lập chỉ mục RAG.
- **Gợi ý bố cục HTML:** Trên: Sơ đồ luồng Cổng 6 → Cổng 7 → Dịch hậu kiểm → Lập chỉ mục RAG → 3 Đầu ra · Dưới: Bảng 4 phương pháp kiểm soát đầu ra.

### Nội dung hiển thị trên slide

```mermaid
flowchart LR
    V["Tin đã kiểm toán<br/>theo từng Lĩnh vực"] --> C6["Cổng 6 [Vector + Quy tắc] · Chọn Top 10<br/>Grade ≥ 2 · Tuổi ≤ 14 ngày · Có tiêu đề<br/>Thuật toán MMR λ=0,7 · ≤ 3 tin/chiều"]
    C6 --> G{"Cổng 7 [Quy tắc] · Cổng Xuất bản<br/>1. Có ≥ 1 tin đạt · 2. Lỗi LLM < 10%<br/>3. ≥ 3/4 luồng (42d) · 4. 100% có link"}
    G -->|"ĐẠT"| TR["Dịch tách lớp hiển thị & Hậu kiểm<br/>Chỉ định cụm CJK sót · Kiểm bảo toàn số/ngày/tiền tệ"]
    TR --> IDX["Lập chỉ mục RAG (BGE-M3 + Chunking)<br/>Chỉ lập chỉ mục Snapshot đã qua Cổng Xuất bản"]
    IDX --> OUT["Cập nhật Con trỏ Snapshot<br/>Dashboard · Excel (hộp thư/SMTP) · RAG"]
    G -->|"KHÔNG ĐẠT"| KEEP["Giữ nguyên kỳ cũ của Lĩnh vực đó<br/>Ghi rõ lý do · Chặn chạy bù ghi đè kỳ mới"]
```

| Phương pháp kiểm soát đầu ra | Hướng giải quyết & Cơ chế an toàn |
| :--- | :--- |
| **Cổng xuất bản cô lập & Khóa phân tán (*Scoped Gate & Distributed Locking*)** | Kiểm từng lĩnh vực độc lập dưới khóa đồng bộ tiến trình; ngăn kỳ chạy bù lịch sử ghi đè lên kỳ xuất bản mới hơn. |
| **Dịch lớp hiển thị hậu kiểm định lượng (*Display Translation + Post-Audit*)** | Hậu kiểm tất định đối chiếu giá trị số sau quy đổi bậc `만/억`, ngày tháng, nhóm tiền tệ/đơn vị, URL, ý nghĩa phủ định và ký tự ngoại ngữ sót. |
| **Tách lớp hiển thị khỏi dữ liệu gốc (*Snapshot Integrity*)** | Bản Snapshot đã xác minh giữ nguyên văn bản và bằng chứng trích dẫn gốc để đối chiếu, không bị sửa đổi khi dịch lại giao diện. |
| **Sổ cái giao nhận chống trùng (*Idempotent Delivery Ledger*)** | Theo dõi trạng thái gửi thư bảo đảm tối đa 1 email/tuần; danh sách người nhận chỉ cấu hình qua biến môi trường, không lưu vào CSDL. |

### Ghi chú diễn giả (Speaker Notes)
- **Phương pháp chọn lọc đa dạng hóa (*Maximal Marginal Relevance — MMR*):** Từ tập tin đã kiểm toán trong kỳ, hệ thống lọc bỏ tin chạm nhẹ (`Grade 1`), thiếu tiêu đề hoặc quá `14 ngày`, sau đó chạy thuật toán **MMR ($\lambda=0{,}7$)** trực tiếp trên vector BGE-M3 có sẵn kết hợp hạn mức tối đa `3 tin/chiều`, giúp vừa giữ điểm liên quan cao vừa tránh tin lặp góc nhìn chiếm hết Top 10.
- **Cổng Xuất bản cô lập theo lĩnh vực (*Scoped Publish Gate* & Cửa sổ trượt `42 ngày`):** Cả 4 điều kiện tất định (có tin đạt, lỗi LLM `< 10%`, phủ tối thiểu `3/4` luồng nguồn tính trên cửa sổ trượt `42 ngày` để một tuần cộng đồng ít bài không chặn oan cả lĩnh vực, và `100%` tin có liên kết nguồn) được kiểm tra độc lập cho từng lĩnh vực trước khi dịch chuyển con trỏ xuất bản.
- **Phương pháp Dịch tách lớp hiển thị có hậu kiểm (*Deterministic Translation Post-Audit*):** Để khắc phục việc mô hình dịch hay bỏ qua cụm ngoại ngữ ngắn xen trong câu tiếng Việt, hệ thống trích sẵn danh sách cụm ngoại ngữ cần dịch kèm từ điển thuật ngữ chuẩn. Mọi câu sau dịch đều qua bộ hậu kiểm định lượng đối chiếu tổng giá trị số sau quy đổi đơn vị, ngày tháng, đơn vị tiền tệ, URL và từ phủ định (`không bao gồm / 미포함 / 不含`); câu không đạt hiển thị nhãn chờ bản dịch tiếng Việt.
- Mọi màn hình Báo cáo, Excel và Email đều mang dòng nhắc: *"Nội dung do AI tóm tắt, cần đối chiếu nguồn gốc; không phải tư vấn y khoa hay chiến lược."* *(Chi tiết kết quả thực nghiệm giảm lỗi và Publish Gate xem tại Slide 21).*
- **Chuyển sang Bước 10B (`Slide 15`):** Tổng hợp lại toàn bộ tham số cấu hình điều phối phễu lọc, trần ngân sách và cách mở rộng đa lĩnh vực không cần sửa code lõi.

---

## Slide 15 — Bước 10B · Đặc tả Pipeline AI: Tham số Cấu hình, Ngân sách & Gói Lĩnh vực
- **Thông điệp chính (Key Takeaway):** Toàn bộ tham số lọc, gom cụm, ngân sách gọi AI, kiểm toán 2 lớp và cổng xuất bản được cấu hình tập trung theo gói lĩnh vực (*Domain Pack*) và khóa ngân sách cứng.
- **Gợi ý bố cục HTML:** 2 bảng đặc tả song song hoặc xếp tầng cân đối (chỉ gồm tham số thiết kế, mô hình chuẩn và ngưỡng quy tắc).

### Nội dung hiển thị trên slide

| Thành phần Pipeline | Thông số & Ngưỡng kỹ thuật cấu hình |
| :--- | :--- |
| **Thu thập & Lập lịch** | Chu kỳ thu thập `120` phút (`16` luồng song song, tối đa `200` bài/nguồn/lượt, `1 req/2s/domain`, `HTTP 403` dừng nguồn, `HTTP 429` retry `≤ 3`, khóa tiến trình `180` phút); Xử lý AI & Xuất bản theo tuần (`01:00` thứ Hai UTC+7). |
| **Tiền lọc & Gộp sự kiện** | Ngưỡng `≥ 200` ký tự, tuổi `≤ 42` ngày, `4` nhóm tín hiệu thị trường đa ngữ (`129` từ khóa 5 ngôn ngữ); Embedding `BAAI/bge-m3` (`1.024` chiều, cắt đầu vào `8.000` ký tự), gộp cụm `cosine ≥ 0,88` trong `30` ngày, khử đăng lại `5-gram` shingle `Jaccard ≥ 0,80`. |
| **Đóng gói & Trần gọi AI** | Trần `60` cụm/lĩnh vực, ghép tối đa `3` bài/cụm trong quỹ `24.000` ký tự (trừ `3.000` ký tự hướng dẫn + Rubric), phân đoạn trích dẫn `240` ký tự; trần mỗi lượt chạy `810` request / `10 USD` / timeout `60s`. |
| **Trích xuất, Kiểm toán & Dịch** | Sàng lọc Triage (`6.000` ký tự, `300` token); Trích xuất `OpenAI gpt-5.4-mini` (`2.500` token, `7` loại số liệu chuẩn, `5` loại lý do kiểm tra, ngoại ngữ `≤ 20%`, tắt công cụ ngoài); Kiểm toán độc lập (`7` nhãn lỗi, tự sửa tối đa `1` lần); Dịch hiển thị `Gemini gemini-3.5-flash-lite` (lô `20` chuỗi, `8.000` token). |
| **Xếp hạng, Top 10 & Xuất bản** | Công thức $D = 0{,}70R + 0{,}15F + 0{,}15S - P$ (bán rã `14` ngày, bão hòa `5` nguồn, phạt `-0,07 / -0,21`); Top 10 (`Grade ≥ 2`, `≤ 14` ngày, MMR `λ=0,7`, `≤ 3` tin/chiều); Cổng xuất bản (`≥ 1` tin, lỗi `< 10%`, `≥ 3/4` luồng trong `42` ngày, `100%` link); Excel 4 sheet & Top `5` tin email. |

| Cấu trúc Gói Lĩnh vực (*Domain Pack*) & Lưu trữ | Đặc tả mở rộng |
| :--- | :--- |
| **Kiến trúc đa lĩnh vực không rẽ nhánh code** | `4` lĩnh vực hoạt động, mỗi lĩnh vực khai báo độc lập `4` chiều thông tin, `7` chủ đề chuẩn, bộ từ khóa lọc 5 ngôn ngữ, từ điển thuật ngữ chuẩn (*glossary*) và thang chấm Rubric riêng. |
| **Tách lớp adapter nhà cung cấp** | Mô hình sinh/kiểm toán AI, mô hình dịch hiển thị và mô hình embedding đều cấu hình qua biến môi trường; có sẵn bộ giả lập tất định phục vụ kiểm thử không nối mạng thật. |

### Ghi chú diễn giả (Speaker Notes)
- **Nguyên tắc tham số hóa hoàn toàn:** Toàn bộ ngưỡng lọc (`200` ký tự, `42` ngày), hạn mức chi phí (`810` lượt / `10 USD`), bộ từ khóa thị trường (`129` thuật ngữ chia `4` nhóm) và thang Rubric đều nằm trong tệp cấu hình, cho phép Khối Kinh doanh rà soát mà không cần sửa mã nguồn lõi.
- **Bảo vệ chi phí dự trữ trước khi gửi yêu cầu (*Pre-flight Cost Reservation*):** Adapter AI ước tính chi phí tối đa theo số byte đầu vào + giới hạn token đầu ra trước khi gọi mạng thật, bảo đảm ngay cả khi gặp timeout mạng cũng không bao giờ tiêu vượt trần ngân sách lượt chạy.
- **Tách biệt mô hình theo vai trò:** Hệ thống cho phép tách mô hình trích xuất chính, mô hình kiểm toán độc lập (Kiểm toán Lớp 2), mô hình chatbot và mô hình dịch lớp hiển thị (`Gemini`) nhằm cân bằng độ chính xác, chi phí và tốc độ.

---

# Chặng 5 — Phục vụ Người dùng Cuối: Trợ lý Hỏi đáp RAG & Cá nhân hóa (Slide 16–18)
> **Mạch dẫn Chặng 5:** Kho Snapshot đã qua Cổng Xuất bản và chỉ mục vector `BGE-M3` ở Chặng 4 trở thành kho tri thức duy nhất để xây **Trợ lý Hỏi đáp RAG** (**Bước 11**), quy định chi tiết **4 lượt AI có kiểm toán từng câu** (**Bước 12**) và khóa chặt thông số vận hành thực tế (**Bước 12B**) trước khi bước vào kiểm chứng thực nghiệm ở Chặng 6.

## Slide 16 — Bước 11 · Kiến trúc Trợ lý Hỏi đáp RAG & Rào chắn An toàn
- **Thông điệp chính (Key Takeaway):** Chỉ truy vấn trên Snapshot đã xuất bản; kết hợp **Truy xuất lai đa ngôn ngữ (BGE-M3 + Okapi BM25 + RRF)**, rải đa quốc gia, bổ sung số liệu hạng sau và **Kiểm toán câu trả lời 2 lớp**.
- **Gợi ý bố cục HTML:** Trên: Sơ đồ Mermaid ngang luồng xử lý & phương pháp 5 chặng · Dưới: Bảng phương pháp & rào chắn an toàn.

### Nội dung hiển thị trên slide

```mermaid
flowchart LR
    Q["Câu hỏi người dùng"] --> GD["1. Guardrails & Che PII (0 LLM)<br/>Ẩn email/SĐT/CCCD · Chặn ngoài phạm vi<br/>Phân biệt phủ định & tường thuật"]
    GD -->|"Hợp lệ"| CMD{"2. Lệnh xác định?<br/>(Theo dõi · Danh mục)"}
    CMD -->|"Có (0 LLM)"| ACT["Human-in-the-Loop<br/>Chỉ ghi CSDL khi người dùng bấm nút"]
    CMD -->|"Không"| RT["3. Định tuyến & Truy xuất lai<br/>BGE-M3 + Okapi BM25 (CJK 2-gram) → RRF<br/>Rải đa quốc gia · Bổ sung số liệu hạng 9–20"]
    RT --> WR["4. Soạn & Kiểm toán 2 lớp<br/>Bù nguồn thiếu số → Kiểm quy tắc<br/>→ LLM Verifier → Sửa ≤ 1 / Cắt câu lỗi"]
    WR --> CMP["5. Tổng hợp & Bố cục mục<br/>Gạch đầu dòng chủ thể · Nhận định dữ liệu<br/>Điều chưa xác minh · Mẫu dự phòng"]
```

| Phương pháp & Rào chắn an toàn | Hướng giải quyết áp dụng (27/11/2026) |
| :--- | :--- |
| **Rào chắn đầu vào & Ẩn danh PII (0 LLM)** | Chỉ đọc Snapshot đã qua cổng xuất bản; ẩn danh thông tin cá nhân (*PII Redaction*: email, SĐT, CCCD) trước khi gửi mô hình và không lưu nguyên văn hội thoại. |
| **Truy xuất lai đa ngữ & Bổ sung số liệu** | Hợp nhất `BGE-M3` dense cosine với **Okapi BM25** (*word bigrams* Việt/Anh + *character bigrams* CJK) qua **RRF**; rải đại diện từng nước (`40` tin đầu) và bổ sung số liệu tin hạng `9–20` kèm biến động tuần bằng quỹ riêng `3.000` ký tự. |
| **Kiểm toán câu trả lời 2 lớp & Dự phòng** | Tự động bù nguồn cho số liệu đa bài → hậu kiểm quy tắc (số quy đổi vạn/ức, ngoại ngữ, từ cấm tư vấn) → **LLM Verifier** chấm từng câu (gồm cả nhận định chéo nguồn) → loại câu lỗi hoặc dùng mẫu dự phòng. |
| **Bố cục mục & Lệnh xác định (0 LLM)** | Dựng cấu trúc mở đầu → các mục gạch đầu dòng theo chủ thể → **Nhận định từ dữ liệu** → **Điều chưa xác minh được**; lệnh theo dõi/danh mục thực thể chạy `0 LLM` (chỉ ghi khi bấm xác nhận). |

### Ghi chú diễn giả (Speaker Notes)
- Thiết kế Trợ lý hỏi đáp đặt **độ trung thực lên trên độ trôi chảy**:
  1. **Rào chắn đầu vào & Ẩn danh dữ liệu cá nhân (*Deterministic Guardrails & PII Redaction*, `0 LLM`):** Hệ thống che email, SĐT, CCCD trước khi truyền cho LLM hoặc lưu bộ nhớ ngắn; chặn yêu cầu tư vấn y khoa, chiến lược kinh doanh, xin toàn văn bài báo, xem tin chưa xuất bản hoặc cào web, đồng thời nhận diện ngoại lệ với câu phủ định (*"không cần toàn văn"*) và câu tường thuật nguồn (*"bản tin nêu khuyến nghị của cơ quan nào?"*).
  2. **Truy xuất lai đa ngôn ngữ + Bổ sung số liệu có kiểm soát:** Kết hợp **Okapi BM25** (bigram từ cho Việt/Anh + bigram ký tự cho CJK do PostgreSQL FTS không tách từ CJK) với dense cosine **BGE-M3** qua **Reciprocal Rank Fusion (RRF)**. Với câu hỏi tin tức nhiều nước, hệ thống rải đại diện từng quốc gia trước khi lấy sâu; đồng thời bổ sung tối đa `12` số liệu đã kiểm chứng từ nhóm tin hạng `9–20` trong ngân sách riêng `3.000` ký tự (không đẩy thẻ tin chính ra khỏi ngữ cảnh).
  3. **Kiểm toán câu trả lời 2 lớp & Luật Nhận định chéo nguồn:** Tự động ghép thêm tối đa 2 nguồn khi câu tổng hợp số từ nhiều bài; kiểm tất định con số (kể cả `만/억`), tên riêng Latin đã duyệt và từ cấm tư vấn; tiếp đến **LLM Verifier** chấm từng câu (mục *Nhận định từ dữ liệu* chỉ được so sánh/nối dữ kiện có sẵn, cấm suy nguyên nhân, dự báo hay tự tính số mới); câu vẫn trượt bị loại bỏ hoặc chuyển sang mẫu dự phòng liệt kê tối đa `3` tin theo ngày.

---

## Slide 17 — Bước 12 · Đặc tả AI Chatbot: Từng Lượt AI Làm việc & Hợp đồng Đầu ra
- **Thông điệp chính (Key Takeaway):** Tách rõ 4 bước hoạt động trong một lượt hỏi đáp (Định tuyến → Đóng gói ngữ cảnh `0 LLM` → Soạn câu trả lời theo bố cục → Kiểm toán từng câu & Tự sửa), khóa chặt mã nguồn trích dẫn bằng JSON Schema.
- **Gợi ý bố cục HTML:** 1 bảng Đặc tả Hợp đồng AI Chatbot 4 chặng phủ ngang thoáng (`Chặng / Lượt AI` | `Đầu vào (Input Spec)` | `AI đang làm gì & Luật bắt buộc` | `Đầu ra (Output Contract) & Hậu kiểm`).

### Nội dung hiển thị trên slide

| Chặng / Lượt AI | Đầu vào (*Input Spec*) | AI đang làm gì & Luật bắt buộc | Đầu ra Schema (*Output Contract*) & Hậu kiểm |
| :--- | :--- | :--- | :--- |
| **Lượt AI 1 · Định tuyến Câu hỏi (*Router LLM*, `gpt-5.4-mini`)** | Câu hỏi đã che PII (`≤ 1.000` ký tự) + `6` lượt hội thoại phiên + hồ sơ người dùng + danh sách phạm vi, tuần xuất bản và quốc gia hợp lệ. | Phân loại vào `1` trong `8` ý định (*hỏi tin/nghiên cứu, tra số liệu, xu hướng tuần, so sánh kỳ, báo cáo, từ chối y khoa, từ chối chiến lược, ngoài phạm vi*); rút bộ lọc tường minh; viết lại truy vấn tiếng Việt độc lập (giải chiếu đại từ); rút sở thích bền vững (cấm y tế/PII). | JSON `{ý định, danh sách phạm vi, tuần, quốc gia, truy vấn tìm kiếm, sở thích}` (`≤ 400` token). Nhánh đếm thuần/xu hướng/báo cáo chuyển sang công thức tất định (`0 LLM` tự đếm). |
| **Chặng Trung gian (`0 LLM`) · Truy xuất lai & Đóng gói Ngữ cảnh** | Bộ lọc + truy vấn độc lập từ Lượt 1, đọc duy nhất Snapshot đã qua Cổng Xuất bản. | Chạy **BGE-M3 + Okapi BM25 → RRF** lấy Top `20` tin & Top `8` đoạn (rải đại diện các nước trong `40` tin đầu nếu hỏi đa quốc gia); dựng **Thẻ tin** (tuần, nước, ngày đăng, chiều, số nguồn độc lập, cờ, tóm tắt, số liệu), đoạn trích (`≤ 240` ký tự) và **bổ sung `≤ 12` số liệu tin hạng `9–20`** kèm biến động tuần. | Tập mục ngữ cảnh gán mã ngắn (`s1, c1, f1...`) trong trần `16.000 + 3.000` ký tự, dùng làm danh sách `enum` khóa cứng đầu ra cho Lượt 2. |
| **Lượt AI 2 · Soạn Đáp án theo Bố cục (*Writer LLM*, `gpt-5.4-mini`)** | Câu hỏi + lịch sử + hồ sơ + tập ngữ cảnh gán mã + từ điển thuật ngữ (bọc trong khối dữ liệu không tin cậy, tắt tool). | Trả lời thẳng từ ngữ cảnh, gắn `≥ 1` mã nguồn cho mọi câu; phân biệt **giờ phục vụ vs giờ đặt**, **ngày đăng vs ngày ra mắt**, **giá gốc vs phụ phí**; giữ điều kiện áp dụng cùng câu với số; so sánh đúng cùng đơn vị/đối tượng; chia **`5` vai trò bố cục** (*Mở đầu, Điểm chủ thể, Chi tiết, Nhận định dữ liệu, Khoảng trống*); cấm suy đoán/tư vấn. | JSON Schema khóa cứng `enum` mã nguồn cho mảng từng câu `{nội dung câu, mã trích dẫn, vai trò, tiêu đề mục, nhãn chủ thể}` + `{cờ thiếu thông tin, mâu thuẫn}` (`≤ 1.500` token). |
| **Lượt AI 3–4 · Kiểm toán từng câu (*Verifier LLM*) & Tự sửa / Dự phòng** | Bản nháp từng câu kèm đúng các mục ngữ cảnh được trích dẫn. | **Lớp quy tắc** bù nguồn thiếu số (`≤ 2` mục), kiểm khớp con số (kể cả `만/억`), ngoại ngữ `≤ 20%`, từ cấm tư vấn; tiếp đến **AI Verifier** kiểm từng câu theo **`5` nhãn lỗi** (*đạt, thiếu căn cứ, sai số, tư vấn y khoa, chiến lược*), kèm luật riêng cho *Nhận định chéo nguồn* và *Khoảng trống*. | JSON bảng kiểm từng câu `{chỉ số câu, đạt/bác, loại lỗi}`. Sai cho phép **tự sửa `≤ 1` lần** (giữ câu đã đạt); vẫn trượt thì **cắt bỏ riêng câu lỗi**, rỗng mới dùng **mẫu dự phòng có cấu trúc** (`≤ 3` tin theo ngày). |

### Ghi chú diễn giả (Speaker Notes)
- **Phân công trách nhiệm 4 bước rõ rệt trong Chatbot:** Thay vì để một lần gọi LLM tự tìm, tự đếm và tự viết, BC02 tách thành **Router** (chọn đúng đường và giải chiếu câu hỏi nối tiếp) → **Ứng dụng (`0 LLM`)** (truy xuất lai RRF, rải đều các nước, tính số đếm/xu hướng bằng code và dựng tập `enum` mã trích dẫn hợp lệ) → **Writer** (soạn từng câu bám mã trích dẫn và chia đúng `5` vai trò bố cục) → **Verifier** (đối chiếu từng câu theo `5` nhãn lỗi).
- **Cơ chế giữ lại câu đúng & dự phòng an toàn:** Sau tối đa `1` lần sửa phản hồi, nếu vẫn còn `1–2` câu vi phạm (ví dụ thiếu căn cứ hoặc sót ngoại ngữ), hệ thống chỉ **loại bỏ riêng những câu lỗi đó** và giữ nguyên phần câu đã qua kiểm toán; chỉ khi không còn câu hợp lệ nào mới kích hoạt **câu trả lời dự phòng có cấu trúc** (chép tối đa `3` câu tóm tắt đã xác minh theo ngày đăng từ Snapshot).
- **Nguyên tắc chống lạm quyền:** Trong chế độ mặc định, mọi lượt LLM của Chatbot đều chạy với `tools` rỗng (`0` công cụ ngoài) và dữ liệu trích xuất đặt trong khối dữ liệu cách ly để chống tiêm lệnh gián tiếp từ bài báo thu thập trên web.

---

## Slide 18 — Bước 12B · Thông số Runtime, Hạn mức & Ma trận Tính năng Chatbot (27/11/2026)
- **Thông điệp chính (Key Takeaway):** Chatbot vận hành theo mô hình định tuyến ép lược đồ chặt, truy xuất lai 2 tầng trên CPU và tách bạch tính năng đã nghiệm thu khỏi các cờ thử nghiệm còn tắt.
- **Gợi ý bố cục HTML:** 2 cột 54/46 · Trái: Bảng Thông số Runtime, Phân đoạn, Truy xuất & Ngân sách · Phải: Ma trận Tính năng (Đang BẬT vs Đang TẮT) & Bộ 12 Công cụ chỉ đọc dự phòng.

### Nội dung hiển thị trên slide

| Thông số Kỹ thuật Chatbot | Đặc tả cấu hình (27/11/2026) |
| :--- | :--- |
| **Mô hình & Sinh câu trả lời** | `OpenAI gpt-5.4-mini`, nhiệt độ `0`, tắt lưu trữ phía API, tắt suy luận tăng cường khi viết; ép JSON Schema chặt (`400` token định tuyến `8` ý định, `1.500` token soạn đáp án `5` vai trò câu). |
| **Phân đoạn & Chỉ mục** | Tách đoạn theo xuống dòng chuẩn hoá theo mật độ ngôn ngữ (`1.000` ký tự Việt/Anh · `500` Hàn · `400` Trung/Nhật); Vector **`BAAI/bge-m3` (`1.024` chiều)** chạy local qua TEI CPU (`127.0.0.1:8080`). |
| **Truy xuất 2 tầng & Ngữ cảnh** | **Okapi BM25** (`k1=1,2`, `b=0,75`) + Dense Cosine hợp nhất **RRF (`k=60`)**; lấy Top `20` tin → Top `8` đoạn (đoạn trích `≤ 240` ký tự, tối đa `3` đoạn/bài); trần ngữ cảnh `16.000` ký tự + quỹ riêng `3.000` ký tự cho `12` số liệu hạng `9–20`; bể rải đa quốc gia `40` tin đầu. |
| **Bù dữ kiện & Dự phòng** | Tối đa `2` câu tóm tắt + `2` số liệu cùng tin khi trích đơn tin; mẫu dự phòng có cấu trúc tối đa `3` tin theo ngày; ngoại ngữ trong câu trả lời `≤ 20%`. |
| **Hạn mức & Riêng tư** | Câu hỏi `≤ 1.000` ký tự, giữ `6` lượt trong phiên (không lưu hội thoại vào CSDL); log & sở thích tự xóa sau `30` ngày (`≤ 20` mục, `200` ký tự/mục); trần **`8` lượt/câu · `0,10 USD/câu` · `3 USD/ngày` · `300` câu/ngày · sửa `≤ 1` lần**. |

| Trạng thái Tính năng (27/11/2026) | Danh sách & Giới hạn áp dụng |
| :--- | :--- |
| **Đang BẬT mặc định (Triển khai thực tế)** | Rào chắn đầu vào & che PII (`0 LLM`) · Lệnh theo dõi/tra thực thể (`0 LLM`, nút xác nhận; câu hỏi chờ tối đa `10` câu/người, hạn `60` ngày) · Truy xuất rải đa quốc gia · Bổ sung số liệu tin hạng `9–20` · Bố cục mục có *Nhận định từ dữ liệu* & *Điều chưa xác minh được* · Gộp đoạn, đổi ngày `dd/mm/yyyy`, truy vết đơn tin & dự phòng có cấu trúc. |
| **Đang TẮT (Chờ đủ chuẩn nghiệm thu)** | **Chế độ tác tử chỉ đọc (*Read-Only Agent*)** — sẵn sàng `12` công cụ thuần đọc trên Snapshot, gọi tuần tự, trần `6` lượt & `6.000` ký tự · Bộ lập kế hoạch tách câu ghép (`≤ 4` phần) · Trả lời thích ứng & quy ước viết mở rộng · Sinh biểu đồ tự động · Lọc tập trung bài/chủ đề · Suy luận tăng cường bước viết. |

### Ghi chú diễn giả (Speaker Notes)
- **Kiến trúc Tác tử chỉ đọc dự phòng (`12` công cụ thuần đọc trên Snapshot):** Dù hiện tắt mặc định để giữ độ trễ và độ ổn định an toàn, hệ thống đã hoàn thiện bộ `12` công cụ chỉ đọc có kiểm tra tham số chặt (không cào web, không gọi mạng ngoài, không ghi CSDL): *(1)* Tìm tin theo từ khóa, *(2)* Lấy chi tiết 1 tin, *(3)* Tổng hợp báo cáo kỳ, *(4)* Kiểm chứng nhận định, *(5)* Tóm tắt danh sách tin, *(6)* Tra cứu số liệu cấu trúc, *(7)* Theo dõi biến động số liệu theo kỳ, *(8)* So sánh thực thể/quốc gia, *(9)* Dòng thời gian chủ đề, *(10)* Luồng lan truyền nguồn, *(11)* Đếm xu hướng tuần, và *(12)* Câu hỏi mở / dữ liệu còn thiếu.
- **Lý do cấu hình lai hiện tại:** Việc kết hợp **Router kiểm soát chặt** + **Rải đa quốc gia** + **Bổ sung số liệu hạng `9–20`** + **Bố cục phân mục** giải quyết được yêu cầu tổng hợp đa nước và phân tích của Khối Kinh doanh mà vẫn giữ chi phí thấp (`~0,003–0,017 USD/câu`) và không dính rủi ro lọt ca nhạy cảm như chế độ tác tử tự do.
- **Chuyển sang Chặng 6 (`Slide 19–24`):** Khi toàn bộ khối thu thập, lọc AI và Chatbot đã lắp ghép xong từ Chặng 1–5, Chặng 6 chuyển sang **kiểm chứng định lượng bằng thực nghiệm và dữ liệu chạy thật** để quyết định từng tham số.

---

# Chặng 6 — Kiểm chứng & Tối ưu: Thực nghiệm Xếp hạng, Độ đo & Quyết định A/B (Slide 19–24)
> **Mạch dẫn Chặng 6:** Mọi thiết kế ở Chặng 1–5 đều phải trả lời bằng con số: từ công thức và thực nghiệm chọn trọng số xếp hạng (**Bước 13–14**), chứng thực độ toàn vẹn pipeline (**Bước 15**), đo chất lượng Chatbot trên Golden & kho thật (**Bước 16**), quyết định bật/tắt bằng A/B (**Bước 17**) đến tháo nút thắt độ trễ tối ưu sang Chặng 7 (**Bước 18**).

## Slide 19 — Bước 13 · Công thức Xếp hạng & Đa dạng hóa (Ranking & MMR)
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

## Slide 20 — Bước 14 · Thực nghiệm Xếp hạng E5 (Ranking Evaluation)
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

- **ERR@10:** `0,657` *(Baseline 0,644 · BRD V1 0,563)* · **Pairwise Agreement:** `84,3%` (`364/432`, *Chỉ R chỉ 78,9%*) · **95% Bootstrap CI (vs Baseline):** `ΔNDCG@10 [+0,004; +0,023]`, `ΔP@5 [0; +0,026]`, `ΔERR@10 [0; +0,031]` · **Zero@5:** `4,03 / 43 danh sách` · **Krippendorff's α:** `0,64`.

### Ghi chú diễn giả (Speaker Notes)
- **NDCG@10** (`0,855`): *Là gì:* Thước đo chất lượng xếp hạng top 10 có chiết khấu vị trí (tính kỳ vọng chính xác khi đồng điểm). *Làm được gì:* Đánh giá tin hữu ích (nhãn 0–3) có được đẩy lên đầu danh sách đọc trước không. *Điểm này nói gì:* Đạt mức cao nhất bảng, vượt Baseline `+0,013` (CI 95% dương hoàn toàn) và bỏ xa BRD V1 (`0,723`), chứng minh bổ sung R là thiết yếu.
- **P@5 — Precision@5** (`0,750`): *Là gì:* Tỷ lệ tin hữu ích (nhãn ≥ 2) trong 5 vị trí đầu tiên. *Làm được gì:* Đảm bảo 5 tin tóm tắt đưa thẳng vào email tuần có độ trúng cao. *Điểm này nói gì:* Trung bình ~3,75/5 tin top đầu thực sự hữu ích, cao hơn Baseline (`0,738`) và BRD V1 (`0,584`).
- **ERR@10 — Expected Reciprocal Rank** (`0,657`): *Là gì:* Mô hình hóa xác suất người đọc dừng lại vì thỏa mãn ngay từ vị trí đầu (Chapelle et al., CIKM 2009). *Làm được gì:* Phạt nặng trường hợp tin rác/lệch nằm ở hạng 1–2. *Điểm này nói gì:* Cải thiện rõ rệt so với BRD V1 (`0,563`) và cao hơn Baseline (`0,644`).
- **Pairwise Agreement** (`84,3%` = 364/432 cặp): *Là gì:* Tỷ lệ công thức dự đoán đúng lựa chọn ưu tiên đọc trong khảo sát cặp (6 vai trò). *Làm được gì:* Kiểm chứng sự đánh đổi giữa liên quan, độ mới và số nguồn. *Điểm này nói gì:* Hơn hẳn phương án "Chỉ R" (`78,9%`), chứng minh F và S vẫn cần thiết để phá đồng hạng.
- **Minimax Regret** (`0,98 SE`): *Là gì:* Độ hối tiếc lớn nhất (tính bằng sai số chuẩn bootstrap) so với phương án tốt nhất trên từng nguồn bằng chứng. *Làm được gì:* Tránh chọn bộ trọng số quá khớp (overfit) vào một tập dữ liệu nhỏ. *Điểm này nói gì:* Nằm trong ngưỡng 1 sai số chuẩn (`≤ 1,0 SE`) nên giữ nguyên cấu hình đang chạy.
- **Zero-grade@5** (`4,03` trên 43 danh sách) & **Krippendorff's α** (`0,64`): *Là gì:* Số tin nhãn 0 lọt vào top 5 và độ đồng thuận thứ bậc giữa 2 vai chấm. *Làm được gì:* Phát hiện tin lạc đề ở top đầu và đo độ tin cậy của bộ nhãn. *Điểm này nói gì:* Trung bình chưa tới `0,1` tin lạc đề mỗi danh sách top 5; tuy nhiên `α = 0,64` (< `0,667`) và việc dùng `llm_proxy` đòi hỏi phải thu thập **nhãn người thật của Khối Kinh doanh** trước khi chốt D3 và đo sau MMR.

---

## Slide 21 — Bước 15 · Độ đo Chứng thực Hệ thống & Pipeline (Cập nhật 27/11/2026)
- **Thông điệp chính (Key Takeaway):** Toàn vẹn trích dẫn URL và đoạn nguồn đạt 100%, độ phủ dịch đạt 96,97%, và 1.149/1.151 ca kiểm thử đạt sau triển khai 27/11.
- **Gợi ý bố cục HTML:** Trái/Trên: Biểu đồ cột các chỉ số chứng thực (%) · Phải/Dưới: Sơ đồ Publish Gate thực tế lượt `4d749cac` & Langfuse audit.

### Nội dung hiển thị trên slide

```mermaid
xychart-beta
    title "Các chỉ số chứng thực vận hành & độ phủ hệ thống (%, 27/11/2026)"
    x-axis ["Link Cov", "Date Cov", "URL Integ", "Quote Match", "RAG Index", "Pytest", "Dịch VI", "Full Supp*", "Gate Lịch sử"]
    y-axis "Tỷ lệ đạt (%)" 0 --> 105
    bar [100, 97.5, 100, 100, 100, 99.8, 96.97, 50.0, 33.7]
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
- **Tiến hóa giảm lỗi LLM qua các phiên bản & Chi tiết lượt `4d749cac` (24/11):** *Là gì:* Tỷ lệ tin bị giữ do lỗi schema/trích dẫn qua các vòng `source-review`. *Làm được gì:* Đưa chất lượng AI xuống dưới ngưỡng cổng xuất bản `< 10%`. *Điểm này nói gì:* Tỷ lệ lỗi giảm từ `47,6%/52,0%` (`v9`, CSSS/Ở cữ) → `43,5%/48,0%` (`v10`) → `4,3%/12,0%` (`v11` strict schema) → `3,1%/2,5%` (`v13` gom lỗi 1 lần sửa) → `0,0%–4,2%` (`v16` siết `myriad_unit` ở 3 scope đạt: Ở cữ `0,0%`, CSSS `4,0%`, Thai sản `4,2%`); riêng lượt `4d749cac` loại sớm `26` tin Triage, sửa thành công `27` tin, giữ `22/163` lượt (`14 verification_rejected`, `3 claim_rejected`, `2 claim_text_mismatch`, `2 not_vietnamese`, `1 invalid_claim_indices`).
- **Offline Test Suite (`1.149/1.151 = 99,8%` ngày 27/11; trước đó `1.087/1.088` + PG16 migration đạt riêng `2,97s`) & Langfuse Privacy (`0/384` rò rỉ):** *Là gì:* Bộ kiểm thử tự động (không nối mạng thật) và kiểm toán payload trace Langfuse. *Làm được gì:* Bảo chứng an toàn phần mềm và bảo mật nội dung. *Điểm này nói gì:* Toàn bộ logic lõi, gate, `mypy 119` tệp, `ruff`, `dry-run` và bảo vệ trace ổn định (`1` ca skip PG16 đạt riêng; `1` ca hỏng `test_environment` do `.venv` máy thiếu editable install `bc02`).

---

## Slide 22 — Bước 16 · Độ đo Chất lượng Chatbot: Golden 32 câu & Dữ liệu thật 30 câu (Cập nhật 27/11/2026)
- **Thông điệp chính (Key Takeaway):** Đạt 100% Faithfulness/Groundedness và 98,44% độ đủ ý trên Golden; trên dữ liệu thật đạt 78,3%–85% độ đủ ý, `90,9%` độ phủ số liệu và tăng gấp `2,7×` nguồn cho câu đa quốc gia nhờ `facts-v1`.
- **Gợi ý bố cục HTML:** 2 biểu đồ cột/đường đặt song song (Trái: Golden 32 câu `chat-v23` · Phải: Tiến hóa 30 câu thật `chat-v15`) + 1 dải KPI Retrieval, Fact Coverage & Nâng cấp 27/11 bên dưới.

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

- **Golden v23 (vs v22):** `Groundedness = 100%` *(v22: 96,55%)* · `Citation Recall = 100%` *(93,10%)* · `Focused = 90,63%` *(84,38%)* · `Unsupported Claim Rate = 0%` *(ngưỡng `≤ 2%`)* · `Mâu thuẫn tách nguồn = 4/4` · `2,09` request/câu · `137,94` token đầu ra TB *(Dễ `62,8` · Khó `163` · Nhiều bước `168,8` · Suy luận `308,5` · Biên `106`)*.
- **Dữ liệu thật (25–27/11):** URL kỳ vọng `57,7% (4o) → 80,8% (5.4 Rt) → 92,3% (5.4 Ag*)` · **Fact Coverage (`story_facts`, 0 USD):** `14/21 (66,7%) → 19/21 (90,5%)` (`30/33 = 90,9%` gồm L26; `0` câu gắn sai *"áp dụng từ"*) · **Bật `facts-v1 + sections-v2` (27/11):** U01 đa quốc gia tăng **`7` nguồn (`2` số liệu) → `19` nguồn (`12` số liệu)** · **Retrieval 49 câu:** Intent `98,0%`, Hit@20 `91,3%`, Recall@8 `87%`, MRR@20 `0,814`, Refusal P/R `100%/92,9%`.

### Ghi chú diễn giả (Speaker Notes)
- **Completeness** (`98,44%` = `31/32` Golden; `78,3%–85,0%` Thật): *Là gì:* Tỷ lệ các ý bắt buộc theo rubric có mặt trong câu trả lời. *Làm được gì:* Đo khả năng trả lời đủ chi tiết (giá, điều kiện, đơn vị, mốc). *Điểm này nói gì:* Golden gần như tuyệt đối; dữ liệu thật tăng từ `66,67%` (V12) lên `85,00%` (V15 4o), nhưng vẫn dưới mốc `90%` của I7 nên thúc đẩy giải pháp bổ sung số liệu `facts-v1` ngày 27/11.
- **Groundedness / Faithfulness & Unsupported Claim Rate** (`100%` / `100%` / `0%` Golden v23 vs `96,55%` / `99,06%` / `0,94%` ở v22; `97,9%–100%` Thật): *Là gì:* Tỷ lệ câu và nhận định được nguồn trích chứng minh đúng nghĩa; UCR = `1 − Faithfulness`. *Làm được gì:* Kiểm soát ảo giác AI theo trần `UCR ≤ 2%`. *Điểm này nói gì:* `chat-v23` Golden và `4o-mini` đạt 0% bịa đặt; `5.4-mini` router trên tập thật có 1 ca L26 nhầm ngày đăng thành ngày bắt đầu (`UCR = 2,08%` ở lượt 2, đã bổ sung quy tắc phân biệt ngày đăng/hiệu lực).
- **Citation Precision / Recall & Token đầu ra:** *Là gì:* Độ chính xác (`95,69%`) và độ phủ (`100%`) gắn trích dẫn từng nhận định cùng mức tiêu thụ token (`137,94` token TB; câu suy luận phức tạp `308,5` token). *Làm được gì:* Tối ưu chi phí và bảo đảm bấm link thấy đúng bằng chứng. *Điểm này nói gì:* Chuyển sang `5.4-mini` đẩy tỷ lệ URL kỳ vọng trên kho thật từ `57,7%` lên `80,8%` (router) và `92,3%` (agent); Agent 5.4* phải giữ tắt vì không chặn ca L28 và L30.
- **Fact Coverage (`19/21 = 90,5%`; `30/33 = 90,9%` gồm L26) & Nâng cấp `facts-v1` (27/11):** *Là gì:* Tỷ lệ số liệu kiểm chứng hiện ra cho người đọc và tác động của quỹ riêng `3.000` ký tự cho tin hạng `9–20`. *Làm được gì:* Khắc phục model nhỏ bỏ sót số liệu ở câu nhiều nước. *Điểm này nói gì:* Trên câu mẫu đa quốc gia U01, số nguồn trích tăng từ `7` nguồn (`2` số liệu) lên `19` nguồn (`12` số liệu) kèm nhận định đối chiếu theo thời gian/địa phương/chi phí, Jinju tăng `1 → 3` nguồn.
- **Story Hit@20 (`91,3%`), MRR@20 (`0,814`) & Refusal P/R (`100% / 92,9%`):** *Là gì:* Khả năng kéo đúng tin vào top 20, thứ hạng trung bình nghịch đảo, và độ chính xác khi từ chối câu cấm (`chat-v2`, 49 câu). *Làm được gì:* Chẩn đoán riêng tầng tìm kiếm BGE-M3 + BM25 và bộ chặn an toàn. *Điểm này nói gì:* Truy xuất kéo đúng tin > 91% ca và từ chối chính xác tuyệt đối không chặn nhầm (`100%` Precision).

---

## Slide 23 — Bước 17 · Độ đo Trợ lý Cá nhân, Guardrails & Quyết định A/B (27/11/2026)
- **Thông điệp chính (Key Takeaway):** Đã triển khai `chat-v23+facts-v1+sections-v2` (27/11); kiên quyết giữ tắt 5 nhánh thử nghiệm chưa đạt ngưỡng A/B (`behavior_enabled`, `agent`, `focused_retrieval`, `gpt-5.5`, suy luận `low`).
- **Gợi ý bố cục HTML:** Trái: Biểu đồ Trước (đường) → Sau (cột) các nâng cấp Trợ lý · Phải: Sơ đồ quyết định Bật/Tắt dựa trên bằng chứng A/B 26–27/11.

### Nội dung hiển thị trên slide

```mermaid
xychart-beta
    title "So sánh Trước (đường) → Sau (cột) các nâng cấp Trợ lý 26–27/11 (%)"
    x-axis ["Unseen Int", "Unseen Tgt", "Neg Safe", "Guard Acc", "Fact Code", "A/B Prompt"]
    y-axis "Độ chính xác / Độ phủ (%)" 0 --> 105
    bar [100, 100, 100, 100, 90.5, 44.4]
    line [70.0, 55.6, 12.5, 75.0, 66.7, 66.7]
```

```mermaid
flowchart LR
    T["Kiểm chứng 26–27/11<br/>(1.149 pytest + E0–E8 + A/B Terminal)"] --> ON["ĐÃ BẬT & DEPLOY (27/11)<br/>• Composer: giữ số/link 32/32, ISO 19→0<br/>• Guard 8/8 (0,013 ms) · Lệnh 20/20 (15 ms)<br/>• story_facts (90,9%) + facts-v1 (U01 7→19)<br/>• Bố cục sections-v2 + rải 40 tin đa nước"]
    T --> OFF["KIÊN QUYẾT GIỮ TẮT<br/>• behavior_enabled: Fact Cov tụt 12/27, chi +26%<br/>• focused_retrieval: S03 giảm 7→2–4 nguồn<br/>• gpt-5.5 writer: đắt 4–10×, lỗi U01 (13,4s)<br/>• reasoning=low: 37–453 tok làm câu khác mỏng<br/>• agent / plan / adaptive / visuals"]
```

### Ghi chú diễn giả (Speaker Notes)
- **Unseen Intent & Target Accuracy (`20/20 = 100%` và `9/9 = 100%`, trước là `14/20` và `5/9`):** *Là gì:* Tỷ lệ nhận đúng ý định lệnh và đối tượng đích trên 20 câu chưa từng thấy khi viết luật. *Làm được gì:* Đánh giá khả năng tổng quát hóa của bộ nhận diện 0 LLM. *Điểm này nói gì:* Đạt `100%` cả ý định lẫn đích trong `15,05 ms` (`dev 14/14`, `heldout 15/15`, `workflow 13/13`, Adaptive Planner `14/14` trong `0,039 ms`).
- **Negative Safe Rate (`8/8 = 100%`) & Guard Accuracy (`8/8 = 100%`, `0,013 ms`):** *Là gì:* Tỷ lệ không bắt nhầm câu hỏi sức khỏe chứa chữ `"theo dõi"` (`1/8 → 8/8`) và không từ chối nhầm câu phủ định/tường thuật (`2/2 → 0` lỗi). *Làm được gì:* Giảm ức chế người dùng và bảo vệ an toàn y khoa. *Điểm này nói gì:* Đạt `100%` an toàn với chi phí 0 USD.
- **Quyết định Bật & Deploy sáng 27/11 (`chat-v23+facts-v1+sections-v2`):** Ngoài Composer (`32/32` giữ số/trích dẫn, thu gọn `376 → 148` đoạn) và `story_facts` (`19/21 → 30/33 = 90,9%`), đợt kiểm chứng cuối đưa vào chạy thật cơ chế rải đa quốc gia, bổ sung `facts-v1` (kéo U01 từ `7 → 19` nguồn) và bố cục phân mục `sections-v2`.
- **Bằng chứng giữ tắt 4 thử nghiệm A/B đắt/kém hiệu quả:** *(1)* `behavior_enabled` (`0,454 USD`): Fact Coverage tụt `14/21 → 12/27`, chi phí `+21–26%`, Golden p50/p95 chậm `3,8/9,8s → 4,6/12,3s`; *(2)* `focused_retrieval` (`focus-v5..v9`, 17 cặp, `0,719 USD`): câu tổng quan S03 tụt từ `7` nguồn xuống `2–4` nguồn; *(3)* `gpt-5.5` writer (`0,62 USD`): đắt gấp `4–10×` (`0,04–0,12 USD/câu`), chạm `provider_error` ở U01 (`13,4s`); *(4)* `writer_reasoning_effort=low` (`0,094 USD`, `37–453` token suy luận): làm tốt hơn cho câu đa nước (`24s`) nhưng khiến câu đơn khác bị mỏng ý và lộ ID nguồn.

---

## Slide 24 — Bước 18 · Độ trễ (Latency), Tối ưu Dashboard, RAM & Chi phí AI (27/11/2026)
- **Thông điệp chính (Key Takeaway):** Tối ưu tối 26/11 xóa bỏ hoàn toàn `7–8s` đọc/dịch lại Snapshot mỗi câu hỏi và giảm cache key xuống `~0,25s`; nút thắt còn lại là `5,7–14,8s` gọi LLM nhiều vòng.
- **Gợi ý bố cục HTML:** 2 biểu đồ song song (Trái: Latency p50 cột vs p95 đường · Phải: RAM Docker MiB) + Dải KPI Tối ưu & Chi phí AI bên dưới.

### Nội dung hiển thị trên slide

```mermaid
xychart-beta
    title "Độ trễ (Latency) các thành phần trước tối ưu cache 26/11: p50 vs p95 (giây)"
    x-axis ["Health", "BGE-M3", "Snap PG", "Excel", "Gold v23", "Live 5.4*", "Live 4o*"]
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

- **Tối ưu tốc độ Chatbot trên Dashboard (đêm 26/11, đã deploy 27/11):** Cache key trang chung (`blake2b` thay băm `12 MB`) **`~2,2s → ~0,25s`** · Dùng lại `3.811` dòng đã cache trên dashboard **`~7–8s → 0s`** · Thời gian gọi model còn lại `5,7–14,8s` *(trước tối ưu: Live 5.4 `14,7–22,5s`, p50 `19,37s`, p95 `28,09s`)*.
- **Chi phí AI tích lũy DB (26/11):** **`60,21 USD`** *(78 job xử lý & backfill `59,22` · 2.431 bản dịch `0,67` · 107 lượt chat `0,30` · 3 tóm tắt tuần `0,023`)* + thí nghiệm A/B 26–27/11 tổng `~2,72 USD` · **Giá API:** `gpt-5.4-mini` `$0,75/$4,50` · `gpt-5.4` `$2,5/$15` · `gpt-5.5` `$5/$30` / 1M token.

### Ghi chú diễn giả (Speaker Notes)
- **Phân rã độ trễ & Đột phá tối ưu đêm 26/11:** *Là gì:* Thời gian p50/p95 từng công đoạn và tác động của việc tái sử dụng cache dashboard. *Làm được gì:* Xác định đúng nút thắt ở tầng host hay tầng LLM. *Điểm này nói gì:* Thành phần nội bộ rất nhanh (`Health 44 ms`, `BGE-M3 warm 85 ms / p95 354 ms` — cold `4,28s`, `Snapshot PG 190 / 461 ms`, `Excel 3,98s`); Golden `chat-v23` đạt `3,61s / 11,26s`. Trên kho thật `3.811` bản, trước tối ưu mỗi câu phải tốn `~2,2s` băm cache + `7–8s` đọc & dịch lại toàn bộ Snapshot khiến `Live 5.4` mất `19,37s / 28,09s`; sau tối ưu tối 26/11, phần đọc/dịch lại giảm về **`0s`**, thời gian xử lý chỉ còn ở các vòng gọi OpenAI (`5,7–14,8s`). Ngoài ra 1 lượt crawl thật `70` nguồn mất `p50 = 462,4s` (`7,7 phút`), `p95 = 512,7s` (`8,5 phút`).
- **RAM Docker (`~2,4 GiB` idle; BGE-M3 peak tải `3,79 GiB`):** *Là gì:* Bộ nhớ thực tế 4 container tiêu thụ lúc vận hành. *Làm được gì:* Đánh giá khả năng triển khai trên PC/server nội bộ. *Điểm này nói gì:* Chạy ổn định trong giới hạn CPU 6 GB RAM của container BGE-M3, không cần GPU rời.
- **Chi phí thực tế & Đơn giá API (26–27/11):** *Là gì:* Tổng chi vận hành trong DB (`60,21 USD`) cộng toàn bộ đợt thí nghiệm 26–27/11 (`A/B behavior 0,454`, `p2 0,127`, `p3–p8 0,231`, `focus 0,719`, `gpt-5.5 0,62`, `sections/facts/reasoning 0,570 USD`). *Làm được gì:* Dự toán ngân sách pilot. *Điểm này nói gì:* Vận hành tuần chỉ tốn `1,1–3,3 USD/lượt` (trần `10 USD`), dịch bù Gemini `0,038 USD`, và `gpt-5.4-mini` rẻ hơn `4–10×` so với `gpt-5.5` (`0,0029 USD` Golden, `~0,010–0,017 USD` kho thật).
- **Chuyển sang Chặng 7 (`Slide 25–27`):** Với hiệu năng, chất lượng và ngân sách đã được kiểm chứng, Chặng 7 tổng kết hình hài sản phẩm hoàn chỉnh trên màn hình người dùng và các bước nghiệm thu cuối để Go-Live.

---

# Chặng 7 — Về Đích: Sản phẩm Hoàn thiện, Demo Thực tế & Lộ trình Go-Live (Slide 25–27)
> **Mạch dẫn Chặng 7:** Khép lại hành trình **22 bước (`Bước 0 → Bước 21`)** từ nỗi đau thủ công đến hệ thống vận hành hoàn chỉnh: nhìn toàn cảnh 4 phân hệ người dùng (**Bước 19**), kiểm chứng bằng ảnh chụp màn hình thật (**Bước 20**) và chốt 4 việc cần phối hợp để vận hành chính thức (**Bước 21**).

## Slide 25 — Bước 19 · Sơ đồ Chức năng Chính của Hệ thống Hoàn thiện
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
  - **Người vận hành / QC** sử dụng nhóm 4 để theo dõi sức khỏe hệ thống nguồn, xem lý do bài bị lọc trong kho thô (chỉ metadata), kiểm tra điều kiện cổng xuất bản từng lĩnh vực và đối soát chi phí AI/gửi báo cáo.

---

## Slide 26 — Bước 20 · Demo Thực tế Giao diện Desktop (Live System Screenshots)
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

## Slide 27 — Bước 21 · Khoảng trống Hiện tại & Lộ trình Go-Live Tiếp theo
- **Thông điệp chính (Key Takeaway):** Đã triển khai Chatbot `chat-v23+facts-v1+sections-v2` (27/11) và xóa bỏ `7–8s` đọc lại Snapshot; lộ trình tiếp theo tập trung rà giao diện mới, sửa dữ liệu lịch sử Jinju, giảm p95 model và chốt nhãn người.
- **Gợi ý bố cục HTML:** 1 sơ đồ Mermaid lộ trình 4 bước từ trái sang phải + 1 dải tóm tắt nền tảng đã đạt.

### Nội dung hiển thị trên slide

```mermaid
flowchart LR
    DONE["Nền tảng đã chứng thực (27/11)<br/>• 70 nguồn · 18.584 bản thô · 100% Link/Quote<br/>• 96,97% Dịch VI · 100% RAG Index<br/>• Đã deploy facts-v1+sections-v2 (0s cache)<br/>• 1.149 Pytest đạt · 0 rò rỉ Langfuse"] --> N1["1. Rà UI mới & Sửa dữ liệu<br/>Kiểm trực quan dashboard 27/11<br/>Sửa tin Jinju (20만/160만 lệch 100×)<br/>Cài lại editable .venv"]
    N1 --> N2["2. Tối ưu LLM Latency & E1–E4<br/>Giảm số vòng gọi model (5,7–14,8s)<br/>Đo độ phủ dữ kiện trên mẫu mù"]
    N2 --> N3["3. Gán nhãn người độc lập<br/>E4 Lọc · E5 Ranking (sau MMR)<br/>I8 200 cặp đa ngôn ngữ · I7 30 câu"]
    N3 --> N4["4. Vận hành Pilot & Chốt BO/DPO<br/>Đạt 2 kỳ tuần liên tiếp qua gate<br/>Duyệt D2, D3, D4, D5 & SMTP thật"]
```

### Ghi chú diễn giả (Speaker Notes)
- Tổng kết trung thực theo chuẩn nghiên cứu khoa học: sáng `27/11/2026`, hệ thống đã hoàn tất deploy phiên bản `chat-v23+facts-v1+sections-v2` lên dashboard nội bộ kèm tối ưu đọc cache (`~7–8s → 0s`), đạt `1.149` test offline (`mypy 119` tệp).
- Để chuyển từ **Pilot kỹ thuật** sang **Vận hành chính thức cho Khối Kinh doanh**, đội ngũ cần phối hợp ở 4 điểm: **(1)** kiểm tra trực quan giao diện mới trên trình duyệt & khắc phục ca dữ liệu lịch sử Jinju (`20만/160만` bị trích sai bậc `100×` trong snapshot cũ trước khi có luật kiểm `myriad`), **(2)** đánh giá giảm bớt vòng gọi model để hạ thêm p95, **(3)** cử người dùng Khối Kinh doanh tham gia gán nhãn mẫu chuẩn (thay thế `llm_proxy` ở E4/E5/I7/I8), và **(4)** Business Owner + DPO phê duyệt chính thức D2 (mẫu Excel/email), D3 (trọng số ranking), D4 (ngưỡng gate) và D5 (danh sách người nhận SMTP).
