# Rà soát luồng E2E của MVP

## Giảm lỗi LLM, lọc cộng đồng và khảo sát ranking ngày 10/11/2026

Bằng chứng trước khi sửa: lượt 09/11 lọc 2.229/2.231 bài chờ xử lý; `web_crawl` giữ 0/677,
`social_community` thu 2 bài. Với `cham_soc_sau_sinh`, 18/22 tin bị giữ là do verifier bác sau
khi trích xuất đã qua. Quyết định và phạm vi: [open_decisions.md](../open_decisions.md), mục
ngày 10/11/2026.

| Thay đổi | Chỗ sửa | Kiểm chứng |
| --- | --- | --- |
| Bài cộng đồng chỉ cần từ khóa scope | `filtering.py`, `scope_only_streams` | Test nhận và test vẫn chặn (ngoài scope, quá cũ, quá ngắn); bản sao kho 06/11: 10/10 bài cộng đồng thành ứng viên, luồng khác không đổi |
| Phân loại ngắn trước khi trích xuất | `OpenAIClient.triage`, `process.py`, `triaged_out` | Relevance 0 không gọi trích xuất, không tính vào tỷ lệ lỗi, không phân loại lại; phân loại lỗi vẫn trích xuất đầy đủ |
| Sửa một lần khi verifier bác | `OpenAIClient.complete_request/attempt` | Sửa thành công gắn "Cần kiểm tra"; verifier không thấy phản hồi sửa; tắt được bằng `max_repair_attempts: 0` |
| Cờ số liệu không có trong trích dẫn | `unsupported_numbers` trong `clients.py` | Chỉ gắn cờ, không bác; nhận số chữ, số Hán, tên tháng |
| Verifier model riêng tùy chọn | `OPENAI_VERIFIER_MODEL` | Mặc định cùng model |
| Lý do bị giữ | `held_by_reason` trong metrics, trang Xử lý AI, `make llm-diagnose` | Gate không đổi; chẩn đoán chỉ đọc và từ chối lượt fixture |
| Khảo sát trọng số ranking | `preference_survey.py`, `ranking_survey` | Mô phỏng 400 người: khôi phục trọng số 0,5/0,3/0,2 và phạt 0,25 trong ±0,1 |

Lệnh đã chạy (máy này chặn `make.exe` bằng Application Control nên gọi trực tiếp lệnh của
từng target): `ruff check .`, `ruff format --check .`, `mypy`, `bc02.cli config`, `pytest`
(**393 passed**), `bc02.cli dry-run` với `TEST_DATABASE_URL=sqlite:///data/llm_repair_dryrun_test_20261110.db`
(hai scope qua gate, Excel và email vào outbox).

Chưa kiểm chứng: hiệu quả trên dữ liệu thật (PostgreSQL không chạy lúc sửa nên chưa chạy
`make process` hay `make llm-diagnose` thật), độ chính xác của bước phân loại và của verifier
so với nhãn người, kết quả khảo sát thật.

## Chạy lại bước xử lý ngày 09/11/2026

`make process` trên kho PostgreSQL hiện có, lượt
`5d8806b1-dcc9-48a1-a6ba-1ba6c8d61567`, thử 44 cặp tin/scope, giữ 23 và
ghi chi phí 0,6770385 USD. Chăm sóc sau sinh có 8 tin, tỷ lệ lỗi 68%.
Ở cữ có 13 tin, tỷ lệ lỗi 31,6%. Mỗi scope có tin hợp lệ từ hai luồng và
100% tin có link. Cổng xuất bản giữ cả hai scope.

Đối chiếu kết quả lọc của Ở cữ trên kho đã thu: 112 bài web crawl và 18 bài
cộng đồng đều được đánh dấu ngoài scope. Chưa dùng nhãn người để đo số bài
lọc hoặc kiểm chứng nhầm.

`make lint`, `make config`, `make test` (356 test) và `make dry-run` đều qua.
Dry-run dùng SQLite test riêng và tạo Excel cùng email outbox.

## Đối chiếu BRD và chạy lại ngày 08/11/2026

Đối chiếu [AI-RPT-BC02 v1.1](../BRD_BC02_requirements.md), mục 3.2, 4 và 5,
với phạm vi trong [quyết định MVP](../open_decisions.md). Dashboard bổ sung một
đường xem dữ liệu đã qua publish gate và tải bản xem trước của báo cáo.

