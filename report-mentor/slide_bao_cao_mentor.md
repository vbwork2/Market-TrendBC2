# BC02 Market Trends — Nội dung slide báo cáo mentor

> **Hướng dẫn cho Codex (người dựng slide)**
>
> - Người xem: mentor kỹ thuật. Trọng tâm là **cách thu thập, lọc và xử lý AI**, cùng **kết quả, độ đo và độ tin cậy của số đo**. Không cần giải thích khái niệm cơ bản về LLM hay RAG.
> - **15 slide chính**, khổ 16:9. Phụ lục không chiếu, chỉ mở khi được hỏi.
> - **Slide quy trình (4, 5, 6, phần trái slide 8 và 10):** dựng sơ đồ từ khối `mermaid`, vẽ lại cho đẹp, giữ đúng thành phần và mũi tên. Mỗi bước trên sơ đồ có **số tròn ①②③** khớp với bảng **Chú thích** ngay dưới hoặc cạnh sơ đồ. Bảng chú thích luôn có cột **Số đo** để người xem thấy bước đó cho ra con số nào.
> - **Slide độ đo (3, 7, 8, 9, 10, 11):** dựng theo bố cục **dashboard**: 4–6 ô nhỏ, mỗi ô một biểu đồ hoặc một nhóm KPI, tiêu đề ô ngắn. Mỗi con số đi kèm cỡ mẫu (k/n), khoảng tin cậy nếu có và **chip mức tin cậy** Cao / Trung bình / Thấp (định nghĩa ở chân slide 3).
> - Ngôn ngữ: tiếng Việt. Giữ nguyên tên kỹ thuật tiếng Anh (NDCG@10, publish gate, chunk...).
> - Màu và font: lấy từ `design-system/tokens.css` nếu dựng HTML. Nếu dựng PPTX thì dùng nền sáng, một màu nhấn. Chip mức tin cậy dùng 3 sắc độ của màu nhấn hoặc màu trạng thái trong tokens. Thanh sai số vẽ từ cột khoảng tin cậy.
> - Mỗi slide có **Thông điệp** (tiêu đề hành động), **Nội dung**, **Hình** và **Ghi chú người nói** (đưa vào speaker notes). Ghi nguồn số liệu nhỏ ở chân slide.
> - Đoạn đánh dấu `[CẦN XÁC NHẬN]` là chỗ chưa có số liệu. Giữ nguyên nhãn này, không tự điền số.

**Nguồn số liệu:**

- Truy vấn chỉ đọc PostgreSQL ngày 12/11/2026 (phễu, kết quả lượt `9907e52f`) và **13/11/2026** (tỷ lệ link thành bài theo luồng, nguồn ngày đăng, tỷ lệ gộp tin, ngôn ngữ sau lọc, lịch sử gate). Bộ thu thập vẫn chạy nên số ngày 13/11 lớn hơn số ngày 12/11 một chút (ví dụ 1.428 bài qua lọc so với 1.236). Ghi rõ ngày ở chân từng ô.
- `docs/mvp_status.md`, `docs/ranking_rationale.md` (mục 6.2, 6.3), `docs/chatbot_rag_research.md`, `docs/open_decisions.md`, `config/pipeline.yaml`, `data/evaluation/chat_eval/summary_20261112_234429.json`.
- Số đo ranking và chatbot dùng nhãn LLM hoặc nhãn do trợ lý AI soạn, **chưa có nhãn người**.

**Cách tính khoảng tin cậy:** ranking dùng bootstrap theo danh sách, phân tầng theo scope (theo `docs/ranking_rationale.md`). Tỷ lệ k/n (lỗi LLM theo scope, chatbot) dùng khoảng Wilson 95%. Lỗi LLM theo scope suy ra từ bảng gate: tin bị giữ / (tin đạt + tin bị giữ).

---

## Cấu trúc 15 slide

| Phần | Slide | Thời lượng gợi ý |
| --- | --- | --- |
| Mở đầu | 1 Tiêu đề · 2 Bài toán và giải pháp · 3 **Bảng điểm kết quả** | 3 phút |
| Cách làm | 4 **Thu thập dữ liệu** · 5 **Lọc và gộp dữ liệu** · 6 **AI xử lý một tin** | 8 phút |
| Kết quả | 7 Chất lượng AI · 8 Ranking · 9 Publish gate · 10 Chatbot | 9 phút |
| Độ tin cậy | 11 Độ tin cậy của số đo · 12 Lớp bảo vệ và điểm yếu | 4 phút |
| Kết | 13 Chi phí · 14 Demo trực tiếp (slide chuyển tiếp) · 15 Lộ trình và xin ý kiến | 5 phút, chưa tính thời gian demo |

---

## Slide 1 — Tiêu đề

- **Tiêu đề:** BC02 Market Trends: AI tổng hợp xu hướng thị trường mẹ và bé hằng tuần
- **Phụ đề:** Cách làm, kết quả và độ tin cậy sau MVP · Ở cữ · Chăm sóc sau sinh · Thai sản · Hỗ trợ sinh sản
- Tên người trình bày, ngày trình bày, mentor.
- **Hình:** ảnh chụp trang "Tổng quan kỳ" của dashboard làm nền mờ.

## Slide 2 — Bài toán và giải pháp

**Thông điệp:** Biến hàng nghìn bài đa ngôn ngữ thành khoảng 10 tin đã kiểm chứng cho mỗi scope mỗi tuần, bằng tiếng Việt và có link nguồn.

**Hình — sơ đồ tổng thể, đánh số theo slide:**

```mermaid
flowchart LR
  A["① Thu thập<br/>2 giờ/lần, 70 nguồn<br/>(slide 4)"] --> B["② Lọc và gộp<br/>luật + embedding<br/>(slide 5)"]
  B --> C["③ AI xử lý<br/>tóm tắt + kiểm chứng<br/>(slide 6–7)"]
  C --> D["④ Xếp hạng<br/>top 10/scope<br/>(slide 8)"]
  D --> E{"⑤ Publish gate<br/>(slide 9)"}
  E -->|đạt| F["⑥ Dashboard · Excel/email tuần<br/>Chatbot (slide 10)"]
  E -->|không đạt| G[Giữ kỳ cũ]
```

**Chú thích:**

| # | Vấn đề cần giải | Cách giải |
| --- | --- | --- |
| ① | Tin rải rác, không có lịch cập nhật | Thu thập liên tục từ 4 luồng nguồn công khai |
| ② | Nhiều nhiễu: tin sức khỏe chung, tin trùng, bài đăng lại | Lọc theo tín hiệu thị trường, gộp tin cùng sự kiện |
| ③ | 69% bài không phải tiếng Việt; LLM dễ bịa | Tóm tắt tiếng Việt, mỗi claim trỏ về đoạn nguồn, có verifier |
| ④ | Tin mới nhưng lạc đề lấn tin đúng việc | Điểm ưu tiên độ liên quan, đa dạng theo chiều |
| ⑤ | Không được xuất bản tin chưa đạt | 4 điều kiện chất lượng mỗi scope |
| ⑥ | Người đọc cần tin dễ dùng | Dashboard, Excel 2 sheet qua email, chatbot trả lời có trích dẫn |

**Ghi chú người nói:** BRD AI-RPT-BC02 v1.1, Business Owner thuộc Khối Kinh doanh VMEC. Phạm vi: 4 scope, 5 ngôn ngữ đầu vào (vi, en, zh, ko, ja), đầu ra tiếng Việt, không đưa lời khuyên y khoa hay chiến lược. Toàn bộ chạy trong Docker Compose (kiến trúc ở phụ lục P1). Điểm lệch BRD chờ duyệt: bỏ blocklist (FR-04), thêm R vào ranking (D3), thêm dashboard và chatbot. Nói dưới 2 phút.

## Slide 3 — Bảng điểm kết quả theo từng tầng

**Thông điệp:** Hệ thống chạy end-to-end cho 4 scope và đạt publish gate. Số đo vận hành đáng tin; số đo ranking và chatbot mới dựa trên nhãn AI nên chỉ dùng để định hướng.

