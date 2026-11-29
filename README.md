# BC02 developer workspace

Dùng [mục lục theo công việc](docs/README.md) để tra tài liệu liên quan. [Spec MVP nội bộ](docs/MVP_spec.md)
tóm tắt phạm vi, publish gate, đầu ra và các điểm còn chờ nghiệm thu.

Nền Python 3.12 cho pipeline tuần và dashboard Streamlit. Dashboard và job tuần
chạy dữ liệu thật; thiếu điều kiện thì báo lỗi hoặc khóa chức năng, không thay bằng mock.
Fixture chỉ dùng trong test, `make dry-run` và lệnh `fixture` gọi tường minh.
Quyết định sản phẩm nằm trong [sổ quyết định](docs/open_decisions.md).
Tài liệu theo chủ đề: [Playwright](docs/playwright.md), [kế hoạch EDA](docs/eda_plan.md),
[rà soát nguồn 04/11/2026](docs/archive/source_review_2026-11-04.md).

Kế hoạch tiếp theo: [hai hướng triển khai BC02](docs/implementation/README.md), gồm bước thực hiện, bộ đo, nghiên cứu và lựa chọn local/API, SFT/DPO. Hướng A ưu tiên hoàn thiện MVP; hướng B nghiên cứu sau khi có nhãn người.

Rà soát MVP và phần còn thiếu ngày 06/11: [checklist hoàn thiện](docs/archive/07_mvp_review.md).
`make test` dùng thư mục tạm `data/pytest` để chạy trên Windows; có thể ghi đè bằng
`PYTEST_ARGS`. `dry-run` và `fixture` dùng `TEST_DATABASE_URL` (mặc định
`sqlite:///data/bc02_test.db`), bắt buộc khác `DATABASE_URL` và có `test` trong tên DB/file.
Fixture bị từ chối nếu DB đã chứa lượt thật; không dùng để làm đầy dashboard thật.
`run.cmd report-status` hoặc `make report-status` chỉ đọc ledger giao báo cáo, không migrate
hay gửi thư. Trang Vận hành hiển thị trạng thái và cảnh báo tuần cần đối soát.

Từ 10/11/2026, xử lý AI có bước phân loại ngắn trước khi trích xuất và cho sửa lại một lần
khi verifier bác (xem `docs/open_decisions.md`). `run.cmd llm-diagnose` (hoặc
`make llm-diagnose`, thêm `--run-id <id>` qua `DIAGNOSE_ARGS`) chỉ đọc `enrichment_runs` của lượt
xử lý thật gần nhất, ghi JSON vào `data/evaluation/` với lý do bị giữ theo scope, ngôn ngữ và
loại lỗi claim. `make survey-design` và `make survey-fit` tạo và phân tích khảo sát so sánh cặp
cho trọng số ranking ([ranking_rationale.md](docs/ranking_rationale.md), mục 6.2); không có
Make thì gọi `.venv\Scripts\python.exe -m bc02.pipeline.preference_survey design|fit`.
Chưa có người trả lời thì `make survey-llm` cho LLM đóng vai các vai trò trong
`ranking_survey.llm_personas` (gọi OpenAI thật, chặn theo `llm_max_cost_usd`); kết quả là nhãn AI tạm thời.

Ngày 06/11/2026 đã triển khai A0: `run.cmd eda` (hoặc `make eda`) đọc DB được chọn bởi
`DATABASE_URL`, tạo báo cáo Markdown/JSON và CSV trong `data/eda/<ngày>/<lượt>/`.
Lệnh không migration, gọi mạng/AI, sửa dữ liệu hay gửi email. Kho SQLite cũ chưa có frontier
vẫn đọc được; không tự tạo DB khi đường dẫn sai. Tham số nằm ở `eda` trong `config/pipeline.yaml`.
Mẫu `review_samples.csv` giữ nhãn người để trống; trạng thái lọc không phải nhãn chuẩn.
Metadata quyết định từng lượt crawl mới nằm ở `data/crawl/<run_id>.links.jsonl`, tách khỏi
JSONL metadata bài đã lưu; không có toàn văn. Xem [kết quả A0](docs/archive/eda_review_2026-11-06.md).

A1–A3 có lệnh thực nghiệm riêng: `run.cmd evaluation-prepare` tạo bộ tham chiếu local;
`run.cmd evaluate --dataset "PATH_TO_ITEMS_JSONL"` replay F0 offline, thêm `--ai` để OpenAI
chấm theo rubric và `--semantic` khi BGE-M3 local đã sẵn sàng. Mặc định không đọc split test,
không ghi DB hoặc publish. `run.cmd source-audit` kiểm tra metadata RSS CDC/NHK qua policy.
Kết quả AI ghi rõ `origin: ai`; chưa có nhãn người thì chưa có precision/recall nghiệm thu.
Lệnh, ngân sách, đầu ra và giới hạn ở [triển khai A1–A3](docs/archive/05_a1_a3_execution.md).

