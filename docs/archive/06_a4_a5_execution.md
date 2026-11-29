# Triển khai A4/A5 và mở demo ngày 06/11/2026

Đã triển khai phần code của A4/A5, kiểm tra offline và chạy thử A4 bằng OpenAI thật.
Chưa hoàn tất nghiệm thu A5: hai kỳ thật liên tiếp, PostgreSQL/pgvector, BGE-M3 và SMTP
thật vẫn cần kiểm chứng. Không dùng fixture hoặc đổi thời gian máy để tuyên bố đã có hai kỳ thật.

## A4: nhận định, nguồn và bằng chứng

`Content.claims` là danh sách nhận định với đường dẫn trường đầu ra, nội dung nhận định,
URL nguồn và bằng chứng. Mỗi nhận định phải có trong trường được chỉ ra; các nhận định
`summary` phải phủ hết phần chữ/số của tóm tắt. Bằng chứng ở bài liên quan không được
gắn vào URL bài chính chỉ vì cùng thuộc một nhóm tin.

OpenAI dùng bảng đoạn nguồn có ID, chia theo dòng/độ dài cấu hình
`llm.evidence_segment_chars: 240`. Schema buộc mỗi `evidence` chứa một ID dạng `s0.p1`;
code kiểm tra ID có thật và thuộc đúng URL rồi lấy nguyên văn từ nguồn, không nhờ model
gõ lại câu trích dẫn. Mọi dữ liệu nằm trong khối không tin cậy, không có tool calling.

Lượt verifier riêng kiểm tra từng `claim_index`, phát hiện nhóm lỗi entity/number/date/
attribution/unsupported/advice. Thiếu hoặc lặp index, unsupported, ID lạ, sai nguồn hoặc
nhận định không có trong đầu ra đều bị giữ. Verifier dùng cùng provider/model đã duyệt,
không phải nguồn ground truth độc lập. Kết quả đúng schema không tự được coi là đúng nội dung.

`Enrichment.evidence_map` lưu đường dẫn trường, URL, vị trí đầu/cuối và SHA-256 trích đoạn.
Vị trí tính bằng ký tự Python, không phải byte UTF-8. Map gồm claims, bằng chứng bài chính,
facts, thông số, phản hồi và giá trị mâu thuẫn. Khi cùng trích đoạn có ở nhiều bài, map giữ
các nguồn thực sự chứa đoạn đó thay vì đoán một nguồn duy nhất. Audit verifier và chi phí
được lưu theo lần gọi; metric tách lỗi claim và số lần verifier từ chối toàn bản nháp.

Prompt cuối `source-review-v6`. Các bản thử trước được giữ trong `data/` để đối chiếu:
hai lần dùng quote tự gõ bị giữ; verifier có trường hợp cho qua dù quote không trùng nguồn.
Bản ID đầu còn cho model ghép nhiều ID vào một chuỗi nên bị code từ chối. Bản cuối bổ sung
pattern đúng một ID và giữ nguyên tất cả chốt nội dung, URL và bằng chứng.

Chạy thật trên một bài đã thu:

- Hai request OpenAI, chi phí ghi nhận 0,01180275 USD.
- 7 claims qua verifier, 19 vị trí bằng chứng được map về nguồn.
- Kết quả lưu local tại [audit A4](../../data/a45_live_evidence_v6_20261106.json), không publish.
- Những lần thử bị giữ cũng có audit/chi phí riêng; không âm thầm đổi thành kết quả hợp lệ.

Đây là smoke test chức năng, chưa phải factual precision/recall, phép đo lỗi verifier hoặc
chứng nhận nguồn nói đúng ngoài đời. Dashboard/Excel/email tiếp tục chỉ lấy tóm tắt/link
đã qua publish gate; không xuất claims hoặc toàn văn nguồn vào đầu ra MVP.

## A5: tái xử lý và cache

`run_processing` không coi việc đã có `Article` là hoàn tất AI. Job rà lại bài thật còn
đủ điều kiện, tái dùng Article/vector có sẵn và chọn lại các trường hợp lỗi, hoãn hoặc
thuộc kỳ bị giữ. Article/Story đã ghi trước khi job ngắt được giữ để lượt sau tiếp tục;
run bị ngắt ghi `processing_failed`, không hiển thị thành trạng thái AI đạt.

Mỗi nhóm tin/scope có signature từ ID/hash/URL đầu vào, rubric, model, nội dung domain pack
và tham số tạo output. Kết quả verified đúng signature có thể dùng lại với chi phí mới 0;
kết quả chưa verified không được dùng như cache thành công. Ngân sách còn lại, hạn mức
batch, timeout và TTL không làm mất cache. Thay rubric/prompt hoặc thêm bài vào nhóm sẽ
đổi signature và yêu cầu xử lý lại.

Nhóm đã xuất bản đúng signature và kết quả điểm 0 đã hoàn tất không tự gọi lại mỗi tuần.
Kết quả hợp lệ của kỳ bị giữ được dùng lại; chỉ bài cần gọi LLM mới chiếm hạn mức
`max_stories_per_scope`. Điều này tránh một nhóm đã xử lý nhưng chưa đủ luồng nguồn cứ
chiếm hết quota, khiến các nhóm đang hoãn không bao giờ được chạy.

