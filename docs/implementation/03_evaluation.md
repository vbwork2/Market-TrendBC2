# Dữ liệu, độ đo và nghiệm thu thực nghiệm

## Bộ dữ liệu và nhãn

Khởi đầu kiểm tra toàn bộ 103 bài local đã quan sát ngày 05/11, tách legacy khỏi corpus C0. Chấm riêng mỗi scope theo rubric 0–3 hiện hành; nhãn liên quan và nhãn độ tin cậy độc lập. Quảng cáo không tự là nhãn không liên quan. Chốt rubric với Khối Kinh doanh, chấm chung ít nhất phần 40 tin/scope theo kế hoạch cũ, phân xử bất đồng và báo Krippendorff alpha.

Mở rộng C0 trong sáu tuần. Bốn tuần đầu train/dev; hai tuần cuối test. Nhóm cùng sự kiện, đăng lại và bản dịch phải cùng nhóm split; sự kiện xuyên mốc thời gian được đánh dấu riêng để không đưa bản đã thấy vào test sự kiện mới. Không giả định hai scope chồng lấn là hai mẫu độc lập.

Giữ hai tập: tập đại diện có xác suất lấy mẫu biết được để đo chất lượng vận hành; tập ca khó được lấy bổ sung để chẩn đoán lỗi. Không tính precision/tỷ lệ hữu ích toàn hệ thống trực tiếp từ tập cố ý cân bằng hoặc chỉ lấy bài khó. Mốc 150 tin/scope của kế hoạch cũ là số lượt chấm theo scope, không mặc nhiên là 300 sự kiện độc lập.

Ghi `document_id`, `event_id`, hash nội dung, nguồn/ngôn ngữ, ngày thu/đăng, scope, nhãn liên quan, chiều, cờ, evidence, người chấm, phiên bản rubric, split và lý do chọn mẫu. Bộ nhãn lưu trong `data/evaluation/`, không commit. Có thể khởi đầu bằng file local; chưa cần dịch vụ Langfuse hoặc gửi toàn văn ra công cụ giám sát.

## Độ đo bắt buộc trong báo cáo thử nghiệm

| Ưu tiên | Công đoạn | Độ đo/định nghĩa | Quyết định hỗ trợ |
| --- | --- | --- | --- |
| P0 | Thu thập | Tin chuẩn tìm lại / tổng tin chuẩn hợp lệ; số sự kiện hữu ích mới/nguồn; chi phí/sự kiện | Nguồn, query nào tăng độ phủ |
| P0 | Trích xuất | Precision/recall/F1 trên văn bản chuẩn đã chuẩn hóa; exact match ngày; tỷ lệ rỗng/thiếu | Chọn extractor và sửa parse ngày |
| P0 | Lọc | P = TP/(TP+FP), R = TP/(TP+FN); average precision trên điểm liên tục; confusion matrix từng scope | Đo bỏ sót và nhiễu |
| P1 | Scope/chiều | F1 từng scope (multi-label); macro-F1 bốn chiều | Phát hiện nhóm bị yếu |
| P1 | Gộp | Pairwise precision/recall; B-Cubed F1; số tin trùng top 20 | Giảm gộp nhầm và bỏ sót bản trùng |
| P1 | Ranking | NDCG@10 với gain `2^relevance - 1`; P@5 với nhãn hữu ích >= 2; số nhãn 0 ở top 5 | So V0–V4 và tác động đa dạng hóa |
| P0 | Tóm tắt | Claim có bằng chứng / tổng claim; ý quan trọng được giữ / tổng ý chuẩn; lỗi tên/số/ngày | Đúng nguồn và đủ ý |
| P0 | Trích dẫn | Claim có nguồn hỗ trợ / claim cần dẫn; liên kết đúng bài/evidence đúng vị trí | Chất lượng attribution, không chỉ URL tồn tại |
| P1 | Cờ rủi ro | Precision/recall từng cờ; F1 tập ca mơ hồ | Không dùng cờ tùy tiện |
| P0 | Toàn luồng | Đầu ra đạt / đầu vào đủ điều kiện; USD/tin hữu ích; phút người rà soát; p95 latency; kỳ giao thành công | Lợi ích thực và khả năng vận hành |

