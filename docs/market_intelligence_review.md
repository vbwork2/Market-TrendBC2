# Phản biện brief "Postpartum Market Intelligence Platform" và đề xuất MVP

Ngày 19/11/2026. Trạng thái: **phân tích và đề xuất, chưa phải quyết định**. Không sửa BRD. Mọi mục đổi đầu ra, thêm bước LLM, thêm nguồn hoặc nới quy tắc phải được duyệt theo [AGENTS.md](../AGENTS.md#khi-nào-phải-dừng-và-hỏi).

Đầu vào: brief `postpartum_market_intelligence_claude_brief.md` v1.0 (19/11/2026), code nhánh `feat/product`, tài liệu trong `docs/` đến 18/11/2026 và tra cứu web ngày 19/11/2026. Phiên này **không chạy dashboard hay DB thật**. Số liệu vận hành lấy từ [trạng thái MVP](mvp_status.md) và [giá trị sản phẩm đợt 2](product_value_v2.md).

Các câu hỏi chốt hướng triển khai nằm ở [phiếu câu hỏi](implementation_direction_questions.md). Ngày 19/11/2026 người dùng đã trả lời; một số điểm khác đề xuất ở đây (chatbot agent chỉ đọc thay cho công thức do code điều phối, thêm đầu ra Excel/email ngay trong MVP, không làm bản tin viết tay và nút "Đã dùng trong…"). Bản đang áp dụng là [instruction đợt 3](intelligence_implementation_instructions.md).

Ký hiệu độ tin cậy dùng trong tài liệu: **[Đã kiểm]** có trong code, tài liệu dự án hoặc nguồn chính thức; **[Báo chí]** chỉ thấy qua báo hoặc trang thứ cấp; **[Giả thuyết]** chưa có bằng chứng.

---

## A. Khuyến nghị tóm tắt

**Brief đúng về hướng đi, nhưng sai về người dùng, ranh giới thẩm quyền và hiện trạng hệ thống.**

1. **Người dùng không phải khách hàng B2B trả tiền.** BRD ghi rõ người dùng là Khối Kinh doanh của PnL VMEC, kết quả dùng nội bộ ([BRD 2.3, 2.4](BRD_BC02_requirements.md)). Câu hỏi về willingness to pay, TAM hay rào cản sao chép không áp dụng ở giai đoạn này. Câu hỏi đúng là: Khối Kinh doanh có **dùng lại** bản tin trong công việc thật không, và có bớt thời gian tự tìm không.
2. **"Decision & Action Copilot" trái BRD.** BRD Mục 2.3 và 3.6 loại "phân tích chuyên sâu, khuyến nghị chiến lược". Chatbot hiện có intent `refuse_strategy` ([chat/assistant.py:111](../src/bc02/chat/assistant.py#L111)). Câu ví dụ trong brief, "Có công nghệ nào đáng để đầu tư thử không?", sẽ bị từ chối, và đó là hành vi đúng theo quy tắc hiện hành. Có thể hỗ trợ quyết định mà không khuyến nghị: hệ thống đưa bằng chứng, khoảng trống và câu hỏi cần kiểm chứng; con người viết quyết định. Muốn đi xa hơn thì BO phải duyệt.
3. **Phần lớn P0 trong brief đã có hoặc đã có spec.** Insight card, evidence panel, so sánh theo kỳ, watchlist, cá nhân hóa và feedback đều đã có một phần trong code hoặc trong [spec trợ lý A1–A5](personal_assistant_spec.md). Điểm nghẽn không phải thiếu tính năng mà là: chưa có người dùng thật đánh giá, chất lượng gộp tin đa ngôn ngữ, thiếu chuẩn hóa thực thể, và lịch sử dữ liệu ngắn.

**Ba ưu tiên cao nhất (4–8 tuần):**

| # | Ưu tiên | Người dùng được gì | Vì sao trước |
| --- | --- | --- | --- |
| 1 | **Pilot có đo lường với 3–5 người Khối Kinh doanh**, chạy song song một bản tin do người viết (concierge) | Bản tin tuần dùng được trong họp; đội dự án biết tính năng nào thật sự có ích | Mọi đề xuất trong brief hiện chỉ là giả thuyết. Đây là phép thử rẻ nhất |
| 2 | **Hoàn thiện vòng "Có gì mới → Vì sao đáng xem → Bằng chứng"**: A2 (tóm tắt từ lần trước), A3 (tình hình chủ đề), nhãn mức bằng chứng do code gán | Mở dashboard 5 phút là biết điều gì đổi và chắc đến đâu | Dùng lại `weekly_signals`, `fact_changes`, `claims` đã có; không cần kiến trúc mới |
| 3 | **Câu hỏi theo dõi và bản chuẩn bị (A4, A5) cùng bảng thực thể v1** | Không bỏ lỡ cập nhật về điều đang theo dõi; có bản nháp so sánh đối thủ, giá, chính sách trước cuộc họp | Đây là đoạn "đến hành động" mà BRD cho phép: tài liệu chuẩn bị do người dùng chủ động tạo |

Chủ động **không làm** trong MVP: opportunity score, dự báo, agent tự lập kế hoạch có gọi công cụ, multi-agent, knowledge graph, B2C, khuyến nghị đầu tư, mạng xã hội trực tiếp.

---

## B. Giả định, bằng chứng và câu hỏi mở

### B.1 Phản biện từng giả định của brief

| # | Giả định trong brief | Bằng chứng hiện có | Kết luận |
| --- | --- | --- | --- |
| 1 | Hệ thống hiện chỉ là "feed + chatbot Q&A" (Mục 1.1) | Đã có `facts`, `claims` có kiểm chứng, gộp tin, số nguồn độc lập, "Điều đáng chú ý" theo quy tắc, số liệu thay đổi giữa kỳ, luồng thông tin, hồ sơ chủ đề, chatbot có intent `facts`/`trend`/`period_compare`/`report` ([insights.py](../src/bc02/pipeline/insights.py), [assistant.py:104-113](../src/bc02/chat/assistant.py#L104-L113)) **[Đã kiểm]** | **Sai.** Hệ thống đã ở bậc 2–3 trong [thang giá trị](product_value_v2.md#2-thang-giá-trị). Phần thiếu là bậc 4 và việc kiểm chứng với người dùng |
| 2 | Beachhead là chủ cơ sở ở cữ nhỏ-vừa, cần kiểm WTP (Mục 2.1) | BRD: người dùng là Khối Kinh doanh, dùng nội bộ **[Đã kiểm]** | **Sai phạm vi.** Persona đúng là người trong Khối Kinh doanh và BO. Mở ra khách hàng ngoài là quyết định sản phẩm khác, cần BO |
| 3 | Sản phẩm nên "đề xuất hành động", trả lời "có nên đầu tư" (Mục 1.3, 7.3) | BRD 2.3, 3.6 và AGENTS.md cấm khuyến nghị chiến lược **[Đã kiểm]** | **Xung đột thẩm quyền.** Đổi thành "hỗ trợ quyết định không khuyến nghị" (mục G) hoặc xin BO duyệt ngoại lệ |
| 4 | Agent gọi công cụ, tự lập kế hoạch (Mục 7.2) | AGENTS.md: "LLM không có quyền gọi công cụ". Router hiện để LLM chọn intent, code chạy công cụ **[Đã kiểm]** | **Xung đột quy tắc.** Đạt phần lớn mục tiêu bằng "công thức nghiên cứu" do code điều phối (mục G) |
| 5 | Trend velocity, alert theo ngưỡng là P0 (Mục 6.2, 10) | Mỗi scope khoảng 47–94 tin mỗi kỳ, lịch sử khoảng 11 tuần; nhãn Tăng/Giảm chỉ bật khi đủ 8 kỳ; đã từng có lỗi 6/7 chủ đề hiện "Tăng" do đếm trùng snapshot ([quyết định 12/11](open_decisions.md)) **[Đã kiểm]** | **Chưa đủ dữ liệu.** Đếm tin theo tuần trên cỡ mẫu này nhiễu cao. Ưu tiên thay đổi rời rạc kiểm được (số liệu đổi, chính sách mới) hơn tốc độ xu hướng |
| 6 | Customer Pain Point Intelligence là P0/P1 | Luồng cộng đồng chỉ có câu hỏi công khai, phần lớn từ Mamari QA (Nhật), không lấy trả lời/bình luận; 24/24 bài cộng đồng 42 ngày tại lượt 10/11 là Mamari **[Đã kiểm]** | **Không đại diện cho khách hàng Việt Nam.** Chỉ làm dạng mô tả có mẫu số (P5), không gọi là "pain point thị trường" |
| 7 | Competitor change log khả thi ở P1 | `facts` có thực thể, giá, thời điểm; chưa có bảng alias thực thể (P4 chờ); `fact_changes` chỉ so sánh số nguyên **[Đã kiểm]** | **Khả thi một phần.** Cần chuẩn hóa thực thể trước. Phạm vi nguồn là báo chí và trang công khai, không phải toàn bộ đối thủ |
| 8 | Technology Radar có evidence maturity | Nguồn hiện không có PubMed, ClinicalTrials, cơ quan cấp phép thiết bị. Thêm nguồn cần duyệt **[Đã kiểm]** | **Chưa khả thi** nếu không thêm nguồn. Để P1 sau khi duyệt nguồn |
| 9 | Confidence không được do LLM tự chấm | `certainty()` hiện do code gán theo cờ và số nguồn độc lập ([insights.py:289](../src/bc02/pipeline/insights.py#L289)) **[Đã kiểm]**. Nghiên cứu cho thấy độ tự tin LLM tự nói ra thường quá cao ([Xiong và cộng sự 2023](https://arxiv.org/pdf/2306.13063)) | **Đồng ý, và code đã làm đúng hướng.** Giữ nhãn do code gán, mở rộng thành thang bằng chứng (mục H.4) |
| 10 | Đơn vị giá trị là Insight, không phải Article | Hệ thống đã dùng `Story` (cụm tin) và `facts`. Gộp tin khác ngôn ngữ còn hỏng: cùng sự kiện Taebaek chỉ đạt cosine 0,72–0,73, dưới ngưỡng 0,88 ([mvp_status](mvp_status.md)) **[Đã kiểm]** | **Đồng ý.** Nhưng insight đáng tin chỉ khi gộp sự kiện đúng. Sửa gộp đa ngôn ngữ là điều kiện tiên quyết |

### B.2 Điều đã biết về thị trường (bối cảnh, không phải insight)

| Mệnh đề | Nguồn | Độ tin cậy | Giới hạn |
| --- | --- | --- | --- |
| Tổng tỷ suất sinh Việt Nam 1,91 (2024), 1,93 (2025), dưới mức thay thế 2,1 | [Vietnam News](https://vietnamnews.vn/society/1780746/viet-nams-eyes-fertility-rise-as-birth-rate-slips.html), [Báo Chính phủ](https://en.baochinhphu.vn/viet-nams-working-age-population-accounts-for-almost-63-111260109111947185.htm) | [Báo chí] trích số liệu thống kê chính thức | Một trang của [NSO](https://www.nso.gov.vn/?p=62955) ghi 1,66 cho 2025, có thể khác phương pháp (đăng ký hộ tịch). Chưa giải thích được độ lệch |
| Hàn Quốc: 85,5% sản phụ dùng 산후조리원, trung bình 12,6 ngày, chi 2,87 triệu won (khảo sát 2024 của Bộ Y tế và Phúc lợi) | [Korea Times](https://www.koreatimes.co.kr/southkorea/health/20250205/over-85-of-korean-women-turn-to-postpartum-care-centers), [Asiae](https://www.asiae.co.kr/en/article/2025020516180433823) | [Báo chí] | Chưa đọc được bản công bố gốc của Bộ. Nguồn lệch nhau về năm sinh của mẫu |
| Việt Nam có trung tâm ở cữ cao cấp, gói 131–525 triệu đồng tại TP.HCM; bệnh viện tư mở mô hình "ở cữ chuẩn y khoa" | [Znews](https://znews.vn/chi-vai-tram-trieu-de-o-cu-5-sao-xin-nhu-ngo-thanh-van-post1583725.html), [VOV](https://vov.vn/suc-khoe/sap-khai-truong-trung-tam-o-cu-chuan-y-khoa-tai-ha-noi-post1329496.vov), [Vinmec](https://www.vinmec.com/vie/bai-viet/vinmec-can-tho-dua-o-cu-5-sao-chuan-y-khoa-ve-mien-tay) | [Báo chí] và trang tự giới thiệu | Không có ngày đăng rõ trong kết quả; là tín hiệu nguồn cung, không phải số đo nhu cầu |

**Không có dữ liệu đáng tin** về quy mô thị trường ở cữ Việt Nam, tỷ lệ sử dụng hay mức sẵn lòng chi trả. Không suy ra các con số này từ báo chí hay từ Hàn Quốc.

### B.3 Câu hỏi mở chặn quyết định

| Câu hỏi | Ai trả lời | Cách rẻ nhất |
| --- | --- | --- |
| Khối Kinh doanh ra những quyết định gì mỗi tuần/tháng có dùng thông tin thị trường? | Khối Kinh doanh | 5 phỏng vấn 45 phút theo mục C.4 |
| BO chấp nhận hệ thống nêu "điều cần kiểm chứng" và "khoảng trống" không, hay coi đó là khuyến nghị? | BO | Cho BO xem mẫu bản tin (mục F.4), hỏi dòng nào vượt ranh giới |
| Người dùng có tự ghi lại quyết định dùng tin nào không? | Người pilot | Thử 4 tuần bằng nút "Đã dùng trong…" (mục E) |
| Cần thị trường nào nhất: Việt Nam, Hàn, Đài, Trung, Nhật? | Khối Kinh doanh | Hỏi trong phỏng vấn; đối chiếu với ma trận độ phủ ở trang Số liệu thị trường |

---

## C. Persona, JTBD và hành trình quyết định

### C.1 Persona ưu tiên

| Persona | Vai trò | Công việc cần hoàn thành | Tần suất | Thứ phải mang đi |
| --- | --- | --- | --- | --- |
| **P1. Chuyên viên Khối Kinh doanh** (beachhead) | Theo dõi thị trường, chuẩn bị tài liệu cho trưởng nhóm/BO | Cập nhật thị trường hằng tuần; trả lời câu hỏi đột xuất của sếp; chuẩn bị số liệu so sánh cho cuộc họp về gói dịch vụ, giá, đối tác | Hằng tuần, cộng các yêu cầu đột xuất | Bản tóm tắt có nguồn, bảng so sánh, câu trả lời "ai nói, khi nào" |
| **P2. BO / trưởng nhóm** | Người ra quyết định | Nắm 3–5 thay đổi đáng chú ý; biết chỗ nào chưa chắc; giao việc tìm hiểu thêm | Hằng tuần qua email; đọc ít | Email và một trang tóm tắt, không cần dashboard |

Persona ngoài phạm vi giai đoạn này: chủ cơ sở bên ngoài, nhà đầu tư, mẹ bầu/mẹ sau sinh. B2C có rủi ro y khoa và dữ liệu nhạy cảm: theo [Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15](https://cms.law/en/int/legal-updates/demystifying-vietnam-s-new-laws-regulating-data-and-navigating-key-compliance-for-businesses), hiệu lực 01/01/2026, dữ liệu sức khỏe là dữ liệu nhạy cảm.

**Giả định cần kiểm bằng phỏng vấn [Giả thuyết]:** P1 tốn vài giờ mỗi tuần tự tìm trên Google, ChatGPT và báo nước ngoài; P2 hiếm khi mở dashboard; thị trường quốc tế (Hàn, Đài, Trung) khó theo dõi nhất vì rào ngôn ngữ (như BRD 2.1 nêu).

### C.2 Các workflow giá trị cao, xếp theo giá trị dự kiến

| # | Workflow | Ví dụ câu hỏi thật | Hệ thống hiện đáp ứng | Còn thiếu |
| --- | --- | --- | --- | --- |
| W1 | **Báo cáo tuần cho BO** | "Tuần này có gì đáng nói trong cuộc họp thứ Hai?" | "Điều đáng chú ý" trên dashboard, Excel, email | So với lần xem trước (A2), câu "vì sao đáng xem" theo chủ đề (A3), cách đánh dấu tin đã dùng |
| W2 | **Chuẩn bị cho một cuộc họp/quyết định** | "Gói ở cữ 14 ngày ở Seoul, Đài Bắc, TP.HCM giá bao nhiêu, ai công bố?" | Trang Số liệu thị trường, intent `facts` | Bản chuẩn bị theo mục tiêu (A5), chuẩn hóa thực thể, ghi rõ ô "chưa thấy trong nguồn" |
| W3 | **Kiểm một nhận định nghe được** | "Nghe nói Hàn Quốc trợ giá phí ở cữ công lập, đúng không?" | Chatbot có trích dẫn, tab Bằng chứng | Nhãn mức bằng chứng (cơ quan nhà nước hay báo đưa lại) |
| W4 | **Theo dõi một câu hỏi nhiều tuần** | "Báo tôi khi có giá mới của chuỗi X" | Theo dõi chủ đề (chung toàn máy) | Câu hỏi chờ cá nhân (A4), bảng thực thể |
| W5 | **Hiểu một chủ đề mới** | "Chăm sóc sau sinh tại nhà ở Việt Nam đang được nói thế nào?" | Hồ sơ chủ đề, Luồng thông tin | Tóm tắt tình hình (A3), lọc theo quốc gia |

W1 và W2 lặp lại và gắn với công việc có hạn chót, nên đáng làm trước. W5 có giá trị nhưng ít lặp lại.

### C.3 Hành trình quyết định W1 (hiện tại và đề xuất)

```text
Hiện tại (giả thuyết, cần quan sát):
  Thứ Hai nhận email -> mở Excel 50-90 dòng -> tự chọn tin -> tự mở link kiểm -> tự viết 1 trang -> gửi BO
  Đau: đọc nhiều dòng, không biết cái gì mới so với tuần trước, không biết tin nào chắc

Đề xuất:
  Email "Điều đáng chú ý" (3-5 mục, có độ chắc)
    -> mở dashboard, khối "Từ lần trước bạn xem" (A2)
    -> bấm 1 mục -> hồ sơ chủ đề: Tình hình hiện tại (A3) + Bằng chứng + Số liệu
    -> "Thêm vào bản tổng hợp" -> tải Markdown -> gửi BO
    -> đánh dấu "Đã dùng trong báo cáo tuần" (đo giá trị)
```

### C.4 Câu hỏi phỏng vấn (45 phút, ghi âm khi được đồng ý)

1. Kể lại lần gần nhất bạn phải tìm thông tin thị trường cho cấp trên. Câu hỏi là gì, hạn bao lâu, bạn tìm ở đâu, mất bao lâu?
2. Quyết định nào được đưa ra sau đó? Thông tin nào ảnh hưởng nhiều nhất?
3. Lần nào bạn phát hiện thông tin mình dùng bị sai hoặc cũ? Hậu quả ra sao?
4. Thị trường, đối thủ hay chủ đề nào bạn muốn được báo ngay khi có thay đổi?
5. Bạn đã đọc email BC02 tuần trước chưa? Dùng dòng nào? Dòng nào thừa?
6. (Cho xem mẫu F.4) Bạn sẽ chuyển tiếp phần nào cho sếp? Phần nào bạn không tin?
7. Nếu ngày mai BC02 ngừng, bạn sẽ làm gì thay thế?

Ghi theo hành vi đã xảy ra, không hỏi "bạn có thích không".

---

## D. Ma trận giá trị và tính năng

### D.1 Ba value proposition có thể thử nghiệm

| # | Value proposition | Phép thử | Khác biệt so với lựa chọn thay thế |
| --- | --- | --- | --- |
| VP1 | **Bản tin tuần dùng ngay trong họp**, mỗi mục có độ chắc và nguồn | Người pilot đánh dấu mục đã dùng; đo thời gian từ khi nhận email tới khi có bản gửi BO | Email/Excel hiện tại là danh sách; AI search trả lời theo từng lần hỏi, không giữ kỳ trước để so |
| VP2 | **Số liệu so sánh quốc tế có nguồn và thời điểm** (giá, chính sách, mô hình) ở Hàn, Đài, Nhật, Trung, Việt Nam | Tác vụ W2 có bấm giờ, so với tự tìm trên Google | Nguồn đa ngôn ngữ đã chọn lọc, bảng thuật ngữ, quy đổi 만/万 đã kiểm, kho số liệu tích lũy theo kỳ |
| VP3 | **Không bỏ lỡ thay đổi về điều đang theo dõi** | Precision của thông báo do người gán nhãn; tỷ lệ người dùng mở thông báo | Công cụ CI phổ biến tập trung vào website đối thủ tiếng Anh và bán hàng |

Lựa chọn thay thế người dùng đang có (cần xác nhận trong phỏng vấn):

| Lựa chọn | Mạnh | Yếu với nhu cầu này |
| --- | --- | --- |
| Google, ChatGPT/AI search | Nhanh, rộng | Không theo dõi liên tục, không có lịch sử kỳ, trích dẫn không ổn định, khó tìm nguồn Hàn/Trung |
| Social listening trong nước ([YouNet Media](https://www.brandsvietnam.com/congdong/topic/younet-media-ra-mat-ai-enhanced-social-listening-dashboard), Buzzmetrics) | Mạng xã hội Việt Nam, đo thảo luận thương hiệu | Tập trung đo truyền thông thương hiệu; chưa rõ độ phủ nguồn chính sách Hàn/Đài. Giá không công khai |
| Công cụ CI quốc tế (Crayon, Klue, AlphaSense, Feedly Market Intelligence) | Theo dõi website đối thủ, tài liệu tài chính, feed có AI | Phần lớn hướng sales enablement và tiếng Anh ([so sánh của AlphaSense](https://www.alpha-sense.com/compare/crayon-vs-klue-vs-alphasense/), là tài liệu tự quảng bá; [Gartner Peer Insights](https://www.gartner.com/reviews/market/competitive-and-market-intelligence-tools)). Giá chỉ là ước tính, chưa xác minh |
| Agency/báo cáo thuê ngoài | Sâu, có phân tích | Đắt, theo dự án, không hằng tuần |

Lợi thế thật của BC02 là **nguồn ngách đa ngôn ngữ + số liệu đã kiểm chứng + lịch sử kỳ**. Rào sao chép thấp về kỹ thuật; giá trị tích lũy nằm ở kho số liệu theo thời gian và quy trình kiểm chứng. Không nên tuyên bố "moat" mạnh hơn mức này.

### D.2 Ma trận tính năng

Rubric (1–5, ghi riêng từng chiều, không nhân thành một điểm):

- **Impact (I):** 5 = phục vụ W1/W2 hằng tuần cho mọi người pilot; 1 = ít người, ít lặp lại.
- **Feasibility (F):** 5 = dùng lại hàm có sẵn, dưới 3 ngày; 3 = 1–2 tuần; 1 = cần kiến trúc mới.
- **Data readiness (D):** 5 = dữ liệu đã có và đã kiểm; 3 = có nhưng thiếu chuẩn hóa; 1 = cần nguồn mới.
- **Risk (R):** 1 = không đổi đầu ra, không LLM mới; 5 = trái BRD/AGENTS hoặc dữ liệu nhạy cảm.

| Tính năng | Người dùng nhận được | Dữ liệu cần | Chỉ số thành công | I | F | D | R | Quyết định |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Pilot + đo lường sự kiện | Sản phẩm sửa theo việc thật | `user_events` đã có | Số mục "đã dùng" mỗi tuần | 5 | 4 | 5 | 1 | **MVP** |
| A2 "Từ lần trước bạn xem" | Biết ngay cái mới | `user_visits`, `weekly_signals` | Thời gian tới mục đầu tiên được mở | 5 | 4 | 5 | 1 | **MVP** |
| Thang mức bằng chứng do code gán | Biết tin chắc đến đâu | `config/discourse.yaml`, số nguồn độc lập, cờ | Đồng thuận giữa nhãn người và nhãn code | 4 | 4 | 4 | 1 | **MVP** |
| A3 Tình hình chủ đề (LLM, có verifier) | "Vì sao đáng xem" có nguồn | Story đã publish, claims | Tỷ lệ câu có nguồn đúng (audit người) | 5 | 3 | 4 | 3 | **MVP** (đã duyệt trần 0,50 USD) |
| A4 Câu hỏi chờ | Được báo khi có câu trả lời | Chỉ mục RAG, chatbot | Precision thông báo | 4 | 3 | 4 | 2 | **MVP** |
| A5 Bản chuẩn bị | Bản nháp cho cuộc họp | `fact_rows`, `coverage`, `pathways` | Thời gian hoàn thành W2 | 5 | 3 | 3 | 1 | **MVP** |
| Bảng thực thể/alias v1 (P4) | Gom số liệu theo chuỗi, chương trình | Danh sách tay khoảng 30–50 thực thể | Tỷ lệ facts gắn được thực thể | 4 | 3 | 3 | 2 | **MVP** (bản tay) |
| Gộp tin đa ngôn ngữ (thực nghiệm) | Không thấy một sự kiện hai lần | Nhãn cặp tin của người | Pairwise P/R trên tập nhãn | 4 | 2 | 2 | 2 | **MVP: chỉ thực nghiệm**, đổi runtime sau khi có số đo |
| Ghi chú quyết định ("Đã dùng trong…") | Lưu dấu từ insight đến quyết định | Bảng mới, do người nhập | Số quyết định truy vết được | 4 | 4 | 5 | 2 | **MVP**, cần duyệt lưu dữ liệu mới |
| Hồ sơ đối thủ/thực thể đầy đủ | Change log đối thủ | Alias + facts + tin | Số thay đổi đúng được báo | 4 | 2 | 2 | 2 | P1 |
| Tiếng nói cộng đồng dạng mô tả (P5) | Câu hỏi công khai theo mối quan tâm | Bài cộng đồng đã thu | Tỷ lệ nhóm đúng theo nhãn người | 3 | 3 | 2 | 3 | P1, ghi rõ không đại diện |
| Technology radar | Mức trưởng thành công nghệ | Nguồn mới (PubMed, ClinicalTrials) | Đồng thuận nhãn mức bằng chứng | 3 | 2 | 1 | 3 | P1 sau khi duyệt nguồn |
| Trend velocity, cảnh báo theo ngưỡng | Tốc độ thay đổi | Ít nhất 26 kỳ ổn định | Precision cảnh báo trên backtest | 2 | 3 | 1 | 3 | P2 |
| Opportunity matrix/score | Cơ hội đáng thử | Số đo nhu cầu (chưa có) | — | 3 | 2 | 1 | 5 | **Không làm** |
| Agent tự lập kế hoạch, gọi công cụ | Câu hỏi mở nhiều bước | — | — | 3 | 2 | 4 | 5 | **Không làm** (trái AGENTS.md) |
| Khuyến nghị đầu tư/chiến lược | "Nên làm gì" | — | — | — | — | — | 5 | **Không làm** (trái BRD) |

---

## E. MVP PRD (4–8 tuần)

### E.1 Mục tiêu

Trong 8 tuần, chứng minh hoặc bác bỏ: **người Khối Kinh doanh dùng lại nội dung BC02 trong công việc thật hằng tuần, và mất ít thời gian hơn để có bản cập nhật có nguồn.**

### E.2 Phạm vi

| Mã | Hạng mục | Phụ thuộc |
| --- | --- | --- |
| M0 | Ổn định vận hành: hai kỳ thật liên tiếp qua publish gate cho 4 scope (P0 còn mở ở [trạng thái MVP](mvp_status.md#việc-còn-thiếu)) | Docker, DB thật, provider |
| M1 | Đo lường: sự kiện mở mục, mở bằng chứng, thêm vào bản tổng hợp, tải bản tổng hợp, "Đã dùng trong…" | A1 đã có `log_event` |
| M2 | A2 "Từ lần trước bạn xem" theo [spec mục 4](personal_assistant_spec.md#4-a2-bản-tóm-tắt-có-gì-mới-cho-bạn) | A1 |
| M3 | Nhãn mức bằng chứng do code gán (mục H.4) trên Điều đáng chú ý, hồ sơ chủ đề, chatbot | `discourse.yaml` |
| M4 | A4 câu hỏi chờ theo [spec mục 5](personal_assistant_spec.md#5-a4-câu-hỏi-chờ) | Chatbot |
| M5 | A5 bản chuẩn bị theo [spec mục 6](personal_assistant_spec.md#6-a5-chuẩn-bị-theo-việc-sắp-làm), có ô "Chưa thấy trong nguồn đã thu" | `fact_rows`, `coverage` |
| M6 | Bảng thực thể v1: file cấu hình alias do Khối Kinh doanh rà soát | Danh sách tay |
| M7 | A3 tình hình chủ đề theo [spec mục 7](personal_assistant_spec.md#7-a3-tình-hình-hiện-tại-cho-mỗi-chủ-đề) | Cấu hình đã duyệt |
| M8 | Thực nghiệm gộp tin đa ngôn ngữ trên tập nhãn (không đổi runtime) | 2 người gán nhãn |
| M9 | Pilot concierge 4 tuần (mục I.3) | 3–5 người pilot |

### E.3 Không làm (non-goals)

Opportunity score; dự báo; trend velocity mới; agent gọi công cụ; multi-agent; knowledge graph hoặc time-series DB riêng; thông báo đẩy ngoài dashboard (email vẫn tối đa 1/tuần); đổi công thức xếp hạng; thêm scope; thêm nguồn; B2C; tích hợp CRM; đổi cột hai sheet BRD.

### E.4 User story và tiêu chí nghiệm thu

| Story | Tiêu chí nghiệm thu (kiểm bằng fixture/client giả, rồi pilot) |
| --- | --- |
| **US1 (M2).** Là chuyên viên, khi mở dashboard tôi thấy những gì mới kể từ lần trước tôi xem | Chỉ tính tin publish sau lượt ghé trước; nhãn "Theo tuần kỳ" khi lượt ghé cũ hơn kỳ; lượt ghé ghi một lần mỗi phiên; tắt cờ thì giao diện như 13/11; Excel/email không đổi |
| **US2 (M3).** Là chuyên viên, tôi biết mỗi mục chắc đến đâu mà không phải đọc hết nguồn | Mỗi mục có đúng một nhãn trong thang H.4, do code gán; có dòng giải thích vì sao; test cho từng mức và ca thiếu dữ liệu; không có lần gọi LLM mới |
| **US3 (M4).** Là chuyên viên, tôi được báo khi câu hỏi tôi theo dõi có thông tin mới | Chỉ kiểm lại sau publish; câu chứa PII bị che trước khi lưu; câu tư vấn y khoa/chiến lược bị từ chối; giới hạn số câu mỗi người; client giả đếm đúng số lần gọi và dừng ở hạn mức |
| **US4 (M5).** Là chuyên viên, tôi gõ "chuẩn bị họp về giá gói ở cữ Hàn Quốc" và nhận bản nháp | Bảng số liệu có đơn vị, thời điểm, link; ô không có dữ liệu ghi "Chưa thấy trong nguồn đã thu", không ghi "không có"; không có câu khuyến nghị; bản tải Markdown giữ dòng nhắc AI |
| **US5 (M1).** Là chuyên viên, tôi đánh dấu mục đã dùng trong báo cáo hoặc cuộc họp | Một nút, chọn mục đích (báo cáo tuần, họp, trả lời câu hỏi, khác); lưu tên tự khai, ID tin, thời điểm; xóa được theo quy tắc A1 |
| **US6 (M7).** Là chuyên viên, mỗi chủ đề có 3–5 câu "tình hình hiện tại" có nguồn | Mỗi câu trỏ về ít nhất một tin đã publish; verifier bác thì bỏ câu; chi phí dưới trần 0,50 USD/lượt; lưu model, prompt version, chi phí; chạy lại an toàn |
| **US7 (M6).** Là chuyên viên, tôi xem mọi số liệu của một chuỗi/chương trình ở một chỗ | Alias khớp không phân biệt hoa thường, dấu; thực thể không khớp thì hiện nguyên văn; Khối Kinh doanh duyệt file alias |

### E.5 Cần duyệt trước khi làm

| Mục | Vì sao | Người duyệt |
| --- | --- | --- |
| M1 "Đã dùng trong…" lưu thêm dữ liệu gắn tên | Ngoài phạm vi lưu đã duyệt 18/11 | Người dùng kiêm DPO |
| M3 hiện nhãn mức bằng chứng trên Excel/email | Đổi đầu ra (D2). Đề xuất: MVP chỉ hiện trên dashboard | Người dùng, BO cho email |
| M6 danh sách thực thể | Từ vựng nghiệp vụ | Khối Kinh doanh |
| M9 pilot, cử người gán nhãn | Cần thời gian của Khối Kinh doanh | BO |
| Ranh giới "hỗ trợ quyết định không khuyến nghị" (mục G.5) | Diễn giải BRD 2.3 | BO |

---

## F. Đặc tả wireframe dashboard

### F.1 Nguyên tắc

- Giữ các trang của bố cục 13/11. Phần mới chỉ thêm vào trang trong nhóm "Theo dõi thị trường" hoặc thành khối trong trang có sẵn ([quyết định 16/11](open_decisions.md)).
- Đọc [DESIGN.md](../DESIGN.md) và dùng `design-system/tokens.css`, `design-system/dashboard.css` trước khi dựng.
- Mỗi màn hình trả lời một câu hỏi. Số đếm luôn kèm mẫu số và câu nhắc "số bài không phải mức cầu".

### F.2 Cấu trúc thông tin

```text
Nhóm hiện có (giữ nguyên): Giới thiệu, Tổng quan kỳ, Danh sách tin, Xu hướng, Báo cáo, Hỏi đáp, Vận hành...
Nhóm "Theo dõi thị trường" (thêm khối, chỉ thêm trang mới khi thật cần):
  1. Cập nhật của tôi     -> "Tuần này cái gì mới với tôi?"            (Market Pulse)
  2. Chủ đề               -> "Chủ đề này đang thế nào, chắc đến đâu?"   (Insight drill-down)
  3. Số liệu thị trường   -> "Ai giá bao nhiêu, ở đâu, khi nào?"        (Competitor/fact watch)
  4. Bản tổng hợp         -> "Tôi mang gì vào cuộc họp?"                (Action output)
  Hỏi đáp (trang cũ)      -> "Tôi có câu hỏi cụ thể"                    (Research)
```

### F.3 Wireframe năm màn hình lõi

#### 1. Cập nhật của tôi

```text
+---------------------------------------------------------------+
| [Dòng nhắc AI]                                    Kỳ: 16-22/11 |
| TỪ LẦN TRƯỚC BẠN XEM (A2)  · 3 ngày trước · [Đã xem]          |
|  4 tin mới phù hợp hồ sơ · 1 số liệu thay đổi · 1 câu hỏi có  |
|  câu trả lời                                                   |
+---------------------------------------------------------------+
| ĐIỀU ĐÁNG CHÚ Ý (3-5)                                         |
|  [Số liệu đổi] Phí ở cữ công lập Seoul: 2,5 -> 2,9 tr won      |
|     Mức bằng chứng: Chính thức · 2 nguồn · Thiếu: thời điểm    |
|     [Xem bằng chứng] [Thêm vào bản tổng hợp] [Đã dùng trong v] |
|  [Chính sách mới] ...                                          |
+---------------------------------------------------------------+
| CÂU HỎI CỦA BẠN (A4)   2 chờ · 1 có cập nhật [Xem] [Bỏ]        |
| CHỦ ĐỀ ĐANG THEO DÕI   câu đầu của Tình hình hiện tại (A3)    |
+---------------------------------------------------------------+
```

#### 2. Hồ sơ chủ đề (drill-down)

```text
Tabs hiện có: Tổng quan | Diễn biến | Bằng chứng | Luồng thông tin
Tab Tổng quan thêm khối:
  TÌNH HÌNH HIỆN TẠI (A3, nhãn "Mới" nếu chưa đọc)
   - 3-5 câu, mỗi câu [1][2] trỏ về tin
  MỨC BẰNG CHỨNG: 2 tin chính thức · 5 tin báo chí · 1 tin cộng đồng
  CHƯA RÕ: chưa thấy số liệu Việt Nam; 1 mâu thuẫn giá (xem)
  ĐIỀU CẦN KIỂM CHỨNG (code liệt kê): ô trống trong ma trận độ phủ, cờ Cần kiểm tra
```

**3. Số liệu thị trường**: giữ ma trận độ phủ và bảng hiện có; thêm bộ lọc "Thực thể" (M6) và cột "Mức bằng chứng". Ô trống ghi "Chưa thấy trong nguồn đã thu".

**4. Bản tổng hợp**: thêm khung "Chuẩn bị nhanh" (A5): ô mục tiêu, các phần Số liệu / Thay đổi / Ai nói / Câu hỏi còn mở / Nguồn; nút tải Markdown.

**5. Hỏi đáp (giữ bố cục)**: dưới câu trả lời thêm nút "Theo dõi câu hỏi này" (A4) và "Thêm vào bản chuẩn bị".

### F.4 Mẫu một mục "Điều đáng chú ý" (để thử với BO)

```text
Phí ở cữ công lập Seoul đổi so với kỳ 09/11
- Điều mới: nguồn kỳ này ghi 2,9 triệu won/2 tuần; kỳ trước ghi 2,5 triệu won.   [nguồn 1] [nguồn 2]
- Mức bằng chứng: Chính thức (cơ quan nhà nước), 2 nguồn độc lập.
- Còn thiếu: thời điểm áp dụng; chưa thấy số liệu tương ứng cho Việt Nam trong nguồn đã thu.
- Điều cần kiểm chứng: mức này áp dụng cho đối tượng nào.
(Nội dung do AI tóm tắt, cần đối chiếu nguồn gốc, không phải tư vấn y khoa hay chiến lược.)
```

Số trong mẫu là minh họa, không phải số liệu thật. Mẫu cố ý không có dòng "Nên làm gì".

### F.5 Kịch bản người dùng

- **Lần đầu:** Giới thiệu → thẻ "Thiết lập hồ sơ" (A1, đã có): chọn scope, quốc gia, chủ đề → Cập nhật của tôi lọc theo hồ sơ → câu hỏi khởi đầu ở Hỏi đáp. Mục tiêu: có câu trả lời có nguồn trong 10 phút đầu.
- **Quay lại:** email thứ Hai → Cập nhật của tôi, khối "Từ lần trước" → mở 1–2 mục → thêm vào bản tổng hợp → đánh dấu "Đã dùng trong báo cáo tuần".

---

## G. Đặc tả workflow AI (thay cho "agent tự do")

### G.1 Tách trách nhiệm

| Việc | Làm bằng | Lý do |
| --- | --- | --- |
| Chọn tin, đếm, so kỳ, phát hiện số liệu đổi, độ phủ, mức bằng chứng | Code xác định (`insights.py`, `trends.py`, `topic_profiles.py`) | Kiểm được, chạy lại cho cùng kết quả, không tốn API |
| Tìm tin liên quan | RAG (pgvector, BGE-M3) | Truy xuất, không phải phân tích |
| Hiểu câu hỏi thành intent và tham số | LLM router có schema (đã có) | Ngôn ngữ tự nhiên |
| Viết câu tóm tắt, diễn đạt kết quả | LLM, dữ liệu web tách thành khối | Ngôn ngữ |
| Kiểm câu có nguồn | Verifier LLM + luật code (đã có) | Chống bịa |
| Quyết định | Con người | BRD 2.3 |

### G.2 So sánh hai phương án

| Tiêu chí | Phương án 1: **công thức nghiên cứu do code điều phối** | Phương án 2: agent LLM tự lập kế hoạch, gọi tool |
| --- | --- | --- |
| Tuân thủ AGENTS.md | Có (LLM không gọi tool) | Không, cần duyệt đổi quy tắc |
| Câu hỏi mở nhiều bước | Giới hạn trong các công thức đã định | Linh hoạt hơn |
| Kiểm thử, tái lập | Cao: mỗi công thức có test fixture | Thấp hơn: đường đi đổi theo từng lần chạy |
| Chi phí, độ trễ | 1 router + 1 writer + verifier | Nhiều vòng gọi, khó giới hạn |
| Rủi ro prompt injection từ nội dung web | Thấp: nội dung web không điều khiển được hành động | Cao hơn: nội dung web đi vào vòng lập kế hoạch |

**Khuyến nghị: Phương án 1.** Xem lại khi nhật ký chatbot cho thấy một phần đáng kể câu hỏi thật không vào được công thức nào. Đặt ngưỡng cụ thể sau 4 tuần pilot, dựa trên tỷ lệ đo được.

### G.3 Công thức nghiên cứu

```text
Câu hỏi -> guard (từ chối y khoa/chiến lược, che PII)
        -> router LLM: {recipe, scopes, countries, weeks, entities}   (schema)
        -> code chạy recipe -> khối dữ liệu có ID
        -> writer LLM (chỉ dùng khối dữ liệu) -> verifier -> bỏ câu không qua
        -> code gắn bảng số liệu, mức bằng chứng, gợi ý hỏi tiếp
        -> [người dùng bấm] lưu câu hỏi chờ / thêm vào bản chuẩn bị
```

| Recipe | Công cụ (hàm có sẵn hoặc cần thêm) | Đầu ra |
| --- | --- | --- |
| R1 Tóm tắt 30/90 ngày | `weekly_signals`, `fact_changes`, `topic_profiles.changes` | Điều đổi, mức bằng chứng, khoảng trống; tách rõ "code tính / nguồn nêu / suy luận" |
| R2 So sánh thực thể/quốc gia | `fact_rows`, `coverage`, alias (M6) | Bảng, ô trống ghi "Chưa thấy trong nguồn đã thu" |
| R3 Kiểm một nhận định | RAG + `claims` + mức bằng chứng | Nguồn ủng hộ, nguồn mâu thuẫn, mức bằng chứng |
| R4 Luồng thông tin | `pathways`, `first_sources` | Ai đăng trước, đi qua đâu, câu nhắc "thứ tự không chứng minh lan truyền" |
| R5 Câu hỏi còn mở (thay cho "Opportunity Validation Planner") | `coverage`, cờ `Cần kiểm tra`, mâu thuẫn | Danh sách dữ liệu còn thiếu và câu hỏi cần kiểm chứng, **không khuyến nghị nên làm gì** |

Phần lớn R1, R2, R4 đã có dưới dạng intent `report`, `facts`, `period_compare`, `trend`, `article` ([assistant.py:974-980](../src/bc02/chat/assistant.py#L974-L980)). Việc cần làm: thêm R3, R5, alias và đầu ra có cấu trúc.

### G.4 Schema đầu ra (đề xuất)

```json
{
  "recipe": "compare",
  "scope_ids": ["o_cu"],
  "period": {"from": "2026-08-24", "to": "2026-11-16"},
  "statements": [
    {"text": "string", "kind": "reported | computed | inference",
     "story_ids": ["..."], "evidence_level": "E0..E4", "verified": true}
  ],
  "table": [{"entity": "string", "country": "string", "kind": "price",
             "value": "string", "unit": "string", "as_of": "string|null",
             "source_url": "string", "status": "found | not_seen_in_sources"}],
  "open_questions": ["string"],
  "dropped_statements": 0,
  "model": "string", "prompt_version": "string", "cost_usd": 0.0
}
```

`kind: inference` chỉ dùng cho câu do LLM nối hai nguồn, luôn kèm ít nhất hai `story_ids`, và hiển thị khác với câu "nguồn nêu".

### G.5 Guardrail và ranh giới

- "Không có trong dữ liệu" khác "không tồn tại": mọi ô trống và câu phủ định ghi "chưa thấy trong nguồn đã thu".
- Câu dạng "nên", "khuyến nghị", "đáng đầu tư" bị luật code bắt và bỏ, giống câu không qua verifier.
- Hành động thay đổi trạng thái (lưu câu hỏi chờ, ghi chú quyết định, tải bản tổng hợp) chỉ xảy ra khi người dùng bấm; có ghi nhật ký; không gửi email ngoài lịch tuần.
- Câu hỏi y khoa vẫn bị từ chối. Nội dung về công nghệ y tế ghi mức bằng chứng, không nêu hiệu quả lâm sàng nếu nguồn không phải nghiên cứu.

---

## H. Kiến trúc và mô hình dữ liệu

### H.1 Hai phương án kiến trúc

| Tiêu chí | Phương án A: mở rộng hệ thống hiện có | Phương án B: lớp intelligence mới (event store, knowledge graph, agent framework) |
| --- | --- | --- |
| Hợp với dữ liệu | Vài nghìn tin; PostgreSQL + pgvector đủ | Thiết kế cho khối lượng lớn hơn nhiều |
| Công sức | Theo tuần, dùng lại `insights.py` | Theo tháng, viết lại pipeline |
| Rủi ro | Thấp, có cờ tắt từng phần | Cao, hai hệ thống song song |
| Khi nào cần | Hiện tại | Khi số nguồn và thực thể vượt khả năng truy vấn quan hệ, hoặc cần suy luận đa bước trên đồ thị |

**Khuyến nghị: A.** Chưa có bằng chứng nào cho thấy RDBMS là nút thắt.

### H.2 Ánh xạ đối tượng trong brief với hiện trạng

| Đối tượng brief | Hiện có | Trạng thái |
| --- | --- | --- |
| Source | `sources`, `config/sources.yaml`, vai trò ở `config/discourse.yaml` | Có. Vai trò là giả định 15/11 |
| Document/Article | `raw_documents`, `articles` | Có |
| EventCluster | `stories`, `story_domains`; gộp bằng cosine ≥ 0,88 ([runner.py:71](../src/bc02/pipeline/runner.py#L71)) | Có, gộp khác ngôn ngữ còn kém |
| Claim, Fact | `claims`, `facts` trong enrichment | Có, đã kiểm chứng |
| Entity | Chỉ là chuỗi trong `facts.entity` | **Thiếu** |
| Topic/Taxonomy | `topics` trong domain pack | Có, chờ Khối Kinh doanh rà soát |
| Signal | Tính khi đọc (`weekly_signals`, `topic_signals`), không lưu | Có, đủ cho MVP |
| Insight | `topic_summaries` (bảng có, code A3 chưa làm) | Một phần |
| Watchlist/AlertRule | `Follows` (chung toàn máy), `watched_questions` (bảng có, A4 chưa làm) | Một phần |
| Action/Decision/Outcome | Không có | **Thiếu** |
| Feedback/EvaluationLabel | `feedback`, `user_events`, nhãn ranking `llm_proxy` | Một phần; chưa có nhãn người |

### H.3 Bổ sung tối thiểu

```text
config/entities.yaml           # alias thực thể, Khối Kinh doanh duyệt (không đổi DB)
evidence_level(row) -> E0..E4  # hàm thuần trong pipeline/insights.py
decision_notes (bảng mới)      # user, story_id/fact_key, purpose, created_at; xóa theo quy tắc A1
```

Không tạo bảng Insight hay Opportunity riêng trong MVP. `topic_summaries` của A3 là nơi lưu phần diễn giải.

### H.4 Thang mức bằng chứng (code gán, không do LLM)

| Mức | Điều kiện | Ví dụ |
| --- | --- | --- |
| E4 Nghiên cứu | Nguồn vai trò `research`, là nghiên cứu hoặc báo cáo có phương pháp | Bài báo khoa học, báo cáo thống kê |
| E3 Chính thức | Vai trò cơ quan nhà nước | Bộ Y tế Hàn Quốc |
| E2 Nhiều nguồn | ≥ 2 nguồn độc lập sau khi loại bài đăng lại và seeding | Hai báo khác nhau, không chép nhau |
| E1 Một nguồn | Một nguồn báo chí hoặc doanh nghiệp | Thông cáo ra mắt |
| E0 Cần thận trọng | Có cờ `Cần kiểm tra`, quảng cáo trá hình, kiêng cữ dân gian, hoặc chỉ có bài cộng đồng | Câu hỏi trên Mamari |

Nhãn mô tả loại nguồn, không chấm "độ đúng". Với công nghệ y tế ở P1, có thể tham khảo cách [NICE ESF](https://nice.org.uk/about/what-we-do/our-programmes/evidence-standards-framework-for-digital-health-technologies) phân tầng yêu cầu bằng chứng theo chức năng và rủi ro.

### H.5 Phân tích khoảng trống (Implemented / Partial / Missing / Broken / Outdated)

| Thành phần | Trạng thái | Bằng chứng |
| --- | --- | --- |
| Thu thập 4 luồng, policy, robots, rate limit | Implemented | [connectors/](../src/bc02/connectors/), [config/sources.yaml](../config/sources.yaml) |
| Trích xuất, claims, facts, verifier, `Cần kiểm tra` | Implemented | [mvp_status](mvp_status.md): lỗi LLM 3–8% ở các lượt đạt |
| Gộp tin cùng ngôn ngữ | Partial | Hai bài Gwangju cùng tiếng Hàn chỉ đạt cosine 0,83–0,87, bị tách |
| Gộp tin khác ngôn ngữ | **Broken** | Taebaek Hàn–Nhật 0,72–0,73; hạ ngưỡng thì gộp nhầm sự kiện khác. Hướng thử: gom trong từng ngôn ngữ trước rồi nối giữa các ngôn ngữ ([Miranda và cộng sự, EMNLP 2018](https://arxiv.org/pdf/1809.00540)) |
| Điều đáng chú ý, số liệu thay đổi | Implemented (theo quy tắc) | [insights.py:224](../src/bc02/pipeline/insights.py#L224), [insights.py:312](../src/bc02/pipeline/insights.py#L312) |
| So sánh số liệu | Partial | `fact_changes` chỉ so số nguyên; "3,5 triệu" ghi "Không so sánh số" |
| Chuẩn hóa thực thể | Missing | P4 còn chờ trong [product_value_v2](product_value_v2.md#5-đề-xuất-tiếp-theo-xếp-theo-giá-trị) |
| Nhãn xu hướng Tăng/Giảm | Partial | [trends.py:67](../src/bc02/pipeline/trends.py#L67), cần 8 kỳ; thử nghiệm E6 |
| Hồ sơ cá nhân A1 | Implemented, mặc định tắt | [assistant/profile.py](../src/bc02/assistant/profile.py) |
| A2, A3, A4, A5 | Missing (bảng DB đã có) | [models.py](../src/bc02/db/models.py) `UserVisit`, `TopicSummary`, `WatchedQuestion`; [TODO.md](../TODO.md) Giai đoạn 2–5 |
| Theo dõi chủ đề | Partial | [follows.py](../src/bc02/dashboard/follows.py), trạng thái chung toàn máy, không theo người |
| Chatbot RAG có intent | Implemented | [assistant.py](../src/bc02/chat/assistant.py) |
| Đánh giá chatbot | **Outdated** | `chat-v5`, `chat-v6` chưa chạy lại benchmark |
| Feedback hữu ích/không | Partial | [stories.py:107](../src/bc02/dashboard/stories.py#L107); không có mã lý do; chưa hiệu chỉnh thiên lệch vị trí |
| Nhãn người cho lọc, gộp, ranking | Missing | Khối Kinh doanh chưa cử 2 người gán nhãn ([open_decisions](open_decisions.md)) |
| Ghi chú quyết định, outcome | Missing | Chưa có bảng hay UI |
| Ngày đăng theo giờ Việt Nam | **Broken** (nhỏ) | `published_date` lưu ngày UTC, bài đăng 0–7 giờ sáng lùi một ngày |
| Hai kỳ thật liên tiếp | Missing | P0 trong [mvp_status](mvp_status.md#việc-còn-thiếu) |

---

## I. Kế hoạch đánh giá và kiểm chứng

### I.1 Chỉ số sản phẩm (đo từ tuần 1)

| Chỉ số | Định nghĩa | Nguồn dữ liệu | Baseline |
| --- | --- | --- | --- |
| **North star: mục được dùng** | Số mục BC02 được người pilot đánh dấu "Đã dùng trong…" mỗi tuần | `decision_notes` (M1) | Tuần 0 = 0; so với bản concierge |
| Tỷ lệ quay lại | Người pilot mở dashboard ≥ 1 lần trong tuần sau email | `user_visits` | Đo tuần 1–2 |
| Thời gian ra bản tuần | Từ lúc nhận email tới khi gửi bản cho BO (người dùng tự ghi) | Nhật ký pilot | Phỏng vấn tuần 0 |
| Thời gian tác vụ W2 | Thời gian tới khi có câu trả lời có nguồn đúng | Phiên quan sát | Cùng tác vụ bằng Google/ChatGPT |
| Precision thông báo A4 | Tỷ lệ thông báo người dùng gán "có ích" | Nút trên thông báo | — |
| Truy vết bằng chứng | Tỷ lệ câu có nguồn mở được và khớp nội dung | Audit mẫu | — |

Không dùng số lượt click hay số câu chat làm chỉ số giá trị.

### I.2 Chất lượng ML/IR

| Thành phần | Phép đo | Tập nhãn | Người gán |
| --- | --- | --- | --- |
| Gộp tin | Pairwise precision/recall, đếm gộp thừa/thiếu | 200 cặp ứng viên (cosine 0,65–0,9), ưu tiên cặp khác ngôn ngữ | 2 người, Cohen κ; tranh chấp do người thứ ba quyết |
| Facts | Precision của entity, value, unit, as_of | 100 facts lấy ngẫu nhiên phân tầng theo ngôn ngữ | 1 người + 20% kiểm chéo |
| Mức bằng chứng | Tỷ lệ đồng ý với nhãn người | 60 mục | 2 người |
| A3 tình hình chủ đề | Câu có nguồn đúng / tổng câu; số câu chứa khuyến nghị | 30 bản tóm tắt | 2 người |
| Chatbot | Groundedness, citation fidelity, từ chối đúng | Golden set hiện có + 30 câu thật từ pilot (đã che PII) | 2 người |

LLM-as-judge chỉ dùng để sàng lọc, không làm căn cứ duy nhất ([giao thức đánh giá](evaluation_protocol.md)).

### I.3 Thiết kế pilot (8 tuần)

| Tuần | Hoạt động | Đầu ra |
| --- | --- | --- |
| 0 | BO duyệt ranh giới; chọn 3–5 người; phỏng vấn theo C.4; ghi baseline thời gian | Persona, danh sách quyết định thật |
| 1–4 | Concierge: mỗi tuần một người trong đội dự án viết 3–5 mục "Điều đáng chú ý" từ chính dữ liệu BC02, kèm "vì sao đáng xem"; gửi song song với email tự động. Người pilot chấm từng mục: dùng / không dùng / lý do | Biết phần nào người viết thêm mà người dùng cần; đó là yêu cầu cho A3 |
| 3–6 | Bật A2, mức bằng chứng, A4, A5 cho người pilot | Dữ liệu sử dụng |
| 5–8 | Bật A3; so bản tự động với bản concierge trên cùng tuần | So sánh chất lượng |
| 8 | Phỏng vấn kết thúc, quyết định go/no-go | Báo cáo pilot |

### I.4 Mốc go/no-go (đề xuất, chốt với BO trước tuần 1)

| Mốc | Điều kiện tiếp tục | Nếu không đạt |
| --- | --- | --- |
| G1 (tuần 4) | Đa số người pilot dùng ít nhất một mục mỗi tuần trong 3/4 tuần | Dừng tính năng mới; phỏng vấn lý do; xét lại persona hoặc nguồn |
| G2 (tuần 6) | Tác vụ W2 nhanh hơn baseline của chính người đó và có nguồn đúng | Ưu tiên chất lượng facts và alias trước A3 |
| G3 (tuần 8) | Mục A3 được dùng không ít hơn rõ rệt so với mục concierge | Giữ concierge bán tự động; không mở rộng LLM |

Cỡ mẫu 3–5 người chỉ cho tín hiệu định tính. Không kết luận thống kê.

---

## J. Lộ trình ưu tiên

Giả định công sức: 1 kỹ sư quen repo, dùng lại mẫu code hiện có, không tính thời gian chờ duyệt.

| Mốc | Tuần | Hạng mục | Công sức ước tính | Rủi ro chính | Cổng quyết định |
| --- | --- | --- | --- | --- | --- |
| M-0 Chuẩn bị | 0 | Duyệt ranh giới, chọn người pilot, phỏng vấn, M0 hai kỳ thật | 3–5 ngày | DB/provider không ổn định | BO duyệt mục E.5 |
| M-1 Biết cái mới | 1–3 | M1 đo lường, M2 A2, M3 mức bằng chứng | 6–10 ngày | Nhãn vai trò nguồn sai | — |
| M-2 Chuẩn bị và theo dõi | 3–5 | M4 A4, M5 A5, M6 alias v1 | 8–12 ngày | Alias tốn công tay; chi phí chatbot cho A4 | G1 |
| M-3 Vì sao đáng xem | 5–7 | M7 A3, M8 thực nghiệm gộp tin | 6–10 ngày | Verifier bác nhiều; nhãn người chậm | G2 |
| Đánh giá | 8 | Phỏng vấn kết thúc, báo cáo | 2–3 ngày | — | G3 |
| P1 | sau G3 | Hồ sơ đối thủ đầy đủ; tiếng nói cộng đồng dạng mô tả; technology radar (sau khi duyệt nguồn); đổi cách gộp tin nếu thực nghiệm đạt; mức bằng chứng trong email (D2) | Theo tháng | Điều khoản nguồn, DPO | Kết quả pilot |
| P2 | khi có ≥ 26 kỳ ổn định | Phát hiện xu hướng có backtest; cảnh báo theo ngưỡng | — | Thiên lệch nguồn, mùa vụ | Precision trên backtest |

---

## K. Mười câu hỏi quan trọng trước khi đầu tư thêm

1. **Khối Kinh doanh dùng thông tin thị trường cho những quyết định cụ thể nào, bao lâu một lần?** Chưa có phỏng vấn nào. Mọi ưu tiên phụ thuộc vào câu này.
2. **BO có cho phép "điều cần kiểm chứng" và "khoảng trống" trong bản tin không?** Ranh giới giữa hỗ trợ quyết định và khuyến nghị chiến lược cần được BO viết ra.
3. **Thị trường nào quan trọng nhất?** Nếu Việt Nam là chính thì nguồn cộng đồng Việt Nam hiện rất mỏng (cộng đồng chủ yếu là Mamari tiếng Nhật).
4. **Hai kỳ thật liên tiếp đã ổn chưa?** Insight trên dữ liệu chưa ổn định sẽ làm mất lòng tin nhanh hơn mọi tính năng mới.
5. **Có thể cử 2 người gán nhãn 4–6 giờ mỗi tuần không?** Không có nhãn người thì không đo được gộp tin, facts, A3, và D3 không thể chốt.
6. **Gộp tin khác ngôn ngữ cần chính xác đến mức nào để người dùng không thấy trùng?** Cần đo trên nhãn trước khi đổi ngưỡng hay thuật toán.
7. **Cần theo dõi những đối thủ và chương trình chính sách nào?** Câu này quyết định phạm vi bảng thực thể.
8. **Điều khoản các nguồn `terms_status: pending` và Luật 91/2025 có cho phép dùng nội dung cộng đồng để phân tích nhu cầu không?** DPO cần trả lời trước P5.
9. **Người dùng có chấp nhận ghi lại "Đã dùng trong…" không?** Nếu không, cần cách đo giá trị khác (phỏng vấn định kỳ).
10. **Người đọc hiểu số bài theo tuần như thế nào?** Cần kiểm xem người dùng có hiểu nhầm số bài thành mức cầu không, trước khi thêm biểu đồ xu hướng.

---

## Nguồn tham khảo

Thị trường và pháp lý: [Vietnam News, tỷ suất sinh](https://vietnamnews.vn/society/1780746/viet-nams-eyes-fertility-rise-as-birth-rate-slips.html); [Báo Chính phủ](https://en.baochinhphu.vn/viet-nams-working-age-population-accounts-for-almost-63-111260109111947185.htm); [NSO](https://www.nso.gov.vn/?p=62955); [Korea Times, khảo sát 산후조리원](https://www.koreatimes.co.kr/southkorea/health/20250205/over-85-of-korean-women-turn-to-postpartum-care-centers); [Asiae, chi phí trung bình](https://www.asiae.co.kr/en/article/2025020516180433823); [Znews, giá gói ở cữ](https://znews.vn/chi-vai-tram-trieu-de-o-cu-5-sao-xin-nhu-ngo-thanh-van-post1583725.html); [VOV](https://vov.vn/suc-khoe/sap-khai-truong-trung-tam-o-cu-chuan-y-khoa-tai-ha-noi-post1329496.vov); [Vinmec Cần Thơ](https://www.vinmec.com/vie/bai-viet/vinmec-can-tho-dua-o-cu-5-sao-chuan-y-khoa-ve-mien-tay); [CMS, luật dữ liệu Việt Nam](https://cms.law/en/int/legal-updates/demystifying-vietnam-s-new-laws-regulating-data-and-navigating-key-compliance-for-businesses); [Vietnam Briefing, Nghị định 356](https://www.vietnam-briefing.com/news/vietnam-personal-data-protection-regulation-decree-356.html).

Công cụ thay thế: [AlphaSense so sánh Crayon/Klue](https://www.alpha-sense.com/compare/crayon-vs-klue-vs-alphasense/) (tài liệu của nhà cung cấp); [Gartner Peer Insights](https://www.gartner.com/reviews/market/competitive-and-market-intelligence-tools); [YouNet Media](https://www.brandsvietnam.com/congdong/topic/younet-media-ra-mat-ai-enhanced-social-listening-dashboard).

Phương pháp: [Miranda và cộng sự, Multilingual Clustering of Streaming News, EMNLP 2018](https://arxiv.org/pdf/1809.00540); [Xiong và cộng sự, Can LLMs Express Their Uncertainty?](https://arxiv.org/pdf/2306.13063); [NICE Evidence Standards Framework](https://nice.org.uk/about/what-we-do/our-programmes/evidence-standards-framework-for-digital-health-technologies).
