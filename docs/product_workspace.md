# Theo dõi chủ đề trong BC02

## Sử dụng

1. Mở **Cập nhật của tôi**. Xem kỳ và giờ xuất bản của từng scope, sau đó chọn **Xem tất cả cập nhật** hoặc mở **Chủ đề** để tìm và theo dõi. Khi một scope bị giữ, trang hiển thị kỳ đang dùng của scope đó.
2. Chọn **Xem diễn biến**, mở **Bằng chứng** rồi dùng **Mở bằng chứng** để đối chiếu bài gốc. Trong hồ sơ có thể chọn hai kỳ để xem mốc tin và phần thay đổi. Thời điểm bài đăng và thời điểm phát hiện có nhãn riêng.
3. Chọn **Hỏi về chủ đề** hoặc **Hỏi về nội dung này**. Trang **Hỏi đáp** giữ bố cục ngày 13/11 (nhập tên người dùng, nút tùy chọn, memory, chỉ mục). Khung **Phạm vi hỏi đáp** trên đầu luồng chat cho biết chủ đề, scope, quốc gia và kỳ; câu gợi ý là một nút, chỉ gửi khi bấm. **Bỏ phạm vi** hoặc **Cuộc trò chuyện mới** quay về hỏi đáp thường có memory. Có thể đặt phạm vi trong nút tùy chọn. Câu trả lời có thêm bảng số liệu đã kiểm chứng, câu hỏi tiếp và nút thử lại khi provider lỗi.
4. Mở **Số liệu thị trường** để xem giá, quy mô, chính sách, dịch vụ đã kiểm chứng theo loại và quốc gia, ma trận độ phủ và link nguồn. Chọn một dòng để thêm vào bản tổng hợp hoặc hỏi tiếp. Trong hồ sơ chủ đề, tab **Luồng thông tin** cho biết nhóm nguồn nào đăng trước, tin đi qua những trang và ngôn ngữ nào. Vai trò nguồn cấu hình trong `config/discourse.yaml`. Chi tiết ở [giá trị sản phẩm đợt 2](product_value_v2.md).
5. Chọn **Thêm vào bản tổng hợp** trên thẻ cập nhật hoặc mốc tin. Trong **Hỏi đáp & báo cáo → Bản tổng hợp**, đổi thứ tự, bỏ mục, thêm ghi chú riêng và tải Markdown UTF-8. Tab **Báo cáo** cùng nhóm có Excel ba sheet, email xem trước, mục Điều đáng chú ý và phần Chủ đề và thay đổi trong kỳ.

Thanh bên mở thẳng từng trang trong các nhóm **Theo dõi thị trường**, **Hỏi đáp & báo cáo**, **Vận hành hệ thống** và **Tài liệu**. Hồ sơ của tôi và Rà soát diễn ngôn xuất hiện khi bật trong cấu hình. Link `?page=` mở trực tiếp chức năng tương ứng. **Giới thiệu** là trang mở đầu.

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

Theo dõi dùng chung trong workspace ở `data/topic_workspace.db`. Bản nháp và hội thoại nằm trong phiên Streamlit. Tải Markdown trước khi tải lại trang. Trong Docker, volume `dashboard_data` giữ trạng thái theo dõi qua lần dựng lại container.

## Hồ sơ của tôi (A1)

Bật `dashboard.personal_assistant` trong `config/pipeline.yaml` cùng với `dashboard.topic_workspace`, áp dụng migration `0010` và khởi động lại dashboard. Tab **Hồ sơ của tôi** ở cuối nhóm **Theo dõi thị trường**. Nhập cùng tên đã dùng trong **Hỏi đáp**. Tên do người dùng tự khai và hệ thống không xác thực danh tính. Mọi người dùng cùng tên sẽ dùng chung dữ liệu của tên đó.

1. Chọn vai trò, scope, quốc gia, loại số liệu hoặc mức chi tiết rồi bấm **Lưu hồ sơ**. Có thể bỏ trống từng mục.
2. **Cập nhật của tôi** đặt tin khớp hồ sơ lên nhóm **Phù hợp với bạn** theo điểm sẵn có. Tin còn lại nằm bên dưới. Đổi bộ lọc trong phiên để thu hẹp toàn bộ danh sách. **Số liệu thị trường** áp dụng bộ lọc từ hồ sơ ngay khi mở.
3. Sau 5 sự kiện trong 30 ngày cùng scope, quốc gia hoặc loại số liệu ngoài hồ sơ, tab **Hồ sơ của tôi** hiện một nút gợi ý tương ứng. Chọn nút để thêm vào hồ sơ. Các sự kiện gồm mở hồ sơ chủ đề, mở thẻ bằng chứng, thêm tin vào bản tổng hợp và theo dõi chủ đề.
4. Mở **Xóa dữ liệu cá nhân**, xác nhận rồi bấm **Xóa dữ liệu** để xóa các bản ghi trợ lý của tên đang dùng. Hỏi đáp tiếp tục quản lý memory trong phần tùy chọn của trang.

Chatbot dùng scope, quốc gia và loại số liệu quan tâm trong khối memory của bước định tuyến (`chat-v7`). Lịch dọn hằng ngày của scheduler áp dụng thời hạn cho các sự kiện và câu hỏi. Quyết định lưu trữ nằm trong [sổ quyết định](open_decisions.md#quyết-định-đã-chốt).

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

## Dữ liệu và vận hành

- ID chủ đề gồm scope và mã trong domain pack. Hồ sơ đọc phiên bản đã publish theo scope, story và run. Dữ liệu cũ thiếu giờ xuất bản thực tế vẫn dùng được trong báo cáo kỳ. Truy vấn “đã biết tại T” yêu cầu thời điểm xuất bản thực tế đã ghi nhận.
- Mốc là tin đã xuất bản và đã khử trùng theo story. Số link không được dùng để tính số xác nhận độc lập. Kho dữ liệu hiện chưa có quan hệ đính chính hoặc nhóm sự kiện được rà soát để hiển thị.
- Phiên bản mới ghi ID bài nguồn vào JSON của enrichment hiện có. Phiên bản cũ thiếu ID dùng tầng tóm tắt. Chỉ mục tự chạy sau publish và dịch. Lượt xử lý sau thử lại tác vụ pending theo `chatbot.index_attempts`. Số tin đủ điều kiện và đã index của mỗi scope được ghi trong `chat_index.coverage` của lượt xử lý. Sau khi xử lý nguyên nhân lỗi, dùng `make index` hoặc `.venv\Scripts\python.exe -m bc02.cli index` để dựng lại thủ công với embedding đã duyệt.
- Excel và email xem trước cùng dùng các run đã chọn. Markdown là bản nháp local. Mẫu gửi chính thức tiếp tục theo quyết định D2.
- Schema PostgreSQL ở revision `0010`. Tắt `dashboard.topic_workspace` trong `config/pipeline.yaml` rồi khởi động lại để ẩn nhóm Theo dõi thị trường và phần phạm vi trong Hỏi đáp, và dừng tự động lập chỉ mục sau publish. File theo dõi vẫn lưu trên máy để dùng lại khi bật.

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
