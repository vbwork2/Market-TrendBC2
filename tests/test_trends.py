from datetime import date, timedelta

from bc02.config import load_config
from bc02.pipeline.trends import (
    FALLING,
    NOT_ENOUGH,
    RISING,
    STABLE,
    topic_signals,
    week_start,
    weekly_topic_counts,
)

START = date(2026, 9, 7)


def rows_for(counts: dict[str, list[int]], domain_id: str = "o_cu") -> list[dict]:
    rows = []
    for topic, per_week in counts.items():
        for index, count in enumerate(per_week):
            week = (START + timedelta(weeks=index)).isoformat()
            for item in range(count):
                rows.append(
                    {
                        "domain_id": domain_id,
                        "story_id": f"{topic}-{index}-{item}",
                        "week": week,
                        "topics": [topic],
                        "country": "SG",
                        "links": [f"https://example.invalid/{topic}/{index}/{item}"],
                    }
                )
    return rows


def signal(rows: list[dict], topic: str) -> dict:
    return next(item for item in topic_signals(rows, load_config()) if item["topic"] == topic)


def test_week_start_is_monday() -> None:
    assert week_start(date(2026, 11, 5)) == "2026-11-02"


def test_labels_need_enough_history() -> None:
    rows = rows_for({"gia_goi_dich_vu": [1, 1, 5]})
    assert signal(rows, "gia_goi_dich_vu")["status"] == NOT_ENOUGH


def test_rising_falling_and_stable_topics() -> None:
    rows = rows_for(
        {
            "gia_goi_dich_vu": [1, 1, 1, 1, 1, 1, 1, 4],
            "mo_hinh_moi": [3, 3, 3, 3, 3, 3, 3, 1],
            "dau_tu_mo_rong": [2, 2, 2, 2, 2, 2, 2, 2],
        }
    )
    rising = signal(rows, "gia_goi_dich_vu")
    assert rising["status"] == RISING and (rising["latest"], rising["baseline"]) == (4, 1.0)
    assert len(rising["links"]) == load_config().pipeline.trends.example_links
    assert rising["countries"] == {"SG": 11}
    assert signal(rows, "mo_hinh_moi")["status"] == FALLING
    assert signal(rows, "dau_tu_mo_rong")["status"] == STABLE
    statuses = [item["status"] for item in topic_signals(rows, load_config())]
    assert statuses == [RISING, FALLING, STABLE]


def test_new_topic_needs_minimum_stories() -> None:
    rows = rows_for({"gia_goi_dich_vu": [1] * 8, "an_toan_chat_luong": [0] * 7 + [2]})
    assert signal(rows, "an_toan_chat_luong")["status"] == STABLE
    rows = rows_for({"gia_goi_dich_vu": [1] * 8, "an_toan_chat_luong": [0] * 7 + [3]})
    assert signal(rows, "an_toan_chat_luong")["status"] == RISING


def test_rerun_in_same_week_counts_once_and_weeks_fill_zero() -> None:
    rows = rows_for({"gia_goi_dich_vu": [2, 0, 1]})
    rows += rows_for({"mo_hinh_moi": [1, 1, 1]})
    duplicated = rows + [dict(rows[0])]
    series = weekly_topic_counts(duplicated, "o_cu", load_config())
    assert series["Giá và gói dịch vụ"] == {
        "2026-09-07": 2,
        "2026-09-14": 0,
        "2026-09-21": 1,
    }
