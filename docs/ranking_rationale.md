# Cơ sở hình thành và cách kiểm chứng điểm xếp hạng BC02

Ngày 06/11/2026. Trạng thái: lập luận thiết kế và đề cương E5, chưa có kết quả xác nhận
chất lượng ranking bằng nhãn người. Tài liệu này không sửa công thức, trọng số, rubric,
nguồn, publish gate hoặc dữ liệu runtime.

## 1. Công thức đến từ đâu?

BC02 cần chọn một số tin để Khối Kinh doanh đọc trước trong báo cáo tuần. Vấn đề nghiên
cứu là: với cùng tập tin đủ điều kiện, thứ tự nào giúp người đọc gặp tin hữu ích sớm hơn?
Đối tượng xếp hạng là sự kiện/tin đã gộp, theo từng scope và kỳ; không phải từng URL.

| Bước hình thành có thể truy vết | Bằng chứng trong dự án | Điều chưa suy ra được |
| --- | --- | --- |
| Nghiệp vụ yêu cầu tin mới, nhiều nguồn độc lập và trừ điểm nguồn kém tin cậy | BRD v1.1 ngày 20/10/2026, trang 5, Mục 3.5; FR-06 ở trang 7 | BRD ghi trọng số chốt ở PoC, không cho hệ số cụ thể |
| MVP bổ sung độ liên quan R để thử ưu tiên nội dung đúng nhu cầu | [open_decisions.md](open_decisions.md), bảng MVP khác BRD, mục 4; [design.md](design.md), phần Ranking | Đây là điều chỉnh cần BO chốt ở D3, không phải công thức nguyên gốc trong BRD |
| Chuyển các tiêu chí thành điểm số và cộng có trọng số | [design.md](design.md), công thức V2 và bảng thành phần | Tài liệu hiện có không ghi biên bản suy ra hay dữ liệu ước lượng bộ hệ số |
| Đưa cấu hình khởi đầu vào code | Hai domain pack trong `config/domains/`, `config/pipeline.yaml`; hàm `rank` trong `src/bc02/pipeline/processing.py` | Code tính đúng công thức không chứng minh thứ tự tạo ra hữu ích |

Vì vậy, không được mô tả các lý do bên dưới như lịch sử đã được chứng minh của tác giả
thiết kế. Đây là **lập luận đề xuất ngày 06/11/2026** để biến cấu hình hiện có thành một
giả thuyết có thể kiểm tra. Không tìm thấy căn cứ nội bộ cho việc chọn chính xác
0,4/0,3/0,3, 14 ngày, 5 nguồn hay hai mức phạt 0,1/0,3.

## 2. Từ nhu cầu đọc tin đến một mô hình tối thiểu

Giả thuyết làm việc: trong tập đủ điều kiện, ưu tiên đọc phụ thuộc vào mức liên quan
với scope, tuổi tin, độ phủ của các nguồn độc lập và dấu hiệu cần thận trọng. Đây là
các yếu tố khác nhau; nhiều nguồn không tự làm bài đúng chủ đề, và bài đúng chủ đề
không tự bảo đảm đáng tin.

Một mô hình ít tham số, dễ kiểm tra đóng góp từng phần là:

```text
D(i, scope, t) = wR * R(i, scope) + wF * F(age_i) + wS * S(n_i) - P(i)
wR, wF, wS >= 0; wR + wF + wS = 1
```

