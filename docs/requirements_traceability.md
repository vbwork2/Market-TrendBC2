# BC02 — FR traceability and acceptance

> Baseline: AI-RPT-BC02 v1.1 (20 Oct 2026), Sections 1–5 in `BRD_BC02_requirements.md` (primary copy since 2026-11-10; PDF archived). Statuses below are **static audit findings**, not evidence of a successful live run. **User-confirmed MVP decision 2026-11-09: two scopes and Streamlit dashboard are required**, alongside Excel/email. Other D1 aspects (source-stream deviation) and D2–D6 remain subject to applicable approvals. See `docs/README.md`.

## Business goal

BRD pilot: weekly Vietnamese evidence-grounded market updates for **ở cữ**, with postpartum-care services/products relevant to that market. **Confirmed MVP: two separate domain scopes `o_cu` and `cham_soc_sau_sinh`, plus internal Streamlit dashboard**. Required delivery remains **an Excel workbook with two sheets, delivered by email**, or no-news notification; minimum one workbook/month. No medical recommendation, strategy advice, image or video extraction, invented facts, banned-domain access or unsupported social scraping.

## Source-derived requirements vs engineering choices

| ID | BRD § / acceptance criterion | Proposed observation/evidence | Static repo status (2026-11-09) | Required action |
|---|---|---|---|---|
| FR-01 | §§3.4,5: scheduled collection; counts per **each of four** streams | run logs with attempted/accepted/rejected by stream, source, language; scheduler logs | **PARTIAL:** config 2026-11-09 has 57 enabled sources across all four streams (32 `newsletter_website` RSS, 16 `web_crawl` sitemap/web_list, 5 `search_engine` Bing News RSS, 4 `social_community` public community pages under user trial approval 06/11, `terms_status: pending`); Naver and web search API disabled. Real `make process` 09/11: each scope had verified stories from only two streams, gate held both. See D4 for the separate MVP publication threshold | Evaluate access/licensing, implement approved adapters, test run coverage and review D1 |
| FR-02 | §§3.2,5: text, original link, published/collected date; product specs and notable feedback when present; **no images/video** | 5-language annotated extraction set; date-field completeness; sample claim-to-span inspection | **PARTIAL:** Trafilatura/Readability exist; no established multilingual gold scores | E2, metadata/date benchmark and source text offsets |
| FR-03 | §§3.5–3.6,5: reject garbage, stale/off-topic; merge same-story URLs; deweight/flag questionable promotion; do not double-count repost/seeding as independent sources | labeled same-event pairs and near-copy pairs; per-language false merges; source independence audit | **PARTIAL:** canonical URL/hash, BGE-M3 cosine, Jaccard shingles and AI seeding flags; thresholds not proven on BC02. Since 2026-11-10 `social_community` posts need only a direct scope term (user decision; other streams still need a market signal); 09/11 real run filtered 2229/2231 pending documents | E3/E4/E8; distinguish exact repost, same-event reporting, and independent corroboration |
| FR-04 | §§2.3,3.6,5: DPO/VinSOC prohibited sites | negative policy tests for original URL, redirect, robots; approval evidence for blocklist | **DEVIATION:** blocklist file, flag and gate check were removed by user decision 2026-11-05 (`open_decisions.md`); only public-host, redirect and robots checks remain. No DPO/VinSOC prohibited-domain list is applied | Removed from MVP acceptance on 2026-11-10 (accepted deviation). Obtain DPO/VinSOC position; if FR-04 still applies, reintroduce a domain block with fail-closed tests |
| FR-05 | §§3.3,3.6,5: accurate **Vietnamese** summary only from source; one of 4 information dimensions; original links; conflicting/missing values flagged | human claim support, dimension accuracy, error counts by input language | **PARTIAL:** OpenAI enrichment and verification in `process.py`; no proven human benchmark. Real runs 08–09/11 held 31–96% of stories, mostly verifier rejections. Since 2026-11-10: short triage call, one repair attempt after rejection, numeric-evidence review flag, optional separate verifier model, `make llm-diagnose`; gate definition unchanged. Real run 10/11 with prompt `source-review-v11` (scope-restricted `dimension`/`topics` schema): LLM error 4.3% / 12% (was 47.6% / 52%); see `mvp_status.md` | E7, strict evidence schema and blind review |
| FR-06 | §§3.5,5: score = **Freshness + Independent sources - Penalty**; questionable sources flagged; weights pending D3 | fixed-time replay; NDCG@10/P@5; audit independent-source count and penalty | **DEVIATION:** production design includes relevance R with weights 0.4/0.3/0.3; not the original formula | Preserve V1 BRD baseline; evaluate against V2; seek D3. Real 09/11 candidates: S nearly constant, 4994/5151 weight grid points give the baseline order, so weights cannot be tuned from production data yet. `make survey-design`/`survey-fit` (pairwise Bradley–Terry) estimates trade-offs from business users; validate with `ranking-evaluate` |
| FR-07 | §§2.2–2.3,3.2,5: Excel **2 sheets**; top 5 in email, weekly sends/no-news; minimum monthly file | Excel schema test, local email payload, idempotent schedule and delivery audit; live SMTP approval | **PARTIAL:** fixture verified the 4-sheet user-approved report and outbox; pilot delivery and formal D2/D5 approval pending | Pilot in outbox; formal D2/D5 approvals |

**Static status definitions:** IMPLEMENTED BY DESIGN = code inspection only; PARTIAL = incomplete compliance, measurement or provider activation; DEVIATION = known mismatch; BLOCKED = approval or data missing. Do not label "PASS" until reproducible real-source evidence is attached.

## Exact scope boundaries from BRD

