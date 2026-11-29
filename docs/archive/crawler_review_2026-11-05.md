# Rà soát bộ thu thập BC02 ngày 05/11/2026

## Kết luận

Bộ thu thập chạy được RSS và có các chốt policy cơ bản, nhưng chưa đủ ổn để nghiệm thu phần thu thập của MVP. Có ba vấn đề ưu tiên cao ở kiểm soát phê duyệt, robots và kiểm tra địa chỉ; thêm các thiếu sót về phát hiện lỗi feed, ngày đăng, phục hồi lỗi và độ phủ nguồn. Các phát hiện dưới đây chưa được sửa trong lượt rà soát này.

## Phạm vi và bằng chứng

- Đọc code collector, connector, Playwright, policy, cấu hình và test; không đổi runtime, nguồn, provider hoặc ngưỡng.
- Kiểm tra trực tiếp robots/feed của 22 nguồn RSS đã duyệt, qua `PolicyClient`, với giới hạn request hiện hành. Không tải bài thật, gọi LLM, gửi SMTP hoặc ghi DB thật.
- Chạy các ca biên bằng `httpx.MockTransport` và SQLite trong bộ nhớ; không truy cập địa chỉ nội bộ. Script và kết quả chi tiết ở `.cache/crawler_offline_probes.py`, `.cache/crawler-offline-probes-20261105.json`, `.cache/crawler_health_review.py`, `.cache/crawler-health-20261105.json`; đây là artifact local bị git ignore.
- Đọc `data/bc02.db` bằng SQLite `mode=ro`: 103 bài thô; các lượt thu thập thật có 7 `collected`, 1 `empty`, 1 `running`. Không đủ bằng chứng xác định nguyên nhân lượt `running` lịch sử.

## Phát hiện cần xử lý

| Mức | Phát hiện và bằng chứng | Tác động | Hướng sửa và kiểm chứng |
| --- | --- | --- | --- |
| P1 | [cli.py](../../src/bc02/cli.py), `require_approval`: `BLOCKLIST_APPROVED=false` nhưng `require_approval(True)` vẫn qua; CLI công khai cờ `--allow-unapproved-blocklist`. `run_collection` cũng không tự kiểm tra phê duyệt; dashboard có kiểm tra riêng | Có đường chạy thật vượt quy tắc AGENTS; kiểm soát khác nhau giữa các entry point | Loại khả năng bypass ở các entry point thật; tách fixture rõ ràng. Test CLI có/không cờ đều bị chặn khi chưa duyệt, không tạo HTTP client/DB job; kiểm tra trạng thái duyệt nguồn tương đương dashboard |
| P1 | [gate.py](../../src/bc02/policy/gate.py), `check_robots`: response 200 chứa JSON báo lỗi hoặc `<!DOCTYPE html><title>Temporarily unavailable</title>` được coi hợp lệ; ca giả đã thực sự gọi tiếp `/article` | Nội dung robots không đọc được bị hiểu như cho phép cào | Phát hiện nội dung lỗi/HTML/JSON thay robots và fail closed; test không gọi bài khi robots lỗi, đồng thời giữ các robots hợp lệ |
| P1 | [gate.py](../../src/bc02/policy/gate.py), `is_public_host`: `http://127.1/private` qua kiểm tra trong khi `127.0.0.1` bị chặn. Hostname được xét theo chuỗi, chưa kiểm tra địa chỉ DNS trả về | Chốt chống truy cập mạng nội bộ chưa đầy đủ; URL từ web là dữ liệu không tin cậy | Chặn cách biểu diễn IP rút gọn; xác thực địa chỉ kết nối public, xử lý DNS rebinding/redirect. Test resolver giả và client giả; chưa thử kết nối nội bộ trong đợt này |
| P2 | [implementations.py](../../src/bc02/connectors/implementations.py), `RssConnector.discover`: HTTP 200 chứa trang HTML "Access denied" trả danh sách rỗng, không báo lỗi | Nguồn hỏng bị ghi nhận như feed không có tin, khó phát hiện sự cố | Kiểm tra loại tài liệu/cấu trúc feed và lỗi parser; phân biệt feed hợp lệ rỗng với response không phải RSS/Atom; test cả hai |
| P2 | [collect.py](../../src/bc02/pipeline/collect.py), `collect_source`: ngày chỉ lấy từ `candidate.published`. Ca web_list giả có `article:published_time` hợp lệ vẫn lưu `published=null` | Web crawl thiếu ngày dù bài có metadata; không đánh giá được tuổi tin chính xác. RSS đang fallback ngày cập nhật khi thiếu ngày đăng nhưng chưa lưu nguồn gốc ngày | Trích ngày từ HTML có provenance; phân biệt published/updated, ngày thiếu, ngày tương lai và múi giờ; test riêng, không tự đổi cửa sổ 42 ngày |
| P2 | [collect.py](../../src/bc02/pipeline/collect.py): `extract` và phần lưu DB nằm ngoài khối bắt lỗi HTTP/policy; không có kết thúc run khi ngoại lệ thoát ra. Tiêm lỗi extractor `ValueError` làm run mới giữ `running` | Một bài lỗi có thể ngắt cả batch; metric ở cuối chưa được lưu, dữ liệu chưa commit của nguồn hiện tại có thể rollback | Cô lập lỗi nội dung theo bài, giữ lỗi policy/DB nghiêm trọng đúng mức; cập nhật metric theo nguồn, trạng thái failed/partial và phục hồi run bị gián đoạn. Ca tiêm lỗi chỉ chứng minh khả năng lỗi thoát, không chứng minh nội dung thật đã gây lỗi |
| P2 | Cấu hình 22 nguồn đang bật đều RSS; `LIVE_CONNECTORS` chỉ có rss/web_list. Naver/search chưa có tích hợp live; nguồn web_list duy nhất đang tắt | Mới có một trong ba luồng cần cho publish gate; nhiều feed tổng hợp ít tin phù hợp | Hoàn thiện API sau phê duyệt và nguồn web_list được xác nhận; đo theo từng scope. Không nới gate hoặc bật nguồn chưa duyệt |

