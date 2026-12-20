"""The HTTP API mounted at ``/api``; child packages declare access rules."""

from fastapi import params

# Access rule for all routes under /api. Empty tuple means anonymous access.
# Add authentication dependencies here when needed.
dependencies: tuple[params.Depends, ...] = ()
