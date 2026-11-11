# Rà soát 5 nguồn mạng xã hội và cộng đồng

Ngày kiểm tra: 06/11/2026, múi giờ Asia/Bangkok.

## Cập nhật sau khi người dùng yêu cầu tiếp tục

Sau khi nhận kết quả rà soát ban đầu, người dùng yêu cầu “cứ cào đi” và bổ sung nguồn Việt Nam.
Đã triển khai thử công khai cho Mamari QA, Hello Bacsi (sức khỏe phụ nữ, nuôi dạy con) và
MarryBaby chăm sóc mẹ sau sinh, giữ nguyên policy. Đây là phê duyệt thử từ người dùng,
không phải bằng chứng nền tảng cấp quyền tái sử dụng; `terms_status: pending` được giữ rõ.
Kết luận rà soát bên dưới phản ánh điều kiện nền tảng trước yêu cầu tiếp tục, không bị đổi thành
xác nhận giấy phép sau khi người dùng cho phép chạy.

### Nguồn Việt Nam đã kiểm tra

| Nguồn | Kết quả truy cập qua policy | Xử lý |
| --- | --- | --- |
| Webtretho `.com` và `.vn` | Không đọc được robots từ máy này | Không thêm/bật; không né chặn |
| Làm Cha Mẹ `www.lamchame.com/forum/` | Robots đọc được; trang 200 chỉ có 114 ký tự, không có danh sách bài | Không coi là dữ liệu cộng đồng đã cào |
| `forum.lamchame.com` | Không đọc được robots | Bỏ qua |
| Hello Bacsi mục sức khỏe phụ nữ và nuôi dạy con | Trang công khai đọc được, có JSON bài trong HTML | Bổ sung hai nguồn; chỉ chọn trường tiêu đề, body, ngày, slug và link |
| MarryBaby mục chăm sóc mẹ sau sinh | Trang công khai đọc được, có JSON bài trong HTML | Bổ sung nguồn; giữ nguyên ngày, có thể không có bài đủ mới |

Adapter `community` có hai mode do config chọn, không nhánh theo scope hoặc tên nền tảng.
HTML dùng selector riêng cho câu hỏi và ngày của câu hỏi; JSON chỉ đọc trường bài chính,
bỏ qua author/user/profile/comment/photos. Không lưu trang hoặc payload gốc. Khi thay bố cục,
thiếu trường hoặc selector khớp nhiều vùng, không fallback sang toàn trang. URL bài chính trong
JSON vẫn phải qua robots, dù không cần request lại bài đã có văn bản trong trang danh sách.
Luồng `social_community` hiển thị riêng trong hub, giữ nguyên hai scope và gate.

### Lượt chạy thật sau khi bổ sung

Run `cda69a03-8698-4ca8-9395-2ae928c23e07`, DB demo local
`sqlite:///data/crawl_smoke_test_20261105.db`; chỉ bật bốn nguồn cộng đồng trong lần chạy này.
Không gọi LLM/embedding hoặc gửi email. Log số liệu cục bộ:
`data/social_review/crawl_20261106.json` và `data/social_review/crawl_20261106.log`.

| Nguồn | Link mới | Quá cũ | Lạc scope | Quá ngắn | Bài mới lưu | Lỗi |
| --- | --- | --- | --- | --- | --- | --- |
| Mamari QA | 18 | 0 | 0 | 11 | 7 | 0 |
| Hello Bacsi sức khỏe phụ nữ | 50 | 47 | 3 | 0 | 0 | 0 |
| Hello Bacsi nuôi dạy con | 50 | 44 | 6 | 0 | 0 | 0 |
| MarryBaby chăm sóc mẹ sau sinh | 30 | 30 | 0 | 0 | 0 | 0 |
| Tổng | 148 | 121 | 9 | 11 | 7 | 0 |

