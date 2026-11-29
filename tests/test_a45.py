"""Source-bound claims, safe retry after holds, and durable weekly delivery reservations."""

import hashlib
import json
from datetime import date, timedelta

import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from test_openai import EVIDENCE, URL, draft, responses, run
from test_openai import openai_env as openai_env
from test_process import SCOPES, VerifiedLLM, process, seed

from bc02.adapters.clients import FakeLLMClient, enrich
from bc02.adapters.openai import OpenAIClient
from bc02.config import load_config
from bc02.dashboard.data import DatabaseFlowData
from bc02.dashboard.flow import MISSING, stage_states
from bc02.db.locks import LockBusy, ensure_lock, job_lock
from bc02.db.models import Article, CrawlRun, Domain, EnrichmentRun, ReportDelivery
from bc02.delivery.job import deliver_week
from bc02.delivery.mail import OutboxTransport
from bc02.fixtures import TEXT
from bc02.pipeline.runner import run_fixture


def test_crashed_run_keeps_articles_recoverable_and_records_failure(engine):
    seed(engine)

    class CrashThenRecover(VerifiedLLM):
        crash = True

        def complete(self, *args):
            if self.crash:
                raise RuntimeError("Fixture process interrupted")
            return super().complete(*args)

    client = CrashThenRecover()
    with pytest.raises(RuntimeError):
        process(engine, client)
    with Session(engine) as session:
        failed = session.scalar(select(CrawlRun).where(CrawlRun.status == "processing_failed"))
        assert failed is not None
        assert session.scalar(select(func.count()).select_from(Article)) == 4
    data = DatabaseFlowData(engine, load_config())
    states = stage_states(1, None, data.raw_inventory(), data.latest_processing(), 0, 2)
    assert next(state for title, state, _ in states if title == "Xử lý AI") == MISSING
    client.crash = False
    recovered = process(engine, client)
    with Session(engine) as session:
        assert session.get(CrawlRun, recovered).status == "published"


def claim_client(claims, evidence=None):
    class Client(FakeLLMClient):
        def complete(self, prompt, domain, source_url):
            result = json.loads(super().complete(prompt, domain, source_url))
            result["summary"] = "Một nhận định."
            result["claims"] = claims
            if evidence is not None:
                result["evidence"] = evidence
            return json.dumps(result)

    return Client()


def test_claims_bind_exact_url_offsets_and_hash():
    config = load_config()
    pack = config.domains[0]
    body, quote = "Bản tin gốc. Một bằng chứng cụ thể.", "Một bằng chứng cụ thể."
    result = enrich(
        claim_client(
            [{"field": "summary", "text": "Một nhận định.", "source_url": URL, "evidence": quote}]
        ),
        body,
        pack,
        URL,
        "Rubric",
    )
    span = result.evidence_map[0]
    assert span.source_url == URL and body[span.start : span.end] == quote
    assert span.quote_hash == hashlib.sha256(quote.encode()).hexdigest()


@pytest.mark.parametrize(
    "problem", ["wrong_url", "unknown_url", "uncovered_summary", "wrong_field"]
)
def test_claims_cannot_borrow_evidence_from_another_source(problem):
    config = load_config()
    claim = {
        "field": "summary",
        "text": "Một nhận định.",
        "source_url": URL,
        "evidence": "Bằng chứng khác.",
    }
    related = [("https://other.invalid/b", "Bằng chứng khác.")]
    if problem == "unknown_url":
        claim["source_url"] = "https://invented.invalid/a"
    if problem in {"uncovered_summary", "wrong_field"}:
        claim["evidence"] = "Bản tin gốc."
        claim["text"] = "Một" if problem == "uncovered_summary" else "Không tồn tại"
    with pytest.raises(ValueError):
        enrich(claim_client([claim]), "Bản tin gốc.", config.domains[0], URL, "Rubric", related)


def test_lead_evidence_cannot_be_a_quote_from_related_document():
    config = load_config()
    with pytest.raises(ValueError, match="Evidence"):
        enrich(
            claim_client([], evidence="Bài khác."),
            "Bản tin gốc.",
            config.domains[0],
            URL,
            "Rubric",
            [("https://other.invalid/b", "Bài khác.")],
        )


