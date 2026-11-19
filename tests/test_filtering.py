"""Regression cases for scope ambiguity, market screening and archived live data."""

import json
import re
import sys
from datetime import timedelta
from pathlib import Path

import pytest
from dashboard_helpers import choose_page
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from streamlit.testing.v1 import AppTest
from test_process import VerifiedLLM, seed

from bc02.config import load_config
from bc02.dashboard.data import DatabaseFlowData
from bc02.db.models import Article, CrawlRun, RawDocument, utcnow
from bc02.pipeline.filtering import run_filtering, screen_document
from bc02.pipeline.runner import run_fixture
from bc02.pipeline.topics import contains_normalized_term, contains_term, normalize, scope_hints

PADDING = "\nThông tin bổ sung từ nội dung bài viết để đối chiếu nguồn gốc. " * 5


@pytest.mark.parametrize(
    "text,term",
    [
        ("New POSTPARTUM\tcare service", "postpartum care"),
        ("postpartumcare", "postpartum"),
        ("ＬＡＵＮＣＨＥＳ postpartum care", "launches"),
        ("Ra mắt gói ở cữ mới", "ở cữ"),
        ("sau sinh nhật", "sau sinh"),
        ("月子中心推出新服务", "月子"),
        ("공공산후조리원 개원", "산후조리"),
        ("産後ケア施設", "産後ケア"),
        ("Straße", "STRASSE"),
        ("a+b", "a+b"),
        ("some text", "   "),
    ],
)
def test_normalized_matching_preserves_existing_multilingual_rules(text, term):
    value, query = normalize(text), normalize(term)
    expected = bool(query) and (
        re.search(r"(?<!\w)" + re.escape(query) + r"(?!\w)", value) is not None
        if re.search(r"[a-z]", query)
        else query in value
    )
    assert contains_normalized_term(value, term) == contains_term(text, term) == expected


@pytest.mark.parametrize(
    ("body", "status", "scopes"),
    [
        ("NASA công bố kết quả đo bức xạ quanh Mặt Trăng.", "excluded", set()),
        ("Gia đình chuyển nhà sau sinh nhật, công ty mở rộng kinh doanh.", "excluded", set()),
        ("Maternal health startup raises funding for pregnancy screening.", "excluded", set()),
        ("Bổ sung canxi đáp ứng nhu cầu của người mẹ cho con bú.", "review", set()),
        ("Hướng dẫn nghỉ ngơi và vệ sinh sau sinh.", "review", set()),
        ("Startup launches postpartum care service at home.", "candidate", {"cham_soc_sau_sinh"}),
        ("Willow acquired a breastfeeding platform.", "candidate", {"cham_soc_sau_sinh"}),
        (
            "Trung tâm ở cữ công bố gói lưu trú mới cho mẹ sau sinh.",
            "candidate",
            {"o_cu", "cham_soc_sau_sinh"},
        ),
        ("공공산후조리원 개원 이후 이용자 만족도 조사", "candidate", {"o_cu", "cham_soc_sau_sinh"}),
        ("月子中心推出新服务", "candidate", {"o_cu", "cham_soc_sau_sinh"}),
        ("産後ケア施設が新サービスを開業", "candidate", {"o_cu", "cham_soc_sau_sinh"}),
        (
            "Quảng cáo kiêng cữ dân gian: ra mắt dịch vụ ở cữ sau sinh.",
            "candidate",
            {"o_cu", "cham_soc_sau_sinh"},
        ),
    ],
)
def test_scope_and_market_screening(body, status, scopes):
    result = screen_document("", body + PADDING, None, load_config())
    assert result.status == status
    assert set(result.eligible_scopes) == scopes


def test_signal_in_unrelated_paragraph_does_not_qualify_scope():
    body = "Hướng dẫn vệ sinh sau sinh.\nCông ty phần mềm gọi vốn cho dịch vụ taxi."
    result = screen_document("", body + PADDING, None, load_config())
    assert result.status == "review" and not result.eligible_scopes


def test_community_post_needs_only_scope_term():
    body = "Mẹ nào đã ở cữ tại trung tâm cho mình hỏi kinh nghiệm với ạ?" + PADDING
    config = load_config()
    community = screen_document("", body, None, config, stream="social_community")
    assert community.status == "candidate"
    assert set(community.eligible_scopes) == {"o_cu", "cham_soc_sau_sinh"}
    assert community.scopes["o_cu"].reason == "community_candidate"
    # The same text from a news stream still needs a market signal in the paragraph.
    news = screen_document("", body, None, config, stream="newsletter_website")
    assert news.status == "review" and not news.eligible_scopes