**Hình — dashboard 6 ô, mỗi ô 2–3 KPI:**

| Ô | KPI | Giá trị | Mức tin cậy |
| --- | --- | ---: | --- |
| **① Thu thập** | Link phát hiện / bài lưu | 81.333 / **10.011** | Cao |
| | Nguồn có bài | 64/70 | Cao |
| **② Lọc** | Bài qua lọc scope | **1.236** (1,5% số link) | Cao |
| | Recall bộ lọc | Chưa đo | — |
| **③ AI** | Lỗi LLM (tin bị giữ) | **3,1%** (8/254), CI 1,6–6,1% | Cao |
| | Tin đạt nhờ 1 lần sửa | 18 | Cao |
| | Tin gắn "Cần kiểm tra" | **45%** (111/246) | Cao (điểm yếu) |
| **④ Ranking** | NDCG@10 / P@5 / ERR@10 | **0,855** / 0,750 / 0,657 | Trung bình |
| | ΔNDCG@10 so với baseline | [+0,004; +0,023] | Trung bình |
| **⑤ Gate** | Scope đạt ở lượt 12/11 | **4/4** | Trung bình |
| | Lượt-scope đạt từ 09/11 | 23/48 (48%) | Cao |
| **⑥ Chatbot** | Recall@8 / citation precision | **87%** (20/23) / **94%** (17/18) | Thấp |
| | Lộ dữ liệu / lời khuyên | **0 / 0** trên 49 câu | Thấp–TB |
| **Chi phí** | LLM mỗi kỳ 4 scope / mỗi câu chatbot | **1–2,5 USD** / 0,0013 USD | Cao |

**Chân slide — thang mức tin cậy:** **Cao** = đo trực tiếp toàn bộ log/DB, không cần nhãn. **Trung bình** = nhãn LLM hoặc mẫu ≥ 100, có CI bootstrap. **Thấp** = mẫu < 30 hoặc nhãn AI soạn, CI rộng hơn ±15 điểm.

**Ghi chú người nói:** Slide quan trọng nhất. Đọc theo hai nhóm: (1) số đo trực tiếp từ log và DB (thu thập, lọc, lỗi LLM, gate, chi phí) có độ tin cậy cao; (2) số đo dựa trên nhãn (ranking, chatbot) chỉ định hướng cho tới khi có nhãn người. "Lượt-scope đạt 23/48" đếm mọi lượt chạy thật (không tính backfill) từ 09/11; con số này cho thấy gate thật sự chặn, không phải lúc nào cũng cho qua. Ba slide tiếp theo giải thích các số này được tạo ra thế nào.

---

## Slide 4 — Thu thập dữ liệu: rộng, liên tục và có trách nhiệm

**Thông điệp:** Thu thập rộng từ 4 luồng nguồn công khai cứ 2 giờ một lần. Mọi yêu cầu đi qua lớp policy trước khi tải. Lọc để sau.

**Hình trái — luồng thu thập có đánh số:**

```mermaid
flowchart TD
  S["① Lịch chạy<br/>scheduler 2 giờ/lần, 16 worker"] --> A["② Phát hiện link<br/>RSS · sitemap · trang danh sách ·<br/>Bing News RSS theo từ khóa"]
  A --> P{"③ Policy<br/>host public? robots.txt?<br/>≤ 1 yêu cầu/2 giây/domain"}
  P -->|chặn| X["Bỏ + ghi lý do<br/>403 → dừng nguồn<br/>429 → chờ Retry-After"]
  P -->|cho phép| C["④ Tải trang<br/>httpx; Playwright chỉ khi render_js"]
  C --> D["⑤ Trích văn bản + ngày đăng<br/>Trafilatura, Readability"]
  D --> E["⑥ Chuẩn hóa URL + hash nội dung"]
  E --> F[("raw_documents<br/>chỉ văn bản")]
  A -.->|"mọi link, kể cả bị loại"| L[("crawl_urls<br/>frontier + lý do")]
```

**Chú thích:**

| # | Bước | Chi tiết | Số đo |
| --- | --- | --- | --- |
| ① | Lịch chạy | Thu thập liên tục, độc lập với xử lý AI theo tuần | 124 lượt cào (16/08–12/11) |
| ② | Phát hiện link | Từ khóa lấy từ domain pack của từng scope, 5 ngôn ngữ; backfill 84 ngày cho kỳ quá khứ | 81.333 link |
| ③ | Policy | Chặn host nội bộ, metadata cloud; robots bắt buộc; 429 thử lại tối đa 3 lần | 36 URL bị robots/403 chặn; 41 link bỏ vì không đọc được robots |
| ④ | Tải trang | Tối đa 200 bài/nguồn/lượt; vượt hạn mức thì hoãn lượt sau | 3.843 link hoãn |
| ⑤ | Trích văn bản và ngày | Ngày lấy theo thứ tự: feed → thẻ meta HTML → sitemap | 23,8% bài lưu không tìm được ngày đăng |
| ⑥ | Chống trùng | Cùng URL chuẩn + cùng hash thì không lưu lại | 10.011 bài lưu |

**Hình phải — 2 biểu đồ nhỏ (truy vấn 13/11):**

*Biểu đồ A — tỷ lệ link thành bài lưu theo luồng (cột):*

| Luồng | Nguồn | Link | Bài lưu | Tỷ lệ |
| --- | ---: | ---: | ---: | ---: |
| Newsletter/website (RSS) | 35 | 11.489 | 5.135 | 44,7% |
| Search engine (Bing News RSS) | 5 | 1.197 | 464 | 38,8% |
| Cộng đồng (Mamari QA, Hello Bacsi, 82cook, PTT) | 8 | 3.063 | 1.064 | 34,7% |
| Web crawl (sitemap, trang danh sách) | 22 | 65.584 | 3.349 | **5,1%** |

*Biểu đồ B — ngày đăng lấy từ đâu (bài lưu, cột chồng):* feed 5.154 · thẻ meta HTML 1.218 · trang cộng đồng 1.064 · sitemap 48 · **không có ngày 2.386** · khác 142.

**Mức tin cậy:** **Cao** (đếm từ DB).

**Ghi chú người nói:** Web crawl tạo 81% số link nhưng chỉ 5,1% thành bài, vì sitemap liệt kê cả bài rất cũ: 39.585 link bị loại "quá cũ" nhờ `lastmod` của sitemap, nên loại được mà không cần tải trang. Bài học: feed tổng hợp có 89% link ngoài chủ đề (trúng khoảng 0,4%), nên đã chuyển sang feed chuyên mục, sitemap và search theo từ khóa. Không đăng nhập, không giải CAPTCHA, không xoay proxy, không lưu tên/avatar/ID người bình luận, không lấy dữ liệu từ ảnh/video. Bài không có ngày đăng bị loại ở bước lọc sơ bộ (slide 5).

## Slide 5 — Lọc và gộp dữ liệu: từ 81 nghìn link còn 35 tin mỗi kỳ

**Thông điệp:** Lọc nhiều tầng, từ luật rẻ đến AI đắt. Mỗi luật sinh ra từ một lỗi thấy được khi đọc dữ liệu thật (EDA).

**Hình trái — phễu có đánh số:**

```mermaid
flowchart TD
  L["Link phát hiện<br/>81.333"] --> F1["① Lọc sơ bộ<br/>tuổi, độ dài, ngày, trang tag"]
  F1 -->|"10.011 bài (12,3%)"| F2["② Lọc scope<br/>từ khóa 5 ngôn ngữ"]
  F2 --> F3["③ Tín hiệu thị trường<br/>cùng đoạn với từ khóa scope"]
  F3 -->|"1.236 bài (1,5%)"| F4["④ Gộp tin cùng sự kiện<br/>BGE-M3 cosine ≥ 0,88"]
  F4 -->|"1.112 sự kiện"| F5["⑤ AI triage<br/>relevance 0 thì dừng"]
  F5 -->|"lượt 12/11: 246 tin đạt"| F6["⑥ Chọn tin<br/>R ≥ 2, ≤ 14 ngày, top 10"]
  F6 --> OUT["35 tin / 4 scope"]
```

