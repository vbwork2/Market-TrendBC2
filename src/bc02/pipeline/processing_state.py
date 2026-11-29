"""Content-addressed enrichment reuse, without treating held or failed stories as finished."""

import hashlib
import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from bc02.adapters.clients import Enrichment
from bc02.config import Configuration, DomainPack
from bc02.db.models import EnrichmentRun, RawDocument


def input_signature(
    documents: list[RawDocument],
    pack: DomainPack,
    config: Configuration,
    llm: Any,
) -> str:
    value = {
        "documents": sorted((doc.id, doc.content_hash, doc.canonical_url) for doc in documents),
        "scope": pack.model_dump(mode="json", exclude={"topic_aliases", "topic_descriptions"}),
        "rubric": config.rubrics[pack.domain_id].text,
        # Scheduling and remaining budgets do not change an already verified output.
        "llm_settings": config.pipeline.llm.model_dump(
            mode="json",
            exclude={
                "lock_ttl_minutes",
                "max_calls_per_run",
                "max_cost_usd_per_run",
                "max_stories_per_scope",
                "max_repair_attempts",
                "triage_input_chars",
                "triage_max_output_tokens",
                "timeout_seconds",
                "check_max_output_tokens",
                "check_prompt",
                "check_prompt_version",
                "check_output_dir",
            },
        ),
        "model": getattr(llm, "model", type(llm).__name__),
        "verifier_model": getattr(llm, "verifier_model", None),
    }
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def cached_enrichment(
    session: Session,
    story_id: str,
    scope: str,
    signature: str,
) -> EnrichmentRun | None:
    rows = session.scalars(
        select(EnrichmentRun)
        .where(
            EnrichmentRun.story_id == story_id,
            EnrichmentRun.domain_id == scope,
            EnrichmentRun.valid.is_(True),
        )
        .order_by(EnrichmentRun.id)
    )
    for row in rows:
        if row.result.get("input_signature") != signature:
            continue
        try:
            cached_output(row)
        except (KeyError, ValueError):
            # Imported publication evidence can lack the full payload required for reuse.
            continue
        return row
    return None


def triaged_out(session: Session, story_id: str, scope: str, signature: str) -> bool:
    """A story whose same input the short triage call already graded as unrelated."""
    rows = session.scalars(
        select(EnrichmentRun).where(
            EnrichmentRun.story_id == story_id,
            EnrichmentRun.domain_id == scope,
            EnrichmentRun.valid.is_(False),
        )
    )
    return any(
        row.result.get("stage") == "triage"
        and row.result.get("input_signature") == signature
        and row.result.get("triage", {}).get("relevance") == 0
        for row in rows
    )


def cached_output(row: EnrichmentRun) -> Enrichment:
    result = Enrichment.model_validate(row.result["output"])
    if not result.verified:
        raise ValueError("Unverified enrichment cannot be reused")
    # The original attempt retains its cost; reuse does not bill it a second time.
    return result.model_copy(update={"cost": 0.0})


def finished_input(
    session: Session, row: EnrichmentRun | None, published_run: str | None, signature: str
) -> bool:
    if row is None:
        return False
    if cached_output(row).relevance == 0:
        return True
    if published_run is None:
        return False
    return any(
        item.result.get("input_signature") == signature
        for item in session.scalars(
            select(EnrichmentRun).where(
                EnrichmentRun.story_id == row.story_id,
                EnrichmentRun.domain_id == row.domain_id,
                EnrichmentRun.run_id == published_run,
                EnrichmentRun.valid.is_(True),
            )
        )
    )
