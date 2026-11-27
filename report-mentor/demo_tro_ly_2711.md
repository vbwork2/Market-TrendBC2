# BC02 — Ba câu hỏi minh họa Trợ lý Hỏi đáp (bổ sung 27/11/2026)

Phần này bổ sung cho [đề cương slide 26/11](slide_thuyet_trinh_bc02_2611.md), đặt sau Slide 15 (kiến trúc Trợ lý). Câu hỏi, câu trả lời và danh sách nguồn được chép nguyên văn từ nhật ký chạy thật, không biên tập.

**Điều kiện chạy (ghi ở chân slide):**

- Chạy ngày 27/11/2026 trên terminal (`scripts/chat_terminal.py`).
- Cùng luồng trả lời với dashboard, DB chỉ đọc, 3.811 dòng tin đã xuất bản, model `gpt-5.4-mini`, phiên bản `chat-v23+sections-v2+facts-v1`.
- Có bật hai cờ chưa có trên dashboard: bố cục theo mục (`section_layout`) và số liệu bổ sung (`fact_supplement`).
- Câu D1 được chọn từ 2 lượt chạy cùng code; D2 và D3 là lượt chạy đầu. Model cho kết quả hơi khác nhau giữa các lượt.

Dòng nhắc trên mọi slide: *Nội dung do AI tóm tắt từ tin đã xuất bản, cần đối chiếu nguồn gốc, không phải tư vấn y khoa hay chiến lược.*

---

## Slide D1 — So sánh hai thị trường: cùng một chính sách, hai cách thiết kế

- **Thông điệp chính:** Khi được yêu cầu so sánh, Trợ lý không xếp hạng nước nào "tốt hơn". Nó chỉ ra hai chính sách khác nhau ở cách tính mức hỗ trợ, với số liệu và mốc hiệu lực của từng nước.

### Nội dung hiển thị trên slide

**Câu hỏi:** So sánh chính sách hỗ trợ điều trị IVF giữa Hàn Quốc và Đài Loan.

**Câu trả lời (nguyên văn):**

> Hàn Quốc và Đài Loan đều đang mở rộng hỗ trợ IVF, nhưng Hàn Quốc nêu mức hỗ trợ theo số lần sinh còn Đài Loan nêu mức trợ cấp theo lần điều trị và theo nhóm tuổi, với hiệu lực từ 2024 ở Hàn Quốc và từ 01/09/2026 ở Đài Loan. [1][2][3][4]
>
> **Chính sách hỗ trợ IVF**
>
> - **Hàn Quốc**: Ở Hàn Quốc, chính sách hỗ trợ chi phí điều trị hiếm muộn hiện tối đa 25 lần cho mỗi lần sinh, gồm tối đa 20 lần IVF và 5 lần thụ tinh nhân tạo; bài cũng cho biết phải nộp hồ sơ trước khi điều trị và kế hoạch mới vẫn đang được Quốc hội xem xét nên có thể thay đổi. [2][5] Nguồn Hàn Quốc còn cho biết năm 2024 đã bỏ tiêu chí thu nhập đối với hỗ trợ chi phí điều trị hiếm muộn, và từ tháng 4/2025 có dự án hỗ trợ đông lạnh và bảo tồn tế bào sinh sản cho người có nguy cơ suy giảm chức năng sinh sản vì lý do y khoa. [6]
> - **Đài Loan**: Ở Đài Loan, chương trình trợ cấp IVF 3.0 tăng mức hỗ trợ cho lần điều trị thứ 2 và thứ 3 của mỗi thai kỳ, có hiệu lực từ 01/09/2026; người vợ dưới 40 tuổi được tăng từ 100.000 lên 150.000 Đài tệ mỗi lần, còn nhóm 40 đến dưới 45 tuổi tăng từ 80.000 lên 130.000 Đài tệ mỗi lần. [3][4] Nguồn Đài Loan cũng nêu mỗi lần điều trị thứ 2 và thứ 3 được tăng thêm tối đa 5 vạn Đài tệ, và Bộ Y tế và Phúc lợi Đài Loan ước tính khoảng 5.000 lượt, tương đương khoảng 1/4 số người nộp đơn, sẽ được hưởng mức trợ cấp cao hơn. [7][4]
>
> **Nhận định từ dữ liệu**
>
> Hai chính sách khác nhau ở cách xác định phạm vi hỗ trợ: Hàn Quốc giới hạn theo tổng số lần hỗ trợ cho mỗi lần sinh, còn Đài Loan giới hạn theo lần điều trị thứ 2 và thứ 3 trong mỗi thai kỳ và tách mức theo độ tuổi. [2][5][3][4]

**Nguồn:**

