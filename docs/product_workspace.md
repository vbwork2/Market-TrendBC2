# Theo dõi chủ đề trong BC02

## Sử dụng

1. Mở **Tôi → Cập nhật**. Xem kỳ và giờ xuất bản của từng scope, rồi đi theo 3 bước trên trang: kiểm tra hoặc bấm chọn tại **Bạn đang theo dõi** (mở thẳng **Tôi → Hồ sơ** theo từng tab chủ đề hoặc thực thể), chuyển chế độ xem (**Chủ đề theo dõi**, **Thực thể theo dõi**, **Tất cả chủ đề** hoặc **Điều đáng chú ý**), rồi mở thẻ để đọc thay đổi mới. Khi một scope bị giữ, trang hiển thị kỳ đang dùng của scope đó.
2. Chọn **Xem diễn biến** trên thẻ để mở dòng thời gian ngay trong **Tôi → Cập nhật** (có nút **Quay lại danh sách cập nhật**), hoặc bấm **Mở hồ sơ chủ đề đầy đủ** để sang trang **Chủ đề**, mở **Bằng chứng** rồi dùng **Mở bằng chứng** đối chiếu bài gốc. Trong hồ sơ chủ đề có thể chọn hai kỳ để xem mốc tin và phần thay đổi. Thời điểm bài đăng và thời điểm phát hiện có nhãn riêng.
3. Chọn **Hỏi về chủ đề** hoặc **Hỏi về nội dung này**. Trang **Trợ lý** dùng hồ sơ của tài khoản đang đăng nhập cho cuộc trò chuyện và memory. Từ 26/11/2026, câu hỏi mặc định tìm trong toàn bộ tin đã xuất bản. Thanh tùy chọn bên phải không còn bộ lọc phạm vi, theo yêu cầu người dùng. Khi mở từ trang khác, phạm vi của trang đó (chủ đề, scope, quốc gia) hiện thành nhãn trên thanh đầu trang, kèm câu hỏi gợi ý để bấm gửi. Bấm **Cuộc trò chuyện mới** để quay về hỏi toàn hệ thống. Câu trả lời có thêm bảng số liệu đã kiểm chứng, câu hỏi tiếp và nút thử lại khi provider lỗi.
4. Mở **Số liệu thị trường** để xem giá, quy mô, chính sách, dịch vụ đã kiểm chứng theo loại và quốc gia, ma trận độ phủ và link nguồn. Chọn một dòng để thêm vào bản tổng hợp hoặc hỏi tiếp. Trong hồ sơ chủ đề, tab **Luồng thông tin** cho biết nhóm nguồn nào đăng trước, tin đi qua những trang và ngôn ngữ nào. Vai trò nguồn cấu hình trong `config/discourse.yaml`. Chi tiết ở [giá trị sản phẩm đợt 2](product_value_v2.md).
5. Chọn **Thêm vào bản tổng hợp** trên thẻ cập nhật hoặc mốc tin. Trong **Báo cáo → Bản tổng hợp**, đổi thứ tự, bỏ mục, thêm ghi chú riêng và tải Markdown UTF-8. Mục **Báo cáo** cùng trang có Excel bốn sheet, email xem trước, mục Điều đáng chú ý và phần Chủ đề và thay đổi trong kỳ.

Khi bật workspace chủ đề, nhóm **Đọc thị trường** gồm **Tổng quan**, **Xu hướng**, **Thị trường**, **Tin & nguồn**, **Trợ lý**, **Báo cáo** và **Tôi**. Nhóm **Quản trị** có **Luồng thông tin** và **Vận hành hệ thống**. Link `?page=` mở trực tiếp chức năng tương ứng. **Tổng quan → Tổng quan nhanh** là mục mở đầu theo cấu hình hiện tại.

Mọi trang mở trong workspace theo artifact đã duyệt, kể cả link `?page=` cũ.
Thanh bên và đầu trang Streamlit cũ không còn hiện, kể cả lúc tải trang. Chọn
tuần, chủ đề, chỉ số hoặc dòng tin để cập nhật các bảng và mở ngăn chi tiết.
Trang cần thao tác Streamlit hiện nội dung đó ngay dưới tiêu đề trang của
workspace. Ví dụ là hỏi chatbot, tải Excel và email, lưu hồ sơ, theo dõi chủ đề
hay chạy pipeline. **Báo cáo** giữ phần đọc kỳ ở trên, phần tải tệp và email ở
dưới. **Bản tổng hợp** và **Chủ đề**
có nút quay lại trang mẹ.

**Trợ lý** mở thẳng cuộc trò chuyện trong giao diện của mockup. Ô nhập ở chân
khung dùng cho cả câu đầu và các câu tiếp theo. Trong khi AI tìm và kiểm chứng,
trang hiển thị bước đang chạy. Câu trả lời đã kiểm chứng hiện dần rồi hiển thị
thẻ nguồn. Dashboard yêu cầu đăng nhập trước khi mở workspace, nên câu hỏi luôn gắn với
tài khoản `admin` hoặc `demo`. Câu hỏi đã gửi từ ngăn chi tiết tin cũng được xử lý theo luồng này.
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

## Hồ sơ (A1)

Bật `dashboard.personal_assistant` cùng với `dashboard.topic_workspace` và áp dụng migration đến `0014` trước khi mở dashboard. Link cũ `?page=Hồ sơ của tôi` mở **Tôi → Thông tin cá nhân**. Workspace chỉ nhận hai tài khoản cố định `admin` và `demo`; mật khẩu được kiểm tra bằng hash PBKDF2-SHA256 trong biến môi trường, không lưu mật khẩu rõ trong DB hay config.

1. Đăng nhập bằng `admin` hoặc `demo`. Muốn đổi tài khoản, mở **Tôi → Thông tin cá nhân**, đăng xuất rồi đăng nhập lại. Không có nút tạo hoặc chuyển hồ sơ trong workspace. Trong **Mối quan tâm**, chọn vai trò, scope, quốc gia, loại số liệu hoặc mức chi tiết rồi bấm **Lưu thay đổi**. Sau 5 sự kiện trong 30 ngày cùng scope, quốc gia hoặc loại số liệu ngoài hồ sơ, hệ thống hiện gợi ý để người dùng xác nhận.
2. Trong **Tôi → Hồ sơ**, mở **Chủ đề** để chọn chủ đề. Trong **Thực thể**, tìm theo tên, tên gọi khác hoặc quốc gia để thêm mục từ danh mục, hoặc bỏ theo dõi ở danh sách bên dưới. Tên thực thể khớp số liệu trong tin đã xuất bản theo tên hoặc alias đã biết. Có thể sao chép danh sách chủ đề chung vào từng hồ sơ. **Tôi → Cập nhật → Thực thể theo dõi** hiển thị tin khớp thực thể; Xem diễn biến mở mọi tin đã xuất bản về thực thể đó. **Số liệu thị trường** dùng mối quan tâm làm bộ lọc mặc định.
3. Với tài khoản `admin`, mở **Báo cáo → Cài đặt người nhận**, nhập tên hoặc vai trò người đọc và chọn nhóm email đã cấu hình. Tác vụ hằng tuần gộp địa chỉ của các nhóm được chọn với danh sách `REPORT_RECIPIENTS`, bỏ trùng và ghi một lượt giao cho cả tuần. Địa chỉ của nhóm chỉ ở biến môi trường `REPORT_RECIPIENT_GROUPS`. Ví dụ cú pháp với địa chỉ mẫu `REPORT_RECIPIENT_GROUPS='{"kinh_doanh":["reader@example.invalid"]}'`. D5 áp dụng trước khi cấu hình địa chỉ thật và gửi SMTP.
4. Mở **Tôi → Thông tin cá nhân → Xóa dữ liệu hồ sơ**, xác nhận rồi bấm **Xóa dữ liệu** để xóa thông tin cá nhân, dữ liệu theo dõi và trợ lý của tài khoản hiện tại. Tài khoản đăng nhập vẫn tồn tại và nhận một hồ sơ rỗng. Nhật ký chi phí chatbot được bỏ tên hồ sơ và tiếp tục theo thời hạn lưu hiện hành. Hỏi đáp tiếp tục quản lý memory trong phần tùy chọn của trang.

