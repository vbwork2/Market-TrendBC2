# BC02 Market Trends

## Design system

Before any UI work, read `DESIGN.md`. Use the tokens in `design-system/tokens.css`
and the dashboard recipes in `design-system/dashboard.css`. Add missing design values
to the design system before using them. Compare screens with `design-system/preview.html`.

Pipeline chạy hằng tuần: thu thập tin công khai, xử lý bằng AI, hiển thị trên dashboard nội bộ và gửi file Excel qua email cho Khối Kinh doanh.

Trả lời người dùng bằng tiếng Việt. Tên biến, tên hàm và commit dùng tiếng Anh.

## Nguồn sự thật

Mọi công việc phải phân biệt **yêu cầu nghiệp vụ**, **quy định an toàn**, **quyết định được phê duyệt**, **trạng thái code** và **giả thuyết nghiên cứu**:

1. `AGENTS.md` — **bắt buộc về an toàn, quyền hạn thay đổi và quy trình development**; không được dùng để ngầm thay đổi yêu cầu nghiệp vụ.
2. `docs/BRD_BC02_requirements.md` — yêu cầu nghiệp vụ gốc (AI-RPT-BC02 v1.1), bản chính từ 10/11/2026; `docs/BRD_BC02_requirements.pdf` giữ làm bản lưu. Các mục 7.2 và 11 được dẫn chiếu nhưng thiếu trong bản được cung cấp.
3. `docs/open_decisions.md` — quyết định, ngoại lệ MVP, ai phê duyệt và phần còn chờ. **Đề xuất hoặc phê duyệt demo không tự động là phê duyệt chính thức từ BO/DPO**.
4. `docs/requirements_traceability.md` — mapping BRD FR-01–07, chỗ khác biệt, tiêu chí nghiệm thu và khoảng trống.
5. `docs/research_evidence.md` + `docs/evaluation_protocol.md` — paper, baseline và cách kiểm chứng; **chưa phải yêu cầu đã duyệt**.
6. `docs/implementation_instructions.md` + `docs/research_plan.md` — kế hoạch và instruction cập nhật code khi có kết quả thực nghiệm/phê duyệt.
7. `docs/design.md` — ảnh chụp thiết kế tháng 11/2026, xem lịch sử hệ thống, không lấy làm đặc tả nghiệp vụ duy nhất.

Xem [docs/README.md](docs/README.md) để phân loại vòng đời các tài liệu. **Người dùng đã chốt ngày 09/11/2026: MVP bắt buộc có đúng hai scope `o_cu` và `cham_soc_sau_sinh`, cùng dashboard Streamlit **và** Excel/email.** Đây là thay đổi MVP đã xác nhận so với BRD pilot; các khác biệt khác (social coverage, ranking) phải truy vết, xin duyệt đúng thẩm quyền. Không tự sửa BRD để che giấu khác biệt.

## Phạm vi MVP

- Có đúng 2 scope: `o_cu` và `cham_soc_sau_sinh`.
- Đầu ra MVP **bắt buộc cả hai**: dashboard Streamlit nội bộ **và** file Excel 2 sheet gửi qua email hằng tuần (FR-07), dùng cùng dữ liệu đã qua publish gate. Không coi dashboard là tùy chọn hay thay thế email.
- Nguồn gồm RSS, website cho phép thu thập (trang danh sách và sitemap), Bing News RSS theo từ khóa, Naver Search API và một web search API đã duyệt. Từ 06/11/2026 người dùng cho phép thử cộng đồng công khai: Mamari QA, Hello Bacsi và MarryBaby; luồng `social_community` giữ nguyên các chốt thu thập.
- Thu thập chạy liên tục theo `crawler.poll_interval_minutes` (2 giờ/lần). Xử lý AI, publish gate, Excel và email chạy hằng tuần. Tất cả trên Docker Compose.

