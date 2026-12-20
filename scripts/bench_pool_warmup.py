#!/usr/bin/env python3
"""Benchmark first-burst latency after warm-up for async client pool defaults.

Compares the concurrency-sized default pool that ``CamundaAsyncClient`` uses
when ``CAMUNDA_WORKER_MAX_CONCURRENT_JOBS`` is set (see
``runtime/http_limits.py``) with the previous httpx default pool, and with the
rejected variant that pinned keep-alive to the pool size.

For each configuration and concurrency N, a fresh ``httpx.AsyncClient`` sends
one warm-up burst of N concurrent requests to a local HTTP server, then a
second ("first after warm-up") burst of N requests, timing that second burst.
The server adds a fixed per-request delay to model service time.

Run: ``uv run python scripts/bench_pool_warmup.py`` (no Camunda needed).
Results are recorded in ``docs/async-pool-warmup-benchmark.md``.
"""

from __future__ import annotations

import argparse
import asyncio
import importlib.util
import statistics
import sys
import time
from pathlib import Path
from typing import Any

import httpx

_spec = importlib.util.spec_from_file_location(
    "http_limits", Path(__file__).resolve().parent.parent / "runtime" / "http_limits.py"
)
assert _spec and _spec.loader
http_limits = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(http_limits)

RESPONSE = b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nContent-Type: text/plain\r\n\r\nok"


async def _handle(
    reader: asyncio.StreamReader, writer: asyncio.StreamWriter, delay: float
) -> None:
    try:
        while True:
            head = await reader.readuntil(b"\r\n\r\n")
            length = 0
            for line in head.split(b"\r\n"):
                if line.lower().startswith(b"content-length:"):
                    length = int(line.split(b":", 1)[1])
            if length:
                await reader.readexactly(length)
            await asyncio.sleep(delay)  # noqa: TID251 - real service time
            writer.write(RESPONSE)
            await writer.drain()
    except (asyncio.IncompleteReadError, ConnectionError):
        pass
    finally:
        writer.close()


def configs(n: int) -> dict[str, dict[str, Any]]:
    return {
        "httpx default (previous)": {},
        "concurrency-sized (current)": http_limits.apply_http_max_connections(
            None, None, n
        ),
        "keep-alive pinned (rejected)": {
            "limits": httpx.Limits(
                max_connections=n + 1, max_keepalive_connections=n + 1
            )
        },
    }


async def _burst(client: httpx.AsyncClient, url: str, n: int) -> float:
    start = time.perf_counter()
    responses = await asyncio.gather(
        *(client.post(url, content=b"{}") for _ in range(n))
    )
    for response in responses:
        response.raise_for_status()
    return time.perf_counter() - start


async def measure(url: str, n: int, args: dict[str, Any], idle: float) -> float:
    async with httpx.AsyncClient(trust_env=False, **args) as client:
        await _burst(client, url, n)  # warm-up
        if idle:
            await asyncio.sleep(idle)  # noqa: TID251 - real idle gap
        return await _burst(client, url, n)


async def main() -> int:
    p = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    p.add_argument("--concurrency", type=int, nargs="+", default=[1, 10, 32, 64])
    p.add_argument("--repeats", type=int, default=15)
    p.add_argument("--delay-ms", type=float, default=5.0)
    p.add_argument("--idle-ms", type=float, default=0.0)
    a = p.parse_args()

    server = await asyncio.start_server(
        lambda r, w: _handle(r, w, a.delay_ms / 1000), "127.0.0.1", 0, backlog=1024
    )
    port = server.sockets[0].getsockname()[1]
    url = f"http://127.0.0.1:{port}/v2/jobs/1/completion"
    print(
        f"python {sys.version.split()[0]}, httpx {httpx.__version__}, "
        f"server delay {a.delay_ms} ms, idle {a.idle_ms} ms, {a.repeats} repeats"
    )
    print("| N | configuration | limits | median first burst (ms) | p90 (ms) |")
    print("|---|---|---|---|---|")
    async with server:
        for n in a.concurrency:
            for name, args in configs(n).items():
                samples = sorted(
                    [
                        await measure(url, n, args, a.idle_ms / 1000) * 1000
                        for _ in range(a.repeats)
                    ]
                )
                lim = args.get("limits")
                lim_s = (
                    f"max={lim.max_connections}, keepalive={lim.max_keepalive_connections}"
                    if lim
                    else "max=100, keepalive=20"
                )
                p90 = samples[min(len(samples) - 1, int(len(samples) * 0.9))]
                print(
                    f"| {n} | {name} | {lim_s} | {statistics.median(samples):.1f} | {p90:.1f} |"
                )
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
