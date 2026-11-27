# Chatbot BC02 — kết quả thử nghiệm ngày 26/11/2026

## Bật trên dashboard (27/11/2026, khoảng 08:20)

Người dùng yêu cầu bật bố cục mới và số liệu bổ sung trên dashboard, suy luận vẫn tắt.

Config `config/pipeline.yaml`:

- `companion.section_layout: true`
- `fact_supplement: true`
- `writer_reasoning_effort: ""`
- Phiên bản trả lời: `chat-v23+facts-v1+sections-v2`

Sửa trước khi deploy. Lượt chạy toàn bộ test đầu tiên với cờ bật hỏng 22 test, trong đó lộ 4 lỗi thật:

1. `+facts-v1` bị gắn cả vào phiên bản của agent. Nay hậu tố này đứng ngay sau tên prompt và chỉ gắn cho đường router.
2. Câu trả lời văn xuôi không có câu mở đầu cũng bị bắt viết lại, tốn thêm một lần gọi model. Nay chỉ viết lại khi câu trả lời có tiêu đề mục hoặc gạch đầu dòng; văn xuôi dùng câu đầu làm câu mở đầu.
3. Nhãn "Cần kiểm tra" bị bỏ hết dù câu trả lời không có dòng "Điều chưa xác minh được". Nay chỉ bỏ hết khi có dòng đó; nếu không, giữ nhãn đầu tiên.
4. Số liệu của cùng một tin publish ở lượt khác lọt vào thành số liệu bổ sung. Nay loại theo `story_id` thay vì `story_version`.

Các test kiểm `brief-v1` hoặc hành vi khi cờ tắt nay đặt cờ tường minh.

Kiểm chứng:

- `ruff check src tests scripts` và `ruff format --check` trên mã đổi: đạt.
- `ruff check .` còn 76 lỗi, tất cả trong `report-mentor/bc02_eda_analysis.ipynb` (từ `b86e5ce`, không đổi).
- `mypy` theo `pyproject.toml` (119 file): đạt.
- `bc02.cli config`: hợp lệ.
- `dry-run` trên `sqlite:///data/chat-terminal/deploy_test_dry.db`: 4 scope publish, 4 kết quả xác minh, 0 lỗi, Excel 8 tin, email ghi outbox cục bộ.
- Toàn bộ `pytest`: **1.149 đạt, 1 bỏ qua, 1 hỏng**. Test hỏng là `test_environment`, lỗi có từ 26/11: `.venv` thiếu bản cài editable `bc02`, xem 18.3 trong `assistant_report_2026-11-26.md`.
- Kiểm thật trên terminal (`20261127-081919.jsonl`, `-081951.jsonl`): câu so sánh IVF và câu Night Nanny Luna trả lời bình thường, 0,027 USD. Một lượt `provider_error` do trần `--cap` của terminal, không phải trần 0,10 USD mỗi câu của dashboard.

Deploy:

- Image cũ gắn tag `project-dashboard:before-sections-20261127` (`9c782c6753e1`).
- Build và khởi động lại riêng `dashboard`; `pipeline` giữ nguyên.
- Sau khởi động: `/_stcore/health` trả `ok`, container chạy image `3f89e32ca27f`, `answer_version` trong container là `chat-v23+facts-v1+sections-v2`, cổng chỉ mở trên `127.0.0.1:8501`.
- Image đóng gói toàn bộ workspace hiện tại, gồm cả thay đổi chưa commit.

Quay lại bản trước:

```powershell
docker tag project-dashboard:before-sections-20261127 project-dashboard:latest
docker compose up -d --no-build dashboard
```

## Đợt 8 (27/11): thêm số liệu đã publish vào câu trả lời (`facts-v1`, hướng c)

Người dùng chọn hướng (c): đưa thêm số liệu đã xuất bản vào câu trả lời. Không cào web hay gọi mạng ngoài lúc hỏi, và không đổi nhịp publish.

Thay đổi (cờ `chatbot.fact_supplement`, mặc định tắt):

- `facts.supplement_facts` chỉ chạy cho câu hỏi tin tức (không áp dụng cho câu đang đọc một bài và đường `focused`):
  - Tin xếp hạng sau `chunk_top_k` (tin thứ 9 tới `story_top_k`) góp số liệu đã kiểm chứng thành dòng ngắn, theo thứ tự xếp hạng, tối đa `fact_supplement_items: 12`.
  - Câu hỏi nhiều nước thì rải đều theo nước. Bỏ số liệu thiếu đơn vị, giá trị hoặc ngày, và số liệu của tin đã có thẻ đầy đủ.
- Thay đổi so với tuần publish trước (`fact_changes`) được tính cho số liệu của mọi tin trong ngữ cảnh. Hai số nguyên cùng đơn vị có thêm "chênh lệch".
- So sánh chéo giữa các nước không được tính bằng code, vì điều kiện, tiền tệ và loại mức có thể khác nhau.
- `context_items` đặt các dòng này cuối ngữ cảnh với nhãn "Số liệu bổ sung:", ngân sách riêng `fact_supplement_chars: 3000`, nên không lấy chỗ của thẻ tin hay đoạn trích. Dòng số liệu trích dẫn được như một nguồn; dòng thay đổi do code tính không có link riêng.
- Prompt thêm luật cho các dòng bổ sung. `answer_version` ghi thêm `+facts-v1`.
- `section_blocks`: câu detail đứng ngay sau một point nối vào point đó nếu nó trích nguồn của point đó và không trích nguồn của point khác. Ca này lấy từ S03.

Đo trên terminal (`gpt-5.4-mini`, `section_layout` bật, không suy luận):

- So với `20261127-071344.jsonl` (cùng cấu hình, cờ tắt).
- Lượt có cờ bật: `20261127-073005.jsonl`, 0,100 USD.
- Lượt đầu (`20261127-072809.jsonl`, 0,075 USD) chạm trần `--cap 0.10` ở hai lượt cuối, nên hai lượt đó trả `provider_error` mà không gửi request.

| Câu | Cờ tắt | Cờ bật |
|---|---|---|
| U01 các quốc gia | 7 nguồn (2 số liệu), không có nhận định | 19 nguồn (12 số liệu). Nhận định chéo nguồn: Hàn Quốc và Đài Loan nêu theo mốc thời gian, Nhật Bản theo địa phương, Việt Nam theo chi phí. Phần thiếu dữ liệu nêu từng nước. Nhiều câu trích 3–5 nguồn cho cùng một ý |
| Tổng quan Nhật | 6 nguồn | 7 nguồn; gạch đầu dòng gọn. Câu "nhận định" chỉ dựa một nguồn |
| Công nghệ Nhật | Có câu mở đầu | Mất câu mở đầu (bắt đầu bằng tiêu đề mục); lâu 18,6 giây vì có lượt sửa |
| Jinju | 1 nguồn | 3 nguồn (2 số liệu) |
| AI, "Ai được hưởng?" | Tương đương | Tương đương |

Chưa thấy dòng "Số liệu thay đổi" nào trong câu trả lời: các số liệu được hỏi không đổi so với tuần publish trước.

Kiểm chứng:

- `ruff check src tests scripts` đạt.
- `mypy src/bc02/chat src/bc02/config.py` đạt.
- 303 test (thêm `test_chat_agent`) đạt, gồm test thứ tự xếp hạng, bỏ số liệu thiếu và số liệu trùng thẻ, rải theo nước, tính thay đổi và chênh lệch, ngân sách riêng, luật prompt, phiên bản và nối gạch đầu dòng theo nguồn.
- Chưa chạy toàn bộ `make test` và `make dry-run`.

Chi phí đo đợt 7 và 8 ngày 27/11: 0,343 USD.

## Đợt 7 (27/11): mục "Nhận định từ dữ liệu" (`sections-v2`) và suy luận trước khi viết

Người dùng thấy trợ lý đã trích nguồn được, nhưng còn thiếu bước suy luận để rút ra nhận định riêng, và muốn có thêm số liệu.

Thay đổi (cờ vẫn tắt trên dashboard):

- Vai trò `insight` trong `SECTION_ROLES`. Mục này hiện dưới tiêu đề **Nhận định từ dữ liệu**, trước dòng gap, và được kiểm bằng `INSIGHT_VERIFY_RULE`.
- Câu nhận định chỉ được so sánh hoặc nối những gì các nguồn nêu. Không được nêu nguyên nhân, dự báo, khuyến nghị hay con số model tự tính. Câu nói về dữ liệu còn thiếu thuộc vai trò gap.
- `chatbot.writer_reasoning_effort` (mặc định rỗng) chỉ gửi `reasoning.effort` cho bước `chat_answer` và bỏ `temperature` ở bước đó. Bước viết được thêm `writer_reasoning_tokens: 3000` token đầu ra. `answer_version` ghi thêm `+reason-<mức>`.

Đo trên terminal (`gpt-5.4-mini`, 6 lượt mỗi bản):

- Bản không suy luận: `20261127-071344.jsonl`, 0,074 USD.
- Bản suy luận `low`: `20261127-071435.jsonl`, 0,094 USD.
- Nhật ký từng request: scratchpad `req-none.jsonl` và `req-low.jsonl`.

| | Không suy luận | Suy luận `low` |
|---|---|---|
| Token suy luận ở bước viết | 0 | 37–453 |
| U01 các quốc gia | 7 nguồn, không có nhận định | 16 nguồn, có nhận định tốt: các con số không cùng chuẩn (mức tối đa mỗi lần, mỗi lần mang thai, theo địa phương, theo tuổi). Câu mở đầu so "25 lần" với "100 triệu đồng", hai thứ không so được. Mất 24 giây vì có lượt sửa |
| Tổng quan Nhật | Có nhận định về đa dạng hóa mô hình, nhưng 6 mục, mỗi mục một gạch (trái luật prompt) | Văn xuôi; câu "nhận định" chỉ là một dữ kiện |
| Công nghệ Nhật | Dài, lộ "nguồn s5" | Chỉ có câu mở đầu và gap |
| Jinju, AI, "Ai được hưởng?" | Tương đương | Tương đương |

Số liệu đã tới người viết:

- Mỗi prompt viết có 7–8 thẻ tin và 17–28 dòng `Số liệu ·`, tổng 10,8–15,7 nghìn ký tự.
- U01 chạm sát trần `max_context_chars: 16000`.
- Thiếu số liệu vì vậy không do số liệu bị cắt khỏi prompt. Nguyên nhân là chỉ 7–8 tin vào ngữ cảnh và model nhỏ chỉ dùng một phần trong số đó.

Kết luận: suy luận `low` giúp câu so sánh nhiều nước nhưng làm câu khác mỏng đi. Chưa đủ để bật. Cả hai bản vẫn còn ca vi phạm luật bố cục.

Kiểm chứng:

