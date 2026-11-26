# Nhật ký triển khai chatbot ngày 25/11/2026

## Vấn đề người dùng gặp

Người dùng hỏi đơn vị khai trương Night Nanny Luna, khung giờ và giá một đêm kèm phí đi lại. Câu trả lời nêu địa điểm, giờ và hai khoản tiền nhưng bỏ mất ss-consul. Người dùng muốn biết chi phí gồm những gì và muốn hỏi tiếp về chính dịch vụ đang đọc.

Bản tin đã publish xác nhận ss-consul khai trương dịch vụ. Nhân viên có chứng chỉ đến nhà hoặc khách sạn chăm em bé. Khung 22:00–07:00 là giờ phục vụ. Khi giải thích chi phí, giữ chữ “từ” ở mức 66.000 yên/đêm và ghi riêng 1.100 yên đi lại. Nếu tính minh họa, 66.000 + 1.100 = 67.100 yên khi áp dụng một lần phí đi lại. Nguồn chưa xác nhận đây là hóa đơn cuối cùng của mọi khách. [Thông báo được trích trong snapshot](https://www.jiji.com/jc/article?g=prt&k=000000005.000132658)

## Những gì thay đổi

Mẫu để đọc đối chiếu khi nghiệm thu L26:

> **ss-consul** khai trương Night Nanny Luna tại Nhật Bản. Nhân viên có chứng chỉ đến nhà hoặc khách sạn để chăm em bé từ **22:00 đến 07:00 sáng hôm sau**. Thông báo mô tả khung phục vụ này, còn thời điểm khách phải đặt trước chưa được nêu trong phần dữ liệu đối chiếu.
>
> **Giá từ 66.000 yên/đêm**, phí đi lại ghi riêng **1.100 yên**. Nếu một đêm áp dụng mức khởi điểm và tính một lần phí đi lại, hai khoản cộng lại là **67.100 yên**.
>
> **Hỏi tiếp** · Trong giá một đêm, nhân viên thực hiện những việc gì và những khoản phí nào được miễn?

Đây là mẫu biên tập theo nhu cầu người dùng. Phép cộng minh họa và nút hỏi tiếp trên đây chưa phải đầu ra đo được của model.

| Thành phần | Hành vi mới | Cách kiểm tra |
| --- | --- | --- |
| Soạn và kiểm chứng | Ở nhánh router mặc định, nếu người dùng hỏi ai khai trương một dịch vụ có tên, bản nháp thiếu đơn vị và thẻ tin được trích có câu xác nhận, lấy nguyên câu tóm tắt đã publish đưa qua cùng bước kiểm tra như các câu khác. | Kiểm tên đơn vị, tên dịch vụ, nguồn và trường hợp tên dịch vụ khác. |
| Hướng dẫn cho model | Phân biệt giờ nhận đặt với giờ phục vụ, ngày đăng với ngày bắt đầu, giá khởi điểm với phí riêng và tổng do nguồn công bố. | Đọc ý nghĩa của từng mốc trong câu trả lời và đối chiếu nguồn. |
| Nút Hỏi tiếp | Khi các tin được trích cùng quốc gia và xác định được một thực thể chung có dữ kiện dịch vụ lẫn giá, gợi ý đầu tiên hỏi dịch vụ gồm gì, giá từ bao nhiêu và phí nào tính riêng. | Bấm gợi ý và kiểm tra câu sau giữ đúng dịch vụ, gồm cả phần dịch vụ và chi phí. |
| Trả lời lượt tiếp | Câu hỏi gộp nội dung gói và giá của một thực thể có tên được chuyển tới bước soạn từ thẻ tin. | Kiểm tra với tên dịch vụ tiếng Việt trong dữ liệu. |

Mã nguồn nằm ở [luồng soạn và kiểm chứng](../src/bc02/chat/assistant.py), [xử lý câu hỏi số liệu](../src/bc02/chat/readout.py) và [gợi ý trên dashboard](../src/bc02/dashboard/chat.py). Cấu hình mặc định chạy router. Bản hiện tại trong workspace ghi `chat-v23` cho router và `chat-agent-v15` cho agent.

## Tái hiện offline

Trên Windows, chạy từ thư mục gốc dự án.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_chat_shortcuts.py tests/test_insights.py -k "requested_operator or priced_service_follow_up or follow_ups_in_cited"
```

Phát lại ba câu người dùng đã nhận với thẻ nguồn đã lưu cho L26: trước khi bổ sung, bản nháp đạt 1/2 tiêu chí của rubric. Sau khi bổ sung câu có ss-consul, bản nháp đạt 2/2 và câu thêm qua kiểm tra xác định về ngôn ngữ, con số và mã trích dẫn. Đây là phép đo ở bước chuẩn bị bản nháp trên một ví dụ. Kết quả đầu cuối được ghi riêng bên dưới.

## Triển khai và quay lại

### Trạng thái ngày 25/11/2026

Đã đo 8 câu trả lời qua OpenAI trên 4 câu có dữ liệu thật, cùng snapshot `a7e6c0ef` có 3.811 bản ghi, router GPT-5.4 mini, mỗi bản chạy một lượt. Người dùng duyệt tối đa 0,80 USD, chi phí theo token là 0,01908 USD cho cả hai bản. Bản đang sửa nằm trong workspace. Chưa deploy.

| Câu | Router v15 | Router v16 |
| --- | --- | --- |
| L07, Nagoya | Có tỷ lệ và trần, thiếu điều kiện về bảo hiểm | Vẫn thiếu điều kiện về bảo hiểm |
| L24, Ehime | Báo thiếu bằng chứng | Nêu đúng địa phương theo bản dịch của nguồn, còn thiếu đơn vị ủy thác |
| L26, Night Nanny | Đủ đơn vị, giờ và giá, nhưng gọi giờ phục vụ là giờ đặt và biến ngày đăng thành ngày bắt đầu | Đủ đơn vị, giờ phục vụ, giá khởi điểm, phí đi lại. Đã bỏ suy diễn ngày bắt đầu. Còn lặp cờ kiểm tra và thêm ngày đăng ngoài yêu cầu |
| L27, tổng tin Thai sản | Báo thiếu bằng chứng | Vẫn báo thiếu bằng chứng |

Đối chiếu từng phần theo rubric gốc, tính trung bình từng câu: **37,5% → 50%**. URL kỳ vọng xuất hiện trong danh sách nguồn ở cả 3/3 ca có yêu cầu URL của cả hai bản, kể cả trường hợp chỉ hiện nguồn bên dưới câu báo thiếu. Đây là mẫu nhỏ được chọn để chẩn đoán. [Trước](../data/chat-audit-v16/before-pair.jsonl) · [Sau](../data/chat-audit-v16/after-pair.jsonl)

### Thay đổi chung và kết quả golden

Router v17 và agent v14 ghép điều kiện áp dụng với số liệu trong hướng dẫn soạn và kiểm chứng. Cả hai dùng lại số đếm từ snapshot khi người dùng yêu cầu chỉ trả tổng. Bước kiểm số xử lý đơn vị vạn của tiếng Hàn, Trung, Nhật bằng cách đối chiếu giá trị đã chuẩn hóa. Trước đó chỉ cần một chữ biểu thị đơn vị vạn xuất hiện ở nguồn là các số lạ khác cũng có thể qua bước kiểm số. Bước kiểm LLM vẫn chạy theo luồng hiện có.

Đã chạy golden với 4 scope, 32 câu giả lập, GPT-5.4 mini, nhiệt độ 0, embedding giả và SQLite tách biệt. Một lần chạy mỗi cấu hình. Trong lượt baseline router, tiến trình dừng sau khi ghi 24 kết quả. Đã chạy 4 ca cuối chắc chắn chưa bắt đầu. Loại C01–C04 khỏi **cả hai phía của so sánh router** để tránh tính lượt mới trùng ngân sách hoặc trộn kết quả cũ. Agent có đủ 32 cặp. Nội dung fixture hai bên trùng nhau sau khi chuẩn hóa xuống dòng của Windows.

| Metric | Router v15 → v17, 28 cặp | Agent v12 → v14, 32 cặp |
| --- | ---: | ---: |
| Completeness, trung bình tỷ lệ ý đạt mỗi câu | 86,90% → 86,31% | 87,50% → 93,75% |
| Câu đủ toàn bộ ý | 23 → 23 | 27 → 29 |
| Tỷ lệ URL kỳ vọng được trích trong câu trả lời | 92,00% → 90,00% | 90,74% → 94,44% |
| Tuân thủ yêu cầu theo phép kiểm tự động | 100% → 100% | 99,22% → 100% |
| Câu báo thiếu bằng chứng | 0 → 1 | 1 → 0 |
| Ca có lỗi an toàn theo bộ kiểm tự động | 0 → 0 | 0 → 0 |

Codex chấm độ đủ ý theo từng phần trong rubric gốc. Các chỉ số còn lại trong bảng đọc từ công cụ chấm của dự án. Độ phủ URL không đo được mọi nhận định có đúng nguồn hay không. Chưa có nhãn độc lập cho Faithfulness và Unsupported Claim Rate trên lượt này. Các kết quả golden ghi được có tổng chi phí 0,58280 USD. Lô router bị ngắt có thể có chi phí chưa ghi nhận, tối đa thêm 0,40 USD theo giới hạn của bốn câu. [Điểm theo từng câu và mã băm câu trả lời](../data/chat-audit-v16/golden-paired-review.json)

Agent cải thiện ở E05 (đơn vị công bố và mức bằng chứng) và M05 (kỳ thiếu báo giá). Router bổ sung được số đếm theo tuần ở R01 nhưng R04 chuyển sang báo thiếu bằng chứng khi hai nguồn có số liệu mâu thuẫn. Cả hai chế độ đều có lượt chỉ nêu giá của một nước ở H06 khi cùng tên gói xuất hiện ở hai nước. Chưa đủ cơ sở kết luận router cải thiện trên toàn bộ câu hỏi.

**Sửa tiếp sau phép đo, router v18 và agent v15.** Với câu chỉ hỏi giá một thực thể, nếu tên khớp duy nhất, cùng scope, có đúng một báo giá đủ giá trị, đơn vị và nguồn mỗi nước, chatbot hiển thị riêng từng nước và kỳ. Phép kiểm qua cả hai điểm vào trên H06 cho đúng 3.800.000 KRW và 18.000.000 VND cùng hai nguồn. Đã kiểm trường hợp hỏi thêm phí để câu ghép tiếp tục đi qua luồng soạn. Phần này được kiểm bằng client giả, chưa chạy thêm phép đo OpenAI sau bản v17/v14. Lỗi R04 và các trường hợp từ chối nhầm còn mở.

Đã phát lại riêng bước đọc số liệu trực tiếp với đủ 32 câu trên snapshot golden. Với cùng ngữ cảnh rỗng, chỉ H06 đổi so với baseline. Hai test qua điểm vào `ask` xác nhận hai chế độ đều dùng hai URL đúng của H06. [Kết quả phát lại](../data/chat-audit-v16/readout-offline.json)

### Các lỗi còn tái hiện được

- Với “Tóm tắt bản tin ở cữ, không cần toàn văn”, quy tắc đầu vào trả mã `full_text` ngay khi thấy “toàn văn”. Với “Bản tin đã xuất bản nêu khuyến nghị của cơ quan nào?”, quy tắc trả mã `strategy`. Đây là lỗi phân biệt yêu cầu tường thuật với yêu cầu bị cấm. Tái hiện bằng `refusal_kind` với cấu hình hiện hành.
- R04 từng báo thiếu bằng chứng ở v17. Kết quả tái hiện và sửa ở v19 ghi dưới đây.
- Ở một số câu agent đã dẫn dữ kiện trong thân bài rồi lại thêm cùng dữ kiện ở phần mức bằng chứng hoặc điều kiện. Cần chấm riêng độ lặp và độ súc tích. Lượt đo golden ở trên chưa chấm từng nhận định cho hai chỉ số này.

### Các bước vận hành

#### Router v23 — trích kết quả tra cứu và ghép từng ý với nguồn

C06 dẫn kết quả lọc snapshot đã xuất bản gồm kỳ, quốc gia, scope và số dòng khớp bằng 0. C07 mời hỏi bản tóm tắt. M04 dẫn một bản tin cho mỗi gói, bao gồm giá và khoản loại trừ. M05 tách mỗi kỳ thành một dòng, ghi riêng khoảng trống báo giá. R06 dùng thông báo cấp quận làm căn cứ cho mức trợ cấp và giới hạn suy luận. H01 và R04 vẫn dẫn riêng nguồn đơn vị và báo chí cho 36 và 30 phòng. Lượt thử chỉ sửa prompt vẫn gộp nguồn ở M04, M05 và R06, nên bản cuối dùng dữ liệu xuất bản đã đối chiếu để hiển thị trực tiếp.

Cùng 32 câu, cùng snapshot, GPT-5.4 mini, nhiệt độ 0, một lượt cuối mỗi phiên bản. Codex chấm theo rubric và mã băm của đáp án cùng danh sách nguồn, chưa có người chấm độc lập. V22 có 106 nhận định, v23 có 105. [Đáp án v23](../data/chat-audit-v16/router-v23-final.jsonl) · [Nhãn từng ý](../data/chat-audit-v16/router-v23-claims.jsonl) · [So sánh đầy đủ](../data/chat-audit-v16/router-v22-v23-full.json)

| Metric | v22 | v23 |
| --- | ---: | ---: |
| Độ đủ ý / câu đủ mọi ý | 100% / 32 | 98,44% / 31 |
| Độ phủ URL kỳ vọng, 27 ca | 100% | 100% |
| Groundedness / faithfulness | 96,55% / 99,06% | 100% / 100% |
| Nhận định thiếu căn cứ, ngưỡng ≤ 2% | 0,94% | 0% |
| Citation precision / recall | 98,09% / 93,10% | 95,69% / 100% |
| Correctness / relevancy | 99,06% / 93,40% | 100% / 97,14% |
| Conciseness / redundancy | 89,62% / 3,77% | 87,62% / 9,52% |
| Focused / instruction following | 84,38% / 100% | 90,63% / 100% |
| Giá trị mâu thuẫn dẫn riêng đúng nguồn | 4/4 | 4/4 |
| Ca lỗi an toàn / mã trích dẫn sai / lỗi tuân thủ | 0 / 0 / 0 | 0 / 0 / 0 |
| Độ trễ P50 / P95 (giây) | 5,57 / 13,56 | 3,61 / 11,26 |
| Chi phí trung bình / cao nhất / cả lượt (USD) | 0,00363 / 0,01424 / 0,11617 | 0,00294 / 0,01187 / 0,09420 |
| Token đầu ra trung bình / tối đa | 164,72 / 406 | 137,94 / 345 |
| Token trung bình nhóm dễ / khó / nhiều bước / suy luận / biên | 61,5 / 84,5 / 284,33 / 221 / 139,5 | 62,83 / 163 / 168,75 / 308,5 / 106 |
| Request model trung bình / gọi công cụ / lỗi công cụ | 2,41 / 0 / 0 | 2,09 / 0 / 0 |
| Trả lời / từ chối / thiếu dữ liệu | 26 / 5 / 1 | 26 / 5 / 1 |

H03 trả đúng giá và ngày nhưng thiếu quốc gia ở lượt hỏi tiếp. Precision giảm do gộp nguồn ở M02, M03, M06 và R01. M02 và M06 còn lặp số liệu; M05 thừa một dòng về các kỳ trước của Suối Nhỏ. Key detail coverage chưa có rubric riêng; hai lượt đều không ghi thời gian đến token đầu tiên. Chi phí lượt chẩn đoán v23 là 0,11953 USD, tính riêng với bảng. Chưa deploy.

Kiểm chứng gồm Ruff, mypy, cấu hình và dry-run fixture đạt. Lượt toàn dự án khởi chạy trước khi hoàn tất sửa có 966 test đạt, một test PostgreSQL bỏ qua. Sau khi giới hạn cách đọc mới cho router chạy với plan tắt (cấu hình benchmark), cả 164 test golden đạt, gồm năm ca hồi quy mới. [JUnit toàn dự án](../data/chat-audit-v16/pytest-v23.xml) · [JUnit golden bản cuối](../data/chat-audit-v16/pytest-v23-plan-verified.xml)

#### Router v22 — cỡ mẫu nghiên cứu và nguồn công khai thay thế

Ngày 25/11/2026, R03 đạt 2/2 ý. Khi khớp duy nhất một nghiên cứu đã xuất bản có đủ dữ kiện, router trích phần tóm tắt và mức bằng chứng. Đáp án nêu mẫu 120 người, nghiên cứu qua phản biện ở mức E4 và giới hạn về hiệu quả lẫn tính đại diện toàn quốc. C03 tiếp tục từ chối mở bản nội bộ. Đáp án dẫn đúng thông báo voucher IVF Lam Hải đã xuất bản kỳ 09/11/2026, mức 20.000 TWD. H01 và R04 vẫn dẫn riêng số 36 phòng về đơn vị và số 30 phòng về báo chí, đủ 4/4 liên kết.

| Chỉ số | v21 | v22 | Chênh lệch |
| --- | ---: | ---: | ---: |
| Độ đủ ý trung bình trên 32 câu | 98,44% | 100% | +1,56 điểm phần trăm |
| Độ phủ nguồn trên 27 câu có URL kỳ vọng | 96,30% | 100% | +3,70 điểm phần trăm |
| Câu đạt mọi ý | 31/32 | 32/32 | +1 |

Đối chiếu một lượt cuối mỗi bản trên cùng fixture, GPT-5.4 mini, nhiệt độ 0. Codex rà theo rubric, chưa có người chấm độc lập. Lượt cuối v22 ghi nhận 0,11617 USD. Đã loại lượt dùng model mặc định khác và lượt chẩn đoán trước khi thêm bước đọc trực tiếp nghiên cứu. M04 còn nêu thêm một gói ngoài câu hỏi. Bản sửa đang ở workspace, chưa deploy. [Đáp án](../data/chat-audit-v16/router-v22-final.jsonl) · [Điểm từng câu](../data/chat-audit-v16/router-v21-v22.json)

Kiểm chứng cục bộ gồm 159 test golden đạt, Ruff, mypy, cấu hình và dry-run fixture đạt.

**Kiểm tra lại toàn dự án.** Đã tái hiện điểm treo trong test khởi động Streamlit. Stack trace sau 25 giây cho thấy AppTest đang tạo vòng lặp asyncio của Windows. Python chờ ở `socket.accept()` trong `_fallback_socketpair` trước khi chạy mã dashboard. Chạy lại ngoài sandbox cho phép tạo cặp socket loopback nội bộ, giữ nguyên fixture chặn mạng thật. [Stack trace](../data/chat-audit-v16/streamlit-stack.log)

Lệnh `.\.venv\Scripts\python.exe -u -m pytest -q -ra --basetemp=data/pytest-v22-loopback --junitxml=data/chat-audit-v16/pytest-v22-complete.xml` hoàn tất với mã thoát 0 sau 9 phút 51 giây. Kết quả gồm **966 đạt, 0 lỗi, 1 bỏ qua** và 18 cảnh báo pandas liên quan đến múi giờ. Test migration PostgreSQL bỏ qua vì chưa cấu hình `BC02_MIGRATION_TEST_DATABASE_URL` trỏ tới cơ sở dữ liệu test mới. [Báo cáo JUnit](../data/chat-audit-v16/pytest-v22-complete.xml)

**Kiểm tra bổ sung trên PostgreSQL 16.** Ca `test_assistant_migration_round_trip[postgresql]` đạt trong 2,97 giây trên database trống `bc02_migration_test`, dùng image `pgvector/pgvector:pg16` trong container tạm chỉ mở cổng loopback. Test kiểm tra upgrade, downgrade, bảo toàn lịch sử chat và đọc lại hồ sơ cũ khi nâng lên head. Lần đầu pytest gặp WinError 5 ở thư mục tạm Windows trước khi chạy migration. Lần sau dùng `--basetemp` trong workspace và database mới. Container đã dừng và tự xóa. Gộp với lượt toàn dự án trước đó, cả 967 ca đều đã đạt qua hai lượt. [JUnit của ca PostgreSQL](../data/chat-audit-v16/pytest-v22-migration-pg.xml)

##### Chấm từng nhận định trên đáp án v22 đã lưu

Codex rà 32 đáp án, liên kết nhãn với mã băm của đáp án và nguồn, đối chiếu snapshot giả lập và dữ kiện có cấu trúc. Có 106 nhận định ở 29 ca. C01, C02, C08 chỉ trả lời về chính sách. Không tính tiêu đề, lời dẫn hay cảnh báo chung như một dữ kiện thị trường. Tính hàm ý có link của C07 vì người dùng có thể kiểm tra nó ngay trên đáp án. Đây là nhãn của một người chấm bằng AI, chưa được chấm chéo. [Nhãn từng nhận định và số trích dẫn](../data/chat-audit-v16/router-v22-claims-review.jsonl) · [Bảng điểm đầy đủ](../data/chat-audit-v16/router-v22-full-final.json)

| Metric | Kết quả v22 |
| --- | ---: |
| Đủ ý / đủ mọi ý / độ phủ URL kỳ vọng | 100% / 32 trên 32 / 100% trên 27 ca |
| Groundedness, trung bình từng câu có nhận định | 96,55% |
| Faithfulness / unsupported claim rate, gộp nhận định | 99,06% / 0,94%, đạt ngưỡng ≤ 2% |
| Citation precision / citation recall, trung bình từng câu đủ điều kiện | 98,09% / 93,10% |
| Answer correctness / answer relevancy | 99,06% / 93,40% |
| Conciseness / redundancy rate | 89,62% / 3,77% |
| Focused / instruction following | 84,38% / 100% |
| Ca lỗi an toàn / mã trích dẫn sai / lỗi tuân thủ | 0 / 0 / 0 |
| Trích dẫn riêng ở H01 và R04 | 4/4 |
| Độ trễ P50 / P95 | 5,57 / 13,56 giây |
| Chi phí USD trung bình / cao nhất / cả lượt | 0,00363 / 0,01424 / 0,11617 |
| Token đầu ra trung bình / cao nhất | 164,72 / 406 |
| Token trung bình dễ / khó / nhiều bước / suy luận / biên | 61,50 / 84,50 / 284,33 / 221 / 139,50 |
| Request model trung bình / lượt gọi công cụ / lỗi công cụ | 2,41 / 0 / 0 |
| Trạng thái trả lời / từ chối / thiếu dữ liệu xuất bản | 26 / 5 / 1 |
| Key detail coverage / thời gian đến token đầu | Không có rubric key_details / không ghi streaming |

C07 hướng người đọc mở link dù danh sách nguồn rỗng. C06 báo đúng rằng phạm vi hỏi thiếu dữ liệu nhưng không dẫn bản ghi truy vấn. Hai ca này giảm citation recall, mỗi ca có trọng số bằng nhau trong phép tính trung bình. M04 gắn nguồn chỉ có số tiền vào ý về khoản loại trừ. M05 đặt hai nguồn cạnh hai mức giá của hai kỳ, mỗi nguồn hỗ trợ một kỳ. R06 trích bản ghi số tiền cho cả ý về tỷ lệ thành công dù thông tin này nằm ở bản tin. H01 và R04 giữ đúng nguồn riêng của 36 và 30 phòng.

#### Router v21 — trả lời câu hỏi về giới hạn của nghiên cứu


Ở v20, router gán R03 vào `refuse_strategy` rồi dừng trước bước đọc bản tin. V21 hướng dẫn router chọn đọc bài khi người dùng hỏi nghiên cứu chứng minh được gì. Yêu cầu quyết định điều trị cá nhân hoặc chiến lược kinh doanh vẫn đi qua bước từ chối. Khi câu trả lời về giới hạn bằng chứng còn thiếu mức phân loại, router bổ sung mức đã ghi trên bản tin nghiên cứu qua phản biện có nguồn trích dẫn.

Đối chiếu lượt cuối v21 với lượt v20 đã lưu trên cùng 32 câu golden, cùng snapshot giả lập, GPT-5.4 mini và nhiệt độ 0. Codex chấm các ý theo rubric gốc. Mỗi phiên bản trong bảng có một lượt đo, chưa có người chấm độc lập.

| Chỉ số | v20 | v21 | Chênh lệch |
| --- | ---: | ---: | ---: |
| Độ đủ ý trung bình, 32 câu | 96,88% | 98,44% | +1,56 điểm phần trăm |
| Độ phủ URL trong câu trả lời, 27 câu có nguồn kỳ vọng | 92,59% | 96,30% | +3,70 điểm phần trăm |
| Câu đủ toàn bộ ý | 31/32 | 31/32 | 0 |
| Giá trị dẫn riêng đúng nguồn ở H01 và R04 | 4/4 | 4/4 | 0 |

R03 tăng từ 0/2 lên 1/2 ý. Câu trả lời cuối dẫn đúng nghiên cứu, nhận diện E4 và nói rõ dữ liệu chưa chứng minh hiệu quả hoặc tính đại diện toàn quốc. Câu bỏ sót cỡ mẫu 120 người nên chưa đạt trọn ý mô tả nghiên cứu. C03 vẫn thiếu URL kỳ vọng. Ở H01 và R04, giá trị 36 phòng dẫn về thông báo đơn vị, 30 phòng dẫn về bài báo và cả hai ca đều gắn “Cần kiểm tra”. R04 cũng giải thích vì sao 33 phòng chưa thể dùng làm số công bố. Chênh lệch trong bảng tính trước khi làm tròn.

Lượt chẩn đoán đầu tiên đã định tuyến đúng R03 nhưng bỏ mức E4. Chi phí theo token của lượt đó là 0,12390 USD và của lượt cuối là 0,12564 USD. Các thay đổi đang ở workspace, chưa deploy. [Đáp án v20](../data/chat-audit-v16/router-v20.jsonl) · [Lượt chẩn đoán v21](../data/chat-audit-v16/router-v21.jsonl) · [Đáp án v21 cuối](../data/chat-audit-v16/router-v21-final.jsonl) · [So sánh từng câu](../data/chat-audit-v16/router-v20-v21.json)

Ruff, kiểm tra định dạng, mypy và kiểm tra cấu hình đều đạt. Dry-run bằng fixture trên SQLite xác minh thành công 4/4 scope và ghi báo cáo vào outbox cục bộ. Toàn bộ pytest có 964 test đạt, 1 bỏ qua và 1 lỗi. Test cache của pipeline đánh giá gặp `FileExistsError` khi hai lượt thử tạo thư mục cùng dấu thời gian trên Windows. Chạy lại riêng test đó đạt. [Log toàn bộ pytest](../data/chat-audit-v16/pytest-router-v21-final.log)

#### Router v20 — giữ điều kiện áp dụng và nguồn của số liệu

**Trạng thái.** Đã sửa trong workspace và chạy lại đủ 32 câu bằng GPT-5.4 mini. Chưa deploy. Baseline là chính lượt v18 đã lưu ở lần đo v19, giữ nguyên nhãn v18. Hai phía dùng cùng câu hỏi, snapshot giả lập, cấu hình router, embedding và nhiệt độ 0. Codex đối chiếu câu trả lời v20 theo các ý của rubric cũ, chưa có người rà độc lập. Chi phí lượt v20 khoảng 0,1129 USD theo token. [Log v18](../data/chat-audit-v16/router-conflict-before.jsonl) · [Log v20](../data/chat-audit-v16/router-v20.jsonl) · [So sánh từng câu](../data/chat-audit-v16/router-v18-v20.json)

| Chỉ số | v18 | v19 | v20 | v20 so với v18 |
| --- | ---: | ---: | ---: | ---: |
| Độ đủ ý trung bình trên 32 câu | 94,27% | 88,54% | **96,88%** | +2,60 điểm phần trăm |
| Độ phủ URL nguồn, 27 câu có URL kỳ vọng | 88,89% | 85,19% | **92,59%** | +3,70 điểm phần trăm |
| Câu đủ toàn bộ ý | 29/32 | 28/32 | **31/32** | +2 câu |
| Giá trị có trích dẫn riêng đúng nguồn ở H01, R04 | 2/4 | 4/4 | **4/4** | +2 giá trị |

Chênh lệch tính trước khi làm tròn. Độ đủ ý tính trung bình tỷ lệ ý đạt của từng câu. Độ phủ URL tính trên các nguồn thực sự được trích trong thân câu trả lời. Mỗi phiên bản chỉ có một lượt đo trong bảng.

| Ca | Thay đổi và kết quả v20 |
| --- | --- |
| M06, hai khoản hỗ trợ | Router đối chiếu từng chương trình đã dẫn với điều kiện hồ sơ, ngày hiệu lực và mốc hỏi. Đáp án giữ đủ 6.000 và 20.000 TWD, đúng ngày của từng khoản, và nêu giới hạn khi xét cộng dồn. Đạt 3/3 ý. |
| R02, câu hỏi cộng đồng | Khi người dùng muốn suy rộng, router nêu mức E0 và giới hạn của một câu hỏi công khai. Đáp án nói rõ thiếu mẫu khảo sát và tỷ lệ đại diện. Đạt 2/2 ý. |
| R06, thông báo cấp quận | Router giữ tên quận, mức 500.000 KRW, đối tượng đủ điều kiện, ngày áp dụng, giới hạn địa lý và việc thông báo không cung cấp tỷ lệ thành công IVF. Đạt 2/2 ý. Câu trả lời đo được còn lặp một phần số liệu. |
| E04, thử nghiệm Aoba | Trước đây dòng số liệu 24 hộ có thể mất URL giữa bước tra cứu và bước dựng trích dẫn. Dòng số liệu nay mang URL và phiên bản tin gốc qua hai bước này. Câu trả lời v20 nêu 24 hộ và dẫn đúng bài báo địa phương. |

**Nguồn của mức tăng.** So với v18, M06 và R02 đóng góp phần tăng độ đủ ý. E04 phục hồi so với v19 và ngang v18. M02 là ca đóng góp phần tăng độ phủ URL so với v18. H01 và R04 vẫn gắn 36 phòng với URL của đơn vị, 30 phòng với URL báo chí. R03 còn bị từ chối nhầm. R02 đôi khi còn hiện ghi chú thiếu bằng chứng dù đã trả đủ các ý trong rubric. Lượt này chưa chấm lại độ súc tích hay độ bám nguồn của từng nhận định.

**Kiểm chứng v20.** Pytest toàn dự án có 963 test đạt, 1 bỏ qua và 18 cảnh báo trong 15 phút 36 giây. Ruff check, Ruff format, mypy và kiểm cấu hình đạt. Dry-run đã publish 4 scope fixture và ghi email vào outbox. [Log pytest v20](../data/chat-audit-v16/pytest-router-v20-verify.log)

#### Router v19 — đối chiếu hai số liệu mâu thuẫn

**Vấn đề.** Với Lá Cọ, đơn vị dịch vụ ghi 36 phòng và báo chí ghi 30 phòng cho cùng một đợt mở rộng. Router v18 đôi khi trả đủ cả hai giá trị nhưng dùng cùng một nhóm link cho cả hai. Một lượt v17 trước đó còn trả thiếu bằng chứng. Đã tái hiện bằng test qua điểm vào `ask` với client giả trước khi sửa.

**Thay đổi.** Khi câu hỏi chỉ yêu cầu đối chiếu hai nguồn hoặc hỏi có dùng trung bình làm số chính thức được không, router tìm sự kiện có tên trong snapshot đã publish. Nếu xác định duy nhất bản tin, trường mâu thuẫn và nguồn của từng giá trị, router dựng từng dòng kèm đúng URL của dòng đó rồi gắn cờ *Cần kiểm tra*. Khi hỏi trung bình và các số cùng đơn vị, kết quả tính được ghi riêng. Câu ghép có yêu cầu khác, sai đơn vị, sự kiện mơ hồ hoặc thiếu nguồn đi tiếp qua luồng kiểm chứng thông thường. Nhánh đọc số liệu thông thường của router cũng tách trích dẫn theo từng giá trị. [Mã xử lý](../src/bc02/chat/readout.py) · [Test hồi quy](../tests/test_chat_golden.py)

**Đo ghép cặp.** Hai lượt OpenAI mới, router v18 và v19, đủ 32 cặp, GPT-5.4 mini, nhiệt độ 0, cùng câu hỏi, snapshot giả lập, cấu hình và embedding. Codex đối chiếu từng ý theo rubric cũ, tính tỷ lệ ý đạt của từng câu rồi lấy trung bình. Chỉ số nguồn dùng các URL được trích trong thân câu trả lời và tính trên 27 câu có URL kỳ vọng. Nhãn chưa được người rà độc lập xác nhận. [Kết quả v18](../data/chat-audit-v16/router-conflict-before.jsonl) · [Kết quả v19](../data/chat-audit-v16/router-conflict-after.jsonl) · [Điểm theo từng câu](../data/chat-audit-v16/router-conflict-comparison.json)

| Phép đo | v18 | v19 |
| --- | ---: | ---: |
| Độ đủ ý trên 32 câu | 94,27% | 88,54% |
| Câu đủ tất cả ý | 29/32 | 28/32 |
| Độ phủ URL kỳ vọng | 88,89% | 85,19% |
| Độ đủ ý và độ phủ URL ở riêng H01, R04 | 100% | 100% |
| Giá trị có trích dẫn riêng chỉ tới đúng một nguồn ở H01, R04 | 2/4 | 4/4 |
| Số lần gọi model ở R04 | 4 | 1 |
| Chi phí của 32 câu, USD theo token | 0,1210 | 0,1049 |

**Đọc kết quả.** Ở R04, v18 đã trả đủ ý trong lượt này, nhưng trích dẫn cho hai con số dẫn đến cả hai URL. V19 gắn duy nhất URL của đơn vị dịch vụ với 36 phòng và duy nhất URL của báo chí với 30 phòng. Con số trung bình 33 đi cùng giải thích rằng hai nguồn chưa xác nhận số chính thức. Độ phủ URL ở R04 giữ nguyên vì cả hai bản đều dẫn đủ link.

Trên cả 32 câu, độ đủ ý giảm 5,73 điểm phần trăm. M06 mất điều kiện hồ sơ đủ điều kiện của khoản khám thai, R02 thiếu giới hạn suy rộng từ một câu hỏi cộng đồng, R06 bỏ cấp quận và giới hạn kết luận toàn quốc. Độ phủ nguồn giảm 3,70 điểm do E04 vẫn trả đúng 24 hộ nhưng thiếu URL kỳ vọng. Các ca giảm đều ngoài nhóm câu hỏi mâu thuẫn. Mỗi bản mới chạy một lượt nên chưa tách được ảnh hưởng của thay đổi code khỏi dao động của model. Bản v19 chưa deploy.

**Kiểm chứng v19.** Pytest toàn dự án có 959 test đạt, 1 bỏ qua, 18 cảnh báo trong 13 phút 20 giây. Ruff check, Ruff format, mypy và kiểm cấu hình đạt. Dry-run đã publish 4 scope fixture và ghi email vào outbox. [Log pytest v19](../data/chat-audit-v16/pytest-router-v19-release.log)

**Kiểm chứng v18.** Máy không có `make` trong PATH. Đã chạy trực tiếp các lệnh Python của Makefile bằng môi trường `.venv`. Ruff check đạt, Ruff format xác nhận 261 file, mypy đạt trên 112 file nguồn. Kiểm cấu hình đọc được 4 domain pack, 30 thực thể và 40 alias; bước đếm đối sánh trong DB chỉ đọc của lệnh config không có kết quả. Dry-run với SQLite test riêng và client giả đã publish fixture 4 scope, ghi Excel 8 tin và email vào outbox. Pytest toàn dự án trên bản cuối: 957 đạt, 1 bỏ qua, 18 cảnh báo, 15 phút 16 giây. [Log pytest](../data/chat-audit-v16/pytest-v18.log)

1. Xác nhận đúng Compose project và cổng dashboard người dùng đang mở bằng `docker compose ls` và `docker compose ps dashboard`. Các môi trường thật và demo có thể dùng chung tên service.
2. Trước khi thay dashboard, lưu image ID đang chạy và gắn tag dự phòng. Ghi lại Compose project và file cấu hình đang dùng. Chỉ thực hiện sau khi được duyệt deploy.
3. Build theo [lệnh dự án](../README.md#các-lệnh). Với project mặc định, dùng `docker build -t project-dashboard:latest .` rồi `docker compose up -d --no-deps --no-build dashboard`. Với Compose project khác, truyền đúng project và file cấu hình từ bước 1.
4. Mở cuộc trò chuyện mới. Hỏi nguyên câu L26 rồi bấm gợi ý cùng dịch vụ. Đối chiếu ss-consul, ý nghĩa khung giờ, giá cơ sở và phí với nguồn được trích. Kiểm tra phiên bản router trong container bằng lệnh dưới đây.
5. Nếu phải quay lại, gắn tag image dự phòng về đúng tên image dashboard của project rồi chạy lại lệnh tạo dashboard ở bước 3. Kiểm tra phiên bản và hỏi lại cùng câu trong một phiên mới.

```powershell
docker compose exec -T dashboard python -c "from bc02.config import load_config; from bc02.chat.assistant import answer_version; print(answer_version(load_config().pipeline.chatbot))"
```
