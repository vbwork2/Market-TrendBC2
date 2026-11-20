# Theo dõi chủ đề trong BC02

## Sử dụng

1. Mở **Cập nhật của tôi**. Xem kỳ và giờ xuất bản của từng scope, sau đó chọn **Xem tất cả cập nhật** hoặc mở **Chủ đề** để tìm và theo dõi. Khi một scope bị giữ, trang hiển thị kỳ đang dùng của scope đó.
2. Chọn **Xem diễn biến**, mở **Bằng chứng** rồi dùng **Mở bằng chứng** để đối chiếu bài gốc. Trong hồ sơ có thể chọn hai kỳ để xem mốc tin và phần thay đổi. Thời điểm bài đăng và thời điểm phát hiện có nhãn riêng.
3. Chọn **Hỏi về chủ đề** hoặc **Hỏi về nội dung này**. Trang **Hỏi đáp** dùng tên người dùng để mở tùy chọn, memory và chỉ mục. Khung **Phạm vi hỏi đáp** trên đầu luồng chat cho biết chủ đề, scope, quốc gia và kỳ. Bấm câu hỏi gợi ý để gửi. **Bỏ phạm vi** hoặc **Cuộc trò chuyện mới** quay về hỏi đáp thường có memory. Có thể đặt phạm vi trong nút tùy chọn. Câu trả lời có thêm bảng số liệu đã kiểm chứng, câu hỏi tiếp và nút thử lại khi provider lỗi.
4. Mở **Số liệu thị trường** để xem giá, quy mô, chính sách, dịch vụ đã kiểm chứng theo loại và quốc gia, ma trận độ phủ và link nguồn. Chọn một dòng để thêm vào bản tổng hợp hoặc hỏi tiếp. Trong hồ sơ chủ đề, tab **Luồng thông tin** cho biết nhóm nguồn nào đăng trước, tin đi qua những trang và ngôn ngữ nào. Vai trò nguồn cấu hình trong `config/discourse.yaml`. Chi tiết ở [giá trị sản phẩm đợt 2](product_value_v2.md).
5. Chọn **Thêm vào bản tổng hợp** trên thẻ cập nhật hoặc mốc tin. Trong **Báo cáo → Bản tổng hợp**, đổi thứ tự, bỏ mục, thêm ghi chú riêng và tải Markdown UTF-8. Mục **Báo cáo** cùng trang có Excel bốn sheet, email xem trước, mục Điều đáng chú ý và phần Chủ đề và thay đổi trong kỳ.

Khi bật workspace chủ đề, thanh bên có bảy trang trong nhóm **Đọc thị trường** gồm **Tổng quan**, **Của tôi**, **Xu hướng**, **Thị trường**, **Tin & nguồn**, **Hỏi đáp** và **Báo cáo**. Nhóm **Quản trị** có **Luồng thông tin** và **Vận hành hệ thống**. Chọn mục ngay dưới tiêu đề trang để mở từng chức năng. **Hồ sơ của tôi** và **Rà soát diễn ngôn** xuất hiện khi bật trong cấu hình. Link `?page=` mở trực tiếp chức năng tương ứng. **Tổng quan → Tổng quan nhanh** là mục mở đầu theo cấu hình hiện tại.

Mọi trang mở trong workspace theo artifact đã duyệt, kể cả link `?page=` cũ.
Thanh bên và đầu trang Streamlit cũ không còn hiện, kể cả lúc tải trang. Chọn
tuần, chủ đề, chỉ số hoặc dòng tin để cập nhật các bảng và mở ngăn chi tiết.
Trang cần thao tác Streamlit hiện nội dung đó ngay dưới tiêu đề trang của
workspace. Ví dụ là hỏi chatbot, tải Excel và email, lưu hồ sơ, theo dõi chủ đề
hay chạy pipeline. **Báo cáo** giữ phần đọc kỳ ở trên, phần tải tệp và email ở
dưới. **Bản tổng hợp**, **Cập nhật của tôi**, **Hồ sơ của tôi** và **Chủ đề**
có nút quay lại trang mẹ.

