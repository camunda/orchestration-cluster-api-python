# Async client pool default: warm-up benchmark

Since #661, `CamundaAsyncClient` defaults its connection pool (and pool-admission
bound) to `CAMUNDA_WORKER_MAX_CONCURRENT_JOBS + 1` when neither
`CAMUNDA_HTTP_MAX_CONNECTIONS` nor an explicit `httpx_args["limits"]` is set,
and leaves keep-alive at the httpx default (20). This note records the
benchmark (#662) that checks this default does not regress the first burst
after warm-up, as an earlier variant that pinned keep-alive to the pool size did.

## Method

`scripts/bench_pool_warmup.py` starts a local HTTP/1.1 server with a fixed 5 ms
service delay. For each concurrency `N` and configuration it creates a fresh
`httpx.AsyncClient`, sends a warm-up burst of `N` concurrent requests, then
times the next burst of `N` requests. Each cell is the median (and p90) of 15
runs. No Camunda instance is needed:

```bash
uv run python scripts/bench_pool_warmup.py
```

Configurations:

- **httpx default (previous)**: no `limits` (max 100, keep-alive 20).
- **concurrency-sized (current)**: `apply_http_max_connections(None, None, N)`,
  i.e. max `N + 1`, keep-alive 20.
- **keep-alive pinned (rejected)**: max `N + 1`, keep-alive `N + 1`.

## Results

Python 3.14.7, httpx 0.28.1, macOS (Apple silicon), 5 ms server delay, no idle gap.

| N | configuration | limits | median first burst (ms) | p90 (ms) |
|---|---|---|---|---|
| 1 | httpx default (previous) | max=100, keepalive=20 | 7.0 | 7.2 |
| 1 | concurrency-sized (current) | max=2, keepalive=20 | 7.3 | 7.4 |
| 1 | keep-alive pinned (rejected) | max=2, keepalive=2 | 7.4 | 7.5 |
| 10 | httpx default (previous) | max=100, keepalive=20 | 12.8 | 15.0 |
| 10 | concurrency-sized (current) | max=11, keepalive=20 | 12.7 | 12.8 |
| 10 | keep-alive pinned (rejected) | max=11, keepalive=11 | 12.7 | 12.9 |
| 32 | httpx default (previous) | max=100, keepalive=20 | 65.6 | 70.7 |
| 32 | concurrency-sized (current) | max=33, keepalive=20 | 64.3 | 68.6 |
| 32 | keep-alive pinned (rejected) | max=33, keepalive=33 | 109.9 | 117.7 |
| 64 | httpx default (previous) | max=100, keepalive=20 | 143.8 | 146.5 |
| 64 | concurrency-sized (current) | max=65, keepalive=20 | 142.5 | 145.8 |
| 64 | keep-alive pinned (rejected) | max=65, keepalive=65 | 560.2 | 620.7 |

## Conclusion

The concurrency-sized default matches the previous httpx default within noise
at every concurrency measured: no warm-up regression. Pinning keep-alive to the
pool size reproduces the earlier regression (about 1.7x slower at N=32 and
about 4x at N=64), which confirms the decision to leave keep-alive at the httpx
default. Absolute numbers depend on the host; rerun the script to compare.
