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
| MVP bổ sung độ liên quan R để thử ưu tiên nội dung đúng nhu cầu | [open_decisions.md](open_decisions.md), bảng MVP khác BRD, mục 4; [design.md](archive/design.md), phần Ranking | Đây là điều chỉnh cần BO chốt ở D3, không phải công thức nguyên gốc trong BRD |
| Chuyển các tiêu chí thành điểm số và cộng có trọng số | [design.md](archive/design.md), công thức V2 và bảng thành phần | Tài liệu hiện có không ghi biên bản suy ra hay dữ liệu ước lượng bộ hệ số |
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
| ERR@10 (từ 12/11/2026) | [Chapelle, Metzler, Zhang & Grinspan, CIKM 2009](https://doi.org/10.1145/1645953.1646033). Người đọc đi từ trên xuống, dừng ở tin hạng r với xác suất Rᵣ = (2^grade − 1)/2³; ERR = Σᵣ≤₁₀ (1/r)·Rᵣ·Πᵢ<ᵣ(1 − Rᵢ). Tin tệ ở đầu bị phạt nặng. Đồng hạng lấy kỳ vọng chính xác trên mọi thứ tự trong khối (đa thức đối xứng sơ cấp), không lấy mẫu. Trung bình trên mọi danh sách, kể cả danh sách không có gain. |
| Tin 0 điểm trong top 5 | Chẩn đoán nội bộ, không có nguồn paper và không dùng làm độ đo báo cáo. Đếm tin nhãn 0 theo từng scope để thấy ngay trường hợp tin lệch xuất hiện ở vị trí đọc trước; vẫn là điều kiện chặn trong `ranking-evaluate`. |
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

### 6.2. Kết quả đến 10/11/2026 và đề xuất trọng số

Chi tiết các lượt khảo sát, nhãn pointwise/listwise và rà soát runner ở
[nhật ký thực nghiệm E5](archive/ranking_experiments_2026-11-10.md). Mục này là kết luận hiện hành.

**Vì sao không dò lưới nữa.** Dò 5.151 bộ trọng số trên 2 tuần dữ liệu cho ra "bộ tốt nhất" thay đổi
theo nhiễu (mục 6.4.2 của nhật ký): lần chọn 0,95/0,05/0, lần khác 0,05/0,5/0,45. Vì vậy
`make ranking-benchmark` (`src/bc02/pipeline/ranking_benchmark.py`) chỉ chấm **12 phương án khai báo
trước**, không chỉnh tham số nào theo dữ liệu, trên mọi nguồn bằng chứng đang có:

| Nguồn bằng chứng | Đơn vị | Độ đo |
| --- | ---: | --- |
| Nhãn LLM listwise, pool sau sửa prompt v11 (`listwise_20261110_062502`) | 80 tin, 4 danh sách | NDCG@10 đúng đồng hạng |
| Nhãn LLM listwise, pool trước sửa (`listwise_20261110_042836`) | 68 tin | NDCG@10 |
| Nhãn LLM pointwise (`run_20261110_041330`) | 68 tin | NDCG@10 |
| Khảo sát cặp LLM đóng vai 6 vai trò (`llm_20261110_033735`) | 432 lựa chọn | Tỷ lệ đoán đúng lựa chọn |

Mỗi nguồn quy về **độ hối tiếc**: phương án kém phương án tốt nhất của nguồn đó bao nhiêu sai số
chuẩn bootstrap. Chọn phương án có độ hối tiếc **lớn nhất** nhỏ nhất (minimax regret, Savage 1951),
tức phương án không bị nguồn nào chê nặng. Đồng điểm thì giữ baseline.

Ba độ đo trên pool listwise mới (80 tin), cột còn lại là NDCG@10 và tỷ lệ đoán đúng khảo sát.
P@5 là trung bình 4 danh sách; "Tin 0 top 5" là tổng kỳ vọng trên 4 danh sách (từ 12/11/2026
runner xuất thêm `zero_grade_at_5`). Bảng dưới rút gọn; lệnh tái lập cuối mục cho đủ 12 phương án.

| Phương án (R/F/S, hệ số phạt) | NDCG@10 | P@5 | Tin 0 top 5 | Listwise cũ | Pointwise | Khảo sát cặp | Hối tiếc tối đa |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **0,70/0,15/0,15, phạt × 0,7** | **0,744** | **0,84** | **0** | **0,799** | 0,952 | 0,843 | **1,15** |
| 0,60/0,20/0,20, phạt × 0,7 | 0,734 | **0,84** | **0** | 0,791 | 0,945 | **0,856** | 1,53 |
| 0,70/0,15/0,15 | 0,735 | **0,84** | **0** | 0,793 | 0,946 | 0,833 | 1,60 |
| Chỉ R | **0,747** | 0,80 | **0** | 0,788 | **0,975** | 0,789 | 4,65 |
| Baseline 0,40/0,30/0,30 | 0,695 | 0,77 | 1 | 0,772 | 0,926 | 0,769 | 6,09 |
| Chia đều 1/3 | 0,690 | 0,77 | 1 | 0,752 | 0,922 | 0,769 | 6,09 |
| BRD V1, không có R | 0,614 | 0,58 | 1 | 0,680 | 0,878 | 0,528 | 22,76 |

P@5 và số tin 0 trong top 5 bão hòa ở mọi phương án có R ≥ 0,5 (pool mới chỉ có 2 tin nhãn 0),
nên hai độ đo này chỉ loại được baseline, chia đều và BRD V1; NDCG@10 và khảo sát mới phân biệt
các phương án còn lại. ERR@10 (thêm 12/11/2026) trên pool mới là 0,586 cho mọi phương án có
R ≥ 0,5, 0,581 cho baseline, 0,599 cho chỉ R và 0,459 cho BRD V1: ERR dồn trọng số vào một hai
vị trí đầu, mà ở đó các phương án này đều đặt tin nhãn 2–3, nên cũng chưa phân biệt được.

Khảo sát cặp quy cờ `unreliable_source` thành P = 0,3, cùng thang P đã đóng băng trong ba bộ nhãn
(trước khi runtime đổi sang 0,07/0,21). Từ 12/11/2026 giá trị này là tham số
`--survey-unreliable-penalty` (mặc định 0,3) thay vì đọc config runtime; nếu đọc 0,21 từ runtime,
"phạt × 0,7" của khảo sát thành 0,147 và lệch thang với các bộ nhãn.

Phương án đề xuất hơn baseline ở cả bốn nguồn. Khoảng 90% bootstrap của chênh lệch so với baseline
đều dương, ví dụ listwise mới +0,049 [+0,011; +0,091]; khảo sát +0,074 [+0,035; +0,109]. Top 5 có
nhiều tin hữu ích hơn: P@5 0,84 so với 0,77.

**Đề xuất:** `relevance: 0.7, freshness: 0.15, sources: 0.15`, giữ `half_life_days: 14`,
`source_saturation: 5`; mức phạt `tier_c: 0.07`, `unreliable_source: 0.21`.

**Lý do, nói ngắn:**

1. **Độ liên quan phải thắng.** Với baseline, một bậc liên quan chỉ cộng 0,13 điểm, ít hơn lợi thế
   của một tin mới hơn hai tuần (0,15) và nhỏ hơn hẳn mức phạt 0,3. Kết quả là tin "mới nhưng lạc
   đề" có thể đứng trên tin "đúng việc nhưng cũ một chút". Với 0,7, một bậc liên quan đáng 0,23
   điểm, lớn hơn mọi chênh lệch độ mới trong một tuần báo cáo.
2. **Nhưng không bỏ hẳn độ mới và số nguồn.** "Chỉ R" đứng đầu hai bộ nhãn LLM nhưng tụt rõ ở khảo
   sát (0,789): khi hai tin cùng mức liên quan, người đọc vẫn muốn tin mới hơn, nhiều nguồn hơn.
   Giữ 0,15 cho mỗi tín hiệu để phá đồng hạng đúng hướng.
3. **Mức phạt nhẹ hơn.** Phạt 0,3 tương đương gần hai bậc liên quan trên baseline nên đè hẳn nội
   dung. Khảo sát ước lượng phạt hợp lý khoảng 0,21 (CI 0,18–0,27), đúng bằng 0,3 × 0,7. Tin vẫn bị
   hạ khoảng một bậc liên quan, vẫn giữ cờ và không bị xóa.
4. **Công thức gốc BRD (không có R) kém nhất ở mọi nguồn**, nên việc thêm R trong MVP có cơ sở.

**Giới hạn, phải đọc cùng con số:**

- Tất cả nhãn là `llm_proxy`, không phải người của Khối Kinh doanh. Người chấm và R cùng họ model,
  nên kết quả có thể thiên về R. `eligible_for_review` của runner luôn là `false` với loại nhãn này.
- Chỉ có 2 tuần dữ liệu. Ba bộ nhãn dùng phần lớn cùng một tập tin nên không độc lập với nhau. S gần
  như hằng số (0 hoặc 1 nguồn), nên chưa đo được giá trị thật của số nguồn.
- 12 phương án được chọn trước khi chạy pool mới, nhưng sau khi đã xem kết quả pool cũ (mục 6.4 của
  nhật ký). Pool mới là phép thử duy nhất chưa từng được nhìn trước.

Đây là đề xuất cho D3. Ngày 10/11/2026 người dùng duyệt áp dụng cho MVP: domain pack dùng 0,7/0,15/0,15 và mức phạt 0,07/0,21. Lý do trực tiếp: kỳ `b0dd9c93` đưa tin sức khỏe chung lên đầu, đẩy tin thị trường xuống cuối ([trạng thái MVP](mvp_status.md)). BO vẫn cần xác nhận D3 khi có nhãn người.
Lệnh tái lập:

```powershell
make ranking-benchmark EVALUATION_ARGS="--labels listwise_new=data/evaluation/e5_llm/listwise_20261110_062502/items.jsonl --labels listwise_old=data/evaluation/e5_llm/listwise_20261110_042836/items.jsonl --labels pointwise_old=data/evaluation/e5_llm/run_20261110_041330/items.jsonl --survey survey_llm=data/evaluation/survey/llm_20261110_033735/responses.csv"
```

### 6.3. Chạy lại trên 11 tuần, 4 scope (12/11/2026)

Lượt chấm đầu `listwise_20261112_064105` (768 tin, $1,40, α = 0,58) dừng ở bước dò lưới vì
3/608 sự kiện có ngày đăng khác nhau giữa các scope.

Nguyên nhân và cách sửa: mỗi scope chỉ đưa vào LLM các bài của cụm đủ điều kiện với scope đó,
và `published_date` là ngày đăng mới nhất trong các bài ấy (`src/bc02/pipeline/process.py`), nên
cùng sự kiện có thể có ngày khác nhau giữa các scope. `build_pool` từng xếp tuần theo ngày của
từng scope. Nay mỗi sự kiện nhận tuần sớm nhất trong các scope; snapshot scope ghi ngày sau mốc
chốt kỳ đó, hoặc chỉ có bài đăng sau mốc chốt, bị loại (`skipped.published_after_as_of`); người
chấm chỉ thấy bài đăng trước mốc chốt; lượt chạy cùng `started_at` (backfill) được chọn theo
`run_id` để dựng lại pool luôn cho cùng dataset. `published_date` là ngày UTC còn mốc chốt là
0 giờ thứ Hai giờ Việt Nam, nên bài đăng từ 17 giờ UTC Chủ nhật bị loại khỏi kỳ trước thay vì
chuyển sang kỳ sau.

Kết quả hiện hành dùng lượt chấm lại `listwise_20261112_071752` trên pool đã sửa: 861 ứng viên
(DB có thêm lượt xử lý trong ngày), 9 snapshot loại vì đăng sau mốc chốt, 7 thiếu ngày; danh
sách 31/08 × `ho_tro_sinh_san` (18 tin) bị loại vì câu trả lời LLM thiếu tin. Còn 843 tin,
43 danh sách, 31/08–09/11 (tuần 09/11 chưa kết thúc). `gpt-5.4-mini`, prompt `e5-grade-list-v1`,
77 lượt gọi, $1,12. Nhãn 0/1/2/3 = 128/363/298/54. Krippendorff's α thứ bậc giữa hai vai chấm
= 0,64, dưới mức 0,667 mà Krippendorff (2004) coi là tối thiểu để rút kết luận tạm. P đóng băng
theo runtime 0,07/0,21 nên benchmark chạy với `--label-penalty-scale 1.4285714285714286` để quay
về thang 0,1/0,3 của 12 phương án. Dò lưới của `ranking-llm-label` dừng vì nhiều danh sách có
dưới 10 tin; benchmark không cần điều kiện này.

| Phương án (R/F/S, phạt) | NDCG@10 | P@5 | ERR@10 | Khảo sát cặp | Hối tiếc tối đa |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0,60/0,20/0,20, × 0,7 | 0,854 | 0,750 | 0,657 | **0,856** | **0,01** |
| **0,70/0,15/0,15, × 0,7 (runtime)** | **0,855** | 0,750 | 0,657 | 0,843 | 0,98 |
| 0,60/0,15/0,25, × 0,7 | **0,855** | 0,750 | 0,657 | 0,843 | 0,98 |
| 0,70/0,15/0,15 | **0,855** | 0,750 | 0,657 | 0,833 | 1,64 |
| Chỉ R | 0,853 | **0,760** | **0,658** | 0,789 | 4,76 |
| Baseline 0,40/0,30/0,30 | 0,842 | 0,738 | 0,644 | 0,769 | 6,23 |
| BRD V1, không có R | 0,723 | 0,584 | 0,563 | 0,528 | 23,29 |

Khoảng 95% bootstrap theo danh sách, phân tầng theo scope (Sakai, SIGIR 2006), của phương án
runtime so với baseline: ΔNDCG@10 [+0,004; +0,023], ΔP@5 [0; +0,026], ΔERR@10 [0; +0,031].

Kết luận:

1. **Ba độ đo không phân biệt được các phương án có R ≥ 0,6.** Phương án runtime cho cùng thứ
   tự với 0,60/0,20/0,20 × 0,7 ở 39/43 danh sách và với 0,80/0,10/0,10 ở 41/43. R chỉ có bốn mức;
   khi wR/3 lớn hơn phần F, S và P có thể bù trong một danh sách, thứ tự gần như theo R trước,
   F/S chỉ phá đồng hạng. Hạng trên bảng đến từ khảo sát cặp, vẫn là dữ liệu cũ ngày 10/11.
2. **Không đổi trọng số.** Phương án runtime cao nhất về NDCG@10 trên nhãn mới và chỉ kém khảo
   sát cặp 0,98 sai số chuẩn, trong một sai số chuẩn ở cả hai nguồn. Theo quy tắc một sai số
   chuẩn (mục 6.1) thì giữ cấu hình đang chạy.
3. **Phải có R.** BRD V1 kém ở cả ba độ đo, khoảng tin cậy không chứa 0 (ΔNDCG@10
   [−0,152; −0,087]).
4. **Hơn baseline 0,40/0,30/0,30 nhưng ít.** ΔNDCG@10 dương có khoảng không chứa 0; ΔP@5 và
   ΔERR@10 có cận dưới bằng 0. Mức chênh khoảng 0,01 NDCG; chưa có mức cải thiện có ý nghĩa
   nghiệp vụ được chốt để đánh giá.

Lệnh tái lập:

```powershell
make ranking-benchmark EVALUATION_ARGS="--labels listwise_2m=data/evaluation/e5_llm/listwise_20261112_071752/items.jsonl --label-penalty-scale 1.4285714285714286 --survey survey_llm=data/evaluation/survey/llm_20261110_033735/responses.csv"
```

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
