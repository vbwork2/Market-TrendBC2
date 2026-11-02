"""Translate POSIX cron weekdays to APScheduler's Monday-first convention."""

from apscheduler.triggers.cron import CronTrigger


def cron_trigger(expression: str, timezone: str) -> CronTrigger:
    fields = expression.split()
    if len(fields) != 5:
        raise ValueError("Expected five cron fields")
    weekdays = fields[4]
    if weekdays != "*" and any(character.isdigit() for character in weekdays):
        selected: set[int] = set()
        for part in weekdays.split(","):
            span, _, step_text = part.partition("/")
            step = int(step_text) if step_text else 1
            if step < 1:
                raise ValueError("Invalid weekday step")
            if span == "*":
                start, end = 0, 6
            elif "-" in span:
                start, end = (int(value) for value in span.split("-"))
            else:
                start = end = int(span)
            if not 0 <= start <= end <= 7:
                raise ValueError("POSIX weekday must be between 0 and 7")
            selected.update(value % 7 for value in range(start, end + 1, step))
        names = ["sun", "mon", "tue", "wed", "thu", "fri", "sat"]
        fields[4] = ",".join(names[value] for value in sorted(selected))
    return CronTrigger.from_crontab(" ".join(fields), timezone=timezone)
