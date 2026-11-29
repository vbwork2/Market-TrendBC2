# BC02 — Kế hoạch nghiên cứu và kiểm chứng (v2 proposal)

> Cập nhật: 09/11/2026. Thay thế bản phác thảo E1–E9 cũ bằng kế hoạch **BRD-first và có điều kiện triển khai**. Đây là tài liệu hướng dẫn thực nghiệm; không phải báo cáo chất lượng đã đo. Lịch sử phiên bản trước còn trong Git history.

## 1. Phạm vi và đầu ra

**BRD AI-RPT-BC02 v1.1**: cập nhật tin tức thị trường ở cữ/chăm sóc sau sinh hằng tuần, từ bốn nhóm nguồn, qua extract → clean/dedup → summarize VN/assign exactly one dimension → rank → Excel hai sheet/email. Pilot BRD gốc là ở cữ; **MVP đã được người dùng chốt ngày 09/11/2026 gồm hai scope `o_cu`, `cham_soc_sau_sinh` và dashboard Streamlit bên cạnh Excel/email**. Đây là quyết định phạm vi MVP, không phải giả thuyết chờ đánh giá; các thay đổi khác vẫn theo quy trình phê duyệt.

Tham chiếu bắt buộc:
- [BRD ↔ FR matrix](requirements_traceability.md): yêu cầu, gaps, acceptance.
- [Research evidence ledger](research_evidence.md): P01–P11, mức chứng cứ, giả thuyết, không suy diễn điểm paper sang BC02.
- [Evaluation protocol](evaluation_protocol.md): dataset, nhãn người, metrics, uncertainty.
- [Implementation instructions](implementation_instructions.md): WP0–WP7, code touch points, test/stop rules.
- [Decision log](open_decisions.md): lựa chọn/đề xuất/approval riêng biệt.

Không triển khai trực tiếp bất cứ phương pháp mới nào chỉ vì nó xuất hiện trong bảng nghiên cứu. Mọi kết quả kỹ thuật đều cần thực nghiệm có baseline và business sign-off.

## 2. Hypotheses ưu tiên

| Hypothesis | Research | FR | Baseline hiện tại | Candidate | Phép đo chính | Điều kiện trước khi thử |
|---|---|---|---|---|---|---|
| H1: thu thêm tin hữu ích quốc tế | P01 SCANAR/AIDOC | FR-01 | lexical RSS + tagged feeds | multilingual query expansion, approved search adapters, triage | incremental unique relevant stories, precision/recall trên candidate pool, cost | source/ToS/provider approved |
| H2: chất lượng text & metadata thay đổi theo ngôn ngữ | P11 | FR-02 | Trafilatura/Readability | per-language extractor/date rules | extraction F1, valid publication dates, empty rate | gold pages 5 ngôn ngữ |
| H3: clustering cấp sự kiện chính xác hơn cosine toàn văn | P02/P09 | FR-03/06 | BGE-M3 cosine 0.88; Jaccard 0.8 | sentence graph, entity/time constraints; MinHash near-copy | false merge, B-Cubed F1, independent-source count error | human same-event/repost labels |
| H4: lọc ngữ nghĩa tăng recall so với keyword | P01/P05 | FR-03/05 | lexical hints + LLM | BGE-M3 semantic prefilter; SetFit when labeled | Recall@k, WSS@95, PR-AUC, cost | sample rejected candidates |
| H5: ranking minh bạch đạt top-k hữu ích hơn | P06/P07/P08 | FR-06 | BRD V1, code V2 | RRF, MMR as ablations | NDCG@10, P@5, no relevance-zero top 5 | BO D3, fixed as-of |
| H7: summary VN source-grounded | P04 | FR-05 | current LLM + self-verification | independent claim/source evidence checks | unsupported claims/100, number/entity errors | bilingual human labels |
| H8: seeding/claims flagged đúng | rubric evidence | FR-03/06 | current LLM seeding URLs | lexical+LLM rubric and human confirmation | precision/recall, ambiguous F1 | adjudicated seeding labels |
| H6: phát hiện weak signals | P03/P10 | **optional, not BRD acceptance** | `trends.py` count ratio | BERTrend, bursts | expert-validated signals, lead time, false alarms | stable source mix, ≥8 comparable weeks |
| H9: generalization 2 scopes | P05 | **Required MVP quality validation** | common 2-scope config | per-scope calibration as optional candidate | per-scope NDCG/relevance, cross-scope leakage | labels for both scopes |

**E6 và E9 không được dùng để trì hoãn FR-01–07**, cũng không được coi là bắt buộc trong BRD.

## 3. Thứ tự work packages