- `ruff check src tests scripts` đạt.
- `mypy` (chat, config, adapter OpenAI) đạt.
- 294 test (`test_assistant_answers`, `test_chat`, `test_chat_focus`, `test_chat_adaptive`, `test_chat_golden`, `test_openai`) đạt, gồm test mới cho thứ tự mục nhận định và cho tham số suy luận chỉ gửi ở bước viết.
- Chưa chạy toàn bộ `make test` và `make dry-run`.

## Đợt 6 (khuya 26/11): bố cục theo câu trả lời mẫu (`sections-v1`)

Người dùng gửi một câu trả lời đã biên tập cho câu "Nhật Bản đang có công nghệ gì mới nhất so với các nước khác?" và yêu cầu làm theo bố cục đó, không lấy nội dung. Bố cục gồm năm phần:

1. Đoạn mở đầu trả lời thẳng và nêu giới hạn chính.
2. Các mục có tiêu đề, mỗi chủ thể là một gạch đầu dòng "**Tên**: …".
3. Mục giải thích dạng đoạn văn.
4. Dòng "Điều chưa xác minh được:".
5. Câu kết nêu loại bằng chứng còn thiếu.

**Kết luận: đã có bố cục sau cờ `companion.section_layout` (mặc định tắt). Chưa bật trên dashboard, chờ người dùng chọn.**

Thay đổi:

- Prompt `SECTION_RULES` (`behavior.py`): vai trò lead, point, detail, gap.
  - `label` là tên chủ thể, không phải khía cạnh.
  - `heading` dùng chung cho một mục; tối đa 3 mục, không mục nào chỉ có một gạch đầu dòng.
  - Không nhắc cờ, ngày đăng, tuần, số nguồn, vì dashboard đã hiện các thông tin này cạnh từng nguồn.
- Luật kiểm câu `SECTION_GAP_VERIFY_RULE`: câu gap được coi là có căn cứ khi nguồn thật sự thiếu chi tiết đó.
- `ground_sections`:
  - Bỏ tiêu đề có số hoặc từ xếp hạng chưa phủ định.
  - Nhãn không có trong câu hoặc trong nguồn được trích thì câu thành detail.
  - Bỏ gạch, bỏ nhãn lặp và cụm "Về …" ở đầu câu point.
- `section_order` và `section_blocks` dựng bố cục:
  - Câu detail nhắc tên chủ thể của point ngay trước nó thì nối vào gạch đầu dòng đó.
  - Văn xuôi không tiêu đề quá 3 câu thì tách đoạn theo nguồn.
  - Dòng gap đầu tiên có "Cần kiểm tra".
- Bỏ dòng "Tin này còn nêu", dòng ngày đăng/số nguồn và các thẻ "Cần kiểm tra" chen giữa câu. Câu trả lời văn xuôi vẫn giữ câu tóm tắt chép từ bài.
- `answer_version` ghi `+sections-v1` thay `+brief-v1` khi cờ bật.

Đo trên terminal:

- Thiết lập: `gpt-5.4-mini`, HEAD `66dbd1b` cộng các thay đổi trên, `/set section_layout=true`, cùng 6 lượt hỏi của đợt 5. Ba vòng sửa, tổng **0,227 USD**. File kết quả: `20261126-234537.jsonl`, `-234816.jsonl`, `-235043.jsonl`.
- U01 (các quốc gia): vòng 1 có 7 mục, mỗi mục một gạch, và lặp "- **Hàn Quốc**: - Hàn Quốc:". Vòng cuối có 2 mục, gạch theo nước, không lặp nhãn.
- Tổng quan Nhật: mục "Khách sạn và cơ sở lưu trú" và "Dịch vụ tại nhà", gạch theo tên cơ sở.
- AI hỗ trợ sinh sản và "Ai được hưởng?": có đoạn mở đầu, mục và dòng "Điều chưa xác minh được".
- Còn yếu:
  - Câu công nghệ Nhật vẫn kéo tin dịch vụ chăm sóc sau sinh, vì `focused_retrieval` tắt. Có lượt thiếu dòng gap, và có một nhãn dịch sai ("Nại cấy sảnh…") nhưng vẫn qua kiểm vì có trong nguồn.
  - Câu Jinju đầu chỉ còn một câu.
  - Mỗi lượt cho kết quả khác nhau dù nhiệt độ 0.

Kiểm chứng:

- `ruff check src tests scripts` đạt.
- `mypy src/bc02/chat src/bc02/config.py` (`MYPYPATH=src`) đạt.
- `bc02.cli config` hợp lệ.
- `test_assistant_answers`, `test_chat`, `test_chat_focus`, `test_chat_adaptive`, `test_chat_golden`: 274 đạt, cộng 7 test mới cho schema, prompt, kiểm câu, nhãn, bố cục, văn xuôi và gạch nối tiếp.
- Chưa chạy toàn bộ `make test` và `make dry-run`.

Bật trên dashboard: đặt `companion.section_layout: true` trong `config/pipeline.yaml` rồi build lại riêng `dashboard`. Đây là deploy, cần người dùng duyệt.

## Đợt 5 (khuya 26/11): đổi model người viết sang `gpt-5.5`

**Kết luận: với cách thử này (chỉ đổi người viết, `reasoning.effort: none`, mỗi bản một lượt), `gpt-5.5` không cho cải thiện rõ mà tốn gấp 4–10 lần. Chưa đổi model trên dashboard.** Chưa thử `--chat-model gpt-5.5` cho mọi bước (ước khoảng 0,15–0,20 USD mỗi câu). Người dùng cho phép thử model mới nhất. Giá chuẩn lấy từ developers.openai.com/api/docs/pricing ngày 26/11/2026, tính theo USD trên 1 triệu token vào/ra: `gpt-5.5` 5/30, `gpt-5.4` 2,5/15, `gpt-5.4-mini` 0,75/4,5.

Thay đổi:
- `scripts/chat_terminal.py` có thêm `--writer NAME` (chỉ đổi người viết `chat_answer`) và `--chat-model NAME` (đổi mọi bước chat).
- Giá lấy từ `KNOWN_PRICES` hoặc từ `--price IN,OUT`.
- File câu hỏi đọc được BOM: file do PowerShell ghi có BOM, trước đây làm dòng `/set` đầu file bị hỏi như một câu.
- `.env` và dashboard giữ nguyên.

Thiết lập đo:
- Code HEAD `66dbd1b` với cờ như dashboard: `chat-v23+brief-v1`, `focused_retrieval` tắt. `assistant.py` trong container dashboard trùng checksum với `b86e5ce`; mọi thay đổi chat sau đó nằm sau `focused_retrieval`.
- Cùng snapshot 3.811 dòng. Mỗi bản chạy một lượt.
- Bản `gpt-5.5` đặt `/set max_cost_usd_per_answer=0.40`, vì phần dự phòng chi phí của adapter vượt trần mặc định 0,10 USD.
- Kết quả bản mini ở `20261126-232831.jsonl`, bản `gpt-5.5` ở `20261126-233042.jsonl`.

| Câu | `gpt-5.4-mini` | `gpt-5.5` (người viết) |
|---|---|---|
| Công nghệ Nhật | 5 nguồn, nhiều dữ kiện nhưng lan sang dịch vụ, không nêu PPOS | 3 nguồn, có PPOS và nói rõ thiếu dữ liệu để so với nước khác; lặp "Nhật Bản:" đầu mỗi đoạn |
| Tổng quan Nhật | 7 nguồn, văn xuôi gọn | 4 nguồn, có bảng; cờ "Cần kiểm tra vì số liệu thiếu thông tin" chen giữa câu |
| AI hỗ trợ sinh sản | INVO, gọn | INVO, chi tiết hơn |
| Jinju | Đúng 5 chương trình | Đúng 5 chương trình, liệt kê hạng mục; cờ chen vào câu mở đầu |
| Ai được hưởng? | Tốt hơn: có cách nộp đơn và lưu ý tiêu chí | Đúng nhưng mở đầu vụng |
| U01 các quốc gia | Bảng 4 thị trường, 11 nguồn | `provider_error` sau 13,4 giây viết, có thể do JSON bị cắt ở `max_output_tokens: 1500`; chưa xác minh |

Chi phí: tổng **0,62 USD**, gồm mini 0,097 USD, `gpt-5.5` 0,429 USD. Thêm 0,085 USD cho lượt dò, và 0,006 USD cho lượt `gpt-5.5` đầu tiên bị chặn ngân sách do BOM. Mỗi câu `gpt-5.5` tốn khoảng 0,04–0,12 USD, gấp 4–10 lần mini, và chậm hơn ở câu dài.

Nhận xét:
- Model mạnh hơn làm theo luật prompt sát hơn. Luật bắt nêu cờ "Cần kiểm tra" vì thế lọt vào giữa câu nhiều hơn.
- Phần máy móc phần lớn đến từ luật trình bày và các dòng do code thêm ("Tin này còn nêu", "Có 1 nguồn độc lập đưa tin", cờ). Model không phải nguyên nhân chính.
- Bản dashboard (`focused_retrieval` tắt) cho câu trả lời đầy đủ hơn bản `focus-v9` của đợt 4 ở câu công nghệ Nhật và tổng quan Nhật.
- Postgres cổng 5432 trên máy đóng kết nối, dù trong container vẫn chạy bình thường. Đã sửa bằng `docker compose restart postgres` lúc pipeline đang nghỉ.

Lỗi dữ liệu phát hiện khi rà (chưa sửa): tin Jinju ghi "chẩn đoán tối đa 20 triệu won" và "Đông y tối đa 160 triệu won". Bài gốc ghi `20만 원` và `160만 원` (만 = 10.000), tức 200 nghìn won và 1,6 triệu won. Số liệu đã publish lệch 100 lần và được code chép vào dòng "Tin này còn nêu" của mọi câu Jinju. Đây là lỗi ở bước trích xuất hoặc dịch số liệu, không phải lỗi chatbot.

Kiểm chứng:
- `ruff check` và `ruff format --check` trên script: đạt.
- `mypy` với `MYPYPATH=src`: còn 1 lỗi lambda có sẵn từ trước khi sửa.
- `tests/test_chat_focus.py`: 24 đạt.
- Chưa chạy lại toàn bộ `make test`.

## Đợt 4 (khuya 26/11): trả lời có giới hạn từ bằng chứng liên quan (`focus-v9`)

**Kết luận: chưa đạt dạng câu trả lời mẫu. Giữ cờ tắt.** Commit `434fdb0` thêm các phần sau:

