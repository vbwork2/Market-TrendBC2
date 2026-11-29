# Nghiên cứu mở rộng thêm 2 scope

Ngày 11/11/2026, nhánh `feat/product`. **Cập nhật cùng ngày: người dùng duyệt 2 scope ở Mục 5, thêm từ khóa Bing, tăng hạn mức LLM lên 810 lượt / 10 USD và đưa vào Excel/email** (`config/domains/thai_san.yaml`, `config/domains/ho_tro_sinh_san.yaml`). Phần dưới là nghiên cứu trước quyết định. Theo
[AGENTS.md](../AGENTS.md#khi-nào-phải-dừng-và-hỏi), thêm scope, thêm nguồn và đổi đầu ra đều phải
hỏi người dùng trước. BRD chỉ có pilot "chủ đề ở cữ" (Mục 1, 2.3). MVP đã mở thành 2 scope theo
quyết định ngày 09/11/2026. Scope thứ 3 và thứ 4 là lệch BRD mới, cần BO chốt (D1).

Nghiên cứu dùng ngưỡng 4 luồng tại thời điểm khảo sát. Từ 12/11/2026, [publish gate hiện hành](MVP_spec.md#7-publish-gate-và-tính-nhất-quán-đầu-ra) yêu cầu ít nhất 3 trong 4 luồng có tin đã xác minh trong 42 ngày trước kỳ cho từng scope.

## 1. Câu hỏi nghiên cứu

1. Kho dữ liệu hiện có đã đủ cho scope nào gần với ở cữ và chăm sóc sau sinh?
2. Muốn qua publish gate (đủ 4 luồng trong 42 ngày), mỗi scope mới còn thiếu gì?
3. Thêm scope cần sửa những gì, khi không rẽ nhánh code lõi theo `domain_id`?

## 2. Cách đo

- Dữ liệu: metadata của 23 lượt cào trong `data/crawl/*.jsonl`, bỏ trùng theo `id`, được
  4.456 bài. Ngày đăng từ 19/08/2026 tới 11/11/2026, trong đó 95% bài đăng sau 09/09/2026. Config có
  62 nguồn đang bật: 32 `newsletter_website`, 19 `web_crawl`, 6 `social_community`,
  5 `search_engine`.
- Các file này **không chứa toàn văn**. Phép đo chỉ dựa vào tiêu đề nên là **cận dưới**, vì bài có
  thể nói về chủ đề trong thân bài mà tiêu đề không nhắc tới. Muốn đo trên toàn văn phải truy vấn
  PostgreSQL (lúc đo Docker đang tắt).
- Phần đuôi tên trang trong tiêu đề được cắt ở ` - `, ` | `, `ㅣ`, `｜`. Nếu không cắt, mọi bài
  Baby News đều khớp "임신·출산" trong tên trang, làm số bài bị thổi phồng hơn 20 lần (804 so với 36).
- Từ khóa của từng ứng viên gồm 5 ngôn ngữ, ví dụ thai kỳ: `mang thai`, `pregnan`, `임신`,
  `妊娠`, `孕期`. Danh sách này là giả định, chưa được Khối Kinh doanh rà soát.

## 3. Kết quả

So sánh độ dài: hai scope hiện tại có 94 bài đủ điều kiện (`eligible_scopes`).

| Ứng viên | Tiêu đề khớp | Ngoài 2 scope hiện tại | Luồng có bài | Nhận xét từ mẫu tiêu đề |
| --- | ---: | ---: | --- | --- |
| Thai sản (thai kỳ + sinh nở, gộp) | 77 | 61 | 4/4 (31 newsletter, 26 web crawl, 12 search, 8 cộng đồng) | Nhiều tin thời sự và lời khuyên sức khỏe, ít tin dịch vụ. Có tin thị trường: hội chợ em bé, gói chăm sóc trước và sau sinh |
| Trẻ sơ sinh | 38 | 35 | 3/4, thiếu cộng đồng | Hướng dẫn chăm sóc bé. Chồng lấn mạnh với Chăm sóc sau sinh |
| Hỗ trợ sinh sản, IVF | 13 | 11 | 2/4 (newsletter, search) | Gần thị trường nhất: kỹ thuật IVF, bệnh viện, số cặp hiếm muộn. Gần như chỉ có nguồn Việt |
| Sức khỏe phụ nữ, mãn kinh, femtech | 9 | 8 | 2/4 | Có tin thị trường femtech và chính sách |
| Sữa công thức, dinh dưỡng | 6 | 6 | 2/4 | Quá ít |

Kết luận đo:

- **Chưa ứng viên nào có đủ dữ liệu để chạy thật.** Nguồn hiện tại được chọn cho ở cữ và sau sinh.
  Bing News RSS (luồng `search_engine`) chạy theo từ khóa của 2 scope cũ, nên scope mới gần như
  không có bài search riêng.
- Chỉ ứng viên Thai sản có bài ở cả 4 luồng. Cả bốn luồng cùng gom về một ít nguồn
  (`ibabynews_sitemap`, `mombaby_articles`, `vietnamnet_suc_khoe`, `mamari_public_questions`).
- Tỷ lệ tin thị trường thấp. Phần lớn tiêu đề là tin xã hội hoặc lời khuyên sức khỏe. Bộ lọc
  `market_signals` sẽ loại nhiều bài, nên số tin qua gate thực tế sẽ ít hơn nhiều so với bảng.

## 4. Tiêu chí chọn

| Tiêu chí | Lý do |
| --- | --- |
| Liền kề hành trình mẹ, cùng người dùng Khối Kinh doanh | BRD 2.4: người dùng chính là Khối Kinh doanh |
| Ít chồng lấn với 2 scope cũ | Nếu chồng lấn nhiều, cùng một tin bị gắn cả hai scope, khó đo và dễ tốn hạn mức LLM |
| Đủ 4 luồng trong 42 ngày | Publish gate từ 10/11/2026 |
| Có tin thị trường, không chỉ lời khuyên sức khỏe | BRD 3.3: dịch vụ, nhu cầu, sản phẩm, thị trường |
| Rủi ro y khoa kiểm soát được | BRD: không trình bày như khuyến cáo y khoa |

## 5. Đề xuất

Đề xuất 2 scope, kèm lý do và điểm còn thiếu. Người dùng chọn hoặc đổi.

| Scope | `domain_id` đề xuất | Lý do | Cần bổ sung trước khi chạy thật |
| --- | --- | --- | --- |
| Dịch vụ thai sản (khám thai, gói sinh, sinh mổ/sinh thường, bệnh viện sản) | `thai_san` | Bước liền trước ở cữ trong hành trình mẹ. Đủ 4 luồng trong mẫu, nhiều bài nhất | `queries` cho Bing News (vi, ko, ja, zh, en); `filter_terms` hẹp vào dịch vụ, không gồm "mang thai" đứng riêng; `topics`; rubric; rà soát chồng lấn với `cham_soc_sau_sinh` |
| Hỗ trợ sinh sản, IVF | `ho_tro_sinh_san` | Gần thị trường nhất trong mẫu (kỹ thuật, cơ sở, chính sách). Ít chồng lấn | Thiếu `web_crawl` và `social_community`. Cần nguồn mới: chính sách hỗ trợ IVF (Hàn 난임, Nhật 不妊治療 保険適用), báo cáo thị trường 辅助生殖, cộng đồng công khai. Phải hỏi trước khi thêm nguồn |

Phương án thay thế: Trẻ sơ sinh, nếu Khối Kinh doanh cần sản phẩm và dịch vụ cho bé. Không chọn làm
mặc định vì chồng lấn mạnh với Chăm sóc sau sinh, và mẫu chưa có bài cộng đồng.

Rủi ro y khoa của cả hai scope cao hơn ở cữ. Prompt và rubric phải giữ quy tắc: chỉ tóm tắt tin,
không đưa lời khuyên điều trị, phác đồ hay tỷ lệ thành công như khuyến cáo.

## 6. Việc phải làm khi được duyệt

Không sửa code lõi. Mọi thay đổi nằm trong `config/` và tài liệu.

1. `config/domains/<id>.yaml`: `dimensions` (giữ 4 chiều BRD 3.3), `queries`, `discovery_terms`,
   `filter_terms`, `topics`, `glossary`, `ranking` (sao chép trọng số đã duyệt, ghi là giả định),
   `source_groups`.
2. `config/rubrics/<id>_v1.md`: rubric độ liên quan.
3. `config/sources.yaml`: Bing News RSS theo từ khóa mới, cùng nguồn `web_crawl` và cộng đồng.
   Mỗi nguồn chờ người dùng xác nhận, `terms_status: pending`.
4. Hạn mức LLM: `max_calls_per_run: 450` hiện tính cho 2 scope × 60 tin × 3 lần gọi + 90 lần sửa.
   Với 4 scope cần khoảng 810 lần gọi, hoặc giảm `max_stories_per_scope`. Trần chi phí
   `max_cost_usd_per_run: 5` có thể không đủ (lượt gần nhất 1,11 USD cho 2 scope). Đây là thay đổi
   ngưỡng, cần duyệt.
5. Đầu ra: tiêu đề email `delivery.subject` đang ghi tên 2 scope. Excel và email thêm scope mới là
   "đổi đầu ra", cần duyệt D2.
6. `ranking_survey.llm_personas` đang mô tả vai trò ở cữ và sau sinh. Chỉ dùng cho nghiên cứu, cập
   nhật khi chạy E5 cho scope mới.
7. Cập nhật `open_decisions.md`, `requirements_traceability.md`, `MVP_spec.md`.

## 7. Thực nghiệm E10

```yaml
id: E10
fr: [FR-01, FR-03, FR-05]
papers: []
hypothesis: "Scope mới có >= 1 tin đủ điều kiện ở mỗi luồng trong 42 ngày, và tỷ lệ chồng lấn với 2 scope cũ <= 30% số tin"
baseline: "2 scope hiện tại: o_cu, cham_soc_sau_sinh"
candidate: "domain pack nháp thai_san, ho_tro_sinh_san chạy offline bằng make filter trên kho đã cào; chưa bật nguồn mới"
dataset_id: "TBD: snapshot raw_documents 42 ngày, hash"
split: "theo tuần; báo riêng từng luồng và ngôn ngữ"
primary_metrics: [eligible_docs_per_stream, market_signal_rate, cross_scope_overlap_rate, llm_relevance_ge2_rate]
language_slices: [vi, en, zh, ko, ja]
policy_approval: "không cần cho lọc offline; cần duyệt khi thêm nguồn, thêm scope chạy thật, đổi đầu ra"
run_manifest: "runs/E10/<run_id>/manifest.json"
human_review_owner: "Khối Kinh doanh"
decision: undecided
```

Ngưỡng 30% chồng lấn là giả định ban đầu, chưa có số đo. Chạy E10 bằng domain pack nháp trên DB
test. Không bật domain pack nháp trong `config/domains/` của luồng thật trước khi được duyệt.

## 8. Câu hỏi cần người dùng hoặc BO chốt

1. Chọn 2 scope nào: đề xuất ở Mục 5 hay phương án khác?
2. Cho phép tìm nguồn mới cho luồng còn thiếu không? Mỗi nguồn sẽ trình riêng để duyệt.
3. Scope mới có vào Excel/email hằng tuần ngay không, hay chỉ hiện trên dashboard trước?
4. Có tăng hạn mức LLM theo số scope không?
