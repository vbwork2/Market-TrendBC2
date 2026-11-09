# Báo cáo tiến độ BC02 – Theo dõi xu hướng thị trường Ở cữ & Chăm sóc sau sinh

Kỳ báo cáo: 03/11 – 06/11/2026. Người thực hiện: Bùi Quang Vinh.
Tài liệu nguồn: BRD AI-RPT-BC02 v1.1, `docs/MVP_spec.md`, các bản rà soát ngày 04–06/11 và kết quả chạy trong `data/`.

> Ghi chú khi làm slide: các con số dưới đây là số đo thật trên máy local, trừ chỗ ghi rõ là "ước tính" hoặc "fixture".
> Hệ thống **chưa nghiệm thu** và **chưa có kỳ báo cáo thật nào được xuất bản**. Không làm tròn thành "đã hoàn thành".

---

## 1. Bài toán

**Nhu cầu nghiệp vụ (BRD):** Khối Kinh doanh cần nắm tin tức, dịch vụ, sản phẩm mới về **ở cữ** và **chăm sóc sau sinh** trong nước và quốc tế, nhưng hiện đang tìm tay, tốn thời gian, dễ sót và lẫn nhiều tin quảng cáo, kiêng cữ dân gian.

### Yêu cầu hệ thống

- Tự động thu thập tin công khai từ nhiều nguồn, 5 ngôn ngữ đầu vào (Việt, Anh, Trung, Hàn, Nhật).
- Lọc tin rác, tin cũ, tin lạc chủ đề; gộp tin trùng.
- AI tóm tắt bằng tiếng Việt, **chỉ dựa trên bài gốc**, luôn có link nguồn, gắn 1 trong 4 chiều thông tin: Dịch vụ mới, Nhu cầu khách hàng, Sản phẩm & công nghệ, Thị trường & chuyên môn.
- Xếp hạng theo độ mới và số nguồn độc lập; trừ điểm nguồn kém tin cậy.
- Gửi **Excel qua email hằng tuần**; người dùng xem, phản hồi và chọn tin dùng.

**Ràng buộc:** không đưa lời khuyên y khoa hay khuyến nghị chiến lược; tôn trọng robots.txt và điều khoản nguồn; không đăng nhập, không vượt CAPTCHA, không né chặn.

**Độ khó chính:** chủ đề rất hẹp. Báo chí tổng hợp có rất ít bài đúng chủ đề, nên phần lớn công sức nằm ở việc **tìm đúng nguồn** và **lọc đúng tin**, không nằm ở phần tóm tắt.

---

## 2. Hướng tiếp cận

### 2.1. Luồng xử lý end-to-end (6 bước theo BRD, cộng các bước bổ sung của MVP)

```text
Thu thập (2 giờ/lần) → Trích xuất → Lọc + gộp tin trùng → AI tóm tắt + kiểm chứng
→ Xếp hạng → [MVP] Cổng kiểm tra trước khi xuất bản → Excel + email hằng tuần
                                                    └→ [MVP] Dashboard nội bộ
```

### 2.2. Hai hướng triển khai

| Hướng | Nội dung | Vai trò |
| --- | --- | --- |
| **A – MVP (ưu tiên)** | BGE-M3 chạy local để gộp tin theo ngữ nghĩa + OpenAI `gpt-5.4-mini` để trích xuất và kiểm chứng | Đang làm, mục tiêu hoàn thành MVP |
| **B – Học từ nhãn người** | Bộ lọc local (classifier, SetFit) học từ nhãn của Khối Kinh doanh để giảm bỏ sót và chi phí | Làm sau, khi đã có đủ nhãn người |

Lý do chọn A trước: kho dữ liệu ban đầu chỉ có 103 bài và 2 ứng viên, chưa đủ dữ liệu để huấn luyện.

### 2.3. Lộ trình hướng A

A0 quan sát phễu dữ liệu → A1 bộ dữ liệu và nhãn → A2 nguồn và trích xuất → A3 lọc và gộp → A4 AI có bằng chứng → A5 vận hành thật.

### 2.4. Nguyên tắc

- **Đo trước, chỉnh sau:** không đổi ngưỡng, trọng số hay nguồn khi chưa có số đo.
- **Tách rõ:** test bằng dữ liệu mẫu (fixture), chạy thật và đánh giá bằng nhãn người là ba mức bằng chứng khác nhau.
- **Mọi nhận định AI phải truy được về đoạn văn trong bài gốc.**

---

## 3. Giải pháp đã triển khai

| Thành phần | Giải pháp | Trạng thái |
| --- | --- | --- |
| **Thu thập** | 4 luồng nguồn: RSS báo/website; web crawl qua sitemap và trang danh sách (Playwright cho trang cần JavaScript); search engine qua Bing News RSS theo từ khóa; cộng đồng công khai (Mamari QA, Hello Bacsi, MarryBaby). Chạy song song 16 nguồn, 2 giờ/lần, có hàng đợi link để lượt sau tải tiếp phần còn lại | Chạy thật được |
| **Tuân thủ** | robots.txt, 1 request / 2 giây / domain, dừng nguồn khi gặp 403, chờ theo 429, chặn địa chỉ nội bộ kể cả sau redirect, không lưu danh tính người bình luận | Có test kiểm chứng |
| **Ngày đăng** | Lấy theo thứ tự feed → meta HTML → JSON-LD; ghi nguồn gốc ngày; gắn cờ ngày tương lai | Chạy thật được |
| **Quan sát dữ liệu (EDA)** | Lệnh `eda` chỉ đọc: phễu theo nguồn, luồng, ngôn ngữ; thiếu trường; trùng lặp; sổ ghi lý do loại từng link | Đã chạy trên 2 kho |
| **Bộ dữ liệu đánh giá** | Bộ dữ liệu có đánh số phiên bản; AI chấm độ liên quan 0–3 theo rubric; nhập nhãn người khi có | Đã chạy với OpenAI thật |
| **Lọc và gộp** | F0 luật từ khóa (đối chứng); F1 luật + BGE-M3; F2 thêm AI chấm rubric; so sánh 2 cách gộp tin | Code xong; F1/F2 chờ BGE-M3 |
| **AI có bằng chứng** | Bài nguồn được chia thành đoạn có ID; model chỉ được trỏ tới ID, code tự lấy nguyên văn đoạn trích. Bước kiểm chứng riêng soát từng nhận định để bắt lỗi tên, số, ngày, nguồn và lời khuyên | Đã chạy thử thật |
| **Xếp hạng** | `D = 0,4·Độ liên quan + 0,3·Độ mới + 0,3·Số nguồn độc lập − Điểm trừ`; đa dạng hóa tối đa 2 tin mỗi chiều. Công thức gốc của BRD giữ làm phương án so sánh | Code xong, chờ BO chốt |
| **Cổng kiểm tra trước xuất bản** | Xét riêng từng scope: đủ 3 luồng nguồn có tin hợp lệ, 100% có link, lỗi AI dưới 10%. Không đạt thì giữ kỳ cũ | Đạt trên fixture |
| **Vận hành** | Tự xử lý lại bài lỗi hoặc bị hoãn; cache kết quả đã kiểm chứng; khóa dùng chung cho CLI, web và lịch chạy; sổ gửi email chống gửi trùng tuần | Code xong, có test |
| **Đầu ra** | Excel 2 sheet + email (hiện chỉ ghi vào thư mục outbox); dashboard Streamlit nội bộ | Chạy được trên fixture và bản demo |

---

## 4. Pipeline chấm điểm và rút xu hướng (trọng tâm)

Mục tiêu cuối của hệ thống là **rút ra xu hướng thị trường đáng tin cậy**. Xu hướng chỉ đúng khi mọi tầng trước nó đều đúng: thu đủ tin, lọc đúng chủ đề, gộp đúng sự kiện, chấm đúng độ liên quan và gán đúng chủ đề. Mục này mô tả từng tầng chấm điểm, ngưỡng đang dùng và cách đánh giá chất lượng của tầng đó.

> Mọi trọng số và ngưỡng dưới đây là **cấu hình khởi đầu** trong `config/pipeline.yaml` và domain pack, **chưa được tối ưu bằng thực nghiệm** và còn chờ BO chốt.

### 4.1. Sơ đồ pipeline: 9 tầng, mỗi tầng một "cửa"

```text
[1] Thu thập ──► [2] Sàng lọc sơ bộ ──► [3] Lọc chủ đề + tín hiệu thị trường (luật)
     │                (độ dài, tuổi tin)        (candidate / review / excluded)
     ▼
[4] Gộp tin theo sự kiện + đếm nguồn độc lập (BGE-M3)
     ▼
[5] AI trích xuất + chấm độ liên quan 0–3 + gán chiều, chủ đề, cờ
     ▼
[6] AI kiểm chứng từng nhận định với đoạn gốc ──► không đạt thì giữ lại, không xuất bản
     ▼
[7] Xếp hạng: D = 0,4R + 0,3F + 0,3S − P, đa dạng hóa theo chiều
     ▼
[8] Cổng xuất bản theo scope ──► không đạt thì giữ kỳ cũ
     ▼
[9] Đếm xu hướng theo tuần × chủ đề ──► Tăng / Giảm / Ổn định / Chưa đủ dữ liệu
```

| Tầng | Câu hỏi của tầng | Người/công cụ quyết định | Hiện trạng |
| --- | --- | --- | --- |
| 1. Thu thập | Có lấy được tin không? | Crawler + policy | Chạy thật |
| 2. Sàng lọc sơ bộ | Bài có đủ dài, đủ mới không? | Luật | Chạy thật |
| 3. Lọc chủ đề | Bài có nói về scope và có tín hiệu thị trường không? | Luật từ khóa | Chạy thật |
| 4. Gộp tin | Các bài có cùng một sự kiện không? Bao nhiêu nguồn độc lập? | BGE-M3 + luật | Chờ BGE-M3 |
| 5. Chấm độ liên quan | Tin có đáng cho Khối Kinh doanh đọc không? | OpenAI theo rubric | Đã chạy thật trên 103 bài |
| 6. Kiểm chứng | Nhận định có đúng bài gốc không? | OpenAI + code đối chiếu | Đã chạy thử thật trên 1 bài |
| 7. Xếp hạng | Tin nào lên đầu? | Công thức | Code xong, chạy trên fixture |
| 8. Cổng xuất bản | Kỳ này có đủ chất lượng để gửi không? | Luật | Đạt trên fixture |
| 9. Xu hướng | Chủ đề nào đang tăng hoặc giảm? | Đếm theo tuần | Chưa có dữ liệu thật |

