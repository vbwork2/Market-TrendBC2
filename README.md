# BC02 developer workspace

Nền Python 3.12 cho pipeline tuần và dashboard Streamlit. Dashboard và job tuần
chạy dữ liệu thật; thiếu điều kiện thì báo lỗi hoặc khóa chức năng, không thay bằng mock.
Fixture chỉ dùng trong test, `make dry-run` và lệnh `fixture` gọi tường minh. Tài liệu bàn giao gốc ở
[docs/handoff.md](docs/handoff.md); quyết định sản phẩm nằm trong `docs/open_decisions.md`.

## Web app và luồng E2E

- **Luồng E2E**: bấm **Chạy toàn bộ luồng E2E** để thu thập từ nguồn đã duyệt,
  xử lý bằng OpenAI/BGE-M3 thật, kiểm tra publish gate và chuẩn bị báo cáo. Cả lượt
  giữ chung khóa với nút chạy từng bước trong dashboard. Cấu hình của cả hai bước
  được kiểm tra trước khi thu thập; lỗi AI vẫn giữ dữ liệu đã thu để chạy lại bước AI.
- **Thu thập dữ liệu**: chỉ chạy thu thập, xem kho bài đầu vào, kết quả từng nguồn và
  danh sách nguồn được cấu hình. Không gọi AI. Nút tiếp tục mở trang Xử lý AI.
- **Xử lý AI**: chỉ xử lý các bài đã thu; xem kết quả, lỗi, chi phí và kiểm tra kết nối
  BGE-M3. Không tự thu thập lại. Nút tiếp tục mở trang Kiểm tra xuất bản.
- **Kiểm tra xuất bản**: xem kết quả gate, lý do bị giữ, điều kiện cấu hình và kỳ đang
  hiển thị của từng scope; không có thao tác bỏ qua gate hay xuất bản thủ công.
- **Tổng quan kỳ**: chỉ số, biểu đồ và tin nổi bật từ snapshot đã xuất bản.
- **Danh sách tin**: tìm kiếm không dấu trong tiêu đề/tóm tắt/quốc gia, bộ lọc scope,
  kỳ, chiều, quốc gia, ngôn ngữ, tầng nguồn; sắp xếp và phân trang. Các thẻ tin có
  link đối chiếu, cờ kiểm tra và phản hồi lưu DB. Số tin mỗi trang nằm trong
  `dashboard.stories_per_page` tại `config/pipeline.yaml`.
- **Xu hướng** và **Vận hành**: số liệu, lịch sử thật trong DB.
- **Báo cáo**: tải Excel hai sheet và email `.eml` đính kèm cùng file, chỉ lấy kỳ
  hiện hành đã qua publish gate của từng scope. Tải xuống không dùng bộ lọc thư viện,
  không gửi SMTP và không chiếm lượt gửi email hằng tuần. Email xem trước không có
  người nhận. Job gửi báo cáo hằng tuần vẫn dùng `make report` và quy tắc hiện có.

Các nút bị khóa có lý do cụ thể. Không có dữ liệu đạt gate thì hiện trạng thái trống;
không tự nạp dữ liệu mẫu. Thu thập/xử lý trong giao diện hiện chạy đồng bộ: giữ trang
mở khi đang chạy. Khóa chưa dùng chung với CLI, scheduler hoặc nhiều tiến trình.
Các chức năng có trang riêng trong sidebar; trang E2E chỉ điều phối chạy toàn bộ và
hiển thị tiến trình. Chuyển trang không tự chạy job. Kết quả đã thu/xử lý vẫn nằm trong
DB và có thể xem khi mở trang tương ứng.

### BGE-M3 chạy local trên Windows