P1 cần xử lý trước khi coi bộ thu thập sẵn sàng vận hành thường kỳ; P2 cần hoàn thiện để đạt độ tin cậy và phạm vi MVP.

Các thiếu sót khác: chưa lưu metadata từng link bị loại trước tải; chưa có `make eda`; khóa dashboard chỉ trong một tiến trình, chưa điều phối với CLI/scheduler. Rate limit cũng nằm trong từng `PolicyClient`, nên test một client không chứng minh giới hạn tổng khi nhiều tiến trình chạy đồng thời. Không có bằng chứng hai collector thật đã chạy đồng thời trong đợt này.

## Tình trạng feed thật

21/22 nguồn có ít nhất một feed đọc được; 25/26 URL feed/query feed đọc được. Korea Herald bị dừng vì robots không đọc được, đúng hành vi bỏ qua nguồn trong lần kiểm tra này. Đây là quan sát tại thời điểm kiểm tra, không kết luận nguồn hỏng vĩnh viễn.

Tổng 3.968 mục feed, có thể chồng lặp giữa feed thường và tag; không phải 3.968 bài mới/duy nhất đã tải. Theo ngày do parser hiện tại trả về: 1.284 mục trong 42 ngày, 2.599 quá cũ, 75 thiếu ngày, 10 có timestamp tương lai so với lúc kiểm tra. Chỉ 3 mục không quá cũ khớp `scope_hints` ở tiêu đề/summary: VnExpress Sức khỏe, Yonhap và theAsianparent SG mỗi nguồn một mục. Chưa đọc toàn văn nên chưa xác nhận đúng scope hoặc có tín hiệu thị trường; đây không phải precision/recall và không đo được tin bị bỏ sót.

| Nguồn | Quan sát |
| --- | --- |
| Tuổi Trẻ | 50/50 mục thiếu ngày theo parser hiện tại |
| Fierce Healthcare | 25/25 mục thiếu ngày theo parser hiện tại |
| CDC Newsroom | 1.844/1.844 mục bị parser xếp quá 42 ngày |
| NHK Society | 264/264 mục bị parser xếp quá 42 ngày |
| TechCrunch | 22 mục qua hai feed đều bị xếp quá 42 ngày; có thể chồng lặp |
| Korea Biomedical Review | 3/50 mục có timestamp tương lai |
| Mothership | 7/10 mục có timestamp tương lai |

Các số ngày cần được đối chiếu metadata nguồn và múi giờ trước khi kết luận nguồn sai hoặc không hữu ích. Mức đóng góp thấp có thể do nguồn tổng hợp, nội dung thực tế, từ khóa hoặc xử lý ngày; chưa có nhãn người để phân biệt các nguyên nhân. Giữ nguyên nguồn và luật hiện tại trong đợt rà soát.

## Phần đã kiểm chứng đạt

- Bộ test hiện tại bao phủ: thiếu blocklist dừng trước request, chặn domain/subdomain/redirect, robots disallow, lỗi robots HTTP, HTTP 403 dừng nguồn, 429 thử tối đa ba lần theo Retry-After, rate limit chung giữa hai nguồn trên cùng host trong một client, chặn nội dung không phải text và chạy lại không nhân đôi bài.
- Test Playwright offline kiểm tra route qua policy, chặn ảnh/media và host ngoài danh sách; không có nguồn render_js đang bật để kiểm tra cào thật ở lần này.
- `make lint`: Ruff check/format và mypy đạt; `make config`: hai domain pack hợp lệ.
- `make test`: 198 passed, 20 cảnh báo deprecation Streamlit/Pandas, 39,51 giây. Các probe bổ sung nêu trên chạy riêng, chưa được thêm thành regression test; vì thế 198 test đạt không có nghĩa các lỗi đã được sửa.
- `make dry-run`: đạt trên DB riêng `sqlite:///data/crawler_review_test_20261105.db`; bốn bài fixture, hai scope qua gate; Excel hai sheet và email vào outbox, không SMTP.

