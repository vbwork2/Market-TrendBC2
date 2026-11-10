# Quyết định còn mở

> **Decision-history register (review 09/11/2026).** Các ghi nhận về người dùng duyệt nguồn/demo và các giá trị khởi tạo không đồng nghĩa với quyết định chính thức của BO/DPO. Đối chiếu [BRD traceability](requirements_traceability.md) và [documentation map](README.md). Không tự đổi D1–D6; mọi quyết định mới phải có owner, ngày, phạm vi, bằng chứng và trạng thái phê duyệt.

Cập nhật ngày 10/11/2026. Code làm theo cột "Cách MVP đang làm" cho đến khi có quyết định khác.

## Giảm lỗi LLM, lọc cộng đồng và khảo sát ranking ngày 10/11/2026

Người dùng chốt trong cuộc trao đổi ngày 10/11/2026 (chưa phải phê duyệt BO/DPO):

- **Lọc luồng cộng đồng:** bài thuộc `scope_only_streams` (hiện chỉ `social_community`) chỉ cần
  từ khóa scope trực tiếp để thành ứng viên, lý do `community_candidate`. Luồng khác vẫn cần
  `market_signals` cùng đoạn. Giới hạn tuổi, độ dài, URL và ngày giữ nguyên. LLM vẫn chấm
  relevance, verifier vẫn kiểm. Bộ lọc lên `scope-market-v2`. Trên bản sao kho 06/11
  (1.577 bài), 10/10 bài cộng đồng chuyển từ "Cần rà soát" sang ứng viên, luồng khác không đổi.
- **Không** mở rộng `filter_terms`, **không** bật lọc ngữ nghĩa BGE-M3 ở đợt này.
- **Verifier:** giữ model hiện tại. `OPENAI_VERIFIER_MODEL` (và giá tùy chọn
  `OPENAI_VERIFIER_INPUT_USD_PER_MILLION`, `OPENAI_VERIFIER_OUTPUT_USD_PER_MILLION`) cho phép
  tách model sau khi có số đo; để trống thì dùng `OPENAI_MODEL`.
- **Publish gate giữ nguyên:** mọi tin bị giữ vẫn tính là lỗi LLM, ngưỡng < 10%. Chỉ thêm số liệu
  `held_by_reason`, `triage_rejected`, `repaired` vào metrics và trang Xử lý AI.
- **Ngân sách LLM:** `max_calls_per_run` 120 → 200, giữ 5 USD/lượt. Mỗi tin có thêm một lần
  phân loại ngắn (`triage_*`); relevance 0 thì dừng, không gọi trích xuất, không tính vào mẫu số
  tỷ lệ lỗi và được nhớ theo `input_signature`. Phân loại lỗi thì vẫn trích xuất đầy đủ.
- **Sửa một lần:** verifier bác claim, sai ID bằng chứng hoặc thiếu claim thì trích xuất lại một
  lần kèm danh sách vấn đề (`max_repair_attempts: 1`), rồi kiểm chứng lại với prompt gốc. Tin
  qua sau khi sửa gắn "Cần kiểm tra". Claim có chữ số mà đoạn trích dẫn không có số nào cũng gắn
  "Cần kiểm tra", không tự bác. Prompt lên `source-review-v9`, nên cache v8 sẽ được xử lý lại.
- **Khảo sát ranking (E5):** `make survey-design` tạo phiếu so sánh cặp, `make survey-fit`
  ước lượng Bradley–Terry. Chỉ là bằng chứng nghiên cứu; đổi trọng số vẫn cần BO duyệt D3.

## Trọng số ranking khi chưa có người trả lời ngày 10/11/2026

Người dùng xác nhận chưa tìm được người làm khảo sát hay gán nhãn, và đề nghị dùng thuật toán
hoặc nghiên cứu sẵn có. Đã thêm `make survey-llm`: LLM đóng vai 6 vai trò trong Khối Kinh doanh,
trả lời bộ phiếu E5, rồi ước lượng Bradley–Terry. Lượt đầu cho R/F/S = 0,60/0,16/0,24 (h = 3)
hoặc 0,575/0,19/0,24 (giữ h = 14), phạt 0,21. Chi tiết và giới hạn ở
[ranking_rationale.md](ranking_rationale.md), mục 6.3. Đây là **nhãn AI, không phải sở thích
người dùng và không phải phê duyệt D3**. Domain pack giữ nguyên 0,4/0,3/0,3.

## E5 dùng nhãn LLM thay nhãn người ngày 10/11/2026