| BRD | Đường kiểm tra trong MVP |
| --- | --- |
| FR-01, FR-02 | Crawl nguồn đã duyệt, lưu văn bản, metadata và số liệu từng luồng. |
| FR-03, FR-05, FR-06 | Lọc ứng viên, gộp bằng BGE-M3, trích xuất và kiểm chứng OpenAI, gắn chiều, chấm điểm và kiểm tra gate theo từng scope. |
| FR-04 | Quyết định ngày 05/11 bỏ blocklist. Chốt host public, robots và giới hạn truy cập vẫn áp dụng. |
| FR-07 | Excel gồm `Danh sách tin` và `Tổng hợp kỳ`. Email tuần dùng job báo cáo. Bản tải từ dashboard dùng kỳ đã xuất bản của từng scope và không dùng suất gửi của tuần. |

- `make dry-run` qua trên PostgreSQL test riêng (`bc02_e2e_test_20261108`, migration
  `0007`). Hai scope đều qua gate, mỗi scope một tin. Đã đối chiếu hai sheet,
  dòng nhắc AI và email outbox đính kèm đúng file Excel. Chạy lại cùng tuần
  trả về bản ghi giao báo cáo cũ và giữ một email duy nhất trong outbox.
- `make crawl` thật kết thúc với trạng thái `collected` trên PostgreSQL. Lượt
  `e4f6d96e-21e9-46eb-90e8-a626db0fb9a7` tìm 4.290 link, tải 857 và lưu 623 bài mới.
  Có 52 nguồn bật thuộc bốn luồng. Nguồn bị robots hoặc 403 vẫn được bỏ qua.
- `make process` thật tạo 35 embedding mới và thử enrich 43 cặp tin/scope.
  Lượt `efeca644-67d5-4555-b49a-4c4b59a71128` ghi 40 kết quả bị giữ trong bộ đếm
  `llm_errors`, chi phí xử lý ghi nhận 0,65198925 USD. Audit có cả phản hồi trích
  xuất chạm giới hạn đầu ra và kết quả bị verifier bác.

| Scope | Tin đạt liên quan | Tỷ lệ lỗi LLM (yêu cầu dưới 10%) | Luồng nguồn của tin đạt (yêu cầu ít nhất 3) | Kết quả |
| --- | ---: | ---: | ---: | --- |
| Chăm sóc sau sinh | 1 | 96% | 1 | Giữ |
| Ở cữ | 2 | 88,9% | 1 | Giữ |

Chưa có kỳ thật đạt gate để tạo Excel. Edge xác nhận trang E2E hiển thị hai scope
bị giữ và trang Báo cáo chưa cho tải Excel. `make report-status` xác nhận sổ gửi
thật chưa có bản ghi. Trên PostgreSQL test riêng, `make report` tạo một email
thông báo tuần không có tin trong outbox, không có file đính kèm, và chạy lại
cùng tuần không tạo email thứ hai. Mốc hai kỳ vận hành thật liên tiếp và SMTP
lần đầu vẫn chưa được xác minh.

### Môi trường và giao diện

- `make openai-check` qua. BGE-M3 hết bộ nhớ khi warm-up ở 8.192 token, sau đó
  `make embedding-check` trả vector 1.024 chiều ở mức 4.096 token. `compose.embedding.yml`
  mặc định dùng mức đã thử. TEI có thể cắt ngắn đầu vào dài theo ngân sách này.
- Trang Luồng E2E tách cấu hình, tiến độ, gate của lượt gần nhất và kỳ đang dùng
  của từng scope. Nút chạy kiểm tra BGE-M3 trước khi crawl. Nút mở Báo cáo tuần
  dẫn tới Excel và email xem trước khi có dữ liệu đã xuất bản.
- `make lint`, `make config` và `make test` đều qua (333 test, 28 cảnh báo deprecation).
  Kiểm tra Edge ở 1.440 px và 390 px xác nhận bố cục vừa chiều ngang và mở được Báo cáo.

## Rà soát ngày 06/11/2026

MVP đã có luồng chức năng nhưng **chưa nghiệm thu vận hành thật**. Đợt này ưu tiên sửa
lỗi làm mất kỳ đang hiển thị, gây nhầm trạng thái và cản kiểm thử trên Windows.
Không thay nguồn, scope, provider, ranking hoặc ngưỡng publish gate.

## Những phần đã hoàn thiện thêm

