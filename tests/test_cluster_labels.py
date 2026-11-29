import csv
import math
from datetime import date, timedelta

import pytest

from bc02.pipeline.cluster_labels import ClusterArticle, export_cluster_labels, sample_pairs
from bc02.pipeline.experiments import evaluate_cross_language


def article(key, language, vector, days=0, anchors=frozenset({("entity", "entity_a")})):
    return ClusterArticle(
        key,
        "Tin mẫu",
        "Tóm tắt tiếng Việt",
        language,
        date(2026, 11, 1) + timedelta(days=days),
        f"https://example.org/{key}",
        vector,
        anchors,
    )


def test_cluster_label_export_has_quota_and_does_not_overwrite(tmp_path):
    articles = []
    for index in range(80):
        vector = [0.0] * 81
        vector[0], vector[index + 1] = math.sqrt(0.8), math.sqrt(0.2)
        articles.append(article(str(index), "vi" if index % 2 else "ja", vector))
    path = tmp_path / "cluster_pairs.csv"
    result = export_cluster_labels(articles, path)
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert result["pairs"] == len(rows) == 200
    assert result["cross_language"] >= 80
    assert all(row["summary_vi_a"] and row["url_b"] and not row["label"] for row in rows)
    assert len({(row["id_a"], row["id_b"]) for row in rows}) == 200
    assert sample_pairs(articles) == sample_pairs(articles)
    with pytest.raises(FileExistsError):
        export_cluster_labels(articles, path)
    with pytest.raises(ValueError, match="cross-language"):
        sample_pairs(articles[:2])


def test_two_stage_merge_checks_anchors_and_publication_dates():
    articles = [
        article("a", "vi", [1, 0]),
        article("b", "ja", [0.8, 0.6]),
        article("c", "en", [0.8, -0.6], days=15),
        article("d", "en", [0.8, -0.6], anchors=frozenset()),
    ]
    report = evaluate_cross_language(
        articles, {("a", "b"): True, ("a", "c"): False, ("a", "d"): False}
    )
    assert report["baseline"]["cross_language"]["recall"] == 0
    result = next(row for row in report["variants"] if row["threshold"] == 0.75)
    assert result["cross_language"]["recall"] == 1
    assert result["cross_language"]["precision"] == 1
    assert result["top_10_review"] == "pending"
    assert not report["runtime_change_eligible"]