@pytest.mark.parametrize(
    "checks",
    [
        [],
        [{"claim_index": 0, "supported": False, "error_kind": "number"}],
        [{"claim_index": 1, "supported": True, "error_kind": "none"}],
    ],
)
def test_verifier_must_check_every_claim_and_reject_number_errors(openai_env, checks):
    config = load_config()
    candidate = draft(list(config.domains[0].topics)[:1])
    handler, calls = responses(
        candidate, {"supported": True, "reason": "ok", "evidence": [EVIDENCE], "checks": checks}
    )
    with pytest.raises(ValueError, match="claim verification"):
        run(handler)
    # A rejected claim earns one repair attempt; malformed verifier output does not.
    repairable = any(not check["supported"] for check in checks)
    assert len(calls) == (4 if repairable else 2)


def test_global_verifier_rejection_still_records_error_categories(openai_env):
    config = load_config()
    handler, _ = responses(
        draft(list(config.domains[0].topics)[:1]),
        {
            "supported": False,
            "reason": "wrong date",
            "evidence": [EVIDENCE],
            "checks": [{"claim_index": 0, "supported": False, "error_kind": "date"}],
        },
    )
    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = OpenAIClient(config.pipeline.llm, http)
        with pytest.raises(ValueError, match="verification"):
            enrich(client, TEXT, config.domains[0], URL, "Rubric")
    assert client.audit[-1]["claim_checks"][0]["error_kind"] == "date"
    assert client.audit[-1]["verification_reason"] == "wrong date"


def test_prompts_allow_vietnamese_paraphrase_but_keep_review_concerns_out_of_rejection(
    openai_env,
):
    config = load_config()
    verdict = {"supported": True, "reason": "ok", "evidence": [EVIDENCE]}
    handler, calls = responses(draft(list(config.domains[0].topics)[:1]), verdict)
    assert run(handler).verified
    extraction, verification = calls[0]["input"], calls[1]["input"]
    assert "in Vietnamese even when the source uses another language" in extraction
    assert "never require them to match the source word for word" in verification
    assert "Advertising, personal questions" in verification
    # Rejections for invented values and advice remain part of the contract.
    assert "invented or changed numbers" in verification
    assert "medical/strategic advice" in verification
    assert "facts the source only asks about" in verification
    assert "return exactly one check for each claim_index from 0 to 0" in verification


@pytest.mark.parametrize("wrapped", [f"“{EVIDENCE}”", f'"{EVIDENCE}"', f"「{EVIDENCE}」"])
def test_verifier_quotes_wrapped_in_quotation_marks_still_match_exactly(openai_env, wrapped):
    config = load_config()
    verdict = {"supported": True, "reason": "ok", "evidence": [wrapped]}
    handler, _ = responses(draft(list(config.domains[0].topics)[:1]), verdict)
    assert run(handler).verified


@pytest.mark.parametrize("evidence", ["“”", f"“{EVIDENCE} thêm chữ”"])
def test_verifier_quote_marks_do_not_excuse_empty_or_altered_quotes(openai_env, evidence):
    config = load_config()
    verdict = {"supported": True, "reason": "ok", "evidence": [evidence]}
    handler, _ = responses(draft(list(config.domains[0].topics)[:1]), verdict)
    with pytest.raises(ValueError, match="verification"):
        run(handler)


def test_summary_without_claims_is_rejected_before_spending_verifier_call(openai_env):
    config = load_config()
    candidate = draft(list(config.domains[0].topics)[:1])
    candidate["claims"] = []
    handler, calls = responses(candidate)
    with pytest.raises(ValueError, match="claim-level"):
        run(handler)
    # The repair is another extraction; neither attempt reaches the verifier.
    assert [call["text"]["format"]["name"] for call in calls] == ["SegmentContent"] * 2