1. **WP0 — Requirements & governance.** Khoá dataset/nguồn đã được duyệt; ghi nhận hai scope và dashboard là quyết định MVP đã chốt; giải quyết phần D1 về luồng nguồn và các D2–D6 chưa chốt. Định nghĩa 4 luồng trong báo cáo và trạng thái thực của từng connector.
2. **WP1 / E1 — Collection coverage.** Cần làm sớm vì tất cả nguồn bật hiện cùng một stream; publish gate yêu cầu 3 streams. Benchmark yield nguồn được duyệt trước khi xét nhiều model.
3. **WP2 / E2 — Extraction.** Đo source text và metadata gốc, đặc biệt publication dates, VI/ZH/KO/JA.
4. **WP3 / E3 — Near duplicate vs same event vs independent corroboration.** Không lấy cosine score làm bằng chứng nhiều nguồn độc lập.
5. **WP4 / E4,E7,E8 — Relevance & claim quality.** Filter cần recall; LLM cần citations chính xác và kiểm chứng độc lập, chỉ flag (không xóa) các tin quảng cáo trá hình/kiêng cữ có giá trị ngữ cảnh.
6. **WP5 / E5 — Ranking.** So V0–V4, dùng đúng `as_of` thống nhất. Khi D3 chưa phê duyệt, không đổi weight.
7. **WP6 — Delivery & dashboard.** Kiểm thử cả hai đầu ra MVP bắt buộc: Excel 2 sheet/email định kỳ/no-news **và** dashboard Streamlit cho hai scope, đều qua publish gate. D2/D5 trước SMTP thật.
8. **WP7 / E6 — Optional trends.** Chỉ khi đủ lịch sử ổn định, đúng định nghĩa tín hiệu. **E9 cross-scope regression là bắt buộc trong MVP**, thực hiện cùng E4/E5 và khi kiểm thử dashboard.
   
Đây là thứ tự phụ thuộc kỹ thuật; E1 và E2 có thể xây bộ dữ liệu song song, nhưng không kết luận E3–E5 từ văn bản lỗi.

## 4. Thiết kế dữ liệu thử

- Dataset freeze: cùng `dataset_id`, source metadata and license, `content_hash`, `repo_commit`, config, `as_of_utc`, language/source/week split. Không commit raw copyrighted text.
- Annotators: hai người chấm độc lập phần giao nhau, có adjudication và báo cáo agreement; business panel duyệt labels.
- Stratification: 5 ngôn ngữ, 4 chiều, publisher tiers, quốc gia, tuần, cả tin bị filter loại.
- Starting labels (đề xuất chưa phê duyệt): ≥300 news relevance, ≥300 event pairs, 30 extracted examples / language, 150 factual claims, 200 promotional samples.
- Holdout: theo thời gian, không tune trên kỳ đánh giá; kiểm tra near-duplicate leakage.
- Chi tiết mẫu và metric: xem [evaluation_protocol.md](evaluation_protocol.md).

## 5. Cách so sánh và ra quyết định

Đánh giá trên **cùng frozen corpus** khi so method. Report performance per language/source/time, paired confidence intervals hoặc permutation/cluster bootstrap phù hợp đơn vị phụ thuộc, cost/latency và error analysis. Chỉ promote khi baseline thực tế tốt hơn có ý nghĩa vận hành, các trường hợp bất lợi chấp nhận được, tests pass và có người phê duyệt.

Các tỷ lệ/weight hiện tại (`cosine_threshold=0.88`, `repost_jaccard=0.8`, `0.4R+0.3F+0.3S-P`, `min_observed_weeks=8`) đều là **starting configuration**; không phải tham số research-proven.

Đặc biệt: `backfill_weeks=6` nhưng `min_observed_weeks=8`. Khi ít hơn 8 kỳ lịch sử, không được xuất nhãn xu hướng tăng/giảm tin cậy; không tự hạ min_observed_weeks để demo.

## 6. Experiment card (bắt buộc)

```yaml
id: E3
fr: [FR-03, FR-06]
papers: [P02, P09]
hypothesis: "sentence-level graph giảm false merges so với cosine toàn văn"
baseline: "bge-m3, cosine=0.88, exact/url/hash, Jaccard=0.8"
candidate: "sentence graph + event time/entity checks"
dataset_id: "TBD: hash/version of approved labeled pool"
split: "chronological holdout; publisher-disjoint diagnostic"
primary_metrics: [b_cubed_f1, false_event_merge_rate, independent_source_mae]
language_slices: [vi, en, zh, ko, ja]
policy_approval: "not needed for offline comparison; needed for new acquisition"
run_manifest: "runs/E3/<run_id>/manifest.json"
human_review_owner: "Khối Kinh doanh / QC"
decision: undecided
```

Không điền số đo giả. Khi có kết quả, tạo method decision record với decision = adopt/reject/undecided, data/code/prompt/metric artifacts, reviewer, phê duyệt và rollback plan.

## 7. Output nghiên cứu dự kiến

- FR compliance report và MVP acceptance: **hai domain scopes + dashboard + Excel/email** (remaining source-stream D1, D2–D6 still tracked).
- Báo cáo hiệu suất ingestion theo 4 stream, nguồn và ngôn ngữ.
- Multilingual extraction benchmark & error heatmap.
- Event grouping false merge/split report + independent-source audit.
- Relevance ROC/PR curve và cost-vs-quality, ranking NDCG@10/P@5 table.
- Vietnamese source-claim factuality report.
- E6 weak signal research report chỉ khi đủ lịch sử và nguồn ổn định.

Mọi kết quả chưa có test/log phải ghi **not evaluated**; không mô tả kết quả fixture là hiệu quả production.