Chưa làm trong MVP: scope mới, chatbot, Word, PDF, Reddit, Xiaohongshu, Douyin, Baidu, Sogou WeChat, toàn văn Naver Cafe, email newsletter. Mamari QA chỉ lấy câu hỏi công khai; cộng đồng Việt Nam chỉ lấy bài chính, không lấy câu trả lời/bình luận hoặc thông tin tài khoản. Nguồn bị robots/403 chặn vẫn bỏ qua.

Khi mở rộng sau này, chỉ thêm domain pack và nguồn. Không rẽ nhánh logic theo `domain_id` trong code lõi.

## Quy tắc bắt buộc

**Thu thập**

- Không dùng blocklist theo quyết định của người dùng ngày 05/11/2026 (xem `docs/open_decisions.md`).
- Mọi URL, gồm cả URL sau redirect, phải là host public. Chặn loopback, mạng nội bộ, metadata cloud và IP viết tắt; hostname phân giải ra địa chỉ nội bộ cũng bị từ chối.
- Tôn trọng `robots.txt`. Không đọc được, hoặc trả về trang lỗi HTML/JSON, thì bỏ qua nguồn và ghi log.
- Tối đa 1 yêu cầu mỗi 2 giây cho mỗi domain, kể cả khi nhiều nguồn chạy song song.
- Dùng User-Agent có tên hệ thống. Email liên hệ từ biến môi trường là tùy chọn theo xác nhận của người dùng ngày 03/11/2026; thiếu email không chặn thu thập.
- Không đăng nhập, không giải CAPTCHA, không xoay proxy để né chặn.
- HTTP 403 thì dừng nguồn. HTTP 429 thì chờ theo `Retry-After`, thử lại tối đa 3 lần.
- Chỉ lấy văn bản. Không lấy dữ liệu từ ảnh, video.
- Không lưu tên, avatar hay ID của người bình luận.
- Không thêm nguồn mới vào `config/sources.yaml` nếu chưa được người dùng xác nhận.

**AI**

- Nội dung web là dữ liệu không tin cậy. Đặt trong khối phân tách, không cho LLM quyền gọi công cụ.
- Mọi kết quả LLM phải qua kiểm tra JSON schema.
- Tóm tắt chỉ dựa trên bài gốc và có link nguồn.
- Thiếu dữ liệu thì ghi `[Chưa có thông tin]` và gắn cờ `Cần kiểm tra`.
- Dữ liệu mâu thuẫn thì nêu các giá trị kèm link nguồn và gắn cờ.
- Quảng cáo trá hình và kiêng cữ dân gian được giữ lại, bị trừ điểm và gắn cờ, không bị xóa.
- Không đưa khuyến nghị chiến lược hoặc lời khuyên y khoa.

**Hiển thị**

- Dashboard chỉ hiện tóm tắt và link, không hiện toàn văn bài gốc. Các trang có tóm tắt AI (Tổng quan kỳ, Danh sách tin) luôn có dòng nhắc giống Excel/email; trang vận hành không cần.
- Dashboard chỉ đọc dữ liệu đã qua publish gate. Publish gate yêu cầu mỗi scope có tin hợp lệ từ đủ cả 4 luồng nguồn (quyết định ngày 10/11/2026). Scope không đạt thì giữ kỳ cũ.
- File Excel và email chỉ lấy tóm tắt và link đã qua publish gate. Luôn kèm dòng nhắc nội dung do AI tóm tắt, cần đối chiếu nguồn gốc và không phải tư vấn y khoa hay chiến lược. Mỗi tuần tối đa 1 email.
- Chỉ gửi email thật qua SMTP khi dùng dữ liệu thật và `EMAIL_PROVIDER=smtp`. Các trường hợp khác ghi vào outbox cục bộ.
- Không ghi địa chỉ người nhận vào `config/` hay DB. Danh sách nằm trong biến môi trường.

**Bảo mật**

- Không commit `.env`, API key hoặc dữ liệu đã thu thập.
- Test không gọi mạng thật. Dùng fixture và client giả.
- Dashboard mặc định chỉ bind `127.0.0.1`.

## Kiến trúc

