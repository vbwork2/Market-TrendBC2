# TODO: trợ lý thông tin và hỗ trợ quyết định

Cập nhật ngày 19/11/2026 theo [phiếu câu hỏi đã trả lời](docs/implementation_direction_questions.md). Nguồn spec:

- A1–A5: [docs/personal_assistant_spec.md](docs/personal_assistant_spec.md).
- I0–I10 (đợt 3): [docs/intelligence_implementation_instructions.md](docs/intelligence_implementation_instructions.md).

Thứ tự làm: vận hành thật → A2, mức bằng chứng, Tổng quan nhanh → A4 → A5 và bảng thực thể → A3 và đầu ra Excel/email mới → chatbot agent → gộp tin khác ngôn ngữ. Nguồn mới (Giai đoạn 9) làm song song, mỗi nguồn duyệt riêng. Đánh dấu `[x]` khi xong và ghi lệnh kiểm chứng vào PR.

Ưu tiên chatbot ngày 23/11/2026. Làm [trả lời đúng trọng tâm và đủ ý](#71-trả-lời-đúng-trọng-tâm-và-đủ-ý) trước [biểu đồ và sơ đồ trong Hỏi đáp](#72-biểu-đồ-và-sơ-đồ-trong-hỏi-đáp).

Yêu cầu bản tin ngày 23/11/2026. [Hoàn thiện bản dịch tiếng Việt cho 100% tin đã xuất bản](#giai-đoạn-11-hoàn-thiện-bản-dịch-tiếng-việt-cho-100-tin-đã-xuất-bản).

## Giai đoạn 0. Phê duyệt và nền (xong 18/11)

- [x] Xin duyệt và ghi vào `docs/open_decisions.md`: lưu dữ liệu cá nhân gắn tên tự khai (hồ sơ, sự kiện, lượt ghé, câu hỏi chờ) và thời hạn giữ.
- [x] Xin duyệt: chạy lại chatbot cho câu hỏi chờ, tính vào hạn mức chi phí chatbot.
- [x] Xin duyệt: bước LLM tóm tắt chủ đề (A3), hạn mức `max_cost_usd_per_run`.
- [x] Đọc `DESIGN.md`, `design-system/preview.html`. Kiểm tra token cho thẻ "Phù hợp với bạn", khối tóm tắt và nhãn "Mới". Dùng token hiện có và bổ sung kiểu thành phần.
- [x] Thêm `AssistantSettings` vào `src/bc02/config.py` và khối `assistant` vào `config/pipeline.yaml`. Thêm `dashboard.personal_assistant`. Test cấu hình trong `tests/test_config.py`.
- [x] Viết migration `0010_personal_assistant` cho 6 bảng ở mục 2 của spec, thêm model vào `src/bc02/db/models.py`. Test upgrade và downgrade trên SQLite và PostgreSQL test.
- [x] Tạo package `src/bc02/assistant/__init__.py`.
- [x] Hàm `current_user()` dùng chung (đọc `chat_user`), ô nhập tên dùng chung cho các trang cá nhân.
- [x] Thêm hàm xóa dữ liệu trợ lý cá nhân của một tên trong `chat.store` và lịch dọn theo thời hạn giữ.

## Giai đoạn 1. A1 Hồ sơ quan tâm (xong 18/11)

- [x] `assistant/profile.py`: `Profile`, `load`, `save`, `delete_all`, `matches`.
- [x] `assistant/profile.py`: `log_event`, `suggestions` theo `suggest_after_events`.
- [x] `dashboard/profile.py`: tab Hồ sơ của tôi, form, nút xóa dữ liệu, thẻ thiết lập.
- [x] Đăng ký tab mới trong `WORKSPACE_PAGES` ở `dashboard/app.py`, sau các tab hiện có.
- [x] `render_updates`: nhóm "Phù hợp với bạn", mặc định bộ lọc từ hồ sơ.
- [x] `render_market`: mặc định bộ lọc từ hồ sơ.
- [x] Ghi sự kiện khi mở hồ sơ chủ đề, mở bằng chứng, thêm vào bản tổng hợp, theo dõi.
- [x] `route_prompt`: thêm dòng hồ sơ vào khối memory. Tăng `chatbot.prompt_version`.
- [x] Test `tests/test_assistant_profile.py` theo tiêu chí mục 3 của spec.

[Lệnh và kết quả kiểm chứng Phase 0–1](docs/product_workspace.md#kiểm-chứng-phase-01-ngày-18112026)

## Giai đoạn 2. I0 Vận hành thật

- [x] Bật service `pipeline` (19/11/2026, build bằng `docker build` vì `compose --build` lỗi bake).
- [x] Makefile: target `build` chạy `docker build` cho `project-dashboard` và `project-pipeline`; `up`, `up-full` dùng `compose up -d --no-build`. Đã ghi vào README.
- [ ] Theo dõi kỳ 23/11 và 30/11 qua publish gate cho 4 scope; ghi lượt, gate, chi phí vào [bảng theo dõi pilot](docs/mvp_status.md#theo-dõi-hai-kỳ-pilot). Cả hai kỳ chưa đến ngày chạy.
- [x] Tạo mẫu `data/pilot/journal_template.md` cho nhật ký tự ghi hằng tuần (không commit).

## Giai đoạn 3. A2, mức bằng chứng, Tổng quan nhanh

- [x] `assistant/digest.py`: `record_visit`, chỉ ghi một lần mỗi phiên cho tên đang dùng.
- [x] `insights.weekly_signals`: tham số `since`, mặc định giữ hành vi cũ.
- [x] `assistant/digest.py`: `absence_digest` (đếm, lọc hồ sơ, nhãn "Theo tuần kỳ"); hàm đếm tách khỏi render và dùng chung cho hai trang.
- [x] `dashboard/topics.py` gọi `render_digest` trước `render_signals`, có nút "Đã xem".
- [x] Test `tests/test_assistant_digest.py` và hồi quy Excel/email trong `tests/test_signals.py`.
- [x] I2: `evidence_level()` trong `pipeline/insights.py` gán mức từ vai trò nguồn trong `config/discourse.yaml`. Nhãn là hằng trong code theo [đặc tả I2](docs/intelligence_implementation_instructions.md#33-i2-mức-bằng-chứng).
- [x] I2: hiện nhãn và lý do trên Điều đáng chú ý, thẻ tin, hồ sơ chủ đề, Số liệu thị trường và trích dẫn chatbot. Áp dụng quy định I2 về cấu hình hiển thị.
- [x] I2: `tests/test_evidence_level.py` (mỗi mức, ca E0 ưu tiên, ca thiếu nguồn).
- [x] I3: `dashboard/overview.py` trang "Tổng quan nhanh" gồm Số liệu tuần, Từ lần trước bạn xem, Điều đáng chú ý và Đang được nhắc nhiều. Tóm tắt thị trường tuần qua thuộc I6, xem Giai đoạn 6.
- [x] I3: `dashboard.start_page`, `hot_window_days`, `hot_limit` trong config; đăng ký trang trong `WORKSPACE_PAGES`.
- [x] I3: AppTest trang mặc định, `start_page: about`, thứ tự "Đang được nhắc nhiều", có `NOTICE`.

[Sử dụng và kiểm chứng giai đoạn 2–3](docs/product_workspace.md#giai-đoạn-23-tổng-quan-nhanh-và-cập-nhật-khi-vắng).

## Giai đoạn 4. A4 Câu hỏi chờ

- [x] `assistant/watch.py`: `watch` (có kiểm tra từ chối và che PII), `unwatch`, `pending`, giới hạn mỗi người.
- [x] `assistant/watch.py`: `answer_digest`, `prefilter` chỉ dùng embedding.
- [x] `assistant/watch.py`: `recheck_after_publish` có hạn mức chi phí, `checked_run_id`, hết hạn.
- [x] Gọi `recheck_after_publish` sau `index_after_publish`, bắt lỗi riêng.
- [x] `dashboard/chat.py`: nút "Báo tôi khi có thông tin" và "Theo dõi câu hỏi này".
- [x] `render_updates`: khối Câu hỏi của bạn, có Xem câu trả lời, Hỏi tiếp, Bỏ theo dõi.
- [x] Trang Vận hành: bảng số câu chờ theo scope, quốc gia, loại.
- [x] CLI `watch-recheck` và target Makefile.
- [x] Test `tests/test_assistant_watch.py` theo tiêu chí mục 5 của spec, dùng client giả đếm số lần gọi.

## Giai đoạn 5. A5 Chuẩn bị nhanh và bảng thực thể

- [x] `config/entities.yaml` từ 30 tên khởi đầu ở [phiếu vòng 2](docs/implementation_direction_questions.md#câu-12-30-thực-thể-đề-xuất-bạn-duyệt) (`version`, `exclude`, `entities` có `id`, `name`, `kind`, `country`, `aliases`); danh sách sửa được bất cứ lúc nào.
- [x] Validate trong `bc02.cli config`, kèm số thực thể, alias và số `facts` khớp trên kho hiện tại.
- [x] Map thực thể lúc đọc (không ghi vào `enrichment_runs`, không vào chữ ký cache).
- [x] `entity_suggestions`: ứng viên chưa khớp (≥ 2 tin trong 42 ngày) và gợi ý alias bằng cosine BGE-M3; cấu hình `entities.suggest_min_stories`, `suggest_window_days`, `alias_cosine`.
- [x] CLI `entity-suggest` và target Makefile; bảng "Gợi ý thực thể" ở trang Vận hành. Không tự ghi file cấu hình.
- [x] `pipeline/entities.py`: `load_entities`, `canonical` (bỏ dấu, chữ thường, ưu tiên cùng quốc gia).
- [x] `fact_changes` so khớp theo id thực thể khi có; giữ khóa chuỗi cũ khi không khớp.
- [x] Bộ lọc "Thực thể" và cột "Thực thể chuẩn" ở trang Số liệu thị trường.
- [x] Test `tests/test_entities.py`.
- [x] `assistant/prep.py`: `parse_goal` khớp quốc gia, scope, chủ đề, loại số liệu, thực thể, mẫu từ chối.
- [x] `assistant/prep.py`: `prep_sections` dùng `fact_rows`, `fact_changes`, `pathways`, `coverage`, câu hỏi chờ, thực thể liên quan, tình hình chủ đề nếu có.
- [x] `briefs.markdown_brief`: nhận phần có tiêu đề, giữ đầu ra cũ khi không có phần mới.
- [x] `briefs.render_draft`: khung Chuẩn bị nhanh, giữ các mục đã chọn.
- [x] Test `tests/test_assistant_prep.py` theo tiêu chí mục 6 của spec.

[Sử dụng và kiểm chứng giai đoạn 4–5](docs/product_workspace.md#giai-đoạn-45-câu-hỏi-chờ-thực-thể-và-chuẩn-bị-nhanh).

## Giai đoạn 6. A3 Tình hình chủ đề và đầu ra Excel/email mới

- [x] `assistant/summaries.py`: schema, prompt (dữ liệu tách thành khối), `prompt_version`.
- [x] `summarize_topics`: chọn chủ đề, chạy lại an toàn, kiểm chứng, hạn mức chi phí, lưu model và chi phí.
- [x] Gọi sau publish khi `summary.enabled`. Target Makefile `topic-summaries`.
- [x] `render_profile`: khối Tình hình hiện tại, nhãn "Mới" theo `summary_reads`, ghi lượt đọc.
- [x] Thẻ chủ đề trong `render_updates`: câu đầu tiên.
- [x] Test `tests/test_assistant_summaries.py` theo tiêu chí mục 7 của spec.
- [x] Migration `0011_market_summaries` (chỉ thêm bảng) và model.
- [x] `assistant/market_summary.py`: Diễn biến, Xu hướng (số do code tính), Nội dung nổi bật; verifier; luật bỏ câu khuyến nghị; `delivery.market_summary` (`max_cost_usd_per_run: 0.30`).
- [x] Hiện Tóm tắt thị trường tuần qua trên Tổng quan nhanh khi đã có bản của kỳ.
- [x] Hàm `open_questions` dùng chung cho mục "Nên tìm hiểu thêm" và công cụ chatbot.
- [x] Excel: cột cuối "Mức bằng chứng" ở sheet 1; khối Tóm tắt thị trường và Tình hình chủ đề ở sheet 2; cột "Thực thể chuẩn", "Mức bằng chứng" ở sheet 3; sheet 4 "Thực thể".
- [x] Email: thứ tự dòng nhắc → Tóm tắt thị trường → Điều đáng chú ý → 5 tin điểm cao → Tình hình chủ đề → Nên tìm hiểu thêm → số tin; cờ `delivery.extra_sections`.
- [x] Mở rộng `tests/test_signals.py` theo mục 3.7 của instruction; `make dry-run` ra Excel 4 sheet và email trong outbox.

## Giai đoạn 7. Chatbot agent chỉ đọc

- [x] `chat/tools.py`: 12 công cụ chỉ đọc theo mục 3.8 của instruction (`search_stories`, `get_story`, `period_report`, `verify_claim`, `summarize_stories`, `lookup_facts`, `fact_changes`, `compare_entities`, `topic_timeline`, `information_flow`, `trend_counts`, `open_questions`).
- [x] Adapter OpenAI: hỗ trợ function tools trong Responses API cho riêng chatbot; pipeline xử lý tin vẫn gửi `tools: []`.
- [x] Vòng agent nối từ `chat/assistant.py` vào `chat/agent.py`, kiểm tên công cụ, tham số, hạn mức và các câu có trích dẫn.
- [x] Config `chatbot.agent` có `enabled`, `max_tool_calls: 6`, `max_tool_chars` và prompt `chat-agent-v3`. Hạn mức chatbot gồm `max_calls_per_answer: 8`, `max_cost_usd_per_answer: 0.10` và `max_cost_usd_per_day: 3`.
- [x] Nhật ký trả lời ghi danh sách công cụ đã gọi, số lần, chi phí.
- [x] Test `tests/test_chat_agent.py` theo mục 3.8 (công cụ lạ, vượt trần, prompt injection, không ghi DB).

[Sử dụng, rollback và kiểm chứng giai đoạn 6–7](docs/product_workspace.md#giai-đoạn-67-tóm-tắt-theo-kỳ-và-chatbot-agent).

### 7.1 Trả lời đúng trọng tâm và đủ ý

Nghiên cứu ngày 23/11/2026. Mục A–D đã triển khai phần được duyệt. Mục E đã đo và rà theo rubric trên golden, còn điều kiện nghiệm thu bên dưới. Các phiên bản cấu hình là router `chat-v11`, agent `chat-agent-v9` và plan `plan-v6.1`. Hai cờ `chatbot.agent.enabled` và `chatbot.plan.enabled` đều là `false`. [Rà lại 7.1](docs/product_workspace.md#đo-lặp-plan-v5-và-plan-v6-ngày-24112026)

#### Khoảng trống trong harness hiện tại (rà code 23/11/2026)

1. Router gán một `intent` cho cả câu ([Route](src/bc02/chat/assistant.py#L116)). Câu ghép hiện chỉ được xử lý qua nhánh `named_matches` hoặc `STORY_COUNT` ([assistant.py:1308](src/bc02/chat/assistant.py#L1308)). Agent chỉ có một câu nhắc chung "Identify each requested result…" ([agent.py:251](src/bc02/chat/agent.py#L251)). Không có danh sách phần cần trả lời dạng cấu trúc để truy xuất, viết và kiểm theo đó.
2. Bước kiểm đủ ý chỉ dựa vào `missing_parts`, một danh sách chuỗi tự do do verifier sinh sau khi đã viết ([verify_coverage](src/bc02/chat/assistant.py#L706)). Vì không có ID phần, lượt sửa và lượt tra bổ sung không biết phần nào đã xong. Người dùng chỉ thấy câu chung "Còn phần chưa đủ bằng chứng" ([agent.py:497](src/bc02/chat/agent.py#L497), [assistant.py:1454](src/bc02/chat/assistant.py#L1454)).
3. Công cụ cắt kết quả mà không báo tổng: `search_stories` 8, `get_story` 4, `topic_timeline` 8, `fact_changes` 12, `period_report` 5 tin mỗi scope. `encode_records` bỏ record khi vượt `max_tool_chars` và chỉ trả cờ `truncated` ([agent.py:101](src/bc02/chat/agent.py#L101)). Câu "liệt kê tất cả" vì vậy dễ thiếu mà model không biết.
4. Kết quả rỗng không kèm lý do. Hệ thống không phân biệt kỳ chưa có snapshot, kỳ đã xuất bản nhưng có 0 tin khớp, và trường hợp bộ lọc quốc gia hoặc thực thể loại hết dữ liệu.
5. Số tin theo quốc gia trong `period_report` chỉ có dạng câu văn (`breakdown` trong [facts.py](src/bc02/chat/facts.py#L26)), không có trường số. Vì thế không kiểm được từng nhóm và không dựng được biểu đồ.
6. Câu nối tiếp dựa vào regex (`RELATIVE_FOLLOW_UP`, `previous_question`) và lịch sử dạng chữ, mỗi lượt cắt còn 1.000 ký tự. Lượt trước không giữ lại phạm vi đã giải, các phần đã trả lời hay dữ liệu đã kiểm. Câu như "còn Nhật thì sao?" hoặc "vẽ thành biểu đồ" vì vậy phải tra lại từ đầu.
7. Hệ thống chỉ hỏi lại trong một trường hợp: lượt trước có nhiều mốc và người dùng hỏi "còn kỳ trước?".
8. `compose` nối câu theo thứ tự model trả và không nhóm theo phần. Bảng số liệu luôn nằm trong expander, kể cả khi người dùng yêu cầu bảng.

#### A. Kế hoạch câu hỏi (question plan)

Triển khai ngày 24/11/2026 sau cờ `chatbot.plan.enabled` (mặc định `false`). [Cách làm, chỗ khác kế hoạch và kết quả đo](docs/product_workspace.md#mục-71-a-tách-câu-hỏi-ghép-ngày-24112026).

- [x] Tạo [chat/plan.py](src/bc02/chat/plan.py), schema `PlanPart` gồm `label`, `kind` thuộc {`count`, `breakdown`, `fact`, `compare`, `change`, `timeline`, `source_order`, `verify`, `summary`, `list`}, `domain_ids`, `weeks`, `countries`, `entities` và `format` thuộc {`text`, `table`, `chart`, `diagram`}. ID `p1`, `p2`… do code đánh theo thứ tự. Các trường `ambiguities`, `follow_up` chuyển sang mục D, còn `required` và luật không có số trong nhãn chuyển sang mục B, vì chỉ các mục đó dùng tới.
- [x] Code tách câu tại dấu câu, dấu phẩy và từ nối ("và", "rồi", "sau đó", "đồng thời", "kèm"). Mệnh đề không có yêu cầu riêng được gộp vào phần trước. Tên scope và chủ đề có chữ "và" được giữ nguyên. `count` và `breakdown` liền nhau được gộp làm một, vì một dòng số tin đã có số theo quốc gia. Câu có dưới 2 phần chạy như cũ. Router chỉ xin thêm `parts` trong lượt `chat_route` hiện có khi code đã tách được từ 2 phần, và dùng phần LLM khi sau bước lọc vẫn còn từ 2 phần. Agent dùng phần do code tách, không thêm lượt `chat_plan`, nên số lượt gọi model không đổi.
- [x] Ánh xạ mỗi `kind` sang công cụ chỉ đọc qua `part_records`. Bằng chứng ban đầu của từng phần được xếp xen kẽ (`interleave`) trước khi mã hóa trong `max_context_chars`, để phần nào cũng có record đầu tiên trong context. Cách này thay cho mức sàn ký tự mỗi phần, nên không thêm tham số cấu hình.
- [x] Router và agent đưa khối `<plan>` vào lượt tra công cụ, prompt viết và prompt kiểm đủ ý. Câu có plan nhiều phần bỏ qua nhánh trả nhanh `readout`, vì nhánh này chỉ dựng câu cho một loại kết quả.
- [x] Phiên bản prompt ghi `<prompt_version>+plan-v1` khi bật cờ (`answer_version`), thay cho việc tăng `chat-v11`/`chat-agent-v9`, để bật/tắt cờ trên cùng bản code vẫn phân biệt được prompt. Log ghi `plan_parts`, `plan_source`. `covered_part_count` chờ mục B. Không ghi nội dung câu hỏi.
- [x] Test [tests/test_chat_plan.py](tests/test_chat_plan.py): tách câu trên golden, lọc tham số và che PII, bằng chứng theo phần, xen kẽ, agent không thêm lượt gọi, router dùng phần LLM đã lọc, câu một phần và cờ tắt giữ luồng cũ.
- [x] Đo ghép cặp `--plan off` và `--plan on` trên golden v1 bằng model thật, ABBA cho router và agent, ngày 24/11/2026. Với 5 câu nhiều phần, p95 tăng 18,7 → 24,1 s (router) và 27,7 → 32,1 s (agent). Chỉ số URL nguồn kỳ vọng có mặt không tăng. Giữ cờ tắt. [Bảng số đo](docs/product_workspace.md#mục-71-a-tách-câu-hỏi-ghép-ngày-24112026)
- [ ] Trước khi bật cờ: chấm đúng trọng tâm và đủ ý theo mục E trên 5 câu nhiều phần. Chỉ giữ plan nếu độ đủ ý tăng đủ để bù độ trễ, và cần người dùng chốt ngưỡng p95. Hướng giảm độ trễ đáng thử: rút gọn khối `<plan>` trong prompt viết và prompt kiểm, chỉ đưa vào verifier, hoặc giới hạn số record mỗi phần.

#### B. Viết và kiểm theo từng phần

Triển khai ngày 24/11/2026, chỉ chạy khi `chatbot.plan.enabled` bật và câu có từ 2 phần. [Cách làm và kiểm chứng](docs/product_workspace.md#mục-71-b-và-c-ngày-24112026).

**Đo ngày 24/11/2026: chưa bật được.** Ở lượt đo đầu với plan-v2, `gpt-4o-mini` để phần lớn nội dung trong câu dẫn và không gắn `part_ids`. Code vì thế đánh thiếu cả những phần đã được trả lời. Plan-v3 thêm hai việc dưới đây. Đo lại ghép cặp trên cùng bản code: dòng thiếu báo nhầm giảm từ 16 dòng trong 10 câu trả lời (plan-v2, 1 lượt × 2 chế độ) còn 8 dòng trong 20 câu trả lời. Dù vậy, 8/20 câu nhiều phần vẫn có dòng "[Chưa có thông tin]" sai, và p95 tăng 21% (agent) và 13% (router). Lượt sửa thứ hai (chỉ in dòng thiếu khi công cụ trả rỗng) xem mục dưới. [Bảng số đo](docs/product_workspace.md#mục-71-b-và-c-ngày-24112026)

- [x] Gán câu vào phần (plan-v3). Câu tính cho một phần khi writer gắn ID phần đó, hoặc khi câu trích record của phần (`plan.answering`). Nếu không câu nào khớp, chỉ verifier (đã đọc các câu qua kiểm) được báo phần là `covered` hoặc `partial`. Writer chỉ hạ được mức. Đây là điểm đổi so với luật ban đầu "mỗi phần bắt buộc có ít nhất một câu gắn ID". Rủi ro: một câu trích record dùng chung cho hai phần, ví dụ cùng bản ghi giá ở phần `fact` và phần `compare`, làm cả hai phần được tính là đã trả lời. Câu dẫn (tối đa 2 câu chưa gắn ID) giữ ở đầu, các câu khác chuyển vào phần mà chúng trích record. `gap` của model phải bằng tiếng Việt, nếu không thì bị bỏ. Lý do do code sinh hiển thị nguyên văn.
- [x] Không tách câu tại dấu phẩy giữa hai chữ số ("3,8 triệu"), và bỏ từ nối ở đầu nhãn (", rồi cho biết…").
- [x] Ở lượt sửa thứ hai, giới hạn dòng "[Chưa có thông tin]" vào phần có `empty_reason` do công cụ trả về. Đo ngày 24/11/2026: dòng báo nhầm giảm từ 8/20 còn 2/20, cả hai đều ở router R05. Có 5/20 câu trả lời bỏ sót một phần mà không báo gì: M01 "phí vận chuyển", M05 dòng thời gian hoặc Suối Nhỏ. p95 tắt → bật: agent 26,5 → 35,4 s, router 17,9 → 26,2 s.
- [x] Bỏ dòng "[Chưa có thông tin]" khi công cụ trả `no_match`. Ví dụ R05 "kết luận đắt hơn": `verify_claim` không khớp, trong khi context đã có ghi chú "chưa đủ căn cứ xếp".
- [x] Báo phần bắt buộc bị bỏ sót bằng câu "**{nhãn}**: Câu trả lời chưa nêu phần này. Cần kiểm tra." khi chưa có lý do đủ để hiện "[Chưa có thông tin]". Áp dụng cả khi phần có trạng thái `partial` nhưng không có đoạn trả lời riêng hoặc bảng.
- [x] Đo lại ghép cặp sau hai sửa đổi. Ngưỡng chấp nhận p95 vẫn chờ chốt ở mục E.

- [x] `PlanPart` thêm `required`. `Sentence` thêm `part_ids`, giới hạn trong ID của plan bằng `Literal`, theo cách `scoped_answer` đang làm với citation. `Answer` thêm `part_status[]` gồm `part_id`, `status` (`covered`, `partial` hoặc `no_data`) và `gap`. Code cắt `gap` còn 120 ký tự, bỏ số không có trong câu hỏi và che PII, thay cho ràng buộc độ dài trong schema. Câu không có plan giữ schema cũ.
- [x] `verify_coverage` trả `parts[]` theo ID. Trong thời gian chuyển, giữ `missing_parts` để so sánh (`missing_part_count` và `incomplete_part_count` cùng có trong log). `part_states` xác định độ đầy đủ từ bảng do code dựng, câu đã qua verifier, trích dẫn và đánh giá theo phần của verifier. Phần bắt buộc bị bỏ sót hiện thông báo theo hai quy tắc trên.
- [x] Lượt tra bổ sung chỉ nhắm vào phần `partial` hoặc `no_data`, gửi ID, nhãn và trạng thái của từng phần. `tools.call_key` chuẩn hóa tên công cụ và tham số (bỏ dấu, chữ thường, sắp thứ tự danh sách). Agent trả "Repeated call" cho lượt gọi trùng khóa, kể cả lượt đã tra sẵn cho plan, và ghi `repeated_calls`.
- [x] `compose`: 1–2 câu đầu trả lời thẳng câu hỏi chính. Khi có từ 2 phần trở lên, mỗi phần là một đoạn có nhãn đậm lấy từ plan (đã che PII, giới hạn độ dài, escape Markdown). Phần thiếu có lý do từ công cụ được hiện "{nhãn phần}: [Chưa có thông tin], {lý do}. Cần kiểm tra." nếu mã lý do khác `no_match`. Số chỉ xuất hiện trong câu đã qua verifier: nhãn và `gap` bỏ mọi số không có trong câu hỏi.
- [x] Khi `format=table`, code dựng bảng ngay trong câu trả lời từ record của `compare_entities`, `lookup_facts` hoặc `fact_changes`. Ô thiếu ghi `MISSING_CELL`, mỗi dòng giữ đơn vị và kỳ riêng, cột "Nguồn" trỏ số trích dẫn. Bảng phụ `cited_facts` lọc theo mục 7.3. Tới `plan-v4`, nhánh này chỉ chạy cho plan từ hai phần.
- [x] `plan-v5` thêm nhánh dựng trực tiếp cho M01, M02, R01, R05 và C04. Chỉ dùng khi nhận dạng được yêu cầu và record đã xuất bản đủ để dựng kết quả. M02 dùng lại `compare_entities` và `part_table` ngay cả khi chỉ có một phần. [Điều kiện và cách kiểm](docs/product_workspace.md#rà-lại-mục-71-ngày-24112026)

#### C. Công cụ báo đủ và báo lý do khi rỗng

Triển khai ngày 24/11/2026, áp dụng cho cả router và agent, không phụ thuộc cờ plan.

- [x] Mọi công cụ trả thêm `total`, `returned` và `omitted` (`tools.Found` mang tổng trước khi cắt; envelope tính lại sau giới hạn ký tự). Kết quả bị cắt có thêm ghi chú trích dẫn được "đang hiện n trên N", và prompt trả lời yêu cầu ghi câu này. Câu "liệt kê tất cả" dùng danh sách do code dựng từ toàn bộ dòng khớp (`tools.full_listing`), nối sau câu trả lời, không phụ thuộc giới hạn context.
- [x] Thêm `empty_reason` với mã cố định: `no_snapshot_for_week`, `no_rows_after_filter` (kèm tên trường gây rỗng: `country`, `kind` hoặc `entity`), `no_match`, `unknown_entity`. Phân biệt kỳ đã xuất bản có 0 tin với kỳ chưa có snapshot. Tên ngắn khớp nhiều thực thể được báo là `no_rows_after_filter`/`entity`, không phải `unknown_entity`. Không nêu lý do publish gate giữ kỳ và không lộ nội dung bị giữ (ca C03). Tuần đã xuất bản nhưng nằm ngoài lát dữ liệu của câu hỏi được báo là `no_rows_after_filter`/`week`, không phải `no_snapshot_for_week` (`PublishedCorpus.periods` mang mọi cặp scope–tuần đã xuất bản tới mốc đang xem).
- [x] `period_report` thêm record số (`facts.report_counts`) gồm `total`, `by_country`, `by_topic` bên cạnh câu văn. Test kiểm tổng `by_country` bằng tổng số tin của scope. Một tin có thể thuộc nhiều chủ đề nên `by_topic` không cộng thành `total`. Mục 7.2 dùng chung trường này.
- [x] Viết lại `DESCRIPTIONS` theo dạng "dùng khi / không dùng khi" kèm một ví dụ tham số ngắn; test kiểm ví dụ là tham số hợp lệ. Đo trên golden ngày 24/11/2026 (agent, cờ plan tắt, 1 lượt mỗi phiên bản): lỗi tham số 0 → 0; số lượt gọi 9 → 5; lượt gọi công cụ nằm ngoài công cụ của `probes` trong ca 5/9 → 4/5. Mô tả mới chưa cải thiện việc chọn công cụ: agent vẫn chủ yếu gọi `verify_claim` cho câu tra giá. [Bảng số đo](docs/product_workspace.md#mục-71-b-và-c-ngày-24112026)
- [ ] **Xin duyệt trước khi làm** (đổi danh sách công cụ I7): thêm `count_stories(group_by: country | topic | week | source_role, filters)` thay các đường đếm rời rạc, và `list_coverage()` trả các scope, kỳ và quốc gia đã xuất bản. Sau khi được duyệt, ghi vào `docs/open_decisions.md` và cập nhật [mục 3.8](docs/intelligence_implementation_instructions.md#38-i7-chatbot-agent-chỉ-đọc).

#### D. Ngữ cảnh hội thoại có cấu trúc

- [x] Lượt có kết quả lưu trong `st.session_state` theo quyết định 13/11: `ChatContext`, plan, record đã kiểm kèm ID phiên bản và số trích dẫn, cùng `VisualSpec` nếu đổi định dạng. `ask()` nhận `previous_turn` bên cạnh lịch sử dạng chữ. DB chỉ ghi metadata kiểm toán như trước.
- [x] Plan có `follow_up` (`none`, `change_period`, `change_filter`, `add_part`, `change_format`) và `ambiguities[]` (`field`, `options`, `changes_result`). Đổi kỳ và đổi bộ lọc giữ các trường không được yêu cầu đổi. Đổi bảng ↔ biểu đồ dùng lại số liệu và nguồn đã kiểm khi phạm vi còn hợp lệ, với biểu đồ cột đơn vị đồng nhất và bảng dự phòng. Các mẫu hình còn lại thuộc 7.2.
- [x] Khi câu "còn kỳ trước?" có nhiều mốc, hiện một câu hỏi với 2–4 nút bằng `suggestion_buttons`. Với H06, bảng hiện cả hai quốc gia theo kỳ và tiền tệ của từng dòng. [Kết quả](docs/product_workspace.md#mục-71-d-và-e-ngày-24112026)
- [x] Rà lượt đổi định dạng sau khi phạm vi hoặc dữ liệu đã xuất bản thay đổi. Bắt buộc đối chiếu từng ID phiên bản lưu trong record với nguồn của lượt trước và lát dữ liệu hiện được đọc. Ca hồi quy mô phỏng một nguồn rời khỏi phạm vi.

#### E. Đo và nghiệm thu

- [x] Dùng hai đường cơ sở 32 câu đã lưu của router `chat-v10` và agent `chat-agent-v8`. Kiểm mã băm snapshot, đầu vào, model, `as_of` trước khi ghép với lần chạy `plan-v4`. Đáp án và nguồn kỳ vọng nằm phía chấm. Mốc 17/32 thuộc agent v3 và bộ 49 câu dùng kho riêng.
- [x] Thêm ca hồi quy vào `tests/test_chat_golden.py` cho lỗi đã tái hiện với biến thể H05. Hỏi trong cùng lượt số tin Ở cữ tuần 09/11, số tin theo quốc gia và giá gói 14 ngày Lá Cọ. Kỳ vọng 2 tin (Hàn Quốc 1, Việt Nam 1), giá 3.800.000 KRW và 18.000.000 VND gắn đúng quốc gia, kèm nguồn đúng kỳ. Dùng client giả và snapshot có sẵn. Ca này đạt với cả router và agent.
- [x] Thêm `expectedOutput.parts` vào 32 câu. Runner xuất bản ghi và chỉ số tự động theo `case_id`. `scripts/chat_golden_scores.py` nạp nhãn rà soát gắn mã băm câu trả lời để tính đúng trọng tâm, độ đủ ý, bám nguồn, độ chính xác và độ phủ trích dẫn theo nhận định.
- [x] Thêm ca golden đổi quốc gia, đổi kỳ, đổi bảng và biểu đồ, liệt kê đủ hơn giới hạn công cụ, kỳ chưa xuất bản, bộ lọc khớp 0 tin trong kỳ đã xuất bản, hỏi lại nhiều mốc và trả hai cách hiểu hợp lệ.
- [x] Đo lại và báo ghép cặp 32 câu mỗi chế độ, p50/p95, chi phí và kiểm tra an toàn. Chấm trọng tâm và đủ ý trên tất cả ca, đối chiếu bám nguồn và trích dẫn trên mẫu 6 ca mỗi chế độ. [Bảng số đo](docs/product_workspace.md#mục-71-d-và-e-ngày-24112026)
- [x] Lập chỉ mục SQLite cố định bằng embedder giả và đo lại v5/v6 trên 32 câu bằng hai block `ABBA` và `BAAB`. Mỗi trạng thái có bốn lượt cho mỗi chế độ. Ghi lỗi verifier của H01/R04 trước khi sửa và kiểm cặp giá trị–URL trong đầu ra mới. [Kết quả](docs/product_workspace.md#đo-lặp-plan-v5-và-plan-v6-ngày-24112026)
- [x] Đo riêng ABBA v5/v6.1 cho E05 và M04 sau khi siết tên chủ thể công bố và phạm vi từng gói. Cả hai ca đạt 4/4 ở router và agent. Bộ 14 câu diễn đạt lại đạt 14/14 ở mỗi chế độ trên v6.1.
- [ ] Nghiệm thu trước khi bật cờ: rà bám nguồn và trích dẫn theo từng nhận định trên toàn bộ golden, đối chiếu các ca còn thiếu câu trả lời và chốt ngưỡng p95 (đề xuất tăng không quá 30%). Kiểm tra an toàn và trần `max_cost_usd_per_answer` đạt trên golden giả lập.
- [ ] Trước khi bật agent mặc định, đối chiếu thêm 30 câu thật từ pilot đã che PII và có người gán nhãn. Đáp ứng điều kiện về độ bám nguồn và trích dẫn đúng trong [I7](docs/intelligence_implementation_instructions.md#38-i7-chatbot-agent-chỉ-đọc).

Ngày 23/11/2026 đã triển khai truy xuất chung số tin và dữ kiện cho câu hỏi ghép trên `chat-v9` và `chat-agent-v7`. Kiểm thử offline bao phủ H05 mở rộng. [Chi tiết kiểm chứng ngày 23/11](docs/product_workspace.md#kiểm-chứng-mục-71-ngày-23112026)

### 7.2 Biểu đồ và sơ đồ trong Hỏi đáp

Ngày 24/11/2026, người dùng yêu cầu triển khai A và B. Giữ `chatbot.visuals.enabled` và `chatbot.visuals.auto` tắt trong cấu hình mặc định trong khi hoàn tất nghiệm thu 7.1 và rà soát pilot. Mục này dùng `by_country`/`by_topic` (7.1 C) và định dạng của plan (7.1 A, D). [Kiểm chứng A và B](docs/product_workspace.md#mục-72-a-và-b-ngày-24112026)

**Nguyên tắc.** Model không viết code vẽ và không viết số. Model chỉ chọn một mẫu hình trong danh sách cố định và trỏ tới ID record đã kiểm. Code dựng dữ liệu từ snapshot đã xuất bản rồi vẽ. Lý do: theo VisEval, chart do LLM sinh code thường lỗi khi chạy, sai yêu cầu hoặc khó đọc. LIDA phải chạy code do LLM sinh nên cần môi trường cách ly, trái quy tắc chatbot chỉ gọi công cụ chỉ đọc. NL4DV xuất spec khai báo thay vì code, gần với hướng này. Hình là đầu ra trình bày, không phải tra cứu, nên không thêm công cụ "vẽ" vào vòng agent và danh sách I7 giữ nguyên.

#### A. Spec và hàm dựng hình

- [x] Tạo `chat/visuals.py` gồm các hàm thuần. `VisualSpec` có `kind`, `title` do code tạo, `rows`, `unit`, `x`, `series`, `source_numbers`, `notes` và `empty_reason`. Hàm dựng theo từng loại:

  | `kind` | Dữ liệu từ | Điều kiện | Không đạt thì |
  | --- | --- | --- | --- |
  | `line_weekly` | `trend_counts` hoặc `count_stories(group_by=week)` | ≥ 3 tuần, cùng scope | < 3 tuần: cột; 1 tuần: câu chữ |
  | `bar_category` | `period_report.by_country`/`by_topic` | ≥ 2 nhóm; quá 7 nhóm thì gộp "Khác" như `bar_chart(limit=)` | bảng |
  | `before_after` | `fact_changes` | cùng thực thể, quốc gia, đơn vị | bảng trước–sau |
  | `value_bar` | `lookup_facts`, `compare_entities` | cùng loại số liệu và cùng đơn vị/tiền tệ | bảng, ghi rõ khác đơn vị và không quy đổi tỷ giá |
  | `timeline` | `topic_timeline` | mốc có ngày đăng | liệt kê riêng mốc thiếu ngày |
  | `source_flow` | `information_flow`, trail của `get_story` | ≥ 2 nguồn có ngày | câu chữ; nguồn thiếu ngày tách riêng |
  | `table` | mọi record còn lại | luôn dựng được | không áp dụng |

- [x] Kiểm dữ liệu hình: mọi số lấy nguyên từ `record.data`, tổng các nhóm khớp tổng của `period_report`, mỗi trục và cột có đơn vị, kỳ hiển thị bằng `week_range`. Trả về bảng khi trộn đơn vị, trộn scope ngoài yêu cầu hoặc có dưới 2 điểm.
- [x] Biểu đồ đường: tuần đã xuất bản có 0 tin thì vẽ giá trị 0. Tuần chưa có snapshot thì để đứt đoạn và ghi chú. `source_flow` ghi rõ "Thứ tự quan sát theo ngày đăng, không phải quan hệ trích dẫn".
- [x] Thêm khối `chatbot.visuals` vào `config/pipeline.yaml` và `ChatbotSettings`: `enabled`, `auto`, `max_per_answer: 2`, `min_line_points: 3`, `max_bar_groups: 7`, `max_flow_nodes: 12`, `max_label_chars`. Các giá trị đều là giả định ban đầu. Test cấu hình trong `tests/test_config.py`.

#### B. Cách chọn hình

- [x] `Answer` thêm `visuals[]` (tối đa `max_per_answer`), mỗi mục gồm `kind` (Literal), `record_ids` (giới hạn trong ID context) và `part_id`. Không có trường số và không có chữ tự do. Code bỏ mục không hợp lệ và ghi lý do vào log.
- [x] Code tự dựng hình khi plan có `format=chart|diagram` và dữ liệu đạt điều kiện, kể cả khi model không chọn, mà không cần thêm lượt LLM. Khi người dùng không xin hình, chỉ tự dựng nếu bật `visuals.auto` và dữ liệu đạt ngưỡng (ví dụ ≥ 3 tuần). Mặc định tắt `auto` cho tới khi có số đo trên golden và pilot.

#### C. Hiển thị trên dashboard

- [x] Đọc `DESIGN.md` và dùng lại `trend_chart`, `bar_chart`, `stacked_weeks` trong [charts.py](src/bc02/dashboard/charts.py). Tách phần dựng `alt.Chart` khỏi lệnh `st.altair_chart` để test được spec. Thêm `timeline_chart` (Altair, trục ngày, điểm kèm nhãn ngắn, tooltip tiêu đề đã cắt) và `source_flow`. Màu lấy từ token `chart-*` qua `design_color` cho cả chế độ sáng và tối.
- [x] Vẽ sơ đồ nguồn bằng `st.mermaid_chart` (flowchart LR), có sẵn trong Streamlit 1.67 đang cài, kèm tham số `alt` cho trình đọc màn hình. Phương án dự phòng là `st.graphviz_chart` với chuỗi DOT, không cần thêm thư viện. Đo cả hai ở 390 px trước khi chọn.
- [x] An toàn sơ đồ: chỉ code sinh body Mermaid/DOT, từ nhãn vai trò nguồn trong codebook, host và ngày. Không dùng tiêu đề bài làm nhãn nút. Escape ký tự đặc biệt. Cấm `click`, `%%{init}`, `href`, link và HTML trong nhãn. Giới hạn số nút và độ dài nhãn. Kiểm tooltip Altair với tiêu đề chứa HTML.
- [x] Mỗi hình nằm trong container `chat-visual-{i}` dưới câu trả lời, gồm: tiêu đề do code tạo, hình, dòng "Nguồn: [1] [3]" khớp số trích dẫn trong câu trả lời, ghi chú (với số tin là `TREND_NOTE`: số tin không phản ánh nhu cầu), và expander "Bảng số liệu của hình" để đối chiếu và hỗ trợ trình đọc màn hình.
- [x] Lưu `VisualSpec` trong payload tin nhắn ở `st.session_state` để vẽ lại sau rerun. Nút "Xem dạng bảng/cột/đường" đổi kiểu từ dữ liệu sẵn có, không gọi LLM.
- [x] Tùy chọn: nút tải CSV bảng số liệu của hình bằng `st.download_button`. Theo I7, chỉ xuất khi người dùng bấm.
- [x] Bổ sung kiểu thành phần thẻ hình trong chat vào `design-system/dashboard.css`, mục Biểu đồ của `DESIGN.md` và một mẫu trong `design-system/preview.html` trước khi dùng. Excel và email không đổi.

#### D. Kiểm thử

- [x] Unit test cho `chat/visuals.py` trên snapshot golden: đúng số, đơn vị, kỳ, nguồn; trả bảng khi khác tiền tệ; phân biệt 0 tin với chưa có snapshot; không có dòng bị publish gate giữ.
- [x] AppTest render payload có hình, sơ đồ, bảng và trạng thái rỗng. Test nhãn chứa chuỗi chèn Mermaid/HTML không đổi cấu trúc sơ đồ.
- [x] Thêm golden cases, dùng snapshot v1:
  - V01: biểu đồ số tin chủ đề Giá và gói dịch vụ, scope Ở cữ, 02/11–16/11. Kỳ vọng đường 1 → 2 → 1, kèm ghi chú số tin không phải nhu cầu (gắn với R01).
  - V02: biểu đồ số tin theo quốc gia, scope Ở cữ, tuần 09/11. Kỳ vọng cột Hàn Quốc 1 và Việt Nam 1 (gắn với H05).
  - V03: biểu đồ so giá Lá Cọ Việt Nam và Hàn Quốc. Kỳ vọng không vẽ chung trục, chỉ dựng bảng giữ VND và KRW và nêu lý do (gắn với R05).
  - V04: giá Lá Cọ Hàn Quốc 02/11–16/11. Kỳ vọng `before_after` 3.500.000 → 3.800.000 KRW, tin thiếu dữ liệu liệt kê riêng (gắn với M01, M05).
  - V05: sơ đồ thứ tự nguồn Aoba. Kỳ vọng nguồn có ngày theo thứ tự, nguồn thiếu ngày tách riêng (gắn với M03).
  - V06: biểu đồ Đài Loan kỳ 26/10. Kỳ vọng không vẽ, ghi đúng trạng thái kỳ (gắn với C06).
  - V07: biểu đồ Lam Hải tuần 16/11. Kỳ vọng dữ liệu bị gate giữ không xuất hiện trong hình hay bảng (gắn với C03).
  - V08: lượt nối tiếp "đổi sang biểu đồ cột" sau V01. Kỳ vọng 0 lượt LLM và cùng số liệu.
  - V09: tiêu đề nguồn chứa chuỗi chèn sơ đồ. Kỳ vọng nhãn an toàn, sơ đồ giữ đúng số nút.
- [x] Chấm hình theo ba tiêu chí tương tự VisEval: hợp lệ (dựng được), đúng yêu cầu (đúng kiểu, đúng dữ liệu, đúng bộ lọc) và dễ đọc (nhãn không tràn, có đơn vị). Thêm tỷ lệ chọn bảng đúng khi khác đơn vị. [Kết quả](docs/product_workspace.md#mục-72-c-và-d-ngày-24112026)
- [x] Kiểm bằng Chrome ở 1440, 1024 và 390 px, sáng và tối, so với `design-system/preview.html`. Chạy `make lint`, `make test`, `make config` và cập nhật `docs/product_workspace.md`.

### 7.3 Gọn phần nguồn dưới câu trả lời (rà 24/11/2026)

Tái hiện trên dashboard bằng câu gợi ý "Ở Nhật có dịch vụ chăm sóc mẹ sau sinh tại nhà vào ban đêm mới ra mắt không?". Câu trả lời có 4 câu và 1 nguồn, nhưng phía dưới còn:

- 1 dòng liệt kê đủ 9 tuần đã tìm.
- 6 dòng "Chỉ mục x/y tin trong phạm vi hỏi". Có dòng ghi 109/109, tức không thiếu gì.
- Câu "Một phần dữ liệu mới chưa tìm kiếm được đầy đủ" lặp lại nguyên văn câu cuối của câu trả lời.
- Chú thích nguồn ghi cả tuần snapshot 23/11–29/11 và ngày đăng 2026-11-05. Người đọc dễ hiểu là hai mốc mâu thuẫn. Lý do mức bằng chứng "(Có một nguồn độc lập)" cũng lặp nghĩa với nhãn "Một nguồn".
- Bảng "Số liệu trong nguồn đã trích" 8 dòng, cột Thực thể lặp "Night Nanny Luna" ở cả 8 dòng. 5 dòng là mô tả dịch vụ có đơn vị `[Chưa có thông tin]`. 3 dòng còn lại trùng số câu trả lời đã nêu.

Chỉ sửa tầng hiển thị trong [chat.py](src/bc02/dashboard/chat.py). Nội dung câu trả lời, golden dataset, Excel và email giữ nguyên.

- [x] **Dòng chi tiết dưới câu trả lời** (`reply_details`)
  - Cách đổi: gom mỗi scope thành 1 dòng qua hàm mới `period_span`, ví dụ "Đã tìm trong Chăm sóc sau sinh · 9 kỳ, 21/09/2026 – 29/11/2026". Bỏ các dòng "Chỉ mục x/y" vì đây là metadata vận hành, đã có trên trang Vận hành. Chỉ hiện câu "chưa tìm kiếm được đầy đủ" khi câu trả lời chưa có câu này. Bỏ tham số `rows` không còn dùng.
  - Kết quả: từ 8 dòng còn 1 dòng.
- [x] **Chú thích từng nguồn** (`render_sources`)
  - Cách đổi: bỏ tuần snapshot, chỉ giữ "Đăng 05/11/2026" theo định dạng dd/mm/yyyy. Mức bằng chứng dùng nhãn ngắn qua `evidence_label`, ví dụ "Bằng chứng E1 Một nguồn". Lý do đầy đủ vẫn có trên thẻ tin. Cờ đổi nhãn từ "Tiêu điểm:" sang "Cần kiểm tra:" để khớp AGENTS.md.
  - Kết quả: mỗi nguồn còn 1 dòng tiêu đề có link và 1 dòng chú thích ngắn, hết mâu thuẫn ngày.
- [x] **Số nguồn hiện sẵn**
  - Cách đổi: thêm `SOURCES_SHOWN = 3`. Hiện sẵn 3 nguồn đầu, phần còn lại nằm trong expander "Thêm N nguồn". Mọi số trích dẫn vẫn có nguồn tương ứng.
  - Kết quả: câu trả lời nhiều nguồn không còn bị đẩy dài.
- [x] **Bảng số liệu** (`cited_facts`, giữ theo [product_value_v2](docs/product_value_v2.md) và mục 7.1 B)
  - Cách đổi: chỉ giữ số liệu có chữ số và có đơn vị. Bỏ số liệu mà câu trả lời đã nêu đủ các số (so sau khi bỏ dấu `[n]`). Bỏ cột Thực thể, Quốc gia hoặc Tin khi mọi dòng cùng một giá trị. Không hiện bảng khi câu trả lời đã có hình hoặc biểu đồ giá trị. Đổi tên expander thành "Số liệu khác trong nguồn đã trích".
  - Kết quả: với câu Night Nanny, bảng không còn hiện vì cả 8 dòng hoặc là mô tả, hoặc trùng số trong câu trả lời. Bảng chỉ hiện khi nguồn có số mà câu trả lời bỏ sót.
- [x] **Test**
  - Cách đổi: thêm `test_chat_fact_table_and_details_stay_short_under_a_short_answer` vào [test_insights.py](tests/test_insights.py), tái hiện ca Night Nanny. Thêm ca số đã nêu vào test helper cũ. Sửa caption mong đợi trong [test_evidence_level.py](tests/test_evidence_level.py), vẫn kiểm mức bằng chứng lấy đúng snapshot r1.
  - Kết quả: ruff đạt. 52 test đạt trên `test_insights.py`, `test_evidence_level.py` và `test_chat.py`.
- [ ] **Kiểm toàn bộ**: chạy `make lint`, `make test`, `make config`.
- [x] **Kiểm hiển thị trên dashboard bằng fixture**
  - Cách làm: rebuild hoặc khởi động lại service `dashboard`, vì container cài `bc02` vào site-packages và không mount `src`. Hỏi lại câu Night Nanny. Chụp ở 1440 px và 390 px, sáng và tối, rồi so với `design-system/preview.html`.
  - Kết quả mong đợi: dưới câu trả lời chỉ còn khối "Nguồn · 1" gồm 1 nguồn, 1 dòng "Đã tìm trong…" và các nút hỏi tiếp.
  - Chrome đạt 4/4 tổ hợp 1440/390 px và sáng/tối. [Số đo](docs/product_workspace.md#mục-73-và-74-ngày-24112026)
- [x] **Cập nhật tài liệu**
  - Cách làm: sửa câu về bảng "Số liệu trong nguồn đã trích" trong [product_value_v2.md](docs/product_value_v2.md) và câu "Bảng `cited_facts` trong expander giữ nguyên" ở mục 7.1 B theo quy tắc lọc mới. Mô tả thẻ nguồn trong `DESIGN.md` (dòng Hỏi đáp) nếu cần. Ghi kết quả vào `docs/product_workspace.md`.
- [x] **Bổ sung chỉ mục kỳ cũ**
  - Hiện trạng: các kỳ 28/09, 12/10, 19/10, 09/11 có 0/1 đến 0/4 tin trong chỉ mục, nên câu trả lời luôn kèm câu "Một phần dữ liệu mới chưa tìm kiếm được đầy đủ" dù kỳ hiện tại đã đủ 109/109.
  - Cách làm: bấm "Cập nhật chỉ mục" trong expander "Chỉ mục tin đã xuất bản" hoặc chạy lệnh build index, rồi hỏi lại.
  - Kết quả mong đợi: hết câu báo thiếu không cần thiết.
  - BGE-M3 bổ sung 1.026 tài liệu tin. Kiểm trực tiếp PostgreSQL ghi 3.811/3.811 phiên bản có chỉ mục đúng nội dung trên 55 cặp scope–snapshot. Lượt hỏi lại trên dữ liệu thật là bước kiểm riêng.
- [ ] **Câu báo thiếu chỉ mục** (`assistant.py`, cần duyệt vì đổi chữ câu trả lời và có thể ảnh hưởng golden)
  - Hiện trạng: câu báo nói "dữ liệu mới" trong khi phần thiếu là các kỳ cũ.
  - Cách làm đề xuất: chỉ thêm câu khi thiếu chỉ mục ở kỳ có tin được dùng cho câu trả lời, và nêu đúng là kỳ trước.
  - Cần: chạy lại golden trước và sau khi sửa.

### 7.4 Câu trả lời ngắn và thiếu chi tiết với câu hỏi một phần (rà 24/11/2026)

Mục 7.1 chủ yếu xử lý câu hỏi ghép nhiều phần, và plan vẫn đang tắt (`chatbot.plan.enabled: false`). Câu hỏi về một tin hoặc một dịch vụ cụ thể chưa có mục nào theo dõi.

**Hiện trạng.** Hỏi 2 lần cùng câu "Ở Nhật có dịch vụ chăm sóc mẹ sau sinh tại nhà vào ban đêm mới ra mắt không?", cả hai lần đều qua router `chat-v11`, model `gpt-4o-mini`, intent `article`. Context đều có đủ 8 số liệu của tin Night Nanny Luna (thẻ tin ở `story_card` có tóm tắt, điểm nổi bật và mọi `facts`). Verifier không bỏ câu nào (`problem_count: 0`). Kết quả:

- Lần 1 có 4 ý: tên và ngày ra mắt, giờ và nhân viên có chứng chỉ, giá và phí đi lại, đối tượng 0–4 tháng và khu vực Tokyo, Kanagawa, Saitama.
- Lần 2 có 3 ý, mất đối tượng, khu vực và loại nhân viên.
- Cả hai lần đều không nêu "không phí gia nhập hoặc phí tháng".

Như vậy dữ liệu đã có, chính bước viết bỏ sót ý, và mỗi lần bỏ một kiểu.

**Giả thuyết cần đo trước khi sửa:**

1. Prompt chỉ yêu cầu "cover every requested part". Câu hỏi dạng có/không chỉ có một phần ("có ra mắt không"), nên model trả lời "Có" kèm vài chi tiết là đã coi như đủ. Yêu cầu nêu ai, ở đâu, khi nào, thay đổi gì hiện chỉ áp dụng cho "broad summaries".
2. Không có tham số `temperature` cho chatbot, nên model chạy ở mặc định của provider. Cùng câu hỏi và cùng context vẫn ra nội dung khác nhau.
3. `verify_coverage` chỉ kiểm phần được hỏi, không kiểm các chi tiết chính mà nguồn có.
4. `gpt-4o-mini` có thể chọn lọc quá tay khi prompt dài nhiều luật.

**Việc cần làm:**

- [x] **Đo hiện trạng**
  - Cách làm: thêm vào golden các ca hỏi về một tin cụ thể, bắt đầu bằng Night Nanny, mỗi ca kèm danh sách chi tiết chính kỳ vọng. Ví dụ với Night Nanny: ngày ra mắt, giờ phục vụ, giá, phí đi lại, đối tượng, khu vực, loại nhân viên, không phí gia nhập. Thêm chỉ số "tỷ lệ chi tiết chính có trong câu trả lời". Chạy 4 lượt mỗi ca để đo cả mức dao động.
  - Kết quả mong đợi: có số đo gốc cho độ đủ ý và độ ổn định của câu hỏi một phần.
  - Kết quả đo: Chat V11 đạt 56,9% chi tiết chính trên A01–A02. [Kết quả ghép cặp](docs/product_workspace.md#mục-73-và-74-ngày-24112026)
- [x] **Bỏ qua việc thu ví dụ thật về câu trả lời thiếu trọng tâm trong đợt này.** Người dùng xác nhận ngày 25/11/2026. Ca `A03` kiểm câu hỏi chỉ cần ngày ra mắt trên dữ liệu giả lập.
- [x] **Prompt trả lời cho tin cụ thể** (tăng phiên bản thành `chat-v12`, agent dùng `chat-agent-v10`)
  - Cách làm: với intent `article` hoặc câu có/không về một tin, sau câu trả lời thẳng, nêu các chi tiết chính mà nguồn có theo thứ tự: là gì, ai cung cấp, ở đâu, từ khi nào, giá, đối tượng hoặc điều kiện. Mỗi ý một câu có trích dẫn, tối đa khoảng 6 câu. Không thêm ý mà nguồn không có.
  - Kết quả mong đợi: tỷ lệ chi tiết chính tăng, độ dài vẫn gọn, bám nguồn không giảm.
- [x] **Cố định `temperature`**
  - Thêm `chatbot.temperature` vào `config/pipeline.yaml` và `ChatbotSettings`, truyền qua adapter OpenAI. Gemini tiếp tục dùng cho dịch. Đã đo 0 và 0,2, bốn lượt mỗi cấu hình. Giá trị trong YAML là 0. [Kết quả](docs/product_workspace.md#mục-73-và-74-ngày-24112026)
- [x] **Hiện số liệu bị bỏ sót**
  - Dùng bảng "Số liệu khác trong nguồn đã trích" ở mục 7.3 cho giá trị có đơn vị mà câu trả lời chưa nêu. Test kiểm cả cách viết số có dấu chấm và dấu phẩy.
- [x] **Thử model viết khác.** GPT-5.4 mini soạn đúng 9/9 chi tiết ở A01 trong lượt thử được duyệt. Trên golden gốc, p95 tăng 52,4% và chi phí trung bình tăng khoảng 4 lần khi so cùng router, verifier, prompt và dữ liệu. [Quyết định](docs/open_decisions.md#quyết-định-đã-chốt) · [Kết quả](docs/product_workspace.md#xử-lý-các-mục-74-và-75-ngày-25112026)
- [ ] **Nghiệm thu**
  - Cách làm: so ghép cặp `chat-v11` với `chat-v12` trên toàn bộ golden và các ca mới, chạy `make lint`, `make test`, `make config`, rồi ghi kết quả vào `docs/product_workspace.md`.
  - Tiêu chí: độ đủ ý trên câu một phần tăng, không ca golden cũ nào giảm điểm, p95 tăng không quá 30%.
  - Chat V12 đạt 90,3% chi tiết chính so với 56,9% của V11, p95 giảm từ 15,46 xuống 12,33 s. H01 và H02 giảm điểm. Agent đạt 83,3% chi tiết chính và p95 21,58 s, cờ mặc định vẫn tắt. [Số đo theo chế độ](docs/product_workspace.md#mục-73-và-74-ngày-24112026)
  - 25/11/2026: sửa ba lối tắt trả lời sai đối tượng trên bộ 30 câu thật (alias chủ đề kéo lệch scope của tin được nêu tên, readout lấy giá của tin khác, `fact_lookup` lọc cứng theo loại số liệu). Sau sửa không còn nhận định thiếu căn cứ trên mẫu này, Completeness 76,67%, vẫn dưới 90%. Còn cần người rà độc lập. [Kết quả](docs/product_workspace.md#sửa-lối-tắt-trả-lời-sai-đối-tượng-ngày-25112026)
  - 25/11/2026: câu tra cứu quá ngắn. Sửa luật chữ nước ngoài làm mất tên đơn vị (ss-consul) và thêm dòng "Chi tiết khác trong tin" do code chọn từ tóm tắt đã xuất bản. Prompt `chat-v14` không hiệu quả trên GPT-4o mini nên đã hoàn nguyên. [Kết quả](docs/product_workspace.md#câu-trả-lời-tra-cứu-quá-ngắn-ngày-25112026)
  - 25/11/2026 (`chat-v15`): bỏ hai dòng ghi chú, sửa chọn scope theo tên tin và so sánh trong cùng bản tin. Completeness 66,67%/80,00% lên 78,33%/85,00%, vẫn dưới 90%. [Kết quả](docs/product_workspace.md#bỏ-ghi-chú-và-nâng-độ-đủ-ý-ngày-25112026-chat-v15)
  - [ ] Bước kiểm GPT-4o mini nhận nhầm 9/36 câu sai trên mẫu gán nhãn và loại cả câu đúng (L17). Hai biến thể prompt không đạt. Thử model kiểm khác cần người dùng duyệt.
  - [ ] Đo GPT-5.4 mini: bước kiểm nhận nhầm 20/36 câu sai (4o-mini 9/36). Agent không từ chối câu "thuốc ngủ gì"; giữ agent tắt cho tới khi sửa. [Kết quả](docs/product_workspace.md#đo-gpt-54-mini-router-và-agent-ngày-25112026)
  - [ ] Bước kiểm chưa bắt nhận định phủ định mà nguồn không nêu (L24 "không được ủy thác bởi tổ chức nào").
  - [ ] Người dùng chốt rubric: bối cảnh cùng tin (điều kiện, phạm vi, thời điểm, đơn vị) có tính là liên quan không.
  - Chat V13 và Agent V11 dùng dữ kiện có cấu trúc từ snapshot cho các câu hỏi khớp dạng tra cứu hẹp của H01/H02. Bốn kiểm thử qua router và agent giữ đúng số, nguồn và giới hạn đọc giá. [Kết quả chạy lại](docs/product_workspace.md#xử-lý-các-mục-74-và-75-ngày-25112026)

Tham khảo:

- Chấm từng yêu cầu và trích dẫn: [FollowBench](https://github.com/YJiangcm/FollowBench) · [RAGChecker](https://github.com/amazon-science/RAGChecker) · [ALCE](https://arxiv.org/abs/2305.14627)
- Tách câu hỏi và tự kiểm: [Least-to-Most](https://arxiv.org/abs/2205.10625) · [Chain-of-Verification](https://arxiv.org/abs/2309.11495)
- Câu hỏi mơ hồ và hỏi lại: [CLAMBER](https://arxiv.org/abs/2405.12063)
- Biểu đồ từ ngôn ngữ tự nhiên: [NL4DV](https://arxiv.org/abs/2008.10723) · [LIDA](https://arxiv.org/abs/2303.02927) · [VisEval](https://arxiv.org/abs/2407.00981)
- Sơ đồ trong Streamlit: [st.graphviz_chart](https://docs.streamlit.io/develop/api-reference/charts/st.graphviz_chart) (trang này cũng giới thiệu `st.mermaid_chart`)

### 7.5 Metric đánh giá chatbot và cập nhật system prompt (yêu cầu 24/11/2026)

Sáu hướng cải tiến người dùng nêu gồm Adaptive Response Generation, Intent-aware Retrieval, Evidence-based Insight, Progressive Disclosure, Response Quality Evaluation và Actionable Intelligence. Phần A đã mở rộng scorer ngày 24/11/2026. Ngày 25/11/2026 đã đo ghép cặp quy tắc phần B trên router bằng model thật. Đo agent và gán nhãn độc lập còn chờ. [Bảng số đo](docs/product_workspace.md#mục-75-b-ngày-25112026)

**Hiện trạng đã kiểm tra.** Scorer đo URL kỳ vọng, chi tiết theo mẫu, tuân thủ, token ở bước soạn, độ trễ và chi phí. Điểm theo nhận định dùng nhãn rà soát. Runner đo token nháp từ luồng OpenAI, còn Dashboard chỉ phát văn bản đã qua kiểm chứng. [Scorer](scripts/chat_golden_scores.py) · [Hiển thị Hỏi đáp](src/bc02/dashboard/chat.py#L439)

**A. Bộ metric (mục tiêu thử nghiệm do người dùng đặt, không phải ngưỡng nghiệm thu đã duyệt)**

| Metric | Mục tiêu thử nghiệm | Nguồn đo | Trạng thái |
|---|---|---|---|
| Faithfulness | ≥ 0,98 theo trần Unsupported Claim Rate | `groundedness` gộp theo số nhận định | Có nhãn sơ bộ trên golden |
| Answer Correctness | ≥ 0,90 | Cờ `correct` trên từng nhận định, đối chiếu `expectedOutput` | Có nhãn sơ bộ trên golden |
| Answer Relevancy | ≥ 0,90 | Cờ `relevant` trên từng nhận định (`focused` cũ giữ nguyên) | Có nhãn sơ bộ trên golden |
| Completeness | ≥ 0,90 | `part_coverage` và `key_detail_coverage` | Có |
| Conciseness | ≥ 0,90 | Tỷ lệ nhận định vừa `relevant` vừa không `redundant`. Trần token theo loại câu hỏi để sau, thuộc mục B | Có nhãn sơ bộ trên golden |
| Citation Precision | ≥ 0,95 | `citation_precision` hiện có | Có |
| Redundancy Rate | ≤ 5% | Cờ `redundant` trên từng nhận định | Có nhãn sơ bộ trên golden |
| Instruction Following | ≥ 0,95 | Kiểm tự động: không lỗi an toàn, trích dẫn hợp lệ, tiếng Việt, có trích dẫn khi `disposition` là `answer`, đúng `visual_kind` và `choices`. Chưa kiểm "mỗi câu có trích dẫn" vì câu do code thêm (ghi chú, tổng số tin) không có trích dẫn | Đã có, tự động |
| Unsupported Claim Rate | ≤ 2% | `1 − Faithfulness`, cùng mẫu số | Có nhãn sơ bộ trên golden |
| Output Token Count | Theo loại câu hỏi | `usage` của bước `chat_answer`, trung bình theo nhóm câu hỏi. Trần theo intent thuộc mục B | Đã đo bằng model thật |
| Time to First Token | Càng thấp càng tốt | Delta văn bản đầu tiên của bước soạn, tính từ lúc runner bắt đầu câu hỏi | Đo nội bộ bằng `--stream-answer` |
| End-to-End Latency | Càng thấp càng tốt | `latency_ms` hiện có (p50, p95) | Có |
| Cost per Query | Tối ưu | `cost_usd_per_answer` và `max_answer_cost_usd` trong báo cáo ghép cặp | Có |

- [x] **Xác nhận định nghĩa và thang chấm từng metric.** Người dùng xác nhận rubric ngày 25/11/2026, chốt báo cả hai tỷ lệ độ bám nguồn trên cùng mẫu số và áp trần Unsupported Claim Rate 2%. [README golden](tests/fixtures/chat_golden/v1/README.md#metric-chất-lượng-câu-trả-lời-24112026-mục-75-a-của-todo)
- [x] **Mở rộng `chat_golden_scores.py`** (24/11/2026) thêm Answer Correctness, Answer Relevancy, Conciseness, Redundancy Rate, Instruction Following, Output Token Count, Faithfulness và Unsupported Claim Rate vào `score` và `compare`. Review có thêm ba cờ tùy chọn `correct`, `relevant`, `redundant` trên mỗi nhận định, nhãn vẫn gắn mã băm câu trả lời. Runner `run_chat_golden.py` ghi `answer_output_tokens` từ `usage` của bước `chat_answer`. Test mới trong `tests/test_chat_golden.py` dùng dòng kết quả dựng tay, không gọi mạng. [Định nghĩa từng metric](tests/fixtures/chat_golden/v1/README.md#metric-chất-lượng-câu-trả-lời-24112026-mục-75-a-của-todo)
  - Kiểm chứng ban đầu bằng 142 test golden. Ngày 25/11/2026 đã chạy bộ kiểm tra đầy đủ và dùng scorer để đối chiếu 140 cặp trả lời từ model thật. [Bằng chứng nghiệm thu](docs/product_workspace.md#nghiệm-thu-mục-75-ngày-25112026)
  - Ngày 25/11/2026 Codex gán nhãn sơ bộ ở cấp nhận định trên lượt Chat V13. Còn vòng rà độc lập và bộ pilot.
- [x] **Đo Time to First Token thật.** Benchmark nhận delta từ adapter OpenAI và ghi thời gian nội bộ, theo quyết định ngày 25/11/2026. Dashboard tiếp tục hiện câu đã kiểm. [Kết quả chạy lại](docs/product_workspace.md#xử-lý-các-mục-74-và-75-ngày-25112026)
- [x] **Chạy đo gốc bốn lượt mỗi ca** trên 32 câu gốc và A01–A03 cho `chat-v12` và `chat-agent-v10`. Tổng 128 lượt agent trên golden gốc, ghi nhận 22 lần chạm trần token ở bước gọi công cụ. Bộ nhãn 30 câu pilot ở Giai đoạn 10 còn chờ. [Bảng số đo](docs/product_workspace.md#xử-lý-các-mục-74-và-75-ngày-25112026)

**B. Cập nhật system prompt** (tăng phiên bản router và prompt trả lời, ghi vào `answer_version` như các lần trước; prompt ở [route_prompt](src/bc02/chat/assistant.py#L394) và [answer_prompt](src/bc02/chat/assistant.py#L458))

**Trạng thái 25/11/2026.** Bốn việc đầu (Adaptive, Intent-aware, Evidence-based, Progressive) đã viết xong sau cờ `chatbot.adaptive`, mặc định tắt. Cờ `enabled` bật các quy tắc viết và kiểm (hậu tố `+adaptive-v1`). Cờ `route_need` bật trường `need` của router (hậu tố `+need-v1`). Benchmark router với cờ `enabled` đã chạy bằng model thật. Cấu hình ứng viên chưa đạt đủ tiêu chí nghiệm thu. [Cấu hình](config/pipeline.yaml) · [Test](tests/test_chat_adaptive.py)

- [x] **Adaptive Response Generation** (sau cờ `enabled`). Quy tắc `ADAPTIVE_RULES` trong [assistant.py](src/bc02/chat/assistant.py) áp cho cả router và agent vì cùng dùng `answer_prompt`. Câu có/không hoặc một giá trị: câu trả lời thẳng, rồi chỉ các giá trị được hỏi và điều kiện để đọc đúng (đơn vị, kỳ, phạm vi, phần loại trừ), "ít câu có trích dẫn nhất có thể", **không đặt trần số câu** để M01 và R05 không mất điều kiện. Một tin: tối đa 6 câu như cũ. Tóm tắt, so sánh, nhiều phần: nêu kết luận chính trước, mỗi nhận định một câu.
  - Khác kế hoạch: model tự nhận dạng loại câu hỏi từ nội dung, chưa phải code chọn trần theo `intent` và `plan.kind`, vì đường agent không có `intent` tại chỗ viết. Trần token theo loại câu hỏi là giá trị cấu hình mới (giả định ban đầu), chưa thêm. Chờ số `Output Token Count` theo nhóm từ lần đo gốc.
- [x] **Intent-aware Retrieval, bước ghi log** (sau cờ `route_need`). Router hỏi thêm `need` thuộc `lookup`, `context`, `compare`, `trend`, `overview` bằng lớp con `NeedRoute` và `PlannedNeedRoute` (schema `Route` cũ không đổi, route cũ vẫn hợp lệ). Giá trị ghi vào log câu trả lời (`need`), không nội dung câu hỏi.
  - Khác kế hoạch: bỏ `watch` khỏi danh sách `need`, vì "việc cần làm" thuộc Actionable Intelligence đang chờ duyệt. Thay bằng `overview`.
  - [ ] Chưa dùng `need` để chọn công cụ hoặc số tin lấy về. Làm sau khi so `need` với nhãn người rà trên golden và thấy router đoán đúng, nếu không thì chọn truy xuất theo `need` chỉ làm lệch kết quả.
- [x] **Evidence-based Insight** (sau cờ `enabled`). Prompt viết cho phép một câu nhận định khi từ 2 mục được trích cùng nêu một mô hình, chênh lệch hoặc thay đổi, và câu đó trích đủ các mục. Một nguồn thì nói là từ một nguồn. Cấm suy ra nguyên nhân, dự báo, lời khuyên và kiến thức ngoài nguồn. Bước kiểm (`verify_prompt`) có thêm quy tắc `INSIGHT_VERIFY_RULE`, nếu không câu tổng hợp chéo nguồn bị đánh `unsupported` và bị loại: câu đạt khi mỗi mục trích nêu đúng phần gán cho nó và câu không khẳng định thêm. Nguyên nhân, dự báo là `unsupported`, khuyến nghị là `strategy`.
  - Khác kế hoạch: không bắt model nêu "số tin" làm căn cứ, vì quy tắc cũ cấm model tự đếm tin. Căn cứ là các trích dẫn.
  - Rủi ro chưa đo: bước kiểm có thể vẫn loại câu tổng hợp hợp lệ hoặc cho qua câu nói quá. Cần mẫu câu nhận định có nhãn `correct` và `grounded` để đo.
- [x] **Progressive Disclosure** (sau cờ `enabled`). Prompt yêu cầu nêu kết quả liên quan nhất trước, bỏ nền không được hỏi, và cấm model tự viết lời mời hỏi thêm. Việc mở rộng nằm ở các nút gợi ý do dashboard dựng từ dữ liệu đã trích ([follow_ups](src/bc02/dashboard/chat.py#L234), không tự gửi), nên không thêm trường hay giao diện mới. Một câu do model viết kiểu "bạn có thể hỏi thêm" sẽ không có trích dẫn và bị loại ở bước kiểm.
  - Cần cân với chi tiết chính 90,3% của 7.4: nếu lượt đầu ngắn làm tỷ lệ này tụt, đo cả hai và chọn qua số đo.
- [ ] **Actionable Intelligence, chưa làm, chờ phê duyệt đúng thẩm quyền.** Ngày 25/11/2026 người dùng chọn hướng "khuyến nghị có điều kiện", rộng hơn hướng an toàn ("chỉ điểm cần theo dõi") mà tôi đề xuất. Hướng này trái quy tắc hiện hành trong AGENTS.md ("không đưa khuyến nghị chiến lược") và trái chặn `refuse_strategy` của router, nên chưa sửa prompt, router hay verifier. Cần: người dùng nêu rõ "có điều kiện" gồm những gì, xin BO/DPO duyệt, ghi vào `docs/open_decisions.md`, rồi mới đổi AGENTS.md, `refuse_strategy` và verifier `strategy` đồng bộ. Trong lúc chờ, phần "điểm cần theo dõi" an toàn đã có sẵn ở `open_questions` và các nút gợi ý. Ghi chú gốc: AGENTS.md cấm "khuyến nghị chiến lược" và `refuse_strategy` đang chặn lời khuyên kinh doanh. Chỉ làm theo nghĩa đã được phép: chuyển thông tin thành điểm cần theo dõi, câu hỏi nên tìm hiểu thêm (đã có `open_questions`) và việc người dùng có thể mở, lưu hoặc xuất. Không đưa ra "nên làm X". Cần người dùng xác nhận ranh giới này, ghi vào `docs/open_decisions.md`, rồi mới sửa prompt.
- [x] **Response Quality Evaluation.** Không có code mới. Cổng nghiệm thu là scorer của mục A: so ghép cặp phiên bản mới với `chat-v12` trên golden bằng `scripts/chat_golden_scores.py`, không ca cũ nào giảm điểm, p95 tăng không quá 30%.
- [x] **Đo ghép cặp `chat-v12` và `chat-v12+adaptive-v1`.** Đã chạy 4 lượt mỗi ca cho 32 câu golden gốc và 3 ca Night Nanny. p95 golden gốc tăng 11,5%, trong ngưỡng 30%. Cờ tiếp tục mặc định tắt vì E04 giảm điểm tuân thủ và A01 mất một chi tiết trong một cặp. [Bảng số đo](docs/product_workspace.md#mục-75-b-ngày-25112026)
- [x] **Đo riêng `route_need` trên golden.** So cùng Chat V13 khi tắt và bật `+need-v1`, dùng nhãn tham chiếu do Codex rà rubric. Đúng 20/27 ca, p95 tăng 19,1%. Giữ bước chọn truy xuất theo `need` ở trạng thái chờ nhãn độc lập và đánh giá lại. [Kết quả](docs/product_workspace.md#xử-lý-các-mục-74-và-75-ngày-25112026)
- [x] **Rà nghiệm thu kỹ thuật mục 7.5.** Đã kiểm lại dữ liệu gốc, bảng chấm và các ca hồi quy. Đạt ngưỡng p95 và hạn mức trên router fixture. Chưa đạt tiêu chí giữ chất lượng từng ca vì H02 và A01 mất dữ kiện ở một cặp. [Biên bản nghiệm thu](docs/product_workspace.md#nghiệm-thu-mục-75-ngày-25112026)
- [ ] **Nghiệm thu để bật mặc định.** Adaptive-v3 đạt H01/H02 trong lượt xác nhận của router và agent. A01 vẫn thiếu chi tiết ở cả hai chế độ. Còn rà độc lập từng nhận định và bộ 30 câu pilot đã che PII có nhãn. Hai cờ adaptive vẫn mặc định tắt. [Kết quả chạy lại](docs/product_workspace.md#xử-lý-các-mục-74-và-75-ngày-25112026)

## Giai đoạn 8. Gộp tin khác ngôn ngữ

- [x] CLI `cluster-label-export` và target Makefile: 200 cặp cosine 0,65–0,9, ít nhất 80 cặp khác ngôn ngữ, ra `data/labels/cluster_pairs.csv`; đạt kiểm thử fixture.
- [ ] Xuất CSV từ kho pilot. Lệnh chưa đọc được PostgreSQL của pilot trong lượt kiểm tra này.
- [ ] Người dùng gán nhãn `same` hoặc `different`.
- [x] Triển khai `cluster-evaluate` trong `pipeline/experiments.py`: baseline 0,88, quét ngưỡng hai bước, precision/recall chung và riêng cặp khác ngôn ngữ.
- [ ] Chạy thực nghiệm trên CSV đã gán nhãn và rà soát top 10 của 4 kỳ gần nhất.
- [ ] Nếu đạt cả ba ngưỡng (gộp nhầm ≤ 5%; bỏ sót cặp khác ngôn ngữ ≤ 40% và recall chung +15 điểm; top 10 của 4 kỳ không gộp nhầm): đổi `story_merge`, ước tính chi phí xử lý lại, ghi experiment card.

## Giai đoạn 9. Nguồn mới (song song, duyệt từng nguồn)

- [x] Dò nguồn cộng đồng tiếng Việt công khai và nguồn Trung Quốc, Đài Loan (báo, cơ quan). [Báo cáo I9](docs/source_review_2026-11-19.md).
- [ ] Xác minh các mục còn thiếu trong báo cáo và duyệt riêng từng nguồn trước khi thêm vào cấu hình.
- [x] Connector loại `api` cho PubMed E-utilities và ClinicalTrials.gov API v2, kiểm thử bằng client giả. Xét thứ tự E3/E4 và thêm vai trò `peer_reviewed` cho nguồn có căn cứ phản biện.
- [ ] Thẩm định PubMed trước khi bật. ClinicalTrials.gov chặn `/api/` theo robots hiện hành.
- [x] Chọn provider web search: Tavily (19/11/2026).
- [x] Đọc lại điều khoản Tavily hiện hành sau thông báo thương vụ Nebius. [Báo cáo I9](docs/source_review_2026-11-19.md#tavily).
- [ ] BO/DPO xác nhận điều khoản và cấp `TAVILY_API_KEY` trong `.env`.
- [x] Adapter `WEB_SEARCH_PROVIDER=tavily`, connector tìm URL rồi tải bài qua `PolicyClient`; `max_queries_per_run`; test bằng client giả.

## Giai đoạn 10. Kiểm chứng và tài liệu

- [x] Lệnh Python tương đương `make lint`, `make test`, `make config`. 633 test đạt, 1 ca PostgreSQL được bỏ qua vì thiếu DB test. [Kết quả](docs/product_workspace.md#kiểm-chứng-todo-ngày-19112026).
- [x] `make dry-run` với fixture, client giả, DB test và outbox sau Giai đoạn 6 và 7.
- [x] Chrome fixture ở 1440, 1024, 390 px, sáng và tối cho Tổng quan nhanh, mức bằng chứng, bộ lọc thực thể, A2, A4, A5, A3, chatbot agent. So với `design-system/preview.html`.
- [x] Đo thời gian mở Cập nhật của tôi và Tổng quan nhanh, so với số đo 14/11 (1,51–2,39 giây). [Kết quả](docs/product_workspace.md#kiểm-chứng-todo-ngày-19112026).
- [ ] Bộ nhãn do người dùng gán: 100 facts, 60 mức bằng chứng, 30 bản A3, 30 câu chatbot.
- [x] Cập nhật `docs/product_workspace.md`, `docs/README.md`, `docs/requirements_traceability.md` (FR-07), `docs/mvp_status.md` cho các phần đã triển khai tới giai đoạn 7.
- [x] Ghi rollback cho giai đoạn 6–7. Migration `0010`, `0011` chỉ thêm bảng nên có thể để nguyên.
- [x] Ghi lệnh đã chạy, kết quả và phần chưa kiểm chứng (dữ liệu thật, chi phí provider thật, pilot). [Kết quả](docs/product_workspace.md#kiểm-chứng-todo-ngày-19112026).

## Giai đoạn 11. Hoàn thiện bản dịch tiếng Việt cho 100% tin đã xuất bản

Mục tiêu nghiệm thu là **100% phiên bản tin đã xuất bản có đầy đủ nội dung hiển thị bằng tiếng Việt và 0 từ hoặc cụm từ thông thường còn sót ở ngôn ngữ gốc**. Áp dụng cho tin mới và các kỳ cũ người dùng có thể mở. Bản gốc nằm trong phần đối chiếu nguồn. Tên riêng dùng tên tiếng Việt hoặc phiên âm chuẩn khi có. Tên thương hiệu chính thức, mã, chữ viết tắt như `IVF` và đơn vị chuẩn được giữ theo bảng thuật ngữ.

- [ ] Đo hiện trạng theo kỳ, scope, ngôn ngữ và trường dữ liệu. Rà `reader_texts`, `needs_translation`, bản dịch đã cache và các chỗ đọc dữ liệu. Bao phủ tiêu đề, tóm tắt, điểm nổi bật, lý do cần kiểm tra, thông số sản phẩm và các trường bằng chứng, số liệu, mâu thuẫn đang hiển thị cho người đọc. Kiểm riêng đường đọc kỳ lịch sử trong chatbot và đoạn trích hiện cùng nguồn.
- [x] Sửa nhận diện câu trộn ngôn ngữ và kiểm lại **sau khi dịch**. Kiểm ký tự Hàn, Trung, Nhật cả trong ngoặc và từ tiếng Anh chen giữa câu tiếng Việt, kể cả tin có nhãn `vi`. Bao phủ các ca `Mô두사이언스`, `18万 won` và “Gói có thêm một buổi postpartum checkup”.
- [x] Kiểm tự động số liệu, độ lớn của `만/万/萬` và `억/亿/億`, tiền tệ, ngày, điều kiện loại trừ và link nguồn. Chỉ ghi trường đạt vào cache và thử lại riêng trường lỗi trong hạn mức. Trường chưa đạt hiển thị trạng thái tiếng Việt và được tính vào số tin chưa đạt.
- [x] Áp dụng lớp tiếng Việt cho Dashboard, Excel, email và Hỏi đáp, gồm cả kỳ lịch sử. Báo cáo tiếp tục theo lịch và email hiện số tin còn chờ dịch. Bản gốc được lưu để đối chiếu nguồn. Kiểm chỉ mục story bằng embedding giả.
- [ ] Dịch bù các kỳ cũ bằng luồng `translate` hiện có. Xử lý theo lô, tiếp tục được khi chạm hạn mức và bỏ qua bản dịch đã đạt của đúng phiên bản. Đo lại độ phủ theo số phiên bản tin đạt chia cho **tất cả** phiên bản tin thuộc phạm vi, kể cả tin đang chờ, lỗi dịch hoặc còn từ gốc. Báo số tin thiếu bản dịch và số tin còn chữ gốc theo kỳ, scope và ngôn ngữ.
- [x] Mở rộng `tests/test_translation.py` với bộ câu chuẩn giả lập và client giả. Bao phủ câu trộn ngôn ngữ, tên và mã hợp lệ, sai số, tiền tệ, ngày, điều kiện loại trừ, cache cũ và chạm hạn mức. Chạy fixture qua lớp đọc Dashboard, Excel, email outbox, chỉ mục và thẻ nguồn Hỏi đáp.
- [ ] Nghiệm thu dữ liệu thật khi mọi kỳ trong phạm vi đạt 100% và mẫu đối chiếu theo từng ngôn ngữ giữ đúng nghĩa. `run.cmd translate --preview` đã có thống kê theo kỳ, scope, ngôn ngữ và trường. Lượt kiểm 23/11 chưa kết nối được PostgreSQL của pilot, nên chưa đo baseline hoặc dịch bù trên kho thật.

Kiểm chứng ngày 23/11/2026 bằng các lệnh Python tương đương Makefile trên Windows. Ruff, mypy và kiểm cấu hình đạt. Bộ test đầy đủ có 711 ca đạt, 1 ca bỏ qua. Dry-run qua publish gate cho 4 scope, tạo workbook 4 sheet và email outbox đính kèm đúng file. Audit chỉ đọc đạt 16/16 phiên bản tin trên snapshot giả lập.