| Phần | Lỗi/rủi ro đã xác nhận | Thay đổi và bằng chứng |
| --- | --- | --- |
| DB fixture | `dry-run` từng chấp nhận mọi SQLite; lệnh `fixture` dùng DB vận hành, có thể ghi đè con trỏ kỳ publish | Hai lệnh dùng DB test riêng, kiểm tra tên DB/file, chặn cùng `DATABASE_URL` trước migration; API fixture từ chối DB chứa lượt thật; test giữ nguyên con trỏ publish |
| Gộp tin | Truy vấn Article không tách fixture/thật | Chỉ xét Article cùng loại dữ liệu với RawDocument đầu vào; test vector giống nhau cũng không gộp chéo |
| Kết quả crawler | Lỗi xuất ledger có thể làm mất số đếm của nguồn đã commit; lỗi xuất JSONL cuối xảy ra sau khi đánh dấu thành công | Lưu số đếm ngay sau commit, xuất metadata trước thành công; lưu `failure_type`, phân biệt hủy với thất bại; test lỗi cả hai file và chạy lại không tải trùng |
| Email fixture | Provider SMTP trên máy làm fixture báo lỗi thay vì vào outbox | Fixture luôn chọn outbox, không khởi tạo SMTP; test client giả |
| Đối soát giao báo cáo | Ledger có trạng thái nhưng trang Vận hành chưa hiện; chưa có lệnh chỉ đọc | `make report-status`/`run.cmd report-status`; cảnh báo `pending`/`uncertain` trong dashboard; test chỉ đọc, không migrate/gửi, không lộ người nhận |
| Kiểm thử Windows | pytest lỗi tạo thư mục tạm trong sandbox mặc định | `make test` dùng `--basetemp=data/pytest`; có `PYTEST_ARGS` để chọn thư mục riêng; CI tách DB vận hành khỏi DB fixture PostgreSQL |

DB test phải có `test` trong tên file hoặc tên database, không chỉ trong tên thư mục.
Không trỏ `DATABASE_URL` và `TEST_DATABASE_URL` vào cùng một DB, kể cả DB có chữ `test`.
Guard nội dung fixture cũng chặn DB đã có lượt thật. Không tự xóa hoặc sửa DB cũ để qua guard.

## Bằng chứng hiện tại và phần chưa xong

Kiểm tra cấu hình, không in API key hoặc địa chỉ người nhận:

- 52 nguồn bật: 30 `newsletter_website`, 13 `web_crawl`, 5 `search_engine`, 4 `social_community`.
- OpenAI có key/model trong môi trường; lần rà soát này không gọi OpenAI thật.
- `EMBEDDING_PROVIDER=bge_m3` nhưng chưa có `BGE_M3_URL`.
- `EMAIL_PROVIDER=outbox`, chưa có danh sách nhận trong môi trường.
- Docker Linux engine chưa sẵn sàng (`docker compose ps` không tìm thấy named pipe).
- DB được chọn bởi môi trường là PostgreSQL; kiểm tra `SELECT 1` ngoài sandbox vẫn
  trả `OperationalError`, chưa kiểm chứng được pgvector/khóa trên PostgreSQL thật.
- Đọc riêng SQLite không migration: `data/bc02.db` có 103 bài thô, 0 Article;
  `data/a45_demo_20261106_073848.db` có 1.577 bài thô, 0 Article và chưa có kỳ publish.
  Đây là hai kho khác nhau, không cộng số lượng và không coi dữ liệu thu là kết quả AI.

| Ưu tiên | Phần còn thiếu | Điều kiện hoàn tất |
| --- | --- | --- |
| P0 | PostgreSQL/pgvector và BGE-M3 thật | Docker/WSL hoạt động, endpoint BGE trả vector 1024 chiều, migration và kiểm tra khóa trên DB test PostgreSQL qua |
| P0 | E2E thật theo từng scope | Đủ bài hợp lệ thuộc cả bốn luồng cho mỗi scope (từ 10/11/2026); chạy OpenAI/BGE thật, gate đạt và snapshot/Excel nhất quán; không hạ gate để có báo cáo |
| P0 | Hai kỳ vận hành thật liên tiếp (A5) | Hai tuần thật, retry/cache và chống trùng được quan sát; fixture hai tuần không thay điều kiện này |
| P1 | Naver và web search API | Naver cần làm rõ quyền lưu/xử lý AI; search cần chốt provider và key trước tích hợp; Bing RSS vẫn là đường tạm đã duyệt |
| P1 | Chất lượng A1–A4 | Nhãn người độc lập và metric lọc, gộp, relevance/ranking, nhận định có bằng chứng; AI chấm không phải ground truth |
| P1 | SMTP và D2/D5 | Chốt mẫu cột/nội dung/lịch, SMTP/người nhận; lần gửi đầu cần xác nhận theo AGENTS.md |
| P1 | Chất lượng nguồn | Đối chiếu bài ngắn/thiếu tiêu đề và ngày, theo dõi nguồn bị robots/403; chưa có bằng chứng để tự đổi ngưỡng hay bật nguồn khác |
| P2 | Nghiệm thu nghiệp vụ/pháp chế | Chốt topics/rubric, mục tiêu chất lượng, model/chi phí, quyền dữ liệu/retention và người trực vận hành |

