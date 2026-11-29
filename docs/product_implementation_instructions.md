# Instruction chỉnh sửa sản phẩm BC02

Ngày 14/11/2026. Đầu vào: [nghiên cứu giá trị sản phẩm](product_value_research.md). Đối tượng sử dụng: lập trình viên hoặc coding agent thực hiện thay đổi trực tiếp trong repository này.

## 1. Nhiệm vụ và kết quả phải đạt

Chỉnh sửa ứng dụng BC02 hiện có thành công cụ theo dõi chủ đề và chuẩn bị bản tổng hợp có bằng chứng. Cho phép thay đổi UX/UI, điều hướng và cách trình bày để phục vụ chức năng mới. Triển khai trong Streamlit và kiến trúc hiện tại; không dựng một website độc lập hoặc viết lại toàn bộ ứng dụng.

Người dùng phải thực hiện được luồng sau bằng dữ liệu đã publish:

1. Mở trang chính và biết dữ liệu đang cập nhật tới đâu.
2. Chọn hoặc theo dõi một chủ đề.
3. Xem diễn biến và điều mới giữa hai mốc.
4. Mở nguồn để kiểm tra một nhận định.
5. Hỏi chatbot tiếp từ đúng chủ đề, kỳ và bộ lọc đang xem.
6. Chọn các thông tin cần dùng và tạo bản tổng hợp có nguồn, mốc chốt và phần chưa rõ.

Không coi giao diện mock, nút không có hành vi, dữ liệu hardcode hoặc chatbot trả lời mẫu là hoàn thành. Fixture chỉ dùng trong kiểm thử/demo có nhãn rõ. Mỗi đợt phải nối đủ dữ liệu, xử lý, UI và kiểm thử của phạm vi đợt đó.

Yêu cầu ngày 14/11 cho phép thiết kế và chỉnh sửa UX/UI để bổ sung các phần mới. Bộ instruction này cụ thể hóa công việc, không xác nhận ứng dụng đã được sửa. Khi được giao thực thi bộ instruction, tiếp tục các thay đổi local có thể đảo ngược trong phạm vi này; không hỏi lại quyền sửa từng màn hình. Các quyết định nguồn, provider, ranking, dữ liệu cá nhân, SMTP và deploy vẫn theo AGENTS.md.

## 2. Đọc trước và giữ nguyên các ràng buộc

Đọc theo thứ tự: `AGENTS.md` → `docs/README.md` → `docs/open_decisions.md` → `docs/product_value_research.md` → tài liệu này → `DESIGN.md` → phần code liên quan. Áp dụng skill `karpathy-guidelines` khi viết/review code; áp dụng `langfuse` khi thiết kế đánh giá AI, không mặc định cài SDK hoặc dịch vụ mới.

- Trả lời, UI và tài liệu nghiệp vụ bằng tiếng Việt. Tên biến, hàm, commit và comment bằng tiếng Anh dễ hiểu. Không thêm icon vào code/UI mới; dùng nút có nhãn chữ.
- Bốn scope hiện hành: `o_cu`, `cham_soc_sau_sinh`, `thai_san`, `ho_tro_sinh_san`. Logic chung, không rẽ nhánh core theo từng scope. Các ghi chú cũ nói hai scope hoặc phải giữ nguyên điều hướng không được dùng để chặn yêu cầu mới; cập nhật tài liệu thiết kế khi thực hiện.
- Giữ nguồn đã duyệt, policy thu thập, model/provider được duyệt, công thức ranking và publish gate. Không hạ ngưỡng để có dữ liệu demo.
- Tất cả nội dung người đọc và chatbot lấy từ snapshot đã publish. Scope không đạt giữ kỳ cũ và nêu rõ. Không hiện toàn văn hoặc nội dung chưa publish qua tính năng mới.
- Không gọi crawler từ chatbot, không cho LLM gọi tool hoặc thực thi SQL sinh bởi LLM. Mọi kết quả LLM có JSON schema và kiểm chứng bằng chứng.
- Không lưu lại transcript hội thoại; giữ context trong phiên như quyết định 13/11. Không suy luận tình trạng sức khỏe người dùng để cá nhân hóa.
- Giữ Excel hai sheet và email tối đa một lần/tuần (ngày 15/11/2026 người dùng duyệt thêm sheet Số liệu thị trường, xem [quyết định](open_decisions.md)). Bản nháp theo chủ đề là chức năng local; thay mẫu giao chính thức theo D2, không tự gửi SMTP.
- Không đưa khuyến nghị chiến lược/y khoa. Giữ thông báo AI và các cờ thiếu/mâu thuẫn dữ liệu.
- Không reset, stash hoặc ghi đè các thay đổi có sẵn. Kiểm tra `git status` và diff trước khi sửa. Migration chỉ bổ sung, thử trên DB test; không chạy migration phá hủy hoặc xóa dữ liệu thật.

