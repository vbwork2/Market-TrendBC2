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
FILLER = "nhan_su_chuyen_mon"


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
    # 20 stories per week; shares move 10% -> 30% and 30% -> 10%.
    rows = rows_for(
        {
            "gia_goi_dich_vu": [2] * 7 + [6],
            "mo_hinh_moi": [6] * 7 + [2],
            "dau_tu_mo_rong": [4] * 8,
            FILLER: [8] * 8,
        }
    )
    rising = signal(rows, "gia_goi_dich_vu")
    assert rising["status"] == RISING and (rising["latest"], rising["baseline"]) == (6, 2.0)
    assert (rising["share"], rising["baseline_share"], rising["change_points"]) == (30, 10, 20)
    assert len(rising["links"]) == load_config().pipeline.trends.example_links
    assert rising["countries"] == {"SG": 20}
    assert signal(rows, "mo_hinh_moi")["status"] == FALLING
    assert signal(rows, "dau_tu_mo_rong")["status"] == STABLE
    statuses = [item["status"] for item in topic_signals(rows, load_config())]
    assert statuses == [RISING, FALLING, STABLE, STABLE]


def test_more_collection_with_same_share_is_not_rising() -> None:
    # The old count rule read a doubled collection as a rising topic.
    rows = rows_for({"gia_goi_dich_vu": [2] * 7 + [4], FILLER: [18] * 7 + [36]})
    result = signal(rows, "gia_goi_dich_vu")
    assert (result["latest"], result["share"], result["status"]) == (4, 10, STABLE)


def test_small_week_is_not_compared() -> None:
    rows = rows_for({"gia_goi_dich_vu": [2] * 7 + [6], FILLER: [18] * 7 + [6]})
    assert signal(rows, "gia_goi_dich_vu")["status"] == NOT_ENOUGH


def test_new_topic_needs_minimum_stories() -> None:
    rows = rows_for({FILLER: [20] * 7 + [18], "an_toan_chat_luong": [0] * 7 + [2]})
    assert signal(rows, "an_toan_chat_luong")["status"] == STABLE
    rows = rows_for({FILLER: [20] * 7 + [17], "an_toan_chat_luong": [0] * 7 + [3]})
    assert signal(rows, "an_toan_chat_luong")["status"] == RISING


def test_reruns_in_same_week_count_only_the_latest_snapshot() -> None:
    # Audit 12/11/2026: 11 reruns in one week made 6 topics look rising.
    rows = rows_for({"gia_goi_dich_vu": [1] * 8, FILLER: [19] * 8})
    latest_week = rows[-1]["week"]
    for row in rows:
        if row["week"] == latest_week:
            row.update(run_id="later", period_at="2026-10-26T10:00:00+00:00")
    earlier = [
        {
            **rows[-1],
            "story_id": f"earlier-{item}",
            "run_id": "earlier",
            "period_at": "2026-10-26T08:00:00+00:00",
        }
        for item in range(5)
    ]
    result = signal(rows + earlier, "gia_goi_dich_vu")
    assert (result["latest"], result["status"]) == (1, STABLE)
    series = weekly_topic_counts(rows + earlier, "o_cu", load_config())
    assert series["Giá và gói dịch vụ"][latest_week] == 1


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
