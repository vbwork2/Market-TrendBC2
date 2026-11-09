import shutil
from pathlib import Path

import pytest
import yaml

from bc02.config import load_config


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
    assert {pack.domain_id for pack in load_config().domains} == {"o_cu", "cham_soc_sau_sinh"}


def test_config_loads_without_blocklist(tmp_path: Path) -> None:
    root = copy_config(tmp_path)
    assert not (root / "blocklist.txt").exists()
    assert load_config(root).pipeline.crawler.discovery_filter == "none"


@pytest.mark.parametrize(
    ("extra", "message"),
    [
        ({"max_pages": 3}, "page_url"),
        ({"page_url": "https://example.invalid/page/2", "max_pages": 2}, "placeholder"),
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
