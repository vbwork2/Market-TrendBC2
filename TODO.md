# TODO: trợ lý thông tin và hỗ trợ quyết định

Cập nhật ngày 19/11/2026 theo [phiếu câu hỏi đã trả lời](docs/implementation_direction_questions.md). Nguồn spec:

- A1–A5: [docs/personal_assistant_spec.md](docs/personal_assistant_spec.md).
- I0–I10 (đợt 3): [docs/intelligence_implementation_instructions.md](docs/intelligence_implementation_instructions.md).

Thứ tự làm: vận hành thật → A2, mức bằng chứng, Tổng quan nhanh → A4 → A5 và bảng thực thể → A3 và đầu ra Excel/email mới → chatbot agent → gộp tin khác ngôn ngữ. Nguồn mới (Giai đoạn 9) làm song song, mỗi nguồn duyệt riêng. Đánh dấu `[x]` khi xong và ghi lệnh kiểm chứng vào PR.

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
- [ ] Đối chiếu chất lượng agent với `chat-v7` bằng golden set và 30 câu pilot đã che PII trước khi bật. Agent v3 đạt 17/32 câu của bộ giả lập. Workspace còn bộ 49 câu cũ và đang thiếu nhãn cho 30 câu pilot.

[Sử dụng, rollback và kiểm chứng giai đoạn 6–7](docs/product_workspace.md#giai-đoạn-67-tóm-tắt-theo-kỳ-và-chatbot-agent).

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