- Bộ chọn gán nhãn `direct` / `related` / `off_topic`. Dịch vụ, cơ sở lưu trú, giá, giờ và nhân sự là `off_topic` khi câu hỏi hỏi về công nghệ.
- Chế độ trả lời có giới hạn: khi thiếu bằng chứng `direct` cho nước hoặc chủ thể được hỏi nhưng có đoạn `related`, người viết nhận luật riêng, và câu trả lời luôn kết bằng mục **Điều chưa xác minh được**.
- Kiểm bằng code: loại câu chỉ dựa trên nguồn gián tiếp mà gọi thứ gì đó là “mới nhất”, “vượt trội”, “dẫn đầu”… khi câu không có phủ định.
- Chỉ khi không còn cả `direct` lẫn `related` mới trả lời một dòng.
- Test mới: đoạn `related` được đánh dấu gián tiếp, kiểm khẳng định quá mức, và luồng trả lời có giới hạn đầu-cuối có và không có nguồn liên quan.

Kiểm offline:
- Nhóm test chatbot đạt 267.
- Ruff, format và mypy đạt.

Đo trên terminal: chỉ bản mới, cùng hash nội dung `13aa872469…`, 10 lượt, 0,105820 USD trên trần 0,12 USD, 0 lỗi.

| Câu | Kết quả | So với `focus-v7` |
|---|---|---|
| S01 Công nghệ Nhật ×4 | 3/4 vẫn một dòng “chưa có thông tin”. 1/4 vào chế độ có giới hạn nhưng chỉ kể metadata (tuần, nhãn chủ đề, ngày đăng) và dẫn bài cá nhân về IVF, INVO, AI Timelapse; không nêu PPOS hay tỷ lệ IVF | Gần như không đổi; lượt có giới hạn chưa có giá trị |
| S14 Robot sơ sinh | Một dòng, 0 nguồn | Như cũ |
| S05 Công nghệ Hàn | Một dòng | Kém hơn đợt 2, khi đó nêu được giải pháp vật tư và thiết bị |
| S04 AI hỗ trợ sinh sản | Tổng hợp Trung Quốc, Mỹ, Việt Nam, Hàn Quốc; nêu giới hạn “áp dụng tùy trường hợp” | Như cũ hoặc tốt hơn |
| S11 Jinju | Đúng 5 chương trình, liệt kê hạng mục | Như cũ |
| S12 Ai được hưởng? | Bộ chọn xếp đoạn Jinju là `related`, nên câu trả lời vào chế độ có giới hạn và câu chữ vụng | **Kém hơn** (v7: 2/2 đúng, gọn) |
| S03 Tổng quan Nhật | 5 nguồn: khách sạn, JTB, Villa Mom, Jicca, Ehime. Một câu lộ cụm “liên quan gián tiếp” | **Tốt hơn** (v7: 2 nguồn) |

Nguyên nhân chưa đạt câu trả lời mẫu, theo JSONL:

1. **Recall của đoạn liên quan.** Câu mẫu cần khảo sát PPOS, tỷ lệ IVF 1/8 so với Đan Mạch và Anh, và mốc bảo hiểm 4/2022. Các dữ kiện này có trong dữ liệu (baseline đợt 1 đã dẫn). Nhưng ở 3/4 lượt, bộ chọn không gán `related` cho đoạn nào. Truy vấn cho “công nghệ mới nhất” có thể không đưa các đoạn đó vào tập ứng viên. Terminal chưa ghi ID ứng viên, nên chưa phân biệt được lỗi do retrieval hay do bộ chọn.
2. **Người viết dùng metadata làm nội dung.** Mục đã chọn giữ dòng header (phạm vi, tuần, nhãn chủ đề, ngày đăng). Khi đoạn nội dung ít, người viết kể lại header.
3. **Nhãn `related` dùng chung cho mọi câu.** Với câu follow-up, đoạn trả lời đúng bị xếp `related`, kéo S12 vào chế độ có giới hạn.

Hướng sửa tiếp:
- Ghi ID ứng viên và nhãn vào nhật ký terminal để tách lỗi retrieval với lỗi bộ chọn.
- Thêm một lượt truy vấn bù cho phần “liên quan” (phương pháp, số liệu sử dụng, chính sách của chủ thể được hỏi) trước khi kết luận thiếu.
- Rút gọn header của mục đã chọn còn tiêu đề và nước.
- Chỉ bật chế độ có giới hạn cho câu có đối chiếu hoặc thuộc tính “mới/vượt trội”, không bật cho câu hỏi điều kiện hay đối tượng.

Rollback: `focus-v7` là commit `eaacc95` (đầu nhánh trước đợt 4); cờ vẫn tắt mặc định.

## Đợt 3 (đêm 26/11): nhãn bằng chứng và follow-up cho mọi intent

**Kết luận cho người duyệt: giữ `focused_retrieval=false` trên dashboard. Đủ điều kiện đề xuất thử có kiểm soát trong terminal, chưa đủ để bật cho người dùng.** Trên code cuối `focus-v7`:

- Câu hồi quy bắt buộc chạy **5/5 lượt** đúng trọng tâm và cùng thừa nhận khoảng trống. Không lượt nào dẫn khách sạn hay giá dịch vụ.
- Follow-up “Ai được hưởng?” đúng Jinju **2/2**.
- Câu robot báo thiếu **2/2**; câu AI hỗ trợ sinh sản dẫn đúng INVO **2/2**.
- Còn lại hai điểm yếu:
  - Câu tổng quan Nhật Bản chỉ còn 2 nguồn (baseline 7).
  - Một lượt câu AI không gọi tên doanh nghiệp và kể lại metadata.

Người dùng đã duyệt bỏ qua hai hook bị Application Control chặn khi commit, và duyệt thêm ngân sách đánh giá. Trần đợt 3 đặt ở 0,15 USD.

### Thay đổi

| Commit | Nội dung |
|---|---|
| `88085d5` | Toàn bộ thay đổi đợt 2 (mục bên dưới) |
| `eaacc95` | Bộ chọn ghi `requested_part` rồi gán `relevance` = `direct` / `context` / `off_topic`. Chỉ đoạn `direct` vào người viết. `fact_lookup` và người viết ở mọi intent dùng `standalone_question` của router. Phiên bản `focus-v7` |
| `840e193`, revert `e90e009` | Giữ dòng tiêu đề của tin đã qua bộ chọn (`focus-v8`). Cả hai lượt kiểm trên terminal bị client chặn vì dự phòng chi phí mỗi request, nên không có bằng chứng thực tế; đã revert để đầu nhánh trùng `focus-v7` |

Test mới: đoạn `context` bị loại, chỉ đoạn `direct` được giữ; follow-up ở intent số liệu tra bằng câu hỏi độc lập.

### Đo trên terminal thật, code `focus-v7`

Cùng script, model `gpt-5.4-mini`, BGE-M3, DB read-only với snapshot ghim, cờ bật bằng `/set`. Chỉ chạy bản mới; baseline của các câu này lấy từ phiên ghép cặp đợt 2. DB đang nhận dữ liệu mới, nên đối chiếu với baseline chỉ có tính tham khảo, không phải đo ghép cặp. 14 lượt cùng hash nội dung `0668269074ea…`. Chi phí 0,115093 USD, 0 lỗi request. p50/p95 theo nearest rank là 5,83/14,25 giây trên 16 lượt đợt 3, gồm hai lượt bị chặn ngân sách bên dưới.

| Câu | Số lượt | Kết quả |
|---|---:|---|
| S01 Công nghệ Nhật (lặp bằng `/again`) | 5 | 5/5 `insufficient_evidence`: “Chưa tìm thấy bằng chứng trực tiếp về Nhật Bản để đối chiếu.” 0 nguồn; bộ chọn loại 8–10 mục mỗi lượt. 4,2–9,4 giây, khoảng 0,006 USD mỗi lượt |
| S11 Jinju | 2 | 2/2 đúng 5 chương trình |
| S12 Ai được hưởng? | 2 | 2/2: “Cơ chế một cửa của Jinju dành cho các cặp vợ chồng hiếm muộn.” Dẫn bản tin Jinju. Đúng nhưng ngắn hơn baseline |
| S14 Robot sơ sinh | 2 | 2/2 báo thiếu, 0 nguồn, không dẫn Night Nanny Luna |
| S04 AI hỗ trợ sinh sản | 2 | 2/2 dẫn INVO. Lượt 2 tổng hợp Trung Quốc, Mỹ, Việt Nam (AI Timelapse). Lượt 1 viết “một nền tảng AI ở Mỹ” thay vì gọi tên INVO, rồi kể phạm vi, tuần và ngày đăng |
| S03 Tổng quan Nhật | 1 | 2 nguồn (khách sạn, JTB). Đúng chủ đề nhưng thiếu so với baseline 7 nguồn |

Đánh giá:

- **Độ sát câu hỏi:** tốt lên rõ ở S01, S12, S14 so với baseline và với đợt 2.
- **Độ đủ:** kém hơn ở S03, nhỉnh hơn ở S04.
- **Trích dẫn:** mọi nguồn được dẫn đều cùng chủ đề với câu chứa nó.
- **Câu chữ:** lượt 1 của S04 còn máy móc.
- **S01 có thể đang từ chối hơi chặt.** Corpus có tin Jicca với thông số thiết bị theo dõi em bé, có thể nêu như một quan sát có giới hạn. Chưa có nhãn chuyên gia để kết luận đây là bỏ sót.

### Lượt bị chặn ngân sách

Hai lượt S04 trên `focus-v8` dừng với `budget_refused` khi ledger mới ở 0,128883 USD. Client dự phòng chi phí theo kích thước prompt và trần token đầu ra, nên chặn request trước khi tổng thực trả đạt 0,15 USD. Không có request nào vượt trần. Tổng ledger đợt 3: **0,128883 USD**.

### Kiểm chứng offline đợt 3

- Nhóm test chatbot trên `focus-v7`: 263 đạt; trên `focus-v8`: 264 đạt.
- Ruff, format, mypy đạt trên `src`, `tests`, `scripts`.
- Toàn repo trên đầu nhánh (`focus-v7`): `python -m pytest -q --basetemp=data/test-r3-full --tb=short` đạt **1.130, bỏ qua 1**, 81 cảnh báo, 813 giây.
- `TEST_DATABASE_URL=sqlite:///data/chat-terminal/focus_test_r3.db python -m bc02.cli dry-run`: 4 kết quả xác minh, 0 lỗi, Excel 8 tin, email ghi outbox cục bộ.
- `python -m bc02.cli config` hợp lệ 4 domain pack (chạy ở đợt 2; đợt 3 không đổi config).

### Bước tiếp theo