### 4.2. Tầng 2–3: lọc bằng luật (rẻ, chạy offline)

**Tầng 2 – Sàng lọc sơ bộ:**

- Văn bản dưới **200 ký tự** → loại.
- Ngày đăng cũ hơn **42 ngày** → loại.
- Ngày đăng không đọc được → chuyển sang "cần rà soát" (không loại).
- URL không phải host public → loại.

**Tầng 3 – Lọc chủ đề và tín hiệu thị trường.** Chạy riêng cho từng scope, xét theo **từng đoạn văn**:

| Kết quả | Điều kiện |
| --- | --- |
| `candidate` – Ứng viên thị trường | Trong **cùng một đoạn** có từ khóa scope **và** từ khóa tín hiệu thị trường |
| `review` – Cần rà soát | Có từ khóa scope nhưng chưa thấy tín hiệu thị trường cùng đoạn |
| `excluded` – Ngoài luồng | Không có từ khóa scope |

- Ví dụ từ khóa scope Ở cữ: ở cữ, trung tâm hậu sản, confinement centre, postpartum hotel, 月子, 산후조리, 産後ケア施設.
- Ví dụ từ khóa scope Chăm sóc sau sinh: sau sinh, hậu sản, postpartum, lactation, 产后, 산후, 産後.

4 nhóm tín hiệu thị trường (dùng chung cho 2 scope, 5 ngôn ngữ):

| Nhóm tín hiệu | Ví dụ từ khóa |
| --- | --- |
| Dịch vụ / sản phẩm mới | ra mắt, khai trương, dịch vụ mới, launches, new service, 출시, 开业, 新サービス |
| Đầu tư / mở rộng | đầu tư, gọi vốn, mua lại, mở rộng, acquisition, funding, 투자, 融资, 買収 |
| Nhu cầu / giá | khảo sát, bảng giá, phí dịch vụ, survey, pricing, market size, 이용료, 市场规模, 料金 |
| Chính sách / chất lượng | chính sách, bảo hiểm, thu hồi, đình chỉ, regulation, recall, 보험, 补贴, 保険 |

Tầng này **chỉ tạo danh sách rút gọn, không phải kết luận**. Bài nghi quảng cáo hay kiêng cữ dân gian vẫn được giữ, sang các tầng sau thì bị gắn cờ và trừ điểm. Kết quả hiện tại trên 1.325 bài: 28 `candidate`, 61 `review`, 1.236 `excluded`.

### 4.3. Tầng 4: gộp tin và đếm nguồn độc lập

- **Gộp tin:** hai bài có vector BGE-M3 với độ tương đồng cosine **≥ 0,88** và cách nhau **không quá 30 ngày** được xếp vào cùng một tin (story).
- **Nguồn độc lập:** đếm số nhà xuất bản khác nhau trong tin, sau khi loại:
  - bài AI đánh giá là seeding hoặc quảng cáo trá hình;
  - bài đăng lại gần nguyên văn, tức độ trùng Jaccard **≥ 0,8** trên các cụm 5 ký tự (giữ bài đăng sớm nhất).
- Số nguồn độc lập dùng cho điểm S ở tầng 7: tin được nhiều báo độc lập đưa tin được xếp cao hơn.

### 4.4. Tầng 5: AI chấm độ liên quan theo rubric 0–3

Mỗi tin gửi AI tối đa 3 bài. Hạn mức: 25 tin/scope/kỳ, 2 lượt gọi/tin (trích xuất + kiểm chứng), tối đa 120 lượt và 5 USD/kỳ.

**Rubric (dùng chung cho AI và người gán nhãn).** Câu hỏi chấm: *"Tin này có cho Khối Kinh doanh biết điều mới về thị trường [scope] hay không?"*

| Điểm | Ý nghĩa | Dấu hiệu |
| --- | --- | --- |
| **3** | Liên quan trực tiếp, đáng đọc | Mô hình, gói dịch vụ, sản phẩm mới; số liệu thị trường; chính sách; thay đổi rõ về nhu cầu khách hàng |
| **2** | Liên quan, có thông tin hữu ích | Có chi tiết cụ thể nhưng không phải điều mới, hoặc phạm vi hẹp |
| **1** | Chạm chủ đề | Nhắc thoáng qua, hoặc nội dung chung chung không dùng được |
| **0** | Không liên quan | Lạc chủ đề, tin rác, từ khóa trùng nghĩa khác |

Quy tắc chấm:

- Chấm theo nội dung, không theo tên nguồn.
- Chấm **độ liên quan**, không chấm độ tin cậy. Độ tin cậy xử lý bằng cờ riêng.
- **Phân vân giữa hai mức thì chọn mức thấp hơn.**
- Quảng cáo trá hình và kiêng cữ dân gian vẫn được chấm, sau đó gắn cờ `unreliable_source`.
- Một tin có thể thuộc cả 2 scope; khi đó chấm riêng cho từng scope.

Ngoài điểm, AI trả về theo schema JSON cố định:

| Trường | Nội dung | Dùng cho |
| --- | --- | --- |
| `dimension` | 1 trong 4 chiều thông tin | Đa dạng hóa top tin; thống kê theo chiều |
| `topics` | 0–3 chủ đề, **chỉ được chọn trong danh sách cố định** của scope | **Đếm xu hướng (tầng 9)** |
| `country` | Thị trường bài viết nói tới (không phải nước của tờ báo) | Thống kê theo quốc gia |
| `flags` | `unreliable_source`, "Cần kiểm tra" | Điểm trừ P; cảnh báo người đọc |
| `seeding_urls` | Bài nghi seeding | Loại khỏi số nguồn độc lập |
| `contradictions` | Số liệu mâu thuẫn giữa các bài, kèm trích dẫn | Gắn cờ, hiển thị đủ các giá trị |
| `claims` | Các nhận định, mỗi nhận định trỏ tới **ID đoạn văn gốc** | Kiểm chứng ở tầng 6 |

Danh sách chủ đề xu hướng (Khối Kinh doanh cần rà soát):

| Ở cữ | Chăm sóc sau sinh |
| --- | --- |
| Giá và gói dịch vụ | Sức khỏe tinh thần sau sinh |
| Mô hình ở cữ mới (khách sạn, tại nhà, ngắn ngày) | Phục hồi thể chất, sàn chậu |
| Chính sách và quy định | Nuôi con bằng sữa mẹ |
| Đầu tư, mở rộng chuỗi | Chăm sóc tại nhà, doula |
| Nhu cầu và trải nghiệm khách hàng | Công nghệ, ứng dụng, femtech |
| Nhân sự và chuyên môn chăm sóc | Chính sách, bảo hiểm, chế độ |
| An toàn, chất lượng, sự cố | Đầu tư và thị trường |

### 4.5. Tầng 6: kiểm chứng từng nhận định

1. Bài gốc được chia thành các đoạn khoảng 240 ký tự, mỗi đoạn có ID (ví dụ `s0.p1`).
2. AI chỉ được ghi ID làm bằng chứng. **Code** kiểm tra ID có thật, thuộc đúng URL, rồi tự lấy nguyên văn đoạn trích. AI không được tự gõ lại câu trích.
3. Một lượt AI riêng (verifier) soát **từng nhận định**, tìm 6 loại lỗi: sai thực thể, sai số, sai ngày, sai nguồn, không có căn cứ, đưa lời khuyên.
4. Thiếu nhận định, ID lạ, sai nguồn hoặc có lỗi → **cả bản tóm tắt bị giữ lại**, không xuất bản, và vẫn tính vào tỷ lệ lỗi.

### 4.6. Tầng 7: công thức xếp hạng

```text
D = 0,4 × R + 0,3 × F + 0,3 × S − P

R (độ liên quan)    = điểm rubric / 3                         → 0 … 1
F (độ mới)          = 0,5 ^ (số ngày tuổi / 14)                → giảm một nửa sau mỗi 14 ngày
S (nguồn độc lập)   = min(1, ln(1 + số nguồn) / ln(1 + 5))     → bão hòa ở 5 nguồn
P (điểm trừ)        = 0,1 nếu nguồn hạng C; + 0,3 nếu có cờ unreliable_source
```

- Tin có độ liên quan 0 không vào danh sách xếp hạng.
- Thiếu ngày đăng thì F = 0 và tin bị gắn cờ.
- **Đa dạng hóa (MMR, λ = 0,7):** tối đa 2 tin mỗi chiều thông tin, để top 5 không bị một loại tin chiếm hết.
- Email lấy top 5; dashboard và Excel hiển thị đầy đủ theo thứ tự điểm.
- Công thức gốc của BRD (`F + S − P`, không có R) được giữ làm phương án V1 để so sánh.

**Nguồn gốc công thức (cần nói rõ trên slide):**

| Phần | Nguồn gốc | Đã kiểm chứng chưa |
| --- | --- | --- |
| Khung `F + S − P` (độ mới + số nguồn độc lập − điểm trừ nguồn kém tin cậy) | **BRD Mục 3.5, FR-06**. BRD không cho trọng số hay công thức cụ thể | Chưa |
| Thêm R (độ liên quan) | **MVP tự thêm**, lệch BRD, chờ BO chốt (D3). Lý do: nếu không có R, tin mới và nhiều nguồn nhưng lạc chủ đề vẫn có thể lên top | Chưa |
| Trọng số 0,4 / 0,3 / 0,3; bán rã 14 ngày; bão hòa ở 5 nguồn; điểm trừ 0,1 / 0,3; MMR λ = 0,7 | **Giả định thiết kế ban đầu.** Tài liệu không ghi lý do chọn từng con số, cũng không có paper hay thực nghiệm làm căn cứ | **Chưa.** Sẽ kiểm chứng ở thí nghiệm E5. Lập luận thiết kế và lộ trình nghiên cứu ở Mục 4.10 |

