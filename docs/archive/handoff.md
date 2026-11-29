# Gói bàn giao BC02 cho Codex

> **LEGACY HANDOFF — PROPOSE ARCHIVE.** Các chỉ dẫn dựng workspace đầu tiên có thể không còn phù hợp với pipeline hiện tại. **Không chạy lại các bước init hoặc thay đổi trạng thái repo từ tài liệu này**. Đọc [docs/README.md](../README.md) và [implementation instructions](../implementation_instructions.md); `AGENTS.md` vẫn bắt buộc. Giữ file này cho audit cho đến khi archive được duyệt.

Gói này chứa quy tắc, thiết kế và cấu hình để Codex dựng workspace cho MVP dashboard, với 2 scope ở cữ và chăm sóc sau sinh.

## Cách dùng

1. Giải nén gói và mở terminal tại thư mục này.
2. Tạo git repo để Codex nhận đúng thư mục gốc:

   ```bash
   git init
   git add .
   git commit -m "Add BC02 project handoff"
   ```

3. Kiểm tra Codex đã đọc quy tắc dự án:

   ```bash
   codex --ask-for-approval never "Summarize the current instructions."
   ```

   Kết quả cần nhắc đến 2 scope, dashboard và quy tắc thu thập.

4. Mở Codex và dán nội dung trong `CODEX_START_PROMPT.md`.

## Nội dung gói

| File | Dùng để |
| --- | --- |
| `AGENTS.md` | Quy tắc Codex đọc trước khi làm |
| `CODEX_START_PROMPT.md` | Việc cần làm trong lần đầu, kèm tiêu chí hoàn thành |
| `docs/archive/design.md` | Thiết kế tool thu thập và kiến trúc E2E |
| `docs/research_plan.md` | Paper, thử nghiệm và dữ liệu đánh giá |
| `docs/open_decisions.md` | Điểm khác BRD, phê duyệt còn thiếu, giả định |
| `docs/BRD_BC02_requirements.pdf` | Yêu cầu nghiệp vụ gốc |
| `config/domains/` | Cấu hình 2 scope |
| `config/rubrics/` | Tiêu chí chấm độ liên quan |
| `config/pipeline.yaml` | Tham số dùng chung |
| `config/sources.yaml` | Danh sách nguồn, hiện chỉ có khung |
| `config/blocklist.txt` | Danh sách cấm, đang chờ DPO và VinSOC |
| `.env.example` | Biến môi trường cần có |

## Cần có trước khi crawl thật

Phần dựng workspace không cần các mục này. Tuần 1 sẽ cần:

- Danh sách website bị cấm từ DPO và VinSOC
- Danh sách nguồn đã duyệt
- Khóa Naver API, LLM API và web search API
- Xác nhận của DPO về điều khoản nguồn

Danh sách đầy đủ nằm trong `docs/open_decisions.md`.
