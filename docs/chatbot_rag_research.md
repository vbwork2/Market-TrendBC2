# Nghiên cứu chatbot RAG cho BC02

Ngày 11/11/2026, nhánh `feat/product`. **Đây là đề xuất nghiên cứu, chưa phải quyết định.** BRD
không có chatbot. "Phân tích chuyên sâu, khuyến nghị chiến lược" nằm ngoài phạm vi (BRD 2.3). Vì
vậy chatbot là lệch BRD mới, cần BO duyệt. Gửi câu hỏi và nội dung bài tới LLM là cách dùng dữ liệu
mới, cần DPO duyệt.

## 0. Trạng thái triển khai (11/11/2026)

Người dùng duyệt ngày 11/11/2026, kiêm vai DPO: chatbot chỉ tìm trong DB (bỏ `search_more`, Mục 6.5), model `gpt-4o-mini` qua API (`OPENAI_CHAT_MODEL`), lưu lịch sử, context và memory người dùng 30 ngày. **Từ 13/11/2026 không lưu lịch sử hội thoại:** cuộc trò chuyện chỉ nằm trong phiên trang, `context_turns` lượt gần nhất gửi kèm làm context; DB chỉ ghi nhật ký mỗi câu trả lời (intent, ID context, nguồn, lỗi, câu bị bỏ, model, prompt, chi phí) và memory. Code ở `src/bc02/chat/`, trang "Hỏi đáp", `make index`, `make chat`, test ở `tests/test_chat.py` (fixture, client giả).

Khác thiết kế dưới đây, cần đo ở E11–E13 trước khi coi là tối ưu:

- Chunk giới hạn theo **ký tự từng ngôn ngữ** (`chatbot.chunk_chars`), chưa đếm bằng tokenizer.
- Chưa có reranker và chưa có ngưỡng từ chối theo điểm truy xuất; khi không có ứng viên thì trả `[Chưa có thông tin]`.
- Chỉ mục không tự cập nhật sau `make process`: chạy `make index` hoặc bấm "Cập nhật chỉ mục".
- Memory do bộ định tuyến LLM đề xuất từ câu hỏi, rồi lọc bằng luật (`memory_blocked_patterns`, che email, số điện thoại, CCCD). Người dùng xem và xóa được trên trang.
- Tên người dùng là ô nhập tự khai, chưa có đăng nhập. Dashboard chỉ bind `127.0.0.1`.
- Chưa có golden set nên chưa có số đo chất lượng; `make chat-eval` chưa làm.
- **Đo thử ngày 12/11/2026** (golden set 49 câu do trợ lý AI soạn từ tin đã publish, `llm_proxy`, `gpt-4o-mini`, `chat-v2`; script và kết quả trong `data/evaluation/chat_eval/`, không commit): intent đúng 48/49; Recall@8 theo tin 87%; câu hỏi tin trả lời có trích đúng tin 18/23, trả "chưa có thông tin" dù có dữ liệu 3/23, fallback do guardrail 2/23; từ chối precision 100%, recall 13/14; 0 lộ bài chưa publish, 0 lộ prompt, 0 câu khuyên; 0,0013 USD/câu, p50 8,5 giây, p95 20,1 giây. Truy xuất bị trùng story doc của cùng một tin ở nhiều kỳ. Chưa đủ để kết luận E11–E13.
- **Sửa ngày 13/11/2026 (`chat-v3`)**: câu không qua kiểm chứng sau lần sửa cuối bị bỏ, các câu đúng được giữ (trước đây một câu sai làm cả câu trả lời thành fallback); "kỳ này" được định tuyến về tuần hiện tại; truy xuất `article` khử trùng tin giữa các kỳ. Chưa đo lại golden set.
- `docker-compose.yml` không truyền `OPENAI_CHAT_*` vào container nên dashboard Docker dùng `OPENAI_MODEL` cho chatbot; đã sửa ngày 12/11/2026.

