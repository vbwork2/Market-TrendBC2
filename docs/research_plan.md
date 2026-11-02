# Nghiên cứu và thực nghiệm

BC02 có thể chạy thành một nghiên cứu nhỏ: thu dữ liệu một lần, rồi chạy lại nhiều kịch bản trên cùng bộ dữ liệu để so sánh công bằng. Bài gần nhất với BC02 là SCANAR và AIDOC, một hệ thống quét tin y tế hằng tuần đã vận hành thật. Chưa có paper nào đo đúng bài toán ở cữ đa ngôn ngữ, nên các số dưới đây chỉ là mốc tham khảo.

## Paper theo từng bài toán

| Bài toán BC02 | Paper | Phát hiện dùng được | Áp dụng cho BC02 |
| --- | --- | --- | --- |
| Toàn hệ thống quét tin | [Schmidt et al. – SCANAR và AIDOC](https://arxiv.org/pdf/2504.01627) (preprint) | Giảm lý thuyết khoảng 65% công đọc ở recall 95%; có bộ tin mà LLM giúp tăng mạnh hiệu quả | Mượn cách đo WSS@95 và Recall@50%/75%; xem Google News RSS là nguồn cần kiểm tra điều khoản |
| Gộp tin đa ngôn ngữ | [Nikolaidis et al., 2026](https://aclanthology.org/2026.findings-emnlp.104/) | Dùng embedding cấp câu và community detection, thử 9 mô hình, chạy được trên máy phổ thông | So với ngưỡng cosine 0,88 đang đề xuất |
| Xếp hạng khi không có truy vấn | [Vasilyev & Bohannon](https://arxiv.org/pdf/2402.10302) | Khoảng cách giữa các cụm tin tương quan với điểm quan trọng do LLM chấm, Kendall τ trung bình 0,35 | Thêm một tín hiệu xếp hạng không tốn LLM; chưa được kiểm chứng bằng nhãn người |
| Phát hiện xu hướng | [Boutaleb et al. – BERTrend](https://arxiv.org/html/2411.05930v2) | Chia chủ đề thành nhiễu, tín hiệu yếu, tín hiệu mạnh; ngưỡng gộp 0,7 cân bằng nhất trên dữ liệu của bài | Làm nền cho trang Xu hướng; bài ghi rõ chưa có chỉ số chuẩn cho tín hiệu yếu |
| Gán nhãn bằng LLM | [Upadhyay et al.](https://export.arxiv.org/pdf/2411.08275) | Nhãn LLM cho xếp hạng hệ thống tương quan cao với nhãn người, nhưng người chấm chặt hơn | Dùng LLM mở rộng bộ nhãn sau khi đã hiệu chỉnh bằng nhãn người |
| Kiểm định số liệu | [Smucker et al.](https://ciir-publications.cs.umass.edu/pub/web/getpdf.php?id=885) | Khi ít đơn vị thử, các kiểm định kém đồng thuận hơn; bootstrap có xu hướng cho p nhỏ hơn | Dùng randomization test làm chính |
| Trung thực của tóm tắt | [Qiu et al. – mFACT](https://arxiv.org/pdf/2305.13632) | Mô hình đa ngôn ngữ dễ sinh thông tin sai hơn ở ngôn ngữ ngoài tiếng Anh; có thử tiếng Việt | Chấm riêng tóm tắt tiếng Việt, không dùng điểm tiếng Anh thay thế |
| Cách tóm tắt xuyên ngôn ngữ | [Ryu et al.](https://arxiv.org/pdf/2606.01252) (preprint) | Tóm tắt trực tiếp mạnh hơn khi mô hình lớn; mô hình nhỏ lợi hơn với pipeline | Thử cả tóm tắt trực tiếp, dịch trước và tóm tắt trước |
| Quảng cáo trá hình | [Gui et al., 2025](https://aclanthology.org/2025.nllp-1.12.pdf) | F1 đạt tới 0,93 nhưng giảm hơn 10 điểm ở ca mơ hồ; thêm văn bản quy định không luôn tăng độ chính xác | Đo riêng ca mơ hồ; chỉ gắn cờ, không tự kết luận |
| Nhiều scope | [Tunstall et al. – SetFit](https://arxiv.org/abs/2209.11055v1) | Phân loại với ít nhãn, đổi mô hình nền để dùng đa ngôn ngữ | So với LLM khi một scope mới chỉ có ít nhãn |
| Trích xuất nội dung | [Bournonville et al., SIGIR 2025](https://dias.users.greyc.fr/publications/sigir2025.pdf) | Hiệu quả extractor đổi mạnh theo ngôn ngữ, tiếng Trung khó nhất | Chấm riêng theo ngôn ngữ, gồm tiếng Việt, Hàn, Nhật |

## Định nghĩa phiên bản ranking

Các phiên bản này chạy trên cùng một danh sách tin đã lọc, để mọi khác biệt đến từ cách xếp hạng.

| Phiên bản | Cách xếp | Vai trò |
| --- | --- | --- |
| V0 | Mới nhất lên trước | Mốc so sánh tối thiểu |
| V1 | `F + S - P` theo công thức BC02 Mục 3.5 | Bám yêu cầu gốc |
| V2 | `0.4R + 0.3F + 0.3S - P`, có phân tầng nguồn | Phiên bản đề xuất cho MVP |
| V3 | Reciprocal Rank Fusion của các tín hiệu R, F, S | So với công thức có trọng số |
| V4 | V2 hoặc V3, lấy bản tốt hơn, rồi thêm MMR λ = 0.7 và tối đa 2 tin mỗi chiều thông tin | Kiểm tra lợi ích của đa dạng hóa |

BC02 chưa chốt trọng số của V1, nên V1 dùng trọng số bằng nhau ở bản đầu. Trọng số này được ghi vào cấu hình của lần chạy.

## Ma trận thử nghiệm

Tui đề xuất thu một bộ dữ liệu rộng trong 6 tuần, gọi là C0, rồi cố định bộ này. Mỗi thử nghiệm chỉ đổi một biến so với cấu hình gốc của MVP. Cách này tránh nổ số tổ hợp và cho biết chính xác biến nào tạo ra chênh lệch.

### Các biến cần thử

| Biến | Mức thử | Câu hỏi nghiên cứu |
| --- | --- | --- |
| Nguồn | Từng luồng riêng; bỏ từng luồng; toàn bộ | Luồng nào thật sự tạo thêm tin giá trị? |
| Ngôn ngữ | VI; VI + EN; thêm ZH; thêm KO; thêm JA | Thêm ngôn ngữ có đáng chi phí và độ nhiễu không? |
| Từ khóa | Hẹp; mở rộng; rộng | Độ phủ tăng bao nhiêu khi nhiễu tăng? |
| Thời gian | 1, 2, 4, 6 tuần | Cần lịch sử bao lâu để ranking và xu hướng ổn định? |
| Văn bản vào mô hình | Tiêu đề; 1.000 ký tự; 2.000 ký tự; toàn văn | Có thể cắt văn bản để giảm chi phí không? |
| Scope sản phẩm | Từng scope riêng; cả 2 scope cùng chạy | Cấu hình chung có giữ được chất lượng ở cả 2 scope không? |

### Danh sách thử nghiệm

| Mã | Câu hỏi | Kịch bản so sánh | Chỉ số chính |
| --- | --- | --- | --- |
| E1 | Scope nguồn nào hiệu quả nhất? | Các mức nguồn, ngôn ngữ, từ khóa ở bảng trên | Số tin 3 điểm tăng thêm, tỷ lệ nhiễu, chi phí mỗi tin hữu ích |
| E2 | Extractor nào hợp từng ngôn ngữ? | Trafilatura, Readability, kết hợp hai công cụ × 5 ngôn ngữ | F1 so với văn bản chuẩn, tỷ lệ trích xuất rỗng |
| E3 | Gộp tin thế nào cho đúng? | Cosine 0,80–0,92; community detection; embedding cả bài và cấp câu | B-Cubed F1, tỷ lệ gộp nhầm, tỷ lệ bỏ sót |
| E4 | Lọc tin liên quan bằng gì? | Từ khóa; embedding; SetFit; LLM; LLM + embedding | WSS@95, Recall@50%, Recall@75%, chi phí |
| E5 | Ranking nào tốt nhất? | V0–V4 ở bảng trên; thêm tín hiệu cụm D90–D50 | NDCG@10, Precision@5, tin 0 điểm ở top 5 |
| E6 | Trang Xu hướng có đáng tin không? | Ngưỡng gộp 0,6–0,8; cửa sổ 4, 8, 12 tuần; có và không có chủ đề định sẵn | Tỷ lệ tín hiệu được chuyên gia xác nhận, số tuần phát hiện sớm |
| E7 | Cách tóm tắt nào trung thực nhất? | Tóm tắt trực tiếp; dịch rồi tóm tắt; tóm tắt rồi dịch × ngôn ngữ nguồn | Tỷ lệ nhận định có trong bài gốc, lỗi thực thể, điểm hữu ích |
| E8 | Gắn cờ seeding bằng gì? | Luật; LLM không rubric; LLM có rubric | Precision và recall của cờ, F1 trên ca mơ hồ |
| E9 | Một cấu hình có chạy tốt cho cả 2 scope không? | Cấu hình chung; chỉnh riêng bằng 50 nhãn; chỉnh riêng bằng 100 nhãn | NDCG@10 từng scope, độ chính xác gán scope, thời gian cấu hình |

Thử nghiệm nhiều kịch bản không có nghĩa là thử mọi tổ hợp. Sau khi có cấu hình tốt nhất cho từng biến, chỉ cần chạy lại 3–5 tổ hợp đầy đủ để kiểm tra tác động qua lại.

## Dữ liệu và cách phân tích

Bộ nhãn người là chuẩn cuối để chốt kết quả; nhãn LLM chỉ dùng để mở rộng và phải được hiệu chỉnh trước. Bộ nhãn ranking nên có 300 tin, chia đều 150 tin cho mỗi scope, để so sánh được giữa hai scope. Các cỡ mẫu dưới đây là đề xuất ban đầu.

| Bộ dữ liệu | Cỡ mẫu đề xuất | Cách tạo | Dùng cho |
| --- | --- | --- | --- |
| C0 | Toàn bộ bài thu trong 6 tuần | Cố định, gắn mã phiên bản | Tất cả |
| Nhãn ranking | 150 tin × 2 scope | Lấy mẫu phân tầng theo tuần, ngôn ngữ, nguồn; 2 người chấm, 40 tin mỗi scope chấm chung | E1, E4, E5, E9 |
| Nhãn gán scope | 100 tin | Người gán một hoặc nhiều scope cho mỗi tin | E9 |
| Văn bản chuẩn | 30 trang × 5 ngôn ngữ | Người kiểm tra nội dung chính | E2 |
| Cụm tin chuẩn | 20 cụm, khoảng 300 cặp bài | Người xác nhận cùng hoặc khác sự kiện | E3 |
| Nhãn tóm tắt | 50 tin × 3 ngôn ngữ nguồn | Người đối chiếu tóm tắt với bài gốc | E7 |
| Nhãn seeding | 200 tin | Chọn thêm tin nghi ngờ; ghi nhận ca mơ hồ | E8 |
| Đánh giá xu hướng | Top tín hiệu của từng kỳ | Chuyên gia kinh doanh đánh giá | E6 |

### Quy tắc phân tích

1. **Đơn vị so sánh:** dùng tuần × chiều thông tin × scope. Nếu cả 2 scope cùng dùng 4 chiều thông tin, sẽ có 48 đơn vị. Các đơn vị cùng tuần hoặc có scope chồng lấn không hoàn toàn độc lập, nên kết luận cần thận trọng.
2. **Kiểm định:** so sánh ghép cặp bằng randomization test; báo cáo chênh lệch trung bình, khoảng tin cậy 95% và p.
3. **So sánh nhiều phương án:** hiệu chỉnh Holm để giảm rủi ro kết luận sai do thử nhiều lần.
4. **Tách dữ liệu theo thời gian:** 4 tuần đầu để chỉnh tham số, 2 tuần cuối để kiểm tra.
5. **Lặp lại:** mỗi cấu hình có LLM chạy 3 lần; mô phỏng lọc chạy 15 lần với thứ tự ngẫu nhiên khác nhau.
6. **Tránh tự chấm:** LLM dùng để xếp hạng không được là LLM chấm kết quả. Phương án có LLM phải được chốt bằng nhãn người.
7. **Hiệu chỉnh nhãn LLM:** đối chiếu với 300 nhãn người trước khi dùng, vì nghiên cứu cho thấy người chấm chặt hơn LLM.
8. **Đo đồng thuận:** báo cáo Krippendorff's Alpha trên phần chấm chung, trước khi kết luận về mô hình.
9. **Lưu truy vết:** mỗi lần chạy ghi phiên bản C0, cấu hình, prompt, model, chi phí và thời gian.

### Quy tắc chọn phương án

Chọn phương án mới khi đạt đủ 3 điều kiện: tốt hơn cấu hình gốc trên 2 tuần kiểm tra, khoảng tin cậy không chứa 0, và không làm tăng tin 0 điểm ở top 5. Nếu chất lượng tương đương, ưu tiên phương án rẻ và dễ giải thích hơn.

## Thứ tự chạy

Thử nghiệm nên chạy theo đúng thứ tự của pipeline, vì lỗi ở bước trước làm sai kết quả bước sau. E2–E5 khớp lộ trình 4 tuần của MVP; E1, E9 và E6 cần thêm dữ liệu nên chạy sau.

1. **E2 – Trích xuất:** chạy cùng tuần 1–2, vì văn bản sai sẽ ảnh hưởng mọi bước.
2. **E3 – Gộp tin:** chạy tuần 2, chốt cách tính số nguồn độc lập.
3. **E4 – Lọc tin:** chạy tuần 3, chốt danh sách tin đưa vào ranking.
4. **E5 – Ranking:** chạy tuần 3–4 trên 300 nhãn người.
5. **E7 và E8 – Tóm tắt, seeding:** chạy tuần 4 nếu đủ nhãn, nếu không thì sau MVP.
6. **E1 – Scope nguồn:** chạy sau MVP khi đã có đủ 6 tuần dữ liệu.
7. **E9 – Nhiều scope:** chạy khi đủ nhãn của 2 scope; lặp lại mỗi khi thêm scope mới.
8. **E6 – Xu hướng:** chạy sau ít nhất 8–12 tuần dữ liệu.

**Kết quả cần có để viết báo cáo:** heatmap phương pháp × ngôn ngữ, biểu đồ chất lượng – chi phí, và bảng đóng góp của từng nguồn.

**Giới hạn:** các mẫu 6 tuần còn nhỏ, E6 chưa có chỉ số chuẩn, và các cỡ mẫu là đề xuất của tui chứ chưa tính công suất thống kê. Chatbot chưa nằm trong đợt này vì MVP hiện chỉ có dashboard.

## Nguồn tham khảo

Tui đã mở các trang dưới đây vào ngày 02/11/2026. SCANAR và nghiên cứu tóm tắt đa ngôn ngữ của Ryu et al. là preprint.

- [Schmidt et al. – Horizon Scans can be accelerated](https://arxiv.org/pdf/2504.01627)
- [Nikolaidis et al. – Cross-lingual Clustering of News Stories](https://aclanthology.org/2026.findings-emnlp.104/)
- [Vasilyev & Bohannon – How to Discern Important Urgent News?](https://arxiv.org/pdf/2402.10302)
- [Boutaleb et al. – BERTrend](https://arxiv.org/html/2411.05930v2)
- [Upadhyay et al. – A Large-Scale Study of Relevance Assessments with LLMs](https://export.arxiv.org/pdf/2411.08275)
- [Smucker et al. – Agreement Among Statistical Significance Tests](https://ciir-publications.cs.umass.edu/pub/web/getpdf.php?id=885)
- [Qiu et al. – Detecting and Mitigating Hallucinations in Multilingual Summarisation](https://arxiv.org/pdf/2305.13632)
- [Ryu et al. – Understanding LLM Behavior in Multi-Target Cross-Lingual Summarization](https://arxiv.org/pdf/2606.01252)
- [Gui et al. – Evaluating LLM-Generated Legal Explanations](https://aclanthology.org/2025.nllp-1.12.pdf)
- [Tunstall et al. – Efficient Few-Shot Learning Without Prompts](https://arxiv.org/abs/2209.11055v1)
- [Bournonville et al. – Multilingual Evaluation of Main Content Extractors](https://dias.users.greyc.fr/publications/sigir2025.pdf)