Phép cộng cho phép đọc đóng góp từng tín hiệu, chạy được khi chưa có dữ liệu huấn
luyện và tạo một mốc so sánh có thể tái lập. Nó phù hợp để bắt đầu nghiên cứu với ít
nhãn; chưa đủ để xem BC02 là mô hình quyết định đa tiêu chí đã được xác lập.
[Hướng dẫn MCDA của Government Analysis Function, 2024](https://analysisfunction.civilservice.gov.uk/policy-store/an-introductory-guide-to-mcda/)
nêu điều kiện về đánh đổi sở thích khi dùng mô hình cộng và cách hỏi trọng số theo
mức chuyển từ kém nhất sang tốt nhất của tiêu chí. BC02 chưa thực hiện bước hỏi này.

Các giả định cần kiểm tra:

- Các điểm đã chuẩn hóa có ý nghĩa đủ rõ để cộng. Cùng miền 0–1 chưa làm chúng tương
  đương về giá trị đối với người đọc.
- Tăng một tín hiệu làm tăng ưu tiên khi giữ các tín hiệu khác cố định.
- Đóng góp có thể cộng và bù trừ; lợi ích của một tín hiệu không thay đổi quá mạnh
  theo mức tín hiệu khác. Điều này không yêu cầu các biến độc lập thống kê, nhưng
  cần kiểm tra tương tác và nguy cơ tính lặp cùng một giá trị.
- Bước lọc xử lý điều kiện bắt buộc; điểm số chỉ sắp thứ tự phần còn lại. Không dùng
  điểm cao để vượt publish gate hoặc phục hồi tin không đủ điều kiện.

Nếu các giả định thất bại, có thể phải nghiên cứu quy tắc ưu tiên theo tầng, tương
tác hoặc phương pháp khác. Không nên chỉ tìm bộ trọng số để bảo vệ công thức hiện có.

## 3. Vì sao chọn các dạng hàm hiện tại?

### R: liên quan theo scope, R = relevance / 3

Một tin mới và được đưa lại nhiều nơi vẫn có thể ít giá trị với nhu cầu của Khối Kinh
doanh. Đây là lý do đề xuất thêm R so với yêu cầu gốc. Hai rubric hiện hành dùng bốn
mức 0–3; chia cho 3 đưa điểm về 0–1 để ghép với các thành phần khác.

Giới hạn: 0–3 là thang thứ bậc. Chia 3 ngầm giả định các bước 0→1, 1→2, 2→3 có giá
trị bằng nhau, điều chưa được người dùng xác nhận. R hiện do LLM chấm nên có sai số;
người chấm phải dựa trên nội dung, không nhìn D để tạo nhãn. Rubric hiện tại còn có
từ “mới”, vì vậy R có thể chồng lấn một phần với F. Cần phân tích chồng lấn trước khi
coi R và F là hai đóng góp riêng. Chưa sửa rubric trong đợt tài liệu này.

### F: tuổi tin, F(t) = 2^(-t/h), h hiện bằng 14 ngày

Nhu cầu nghiệp vụ cho phép bắt đầu với ba yêu cầu toán học: F(0)=1, F giảm theo tuổi
và F không âm. Nếu thêm giả định thiết kế “mỗi khoảng h ngày giữ lại cùng một tỷ lệ
giá trị”, một lựa chọn đơn giản là hàm mũ. Viết theo thời gian bán rã giúp giải thích:
F(h)=0,5 và F(2h)=0,25. Dạng tương đương là `exp(-ln(2)*t/h)`.

[Li & Croft, CIKM 2003, Time-Based Language Models](https://ciir.cs.umass.edu/pubfiles/ir-297.pdf)
nghiên cứu giảm theo hàm mũ cho truy vấn cần tài liệu mới và chọn tham số qua thực
nghiệm. Bài này hỗ trợ việc thử tín hiệu thời gian; không xác nhận h=14 hay phép cộng
của BC02. Báo cáo theo tuần cũng không tự suy ra bán rã hai tuần.

Giả định chưa đo: ưu tiên đọc giảm đều theo tuổi. Chính sách hay báo cáo thị trường
có thể hữu ích lâu hơn tin khai trương. Cấu hình hiện dùng ngày đăng mới nhất trong
cụm tại thời điểm xử lý; một bài mới kể lại sự kiện cũ có thể làm F tăng. Cần ghi rõ
ngày tham chiếu, phân biệt ngày bài với ngày sự kiện, rà ca thiếu/sai ngày. Replay
offline phải đóng băng t tại cùng mốc kỳ, không dùng ngày máy chạy để so các phiên bản.

### S: số nguồn độc lập, S(n) = min(1, ln(1+n)/ln(1+c)), c hiện bằng 5

Đếm URL sẽ thưởng nhầm bài đăng lại hoặc seeding. Vì vậy trước hết phải gộp sự kiện
và ước lượng nguồn độc lập. Sau đó, giả thuyết thiết kế là mỗi nguồn thêm vào cung cấp
ít giá trị bổ sung hơn nguồn trước. Hàm log là một lựa chọn tăng chậm; cộng 1 giúp
tính tại n=0. Chia cho ln(1+c) và chặn tại 1 giới hạn ảnh hưởng của độ phủ báo chí.
Với c=5, S(1)≈0,387, S(2)≈0,613, S(5)=1.

[Dong, Berti-Equille & Srivastava, PVLDB 2009, Integrating Conflicting Data](https://www.vldb.org/pvldb/vol2/vldb09-pvldb47.pdf)
chỉ ra rủi ro của việc coi nguồn sao chép là bằng chứng độc lập trong bài toán tìm
giá trị đúng. Đây là cơ sở để xét phụ thuộc nguồn, không phải bằng chứng cho hàm log,
ngưỡng 5 hay thuật toán loại trùng của BC02.

S chỉ là tín hiệu độ phủ sau khử phụ thuộc, không phải xác suất thông tin đúng. Tin
độc quyền có thể rất hữu ích dù chỉ có một nguồn; nhiều báo có thể cùng dựa vào một
thông cáo. Khác domain không đủ chứng minh độc lập. Cần chấm sai số gộp/đếm nguồn ở
E3 và phân tích tin một nguồn, nguồn cùng chủ sở hữu, tin mới nổi trước khi kết luận.

### P: hạ ưu tiên, giữ cờ và khả năng đối chiếu

Nghiệp vụ yêu cầu giữ nội dung quảng cáo trá hình/kiêng cữ dân gian, trừ điểm và gắn
cờ. Trừ một khoản hữu hạn là cách triển khai yêu cầu đó mà không xóa tin chỉ vì cờ.
Hiện `P = 0.1 * I(tier=C) + 0.3 * I(unreliable_source)`; hai khoản cộng dồn khi cùng
có. Một cờ “Cần kiểm tra” nói chung không mặc nhiên là khoản phạt 0,3.

Chưa có phép đo xác nhận độ lớn khoản phạt hoặc độ chính xác của cờ. Tầng nguồn và
đặc điểm nội dung có thể trùng nguyên nhân, gây phạt hai lần. Cần xem ca gắn cờ sai,
tầng nguồn sai và tin nhiều nguồn nhưng còn mâu thuẫn; không diễn giải P thành mức
độ sai sự thật hay đánh giá y khoa.

## 4. 0,4–0,3–0,3 thực sự có nghĩa gì?

Một cách diễn giải hợp lý để mang đi kiểm tra là dành phần đóng góp tối đa lớn nhất
cho R, phần còn lại chia đều cho F và S khi chưa biết nên ưu tiên bên nào. Đây chỉ
là **cách diễn giải đề xuất**, không có biên bản cho thấy đó là cách bộ số ban đầu
được chọn, không phải trọng số do chuyên gia xác nhận hoặc học từ dữ liệu. Điều kiện
“tổng bằng 1” cũng không xác định duy nhất ba trọng số này.

| Thay đổi khi giữ phần còn lại cố định | Chênh lệch D theo cấu hình hiện tại |
| --- | --- |
| Tăng một bậc rubric R | +0,4/3 ≈ +0,133 |
| Tuổi tin từ 14 ngày về 0 ngày | +0,3×(1−0,5) = +0,15 |
| Nguồn độc lập từ 1 lên 5 | +0,3×(1−ln(2)/ln(6)) ≈ +0,184 |
| Có thêm khoản phạt tầng C | −0,1 |
| Có thêm cờ `unreliable_source` | −0,3 |

Như vậy tin mới hơn hai tuần có thể bù hơn một bậc R; khoản phạt 0,3 lớn hơn hai bậc
R. Không được viết “R quan trọng nhất nên tin liên quan hơn luôn đứng trước”. Ví dụ
giả lập: tin A relevance=3, tuổi 28 ngày, một nguồn, P=0 có D≈0,591; tin B relevance=2,
tuổi 0 ngày, năm nguồn, P=0 có D≈0,867. Đây là hệ quả đại số, không phải kết quả chất
lượng. Cần hỏi người dùng liệu thứ tự này có đúng mong muốn trong bối cảnh cụ thể.

D không phải xác suất, độ tin cậy hay độ đo chất lượng thuật toán. Với miền đầu vào
hiện tại và hai khoản phạt, biên đại số là −0,4 đến 1; tập xuất bản có thể hẹp hơn.
Không đổi D=0,84 thành “đúng 84%”, không so điểm tuyệt đối giữa kỳ/scope như cùng một
thang đã được hiệu chỉnh. NDCG/P@5 mới là các độ đo dùng để đánh giá thứ tự đầu ra.

## 5. Giả thuyết và phép thử có thể bác bỏ

Các phép thử sau là đề xuất offline cho E5. Runner ở mục 6.1 thực hiện bước tìm
trọng số, so với baseline và kiểm tra trên các tuần giữ lại. Các phép thử đổi
định nghĩa tín hiệu, RRF và MMR có phạm vi đánh giá riêng.

| Giả thuyết | Phép so sánh trên cùng ứng viên | Dấu hiệu cần xem lại |
| --- | --- | --- |
| H1: R bổ sung giá trị ngoài F/S/P | V2 với bản bỏ hạng `0.4R`, giữ nguyên F/S/P; thêm R-only làm mốc riêng | Không tăng chất lượng hoặc tăng nhầm tin không hữu ích |
| H2: F hữu ích ngoài R/S/P | Bỏ F, giữ các hạng còn lại; so h=7/14/28 ngày trên dev | Thưởng tin mới kể chuyện cũ, đẩy mất tin bền giá trị |
| H3: S hữu ích ngoài R/F/P | Bỏ S; so c=3/5/10; chấm riêng tin độc quyền | Chỉ thưởng độ phổ biến, bỏ sót sự kiện mới một nguồn |
| H4: P cải thiện ưu tiên đọc | Bỏ P chỉ trong đánh giá offline, vẫn giữ cờ và tập đủ điều kiện; chấm độ đúng của cờ riêng | Phạt nhiều tin hữu ích do cờ sai hoặc phạt lặp |
| H5: bộ trọng số hiện tại tốt hơn mốc đơn giản | So 0,4/0,3/0,3 với 1/3 mỗi phần, 0,6/0,2/0,2 và R-only; giữ cùng P | Không thắng hoặc thứ tự rất nhạy với thay đổi nhỏ |
| H6: phép cộng mô tả được cách chọn đọc | Người dùng so cặp tin đổi R/F/S/P, che điểm và phiên bản | Sở thích phụ thuộc mạnh vào tương tác hay thứ tự ưu tiên theo tầng |

Bỏ từng hạng không chuẩn hóa lại trọng số để đo tác động của chính hạng đang chạy.
Đây là chẩn đoán, không phải khẳng định phương án sau khi bỏ hạng đã được tối ưu công
bằng. Khi tìm mô hình tốt hơn, hiệu chỉnh mỗi họ phương án trên cùng train/dev và
giữ test kín. Không thử toàn bộ tích Descartes của tham số; chỉ chốt 3–5 cấu hình
đầy đủ từ dev, ghi trước số lần thử và quy tắc chọn.

## 6. Giao thức tiếp tục nghiên cứu

1. **Chốt mục tiêu và cách chấm với BO.** Cho xem các cặp đánh đổi ở mục 4, hỏi tin
   nào nên đọc trước và lý do. Đây là bước thu thập sở thích, chưa phải kết quả về
   hiệu quả. Giữ rubric liên quan hiện hành để so với kế hoạch cũ; ghi thêm lựa chọn
   đọc trước trên cùng tập con, không lấy R do LLM sinh làm chuẩn của D do chính nó tạo.
2. **Cố định dữ liệu và đầu vào.** Theo E3/E4 và [giao thức chung](implementation/03_evaluation.md):
   cùng sự kiện, scope, cửa sổ ứng viên, ngày tham chiếu, cờ/tầng nguồn, feature R/F/S/P,
   model/prompt và phiên bản cấu hình. Đánh giá trên tập sau lọc chỉ kết luận về ranking
   trên tập ấy; kiểm tra bỏ sót của bộ lọc vẫn là E4 riêng.
3. **Tạo chuẩn người.** Mốc kế hoạch là 150 lượt chấm/scope, hai người, 40 tin/scope
   chấm chung, phân xử bất đồng và báo mức đồng thuận. Nhãn liên quan, độ tin cậy và
   ưu tiên đọc cần phân biệt; che D, thứ tự từ mô hình và trọng số khi chấm. Đây là
   cỡ mẫu khởi đầu, không bảo đảm công suất thống kê; báo số sự kiện/kỳ độc lập thực.
4. **Tách thời gian và sự kiện.** Bốn tuần đầu dùng train/dev, hai tuần cuối test;
   không để bản dịch/đăng lại của cùng sự kiện lọt qua split. Chọn tham số bằng dev
   rồi khóa trước khi mở test. Hai tuần test chỉ đủ kết luận sơ bộ.
5. **So mốc và tách nhiễu.** Giữ V0–V4 của [research_plan.md](research_plan.md).
   Đầu tiên so điểm trước MMR trên cùng tập đủ điều kiện; sau đó so đa dạng hóa với
   cùng thuật toán, λ và hạn mức. V4 phải chọn V2 hay V3 bằng dev, không chọn bằng test.
   V1=`F+S−P` có tổng trọng số dương bằng 2, còn V2 bằng 1: chênh lệch với V1 không
   cô lập tác dụng R vì mức phạt tương đối cũng khác. Báo thêm mốc offline
   `0.5F+0.5S−P` và phép bỏ R ở H1, không đổi tên hoặc cấu hình V1 đang được ghi nhận.
   V3/RRF ghép thứ hạng nên không tự kế thừa cách trừ P trên thang D; phải ghi rõ
   quy tắc xử lý P, đồng hạng và tin thiếu tín hiệu trước khi chạy.
6. **Đo chất lượng và độ ổn định.** NDCG@10 theo nhãn người, P@5, số nhãn 0 top 5;
   thêm tỷ lệ đồng ý so cặp đọc trước để phát hiện mục tiêu hữu ích khác nhãn liên
   quan. Báo riêng từng scope, tin một nguồn, ngôn ngữ, ca cờ/thiếu ngày; báo n trước
   khi diễn giải nhóm nhỏ. Kiểm tra đổi thứ tự/top 5 khi đổi nhẹ tham số, cộng một
   nguồn hoặc nhiễu một bậc R. Không coi nhạy cảm là lỗi tự động: đối chiếu với lựa
   chọn của người đọc và độ bất định của feature.
7. **Báo cáo rồi mới đề xuất thay đổi.** So ghép cặp theo kỳ/scope, CI 95%, randomization
   test và Holm theo giao thức chung; giữ phụ thuộc giữa scope/sự kiện khi lấy mẫu.
   Không có gain lý tưởng thì NDCG là N/A. Chỉ đề xuất phương án mới theo quy tắc
   chọn đã ghi trong research_plan; nếu mẫu ít hoặc CI rộng thì tiếp tục thu kỳ mới.
   Dù có cải thiện offline, thay công thức/trọng số runtime vẫn cần phê duyệt theo AGENTS.md.

[Järvelin & Kekäläinen, TOIS 2002](https://researchportal.tuni.fi/en/publications/cumulated-gain-based-evaluation-of-ir-techniques/)
là nguồn cho cách đánh giá bằng gain tích lũy có chiết khấu vị trí; không cung cấp
mục tiêu NDCG=0,80 của BC02. [Cormack, Clarke & Büttcher, SIGIR 2009](https://cormack.uwaterloo.ca/cormack/cormacksigir09-rrf.pdf)
là nguồn phương pháp RRF; việc dùng nó ghép R/F/S là giả thuyết chuyển sang BC02,
không phải kết quả đã được bài đó đo trên dữ liệu của dự án.

### 6.1. Chạy E5 để chọn trọng số R/F/S

Baseline của hai domain pack hiện là **0,4 / 0,3 / 0,3**. Đóng băng cùng tập ứng
viên sau gộp, cùng đầu vào R/F/S/P, model, prompt và ngày tham chiếu của từng kỳ.
Runner dùng lưới trọng số không âm, tổng bằng 1, theo cách quét trực tiếp độ đo
xếp hạng. Với bước mặc định 0,01, runner sinh mọi bộ số nguyên không âm có tổng
100 rồi chia mỗi hệ số cho 100, tạo 5.151 bộ trên lưới. Dùng `--grid-step 0.1`
để tái lập lưới cũ có 66 bộ. Cả hai lưới đều thử thêm mốc chia đều. Báo cáo
ghi `grid_step` và `grid_points`, trong đó số điểm lưới chưa tính mốc chia đều.
Điểm phạt P giữ nguyên để so cùng thang điểm. R-only chỉ có R trong phần điểm
dương và vẫn trừ P. [Metzler & Croft, 2007, mục 2.3.1](https://ciir-publications.cs.umass.edu/pub/web/getpdf.php?id=594)
Chỉ những bộ không làm P@5 và số tin 0 điểm xấu đi ở từng scope trên dev mới được
xét. Từ 10/11/2026, runner chọn theo **quy tắc một sai số chuẩn**: bootstrap các tin
trong từng danh sách dev (`evaluation.selection_bootstrap` lần) để ước lượng sai số
chuẩn SE của NDCG@10 tốt nhất. Mọi bộ đạt từ (tốt nhất − SE) trở lên được coi là tốt
ngang nhau (`dev_selection_set`), và runner chọn bộ gần baseline nhất trong tập đó;
nếu baseline nằm trong tập thì giữ baseline ([Hastie, Tibshirani & Friedman 2009,
mục 7.10](https://hastie.su.domains/ElemStatLearn/)). `dev_best` vẫn báo điểm cao
nhất. `dev_stability` báo bộ thắng của từng lần bootstrap (lưới 0,05). Phép so xác nhận trên holdout chỉ gồm baseline và phương án đã khóa từ dev;
bảng `holdout_descriptive` (từ 10/11/2026) chỉ mô tả các phương án cố định, không dùng để chọn.
Chốt bước lưới trước khi mở holdout. Nếu so bước lưới thô với bước lưới mịn
để chọn cách tìm, chỉ dùng dev cho việc so sánh này.
`dev_tied_weights` liệt kê các bộ cùng đạt NDCG@10 tốt nhất trên dev và qua
điều kiện top 5. Nếu nhiều bộ đồng điểm, dữ liệu dev chưa đủ để phân biệt
chất lượng của các bộ đó. Mỗi phương án có thêm `swing`: trọng số × độ dao động
trung bình của tín hiệu trong danh sách (`signal_ranges`), kèm độ dao động của P.
Đọc `swing` thay vì trọng số thô khi so mức ảnh hưởng của các hạng.
`dev_diagnostics` báo NDCG@10, P@5 và số tin nhãn 0 cho baseline, chia đều,
R-only, 0,6/0,2/0,2, 0,5F + 0,5S − P và ba phép bỏ từng hạng R/F/S của
baseline. Đọc các dòng này để xem tín hiệu nào làm thay đổi top đầu trên dev.
Phép bỏ hạng giữ nguyên hai hệ số còn lại, nên kết quả chỉ phản ánh tác dụng
của hạng đó tại cấu hình baseline.

| Độ đo | Cách tính |
| --- | --- |
| NDCG@10 | Dùng nhãn người 0–3, gain là `2^grade − 1`, chiết khấu theo vị trí và chuẩn hóa theo thứ tự lý tưởng. Kỳ không có gain dương được ghi N/A. |
| Precision@5 | Số tin có nhãn người từ 2 trở lên chia 5. |
| Tin 0 điểm trong top 5 | Đếm tin nhãn 0 theo từng scope để thấy ngay trường hợp tin lệch xuất hiện ở vị trí đọc trước. |
| Krippendorff’s α thứ bậc | Đo đồng thuận giữa hai người trên các tin chấm chung trước phân xử. Dùng để kiểm tra độ nhất quán của nhãn, tính riêng từ phiếu chấm gốc. |
| ΔNDCG@10 và độ bất định | Ghép cặp trên cùng danh sách tuần × scope, gộp hai scope trong từng tuần khi tính CI 95% bằng bootstrap và p bằng randomization test đổi dấu theo tuần. |

Đơn vị xếp hạng của runner là danh sách tuần × scope trước MMR. Các chiều thông
tin vẫn cần được lấy mẫu đủ để phân tích nhóm theo kế hoạch nghiên cứu. Có thể
dùng hai tuần holdout ban đầu cho kết quả mô tả. Để xét thay cấu hình, runner cần
ít nhất sáu tuần holdout có gain ở cả hai scope, CI 95% có cận dưới lớn hơn 0,
`p < 0,05` và các độ đo top 5 không xấu đi ở từng scope. Sáu tuần là mức tối
thiểu để kiểm định hai phía có thể đạt p dưới 0,05, chưa bảo đảm đủ công suất.
Chốt số tuần và mức cải thiện có ý nghĩa nghiệp vụ trước khi mở holdout. Báo
ΔNDCG@10 theo từng tuần và từng scope trong `holdout_by_scope`, với `null` cho
kỳ/scope không có gain dương. Nếu các tuần còn phụ thuộc do cửa sổ tin chồng lấn, ghi
nhận giới hạn của CI và kiểm định theo tuần. Chỉ có một phép so sánh xác nhận
trên holdout. Nếu thiết kế thêm phép so sánh, áp dụng Holm theo kế hoạch nghiên
cứu. Cần đo lại trên danh sách đầu ra sau MMR và hạn mức theo chiều trước khi
đề xuất đổi cấu hình vận hành. [Cawley & Talbot, JMLR 2010](https://jmlr.org/papers/v11/cawley10a.html),
[Smucker, Allan & Carterette, CIKM 2007](https://maroo.cs.umass.edu/pdf/IR-591.pdf)

Đầu vào là JSONL đã đóng băng, mỗi dòng một sự kiện trong một scope. Pool phải
chứa toàn bộ ứng viên dùng để so các phương án, với tối thiểu 10 sự kiện có nhãn
người mỗi tuần/scope. Dùng một mã sự kiện chung cho bản dịch và bài đăng lại,
gán sự kiện vào kỳ đầu tiên nó đủ điều kiện trong bộ replay. Tại mỗi kỳ chỉ
dùng bài và nguồn đã có tại mốc chốt kỳ đó. Một sự kiện có thể có hai nhãn
scope trong cùng tuần. Nếu ngân sách chỉ đủ chấm một pool rút gọn, ghi rõ cách
tạo pool trước khi chấm và giới hạn kết luận vào pool đó. Tin chưa chấm phải
được để riêng, không gán nhãn 0. [Büttcher và cộng sự, SIGIR 2007](https://www.nist.gov/publications/reliable-information-retrieval-evaluation-incomplete-and-biased-judgements)

Người chấm đọc nguồn và trả lời câu hỏi «Tin này nên được ưu tiên đến đâu trong
báo cáo tuần của scope này?». Che điểm LLM, thứ hạng và trọng số. Dùng cùng
mốc chốt tuần cho hai người. Thang sau là đề xuất để BO duyệt trước khi chấm.

| `grade` | Mức ưu tiên đọc trong kỳ |
| --- | --- |
| 3 | Nên đọc trước vì có thông tin cụ thể và quan trọng với scope trong kỳ. |
| 2 | Có thông tin cụ thể, hữu ích để đưa vào báo cáo tuần. |
| 1 | Có liên hệ với scope nhưng giá trị chủ yếu là bối cảnh hoặc tham khảo. |
| 0 | Không hữu ích cho báo cáo của scope trong kỳ. |

Giữ `grade` tách khỏi `relevance` (điểm LLM chuẩn hóa về 0–1). Ghi lý do ngắn
cho các ca đánh đổi giữa tin mới, tin nhiều nguồn và tin sát scope. Hai người
chấm độc lập phần giao nhau, tính α trên nhãn gốc rồi phân xử bất đồng trước
khi chạy E5. [Hayes & Krippendorff, 2007](https://www.asc.upenn.edu/sites/default/files/2021-03/Answering%20the%20Call%20for%20a%20Standard%20Reliability%20Measure%20for%20Coding%20Data.pdf)

```json
{"week":"2026-10-05","scope":"o_cu","event_id":"event-001","relevance":0.667,"freshness":0.8,"sources":0.39,"penalty":0,"grade":2,"label_origin":"human"}
```

`week` là ngày thứ Hai. Dùng độ chính xác đầy đủ của R/F/S/P từ lượt replay
đã khóa ngày tham chiếu. Các số trong dòng mẫu đã được làm tròn để minh họa
schema. Từ 10/11/2026, runner tính NDCG@10, P@5 và số tin nhãn 0 trong top 5 theo kỳ
vọng trên mọi thứ tự của các tin đồng điểm ([McSherry & Najork, ECIR 2008](https://doi.org/10.1007/978-3-540-78646-7_38)),
không phá đồng hạng theo `event_id` nữa. Runner ghi mã SHA-256 của dataset và
báo kết quả theo từng scope. Để tái lập, lưu thêm ngày tham chiếu, phiên bản
cấu hình, model, prompt và pool nguồn cạnh file dữ liệu.

```powershell
make ranking-evaluate EVALUATION_ARGS="--dataset data/evaluation/e5_items.jsonl --test-start 2026-11-02 --grid-step 0.01"
```

Ngày 08/11/2026, ba bộ dữ liệu E4 có tổng cộng 503 dòng chưa có nhãn người.
Truy vấn PostgreSQL chỉ đọc ghi nhận 2 dòng ứng viên của `cham_soc_sau_sinh`
và 6 dòng của `o_cu` từ các lượt thật có trạng thái `held`, cùng 0 phản hồi.
Số dòng theo lượt chạy có thể gồm cùng sự kiện xuất hiện lại. Chưa có bộ
holdout E5 có nhãn người để tính NDCG@10 và P@5 cho việc chọn trọng số.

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

## 7. Đoạn giải thích có thể dùng trong báo cáo

> Công thức xếp hạng được xây dựng như một giả thuyết thiết kế từ nhu cầu chọn tin
> đọc trước: liên quan đến scope, mới, có độ phủ nguồn độc lập và có dấu hiệu cần
> thận trọng. Dạng cộng có trọng số được chọn làm mốc đơn giản, dễ kiểm tra từng
> đóng góp. Nghiên cứu trước hỗ trợ việc thử tín hiệu thời gian và xét phụ thuộc
> nguồn, nhưng chưa xác nhận dạng hàm và bộ tham số của BC02. Các giá trị 0,4/0,3/0,3,
> bán rã 14 ngày, bão hòa 5 nguồn và mức phạt là cấu hình khởi đầu chưa được hiệu
> chỉnh. E5 sẽ so với các mốc đơn giản, kiểm tra đóng góp từng thành phần và đối
> chiếu đánh giá mù của người dùng trên dữ liệu giữ lại theo thời gian. Mục tiêu là
> xác định cấu hình có ích trong bối cảnh BC02, không chứng minh công thức đúng phổ quát.
