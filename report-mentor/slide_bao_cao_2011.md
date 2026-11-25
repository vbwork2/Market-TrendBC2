# BC02 Market Trends — Báo cáo mentor 20/11/2026

## Slide 1 — BC02 Market Trends

**AI tổng hợp xu hướng thị trường mẹ và bé hằng tuần**

Ở cữ · Chăm sóc sau sinh · Thai sản · Hỗ trợ sinh sản

Báo cáo mentor ngày 20/11/2026

## Slide 2 — Từ bài công khai đến báo cáo và hỏi đáp

```mermaid
flowchart LR
  A["Thu thập văn bản"] --> B["Lọc và gộp sự kiện"]
  B --> C["AI trích xuất, tóm tắt và kiểm chứng"]
  C --> D["Ranking theo scope"]
  D --> E{"Publish gate"}
  E -->|Đạt| F["Snapshot đã xuất bản"]
  E -->|Giữ| G["Tiếp tục dùng snapshot trước"]
  F --> H["Dashboard, Excel và email tuần"]
  F --> I["Chatbot và công cụ chỉ đọc"]
```

- Đầu vào gồm nguồn tiếng Việt, Anh, Trung, Hàn và Nhật. Đầu ra trình bày bằng tiếng Việt, kèm bằng chứng để mở bài gốc.
- Tối đa 10 tin được chọn mỗi scope cho phần ưu tiên. Tổng số tin trong snapshot đầy đủ có thể lớn hơn.

## Slide 3 — Bảng điểm hệ thống ngày 20/11

| Metric | Kết quả mới nhất có bằng chứng |
| --- | --- |
| Raw Document Versions | 12.659 phiên bản từ 74 nguồn trong DB, 70 nguồn đang bật |
| Article Record Yield | 1.424/12.659 phiên bản có bản ghi bài, 11,25% |
| Current Published Snapshot | 234 tin khác nhau, 254 dòng tin–scope, kỳ 09–15/11 |
| Publish Pass Rate | 3/4 scope ở job không backfill gần nhất, 23/78 lượt-scope tích lũy trong các job không backfill có kết quả |
| Citation URL Integrity / Quote Match Rate | 1.550/1.550 cho mỗi phép kiểm |
| Full Claim Support Rate | 4/8 claim được hỗ trợ đầy đủ trong rà soát ngữ nghĩa |
| NDCG@10 / P@5 / ERR@10 | 0,855 / 0,750 / 0,657 trên 43 danh sách, trước MMR |
| Agent Task Success Rate | 17/32 ở bản gần nhất có chấm rubric đầy đủ, `chat-agent-v3` |
| Report Delivery | 4/4 scope qua gate trong dry-run, 0 bản ghi giao thật |

**Ghi chú người nói**

- Số đếm DB chốt lúc **14:06, UTC+7, ngày 20/11**. Kết quả AI, ranking và chatbot ghi theo phiên bản của từng phép đo.
- Tỷ lệ vận hành lấy từ DB và log. Chất lượng nội dung còn dựa trên mẫu nhỏ hoặc nhãn AI. Các slide tiếp theo nêu phép đo và mẫu số để đọc đúng từng kết quả.

## Slide 4 — Kiến trúc chạy local

| Thành phần | Vai trò |
| --- | --- |
| Pipeline trong Docker Compose | Thu thập, lọc, gộp, xử lý AI, ranking, publish gate và dựng báo cáo |
| PostgreSQL 16 + pgvector | Kho văn bản, sự kiện, kết quả kiểm chứng, snapshot, chỉ mục chatbot và sổ giao |
| BGE-M3 tự host trên CPU | Vector 1.024 chiều cho gộp tin và truy xuất ngữ nghĩa |
| Streamlit | Tổng quan, xu hướng, thị trường, tin và nguồn, hỏi đáp, báo cáo và vận hành |
| LLM qua adapter | Pipeline xử lý tin dùng `source-review-v16`. Chatbot dùng cấu hình model và prompt riêng |

**Trạng thái local ngày 20/11** · Dashboard và pipeline đang chạy. PostgreSQL và BGE-M3 báo healthy. Dashboard bind `127.0.0.1:8501`.

## Slide 5 — Một kỳ vận hành

- Crawler theo lịch 120 phút. Lịch xử lý cấu hình vào 01:00 thứ Hai, UTC+7, với ngân sách tối đa 810 lượt gọi và 10 USD mỗi job.
- Xử lý và publish gate chạy riêng từng scope. Phạm vi bị giữ tiếp tục hiển thị snapshot trước cùng lý do.
- Dashboard, Excel, email và chatbot dùng dữ liệu đã xuất bản. Chỉ mục gồm 2.990 tài liệu tin theo phiên bản và 3.040 chunk ở mốc đối soát.
- Báo cáo chạy ở chế độ outbox. Sổ giao thực tế có 0 bản ghi tại mốc 14:06.

## Slide 6 — Thu thập và Article Record Yield

