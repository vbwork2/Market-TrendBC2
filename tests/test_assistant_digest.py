"""A2 absence digest and the Tổng quan nhanh start page, with fixture data only."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

from dashboard_helpers import choose_page
from sqlalchemy.orm import Session
from streamlit.testing.v1 import AppTest
from test_insights import PRICE, step
from test_product_workspace import PUBLISHED, versions  # noqa: F401 - pytest fixture
from test_signals import NEW, OLD, report_row

from bc02 import config as configuration
from bc02.assistant.digest import absence_digest, aware, record_visit
from bc02.assistant.profile import Profile
from bc02.db.models import UserVisit
from bc02.delivery.excel import NOTICE

USER = "admin"
NOW = datetime(2026, 11, 19, 3, tzinfo=UTC)


def published(row, at: str):
    return row | {"snapshot_published_at": at}


def two_weeks(stamped: bool = True):
    """Week 02/11 holds the old price; week 09/11 changes it and adds a story with two roles."""
    rows = [
        report_row("s1", OLD, facts=[PRICE]),
        report_row("s1", NEW, facts=[PRICE | {"value": "3.800.000"}]),
        report_row(
            "s2",
            NEW,
            trail=[step("reporting", None), step("community", None, "c.example")],
        ),
    ]
    if not stamped:
        return rows
    stamps = {OLD[:10]: "2026-11-02T02:00:00+00:00", NEW[:10]: "2026-11-09T02:00:00+00:00"}
    return [published(row, stamps[row["week"]]) for row in rows]


def test_record_visit_returns_the_previous_visit_and_moves_it_forward(engine):
    first, second = NOW - timedelta(days=9), NOW
    assert record_visit(engine, USER, first) is None
    assert record_visit(engine, USER, second) == first
    assert record_visit(engine, USER, first) is None
    with Session(engine) as session:
        visit = session.get(UserVisit, USER)
        assert (aware(visit.previous_at), aware(visit.current_at)) == (first, second)


def test_digest_counts_and_items_come_only_from_snapshots_after_the_visit():
    config = configuration.load_config()
    rows = two_weeks()
    between = datetime(2026, 11, 5, tzinfo=UTC)
    digest = absence_digest(rows, config, None, between, NOW)
    assert digest is not None and not digest.by_week
    assert (digest.stories, digest.changes) == (1, 1)
    assert [item["kind"] for item in digest.items] == ["Số liệu thay đổi", "Nhiều nguồn cùng đưa"]
    assert all(item["week"] == NEW[:10] for item in digest.items)
    after_latest = absence_digest(rows, config, None, datetime(2026, 11, 10, tzinfo=UTC), NOW)
    assert after_latest is not None
    assert (after_latest.stories, after_latest.changes, after_latest.items) == (0, 0, [])


def test_digest_keeps_notable_items_and_fact_changes_across_missed_weeks():
    config = configuration.load_config()
    third = "2026-11-16T00:00:00+00:00"
    rows = [
        *two_weeks(),
        published(report_row("s1", third, facts=[PRICE | {"value": "4.000.000"}]), third),
        published(report_row("s2", third), third),
        published(report_row("s3", third, facts=[PRICE | {"entity": "Gói 7 ngày"}]), third),
    ]
    digest = absence_digest(rows, config, None, datetime(2026, 11, 5, tzinfo=UTC), NOW)
    assert digest is not None and (digest.stories, digest.changes) == (2, 2)
    assert [item["week"] for item in digest.items if item["kind"] == "Số liệu thay đổi"] == [
        NEW[:10],
        third[:10],
    ]
    assert any(item["kind"] == "Nhiều nguồn cùng đưa" for item in digest.items)


def test_short_or_first_visit_shows_no_digest():
    config = configuration.load_config()
    rows = two_weeks()
    assert absence_digest(rows, config, None, NOW - timedelta(hours=2), NOW) is None
    assert absence_digest(rows, config, None, None, NOW) is None


def test_profile_filters_items_and_an_empty_profile_filters_nothing():
    config = configuration.load_config()
    rows = two_weeks()
    since = datetime(2026, 11, 5, tzinfo=UTC)
    other = absence_digest(rows, config, Profile(countries=["Nhật Bản"]), since, NOW)
    assert other is not None and other.filtered_out and other.items == []
    korea = absence_digest(rows, config, Profile(countries=["Hàn Quốc"]), since, NOW)
    assert korea is not None and len(korea.items) == 2 and not korea.filtered_out
    empty = absence_digest(rows, config, Profile(), since, NOW)
    assert empty is not None and len(empty.items) == 2


def test_snapshots_without_publication_time_compare_by_week():
    config = configuration.load_config()
    digest = absence_digest(
        two_weeks(stamped=False), config, None, datetime(2026, 11, 5, tzinfo=UTC), NOW
    )
    assert digest is not None and digest.by_week and digest.stories == 1


def open_overview(engine, monkeypatch, tmp_path, config) -> AppTest:
    config.pipeline.dashboard.topic_workspace_db = tmp_path / "follows.db"
    monkeypatch.setattr(configuration, "load_config", lambda: config)
    monkeypatch.setenv("BC02_FIXTURE_DEMO", "1")
    monkeypatch.setenv("TEST_DATABASE_URL", str(engine.url))
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30)
    app.query_params["layout"] = "native"
    return app


def test_start_page_is_quick_overview_and_about_restores_the_old_start(
    engine,
    versions,  # noqa: F811
    monkeypatch,
    tmp_path,
):
    config = versions[0]
    app = open_overview(engine, monkeypatch, tmp_path, config).run()
    assert not app.exception and app.header[0].value == "Tổng quan"
    assert app.session_state["sidebar_page"] == "Tổng quan nhanh"
    subheaders = [item.value for item in app.subheader]
    assert {"Số liệu tuần", "Điều đáng chú ý", "Đang được nhắc nhiều"} <= set(subheaders)
    assert NOTICE in [item.value for item in app.info]
    assert "Từ lần trước bạn xem" not in subheaders
    config.pipeline.dashboard.start_page = "about"
    about = open_overview(engine, monkeypatch, tmp_path, config).run()
    # Giới thiệu is a view of Vận hành hệ thống since 20/11/2026.
    assert not about.exception and about.header[0].value == "Vận hành hệ thống"
    assert about.session_state["sidebar_page"] == "Giới thiệu"


def test_digest_shows_after_an_absence_once_and_hides_after_seen(
    engine,
    versions,  # noqa: F811
    monkeypatch,
    tmp_path,
):
    from bc02.assistant.profile import Profile, save

    save(engine, USER, Profile())
    with Session(engine) as session:
        session.add(UserVisit(user_name=USER, current_at=PUBLISHED - timedelta(days=2)))
        session.commit()
    app = open_overview(engine, monkeypatch, tmp_path, versions[0])
    app.run()
    assert not app.exception
    assert "Từ lần trước bạn xem" in [item.value for item in app.subheader]
    assert any(item.value.startswith("Bạn vắng ") for item in app.text)
    app.button(key="digest-seen").click().run()
    assert not app.exception
    assert "Từ lần trước bạn xem" not in [item.value for item in app.subheader]
    choose_page(app, "Cập nhật của tôi")
    assert not app.exception and "Có gì mới cho bạn" not in [item.value for item in app.subheader]
    with Session(engine) as session:
        visit = session.get(UserVisit, USER)
        # The rerun after "Đã xem" must not record a second visit.
        assert aware(visit.previous_at) == PUBLISHED - timedelta(days=2)

    choose_page(app, "Hồ sơ")
    app.checkbox(key="profile-delete-confirm").check().run()
    app.button(key="profile-delete").click().run()
    assert not app.exception and f"visit-{USER}" not in app.session_state
    with Session(engine) as session:
        assert session.get(UserVisit, USER) is None
    choose_page(app, "Tổng quan nhanh")
    assert not app.exception
    assert "Từ lần trước bạn xem" not in [item.value for item in app.subheader]
    with Session(engine) as session:
        assert session.get(UserVisit, USER).previous_at is None


def test_quick_overview_shows_hot_stories_in_source_order_and_only_published_fields():
    app = AppTest.from_string(
        "import streamlit as st\n"
        "from bc02.config import load_config\n"
        "from bc02.dashboard.overview import render_quick_overview\n"
        "render_quick_overview(st.session_state.rows, load_config(), lambda page: None)\n",
    )
    app.session_state["rows"] = [
        report_row("nguồn độc lập", NEW, published_date="2026-11-08", independent_sources=3),
        report_row(
            "hai nhóm",
            NEW,
            published_date="2026-11-07",
            trail=[step("reporting", None), step("official", None, "b.example")],
            flags=["Cần kiểm tra"],
            flag_reasons=["Thiếu đơn vị"],
            raw_text="Fixture full text must stay hidden",
        ),
        report_row("ngoài cửa sổ", NEW, published_date="2026-10-30", country="[Chưa có thông tin]"),
    ]
    app.run()
    assert not app.exception
    assert [
        item.value for item in app.text if item.value.startswith("Tin ") and " · " not in item.value
    ] == [
        "Tin hai nhóm",
        "Tin nguồn độc lập",
    ]
    assert all(
        "Fixture full text must stay hidden" not in item.value
        for item in (*app.text, *app.caption, *app.markdown)
    )
    assert app.button(key="hot-0-topic-o_cu/gia_goi_dich_vu")
    assert app.button(key="hot-0-ask")
    assert {item.label: item.value for item in app.metric}["Quốc gia có tin"] == "1"
    captions = [item.value for item in app.caption]
    assert "Mức bằng chứng: E3 Chính thức (Có nguồn từ cơ quan công quyền)" in captions
    assert "Tiêu điểm · Thiếu đơn vị" in captions
