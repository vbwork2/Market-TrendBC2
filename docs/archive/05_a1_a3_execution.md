# Triển khai A1–A3 ngày 06/11/2026

Người dùng yêu cầu tiếp tục A1/A2/A3 theo hướng AI Automation. Việc chấm vận hành được
thực hiện bằng rubric và model; gán nhãn người là nhánh kiểm chứng chất lượng, không chặn
việc xây và chạy automation. Không coi nhãn AI là ground truth hoặc thay nhãn người bằng
trạng thái `candidate/review/excluded`.

## A1: bộ dữ liệu và nhãn AI

`run.cmd evaluation-prepare` đọc snapshot chỉ đọc của DB hiện có, loại fixture, tạo
`data/evaluation/datasets/<version>/items.jsonl` và manifest. Version phụ thuộc đầu vào và
config; cùng đầu vào cho cùng version. Không xuất toàn văn: mỗi item tham chiếu ID/hash/URL,
nguồn, tiêu đề, ngày, ngôn ngữ, cohort, event và split. Corpus có giới hạn 200 bài theo
`evaluation.max_documents`, lấy vòng theo nguồn/cohort với seed cố định. Đây là mẫu chẩn
đoán, không dùng tỷ lệ hữu ích của mẫu như tỷ lệ toàn kho.

Legacy trước 03/11 được tách. Chưa có ngày bắt đầu C0 nên `corpus_start: null`, không tự
chia ngẫu nhiên thành train/test. Khi chốt ngày C0, bốn tuần đầu là `train_dev`, hai tuần
cuối là `test`; sự kiện xuyên ranh giới vào `boundary`. Gộp tự động ban đầu chỉ dựa trên
hash văn bản; chưa chứng minh các bài khác hash hoặc bản dịch là sự kiện khác nhau.

`run.cmd evaluate --dataset "PATH_TO_ITEMS_JSONL" --ai` dùng provider OpenAI đã chọn,
chấm riêng từng scope 0–3 theo rubric hiện có, gồm cả bài không vào shortlist F0. Mỗi lượt
tối đa 24 request/0,50 USD theo config riêng của thực nghiệm. Không thay ngân sách runtime.
Mỗi kết quả có nguồn gốc `ai`, model, phiên bản prompt, hash rubric, chi phí, chiều, lý do,
cờ và evidence; không điền `expected_output` bằng kết quả AI.

Lượt thật đầu với prompt v1 có 24 output đúng schema nhưng chỉ một kết quả qua kiểm tra
nguyên văn. V2 chia dữ liệu vào các đoạn có ID; model chọn ID, code sao chép đoạn gốc tối đa
120 ký tự làm evidence. ID không hợp lệ/dimension ngoài rubric vẫn bị giữ. Chọn đúng ID
không tự chứng minh đoạn được chọn hỗ trợ đúng điểm liên quan.

Cache thành công dựa trên hash nội dung/URL/scope/rubric/model/phiên bản prompt và giới hạn
đầu vào/đầu ra; thay ngân sách còn lại không làm mất cache. Kết quả không hợp lệ không được
cache thành nhãn thành công. Các output lỗi vẫn nằm trong mẫu số hoàn thành và chi phí;
không bị bỏ khỏi báo cáo. Có thể chạy tiếp từ cache theo cùng dataset.

`evaluation-import --dataset ... --labels ...` tạo version mới từ nhãn người, không sửa
version đầu vào. File nhãn JSONL có dạng:

```json
{"document_id":"ID","scope":"o_cu","event_id":"EVENT_REVIEWED","label":{"origin":"human","relevance":3,"evidence":"Exact source quote","annotator":"reviewer-1","rubric_version":"v1"}}
```

Chỉ dùng mục này khi thực sự có người chấm; importer từ chối `origin: ai`, scope lạ,
ID trùng và điểm ngoài 0–3. Runner kiểm tra evidence có trong bài trước khi tính metric.
Nhãn tham chiếu chỉ được đọc sau dự đoán, không đưa vào prompt hoặc embedding.

## A2: ngày, tiêu đề và kiểm tra nguồn

- Tách trực tiếp trường publication/update của feedparser, tránh alias mặc định khi đọc
  `updated_parsed`; ngày lỗi được giữ là thiếu, không làm hỏng cả feed.
- Metadata HTML phân biệt ngày đăng và ngày cập nhật; JSON-LD chỉ đọc article/WebPage hoặc
  `@graph`, không lấy ngày của comment/author. Ngày nhiều giá trị có cờ mâu thuẫn.
- Feed thiếu tiêu đề có thể bổ sung từ metadata HTML; lưu `title_source` để truy vết.
  Thu thập ghi `date_quality` publication/update fallback/missing. Không sửa kho cũ bằng
  suy đoán tiêu đề, ngôn ngữ hay ngày.
