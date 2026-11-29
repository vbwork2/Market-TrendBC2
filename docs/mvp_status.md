# Trạng thái MVP

## Vận hành ngày 19/11/2026

- Service `pipeline` (thu thập 2 giờ/lần, xử lý và báo cáo tuần) đã tắt từ sau lượt thu thập `held` lúc 12/11/2026 15:34 UTC. Chỉ `dashboard`, `postgres`, `bge-m3` còn chạy. Người dùng duyệt bật lại; đã bật ngày 19/11, bộ lập lịch chạy lượt thu thập đầu ngay khi khởi động.
- Đã kiểm tra chỉ đọc trên Docker và PostgreSQL. `pipeline` đang chạy với `EMAIL_PROVIDER=outbox`. Lượt thật `7e531932` lúc 11:50 và `5a07a112` lúc 12:54 (UTC+7) đều đã thu thập xong.
- `make build` đã dựng được image với hai tag `project-dashboard:latest` và `project-pipeline:latest` bằng `docker build`. `make up` và `make up-full` gọi Compose với `--no-build` để tránh lỗi bake trên Compose 5.5.1. Xem [cách chạy Docker](../README.md#docker-và-database).
- Phân bố tin hợp lệ đã xử lý theo quốc gia (gộp tên gốc như 대한민국, 日本): Nhật khoảng 524 (phần lớn câu hỏi Mamari), Hàn khoảng 193, Việt Nam 53, Đài Loan 47, Mỹ 22, Trung Quốc 11. Bổ sung nguồn theo [instruction đợt 3](intelligence_implementation_instructions.md#310-i9-nguồn-mới).

### Theo dõi hai kỳ pilot

Scheduler chạy lúc 01:00 thứ Hai (UTC+7). Ghi ID lượt xử lý, kết quả từng scope và tổng chi phí USD từ trang **Xử lý AI** và **Kiểm tra xuất bản**. Đối chiếu trạng thái outbox bằng `make report-status`. Không cần chạy lại pipeline chỉ để đọc trạng thái.

| Kỳ | Lượt xử lý | Ở cữ | Chăm sóc sau sinh | Thai sản | Hỗ trợ sinh sản | Chi phí USD | Giao báo cáo |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 23/11/2026 | Chờ lịch | Chờ | Chờ | Chờ | Chờ | Chờ | Chờ outbox |
| 30/11/2026 | Chờ lịch | Chờ | Chờ | Chờ | Chờ | Chờ | Chờ outbox |

Mẫu nhật ký tự ghi theo tuần nằm tại `data/pilot/journal_template.md`.

Lượt kiểm chứng TODO ngày 19/11 chưa kết nối được Docker Engine và PostgreSQL từ Windows. Hai kỳ vẫn chưa tới giờ chạy. Giữ các ô chờ đến khi có lượt thật và kiểm tra được gate/chi phí. Các connector I9 đã qua fixture, hiện chờ điều khoản, robots và phê duyệt riêng. [Rà soát nguồn](source_review_2026-11-19.md), [kiểm chứng TODO](product_workspace.md#kiểm-chứng-todo-ngày-19112026).

## Câu hỏi chờ và Chuẩn bị nhanh ngày 19/11/2026

Giai đoạn 4–5 thêm kiểm tra câu hỏi sau khi chỉ mục sẵn sàng, bảng số đếm trong Vận hành, bảng thực thể và Chuẩn bị nhanh cho bản Markdown. Mức độ phù hợp của gợi ý thực thể và hiệu quả pilot sẽ được đo trên kỳ vận hành thật. [Cách dùng và kiểm chứng](product_workspace.md#giai-đoạn-45-câu-hỏi-chờ-thực-thể-và-chuẩn-bị-nhanh).

## Trợ lý thông tin cá nhân ngày 18/11/2026

Phase 0–1 triển khai migration `0010`, hồ sơ A1 và gợi ý từ các hành động trong workspace. Cờ `dashboard.personal_assistant` mặc định tắt. A1 dùng snapshot đã xuất bản và điểm xếp hạng sẵn có. Kết quả kiểm chứng hiện dùng fixture, SQLite, PostgreSQL 16/pgvector test và client giả. [Cách dùng và rollback](product_workspace.md#hồ-sơ-của-tôi-a1)

## Workspace chủ đề ngày 14/11/2026

Đã nối luồng cập nhật, hồ sơ, bằng chứng, hỏi đáp và bản nháp Markdown vào Streamlit. Báo cáo theo kỳ có phần xem trước thay đổi chủ đề, lấy dữ liệu từ các snapshot đã xuất bản được dùng cho Excel và email xem trước. Rà soát PV-03 mở bằng cờ cấu hình. Bằng chứng hiện dùng fixture và client giả. [Cách dùng và rollback](product_workspace.md).

Cập nhật ngày 10/11/2026, sau các lượt crawl và `process` thật trên PostgreSQL/pgvector với BGE-M3
và OpenAI `gpt-5.4-mini`. Phạm vi lấy từ [AGENTS.md](../AGENTS.md#phạm-vi-mvp) và
[spec MVP](MVP_spec.md). Bằng chứng các lượt trước ở [nhật ký rà soát](archive/07_mvp_review.md).

**Kết luận: MVP chưa hoàn thành.**

Từ 12/11/2026, ngưỡng xuất bản là **ít nhất 3 trong 4 luồng** có tin đã xác minh trong 42 ngày trước kỳ cho từng scope. Các kết quả lịch sử bên dưới ghi theo ngưỡng áp dụng tại thời điểm chạy. Xem [quyết định MVP](open_decisions.md#quyết-định-đã-chốt).

Tại lượt `cb4db932` ngày 10/11:

- **Chăm sóc sau sinh** có kỳ thật đầu tiên qua publish gate, lượt `cb4db932` ngày 10/11.
- **Ở cữ** vẫn bị giữ vì thiếu luồng `social_community`. Con trỏ của Ở cữ còn trỏ vào lượt fixture
  ngày 02/11.

## Đối chiếu phạm vi

| Hạng mục MVP | Trạng thái | Bằng chứng 10/11/2026 |
| --- | --- | --- |
| Đúng hai scope `o_cu`, `cham_soc_sau_sinh` | Đạt | `make config`: 2 domain pack |
| Thu thập 4 luồng, 2 giờ/lần, đúng chốt policy | Đạt về code; Ở cữ thiếu dữ liệu cộng đồng | Lượt backfill `b63485a2` (84 ngày, thêm 4 nguồn mới): 649 bài mới |
| Lọc scope và tín hiệu thị trường | Đạt về code | Đã sửa tiêu đề RSS escape hai lần (150 bài) |
| Xử lý AI: JSON schema, kiểm chứng claim, cờ `Cần kiểm tra` | Đạt sau sửa | Lỗi LLM giảm từ 47,6%/52% còn 3,1%/2,5% |
| Publish gate theo scope | **Một phần** | Chăm sóc sau sinh đạt; Ở cữ thiếu 1 luồng, xem bảng dưới |
| Dashboard Streamlit chỉ đọc kỳ đã qua gate | Đạt về code | Chăm sóc sau sinh đã có kỳ thật để hiển thị |
| Excel 4 sheet và email tuần qua outbox pilot | Đạt với fixture | `make dry-run` chạy SQLite và PostgreSQL 16 test; sổ giao báo cáo thật còn trống |
| Tình hình chủ đề, tóm tắt thị trường và chatbot agent chỉ đọc | Đạt với client giả | A3 tắt mặc định theo spec. Agent chờ đánh giá golden set và 30 câu đã che PII. Code giai đoạn 6–7 chưa áp dụng cho container pilot đang chạy. |
| Hai kỳ vận hành thật liên tiếp | **Chưa có** | Phụ thuộc gate |
| SMTP thật, danh sách người nhận (D2, D5) | Chờ duyệt | Không gửi |

## Publish gate, lượt `cb4db932` (prompt `source-review-v13`)

| Điều kiện | Chăm sóc sau sinh | Ở cữ |
| --- | --- | --- |
| Có tin đạt liên quan | 93, đạt | 39, đạt |
| Lỗi LLM < 10% | 3,1%, đạt | 2,5%, đạt |
| Đủ 4 luồng nguồn (cửa sổ 42 ngày) | 4/4, đạt | **3/4, thiếu `social_community`** |
| 100% tin có link | Đạt | Đạt |
| Kết quả | **Xuất bản** | Giữ kỳ cũ |

Nguồn `web_crawl` mới (Baby News, Mẹ và bé Đài Loan, Con Cưng) đã bù luồng `web_crawl` cho cả hai
scope. Ở cữ vẫn thiếu luồng cộng đồng:

- Cả 24 bài cộng đồng trong 42 ngày đều từ Mamari QA và đều được lọc vào Chăm sóc sau sinh (cho con
  bú, chọn bệnh viện, cơ thể sau sinh). Không bài nào nói về cơ sở lưu trú ở cữ.
- PTT BabyMother (tìm `月子`): 58/60 kết quả cũ hơn 84 ngày, 1 lỗi HTTP 525; chưa lưu bài nào.

Ở lượt này, Ở cữ có 3 luồng hợp lệ và bị giữ theo ngưỡng 4 luồng áp dụng ngày 10/11/2026.

## Lỗi đã sửa ngày 10/11/2026

| Lỗi | Ảnh hưởng | Sửa | Test |
| --- | --- | --- | --- |
| Model đặt mã chủ đề vào `dimension` và ngược lại | 12/23 tin bị giữ ở lượt v10 | Schema trả về chỉ cho phép mã của đúng scope; prompt `source-review-v11` | `test_llm_repair.py`, `test_openai.py` |
| Lý do giữ lấy mã lỗi của lần thử trước | `held_by_reason` báo sai nguyên nhân | Chỉ đọc mã của lần gọi cuối | `test_llm_repair.py` |
| Dashboard dừng giữa lượt crawl bị ghi `failed` | 3 lượt 09/11 ghi sai trạng thái | Tín hiệu dừng (không phải `Exception`) ghi `interrupted` | `test_collect.py` |
| Tiêu đề RSS escape hai lần (`&oacute;`) | 150 bài Thanh Niên, VietNamNet; bộ lọc không khớp tiêu đề | `html.unescape` tiêu đề feed | `test_source_audit.py` |
| Lý do lọc `invalid_url` không có nhãn | Dashboard hiện mã thô | Thêm nhãn | |
| Lần sửa chỉ báo ID bằng chứng sai đầu tiên | Model sửa một ID rồi vướng ID khác; 5 tin bị giữ ở v12 | Báo mọi lỗi một lần, nói rõ URL sở hữu ID; lưu `problems` vào audit | `test_llm_repair.py` |
| Model gõ lại URL dài bị sai (`hanh-trình`, `sau khi`) | Lỗi trích dẫn sai nguồn | Schema chỉ nhận đúng các URL đầu vào | `test_llm_repair.py` |
| Claim trỏ vào `review_reasons` (danh sách) | 4 tin bị giữ ở lượt v13 đầu | Schema chỉ nhận đường dẫn trường văn bản | `test_llm_repair.py` |
| Mâu thuẫn trong cùng một bài bị giữ không sửa | 1 tin bị giữ | Sửa trước khi verify; prompt ghi vào `review_reasons` | `test_llm_repair.py` |
| Verifier trả bằng chứng không phân giải được | 1 tin bị giữ không sửa | Schema verifier chỉ nhận ID đoạn nguồn | `test_llm_repair.py` |
| `gpt-4.0-mini` (sai tên model) trả HTTP 404 cho mọi tin | Mọi kỳ backfill bị giữ | Lỗi 401/403/404 dừng cả lượt; kỳ bị giữ được dựng lại | `test_openai.py`, `test_backfill.py` |

| Lượt `process` thật | Lỗi LLM Chăm sóc sau sinh | Lỗi LLM Ở cữ | Chi phí |
| --- | ---: | ---: | ---: |
| `8e8e9402`, prompt v9 | 47,6% | 52% | 0,98 USD |
| `0553313c`, v10 (chỉ nhắc trong prompt) | 43,5% | 48% | 0,98 USD |
| `c303dfb6`, v11 (ràng buộc schema) | 4,3% | 12% | 0,88 USD |
| `gpt-4o-mini` thử nghiệm | 30,8% | 33,3% | |
| `9a89180f`, v12, thêm 4 nguồn mới | 10,9% | 30% | 1,54 USD |
| `7b77a2fe`, v13 (gom lỗi khi sửa) | 20% | 5% | 1,76 USD |
| `cb4db932`, v13 + schema URL và trường claim | **3,1%** | **2,5%** | 1,11 USD |

Ở lượt cuối không còn lỗi định dạng nào. Cả 4 tin bị giữ đều do verifier bác. Một phần lý do bác là
"bài không phải tin thị trường", trong khi prompt verifier dặn không bác vì độ liên quan. Quy tắc
verifier chưa đổi.

Lỗi giữa các lượt dao động mạnh vì mỗi scope chỉ có 40–50 tin; mỗi tin bị giữ thay đổi tỷ lệ khoảng
2 điểm phần trăm.

## Rà soát chất lượng tin qua gate, 10/11/2026 tối

Kỳ đang hiển thị của Chăm sóc sau sinh là lượt `b0dd9c93` (90 tin), không phải `cb4db932`. Người dùng
báo tin không liên quan tới xu hướng. Đo trên 90 tin:

| Lỗi | `b0dd9c93` (v13) | `4a65a748` (v14, bị giữ) |
| --- | ---: | ---: |
| `unreliable_source` gắn ngoài phạm vi BRD 3.5 (thông cáo ra mắt, tin sự kiện, chính sách, hỏi đáp) | 43/90 (48%) | 0/44 |
| Tóm tắt không phải tiếng Việt | 23/90 | 0/44 |
| Tiêu đề `[Chưa có thông tin]` | 7/90 | 0/44 |
| Tên quốc gia khác nhau | 17 | 8 |
| Tin sức khỏe chung được 2–3 điểm, top 10 có tin lạc đề | Có (sinh non, đời sống vợ chồng, cho bú khi mang thai) | Top 10 toàn tin thị trường |

Lý do: phạt 0,3 của `unreliable_source` cộng trọng số liên quan 0,4 làm tin thị trường rơi xuống cuối;
bộ lọc từ khóa chặn tin về giá, xử phạt, đóng cửa trung tâm ở cữ (ví dụ Cao Hùng) và cho tin sức khỏe
lọt qua nhờ `需求`. Sửa A, B, C ghi ở [quyết định 10/11](open_decisions.md).

Lượt `4a65a748` (2,01 USD) bị gate giữ: lỗi LLM 12% (Chăm sóc sau sinh) và 12,3% (Ở cữ). 31/107 bản
nháp đầu vẫn viết bằng ngôn ngữ nguồn; lần sửa duy nhất phải vừa dịch vừa giữ trích dẫn nên 10/13 tin
bị giữ có gốc từ lỗi này. Prompt `source-review-v15` nhắc lại quy tắc tiếng Việt sau tài liệu.

**Ngày 11/11/2026, lượt `81b1bdd7` xuất bản cả hai scope** (lần đầu Ở cữ có kỳ thật):

| Lượt | Thay đổi | Lỗi LLM CSSS / Ở cữ | Chi phí | Kết quả |
| --- | --- | ---: | ---: | --- |
| `4a65a748` | v14, B, C | 12% / 12,3% | 2,01 USD | Giữ; 31/107 bản nháp đầu sai ngôn ngữ |
| `538cecde` | v15, nguồn 82cook | 15,7% / 18,3% | 2,08 USD | Giữ; 7 tin trích ID của bản đăng lại |
| `81b1bdd7` | Chấp nhận trích dẫn có nguyên văn trong URL được ghi | 7,8% / 8,3% | 1,57 USD | **Xuất bản**, Ở cữ đủ 4/4 luồng |

Ở `81b1bdd7`, 92 tin dùng lại kết quả đã xác minh; gate tính cả các tin này vào mẫu số. Trên 70 lần
gọi mới, 13 tin bị giữ (18,6%), chủ yếu verifier bác (9). Kỳ CSSS 94 tin, Ở cữ 55 tin: 0 tóm tắt nước
ngoài, 0 tiêu đề trống, `unreliable_source` 1%/0%, 9 và 6 tên quốc gia.

Lỗi còn trong kỳ đã xuất bản (đo lại trên DB ngày 11/11/2026):

- Tin `956c58` dịch 350만원 (3,5 triệu won) thành "350 triệu won" ở tiêu đề.
- Chỉ 1 tin dịch sai "nhà tắm sau sinh": tiêu đề tin `be805b`, dù nguồn có 산후조리원 (đã có trong
  `glossary`) và phần tóm tắt dịch đúng. Tin Ehime `6dd969` viết "khu nhà tắm cũ" là đúng (老舗銭湯).
  Vậy `glossary` không bảo đảm mô hình dùng đúng; thêm 만원 vào `glossary` cũng không chắc sửa được,
  trong khi đổi chữ ký cache và xử lý lại toàn bộ (~2 USD).
- Tin Nhật về Taebaek (太白) dịch tên thành "Thái Bạch"; tin Hàn cùng nơi ghi "Taebaek".

Còn mở, cần quyết định: cờ `Cần kiểm tra` ở 135/149 tin (91%). Nguồn lý do, đếm theo tin:

| Lý do | Số tin |
| --- | ---: |
| Lý do tự do do LLM viết (thường là "câu hỏi cộng đồng", "trải nghiệm cá nhân", nghi độ liên quan) | 86 |
| Luật code "Số liệu thiếu thông tin" (85/87 tin chỉ thiếu `unit` hoặc `as_of`) | 85 |
| Luật code "đã sửa sau lần kiểm chứng đầu" | 42 |
| Số liệu không có trong đoạn trích, tiêu đề `[Chưa có thông tin]`, seeding, quảng cáo | ≤ 9 mỗi loại |

Bỏ cả hai luật code vẫn còn 95/149 tin (64%) bị gắn cờ, chủ yếu do lý do LLM tự viết.

Cùng một tin tách thành nhiều dòng với `cosine_threshold: 0.88`:

- Gwangju (Chăm sóc sau sinh, `d836` và `6a57`): cùng sự kiện, cùng tiếng Hàn, cosine 0,83–0,87.
- Taebaek: `263198` (so sánh phí với Seoul) và `816b5a` (cùng sự kiện, bài tiếng Nhật) chỉ đạt cosine
  0,72–0,73 do khác ngôn ngữ. `263198` và `49a4f9` (55 lượt dùng sau 6 tháng) là hai sự kiện khác
  nhau nhưng đạt 0,81–0,87. Hạ ngưỡng xuống 0,85 gộp được Gwangju nhưng cũng gộp nhầm hai tin Taebaek,
  và không gộp được bài tiếng Nhật. Cần nhãn người trước khi đổi ngưỡng.

**Sửa ngày 11/11/2026** ([quyết định](open_decisions.md), prompt `source-review-v16`, chưa chạy lại
dữ liệu thật). Áp các luật code mới lên kỳ đang xuất bản (chỉ đọc DB):

- Bộ kiểm 만/万/萬 tìm thấy 10 tin sai cùng kiểu, không chỉ tin 350만원: ví dụ 231萬元 ghi thành
  "231 triệu Đài tệ", 700萬元 thành "700 triệu", 18만원 thành "18 triệu won". Lượt sau sẽ trả các tin
  này về sửa trước verifier.
- Luật thuật ngữ trong tiêu đề gắn cờ 3 tin, gồm tin "nhà tắm sau sinh".
- Luật code còn gắn cờ khoảng 87/149 tin, chủ yếu do số liệu thiếu `unit`/`as_of` (BRD 3.6). Nếu BO
  duyệt ngoại lệ B1 thì còn khoảng 9/149. Lý do LLM loại `check_in_source` hay `missing_data` chỉ đo
  được sau khi chạy lại.

**Lượt `4a685642` (v16, 11/11/2026, 2,11 USD):**

| Scope | Kết quả | Lỗi LLM | Tin trong kỳ | Tin gắn cờ |
| --- | --- | ---: | ---: | ---: |
| Chăm sóc sau sinh | Xuất bản | 6% | 47 (kỳ cũ 94) | 15 (32%, trước đây 89%) |
| Ở cữ | Giữ, kỳ `81b1bdd7` vẫn hiển thị | 23,3% | 55 (kỳ cũ) | 51 (kỳ cũ) |

- Cache cũ không dùng lại được vì đổi prompt, mà mỗi lượt chỉ xử lý tối đa 60 tin/scope, nên kỳ mới
  ít tin hơn. 73 tin còn lại chờ lượt sau.
- Ở cữ bị giữ 14 tin: verifier bác 6, `myriad_unit` 4, không phải tiếng Việt 2, lỗi ID 1, claim bị
  bác 1. Với 4 tin `myriad_unit`, lời nhắc sửa chỉ có ví dụ 350만원, nên LLM viết lại "700 triệu Đài
  tệ" cho 700萬元. Lời nhắc giờ ghi đúng giá trị quy đổi, ví dụ `700만/万/萬 = 7 triệu`.
- Kỳ Chăm sóc sau sinh còn lọt tiêu đề "Gần 400 triệu won" (nguồn 400만원), vì tiêu đề không có
  claim. Bộ kiểm giờ so tiêu đề với toàn văn nguồn. Kết quả đã xác minh này nằm trong cache, nên lượt
  sau vẫn dùng lại nó, trừ khi đổi `prompt_version`.
- 0 tiêu đề "nhà tắm sau sinh" sai. "Nhà tắm cũ ở Ehime" là đúng.

## Lỗi LLM ở 2 scope mới, sửa ngày 12/11/2026

Lượt `58568a5a`: Hỗ trợ sinh sản 13,7%. Lượt `fe961804`: Thai sản 11,5% (10/87). Cả hai đều vượt
`max_llm_error_rate` < 0,1. Ngưỡng và prompt `source-review-v16` giữ nguyên.

| Lỗi | Ảnh hưởng | Sửa | Test |
| --- | --- | --- | --- |
| `myriad_unit` đọc "3,73 triệu" (dấu phẩy thập phân) thành 373 | Tin `816b5a8a` (373万) đúng nhưng bị giữ | Dấu `.`/`,` trước đúng 3 chữ số là phân tách hàng nghìn, còn lại là thập phân | `test_llm_repair.py` |
| Claim có ID đoạn hợp lệ nhưng ghi URL của tài liệu khác | 3 tin bị giữ, 4 tin tốn lượt sửa duy nhất | Ứng dụng gán URL sở hữu ID cho claim và giá trị mâu thuẫn, ghi `corrected_sources` vào audit. Verifier vẫn kiểm claim với đoạn đó. `evidence` chính vẫn phải thuộc bài đầu | `test_llm_repair.py` |
| `glossary` của Thai sản, Hỗ trợ sinh sản thiếu `산후조리원` | Tin Hàn giữ chữ Hangul, bị `not_vietnamese` | Chép nghĩa đã dùng ở pack Ở cữ/Chăm sóc sau sinh; thêm `난임` cho Thai sản. Khối Kinh doanh rà soát | `bc02.cli config` |

- Đổi `glossary` làm đổi `input_signature`, nên lượt sau xử lý lại toàn bộ tin của 2 scope này. Hai
  thay đổi code chỉ khiến tin đang bị giữ chạy lại.

**Lượt `9e339513` (12/11/2026, 2,36 USD) sau 3 sửa trên:** Thai sản vẫn bị giữ, lỗi 21,2% (11/52).
Hỗ trợ sinh sản vẫn bị giữ, lỗi 13% (7/54). 4 tin từng bị giữ nay hợp lệ. 7 tin được gán lại URL.
Lỗi còn lại và cách sửa thêm (chưa chạy thật):

| Lỗi | Ảnh hưởng | Sửa | Test |
| --- | --- | --- | --- |
| `evidence` chính lấy ID của tài liệu khác | 3 tin tốn lượt sửa, 1 tin bị giữ | Schema chỉ nhận ID `s0.p*` (bài đầu) | `test_llm_repair.py` |
| `seeding_urls` có URL ngoài đầu vào | 1 tin bị giữ không sửa | Schema chỉ nhận các URL đầu vào | `test_llm_repair.py` |

- Nhóm lớn nhất vẫn là verifier bác tin: 7/11 tin Thai sản, 3/7 tin Hỗ trợ sinh sản. Có hai kiểu. Kiểu
  1: verifier bác vì bài ngoài phạm vi (bảo hiểm xã hội, thuế, plugin AI của báo). Prompt lại ghi
  độ liên quan thấp không phải lý do bác. Kiểu 2: với câu hỏi cộng đồng Nhật, verifier ghi "mọi claim
  khớp nguồn" nhưng vẫn đánh dấu claim không được hỗ trợ.
- 3 tin `not_vietnamese` giữ tên riêng Hàn ghép (`서울형 안심산후조리원`, `서울형 키즈카페`) dù đã có
  `glossary`.
- Chưa sửa: verifier bác 6/10 tin Thai sản vì bài ngoài phạm vi (lương hưu, tiết kiệm thanh niên,
  phúc lợi chung). Chúng lọt qua vì `filter_terms` ko có `출산`, vốn rất rộng trong tin Hàn. Muốn sửa
  phải đổi `filter_terms` hoặc prompt verifier, và cần người dùng duyệt.

## Lỗi kiểm chứng Ở cữ và Dịch vụ thai sản trên AWS, 29/11/2026

Lượt `ad96f6db` giữ Ở cữ với 11/60 lỗi (18,3%) và Dịch vụ thai sản với 9/40 lỗi (22,5%).
Trình kiểm chứng bác 13 trong 20 tin lỗi. Audit ghi các trường hợp gộp nhiều chi tiết vào một
đoạn trích, gán số liệu sai điều kiện và đánh giá phạm vi sai mức rubric. Một số phản hồi còn
đòi ID đoạn trong bản nháp dù ứng dụng đã chuyển ID thành trích dẫn gốc. Lượt này có audit DB
và chạy trước khi bật Langfuse trên AWS.

Prompt `source-review-v17` gửi rubric, nguồn và bản nháp đã chuyển ID thành trích dẫn cho trình
kiểm chứng. ID đoạn chỉ là định dạng đầu ra của trình kiểm chứng khi có bảng đoạn nguồn.
Bản nháp và lần sửa ưu tiên claim ngắn, mỗi claim bám một đoạn, giữ số tiền và điều kiện theo nguồn.
Trace `bc02.pipeline.enrichment_attempt` ghi scope, số lần thử và mã lỗi; nội dung nguồn, bản nháp
và lý do tự do nằm ngoài trace. Gate tiếp tục dùng ngưỡng lỗi dưới 10% và tối thiểu 3 luồng nguồn.

Lượt AWS `9c9aaf18` qua gate ở cả hai scope. Ở cữ có 57 tin, lỗi 2/59 (3,4%). Dịch vụ thai sản
có 37 tin, lỗi 2/39 (5,1%). Cả hai có 4/4 luồng và 100% tin có link nguồn. Langfuse ghi nhận
111 lần thử bản nháp, gồm cả lần sửa. Kênh báo cáo dùng bản ghi outbox của tuần 23/11.

## Việc còn thiếu

| Ưu tiên | Việc | Ai quyết |
| --- | --- | --- |
| P0 | Kiểm chứng hai kỳ thật liên tiếp qua gate theo ngưỡng hiện hành | Vận hành |
| P1 | Xác nhận D3 cho trọng số ranking đang chạy (0,7/0,15/0,15, phạt 0,07/0,21). Benchmark 12/11 trên 2 tháng, nhãn LLM: giữ cấu hình, ba độ đo không tách được các phương án R ≥ 0,6 ([kết quả](ranking_rationale.md#63-chạy-lại-trên-11-tuần-4-scope-12112026)) | BO (D3), cần nhãn người |
| P1 | `prefilter.min_chars` 200 ký tự đếm như nhau cho mọi ngôn ngữ; bài tiếng Trung/Nhật/Hàn ngắn hơn bài tiếng Việt cùng nội dung nên dễ bị loại | Cần số đo trước khi đổi |
| P1 | SMTP, danh sách người nhận, mẫu cột (D2, D5) | BO, IT |
| P1 | `published_date` lưu ngày UTC (`process.py`) trong khi kỳ chốt 0 giờ thứ Hai giờ Việt Nam: bài đăng 0–7 giờ sáng hiện lùi một ngày | Người dùng (đổi luồng xử lý) |
| P2 | Nhãn người để đo lọc, gộp, ranking; điều khoản nguồn cộng đồng; FR-04 | Khối Kinh doanh, DPO |

## Quy trình đối soát email

1. Chạy `run.cmd report-status` hoặc mở Vận hành; ghi ID tuần, kênh gửi và trạng thái.
2. `sent` nghĩa là transport hoàn tất: outbox đã ghi file, hoặc SMTP đã chấp nhận thư.
   Trạng thái này không chứng minh người nhận đã đọc hoặc hộp thư cuối đã nhận.
3. `pending` có thể đang gửi hoặc tiến trình đã ngắt. Kiểm tra job còn chạy trước khi kết luận.
   `uncertain` nghĩa là transport lỗi sau khi có thể đã nhận thư.
4. Với outbox, kiểm tra đúng file `<delivery-id>.eml` và file Excel theo ledger. Với SMTP,
   nhờ người vận hành mail đối chiếu log theo tuần/thời điểm, người gửi/người nhận từ môi trường.
   Không ghi địa chỉ hoặc credential vào config/DB/ticket công khai.
5. Giữ ledger và bằng chứng đối soát; không xóa/reset hoặc chạy gửi thủ công để thử lại.
   Nếu cần gửi bù, phải có quyết định vận hành cụ thể trước một thay đổi được rà soát riêng.
