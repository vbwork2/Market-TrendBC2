# BC02 developer workspace

Nền Python 3.12 cho pipeline tuần và dashboard Streamlit. Mặc định chỉ chạy fixture,
không gọi mạng thu thập, LLM hay API trả phí. Tài liệu bàn giao gốc ở
[docs/handoff.md](docs/handoff.md); quyết định sản phẩm nằm trong `docs/open_decisions.md`.

## Khởi động trên Windows 11

Cài Python 3.12, Git, GNU Make và Docker Desktop dùng Linux containers (WSL2).
Trong PowerShell tại thư mục dự án:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
make setup
make config
make lint
make test
make dry-run
```

Nếu PowerShell chặn activate, thêm `.venv\Scripts` vào PATH cho phiên hiện tại hoặc
truyền `make PYTHON=.venv/Scripts/python.exe ...`. Không cần đổi policy toàn máy.
`make setup` cài dependency và pre-commit. Test chặn socket thật; toàn bộ HTTP dùng
MockTransport. Dữ liệu mẫu dùng domain `.invalid` và không phải nguồn thật.

## Docker và database

```powershell
docker compose up --build -d
docker compose exec pipeline python -m alembic upgrade head
```

PostgreSQL 16 có pgvector tại localhost:5432; dashboard tại
http://127.0.0.1:8501. Dashboard container tự migrate và nạp fixture trước khi mở.
Không chia sẻ cổng ra mạng. Demo có nhãn rõ và chỉ đọc các kỳ fixture đã qua publish
gate; `DEMO_MODE=false` bị từ chối ở entry point nền này. `BLOCKLIST_APPROVED=false`
được giữ đến khi DPO/VinSOC duyệt; không dùng demo làm dashboard nghiệp vụ.

Trong trang **Luồng E2E**, bấm **Chạy thu thập mẫu** để chạy lại demo. Thanh tiến
trình đếm số nguồn đã duyệt, hiển thị nguồn đang đọc/tải và kết quả từng nguồn
(tìm thấy, đã tải, giữ lại, lỗi). Demo dùng 4 nguồn giả lập và client AI giả ngay cả
khi môi trường đã cấu hình provider thật; sau thu thập sẽ xử lý mẫu và kiểm tra
publish gate. Kết quả lượt vừa chạy được giữ khi tương tác tiếp trong cùng phiên.
Số liệu ở các bước E2E bên dưới vẫn là số liệu của các lượt chạy thật.

Ở chế độ nghiệp vụ, nút **Chạy thu thập** chỉ mở khi đọc được blocklist,
`BLOCKLIST_APPROVED=true`, danh sách nguồn có `review_status: approved`, có email
liên hệ thật và nguồn đang bật. Nút chỉ thu thập vào kho thô, không tự gọi LLM hoặc
publish. Hai tab trong cùng tiến trình dashboard không được chạy thu thập đồng
thời trên cùng DB. Giữ tab mở trong lúc chạy; chưa có hàng đợi nền hay khóa dùng
chung với scheduler/CLI hoặc giữa nhiều tiến trình dashboard.

Để migrate từ máy host, đặt `DATABASE_URL` như `.env.example`, rồi `make migrate`.
Không tự nạp `.env` trong Python; Compose tự đọc `.env`. Mật khẩu mặc định chỉ cho
DB local, thay trước khi vận hành. Không commit `.env`.

`make dry-run` mặc định migrate DB SQLite riêng `data/bc02_test.db`, chạy đủ hai
scope và ghi snapshot. Để kiểm chứng pgvector, đặt `TEST_DATABASE_URL` trỏ đến
PostgreSQL database có tên chứa `test`, rồi chạy lại. CI dùng PostgreSQL thật.
Không xóa hay reset DB khi chạy lại. `make migrate` tạo 10 bảng nghiệp vụ và bảng
quản lý phiên bản `alembic_version`. Sau khi kéo code mới, chạy lại `make migrate` trước
khi mở dashboard; migration 0004 thêm các cột Sheet 1 vào `story_domains`, 0005 thêm bảng `report_deliveries`.

Tạo database test một lần bằng `docker compose exec postgres createdb -U bc02 bc02_test`,
rồi đặt `TEST_DATABASE_URL=postgresql+psycopg://bc02:bc02_local@127.0.0.1:5432/bc02_test`
trong môi trường PowerShell trước khi chạy `make dry-run`.