Lệnh kiểm tra trên Windows:

```powershell
& .\.tools\gnumake\bin\make.exe 'PYTHON=.venv/Scripts/python.exe' lint config
$env:PYTEST_ADDOPTS='--basetemp=.cache/crawler-review-20261105 -o cache_dir=.cache/crawler-review-pytest --tb=short'
& .\.tools\gnumake\bin\make.exe 'PYTHON=.venv/Scripts/python.exe' test
$env:TEST_DATABASE_URL='sqlite:///data/crawler_review_test_20261105.db'
& .\.tools\gnumake\bin\make.exe 'PYTHON=.venv/Scripts/python.exe' dry-run
```

Test chạy ngoài sandbox để tránh lỗi thư mục tạm/Streamlit trên Windows; test vẫn chặn mạng thật. Lượt health check mạng thật chạy riêng khỏi pytest. Chưa kiểm chứng tải/trích xuất bài thật mới, PostgreSQL, hiệu năng dài hạn, DNS ở tầng transport, AI thật hoặc giao email thật.

## Thứ tự khắc phục

1. Thống nhất chốt phê duyệt; sửa robots và kiểm tra địa chỉ public, bổ sung regression test bị chặn.
2. Phát hiện feed lỗi; cô lập lỗi từng bài, đóng trạng thái run và giữ metric khi gián đoạn.
3. Chuẩn hóa ngày có nguồn gốc; thêm metadata link bị loại và EDA; gán nhãn để đo recall.
4. Hoàn thiện ba luồng nguồn theo phê duyệt; kiểm tra cào/trích xuất thật bằng DB riêng, sau đó hai kỳ E2E thật.

## Cập nhật sau khi sửa

Cùng ngày, theo yêu cầu người dùng, bộ thu thập được sửa và mở rộng. Quyết định nằm ở
`open_decisions.md` mục "Bộ thu thập liên tục ngày 05/11/2026".

| Phát hiện | Cách xử lý | Test |
| --- | --- | --- |
| P1 phê duyệt blocklist/bypass | Người dùng bỏ blocklist; xóa `config/blocklist.txt`, `BLOCKLIST_APPROVED`, cờ bypass và check `blocked_urls`. Không còn đường chạy khác nhau giữa entry point | `test_config_loads_without_blocklist`, `test_crawl_runs_without_blocklist_file`, `test_dashboard_opens_without_approval_flag` |
| P1 robots trả trang lỗi | Robots có content-type HTML/JSON, rỗng hoặc mở đầu `<`, `{`, `[` coi như không đọc được; bỏ nguồn trước khi gọi bài | `test_error_page_as_robots_stops_source` |
| P1 host nội bộ | Chuẩn hóa IP viết tắt/hex/octal/số nguyên bằng `inet_aton`; transport thật kiểm tra địa chỉ DNS trước khi mở socket | `test_non_public_host_blocked`, `test_hostname_resolving_to_private_address_is_refused` |
| P2 feed HTML "Access denied" | Response không phải RSS/Atom là feed lỗi (`SourceError`), không phải feed rỗng | `test_html_error_page_is_a_failed_feed_not_an_empty_one` |
| P2 ngày đăng | Lấy ngày từ meta `article:published_time`, JSON-LD; ghi `date_source`; ngày tương lai gắn `date_flag` | `test_page_metadata_fills_missing_feed_date`, `test_old_page_date_rejects_article_after_fetch`, `test_future_feed_date_is_kept_and_flagged` |
| P2 lỗi thoát làm run treo | Lỗi trích xuất cô lập theo bài; nguồn lỗi làm run `partial`; lỗi DB làm run `failed`; run `running` cũ đóng thành `interrupted` | `test_extractor_error_on_one_article_does_not_end_the_run`, `test_crashing_source_marks_run_partial_and_others_still_collect`, `test_database_error_marks_run_failed` |
| P2 độ phủ nguồn | Thêm connector `sitemap`, phân trang `web_list`, Bing News RSS (`unwrap_param`); 48 nguồn bật trên 3 luồng | `test_sitemap_*`, `test_search_feed_links_are_unwrapped_to_the_article`, `test_list_pages_are_followed_up_to_max_pages` |
| Khóa chỉ trong một tiến trình | Bảng `job_locks` dùng chung cho CLI, scheduler, dashboard; khóa quá hạn được lấy lại | `test_lock_held_elsewhere_blocks_poll_and_interrupted_runs_are_closed`, `test_scheduled_poll_lock_blocks_dashboard_collection` |
| Chưa lưu link bị loại | Frontier `crawl_urls`: mỗi link một dòng với trạng thái, lý do, ngày, số lần thử; không lưu toàn văn | `test_rerun_skips_finished_links`, `test_budget_leftovers_are_fetched_by_later_polls` |

