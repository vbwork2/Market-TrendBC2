"""Canonical mapping, alias updates and suggestions over published fact fixtures."""

from copy import deepcopy
from datetime import date

import pytest
import yaml
from streamlit.testing.v1 import AppTest
from test_insights import PRICE, SCOPE
from test_signals import NEW, OLD, report_row

from bc02.config import load_config
from bc02.pipeline.entities import entity_suggestions, load_entities
from bc02.pipeline.insights import fact_changes, fact_rows

KOREAN = "서울형 안심 산후조리원"
VIETNAMESE = "Trung tâm ở cữ an tâm kiểu Seoul"
SEOUL_ID = "seoul_safe_postpartum_center"
NAMES = {SCOPE: "Ở cữ"}


def test_seed_matches_aliases_and_respects_country_and_exclusions():
    entities = load_entities(load_config())
    assert len(entities.entities) == 30
    assert entities.canonical(KOREAN, "Hàn Quốc").id == SEOUL_ID
    assert entities.canonical(VIETNAMESE.upper(), "Han Quoc").id == SEOUL_ID
    assert entities.canonical(KOREAN, "Đài Loan") is None
    assert entities.canonical("Người hỏi", "Hàn Quốc") is None


def test_validation_rejects_duplicate_alias_in_one_country(tmp_path):
    config = load_config()
    payload = yaml.safe_load(config.entities_file.read_text(encoding="utf-8"))
    payload["entities"][1]["aliases"].append(VIETNAMESE.upper())
    config.entities_file = tmp_path / "entities.yaml"
    config.entities_file.write_text(yaml.safe_dump(payload, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate entity alias"):
        load_entities(config)


def test_missing_catalog_falls_back_to_original_fact_strings(tmp_path):
    config = load_config()
    config.entities_file = tmp_path / "entities.yaml"
    entities = load_entities(config)
    assert not entities.entities
    rows = [
        report_row("old", OLD, facts=[PRICE]),
        report_row(
            "new",
            NEW,
            facts=[PRICE | {"value": "3.800.000"}],
        ),
    ]
    assert fact_changes(rows, NAMES, entities=entities) == fact_changes(rows, NAMES)


def test_price_change_joins_aliases_at_read_time_and_never_rewrites_snapshot(tmp_path):
    config = load_config()
    after_alias = "Tên Seoul đã cập nhật trong báo"
    rows = [
        report_row("old", OLD, facts=[PRICE | {"entity": KOREAN}]),
        report_row("new", NEW, facts=[PRICE | {"entity": after_alias, "value": "3.800.000"}]),
    ]
    before = deepcopy(rows)
    assert not fact_changes(rows, NAMES, entities=load_entities(config))
    payload = yaml.safe_load(config.entities_file.read_text(encoding="utf-8"))
    payload["entities"][0]["aliases"].append(after_alias)
    config.entities_file = tmp_path / "entities.yaml"
    config.entities_file.write_text(yaml.safe_dump(payload, allow_unicode=True), encoding="utf-8")
    catalog = load_entities(config)
    (change,) = fact_changes(rows, NAMES, entities=catalog)
    assert change["entity_id"] == SEOUL_ID and change["entity"] == VIETNAMESE
    assert (change["before"], change["after"]) == ("3.500.000", "3.800.000")
    assert {fact["entity_id"] for fact in fact_rows(rows, NAMES, catalog)} == {SEOUL_ID}
    assert rows == before


class EntityEmbedding:
    def embed(self, text: str) -> list[float]:
        return [1.0, 0.0] if "an tâm" in text else [0.0, 1.0]


def test_suggestions_count_distinct_stories_and_keep_two_published_links():
    config = load_config()
    original = config.entities_file.read_bytes()
    name = "Mô hình an tâm của Seoul"
    facts = [
        PRICE | {"entity": name},
        PRICE | {"entity": "Người hỏi"},
        PRICE | {"entity": "Một tên chỉ có một tin"},
    ]
    rows = [
        report_row("a", OLD, facts=facts, links=["https://a.example/a"]),
        report_row("a", NEW, facts=facts, links=["https://a.example/a"]),
        report_row("b", NEW, facts=facts[:2], links=["https://b.example/b"]),
        report_row("old", OLD, facts=facts[2:], published_date="2026-08-01"),
    ]
    (item,) = entity_suggestions(
        rows, load_entities(config), EntityEmbedding(), config.pipeline.entities, date(2026, 11, 19)
    )
    assert item == {
        "name": name,
        "country": "Hàn Quốc",
        "stories": 2,
        "kinds": ["price"],
        "alias_id": SEOUL_ID,
        "example_urls": ["https://a.example/a", "https://b.example/b"],
    }
    assert config.entities_file.read_bytes() == original


def test_market_entity_filter_matches_the_canonical_name():
    app = AppTest.from_string(
        "import streamlit as st\n"
        "from bc02.config import load_config\n"
        "from bc02.dashboard.market import render_market\n"
        "render_market(st.session_state.rows, load_config(), lambda page: None)\n"
    )
    app.session_state["rows"] = [
        report_row("seoul", NEW, facts=[PRICE | {"entity": KOREAN}]),
        report_row("other", NEW, facts=[PRICE | {"entity": "Một cơ sở khác"}]),
    ]
    app.run()
    assert not app.exception
    app.multiselect(key="market_entity").set_value([SEOUL_ID]).run()
    assert not app.exception
    table = app.dataframe[-1].value
    assert list(table["Thực thể chuẩn"]) == [VIETNAMESE]
