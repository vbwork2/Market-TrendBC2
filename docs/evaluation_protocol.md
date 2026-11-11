# BC02 evaluation protocol — reproducible and BRD-aligned

> Version: proposed v1.0, 2026-11-09. **None of the numerical sample sizes below are approved BRD acceptance thresholds.** Owner: Data & AI; business labels and sign-off: Khối Kinh doanh/BO; prohibited sources and retention: DPO/VinSOC; testing: QC.

## 0. Prerequisites

- Obtain decisions D1–D6 and full BRD Sections 7.2 and 11 before claiming business acceptance. Missing sections must be recorded as **MISSING**, not interpreted.
- Obtain approved source list, provenance/terms and official banned domains; no credential circumvention, robots bypass, CAPTCHA solving, logging-in or image/video extraction.
- Freeze trial `dataset_id` (hash + date range + source IDs + license), `config_sha`, `model_id`, `prompt_sha`, `as_of_utc`, code SHA and dependency lock.
- Distinguish **discovered candidates**, **fetched documents**, **unique articles**, **story clusters**, **accepted scoped stories**, **published reports**. Never combine these denominators.

## 1. Annotation and splitting

Create a manually reviewed stratified set across all supported source languages VI, EN, ZH, KO, JA, time, publisher tier, four information dimensions, and negative examples. **Proposed starting sizes**: ≥300 relevance/ranking documents (approximately 150 per **confirmed MVP** scope), ≥300 same/different-event pairs, 30 extract samples per language, ≥150 summary claims, ≥200 promotion/seeding cases. Scale using error bars, prevalence and available annotation budget; low volume may make some cells impossible.

- Two annotators independently label a shared stratified subset (prefer at least 20–30% overlapping); annotate before model prediction is shown; adjudicate disagreements and report Krippendorff alpha or agreement suitable to scale.
- Relevance ordinal labels: 0=noise, 1=marginal, 2=relevant, 3=highly useful. Define examples for each scope/rubric, including negative cases (generic pregnancy article without postpartum service or relevant research).
- Same-event gold: same real-world occurrence, not merely same topic. Keep repost/independent-publisher labels as **separate** variables.
- Claims: supported / contradicted / cannot verify from source; factual entity/number/date correct; link and quoted evidence span.
- Hold out **later weeks** to avoid temporal leakage, and partition publishers where possible for generalization. Data selection cannot rely solely on results accepted by the existing filter; explicitly sample filtered-out candidates for recall.
- Do **not** use the same LLM as sole generator and judge.

## 2. Baselines, candidates, evaluation