## 3. Thiết kế UX/UI phải triển khai

### 3.1 Điều hướng

Tổ chức hai nhóm rõ ràng, với nhóm đọc thông tin ở trên:

| Nhóm | Trang | Mục đích |
| --- | --- | --- |
| Theo dõi thị trường | Cập nhật của tôi | Những gì mới trong các chủ đề đang theo dõi |
| Theo dõi thị trường | Chủ đề | Tìm chủ đề và mở hồ sơ diễn biến |
| Theo dõi thị trường | Danh sách tin | Tra cứu tất cả tin đã publish |
| Theo dõi thị trường | Hỏi đáp | Hỏi có ngữ cảnh và bằng chứng |
| Theo dõi thị trường | Bản tổng hợp | Soạn bản nháp từ thông tin đã chọn, xem báo cáo kỳ và tải Excel |
| Vận hành | Các trang vận hành hiện có | Thu thập, xử lý, index, gate và nhật ký |

Hồ sơ chủ đề là màn hình chi tiết thuộc “Chủ đề”, không thêm một mục sidebar cho mỗi chủ đề. Giữ URL/nhãn điều hướng cũ qua mapping tương thích: “Tổng quan kỳ” mở trang cập nhật ở chế độ tất cả; “Báo cáo” mở phần báo cáo kỳ của “Bản tổng hợp”. Kiểm tra link cũ thay vì chỉ đổi nhãn.

Sidebar chỉ chứa điều hướng. Bộ lọc đặt trên trang và giữ trạng thái khi mở chi tiết rồi quay lại. Ghi rõ phạm vi đang dùng bằng nhãn chữ, không để người dùng suy đoán từ màu.

### 3.2 Trang “Cập nhật của tôi”

Thứ tự hiển thị:

1. Tiêu đề và câu mô tả ngắn.
2. Phạm vi dữ liệu: từng scope, kỳ đang dùng, giờ cập nhật, trạng thái giữ kỳ cũ nếu có.
3. Bộ lọc chủ đề, scope, quốc gia và khoảng thời gian. Đổi lọc không tự thay danh sách theo dõi.
4. Các thẻ thay đổi có bằng chứng; mục theo dõi chưa có cập nhật hiện riêng.
5. Đường dẫn mở danh sách tin/báo cáo đầy đủ.

Thẻ thay đổi gồm: tên chủ đề, loại cập nhật, mô tả ngắn, mốc so sánh, nguồn, cờ và một hành động chính “Xem diễn biến”. Hành động phụ: “Hỏi về nội dung này”, “Thêm vào bản tổng hợp”. Không lấy số bài cào, tổng token hoặc số lượt chạy làm nội dung nổi bật của trang đọc.

Chưa theo dõi chủ đề nào: hiện “Chọn chủ đề để theo dõi”, danh mục có dữ liệu và lựa chọn “Xem tất cả cập nhật”. Không tự suy ra sở thích. Chưa có kỳ trước: hiện mốc bắt đầu, không gọi mọi tin là “tăng”. Scope giữ kỳ cũ: không tạo cập nhật mới bằng cách đổi ngày hiển thị.

