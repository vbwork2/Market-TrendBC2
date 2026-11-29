import shutil
from pathlib import Path

import pytest
import yaml

from bc02.config import AssistantSettings, ChatVisualSettings, load_config


def copy_config(tmp_path: Path) -> Path:
    root = tmp_path / "config"
    shutil.copytree("config", root)
    return root


@pytest.mark.parametrize("change", ["group", "rubric", "weights", "dimension"])
def test_invalid_references(tmp_path: Path, change: str) -> None:
    root = copy_config(tmp_path)
    path = root / "domains/o_cu.yaml"
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if change == "group":
        value["source_groups"] = ["unknown"]
    elif change == "rubric":
        value["relevance_rubric"] = "rubrics/missing.md"
    elif change == "weights":
        value["ranking"]["relevance"] = 0.9
    else:
        value["dimensions"] = ["unknown"]
    path.write_text(yaml.safe_dump(value), encoding="utf-8")
    with pytest.raises((ValueError, FileNotFoundError)):
        load_config(root)


def test_source_group_reference(tmp_path: Path) -> None:
    root = copy_config(tmp_path)
    path = root / "sources.yaml"
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    value["sources"][0]["group"] = "unknown"
    path.write_text(yaml.safe_dump(value), encoding="utf-8")
    with pytest.raises(ValueError, match="source_group"):
        load_config(root)


def test_existing_config() -> None:
    assert {pack.domain_id for pack in load_config().domains} == {
        "o_cu",
        "cham_soc_sau_sinh",
        "thai_san",
        "ho_tro_sinh_san",
    }


def test_action_agent_flag_defaults_and_config(tmp_path: Path) -> None:
    assert load_config().pipeline.chatbot.companion.action_agent is True
    root = copy_config(tmp_path)
    path = root / "pipeline.yaml"
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    value["chatbot"]["companion"].pop("action_agent")
    path.write_text(yaml.safe_dump(value, allow_unicode=True), encoding="utf-8")
    assert load_config(root).pipeline.chatbot.companion.action_agent is False


def test_assistant_defaults_and_legacy_config(tmp_path: Path) -> None:
    root = copy_config(tmp_path)
    pipeline = load_config(root).pipeline
    assert pipeline.assistant == AssistantSettings()
    # The pilot turned the personal assistant on (19/11/2026); the code default stays off.
    assert pipeline.dashboard.personal_assistant and not pipeline.assistant.summary.enabled
    assert pipeline.assistant.summary.max_cost_usd_per_run == 0.50
    path = root / "pipeline.yaml"
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    value.pop("assistant")
    value["dashboard"].pop("personal_assistant")
    path.write_text(yaml.safe_dump(value), encoding="utf-8")
    legacy = load_config(root).pipeline
    assert legacy.assistant == pipeline.assistant and not legacy.dashboard.personal_assistant


def test_visual_defaults_and_legacy_config(tmp_path: Path) -> None:
    root = copy_config(tmp_path)
    settings = load_config(root).pipeline.chatbot.visuals
    assert settings == ChatVisualSettings()
    assert not settings.enabled and not settings.auto
    path = root / "pipeline.yaml"
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    value["chatbot"].pop("visuals")
    path.write_text(yaml.safe_dump(value), encoding="utf-8")
    assert load_config(root).pipeline.chatbot.visuals == settings


@pytest.mark.parametrize(
    "settings",
    [
        {"max_per_answer": 0},
        {"min_line_points": 2},
        {"max_bar_groups": 1},
        {"max_flow_nodes": 1},
        {"max_label_chars": 2},
    ],
)
def test_invalid_visual_settings(settings: dict) -> None:
    with pytest.raises(ValueError):
        ChatVisualSettings.model_validate(settings)


@pytest.mark.parametrize(
    "settings", [{"event_days": 0}, {"watch": {"min_retrieval_score": 1.1}}, {"unknown": True}]
)
def test_invalid_assistant_settings(settings: dict) -> None:
    with pytest.raises(ValueError):
        AssistantSettings.model_validate(settings)


def test_config_loads_without_blocklist(tmp_path: Path) -> None:
    root = copy_config(tmp_path)
    assert not (root / "blocklist.txt").exists()
    assert load_config(root).pipeline.crawler.discovery_filter == "none"


@pytest.mark.parametrize("invalid_minimum", [2, 4])
def test_publish_gate_has_a_minimum_of_three_streams(tmp_path: Path, invalid_minimum: int) -> None:
    assert load_config().pipeline.publish_gate.min_source_streams_per_scope == 3
    root = copy_config(tmp_path)
    path = root / "pipeline.yaml"
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    value["publish_gate"]["min_source_streams_per_scope"] = invalid_minimum
    path.write_text(yaml.safe_dump(value, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match="min_source_streams_per_scope"):
        load_config(root)


@pytest.mark.parametrize(
    ("extra", "message"),
    [
        ({"max_pages": 3}, "page_url"),
        ({"page_url": "https://example.invalid/page/2", "max_pages": 2}, "placeholder"),
        ({"backfill_max_pages": 10}, "backfill_max_pages"),
        (
            {
                "page_url": "https://example.invalid/p/{page}",
                "max_pages": 5,
                "backfill_max_pages": 3,
            },
            "backfill_max_pages",
        ),
    ],
)
def test_list_pagination_needs_page_template(tmp_path: Path, extra: dict, message: str) -> None:
    root = copy_config(tmp_path)
    path = root / "sources.yaml"
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    value["sources"][0].pop("page_url", None)
    value["sources"][0].update(extra)
    path.write_text(yaml.safe_dump(value, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        load_config(root)


def test_query_url_needs_placeholder(tmp_path: Path) -> None:
    root = copy_config(tmp_path)
    path = root / "sources.yaml"
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    source = next(item for item in value["sources"] if item.get("query_url"))
    source["query_url"] = "https://example.invalid/tag/postpartum/feed/"
    path.write_text(yaml.safe_dump(value, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match="placeholder"):
        load_config(root)


def test_active_pack_needs_trend_topics(tmp_path: Path) -> None:
    root = copy_config(tmp_path)
    path = root / "domains/o_cu.yaml"
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    value["topics"] = {}
    path.write_text(yaml.safe_dump(value, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match="topics"):
        load_config(root)


def test_active_pack_needs_direct_filter_terms(tmp_path: Path) -> None:
    root = copy_config(tmp_path)
    path = root / "domains/o_cu.yaml"
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    value["filter_terms"] = {}
    path.write_text(yaml.safe_dump(value, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match="filter_terms"):
        load_config(root)