def test_segment_ids_cannot_attribute_a_related_quote_to_the_lead(openai_env):
    config = load_config()
    candidate = draft(list(config.domains[0].topics)[:1])
    candidate["evidence"] = "s1.p0"
    handler, calls = responses(candidate)
    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = OpenAIClient(config.pipeline.llm, http)
        with pytest.raises(ValueError, match="cited source"):
            enrich(
                client,
                TEXT,
                config.domains[0],
                URL,
                "Rubric",
                [("https://other.invalid/b", "Another source.")],
            )
    assert [call["text"]["format"]["name"] for call in calls] == ["SegmentContent"] * 2


def test_multi_source_claims_resolve_exact_original_segments(openai_env):
    config = load_config()
    candidate = draft(list(config.domains[0].topics)[:1])
    other = "https://other.invalid/b"
    candidate["summary"] = "Tóm tắt. Một nhận định khác."
    candidate["claims"][0]["text"] = "Tóm tắt."
    candidate["claims"].append(
        {
            "field": "summary",
            "text": "Một nhận định khác.",
            "source_url": other,
            "evidence": "Another source.",
        }
    )
    handler, _ = responses(
        candidate,
        {
            "supported": True,
            "reason": "ok",
            "evidence": [EVIDENCE, "Another source."],
            "checks": [
                {"claim_index": 0, "supported": True, "error_kind": "none"},
                {"claim_index": 1, "supported": True, "error_kind": "none"},
            ],
        },
    )
    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = OpenAIClient(config.pipeline.llm, http)
        result = enrich(
            client, TEXT, config.domains[0], URL, "Rubric", [(other, "Another source.")]
        )
    assert result.verified and len(result.claims) == 2
    assert {span.source_url for span in result.evidence_map} == {URL, other}


def test_failed_articles_are_retried_and_held_successes_reuse_cache(engine):
    seed(engine)

    class Flaky(VerifiedLLM):
        def __init__(self, fail):
            self.calls, self.fail = 0, fail

        def complete(self, *args):
            self.calls += 1
            # Four calls per scope: fail the first call of every scope.
            if self.fail and self.calls % 4 == 1:
                raise ValueError("Fixture provider failure")
            return super().complete(*args)

    first = process(engine, Flaky(True))
    retry = Flaky(False)
    second = process(engine, retry)
    with Session(engine) as session:
        assert session.get(CrawlRun, first).status == "held"
        run_row = session.get(CrawlRun, second)
        assert run_row.status == "published"
        assert run_row.metrics["cached_enrichments"] == 3 * SCOPES
        assert retry.calls == SCOPES and run_row.metrics["reused_articles"] == 4
        assert session.scalar(select(func.count()).select_from(Article)) == 4
    no_repeat = Flaky(False)
    process(engine, no_repeat)
    assert no_repeat.calls == 0


def test_cached_held_stories_do_not_starve_budget_deferred_stories(engine):
    seed(engine)
    config = load_config()
    config.pipeline.llm.max_stories_per_scope = 1
    runs = [process(engine, config=config) for _ in range(4)]
    with Session(engine) as session:
        assert [session.get(CrawlRun, run).metrics["deferred"] for run in runs] == [
            3 * SCOPES,
            2 * SCOPES,
            SCOPES,
            0,
        ]
        assert session.get(CrawlRun, runs[-1]).status == "published"
        assert all(row.published_run_id == runs[-1] for row in session.scalars(select(Domain)))


def test_increasing_batch_budget_preserves_verified_cache(engine):
    seed(engine)
    config = load_config()
    config.pipeline.llm.max_stories_per_scope = 1
    process(engine, config=config)
    config.pipeline.llm.max_stories_per_scope = 3
    run_id = process(engine, config=config)
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run.status == "published" and run.metrics["cached_enrichments"] == SCOPES
        assert run.metrics["llm_attempts"] == 3 * SCOPES


