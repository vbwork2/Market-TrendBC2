# Rubric độ liên quan: Ở cữ, phiên bản 1.1

10/11/2026: làm rõ `unreliable_source` theo BRD 3.5 (rà soát lượt `b0dd9c93`).

Dùng cho cả LLM và người gán nhãn. Bản này là nháp, cần Khối Kinh doanh rà soát trước khi gán nhãn.

**Câu hỏi:** tin này có cho Khối Kinh doanh biết điều mới về thị trường ở cữ hay không?

Ở cữ gồm trung tâm ở cữ, dịch vụ ở cữ tại nhà, mô hình lưu trú sau sinh như 月子中心 và 산후조리원, cùng sản phẩm và nhu cầu gắn trực tiếp với các dịch vụ này.

| Điểm | Ý nghĩa | Dấu hiệu |
| --- | --- | --- |
| 3 | Liên quan trực tiếp, đáng đọc | Mô hình, gói dịch vụ, sản phẩm mới; số liệu thị trường; chính sách; thay đổi rõ về nhu cầu khách hàng |
| 2 | Liên quan, có thông tin hữu ích | Nói về ở cữ và có chi tiết cụ thể, nhưng không phải điều mới hoặc phạm vi hẹp |
| 1 | Chạm chủ đề | Nhắc ở cữ thoáng qua, hoặc nội dung chung chung không có chi tiết để dùng |
| 0 | Không liên quan | Lạc chủ đề, tin rác, hoặc từ khóa trùng nghĩa khác |

## Quy tắc

- Chấm theo nội dung bài, không chấm theo tên nguồn.
- Chấm mức độ liên quan, không chấm độ tin cậy. Độ tin cậy được xử lý bằng cờ riêng.
- Quảng cáo trá hình và nội dung kiêng cữ dân gian vẫn được chấm điểm, rồi gắn `unreliable_source`.
- Chỉ gắn `unreliable_source` cho hai loại trong BRD 3.5: quảng cáo trá hình (nội dung quảng bá trình bày như tin độc lập, đánh giá hoặc bài người dùng mà không công bố) và kiêng cữ dân gian trình bày như lời khuyên. Thông cáo ra mắt dịch vụ, sản phẩm, tin sự kiện, tin chính sách, báo cáo thị trường, câu hỏi cộng đồng và nguồn thứ cấp không gắn cờ này.
- Nghi ngờ về độ liên quan thì hạ điểm, không ghi vào lý do `Cần kiểm tra`.
- Phân vân giữa hai mức thì chọn mức thấp hơn.
- Chăm sóc mẹ sau sinh tại nhà hoặc tại phòng khám, không có yếu tố ở cữ, thuộc scope `cham_soc_sau_sinh`.
- Một tin có thể liên quan cả 2 scope. Khi đó chấm riêng cho từng scope.

## Chiều thông tin

Chọn 1 chiều chính.

| Mã | Nội dung |
| --- | --- |
| `dich_vu_moi` | Mô hình ở cữ, gói dịch vụ sau sinh |
| `nhu_cau_khach_hang` | Hành vi, nhu cầu mới, vấn đề thường gặp |
| `san_pham_cong_nghe` | Thiết bị, ứng dụng, giải pháp hỗ trợ sau sinh |
| `thi_truong_chuyen_mon` | Xu hướng ngành, số liệu, chính sách |
