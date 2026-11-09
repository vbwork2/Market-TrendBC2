# TÀI LIỆU YÊU CẦU NGHIỆP VỤ

**Ứng dụng AI vào Báo cáo cập nhật xu hướng thị trường ở cữ và chăm sóc sau sinh**

| Thông tin | Chi tiết | Thông tin | Chi tiết |
|---|---|---|---|
| Mã tài liệu | AI-RPT-BC02 | Phiên bản | 1.1 |
| Business Owner | Vũ Công Xuân Minh | Người soạn (BA) | Thái Thiện Hưng; Nguyễn Trọng Thiên Khôi |
| PnL | VMEC | Khối / Phòng ban | Khối Kinh doanh |
| Trạng thái | Dự thảo | Ngày | 20/10/2026 |

## 1. Tóm tắt cho người phê duyệt

| Nội dung | Tóm tắt |
|---|---|
| Vấn đề | - Khối Kinh doanh cần theo dõi xu hướng mới về ở cữ, dịch vụ và sản phẩm chăm sóc sau sinh trong nước và quốc tế.<br>- Hiện chưa có lịch cập nhật định kỳ.<br>- Thông tin nằm rải rác trên nhiều nền tảng, nhiều ngôn ngữ, lẫn nhiều nguồn kém tin cậy. |
| Giải pháp | - Hằng tuần, AI thu thập tin theo 4 nhóm nguồn (Mục 3.4), không giới hạn trong một danh sách nền tảng hay đường link cố định.<br>- AI lọc tin trùng, tin rác, quảng cáo trá hình.<br>- AI tóm tắt bằng tiếng Việt, gắn chiều thông tin và chấm điểm xếp hạng.<br>- Hệ thống gửi file Excel qua email cho danh sách người nhận. |
| Đầu ra | File Excel gửi qua email hằng tuần, gồm 2 sheet (xem Mục 3.2). Tuần không có tin mới thì gửi email thông báo và gộp sang kỳ sau. Tối thiểu 1 file/tháng. |
| AI không làm | - Không lấy dữ liệu từ ảnh, video.<br>- Không dùng website bị cấm theo quy định chung của tập đoàn.<br>- Không trình bày nội dung kiêng cữ dân gian, quảng cáo như khuyến cáo y khoa.<br>- Không tự thêm thông tin ngoài nội dung nguồn.<br>- Không đưa khuyến nghị chiến lược. |
| Lợi ích kỳ vọng | - Khối Kinh doanh nhận tin đều đặn hằng tuần, bớt thời gian tự tìm.<br>- Mỗi tin có tóm tắt tiếng Việt, link nguồn, ngày đăng và điểm xếp hạng.<br>- Theo dõi được nguồn quốc tế (Trung Quốc, Hàn Quốc, Nhật Bản...) vốn khó theo dõi thủ công. |
| Cấp rủi ro | Thấp đến trung bình (đề xuất). Dữ liệu công khai, chỉ lấy text, kết quả dùng nội bộ. Người dùng xác nhận tin trước khi sử dụng. |
| Phạm vi pilot | Chủ đề ở cữ, 4 chiều thông tin (Mục 3.3), thu thập theo 4 nhóm nguồn (Mục 3.4). |

**Các nội dung cần người phê duyệt chốt:**

| # | Nội dung | Tham chiếu |
|---|---|---|
| D1 | Phạm vi pilot và 4 chiều thông tin | Mục 2.3, 3.3 |
| D2 | Cấu trúc file Excel và nội dung email | Mục 3.2 |
| D3 | Cách tính điểm xếp hạng | Mục 3.5 |
| D4 | Ngưỡng chất lượng tối thiểu | Mục 7.2 |
| D5 | Lịch gửi và danh sách người nhận | Mục 11 |
| D6 | Nguồn lực và chi phí | Mục 1 |

## 2. Bối cảnh, mục tiêu & phạm vi

### 2.1 Vấn đề hiện tại

