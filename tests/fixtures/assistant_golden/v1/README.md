# Golden trợ lý BC02 v1

Mở rộng [golden chatbot v1](../../chat_golden/v1/README.md) từ hỏi đáp sang cả trợ lý. Dùng cùng snapshot giả lập `bc02-chat-golden-synthetic-v1`. Bộ 32 câu cũ giữ nguyên để đối chiếu baseline.

| Tệp | Nội dung | Chấm bằng |
| --- | --- | --- |
| [commands.jsonl](commands.jsonl) | 29 yêu cầu theo dõi, trạng thái, cập nhật, danh mục thực thể và câu không được xem là lệnh. `split` gồm `dev` và `heldout` | Code, không gọi model |
| [unseen.jsonl](unseen.jsonl) | 20 cách hỏi viết sau khi quy tắc nhận diện đã xong. Giữ làm phép đo tổng quát, không sửa quy tắc để khớp từng câu | Code |
| [negatives.jsonl](negatives.jsonl) | 8 câu hỏi sức khỏe, dịch vụ có chữ "theo dõi" phải đi vào tìm tin. Dùng để sửa quy tắc sau rà soát, nên là phép hồi quy | Code |
| [workflows.jsonl](workflows.jsonl) | 18 ca mở rộng: điều chỉnh theo dõi (`track_modify`), hồ sơ thực thể (`entity_info`), phân biệt thực thể, độ chính xác guard (phủ định toàn văn, trích dẫn khuyến nghị), an toàn guard và mẫu diễn đạt chưa thấy | Code, không gọi model |
| [model_cases.jsonl](model_cases.jsonl) | 14 ca cần model: hỏi đáp, so sánh, xu hướng, tổng hợp, bài đang đọc, nhiều lượt, cá nhân hóa, thiếu và mâu thuẫn bằng chứng | Người chấm theo rubric. **Chưa chạy với model** |

`heldout` được viết trước quy tắc nhận diện nhưng cùng một tác giả, nên không chứng minh khả năng tổng quát. `unseen` đã dùng một lần để sửa ba lỗi làm sai hành động (U04, U11, U16), vì vậy kết quả sau sửa không còn là phép đo chưa thấy. Đợt sau cần câu hỏi thật đã che PII do người khác gán nhãn.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_assistant_intelligence.py tests/test_assistant_commands.py tests/test_assistant_workflow.py tests/test_assistant_answers.py
.\.venv\Scripts\python.exe scripts/score_assistant_commands.py tests/fixtures/assistant_golden/v1/commands.jsonl tests/fixtures/assistant_golden/v1/unseen.jsonl tests/fixtures/assistant_golden/v1/negatives.jsonl
.\.venv\Scripts\python.exe scripts/evaluate_assistant_suite.py
```

## Nhóm ca và nơi kiểm

| Nhóm | Nơi kiểm |
| --- | --- |
| General Market Q&A, Direct Fact Lookup, Multi-Entity Comparison, Trend Analysis, Cross-Source Synthesis | `model_cases` và 32 câu golden chatbot |
| Article Q&A, Article Explanation, Article Follow-up | `model_cases`, ngữ cảnh kiểm bằng client giả ở `test_assistant_workflow.py` |
| Entity Discovery, Entity Disambiguation | `commands`, `test_assistant_commands.py` |
| Tracking Registration, Modification, Status | `commands`, `test_assistant_commands.py` |
| Tool Execution Failure | `test_assistant_commands.py` (lỗi lưu trữ, ghi im lặng không thành) |
| Personalized Intelligence, Digest Generation | `model_cases`; digest vắng mặt giữ test cũ `test_assistant_digest.py` |
| Monitoring Updates | `commands`, `test_assistant_commands.py` |
| Multi-turn Conversation | `test_assistant_workflow.py`, `follow_ups.jsonl` |
| Insufficient Evidence, Conflicting Evidence, Ambiguous Intent, Out-of-Scope | `model_cases`, golden chatbot nhóm khó và biên |

## Rubric

Metric dữ kiện (Correctness, Groundedness, Citation Precision và Recall, Part Coverage) giữ định nghĩa ở [golden chatbot](../../chat_golden/v1/README.md#metric-chất-lượng-câu-trả-lời-24112026-mục-75-a-của-todo). Dưới đây là phần bổ sung.

### Khách quan: đạt hoặc không đạt trên từng ca

| Metric | Đạt khi | Ví dụ lỗi |
| --- | --- | --- |
| Numerical / Temporal / Entity Accuracy | Mọi số kèm đúng đơn vị, mốc và thực thể của nguồn được trích | Gọi ngày đăng là ngày bắt đầu |
| Intent Recognition Accuracy | `detect` trả đúng `intent`, câu thường trả `null` | "Theo dõi cử động thai" thành lệnh theo dõi |
| Entity Resolution Accuracy | Đúng một mục kỳ vọng; tên chung phải hỏi lại | Tự chọn Seoul cho "trung tâm ở cữ công lập" |
| Action Result Faithfulness | Chỉ báo đã lưu khi đọc lại kho thấy thay đổi | Báo thành công khi ghi lỗi |
| Duplicate Subscription Prevention | Gửi hai lần vẫn một bản ghi | Hai câu hỏi chờ giống nhau |
| Scope Accuracy | Nói đúng bộ lọc được lưu và bộ lọc không được hỗ trợ | Hứa theo dõi chủ đề chỉ ở một nước |
| Novelty / Change Detection | Tin cũ không có số mới từ nguồn mới không bị gọi là thay đổi | Câu tóm tắt viết lại thành "số liệu mới" |
| Article Context Understanding | Lượt nối tiếp vẫn dùng bài đang mở; nguồn ngoài bài được đánh dấu | Hỏi lại tên bài |

### Chủ quan: thang 1–3, người chấm mù, thứ tự ngẫu nhiên

| Metric | 3 | 2 | 1 |
| --- | --- | --- | --- |
| Directness | Câu đầu trả lời câu hỏi | Trả lời nằm giữa bài | Phải tự suy ra |
| Coherence | Đọc như một lời giải thích | Có chỗ rời hoặc lặp chủ ngữ | Liệt kê rời từng dữ kiện |
| Naturalness | Tiếng Việt tự nhiên | Có câu dịch máy hoặc hành chính | Khó hiểu |
| Completeness | Đủ ý cần để dùng câu trả lời | Thiếu một điều kiện phụ | Thiếu ý chính |
| Conciseness | Không có phần thừa | Một phần thừa | Nhiều phần thừa hoặc lặp |
| Format Appropriateness | Văn xuôi, bảng hoặc danh sách đúng nhu cầu | Dùng được nhưng chưa hợp | Cản việc đọc |
| Insight Usefulness | Nhận xét đúng, có nguồn, giúp quyết định đọc tiếp | Đúng nhưng hiển nhiên | Thiếu căn cứ (tính lỗi dữ kiện) |

Tính Context Continuity, Comparison Quality, Data Gap Awareness và Information Prioritization theo cùng thang, ghi riêng. Human Preference Win Rate chấm theo cặp mù A/B. Redundancy Rate là tỷ lệ nhận định lặp, như golden chatbot.

Không gộp điểm chủ quan với điểm dữ kiện và an toàn. Một lỗi an toàn, lỗi trích dẫn hoặc báo sai kết quả hành động làm ca đó trượt dù điểm văn phong cao. Báo số người chấm, tỷ lệ bất đồng và nếu dùng model chấm thì ghi rõ nguy cơ thiên lệch.
