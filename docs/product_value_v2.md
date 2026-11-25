# Giá trị sản phẩm BC02, đợt 2: từ đọc tin sang hiểu thị trường

Ngày 15/11/2026. Kế thừa [nghiên cứu giá trị 14/11](product_value_research.md) và [hướng dẫn triển khai](product_implementation_instructions.md). Tài liệu này giải thích vì sao sau đợt 14/11 người dùng vẫn chưa thấy giá trị lớn, ghi lại phần đã làm ngày 15/11 và liệt kê các đề xuất đầu ra cần duyệt. Không sửa BRD.

## 1. Chẩn đoán: hệ thống thu được nhiều nhưng hiển thị ít

Đợt 14/11 đã dựng đúng phần nền: theo dõi chủ đề, hồ sơ, bằng chứng, chat có ngữ cảnh và bản nháp. Mỗi màn hình đọc vẫn chỉ là **danh sách tin kèm tóm tắt**. Người dùng phải tự đọc từng tin rồi tự tổng hợp, nên cảm nhận giá trị gần bằng một trình đọc RSS có dịch.

Bằng chứng trong code tại thời điểm rà soát:

| Dữ liệu pipeline đã tạo và kiểm chứng | Trước 15/11 người đọc thấy ở đâu |
| --- | --- |
| `facts`: giá, quy mô, nhu cầu, vốn, chính sách, dịch vụ, công nghệ, kèm thực thể, đơn vị, thời điểm áp dụng | Không ở đâu. Chỉ đưa vào prompt chatbot (`chat/assistant.py::story_card`) |
| `claims`: nhận định nguyên tử kèm URL nguồn | Chỉ ở tab Bằng chứng của hồ sơ chủ đề |
| Các bài nguồn trong một story: trang, nhóm nguồn, ngôn ngữ, ngày đăng | Không ở đâu. Chỉ có số "nguồn độc lập" |
| `highlights`, `product_specs`, `contradictions` | Trong popover Chi tiết của Danh sách tin |
| Nhóm nguồn (`group` trong `config/sources.yaml`) | Không dùng cho người đọc |

Hồ sơ chủ đề có tab Tổng quan chỉ ghi "N mốc tin riêng biệt" và lặp lại danh sách. Chatbot trả lời bằng đoạn văn, không có bảng số liệu và không gợi ý bước tiếp theo.

Kết luận: phần thiếu nằm ở lớp tổng hợp và cấu trúc giữa dữ liệu và người đọc, chứ không ở nguồn hay AI. Phần lớn giá trị nằm sẵn trong DB và lấy ra được bằng code, không cần thêm lần gọi LLM.

## 2. Thang giá trị

| Bậc | Người dùng nhận được | Câu hỏi được trả lời | Trạng thái |
| --- | --- | --- | --- |
| 1. Gom tin | Tin đã lọc, tóm tắt tiếng Việt, có link | "Tuần này có tin gì?" | Có từ MVP |
| 2. Cấu trúc | Bảng số liệu so sánh theo quốc gia, có nguồn | "Giá gói ở cữ ở Hàn, Đài, Nhật là bao nhiêu? Ai nói?" | **Làm 15/11** |
| 3. Diễn biến | Luồng thông tin: ai đăng trước, lan qua đâu, khía cạnh nào được nhắc | "Chủ đề này bắt đầu từ đâu, giờ ai đang nói?" | **Làm 15/11** (mức mô tả) |
| 4. Ra quyết định | Bản tin "điều gì đáng chú ý" kèm độ chắc, khoảng trống và nguồn; dùng ngay trong họp | "Tôi cần báo gì với sếp tuần này?" | Đề xuất, mục 5 |

"Big value" bắt đầu ở bậc 2 và rõ nhất ở bậc 4. Bậc 1 là điều kiện cần nhưng dễ thay thế.

## 3. Đã triển khai ngày 15/11

Tất cả lấy từ snapshot đã qua publish gate, do code tính, không gọi thêm LLM, không đọc toàn văn.

### 3.1 Trang "Số liệu thị trường"

Nằm trong nhóm Theo dõi thị trường, sau Chủ đề.