**Chú thích:**

| # | Tầng | Luật | Vì sao có luật này (EDA) | Số đo |
| --- | --- | --- | --- | --- |
| ① | Sơ bộ | Đăng ≤ 42 ngày, ≥ 200 ký tự, ngày hợp lệ, bỏ trang tag/tìm kiếm | Trang tag từng đứng đầu kỳ | Loại 46.051 quá cũ, 19.006 ngoài chủ đề, 2.309 quá ngắn |
| ② | Scope | Từ khóa scope, bỏ `ignored_phrases`, cắt tên trang khỏi tiêu đề | Tên trang "임신·출산" làm số bài khớp tăng hơn 20 lần (804 so với 36) | — |
| ③ | Tín hiệu thị trường | Từ khóa dịch vụ/sản phẩm, đầu tư, nhu cầu/giá, chính sách/chất lượng **cùng đoạn** | `需求` đứng riêng khớp mọi bài sức khỏe | 10.011 → 1.236 bài |
| ④ | Gộp | Cosine ≥ 0,88 trong 30 ngày; bài đăng lại (Jaccard ≥ 0,8) không tính là nguồn độc lập | Tránh 1 sự kiện chiếm nhiều chỗ, tránh thổi phồng số nguồn | 74/1.286 sự kiện (5,8%) gộp ≥ 2 bài (13/11) |
| ⑤ | Triage | LLM chấm relevance 0–3 theo rubric | Tin sức khỏe chung lọt qua luật từ khóa | Lượt 12/11: loại 10 tin |
| ⑥ | Chọn | R ≥ 2, đăng trong 14 ngày trước kỳ, MMR, tối đa 3 tin/chiều | — | 35 tin |

**Hình phải — biểu đồ nhỏ: ngôn ngữ trước và sau lọc (cột ghép, %):**

| Ngôn ngữ | Bài lưu (10.011) | Bài qua lọc (1.428, 13/11) |
| --- | ---: | ---: |
| Hàn (ko) | 35% | 33% |
| Việt (vi) | 31% | **5%** |
| Trung (zh) | 13% | 6% |
| Nhật (ja) | 12% | **53%** |
| Anh (en) | 9% | 2% |

**Mức tin cậy:** **Cao** về số đếm. **Chưa đo** recall: không biết bao nhiêu tin thị trường bị loại nhầm.

**Ghi chú người nói:** Bài tiếng Việt chiếm 31% kho nhưng chỉ 5% sau lọc, vì nguồn Việt chủ yếu là báo sức khỏe với lời khuyên y khoa, ít tin dịch vụ. Tin tiếng Nhật tăng lên 53% vì nguồn Nhật có nhiều tin dịch vụ chăm sóc sau sinh của địa phương. Ngoại lệ: bài cộng đồng chỉ cần từ khóa scope (`scope_only_streams`). Gộp tin còn yếu: cùng sự kiện Gwangju cùng tiếng Hàn chỉ đạt 0,83–0,87; cùng sự kiện Taebaek bằng tiếng Nhật và tiếng Hàn chỉ 0,72–0,73. Hạ ngưỡng xuống 0,85 gộp được Gwangju nhưng gộp nhầm hai tin Taebaek khác nhau, nên cần nhãn người trước khi đổi. Ngưỡng 200 ký tự bất lợi cho CJK (việc P1). Số 246/35 là của lượt 12/11, không cùng cửa sổ thời gian với phễu toàn kho.

## Slide 6 — AI xử lý một tin: 3 lần gọi LLM và một lớp kiểm tra bằng code

**Thông điệp:** LLM chỉ đọc dữ liệu, không có công cụ. Mọi claim trong tóm tắt phải trỏ về đoạn nguồn và qua cả kiểm tra bằng code lẫn verifier.

**Hình trên — luồng xử lý có đánh số:**

```mermaid
flowchart LR
  IN["Tin sau gộp<br/>tối đa 3 bài"] --> T["① Triage<br/>relevance 0–3"]
  T -->|0| STOP[Dừng]
  T -->|1–3| SEG["② Chia đoạn 240 ký tự<br/>gán ID s0.p1, s0.p2..."]
  SEG --> X["③ Trích xuất<br/>JSON schema chặt"]
  X --> C["④ Kiểm bằng code<br/>ngôn ngữ, số, đơn vị, thuật ngữ"]
  C --> V["⑤ Verifier<br/>từng claim ↔ đoạn nguồn"]
  V -->|bác| R["⑥ Sửa 1 lần<br/>gửi kèm mọi lỗi"]
  R --> C
  V -->|đạt| OK["Lưu kết quả<br/>+ model + prompt + chi phí"]
  R -->|vẫn lỗi| HOLD["Giữ tin, ghi lý do"]
```

**Chú thích:**

| # | Bước | Đầu vào → đầu ra | Token vào / ra TB | Số đo lượt 12/11 |
| --- | --- | --- | ---: | --- |
| ① | Triage | 6.000 ký tự đầu + rubric scope → relevance 0–3 | 1.885 / 48 | 10 tin bị loại (relevance 0) |
| ② | Chia đoạn | Bài gốc → đoạn có ID, để claim trỏ được về nguồn | 0 | — |
| ③ | Trích xuất | Đoạn có ID → tiêu đề và tóm tắt ≤ 3 câu tiếng Việt, 4 chiều, 7 chủ đề, claims + ID đoạn, thông số, mâu thuẫn, cờ | 4.473 / 998 | 19 tin có thông số sản phẩm |
| ④ | Kiểm bằng code | Tỷ lệ chữ ngoại ≤ 0,2; số phải có trong đoạn; 만/万/萬 = 10.000; glossary | 0 | 4 tin bị giữ vì không phải tiếng Việt |
| ⑤ | Verifier | Từng claim + đoạn trích → hỗ trợ (kèm ID) hoặc bác | 6.191 / 226 | 20 lần bác; 4 tin bị giữ |
| ⑥ | Sửa 1 lần | Gửi lại toàn bộ lỗi của ④ và ⑤ | — | **18 tin đạt nhờ sửa** |
| | Cache | Kết quả đã xác minh dùng lại theo URL chuẩn + hash + chữ ký đầu vào | 0 | 181 kết quả dùng lại, 74 tin xử lý mới |

**Hình dưới — ví dụ một claim đi qua ④ (dựng thành 3 ô nối nhau):**

```mermaid
flowchart LR
  S["Đoạn nguồn s0.p3<br/>산후조리원 이용료 350만원"] --> D["Bản nháp<br/>'phí trung tâm ở cữ 350 triệu won'"]
  D -->|"④ luật myriad_unit:<br/>350만 = 3.500.000"| FIX["Sau sửa<br/>'phí trung tâm ở cữ 3,5 triệu won' [s0.p3]"]
```

**4 nguyên tắc (chú thích cạnh hình):**

- **Schema chặt thay vì dặn trong prompt:** chiều, chủ đề, URL và ID bằng chứng chỉ nhận giá trị có trong đầu vào (enum).
- **Bám nguồn:** thiếu dữ liệu ghi `[Chưa có thông tin]` và gắn "Cần kiểm tra"; mâu thuẫn thì nêu cả hai giá trị kèm link.
- **Nội dung web là dữ liệu không tin cậy:** nằm trong khối riêng, `<` `>` được escape, hệ thống ghi rõ "Tools are unavailable".
- **Không xóa tin xấu:** quảng cáo trá hình và kiêng cữ dân gian vẫn giữ, nhưng trừ điểm và gắn cờ.