@pytest.mark.parametrize(
    ("body", "published", "reason"),
    [
        ("Cả nhà cho mình hỏi cách chọn xe đẩy cho bé." + PADDING, None, "outside_scope"),
        (
            "Mẹ nào đã ở cữ tại trung tâm cho mình hỏi kinh nghiệm với ạ?" + PADDING,
            (utcnow() - timedelta(days=400)).isoformat(),
            "too_old",
        ),
        ("Mẹ nào đã ở cữ tại trung tâm cho mình hỏi?", None, "too_short"),
    ],
)
def test_community_rule_keeps_scope_age_and_length_limits(body, published, reason):
    result = screen_document("", body, published, load_config(), stream="social_community")
    assert result.status == "excluded" and not result.eligible_scopes
    assert reason in result.reasons


def test_ambiguous_phrase_is_masked_without_erasing_other_scope_mentions():
    config = load_config()
    assert scope_hints("Mở rộng kinh doanh sau sinh nhật", config) == []
    assert scope_hints("Sau sinh nhật, ra mắt dịch vụ chăm sóc sau sinh", config) == [
        "cham_soc_sau_sinh"
    ]


@pytest.mark.parametrize("failure", ["too_old", "too_short", "invalid_date"])
def test_existing_prefilter_limits_and_malformed_date_fail_closed(failure):
    text = "Ra mắt gói chăm sóc sau sinh." + PADDING
    published = None
    if failure == "too_short":
        text = "Ra mắt gói chăm sóc sau sinh."
    elif failure == "too_old":
        published = (utcnow() - timedelta(days=400)).isoformat()
    else:
        published = "not-a-date"
    result = screen_document("", text, published, load_config())
    assert failure in result.reasons and not result.eligible_scopes


def test_refilter_is_reversible_idempotent_and_excludes_fixtures(engine):
    run_fixture(engine, load_config())
    seed(engine)
    with Session(engine) as session:
        before = {raw.id: (raw.text, raw.details) for raw in session.scalars(select(RawDocument))}
        raw = session.scalars(select(RawDocument).where(RawDocument.run_id == "collect-1")).first()
        raw.details = {"legacy": True}
        session.commit()
    result = run_filtering(engine, load_config(), preview=True)
    assert result["total"] == 4 and result["changed"] == 4
    with Session(engine) as session:
        assert all(
            "relevance_filter" not in r.details for r in session.scalars(select(RawDocument))
        )
    assert run_filtering(engine, load_config())["counts"] == {"candidate": 4}
    assert run_filtering(engine, load_config())["changed"] == 0
    with Session(engine) as session:
        for raw in session.scalars(select(RawDocument)):
            assert raw.text == before[raw.id][0]
            if raw.run_id == "collect-1":
                assert raw.details["relevance_filter"]["eligible_scopes"]
            else:
                assert raw.details == before[raw.id][1]
        assert session.scalar(select(func.count()).select_from(RawDocument)) == len(before)


@pytest.mark.parametrize(
    "body", ["NASA launches a mission to the Moon.", "Hướng dẫn nghỉ ngơi sau sinh."]
)
def test_processing_ignores_forged_hints_and_does_not_call_models(engine, body):
    seed(engine)
    with Session(engine) as session:
        for raw in session.scalars(select(RawDocument)):
            raw.text = body + PADDING
            raw.details = {**raw.details, "candidate_scopes": ["o_cu", "cham_soc_sau_sinh"]}
        session.commit()

    class NoModel:
        def embed(self, text):
            pytest.fail("An excluded document must not be embedded")

        def complete(self, *args):
            pytest.fail("An excluded document must not reach the LLM")

    from bc02.pipeline.process import run_processing

    run_id = run_processing(engine, load_config(), llm=NoModel(), embedding=NoModel())
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(Article)) == 0
        assert session.get(CrawlRun, run_id).metrics["filtered_out"] == 4
        assert session.get(CrawlRun, run_id).metrics["llm_attempts"] == 0