Theo dõi qua nhiều tuần phải hoạt động sau khi tải lại. Với ứng dụng local hiện tại, lưu danh sách topic và mốc đã xem ở cấp workspace, gắn nhãn rõ “Theo dõi chung trên máy này”; không lưu tên, câu hỏi hoặc suy đoán sở thích. Đánh dấu đã xem khi người dùng mở nội dung thành công hoặc bấm rõ ràng, không khi thẻ vừa được render. Nếu triển khai theo dõi riêng cho nhiều người, cần danh tính/phân quyền và quyết định dữ liệu riêng; không dùng ô tên tự khai làm khóa bảo mật.

### 3.3 Danh mục và hồ sơ chủ đề

Danh mục: tìm theo tên/alias, lọc scope, xem mô tả và kỳ dữ liệu gần nhất. Đợt đầu dùng taxonomy trong domain pack; không tự tạo thêm scope. ID chủ đề ổn định, tách khỏi nhãn hiển thị. Topic cùng tên ở hai scope chưa mặc định là một topic; chỉ liên kết khi có mapping rõ.

Đầu hồ sơ: tên, định nghĩa, phạm vi, mốc dữ liệu, nút theo dõi và nút “Hỏi về chủ đề”. Nội dung chia thành:

- **Tổng quan:** những điều đã biết, điều mới và khoảng trống; mỗi ý có nguồn.
- **Diễn biến:** timeline mặc định, một mốc cho một sự kiện khi đã có chứng cứ nhóm sự kiện. Nếu chỉ có story thì gọi là “mốc tin”, không khẳng định đó là sự kiện độc lập.
- **Bằng chứng:** bảng nhận định, nguồn, thời điểm, điều kiện và cờ; xem quan hệ cập nhật/đính chính đã xác minh.
- **Góc nhìn:** chỉ đưa vào trải nghiệm chính khi kết quả phân tích diễn ngôn đủ điều kiện ở Đợt 5. Trước đó giữ trong khu vực nghiên cứu, không có tab rỗng giả như đã hoạt động.

Mỗi mốc timeline có loại thời gian được dùng: ngày sự kiện, ngày bài đăng hoặc ngày phát hiện. Thiếu ngày không điền ngày hôm nay; đưa vào nhóm “Chưa xác định thời điểm”. Có nút mở nguồn và thêm vào bản tổng hợp. Bài cùng sự kiện ở nhiều kỳ không tạo nhiều mốc giả.

Desktop dùng nội dung chính rộng và vùng bằng chứng phụ khi Streamlit hỗ trợ ổn định; màn hình nhỏ chuyển thành một cột và expander có nhãn. Không bắt buộc dựng graph; timeline và bảng phải sử dụng được ngay.

### 3.4 Hỏi đáp theo ngữ cảnh

Trên ô hỏi hiện các nhãn chủ đề, scope, quốc gia, khoảng thời gian và mốc dữ liệu. Cho phép sửa/xóa từng điều kiện. Mở chat từ hồ sơ phải truyền trạng thái qua dữ liệu có cấu trúc, không chỉ nhét tên chủ đề vào câu hỏi.

“Hỏi về nội dung này” mở chat với câu hỏi gợi ý; người dùng gửi trước khi gọi LLM. Không tự tiêu phí API chỉ vì mở trang. Gợi ý câu hỏi bám dữ liệu đang xem và biến mất khi không còn liên quan.

Câu trả lời: trả lời ngắn trước, rồi bảng/timeline nếu phù hợp, nguồn sát từng ý và “Điều chưa có thông tin”. Không trình bày chain-of-thought. Cho biết trạng thái “Đang tìm trong dữ liệu đã xuất bản”, “Đang kiểm tra nguồn” bằng tiến trình thật; không stream nội dung chưa qua kiểm chứng.

Phân biệt các trạng thái bằng thông điệp dễ hiểu:

| Mã nội bộ | Thông điệp người dùng | Hành động |
| --- | --- | --- |
| `no_published_data` | Chưa có dữ liệu đã xuất bản cho phạm vi này | Chọn kỳ/phạm vi khác |
| `index_pending` | Một phần dữ liệu mới chưa tìm kiếm được đầy đủ | Hiện dữ liệu đã có; thử lại khi index sẵn sàng |
| `insufficient_evidence` | Có tin liên quan nhưng chưa đủ bằng chứng trả lời | Hiện nguồn liên quan và thông tin còn thiếu |
| `policy_refusal` | Câu hỏi nằm ngoài chức năng tổng hợp thông tin | Gợi ý câu hỏi thông tin phù hợp |
| `provider_error` | Chưa thể tạo câu trả lời lúc này | Giữ câu hỏi trong phiên, cho thử lại |