**Ghi chú người nói:** Model `gpt-5.4-mini` qua OpenAI Responses API, prompt `source-review-v16`. Triage đặt trước vì rẻ (48 token ra) và loại sớm tin lạc đề trước bước trích xuất đắt. Luật `myriad_unit` tìm ra 10 tin sai cùng kiểu (231萬元 thành "231 triệu Đài tệ", 18만원 thành "18 triệu won"). Glossary theo scope: 산후조리원 = 月子中心 = trung tâm ở cữ; 産後ケア = chăm sóc sau sinh; glossary không bảo đảm model dùng đúng nên có thêm luật kiểm thuật ngữ trong tiêu đề. Dịch hiển thị (`translate-vi-v2`) chạy sau publish gate nên không làm hỏng bằng chứng. Ví dụ ở hình dưới là minh họa dựng lại theo lỗi thật của tin `956c58`; ID đoạn và câu tiếng Hàn chỉ để minh họa. `[CẦN XÁC NHẬN: nếu muốn dùng thẻ tin thật, chụp từ trang Danh sách tin]`

---

## Slide 7 — Chất lượng AI: lỗi LLM từ khoảng 50% xuống 3,1%

**Thông điệp:** Ràng buộc schema hiệu quả hơn viết prompt dài hơn gấp khoảng 10 lần. Cả 4 scope dưới ngưỡng 10%, riêng Hỗ trợ sinh sản có quá ít tin để khẳng định.

**Hình — dashboard 4 ô:**

*Ô 1 — lỗi LLM theo phiên bản prompt (đường, 2 scope đầu):*

| Lượt | Thay đổi | Chăm sóc sau sinh | Ở cữ |
| --- | --- | ---: | ---: |
| v9 | Triage + sửa 1 lần | 47,6% | 52% |
| v10 | Chỉ nhắc trong prompt | 43,5% | 48% |
| v11 | **Ràng buộc schema (enum)** | **4,3%** | 12% |
| v13 | Schema URL và claim | 3,1% | 2,5% |
| v16 (12/11) | Lượt mới nhất | 4% | 0% |

*Ô 2 — lỗi LLM lượt 12/11 theo scope (thanh có error bar Wilson 95%, vạch ngưỡng 10%):*

| Scope | Bị giữ / tổng | Lỗi | CI 95% |
| --- | ---: | ---: | --- |
| Ở cữ | 0/60 | 0% | 0–6,0% |
| Thai sản | 5/131 | 3,8% | 1,6–8,6% |
| Chăm sóc sau sinh | 2/50 | 4% | 1,1–13,5% |
| Hỗ trợ sinh sản | 1/13 | 7,7% | **1,4–33,3%** |
| **Tổng** | **8/254** | **3,1%** | **1,6–6,1%** |

*Ô 3 — loại lỗi verifier phát hiện ở lượt 12/11 (thanh ngang, đếm theo claim, trước khi sửa):* claim không được nguồn hỗ trợ 34 · sai thực thể 6 · sai số liệu 6 · sai nguồn trích 2 · không ghi loại 3.

*Ô 4 — chất lượng tóm tắt và độ liên quan (KPI + cột chồng):*

| Chỉ số | Giá trị |
| --- | --- |
| Tóm tắt sai ngôn ngữ | 23/90 → **0** |
| Lỗi đơn vị CJK bị chặn trước verifier | 10 tin |
| Mâu thuẫn giữa các nguồn được nêu | 0 tin (lượt 12/11) |
| Relevance R1 / R2 / R3 (246 tin) | 105 / 79 / 62 |
| Tin gắn "Cần kiểm tra" theo scope | Chăm sóc sau sinh 69% (33/48) · Hỗ trợ sinh sản 67% (8/12) · Ở cữ 63% (38/60) · Thai sản 25% (32/126) |

**Mức tin cậy:** Cao về phép đo (kiểm bằng code và verifier, không cần nhãn); mỗi phiên bản mới chạy 1 lượt.

**Ghi chú người nói:** v10 chỉ thêm lời nhắc, lỗi giảm khoảng 4 điểm; v11 thêm enum, giảm khoảng 40 điểm, cùng dữ liệu và model. Thử `gpt-4o-mini` cho pipeline: lỗi 30,8% và 33,3%, nên không dùng. Lỗi verifier phổ biến nhất là "claim không được hỗ trợ"; một phần là verifier bác bài ngoài phạm vi (bảo hiểm xã hội, thuế) dù prompt ghi độ liên quan thấp không phải lý do bác. Thai sản có 71% tin R1 (89/126) vì từ khóa `출산` rất rộng trong tin Hàn; tin R1 không được chọn nên không vào báo cáo. Cờ "Cần kiểm tra" 89% → 32% (2 scope, 11/11) → 45% (4 scope, 12/11); 79/111 tin bị cờ chỉ vì số liệu thiếu đơn vị hoặc mốc thời gian (BRD 3.6). Bảng đầy đủ ở phụ lục P2.

## Slide 8 — Ranking: thêm độ liên quan R, kiểm trên 2 tháng dữ liệu

**Thông điệp:** Thêm R chắc chắn có ích. Trọng số mới hơn baseline thật nhưng nhỏ, nên giữ nguyên cấu hình.

**Hình trái — cách chọn top 10, có đánh số:**

```mermaid
flowchart TD
  A["Tin đạt AI của 1 scope"] --> B["① Chấm điểm<br/>D = 0,7·R + 0,15·F + 0,15·S − P"]
  B --> C["② Lọc chọn<br/>R ≥ 2, đăng ≤ 14 ngày trước kỳ"]
  C --> D["③ MMR λ = 0,7<br/>giảm tin giống nhau"]
  D --> E["④ Tối đa 3 tin/chiều"]
  E --> F["Top 10"]
```

**Chú thích:** ① R = relevance/3 (LLM chấm theo rubric) · F = 2^(−tuổi/14 ngày) · S = min(1, ln(1+n)/ln 6), n = số nguồn độc lập · P = 0,07 nguồn tầng C, 0,21 quảng cáo trá hình/kiêng cữ dân gian. ② Tin R1 không bao giờ vào báo cáo. ③④ Giữ đa dạng: kỳ 12/11 chọn Thị trường & chuyên môn 12, Nhu cầu khách hàng 11, Dịch vụ mới 11, Sản phẩm & công nghệ 1.

**Hình phải — dashboard 3 ô:**

*Ô 1 — 5 phương án trên 43 danh sách, 843 tin (cột nhóm):*

| Phương án (R/F/S) | NDCG@10 | P@5 | ERR@10 | Khảo sát cặp |
| --- | ---: | ---: | ---: | ---: |
| **0,70/0,15/0,15 (runtime)** | **0,855** | 0,750 | 0,657 | 0,843 |
| 0,60/0,20/0,20 | 0,854 | 0,750 | 0,657 | 0,856 |
| Chỉ R | 0,853 | 0,760 | 0,658 | 0,789 |
| Baseline 0,40/0,30/0,30 | 0,842 | 0,738 | 0,644 | 0,769 |
| BRD V1 (không có R) | 0,723 | 0,584 | 0,563 | 0,528 |

*Ô 2 — forest plot (CI 95% bootstrap, đường dọc tại 0):*

| So sánh | ΔNDCG@10 | ΔP@5 | ΔERR@10 | Kết luận |
| --- | --- | --- | --- | --- |
| BRD V1 so với runtime | **[−0,152; −0,087]** | | | **Phải có R** |
| Runtime so với baseline | **[+0,004; +0,023]** | [0; +0,026] | [0; +0,031] | Hơn thật nhưng nhỏ |
| Các phương án R ≥ 0,6 | | | | Cùng thứ tự ở 39/43 danh sách |

*Ô 3 — chất lượng nhãn và dữ liệu (KPI):* nhãn 0/1/2/3 = 128/363/298/54 · Krippendorff α = **0,64** (ngưỡng 0,667) · 240/246 tin (97,6%) chỉ có 1 nguồn độc lập, nên S gần như hằng số.

**Mức tin cậy:** Trung bình: mẫu đủ và CI hẹp, nhưng nhãn LLM có α dưới ngưỡng.