- **Kho số liệu tích lũy** qua các kỳ, mỗi tin lấy phiên bản mới nhất. Bật "Chỉ kỳ đang hiển thị" để giới hạn về snapshot hiện hành.
- **Ma trận độ phủ** loại số liệu × quốc gia. Ô 0 nghĩa là kho chưa có số liệu đã kiểm chứng, không phải thị trường không có. Người dùng thấy ngay chỗ thiếu bằng chứng.
- **Bảng số liệu**: loại, thực thể, giá trị, đơn vị, thời điểm áp dụng, quốc gia, scope, tin, kỳ, link nguồn, cờ "Cần kiểm tra" (gồm cả số liệu thiếu đơn vị hoặc thời điểm). Có lọc theo scope, loại, quốc gia và tìm kiếm.
- Chọn một dòng để **thêm vào bản tổng hợp** hoặc **hỏi chatbot** với ngữ cảnh đúng tin và kỳ.
- Không quy đổi tiền tệ, không gộp đơn vị hay thời điểm khác nhau (AC-08).

### 3.2 Tab "Luồng thông tin" trong hồ sơ chủ đề

| Thành phần | Câu hỏi | Cách tính |
| --- | --- | --- |
| Chỉ số đầu | Bao nhiêu mốc tin, trang nguồn, tin đa ngôn ngữ, tin qua nhiều nhóm nguồn | Đếm trên bài nguồn của các story đã publish |
| Nhóm nguồn đưa tin theo tuần | Cơ quan, doanh nghiệp, báo chí, nghiên cứu hay cộng đồng đang nói | Cột chồng theo tuần của ngày mốc tin, kèm bảng thay thế |
| Nhóm nguồn đăng đầu tiên | Ai thường khởi đầu thông tin | Vai trò của bài nguồn có ngày đăng sớm nhất |
| Thứ tự xuất hiện giữa các nhóm | Mẫu lan truyền thường gặp, ví dụ "Báo chí → Cộng đồng" | Chuỗi vai trò theo ngày đăng, gộp lặp liên tiếp |
| Khía cạnh có số liệu theo tuần | Chủ đề được bàn ở góc giá, chính sách hay dịch vụ | Loại `facts` của từng tin theo tuần |
| Nhóm nguồn × chiều thông tin | Ai nói về chiều BRD nào | Ma trận đếm |
| Đường đi của từng mốc tin | Tin này đi qua những trang nào, ngôn ngữ nào, trong bao nhiêu ngày | Bảng bài nguồn theo thứ tự đăng, có link |

Câu nhắc trên tab: thứ tự đăng không chứng minh dẫn lại hay ảnh hưởng; số bài không đại diện cho mức quan tâm của thị trường.

Vai trò nguồn được cấu hình trong `config/discourse.yaml`: mặc định theo `group`, ghi đè theo id nguồn (ví dụ Bộ Y tế Hàn Quốc là cơ quan, Bệnh viện Tâm Anh là đơn vị cung cấp dịch vụ). Đây là **giả định ngày 15/11, chờ Khối Kinh doanh rà soát**. Thêm vai trò `research` cho nghiên cứu và báo cáo thị trường.

### 3.3 Thêm trường thông tin cho người đọc

- Chi tiết tin (Danh sách tin): thêm bảng số liệu đã kiểm chứng, nhận định có nguồn, nguồn theo thứ tự đăng.
- Mốc tin trong tab Diễn biến: mục mở rộng "Nguồn theo thứ tự và số liệu".

### 3.4 Chatbot

- Ngữ cảnh gửi LLM có thêm dòng "Nguồn theo thứ tự đăng" của mỗi tin, tối đa 6 bài, để trả lời câu hỏi "ai đăng trước, tin lan qua đâu" bằng dữ liệu thật. Prompt nâng lên `chat-v5`.
- Mục **"Số liệu khác trong nguồn đã trích"** chỉ hiện khi tin được trích có số kèm đơn vị mà câu trả lời chưa nêu và chưa có hình hoặc biểu đồ giá trị. Bảng lấy số từ `facts` của đúng phiên bản tin đã xuất bản. Nếu nhiều dòng có cùng thực thể, quốc gia hoặc tên tin, bảng ẩn cột tương ứng.
- **Gợi ý hỏi tiếp** (tối đa 3), dựng bằng code từ tin được trích và ngữ cảnh: đường đi nguồn, số liệu ở quốc gia khác, quốc gia riêng, diễn biến chủ đề. Bấm gợi ý chỉ điền vào ô hỏi; người dùng gửi thì mới gọi API.
- **Câu hỏi khởi đầu** theo dữ liệu: chủ đề có nhiều tin nhất trong kỳ, quốc gia có nhiều số liệu giá nhất.
- Source entry của chat có khóa `story`, nên UI nối được câu trả lời với tin, số liệu và đường đi nguồn.

