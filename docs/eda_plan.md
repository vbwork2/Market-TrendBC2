# Kế hoạch EDA kho thu thập BC02

> Bản ngày 04/11/2026, đồng bộ số liệu và điều kiện chạy ngày 05/11/2026. Tách từ `research_plan.md`. Thực nghiệm E1–E9 và quy tắc thống kê vẫn ở `research_plan.md`; nguồn và kết quả crawl ở `source_review_2026-11-04.md`.

EDA trả lời hai câu hỏi trước khi chạy E1–E9: dữ liệu đang thu có đủ sạch và đúng scope không (lọc data), và kho đang nói gì về hai scope (insight mô tả). EDA không thay nhãn người và không chứng minh xu hướng.

## Nguyên tắc

- Chỉ đọc `raw_documents`, `crawl_runs`, file JSONL trong `data/crawl/` và sau này `articles`/`stories`. Không gọi mạng hay LLM.
- Kết quả chỉ gồm số đếm, phân phối, trích đoạn ngắn để kiểm tra từ khóa và link nguồn. Không xuất toàn văn bài gốc. Báo cáo nằm trong `data/eda/`, không commit.
- EDA dùng để chọn cấu hình chỉ làm trên 4 tuần chỉnh của C0. Không xem 2 tuần kiểm tra
  để tránh rò rỉ khi chọn phương án. Kiểm tra chất lượng kho hiện có có thể làm trước C0,
  nhưng phải tách dữ liệu legacy và không coi đó là kết quả nghiệm thu bộ lọc.
- EDA chỉ tạo **đề xuất**. Tắt hoặc thêm nguồn, đổi `filter_terms`, `ignored_phrases` hoặc `market_signals` vẫn cần người dùng hoặc Khối Kinh doanh xác nhận. Ngưỡng và trọng số chỉ đổi theo kết quả E1–E9.
- Mỗi insight ghi theo mẫu: nhận định, số đếm/n, nguồn và link ví dụ, giới hạn. Ví dụ: "3/41 ứng viên ở cữ nói về giá gói, đều từ KR; n nhỏ, chưa có nhãn".

## Các mốc dữ liệu ngày 03–05/11/2026

Đọc SQLite local `data/bc02.db`:

| Chỉ số | Giá trị | Ý nghĩa cho EDA |
| --- | --- | --- |
| Kho trước lượt crawl 04/11, đo ngày 03/11 | 101 bài thô; 100 bài đến từ lượt 02/11 chạy trước khi có lọc chủ đề | Lượt 02/11 phải đánh dấu "legacy" và tách khỏi C0 |
| Thiếu ngày đăng / ngôn ngữ trong metadata, mốc 101 bài | 99/101 | Do lượt cũ chưa ghi metadata, không phải do nguồn; cần kiểm tra phương án bổ sung metadata/thu lại |
| Độ dài văn bản, mốc 101 bài | Trung vị 3.104 ký tự; p10 844; p90 9.417 | Chưa thấy trích xuất rỗng; cần kiểm tra trang p90 có lẫn menu/bình luận không |
| Phễu các lượt 03/11 | ~559 link phát hiện → 495 ngoài chủ đề (89%), 62 quá cũ (11%) → 2 bài được tải | Tỷ lệ trúng chủ đề khoảng 0,4%; RSS tổng hợp gần như không tạo ứng viên |
| Kỳ chạy treo | 1 lượt `running` từ 03/11 | Cần quy tắc đánh dấu lượt bị ngắt |
| Crawl thật 04/11, 23 nguồn | 4.006 link phát hiện → 2.600 quá cũ (65%), 1.403 ngoài chủ đề (35%) → 3 bài tải, 2 bài mới (1 `candidate` Yonhap, 1 `review` theAsianparent). 19/23 nguồn có 0 ứng viên | Thêm feed tổng hợp chủ yếu thêm nhiễu; nguồn có tỷ lệ trúng > 0 là Yonhap (1,7%) và theAsianparent (5%) |
| Bất thường cần kiểm tra ở bước A | CDC 1.844/1.844 và NHK 264/264 mục bị coi là quá cũ; VietNamNet trả 1.000 mục | Có thể do feed lưu trữ hoặc lỗi đọc ngày, cần xem lại trước khi kết luận nguồn vô ích |
| Dò 04/11, chỉ đọc feed | Dân trí, Thanh Niên, VietNamNet, Tiền Phong (Sức khỏe), Mothership, Fierce Healthcare, LTN: 0 mục khớp scope trong feed hiện tại; NHK xã hội: 1/264 | Ủng hộ giả thuyết E1: cần feed theo từ khóa/tag, trang tag và search API hơn là thêm feed tổng hợp |
| Đọc lại kho ngày 05/11 | 103 bài thô; metadata lưu 2 `candidate`, 3 `review`, 98 `excluded`; 0 `articles`, 0 `stories`, 0 `story_domains` | Đây là trạng thái đang lưu, chưa chạy lại bộ lọc để đo chất lượng; không dùng các nhóm này như nhãn chuẩn |