Nhãn hữu ích >= 2 là quy ước đánh giá đề xuất cần chốt trước vòng đo; không đổi ngưỡng chọn tin trong code. Khi mẫu số bằng 0, báo N/A và số mẫu, không báo 100%. Kỳ dưới 5 tin phải báo số tin thực tế và quy ước P@5 (thiếu vị trí tính 0); NDCG không có gain lý tưởng báo N/A. Báo cả số kỳ bị loại khỏi trung bình.

Tỷ lệ claim được nguồn hỗ trợ không chứng minh nguồn nói đúng sự thật ngoài đời. Đo coverage/đủ ý cùng factual precision để tránh tóm tắt rỗng hoặc quá ngắn được điểm cao. Lỗi API/schema/abstain phải được báo trong tỷ lệ hoàn thành; không âm thầm loại khỏi mẫu số toàn luồng. Đo lỗi verifier cho qua claim sai bằng nhãn người.

Recall trong kho chỉ áp dụng tập đã thu. Độ phủ web cần bộ tin chuẩn độc lập hoặc pool nhiều phương pháp đã được phép; gọi rõ là recall trên pool, không phải recall toàn Internet. Metadata link bị loại trước tải cần được lưu từ A0 để có thể đánh giá bỏ sót ở bước này.

## Work saved và đánh giá thống kê

WSS@r = `(TN + FN)/N - (1-r)` tại điểm cắt đạt recall mục tiêu; báo r thực đạt khi mẫu rời rạc. Với r=0,95, báo thêm TNR@95 = TN/(TN+FP) để hỗ trợ so tập có tỷ lệ dương khác nhau. Chỉ dùng hồi cứu trên tập được gán nhãn đủ; đây không phải quy tắc tự dừng crawl/rà soát khi chưa biết nhãn còn lại.

So cặp trên cùng corpus, split, ngân sách và phiên bản model. LLM chạy ba lần, học chủ động mô phỏng 15 seed theo kế hoạch hiện hành. Báo chênh lệch, CI 95%, randomization test và hiệu chỉnh Holm khi nhiều so sánh. Nhóm tái lấy mẫu theo sự kiện; ranking theo kỳ/scope với phụ thuộc scope được ghi rõ. Không coi 48 ô tuần × chiều × scope là 48 mẫu độc lập. Nếu chỉ có hai tuần test, kết luận theo thời gian còn yếu; tiếp tục thu các kỳ mới trước kết luận vận hành rộng.

## Ngưỡng và quyết định

Riêng E5 theo [cơ sở ranking](../ranking_rationale.md): đóng băng ngày tham chiếu và
feature, kiểm tra từng hạng trước MMR, kiểm soát khác thang điểm V1/V2 và quy tắc P
của RRF, chọn mọi tham số bằng dev. Nhãn người phải che D/thứ tự của mô hình; ngoài
nhãn ưu tiên đọc, dùng so cặp để kiểm tra đánh đổi. `make ranking-evaluate` chạy
lưới R/F/S và báo các phép bỏ từng hạng R/F/S trên dev. Phần holdout chỉ so
phương án đã chọn với baseline. Dữ liệu có nhãn người cho E5 và kiểm tra lại
đầu ra sau MMR vẫn là điều kiện để đề xuất cấu hình vận hành.

Publish gate runtime yêu cầu mỗi scope có tin hợp lệ từ ít nhất 3 trong 4 luồng trong cửa sổ 42 ngày (từ 12/11/2026), 100% tin có link và tỷ lệ lỗi LLM < 10%. Tiêu chí URL cấm đã bỏ khỏi nghiệm thu MVP ngày 10/11/2026 vì blocklist bị bỏ từ 05/11. Không thêm ngưỡng học máy vào gate trong đợt tài liệu này.

Mục tiêu nghiên cứu đề xuất: recall lọc >= 95%; P@5 >= 80%; NDCG@10 >= 0,80; >= 95% claim được nguồn hỗ trợ; không có lỗi nghiêm trọng về tên/số/ngày trong mẫu nghiệm thu. Các mục tiêu cần BO chốt, kèm số mẫu và CI; đạt trên vài bài không đủ chứng nhận. Chỉ chọn cấu hình mới khi cải thiện có bằng chứng trên test và không tăng tin 0 điểm top 5, theo `research_plan.md`.

Mỗi báo cáo ghi corpus/version, nguồn, ngày, split, baseline, model/revision, prompt, config hash, chi phí, n và số dương từng nhóm, kết quả, ví dụ lỗi, giới hạn, quyết định. Bản thân 198 unit test đạt không thay thế các phép đo này.