| Experiment | Frozen baseline | Candidate | Primary measures | Diagnostic slices |
|---|---|---|---|---|
| E1 source/discovery | RSS and current lexical candidate scan | expanded multilingual keywords/tag feeds/approved search connectors | incremental **unique** relevant stories, useful yield/1k discovered, cost per useful story, language/country/stream coverage | per source, language, domain and week |
| E2 extraction | Trafilatura→Readability configured fallback | per-language extraction and metadata extraction variants | gold text F1, empty extraction, publication-date correctness, latency | 5 languages and common HTML layouts |
| E3 clustering | BGE-M3 cosine 0.88; Jaccard repost 0.8 | sentence-graph clustering, MinHash candidate retrieval, entity/date constraints | B-Cubed precision/recall/F1 + **false-event-merge rate**; independent-source count MAE | language pair, same publisher vs independent |
| E4 relevance | `scope_hints` + LLM rubric | embedding recall, SetFit, active-learning triage | WSS@95 (only if achievable), recall, PR-AUC, cost/story | negative examples, language, scope |
| E5 ranking | V0 chronological, V1 BRD formula | V2 current weighted, V3 RRF, V4 MMR | NDCG@10, P@5, irrelevant (0) in top 5, independent source precision | tier/country/language/dimension |
| E7 summaries | current LLM enrich+verification | claim-span independent verification, prompt/cross-lingual variants | supported-claim precision, unsupported facts per 100 claims, entity/number error rate | original input language, conflicting sources |
| E8 promotion | heuristic/flags | rubric-LLM + human review | precision/recall/F1, ambiguous-case false-positive rate | tier, brand mentions, sponsored text |
| E6 **optional** | weekly topic count ratio | BERTrend / burst detection | expert-confirmed signals, lead weeks, false alarms per 100 candidates | source ingestion changes, country |
| E9 **required MVP validation** | shared 2-scope configuration | scope-specific calibration (optional candidate) | per-scope E4/E5, cross-scope leakage, configuration cost | overlap, language |
| E10 **proposal** scope expansion ([doc](scope_expansion_research.md#7-thực-nghiệm-e10)) | 2 current scopes | draft domain packs `thai_san`, `ho_tro_sinh_san`, offline filter only | eligible docs per stream, market-signal rate, cross-scope overlap | stream, language, week |
| E11 **proposal** RAG chunking ([doc](chatbot_rag_research.md#8-thực-nghiệm)) | 240-char evidence segments; whole-document vector | paragraph chunks 200/300/400 tokens, overlap, context prefix | Recall@8, nDCG@10, chunks per doc, tokens per char | language |
| E12 **proposal** RAG retrieval | BGE-M3 dense, chunk level only | +BM25 RRF, +story level, +reranker, Qwen3-Embedding-0.6B | Recall@8, nDCG@10, p95 latency, abstain threshold | language |
| E13 **proposal** chatbot guardrails | RAG answer without output checks | citation enum schema, numeric check, verifier, refusals | supported-sentence rate, citation precision, refusal precision/recall, injection success, unpublished leaks, cost | intent |

### Metric definitions and pitfalls

- **Recall of discovery** must be stated as recall over a *defined labeled candidate pool*. Global Internet recall cannot be measured from a fixed RSS pool.
- **WSS@95** = work saved over random at 95% recall, for a declared candidate pool. If no operating point reaches 95% recall, report “not achieved”, not a fabricated percentage.
- **NDCG@10** uses graded human usefulness labels and a declared gain/discount. A paper's scoring convention is not an approval of D3.
- **Independent publishers** must be validated using provenance beyond unique hostnames when possible; do not count reposts as corroboration.
- **Extraction F1** uses a clearly chosen segmentation/matching rule and should be accompanied by publication-date accuracy, because the BRD specifically mandates dates.
- **Published-date completeness**: numerator stories with a verified original publication date; denominator all reported stories. A placeholder counts as missing even when flagged.
- **Report timeliness**: weekly sent (file OR no-news email) / scheduled weeks; Excel workbook/month >=1 if approved; no simulation counted as live delivery.
- **Cost**: actual paid API + compute + annotation overhead, with cost per *useful validated story*. Include error budget and latency.

## 3. Avoid dataset and source shift

1. Declare time window and report `source_stream` distributions for **every** evaluation batch.
2. Compare methods on the same frozen candidate set; new source experiments need a separate discovery-recall pool with human sampling from *all* strategies.
3. Keep ingestion schedule and source mix stable during trend experiments. Sudden source additions create apparent bursts.
4. Count **unique stories**, not articles or syndicated copies, for reported trend signals.
5. Use replay's frozen `as_of_utc` for freshness, not wall-clock time on each rerun.
6. Report missing and failed sources instead of making zero-observation weeks appear as zero market interest.

## 4. Proposed promotion decision

The BRD's quality criteria in §7.2 are unavailable. Therefore there are **no authorized pass/fail thresholds** for model quality in this document. A candidate may be proposed for adoption only after:
- agreement on labels and a non-leaking holdout evaluation;
- its per-language recall is not unacceptably reduced vs baseline; severe false merges and unsupported facts are enumerated;
- statistical uncertainty and absolute improvement over baseline are shown (e.g., paired bootstrap/permutation on grouped week/source units, with confidence intervals);
- cost, operational complexity and policy impact are justified;
- The **two-scope plus dashboard MVP decision is recorded as user-confirmed (2026-11-09)**; no longer treated as an undecided implementation option. BO signs off any separate formal governance requirements and any *further* scope/output change; DPO signs off data/provider impacts.

Prefer a simpler, cheaper baseline when differences are uncertain. Promotion requires an explicit Method Decision Record (MDR), never just a promising paper.

## 5. Required artifact structure

Each experiment writes local/review-only artifacts (not Git-committed scraped text):
```text
runs/<experiment_id>/<run_id>/
  manifest.json           # dataset hash, split, config, code, model, prompts, as_of, seeds
  metrics.json            # by language/source/week, denominators and bootstrap CI
  error_analysis.md       # false positives, false negatives, known limitations
  decision.md             # adopt/reject/undecided, evidence and business approvals
```

Record raw article text only in permitted storage with the approved retention policy. The public repo must not contain acquired web content, credentials or recipients.

## 6. Minimum CI and end-to-end checks

- No network in test suite, using fixture and MockTransport.
- Re-run `make config`, `make lint`, `make test`, `make dry-run` for pipeline changes.
- Ensure banned and redirected host requests fail closed, robots failures are skipped, 403/429 handling is respected.
- One story contains distinct original links after merge; different events never merge merely because semantically similar.
- Missing dates are flagged and **not counted as compliant publication dates**.
- Different language text receives correct original language and Vietnamese source-backed output.
- Excel contains exactly the approved two sheets; emails include top 5 and story count; no-news, monthly file and duplicate weekly send paths are tested.
- **Confirmed MVP UI:** Streamlit dashboard supports `o_cu` and `cham_soc_sau_sinh`, checks scope isolation, source links, per-scope publish pointer and same published snapshot used by Excel/email; no fixture content shown as real output.
- Production external calls/SMTP require explicit approval and separate operational evidence.
