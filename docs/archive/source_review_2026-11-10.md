# Rà soát nguồn ở cữ ngày 10/11/2026

Mục tiêu: tìm nguồn `web_crawl` và `social_community` có bài về ở cữ, vì gate cần đủ 4 luồng mà
Ở cữ chỉ có 2 (xem [trạng thái MVP](../mvp_status.md)). Đây là **đề xuất chờ người dùng duyệt**,
chưa thêm nguồn nào vào `config/sources.yaml`.

## Vì sao nguồn hiện có không đủ

Khoảng 180 bài của 20 nguồn `web_crawl`/cộng đồng đang bật chỉ có 2 bài nhắc tới ở cữ hoặc
産後ケア, và không bài nào thành ứng viên Ở cữ. Định tuyến scope đúng (mọi nguồn được gán cả hai
scope); thiếu là do nội dung. Từ khóa `o_cu` không đổi trong đợt này.

## Cách dò

Script dùng `PolicyClient` và connector của dự án: đọc robots.txt, 1 yêu cầu/2 giây mỗi domain,
chặn host không public, dừng khi 403. Chỉ đọc sitemap mà robots.txt khai báo hoặc một trang danh
sách; không tải bài. Đếm link có tiêu đề hoặc slug khớp từ khóa scope (slug so theo nguyên từ).

## Kết quả

| Ứng viên | Luồng | Kết quả | Link khớp Ở cữ / Sau sinh | Ghi chú |
| --- | --- | --- | ---: | --- |
| PTT BabyMother, tìm `月子` / `月子中心` (`ptt.cc`) | cộng đồng, zh-TW | robots cho phép | **20 / 20** trên 68 | Hỏi giới thiệu, chia sẻ trải nghiệm trung tâm ở cữ. Cần sửa connector (xem dưới) |
| Baby News sitemap (`ibabynews.com`) | web_crawl, ko | robots cho phép | 1 / **87** | Đã có trong luồng RSS; thêm sitemap là cùng nhà xuất bản ở hai luồng |
| Con Cưng cẩm nang (`concung.com`) | web_crawl, vi | robots cho phép | 0 / 25 | Blog nhà bán lẻ, nội dung quảng cáo; gắn cờ nếu dùng |
| Mẹ và bé Đài Loan (`mombaby.com.tw`) | web_crawl, zh-TW | robots cho phép | chưa đánh giá | Sitemap không có tiêu đề, slug là số |
| BabyHome bài viết (`babyhome.com.tw`) | web_crawl, zh-TW | robots cho phép | chưa đánh giá | Sitemap không có bài trong 42 ngày |
| Mamari bài viết (`mamari.jp`) | web_crawl, ja | robots cho phép | chưa đánh giá | Slug là số |
| Mamibuy thảo luận (`mamibuy.com.tw/talk`) | cộng đồng, zh-TW | robots cho phép | 1 / 1 | Trang tag trả 404; ít bài khớp |
| VOV, Women's Weekly SG, HealthHub, UDN Health, TVBS, Seoul Shinmun, 82cook | web_crawl / cộng đồng | robots cho phép | 0–1 | Hầu như không có bài ở cữ trong sitemap |
| honeykidsasia, BabyHome forum, Dcard 媽媽板 | | **HTTP 403** | | Bỏ |
| theAsianparent VN, theAsianparent community, 親子天下, Webtretho | | **robots không đọc được** | | Bỏ |

Cộng đồng tiếng Việt về ở cữ chủ yếu nằm trên Facebook hoặc diễn đàn cần đăng nhập, những nơi
AGENTS.md không cho thu thập. Chưa tìm được nguồn `web_crawl` tiếng Việt có bài ở cữ.

## Việc cần làm nếu duyệt PTT

Khối `#main-content` của bài PTT chứa cả dòng tác giả (ID tài khoản) và bình luận đẩy (推文). Cần
thêm vào connector cộng đồng:

1. Danh sách XPath bị loại bỏ trước khi lấy văn bản (dòng meta, `div.push`, chữ ký hệ thống), để
   không lưu ID tác giả hay bình luận.
2. Đọc ngày dạng `Mon Nov 10 12:34:56 2026` của dòng 時間, hoặc lấy dấu thời gian Unix trong tên
   file `M.<timestamp>.A.xxx.html`.

Kèm test bị chặn: không còn ID tác giả, không còn 推文 trong văn bản đã lưu.

## Điều khoản

Chưa đọc điều khoản của từng nền tảng; mọi nguồn mới sẽ ghi `terms_status: pending` như các nguồn
cộng đồng đã thử ngày 06/11. Phê duyệt của người dùng không thay cho xác nhận của DPO.