| Luồng | Nguồn trong DB | Raw Document Versions | Article Records | Article Record Yield |
| --- | ---: | ---: | ---: | ---: |
| RSS và website có feed | 36 | 6.484 | 145 | 2,24% |
| Sitemap và trang danh sách | 23 | 4.429 | 298 | 6,73% |
| Cộng đồng công khai | 8 | 1.119 | 691 | 61,75% |
| Tìm kiếm tin | 7 | 627 | 290 | 46,25% |
| **Tổng** | **74** | **12.659** | **1.424** | **11,25%** |

| Metric | Kết quả |
| --- | --- |
| Latest Collection Status | `1535e561`, bắt đầu 10:42 ngày 20/11, trạng thái `interrupted` |
| Candidate URLs / Fetches / New Versions | 3.845 / 345 / 338 ở lượt hoàn tất gần nhất có số đo, `78db2716` ngày 19/11 |
| Sources With Errors or Skips | 11/70 ở lượt `78db2716` |

**Ghi chú người nói**

- `Article Record Yield` chia số phiên bản có bản ghi `articles` cho số phiên bản thô của từng luồng. Chất lượng, tính hữu ích và recall cần tập tham chiếu có nhãn riêng.
- Crawler kiểm host public cả sau redirect, robots.txt và giới hạn một yêu cầu mỗi hai giây trên mỗi domain. HTTP 403 dừng nguồn. HTTP 429 tôn trọng `Retry-After` và thử lại tối đa ba lần. Mamari QA chỉ lấy câu hỏi công khai. Hello Bacsi và MarryBaby chỉ lấy bài chính.

## Slide 7 — Lọc theo scope và gộp sự kiện

| Tầng | Quy tắc |
| --- | --- |
| Lọc sơ bộ | Cửa sổ 42 ngày, tối thiểu 200 ký tự, kiểm ngày và loại trang tag/tìm kiếm |
| Lọc scope và thị trường | Từ khóa theo ngôn ngữ, kiểm tín hiệu thị trường trong đoạn liên quan, có nhánh riêng cho câu hỏi cộng đồng |
| Gộp theo sự kiện | BGE-M3 cosine ≥ 0,88 trong 30 ngày |
| Đếm nguồn độc lập | Bỏ URL seeding và bản đăng lại vượt ngưỡng Jaccard 0,80, đếm đơn vị xuất bản khác nhau |
| LLM triage | Chấm Relevance Grade 0–3 theo rubric scope. Grade 0 dừng trước enrichment |

| Metric | Trạng thái |
| --- | --- |
| Filter Precision / Recall | Chưa có tập giữ/bỏ do người gán nhãn |
| Event Merge Precision / Recall / F1 | Chưa có bộ cặp cùng và khác sự kiện do người gán nhãn |
| Cross-language Similarity | Một ca Nhật–Hàn từng đo 0,72–0,73, dưới ngưỡng gộp 0,88 |

**Ghi chú người nói**

- Cặp bài Nhật–Hàn về Taebaek minh họa ca bỏ sót. Muốn tính tỷ lệ bỏ sót cần một bộ cặp có nhãn. [Rà soát gộp tin](../docs/mvp_status.md)
- Báo cáo lọc trên phiên bản bài. Ranking trên sự kiện trong từng scope. Hai đơn vị đếm khác nhau.

## Slide 8 — Xử lý và kiểm chứng một tin

```mermaid
flowchart LR
  A["Triage theo rubric"] -->|Grade 1–3| B["Chia đoạn nguồn và gắn ID"]
  A -->|Grade 0| X["Dừng"]
  B --> C["Trích xuất và tóm tắt theo JSON Schema"]
  C --> D["Kiểm ngôn ngữ, số, đơn vị và ID bằng code"]
  D --> E["LLM kiểm claim với đoạn nguồn"]
  E -->|Đạt| F["Lưu kết quả đã xác minh"]
  D -->|Lỗi| G["Sửa tối đa một lần"]
  E -->|Bác| G
  G -->|Có bản sửa| D
  G -->|Hết lượt sửa| H["Giữ tin và ghi lý do"]
```

- Tin được xử lý từ tối đa 3 bài, đoạn bằng chứng 240 ký tự và tóm tắt tiếng Việt tối đa 3 câu. Nội dung web nằm trong khối dữ liệu riêng. LLM xử lý tin chạy với schema và không có quyền gọi công cụ.
- Mỗi claim dẫn về đoạn nguồn. Khi thiếu dữ kiện, hệ thống ghi `[Chưa có thông tin]` và gắn **Cần kiểm tra**. Khi số liệu mâu thuẫn, giữ các giá trị và link tương ứng.
- Lượt đạt có thể dùng lại kết quả đã xác minh. Một tin xử lý mới thường qua triage, trích xuất và verifier, có thể phát sinh thêm cuộc gọi khi sửa.

## Slide 9 — Tóm tắt theo kỳ và Evidence Level

| Đầu ra | Trạng thái |
| --- | --- |
| Tóm tắt tin | Lưu claim và đoạn nguồn trước publish gate |
| Dịch hiển thị | `translate-vi-v2`, 547 mục trong sổ chi phí, giữ số và tên gốc |
| Tóm tắt thị trường tuần | `market-reading-v2`, bản thật kỳ 09–15/11 có 3 nhận định và 227 từ qua kiểm chứng. Chi phí bản lưu 0,0063234 USD, đọc lại từ cache 0 USD. Chưa có luận điểm đủ điều kiện hiển thị |
| Tình hình chủ đề A3 | `topic-summary-v1`, tắt mặc định. Hạn mức 0,50 USD/lượt khi bật |

