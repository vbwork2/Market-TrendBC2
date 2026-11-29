# Câu hỏi chốt hướng triển khai

Ngày 19/11/2026. **Trạng thái: vòng 1 đã trả lời; câu 3/9, 11, 14 và pipeline đã chốt qua hỏi lại. Kết quả ghi ở [sổ quyết định](open_decisions.md#quyết-định-đã-chốt), triển khai theo [instruction đợt 3](intelligence_implementation_instructions.md). 30 thực thể ở vòng 2 là danh sách khởi đầu, sửa được bất cứ lúc nào (19/11).** Đi kèm [bản phản biện và đề xuất MVP](market_intelligence_review.md). Điền vào dòng **Trả lời** của từng câu. Câu nào chưa trả lời thì đội dự án làm theo cột **Mặc định nếu chưa trả lời**. Câu trả lời trong phiên làm việc chưa phải phê duyệt BO/DPO. Câu nào cần các bên đó duyệt sẽ được ghi vào [sổ quyết định](open_decisions.md) cùng người chốt và ngày.

Cột **Ai trả lời** cho biết bạn trả lời được ngay hay cần chuyển cho người khác.

## Tóm tắt

| # | Câu hỏi | Ai trả lời | Mặc định nếu chưa trả lời | Chặn việc gì |
| --- | --- | --- | --- | --- |
| 1 | Người dùng mục tiêu | Bạn, BO | Chỉ Khối Kinh doanh | Toàn bộ |
| 2 | Ranh giới khuyến nghị | BO | Giữ BRD: không khuyến nghị | A3, A5, chatbot |
| 3 | Thước đo thành công sau 8 tuần | Bạn, BO | Số mục "Đã dùng trong…" | Pilot |
| 4 | Thị trường ưu tiên | Khối Kinh doanh | Giữ như hiện tại | Nguồn, bảng thực thể |
| 5 | Workflow ưu tiên | Bạn | W1 và W2 | Thứ tự làm |
| 6 | Người pilot | Bạn, BO | Chưa pilot, chỉ làm code | Mốc G1–G3 |
| 7 | Bản tin viết tay (concierge) | Bạn | Không làm | So sánh A3 |
| 8 | Người gán nhãn | BO, Khối Kinh doanh | Không có nhãn người | Gộp tin, D3, đánh giá A3 |
| 9 | Nút "Đã dùng trong…" | Bạn kiêm DPO | Không làm | North star |
| 10 | Thứ tự triển khai | Bạn | Theo bản phản biện | Lịch |
| 11 | Nơi hiện mức bằng chứng | Bạn, BO | Chỉ dashboard | Excel/email |
| 12 | Danh sách thực thể | Khối Kinh doanh | Đội dự án soạn nháp 30 thực thể | M6 |
| 13 | Gộp tin đa ngôn ngữ | Bạn | Chỉ thực nghiệm | Runtime |
| 14 | Kiểu chatbot/agent | Bạn | Code điều phối | Chatbot |
| 15 | Ngân sách LLM | Bạn | Giữ trần hiện tại | A3, A4 |
| 16 | Vận hành thật (M0) | Bạn | Chạy trên máy dev khi có thể | Mọi số đo thật |
| 17 | Nguồn mới cho P1 | Bạn, DPO | Không thêm | P1 |
| 18 | Email thật trong pilot | BO, IT | Chỉ outbox | Pilot email |
| 19 | Giao diện | Bạn | Giữ bố cục 13/11, chỉ thêm khối | UI |

---

## 1. Định hướng sản phẩm

### Câu 1. Giai đoạn tới phục vụ ai?

- [x] (a) Chỉ Khối Kinh doanh nội bộ theo BRD. **Đề xuất**
- [x] (b) Khối Kinh doanh và thêm khối khác trong tập đoàn (ghi rõ khối nào)
- [ ] (c) Khách hàng bên ngoài (B2B: chủ cơ sở, nhà đầu tư)
- [ ] (d) Mẹ bầu/mẹ sau sinh (B2C)

Vì sao hỏi: (c) và (d) là sản phẩm khác, cần BO duyệt, và (d) dính dữ liệu sức khỏe nhạy cảm theo Luật 91/2025. Xem [mục C.1](market_intelligence_review.md#c1-persona-ưu-tiên).

**Trả lời:**

### Câu 2. Hệ thống được nói tới đâu về "nên làm gì"?

- [x] (a) Chỉ nêu bằng chứng, khoảng trống dữ liệu và "điều cần kiểm chứng"; không có câu "nên". **Đề xuất, đúng BRD 2.3**
- [x] (b) Như (a), cộng thêm gợi ý "nên tìm hiểu thêm chủ đề X", nhưng không gợi ý về kinh doanh
- [ ] (c) Cho phép khuyến nghị chiến lược hoặc đầu tư (BO phải duyệt ngoại lệ BRD)

Gợi ý: đưa BO xem [mẫu F.4](market_intelligence_review.md#f4-mẫu-một-mục-điều-đáng-chú-ý-để-thử-với-bo) và hỏi dòng nào vượt ranh giới.

**Trả lời:**

### Câu 3. Sau 8 tuần, nhìn vào đâu để biết đáng làm tiếp?

Chọn tối đa 2:

- [x] (a) Số mục người dùng đánh dấu "Đã dùng trong…" mỗi tuần. **Đề xuất**
- [x] (b) Thời gian chuẩn bị bản cập nhật tuần giảm so với trước
- [ ] (c) Số người mở dashboard mỗi tuần sau khi nhận email
- [x] (d) BO đánh giá chất lượng bản tin (phỏng vấn cuối pilot)
- [ ] (e) Khác:

**Trả lời:**

### Câu 4. Thị trường nào quan trọng nhất?

Xếp từ 1 (quan trọng nhất) đến 5: Việt Nam __ · Hàn Quốc __ · Đài Loan __ · Trung Quốc __ · Nhật Bản __ · Khác: ____

Vì sao hỏi: nếu Việt Nam đứng đầu thì nguồn cộng đồng Việt Nam hiện rất mỏng, phải bàn chuyện nguồn trước khi làm tính năng.

**Trả lời:**: Thị trường nào cũng quan trọng hết, nên có nhiều thông tin nhất có thể về các thị trường

### Câu 5. Workflow nào cần làm tốt trước?

Chọn 2:

- [x] W1. Báo cáo tuần cho BO. **Đề xuất**
- [x] W2. Chuẩn bị số liệu cho một cuộc họp hoặc quyết định (giá, đối thủ, chính sách). **Đề xuất**
- [x] W3. Kiểm một nhận định nghe được
- [x] W4. Theo dõi một câu hỏi qua nhiều tuần
- [x] W5. Tìm hiểu nhanh một chủ đề mới

Chi tiết ở [mục C.2](market_intelligence_review.md#c2-các-workflow-giá-trị-cao-xếp-theo-giá-trị-dự-kiến).

**Trả lời:**

---

## 2. Pilot và người dùng thật

### Câu 6. Có người dùng pilot không?

- Số người: ___ (đề xuất 3–5)
- Thuộc vai trò: chuyên viên ___ người, trưởng nhóm/BO ___ người
- Ngày bắt đầu được: ___
- Ai liên hệ và xin thời gian của họ: ___

Nếu chưa có người pilot, đội dự án vẫn code được, nhưng không có mốc go/no-go nào đo được.

**Trả lời: có tui main use nhe**

### Câu 7. Có làm bản tin viết tay (concierge) trong 4 tuần đầu không?

- [ ] (a) Có. Mỗi tuần một người trong đội dự án viết 3–5 mục từ dữ liệu BC02 (khoảng 1–2 giờ mỗi tuần). **Đề xuất**
- [ ] (b) Có, nhưng do người Khối Kinh doanh viết
- [x] (c) Không làm

Vì sao hỏi: đây là cách rẻ nhất để biết người dùng cần gì ở A3 trước khi tốn chi phí LLM. Xem [mục I.3](market_intelligence_review.md#i3-thiết-kế-pilot-8-tuần).

**Trả lời:**

### Câu 8. Có 2 người gán nhãn không?

- Có thể cử: [ ] Có [ ] Không [ ] Chưa biết
- Thời gian mỗi người: ___ giờ/tuần (đề xuất 4–6 giờ trong 3–4 tuần)
- Ai cử: ___

Không có nhãn người thì không đo được việc gộp tin, độ đúng của số liệu và A3, và D3 (cách tính điểm xếp hạng) vẫn chưa chốt được.

**Trả lời: tui gan nhan ne**

### Câu 9. Có thêm nút "Đã dùng trong…" không?

Nút này lưu tên tự khai, ID tin, mục đích (báo cáo tuần, họp, trả lời câu hỏi, khác) và thời điểm. Phần này nằm ngoài phạm vi lưu đã duyệt ngày 18/11.

- [ ] (a) Có. Thời hạn giữ: ___ (đề xuất giữ như hồ sơ A1, tới khi người dùng xóa)
- [x] (b) Không. Đo giá trị bằng phỏng vấn định kỳ

**Trả lời:**

---

## 3. Phạm vi kỹ thuật MVP

### Câu 10. Làm theo thứ tự nào?

- [x] (a) Theo bản phản biện: M0 vận hành thật → đo lường, A2, mức bằng chứng → A4, A5, bảng thực thể → A3, thực nghiệm gộp tin. **Đề xuất**
- [ ] (b) Theo [TODO.md](../TODO.md) cũ: A2 → A4 → A5 → A3, chưa làm mức bằng chứng và bảng thực thể
- [ ] (c) Khác:

**Trả lời: ket hop them vao bang TODO de thuc hien**

### Câu 11. Nhãn mức bằng chứng (E0–E4) hiện ở đâu?

- [x] (a) Chỉ dashboard trong MVP. **Đề xuất**, không đổi đầu ra chính thức
- [x] (b) Dashboard và Excel/email (đổi D2, BO phải duyệt)

Thang mức ở [mục H.4](market_intelligence_review.md#h4-thang-mức-bằng-chứng-code-gán-không-do-llm). Có muốn đổi tên hay gộp mức nào không?

**Trả lời: Tui muon them dau ra, dau ra co the la bat cu dieu gi co loi va value cho user**

### Câu 12. Bảng thực thể (đối thủ, chương trình, chính sách)

- Loại cần theo dõi: [ ] Chuỗi/trung tâm ở cữ [ ] Bệnh viện [ ] Chương trình chính sách nhà nước [ ] Thương hiệu sản phẩm [ ] Khác: ___
- Ai cung cấp hoặc duyệt danh sách: ___
- Có tên cụ thể nào bắt buộc phải có không: ___

Mặc định: đội dự án soạn nháp khoảng 30 thực thể từ `facts` đã có, rồi Khối Kinh doanh duyệt.

**Trả lời: cu duyet cho tui 30 ten nao do ban de xuat truoc nhe**

### Câu 13. Gộp tin khác ngôn ngữ

- [ ] (a) Chỉ thực nghiệm trên tập nhãn, chưa đổi runtime. Báo số đo rồi quyết sau. **Đề xuất**
- [x] (b) Đổi runtime nếu thực nghiệm đạt mức bạn đặt: gộp nhầm không quá ___ %, bỏ sót không quá ___ %

**Trả lời: ban de xuat cho tui de danh gia duoc nhe**

### Câu 14. Chatbot nên làm theo kiểu nào?

- [ ] (a) Code điều phối theo các công thức cố định (tóm tắt kỳ, so sánh, kiểm nhận định, luồng thông tin, câu hỏi còn mở). LLM chỉ hiểu câu hỏi và viết câu. **Đề xuất, đúng AGENTS.md**
- [x] (b) Thử agent để LLM tự gọi công cụ. Cần sửa quy tắc "LLM không có quyền gọi công cụ" trong AGENTS.md

So sánh ở [mục G.2](market_intelligence_review.md#g2-so-sánh-hai-phương-án).

**Trả lời: co the bo sung cac tool nhu tong hop bao cao, kiem chung thong tin, tom tat tin, con lai ban de xuat cho tui**

### Câu 15. Ngân sách LLM

Trần hiện tại: xử lý tin 10 USD/lượt; A3 0,50 USD/lượt (đã duyệt); câu hỏi chờ A4 tính vào hạn mức chatbot theo ngày.

- [ ] (a) Giữ nguyên. **Đề xuất**
- [ ] (b) Tăng hoặc giảm: ___
- Trần tổng mỗi tháng cho pilot (nếu có): ___ USD

**Trả lời: co the nang han muc neu co phat sinh nhe**

---

## 4. Vận hành, nguồn và email

### Câu 16. Ai chạy hệ thống thật trong pilot?

Hiện chưa có hai kỳ thật liên tiếp qua publish gate ([trạng thái MVP](mvp_status.md#việc-còn-thiếu)). Pilot cần dữ liệu mới mỗi tuần.

- Máy chạy Docker liên tục: [ ] Máy dev hiện tại [ ] Máy chủ nội bộ (cần IT) [ ] Khác: ___
- Người theo dõi lượt chạy hằng tuần: ___

**Trả lời: co roi ma, check lai coi**

### Câu 17. Có mở nguồn mới cho giai đoạn P1 không?

Mỗi nguồn vẫn phải duyệt riêng và rà điều khoản như quy trình hiện tại.

- [x] Cộng đồng tiếng Việt công khai (chỉ bài chính, không lấy bình luận)
- [x] Nguồn nghiên cứu (PubMed, ClinicalTrials.gov) cho technology radar
- [x] Web search API (đề xuất Tavily/Exa đang chờ DPO)
- [ ] Chưa mở thêm. **Mặc định**

**Trả lời:**

### Câu 18. Trong pilot, email gửi thật hay chỉ ghi outbox?

- [x] (a) Chỉ outbox; đội dự án chuyển file cho người pilot. **Mặc định**
- [ ] (b) Gửi SMTP thật. Cần D2, D5, máy chủ SMTP do IT cấp, và người nhận cấu hình trong biến môi trường

**Trả lời:**

---

## 5. Giao diện

### Câu 19. Giữ bố cục dashboard ngày 13/11 không?

- [ ] (a) Giữ. Phần mới chỉ thêm khối vào nhóm "Theo dõi thị trường". **Mặc định**, theo quyết định 16/11
- [x] (b) Cho phép làm thêm một trang mở đầu gọn cho người pilot (ví dụ mở thẳng vào "Cập nhật của tôi")

**Trả lời: cho phep hien thi them cac thong tin so lieu, cap nhat moi, tin gi dnag hot**

---

## Vòng 2. Đề xuất cho các câu bạn giao lại (19/11/2026)

### Phát hiện khi kiểm tra hệ thống và DB

| Phát hiện | Bằng chứng | Ảnh hưởng |
| --- | --- | --- |
| Service `pipeline` (thu thập 2 giờ/lần, xử lý và báo cáo tuần) **không chạy**. Chỉ có `dashboard`, `postgres`, `bge-m3` đang bật | `docker compose ps`; lượt thu thập cuối `held` lúc 12/11/2026 15:34 UTC | Câu 16: kho chưa có tin mới từ 12/11. Pilot cần bật lại `pipeline` |
| Tin lệch mạnh theo quốc gia | Tin hợp lệ đã xử lý: Nhật khoảng 524 (phần lớn câu hỏi Mamari), Hàn khoảng 193, Việt Nam 53, Đài Loan 47, Mỹ 22, Trung Quốc 11 | Câu 4: muốn đủ thông tin mọi thị trường thì phải bổ sung nguồn Việt Nam, Trung Quốc, Đài Loan trước |
| Thực thể trong `facts` chưa chuẩn hóa | Một chương trình có 3–4 tên (Hàn, Việt, biến thể); có thực thể vô nghĩa ("Người đăng", "Bài viết", "Cơ sở này") và tên người thật | Câu 12: cần bảng alias; loại tên cá nhân |
| Câu 3 (a) cần dữ liệu "đã dùng", nhưng câu 9 chọn không làm nút | Phiếu vòng 1 | Cần cách đo khác (hỏi lại) |

### Câu 13. Ngưỡng đổi runtime gộp tin (đề xuất)

Tập nhãn: 200 cặp tin có cosine 0,65–0,9, trong đó ít nhất 80 cặp khác ngôn ngữ. Bạn gán "cùng sự kiện" hoặc "khác sự kiện". Baseline là cách hiện tại (cosine ≥ 0,88).

Đổi runtime khi phương án mới đạt **cả ba**:

1. **Gộp nhầm ≤ 5%** (pairwise precision ≥ 0,95) và không tệ hơn baseline.
2. **Bỏ sót cặp khác ngôn ngữ ≤ 40%** (recall ≥ 0,60), và recall chung tăng ít nhất 15 điểm phần trăm so với baseline.
3. Kiểm tay top 10 của 4 kỳ gần nhất: không có tin nào bị gộp nhầm.

Lý do đặt lệch: gộp nhầm làm mất một tin và thổi phồng số nguồn độc lập, kéo theo sai điểm xếp hạng. Bỏ sót chỉ làm một sự kiện hiện hai lần.

### Câu 15. Hạn mức cho chatbot dạng agent (đề xuất)

| Tham số | Hiện tại | Đề xuất |
| --- | --- | --- |
| `chatbot.max_calls_per_answer` | 5 | 8 (agent cần thêm vòng gọi công cụ) |
| `chatbot.max_cost_usd_per_answer` | 0,05 | 0,10 |
| `chatbot.max_cost_usd_per_day` | 2 | 3 |
| Xử lý tin, A3 | 10 USD, 0,50 USD mỗi lượt | Giữ nguyên |

Khi chạm trần, hệ thống dừng và báo trên trang Vận hành. Muốn tăng tiếp thì sửa `config/pipeline.yaml` và ghi vào sổ quyết định.

### Câu 19. Trang "Tổng quan nhanh" (đề xuất)

- **Số liệu tuần:** tin mới, số liệu mới, số liệu thay đổi, số tin theo quốc gia (kèm câu nhắc nguồn đang lệch về Nhật, Hàn).
- **Cập nhật mới:** khối "Từ lần trước bạn xem" (A2) và "Điều đáng chú ý".
- **Đang được nhắc nhiều:** tin publish trong 7 ngày gần nhất, xếp theo số nhóm nguồn khác nhau, rồi số nguồn độc lập, rồi ngày đăng. Đây chỉ là thứ tự hiển thị, không đổi công thức xếp hạng D3. Câu nhắc: "nhắc nhiều không có nghĩa là quan trọng hay có nhu cầu lớn".

### Câu 12. 30 thực thể đề xuất (bạn duyệt)

Lấy từ `facts` trong DB, chọn thực thể xuất hiện ở ≥ 2 tin. Loại bỏ: tên quốc gia hay chủ đề chung (Hàn Quốc, IVF, Trung tâm ở cữ), từ vô nghĩa (Người đăng, Người hỏi, Bài viết, Cơ sở này) và **tên cá nhân**.

| # | Tên chuẩn | Loại | Quốc gia | Alias đã thấy trong dữ liệu |
| --- | --- | --- | --- | --- |
| 1 | Trung tâm ở cữ an tâm kiểu Seoul | Chương trình | Hàn Quốc | 서울형 안심 산후조리원; Chương trình trung tâm ở cữ an tâm kiểu Seoul |
| 2 | Trung tâm ở cữ công lập Hàn Quốc | Mô hình công lập | Hàn Quốc | 공공산후조리원; 전국 공공산후조리원; Trung tâm ở cữ công lập (tại/ở/trên toàn) Hàn Quốc |
| 3 | Trung tâm ở cữ công lập Seoul | Cơ sở công lập | Hàn Quốc | 서울 공공산후조리원; Trung tâm ở cữ công lập tại/ở Seoul |
| 4 | Trung tâm ở cữ công lập Taebaek | Cơ sở công lập | Hàn Quốc | 태백 공공산후조리원 |
| 5 | Trung tâm ở cữ công lập cho gia đình đa văn hóa | Chính sách | Hàn Quốc | Chính sách ưu tiên trung tâm ở cữ công lập cho gia đình đa văn hóa |
| 6 | Trung tâm ở cữ tư nhân Seoul | Nhóm cơ sở tư nhân | Hàn Quốc | 서울 민간 산후조리원; 산후조리원 tư nhân ở Seoul |
| 7 | Trung tâm ở cữ tư nhân Hàn Quốc (toàn quốc) | Nhóm cơ sở tư nhân | Hàn Quốc | Trung tâm ở cữ tư nhân trên toàn quốc; 산후조리원 일반실 전국 평균 |
| 8 | Trung tâm ở cữ tư nhân Gwangju | Nhóm cơ sở tư nhân | Hàn Quốc | |
| 9 | Chương trình hỗ trợ sức khỏe mẹ và trẻ sơ sinh | Chương trình | Hàn Quốc | 산모·신생아 건강관리 지원사업; 산모·신생아 건강관리 지원; Chương trình hỗ trợ quản lý sức khỏe mẹ và bé |
| 10 | Phiếu "Lần gặp đầu tiên" | Trợ cấp | Hàn Quốc | 첫만남이용권 |
| 11 | Trợ cấp đón con | Trợ cấp | Hàn Quốc | 아이맞이지원금 |
| 12 | Chương trình hỗ trợ chi phí ở cữ Gyeonggi | Trợ cấp | Hàn Quốc | |
| 13 | Nghị định thi hành Luật Sức khỏe bà mẹ trẻ em | Văn bản pháp luật | Hàn Quốc | 모자보건법 시행령; 모자보건법 시행령 별표 기준 |
| 14 | Bộ Y tế và Phúc lợi Hàn Quốc | Cơ quan | Hàn Quốc | Bộ Y tế Hàn Quốc; 보건복지부 |
| 15 | Chính quyền thành phố Seoul | Cơ quan | Hàn Quốc | 서울시 |
| 16 | Chính quyền tỉnh Gyeonggi | Cơ quan | Hàn Quốc | Gyeonggi |
| 17 | Merck Hàn Quốc | Doanh nghiệp | Hàn Quốc | |
| 18 | Cục Y tế Quốc dân Đài Loan | Cơ quan | Đài Loan | 國健署; Cơ quan y tế Đài Loan |
| 19 | Trung tâm ở cữ quận Nhân Vũ, Cao Hùng | Cơ sở | Đài Loan | Nhân Võ; Renwu, Kaohsiung |
| 20 | Saint Bella | Chuỗi ở cữ | Trung Quốc | 圣贝拉集团 |
| 21 | Cơ sở chăm sóc sau sinh Nhật Bản | Mô hình | Nhật Bản | 産後ケア施設 |
| 22 | Villa Mom | Cơ sở | Nhật Bản | |
| 23 | Bộ Y tế, Lao động và Phúc lợi Nhật Bản | Cơ quan | Nhật Bản | 厚生労働省 |
| 24 | Trợ cấp sinh con Nhật Bản | Trợ cấp | Nhật Bản | Trợ cấp sinh con; 出産育児一時金 |
| 25 | Medicaid hậu sản | Chính sách | Mỹ | |
| 26 | Zomee | Thương hiệu sản phẩm | Mỹ | The Zomee Mom Line; Perfect Fit Promise |
| 27 | Bộ Y tế Việt Nam | Cơ quan | Việt Nam | Bộ Y tế (khi quốc gia là Việt Nam) |
| 28 | Bảo hiểm y tế Việt Nam | Chính sách | Việt Nam | BHYT |
| 29 | Bệnh viện Mỹ Đức | Cơ sở | Việt Nam | |
| 30 | Trung tâm IVF Hồng Ngọc Yên Ninh | Cơ sở | Việt Nam | |

Nhận xét: 17/30 là Hàn Quốc vì dữ liệu đang lệch. Bạn có thể thay bằng tên Việt Nam hoặc Trung Quốc muốn theo dõi dù chưa có trong dữ liệu (ví dụ chuỗi ở cữ, bệnh viện có gói sau sinh). Alias tiếng gốc 보건복지부 (mục 14), 厚生労働省 (mục 23) và 出産育児一時金 (mục 24) là tên chính thức do tôi thêm vào, chưa thấy trong `facts`.

**Trả lời (duyệt, bỏ, thêm):**

## Sau khi trả lời

1. Đội dự án ghi các câu đã chốt vào [open_decisions.md](open_decisions.md), kèm người chốt và ngày.
2. Câu cần BO, DPO, IT hoặc Khối Kinh doanh duyệt được gom thành một danh sách để gửi đi.
3. Cập nhật [TODO.md](../TODO.md) theo thứ tự đã chọn ở câu 10.
