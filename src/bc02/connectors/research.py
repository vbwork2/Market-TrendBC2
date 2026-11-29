"""Read public PubMed and ClinicalTrials.gov records through the crawl policy."""

import json
import re
from collections.abc import Iterable
from dataclasses import replace
from datetime import datetime
from typing import Any
from urllib.parse import urlencode, urlsplit

from lxml import etree

from bc02.connectors.base import (
    Candidate,
    FetchedDocument,
    FixtureConnector,
    QueryPlan,
    SourceError,
)
from bc02.connectors.implementations import XML_PARSER, iso_date

PUBMED_API = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
TRIALS_API = "https://clinicaltrials.gov/api/v2/studies"
RESEARCH_ENDPOINTS = {"pubmed": PUBMED_API + "esearch.fcgi", "clinicaltrials": TRIALS_API}
PUBMED_RECORD = "https://pubmed.ncbi.nlm.nih.gov/"
TRIAL_RECORD = "https://clinicaltrials.gov/study/"


def object_response(content: str) -> dict[str, Any]:
    try:
        value = json.loads(content)
    except ValueError as exc:
        raise SourceError("Invalid research API response") from exc
    if not isinstance(value, dict) or "error" in value:
        raise SourceError("Invalid research API response")
    return value


def node_text(node: Any) -> str:
    return "".join(node.itertext()).strip()


class PubMedConnector(FixtureConnector):
    def discover(self, plan: QueryPlan) -> Iterable[Candidate]:
        query: dict[str, str | int] = {
            "db": "pubmed",
            "term": plan.term,
            "retmode": "json",
            "sort": "date",
            "retmax": self.client.settings.max_items_per_source,
            "tool": "BC02",
        }
        if plan.since is not None:
            query.update(datetype="pdat", mindate=plan.since.date().isoformat(), maxdate="3000")
        response = self.client.get(
            f"{RESEARCH_ENDPOINTS['pubmed']}?{urlencode(query)}",
            plan.source_id,
            ("application/json",),
        )
        result = object_response(response.text).get("esearchresult")
        ids = result.get("idlist") if isinstance(result, dict) else None
        if not isinstance(ids, list):
            raise SourceError("Missing PubMed result IDs")
        for pmid in ids:
            if isinstance(pmid, str) and re.fullmatch(r"[0-9]+", pmid):
                yield Candidate(plan.source_id, f"{PUBMED_RECORD}{pmid}/", "")

    def fetch(self, candidate: Candidate) -> FetchedDocument:
        pmid = urlsplit(candidate.url).path.strip("/")
        if candidate.url != f"{PUBMED_RECORD}{pmid}/" or not re.fullmatch(r"[0-9]+", pmid):
            raise SourceError("Invalid PubMed record URL")
        query = urlencode({"db": "pubmed", "id": pmid, "retmode": "xml", "tool": "BC02"})
        response = self.client.get(
            f"{PUBMED_API}efetch.fcgi?{query}", candidate.source_id, ("application/xml", "text/xml")
        )
        try:
            root = etree.fromstring(response.content, XML_PARSER)
        except etree.XMLSyntaxError as exc:
            raise SourceError("Invalid PubMed XML") from exc
        citation = root.find("./PubmedArticle/MedlineCitation")
        if citation is None or citation.findtext("PMID") != pmid:
            raise SourceError("PubMed record ID does not match")
        article = citation.find("Article")
        if article is None:
            raise SourceError("Missing PubMed article metadata")
        title = article.find("ArticleTitle")
        published = article.find("ArticleDate")
        date_source = "api_published"
        if published is None:
            published = article.find("./Journal/JournalIssue/PubDate")
        when = None
        if published is not None:
            year, month, day = (published.findtext(part, "") for part in ("Year", "Month", "Day"))
            month = MONTHS.get(month.lower()[:3], month)
            when = iso_date(f"{year}-{month.zfill(2)}-{day.zfill(2)}")
        abstract = "\n".join(node_text(part) for part in article.findall("./Abstract/AbstractText"))
        return FetchedDocument(
            replace(
                candidate,
                title=node_text(title) if title is not None else "",
                published=when,
                date_source=date_source if when else "",
            ),
            candidate.url,
            abstract,
            "text/plain",
        )


MONTHS = dict(
    zip(
        "jan feb mar apr may jun jul aug sep oct nov dec".split(),
        (f"{month:02d}" for month in range(1, 13)),
        strict=True,
    )
)


class ClinicalTrialsConnector(FixtureConnector):
    def discover(self, plan: QueryPlan) -> Iterable[Candidate]:
        query: dict[str, str | int] = {
            "query.term": plan.term,
            "fields": "NCTId,BriefTitle,StudyFirstPostDate",
            "sort": "StudyFirstPostDate:desc",
            "pageSize": min(self.client.settings.max_items_per_source, 1000),
        }
        if plan.since is not None:
            query["filter.advanced"] = f"AREA[StudyFirstPostDate]RANGE[{plan.since.date()},MAX]"
        response = self.client.get(
            f"{TRIALS_API}?{urlencode(query)}", plan.source_id, ("application/json",)
        )
        studies = object_response(response.text).get("studies")
        if not isinstance(studies, list):
            raise SourceError("Missing clinical trial results")
        for study in studies:
            metadata = study_metadata(study)
            if metadata is not None:
                nct_id, title, date = metadata
                yield Candidate(
                    plan.source_id,
                    TRIAL_RECORD + nct_id,
                    title,
                    date,
                    date_source="api_registered" if date else "",
                )

    def fetch(self, candidate: Candidate) -> FetchedDocument:
        nct_id = urlsplit(candidate.url).path.rsplit("/", 1)[-1]
        if candidate.url != TRIAL_RECORD + nct_id or not re.fullmatch(r"NCT[0-9]{8}", nct_id):
            raise SourceError("Invalid clinical trial URL")
        fields = "NCTId,BriefTitle,StudyFirstPostDate,BriefSummary"
        response = self.client.get(
            f"{TRIALS_API}/{nct_id}?fields={fields}", candidate.source_id, ("application/json",)
        )
        study = object_response(response.text)
        metadata = study_metadata(study)
        if metadata is None or metadata[0] != nct_id:
            raise SourceError("Clinical trial record ID does not match")
        _, title, when = metadata
        description = study["protocolSection"].get("descriptionModule", {})
        summary = description.get("briefSummary", "") if isinstance(description, dict) else None
        if not isinstance(summary, str):
            raise SourceError("Invalid clinical trial summary")
        return FetchedDocument(
            replace(
                candidate, title=title, published=when, date_source="api_registered" if when else ""
            ),
            candidate.url,
            summary,
            "text/plain",
        )


def study_metadata(study: Any) -> tuple[str, str, datetime | None] | None:
    try:
        protocol = study["protocolSection"]
        identification = protocol["identificationModule"]
        nct_id = identification["nctId"]
        title = identification.get("briefTitle", "")
        date = protocol.get("statusModule", {}).get("studyFirstPostDateStruct", {}).get("date")
        if not re.fullmatch(r"NCT[0-9]{8}", nct_id) or not isinstance(title, str):
            return None
        return nct_id, title, iso_date(date) if isinstance(date, str) else None
    except (AttributeError, KeyError, TypeError):
        return None
