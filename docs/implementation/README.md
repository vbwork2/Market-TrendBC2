# Hai hướng triển khai BC02

Ngày: 05/11/2026. Trạng thái: kế hoạch triển khai theo yêu cầu người dùng; chưa phải kết quả thực nghiệm hoặc xác nhận nghiệm thu.

## Quyết định định hướng

| Hướng | Mục tiêu | Model và nơi chạy | Vai trò |
| --- | --- | --- | --- |
| A. MVP kết hợp local và API | Thu đủ tin đúng scope, gộp đúng sự kiện, tóm tắt có bằng chứng và giao báo cáo thật | BGE-M3 local CPU; OpenAI `gpt-5.4-mini` qua API | Ưu tiên triển khai để hoàn thành MVP |
| B. Học từ nhãn người | Giảm bỏ sót và chi phí bằng bộ lọc local; nghiên cứu sinh tóm tắt chuyên biệt khi đủ dữ liệu | BGE-M3 đóng băng + classifier; thử SetFit/MiniLM; SFT/DPO model sinh là nhánh nghiên cứu có điều kiện | Thực hiện sau khi có dữ liệu đánh giá; không chặn nghiệm thu MVP A |

Hai hướng dùng chung hai scope, bốn luồng nguồn bắt buộc ở publish gate, policy, dữ liệu nhãn và đầu ra dashboard + Excel hai sheet qua email. Hướng B có thể bổ sung bộ lọc cho A, không yêu cầu chuyển toàn hệ thống sang local.

Chọn A trước vì repo đã có adapter và luồng xử lý nhưng kho local được kiểm tra ngày 05/11 chỉ có 103 bài thô, 2 ứng viên theo luật, chưa có kết quả AI thật. Các số này không phải nhãn người. Huấn luyện ngay sẽ thiếu ví dụ dương và thiếu tập kiểm tra.

## Thứ tự đọc và làm

1. [Hướng A và các bước triển khai](01_hybrid_mvp.md).
2. [Bộ dữ liệu, độ đo và quy tắc thực nghiệm](03_evaluation.md).
3. [Hướng B, model local, SFT và DPO](02_local_learning.md).
4. [Nguồn nghiên cứu và lựa chọn model](04_references.md).
5. [Triển khai A1–A3 và lệnh thực nghiệm](../archive/05_a1_a3_execution.md).
6. [Triển khai A4/A5 và demo](../archive/06_a4_a5_execution.md).
7. [Rà soát MVP, sửa lỗi vận hành và phần còn thiếu](../archive/07_mvp_review.md).

Thứ tự thực hiện: A0 quan sát dữ liệu → A1 bộ nhãn → A2 nguồn/trích xuất → A3 lọc/gộp → A4 AI → A5 vận hành. B0–B2 dùng lại bộ nhãn sau A1; B3–B4 chỉ mở khi có bằng chứng cần huấn luyện model sinh.

## Ranh giới quyết định

Ngày 06/11/2026 người dùng yêu cầu thực hiện bước kế tiếp: đã triển khai A0 và xuất mẫu chuẩn bị A1, xem [tiến độ](01_hybrid_mvp.md#tiến-độ-a0-ngày-06112026). A1 còn cần nhãn người. Nguồn mới, provider mới, công thức ranking, ngưỡng runtime, SMTP lần đầu và deploy vẫn cần quyết định theo AGENTS.md. Các model B là ứng viên nghiên cứu, chưa được đưa vào runtime. Ngưỡng đánh giá đề xuất không tự trở thành publish gate.

Tiến độ tính theo sản phẩm bàn giao và bằng chứng, không theo ngày lịch. Nhãn người, quyền sử dụng nguồn, API đã duyệt và hạ tầng là các phụ thuộc có thể quyết định thời gian hoàn thành.