| # | Vấn đề | Ảnh hưởng |
|---|---|---|
| 1 | Thông tin về ở cữ, chăm sóc sau sinh nằm trên nhiều nền tảng (website, báo cáo, mạng xã hội) và nhiều ngôn ngữ (Việt, Anh, Trung, Hàn, Nhật). | - Khó theo dõi đầy đủ.<br>- Dễ bỏ sót mô hình, dịch vụ, xu hướng mới. |
| 2 | Chưa có quy trình cập nhật thông tin thị trường ở cữ theo định kỳ. | - Thông tin đến không đều.<br>- Phụ thuộc người tự đi tìm. |
| 3 | Nhiều nguồn kém tin cậy: kiêng cữ dân gian, quảng cáo trá hình. | - Khó phân biệt thông tin thật.<br>- Dễ dùng sai thông tin. |

### 2.2 Mục tiêu & chỉ số đo lường

| Chỉ số | Hiện tại | Mục tiêu | Cách đo | Tần suất |
|---|---|---|---|---|
| Tần suất cập nhật | Chưa có định kỳ | 100% số tuần có gửi file hoặc email thông báo | Số tuần có gửi / Tổng số tuần | Hàng tháng |
| Tin có đủ nguồn | N/A | 100% tin có link nguồn và ngày đăng | Kiểm tra file đầu ra | Mỗi kỳ |

### 2.3 Phạm vi

| Hạng mục | Trong phạm vi | Ngoài phạm vi |
|---|---|---|
| Nội dung | Tin, xu hướng mới về ở cữ và dịch vụ, sản phẩm chăm sóc sau sinh, trong nước và quốc tế. | Phân tích chuyên sâu, khuyến nghị chiến lược. |
| Chức năng | - Thu thập tự động theo 4 nhóm nguồn (Mục 3.4).<br>- Trích xuất văn bản.<br>- Lọc tin trùng, tin rác, seeding, tin cũ, tin lạc chủ đề.<br>- Tóm tắt tiếng Việt, gắn chiều thông tin.<br>- Chấm điểm xếp hạng.<br>- Gửi file theo lịch. | - Lấy dữ liệu từ ảnh, video.<br>- Website bị cấm theo quy định chung của tập đoàn. |
| Ngôn ngữ | - Nguồn đầu vào: đa ngôn ngữ (Việt, Anh, Trung, Hàn, Nhật...).<br>- Đầu ra: tiếng Việt. | Đầu ra ngôn ngữ khác. |
| Người dùng | Khối Kinh doanh | Các khối khác |
| Đầu ra | File Excel gửi qua email. | Word, PDF, dashboard (giai đoạn sau). |
| Tần suất | Hằng tuần. Tuần không có tin mới thì gửi email thông báo, gộp sang kỳ sau. Tối thiểu 1 file/tháng. | |

### 2.4 Các bên liên quan

| Vai trò | Đơn vị / Họ tên | Trách nhiệm chính |
|---|---|---|
| Business Owner | Vũ Công Xuân Minh | Chịu trách nhiệm cuối về mục tiêu và phê duyệt |
| Người dùng chính | Khối Kinh doanh | Dùng thử, đánh giá tin, phản hồi |
| BA | Thái Thiện Hưng; Nguyễn Trọng Thiên Khôi | Phân tích yêu cầu, điều phối tài liệu |
| Data & AI | Team AI (VSF) | Xây dựng và đánh giá giải pháp AI |
| Pháp chế / Bảo mật | DPO; VinSOC | Đánh giá tuân thủ, cung cấp danh sách website bị cấm |
| Quản lý chất lượng | Team QC (VSF) | Giám sát chất lượng, xử lý sự cố |

## 3. Báo cáo & vai trò của AI

### 3.1 Thông tin báo cáo