Bảy bài Mamari đều ở nhóm `review` sau lọc sơ bộ, chưa phải ứng viên thị trường được kiểm chứng.
Các nguồn Việt Nam đã được cấu hình và đọc thành công, nhưng **chưa có bài Việt Nam mới được lưu**
trong lượt này. Không nới cửa sổ 42 ngày, ngưỡng 200 ký tự hay scope để tăng số lượng.
Mục “Vấn đề sau sinh” của Hello Bacsi cũng được kiểm tra riêng: trang đầu có bài mới nhất
tháng 12/2025, nên chưa bổ sung thành nguồn thứ năm chỉ để tăng số nguồn.

Sau đó chạy lọc offline trên toàn kho demo bằng cấu hình mới: 1.228 bài tổng cộng,
26 `candidate`, 55 `review`, 1.147 `excluded`. Đây là ảnh chụp kho tại thời điểm kiểm tra;
không quy toàn bộ mức tăng so với số 1.200 trước đó cho lượt cộng đồng chỉ lưu 7 bài này.
Hub cho chọn cả nguồn được cấu hình nhưng có 0 bài, kèm số lượng, để không hiểu nhầm rằng
nguồn Việt Nam chưa được thêm. Khi cần xem bảy bài mới, lọc luồng cộng đồng và bỏ bộ lọc
`candidate` (hoặc chọn `review`).

### Kiểm chứng triển khai

- `make lint`: Ruff, format và mypy đều qua (47 module nguồn).
- `make config`: qua, vẫn đúng hai domain pack.
- `make test`: 245 test qua, gồm test cộng đồng, policy chặn, không lưu danh tính,
  selector thiếu/khớp nhiều vùng, bài cũ/ngắn và lượt chạy lại.
- Sau chỉnh bộ lọc hiển thị cả nguồn 0 bài, chạy lại 16 test hub/cộng đồng: đều qua.
- `make dry-run`: qua trên `data/community_dryrun_test_20261106.db`, hai scope publish
  bằng fixture; email chỉ vào outbox. Không dùng fixture cho dashboard thật.
- AppTest trên DB demo thật: lọc `social_community` trả đúng 7 bài, danh sách nguồn có
  Hello Bacsi 0 bài. Health `http://127.0.0.1:8501/_stcore/health` trả 200 sau restart.
- Chưa xác minh trực quan lại trong trình duyệt: công cụ browser lỗi khởi tạo dù đã thử reset.
  Chưa chạy AI/publish thật với bài cộng đồng, chưa kiểm chứng vận hành nhiều ngày.

## Kết luận rà soát ban đầu để chọn nguồn

Plan đã có trong [design.md](design.md), bảng nguồn, và [MVP_spec.md](../MVP_spec.md),
Mục 3.3. Người dùng yêu cầu rà soát cả Naver Cafe, Reddit, Xiaohongshu, Mamari QA và Douyin
trước khi chốt nguồn có thể chạy. Đây là kết quả rà soát, không phải phê duyệt bật nguồn.

**Chưa có nguồn nào trong 5 nguồn đủ điều kiện bật ngay vào pipeline BC02 hiện tại.**
Có endpoint API hoặc robots cho phép một đường dẫn chưa chứng minh được quyền lưu kho,
xử lý AI và xuất tóm tắt qua dashboard/Excel/email.

| Nguồn | Đường lấy dữ liệu được xem xét | Kết luận hiện tại | Điều còn thiếu để triển khai |
| --- | --- | --- | --- |
| Mamari QA | Web công khai hoặc dữ liệu do Connehito cấp | Ưu tiên làm rõ quyền; chưa bật | Quyền sử dụng nội dung cho BC02; URL cụ thể được duyệt; extractor riêng không lấy tên/avatar/ID người trả lời |
| Reddit | Data API chính thức, OAuth | Có đường API; chưa bật | Phê duyệt và hợp đồng cho mục đích doanh nghiệp, quyền xử lý AI, thông tin ứng dụng; quyết định về API/robots và cơ chế cập nhật nội dung bị xóa |
| Naver Cafe | Cafe article Search API | Không phù hợp luồng lưu kho + AI theo điều khoản tiêu chuẩn đã đọc | Thỏa thuận cho đúng cách sử dụng BC02 và đường API được dự án chấp thuận; có key chưa đủ |
| Xiaohongshu | API/nguồn dữ liệu được cấp phép | Chưa xác minh được đường phù hợp | Endpoint tìm nội dung công khai và quyền lưu/xử lý rõ ràng; chưa có nhà cung cấp được duyệt |
| Douyin | API tìm kiếm nội dung | Chưa phù hợp cho lưu kho hiện tại | Xác nhận quyền ứng dụng, quyền lưu/tái sử dụng và nguồn văn bản phù hợp; không tải ảnh/video |

