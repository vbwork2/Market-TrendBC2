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

Để migrate từ máy host, đặt `DATABASE_URL` như `.env.example`, rồi `make migrate`.
Không tự nạp `.env` trong Python; Compose tự đọc `.env`. Mật khẩu mặc định chỉ cho
DB local, thay trước khi vận hành. Không commit `.env`.

`make dry-run` mặc định migrate DB SQLite riêng `data/bc02_test.db`, chạy đủ hai
scope và ghi snapshot. Để kiểm chứng pgvector, đặt `TEST_DATABASE_URL` trỏ đến
PostgreSQL database có tên chứa `test`, rồi chạy lại. CI dùng PostgreSQL thật.
Không xóa hay reset DB khi chạy lại. `make migrate` tạo 9 bảng nghiệp vụ và bảng
quản lý phiên bản `alembic_version`.

## Các lệnh

| Lệnh | Công việc |
| --- | --- |
| `make setup` | Cài package dev và pre-commit |
| `make up` | PostgreSQL và dashboard local |
| `make migrate` | Alembic upgrade head |
| `make lint` | Ruff check, format, mypy strict |
| `make test` | Unit, integration offline |
| `make config` | Kiểm tra YAML, rubric, tham chiếu và trọng số |
| `make dry-run` | E2E fixture vào DB test |

Pipeline container chạy cron 01:00 thứ Hai, `Asia/Ho_Chi_Minh`, từ domain pack;
hiện chỉ gọi fixture. Chạy một job: `docker compose run --rm pipeline python -m bc02.cli fixture`.
Không có production connector hay provider được chọn trong bản nền này.

## Kiến trúc và giới hạn

`connectors/` chứa protocol discover/fetch và bốn parser fixture. `policy/` kiểm
blocklist trước mọi request và redirect, robots fail-closed, rate limit, 403/429.
`adapters/` chứa protocol AI và fake clients. `pipeline/` thực hiện extract,
normalize, dedup, embedding/merge, enrich JSON, rank, diversify, publish.
`story_domains` giữ điểm, chiều và snapshot riêng theo scope/kỳ. Publish pointer
ở `domains` chỉ đổi khi đủ link, không có URL bị cấm, lỗi LLM dưới ngưỡng và đủ
3 luồng nguồn. Không đạt thì snapshot kỳ cũ vẫn nguyên.

Dashboard chỉ truy vấn summary snapshot và link, không truy vấn toàn văn. Phản hồi
được ghi DB với scope/kỳ. Các khóa idempotency dựa trên URL chuẩn và hash nội dung.
Embedding giả 1024 chiều chỉ kiểm tra plumbing, không đánh giá chất lượng BGE-M3.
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
