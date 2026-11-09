# Quyết định còn mở

> **Decision-history register (review 09/11/2026).** Các ghi nhận về người dùng duyệt nguồn/demo và các giá trị khởi tạo không đồng nghĩa với quyết định chính thức của BO/DPO. Đối chiếu [BRD traceability](requirements_traceability.md) và [documentation map](README.md). Không tự đổi D1–D6; mọi quyết định mới phải có owner, ngày, phạm vi, bằng chứng và trạng thái phê duyệt.

Cập nhật ngày 02/11/2026. Code làm theo cột "Cách MVP đang làm" cho đến khi có quyết định khác.

## Chốt phạm vi MVP ngày 09/11/2026

- **Đã được người dùng xác nhận trong cuộc trao đổi ngày 09/11/2026:** MVP có đúng **hai chủ đề/scope**: `o_cu` (Ở cữ) và `cham_soc_sau_sinh` (Chăm sóc sau sinh).
- **Dashboard nội bộ Streamlit là đầu ra bắt buộc của MVP**, bổ sung bên cạnh **Excel 2 sheet và email hằng tuần** theo FR-07. Cả hai dùng chung các kỳ dữ liệu đã qua publish gate.
- Đây là quyết định chốt **phạm vi/đầu ra MVP của dự án**; không tự suy diễn thành duyệt các nguồn, nhà cung cấp, thay công thức ranking hoặc gửi SMTP. Các thủ tục BO/DPO riêng (nếu có) vẫn được theo dõi.
- BRD gốc vẫn có pilot một chủ đề và Excel/email (đối chiếu trong `requirements_traceability.md`); không sửa BRD để che giấu thay đổi đã chốt cho MVP.

## Demo chạy thật ngày 03/11/2026

- Người dùng yêu cầu bỏ điều kiện email liên hệ. `CONTACT_EMAIL` là tùy chọn;
  User-Agent luôn có tên BC02. Đã cập nhật quy định tương ứng trong `AGENTS.md`.
- Người dùng yêu cầu demo không dùng mock, chức năng đã có phải chạy thật và hiện dữ liệu đã lấy.
- Người dùng xác nhận duyệt `config/blocklist.txt` hiện tại (chưa có domain bị chặn) và toàn bộ
  11 nguồn đang bật trong `config/sources.yaml`, cho phép chạy thu thập thật. Không bật thêm nguồn.
  Đây là xác nhận của người dùng trong phiên làm việc, không phải bằng chứng rà soát riêng từ DPO/VinSOC.
- Dashboard không tự nạp fixture, không đọc kỳ fixture; `DEMO_MODE` cũ không còn đổi hành vi này.
  Job tuần thiếu phê duyệt thì bỏ qua, không tạo dữ liệu mẫu. Fixture chỉ dành cho lệnh kiểm thử tường minh.
- Theo yêu cầu hiển thị dữ liệu đã lấy, trang Luồng E2E cho xem metadata bài chưa xuất bản:
  tiêu đề, link, nguồn, ngày, ngôn ngữ, scope gợi ý và trạng thái xử lý. Không hiện toàn văn;
  không coi metadata là tóm tắt đã kiểm chứng. Các trang báo cáo, Excel và email vẫn qua publish gate.
- Thu thập và xử lý AI là hai thao tác thật riêng biệt. AI cần OpenAI đã cấu hình đầy đủ và
  BGE-M3 tự host; thiếu cấu hình thì khóa thao tác, không thay bằng client giả.
