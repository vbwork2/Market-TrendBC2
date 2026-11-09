"""A row lock in the application database, shared by every process that uses it."""

import hashlib
import logging
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import timedelta
from types import MappingProxyType
from uuid import uuid4

from sqlalchemy import Connection, Engine, delete, select, text, update
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from bc02.db.models import JobLock, utcnow

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AdvisoryLease:
    name: str
    connection: Connection
    backend_pid: int
    key: int


advisory_leases: ContextVar[Mapping[str, AdvisoryLease]] = ContextVar(
    "advisory_leases", default=MappingProxyType({})
)


class LockBusy(RuntimeError):
    pass


def ensure_lock(session: Session, name: str, holder: str) -> None:
    """Abort expired leases or lost PostgreSQL lock sessions before side effects."""
    if session.get_bind().dialect.name == "postgresql":
        lease = advisory_leases.get().get(holder)
        if lease is None or lease.name != name:
            raise LockBusy(f"Job {name} lost its lock context")
        connection = lease.connection
        try:
            if connection.closed or connection.invalidated:
                raise LockBusy(f"Job {name} lost its lock connection")
            pid = connection.scalar(text("SELECT pg_backend_pid()"))
            held = connection.scalar(
                text(
                    "SELECT EXISTS (SELECT 1 FROM pg_locks WHERE locktype='advisory' "
                    "AND pid=:pid AND classid=:high AND objid=:low AND objsubid=1 AND granted)"
                ),
                {
                    "pid": lease.backend_pid,
                    "high": (lease.key >> 32) & 0xFFFFFFFF,
                    "low": lease.key & 0xFFFFFFFF,
                },
            )
            if pid != lease.backend_pid or not held:
                raise LockBusy(f"Job {name} lost its advisory lock")
        except DBAPIError:
            raise LockBusy(f"Job {name} lost its lock connection") from None
        return
    row = session.execute(
        select(JobLock.holder, JobLock.expires_at).where(JobLock.name == name)
    ).first()
    if row is None:
        raise LockBusy(f"Job {name} lost its lock")
    expires = row.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=utcnow().tzinfo)
    if row.holder != holder or expires <= utcnow():
        raise LockBusy(f"Job {name} lease expired")


@contextmanager
def job_lock(engine: Engine, name: str, ttl: timedelta) -> Iterator[str]:
    """Hold `name` until the block exits; a lock older than `ttl` counts as abandoned."""
    holder = str(uuid4())
    if engine.dialect.name == "postgresql":
        # A dedicated connection owns the advisory lock until release or connection loss.
        key = int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "big", signed=True)
        with engine.connect() as connection:
            acquired = connection.scalar(text("SELECT pg_try_advisory_lock(:key)"), {"key": key})
            if not acquired:
                raise LockBusy(f"Job {name} is already running")
            lease = AdvisoryLease(
                name, connection, int(connection.scalar(text("SELECT pg_backend_pid()"))), key
            )
            token = advisory_leases.set({**advisory_leases.get(), holder: lease})
            try:
                yield holder
            finally:
                advisory_leases.reset(token)
                if not connection.closed and not connection.invalidated:
                    try:
                        connection.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": key})
                    except DBAPIError:
                        # A disconnected session has already lost its server-side locks.
                        logger.warning("Job %s lock connection was lost during cleanup", name)
        return
    with Session(engine) as session:
        session.add(JobLock(name=name, holder=holder, expires_at=utcnow() + ttl))
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            taken = session.execute(
                update(JobLock)
                .where(JobLock.name == name, JobLock.expires_at < utcnow())
                .values(holder=holder, expires_at=utcnow() + ttl)
            )
            session.commit()
            if not taken.rowcount:  # type: ignore[attr-defined]
                raise LockBusy(f"Job {name} is already running") from None
    try:
        yield holder
    finally:
        with Session(engine) as session:
            session.execute(delete(JobLock).where(JobLock.name == name, JobLock.holder == holder))
            session.commit()