## Các lệnh

| Lệnh | Công việc |
| --- | --- |
| `make setup` | Cài package dev và pre-commit |
| `make up` | PostgreSQL và dashboard local |
| `make migrate` | Alembic upgrade head |
| `make lint` | Ruff check, format, mypy strict |
| `make test` | Unit, integration offline |
| `make config` | Kiểm tra YAML, rubric, tham chiếu và trọng số |
| `make dry-run` | E2E fixture vào DB test, email và file Excel vào `data/outbox`, `data/reports` |
| `make crawl` | Thu thập thật từ nguồn RSS/web_list có `enabled: true` |
| `make process` | Gộp tin, LLM trích xuất + kiểm chứng, xếp hạng, publish gate cho bài thô chưa xử lý |
| `make live` | `crawl` rồi `process` trong một lệnh |
| `make report` | Tạo Excel và gửi email tuần này. `DEMO_MODE=true` dùng dữ liệu fixture; SMTP chỉ chạy với dữ liệu thật khi blocklist đã duyệt |

`make crawl` chỉ thu thập và lưu bài thô vào `raw_documents` (chưa enrich, chưa publish,
nên dashboard không hiển thị). Mọi request đi qua policy gate: blocklist kể cả sau
redirect, chặn host nội bộ (IP riêng, localhost, hostname một nhãn), robots.txt,
2 giây mỗi domain, 403 dừng nguồn, 429 theo `Retry-After`. Một bài lỗi chỉ bỏ bài đó.
Lệnh từ chối chạy khi `BLOCKLIST_APPROVED` khác `true`; muốn chạy thử khi chưa duyệt
thì truyền `make crawl CRAWL_ARGS=--allow-unapproved-blocklist`. Mỗi lần chạy ghi
thêm `data/crawl/<run_id>.jsonl` gồm tiêu đề, URL, ngày đăng và scope khớp từ khóa.
Đặt `CONTACT_EMAIL` là email liên hệ thật trước khi crawl.

Nguồn có `query_url` được đọc theo từng từ khóa trước feed chính (ví dụ tag feed
`/tag/{query}/feed/`). Bài từ feed theo từ khóa vẫn phải khớp scope trên toàn văn.
Trang Vận hành hiện `topical_rate` của từng nguồn để loại nguồn ít trúng chủ đề.

`make process` chỉ publish tin đã được LLM kiểm chứng lần hai với bài gốc
(`LLM_PROVIDER=openai`, đặt các biến `OPENAI_*` theo `.env.example`). Client giả
không kiểm chứng nên kỳ thật chạy bằng client giả luôn bị giữ lại. Mỗi kỳ gọi LLM
tối đa `llm.max_stories_per_scope` tin mỗi scope, ưu tiên tin nhiều nguồn và mới.
Scope cần ít nhất 3 luồng nguồn mới được publish; chỉ có RSS thì kỳ thật bị giữ.

Pipeline container chạy cron 01:00 thứ Hai, `Asia/Ho_Chi_Minh`, từ domain pack;
gọi fixture khi `BLOCKLIST_APPROVED` khác `true`, ngược lại chạy `crawl` rồi `process`. Chạy một job: `docker compose run --rm pipeline python -m bc02.cli fixture`.
Dashboard nghiệp vụ (`DEMO_MODE=false`) chỉ mở khi `BLOCKLIST_APPROVED=true`.

## Kiến trúc và giới hạn

