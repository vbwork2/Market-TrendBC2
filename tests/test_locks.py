"""PostgreSQL lock ownership must survive a health check, never a lost connection."""

from contextlib import contextmanager
from datetime import timedelta
from types import SimpleNamespace

import pytest
from sqlalchemy.exc import OperationalError

from bc02.db.locks import LockBusy, advisory_leases, ensure_lock, job_lock


class FakeConnection:
    closed = False
    invalidated = False
    pid = 101
    held = True
    fail_ping = False
    fail_release = False

    def scalar(self, statement, parameters=None):
        sql = str(statement)
        if "pg_try_advisory_lock" in sql:
            return True
        if "pg_backend_pid" in sql:
            if self.fail_ping:
                self.invalidated = True
                raise OperationalError(sql, {}, Exception("fixture disconnect"))
            return self.pid
        if "pg_locks" in sql:
            return self.held
        pytest.fail("Unexpected database operation")

    def execute(self, statement, parameters=None):
        if self.fail_release:
            raise OperationalError(str(statement), {}, Exception("fixture disconnect"))


class FakePostgres:
    dialect = SimpleNamespace(name="postgresql")

    def __init__(self):
        self.connection = FakeConnection()

    @contextmanager
    def connect(self):
        yield self.connection


def postgres_session(engine):
    return SimpleNamespace(get_bind=lambda: engine)


def test_postgres_lock_requires_an_active_context():
    with pytest.raises(LockBusy, match="context"):
        ensure_lock(postgres_session(FakePostgres()), "processing", "unknown")


@pytest.mark.parametrize("failure", ["closed", "invalidated", "pid", "held", "fail_ping"])
def test_postgres_lock_loss_blocks_side_effects(failure):
    engine = FakePostgres()
    with job_lock(engine, "processing", timedelta(minutes=1)) as holder:
        ensure_lock(postgres_session(engine), "processing", holder)
        setattr(engine.connection, failure, 102 if failure == "pid" else failure != "held")
        with pytest.raises(LockBusy, match="lost"):
            ensure_lock(postgres_session(engine), "processing", holder)
    assert holder not in advisory_leases.get()


def test_lost_connection_during_release_does_not_mask_original_failure():
    engine = FakePostgres()
    with pytest.raises(ValueError, match="original failure"):
        with job_lock(engine, "processing", timedelta(minutes=1)) as holder:
            engine.connection.fail_release = True
            raise ValueError("original failure")
    assert holder not in advisory_leases.get()


def test_lock_holder_cannot_validate_a_different_job():
    engine = FakePostgres()
    with job_lock(engine, "processing", timedelta(minutes=1)) as holder:
        with pytest.raises(LockBusy, match="context"):
            ensure_lock(postgres_session(engine), "delivery", holder)
