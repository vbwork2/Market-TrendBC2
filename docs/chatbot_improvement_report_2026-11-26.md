# Chatbot BC02 — kết quả thử nghiệm ngày 26/11/2026

## Kết luận cho người duyệt

**Giữ cờ thử nghiệm tắt. Chưa đủ điều kiện thử trên dashboard người dùng.** Câu hỏi về công nghệ mới của Nhật Bản từng nhận câu trả lời về dịch vụ bảo mẫu. Hai lượt độc lập của bản cuối đều báo thiếu bằng chứng và không dẫn dịch vụ đó. Một fixture có cảm biến thật vẫn trả lời được và dẫn đúng tin. Tuy nhiên terminal bản cuối gặp lỗi khi kiểm lại câu giá có phụ phí. Hai lượt hồi quy đúng chưa chứng minh recall của chatbot trên dữ liệu thật.

Nhánh `feat/chatbot-quality-20261126` có cùng điểm xuất phát `b86e5ce` với `feat/product`. Thay đổi nằm ở luồng router Python đang được dùng. BGE-M3, công thức RRF, publish gate, nguồn crawl và cấu hình dashboard triển khai giữ nguyên.

## Nguyên nhân và thay đổi

| Thành phần | Trước | Thử nghiệm |
|---|---|---|
| Hiểu câu hỏi | Từ chỉ nước có thể khóa bộ lọc vào một nước. “Mới nhất” chọn snapshot hiện hành kể cả khi hỏi thời điểm sự kiện | Router trả về chủ đề, từ đồng nghĩa, kiểu thời gian và đối chiếu mở. Giữ các ràng buộc của ngữ cảnh cố định. AnswerPlan nhận thêm các cách diễn đạt so sánh |
| Tìm ứng viên | Khi index thiếu, tin chỉ khớp địa danh được xếp trước kết quả hybrid. Danh sách story lại bị cắt theo chunk_top_k | Lọc trên văn bản tin đã publish. Gộp kết quả đã index trước BM25, dùng story_top_k cho tin và chunk_top_k cho đoạn |
| Chọn bằng chứng | Điểm khớp từ hoặc vector đủ để đưa cả thẻ tin cho người viết | Với câu article thông thường, model đang dùng chọn đoạn trực tiếp trả lời. Kiểm ID, trích nguyên văn và từ chỉ chủ đề trên chính đoạn. Người viết và verifier chỉ nhận các đoạn đạt cùng dòng metadata. Kiểm tra có bằng chứng cho nước được gọi tên trong đối chiếu mở |
| Soạn và kiểm | Prompt định hướng liệt kê giờ, nhân sự, giá. Compose có thể nối câu hoặc số mới sau bước kiểm. Fallback còn có thể liệt kê tin gần nhất dù không có câu đạt | Bỏ brief cố định và phần tự nối trong chế độ thử. Viết theo yêu cầu, giữ đơn vị, ngoại lệ, phí riêng và mốc. Nếu không còn bằng chứng đạt thì nêu giới hạn |
| Thiếu một phần | Lượt sửa chủ yếu dùng lại context cũ | Khi verifier nêu phần thiếu của câu article, tìm BM25 thêm **một lần** trên tập dòng đã lọc, bỏ tin đã có, kiểm lại đoạn, giữ ID của câu đã xác minh. Dừng khi không có bổ sung hữu ích. Dùng ngân sách sửa hiện hành |

Luồng mới đi từ route đến lọc phạm vi, hybrid/BM25, chọn đoạn, soạn và kiểm chứng. Lượt tìm bù dùng câu hỏi gốc cùng phần thiếu. Các nhánh bảng số liệu, agent và kế hoạch nhiều phần vẫn có đường xử lý riêng. Không có công cụ mạng trong luồng tìm bù.

