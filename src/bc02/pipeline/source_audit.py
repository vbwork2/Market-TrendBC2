"""Bounded metadata audits of already-enabled RSS sources through the collection policy."""

import json
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx

from bc02.config import Configuration
from bc02.connectors.base import QueryPlan, SourceError
from bc02.connectors.implementations import RssConnector
from bc02.pipeline.eda import DISCLAIMER
from bc02.pipeline.processing import extract, page_metadata
from bc02.policy.gate import PolicyClient, PolicyDenied


def audit_sources(
    config: Configuration,
    client: PolicyClient,
    now: datetime | None = None,
) -> Path:
    now = now or datetime.now(UTC)
    settings = config.pipeline.evaluation
    sources = {source.id: source for source in config.sources.sources}
    reports: list[dict[str, Any]] = []
    for source_id in settings.audit_source_ids:
        source = sources.get(source_id)
        if source is None or not source.enabled or source.connector != "rss" or not source.url:
            raise ValueError("Source audit only accepts existing, enabled RSS sources")
        report: dict[str, Any] = {"source_id": source_id, "url": source.url, "articles": []}
        connector = RssConnector(client)
        try:
            candidates = list(connector.discover(QueryPlan(source_id, source.url)))
        except (PolicyDenied, SourceError, httpx.HTTPError) as exc:
            report.update(state="blocked_or_failed", error_type=type(exc).__name__)
            reports.append(report)
            continue
        cutoff = now - timedelta(days=config.pipeline.prefilter["max_age_days"])
        known = [item.published for item in candidates if item.published is not None]
        report.update(
            state="audited",
            entries=len(candidates),
            missing_date=len(candidates) - len(known),
            date_sources=dict(Counter(item.date_source or "missing" for item in candidates)),
            too_old=sum(date < cutoff for date in known),
            future=sum(date > now for date in known),
            oldest=min(known).isoformat() if known else None,
            newest=max(known).isoformat() if known else None,
        )
        ordered = sorted(
            candidates,
            key=lambda item: item.published or datetime.min.replace(tzinfo=UTC),
            reverse=True,
        )
        for candidate in ordered[: settings.audit_articles_per_source]:
            row: dict[str, Any] = {
                "url": candidate.url,
                "feed_date_source": candidate.date_source,
                "feed_date": candidate.published.isoformat() if candidate.published else None,
            }
            try:
                document = connector.fetch(candidate)
                metadata = page_metadata(document.content)
                text = extract(document.content, document.content_type, source.languages[0], config)
                published = metadata["published"]
                row.update(
                    state="extracted",
                    title_present=bool(candidate.title or metadata["title"]),
                    html_publication=published.isoformat() if published else None,
                    html_modified=metadata["modified"].isoformat()
                    if metadata["modified"]
                    else None,
                    publication_conflict=metadata["publication_conflict"],
                    chars=len(text),
                    too_short=len(text) < config.pipeline.prefilter["min_chars"],
                    feed_html_date_match=(published == candidate.published)
                    if published and candidate.published
                    else None,
                )
            except (PolicyDenied, SourceError, httpx.HTTPError) as exc:
                row.update(state="blocked_or_failed", error_type=type(exc).__name__)
            report["articles"].append(row)
            if source_id in client.stopped_sources:
                break
        reports.append(report)
    directory = settings.output_dir / "source_audits" / now.strftime("%Y%m%dT%H%M%S%fZ")
    directory.mkdir(parents=True, exist_ok=False)
    (directory / "summary.json").write_text(
        json.dumps(
            {
                "generated_at": now.isoformat(),
                "sources": reports,
                "disclaimer": DISCLAIMER,
                "limitations": "Metadata and extraction diagnostics only; "
                "no extractor F1 without reference text.",
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return directory