Lỗi AI lưu model/phiên bản prompt, chi phí thực tế hoặc khoản dự phòng của client và audit
của lần đó, không ghi chi phí bằng 0. Kết quả và lỗi được checkpoint; nếu job bị lỗi ngoài
bước AI, run ghi trạng thái thất bại và audit của chính lượt đó. Không log nội dung web
hoặc response chứa dữ liệu nguồn qua exception của bước enrich.

## Khóa giữa CLI, dashboard và scheduler

Tất cả entry point gọi cùng `run_processing` và `deliver_week`, nên cùng dùng khóa DB
`processing`/`delivery`; không chỉ dựa trên khóa trong tiến trình Streamlit.

- SQLite dùng lease trong `job_locks`. TTL xử lý là `llm.lock_ttl_minutes: 180`; kiểm tra
  chủ lease và thời hạn trước lời gọi LLM và publish, hết hạn thì dừng thay vì tiếp tục xuất bản.
- PostgreSQL dùng session advisory lock trên connection riêng; giải phóng khi ra khỏi job
  hoặc mất connection, không cho tiến trình thứ hai tự chiếm khóa chỉ vì hết TTL.
- Khóa thu thập và xử lý tách nhau: crawler có thể tiếp tục thu trong khi job tuần dùng
  tập bài đã chọn. SQLite vẫn chịu giới hạn một writer của DB.

Khóa PostgreSQL là phần code chưa kiểm chứng với PostgreSQL thật trong phiên này. Không
coi các test SQLite là bằng chứng về vận hành pgvector hoặc xử lý sự cố mạng PostgreSQL.

## Ledger gửi hằng tuần

Migration **0007** chỉ thêm `report_deliveries.status`; bản ghi cũ mặc định `sent`, không
xóa hoặc thay dữ liệu đã thu. Job tạo workbook/email từ dữ liệu publish như trước, ghi và
commit bản ghi tuần `pending` **trước** khi gọi transport, rồi cập nhật `sent` khi thành công.

Nếu transport lỗi sau khi có thể đã nhận thư, ghi `uncertain`. Lượt sau thấy `pending`,
`uncertain` hoặc `sent` đều không tự gửi lại cùng tuần. Người vận hành phải đối soát trường
hợp chưa rõ; không xóa ledger hoặc tự reset để thử SMTP lại. Bản ghi tuần không lưu địa chỉ
người nhận; địa chỉ vẫn chỉ ở môi trường. Tháng/tuần dùng timezone cấu hình; chỉ bản ghi
`sent` mới được tính là file đã giao khi xét mức tối thiểu theo tháng.

Đây là ưu tiên tránh gửi trùng khi kết quả SMTP không rõ, không phải bảo đảm thư chắc chắn
đã tới hộp thư. Chưa gửi SMTP thật và chưa đổi danh sách nhận. Outbox và email preview vẫn
là đường kiểm tra an toàn; lần SMTP đầu cần xác nhận riêng theo AGENTS.md.

## Demo đã mở

Đã sao lưu nhất quán SQLite bằng API backup từ kho crawler 1.228 bài sang
`data/a45_demo_20261106_073848.db`, áp dụng migration 0007 trên bản sao. SHA-256 kho gốc
không đổi. DB demo không có run fixture; không nạp nội dung mẫu để làm đầy báo cáo.

Demo local: [Kho bài đã cào](http://127.0.0.1:8503/?page=Kho%20b%C3%A0i%20%C4%91%C3%A3%20c%C3%A0o).
Server chỉ bind `127.0.0.1`, chạy nền và override email về `outbox`. Đã mở và kiểm tra bằng
trình duyệt Codex, thấy đúng tiêu đề kho, 1.228 bài và 30 nguồn có bài; tab được giữ mở.
Metadata đầu vào không phải báo cáo đã publish. BGE-M3 chưa có endpoint nên không chạy
toàn bộ AI/publish thật trên DB demo bằng client giả.

## Kiểm chứng

Đã chạy `make lint`, `make config`, `make test`, `make dry-run`. Bộ test mới kiểm tra:

- Sai URL, ID nguồn lạ, quote của bài khác, thiếu phủ summary, verifier thiếu/lặp index
  hoặc báo lỗi số/ngày; cả claim nhiều nguồn và vị trí bằng chứng đúng.
- Retry sau lỗi hoặc crash khi Article đã có; cache kỳ held; không đói quota; đổi ngân sách
  vẫn dùng được cache; run đã publish không gọi lại khi dữ liệu không đổi.
- Lease bận/hết hạn; giữ chi phí lỗi; reserve email trước transport; kết nối không rõ
  không gửi lại; hai tuần fixture gửi đúng một lần mỗi tuần.

Các kiểm tra hai tuần là fixture/offline, không thay điều kiện hai kỳ thật liên tiếp của A5.
Bộ kiểm tra bản cuối: **294 test đạt**, 28 cảnh báo deprecation, 79,01 giây. Ruff check,
Ruff format, mypy (54 source files) và kiểm tra hai domain pack đều đạt. Dry-run cuối trên
`data/a45_v6_dryrun_test_20261106.db` đạt gate hai scope; workbook hai sheet và email fixture
chỉ vào outbox. Pytest dùng thư mục tạm trong dự án, chạy ngoài sandbox để AppTest dùng
IPC/socket nội bộ Windows; mạng thật vẫn bị `tests/conftest.py` chặn.

Chưa kiểm chứng: PostgreSQL/pgvector thật, BGE-M3 thật, hai kỳ publish thật liên tiếp, SMTP
và chất lượng bằng nhãn người. Không deploy, thêm nguồn/provider hoặc đổi ranking/gate.
