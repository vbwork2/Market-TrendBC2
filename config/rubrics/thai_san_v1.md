# Rubric độ liên quan: Dịch vụ thai sản, phiên bản 1.1

11/11/2026: bản đầu, theo `docs/scope_expansion_research.md`.
12/11/2026: nêu rõ điểm 0 cho tin ngoài scope (rà soát đầu ra: tin ở cữ, IVF, nghỉ kết hôn bị chấm 3).

Dùng cho cả LLM và người gán nhãn. Bản này là nháp, cần Khối Kinh doanh rà soát trước khi gán nhãn.

**Câu hỏi:** tin này có cho Khối Kinh doanh biết điều mới về thị trường dịch vụ và sản phẩm thai sản hay không?

Dịch vụ thai sản gồm khám thai, sàng lọc trước sinh, gói sinh, dịch vụ đỡ đẻ, sinh mổ hoặc sinh thường tại bệnh viện, phòng khám, trung tâm sinh, cùng ứng dụng, thiết bị và chính sách cho thai phụ.

| Điểm | Ý nghĩa | Dấu hiệu |
| --- | --- | --- |
| 3 | Liên quan trực tiếp, đáng đọc | Gói dịch vụ, cơ sở, công nghệ mới; giá và chi phí; số liệu thị trường; chính sách, trợ cấp, bảo hiểm thai sản; thay đổi rõ về nhu cầu |
| 2 | Liên quan, có thông tin hữu ích | Nói về dịch vụ thai sản và có chi tiết cụ thể, nhưng không phải điều mới hoặc phạm vi hẹp |
| 1 | Chạm chủ đề | Nhắc thoáng qua; lời khuyên sức khỏe chung cho mẹ bầu không có thông tin thị trường |
| 0 | Không liên quan | Lạc chủ đề, tin rác, tin thời sự chỉ có nhân vật đang mang thai, tin chỉ về mẹ sau sinh hoặc trẻ |

## Quy tắc

- Chấm theo nội dung bài, không chấm theo tên nguồn.
- Chấm mức độ liên quan, không chấm độ tin cậy. Độ tin cậy được xử lý bằng cờ riêng.
- Quảng cáo trá hình và nội dung kiêng cữ dân gian vẫn được chấm điểm, rồi gắn `unreliable_source`.
- Chỉ gắn `unreliable_source` cho hai loại trong BRD 3.5: quảng cáo trá hình và kiêng cữ dân gian trình bày như lời khuyên. Thông cáo ra mắt dịch vụ, tin chính sách, báo cáo thị trường, câu hỏi cộng đồng và nguồn thứ cấp không gắn cờ này.
- Nghi ngờ về độ liên quan thì hạ điểm, không ghi vào lý do `Cần kiểm tra`.
- Bài y khoa chỉ được điểm cao khi cho thấy thay đổi về dịch vụ, sản phẩm, nhu cầu hoặc chính sách. Không chuyển nội dung y khoa thành lời khuyên.
- Phân vân giữa hai mức thì chọn mức thấp hơn.
- Tin về dịch vụ sau sinh thuộc `cham_soc_sau_sinh`; tin về lưu trú ở cữ thuộc `o_cu`. Gói trọn gói trước và sau sinh có thể thuộc nhiều scope. Khi đó chấm riêng cho từng scope.
- Tin về điều trị hiếm muộn, IVF thuộc `ho_tro_sinh_san`, không thuộc scope này.
- Chấm 0 ở scope này khi tin chỉ nói về: trung tâm ở cữ (산후조리원, 月子中心, 産後ケア施設), dịch vụ chăm sóc mẹ và bé sau khi sinh tại nhà hoặc khách sạn, chi phí hay trợ cấp ở cữ; điều trị hiếm muộn, IVF, trữ đông trứng, trợ cấp hiếm muộn, kể cả khi bài dùng chữ "mang thai"; nghỉ kết hôn, trợ cấp nuôi con không gắn với thai kỳ hoặc ca sinh.
- Gói chính sách gồm nhiều mục chỉ được điểm ở scope này theo phần nói về thai kỳ và sinh nở. Không có chi tiết cho phần đó thì tối đa 1.

## Chiều thông tin

Chọn 1 chiều chính.

| Mã | Nội dung |
| --- | --- |
| `dich_vu_moi` | Gói khám thai, gói sinh, mô hình chăm sóc thai sản mới |
| `nhu_cau_khach_hang` | Hành vi, nhu cầu mới, vấn đề thường gặp của thai phụ và gia đình |
| `san_pham_cong_nghe` | Thiết bị, ứng dụng, giải pháp theo dõi thai kỳ |
| `thi_truong_chuyen_mon` | Xu hướng ngành, số liệu, chính sách, trợ cấp |