| Thuộc tính | Nội dung | Thuộc tính | Nội dung |
|---|---|---|---|
| Tên báo cáo | Báo cáo cập nhật xu hướng thị trường (dữ liệu ở cữ) | Nhóm | Kinh doanh |
| Người tạo | AI tổng hợp; người dùng xác nhận khi sử dụng tin | Người xác nhận | Thành viên khối kinh doanh |
| Người sử dụng | Khối Kinh doanh | Tần suất | Hằng tuần, tối thiểu 1 file/tháng |
| Định dạng hiện tại | Chưa có. Tìm kiếm thủ công khi cần | Định dạng mới | File Excel gửi qua email |
| Ngôn ngữ đầu ra | Tiếng Việt | Quy định liên quan | Danh sách website bị cấm theo quy định chung của tập đoàn (DPO, VinSOC) |

### 3.2 Cấu trúc báo cáo

Mỗi kỳ, hệ thống gửi một email kèm file Excel. Email liệt kê **5 tin có điểm cao nhất** và **số tin trong file**.

File Excel gồm **2 sheet**:

| Sheet | Nội dung | Nguồn dữ liệu | Bắt buộc |
|---|---|---|---|
| 1. Danh sách tin | Mỗi dòng là một tin, xếp theo điểm từ cao xuống thấp.<br>- Tiêu đề và tóm tắt tiếng Việt.<br>- Chiều thông tin, quốc gia, ngôn ngữ gốc.<br>- Link gốc và các link cùng nội dung đã gộp.<br>- Ngày đăng, ngày thu thập.<br>- Số nguồn độc lập, điểm xếp hạng.<br>- Thông số sản phẩm, phản hồi nổi bật (nếu bài có).<br>- Cờ "Cần kiểm tra" kèm lý do. | Văn bản bài gốc, ngày đăng, link gốc | Có |
| 2. Tổng hợp kỳ | - Số tin theo từng chiều thông tin.<br>- Số tin theo quốc gia.<br>- Số tin thu được, số tin bị loại, số tin còn lại theo từng luồng thu thập. | Sheet 1 và nhật ký thu thập | Có |

Danh sách cột trên là đề xuất ban đầu, chốt lại ở giai đoạn PoC. Thông số sản phẩm và phản hồi nổi bật chỉ điền khi bài gốc có thông tin.

### 3.3 Chiều thông tin theo dõi

Mỗi tin được gắn **1 chiều thông tin chính**.

| Chiều thông tin | Nội dung theo dõi |
|---|---|
| Dịch vụ mới | Mô hình ở cữ, gói dịch vụ sau sinh... |
| Nhu cầu khách hàng | Hành vi, nhu cầu mới, vấn đề thường gặp... |
| Sản phẩm & công nghệ | Thiết bị, ứng dụng, giải pháp hỗ trợ sau sinh... |
| Thị trường & chuyên môn | Xu hướng ngành, số liệu, chính sách liên quan... |

### 3.4 Nguồn dữ liệu gợi ý

| Luồng thu thập | Nguồn gợi ý | Cách thu thập |
|---|---|---|
| Newsletter & website | Substack, các trang femtech, cẩm nang bệnh viện, email chuỗi bán lẻ... | RSS, email đăng ký nhận tin |
| Web crawl định kỳ | Báo cáo thị trường (iiMedia, CBNData), cẩm nang y khoa, website chuỗi ở cữ lớn... | Crawl theo lịch |
| Search engine | Naver (Hàn Quốc), Sogou WeChat (Trung Quốc), Google, Baidu... | Search API / MCP theo bộ từ khóa |
| Mạng xã hội & cộng đồng | Xiaohongshu (Trung Quốc), Mamari QA (Nhật Bản), Naver Cafe (Hàn Quốc), Douyin, Reddit... | Social tag, chỉ lấy phần text |

Nguồn dữ liệu được phân theo nhóm kênh và cách thu thập, **không giới hạn** ở các nền tảng hay đường link nêu trong bảng.

### 3.5 Chỉ số trong báo cáo & cách tính