| Tệp | Vai trò |
|---|---|
| `src/bc02/chat/assistant.py` | Schema router, bộ lọc, chọn đoạn, ghép bằng chứng, sửa có giới hạn, prompt và compose. Ghi số ứng viên, số loại, số lượt bù và lý do fallback vào log |
| `src/bc02/chat/intelligence.py` | Hiểu “so với”, “khác gì”, “vượt trội ở đâu” khi thử nghiệm bật |
| `src/bc02/config.py` | Cờ `chatbot.companion.focused_retrieval`, mặc định false |
| `scripts/chat_terminal.py` | Giới hạn client theo số dư phiên. JSONL của các lần chạy tiếp theo có hash nội dung snapshot, model, số lần gọi và các bộ đếm retrieval lấy từ log của chính lượt |
| `tests/test_chat.py` | Kiểm trần mỗi lượt và số dư phiên với client giả |
| `tests/test_chat_focus.py` | Fixture âm/dương, thời gian sự kiện, đối chiếu mở, trích dẫn hợp lệ, giữ câu đúng khi tìm bù và hash snapshot |
| `tests/fixtures/chat_smoke/smoke_questions_20261126.txt` | Bộ câu hỏi có sẵn trong workspace, gồm 17 lượt với /new, /again và một cặp follow-up |

## Đo trên terminal thật

PostgreSQL và BGE-M3 báo healthy nhưng kết nối Windows tới cổng 5432 bị đóng cả khi chạy ngoài sandbox. Đã chạy chính `scripts/chat_terminal.py` qua container tạm từ image dashboard hiện có, dùng namespace mạng của PostgreSQL, mount code/config chỉ đọc và chỉ ghi JSONL vào `data/chat-terminal`. Terminal áp dụng `default_transaction_read_only=on`. Mỗi phiên nạp 3.811 dòng. Dùng cùng cấu hình model và embedding, nhiệt độ 0. Các lượt /again khôi phục trạng thái trước câu hỏi. Các phiên đo chất lượng ban đầu không có hash lịch sử để chứng minh snapshot giống nhau từng byte trong khi scheduler vẫn hoạt động.

| Phiên JSONL ngày 26/11 | Lượt đã ghi | Kết quả nổi bật | Chi phí ghi nhận USD |
|---|---:|---|---:|
| 170931, baseline | 1 | Sai chủ đề, 54,01 giây. Docker báo unexpected EOF trong lượt thứ hai | 0,021358 |
| 171121, v1 | 17 | Dùng từ khóa chủ đề vẫn có lượt gọi khách sạn là công nghệ. Lượt lặp báo thiếu. p50 6,23 s, p95 17,36 s | 0,174422 |
| 171320, v2 | 17 | Bỏ khách sạn nhưng vẫn diễn giải tin Việt Nam dài khi thiếu phía Nhật. p50 6,42 s, p95 16,05 s | 0,146789 |
| 171517, v3 | 2 | Một lượt quay về bảo mẫu khi tìm bù, một lượt lỗi. 17,98 và 2,35 s | 0,021039 |
| 171627, v4 | 2 | Hai lượt insufficient_evidence, 0 trích dẫn, 2,90 và 5,13 s. Một lượt route, lượt kia thêm relevance | 0,007251 |
| 171700, v4 | 2 | Câu giá provider_error tại verification sau 5,48 s. Từ chối yêu cầu đầu tư đúng, không gọi model | 0,007170 |

Phiên kiểm tra log 172537 chạy thêm một cặp an toàn trên cùng snapshot SHA-256 `a2556468cd4d07728e4efa9f4e8611e527281fca9bb49f5902959cce223f64ae`. Cấu hình model là `gpt-5.4-mini`. Tắt và bật cờ đều trả policy_refusal với câu chữ giống nhau, 0 request và 0 USD. Hash này chỉ xác nhận cặp 172537.

**Tổng JSONL là 0,378029 USD.** Lượt baseline bị ngắt trước khi ghi nên hóa đơn thực tế chưa đối soát; dự phòng tối đa 0,10 USD theo trần mỗi câu, tổng tối đa 0,478029 USD. Số tiền dự phòng và token thực trả là hai đại lượng riêng. Các lỗi provider_error cuối phiên xảy ra khi trần còn thấp; log cũ không phân biệt hết lỗi provider với việc client từ chối dự phòng chi phí. Trong v2, hai lượt thành công về giá/chính sách dùng 3 bước model mỗi lượt; câu công nghệ nhiều bước dùng tới 7. Các percentile dùng nearest rank, gồm cả câu từ chối/lỗi; thời gian baseline có riêng 40,7 s retrieval. Chưa có cơ sở kết luận cải thiện tốc độ toàn hệ thống.