- Four dimensions (**exactly one primary dimension per story**): `dich_vu_moi`, `nhu_cau_khach_hang`, `san_pham_cong_nghe`, `thi_truong_chuyen_mon`.
- Four source streams: (1) Newsletter & website, (2) periodic web crawl, (3) search engine, (4) social & communities. Examples in §3.4 are **not** a closed whitelist and do not override DPO permissions.
- Sheet 1: VN title/summary, dimension, country, source language, canonical + merged links, publication/collection dates, independent publishers, score, conditional product specs / notable feedback, review flags and reasons.
- Sheet 2: counts by dimension/country and collected/rejected/remaining **by each stream**. Counts from collection vs processing must have explicit denominators and do not silently combine stages.
- Email: top five stories and count; no-news notification if no new eligible stories; at least one file/month.
- **MVP-only dashboard acceptance:** support both domain scopes, source-backed published summaries with per-scope filtering and period status; no unverified summary/full-text display on published pages; maintain same publish gate as Excel/email. Dashboard must not replace FR-07 delivery.
- Publication-date completeness target (§2.2): 100% stories have link AND date. Reporting a placeholder as a known date is incorrect; track missing-date rates and fail/hold or record a negotiated exception.
- No fabricated data, medical or strategic advice. Promotion/folk remedies may be reported only as **flagged claims**, never presented as clinical recommendations.

## Decisions and specification gaps

| Decision | Missing/ambiguous requirement | Owner | Status |
|---|---|---|---|
| D1 | **Scope/UI settled for MVP by user 2026-11-09:** two scopes and Streamlit dashboard + Excel/email. **Still unresolved:** four BRD streams vs current reduced MVP connector coverage and any separately required BO/DPO sign-off | User / BO / DPO as applicable | MVP scope and UI **confirmed**; source-stream policy **pending** |
| D2 | Exact Excel column names/sheet layouts; email composition | BO | Pending sign-off |
| D3 | Ranking weights, inclusion of relevance R, penalty and source independence | BO | Pending sign-off |
| D4 | Quality thresholds referenced in **absent BRD §7.2** | BO/QC | User-confirmed MVP gate since 2026-11-12: each scope needs verified stories from at least 3 of the 4 streams in the 42 days before the period, 100% story link coverage and an LLM error rate below 10%. BO/QC sign-off pending |
| D5 | Delivery times, recipient list referenced in **absent BRD §11** | BO/IT | No live SMTP without approval |
| D6 | Resources/cost ceilings | BO | Pending |
| DPO/VinSOC | Banned domains, provider ToS, retention and social access | DPO/VinSOC | Approval required |

The repo's `docs/open_decisions.md` contains user decisions and prototype defaults dated 02–03 Nov 2026. Retain them as **engineering history** and record which are formally approved; do not treat “user tested a source” as legal/compliance approval.

## Research → FR map

- E1 source coverage, query selection, multilingual coverage → FR-01.
- E2 text and metadata extraction → FR-02.
- E3 event clustering, near-duplicate and independent corroboration → FR-03, FR-06.
- E4 scope relevance and reject-noise → FR-03, FR-05.
- E5 ranking and calibration → FR-06.
- E7 bilingual summary accuracy and conflict extraction → FR-05.
- E8 seeding / suspicious-promotion flags → FR-03, FR-06.
- E6 emerging-trend detection → **research extension**, not required to satisfy FR-01–07. The Trends page itself is part of the required dashboard (counts only); Rising/Falling labels are not an acceptance criterion (decision 2026-11-10).
- E9 two-scope quality and regression → **required MVP cross-scope validation** (calibration method remains research), not part of original one-scope BRD pilot.

## Acceptance evidence bundle

For each FR, store versioned run config, source licenses/approvals, dataset hash, input counts, rejected counts/reasons, output example (redacted), human annotation, metric script, test command + result, known failures and approver. BRD §5 is the acceptance floor; external paper benchmarks inform **comparison**, never substitute for business sign-off.
# Mở rộng workspace chủ đề ngày 14/11/2026

| Yêu cầu | Phạm vi triển khai local | Bằng chứng và giới hạn |
| --- | --- | --- |
| FR-05 | Hồ sơ, chat và Markdown dẫn chiếu nhận định hoặc tóm tắt về phiên bản đã publish | Ca nguồn cùng URL, phiên bản về sau và scope bị giữ trong `tests/test_product_workspace.py`. Quan hệ đính chính cần chứng cứ đã rà soát |
| FR-06 | Danh mục dùng taxonomy hiện có và đối chiếu thay đổi giữa các snapshot | So sánh mốc tin. Công thức xếp hạng, ngưỡng và E6 tiếp tục theo quyết định hiện hành |
| FR-07 / D2 | Bản nháp Markdown local và phần xem trước chủ đề theo kỳ | Excel và email xem trước lấy cùng snapshot. Thay mẫu gửi định kỳ vẫn thuộc D2 |
| FR-07 / D2 (15/11/2026) | Sheet 3 Số liệu thị trường, mục Điều đáng chú ý ở sheet Tổng hợp kỳ và email | **Khác BRD 3.2 (2 sheet).** Người dùng duyệt; BO chưa duyệt. Test: `test_signals.py`, `test_delivery.py`, `test_web_workflow.py`; dry-run outbox 15/11 |
| FR-07 / D2 (19/11/2026) | Sheet 4 Thực thể, cột mức bằng chứng và thực thể chuẩn, Tóm tắt thị trường tuần qua, Tình hình chủ đề và Nên tìm hiểu thêm | Hai sheet BRD giữ thứ tự cột cũ. Người dùng dự án đã duyệt thay đổi, phê duyệt BO còn chờ. Đã kiểm chứng Excel và email cùng snapshot qua fixture trong `test_signals.py` và outbox. |

Xem [hướng dẫn và giới hạn đánh giá](product_workspace.md).