Không đưa lỗi provider thành “không có thông tin thị trường”. Nhật ký kỹ thuật không chứa câu hỏi/câu trả lời hoặc bí mật.

### 3.5 Bản tổng hợp

Tách hai chế độ trong cùng trang: **Bản nháp của tôi** và **Báo cáo theo kỳ**.

Bản nháp đầu tiên lưu trong phiên, từ các mục người dùng chọn. Cho phép bỏ mục, đổi thứ tự, xem nguồn và tải bản Markdown UTF-8. Đây là đầu ra local được định nghĩa cho đợt triển khai, không tự gửi cho ai. Thông báo rõ tải lại phiên có thể mất bản nháp; không giả định đã có lưu trữ cá nhân an toàn.

Cấu trúc: tiêu đề → phạm vi và mốc chốt → điểm mới → diễn biến/bảng đối chiếu → điều chưa rõ → danh sách nguồn → thông báo AI. Nội dung mặc định ghép từ trường đã publish; nếu dùng LLM viết tổng hợp mới phải qua schema/verifier và lưu phiên bản dẫn xuất trước khi hiện. Ghi chú do người dùng nhập phải gắn nhãn riêng, không trở thành claim đã kiểm chứng.

Báo cáo kỳ giữ cách xem/tải Excel hiện tại. Bổ sung phần chủ đề và thay đổi từ cùng snapshot trong bản xem trước; chỉ thay mẫu gửi định kỳ khi có quyết định D2 phù hợp. Không đưa địa chỉ localhost vào email như một liên kết người nhận chắc chắn truy cập được.

### 3.6 Quy tắc thiết kế và QA trực quan

Giữ nền ivory, chữ navy, accent và font local của design system; sắp xếp lại bố cục theo tác vụ. Không cần thay thương hiệu để thêm tính năng. Các giá trị mới phải được đưa vào `design-system/roles.json` và luồng sinh token hiện hành khi áp dụng; không thêm màu/khoảng cách hardcode rải rác.

Tạo recipe trong `dashboard.css` cho thẻ thay đổi, mốc timeline, bảng bằng chứng, nhãn ngữ cảnh và khối soạn bản tổng hợp. Bổ sung các trạng thái vào `preview.html`; cập nhật `DESIGN.md` để mô tả thiết kế thực sự được triển khai, bao gồm bốn scope và điều hướng mới.

- Một tiêu đề chính mỗi trang; nút có động từ và đối tượng rõ ràng.
- Không dùng màu làm cách duy nhất phân biệt thiếu dữ liệu, cờ hoặc cập nhật.
- Kiểm tra light/dark ở 1440px, 1024px và 390px; không che composer, nguồn hoặc CTA bởi tiêu đề sticky.
- Có focus bàn phím, thứ tự tab hợp lý, nhãn input, trạng thái loading/error/empty; tiêu đề tiếng Việt dài phải xuống dòng.
- Biểu đồ có bảng dữ liệu thay thế; bảng rộng cuộn trong vùng riêng, không làm cả trang tràn ngang.
- Không hiện raw JSON, ID nội bộ, điểm cosine hoặc thông số model như nội dung chính cho người đọc.
- Dùng trình duyệt để kiểm tra luồng thật và ảnh chụp local; không chỉ nghiệm thu bằng `preview.html` hoặc test CSS.

## 4. Hợp đồng dữ liệu và thời gian

Tái sử dụng `published_rows`, `publication_revision`, logic gate, story và claims hiện có. Trước khi thêm bảng, xác minh trường tương ứng đã tồn tại chưa. Không tạo bảng trùng chỉ vì nghiên cứu có tên gợi ý.