1. Số liệu đã kiểm chứng · Chính sách hỗ trợ điều trị hiếm muộn của Hàn Quốc: Năm 2024 bỏ tiêu chí thu nhập đối với hỗ trợ chi phí điều trị hiếm muộn và hiện hỗ trợ tối đa 25 lần cho mỗi lần sinh lần (tin: Hỗ trợ trữ đông trứng còn thiếu) — https://www.medipana.com/news/articleView.html?idxno=422244
2. Hàn Quốc mở rộng hỗ trợ chi phí điều trị hiếm muộn · đăng 19/11/2026 — http://www.docdocdoc.co.kr/news/articleView.html?idxno=3044710
3. Đài Loan tăng trợ cấp IVF 3.0 · đăng 31/08/2026 — https://www.bnext.com.tw/article/92075/2026-ivf-subsidy
4. Đài Loan tăng trợ cấp IVF lên tối đa 150.000 Đài tệ · đăng 31/08/2026 — https://www.nownews.com/news/6870767
5. Bộ Y tế Hàn Quốc bàn mở rộng hỗ trợ chi phí IVF · đăng 17/11/2026 — https://www.yna.co.kr/view/AKR20261117150800530
6. Hỗ trợ trữ đông trứng còn thiếu · đăng 18/11/2026 — https://www.medipana.com/news/articleView.html?idxno=422244
7. Mở rộng trợ cấp thụ tinh ống nghiệm (IVF) từ ngày 1/9 · đăng 12/11/2026 — https://news.ebc.net.tw/search/tags/%E8%A9%A6%E7%AE%A1/

*7 nguồn · 6,5 giây · 0,0143 USD*

### Điểm cần chỉ ra

1. **Câu mở đầu** nêu ngay khác biệt chính: Hàn Quốc tính theo số lần cho mỗi lần sinh, Đài Loan tính theo lần điều trị và nhóm tuổi.
2. **Mỗi nước một gạch đầu dòng**, số liệu kèm điều kiện:
   - Hàn Quốc: tối đa 25 lần, gồm 20 lần IVF và 5 lần thụ tinh nhân tạo; phải nộp hồ sơ trước khi điều trị;
   - Đài Loan: từ 100.000 lên 150.000 Đài tệ (dưới 40 tuổi), từ 80.000 lên 130.000 Đài tệ (40 đến dưới 45 tuổi), hiệu lực 01/09/2026.
3. **Thông tin chưa chốt được gắn đúng trạng thái:** kế hoạch mới của Hàn Quốc "vẫn đang được Quốc hội xem xét nên có thể thay đổi".
4. **Nhận định từ dữ liệu** trích nguồn của cả hai nước ([2][5] Hàn Quốc, [3][4] Đài Loan). Nhận định chỉ so cách thiết kế, không kết luận nước nào hào phóng hơn.

### Ghi chú diễn giả

- Hai mức hỗ trợ không quy đổi trực tiếp được: một bên đếm số lần trên mỗi lần sinh, một bên là số tiền cho từng lần điều trị. Vì vậy Trợ lý so cách thiết kế chứ không so con số.
- Câu nhận định chỉ được giữ khi dựa trên ít nhất 2 tin khác nhau, và đã được kiểm lại với đúng các bài nó trích.

---

## Slide D2 — Chính sách và mốc thời gian: trả lời đủ "từ khi nào" và "giới hạn ra sao"

- **Thông điệp chính:** Với câu hỏi hai vế, Trợ lý trả lời cả hai vế trong câu mở đầu. Nó giữ đủ điều kiện theo tuổi và hệ quả khi hết lượt, rồi giải thích loại giới hạn để người đọc không hiểu nhầm.

### Nội dung hiển thị trên slide

**Câu hỏi:** Bảo hiểm y tế Nhật Bản chi trả điều trị hiếm muộn từ khi nào và đang giới hạn ra sao?

**Câu trả lời (nguyên văn):**

> Bảo hiểm y tế công ở Nhật Bản bắt đầu áp dụng cho điều trị hiếm muộn từ tháng 4/2022, và hiện giới hạn theo tuổi là tối đa 6 lần nếu nữ bắt đầu điều trị dưới 40 tuổi, hoặc tối đa 3 lần nếu từ 40 đến dưới 43 tuổi; sau khi chạm giới hạn, phần điều trị tiếp theo về nguyên tắc phải tự chi trả toàn bộ. [1][2] Phạm vi áp dụng là điều trị hiếm muộn ở Nhật Bản, trong đó các nguồn nêu cả IVF và ICSI có thể được bảo hiểm chi trả nếu đáp ứng điều kiện nhất định. [3][4][5] Mốc thời gian được nêu là tháng 4/2022, còn các giới hạn số lần được mô tả là giới hạn chuyển phôi theo mỗi con, không phải một mức chi trả tiền mặt cố định. [1][5]

**Nguồn:**