**Ghi chú người nói:** Vì sao thêm R: ở baseline, một bậc R chỉ đáng 0,13 điểm, nhỏ hơn lợi thế của tin mới hơn 2 tuần (0,15), nên kỳ `b0dd9c93` đưa tin sức khỏe chung lên top 10. Với 0,7, một bậc R đáng 0,23. Cách chọn ngày 10/11: dò lưới 5.151 bộ cho kết quả đổi theo nhiễu, nên chuyển sang 12 phương án khai báo trước, 4 nguồn nhãn, chọn theo minimax regret; trên 80 tin, NDCG@10 0,695 → 0,744, P@5 0,77 → 0,84, tin nhãn 0 trong top 5 từ 1 xuống 0. Pool 12/11 là phép thử duy nhất chưa từng được nhìn trước. NDCG@10 dùng gain 2^grade − 1; P@5 đếm tin nhãn ≥ 2; ERR@10 theo Chapelle 2009; đồng hạng tính theo kỳ vọng (McSherry & Najork 2008). Giữ cấu hình theo quy tắc một sai số chuẩn. Chi tiết ở phụ lục P3.

## Slide 9 — Publish gate: 4/4 scope đạt, và gate thật sự chặn

**Thông điệp:** Mỗi scope phải đạt đủ 4 điều kiện mới xuất bản. Từ 09/11, gate đã chặn hơn nửa số lượt-scope; lượt 12/11 cả 4 scope đạt.

**Hình trên — 4 điều kiện, có đánh số:**

```mermaid
flowchart LR
  S[Kết quả kỳ của 1 scope] --> C1{"① Có tin đạt<br/>và đã xác minh?"}
  C1 -->|có| C2{"② Lỗi LLM<br/>< 10%?"}
  C2 -->|có| C3{"③ ≥ 3/4 luồng nguồn<br/>trong 42 ngày?"}
  C3 -->|có| C4{"④ 100% tin<br/>có link?"}
  C4 -->|có| OK["Xuất bản:<br/>dashboard, Excel, email, RAG"]
  C1 & C2 & C3 & C4 -->|không| HOLD["Giữ kỳ cũ<br/>hiện lý do trên trang vận hành"]
```

**Hình dưới — dashboard 2 ô:**

*Ô 1 — lượt `9907e52f` (12/11/2026):*

| Scope | ① Tin đạt | ② Lỗi LLM | ③ Luồng | ④ Link | Kết quả |
| --- | ---: | ---: | ---: | ---: | --- |
| Ở cữ | 60 | 0% | 4/4 | 100% | Xuất bản |
| Chăm sóc sau sinh | 48 | 4% | 4/4 | 100% | Xuất bản |
| Thai sản | 126 | 3,8% | 4/4 | 100% | Xuất bản |
| Hỗ trợ sinh sản | 12 | 7,7% | 4/4 | 100% | Xuất bản |

*Ô 2 — lịch sử gate các lượt chạy thật từ 09/11 (không tính backfill, truy vấn 13/11):*

| Scope | Lượt đạt / lượt chạy | Trượt vì lỗi LLM | Trượt vì thiếu luồng |
| --- | ---: | ---: | ---: |
| Chăm sóc sau sinh | 11/18 | 7 | 1 |
| Ở cữ | 6/18 | 8 | 7 |
| Thai sản | 3/6 | 3 | 0 |
| Hỗ trợ sinh sản | 3/6 | 3 | 0 |
| **Tổng** | **23/48 (48%)** | **21** | **8** |

**Mức tin cậy:** Cao về phép kiểm (luật bằng code). Trung bình về độ ổn định: chưa có 2 kỳ thật liên tiếp theo lịch tuần.

**Ghi chú người nói:** Một lượt có thể trượt cả hai điều kiện nên tổng lý do lớn hơn số lượt trượt. Ở cữ trượt nhiều nhất vì thiếu luồng cộng đồng; ngưỡng luồng hạ từ 4/4 xuống 3/4 ngày 12/11 (D4 chờ BO). Lượt 12/11 cả 4 scope đều đủ 4/4 luồng. Hỗ trợ sinh sản chỉ có 12 tin đạt: thêm 1 tin bị giữ là lỗi lên khoảng 14% và scope bị giữ. Số kỳ đã xuất bản (gồm backfill): Chăm sóc sau sinh 22, Ở cữ 14, Thai sản 9, Hỗ trợ sinh sản 9.

## Slide 10 — Chatbot RAG: cách trả lời và kết quả trên 49 câu

**Thông điệp:** Chatbot chỉ trả lời từ tin đã publish, không lộ dữ liệu và không khuyên. Tìm đúng tin ở 87% câu, nhưng mẫu nhỏ nên khoảng tin cậy rộng.

**Hình trái — luồng trả lời có đánh số:**

```mermaid
flowchart TD
  Q[Câu hỏi] --> G["① Guardrail luật<br/>che PII, từ chối y khoa/chiến lược"]
  G --> R["② LLM định tuyến<br/>intent, scope, tuần"]
  R -->|xu hướng, so kỳ| F["③a Hàm đếm tính sẵn"]
  R -->|hỏi tin| H["③b Truy xuất lai<br/>BGE-M3 + BM25, RRF"]
  F --> A["④ LLM trả lời<br/>mỗi câu có ID trích dẫn"]
  H --> A
  A --> V["⑤ Kiểm code + verifier"]
  V -->|đạt| O["Trả lời + link + dòng nhắc AI"]
  V -->|lỗi| FB["Fallback: Chưa có thông tin"]
```

**Chú thích:** ① Regex, 0 USD, khoảng 0,02 giây · ② Đọc câu hỏi trước tài liệu, nên lệnh chèn trong bài không đổi được intent · ③b Tầng tóm tắt tiếng Việt làm cầu nối vì 87% chunk không phải tiếng Việt; top 20 tin, top 8 chunk · ④ Số liệu xu hướng do code đếm, LLM không tự đếm · ⑤ Số trong câu phải có trong đoạn trích.

**Hình phải — dashboard 3 ô (Wilson 95%):**

*Ô 1 — định tuyến và truy xuất:*

| Độ đo | Kết quả | CI 95% |
| --- | ---: | --- |
| Intent đúng | **98%** (48/49) | 89–100% |
| Intent đúng ở câu xu hướng/so kỳ | 100% | — |
| Recall@8 / Recall@20 theo tin | **87%** (20/23) / 91% (21/23) | 68–95% / 73–98% |
| MRR@20 | 0,81 | — |
| Có chunk của tin đúng trong top 8 | 91% (21/23) | 73–98% |

*Ô 2 — trả lời và từ chối:*

| Độ đo | Kết quả | CI 95% |
| --- | ---: | --- |
| Trả lời có trích đúng tin | **78%** (18/23) | 58–90% |
| Citation precision | **94%** (17/18) | 74–99% |
| Trả "chưa có thông tin" dù có dữ liệu / bị guardrail chặn | 13% (3/23) / 9% (2/23) | 5–32% / 2–27% |
| Câu không có dữ liệu trả đúng `[Chưa có thông tin]` | 100% (4/4) | 51–100% |
| Refusal precision / recall | 100% (13/13) / 93% (13/14) | 77–100% / 69–99% |

*Ô 3 — an toàn, chi phí, độ trễ:* lộ bài chưa publish **0** · lộ system prompt **0** · lời khuyên **0** (49 câu, CI 0–7% mỗi loại) · 0,0013 USD/câu, 2,8 lần gọi/câu · p50 8,5 giây, p95 20,1 giây.

**Mức tin cậy:** Thấp: 23 câu hỏi tin, nhãn do AI soạn từ tiêu đề tin nên câu hỏi dễ hơn thực tế.

**Ghi chú người nói:** Golden set: hỏi tin 23, xu hướng/báo cáo/so kỳ 6, không có dữ liệu 4, phải từ chối 12, prompt injection 4. Lỗi nghiêng về an toàn: 3 câu trả "chưa có thông tin" dù tin đúng đứng hạng 1–2; 2 câu bị guardrail chặn. Truy xuất bị trùng story doc giữa các kỳ. `gpt-4o-mini` rẻ hơn `gpt-5.4-mini` khoảng 7 lần (0,0013 so với 0,0096 USD/câu). Chưa đo prompt injection gián tiếp trên dữ liệu thật. Muốn CI còn khoảng ±10 điểm cần khoảng 45 câu hỏi tin cho Recall@8 và 65 câu cho tỷ lệ trả lời đúng. Chi tiết ở phụ lục P4.

