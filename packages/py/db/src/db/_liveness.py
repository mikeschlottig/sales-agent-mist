"""Discard a pooled connection the server already closed, at checkout and without a round trip.

For SQLite with NullPool, connections are not pooled, so this is a no-op. Kept for API compatibility.
"""

from sqlalchemy.engine import Engine


def discard_closed_on_checkout(engine: Engine) -> None:
    """No-op for SQLite (NullPool means no pooled connections to discard)."""
    pass