Thay đổi thêm để thu thập liên tục và nhiều dữ liệu:

- Nguồn chạy song song (`max_workers: 16`); khoảng cách 2 giây/domain giữ qua mọi worker, robots
  đọc một lần mỗi origin (`test_rate_limit_holds_across_worker_threads`,
  `test_robots_read_once_per_origin_by_parallel_sources`).
- Thu thập 2 giờ/lần (`schedule`, `crawl-loop`); job tuần chỉ còn `process` và `report`.
- Ngân sách 200 bài/nguồn/lượt; link vượt ngân sách và lỗi tạm (dưới 3 lần) được lấy lại từ frontier.
- Thu rộng `discovery_filter: none`; news sitemap cả trang và PR TIMES ghi đè `scope_hints`.
- 403, 429 hết lượt hoặc robots không đọc được của một nhà xuất bản trong kết quả Bing chỉ dừng nhà
  xuất bản đó; trên host của chính nguồn vẫn dừng cả nguồn
  (`test_publisher_403_in_search_results_stops_only_that_publisher`).
- Sheet 2 đếm link duy nhất trong 7 ngày từ frontier (`test_sheet_two_counts_unique_links_across_polls`).

Nguồn dò ngày 05/11/2026 nhưng không thêm: Google News RSS (robots chặn `/rss/search`), CBNData và
36kr (robots không đọc được), MobiHealthNews (403), NHK news sitemap (401), FemTech Insider (feed rỗng),
Healio (robots chặn), Medical News Today RSS (404), udn 健康 (feed không có tiêu đề/ngày), Bing zh-CN
(chuyển về trang chủ). Korea Herald đang bật nhưng robots trả 403 nên bị bỏ qua mỗi lượt.

### Một lượt thu thập thật sau khi sửa

Chạy `python -m bc02.cli crawl` ngày 05/11/2026 trên DB riêng `sqlite:///data/crawl_smoke_test_20261105.db`,
48 nguồn, code trước bản sửa phạm vi dừng theo nhà xuất bản Bing. Không gọi LLM, không gửi email.

| Chỉ số | Lượt 04/11 (23 nguồn) | Lượt 05/11 (48 nguồn) |
| --- | --- | --- |
| Thời gian | Không ghi | 18 phút 27 giây |
| Link mới phát hiện | 4.006 | 9.301 |
| Bài tải | 3 | 1.555 |
| Bài thô mới lưu | 2 | 1.200 |
| Link để lượt sau (`budget`) | Không có cơ chế | 756 |

| Luồng | Nguồn | Link | Lưu | Quá cũ | Ngoài chủ đề | Quá ngắn | Lỗi | Để lượt sau |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `newsletter_website` | 30 | 4.452 | 1.104 | 2.673 | 200 | 4 | 5 | 466 |
| `web_crawl` | 13 | 4.679 | 71 | 277 | 3.882 | 180 | 9 | 260 |
| `search_engine` | 5 | 170 | 25 | 97 | 0 | 12 | 6 | 30 |

- Bộ lọc offline trên 1.200 bài: 18 `candidate`, 38 `review`, 1.144 `excluded`. Gợi ý scope từ
  từ khóa: 54 bài `cham_soc_sau_sinh`, 20 bài `o_cu`. Đây là số theo từ khóa, chưa có nhãn người.
- Ngày đăng: 1.030 từ feed, 169 từ meta HTML, 1 từ news sitemap; không bài nào thiếu ngày.
- `web_crawl` còn ít bài: news sitemap lọc theo tiêu đề loại 3.882 link; 180 bài quá ngắn, chủ yếu
  cần kiểm tra trích xuất iiMedia/MarryBaby. Chưa xác định nguyên nhân từng trang.
- 403 trên bài làm dừng Fierce Healthcare, SCMP, ParentData và Tâm Anh trong lượt này (đúng quy tắc).
  Lượt này cũng cho thấy lỗi robots/429 của một nhà xuất bản làm dừng cả nguồn Bing; đã sửa sau đó
  và có test, chưa chạy lại thật.
- Chưa kiểm chứng: lượt thứ hai trên dữ liệu thật (frontier, retry), PostgreSQL, chạy nhiều ngày,
  xử lý AI và publish gate trên kho mới.
