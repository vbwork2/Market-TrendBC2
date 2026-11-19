"""Metadata-only Langfuse observations that cannot interrupt BC02 operations."""

import atexit
import logging
import os
from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from functools import cache
from hashlib import sha256
from typing import TYPE_CHECKING, Any, Literal

if TYPE_CHECKING:
    from langfuse import Langfuse
    from langfuse._client.span import LangfuseObservationWrapper
    from opentelemetry.sdk.trace import ReadableSpan

logger = logging.getLogger(__name__)


def export_bc02_span(span: "ReadableSpan") -> bool:
    scope = span.instrumentation_scope
    return scope is not None and scope.name == "langfuse-sdk" and span.name.startswith("bc02.")


def flush(client: "Langfuse") -> None:
    try:
        client.flush()
    except Exception:
        logger.warning("Could not flush Langfuse observations")


@cache
def _client() -> "Langfuse | None":
    public_key = os.getenv("LANGFUSE_PUBLIC_KEY", "").strip()
    secret_key = os.getenv("LANGFUSE_SECRET_KEY", "").strip()
    base_url = os.getenv("LANGFUSE_BASE_URL", "").strip()
    if not (public_key and secret_key and base_url):
        logger.warning("Langfuse requires a public key, secret key and explicit base URL")
        return None
    try:
        from langfuse import Langfuse

        client = Langfuse(
            public_key=public_key,
            secret_key=secret_key,
            base_url=base_url,
            environment=os.getenv("LANGFUSE_TRACING_ENVIRONMENT") or "local",
            should_export_span=export_bc02_span,
        )
    except Exception:
        logger.warning("Could not initialize Langfuse tracing")
        return None
    # Short-lived commands flush on exit; long-lived processes can export in batches.
    atexit.register(flush, client)
    return client


class Observation:
    def __init__(self) -> None:
        self.span: LangfuseObservationWrapper | None = None
        self.failed = False

    def update(self, **fields: Any) -> None:
        if self.span is not None:
            try:
                self.span.update(**fields)
                self.failed |= fields.get("level") == "ERROR"
            except Exception:
                logger.warning("Could not update Langfuse observation")


@contextmanager
def observation(
    name: str,
    *,
    kind: Literal["span", "generation", "embedding", "retriever"] = "span",
    feature: str | None = None,
    version: str | None = None,
    model: str | None = None,
    session_id: str | None = None,
    metadata: dict[str, Any] | None = None,
    enabled: bool = True,
) -> Iterator[Observation]:
    """Accept only operational fields selected at the call site."""
    result = Observation()
    configured = os.getenv("LANGFUSE_TRACING_ENABLED", "").strip().lower() == "true"
    client = _client() if enabled and configured else None
    if client is None:
        yield result
        return
    contexts = ExitStack()
    try:
        from langfuse import propagate_attributes

        result.span = contexts.enter_context(
            client.start_as_current_observation(
                name=f"bc02.{name}", as_type=kind, version=version, metadata=metadata
            )
        )
        if model is not None:
            result.update(model=model)
        if feature or session_id:
            contexts.enter_context(
                propagate_attributes(
                    tags=[feature] if feature else None,
                    session_id=sha256(session_id.encode()).hexdigest() if session_id else None,
                )
            )
    except Exception:
        logger.warning("Could not start Langfuse observation")
    try:
        yield result
    except Exception:
        if not result.failed:
            result.update(level="ERROR", status_message="operation_failed")
        raise
    finally:
        # Closing without exception details prevents automatic message and stack capture.
        try:
            contexts.close()
        except Exception:
            logger.warning("Could not close Langfuse observation")