1. Số liệu đã kiểm chứng · Điều trị hiếm muộn ở Nhật Bản: Được bảo hiểm y tế công áp dụng từ tháng 4/2022  (tin: Bảo hiểm không đủ, vẫn cần chuẩn bị chi phí điều trị hiếm muộn) — https://note.com/tanaka_manager/n/ndd0766cfe78c
2. Số liệu đã kiểm chứng · Bảo hiểm điều trị hiếm muộn ở Nhật Bản: Giới hạn hiện hành là 6 lần cho mỗi con nếu nữ bắt đầu điều trị dưới 40 tuổi và 3 lần nếu từ 40 đến dưới 43 tuổi lần (tin: Kêu gọi xem xét lại giới hạn số lần bảo hiểm cho điều trị hiếm muộn) — https://resemom.jp/release/prtimes/20261022/222338.html
3. Bảo hiểm không đủ, vẫn cần chuẩn bị chi phí điều trị hiếm muộn · đăng 20/11/2026 — https://note.com/tanaka_manager/n/ndd0766cfe78c
4. Điều trị hiếm muộn được bảo hiểm chi trả thay đổi ra sao · đăng 08/11/2026 — https://note.com/486048604860/n/nc88853903ff3
5. Kêu gọi xem xét lại giới hạn số lần bảo hiểm cho điều trị hiếm muộn · đăng 22/10/2026 — https://resemom.jp/release/prtimes/20261022/222338.html

*5 nguồn · 5,7 giây · 0,0120 USD*

### Điểm cần chỉ ra

1. **Hai vế trong một câu mở đầu:** mốc tháng 4/2022, và giới hạn 6 lần (dưới 40 tuổi) hoặc 3 lần (40 đến dưới 43 tuổi).
2. **Hệ quả thực tế:** sau khi chạm giới hạn, phần điều trị tiếp theo về nguyên tắc phải tự chi trả toàn bộ.
3. **Phân biệt loại giới hạn:** đây là giới hạn số lần chuyển phôi cho mỗi con, "không phải một mức chi trả tiền mặt cố định".
4. **5 nguồn từ 3 bài khác nhau.** Nguồn [1] và [2] là số liệu đã kiểm chứng lấy từ chính các bài đó.

### Ghi chú diễn giả

- Câu này cho thấy trợ lý gom thông tin từ nhiều bài cùng chủ đề (tháng 10 và tháng 11/2026) thành một câu trả lời liền mạch, không kể lại từng bài.
- Nếu được hỏi tiếp về đề xuất nới giới hạn: bài [5] nói về kiến nghị xem xét lại giới hạn số lần. Có thể hỏi tiếp Trợ lý ngay trong cùng cuộc trò chuyện.

---

## Slide D3 — Tra cứu một dịch vụ: giá, phụ phí và điều kiện trong một đoạn

- **Thông điệp chính:** Với câu hỏi về một dịch vụ cụ thể, Trợ lý trả lời gọn trong một đoạn. Nó tách giá khởi điểm, phụ phí và khoản được miễn, và nói rõ khi bài không nêu thêm điều kiện.

### Nội dung hiển thị trên slide

**Câu hỏi:** Dịch vụ chăm sóc sau sinh ban đêm Night Nanny Luna giá bao nhiêu, có phụ phí và điều kiện sử dụng gì?

**Câu trả lời (nguyên văn):**

> Night Nanny Luna có giá từ 66.000 yên/đêm, cộng phí đi lại 1.100 yên, và không có phí gia nhập hay phí tháng; dịch vụ này là chăm sóc sau sinh tại nhà chuyên ban đêm ở Nhật Bản. [1] Dịch vụ áp dụng cho khu vực Tokyo, Kanagawa và Saitama, và nguồn nêu nhân viên có chứng chỉ đến nhà hoặc khách sạn để hỗ trợ chăm sóc em bé trong đêm. [1] Khung giờ dịch vụ là 22:00–7:00, và nguồn không nêu thêm điều kiện sử dụng chi tiết nào khác ngoài phạm vi phục vụ và hình thức hỗ trợ ban đêm. [1] Nguồn cũng cho biết dịch vụ chủ yếu dành cho trẻ sơ sinh 0–4 tháng tuổi, nên con số này là phạm vi đối tượng được nêu chứ không phải giới hạn giá. [1]

**Nguồn:**

1. Dịch vụ chăm sóc sau sinh ban đêm tại nhà ra mắt ở Nhật Bản · đăng 05/11/2026 — https://www.jiji.com/jc/article?g=prt&k=000000005.000132658

*1 nguồn · 6,5 giây · 0,0128 USD*

### Điểm cần chỉ ra

1. **Tách ba loại phí:** giá từ 66.000 yên/đêm, phí đi lại 1.100 yên, không có phí gia nhập hay phí tháng.
2. **Đủ điều kiện sử dụng:** khu vực Tokyo, Kanagawa, Saitama; khung giờ 22:00–7:00; đối tượng chủ yếu là trẻ 0–4 tháng tuổi; nhân viên có chứng chỉ.
3. **Không bịa phần còn thiếu:** Trợ lý nói rõ bài "không nêu thêm điều kiện sử dụng chi tiết nào khác".

### Ghi chú diễn giả

- Câu hỏi về một dịch vụ được trả lời thành văn xuôi, không chia mục: hình thức đi theo loại câu hỏi.
- Giá ghi "từ" 66.000 yên vì bài chỉ nêu giá khởi điểm, không phải tổng chi phí.
