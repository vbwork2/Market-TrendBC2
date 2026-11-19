# Spec: BC02 thành trợ lý thông tin cá nhân

Trạng thái ngày 18/11/2026. Phase 0–1 đã triển khai, mặc định tắt. Người dùng kiêm DPO đã xác nhận cách lưu dữ liệu, hạn mức chatbot cho A4 và hạn mức LLM cho A3 trong [sổ quyết định](open_decisions.md#quyết-định-đã-chốt). Các phase sau theo [TODO](../TODO.md).

## 1. Mục tiêu

Người dùng mở BC02 và thấy ngay phần thông tin của mình: cái gì mới, cái gì đổi, câu hỏi nào đã có lời đáp, và có sẵn bản nháp cho việc sắp làm. Hệ thống gồm năm khả năng, làm theo thứ tự sau:

| # | Khả năng | Phụ thuộc | LLM mới | Đổi đầu ra chính thức |
| --- | --- | --- | --- | --- |
| A1 | Hồ sơ quan tâm cá nhân | Không | Không | Không |
| A2 | Bản tóm tắt "Có gì mới cho bạn" | A1 | Không | Không |
| A4 | Câu hỏi chờ | A1 (tùy chọn) | Dùng lại chatbot | Không |
| A5 | Chuẩn bị theo việc sắp làm | A1, A2; dùng A3 nếu có | Không | Không (Markdown local) |
| A3 | "Tình hình hiện tại" của chủ đề | Không | Có, mỗi kỳ | Không |

Số thứ tự A1–A5 giữ theo đề xuất ban đầu. Thứ tự làm là A1 → A2 → A4 → A5 → A3.

## 2. Ràng buộc chung

Áp dụng cho mọi khả năng, theo [AGENTS.md](../AGENTS.md):

- Chỉ đọc dữ liệu đã qua publish gate. Không hiện toàn văn. Không gọi công cụ cào từ dashboard hay chatbot.
- Câu do AI viết phải dẫn về tin nguồn. Thiếu thì ghi `[Chưa có thông tin]` và gắn `Cần kiểm tra`. Mâu thuẫn thì nêu đủ các giá trị kèm link. Không đưa lời khuyên y khoa hay khuyến nghị chiến lược. Câu nhập vào đi qua `guard.refusal_kind` và `guard.mask_pii`.
- Trang có nội dung AI giữ dòng nhắc `NOTICE`.
- Email vẫn tối đa một bản mỗi tuần, nội dung như cũ. Mọi phần cá nhân hóa chỉ nằm trong dashboard.
- UI chỉ thêm phần mới vào trang hiện có, giữ bố cục 13/11. Đọc `DESIGN.md` trước, dùng `design-system/tokens.css` và `design-system/dashboard.css`, so với `design-system/preview.html`.
- Không rẽ nhánh theo `domain_id`. Ngưỡng và giới hạn đặt trong `config/pipeline.yaml`, khối `assistant`, là giả định ban đầu.
- Có cờ tắt toàn bộ: `dashboard.personal_assistant: false`. Khi tắt, dashboard như hiện tại.

### Danh tính người dùng

Hiện chatbot gắn memory với tên nhập ở ô "Người dùng" (`st.session_state["chat_user"]`), không có đăng nhập. Spec dùng lại đúng tên này cho mọi dữ liệu cá nhân:

- Nếu chưa có tên, các phần cá nhân hiện một ô nhập tên dùng chung key `chat_user`, nhập ở trang nào cũng có hiệu lực cho cả phiên.
- Đây là định danh tự khai, không phải xác thực. Ghi rõ điều này trong trang Giới thiệu và tài liệu.
- Theo dõi chủ đề (`Follows`, theo workspace) giữ nguyên là dữ liệu dùng chung. Hồ sơ cá nhân là lớp riêng, không thay thế danh sách theo dõi chung.

### Nơi lưu dữ liệu

Câu hỏi chờ (A4) và tình hình chủ đề (A3) được job pipeline đọc và ghi. Container pipeline không thấy volume `dashboard_data`, nên dữ liệu cá nhân lưu ở PostgreSQL, cạnh `chat_memories`. Migration `0010_personal_assistant` chỉ thêm bảng, không phá dữ liệu cũ.

| Bảng | Cột chính | Thời hạn giữ |
| --- | --- | --- |
| `user_profiles` | `user_name` (PK), `roles` JSON, `domains` JSON, `countries` JSON, `fact_kinds` JSON, `detail` (`short`/`full`), `updated_at` | Đến khi người dùng xóa |
| `user_events` | `id`, `user_name`, `kind` (`open_topic`, `open_story`, `add_brief`, `follow`), `target`, `facets` JSON, `created_at` | `assistant.event_days` (30) |
| `user_visits` | `user_name` (PK), `previous_at`, `current_at` | Đến khi người dùng xóa |
| `watched_questions` | `id`, `user_name`, `question` (đã che PII), `context` JSON, `status`, `answer` JSON, `answer_digest`, `checked_run_id`, `created_at`, `answered_at`, `expires_at` | `assistant.watch.days` (60) |
| `topic_summaries` | `id`, `topic_id`, `domain_id`, `run_id`, `week`, `sentences` JSON, `status`, `model`, `prompt_version`, `cost`, `created_at` | Theo `retention` hiện có |
| `summary_reads` | `user_name`, `topic_id`, `summary_id`, `read_at` | Theo hồ sơ |

DPO duyệt ngày 18/11/2026 việc lưu dữ liệu gắn với tên người dùng theo thời hạn trong bảng. Từ 13/11, `chat_messages.content` để trống, nên lưu văn bản câu hỏi chờ là một loại dữ liệu mới. Trang "Hồ sơ của tôi" có nút xóa dữ liệu trợ lý cá nhân của tên đang dùng.

### Cấu hình đề xuất

```yaml
dashboard:
  personal_assistant: false        # Bật sau khi duyệt mục 2

assistant:
  roles: [Nghiên cứu, Kinh doanh, Sản phẩm]
  event_days: 30
  suggest_after_events: 5          # Số lần mở cùng scope/quốc gia/loại trước khi gợi ý sửa hồ sơ
  digest:
    max_items: 5
    min_absence_hours: 12          # Vắng ít hơn thì không hiện bản tóm tắt vắng mặt
  watch:
    max_per_user: 10
    days: 60
    max_reruns_per_run: 20
    min_retrieval_score: 0.55      # Ngưỡng lọc rẻ trước khi gọi LLM; giả định, cần đo
  summary:
    enabled: false                 # Cần duyệt chi phí LLM
    prompt_version: topic-summary-v1
    max_sentences: 6
    max_stories: 12
    max_topics_per_run: 30
    max_cost_usd_per_run: 0.50
  prep:
    max_facts: 30
    max_stories: 15
```

## 3. A1. Hồ sơ quan tâm cá nhân

**Câu chuyện:** Tôi khai một lần là tôi quan tâm giá và chính sách ở Hàn Quốc, Nhật Bản trong scope ở cữ. Sau đó mọi trang ưu tiên phần này cho tôi.

**Hành vi**

1. Thêm tab **Hồ sơ của tôi** ở cuối nhóm Theo dõi thị trường. Trang có form: vai trò (danh sách trong config, ví dụ nghiên cứu, kinh doanh, sản phẩm), scope, quốc gia, loại số liệu (khóa của `chatbot.fact_kind_terms`), mức chi tiết. Tất cả đều không bắt buộc.
2. Nếu người dùng có tên mà chưa có hồ sơ, Cập nhật của tôi hiện một thẻ ngắn "Thiết lập hồ sơ" có nút mở form. Bỏ qua được.
3. Hồ sơ được dùng để lọc và nhóm phần hiển thị, không đổi điểm xếp hạng:
   - Tin khớp hồ sơ được đưa lên nhóm "Phù hợp với bạn". Thứ tự trong nhóm giữ theo xếp hạng hệ thống.
   - Bộ lọc của Cập nhật của tôi và Số liệu thị trường lấy giá trị mặc định từ hồ sơ. Người dùng đổi được trong phiên.
   - Chatbot nhận hồ sơ như một dòng memory hệ thống ("Người dùng quan tâm: ..."), không ghi vào `chat_memories`.
4. Gợi ý từ hành vi: ghi `user_events` khi mở hồ sơ chủ đề, mở bằng chứng, thêm vào bản tổng hợp hoặc theo dõi. Khi một scope, quốc gia hay loại ngoài hồ sơ xuất hiện từ `suggest_after_events` lần trở lên trong 30 ngày, hiện gợi ý "Thêm Đài Loan vào hồ sơ?". Hồ sơ chỉ đổi khi người dùng bấm đồng ý.
5. Có nút xóa hồ sơ và toàn bộ sự kiện của tên này.

**Code**

- Mới: `src/bc02/assistant/profile.py` gồm `Profile` (pydantic), `load`, `save`, `delete_all`, `log_event`, `suggestions`, `matches(row, profile)`.
- Mới: `src/bc02/dashboard/profile.py` gồm form và thẻ thiết lập.
- Sửa: `dashboard/topics.py::render_updates` (nhóm "Phù hợp với bạn", mặc định bộ lọc), `dashboard/market.py` (mặc định bộ lọc), `chat/assistant.py::route_prompt` (thêm dòng hồ sơ vào khối memory).

**Tiêu chí đạt (fixture)**

- Hồ sơ chỉ có Hàn Quốc và giá thì tin Hàn Quốc có số liệu giá nằm trong nhóm "Phù hợp với bạn", tin khác vẫn hiện bên dưới, thứ tự xếp hạng trong nhóm không đổi.
- 5 sự kiện mở tin Đài Loan sinh đúng một gợi ý. Chưa bấm đồng ý thì hồ sơ không đổi.
- Xóa dữ liệu xong thì 3 bảng `user_profiles`, `user_events`, `user_visits` không còn dòng nào của tên đó.
- Không có tên người dùng thì trang chạy như hiện tại.

## 4. A2. Bản tóm tắt "Có gì mới cho bạn"

**Câu chuyện:** Tôi vắng 9 ngày. Mở trang lên, tôi đọc 5 dòng là biết điều gì đã đổi trong phần tôi quan tâm.

**Hành vi**

1. Ghi lượt ghé: lần đầu render Cập nhật của tôi trong một phiên Streamlit thì `previous_at` nhận giá trị `current_at` cũ, `current_at` nhận giờ hiện tại. Rerun trong cùng phiên không ghi lại.
2. Nếu `now - previous_at >= min_absence_hours`, hiện khối **Có gì mới cho bạn** ở đầu trang, trên phần Điều đáng chú ý:
   - Dòng đầu: "Bạn vắng N ngày. Từ {previous_at}: X tin mới, Y số liệu thay đổi, Z câu hỏi đã có câu trả lời."
   - Tối đa `digest.max_items` mục, lấy từ `insights.weekly_signals` trên các snapshot có `snapshot_published_at > previous_at`, lọc theo hồ sơ A1. Mỗi mục giữ nguyên độ chắc, nhóm nguồn, phần thiếu và link như tín hiệu hiện có.
   - Snapshot cũ thiếu giờ xuất bản thực tế thì so theo tuần của kỳ và ghi nhãn "Theo tuần kỳ".
3. Chưa ghé lần nào, hoặc vắng ít hơn ngưỡng, thì không hiện khối này. Phần Điều đáng chú ý giữ như cũ.
4. Nút "Đã xem" ẩn khối cho đến lượt ghé sau.
5. Không có bước LLM. Mọi câu do code ghép từ trường đã publish.

**Code**

- Mới: `src/bc02/assistant/digest.py` gồm `record_visit(engine, user, now)` và `absence_digest(rows, profile, since, config) -> Digest`.
- Sửa: `pipeline/insights.py::weekly_signals` nhận thêm tham số `since: datetime | None = None` để lọc snapshot. Mặc định giữ hành vi cũ, nên Excel và email không đổi.
- Sửa: `dashboard/topics.py::render_updates` gọi `render_digest` trước `render_signals`.

**Tiêu chí đạt (fixture)**

- Fixture hai kỳ và `previous_at` nằm giữa hai kỳ thì chỉ tín hiệu của kỳ sau xuất hiện.
- Vắng 2 giờ thì không hiện khối.
- Hồ sơ lọc mất hết tín hiệu thì hiện "Không có thay đổi trong phần bạn quan tâm", kèm link "Xem tất cả cập nhật".
- Excel và email trên cùng snapshot giống hệt trước khi thêm tham số (test hồi quy `test_signals.py`).

## 5. A4. Câu hỏi chờ

**Câu chuyện:** Chatbot chưa có giá gói ở cữ ở Đài Loan năm 2026. Tôi bấm "Báo tôi khi có", và tuần sau trang chính báo câu hỏi này đã có câu trả lời.

**Hành vi**

1. Dưới câu trả lời có `status` là `insufficient_evidence` hoặc `index_pending`, thêm nút **Báo tôi khi có thông tin**. Dưới câu trả lời `ok` có nút phụ **Theo dõi câu hỏi này**, để báo khi câu trả lời đổi.
2. Lưu câu hỏi đã che PII cùng `ChatContext` hiện tại (scope, quốc gia, chủ đề, kỳ), `answer_digest` của câu trả lời hiện có và `expires_at`. Mỗi tên tối đa `watch.max_per_user` câu.
3. Job chạy sau `chat.index.index_after_publish`, khi chỉ mục ở trạng thái `ready`:
   - Lấy các câu `waiting` chưa kiểm tra với run này, tối đa `max_reruns_per_run`.
   - Lọc rẻ: tìm trong chỉ mục (chỉ embedding, không LLM) các tin mới của run trong phạm vi câu hỏi. Không có tin nào đạt `min_retrieval_score` thì chỉ cập nhật `checked_run_id`.
   - Qua được lọc thì gọi `assistant.ask(...)` với cùng context và session hệ thống `watch-{id}`. Chi phí tính vào `max_cost_usd_per_day` của chatbot. Hết hạn mức thì dừng và để lượt sau.
   - `answer_digest` gồm các ID tin nguồn đã sắp xếp và các giá trị số liệu được dẫn. Digest khác lần trước và `status == ok` thì lưu `answer` (các câu kèm link nguồn) và chuyển sang `answered`.
4. Cập nhật của tôi có khối **Câu hỏi của bạn**: câu đã có trả lời hiện trước, có nút "Xem câu trả lời" và "Hỏi tiếp" (mở Hỏi đáp với câu hỏi và context). Câu còn chờ hiện số kỳ đã kiểm tra. Mỗi câu có nút bỏ theo dõi.
5. Trang Vận hành hiện bảng tổng hợp câu hỏi chờ theo scope, quốc gia và loại số liệu, chỉ có số đếm, không có tên người hay nội dung câu. Bảng này là tín hiệu thiếu nguồn. Thêm nguồn vẫn theo quy trình duyệt.
6. Quá `expires_at` thì chuyển sang `expired` rồi xóa theo `watch.days`.

**Code**

- Mới: `src/bc02/assistant/watch.py` gồm `watch`, `unwatch`, `pending`, `prefilter`, `answer_digest`, `recheck_after_publish(engine, config, model, embedding, run_id)`.
- Sửa: `pipeline/process.py` hoặc nơi gọi `index_after_publish` để gọi `recheck_after_publish` ngay sau đó, bắt lỗi riêng và không làm hỏng lượt publish.
- Sửa: `dashboard/chat.py` (nút dưới câu trả lời), `dashboard/topics.py::render_updates` (khối Câu hỏi của bạn), trang Vận hành (bảng số đếm).
- CLI: `bc02.cli watch-recheck` để chạy tay. Thêm target Makefile `watch-recheck`.

**Tiêu chí đạt (fixture, client giả)**

- Câu hỏi về quốc gia chưa có tin: sau run thứ nhất vẫn `waiting` và client giả không bị gọi, vì lọc rẻ chặn. Thêm tin khớp ở run thứ hai thì chuyển sang `answered`, client giả được gọi đúng một lần.
- Chạy lại cùng run không gọi lại LLM, vì `checked_run_id` đã ghi.
- Hạn mức chi phí ngày đã hết thì không gọi LLM, câu vẫn `waiting`.
- Câu hỏi y khoa hoặc chiến lược bị từ chối khi lưu, không vào bảng.
- Bảng trên trang Vận hành không có `user_name` hay nội dung câu hỏi.

## 6. A5. Chuẩn bị theo việc sắp làm

**Câu chuyện:** Thứ Năm tôi họp về chăm sóc sau sinh ở Hàn Quốc. Tôi gõ mục tiêu và nhận bản nháp có số liệu, thay đổi và khoảng trống, rồi chỉnh trong Bản tổng hợp.

**Hành vi**

1. Thêm khung **Chuẩn bị nhanh** ở đầu tab Bản tổng hợp. Khung có ô mục tiêu (tối đa 300 ký tự) và các bộ lọc scope, quốc gia, loại số liệu, khoảng ngày, mặc định lấy từ hồ sơ A1.
2. Đọc ô mục tiêu bằng code, không dùng LLM: khớp `country_aliases`, tên scope và chủ đề trong domain pack, và `fact_kind_terms` để điền sẵn bộ lọc. Người dùng sửa được trước khi tạo. Mục tiêu khớp `refusal_patterns` (ví dụ "nên đầu tư ở đâu") thì báo rằng hệ thống chỉ tổng hợp dữ kiện và không tạo bản nháp.
3. Bấm **Tạo bản nháp** thì thêm vào bản tổng hợp hiện tại (không xóa mục người dùng đã chọn) các phần:
   - Tình hình hiện tại: đoạn A3 của các chủ đề liên quan nếu đã có, không có thì dùng tối đa 5 tín hiệu từ `weekly_signals`.
   - Số liệu: `insights.fact_rows` đã lọc, tối đa `prep.max_facts`, kèm đơn vị, ngày và link.
   - Thay đổi trong kỳ: `insights.fact_changes` đã lọc.
   - Luồng tin chính: `insights.pathways` của tối đa 3 tin có nhiều nhóm nguồn nhất.
   - Khoảng trống: ô trống của `insights.coverage` theo bộ lọc, cộng số câu hỏi chờ A4 cùng phạm vi.
   - Nguồn: danh sách link.
4. Mục tiêu được ghi làm tiêu đề bản nháp. Tải Markdown như hiện tại. Không thêm đầu ra chính thức mới.

**Code**

- Mới: `src/bc02/assistant/prep.py` gồm `parse_goal(text, config) -> Filters` và `prep_sections(rows, filters, config) -> list[Section]`.
- Sửa: `dashboard/briefs.py::markdown_brief` nhận thêm danh sách phần có tiêu đề. Bản nháp cũ không có phần mới thì xuất Markdown như trước.
- Sửa: `dashboard/briefs.py::render_draft` thêm khung Chuẩn bị nhanh.

**Tiêu chí đạt (fixture)**

- "họp về ở cữ Hàn Quốc, giá và chính sách" điền đúng scope `o_cu`, quốc gia Hàn Quốc, loại `price` và `policy`.
- Bản nháp chỉ chứa tin và số liệu thỏa bộ lọc. Mỗi số liệu có link. Ô trống của ma trận hiện trong phần Khoảng trống.
- Mục tiêu khớp mẫu chiến lược không tạo bản nháp.
- Bản tổng hợp đang có 2 mục thủ công thì sau khi tạo vẫn còn đủ 2 mục đó.
- Markdown UTF-8 tải được. Kiểm tra bằng so sánh chuỗi với kết quả mong đợi.

## 7. A3. "Tình hình hiện tại" cho mỗi chủ đề

**Câu chuyện:** Mở chủ đề "Giá và gói dịch vụ", tôi đọc 5 câu là biết hiện trạng. Câu nào mới từ lần tôi đọc trước thì được đánh dấu.

Người dùng duyệt ngày 18/11/2026 mức tối đa 0,50 USD mỗi lượt xử lý cho bước LLM. Mặc định `assistant.summary.enabled: false`.

**Hành vi**

1. Sau publish, với mỗi `(domain_id, topic_id)` có tin trong snapshot mới, tối đa `max_topics_per_run`, ưu tiên chủ đề đang được theo dõi:
   - Đầu vào là khối dữ liệu, tách khỏi chỉ dẫn: tối đa `max_stories` tin mới nhất của chủ đề (ID, tiêu đề, tóm tắt, số liệu, ngày, nhóm nguồn) cộng các câu của bản tóm tắt kỳ trước.
   - Đầu ra theo JSON schema: `sentences: [{text, story_ids, flags}]`, tối đa `max_sentences`. Mỗi câu phải có ít nhất một ID nằm trong đầu vào. Thiếu thì dùng `[Chưa có thông tin]`. Mâu thuẫn thì gắn cờ `conflict` và nêu đủ giá trị.
   - Kiểm chứng: dùng lại mẫu `chat.assistant.verify` (một lượt kiểm chứng, tối đa một lần sửa). Câu không qua kiểm chứng bị bỏ. Không còn câu nào thì `status=failed` và giữ bản kỳ trước, có nhãn kỳ.
   - Lưu model, `prompt_version`, chi phí. Vượt `max_cost_usd_per_run` thì dừng các chủ đề còn lại.
2. Chạy lại an toàn: khóa `(topic_id, domain_id, run_id)` không sinh bản mới. Danh sách ID tin đầu vào không đổi thì chép bản cũ, không gọi LLM.
3. Hiển thị:
   - Đầu tab đầu tiên của hồ sơ chủ đề: đoạn "Tình hình hiện tại" có nhãn kỳ, giờ tạo, dòng `NOTICE` và link sau mỗi câu.
   - Câu có tin nguồn mới hơn lần đọc trước (theo `summary_reads`) có nhãn "Mới".
   - Thẻ chủ đề trong Cập nhật của tôi hiện câu đầu tiên.
4. Excel và email không đổi. Muốn đưa vào email cần duyệt riêng theo D2.

**Code**

- Mới: `src/bc02/assistant/summaries.py` gồm `TopicSummary` (schema), `summary_prompt`, `summarize_topics(engine, config, model, run_id)`, `latest(engine, topic_id, domain_id)`.
- Mới: `config/prompts/topic-summary-v1.md` nếu dự án để prompt trong `config/`, không thì để trong module, theo cách của chatbot.
- Sửa: chỗ gọi sau publish (cùng chỗ với A4) để gọi `summarize_topics` khi bật cờ. Thêm target Makefile `topic-summaries`.
- Sửa: `dashboard/topics.py::render_profile` và thẻ chủ đề trong `render_updates`.

**Tiêu chí đạt (client giả)**

- Client giả trả câu có `story_ids` ngoài đầu vào thì câu đó bị bỏ.
- Client giả trả JSON sai schema thì `status=failed`, hồ sơ hiện bản kỳ trước kèm nhãn kỳ.
- Chạy lại cùng run thì client giả không bị gọi thêm lần nào.
- Vượt hạn mức chi phí thì các chủ đề sau không được tóm tắt, và log ghi số chủ đề bị bỏ qua.
- `summary.enabled: false` thì không bảng nào bị ghi và UI không hiện khối.

## 8. Đo giá trị

Đo trong pilot PV-01/PV-02 ([nghiên cứu giá trị](product_value_research.md#71-pilot-giá-trị-với-người-dùng)), dùng dữ liệu thật sau khi duyệt:

| Khả năng | Chỉ số | Cách đo |
| --- | --- | --- |
| A1 | Tỷ lệ người dùng có hồ sơ; số gợi ý được chấp nhận trên số gợi ý hiện ra | `user_profiles`, `user_events` |
| A2 | Thời gian từ lúc mở trang đến khi người dùng nêu đúng 3 thay đổi chính sau khi vắng | Tác vụ pilot, so với khi tắt A2 |
| A4 | Số câu chuyển sang `answered`; trung vị số kỳ chờ; số câu chờ theo scope và quốc gia | `watched_questions` |
| A5 | Thời gian chuẩn bị một bản tổng hợp cho họp, so với làm tay | Tác vụ pilot, mục tiêu giảm 30% |
| A3 | Tỷ lệ câu qua kiểm chứng; chi phí mỗi kỳ; đánh giá đúng/sai của người đọc trên mẫu câu | `topic_summaries`, phiếu đánh giá |

## 9. TODO triển khai

Danh sách hạng mục triển khai theo giai đoạn ở [TODO.md](../TODO.md).

## 10. Ngoài phạm vi

- Đăng nhập hoặc xác thực người dùng.
- Email, thông báo đẩy hay kênh chat ngoài dashboard cho phần cá nhân.
- Đổi công thức xếp hạng chung theo hồ sơ.
- Tự thêm nguồn từ câu hỏi chờ.
- Đưa tình hình chủ đề vào Excel hoặc email.