A4/A5 đã có truy vết claim về URL/đoạn nguồn, kiểm chứng theo claim, tái xử lý bài lỗi/hoãn
và cache kết quả verified của kỳ bị giữ. Nếu bản ghi bằng chứng từ snapshot nhập chỉ có
dữ liệu phục vụ hiển thị, lượt xử lý sẽ kiểm chứng lại bài trong ngân sách hiện hành và dùng
embedding đã lưu. CLI/web/scheduler dùng chung khóa DB cho xử lý và
delivery. Migration **0007** thêm trạng thái ledger trước khi gửi: `pending`, `sent`,
`uncertain`; trạng thái chưa rõ không tự gửi lại trong tuần. CLI tự migrate trước job;
DB cũ dùng trực tiếp qua API cần `make migrate` trước khi xử lý/báo cáo.
[Chi tiết A4/A5 và demo](docs/archive/06_a4_a5_execution.md).

## Web app và luồng E2E

Thanh bên mở trực tiếp từng trang trong bốn nhóm **Theo dõi thị trường**,
**Hỏi đáp & báo cáo**, **Vận hành hệ thống** và **Tài liệu**. Bộ lọc và ô người
phản hồi nằm trong trang. Các liên kết `?page=` tiếp tục mở đúng chức năng.
[Cách dùng và rollback](docs/product_workspace.md).

- **Giới thiệu**: mô tả phạm vi, đối tượng sử dụng, đầu ra và các
  chức năng; cấu hình đang áp dụng (chỉ đọc, không hiện bí mật), tài liệu và slide nhúng.
- **Vận hành → Chạy pipeline**: bấm **Chạy toàn bộ luồng E2E** để thu thập từ nguồn đã duyệt,
  xử lý bằng OpenAI/BGE-M3 thật, kiểm tra publish gate và chuẩn bị báo cáo. Cả lượt
  giữ chung khóa với nút chạy từng bước trong dashboard. Hệ thống kiểm tra cấu hình và
  thử kết nối BGE-M3 trước khi thu thập. Nếu xử lý AI lỗi, bài đã thu vẫn có thể dùng
  để chạy lại bước AI. Trang hiển thị gate của lượt gần nhất và kỳ Dashboard/Excel
  đang dùng cho từng scope.
- **Thu thập dữ liệu**: chỉ chạy thu thập và lọc lại; xem phễu kết quả, tóm tắt kho
  đầu vào và danh sách nguồn được cấu hình. Bảng từng bài nằm ở **Kho bài đã cào**. Không gọi AI. Nút tiếp tục mở trang Xử lý AI.
- **Xử lý AI**: chỉ xử lý các bài đã thu; xem kết quả, lỗi, chi phí và kiểm tra kết nối
  BGE-M3. Không tự thu thập lại. Nút tiếp tục mở trang Kiểm tra xuất bản.
- **Kiểm tra xuất bản**: chọn **Kỳ xử lý** để xem kết quả gate, lý do bị giữ và kỳ mà
  dashboard/Excel dùng sau lượt đó cho từng scope. Trang chỉ xem, mặc định là kỳ mới nhất.
- **Tổng quan kỳ**: tab Kỳ hiện tại (chỉ số, biểu đồ, tin nổi bật từ snapshot đã xuất
  bản) và tab Xu hướng (số tin theo tuần và chủ đề qua các kỳ).
- **Danh sách tin**: tìm kiếm không dấu trong tiêu đề/tóm tắt/quốc gia, bộ lọc scope,
  kỳ, chiều, quốc gia, ngôn ngữ, tầng nguồn; sắp xếp và phân trang. Chọn một dòng
  trong bảng để mở thẻ tóm tắt, nút Nguồn, mục Chi tiết và nút phản hồi lưu DB.
  Số tin mỗi trang nằm trong
  `dashboard.stories_per_page` tại `config/pipeline.yaml`.
- **Vận hành → Nhật ký**: số liệu, lịch sử thật trong DB.
- **Báo cáo**: chọn kỳ hiện hành hoặc một tuần đã xuất bản theo giờ Việt Nam. Mỗi
  scope dùng lượt đã xuất bản gần nhất trong tuần được chọn. Xem email tổng hợp
  ngay trên trang, hoặc tải `.eml` cùng Excel hai sheet. Email nêu số tin theo kỳ và
  tóm tắt tin nổi bật kèm link. Bản xem trước không có người nhận và không chiếm
  lượt gửi của job báo cáo hằng tuần (`make report`).

Các nút bị khóa có lý do cụ thể. Không có dữ liệu đạt gate thì hiện trạng thái trống;
không tự nạp dữ liệu mẫu. Thu thập/xử lý trong giao diện hiện chạy đồng bộ: giữ trang
mở khi đang chạy. Từ A5 ngày 06/11, thu thập/xử lý/delivery dùng khóa DB chung cho
CLI, scheduler và các tiến trình dashboard; từng loại job có khóa riêng.
Vận hành điều phối chạy toàn bộ và
hiển thị tiến trình. Chuyển trang không tự chạy job. Kết quả đã thu/xử lý vẫn nằm trong
DB và có thể xem khi mở trang tương ứng.

Dashboard chỉ dựng nội dung của tab đang mở. Các trang đọc tin dùng lại dữ liệu
đã xuất bản tối đa 30 giây và làm mới khi có lượt xử lý hoàn tất hoặc bản dịch mới.
Tab và kỳ Báo cáo đã chọn được giữ khi đổi trang trong cùng phiên.

### BGE-M3 chạy local trên Windows