Các lượt crawl `failed` cũ chưa có đủ log để kết luận nguyên nhân gốc. Thay đổi lần này
cải thiện trạng thái/khả năng chẩn đoán; không tuyên bố đã sửa nguyên nhân của mọi lượt cũ.
Model local học từ nhãn (hướng B), chatbot và đầu ra khác MVP không chặn hướng A.

## Quy trình đối soát email

1. Chạy `run.cmd report-status` hoặc mở Vận hành; ghi ID tuần, kênh gửi và trạng thái.
2. `sent` nghĩa là transport hoàn tất: outbox đã ghi file, hoặc SMTP đã chấp nhận thư.
   Trạng thái này không chứng minh người nhận đã đọc hoặc hộp thư cuối đã nhận.
3. `pending` có thể đang gửi hoặc tiến trình đã ngắt. Kiểm tra job còn chạy trước khi kết luận.
   `uncertain` nghĩa là transport lỗi sau khi có thể đã nhận thư.
4. Với outbox, kiểm tra đúng file `<delivery-id>.eml` và file Excel theo ledger. Với SMTP,
   nhờ người vận hành mail đối chiếu log theo tuần/thời điểm, người gửi/người nhận từ môi trường.
   Không ghi địa chỉ hoặc credential vào config/DB/ticket công khai.
5. Giữ ledger và bằng chứng đối soát; không xóa/reset hoặc chạy gửi thủ công để thử lại.
   Chưa có lệnh tự động giải quyết trường hợp không rõ, cũng không tự giải phóng quota tuần.
   Nếu cần gửi bù, phải có quyết định vận hành cụ thể trước một thay đổi được rà soát riêng.

## Lệnh kiểm chứng

```powershell
& .\.tools\gnumake\bin\make.exe 'PYTHON=.venv/Scripts/python.exe' lint config
& .\.tools\gnumake\bin\make.exe 'PYTHON=.venv/Scripts/python.exe' test
$env:TEST_DATABASE_URL='sqlite:///data/mvp_review_test_20261106.db'
& .\.tools\gnumake\bin\make.exe 'PYTHON=.venv/Scripts/python.exe' dry-run
```

Test dùng fixture/client giả, chặn mạng thật. Streamlit AppTest trên Windows cần IPC/socket
nội bộ nên bộ test được chạy ngoài sandbox sau khi cơ chế kiểm duyệt tự động cho phép.
Kết quả bản cuối:

- `make lint`: Ruff check/format và mypy đều đạt (54 source files).
- `make config`: đạt, hai domain pack.
- `make test`: **313 passed**, 28 cảnh báo deprecation của SQLAlchemy/Streamlit/pandas,
  91,95 giây. Tăng 19 test so với mốc 294 trước rà soát. Các test cũ về kho trộn dữ liệu
  được sắp lại để fixture chạy trước khi seed dữ liệu thật, phù hợp guard mới.
- `make dry-run`: DB test `data/mvp_review_test_20261106.db`, gate hai scope đều đạt;
  workbook đúng hai sheet, cả hai có dòng nhắc AI; email có một file Excel đính kèm và
  dòng nhắc, chỉ ghi outbox. Không gửi SMTP.
- `git diff --check`: đạt. Các kho thật được đọc bằng SQLite read-only, không migrate.

Chưa kiểm chứng trong đợt này: PostgreSQL/pgvector/khóa thật, BGE-M3, hai kỳ E2E thật,
SMTP, precision/recall bằng nhãn người và screenshot UI trên trình duyệt. AppTest đã kiểm
tra điều hướng và trạng thái/cảnh báo giao báo cáo. Không deploy hoặc commit dữ liệu/secret.
