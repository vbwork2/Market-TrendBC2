# BC02 implementation instructions — research-first change batches

> For a coding agent or engineer. **This is an instruction document for future implementation, not authorization to make the changes now.** Read `AGENTS.md` safety constraints first. BRD and `requirements_traceability.md` determine intended acceptance; research candidates are not approved requirements. Changes must use narrow PRs and retain existing data/operations.

## 1. Non-negotiable invariants

1. Do not bypass robots, redirects, private-host checks, request pacing (>=2s/domain), 403/429 policy or terms of access. The blocklist was removed by user decision on 2026-11-05; reintroduce it only if DPO/VinSOC require FR-04.
2. No login, CAPTCHA bypass, proxy rotation, image/video analysis, unsolicited direct social scraping, or source additions without user/DPO approval.
3. Never fabricate sources, dates, translations, product specs or numerical claims. Every published story has attributable source URLs; missing/contradictory values are flagged.
4. Keep **exactly one of the four BRD primary dimensions** per story. A fixed-topic trend taxonomy is optional and separate from the dimension.
5. Never present folklore/promotion as medical recommendations; flag/penalize ambiguous information, not silently delete it contrary to §3.5.
6. **MVP fixed scope: exactly two domain packs `o_cu` and `cham_soc_sau_sinh`, plus dashboard Streamlit and Excel/email.** Preserve their behavior, ranking weights, output schema and publish gate until specific approvals; do not weaken gate to unblock demo.
7. **Keep both output surfaces required for MVP: dashboard Streamlit and Excel/email**, sharing only published/approved snapshots, with test/demo data separate from real published content.
8. All secrets and recipients are environment variables. External web text is untrusted; LLM gets structured delimiters, strict JSON schema and no tools.
9. No destructive migrations or retention deletes without approval. Test network calls remain mocked.
10. Every change logs experiment ID, requirements, code SHA, dataset version, `as_of_utc`, metrics, cost, assumptions and unresolved approvals.

## 2. Repository work map

| Stage | Existing files to inspect/change **after approval** | Preserve | Research |
|---|---|---|---|
| Source discovery | `config/sources.yaml`, `config/domains/*.yaml`, `connectors/`, `pipeline/collect.py`, `pipeline/topics.py` | DPO source approval; no provider auto-enable; candidate denominator | E1/P01 |
| Extraction | `pipeline/processing.py`, `pipeline/collect.py`, `tests/test_collect.py` | text-only; original link/time/language | E2/P11 |
| Duplicates and story grouping | `pipeline/process.py`, `pipeline/processing.py`, `db/models.py` | preserve all evidence links; correct independent sources | E3/P02/P09 |
| Relevant-news filtering | `pipeline/topics.py`, `pipeline/process.py`, `adapters/` | high recall; explicit negative examples | E4/P01/P05 |
| Summarization/flags | `adapters/openai.py`, `pipeline/process.py`, rubrics | verifiable original claims; missing/conflict flags | E7/E8/P04 |
| Scoring | `pipeline/processing.py`, `config/domains/*.yaml` | D3 decision; existing baseline; source provenance | E5/P06/P07/P08 |
| Optional trends | `pipeline/trends.py`, dashboard | do not relabel low-history time series as reliable trends | E6/P03/P10 |
| Delivery + dashboard | `delivery/excel.py`, `delivery/mail.py`, `pipeline/report.py`, `dashboard/` | both mandatory MVP outputs for both scopes; published snapshots; no unapproved SMTP | FR-07 + MVP decision |
| Policy/security | `policy/gate.py`, `tests/test_policy.py` | fail closed, no bypass | FR-04 |

## 3. Work packages, in dependency order

### WP0 — BRD + evidence baseline (docs-only)

- Treat **two scopes + dashboard as the user-confirmed MVP decision (2026-11-09)**. Resolve remaining D1 collection-stream divergence and pending D2–D6 and any separate formal BO/DPO approvals. Mark missing §7.2 and §11.
- Document which source streams are truly connected vs merely listed.
- Freeze a snapshot of current real-source metadata and offline fixtures, with source approval, before any modeling changes.
- **Done:** `requirements_traceability.md` has evidence/owner for every FR, plus a test plan; no code changed.

### WP1 — Collection coverage and observability (FR-01; E1)

- Build `source_stream` audit, explicitly including all four BRD stream names; disabled/unapproved streams report **not connected**, never zero data from working integration.
- Add source yield diagnostics: discovered/fetched/rejected unique stories and dates, by language/country/stream.
- Baseline keyword discovery against multilingual synonym/expansion candidate retrieval on an approved frozen set.
- Stage Naver/search/social via an adapter interface **only after provider-specific approval**. Avoid direct scraping banned/restricted sites.
- **Tests:** source registry, policy redirects, per-stream denominator and no unexpected network call.
- **Stop:** changing source list, paid provider, or adding social access requires user/BO and DPO decisions.

