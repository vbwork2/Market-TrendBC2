# Rà soát nguồn ngày 11/11/2026

Mục tiêu: thêm nguồn cho cả 4 scope, ưu tiên `thai_san` và `ho_tro_sinh_san` để hai scope này
giữ đủ 4 luồng trong cửa sổ 42 ngày của publish gate. Người dùng yêu cầu bổ sung ngày 11/11/2026.

## Hiện trạng trước khi thêm (lượt `58568a5a`)

Hai scope mới đủ 4 luồng nhưng bị giữ vì tỷ lệ lỗi LLM (10,2% và 13,7%, ngưỡng < 10%), không
phải vì thiếu nguồn. Hai luồng mỏng:

| Scope | `web_crawl` | `social_community` |
| --- | --- | --- |
| `thai_san` | 4 tin (ibabynews, mombaby, vietnamnet) | 18 tin, chỉ Mamari |
| `ho_tro_sinh_san` | 4 tin (tuoitre, suckhoedoisong, jp_cfa) | 4 tin Mamari, đều relevance 1 |

Nguồn cộng đồng tiếng Việt và PTT đang bật chưa lưu được bài nào: bài quá 42 ngày
(`too_old`) hoặc dưới 200 ký tự (`too_short`). Cả luồng cộng đồng đang dựa vào Mamari.

## Cách dò

Script tạm dùng `PolicyClient` và connector của dự án: đọc robots.txt, 1 yêu cầu/2 giây mỗi
domain, chặn host không public, dừng khi 403. Chỉ đọc sitemap hoặc trang danh sách, không tải bài.
Đếm link trong 42 ngày có tiêu đề hoặc slug khớp `scope_hints`. News sitemap chỉ chứa khoảng 2
ngày, nên số khớp một lần đọc thấp hơn số tích lũy qua các lượt 2 giờ.

## Đã thêm

| Nguồn | Luồng | Kết quả dò |
| --- | --- | --- |
| `mamari_ttc_questions` (Mamari danh mục 6, 妊活) | cộng đồng, ja | 1 trang: 9 câu khớp `ho_tro_sinh_san`, 12 câu khớp `thai_san` |
| `hellobacsi_community_pregnancy` (`/community/mang-thai/`) | cộng đồng, vi | 8 bài trong 42 ngày. Slug chuyên mục chứa "mang thai" nên số khớp lúc dò bị thổi phồng; lọc nội dung quyết định |
| `bionews_sitemap` (progress.org.uk) | web_crawl, en | 83 bài trong 42 ngày, 20 slug khớp `ho_tro_sinh_san` |
| `giadinh_skds_news_sitemap` | web_crawl, vi | 161 bài, 2 khớp (`thai_san`, `cham_soc_sau_sinh`) |
| `healthchosun_news_sitemap` | web_crawl, ko | 98 bài, 1 khớp `thai_san` |

## Đã loại

| Ứng viên | Lý do |
| --- | --- |
| MarryBaby cộng đồng `me-bau`, `chuan-bi-mang-thai`, `be-so-sinh` | 0–3 bài trong 42 ngày, không bài nào khớp |
| Mamari danh mục 3, 4, 5, 7, 9, 11–16, 18 | 0–4 câu khớp; danh mục 4 và 16 là sức khỏe chung, độ chính xác thấp |
| PTT BabyMother tìm 試管 / 產檢 | Bài mới nhất 316 / 244 ngày trước, 0 bài trong 42 ngày |
| 82cook tìm 난임 / 임산부 | robots.txt không đọc được lúc dò; theo luật bỏ qua |
| News sitemap Znews, VTC News, VietnamPlus, Kenh14, CNA | 50–434 bài, 0 bài khớp |
| News sitemap VnExpress, Nhân Dân | Không phải sitemap hợp lệ / 0 mục |
| BioNews RSS | Cùng bài với sitemap; nếu RSS lấy trước thì tin tính vào luồng newsletter, làm mỏng `web_crawl` |
| Japan Times, CNA Đài Loan | HTTP 403 |
| Medical Xpress | robots.txt trả 451 |

## Điều khoản

Chưa đọc điều khoản từng nguồn; mọi nguồn mới ghi `terms_status: pending`. Yêu cầu của người
dùng không thay cho xác nhận của DPO.
