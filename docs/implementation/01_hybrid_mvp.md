# Hướng A: MVP kết hợp local và API

## Kiến trúc mục tiêu

Nguồn được duyệt → policy → metadata ứng viên → tải/trích xuất → lọc có thể truy vết → BGE-M3 gộp sự kiện → OpenAI trích xuất và kiểm chứng → ranking hiện hành → publish gate từng scope → dashboard/Excel/email.

BGE-M3 `BAAI/bge-m3` giữ vector 1024 chiều; dùng dịch vụ TEI CPU trong `compose.embedding.yml`. Cấu hình hiện có giới hạn 4 CPU/6 GB RAM, một request đồng thời. Đây là giới hạn cấu hình, chưa phải số đo tiêu thụ hoặc bảo đảm tốc độ trên Lenovo 16 GB RAM.

LLM dùng provider OpenAI đã được người dùng chọn. Model khởi đầu `gpt-5.4-mini` trong `.env.example`; chốt model/đơn giá và quyền tài khoản trước chạy thật. Snapshot `gpt-5.4-mini-2026-03-17` là lựa chọn để cố định thực nghiệm sau khi kiểm tra quyền truy cập. Không dùng tool calling; nội dung nguồn nằm trong khối dữ liệu không tin cậy và đầu ra qua JSON schema.

## Các bước triển khai

| Bước | Công việc và vị trí dự kiến | Bàn giao/điều kiện qua bước |
| --- | --- | --- |
| A0. Quan sát phễu | Bổ sung metadata link bị loại trước tải tại `pipeline/collect.py`; triển khai EDA theo `docs/eda_plan.md` | Truy được URL, nguồn, tiêu đề, ngày, lý do, phiên bản luật; tổng phễu khớp DB; không ghi toàn văn vào log |
| A1. Chuẩn đánh giá | Rà 103 bài local, đánh dấu legacy/thiếu metadata; tạo bộ nhãn theo tài liệu độ đo | Có nhãn người, hướng dẫn chấm và split; không dùng candidate/excluded làm đáp án chuẩn |
| A2. Nguồn và trích xuất | Kiểm tra ngày CDC/NHK; hoàn thiện Naver/search adapter sau phê duyệt; bổ sung web_list đã duyệt | Có dữ liệu phù hợp từng scope từ newsletter_website, search_engine, web_crawl; kiểm tra extractor từng ngôn ngữ |
| A3. Lọc và gộp | Replay offline luật hiện tại, luật + BGE-M3, luật + BGE-M3 + chấm rubric; thử gộp theo sự kiện | Báo recall/precision, gộp nhầm và bỏ sót; chỉ đề xuất thay luật/ngưỡng khi có số đo |
| A4. AI có bằng chứng | Mở rộng truy vết claim → đoạn nguồn → URL trong adapter/enrichment; đo bước kiểm chứng hiện có | Claim đúng nguồn, thiếu/mâu thuẫn được gắn cờ, lỗi số/ngày/thực thể được báo riêng; schema đúng không đồng nghĩa nội dung đúng |
| A5. Vận hành thật | Bổ sung tái xử lý bài đã thành Article nhưng lỗi/hoãn; kiểm tra khóa giữa CLI/web/scheduler; PostgreSQL/pgvector; delivery | Hai kỳ thật liên tiếp, snapshot và Excel nhất quán, không gửi trùng tuần; SMTP lần đầu có xác nhận |

Naver và web search cùng thuộc search_engine; bật hai API không thay thế web_crawl. Không nới robots để có đủ nguồn. Search provider vẫn chờ duyệt; tài liệu này không chọn thay người dùng.

### Tiến độ A0 ngày 06/11/2026

Đã triển khai `pipeline/eda.py`, CLI `eda` và ledger metadata `<run_id>.links.jsonl` cho các
lượt thu thập mới. EDA chỉ đọc: tách legacy trước 03/11 theo múi giờ cấu hình, báo thiếu
metadata/lượt cần rà soát, phân phối độ dài, trùng URL/hash và gần trùng có giới hạn, phễu
theo lượt/nguồn/luồng/ngôn ngữ nguồn; tách frontier URL duy nhất khỏi số lần xử lý.
Ledger có phiên bản luật, hash config và mốc thời gian lọc; EDA đối chiếu số dòng với
`discovered` đã lưu và báo thiếu/sai lệch thay vì tự khôi phục lịch sử.

