# Nhật ký thực nghiệm E5 ngày 10/11/2026

Nguyên văn mục 6.2–6.4.3 tách từ [ranking_rationale.md](../ranking_rationale.md) ngày 10/11/2026: khảo sát so sánh cặp, LLM đóng vai người trả lời, nhãn LLM pointwise và listwise, rà soát lại và chạy lại runner. Kết luận hiện hành và đề xuất trọng số nằm ở mục 6.2 của tài liệu chính.

### 6.2. Khảo sát so sánh cặp để ước lượng đánh đổi (10/11/2026)

Hai trọng số 0,3 cùng nằm trên miền 0–1 nhưng không có nghĩa là cùng giá trị với người đọc.
Ảnh hưởng thực của một hạng xấp xỉ trọng số × độ dao động của tín hiệu trong tập ứng viên
(range sensitivity, [Fischer 1995](https://doi.org/10.1006/obhd.1995.1048)). Lượt thật
09/11 của `cham_soc_sau_sinh` cho thấy điều này: 3/4 tin có 1 nguồn, 1 tin có 0 nguồn nên S
gần như hằng số; F chỉ dao động 0,76–0,85; 4.994/5.151 bộ trọng số trên lưới cho cùng thứ tự.
Dữ liệu sản xuất hiện chưa đủ để dò trọng số bằng NDCG.

Vì vậy E5 thêm bước thu sở thích nêu ra (stated preference) theo choice-based conjoint:

1. `make survey-design` tạo `data/evaluation/survey/`: `tasks.csv`, `responses_template.csv` và
   phiếu `form_v1..4.md`. Mỗi câu là hai hồ sơ tin khác nhau ở mức liên quan (1–3), tuổi
   (1/7/14/28 ngày), số nguồn độc lập (1/2/3/5) và cờ nguồn kém tin cậy. Chỉ giữ cặp không bị
   trội (không có tin tốt hơn ở mọi mặt), cân bằng số lần xuất hiện của từng mức; mỗi bộ 16
   câu cộng 2 câu lặp đổi bên để đo độ nhất quán. Tham số ở `ranking_survey` trong
   `config/pipeline.yaml`.
2. Thu câu trả lời bằng trang khảo sát riêng tư (artifact claude.ai, tạo 10/11/2026):
   <https://claude.ai/artifact/5yTWwQYCqeAjR836uqKPNW>. Trang hiện đúng các câu của
   `tasks.csv`, tự chia bộ theo tài khoản, mỗi người chỉ ghi phiếu của mình (`responses/<id>`);
   chỉ chủ và Editor đọc được tất cả, nên người trả lời không thấy lựa chọn của nhau. Chủ
   phiếu chia sẻ với quyền Contributor. Xuất phiếu ra JSON (mỗi người một file) rồi chạy
   `make survey-import SURVEY_ARGS="--tasks data/evaluation/survey/tasks.csv --docs-dir <thư mục>"`;
   lệnh thay id tài khoản bằng R01, R02... và không chép ghi chú tự do vào CSV. Phiếu giấy
   `form_v*.md` vẫn dùng được: người trả lời ghi mã (R01...), không ghi tên/email; lệnh fit từ
   chối mã có `@`.
3. `make survey-fit SURVEY_ARGS="--tasks data/evaluation/survey/tasks.csv --responses <file>"`
   ước lượng P(A trước) = σ(b0 + β·(x_A − x_B)) ([Bradley & Terry 1952](https://doi.org/10.2307/2334029),
   conditional logit [McFadden 1974](https://eml.berkeley.edu/reprints/mcfadden/zarembka.pdf))
   bằng hồi quy logistic có ridge. b0 đo thiên lệch chọn vị trí A. Báo cáo gồm:
   - β trên cùng thang tiện ích, quy về dạng runtime `wR·R + wF·F + wS·S − P` với tổng w = 1;
   - h (bán rã) và c (bão hòa nguồn) tốt nhất theo log-likelihood trên lưới cấu hình;
   - part-worth từng mức (không giả định dạng hàm) và swing importance
     ([Edwards & Barron 1994](https://doi.org/10.1006/obhd.1994.1087)) để so với dạng 2^(−t/h), log;
   - CI 95% bootstrap theo người trả lời, tỷ lệ đoán đúng khi bỏ từng người, tỷ lệ cấu hình
     hiện tại đoán đúng lựa chọn, độ nhất quán câu lặp và cờ `sufficient_data`
     (≥ 10 lựa chọn/tham số và ≥ 5 người).
4. Bộ trọng số từ khảo sát là **một phương án ứng viên**. Kiểm trên tuần giữ lại có nhãn người bằng
   `make ranking-evaluate` như mục 6.1 trước khi đề xuất đổi cấu hình; đổi runtime vẫn cần D3.

**Phiếu trực tuyến (10/11/2026):** <https://claude.ai/artifact/2TJ6piGAs4qaDFs1hunJTA>, riêng tư
cho tới khi chủ trang chia sẻ. Người trả lời cần quyền Contributor. Mỗi người được gán một bộ
theo mã ẩn danh và chỉ ghi phiếu của mình; chủ trang thấy tiến độ và tải `responses.csv` đúng
định dạng `survey-fit` (mã R01, R02…, không có tên).

**Mô phỏng cỡ mẫu (10/11/2026, không phải sở thích thật):** câu trả lời sinh từ tiện ích giả
định bằng cấu hình hiện tại (0,4/0,3/0,3, phạt 0,3, h = 14, c = 5) cộng nhiễu logistic, 60 lần
lặp mỗi ô, dùng đúng thiết kế 4 bộ × 18 câu và lưới h/c trong `ranking_survey`. Sai số tuyệt
đối của trọng số đã chuẩn hóa (trung vị / phân vị 90):

| Người trả lời | Người đọc dứt khoát (thang 8) | Người đọc phân vân (thang 4) |
| ---: | --- | --- |
| 5 | 0,06–0,08 / 0,14–0,18 | 0,06–0,08 / 0,16–0,20, 10/60 lần không ra trọng số dương |
| 12 | 0,03–0,05 / 0,08–0,12 | 0,05–0,11 / 0,12–0,21 |
| 16 | 0,03–0,06 / 0,08–0,11 | 0,05–0,08 / 0,12–0,16 |
| 40 | 0,02–0,04 / 0,05–0,12 | 0,04–0,06 / 0,08–0,17 |

Kết luận vận hành: nhắm ít nhất 12–16 người, chia đều 4 bộ; nếu độ nhất quán câu lặp thấp
(người đọc phân vân) thì cần nhiều người hơn hoặc chỉ đọc thứ tự trọng số, không đọc số lẻ.
Trọng số độ mới khó ước lượng nhất vì h được chọn cùng lúc trên lưới.

Giới hạn: hồ sơ trừu tượng tách được từng thuộc tính nhưng bỏ qua nội dung tin; sở thích nêu ra
có thể khác hành vi đọc thật. Quy tắc cỡ mẫu CBC của Orme (n ≥ 500c/(t·a)) cần khoảng 67 người
cho c = 4 mức, t = 16 câu, a = 2 phương án; với khoảng 10 người, chỉ dùng mô hình tuyến tính ít
tham số và đọc CI trước khi kết luận.

### 6.3. Khi chưa có người trả lời: LLM đóng vai người trả lời (10/11/2026)

Người dùng xác nhận ngày 10/11/2026 là chưa tìm được người làm khảo sát hay gán nhãn. Thay vào
đó dùng hai hướng đã có nghiên cứu, cả hai đều không cần nhãn người:

- **LLM đóng vai người trả lời** ("silicon sample", [Argyle và cộng sự, Political Analysis 2023](https://doi.org/10.1017/pan.2023.2);
  conjoint bằng GPT, [Brand, Israeli & Ngwe, HBS WP 23-062](https://www.hbs.edu/faculty/Pages/item.aspx?num=63859)).
  `make survey-llm` cho mỗi vai trong `ranking_survey.llm_personas` trả lời cả 4 bộ câu hỏi
  của mục 6.2, rồi dùng cùng hàm fit Bradley–Terry. Lượt gọi bị chặn bởi `llm_max_cost_usd`,
  câu trả lời thiếu câu bị bỏ và ghi audit. Kết quả ghi `label_origin: llm_proxy`.
- **Mốc trọng số đơn vị** ([Dawes 1979](https://doi.org/10.1037/0003-066X.34.7.571);
  [Einhorn & Hogarth 1975](https://doi.org/10.1016/0030-5073(75)90037-8)): khi chưa có dữ liệu,
  trọng số bằng nhau trên đặc trưng đã chuẩn hóa thường gần với trọng số tối ưu.

**Kết quả lượt `data/evaluation/survey/llm_20261110_033735`** (`gpt-5.4-mini`, prompt
`llm-survey-v1`, 6 vai × 4 bộ = 24 người trả lời giả lập, 384 lựa chọn, 0,053 USD, 24/24 lượt hợp lệ):

| Chỉ số | Giá trị |
| --- | --- |
| Trọng số ước lượng (R/F/S), tổng = 1 | **0,60 / 0,16 / 0,24**; CI 95% bootstrap: R 0,54–0,67, F 0,12–0,20, S 0,19–0,28 |
| Mức phạt cờ nguồn kém tin cậy, cùng thang | **0,22** (0,18–0,27); cấu hình hiện tại là 0,3 |
| Bán rã h, bão hòa c tốt nhất trên lưới | h = 3 ngày, c = 5. Log-likelihood h = 3 và h = 7 chỉ chênh 0,5, h = 3 lại nằm ở biên lưới, nên chưa đủ căn cứ đổi h |
| Giữ h = 14, c = 5 rồi ước lượng | R/F/S = 0,575 / 0,188 / 0,238, phạt 0,21 |
| Tỷ lệ đoán đúng lựa chọn | Cấu hình hiện tại 0,4/0,3/0,3: 75,5%. Trọng số bằng nhau: 75,5%. Công thức BRD V1 không có R: 53,1%. Trọng số ước lượng khi bỏ từng người: 82–83% |
| Độ nhất quán câu lặp đổi bên | 77%. Hệ số vị trí A = −0,26 (hơi nghiêng chọn B) |
| Part-worth mức liên quan | 1→2: +5,14, 2→3: +0,76 |

Đọc kết quả:

1. **R là tín hiệu quan trọng nhất trong vai người đọc giả lập**, rồi đến S, sau cùng là F. Thứ
   tự này đúng ở cả hai mức h và trong CI. Cấu hình hiện tại cho F và S trọng số bằng nhau
   (0,3 và 0,3); ước lượng giả lập cho S cao hơn F.
2. **Dạng R/3 tuyến tính không khớp:** bước 1→2 lớn gấp khoảng 7 lần bước 2→3. Người đọc giả lập
   coi R giống một ngưỡng ("có chi tiết dùng được hay không") hơn là thang đều. Cần kiểm tra lại
   bằng nhãn người trước khi đổi dạng hàm.
3. Trọng số bằng nhau đoán đúng bằng cấu hình hiện tại, khớp với Dawes 1979. Vì vậy 0,4/0,3/0,3
   không tốt hơn mốc đơn giản nhất; bộ ước lượng tăng khoảng 7 điểm phần trăm trên chính dữ liệu giả lập.

Giới hạn, phải đọc trước khi dùng số:

- 24 "người trả lời" là cùng một model đổi vai, không độc lập. CI bootstrap theo người vì vậy
  hẹp hơn độ bất định thật. Nghiên cứu cho thấy mẫu LLM có phương sai thấp hơn người và có thể
  lệch có hệ thống ([Bisbee và cộng sự, Political Analysis 2024](https://doi.org/10.1017/pan.2024.5)).
- Model có thể chỉ lặp lại cách hiểu chung về "tin hay" chứ không phải ưu tiên riêng của Khối
  Kinh doanh VMEC.
- Hồ sơ tin là trừu tượng. Tỷ lệ đoán đúng đo trên chính các câu giả lập, chưa phải NDCG trên tin thật.

**Đề xuất:** dùng 0,575 / 0,19 / 0,24, phạt 0,21 (giữ h = 14, c = 5) làm **phương án ứng viên
V2-llm** trong E5, cạnh baseline và mốc trọng số bằng nhau. Không đổi domain pack cho tới khi BO
duyệt D3. Khi có vài người thật trả lời phiếu ở mục 6.2, so với kết quả này trước tiên.

### 6.4. Chạy E5 trên tin thật với nhãn LLM thay người (10/11/2026)

Người dùng chốt ngày 10/11/2026: không chờ nhãn người, để LLM chấm toàn bộ nhãn E5.

**Cách chạy** (`make ranking-llm-label`, code `src/bc02/pipeline/ranking_labels.py`, tham số
`ranking_labels` trong `config/pipeline.yaml`):

1. **Pool:** bản chạy mới nhất, không phải fixture, của mỗi tin × scope trong `story_domains`. Tin
   thuộc tuần đăng. Tin đăng trước tuần đầu được gộp vào tuần đầu nếu còn trong
   `prefilter.max_age_days` (42 ngày) tính tới ngày báo cáo. R/F/S/P đóng băng tại 00:00 thứ Hai sau
   kỳ (giờ Asia/Ho_Chi_Minh). Code dùng chung hàm `ranking_features` với runtime.
2. **Người chấm:** hai vai `ranking_survey.llm_personas[0..1]` chấm độc lập, trả lời đúng câu hỏi và
   thang `grade` 0–3 ở mục 6.1. Prompt chỉ có bài gốc (nguồn, URL, tiêu đề gốc, ngày, tối đa 3 bài,
   2.500 ký tự mỗi bài) trong khối `<untrusted_documents>`. Prompt che R, D, cờ, tầng nguồn và
   trọng số. Nếu hai nhãn lệch, vai thứ ba phân xử và nhãn cuối là trung vị của ba nhãn. Lượt gọi
   lỗi bị loại khỏi pool, không bị gán nhãn 0. Kết quả cache theo prompt + model + phiên bản prompt.
3. **Runner:** `ranking_evaluation.py` nhận `label_origin` là `human` hoặc `llm_proxy`, không cho
   trộn hai loại. Runner thêm V3/RRF (k = `evaluation.rrf_k` = 60; P là một danh sách xếp riêng,
   ít phạt xếp trước, không trừ trên thang D) và các phương án khai báo trước bằng `--candidate`.
   Runner cũng thêm bảng `holdout_descriptive`: các phương án cố định chạy trên holdout **chỉ để
   mô tả**. Việc chọn phương án và điều kiện xét duyệt vẫn chỉ dùng một phép so baseline với
   phương án đã khóa từ dev.

**Lượt `data/evaluation/e5_llm/run_20261110_041330`:** `gpt-5.4-mini`, prompt `e5-grade-v1`, 144
lượt gọi, 0,22 USD. Dev là tuần 26/10 (21 tin `cham_soc_sau_sinh`, 16 tin `o_cu`); holdout là tuần
02/11 (21 và 10 tin). Có 68/68 tin được chấm, 2 tin tuần 09/11 nằm ngoài replay. Lệnh:

```powershell
make ranking-llm-label EVALUATION_ARGS="--weeks 2026-10-26,2026-11-02 --test-start 2026-11-02 --candidate survey_llm_h14=0.574,0.188,0.238"
```

| Nhãn | Giá trị |
| --- | --- |
| Phân bố `grade` | 1: 10 tin, 2: 58 tin; không có 0 hoặc 3 |
| Hai người chấm đồng ý | 88% (8 ca phân xử) |
| Krippendorff α thứ bậc | 0,65 (`cham_soc_sau_sinh` 0,62; `o_cu` 0,78) |
| Spearman `grade` với R / F / S / P | 0,42 / −0,08 / −0,16 / 0,16 |

| Phương án (P giữ nguyên) | Dev NDCG@10 | Holdout NDCG@10 | Holdout P@5 |
| --- | ---: | ---: | ---: |
| Baseline 0,4/0,3/0,3 = phương án chọn từ dev | 1,000 | 0,870 | 0,70 |
| Chỉ R (1/0/0) | 1,000 | **0,966** | **0,90** |
| Bỏ F (0,4/0/0,3) | 0,978 | 0,892 | 0,80 |
| Bỏ S (0,4/0,3/0) | 1,000 | 0,883 | 0,80 |
| 0,6/0,2/0,2 | 1,000 | 0,883 | 0,80 |
| Khảo sát LLM, h = 14 (0,574/0,188/0,238) | 1,000 | 0,883 | 0,80 |
| Chia đều 1/3 | 1,000 | 0,860 | 0,70 |
| V3/RRF k = 60 | 1,000 | 0,828 | 0,60 |
| Bỏ R (0/0,3/0,3) và mốc 0,5F + 0,5S − P (cùng số đo) | 1,000 | 0,759 | 0,60 |

Không phương án nào có tin nhãn 0 trong top 5. Holdout theo scope của baseline:
`cham_soc_sau_sinh` 0,771, `o_cu` 0,968.

Đọc kết quả:

1. **Dev không phân biệt được các phương án:** 5.056/5.151 bộ trên lưới đồng hạng ở NDCG@10 = 1.
   Mỗi danh sách dev chỉ có 1 tin nhãn 1, còn lại nhãn 2. Theo quy tắc đồng điểm, runner giữ
   **0,4/0,3/0,3**. ΔNDCG holdout = 0 trên 1 tuần, không có CI hay p, `eligible_for_review = false`.
2. **Mô tả trên holdout:** bỏ R làm giảm rõ nhất (0,870 → 0,759), nên chiều của H1 được ủng hộ. Tăng
   phần R, hoặc bỏ F hay S, đều cho kết quả nhỉnh hơn baseline. Đây chỉ là 2 danh sách của 1 tuần,
   không phải bằng chứng đủ để đổi cấu hình.
3. **Giới hạn của nhãn:** nhãn bị nén vào mức 2 (hiệu ứng trần), nên NDCG gần như chỉ đo vị trí của
   vài tin nhãn 1. Người chấm và R cùng họ model, nên tương quan 0,42 với R có thể một phần do vòng
   lặp. Pool chỉ gồm tin đã qua lọc; S gần như hằng số (0 hoặc 1 nguồn). Một số sự kiện Hàn Quốc
   còn trùng thành nhiều story_id.

Kết luận của lượt pointwise: giữ 0,4/0,3/0,3, vì nhãn chưa đủ độ phân giải để tách các phương án.

#### 6.4.1. Chấm theo cả danh sách tuần (listwise, người dùng duyệt chạy 10/11/2026)

Để sửa hiệu ứng trần, `--mode listwise` cho mỗi vai chấm **cả danh sách tuần × scope trong một
lượt gọi**. Câu hỏi và thang giữ nguyên. Mỗi tin có mã trung tính `T01…`, thứ tự xáo riêng theo
từng vai (seed `evaluation.random_seed`), mỗi bài tối đa 700 ký tự. Câu trả lời thiếu hoặc lặp mã
làm hỏng cả danh sách; khi đó danh sách bị loại, không gán nhãn 0. Vai phân xử cũng chấm cả danh
sách, nhưng nhãn của vai này chỉ dùng cho các tin hai người chấm lệch nhau. Pool, R/F/S/P, cách
chia dev/holdout và lệnh giữ nguyên, chỉ thêm `--mode listwise`.

**Lượt `data/evaluation/e5_llm/listwise_20261110_042836`:** prompt `e5-grade-list-v1`, 12 lượt gọi,
0,13 USD, 68/68 tin được chấm.

| Nhãn | Pointwise | Listwise |
| --- | --- | --- |
| Phân bố `grade` 0/1/2/3 | 0/10/58/0 | 4/21/31/12 |
| Hai người chấm đồng ý | 88% | 75% (17 ca phân xử) |
| Krippendorff α thứ bậc | 0,65 | **0,81** (`cham_soc_sau_sinh` 0,78; `o_cu` 0,85) |
| Spearman `grade` với R | 0,42 | 0,23 (F 0,09; S 0,13; P −0,04) |

| Phương án (P giữ nguyên) | Dev NDCG@10 | Holdout NDCG@10 | Holdout P@5 | Tin nhãn 0 trong top 5 (holdout) |
| --- | ---: | ---: | ---: | ---: |
| **Chọn từ dev: 0,95/0,05/0** (duy nhất trên lưới) | **0,821** | **0,818** | **0,80** | 0 |
| Baseline 0,4/0,3/0,3 | 0,779 | 0,757 | 0,60 | 1 |
| Chỉ R | 0,757 | 0,955 | 0,80 | 0 |
| Bỏ F (0,4/0/0,3) | 0,723 | 0,913 | 0,80 | 0 |
| 0,6/0,2/0,2 | 0,780 | 0,776 | 0,80 | 0 |
| Khảo sát LLM, h = 14 | 0,780 | 0,776 | 0,80 | 0 |
| Bỏ S (0,4/0,3/0) | 0,786 | 0,766 | 0,70 | 1 |
| Chia đều 1/3 | 0,754 | 0,742 | 0,50 | 1 |
| V3/RRF k = 60 | 0,811 | 0,695 | 0,40 | 1 |
| Bỏ R (0/0,3/0,3) | 0,758 | 0,639 | 0,40 | 1 |

Phép so xác nhận (1 tuần holdout): ΔNDCG@10 = **+0,062** (`cham_soc_sau_sinh` +0,106: 0,845 → 0,951;
`o_cu` +0,017: 0,669 → 0,685). Điều kiện top 5 qua ở cả hai scope. Không có CI hay p vì chưa đủ 6
tuần; `eligible_for_review = false` vì nhãn là `llm_proxy`.

Đọc kết quả:

1. Listwise dùng đủ thang và có độ đồng thuận cao hơn. Nhãn ít lặp lại R hơn, nên vòng lặp với R
   yếu hơn lượt pointwise.
2. Lưới chọn được đúng một phương án là **0,95/0,05/0**: gần như chỉ dùng R, F rất nhỏ để tách đồng
   hạng, bỏ S. Trên holdout, phương án này tốt hơn baseline ở cả hai scope. Mọi phương án ưu tiên R
   (chỉ R, bỏ F, 0,95/0,05/0) đều đứng đầu holdout; bỏ R và RRF đứng cuối. Chiều kết quả giống lượt
   pointwise và khảo sát LLM: R là tín hiệu chính.
3. Trọng số S = 0 phản ánh việc S gần như hằng số trong pool (0 hoặc 1 nguồn), nên dữ liệu không ước
   lượng được S. Kết quả này chưa có nghĩa là độ phủ nguồn vô ích. F nhỏ vì mỗi danh sách chỉ dài
   một tuần.
4. Lưới 5.151 bộ được dò trên đúng 2 danh sách dev, và trên dev phương án chọn chỉ hơn RRF
   0,01. Kết quả holdout dựa trên 2 danh sách, 31 tin. Ngoài ra, prompt listwise được viết sau khi
   xem kết quả pointwise. Lý do viết lại là sửa hiệu ứng trần, không nhắm vào bộ trọng số nào, nhưng
   vẫn ghi nhận đây là lần đo thứ hai.

#### 6.4.2. Rà soát lại kết quả listwise (10/11/2026): 0,95/0,05/0 không phải ước lượng trọng số

Phân tích lại `items.jsonl` của lượt listwise (không gọi LLM) cho thấy:

1. **Mục tiêu dev phẳng, điểm chọn là một đỉnh nhọn.** Có 457 thứ tự khác nhau trên toàn lưới. Chỉ
   0,95/0,05/0 đạt 0,821, nhưng có 115 bộ nằm trong khoảng 0,01 dưới mức đó, với wR trải từ 0,22
   đến 0,95. Chọn điểm cao nhất của một hàm bậc thang có nhiễu trên 2 danh sách sẽ thưởng cho nhiễu
   (winner's curse, [Cawley & Talbot 2010](https://jmlr.org/papers/v11/cawley10a.html)).
2. **Không ổn định.** Bootstrap tin trong danh sách dev (200 lần, lưới 0,05): wR được chọn có trung vị
   0,3, khoảng 90% từ 0 đến 0,95. Phương án được chọn nhảy giữa các góc đối nhau của lưới, ví dụ
   0,95/0,05/0 (51 lần) và 0,05/0,5/0,45 (18 lần). Khi đổi vai, tức chọn trên 02/11 rồi kiểm trên
   26/10, phương án thắng 0,9/0/0,1 kém baseline (0,723 so với 0,779).
3. **Trọng số thô không phải mức quan trọng.** Tác động của một tín hiệu bằng trọng số × độ dao động
   của tín hiệu đó (mục 6.2). Trong pool, R chỉ có 2–3 mức, mỗi bước 1/3. F dao động 0,23–0,95 ở dev
   (do gộp tin tồn đọng) nhưng chỉ 0,71–0,95 ở holdout. S chỉ có hai giá trị 0 hoặc 0,39. P đứng
   ngoài phần có trọng số. Vì tổng trọng số bằng 1, trọng số còn quyết định độ mạnh tương đối của P.
   Đọc theo cách đó, 0,95/0,05/0 nghĩa là: xếp theo mức R; cờ nguồn kém tin cậy (0,3) tương đương
   tụt khoảng một mức R (0,95 × 1/3 ≈ 0,32); F chỉ dùng để phá đồng hạng. Ở baseline, một bước R chỉ
   bằng 0,13, nên mức phạt 0,3 lấn hơn hai bước R.
4. **S = 0 do S trùng với P.** S và P tương quan −0,56: tin có 0 nguồn độc lập phần lớn cũng mang cờ
   nguồn kém tin cậy (14/18 tin). Vì P đã trừ điểm những tin này, S gần như không thêm thông tin.
   Kết quả này không chứng minh độ phủ nguồn vô ích.
5. **Lỗi phương pháp: phá đồng hạng theo `event_id`.** `event_id` là mã hash, nên thứ tự trong nhóm
   đồng điểm là tùy ý. Phương án "chỉ R" có 48 tin đồng điểm. NDCG holdout 0,955 của nó là do may: kỳ
   vọng khi xáo ngẫu nhiên các tin đồng điểm chỉ là 0,870 (khoảng 5–95%: 0,798–0,941). Phương án bỏ F
   cũng vậy: 0,913 thực ra là 0,837 kỳ vọng. Cần NDCG tính đúng cho đồng hạng, tức kỳ vọng trên các
   hoán vị của nhóm đồng điểm ([McSherry & Najork, ECIR 2008](https://doi.org/10.1007/978-3-540-78646-7_38)).
6. **Nhãn theo P không đơn điệu.** Nhãn trung bình là 1,33 ở P = 0 (6 tin, tầng B), 1,90 ở P = 0,1
   (tầng C) và 1,59 ở P = 0,4. Mức phạt tầng C chưa được nhãn ủng hộ, nhưng cỡ mẫu rất nhỏ.

Điều còn đứng sau khi đã tính đúng đồng hạng: bỏ R làm giảm ở cả hai tuần (dev 0,741 so với 0,782;
holdout 0,619 so với 0,761). Tăng hiệu lực của R so với P, F, S cũng tốt hơn baseline trên holdout
(0,823 so với 0,761). Chiều kết quả này nhất quán với lượt pointwise và khảo sát LLM. **Con số cụ
thể của trọng số thì chưa xác định được** từ 2 tuần dữ liệu.

**Kết luận vận hành (10/11/2026):** domain pack giữ 0,4/0,3/0,3. Không trình 0,95/0,05/0 như một bộ
trọng số. Nếu trình BO (D3), chỉ trình **chiều thay đổi**: một bước R nên có hiệu lực ít nhất ngang
mức phạt nguồn kém tin cậy; S và P đang trừ điểm trùng nhau. Trước khi chọn số cụ thể, runner cần
dùng NDCG đúng cho đồng hạng, chọn phương án theo độ ổn định (bootstrap, vùng gần tối ưu) thay vì
lấy điểm cao nhất, báo cả trọng số × độ dao động, và chạy trên nhiều tuần hơn.

#### 6.4.3. Chạy lại với runner đã sửa (10/11/2026)

Cả ba điểm trên đã được đưa vào runner. Runner được chạy lại trên chính nhãn của hai lượt trước, không
gọi LLM thêm. Kết quả ghi ở `ranking_v2.json` trong từng thư mục lượt chạy:

```powershell
make ranking-evaluate EVALUATION_ARGS="--dataset data/evaluation/e5_llm/listwise_20261110_042836/items.jsonl --test-start 2026-11-02 --candidate survey_llm_h14=0.574,0.188,0.238"
```

**Lượt listwise:** NDCG@10 cao nhất trên dev vẫn thuộc 0,95/0,05/0, đạt 0,815, nhưng SE = 0,065.
Baseline đạt 0,782, nằm trong khoảng một SE. Có 3.594/5.151 bộ thuộc `dev_selection_set`, với wR
trải từ 0 đến 0,99, nên runner **giữ 0,4/0,3/0,3**. ΔNDCG@10 trên holdout = 0. Bootstrap cho wR
được chọn có trung vị 0,3, khoảng 90% từ 0,05 đến 0,95. **Lượt pointwise** cũng giữ baseline
(5.098 bộ trong khoảng một SE).

Bảng mô tả trên holdout của lượt listwise (đã tính đúng đồng hạng; swing tính trên dev):

| Phương án | Holdout NDCG@10 | P@5 | Tin nhãn 0 trong top 5 | Swing R / F / S (P = 0,3) |
| --- | ---: | ---: | ---: | --- |
| Chỉ R | 0,870 | 0,80 | 0 | 0,33 / 0 / 0 |
| Bỏ F | 0,839 | 0,80 | 0 | 0,13 / 0 / 0,12 |
| 0,95/0,05/0 | 0,823 | 0,80 | 0 | 0,32 / 0,03 / 0 |
| 0,6/0,2/0,2 và khảo sát LLM h = 14 | 0,780 | 0,80 | 0 | 0,20 / 0,11 / 0,08 và 0,19 / 0,11 / 0,09 |
| Baseline 0,4/0,3/0,3 | 0,761 | 0,60 | 0,5 | 0,13 / 0,17 / 0,12 |
| Chia đều 1/3 | 0,746 | 0,50 | 1,0 | 0,11 / 0,19 / 0,13 |
| V3/RRF | 0,700 | 0,40 | 1,0 | — |
| Bỏ R | 0,618 | 0,33 | 1,0 | 0 / 0,17 / 0,12 |

Độ dao động trung bình trong danh sách: dev R 0,33, F 0,56, S 0,39, P 0,30; holdout R 0,67, F 0,18,
S 0,39, P 0,40.

Đọc kết quả:

1. Với dữ liệu hiện có, không bộ trọng số nào tốt hơn baseline vượt mức nhiễu trên dev. Kết luận
   "giữ 0,4/0,3/0,3" giờ đến từ quy tắc chọn, không còn chỉ là quyết định thận trọng.
2. Bảng swing giải thích vì sao baseline yếu trên holdout. Ở baseline, một bước R chỉ đổi điểm 0,13,
   thấp hơn ảnh hưởng của F (0,17 trên dev) và thấp hơn nhiều so với mức phạt 0,3. Thứ tự vì thế bị
   P và độ mới chi phối nhiều hơn mức liên quan. Các phương án cho R swing cao hơn đứng trên baseline
   ở holdout.
3. Khi F chỉ dao động 0,18 trong một tuần holdout, trọng số F gần như không đổi thứ tự. Trọng số F đo
   trên dev chủ yếu phản ánh các tin tồn đọng được gộp vào tuần đầu.

**Đề xuất cho D3 (chưa đổi domain pack):** cân nhắc cách đặt trọng số theo swing thay vì trọng số thô,
ví dụ để một bước R ít nhất ngang mức phạt nguồn kém tin cậy, và xử lý S trùng với P. Cần thêm tuần
có nhãn để chọn được số cụ thể vượt mức nhiễu.