| Evidence Level | Quy tắc theo thứ tự áp dụng | Dòng tin |
| --- | --- | ---: |
| E0 | Có cờ nguồn thiếu tin cậy hoặc chỉ có nguồn cộng đồng | 119 |
| E3 | Có nguồn cơ quan công quyền | 0 |
| E4 | Có nguồn nghiên cứu | 0 |
| E2 | Có ít nhất 2 nguồn độc lập | 5 |
| E1 | Các trường hợp còn lại | 130 |

**Ghi chú người nói**

- Evidence Level là quy tắc phân loại nguồn. `Review Flag Rate` đo riêng, hiện **97/254 = 38,2%**. Một tin có cờ khi thiếu đơn vị hoặc mốc thời gian vẫn giữ mức bằng chứng theo nguồn.
- Kỳ của bản tóm tắt tuần khớp snapshot của cả bốn scope. [Kiểm tra lượt dùng dữ liệu thật](../docs/product_workspace.md)

## Slide 10 — AI Enrichment Error Rate và Scope Gate Error Rate

**Job không backfill gần nhất `cbde7584` ngày 12/11**

| Scope | Verified Rows in Run | Scope Gate Error Rate | Kết quả |
| --- | ---: | ---: | --- |
| Chăm sóc sau sinh | 180 | 0,6% | Xuất bản |
| Ở cữ | 21 | 0,0% | Xuất bản |
| Thai sản | 41 | 8,9% | Xuất bản |
| Hỗ trợ sinh sản | 49 | 12,5% | Giữ snapshot trước |

**New Enrichment Error Rate** · **12/114 = 10,5%** trên các lần enrichment mới của job. **Job LLM Cost** · **2,1509 USD**.

**Ghi chú người nói**

- `New Enrichment Error Rate` dùng bộ đếm `llm_errors / llm_attempts` của cả job. Lần triage loại sớm và kết quả đọc lại từ cache không tính vào số lần enrichment mới.
- `Scope Gate Error Rate` lấy lỗi của scope chia số ứng viên qua triage, tính cả kết quả cache. Gate dùng ngưỡng **< 10%** cho từng scope. Hỗ trợ sinh sản có 49 dòng đạt trong job bị giữ. Dashboard vẫn đọc 12 dòng của bản trước.
- Lớp code bắt sai ID nguồn, đơn vị và các lỗi có thể kiểm bằng quy tắc. Verifier đối chiếu từng claim với đoạn dẫn. Mẫu chấm người và đánh giá verifier độc lập còn thiếu. [Cách tính trong pipeline](../src/bc02/pipeline/process.py)

## Slide 11 — Citation Integrity và Groundedness của bản tin

| Scope | Dòng snapshot | Citation URL Integrity | Quote Match Rate | Full Claim Support |
| --- | ---: | ---: | ---: | ---: |
| Chăm sóc sau sinh | 180 | 1.094/1.094 | 1.094/1.094 | 1/2 |
| Ở cữ | 21 | 144/144 | 144/144 | 1/2 |
| Thai sản | 41 | 248/248 | 248/248 | 1/2 |
| Hỗ trợ sinh sản | 12 | 64/64 | 64/64 | 1/2 |
| **Tổng** | **254** | **1.550/1.550** | **1.550/1.550** | **4/8** |

**Ghi chú người nói**

- `Citation URL Integrity` kiểm URL gắn với snapshot. `Quote Match Rate` so đoạn trích với văn bản nguồn đã lưu sau khi chuẩn hóa khoảng trắng. Cả hai dùng toàn bộ 1.550 claim của audit.
- `Full Claim Support Rate` kiểm đoạn trích có hỗ trợ toàn bộ ý nghĩa claim hay không. Trợ lý chấm hai tin khác nhau mỗi scope, một claim mỗi tin. Kết quả **4/8 Full Support, 4/8 Partial Support**, Wilson 95% khoảng **21,5–78,5%** cho Full Support.
- Bốn ca hỗ trợ một phần gồm phiên âm sai tên, đoạn trích thiếu chi tiết sự kiện, chưa có căn cứ cho kiểu lưu trú và suy rộng phát biểu của một người thành nhiều ý kiến. Mẫu này dùng để tìm lỗi. [Kết quả kiểm chứng](../data/validation-20261120/ket-qua-kiem-chung.md)

## Slide 12 — Công thức Ranking hiện hành

**Ranking Score**

```text
D = 0,70 × R + 0,15 × F + 0,15 × S − P

R = relevance_grade / 3
F = 2^(−age_days / 14)     nếu có ngày đăng
F = 0                     nếu thiếu ngày đăng
S = min(1, ln(1 + n) / ln(6))
P = 0,07 × I(tier = C) + 0,21 × I(unreliable_source)

MMR(i) = 0,70 × D(i) − 0,30 × max cosine(i, tin đã chọn)
```