Thứ tự trên là đề xuất xử lý phụ thuộc, không phải kết quả đo độ phủ hay chất lượng bài.
Không thêm nguồn vào `config/sources.yaml`, không gọi API có phí và không nhập bài mạng xã hội vào DB
trong lần rà soát này. Không thay scope, ranking, publish gate hoặc quy tắc robots.

## Bằng chứng truy cập bằng policy của dự án

Đã dùng `PolicyClient.check_robots` với `live_http_client`, User-Agent `BC02/0.1`, giữ nguyên
kiểm tra host public, redirect, rate limit và 403/429. Chỉ gọi robots.txt; không gọi URL bài đăng
hoặc API nội dung. Kết quả bên dưới là theo từng URL tại thời điểm kiểm tra, không phải cam kết
khả dụng cho toàn nền tảng hoặc mọi đường dẫn.

| URL mục tiêu được kiểm tra quyền robots | HTTP robots | Kết quả của policy |
| --- | --- | --- |
| `https://cafe.naver.com/` | 200, text/plain | `Robots disallows URL` |
| `https://naverapihub.apigw.ntruss.com/search/v1/cafearticle` | 404, application/json | `Robots unreadable: source skipped` |
| `https://www.reddit.com/r/NewParents/` | Không nhận được response | Không đọc được robots từ máy này; chưa xác định lỗi kết nối cụ thể |
| `https://oauth.reddit.com/r/NewParents/new` | 200, text/plain | `Robots disallows URL` |
| `https://www.xiaohongshu.com/explore` | 200, text/plain | `Robots disallows URL` |
| `https://qa.mamari.jp/` | 200, text/plain | Cho phép URL gốc đã kiểm tra |
| `https://www.douyin.com/` | 200, text/plain | Cho phép URL gốc đã kiểm tra |

`r/NewParents` chỉ là đường dẫn dò robots, không phải subreddit được duyệt làm nguồn.
Chưa dò đường dẫn bài cụ thể của Mamari/Douyin. Không suy ra robots cho phép toàn bộ website.
Log metadata cục bộ: `data/social_review/robots_20261106.json`; không commit dữ liệu này.
Script dò cục bộ: `data/social_review/probe_robots.py`. Đây là phép dò mạng tường minh,
không phải test tự động; test của dự án vẫn cấm mạng thật.

## Chi tiết từng nền tảng

### Naver Cafe

