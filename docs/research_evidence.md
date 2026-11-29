# BC02 — evidence ledger and method decisions

> Review status: literature-grounded **candidates**, not proven BC02 improvements. Access dates: 2026-11-09. Bibliographic references are listed with authoritative landing pages where available. Measurements and claims in cited papers belong to their own datasets, not the BC02 corpus.

## Problem decomposition

BC02 is **high-recall multilingual horizon scanning + evidence-grounded news curation**. In strict FR-01–07 scope, "market trends" means useful, recent verified market news and repeatable weekly synthesis. An automatic weak-signal detector is an **optional extension**; do not introduce it as a hidden FR or claim trend discovery solely from publication volume.

### Evidence ledger

| Ref | Paper / source | Method and paper-supported scope | BC02 baseline → candidate | Transfer limitation | Experiment |
|---|---|---|---|---|---|
| P01 | Schmidt et al. (2025), *Horizon Scans can be accelerated using novel information retrieval and artificial intelligence tools*, [arXiv:2504.01627](https://arxiv.org/abs/2504.01627) | SCANAR automates article retrieval/dedup/ranking; AIDOC prioritizes relevant entries; reports ~62% review effort reduction at 95% recall **on their datasets** | keyword-based discovery/filter → semantic+active-learning review queue | Healthcare scans ≠ confinement service news; no BC02 recall claim | E1, E4 |
| P02 | Nikolaidis, Kovacikova & Androutsopoulos (2026), *Cross-lingual Clustering of News Stories using Embeddings-based Community Detection*, [ACL Anthology](https://aclanthology.org/2026.findings-emnlp.104/) | Sentence-level cross-lingual embeddings create a similarity graph for community detection; consumer-hardware configurations benchmarked | BGE-M3 whole-document cosine (0.88) → sentence graph/community detection | Other news domains/language distribution; evaluate VI/EN/ZH/KO/JA separately | E3 |
| P03 | Boutaleb et al. (2024/2025 preprint), *BERTrend: Neural Topic Modeling for Emerging Trends Detection*, [arXiv:2411.05930](https://arxiv.org/abs/2411.05930) | Distinguishes noise, weak and strong evolving-topic signals | fixed topic weekly-count heuristic → BERTrend as **offline comparison only** | Sparse weekly BC02 news and coverage shifts can create false bursts | E6 |
| P04 | Qiu et al. (2023), *mFACT* multilingual factual consistency benchmark, [arXiv:2305.13632](https://arxiv.org/abs/2305.13632) | Addresses factual consistency evaluation across languages | source-grounded single LLM check → claim/span-level human audit and optional independent verification | Benchmark domain/languages differ; no automated judge can certify claims alone | E7 |
| P05 | Tunstall et al. (2022), *Efficient Few-Shot Learning Without Prompts (SetFit)*, [arXiv:2209.11055](https://arxiv.org/abs/2209.11055) | Few-shot sentence embedding classifier framework | keyword-only or LLM relevance → fine-tuned few-shot classifier | Needs representative human labels; class imbalance and 5-language support unmeasured | E4/E9 |
| P06 | Cormack, Clarke & Büttcher (2009), *Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods*, [PDF](https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf) | Unsupervised combination of multiple ranked result lists | weighted additive R/F/S → RRF **comparative baseline** | Fusion may improve ordering but hide scoring interpretability; cannot silently replace BRD formula | E5 |
| P07 | Carbonell & Goldstein (1998), *The use of MMR, diversity-based reranking for reordering documents and producing summaries*, [ACM DOI](https://doi.org/10.1145/290941.291025) | Re-rank for relevance/diversity trade-off | top-k scalar rank → MMR as **post-ranking** experiment | Diversity might remove important related corroboration; preserve source counts/evidence | E5 |
| P08 | Järvelin & Kekäläinen (2002), *Cumulated gain-based evaluation of IR techniques*, [ACM DOI](https://doi.org/10.1145/582415.582418) | Graded relevance evaluation using DCG/NDCG | heuristic inspection → human graded judgments and NDCG@10 | Requires reliable labels and declared relevance scale | E5 |
| P09 | Bagga & Baldwin (1998), *Entity-based Cross-document Coreferencing Using the Vector Space Model*, [ACL Anthology](https://aclanthology.org/P98-1012/) | Early cross-document coreference evaluation (B-Cubed framework lineage) | anecdotal merge checks → pairwise/B-Cubed precision and recall | Metrics alone may obscure harmful false event merges | E3 |
| P10 | Kleinberg (2003), *Bursty and Hierarchical Structure in Streams*, [ACM DOI](https://doi.org/10.1145/775047.775061) | Models bursty changes in streams | ratio-to-baseline → burst baseline for optional emerging signals | Volume biased by source intake, article syndication, missing weeks | E6 |
| P11 | Bournonville et al. (2025), web page content extraction comparison, [research PDF](https://dias.users.greyc.fr/publications/sigir2025.pdf) | Studies extraction methods across multilingual content | Trafilatura/Readability fixed order → per-language extraction comparison | Verify paper bibliographic record/experimental setup before claiming any precise gains | E2 |
| P12 | Del Corso, Gullì & Romani (2005), *Ranking a stream of news*, WWW 2005, pp. 97–106, [PDF](https://archives.iw3c2.org/www2005/proceedings/docs/p97.pdf), DOI 10.1145/1060745.1060764 | Ranks a news stream by modelling article generation, topic clusters and story evolution over time; combines time-awareness with source and event importance | supports using both F and S → no specific weight ratio | Full text not reviewed in detail: **TO VERIFY** formulas before citing any parameter | E5 |
| P13 | Dong et al. (2010), *Towards recency ranking in web search*, WSDM 2010, [talk](https://videolectures.net/wsdm2010_dong_trr/) | Classifier detects recency-sensitive queries; a learned ranker (GBrank) trades recency against popularity features; weights are learned, not set by hand | fixed hand weights → weights learned from labelled data | Web search queries, not weekly market reports; feature-importance details from a secondary summary, **TO VERIFY** | E5 |
| P14 | Wang, Dong et al. (2012), *Joint relevance and freshness learning from clickthroughs for news search*, WWW 2012, [PDF](https://www.cs.virginia.edu/~hw5x/paper/p579.pdf) | Learns the relevance–freshness trade-off from click logs; the trade-off varies by query | LLM proxy labels → dashboard feedback as implicit labels (`make ranking-feedback`) | Clicks are position-biased; BC02 feedback volume is small; needs unbiased-estimation care | E5 |
| P15 | Chen et al. (2024), *BGE M3-Embedding: Multi-Lingual, Multi-Functionality, Multi-Granularity Text Embeddings Through Self-Knowledge Distillation*, [arXiv:2402.03216](https://arxiv.org/abs/2402.03216) | One model gives dense, sparse and multi-vector retrieval; 100+ languages; inputs up to 8,192 tokens | whole-document dense vector for merging → chunk-level dense + lexical for RAG | Paper benchmarks are not BC02 questions; Vietnamese query to CJK evidence must be measured | E12 |
| P16 | Zhang et al. (2025), *Qwen3 Embedding: Advancing Text Embedding and Reranking Through Foundation Models*, [arXiv:2506.05176](https://arxiv.org/abs/2506.05176) | Embedding and reranking models 0.6B/4B/8B, Apache 2.0; reports MMTEB scores | BGE-M3 → Qwen3-Embedding-0.6B as comparison only | Larger models raise self-hosting cost; first-author list from secondary summary, **TO VERIFY** | E12 |
| P17 | *Rethinking Chunk Size For Long-Document Retrieval: A Multi-Dataset Analysis* (2025), [arXiv:2505.21700](https://arxiv.org/abs/2505.21700) | Fixed-size token chunks 64–1024 without overlap; best size depends on dataset and embedding model | 240-char evidence segments → token-based chunks | Figures read from a search summary, **TO VERIFY** against the paper | E11 |
| P18 | Chunk size and overlap study on Natural Questions (2026), [arXiv:2601.14123](https://arxiv.org/abs/2601.14123) | Reports no measurable gain from overlap; suggests 150–300 tokens for QA | default overlap 0, test 1 paragraph | Title, authors and figures from a search summary, **TO VERIFY** | E11 |
| P19 | Chunking taxonomy and reproducibility study (2026), [arXiv:2602.16974](https://arxiv.org/abs/2602.16974) | Best method is task-dependent; simple structure-based splitting is strong for in-corpus retrieval | paragraph-boundary chunks as baseline | Title and authors **TO VERIFY** | E11 |
| P20 | Pham et al. (2026), *VN-MTEB: Vietnamese Massive Text Embedding Benchmark*, Findings of EACL 2026, [ACL Anthology](https://aclanthology.org/2026.findings-eacl.86) | 41 Vietnamese datasets in 6 tasks, translated from MTEB | reference for Vietnamese embedding candidates | Translated from English; not cross-lingual vi→ko/zh/ja retrieval | E12 |
| P21 | BAAI, `bge-reranker-v2-m3` model card, [Hugging Face](https://huggingface.co/BAAI/bge-reranker-v2-m3); TEI supported models, [docs](https://huggingface.co/docs/text-embeddings-inference/supported_models) | Multilingual cross-encoder reranker; TEI serves XLM-RoBERTa rerankers on `/rerank` | no rerank → optional rerank | TEI docs do not name this model explicitly, **TO VERIFY** with a local run | E12 |
| P22 | Anthropic (2024), *Introducing Contextual Retrieval*, [blog](https://www.anthropic.com/news/contextual-retrieval) | Prepends document context to each chunk before embedding and BM25 | chunk text only → deterministic title/source/date prefix (no LLM call) | Vendor blog, not peer reviewed; BC02 uses a code-built prefix, not the LLM-written one | E11 |
| P23 | OWASP (2025), *Top 10 for LLM Applications 2025*, [genai.owasp.org](https://genai.owasp.org/llm-top-10/) | Risk list: LLM01 prompt injection, LLM06 excessive agency, LLM08 vector and embedding weaknesses, LLM10 unbounded consumption, among others | checklist for chatbot guardrails | A newer edition may exist, **TO VERIFY** numbering before citing | E13 |
| P24 | Greshake et al. (2023), *Not what you've signed up for: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection*, [arXiv:2302.12173](https://arxiv.org/abs/2302.12173) | Retrieved web content can carry instructions that hijack an LLM application | crawled text as untrusted data block, no tools | Attacks evolve; fixture suite covers known patterns only | E13 |
| P25 | Gao et al. (2023), *Enabling Large Language Models to Generate Text with Citations* (ALCE), [arXiv:2305.14627](https://arxiv.org/abs/2305.14627) | Benchmark and metrics for citation precision and recall | sentence-level citations required by schema | English QA datasets; reuse the metric definitions only | E13 |
| P26 | Es et al. (2023), *RAGAS: Automated Evaluation of Retrieval Augmented Generation*, [arXiv:2309.15217](https://arxiv.org/abs/2309.15217) | Reference-free LLM-judged faithfulness and relevance scores | reference for automatic checks | LLM judge cannot certify claims alone (see P04) | E13 |

**No method is approved solely by this table.** In particular, do not claim P01 results are BC02 precision/recall, treat P03 as a BRD obligation, or equate cross-document coreference with independent publisher verification.

## Preferred candidate experiments, not defaults

### H1 — Collection high-recall (FR-01/03)

- Baseline: existing RSS/web_list and lexical `scope_hints` before full-page fetch.
- Candidates: query expansion from the existing multilingual domain pack; search API after provider approval; source-tag feeds; selective semantic post-fetch filter and active-learning labeling, inspired by P01.
- Measure: **recall among annotated discoverable candidates**, incremental unique relevant stories, cost per *useful* story, source/language-country distributions, link/date availability and policy rejection rates. Unknown universe means **do not claim global web recall**.
- Explicit risk: semantic models cannot recover pages never discovered; improving filtering without adding channels does not satisfy 4-source-stream BRD.

### H2 — Extraction and metadata (FR-02)

- Baseline: configured Trafilatura + Readability fallback.
- Candidates: compare order, title/date metadata extraction and language-specific thresholds; use a manual gold text set.
- Measure: character/token span precision/recall or F1 with declared matching rules, non-empty rate, correct publication-date rate, latency and quality by source language.
- Do not change policy gate or scrape login-only pages.

### H3 — Dedup vs event merge vs source independence (FR-03/06)

Separate **three decisions** with independent annotations:
1. **Near-verbatim repost** (canonical URL/content hash/character shingle MinHash). Reposts are not independent corroboration.
2. **Same event** (BGE-M3 embedding and event-time/entity consistency; P02 sentence graph variant). Multiple independently reported events belong to a story, preserving source links.
3. **Independent source** (publisher ownership, origination, authorship/citation chain where available, repost/seeding flag). Cannot be inferred simply from distinct domains or a cosine threshold.

Baseline: current cosine threshold `0.88`, char-shingle Jaccard `0.8`, source ID/publisher. Evaluate false merges, false splits, B-Cubed F1, source-count error and provenance coverage on hand-labeled pairs.

### H4 — Multilingual relevance, summary and trust (FR-03/05)

- Baselines: keyword gate; LLM rubric on fetched text; existing extraction and verification.
- Candidates: BGE-M3 semantic recall stage; SetFit after enough human labels; independent claim-span checker with structured multilingual summary.
- Eval: high-recall WSS@95 / Recall@k, PR-AUC/F1, inter-annotator agreement, **claim entailment vs original source**, named-entity/number errors, and flagged conflicts by VI/EN/ZH/KO/JA. Do not ask same model to grade its own output as sole judge.
- Promotion/folk remedies: **flag and penalize**; separate clear spam exclusion from contested/low-reliability claims.

### H5 — Ranking and reporting (FR-06/07)

- **V0:** recency baseline.
- **V1 BRD:** normalized freshness + independent-source count - penalty, weights pending D3.
- **V2 experimental deviation:** existing `0.4R + 0.3F + 0.3S - P`.
- **V3:** RRF comparison (P06).
- **V4:** best of V1–V3 plus MMR post-diversification (P07).
- Keep frozen `as_of` date and original source-count provenance; report NDCG@10, P@5, relevance=0 in top 5, language/source diversity, reproducibility and cost.
- **Do not replace V1 or hard-code a winner before business D3 decision.**

### H6 — Weak signals (OPTIONAL research beyond FR scope)

Baseline current `trends.py` weekly counts/ratio; candidates P03 BERTrend and P10 burst detection. Require `>= 8` observed comparable weeks *after* approval and controlled source ingestion. Compare expert-rated validity and early detection while controlling for collection volume, syndicated copies, countries and missing weeks. `backfill_weeks=6` currently conflicts with `min_observed_weeks=8`; do not lower production gate to make a demo look successful.

## Minimum evidence-quality record per paper

Store citation, URL/DOI and verified bibliographic metadata; measured task, dataset and languages; method details sufficient to reproduce; evaluation metrics; caveats; BC02 hypothesis; baseline; cost/latency; experiment ID; validation result and decision. Mark unverified publication metadata **TO VERIFY** rather than adding invented metrics.

## Paper-to-code traceability

- `pipeline/collect.py`, `pipeline/topics.py`: H1; no new source without approval.
- `pipeline/processing.py`: H2, H3, H5.
- `pipeline/process.py`, `adapters/openai.py`: H3, H4.
- `pipeline/trends.py`: H6 **optional, no production replacement**.
- `delivery/excel.py`, `delivery/mail.py`: FR-07 acceptance (functional tests, not model-paper scoring).
- `policy/gate.py`: security/regulatory constraints (unit tests and approvals, not ML tuning).
