# Quyết định còn mở

Cập nhật ngày 02/11/2026. Code làm theo cột "Cách MVP đang làm" cho đến khi có quyết định khác.

## MVP khác BRD

| # | BRD | Cách MVP đang làm | Người chốt |
| --- | --- | --- | --- |
| 1 | Đầu ra là Excel qua email. Dashboard để giai đoạn sau. | Làm dashboard. Không làm FR-07. | BO |
| 2 | Pilot chỉ có chủ đề ở cữ. | Chạy 2 scope: ở cữ và chăm sóc sau sinh. | BO |
| 3 | Thu thập theo 4 luồng. | Làm 3 luồng. Luồng mạng xã hội chỉ có đoạn tóm tắt từ Naver API. | BO, DPO |
| 4 | Điểm gồm độ mới, số nguồn, điểm trừ. | Thêm điểm độ liên quan R. V1 vẫn giữ công thức gốc để so sánh. | BO (D3) |

## Chờ phê duyệt trước khi chạy thật

- BO duyệt dashboard và 2 scope.
- DPO và VinSOC cung cấp danh sách website bị cấm.
- DPO xác nhận cách dùng dữ liệu công khai, điều khoản nguồn và thời hạn lưu văn bản thô 90 ngày.
- DPO đọc điều khoản của Exa và Firecrawl. Sau đó so sánh bằng 100 truy vấn thật. Đề xuất ngày 03/11/2026 đổi sang Tavily và Exa, xem `docs/web_search_proposal.md`.
- Chốt nhà cung cấp LLM API đã được duyệt. Ngày 03/11/2026, người dùng chọn OpenAI cho bước trích xuất và kiểm chứng (`LLM_PROVIDER=openai`). Vẫn cần DPO xác nhận điều khoản dữ liệu và chốt model, đơn giá.
- Người dùng xác nhận bật thêm CDC Newsroom, Korea Biomedical Review và theAsianparent SG. Cả 3 đã đọc được feed và robots.txt ngày 03/11 nhưng nằm ngoài danh sách đã duyệt.
- Khối Kinh doanh rà soát danh sách `topics` của 2 domain pack. Đây là từ vựng cố định cho trang Xu hướng.
- Kỳ thật chỉ có 1 luồng nguồn (`newsletter_website`) nên luôn bị publish gate giữ lại. Cần duyệt Naver hoặc web search API, hoặc thêm nguồn `web_list`, để đủ 3 luồng.
- Khối Kinh doanh cử 2 người gán nhãn.
- Khối Kinh doanh xác nhận danh sách nguồn và từ khóa ban đầu.

## Thiếu trong tài liệu

- Bản BRD trong gói kết thúc ở Mục 5. BRD có nhắc Mục 7.2 về ngưỡng chất lượng và Mục 11 về lịch gửi, nhưng hai mục này không có trong file. Nếu có bản đầy đủ, hãy thêm vào `docs/`.
- Các mục tiêu nghiệm thu trong `docs/design.md` là đề xuất, chưa được BO chốt.
- Tên file gốc của BRD là `BRD_BC53_Xu_huong_thi_truong.pdf`, còn mã trong tài liệu là AI-RPT-BC02. Gói này dùng mã BC02.

## Giả định do bản bàn giao đặt thêm

Các giá trị này chưa có trong thiết kế đã thống nhất. Hãy kiểm chứng hoặc đổi khi có dữ liệu.

| Giả định | Giá trị | Lý do |
| --- | --- | --- |
| Tin không có ngày đăng | F = 0, hiện `[Chưa có thông tin]`, gắn cờ | Không để tin chưa rõ ngày leo hạng vì độ mới |
| Chỉ số "100% có ngày đăng" | Tính cả tin đã gắn cờ thiếu ngày, và báo cáo riêng số tin này | BRD Mục 2.2 và 3.6 cần được đọc cùng nhau |
| Độ dài tối thiểu | 200 ký tự | Lọc trang quá ngắn. Tiếng Trung, Hàn, Nhật có thể cần ngưỡng riêng |
| Tuổi tin tối đa | 42 ngày | Khớp với 6 tuần backfill |
| Trọng số V1 | Bằng nhau | BC02 chưa chốt |
| Mọi nguồn cho từ khóa | Naver chỉ nhận tiếng Hàn. Web search nhận các ngôn ngữ còn lại | Tránh trả phí cho truy vấn trùng |
| Công cụ dự án | Alembic, Pydantic, ruff, mypy, pytest | Mặc định cho phần dựng workspace |
| Nhãn xu hướng | Tăng khi kỳ mới nhất ≥ 3 tin và ≥ 1,5 lần trung bình 4 kỳ trước; Giảm khi kỳ mới nhất ≤ trung bình / 1,5; chỉ gắn nhãn khi đủ 8 kỳ | Chưa có chỉ số chuẩn; kiểm chứng ở E6 |
| Hạn mức LLM | 25 tin mỗi scope mỗi kỳ, mỗi tin 2 lần gọi | Giữ trong `max_calls_per_run` = 120 |
| Feed theo từ khóa | Bài từ tag feed được tải dù tiêu đề không chứa từ khóa, nhưng toàn văn vẫn phải khớp scope | Tag do nguồn gán đáng tin hơn tiêu đề; kiểm chứng ở E1 và E4 |
