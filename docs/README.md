# BC02 documentation map — BRD-first, evidence-driven

> Status: **proposed documentation refactor for review (2026-11-09)**. This document is a navigation and change-control guide, not approval to change production behavior. The BRD remains the business requirement; deviations require a recorded decision.

## Purpose and reading order

BC02 is a **weekly market-intelligence/news-curation system** for the "ở cữ" and postpartum-care market. **Confirmed MVP (2026-11-09): two scopes (ở cữ, chăm sóc sau sinh) and internal Streamlit dashboard in addition to Excel/email.** Its contractual output is a Vietnamese Excel workbook (two sheets) sent by email, or a no-news email where applicable. The core BRD is **AI-RPT-BC02 v1.1, 20/10/2026**, `BRD_BC02_requirements.md` (primary copy since 2026-11-10; `BRD_BC02_requirements.pdf` is kept as the archived original). It has Sections 1–5; referenced Sections 7.2 and 11 are **not provided**. Do not fabricate D4 quality thresholds or D5 scheduling/recipient decisions.

Read in this order, each for a different purpose:

1. `BRD_BC02_requirements.md` — **what the business requested** (primary copy; the PDF is archived). Do not silently revise requirements to match existing code.
2. `requirements_traceability.md` — exact FR-01…FR-07 acceptance criteria, known gaps, and evidence/status.
3. `open_decisions.md` — **recorded deviations and approvals**. Proposed deviations are not automatically approved; distinguish requested versus approved.
4. `research_evidence.md` — evidence, competing methods and their **limits of transfer** to BC02.
5. `evaluation_protocol.md` — frozen data, human labels, metrics and promotion criteria.
6. `implementation_instructions.md` — change batches for engineers/AI coding agents, with code paths/tests/stop conditions.
7. `research_plan.md` — ordered experiments tracking the above.
8. `design.md` — **historical 02–03/11 architecture snapshot**, useful as code-map, not an independently approved specification.

Root `AGENTS.md` remains mandatory for safety, development workflow and repository constraints. When a policy instruction conflicts with a proposed feature, **do not bypass the instruction**: record the conflict and obtain approval. Requirements, implementation choices and research hypotheses must not be conflated.

## Document lifecycle recommendation

| File | Proposed disposition | Why | Next action |
|---|---|---|---|
| `BRD_BC02_requirements.md` (+ archived `.pdf`) | **KEEP — immutable business input; Markdown is primary since 2026-11-10** | Primary request; incomplete appendices | Obtain full signed BRD / decisions D1–D6 when available |
| `open_decisions.md` | **KEEP — decision log** | Contains past user approvals and unresolved exceptions | Add explicit decision IDs, owner, date, evidence and status after review |
| `research_plan.md` | **REWORK** | Previously mixed paper claims, unapproved targets and experiments | Use versioned experiment cards plus evaluation protocol |
| `design.md` | **SUPERSEDE as prospective design; KEEP for history** | 2026-11-02/03 snapshot is not validated research | After approved experiments, replace with a tested `target_design.md` |
| `web_search_proposal.md` | **PROPOSE ARCHIVE** | Dated provider/pricing/options, not a signed vendor selection | Move to `docs/archive/` only after approver confirms |
| `handoff.md` | **PROPOSE ARCHIVE** | Handoff-time operational snapshot, may mislead future agents | Archive after latest runbook and migration are validated |
| `CODEX_START_PROMPT.md` | **PROPOSE RETIRE** | One-shot starting prompt can conflict with current instructions | Replace references with `implementation_instructions.md`, then archive |
| `AGENTS.md` | **KEEP & align references** | Safety and workflow guardrails | Preserve restrictions, point to evidence/traceability |
| `README.md` | **KEEP** | User/run instructions | Update after changes are implemented and tested |
| `docs/README.md`, `requirements_traceability.md`, `research_evidence.md`, `evaluation_protocol.md`, `implementation_instructions.md` | **ADD** | Explicit boundaries between requirements, evidence, evaluation, instructions | Review as one documentation PR |

**This PR does not delete or move any old file.** Archive/removal is a recommendation for a separate reviewed PR, with incoming-link checks.

## Explicit current deviations from BRD

1. BRD §2.3 pilots **ở cữ**. **MVP scope confirmed by project user on 2026-11-09**: two scopes (`o_cu`, `cham_soc_sau_sinh`) are required; this is a documented MVP expansion, not an open implementation question.
2. BRD §3.4 identifies **four source streams**, including social/community. Config on 2026-11-09 enables sources in all four streams, but `social_community` is limited to four public community pages under a user trial approval (06/11, terms pending) and Naver/web search API are disabled. Enabled streams are not proof of coverage: the 09/11 real run had verified stories from only two streams per scope. Since 2026-11-10 the publish gate requires verified stories from **all four** streams per scope.
3. BRD §3.5 bases ranking on `freshness + independent sources - penalty`; code adds relevance as a weighted term. Evaluate both, but **do not change production weights** without D3 approval.
4. BRD §3.2 makes **Excel/email** the deliverable. **MVP confirmed on 2026-11-09** additionally requires the internal **Streamlit dashboard**; both dashboard and Excel/email must work and use the same approved/published data. Dashboard does not replace email.
5. BRD §3.5 and §3.6 say suspicious promotion/folk remedies should be **flagged and penalized, not silently removed**; FR-03 separately says “loại seeding”. Maintain a decision/annotation policy that distinguishes hard-excluded spam and reposts from publishable flagged claims.
6. BRD §2.2 requires 100% source links and publication dates on output; placeholders for unavailable dates are **not the same as known publication dates**. Track actual-date completeness separately.

## Research/change control

Every method change needs a **method decision record** containing: requirement ID, frozen dataset version, paper(s), hypothesis, baseline, metrics, quality slices by source and language, error analysis, resource/cost measurement, outcome (adopt/reject/undecided), approver and timestamp. A paper's reported scores are **not** BC02 acceptance criteria.

Do not add a **third scope**, sources, social scraping, new paid API, ranking formula, publish-gate relaxation, retention policy or SMTP recipients merely because a research document recommends it. No production implementation changes are included in this docs-only PR.