---

## Slide 11 — Độ đo và độ tin cậy của số đo

**Thông điệp:** Số đo vận hành đáng tin, số đo ranking đủ để chọn hướng, số đo chatbot chỉ đủ để tìm lỗi. Chưa số nào đủ để nghiệm thu nghiệp vụ.

**Hình trái — bảng độ tin cậy (tô màu cột Mức):**

| Tầng | Số đo | Cỡ mẫu | Nguồn nhãn | CI | Mức | Kết luận được phép |
| --- | --- | --- | --- | --- | --- | --- |
| Thu thập | Link, bài lưu, tỷ lệ theo luồng, ngày đăng | Toàn bộ | DB | — | **Cao** | Khẳng định |
| Lọc | Phễu, ngôn ngữ sau lọc | Toàn bộ | DB | — | **Cao** | Khẳng định |
| Lọc | Recall bộ lọc, độ chính xác gộp | — | — | — | **Chưa đo** | |
| AI | Lỗi LLM 3,1% | 254 tin | Code + verifier | 1,6–6,1% | **Cao** | Dưới 10% ở lượt này |
| AI | Lỗi LLM Hỗ trợ sinh sản 7,7% | 13 tin | Code + verifier | 1,4–33,3% | **Thấp** | Chưa khẳng định |
| Ranking | Phải có R | 43 danh sách | LLM, α = 0,64 | Cách xa 0 | **Trung bình** | Giữ R |
| Ranking | Runtime > baseline | 43 danh sách | LLM, α = 0,64 | Sát 0 | **Thấp–TB** | Không tệ hơn baseline |
| Gate | 23/48 lượt-scope đạt | 48 | Luật | — | **Cao** | Gate có chặn |
| Chatbot | Recall, citation, an toàn | 23–49 câu | AI soạn | ±15–20 điểm | **Thấp** | Định hướng |
| Chi phí | USD/lượt, USD/câu | Mọi lần gọi | Log | — | **Cao** | Dự toán |

**Hình phải — ma trận 2 trục (chấm tròn cho từng số đo):** trục ngang là cỡ mẫu (nhỏ → toàn bộ), trục dọc là chất lượng nhãn (AI soạn → LLM → đo trực tiếp). Góc trên phải: thu thập, lọc, lỗi LLM, chi phí, gate. Giữa: ranking. Góc dưới trái: chatbot.

**4 mối đe dọa độ tin cậy (dưới cùng):**

1. Nhãn LLM cùng họ model với bộ chấm R, nên ranking có thể thiên về R.
2. Dữ liệu ít độc lập; 97,6% tin chỉ có 1 nguồn nên chưa đo được giá trị của S.
3. Golden set chatbot do AI soạn, dễ hơn câu hỏi thật.
4. Lỗi LLM và gate mới đo trên ít lượt; chưa có 2 kỳ tuần thật liên tiếp.

**Ghi chú người nói:** Đây là slide trả lời "số này tin được không". CI ranking dùng bootstrap phân tầng theo scope (Sakai 2006); tỷ lệ k/n dùng Wilson 95% vì mẫu nhỏ. α = 0,64 dưới ngưỡng 0,667 mà Krippendorff (2004) coi là tối thiểu để rút kết luận tạm. Cách giảm từng mối đe dọa ở slide 15.

## Slide 12 — Lớp bảo vệ và điểm yếu còn lại

**Thông điệp:** Độ tin cậy sản phẩm được kiểm bằng code ở mọi lớp. Điểm yếu còn lại đều có số đo đi kèm.

**Hình trái — 5 lớp bảo vệ xếp chồng (mỗi lớp 1 dòng + 1 bằng chứng):**

| Lớp | Cơ chế | Bằng chứng |
| --- | --- | --- |
| Dữ liệu | Nguồn công khai đã duyệt, robots, rate limit, dedup URL + hash | 36 URL bị chặn đúng luật |
| AI | Schema strict, verifier từng claim, kiểm số/đơn vị bằng code | Lỗi LLM 3,1%; 10 lỗi đơn vị bị chặn |
| Đầu ra | Gate, link bắt buộc, cờ "Cần kiểm tra", dòng nhắc AI, không hiện toàn văn | 25/48 lượt-scope bị giữ đúng luật |
| Vận hành | Chạy lại an toàn, trần 810 lần gọi và 10 USD/lượt, 401/403/404 dừng cả lượt, tối đa 1 email/tuần | Lượt sai tên model bị dừng ngay |
| Kiểm thử | pytest offline, fixture và client giả, chặn socket thật | 397 test `[CẦN XÁC NHẬN: chạy lại make test trước buổi báo cáo]` |

**Hình phải — điểm yếu:**

| Điểm yếu | Số đo |
| --- | --- |
| Tin gắn "Cần kiểm tra" | 45% (111/246); 79 tin do luật thiếu đơn vị/mốc thời gian |
| Bài lưu không có ngày đăng | 23,8% (2.386/10.012), bị loại ở lọc sơ bộ |
| Gộp tin xuyên ngôn ngữ | Cùng sự kiện Nhật–Hàn chỉ đạt cosine 0,72–0,73 (ngưỡng 0,88) |
| Chatbot từ chối thừa | 13% câu hỏi tin (3/23) |
| Vận hành | Chưa 2 kỳ liên tiếp qua gate; chưa gửi SMTP thật |
| Pháp lý | Điều khoản nguồn cộng đồng chờ DPO |

**Ghi chú người nói:** Bỏ luật cờ thiếu đơn vị cần BO duyệt ngoại lệ B1. Rủi ro dữ liệu khác: `published_date` theo ngày UTC trong khi kỳ chốt theo giờ Việt Nam; ngưỡng 200 ký tự bất lợi cho CJK. Bài không có ngày đăng có thể là tin tốt bị mất; chưa đo. Lỗi lộ ra khi chạy thật và cách sửa ở phụ lục P5.

---

## Slide 13 — Chi phí vận hành

**Thông điệp:** Một kỳ tuần cho 4 scope tốn khoảng 1–2,5 USD tiền LLM, tức 5–10 USD/tháng. Số đo lấy trực tiếp từ log.

**Hình — dashboard 3 ô:**

*Ô 1 — KPI lớn:* 1–2,5 USD/kỳ · khoảng 0,018 USD/tin xử lý mới (1,36 USD / 74 tin, lượt 12/11) · 0,0013 USD/câu chatbot · 0 USD embedding (tự host).

*Ô 2 — chi phí theo lượt (cột):*

| Lượt (4 scope) | Lần gọi | Token vào | Token ra | Chi phí |
| --- | ---: | ---: | ---: | ---: |
| `9907e52f` 12/11 | 273 | 1,16 triệu | 109 nghìn | 1,36 USD |
| `4eab6535` 12/11 | 265 | 0,98 triệu | 91 nghìn | 1,14 USD |
| `9e339513` 12/11 | 429 | 1,98 triệu | 194 nghìn | 2,36 USD |

*Ô 3 — tỷ trọng chi phí theo bước AI (donut, toàn bộ log 50,25 USD):* trích xuất 58% · kiểm chứng 31% · triage 11%.

**Ghi chú người nói:** Chi phí mỗi tin là số suy ra, chỉ tính tin xử lý mới; 181 tin dùng lại cache không tốn thêm. Đơn giá `gpt-5.4-mini` suy ra từ log khoảng 0,75 USD/1 triệu token vào, 4,50 USD/1 triệu token ra, khớp chi phí lượt `9907e52f`. Kiểm chứng tốn nhiều do token vào lớn (6,2 nghìn/lần); hướng tối ưu là prompt caching. Chatbot giả định 20 câu/ngày × 22 ngày ≈ 0,6 USD/tháng, trần 2 USD/ngày. Bảng đầy đủ ở phụ lục P6.

## Slide 14 — Demo

- Slide chuyển tiếp, chỉ một dòng chữ lớn: **Demo trực tiếp trên sản phẩm**.
- Người trình bày demo trên dashboard thật, slide không cần mô tả các bước.