### 3.5 Kiểm thử

`tests/test_insights.py` có 7 ca: phiên bản mới nhất và cờ thiếu dữ liệu; thứ tự nguồn bỏ qua bài thiếu ngày; vai trò ghi đè và mặc định; `story_trails` chỉ trả URL có trong snapshot, không trả bài mới gắn vào story sau khi publish (AC-04) và không trả văn bản; helper chat; dòng nguồn trong ngữ cảnh LLM; trang Số liệu thị trường và tab Luồng thông tin chạy trong app thật với DB fixture.

## 4. Phân tích diễn ngôn: áp dụng được gì, mức nào

| Khái niệm | Tài liệu gốc | Áp dụng cho BC02 | Trạng thái |
| --- | --- | --- | --- |
| Chu kỳ chú ý của vấn đề | Downs (1972), "Up and down with ecology: the issue-attention cycle" | Số tin theo tuần theo nhóm nguồn để thấy pha nổi lên và lắng xuống | Biểu đồ có. Gắn nhãn pha cần đủ kỳ theo E6 |
| Nguồn định nghĩa vấn đề (primary definers) | Hall và cộng sự (1978), *Policing the Crisis* | "Nhóm nguồn đăng đầu tiên": cơ quan hay doanh nghiệp đặt khung cho câu chuyện | Có |
| Theo dấu cụm từ lan truyền | Leskovec, Backstrom, Kleinberg (KDD 2009), "Meme-tracking and the dynamics of the news cycle" | Pipeline đã nhận diện bài đăng lại bằng shingle (`independent_sources`). Có thể hiện "bài đăng lại thông cáo" trong đường đi | Đề xuất |
| Nối sự kiện trong chủ đề | Nallapati và cộng sự (CIKM 2004), "Event threading within news topics"; Shahaf, Guestrin, Horvitz (WWW 2012), "Trains of thought" | Nhánh theo thực thể hoặc khía cạnh trong một chủ đề, thay vì một timeline phẳng | Đề xuất, cần chuẩn hóa thực thể |
| Khung diễn ngôn (framing) | Entman (1993); Card và cộng sự (ACL 2015), Media Frames Corpus | Codebook PV-03 đã có, công cụ rà soát đã có. Cho người đọc hiện dùng khía cạnh có số liệu và chiều BRD làm đại diện xác định | Khung do LLM gán chỉ hiện sau khi có nhãn người (PV-03) |

Nguyên tắc giữ từ đợt trước: mô tả nội dung thu được, không suy ra nhân quả, quan điểm dân số hay mức cầu; thứ tự xuất hiện không phải lan truyền đã chứng minh; nhiều host đăng cùng thông cáo không phải nhiều xác nhận.

## 5. Đề xuất tiếp theo, xếp theo giá trị

Các mục dưới đây đổi đầu ra, ranking hoặc thêm bước LLM, nên theo AGENTS.md cần người dùng duyệt trước khi làm.