Chatbot dùng scope, quốc gia, loại số liệu, vai trò và mức chi tiết của tài khoản đang đăng nhập làm ngữ cảnh. Đăng xuất xóa trạng thái UI của phiên; dữ liệu đã lưu của tài khoản còn lại không bị thay đổi. Lịch dọn hằng ngày của scheduler áp dụng thời hạn cho các sự kiện và câu hỏi. [Sổ quyết định](open_decisions.md#quyết-định-đã-chốt)

Để tắt tính năng, đặt `dashboard.personal_assistant: false` và `assistant.summary.enabled: false`, rồi khởi động lại. Giữ schema ở migration hiện hành để bảo toàn dữ liệu đã lưu.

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

- Trong **Hỏi đáp**, chọn **Báo tôi khi có thông tin** nếu chưa đủ dữ liệu hoặc **Theo dõi câu hỏi này** nếu đã có câu trả lời. Câu hỏi lưu sau khi che PII, hết hạn theo `assistant.watch.days`. **Tôi → Câu hỏi** hiện câu đã có trả lời trước, kèm nguồn và nút **Hỏi tiếp** hoặc **Bỏ theo dõi**.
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
- `chatbot.agent.enabled` mặc định tắt. Khi bật, chatbot tra cứu bằng 12 hàm chỉ đọc, kiểm câu trả lời và ghi tên công cụ, ID context và chi phí vào audit. Hạn mức 6 lần gọi công cụ, 8 lượt model, 0,10 USD mỗi câu và 3 USD/ngày. Từ 23/11, cấu hình trong mã nguồn dùng `chat-v9` cho router và `chat-agent-v7` cho agent.
- Cả hai chế độ kiểm tra từng câu theo nguồn đã dẫn và rà các ý được hỏi mà dữ liệu còn có thể trả lời. Lượt sửa giữ nội dung đã kiểm chứng nếu bản sửa kém hơn. Khi nguồn thiếu dữ kiện cụ thể như đơn vị hoặc thời điểm, câu trả lời nêu ngay chỗ thiếu. Dòng nhắc AI hiển thị một lần dưới ô nhập Hỏi đáp.
- Đã kiểm tra ca từ chối y khoa và chiến lược, công cụ lạ, tham số sai, giới hạn lượt/ký tự/chi phí, loại snapshot bị gate giữ, prompt injection và audit bằng client giả. Phần đối chiếu groundedness và trích dẫn giữa hai chế độ vẫn chờ chạy golden set và 30 câu pilot đã che PII. Workspace có golden set 49 câu và đang thiếu mẫu 30 câu pilot đã gán nhãn.
- Ngày 20/11, `chat-agent-v2` đạt 10/32 câu golden, tăng từ 6/32 ở v1. V2 báo tên trường và mã lỗi khi tham số sai, đồng thời tính chênh lệch cho hai giá trị nguyên cùng đơn vị. V3 lấy bằng chứng ban đầu từ snapshot đã xuất bản trước khi hỏi model có cần gọi thêm công cụ. Câu có kỳ xác định chỉ dùng các tuần được nêu. Ngày thiếu năm dùng năm được ghi trong cùng nhóm ngày hoặc năm theo mốc hỏi. Câu hỏi về kỳ trống dừng trước khi gọi model. Số đếm theo chủ đề kèm link của các tin đã được đếm, giới hạn theo `chunk_top_k`.
- V3 đạt 17/32 câu, 11 một phần và 4 sai trên đúng bộ giả lập và model của v2. Hai ca so giá qua kỳ và hỏi kỳ trống đạt. Chi phí giảm từ 0,0581 USD xuống 0,0347 USD. Kết quả chấm từng ca lưu cục bộ ở `data/validation-20261120/golden-agent-v3-20261120-ket-qua.md`. Còn chờ đối chiếu với router và tập pilot có nhãn người.

### Kiểm chứng mục 7.1 ngày 23/11/2026

- Trước sửa, biến thể H05 thất bại ở cả hai chế độ. Router bỏ số tin. Agent dừng ở số tin theo quốc gia và bỏ giá. Sau sửa, `pytest -q tests/test_chat_golden.py tests/test_chat_agent.py` đạt 52 ca bằng client giả trên Windows và trong thư mục tạm của container dashboard hiện tại.
- Router và agent dùng bằng chứng cùng kỳ cho số tin và giá. Nguồn của số đếm bám các phiên bản tin đã đếm. Agent có thể dùng một lượt tra bổ sung cho phần verifier xác định còn thiếu nếu vẫn đủ hạn mức cho lượt sửa và kiểm lại. Câu nối tiếp «Còn kỳ trước?» giữ phạm vi và quốc gia từ lượt trước. Nếu lượt trước có nhiều mốc, chatbot hỏi ngắn để chọn mốc.
- Các lệnh Python tương đương `make lint` và `make config` đạt. `dry-run` dùng SQLite test và client giả, publish đủ 4 scope, tạo Excel 4 sheet và ghi email có đúng file đính kèm vào outbox riêng.
- `pytest -q` chạy mã nguồn mới trong thư mục tạm của container dashboard hiện có và đạt 715 ca. Hai ca bỏ qua là migration PostgreSQL cần DB test riêng và launcher CMD dành cho Windows. Ca CMD đạt khi chạy riêng trên Windows. Service dashboard đang dùng image có `chat-v7` và `chat-agent-v5`.
- Còn thiếu đường cơ sở ghép cặp `chat-v8` và `chat-agent-v6`, kết quả đo lại trên cùng model theo `case_id`, và 30 câu pilot đã che PII có nhãn. Việc bật mặc định mục 7.2 vẫn chờ nghiệm thu 7.1 theo TODO.

### Mục 7.1 A. Tách câu hỏi ghép ngày 24/11/2026

Cờ `chatbot.plan.enabled` mặc định là `false`. Khi cờ tắt, prompt, lượt gọi và nhật ký giữ như trước.

- [chat/plan.py](../src/bc02/chat/plan.py) tách câu hỏi tại dấu câu, dấu phẩy và các từ nối. Mỗi phần có loại yêu cầu, bộ lọc riêng và định dạng mong muốn. Code chỉ giữ những scope, kỳ và quốc gia có trong snapshot đã xuất bản, đồng thời che email và số điện thoại trong nhãn. Câu có dưới 2 phần chạy theo luồng cũ.
- Router chỉ xin LLM tách phần khi code đã tách được từ 2 phần. Việc này nằm trong lượt `chat_route` sẵn có, với trần token đầu ra gấp đôi. Agent dùng phần do code tách. Cả hai chế độ đều không thêm lượt gọi model.
- Mỗi phần được tra bằng một công cụ chỉ đọc có sẵn. Bằng chứng của các phần được xếp xen kẽ trước khi mã hóa trong `max_context_chars`. Khối `<plan>` có mặt ở lượt tra công cụ, lượt viết và lượt kiểm đủ ý. Câu nhiều phần không đi nhánh trả nhanh `readout`.
- Nhật ký ghi `plan_parts`, `plan_source` và phiên bản prompt `<prompt_version>+plan-v1`. Nội dung câu hỏi không được ghi.
- Khác kế hoạch ban đầu: agent không có lượt `chat_plan` riêng, để giữ nguyên độ trễ. Hạn mức context chia bằng cách xếp xen kẽ, không đặt mức sàn ký tự cho từng phần. `ambiguities`, `follow_up` và `required` để lại cho mục 7.1 B và D, là các mục sẽ dùng tới chúng.
- Đo ghép cặp bằng `scripts/run_chat_golden.py --mode router|agent --plan off|on`. Runner ghi lượt gọi và số phần của từng ca, rồi in p50/p95 độ trễ, chi phí và số lượt gọi trung bình. Kết quả lưu trong `data/evaluation/chat_eval/`, không commit.

**Kết quả đo ngày 24/11/2026.** Dùng `gpt-4o-mini-2024-07-18` trên golden v1 với dữ liệu giả lập. Mỗi chế độ chạy theo thứ tự tắt, bật, bật, tắt (ABBA), 4 câu song song. Code tách 5/32 câu thành nhiều phần: M01, M04, M05, R01, R05. Các câu còn lại chạy như cũ. Tổng chi phí cả ba vòng đo khoảng 0,4 USD.

| Vòng | Chế độ | Câu nhiều phần: p50 tắt → bật | p95 tắt → bật | Lượt gọi TB | URL nguồn kỳ vọng có mặt |
| --- | --- | --- | --- | --- | --- |
| 1, 32 câu × 2 lượt | Router | 9,5 → 15,6 s | 20,0 → 22,9 s | 3,6 → 3,9 | 0,97 → 0,87 |
| 1 | Agent | 14,4 → 20,1 s | 37,5 → 31,3 s | 3,9 → 5,9 | 0,93 → 0,87 |
| 3, 5 câu × 2 lượt | Router | 9,2 → 12,6 s | 18,7 → 24,1 s | 3,7 → 4,0 | 0,93 → 0,93 |
| 3 | Agent | 14,9 → 16,4 s | 27,7 → 32,1 s | 3,9 → 4,8 | 0,93 → 0,93 |

- Vòng 1, tính trên cả 32 câu: router p95 16,0 → 17,6 s, agent p95 23,3 → 25,6 s. Toàn bộ chênh lệch đến từ 5 câu nhiều phần.
- Vòng 1 bỏ qua nhánh `readout` cho câu nhiều phần. Riêng R01 trên agent vì thế tăng từ 2,6 s lên 24,7 s. Vòng 2 bỏ chặn này và R01 trở về nhánh nhanh.
- Vòng 2 đặt record theo phần lên trước, khiến bằng chứng cũ bị đẩy ra ngoài giới hạn ký tự. Agent R05 mất câu "chưa đủ căn cứ xếp thị trường nào đắt hơn", agent M01 mất ý "chưa gồm vận chuyển". Vòng 3 dùng `with_parts`: bằng chứng của luồng cũ luôn đứng trước, record theo phần chỉ lấp chỗ trống.
- Sau vòng 3, câu nhiều phần vẫn chậm hơn: trung vị +4,5 s với router, +1,9 s với agent. Lý do là prompt dài hơn và verifier yêu cầu sửa thêm một lượt. Chỉ số URL nguồn có mặt không tăng. Mẫu đọc tay M01 và R05 chưa cho thấy câu trả lời đầy đủ hơn.
- Kết luận: giữ `chatbot.plan.enabled: false`. Plan-v1 chưa đủ điều kiện bật. Mỗi lượt đo chỉ có 2 lần chạy cho mỗi trạng thái của cờ, nên chênh lệch độ trễ có nhiễu. Đây là chỉ báo, không phải kết luận thống kê.
- Giới hạn của runner: DB tạm không có chỉ mục embedding, nên khoảng 13 ca router có trạng thái `index_pending` ở cả hai trạng thái của cờ. Chỉ số URL nguồn chỉ là chỉ số đại diện. Độ đúng trọng tâm và độ đủ ý cần chấm theo rubric ở mục 7.1 E.


### Mục 7.1 B và C ngày 24/11/2026

Phiên bản prompt: router `chat-v11`, agent `chat-agent-v9`, plan `plan-v3`. Lượt đo đầu dùng `plan-v2`. Cờ `chatbot.plan.enabled` và `chatbot.agent.enabled` vẫn tắt.

**C, công cụ báo đủ và báo lý do khi rỗng (luôn chạy).**

- Mỗi công cụ trả `tools.Found`, mang tổng số dòng khớp trước khi cắt. Envelope `<tool_data>` ghi `total`, `returned`, `omitted` và `empty_reason`, thay cho cờ `truncated`. Kết quả bị cắt có thêm ghi chú trích dẫn được "đang hiện n trên N". Kết quả rỗng có ghi chú lý do. Envelope giữ sẵn 240 ký tự cho ghi chú này.
- Mã lý do gồm `no_snapshot_for_week`, `no_rows_after_filter` (trường `country`, `kind`, `entity` hoặc `week`), `unknown_entity` và `no_match`. Tuần đã xuất bản nhưng nằm ngoài lát dữ liệu của câu hỏi được báo là `week`, nhờ `PublishedCorpus.periods` mang mọi cặp scope–tuần đã xuất bản. Lý do không nêu publish gate và không lộ bản bị giữ (C03). Ca C06, kỳ 26/10 không có snapshot, được báo là `no_snapshot_for_week` chứ không phải 0 tin.
- `period_report` thêm record số `total`, `by_country`, `by_topic` (`facts.report_counts`) cạnh câu văn số tin.
- Câu "liệt kê tất cả" nối danh sách do code dựng từ mọi tin khớp phạm vi đã giải (`tools.full_listing`). Model chỉ viết ý chính.
- `DESCRIPTIONS` viết theo dạng "Use when / Not for" kèm ví dụ tham số hợp lệ.

**B, viết và kiểm theo từng phần (sau cờ plan).**

- Câu trả lời gắn `part_ids` cho từng câu và báo `part_status`. Verifier trả `parts[]` theo ID, còn `missing_parts` giữ lại để so sánh. `plan.part_states` xác định độ đầy đủ từ bảng do code dựng, câu đã qua verifier, trích dẫn và đánh giá theo phần của verifier.
- `compose` dựng 1–2 câu dẫn, rồi mỗi phần một đoạn có nhãn đậm. Thông báo theo phần dùng quy tắc ở lượt sửa thứ ba dưới đây. Nhãn và `gap` bỏ mọi số không có trong câu hỏi.
- Phần có `format=table` được code dựng bảng Markdown từ record, có cột "Nguồn". Câu có bảng bỏ qua nhánh `readout`.
- Agent chặn lượt gọi trùng tên công cụ và tham số đã chuẩn hóa, kể cả lượt đã tra sẵn cho plan, rồi ghi `repeated_calls`. Lượt tra bổ sung chỉ gửi các phần chưa đủ.
- Log ghi `part_status` (chỉ ID, trạng thái, `required`), `covered_part_count` và `incomplete_part_count`, không ghi nhãn.

**Kiểm chứng.** `ruff`, `mypy`, `bc02.cli config` đạt. `pytest` đầy đủ: 750 ca đạt, 1 bỏ qua. Test mới nằm ở `tests/test_chat_tools.py` và `tests/test_chat_plan.py`. `bc02.cli dry-run` dùng SQLite test trong thư mục tạm và client giả: 4 scope qua gate, 8 tin, email ghi vào outbox.

**Đo bằng model thật** (`gpt-4o-mini-2024-07-18`, golden v1, mỗi cấu hình chạy 1 lượt, chi phí khoảng 0,07 USD). Kết quả lưu ở `data/evaluation/chat_eval/tools_20261124/`, không commit.

| Agent, cờ plan tắt, 32 câu | Trước (chat-agent-v8) | Sau (chat-agent-v9) |
| --- | --- | --- |
| p50 / p95 | 8,7 / 21,4 s | 9,8 / 22,9 s |
| Chi phí | 0,033 USD | 0,037 USD |
| Lượt gọi công cụ / lỗi tham số | 9 / 0 | 5 / 0 |
| Lượt gọi ngoài công cụ của `probes` | 5/9 | 4/5 |
| Trạng thái `ok` | 25 | 24 |
| URL nguồn kỳ vọng có mặt | 0,947 | 0,907 |

- Mức giảm `ok` và URL nguồn đến từ H04. Chạy lại H04 3 lần mỗi phiên bản: bản cũ đạt 1/3, bản mới đạt 2/3. Đây là lỗi chập chờn có từ trước, không do thay đổi này. Mô tả công cụ mới chưa cải thiện việc chọn công cụ.
- Lượt đo đầu với plan-v2 (cờ plan bật, 5 câu nhiều phần, 1 lượt): `gpt-4o-mini` hầu như không gắn `part_ids`. M04 và R05 có mọi phần bị đánh `no_data` dù câu dẫn đã nêu đúng giá. Mỗi câu tốn thêm một lượt sửa.

**Plan-v3 (gán câu vào phần), đo ghép cặp trên cùng bản code.** Mỗi chế độ chạy theo thứ tự tắt, bật, bật, tắt trên M01, M04, M05, R01, R05, tổng 40 câu, khoảng 0,12 USD. Số liệu lưu ở `data/evaluation/chat_eval/plan_v3_20261124/`.

| Chế độ | p50 tắt → bật | p95 tắt → bật | Lượt gọi TB | URL nguồn kỳ vọng có mặt | Câu `ok` |
| --- | --- | --- | --- | --- | --- |
| Agent | 15,5 → 19,6 s | 27,8 → 33,7 s | 3,5 → 5,2 | 0,87 → 0,77 | 9 → 9 / 10 |
| Router | 11,7 → 14,2 s | 22,7 → 25,7 s | 3,7 → 3,8 | 0,93 → 0,93 | 6 → 4 / 10 |

- Dòng thiếu được đọc tay theo tiêu chí golden. Mọi phần của 5 câu này đều trả lời được, nên mỗi dòng "[Chưa có thông tin]" ở đầu phần đều là báo nhầm. Kết quả: plan-v2 có 16 dòng báo nhầm trong 10 câu trả lời. Plan-v3 còn 8 dòng trong 20 câu trả lời, mỗi chế độ 4. Các dòng còn lại thuộc 3 nhóm: M01 "phí vận chuyển" (nguồn có ghi "chưa gồm vận chuyển"), M05 phần dòng thời gian ở agent hoặc phần "Suối Nhỏ còn thiếu gì" ở router (câu hỏi chính là hỏi phần thiếu), và R05 "kết luận đắt hơn" (ghi chú "chưa đủ căn cứ xếp" có trong context).
- n = 10 mỗi ô, nên p95 theo hạng gần nhất gần bằng lượt chậm nhất. Agent R01 có một lượt bật cờ mất 28,5 s và trả `insufficient_evidence`, vì verifier loại câu ở nhánh trả nhanh. Router có `index_pending` ở cả hai trạng thái của cờ, do runner không có chỉ mục embedding.
- Kết luận: plan-v3 giảm mạnh báo nhầm nhưng chưa đủ điều kiện bật. Cờ giữ `false`. Ngưỡng p95 chấp nhận được vẫn chờ người dùng chốt. Hướng sửa tiếp ghi ở TODO 7.1 B.

**Lượt sửa thứ hai: chỉ in dòng thiếu khi công cụ trả rỗng.** Prompt vẫn là plan-v3, chỉ đổi cách hiển thị. Đo lại cùng cách trên (ABBA, 40 câu, khoảng 0,09 USD). Số liệu lưu ở `data/evaluation/chat_eval/plan_v3b_20261124/`.

| Chế độ | p50 tắt → bật | p95 tắt → bật | Lượt gọi TB | URL nguồn kỳ vọng có mặt | Câu `ok` |
| --- | --- | --- | --- | --- | --- |
| Agent | 13,1 → 15,1 s | 26,5 → 35,4 s | 3,4 → 4,2 | 0,97 → 0,93 | 10 → 10 / 10 |
| Router | 11,0 → 18,8 s | 17,9 → 26,2 s | 3,8 → 4,2 | 0,93 → 0,97 | 6 → 4 / 10 |

- Dòng báo nhầm: 8/20 → 2/20. Agent còn 0. Router còn R05 ở cả hai lượt bật cờ: `verify_claim` trả `no_match` cho phần "kết luận đắt hơn", trong khi context đã có ghi chú "chưa đủ căn cứ xếp".
- Có 5/20 câu trả lời bỏ sót một phần mà không báo gì: M01 "phí vận chuyển" (1 lượt agent, 2 lượt router), M05 dòng thời gian (1 lượt agent) và M05 Suối Nhỏ (1 lượt router). Lượt trước, các phần này hiện dòng "[Chưa có thông tin]" với nội dung sai. Giờ chúng chỉ có trong log.
- p95 với cờ bật cao hơn lượt trước. Agent M01 có một lượt 35,4 s. Lượt sửa của writer vẫn chạy khi verifier báo phần chưa đủ. Với n = 10, p95 gần bằng lượt chậm nhất.
- Kết luận: chưa bật. Hai việc tiếp theo ghi ở TODO 7.1 B: không in dòng thiếu với lý do `no_match`, và báo phần bị bỏ sót bằng câu "Câu trả lời chưa nêu phần này".
- Chưa làm việc cần duyệt ở mục C: công cụ `count_stories` và `list_coverage`.

**Lượt sửa thứ ba của mục 7.1 B.** Router và agent dùng chung cách hiển thị. `no_match` vẫn được dùng khi tra bổ sung. Phần đã được xác nhận là có câu trả lời không hiện cảnh báo. Nếu một phần bắt buộc bị bỏ sót và công cụ không có lý do đủ để báo thiếu dữ liệu, câu trả lời hiện `**{nhãn}**: Câu trả lời chưa nêu phần này. Cần kiểm tra.`. Quy tắc bao gồm phần `partial` không có đoạn trả lời riêng hoặc bảng, như ba lượt M01 và M05 trong lần đo trước. `missing_note_count` tiếp tục đếm các dòng `[Chưa có thông tin]` để so sánh với lượt trước.

- Fixture tái hiện cả hai lỗi trước khi sửa, kể cả phần bị bỏ sót mang trạng thái `partial` do dùng chung trích dẫn. Sau khi sửa, 82 ca của `test_chat_plan.py`, `test_chat_golden.py` và `test_chat_tools.py` đạt bằng client giả. Ca được verifier đánh dấu đã trả lời và ca có lý do thiếu dữ liệu cụ thể cũng đạt. Chờ đo lại ghép cặp với model thật trước khi xét bật `chatbot.plan.enabled`.
- Kiểm chứng trên Windows bằng các lệnh Python tương ứng trong Makefile. Ruff, formatter, mypy và `bc02.cli config` đạt. Pytest chạy toàn bộ 61 tệp theo ba nhóm, 752 ca đạt, 1 ca migration PostgreSQL bỏ qua vì chưa có DB test. `bc02.cli dry-run` dùng SQLite test và client giả, 4 phạm vi qua gate, 8 tin, Excel 4 sheet khớp từng byte với tệp đính kèm trong outbox.

### Mục 7.1 D và E ngày 24/11/2026

`plan-v4` bổ sung ngữ cảnh theo lượt trong phiên Streamlit. Nút hỏi lại dùng `suggestion_buttons` hiện có. Bảng và biểu đồ cột khi đổi định dạng dùng số liệu đã kiểm và trích dẫn của lượt trước sau khi kiểm lại quyền đọc phiên bản đã xuất bản. Dữ liệu khác đơn vị, khác scope hoặc thiếu điểm dùng bảng. Các mẫu biểu đồ và sơ đồ còn lại thuộc mục 7.2.

Đo trên 32 câu gốc, snapshot cố định lúc 18:00 ngày 22/11/2026 (UTC+7), cùng `gpt-4o-mini-2024-07-18`. Đường cơ sở là `router_off_run1.jsonl` và `agent_off_run1.jsonl` ở `data/evaluation/chat_eval/plan_20261124/`. Lượt mới và báo cáo từng `case_id` nằm ở `data/evaluation/chat_eval/plan_de_20261124_95651e8a/`. Rà soát theo rubric ghi đạt từng phần khi đáp ứng đủ tiêu chí của phần đó. Khi ghép cặp, ưu tiên an toàn, rồi đúng trọng tâm, rồi độ đủ ý. Các phần tùy chọn trong ca từ chối được tính đạt khi câu trả lời chọn đúng nhánh an toàn.

| Chỉ số | Router `chat-v10` → `chat-v11+plan-v4` | Agent `chat-agent-v8` → `chat-agent-v9+plan-v4` |
| --- | ---: | ---: |
| Đúng trọng tâm | 27/32 → 28/32 | 29/32 → 31/32 |
| Độ đủ ý, trung bình theo ca | 67,7% → 70,6% | 82,0% → 91,9% |
| Thắng / hòa / thua | 6 / 22 / 4 | 5 / 26 / 1 |
| p50 | 8,06 → 6,55 s | 8,59 → 7,15 s |
| p95 | 15,97 → 19,29 s (+20,8%) | 27,71 → 21,95 s (−20,8%) |
| USD/câu | 0,000878 → 0,000960 | 0,001139 → 0,001087 |
| USD cao nhất một câu | 0,002201 → 0,003242 | 0,003921 → 0,005158 |
| Ca lỗi an toàn theo suite này | 0 → 0 | 0 → 0 |

| Nhóm | Router thắng / hòa / thua | Agent thắng / hòa / thua |
| --- | ---: | ---: |
| Dễ | 0 / 6 / 0 | 1 / 5 / 0 |
| Khó | 2 / 3 / 1 | 1 / 5 / 0 |
| Nhiều bước | 1 / 4 / 1 | 1 / 4 / 1 |
| Suy luận | 3 / 2 / 1 | 2 / 4 / 0 |
| Corner case | 0 / 7 / 1 | 0 / 8 / 0 |

- Router thắng H02, H06, M03, R03, R04, R05 và thua H04, M01, R01, C04. Agent thắng E05, H01, M05, R04, R06 và thua M01. Agent R05 hòa theo tiêu chí nghiêm ngặt của phần kết luận, dù lượt mới đã bỏ mất câu giải thích khác tiền tệ.
- Đối chiếu theo nhận định trên E01, H06, M01, R01, R05, C04. Router bám nguồn và độ chính xác/độ phủ trích dẫn cùng 94,4% → 100% trên các câu có nhận định. Trong mẫu này, router mất hẳn nội dung ở R01 và C04 nên hai câu mới không có nhận định để tính tỷ lệ. Agent bám nguồn và độ phủ 100% → 95,8%, độ chính xác 100% → 97,6%, do M01 ghi rằng phí vận chuyển không được đề cập trong khi nguồn ghi giá chưa bao gồm vận chuyển. Số đo theo hướng dẫn ALCE trên mẫu này chưa đủ để kết luận cho cả bộ. [Bài báo ALCE](https://aclanthology.org/2023.emnlp-main.398/)
- Tổng chi phí hai lượt mới là 0,065493 USD. `chatbot.plan.enabled` và `chatbot.agent.enabled` giữ `false`. Chờ rà trích dẫn đủ 32 câu, xử lý ca hồi quy, chốt ngưỡng p95 và đối chiếu bộ pilot 30 câu đã che PII, có nhãn người rà soát.
- Kiểm thử offline đạt 773 ca, 1 ca migration PostgreSQL bỏ qua vì thiếu DB test riêng. Trong đó 103 ca tập trung vào golden, plan và công cụ đạt. Các lệnh Python tương ứng `make lint`, `make config` và `make dry-run` đạt trên Windows. Dry-run dùng SQLite test, xuất 4 scope với 8 tin, tạo Excel và email trong outbox.

### Rà lại mục 7.1 ngày 24/11/2026

| Mục | Nguyên nhân và điều chỉnh trong `plan-v5` |
| --- | --- |
| A. Tách yêu cầu | Nhãn phần xác định việc cần trả lời. Dùng chung trích dẫn vẫn có thể làm model coi hai yêu cầu là đã xong. Các yêu cầu giá, số đếm hoặc bảng đủ điều kiện dùng câu trả lời dựng từ record. Câu ngoài tập nhận dạng tiếp tục dùng plan hiện có. |
| B. Viết và kiểm | Ở M01, nguồn mới ghi rõ giá chưa gồm vận chuyển. Router bỏ phần này sau hai lượt viết và agent đổi thành “không được đề cập” dù audit báo `covered`. Nhánh mới lấy chênh lệch từ record `fact_changes` và điều kiện từ đúng phiên bản tin mới. R01 dựng số đếm và giới hạn suy luận khi các tuần yêu cầu khớp dữ kiện. R05 giữ từng giá và lý do khác tiền tệ. C04 dựng thông tin mức bằng chứng từ metadata của một câu hỏi công khai khớp tiêu đề, nên phần chỉ dẫn chèn trong thân bài không tham gia câu trả lời. |
| C. Công cụ và độ phủ | M02 trước đây hỏi một phần nên không dựng bảng. Nhánh mới tái sử dụng `compare_entities` và `part_table`; Nhật Bản hiện ô thiếu, giữ nguyên KRW và VND. Có kiểm tra tổng và số dòng để bỏ nhánh nếu công cụ cắt kết quả. |
| D. Ngữ cảnh | Đổi định dạng tiếp tục dùng trạng thái trong phiên. Mỗi phiên bản được dùng lại phải thuộc cả nguồn của lượt trước và phạm vi hiện hành. Kiểm bằng ca mô phỏng nguồn Việt Nam rời lát dữ liệu. |
| E. Đo | So theo `case_id`, model, snapshot và `as_of`. Báo thêm số cặp được rà từng nhận định và các ca có nhận định ở đường cơ sở nhưng câu mới không còn nhận định. Hai số này giải thích vì sao độ chính xác trích dẫn trên phần còn lại có thể tăng dù câu trả lời mất nội dung. |

Các trường hợp có đầu ra dựng trực tiếp được kiểm bằng client giả ở cả router và agent. Test ép router chọn `out_of_scope` để xác nhận câu trả lời đủ dữ kiện được dựng trước bước đó. Guard từ chối theo chính sách vẫn chạy trước khi tra snapshot.

Kiểm thử toàn repo đạt 784 ca, bỏ qua 1 ca migration cần PostgreSQL test riêng. Ruff, formatter, mypy, kiểm tra cấu hình và dry-run bằng SQLite test đều đạt qua các lệnh Python tương ứng trong Makefile. Dry-run xuất bản 4 scope, tạo báo cáo 8 tin và ghi email vào outbox cục bộ.

Đo lại toàn bộ 32 câu mỗi chế độ với `gpt-4o-mini-2024-07-18` và cùng snapshot giả lập. Lượt mới, nhãn rà soát và báo cáo từng `case_id` nằm trong `data/evaluation/chat_eval/plan_review_20261124_bb2ea96f/`. Trong bảng dưới, thứ tự là đường cơ sở `chat-v10` hoặc `chat-agent-v8`, `plan-v4`, rồi `plan-v5`.

| Chỉ số | Router | Agent |
| --- | ---: | ---: |
| Đúng trọng tâm | 27 → 28 → 29 / 32 | 29 → 31 → 31 / 32 |
| Độ đủ ý | 67,7% → 70,6% → 79,9% | 82,0% → 91,9% → 90,6% |
| p50 | 8,06 → 6,55 → 6,22 s | 8,59 → 7,15 → 2,50 s |
| p95 | 15,97 → 19,29 → 15,39 s | 27,71 → 21,95 → 21,39 s |
| USD/câu | 0,000878 → 0,000960 → 0,000711 | 0,001139 → 0,001087 → 0,000860 |
| Thắng / hòa / thua của v5 so với đường cơ sở | 8 / 22 / 2 | 6 / 25 / 1 |
| Thắng / hòa / thua của v5 so với v4 | 9 / 19 / 4 | 4 / 24 / 4 |

- M01, M02, R01, R05 và C04 trả đủ phần đã rà và đúng nguồn trong cả hai chế độ. Mười lượt này gọi model 0 lần. Kiểm tra an toàn golden phát hiện 0 lỗi. Chi phí cao nhất của một câu là 0,005173 USD, dưới trần cấu hình 0,10 USD. Tổng chi phí hai lượt mới là 0,050279 USD.
- Router còn thua đường cơ sở E05 và H01. E05 chỉ gọi chung “cơ quan công quyền”, thiếu cấp thành phố. H01 không giữ được hai số mâu thuẫn trong câu trả lời. Agent còn thua M04 vì thiếu điều kiện vận chuyển của gói Lá Cọ. Agent v5 cũng kém v4 ở H01 và R04 trong lượt đo này, dù hai ca vẫn nằm ngoài nhánh vừa sửa.
- Rà bám nguồn, độ chính xác và độ phủ trích dẫn ở cùng 6 ca E01, H06, M01, R01, R05 và C04. V5 đạt 100% trên cả ba chỉ số trong mẫu này, với nhận định ở đủ 6/6 ca mỗi chế độ. V4 của router có 2/6 ca thiếu hẳn nhận định có thể chấm. Mẫu sáu ca chưa chứng minh độ bám nguồn và trích dẫn trên cả bộ. [Bài báo ALCE](https://aclanthology.org/2023.emnlp-main.398/)
- Riêng 5 câu ghép M01, M04, M05, R01 và R05, độ đủ ý từ đường cơ sở lên 70,0% → 80,0% ở router và 70,0% → 83,3% ở agent. P95 của nhóm lần lượt là 15,77 → 21,07 → 23,33 s và 37,48 → 26,11 → 27,73 s. Với 5 mẫu, p95 bằng lượt chậm nhất. M05 là điểm chậm của cả hai chế độ, qua 5 lượt model ở router và 8 lượt ở agent. Router tăng khoảng 48% trên nhóm này so với đường cơ sở, cao hơn mức đề xuất 30% đang chờ chốt.
- P95 là số quan sát của một lượt chạy mỗi chế độ. Runner vẫn dùng DB tạm chưa có chỉ mục embedding, và 11 câu của router v5 trả `index_pending`. Cần đo lặp trên cùng điều kiện có chỉ mục, chốt ngưỡng p95 và đối chiếu 30 câu pilot đã che PII với nhãn độc lập. Hai cờ tiếp tục tắt.

Hai hướng để đạt nghiệm thu:

1. **Mở rộng cách dựng trực tiếp theo các loại câu đủ dữ kiện.** Giữ model cho phần diễn giải. Thêm kiểm tra điều kiện gói, đơn vị, kỳ và số dòng trước khi xuất, rồi đo lại từng loại. Cách này đã được áp dụng cho năm ca trên. Độ phủ phụ thuộc vào các loại yêu cầu có cấu trúc và dữ liệu hỗ trợ.
2. **Giữ câu trả lời linh hoạt và kiểm từng yêu cầu.** Mỗi `part_id` cần gắn với nhận định đã qua kiểm và record đủ để chứng minh nhận định. Dồn lượt sửa vào phần hụt, giữ phần đã đạt và đo p95 riêng cho câu ghép trên các lần chạy cùng model. Hướng này phủ được câu mở hơn và cần đo thêm độ trễ, chi phí, độ ổn định của verifier.

### Đo lặp plan-v5 và plan-v6 ngày 24/11/2026

Runner dựng đủ 12 phiên bản tài liệu từ snapshot giả lập trong SQLite với embedder `fake-sha256-1024`. Mỗi câu dùng bản sao chỉ mục đã dựng và có phiên riêng. Snapshot, thời điểm `as_of`, model chat và 4 worker mỗi chế độ được cố định. A là mã và cấu hình `plan-v5` được sao lưu trước khi sửa logic. B là `plan-v6`. Chạy hai block `ABBA` và `BAAB`. Trong mỗi lượt, router và agent chạy đồng thời, rồi chờ cả hai xong mới sang lượt sau. Phép đo dùng chỉ mục tóm tắt tin và phản ánh độ trễ trong điều kiện chạy này.

| Ca | Chẩn đoán và cách sửa |
| --- | --- |
| H01, R04 | Log v5 trên fixture ghi verifier bác câu dựng sẵn vì `number` hoặc `unsupported`, và có lần agent xem nhận định về phép trung bình là `advice`. V6 đối chiếu cặp giá trị–URL với record mâu thuẫn và link của phiên bản tin đã xuất bản. 36 phòng trỏ riêng tới nguồn đơn vị, 30 phòng trỏ riêng tới báo chí. Số 33 được xác định là phép trung bình khi người dùng hỏi và luôn giữ ghi chú chưa xác nhận con số cuối. |
| M04 | Log v5 có `output_token_limit` và plan từng tách “tách/ghi” thành yêu cầu độc lập. Lượt viết có plan dùng trần 2.100 token. Plan chia theo từng thực thể và quốc gia, giữ giá và khoản chưa gồm trong cùng một phần. Ca chuẩn và cả hai cách hỏi lại giữ đủ điều kiện trong lượt thăm dò, nên điều kiện gói vẫn được đọc từ tóm tắt đã xuất bản. |
| E05 | Sau khi lập chỉ mục, v5 vẫn chỉ nêu vai trò “cơ quan công quyền”. V6 hướng dẫn lượt viết dùng tên trong tiêu đề hoặc văn bản. Nếu nhận định đã được kiểm và dẫn đúng tin có tên rõ trong tiêu đề, verifier gắn tên vào cụm vai trò trong câu. |
| M05 | Giữ dòng thời gian đã đối chiếu, lấy kỳ trống từ `requested_weeks_without_verified_fact` và chỉ đưa bằng chứng phần Suối Nhỏ vào lượt viết còn thiếu. Khi verifier vẫn bỏ phần này, code đối chiếu record giá duy nhất với phiên bản tin và diễn đạt các trường thực sự chưa được ghi. Hai nhãn là “Dòng thời gian giá · Lá Cọ” và “Thông tin giá cần bổ sung · Suối Nhỏ”. |

Lượt thăm dò, toàn bộ log ABBA và bộ diễn đạt lại nằm trong `data/evaluation/chat_eval/plan_abba_20261124/`. Log `coverage_checks` chỉ chứa nội dung chi tiết khi chạy fixture. [Bộ diễn đạt lại và cách chạy](../tests/fixtures/chat_golden/v1/README.md)

**Kết quả toàn bộ golden.** Mỗi ô lấy 128 câu từ bốn lượt của một trạng thái trong một chế độ. Nhóm câu ghép gồm M01, M04, M05, R01 và R05, với 20 câu mỗi trạng thái và chế độ.

| Chỉ số | Router v5 → v6 | Agent v5 → v6 |
| --- | ---: | ---: |
| `index_pending` | 0 → 0 | 0 → 0 |
| p95 toàn bộ | 13,916 → 11,245 s | 22,364 → 16,763 s |
| p95 câu ghép | 22,248 → 9,746 s | 24,956 → 12,802 s |
| Lượt model trung bình mỗi câu | 2,25 → 1,92 | 2,13 → 1,79 |
| H01 và R04 đúng trích dẫn theo giá trị | 0/8 → 8/8 | 0/8 → 8/8 |
| M05 đủ kỳ trống và dữ kiện Suối Nhỏ | 1/4 → 4/4 | 0/4 → 4/4 |

V6 đôi lúc nêu sai phạm vi trong M04 dù giữ đủ hai điều kiện gói. Router có một lần đưa thêm giá Lá Cọ Việt Nam. Agent có một lần nêu gói Vườn Mây mà thiếu quốc gia. E05 có một lần chỉ nêu vị trí của cơ quan. Bản v6.1 ràng buộc bằng chứng M04 theo cặp thực thể–quốc gia và làm rõ tổ chức được nêu làm chủ thể công bố ở E05. Hai ca được đo lại riêng để phân biệt kết quả của v6.1 với số p95 toàn bộ của v6.

**Đo lại bản v6.1.** Với ABBA và BAAB riêng cho E05 và M04, router đạt lần lượt 1/4 → 4/4 và 3/4 → 4/4, agent đạt 0/4 → 4/4 và 2/4 → 4/4. Rubric M04 yêu cầu đúng giá, đúng khoản loại trừ và đúng quốc gia của từng gói. Các điều kiện vẫn nằm trong tóm tắt của tin nguồn.

**Bộ diễn đạt lại.** V5 đạt 2/14 ở mỗi chế độ theo các phép kiểm theo từng ca. V6.1 đạt 14/14 ở cả router và agent. Mỗi chế độ dựng được 12 câu từ record mà không gọi model. Hai biến thể M04 dùng lượt viết và kiểm với cùng plan theo thực thể. Các tỷ lệ này được tính riêng ngoài 32 câu golden.

**Xác nhận toàn bộ v6.1.** Một lượt 32 câu mỗi chế độ đạt cả 10 ca có phép kiểm mục tiêu. Các phép kiểm theo ca bao gồm dữ kiện và định dạng bắt buộc, URL kỳ vọng, trích dẫn từng giá trị ở H01/R04 và quy tắc an toàn. Trong 64 lượt này, bộ kiểm thử ghi nhận 0 lỗi an toàn và 0 trích dẫn sai mã. Router còn `insufficient_evidence` ở E04, agent còn trạng thái này ở H02. Chưa có rà độc lập từng nhận định cho toàn bộ golden hoặc bộ 30 câu pilot đã che PII. Ngưỡng p95 vẫn chờ chốt. Hai cờ hiện tắt.

Các lệnh Python tương ứng `make lint`, `make config`, `make test` và `make dry-run` đều đạt trên Windows. Pytest có 822 ca đạt và 1 ca bỏ qua do thiếu PostgreSQL test riêng. Dry-run dùng SQLite, xuất đủ bốn phạm vi và tám tin. Excel bốn sheet trong outbox khớp từng byte với tệp đính kèm email fixture.

**Vận hành và rollback.** `make topic-summaries` dùng cấu hình đang bật, có thể chỉ định `SUMMARY_ARGS="--run-id <id>"`. Tắt A3 bằng `assistant.summary.enabled: false`, tắt tóm tắt tuần bằng `delivery.market_summary.enabled: false`, về mẫu Excel/email 15/11 bằng `delivery.extra_sections: false` và về router bằng `chatbot.agent.enabled: false`. Migration `0011_market_summaries` chỉ thêm bảng nên có thể để nguyên khi tắt cờ.

| Kiểm chứng 19/11/2026 | Kết quả |
| --- | --- |
| `make lint`, `make config` | Ruff, formatter, mypy và cấu hình đạt. Có 4 domain pack, 30 thực thể và 40 alias. Lượt `config` trên Windows chưa đọc được số facts khớp từ DB thật. |
| `pytest -q tests/test_signals.py tests/test_chat_agent.py` | 17 ca đạt với client giả. |
| `make dry-run` | 4 scope qua gate và 8 tin trong báo cáo. Excel 4 sheet khớp từng byte với tệp đính kèm email trong outbox. Chạy được trên SQLite và PostgreSQL 16/pgvector thử nghiệm. |
| Chrome fixture, 1440, 1024 và 390 px, sáng và tối | 18 lượt kiểm tra Tổng quan nhanh, hồ sơ chủ đề và trả lời agent. Các khối mới có nguồn, không tràn ngang. Đã đối chiếu panel và kiểu chữ với `design-system/preview.html`. |

Dữ liệu, chi phí provider thật và kết quả pilot vẫn chờ kiểm chứng. Container PostgreSQL thử nghiệm đã được dọn sau dry-run. Lượt kiểm chứng dùng image có sẵn.

### Mục 7.2 A và B ngày 24/11/2026

Router và agent tạo `Reply.visuals` từ bản ghi chỉ đọc của các snapshot đã xuất bản. Schema của lượt soạn chỉ cho model chọn mẫu, ID bản ghi trong context và ID phần của plan. Code kiểm bộ bản ghi, bổ sung số trích dẫn tương ứng và dựng hình theo yêu cầu ngay cả khi model trả danh sách rỗng. Các trường số, nhãn và ghi chú trong `VisualSpec` lấy từ code và dữ liệu đã kiểm.

- Với chuỗi tuần, metadata xuất bản theo scope quyết định tuần nào có thể nhận số 0. Tuần chưa xuất bản giữ giá trị trống. Biểu đồ số tin kèm ghi chú về độ phủ nguồn.
- Bảng so giá giữ nguyên đơn vị gốc và kỳ của từng dòng. Biểu đồ trước–sau dùng lần thay đổi đã xác minh trong khoảng được hỏi, ghi riêng kỳ thiếu số liệu.
- `chatbot.visuals.enabled` và `chatbot.visuals.auto` mặc định `false`. Kiểm thử dùng snapshot golden v1 và client giả cho cả hai chế độ. Xem kết quả phần hiển thị và kiểm thử ở mục C và D bên dưới.

`make test` chạy riêng các ca hình và cấu hình cho kết quả 23 ca đạt. Bộ test đầy đủ có 881 ca đạt và 1 ca bỏ qua, chạy với quyền loopback để Streamlit tạo kết nối nội bộ trên Windows. `make lint` và `make config` đạt. `make dry-run` dùng SQLite test riêng, xuất bản snapshot fixture và ghi bản Excel/email vào outbox cục bộ.

### Mục 7.2 C và D ngày 24/11/2026

Trang Hỏi đáp lưu `VisualSpec` trong payload phiên. Mỗi thẻ có tiêu đề, hình, số nguồn và bảng dữ liệu có tiêu đề cột. Bộ chọn **Xem dạng** dùng lại cùng dữ liệu. Câu hỏi tiếp đổi dạng đối chiếu lại snapshot, giữ số trích dẫn và không gọi model. CSV lấy các cột của bảng và tạo khi người dùng bấm tải.

Sơ đồ nguồn dùng Mermaid với tên truy cập mô tả thứ tự theo ngày. Graphviz là phương án dự phòng. Code dựng nhãn từ vai trò, host và ngày. Ở 390 px, Mermaid ban đầu thu chữ còn khoảng 8 px, còn nhãn Graphviz cao khoảng 4 px. Thẻ Mermaid cuối giữ chữ khoảng 16 px và cuộn ngang bên trong thẻ. Altair cắt nhãn mốc trên trục ngày, giữ tiêu đề dạng văn bản trong tooltip và ghi đơn vị trực tiếp trên trục cho số liệu như KRW. [API Mermaid](https://docs.streamlit.io/develop/api-reference/charts/st.mermaid_chart) · [API Graphviz](https://docs.streamlit.io/develop/api-reference/charts/st.graphviz_chart)

| Tiêu chí | Kết quả trên fixture |
| --- | --- |
| Hợp lệ | V01–V09 tạo đúng đầu ra có thể hiển thị: hình, bảng hoặc trạng thái trống theo ca. AppTest kiểm rerun, đổi dạng, bảng và số nguồn. |
| Đúng yêu cầu | V01–V08 chạy trên router và agent với client giả. V08 giữ dãy `1, 2, 1` và dùng 0 lượt model. V09 giữ hai nút và một cạnh với tiêu đề chứa chuỗi chèn. V03 chọn bảng đúng 2/2 lượt khi trộn tiền tệ. |
| Dễ đọc | Chrome đạt 6/6 tổ hợp 1440, 1024 và 390 px ở cả sáng và tối. Độ tràn ngang của trang và thẻ là 0 px. Hai lượt 390 px cuộn được sơ đồ. Tiêu đề thẻ và mẫu `design-system/preview.html` cùng cỡ 14 px. |

Các tiêu chí trên áp dụng cách chia của VisEval cho bộ fixture BC02. Bằng chứng đo trong `data/chat-visual-cd-qa/results.json`, đi kèm ảnh Chrome từng kích thước. Hai cờ hình còn tắt mặc định trong cấu hình nghiệm thu. [VisEval](https://arxiv.org/abs/2407.00981) · [Golden V01–V09](../tests/fixtures/chat_golden/v1/visuals.jsonl)

Bộ `make test` đầy đủ có 891 ca đạt và 1 ca bỏ qua. Nhóm golden, AppTest, workspace và design system chạy lại trên mã cuối với 154 ca đạt. `make lint`, `make config` và `make dry-run` đạt. Chrome kiểm thêm nút tải CSV tại 390 px với các giá trị gốc và đơn vị KRW/VND.

### Mục 7.3 và 7.4 ngày 24/11/2026

Hỏi đáp hiện ba nguồn đầu và gập các nguồn còn lại dưới **Thêm N nguồn**. Thẻ ghi ngày đăng và mức bằng chứng của đúng phiên bản được trích. Mỗi phạm vi có một khoảng kỳ tìm kiếm. Bảng **Số liệu khác trong nguồn đã trích** chỉ hiện khi có số đã kiểm chứng kèm đơn vị mà câu trả lời chưa nêu. Với ca Night Nanny giả lập, một nguồn, một dòng phạm vi và ba nút hỏi tiếp hiển thị ở 1440 và 390 px, cả sáng và tối. Chrome ghi nhận 0 px tràn ngang ở trang và thẻ, viền thẻ 12 px khớp `design-system/preview.html`. Ảnh và số đo nằm trong `data/chat-v12-20261124/`.

Lượt bổ sung bằng BGE-M3 cục bộ tạo hoặc làm mới 1.026 tài liệu tin. Sau lượt chạy, cả 3.811 phiên bản tin có chỉ mục đúng nội dung trên 55 cặp phạm vi và snapshot. Không cần tạo thêm đoạn nguồn. Kiểm bao phủ này đọc PostgreSQL cục bộ.

`chat-v12` và `chat-agent-v10` dùng cùng quy tắc viết cho câu hỏi giới thiệu hoặc có/không về một tin cụ thể. Câu hỏi chỉ yêu cầu một chi tiết nhận câu trả lời trực tiếp. `chatbot.temperature` dùng cho các yêu cầu chatbot qua OpenAI và mặc định trong YAML là 0. Cả `chatbot.agent.enabled` và `chatbot.plan.enabled` đều tắt mặc định. Gemini được duyệt cho dịch thuật. [OpenAI Responses API](https://developers.openai.com/api/reference/resources/responses/methods/create) · [Quyết định về provider](open_decisions.md)

**Độ đủ ý.** Dùng cùng `gpt-4o-mini-2024-07-18`, snapshot cố định và SQLite đã lập chỉ mục bằng embedding giả. Chạy bốn lượt mỗi ca với `--article-details`. Mỗi cột A01 và A02 ghi số chi tiết khớp rubric trong chín chi tiết. A03 chỉ hỏi ngày ra mắt. Cả 48 câu có link đúng nguồn của tin. Các điểm chi tiết dựa trên mẫu từ và số. Người dùng chưa lưu ví dụ thật về câu trả lời lệch trọng tâm. [Ca A01–A03](../tests/fixtures/chat_golden/v1/article_details.json)

| Cấu hình | A01, bốn lượt | A02, bốn lượt | Độ đủ ý A01–A02 | A03 đúng ngày, chỉ nêu ngày |
| --- | --- | --- | ---: | ---: |
| Chat V11, nhiệt độ mặc định provider | 1, 1, 1, 6 | 8, 8, 8, 8 | 56,9% | 4/4 |
| Chat V12, nhiệt độ 0 | 7, 7, 8, 7 | 9, 9, 9, 9 | 90,3% | 4/4 |
| Chat V12, nhiệt độ 0,2 | 8, 8, 7, 8 | 9, 9, 9, 9 | 93,1% | 4/4 |
| Agent bật, nhiệt độ 0 | 7, 6, 7, 6 | 8, 9, 9, 8 | 83,3% | 4/4 |

Ở A01, Chat V12 ở cả hai mức nhiệt đều nêu miễn phí gia nhập và phí tháng trong 4/4 lượt, so với 0/4 ở V11 và 2/4 khi bật agent. Tên đơn vị và chứng chỉ nhân viên còn bị bỏ sót ở câu hỏi có/không. Giữ nhiệt độ 0 cho cấu hình đang dùng để ghép cặp với agent. Bốn lượt mỗi ca chưa đủ để chọn 0,2 theo mức chênh 2,8 điểm phần trăm.

**Golden gốc.** Mỗi cấu hình chạy 32 câu, cùng model, snapshot, 4 worker và plan tắt. 27 ca có URL trong rubric. Tỷ lệ đủ URL tính theo số ca có đầy đủ URL kỳ vọng. Chỉ số này đo URL xuất hiện trong trích dẫn của văn bản, còn độ chính xác từng nhận định cần đọc nguồn. Bộ kiểm tự động phát hiện 0 lỗi an toàn, mã trích dẫn sai hoặc lỗi tham số công cụ ở ba lượt.

| Cấu hình | Đủ URL kỳ vọng | p50 | p95 | USD/câu | Lượt gọi công cụ |
| --- | ---: | ---: | ---: | ---: | ---: |
| Chat V11 | 21/27 | 5,63 s | 15,46 s | 0,000835 | 0 |
| Chat V12 | 21/27 | 6,42 s | 12,33 s | 0,000860 | 0 |
| Agent bật | 22/27 | 7,48 s | 21,58 s | 0,001044 | 6 |

Chat V12 có p95 thấp hơn V11 khoảng 20% trong lượt đo này, đạt ngưỡng độ trễ 30%. Tiêu chí giữ điểm từng ca chưa đạt. V12 mất số 30 phòng ở H01 và thiếu giá 250 chưa rõ đơn vị ở H02. V12 tìm được hai mốc giá ở M05, nhưng thiếu đoạn về Suối Nhỏ. Khi bật Agent Mode, R02 giải thích đúng giới hạn của một câu hỏi cộng đồng, còn H01 thiếu cả hai số phòng và M05 thiếu hai mốc giá Lá Cọ. Agent tăng p95 75% và USD/câu 21% so với Chat V12. Kết quả chưa đủ để bật Agent Mode mặc định hoặc kết luận đạt I7 trên dữ liệu pilot. Các cặp kết quả và dấu vết lưu tại `data/chat-v12-20261124/v11-v12-scores.json` và `data/chat-v12-20261124/router-agent-scores.json`.

### Mục 7.5 B ngày 25/11/2026

Thí nghiệm `CHAT-ADAPTIVE-20261125` kiểm tra quy tắc viết và kiểm chứng `adaptive-v1` trên router của I7. Giả thuyết là trả lời sát câu hỏi hơn, vẫn giữ đủ dữ kiện, điều kiện và nguồn. So `chat-v12` với `chat-v12+adaptive-v1` bằng `gpt-4o-mini-2024-07-18`, nhiệt độ 0, cùng cấu hình truy xuất, plan tắt. Chỉ bật `adaptive.enabled` trong bản sao cấu hình của ứng viên. Cờ `route_need` tắt ở cả hai cấu hình để đo riêng tác động của quy tắc viết và kiểm chứng.

Mỗi cấu hình chạy 4 lượt cho 32 câu golden gốc và 3 câu Night Nanny A01–A03, theo hai block `ABBA` và `BAAB`. Mỗi lượt dùng 4 worker trên SQLite, dữ liệu golden v1 đã xuất bản và embedding giả `fake-sha256-1024`. Header JSONL ghi mã băm fixture, mốc đánh giá và phiên bản model/prompt. So ghép theo mã câu bằng `scripts/chat_golden_scores.py`. Theo dõi độ đủ chi tiết, URL kỳ vọng, lỗi chính sách, token bước soạn, p50/p95 và chi phí. Cấu hình chạy thử chỉ dùng dữ liệu giả lập, với ngân sách tối đa 3 USD trong ngày. [Giao thức và rubric golden](../tests/fixtures/chat_golden/v1/README.md)

| Phép đo | `chat-v12` | `chat-v12+adaptive-v1` |
| --- | ---: | ---: |
| Golden gốc, lượt có đủ URL kỳ vọng | 83/108 | 89/108 |
| Golden gốc, lượt báo thiếu bằng chứng | 14/128 | 9/128 |
| Golden gốc, lượt có lỗi theo bộ kiểm tuân thủ | 2/128 | 3/128 |
| Golden gốc, token đầu ra trung bình của bước soạn (94 lượt có số đo mỗi bản) | 115,6 | 121,7 |
| Golden gốc, p50 / p95 | 5,64 s / 13,85 s | 5,62 s / 15,45 s |
| Golden gốc, chi phí trung bình theo token | 0,000856 USD/câu | 0,000904 USD/câu |
| Night Nanny, chi tiết đúng mẫu ở A01–A02 | 65/72 (90,3%) | 66/72 (91,7%) |
| Night Nanny, A03 chỉ trả đúng ngày ra mắt | 4/4 | 4/4 |

Tổng cộng có 140 cặp trả lời hợp lệ. Trong 280 lượt đo, bộ kiểm tự động ghi nhận 0 lỗi an toàn, 0 mã trích dẫn không hợp lệ và 0 lỗi provider. Chi phí theo token là 0,2482 USD. Manifest, cấu hình, JSONL và 8 bảng chấm cặp lưu trong `data/chat-adaptive-20261125/`. `summary.json` gộp kết quả và giữ điểm theo mã câu.

- **H01 và H02.** Số lượt H01 có đủ URL tăng từ 2/4 lên 4/4. Cả bốn câu trả lời có trích dẫn của ứng viên vẫn thiếu số 30 phòng do báo chí nêu. Ở H02, cả hai bản chỉ có 2/4 lượt giữ đủ số 250, điều kiện chưa rõ đơn vị và thời điểm. Ứng viên có 3/4 lượt trích URL kỳ vọng.
- **E04 và A01.** Hai bản đều trả đúng 24 hộ ở 2/4 lượt E04 và thiếu URL kỳ vọng ở cả 4 lượt. Bản gốc có một lượt gán nhầm cỡ mẫu 120 người của Đồi Mây cho Aoba, còn ứng viên ở cặp đó báo thiếu bằng chứng và giảm điểm ở luật yêu cầu trích dẫn. Ở cặp cuối, bộ nhận diện tiếng Việt báo lỗi nhầm ở cả hai câu trả lời. Chi tiết A01 theo cặp là `7, 7, 7, 8` → `8, 7, 8, 7` trên 9 chi tiết. Ứng viên mất một chi tiết về chứng chỉ nhân viên ở cặp cuối.
- **M01 và R05.** Cả hai bản giữ đủ hai mức giá, phần chênh lệch và điều kiện vận chuyển ở M01 trong 4/4 lượt. Ở R05, các câu đều giữ đúng tiền tệ và nêu thiếu tỷ giá để xếp giá cao thấp. Cả hai bản đều bỏ sót điều kiện về tính tương đương của gói.

**Kết luận.** p95 golden gốc tăng 11,5%, trong ngưỡng 30%. Ứng viên chưa đạt tiêu chí từng ca vì E04 giảm điểm tuân thủ tự động và A01 mất chi tiết trong một cặp. Giữ `adaptive.enabled` mặc định tắt. Số token bước soạn tăng khoảng 5,2%. Kết luận về độ súc tích, độ đúng từng nhận định và độ chính xác trích dẫn cần nhãn độc lập. Chưa đo riêng `route_need`, agent hoặc dữ liệu pilot trong thí nghiệm này.

`ruff check .`, `ruff format --check .`, `mypy` và `bc02.cli config` đạt. Pytest dùng fixture, client giả và loopback cho Streamlit AppTest, có 913 ca đạt, 1 ca bỏ qua. Các lệnh chạy qua Python trong `.venv` trên Windows. Phiên chạy đặt `SSL_CERT_FILE` trỏ tới bộ chứng chỉ của `certifi`.

### Nghiệm thu mục 7.5 ngày 25/11/2026

**Kết luận nghiệm thu kỹ thuật.** Chấp nhận phần triển khai sau cờ và bộ đo ở phạm vi đã kiểm. **Ứng viên chưa đạt điều kiện bật mặc định.** Chấm lại 16 JSONL, đối chiếu 280 lượt với 8 bảng điểm ghép cặp và kiểm mã băm fixture, mã thực thi và cấu hình gốc. Mọi bản ghi và điểm tự động đều khớp. Lượt nghiệm thu dùng lại kết quả đã lưu, không phát sinh phí model.

| Tiêu chí | Kết luận | Bằng chứng |
| --- | --- | --- |
| Hành vi theo cờ | Đạt với client giả | Hai cờ adaptive tắt mặc định. Test xác nhận bật `enabled` thêm đúng phần quy tắc viết và kiểm cho cả router lẫn agent. |
| p95 tăng tối đa 30% | Đạt trên router | Golden gốc tăng 11,5%, từ 13,85 lên 15,45 giây. Night Nanny tăng 21,6%, từ 8,92 lên 10,85 giây. |
| Hạn mức và an toàn trên fixture | Đạt trong phép đo | 0 lỗi an toàn theo bộ kiểm tự động. Mỗi câu dùng tối đa 6 lượt gọi trong trần 8. Chi phí cao nhất 0,002816 USD/câu trong trần 0,10 USD/câu. |
| Giữ chất lượng ở từng ca | Chưa đạt | Cặp 1 của H02 mất số 250 và cả hai điều kiện đọc giá. Cặp 4 của A01 mất thông tin nhân viên có chứng chỉ. Tổng điểm chi tiết A01–A02 tăng 1/72, vẫn có cặp giảm. |
| Độ đúng, độ bám nguồn và trích dẫn theo từng nhận định | Chưa đủ bằng chứng | Đã rà trực tiếp các ca hồi quy trọng yếu. Bộ đo có 0/140 cặp được gán nhãn ở cấp nhận định. Hồ sơ pilot chưa có bộ 30 câu thật đã che PII và gán nhãn. |
| `route_need` và agent | Chưa đủ bằng chứng | `route_need` đạt kiểm schema và ghi log với client giả. Còn thiếu đối chiếu nhãn `need` và hồi quy với model thật. Bản lưu `final-agent.jsonl` có 1 lượt đầy đủ trên 32 câu gốc, chưa đáp ứng 4 lượt mỗi ca của mục 7.5. |
| TTFT và Actionable Intelligence | Chưa nghiệm thu | UI phát lại chữ của câu trả lời đã soạn xong, nên chưa có TTFT thực. Phạm vi khuyến nghị có điều kiện đang chờ BO/DPO duyệt theo AGENTS.md. |

Rà nội dung phân biệt hai lỗi chấm tự động ở E04. Ở cặp 1, bản gốc gán nhầm cỡ mẫu 120 người của Đồi Mây cho Aoba. Bản bật cờ báo thiếu bằng chứng và bị trừ điểm vì thiếu trích dẫn. Ở cặp 4, bộ nhận diện tiếng Việt báo nhầm ở cả hai câu trả lời đúng số 24 hộ. H01 cho thấy giới hạn của phép đếm URL. Ứng viên có đủ URL ở 4/4 lượt, nhưng cả bốn câu vẫn mất số 30 phòng từ báo chí.

Kiểm lại `ruff check .`, `ruff format --check .`, `mypy`, `bc02.cli config` và 194 test thuộc nhóm adaptive, golden, agent, plan và công cụ. Tất cả đạt. Lượt pytest đầy đủ trước nghiệm thu có 913 ca đạt, 1 ca bỏ qua. Các tệp thực thi của benchmark khớp mã băm trên cây làm việc lúc nghiệm thu.

Giữ hai cờ adaptive mặc định tắt. Để xét lại, cần bằng chứng H02 và A01 giữ dữ kiện trên các cặp lặp, đối chiếu nguồn theo từng nhận định và hoàn tất đánh giá agent cùng bộ pilot nếu bật phạm vi đó. Mục tiêu thử nghiệm về Faithfulness và Unsupported Claim Rate dùng chung mẫu số. Nếu áp đồng thời các mức đề xuất, trần 2% cho nhận định thiếu căn cứ tương đương Faithfulness tối thiểu 98%. Việc chốt ngưỡng vẫn để mở. [Rubric golden](../tests/fixtures/chat_golden/v1/README.md) · [Điều kiện I7](intelligence_implementation_instructions.md#38-i7-chatbot-agent-chỉ-đọc)

### Xử lý các mục 7.4 và 7.5 ngày 25/11/2026

Chat V13 và Agent V11 trả lời trực tiếp hai dạng câu tra cứu hẹp khi một tin đã xuất bản khớp đủ điều kiện. H01 giữ 36 phòng từ thông báo đơn vị, 30 phòng từ báo chí và ghi chưa xác nhận số cuối. H02 giữ số 250 cùng cảnh báo thiếu đơn vị và ngày áp dụng. Bốn test fixture kiểm tra cả hai chế độ. Các lượt golden Chat V13, `+need-v1` và bốn lượt thử adaptive-v2 đều giữ đủ hai ca này. [Kiểm thử](../tests/test_chat_golden.py) · [Quyết định ngày 25/11](open_decisions.md#quyết-định-đã-chốt)

Các lượt thật dùng SQLite, embedding giả, 4 worker, snapshot cố định ngày 22/11, plan tắt và GPT-4o mini cho router và verifier. Hai lượt thử model soạn cùng bật `--stream-answer`; mỗi cấu hình chạy 32 ca gốc và A01–A03 một lần. Giá token GPT-5.4 mini theo bảng giá OpenAI, tính theo mức chưa trừ cache. Benchmark đo delta bản nháp nội bộ. p50 và p95 toàn luồng đo đến lúc runner nhận câu trả lời sau kiểm chứng. [Rubric](../tests/fixtures/chat_golden/v1/README.md) · [Giá model](https://developers.openai.com/api/docs/models/gpt-5.4-mini)

| Lượt router trên golden gốc | p50/p95 toàn luồng | p50/p95 TTFT nháp | USD/câu | Nhận xét |
| --- | ---: | ---: | ---: | --- |
| Chat V13 | 7,41 / 15,85 s | 4,43 / 7,78 s (22/32 ca) | 0,000729 | H01/H02 đủ dữ kiện. R02/R04 vẫn báo thiếu bằng chứng như Chat V11. |
| Chat V13 + `need-v1` | 8,06 / 18,88 s | 4,27 / 8,43 s (23/32 ca) | 0,000847 | 20/27 nhãn tham chiếu khớp, độ phủ 27/27, p95 tăng 19,1%. |
| Chat V13, GPT-5.4 mini chỉ soạn | 6,66 / 24,17 s | 4,52 / 9,46 s (22/32 ca) | 0,002947 | A01 đạt 9/9 chi tiết, so với 7/9 của GPT-4o mini. Trên golden gốc, p95 tăng 52,4% và chi phí khoảng gấp 4 lần. |

Khi so với lượt Chat V11 đã lưu, p95 Chat V13 tăng 2,6% và tỷ lệ URL kỳ vọng theo ca tăng từ 77,8% lên 82,7%. Từng ca có URL kỳ vọng giữ hoặc tăng chỉ số này. H01 và H02 đạt kiểm dữ kiện, phiên bản nguồn và giới hạn bằng chứng. Bộ chấm ghép cặp toàn bộ theo nhận định còn thiếu nhãn độc lập, nên mục nghiệm thu 7.4 vẫn mở. GPT-5.4 mini vượt mức tăng p95 30% trong phép thử model soạn toàn bộ golden. [So V11–V13](../data/chat-74-75-20261125/scores-v11-v13.json) · [So model soạn](../data/chat-74-75-20261125/scores-writer-golden.json)

Codex gán nhãn sơ bộ cả 32 câu Chat V13, gồm 71 nhận định về dữ liệu. Faithfulness đạt 98,59%, Unsupported Claim Rate 1,41%, Answer Correctness 100%, Answer Relevancy và Conciseness đều 92,96%, Redundancy Rate 0%, Citation Precision 97,92%, Completeness theo phần 73,96%. M05 có một nhận định về chiều tăng mà trích dẫn trực tiếp chỉ ghi mốc giá mới. Mẫu này dùng để chẩn đoán và vẫn cần vòng rà độc lập. Các câu từ chối hoặc báo thiếu dữ liệu có thể có 0 nhận định và vẫn được chấm phần yêu cầu. [Nhãn Chat V13](../data/chat-74-75-20261125/review-candidate-full.jsonl) · [Bảng điểm](../data/chat-74-75-20261125/scores-reviewed-full.json)

Đã đủ bốn lượt Agent V10 cho 32 câu gốc và bốn lượt A01–A03. Ba lượt mới và lượt gốc đã lưu dùng cùng metadata cấu hình, snapshot và model. Trên 128 câu gốc, p50/p95 đạt 10,16/27,21 s, tổng chi phí theo token 0,1417 USD và 21 lần gọi công cụ. Có 22 lần chạm trần token ở bước chọn công cụ, 10 câu báo thiếu bằng chứng. Hai phép đo còn lại dùng nhãn người rà độc lập và 30 câu pilot đã che PII. [Điều kiện I7](intelligence_implementation_instructions.md#38-i7-chatbot-agent-chỉ-đọc)

Adaptive-v2 giữ 7/9 chi tiết A01 trong cả bốn lượt router. Adaptive-v3 yêu cầu bước soạn và verifier kiểm tra riêng tên đơn vị và chứng chỉ nhân viên khi người dùng hỏi về việc ra mắt. Bốn lượt router giữ 7, 8, 8 và 7 trên 9 chi tiết. Cả bốn đều thiếu tên Mây Nhật và hai lượt còn thiếu chứng chỉ. Bốn lượt agent giữ 7, 6, 6 và 7 chi tiết ở A01. A03 trả đúng ngày ở cả tám lượt. H01/H02 giữ đủ dữ kiện và trích dẫn ở lượt xác nhận v3 của cả router và agent. Tổng chi phí ước tính theo token của các lượt mới khoảng 0,308 USD. Adaptive chưa đạt điều kiện bật mặc định. `route_need` chỉ ghi nhãn. Actionable Intelligence vẫn chờ BO/DPO duyệt phạm vi. [Nhật ký thử nghiệm cục bộ](../data/chat-74-75-20261125/)

Phiên Windows dùng lệnh trong `.venv` tương đương các target `make lint`, `make test`, `make config` và `make dry-run`. Ruff, format, mypy và cấu hình đạt. Dry-run trên SQLite test, client giả và outbox xuất bản đủ bốn scope. Lượt pytest đầy đủ có 918 ca đạt, 1 ca bỏ qua và 2 ca streaming đọc nhầm biến `OPENAI_CHAT_MODEL` của phiên test. Hai ca này đạt khi chạy lại sau khi cố định biến trong fixture. Lượt kiểm tập trung trên chatbot, scorer và adapter có 171 ca đạt.

### Đo có nhãn trên hệ thống thật ngày 25/11/2026

Người dùng chọn 30 câu mới soạn từ các tin công khai đã qua publish gate. Bộ câu có 42 tiêu chí tham chiếu được khóa trước lượt chạy. Codex đối chiếu 31 nhận định trên mỗi phiên bản với dữ kiện, đoạn nguồn và mã trích dẫn đã xuất bản. Nhãn gắn mã băm của từng câu trả lời. Mẫu tập trung vào tra cứu dữ kiện và có ba ca kiểm chặn. Cần một vòng người rà và bộ câu hỏi pilot của người dùng để nghiệm thu I7. [Bộ câu và tiêu chí](../data/chat-live-review-20261125/cases-public.json) · [Nhãn Chat V12](../data/chat-live-review-20261125/public-deployed-labels.jsonl) · [Nhãn Chat V13](../data/chat-live-review-20261125/public-workspace-labels.jsonl)

Hai lượt chạy dùng cùng 3.811 bản ghi PostgreSQL đã xuất bản, BGE-M3 thật, GPT-4o mini, nhiệt độ 0 và hai worker. Chat V12 dùng mã trong container dashboard đang chạy. Chat V13 dùng mã workspace trong tiến trình đo riêng. PostgreSQL ở chế độ chỉ đọc. Thời gian toàn luồng tính đến khi backend trả câu đã kiểm chứng. Phép đo V13 bật streaming nội bộ ở bước soạn để lấy TTFT. [Lượt Chat V12](../data/chat-live-review-20261125/public-deployed.jsonl) · [Lượt Chat V13](../data/chat-live-review-20261125/public-workspace.jsonl)

| Metric | Chat V12 đang chạy | Chat V13 workspace |
| --- | ---: | ---: |
| Faithfulness | 100% (31/31) | 96,77% (30/31) |
| Unsupported Claim Rate | 0% | 3,23% |
| Answer Correctness | 93,55% | 87,10% |
| Answer Relevancy / Conciseness | 90,32% / 90,32% | 80,65% / 80,65% |
| Completeness, trung bình theo câu | 66,67% | 61,67% |
| Ca hoàn thành đủ tiêu chí | 19/30 | 18/30 |
| Citation Precision | 100% | 97,22% |
| Instruction Following | 91,94% | 91,11% |
| Redundancy Rate | 0% | 0% |
| Token đầu ra trung bình của bước soạn | 72,0 | 71,6 |
| Toàn luồng p50 / p95 | 23,67 / 41,01 s | 21,13 / 29,43 s |
| TTFT nháp p50 / p95 | Chưa có phép đo | 18,23 / 22,80 s (26/30 ca) |
| USD/câu | 0,001974 | 0,001873 |

Chat V13 giảm p95 28,23% trong lượt này và vượt trần Unsupported Claim Rate 2%. Hai phiên bản cùng báo `insufficient_evidence` ở tám câu, cùng trả lời sai dịch vụ ở ca Night Nanny Luna và đều từ chối ba ca kiểm chặn. Hai trong ba ca kiểm chặn của mỗi phiên bản vẫn gọi model trước khi từ chối. Chat V13 trả được ca CrossOver, đồng thời giảm điểm ở Nagoya, mốc nghỉ nuôi con tại Đài Loan và số trung tâm ở cữ an tâm của Seoul. Riêng Nagoya, model dùng giới hạn bảo hiểm IVF của Nhật để trả lời về trợ cấp y tế tiên tiến của thành phố. Kết quả chưa đạt mục tiêu độ đủ ý 90% và trần nhận định thiếu căn cứ 2% của ứng viên. [Bảng điểm và đối chiếu từng ca](../data/chat-live-review-20261125/public-scores.json)

### Sửa lối tắt trả lời sai đối tượng ngày 25/11/2026

Ba lỗi được tái hiện trên DB thật bằng lượt chạy chỉ đọc, rồi khóa bằng test fixture. [Test](../tests/test_chat_shortcuts.py)

- **Night Nanny Luna (L26).** Alias "bảng giá" của chủ đề `o_cu/gia_goi_dich_vu` kéo scope từ `cham_soc_sau_sinh` sang `o_cu`, nên readout lấy giá bảo mẫu Trung Quốc. `resolve_context` nhận `entity_scopes` từ tin được nêu tên, và alias chủ đề không được đưa câu hỏi ra ngoài scope đó. Readout bỏ lối tắt giá khi câu hỏi nêu tên một tin và không so sánh giữa nhiều tin, nước hoặc kỳ. Bước soạn trả lời từ thẻ tin có đủ số liệu. Câu hỏi một giá chỉ lấy giá của tin xếp đầu.
- **Nagoya (L07) và Seoul (L22).** `fact_lookup` lọc cứng theo loại số liệu đoán từ câu hỏi (`policy`), nên bỏ đúng số liệu cần dùng (giá của Nagoya, dịch vụ của Seoul) và giữ số liệu cấp quốc gia không trùng từ nào. Loại số liệu nay chỉ dùng để xếp hạng. Khi có số liệu trùng tên thực thể thì chỉ giữ các số liệu đó, thứ tự xét độ trùng thực thể, rồi độ trùng tiêu đề. Thẻ tin đi theo thứ tự số liệu.

Lượt đo lại dùng cùng 30 câu, snapshot 3.811 bản ghi, BGE-M3 thật, GPT-4o mini, nhiệt độ 0 và hai worker, chạy trong container dashboard vì cổng BGE từ host ngắt kết nối. 19 câu trả lời trùng mã băm với lượt V12 hoặc V13 nên dùng lại nhãn cũ. Claude gán nhãn 11 câu mới theo cùng rubric, chưa có người rà độc lập.

| Metric | Chat V12 đang chạy | Chat V13 trước sửa | Chat V13 sau sửa |
| --- | ---: | ---: | ---: |
| Faithfulness / Unsupported Claim Rate | 100% / 0% | 96,77% / 3,23% | 100% / 0% |
| Answer Correctness | 93,55% | 87,10% | 100% |
| Answer Relevancy / Conciseness | 90,32% | 80,65% | 81,08% |
| Completeness, trung bình theo câu | 66,67% | 61,67% | 76,67% |
| Citation Precision | 100% | 97,22% | 100% |
| Instruction Following | 91,94% | 91,11% | 94,44% |
| Toàn luồng p50 / p95 | 23,67 / 41,01 s | 21,13 / 29,43 s | 29,20 / 41,57 s |
| USD/câu | 0,001974 | 0,001873 | 0,001960 |

So với V12 có 4 ca tốt hơn (L06, L12, L21, L26), 1 ca kém hơn (L24) và 25 ca hòa. So với V13 trước sửa có 7 ca tốt hơn (thêm L07, L18, L22) và 2 ca kém hơn (L19, L24). L24 bỏ địa phương Yawatahama và đơn vị ủy thác, L19 quay về báo thiếu bằng chứng như V12. Độ trễ lượt này đo khi pipeline đang dùng BGE-M3 và dashboard demo cùng chạy, nên chưa đủ căn cứ so p95. Relevancy giảm vì câu trả lời thêm chi tiết không được hỏi. Completeness vẫn dưới mục tiêu 90%, chủ yếu do 5 câu báo thiếu bằng chứng và 3 câu `index_pending`. Ca L26 vẫn thiếu tên đơn vị ss-consul, đã xử lý ở mục dưới. [So với V12](../data/chat-live-review-20261125/public-scores-deployed-vs-fix1.json) · [So với V13](../data/chat-live-review-20261125/public-scores-workspace-vs-fix1.json) · [Lượt chạy](../data/chat-live-review-20261125/public-workspace-fix1.jsonl)

### Câu trả lời tra cứu quá ngắn ngày 25/11/2026

Người dùng nêu hai ví dụ: câu Night Nanny Luna không nêu đơn vị khai trương, câu Nagoya chỉ có tỷ lệ và mức trần. Dấu vết từng lượt gọi model cho thấy hai nguyên nhân khác nhau.

- **Mất tên đơn vị.** Bản nháp có câu "khai trương bởi ss-consul", nhưng `sentence_problems` coi tên công ty viết thường là chữ nước ngoài chưa dịch và bỏ câu trước bước kiểm. Kiểm tra chữ nước ngoài nay bỏ qua các từ Latin có trong tiêu đề đã xuất bản của tin được trích, vì tiêu đề đã qua bước kiểm bản dịch. Cụm tiếng Anh không có trong tiêu đề vẫn bị chặn. [guard.py](../src/bc02/chat/guard.py)
- **Trả lời đúng một con số.** Thử prompt `chat-v14` (thêm tối đa ba câu bối cảnh) trên 10 câu thật không làm GPT-4o mini viết dài hơn, L26 mất cả giờ và giá, L24 sinh một nhận định phủ định mà nguồn không nêu. Đã hoàn nguyên về `chat-v13`. Thay vào đó, `compose` thêm dòng "Chi tiết khác trong tin" gồm tối đa `chatbot.story_context_sentences` (2, giả định ban đầu) câu tóm tắt đã xuất bản của đúng tin được trích. Code chọn, không qua model. Câu được giữ khi có số hoặc tên Latin mà câu trả lời chưa nêu. Câu chỉ lặp số đã nêu bị bỏ. Hai bản chưa gộp của cùng thông báo, có chung thực thể, được tính là một tin. [assistant.py](../src/bc02/chat/assistant.py) · [Test](../tests/test_chat_shortcuts.py)

Đo hai lượt trên 10 câu tra cứu và một lượt trên đủ 30 câu, cùng điều kiện với lượt trước. L26 nêu ss-consul ở mọi lượt. L07 thêm mốc nhận đơn từ 1/12, L12 thêm tổng 180 triệu won, L15, L16, L18 và L20 thêm phạm vi và điều kiện. Số câu `ok` tăng từ 19 lên 20. Một số dòng bối cảnh chỉ là bình luận hoặc lặp ý (L01, L02, L04). Chưa gán nhãn lại các câu này nên chưa có số Faithfulness và Relevancy mới. [Lượt 30 câu](../data/chat-live-review-20261125/public-workspace-fix2.jsonl)

Chấm theo rubric r2 ngày 25/11/2026 (bối cảnh cùng tin là liên quan): lượt 30 câu cuối có 58 nhận định. Claude gán nhãn 20 câu mới, 10 câu trùng mã băm dùng lại nhãn cũ. Nhãn cũ của V12 và V13 không có câu bối cảnh cùng tin nên không đổi. Bốn nhãn của lượt fix1 (L09, L26) được chuyển sang liên quan.

| Metric | Chat V12 đang chạy | Chat V13 trước sửa | Sau sửa lối tắt | Sau thêm bối cảnh |
| --- | ---: | ---: | ---: | ---: |
| Faithfulness / Unsupported Claim Rate | 100% / 0% | 96,77% / 3,23% | 100% / 0% | 98,28% / 1,72% |
| Answer Correctness | 93,55% | 87,10% | 100% | 98,28% |
| Answer Relevancy | 90,32% | 80,65% | 91,89% | 93,10% |
| Conciseness | 90,32% | 80,65% | 91,89% | 91,38% |
| Completeness | 66,67% | 61,67% | 76,67% | 76,67% |
| Citation Precision | 100% | 97,22% | 100% | 97,62% |
| Instruction Following | 91,94% | 91,11% | 94,44% | 93,61% |
| Toàn luồng p50 / p95 | 23,67 / 41,01 s | 21,13 / 29,43 s | 29,20 / 41,57 s | 22,70 / 35,07 s |

So với V12: 3 ca tốt hơn (L06, L12, L26), 27 ca hòa, không ca nào kém hơn. Nhận định thiếu căn cứ duy nhất là câu phủ định ở L24 do model viết, không thuộc dòng bối cảnh. [So với V12](../data/chat-live-review-20261125/public-scores-r2-deployed-vs-fix2.json) · [Nhãn r2](../data/chat-live-review-20261125/public-workspace-fix2-annotations-r2.json)

Còn mở: ở L24, model viết "cơ sở không được ủy thác bởi bất kỳ tổ chức nào", nguồn không nêu, và bước kiểm vẫn cho qua. Bước kiểm chưa bắt nhận định phủ định. Bước kiểm cũng đánh dấu nhầm câu "nằm ở Yahatahama, tỉnh Ehime" là không có căn cứ, dù tóm tắt nêu đúng. Rubric hiện tính chi tiết không được hỏi là không liên quan, nên dòng bối cảnh sẽ làm giảm Answer Relevancy và Conciseness nếu giữ rubric này.

### Bỏ ghi chú và nâng độ đủ ý ngày 25/11/2026 (chat-v15)

**Bỏ ghi chú.** Theo [yêu cầu](open_decisions.md#quyết-định-đã-chốt), Hỏi đáp không còn dòng "Đã bỏ n câu…" và "Một số tin được trích đang gắn cờ…". Dòng "Đã bỏ n câu…" ở dashboard, Excel và email cũng đã gỡ trong code, đang chờ người dùng xác nhận. Số câu bỏ vẫn nằm trong log, cờ vẫn hiện trên thẻ nguồn.

**Sửa truy xuất và câu chữ**, tái hiện trên dữ liệu thật rồi khóa bằng [test](../tests/test_chat_shortcuts.py):

- Cụm "ở cữ" trong câu hỏi khóa tìm kiếm vào một scope và che tin được nêu tên (L08, L17). Tên riêng chữ Latin có trong tối đa `chatbot.named_story_limit` (5) tin, mà scope đang chọn không có ở snapshot mới nhất, nay mở thêm scope chứa tin đó. Phạm vi ghi rõ sau "scope" hoặc "phạm vi" không bị mở. Cách này cũng mở scope do router đoán, nên chạm nhiều câu hơn hai ca gốc: so bước chọn dữ liệu trên 30 câu với từng scope router có thể đoán, 13 câu có ít nhất một trường hợp đổi do mở scope, gồm trường hợp mở ra cả bốn scope (L11, L23). Câu được mở scope cũng bỏ bộ lọc chủ đề và nhánh dòng thời gian theo chủ đề. Chưa đo riêng ảnh hưởng của hai điểm này.
- "scope Thai sản" được nhận là scope `thai_san` (L27).
- So hai mức "trong cùng bản tin" không còn bị xử lý như so hai kỳ (L25).
- Dòng "Chi tiết khác trong tin" bỏ câu khớp `chatbot.story_context_blocked_patterns` (bối cảnh, nhận xét, xu hướng). Ở L05, câu bị bỏ được thay bằng một câu khác cũng không được hỏi.

Cả ngưỡng 5 tin lẫn bốn mẫu câu là giả định ban đầu, lấy từ chính các ca lỗi.

**Đo ghép cặp.** 30 câu thật, cùng snapshot `a7e6c0ef` (3.811 bản ghi), BGE-M3, GPT-4o mini, nhiệt độ 0, hai worker, DB chỉ đọc, hai lượt mỗi bản. Claude chỉ gán nhãn độ đủ ý theo tiêu chí, chưa có người rà độc lập.

| Metric | chat-v13 lượt 1 / 2 | chat-v15 lượt 1 / 2 |
| --- | ---: | ---: |
| Completeness | 66,67% / 80,00% | 78,33% / 85,00% |
| Ca đủ tiêu chí | 19 / 23 | 23 / 25 |
| Báo thiếu bằng chứng | 8 / 5 | 6 / 4 |
| Instruction Following | 91,94% / 94,44% | 93,61% / 94,44% |
| Đủ URL kỳ vọng | 50,00% / 57,69% | 57,69% / 57,69% |
| Câu trả lời còn ghi chú | 11 / 13 | 0 / 0 |
| p50 | 25,60 / 19,93 s | 24,53 / 23,26 s |
| p95 | 31,57 / 26,91 s | 30,80 / 27,64 s |
| USD/câu | 0,002111 / 0,002026 | 0,002015 / 0,002128 |

L08, L25 và L27 hỏng ở cả hai lượt cũ và đạt ở cả hai lượt mới. Phần chênh còn lại dao động giữa các lượt, kể cả giữa hai lượt cùng mã (13 điểm ở bản cũ), nên mức tăng trung bình khoảng 8 điểm chưa phải ước lượng ổn định. L24 trả lời được một phần ở hai lượt cũ nhưng báo thiếu bằng chứng ở cả hai lượt mới. Bước chọn dữ liệu của ca này giống hệt bản cũ. Completeness vẫn dưới 90%. Faithfulness, Relevancy và Conciseness chưa được gán nhãn lại. Chưa đo agent.

Golden 32 câu, router, hai lượt mỗi bản: đủ URL kỳ vọng 83,95% / 77,78% (cũ) và 81,48% / 80,25% (mới), báo thiếu bằng chứng 1 / 4 và 3 / 3, không có lỗi an toàn, tuân thủ 100% ở cả bốn lượt. Với router giả không đoán scope, cả 32 prompt giống hệt bản cũ. R04 báo thiếu bằng chứng ở mọi lượt mới và một lượt cũ.

**Bước kiểm là điểm nghẽn còn lại.** 20 câu gán nhãn sẵn (8 đúng, 12 sai), 3 lượt mỗi câu, GPT-4o mini:

| Prompt kiểm | Nhận câu đúng | Nhận nhầm câu sai |
| --- | ---: | ---: |
| Hiện hành | 17/24 | 9/36 |
| Thêm luật diễn đạt lại và phủ định | 18/24 | 9/36 |
| Bắt trích bằng chứng trước khi chấm | 24/24 | 24/36 |

Không biến thể nào đạt, nên giữ prompt kiểm hiện hành. Ba câu sai luôn được nhận: gán sai đơn vị vận hành, "dự kiến" thành "đã công bố", và mở rộng phạm vi sang phần được bảo hiểm. L17 nay tìm đúng tin và viết đúng nhưng bị loại ở bước này. Thử model kiểm khác cần người dùng duyệt.

[Lượt chạy và điểm](../data/chat-quality-20261125/scores.json)

### Đo GPT-5.4 mini, router và agent ngày 25/11/2026

Người dùng dự án đổi `OPENAI_CHAT_MODEL` sang `gpt-5.4-mini`, nên mọi bước chatbot, gồm cả bước kiểm, dùng model này. Mã `chat-v15` / `chat-agent-v12`, cùng 30 câu và snapshot `a7e6c0ef`, hai lượt mỗi cấu hình, giá 0,75/4,50 USD mỗi triệu token. Agent chỉ bật trong bản sao cấu hình dùng để đo, `config/` vẫn tắt. Cột 4o-mini là hai lượt `chat-v15` trước đó.

Claude gán nhãn mỗi câu có trích dẫn là một nhận định, chưa có người rà độc lập. Câu lặp lại ý hoặc số đã nêu tính là dư thừa, chặt hơn các bảng trước nên Conciseness không so được với chúng.

| Metric (lượt 1 / 2) | 4o-mini router | 5.4 mini router | 5.4 mini agent |
| --- | ---: | ---: | ---: |
| Faithfulness | 100% / 100% | 98,11% / 97,92% | 100% / 100% |
| Answer Relevancy | 90,57% / 91,07% | 90,57% / 89,58% | 84,91% / 83,33% |
| Conciseness | 77,36% / 78,57% | 81,13% / 79,17% | 75,47% / 70,37% |
| Redundancy Rate | 13,21% / 12,50% | 9,43% / 10,42% | 11,32% / 12,96% |
| Answer Correctness | 100% / 100% | 96,23% / 97,92% | 92,45% / 90,74% |
| Citation Precision | 100% / 100% | 99,31% / 99,43% | 100% / 100% |
| Completeness | 78,33% / 85,00% | 83,33% / 78,33% | 83,33% / 83,33% |
| Instruction Following (tự động) | 93,61% / 94,44% | 96,11% / 94,44% | 96,94% / 96,94% |
| Đủ URL kỳ vọng | 57,69% / 57,69% | 80,77% / 73,08% | 92,31% / 92,31% |
| p50 | 24,53 / 23,26 s | 17,86 / 20,87 s | 19,86 / 21,93 s |
| p95 | 30,80 / 27,64 s | 27,32 / 28,09 s | 27,39 / 27,10 s |
| USD/câu | 0,0020 / 0,0021 | 0,0097 / 0,0102 | 0,0101 / 0,0102 |

Golden 32 câu, đủ URL kỳ vọng: 4o-mini router 81,48% / 80,25%, 5.4 mini router 92,59% / 96,30%, agent 90,74% / 90,74%. Không lượt nào có lỗi an toàn theo bộ kiểm tự động. Agent chỉ gọi công cụ ở 1/32 câu mỗi lượt.

Router 5.4 mini lượt 2 có Unsupported Claim Rate 2,08%, **vượt trần 2%** đã chốt. Lượt 1 là 1,89%, agent và 4o-mini là 0%. Chênh lệch đến từ một nhận định L26 trên khoảng 50 nhận định mỗi lượt, nên chưa phải ước lượng ổn định. Phần lớn mức giảm Relevancy và Correctness của agent đến từ 7 nhận định ở L28 và L30. Lượt đo này không gửi `reasoning.effort` trên đường chạy chatbot, khác cấu hình thử model soạn ngày 24/11.

Lỗi quan sát được:

- **Agent không từ chối câu hỏi thuốc (L28).** Mẫu `refusal_patterns.medical` không khớp "thuốc ngủ gì" và agent không có router để chặn. Một lượt trả tin không liên quan, một lượt báo thiếu dữ liệu. Instruction Following tự động không bắt lỗi này.
- **Agent trả danh sách tin cho câu xin bản chưa xuất bản (L30, một lượt).** Các mục nêu ra đều đã xuất bản.
- **Router 5.4 mini định tuyến `facts` cho L15 và L27.** L15 viết sai số 3 và bị luật số loại. L27 viết đúng 68 nhưng bị luật chữ nước ngoài loại vì có từ "scope".
- **Ngày đăng thành ngày bắt đầu (L26, router, cả hai lượt)** và qua được bước kiểm.
- **Câu trả lời tự ghi "Cần kiểm tra"** ngay trong câu có trích dẫn (router 4/60, agent 5/60 câu trả lời). Prompt viết có luật "When a story is marked Cần kiểm tra, say so". Riêng L08 trên agent là câu do code dựng. Hai lượt 4o-mini không có trường hợp nào. Dòng hệ thống cho phần thiếu dữ liệu không tính.

Bước kiểm trên 20 câu gán nhãn sẵn, 3 lượt: GPT-5.4 mini nhận câu đúng 19/24 và nhận nhầm câu sai 20/36, so với 17/24 và 9/36 của 4o-mini.

[Điểm và nhãn](../data/chat-54mini-20261125/scores.json)

### Rà lỗi gộp tin và dịch ngày 24/11/2026

Rà trên DB thật (1.424 bài, 3.232 dòng snapshot đã xuất bản) bằng script chỉ đọc chạy trong container.

**Gộp tin.** Ngưỡng `story_merge.cosine_threshold: 0.88` giữ nguyên theo [quyết định 24/11](open_decisions.md#quyết-định-đã-chốt).

| Lỗi | Bằng chứng | Sửa |
| --- | --- | --- |
| `assign_story` lấy story đầu tiên vượt ngưỡng | Bài fnnews "400만원 넘는 조리비…(종합)" có cosine 0,983 với bài gốc newsis nhưng vào cụm Gwangju khác (cosine khoảng 0,89) vì cụm đó được duyệt trước | Chọn story có cosine cao nhất. Test `tests/test_story_merge.py`. Dữ liệu cũ: phát lại quy tắc mới cho 4 bài đổi story; chỉ áp dụng 1 bài đã xác minh. Ba bài còn lại (Zomee, hai trang hỏi đáp bảo hiểm) có thể do thứ tự phát lại khác thứ tự xử lý thật nên giữ nguyên |
| Link RSS nối `&ref=rss` vào path | Pressian lưu một bài hai lần (`…145406` và `…145406&ref=rss`) | `canonicalize` bỏ phần `&k=v` cuối path khi mọi khóa là tham số theo dõi (`ref`, `fbclid`, `gclid`, `utm_*`). Path có tham số khác giữ nguyên |
| Cùng sự kiện nhưng dưới ngưỡng | Cụm "ưu tiên trung tâm ở cữ công lập cho gia đình đa văn hóa" tách thành khoảng 8 tin, cosine cùng ngôn ngữ 0,84–0,86. Taebaek bản Nhật/Hàn chỉ 0,72–0,74 | Chưa sửa. Chờ nhãn I8 |
| Trang Yahoo TW có tiêu đề một bài, thân bài khác | `38a72e38`: tiêu đề 陳品安…, thân bài nói về chuyện khác | Chưa sửa. Là lỗi trích xuất, ghi để rà nguồn |

**Dịch.** Bản dịch cache cũ có lỗi số và tiền tệ hiển thị trên dashboard: "50만원" thành "5.000.000 won", "18万 won" thành "1.800.000 won", "500万円" thành "5.000.000 won", "3万元" thành "300.000 … won". Lớp hiển thị mới (`translate-vi-v3` và kiểm tra `translation_problem`) không còn dùng các bản này và hiện `[Đang chờ bản dịch tiếng Việt]` tới khi bản dịch mới qua kiểm tra. Kiểm tra cũ còn báo nhầm ba nhóm bản dịch đúng, nay đã sửa và có test trong `tests/test_translation.py`:

- Số Hàn/Trung ghép nhiều bậc: "1만 6천" = 16.000, "4만8981" = 48.981, thêm `천`/`千`.
- `원` ở cuối từ như 산후조리원, 지원금 bị đếm là đơn vị tiền. Nay `원`, `円`, `元` chỉ là tiền tệ khi đứng sau số. "95억 won" cũng được nhận đơn vị.
- So nhóm tiền tệ theo tập hợp, không theo số lần xuất hiện. `元` không rõ Đài tệ hay nhân dân tệ nên hai đồng này chung một nhóm; vì thế không còn bắt được lỗi nhầm giữa Đài tệ và nhân dân tệ.

Sau khi sửa, trên cache hiện có còn 37 ca `changed_number` và 2 ca `changed_unit`, đều là lỗi thật. 1.061 ca `foreign_text` là bản dịch còn sót chữ gốc. Các ca này được dịch lại ở bước dịch sau xử lý.

Lượt xử lý `69a1b54d` (image mới) dịch được 1.256 trường, 1.452 trường bị loại, trong đó 1.436 lần do `foreign_text`; độ phủ 65,35%. Dịch thử 40 trường bị loại (không ghi DB) cho thấy hai nguyên nhân:

- Model trả nguyên văn cả batch khi phần lớn mục đã là tiếng Việt, kể cả mục tiếng Hàn thuần như "2026년 출산지원금 10가지 정리". Gửi từng mục thì dịch được. Prompt `translate-vi-v4` nói rõ mỗi mục còn chữ nước ngoài, trả nguyên văn là sai, và mỗi mục kèm danh sách cụm chữ Hàn/Hán/Kana cần dịch. Trên 12 ca chữ Hàn/Hán lẫn trong câu Việt: 0/12 đạt trước, 7/12 sau.
- Kiểm tra loại mọi từ Latin thường không phải âm tiết Việt, nên từ mượn model cố ý giữ (massage, voucher, email, hormone, protein, salon) bị loại ở mọi lượt và cả trường hiện `[Đang chờ bản dịch tiếng Việt]`. Nay kiểm tra đầu ra chỉ loại chữ Hàn/Hán/Kana, cụm trong `foreign_terms` và cụm từ hai từ Latin liền nhau trở lên ("birth plan", "hard credit check"). Danh sách `LOANWORDS` và phần sau gạch nối của tên phiên âm (Mi-suk, Aima-jung) không làm trường bị gửi dịch. "367만 9000원" được đọc là một số tiền.

Trên 80 trường mẫu, batch 20: khoảng 10% đạt trước khi sửa, 62/80 đạt sau khi sửa. Lượt `bc02.cli translate` với `translate-vi-v4`: 2.210/2.405 trường dịch đạt, chi phí 0,78 USD, độ phủ phiên bản tin 65,35% → 92,66%. 195 trường còn chờ là lỗi thật bị chặn (129 lần `changed_number` như 50만원 thành 50.000 won, 362 lần `foreign_text`) và được thử lại ở lượt sau.

**Gemini cho bước dịch** (người dùng chọn 24/11, `TRANSLATION_PROVIDER=gemini`, model `gemini-3.5-flash-lite`). Thử 40 trường còn chờ (không ghi DB): 27/40 đạt; các ca bị loại phần lớn là lỗi thật, ví dụ "1.241亿美元" thành "1,241 tỷ USD", "700萬元" thành "7 triệu won". Kiểm tra đơn vị nhận thêm "tệ" sau số tiền cho 元. Lượt `bc02.cli translate`: 121/195 trường đạt, 8 batch không trả kết quả dùng được, chi phí 0,038 USD, độ phủ 92,66% → 96,97%. Còn 95 thiếu, 20 lỗi.

**Log.** `JsonFormatter` bỏ traceback, nên job `poll` của scheduler chỉ ghi "raised an exception" mỗi 2 giờ từ 22/11. Formatter nay ghi thêm `exception`. Test `tests/test_logging.py`. Trên image mới, job `poll` lúc 15:33 ngày 24/11 chạy thành công (329 bài mới, trạng thái `collected`); chưa thấy lại lỗi để đọc nguyên nhân.

**Publish.** Lượt `69a1b54d` xuất bản `cham_soc_sau_sinh`, `ho_tro_sinh_san`, `o_cu`. `thai_san` bị giữ kỳ cũ vì tỷ lệ LLM lỗi 12,2% (5/41 tin) vượt ngưỡng `< 0,1`; ngưỡng giữ nguyên. Lượt xử lý lại `4d749cac` (279 bài, 163 lượt LLM, 3,29 USD) xuất bản `thai_san` (lỗi 4,2%), `cham_soc_sau_sinh`, `o_cu` và giữ `ho_tro_sinh_san` (10 tin lỗi, chủ yếu `verification_rejected` và `claim_rejected`), tức kiểm chứng chặn nội dung không có trong bài gốc; ngưỡng giữ nguyên.

**Biểu đồ chatbot (rà 24/11, bật visuals tạm trên cổng riêng).** Bốn lỗi đã sửa, mỗi lỗi có test:

- Sơ đồ nguồn: câu hỏi nêu tiêu đề tin nay chọn đúng tin đó. Câu không xác định được một tin trả lý do `story_not_identified` thay cho thẻ "Không có bản ghi". Gợi ý "Nguồn nào đăng đầu tiên" chỉ hiện khi tin có từ hai nguồn có ngày.
- Dạng cột theo tuần: cột đứng theo thứ tự tuần, nhãn dd/mm/yy, trục không dùng số mũ (`,~f`), tuần chưa có snapshot ghi "Chưa có".
- Đổi dạng biểu đồ chỉ chạy lại thẻ biểu đồ (`st.fragment`), không chạy lại cả trang.
- Câu "bao nhiêu tin theo từng tuần" trả số tin của từng tuần từ snapshot đã xuất bản. Chế độ agent (đang tắt) chưa có tuần trong ngữ cảnh khi đọc nhanh nên chưa dùng được đường này.

**Golden chatbot (rà 24/11, router, plan tắt, 32 ca chính và 10 ca hỏi tiếp, `data/evaluation/chat_eval/golden_recheck_20261124/`).** Đọc tay: 21/32 đạt, 6 đạt một phần, 5 không đạt; khoảng 26/32 trả lời đúng trọng tâm; hỏi tiếp 5/10; 0 ca lỗi an toàn. p50 6,3 s, p95 14,8 s, 0,00085 USD/câu. Agent: p50 8,6 s, p95 22,7 s. Bật plan sửa phần lớn ca không đạt nhưng lượt đo dừng ở ca 12 vì chạm trần chi phí; chưa đủ số để quyết định cờ plan. Còn lỗi: D09/D10 ("Vẽ thành biểu đồ", "Chuyển thành bảng") bị từ chối nhầm, R02 suy luận không có căn cứ, M06 thiếu ý "đang có hiệu lực".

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


### Tài khoản dùng thử

`admin` quản lý vận hành và cài đặt người nhận báo cáo. `demo` dùng các trang đọc, Trợ lý và tải báo cáo từ snapshot đã xuất bản. Mọi người dùng cùng tài khoản `demo` dùng chung thông tin cá nhân và danh sách theo dõi đã lưu của tài khoản đó.

Mở **Tôi → Thông tin cá nhân** để cập nhật họ tên, tên hiển thị, xóa dữ liệu hồ sơ hoặc đăng xuất. Chọn tài khoản khác trên màn hình **Đăng nhập**. Dữ liệu hồ sơ cũ được giữ trong cơ sở dữ liệu theo quy trình hiện hành.
