---
version: alpha
name: BC02 Market Trends
description: Giao diện BC02 dùng bố cục, màu slate và kiểu chữ Inter của Shadcn Admin.
colors:
  background: '#FFFFFF'
  surface: '#FFFFFF'
  text: '#020618'
  heading: '#020618'
  text-muted: '#62748E'
  border: '#E2E8F0'
  primary: '#0F172B'
  primary-hover: '#1D293D'
  primary-soft: '#F1F5F9'
  primary-foreground: '#F8FAFC'
  surface-inverse: '#0F172B'
  text-inverse: '#F8FAFC'
  accent: '#62748E'
  accent-soft: '#F1F5F9'
  focus: '#62748E'
  control-border: '#62748E'
  success: '#215B40'
  success-soft: '#E6F4EC'
  warning: '#694314'
  warning-soft: '#FFF1D7'
  error: '#982D37'
  error-soft: '#FCECEF'
  info: '#204E70'
  info-soft: '#EBF4FA'
  card: '#FFFFFF'
typography:
  h1:
    fontFamily: '"Inter", ui-sans-serif, system-ui, sans-serif'
    fontSize: 24px
    fontWeight: 700
    lineHeight: 1.333333
    letterSpacing: -0.025em
  body-lg:
    fontFamily: '"Inter", ui-sans-serif, system-ui, sans-serif'
    fontSize: 16px
    fontWeight: 400
    lineHeight: 1.5
  h2:
    fontFamily: '"Inter", ui-sans-serif, system-ui, sans-serif'
    fontSize: 18px
    fontWeight: 600
    lineHeight: 1.333333
    letterSpacing: -0.015em
  body:
    fontFamily: '"Inter", ui-sans-serif, system-ui, sans-serif'
    fontSize: 14px
    fontWeight: 400
    lineHeight: 1.428571
  overline:
    fontFamily: '"Inter", ui-sans-serif, system-ui, sans-serif'
    fontSize: 12px
    fontWeight: 500
    lineHeight: 1.5
  label:
    fontFamily: '"Inter", ui-sans-serif, system-ui, sans-serif'
    fontSize: 14px
    fontWeight: 500
    lineHeight: 1.428571
  button:
    fontFamily: '"Inter", ui-sans-serif, system-ui, sans-serif'
    fontSize: 14px
    fontWeight: 500
    lineHeight: 1.428571
  metric:
    fontFamily: '"Inter", ui-sans-serif, system-ui, sans-serif'
    fontSize: 24px
    fontWeight: 700
    lineHeight: 1.333333
    letterSpacing: -0.02em
  caption:
    fontFamily: '"Inter", ui-sans-serif, system-ui, sans-serif'
    fontSize: 12px
    fontWeight: 400
    lineHeight: 1.333333
rounded:
  sm: 6px
  control: 8px
  panel: 14px
  composer: 24px
  menu: 10px
spacing:
  '1': 4px
  '2': 8px
  '3': 12px
  '4': 16px
  '5': 20px
  '6': 24px
  '8': 32px
  '12': 48px
  '16': 64px
components:
  button-primary:
    backgroundColor: '{colors.primary}'
    textColor: '{colors.primary-foreground}'
    typography: '{typography.button}'
    rounded: '{rounded.control}'
    padding: 8px 16px
    height: 36px
  card:
    backgroundColor: '{colors.card}'
    rounded: '{rounded.panel}'
    padding: 24px
  input:
    backgroundColor: '{colors.surface}'
    textColor: '{colors.text}'
    typography: '{typography.label}'
    rounded: '{rounded.control}'
    padding: 8px 12px
    height: 36px
  navigation:
    backgroundColor: '{colors.surface}'
    height: 32px
---

# Hệ thiết kế BC02 Market Trends

## Tổng quan