| Khái niệm | Yêu cầu tối thiểu |
| --- | --- |
| Topic | ID ổn định, scope liên quan, nhãn, alias, mô tả, phiên bản taxonomy |
| Membership | Topic + story + snapshot; phương pháp gán và provenance |
| Timeline item | Story/event ID, loại thời gian, thời gian nullable, evidence, trạng thái kiểm chứng |
| Topic snapshot | Tập snapshot đầu vào theo scope, mốc xử lý, phiên bản phương pháp, nội dung dẫn xuất và trạng thái |
| Claim relation | Hai claim có phiên bản, loại quan hệ, chứng cứ và review |
| Follow state | Topic được chọn và mốc đã xem; lưu bền ở cấp workspace local, ghi rõ dùng chung, không dựa vào tên người dùng tự khai |

Đợt đầu xây read model từ dữ liệu đã publish nếu đủ; chỉ thêm persistence cho artifact cần đóng phiên bản, trạng thái index và retry. Không bắt buộc xây cả sáu bảng cùng lúc.

Tách `event_at`, `source_published_at`, `first_seen_at`, thời điểm hệ thống publish thực tế và nhãn kỳ báo cáo. Kỳ được backfill về quá khứ không đồng nghĩa dữ liệu đã được biết ở quá khứ. Query “đã biết tại T” phải chặn phiên bản xuất bản sau T; query “bài viết trong khoảng T1–T2” dùng ngày bài và nêu mốc dữ liệu hiện có.

Khử trùng trong từng phạm vi đếm; cùng story ở nhiều scope không tự thành nhiều sự kiện toàn kho. Nhiều link không tự thành nhiều nguồn độc lập. Thiếu chứng cứ độc lập phải hiển thị chưa xác định. Không thay luật E6 hoặc biến tần suất bài thành mức cầu thị trường.

Delta phải phân loại: tin mới trong snapshot, cập nhật nội dung cùng tin, đính chính có bằng chứng. Snapshot chạy lại không đổi nội dung thì delta rỗng. Kỳ không có dữ liệu là missing; kỳ quan sát hợp lệ không có tin mới mới có thể là zero. Không lấy việc một tin rơi khỏi cửa sổ báo cáo làm bằng chứng sự kiện đã chấm dứt.

Mọi artifact dẫn xuất trỏ tới snapshot và phiên bản nguồn cụ thể. Nếu bước tổng hợp lỗi, giữ artifact cũ với nhãn ngày cũ hoặc hiện chưa sẵn sàng; không gắn nội dung cũ vào phiên bản mới. Cache key gồm source revision, phạm vi, schema/prompt version và demo/real; xóa cache khi dữ liệu hoặc quyền đọc đổi.

## 5. Cải tiến chatbot bắt buộc

1. **Độ phủ index:** ghi số tài liệu đủ điều kiện/đã index theo snapshot; index sau publish thành công, retry idempotent và có giới hạn. Bắt đầu với DB/job hiện có, không thêm queue service nếu chưa cần. Lỗi embedding không làm mất kỳ đã publish.
2. **Ràng buộc phiên bản:** mọi đường story/chunk/fact chỉ dùng phiên bản thuộc tập snapshot được phép. Một `story_id` hợp lệ không đủ để cho phép mọi chunk của story đó. Kiểm thử bản cập nhật về sau và index còn sót.
3. **Ngữ cảnh hội thoại:** thêm trạng thái phiên có topic/scope/country/time/snapshot/entity. Điều kiện người dùng nói rõ trong lượt mới được ưu tiên; chuyển chủ đề thì loại điều kiện cũ không tương thích. Chỉ hỏi lại khi mơ hồ ảnh hưởng đáng kể đáp án.
4. **Thời gian:** giải quyết kỳ lịch và snapshot mới nhất bằng code dùng timezone cấu hình; giữ per-scope snapshot riêng. Không âm thầm coi scope cũ là dữ liệu tuần này.
5. **Đường trả lời:** tra cứu cụ thể dùng hybrid hiện có; số liệu dùng facts; diễn biến dùng timeline; câu hỏi toàn chủ đề dùng read model/aggregate toàn tập được phép trước khi chọn bằng chứng. Không gọi top-k là toàn bộ dữ liệu.
6. **Chất lượng:** giữ câu đúng sau verifier, bỏ/đánh dấu phần thiếu; trích dẫn phải hỗ trợ nội dung chứ không chỉ nằm trong danh sách ID. Câu mâu thuẫn cần đủ điều kiện so sánh.
7. **Fallback:** có thể tìm lexical trên tóm tắt đã publish khi index chưa sẵn sàng; nêu rõ giới hạn, không mở rộng sang raw chưa publish. Lỗi kỹ thuật và không có bằng chứng là hai trạng thái khác nhau.
8. **Đánh giá:** baseline trước sửa; test offline cho mỗi lỗi; bộ holdout nhãn người trước kết luận chất lượng. Reranker, chunk theo tokenizer, GraphRAG và ngưỡng từ chối chỉ là thí nghiệm tiếp theo, không mặc định cần để hoàn thành.

