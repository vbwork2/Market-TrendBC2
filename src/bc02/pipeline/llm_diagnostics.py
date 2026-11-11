"""Read-only breakdown of held LLM enrichments, to tell real hallucinations from false rejects."""

import json
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, select, text
from sqlalchemy.orm import Session

from bc02.config import Configuration
from bc02.db.models import Article, CrawlRun, EnrichmentRun

# Verifier reasons are model text about a source; keep a few per scope for human review.
REASON_EXAMPLES = 20


def failure_code(row: EnrichmentRun) -> str:
    """Stored code, or the last provider code in the audit for rows written before it existed."""
    if row.result.get("failure_code"):
        return str(row.result["failure_code"])
    codes = [
        item["failure_code"]
        for item in row.result.get("audit", [])
        if item.get("failure_code") and item.get("stage") != "triage"
    ]
    return str(codes[-1]) if codes else str(row.result.get("error_type", "unknown"))


def diagnose(engine: Engine, config: Configuration, run_id: str | None = None) -> dict[str, Any]:
    """Count enrichment outcomes of one real processing run (latest by default) per scope."""
    with Session(engine) as session:
        if engine.dialect.name == "postgresql":
            session.execute(text("SET TRANSACTION READ ONLY"))
        runs = select(CrawlRun).where(
            CrawlRun.fixture.is_(False), CrawlRun.id.in_(select(EnrichmentRun.run_id))
        )
        run = (
            session.get(CrawlRun, run_id)
            if run_id
            else session.scalars(runs.order_by(CrawlRun.started_at.desc())).first()
        )
        if run is None or run.fixture:
            raise ValueError("No real processing run with enrichment records")
        rows = list(session.scalars(select(EnrichmentRun).where(EnrichmentRun.run_id == run.id)))
        languages = {
            story: language
            for story, language in session.execute(
                select(Article.story_id, Article.language).where(
                    Article.story_id.in_({row.story_id for row in rows})
                )
            )
        }
    scopes: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "enrichments": 0,
            "valid": 0,
            "repaired": 0,
            "triage_rejected": 0,
            "held": 0,
            "held_by_reason": Counter(),
            "held_by_language": Counter(),
            "rejected_claims_by_error_kind": Counter(),
            "verifier_reasons": [],
            "problem_examples": [],
        }
    )
    for row in rows:
        scope = scopes[row.domain_id]
        if row.result.get("stage") == "triage":
            scope["triage_rejected"] += 1
            continue
        scope["enrichments"] += 1
        if row.valid:
            scope["valid"] += 1
            scope["repaired"] += int(bool(row.result.get("output", {}).get("repaired")))
            continue
        scope["held"] += 1
        code = failure_code(row)
        scope["held_by_reason"][code] += 1
        scope["held_by_language"][languages.get(row.story_id, "unknown")] += 1
        for item in row.result.get("audit", []):
            for check in item.get("claim_checks", []):
                if not check.get("supported") or check.get("error_kind") != "none":
                    scope["rejected_claims_by_error_kind"][check.get("error_kind", "unknown")] += 1
            reason = item.get("verification_reason")
            if reason and len(scope["verifier_reasons"]) < REASON_EXAMPLES:
                scope["verifier_reasons"].append(
                    {"story_id": row.story_id, "failure_code": code, "reason": reason}
                )
            # Local check findings that were sent back to the model for its one repair.
            if item.get("problems") and len(scope["problem_examples"]) < REASON_EXAMPLES:
                scope["problem_examples"].append(
                    {
                        "story_id": row.story_id,
                        "failure_code": item.get("failure_code"),
                        "attempt": item.get("attempt"),
                        "problems": item["problems"][:3],
                    }
                )
    for scope in scopes.values():
        scope["held_rate"] = (
            round(scope["held"] / scope["enrichments"], 3) if scope["enrichments"] else None
        )
        for key in ("held_by_reason", "held_by_language", "rejected_claims_by_error_kind"):
            scope[key] = dict(scope[key].most_common())
    return {
        "run_id": run.id,
        "started_at": run.started_at.isoformat(),
        "prompt_versions": sorted({row.prompt_version for row in rows}),
        "max_llm_error_rate": config.pipeline.publish_gate.max_llm_error_rate,
        "scopes": dict(scopes),
        "note": (
            "Counts describe why stories were held, not whether the verifier was right. "
            "Review a sample of held stories against their sources before changing prompts."
        ),
    }


def write_report(report: dict[str, Any], directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    path = directory / f"llm_diagnostics_{stamp}.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return path
