# Hướng B: học từ nhãn người và tối ưu local

## Phạm vi và model

Ưu tiên học bộ lọc liên quan trước. Bộ lọc bổ sung không thay BGE-M3 1024 chiều đang dùng để gộp tin. Không có nhánh xử lý viết riêng theo domain_id; mỗi scope được cấu hình và chấm độc lập.

| Thành phần | Lựa chọn nghiên cứu | Nơi chạy | Khi áp dụng |
| --- | --- | --- | --- |
| Baseline học có giám sát | BGE-M3 đóng băng + logistic regression | CPU local; cache vector theo model revision và hash văn bản | B0, trước fine-tuning encoder |
| Bộ lọc ít nhãn | SetFit với `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` | CPU cho inference; thử train batch nhỏ trên GPU, fallback CPU | B1, khi có đủ nhãn dương/âm từng scope |
| Model sinh tham khảo | `Qwen/Qwen3-4B`, chế độ không thinking, lượng tử hóa 4-bit cho inference | CPU hoặc offload một phần GPU qua runtime tương thích đã kiểm tra | B3 tùy chọn, chưa phải provider đã duyệt |
| Model sinh hiện hành | OpenAI `gpt-5.4-mini` | API | Tiếp tục phục vụ A và làm baseline; nhãn sinh tự động phải được người rà soát |

MiniLM có vector 384 chiều và giới hạn đầu vào ngắn; cần chia đoạn có chủ đích, lưu quy tắc tổng hợp điểm và đo riêng bài dài. Không ghi vector này vào cột BGE 1024 chiều. SetFit là phương pháp fine-tune encoder/phân loại, không phải model sinh tóm tắt.

## Các bước và điều kiện chuyển tiếp

| Bước | Thực hiện | Điều kiện hoàn thành |
| --- | --- | --- |
| B0. Baseline | Dùng nhãn train tạo classifier trên BGE đóng băng; giữ baseline từ khóa và API | Có kết quả test độc lập, confusion matrix theo scope/ngôn ngữ |
| B1. SetFit | So encoder đóng băng với SetFit; chọn siêu tham số trên dev; thử nhiều seed | Đo recall, precision, AP, chi phí và latency; không chọn chỉ vì train loss thấp |
| B2. Học chủ động | Mỗi vòng gán nhãn thêm ca mô hình bất đồng/không chắc, đồng thời lấy mẫu ngẫu nhiên | Phần nhãn chủ động chỉ vào train/dev; tập test giữ kín và giữ phân phối đại diện |
| B3. SFT sinh văn bản | Chỉ mở khi lỗi trích xuất/định dạng lặp lại sau tối ưu prompt và có dữ liệu sửa bởi người | So Qwen gốc, few-shot và SFT cùng tập; đo đúng nguồn, đủ ý, schema và hiệu năng |
| B4. DPO | Chỉ mở sau SFT tốt nếu còn lỗi ưu tiên nội dung/cách viết; tạo cặp chosen/rejected | Thắng đánh giá mù của người mà không tăng claim sai hoặc mất ý; so với SFT ở cùng ngân sách |

Mốc lập ngân sách ban đầu, không phải ngưỡng bảo đảm chất lượng: classifier thử 50/100/150 nhãn mỗi scope; SFT sinh thử khi có khoảng 500–1.000 ví dụ đã sửa; DPO thử với khoảng 300–500 cặp đã phân xử. Các mốc phải gồm đủ ví dụ dương, ca khó và ngôn ngữ mục tiêu; không tính bản dịch/đăng lại cùng sự kiện như mẫu độc lập. Nếu không đủ thì giữ A và tiếp tục thu nhãn.

## SFT, LoRA/QLoRA và DPO

SFT học từ đầu vào và đầu ra chuẩn: bài nguồn + rubric → JSON trích xuất/tóm tắt đã được người kiểm tra. LoRA/QLoRA là cách cập nhật ít tham số/giảm bộ nhớ khi fine-tune; không thay thế SFT như một mục tiêu học.

DPO (Direct Preference Optimization) học từ cùng đầu vào kèm hai đầu ra được người xếp ưu tiên. Trong tài liệu này DPO huấn luyện khác với DPO pháp chế của dự án. Không lấy lượt thích trên dashboard làm cặp preference trực tiếp: người dùng có thể thích sự kiện chứ không đánh giá cách tóm tắt. Cặp DPO cần cùng nguồn, có lý do chọn, kiểm tra bằng chứng và lưu thứ tự chấm ngẫu nhiên.

Dữ liệu SFT/DPO phải có quyền dùng cho huấn luyện; quyền đọc/crawl công khai không tự suy ra quyền huấn luyện. Lưu source hash, rubric/prompt version, annotator, thời điểm phân xử và split; không commit bài thật hoặc bộ nhãn. Không đưa dữ liệu test vào prompt ví dụ, teacher generation hoặc train.

## Phù hợp máy Windows 16 GB RAM, RTX 3050 4 GB

Chạy classifier nhỏ là phương án ưu tiên. Với Qwen 4B, trọng số 4-bit chỉ là một phần bộ nhớ; KV cache, runtime và context làm tăng nhu cầu. Thử context ngắn, batch 1, ghi peak RAM/VRAM và tốc độ thực tế trước khi chọn cấu hình. Không cam kết model 4B chạy toàn bộ trên VRAM 4 GB.

Không lập kế hoạch SFT/DPO model sinh trên GPU 4 GB như đường triển khai chính. Nếu B3/B4 có bằng chứng đáng làm, đề xuất GPU nội bộ đủ bộ nhớ hoặc dịch vụ huấn luyện đã duyệt, kèm thử bộ nhớ và dự toán. Không tự thuê máy hoặc gửi dữ liệu lên dịch vụ. CPU inference chậm vẫn có thể phù hợp batch tuần nhưng phải đo.

OpenAI Docs ngày 05/11/2026 ghi `gpt-5.4-mini` không hỗ trợ fine-tuning; nền tảng fine-tuning không nhận người dùng mới và đang thu hẹp. Vì vậy không thiết kế B phụ thuộc SFT/DPO qua OpenAI. Xem nguồn chính thức trong [tài liệu model](04_references.md).

## Quyết định đưa vào vận hành

Chạy chế độ quan sát trên đầu vào thật đã được phép, không thay kết quả publish. Chỉ đề xuất dùng model mới khi vượt baseline theo giao thức đánh giá, không giảm chất lượng một scope/ngôn ngữ được hỗ trợ và có rollback. Lưu artifact model, revision, cấu hình, bộ nhãn và báo cáo. Nếu kết quả chưa rõ, tiếp tục baseline A; không hạ gate để chứng minh model mới có ích.