`connectors/` chứa protocol discover/fetch và bốn parser fixture. `policy/` kiểm
blocklist trước mọi request và redirect, robots fail-closed, rate limit, 403/429.
`adapters/` chứa protocol AI và fake clients. `pipeline/` thực hiện extract,
normalize, dedup, embedding/merge, enrich JSON, rank, diversify, publish.
`story_domains` giữ điểm, chiều và snapshot riêng theo scope/kỳ. Publish pointer
ở `domains` chỉ đổi khi đủ link, không có URL bị cấm, lỗi LLM dưới ngưỡng và đủ
3 luồng nguồn. Không đạt thì snapshot kỳ cũ vẫn nguyên.

Trang **Luồng E2E** đọc qua interface `FlowData` trong `dashboard/data.py`: nguồn,
phễu thu thập, kho thô, xử lý AI, publish gate và kỳ đang hiển thị, kèm điều kiện chạy
thật. `DatabaseFlowData` là bản cài đặt đọc DB và `config/`; backend khác chỉ cần cài
đúng các hàm và dataclass của interface. Interface chỉ trả số đếm và cấu hình, không trả
tiêu đề hay văn bản của bài chưa qua publish gate. Mỗi kỳ ghi kết quả từng điều kiện
của publish gate vào `crawl_runs.metrics["gate"]`.

Dashboard chỉ truy vấn summary snapshot và link, không truy vấn toàn văn. Phản hồi
được ghi DB với scope/kỳ. Các khóa idempotency dựa trên URL chuẩn và hash nội dung.
Embedding giả 1024 chiều chỉ kiểm tra plumbing, không đánh giá chất lượng BGE-M3.
Adapter đọc `LLM_PROVIDER` (`fake` hoặc `openai`) và `EMBEDDING_PROVIDER` (`fake` hoặc
`bge_m3`) từ môi trường; giá trị khác bị từ chối. Model embedding thực tế và chi phí giả được lưu trong
snapshot cấu hình của kỳ chạy; kết quả LLM lưu model, prompt version và chi phí riêng.
Extraction/ranking dữ liệu thật, nhận diện ngôn ngữ, ngày đăng, tính độc lập nhà
xuất bản, seeding, xử lý mâu thuẫn và chất lượng tóm tắt cần thực nghiệm Tuần 1–4.
Không dùng điểm fixture làm bằng chứng chất lượng. Không có retention delete tự động.

## Đầu vào Tuần 1

- Blocklist được DPO/VinSOC duyệt và email liên hệ cho User-Agent.
- BO xác nhận hai scope/dashboard; Kinh doanh duyệt từ khóa, rubric, nguồn.
- DPO duyệt điều khoản và lưu trữ 90 ngày; cung cấp BRD đầy đủ nếu có.
- Nhà cung cấp LLM và web search được duyệt; secret cấp qua môi trường, không Git.
- Hai người gán nhãn; Docker Desktop đang chạy và DB test riêng.

Chỉ thêm nguồn thật, tích hợp provider, crawl thật hoặc deploy sau khi được xác nhận
theo `AGENTS.md`. Thử pack mới chỉ trong thư mục tạm của test, không thêm scope MVP.

## Kết quả kiểm chứng ngày 02/11/2026

Đã chạy Python 3.12, `make setup`, `make lint`, `make test`, `make config`,
`make migrate`, `make dry-run` và các hook pre-commit. Docker Compose khởi động được
PostgreSQL, scheduler và dashboard trên loopback; HTTP health trả 200.
PostgreSQL có 9 bảng nghiệp vụ và `vector(1024)`. Hai lần dry-run liên tiếp giữ
4 bài thô, 1 tin gộp, với điểm riêng cho hai scope; cả hai scope được publish.

Test giao diện dùng Streamlit AppTest, kiểm tra cả bốn trang và gửi phản hồi.
Có cảnh báo deprecation từ Streamlit/Pandas; không có test thất bại.
Chưa chạy workflow trên GitHub, crawl thật, API trả phí, BGE-M3 thật hoặc đánh giá
chất lượng bằng nhãn người. Không thay đổi tài liệu nguồn hay nguồn thật trong config.