- `run.cmd source-audit` chỉ nhận RSS đang bật trong config, mặc định CDC và NHK; đi qua
  PolicyClient, robots, public host, redirect, 403/429 và rate limit. Đọc tối đa hai trang
  bài mỗi nguồn để kiểm tra metadata và độ dài, không lưu HTML/toàn văn hoặc sửa DB.

Đo thật ngày 06/11:

| Nguồn | Mục RSS | Mới nhất trong feed | Ngoài cửa sổ 42 ngày |
| --- | ---: | --- | ---: |
| CDC Newsroom | 1.844 | 22/09/2026 | 1.844 |
| NHK xã hội | 264 | 08/08/2026 | 264 |

CDC: hai bài mẫu trích được 5.001/3.299 ký tự, chỉ thấy ngày cập nhật ở HTML. NHK: một bài
mẫu trích được 513 ký tự, ngày HTML khác ngày feed; bài còn lại lỗi HTTP và được ghi nhận.
Đây là tình trạng các URL feed đang cấu hình tại thời điểm đo; không suy ra toàn website
không có bài mới, không tự đổi URL hoặc cửa sổ tuổi tin.

Naver/search provider và nguồn mới vẫn cần quyết định/điều khoản theo AGENTS.md. A2 không
lách các phụ thuộc này; chưa có phép đo extractor precision/recall/F1 trên văn bản chuẩn.

## A3: replay bộ lọc và gộp sự kiện

`evaluate` mặc định chỉ chạy F0 offline, không gọi mạng:

- F0: replay luật cùng đoạn hiện hành, kiểm tra tuổi/độ dài/URL/ngày và scope.
- F1 (`--semantic`): hợp F0 với cosine BGE-M3 so mô tả/rubric scope. Ngưỡng 0,5 chỉ là
  giả thuyết cho thực nghiệm trong `evaluation`, chưa có hiệu chỉnh hoặc thay luật runtime.
- F2 (`--ai --semantic`): ứng viên F1 được chọn theo điểm rubric AI, ngưỡng hữu ích 2 chỉ
  dùng trong báo cáo thử nghiệm. Việc chấm A1 vẫn có thể chạy khi chưa có BGE-M3.
- A3-C: chạy cùng ngưỡng/window gộp hiện hành trên vector cả bài và tiêu đề + đoạn sự kiện;
  xuất cả hai bản đồ cụm, không cập nhật bảng Article/Story hoặc con trỏ publish.

Vector phải đúng 1.024 chiều, hữu hạn, khác zero; thiếu/lỗi dịch vụ không dùng vector giả.
BGE gọi tuần tự, cache local theo model/nội dung. Đo precision/recall/F1/AP/confusion matrix
khi có nhãn người; AP xử lý nhóm điểm bằng nhau, mẫu số 0 để null. Merge metric pairwise,
B-Cubed và số gộp nhầm/bỏ sót chỉ dùng `event_origin: human`. Event theo hash không được
coi là ground truth gộp đa ngôn ngữ. Báo riêng số nhãn hợp lệ, số prediction thiếu và lỗi.

Mặc định chỉ đọc split `legacy/unassigned`; `train_dev` và đặc biệt `test` cần chọn tường
minh. Không tự chọn cấu hình thắng hoặc cập nhật ranking/gate qua kết quả thử nghiệm.

Docker Desktop đã được thử khởi động ở nền nhưng Linux engine chưa có named pipe; môi
trường còn thiếu `BGE_M3_URL`. Vì vậy F1/F2/A3-C thật còn chưa kiểm chứng. Test offline
kiểm tra được semantic rescue, chặn đầu vào và ghi nhận cùng chủ đề nhưng khác sự kiện.

## Lệnh và đầu ra

```bat
run.cmd evaluation-prepare
run.cmd evaluate --dataset "PATH_TO_ITEMS_JSONL"
run.cmd evaluate --dataset "PATH_TO_ITEMS_JSONL" --ai
run.cmd source-audit
```

Khi BGE-M3 local đã sẵn sàng và cấu hình đúng endpoint:

```bat
run.cmd evaluate --dataset "PATH_TO_ITEMS_JSONL" --ai --semantic
```

Các target Make tương ứng: `evaluation-prepare`, `evaluate EVALUATION_ARGS="..."`,
`evaluation-import EVALUATION_ARGS="..."`, `source-audit`. `--dataset` dùng đường dẫn JSONL
in ra bởi bước prepare, không phải đường dẫn DB. Mọi lệnh dùng `.env` hiện có, không in key.

Đầu ra ở `data/evaluation/runs/<UTC>/`: `summary.json`, `results.jsonl`, `report.md`,
`ai_labels.csv` (nguồn gốc AI rõ ràng, CSV chặn công thức từ dữ liệu nguồn). Báo cáo source
audit và cache tách riêng. Dữ liệu nằm trong thư mục được Git bỏ qua.

Đã chạy F0 trên toàn bộ kho chính 103 bài (206 lượt scope) và mẫu 200/1.228 bài kho crawler
(400 lượt scope, hai lượt chặn đầu vào). SHA-256 hai DB trước/sau không đổi. Thực nghiệm
không publish, ghi bảng xử lý, đổi nguồn, gửi SMTP hoặc tạo đầu ra MVP mới.