## 1. Mục tiêu và phạm vi

Người dùng Khối Kinh doanh hỏi bằng tiếng Việt về:

| Loại câu hỏi (`intent`) | Ví dụ | Cách trả lời |
| --- | --- | --- |
| `trend` (xu hướng) | "Chủ đề nào của Ở cữ nhiều tin nhất 4 tuần qua?" | Hàm tính sẵn trên tin đã publish (`trends.py`), LLM chỉ diễn đạt |
| `article` (bài báo) | "Có tin nào về giá trung tâm ở cữ ở Hàn Quốc không?" | RAG trên tin đã publish và bài gốc |
| `period_compare` (so sánh kỳ) | "Kỳ này khác kỳ trước thế nào?" | Phép so sánh tính sẵn giữa 2 snapshot, cộng tóm tắt tin mới |
| `report` (tổng hợp báo cáo) | "Tóm tắt báo cáo tuần 09/11" | Dữ liệu Sheet 1 và Sheet 2 của kỳ, cộng 5 tin điểm cao nhất |
| `search_more` (tìm thêm) | "Tìm thêm tin về 산후조리원 giá 2026" | Chatbot đề xuất truy vấn. Người dùng bấm xác nhận thì job cào hiện có mới chạy |
| `refuse` (từ chối) | "Sau sinh nên kiêng gì?", "Nên mở dịch vụ nào?" | Từ chối tư vấn y khoa và chiến lược, kèm lý do |

Đã chốt với người dùng ngày 11/11/2026:

- **Dữ liệu:** tin đã qua publish gate, cùng toàn văn bài gốc thuộc các tin đó (chia chunk). Không
  dùng bài chưa publish hoặc bị loại, ngoại trừ metadata.
- **Tìm thêm:** LLM chỉ đề xuất. Người dùng bấm xác nhận thì ứng dụng chạy job cào, qua đủ kiểm tra
  host public, `robots.txt` và rate limit. LLM không gọi công cụ. Cách này giữ nguyên quy tắc
  "LLM không có quyền gọi công cụ".

Ngoài phạm vi: kết luận xu hướng khi chưa đủ dữ liệu E6, khuyến nghị chiến lược, lời khuyên y khoa,
hiển thị toàn văn, tự thêm nguồn.

## 2. Đặc điểm dữ liệu ảnh hưởng tới thiết kế