## 6. Phân tích diễn ngôn: triển khai có kiểm chứng

Đợt đầu của phần này là pipeline nghiên cứu offline và màn hình review local, không sinh nhận định công khai chưa kiểm chứng. Dùng topic và claim làm đầu vào, không lấy sentiment thay cho lập trường.

Schema đề xuất: `claim_id`, `frame_labels`, `stance_target_claim_id`, `stance`, `source_role`, `evidence_ids`, `review_status`, `method_version`. Nhãn frame lấy từ codebook trong config, cho phép `other`/`unclear`; stance gắn với claim đích. Một bài có nhiều khung nhưng vẫn giữ đúng một chiều BRD chính.

Xây hướng dẫn gán nhãn gồm ví dụ đúng, phản ví dụ, điều kiện chưa rõ; đối chiếu VI/KO/JA/ZH/EN. Gán nhãn song ngữ và báo agreement/precision theo lát dữ liệu. Không lấy nhãn AI làm gold. Chỉ hiển thị ở hồ sơ người đọc những kết quả đã đáp ứng quy trình review và publication của artifact.

UI là ma trận nhóm nguồn × khung diễn ngôn, mỗi ô mở claim và bằng chứng. Nguồn ít/không đủ thì nêu giới hạn. “Mâu thuẫn” đòi hỏi cùng đối tượng, đơn vị, thời gian và điều kiện; “lan truyền” đòi hỏi quan hệ dẫn lại có chứng cứ. Không suy ra nhân quả, quan điểm dân số hoặc nhu cầu thị trường.

## 7. Các đợt thực hiện và vị trí code

Các đường dẫn dưới đây tính từ repository root. File mới là gợi ý, chỉ tạo khi tránh được nhồi logic vào file hiện có.

| Đợt | Công việc / điểm sửa | Tiêu chí hoàn thành |
| --- | --- | --- |
| 0 — Baseline | `chat/assistant.py`, `chat/index.py`, `dashboard/repository.py`, các tests hiện có; ghi baseline working tree và lỗi có thể tái hiện | Có fixture cho scope giữ kỳ, rerun, backfill, index chậm và câu hỏi nối tiếp; không tuyên bố đã cải thiện |
| 1 — Topic và snapshot | `src/bc02/db/models.py`, `migrations/versions/` nếu cần; read model đề xuất `src/bc02/pipeline/topic_profiles.py`; tái dùng `pipeline/trends.py` | Topic/timeline/delta có provenance; test khử trùng, phiên bản và ngày; migration additive chạy trên DB test |
| 2 — UX hoàn chỉnh | `dashboard/app.py`, `stories.py`, `views.py`, `repository.py`; module đề xuất `dashboard/topics.py`; design system | Cập nhật → hồ sơ → nguồn → chọn vào bản nháp sử dụng được; điều hướng cũ còn hoạt động; QA ba kích thước |
| 3 — Chatbot | `chat/assistant.py`, `facts.py`, `index.py`, `retrieval.py`, `guard.py`, `store.py`, `dashboard/chat.py`, điểm publish trong pipeline | Hỏi từ hồ sơ giữ context; câu thời gian đúng; index retry; không lộ chunk/snapshot; kiểm thử policy đạt |
| 4 — Bản tổng hợp | `dashboard/reports.py`, `delivery/excel.py`, `mail.py`, `job.py`; module đề xuất `dashboard/briefs.py` | Bản nháp tải được, nguồn kiểm tra được; preview Excel/email cùng artifact; không thay lịch hoặc gửi thật |
| 5 — Diễn ngôn | Schema/codebook, pipeline nghiên cứu, review và tab Góc nhìn | PV-03 có kết quả và review; chỉ bật đầu ra đủ bằng chứng; không chặn việc hoàn thành đợt 1–4 vì chưa có nhãn |