Kế hoạch kiểm chứng (E5): trên cùng tập khoảng 300 nhãn người, so 5 phương án xếp hạng: V0 mới nhất trước; V1 công thức BRD với trọng số bằng nhau; V2 công thức hiện tại; V3 Reciprocal Rank Fusion; V4 thêm đa dạng hóa. Chỉ số so sánh: NDCG@10, P@5, số tin điểm 0 trong top 5. Chỉ đổi công thức khi phương án mới tốt hơn trên tập kiểm tra.

**Ví dụ tính điểm** (tin giả định để minh họa, không phải tin thật):

| | Tin A | Tin B |
| --- | --- | --- |
| Mô tả | Chuỗi ở cữ ra mắt gói mới, 3 báo độc lập đưa tin, 7 ngày tuổi, nguồn hạng B | Bài quảng cáo trá hình, 1 nguồn, 21 ngày tuổi, nguồn hạng C |
| Điểm rubric | 3 → R = 1,00 | 2 → R = 0,67 |
| F | 0,5^(7/14) = 0,71 | 0,5^(21/14) = 0,35 |
| S | ln 4 / ln 6 = 0,77 | ln 2 / ln 6 = 0,39 |
| P | 0 | 0,1 + 0,3 = 0,4 |
| **D** | 0,40 + 0,21 + 0,23 = **0,84** | 0,27 + 0,11 + 0,12 − 0,40 = **0,09** |

### 4.7. Tầng 8: cổng xuất bản (xét riêng từng scope)

| Điều kiện | Ngưỡng |
| --- | --- |
| Có tin hợp lệ | Có ít nhất 1 tin độ liên quan > 0 và đã qua kiểm chứng |
| Link nguồn | 100% tin có link |
| Lỗi AI | Dưới 10% |
| Độ phủ nguồn | Đủ **3 luồng** (RSS, web crawl, search) có bài nằm trong tin đã xác minh |

Scope không đạt thì giữ báo cáo kỳ cũ và ghi lý do. Không có nút bỏ qua cổng.

### 4.8. Tầng 9: rút xu hướng

**Cách đếm:** với mỗi scope, đếm số **tin đã xuất bản** theo **tuần × chủ đề** (chủ đề do AI gán ở tầng 5). Một tin chạy lại nhiều lần trong cùng tuần chỉ tính một lần.

**Cách gắn nhãn:** so tuần mới nhất với **trung bình 4 tuần trước** (gọi là "nền"):

| Nhãn | Điều kiện |
| --- | --- |
| Chưa đủ dữ liệu | Có dưới **8 tuần** quan sát (chỉ hiện số đếm) |
| **Tăng** | Tuần mới ≥ **3 tin** **và** ≥ **1,5 lần** nền |
| **Giảm** | Nền > 0 **và** tuần mới × 1,5 ≤ nền |
| Ổn định | Các trường hợp còn lại |

Mỗi tín hiệu kèm tối đa 3 link ví dụ và số tin theo quốc gia để người dùng đối chiếu.

**Ví dụ:** chủ đề "Mô hình ở cữ mới" có 4 tuần trước lần lượt 2, 1, 2, 3 tin, nên nền = 2.

- Tuần này có 4 tin: 4 ≥ 3 và 4 ≥ 1,5 × 2 = 3 → **Tăng**.
- Tuần này có 1 tin: 1 × 1,5 = 1,5 ≤ 2 → **Giảm**.
- Tuần này có 2 tin → **Ổn định**.

**Giới hạn cần nói rõ trên slide:**

- Đây là **đếm số tin**, không phải phân tích chuyên sâu. Hệ thống không đưa kết luận hay khuyến nghị.
- Cần ít nhất 8 kỳ xuất bản thật, tức khoảng 2 tháng sau kỳ thật đầu tiên, mới bắt đầu gắn nhãn Tăng/Giảm.
- Hiện **chưa có kỳ xuất bản thật** nên trang Xu hướng đang ở trạng thái "Chưa đủ dữ liệu".

### 4.9. Đánh giá chất lượng: lỗi tích lũy qua các tầng

Lỗi ở tầng trước **dồn xuống** tầng sau:

```text
Thu thiếu ─► Lọc bỏ sót ─► Gộp nhầm ─► Chấm sai điểm / gán sai chủ đề ─► Xu hướng sai
```

Ví dụ: nếu tầng 3 bỏ sót 30% tin về "Giá và gói dịch vụ", số đếm của chủ đề này sẽ thấp hơn thực tế và có thể bị gắn nhãn "Giảm" sai. Vì vậy phải **đo chất lượng từng tầng**, không chỉ nhìn kết quả cuối.

| Tầng | Cách đánh giá | Công thức / tiêu chí | Mục tiêu đề xuất |
| --- | --- | --- | --- |
| 3. Lọc | Người chấm cả bài được giữ và mẫu bài bị loại | Recall = TP / (TP + FN); Precision = TP / (TP + FP) | Recall ≥ 95% |
| 4. Gộp | Người đánh dấu các cặp bài cùng sự kiện | B-Cubed F1; số tin trùng trong top 20 | 0 tin trùng trong top 20 |
| 5. Chấm điểm | So điểm AI với điểm người trên cùng rubric | Độ đồng thuận AI–người; F1 theo scope; macro-F1 cho 4 chiều | Chốt sau vòng đo đầu |
| 5. Gán chủ đề | Người kiểm tra chủ đề AI gán | Precision/Recall từng chủ đề | Chốt sau vòng đo đầu |
| 6. Kiểm chứng | Người đọc nhận định và đoạn gốc | Nhận định có căn cứ / tổng nhận định; lỗi tên, số, ngày | ≥ 95%; 0 lỗi nghiêm trọng |
| 7. Xếp hạng | Người chấm độ hữu ích của top 10 | P@5 (tin điểm ≥ 2 trong top 5); NDCG@10 với gain = 2^điểm − 1 | P@5 ≥ 80%; NDCG@10 ≥ 0,80 |
| 9. Xu hướng | Chuyên gia Khối Kinh doanh xác nhận các tín hiệu Tăng/Giảm | Tỷ lệ tín hiệu được xác nhận | Cần 8–12 tuần dữ liệu |

**Quy trình gán nhãn chuẩn (ground truth):**

1. Khối Kinh doanh chốt rubric 0–3 ở trên.
2. **2 người chấm độc lập** trên cùng mẫu; phân xử chỗ bất đồng; báo độ đồng thuận (Krippendorff alpha).
3. Cỡ mẫu đề xuất: khoảng 150 lượt chấm/scope (300 tổng); có thể bắt đầu với 40 tin/scope.
4. Thu dữ liệu 6 tuần: **4 tuần đầu để chỉnh** cấu hình, **2 tuần cuối để kiểm tra**. Các bài cùng sự kiện phải nằm cùng một phía, tránh "lộ đề".
5. Mọi phương án mới (luật, ngưỡng, trọng số, prompt) được so với phương án hiện tại trên **cùng tập kiểm tra**. Chỉ áp dụng khi tốt hơn rõ ràng và không làm tăng tin điểm 0 trong top 5.

**Nguyên tắc:** nhãn do AI chấm chỉ là dự đoán, **không dùng làm đáp án**. Khi chưa có nhãn người, các số đo chất lượng ghi N/A, không ghi 100%.

### 4.10. Cơ sở thiết kế công thức xếp hạng và hướng nghiên cứu tiếp

**Hiện trạng:** chưa có bằng chứng thực nghiệm nào cho thấy công thức là đúng hay tốt nhất. Mục này **giải thích vì sao công thức có dạng như vậy**, chỉ ra **các giả định ngầm** bên trong nó và cách **biến mỗi giả định thành giả thuyết kiểm chứng được**.

Các lập luận dưới đây là **cách hiểu thiết kế được dựng lại sau**, không có sẵn trong tài liệu gốc. Các nguồn dẫn là phương pháp kinh điển trong ngành truy hồi thông tin, dùng làm căn cứ cho **dạng** công thức. Chúng **không chứng minh các con số** của BC02.

#### a) Bắt đầu từ câu hỏi nghiệp vụ

Mục tiêu xếp hạng: *"Tin nào đáng để Khối Kinh doanh đọc trước trong tuần này?"* Theo BRD, giá trị của một tin gồm các yếu tố:

| Yếu tố | Câu hỏi | Thành phần |
| --- | --- | --- |
| Đúng chủ đề | Tin có nói về thị trường ở cữ / sau sinh không? | R (MVP thêm) |
| Mới | Tin còn mang tính thời sự không? | F (BRD) |
| Được xác nhận / quan trọng | Có nhiều nguồn độc lập cùng đưa tin không? | S (BRD) |
| Đáng tin | Có phải quảng cáo trá hình, kiêng cữ dân gian, nguồn kém tin cậy? | P (BRD) |

#### b) Lý do chọn từng dạng hàm

