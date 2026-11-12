# Rà soát nguồn ngày 12/11/2026 cho Ở cữ

Mục tiêu: các kỳ quá khứ dựng bằng `backfill-periods` của `o_cu` có đủ 4 luồng trong cửa sổ 42
ngày của publish gate. Người dùng yêu cầu dò nguồn cộng đồng và newsletter/website ngày 12/11/2026.

## Hiện trạng

Sau khi dựng lại 9 kỳ (07/09 → 02/11), `o_cu` bị giữ ở mọi kỳ vì thiếu luồng. Luồng của tin đã
xác minh trong cửa sổ, tính bằng `window_streams`:

| Mốc | Luồng có tin của `o_cu` |
| --- | --- |
| 28/09 | search_engine, social_community |
| 19/10 | search_engine, social_community, web_crawl |
| 09/11 | search_engine, web_crawl |
| 12/11 | đủ 4 luồng |

Thiếu chủ yếu `newsletter_website`. Kho không có bài newsletter nào đăng từ 01/08 đến 26/10 khớp
`scope_hints` của `o_cu`: 32 nguồn newsletter đều là RSS, và RSS chỉ giữ bài gần nhất. Tin
newsletter của `o_cu` hiện chỉ từ `ibabynews` (feed tổng, 4 bài từ 05/11) và `yonhap_health`.

## Cách dò

Script tạm dùng `PolicyClient` của dự án: đọc robots.txt, 1 yêu cầu/2 giây mỗi domain, chặn host
không public, dừng khi 403. Chỉ đọc feed hoặc trang danh sách, không tải bài. Đếm mục có tiêu đề
hoặc tóm tắt chứa `discovery_terms` của `o_cu`.

## Đã thêm

| Nguồn | Feed | Kết quả dò |
| --- | --- | --- |
| `ibabynews_birth` | `rss/S2N4.xml` (출산) | 50 mục từ 13/08; 19 mục khớp, gần như mỗi tuần từ 20/08 đến 05/11 |
| `ibabynews_pregnancy` | `rss/S2N3.xml` (임신) | 50 mục từ 05/08; 7 mục khớp. Cũng phục vụ `thai_san` |
| `ibabynews_theme_columns` | `rss/S2N13.xml` (테마칼럼) | 50 mục từ 13/08; 7 mục khớp, phần lớn là bài bình luận |

Feed tổng `allArticle.xml` chỉ phủ 11/11–12/11. Các feed chuyên mục khác của ibabynews có 0–8
mục khớp hoặc đã cũ (`S2N11`, `S2N14`, `S2N38`).

## Đã loại

| Ứng viên | Lý do |
| --- | --- |
| theAsianparent RSS chuyên mục confinement, tag confinement-singapore | Mục mới nhất 04/10/2026 và 2024; 0–1 mục trong 84 ngày |
| Hatchery blog (Atom) | Mục mới nhất 20/01/2026; blog bán hàng |
| Heho tag 坐月子 / 月子中心 | Mục mới nhất 2023 / 2021 |
| GlobeNewswire `postnatal` | 2 mục trong 84 ngày, 1 khớp; nguồn GlobeNewswire theo từ khóa đã có |
| Women's Weekly SG, aunty.sg, Hugkum, Mamilove | Feed trả 404 |
| theAsianparent community, MummySG, HoneyKids, Parenting.com.tw | robots.txt không đọc được; theo luật bỏ qua |
| BabyHome, Baby-Kingdom | HTTP 403 |
| Yahoo 知恵袋 | robots.txt chặn trang tìm kiếm |
| Mobile01 bảng 孕前產後 (f=807) | Đọc được nhưng ít bài về ở cữ; danh sách lẫn tên người dùng, cần selector riêng |
| 82cook tìm 산후조리 theo tiêu đề | Đọc được, khoảng 1–2 bài/tháng (04/09, 28/09, 15/10). Người dùng chưa chọn |

Luồng cộng đồng của `o_cu` vẫn mỏng (82cook). Các kỳ trước tháng 10 có thể vẫn thiếu `web_crawl`.

## Kết quả sau khi thêm

Lượt backfill 84 ngày cho 3 feed thu được 122 bài mới. Dựng lại kỳ 28/09 → 02/11 chỉ cho `o_cu`
(config một domain pack, các scope khác không xử lý lại): 05/10, 12/10, 19/10, 26/10 và 02/11 qua
gate; 28/09 vẫn thiếu một luồng (3/4). Chi phí LLM 0,40 USD nhờ tái dùng kết quả đã xác minh.

## Điều khoản

Cùng host với nguồn `ibabynews` đã duyệt. Chưa đọc lại điều khoản; yêu cầu của người dùng không
thay cho xác nhận của DPO.
