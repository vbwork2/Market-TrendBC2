# Thu thập nguồn cần render JavaScript (Playwright)

> Bản ngày 04/11/2026. Tách từ `design.md`. Quy tắc thu thập trong `AGENTS.md` áp dụng nguyên vẹn; tài liệu này không nới quy tắc nào.

## Cách hoạt động

Một số website ở cữ và trang tag của báo chỉ hiện danh sách bài sau khi chạy JavaScript. Với các nguồn này, `RenderedWebListConnector` (`src/bc02/connectors/browser.py`) mở trang bằng Chromium headless rồi đọc link và văn bản từ DOM đã render. Phần lọc link, trích xuất và lưu kho dùng lại đúng luồng của `web_list`.

Trình duyệt không tự gọi mạng. Mọi yêu cầu bị chặn lại và `RoutePolicy` quyết định từng yêu cầu:

| Yêu cầu | Xử lý |
| --- | --- |
| Trang chính | Tải qua `PolicyClient`: host public gồm cả redirect, robots.txt, 1 yêu cầu/2 giây/domain, 403 dừng nguồn, 429 chờ `Retry-After`. Bị từ chối thì không render và ghi lỗi nguồn |
| Script, XHR, fetch cùng host nguồn (`allowed_hosts`) | Tải qua `PolicyClient`; script chấp nhận kiểu `javascript`, còn lại chỉ văn bản |
| Ảnh, CSS, font, media, iframe, host ngoài nguồn, vượt `max_requests_per_page` | Hủy, không gửi |
| WebSocket | Không kết nối tới server |

Mỗi trang dùng một context mới, không cookie đăng nhập, không tải file, chặn service worker. Tham số nằm ở `browser` trong `config/pipeline.yaml`. Playwright là phụ thuộc tùy chọn (`make browser-setup`, Docker build với `INSTALL_BROWSER=true`); thiếu Playwright thì nguồn `render_js` bị bỏ qua với lỗi `Playwright not installed`, các nguồn khác vẫn chạy.

Giới hạn tốc độ áp dụng cho cả script nên một trang cần khoảng 2 giây cho mỗi yêu cầu; 20 bài mỗi nguồn có thể mất vài phút đến hàng chục phút. Chi phí thời gian này được đo trong E1.

## Cài đặt

| Môi trường | Lệnh |
| --- | --- |
| Máy local | `make browser-setup`: cài extra `browser` (`playwright>=1.48,<2`) và Chromium |
| Docker | `docker compose build --build-arg INSTALL_BROWSER=true`; mặc định image không có trình duyệt |

## Khai báo nguồn

Chỉ thêm nguồn khi người dùng đã xác nhận (`AGENTS.md`). Cấu hình `render_js: true` chỉ hợp lệ với `connector: web_list`; `make config` báo lỗi nếu dùng với loại khác.

```yaml
  - id: example_vendor
    name: Tên nguồn
    connector: web_list
    group: o_cu_vendors
    stream: web_crawl
    url: https://example.com/tin-tuc
    allowed_hosts: [example.com, cdn.example.com]   # mọi host chứa script dựng trang
    languages: [vi]
    region: VN
    tier: C
    render_js: true
    enabled: true
```

Trước khi bật, kiểm tra hai điều:

1. Các host cần thiết để dựng danh sách và lấy bài phải có robots.txt đọc được và cho phép
   đường dẫn cần tải. Request script không đáp ứng bị bỏ qua; nếu vì vậy không dựng được
   danh sách thì nguồn không đủ điều kiện sử dụng. HTTP 403 dừng nguồn theo policy;
   không đồng nhất mọi lỗi robots ở script với trạng thái dừng nguồn trong code.
2. Danh sách bài thật sự cần JavaScript. Nếu HTML tĩnh đã có link bài thì dùng `web_list` thường cho nhanh hơn.

## Tham số

Nằm trong `browser` của `config/pipeline.yaml`. Đây là giả định ban đầu, đo lại ở E1/E2.

| Tham số | Giá trị | Ý nghĩa |
| --- | --- | --- |
| `navigation_timeout_seconds` | 120 | Thời gian tối đa tải trang, tính cả chờ giới hạn tốc độ |
| `settle_timeout_seconds` | 10 | Thời gian chờ mạng yên sau khi trang tải xong |
| `max_requests_per_page` | 25 | Số yêu cầu tối đa mỗi trang, gồm trang chính |

## Kiểm chứng

| Phần | Kết quả ngày 04/11/2026 |
| --- | --- |
| Test offline (`tests/test_browser.py`) | Đạt: robots, IP nội bộ (cả IP viết tắt), 403 ở script dừng nguồn, chặn ảnh/CSS/host ngoài nguồn, giới hạn yêu cầu, bỏ qua khi thiếu Playwright, cấu hình sai |
| Chromium thật, không gọi mạng | Đạt: script chạy, link render đúng tiếng Việt, ảnh bị chặn. Đã sửa lỗi Chromium giải mã sai tiếng Việt khi server không khai báo charset |
| Nguồn thật: The Star tag `confinement` | Trang chính render được nhưng 0 link bài. Script dựng danh sách nằm ở `cdn.thestar.com.my`, host này không có robots.txt đọc được nên bị bỏ qua. Nguồn đã tắt, không nới quy tắc |

Chưa có nguồn `render_js` nào đang bật và chưa đo thời gian chạy trên nguồn thật.