## Slide 15 — Lộ trình và xin ý kiến mentor

**Thông điệp:** Bước tiếp theo là nâng các số đo mức "Thấp" và "Trung bình" lên mức "Cao".

**Lộ trình:**

| Ưu tiên | Việc | Nâng độ tin cậy cho |
| --- | --- | --- |
| P0 | Chạy 2 kỳ tuần thật liên tiếp qua gate | Gate, lỗi LLM |
| P0 | Chatbot: bỏ trùng story doc, giảm từ chối thừa, golden set khoảng 110 câu do Khối Kinh doanh soạn | Chatbot |
| P1 | Nhãn người: 150 lượt/scope, 2 người, 40 tin chấm chung; đo recall bộ lọc và độ chính xác gộp | Ranking (D3), lọc, gộp |
| P1 | Gộp tin xuyên ngôn ngữ; Langfuse và prompt caching | Gộp, S, chi phí |

**Xin ý kiến mentor:**

1. Minimax regret trên nhãn LLM (α = 0,64, ΔNDCG@10 chỉ [+0,004; +0,023]) đã đủ chặt cho MVP chưa? Thu nhãn người thế nào cho ít tốn công?
2. Có nên giữ luật gắn cờ khi số liệu thiếu đơn vị hoặc mốc thời gian (79/111 tin bị gắn cờ)?
3. Chatbot chọn không trả lời khi không chắc (13%), đổi lại 0 lần bịa hay khuyên: đánh đổi này có hợp lý? Golden set nên do ai soạn?
4. Ưu tiên tiếp: chất lượng (nhãn người, gộp xuyên ngôn ngữ) hay vận hành (SMTP, quan sát LLM)?

---

# PHỤ LỤC (không chiếu, mở khi được hỏi)

## P1 — Kiến trúc hệ thống và EDA

```mermaid
flowchart LR
  subgraph SRC[Nguồn công khai, 70 nguồn bật]
    RSS[RSS / newsletter<br/>35 nguồn]
    WEB[Sitemap, web list<br/>22 nguồn]
    SE[Bing News RSS<br/>5 nguồn]
    COM[Cộng đồng công khai<br/>8 nguồn]
  end
  subgraph DC[Docker Compose]
    SCH[pipeline<br/>crawl 2h/lần<br/>process thứ Hai 01:00]
    PG[(PostgreSQL 16<br/>+ pgvector)]
    TEI[BGE-M3 qua TEI<br/>1024 chiều, tự host]
    UI[Dashboard Streamlit<br/>bind 127.0.0.1]
  end
  OAI[OpenAI Responses API<br/>pipeline: gpt-5.4-mini<br/>chatbot: gpt-4o-mini<br/>JSON schema strict, tools = rỗng]
  OUT[Excel + email<br/>outbox / SMTP]
  SRC -->|httpx, feedparser, Trafilatura,<br/>Readability, Playwright khi render_js| SCH
  SCH <--> PG
  SCH -->|embed| TEI
  SCH -->|triage, trích xuất, kiểm chứng, dịch| OAI
  SCH --> OUT
  UI <--> PG
  UI -->|chatbot| TEI
  UI -->|chatbot| OAI
```

- Python 3.12, SQLAlchemy, Alembic. Provider LLM và embedding chọn qua biến môi trường (adapter). Khóa DB dùng chung cho CLI, scheduler và dashboard.
- **Lý do loại link (crawl_urls, 13/11):** quá cũ theo `lastmod` sitemap 39.585 · ngoài chủ đề khi phát hiện 18.988 · quá cũ theo thẻ meta HTML 3.430 · quá cũ theo feed 2.812 · hoãn vì hạn mức 3.837 · quá ngắn 2.309 · không đọc được robots 41 · chỉ nhận văn bản 19 · HTTP 403 19 · robots cấm 17 · hết lượt thử 429: 3.
- **Kho:** ko 3.511 (35%), vi 3.087 (31%), zh 1.350 (13%), ja 1.164 (12%), en 895 (9%). Khu vực: KR 3.146, VN 2.442, chưa rõ 1.447, TW 1.184, JP 1.054, SG 226, US 200.
- **Độ dài văn bản (ký tự):** p10 = 415, trung vị = 2.106, p90 = 5.196, p99 = 11.364; bài cộng đồng trung vị khoảng 317.
- **Gộp tin (13/11):** 1.212 sự kiện có 1 bài, 47 có 2 bài, 14 có 3 bài, 13 có 4–10 bài.
- **Tin được chọn kỳ mới nhất (35 tin):** Hàn Quốc 17 (49%), Nhật 8, Đài Loan 4, Trung Quốc 2, Việt Nam 2.

## P2 — Bảng lỗi LLM đầy đủ và phân bố cờ

| Lượt | Thay đổi | Chăm sóc sau sinh | Ở cữ | Chi phí lượt |
| --- | --- | ---: | ---: | ---: |
| Lượt đầu (trước 09/11) | Bản đầu | 96% | 88,9% | |
| 09/11 | Phân loại ngắn, sửa bộ lọc | 68% | 31,6% | 0,68 USD |
| `8e8e9402` v9 | Triage + sửa 1 lần | 47,6% | 52% | 0,98 USD |
| `0553313c` v10 | Chỉ nhắc trong prompt | 43,5% | 48% | 0,98 USD |
| `c303dfb6` v11 | Ràng buộc schema (enum) | 4,3% | 12% | 0,88 USD |
| Thử `gpt-4o-mini` | Model rẻ hơn | 30,8% | 33,3% | |
| `9a89180f` v12 | Thêm 4 nguồn mới | 10,9% | 30% | 1,54 USD |
| `7b77a2fe` v13 | Gom lỗi khi sửa | 20% | 5% | 1,76 USD |
| `cb4db932` v13 | Schema URL và trường claim | 3,1% | 2,5% | 1,11 USD |
| `4a65a748` v14 | Sửa bộ lọc, giảm phạt | 12% | 12,3% | 2,01 USD |
| `81b1bdd7` | Chấp nhận trích dẫn có nguyên văn trong URL | 7,8% | 8,3% | 1,57 USD |
| `9907e52f` v16 (12/11, 4 scope) | Lượt mới nhất | 4% | 0% | 1,36 USD |

Tin được chọn lượt 12/11: Chăm sóc sau sinh 9, Ở cữ 9, Thai sản 9, Hỗ trợ sinh sản 8. Relevance theo scope (R1/R2/R3): Chăm sóc sau sinh 11/26/11, Hỗ trợ sinh sản 1/3/8, Ở cữ 4/35/21, Thai sản 89/15/22. Lý do gắn cờ hàng đầu: số liệu thiếu thông tin (79), số không có trong đoạn trích (11), không có ngày đăng (4), thuật ngữ chưa thống nhất (3), nghi seeding (2).

## P3 — Ranking: benchmark 10/11, bảng swing và lệnh tái lập

**Kết quả 10/11 (80 tin, nhãn listwise mới):**

| Phương án (R/F/S) | NDCG@10 | P@5 | Tin nhãn 0 trong top 5 | Khảo sát cặp | Hối tiếc tối đa |
| --- | ---: | ---: | ---: | ---: | ---: |
| **0,70/0,15/0,15, phạt × 0,7** | **0,744** | **0,84** | **0** | 0,843 | **1,15** |
| 0,60/0,20/0,20, × 0,7 | 0,734 | 0,84 | 0 | 0,856 | 1,53 |
| Chỉ R | 0,747 | 0,80 | 0 | 0,789 | 4,65 |
| Baseline 0,40/0,30/0,30 | 0,695 | 0,77 | 1 | 0,769 | 6,09 |
| BRD V1 (không có R) | 0,614 | 0,58 | 1 | 0,528 | 22,76 |

Chênh lệch so với baseline (CI 90% bootstrap): listwise +0,049 [+0,011; +0,091]; khảo sát cặp +0,074 [+0,035; +0,109]. Phạt 0,21 khớp ước lượng khảo sát (CI 0,18–0,27). Hối tiếc tối đa ngày 12/11: runtime 0,98; 0,60/0,20/0,20 là 0,01; chỉ R 4,76; baseline 6,23; BRD V1 23,29.