Người dùng chốt: bỏ bước gán nhãn người của E5, để LLM chấm hết. Đã thêm `make ranking-llm-label`:
hai vai LLM chấm độc lập mức ưu tiên đọc 0–3 theo đúng câu hỏi và thang của mục 6.1, vai thứ ba
phân xử khi lệch, rồi chạy runner E5. Nhãn ghi `label_origin: llm_proxy`; runner không cho trộn với
nhãn người và **không bao giờ** đánh dấu kết quả `eligible_for_review`. Kết quả lượt đầu và giới
hạn ở [ranking_rationale.md](ranking_rationale.md), mục 6.4. Cùng ngày người dùng duyệt chạy thêm `--mode listwise`, tức chấm cả danh sách tuần;
lượt này chọn R/F/S = 0,95/0,05/0. Rà soát sau đó (mục 6.4.2) cho thấy điểm này không ổn
định, không phải ước lượng trọng số, và runner phá đồng hạng theo `event_id`. Chỉ chiều thay đổi
(tăng hiệu lực của R) là có cơ sở. Domain pack giữ nguyên. Runner đã được sửa: NDCG tính đúng cho đồng hạng, chọn theo quy tắc
một sai số chuẩn, báo swing. Chạy lại trên nhãn cũ thì cả hai lượt đều giữ baseline (mục 6.4.3). Đây là thay đổi cách đo nghiên cứu,
không phải phê duyệt D3. Domain pack giữ nguyên 0,4/0,3/0,3.

## Chốt các điểm lệch tài liệu/code ngày 10/11/2026

Sau đợt rà soát MVP, người dùng chốt bốn điểm:

- **Publish gate cần đủ cả 4 luồng** cho mỗi scope: `newsletter_website`, `web_crawl`,
  `search_engine`, `social_community`. Trước đó tài liệu ghi 3 luồng cụ thể, còn code chấp nhận
  3 luồng bất kỳ. `min_source_streams_per_scope: 4`; schema config chỉ nhận giá trị 4.
  Đây là thắt chặt gate, không phải nới. Hệ quả: với dữ liệu 09/11 (mỗi scope 2 luồng; bài web
  crawl và cộng đồng của Ở cữ đều bị lọc ngoài scope), cả hai scope sẽ tiếp tục bị giữ cho tới khi
  mỗi scope có tin hợp lệ từ đủ bốn luồng. Fixture dry-run có thêm một nguồn cộng đồng giả.
- **Trang Xu hướng** thuộc dashboard bắt buộc (chỉ đếm tin). Nhãn Tăng/Giảm là thử nghiệm E6,
  không phải điều kiện nghiệm thu MVP.
- **Bỏ tiêu chí "Không có URL bị cấm trong đầu ra"** khỏi nghiệm thu MVP vì blocklist đã bỏ từ
  05/11 (lệch FR-04 vẫn ghi nhận). Chặn host không public, redirect và robots vẫn bắt buộc.
- **`docs/BRD_BC02_requirements.md` là bản BRD chính**; PDF giữ làm bản lưu. Không sửa nội dung BRD.

## Chốt phạm vi MVP ngày 09/11/2026

- **Đã được người dùng xác nhận trong cuộc trao đổi ngày 09/11/2026:** MVP có đúng **hai chủ đề/scope**: `o_cu` (Ở cữ) và `cham_soc_sau_sinh` (Chăm sóc sau sinh).
- **Dashboard nội bộ Streamlit là đầu ra bắt buộc của MVP**, bổ sung bên cạnh **Excel 2 sheet và email hằng tuần** theo FR-07. Cả hai dùng chung các kỳ dữ liệu đã qua publish gate.
- Đây là quyết định chốt **phạm vi/đầu ra MVP của dự án**; không tự suy diễn thành duyệt các nguồn, nhà cung cấp, thay công thức ranking hoặc gửi SMTP. Các thủ tục BO/DPO riêng (nếu có) vẫn được theo dõi.
- BRD gốc vẫn có pilot một chủ đề và Excel/email (đối chiếu trong `requirements_traceability.md`); không sửa BRD để che giấu thay đổi đã chốt cho MVP.

## Dòng nhắc AI trên dashboard ngày 09/11/2026

- Người dùng chọn chỉ hiện dòng nhắc "Nội dung do AI tóm tắt, cần đối chiếu nguồn gốc; không
  phải tư vấn y khoa hay chiến lược" ở các trang có tóm tắt AI: Tổng quan kỳ và Danh sách tin.
  Trước đây dòng nhắc hiện ở mọi trang. Excel và email giữ nguyên dòng nhắc.
