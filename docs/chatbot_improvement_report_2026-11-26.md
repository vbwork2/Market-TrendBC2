# Chatbot BC02 — kết quả thử nghiệm ngày 26/11/2026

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