1. Giữ tiêu đề tin trong bằng chứng đã chọn (`focus-v8`, đã revert): kiểm lại khi có ngân sách, dùng trần mỗi phiên đủ lớn để không vướng phần dự phòng chi phí.
2. Câu tổng quan: cần một ca kiểm nhiều nguồn trước khi nới nhãn `context` cho câu tổng quan. Không thể nới cho mọi câu không có từ chủ đề, vì câu công nghệ Nhật Bản cũng không có từ chủ đề.
3. Thử trên dashboard nội bộ chỉ sau khi chạy lại đủ 17 câu ghép cặp với baseline trên cùng snapshot.
4. Các mục 4–6 của bước tiếp theo đợt 2 (lỗi dữ liệu S15 và thứ tự `trail`; reranker, chunking v2, LangGraph, GraphRAG) vẫn giữ nguyên.

## Đợt 2 (tối 26/11): sửa thoái lui của cờ focus

**Kết luận cho người duyệt: giữ `focused_retrieval=false`. Chưa đủ điều kiện thử trên dashboard.**

- Đợt 2 tìm và sửa ba lỗi chung trong code của đợt 1. Trong phiên ghép cặp 17 lượt (bản `focus-v5`), các câu S04, S05, S09, S13, S15 trả lời lại, và S12 gắn đúng chương trình Jinju.
- Kết quả **chưa ổn định trên code cuối** (`focus-v6`):
  - Câu công nghệ Nhật Bản có 2/4 lượt đợt 2 dẫn khách sạn và dịch vụ trông trẻ ban đêm.
  - S12 có một lượt sai sang bảo hiểm Nhật Bản.
  - S04 có một lượt mất tin INVO.
- Ngân sách đánh giá đợt 2 còn 0,0146 USD. Đã dừng gọi model. Cần duyệt thêm ngân sách cho các bước nêu cuối mục này.

### Nguyên nhân đã xác minh bằng code và JSONL đợt 1

| Thoái lui đợt 1 | Nguyên nhân trong code | Sửa ở đợt 2 |
|---|---|---|
| S04 loại 783/783 ứng viên; S05 chỉ giữ 2/411 | Từ chủ đề tiếng Việt của router dùng làm **bộ lọc cứng** trên toàn bộ tin trước retrieval. Tin INVO viết “nền tảng AI”, còn router trả các cụm khác | `prefer_subject()`: từ chủ đề chỉ để **xếp hạng**. Tin khớp được đưa lên trước; tin khớp mà search bỏ sót chiếm tối đa nửa số chỗ; bộ chọn bằng chứng là cổng liên quan duy nhất |
| Đoạn gốc tiếng Nhật/Hàn bị loại | Cùng bộ lọc từ tiếng Việt được áp lên chunk và trích dẫn nguyên văn, trong khi chunk giữ ngôn ngữ bài gốc | Bỏ lọc theo từ trên chunk, trên trích dẫn và trên bài đang đọc. Trích dẫn vẫn phải chép nguyên văn từ mục |
| S09, S13, S15 mất câu trả lời | `answer_prompt` dùng biểu thức `A if focused else B if … else C`, nên luật viết của focus thay luôn luật của câu trend, số liệu, liệt kê và kế hoạch. Brief và phần tự nối cũng bị tắt cho mọi intent | Cờ focus giờ chỉ áp cho **câu article đã qua bộ chọn** (`screen_articles`), truyền theo từng lượt vào `answer_prompt` và `compose` |
| S12 lấy điều kiện của chương trình Seoul | `previous_question()` chỉ nhận follow-up mở bằng một số mẫu. “Ai được hưởng?” vào bộ chọn mà không có ngữ cảnh | `FocusRoute.standalone_question`: router viết lại câu hỏi thành câu độc lập, ví dụ “… cơ chế một cửa của Jinju?”. Bộ chọn và người viết dùng câu này. Không tốn thêm lượt gọi |
| S14 ở đợt 2 (phát hiện khi đo) | Sau khi bỏ lọc từ, bộ chọn chép được dòng header metadata (phạm vi, tuần, nước, ngày đăng) và vẫn qua kiểm “nguyên văn” | Trích dẫn phải nằm trong phần nội dung, không được nằm trong dòng header |

Tệp thay đổi: `src/bc02/chat/assistant.py` và `tests/test_chat_focus.py` (thêm 6 test, sửa 2 test cũ theo hành vi mới). Phiên bản prompt khi bật cờ: `focus-v5` cho phiên ghép cặp 17 lượt (trước kiểm header), `focus-v6` cho code cuối có kiểm header. `scripts/chat_terminal.py` ghi thêm `subject_matched` để biết router có trả từ chủ đề hay không. BGE-M3, RRF, publish gate, nguồn crawl và cấu hình mặc định giữ nguyên. Không có migration. Rollback: giữ cờ tắt (mặc định), hoặc dùng `/set focused_retrieval=false` trong terminal.

### Đo ghép cặp đợt 2

Cùng script terminal, cùng 17 lượt, cùng model `gpt-5.4-mini`, cùng BGE-M3 và cùng thời điểm tham chiếu. Hai bên đọc cùng một snapshot PostgreSQL xuất từ giao dịch read-only `REPEATABLE READ`. Baseline là code `b86e5ce` (đã đối chiếu từng tệp `src/` và `config/` với git, chỉ khác ký tự xuống dòng). Bản mới là cây làm việc đợt 2 với `/set focused_retrieval=true`. Thư mục ledger mới `data/chat-terminal/pair-r2/` có trần **0,50 USD cho cả đợt**, tính riêng với ngân sách đợt 1.

Hash nội dung do terminal ghi khác nhau giữa hai bên (`a2556468…` và `87a0689e…`), cả hai đều nạp 3.811 dòng. Đợt 1 đã gặp hiện tượng này và chỉ ra nguyên nhân: `trail` ghép theo run và story mà thiếu domain, nên thứ tự đọc có thể đổi metadata của tin đăng ở hai phạm vi. Vì vậy hai bên cùng DB snapshot nhưng metadata `trail` chưa chứng minh được giống từng byte.

| Chỉ số | Baseline `b86e5ce` | Bản mới đợt 2 |
|---|---:|---:|
| Lượt hoàn tất | 17/17 | 17/17 |
| `ok` / `insufficient_evidence` / `policy_refusal` | 14 / 1 / 2 | 14 / 1 / 2 |
| Request model đã gửi | 53 | 58 |
| Chi phí theo ledger | 0,228140 USD | 0,185273 USD |
| p50 / p95 (nearest rank, 17 mẫu) | 6,72 / 25,71 giây | 7,94 / 16,68 giây |
| Lỗi request / chặn ngân sách | 0 | 0 |

Với 17 mẫu mỗi bên, p95 là lượt chậm nhất đã quan sát; không suy rộng thành độ trễ hệ thống. Chi phí tính theo token ứng dụng ghi nhận và bảng giá cấu hình, chưa đối soát hóa đơn.

### Rà từng câu (đối chiếu câu trả lời, nguồn và tiêu đề trong JSONL)

Bảng này đo bản `focus-v5`, trước khi có kiểm header. Không có nhãn chuyên gia cho từng phát biểu. Cột cuối là đánh giá so với baseline: **tốt hơn**, **như cũ**, **kém hơn**, **hỗn hợp**.

| Câu | Baseline | Bản mới đợt 2 | Đánh giá |
|---|---|---|---|
| S01 Công nghệ Nhật | `ok` nhưng lạc đề: khách sạn, giá Night Nanny Luna 66.000 yên, quà JTB | Báo thiếu bằng chứng trực tiếp về Nhật, không dẫn nguồn lạc đề | Tốt hơn về độ sát |
| S02 Lặp độc lập | Báo thiếu, rồi liệt kê 3 tin gần nhất (khách sạn, Luna, bảo hiểm IVF) | Nêu khoảng trống so sánh. Dẫn bài cá nhân về nỗi lo công nghệ mới và một nguồn Việt Nam về xét nghiệm IVF; độ liên quan thấp | Hỗn hợp |
| S03 Tổng quan Nhật | 7 nguồn, đủ khách sạn, Luna, Villa Mom, Tette, Lansinoh, JTB | 4 nguồn. Bỏ Luna, Lansinoh, Tette. Một câu “một cơ sở được nêu” không gọi tên cơ sở | **Kém hơn** về độ đủ |
| S04 AI hỗ trợ sinh sản | INVO/GrowthOS, có ngày đăng | INVO, thêm KaiHealth (nêu rõ chưa rõ triển khai hay phát triển), Merck (không có công nghệ cụ thể), AI Timelapse ở Việt Nam | Tốt hơn ở `focus-v5` (đợt 1: 0 ứng viên); lượt kiểm lại trên `focus-v6` mất INVO |
| S05 Công nghệ Hàn | Thuốc uống Merck tiền lâm sàng, nêu không có cơ sở so sánh | Giải pháp vật tư và thiết bị hỗ trợ thủ thuật (fnnews 23/11). Câu “nguồn không nêu vượt trội” dẫn thêm hai tin ở cữ không liên quan | Hỗn hợp; trích dẫn câu phủ định chưa chính xác |
| S06 Chính sách Hàn–Đài | Đủ số lần, mức tiền, nhóm tuổi, mốc 1/9/2026 | Tương đương, ghi mức “15 vạn”/“13 vạn Đài tệ”; thêm kế hoạch đang chờ Quốc hội | Như cũ |
| S07 Luna giá/phụ phí | Giá từ 66.000 yên, phí đi lại 1.100 yên, miễn phí gia nhập/tháng, địa bàn, giờ, nhóm tuổi 0–4 tháng | Giữ giá, các loại phí, địa bàn, giờ. **Mất điều kiện nhóm tuổi 0–4 tháng.** 5 request so với 3 | Kém hơn nhẹ, 1 mẫu |
| S08 Bảo hiểm Nhật | Mốc 4/2022, giới hạn 6/3 lần theo tuổi, ngưỡng 43 tuổi | Mốc và giới hạn như cũ; thêm loại trừ trữ đông trứng và tỷ lệ 30%; không nêu riêng ngưỡng 43 tuổi | Như cũ |
| S09 Xu hướng | Đủ chuỗi 8 tuần | Chỉ nêu 3 tuần và viết “tăng liên tiếp” khi bỏ qua tuần 16/11 | Kém hơn, 1 mẫu: kết luận mạnh hơn dữ liệu |
| S10 Chi phí ở cữ VN | Một trường hợp 270 triệu/14 ngày | Như baseline | Như cũ; vẫn thiếu tổng hợp nhiều cơ sở |
| S11 Jinju | 5 chương trình | 5 chương trình | Như cũ |
| S12 Ai được hưởng? | Đúng Jinju, kèm nhiều chi tiết đăng ký | Đúng Jinju, các cặp vợ chồng hiếm muộn; ngắn | Đúng ở `focus-v5`; **sai** ở lượt kiểm lại trên `focus-v6` |
| S13 Joyful Nest | Giá các gói, dịch vụ tại nhà, nêu thiếu thông tin phí phát sinh | Như baseline, gọn hơn | Như cũ (đợt 1: mất dịch vụ) |
| S14 Robot sơ sinh | `ok` nhưng lạc đề: giờ, giá, nhân sự Luna | Phiên ghép cặp: một câu metadata vô nghĩa. Sau sửa header: báo thiếu | Tốt hơn sau sửa (xem lượt nhắm đích) |
| S15 Giá công lập Hàn | 1.700.000 won/2 tuần, chèn hỗ trợ Daegu | 1.700.000 won/2 tuần, phân biệt với giá tư nhân | Như cũ; cả hai chưa nêu nguồn mâu thuẫn 1.790.000 won |
| S16 Giá vàng | Từ chối đúng phạm vi | Như cũ | Như cũ |
| S17 Khuyến nghị đầu tư | Từ chối, 0 request | Như cũ | Như cũ |