Đã chạy riêng trên kho chính 103 bài và kho kiểm tra crawler 1.228 bài; không gộp kho hoặc
migration DB thật. [Kết quả và giới hạn](../archive/eda_review_2026-11-06.md). Chưa chạy crawl thật
để sinh ledger mới. Chuẩn bị mẫu rà soát cho A1, nhưng A1 chưa hoàn thành vì cần nhãn người,
event grouping, phân xử bất đồng và split. A2–A5 chưa được coi là hoàn tất qua lần này.

## Thực nghiệm ưu tiên

### Triển khai A1–A3 ngày 06/11/2026

Theo yêu cầu tiếp tục AI Automation, đã có dataset local phiên bản hóa, AI chấm rubric,
import nhãn người khi có, replay F0/F1/F2 và hai cách gộp; không yêu cầu chấm tay trước
khi chạy automation. Đã sửa truy vết ngày/tiêu đề và kiểm tra thật RSS CDC/NHK. BGE-M3
thật còn phụ thuộc Docker/endpoint; nhãn người và metric nghiệm thu vẫn chưa có.
Chi tiết phần đã làm, giới hạn và lệnh: [05_a1_a3_execution.md](../archive/05_a1_a3_execution.md).

- A3-F0: luật cùng đoạn hiện tại, làm baseline.
- A3-F1: dùng từ khóa và độ tương đồng BGE-M3 với mô tả scope/ví dụ đã chốt từ tập train; kết hợp ứng viên để tăng recall. Runner nghiên cứu ngày 06/11 dùng mô tả/rubric, chưa có few-shot đã gán nhãn; collector runtime vẫn giữ luật cũ.
- A3-F2: chấm rubric 0–3 trên ứng viên F1 bằng API; so phần tăng chất lượng với chi phí và số gọi tăng thêm.
- A3-C: so gộp cả bài với tiêu đề + đoạn sự kiện, sau đó mới thử đồ thị cộng đồng. Cùng dịch vụ ở hai địa điểm khác nhau không mặc nhiên là một sự kiện.
- A4-S: so prompt hiện tại với prompt có bảng bằng chứng; giữ nguyên model và dữ liệu để đo tác động. Kiểm chứng bằng nhãn người, không dùng cùng LLM tự xác nhận thành ground truth.

Các nhánh chạy trong DB/thư mục thực nghiệm riêng, không cập nhật con trỏ publish. Nội dung quảng cáo và kiêng cữ vẫn giữ, gắn cờ và trừ điểm theo quy tắc hiện hành.

## Test và kiểm chứng

Mỗi thay đổi code chạy `make lint`, `make test`, `make config`; đổi pipeline chạy thêm `make dry-run` với DB test riêng. Test không gọi mạng thật. Thêm ca: redirect bị chặn, thiếu robots, ngày sai/thiếu, tín hiệu khác đoạn, đồng nghĩa đa ngôn ngữ, cùng chủ đề khác sự kiện, mâu thuẫn số liệu, prompt injection, API lỗi và retry không nhân đôi kết quả.

Lệnh đã có: `make config`, `make dry-run`, `make crawl`, `make filter`, `make process`, `make report`, `make eda`, `make evaluation-prepare`, `make evaluate`, `make evaluation-import`, `make source-audit`, `run.cmd embedding-check`, `run.cmd openai-check`. Hai lệnh check cuối và source-audit gọi dịch vụ thật. Runner A3 đã có ngày 06/11; giao thức đầy đủ E1–E9, CI và lựa chọn cấu hình vẫn chưa hoàn tất.

## Chi phí và tài nguyên

Cập nhật thực thi 06/11: đã bổ sung claim/source/evidence map, verifier từng claim,
retry/cache cho Article lỗi/hoãn/held và khóa/ledger delivery chung. Có smoke test A4
bằng OpenAI thật và demo metadata thật; chưa đạt điều kiện hai kỳ A5 thật liên tiếp.
[Bằng chứng, migration 0007 và giới hạn](../archive/06_a4_a5_execution.md).

Tính chi phí từ token thực tế cho mọi lần trích xuất, kiểm chứng, retry và thí nghiệm; báo USD/tin hữu ích đã xác nhận và USD/kỳ. Model hiện có giá chuẩn tham khảo 0,75/4,50 USD mỗi triệu input/output token, kiểm tra lại khi chạy. Giữ hạn mức hiện hành trong config; thí nghiệm thêm bước phải có ngân sách riêng, không giả định nằm trong hạn mức hai lời gọi/tin.

Benchmark local ghi p50/p95 thời gian, peak RAM/VRAM, số token và lỗi OOM trên bài ngắn/dài từng ngôn ngữ. Chạy tuần tự để tránh BGE, Docker và dashboard cùng chiếm hết RAM; không coi RTX 3050 4 GB là điều kiện bắt buộc cho hướng A.