| # | Đề xuất | Giá trị cho người dùng | Cần duyệt |
| --- | --- | --- | --- |
| P1 | **Bản tin "Điều đáng chú ý tuần này"** trên trang chính và đầu email: 3–5 tín hiệu, mỗi tín hiệu gồm điều mới, bằng chứng, nhóm nguồn, độ chắc và khoảng trống. Code chọn ứng viên (tin mới, số liệu thay đổi, nhiều nhóm nguồn); LLM viết câu, có verifier | Bậc 4: dùng ngay trong họp | Đổi đầu ra email (D2), thêm bước LLM có chi phí |
| P2 | **Sheet Excel thứ 3 "Số liệu thị trường"** cùng snapshot | Mang bảng so sánh ra ngoài dashboard | Đổi đầu ra (FR-07, D2: hiện chốt 2 sheet) |
| P3 | **Cảnh báo số liệu thay đổi**: cùng thực thể, loại và đơn vị nhưng giá trị khác giữa hai kỳ, hiện ở "Cập nhật của tôi" | Phát hiện tăng giá hoặc gói mới mà không phải đọc tin | Không đổi đầu ra chính thức; cần quy tắc so khớp thực thể |
| P4 | **Hồ sơ thực thể** (chuỗi, trung tâm, chương trình chính sách): gom số liệu, tin, đường đi theo tên đã chuẩn hóa | Theo dõi đối thủ hoặc chính sách | Cần bảng alias thực thể |
| P5 | **Tiếng nói cộng đồng**: nhóm câu hỏi công khai (Mamari QA, cộng đồng Hello Bacsi, MarryBaby, 82cook, PTT) theo mối quan tâm (chi phí, an toàn, chọn nơi, kiêng cữ) | Insight nhu cầu chưa được đáp ứng | Chỉ dùng câu hỏi công khai đã thu; ghi rõ không đại diện |
| P6 | **Dịch `facts.entity/value`** sang tiếng Việt, giữ nguyên văn gốc | Bảng số liệu dễ đọc hơn | Thêm lần gọi dịch có chi phí |
| P7 | Chatbot: intent "tra cứu số liệu" (code lọc bảng facts theo thực thể/quốc gia/loại, LLM chỉ diễn đạt) và intent "luồng thông tin" | Câu so sánh và câu luồng chính xác hơn top-k | Đổi router và prompt; cần bộ ca đánh giá |
| P8 | Hiển thị "bài đăng lại" trong đường đi nguồn bằng kết quả shingle đã có | Phân biệt lan truyền với đăng lại thông cáo | Cần lưu cặp đăng lại vào enrichment |

Khuyến nghị thứ tự: P3 → P1 → P2 → P7. P3 không đổi đầu ra chính thức và làm rõ giá trị "phát hiện thay đổi".

**Cập nhật 15/11/2026:** người dùng duyệt và đã triển khai P3, P1, P2, P7 (mục 9). P4, P5, P6, P8 còn chờ.

## 6. Cách chứng minh giá trị

Kịch bản demo 10 phút trên dữ liệu thật, đo bằng tác vụ chứ không bằng số bài:

1. "Giá gói ở cữ 14 ngày ở Hàn Quốc và Đài Loan theo các nguồn đã thu?" Mở Số liệu thị trường, lọc Giá, đọc ma trận độ phủ. Đo thời gian tới khi có câu trả lời kèm nguồn, so với tự tìm trên Google.
2. "Chính sách hỗ trợ sau sinh ở Hàn Quốc gần đây do ai công bố, báo nào đưa lại?" Mở hồ sơ chủ đề, tab Luồng thông tin.
3. Hỏi chatbot câu 1. Kiểm tra bảng số liệu dưới câu trả lời khớp bảng ở bước 1. Bấm một gợi ý hỏi tiếp.
4. Đưa 3 mục vào bản tổng hợp và tải Markdown.

Chỉ số đề xuất (giả thuyết, chưa đo): thời gian hoàn thành tác vụ có nguồn đúng; tỷ lệ số liệu có đủ đơn vị và thời điểm; tỷ lệ ô trống trong ma trận độ phủ theo quốc gia, cũng là chỉ số cho việc bổ sung nguồn; số lần người dùng bấm gợi ý hỏi tiếp.

## 7. Giới hạn và phần chưa kiểm chứng

- PostgreSQL thật không chạy trong phiên 15/11 (Docker tắt), nên **chưa đếm được số `facts` và độ phủ ngày đăng trên kho thật**. Giá trị trang Số liệu thị trường phụ thuộc vào số này. Cần chạy dashboard trên DB thật để xác nhận.
- Fixture giả không sinh `facts`. Test trang Số liệu thị trường bơm một số liệu vào enrichment fixture.
- `facts.entity` và `facts.value` có thể còn ngôn ngữ gốc vì prompt chỉ bắt buộc tiếng Việt cho tiêu đề, tóm tắt, highlights và lý do kiểm tra (P6).
- Vai trò nguồn là giả định cấu hình. Bài qua Bing News lấy vai trò của nguồn Bing (báo chí), không theo host thật.
- Bài thiếu `published_at` bị loại khỏi thứ tự và biểu đồ tuần, có ghi số mốc bị loại.
- Chưa kiểm tra giao diện bằng trình duyệt ở 1440, 1024 và 390 px, sáng và tối cho phần mới. Mới kiểm bằng Streamlit AppTest.
- `chat-v5` chưa chạy lại benchmark chatbot. Thay đổi chỉ thêm ngữ cảnh, nhưng chưa có số đo chất lượng.