[API Cafe chính thức](https://api.ncloud-docs.com/docs/naver-api-hub-search-cafearticle)
có endpoint `GET https://naverapihub.apigw.ntruss.com/search/v1/cafearticle`,
nhận `query`, `display`, `start`, `sort`, trả tiêu đề, link, đoạn mô tả và thông tin cafe.
Không có ngày đăng từng bài trong schema trả về được công bố; `lastBuildDate` là ngày dựng
kết quả tìm kiếm, không được dùng làm ngày đăng bài.

[Điều khoản NAVER Search hiện tại](https://developers.naver.com/products/intro/terms/terms.md),
phần đặc thù Search API 2.1–2.4, giới hạn mục đích hiển thị tìm kiếm, việc sửa kết quả,
lưu/cache và đưa dữ liệu vào AI. Các ngoại lệ cache có mục đích và thời hạn cụ thể,
không tự cho phép kho tin lịch sử của BC02.
[Thông báo NAVER API HUB](https://www.ncloud.com/support/notice/all/2243) công bố thay đổi
liên quan có hiệu lực 20/09/2026.

**Suy luận cho BC02:** đề xuất cũ “lấy snippet rồi lưu và tóm tắt AI” chưa có cơ sở để bật
theo điều khoản tiêu chuẩn. Không tiếp tục coi đây là nguồn chỉ còn thiếu key.
Không chuyển sang key legacy để tránh điều kiện này. Phụ lục điều khoản NAVER cũng ghi
ngừng đăng ký Search mới tại Developers từ cuối tháng 07/2026, có giai đoạn chuyển tiếp
cho người dùng cũ đến hết 30/06/2027; API HUB và legacy có cách xác thực khác nhau.

### Reddit

[Hướng dẫn truy cập của Reddit](https://support.reddithelp.com/hc/en-us/articles/14945211791892-Developer-Platform-Accessing-Reddit-Data)
nêu sử dụng bởi hoặc thay mặt doanh nghiệp thuộc phạm vi thương mại cần được chấp thuận
và có hợp đồng. [Data API Terms](https://redditinc.com/policies/data-api-terms), Mục 3.1,
cũng yêu cầu thỏa thuận riêng cho mục đích này. Chưa có bằng chứng dự án đã được cấp quyền.

[Data API Wiki](https://support.reddithelp.com/hc/en-us/articles/16160319875092-Reddit-Data-API-Wiki)
yêu cầu OAuth, User-Agent đúng danh tính và xử lý nội dung đã bị xóa. Tài liệu nói robots
dành cho search engine, không phải người dùng Data API. Policy BC02 hiện vẫn áp dụng robots
cho mọi request, nên không tự bỏ chốt này chỉ vì endpoint có OAuth; nếu chọn Reddit cần
người dùng quyết định rõ cách áp dụng cho API chính thức.

Connector tương lai chỉ lấy các trường đã duyệt, loại thông tin tác giả/người bình luận,
và phải đáp ứng yêu cầu đồng bộ xóa trong nguồn lẫn các đầu ra có liên quan. Quy tắc
frontier “link xong không tải lại” hiện tại chưa đủ cho nghĩa vụ này. Chưa gọi API thật.

### Xiaohongshu

[Cổng mở chính thức](https://open.xiaohongshu.com/) giới thiệu tích hợp thương mại điện tử;
[tài liệu tài khoản chính thức đã đọc](https://openaccount.xiaohongshu.com/docs/api-reference)
liệt kê OAuth, token và thông tin tài khoản. Trong phạm vi rà soát chưa xác minh được API
tìm kiếm bài công khai phù hợp BC02. Đây không phải khẳng định nền tảng không có API nào.

Đường `/explore` bị robots từ chối với User-Agent BC02. Chưa chọn dịch vụ scraper,
cookie tài khoản hoặc nhà bán API bên thứ ba. Một API bên thứ ba trả dữ liệu không tự chứng minh
được quyền cung cấp, lưu hoặc đưa dữ liệu đó vào AI.

### Mamari QA

[Điều khoản Mamari](https://qa.mamari.jp/terms), Điều 15, phân biệt quyền đối với bài do
người dùng đăng và nội dung khác của dịch vụ; không thấy giấy phép chung cho BC02 sao chép,
lưu và phân tích toàn bộ Q&A. Trang công khai và robots cho phép URL gốc chưa giải quyết
được quyền tái sử dụng này. Không diễn giải quyền mà người đăng cấp cho Connehito thành
quyền tự động cấp cho BC02.

[Trang doanh nghiệp hiện tại của Connehito](https://www.connehito.com/corporation) có hướng
nghiên cứu insight từ cộng đồng. Có thể làm rõ khả năng cung cấp dữ liệu/báo cáo phù hợp
hai scope; chưa có xác nhận họ cung cấp API hoặc giấy phép đúng yêu cầu BC02. Chưa liên hệ
hoặc gửi thông tin thay người dùng.

**Suy luận cho BC02:** đây là ứng viên làm rõ quyền trước vì có đường web công khai và
đơn vị vận hành cung cấp dịch vụ insight. Nếu được duyệt thu trực tiếp, phải dò đúng URL,
tách câu hỏi khỏi câu trả lời/thông tin tài khoản trước lưu, kiểm tra ngày và trích xuất
tiếng Nhật. Không dùng extractor toàn trang hiện tại cho Q&A có tên người bình luận.

### Douyin

[Trang năng lực tìm kiếm chính thức](https://partner.open-douyin.com/docs/resource/zh-CN/dop/ability/search-management/item-search)
ghi tính năng thử nghiệm chưa mở công khai và có hạn chế crawl/lưu/cache dữ liệu trong
quy định sử dụng. [Trang endpoint video search](https://developer.open-douyin.com/docs/resource/zh-CN/dop/develop/openapi/douyin-search-capability/aweme-dy-video-search/)
có mô tả HTTP API và scope cần cấp; sự tồn tại của endpoint không chứng minh tài khoản BC02
được sử dụng hoặc được lưu kết quả.

Robots cho phép URL gốc trong đợt dò, chưa kiểm tra URL tìm kiếm/bài đăng. Chỉ phần văn bản
được cung cấp hợp lệ mới có thể được xem xét; không OCR, chép lời hoặc tải ảnh/video.
Chưa đủ bằng chứng để bật trực tiếp hoặc chọn API bên thứ ba.

## Bước triển khai sau khi có nguồn được chốt

1. Ghi chính xác nguồn, đường truy cập, phạm vi dữ liệu và căn cứ quyền lưu/xử lý/đầu ra.
   Chỉ đổi phần tạm hoãn trong AGENTS.md/open_decisions.md khi người dùng quyết định mở rộng.
2. Chọn nguồn cụ thể: ưu tiên làm rõ Mamari/Connehito hoặc Reddit Data API có cấp phép.
   Nếu chỉ lấy báo cáo công khai của nhà vận hành, phân loại là website/report, không ghi là
   đã có dữ liệu mạng xã hội trực tiếp hay đã đáp ứng luồng thứ tư của BRD.
3. Thiết kế adapter theo nguồn, allowlist trường, provenance ngày, điều kiện lưu và cập nhật/xóa.
   Khóa API nằm trong môi trường; không nhánh logic theo `domain_id`.
4. Quyết định riêng việc phân loại luồng cộng đồng trước khi bổ sung enum `social_community`;
   không tự đổi ngưỡng số luồng, trọng số hoặc gate để nguồn mới được publish.
5. Test offline cho phân trang, lỗi, chặn policy, không lộ thông tin người bình luận,
   idempotency và điều kiện lưu/xóa; không hạ ngưỡng độ dài vì bài/snippet ngắn.
6. Sau khi duyệt nguồn và có quyền truy cập, chạy thử vào DB riêng, đo số bài mới đúng scope,
   độ phủ, trích xuất, ngày đăng và trùng lặp. Chỉ đưa metadata vào hub trước; nội dung báo cáo
   vẫn phải qua AI schema/kiểm chứng/publish gate như các nguồn khác.

## Giới hạn kiểm chứng

- Đã đối chiếu tài liệu chính thức và dò robots tại máy người dùng; không gọi API bằng key,
  không kiểm tra tài khoản/quyền hợp đồng và không kiểm thử trích xuất trên bài thật.
- Không coi các bài bán scraper là bằng chứng cấp phép. Không đo recall, chi phí hoặc số bài
  hữu ích từ năm nền tảng; không có số đo để thay trọng số/ngưỡng cấu hình.
- Kết quả truy cập có thể thay đổi theo đường dẫn/thời điểm. Cần dò lại trước khi chạy nguồn
  đã được người dùng xác nhận và rà soát căn cứ sử dụng theo đúng luồng dữ liệu định triển khai.