| Chỉ số | Cách tính | Sheet |
|---|---|---|
| Số nguồn độc lập | Đếm số nguồn khác nhau cùng đưa một thông tin (khác trang, khác tác giả), sau khi đã loại bài đăng lại và seeding | 1 |
| Điểm độ mới | Bài đăng càng gần ngày thu thập thì điểm càng cao | 1 |
| Điểm xếp hạng | Điểm độ mới + Điểm số nguồn độc lập - Điểm trừ nguồn kém tin cậy. Trọng số của từng phần chốt ở giai đoạn PoC | 1 |
| Số tin theo chiều thông tin | Đếm số tin có cùng chiều thông tin trong kỳ | 2 |
| Số tin theo quốc gia | Đếm số tin có cùng quốc gia trong kỳ | 2 |
| Tỷ lệ tin bị loại | Số tin bị loại / Số tin thu được × 100, tính theo từng luồng | 2 |

Nguồn kém tin cậy gồm nội dung kiêng cữ dân gian và quảng cáo trá hình. Các tin này bị trừ điểm và gắn cờ **"Cần kiểm tra"**, không bị xóa khỏi file.

### 3.6 Quy tắc cho AI

| Quy tắc | Nội dung |
|---|---|
| AI được phép | - Thu thập, trích xuất, lọc tin từ nguồn hợp lệ.<br>- Tóm tắt bằng tiếng Việt, gắn chiều thông tin.<br>- Tính điểm xếp hạng cho từng tin. |
| AI không được phép | - Lấy dữ liệu từ ảnh, video.<br>- Dùng website bị cấm theo quy định chung của tập đoàn.<br>- Đưa thông tin không có trong bài gốc.<br>- Đưa khuyến nghị chiến lược. |
| Khi thiếu dữ liệu | Ghi "[Chưa có thông tin]" và gắn cờ "Cần kiểm tra". |
| Khi dữ liệu mâu thuẫn | Nêu các giá trị kèm link nguồn, gắn cờ "Cần kiểm tra". |
| Tin trùng lặp | Gộp thành 1 tin, giữ đủ các link cùng nội dung. |
| Cách viết | Ngắn gọn, khách quan, tiếng Việt. Giữ thuật ngữ gốc khi cần, kèm giải thích ngắn. |

## 4. Thay đổi quy trình

**Quy trình hiện tại (AS-IS) và đề xuất (TO-BE)**

*Sơ đồ dưới đây được chuyển từ hình quy trình trong PDF sang Mermaid để có thể hiển thị và chỉnh sửa trong Markdown.*

```mermaid
flowchart LR
    subgraph ASIS["Hiện tại (AS-IS) — Khối Kinh doanh (thủ công)"]
        direction TB
        A0(["Khi cần thông tin"]) --> A1["1. Thu thập<br/>Tự tìm khi cần, không định kỳ"]
        A1 --> A2["2. Trích xuất<br/>Đọc từng bài, copy tay"]
        A2 --> A3["3. Lọc<br/>Tự loại tin trùng, quảng cáo"]
        A3 --> A4["4. Tóm tắt<br/>Tự tóm tắt, tự dịch"]
        A4 --> A5["5. Xếp hạng<br/>Theo kinh nghiệm cá nhân"]
        A5 --> A6["6. Gửi BO<br/>Khi cần, không theo lịch"]
        A6 --> A7(["Kết thúc"])
    end

    subgraph TOBE["Đề xuất (TO-BE) — Bán tự động"]
        direction TB
        B0(["Lịch chạy hàng tuần"]) --> B1["1. Thu thập<br/>Thu thập tin theo 4 nhóm nguồn"]
        subgraph PROCESS["Hệ thống AI — Ghi vào file Excel"]
            direction TB
            B2["2. Trích xuất<br/>Lấy văn bản, link gốc, ngày đăng"] --> B3["3. Lọc<br/>Bỏ tin trùng lặp, rác, seeding"]
            B3 --> B4["4. Tóm tắt<br/>Tóm tắt nhanh bằng tiếng Việt, gắn chủ đề"]
            B4 --> B5["5. Xếp hạng<br/>Theo độ mới và số nguồn độc lập nhắc lại"]
        end
        B1 --> B2
        B5 --> Q{"Có tin mới?"}
        Q -->|Có| B6["6. Gửi file Excel<br/>Gồm thông tin từ bước 2–5, gửi qua email"]
        Q -->|Không| B7["Gửi email thông báo<br/>Gộp tin sang kỳ sau<br/>(tối thiểu 1 file/tháng)"]
        B6 --> C1["Khối Kinh doanh: Nhận email<br/>File Excel hoặc thông báo không có tin"]
        B7 --> C1
        C1 --> C2["Xem tin và phản hồi<br/>Lựa chọn tin sẽ sử dụng và đánh giá mức độ hữu ích của các thông tin AI tổng hợp"]
        C2 --> C3(["Kết thúc"])
    end
```