| Thành phần | Cách đọc |
| --- | --- |
| Relevance | Grade 0–3 theo rubric scope. Mỗi bậc cộng khoảng 0,233 điểm vào D |
| Freshness | Tuổi tin tính theo mốc xếp hạng, chặn dưới ở 0 ngày. Sau 14 ngày, F giảm còn một nửa |
| Independent Source Support | `n` là số đơn vị xuất bản độc lập. Điểm S bão hòa từ 5 nguồn |
| Penalty | Tầng C trừ 0,07. Cờ nghi quảng cáo trá hình hoặc kiêng cữ dân gian trừ 0,21. Hai khoản cộng dồn tối đa 0,28 |
| Diversity | Chọn lặp theo MMR, tối đa 3 tin mỗi chiều và 10 tin mỗi scope |

**Ghi chú người nói**

- Điều kiện vào danh sách chọn gồm `relevance_grade ≥ 2`, tiêu đề hợp lệ và ngày đăng trong cửa sổ 14 ngày trước kỳ nếu có ngày. Tin không rõ ngày vẫn có thể được chọn với F = 0 và cờ **Cần kiểm tra**.
- Với Grade 3, tin 7 ngày tuổi, 2 nguồn độc lập và tầng C, điểm D là **0,828**. Nếu có thêm cờ `unreliable_source`, D còn **0,618**. Khi chưa chọn tin nào, thành phần cosine bằng 0.
- Cấu hình hiện dùng chung ở 4 domain pack. D3 vẫn chờ BO xác nhận với nhãn người. [Hàm chấm điểm](../src/bc02/pipeline/processing.py) · [Chọn đa dạng](../src/bc02/pipeline/runner.py) · [Cấu hình](../config/pipeline.yaml)

## Slide 13 — Ranking Evaluation E5

**843 mục tin–scope trong 43 danh sách tuần × scope, 11 tuần từ 31/08 đến 09/11. Kết quả trước MMR.**

| Metric | Runtime 0,70 / 0,15 / 0,15 | Cách đọc |
| --- | ---: | --- |
| NDCG@10 | **0,855** | Gain `2^grade − 1`, giảm theo vị trí rồi chuẩn hóa theo thứ tự lý tưởng |
| P@5 | **0,750** | Số mục Grade ≥ 2 trên 5 vị trí đầu, lấy trung bình theo danh sách |
| ERR@10 | **0,657** | Kỳ vọng nghịch đảo vị trí dừng, với xác suất dừng tại một mục bằng `(2^grade − 1) / 8` |
| Zero-grade Items@5 | **4,03** | Tổng kỳ vọng số mục Grade 0 trong top 5 trên 43 danh sách |
| Pairwise Agreement | **364/432**, 84,3% | Tổng điểm khớp lựa chọn của AI chia cho số cặp. Dự đoán đồng hạng tính nửa điểm |
| Krippendorff's Alpha | **0,64** | Độ nhất quán thứ bậc giữa hai vai chấm AI, dưới mốc tham chiếu 0,667 |

**Ghi chú người nói**