| Lựa chọn | Lý do | Căn cứ tham khảo | Phương án thay thế cần thử |
| --- | --- | --- | --- |
| **Cộng tuyến tính có trọng số** | Dễ giải thích cho người dùng vì sao tin đứng đầu; chỉ có 3 tham số nên khó quá khớp khi ít nhãn; sau này học được trọng số bằng learning-to-rank | Kết hợp điểm kiểu CombSUM (Fox & Shaw, TREC 1994); mô hình tuyến tính theo đặc trưng (Metzler & Croft, *Information Retrieval* 2007) | **Nhân** R×F×S: một thành phần bằng 0 kéo cả tin về 0 (ví dụ thiếu ngày đăng thì F = 0). **RRF**, cộng theo thứ hạng, không cần chuẩn hóa (Cormack và cộng sự, SIGIR 2009) |
| **R = điểm / 3** | Đưa rubric 0–3 về thang 0–1. Giả định khoảng cách giữa các bậc đều nhau | — | Thang lũy thừa (2^điểm − 1) / 7, giống cách NDCG tính gain, để tin điểm 3 vượt hẳn điểm 2 |
| **F giảm theo hàm mũ, bán rã 14 ngày** | Giá trị tin giảm dần theo thời gian; hàm mũ chỉ có 1 tham số dễ hiểu (sau 14 ngày còn một nửa). 14 ngày ≈ 2 kỳ báo cáo tuần; ở mốc 42 ngày (giới hạn tuổi tin) F còn 0,125, nên hai ngưỡng ăn khớp nhau | Ưu tiên tài liệu mới bằng phân phối mũ theo tuổi (Li & Croft, CIKM 2003; Efron & Golovchinsky, SIGIR 2011) | Bán rã 7, 21, 28 ngày; giảm tuyến tính; giảm theo bậc từng tuần |
| **S theo log, bão hòa ở 5 nguồn** | Lợi ích giảm dần: nguồn thứ 2 thêm nhiều bằng chứng hơn nguồn thứ 10; tránh tin đăng lại hàng loạt chiếm top | Giới hạn mức tăng kiểu bão hòa tần suất của BM25 (Robertson & Zaragoza 2009); xếp hạng "hot" của các trang tin cũng dùng log số phiếu kết hợp thời gian | S = n/(n+k); mốc bão hòa 3 hoặc 10; đếm tuyến tính |
| **P là phép trừ, không loại tin** | BRD yêu cầu "trừ điểm" nguồn kém tin cậy; quy tắc dự án giữ tin quảng cáo, kiêng cữ để gắn cờ, không xóa | BRD Mục 3.5 | Nhân hệ số phạt (ví dụ × 0,5); hạ xuống cuối danh sách |
| **Đa dạng hóa MMR (λ = 0,7), tối đa 2 tin mỗi chiều** | Tránh top 5 toàn tin cùng một loại | MMR (Carbonell & Goldstein, SIGIR 1998) | Không đa dạng hóa; chỉ giới hạn số tin mỗi chiều |
| **Trọng số 0,4 / 0,3 / 0,3** | R nặng nhất vì đúng chủ đề là điều kiện tiên quyết; F và S ngang nhau vì BRD liệt kê ngang hàng; tổng bằng 1 nên D nằm trong khoảng −0,15 đến 1 | **Không có căn cứ thực nghiệm** | Trọng số bằng nhau; dò lưới trên tập chỉnh; học từ nhãn |

#### c) "Tỷ giá" ngầm giữa các thành phần

Cách hữu ích nhất để soi một công thức có trọng số là quy đổi các thành phần về cùng một đơn vị. Ở đây lấy đơn vị là **1 bậc rubric** (= 0,4 / 3 ≈ 0,133 điểm D):

| Thay đổi | Tương đương |
| --- | --- |
| Tin già thêm khoảng **12 ngày** (tính từ khi mới đăng) | Mất **1 bậc** rubric |
| Từ 1 lên 2 nguồn độc lập | Thêm khoảng **0,5 bậc** |
| Từ 1 lên 5 nguồn độc lập | Thêm khoảng **1,4 bậc** |
| Nguồn hạng C (−0,1) | Mất khoảng **0,75 bậc** |
| Cờ nguồn kém tin cậy (−0,3) | Mất khoảng **2,25 bậc** |

Từ đó công thức đang ngầm khẳng định những điều **cần Khối Kinh doanh xác nhận**:

1. Tin điểm 3 đăng cách đây 42 ngày ≈ tin điểm 1 đăng hôm nay (0,554 so với 0,549, cùng có 1 nguồn).
2. Tin điểm 2 đăng hôm nay (0,683) đứng trên tin điểm 3 đăng 3 tuần trước (0,622).
3. Tin điểm 3 bị gắn cờ quảng cáo (0,516) đứng **dưới** tin điểm 1 không bị gắn cờ (0,549). Mức phạt có thể đang quá nặng.

Nếu người dùng không đồng ý với các so sánh này, nghĩa là trọng số chưa phản ánh đúng giá trị nghiệp vụ.

#### d) Giả thuyết nghiên cứu cần kiểm chứng

| Mã | Giả thuyết | Cách kiểm chứng |
| --- | --- | --- |
| H1 | Thêm R giúp xếp hạng tốt hơn công thức BRD (V2 > V1) | NDCG@10, P@5 trên tập kiểm tra |
| H2 | Bán rã 14 ngày tốt hơn 7 hoặc 28 ngày | Dò tham số trên tập chỉnh, xác nhận trên tập kiểm tra |
| H3 | Log bão hòa tốt hơn đếm tuyến tính số nguồn | So số tin đăng lại hàng loạt trong top 10 và NDCG@10 |
| H4 | Phạt 0,3 không làm mất tin hữu ích | Tỷ lệ tin bị gắn cờ nhưng người chấm ≥ 2 |
| H5 | MMR tăng độ phủ 4 chiều mà không giảm P@5 | Số chiều trong top 5; P@5 |
| H6 | Cộng có trọng số tốt hơn RRF (V2 so với V3) | NDCG@10 |

#### e) Lộ trình nghiên cứu: từ không cần nhãn đến cần nhiều nhãn

| Bước | Việc | Cần gì | Kết quả |
| --- | --- | --- | --- |
| 1. Phân tích độ nhạy | Đổi từng tham số (trọng số ±0,1; bán rã 7/14/28; mốc bão hòa 3/5/10; phạt 0,1–0,3), đo mức thay đổi của top 5 (tỷ lệ trùng top 5, Kendall tau) | Tin thật đã qua AI; **không cần nhãn** | Biết tham số nào thật sự ảnh hưởng thứ hạng, tập trung nghiên cứu vào đó |
| 2. Hỏi ý kiến theo cặp | Đưa 20–30 cặp tin cho Khối Kinh doanh chọn "tin nào nên đứng trên"; đo tỷ lệ công thức chọn giống người | Khoảng 1 giờ của người dùng | Kiểm tra trực tiếp các "tỷ giá" ở mục c); hiệu chỉnh trọng số sơ bộ |
| 3. Thí nghiệm E5 | So V0–V4 bằng NDCG@10, P@5, số tin 0 điểm trong top 5; dò trọng số trên 4 tuần chỉnh, kiểm tra trên 2 tuần giữ riêng; khoảng tin cậy bằng bootstrap theo tuần | Khoảng 300 nhãn người, 6 tuần dữ liệu | Chọn công thức có bằng chứng |
| 4. Học trọng số (learning-to-rank) | Học trọng số tuyến tính từ nhãn và phản hồi Hữu ích / Chọn dùng; vẫn giữ dạng tuyến tính để dễ giải thích | Đủ nhãn và phản hồi qua nhiều kỳ | Trọng số học từ dữ liệu thay cho giả định |
| 5. Theo dõi khi vận hành | Theo dõi P@5 và tỷ lệ "Chọn dùng" trong top 5 mỗi tuần | Dashboard phản hồi | Phát hiện khi công thức xuống cấp |

#### f) Lưu ý thiết kế thí nghiệm: tránh "tự chấm bài mình"

R lấy từ **điểm AI chấm theo rubric độ liên quan**. Nếu E5 cũng dùng **cùng loại nhãn độ liên quan** làm đáp án, V2 (có R) sẽ thắng gần như mặc nhiên, và thí nghiệm không chứng minh được gì. Vì vậy nhãn dùng để đánh giá xếp hạng nên là **mức hữu ích tổng thể** do người chấm, có xét cả độ mới, độ tin cậy và giá trị nghiệp vụ, **tách khỏi** nhãn độ liên quan dùng để tính R.

---

## 5. Hệ thống số đo và ý nghĩa của từng số đo

Mỗi công đoạn có số đo riêng, nhờ đó biết lỗi nằm ở đâu: thu thiếu, lọc sai, gộp nhầm hay tóm tắt sai.

| Công đoạn | Số đo | Trả lời câu hỏi | Mục tiêu đề xuất (chờ BO chốt) |
| --- | --- | --- | --- |
| Thu thập | Phễu: link phát hiện → tải → lưu; bài hữu ích mới theo nguồn; chi phí / sự kiện | Nguồn hoặc từ khóa nào thật sự mang thêm tin? | — |
| Trích xuất | Precision/Recall/F1 văn bản; tỷ lệ đúng ngày đăng | Có lấy đúng nội dung và đúng ngày không? | 100% có link; ngày thiếu phải gắn cờ |
| Lọc | Precision, **Recall**, WSS@95 (khối lượng đọc tay tiết kiệm được) | Bỏ sót bao nhiêu tin tốt, lọt bao nhiêu tin rác? | Recall ≥ 95% |
| Gộp tin | Pairwise P/R, B-Cubed F1, số tin trùng trong top 20 | Có gộp nhầm 2 sự kiện khác nhau không? | 0 tin trùng trong top 20 |
| Xếp hạng | NDCG@10, Precision@5, số tin điểm 0 trong top 5 | 5 tin đầu có đáng đọc không? | P@5 ≥ 80%, NDCG@10 ≥ 0,80 |
| Tóm tắt | Tỷ lệ nhận định có bằng chứng; lỗi tên/số/ngày | AI có bịa thông tin không? | ≥ 95% nhận định có nguồn hỗ trợ; 0 lỗi nghiêm trọng |
| Toàn luồng | Số kỳ giao thành công; USD / tin hữu ích; phút rà soát tay | Hệ thống có đáng dùng, có bền không? | 2 kỳ liên tiếp không can thiệp tay |

**Điểm quan trọng:** các số đo chất lượng (precision, recall, NDCG) cần **nhãn của người** làm đáp án chuẩn. Nhãn do AI chấm chỉ là dự đoán, không dùng làm đáp án. Hiện chưa có nhãn người nên các số này **chưa tính được**. Hệ thống ghi N/A, không ghi 100%.