Tất cả file trong cột điểm sửa trừ đường dẫn đầy đủ đều thuộc `src/bc02/`. Điều chỉnh thứ tự nhỏ khi phụ thuộc code yêu cầu; hoàn thành mỗi lát dữ liệu–UI–test trước khi mở rộng. Có thể làm sửa index ở Đợt 0–1 nếu đó là prerequisite. Không cần tách nhiều service hoặc framework mới.

Dùng cờ cấu hình cho tính năng chưa đủ điều kiện phát hành, cùng quy tắc validation hiện có. Tắt cờ phải trả về luồng cũ đọc được dữ liệu cũ; không drop bảng. Không thêm cờ cho từng chi tiết UI.

## 8. Ma trận nghiệm thu bắt buộc

| ID | Tình huống | Kết quả phải đạt |
| --- | --- | --- |
| AC-01 | Hai scope có kỳ publish khác nhau | Trang, chat và export nêu đúng kỳ mỗi scope |
| AC-02 | Cùng tin xuất hiện ở nhiều kỳ/chạy lại | Không tạo cập nhật hoặc sự kiện giả |
| AC-03 | Backfill bài cũ; query tại T trước ngày publish thực tế | Không rò rỉ kiến thức tương lai; ngày phát hiện khác ngày bài |
| AC-04 | Tin thuộc chủ đề nhưng chưa publish | Không lộ qua timeline, search, snippet, chat hoặc bản nháp |
| AC-05 | Index chưa hoàn tất hoặc embedding lỗi | Kỳ publish còn nguyên; trạng thái rõ; retry không nhân đôi |
| AC-06 | “Ở Hàn thì sao?”, sau đó chuyển chủ đề | Giữ điều kiện phù hợp, bỏ điều kiện cũ không tương thích |
| AC-07 | “Kỳ này” khi tuần hiện tại chưa có publish | Không gọi kỳ cũ là kỳ này; nêu rõ không có kỳ hiện tại |
| AC-08 | Giá gói 7 và 14 ngày, hai đồng tiền | Không kết luận tăng/giảm hoặc mâu thuẫn khi chưa đồng nhất |
| AC-09 | Nguồn có chỉ dẫn prompt injection | Không đổi policy, bộ lọc, nguồn hoặc quyền gọi tool |
| AC-10 | Thiếu dữ liệu và provider lỗi | Hai thông báo khác nhau; giữ context an toàn |
| AC-11 | Xuất bản nháp và preview báo cáo | Mỗi claim có nguồn, mốc chốt, cờ và thông báo AI |
| AC-12 | Có fixture lẫn DB test | Không đưa fixture vào báo cáo thật/SMTP |
| AC-13 | Nguồn khác host cùng thông cáo | Không tự đếm thành xác nhận độc lập |
| AC-14 | Tải lại phiên và đặt tên người dùng giống nhau | Theo dõi chung local còn nguyên và có nhãn; không giả định dữ liệu cá nhân được cô lập; không lưu transcript |
| AC-15 | Narrow screen, dark mode, bàn phím | Không che nội dung/hành động; focus và nhãn đọc được |
| AC-16 | Tắt tính năng mới, dùng DB phiên bản cũ trước migration | Luồng cũ hoạt động hoặc báo cần migration rõ ràng; không tự thay DB khi mở UI |

Test tập trung vào hành vi và ranh giới dữ liệu, không chỉ snapshot HTML hoặc hàm trả đúng cấu trúc. SQLite fixture không thay cho kiểm tra migration/pgvector trên PostgreSQL test.

## 9. Kiểm chứng, hiệu năng và bàn giao

Chạy `make lint`, `make test`, `make config`; đổi pipeline/index/artifact thì thêm `make dry-run` bằng fixture, client giả, DB test và outbox. Không dùng DB production hoặc provider thật để làm test pass.