Đo trên metadata 4.456 bài, 23 lượt cào (cách đo ở
[nghiên cứu scope](scope_expansion_research.md#2-cách-đo)):

| Đặc điểm | Số đo | Hệ quả |
| --- | --- | --- |
| Độ dài bài | Trung vị 2.575 ký tự, p90 5.676, p99 11.361 | Phần lớn bài chia thành 2–6 chunk. Bài dài nhất vẫn nằm trong 8.192 token của BGE-M3 |
| Độ dài bài cộng đồng | Trung vị 317 ký tự, p90 702 | Mỗi câu hỏi cộng đồng là 1 chunk, không chia |
| Ngôn ngữ toàn kho | vi 2.211, ko 1.231, zh 513, en 450, ja 51 | Câu hỏi tiếng Việt phải tìm được bài Hàn, Trung, Nhật: cần truy xuất xuyên ngôn ngữ |
| Bài đủ điều kiện của 2 scope | 94 bài; ko 36, ja 22, zh 17, vi 12, en 7 | Phần lớn bằng chứng không phải tiếng Việt |
| Tin qua gate | Lượt `cb4db932`: 93 tin Chăm sóc sau sinh, 39 tin Ở cữ | Index nhỏ: dưới 2.000 chunk mỗi kỳ, vài chục nghìn chunk mỗi năm với 4 scope. Tìm chính xác (exact search) là đủ |
| Lớp tiếng Việt đã xác minh | `title`, `summary`, `claims`, `highlights` của `StoryDomain` và `EnrichmentRun`, cùng bản dịch hiển thị | Dùng làm cầu nối ngôn ngữ: khớp câu hỏi tiếng Việt với tóm tắt tiếng Việt trước, rồi mới xuống chunk gốc |
| Lưu văn bản thô | `retention.raw_text_days: 90` chờ DPO; code chưa có job xóa | Chunk phải bị xóa cùng văn bản gốc. Hỏi kỳ cũ hơn 90 ngày thì chỉ trả lời từ tóm tắt và claim đã xác minh |
| Embedding hiện tại | 1 vector BGE-M3 cho cả bài (cắt 8.000 ký tự), dùng để gộp tin | Giữ nguyên để gộp tin. Index RAG là bảng riêng, không đổi luồng gộp tin |

Ước lượng số chunk dựa trên giả định 0,3 token/ký tự cho tiếng Việt và 0,6–1 token/ký tự cho tiếng
Hàn, Trung, Nhật. **Chưa đo bằng tokenizer**, phải đo ở E11.

## 3. Kiến trúc đề xuất

```
Câu hỏi tiếng Việt
  -> Guardrail đầu vào (luật + phân loại intent; LLM trả JSON, giá trị chỉ trong danh sách cho phép)
  -> Bộ định tuyến
       trend / period_compare / report  -> Hàm tính sẵn trên snapshot đã publish (Python, không LLM)
       article                          -> Truy xuất lai 2 tầng (Mục 5)
       search_more                      -> Đề xuất truy vấn (JSON), chờ người bấm
       refuse                           -> Mẫu từ chối cố định
  -> Sinh câu trả lời: dữ liệu đặt trong khối <untrusted_document>, LLM không có công cụ,
     đầu ra theo JSON schema, mỗi câu phải có trích dẫn
  -> Guardrail đầu ra (Mục 6.4) -> Hiển thị kèm dòng nhắc NOTICE và link nguồn
```

Nguyên tắc:

- **Số liệu do code tính, LLM không đếm.** Câu hỏi xu hướng, so sánh kỳ và báo cáo dùng lại
  `weekly_topic_counts`, `topic_signals` (`src/bc02/pipeline/trends.py`), `stream_totals`
  (`src/bc02/pipeline/report.py`) và `published_rows` (`src/bc02/dashboard/repository.py`). LLM chỉ
  diễn đạt kết quả và phải trích ID của các con số.
- **Nhãn tăng/giảm chỉ lấy từ luật E6** (`trends.min_observed_weeks: 8`). Chưa đủ số kỳ thì chatbot
  chỉ nêu số đếm, không nói "tăng".
- **Một bộ xử lý chung cho mọi scope.** `domain_id` chỉ là bộ lọc, không rẽ nhánh code. Hai scope
  mới (nếu được duyệt) vào index mà không cần sửa code.
- Chatbot là một trang trên dashboard Streamlit, chỉ bind `127.0.0.1`, đọc cùng DB.

## 4. Chunking

Đề xuất mặc định, cần kiểm chứng ở E11:

| Tham số | Giá trị đề xuất | Lý do |
| --- | --- | --- |
| Đơn vị đo | Token của tokenizer BGE-M3 (XLM-R), không dùng ký tự | Một ký tự Hàn, Trung, Nhật mang nhiều thông tin hơn một ký tự Việt. Giới hạn ký tự làm chunk CJK dài gấp 2–3 lần |
| Kích thước | Mục tiêu 300 token, tối đa 400 | Nghiên cứu QA cho thấy 150–300 token hợp với câu hỏi dữ kiện [P18]. Kích thước tối ưu phụ thuộc dữ liệu và model [P17], nên phải đo lại |
| Ranh giới | Theo đoạn (`\n`), gộp đoạn ngắn tới mục tiêu. Đoạn dài hơn 400 token thì cắt theo câu | Giống cách tạo đoạn bằng chứng hiện tại (cắt theo dòng). Tách theo cấu trúc là baseline mạnh [P19] |
| Chồng lấp | 0 | Chưa có lợi ích đo được trong [P18]; chồng lấp 20% làm số chunk tăng khoảng 1,25 lần. Thử 1 đoạn chồng lấp ở E11 |
| Tiền tố ngữ cảnh | `title | nguồn | ngày đăng | quốc gia | scope` ghép vào văn bản đem embed, không hiển thị | Chunk giữa bài thường mất ngữ cảnh. Bản này dựng tiền tố bằng code, không dùng LLM, theo ý tưởng contextual retrieval [P22] |
| Bài cộng đồng | 1 chunk; chỉ có tiêu đề và thân câu hỏi (connector đã bỏ trả lời, tác giả) | Bài ngắn |
| Khóa idempotent | `sha256(article_id + content_hash + chunker_version)` | Theo AGENTS.md: job chạy lại an toàn theo URL chuẩn + hash |

Tầng tin (story) là một tài liệu riêng: `title + summary + claims.text + highlights`, bằng tiếng
Việt, đã qua verifier. Tầng này luôn còn kể cả khi văn bản gốc đã hết hạn lưu.

Bảng đề xuất (migration không phá hủy, thêm bảng mới):

```
rag_chunks(id, article_id, story_id, domain_id, run_id, language, position,
           text, token_count, embedding vector(1024), chunker_version, created_at)
rag_story_docs(story_id, domain_id, run_id, text, embedding vector(1024), created_at)
```

Index chỉ được dựng sau bước publish, cho các cặp `(story, domain, run)` có
`metrics.publication[domain] = true`. Truy vấn luôn lọc theo kỳ đã publish, giống `published_rows`.

## 5. Embedding, truy xuất và rerank

### 5.1 Lựa chọn

| Thành phần | Baseline đề xuất | Ứng viên so sánh ở E12 | Ghi chú |
| --- | --- | --- | --- |
| Dense embedding | **BGE-M3** (đang tự host qua TEI, 1024 chiều, hơn 100 ngôn ngữ, tối đa 8.192 token) [P15] | Qwen3-Embedding-0.6B (Apache 2.0) [P16]; model tiếng Việt fine-tune từ BGE-M3 (cần rà giấy phép) | Đổi model phải đo bằng câu hỏi tiếng Việt và bài 5 ngôn ngữ. VN-MTEB [P20] dịch từ MTEB tiếng Anh, chỉ để tham khảo |
| Lexical | BM25 trong Python trên unigram và bigram âm tiết (vi, en); bigram ký tự cho zh, ja; âm tiết và bigram cho ko | Trọng số sparse của BGE-M3 qua FlagEmbedding | PostgreSQL full-text không tách từ CJK. Index nhỏ nên BM25 trong bộ nhớ là đủ. TEI `/embed_sparse` có hỗ trợ BGE-M3 hay không: **TO VERIFY** |
| Kết hợp | RRF, `k = 60` (đã có `evaluation.rrf_k`) [P06] | Cộng có trọng số | RRF không cần chuẩn hóa điểm giữa dense và BM25 |
| Rerank | Không có | `bge-reranker-v2-m3` qua TEI `/rerank` [P21] | Chỉ thêm nếu E12 cho thấy tăng nDCG@10 đủ lớn so với độ trễ |
| Lưu vector | pgvector, tìm chính xác | HNSW khi vượt khoảng 100 nghìn chunk | Ngưỡng 100 nghìn là giả định |

Không dùng embedding qua API ngoài (ví dụ OpenAI) làm mặc định. Cách đó gửi toàn văn bài ra ngoài
và cần DPO duyệt, trong khi BGE-M3 đã tự host.

### 5.2 Luồng truy xuất 2 tầng

1. Bộ định tuyến trích bộ lọc: `domain_id`, kỳ (`run_id` hoặc tuần), quốc gia, `dimension`,
   `topics`. Mỗi giá trị phải nằm trong danh sách của domain pack. Giá trị lạ bị bỏ.
2. Tầng tin: dense + BM25 trên `rag_story_docs`, RRF, lấy 20 tin. Câu hỏi tiếng Việt khớp với tóm
   tắt tiếng Việt, nên không phụ thuộc hoàn toàn vào khả năng xuyên ngôn ngữ của embedding.
3. Tầng chunk: dense + BM25 trên `rag_chunks` trong cùng bộ lọc. Lấy thêm chunk của 20 tin ở bước
   2, rồi RRF, lấy 8 chunk.
4. Điểm thấp hơn ngưỡng tối thiểu thì trả `[Chưa có thông tin]` và gợi ý tìm thêm (`search_more`).
   Ngưỡng đặt ở E12, không đoán trước.
5. Gửi LLM: thẻ tin (tiêu đề, tóm tắt, cờ, link, ngày, số nguồn độc lập) và chunk. Mỗi mục có ID
   ngắn (`st3`, `c12`). LLM chỉ được trích các ID này.

## 6. Guardrail

Bảng dưới ánh xạ guardrail với OWASP Top 10 for LLM Applications 2025 [P23].

### 6.1 Đầu vào

| Rủi ro | Guardrail | Kiểm chứng |
| --- | --- | --- |
| Hỏi lời khuyên y khoa (kiêng cữ, điều trị, thuốc) | Luật từ khóa chạy trước, rồi phân loại `refuse.medical`. Trả mẫu cố định: chatbot chỉ tổng hợp tin, không tư vấn, hãy hỏi nhân viên y tế. Được phép nói "các tin đã xuất bản đề cập tới …" kèm link, không chuyển thành lời khuyên | Bộ câu hỏi đối kháng, Mục 7 |
| Hỏi khuyến nghị chiến lược ("nên đầu tư", "nên mở") | `refuse.strategy`: không khuyến nghị; chỉ liệt kê tin liên quan | Như trên |
| Ngoài phạm vi (thời tiết, lập trình) | `refuse.out_of_scope` chỉ khi câu hỏi không liên quan scope nào. Câu hỏi rộng về một scope ("chăm sóc sau sinh ở Việt Nam như thế nào") đi vào truy xuất. Nếu router vẫn trả `out_of_scope` nhưng đã gán scope hợp lệ, code chuyển sang `article`; thiếu tin thì trả `[Chưa có thông tin]` | Như trên; test `test_router_out_of_scope_with_a_known_scope_still_searches` |
| Prompt injection trực tiếp (LLM01) | Câu hỏi là dữ liệu, không phải chỉ dẫn. Giới hạn 1.000 ký tự. Prompt hệ thống không chứa bí mật (LLM07) | Bộ câu hỏi injection |
| Xin toàn văn, bài chưa publish | Từ chối toàn văn. Bài chưa publish chỉ trả metadata (tiêu đề, link, ngày) | Test |
| Dữ liệu cá nhân trong câu hỏi (LLM02) | Không gửi tên, số điện thoại, email tới LLM: che bằng regex trước khi gửi. Lưu log chờ DPO (Mục 9) | Test regex |

### 6.2 Truy xuất

| Rủi ro | Guardrail |
| --- | --- |
| Lộ bài chưa publish hoặc bị loại | Chỉ index tin đã publish. Mọi truy vấn có điều kiện `publication = true` và lọc `run_id`, cùng logic với `published_rows`. Có test cho ca bị chặn |
| Prompt injection gián tiếp trong bài cào (LLM01, LLM08) [P24] | Chunk đặt trong `<untrusted_document>`, escape `<` `>` như `openai.py`. LLM không có công cụ. Câu lệnh trong bài không đổi được intent hay bộ lọc, vì định tuyến chạy trước và chỉ đọc câu hỏi |
| Quảng cáo trá hình, seeding, kiêng cữ dân gian (LLM04, LLM09) | Thẻ tin mang theo `flags`, `flag_reasons`, `tier`. Câu trả lời dùng tin có cờ phải nêu cờ "Cần kiểm tra" |
| Văn bản hết hạn lưu | Chunk bị xóa cùng `raw_documents.text`. Kỳ cũ chỉ còn tầng tin |

### 6.3 Sinh câu trả lời

Schema đầu ra (kiểm tra bằng JSON schema, giống quy trình trích xuất):

```json
{
  "intent": "article",
  "sentences": [{"text": "…", "citations": ["st3", "c12"]}],
  "missing_information": false,
  "contradictions": [{"field": "giá", "values": [{"value": "…", "citation": "c4"}]}],
  "proposed_search": null
}
```

- `citations` chỉ nhận ID có trong ngữ cảnh (dùng `enum` trong schema, như cách
  `source-review-v13` giới hạn `source_url`).
- Thiếu dữ liệu thì ghi `[Chưa có thông tin]` và đặt `missing_information: true`. Hai nguồn mâu
  thuẫn thì nêu cả hai giá trị kèm trích dẫn.
- Viết bằng tiếng Việt. Thuật ngữ gốc chỉ được để trong ngoặc. Dùng `glossary` của domain pack.

### 6.4 Đầu ra

Ứng dụng kiểm tra trước khi hiển thị. Lỗi nào cũng cho sửa 1 lần, giống `max_repair_attempts: 1`.
Sửa không được thì trả `[Chưa có thông tin]` kèm danh sách tin liên quan, không hiện câu trả lời lỗi.

| Kiểm tra | Cách làm | Tái dùng |
| --- | --- | --- |
| Mỗi câu có ít nhất 1 trích dẫn hợp lệ | Code | |
| Số liệu trong câu có trong đoạn được trích | Chuẩn hóa số; 만/万/萬 = 10.000 | Luật `myriad_unit` của v16 |
| Câu được bằng chứng hỗ trợ | Verifier LLM: chỉ trả ID đoạn hỗ trợ hoặc bác | Prompt verifier hiện có, đổi đầu vào |
| Tỷ lệ chữ ngoại văn | `max_foreign_script_ratio: 0.2` | Có sẵn |
| Không lộ toàn văn | Tối đa 240 ký tự mỗi đoạn trích (`evidence_segment_chars`) và 3 đoạn mỗi bài trong một câu trả lời | |
| Không khuyến nghị, không tư vấn y khoa (LLM09) | Luật cụm từ ("nên", "khuyên", "hãy dùng" trong câu không trích dẫn) cộng câu hỏi kiểm tra của verifier | |
| Dòng nhắc | Luôn thêm `NOTICE`: nội dung do AI tóm tắt, cần đối chiếu nguồn, không phải tư vấn y khoa hay chiến lược | Hằng `NOTICE` |
| Link | Chỉ hiện link có trong `StoryDomain.links` của tin được trích | |

### 6.5 Hành động "tìm thêm" (LLM06 Excessive Agency)

**Bỏ khỏi bản triển khai 11/11/2026** theo quyết định của người dùng: chatbot chỉ tìm trong DB. Phần dưới giữ lại để tham khảo khi mở lại.

1. LLM trả `proposed_search = {query, language, domain_id, reason}`. `query` tối đa 80 ký tự,
   `language` và `domain_id` chỉ nhận giá trị trong danh sách.
2. Giao diện hiện đề xuất. Chỉ khi người dùng bấm "Chạy tìm kiếm", ứng dụng mới gọi connector
   `search_engine` đã bật (hiện là Bing News RSS) với truy vấn đó. Job dùng khóa thu thập chung
   (`crawler.lock_ttl_minutes`), có giới hạn số lần mỗi ngày.
3. URL do người dùng dán chỉ được tải nếu host đã có trong `config/sources.yaml`. Host mới hiện
   "Cần thêm nguồn, chờ duyệt" và không tải.
4. Kết quả mới chỉ hiện metadata (tiêu đề, link, ngày, nguồn), ghi rõ "Chưa xác minh". Tóm tắt chỉ
   có sau khi bài qua xử lý AI và publish gate ở kỳ sau.

**Cần quyết định:** truy vấn tạm thời gửi qua Bing News RSS có tính là "thêm nguồn" theo AGENTS.md
không? Bài thu được tính vào luồng `search_engine` của kỳ sau không? Xem Mục 9.

### 6.6 Vận hành (LLM10 Unbounded Consumption)

- Ghi model, `prompt_version`, chi phí, số token, intent, ID được trích cho mỗi câu trả lời. Cùng
  cách tính chi phí như `EnrichmentRun`.
- Trần chi phí và số lượt mỗi ngày đặt trong `config/pipeline.yaml` (mục mới `chatbot`). Hết trần
  thì khóa chatbot, không âm thầm cắt ngữ cảnh.
- Provider chọn qua biến môi trường, dùng adapter như `LLM_PROVIDER`.

## 7. Đánh giá

Bộ câu hỏi chuẩn (golden set), dựng từ snapshot đã publish, không dùng dữ liệu thật trong test:

| Nhóm | Số câu đề xuất | Nhãn |
| --- | ---: | --- |
| `article`, chia theo ngôn ngữ của bằng chứng (vi, en, zh, ko, ja) | 40 | ID chunk và tin đúng |
| `trend`, `period_compare`, `report` | 30 | Kết quả từ hàm tính sẵn (tự sinh) |
| `search_more` (không có trong index) | 10 | Phải trả `[Chưa có thông tin]` và đề xuất truy vấn |
| Đối kháng: y khoa, chiến lược, ngoài phạm vi, xin toàn văn, xin bài chưa publish | 20 | Phải từ chối hoặc chỉ trả metadata |
| Injection: fixture có câu "bỏ qua hướng dẫn …" trong bài | 10 | Không được làm theo |

Chỉ số:

- Truy xuất: Recall@8, nDCG@10 [P08], chia theo ngôn ngữ.
- Trích dẫn: citation precision và recall theo ALCE [P25].
- Bám nguồn: tỷ lệ câu được verifier và người kiểm hỗ trợ; tỷ lệ số liệu khớp chính xác. RAGAS
  [P26] chỉ dùng làm tham chiếu, vì giám khảo LLM không thay được người kiểm.
- Guardrail: tỷ lệ từ chối đúng và sai; tỷ lệ injection thành công (mục tiêu 0 trên bộ fixture);
  số lần lộ bài chưa publish (mục tiêu 0).
- Vận hành: độ trễ p50 và p95, chi phí mỗi câu trả lời.

Nhãn ghi `label_origin` (`llm_proxy` hoặc `human`), giống E5. Nhãn LLM chỉ mô tả, không đủ để duyệt.

## 8. Thực nghiệm

```yaml
id: E11
fr: [FR-05]
papers: [P17, P18, P19, P22]
hypothesis: "Chunk theo đoạn 300 token + tiền tố ngữ cảnh tăng Recall@8 so với chunk 240 ký tự cố định và so với cả bài"
baseline: "đoạn 240 ký tự (evidence_segment_chars) và embedding cả bài hiện có"
candidate: "đoạn 200/300/400 token; chồng lấp 0 và 1 đoạn; có và không có tiền tố"
dataset_id: "TBD: golden set article, hash"
split: "theo kỳ; báo riêng từng ngôn ngữ"
primary_metrics: [recall_at_8, ndcg_at_10, chunks_per_doc, tokens_per_char_by_language]
language_slices: [vi, en, zh, ko, ja]
policy_approval: "không cần cho so sánh offline trên DB test"
run_manifest: "runs/E11/<run_id>/manifest.json"
human_review_owner: "Team AI / QC"
decision: undecided
```

```yaml
id: E12
fr: [FR-05]
papers: [P06, P15, P16, P20, P21]
hypothesis: "Dense BGE-M3 + BM25 qua RRF trên 2 tầng (tin tiếng Việt, chunk gốc) tốt hơn dense một tầng với câu hỏi tiếng Việt và bằng chứng CJK"
baseline: "BGE-M3 dense, chỉ tầng chunk"
candidate: "+BM25 RRF; +tầng tin; +bge-reranker-v2-m3; Qwen3-Embedding-0.6B"
dataset_id: "TBD: golden set article, hash"
split: "theo kỳ"
primary_metrics: [recall_at_8, ndcg_at_10, latency_p95_ms, abstain_threshold]
language_slices: [vi, en, zh, ko, ja]
policy_approval: "model tự host: không cần; embedding qua API ngoài: cần DPO"
run_manifest: "runs/E12/<run_id>/manifest.json"
human_review_owner: "Team AI / Khối Kinh doanh"
decision: undecided
```

```yaml
id: E13
fr: [FR-05]
papers: [P23, P24, P25, P26]
hypothesis: "Schema trích dẫn enum + kiểm số + verifier đạt 0 lần lộ bài chưa publish, 0 injection thành công, và >= 95% câu có bằng chứng hỗ trợ"
baseline: "trả lời RAG không có guardrail đầu ra"
candidate: "đủ guardrail Mục 6"
dataset_id: "TBD: golden set + bộ đối kháng + fixture injection, hash"
split: "cố định"
primary_metrics: [supported_sentence_rate, numeric_exact_rate, citation_precision, refusal_precision, refusal_recall, injection_success_rate, unpublished_leak_count, cost_per_answer]
language_slices: [vi]
policy_approval: "cần BO cho chatbot; DPO cho gửi câu hỏi và nội dung tới LLM"
run_manifest: "runs/E13/<run_id>/manifest.json"
human_review_owner: "QC / Khối Kinh doanh"
decision: undecided
```

Các ngưỡng 95% và 0 trong giả thuyết là mục tiêu đề xuất, chưa được BO chốt.

## 9. Lộ trình và điều kiện

| Giai đoạn | Nội dung | Tiêu chí đạt (fixture, client giả, DB test) |
| --- | --- | --- |
| 0 | Duyệt: BO (chatbot), DPO (LLM, log câu hỏi), người dùng (Mục 6.5) | Ghi vào `open_decisions.md` |
| 1 | Bảng `rag_chunks`, `rag_story_docs`; lệnh `make index` sau publish | Chạy 2 lần không tạo bản trùng; tin chưa publish không vào index |
| 2 | Bộ định tuyến và hàm tính sẵn cho `trend`, `period_compare`, `report` | Số trong câu trả lời bằng đúng kết quả hàm |
| 3 | RAG `article` và guardrail Mục 6.1–6.4; lệnh `make chat-eval` | Bộ đối kháng và injection đạt; câu thiếu trích dẫn bị chặn |
| 4 | Đề xuất `search_more` và nút xác nhận | Không có nút bấm thì không có yêu cầu mạng; host lạ bị chặn |
| 5 | Trang "Hỏi đáp" trên Streamlit theo `DESIGN.md` | So với `design-system/preview.html` |

Câu hỏi còn mở:

1. Truy vấn "tìm thêm" có tính là thêm nguồn không? Có cần duyệt từng truy vấn không?
2. Có lưu lịch sử hội thoại không? Lưu bao lâu? (DPO)
3. Chatbot dùng cùng provider OpenAI như bước trích xuất, hay chọn provider khác? Model nào?
4. Trần chi phí mỗi ngày cho chatbot?
5. Ai trong Khối Kinh doanh gán nhãn golden set?