---

## 6. Kết quả số đo

### 6.1. Thu thập: dữ liệu tăng mạnh sau khi mở rộng nguồn và sửa bộ thu thập

| Chỉ số | Lượt 04/11 (23 nguồn RSS) | Lượt 05/11 (48 nguồn, 3 luồng) |
| --- | ---: | ---: |
| Link mới phát hiện | 4.006 | 9.301 |
| Bài được tải | **3** | **1.555** |
| Bài mới lưu | 2 | 1.200 |
| Link chuyển sang lượt sau | không có cơ chế | 756 |
| Thời gian chạy | — | 18 phút 27 giây |
| Bài thiếu ngày đăng | — | 0 (1.030 từ feed, 169 từ meta HTML, 1 từ sitemap) |

Phễu theo luồng, lượt 05/11:

| Luồng | Nguồn | Link | Lưu | Tỷ lệ lưu | Lý do loại chính |
| --- | ---: | ---: | ---: | ---: | --- |
| RSS báo/website | 30 | 4.452 | 1.104 | 24,8% | Quá cũ: 2.673 |
| Web crawl (sitemap) | 13 | 4.679 | 71 | 1,5% | Lạc chủ đề: 3.882 |
| Search engine (Bing News) | 5 | 170 | 25 | 14,7% | Quá cũ: 97 |

Lượt cộng đồng 06/11 (4 nguồn): 148 link, **7 bài mới** (đều từ Mamari QA). Nguồn Việt Nam đọc được nhưng chưa có bài đủ mới.

**Kho demo hiện tại** (bản sao, đọc ngày 06/11):

- **1.325 bài** từ 31 nguồn có bài; trước đây kho chính chỉ có 103 bài, tức tăng khoảng 13 lần.
- 10.139 link trong hàng đợi.
- Ngôn ngữ: Việt 760 · Hàn 254 · Anh 197 · Trung 93 · Nhật 21.
- Bộ lọc luật: **28 ứng viên (2,1%)**, 61 cần xem (4,6%), 1.236 bị loại (93,3%).
- Gợi ý scope theo từ khóa: Chăm sóc sau sinh 88 bài, Ở cữ 34 bài.

### 6.2. Rà soát nguồn và bộ thu thập

- Rà soát code bộ thu thập: phát hiện **3 lỗi mức P1** (robots trả trang lỗi bị hiểu là cho phép cào; IP viết tắt như `127.1` lọt qua bước chặn địa chỉ nội bộ; có đường chạy vượt kiểm soát phê duyệt) và **4 lỗi P2** (feed lỗi bị coi là feed rỗng, mất ngày đăng ở web crawl, một bài lỗi làm treo cả lượt chạy, thiếu luồng nguồn). **Đã sửa tất cả, mỗi lỗi có test hồi quy.**
- Kiểm tra nguồn CDC và NHK (tưởng do lỗi đọc ngày): CDC có 1.844 mục, mới nhất ngày 22/09; NHK có 264 mục, mới nhất ngày 08/08. Nguyên nhân là **feed không còn cập nhật**, không phải lỗi parser.
- Rà 5 nền tảng mạng xã hội (Naver Cafe, Reddit, Xiaohongshu, Mamari QA, Douyin): **chưa nền tảng nào đủ điều kiện pháp lý để bật chính thức**. Mamari QA đang chạy thử theo cho phép của người dùng.

### 6.3. AI chấm độ liên quan (A1), chạy OpenAI thật

- Đã chấm **206 lượt** (103 bài × 2 scope).

| Scope | Điểm 0 | Điểm 1 | Điểm 2 | Điểm 3 |
| --- | ---: | ---: | ---: | ---: |
| Chăm sóc sau sinh | 95 | 6 | 1 | 1 |
| Ở cữ | 96 | 6 | 0 | 1 |

- Cải tiến prompt: ở **v1**, 24/24 kết quả đúng định dạng nhưng **chỉ 1/24 có trích dẫn khớp bài gốc**. Sang **v2**, model chỉ được chọn ID đoạn văn và code tự lấy nguyên văn, nên lỗi trích dẫn sai nguồn bị loại ngay từ thiết kế.
- Chi phí: tổng **0,57 USD / 268 request** (gồm cả các lần thử); riêng nhãn hợp lệ 0,44 USD, khoảng **0,002 USD / lượt chấm**.
- Cache: chạy lại toàn bộ 206 lượt tốn **0 request, 0 USD**.
- Lưu ý: 100/103 bài là dữ liệu cũ, thiếu metadata, nên phân bố trên chưa đại diện cho kho mới.

### 6.4. AI tóm tắt có bằng chứng (A4), chạy thử thật

- Trên 1 bài thật: 2 request, **0,0118 USD**; **7 nhận định qua bước kiểm chứng**, 19 vị trí bằng chứng truy được về đoạn gốc.
- Prompt qua 6 phiên bản. Các lỗi phát hiện và đã chặn: model tự gõ lại câu trích dẫn; bước kiểm chứng cho qua trích dẫn không khớp nguồn; model ghép nhiều ID vào một bằng chứng.
- Ước tính chi phí một kỳ (chưa đo): tối đa 25 tin × 2 scope × khoảng 0,012 USD ≈ **0,6 USD/kỳ**, dưới hạn mức 5 USD/kỳ trong cấu hình.

### 6.5. Chất lượng phần mềm

| Mốc | Số test tự động đạt |
| --- | ---: |
| 05/11 | 198 |
| 06/11 (sau EDA) | 253 |
| 06/11 (sau A1–A3) | 272 |
| 06/11 (sau A4–A5) | **294** |

- Kiểm tra code (Ruff, mypy), cấu hình 2 scope và chạy thử E2E bằng fixture đều đạt: cả 2 scope qua cổng kiểm tra, sinh Excel 2 sheet và email vào outbox.
- Test không gọi mạng thật.

### 6.6. Tiến độ theo bước

| Bước | Trạng thái |
| --- | --- |
| A0 – Quan sát phễu dữ liệu | ✅ Xong |
| A1 – Bộ dữ liệu + nhãn | 🟡 Có nhãn AI; **thiếu nhãn người** |
| A2 – Nguồn + trích xuất | 🟡 Đã sửa ngày đăng, đã kiểm nguồn; chờ duyệt Naver/web search API |
| A3 – Lọc + gộp | 🟡 Code và luật F0 xong; F1/F2 **chờ BGE-M3** |
| A4 – AI có bằng chứng | 🟡 Code xong, chạy thử thật đạt trên 1 bài; chưa đo trên mẫu lớn |
| A5 – Vận hành thật | 🟡 Code xong; **chưa có 2 kỳ thật liên tiếp** |

---

## 7. Đánh giá và kết luận

### Đã đạt

1. **Bộ thu thập từ gần như không dùng được thành dùng được:** từ 3 lên 1.555 bài tải mỗi lượt; kho tăng từ 103 lên 1.325 bài; 5 ngôn ngữ; 0 bài thiếu ngày đăng; các lỗi bảo mật và tuân thủ đã được vá.
2. **Có khung đo lường đầy đủ** cho từng công đoạn, có bộ dữ liệu đánh số phiên bản, đủ để đánh giá khách quan ngay khi có nhãn người.
3. **AI được kiểm soát chống bịa:** mỗi nhận định phải trỏ về đoạn gốc và qua bước kiểm chứng. Chi phí thấp: khoảng 0,002 USD/lượt chấm, khoảng 0,012 USD/bài tóm tắt.
4. **Luồng E2E hoàn chỉnh về code**, có 294 test tự động, có demo dashboard trên dữ liệu thật.

### Nhận định chính

- Chủ đề hẹp nên **khoảng 93% dữ liệu bị loại**. Hiệu quả nằm ở nguồn theo từ khóa (search, tag) và nguồn chuyên ngành; thêm feed tổng hợp chỉ làm tăng nhiễu (lượt 04/11: 19/23 nguồn không có bài khớp).
- Kho thiên về dữ liệu tiếng Việt và báo chí. Luồng web crawl (71 bài) và search (47 bài) còn mỏng, mà cổng kiểm tra yêu cầu đủ 3 luồng mỗi scope.

**Kết luận:** phần kỹ thuật của MVP đã gần đủ. MVP **chưa nghiệm thu** vì còn thiếu 3 thứ: (1) nhãn người để đo chất lượng, (2) BGE-M3 và hạ tầng thật, (3) phê duyệt nguồn, API và kênh gửi. Bước tiếp theo nặng về **phê duyệt và dữ liệu** hơn là viết code.

---

## 8. Hạn chế hiện tại và hướng phát triển

### 8.1. Hạn chế và hướng xử lý tương ứng