## 8. Rollback

Tắt `dashboard.topic_workspace` trong `config/pipeline.yaml` để về điều hướng cũ. Muốn bỏ riêng phần mới: xóa trang "Số liệu thị trường" khỏi `WORKSPACE_PAGES` trong `dashboard/app.py`, bỏ tab "Luồng thông tin" trong `dashboard/topics.py`, đặt lại `chatbot.prompt_version: chat-v4`. Không có migration hay thay đổi dữ liệu.

## 9. Triển khai P3, P1, P2, P7 (15/11/2026)

Người dùng duyệt ngày 15/11. Ghi ở [quyết định](open_decisions.md). Mọi đầu ra dùng chung các hàm trong `src/bc02/pipeline/insights.py`, nên dashboard, Excel và email cho cùng kết quả trên cùng snapshot.

| Đề xuất | Đã làm | Quy tắc |
| --- | --- | --- |
| P3 Số liệu thay đổi | Bảng "Số liệu thay đổi giữa các kỳ" ở trang Số liệu thị trường và sheet 3 | Cùng scope, quốc gia, loại, thực thể, đơn vị (không phân biệt hoa thường, dấu); giá trị khác so với tuần xuất bản trước của scope; chỉ báo khi khóa có trong tuần mới nhất. Ghi "tăng/giảm" chỉ khi hai bên là một số nguyên viết bằng nhóm chữ số; "3,5 triệu" hay số thập phân ghi "Không so sánh số" |
| P1 Điều đáng chú ý | Đầu trang Cập nhật của tôi, đầu sheet Tổng hợp kỳ, đầu email | Thứ tự: số liệu thay đổi → tin mới qua nhiều nhóm nguồn hoặc nguồn độc lập → giá/chính sách mới → chủ đề có nhiều tin mới. Mỗi tin một lần, tối đa `delivery.signals_in_report` (5). Mỗi mục có độ chắc (Cần kiểm tra / Nhiều nguồn độc lập / Một nguồn), nhóm nguồn, phần còn thiếu và link. Chưa có bước LLM viết lại câu |
| P2 Sheet 3 | Excel thêm sheet "Số liệu thị trường": bảng số liệu của các tin trong file và bảng số liệu thay đổi | Hai sheet BRD giữ nguyên cột. Text từ web luôn ghi là chuỗi, không thành công thức |
| P7 Chatbot tra cứu số liệu | Intent `facts` trong router (`chat-v6`). Code lọc bảng số liệu theo phạm vi đã giải quyết, loại (`chatbot.fact_kind_terms`) và tên thực thể; đưa vào ngữ cảnh dưới dạng mục "Số liệu do hệ thống tính" kèm số liệu thay đổi liên quan và tin nguồn | Không khớp số liệu nào thì quay về tìm kiếm tin như cũ. LLM không tự tính, không gọi tool |

Kiểm chứng: `tests/test_signals.py` (6 ca: số nguyên, khớp khóa và tuần mới nhất, thứ tự và giới hạn tín hiệu, sheet 3 và email, tra cứu số liệu, intent `facts` và đường quay về). `tests/test_insights.py` kiểm hai mục mới hiển thị trong app. Dry-run fixture 15/11 tạo Excel 3 sheet và email trong outbox có mục Điều đáng chú ý.

Còn chưa kiểm chứng: số lượng tín hiệu và số liệu thay đổi trên kho thật (DB thật tắt); từ khóa `fact_kind_terms` là giả định, cần bộ câu hỏi đánh giá; `chat-v6` chưa chạy lại benchmark; chưa kiểm giao diện bằng trình duyệt.