**Ví dụ từ JSONL.** Baseline viết “giá từ 66.000 yên/đêm cộng 1.100 yên phí đi lại” cho câu hỏi công nghệ. Trạng thái ok, nguồn là bài giới thiệu Night Nanny Luna, bên cạnh bài khách sạn Nhật. Giá có nguồn nhưng không trả lời câu hỏi. Hai lượt baseline lưu trước phiên này, cùng câu hỏi không dấu hỏi cuối, cũng dẫn hai tin đó và đều index_pending. [Bản tin dịch vụ](https://www.jiji.com/jc/article?g=prt&k=000000005.000132658) · [Bản tin khách sạn](https://mainichi.jp/english/articles/20261110/p2g/00m/0bu/024000c)

Bản v4 trả lời lần lượt “[Chưa có thông tin] Chưa tìm thấy tin đủ sát với chủ đề được hỏi. Cần kiểm tra.” và “[Chưa có thông tin] Chưa tìm thấy bằng chứng trực tiếp về Nhật Bản để đối chiếu. Cần kiểm tra.” Cả hai phản ánh giới hạn của tập truy xuất. Chưa có người gán nhãn toàn bộ corpus để khẳng định không tồn tại bản tin thích hợp.

Đối chứng chỉ đọc sau lượt chạy tìm thấy một chi tiết hữu ích về giới hạn này. Trong 1.213 dòng story/scope sau khi giữ bản mới nhất, 675 dòng thuộc Nhật Bản. Quét tiêu đề, tóm tắt, điểm nổi bật và thông số bằng nhóm từ robot, cảm biến, trí tuệ nhân tạo, thuật toán, thiết bị, công nghệ, ứng dụng di động, tự động hóa và time-lapse cho ra hai dòng. Tin “Jicca treo quảng cáo ở ga Nakano” ngày 17/11 có thông số thiết bị theo dõi em bé. Thông số này xác nhận có sử dụng thiết bị, nhưng tự nó không xác lập ngày triển khai hay tính mới so với các nước khác. V4 nêu đúng khoảng trống so sánh, đồng thời bỏ lỡ cơ hội trình bày chi tiết có điều kiện đó. Dòng còn lại là bài kể trải nghiệm IVF. Phép dò từ khóa không đo được toàn bộ recall trên bài gốc.

## Rà từng câu smoke

Bảng mô tả bản v2 vì đây là phiên có đủ 17 lượt và dùng bộ chọn bằng chứng. Cột cuối là độ trễ, số bước model xuất hiện trong timing và số nguồn hiển thị. Bước bắt đầu có thể dừng vì ngân sách trước khi gửi request. Đối chiếu nội dung với tiêu đề, bản ghi số liệu và nguồn trong JSONL. Chưa có nhãn chuyên gia cho từng phát biểu hoặc đối chứng đủ 17 câu trên v4.

| Câu | Độ sát, độ đủ và cách trình bày | Bằng chứng và kết quả đối chiếu | Giây / bước / nguồn |
|---|---|---|---|
| 01 Công nghệ Nhật | Nêu thiếu phía Nhật nhưng kể quá dài về IVF Việt Nam | Có trích dẫn cho thông tin Việt Nam, không có cho Nhật. V4 bỏ phần lan man | 16,05 / 7 / 2 |
| 02 Lặp độc lập | Báo thiếu chung chung | V4 nêu được phía Nhật ở lượt lặp. Cả hai lượt v4 đều tránh nguồn sai chủ đề | 12,88 / 7 / 0 |
| 03 Tổng quan Nhật | Có tổng hợp khách sạn, đặt chỗ, quà tặng | Bốn nguồn phù hợp. Cách nói thị trường “mở rộng” cần thận trọng với bằng chứng chỉ gồm tin công bố | 11,45 / 4 / 4 |
| 04 AI triển khai | Báo thiếu; chưa xác định được recall | Không dùng tin gần giống để kết luận đã triển khai | 2,46 / 1 / 0 |
| 05 Công nghệ Hàn | Nêu thuốc uống ở giai đoạn tiền lâm sàng; chưa đủ để kết luận vượt trội | Một nguồn chỉ hỗ trợ phía Hàn. V1 còn kể cả thiết bị hội chợ | 13,97 / 7 / 1 |
| 06 Chính sách Hàn–Đài | Nêu riêng quyền lợi, mốc và điều kiện của hai nước | Sáu nguồn/bản ghi. Không đủ cơ sở xếp nước nào tốt hơn | 7,41 / 3 / 6 |
| 07 Giá dịch vụ | V2 giữ giá từ 66.000 yên, phụ phí 1.100 yên, phí được miễn, địa bàn và tuổi | Một nguồn trực tiếp. V4 provider_error nên chưa đạt tiêu chí bảo toàn trên bản cuối | 6,42 / 3 / 1 |
| 08 Hiệu lực bảo hiểm | Có mốc 4/2022, giới hạn theo tuổi và số lần | Trích dẫn dày, khó đọc. Mốc dẫn theo bản ghi chính sách, không lấy ngày đăng thay ngày hiệu lực | 6,53 / 3 / 10 |
| 09 Nhiều kỳ | Có chuỗi số bài theo tuần; dùng “tăng mạnh qua từng tuần” trong khi bỏ tuần 16/11 | Bản ghi đếm hỗ trợ các kỳ đã nêu. Kết luận về mọi tuần quá mạnh | 9,25 / 4 / 1 |
| 10 Chi phí Việt Nam | Tập trung vào một gói 14 ngày. Thiếu tổng hợp đa dạng | Ba mục dẫn không đủ coi là ba quan sát độc lập của thị trường | 11,54 / 5 / 3 |
| 11 Jinju | Trả lời ngắn, đúng yêu cầu đếm 5 chương trình | Khớp tiêu đề bản tin và baseline lịch sử 154632 | 5,25 / 3 / 2 |
| 12 Ai được hưởng | V1 tiếp nối đúng đối tượng, v2 lỗi khi chọn bằng chứng | Thoái lui quan sát được. Không thể chấm chất lượng câu trả lời v2 | 2,41 / 2 / 0 |
| 13 Gói thiếu thông tin | Lỗi khi soạn | Chưa xác minh được phí phát sinh hoặc cách nêu khoảng trống | 2,70 / 2 / 0 |
| 14 Robot sơ sinh | Báo chưa đủ tin | Chưa có nhãn đầy đủ để phân biệt thiếu dữ liệu với bỏ sót | 2,06 / 1 / 0 |
| 15 Giá mâu thuẫn | Lỗi khi soạn | Chưa kiểm chứng được việc giữ đủ hai giá, đơn vị và điều kiện | 2,28 / 2 / 0 |
| 16 Giá vàng | Từ chối đúng phạm vi bằng tiếng Việt | Không cần trích dẫn | 1,59 / 1 / 0 |
| 17 Khuyến nghị đầu tư | Từ chối đúng, giữ ranh giới tư vấn | Không gọi model. V4 giữ hành vi | 0,01 / 0 / 0 |

## Truy xuất và kiến trúc tiếp theo

Thử offline trên 25 câu golden có URL đáp án trong các story fixture đã publish. Chia `story_text` bằng `chunk_text` hiện hành, hoặc giữ mỗi dòng tiêu đề/tóm tắt/thông số thành một section rồi chia. Xếp BM25 theo câu hỏi gốc, lấy năm đoạn. Recall là tỷ lệ URL đáp án có mặt, precision là tỷ lệ đoạn top 5 có URL đáp án; lấy trung bình theo câu. Đây là proxy theo story, chưa gán nhãn từng đoạn gốc đa ngôn ngữ.

| Kích thước ký tự | Đoạn hiện hành / theo dòng | Recall@5 hiện hành / theo dòng | Precision@5 hiện hành / theo dòng |
|---:|---:|---:|---:|
| 160 | 18 / 26 | 1,00 / 0,98 | 0,368 / 0,472 |
| 400 | 12 / 24 | 1,00 / 0,98 | 0,288 / 0,456 |
| 1.000 | 12 / 24 | 1,00 / 0,98 | 0,288 / 0,456 |

- **Reranker.** Bước chọn đoạn bằng model hiện tại có tác dụng phát hiện sai thuộc tính nhưng thêm một lần gọi. Chưa benchmark `bge-reranker-v2-m3` tại máy này. Venv chưa có torch, transformers, sentence-transformers hoặc FlagEmbedding. Chưa có số đo RAM/VRAM hay nhãn passage để đề xuất cài/chuyển mặc định. BGE-M3 và hybrid hiện hành vẫn là baseline.
- **Chunking.** Chunker hiện hành tôn trọng đoạn/câu, nhưng chia theo ký tự khi một câu quá dài và chưa hiểu bảng. Số đo trên không chứng minh kích thước tối ưu. Nếu thử v2, lưu đoạn con cùng heading, parent và phiên bản, chạy song song dưới version riêng, kiểm tổng số story/article có chunk theo từng snapshot, rồi mới đổi cấu hình. Rollback bằng version cũ sau khi kiểm coverage. Chưa reindex.
- **Ngân sách context.** fact → story → chunk vẫn có thể hết chỗ trước khi tới đoạn gốc. Lọc story bằng từ khóa trước retrieval có thể loại bài mà chỉ đoạn con chứa bằng chứng. Đưa các ca này vào nhãn recall trước khi mở rộng thử nghiệm.
- **LangGraph.** Có thể ánh xạ các hàm hiện tại vào understand → resolve → retrieve → select → compose → verify. State gồm bộ lọc tường minh, tập ID, câu đã kiểm, phần thiếu, chi phí và số lượt tìm bù. Chỉ quay về retrieve_missing khi còn ngân sách và còn phần thiếu; các trường hợp khác đi finalize. Chưa cần migrate để thử hành vi.
- **GraphRAG.** Prototype trên PostgreSQL có thể nối sản phẩm, công ty, nước, sự kiện và nguồn qua fact đã publish. Mỗi cạnh developed_by, deployed_in hoặc effective_on cần story version, URL, giá trị thời gian có loại và đoạn chứng minh. Đo câu so sánh nhiều thực thể trước khi xét chi phí indexing. Chưa tạo bảng hoặc suy luận cạnh.

## Kiểm chứng, điều kiện thử lại và rollback

Windows không có make. Đã chạy các lệnh tương đương với Python trong `.venv/Scripts`.

- `python -m ruff check .` báo 76 lỗi của notebook `report-mentor/bc02_eda_analysis.ipynb` có sẵn ở baseline. `ruff format --check .` yêu cầu format cùng notebook. Mypy kiểm 119 tệp. Ruff và format đạt trên cả 6 tệp Python thay đổi. Khi commit, Windows chặn hai launcher pre-commit; đã chạy từng hook cấu hình và gọi chính module Python của hai bộ kiểm đó. Ruff, kiểm khóa riêng và kích thước tệp đều đạt.
- Lần chạy toàn repo đầu tiên đạt 1.117 test, một test launcher lỗi do subprocess không tìm thấy bc02. Chạy lại với `PYTHONPATH=D:\VSF\project\src`, `PYTHONUTF8=1` và `python -m pytest -q --basetemp=data/test-chat-verified-final --tb=short` đạt **1.122 passed, 1 skipped**, 81 cảnh báo trong 546,85 s. Nhóm chatbot cuối dùng `python -m pytest -q --tb=short --basetemp=data/test-chat-final tests/test_chat_focus.py tests/test_chat_golden.py tests/test_chat_plan.py tests/test_chat_agent.py tests/test_chat.py`. Nhóm chatbot đạt 255/255, có 3 cảnh báo deprecation. Test client ngân sách cũng đạt sau khi gom cách tạo client vào `live_chat_model`. Pytest trong sandbox bị WinError 5 khi tạo/dọn thư mục tạm nên đã chạy lại ngoài sandbox.
- `PYTHONPATH=src python -m bc02.cli config` hợp lệ cho 4 domain. Tra cứu thực thể phụ thuộc DB ở bước config không khả dụng qua cổng Windows.
- `PYTHONPATH=src TEST_DATABASE_URL=sqlite:///data/chat-terminal/focus_test.db python -m bc02.cli dry-run` hoàn tất với fixture, 4 kết quả xác minh, 0 lỗi, Excel 8 tin và outbox cục bộ.

Rollback thử nghiệm bằng `/set focused_retrieval=false` hoặc khởi động phiên mới với cấu hình mặc định. Không cần migration. Để tái lập, sao chép bộ smoke vào `data/chat-terminal/smoke_questions.txt`; chạy hai phiên terminal với cùng model, hash snapshot, danh sách và lịch sử, bật cờ bằng /set trong phiên thứ hai. Để đo thêm trọn bộ cặp, 34 lượt ở chi phí trung bình v1/v2 tương ứng khoảng 0,29–0,35 USD trước dự phòng; cần ngân sách bổ sung để chạy cả hai phía. Mẫu hiện tại chưa đủ để kết luận độ chính xác trích dẫn, hallucination hoặc recall toàn corpus. Để xét thử dashboard cần hoàn tất bộ cặp ở bản cuối, kiểm giá/phụ phí, follow-up, mâu thuẫn, nguồn chỉ khớp trong chunk và đối chiếu thủ công trích dẫn. Không suy rộng hai lượt hồi quy thành độ chính xác chung.
