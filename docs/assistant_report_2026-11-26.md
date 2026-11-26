# Trợ lý BC02: rà soát, triển khai và đánh giá (26/11/2026)

Phạm vi theo yêu cầu "Unified Personal Market Intelligence Assistant" của người dùng dự án. Làm trên nhánh `feat/product`, trên phần chatbot chưa commit của ngày 25/11. Chưa deploy, chưa commit.

Trong lúc làm, một việc khác trên cùng workspace thiết kế lại điều hướng và trang Hỏi đáp (mục "Trợ lý", "Tôi", nguồn gập trong "Nguồn đối chiếu"). Báo cáo này không mô tả hay đánh giá phần đó. Câu trả lời của lệnh đã được cập nhật theo tên mục mới.

## 1. Tóm tắt

- **Đã làm:** gộp câu cùng tin thành đoạn, ngày hiển thị dd/mm/yyyy, nguồn tra cứu không còn hiện JSON, yêu cầu theo dõi và danh mục thực thể trả lời bằng code với nút xác nhận, thông báo theo dõi câu hỏi rõ phạm vi.
- **Có code, đang tắt:** quy ước hành vi cho model (`behavior_enabled`), giữ bài đang đọc làm ngữ cảnh chính kèm tin liên quan (`article_focus`).
- **Chưa đo:** mọi tác động lên câu chữ do model viết. Đợt này không gọi model, chi phí 0 USD. Chưa có đánh giá của người.
- **Chưa làm:** lập kế hoạch trả lời thích ứng mới, tổng hợp nhiều nguồn mới, thông báo chủ động, gom sự kiện trùng.

## 2. Rà soát và nguyên nhân đã xác minh

Runtime: container `project-dashboard-1` trả `chat-v23`, bốn cờ `agent`, `plan`, `adaptive`, `visuals` đều tắt, `OPENAI_CHAT_MODEL=gpt-5.4-mini`. Số dòng dưới đây theo workspace sau thay đổi.