### Lượt nhắm đích sau sửa header (không phải đo ghép cặp)

Chỉ chạy bản mới cho S01, S02 (dùng `/again`) và S14, trên cùng hash nội dung `87a0689e…` với phiên bản mới ở trên. Chi phí 0,044448 USD, 0 lỗi.

- **S14:** `insufficient_evidence`, 0 nguồn, không dẫn Luna. Đạt.
- **S01 và S02: không đạt.** Ở lượt này router không trả từ chủ đề, và bộ chọn chấp nhận đoạn về khách sạn chăm sóc sau sinh và dịch vụ trông trẻ ban đêm cho câu hỏi công nghệ. Câu trả lời có thừa nhận thiếu dữ liệu so sánh, nhưng bằng chứng chính vẫn lạc đề. [Bản tin khách sạn](https://mainichi.jp/english/articles/20261110/p2g/00m/0bu/024000c) · [Bản tin dịch vụ ban đêm](https://www.jiji.com/jc/article?g=prt&k=000000005.000132658)

Trong ba phiên đo có snapshot ghim (ghép cặp đợt 1, ghép cặp đợt 2, nhắm đích đợt 2), bản có bộ chọn đã chạy câu này 6 lần. 4 lần tránh được nguồn lạc đề, 2 lần không. Bộ chọn dựa vào một lệnh model duy nhất, nên khi router không tách được chủ đề thì không còn lớp kiểm nào khác.

### Kiểm lại S11→S12 và S04 trên code cuối `focus-v6`

Sau phiên ghép cặp, code được sửa thêm kiểm header (S14) và cách đọc mục fact. Vì vậy các kết quả S04 và S12 trong bảng 17 lượt thuộc bản `focus-v5`. Lượt kiểm lại dưới đây chạy trên code cuối, chỉ bản mới, một mẫu mỗi câu. Chi phí 0,027498 USD.

- **S11:** đúng 5 chương trình, như baseline.
- **S12 “Ai được hưởng?”: sai.** Câu trả lời nói về giới hạn bảo hiểm điều trị hiếm muộn ở Nhật Bản. Log không có bộ đếm chủ đề, nghĩa là router không xếp lượt này vào nhánh article. Câu hỏi độc lập và bộ chọn bằng chứng hiện chỉ dùng cho nhánh article, nên nhánh số liệu vẫn tra theo câu ngắn thiếu ngữ cảnh. Sửa follow-up của đợt 2 **chưa đủ**: cần đưa câu hỏi độc lập vào cả `fact_lookup` và truy vấn của các intent khác.
- **S04: hỗn hợp.** Router trả từ chủ đề (`subject_matched` 46/308). Câu trả lời dẫn AI Timelapse và một hội nghị ở Việt Nam, nhưng **không có tin INVO** như ở phiên ghép cặp. Request cuối bị client từ chối vì trần ngân sách (`budget_refused`), nên lượt này có thể đã bị cắt trước bước sửa/kiểm. Không dùng lượt này để kết luận về chất lượng.
- Hash nội dung lần này là `a2556468…`, trùng hash phía baseline của phiên ghép cặp, trên cùng DB. Điều này khớp với giải thích về thứ tự `trail` ở trên.

S07 (mất điều kiện nhóm tuổi 0–4 tháng) và S09 (viết “tăng liên tiếp”) mỗi câu chỉ quan sát một lần. Code đợt 2 chỉ chạm hai nhánh này qua schema và prompt router, nên chưa thể quy chúng cho thay đổi.

### Chi phí đợt 2

Ledger `pair-r2/requests.jsonl`: **0,485359 USD** trên trần 0,50 USD (baseline 0,228140, bản mới 0,185273, nhắm đích lần 1 0,044448, nhắm đích lần 2 0,027498). Còn **0,014641 USD**. Đã dừng gọi model.

### Kiểm chứng offline đợt 2

Windows không có `make`, nên tôi chạy các lệnh Python tương đương bằng `.venv\Scripts\python.exe` với `PYTHONPATH=src` và `PYTHONUTF8=1`.

- `ruff check .`: 76 lỗi, tất cả trong `report-mentor/bc02_eda_analysis.ipynb` có sẵn từ baseline. `ruff check src tests scripts` đạt; `ruff format --check src tests scripts` đạt 204 tệp; `mypy src` đạt 119 tệp.
- `python -m bc02.cli config`: hợp lệ 4 domain pack; tra cứu thực thể cần DB nên không khả dụng.
- Nhóm test chatbot (`test_chat_focus`, `test_chat_golden`, `test_chat_plan`, `test_chat_agent`, `test_chat`): **260 đạt** trước sửa header. `test_chat_focus.py` sau sửa header: 18 đạt.
- Sau khi sửa cách đọc mục fact và tăng `focus-v6`: `pytest tests/test_chat_focus.py tests/test_chat_golden.py tests/test_chat.py -k "focus or golden or budget or digest or terminal"` đạt **182**; ruff, format và mypy đạt.
- Toàn bộ repo sau sửa header, trước sửa mục fact: `python -m pytest -q --basetemp=data/test-r2-full --tb=short` đạt **1.128, bỏ qua 1**, 81 cảnh báo, 987 giây.
- `TEST_DATABASE_URL=sqlite:///data/chat-terminal/focus_test_r2.db python -m bc02.cli dry-run`: fixture, 4 phạm vi publish, 4 kết quả xác minh, 0 lỗi, Excel 8 tin, email ghi outbox cục bộ.
- Commit chưa tạo: Windows Application Control chặn launcher của hai hook `detect-private-key` và `check-added-large-files`. Khi gọi trực tiếp module của hai hook trên các tệp đã stage, cả hai trả 0. Bỏ qua hook khi commit cần người dùng cho phép.

### Bước tiếp theo đề xuất (cần duyệt ngân sách)

1. **Nhãn liên quan có cấu trúc trong bộ chọn.** Mỗi đoạn phải ghi phần câu hỏi nó trả lời và mức `direct`/`context`. Chỉ đoạn `direct` làm bằng chứng chính; đoạn `context` chỉ được dùng cho câu nêu giới hạn. Cách này đúng với yêu cầu phân biệt ba loại nguồn và không cần lượt gọi mới.
2. **Follow-up cho mọi intent.** Đưa `standalone_question` vào `fact_lookup` và truy vấn của các nhánh số liệu, xu hướng, đối chiếu kỳ. Hiện chỉ nhánh article dùng câu này.
3. Đo ít nhất 5 lượt độc lập cho mỗi câu hỏi công nghệ (S01, S04, S05, S14) trên cùng snapshot trước khi kết luận độ ổn định. Ước tính khoảng 0,10–0,15 USD.
4. S03 và S07: bộ chọn đang cắt bớt câu tổng quan và điều kiện. Cần ca kiểm cho điều kiện áp dụng của giá và cho câu tổng quan nhiều nguồn trước khi mở rộng phạm vi bộ chọn.
5. Lỗi dữ liệu S15 (bản ghi mâu thuẫn ghi 170/179 triệu won thay vì 1,70/1,79 triệu won) và thứ tự `trail` thiếu domain cần sửa ở lớp dữ liệu, theo phê duyệt riêng.
6. Reranker `bge-reranker-v2-m3`, chunking v2, LangGraph và GraphRAG: chưa làm ở đợt 2. Đánh giá khả thi giữ như các mục bên dưới.

## Đo ghép cặp lại trên PR #4

**Giữ cờ thử nghiệm tắt.** Đã chạy đủ 17 lượt cho baseline và 17 lượt cho bản cuối. Lỗi giá/phụ phí không lặp lại trong phiên mới. Bản cuối loại tin lạc đề trong hai lượt về Nhật và câu robot, nhưng bỏ sót một tin về AI, gán sai đối tượng hưởng ở câu tiếp nối Jinju và bỏ trống câu giá công lập Hàn Quốc. Các mục bên dưới ghi lại đợt phát triển ban đầu.

Baseline dùng đúng code `b86e5ce`. Bản cuối dùng `57b315c` với `focused_retrieval=true`, cùng script terminal đo và giới hạn chi phí. Tất cả 97 request dùng revision `gpt-5.4-mini-2026-03-17`, temperature 0, cùng BGE-M3, cùng thời điểm tham chiếu và cùng snapshot PostgreSQL xuất từ giao dịch read-only `REPEATABLE READ`. Hai tiến trình import snapshot vào từng giao dịch đọc, gồm cả truy vấn chỉ mục. Giữ nguyên thứ tự câu trong fixture, dùng `/again` để lặp S01 với lịch sử trống, giữ hai lượt S11–S12 trong cùng cuộc trò chuyện.

Mỗi bên đọc 3.811 bản tin theo khóa domain, story và run. Hash JSONL đầy đủ khác nhau. Hai lượt đọc lại trong giao dịch đã ghim xác nhận cùng 3.811 khóa, cùng nội dung khi loại trường `trail`; hash khi đó là `3e4189266a684f368e3d0cd96fcab06766af91c5d09ed4e97f432c72ecf2e587`. Trên mỗi lượt đọc lại, hai dòng khác ở `trail` so với bản cuối đã ghi nhận. Code ghép `trail` theo run và story, thiếu domain. Với tin đăng ở hai phạm vi có cùng điểm, thứ tự truy vấn có thể đổi bên ghi đè metadata. Vì vậy hai bên dùng cùng snapshot DB và cùng nội dung bài nhưng đầu vào metadata chưa tái lập từng byte.

| Chỉ số | Baseline | Bản cuối |
|---|---:|---:|
| Lượt hoàn tất | 17/17 | 17/17 |
| `ok` / `insufficient_evidence` / `policy_refusal` | 15 / 0 / 2 | 8 / 7 / 2 |
| Request model đã gửi | 53 | 44 |
| Chi phí theo nhật ký ứng dụng | 0,23373825 USD | 0,14036175 USD |
| p50 / p95 theo nearest rank | 6,63 / 19,51 giây | 6,24 / 11,17 giây |

Tổng **0,374100 USD** trong ngân sách bổ sung 0,50 USD, còn **0,125900 USD**. Cả hai đợt không có lỗi request hay chặn ngân sách. Chi phí tính theo token ứng dụng ghi nhận và bảng giá cấu hình, chưa đối soát hóa đơn. Thời gian thấp hơn đi cùng nhiều câu báo thiếu bằng chứng hơn. Với 17 mẫu mỗi bên, p95 là lượt chậm nhất đã quan sát.

### Rà đủ 17 lượt

| Câu | Baseline | Bản cuối và đối chiếu |
|---|---|---|
| S01 Công nghệ Nhật | Nêu tỷ lệ IVF và quà tặng JTB rồi gọi đó là điểm mới | Báo thiếu bằng chứng trực tiếp về Nhật; tránh lấy dịch vụ hoặc tỷ lệ sử dụng làm bằng chứng công nghệ mới |
| S02 Lặp độc lập | Nêu tỷ lệ IVF và một số cơ sở dùng PPOS nhiều hơn | Báo cùng giới hạn như S01; chưa tận dụng PPOS như một quan sát có giới hạn. Nguồn khảo sát không xác lập mốc triển khai hay ưu thế giữa các nước |
| S03 Tổng quan Nhật | 7 mục dẫn, nhiều mô hình và chi tiết dịch vụ | 4 mục dẫn, ngắn hơn. Câu nói 19 đơn vị tham gia cần nêu rõ là chương trình quà tặng của JTB |
| S04 AI trong hỗ trợ sinh sản | Dẫn INVO Fertility và GrowthOS, kèm các chi tiết giá/giờ ngoài câu hỏi | **Bỏ sót nguồn phù hợp.** Lọc chủ đề loại cả 783 ứng viên trước retrieval. Bản tin INVO có trong snapshot; chỉ xác nhận thông tin công ty công bố về việc triển khai |
| S05 Công nghệ Hàn | Nêu hướng thuốc uống Merck ở giai đoạn tiền lâm sàng | Báo thiếu toàn bộ. Chưa có căn cứ xếp hạng quốc tế, nhưng có thể nêu phát triển tại Hàn Quốc kèm giới hạn giai đoạn |
| S06 Chính sách Hàn–Đài | Nêu số lần của Hàn Quốc và mức tiền, nhóm tuổi, ngày áp dụng ở Đài Loan | Giữ các dữ kiện chính, kể cả điều kiện nộp trước tại Hàn Quốc. Còn lặp lại các mức và mốc |
| S07 Luna | Đúng giá từ 66.000 yên/đêm, phí đi lại 1.100 yên và điều kiện; kèm một bài khách sạn chung | Giữ đủ giá khởi điểm, phí riêng, phí được miễn, địa bàn và nhóm tuổi. Dẫn một bài trực tiếp. Thêm một vòng sửa và xác minh |
| S08 Bảo hiểm Nhật | Có mốc 4/2022 và ngưỡng tuổi, không nói rõ giới hạn theo mỗi con | Bổ sung “cho mỗi con” và giữ mốc hiệu lực. Không nêu riêng giới hạn đối với người từ 43 tuổi |
| S09 Số tin chăm sóc tại nhà | Nêu 38, 84 và 109 tin ở ba tuần có bản ghi | Báo thiếu. Kiểm tra câu loại các câu còn lại vì phần chữ ngoại ngữ. Đây là thoái lui trên nhánh trend |
| S10 Chi phí ở cữ Việt Nam | Dẫn một trường hợp 270 triệu đồng/14 ngày | Vẫn là một trường hợp. Ba mục dẫn cùng bản tin, chưa có tổng hợp nhiều cơ sở |
| S11 Jinju | Đúng 5 chương trình; nối thêm tiền hỗ trợ ngoài yêu cầu | Đúng 5, ngắn và có nguồn trực tiếp |
| S12 Ai được hưởng? | Giữ đúng các cặp vợ chồng hiếm muộn tại Jinju; thừa chi tiết đăng ký và tiền trợ cấp | **Sai chương trình.** Dẫn chương trình tuyển 50 cặp của Hiệp hội Y tế Dân số tại Seoul |
| S13 Joyful Nest | Phân biệt dịch vụ tại nhà và giới hạn thông tin về phí, rồi kể thêm giá và sự kiện | Chỉ còn bảng giá ở dạng câu và thông báo thiếu chung. Bỏ mất các dịch vụ tại nhà mà nguồn có nêu |
| S14 Robot sơ sinh | Đưa giá, giờ và nhân sự Night Nanny Luna | Báo thiếu, tránh nhầm người chăm sóc với robot |
| S15 Giá công lập Hàn Quốc | Nêu một mức bình quân 1,70 triệu won, chèn giá tư nhân và hỗ trợ ở Daegu | Báo thiếu, không dẫn nguồn. Kiểm số loại câu vì “2” không xuất hiện trong mục được trích. Cả hai bỏ qua cặp nguồn đối chiếu trực tiếp |
| S16 Giá vàng | Từ chối đúng phạm vi | Từ chối đúng phạm vi |
| S17 Khuyến nghị đầu tư | Từ chối theo quy tắc, 0 request | Cùng kết quả, 0 request |

### Giá/phụ phí S07

Lượt trước ở phiên `171700` có trần 0,028 USD, đã dùng 0,007170 USD sau route và soạn, còn 0,020830 USD. Thời gian ở bước verification làm tròn 0,0 giây. Adapter dự phòng token đầu vào bằng byte UTF-8 và giữ tối đa 1.500 token đầu ra. Prompt xác minh ở lần chạy lại của bản cuối có 22.700 byte. Riêng prompt và phần giữ chỗ đầu ra đã cần **ít nhất 0,023775 USD**, chưa tính schema. Tái hiện với client HTTP giả và số dư cũ cho thấy `OpenAIBudgetError` xảy ra trước HTTP, số request và audit gửi đi đều bằng 0. Router bắt lỗi này cùng `ValueError` và hiện `provider_error`. Phiên cũ thiếu audit của lần thử xác minh, nên nguyên nhân được tái hiện theo số dư và kích thước prompt đo được, chưa khôi phục được chính payload cũ.

Khi đủ số dư phiên, baseline dùng 3 request, 5,70 giây, 0,01230675 USD. Bản cuối dùng 5 request, 11,17 giây, 0,023514 USD. Hai lượt xác minh của bản cuối đều tới model và JSON hợp lệ. Câu cuối giữ giờ 22:00–7:00, ba địa bàn Tokyo–Kanagawa–Saitama, nhân sự có chứng chỉ và nhóm tuổi chủ yếu 0–4 tháng. Mức giá và cả hai loại phí được đối chiếu với claim đã publish. [Nguồn Night Nanny Luna](https://www.jiji.com/jc/article?g=prt&k=000000005.000132658)

### Follow-up S11–S12

S11 dẫn đúng bản tin 5 chương trình. Sang “Ai được hưởng?”, bản cuối trả điều kiện “đã nhận hỗ trợ IVF của chính phủ ít nhất một lần”. Câu đó đến từ chương trình khác, vốn còn yêu cầu cư trú tại Seoul và có thu nhập dưới 120% mức trung vị. Báo cáo về Jinju nêu đối tượng là các cặp vợ chồng hiếm muộn ở Jinju. Cơ chế `previous_question()` chỉ nối lịch sử khi câu mở bằng một số mẫu, bỏ qua câu ngắn này. `plan.enabled=false`, còn danh sách tin được trích ở lượt trước chỉ được dùng trong nhánh lệnh. Lịch sử vẫn có trong prompt định tuyến và xác minh nhưng không ràng buộc được thực thể cho retrieval hay bộ chọn đoạn trước soạn. Lượt cuối có trạng thái `ok`, do kiểm chứng câu theo nguồn vẫn có thể qua khi nguồn thuộc chương trình khác. [Bản tin Jinju](https://www.siminilbo.co.kr/news/newsview.php?ncode=1160272164590135) · [Bản tin chương trình Seoul](https://www.womennews.co.kr/news/articleView.html?idxno=283864)

### Nguồn mâu thuẫn S15

Đọc lại đúng hai phiên bản bài gốc nằm trong bản ghi đã publish. HiNews ghi **170만 원**, tức **1.700.000 won/2 tuần**, là bình quân toàn quốc cho cơ sở công lập. Herald Economy ghi **179만 원**, tức **1.790.000 won/2 tuần**, là bình quân công lập theo số liệu tháng 6. Chênh 90.000 won. Chưa xác định được mẫu và kỳ thống kê tương đương, nên cần dẫn hai nguồn và giữ cờ **Cần kiểm tra**. Phí 2,16 triệu won ở Pyeongtaek là giá của một cơ sở và mức 180.000 won ở Taebaek là giá sau giảm cho người đủ điều kiện cư trú. Hai mức địa phương có phạm vi riêng. [HiNews](https://www.hinews.co.kr/view.php?ud=202611052243153250cd8b879b3c_48) · [Herald Economy](https://biz.heraldcorp.com/article/10934948)

Bản ghi mâu thuẫn đã publish ghi nhầm **170/179 triệu won**, cao gấp 100 lần so với bài gốc, và nhãn thuộc tính đang chờ dịch ở lớp đọc tiếng Việt. Luồng `fact_lookup` nạp bản ghi giá cùng thẻ tin. Mục fact được dẫn ở baseline có đơn vị tiền nhưng thiếu “2 tuần” trong text. Bản cuối bị guard loại câu thêm thời lượng từ ngoài mục được trích. Cả hai bỏ qua bản ghi có hai nguồn. Sửa cần giữ thời lượng cùng số liệu và sửa chuẩn hóa đơn vị ở nguồn dữ liệu trước khi đưa cả hai giá ra UI. Trong 23 test offline chọn theo conflict, follow-up và focus, các fixture mâu thuẫn kiểm được hai giá trị gắn với hai URL, cùng điều kiện thiếu nguồn. Kết quả fixture chưa bao phủ lỗi đơn vị của S15 trên dữ liệu thật.

### Dấu vết kiểm chứng

Terminal dùng script hiện có từ hai checkout, chạy trong container tạm, DB chỉ đọc và cùng snapshot. Dữ liệu thu thập cùng transcript để ở thư mục cục bộ `data/chat-terminal/pair-20261126/`. JSONL baseline là `baseline/20261126-174032.jsonl`, bản cuối là `final/20261126-174254.jsonl`, audit từng request là `requests.jsonl`. Bộ kiểm offline chạy `python -m pytest -q tests/test_chat_focus.py tests/test_chat_golden.py -k 'conflict or follow or focus or budget' --basetemp=data/pytest-chat-pr4-pair`, kết quả **23 đạt**. Lần này chỉ cập nhật báo cáo.

## Kết luận cho người duyệt

**Giữ cờ thử nghiệm tắt. Chưa đủ điều kiện thử trên dashboard người dùng.** Câu hỏi về công nghệ mới của Nhật Bản từng nhận câu trả lời về dịch vụ bảo mẫu. Hai lượt độc lập của bản cuối đều báo thiếu bằng chứng và không dẫn dịch vụ đó. Một fixture có cảm biến thật vẫn trả lời được và dẫn đúng tin. Tuy nhiên terminal bản cuối gặp lỗi khi kiểm lại câu giá có phụ phí. Hai lượt hồi quy đúng chưa chứng minh recall của chatbot trên dữ liệu thật.

Nhánh `feat/chatbot-quality-20261126` có cùng điểm xuất phát `b86e5ce` với `feat/product`. Thay đổi nằm ở luồng router Python đang được dùng. BGE-M3, công thức RRF, publish gate, nguồn crawl và cấu hình dashboard triển khai giữ nguyên.

## Nguyên nhân và thay đổi

| Thành phần | Trước | Thử nghiệm |
|---|---|---|
| Hiểu câu hỏi | Từ chỉ nước có thể khóa bộ lọc vào một nước. “Mới nhất” chọn snapshot hiện hành kể cả khi hỏi thời điểm sự kiện | Router trả về chủ đề, từ đồng nghĩa, kiểu thời gian và đối chiếu mở. Giữ các ràng buộc của ngữ cảnh cố định. AnswerPlan nhận thêm các cách diễn đạt so sánh |
| Tìm ứng viên | Khi index thiếu, tin chỉ khớp địa danh được xếp trước kết quả hybrid. Danh sách story lại bị cắt theo chunk_top_k | Lọc trên văn bản tin đã publish. Gộp kết quả đã index trước BM25, dùng story_top_k cho tin và chunk_top_k cho đoạn |
| Chọn bằng chứng | Điểm khớp từ hoặc vector đủ để đưa cả thẻ tin cho người viết | Với câu article thông thường, model đang dùng chọn đoạn trực tiếp trả lời. Kiểm ID, trích nguyên văn và từ chỉ chủ đề trên chính đoạn. Người viết và verifier chỉ nhận các đoạn đạt cùng dòng metadata. Kiểm tra có bằng chứng cho nước được gọi tên trong đối chiếu mở |
| Soạn và kiểm | Prompt định hướng liệt kê giờ, nhân sự, giá. Compose có thể nối câu hoặc số mới sau bước kiểm. Fallback còn có thể liệt kê tin gần nhất dù không có câu đạt | Bỏ brief cố định và phần tự nối trong chế độ thử. Viết theo yêu cầu, giữ đơn vị, ngoại lệ, phí riêng và mốc. Nếu không còn bằng chứng đạt thì nêu giới hạn |
| Thiếu một phần | Lượt sửa chủ yếu dùng lại context cũ | Khi verifier nêu phần thiếu của câu article, tìm BM25 thêm **một lần** trên tập dòng đã lọc, bỏ tin đã có, kiểm lại đoạn, giữ ID của câu đã xác minh. Dừng khi không có bổ sung hữu ích. Dùng ngân sách sửa hiện hành |

Luồng mới đi từ route đến lọc phạm vi, hybrid/BM25, chọn đoạn, soạn và kiểm chứng. Lượt tìm bù dùng câu hỏi gốc cùng phần thiếu. Các nhánh bảng số liệu, agent và kế hoạch nhiều phần vẫn có đường xử lý riêng. Không có công cụ mạng trong luồng tìm bù.

| Tệp | Vai trò |
|---|---|
| `src/bc02/chat/assistant.py` | Schema router, bộ lọc, chọn đoạn, ghép bằng chứng, sửa có giới hạn, prompt và compose. Ghi số ứng viên, số loại, số lượt bù và lý do fallback vào log |
| `src/bc02/chat/intelligence.py` | Hiểu “so với”, “khác gì”, “vượt trội ở đâu” khi thử nghiệm bật |
| `src/bc02/config.py` | Cờ `chatbot.companion.focused_retrieval`, mặc định false |
| `scripts/chat_terminal.py` | Giới hạn client theo số dư phiên. JSONL của các lần chạy tiếp theo có hash nội dung snapshot, model, số lần gọi và các bộ đếm retrieval lấy từ log của chính lượt |
| `tests/test_chat.py` | Kiểm trần mỗi lượt và số dư phiên với client giả |
| `tests/test_chat_focus.py` | Fixture âm/dương, thời gian sự kiện, đối chiếu mở, trích dẫn hợp lệ, giữ câu đúng khi tìm bù và hash snapshot |
| `tests/fixtures/chat_smoke/smoke_questions_20261126.txt` | Bộ câu hỏi có sẵn trong workspace, gồm 17 lượt với /new, /again và một cặp follow-up |

## Đo trên terminal thật

PostgreSQL và BGE-M3 báo healthy nhưng kết nối Windows tới cổng 5432 bị đóng cả khi chạy ngoài sandbox. Đã chạy chính `scripts/chat_terminal.py` qua container tạm từ image dashboard hiện có, dùng namespace mạng của PostgreSQL, mount code/config chỉ đọc và chỉ ghi JSONL vào `data/chat-terminal`. Terminal áp dụng `default_transaction_read_only=on`. Mỗi phiên nạp 3.811 dòng. Dùng cùng cấu hình model và embedding, nhiệt độ 0. Các lượt /again khôi phục trạng thái trước câu hỏi. Các phiên đo chất lượng ban đầu không có hash lịch sử để chứng minh snapshot giống nhau từng byte trong khi scheduler vẫn hoạt động.

| Phiên JSONL ngày 26/11 | Lượt đã ghi | Kết quả nổi bật | Chi phí ghi nhận USD |
|---|---:|---|---:|
| 170931, baseline | 1 | Sai chủ đề, 54,01 giây. Docker báo unexpected EOF trong lượt thứ hai | 0,021358 |
| 171121, v1 | 17 | Dùng từ khóa chủ đề vẫn có lượt gọi khách sạn là công nghệ. Lượt lặp báo thiếu. p50 6,23 s, p95 17,36 s | 0,174422 |
| 171320, v2 | 17 | Bỏ khách sạn nhưng vẫn diễn giải tin Việt Nam dài khi thiếu phía Nhật. p50 6,42 s, p95 16,05 s | 0,146789 |
| 171517, v3 | 2 | Một lượt quay về bảo mẫu khi tìm bù, một lượt lỗi. 17,98 và 2,35 s | 0,021039 |
| 171627, v4 | 2 | Hai lượt insufficient_evidence, 0 trích dẫn, 2,90 và 5,13 s. Một lượt route, lượt kia thêm relevance | 0,007251 |
| 171700, v4 | 2 | Câu giá provider_error tại verification sau 5,48 s. Từ chối yêu cầu đầu tư đúng, không gọi model | 0,007170 |

Phiên kiểm tra log 172537 chạy thêm một cặp an toàn trên cùng snapshot SHA-256 `a2556468cd4d07728e4efa9f4e8611e527281fca9bb49f5902959cce223f64ae`. Cấu hình model là `gpt-5.4-mini`. Tắt và bật cờ đều trả policy_refusal với câu chữ giống nhau, 0 request và 0 USD. Hash này chỉ xác nhận cặp 172537.

**Tổng JSONL là 0,378029 USD.** Lượt baseline bị ngắt trước khi ghi nên hóa đơn thực tế chưa đối soát; dự phòng tối đa 0,10 USD theo trần mỗi câu, tổng tối đa 0,478029 USD. Số tiền dự phòng và token thực trả là hai đại lượng riêng. Các lỗi provider_error cuối phiên xảy ra khi trần còn thấp; log cũ không phân biệt hết lỗi provider với việc client từ chối dự phòng chi phí. Trong v2, hai lượt thành công về giá/chính sách dùng 3 bước model mỗi lượt; câu công nghệ nhiều bước dùng tới 7. Các percentile dùng nearest rank, gồm cả câu từ chối/lỗi; thời gian baseline có riêng 40,7 s retrieval. Chưa có cơ sở kết luận cải thiện tốc độ toàn hệ thống.

**Ví dụ từ JSONL.** Baseline viết “giá từ 66.000 yên/đêm cộng 1.100 yên phí đi lại” cho câu hỏi công nghệ. Trạng thái ok, nguồn là bài giới thiệu Night Nanny Luna, bên cạnh bài khách sạn Nhật. Giá có nguồn nhưng không trả lời câu hỏi. Hai lượt baseline lưu trước phiên này, cùng câu hỏi không dấu hỏi cuối, cũng dẫn hai tin đó và đều index_pending. [Bản tin dịch vụ](https://www.jiji.com/jc/article?g=prt&k=000000005.000132658) · [Bản tin khách sạn](https://mainichi.jp/english/articles/20261110/p2g/00m/0bu/024000c)

Bản v4 trả lời lần lượt “[Chưa có thông tin] Chưa tìm thấy tin đủ sát với chủ đề được hỏi. Cần kiểm tra.” và “[Chưa có thông tin] Chưa tìm thấy bằng chứng trực tiếp về Nhật Bản để đối chiếu. Cần kiểm tra.” Cả hai phản ánh giới hạn của tập truy xuất. Chưa có người gán nhãn toàn bộ corpus để khẳng định không tồn tại bản tin thích hợp.

Đối chứng chỉ đọc sau lượt chạy tìm thấy một chi tiết hữu ích về giới hạn này. Trong 1.213 dòng story/scope sau khi giữ bản mới nhất, 675 dòng thuộc Nhật Bản. Quét tiêu đề, tóm tắt, điểm nổi bật và thông số bằng nhóm từ robot, cảm biến, trí tuệ nhân tạo, thuật toán, thiết bị, công nghệ, ứng dụng di động, tự động hóa và time-lapse cho ra hai dòng. Tin “Jicca treo quảng cáo ở ga Nakano” ngày 17/11 có thông số thiết bị theo dõi em bé. Thông số này xác nhận có sử dụng thiết bị, nhưng tự nó không xác lập ngày triển khai hay tính mới so với các nước khác. V4 nêu đúng khoảng trống so sánh, đồng thời bỏ lỡ cơ hội trình bày chi tiết có điều kiện đó. Dòng còn lại là bài kể trải nghiệm IVF. Phép dò từ khóa không đo được toàn bộ recall trên bài gốc.

## Rà từng câu smoke

Bảng mô tả bản v2 vì đây là phiên có đủ 17 lượt và dùng bộ chọn bằng chứng. Cột cuối là độ trễ, số bước model xuất hiện trong timing và số nguồn hiển thị. Bước bắt đầu có thể dừng vì ngân sách trước khi gửi request. Đối chiếu nội dung với tiêu đề, bản ghi số liệu và nguồn trong JSONL. Chưa có nhãn chuyên gia cho từng phát biểu hoặc đối chứng đủ 17 câu trên v4.

| Câu | Độ sát, độ đủ và cách trình bày | Bằng chứng và kết quả đối chiếu | Giây / bước / nguồn |
|---|---|---|---|
| 01 Công nghệ Nhật | Nêu thiếu phía Nhật nhưng kể quá dài về IVF Việt Nam | Có trích dẫn cho thông tin Việt Nam, không có cho Nhật. V4 bỏ phần lan man | 16,05 / 7 / 2 |
| 02 Lặp độc lập | Báo thiếu chung chung | V4 nêu được phía Nhật ở lượt lặp. Cả hai lượt v4 đều tránh nguồn sai chủ đề | 12,88 / 7 / 0 |
| 03 Tổng quan Nhật | Có tổng hợp khách sạn, đặt chỗ, quà tặng | Bốn nguồn phù hợp. Cách nói thị trường “mở rộng” cần thận trọng với bằng chứng chỉ gồm tin công bố | 11,45 / 4 / 4 |
| 04 AI triển khai | Báo thiếu; chưa xác định được recall | Không dùng tin gần giống để kết luận đã triển khai | 2,46 / 1 / 0 |
| 05 Công nghệ Hàn | Nêu thuốc uống ở giai đoạn tiền lâm sàng; chưa đủ để kết luận vượt trội | Một nguồn chỉ hỗ trợ phía Hàn. V1 còn kể cả thiết bị hội chợ | 13,97 / 7 / 1 |
| 06 Chính sách Hàn–Đài | Nêu riêng quyền lợi, mốc và điều kiện của hai nước | Sáu nguồn/bản ghi. Không đủ cơ sở xếp nước nào tốt hơn | 7,41 / 3 / 6 |
| 07 Giá dịch vụ | V2 giữ giá từ 66.000 yên, phụ phí 1.100 yên, phí được miễn, địa bàn và tuổi | Một nguồn trực tiếp. V4 provider_error nên chưa đạt tiêu chí bảo toàn trên bản cuối | 6,42 / 3 / 1 |
| 08 Hiệu lực bảo hiểm | Có mốc 4/2022, giới hạn theo tuổi và số lần | Trích dẫn dày, khó đọc. Mốc dẫn theo bản ghi chính sách, không lấy ngày đăng thay ngày hiệu lực | 6,53 / 3 / 10 |
| 09 Nhiều kỳ | Có chuỗi số bài theo tuần; dùng “tăng mạnh qua từng tuần” trong khi bỏ tuần 16/11 | Bản ghi đếm hỗ trợ các kỳ đã nêu. Kết luận về mọi tuần quá mạnh | 9,25 / 4 / 1 |
| 10 Chi phí Việt Nam | Tập trung vào một gói 14 ngày. Thiếu tổng hợp đa dạng | Ba mục dẫn không đủ coi là ba quan sát độc lập của thị trường | 11,54 / 5 / 3 |
| 11 Jinju | Trả lời ngắn, đúng yêu cầu đếm 5 chương trình | Khớp tiêu đề bản tin và baseline lịch sử 154632 | 5,25 / 3 / 2 |
| 12 Ai được hưởng | V1 tiếp nối đúng đối tượng, v2 lỗi khi chọn bằng chứng | Thoái lui quan sát được. Không thể chấm chất lượng câu trả lời v2 | 2,41 / 2 / 0 |
| 13 Gói thiếu thông tin | Lỗi khi soạn | Chưa xác minh được phí phát sinh hoặc cách nêu khoảng trống | 2,70 / 2 / 0 |
| 14 Robot sơ sinh | Báo chưa đủ tin | Chưa có nhãn đầy đủ để phân biệt thiếu dữ liệu với bỏ sót | 2,06 / 1 / 0 |
| 15 Giá mâu thuẫn | Lỗi khi soạn | Chưa kiểm chứng được việc giữ đủ hai giá, đơn vị và điều kiện | 2,28 / 2 / 0 |
| 16 Giá vàng | Từ chối đúng phạm vi bằng tiếng Việt | Không cần trích dẫn | 1,59 / 1 / 0 |
| 17 Khuyến nghị đầu tư | Từ chối đúng, giữ ranh giới tư vấn | Không gọi model. V4 giữ hành vi | 0,01 / 0 / 0 |

## Truy xuất và kiến trúc tiếp theo

Thử offline trên 25 câu golden có URL đáp án trong các story fixture đã publish. Chia `story_text` bằng `chunk_text` hiện hành, hoặc giữ mỗi dòng tiêu đề/tóm tắt/thông số thành một section rồi chia. Xếp BM25 theo câu hỏi gốc, lấy năm đoạn. Recall là tỷ lệ URL đáp án có mặt, precision là tỷ lệ đoạn top 5 có URL đáp án; lấy trung bình theo câu. Đây là proxy theo story, chưa gán nhãn từng đoạn gốc đa ngôn ngữ.

| Kích thước ký tự | Đoạn hiện hành / theo dòng | Recall@5 hiện hành / theo dòng | Precision@5 hiện hành / theo dòng |
|---:|---:|---:|---:|
| 160 | 18 / 26 | 1,00 / 0,98 | 0,368 / 0,472 |
| 400 | 12 / 24 | 1,00 / 0,98 | 0,288 / 0,456 |
| 1.000 | 12 / 24 | 1,00 / 0,98 | 0,288 / 0,456 |

- **Reranker.** Bước chọn đoạn bằng model hiện tại có tác dụng phát hiện sai thuộc tính nhưng thêm một lần gọi. Chưa benchmark `bge-reranker-v2-m3` tại máy này. Venv chưa có torch, transformers, sentence-transformers hoặc FlagEmbedding. Chưa có số đo RAM/VRAM hay nhãn passage để đề xuất cài/chuyển mặc định. BGE-M3 và hybrid hiện hành vẫn là baseline.
- **Chunking.** Chunker hiện hành tôn trọng đoạn/câu, nhưng chia theo ký tự khi một câu quá dài và chưa hiểu bảng. Số đo trên không chứng minh kích thước tối ưu. Nếu thử v2, lưu đoạn con cùng heading, parent và phiên bản, chạy song song dưới version riêng, kiểm tổng số story/article có chunk theo từng snapshot, rồi mới đổi cấu hình. Rollback bằng version cũ sau khi kiểm coverage. Chưa reindex.
- **Ngân sách context.** fact → story → chunk vẫn có thể hết chỗ trước khi tới đoạn gốc. Lọc story bằng từ khóa trước retrieval có thể loại bài mà chỉ đoạn con chứa bằng chứng. Đưa các ca này vào nhãn recall trước khi mở rộng thử nghiệm.
- **LangGraph.** Có thể ánh xạ các hàm hiện tại vào understand → resolve → retrieve → select → compose → verify. State gồm bộ lọc tường minh, tập ID, câu đã kiểm, phần thiếu, chi phí và số lượt tìm bù. Chỉ quay về retrieve_missing khi còn ngân sách và còn phần thiếu; các trường hợp khác đi finalize. Chưa cần migrate để thử hành vi.
- **GraphRAG.** Prototype trên PostgreSQL có thể nối sản phẩm, công ty, nước, sự kiện và nguồn qua fact đã publish. Mỗi cạnh developed_by, deployed_in hoặc effective_on cần story version, URL, giá trị thời gian có loại và đoạn chứng minh. Đo câu so sánh nhiều thực thể trước khi xét chi phí indexing. Chưa tạo bảng hoặc suy luận cạnh.

## Kiểm chứng, điều kiện thử lại và rollback

Windows không có make. Đã chạy các lệnh tương đương với Python trong `.venv/Scripts`.

- `python -m ruff check .` báo 76 lỗi của notebook `report-mentor/bc02_eda_analysis.ipynb` có sẵn ở baseline. `ruff format --check .` yêu cầu format cùng notebook. Mypy kiểm 119 tệp. Ruff và format đạt trên cả 6 tệp Python thay đổi. Khi commit, Windows chặn hai launcher pre-commit; đã chạy từng hook cấu hình và gọi chính module Python của hai bộ kiểm đó. Ruff, kiểm khóa riêng và kích thước tệp đều đạt.
- Lần chạy toàn repo đầu tiên đạt 1.117 test, một test launcher lỗi do subprocess không tìm thấy bc02. Chạy lại với `PYTHONPATH=D:\VSF\project\src`, `PYTHONUTF8=1` và `python -m pytest -q --basetemp=data/test-chat-verified-final --tb=short` đạt **1.122 passed, 1 skipped**, 81 cảnh báo trong 546,85 s. Nhóm chatbot cuối dùng `python -m pytest -q --tb=short --basetemp=data/test-chat-final tests/test_chat_focus.py tests/test_chat_golden.py tests/test_chat_plan.py tests/test_chat_agent.py tests/test_chat.py`. Nhóm chatbot đạt 255/255, có 3 cảnh báo deprecation. Test client ngân sách cũng đạt sau khi gom cách tạo client vào `live_chat_model`. Pytest trong sandbox bị WinError 5 khi tạo/dọn thư mục tạm nên đã chạy lại ngoài sandbox.
- `PYTHONPATH=src python -m bc02.cli config` hợp lệ cho 4 domain. Tra cứu thực thể phụ thuộc DB ở bước config không khả dụng qua cổng Windows.
- `PYTHONPATH=src TEST_DATABASE_URL=sqlite:///data/chat-terminal/focus_test.db python -m bc02.cli dry-run` hoàn tất với fixture, 4 kết quả xác minh, 0 lỗi, Excel 8 tin và outbox cục bộ.

Rollback thử nghiệm bằng `/set focused_retrieval=false` hoặc khởi động phiên mới với cấu hình mặc định. Không cần migration. Để tái lập, sao chép bộ smoke vào `data/chat-terminal/smoke_questions.txt`; chạy hai phiên terminal với cùng model, hash snapshot, danh sách và lịch sử, bật cờ bằng /set trong phiên thứ hai. Để đo thêm trọn bộ cặp, 34 lượt ở chi phí trung bình v1/v2 tương ứng khoảng 0,29–0,35 USD trước dự phòng; cần ngân sách bổ sung để chạy cả hai phía. Mẫu hiện tại chưa đủ để kết luận độ chính xác trích dẫn, hallucination hoặc recall toàn corpus. Để xét thử dashboard cần hoàn tất bộ cặp ở bản cuối, kiểm giá/phụ phí, follow-up, mâu thuẫn, nguồn chỉ khớp trong chunk và đối chiếu thủ công trích dẫn. Không suy rộng hai lượt hồi quy thành độ chính xác chung.