### WP2 — Extraction/date quality (FR-02; E2)

- Add language-aware metadata extraction with source-level fallback (HTTP, HTML metadata, feed published timestamp). Track confidence/provenance; do not invent dates.
- Compare Trafilatura, Readability, extraction order on labeled multilingual pages.
- Use language-specific minimum-content thresholds **only after measured evidence**.
- **Tests:** malformed HTML; missing date; contradictory dates; CJK short text; correct canonical link.
- **Done:** extraction benchmark, date coverage, error report, no image/video text source.

### WP3 — Story grouping and independent evidence (FR-03/06; E3)

- First identify exact duplicates (URL, content hash), then near-verbatim reposts (character shingles/MinHash), then same-event clusters (BGE-M3 graph candidate).
- Prevent **false merging** via event entity/date/location constraints and human-labeled pairs. Distinct stories about same general postpartum service are not automatically the same event.
- Track separate `repost_of`, `same_event_group`, and `independent_publisher` provenance; do not assume unique hostname = independent original reporting.
- Keep all original URLs in published story. Link count and independent-source count must be distinguishable.
- **Tests:** cross-language same event, cross-language different event, publisher syndication, suspected seeding, multilingual script variants.

### WP4 — Scope relevance and claim verification (FR-03/05; E4/E7/E8)

- Build labeled relevant + difficult negative cases **including prefilter rejects**.
- Compare lexical gate, semantic BGE-M3 recall, SetFit and LLM rubric; select under a fixed candidate budget and measure recall/cost.
- Implement structured evidence offsets/snippets, Vietnamese summaries, strictly single primary dimension, source-checked contradiction handling; treat claims with no support as flagged/held based on approved policy.
- Split promotional/folk-remedy flag from hard garbage/repost rejection.
- **Tests:** prompt-injection HTML, ungrounded numbers, claims absent in source, conflicting published dates, name/term retention and AI language output.
- **Stop:** no autonomous medical, marketing or strategic recommendations.

### WP5 — News ranking (FR-06; E5)

- Implement **comparison routines** for V0 recency, V1 BRD (F+S−P), V2 current weighted relevance, V3 RRF, V4 MMR; these are not all production options.
- Refactor ranking to accept a frozen evaluation `as_of_utc` so reruns are reproducible.
- Keep source independence and suspicious-source penalty auditable per story.
- **Tests:** monotonicity of freshness, link provenance, tie stability, missing date, penalties, zero independence, deterministic replay.
- **Stop:** no alteration of deployed weights/formula without D3.

### WP6 — E2E outputs (FR-07 + confirmed MVP dashboard)

- Validate both Excel sheets with exact agreed columns, coverage and streaming counts. **Validate required Streamlit dashboard for both scopes** (correct per-scope snapshots, sources, filters, publish-gate status, no fixture leakage). Dashboard and Excel/email are **co-required** MVP outputs; neither substitutes for the other.
- Test weekly no-news email, at least one monthly report, top-5 list, count, idempotent once-per-week send, published-only data and publish-gate hold semantics.
- Require D2/D5 plus SMTP sender and recipient approval before first real send.

### WP7 — Optional market signal research (E6, explicitly non-BRD)

- Freeze ≥8 observed comparable weekly periods and source mix, then trial BERTrend/burst vs existing ratio heuristic.
- Report effective coverage, denominator normalization, independent-story counts and human-rated lead time/false alarms.
- **Stop:** never launch speculative trend labels as verified market truth or expand beyond the two confirmed scopes without BO approval.

## 4. Template for a coding-agent task

```text
TASK: [WP and experiment ID]
BRD requirement(s): [FR-xx, exact section]
Allowed files: [...]
Unchanged files/invariants: [...]
Source/Business approvals: [ID, evidence or BLOCKED]
Paper hypothesis: [Pxx and exact claim]
Baseline: [commit/config/data]
Candidate change: [...]
Gold data + holdout: [...]
Metrics + confidence intervals: [...]
Tests to add/run: [...]
Rollback/migration: [...]
Stop conditions: [...]
Deliverables: code + tests + artifacts + doc updates + MDR
```

## 5. Definition of done

- Documentation points to the BRD paragraph, paper evidence and a method decision.
- `make config`, `make lint`, `make test` pass; `make dry-run` passes for pipeline changes.
- Non-regression for policy, provenance, 4 dimensions, flags and report delivery.
- Live provider integrations/cost/latency are **not claimed validated** until an authorized live run proves them.
- Output is reviewed by BO for business behavior and DPO/VinSOC for sources/access/retention where relevant.