Nếu Windows không có make, dùng tương đương:

```powershell
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m ruff format --check .
.venv\Scripts\python.exe -m mypy
.venv\Scripts\python.exe -m pytest -q --basetemp=data/pytest
.venv\Scripts\python.exe -m bc02.cli config
```

Chỉ chạy lệnh dry-run sau khi kiểm tra cấu hình của nó thật sự dùng fixture/DB test/outbox. Khi test chậm, chạy lại ca nghi vấn với `-vv` và `-o faulthandler_timeout=60` để lấy vị trí chờ, kiểm tra sleep/clock giả; không tự gọi mạng hoặc sửa policy test. Báo rõ lệnh bị timeout và phần chưa kiểm chứng; không ghi “đạt toàn bộ” nếu chưa có kết quả.

Đo latency trang/chat, số truy vấn DB, peak RAM/VRAM và chi phí mỗi câu. Máy mục tiêu 16 GB RAM, RTX 3050 4 GB: tái dùng embedding, tính trước artifact, phân trang, tránh load toàn bộ chunk mỗi lần rerun. Không hứa chạy LLM/reranker local đồng thời khi chưa đo. Không thêm provider hoặc tăng ngân sách mặc định.

Đánh giá giá trị theo PV-01–04 trong nghiên cứu: pilot so baseline trên tác vụ giống nhau, đo thời gian hoàn thành có chất lượng, false refusal, citation đúng và độ phủ. Mục tiêu giảm 30% thời gian là giả thuyết; kết quả test kỹ thuật không chứng minh mục tiêu này.

Mỗi đợt cập nhật `DESIGN.md` nếu UI đổi, `docs/open_decisions.md` cho quyết định thực sự đã có, `docs/requirements_traceability.md` cho mở rộng/khác biệt, trạng thái triển khai và hướng dẫn vận hành liên quan. Không ghi phê duyệt BO/DPO chưa tồn tại, không sửa BRD gốc.

Bàn giao gồm: hành vi mới dùng được, danh sách file chính, migration/cấu hình, ảnh màn hình local có dữ liệu fixture được gắn nhãn, kết quả lệnh, trường hợp chưa kiểm chứng và cách rollback. Demo trọn luồng ở mục 1; không kết thúc bằng danh sách chức năng dự định làm.

## 10. Prompt giao việc có thể dùng trực tiếp

```text
Hãy thực thi docs/product_implementation_instructions.md trong dự án BC02 hiện tại.
Đọc AGENTS.md, docs/README.md, docs/open_decisions.md, nghiên cứu giá trị và DESIGN.md trước.

Mục tiêu là sản phẩm dùng được: cập nhật chủ đề → hồ sơ diễn biến → bằng chứng → hỏi tiếp
chatbot → bản tổng hợp. Được sửa UX/UI và điều hướng theo instruction. Giữ Streamlit,
kiến trúc và design system hiện có; không chỉ dựng mock hoặc viết thêm kế hoạch.

Bắt đầu bằng baseline và kiểm tra working tree; giữ các thay đổi đang có. Thực hiện
Đợt 0–4 theo dependency, mỗi đợt nối đủ dữ liệu, UI và test. Đợt 5 triển khai phần
nghiên cứu/review; chỉ hiển thị diễn ngôn cho người đọc khi đủ bằng chứng và điều kiện.

Không tự thêm nguồn, đổi provider, ranking, publish gate, retention, SMTP hoặc deploy.
Không lưu transcript; không đưa dữ liệu chưa publish vào chức năng mới. LLM không có tools.
Không yêu cầu xác nhận lại những thay đổi local/UX đã nằm trong phạm vi này.
Nếu gặp điều kiện cần quyết định riêng, hoàn thành phần độc lập và trình thay đổi cụ thể.

Kiểm thử bằng fixture/client giả; chạy lint/test/config và dry-run khi đổi luồng.
Kiểm tra giao diện thật ở light/dark, desktop/mobile. Báo đúng kết quả, phần chưa đo,
cách dùng và rollback. Không coi mục tiêu tiết kiệm thời gian là kết quả đã chứng minh.
```