- Câu chữ dùng chung hằng `NOTICE` của `delivery/excel.py`. Test kiểm tra có dòng nhắc ở hai
  trang trên và không có ở các trang vận hành. Không đổi publish gate hay nội dung hiển thị khác.

## Sửa xử lý E2E và rà nguồn diễn đàn ngày 09/11/2026

- Phiên bản prompt `source-review-v8` dùng ID đoạn nguồn cho OpenAI. Audit ghi
  riêng lỗi giới hạn đầu ra, sai ID hoặc nguồn, thiếu hoặc lặp mục kiểm chứng và
  nhận định bị bác.
- Trong hạn mức AI của mỗi scope, thử trước các tin mới bổ sung luồng nguồn,
  sau đó lấy các tin còn lại theo thứ tự hiện hành. Điểm xếp hạng và publish gate
  áp dụng như trước.
- Người dùng duyệt thử bài mở chủ đề công khai từ SingaporeMotherhood và
  HardwareZone với điều kiện qua chốt truy cập và điều khoản. Chưa bật hai nguồn.
  [HardwareZone](https://forums.hardwarezone.com.sg/tnc) cấm thu tự động.
  [SingaporeMotherhood](https://singaporemotherhood.com/terms.php) yêu cầu
  phép bằng văn bản để sao chép hoặc chuyển thể nội dung diễn đàn.

## Mở rộng nguồn thu thập ngày 09/11/2026

- Người dùng duyệt mở rộng nguồn công khai đa quốc gia và đa lĩnh vực trong hai
  scope hiện có. Bộ lọc nội dung vẫn chạy sau thu thập. Giữ cửa sổ 42 ngày, robots,
  giới hạn mỗi domain, chặn host nội bộ, quy tắc 403/429 và publish gate.
- Thêm năm cấu hình nguồn từ GOV.UK, Bộ Y tế và Phúc lợi Hàn Quốc, Cơ quan Trẻ em
  và Gia đình Nhật Bản, Cơ quan Xúc tiến Sức khỏe Đài Loan và NICHD Hoa Kỳ. Hai
  nguồn dùng RSS/Atom, ba nguồn dùng trang danh sách. Mở rộng từ khóa GlobeNewswire
  về trung tâm ở cữ, chăm sóc tại nhà, sức khỏe tinh thần và thiết bị cho mẹ.
- Crawler đọc được `robots.txt` trên `www.lamchame.com`, nhưng trang danh sách
  không trả link chủ đề. `forum.lamchame.com` và hai host Webtretho không đọc được
  robots. Chuyên mục sau sinh của Diễn đàn Cha Mẹ B-Mart không có chủ đề công khai
  tại thời điểm rà. Chưa mở rộng cấu hình các diễn đàn này. Bốn nguồn cộng đồng đã
  bật giữ phạm vi thử theo quyết định ngày 06/11.
- Nguồn chạy thử phải qua cùng bộ lọc và chốt thu thập. Phê duyệt nguồn của người
  dùng không thay cho điều khoản của nhà xuất bản hoặc phê duyệt nhà cung cấp AI.
- Lượt thử nguồn Nhật phát hiện MIME của tệp Excel bị nhận nhầm vì có chữ `xml`
  trong tên MIME. Chốt đọc phần media type, nhận XML/JSON dạng chuẩn, và từ chối
  Excel lẫn SVG. Test fixture giữ đường Atom/RSS và xác nhận tệp nhị phân bị chặn.
- Đối chiếu PostgreSQL cho nhóm nguồn mở rộng sau khi chạy lại. Lượt đầu lưu 14
  bài trước khi lỗi, lượt chạy lại `ac007349-4cb6-4b6f-a1e9-1ade5475d56a` hoàn tất
  với 53 bài mới. Tổng 67 bài gồm 5 ứng viên chăm sóc sau sinh, 11 bài cần rà
  và 51 bài bị lọc. Chưa có ứng viên ở cữ. Đây là kết quả thu thập và lọc,
  chưa đo AI hoặc publish gate.

## Rà soát và hoàn thiện vận hành MVP ngày 06/11/2026

Theo yêu cầu kiểm tra phần chưa xong và đẩy nhanh MVP, đã tách DB của `dry-run`/`fixture`
khỏi DB thật, chặn fixture trên DB chứa lượt thật và tách loại dữ liệu khi gộp tin.
Crawler giữ số đếm nguồn đã commit khi xuất metadata lỗi, ghi loại lỗi/hủy và chỉ đánh dấu
thành công sau khi xuất xong. Fixture luôn vào outbox; thêm `report-status` chỉ đọc cùng
trạng thái/cảnh báo đối soát trên trang Vận hành. Không tự gửi lại ledger chưa rõ kết quả.

[Checklist, bằng chứng và phần còn thiếu](implementation/07_mvp_review.md) tách phần code
khỏi nghiệm thu thật. Docker/BGE-M3, PostgreSQL, hai kỳ thật, chất lượng bằng nhãn người,
Naver/search và SMTP vẫn cần điều kiện tương ứng. Không bổ sung nguồn/provider, đổi ranking,
ngưỡng gate, danh sách nhận, gửi SMTP thật hoặc deploy qua đợt này.

## Rà soát nguồn cộng đồng ngày 06/11/2026

- Người dùng yêu cầu bổ sung nguồn mạng xã hội, sau đó chọn rà soát cả Naver Cafe, Reddit,
  Xiaohongshu, Mamari QA và Douyin trước khi chốt nguồn có thể chạy.
- Kết quả và nguồn chính thức ở [social_source_review_2026-11-06.md](social_source_review_2026-11-06.md).
  Chưa có nguồn nào đủ điều kiện bật ngay vào luồng lưu kho + AI hiện tại; chưa thêm nguồn,
  gọi API có phí, nới robots hoặc thay phạm vi MVP.
- Phát hiện mới: điều khoản NAVER Search hiện tại hạn chế lưu dữ liệu và đưa dữ liệu vào AI.
  Đề xuất snippet Naver cũ cần được xem xét lại, không coi là chỉ thiếu key.
  Đây là cập nhật bằng chứng, không phải quyết định bỏ Naver hoặc phê duyệt ngoại lệ.
- Ưu tiên làm rõ quyền với Mamari/Connehito hoặc Reddit API được cấp phép. Chưa liên hệ
  đơn vị vận hành thay người dùng. Các mục tạm hoãn của MVP bên dưới vẫn giữ nguyên.

## Cho phép thử cộng đồng công khai ngày 06/11/2026

- Sau bản rà soát, người dùng yêu cầu “cứ cào đi”, rồi “thêm nguồn mạng xã hội VN luôn nhé”.
  Cho phép thử thu trực tiếp các trang công khai phù hợp; không bỏ robots, 403/429 hoặc đăng nhập.
- Đã bổ sung Mamari QA mục mang thai, Hello Bacsi mục sức khỏe phụ nữ và nuôi dạy con,
  MarryBaby mục chăm sóc mẹ sau sinh vào `config/sources.yaml`. Đây là phê duyệt thử của
  người dùng, không phải bằng chứng có thỏa thuận với nền tảng; `terms_status` vẫn `pending`.
- Thêm luồng `social_community`, nhóm `parent_communities`, hai cách lấy bài chính qua selector
  HTML hoặc trường JSON công khai trong trang. Không lưu HTML/JSON nguyên trang, tên/avatar/ID
  người bình luận, câu trả lời hoặc profile. Thiếu/đổi selector thì dừng trích xuất, không lấy toàn trang.
- Hello Bacsi và MarryBaby cùng hệ sinh thái, không coi hai thương hiệu là bằng chứng nguồn độc lập
  chỉ vì có hai domain. Không thay thuật toán đếm nguồn hay ngưỡng gate qua lần bổ sung này.
- Naver, Reddit và Xiaohongshu vẫn vướng robots/API; Douyin chưa có đường lấy văn bản phù hợp.
  Webtretho không đọc được robots, Làm Cha Mẹ trả trang trung gian: không bật nguồn để né chặn.
- Giữ hai scope, cửa sổ 42 ngày, tối thiểu 200 ký tự, ranking và gate. Bài quá cũ vẫn ghi frontier
  `too_old`; không sửa ngày để tăng lượng bài. Chỉ thu thập và lọc offline, không gọi AI/gửi mail.
  Kết quả chạy thật cập nhật trong [bản rà soát](social_source_review_2026-11-06.md).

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

## Lọc kho dữ liệu ngày 03/11/2026

- Người dùng yêu cầu lọc lại dữ liệu đã cào vì lạc scope và thiếu thông tin xu hướng.
  Thêm bộ lọc offline có thể chạy lại, không xóa dữ liệu, không thay đổi bản đã xuất bản.
- Từ khóa trực tiếp theo domain pack và dấu hiệu thị trường trong cùng đoạn tạo danh sách
  ứng viên; bài có scope nhưng chưa thấy dấu hiệu giữ ở nhóm rà soát. Đây là giả thuyết E4,
  chưa được hiệu chỉnh bằng nhãn người. Không thay trọng số, ngưỡng ranking hay publish gate.
- Bộ lọc giữ cả quảng cáo/kiêng cữ dân gian trong kho; nếu đủ điều kiện gửi AI thì vẫn theo
  quy tắc gắn cờ và trừ điểm hiện có. Không loại chỉ vì nghi quảng cáo hoặc kiêng cữ.
- Nút lọc lại ở trang Thu thập dữ liệu, CLI `filter` (có `--preview`). Chỉ metadata đi vào
  danh sách kiểm tra; tóm tắt, báo cáo và email tiếp tục dùng dữ liệu qua publish gate.

## Bổ sung nguồn và Playwright ngày 04/11/2026

- Người dùng duyệt và bật 11 nguồn RSS: 3 nguồn đã dò 03/11 (CDC Newsroom, Korea Biomedical Review,
  theAsianparent SG) và 8 nguồn mới (Dân trí, Thanh Niên, VietNamNet, Tiền Phong, Mothership,
  Fierce Healthcare, 自由時報, NHK). Tier tạm; vẫn cần Khối Kinh doanh/DPO rà soát chính thức.
- The Star tag `confinement` được duyệt làm nguồn Playwright đầu tiên nhưng đã tắt: host script
  không có robots.txt đọc được. Không nới quy tắc robots.
- Kết quả dò, ứng viên bị loại và số liệu crawl: [source_review_2026-11-04.md](source_review_2026-11-04.md).
  Thiết kế Playwright: [playwright.md](playwright.md). Kế hoạch EDA: [eda_plan.md](eda_plan.md).
  EDA chỉ tạo đề xuất, không tự đổi nguồn hay luật lọc.

## Bộ thu thập liên tục ngày 05/11/2026

- Người dùng yêu cầu bỏ và xóa blocklist vì nguồn "không dính hạn chế". Đã xóa
  `config/blocklist.txt`, biến `BLOCKLIST_APPROVED`, cờ `--allow-unapproved-blocklist` và check
  `blocked_urls` của publish gate. Đây là quyết định của người dùng trong phiên, lệch FR-04 của BRD
  (danh sách website bị cấm do DPO/VinSOC cung cấp); chưa có xác nhận riêng từ DPO/VinSOC.
- Giữ nguyên các chốt còn lại: robots.txt, 1 yêu cầu/2 giây mỗi domain, 403/429, không đăng nhập,
  không CAPTCHA, không proxy, chỉ text. Kiểm tra host public tách khỏi blocklist và được siết thêm:
  IP viết tắt (`127.1`), hostname phân giải ra địa chỉ nội bộ, robots trả trang lỗi HTML/JSON.
- Người dùng chọn thu thập liên tục 2 giờ/lần (`crawler.poll_interval_minutes: 120`). Xử lý AI,
  publish gate, Excel và email vẫn hằng tuần. Frontier `crawl_urls` lưu mọi link và lý do bị loại;
  link đã xong không tải lại, link hết ngân sách hoặc lỗi tạm được lấy ở lượt sau.
- Người dùng chọn bật thu rộng (`crawler.discovery_filter: none`): tải mọi bài trong cửa sổ tuổi,
  lọc scope ở bước `filter`/`process`. Nguồn quá rộng (news sitemap cả trang, PR TIMES) ghi đè
  `discovery_filter: scope_hints` để chỉ tải mục có tiêu đề khớp scope. Trang danh sách `web_list`
  vẫn lọc link theo từ khóa vì link menu/footer không phải bài.
- Người dùng duyệt mở rộng nguồn theo BRD Mục 3.4 theo đề xuất: thêm 26 nguồn (8 RSS, 13 sitemap,
  5 Bing News RSS) sau khi dò robots/feed qua PolicyClient. Danh sách, nguồn bị loại và lý do:
  [crawler_review_2026-11-05.md](crawler_review_2026-11-05.md#cập-nhật-sau-khi-sửa).
- Bing News RSS là luồng `search_engine` tạm thời trong lúc chờ chốt web search API; không tốn phí,
  không có khóa API. Google News bị robots chặn nên không dùng.
- Sheet 2 lấy số link duy nhất xuất hiện lần đầu trong 7 ngày gần nhất từ frontier, không cộng
  số đếm của từng lượt 2 giờ. Không đổi công thức ranking, ngưỡng gate, scope hay đầu ra.

## Hub kiểm tra bài đã cào ngày 05/11/2026

- Người dùng yêu cầu cập nhật demo để xem bài đã cào trong giao diện quản lý có bộ lọc.
  Thêm trang `Kho bài đã cào`, mở trực tiếp bằng query parameter `page` hoặc từ Luồng E2E.
- Đây là phần mở rộng xem metadata đầu vào đã được duyệt ngày 03/11: tiêu đề, link,
  nguồn, ngày, ngôn ngữ, scope sơ bộ và trạng thái. Không hiện toàn văn hoặc tóm tắt chưa publish.
- Mặc định mọi trạng thái; lọc toàn kho trước phân trang, có thẻ/bảng, xóa bộ lọc, làm mới.
  Không thêm nguồn, gọi AI, thay gate hoặc gửi email khi mở/chuyển trang.
- DB demo cũ và DB kiểm tra crawler mới độc lập. Chọn `DATABASE_URL` khi mở demo để kiểm tra
  kho mong muốn; không tự gộp, sao chép hoặc xóa bài.

## MVP khác BRD

| # | BRD | Cách MVP đang làm | Người chốt |
| --- | --- | --- | --- |
| 1 | Đầu ra là Excel qua email. Dashboard để giai đoạn sau. | **Chốt MVP 09/11/2026:** Excel 2 sheet qua email (FR-07) **và** dashboard Streamlit, cùng đọc dữ liệu đã qua publish gate. Khác BRD nhưng là output bắt buộc của MVP | BO / project user (confirmed scope) |
| 2 | Pilot chỉ có chủ đề ở cữ. | **Chốt MVP 09/11/2026:** chạy đúng 2 scope `o_cu` (Ở cữ) và `cham_soc_sau_sinh` (Chăm sóc sau sinh) | BO / project user (confirmed scope) |
| 3 | Thu thập theo 4 luồng. | Cấu hình có 4 luồng. `social_community` chỉ gồm 4 nguồn cộng đồng công khai được người dùng cho phép thử ngày 06/11/2026 (Mamari QA, Hello Bacsi x2, MarryBaby), `terms_status: pending`; không có Xiaohongshu, Douyin, Reddit, Naver Cafe. Naver API vẫn tắt. | BO, DPO |
| 4 | Điểm gồm độ mới, số nguồn, điểm trừ. | Thêm điểm độ liên quan R. V1 vẫn giữ công thức gốc để so sánh. | BO (D3) |
| 5 | Không có bước phân tích xu hướng; "phân tích chuyên sâu" ngoài phạm vi (Mục 2.3). | Trang Xu hướng trên dashboard đếm tin đã publish theo tuần và `topics`, không kết luận hay khuyến nghị. Excel không có cột xu hướng. | BO |
| 6 | Ngưỡng chất lượng tối thiểu ở Mục 7.2 (D4); file BRD thiếu mục này. | Publish gate theo từng scope tạm thay D4, cần đủ 4 luồng từ 10/11/2026; scope không đạt thì giữ kỳ cũ. | BO (D4) |
| 7 | Không có EDA. | EDA chỉ đọc kho, chạy ngoài luồng tuần, chỉ tạo đề xuất chỉnh nguồn/luật lọc (`eda_plan.md`). | Người dùng |
| 8 | Luồng 1 gồm RSS và email đăng ký nhận tin; luồng search gồm Sogou WeChat, Baidu, Google. | Chỉ RSS; search qua Bing News RSS theo từ khóa, Naver API và một web search API chờ duyệt. Không làm email newsletter, Sogou WeChat, Baidu (AGENTS.md). | BO, DPO |
| 9 | Thu thập "không giới hạn trong một danh sách nền tảng hay đường link cố định". | Nguồn phải được người dùng xác nhận trước khi thêm; search API theo từ khóa là phần mở rộng ngoài danh sách. | BO |
| 10 | FR-04: áp dụng danh sách website bị cấm do DPO, VinSOC cung cấp. | Ngày 05/11/2026 người dùng bỏ blocklist. Chỉ còn chặn host không public. | BO, DPO, VinSOC |
| 11 | Thu thập hằng tuần theo lịch. | Thu thập liên tục 2 giờ/lần; xử lý và gửi vẫn hằng tuần. | Người dùng |

Đối chiếu đầy đủ từng mục BRD với MVP ở `MVP_spec.md` Mục 3. Ngày 04/11/2026 người dùng xác nhận
chưa đưa vào MVP: luồng mạng xã hội trực tiếp, email newsletter, Sogou WeChat, Baidu, MCP cho search.
Mục 3.3 tách các mục này khỏi các việc còn chờ của MVP: web search, nguồn web crawl, D4, D5, D6.
Không mặc định provider web search được chọn sẽ cung cấp kết quả Google.

## Rà soát tài liệu ngày 05/11/2026

- Đồng bộ `MVP_spec.md` với cấu hình: 22 nguồn RSS đang bật, thuộc một luồng
  `newsletter_website`; CDC Newsroom, Korea Biomedical Review, theAsianparent SG, LTN và NHK
  đã bật. The Star vẫn tắt. Đây là đối chiếu trạng thái, không thêm phê duyệt nguồn.
- Naver và web search đều thuộc `search_engine`. Để đủ ba luồng còn cần `web_crawl`;
  phải có dữ liệu qua xử lý phù hợp với từng scope, không chỉ bật đủ connector.
- Lộ trình hoàn thiện công cụ thu thập và tiêu chí kiểm chứng ở `MVP_spec.md` Mục 12.3;
  EDA và logging metadata còn là việc cần triển khai. Không đổi scope, nguồn, provider,
  công thức ranking hoặc ngưỡng gate qua đợt sửa tài liệu này.

## Hai hướng triển khai ngày 05/11/2026

Người dùng yêu cầu tổng hợp hai hướng tốt nhất, viết các bước, độ đo, model local/API, SFT/DPO và cập nhật MVP. Bộ tài liệu [implementation](implementation/README.md) chốt định hướng kế hoạch: A hoàn thiện MVP bằng BGE-M3 local + OpenAI API; B nghiên cứu classifier local từ nhãn người, SFT/DPO sinh văn bản chỉ có điều kiện. Đây là lựa chọn lộ trình tài liệu, chưa xác nhận model mới, nguồn mới, trọng số hay ngưỡng đã được duyệt hoặc triển khai. MVP A không phụ thuộc huấn luyện B.

Các mục tiêu chất lượng mới là đề xuất thực nghiệm, không thay publish gate. OpenAI provider đã được chọn; model/giá và điều khoản vẫn cần chốt theo mục bên dưới. Model SetFit/MiniLM và Qwen là ứng viên nghiên cứu. DPO huấn luyện trong tài liệu là Direct Preference Optimization, khác với DPO pháp chế.

## Thực hiện A0 ngày 06/11/2026

Người dùng yêu cầu thực hiện bước tiếp theo trong kế hoạch mới cập nhật. Đã triển khai
EDA A–C chỉ đọc và ledger metadata cho lượt crawl mới theo A0; xuất mẫu chuẩn bị A1,
không tự sinh nhãn người. [Kết quả và giới hạn](eda_review_2026-11-06.md). Không đổi nguồn,
provider, luật lọc/ranking/publish gate, không migration DB thật, gửi SMTP hoặc deploy.

## Tiếp tục A1–A3 theo AI Automation ngày 06/11/2026

Người dùng làm rõ model phải tự chấm theo tiêu chí và yêu cầu thực hiện A1/A2/A3. Bổ sung
luồng AI chấm rubric trong thực nghiệm riêng, dataset có phiên bản và kiểm tra nguồn/trích
xuất. Nhãn người là phần đánh giá, không phải bước chấm tay bắt buộc trong vận hành tuần;
kết quả AI luôn ghi `origin: ai`, không coi là ground truth hoặc metric đã nghiệm thu.
[Triển khai và giới hạn](implementation/05_a1_a3_execution.md). Không đổi luật runtime,
ranking, ngưỡng publish, nguồn/provider, danh sách nhận email hoặc quyền thu cộng đồng.

## Chờ phê duyệt trước khi chạy thật

- **Dashboard và 2 scope đã được người dùng chốt cho MVP ngày 09/11/2026.** Nếu quy trình quản trị yêu cầu văn bản BO phê duyệt riêng, cần bổ sung chứng cứ; không xem đây là câu hỏi lựa chọn phạm vi triển khai nữa.
- Chốt D2 (cột Excel, nội dung email) và D5 (lịch gửi, danh sách người nhận). Cần máy chủ SMTP nội bộ và địa chỉ gửi do IT cấp. Trước khi chốt, email chỉ ghi vào `data/outbox`.
- Blocklist đã bỏ theo quyết định ngày 05/11/2026. Nếu DPO/VinSOC vẫn yêu cầu FR-04, cần làm lại
  chốt chặn domain trước khi coi bộ thu thập tuân thủ BRD.
- DPO xác nhận cách dùng dữ liệu công khai, điều khoản nguồn và thời hạn lưu văn bản thô 90 ngày.
- DPO đọc điều khoản của Exa và Firecrawl. Sau đó so sánh bằng 100 truy vấn thật. Đề xuất ngày 03/11/2026 đổi sang Tavily và Exa, xem `docs/web_search_proposal.md`.
- Chốt nhà cung cấp LLM API đã được duyệt. Ngày 03/11/2026, người dùng chọn OpenAI cho bước trích xuất và kiểm chứng (`LLM_PROVIDER=openai`). Vẫn cần DPO xác nhận điều khoản dữ liệu và chốt model, đơn giá.
- Khối Kinh doanh rà soát danh sách `topics` của 2 domain pack. Đây là từ vựng cố định cho trang Xu hướng.
- Từ 05/11/2026 cấu hình có đủ ba luồng: `newsletter_website` (RSS), `web_crawl` (sitemap) và `search_engine` (Bing News RSS); từ 06/11/2026 thêm `social_community`. Đối chiếu config ngày 09/11/2026: 57 nguồn bật (32 `newsletter_website`, 16 `web_crawl`, 5 `search_engine`, 4 `social_community`). Publish gate cần đủ bốn luồng có bài qua xử lý phù hợp từng scope (từ 10/11/2026); lượt `make process` thật ngày 09/11 mỗi scope mới có hai luồng nên cả hai scope bị giữ (`implementation/07_mvp_review.md`).
- Khối Kinh doanh cử 2 người gán nhãn.
- Khối Kinh doanh xác nhận danh sách nguồn và từ khóa ban đầu.

## Thiếu trong tài liệu

- Bản BRD (bản chính `BRD_BC02_requirements.md` từ 10/11/2026) kết thúc ở Mục 5. BRD có nhắc Mục 7.2 về ngưỡng chất lượng và Mục 11 về lịch gửi, nhưng hai mục này không có trong file. Nếu có bản đầy đủ, hãy thêm vào `docs/`.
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
| Hạn mức LLM | 25 tin mỗi scope mỗi kỳ, mỗi tin 1 lần phân loại + 2 lần gọi, tối đa 2 lần nữa khi sửa | `max_calls_per_run` = 200 từ 10/11/2026 (trước đó 120) |
| Feed theo từ khóa | Bài từ tag feed được tải dù tiêu đề không chứa từ khóa, nhưng toàn văn vẫn phải khớp scope | Tag do nguồn gán đáng tin hơn tiêu đề; kiểm chứng ở E1 và E4 |
| Bài đăng lại | Jaccard shingle 5 ký tự ≥ 0,8 so với bài đã đếm thì không tính là nguồn độc lập; giữ bài cũ hơn | BRD 3.5 loại bài đăng lại khi đếm nguồn; shingle ký tự dùng được cho Việt, Trung, Hàn, Nhật. Chưa có tác giả nên chưa xét "khác tác giả" |
| Seeding | LLM chỉ ra URL nghi seeding trong các bài của tin. Bài đó không tính là nguồn độc lập; tin vẫn được giữ, gắn cờ và nêu lý do | FR-03 ghi "loại seeding", còn Mục 3.5 và AGENTS.md giữ quảng cáo trá hình và trừ điểm. Đọc theo AGENTS.md |
| Số bài mỗi tin gửi LLM | `max_documents_per_story` = 3, chia đều ngân sách ký tự | Đủ để so 2 nguồn cho dữ liệu mâu thuẫn mà không làm tăng số lần gọi |
| Tuần không có tin mới | Scope không có tin đạt độ liên quan và không có lỗi LLM. Tuần này tính là có cập nhật trong chỉ số Mục 2.2 | Dashboard hiển thị thông báo; job báo cáo tạo email thông báo theo chính sách gửi, không thay email bằng dashboard |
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

Còn cần hoàn thiện trong MVP: đủ 4 luồng nguồn theo từng scope; đo chất lượng RSS tiếng Trung,
tiếng Nhật đã bật và hiệu quả hạn mức 25 tin mỗi scope. Cộng đồng công khai đã được phép thử
ngày 06/11 theo mục tương ứng ở trên; các nền tảng xã hội khác vẫn tạm hoãn.
Code retry/cache cho tin đã thành `Article` nhưng bị hoãn, lỗi AI hoặc thuộc kỳ
bị giữ đã bổ sung ngày 06/11 qua A5; vẫn cần kiểm chứng các kỳ thật trước khi khẳng định
không bỏ sót tin. Xem `implementation/06_a4_a5_execution.md`.