| # | Hạn chế | Ảnh hưởng | Hướng xử lý |
| --- | --- | --- | --- |
| 1 | **Chưa có số đo chất lượng thật:** chưa có nhãn người, nên precision, recall, NDCG và tỷ lệ tóm tắt đúng đều là N/A | Chưa chứng minh được hệ thống lọc và xếp hạng đúng; chưa nghiệm thu được | 2 người gán nhãn theo rubric; AI chấm trước, người xác nhận; ưu tiên gán bài khó |
| 2 | **Chưa xuất bản kỳ thật nào:** 0 bài qua AI và 0 snapshot xuất bản; cổng kiểm tra mới chỉ đạt trên fixture | Chưa có báo cáo nào gửi Khối Kinh doanh | Chạy 2 kỳ E2E thật liên tiếp sau khi có BGE-M3 và PostgreSQL |
| 3 | **BGE-M3 chưa chạy** | Chưa gộp tin theo ngữ nghĩa, chưa đếm đúng nguồn độc lập, chưa chạy lọc F1/F2 | Chạy BGE-M3 trên máy chủ hoặc sửa Docker/WSL |
| 4 | **Bộ lọc chỉ dựa trên từ khóa** | Có thể bỏ sót bài dùng từ đồng nghĩa, hoặc bài có từ khóa scope và tín hiệu thị trường nằm ở hai đoạn khác nhau | Lọc theo tầng với BGE-M3; đo recall bằng nhãn người |
| 5 | **Độ phủ nguồn lệch:** RSS chiếm khoảng 90% kho; web crawl (71 bài) và search (47 bài) mỏng; nguồn cộng đồng Việt Nam chưa có bài mới | Cổng xuất bản cần đủ 3 luồng mỗi scope nên dễ không đạt | Naver API + web search API; mở rộng truy vấn; thêm website chuyên ngành được phép |
| 6 | **Hạ tầng chưa kiểm chứng:** PostgreSQL/pgvector, SMTP thật, vận hành nhiều ngày | Chưa chạy định kỳ ổn định được | Máy chủ riêng; kiểm thử chạy dài ngày |
| 7 | **A4 mới thử trên 1 bài; verifier dùng cùng model** | Chưa biết tỷ lệ verifier cho qua nhận định sai | Thêm kiểm tra số/ngày bằng code; verifier khác model; người chấm mẫu 50 tin |
| 8 | **Xu hướng chỉ là đếm theo danh sách chủ đề cố định** | Không phát hiện được chủ đề mới nằm ngoài danh sách; cần 8 tuần mới gắn nhãn Tăng/Giảm | Gom cụm tin để đề xuất chủ đề mới cho người duyệt; tích lũy lịch sử |
| 9 | **Dữ liệu cũ, lượt chạy lỗi:** 100/103 bài của kho đầu thiếu metadata; 2/4 lượt crawl trên bản demo ghi trạng thái lỗi | Số liệu lịch sử khó so sánh | Tách dữ liệu cũ; sửa lỗi lượt crawl (xem Mục 11.3) |
| 10 | **Lệch BRD chờ BO chốt:** thêm scope Chăm sóc sau sinh, dashboard, điểm độ liên quan; bỏ blocklist (FR-04); chưa làm luồng mạng xã hội trực tiếp | Có thể phải làm lại nếu BO không đồng ý | Trình BO chốt (xem câu hỏi Mục 11.4) |

### 8.2. Hướng phát triển theo giai đoạn

| Giai đoạn | Mục tiêu | Nội dung chính | Điều kiện xong |
| --- | --- | --- | --- |
| **GĐ 1 – Ổn định và nghiệm thu MVP** | Có báo cáo thật đầu tiên | Sửa lỗi đã biết; BGE-M3 + PostgreSQL; mở rộng truy vấn; Naver/web search API; gán nhãn vòng 1; 2 kỳ E2E thật; SMTP | 2 kỳ liên tiếp đạt cổng xuất bản; có số đo recall, P@5, tỷ lệ nhận định có căn cứ |
| **GĐ 2 – Nâng chất lượng** | Ít bỏ sót, ít nhiễu, chi phí thấp | Lọc theo tầng; verifier độc lập; trang sức khỏe nguồn; so sánh công thức xếp hạng V0–V4; học từ phản hồi Hữu ích/Chọn dùng | Đạt mục tiêu nghiệm thu đã chốt trên tập kiểm tra |
| **GĐ 3 – Xu hướng và mở rộng** | Xu hướng đáng tin, dùng được rộng hơn | Đủ 8–12 tuần lịch sử để gắn nhãn Tăng/Giảm; chuyên gia xác nhận tín hiệu; đề xuất chủ đề mới; bộ lọc local (hướng B); thêm scope mới qua domain pack (cần duyệt); xuất Word/PDF (BRD để giai đoạn sau) | Tín hiệu xu hướng được Khối Kinh doanh xác nhận; thêm scope không phải sửa code lõi |

Ngoài phạm vi, chưa đề xuất làm: chatbot hỏi đáp, khuyến nghị chiến lược, lời khuyên y khoa, đăng nhập hoặc vượt chặn để lấy dữ liệu.

---

## 9. Khó khăn và vướng mắc khi tiếp cận

### Về nguồn dữ liệu

- Chủ đề "ở cữ" rất hẹp: báo sức khỏe tổng hợp hầu như không có bài, và tỷ lệ tin lọt qua lọc chỉ khoảng 2%.
- Nhiều nguồn chặn hoặc không đọc được robots.txt: Google News RSS, CBNData, 36kr, Webtretho, Korea Herald, MobiHealthNews; 403 ở SCMP, ParentData, Fierce Healthcare, Tâm Anh. Theo quy định, dự án **không né chặn** nên phải bỏ các nguồn này.
- Trang cần JavaScript (The Star): script nằm trên CDN không có robots.txt nên phải tắt.
- Một số feed lớn (CDC, NHK) không còn cập nhật, nên toàn bộ mục đều quá 42 ngày.
- Mạng xã hội (Xiaohongshu, Douyin, Naver Cafe, Reddit) vướng điều khoản và quyền lưu trữ; chưa nền tảng nào đủ điều kiện bật chính thức.

### Về AI

- LLM "bịa" trích dẫn: ở prompt v1 chỉ 1/24 trích dẫn khớp bài gốc. Phải đổi thiết kế (chọn ID đoạn văn, code tự lấy nguyên văn) và lặp 6 phiên bản prompt.
- Không thể dùng AI tự chấm làm đáp án, nên bắt buộc phải có người gán nhãn.

### Về hạ tầng

- Docker Linux engine trên máy Windows không khởi động được, nên chưa chạy được BGE-M3.
- PostgreSQL từng bị timeout nên tạm dùng SQLite; một số test giao diện chỉ chạy được ngoài sandbox Windows.

### Về phê duyệt và yêu cầu

- File BRD thiếu Mục 7.2 (ngưỡng chất lượng, D4) và Mục 11 (lịch gửi, người nhận, D5).
- Đang chờ: BO duyệt scope, dashboard và công thức xếp hạng; DPO duyệt điều khoản nguồn, LLM và web search; IT cấp SMTP; Khối Kinh doanh cử **2 người gán nhãn** và xác nhận danh sách nguồn, từ khóa.

---

## 10. Insight từ dữ liệu và phương pháp cải tiến hệ thống

### 10.1. Insight chính rút ra từ số liệu

Số liệu đọc từ kho demo 1.325 bài ngày 06/11. "Đúng chủ đề" là bài được bộ lọc luật xếp `candidate` hoặc `review`. Đây là kết quả của bộ lọc, chưa phải nhãn người.

| Luồng | Số bài trong kho | Bài đúng chủ đề | Tỷ lệ | Số ứng viên mạnh (`candidate`) |
| --- | ---: | ---: | ---: | ---: |
| RSS báo/website tổng hợp | 1.197 | 28 | **2,3%** | 4 |
| Web crawl (sitemap) | 71 | 7 | 9,9% | 0 |
| **Search theo từ khóa (Bing News)** | **47** | **44** | **93,6%** | **24** |
| Cộng đồng (Mamari QA) | 10 | 10 | 100% | 0 |

**Insight 1 – Tìm theo từ khóa hiệu quả gấp khoảng 40 lần đọc feed tổng hợp.** Luồng search chỉ chiếm 3,5% kho nhưng đóng góp **24/28 ứng viên mạnh (86%)**. RSS chiếm 90% kho nhưng phần lớn là nhiễu. Ví dụ: Yonhap 137 bài, Dân trí 98 bài, Koreabiomed 50 bài, cả ba đều 0 bài đúng chủ đề.
→ Muốn tăng tin tốt thì nên **mở rộng nguồn theo truy vấn**, không thêm feed chung.

**Insight 2 – Bộ từ khóa còn quá mỏng.** Scope Ở cữ hiện chỉ có 8 truy vấn cho 5 ngôn ngữ: 2 vi, 2 en, 2 zh, 1 ko, 1 ja. Trong khi đó, chỉ 11 bài Bing tiếng Nhật đã cho 11/11 bài đúng chủ đề. Tăng truy vấn có thể là cách rẻ nhất để tăng độ phủ.

**Insight 3 – Phần lớn công sức thu thập đang bị lãng phí.** Lượt 05/11 có 9.301 link, trong đó 2.673 link quá cũ và 3.882 link lạc chủ đề. Nhiều feed lớn không còn cập nhật (CDC mới nhất 22/09, NHK mới nhất 08/08) nhưng vẫn được quét mỗi 2 giờ.

**Insight 4 – Thị trường châu Á có nhiều tín hiệu.** Search tiếng Hàn, Trung, Nhật cho tỷ lệ đúng chủ đề gần 100% (산후조리원, 月子中心, 産後ケア). Đây là các thị trường dịch vụ ở cữ phát triển, nên là nguồn tham khảo mô hình và giá dịch vụ tốt.

**Insight 5 – Bộ lọc từ khóa có thể đang bỏ sót.** Bộ lọc luật chỉ xếp ứng viên khi từ khóa scope và từ khóa tín hiệu thị trường nằm **trong cùng một đoạn**. Bài dùng từ đồng nghĩa không có trong danh sách, hoặc có hai loại từ khóa ở hai đoạn khác nhau, sẽ bị xếp thấp hoặc bị loại. Chưa có nhãn người nên chưa đo được mức bỏ sót. Đây là rủi ro lớn nhất về chất lượng.

**Insight 6 – Thiết kế "AI chỉ được trỏ ID đoạn văn" giải quyết được lỗi bịa trích dẫn.** Tỷ lệ trích dẫn khớp bài gốc tăng từ 1/24 (v1) lên mức mọi trích dẫn đều do code lấy nguyên văn (từ v2). Cách này nên áp dụng chung cho mọi bước AI.

### 10.2. Phương pháp cải tiến theo từng công đoạn

#### A. Thu thập: tăng tin đúng chủ đề, giảm quét thừa

