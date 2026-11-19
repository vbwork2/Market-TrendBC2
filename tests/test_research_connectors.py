from datetime import UTC, datetime

import httpx
import pytest

from bc02.config import load_config
from bc02.connectors.base import QueryPlan
from bc02.connectors.research import RESEARCH_ENDPOINTS, ClinicalTrialsConnector, PubMedConnector
from bc02.policy.gate import PolicyClient, PolicyDenied


def test_pubmed_reads_only_abstract_and_record_metadata():
    def respond(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if request.url.path.endswith("/esearch.fcgi"):
            assert request.url.params["term"] == "postpartum care"
            return httpx.Response(200, json={"esearchresult": {"idlist": ["123456", "../"]}})
        assert request.url.params["id"] == "123456"
        return httpx.Response(
            200,
            headers={"content-type": "text/xml"},
            text="""
          <PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>123456</PMID>
            <Article><ArticleTitle>Postpartum care study</ArticleTitle>
            <ArticleDate><Year>2026</Year><Month>11</Month><Day>18</Day></ArticleDate>
            <Abstract><AbstractText>Public <i>abstract</i>.</AbstractText></Abstract>
            <AuthorList><Author><LastName>Do not collect</LastName></Author></AuthorList>
            </Article>
          </MedlineCitation></PubmedArticle></PubmedArticleSet>
        """,
        )

    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        client = PolicyClient(http, load_config().pipeline.crawler, sleep=lambda _: None)
        connector = PubMedConnector(client)
        plan = QueryPlan("pubmed", RESEARCH_ENDPOINTS["pubmed"], term="postpartum care")
        (candidate,) = connector.discover(plan)
        document = connector.fetch(candidate)
    assert document.url == "https://pubmed.ncbi.nlm.nih.gov/123456/"
    assert document.content == "Public abstract."
    assert document.candidate.published == datetime(2026, 11, 18, tzinfo=UTC)


@pytest.mark.parametrize("allowed", [True, False])
def test_clinicaltrials_uses_policy_before_reading_registry(allowed):
    requests = []
    study = {
        "protocolSection": {
            "identificationModule": {"nctId": "NCT12345678", "briefTitle": "Postpartum care"},
            "descriptionModule": {"briefSummary": "Registry summary.", "detailedDescription": "No"},
            "statusModule": {"studyFirstPostDateStruct": {"date": "2026-11-18"}},
            "contactsLocationsModule": {"centralContacts": [{"email": "ignore@example.org"}]},
        }
    }

    def respond(request):
        requests.append(request.url.path)
        if request.url.path == "/robots.txt":
            rule = "Allow: /" if allowed else "Disallow: /api/"
            return httpx.Response(200, text="User-agent: *\n" + rule)
        if request.url.path.endswith("/studies"):
            return httpx.Response(200, json={"studies": [study]})
        assert request.url.params["fields"] == "NCTId,BriefTitle,StudyFirstPostDate,BriefSummary"
        return httpx.Response(200, json=study)

    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        client = PolicyClient(http, load_config().pipeline.crawler, sleep=lambda _: None)
        connector = ClinicalTrialsConnector(client)
        plan = QueryPlan("trials", RESEARCH_ENDPOINTS["clinicaltrials"], term="postpartum")
        if not allowed:
            with pytest.raises(PolicyDenied, match="Robots disallows"):
                list(connector.discover(plan))
            assert requests == ["/robots.txt"]
            return
        (candidate,) = connector.discover(plan)
        document = connector.fetch(candidate)
    assert document.url == "https://clinicaltrials.gov/study/NCT12345678"
    assert document.content == "Registry summary."
    assert document.candidate.date_source == "api_registered"