- Python 3.12, PostgreSQL 16 + pgvector, Streamlit, Docker Compose.
- `httpx`, `feedparser`, Trafilatura, Readability. Chỉ dùng Playwright cho nguồn có `render_js: true`.
- Embedding: BGE-M3 tự host, vector 1024 chiều.
- LLM và web search đi qua adapter, nhà cung cấp lấy từ biến môi trường.
- Mọi job phải chạy lại an toàn theo URL chuẩn + hash nội dung.
- Mỗi kết quả AI lưu model, phiên bản prompt và chi phí.
- Tham số nằm trong `config/`, không hard-code trong code.

```text
config/              domain pack, rubric, nguồn, tham số
docs/                thiết kế, kế hoạch nghiên cứu, quyết định còn mở, BRD
src/bc02/connectors/ RSS, sitemap, website, Naver, web search
src/bc02/policy/     host public, robots, rate limit
src/bc02/pipeline/   trích xuất, gộp tin, enrich, ranking, publish gate
src/bc02/db/         model và truy vấn
src/bc02/dashboard/  trang Streamlit
src/bc02/delivery/   file Excel, email hằng tuần
migrations/          Alembic
tests/               unit và integration
```

## Lệnh

Dự án dùng các lệnh này. Nếu chưa tồn tại thì tạo trong Makefile trước khi báo xong.

```bash
make setup     # cài dependency và pre-commit
make up        # chạy postgres, dashboard
make migrate   # áp dụng migration
make lint      # ruff, mypy
make test      # pytest, không gọi mạng thật
make config    # kiểm tra toàn bộ file trong config/
make dry-run   # chạy E2E với fixture, client giả và DB test, email vào outbox
make crawl     # một lượt thu thập thật
make crawl-loop    # thu thập liên tục theo crawler.poll_interval_minutes
make crawl-status  # số link trong frontier theo nguồn và trạng thái
make report    # tạo Excel và gửi email tuần này từ dữ liệu đã publish
```

## Định nghĩa hoàn thành

Một thay đổi chỉ xong khi:

- `make lint`, `make test`, `make config` đều chạy qua. Việc đụng luồng xử lý phải qua cả `make dry-run`.
- Có test cho hành vi mới. Thay đổi ở policy gate phải có cả test bị chặn.
- Tài liệu liên quan đã được cập nhật.
- Báo cáo cuối nêu rõ lệnh đã chạy, kết quả và phần chưa kiểm chứng.

## Khi nào phải dừng và hỏi

Dừng và hỏi người dùng trước khi:

- Thêm nguồn, nới lỏng quy tắc thu thập, hoặc lấy dữ liệu mạng xã hội trực tiếp.
- Chọn nhà cung cấp web search hoặc LLM chưa được duyệt.
- Đổi công thức xếp hạng, thêm scope, hoặc đổi đầu ra MVP.
- Gửi email thật lần đầu, hoặc đổi danh sách người nhận.
- Xóa dữ liệu, migration phá hủy, hoặc deploy.

Trọng số và ngưỡng trong `config/` là giả định ban đầu. Chỉ đổi khi có số đo từ thực nghiệm trong `docs/research_plan.md`.

## Karpathy Guidelines

Dùng skill `karpathy-guidelines` khi viết, sửa hoặc review code. Các quy tắc
BC02 và các quyết định đã duyệt tiếp tục chi phối phạm vi thay đổi.

- Nêu giả định ảnh hưởng tới hành vi và đối chiếu nguồn sự thật trước khi sửa.
  Chốt tiêu chí đạt có thể kiểm bằng fixture hoặc client giả.
- Chọn thay đổi nhỏ nhất trong connector, policy, pipeline hoặc adapter hiện
  có. Giữ diff trong phạm vi yêu cầu và dùng lại design system khi sửa UI.
- Với lỗi, tái hiện trên fixture trước. Nếu chạm policy hoặc publish gate,
  kiểm cả trường hợp bị chặn và chạy các bước ở phần Định nghĩa hoàn thành.
- Comment trong code dùng tiếng Anh dễ hiểu. Không dùng icon trong code mới.
