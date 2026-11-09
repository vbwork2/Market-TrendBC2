# Cơ sở nghiên cứu và model

Đối chiếu nguồn ngày 05/11/2026. Hướng áp dụng là giả thuyết của BC02; số đo paper không chuyển trực tiếp thành cam kết sản phẩm.

| Nguồn | Điều sử dụng | Thử nghiệm |
| --- | --- | --- |
| [SCANAR/AIDOC, 2025, cập nhật 2026, preprint](https://arxiv.org/abs/2504.01627) | Quét tin y tế, ưu tiên rà soát; WSS/recall theo ngân sách | E1/E4, hướng A |
| [LGAR, ACL Findings 2025](https://aclanthology.org/2025.findings-acl.412/) | Tiêu chí chọn/loại rõ và chấm mức liên quan | E4/E5; chỉ thử ranking mới offline |
| [SetFit, 2022](https://arxiv.org/abs/2209.11055) | Fine-tune encoder với ít nhãn | B1, E4/E9 |
| [M3-Embedding, ACL Findings 2024](https://aclanthology.org/2024.findings-acl.137/) | Biểu diễn đa ngôn ngữ, nhiều độ dài | A3, E3/E4 |
| [Cross-lingual Clustering, EMNLP Findings 2026](https://aclanthology.org/2026.findings-emnlp.104/) | Embedding và đồ thị cộng đồng; so cấp câu/cả bài | E3; benchmark khác lĩnh vực BC02 |
| [FActScore, EMNLP 2023](https://aclanthology.org/2023.emnlp-main.741/) | Chấm từng nhận định có nguồn hỗ trợ | E7; dùng bài gốc làm bằng chứng |
| [mFACT, EMNLP 2023](https://aclanthology.org/2023.emnlp-main.551/) | Đo trung thực đa ngôn ngữ | E7; hiệu chỉnh bằng người đọc nguồn |
| [Main Content Extractors, SIGIR 2025](https://dias.users.greyc.fr/publications/sigir2025.pdf) | Đánh giá extractor theo ngôn ngữ | E2; tự bổ sung VI/KO/JA |
| [UMBRELA relevance assessment](https://arxiv.org/abs/2411.08275) | Nhãn LLM cần đối chiếu nhãn người | Hiệu chỉnh judge, không dùng nhãn tự sinh làm test chuẩn |
| [BERTrend, 2024, preprint](https://arxiv.org/html/2411.05930v2) | Theo dõi chủ đề theo thời gian và giới hạn đánh giá tín hiệu yếu | E6 sau khi đủ lịch sử; không thêm kết luận chiến lược |

## Nguồn model và phương pháp huấn luyện

- [BGE-M3 model card](https://huggingface.co/BAAI/bge-m3): model tự host đã chọn trong kiến trúc. Adapter hiện tại chỉ dùng vector dense; khả năng sparse/multi-vector của model chưa đồng nghĩa repo đã triển khai.
- [MiniLM đa ngôn ngữ](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2): ứng viên encoder riêng của SetFit; cần kiểm tra tokenization, cắt đoạn và chất lượng năm ngôn ngữ.
- [Qwen3-4B model card](https://huggingface.co/Qwen/Qwen3-4B): ứng viên nghiên cứu model sinh local, chưa được benchmark hoặc đưa vào adapter. Giấy phép model không thay thế quyền sử dụng dữ liệu train.
- [GPT-5.4 mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini): hỗ trợ Responses và structured outputs, không hỗ trợ fine-tuning. Giá chuẩn tham khảo input/output 0,75/4,50 USD mỗi triệu token; kiểm tra lại tại thời điểm chạy.
- [OpenAI SFT](https://developers.openai.com/api/docs/guides/supervised-fine-tuning) và [OpenAI DPO](https://developers.openai.com/api/docs/guides/direct-preference-optimization): tài liệu ngày kiểm tra nêu fine-tuning không nhận người dùng mới; khách đủ điều kiện chỉ tạo job đến 06/01/2027 trừ khi base model dừng sớm hơn. Không dùng dịch vụ này làm phụ thuộc triển khai B.
- [DPO paper](https://arxiv.org/abs/2305.18290): học từ preference pairs; dùng khi cần tối ưu lựa chọn đầu ra, không thay bước kiểm chứng nguồn.
- [Langfuse dataset design](https://langfuse.com/academy/datasets): tham khảo cách quản lý tập ví dụ và phiên bản; chưa chọn Langfuse làm dịch vụ vận hành của BC02.

## Câu hỏi nghiên cứu có thể kiểm chứng

1. E1/E4: tìm theo từ khóa và ngữ nghĩa có tăng số sự kiện hữu ích mới, giảm bỏ sót so với luật cùng đoạn ở cùng ngân sách không?
2. E2/E3: trích xuất tốt hơn và biểu diễn đoạn sự kiện có giảm gộp nhầm giữa các ngôn ngữ không?
3. E7: bằng chứng theo từng claim có giảm lỗi số/ngày/thực thể mà vẫn giữ đủ ý không?
4. E4/E9: classifier local có giữ recall từng scope trong khi giảm số gọi API không?
5. E7/B3: SFT có tốt hơn few-shot trên test sự kiện mới không, kể cả sau lượng tử hóa?
6. E7/B4: DPO có cải thiện mức hữu ích theo đánh giá mù của người mà không giảm độ trung thực không?

Ưu tiên câu 1–4. Câu 5–6 cần lỗi lặp lại, dữ liệu được phép huấn luyện, GPU phù hợp và ngân sách. BERTrend là nghiên cứu về sau; lịch sử 8–12 tuần là mốc lập kế hoạch, không tự chứng minh có xu hướng.
