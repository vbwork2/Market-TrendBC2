# Kết quả A0 ngày 06/11/2026

Thực hiện bước A0 theo [kế hoạch hướng A](../implementation/01_hybrid_mvp.md), đồng thời tạo
mẫu rà soát để chuẩn bị A1. Đây là kiểm tra kho local, chưa phải kết quả đánh giá bộ lọc
bằng nhãn người hoặc xác nhận nghiệm thu MVP.

## Đã triển khai

- `run.cmd eda` / `make eda`: snapshot DB chỉ đọc, không migration, mạng, LLM hoặc email.
- Phân cohort legacy/thiếu metadata/chưa gán corpus; thống kê thiếu trường, độ dài,
  trùng URL/hash, gần trùng trên mẫu có giới hạn, trạng thái lượt chạy và phễu theo nguồn.
- Phễu lịch sử theo lượt tách khỏi frontier URL duy nhất; thiếu counter ghi null/ô trống,
  không tự coi bằng 0. Thiếu bảng frontier trên DB cũ được báo rõ.
- Ledger cho lượt crawl mới: `data/crawl/<run_id>.links.jsonl`, metadata quyết định và
  phiên bản luật/hash config/mốc thời gian; không toàn văn. EDA đối chiếu số dòng ledger
  với `discovered` từng nguồn/lượt, báo thiếu hoặc sai lệch.
- `review_samples.csv`: toàn bộ candidate/review/chưa lọc và mẫu excluded theo cohort/scope,
  có seed/xác suất chọn và trường nhãn người để trống. Ngân sách chẩn đoán ở `config/pipeline.yaml`.

## Kết quả hai kho độc lập

| Chỉ số | `data/bc02.db` | `data/crawl_smoke_test_20261105.db` |
| --- | ---: | ---: |
| Bài thật | 103 | 1.228 |
| Legacy trước 03/11 theo múi giờ cấu hình | 100 | 0 |
| Còn lại thiếu tiêu đề/ngày/ngôn ngữ | 0 | 70 |
| Còn lại chưa gán corpus C0 | 3 | 1.158 |
| Thiếu tiêu đề | 99 | 70 |
| Thiếu ngày đăng | 99 | 0 |
| Thiếu ngôn ngữ | 99 | 0 |
| Thiếu khu vực | 101 | 392 |
| Trạng thái lọc đã lưu: candidate / review / excluded | 2 / 3 / 98 | 26 / 55 / 1.147 |
| Frontier URL duy nhất | Chưa có bảng | 9.504 |
| Lượt cần rà soát | 1 running | 1 failed |
| Lượt chấm mẫu / bài mẫu duy nhất | 70 / 63 | 232 / 185 |

Tổng theo nhóm chất lượng khớp số bài thật; tổng frontier theo nhóm khớp số URL.
SHA-256 file SQLite trước/sau EDA giống nhau ở cả hai kho. Không gộp, sao chép, sửa
metadata hay cập nhật trạng thái các lượt đang running/failed.

Các trạng thái trên là kết quả luật được lưu từ các lần chạy cũ, không phải ground truth
hoặc kết quả replay theo ngày 06/11. Dữ liệu legacy thiếu metadata không đủ căn cứ kết luận
nguồn không cung cấp tiêu đề/ngày/ngôn ngữ. Kho crawler có 26 ứng viên theo luật cũng chưa
chứng minh 26 bài hữu ích hoặc 26 sự kiện độc lập. Hai scope có thể có cùng một bài mẫu.

Không có ledger mới trong các lượt lịch sử được đọc; không thể khôi phục metadata từng
quyết định trước đây từ các counter tổng. Ledger mới đã kiểm tra bằng HTTP giả, chưa chạy
crawl thật trong phiên này.

## Báo cáo local

Các file này nằm trong `data/` được Git bỏ qua; chỉ tồn tại trên máy đã chạy:

- Kho chính: [report.md](../../data/eda/2026-11-06/233946-767036/report.md),
  [mẫu rà soát](../../data/eda/2026-11-06/233946-767036/review_samples.csv).
- Kho crawler riêng: [report.md](../../data/eda/2026-11-06/233947-116892/report.md),
  [mẫu rà soát](../../data/eda/2026-11-06/233947-116892/review_samples.csv).

Mỗi thư mục còn có summary JSON, CSV chất lượng, phễu, frontier và tần suất luật.
Không xuất toàn văn; trích đoạn từ khóa tối đa 120 ký tự theo config, không trích trọn bài ngắn.

## Kiểm chứng

Đã chạy `make lint`, `make config`, `make dry-run`; dry-run trên SQLite test riêng
`data/eda_final_dryrun_test_20261106.db`, hai scope đạt gate, Excel/email fixture vào outbox.
Test mục tiêu sau thay đổi cuối: 38 test EDA/collector đạt. Toàn bộ `make test` đạt:
253 test, 120 cảnh báo deprecation từ feedparser/SQLAlchemy/Streamlit-Pandas, trong 66,35 giây
khi chạy ngoài sandbox Windows. Không có test gọi mạng thật.

Lệnh Windows dùng GNU Make và môi trường Python sẵn trong dự án:

```powershell
.tools/gnumake/bin/make.exe PYTHON=.venv/Scripts/python.exe lint config
$env:PYTEST_ADDOPTS='--basetemp=data/pytest_eda_full_20261106_outside --tb=short'
.tools/gnumake/bin/make.exe PYTHON=.venv/Scripts/python.exe test
$env:TEST_DATABASE_URL='sqlite:///data/eda_final_dryrun_test_20261106.db'
.tools/gnumake/bin/make.exe PYTHON=.venv/Scripts/python.exe dry-run
```

Thư mục basetemp phải mới cho mỗi lượt để tránh pytest dọn lại thư mục cũ. Lượt test
đầu dùng thư mục tạm Windows mặc định không tạo được thư mục; lượt đầy đủ trong sandbox
bị treo tại AppTest Streamlit và đã dừng, không tính là đạt. Test ngoài sandbox vẫn dùng
fixture/client giả và chặn socket mạng thật theo `tests/conftest.py`.

Chưa kiểm chứng PostgreSQL/pgvector thật, OpenAI/BGE-M3 thật, crawl thật với ledger mới,
SMTP hay chất lượng theo nhãn người. D/E của EDA và runner thực nghiệm E1–E9 vẫn còn.

## Bước tiếp theo: A1

Hai người rà soát chốt rubric, đọc nguồn và gán nhãn độc lập; không điền nhãn từ cột
`rule_status`. Hoàn thiện evidence/người chấm/phiên bản rubric, nhóm cùng sự kiện và
phân xử bất đồng trước tính độ đồng thuận. Chỉ gán split sau khi có corpus/time window
và event grouping; không trộn legacy vào C0 hoặc làm rò hai tuần test vào tập chỉnh.

Các lỗi metadata và lượt cần kiểm tra là danh sách chẩn đoán cho A1/A2, chưa phải quyết
định đổi nguồn, cửa sổ tuổi tin, từ khóa, ranking hoặc publish gate.
