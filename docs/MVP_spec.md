# BC02 Market Trends — Spec MVP nội bộ

Bản tóm tắt theo các quyết định đến 10/11/2026. [Mục lục theo công việc](README.md) dẫn đến tài liệu chi tiết.

## 1. Nguồn và cách đọc

[AGENTS.md](../AGENTS.md) quy định an toàn và quyền thay đổi. [BRD AI-RPT-BC02 v1.1](BRD_BC02_requirements.md) ghi yêu cầu gốc, [sổ quyết định](open_decisions.md) ghi ngoại lệ và phê duyệt, [bảng FR-01–07](requirements_traceability.md) ghi tiêu chí và khoảng trống. Mục 12 ghi bằng chứng theo ngày. Các giá trị runtime đọc từ `config/`.

## 2. Mục tiêu và người sử dụng

BC02 gom, tóm tắt và xếp hạng tin công khai để Khối Kinh doanh đối chiếu nguồn và chọn tin sử dụng. Đầu vào Việt, Anh, Trung, Hàn, Nhật. Đầu ra tiếng Việt. Người vận hành theo dõi nguồn, lỗi, chi phí AI, publish gate và giao báo cáo.

## 3. Phạm vi MVP

- Người dùng chốt ngày 09/11/2026 đúng hai scope `o_cu` và `cham_soc_sau_sinh`, mở rộng so với pilot ở cữ của BRD. Một tin có thể thuộc nhiều scope, với điểm và kỳ xuất bản riêng.
- Ngày 11/11/2026 người dùng mở thêm `thai_san` (Dịch vụ thai sản) và `ho_tro_sinh_san` (Hỗ trợ sinh sản, IVF). Lý do và số đo ở [nghiên cứu scope](scope_expansion_research.md).
- Đầu ra bắt buộc gồm **dashboard Streamlit nội bộ và Excel qua email hằng tuần** (hai sheet BRD; từ 15/11/2026 thêm sheet "Số liệu thị trường" và mục "Điều đáng chú ý"; từ 19/11/2026 duyệt thêm sheet "Thực thể", mức bằng chứng, Tình hình chủ đề, "Nên tìm hiểu thêm" và "Tóm tắt thị trường tuần qua", theo quyết định của người dùng). Dashboard là phần bổ sung so với BRD, dùng cùng dữ liệu đã qua publish gate với Excel/email.
- Thu thập liên tục theo `crawler.poll_interval_minutes` (2 giờ). Kỳ tuần thực hiện trích xuất, lọc, gộp, tóm tắt, xếp hạng, kiểm tra xuất bản và tạo báo cáo. EDA chỉ đọc kho, chạy riêng để đánh giá nguồn và luật lọc.
- Chatbot hỏi đáp (trang "Hỏi đáp", `make index`, `make chat`) được thêm ngày 11/11/2026: chỉ đọc tin đã publish và bài gốc của các tin đó, trích dẫn nguồn, không gọi công cụ; xem [nghiên cứu chatbot](chatbot_rag_research.md).
- Ngoài MVP gồm scope chưa duyệt, công cụ cào từ chatbot, Word/PDF, phân tích chuyên sâu, tư vấn y khoa hoặc chiến lược, email newsletter, Reddit, Xiaohongshu, Douyin, Baidu, Sogou WeChat và toàn văn Naver Cafe. Search dùng adapter API. LLM trong pipeline xử lý tin không có quyền gọi công cụ; từ 19/11/2026 chatbot được gọi công cụ chỉ đọc trên dữ liệu đã publish ([instruction đợt 3](intelligence_implementation_instructions.md#38-i7-chatbot-agent-chỉ-đọc)).

### 3.3. BRD chưa triển khai: ngoài MVP và các việc còn chờ

Luồng cộng đồng chỉ thử các trang công khai đã xác nhận. Naver Search API và một web search API còn chờ điều kiện tích hợp hoặc phê duyệt. Nguồn web crawl mới cần xác nhận từng nguồn.

Các khác biệt còn phải theo dõi gồm giới hạn độ phủ nguồn, bỏ blocklist theo quyết định 05/11 (lệch FR-04), bổ sung relevance vào ranking (D3), ngưỡng chất lượng (D4), mẫu báo cáo (D2), lịch/người nhận (D5) và chi phí (D6). Bản BRD được cung cấp thiếu mục 7.2 và 11. Tra trạng thái từng mục tại [truy vết FR](requirements_traceability.md#decisions-and-specification-gaps) và [quyết định MVP](open_decisions.md#mvp-khác-brd).

## 4. Nguồn và chính sách thu thập

| Luồng | Cách thu thập trong MVP |
| --- | --- |
| `newsletter_website` | RSS của website/blog |
| `web_crawl` | Sitemap và trang danh sách đã duyệt. Chỉ dùng [Playwright](playwright.md) khi nguồn có `render_js: true` |
| `search_engine` | Bing News RSS theo từ khóa. Naver Search API và web search API đang tắt tại mốc rà soát |
| `social_community` | Thử bốn trang công khai được người dùng xác nhận 06/11. Mamari QA chỉ lấy câu hỏi, hai mục Hello Bacsi và MarryBaby chỉ lấy bài chính. Điều khoản còn chờ rà soát |

Danh sách bật/tắt ở [sources.yaml](../config/sources.yaml). Áp dụng [policy thu thập](../AGENTS.md#quy-tắc-bắt-buộc) cho URL và redirect. Lưu metadata link, ngày và lý do lọc trong frontier. Tách từ khóa khám phá khỏi bộ lọc scope. Từ 10/11, ứng viên cộng đồng cần khớp từ khóa scope trực tiếp. Các luồng khác còn cần tín hiệu thị trường cùng đoạn. AI vẫn chấm relevance và verifier vẫn kiểm chứng.

## 5. Luồng xử lý và AI

- Chuẩn hóa URL/nội dung, trích văn bản và ngày đăng, lọc tuổi/độ dài/scope, gộp bài cùng sự kiện bằng BGE-M3 tự host 1024 chiều. Bài đăng lại hoặc nghi seeding không tính là nguồn độc lập. Chạy lại theo URL chuẩn, hash nội dung và chữ ký kết quả để tái dùng vector hoặc kết quả đã xác minh.
- Phân loại ngắn trước khi trích xuất. Relevance 0 dừng trước trích xuất. Kết quả trích xuất qua JSON schema và kiểm chứng từng claim với đúng bằng chứng nguồn. Khi verifier bác hoặc thiếu claim/bằng chứng, có tối đa một lần sửa theo cấu hình 10/11. Tin qua sau sửa gắn `Cần kiểm tra`.
- Theo từng scope, lưu tiêu đề/tóm tắt, quốc gia, chủ đề, relevance 0–3, thông số, phản hồi nổi bật, mâu thuẫn, nguồn và cờ. Mỗi tin có một chiều chính gồm Dịch vụ mới, Nhu cầu khách hàng, Sản phẩm & công nghệ hoặc Thị trường & chuyên môn.
- Thiếu dữ liệu ghi `[Chưa có thông tin]` và gắn cờ. Mâu thuẫn nêu các giá trị kèm link. Quảng cáo trá hình và kiêng cữ dân gian được giữ để gắn cờ/trừ điểm. Lưu model, phiên bản prompt và chi phí cho mỗi kết quả AI.

Chi tiết thay đổi và cách kiểm chứng ở [quyết định ngày 10/11](archive/decision_log_2026-11.md#giảm-lỗi-llm-lọc-cộng-đồng-và-khảo-sát-ranking-ngày-10112026) và [gói triển khai](implementation_instructions.md). Ngân sách, ngưỡng lọc và giới hạn đầu vào đọc từ [pipeline.yaml](../config/pipeline.yaml).

## 6. Ranking và xu hướng

MVP V2 dùng `0.7R + 0.15F + 0.15S - P` (liên quan, độ mới, nguồn độc lập, điểm trừ; duyệt 10/11/2026), đa dạng hóa theo chiều, tối đa 3 tin mỗi chiều và 10 tin mỗi scope. Từ 12/11/2026 danh sách đã chọn bỏ tin R=1, tin đăng quá 14 ngày trước kỳ và tin thiếu tiêu đề, kể cả khi còn chỗ trống (`ranking.min_selected_relevance`, `max_selected_age_days`). V1 BRD dùng `F + S - P`. Đọc công thức chi tiết, giả định và E5 ở [ranking rationale](ranking_rationale.md). Kết quả `llm_proxy` là bằng chứng nghiên cứu. Đổi trọng số runtime cần số đo và phê duyệt D3.

Tab Xu hướng trong Tổng quan kỳ bắt buộc đếm tin đã publish theo tuần, scope và chủ đề, kèm nguồn đối chiếu. Nhãn Tăng/Giảm là thử nghiệm E6. Excel không có cột xu hướng.

## 7. Publish gate và tính nhất quán đầu ra

Mỗi scope phải có tin đạt relevance và đã xác minh, 100% tin có link, lỗi LLM dưới 10% và có bài hợp lệ từ **ít nhất 3 trong 4 luồng** (chốt 12/11/2026). Luồng được đếm trên tin đã xác minh của scope trong lượt này cộng các lượt trước, với ngày đăng trong `publish_gate.source_stream_window_days` (42 ngày) trước kỳ. Chỉ đếm luồng có bài thuộc tin hợp lệ của scope.

Kỳ quá khứ dựng bằng `make backfill-periods` dùng mốc thứ Hai 01:00 của tuần đó cho bộ lọc tuổi, điểm xếp hạng và cửa sổ luồng; chỉ dùng bài có ngày đăng trước mốc. Kỳ quá khứ qua gate được ghi là đã xuất bản, không thay kỳ mới hơn và không tự tạo Excel/email. Có thể mở kỳ đó trên trang Báo cáo để xem trước và tải file. Scope không đạt giữ kỳ cũ và hiện lý do. Mỗi scope có thể giữ một kỳ khác nhau. Dashboard báo cáo, Excel và email truy vết về các snapshot đã qua gate.

Tuần không có tin liên quan và không có lỗi LLM ghi nhận là tuần không có tin mới. Kỳ bị giữ do lỗi vẫn mang trạng thái lỗi. Trang vận hành chỉ xem metadata của bài chưa xuất bản.

Tin từ nguồn nước ngoài hiển thị tiếng Việt ở dashboard, Excel và email. Bước dịch chạy sau publish gate, chỉ dịch nghĩa, giữ số liệu và tên gốc trong ngoặc; snapshot đã kiểm chứng giữ chữ gốc để đối chiếu. Bản dịch không qua verifier; dashboard ghi rõ "Bản dịch máy".

Dòng nhắc dưới đây xuất hiện ở Tổng quan kỳ, Danh sách tin, Excel và email.

> Nội dung do AI tóm tắt, cần đối chiếu nguồn gốc; không phải tư vấn y khoa hay chiến lược.

## 8. Dashboard nội bộ

Các trang tin xem/lọc tóm tắt đã xuất bản và ghi phản hồi Hữu ích, Không hữu ích hoặc Chọn dùng. Các trang vận hành xem metadata kho thô, kết quả nguồn, lỗi AI, chi phí, trạng thái gate và giao báo cáo. Có thao tác từng bước hoặc toàn luồng theo [hướng dẫn vận hành](../README.md#web-app-và-luồng-e2e). Giao diện hiển thị lý do thao tác bị khóa, không hiện toàn văn hoặc tự nạp fixture.

Dashboard ghi tên từng kỳ theo mốc kỳ giờ Việt Nam, ví dụ `Kỳ 12/11/2026 14:30:00`. Nếu nhiều bản cùng mốc, bộ lọc hiện số bản và xếp bản thực hiện gần nhất trước. Các mục tổng hợp theo tuần ghi khoảng ngày từ thứ Hai đến Chủ nhật. Mã lượt chạy dùng để truy vết trong số liệu thô của trang Vận hành.

Điều hướng chia thành dashboard và vận hành, pipeline chi tiết, kho và hệ thống; thanh bên chỉ chứa điều hướng. Trang Giới thiệu gộp phần tài liệu và cài đặt: cấu hình đang áp dụng (chỉ đọc, không hiện bí mật hoặc địa chỉ nhận email), tài liệu dự án và URL nhúng đã xuất bản của Google Slides hoặc Canva để xem trong phiên.

## 9. Excel và email hằng tuần

| Đầu ra | Hợp đồng MVP |
| --- | --- |
| Sheet **Danh sách tin** | Một dòng mỗi tin theo scope, giảm dần theo điểm. Có tóm tắt, phân loại, nguồn, ngày, điểm, thông số/phản hồi, mâu thuẫn và cờ. [Schema cột hiện tại](../src/bc02/delivery/excel.py) |
| Sheet **Tổng hợp kỳ** | Kỳ, tổng tin, phân bố chiều/quốc gia và số liệu thu thập, loại, còn lại theo luồng. Số liệu vận hành là metadata |
| Email | Kỳ mới đính kèm Excel, tổng hợp số tin theo kỳ và scope, tóm tắt top 5 kèm link. Tuần không có kỳ mới gửi thông báo. Chính sách khởi đầu gửi tối thiểu một file/tháng nếu còn snapshot hợp lệ vào tuần cuối tháng |
| Xem trước | Tải Excel và `.eml` trên dashboard từ snapshot, độc lập bộ lọc thư viện, không gửi thư hoặc chiếm lượt giao tuần |

Tối đa một email/tuần, có ledger chống gửi trùng và đối soát trạng thái giao chưa rõ. SMTP chỉ cho dữ liệu thật khi `EMAIL_PROVIDER=smtp`, lần đầu và đổi người nhận cần xác nhận riêng. Các trường hợp khác ghi outbox. Lịch, cột và mẫu chính thức còn chờ D2/D5. Xem [quy trình đối soát](mvp_status.md#quy-trình-đối-soát-email).

Trang Báo cáo có lựa chọn kỳ hiện hành và tuần đã xuất bản, đặt tên theo khoảng ngày thứ Hai đến Chủ nhật giờ Việt Nam. Một tuần lấy lượt đạt gần nhất của mỗi scope trong chính tuần đó. Email xem trực tiếp và file `.eml` dùng cùng nội dung, kèm Excel của kỳ đã chọn. Sheet tổng hợp của báo cáo theo tuần chỉ đếm lượt thu thập trong tuần đó. Việc xem và tải file không ghi sổ giao báo cáo.

## 10. Kiến trúc, dữ liệu và vận hành

Docker Compose chạy PostgreSQL/pgvector, Streamlit và job. Pipeline thật dùng adapter LLM và BGE-M3 thật. Fixture dùng DB test riêng và outbox. CLI, dashboard và scheduler dùng khóa DB cho xử lý/giao báo cáo. Xem [lệnh dự án](../README.md#các-lệnh) và [vị trí code](implementation_instructions.md#2-repository-work-map).

## 11. Nghiệm thu và thực nghiệm

Kiểm chứng kỹ thuật theo [AGENTS.md](../AGENTS.md#kỹ-thuật-và-kiểm-chứng). Đối chiếu từng FR theo [bảng truy vết](requirements_traceability.md). BRD yêu cầu link và ngày đăng. Báo riêng tỷ lệ thiếu ngày, kể cả khi đã gắn cờ. Dùng [giao thức đánh giá](evaluation_protocol.md) để đo trên dữ liệu độc lập. Các ngưỡng chất lượng đề xuất cần chốt theo D4. Phân biệt kết quả fixture, dữ liệu thật và nghiệm thu nghiệp vụ.

## 12. Trạng thái repo và việc còn thiếu

Bảng đối chiếu từng hạng mục phạm vi MVP, bằng chứng chạy thật mới nhất và việc còn thiếu nằm ở [trạng thái MVP](mvp_status.md). Bằng chứng các lượt cũ ở [nhật ký rà soát](archive/07_mvp_review.md).

## 13. Quản lý thay đổi

Ghi quyết định, người duyệt và bằng chứng ở [sổ quyết định](open_decisions.md). Làm theo [quyền thay đổi](../AGENTS.md#khi-nào-phải-dừng-và-hỏi) trước khi cập nhật cấu hình hoặc hành vi.

Tra bản spec 1.4 đầy đủ và số liệu lịch sử bằng `git show c46ef08:docs/MVP_spec.md`.
