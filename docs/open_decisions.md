# Quyết định và phần còn chờ

Cập nhật ngày 20/11/2026. Code làm theo cột "Cách MVP đang làm" cho đến khi có quyết định khác.

Các dòng "người dùng chốt" là quyết định trong phiên làm việc, **không phải phê duyệt chính thức
của BO/DPO**. Không tự đổi D1–D6; quyết định mới phải có người chốt, ngày, phạm vi, bằng chứng và
trạng thái phê duyệt. Diễn giải đầy đủ, số liệu và bối cảnh của từng mục nằm ở
[nhật ký quyết định tháng 11/2026](archive/decision_log_2026-11.md). Đối chiếu yêu cầu ở
[bảng truy vết BRD](requirements_traceability.md).

## Quyết định đã chốt

Ngày 25/11/2026, người dùng dự án chốt các điểm sau cho [TODO mục 7.4–7.5](../TODO.md#74-câu-trả-lời-ngắn-và-thiếu-chi-tiết-với-câu-hỏi-một-phần-rà-24112026).

| Mục | Quyết định | Phạm vi |
| --- | --- | --- |
| Model soạn | Thử GPT-5.4 mini qua OpenAI | Chỉ ghi đè bước `chat_answer` của benchmark golden giả lập. Router, kiểm chứng và cấu hình vận hành dùng GPT-4o mini theo phê duyệt hiện hành. |
| Thời gian tới token đầu tiên | Đo token bản nháp nội bộ | Dashboard chỉ hiện câu trả lời sau kiểm chứng. |
| Rubric | Dùng định nghĩa hiện tại, báo cả Faithfulness và Unsupported Claim Rate trên cùng mẫu số, áp trần 2% cho Unsupported Claim Rate | Trần này tương ứng Faithfulness tối thiểu 98% trên tập nhận định đã gán nhãn. |
| Ví dụ thực tế | Bỏ qua mục thu ví dụ thiếu trọng tâm trong đợt này | Các phép đo đợt này dùng fixture. |
| Bối cảnh cùng tin | Nhận định lấy từ chính tin được trích về điều kiện, phạm vi, thời điểm hoặc đơn vị tính là liên quan (Answer Relevancy) dù câu hỏi không nêu. Chốt sau khi người dùng nêu ví dụ câu trả lời quá ngắn | Áp dụng cho nhãn từ 25/11/2026 và dòng "Chi tiết khác trong tin" (`chatbot.story_context_sentences`). Bình luận, bối cảnh chính trị và mô tả quảng cáo vẫn không liên quan. |

Cùng ngày 25/11/2026, người dùng dự án yêu cầu không còn các câu như hai ghi chú của Hỏi đáp: "Đã bỏ 2 câu không đối chiếu được với nguồn; …" và "Một số tin được trích đang gắn cờ Cần kiểm tra; …". Đây là yêu cầu của người dùng dự án, chưa phải phê duyệt chính thức của BO.

| Mục | Quyết định | Hệ quả |
| --- | --- | --- |
| Ghi chú câu bị loại | Người dùng yêu cầu: không hiện ở Hỏi đáp | Câu không qua kiểm chứng vẫn bị loại. Số câu bỏ vẫn lưu trong log câu trả lời và bản ghi tóm tắt. Câu trả lời thiếu dữ liệu vẫn ghi `[Chưa có thông tin]` và `Cần kiểm tra`, mâu thuẫn vẫn nêu giá trị và gắn cờ |
| Ghi chú tin gắn cờ | Người dùng yêu cầu: Hỏi đáp không thêm dòng này | Lý do cờ vẫn hiện trên thẻ nguồn của đúng tin được trích |
| Cùng loại ghi chú ngoài Hỏi đáp | **Chờ người dùng xác nhận.** Agent hiểu "các câu như sau" gồm cả dòng "Đã bỏ n câu…" ở Tổng quan, trang chủ đề, nhận định kỳ, Excel và email, và đã gỡ trong code | Thay đổi đầu ra FR-07 cần người dùng đồng ý theo AGENTS.md. Nếu không đồng ý thì khôi phục dòng ghi chú ở `overview.py`, `topics.py`, `sections.py`, `excel.py`, `mail.py`, `artifact_workspace.py` và `artifact-workspace.js` |

Ngày 25/11/2026, người dùng dự án cho biết đã đổi `OPENAI_CHAT_MODEL` sang `gpt-5.4-mini` và yêu cầu chạy lại Docker, đo lại cả router và agent. Biến này áp dụng cho mọi bước chatbot, gồm định tuyến và kiểm chứng, nên thay phạm vi GPT-4o mini ghi ở dòng "Model soạn" bên trên. Đây là quyết định của người dùng dự án, chưa phải phê duyệt chính thức của BO/DPO. [Số đo](product_workspace.md#đo-gpt-54-mini-router-và-agent-ngày-25112026)

Actionable Intelligence theo hướng khuyến nghị có điều kiện vẫn chờ BO/DPO duyệt phạm vi.

Ngày 24/11/2026, sau khi rà lỗi gộp tin trên dữ liệu thật, người dùng dự án chọn **sửa bug và giữ `story_merge.cosine_threshold: 0.88`**. Đây là quyết định của người dùng dự án, chưa phải phê duyệt chính thức của BO. [Kết quả rà soát](product_workspace.md#rà-lỗi-gộp-tin-và-dịch-ngày-24112026)

| Mục | Quyết định | Hệ quả |
| --- | --- | --- |
| Chọn story khi gộp | Bài mới vào story **giống nhất** trong số các story vượt ngưỡng, thay cho story đầu tiên tìm thấy | Không đổi ngưỡng. Bản sao gần nguyên văn không còn bị tách khỏi bài gốc. Dữ liệu cũ chỉ đổi 1 bài đã xác minh (fnnews `1dd35b48` về story newsis `d836d8c5`), ánh xạ rollback ở `/app/data/restory_20261124.json` (volume `pipeline_data`) |
| Tin cùng sự kiện dưới ngưỡng | Chưa gộp. Cụm cùng ngôn ngữ có cosine 0,84–0,86, cụm khác ngôn ngữ khoảng 0,72 | Vẫn chờ nhãn I8 và ba ngưỡng nghiệm thu ở [instruction I8](intelligence_implementation_instructions.md#39-i8-gộp-tin-khác-ngôn-ngữ) |
| Provider dịch | Người dùng dự án chọn Gemini cho riêng bước dịch (`TRANSLATION_PROVIDER=gemini`, `GEMINI_API_KEY`, `GEMINI_MODEL`, giá token trong `.env`). Tóm tắt, kiểm chứng và chatbot vẫn dùng OpenAI | Gemini nhận cùng prompt `translate-vi-v4`, cùng kiểm tra đầu ra và hạn mức `llm.max_cost_usd_per_run`. Văn bản gửi đi là trường hiển thị của tin đã publish. Chưa có phê duyệt BO/DPO cho provider mới; để trống `TRANSLATION_PROVIDER` thì quay về OpenAI |
| Kiểm tra bản dịch `translate-vi-v4` (người dùng dự án xác nhận 24/11) | Bản dịch được giữ khi chỉ còn một từ mượn Latin đứng riêng (protein, salon, coaching). Vẫn loại chữ Hàn/Hán/Kana, `foreign_terms` và cụm hai từ Latin trở lên | Độ phủ 65,35% → 92,66% (OpenAI), 96,97% sau lượt Gemini. Đổi lại, một số từ tiếng Anh đơn lẻ có thể hiện trong bản dịch |

Ngày 23/11/2026, người dùng dự án duyệt các đề xuất cải tiến chatbot trong [TODO mục 7.1–7.2](../TODO.md#71-trả-lời-đúng-trọng-tâm-và-đủ-ý). Đây là quyết định của người dùng dự án, chưa phải phê duyệt chính thức của BO.

| Mục | Quyết định | Hệ quả |
| --- | --- | --- |
| Công cụ chatbot mới | Thêm `count_stories` (đếm tin đã xuất bản theo quốc gia, chủ đề, tuần hoặc vai trò nguồn) và `list_coverage` (scope, kỳ, quốc gia đã xuất bản) vào danh sách công cụ chỉ đọc của I7 | Hai công cụ vẫn tuân thủ quy tắc I7: chỉ đọc snapshot đã publish, không cào, không gọi mạng ngoài, không ghi DB. Làm ở TODO 7.1 C. Cập nhật mục 3.8 của instruction đợt 3 khi triển khai |
| Tự vẽ hình trong Hỏi đáp | Cho phép code tự dựng biểu đồ, sơ đồ khi người dùng không yêu cầu, nếu dữ liệu đạt ngưỡng | `chatbot.visuals.auto` mặc định `false`. Chỉ bật sau khi đo trên golden và pilot |
| Độ trễ | Đo độ trễ p50/p95 trước và sau mỗi thay đổi harness trên cùng model và golden dataset | Chưa chốt ngưỡng chấp nhận. Mỗi thay đổi bật mặc định phải có số đo ghép cặp |

Ngày 20/11/2026, người dùng dự án duyệt bốn đề xuất sau khi xem [prototype giao diện mới](../data/mockups/bc02-dashboard-prototype.html) (file cục bộ, không commit). Đây là quyết định của người dùng dự án, chưa phải phê duyệt chính thức của BO.

| Mục | Quyết định | Hệ quả |
| --- | --- | --- |
| Tín hiệu Tăng/Giảm chủ đề | Đo bằng tỷ trọng (% tin của scope có nhắc chủ đề) thay cho số tin, so với tỷ trọng gộp 4 kỳ trước | `trends.share_change_points: 5`, `trends.min_week_stories: 20`; bỏ `rising_ratio`. Vẫn giữ cổng `min_observed_weeks: 8`. Lý do: số tin tăng theo độ phủ thu thập |
| Nhận định kỳ (prompt v2) | Job tóm tắt thị trường viết luận điểm, 3–8 nhận định (lý do, mã tin, mức chắc chắn, theo dõi tiếp) và đoạn tóm tắt 200–300 từ. Người dùng cho phép chạy trên snapshot thật đã xuất bản với mức tối đa 0,30 USD mỗi lượt | `delivery.market_summary.prompt_version: market-reading-v2`. Bản nháp và bước kiểm chứng dùng chung hạn mức. Excel và email có mục "Tóm tắt thị trường tuần qua" gồm Luận điểm, Nhận định, Xu hướng và Tóm tắt kỳ. Mỗi kỳ đọc bản tóm tắt cùng phiên bản prompt đang dùng |
| Cấu trúc dashboard | Người dùng duyệt prototype và chuyển sang Streamlit với 7 trang đọc (Tổng quan, Của tôi, Xu hướng, Thị trường, Tin & nguồn, Hỏi đáp, Báo cáo) và nhóm Quản trị | Ưu tiên desktop. Các mục cũ nằm trong trang tương ứng và mở được bằng link `?page=` |
| Logo | Logo Market Trends do người dùng cung cấp thay `brand-mark.svg` | `design-system/brand-mark.svg` (biểu tượng), `design-system/logo.svg` (bản đầy đủ); sidebar dùng biểu tượng mới |

Ngày 19/11/2026, người dùng dự án trả lời [phiếu câu hỏi hướng triển khai](implementation_direction_questions.md) sau [bản phản biện](market_intelligence_review.md). Triển khai theo [instruction đợt 3](intelligence_implementation_instructions.md) và [TODO](../TODO.md). Đây là quyết định của người dùng dự án; các mục đổi đầu ra (D2) chưa có phê duyệt chính thức của BO.

| Mục | Quyết định | Hệ quả |
| --- | --- | --- |
| Người dùng | Khối Kinh doanh và có thể thêm khối khác trong tập đoàn; không B2B ngoài, không B2C | Không rẽ nhánh theo khối; chưa có khối cụ thể |
| Ranh giới nội dung | Nêu bằng chứng, khoảng trống, điều cần kiểm chứng và "Nên tìm hiểu thêm: <chủ đề/dữ liệu>". Không khuyến nghị kinh doanh hay chiến lược | Luật code bỏ câu khuyến nghị; `refuse_strategy` giữ nguyên |
| Đo giá trị | Nhật ký tự ghi hằng tuần, thời gian chuẩn bị bản tuần, đánh giá của BO cuối pilot. Không làm nút "Đã dùng trong…" | Không thêm bảng dữ liệu gắn tên mới cho việc đo |
| Pilot | Người dùng dự án là người dùng chính và người gán nhãn; không làm bản tin viết tay | Mốc go/no-go là tự đánh giá, không kết luận thống kê |
| Thị trường, workflow | Mọi thị trường đều quan trọng; làm cả W1–W5 | Ưu tiên bổ sung nguồn Việt Nam, Trung Quốc, Đài Loan vì dữ liệu đang lệch về Nhật, Hàn |
| Thứ tự | Theo bản phản biện, gộp vào TODO | TODO Giai đoạn 2–10 |
| Đầu ra mới | Dashboard và Excel/email: mức bằng chứng, Tình hình chủ đề (A3), "Nên tìm hiểu thêm", sheet Thực thể, mục "Tóm tắt thị trường tuần qua" (diễn biến, xu hướng, nội dung) trong email | Đổi D2; người dùng dự án duyệt thay đổi Excel/email ngày 19/11/2026. Hai sheet BRD giữ cột cũ, cột mới thêm ở cuối; cờ `delivery.extra_sections` để rollback |
| Bảng thực thể | 30 tên đề xuất là danh sách khởi đầu, không chốt cứng; người dùng sửa bất cứ lúc nào theo dữ liệu | Map lúc đọc nên sửa file không phải xử lý lại tin; hệ thống gợi ý tên mới và alias sau mỗi lượt publish, người dùng quyết định thêm. Ngày 27/11/2026 người dùng duyệt: chatbot đề xuất nút "Thêm vào danh mục thực thể" cho tên người đọc gõ và có trong tiêu đề/tóm tắt tin đã xuất bản của đúng một quốc gia; bấm nút mới ghi bảng `approved_entities` (Postgres, gộp với `entities.yaml` lúc đọc, file YAML thắng khi trùng). Cờ `chatbot.companion.register_entities`. Cùng ngày, theo dõi thực thể khớp thêm tin nêu tên trong tiêu đề hoặc tóm tắt, không chỉ tin có số liệu |
| Gộp tin khác ngôn ngữ | Đổi runtime nếu thực nghiệm đạt: gộp nhầm ≤ 5% và không tệ hơn baseline; bỏ sót cặp khác ngôn ngữ ≤ 40% và recall chung +15 điểm; top 10 của 4 kỳ không gộp nhầm | Cần 200 cặp nhãn người |
| Chatbot agent | Chỉ chatbot được gọi công cụ, chỉ đọc dữ liệu đã publish; pipeline xử lý tin vẫn không có công cụ; hành động lưu/xuất chỉ khi người dùng bấm | Đã triển khai dưới `chatbot.agent.enabled`. Chờ đánh giá golden set và 30 câu pilot đã che PII trước khi bật mặc định. Ngày 27/11/2026 người dùng chọn "mức 1": thêm công cụ `propose_follow` chỉ đề xuất nút theo dõi, vẫn lưu khi người dùng bấm; không cho agent tự ghi (mức 2 không duyệt). Cùng ngày, người dùng duyệt **chế độ lai** (`chatbot.companion.action_agent: true`, giữ `chatbot.agent.enabled: false` cho hỏi đáp tin tức thường dùng router `chat-v23+facts-v1+sections-v2`): khi yêu cầu liên quan đăng ký nhận tin, nhận báo cáo định kỳ hoặc thêm/theo dõi thực thể, chatbot gọi agent với `propose_follow`, `propose_watch_question` và `propose_report_subscription` (chỉ nhận mã nhóm `REPORT_RECIPIENT_GROUPS`, không đọc hay lưu địa chỉ email, chỉ lưu khi bấm nút). |
| Hạn mức | Được nâng khi phát sinh. Chatbot: 8 lần gọi, 0,10 USD mỗi câu, 3 USD mỗi ngày | Xử lý tin 10 USD và A3 0,50 USD mỗi lượt giữ nguyên |
| Nguồn mới | Mở dò ba nhóm: cộng đồng tiếng Việt công khai, PubMed/ClinicalTrials.gov, web search API | Mỗi nguồn vẫn duyệt riêng trước khi thêm vào `sources.yaml`. Web search: người dùng giao chọn theo đề xuất, chọn **Tavily** (điều khoản ngày 03/11 không hạn chế lưu Output cho mục đích nội bộ, có lọc tin mới và ngày đăng; Exa §4.2(a) cần văn bản cho phép). Trước khi cấp key phải đọc lại điều khoản hiện hành vì Nebius đã mua Tavily tháng 02/2026. API chỉ dùng để tìm URL; bài vẫn tải qua `PolicyClient` |
| Email | Chỉ outbox trong pilot | `delivery.outbox_only: true` |
| Giao diện | Thêm trang "Tổng quan nhanh" (số liệu, cập nhật mới, tin đang được nhắc nhiều), mở mặc định; Giới thiệu vẫn trong menu | `dashboard.start_page` để quay về như 13/11 |
| Vận hành | Service `pipeline` đang tắt từ 12/11; người dùng duyệt bật lại | Đã bật ngày 19/11/2026 |

Ngày 18/11/2026, người dùng dự án kiêm DPO xác nhận ba mục trong phiên triển khai Phase 0–1 theo [spec trợ lý](personal_assistant_spec.md#2-ràng-buộc-chung).

| Mục | Phạm vi được duyệt |
| --- | --- |
| Dữ liệu gắn tên tự khai | Giữ hồ sơ, lượt ghé và lượt đọc đến khi người dùng xóa. Giữ sự kiện 30 ngày, câu hỏi đã che PII theo hạn 60 ngày và bản tóm tắt chủ đề theo chính sách `retention`. |
| A4: chạy lại câu hỏi chờ | Dùng chatbot hiện có và tính vào hạn mức chatbot theo ngày. Triển khai ở Phase 3. |
| A3: bước tóm tắt chủ đề | Trần `assistant.summary.max_cost_usd_per_run` là 0,50 USD mỗi lượt xử lý. Triển khai ở Phase 5. Cấu hình mặc định tắt. |

Ngày 14/11/2026, người dùng giao triển khai local luồng theo dõi chủ đề, hỏi đáp theo ngữ cảnh và bản tổng hợp nháp trong Streamlit. Theo dõi là trạng thái chung trên máy và bản nháp ở trong phiên. Mẫu Excel/email định kỳ vẫn theo D2. Phần diễn ngôn phục vụ nghiên cứu và review local; phát hành cho người đọc cần có bằng chứng và kết quả review. Xem [hướng dẫn workspace](product_workspace.md).

Ngày 15/11/2026, người dùng duyệt các đề xuất P3, P1, P2, P7 trong [giá trị sản phẩm đợt 2](product_value_v2.md#5-đề-xuất-tiếp-theo-xếp-theo-giá-trị): báo số liệu thay đổi giữa các kỳ; mục "Điều đáng chú ý" do code chọn theo quy tắc trên dashboard, sheet Tổng hợp kỳ và email; Excel thêm sheet thứ 3 "Số liệu thị trường"; chatbot có intent tra cứu số liệu (`chat-v6`). "Điều đáng chú ý" chưa dùng LLM viết lại câu. Lịch gửi, người nhận và quy tắc SMTP không đổi. Đây là duyệt của người dùng dự án, chưa phải phê duyệt BO cho mẫu gửi chính thức (D2).

| Ngày | Quyết định của người dùng | Hệ quả trong code và cấu hình |
| --- | --- | --- |
| 03/11 | Demo chạy thật, không dùng mock; `CONTACT_EMAIL` là tùy chọn | Dashboard không đọc fixture; thiếu cấu hình AI thì khóa thao tác; User-Agent luôn có tên BC02 |
| 03/11 | Chọn OpenAI cho trích xuất và kiểm chứng | `LLM_PROVIDER=openai`, model mẫu `gpt-5.4-mini`; điều khoản dữ liệu vẫn chờ DPO |
| 03/11 | Lọc lại kho đã cào bằng bộ lọc offline, không xóa dữ liệu | Lệnh `filter`, nút lọc lại; bộ lọc từ khóa scope + tín hiệu thị trường cùng đoạn (giả thuyết E4) |
| 03/11 | Dashboard thành web app E2E, tách trang Thu thập, Xử lý AI, Kiểm tra xuất bản | Chuyển trang không kích hoạt thu thập hay xử lý; tải Excel và email xem trước không chiếm suất gửi tuần |
| 04/11 | Bật 11 nguồn RSS; chưa làm mạng xã hội trực tiếp, email newsletter, Sogou WeChat, Baidu | `config/sources.yaml`; The Star (Playwright) tắt vì không đọc được robots |
| 05/11 | Bỏ blocklist | Xóa `config/blocklist.txt` và check `blocked_urls`; lệch FR-04. Chặn host không public, redirect và robots vẫn bắt buộc |
| 05/11 | Thu thập liên tục 2 giờ/lần, thu rộng rồi lọc sau | `crawler.poll_interval_minutes: 120`, `discovery_filter: none`; nguồn quá rộng dùng `scope_hints` |
| 05/11 | Thêm 26 nguồn theo BRD Mục 3.4; Bing News RSS là luồng `search_engine` tạm | 8 RSS, 13 sitemap, 5 Bing News RSS |
| 05/11 | Trang Kho bài đã cào chỉ hiện metadata | Không hiện toàn văn hay tóm tắt chưa publish |
| 05/11 | Hai hướng triển khai: A (BGE-M3 + OpenAI) cho MVP, B (model local) là nghiên cứu | [implementation/](implementation/README.md); MVP không phụ thuộc hướng B |
| 06/11 | Thử cộng đồng công khai: Mamari QA, Hello Bacsi, MarryBaby | Luồng `social_community`, chỉ lấy bài chính, `terms_status: pending` |
| 06/11 | AI tự chấm rubric trong thực nghiệm A1–A3 | Kết quả ghi `origin: ai`, không phải ground truth |
| 09/11 | **MVP có đúng 2 scope và bắt buộc cả dashboard Streamlit lẫn Excel/email** | `o_cu`, `cham_soc_sau_sinh`; hai đầu ra dùng chung dữ liệu đã qua publish gate |
| 09/11 | Dòng nhắc AI chỉ hiện ở Tổng quan kỳ và Danh sách tin | Dùng chung hằng `NOTICE`; Excel và email giữ nguyên |
| 09/11 | Mở rộng nguồn công khai đa quốc gia trong hai scope | Thêm 5 nguồn cơ quan nhà nước; HardwareZone và SingaporeMotherhood chưa bật vì điều khoản |
| 10/11 | Publish gate cần đủ cả 4 luồng nguồn cho mỗi scope | Ngưỡng lịch sử, được thay bằng quyết định ngày 12/11 |
| 10/11 | Trang Xu hướng thuộc dashboard bắt buộc; nhãn Tăng/Giảm là thử nghiệm E6 | Chỉ đếm tin |
| 10/11 | Bỏ tiêu chí "không có URL bị cấm trong đầu ra" khỏi nghiệm thu MVP | Lệch FR-04 vẫn ghi nhận |
| 10/11 | `BRD_BC02_requirements.md` là bản BRD chính, PDF là bản lưu | Không sửa nội dung BRD |
| 10/11 | Bài cộng đồng chỉ cần từ khóa scope để thành ứng viên; không mở rộng `filter_terms`, không bật lọc ngữ nghĩa | `scope_only_streams`, bộ lọc `scope-market-v2` |
| 10/11 | Giảm lỗi LLM: phân loại ngắn trước, sửa một lần khi verifier bác; gate giữ ngưỡng < 10% | `max_calls_per_run: 200`, `max_repair_attempts: 1`, prompt `source-review-v9` |
| 10/11 | E5 dùng nhãn LLM thay nhãn người; khảo sát cặp bằng LLM đóng vai | `make ranking-llm-label`, `make survey-llm`; nhãn `llm_proxy` không đủ điều kiện duyệt D3 |
| 10/11 | Kiểm tra và sửa lỗi luồng cào, lọc, AI; cho phép chạy thật cả luồng (không SMTP) | Prompt `source-review-v11`: schema chỉ nhận mã `dimension`/`topics` của scope. Kết quả ở [trạng thái MVP](mvp_status.md) |
| 10/11 | Đếm luồng trên tin đã xác minh của scope đăng trong 42 ngày trước kỳ, kể cả từ các lượt trước | `publish_gate.source_stream_window_days: 42`; tỷ lệ lỗi LLM < 10% |
| 10/11 | Hạn mức AI 25 → 60 tin/scope | `max_stories_per_scope: 60`, `max_calls_per_run: 450`, trần 5 USD/lượt giữ nguyên |
| 10/11 | Backfill: tải lại link tới 84 ngày cho riêng lượt backfill; dựng lại kỳ tuần quá khứ, mỗi kỳ dùng mốc thứ Hai 01:00 của tuần đó; không tạo Excel/email cho kỳ quá khứ | `make backfill-crawl`, `make backfill-periods`; kỳ quá khứ không thay kỳ mới hơn đã xuất bản. Thu thập định kỳ và xử lý tuần giữ cửa sổ 42 ngày |
| 10/11 | Prompt `source-review-v12`: tóm tắt tối đa 3 câu, mỗi claim một đoạn trích; claim không khớp chữ được sửa một lần | Giảm verifier bác do tóm tắt quá rộng |
| 10/11 | Model trở lại `gpt-5.4-mini` sau khi thử `gpt-4o-mini` (lỗi LLM 30,8%/33,3% so với 4,3%/12%) | `OPENAI_MODEL` trong `.env`; lỗi 401/403/404 của provider dừng cả lượt thay vì giữ từng tin |
| 10/11 | Duyệt chạy thử 4 nguồn mới cho luồng thiếu của Ở cữ: PTT BabyMother (cộng đồng), Baby News sitemap, Con Cưng cẩm nang, Mẹ và bé Đài Loan (`web_crawl`) | `terms_status: pending`; PTT chỉ lấy bài chính, xóa dòng tác giả, đẩy bài và IP trước khi lưu. Rà soát ở [archive/source_review_2026-11-10.md](archive/source_review_2026-11-10.md) |
| 10/11 | Prompt `source-review-v13` và schema chặt hơn: `source_url` chỉ nhận URL đầu vào, `claims.field` chỉ nhận trường văn bản, verifier chỉ trả ID đoạn nguồn; lần sửa nhận đủ mọi lỗi một lúc; mâu thuẫn trong một tài liệu ghi vào `review_reasons` | Thuộc yêu cầu giảm lỗi LLM; ngưỡng gate và quy tắc verifier giữ nguyên |
| 10/11 | Phản hồi dashboard thành dữ liệu E5 | `make ranking-feedback`, nhãn `label_origin: feedback`, chưa hiệu chỉnh thiên lệch vị trí nên chỉ mô tả |
| 10/11 | Tinh giản `docs/`: gộp và lưu trữ, không xóa nội dung | Tài liệu lịch sử ở [archive/](archive/) |
| 10/11 | Ranking: nghiên cứu, benchmark rồi trình trọng số kèm lý do; chưa đổi runtime | Domain pack giữ 0,4/0,3/0,3 cho tới khi người dùng hoặc BO chốt D3; đề xuất ở [ranking_rationale.md](ranking_rationale.md) |
| 10/11 | **Sửa chất lượng tin qua gate sau rà soát lượt `b0dd9c93`** (người dùng duyệt A, B, C) | A: prompt `source-review-v14` chỉ gắn `unreliable_source` cho quảng cáo trá hình và kiêng cữ dân gian (BRD 3.5), tiêu đề và tóm tắt bắt buộc tiếng Việt, bảng thuật ngữ `glossary` trong domain pack, chuẩn hóa `country_aliases`. B: bỏ `需求` khỏi `market_signals`, thêm từ về giá, xử phạt, đóng cửa, ra mắt. C: trọng số 0,7/0,15/0,15, phạt × 0,7 (`tier_c` 0,07, `unreliable_source` 0,21) theo [ranking_rationale.md](ranking_rationale.md#62-kết-quả-đến-10112026-và-đề-xuất-trọng-số); `max_stories_per_dimension` 2 → 3. Người dùng duyệt C thay BO cho MVP; D3 vẫn cần BO xác nhận khi có nhãn người |
| 10/11 | Thêm nguồn cộng đồng 82cook (bảng tự do, tìm theo nội dung 산후조리원) để bù luồng `social_community` của Ở cữ | `cook82_postpartum_center`, `terms_status: pending`; chỉ tiêu đề, thân bài, ngày đăng. Connector cộng đồng nhận URL có query qua `article_query_keys`/`article_query_pattern`. Đã loại BabyHome, Baby-Kingdom, Dcard (HTTP 403), Webtretho (không phân giải tên miền), DCInside (không hoạt động), trang tìm kiếm Mamari (kết quả không có trong HTML), mama.cn (bài cũ) |
| 11/11 | **Sửa lỗi dịch và cờ `Cần kiểm tra` sau rà soát lượt `81b1bdd7`** (người dùng duyệt A, B2, B3, C) | A: prompt `source-review-v16`: 만/万/萬 = 10.000, địa danh Hàn theo Revised Romanization, bảng thuật ngữ áp dụng cả tiêu đề; claim ghi "N triệu" cho "N만/万/萬" trong đoạn trích bị trả về sửa trước verifier (`myriad_unit`); tiêu đề không chứa cách dịch nào của `glossary` dù đoạn trích có thuật ngữ thì gắn cờ. B2: bỏ luật gắn cờ "đã sửa sau lần kiểm chứng đầu". B3: mỗi `review_reasons` có `kind`; `relevance_or_post_type` không gắn cờ, cờ chỉ còn khi có lý do giữ lại. C: giữ `cosine_threshold: 0.88` tới khi có nhãn người. **B1 chưa làm:** bỏ cờ khi số liệu chỉ thiếu `unit`/`as_of` trái BRD 3.6 (thiếu dữ liệu phải gắn cờ), cần BO duyệt ngoại lệ |
| 11/11 | **Thêm scope `thai_san` (Dịch vụ thai sản) và `ho_tro_sinh_san` (Hỗ trợ sinh sản, IVF)** theo [nghiên cứu scope](scope_expansion_research.md) | Domain pack, rubric v1 (nháp, chờ Khối Kinh doanh rà soát); thêm từ khóa vào 5 nguồn Bing News RSS (không thêm host); `max_calls_per_run` 450 → 810, `max_cost_usd_per_run` 5 → 10; Excel/email có 4 scope, tiêu đề email đổi thành "mẹ và bé" |
| 11/11 | Người dùng yêu cầu bổ sung nguồn cho cả 4 scope, ưu tiên `thai_san` và `ho_tro_sinh_san`. Thêm 5 nguồn đã dò: Mamari 妊活, Hello Bacsi cộng đồng mang thai (cộng đồng); BioNews, Gia đình & Xã hội SKĐS, Health Chosun (`web_crawl`) | `terms_status: pending`. Rà soát và ứng viên bị loại ở [archive/source_review_2026-11-11.md](archive/source_review_2026-11-11.md) |
| 11/11 | **Chatbot hỏi đáp RAG** theo [nghiên cứu chatbot](chatbot_rag_research.md): chỉ tìm trong DB, bỏ chức năng chạy công cụ cào; model `gpt-4o-mini` qua API; lưu lịch sử, context và memory người dùng 30 ngày. Người dùng kiêm vai DPO duyệt việc gửi câu hỏi và nội dung bài tới LLM và việc lưu lịch sử | Trang "Hỏi đáp", `make index`, `make chat`, mục `chatbot` trong `pipeline.yaml`, `OPENAI_CHAT_MODEL`. Nếu quy trình quản trị cần văn bản DPO/BO riêng, bổ sung chứng cứ |
| 12/11 | Lượt backfill đọc sâu hơn danh sách của nguồn cộng đồng đã duyệt để có lịch sử kỳ cho bảng xu hướng | `backfill_max_pages` theo nguồn, chỉ dùng ở `make backfill-crawl`: Mamari cat. 1 = 100 trang (site chỉ giữ khoảng 4 tuần), Mamari cat. 6 = 60 trang (khoảng 84 ngày). Thu thập 2 giờ/lần giữ `max_pages` |
| 12/11 | Thêm 3 RSS chuyên mục của ibabynews (출산, 임신, 테마칼럼), cùng host đã duyệt, để Ở cữ có luồng newsletter trong các kỳ quá khứ. Người dùng duyệt sau khi dò cả nguồn cộng đồng và newsletter | `ibabynews_birth`, `ibabynews_pregnancy`, `ibabynews_theme_columns`. Rà soát và ứng viên bị loại ở [archive/source_review_2026-11-12.md](archive/source_review_2026-11-12.md) |
| 12/11 | **Benchmark E5 trên 2 tháng dữ liệu, 4 scope; giữ trọng số runtime** 0,7/0,15/0,15, phạt 0,07/0,21. Người dùng duyệt nâng trần chi phí chấm nhãn và sửa cách dựng pool E5 | `ranking_labels.max_cost_usd` 1 → 2. Độ đo báo cáo: NDCG@10, P@5, ERR@10 (Chapelle và cộng sự, CIKM 2009); "tin 0 top 5" chỉ còn là chẩn đoán. `build_pool`: một tuần cho mỗi sự kiện, bỏ snapshot và bài đăng sau mốc chốt, chọn snapshot theo `run_id` khi trùng `started_at`. Nhãn `listwise_20261112_071752` (843 tin, α 0,64, $1,12; lượt đầu `listwise_20261112_064105` $1,40 bị thay). Kết quả ở [ranking_rationale.md](ranking_rationale.md#63-chạy-lại-trên-11-tuần-4-scope-12112026). Nhãn `llm_proxy`, D3 vẫn chờ BO khi có nhãn người. Chưa sửa: `published_date` lưu ngày UTC trong khi kỳ chốt theo giờ Việt Nam |
| 12/11 | **Người dùng chốt ngưỡng xuất bản MVP từ 4 xuống ít nhất 3 trong 4 luồng nguồn cho mỗi scope** | `min_source_streams_per_scope: 3`. Tính trên tin đã xác minh trong cửa sổ 42 ngày. Kiểm thử bằng fixture và client giả cho các ca 3 luồng đạt và 2 luồng bị giữ. D4 chờ BO xác nhận |
| 12/11 | Người dùng yêu cầu xem báo cáo theo kỳ và xem trực tiếp email tổng hợp | Trang Báo cáo đặt tên tuần theo khoảng ngày giờ Việt Nam, dùng lượt đã xuất bản gần nhất của mỗi scope trong tuần. Email tổng hợp theo kỳ kèm nội dung tóm tắt tin nổi bật. Việc mở kỳ quá khứ chỉ tạo file xem trước theo yêu cầu. Mẫu chính thức vẫn chờ D2 |
| 12/11 | **Sửa theo rà soát đầu ra các kỳ đã xuất bản** (379 dòng tin được chọn; người dùng duyệt toàn bộ đề xuất) | Xu hướng: mỗi tuần mỗi scope chỉ đếm snapshot mới nhất (`unique_rows`); trước đó 11 lượt chạy lại trong tuần 09/11 làm 6/7 chủ đề Chăm sóc sau sinh hiện "Tăng". Chọn tin: `ranking.min_selected_relevance: 2`, `max_selected_age_days: 14`, bỏ tin thiếu tiêu đề; tin không có ngày vẫn được chọn; công thức điểm giữ nguyên. Lọc: link bài là trang tag/tìm kiếm bị loại (`listing_url_patterns`, lý do `listing_page`, bộ lọc `scope-market-v3`). Rubric `thai_san`, `ho_tro_sinh_san` v1.1 nêu rõ điểm 0 cho tin ở cữ, sau sinh, IVF ngoài scope. `myriad_unit` bắt thêm 억/亿/億 đọc thành tỷ. Dịch `translate-vi-v2`: dùng `glossary`, quy đổi 만/万/억 thành số đầy đủ, dịch chữ nước ngoài ngoài ngoặc. `make up` luôn build lại image vì lượt `6bfb59db` chạy image cũ còn trọng số 0,4/0,3/0,3. Ngưỡng chọn tin là giả định ban đầu, đo lại ở E5/E6; D3 vẫn chờ BO |
| 13/11 | **Chatbot không lưu lịch sử hội thoại, chỉ giữ context** (người dùng yêu cầu; thay phần "lưu lịch sử" của quyết định 11/11) | Cuộc trò chuyện đang mở chỉ nằm trong phiên trang, mất khi tải lại hoặc bấm "Cuộc trò chuyện mới"; `context_turns` lượt gần nhất gửi kèm câu hỏi. DB chỉ ghi nhật ký mỗi câu trả lời: intent, các bước, ID context, nguồn, lỗi, câu bị bỏ, model, phiên bản prompt, chi phí; không có câu hỏi hay câu trả lời. Memory giữ nguyên. Nhật ký và memory tự xóa sau 30 ngày. Dòng hội thoại cũ trong `chat_messages` chưa xóa, tự hết hạn theo `history_days` |
| 13/11 | **Sửa lỗi RAG chatbot** sau câu hỏi "thông tin về chăm sóc sau sinh kì này" trả fallback | `chat-v3`: (1) sau lần sửa cuối, bỏ câu không qua kiểm chứng và giữ câu đúng, kèm dòng "Đã bỏ n câu… Cần kiểm tra"; fallback chỉ khi không còn câu nào; (2) bộ định tuyến nhận tuần hiện tại cho "kỳ này/tuần này/mới nhất" và xếp yêu cầu tổng hợp một scope theo kỳ vào `report`; (3) truy xuất `article` chỉ giữ bản mới nhất của mỗi tin + scope (chỉ mục có 2990 story doc cho 957 tin + scope), context mỗi tin một thẻ. Chưa đo lại golden set |
| 16/11 | **Giao diện dashboard giữ trạng thái ngày 13/11; phần mới chỉ thêm vào** (người dùng yêu cầu) | Menu, trang mở đầu (Giới thiệu), Tổng quan kỳ, Báo cáo, Kiểm tra xuất bản và bố cục Hỏi đáp trở lại như 13/11. Cập nhật của tôi, Chủ đề, Số liệu thị trường, Bản tổng hợp (và Rà soát diễn ngôn khi bật) là nhóm "Theo dõi thị trường" thêm ở cuối thanh bên. Phạm vi hỏi đáp, bảng số liệu, câu hỏi tiếp và nút thử lại nằm trong trang Hỏi đáp cũ; câu gợi ý từ trang khác chỉ gửi khi bấm. Thay đổi mới cần người dùng xem lại trước khi thay phần đã có |

Ngày 24/11/2026, người dùng yêu cầu thay **Hồ sơ của tôi** bằng trang **Hồ sơ** có thể tạo và chuyển giữa nhiều hồ sơ. Danh sách thực thể thuộc từng hồ sơ. Phần nhận báo cáo gồm người hoặc vai trò đọc báo cáo và nhóm email lấy từ biến môi trường. D5 áp dụng khi đưa địa chỉ nhận thật vào vận hành. [Hướng dẫn Hồ sơ](product_workspace.md#hồ-sơ-a1)

Ngày 27/11/2026, người dùng thay quyết định tạo/chuyển nhiều hồ sơ: dashboard chỉ còn hai tài khoản cố định `admin` và `demo`, phải đăng nhập bằng mật khẩu hash. Thông tin cá nhân, theo dõi và thao tác xóa dữ liệu gắn với tài khoản đang đăng nhập. Trang cập nhật thông tin không còn nút tạo hoặc chuyển hồ sơ; muốn đổi tài khoản phải đăng xuất rồi đăng nhập lại. Xóa dữ liệu hồ sơ không xóa tài khoản đăng nhập.

Trong bản dùng thử, `admin` có quyền vận hành, cập nhật chỉ mục, thêm thực thể vào danh mục dùng chung và cài đặt người nhận báo cáo. `demo` thử luồng đọc dữ liệu đã xuất bản, Trợ lý, hồ sơ và tải báo cáo. Hồ sơ `demo` được chia sẻ giữa các phiên đăng nhập cùng tài khoản.

Hash mật khẩu của hai tài khoản được lưu trong bảng `dashboard_accounts`, tách khỏi bảng hồ sơ. Lệnh nhập hash cũ giữ mật khẩu hiện tại và chỉ thêm tài khoản chưa được thiết lập. Xem [cách đặt mật khẩu và chuyển hash cũ](../README.md#docker-và-database).

## MVP khác BRD

| # | BRD | Cách MVP đang làm | Người chốt |
| --- | --- | --- | --- |
| 1 | Đầu ra là Excel qua email. Dashboard để giai đoạn sau. | **Chốt MVP 09/11/2026:** Excel 2 sheet qua email (FR-07) **và** dashboard Streamlit, cùng đọc dữ liệu đã qua publish gate. Khác BRD nhưng là output bắt buộc của MVP | BO / project user (confirmed scope) |
| 1b | Excel 2 sheet (BRD 3.2). | **Từ 15/11/2026:** thêm sheet 3 "Số liệu thị trường" (số liệu đã kiểm chứng và số liệu thay đổi), sheet Tổng hợp kỳ và email thêm mục "Điều đáng chú ý". Hai sheet gốc giữ nguyên cột | Project user 15/11/2026; BO chưa duyệt (D2) |
| 2 | Pilot chỉ có chủ đề ở cữ. | **Chốt MVP 09/11/2026:** chạy đúng 2 scope `o_cu` (Ở cữ) và `cham_soc_sau_sinh` (Chăm sóc sau sinh) | BO / project user (confirmed scope) |
| 3 | Thu thập theo 4 luồng. | Cấu hình có 4 luồng. `social_community` chỉ gồm 4 nguồn cộng đồng công khai được người dùng cho phép thử ngày 06/11/2026 (Mamari QA, Hello Bacsi x2, MarryBaby), `terms_status: pending`; không có Xiaohongshu, Douyin, Reddit, Naver Cafe. Naver API vẫn tắt. | BO, DPO |
| 4 | Điểm gồm độ mới, số nguồn, điểm trừ. | Thêm điểm độ liên quan R. V1 vẫn giữ công thức gốc để so sánh. | BO (D3) |
| 5 | Không có bước phân tích xu hướng; "phân tích chuyên sâu" ngoài phạm vi (Mục 2.3). | Trang Xu hướng trên dashboard đếm tin đã publish theo tuần và `topics`, không kết luận hay khuyến nghị. Excel không có cột xu hướng. | BO |
| 6 | Ngưỡng chất lượng tối thiểu ở Mục 7.2 (D4); file BRD thiếu mục này. | Publish gate theo từng scope tạm thay D4. Từ 12/11/2026, cần ít nhất 3 trong 4 luồng có tin đã xác minh trong 42 ngày trước kỳ. Scope không đạt thì giữ kỳ cũ. | Người dùng chốt cho MVP; chờ BO xác nhận D4 |
| 7 | Không có EDA. | EDA chỉ đọc kho, chạy ngoài luồng tuần, chỉ tạo đề xuất chỉnh nguồn/luật lọc (`eda_plan.md`). | Người dùng |
| 8 | Luồng 1 gồm RSS và email đăng ký nhận tin; luồng search gồm Sogou WeChat, Baidu, Google. | Chỉ RSS; search qua Bing News RSS theo từ khóa, Naver API và một web search API chờ duyệt. Không làm email newsletter, Sogou WeChat, Baidu (AGENTS.md). | BO, DPO |
| 9 | Thu thập "không giới hạn trong một danh sách nền tảng hay đường link cố định". | Nguồn phải được người dùng xác nhận trước khi thêm; search API theo từ khóa là phần mở rộng ngoài danh sách. | BO |
| 10 | FR-04: áp dụng danh sách website bị cấm do DPO, VinSOC cung cấp. | Ngày 05/11/2026 người dùng bỏ blocklist. Chỉ còn chặn host không public. | BO, DPO, VinSOC |
| 11 | Thu thập hằng tuần theo lịch. | Thu thập liên tục 2 giờ/lần; xử lý và gửi vẫn hằng tuần. | Người dùng |
| 12 | Pilot chỉ có chủ đề ở cữ. | Từ 11/11/2026 có 4 scope: thêm `thai_san` và `ho_tro_sinh_san`, vào cả dashboard và Excel/email | BO (D1) |
| 13 | Không có chatbot; "phân tích chuyên sâu, khuyến nghị chiến lược" ngoài phạm vi (Mục 2.3). | Chatbot chỉ trả lời từ tin đã publish, mỗi câu có trích dẫn, từ chối tư vấn y khoa và chiến lược, số liệu xu hướng do code tính | BO, DPO |

Đối chiếu đầy đủ từng mục BRD với MVP ở `MVP_spec.md` Mục 3. Ngày 04/11/2026 người dùng xác nhận
chưa đưa vào MVP: luồng mạng xã hội trực tiếp, email newsletter, Sogou WeChat, Baidu, MCP cho search.
Mục 3.3 tách các mục này khỏi các việc còn chờ của MVP: web search, nguồn web crawl, D4, D5, D6.
Không mặc định provider web search được chọn sẽ cung cấp kết quả Google.

## Chờ phê duyệt trước khi chạy thật

- **Dashboard và 2 scope đã được người dùng chốt cho MVP ngày 09/11/2026.** Nếu quy trình quản trị yêu cầu văn bản BO phê duyệt riêng, cần bổ sung chứng cứ; không xem đây là câu hỏi lựa chọn phạm vi triển khai nữa.
- Chốt D2 (cột Excel, nội dung email) và D5 (lịch gửi, danh sách người nhận). Cần máy chủ SMTP nội bộ và địa chỉ gửi do IT cấp. Trước khi chốt, email chỉ ghi vào `data/outbox`.
- Blocklist đã bỏ theo quyết định ngày 05/11/2026. Nếu DPO/VinSOC vẫn yêu cầu FR-04, cần làm lại
  chốt chặn domain trước khi coi bộ thu thập tuân thủ BRD.
- DPO xác nhận cách dùng dữ liệu công khai, điều khoản nguồn và thời hạn lưu văn bản thô 90 ngày.
- DPO đọc điều khoản của Exa và Firecrawl. Sau đó so sánh bằng 100 truy vấn thật. Đề xuất ngày 03/11/2026 đổi sang Tavily và Exa, xem `docs/web_search_proposal.md`.
- Chốt nhà cung cấp LLM API đã được duyệt. Ngày 03/11/2026, người dùng chọn OpenAI cho bước trích xuất và kiểm chứng (`LLM_PROVIDER=openai`). Vẫn cần DPO xác nhận điều khoản dữ liệu và chốt model, đơn giá.
- Khối Kinh doanh rà soát danh sách `topics` của 2 domain pack. Đây là từ vựng cố định cho trang Xu hướng.
- Từ 05/11/2026 cấu hình có đủ ba luồng: `newsletter_website` (RSS), `web_crawl` (sitemap) và `search_engine` (Bing News RSS); từ 06/11/2026 thêm `social_community`. Đối chiếu config ngày 09/11/2026: 57 nguồn bật (32 `newsletter_website`, 16 `web_crawl`, 5 `search_engine`, 4 `social_community`). Lượt `make process` thật ngày 09/11 mỗi scope có hai luồng nên cả hai scope bị giữ ([nhật ký rà soát](archive/07_mvp_review.md)).
- Khối Kinh doanh cử 2 người gán nhãn.
- Khối Kinh doanh xác nhận danh sách nguồn và từ khóa ban đầu.

## Thiếu trong tài liệu

- Bản BRD (bản chính `BRD_BC02_requirements.md` từ 10/11/2026) kết thúc ở Mục 5. BRD có nhắc Mục 7.2 về ngưỡng chất lượng và Mục 11 về lịch gửi, nhưng hai mục này không có trong file. Nếu có bản đầy đủ, hãy thêm vào `docs/`.
- Các mục tiêu nghiệm thu trong `docs/archive/design.md` là đề xuất, chưa được BO chốt.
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