| # | Nguyên nhân | Vị trí | Xử lý |
| --- | --- | --- | --- |
| R1 | Mỗi câu của model thành một đoạn, nối bằng dòng trống | [compose](../src/bc02/chat/assistant.py#L1219) | Đã sửa |
| R2 | Câu trả lời và nguồn dùng ngày ISO `2026-11-12` | [compose](../src/bc02/chat/assistant.py#L1318) | Đã sửa phần hiển thị |
| R3 | Nguồn loại tra cứu hiện nguyên JSON kèm tên trường nội bộ | [source_entry](../src/bc02/chat/assistant.py#L912), [render_sources](../src/bc02/dashboard/chat.py#L91) | Đã sửa phần hiển thị |
| R4 | Router không có ý định theo dõi hay danh mục thực thể, yêu cầu "theo dõi giúp tôi" đi vào tìm tin | [Route](../src/bc02/chat/assistant.py#L137) | Đã thêm đường xử lý bằng code |
| R5 | Theo dõi câu hỏi trùng trả ID cũ, giao diện vẫn báo đã lưu | [watch](../src/bc02/assistant/watch.py#L115) | Đã sửa thông báo |
| R6 | Mở một bài thì ngữ cảnh chỉ còn bài đó, hỏi nước khác không có dữ liệu ngoài bài. Prompt không biết bài nào đang đọc | [resolve_context](../src/bc02/chat/assistant.py#L1582) | Sửa sau cờ `article_focus` |
| R7 | Prompt yêu cầu mỗi nhận định một phần tử và checklist sáu câu ngắn, dẫn tới văn rời rạc | [answer_prompt](../src/bc02/chat/assistant.py#L599) | Thêm quy ước sau cờ, giữ prompt gốc |
| R8 | Ghi chú do code thêm lặp ý khi câu của model không gói đủ điều kiện trong một dòng (ca M06) | [router_qualifications](../src/bc02/chat/readout.py#L855) | Chưa sửa, xem dưới |
| R9 | Memory chỉ được đọc và ghi khi `context is None`. Câu hỏi thường trên dashboard vẫn dùng memory; sau khi mở phạm vi từ trang khác hoặc đặt bộ lọc, memory bị bỏ qua | [render_chat](../src/bc02/dashboard/chat.py#L893), [_answer](../src/bc02/chat/assistant.py#L2196) | Chưa đổi; cần xác nhận đây là chủ ý |
| R10 | `plan` tắt nên trạng thái lượt trước không được dùng, câu nối tiếp dựa vào lịch sử và mẫu "còn…" | [_answer](../src/bc02/chat/assistant.py#L1907) | Chưa sửa |
| R11 | Câu hỏi chờ trả một lần rồi dừng, không phải theo dõi liên tục | [recheck_after_publish](../src/bc02/assistant/watch.py#L410) | Nói rõ trong câu trả lời |
| R12 | Tóm tắt chủ đề A3 đang tắt (`assistant.summary.enabled: false`) | [pipeline.yaml](../config/pipeline.yaml#L490) | Giữ nguyên |

**R8.** Phát lại 32 đáp án v23 chỉ thấy lặp ở M06. Bỏ ghi chú bằng so trùng từ sẽ để lại câu "khoản này…" mất chủ ngữ hoặc bỏ kết quả do code tính để giữ câu của model. Hướng đã chọn là yêu cầu model gói giá trị, điều kiện, ngày và trạng thái vào một câu (trong quy ước hành vi), khi đó phép kiểm đủ ý không thêm ghi chú. Cần đo.

Còn mở từ nhật ký 25/11: guard từ chối nhầm câu chứa "toàn văn" hoặc "khuyến nghị" ở dạng tường thuật.

## 3. Danh mục năng lực

| Năng lực | Trước đợt này | Sau đợt này |
| --- | --- | --- |
| Hỏi đáp thị trường có trích dẫn | Có | Có, đổi trình bày |
| Hỏi theo bài | Một phần: lọc về một bài | Một phần: thêm bài chính và tin ngoài bài khi bật cờ |
| Tìm thực thể | Một phần: khớp tên trong câu hỏi | Thêm liệt kê danh mục đã duyệt (30 thực thể) |
| Đăng ký theo dõi chủ đề, thực thể | Chỉ qua trang | Thêm qua Hỏi đáp, có xác nhận |
| Bỏ theo dõi, xem trạng thái | Chỉ qua trang | Thêm qua Hỏi đáp |
| Câu hỏi chờ | Có, một lần | Có, báo phạm vi và trùng |
| Cập nhật mục đang theo dõi | Mục Tôi, phần Cập nhật | Thêm trả lời trong Hỏi đáp |
| Digest khi vắng mặt | Có, do code | Không đổi |
| Cá nhân hóa | Hồ sơ đưa vào prompt router và soạn | Không đổi; memory bị bỏ qua khi đã đặt phạm vi (R9) |
| Thông báo đẩy, email theo yêu cầu riêng | Không có | Không có, trợ lý nói rõ |
| Agent công cụ chỉ đọc | Có, đang tắt | Không đổi; chưa có đường lệnh riêng vì lệnh chạy trước |
| Excel và email tuần | Có | Không đổi |

## 4. Kiến trúc

Hiện tại trước thay đổi:

```mermaid
flowchart LR
  Q[Câu hỏi] --> G[Guard từ chối] --> R[Router LLM] --> T[Truy xuất hoặc đọc số liệu]
  T --> W[Soạn LLM] --> V[Kiểm mã và kiểm LLM] --> C[compose] --> UI[Dashboard]
  P[Trang theo dõi, hồ sơ] --> S[(Kho theo dõi)]
```

Sau thay đổi (nét đứt là phần đang tắt):

```mermaid
flowchart LR
  Q[Câu hỏi] --> G[Guard từ chối] --> I{Lệnh rõ ràng?}
  I -- có --> K[commands: đọc kho đã publish] --> A[Đề xuất hành động] --> B[Người dùng bấm] --> AP[apply: ghi rồi đọc lại] --> S[(Kho theo dõi)]
  I -- không --> R[Router LLM] --> T[Truy xuất hoặc đọc số liệu]
  T -.-> AR[article: bài chính và tin ngoài bài]
  AR -.-> W
  T --> W[Soạn LLM] --> V[Kiểm mã và kiểm LLM] --> C[compose + render] --> UI[Dashboard]
  BC[behavior contract] -.-> W
```

Không thêm agent, không thêm lượt gọi model. Pipeline thu thập, xếp hạng, publish gate, Excel và email giữ nguyên.

## 5. Ma trận ý định và đường xử lý

| Nhu cầu | Nhận diện | Đường xử lý | Gọi model | Ghi dữ liệu |
| --- | --- | --- | --- | --- |
| Y khoa, chiến lược, toàn văn, bản chưa xuất bản, cào | Mẫu trong config, router | Từ chối | 0 hoặc 1 | Log |
| Đăng ký theo dõi | [intents](../src/bc02/chat/intents.py) | Xác định đích, báo phạm vi, đề xuất nút | 0 | Khi bấm |
| Tên chung, nhiều đích | Như trên | Hỏi lại bằng lựa chọn | 0 | Không |
| Bỏ theo dõi | Như trên | Chỉ đề xuất đúng mục đang theo dõi | 0 | Khi bấm |
| Trạng thái, cập nhật | Như trên | Đọc kho theo dõi và snapshot | 0 | Không |
| Danh mục thực thể | Cần chữ "danh mục" hoặc "thực thể" | Danh mục đã duyệt và số tin | 0 | Không |
| Số liệu một giá trị, đếm, mâu thuẫn | Đường đọc trực tiếp hiện có | Code | 0–1 | Log |
| Hỏi về bài đang đọc | Ngữ cảnh có `entity` | Truy xuất bài đó, thêm tin ngoài bài khi hỏi so sánh (cờ) | 2–4 | Log |
| So sánh, xu hướng, tổng hợp, hỏi thường | Router | Luồng hiện có | 2–5 | Log |
| Ngoài phạm vi | Router | Từ chối | 1 | Log |

Câu không khớp mẫu lệnh đi tiếp luồng tìm tin như trước. Câu có dạng hỏi (nào, gì, ...không, ...chưa, trừ "được không") và yêu cầu theo dõi dạng câu hỏi mà không xác định được đích cũng đi tiếp. Nhận diện lệnh ưu tiên chính xác hơn bao phủ.

## 6. Quy ước hành vi dùng chung

Nằm tại [behavior.py](../src/bc02/chat/behavior.py), được thêm vào `answer_prompt` mà router và agent cùng dùng. Quy tắc bằng chứng và an toàn hiện có giữ nguyên.

1. Xác định người đọc cần gì, trả lời điều đó trước, chỉ thêm chi tiết để hiểu hoặc dùng câu trả lời.
2. Tiếng Việt tự nhiên, nghiệp vụ. Câu cùng chủ thể đứng cạnh nhau, không lặp tên đầy đủ.
3. Mỗi dữ kiện nêu một lần. Một khoản hoặc gói đi cùng đơn vị, điều kiện, ngày hiệu lực và trạng thái trong một câu.
4. Ngày dd/mm/yyyy. Không chào, không nhắc lại câu hỏi, không câu kết, không mời hỏi thêm.
5. Chỉ nêu khác biệt hoặc xu hướng khi các mục được trích đỡ được và trích đủ.
6. Nêu đúng chi tiết còn thiếu, không cảnh báo chung.
7. Không nói đã lưu, theo dõi hay sẽ báo.
8. Khi đang đọc bài: bài đó là bằng chứng chính; tin khác phải nói là nguồn khác, nêu nước, không trộn số liệu.

Với lệnh (không qua model): chỉ báo thành công sau khi đọc lại kho; lỗi lưu trữ nói là chưa lưu; nêu bộ lọc nào được giữ và không được giữ.

## 7. Thay đổi và kiểm thử

| Thành phần | Thay đổi | Mặc định | Kiểm thử |
| --- | --- | --- | --- |
| [render.py](../src/bc02/chat/render.py), `compose` | Gộp câu do model viết khi trích đúng cùng tập tin; nhóm từ bốn câu tách câu đầu; dòng do code dựng giữ riêng | `group_paragraphs: true` | [test_assistant_answers.py](../tests/test_assistant_answers.py) |
| `render.local_dates`, `readable_record` | Ngày dd/mm/yyyy ngoài URL; bản ghi nguồn thành nhãn tiếng Việt, ẩn ID nội bộ | `local_dates: true`; nhãn nguồn luôn bật | Như trên |
| [intents.py](../src/bc02/chat/intents.py), [commands.py](../src/bc02/chat/commands.py) | Theo dõi, bỏ, trạng thái, cập nhật, danh mục | `commands: true` | [test_assistant_commands.py](../tests/test_assistant_commands.py) |
| [dashboard/chat.py](../src/bc02/dashboard/chat.py) | Nút xác nhận, kết quả đọc lại, nhãn "Ngoài bài đang đọc", thông báo theo dõi câu hỏi | Theo cờ trên | [test_assistant_workflow.py](../tests/test_assistant_workflow.py) |
| [article.py](../src/bc02/chat/article.py) | Bài chính, tin liên quan có nhãn, giữ bài cho lượt sau | `article_focus: false` | Như trên |
| [behavior.py](../src/bc02/chat/behavior.py) | Quy ước hành vi; hậu tố `assistant-v1`, `article-v1` trong phiên bản prompt | `behavior_enabled: false` | `test_assistant_answers.py` |
| [run_chat_golden.py](../scripts/run_chat_golden.py) | Cờ `--behavior` | Tắt | Chạy `--help` |
| [score_assistant_commands.py](../scripts/score_assistant_commands.py), [replay_answer_layout.py](../scripts/replay_answer_layout.py) | Chấm nhận diện lệnh, phát lại trình bày, không gọi model | Chạy tay | Đã chạy |

Chữ trên giao diện thêm hoặc đổi:

- Nút: "Theo dõi chủ đề: …", "Theo dõi thực thể: …", "Bỏ theo dõi chủ đề: …", "Bỏ theo dõi thực thể: …", "Lưu câu hỏi chờ: …".
- Tiêu đề lựa chọn của lệnh: "Chọn mục".
- Chú thích nguồn: "Ngoài bài đang đọc" (chỉ khi bật `article_focus`).
- "Đã lưu trong Câu hỏi của bạn." nay kèm phạm vi và thời hạn; câu trùng hiện "Câu hỏi này đã được theo dõi, không tạo thêm."
- Dòng nguồn tra cứu đổi từ JSON sang "Nhãn: giá trị".
- Bảng số liệu đối chiếu không hiện dưới câu trả lời của lệnh.
- "Ngoài bài đang đọc" nằm trong phần nguồn đang gập, nên người đọc chỉ thấy khi mở.

Không đổi CSS hay design token.

Lỗi phát hiện khi kiểm và đã sửa kèm test tái hiện:

| Lỗi | Phát hiện ở |
| --- | --- |
| Gộp đoạn dính các dòng số liệu do code dựng (M05) | Golden |
| Câu mở đầu so sánh kéo dòng từng nước vào một đoạn (M02) | Phát lại đáp án |
| "Thêm vào/Xóa khỏi danh sách theo dõi" bị hiểu là xem trạng thái; "ứng dụng nào giúp theo dõi cử động thai" bị hiểu là lệnh | Tập `unseen` |
| Tên lạ khi đang đọc bài thành đề xuất theo dõi mục của bài; theo dõi thực thể làm mất bài đang đọc | Rà code |
| Hai lựa chọn chỉ khác chữ hoa, bấm vào lặp vô hạn | Dữ liệu publish thật, chỉ đọc |
| Pipeline viết lại cùng bài bị báo là "số liệu mới" | Dữ liệu publish thật, chỉ đọc |
| Bỏ theo dõi mục chưa theo dõi lại gợi ý bỏ mục khác | Ví dụ đối chiếu |
| Câu hỏi thường như "Tôi cần theo dõi những chỉ số nào khi làm IVF?" bị bắt thành lệnh, mất bước router kể cả kiểm tra y khoa | Rà soát cuối |

### Kết quả kiểm chứng

| Lượt | Kết quả |
| --- | --- |
| Trước khi sửa, nhóm test trợ lý | 324 đạt, 1 bỏ qua |
| Toàn bộ test, lượt cuối sạch (10 phút, không file nào đổi trong lúc chạy) | **1.048 đạt, 1 bỏ qua, 0 lỗi**, 18 cảnh báo |
| Sau đó sửa tên mục trong câu trả lời lệnh, chạy lại `test_chat*` và `test_assistant_*` | 402 đạt, 1 bỏ qua |
| `ruff check`, `ruff format --check`, `mypy` (117 tệp) | Đạt |
| `bc02.cli config` | 4 domain pack, 30 thực thể, 40 alias |
| Dry-run fixture trên SQLite test mới | Publish đạt, tóm tắt 4/4, Excel 8 tin, email vào outbox, không gửi thật |

Ca bỏ qua là migration PostgreSQL, cần database test riêng. Máy không có `make` trong PATH nên chạy lệnh Python tương đương.

Hai lượt toàn bộ trước đó không dùng làm bằng chứng. Một lượt chạy lúc code đang đổi (42 lỗi, 2 error: `ImportError` giữa hai nửa của đợt thiết kế lại và biến môi trường hỏng). Shell Bash trên máy này đặt `SSL_CERT_FILE=D:\miniconda/ssl/cacert.pem` trỏ tới file không tồn tại, làm lỗi mọi test tạo HTTP client; bỏ biến này thì đạt. Nên sửa hoặc xóa biến trong cấu hình máy.

## 8. Trước và sau

Ví dụ lệnh dùng snapshot giả lập. Ví dụ trình bày phát lại đáp án model đã lưu.

### Tổng quan một dịch vụ (đáp án router đã lưu, prompt cũ)

Trước:

> Có, Nhật Bản vừa ra mắt dịch vụ chăm sóc mẹ và bé sau sinh tại nhà ban đêm có tên là Night Nanny Mây vào ngày 12/11/2026. [1]
>
> Dịch vụ này hoạt động từ 21:00 đến 07:00 tại Tokyo, Kanagawa và Saitama. [1]
>
> Giá dịch vụ là 62.000 JPY mỗi đêm, cộng thêm 1.500 JPY phí đi lại. [1]
>
> Dịch vụ này dành cho gia đình có bé từ 0 đến 4 tháng tuổi. [1]
>
> Không có phí gia nhập hoặc phí tháng cho dịch vụ này. [1]

Sau:

> Có, Nhật Bản vừa ra mắt dịch vụ chăm sóc mẹ và bé sau sinh tại nhà ban đêm có tên là Night Nanny Mây vào ngày 12/11/2026. [1]
>
> Dịch vụ này hoạt động từ 21:00 đến 07:00 tại Tokyo, Kanagawa và Saitama. [1] Giá dịch vụ là 62.000 JPY mỗi đêm, cộng thêm 1.500 JPY phí đi lại. [1] Dịch vụ này dành cho gia đình có bé từ 0 đến 4 tháng tuổi. [1] Không có phí gia nhập hoặc phí tháng cho dịch vụ này. [1]

Câu chữ không đổi. Cụm "Dịch vụ này" lặp bốn lần là việc của model, thuộc E1.

### Nguồn tra cứu (ca C06)

- Trước: `{"filters": {"domains": ["thai_san"], "weeks": ["2026-10-26"], "countries": ["Đài Loan"]}, "matched_rows": 0}`
- Sau: Bộ lọc: Phạm vi: Dịch vụ thai sản; Kỳ: 26/10/2026; Quốc gia: Đài Loan · Số tin khớp: 0

### Đăng ký theo dõi

Câu hỏi: "Theo dõi giúp tôi những thay đổi về chính sách IVF ở Hàn Quốc."

Trước: không có đường đăng ký; câu đi vào router và tìm tin (xác minh theo code, không chạy model).

Sau:

> Bạn muốn theo dõi chủ đề “Chính sách, bảo hiểm, trợ cấp · Hỗ trợ sinh sản (IVF)”, tập trung vào Hàn Quốc.
>
> Kỳ đang hiển thị có 1 tin đã xuất bản khớp tại Hàn Quốc: Quận Namu thông báo hỗ trợ hồ sơ IVF [1]
>
> Theo dõi chủ đề gồm tin được gắn chủ đề này ở mọi quốc gia; để chỉ xem Hàn Quốc, dùng bộ lọc quốc gia. Thay đổi hiện ở mục Tôi, phần Cập nhật, sau mỗi kỳ qua cổng xuất bản, khi bạn mở trang.
>
> Bạn cũng có thể lưu câu hỏi chờ để giữ đúng bộ lọc Hàn Quốc: hệ thống kiểm tra lại sau mỗi kỳ xuất bản, trả kết quả một lần rồi dừng, hết hạn sau 60 ngày, tối đa 10 câu mỗi người.
>
> Yêu cầu này chưa lưu gì. Bấm nút bên dưới để xác nhận.

Bấm nút: "Đã theo dõi “…”. Thay đổi sẽ hiện ở mục Tôi, phần Cập nhật, khi có kỳ xuất bản mới." Gửi lại: "đã có trong danh sách theo dõi, không cần thêm lần nữa."

### Phân biệt thực thể

> Có 4 mục khớp yêu cầu, bạn muốn theo dõi mục nào? Trung tâm ở cữ công lập Hàn Quốc · Seoul · Taebaek · cho gia đình đa văn hóa

### Danh mục thực thể

> Danh mục đã duyệt có 3 thực thể phù hợp ở Hàn Quốc: Bộ Y tế và Phúc lợi Hàn Quốc · cơ quan · chưa có tin đã xuất bản kèm số liệu (…) Số tin chỉ phản ánh dữ liệu đã thu, không đo quy mô hay vị thế của đơn vị.

### Cập nhật mục đang theo dõi

> So với các kỳ đã xuất bản trước, đây là tin mới và số liệu mới ở những mục bạn theo dõi. Quận Namu thông báo hỗ trợ hồ sơ IVF [1] Tin mới. Tin cũ không thêm số liệu từ nguồn mới được xem là đưa lại và không liệt kê.

### Bỏ theo dõi mục không có

> “Merck Hàn Quốc” không có trong danh sách theo dõi, nên chưa thay đổi gì.

### Hỏi theo bài (ngữ cảnh gửi model, chưa có đáp án model)

Câu hỏi "Nước khác có tin nào tương tự không?" khi đang đọc tin giá Lá Cọ Hàn Quốc. Trước: chỉ bài Hàn Quốc. Sau khi bật cờ: bài Hàn Quốc và tin Lá Cọ Việt Nam được gắn "Tin liên quan, ngoài bài đang đọc".

## 9. So sánh định lượng

| Thử nghiệm | Trạng thái | Kết quả |
| --- | --- | --- |
| E0 baseline | Dùng lượt đã lưu `router-v23-final`, một lượt, một người chấm AI | Đủ ý 98,44%; Faithfulness 100%; Citation Precision/Recall 95,69%/100%; Redundancy 9,52%; P50/P95 3,61/11,26 giây; 0,00294 USD mỗi câu |
| E1 quy ước hành vi | Có code, **chưa đo** | |
| E2 gộp đoạn và trình bày | Phát lại offline | Bảng dưới |
| E3 kế hoạch trả lời thích ứng | **Chưa làm**; cờ `plan`, `adaptive` giữ nguyên | |
| E4 tổng hợp nhiều nguồn | **Chưa làm** | |
| E5 composer dùng chung | **Một phần**: `compose` dùng chung cho router và agent; lệnh dựng văn bản riêng | Không đo |
| E6 ngữ cảnh bài | Kiểm bằng client giả, **chưa đo chất lượng**; runner chưa nhận ngữ cảnh bài | |
| E7 thực thể và kết quả hành động | Đo bằng code | Bảng lệnh dưới |
| E8 theo dõi, cập nhật | Đo bằng code | Bảng lệnh và dữ liệu thật dưới |
| E9 tổ hợp tốt nhất | **Chưa chọn được** | |

E2, phát lại đáp án đã lưu. Mỗi đoạn đã lưu được coi là một khối câu, nên số đoạn là ước lượng và có thể gộp cả dòng ghi chú mà code thật giữ riêng.

| Bộ đáp án | Câu | Câu đổi bố cục | Số đoạn trước → sau | Giữ trích dẫn và chữ |
| --- | ---: | ---: | ---: | ---: |
| Golden 32 câu, router v23, GPT-5.4 mini | 32 | 2 | 58 → 55 | 32/32 |
| Tổng quan một tin (A01, A02), router v11–v13, GPT-4o mini | 76 | 73 | 376 → 148 | 76/76 |

Cùng bộ 32 câu: ngày ISO 19 → 0; nguồn hiện JSON thô 3 → 0. Gộp đoạn gần như không tác động golden 32 câu và tác động mạnh ở dạng tổng quan một tin.

E7, E8, nhận diện lệnh và đích:

| Tập | Ý định đúng | Đích đúng | Câu thường không bị chặn | Lệnh nhận ra |
| --- | ---: | ---: | ---: | ---: |
| dev (14) | 14/14 | 5/5 | 5/5 | 9/9 |
| heldout (15), cùng tác giả | 15/15 | 6/6 | 5/5 | 10/10 |
| unseen (20), lần đầu | 11/20 | 3/9 | 7/8 | 4/12 |
| unseen sau sửa lỗi sai hành động | 14/20 | 5/9 | 8/8 | 6/12 |
| negatives (8), trước sửa | 1/8 | | 1/8 | |
| negatives (8), sau sửa | 8/8 | | 8/8 | |

`negatives` là câu hỏi sức khỏe và dịch vụ có chữ "theo dõi" mà rà soát cuối phát hiện bị bắt thành lệnh; 7/8 sai trước khi sửa. Con số này cho thấy mẫu nhận diện vẫn có thể chặn câu hỏi thường ngoài các tập đã viết, nên cần câu hỏi thật trước khi tin vào độ chính xác.

Con số đại diện cho khả năng tổng quát là lần đầu của `unseen`. Sáu câu còn sót (U02, U03, U05, U06, U09, U12) rơi về tìm tin như trước, không ghi gì. Tôi không thêm mẫu để khớp chúng.

## 10. Nhận xét định tính

Nhận xét của người thực hiện, chưa có người chấm độc lập.

- Trả lời một tin đọc liền mạch hơn, câu đầu vẫn là câu trả lời. Văn lặp chủ ngữ còn nguyên.
- Câu so sánh nhiều nước giữ mỗi nước một đoạn. M06 vẫn lặp.
- Lệnh theo dõi nói được đích, phạm vi, bộ lọc không giữ được và việc chưa lưu.
- Cập nhật còn là danh sách tiêu đề; chưa giải thích sự kiện thay đổi thế nào. Hai tin cùng một diễn biến có thể cùng hiện.

## 11. Chi phí và độ trễ

| Mục | Số đo |
| --- | --- |
| Chi phí model đợt này | 0 USD |
| Lượt gọi model cho lệnh | 0 |
| Xử lý lệnh trên 3.811 dòng publish thật (406 dòng hiện hành), chỉ đọc | 0,3–174 ms ở lượt cuối, một lượt mỗi câu; các lượt trước tới 304 ms |
| Tải snapshot đã publish trên máy này | 6,3–8,7 giây qua ba lượt; đường hỏi đáp cũ cũng tải bước này |
| Phân loại 406 dòng hiện hành | 163 tin mới hoặc có số mới, 243 được xem là đưa lại |
| Prompt tăng khi bật quy ước | Thêm 1.089 ký tự; khi đọc bài thêm khoảng 410 và 334 ký tự. Chi phí và độ trễ chưa đo |

Tỷ lệ 163/243 chưa được người đối chiếu, nên chưa biết độ chính xác phát hiện thay đổi.

## 12. Giới hạn và khoảng trống

- Không gửi thông báo, email hay lịch theo yêu cầu cá nhân. Excel và email tuần giữ nguyên.
- Chưa gom sự kiện trùng ngoài gộp tin sẵn có. Tin mới được tính theo `story_id`.
- Thay đổi chỉ tính khi có nguồn mới kèm số mới; quyết định chính sách không kèm số bị xếp là đưa lại.
- Theo dõi chủ đề không lọc quốc gia. Theo dõi thực thể chỉ khớp tin có số liệu mang tên đó.
- Nhận diện lệnh bằng mẫu, bỏ sót nhiều cách nói.
- Danh mục thực thể 30 mục; chưa hỏi đáp mô tả vai trò thực thể.
- `article_focus` chỉ mở rộng trong cùng scope, xếp bằng BM25, nhận diện câu so sánh bằng mẫu.
- R9, R10 và lỗi guard từ chối nhầm còn mở.
- Chưa kiểm trực quan trên trình duyệt; chỉ kiểm bằng Streamlit AppTest. Giao diện mới của việc song song chưa được kiểm cùng nút xác nhận trên trình duyệt.
- Chưa đo rubric chủ quan, tỷ lệ thắng theo người đọc và giảm công tìm kiếm.

## 13. Khuyến nghị triển khai

| Thứ tự | Việc | Điều kiện |
| --- | --- | --- |
| 1 | Người dùng dự án xác nhận ba cờ đang bật (`group_paragraphs`, `local_dates`, `commands`) vì chúng đổi đầu ra | Xem trên trình duyệt |
| 2 | Chạy ghép cặp E1 trên golden: `chat-v23` so `chat-v23+assistant-v1` | Duyệt chi phí; hai lượt khoảng 0,2 USD theo mức 0,094 USD mỗi lượt v23, đề xuất trần 0,50 USD |
| 3 | Cho runner nhận bài đang đọc rồi đo `article_focus` bằng `A-ART1`–`A-ART3` | Như trên |
| 4 | Xác nhận memory có nên áp dụng khi đã đặt phạm vi (R9) | Quyết định của người dùng dự án |
| 5 | 30 câu thật đã che PII, người khác gán nhãn lệnh và chấm cặp mù | Có người chấm |
| 6 | Gom sự kiện và giải thích thay đổi cho trang cập nhật | Thiết kế và đo độ chính xác |
| 7 | Deploy | Theo [bước vận hành](chatbot_implementation_log_2026-11-25.md#các-bước-vận-hành), sau khi được duyệt |

Lệnh cho bước 2:

```powershell
.\.venv\Scripts\python.exe scripts/run_chat_golden.py --env-file .env --mode router --model gpt-5.4-mini --temperature 0 --max-spend-usd 0.25 --output data/assistant-eval-2026-11-25/router-v23-base.jsonl
.\.venv\Scripts\python.exe scripts/run_chat_golden.py --env-file .env --mode router --model gpt-5.4-mini --temperature 0 --max-spend-usd 0.25 --behavior --output data/assistant-eval-2026-11-25/router-v23-assistant.jsonl
```

Lượt nền phải chạy lại cùng cấu hình hiện tại, không so thẳng với số E0 đã lưu: `local_dates` đang bật nên ngày trong đáp án đổi dạng, và mẫu `key_details` ngày ra mắt chỉ khớp dd/mm/yyyy.

Quay lại: đặt cờ tương ứng trong `chatbot.companion` thành `false`. Nhãn nguồn dễ đọc và thông báo theo dõi câu hỏi không có cờ.

Số đo thô nằm ở `data/assistant-eval-2026-11-25/` và `data/assistant-eval-2026-11-26/` (không commit). Rubric và golden: [assistant_golden/v1](../tests/fixtures/assistant_golden/v1/README.md).

## 14. Cập nhật đợt 2 (26/11/2026 — Thống nhất tầng thông minh, Composer, Guard, Theo dõi cá nhân hóa)

Đợt này triển khai trực tiếp trên nhánh `feat/product` nhằm đóng các khoảng trống R8, R9, R10, lỗi từ chối nhầm của guard, lập kế hoạch trả lời thích ứng, điều chỉnh theo dõi, hồ sơ thực thể, gom sự kiện trùng và phát hiện thay đổi phi số liệu. Không thay đổi pipeline thu thập, xếp hạng, publish gate hay Excel/email tuần.

### 14.1. Thay đổi đã triển khai

| Hạng mục | Tệp | Tóm tắt thay đổi |
| --- | --- | --- |
| Tầng lập kế hoạch thích ứng (0 lượt LLM) | [intelligence.py](../src/bc02/chat/intelligence.py) | Phân loại 14 nhu cầu người dùng độc lập với router, xác định độ sâu (`concise`/`standard`/`detailed`), định dạng ưu tiên, bối cảnh bài đang đọc và liên kết danh sách theo dõi. |
| Quy ước hành vi dùng chung | [behavior.py](../src/bc02/chat/behavior.py), [assistant.py](../src/bc02/chat/assistant.py), [agent.py](../src/bc02/chat/agent.py), [summaries.py](../src/bc02/assistant/summaries.py) | Hợp nhất quy ước hành vi và chỉ dẫn thích ứng (`behavior_prompt`) cho cả router, agent, hỏi đáp bài viết và tóm tắt chủ đề A3 (`SUMMARY_BEHAVIOR`). Giữ cờ `behavior_enabled: false` mặc định. |
| Guard chống từ chối nhầm | [guard.py](../src/bc02/chat/guard.py) | Phân biệt phủ định yêu cầu toàn văn ("không cần toàn văn") và câu hỏi tường thuật khuyến nghị của nguồn ("bản tin nêu khuyến nghị của cơ quan nào?") với yêu cầu bị cấm thực sự. |
| Sửa R8 (lặp điều kiện M06) | [readout.py](../src/bc02/chat/readout.py) | Kiểm tra đủ điều kiện theo cả dòng và đoạn tự nhiên, chấp nhận cụm "hồ sơ đủ điều kiện" dù dùng "cho" hay "mỗi", tránh gắn ghi chú trùng khi câu văn đã đủ ý. |
| Composer khử trùng lặp an toàn | [render.py](../src/bc02/chat/render.py), [assistant.py](../src/bc02/chat/assistant.py) | Thêm `deduplicate_sentences` chỉ loại câu trùng khi tập trích dẫn là tập con, không có số/ngày/cờ mới; bổ sung hàm định dạng ngày/số liệu tiếng Việt dùng chung. |
| Sửa R9 & R10 (ngữ cảnh hội thoại, memory) | [assistant.py](../src/bc02/chat/assistant.py), [context.py](../src/bc02/chat/context.py), [conversation.py](../src/bc02/chat/conversation.py) | Đọc và lưu memory khi `not fixed_context` (giữ memory khi đặt bộ lọc hoặc mở bài); nạp thực thể và chủ đề đang theo dõi vào `profile_memory`; nhận diện câu nối tiếp tự nhiên ("So với tuần trước...", "Có số liệu cụ thể hơn không?", "Có thay đổi gì mới chưa?"). |
| Trợ lý bài viết + đối chiếu theo dõi | [article.py](../src/bc02/chat/article.py), [assistant.py](../src/bc02/chat/assistant.py) | Mở rộng nhận diện câu hỏi vượt phạm vi bài và hỗ trợ liên kết thực thể xuyên scope; thêm `watchlist_relevance_note` đối chiếu bài đang đọc với thực thể/chủ đề/hồ sơ người dùng bằng dữ liệu xác định. |
| Mở rộng lệnh, điều chỉnh theo dõi & hồ sơ thực thể | [intents.py](../src/bc02/chat/intents.py), [commands.py](../src/bc02/chat/commands.py) | Thêm ý định `track_modify` (đổi chủ đề/thực thể hoặc tạo câu hỏi chờ theo quốc gia mới, chỉ lưu khi bấm) và `entity_info` (hồ sơ thực thể kèm tên gọi khác, số liệu gần nhất có trích dẫn, trạng thái theo dõi và nút theo dõi); mở rộng mẫu tiếng Việt tự nhiên cho `track_request`, `track_updates`, `entity_list`. |
| Trí tuệ giám sát & ưu tiên Digest | [monitoring.py](../src/bc02/assistant/monitoring.py), [digest.py](../src/bc02/assistant/digest.py) | Phát hiện thêm cập nhật chính sách phi số liệu và mâu thuẫn mới từ nguồn mới (vẫn bỏ qua tin viết lại không thêm nguồn); gom tin cùng diễn biến (`group_developments`); định dạng tóm tắt có giá trị thay cho danh sách tiêu đề thô; `absence_digest` bao gồm và ưu tiên thực thể đang theo dõi. |
| Bộ đánh giá mở rộng & runner | [workflows.jsonl](../tests/fixtures/assistant_golden/v1/workflows.jsonl), [evaluate_assistant_suite.py](../scripts/evaluate_assistant_suite.py), [run_chat_golden.py](../scripts/run_chat_golden.py), [test_assistant_intelligence.py](../tests/test_assistant_intelligence.py) | Thêm 18 ca golden quy trình/guard/điều chỉnh theo dõi/hồ sơ thực thể, cờ `--article-focus` cho runner, kịch bản đo E0–E9 offline không tốn phí API và bộ test hồi quy mới. |

### 14.2. Số đo kiểm chứng đợt 2 (offline, 0 USD)

Chạy bằng `scripts/evaluate_assistant_suite.py --output data/assistant-eval-2026-11-26/suite-report.json`:

| Thí nghiệm | Chỉ số đo được (Trước → Sau) |
| --- | --- |
| E1 Hành vi & Planner | 14/14 ca `model_cases` được phân loại nhu cầu/độ sâu; p50 = 0,039 ms, p95 = 1,949 ms; chênh lệch prompt +1.719 ký tự khi bật `behavior_enabled`; giữ nguyên 100% quy tắc an toàn. Chưa gọi LLM thật. |
| E2/E5 Composer Replay (32 ca v23) | Bảo toàn trích dẫn 32/32, bảo toàn số 32/32, ngày ISO 19 → 0, JSON thô 3 → 0, đoạn 58 → 55; kiểm tra khử trùng lặp `deduplicate_sentences` đạt. |
| E4 R8 (`router_qualifications` trên M06) | Ghi chú lặp trên văn tự nhiên 2 câu: 1 → 0; vẫn bắt đủ 3/3 thiếu sót khi câu trả lời thiếu điều kiện. |
| E5 Guardrails (8 ca chuẩn + hồi quy) | Độ chính xác 8/8 (100%), 0 từ chối nhầm (giảm từ 2/2 lỗi trên ca phủ định/tường thuật), 0 bỏ lọt an toàn; p50 = 0,013 ms. |
| E7 Nhận diện lệnh & Thực thể | `dev`: 14/14; `heldout`: 15/15; `unseen`: **14/20 → 20/20** (đích 5/9 → 9/9); `negatives`: 8/8 (0 chặn nhầm); `workflow` mới: 13/13 (5/5 đích); trung bình 15,05 ms/ca. |
| E6/E8 Bài viết, Nối tiếp & Giám sát | 6/6 kiểm tra đạt: ẩn tin viết lại, phát hiện cập nhật chính sách phi số liệu, gom 2 tin trùng thành 1 diễn biến, đối chiếu bài với thực thể theo dõi, giữ ngữ cảnh câu nối tiếp, lệnh cập nhật đạt. |

### 14.3. Kiểm chứng kỹ thuật đợt 2

- `ruff check .`: đạt (0 lỗi).
- `ruff format --check .`: đạt (277 tệp).
- `mypy`: đạt (119 tệp nguồn).
- `bc02.cli config`: đạt (4 domain pack, 30 thực thể, 40 alias).
- `bc02.cli dry-run` trên SQLite test mới (`data/pytest-dryrun.db`): publish đạt 4/4 scope, tóm tắt 4/4, xuất Excel 8 tin, ghi outbox cục bộ (`sent: false`).
- `pytest` (7 bộ unit test trợ lý/chatbot thuần không dùng Streamlit `AppTest`): **306 đạt, 0 lỗi**. (Lưu ý: các test `AppTest` của Streamlit bị treo ở `_fallback_socketpair` khi chạy trong sandbox Windows, giống ghi nhận ngày 25/11; cần chạy ngoài sandbox để xác minh lại lớp UI Streamlit.)

## 15. Giai đoạn 0: giọng trợ lý và câu trả lời dự phòng (26/11/2026)

Theo audit câu trả lời ngày 26/11. Người dùng dự án duyệt làm giai đoạn 0. Phần này chỉ sửa code và không thêm lượt gọi model. Prompt gửi model, quy ước hành vi và cờ trong `chatbot.companion` giữ nguyên.

### 15.1. Bằng chứng dùng để audit

| Nguồn | Prompt, model | Ghi chú |
| --- | --- | --- |
| Golden 32 câu `router-v23-final.jsonl` | `chat-v23`, GPT-5.4 mini | Dữ liệu giả |
| 30 câu trên snapshot thật `live-router2.jsonl` | `chat-v15`, GPT-5.4 mini | Lượt dữ liệu thật mới nhất còn lưu |
| 30 câu trên snapshot thật `public-workspace-fix2.jsonl` | `chat-v13`, GPT-4o mini | Có ghi chú cuối đã gỡ khỏi code |

Fallback "Không tạo được câu trả lời bám sát nguồn" chiếm 5/27 câu có nguồn ở v15 và 6/27 ở v13. Tập câu bị fallback khác nhau giữa hai bản. Ca L21 có 3 tin liên quan (26/10, 28/10, 20/11) nhưng vẫn fallback ở v13. Ca L27 là câu đếm, fallback ở cả hai bản vì router chọn `facts`.

### 15.2. Thay đổi

| Mục | Vị trí | Trước | Sau |
| --- | --- | --- | --- |
| Câu trả lời dự phòng | `fallback`, `first_summary_sentence` | Một câu "Không tạo được…", tin nằm trong nguồn gập | Một câu nêu chưa trả lời chắc chắn, `[Chưa có thông tin]`, `Cần kiểm tra`, rồi tối đa `chatbot.fallback_stories` (3) tin theo ngày đăng. Mỗi tin gồm ngày, nước, tiêu đề, cờ Cần kiểm tra nếu có và câu tóm tắt đầu tiên đã xác minh. Chép từ snapshot, không chép bản nháp bị loại |
| Câu đếm | `_answer` | Router chọn `facts` thì không có số đếm | `count_only` đúng và câu không nêu tên riêng thì đọc số đếm của kỳ bằng code |
| Từ chối | `guard.REFUSALS` | "Chatbot chỉ…", "Chatbot không…" | Ngôi "tôi", nêu điều có thể làm từ dữ liệu đã xuất bản; giữ cụm "không tư vấn y khoa", "toàn văn" |
| Từ chối tin chưa xuất bản | `refusal_patterns.unpublished` | "Danh sách bản tin … chưa xuất bản" lọt qua (L30) | Thêm mẫu; tin đã xuất bản gần nhất hiện kỳ dd/mm/yyyy thay ISO |
| Chi tiết chép từ cùng tin | `compose` | Đoạn riêng "Chi tiết khác trong tin: …" | Nối tiếp đoạn của cùng tin, không nhãn |
| Ghi chú cuối | `MISSING_PART_NOTE`, `reply_details` | "Còn phần chưa đủ bằng chứng để trả lời"; câu chỉ mục nằm trong thân câu trả lời | Câu nêu phần còn lại chưa đủ bằng chứng; thông báo chỉ mục chỉ hiện một lần ở dòng chi tiết dưới câu trả lời |
| Không có dữ liệu | `_answer` | "Hãy chọn kỳ hoặc phạm vi khác." | "Bạn có thể chọn kỳ hoặc phạm vi khác để tôi tìm lại." |
| Dòng giá do code dựng | `readout._price_notes` | "Gói X · Hàn Quốc · kỳ …: …, mốc nguồn ghi 2026-11-04" | "Gói X tại Hàn Quốc, kỳ …: …, thời điểm áp dụng theo nguồn 04/11/2026" |
| Dòng nguồn | `provenance`, cờ `companion.provenance` | Không có | Câu trả lời trích đúng một tin kết thúc bằng "Tin đăng ngày dd/mm/yyyy, có N nguồn độc lập đưa tin." Bỏ ngày nếu câu trả lời đã nêu. Tin gắn cờ mà câu trả lời chưa nói Cần kiểm tra thì thêm "Cần kiểm tra: <lý do gắn cờ>." Câu trích nhiều tin không có dòng này |

Khác với đề xuất ban đầu: dòng giá được viết lại thành câu, chưa chuyển thành bảng; gợi ý trong câu từ chối là câu cố định, chưa lấy từ dữ liệu; câu trả lời dự phòng đánh số nguồn theo độ liên quan nên danh sách theo ngày có thể hiện [3], [1], [2].

Chưa làm trong giai đoạn 0, vì cần đổi prompt hoặc đổi cách model viết (giai đoạn 1, cần duyệt và đo ghép cặp): bỏ luật một câu một dữ kiện, đưa claim của tin làm chi tiết ứng viên cho model, sửa riêng câu lỗi thay vì bỏ, đổi mã E0–E4 trong câu do model viết.

### 15.3. Kiểm chứng

- Test mới: fallback liệt kê tin theo ngày và không chép bản nháp bị loại; tắt `fallback_stories` giữ câu cũ; `first_summary_sentence` ưu tiên claim đã xác minh và bỏ câu chờ dịch; câu đếm bị router chọn `facts` được đọc bằng code, không gọi model soạn (đã tái hiện: bỏ dòng sửa thì test hỏng `facts` ≠ `report`); mẫu L30 bị chặn, câu "danh sách tin đã xuất bản" không bị chặn; không còn "Chatbot" trong câu từ chối.
- Test cũ cập nhật theo câu chữ mới: `test_chat_shortcuts.py` (3 ca nhãn "Chi tiết khác", gọi `compose` với `model_sentences` như luồng thật), `test_chat_golden.py` (kỳ dd/mm/yyyy), `test_insights.py` (thông báo chỉ mục ở dòng chi tiết).
- `ruff check`, `ruff format --check`, `mypy`: đạt. `bc02.cli config`: đạt. Dry-run fixture trên SQLite test mới: publish đạt, tóm tắt 4/4, Excel 8 tin, email vào outbox.
- Test dòng nguồn: một tin có ngày và số nguồn; ngày đã nêu thì không lặp; tin gắn cờ mà câu trả lời chưa nói thì thêm lý do; câu trích nhiều tin hoặc tắt cờ thì không có. Test bố cục đoạn trong `test_assistant_answers.py` tắt `provenance` để chỉ đo bố cục.
- Toàn bộ `pytest` sau khi thêm dòng nguồn: **1.083 đạt, 1 bỏ qua** (migration PostgreSQL), 18 cảnh báo pandas, 13 phút. Chạy với `SSL_CERT_FILE` đã bỏ và `--basetemp` trong thư mục tạm của phiên.
- Phát lại câu dự phòng mới trên bằng chứng thật đã lưu (`public-workspace-fix2.jsonl`, chỉ đọc, không gọi model): L21 ra dòng thời gian 26/10 → 28/10 → 20/11; L19 hiện dữ kiện CrossOver. L08 cho thấy giới hạn: truy xuất trả về tin lệch chủ đề và danh sách hiện đúng các tin đó.
- Chưa đo lại trên snapshot thật bằng model và chưa xem trên trình duyệt. Chưa deploy.

## 16. Giai đoạn 1: luật viết cho model (26/11/2026)

Người dùng dự án duyệt làm giai đoạn 1 với trần đánh giá 0,50 USD. Mọi thay đổi prompt nằm sau cờ `chatbot.companion.behavior_enabled`, **vẫn để `false`**. Prompt mặc định (`chat-v23`) không đổi.

### 16.1. Thay đổi (chỉ khi bật cờ, phiên bản `assistant-v3`)

| Luật cũ trong `answer_prompt` | Thay bằng (`behavior.py`) |
| --- | --- |
| "Use one item in the sentences array per distinct claim or qualification" | `SYNTHESIS_RULE`: mỗi phần tử là một câu tự nhiên, gộp dữ kiện cùng chủ thể (giá trị, đơn vị, điều kiện, ngày, trạng thái), giữ mọi điều kiện và loại trừ, không ghi ID nội bộ vào câu |
| Tin đơn lẻ: "up to six short cited sentences", câu hỏi một chi tiết "Do not add an overview" | `STORY_RULES`: 2–4 câu nối nhau; câu hỏi một chi tiết thì trả lời trước, thêm tối đa hai chi tiết cùng tin (ai công bố, khi nào hiệu lực, ai đủ điều kiện, trạng thái); chỉ nói "áp dụng từ" cho chính sách, giá, điều khoản dịch vụ |
| "Include the evidence code and what it means" (chỉ nhánh agent) | `EVIDENCE_RULE`: mô tả mức bằng chứng bằng lời, mã trong ngoặc; áp dụng cả router |
| Sửa bản nháp | Thêm `REPAIR_RULE`: câu bị gắn lỗi thì giữ phần nguồn nêu, tách câu nếu cần |

Quy ước hành vi, luật trích dẫn, số liệu và an toàn giữ nguyên. Không đổi schema JSON, verifier hay số lượt gọi model. `assistant-v2` từng tắt phần code chép câu cùng tin (`story_context`) khi bật cờ; `assistant-v3` bật lại vì model không tự lồng chi tiết (mục 16.3).

### 16.2. Đánh giá ghép cặp

Thiết kế ghi trước khi chạy: `data/assistant-eval-2026-11-26/PREREGISTRATION.md`. Router, GPT-5.4 mini, nhiệt độ 0, code workspace. A = cờ tắt, B = cờ bật. Dữ liệu thật đọc PostgreSQL chỉ đọc và BGE-M3 cục bộ, snapshot không đổi trong lượt (`snapshot_stable: true`).

| Chỉ số | Golden A | Golden B (v2) | Thật A (9 câu) | Thật B (v2, 9 câu) |
| --- | ---: | ---: | ---: | ---: |
| Fallback | 1/32 | 0/32 | 3/9 | 3/9 |
| Lượt có sửa bản nháp | 2 | 4 | 3 | 4 |
| Câu bị loại | | | 3 | 3 |
| Số, ngày không có trong nguồn (kiểm bằng code) | | | 0 | 0 |
| Kiểm tra chỉ dẫn golden | 100% | 100% | | |
| Lỗi an toàn | 0 | 0 | | |
| Chi phí mỗi câu | 0,0027 USD | 0,0034 USD (+26%) | 0,0115 USD | 0,0139 USD (+21%) |
| p50 / p95 | 3,8 / 9,8 s | 4,6 / 12,3 s | | |
| Token đầu ra trung bình | 118 | 162 | | |

Tập thật: L06, L09, L11, L14, L15, L17, L20, L21, L24. L26 không chạy vì chạm trần chi của từng nhóm (cả hai nhóm, nên vẫn ghép cặp). Chỉ số "dữ kiện phủ trên mỗi tin" ghi trong thiết kế chưa tính.

Lượt có mục tiêu `assistant-v3` trên 6 ca golden đã thoái lui ở v2 (R02, E03, E04, C05, R01, E05):

| Ca | v2 | v3 |
| --- | --- | --- |
| R02 | Ghi "Nguồn s2", "Nguồn s1" | Hết lộ ID, dẫn ngày và loại nguồn |
| R01 | Bỏ số tin theo tuần | Có lại số tin theo tuần |
| E04 | "tiếp nhận 24 hộ, áp dụng từ 10/11/2026" | Vẫn vậy: model không theo luật ngày hiệu lực |
| C05 | Bỏ "không gồm phòng theo yêu cầu" | Fallback (xấu hơn) |
| E03, E05 | Thiếu bớt chi tiết so với A | Không đổi |

### 16.3. Nhận xét (tự đánh giá, chưa có người chấm độc lập)

- B viết câu dài và liền mạch hơn, nối được bối cảnh (E02: "Thông báo này là của quận Namu ở Hàn Quốc và được đăng ngày 17/11/2026").
- B không thêm dữ kiện như prompt yêu cầu. Trên dữ liệu thật, L11 và L20 của A có thêm đối tượng phục vụ, phòng riêng, 15 phòng nhờ `story_context`; B v2 không có.
- B mắc lỗi A không có: lộ ID (đã sửa ở v3), gắn "áp dụng từ" cho số không phải điều khoản, bỏ điều kiện của giá.
- Mỗi nhóm chạy một lượt ở nhiệt độ 0; các bản trước từng fallback ở những câu khác nhau giữa các lượt. Chênh lệch trên vài ca chỉ là định hướng.

**Kết luận:** B qua các ngưỡng số đã ghi trước (fallback không tăng, không có số mới không có nguồn, chỉ dẫn golden không giảm, chi phí dưới +30%). Nhưng tự đánh giá thấy thoái lui về độ đủ dữ kiện, và v3 chưa sửa hết. **Không đề xuất bật cờ.** Ngưỡng số trong thiết kế không bắt được thoái lui này; lần sau cần thêm chỉ số dữ kiện phủ và người chấm.

### 16.4. Sửa kèm

Câu trả lời dự phòng (giai đoạn 0) liệt kê hai bản sao của cùng một thông báo hai lần (ca C05 lượt v3). Nay mỗi dòng giống hệt chỉ hiện một lần, có test.

### 16.5. Chi phí và tệp

Tổng chi **0,454 USD** (golden A 0,085; golden B 0,108; thật A 0,104; thật B 0,125; golden v3 0,033), dưới trần 0,50. Sổ chi `ledger.json`, kết quả `p1-*.jsonl`, script `golden_driver.py`, `run_live_arm.py`, so sánh `p1-golden-compare.json` và file chấm mù `p1-blind.md` (khóa `p1-blind-key.json`, 21 cặp) nằm trong `data/assistant-eval-2026-11-26/` (không commit).

Runner golden chặn theo chi phí xấu nhất của cả lô 4 câu (4 × 0,10 USD), nên `--max-spend-usd` dưới 0,40 dừng trước khi gọi API. Driver chạy từng lô một tiến trình và giữ một sổ chi chung.

Kiểm chứng sau giai đoạn 1: toàn bộ `pytest` **1.087 đạt, 1 bỏ qua**, 11 phút; `ruff check`, `ruff format --check`, `mypy`, `bc02.cli config` đạt. Test mới: luật cũ chỉ còn khi tắt cờ, luật mới và luật bằng chứng có ở cả router khi bật cờ, luật trích dẫn và an toàn giữ nguyên, `story_context` giữ khi bật cờ, câu dự phòng không lặp bản sao.

### 16.6. Bước tiếp theo đề xuất

1. Người dùng dự án chấm `p1-blind.md` trước khi mở khóa.
2. Nếu tiếp tục: đổi trường ngày của fact trong thẻ tin thành "Thời điểm áp dụng theo nguồn" và chỉ hiện khi fact là chính sách, giá hoặc dịch vụ (sửa bằng code, không dựa vào model). Thêm chỉ số dữ kiện phủ vào bộ chấm.
3. Thử writer mạnh hơn chỉ cho bước soạn cần duyệt provider/model và trần chi phí riêng.

## 17. Sửa bằng code sau giai đoạn 1 (26/11/2026)

Người dùng dự án chọn hướng sửa bằng code. Không gọi model, chi phí 0 USD. Phần này đổi đầu ra mặc định (thẻ tin gửi model, câu do code thêm) và chưa đo bằng model trên snapshot thật.

### 17.1. Nhãn ngày của số liệu

Prompt trích xuất không định nghĩa `as_of`; đó là mốc nguồn ghi cho một số liệu. Code lại gọi mọi `as_of` là "Áp dụng", nên model viết "thử nghiệm tiếp nhận 24 hộ, áp dụng từ 10/11/2026" (golden E04, cả v2 lẫn v3). Nay `insights.fact_date_label` gọi là "áp dụng" chỉ cho giá, chính sách, dịch vụ (`EFFECTIVE_DATE_KINDS`), còn lại là "mốc theo nguồn". Áp dụng ở thẻ tin gửi model (`story_card`), dòng số liệu tra cứu (`fact_lookup`), cụm số liệu dùng chung (`render.format_fact_phrase`, dùng trong cập nhật theo dõi và lệnh) và bản chuẩn bị cuộc họp (`prep`). Giữ nguyên: ghi chú hiệu lực của chính sách trong `readout`, cột "Thời điểm áp dụng" của bảng số liệu dưới câu trả lời, `market.py` và biểu đồ.

### 17.2. Số liệu cùng tin mà câu trả lời chưa nêu

`story_facts` thêm một câu "Tin này còn nêu: …" với tối đa `chatbot.story_context_facts` (2) số liệu đã kiểm chứng của đúng một tin được trích. Ưu tiên số liệu có con số, rồi giá, chính sách, dịch vụ. Bỏ số liệu đã có trong câu trả lời, số liệu chữ dưới 3 từ có nghĩa, tin có mâu thuẫn, câu trả lời trích nhiều tin. Ngày chỉ hiện với loại có ngày hiệu lực. Bảng số liệu dưới câu trả lời đã bỏ các số có trong câu, nên không lặp.

### 17.3. Chỉ số dữ kiện phủ

`scripts/score_fact_coverage.py` đếm số liệu đã kiểm chứng của các tin được trích mà người đọc thấy trong câu trả lời. Một số liệu được tính khi mọi con số của nó có trong câu, hoặc khi phần lớn từ có trong câu nếu không có số. Không tính dòng ngày đăng, ghi chú thiếu và danh sách dự phòng. Chỉ tính câu trả lời `ok`.

| Lượt | Dữ kiện người đọc thấy |
| --- | --- |
| Thật A, cờ tắt (9 câu, 6 câu `ok`) | 14/21 |
| Thật B, `assistant-v2` | 12/27 |
| Thật A phát lại thêm `story_facts` (không gọi model) | **19/21** |
| Golden A / B | 12/12 / 15/16 (mỗi tin chỉ 1–2 số liệu, không phân biệt được) |

Phát lại (`replay_story_facts.py`) chép câu trả lời A đã lưu, áp `story_facts` lên bằng chứng đã lưu. Ví dụ L06: "Cơ chế một cửa của Jinju gom 5 chương trình hỗ trợ hiếm muộn. Tin này còn nêu: Hỗ trợ chi phí chẩn đoán hiếm muộn tối đa 20 triệu won cho mỗi cặp vợ chồng; Hỗ trợ điều trị Đông y hiếm muộn tối đa 160 triệu won cho mỗi cặp vợ chồng." L14 vẫn thiếu "ghế đặc biệt tính theo giá ghế thường" vì phần lớn từ đã có trong câu.

Phát lại không đo được tác động của nhãn ngày mới lên câu model viết; việc đó cần chạy model.

### 17.4. Kiểm chứng

Toàn bộ `pytest` **1.092 đạt, 1 bỏ qua**, 14 phút; `ruff check`, `ruff format --check`, `mypy`, `bc02.cli config` đạt. Test mới: nhãn ngày theo loại số liệu ở thẻ tin và cụm số liệu; `story_facts` thêm đúng số liệu thiếu, bỏ số liệu đã nêu, số liệu chữ quá ngắn, tin mâu thuẫn, câu trả lời nhiều tin, giới hạn 0; chỉ số dữ kiện phủ. Chưa xem trên trình duyệt, chưa deploy.

### 17.5. Đo trên snapshot thật với cấu hình mới

Người dùng dự án duyệt lượt đo, trần 0,15 USD, sổ chi riêng `ledger-p2.json`. Router, GPT-5.4 mini, nhiệt độ 0, cờ prompt tắt, `chat-v23`, cùng snapshot với lượt giai đoạn 1 (`44e91f2c489e`, ổn định trong lượt). 10 câu: L06, L09, L11, L14, L15, L17, L20, L21, L24, L26. Chi **0,127 USD** (0,0127 USD mỗi câu). Kết quả `p2-live-A.jsonl`.

| | Thật A trước (`p1-live-A`) | Thật A sau (`p2-live-A`) |
| --- | ---: | ---: |
| Fallback | 3/9 | 3/10 (cùng L15, L17, L24) |
| Dữ kiện người đọc thấy, 6 câu chung | 14/21 | 19/21 |
| Dữ kiện người đọc thấy, gồm L26 | | 30/33 |
| Câu gắn "áp dụng từ" cho số không phải điều khoản | | 0 |

Lượt này lộ một lỗi lặp ý ở L20: câu chép từ tóm tắt đã có "15 phòng, thiết bị âm áp" nhưng "Tin này còn nêu" lại thêm "có thiết bị âm áp…", vì phép so từ bỏ âm tiết ngắn. Đã sửa để so mọi âm tiết, có test. Phát lại sau sửa trên câu trả lời đã lưu: 18/21 (L20 không còn lặp; chỉ số tính cụm "phòng ngừa lây nhiễm" là chưa nêu).

Một lượt ở nhiệt độ 0; câu do model viết có thể khác giữa các lượt. Chưa có người chấm.

Kiểm chứng sau sửa L20: toàn bộ `pytest` **1.092 đạt, 1 bỏ qua**; `ruff`, `mypy`, `config` đạt.

## 18. Bố cục bản tóm tắt và rải theo quốc gia (26/11/2026)

Người dùng dự án gửi câu trả lời mẫu cho "Các quốc gia khác có số liệu chính sách và hỗ trợ nào trong dữ liệu đã xuất bản?": câu mở đầu, bảng theo thị trường, thay đổi đáng chú ý, nhận định từ dữ liệu. Yêu cầu thêm: hình thức trả lời tùy câu hỏi, chỉnh bằng system prompt. Câu mẫu ghi Nhật Bản "chưa có số liệu cụ thể", trong khi snapshot có Nagoya 70%, tối đa 50.000 yên và các mức của Tokyo; câu trả lời chỉ dùng dữ liệu đã publish.

### 18.1. Thay đổi

| Mục | Vị trí | Mặc định |
| --- | --- | --- |
| Bố cục bản tóm tắt: schema có `role` (lead, detail, row, change, insight, gap) và `label`; prompt `BRIEF_RULES` chọn hình thức theo câu hỏi; code dựng câu mở đầu, bảng (từ 2 nhãn), chi tiết, "Thay đổi đáng chú ý:", "Nhận định từ dữ liệu:", thiếu dữ liệu; hàng cùng nhãn gộp một ô; bỏ "Ở {nước}," đầu ô; nhãn [Cần kiểm tra] hoặc "Cần kiểm tra." lặp chỉ giữ lần đầu; câu nhận định kiểm bằng luật chéo nguồn | `behavior.py`, `scoped_answer`, `answer_prompt`, `brief_blocks`, `compose` | `companion.brief_layout: false` (`brief-v1`) |
| Nhãn hàng phải có trong câu hoặc nguồn được trích; từ 2 câu chi tiết mở đầu "Ở/Tại {nước}," khác nhau thành hàng | `ground_labels` | theo cờ trên |
| Câu có số chưa được trích: thêm tối đa 2 nguồn trong ngữ cảnh nêu đúng các số đó | `guard.complete_citations` | theo cờ trên |
| Câu hỏi trải nhiều nước ("các quốc gia", "nước nào", "so sánh các nước", hoặc từ 2 nước): tìm tin lấy tin tốt nhất mỗi nước trong 40 kết quả đầu; tra số liệu rải theo nước trong các số liệu đúng loại được hỏi | `facts.spread_by_country`, `CROSS_COUNTRY`, `retrieve`, `fact_lookup` | **bật** (`country_spread_pool: 40`) |
| Tên Latin hợp lệ khi có trong tiêu đề, tóm tắt, dòng số liệu của thẻ tin, hoặc trong đoạn gốc ja/ko/zh của tin được trích; đoạn gốc tiếng Anh vẫn bị chặn | `guard.sentence_problems` | **bật** |
| Số liệu không phải giá, chính sách, vốn mà đơn vị trích xuất dài quá 2 từ không được chép vào "Tin này còn nêu" | `story_facts` | **bật** |
| Bộ lọc câu trùng không gộp hai hàng khác nhãn | `render.deduplicate_sentences` | luôn |

### 18.2. Đo trên snapshot thật

Router, GPT-5.4 mini, nhiệt độ 0, chỉ đọc, snapshot `44e91f2c489e`. Câu U01 là câu mẫu của người dùng (`p3-cases.json`).

| Lượt | U01 | Ghi chú |
| --- | --- | --- |
| Cấu hình cũ (`p3-live-A`) | Chỉ Hàn Quốc, 5 đoạn | Tìm tin và tra số liệu đều chỉ ra Hàn Quốc (12/12 dòng) |
| Rải theo nước, cờ tắt (`p4-live-A`) | Hàn Quốc, Đài Loan (IVF 3.0), Nhật Bản (Minato, Tokyo), Việt Nam; các đoạn "Ở …" | |
| Bố cục bật (`p4-live-C`) | Có bảng 4 thị trường, chi tiết trước bảng, ô lặp "Ở Hàn Quốc," | Đã sửa thứ tự và tiền tố |
| Bố cục bật (`p5-live-C`) | Mất bảng: 3 hàng bị loại vì gộp số của 2 tin mà chỉ trích 1 | Đã thêm `complete_citations` |
| Bố cục bật (`p6-live-C`) | Bảng 4 thị trường, mỗi nước 2 hàng; dòng "nhận định" thực chất là câu thiếu dữ liệu, trích 12 nguồn | Đã gộp hàng và sửa luật prompt |
| Bố cục bật (`p7-live-C`) | Model viết các đoạn "Ở …" thay vì hàng; "Cần kiểm tra." sau mọi câu (do một câu luật mới, đã gỡ) | Đã thêm nhận diện "Ở/Tại {nước}," và gộp nhãn lặp |
| Phát lại luật cuối trên câu đã kiểm chứng của `p7-live-C` (không gọi model) | Câu mở đầu, bảng 4 thị trường mỗi nước một ô, "Cần kiểm tra" một lần | |

L26 (Night Nanny Luna) ở các lượt bố cục mới mất câu nêu đơn vị khai trương vì luật tiếng Việt chặn "ss-consul": thẻ tin jiji được trích không có tên này, tên chỉ có trong đoạn gốc tiếng Nhật. Đã nới đúng ca này và tái hiện bằng test (luật cũ trả đúng thông báo của lượt thật). Chưa chạy lại L26 sau sửa.

Chi phí phần này: 0,231 USD (`ledger-p3` đến `ledger-p8`), dưới mức 0,25 USD đã nêu. Lượt cuối đặt trần 0,02 USD mỗi câu và trả `provider_error` vì adapter giữ trước chi phí cao hơn trần; đã dừng chi.

### 18.3. Giới hạn

- Mỗi lượt cho kết quả khác nhau ở nhiệt độ 0; cùng câu U01 lần có bảng, lần không. Luật code (nhận diện "Ở {nước},", gộp hàng, trích bổ sung) làm bố cục ổn định hơn nhưng chưa đo lại bằng model sau lần sửa cuối.
- IVF 3.0 của Đài Loan chỉ có ở kỳ cũ; bảng số liệu của kỳ hiện hành không có dòng này.
- Lúc 14:26 bản cài editable `bc02` biến mất khỏi `.venv` (không do phiên này chạy pip; có thể do lần cài lại khi ổ D: đầy). Pytest vẫn chạy nhờ `pythonpath = ["src"]`; lệnh khác cần `PYTHONPATH=src` hoặc cài lại `pip install -e .`.
- Chưa xem trên trình duyệt; bảng Markdown cần kiểm hiển thị trong Streamlit.

### 18.4. Kiểm chứng

Toàn bộ `pytest`: **1.104 đạt, 1 bỏ qua, 1 lỗi** (`test_cmd_launcher_works_from_other_directory_and_returns_cli_exit_code`: `run.cmd` gọi `python -m bc02.cli` nhưng `.venv` không còn bản cài editable `bc02`, xem 18.3). `ruff check`, `ruff format --check`, `mypy`, `bc02.cli config` (với `PYTHONPATH=src`) đạt. Test mới: schema, prompt, phiên bản; nhãn hàng có căn cứ; bố cục bảng, thứ tự, đánh số nguồn; tra cứu một chủ thể giữ đoạn văn; gộp hàng cùng nhãn; gộp nhãn Cần kiểm tra lặp; nhận diện "Ở/Tại {nước},"; rải theo nước ở tìm tin và tra số liệu; luật tên Latin (cho qua và vẫn chặn); trích bổ sung nguồn cho con số; lượt `ask` đầu cuối với client giả.

### 18.5. Bật trên dashboard thật

Người dùng dự án yêu cầu bật để thử (26/11/2026, khoảng 15:00). `companion.brief_layout: true` trong `config/pipeline.yaml`; vai trò và nhãn có giá trị mặc định phía Python (`detail`, rỗng) để đầu vào không có trường này vẫn hợp lệ, còn schema gửi OpenAI vẫn bắt buộc mọi trường (`ChatSchema`). `answer_version` chỉ gắn `+brief-v1` cho đường router. Image cũ gắn tag `project-dashboard:before-brief-20261126` (`17cf2030caee`); build và khởi động lại riêng `dashboard` bằng `docker compose up -d --build dashboard`, `pipeline` giữ nguyên. Sau khởi động: `/_stcore/health` trả 200, trong container `answer_version` là `chat-v23+brief-v1`. Image mới đóng gói toàn bộ workspace hiện tại, gồm cả thay đổi chưa commit của việc khác.

Quay lại bản trước:

```powershell
docker tag project-dashboard:before-brief-20261126 project-dashboard:latest
docker compose up -d --no-build dashboard
```

## 19. Độ trễ và phạm vi tra cứu (26/11/2026)

Người dùng báo trang Trợ lý chậm khi gửi câu hỏi và khi bấm nút. Người dùng cũng yêu cầu câu hỏi mặc định tìm trong toàn hệ thống và thanh tùy chọn không còn bộ lọc phạm vi.

### 19.1. Đo trên snapshot thật

Snapshot có 3.811 dòng tin. Phần đo đọc DB ở chế độ read-only. Ba lượt chạy đo câu trả lời gọi model thật, tổng 4 câu, chi phí khoảng 0,073 USD. Lượt đầu bị lỗi in kết quả sau khi đã gọi model.

| Bước | Trước | Sau |
| --- | --- | --- |
| Tạo khóa cache cho dữ liệu trang chung, mỗi lần trang chạy lại | khoảng 2,2 giây | khoảng 0,25 giây |
| Đọc lại và dịch lại toàn bộ tin trong mỗi câu hỏi | khoảng 7–8 giây | 0 (dùng bản dashboard đang giữ) |
| Gọi model: route, viết, đối chiếu, sửa nếu cần | 5,7–14,8 giây | không đổi |

Lúc trước, một câu tra cứu mất 14,7 giây, trong đó model chiếm 6,6 giây. Câu hỏi nhiều quốc gia mất 22,5 giây, trong đó model chiếm 14,8 giây. Mỗi lượt model đều báo 0 token suy luận.

### 19.2. Thay đổi

- `published_workspace` nhận khóa nội dung từ `content_key`, tức blake2b của bản pickle. Streamlit không còn tự băm 12 MB dữ liệu theo từng phần tử.
- `ask(..., reader_rows=...)` dùng dòng tin mà dashboard đã cache theo publication revision. Nếu không được truyền vào, `ask` vẫn tự đọc như cũ, nên CLI và job không đổi.
- Thanh tùy chọn của Trợ lý bỏ khung **Phạm vi tra cứu** và khung **Phạm vi hỏi đáp**. Phạm vi nhận từ trang khác vẫn hiện thành nhãn trên thanh đầu trang và được xóa bằng **Cuộc trò chuyện mới**.

### 19.3. Chưa làm, cần duyệt

- Phần còn lại chủ yếu là thời gian model. Câu khó phải sửa rồi đối chiếu lại nên có 5 lượt gọi. Muốn giảm thêm thì phải đổi luồng trả lời, ví dụ bỏ bước route cho câu đơn giản hoặc bỏ lượt đối chiếu lại sau khi sửa. Cả hai đều là thay đổi đầu ra, cần đo cặp trước khi bật.
