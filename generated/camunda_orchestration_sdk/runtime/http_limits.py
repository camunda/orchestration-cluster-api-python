from __future__ import annotations

from typing import Any

import httpx

#: httpx's default ``max_keepalive_connections`` (``httpx.Limits`` defaults to
#: unbounded when only ``max_connections`` is given, so pin the client default).
DEFAULT_MAX_KEEPALIVE_CONNECTIONS = 20


def apply_http_max_connections(
    httpx_args: dict[str, Any] | None,
    max_connections: int | None,
    default_max_connections: int | None = None,
) -> dict[str, Any]:
    """Apply the ``CAMUNDA_HTTP_MAX_CONNECTIONS`` pool limit to ``httpx_args``.

    When ``max_connections`` is set and the caller did not already supply an
    explicit ``limits`` entry in ``httpx_args``, an
    ``httpx.Limits(max_connections=N, max_keepalive_connections=N)`` is injected
    so both sync and async httpx clients cap their connection pool.

    Precedence: an explicit ``limits`` entry in ``httpx_args`` always wins over
    the configuration value. When ``max_connections`` is ``None`` the arguments
    are returned unchanged, unless ``default_max_connections`` is given.

    ``default_max_connections`` is the fallback pool size used when neither
    ``max_connections`` nor an explicit ``limits`` entry is set. The async
    client passes ``CAMUNDA_WORKER_MAX_CONCURRENT_JOBS`` here, so its pool (and
    admission bound) defaults to the configured concurrency. Only
    ``max_connections`` is changed in that case; keep-alive stays at httpx's
    default, because pinning keep-alive to the pool size slowed the first
    burst after warm-up in local measurements.
    """

    args = dict(httpx_args) if httpx_args else {}
    if "limits" in args:
        return args
    if max_connections is None:
        if default_max_connections is None:
            return args
        args["limits"] = httpx.Limits(
            max_connections=default_max_connections,
            max_keepalive_connections=DEFAULT_MAX_KEEPALIVE_CONNECTIONS,
        )
        return args
    args["limits"] = httpx.Limits(
        max_connections=max_connections,
        max_keepalive_connections=max_connections,
    )
    return args
