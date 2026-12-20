"""The database client's metrics, through the process's meter provider (no-op until the app sets one).

OpenTelemetry's database client metrics (`db.client.*`), from SQLAlchemy's own engine events.
Never a statement, a table or a URL as an attribute.
"""

import time
from typing import Any

from opentelemetry.metrics import get_meter
from sqlalchemy import event
from sqlalchemy.engine import Engine, ExceptionContext

from . import _statements

_meter = get_meter("app.database")

# Where a statement's start is kept between its events, on SQLAlchemy's per-statement context.
_START = "_db_metrics_start"
# Semconv's `db.client.*` duration buckets, 1 ms to 10 s.
_DURATION_BUCKETS = [0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1, 5, 10]

_operation_duration = _meter.create_histogram(
    "db.client.operation.duration",
    unit="s",
    description="Statements sent to the database, by kind and outcome.",
    explicit_bucket_boundaries_advisory=_DURATION_BUCKETS,
)


def _before_cursor_execute(
    _conn: Any, _cursor: Any, _statement: str, _parameters: Any, context: Any, _many: bool
) -> None:
    if context is not None:
        setattr(context, _START, time.perf_counter())


def _after_cursor_execute(
    _conn: Any, _cursor: Any, statement: str, _parameters: Any, context: Any, _many: bool
) -> None:
    start = getattr(context, _START, None)
    if start is not None:
        _operation_duration.record(
            time.perf_counter() - start,
            {**_statements.attributes, "db.operation.name": _statements.operation_name(context, statement)},
        )


def _handle_error(exception_context: ExceptionContext) -> None:
    # No start: the failure came before any statement was sent.
    context = exception_context.execution_context
    start = getattr(context, _START, None)
    if start is None or exception_context.statement is None:
        return
    error = exception_context.original_exception
    # SQLAlchemy reports a cancellation (`asyncio.CancelledError`) here too: it is not a failed statement.
    if not isinstance(error, Exception):
        return
    _operation_duration.record(
        time.perf_counter() - start,
        {
            **_statements.attributes,
            "db.operation.name": _statements.operation_name(context, exception_context.statement),
            **_statements.error_attributes(error),
        },
    )


def instrument(engine: Engine) -> None:
    """Record `engine`'s statements."""
    event.listen(engine, "before_cursor_execute", _before_cursor_execute)
    event.listen(engine, "after_cursor_execute", _after_cursor_execute)
    event.listen(engine, "handle_error", _handle_error)
    _statements.observe(engine)
