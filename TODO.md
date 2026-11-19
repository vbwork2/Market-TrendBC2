# TODO: trợ lý thông tin cá nhân A1–A5

Spec, hành vi và tiêu chí đạt của từng mục ở [docs/personal_assistant_spec.md](docs/personal_assistant_spec.md). Thứ tự làm: A1 → A2 → A4 → A5 → A3. Đánh dấu `[x]` khi xong và ghi lệnh kiểm chứng vào PR.

## Giai đoạn 0. Phê duyệt và nền

- [x] Xin duyệt và ghi vào `docs/open_decisions.md`: lưu dữ liệu cá nhân gắn tên tự khai (hồ sơ, sự kiện, lượt ghé, câu hỏi chờ) và thời hạn giữ.
- [x] Xin duyệt: chạy lại chatbot cho câu hỏi chờ, tính vào hạn mức chi phí chatbot.
- [x] Xin duyệt: bước LLM tóm tắt chủ đề (A3), hạn mức `max_cost_usd_per_run`.
- [x] Đọc `DESIGN.md`, `design-system/preview.html`. Kiểm tra token cho thẻ "Phù hợp với bạn", khối tóm tắt và nhãn "Mới". Dùng token hiện có và bổ sung kiểu thành phần.
- [x] Thêm `AssistantSettings` vào `src/bc02/config.py` và khối `assistant` vào `config/pipeline.yaml`. Thêm `dashboard.personal_assistant`. Test cấu hình trong `tests/test_config.py`.
- [x] Viết migration `0010_personal_assistant` cho 6 bảng ở mục 2 của spec, thêm model vào `src/bc02/db/models.py`. Test upgrade và downgrade trên SQLite và PostgreSQL test.
- [x] Tạo package `src/bc02/assistant/__init__.py`.
- [x] Hàm `current_user()` dùng chung (đọc `chat_user`), ô nhập tên dùng chung cho các trang cá nhân.
- [x] Thêm hàm xóa dữ liệu trợ lý cá nhân của một tên trong `chat.store` và lịch dọn theo thời hạn giữ.

## Giai đoạn 1. A1 Hồ sơ quan tâm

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

## Giai đoạn 2. A2 Bản tóm tắt vắng mặt

- [ ] `assistant/digest.py`: `record_visit`, chỉ ghi một lần mỗi phiên.
- [ ] `insights.weekly_signals`: tham số `since`, mặc định giữ hành vi cũ.
- [ ] `assistant/digest.py`: `absence_digest` (đếm, lọc hồ sơ, nhãn "Theo tuần kỳ").
- [ ] `render_digest` trong `dashboard/topics.py`, đặt trước `render_signals`, có nút "Đã xem".
- [ ] Test `tests/test_assistant_digest.py` và test hồi quy Excel/email trong `tests/test_signals.py`.

## Giai đoạn 3. A4 Câu hỏi chờ

- [ ] `assistant/watch.py`: `watch` (có kiểm tra từ chối và che PII), `unwatch`, `pending`, giới hạn mỗi người.
- [ ] `assistant/watch.py`: `answer_digest`, `prefilter` chỉ dùng embedding.
- [ ] `assistant/watch.py`: `recheck_after_publish` có hạn mức chi phí, `checked_run_id`, hết hạn.
- [ ] Gọi `recheck_after_publish` sau `index_after_publish`, bắt lỗi riêng.
- [ ] `dashboard/chat.py`: nút "Báo tôi khi có thông tin" và "Theo dõi câu hỏi này".
- [ ] `render_updates`: khối Câu hỏi của bạn, có Xem câu trả lời, Hỏi tiếp, Bỏ theo dõi.
- [ ] Trang Vận hành: bảng số câu chờ theo scope, quốc gia, loại.
- [ ] CLI `watch-recheck` và target Makefile.
- [ ] Test `tests/test_assistant_watch.py` theo tiêu chí mục 5 của spec, dùng client giả đếm số lần gọi.

## Giai đoạn 4. A5 Chuẩn bị nhanh

- [ ] `assistant/prep.py`: `parse_goal` khớp quốc gia, scope, chủ đề, loại số liệu, mẫu từ chối.
- [ ] `assistant/prep.py`: `prep_sections` dùng `fact_rows`, `fact_changes`, `pathways`, `coverage`, câu hỏi chờ, tình hình chủ đề nếu có.
- [ ] `briefs.markdown_brief`: nhận phần có tiêu đề, giữ đầu ra cũ khi không có phần mới.
- [ ] `briefs.render_draft`: khung Chuẩn bị nhanh, giữ các mục đã chọn.
- [ ] Test `tests/test_assistant_prep.py` theo tiêu chí mục 6 của spec.

## Giai đoạn 5. A3 Tình hình chủ đề

- [ ] `assistant/summaries.py`: schema, prompt (dữ liệu tách thành khối), `prompt_version`.
- [ ] `summarize_topics`: chọn chủ đề, chạy lại an toàn, kiểm chứng, hạn mức chi phí, lưu model và chi phí.
- [ ] Gọi sau publish khi `summary.enabled`. Target Makefile `topic-summaries`.
- [ ] `render_profile`: khối Tình hình hiện tại, nhãn "Mới" theo `summary_reads`, ghi lượt đọc.
- [ ] Thẻ chủ đề trong `render_updates`: câu đầu tiên.
- [ ] Test `tests/test_assistant_summaries.py` theo tiêu chí mục 7 của spec.

## Giai đoạn 6. Kiểm chứng và tài liệu

- [ ] `make lint`, `make test`, `make config`. Trên Windows không có `make` thì chạy lệnh Python tương đương như ghi trong `docs/product_workspace.md`.
- [ ] `make dry-run` với fixture, client giả, DB test và outbox. Kiểm tra Excel và email không đổi.
- [ ] Chrome fixture ở 1440, 1024, 390 px, sáng và tối, cho cả 5 phần mới. So với `design-system/preview.html`.
- [ ] Đo thời gian mở Cập nhật của tôi khi bật A1, A2, A4, so với số đo 14/11 (1,51–2,39 giây).
- [ ] Cập nhật `docs/product_workspace.md` (cách dùng), `docs/README.md`, `docs/requirements_traceability.md` nếu liên quan FR, và `docs/mvp_status.md`.
- [ ] Ghi rollback: tắt `dashboard.personal_assistant` và `assistant.summary.enabled`. Migration `0010` chỉ thêm bảng nên có thể để nguyên.
- [ ] Báo lệnh đã chạy, kết quả và phần chưa kiểm chứng (dữ liệu thật, chi phí provider thật, pilot).