BGE-M3 biến văn bản thành vector để gộp các bài nói cùng một tin; OpenAI thực hiện
trích xuất và kiểm chứng tóm tắt. Dự án dùng BGE-M3 tự host, không thay bằng một
nhà cung cấp embedding khác. Xem [model chính thức](https://huggingface.co/BAAI/bge-m3).

Cấu hình `compose.embedding.yml` dùng image CPU chính thức của
[Hugging Face TEI](https://huggingface.co/docs/text-embeddings-inference/supported_models),
chạy một request mỗi lần, giới hạn 4 CPU / 6 GB RAM và chỉ mở cổng loopback.
Đây là cấu hình khởi động để không dùng VRAM của RTX 3050; chưa đo tốc độ hay bộ nhớ
trên máy người dùng. Lần đầu cần tải Docker image và model vài GB; cache model nằm
trong Docker volume và được giữ qua lần khởi động sau.

Mở Docker Desktop với Linux containers, rồi chạy trong CMD:

```bat
cd /d D:\VSF\project
docker compose -f compose.embedding.yml up -d
docker compose -f compose.embedding.yml logs -f bge-m3
```

Chờ log báo dịch vụ sẵn sàng. Với dashboard chạy bằng `run.cmd`, đặt trong `.env`:

```dotenv
EMBEDDING_PROVIDER=bge_m3
BGE_M3_URL=http://127.0.0.1:8080
```

Nếu dashboard/pipeline chạy trong Docker Desktop, dùng
`BGE_M3_URL=http://host.docker.internal:8080` thay cho `127.0.0.1`. Nếu cổng 8080 bận,
đặt `BGE_M3_PORT` trong `.env` và cập nhật URL theo cổng đó. Khởi động lại dashboard
sau khi đổi `.env`, rồi chạy `run.cmd embedding-check` hoặc nút **Kiểm tra kết nối
BGE-M3** trên trang Xử lý AI. Lệnh gửi một chuỗi kiểm tra cố định đến endpoint và
kiểm tra vector 1024 chiều hữu hạn; không crawl hay gọi OpenAI.

Nguồn hiện vẫn chỉ đủ 1/3 luồng theo gate. BGE-M3 hoạt động không làm thay đổi
điều kiện xuất bản; kỳ thiếu luồng vẫn bị giữ và chưa có Excel nếu chưa từng có kỳ đạt.

## Chạy bằng CMD trên Windows

Mở Command Prompt. Các lệnh dưới đây dùng môi trường Python của dự án,
không cần activate hay GNU Make:

```bat
cd /d D:\VSF\project
if not exist .venv\Scripts\python.exe py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
if not exist .env copy .env.example .env
notepad .env
```

Điền API key riêng của bạn trong `.env`:

```dotenv
LLM_PROVIDER=openai
OPENAI_API_KEY=your-api-key
OPENAI_MODEL=gpt-5.4-mini
OPENAI_INPUT_USD_PER_MILLION=0.75
OPENAI_OUTPUT_USD_PER_MILLION=4.50
```

Model và đơn giá mẫu đối chiếu ngày 03/11/2026 với
[OpenAI Docs: GPT-5.4 mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini).
Nếu đổi model, cập nhật cả đơn giá. Tạo key ở
[OpenAI API keys](https://platform.openai.com/api-keys), không dán key vào chat hoặc Git.

```bat
run.cmd config
run.cmd openai-check
```

`openai-check` gửi đúng một request thật đến Responses API, kiểm tra JSON schema và
in `ok`, model, token usage, chi phí. Nhật ký không có key hoặc nội dung request,
lưu ở `data/openai_checks/*.json`; đường dẫn và hạn mức token nằm trong `config/pipeline.yaml`.
Lệnh này không cần DB, BGE-M3 hay crawl. HTTP 401 báo kiểm tra key, 403/404 báo quyền/model,
429 báo billing/quota/rate limit. Thiếu cấu hình thì trả mã lỗi, không dùng mock.

Để tiếp tục xem dữ liệu thật đã có trong DB SQLite local của phiên demo:

```bat
set "DATABASE_URL=sqlite:///data/bc02.db"
set "BLOCKLIST_APPROVED=true"
run.cmd dashboard
```

Blocklist và các nguồn đang bật đã được người dùng xác nhận trong phiên ngày 03/11/2026.
Dashboard in URL thực tế trong cửa sổ CMD, mặc định bắt đầu từ cổng 8501 và có thể chọn
cổng kế tiếp khi cổng đang bận. Giữ cửa sổ mở; nhấn Ctrl+C để dừng.
`run.cmd` không có đối số cũng mở dashboard. Chạy `run.cmd crawl` để thu thập thật.

Để xử lý đủ pipeline bằng OpenAI thật, cấu hình thêm dịch vụ BGE-M3 của bạn:

```dotenv
EMBEDDING_PROVIDER=bge_m3
BGE_M3_URL=http://127.0.0.1:8080
```

Endpoint này phải là server BGE-M3 đang chạy, hỗ trợ `POST /embed` và trả vector 1024 chiều.
Sau đó chạy `run.cmd process` để xử lý bài đã thu, hoặc `run.cmd live` để crawl rồi xử lý.
`openai-check` thành công chưa xác nhận BGE-M3 hoặc publish gate; nguồn hiện chỉ có 1/3 luồng
nên kết quả thật vẫn có thể bị giữ. Pipeline chính theo Docker/PostgreSQL ở phần dưới.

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
http://127.0.0.1:8501. Dashboard container tự migrate trước khi mở, không nạp fixture.
Không chia sẻ cổng ra mạng. Dashboard chỉ mở khi `BLOCKLIST_APPROVED=true`.
Biến cũ `DEMO_MODE` không còn chọn dữ liệu mẫu trên dashboard hay `make report`.

Trong trang **Thu thập dữ liệu**, bấm **Chạy thu thập thật** để đọc các nguồn đã bật. Thanh tiến
trình đếm số nguồn đã duyệt, hiển thị nguồn đang đọc/tải và kết quả từng nguồn
(tìm thấy, đã tải, giữ lại, lỗi). Kết quả lượt vừa chạy được giữ khi tương tác tiếp
trong cùng phiên. Bảng **Bài đã thu thập** hiện dữ liệu thật đã lưu: tiêu đề, link,
nguồn, ngày đăng/thu thập, ngôn ngữ, scope gợi ý và trạng thái xử lý.
Giới hạn số dòng ở `dashboard.collected_preview_rows` trong `config/pipeline.yaml`.
Đây là dữ liệu đầu vào để kiểm tra, chưa phải tóm tắt đã qua publish gate; không hiện toàn văn.

Nút **Chạy thu thập thật** chỉ mở khi đọc được blocklist,
`BLOCKLIST_APPROVED=true`, danh sách nguồn có `review_status: approved` và có
nguồn đang bật. Nút chỉ thu thập vào kho thô, không tự gọi LLM hoặc
publish. User-Agent luôn có tên BC02. `CONTACT_EMAIL` là email liên hệ tùy chọn
cho chủ website; để trống vẫn thu thập được. Biến này không phải danh sách nhận báo cáo.
Nút **Xử lý AI thật và kiểm tra publish gate** gọi pipeline hiện có khi có
`LLM_PROVIDER=openai`, API key, model, đơn giá dương và `EMBEDDING_PROVIDER=bge_m3`
kèm `BGE_M3_URL`. Không có fallback sang fake LLM hoặc fake embedding.
Hai tab trong cùng tiến trình dashboard không được chạy thu thập hoặc xử lý đồng
thời trên cùng DB. Giữ tab mở trong lúc chạy; chưa có hàng đợi nền hay khóa dùng
chung với scheduler/CLI hoặc giữa nhiều tiến trình dashboard.

Để migrate từ máy host, đặt `DATABASE_URL` như `.env.example`, rồi `make migrate`.
CLI và `run.cmd` tự nạp `.env` tại thư mục dự án; biến đã đặt trong CMD/môi trường
được ưu tiên hơn file. Cú pháp là `KEY=value`, có thể bọc giá trị bằng dấu nháy;
không nội suy biến và không thực thi lệnh shell. Comment bắt đầu ở đầu dòng bằng `#`,
không đặt comment sau giá trị trên cùng dòng. Compose tự đọc `.env`. Mật khẩu mặc định chỉ cho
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
| `make report` | Tạo Excel và email tuần này từ dữ liệu thật đã publish; mặc định ghi email vào outbox |

`make crawl` chỉ thu thập và lưu bài thô vào `raw_documents` (chưa enrich, chưa publish,
nên dashboard không hiển thị). Mọi request đi qua policy gate: blocklist kể cả sau
redirect, chặn host nội bộ (IP riêng, localhost, hostname một nhãn), robots.txt,
2 giây mỗi domain, 403 dừng nguồn, 429 theo `Retry-After`. Một bài lỗi chỉ bỏ bài đó.
Lệnh từ chối chạy khi `BLOCKLIST_APPROVED` khác `true`; muốn chạy thử khi chưa duyệt
thì truyền `make crawl CRAWL_ARGS=--allow-unapproved-blocklist`. Mỗi lần chạy ghi
thêm `data/crawl/<run_id>.jsonl` gồm tiêu đề, URL, ngày đăng và scope khớp từ khóa.
`CONTACT_EMAIL` có thể để trống; nếu điền thì được thêm vào User-Agent.

Nguồn có `query_url` được đọc theo từng từ khóa trước feed chính (ví dụ tag feed
`/tag/{query}/feed/`). Bài từ feed theo từ khóa vẫn phải khớp scope trên toàn văn.
Trang Vận hành hiện `topical_rate` của từng nguồn để loại nguồn ít trúng chủ đề.

`make process` chỉ publish tin đã được LLM kiểm chứng lần hai với bài gốc
(`LLM_PROVIDER=openai`, đặt các biến `OPENAI_*` theo `.env.example`). Client giả
không kiểm chứng nên kỳ thật chạy bằng client giả luôn bị giữ lại. Mỗi kỳ gọi LLM
tối đa `llm.max_stories_per_scope` tin mỗi scope, ưu tiên tin nhiều nguồn và mới.
Scope cần ít nhất 3 luồng nguồn mới được publish; chỉ có RSS thì kỳ thật bị giữ.

Pipeline container chạy cron 01:00 thứ Hai, `Asia/Ho_Chi_Minh`, từ domain pack;
bỏ qua lượt chạy khi `BLOCKLIST_APPROVED` khác `true`, ngược lại chạy `crawl` rồi `process`
và báo cáo thật. Job fixture kiểm thử phải gọi tường minh, không chạy trên DB nghiệp vụ.
Dashboard chỉ mở khi `BLOCKLIST_APPROVED=true`.

## Kiến trúc và giới hạn

`connectors/` chứa protocol discover/fetch và bốn parser fixture. `policy/` kiểm
blocklist trước mọi request và redirect, robots fail-closed, rate limit, 403/429.
`adapters/` chứa protocol AI và fake clients. `pipeline/` thực hiện extract,
normalize, dedup, embedding/merge, enrich JSON, rank, diversify, publish.
`story_domains` giữ điểm, chiều và snapshot riêng theo scope/kỳ. Publish pointer
ở `domains` chỉ đổi khi đủ link, không có URL bị cấm, lỗi LLM dưới ngưỡng và đủ
3 luồng nguồn. Không đạt thì snapshot kỳ cũ vẫn nguyên.

Các trang **Luồng E2E**, **Thu thập dữ liệu**, **Xử lý AI** và **Kiểm tra xuất bản**
đọc qua interface `FlowData` trong `dashboard/data.py`: nguồn,
phễu thu thập, kho thô, xử lý AI, publish gate và kỳ đang hiển thị, kèm điều kiện chạy
thật. `DatabaseFlowData` là bản cài đặt đọc DB và `config/`; backend khác chỉ cần cài
đúng các hàm và dataclass của interface. Interface trả số đếm, cấu hình và metadata bài
đã thu để kiểm tra, không trả toàn văn. Tóm tắt trên các trang báo cáo vẫn phải qua publish gate.
Mỗi kỳ ghi kết quả từng điều kiện
của publish gate vào `crawl_runs.metrics["gate"]`.

Dashboard truy vấn metadata bài đã thu và summary snapshot đã xuất bản, không truy vấn toàn văn. Phản hồi
được ghi DB với scope/kỳ. Các khóa idempotency dựa trên URL chuẩn và hash nội dung.
Embedding giả 1024 chiều chỉ kiểm tra plumbing, không đánh giá chất lượng BGE-M3.
Adapter chạy thật yêu cầu `LLM_PROVIDER=openai` và `EMBEDDING_PROVIDER=bge_m3`;
fixture luôn dùng client giả kể cả khi môi trường cấu hình provider thật.
Model embedding thực tế và chi phí được lưu trong
snapshot cấu hình của kỳ chạy; kết quả LLM lưu model, prompt version và chi phí riêng.
Extraction/ranking dữ liệu thật, nhận diện ngôn ngữ, ngày đăng, tính độc lập nhà
xuất bản, seeding, xử lý mâu thuẫn và chất lượng tóm tắt cần thực nghiệm Tuần 1–4.
Không dùng điểm fixture làm bằng chứng chất lượng. Không có retention delete tự động.

## Đầu vào Tuần 1

- Blocklist được duyệt; email liên hệ cho User-Agent là tùy chọn.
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