| Phương pháp | Cách làm | Kỳ vọng | Đo bằng |
| --- | --- | --- | --- |
| Mở rộng bộ truy vấn đa ngôn ngữ | Thêm từ đồng nghĩa và từ dịch vụ liên quan cho từng ngôn ngữ, ví dụ "chăm sóc mẹ sau sinh", "spa sau sinh", "postpartum care", "月嫂", "产康", "산후도우미", "産後ケア事業". Khối Kinh doanh duyệt danh sách | Tăng số tin đúng chủ đề mà gần như không tăng nhiễu | Số bài đúng chủ đề tăng thêm / truy vấn (E1) |
| Tích hợp Naver API + 1 web search API | Truy vấn theo từ khóa × ngôn ngữ, có hạn mức chi phí | Bổ sung luồng search đang mỏng; đủ 3 luồng cho cổng kiểm tra | Bài hữu ích / USD; tỷ lệ scope đạt cổng kiểm tra |
| Chấm điểm nguồn theo hiệu suất | Theo dõi "bài đúng chủ đề / 100 link" cho từng nguồn qua nhiều kỳ; đề xuất tắt nguồn 0 hiệu suất (cần duyệt) | Giảm thời gian crawl và nhiễu | Hiệu suất nguồn theo kỳ |
| Tần suất quét thích ứng | Nguồn ít cập nhật (CDC, NHK) quét 1 lần/ngày thay vì 2 giờ/lần; nguồn cập nhật nhiều quét dày hơn | Giảm request thừa, giảm rủi ro bị chặn | Request / bài mới |
| Ưu tiên nguồn chuyên ngành châu Á | Website chuỗi ở cữ, báo cáo thị trường Hàn, Đài Loan, Nhật được phép thu thập | Tăng tín hiệu dịch vụ mới và giá | Tin hữu ích theo quốc gia |

#### B. Lọc: giảm bỏ sót mà không đội chi phí

| Phương pháp | Cách làm | Kỳ vọng | Đo bằng |
| --- | --- | --- | --- |
| Lọc theo tầng (cascade) | Tầng 1: luật từ khóa (rẻ). Tầng 2: BGE-M3 so ngữ nghĩa với mô tả scope để cứu bài bị luật bỏ sót. Tầng 3: AI chấm rubric **chỉ cho bài ở vùng không chắc** | Tăng recall, chi phí AI chỉ tăng ở phần nhỏ | Recall, WSS@95, USD / tin hữu ích |
| Học chủ động (active learning) | Người gán nhãn ưu tiên các bài mà bộ lọc phân vân nhất, thay vì chấm ngẫu nhiên | Cần ít nhãn hơn để đạt cùng chất lượng | Số nhãn cần để đạt recall mục tiêu |
| AI gán nhãn trước, người xác nhận | AI chấm sẵn, người chỉ duyệt hoặc sửa. Vẫn giữ nhãn người làm chuẩn và đo độ đồng thuận AI–người | Giảm thời gian gán nhãn | Phút gán nhãn / bài; độ đồng thuận AI–người |
| Hướng B: bộ lọc local | Khi có khoảng 300 nhãn người, huấn luyện classifier trên vector BGE-M3 (đóng băng) | Lọc offline, gần như 0 USD, chạy nhanh | Recall/precision so với AI chấm; USD tiết kiệm |

#### C. Gộp tin và đếm nguồn độc lập

- Gộp theo **sự kiện** (tiêu đề + đoạn đầu), không gộp theo cả bài. Tránh trường hợp hai sự kiện cùng chủ đề bị gộp nhầm.
- Tận dụng BGE-M3 đa ngôn ngữ để gộp bản dịch và bài đăng lại xuyên ngôn ngữ, giúp đếm đúng "số nguồn độc lập" trong công thức xếp hạng.
- Đo bằng B-Cubed F1 và số tin trùng trong top 20.

#### D. AI tóm tắt: tăng độ tin cậy, giảm chi phí

| Phương pháp | Cách làm | Kỳ vọng |
| --- | --- | --- |
| Kiểm tra số và ngày bằng luật | So khớp các con số, ngày, đơn vị trong nhận định với đoạn bằng chứng bằng code, không dùng AI | Bắt lỗi số/ngày gần như 0 chi phí, độc lập với model |
| Verifier độc lập | Dùng model khác hoặc mô hình NLI kiểm chứng, thay vì cùng model tự kiểm tra mình | Giảm rủi ro "tự cho qua" |
| Chấm mẫu bằng người | Mỗi kỳ chấm ngẫu nhiên khoảng 10 tin; tích lũy đủ 50 tin để nghiệm thu mục tiêu ≥ 95% | Có số đo factual precision thật |
| Batch API / prompt caching | Gửi theo lô khi không cần kết quả ngay (job tuần); tái dùng phần prompt cố định | Giảm chi phí API (cần kiểm tra đơn giá thực tế) |

#### E. Xếp hạng: học từ người dùng

- Tận dụng nút **Hữu ích / Không hữu ích / Chọn dùng** trên dashboard làm tín hiệu phản hồi ngầm.
- So sánh offline các công thức V0–V4 bằng NDCG@10 và P@5. Chỉ đổi trọng số khi có số đo tốt hơn trên tập kiểm tra.
- Theo dõi riêng số tin điểm 0 lọt top 5.

#### F. Vận hành và giám sát

- Thêm trang **sức khỏe nguồn** trên dashboard: lỗi 403, robots, feed cũ, hiệu suất theo kỳ; có cảnh báo khi nguồn tụt hiệu suất.
- Tự đóng hoặc phục hồi lượt crawl bị lỗi, báo nguyên nhân (lượt cuối trên bản demo đang ghi trạng thái lỗi).
- Chuyển sang PostgreSQL/pgvector và chạy BGE-M3 trên máy chủ, tránh phụ thuộc Docker trên laptop.

### 10.3. Ma trận ưu tiên

| Ưu tiên | Phương pháp | Tác động | Công sức | Phụ thuộc |
| --- | --- | --- | --- | --- |
| **Làm ngay** | Mở rộng bộ truy vấn đa ngôn ngữ | Cao | Thấp | Khối Kinh doanh duyệt từ khóa |
| **Làm ngay** | Kiểm tra số/ngày bằng luật trong tóm tắt | Trung bình | Thấp | Không |
| **Làm ngay** | Tần suất quét thích ứng + chấm điểm nguồn | Trung bình | Thấp | Duyệt khi tắt nguồn |
| Ngắn hạn | Naver API + web search API | Cao | Trung bình | BO, DPO duyệt |
| Ngắn hạn | Lọc theo tầng với BGE-M3 | Cao | Trung bình | Hạ tầng BGE-M3 |
| Ngắn hạn | AI gán trước + người xác nhận + active learning | Cao | Trung bình | 2 người gán nhãn |
| Trung hạn | Verifier độc lập; trang sức khỏe nguồn | Trung bình | Trung bình | Chọn model |
| Dài hạn | Bộ lọc local (hướng B); học trọng số xếp hạng từ phản hồi | Cao | Cao | Khoảng 300 nhãn người, nhiều kỳ dữ liệu |

**Nguyên tắc khi cải tiến:** mỗi thay đổi đều chạy so sánh với phương án hiện tại trên cùng bộ dữ liệu và chỉ áp dụng khi số đo tốt hơn. Thay đổi nguồn, từ khóa, ngưỡng hoặc công thức xếp hạng vẫn cần người có thẩm quyền duyệt.

---

## 11. Rủi ro, lỗi cần sửa và câu hỏi follow-up cho sếp

### 11.1. Bảng rủi ro

Mức: **Cao** / **TB** (trung bình) / **Thấp**.

| # | Rủi ro | Khả năng | Tác động | Biểu hiện / bằng chứng hiện có | Cách giảm thiểu |
| --- | --- | --- | --- | --- | --- |
| R1 | **Không đủ dữ liệu để xuất bản:** scope không đủ 3 luồng nguồn, nhiều tuần liền không có báo cáo | Cao | Cao | Search chỉ 47 bài, web crawl 71 bài; scope Ở cữ chỉ có 34 bài được gợi ý | Duyệt search API; mở rộng truy vấn; thêm nguồn chuyên ngành |
| R2 | **Bỏ sót tin quan trọng do bộ lọc từ khóa**, kéo theo xu hướng sai | Cao | Cao | 93% bài bị loại; chưa đo được recall | Lọc ngữ nghĩa BGE-M3; đo recall bằng nhãn người |
| R3 | **AI tóm tắt sai mà verifier vẫn cho qua** | TB | Cao | Ở các bản prompt thử, verifier có lần cho qua trích dẫn không khớp nguồn | Kiểm tra số/ngày bằng code; verifier khác model; người chấm mẫu; dòng nhắc "cần đối chiếu nguồn gốc" |
| R4 | **Rủi ro pháp lý / điều khoản dữ liệu** | TB | Cao | Bỏ blocklist (lệch FR-04); Mamari QA chạy thử khi điều khoản còn `pending`; nội dung bài gửi sang OpenAI; chưa có xác nhận DPO | DPO rà soát; tắt nguồn chưa rõ điều khoản nếu DPO yêu cầu |
| R5 | **Nguồn chặn hoặc đổi bố cục** làm mất luồng dữ liệu đột ngột | Cao | TB | Đã gặp 403 (SCMP, ParentData, Fierce, Tâm Anh) và lỗi robots (Korea Herald); feed CDC/NHK ngừng cập nhật | Nhiều nguồn cho mỗi luồng; trang sức khỏe nguồn; cảnh báo |
| R6 | **Không có nhãn người** nên không nghiệm thu được, không chọn được cấu hình | TB | Cao | Hiện 0 nhãn người | Cam kết người gán nhãn và thời gian |
| R7 | **Kỳ vọng về "xu hướng" không khớp thực tế:** cần ít nhất 8 tuần xuất bản thật mới có nhãn Tăng/Giảm | Cao | TB | Chưa có kỳ thật nào | Thống nhất kỳ vọng; giai đoạn đầu chỉ báo số đếm |
| R8 | **Hạ tầng chạy trên laptop:** Docker lỗi, SQLite một writer, máy tắt là ngừng crawl | Cao | TB | Docker Linux engine không khởi động; PostgreSQL từng timeout | Máy chủ riêng; PostgreSQL |
| R9 | **Chi phí tăng khi mở rộng** (search API, nhiều tin hơn gửi LLM) | Thấp | TB | Hiện khoảng 0,012 USD/tin, hạn mức 5 USD/kỳ; giá search API chưa biết | Hạn mức theo kỳ; cache; lọc theo tầng |
| R10 | **Dữ liệu lệch ngôn ngữ và thị trường** (Việt 57%, Nhật 2%), khiến xu hướng bị thiên lệch | TB | TB | Phân bố ngôn ngữ của kho hiện tại | Báo cáo theo quốc gia; cân bằng truy vấn theo ngôn ngữ |
| R11 | **Phụ thuộc một người phát triển** | TB | Cao | Một người phát triển và vận hành | Tài liệu và runbook đã có trong `docs/`; cần người backup |