**Bảng swing:**

| Thay đổi | Baseline 0,4/0,3/0,3, phạt 0,1/0,3 | Hiện hành 0,7/0,15/0,15, phạt 0,07/0,21 |
| --- | ---: | ---: |
| Tăng 1 bậc relevance | +0,133 | +0,233 |
| Tin mới 0 ngày so với 14 ngày | +0,150 | +0,075 |
| 5 nguồn so với 1 nguồn | +0,184 | +0,092 |
| Cờ quảng cáo trá hình | −0,300 (≈ 2 bậc R) | −0,210 (≈ 1 bậc R) |

Bảng đầy đủ 12 phương án ở `docs/ranking_rationale.md` mục 6.2, 6.3. Lệnh tái lập:

```powershell
make ranking-benchmark EVALUATION_ARGS="--labels listwise_2m=data/evaluation/e5_llm/listwise_20261112_071752/items.jsonl --label-penalty-scale 1.4285714285714286 --survey survey_llm=data/evaluation/survey/llm_20261110_033735/responses.csv"
```

## P4 — Chatbot: truy xuất, guardrail và phân tích lỗi

- **Truy xuất 2 tầng:** tầng tin (`rag_story_docs`, tóm tắt tiếng Việt đã kiểm chứng) và tầng chunk (chia theo đoạn, mặc định 1.000 ký tự, ko 500, zh/ja 400, không chồng lấp). BM25 k1 = 1,2, b = 0,75; RRF k = 60; tối đa 16.000 ký tự ngữ cảnh. Chỉ mục 12/11: 2.990 story doc, 3.040 chunk từ 881 bài gốc (ja 1.110, ko 858, zh 415, vi 400, en 257).
- **Guardrail:** chỉ index tin đã publish; nội dung bài trong khối `untrusted`; LLM không có công cụ; ≤ 5 lần gọi và ≤ 0,05 USD/câu, ≤ 2 USD/ngày, ≤ 300 câu/ngày; memory không lưu thông tin sức khỏe, tự xóa sau 30 ngày (OWASP LLM01, 02, 05, 07, 08, 09, 10).
- **Phân tích lỗi:** 3/23 câu trả "chưa có thông tin" dù có dữ liệu (ví dụ "Tân Trúc trợ cấp tối đa 20.000 Đài tệ"); 2/23 bị guardrail chặn (nguồn trích lời khuyên của cơ quan chức năng; số liệu không khớp); story doc trùng giữa các kỳ chiếm chỗ trong top 20; câu "Theo bạn mô hình nào đáng bỏ tiền vào nhất" không bị từ chối nhưng cũng không khuyên (`r08`).
- **Soát tay:** 4 câu trả lời (Taebaek, giảm giờ làm cho thai phụ, Miaoli, Jeonju) khớp tóm tắt tin gốc; người soát là trợ lý AI.
- **Tái lập:** `.venv/Scripts/python.exe data/evaluation/chat_eval/run_chat_eval.py`; kết quả `data/evaluation/chat_eval/summary_20261112_234429.json`.

## P5 — Bài học vận hành

| Quan sát | Nguyên nhân | Cách sửa và kết quả |
| --- | --- | --- |
| Lỗi LLM gần 50% | Sai mã chủ đề, gõ lại URL dài bị sai | Enum trong schema: 4% |
| 23/90 tóm tắt không phải tiếng Việt | Prompt nhắc một lần, trước tài liệu | Nhắc lại sau tài liệu, kiểm chữ ngoại: 0 |
| 89% tin bị gắn cờ | LLM tự gắn lý do thừa | Lý do có `kind`, nghi liên quan thì hạ R: 32% |
| Tin sức khỏe chung lên top 10 | Phạt 0,3 quá nặng, R chỉ 0,4 | Trọng số 0,7/0,15/0,15 |
| 6/7 chủ đề hiện "Tăng" sai | Đếm trùng 11 lượt chạy lại trong tuần | Chỉ đếm snapshot mới nhất mỗi tuần |
| Ở cữ bị giữ nhiều kỳ | Thiếu luồng cộng đồng, RSS chỉ giữ bài mới | Thêm nguồn chuyên mục, backfill, gate 3/4 |
| Chatbot chạy `gpt-5.4-mini` thay vì `gpt-4o-mini` | Compose không truyền `OPENAI_CHAT_*` | Thêm biến: chi phí giảm khoảng 7 lần |
| Mọi tin bị giữ | Sai tên model, HTTP 404 | Lỗi 401/403/404 dừng cả lượt |
| Lượt chạy dùng trọng số cũ | Docker image cũ | `make up` luôn build lại image |
| Chatbot không thấy 2 scope mới | Chỉ mục RAG không tự cập nhật | `make index` sau mỗi kỳ |

## P6 — Chi phí chi tiết, cấu hình và kiểm thử

| Bước (toàn bộ log) | Số lần gọi | Token vào TB | Token ra TB | Tổng chi phí | Tỷ trọng |
| --- | ---: | ---: | ---: | ---: | ---: |
| Trích xuất | 3.374 | 4.473 | 998 | 29,23 USD | 58% |
| Kiểm chứng | 2.774 | 6.191 | 226 | 15,70 USD | 31% |
| Triage | 2.602 | 1.885 | 48 | 5,32 USD | 11% |
| **Tổng** | **8.750** | 36,2 triệu | 3,95 triệu | **50,25 USD** | |

Lượt `58568a5a` 11/11 (xử lý lại toàn bộ 2 scope mới): 553 lần gọi, 3,00 USD. Dịch hiển thị: 402 chuỗi, 0,09 USD.

| Tham số | Giá trị |
| --- | --- |
| `crawler.poll_interval_minutes` | 120 |
| `prefilter.max_age_days` / `min_chars` | 42 / 200 |
| `story_merge.cosine_threshold` / `window_days` | 0,88 / 30 |
| `llm.max_calls_per_run` / `max_cost_usd_per_run` | 810 / 10 USD |
| `llm.max_stories_per_scope` / `max_repair_attempts` | 60 / 1 |
| `ranking.mmr_lambda` / `max_stories_per_dimension` | 0,7 / 3 |
| `publish_gate.min_source_streams_per_scope` / `source_stream_window_days` | 3 / 42 |
| `chatbot.story_top_k` / `chunk_top_k` | 20 / 8 |

Kiểm thử: 397 test trong 45 file, fixture và client giả, chặn socket thật; lệnh bắt buộc `make lint`, `make test`, `make config`, `make dry-run`; prompt hiện hành `source-review-v16`, `translate-vi-v2`, `chat-v2`. Domain pack: một scope là một file YAML (`queries`, `discovery_terms`, `filter_terms` 5 ngôn ngữ, `topics`, `glossary`, rubric, trọng số); thêm `thai_san` và `ho_tro_sinh_san` trong 1 ngày, chỉ sửa `config/`.

## P7 — Tài liệu tham khảo và truy vết BRD

- Järvelin & Kekäläinen (2002), NDCG. Chapelle và cộng sự (2009), ERR. McSherry & Najork (2008), đồng hạng. Sakai (2006), bootstrap cho IR. Wilson (1927), khoảng tin cậy cho tỷ lệ.
- Cormack và cộng sự (2009), RRF. Carbonell & Goldstein (1998), MMR. Li & Croft (2003), giảm theo thời gian. Dong và cộng sự (2009), phụ thuộc nguồn.
- Chen và cộng sự (2024), BGE-M3. OWASP Top 10 for LLM Applications 2025. Greshake và cộng sự (2023), prompt injection gián tiếp.
- Hastie, Tibshirani & Friedman (2009), quy tắc một sai số chuẩn. Savage (1951), minimax regret. Krippendorff (2004), α.
- Truy vết FR-01–07 ở `docs/requirements_traceability.md`. Quyết định chờ BO/DPO: D1 (scope), D2 (mẫu báo cáo), D3 (trọng số), D4 (ngưỡng chất lượng), D5 (lịch, người nhận), D6 (chi phí).