Thiết kế tách input/reference/metadata và không coi AI output là ground truth tham khảo
[Langfuse Academy: datasets](https://langfuse.com/academy/datasets). Dùng hướng dẫn của
skill langfuse; không cài SDK, tạo dataset live hoặc gửi dữ liệu tới Langfuse.

## Kết quả chạy cuối

A1 đã chấm đủ 206 lượt scope trên 103 bài kho chính bằng OpenAI thật. Nguồn gốc model
được audit là `gpt-5.4-mini-2026-03-17`, provider/model cấu hình không đổi. V2 chọn đoạn
nguồn theo ID; các lần schema/evidence lỗi được giữ trong audit/chi phí và chạy lại có
giới hạn, không đổi nhãn lỗi thành 0. Không có nhãn người hoặc metric nghiệm thu.

| Scope | Điểm 0 | Điểm 1 | Điểm 2 | Điểm 3 | Tổng lượt chấm |
| --- | ---: | ---: | ---: | ---: | ---: |
| Chăm sóc sau sinh | 95 | 6 | 1 | 1 | 103 |
| Ở cữ | 96 | 6 | 0 | 1 | 103 |

Đây là phân phối dự đoán AI trên kho có 100 bài legacy, không phải precision hoặc số sự
kiện độc lập. Điểm 0 không xóa bài hoặc thay đổi kho gốc. Các lần gọi runner có audit:
268 request, 0,568107 USD, gồm thử prompt v1, kết quả bị giữ và lượt lặp do sửa cache.
Chi phí các nhãn thành công đang dùng là 0,436287 USD; không dùng con số này thay tổng
chi phí thử nghiệm. Các request chẩn đoán chạy ngoài runner không nằm trong tổng runner.

Chạy lại toàn bộ 206 lượt với cache cuối: **0 request mới**, 0 USD mới, SHA-256 DB không đổi.
Cache không phụ thuộc ngân sách còn lại; test hồi quy kiểm tra giảm ngân sách giữa batch.

Artifact local (không commit):

- [Báo cáo cuối](../../data/evaluation/runs/20261106T002116921624Z/report.md).
- [206 nhãn AI, CSV](../../data/evaluation/runs/20261106T002116921624Z/ai_labels.csv).
- [Metadata/metric cuối](../../data/evaluation/runs/20261106T002116921624Z/summary.json).
- [Kiểm tra nguồn CDC/NHK](../../data/evaluation/source_audits/20261106T000130092412Z/summary.json).
- [Dataset 103 bài](../../data/evaluation/datasets/985f2c9831a3e2457e69ae053b8050566f8c63fc0025a270f5642515f4cda245/items.jsonl).
- [Dataset mẫu 200 bài kho crawler](../../data/evaluation/datasets/30fd93f9ace70b1d3f35ac5cb2b1b16a4598b376def29446c877be470f109120/items.jsonl).

Bộ kiểm tra cuối: `make lint` (Ruff/format/mypy 53 source files), `make config` (hai scope),
`make test` (**272 test, 28 cảnh báo deprecation, 68,70 giây**) và `make dry-run` đều đạt.
Pytest chạy ngoài sandbox để AppTest Streamlit dùng IPC/socket nội bộ Windows; fixture
vẫn chặn mạng thật. Thư mục test là `data/pytest_a123_final_full_20261106_b`, DB dry-run
riêng `data/a123_final_dryrun_test_20261106.db`; Excel/email fixture chỉ vào outbox.

Các ca mới gồm nguồn robots chặn, source audit từ chối nguồn chưa bật, ngày sửa/đăng và
comment khác nhau, trích xuất năm ngôn ngữ, nhãn schema/evidence không hợp lệ, cache và
ngân sách, prompt injection, provenance nhãn người, event split leakage, test split giữ
riêng, chặn URL nội bộ và gộp nhầm hai sự kiện khác nhau.

Người dùng xác nhận chưa có BGE-M3. `wsl --status` cho biết Ubuntu mặc định/WSL2 đã có,
nhưng Docker Linux engine chưa tạo được named pipe kể cả kiểm tra ngoài sandbox sau
khi thử khởi động Desktop ở nền. Chưa đổi tính năng Windows, cài model hoặc nới policy.
Vì vậy phần code/fixture A3 sẵn sàng, **F1/F2 và A3-C thật chưa hoàn tất kiểm chứng**.
Không tự chọn provider khác hoặc dùng fake embedding thay thế.

Còn cần: khởi chạy BGE-M3 CPU và đặt `BGE_M3_URL`, chạy nhánh semantic thật; nhãn người
để đo chất lượng; quyền/provider Naver/search đã duyệt cho phần mở rộng A2; đo extractor
trên văn bản chuẩn. PostgreSQL/pgvector và các kỳ publish thật vẫn thuộc kiểm chứng sau.
