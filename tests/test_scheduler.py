from datetime import datetime
from zoneinfo import ZoneInfo

from bc02.config import load_config
from bc02.pipeline.scheduler import cron_trigger


def test_schedule_is_monday_one_am_vietnam() -> None:
    config = load_config()
    now = datetime(2026, 11, 2, 12, tzinfo=ZoneInfo(config.pipeline.timezone))
    for pack in config.domains:
        next_run = cron_trigger(pack.schedule, config.pipeline.timezone).get_next_fire_time(
            None, now
        )
        assert next_run == datetime(2026, 11, 9, 1, tzinfo=now.tzinfo)
        assert next_run.weekday() == 0
