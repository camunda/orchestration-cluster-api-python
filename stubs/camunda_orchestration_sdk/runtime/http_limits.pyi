from __future__ import annotations

from typing import Any

DEFAULT_MAX_KEEPALIVE_CONNECTIONS = 20
ACTIVATION_POLL_HEADROOM = 1

def apply_http_max_connections(
    httpx_args: dict[str, Any] | None,
    max_connections: int | None,
    default_max_connections: int | None = None,
) -> dict[str, Any]: ...
