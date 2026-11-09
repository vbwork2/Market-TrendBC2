# Prompt khởi tạo cho Codex

> **LEGACY BOOTSTRAP PROMPT — DO NOT EXECUTE AS CURRENT IMPLEMENTATION TASK (review 09/11/2026).** File này mô tả bước khởi tạo workspace đã qua, không phải kế hoạch cập nhật theo BRD. Dùng `docs/implementation_instructions.md`, `docs/requirements_traceability.md`, `docs/evaluation_protocol.md` và `AGENTS.md` cho yêu cầu mới; chỉ lưu file này để truy vết trước khi archive.

Dán nguyên phần dưới đây vào Codex, sau khi đã mở thư mục dự án.

---

Đọc `AGENTS.md`, `docs/open_decisions.md`, `docs/design.md`, rồi lướt `docs/research_plan.md`.

Nhiệm vụ lần này là dựng workspace cho dự án BC02. Chỉ làm phần nền, chưa crawl dữ liệu thật và chưa gọi API trả phí.

**Giữ nguyên:** `AGENTS.md`, `docs/`, `config/domains/`, `config/rubrics/`. Không thêm nguồn thật vào `config/sources.yaml`.

**Cần tạo:**

1. Dự án Python 3.12 với `pyproject.toml`, cấu trúc `src/bc02/` theo `AGENTS.md`, ruff, mypy, pytest, pre-commit.
2. `Makefile` có đủ các lệnh trong `AGENTS.md`.
3. `docker-compose.yml` gồm:
   - `postgres` dùng image pgvector
   - `pipeline` chạy job và cron theo giờ Việt Nam
   - `dashboard` chạy Streamlit, chỉ bind `127.0.0.1`
4. Loader cấu hình bằng Pydantic cho `pipeline.yaml`, `sources.yaml`, domain pack và rubric. `make config` phải báo lỗi khi:
   - tham chiếu `source_group` không tồn tại
   - file rubric không tồn tại
   - tổng trọng số ranking khác 1
   - chiều thông tin không hợp lệ
5. Alembic migration cho 9 bảng: `sources`, `crawl_runs`, `raw_documents`, `domains`, `articles`, `stories`, `story_domains`, `enrichment_runs`, `feedback`. Điểm và chiều thông tin nằm trong `story_domains` để một tin thuộc được nhiều scope.
6. `SourceConnector` protocol và 4 connector: `RssConnector`, `WebListConnector`, `NaverConnector`, `WebSearchConnector`. Lần này mỗi connector chỉ cần chạy được với fixture.
7. Policy gate đầy đủ: blocklist, kiểm tra lại sau redirect, robots.txt, rate limit theo domain, xử lý 403 và 429.
8. Adapter LLM và embedding, mỗi loại có một client giả cho test.
9. Khung pipeline theo đúng thứ tự trong `docs/design.md`, gồm publish gate và idempotency.
10. Dashboard có đủ 4 trang, bộ lọc và nút phản hồi, chạy với dữ liệu mẫu.
11. CI chạy `make lint`, `make test`, `make config`, `make dry-run`.
12. `README.md` mới cho lập trình viên. Đổi README hiện tại thành `docs/handoff.md`.

**Tiêu chí hoàn thành:**

- `docker compose up` chạy được `postgres` và `dashboard`.
- `make migrate` tạo đủ 9 bảng.
- `make dry-run` chạy hết luồng với cả 2 scope và ghi được kết quả vào DB test.
- Có test chứng minh:
  - URL trong blocklist bị chặn, kể cả sau redirect
  - thiếu `config/blocklist.txt` thì job dừng
  - robots.txt không đọc được thì nguồn bị bỏ qua
  - chạy lại không tạo bản ghi trùng
  - một tin thuộc được cả 2 scope với điểm riêng
  - publish gate không đạt thì scope giữ kỳ cũ
  - thêm một domain pack mẫu không cần sửa code lõi
- Dashboard không hiển thị toàn văn bài gốc.
- Không có secret trong git.

Làm theo từng commit nhỏ. Nếu gặp việc thuộc mục "Khi nào phải dừng và hỏi" trong `AGENTS.md`, hãy dừng và hỏi.

Khi xong, báo cáo ngắn bằng tiếng Việt: đã tạo gì, lệnh nào đã chạy và kết quả, phần nào chưa kiểm chứng, tui cần cung cấp gì để bắt đầu Tuần 1.
