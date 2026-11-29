# Rà soát và bổ sung nguồn ngày 04/11/2026

> Người dùng duyệt ngày 04/11/2026. Quyết định tóm tắt trong `open_decisions.md`; cấu hình ở `config/sources.yaml`. Tier của mọi nguồn mới là tạm, chờ người quản lý gán. Vẫn cần Khối Kinh doanh và DPO rà soát chính thức.

## Cách dò

Mỗi ứng viên chỉ được đọc robots.txt và trang đầu vào (feed hoặc trang danh sách) qua `PolicyClient`: blocklist, robots.txt, 1 yêu cầu/2 giây/domain. Không tải bài, không thử vượt chặn. "Mục khớp scope" là số mục có tiêu đề hoặc tóm tắt khớp từ khóa của domain pack, cùng luật lọc trước khi tải của pipeline.

## Nguồn được duyệt và bật

| Nguồn | Loại | Ngôn ngữ / vùng | Nhóm | Khi dò |
| --- | --- | --- | --- | --- |
| Dân trí Sức khỏe | RSS | vi / VN | `global_health` | 0/100 mục khớp |
| Thanh Niên Sức khỏe | RSS | vi / VN | `global_health` | 0/50 |
| VietNamNet Sức khỏe | RSS | vi / VN | `global_health` | 0/1.000 |
| Tiền Phong Sức khỏe | RSS | vi / VN | `global_health` | 0/50 |
| Mothership | RSS | en / SG | `asia_news` | 0/10 |
| Fierce Healthcare | RSS | en / US | `market_reports` | 0/25 |
| 自由時報 生活 | RSS | zh / TW | `asia_news` | 0/40 |
| NHK ニュース 社会 | RSS | ja / JP | `asia_news` | 1/264 |
| CDC Online Newsroom | RSS | en / US | `global_health` | Đã dò 03/11, bật 04/11 |
| Korea Biomedical Review | RSS | en / KR | `asia_news` | Đã dò 03/11, bật 04/11 |
| theAsianparent Singapore | RSS | en / SG | `asia_news` | Đã dò 03/11, bật 04/11 |

Các feed tổng hợp gần như không có mục khớp scope. Chúng được giữ để đo đóng góp nguồn ở E1, không phải vì đã chứng minh hữu ích.

## Nguồn được duyệt nhưng đã tắt

| Nguồn | Lý do |
| --- | --- |
| The Star tag `confinement` (`web_list`, `render_js: true`) | Trang cần JavaScript: 98 script, 0 link khớp trước khi render. Script dựng danh sách nằm ở `cdn.thestar.com.my`, host này không có robots.txt đọc được nên phải bỏ qua theo quy tắc. Render chỉ với `www` không ra link bài. Chi tiết ở `playwright.md` |

## Ứng viên bị loại khi dò

| Ứng viên | Lý do |
| --- | --- |
| The Korea Times, The Japan Times, The 19th, CNA (feedburner), HoneyKids Asia | robots.txt không đọc được |
| MobiHealthNews | HTTP 403, dừng nguồn |
| Taipei Times, STAT tag maternal health, The Star RSS Nation, tag theAsianparent SG/MY | URL thử trả 404 |

## Kết quả crawl thật

Chạy `crawl` vào SQLite local `data/bc02.db` vì PostgreSQL trong `.env` bị timeout. Kỳ `616db450`, 23 nguồn bật lúc chạy.

| Chỉ số | Giá trị |
| --- | --- |
| Link phát hiện | 4.006 |
| Quá 42 ngày | 2.600 (65%) |
| Ngoài chủ đề | 1.403 (35%) |
| Được tải | 3 |
| Bài mới | 2: 1 `candidate` từ Yonhap, 1 `review` từ theAsianparent SG |
| Kho sau lượt chạy | 103 bài thô |

| Nguồn | Phát hiện | Quá cũ | Ngoài chủ đề | Ứng viên | Mới |
| --- | --- | --- | --- | --- | --- |
| yonhap_health | 120 | 0 | 118 | 2 | 1 |
| theasianparent_sg | 20 | 9 | 10 | 1 | 1 |
| cdc_newsroom | 1.844 | 1.844 | 0 | 0 | 0 |
| vietnamnet_suc_khoe | 1.000 | 421 | 579 | 0 | 0 |
| nhk_society | 264 | 264 | 0 | 0 | 0 |
| dantri_suc_khoe | 100 | 0 | 100 | 0 | 0 |
| vnexpress_suc_khoe, vnexpress_gia_dinh, sciencedaily_pregnancy | 60 mỗi nguồn | 0 | 60 mỗi nguồn | 0 | 0 |
| tuoitre_suc_khoe, scmp_lifestyle, koreaherald_all, koreabiomed, thanhnien_suc_khoe, tienphong_suc_khoe | 50 mỗi nguồn | 0 | 50 mỗi nguồn | 0 | 0 |
| ltn_life | 40 | 0 | 40 | 0 | 0 |
| femtechworld | 38 | 28 | 10 | 0 | 0 |
| straitstimes_life | 27 | 0 | 27 | 0 | 0 |
| fiercehealthcare | 25 | 0 | 25 | 0 | 0 |
| techcrunch_femtech | 22 | 22 | 0 | 0 | 0 |
| parentdata | 16 | 12 | 4 | 0 | 0 |
| mothership | 10 | 0 | 10 | 0 | 0 |
| thestar_confinement | 0 | 0 | 0 | 0 | 0 |

## Nhận xét và việc tiếp theo

- Thêm feed tổng hợp chủ yếu thêm nhiễu; 19/23 nguồn có 0 ứng viên. Kết quả này ủng hộ giả thuyết E1 và đề xuất trong `web_search_proposal.md`: cần tìm theo từ khóa (search API, Naver, tag feed) thay vì thêm feed chung.
- CDC 1.844/1.844 và NHK 264/264 mục bị coi là quá cũ. Có thể do feed lưu trữ hoặc lỗi đọc ngày. Kiểm tra ở bước A của `eda_plan.md` trước khi kết luận nguồn vô ích.
- Kỳ thật vẫn chỉ có luồng `newsletter_website` nên chưa đủ publish gate. Cần Naver hoặc
  web search API cho luồng `search_engine`, đồng thời có nguồn `web_list` cho `web_crawl`.
  Nguồn cần render chỉ dùng khi các host cần thiết đáp ứng policy; cả ba luồng phải có dữ liệu
  phù hợp theo từng scope. Đây là hướng hoàn thiện, không phải phê duyệt thêm nguồn/provider.