Không cộng gộp các số đo của mốc 101 bài với mốc 103 bài. Kết quả lọc 2/2/97 trong
`research_plan.md` thuộc lượt 03/11, trước hai bài mới ngày 04/11.

## Điều kiện trước khi chạy

1. **Ghi metadata ứng viên bị loại trước khi tải.** Frontier `crawl_urls` đã bổ sung ngày 05/11; từ 06/11 có thêm `data/crawl/<run_id>.links.jsonl`: URL, tiêu đề, ngày và nguồn gốc ngày, nguồn/luồng/ngôn ngữ nguồn, trạng thái/lý do, phiên bản luật, hash config, mốc thời gian lọc. Mỗi dòng là một quyết định trong `discovered` của lượt; không ghi lại link `seen` đã kết thúc và không có toàn văn. File cũ không được tự bổ sung; EDA báo thiếu ledger. Test offline kiểm tra link quá cũ, ngoài scope và hết ngân sách; đã chạy `make dry-run`.
2. **Đánh dấu lượt legacy** (02/11) và lượt treo để EDA loại khỏi C0.
3. **Đủ dữ liệu cho từng mục đích.** Kiểm tra chất lượng và phễu A–C có thể bắt đầu ngay
   trên kho hiện có, nhưng phải ghi rõ giới hạn dữ liệu legacy và metadata loại bài còn thiếu.
   Đánh giá để chọn cấu hình E1–E9 cần C0 đủ bốn tuần chỉnh, có nguồn ở cả ba luồng
   `newsletter_website`, `web_crawl`, `search_engine`; giữ riêng hai tuần kiểm tra.

## Các bước

| Bước | Câu hỏi | Phân tích | Đầu ra dùng để lọc data |
| --- | --- | --- | --- |
| A. Chất lượng dữ liệu | Bản ghi có đủ trường và văn bản đúng không? | Tỷ lệ thiếu từng trường (ngày, ngôn ngữ, region, tiêu đề) theo nguồn; phân phối độ dài theo ngôn ngữ; tỷ lệ quá ngắn/rỗng; trùng theo URL chuẩn, hash và gần trùng (shingle 5 ký tự, Jaccard ≥ 0,8); lượt chạy lỗi/treo | Danh sách nguồn cần sửa extractor (đưa vào E2); bài cần gắn cờ thiếu ngày |
| B. Phễu theo nguồn | Nguồn nào tạo ứng viên, nguồn nào chỉ tốn ngân sách tải? | Phễu `discovered → too_old → off_topic → topic_candidates → fetched → stored → candidate/review/excluded` theo nguồn × luồng × ngôn ngữ; `topical_rate`; feed lỗi; thời gian/yêu cầu cho nguồn `render_js` | Đề xuất bật/tắt nguồn cho E1, ví dụ nguồn có `topical_rate` dưới 1% trong 3 lượt liên tiếp (ngưỡng giả định, cần xác nhận) |
| C. Bộ lọc scope | Luật đang loại đúng chưa? | Phân phối `reasons` theo scope; tần suất từng `filter_terms` và `market_signals`; đồng xuất hiện scope × tín hiệu; trích đoạn quanh từ khóa (keyword-in-context) để tìm ca khớp sai kiểu "sau sinh nhật"; lấy mẫu người đọc: toàn bộ `review`, 30 `excluded` ngẫu nhiên/scope, toàn bộ `candidate` | Ước lượng sơ bộ tỷ lệ bỏ sót/khớp sai; danh sách đề xuất thêm `ignored_phrases` hoặc từ khóa mới; mẫu ưu tiên gán nhãn cho E4 |
| D. Insight mô tả | Kho đang có gì về hai scope? | Trên `candidate` (+ `review` đã duyệt): số tin theo scope × ngôn ngữ × region × nguồn × tuần; độ phủ 4 chiều thông tin và `topics` (bằng từ khóa trước AI, bằng nhãn LLM sau enrich, báo riêng); thực thể lặp lại (chuỗi, thương hiệu, cơ quan) từ kết quả LLM đã qua schema; tỷ lệ cờ quảng cáo/kiêng cữ; mức trùng giữa hai scope | Bảng "đang có / còn thiếu" theo vùng và ngôn ngữ để định hướng thêm nguồn; ghi chú tín hiệu cần theo dõi, không gọi là xu hướng trước 8–12 tuần (E6) |
| E. Tổng hợp | Nên làm gì tiếp? | Gom đề xuất từ A–D, mỗi đề xuất kèm số đo và người cần quyết | Danh sách việc cho người dùng duyệt; cập nhật `open_decisions.md` khi được chốt |