def test_processing_retries_imported_publication_evidence_without_reembedding(engine):
    seed(engine)
    original_run = process(engine)
    published_evidence = {"verified": True, "claims": [], "facts": []}
    with Session(engine) as session:
        scope = session.scalars(select(Domain.id).order_by(Domain.id)).first()
        imported = list(
            session.scalars(
                select(EnrichmentRun).where(
                    EnrichmentRun.run_id == original_run,
                    EnrichmentRun.domain_id == scope,
                    EnrichmentRun.valid.is_(True),
                )
            )
        )
        assert len(imported) == 4
        for row in imported:
            row.result = {
                "input_signature": row.result["input_signature"],
                "output": published_evidence,
            }
        ids = [row.id for row in imported]
        session.commit()

    retry = process(engine)
    with Session(engine) as session:
        result = session.get(CrawlRun, retry)
        assert result.metrics["publication"][scope] is True
        assert result.metrics["llm_attempts"] == 4
        assert result.metrics["reused_articles"] == 4
        assert result.metrics["articles"] == 0
        assert all(
            session.get(EnrichmentRun, row_id).result["output"] == published_evidence
            for row_id in ids
        )


def test_processing_lock_and_expired_lease_block_work(engine):
    seed(engine)
    with job_lock(engine, "processing", timedelta(minutes=10)):
        with pytest.raises(LockBusy):
            process(engine)
    with job_lock(engine, "processing", timedelta(seconds=-1)) as holder:
        with Session(engine) as session, pytest.raises(LockBusy, match="expired"):
            ensure_lock(session, "processing", holder)


def test_failed_enrichment_cost_is_preserved(engine):
    seed(engine)

    class CostFailure:
        model = "fixture-failing"
        cost = 0.0
        audit = []

        def complete(self, *args):
            self.cost += 0.02
            self.audit.append({"cost": 0.02, "valid": False, "model": self.model})
            raise ValueError("Fixture failure")

    run_id = process(engine, CostFailure())
    with Session(engine) as session:
        assert session.get(CrawlRun, run_id).metrics["llm_cost"] == pytest.approx(0.02 * 4 * SCOPES)
        assert all(
            row.cost == pytest.approx(0.02) for row in session.scalars(select(EnrichmentRun))
        )


def test_uncertain_delivery_is_durable_and_never_sent_again(engine, tmp_path):
    config = load_config()
    config.pipeline.delivery.output_dir = tmp_path / "reports"
    run_fixture(engine, config)

    class Disconnecting:
        name = "fixture-disconnect"
        calls = 0

        def send(self, message, key):
            self.calls += 1
            with Session(engine) as session:
                assert session.get(ReportDelivery, key).status == "pending"
            raise ConnectionError("Transport disconnected after possible acceptance")

    transport = Disconnecting()
    with pytest.raises(ConnectionError):
        deliver_week(
            engine, config, True, transport, ["fixture@example.invalid"], date(2026, 11, 2)
        )
    result = deliver_week(
        engine, config, True, transport, ["fixture@example.invalid"], date(2026, 11, 2)
    )
    assert result["status"] == "uncertain" and not result["sent"] and transport.calls == 1


def test_weekly_delivery_lock_prevents_overlapping_transport(engine, tmp_path):
    config = load_config()
    run_fixture(engine, config)
    with job_lock(engine, "delivery", timedelta(minutes=10)):
        with pytest.raises(LockBusy):
            deliver_week(engine, config, True, OutboxTransport(tmp_path), [], date(2026, 11, 2))
    assert not list(tmp_path.glob("*.eml"))


def test_two_fixture_weeks_are_idempotent_and_do_not_claim_live_acceptance(engine, tmp_path):
    config = load_config()
    config.pipeline.delivery.output_dir = tmp_path / "reports"
    transport = OutboxTransport(tmp_path / "outbox")
    run_fixture(engine, config)
    first = deliver_week(engine, config, True, transport, [], date(2026, 11, 2))
    second = deliver_week(engine, config, True, transport, [], date(2026, 11, 9))
    duplicate = deliver_week(engine, config, True, transport, [], date(2026, 11, 9))
    assert first["sent"] and second["sent"] and not duplicate["sent"]
    assert len(list((tmp_path / "outbox").glob("*.eml"))) == 2
