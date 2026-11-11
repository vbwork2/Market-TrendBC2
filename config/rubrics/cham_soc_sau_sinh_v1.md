# Rubric độ liên quan: Chăm sóc sau sinh, phiên bản 1.1

10/11/2026: làm rõ `unreliable_source` theo BRD 3.5 (rà soát lượt `b0dd9c93`).

Dùng cho cả LLM và người gán nhãn. Bản này là nháp, cần Khối Kinh doanh rà soát trước khi gán nhãn.

**Câu hỏi:** tin này có cho Khối Kinh doanh biết điều mới về thị trường dịch vụ và sản phẩm chăm sóc sau sinh hay không?

Chăm sóc sau sinh gồm dịch vụ và sản phẩm cho mẹ sau sinh, như phục hồi, dịch vụ hậu sản, chăm sóc tại nhà hoặc tại phòng khám, ứng dụng và thiết bị hỗ trợ.

| Điểm | Ý nghĩa | Dấu hiệu |
| --- | --- | --- |
| 3 | Liên quan trực tiếp, đáng đọc | Dịch vụ, sản phẩm, công nghệ mới; số liệu thị trường; chính sách; thay đổi rõ về nhu cầu khách hàng |
| 2 | Liên quan, có thông tin hữu ích | Nói về chăm sóc sau sinh và có chi tiết cụ thể, nhưng không phải điều mới hoặc phạm vi hẹp |
| 1 | Chạm chủ đề | Nhắc thoáng qua, hoặc lời khuyên chung không có thông tin thị trường |
| 0 | Không liên quan | Lạc chủ đề, tin rác, nội dung chỉ về thai kỳ hoặc chăm sóc trẻ, không gắn với mẹ sau sinh |

## Quy tắc

- Chấm theo nội dung bài, không chấm theo tên nguồn.
- Chấm mức độ liên quan, không chấm độ tin cậy. Độ tin cậy được xử lý bằng cờ riêng.
- Quảng cáo trá hình và nội dung kiêng cữ dân gian vẫn được chấm điểm, rồi gắn `unreliable_source`.
- Chỉ gắn `unreliable_source` cho hai loại trong BRD 3.5: quảng cáo trá hình (nội dung quảng bá trình bày như tin độc lập, đánh giá hoặc bài người dùng mà không công bố) và kiêng cữ dân gian trình bày như lời khuyên. Thông cáo ra mắt dịch vụ, sản phẩm, tin sự kiện, tin chính sách, báo cáo thị trường, câu hỏi cộng đồng và nguồn thứ cấp không gắn cờ này.
- Nghi ngờ về độ liên quan thì hạ điểm, không ghi vào lý do `Cần kiểm tra`.
- Bài y khoa chỉ được điểm cao khi cho thấy thay đổi về dịch vụ, sản phẩm, nhu cầu hoặc chính sách.
- Phân vân giữa hai mức thì chọn mức thấp hơn.
- Tin về mô hình lưu trú ở cữ thuộc scope `o_cu`, và thuộc thêm scope này nếu có nội dung dịch vụ chăm sóc sau sinh.
- Một tin có thể liên quan cả 2 scope. Khi đó chấm riêng cho từng scope.

## Chiều thông tin

Chọn 1 chiều chính.

| Mã | Nội dung |
| --- | --- |
| `dich_vu_moi` | Gói dịch vụ sau sinh, mô hình chăm sóc mới |
| `nhu_cau_khach_hang` | Hành vi, nhu cầu mới, vấn đề thường gặp |
| `san_pham_cong_nghe` | Thiết bị, ứng dụng, giải pháp hỗ trợ sau sinh |
| `thi_truong_chuyen_mon` | Xu hướng ngành, số liệu, chính sách |