**Hỏi đáp** mở thẳng cuộc trò chuyện trong giao diện của mockup. Ô nhập ở chân
khung dùng cho cả câu đầu và các câu tiếp theo. Trong khi AI tìm và kiểm chứng,
trang hiển thị bước đang chạy. Câu trả lời đã kiểm chứng hiện dần rồi hiển thị
thẻ nguồn. Nếu bạn gửi trước khi nhập tên, câu hỏi
chờ bên ô **Người dùng** rồi tự gửi khi nhập tên. Câu hỏi đã gửi từ ngăn chi
tiết tin cũng được xử lý theo luồng này.
Bốn gợi ý mở đầu lấy nguyên văn các ca `a04`, `a12`, `a14` và `a05` trong bộ
golden 49 câu. Lượt đánh giá ngày 12/11/2026 trả lời các ca này và dẫn đúng
nguồn đã xuất bản. [Kết quả đánh giá chatbot](chatbot_rag_research.md)
**Vận hành hệ thống** là một trang gồm đủ chức năng trước đây: Vận hành (chạy
pipeline, tiến độ, theo dõi thị trường, nhật ký), Thu thập dữ liệu, Kho bài đã
cào, Xử lý AI, Kiểm tra xuất bản, Rà soát diễn ngôn khi bật và Giới thiệu.
Hàng nút dưới tiêu đề cuộn tới từng mục. Link cũ tới từng trang quản trị mở
trang này và cuộn tới mục tương ứng. Mở trang không chạy job nào.
Thêm `?layout=native` vào đường dẫn để mở bố cục Streamlit cũ khi cần đối chiếu.
[Mockup đã duyệt](https://claude.ai/artifact/NT2Tmm57tk5fU29DBVUb2V)

Trên desktop, bấm **Thu gọn** cạnh đường dẫn ở đầu trang để chuyển thanh bên
thành dải điều hướng hẹp. Rê chuột lên từng nút để đọc tên trang đầy đủ. Nút
**Mở rộng** khôi phục danh sách có tên đầy đủ. Trang đang xem và bộ lọc trong
trang giữ nguyên khi đổi chế độ.
Nút **Tìm trang** ở góc phải thanh đầu trang mở danh sách chức năng đang bật.
Nhập tên để lọc và chọn một trang để chuyển trực tiếp.

Tiêu đề trang hiển thị tên chức năng đang mở. Trong **Danh sách tin**, mở **Bộ
lọc dữ liệu** để chọn khoảng ngày đăng hoặc các điều kiện về kỳ, scope và quốc
gia. Chọn một dòng trong bảng để mở thẻ tóm tắt, nguồn và phản hồi. Mục **Chi tiết**
trong thẻ cho biết mức liên quan và bằng chứng.
Trong **Báo cáo**, mục **Giao báo cáo định kỳ** đọc trạng thái tuần từ sổ giao,
cho biết kênh giao và bản ghi có dùng cùng snapshot với bản xem trước hay không.
Các quy ước giao diện nằm trong [hệ thiết kế](../DESIGN.md).

Ngày 20/11/2026, lượt kiểm tra `market-reading-v2` trên dữ liệu thật dùng lại bản
đã lưu cho kỳ 09–15/11/2026 vì snapshot của cả bốn scope khớp. Chi phí lượt kiểm
tra là 0 USD. Bản lưu có chi phí 0,0063234 USD, ba nhận định và 227 từ tóm tắt
qua kiểm chứng. Bản lưu chưa có luận điểm đủ điều kiện hiển thị.

Theo dõi dùng chung trong workspace ở `data/topic_workspace.db`. Bản nháp và hội thoại nằm trong phiên Streamlit. Tải Markdown trước khi tải lại trang. Trong Docker, volume `dashboard_data` giữ trạng thái theo dõi qua lần dựng lại container.

## Hồ sơ của tôi (A1)

Bật `dashboard.personal_assistant` trong `config/pipeline.yaml` cùng với `dashboard.topic_workspace`, áp dụng migration `0010` và khởi động lại dashboard. Tab **Hồ sơ của tôi** ở cuối nhóm **Theo dõi thị trường**. Nhập cùng tên đã dùng trong **Hỏi đáp**. Tên do người dùng tự khai và hệ thống không xác thực danh tính. Mọi người dùng cùng tên sẽ dùng chung dữ liệu của tên đó.

1. Chọn vai trò, scope, quốc gia, loại số liệu hoặc mức chi tiết rồi bấm **Lưu hồ sơ**. Có thể bỏ trống từng mục.
2. **Cập nhật của tôi** đặt tin khớp hồ sơ lên nhóm **Phù hợp với bạn** theo điểm sẵn có. Tin còn lại nằm bên dưới. Đổi bộ lọc trong phiên để thu hẹp toàn bộ danh sách. **Số liệu thị trường** áp dụng bộ lọc từ hồ sơ ngay khi mở.
3. Sau 5 sự kiện trong 30 ngày cùng scope, quốc gia hoặc loại số liệu ngoài hồ sơ, tab **Hồ sơ của tôi** hiện một nút gợi ý tương ứng. Chọn nút để thêm vào hồ sơ. Các sự kiện gồm mở hồ sơ chủ đề, mở thẻ bằng chứng, thêm tin vào bản tổng hợp và theo dõi chủ đề.
4. Mở **Xóa dữ liệu cá nhân**, xác nhận rồi bấm **Xóa dữ liệu** để xóa các bản ghi trợ lý của tên đang dùng. Hỏi đáp tiếp tục quản lý memory trong phần tùy chọn của trang.

Chatbot dùng scope, quốc gia và loại số liệu quan tâm trong khối memory của bước định tuyến. Lịch dọn hằng ngày của scheduler áp dụng thời hạn cho các sự kiện và câu hỏi. Quyết định lưu trữ nằm trong [sổ quyết định](open_decisions.md#quyết-định-đã-chốt).

Để rollback, đặt `dashboard.personal_assistant: false` và `assistant.summary.enabled: false`, rồi khởi động lại. Giữ migration `0010` để bảo toàn dữ liệu đã lưu.

### Kiểm chứng Phase 0–1 ngày 18/11/2026

Windows chặn chạy `make.exe` bằng Application Control. Các lệnh Python tương đương chạy từ thư mục dự án, dùng `.venv\Scripts\python.exe`.

| Lệnh (sau đường dẫn Python) | Kết quả |
| --- | --- |
| `-m ruff check .`, `-m ruff format --check .`, `-m mypy` | Đạt cả ba |
| `-m bc02.cli config` | Hợp lệ 4 domain pack |
| `-m pytest -q --basetemp=data/pytest-assistant-full` | 572 ca đạt. Ca PostgreSQL chạy riêng. |
| `-m pytest -q tests/test_assistant_profile.py tests/test_config.py tests/test_pipeline.py tests/test_product_workspace.py tests/test_design_system.py --basetemp=data/pytest-assistant-final` | Sau lần sửa giao diện cuối, 50 ca đạt. Ca PostgreSQL chạy riêng. |
| `-m pytest -q "tests/test_assistant_profile.py::test_assistant_migration_round_trip[postgresql]"` | Đạt trên PostgreSQL 16/pgvector trong container tạm. Đặt `BC02_MIGRATION_TEST_DATABASE_URL` vào DB test mới trên loopback để chạy lại. SQLite đạt trong suite chính. |
| `-m bc02.cli dry-run` | Bản config fixture bật A1, DB SQLite test và outbox riêng. Cả 4 scope xuất bản. Excel có 3 sheet và khớp tệp đính kèm trong outbox. |

Chrome fixture kiểm tra trang hồ sơ ở 1440, 1024 và 390 px, cả sáng và tối. Mở chủ đề, mở bằng chứng, thêm vào bản tổng hợp và theo dõi đều ghi sự kiện. Đã đối chiếu các thành phần trong preview. Chưa đo với dữ liệu thật, chi phí provider thật hoặc người dùng pilot.

## Giai đoạn 2–3. Tổng quan nhanh và cập nhật khi vắng

- **Tổng quan nhanh** đọc kỳ đã xuất bản gần nhất của từng scope. Số liệu mới đếm các khóa scope, quốc gia, loại, thực thể và đơn vị lần đầu xuất hiện. **Đang được nhắc nhiều** mặc định lấy tối đa 5 tin trong 7 ngày lịch tính đến ngày chốt kỳ theo múi giờ báo cáo. Thứ tự dựa trên số nhóm nguồn, số nguồn độc lập và ngày đăng.
- Khi bật `dashboard.personal_assistant` và đã nhập tên, trang đầu tiên trong hai trang **Tổng quan nhanh** và **Cập nhật của tôi** ghi lượt ghé một lần trong phiên. Nếu vắng ít nhất 12 giờ theo cấu hình mặc định, khối cập nhật thống kê tin mới và số liệu đổi qua các kỳ đã bỏ lỡ. Hồ sơ lọc danh sách mục đáng chú ý. **Đã xem** ẩn khối ở cả hai trang trong phiên. Kỳ cũ thiếu giờ xuất bản hiển thị nhãn **Theo tuần kỳ**.
- Mức bằng chứng E0–E4 được tính từ metadata của tin đã xuất bản. Nhãn và lý do hiển thị trên thẻ, số liệu và trích dẫn chatbot. Cờ rà soát hiển thị riêng với nhãn **Tiêu điểm** trên dashboard. Quy tắc ở [I2](intelligence_implementation_instructions.md#33-i2-mức-bằng-chứng).
- Đặt `dashboard.start_page: about` để mở **Giới thiệu** khi bắt đầu phiên. Đặt `dashboard.personal_assistant: false` để tắt khối cập nhật cá nhân. [Bảng theo dõi hai kỳ pilot](mvp_status.md#theo-dõi-hai-kỳ-pilot).

Tóm tắt thị trường tuần qua cần bản đã kiểm chứng từ I6. Khối cập nhật đếm câu hỏi đã có câu trả lời kể từ A4.

### Kiểm chứng ngày 19/11/2026

| Lệnh hoặc kiểm tra | Kết quả |
| --- | --- |
| `make lint`, `make config` | Ruff, mypy đạt. 4 domain pack hợp lệ. |
| `make test PYTEST_ARGS="--basetemp=data/pytest-phase23-verified --tb=short"` | 593 ca đạt, bỏ qua ca migration cần URL PostgreSQL test. Các ca liên quan được chạy lại sau khi chỉnh cách hiển thị cờ và cách đếm quốc gia. |
| `make dry-run` với fixture, DB SQLite test và outbox riêng | Cả 4 scope qua gate. Excel 3 sheet khớp tệp đính kèm email trong outbox. |
| PostgreSQL 16/pgvector tạm | Migration và thao tác ghi lượt ghé qua kiểm tra. Lượt đến muộn giữ nguyên mốc mới hơn. |
| `make build` và Compose `--dry-run up -d --no-build` | Hai tag image được tạo. Compose lên kế hoạch chạy đủ dịch vụ trên cấu hình pilot. |
| Chrome với fixture tại 1440, 1024 và 390 px, sáng và tối | Tổng quan nhanh có đủ các khối đang triển khai và không tràn ngang. Đối chiếu thẻ KPI, panel và thông báo với preview của design system. |

## Giai đoạn 4–5. Câu hỏi chờ, thực thể và Chuẩn bị nhanh

- Trong **Hỏi đáp**, chọn **Báo tôi khi có thông tin** nếu chưa đủ dữ liệu hoặc **Theo dõi câu hỏi này** nếu đã có câu trả lời. Câu hỏi lưu sau khi che PII, hết hạn theo `assistant.watch.days`. **Cập nhật của tôi → Câu hỏi của bạn** hiện câu đã có trả lời trước, kèm nguồn và nút **Hỏi tiếp** hoặc **Bỏ theo dõi**.
- Sau khi chỉ mục của lượt xuất bản sẵn sàng, hệ thống so khớp embedding với tin mới đúng phạm vi. Mỗi câu cùng một lượt chỉ gọi chatbot tối đa một lần. Lượt tự kiểm tra dùng hạn mức chatbot theo ngày. Lệnh chạy tay là `make watch-recheck` hoặc `make watch-recheck WATCH_ARGS="--run-id <id>"`. **Vận hành** chỉ hiện số đếm theo scope, quốc gia và loại số liệu.
- **Số liệu thị trường** có bộ lọc **Thực thể** và cột **Thực thể chuẩn**. Cập nhật tên hoặc alias trong `config/entities.yaml`, tăng `version` và dùng `make config` để kiểm tra số mục, alias và số facts khớp trong snapshot hiện tại. Chỉnh file có hiệu lực lúc đọc dữ liệu. Để rollback phần thực thể, để `entities: []`.
- Sau publish, **Vận hành → Gợi ý thực thể** hiện tên chưa khớp và hai tin ví dụ. `make entity-suggest` tính lại từ kho đã xuất bản bằng BGE-M3. Người dùng quyết định alias nào được đưa vào YAML.
- Trong **Bản tổng hợp → Chuẩn bị nhanh**, nhập mục tiêu. Có thể sửa bộ lọc gợi ý rồi bấm **Tạo bản nháp**. Phần chuẩn bị dùng số liệu, thay đổi, nguồn và khoảng trống trong phạm vi. Giữ được các mục đã chọn, chỉnh các phần đã tạo và tải Markdown UTF-8. Khi chưa có tóm tắt chủ đề đã kiểm chứng, phần **Tình hình hiện tại** dùng các mục đáng chú ý.
- Đặt `dashboard.personal_assistant: false` để tắt các thao tác A4 và A5 trên dashboard cùng job A4 sau publish. Giữ schema `0010` để bảo toàn dữ liệu trợ lý cá nhân đang lưu.

### Kiểm chứng giai đoạn 4–5 ngày 19/11/2026

| Lệnh hoặc kiểm tra | Kết quả |
| --- | --- |
| `make lint` | Ruff và mypy đạt. |
| `make config` | 4 domain pack, 30 thực thể và 40 alias hợp lệ. Kiểm tra chỉ đọc từ container tạm đếm 29 facts khớp trong snapshot pilot. |
| `make test PYTEST_ARGS="--basetemp=data/pytest-phase45-full --tb=short"` | 607 ca đạt, 1 ca migration PostgreSQL tùy môi trường bỏ qua. |
| `pytest -q tests/test_assistant_watch.py tests/test_assistant_prep.py tests/test_entities.py` | 18 ca đạt, gồm kiểm tra lỗi A4 sau publish. Hai ca AppTest liên quan đều đạt khi chạy lại sau khi chỉnh nhãn và định dạng ngày. |
| `make dry-run` với fixture, DB SQLite test và outbox riêng | 4 scope qua gate. Excel 3 sheet khớp tệp đính kèm. |
| Chrome với fixture tại 1440, 1024 và 390 px, sáng và tối | Kiểm tra Câu hỏi của bạn, bộ lọc Thực thể và Chuẩn bị nhanh. Các trang không tràn ngang. |
| `make build` | Dựng đủ hai tag image local. A4 đã kiểm tra bằng client giả. Chi phí và hiệu quả trong kỳ thật thuộc kiểm chứng pilot. |

## Giai đoạn 6–7. Tóm tắt theo kỳ và chatbot agent

- **Tình hình hiện tại** hiện ở tab Diễn biến của hồ sơ chủ đề khi bật `assistant.summary.enabled`. Mỗi câu trỏ về phiên bản tin đã publish. Nếu kỳ mới lỗi kiểm chứng, hồ sơ dùng bản đạt gần nhất và hiện tuần của bản đó. Người dùng đã nhập tên có dấu đọc để phân biệt câu có nguồn mới. Hạn mức riêng của A3 là 0,50 USD cho một lượt tóm tắt.
- **Tóm tắt thị trường tuần qua** hiện trên Tổng quan nhanh và trong báo cáo có đúng bộ snapshot của kỳ. Hạn mức là 0,30 USD. Lỗi hoặc cạn ngân sách hiện tại trang **Vận hành**. Báo cáo vẫn tạo được. Trong Docker Compose, worker đọc file theo dõi chủ đề qua volume dashboard gắn chỉ đọc để ưu tiên các chủ đề đang theo dõi.
- Excel giữ thứ tự cột BRD, thêm Mức bằng chứng vào cuối Danh sách tin, thêm Thực thể chuẩn và Mức bằng chứng ở Số liệu thị trường, và thêm sheet Thực thể. Email dùng cùng snapshot và có **Nên tìm hiểu thêm** khi code phát hiện khoảng trống hoặc mâu thuẫn. `delivery.outbox_only: true` giữ giao báo cáo pilot trong outbox.
- `chatbot.agent.enabled` mặc định tắt. Khi bật, chatbot tra cứu bằng 12 hàm chỉ đọc, kiểm câu trả lời và ghi tên công cụ, ID context và chi phí vào audit. Hạn mức 6 lần gọi công cụ, 8 lượt model, 0,10 USD mỗi câu và 3 USD/ngày. Router mặc định dùng `chat-v8`, agent dùng `chat-agent-v6`.
- Cả hai chế độ kiểm tra từng câu theo nguồn đã dẫn và rà các ý được hỏi mà dữ liệu còn có thể trả lời. Lượt sửa giữ nội dung đã kiểm chứng nếu bản sửa kém hơn. Khi nguồn thiếu dữ kiện cụ thể như đơn vị hoặc thời điểm, câu trả lời nêu ngay chỗ thiếu. Dòng nhắc AI hiển thị một lần dưới ô nhập Hỏi đáp.
- Đã kiểm tra ca từ chối y khoa và chiến lược, công cụ lạ, tham số sai, giới hạn lượt/ký tự/chi phí, loại snapshot bị gate giữ, prompt injection và audit bằng client giả. Phần đối chiếu groundedness và trích dẫn giữa hai chế độ vẫn chờ chạy golden set và 30 câu pilot đã che PII. Workspace có golden set 49 câu và đang thiếu mẫu 30 câu pilot đã gán nhãn.
- Ngày 20/11, `chat-agent-v2` đạt 10/32 câu golden, tăng từ 6/32 ở v1. V2 báo tên trường và mã lỗi khi tham số sai, đồng thời tính chênh lệch cho hai giá trị nguyên cùng đơn vị. V3 lấy bằng chứng ban đầu từ snapshot đã xuất bản trước khi hỏi model có cần gọi thêm công cụ. Câu có kỳ xác định chỉ dùng các tuần được nêu. Ngày thiếu năm dùng năm được ghi trong cùng nhóm ngày hoặc năm theo mốc hỏi. Câu hỏi về kỳ trống dừng trước khi gọi model. Số đếm theo chủ đề kèm link của các tin đã được đếm, giới hạn theo `chunk_top_k`.
- V3 đạt 17/32 câu, 11 một phần và 4 sai trên đúng bộ giả lập và model của v2. Hai ca so giá qua kỳ và hỏi kỳ trống đạt. Chi phí giảm từ 0,0581 USD xuống 0,0347 USD. Kết quả chấm từng ca lưu cục bộ ở `data/validation-20261120/golden-agent-v3-20261120-ket-qua.md`. Còn chờ đối chiếu với router và tập pilot có nhãn người.

**Vận hành và rollback.** `make topic-summaries` dùng cấu hình đang bật, có thể chỉ định `SUMMARY_ARGS="--run-id <id>"`. Tắt A3 bằng `assistant.summary.enabled: false`, tắt tóm tắt tuần bằng `delivery.market_summary.enabled: false`, về mẫu Excel/email 15/11 bằng `delivery.extra_sections: false` và về router bằng `chatbot.agent.enabled: false`. Migration `0011_market_summaries` chỉ thêm bảng nên có thể để nguyên khi tắt cờ.

| Kiểm chứng 19/11/2026 | Kết quả |
| --- | --- |
| `make lint`, `make config` | Ruff, formatter, mypy và cấu hình đạt. Có 4 domain pack, 30 thực thể và 40 alias. Lượt `config` trên Windows chưa đọc được số facts khớp từ DB thật. |
| `pytest -q tests/test_signals.py tests/test_chat_agent.py` | 17 ca đạt với client giả. |
| `make dry-run` | 4 scope qua gate và 8 tin trong báo cáo. Excel 4 sheet khớp từng byte với tệp đính kèm email trong outbox. Chạy được trên SQLite và PostgreSQL 16/pgvector thử nghiệm. |
| Chrome fixture, 1440, 1024 và 390 px, sáng và tối | 18 lượt kiểm tra Tổng quan nhanh, hồ sơ chủ đề và trả lời agent. Các khối mới có nguồn, không tràn ngang. Đã đối chiếu panel và kiểu chữ với `design-system/preview.html`. |

Dữ liệu, chi phí provider thật và kết quả pilot vẫn chờ kiểm chứng. Container PostgreSQL thử nghiệm đã được dọn sau dry-run. Lượt kiểm chứng dùng image có sẵn.

## Dữ liệu và vận hành

- ID chủ đề gồm scope và mã trong domain pack. Hồ sơ đọc phiên bản đã publish theo scope, story và run. Dữ liệu cũ thiếu giờ xuất bản thực tế vẫn dùng được trong báo cáo kỳ. Truy vấn “đã biết tại T” yêu cầu thời điểm xuất bản thực tế đã ghi nhận.
- Mốc là tin đã xuất bản và đã khử trùng theo story. Số link không được dùng để tính số xác nhận độc lập. Kho dữ liệu hiện chưa có quan hệ đính chính hoặc nhóm sự kiện được rà soát để hiển thị.
- Phiên bản mới ghi ID bài nguồn vào JSON của enrichment hiện có. Phiên bản cũ thiếu ID dùng tầng tóm tắt. Chỉ mục tự chạy sau publish và dịch. Lượt xử lý sau thử lại tác vụ pending theo `chatbot.index_attempts`. Số tin đủ điều kiện và đã index của mỗi scope được ghi trong `chat_index.coverage` của lượt xử lý. Sau khi xử lý nguyên nhân lỗi, dùng `make index` hoặc `.venv\Scripts\python.exe -m bc02.cli index` để dựng lại thủ công với embedding đã duyệt.
- Excel và email xem trước cùng dùng các run đã chọn. Markdown là bản nháp local. Mẫu gửi chính thức tiếp tục theo quyết định D2.
- Revision của code là `0011_market_summaries`. Tắt `dashboard.topic_workspace` trong `config/pipeline.yaml` rồi khởi động lại để ẩn nhóm Theo dõi thị trường và phần phạm vi trong Hỏi đáp, và dừng tự động lập chỉ mục sau publish. File theo dõi vẫn lưu trên máy để dùng lại khi bật.

## Demo với dữ liệu fixture

PowerShell tại thư mục dự án. Chọn DB mới có chữ `test` và khác `DATABASE_URL`.

```powershell
$env:TEST_DATABASE_URL = 'sqlite:///data/bc02_product_demo_test.db'
.venv\Scripts\python.exe -m bc02.cli dry-run
$env:BC02_FIXTURE_DEMO = '1'
.venv\Scripts\python.exe -m streamlit run src/bc02/dashboard/app.py --server.address 127.0.0.1 --server.port 8514
```

Mở [Streamlit fixture](http://127.0.0.1:8514/?page=T%E1%BB%95ng%20quan%20k%E1%BB%B3). Trang đánh dấu fixture. Luồng hỏi trong QA dùng entrypoint truyền client giả trực tiếp vào ứng dụng. Provider thật bị khóa trong chế độ fixture. Gỡ `BC02_FIXTURE_DEMO` khi quay về dashboard thường.

## PV-03 và pilot người dùng

Bật `dashboard.discourse_review` để mở **Rà soát diễn ngôn** ở cuối nhóm Theo dõi thị trường. Chọn topic và nhận định, đối chiếu bản tiếng Việt với bài gốc, rồi tải phiếu JSON. Mỗi người gán nhãn độc lập. Tải hai phiếu cùng tập phiên bản để xem đồng thuận theo ngôn ngữ. Precision khung yêu cầu phiếu đối soát đánh dấu `adjudicated`. Nhãn đã đối soát mở được tới bằng chứng trong khu vực review.

| Khung | Ví dụ gán | Phản ví dụ |
| --- | --- | --- |
| Chi phí và khả năng tiếp cận | Giá gói, mức chi trả hoặc điều kiện sử dụng | Chỉ nêu tên gói |
| Tiện nghi và trải nghiệm | Cơ sở vật chất, thời gian chờ hoặc trải nghiệm sử dụng | Chỉ nêu giá |
| An toàn và chất lượng | Tiêu chuẩn, giám sát chất lượng hoặc sự cố | Khen dịch vụ chung chung |
| Vai trò gia đình | Vai trò chăm sóc hay phân công trong gia đình | Chỉ nhắc gia đình là đối tượng dịch vụ |
| Điều kiện làm việc và nhân sự | Đào tạo, ca làm, biên chế | Chỉ liệt kê tên cơ sở |
| Quản lý và chính sách | Quy định, thủ tục hoặc chương trình quản lý | Quy tắc nội bộ của gia đình |

Gán nhiều khung nếu có bằng chứng tương ứng. Dùng `other` khi có khung rõ ngoài bảng, dùng `unclear` khi thiếu chứng cứ. Lập trường gắn với nhận định đích. Rà soát mâu thuẫn trên cùng chủ thể, đơn vị, thời điểm và điều kiện. Bài đăng lại cần chứng cứ dẫn lại. Với VI/KO/JA/ZH/EN, giữ đơn vị và điều kiện ở bản gốc, dùng người rà soát song ngữ và giữ bài cùng sự kiện trong cùng split.

Fixture kiểm tra công cụ và ranh giới dữ liệu. Chưa có holdout nhãn người PV-03/PV-04, đối soát theo lát ngôn ngữ hoặc phê duyệt phát hành artifact. Hồ sơ người đọc hiện không có tab Góc nhìn. Chưa chạy pilot PV-01/PV-02 hoặc đo mục tiêu giảm 30% thời gian tác vụ. Bộ ca đánh giá giữ riêng đầu vào, tiêu chí đáp án và metadata. [Langfuse Datasets](https://langfuse.com/academy/datasets)

## Bằng chứng kiểm thử local 14/11/2026

- Baseline bắt đầu trên nhánh `feat/product`, HEAD `f2c20c8`, có sẵn thay đổi staged, unstaged và tài liệu chưa theo dõi. Giữ nguyên index Git. Lint, format, mypy và config baseline đạt. Lần pytest baseline chi tiết xác định điểm chờ tại socket nội bộ của Streamlit AppTest trên Windows.
- Shell Windows thiếu `make`. Lệnh Python tương đương cho ruff, format, mypy và config đều đạt. Suite pytest chạy 546 ca đạt. Lần kiểm tra tập trung sau thay đổi cuối về phiên bản nguồn có 65 ca đạt. Streamlit AppTest cần loopback nội bộ của Windows; fixture vẫn chặn kết nối mạng của ứng dụng.
- Dry-run xuất bản đủ bốn scope trên SQLite và PostgreSQL 16/pgvector test cách ly. Email và Excel được tạo qua outbox.
- Chrome chạy luồng từ cập nhật, mở hồ sơ bằng Enter, bảng bằng chứng, hỏi qua client giả và tải Markdown tại 1440, 1024 và 390 px, cả light và dark. Ảnh fixture lưu trong `data/product-qa`.
- Trên 6 lượt Chrome fixture, thời gian mở trang và thấy nút cập nhật khoảng 1,51–2,39 giây. Thời gian từ gửi câu hỏi đến thấy trả lời giả khoảng 0,84–0,90 giây. Phép đo gồm trình duyệt và rerun Streamlit, với SQLite fixture.
- Tầng đọc không cache của PostgreSQL 16/pgvector có 5 truy vấn SQL, trung vị khoảng 206 ms qua 5 lần trên 8 dòng fixture. Dựng chỉ mục tạo 8 tài liệu tin và 5 đoạn nguồn. Chạy lại tạo 0 tài liệu và 0 đoạn mới.
- Còn thiếu số đo peak RAM/VRAM, độ trễ và chi phí provider thật, độ phủ trên kho thật và kết quả holdout nhãn người. Fixture không dùng để suy ra các chỉ số này.

## Đánh giá gộp tin đa ngôn ngữ I8

1. Chạy `make cluster-label-export` hoặc `.venv\Scripts\python.exe -m bc02.cli cluster-label-export`. Lệnh đọc liên kết đã qua publish gate, embedding bài đã lưu, tiêu đề, ngày và bản tóm tắt snapshot hiển thị bằng tiếng Việt. Hai liên kết cùng một snapshot có thể mang cùng tóm tắt. Dùng tiêu đề, ngày và nguồn để xác định chúng có cùng sự kiện. Lệnh yêu cầu đủ 200 cặp trong khoảng cosine 0,65–0,90, gồm ít nhất 80 cặp khác ngôn ngữ. CSV nằm trong `data/labels` cục bộ.
2. Người rà soát điền `same` nếu hai nguồn mô tả cùng sự kiện, hoặc `different` nếu chỉ chung chủ đề, đơn vị hay thực thể. Giữ nguyên ID và số dòng.
3. Chạy `make cluster-evaluate` hoặc `.venv\Scripts\python.exe -m bc02.cli cluster-evaluate`. Kết quả mặc định ở `data/evaluation/cluster_merge.json`. Dùng `--dataset` để chỉ định CSV và `--output` cho đường dẫn đầu ra mới. Hai lệnh bảo vệ đầu ra đã có để giữ nhãn/kết quả cũ.
4. Báo cáo so baseline cosine 0,88 với gom nội ngôn ngữ ở 0,88, sau đó nối cụm khác ngôn ngữ ở 0,65–0,85 khi cách ngày xuất bản tối đa 14 ngày và cùng thực thể chuẩn hoặc cùng số liệu đã xác minh nguồn. Số liệu khớp theo thị trường, loại fact, giá trị và đơn vị. Báo cáo precision/recall chung và riêng cặp khác ngôn ngữ. Các ngưỡng quét là lựa chọn thử nghiệm.
5. Với phương án đạt cả hai điều kiện định lượng trong I8, rà soát top 10 của bốn kỳ gần nhất. Để duyệt phương án, cần kiểm tra từng cụm ở top 10 và nguồn mới được nối vào cụm. Ghi số ca gộp nhầm, dự toán chi phí xử lý lại và experiment card trước khi cân nhắc đổi `story_merge`. [Ngưỡng I8](intelligence_implementation_instructions.md#39-i8-gộp-tin-khác-ngôn-ngữ), [mẫu experiment card](research_plan.md#6-experiment-card-bắt-buộc), [nghiên cứu phương pháp](https://arxiv.org/abs/1809.00540)

## Kiểm chứng TODO ngày 19/11/2026

| Kiểm tra | Kết quả |
| --- | --- |
| `python -m ruff check .`, `python -m ruff format --check .`, `python -m mypy` | Đạt. Dùng Python trong `.venv` vì Windows Application Control chặn `make.exe` có sẵn. |
| `python -m pytest -q -p no:cacheprovider --basetemp=data/pytest-todo-final-20261119` | 633 đạt, 1 bỏ qua vì chưa có `BC02_MIGRATION_TEST_DATABASE_URL`, 18 cảnh báo Pandas. Test launcher dùng SQLite và kiểm chứng mã thoát từ thư mục ngoài repo. Phép đếm facts khi chạy `config` dừng chờ kết nối PostgreSQL sau 3 giây. |
| `python -m bc02.cli config` | 4 domain pack, 30 thực thể, 40 alias. Đếm facts khớp trên kho thật chưa thực hiện được. |
| `python -m bc02.cli dry-run` | DB SQLite test, client giả, 4 scope qua gate, 4 tóm tắt chủ đề xác minh và 8 tin. Dry-run cô lập dưới `data/todo-dry-run` tạo Excel 4 sheet và tệp đính kèm email giống Excel từng byte, qua outbox cục bộ. |
| Chrome headless fixture | 42 lượt kiểm tra ở 1440/1024/390 px × sáng/tối. Bao phủ Tổng quan nhanh, cập nhật A2, câu hỏi chờ A4, bộ lọc thực thể, chuẩn bị A5, hồ sơ A3 và chatbot agent với nguồn/mức bằng chứng. Không tràn ngang ở trang hoặc khối được kiểm tra. Màu nền và Inter khớp token trong preview. Ảnh và số đo cục bộ ở `data/todo-chrome-20261119`. |
| Thời gian từ mở trang đến thấy nội dung fixture mục tiêu | **Cập nhật của tôi** 0,41–0,57 giây. **Tổng quan nhanh** 0,57–2,26 giây, lần đầu 2,26 giây. Mốc 14/11 là 1,51–2,39 giây cho cập nhật. Các lượt ở lần này dùng lại tiến trình Streamlit và đợi khối câu hỏi chờ hoặc tóm tắt thị trường, nên số đo chưa đủ để kết luận cải thiện so với mốc cũ. |

Qua DB fixture SQLite, lệnh đọc được 5 bài thuộc snapshot fixture và báo thiếu cặp để đạt hạn mức xuất. Kiểm thử bộ embedding tổng hợp xác nhận xuất đủ 200 cặp và ít nhất 80 cặp đa ngôn ngữ. `cluster-label-export` với cấu hình pilot chưa đọc được PostgreSQL, do đó chưa có CSV thực để gán nhãn.

Chưa có kết quả đánh giá gộp tin có nhãn, đối chiếu chatbot trên golden set 49 câu và 30 câu pilot đã che PII, bộ 100 facts/60 mức bằng chứng/30 bản A3 do người dùng rà soát, hoặc chi phí provider thật. Hai chế độ chatbot phải chạy trên cùng tập câu hỏi, model và snapshot. Người rà soát đối chiếu từng nhận định với nguồn được trích, ghi số nhận định được hỗ trợ và số trích dẫn đúng. Giữ cờ agent ở trạng thái pilot cho đến khi cả hai tỷ lệ đạt điều kiện I7. [Điều kiện I7](intelligence_implementation_instructions.md#38-i7-chatbot-agent-chỉ-đọc), [theo dõi pilot](mvp_status.md#theo-dõi-hai-kỳ-pilot)