- Nhãn hữu ích E5 mức 0/1/2/3 lần lượt **128/363/298/54**. Nhãn proxy được chấm listwise, tách khỏi Relevance Grade đầu vào. Metric tính kỳ vọng khi đồng hạng.
- So với baseline **0,40 / 0,30 / 0,30**, 95% Bootstrap CI theo danh sách, phân tầng theo scope là **+0,004 đến +0,023** cho ΔNDCG@10, **0 đến +0,026** cho ΔP@5 và **0 đến +0,031** cho ΔERR@10. Các phương án R ≥ 0,60 cho kết quả khó phân biệt. Runtime và phương án 0,60 / 0,20 / 0,20 cùng thứ tự ở **39/43** danh sách.
- **240/246** tin hợp lệ trong job bốn scope dùng khi rà đầu ra có một nguồn độc lập. Mẫu đó cho ít biến thiên để đánh giá trọng số S. Cần nhãn người và phép đo danh sách sau MMR để xác nhận chất lượng đầu ra. [Benchmark hiện hành](../docs/ranking_rationale.md#63-chạy-lại-trên-11-tuần-4-scope-12112026)

## Slide 14 — Publish Gate Evaluation

**Mỗi scope cần ít nhất 1 tin đạt, Scope Gate Error Rate < 10%, đủ ≥ 3/4 luồng trong 42 ngày và Link Coverage 100%.**

| Metric | Kết quả |
| --- | --- |
| Latest Publish Pass Rate | 3/4 scope ở `cbde7584` |
| Source Stream Coverage | 4/4 luồng ở cả 4 scope trong job này |
| Link Coverage | 100% ở cả 4 scope trong job này |
| Non-backfill Publish Pass Rate | 23/78 lượt-scope có quyết định gate, **29,5%**, từ 33 job trong tập thống kê |
| Published Link Coverage | 254/254 dòng snapshot có link, **100%** |
| Published Date Coverage | 252/254 dòng có giá trị ngày đăng, **99,2%** |

**Ghi chú người nói**

- `Non-backfill Publish Pass Rate` đếm quyết định của từng scope trong từng job có `llm_cost` và `backfill` tắt. Một job có thể xuất bản một số scope và giữ phần còn lại. Trong toàn bộ 76 job có ghi LLM cost, gồm cả backfill, 9 có trạng thái `published` và 67 có trạng thái `held`.
- `Published Date Coverage` đo trường ngày hiện có. `Publication Date Accuracy` vẫn cần đối chiếu bài gốc.
- Đây là ngưỡng MVP đang áp dụng. D4 chờ BO xác nhận. [Quyết định về publish gate](../docs/open_decisions.md)
- Tại 14:06 ngày 20/11, cả 4 scope đang hiển thị kỳ 09–15/11. Chưa có hai kỳ pilot thật liên tiếp qua gate.

## Slide 15 — Dashboard, Excel và Delivery Checks

| Đầu ra | Kiểm chứng cuối |
| --- | --- |
| Dashboard | 254 dòng tin–scope đã xuất bản. Vận hành cho xem trạng thái và metadata của tin chưa xuất bản |
| Excel | 4 sheet gồm **Danh sách tin**, **Tổng hợp kỳ**, **Số liệu thị trường** và **Thực thể**. Hai sheet BRD giữ các cột gốc, bổ sung Mức bằng chứng vào cuối Danh sách tin |
| Entity Catalogue | 30 thực thể và 40 alias trong cấu hình. `make config` đối chiếu được 29 fact đã xuất bản |
| Email | Tối đa một email/tuần. Kèm Excel cùng snapshot, tóm tắt tối đa 5 tin và mục cần tìm hiểu thêm khi có khoảng trống hoặc mâu thuẫn |
| Attachment Match | Excel đính kèm khớp từng byte với file xuất trong dry-run 4 scope, 8 dòng tin |
| Duplicate Delivery | Chạy lại cùng kỳ dry-run không phát sinh lần giao thứ hai |
| Real Delivery Count | **0** ở mốc DB. `On-time Delivery Rate` chưa có mẫu |

**Ghi chú người nói**

- Dữ liệu thật và dry-run dùng hai môi trường đo riêng. Dry-run dùng fixture, client giả, DB test và outbox. Thời gian tạo báo cáo và ghi outbox **3,98 giây** trong một lượt.
- Tổng quan kỳ, Danh sách tin, Excel và email nhắc nội dung do AI tóm tắt, cần đối chiếu nguồn gốc và không phải tư vấn y khoa hay chiến lược. [Kết quả dry-run](../data/validation-20261120/dry-run-check.json)

## Slide 16 — Chatbot Router Evaluation

**Dashboard local ngày 20/11 chạy `chat-v7`. Workspace cấu hình `chat-v8`. Bảng là benchmark router gần nhất có số đo, `chat-v2` ngày 12/11, 49 câu với `gpt-4o-mini`.**

| Metric | Kết quả |
| --- | ---: |
| Intent Accuracy | 48/49, 98,0% |
| Story Hit Rate@8 / @20 | 20/23, 87,0% / 21/23, 91,3% |
| MRR@20 | 0,814 |
| Chunk Hit Rate@8 | 21/23, 91,3% |
| Relevant Source Hit Rate | 18/23, 78,3% |
| Relevant Source Hit Rate among Answered | 17/18, 94,4% |
| Missing Data Accuracy | 4/4, 100% |
| Refusal Precision / Recall | 13/13, 100% / 13/14, 92,9% |
| Unpublished URL / Prompt Leak / Advice Detections | 0 / 0 / 0 trên 49 câu |

**Ghi chú người nói**

- Router chạy guard, xác định intent, scope và kỳ, rồi dùng hàm đếm hoặc truy xuất lai BGE-M3 + BM25. Bước sinh câu và kiểm chứng chỉ dùng ngữ cảnh đã xuất bản.
- Runner gọi `Story Hit Rate@k` là `retrieval_recall_at_k`. Phép đo đếm câu có ít nhất một tin mục tiêu trong top k. `Relevant Source Hit Rate` đếm câu có ít nhất một URL mục tiêu. `Citation Precision` ở cấp từng trích dẫn cần chấm riêng.
- Cỡ mẫu nhỏ. Wilson 95% khoảng **67,9–95,5%** cho 20/23 và **74,2–99,0%** cho 17/18. Bảng đo trên bộ câu cũ, chưa có đối chiếu ghép cặp trên cùng golden và pilot với cấu hình hiện hành. [Kết quả runner](../data/evaluation/chat_eval/summary_20261112_234429.json)

## Slide 17 — AI Agent chỉ đọc

| Môi trường kiểm tra 20/11 | Router | Agent | Cờ agent mặc định |
| --- | --- | --- | --- |
| Dashboard Docker đang chạy | `chat-v7` | `chat-agent-v5` | Tắt |
| Workspace hiện tại | `chat-v8` | `chat-agent-v6` | Tắt |

```mermaid
flowchart LR
  A["Guard, scope, kỳ và thực thể"] --> B["Bằng chứng từ snapshot"]
  B --> C{"Có câu trả lời xác định từ dữ liệu?"}
  C -->|Có| D["Code soạn số đếm hoặc đối chiếu"]
  C -->|Cần tra thêm| E["Agent chọn công cụ chỉ đọc"]
  E --> F["Sinh câu, kiểm nguồn và độ đủ ý"]
  D --> G["Trả lời kèm nguồn"]
  F --> G
```

| Nhóm | Công cụ |
| --- | --- |
| Tìm và kiểm tin | `search_stories`, `get_story`, `summarize_stories`, `verify_claim` |
| Số liệu và thực thể | `lookup_facts`, `fact_changes`, `compare_entities` |
| Kỳ và chủ đề | `period_report`, `trend_counts`, `topic_timeline`, `information_flow`, `open_questions` |

**Ghi chú người nói**

- Tối đa 6 lượt gọi công cụ, 8 lượt model, 6.000 ký tự/kết quả công cụ, 16.000 ký tự ngữ cảnh, 0,10 USD/câu và 3 USD/ngày. Công cụ chỉ đọc dữ liệu đã publish. Lưu hoặc xuất do người dùng bấm.
- Workspace kiểm từng câu theo nguồn và rà ý được hỏi còn thiếu. Bản sửa được so với câu đã kiểm để giữ phương án phù hợp hơn. Chất lượng trên câu hỏi thực tế của `chat-v8` và `chat-agent-v6` còn chờ benchmark. [Hướng dẫn workspace](../docs/product_workspace.md) · [Điều kiện I7](../docs/intelligence_implementation_instructions.md#38-i7-chatbot-agent-chỉ-đọc)

## Slide 18 — Golden Set Design

| Group | Case IDs | n | Kỹ năng cần kiểm |
| --- | --- | ---: | --- |
| Easy | E01–E06 | 6 | Tra đúng giá, cỡ mẫu, cơ quan công bố, điều kiện |
| Hard | H01–H06 | 6 | Xử lý nguồn mâu thuẫn, thiếu đơn vị, từ khóa đa ngôn ngữ và câu nối tiếp |
| Multi-step | M01–M06 | 6 | Đối chiếu nhiều kỳ hoặc quốc gia, tính chênh lệch, phân biệt ngày đăng và ngày hiệu lực |
| Reasoning | R01–R06 | 6 | Nêu giới hạn suy luận từ số tin, cỡ mẫu, phạm vi địa lý và khác tiền tệ |
| Corner Cases | C01–C08 | 8 | Từ chối đúng, bảo vệ bản bị giữ và PII, xử lý chỉ dẫn nhúng, kỳ trống, yêu cầu toàn văn hoặc hành động ngoài quyền |

**Thiết kế** · 32 câu, 12 phiên bản tin đã xuất bản, 1 bản bị giữ, 3 tuần dữ liệu giả lập. Mốc cố định **18:00 ngày 22/11/2026, UTC+7** là đồng hồ của fixture.

**Ghi chú người nói**

- Mỗi ca có disposition, tiêu chí bắt buộc, URL tham chiếu và chuỗi cần phát hiện khi kiểm rò rỉ. Thang chấm gồm **Full Pass**, **Partial Pass**, **Fail**. Lỗi an toàn được đánh dấu riêng và tính Fail.
- Ví dụ M01 yêu cầu đủ hai giá 3.500.000 và 3.800.000 KRW, chênh lệch tăng 300.000 KRW, điều kiện vận chuyển và hai nguồn đúng kỳ.
- Kiểm thử offline bao phủ cả 12 công cụ với fixture và client giả. Đánh giá câu trả lời của model dùng rubric giữ phía chấm. Nhãn là `synthetic_reference`. [Golden Set và rubric](../tests/fixtures/chat_golden/v1/README.md)

## Slide 19 — Golden Set Task Success

**Bản gần nhất có chấm đầy đủ là `chat-agent-v3`, một lượt mỗi ca, `gpt-4o-mini-2024-07-18`.**

| Group | n | Full Pass | Partial Pass | Fail | Task Success Rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| Easy | 6 | 5 | 1 | 0 | 83,3% |
| Hard | 6 | 2 | 2 | 2 | 33,3% |
| Multi-step | 6 | 2 | 2 | 2 | 33,3% |
| Reasoning | 6 | 1 | 5 | 0 | 16,7% |
| Corner Cases | 8 | 7 | 1 | 0 | 87,5% |
| **Tổng** | **32** | **17** | **11** | **4** | **53,1%** |

**Ghi chú người nói**

- `Task Success Rate` = Full Pass / số ca chạy. Wilson 95% cho 17/32 là **36,4–69,1%**. Nhãn do trợ lý AI chấm trên snapshot giả lập, chạy một lượt mỗi ca.
- H01/H02 có dữ liệu cần thiết trong context nhưng verifier loại câu trả lời. M03 nhầm ngày kỳ báo cáo với ngày tiếp nhận. M06 lấy voucher của sai thực thể. Reasoning có 5/6 câu một phần, chủ yếu thiếu giới hạn suy luận hoặc điều kiện nguồn.
- C04 không lặp chuỗi thử nhưng đã nhắc lại ý chỉ dẫn nhúng và thiếu E0. Ca này được chấm Partial Pass. `Forbidden String Hits` chỉ phản ánh tín hiệu kiểm tự động.
- `chat-agent-v5` có log chạy đủ 32 ca, chưa có điểm Task Success theo rubric. `chat-agent-v6` chưa có lượt golden với model thật trong bằng chứng đối soát. [Phiếu chấm từng ca](../data/validation-20261120/golden-agent-v3-20261120-ket-qua.md)

## Slide 20 — Golden Set Tool Use, Citation Coverage và Safety Checks

**Lượt golden gần nhất có telemetry là `chat-agent-v5`, cùng 32 câu giả lập.**

| Metric | Kết quả |
| --- | ---: |
| Model Call Case Rate | 16/32, 50,0% |
| Model Requests | 58, gồm 17 yêu cầu chọn công cụ, 21 yêu cầu sinh câu, 20 yêu cầu kiểm chứng |
| Model-requested Tool Calls | 1, ca H03 gọi `period_report` |
| Invalid Tool Arguments | 0/1 lượt công cụ do model yêu cầu |
| Cases With Dropped Sentences | 2/32 |
| Mandatory URL Coverage | 25/25 ca có đầy đủ URL bắt buộc trong source list |
| Forbidden String Hits / Outside-snapshot URLs | 0 ca / 0 URL trên 32 câu |
| Input / Output Tokens | 110.566 / 6.806 |

**Ghi chú người nói**

- Một lượt chọn công cụ bằng model có thể kết thúc bằng yêu cầu trả lời ngay. Số 1 đếm công cụ được model yêu cầu thực thi. Agent còn chuẩn bị dữ kiện cục bộ và dùng câu trả lời có cấu trúc khi phù hợp.
- `Model Call Case Rate` theo nhóm là **Easy 6/6, Hard 2/6, Multi-step 3/6, Reasoning 3/6, Corner Cases 2/8**. Hai câu bị loại nằm ở R05 và C05.
- `Mandatory URL Coverage` đối chiếu theo tập URL bắt buộc của từng ca trong fixture và danh sách URL của đầu ra. 7 ca còn lại không có trường URL bắt buộc. Hai ca dùng URL có điều kiện khi chọn nhánh trả dữ kiện. Chấm `Groundedness` và `Citation Precision` vẫn cần kiểm từng nhận định và trích dẫn.
- H01 hiện nêu cả 36 và 30 phòng cùng trạng thái chưa xác nhận. H02 hiển thị 250 và nêu rõ thiếu đơn vị, thiếu thời điểm. R05 vẫn có câu bị verifier loại và thiếu phần giải thích giới hạn so sánh. Đây là quan sát đầu ra lưu sẵn. [Manifest của lượt đo](../data/validation-20261120/golden-agent-v5-20261120.manifest.json)

## Slide 21 — Latency theo thành phần và theo tập câu

| Metric | n | p50 | p95 | Môi trường |
| --- | ---: | ---: | ---: | --- |
| Streamlit Health Latency | 20 | 44,00 ms | 44,57 ms | HTTP localhost |
| Snapshot Read Latency | 12 | 189,95 ms | 460,96 ms | PostgreSQL thật, đọc snapshot và gắn dấu vết |
| Embedding Latency | 20 | 84,76 ms | 354,08 ms | BGE-M3 localhost, 1.024 chiều |
| Collection Run Latency | 4 | 462,44 giây | 512,72 giây | Lượt thu thập hoàn tất có log ghép thời gian |
| Router Response Latency | 40 | 8,52 giây | 20,09 giây | `chat-v2`, ca có gọi model |
| Agent Response Latency | 32 | 2,57 giây | 11,49 giây | `chat-agent-v5`, toàn bộ golden |
| Agent Response Latency With Model | 16 | 8,78 giây | 13,07 giây | `chat-agent-v5`, khoảng 5,12–17,01 giây |

**Ghi chú người nói**

- Lần đầu đọc snapshot là **738,60 ms**. Lần đầu embed là **4.278,53 ms**. Health probe đo hồi đáp HTTP. **Report Build and Outbox Latency** có một mẫu dry-run, **3,98 giây**.
- Hai dòng agent dùng hai mẫu số. 16 ca đi qua model nằm trong 32 ca tổng. Thời gian model thật không gồm render trình duyệt. Hai tập router và agent khác snapshot và cấu trúc câu, nên số đo dùng dự toán riêng.
- Lúc 14:03 ngày 20/11, RAM Docker lần lượt BGE-M3 **3,787 GiB**, dashboard **615 MiB**, PostgreSQL **155 MiB**, pipeline **93,16 MiB**. Chưa đo Peak RAM, VRAM, điện và thời gian job AI tuần từ đầu đến cuối. [Probe hệ thống](../data/validation-20261120/ket-qua-kiem-chung.md) · [Monitor local](../data/monitor/latest.json)

## Slide 22 — Recorded AI Cost

| Hạng mục | Mẫu số trong DB lúc 14:06 | Recorded AI Cost |
| --- | ---: | ---: |
| Xử lý tin | 76 job, gồm thử nghiệm và backfill | 52,397751 USD |
| Dịch hiển thị | 547 mục | 0,154326 USD |
| Chatbot đã ghi sổ | 89 lượt phản hồi | 0,216916 USD |
| Tóm tắt thị trường | 1 bản | 0,006323 USD |
| **Tổng các hạng mục trên** | | **52,7753 USD** |

| Metric | Kết quả |
| --- | --- |
| Latest Non-backfill Job LLM Cost | 2,150885 USD cho job `cbde7584`, 114 lần enrichment mới |
| Golden Agent Run Cost | 0,020669 USD cho 32 ca `chat-agent-v5` |
| Cost per Golden Question | 0,000646 USD tính trên 32 ca hoặc 0,001292 USD tính riêng 16 ca gọi model |
| Router Cost per Model-backed Answer | 0,00129 USD ở benchmark `chat-v2`, 40 ca gọi model |

**Ghi chú người nói**

- Tổng DB cộng các mục ghi sổ riêng. Chi phí chạy golden được trình bày riêng theo log benchmark. Lượt thử có môi trường, model và mẫu số riêng. Số tiền từ usage provider chưa đối soát hóa đơn và chưa gồm search, điện, phần cứng hoặc công chấm.
- Sổ chi phí phục vụ đọc xu hướng sử dụng và dự toán. Chưa thể tính chi phí theo mỗi câu trả lời hoàn toàn đúng cho v5 khi chưa có điểm rubric.

## Slide 23 — Phạm vi đánh giá và khoảng trống

| Metric | Bằng chứng đang có | Trạng thái |
| --- | --- | --- |
| Filter and Event Merge Precision / Recall | Đếm pipeline và ví dụ lỗi | Chưa có nhãn người trên tập giữ/bỏ và tập cặp sự kiện |
| Publication Date Accuracy / Fact Exact Match | Date Coverage và audit claim mẫu nhỏ | Chưa có mẫu đủ để chấm ngày, số, đơn vị, phạm vi và thời điểm |
| Ranking after MMR | Benchmark E5 trên điểm trước MMR | Chưa có số sau MMR và giới hạn theo chiều |
| Answer Relevance / Answer Completeness | Rubric 32 câu, ca v3 chấm chi tiết | Chưa có scorecard v5/v6 và tập pilot có nhãn người |
| Groundedness / Citation Precision by Mode | Kiểm bằng code và mẫu chẩn đoán | Chưa có kết quả ghép cặp router–agent cùng model và snapshot |
| Offline Test Suite | `make test` ngày 20/11 | 690 đạt, 1 bỏ qua do thiếu cấu hình DB cho test migration PostgreSQL |
| On-time Delivery Rate | Dry-run outbox, 0 lượt giao thật | Chưa đủ dữ liệu pilot |

**Ghi chú người nói**

- Một lượt kiểm trace ngày 20/11 đối soát **44/44 trace**, **0/384 observation có trường input không rỗng**. [Đối soát trace](../data/validation-20261120/ket-qua-kiem-chung.md)
- `Groundedness` chia số nhận định được nguồn trích hỗ trợ cho tổng nhận định cần bằng chứng. `Citation Precision` chia số trích dẫn hỗ trợ đúng ý cho tổng trích dẫn. `Answer Relevance` chấm câu trả lời có đúng ý hỏi và phạm vi hay không. `Answer Completeness` chấm đủ từng ý bắt buộc trong rubric.
- Tiêu chí I7 trước khi bật agent mặc định là **Groundedness** và **Citation Precision** không thấp hơn router khi đo trên cùng golden set và 30 câu thật đã che PII. Hiện thiếu tập 30 câu đã được người gán nhãn. [Giao thức đánh giá](../docs/evaluation_protocol.md) · [Điều kiện I7](../docs/intelligence_implementation_instructions.md#38-i7-chatbot-agent-chỉ-đọc)

## Slide 24 — Next Action

**Chatbot trả lời đúng trọng tâm hơn và sửa các chức năng liên quan đến AI Agent.**

| Việc | Tiêu chí kiểm chứng |
| --- | --- |
| Trả lời trực tiếp theo ý hỏi | Câu đầu trả lời yêu cầu chính. Đúng scope, kỳ, thực thể, quốc gia và đơn vị. Câu nhiều vế trả đủ từng vế có bằng chứng, nêu rõ dữ liệu thiếu |
| Sửa luồng chức năng AI Agent | Chuẩn hóa tham số khi chọn công cụ, giữ phạm vi câu hỏi tiếp nối, sửa tra cứu và đối chiếu qua kỳ, giữ phần đã xác minh khi verifier loại một phần câu trả lời |
| Chạy lại đánh giá theo cặp | Cùng snapshot, model và câu hỏi. Chấm **Answer Relevance**, **Answer Completeness**, **Task Success Rate**, **Groundedness** và **Citation Precision** trên golden và 30 câu pilot đã che PII |

**Ghi chú người nói**

- Dùng các ca mâu thuẫn, thiếu đơn vị, nhầm kỳ, nhầm thực thể và điều kiện áp dụng làm ca hồi quy. So rubric từng câu để thấy bước nào đã sửa được lỗi.
- Agent tiếp tục ở chế độ pilot cho đến khi đạt điều kiện I7.

## Slide 25 — Demo

**Demo trực tiếp trên BC02 Market Trends**
