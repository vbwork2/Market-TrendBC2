# Rubric độ liên quan: Hỗ trợ sinh sản (IVF), phiên bản 1.1

11/11/2026: bản đầu, theo `docs/scope_expansion_research.md`.
12/11/2026: nêu rõ điểm 0 cho tin ở cữ, sau sinh (rà soát đầu ra: tin dừng trợ cấp ở cữ bị chấm 3).

Dùng cho cả LLM và người gán nhãn. Bản này là nháp, cần Khối Kinh doanh rà soát trước khi gán nhãn.

**Câu hỏi:** tin này có cho Khối Kinh doanh biết điều mới về thị trường dịch vụ hỗ trợ sinh sản hay không?

Hỗ trợ sinh sản gồm điều trị hiếm muộn, thụ tinh ống nghiệm (IVF), thụ tinh nhân tạo (IUI), trữ đông trứng và phôi, cơ sở và chuỗi hỗ trợ sinh sản, công nghệ phòng lab, cùng chính sách, bảo hiểm và trợ cấp liên quan.

| Điểm | Ý nghĩa | Dấu hiệu |
| --- | --- | --- |
| 3 | Liên quan trực tiếp, đáng đọc | Cơ sở, dịch vụ, kỹ thuật mới; giá và chi phí; đầu tư, mở rộng chuỗi; số liệu thị trường; chính sách, bảo hiểm, trợ cấp |
| 2 | Liên quan, có thông tin hữu ích | Nói về hỗ trợ sinh sản và có chi tiết cụ thể, nhưng không phải điều mới hoặc phạm vi hẹp |
| 1 | Chạm chủ đề | Nhắc thoáng qua; câu chuyện cá nhân không có thông tin dịch vụ hay thị trường |
| 0 | Không liên quan | Lạc chủ đề, tin rác, tin chỉ về thai kỳ hoặc sau sinh |

## Quy tắc

- Chấm theo nội dung bài, không chấm theo tên nguồn.
- Chấm mức độ liên quan, không chấm độ tin cậy. Độ tin cậy được xử lý bằng cờ riêng.
- Quảng cáo trá hình vẫn được chấm điểm, rồi gắn `unreliable_source`.
- Chỉ gắn `unreliable_source` cho hai loại trong BRD 3.5: quảng cáo trá hình và kiêng cữ dân gian trình bày như lời khuyên. Thông cáo của cơ sở, tin chính sách, báo cáo thị trường, câu hỏi cộng đồng và nguồn thứ cấp không gắn cờ này.
- Tỷ lệ thành công do cơ sở tự công bố là thông tin của nguồn, không phải số liệu đã kiểm chứng. Tóm tắt phải ghi rõ ai công bố.
- Nghi ngờ về độ liên quan thì hạ điểm, không ghi vào lý do `Cần kiểm tra`.
- Không chuyển nội dung y khoa thành lời khuyên điều trị.
- Phân vân giữa hai mức thì chọn mức thấp hơn.
- Tin về dịch vụ khám thai và gói sinh thuộc `thai_san`, không thuộc scope này.
- Chấm 0 ở scope này khi tin chỉ nói về: trung tâm ở cữ (산후조리원, 月子中心), chi phí hay trợ cấp ở cữ, dịch vụ chăm sóc sau sinh, khám thai, gói sinh.
- Gói chính sách gồm nhiều mục chỉ được điểm ở scope này theo phần nói về hiếm muộn, hỗ trợ sinh sản. Không có chi tiết cho phần đó thì tối đa 1.

## Chiều thông tin

Chọn 1 chiều chính.

| Mã | Nội dung |
| --- | --- |
| `dich_vu_moi` | Gói điều trị, cơ sở, mô hình dịch vụ hỗ trợ sinh sản mới |
| `nhu_cau_khach_hang` | Hành vi, nhu cầu mới, vấn đề thường gặp của người điều trị |
| `san_pham_cong_nghe` | Kỹ thuật, thiết bị, ứng dụng hỗ trợ sinh sản |
| `thi_truong_chuyen_mon` | Xu hướng ngành, số liệu, chính sách, bảo hiểm |