- Người dùng yêu cầu lệnh CMD và bổ sung cách gọi OpenAI thật. Đã thêm `run.cmd`,
  CLI tự đọc `.env` và `openai-check` gọi một request JSON thật, không phụ thuộc BGE-M3/DB.
  Model mẫu `gpt-5.4-mini`, đơn giá chuẩn 0,75/4,50 USD mỗi triệu input/output token,
  đối chiếu [OpenAI Docs](https://developers.openai.com/api/docs/models/gpt-5.4-mini)
  ngày 03/11/2026. Đây là cấu hình khởi động, chưa có đo chất lượng bằng nhãn người.
- Chưa gửi SMTP thật; danh sách nhận và lần gửi đầu vẫn chờ xác nhận. Chưa đổi ngưỡng
  publish gate, công thức xếp hạng, scope hoặc nguồn đang bật.

## Cập nhật web app ngày 03/11/2026

- Người dùng yêu cầu chuyển bản demo thành web app có chức năng E2E và cải thiện UI/UX.
  Dashboard giữ Streamlit, hai scope và các quy tắc publish hiện có.
- Theo yêu cầu tách chức năng, Thu thập dữ liệu, Xử lý AI và Kiểm tra xuất bản có
  trang riêng. E2E chỉ điều phối chạy toàn bộ, có lối mở từng chức năng; chuyển trang
  không kích hoạt thu thập/xử lý. Không đổi đầu ra hoặc điều kiện publish.
- Thêm thao tác dashboard chạy liên tiếp thu thập → AI → gate → chuẩn bị báo cáo;
  dùng chung khóa trong tiến trình với các thao tác riêng. Không tự gọi dữ liệu mẫu.
- Thêm trang tải Excel hai sheet và email xem trước không người nhận từ kỳ hiện hành
  đã xuất bản. Preview không gửi SMTP, không tạo `ReportDelivery` và không chiếm quota tuần.
- Thêm `compose.embedding.yml` tùy chọn để chạy BGE-M3 local bằng image TEI CPU chính thức,
  kèm lệnh/nút kiểm tra endpoint. Chưa tải model, chưa đo hiệu năng trên máy người dùng.
  Không đổi provider embedding, trọng số, ngưỡng gate hay nguồn đã bật.

## MVP khác BRD

| # | BRD | Cách MVP đang làm | Người chốt |
| --- | --- | --- | --- |
| 1 | Đầu ra là Excel qua email. Dashboard để giai đoạn sau. | **Chốt MVP 09/11/2026:** Excel 2 sheet qua email (FR-07) **và** dashboard Streamlit, cùng đọc dữ liệu đã qua publish gate. Khác BRD nhưng là output bắt buộc của MVP | BO / project user (confirmed scope) |
| 2 | Pilot chỉ có chủ đề ở cữ. | **Chốt MVP 09/11/2026:** chạy đúng 2 scope `o_cu` (Ở cữ) và `cham_soc_sau_sinh` (Chăm sóc sau sinh) | BO / project user (confirmed scope) |
| 3 | Thu thập theo 4 luồng. | Làm 3 luồng. Luồng mạng xã hội chỉ có đoạn tóm tắt từ Naver API. | BO, DPO |
| 4 | Điểm gồm độ mới, số nguồn, điểm trừ. | Thêm điểm độ liên quan R. V1 vẫn giữ công thức gốc để so sánh. | BO (D3) |

## Chờ phê duyệt trước khi chạy thật

- **Dashboard và 2 scope đã được người dùng chốt cho MVP ngày 09/11/2026.** Nếu quy trình quản trị yêu cầu văn bản BO phê duyệt riêng, cần bổ sung chứng cứ; không xem đây là câu hỏi lựa chọn phạm vi triển khai nữa.
- Chốt D2 (cột Excel, nội dung email) và D5 (lịch gửi, danh sách người nhận). Cần máy chủ SMTP nội bộ và địa chỉ gửi do IT cấp. Trước khi chốt, email chỉ ghi vào `data/outbox`.
- DPO và VinSOC cung cấp danh sách website bị cấm chính thức; người dùng đã duyệt danh sách
  hiện tại để chạy thật ngày 03/11/2026, xem mục Demo chạy thật ở trên.
- DPO xác nhận cách dùng dữ liệu công khai, điều khoản nguồn và thời hạn lưu văn bản thô 90 ngày.
- DPO đọc điều khoản của Exa và Firecrawl. Sau đó so sánh bằng 100 truy vấn thật. Đề xuất ngày 03/11/2026 đổi sang Tavily và Exa, xem `docs/web_search_proposal.md`.
- Chốt nhà cung cấp LLM API đã được duyệt. Ngày 03/11/2026, người dùng chọn OpenAI cho bước trích xuất và kiểm chứng (`LLM_PROVIDER=openai`). Vẫn cần DPO xác nhận điều khoản dữ liệu và chốt model, đơn giá.
- Người dùng xác nhận bật thêm CDC Newsroom, Korea Biomedical Review và theAsianparent SG. Cả 3 đã đọc được feed và robots.txt ngày 03/11 nhưng nằm ngoài danh sách đã duyệt.
- Khối Kinh doanh rà soát danh sách `topics` của 2 domain pack. Đây là từ vựng cố định cho trang Xu hướng.
- Kỳ thật chỉ có 1 luồng nguồn (`newsletter_website`) nên luôn bị publish gate giữ lại. Cần duyệt Naver hoặc web search API, hoặc thêm nguồn `web_list`, để đủ 3 luồng.
- Khối Kinh doanh cử 2 người gán nhãn.
- Khối Kinh doanh xác nhận danh sách nguồn và từ khóa ban đầu.

## Thiếu trong tài liệu

- Bản BRD trong gói kết thúc ở Mục 5. BRD có nhắc Mục 7.2 về ngưỡng chất lượng và Mục 11 về lịch gửi, nhưng hai mục này không có trong file. Nếu có bản đầy đủ, hãy thêm vào `docs/`.
- Các mục tiêu nghiệm thu trong `docs/design.md` là đề xuất, chưa được BO chốt.
- Tên file gốc của BRD là `BRD_BC53_Xu_huong_thi_truong.pdf`, còn mã trong tài liệu là AI-RPT-BC02. Gói này dùng mã BC02.

## Giả định do bản bàn giao đặt thêm

Các giá trị này chưa có trong thiết kế đã thống nhất. Hãy kiểm chứng hoặc đổi khi có dữ liệu.

| Giả định | Giá trị | Lý do |
| --- | --- | --- |
| Tin không có ngày đăng | F = 0, hiện `[Chưa có thông tin]`, gắn cờ | Không để tin chưa rõ ngày leo hạng vì độ mới |
| Chỉ số "100% có ngày đăng" | Tính cả tin đã gắn cờ thiếu ngày, và báo cáo riêng số tin này | BRD Mục 2.2 và 3.6 cần được đọc cùng nhau |
| Độ dài tối thiểu | 200 ký tự | Lọc trang quá ngắn. Tiếng Trung, Hàn, Nhật có thể cần ngưỡng riêng |
| Tuổi tin tối đa | 42 ngày | Khớp với 6 tuần backfill |
| Trọng số V1 | Bằng nhau | BC02 chưa chốt |
| Mọi nguồn cho từ khóa | Naver chỉ nhận tiếng Hàn. Web search nhận các ngôn ngữ còn lại | Tránh trả phí cho truy vấn trùng |
| Công cụ dự án | Alembic, Pydantic, ruff, mypy, pytest | Mặc định cho phần dựng workspace |
| Nhãn xu hướng | Tăng khi kỳ mới nhất ≥ 3 tin và ≥ 1,5 lần trung bình 4 kỳ trước; Giảm khi kỳ mới nhất ≤ trung bình / 1,5; chỉ gắn nhãn khi đủ 8 kỳ | Chưa có chỉ số chuẩn; kiểm chứng ở E6 |
| Hạn mức LLM | 25 tin mỗi scope mỗi kỳ, mỗi tin 2 lần gọi | Giữ trong `max_calls_per_run` = 120 |
| Feed theo từ khóa | Bài từ tag feed được tải dù tiêu đề không chứa từ khóa, nhưng toàn văn vẫn phải khớp scope | Tag do nguồn gán đáng tin hơn tiêu đề; kiểm chứng ở E1 và E4 |
| Bài đăng lại | Jaccard shingle 5 ký tự ≥ 0,8 so với bài đã đếm thì không tính là nguồn độc lập; giữ bài cũ hơn | BRD 3.5 loại bài đăng lại khi đếm nguồn; shingle ký tự dùng được cho Việt, Trung, Hàn, Nhật. Chưa có tác giả nên chưa xét "khác tác giả" |
| Seeding | LLM chỉ ra URL nghi seeding trong các bài của tin. Bài đó không tính là nguồn độc lập; tin vẫn được giữ, gắn cờ và nêu lý do | FR-03 ghi "loại seeding", còn Mục 3.5 và AGENTS.md giữ quảng cáo trá hình và trừ điểm. Đọc theo AGENTS.md |
| Số bài mỗi tin gửi LLM | `max_documents_per_story` = 3, chia đều ngân sách ký tự | Đủ để so 2 nguồn cho dữ liệu mâu thuẫn mà không làm tăng số lần gọi |
| Tuần không có tin mới | Scope không có tin đạt độ liên quan và không có lỗi LLM. Tuần này tính là có cập nhật trong chỉ số Mục 2.2 | Dashboard thay email thông báo của BRD |
| Gửi email | Chạy ngay sau bước xử lý trong job thứ Hai. Có kỳ mới chưa gửi thì gửi file gồm các scope có kỳ mới; không có thì gửi email thông báo. Tuần cuối tháng (tính theo thứ Hai) chưa có file nào trong tháng thì gửi file các kỳ đang hiển thị | BRD Mục 2.3 và 3.2, lịch gửi chờ D5 |
| Sheet 2 theo luồng | Lấy lần thu thập gần nhất | Lần thu thập và lần xử lý là 2 bản ghi riêng |
| Tỷ lệ bị loại theo luồng | Bị loại = thu được − còn lại ở bước thu thập, gồm cả bài chưa tải vì hết hạn mức | Bước xử lý có bảng riêng theo luồng (chờ xử lý, quá cũ, vào bước gộp tin) |

## Đã bổ sung theo BRD ngày 03/11/2026

Phần này không đổi quy tắc thu thập, công thức xếp hạng hay đầu ra:

- FR-02, Sheet 1: thông số sản phẩm, phản hồi nổi bật, ngày thu thập, số nguồn độc lập, lý do gắn cờ.
- FR-03, Mục 3.5: bỏ bài đăng lại và bài nghi seeding khi đếm nguồn độc lập. S dùng số này đúng như định nghĩa của BRD.
- FR-05, Mục 3.6: LLM đọc tối đa 3 bài của cùng tin để nêu dữ liệu mâu thuẫn kèm link; quy tắc giữ thuật ngữ gốc kèm giải thích. Prompt đổi sang `source-review-v3`.
- Sheet 2, Mục 2.2: bảng theo luồng trên trang Vận hành, thông báo tuần không có tin mới, tỷ lệ tuần có cập nhật.
- DB cần `make migrate` (migration 0004) trước khi mở dashboard trên DB cũ.

Còn thiếu so với BRD, cần quyết định: đủ 4 luồng nguồn, nguồn tiếng Trung và tiếng Nhật; hạn mức 25 tin mỗi scope. Tin bị hoãn vì hạn mức, hoặc tin của kỳ bị giữ, hiện không được xử lý lại ở kỳ sau.