BGE-M3 biến văn bản thành vector để gộp các bài nói cùng một tin; OpenAI thực hiện
trích xuất và kiểm chứng tóm tắt. Dự án dùng BGE-M3 tự host, không thay bằng một
nhà cung cấp embedding khác. Xem [model chính thức](https://huggingface.co/BAAI/bge-m3).

Cấu hình `compose.embedding.yml` dùng image CPU chính thức của
[Hugging Face TEI](https://huggingface.co/docs/text-embeddings-inference/supported_models),
chạy một request mỗi lần, giới hạn 4 CPU / 6 GB RAM và chỉ mở cổng loopback.
Ngân sách warm-up mặc định là 4.096 token (`BGE_M3_MAX_BATCH_TOKENS`). Mức 8.192
token từng làm tiến trình hết RAM khi khởi động trên máy pilot. Giới hạn thấp hơn
có thể khiến TEI cắt ngắn đầu vào dài. Cấu hình CPU không dùng VRAM của RTX 3050.
Lần đầu cần tải Docker image và model vài GB. Docker volume giữ cache model qua
các lần khởi động.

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

Cấu hình hiện có bốn luồng nguồn đang bật. Để qua publish gate, **từng scope** cần có tin
đã xác minh từ ít nhất 3 trong 4 luồng, với ngày đăng trong 42 ngày trước kỳ.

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
# Chatbot (trang Hỏi đáp, make chat); để trống thì dùng OPENAI_MODEL và giá ở trên.
OPENAI_CHAT_MODEL=gpt-4o-mini
OPENAI_CHAT_INPUT_USD_PER_MILLION=0.15
OPENAI_CHAT_OUTPUT_USD_PER_MILLION=0.60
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
run.cmd dashboard
```

Trang **Kho bài đã cào** là hub kiểm tra đầu vào: tìm tiêu đề/nguồn/URL, lọc đồng thời
nguồn, ngôn ngữ, luồng, khu vực nguồn, scope sơ bộ, kết quả lọc, trạng thái AI và khoảng
ngày thu thập. Mặc định hiện mọi trạng thái, có thẻ bài hoặc bảng, sắp xếp và phân trang.
Lọc trên toàn bộ metadata trong DB trước khi phân trang, không giới hạn ở preview 100 dòng.
Nút làm mới chỉ đọc lại DB; nút xóa bộ lọc trả về toàn kho. Không tự chạy crawler hay AI.
Link trực tiếp: `http://127.0.0.1:8501/?page=Kho%20b%C3%A0i%20%C4%91%C3%A3%20c%C3%A0o`.

Giao diện BC02 áp dụng khung Inset, màu slate và font Inter từ
[Shadcn Admin](https://shadcn-admin.netlify.app/). Nút **Bố cục** cho phép chọn
Inset, Floating hoặc Sidebar và chọn chế độ mở, thu thành icon hoặc toàn màn hình.
Dùng `Ctrl+B` để thu/mở thanh bên và `Ctrl+K` để tìm trang. Quy tắc và phép đo
nằm trong [DESIGN.md](DESIGN.md), token và CSS nằm trong `design-system/`.
Mở menu ba chấm góc trên bên phải để chọn **Dark**, **Light** hoặc **System**
theo cài đặt của thiết bị.
Font có giấy phép OFL và được đóng gói cục bộ. Khi sửa theme, khởi động lại
Streamlit để tránh module/CSS còn trong cache của phiên cũ.
Mở `design-system/preview.html` để thử các kiểu bố cục và xem token, thành phần.
`design-system/comparison.html` lưu đối chiếu từ phiên bản thiết kế trước.

Để xem riêng 1.200 bài thật từ lượt kiểm tra crawler ngày 05/11 (không gộp vào DB cũ):

```bat
set "DATABASE_URL=sqlite:///data/crawl_smoke_test_20261105.db"
run.cmd dashboard
```

DB này chỉ tồn tại trên máy đã chạy lượt kiểm tra. Không tự tạo dữ liệu mẫu nếu kho trống.
Hub chỉ hiển thị metadata, không hiện toàn văn hay tóm tắt chưa xuất bản.

Ngày 06/11/2026 bổ sung cộng đồng công khai theo yêu cầu người dùng: Mamari QA, Hello Bacsi
(sức khỏe phụ nữ, nuôi dạy con), MarryBaby chăm sóc mẹ sau sinh. Trong hub, lọc **Luồng thu thập →
Mạng xã hội / Cộng đồng** hoặc chọn nguồn tương ứng. Crawler chỉ giữ nội dung bài chính,
không lưu câu trả lời/bình luận hoặc thông tin tài khoản. Bài quá 42 ngày hay dưới 200 ký tự
vẫn bị loại theo cấu hình. [Rà soát và giới hạn từng nền tảng](docs/archive/social_source_review_2026-11-06.md).

Các nguồn đang bật đã được người dùng xác nhận; blocklist đã bỏ ngày 05/11/2026.
Dashboard in URL thực tế trong cửa sổ CMD, mặc định bắt đầu từ cổng 8501 và có thể chọn
cổng kế tiếp khi cổng đang bận. Giữ cửa sổ mở; nhấn Ctrl+C để dừng.
`run.cmd` không có đối số cũng mở dashboard. Chạy `run.cmd crawl` để thu thập thật một lượt,
`run.cmd crawl-loop` để thu thập liên tục 2 giờ/lần, `run.cmd crawl-status` để xem frontier.

Để xử lý đủ pipeline bằng OpenAI thật, cấu hình thêm dịch vụ BGE-M3 của bạn:

```dotenv
EMBEDDING_PROVIDER=bge_m3
BGE_M3_URL=http://127.0.0.1:8080
```

Endpoint này phải là server BGE-M3 đang chạy, hỗ trợ `POST /embed` và trả vector 1024 chiều.
Sau đó chạy `run.cmd process` để xử lý bài đã thu, hoặc `run.cmd live` để crawl rồi xử lý.
`openai-check` kiểm tra riêng kết nối OpenAI. Publish gate cần ít nhất 3 luồng có bài hợp lệ
cho từng scope trong 42 ngày trước kỳ. Pipeline chính theo Docker/PostgreSQL ở phần dưới.

## Giám sát BC02 trên Windows

Tác vụ `BC02 Local Monitor` trong Task Scheduler chạy mỗi 5 phút khi Windows hoạt động
và tài khoản cài tác vụ đang đăng nhập. Tác vụ ghi trạng thái, health check, CPU và RAM
của dashboard, PostgreSQL, scheduler `pipeline` và BGE-M3. Bộ giám sát đọc metadata của lần
thu thập, xử lý và giao báo cáo thật gần nhất rồi lưu kết quả trên máy.

```powershell
Get-Content .\data\monitor\latest.json
Get-ScheduledTaskInfo -TaskName 'BC02 Local Monitor'
.\.venv\Scripts\python.exe .\scripts\monitor_bc02.py
```

Dùng `checked_at` để kiểm tra độ mới của mẫu. Lịch sử nằm trong `data/monitor/YYYY-MM-DD.jsonl`.
`missing` nghĩa là thiếu container Compose cho dịch vụ đó. `http: unreachable` nghĩa là
phép kiểm tra cổng loopback từ Windows thất bại.

### Tracing AI bằng Langfuse

Để bật cho bản chạy local, đặt `LANGFUSE_TRACING_ENABLED=true` trong `.env` cùng
`LANGFUSE_BASE_URL`, `LANGFUSE_PUBLIC_KEY` và `LANGFUSE_SECRET_KEY` của project Langfuse.
Backend tự host cần Langfuse v4.59.0 trở lên. Docker Compose đọc cùng bộ biến khi tạo
container `dashboard` và `pipeline` từ bản build có SDK. `LANGFUSE_SAMPLE_RATE` lấy mẫu theo
tỷ lệ từ 0 đến 1. `LANGFUSE_TRACING_ENVIRONMENT` mặc định là `local`.

Trong Langfuse, lọc theo `bc02.chat.turn` để xem từng lượt hỏi và dùng mã phiên băm để nhóm
các lượt cùng hội thoại. `bc02.pipeline.process` có mã lượt xử lý và kết quả publish gate.
Các bước con ghi model, phiên bản prompt, token, chi phí USD, thời lượng, số lượng kết quả
hoặc mã lỗi tùy bước. BC02 chỉ đưa metadata vận hành vào trace. Prompt, câu hỏi, nội dung
nguồn, câu trả lời, tên người dùng và vector nằm ngoài dữ liệu trace.

Các test dùng HTTP giả và bộ nhận OpenTelemetry trong bộ nhớ để xác minh trace và kiểm tra
những trường được xuất. Đặt `LANGFUSE_TRACING_ENABLED=false` để tắt ở lần khởi động sau.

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
docker build -t project-dashboard:latest -t project-pipeline:latest .
docker compose -f docker-compose.yml -f compose.embedding.yml up -d --no-build
docker compose exec pipeline python -m alembic upgrade head
```

`docker build` tạo một image với hai tag `project-pipeline:latest` và
`project-dashboard:latest`. Build lại sau mỗi lần sửa `src/` hoặc `config/`. Không dùng
`docker compose up --build`: Compose 5.5 build qua bake và dừng với lỗi
`additional privileges requested: pass --allow=fs.read=Dockerfile`. `make build`, `make up`
và `make up-full` làm đúng các bước trên.

Nếu chạy nguồn có `render_js: true`, thêm `--build-arg INSTALL_BROWSER=true` vào
lệnh `docker build`. Image sẽ cài Chromium và các thư viện hệ thống cần thiết.

Trên máy chủ ARM64 như OCI Ampere A1, dùng thêm
`-f compose.arm64.yml` ngay sau `-f compose.embedding.yml`. Build image ứng dụng
trên máy chủ và đặt `BGE_M3_CONTAINER_URL=http://bge-m3:80` để dashboard và pipeline
dùng BGE-M3 qua mạng Compose. Các cổng ứng dụng mặc định bind vào `127.0.0.1`.
Proxy HTTPS cho dashboard đi qua cổng 8501 của máy chủ.

Dashboard chỉ cho phép hai tài khoản cố định `admin` và `demo`. Mật khẩu dùng
hash PBKDF2-SHA256 có salt riêng, lưu trong bảng `dashboard_accounts` của
PostgreSQL. Dùng các lệnh sau để đặt hoặc đổi mật khẩu. Lệnh nhập ẩn, áp dụng
migration và in số tài khoản đã ghi.

```powershell
docker compose exec dashboard python -m bc02.dashboard.auth set-password admin
docker compose exec dashboard python -m bc02.dashboard.auth set-password demo
```

Khi chạy trực tiếp bằng Python trên Windows, dùng
`.venv\Scripts\python.exe -m bc02.dashboard.auth set-password admin` và lặp lại cho
`demo`. Để chuyển hai hash cũ có sẵn trong `.env` sang `DATABASE_URL` và giữ mật
khẩu đang dùng, chạy `.venv\Scripts\python.exe -m bc02.dashboard.auth import-env`
trên máy có `.env` cũ. Lệnh chỉ thêm tài khoản còn thiếu. Sau khi cập nhật và
kiểm tra dashboard đọc PostgreSQL, có thể bỏ hai biến hash cũ khỏi `.env`.
Nếu dùng dashboard fixture, chạy lệnh đặt mật khẩu với `--fixture` trước
`set-password` để ghi thông tin đăng nhập riêng vào `TEST_DATABASE_URL`.

Workflow GitHub trong repo chỉ chạy kiểm tra. Khi triển khai bản có đăng nhập
lần đầu, đặt mật khẩu cho cả hai tài khoản trên PostgreSQL của môi trường đích
trước khi mở quyền truy cập dashboard. Việc push hoặc merge nhánh chỉ cập nhật
mã nguồn. Mật khẩu đang dùng được cập nhật bằng `set-password` trên đúng cơ sở
dữ liệu của dashboard.

URL gốc mở trang giới thiệu khi chưa đăng nhập. Chọn **Vào workspace** hoặc mở
`?view=login` để đăng nhập. Liên kết `?page=...` mở thẳng form đăng nhập và giữ
trang đích để workspace kiểm tra quyền sau khi xác thực. Nếu nhập sai mật khẩu,
form giữ tài khoản đã chọn và xóa ô mật khẩu để thử lại.

Giao diện mặc định là **Sáng**. Vào **Tôi → Thông tin cá nhân → Giao diện** để
chọn **Sáng**, **Tự động** hoặc **Tối**. Lựa chọn có hiệu lực ngay trong phiên
đăng nhập.

Muốn chuyển giữa `admin` và `demo`, mở **Hồ sơ → Thông tin cá nhân** rồi đăng xuất.
Từ trang giới thiệu, mở lại form đăng nhập và chọn tài khoản. Khu vực vận hành và
cài đặt người nhận báo cáo dành cho `admin`. Người dùng thử có thể đọc snapshot, hỏi Trợ lý và tải
báo cáo bằng `demo`. Hồ sơ `demo` dùng chung cho mọi người có mật khẩu tài khoản này.

PostgreSQL 16 có pgvector tại localhost:5432; dashboard tại
http://127.0.0.1:8501. Dashboard container tự migrate trước khi mở, không nạp fixture.
Không chia sẻ cổng ra mạng.
Biến cũ `DEMO_MODE` không còn chọn dữ liệu mẫu trên dashboard hay `make report`.

Trong trang **Thu thập dữ liệu**, bấm **Chạy thu thập thật** để đọc các nguồn đã bật. Thanh tiến
trình đếm số nguồn đã duyệt, hiển thị nguồn đang đọc/tải và kết quả từng nguồn
(tìm thấy, đã tải, giữ lại, lỗi). Kết quả lượt vừa chạy được giữ khi tương tác tiếp
trong cùng phiên. Bảng **Bài đã thu thập** hiện dữ liệu thật đã lưu: tiêu đề, link,
nguồn, ngày đăng/thu thập, ngôn ngữ, scope gợi ý và trạng thái xử lý.
Giới hạn số dòng ở `dashboard.collected_preview_rows` trong `config/pipeline.yaml`.
Đây là dữ liệu đầu vào để kiểm tra, chưa phải tóm tắt đã qua publish gate; không hiện toàn văn.

Nút **Chạy thu thập thật** chỉ mở khi danh sách nguồn có `review_status: approved` và có
nguồn đang bật. Nút chỉ thu thập vào kho thô, không tự gọi LLM hoặc
publish. User-Agent luôn có tên BC02. `CONTACT_EMAIL` là email liên hệ tùy chọn
cho chủ website; để trống vẫn thu thập được. Biến này không phải danh sách nhận báo cáo.
Nút **Xử lý AI thật và kiểm tra publish gate** gọi pipeline hiện có khi có
`LLM_PROVIDER=openai`, API key, model, đơn giá dương và `EMBEDDING_PROVIDER=bge_m3`
kèm `BGE_M3_URL`. Không có fallback sang fake LLM hoặc fake embedding.
Hai tab trong cùng tiến trình dashboard không được chạy thu thập hoặc xử lý đồng
thời trên cùng DB. Thu thập còn giữ khóa `collection` trong bảng `job_locks`, dùng chung với
scheduler, CLI và các tiến trình dashboard khác: khi lượt định kỳ đang chạy, nút báo bận.

Để migrate từ máy host, đặt `DATABASE_URL` như `.env.example`, rồi `make migrate`.
CLI và `run.cmd` tự nạp `.env` tại thư mục dự án; biến đã đặt trong CMD/môi trường
được ưu tiên hơn file. Cú pháp là `KEY=value`, có thể bọc giá trị bằng dấu nháy;
không nội suy biến và không thực thi lệnh shell. Comment bắt đầu ở đầu dòng bằng `#`,
không đặt comment sau giá trị trên cùng dòng. Compose tự đọc `.env`. Mật khẩu mặc định chỉ cho
DB local, thay trước khi vận hành. Không commit `.env`.

`make dry-run` mặc định migrate DB SQLite riêng `data/bc02_test.db`, chạy các scope
đang bật và ghi snapshot. Để kiểm chứng pgvector, đặt `TEST_DATABASE_URL` trỏ đến
PostgreSQL database có tên chứa `test`, rồi chạy lại. CI dùng PostgreSQL thật.
Không xóa hay reset DB khi chạy lại. `make migrate` tạo 10 bảng nghiệp vụ, frontier
`crawl_urls`, khóa `job_locks` và bảng quản lý phiên bản `alembic_version`. Sau khi kéo code mới,
chạy lại `make migrate` trước khi mở dashboard; migration 0004 thêm các cột Sheet 1 vào
`story_domains`, 0005 thêm bảng `report_deliveries`, 0006 thêm `crawl_urls` và `job_locks`.

Tạo database test một lần bằng `docker compose exec postgres createdb -U bc02 bc02_test`,
rồi đặt `TEST_DATABASE_URL=postgresql+psycopg://bc02:bc02_local@127.0.0.1:5432/bc02_test`
trong môi trường PowerShell trước khi chạy `make dry-run`.

## Các lệnh

| Lệnh | Công việc |
| --- | --- |
| `make setup` | Cài package dev và pre-commit |
| `make build` | Build bằng `docker build` và gắn tag `project-dashboard:latest`, `project-pipeline:latest` |
| `make up` | Build rồi chạy PostgreSQL và dashboard local |
| `make up-full` | Build rồi chạy đủ PostgreSQL, BGE-M3, pipeline và dashboard |
| `make migrate` | Alembic upgrade head |
| `make lint` | Ruff check, format, mypy strict |
| `make test` | Unit, integration offline |
| `make config` | Kiểm tra YAML, rubric, tham chiếu và trọng số |
| `make dry-run` | Chạy E2E bằng fixture và client giả trên DB test. Excel 4 sheet và email nằm trong `data/reports` và `data/outbox` |
| `make crawl` | Một lượt thu thập thật từ nguồn RSS/sitemap/web_list có `enabled: true` |
| `make crawl-loop` | Thu thập liên tục: một lượt ngay, sau đó mỗi `crawler.poll_interval_minutes` |
| `make crawl-status` | Số link trong frontier theo nguồn và trạng thái |
| `make browser-setup` | Cài Playwright và Chromium cho nguồn `render_js: true` (tùy chọn) |
| `make filter` | Lọc lại kho bài thật theo scope và tín hiệu thị trường, giữ nguyên văn bản gốc |
| `make process` | Gộp tin, LLM trích xuất + kiểm chứng, xếp hạng, publish gate cho bài thô chưa xử lý, rồi dịch phần chữ tiếng nước ngoài đã publish |
| `make translate` | Dịch sang tiếng Việt phần chữ tiếng nước ngoài của mọi kỳ đã publish (gọi OpenAI thật, có cache, chạy lại an toàn) |
| `make translate TRANSLATION_ARGS=--preview` | Đo độ phủ bản dịch theo kỳ, scope, ngôn ngữ và trường. Chế độ chỉ đọc, không gọi model. |
| `make index` | Tạo chỉ mục chatbot (BGE-M3 thật) cho tin đã publish và đoạn bài gốc của các tin đó; chạy lại an toàn. Chạy sau mỗi kỳ xuất bản mới, hoặc bấm "Cập nhật chỉ mục" ở trang Hỏi đáp |
| `make watch-recheck` | Kiểm tra câu hỏi chờ với lượt đã lập chỉ mục gần nhất. Dùng `WATCH_ARGS="--run-id <id>"` để chọn lượt. Lượt gọi chatbot dùng hạn mức ngày hiện có. |
| `make topic-summaries` | Tạo tóm tắt cho lượt đã publish gần nhất theo các cờ cấu hình. Chọn lượt bằng `SUMMARY_ARGS="--run-id <id>"`. Lệnh dùng provider đã duyệt và hạn mức riêng của từng loại tóm tắt. |
| `make entity-suggest` | Đọc tin đã xuất bản và in ứng viên thực thể cùng gợi ý alias từ BGE-M3. |
| `make cluster-label-export` | Xuất 200 cặp từ liên kết đã xuất bản vào `data/labels/cluster_pairs.csv` để người dùng gán nhãn. |
| `make cluster-evaluate` | Đọc CSV đã gán nhãn và báo precision/recall cho baseline và phương án hai bước. [Chi tiết](docs/product_workspace.md#đánh-giá-gộp-tin-đa-ngôn-ngữ-i8) |
| `make chat CHAT_USER=lan Q="..."` | Hỏi chatbot một câu từ dòng lệnh; chỉ ghi nhật ký trả lời, không lưu nội dung hội thoại |
| `make chat-terminal` (Windows: `.venv\Scripts\python.exe scripts\chat_terminal.py`) | Hỏi đáp nhiều lượt trên terminal theo đúng luồng của dashboard, DB chỉ đọc, không ghi nhật ký hay memory. Đổi setting tạm bằng `/set`, ghi kết quả vào `data/chat-terminal/` để so phương án trước khi áp dụng |
| `make live` | `crawl` rồi `process` trong một lệnh |
| `make backfill-crawl` | Một lượt thu thập tải lại link tới `BACKFILL_DAYS` ngày (mặc định 84), chỉ cho lượt này. Nguồn có `backfill_max_pages` đọc tới số trang đó thay cho `max_pages` |
| `make backfill-periods` | Dựng lại `BACKFILL_WEEKS` kỳ tuần quá khứ (mặc định 12), cũ trước mới sau; không tạo Excel/email |
| `make ranking-feedback` | Đọc phản hồi dashboard của tin đã publish thành `data/evaluation/feedback/items.jsonl` cho E5 |
| `make ranking-benchmark` | Chấm các phương án trọng số khai báo trước trên nhãn và khảo sát (minimax regret) |
| `make report` | Tạo Excel và email tuần này từ dữ liệu đã publish. Pilot ghi email vào outbox theo `delivery.outbox_only`. |

`make crawl` chỉ thu thập và lưu bài thô vào `raw_documents` (chưa enrich, chưa publish,
nên dashboard không hiển thị). Mọi request đi qua policy gate: chặn host không public kể cả sau
redirect (IP riêng, IP viết tắt như `127.1`, localhost, hostname một nhãn, hostname phân giải
ra địa chỉ nội bộ), robots.txt (trang lỗi HTML/JSON coi như không đọc được), 2 giây mỗi domain
kể cả khi chạy song song, 403 dừng nguồn, 429 theo `Retry-After`. Mỗi lần chạy ghi thêm
`data/crawl/<run_id>.jsonl` gồm tiêu đề, URL, ngày đăng và scope khớp từ khóa.
`CONTACT_EMAIL` có thể để trống; nếu điền thì được thêm vào User-Agent.

Cách bộ thu thập chạy (tham số trong `crawler` của `config/pipeline.yaml`):

- Tối đa `max_workers` nguồn chạy song song; mỗi domain vẫn 1 yêu cầu/2 giây.
- Frontier `crawl_urls` giữ mỗi link một dòng với trạng thái `stored`, `too_old`, `too_short`,
  `off_topic`, `denied`, `gone`, `failed` hoặc `budget`. Link đã xong không tải lại; `budget`
  (vượt `max_items_per_source`) và `failed` (dưới `max_fetch_attempts`) được lấy lại ở lượt sau,
  kể cả khi feed đã trôi mất link đó.
- `discovery_filter: none` tải mọi bài trong cửa sổ tuổi; lọc scope ở `filter`/`process`.
  Nguồn có `discovery_filter: scope_hints` chỉ tải mục có tiêu đề khớp scope.
- Ngày đăng: feed hoặc news sitemap trước, sau đó meta `article:published_time`/JSON-LD của trang;
  `details.date_source` ghi nguồn gốc ngày, ngày ở tương lai được gắn `date_flag: future`.
- Một bài hoặc một nguồn lỗi không dừng lượt chạy: lượt có nguồn lỗi là `partial`, lỗi DB là
  `failed`, lượt bị ngắt giữa chừng được đóng là `interrupted` ở lượt sau.
- Connector: `rss` (gồm feed tìm kiếm Bing News, `unwrap_param: url` lấy link bài gốc),
  `sitemap` (sitemap index, news sitemap, `include_paths`, `sitemap_children`) và `web_list`
  (`page_url` + `max_pages` cho phân trang).

Nguồn có `query_url` được đọc theo từng từ khóa trước feed chính (ví dụ tag feed
`/tag/{query}/feed/`). Bài từ feed theo từ khóa vẫn phải khớp scope trên toàn văn.
Trang Vận hành hiện `topical_rate` của từng nguồn để loại nguồn ít trúng chủ đề.

Lọc dữ liệu đã cào trên trang **Thu thập dữ liệu → Bài đã thu → Lọc lại dữ liệu đã cào**,
hoặc chạy `run.cmd filter` (`run.cmd filter --preview` chỉ xem thống kê, không ghi DB).
Lệnh dùng `DATABASE_URL` như dashboard; nếu dashboard chạy SQLite local thì đặt cùng URL
trước khi gọi, ví dụ `set DATABASE_URL=sqlite:///data/bc02.db` trong CMD.
`make filter FILTER_ARGS=--preview` là lệnh tương ứng khi dùng Make.

Bộ lọc chia bài thành **Ứng viên thị trường**, **Cần rà soát**, **Ngoài luồng xử lý**.
Từ khóa scope trực tiếp (`filter_terms` trong domain pack) phải xuất hiện cùng đoạn với
dấu hiệu dịch vụ/sản phẩm mới, đầu tư, giá/nhu cầu hoặc chính sách (`market_signals`).
Riêng luồng trong `scope_only_streams` (hiện là `social_community`) chỉ cần từ khóa scope,
vì bài hỏi đáp cộng đồng thể hiện nhu cầu nhưng hiếm khi có từ khóa thị trường (từ 10/11/2026).
Từ khóa khám phá rộng như `maternal health` không tự đủ để vào scope. Cụm `sau sinh nhật`
được bỏ qua khi dò `sau sinh`. Có scope nhưng thiếu tín hiệu thị trường thì giữ để rà soát.
Đây là danh sách ứng viên theo từ khóa, chưa phải kết luận liên quan hoặc xu hướng;
cần nhãn người để đo độ chính xác và khả năng bỏ sót ở E4/E9.

Kết quả lưu trong metadata `relevance_filter`, có lý do từng scope và dấu vân tay cấu hình.
Không xóa bài, không đổi kỳ đã publish, không gọi API hoặc gửi email. Đổi luật hoặc sang ngày
mới thì UI yêu cầu lọc lại để tránh dùng kết quả cũ. Mặc định chỉ xem ứng viên; có bộ lọc nhóm,
scope, tìm tiêu đề/URL và xem tất cả. Lọc trước giới hạn số hàng nên không che mất ứng viên cũ.
Collector chấm sơ bộ bài mới; `process` luôn lọc lại nội dung trước embedding và AI, cả với
bài cũ thiếu metadata. Bài cần rà soát/ngoài scope không chiếm ngân sách mô hình. Một cụm tin
chỉ gửi các bài đủ điều kiện cho scope đang chấm. Công thức ranking và publish gate giữ nguyên.

`make process` chỉ publish tin đã được LLM kiểm chứng lần hai với bài gốc
(`LLM_PROVIDER=openai`, đặt các biến `OPENAI_*` theo `.env.example`). Client giả
không kiểm chứng nên kỳ thật chạy bằng client giả luôn bị giữ lại. Mỗi kỳ gọi LLM
tối đa `llm.max_stories_per_scope` tin mỗi scope, ưu tiên tin nhiều nguồn và mới.
Scope cần tin đã xác minh từ ít nhất 3 luồng nguồn trong 42 ngày trước kỳ mới được publish.

Sau publish gate, `make process` dịch các trường hiển thị trên bản tin, thông số, số
liệu và nhận định có nguồn. Dashboard, Excel, email và Hỏi đáp đọc cùng lớp bản dịch
từ bảng `translations`. Snapshot giữ bản gốc để đối chiếu. Tên quốc gia ưu tiên
`country_aliases`, tên riêng dùng tên tiếng Việt hoặc phiên âm chuẩn khi có.

`translate-vi-v4` kiểm chữ nước ngoài còn sót, số liệu, đồng tiền, ngày và một số
điều kiện có thể đối chiếu trực tiếp. Danh sách `translation.foreign_terms` bổ sung
các cụm dễ bị sót trong câu trộn ngôn ngữ. Mỗi mục gửi đi kèm danh sách cụm chữ
Hàn/Hán/Kana cần dịch. Bản dịch còn chữ Hàn/Hán/Kana, cụm trong `foreign_terms` hoặc
cụm hai từ tiếng Anh trở lên bị loại; một từ mượn đứng riêng (protein, salon) được giữ.
Đặt `TRANSLATION_PROVIDER=gemini` cùng `GEMINI_API_KEY`, `GEMINI_MODEL` và hai giá token
`GEMINI_*_USD_PER_MILLION` trong `.env` để chỉ bước dịch dùng Gemini; để trống thì dùng OpenAI. Trường chưa có bản dịch đạt hiện trạng
thái **Đang chờ bản dịch tiếng Việt** và được thử lại. Email vẫn chạy theo lịch và
báo số tin còn chờ trong từng kỳ. Thẻ nguồn Hỏi đáp dùng tiêu đề tiếng Việt và link
nguồn khi đoạn trích còn ở ngôn ngữ gốc.

`make translate TRANSLATION_ARGS=--preview` (Windows: `run.cmd translate --preview`)
đếm mọi phiên bản tin đã xuất bản, kể cả tin thiếu bản dịch, cache lỗi hoặc cache
phiên bản cũ. Các số thiếu, lỗi và cũ có thể trùng trên cùng một tin. Khi cần dịch
bù, chạy `make translate` với provider đã duyệt. Lệnh chạy lại tiếp tục từ các
trường còn thiếu. Sau khi dịch bù, dùng `make index` để cập nhật chỉ mục Hỏi đáp
theo nội dung mới, rồi đo độ phủ lại. Bộ kiểm tự động phát hiện các lỗi xác định
được bằng quy tắc. Nghiệm thu dữ liệu thật gồm kiểm theo mẫu với nguồn gốc để xác
nhận nghĩa và các trường hợp dùng chữ Latin dễ nhầm.

Pipeline container (`schedule`) thu thập ngay khi khởi động rồi mỗi 2 giờ; lượt đang chạy thì lượt
kế bị bỏ qua. Cron 01:00 thứ Hai, `Asia/Ho_Chi_Minh`, từ domain pack chạy `process` rồi báo cáo
thật trên kho đã tích lũy. Job fixture kiểm thử phải gọi tường minh, không chạy trên DB nghiệp vụ.
Sheet 2 đếm link duy nhất xuất hiện lần đầu trong 7 ngày gần nhất theo luồng.

## Kiến trúc và giới hạn

`connectors/` chứa protocol discover/fetch, connector RSS, sitemap, web_list và parser fixture.
`policy/` kiểm host public trước mọi request và redirect, robots fail-closed, rate limit, 403/429.
`adapters/` chứa protocol AI và fake clients. `pipeline/` thực hiện extract,
normalize, dedup, embedding/merge, enrich JSON, rank, diversify, publish.
`story_domains` giữ điểm, chiều và snapshot riêng theo scope/kỳ. Publish pointer
ở `domains` chỉ đổi khi có tin hợp lệ, 100% tin có link, lỗi LLM dưới 10% và có tin từ ít nhất 3 luồng nguồn
trong cửa sổ 42 ngày. Scope không đạt tiếp tục hiển thị kỳ cũ.

Các trang **Vận hành**, **Thu thập dữ liệu**, **Xử lý AI** và **Kiểm tra xuất bản**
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

- Email liên hệ cho User-Agent là tùy chọn; blocklist đã bỏ theo quyết định ngày 05/11/2026.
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