## Đầu ra và lịch

- `make eda` đã triển khai ngày 06/11, sinh Markdown/JSON và CSV vào `data/eda/<ngày>/<lượt>/`; đã test bằng DB fixture trước khi chạy trên kho thật. D/E vẫn là công việc tiếp theo.
- Báo cáo là tài liệu nội bộ cho người vận hành, không phải đầu ra MVP mới, và có dòng nhắc: nội dung do AI tóm tắt, cần đối chiếu nguồn gốc, không phải tư vấn y khoa hay chiến lược.
- Chạy A–C mỗi tuần sau `make crawl`, trước E2/E4. Chạy D sau khi có bài qua AI. Chạy E cuối tuần 4 của C0, trước khi chốt E1.

## Đã triển khai ngày 06/11/2026

`make eda` hoặc `run.cmd eda` thực hiện kiểm tra chất lượng A–C từ metadata đã lưu; không
replay bộ lọc theo ngày mới. Chọn kho bằng `DATABASE_URL`, không migration hay sửa trạng thái.
SQLite mở `mode=ro`; mọi truy vấn chạy trong một snapshot chỉ đọc. PostgreSQL dùng transaction
`REPEATABLE READ, READ ONLY`; chưa kiểm chứng với PostgreSQL thật trong lượt này.

Đầu ra `data/eda/<ngày theo timezone>/<giờ UTC-microsecond>/` gồm `report.md`, `summary.json`,
`quality.csv`, `funnel.csv`, `frontier.csv`, `filter_frequencies.csv`, `review_samples.csv`.
Không xuất toàn văn; chỉ trích một cửa sổ từ khóa tối đa `eda.context_chars` và bỏ trích đoạn
nếu nó bao trọn bài ngắn. CSV chặn công thức từ tiêu đề nguồn. `summary.json` có phân phối
độ dài, nhóm trùng chính xác, cặp gần trùng trong mẫu và tình trạng đối chiếu ledger.

Legacy là lượt trước `eda.legacy_before` (03/11); các bài còn lại thiếu tiêu đề/ngày/ngôn ngữ
vào `metadata_incomplete`, còn lại `unassigned`, chưa tự gán vào C0. Mẫu lấy theo từng
cohort × scope × trạng thái luật: toàn bộ candidate/review/chưa lọc, tối đa 30 excluded mỗi
cohort/scope, seed 42. CSV ghi mẫu số tầng và xác suất chọn; các trường nhãn người/evidence,
annotator, event, split, rubric còn trống. Khi chấm, người rà soát cần xem nguồn gốc; đoạn
ngắn không thay thế việc đọc bài. Không tính precision/recall từ trạng thái luật.

Tần suất scope term và nhóm tín hiệu là số bài có khớp theo kết quả lọc đã lưu, không phải
số lần từ khóa xuất hiện hoặc mức phổ biến ngoài web. D/E, nhận diện thực thể và đếm chiều
theo nhãn AI chưa triển khai. EDA kho hiện tại không thay runner chọn cấu hình trên C0:
không dùng báo cáo toàn kho này để điều chỉnh luật trên hai tuần test đã giữ riêng.

Kết quả chạy hai kho độc lập và bước tiếp theo: [eda_review_2026-11-06.md](archive/eda_review_2026-11-06.md).