### 11.2. Lỗi đã sửa trong kỳ (để sếp nắm)

- 3 lỗi P1 và 4 lỗi P2 của bộ thu thập: robots trả trang lỗi bị hiểu là cho phép cào; IP viết tắt lọt qua bước chặn địa chỉ nội bộ; đường chạy vượt kiểm soát phê duyệt; feed lỗi bị coi là feed rỗng; mất ngày đăng; một bài lỗi làm treo cả lượt chạy; thiếu luồng nguồn. Tất cả đã có test hồi quy.
- AI bịa trích dẫn (1/24 khớp ở v1): đã chuyển sang trích dẫn theo ID đoạn văn.
- Lỗi 403 hoặc robots của một nhà xuất bản trong kết quả Bing làm dừng cả nguồn Bing: đã sửa và có test, **chưa chạy lại thật**.

### 11.3. Lỗi và điểm còn mở cần sửa

| # | Vấn đề | Bằng chứng | Mức ưu tiên |
| --- | --- | --- | --- |
| B1 | 2/4 lượt crawl trên bản demo ghi trạng thái `failed` (lượt cuối vẫn lưu 97 bài) | Bảng `crawl_runs` trong DB demo | Cao |
| B2 | Một số nguồn báo "Source unreachable" trong lượt cuối (VietNamNet, iiMedia) | Log `a45_demo.stderr.log` | TB |
| B3 | Web crawl có 180 bài bị loại vì quá ngắn, nghi do trích xuất lỗi ở iiMedia, MarryBaby | Lượt crawl 05/11 | TB |
| B4 | 70 bài trong kho crawler thiếu tiêu đề; NHK có ngày trong HTML khác ngày trong feed | EDA 06/11, source audit | TB |
| B5 | Korea Herald bị bỏ qua ở mọi lượt (robots trả 403) nhưng vẫn đang bật | Lượt crawl 05/11 | Thấp |
| B6 | Khóa xử lý trên PostgreSQL mới có code, chưa test với PostgreSQL thật | Tài liệu A4/A5 | TB |
| B7 | 28 cảnh báo deprecation (feedparser, SQLAlchemy, Streamlit) | `make test` | Thấp |
| B8 | Trạng thái email `uncertain` cần người đối soát tay, chưa có quy trình | Thiết kế ledger gửi | TB |

### 11.4. Câu hỏi follow-up cho sếp

#### A. Phạm vi và kỳ vọng

- **Q1.** Anh/chị có duyệt chạy **2 scope** (Ở cữ + Chăm sóc sau sinh) và **dashboard** như hiện tại không, hay quay về đúng BRD (chỉ Ở cữ, chỉ Excel qua email)?
- **Q2.** "Xu hướng" ở giai đoạn này chỉ là **đếm số tin theo tuần và chủ đề**, cần khoảng 8 tuần mới có nhãn Tăng/Giảm. Mức này có đáp ứng kỳ vọng không?
- **Q3.** Ưu tiên **thị trường nào**: Việt Nam, hay các thị trường ở cữ phát triển (Hàn, Đài Loan/Trung Quốc, Nhật) để tham khảo mô hình?
- **Q4.** Mốc mong muốn có **báo cáo thật đầu tiên** là khi nào?

#### B. Nguồn dữ liệu và pháp lý

- **Q5.** Có duyệt tích hợp **Naver API** và **1 web search API** (đề xuất Tavily/Exa) không? Ngân sách cho phần này là bao nhiêu?
- **Q6.** **Blocklist (FR-04)** của DPO/VinSOC còn bắt buộc không? Hiện đã bỏ theo quyết định ngày 05/11.
- **Q7.** Có cho phép dùng **dữ liệu cộng đồng công khai** (Mamari QA, sau này có thể Naver Cafe) không? Ai bên DPO sẽ rà điều khoản?
- **Q8.** DPO có chấp nhận gửi nội dung bài công khai sang **OpenAI API**, và thời hạn lưu văn bản thô **90 ngày** không?
- **Q9.** Có được **tắt các nguồn không hiệu quả** (0 bài đúng chủ đề sau nhiều kỳ) không? Ai duyệt danh sách nguồn và từ khóa mới?

#### C. Chất lượng và nghiệm thu

- **Q10.** Khối Kinh doanh có thể cử **2 người gán nhãn** không? Mỗi tuần dành được bao nhiêu giờ?
- **Q11.** Chốt **mục tiêu nghiệm thu** nào: recall lọc ≥ 95%, P@5 ≥ 80%, NDCG@10 ≥ 0,80, ≥ 95% nhận định có căn cứ? Hoặc có bản BRD đầy đủ Mục 7.2 (D4) không?
- **Q12.** Có đồng ý **công thức xếp hạng có thêm điểm độ liên quan** (D3) không?
- **Q13.** Trong giai đoạn pilot, nếu scope chưa đủ 3 luồng nguồn, có cho **xuất bản kèm cảnh báo** không, hay giữ nguyên quy tắc giữ kỳ cũ?

#### D. Hạ tầng, chi phí, giao nhận

- **Q14.** Có **máy chủ** (hoặc VM) để chạy BGE-M3, PostgreSQL và lịch crawl 24/7 không? Ai bên IT hỗ trợ?
- **Q15.** **Ngân sách LLM** mỗi tháng và model chốt dùng (hiện `gpt-5.4-mini`)? (D6)
- **Q16.** **SMTP, danh sách người nhận, lịch gửi** (D5) và **cột Excel, nội dung email** (D2) do ai chốt, khi nào?

#### E. Vận hành và sửa lỗi

- **Q17.** Giai đoạn tới ưu tiên **ổn định và sửa lỗi** trước hay **mở rộng tính năng** trước?
- **Q18.** Người dùng báo lỗi hoặc tin sai qua kênh nào? Ai **trực vận hành** khi crawl lỗi hoặc nguồn bị chặn?
- **Q19.** Khi email ở trạng thái "không rõ đã gửi" (`uncertain`), ai chịu trách nhiệm đối soát?
- **Q20.** Có thể bổ sung **người backup** để giảm phụ thuộc một người không?

---

## 12. Đề xuất bước tiếp theo

| # | Việc | Người cần hỗ trợ |
| --- | --- | --- |
| 1 | Cử 2 người gán nhãn, chốt rubric; gán khoảng 40 tin/scope đầu tiên để đo recall và precision | Khối Kinh doanh |
| 2 | Duyệt Naver API và 1 web search API (đề xuất Tavily/Exa) để tăng tin đúng chủ đề | BO, DPO |
| 3 | Dựng BGE-M3 (sửa Docker/WSL hoặc dùng máy chủ), chạy bộ lọc F1/F2 và gộp tin thật | IT / tự làm |
| 4 | Chạy 2 kỳ E2E thật liên tiếp trên PostgreSQL; gửi SMTP lần đầu có xác nhận | IT, BO |
| 5 | Chốt D2 (cột Excel), D4 (ngưỡng chất lượng), D5 (lịch gửi, người nhận), D6 (ngân sách) | BO |

---

## 13. Gợi ý bố cục slide (15–16 slide)

1. Bài toán và mục tiêu (Mục 1)
2. Hướng tiếp cận: luồng E2E + hai hướng A/B (Mục 2)
3. Giải pháp: bảng thành phần (Mục 3)
4. **Pipeline 9 tầng chấm điểm** (sơ đồ Mục 4.1)
5. **Cách chấm điểm:** luật lọc + rubric 0–3 + công thức D kèm ví dụ Tin A/Tin B (Mục 4.2–4.6)
6. **Cách rút xu hướng:** quy tắc Tăng/Giảm kèm ví dụ (Mục 4.8)
   - Slide phụ, đặt ngay sau slide 5. **Vì sao công thức có dạng này + cách kiểm chứng:** bảng lý do từng thành phần, "tỷ giá" ngầm, lộ trình 5 bước (Mục 4.10)
7. **Đánh giá chất lượng:** lỗi tích lũy qua tầng + quy trình gán nhãn (Mục 4.9, Mục 5)
8. Kết quả thu thập: 3 → 1.555 bài/lượt, 103 → 1.325 bài trong kho, phễu theo luồng (Mục 6.1)
9. Kết quả AI: nhãn A1, trích dẫn 1/24 → thiết kế theo ID, chi phí (Mục 6.3–6.4)
10. Tiến độ A0–A5 + chất lượng phần mềm 294 test (Mục 6.5–6.6)
11. Đánh giá và kết luận (Mục 7)
12. Hạn chế và hướng phát triển theo giai đoạn (Mục 8)
13. Insight: search theo từ khóa 93,6% đúng chủ đề so với RSS 2,3% (Mục 10.1); nên vẽ biểu đồ cột
14. Phương pháp cải tiến + ma trận ưu tiên (Mục 10.2–10.3)
15. **Rủi ro + lỗi còn mở** (Mục 11.1, 11.3)
16. **Câu hỏi cho sếp + bước tiếp theo** (Mục 11.4, Mục 12): chọn 5–6 câu quan trọng nhất (gợi ý Q2, Q5, Q10, Q11, Q14, Q17)