def test_merged_story_uses_only_documents_eligible_for_each_scope(engine):
    seed(engine)
    with Session(engine) as session:
        docs = list(session.scalars(select(RawDocument).order_by(RawDocument.source_id)))
        docs[0].text = "A confinement center launches a new service." + PADDING
        docs[1].text = "A startup launches postpartum care at home." + PADDING
        docs[2].text = "NASA launches a mission to the Moon." + PADDING
        urls = [doc.canonical_url for doc in docs]
        session.commit()

    class SameEmbedding:
        def embed(self, text):
            return [1.0] * 1024

    class SeparateLLM(VerifiedLLM):
        def complete(self, prompt, domain, source_url):
            if domain.domain_id == "o_cu":
                assert source_url == urls[0] and urls[1] not in prompt
            elif domain.domain_id == "cham_soc_sau_sinh":
                assert source_url == urls[1] and urls[0] not in prompt
            else:
                # Scopes added 11/11/2026 match only the untouched fourth fixture document.
                assert source_url == urls[3] and urls[0] not in prompt and urls[1] not in prompt
            assert urls[2] not in prompt
            return super().complete(prompt, domain, source_url)

    from bc02.pipeline.process import run_processing

    run_processing(engine, load_config(), llm=SeparateLLM(), embedding=SameEmbedding())


def test_non_public_stored_url_is_excluded_before_processing(engine):
    seed(engine)
    with Session(engine) as session:
        for raw in session.scalars(select(RawDocument)):
            raw.canonical_url = "http://10.0.0.7/" + raw.id
        session.commit()
    assert run_filtering(engine, load_config())["counts"] == {"excluded": 4}
    with Session(engine) as session:
        assert all(
            r.details["relevance_filter"]["reasons"] == ["invalid_url"]
            for r in session.scalars(select(RawDocument))
        )


def test_tag_and_search_pages_are_excluded_before_processing(engine):
    # Audit 12/11/2026: a news tag page mixing unrelated snippets was published as a story.
    seed(engine)
    with Session(engine) as session:
        listing, *_ = session.scalars(select(RawDocument).order_by(RawDocument.id))
        listing.canonical_url = "https://news.example.invalid/search/tags/%E8%A9%A6%E7%AE%A1/"
        session.commit()
        listing_id = listing.id
    run_filtering(engine, load_config())
    with Session(engine) as session:
        for raw in session.scalars(select(RawDocument)):
            reasons = raw.details["relevance_filter"]["reasons"]
            assert (reasons == ["listing_page"]) == (raw.id == listing_id)


def test_scope_filter_and_limit_apply_after_screening_and_stale_rules_are_hidden(engine):
    seed(engine)
    config = load_config()
    run_filtering(engine, config)
    config.pipeline.dashboard.collected_preview_rows = 1
    data = DatabaseFlowData(engine, config)
    assert len(data.collected_documents("candidate", "o_cu", "p1.example")) == 1
    assert not data.collected_documents("review")
    config.pipeline.market_signals["new_category"] = ["never matches"]
    assert not data.collected_documents("candidate")
    assert data.raw_inventory().eligible == 0
    assert data.raw_inventory().by_filter == {"unassessed": 4}


def test_filter_button_runs_offline_and_default_view_shows_only_candidates(engine, monkeypatch):
    seed(engine)
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30).run()
    choose_page(app, "Thu thập dữ liệu")
    app.button(key="filter_collected").click().run()
    assert not app.exception
    assert any("Đã lọc 4 bài" in item.value for item in app.success)
    choose_page(app, "Kho bài đã cào")
    app.multiselect(key="hub_statuses").set_value(["candidate"]).run()
    app.radio(key="hub_view").set_value("Bảng dữ liệu").run()
    assert not app.exception
    assert any("Ứng viên thị trường" in item.value.to_string() for item in app.dataframe)
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(CrawlRun)) == 1


def test_cli_preview_does_not_write_metadata(engine, monkeypatch, capsys):
    from bc02 import cli

    seed(engine)
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    monkeypatch.setattr(sys, "argv", ["bc02", "filter", "--preview"])
    cli.main()
    assert json.loads(capsys.readouterr().out)["preview"] is True
    with Session(engine) as session:
        assert all(
            "relevance_filter" not in raw.details for raw in session.scalars(select(RawDocument))
        )


def test_preview_flag_cannot_be_mistaken_for_a_dry_crawl(monkeypatch):
    from bc02 import cli

    monkeypatch.setattr(sys, "argv", ["bc02", "crawl", "--preview"])
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 2