| # | Bước | Hiện tại (AS-IS) | Đề xuất (TO-BE) |
|---|---|---|---|
| 1 | Thu thập | Tìm kiếm thủ công, không định kỳ. | Thu thập tự động theo lịch qua 4 luồng ở Mục 3.4. |
| 2 | Trích xuất | Tự đọc từng bài, chép lại thông tin cần. | Lấy văn bản, ngày đăng, link gốc, thông số sản phẩm, phản hồi nổi bật. Chỉ lấy text. |
| 3 | Lọc | Tự đánh giá để loại tin trùng, quảng cáo, tin kém tin cậy. | Gộp tin trùng, loại tin rác, seeding, tin cũ, tin lạc chủ đề. |
| 4 | Tóm tắt | Tự đọc, tự dịch nguồn nước ngoài. | AI tóm tắt tiếng Việt, gắn chiều thông tin. |
| 5 | Xếp hạng | Tự đánh giá theo kinh nghiệm. | Chấm điểm theo cách tính ở Mục 3.5. |
| 6 | Gửi BO Khối Kinh doanh | Tổng hợp khi cần, không theo lịch. | Gửi email kèm file Excel hằng tuần. Người dùng xem tin và phản hồi sau đó chọn tin sẽ sử dụng. |

## 5. Yêu cầu chức năng

| ID | Yêu cầu | Tiêu chí chấp nhận |
|---|---|---|
| FR-01 | Thu thập tự động | - Chạy tự động theo lịch.<br>- Ghi nhận số tin thu được theo từng luồng. |
| FR-02 | Trích xuất văn bản | - Lấy được văn bản, ngày đăng, link gốc.<br>- Lấy thông số sản phẩm, phản hồi nổi bật khi bài có.<br>- Chỉ lấy text, không lấy từ ảnh, video. |
| FR-03 | Lọc tin | - Không còn tin trùng trong file đầu ra.<br>- Tin cùng nội dung được gộp, giữ đủ link.<br>- Loại tin rác, seeding, tin cũ, tin lạc chủ đề. |
| FR-04 | Loại website bị cấm | Áp dụng đúng danh sách website bị cấm do DPO, VinSOC cung cấp. |
| FR-05 | Tóm tắt và gắn chiều thông tin | - Tóm tắt tiếng Việt chỉ dựa trên nội dung bài gốc.<br>- Mỗi tin có link nguồn.<br>- Mỗi tin gắn 1 trong 4 chiều thông tin ở Mục 3.3. |
| FR-06 | Chấm điểm xếp hạng | - Điểm tính theo Mục 3.5.<br>- Nguồn kém tin cậy bị trừ điểm và gắn cờ. |
| FR-07 | Xuất file và gửi email | - File Excel đúng cấu trúc Mục 3.2.<br>- Gửi hằng tuần theo lịch và danh sách người nhận đã chốt.<br>- Tuần không có tin mới thì gửi email thông báo.<br>- Tối thiểu 1 file/tháng. |
