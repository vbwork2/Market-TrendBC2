"""Story selection for a published period (audit 12/11/2026, approved by the user)."""

from datetime import UTC, datetime

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from bc02.config import load_config
from bc02.db.models import CrawlRun, Domain, Story, StoryDomain
from bc02.pipeline.runner import select_diverse

AS_OF = datetime(2026, 11, 12, tzinfo=UTC)
MISSING = "[Chưa có thông tin]"


def add_story(
    session: Session, story_id: str, relevance: int, published: str, title: str, dimension: str
) -> None:
    session.add(Story(id=story_id, created_at=AS_OF))
    session.add(
        StoryDomain(
            story_id=story_id,
            domain_id="o_cu",
            run_id="run",
            dimension=dimension,
            relevance=relevance,
            score=relevance / 3,
            title=title,
            summary="Tóm tắt",
            country="KR",
            language="ko",
            tier="B",
            flags=[],
            links=[f"https://example.invalid/{story_id}"],
            published_date=published,
            selected=False,
        )
    )


def test_selection_skips_low_relevance_old_and_untitled_stories(engine: Engine) -> None:
    config = load_config()
    stories = {
        # id: (relevance, published, title, dimension)
        "recent": (3, "2026-11-10", "Tin mới", "dich_vu_moi"),
        "undated": (2, MISSING, "Tin không có ngày", "thi_truong_chuyen_mon"),
        "low_relevance": (1, "2026-11-11", "Câu hỏi cá nhân", "nhu_cau_khach_hang"),
        "too_old": (3, "2026-10-01", "Tin cũ", "san_pham_cong_nghe"),
        "untitled": (3, "2026-11-11", MISSING, "dich_vu_moi"),
    }
    with Session(engine) as session:
        session.add(CrawlRun(id="run", started_at=AS_OF, status="processing", fixture=False))
        session.add(Domain(id="o_cu", name="Ở cữ", pack={}))
        for story_id, (relevance, published, title, dimension) in stories.items():
            add_story(session, story_id, relevance, published, title, dimension)
        session.commit()
        vectors = {
            story_id: [float(index == position) for position in range(len(stories))]
            for index, story_id in enumerate(stories)
        }
        select_diverse(session, "o_cu", "run", vectors, config, AS_OF)
        session.commit()
        chosen = set(
            session.scalars(select(StoryDomain.story_id).where(StoryDomain.selected.is_(True)))
        )
    assert chosen == {"recent", "undated"}