Workspace mặc định chạy bố cục trong artifact **BC02 Tổng quan mới** được duyệt
ngày 20/11/2026. Thanh bên bám viewport, rộng 252 px ở 1440 px và 272 px từ
1600 px. Tiêu đề dùng Inter 30 px/800 với dải màu 56 × 4 px bên dưới. Bảng
Số liệu chủ lực và Nhận định kỳ bo góc 20 px, còn panel nội dung bo 18 px. Cụm
chỉ số đặt thẻ chủ đề nổi bật bên trái và các số liệu phụ theo lưới bên phải.
Các khung này dùng markup và CSS của artifact, được đóng gói trong Streamlit
Components. [Mockup đã duyệt](https://claude.ai/artifact/NT2Tmm57tk5fU29DBVUb2V)

Workspace mặc định dùng giao diện Sáng. Bộ chọn Tuần áp dụng cho
Tổng quan, Xu hướng, Thị trường, Của tôi và Báo cáo. Các bảng, biểu đồ, nhận
định và liên kết nguồn lấy từ snapshot đã xuất bản. Nút mở hồ sơ, gửi câu hỏi,
tải báo cáo hoặc vận hành mở luồng Streamlit tương ứng ngay trong workspace.
Thanh bên khi đó cố định theo viewport. Nội dung Streamlit nằm dưới tiêu đề trang,
lùi vào bằng bề rộng thanh bên (`--aw-side`, mặc định `--aw-side-default`
252 px) và rộng tối đa `--aw-main-width` 1480 px. Trang Hỏi đáp đặt ô nhập ở
chân khung hội thoại và cuộn lời thoại trong khung.
Lớp `.aw-mode` được phát trước mọi nội dung để ẩn thanh bên và đầu trang
Streamlit ngay từ khung hình đầu. Trạng thái **Đang tải dữ liệu…** nằm trong vùng
nội dung cho đến khi trình duyệt vẽ xong workspace. Khi chuyển trang qua máy chủ,
nội dung hiện tại vẫn hiển thị cùng chỉ báo ở góc dưới. Workspace chọn trang đích
trước khi đọc dữ liệu cho lượt chuyển trang. Chỉ báo tự tắt khi trang mới sẵn
sàng. Lỗi đọc dữ liệu hiển thị thông báo trong vùng nội dung.
Workspace nạp tin đã xuất bản khi mở và dùng lại snapshot khi người dùng đổi bộ lọc.
Mỗi lần chạy qua máy chủ, dashboard kiểm tra phiên bản xuất bản, bản dịch và nhận định tuần
để làm mới dữ liệu đọc khi có thay đổi. Thống kê vận hành có bộ nhớ đệm riêng 30 giây.
Trình duyệt giữ bản đã nhận trong bộ nhớ của workspace. Các lượt chạy sau chỉ gửi lại
phần tin khi nội dung xuất bản thay đổi hoặc khi trình duyệt cần khôi phục bản đã mất.
Các lựa chọn lọc đã áp dụng được giữ khi qua Hỏi đáp rồi quay về cùng hồ sơ.
Tin & nguồn cho phép chọn nhiều scope, chủ đề, quốc gia, luồng, chiều và mức bằng chứng.
Tin khớp một giá trị trong mỗi nhóm đang lọc và phải khớp mọi nhóm. Khoảng tuần tính cả hai đầu.
Tin & nguồn áp dụng nhóm điều kiện bằng nút **Áp dụng bộ lọc** hoặc Enter trong ô tìm kiếm.
Thị trường lọc ngay khi chọn tuần, chiều, loại số liệu hoặc bấm ô **Quốc gia × loại số liệu**.
Tìm kiếm ở Thị trường cập nhật riêng bảng số liệu khi nhập. Hai trang dùng dữ liệu đã nạp.
Đổi tuần ở Tổng quan, Xu hướng và Của tôi, đổi scope ở biểu đồ hoặc bật tắt scope và luồng
ở Luồng thông tin đều cập nhật ngay. Luồng thông tin cho phép bật nhiều giá trị trong mỗi nhóm.
Báo cáo dùng chung một bộ chọn kỳ cho bản tóm tắt và phần tải Excel. Đổi kỳ cập nhật ngay
trên máy chủ. Kỳ hiện hành dùng các snapshot hiện hành của từng scope.
Kho bài đã cào và Cập nhật của tôi cập nhật kết quả khi đổi điều kiện.
Phạm vi Hỏi đáp áp dụng cho câu hỏi tiếp theo ngay khi thay đổi.
Bố cục Streamlit gốc giữ nút xác nhận ở Danh sách tin.
Kỳ có tin đã xuất bản và chưa có nhận định hiển thị thông báo trong panel
Nhận định kỳ, cùng với các số liệu và tin của kỳ đó.
Vận hành hệ thống chia mỗi mục quản trị thành một tab riêng (Vận hành, Thu thập dữ liệu,
Kho bài đã cào, Xử lý AI, Kiểm tra xuất bản, Giới thiệu) với tiêu đề `.aw-section-head` (18 px)
trong từng tab.
Trang Tôi hiển thị tên người dùng hiện tại ở tiêu đề trang, thanh đường dẫn và thẻ tài khoản
dưới thanh bên (ưu tiên tên hiển thị, sau đó là họ tên và tên đăng nhập). Tab Cập nhật dùng bố cục
Bento Pulse theo luồng 3 bước: khối hero cá nhân có 4 chỉ số (Mới chưa xem, Đang theo dõi,
Khớp hồ sơ, Phạm vi dữ liệu) và dải trạng thái 4 scope; thanh 3 bước `upd-flow`; panel
"Bạn đang theo dõi" (chủ đề và thực thể kèm số tin mới, nút chọn mở thẳng tab tương ứng
trong Tôi → Hồ sơ); bộ chuyển chế độ xem (Chủ đề theo dõi, Thực thể theo dõi, Tất cả chủ
đề, Điều đáng chú ý) cùng bộ lọc gọn và nút Ẩn tóm tắt; danh sách tin 1 cột đồng bộ Tổng
quan và Tin & nguồn (số liệu nổi bật bên trái, tiêu đề + metadata + tóm tắt 2 dòng ở giữa,
điểm số cùng thanh `.upd-sbar` bên phải). Bấm Xem diễn biến mở thẻ chi tiết có bảng số liệu
trích từ tin, nguồn, hành động hỏi đáp / lưu nháp và dòng thời gian ngay trong Tôi kèm nút
Quay lại danh sách cập nhật và nút riêng để mở hồ sơ chủ đề đầy đủ.
Riêng nội dung trang Tôi dùng `.st-key-my-workspace`. Bốn mục điều hướng có độ rộng
bằng nhau, xếp thành lưới 2 × 2 ở màn hình hẹp. Mục đang chọn có nền xanh ngọc.
Nút Quản lý hồ sơ nằm trên khối Cập nhật. Các nút của mỗi câu hỏi nằm chung một
hàng dưới nội dung. Trong Thông tin cá nhân, nút Lưu thông tin nằm ở chân biểu mẫu.
Đăng xuất nằm trong thẻ Phiên đăng nhập, cạnh biểu mẫu trên desktop. Thẻ Giao diện
nằm dưới Phiên đăng nhập, có các chế độ Sáng, Tự động và Tối. Chế độ đã chọn áp dụng
ngay trong phiên, kể cả khi chuyển trang. Thẻ Dữ liệu hồ sơ nằm dưới Giao diện.
Trang Trợ lý đóng khung thành một workspace gồm thanh trạng thái phía trên (hồ sơ đang dùng,
phạm vi tra cứu, nút Cuộc trò chuyện mới và bật/tắt Phạm vi & Tùy chọn), màn hình chào có trạng
thái chỉ mục và lưới gợi ý 2×2, trích dẫn nguồn dạng pill và ngăn tùy chọn bên phải chia 3 nhóm.

Bố cục `?layout=native` dùng khung Inset của Shadcn Admin với lề 8px,
góc 14px và bóng nhẹ. Thanh đầu trang cao 64px, có nút điều khiển thanh bên
28px và ô tìm trang. Mục Tổng quan kỳ đặt hàng KPI trước biểu đồ và tin nổi bật.
Đo Dashboard, Tasks và thanh bên trên Chrome ở 1440px và 390px ngày 19/11/2026.
Mã nguồn MIT được đối chiếu ở commit `e16c87f`. [Demo Shadcn Admin](https://shadcn-admin.netlify.app/),
[mã nguồn tham chiếu](https://github.com/satnaing/shadcn-admin/tree/e16c87f).

Thanh bên desktop rộng 256px khi mở. Dải icon chiếm 64px ở Inset và Floating,
48px ở Sidebar. Hàng menu cao 32px và cách nhau 4px. **Bố cục** mở ngăn bên phải
để chọn Inset, Floating hoặc Sidebar và chọn cách hiển thị Mặc định, Thu gọn hoặc
Toàn màn hình. Lựa chọn được giữ trong phiên. `Ctrl+B` đổi chế độ thanh bên,
`Ctrl+K` mở **Tìm trang**. Các chuyển đổi bố cục giữ trang đang mở.

Thiết kế trước đó dùng bảng màu Burgundy và Champagne Gold, tiếp nối khảo sát
Edufun ngày 06/11/2026. [Bản so sánh lịch sử](design-system/comparison.html).

## Màu sắc

- `background` và `surface` dùng trắng ở chế độ sáng. `card` tách mặt panel khỏi
  nền chính của chế độ tối.
- `primary` là slate đậm cho hành động chính và biểu đồ đơn chuỗi.
  `primary-soft` là nền cho tab, hover và mục điều hướng đang chọn.
- `accent` là slate trung tính cho đường nhấn nhẹ. Dùng bảng màu theo chuỗi của
  Shadcn Admin cho biểu đồ nhiều chuỗi, kèm bảng số liệu đối chiếu.
- Giữ bốn cặp màu chữ và nền độc lập cho thành công, cảnh báo, lỗi và thông tin.
  Nhãn luôn viết rõ trạng thái. `focus` tạo viền bàn phím 2px, `control-border` phân định trường nhập,
  còn `border` dùng cho đường kẻ và viền trang trí.
- Chế độ tối dùng nền `#020618`. Tuỳ chọn sáng, tối và theo hệ thống nằm trong
  menu gốc của Streamlit. Streamlit, HTML và Altair đọc cùng nhóm token màu.

## Chữ và khoảng cách

Inter dùng trong điều hướng, bảng, biểu mẫu và biểu đồ, gồm subset tiếng Việt
đóng gói theo giấy phép SIL OFL. Tiêu đề trang và số KPI dùng 24px/700. Tab,
menu và control dùng 14px, caption dùng 12px. Số KPI dùng tabular numerals.

Dùng lưới 4px, lề ngang 16px, panel bo 14px, control bo 8px và viền 1px.
Thẻ KPI dùng padding 24px. Bảng tin giữ hàng 48px, bộ lọc phía trên và phân
trang phía dưới. Thứ tự, nhãn và dữ liệu trên thẻ theo nghiệp vụ BC02.

## Thành phần

| Thành phần | Quy ước |
| --- | --- |
| Thanh bên và tiêu đề trang | `render_sidebar` hiển thị từng trang dưới nhóm nghiệp vụ. Chế độ mở dùng radio gốc với icon bên trái. Dải thu gọn dùng nút icon và tooltip tên trang. `render_header` chứa nút đổi chế độ, tìm trang, bố cục và hành động của trang. |
| Đề mục và panel | Dùng `st.subheader` và `st.container(border=True, key="section-…")` cho nhóm nội dung. Mặt panel dùng token bề mặt. |
| KPI | `metric_cards` bố trí các `st.metric` có label và giá trị đọc được. Các trang dùng metric đơn kế thừa cùng style. |
| Trạng thái và thông báo | `badge_html` escape nhãn trước khi render. Dùng `empty_state` cho dữ liệu trống và các alert gốc cho thông tin, lỗi và hướng xử lý. |
| Bảng và bộ lọc | Danh sách tin dùng thanh tìm kiếm, sắp xếp, bộ lọc và người phản hồi phía trên bảng. Phân trang nằm phía dưới. Bảng dùng `st.dataframe` với lựa chọn một dòng và cuộn trong vùng dữ liệu. |
| Tin và phản hồi | Dòng đang chọn mở thẻ tin ngay dưới bảng. Thẻ dùng lại phần nguồn, mức liên quan, bằng chứng và các hành động phản hồi của Tổng quan kỳ. |
| Pipeline | `step_cards` dùng trạng thái text từ lượt gần nhất. Publish gate hiển thị kỳ đang dùng, lý do bị giữ và bảng điều kiện. Xử lý AI chạy đồng bộ và dùng chỉ báo tải gốc. |
| Biểu đồ | `scope_chart` đặt cột số tin theo scope bên trái danh sách xếp hạng. Các biểu đồ đọc token qua `design_color`. Đường xu hướng có nét phân biệt và điểm theo kỳ, kèm bảng chi tiết. |
| Hình trong Hỏi đáp | Mỗi hình có thẻ viền riêng, tiêu đề, số nguồn và ghi chú. Bộ chọn dạng hình giữ dữ liệu khi đổi giữa bảng, cột hoặc đường tương thích. Bảng số liệu mở ngay trong thẻ. Sơ đồ nguồn sắp theo ngày đăng và có tên truy cập. |
| Báo cáo | Panel kỳ, KPI và nút tải dùng snapshot đã xuất bản. Trạng thái giao định kỳ đọc ledger và ghi rõ tuần, kênh và quan hệ với snapshot xem trước. |
| Workspace chủ đề | Thẻ thay đổi và mốc tin dùng chung viền, panel và metadata dạng chữ. Luồng thông tin và Số liệu thị trường tiếp tục cung cấp bảng dữ liệu và liên kết đối chiếu. |
| Đề xuất theo dõi trong Trợ lý | Nút Streamlit mặc định nằm ngay dưới câu trả lời, mỗi nút một hành động có nhãn chữ; sau khi lưu, thông báo kết quả thay nút. Nguồn ngoài bài đang đọc ghi "Ngoài bài đang đọc" ở dòng chú thích của nguồn. |
| Trợ lý và Tôi | Trợ lý có một ô nhập với nút gửi dạng biểu tượng. Nguồn và số liệu đối chiếu mở bên dưới từng câu trả lời. Tùy chọn của hội thoại nằm bên phải. Mục Tôi dưới Báo cáo gồm Cập nhật, Câu hỏi, Hồ sơ và Thông tin cá nhân. Thanh bên hiển thị tên người dùng. |
| Trang giới thiệu | Nền giấy kem có hạt, viền mực và bóng đổ lệch theo tranh màu bột. Bốn thẻ chủ đề dẫn vào khu mô phỏng tính năng. Phần dữ liệu mô tả bốn luồng thu thập và điều kiện xuất bản. Phần Trợ lý có câu hỏi mẫu, hội thoại minh họa và liên kết đăng nhập vào Hỏi đáp. |
| Đăng nhập | Panel hai cột dùng nền giấy và viền mực. Bìa hồ sơ, kính lúp và giấy ghi chú chuyển động ở bên trái. Form có tiêu đề serif và nút quay về trang giới thiệu. Dưới 760 px, panel xếp dọc. |
| Hồ sơ | Mục Thông tin cá nhân hiển thị tài khoản hiện tại, biểu mẫu tên, nút Đăng xuất và thao tác xóa dữ liệu có xác nhận. Đổi tài khoản từ màn hình Đăng nhập. Các tab Mối quan tâm, Chủ đề và Thực thể dùng thành phần Streamlit. |
| Bản tổng hợp | Trình sửa bản nháp dùng panel và các expander gốc. |

## Responsive và khả năng tiếp cận

Ở viewport dưới 768px, nút Streamlit mở ngăn điều hướng rộng tối đa 288px, có
icon và tên đầy đủ. Thanh đầu trang rút bớt các lối tắt. Tùy chọn bố cục desktop
được giữ khi đổi kích thước cửa sổ.
Lưới thẻ và KPI tự tính số cột
theo chiều rộng nội dung, dựa trên chiều rộng tối thiểu của thẻ. Phạm vi nghiệm thu
giao diện gồm desktop, laptop và tablet.
Nút nghiệp vụ và trạng thái có nhãn chữ. Các bảng cuộn độc lập với trang. Biểu đồ
có nhãn, số trực tiếp hoặc bảng dữ liệu tương ứng. Focus dùng viền đậm. CSS tôn trọng
`prefers-reduced-motion` cho các hiệu ứng tải. Các grid và widget do Streamlit
quản lý vẫn chịu giới hạn của phiên bản framework đang cài.

## Mở rộng và đối chiếu

- Cập nhật role ở [roles.json](design-system/roles.json) và đối chiếu các bản xuất
  [tokens.css](design-system/tokens.css), [theme.css](design-system/theme.css),
  [design.tokens.json](design-system/design.tokens.json) và theme gốc trong
  [.streamlit/config.toml](.streamlit/config.toml). Các breakpoint CSS phải đồng bộ với token.
- Dùng [dashboard.css](design-system/dashboard.css) cho công thức thành phần. Ưu tiên
  widget gốc hoặc lớp từ `key` của container. Khi cần định kiểu cấu trúc Streamlit,
  kiểm tra lại bằng trình duyệt sau mỗi lần nâng phiên bản.
- So bố cục workspace với artifact ở các chiều rộng 1440 px và 390 px. Màu nền,
  kiểu điều hướng, khoảng cách và hình học của biểu đồ thuộc
  [CSS của workspace](design-system/artifact-workspace.css).
- Mở [preview.html](design-system/preview.html) để đối chiếu các thành phần. Các số
  và nội dung tại preview là mẫu kiểm tra kiểu hiển thị. Ảnh chụp từ ứng dụng
  được kiểm tra riêng bằng DB test và client giả.
- Gói wheel chứa CSS, font và logo của workspace. Logo Market Trends được người dùng
  duyệt ngày 20/11/2026: `brand-mark.svg` là biểu tượng 64×64 (sidebar nhúng trực tiếp
  để nét xu hướng theo `--logo-ink`, mặc định `--ui-heading`), `logo.svg` là bản đầy đủ
  320×64 có chữ. Màu thương hiệu: hồng #F43F5E → đào #FDA481 (chăm sóc), mực #0F172A →
  xanh ngọc #0D9488 (dữ liệu).
  Biểu tượng trợ lý (`assistant-mark.svg`, bản đầy đủ `assistant-logo.svg`, người dùng cung cấp
  ngày 20/11/2026) dùng cho trang Hỏi đáp. Ba cột chuyển động ở lời chào, lúc
  tra cứu và khi hiện dần câu trả lời đã kiểm chứng. Thẻ trả lời hoàn chỉnh dùng
  biểu tượng tĩnh. Khi chọn giảm chuyển động, câu trả lời hiện đầy đủ sau khi hoàn tất.

Trang giới thiệu và đăng nhập dùng nhóm token `--entry-*` trong `tokens.css`.
Tiêu đề serif dùng Noto Serif 700, có cả nét đứng và nghiêng với bộ ký tự Latin
và tiếng Việt. Các tệp WOFF2 đóng gói cùng ứng dụng theo giấy phép OFL.
Tiêu đề, mô tả và nút mở vào lần lượt. Sau nhịp xuất hiện, bảng kẹp lơ lửng,
kính lúp quét ngang, giấy ghi chú chao nhẹ và em bé đung đưa. Mỗi hình chạy
một lượt ngắn rồi trở về vị trí ban đầu. Trên trình duyệt hỗ trợ
`animation-timeline: view()`, hình chủ đề và bìa hồ sơ nghiêng nhẹ theo cuộn,
các dòng trích dẫn và bảng minh họa mở từ trái sang phải. Hình nhích nhẹ khi rê
chuột. Thiết lập giảm chuyển động hiển thị ngay trạng thái hoàn chỉnh.
Tám element WebP nền trong suốt đóng gói trong
[`entry-media`](design-system/entry-media) và được nhúng từ tệp cục bộ.
Mở [trang xem trước](design-system/preview.html) để đối chiếu nhóm màu với palette dashboard.

Bố cục tham khảo khối màu và tranh của Headspace, lưới bài dẫn bằng hình của
The Pudding và cách mô phỏng tính năng của Notion. [Headspace](https://www.headspace.com/)
· [The Pudding](https://pudding.cool/) · [Notion Product](https://www.notion.com/product)
