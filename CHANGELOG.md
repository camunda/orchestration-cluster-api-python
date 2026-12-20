> **This file is no longer updated.** Release notes for later versions are on
> [GitHub Releases](https://github.com/camunda/orchestration-cluster-api-python/releases):
> releases no longer commit to the release branch (camunda/sdk-infra#157).

# CHANGELOG

<!-- version list -->

## v11.0.0-dev.43 (2026-12-19)

### Chores

- Bypass env proxies and check status in pool warm-up benchmark
  ([#664](https://github.com/camunda/orchestration-cluster-api-python/pull/664),
  [`1212c1b`](https://github.com/camunda/orchestration-cluster-api-python/commit/1212c1bab8221cad6b7378406c3930d74d1e8af5))

- Satisfy ty in pool warm-up benchmark
  ([#664](https://github.com/camunda/orchestration-cluster-api-python/pull/664),
  [`1212c1b`](https://github.com/camunda/orchestration-cluster-api-python/commit/1212c1bab8221cad6b7378406c3930d74d1e8af5))

### Performance Improvements

- Benchmark warm-up of the concurrency-sized async pool default
  ([#664](https://github.com/camunda/orchestration-cluster-api-python/pull/664),
  [`1212c1b`](https://github.com/camunda/orchestration-cluster-api-python/commit/1212c1bab8221cad6b7378406c3930d74d1e8af5))


## v11.0.0-dev.42 (2026-12-19)

### Chores

- Reserve a pool slot for the activation long poll in the concurrency default
  ([#661](https://github.com/camunda/orchestration-cluster-api-python/pull/661),
  [`7f5cc5d`](https://github.com/camunda/orchestration-cluster-api-python/commit/7f5cc5d2722e9f1d1cda2c6109f23f7528adc3dd))

- **generation**: Regenerate SDK for activation long-poll pool headroom
  ([#661](https://github.com/camunda/orchestration-cluster-api-python/pull/661),
  [`7f5cc5d`](https://github.com/camunda/orchestration-cluster-api-python/commit/7f5cc5d2722e9f1d1cda2c6109f23f7528adc3dd))

- **generation**: Regenerate SDK for concurrency-sized async pool default
  ([#661](https://github.com/camunda/orchestration-cluster-api-python/pull/661),
  [`7f5cc5d`](https://github.com/camunda/orchestration-cluster-api-python/commit/7f5cc5d2722e9f1d1cda2c6109f23f7528adc3dd))

### Documentation

- **conformance**: Record behaviour tier evidence for job command retries
  ([#659](https://github.com/camunda/orchestration-cluster-api-python/pull/659),
  [`00c4e7c`](https://github.com/camunda/orchestration-cluster-api-python/commit/00c4e7c3a2a2fb01ea29930c5de5883b23ecd93a))

### Performance Improvements

- Default the async client's pool size to the configured concurrency
  ([#661](https://github.com/camunda/orchestration-cluster-api-python/pull/661),
  [`7f5cc5d`](https://github.com/camunda/orchestration-cluster-api-python/commit/7f5cc5d2722e9f1d1cda2c6109f23f7528adc3dd))


## v11.0.0-dev.41 (2026-12-19)

### Chores

- **deps**: Update actions/create-github-app-token action to v3.5.0
  ([#658](https://github.com/camunda/orchestration-cluster-api-python/pull/658),
  [`9db84e3`](https://github.com/camunda/orchestration-cluster-api-python/commit/9db84e3a2de2bc57c6104f902e4cb332174692e2))

- **generation**: Regenerate SDK for contract kernel port to Ada main
  ([#660](https://github.com/camunda/orchestration-cluster-api-python/pull/660),
  [`7d410cc`](https://github.com/camunda/orchestration-cluster-api-python/commit/7d410cc6fa0ff6c39735333623b3aca2162bafe0))

- **generation**: Update generated SDK [skip ci]
  ([`9454e08`](https://github.com/camunda/orchestration-cluster-api-python/commit/9454e08f817e81d707dc212155a43965784d1f73))

- **generation**: Update generated SDK [skip ci]
  ([`0207141`](https://github.com/camunda/orchestration-cluster-api-python/commit/0207141ecf599cedb16f98eb8e53db0cc3358b19))

### Features

- **runtime**: Port contract kernel to Ada main and re-vendor traces
  ([#660](https://github.com/camunda/orchestration-cluster-api-python/pull/660),
  [`7d410cc`](https://github.com/camunda/orchestration-cluster-api-python/commit/7d410cc6fa0ff6c39735333623b3aca2162bafe0))


## v11.0.0-dev.40 (2026-12-17)

### Bug Fixes

- Keep pool admission rejections local and size capacity from real pools
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **hooks**: Default processName that older gateways omit in deployment and create-instance results
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **runtime**: Bound lease-gated job command retries' pool admission and keep caller cancellation
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **runtime**: Bound pool admission by the timeout set via with_timeout
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **runtime**: Bound pool admission wait by the eventual-consistency deadline
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **runtime**: Expire pool admission on the caller's injected clock
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **runtime**: Propagate a failed queued pool acquisition instead of admitting
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **runtime**: Re-check the WAIT deadline after a queued admission resumes
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **runtime**: Reject pool permits acquired after the caller deadline
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **runtime**: Release permits of cancelled admission waiters and never advance injected clocks
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

### Chores

- Drop new Any escape hatches in pool admission runtime
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **generation**: Regenerate SDK for admission cancellation and clock fixes
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **generation**: Regenerate SDK for consistency-bounded pool admission
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **generation**: Regenerate SDK for failed queued acquisition propagation
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **generation**: Regenerate SDK for HTTP/1.1-only admission docs
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **generation**: Regenerate SDK for injected-clock admission deadline
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **generation**: Regenerate SDK for late-resumed pool permit rejection
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **generation**: Regenerate SDK for lease-bounded admission and cancellation propagation
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **generation**: Regenerate SDK for pool admission bound
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **generation**: Regenerate SDK for pool admission escape-hatch cleanup
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **generation**: Regenerate SDK for pool admission review fixes
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **generation**: Regenerate SDK for pool admission typing fix
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **generation**: Regenerate SDK for pool wait timeout docs fix
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **generation**: Regenerate SDK for WAIT deadline re-check after queued admission
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **generation**: Regenerate SDK for with_timeout admission bound
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **generation**: Update generated SDK [skip ci]
  ([`05674c3`](https://github.com/camunda/orchestration-cluster-api-python/commit/05674c3f7fb53a14da331cc59951286dfb3dbe6c))

- **runtime**: Drop Any from pool admission abandon helper
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

### Documentation

- Point pool wait timeout default at the client timeout argument
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- State that pool admission bounds HTTP/1.1 capacity only
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

### Performance Improvements

- Bound async client in-flight calls to the httpx pool capacity
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

### Testing

- **runtime**: Assert no request queues inside httpcore pool under 1,000 concurrent calls
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))

- **runtime**: Replace wall-clock throughput gate with deterministic in-flight bound check
  ([#647](https://github.com/camunda/orchestration-cluster-api-python/pull/647),
  [`3dcf6f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dcf6f3ae8bd7d5f828b96aca66de6bf154e7c7c))


## v11.0.0-dev.39 (2026-12-17)

### Bug Fixes

- Declare BackpressureError attributes for stubs
  ([#637](https://github.com/camunda/orchestration-cluster-api-python/pull/637),
  [`8c433a4`](https://github.com/camunda/orchestration-cluster-api-python/commit/8c433a41a161e4bcc47cba0e9998d7ad8676308d))

- Restrict initiation fail-fast to http 429 and 503
  ([#637](https://github.com/camunda/orchestration-cluster-api-python/pull/637),
  [`8c433a4`](https://github.com/camunda/orchestration-cluster-api-python/commit/8c433a41a161e4bcc47cba0e9998d7ad8676308d))

- **examples**: Add a getCase example
  ([#648](https://github.com/camunda/orchestration-cluster-api-python/pull/648),
  [`53aadee`](https://github.com/camunda/orchestration-cluster-api-python/commit/53aadeebd4246a7ec987558ebe33ec88722f345f))

### Chores

- **deps**: Update actions/upload-pages-artifact action to v5.0.1
  ([#650](https://github.com/camunda/orchestration-cluster-api-python/pull/650),
  [`51802df`](https://github.com/camunda/orchestration-cluster-api-python/commit/51802dfe65afc5077b11f3113d4fcfd1eaea4de2))

- **deps**: Update camunda/sdk-infra digest to 1fb40f1
  ([#622](https://github.com/camunda/orchestration-cluster-api-python/pull/622),
  [`f6716c8`](https://github.com/camunda/orchestration-cluster-api-python/commit/f6716c8f0678b7689f2f55d2f25defcd7b9c44f5))

- **deps**: Update camunda/sdk-infra digest to 49adcac
  ([#625](https://github.com/camunda/orchestration-cluster-api-python/pull/625),
  [`dd380fe`](https://github.com/camunda/orchestration-cluster-api-python/commit/dd380fe27c056ba08a97e459e84d50187fec6dec))

- **generation**: Regenerate SDK for 429/503-only initiation fail-fast
  ([#637](https://github.com/camunda/orchestration-cluster-api-python/pull/637),
  [`8c433a4`](https://github.com/camunda/orchestration-cluster-api-python/commit/8c433a41a161e4bcc47cba0e9998d7ad8676308d))

- **generation**: Regenerate SDK for BackpressureError attribute annotations
  ([#637](https://github.com/camunda/orchestration-cluster-api-python/pull/637),
  [`8c433a4`](https://github.com/camunda/orchestration-cluster-api-python/commit/8c433a41a161e4bcc47cba0e9998d7ad8676308d))

- **generation**: Regenerate SDK for initiation fail-fast on backpressure
  ([#637](https://github.com/camunda/orchestration-cluster-api-python/pull/637),
  [`8c433a4`](https://github.com/camunda/orchestration-cluster-api-python/commit/8c433a41a161e4bcc47cba0e9998d7ad8676308d))

- **generation**: Update generated SDK [skip ci]
  ([`9e3a0b7`](https://github.com/camunda/orchestration-cluster-api-python/commit/9e3a0b79e4890bfd8d0e84ac046c77b2400d3e6d))

### Continuous Integration

- Analyse release failures and reply in the slack thread
  ([#620](https://github.com/camunda/orchestration-cluster-api-python/pull/620),
  [`34ee36a`](https://github.com/camunda/orchestration-cluster-api-python/commit/34ee36a2bba2bc75e901f9b44b84de0ec831c725))

- Declare the agent settings once in .github/sdk-agent.yml
  ([#620](https://github.com/camunda/orchestration-cluster-api-python/pull/620),
  [`34ee36a`](https://github.com/camunda/orchestration-cluster-api-python/commit/34ee36a2bba2bc75e901f9b44b84de0ec831c725))

### Features

- **retry**: Fail fast on 429/503 for initiating calls, opt-in retry
  ([#637](https://github.com/camunda/orchestration-cluster-api-python/pull/637),
  [`8c433a4`](https://github.com/camunda/orchestration-cluster-api-python/commit/8c433a41a161e4bcc47cba0e9998d7ad8676308d))

### Testing

- Add get_case example for example coverage
  ([#637](https://github.com/camunda/orchestration-cluster-api-python/pull/637),
  [`8c433a4`](https://github.com/camunda/orchestration-cluster-api-python/commit/8c433a41a161e4bcc47cba0e9998d7ad8676308d))


## v11.0.0-dev.38 (2026-12-15)

### Bug Fixes

- Keep operation results out of the shared retry helper's return value
  ([#619](https://github.com/camunda/orchestration-cluster-api-python/pull/619),
  [`4e3bc08`](https://github.com/camunda/orchestration-cluster-api-python/commit/4e3bc0884287d0eae8df48a36eac014f58127a96))

- **retry**: Bound consistency-enabled calls and leave activation retries to the worker
  ([#614](https://github.com/camunda/orchestration-cluster-api-python/pull/614),
  [`e9864c6`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9864c61adc60a32847eda3865ebcde14c936477))

- **retry**: Recheck consistency deadline after admission before each attempt
  ([#614](https://github.com/camunda/orchestration-cluster-api-python/pull/614),
  [`e9864c6`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9864c61adc60a32847eda3865ebcde14c936477))

- **retry**: Record 429 backpressure before releasing the attempt permit
  ([#614](https://github.com/camunda/orchestration-cluster-api-python/pull/614),
  [`e9864c6`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9864c61adc60a32847eda3865ebcde14c936477))

- **retry**: Record retried not-applied failures before releasing the attempt permit
  ([#614](https://github.com/camunda/orchestration-cluster-api-python/pull/614),
  [`e9864c6`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9864c61adc60a32847eda3865ebcde14c936477))

- **retry**: Stop http retries at the consistency deadline and never retry multipart uploads
  ([#614](https://github.com/camunda/orchestration-cluster-api-python/pull/614),
  [`e9864c6`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9864c61adc60a32847eda3865ebcde14c936477))

- **retry**: Take a backpressure permit per http attempt, not across the retry loop
  ([#614](https://github.com/camunda/orchestration-cluster-api-python/pull/614),
  [`e9864c6`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9864c61adc60a32847eda3865ebcde14c936477))

- **worker**: Bound job command retries by the http retry budget and retry not-applied calls
  ([#614](https://github.com/camunda/orchestration-cluster-api-python/pull/614),
  [`e9864c6`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9864c61adc60a32847eda3865ebcde14c936477))

### Chores

- Format retry tests ([#614](https://github.com/camunda/orchestration-cluster-api-python/pull/614),
  [`e9864c6`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9864c61adc60a32847eda3865ebcde14c936477))

- **deps**: Update camunda/sdk-infra digest to 4e1b12d
  ([#616](https://github.com/camunda/orchestration-cluster-api-python/pull/616),
  [`31e367e`](https://github.com/camunda/orchestration-cluster-api-python/commit/31e367ec60ac655fb6019941a5b67677937aecbd))

- **deps**: Update dependency camunda-schema-bundler to v2.8.0
  ([#613](https://github.com/camunda/orchestration-cluster-api-python/pull/613),
  [`daa3d1c`](https://github.com/camunda/orchestration-cluster-api-python/commit/daa3d1c2272156c72b73574518ceb86bece3c693))

- **generation**: Regenerate SDK for 429 recording before permit release
  ([#614](https://github.com/camunda/orchestration-cluster-api-python/pull/614),
  [`e9864c6`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9864c61adc60a32847eda3865ebcde14c936477))

- **generation**: Regenerate SDK for bounded consistency retries
  ([#614](https://github.com/camunda/orchestration-cluster-api-python/pull/614),
  [`e9864c6`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9864c61adc60a32847eda3865ebcde14c936477))

- **generation**: Regenerate SDK for deadline-bounded retries and single-attempt uploads
  ([#614](https://github.com/camunda/orchestration-cluster-api-python/pull/614),
  [`e9864c6`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9864c61adc60a32847eda3865ebcde14c936477))

- **generation**: Regenerate SDK for http retry budget
  ([#614](https://github.com/camunda/orchestration-cluster-api-python/pull/614),
  [`e9864c6`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9864c61adc60a32847eda3865ebcde14c936477))

- **generation**: Regenerate SDK for per-attempt backpressure permits
  ([#614](https://github.com/camunda/orchestration-cluster-api-python/pull/614),
  [`e9864c6`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9864c61adc60a32847eda3865ebcde14c936477))

- **generation**: Regenerate SDK for post-admission consistency deadline check
  ([#614](https://github.com/camunda/orchestration-cluster-api-python/pull/614),
  [`e9864c6`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9864c61adc60a32847eda3865ebcde14c936477))

- **generation**: Regenerate SDK for retried not-applied recording before permit release
  ([#614](https://github.com/camunda/orchestration-cluster-api-python/pull/614),
  [`e9864c6`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9864c61adc60a32847eda3865ebcde14c936477))

- **generation**: Update generated SDK [skip ci]
  ([`711f7db`](https://github.com/camunda/orchestration-cluster-api-python/commit/711f7dbde949081c90a23cbedb4cb192b7a62810))

### Continuous Integration

- Let the release failure slack message say what failed
  ([#603](https://github.com/camunda/orchestration-cluster-api-python/pull/603),
  [`9a8d8d4`](https://github.com/camunda/orchestration-cluster-api-python/commit/9a8d8d4d19d0e6d1a354a169550c5924dcbff2da))

### Testing

- Clear all CAMUNDA_/ZEEBE_ env vars in acceptance tests
  ([#614](https://github.com/camunda/orchestration-cluster-api-python/pull/614),
  [`e9864c6`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9864c61adc60a32847eda3865ebcde14c936477))


## v11.0.0-dev.37 (2026-12-14)

### Bug Fixes

- **gen**: Decode polymorphic values by their discriminator
  ([#607](https://github.com/camunda/orchestration-cluster-api-python/pull/607),
  [`648893e`](https://github.com/camunda/orchestration-cluster-api-python/commit/648893ed01ebfbc4a85aaf171780876b7c7c0453))

### Chores

- Run the discriminator guard on inlined unions too
  ([#607](https://github.com/camunda/orchestration-cluster-api-python/pull/607),
  [`648893e`](https://github.com/camunda/orchestration-cluster-api-python/commit/648893ed01ebfbc4a85aaf171780876b7c7c0453))

- **deps**: Pin dependencies
  ([#577](https://github.com/camunda/orchestration-cluster-api-python/pull/577),
  [`1278b24`](https://github.com/camunda/orchestration-cluster-api-python/commit/1278b24e2a0428fe7d267cfe0ab9d581f698c3ad))

- **deps**: Update actions/checkout action to v6.1.0
  ([#582](https://github.com/camunda/orchestration-cluster-api-python/pull/582),
  [`a53d060`](https://github.com/camunda/orchestration-cluster-api-python/commit/a53d06079f79baa1379fc2d1193b2564ca852b61))

- **deps**: Update actions/create-github-app-token action to v3.4.0
  ([#583](https://github.com/camunda/orchestration-cluster-api-python/pull/583),
  [`33bade9`](https://github.com/camunda/orchestration-cluster-api-python/commit/33bade9eceb0eaa30009ef7db39e2819b5356906))

- **deps**: Update actions/dependency-review-action action to v5.0.1
  ([#578](https://github.com/camunda/orchestration-cluster-api-python/pull/578),
  [`3c72f23`](https://github.com/camunda/orchestration-cluster-api-python/commit/3c72f23d48014c277f72569c1b17df7135e1a5ba))

- **deps**: Update actions/deploy-pages action to v5.0.1
  ([#579](https://github.com/camunda/orchestration-cluster-api-python/pull/579),
  [`b10443e`](https://github.com/camunda/orchestration-cluster-api-python/commit/b10443eedd7e6863ece36c87259af9b32918ce14))

- **deps**: Update actions/download-artifact action to v8.0.2
  ([#580](https://github.com/camunda/orchestration-cluster-api-python/pull/580),
  [`9ef9675`](https://github.com/camunda/orchestration-cluster-api-python/commit/9ef9675ec6a92fa72c7590d143881fb12173e05f))

- **deps**: Update actions/setup-python action to v6.3.0
  ([#584](https://github.com/camunda/orchestration-cluster-api-python/pull/584),
  [`cdcbad8`](https://github.com/camunda/orchestration-cluster-api-python/commit/cdcbad802684773486fe4801b621026be5bff536))

- **deps**: Update actions/upload-artifact action to v7.0.2
  ([#581](https://github.com/camunda/orchestration-cluster-api-python/pull/581),
  [`82c55e7`](https://github.com/camunda/orchestration-cluster-api-python/commit/82c55e711769cff577acebdf791d1b0ab4123aed))

- **deps**: Update astral-sh/setup-uv action to v7.6.0
  ([#585](https://github.com/camunda/orchestration-cluster-api-python/pull/585),
  [`ec90764`](https://github.com/camunda/orchestration-cluster-api-python/commit/ec90764bcb8a35aaf52f230108920bafaa9c5a2b))

- **deps**: Update camunda/sdk-infra action to v1.19.0
  ([#586](https://github.com/camunda/orchestration-cluster-api-python/pull/586),
  [`1c6bd05`](https://github.com/camunda/orchestration-cluster-api-python/commit/1c6bd05e505b147e6170e8a74d2a3a0130312919))

- **deps**: Update camunda/sdk-infra digest to 22f75a2
  ([#599](https://github.com/camunda/orchestration-cluster-api-python/pull/599),
  [`f32a874`](https://github.com/camunda/orchestration-cluster-api-python/commit/f32a874337c34d3e92f7fe7dcf0b07d6b3ec78c5))

- **deps**: Update camunda/sdk-infra digest to 7630ca5
  ([#596](https://github.com/camunda/orchestration-cluster-api-python/pull/596),
  [`7eb7d0c`](https://github.com/camunda/orchestration-cluster-api-python/commit/7eb7d0c387ac487ddc71471bfac8e2149f3fc755))

- **deps**: Update camunda/sdk-infra digest to be7dff4
  ([#605](https://github.com/camunda/orchestration-cluster-api-python/pull/605),
  [`3e267b9`](https://github.com/camunda/orchestration-cluster-api-python/commit/3e267b91e17e15ff3858fb5fc976ad0abfbeaba6))

- **deps**: Update dependency camunda-schema-bundler to v2.7.0
  ([#602](https://github.com/camunda/orchestration-cluster-api-python/pull/602),
  [`c4e5730`](https://github.com/camunda/orchestration-cluster-api-python/commit/c4e5730c685e4bcb2e8724b314300e12291979e4))

- **generation**: Regenerate SDK for discriminator dispatch
  ([#607](https://github.com/camunda/orchestration-cluster-api-python/pull/607),
  [`648893e`](https://github.com/camunda/orchestration-cluster-api-python/commit/648893ed01ebfbc4a85aaf171780876b7c7c0453))

- **generation**: Update generated SDK [skip ci]
  ([`ff8449b`](https://github.com/camunda/orchestration-cluster-api-python/commit/ff8449b2a74399017bfd2cfbcd0230517da3e8ec))

- **generation**: Update generated SDK [skip ci]
  ([`9b3588d`](https://github.com/camunda/orchestration-cluster-api-python/commit/9b3588db602cd1b0849f8f9a55c6085d64c265dd))

### Continuous Integration

- Pin camunda/sdk-infra to the v1 commit and let renovate follow v1
  ([#595](https://github.com/camunda/orchestration-cluster-api-python/pull/595),
  [`be7af78`](https://github.com/camunda/orchestration-cluster-api-python/commit/be7af789110ff132ea6a55b55483a02a93ab5f54))

- Pin GitHub Action digests and pause HashiCorp updates
  ([`9e010dc`](https://github.com/camunda/orchestration-cluster-api-python/commit/9e010dcd6d6d2ccd08d791e193aa3689ac91b72d))

- Pin hashicorp/vault-action to a commit SHA
  ([`d8513ff`](https://github.com/camunda/orchestration-cluster-api-python/commit/d8513ff081c1497d017843023d5ec13377103a47))

- Pin pypa/gh-action-pypi-publish to a commit SHA
  ([`64e5e71`](https://github.com/camunda/orchestration-cluster-api-python/commit/64e5e713738e9727cd38c842a9ae324bafbc96a6))

### Testing

- Skip the probe check where the SDK has no probe API
  ([#607](https://github.com/camunda/orchestration-cluster-api-python/pull/607),
  [`648893e`](https://github.com/camunda/orchestration-cluster-api-python/commit/648893ed01ebfbc4a85aaf171780876b7c7c0453))


## v11.0.0-dev.36 (2026-12-08)

### Chores

- **generation**: Inject case search example into client docs
  ([#575](https://github.com/camunda/orchestration-cluster-api-python/pull/575),
  [`be02d98`](https://github.com/camunda/orchestration-cluster-api-python/commit/be02d9828c947affcec11c7e0e0ceffe76c6bac3))

- **generation**: Regenerate SDK for case search
  ([#575](https://github.com/camunda/orchestration-cluster-api-python/pull/575),
  [`be02d98`](https://github.com/camunda/orchestration-cluster-api-python/commit/be02d9828c947affcec11c7e0e0ceffe76c6bac3))

- **generation**: Update generated SDK [skip ci]
  ([`1cb620b`](https://github.com/camunda/orchestration-cluster-api-python/commit/1cb620b460009c1bc51f91608be26b54fba03bb6))

### Documentation

- **examples**: Add case search example
  ([#575](https://github.com/camunda/orchestration-cluster-api-python/pull/575),
  [`be02d98`](https://github.com/camunda/orchestration-cluster-api-python/commit/be02d9828c947affcec11c7e0e0ceffe76c6bac3))

### Features

- Add example coverage for searchCases
  ([#575](https://github.com/camunda/orchestration-cluster-api-python/pull/575),
  [`be02d98`](https://github.com/camunda/orchestration-cluster-api-python/commit/be02d9828c947affcec11c7e0e0ceffe76c6bac3))


## v11.0.0-dev.35 (2026-12-08)

### Bug Fixes

- **runtime**: Balance tokenless releases and read the clock under the lock
  ([#573](https://github.com/camunda/orchestration-cluster-api-python/pull/573),
  [`9d9223e`](https://github.com/camunda/orchestration-cluster-api-python/commit/9d9223ea94180007b6d6dca4712cfb75afe63188))

- **runtime**: Bound tokenless substitution to permits live at the time
  ([#573](https://github.com/camunda/orchestration-cluster-api-python/pull/573),
  [`9d9223e`](https://github.com/camunda/orchestration-cluster-api-python/commit/9d9223ea94180007b6d6dca4712cfb75afe63188))

- **runtime**: Follow transitive substitution chains on token release
  ([#573](https://github.com/camunda/orchestration-cluster-api-python/pull/573),
  [`9d9223e`](https://github.com/camunda/orchestration-cluster-api-python/commit/9d9223ea94180007b6d6dca4712cfb75afe63188))

- **runtime**: Keep substitution chains independent of token lifetime
  ([#573](https://github.com/camunda/orchestration-cluster-api-python/pull/573),
  [`9d9223e`](https://github.com/camunda/orchestration-cluster-api-python/commit/9d9223ea94180007b6d6dca4712cfb75afe63188))

- **runtime**: Make permit release idempotent, ungate legacy, reject zero job capacity
  ([#573](https://github.com/camunda/orchestration-cluster-api-python/pull/573),
  [`9d9223e`](https://github.com/camunda/orchestration-cluster-api-python/commit/9d9223ea94180007b6d6dca4712cfb75afe63188))

- **runtime**: Report retry exhaustion at the kernel attempt cap
  ([#573](https://github.com/camunda/orchestration-cluster-api-python/pull/573),
  [`9d9223e`](https://github.com/camunda/orchestration-cluster-api-python/commit/9d9223ea94180007b6d6dca4712cfb75afe63188))

- **runtime**: Track displaced tokens through the substitution chain weakly
  ([#573](https://github.com/camunda/orchestration-cluster-api-python/pull/573),
  [`9d9223e`](https://github.com/camunda/orchestration-cluster-api-python/commit/9d9223ea94180007b6d6dca4712cfb75afe63188))

### Chores

- **generation**: Regenerate SDK for balanced tokenless release
  ([#573](https://github.com/camunda/orchestration-cluster-api-python/pull/573),
  [`9d9223e`](https://github.com/camunda/orchestration-cluster-api-python/commit/9d9223ea94180007b6d6dca4712cfb75afe63188))

- **generation**: Regenerate SDK for bounded substitution candidates
  ([#573](https://github.com/camunda/orchestration-cluster-api-python/pull/573),
  [`9d9223e`](https://github.com/camunda/orchestration-cluster-api-python/commit/9d9223ea94180007b6d6dca4712cfb75afe63188))

- **generation**: Regenerate SDK for idempotent permit release
  ([#573](https://github.com/camunda/orchestration-cluster-api-python/pull/573),
  [`9d9223e`](https://github.com/camunda/orchestration-cluster-api-python/commit/9d9223ea94180007b6d6dca4712cfb75afe63188))

- **generation**: Regenerate SDK for retry exhaustion at the attempt cap
  ([#573](https://github.com/camunda/orchestration-cluster-api-python/pull/573),
  [`9d9223e`](https://github.com/camunda/orchestration-cluster-api-python/commit/9d9223ea94180007b6d6dca4712cfb75afe63188))

- **generation**: Regenerate SDK for slot-based substitution chains
  ([#573](https://github.com/camunda/orchestration-cluster-api-python/pull/573),
  [`9d9223e`](https://github.com/camunda/orchestration-cluster-api-python/commit/9d9223ea94180007b6d6dca4712cfb75afe63188))

- **generation**: Regenerate SDK for the contract kernel
  ([#573](https://github.com/camunda/orchestration-cluster-api-python/pull/573),
  [`9d9223e`](https://github.com/camunda/orchestration-cluster-api-python/commit/9d9223ea94180007b6d6dca4712cfb75afe63188))

- **generation**: Regenerate SDK for transitive substitution chains
  ([#573](https://github.com/camunda/orchestration-cluster-api-python/pull/573),
  [`9d9223e`](https://github.com/camunda/orchestration-cluster-api-python/commit/9d9223ea94180007b6d6dca4712cfb75afe63188))

- **generation**: Regenerate SDK for weak substitution chain
  ([#573](https://github.com/camunda/orchestration-cluster-api-python/pull/573),
  [`9d9223e`](https://github.com/camunda/orchestration-cluster-api-python/commit/9d9223ea94180007b6d6dca4712cfb75afe63188))

- **generation**: Update generated SDK [skip ci]
  ([`3736ea0`](https://github.com/camunda/orchestration-cluster-api-python/commit/3736ea000af84237f125f625e41ac65356e3229f))

- **generation**: Update generated SDK [skip ci]
  ([`86999e8`](https://github.com/camunda/orchestration-cluster-api-python/commit/86999e8be4024a41a41518346fd3b9e7e95d1efa))

- **publish**: Match only branch-movement push rejections
  ([#570](https://github.com/camunda/orchestration-cluster-api-python/pull/570),
  [`07e7d66`](https://github.com/camunda/orchestration-cluster-api-python/commit/07e7d6647a7e108201c487aa66fc24258a0b75b1))

- **publish**: Treat a lost ref-update race as a rejected regen push
  ([#570](https://github.com/camunda/orchestration-cluster-api-python/pull/570),
  [`07e7d66`](https://github.com/camunda/orchestration-cluster-api-python/commit/07e7d6647a7e108201c487aa66fc24258a0b75b1))

- **publish**: Verify a successor run before standing down on a rejected push
  ([#570](https://github.com/camunda/orchestration-cluster-api-python/pull/570),
  [`07e7d66`](https://github.com/camunda/orchestration-cluster-api-python/commit/07e7d6647a7e108201c487aa66fc24258a0b75b1))

### Continuous Integration

- Enforce the release security gate
  ([#567](https://github.com/camunda/orchestration-cluster-api-python/pull/567),
  [`e2371dc`](https://github.com/camunda/orchestration-cluster-api-python/commit/e2371dcb6637ed243742d9b737fad3ba4d2f32e6))

- **publish**: Push the regeneration commit fast-forward only
  ([#570](https://github.com/camunda/orchestration-cluster-api-python/pull/570),
  [`07e7d66`](https://github.com/camunda/orchestration-cluster-api-python/commit/07e7d6647a7e108201c487aa66fc24258a0b75b1))

### Documentation

- Document business id completion rejection rules
  ([#564](https://github.com/camunda/orchestration-cluster-api-python/pull/564),
  [`0ab3fbc`](https://github.com/camunda/orchestration-cluster-api-python/commit/0ab3fbcc07d90792b0e53cbebe15f469ef6ec241))

### Features

- **runtime**: Extract the contract kernel and replay the golden traces
  ([#573](https://github.com/camunda/orchestration-cluster-api-python/pull/573),
  [`9d9223e`](https://github.com/camunda/orchestration-cluster-api-python/commit/9d9223ea94180007b6d6dca4712cfb75afe63188))

### Testing

- Silence ty on the clock spy assignment
  ([#573](https://github.com/camunda/orchestration-cluster-api-python/pull/573),
  [`9d9223e`](https://github.com/camunda/orchestration-cluster-api-python/commit/9d9223ea94180007b6d6dca4712cfb75afe63188))

- **worker**: Add spec-driven field coverage test for job surfaces
  ([#564](https://github.com/camunda/orchestration-cluster-api-python/pull/564),
  [`0ab3fbc`](https://github.com/camunda/orchestration-cluster-api-python/commit/0ab3fbcc07d90792b0e53cbebe15f469ef6ec241))

- **worker**: Assert full request bodies and cover sync job client helpers
  ([#564](https://github.com/camunda/orchestration-cluster-api-python/pull/564),
  [`0ab3fbc`](https://github.com/camunda/orchestration-cluster-api-python/commit/0ab3fbcc07d90792b0e53cbebe15f469ef6ec241))

- **worker**: Spec-driven field coverage test for job surfaces
  ([#564](https://github.com/camunda/orchestration-cluster-api-python/pull/564),
  [`0ab3fbc`](https://github.com/camunda/orchestration-cluster-api-python/commit/0ab3fbcc07d90792b0e53cbebe15f469ef6ec241))


## v11.0.0-dev.34 (2026-12-07)

### Bug Fixes

- Check unicode pin at generation time and keep spec patterns in fallback
  ([#558](https://github.com/camunda/orchestration-cluster-api-python/pull/558),
  [`c42e8ea`](https://github.com/camunda/orchestration-cluster-api-python/commit/c42e8ea67401231b60398b9d0b5bc97a41f4b371))

- Keep literal leading caret literal in unicode class remainder
  ([#558](https://github.com/camunda/orchestration-cluster-api-python/pull/558),
  [`c42e8ea`](https://github.com/camunda/orchestration-cluster-api-python/commit/c42e8ea67401231b60398b9d0b5bc97a41f4b371))

- Pin unicode version and report spec pattern in semantic type errors
  ([#558](https://github.com/camunda/orchestration-cluster-api-python/pull/558),
  [`c42e8ea`](https://github.com/camunda/orchestration-cluster-api-python/commit/c42e8ea67401231b60398b9d0b5bc97a41f4b371))

- Precise unicode regex translation and least-privilege workflow permissions
  ([#558](https://github.com/camunda/orchestration-cluster-api-python/pull/558),
  [`c42e8ea`](https://github.com/camunda/orchestration-cluster-api-python/commit/c42e8ea67401231b60398b9d0b5bc97a41f4b371))

- Preserve negated character class semantics in unicode regex translation
  ([#558](https://github.com/camunda/orchestration-cluster-api-python/pull/558),
  [`c42e8ea`](https://github.com/camunda/orchestration-cluster-api-python/commit/c42e8ea67401231b60398b9d0b5bc97a41f4b371))

- Translate unicode property escapes precisely in semantic type patterns
  ([#558](https://github.com/camunda/orchestration-cluster-api-python/pull/558),
  [`c42e8ea`](https://github.com/camunda/orchestration-cluster-api-python/commit/c42e8ea67401231b60398b9d0b5bc97a41f4b371))

- Translate unicode property escapes to exact category ranges
  ([#558](https://github.com/camunda/orchestration-cluster-api-python/pull/558),
  [`c42e8ea`](https://github.com/camunda/orchestration-cluster-api-python/commit/c42e8ea67401231b60398b9d0b5bc97a41f4b371))

- Treat escaped brackets and backslashes as literals in unicode regex translation
  ([#558](https://github.com/camunda/orchestration-cluster-api-python/pull/558),
  [`c42e8ea`](https://github.com/camunda/orchestration-cluster-api-python/commit/c42e8ea67401231b60398b9d0b5bc97a41f4b371))

- **generation**: Rewrite openapi-python-client 0.30 httpx2 imports to httpx
  ([#390](https://github.com/camunda/orchestration-cluster-api-python/pull/390),
  [`367ff58`](https://github.com/camunda/orchestration-cluster-api-python/commit/367ff58f6e733c340ac714e4f4d6d3eeaca0e06c))

- **tls**: Classify RSA-PSS keys and test CA injection via SDK clients
  ([#560](https://github.com/camunda/orchestration-cluster-api-python/pull/560),
  [`cbb7090`](https://github.com/camunda/orchestration-cluster-api-python/commit/cbb709060e19273a771e4fd62e68c33bfc9214a6))

- **tls**: Detect P-256 keys encoded with explicit EC parameters
  ([#560](https://github.com/camunda/orchestration-cluster-api-python/pull/560),
  [`cbb7090`](https://github.com/camunda/orchestration-cluster-api-python/commit/cbb709060e19273a771e4fd62e68c33bfc9214a6))

- **tls**: Recognize X509 and TRUSTED CERTIFICATE PEM labels in key classification
  ([#560](https://github.com/camunda/orchestration-cluster-api-python/pull/560),
  [`cbb7090`](https://github.com/camunda/orchestration-cluster-api-python/commit/cbb709060e19273a771e4fd62e68c33bfc9214a6))

### Chores

- Address review comments — assert no token leak via SDK 401 exception
  ([#556](https://github.com/camunda/orchestration-cluster-api-python/pull/556),
  [`bc33e66`](https://github.com/camunda/orchestration-cluster-api-python/commit/bc33e662a734a774dccbe5382f34e5791c4e2360))

- Address review comments — clear bearer env in tests, fix Nano remote setup docs
  ([#556](https://github.com/camunda/orchestration-cluster-api-python/pull/556),
  [`bc33e66`](https://github.com/camunda/orchestration-cluster-api-python/commit/bc33e662a734a774dccbe5382f34e5791c4e2360))

- Address review comments — end-to-end bearer token leak test
  ([#556](https://github.com/camunda/orchestration-cluster-api-python/pull/556),
  [`bc33e66`](https://github.com/camunda/orchestration-cluster-api-python/commit/bc33e662a734a774dccbe5382f34e5791c4e2360))

- Address review comments — NANOBPM_LISTEN takes an IP only
  ([#556](https://github.com/camunda/orchestration-cluster-api-python/pull/556),
  [`bc33e66`](https://github.com/camunda/orchestration-cluster-api-python/commit/bc33e662a734a774dccbe5382f34e5791c4e2360))

- Flag annotated tls version assignments in pinning guard
  ([#554](https://github.com/camunda/orchestration-cluster-api-python/pull/554),
  [`741d072`](https://github.com/camunda/orchestration-cluster-api-python/commit/741d072970308ea599a781b45ec583f262a99d03))

- Harden tls pinning guard against vacuous pass and comparisons
  ([#554](https://github.com/camunda/orchestration-cluster-api-python/pull/554),
  [`741d072`](https://github.com/camunda/orchestration-cluster-api-python/commit/741d072970308ea599a781b45ec583f262a99d03))

- Restrict accepted-risk exemption to npm-bundled release-tooling deps
  ([#562](https://github.com/camunda/orchestration-cluster-api-python/pull/562),
  [`2c87eb2`](https://github.com/camunda/orchestration-cluster-api-python/commit/2c87eb25df0caf40f08bcab9737a9764fd167ec6))

- Scan the generated package under test in tls pinning guard
  ([#554](https://github.com/camunda/orchestration-cluster-api-python/pull/554),
  [`741d072`](https://github.com/camunda/orchestration-cluster-api-python/commit/741d072970308ea599a781b45ec583f262a99d03))

- Scope accepted-risk alert policy to this repo's npm dev tooling
  ([#562](https://github.com/camunda/orchestration-cluster-api-python/pull/562),
  [`2c87eb2`](https://github.com/camunda/orchestration-cluster-api-python/commit/2c87eb25df0caf40f08bcab9737a9764fd167ec6))

- **deps**: Update dependency @camunda8/sdk-infra to v1.18.0
  ([#545](https://github.com/camunda/orchestration-cluster-api-python/pull/545),
  [`0efbd15`](https://github.com/camunda/orchestration-cluster-api-python/commit/0efbd1570eea832fa4026f206cc046add64233c1))

- **deps**: Update dependency @camunda8/sdk-infra to v1.18.2
  ([#547](https://github.com/camunda/orchestration-cluster-api-python/pull/547),
  [`98d2c42`](https://github.com/camunda/orchestration-cluster-api-python/commit/98d2c4277a0d526971597b966c748612c29f53da))

- **deps**: Update dependency @camunda8/sdk-infra to v1.19.0
  ([#552](https://github.com/camunda/orchestration-cluster-api-python/pull/552),
  [`402fe74`](https://github.com/camunda/orchestration-cluster-api-python/commit/402fe74436138537c0b6c5e308ecda5fbfb3bebe))

- **deps**: Update dependency openapi-python-client to >=0.30,<0.31
  ([#390](https://github.com/camunda/orchestration-cluster-api-python/pull/390),
  [`367ff58`](https://github.com/camunda/orchestration-cluster-api-python/commit/367ff58f6e733c340ac714e4f4d6d3eeaca0e06c))

- **deps**: Update dependency openapi-python-client to >=0.30,<0.31 (main)
  ([#390](https://github.com/camunda/orchestration-cluster-api-python/pull/390),
  [`367ff58`](https://github.com/camunda/orchestration-cluster-api-python/commit/367ff58f6e733c340ac714e4f4d6d3eeaca0e06c))

- **generation**: Regenerate SDK for bearer token auth strategy
  ([#556](https://github.com/camunda/orchestration-cluster-api-python/pull/556),
  [`bc33e66`](https://github.com/camunda/orchestration-cluster-api-python/commit/bc33e662a734a774dccbe5382f34e5791c4e2360))

- **generation**: Regenerate SDK for exact unicode category ranges
  ([#558](https://github.com/camunda/orchestration-cluster-api-python/pull/558),
  [`c42e8ea`](https://github.com/camunda/orchestration-cluster-api-python/commit/c42e8ea67401231b60398b9d0b5bc97a41f4b371))

- **generation**: Regenerate SDK for explicit EC parameter detection
  ([#560](https://github.com/camunda/orchestration-cluster-api-python/pull/560),
  [`cbb7090`](https://github.com/camunda/orchestration-cluster-api-python/commit/cbb709060e19273a771e4fd62e68c33bfc9214a6))

- **generation**: Regenerate SDK for original pattern preservation
  ([#558](https://github.com/camunda/orchestration-cluster-api-python/pull/558),
  [`c42e8ea`](https://github.com/camunda/orchestration-cluster-api-python/commit/c42e8ea67401231b60398b9d0b5bc97a41f4b371))

- **generation**: Regenerate SDK for PEM certificate label handling
  ([#560](https://github.com/camunda/orchestration-cluster-api-python/pull/560),
  [`cbb7090`](https://github.com/camunda/orchestration-cluster-api-python/commit/cbb709060e19273a771e4fd62e68c33bfc9214a6))

- **generation**: Regenerate SDK for precise unicode property escape translation
  ([#558](https://github.com/camunda/orchestration-cluster-api-python/pull/558),
  [`c42e8ea`](https://github.com/camunda/orchestration-cluster-api-python/commit/c42e8ea67401231b60398b9d0b5bc97a41f4b371))

- **generation**: Regenerate SDK for readable semantic type pattern errors
  ([#558](https://github.com/camunda/orchestration-cluster-api-python/pull/558),
  [`c42e8ea`](https://github.com/camunda/orchestration-cluster-api-python/commit/c42e8ea67401231b60398b9d0b5bc97a41f4b371))

- **generation**: Regenerate SDK for RSA-PSS key classification
  ([#560](https://github.com/camunda/orchestration-cluster-api-python/pull/560),
  [`cbb7090`](https://github.com/camunda/orchestration-cluster-api-python/commit/cbb709060e19273a771e4fd62e68c33bfc9214a6))

- **generation**: Regenerate SDK for TLS hardening diagnostics
  ([#560](https://github.com/camunda/orchestration-cluster-api-python/pull/560),
  [`cbb7090`](https://github.com/camunda/orchestration-cluster-api-python/commit/cbb709060e19273a771e4fd62e68c33bfc9214a6))

- **generation**: Update generated SDK [skip ci]
  ([`72f538a`](https://github.com/camunda/orchestration-cluster-api-python/commit/72f538abea7559653a17faffceaaddf4e06cd0f5))

- **generation**: Update generated SDK [skip ci]
  ([`55b10b2`](https://github.com/camunda/orchestration-cluster-api-python/commit/55b10b27aaec6ec96a85eea16f01e0e200be7985))

- **generation**: Update generated SDK [skip ci]
  ([`b420a34`](https://github.com/camunda/orchestration-cluster-api-python/commit/b420a34ac868bdaa3f0f5aa1e4b5a4308a1ff58a))

### Continuous Integration

- Announce community PRs from a scheduled sweep
  ([#551](https://github.com/camunda/orchestration-cluster-api-python/pull/551),
  [`47d6c7d`](https://github.com/camunda/orchestration-cluster-api-python/commit/47d6c7d8033e4d96a13fa071038c44fcdee697d2))

- Run dependency review on pull_request
  ([#548](https://github.com/camunda/orchestration-cluster-api-python/pull/548),
  [`719e79d`](https://github.com/camunda/orchestration-cluster-api-python/commit/719e79dffcfe4d1745250622cc3e77072798680d))

### Documentation

- Document post-quantum TLS requirements and guard against TLS pinning
  ([#554](https://github.com/camunda/orchestration-cluster-api-python/pull/554),
  [`741d072`](https://github.com/camunda/orchestration-cluster-api-python/commit/741d072970308ea599a781b45ec583f262a99d03))

- Document post-quantum TLS runtime requirements and guard against TLS pinning
  ([#554](https://github.com/camunda/orchestration-cluster-api-python/pull/554),
  [`741d072`](https://github.com/camunda/orchestration-cluster-api-python/commit/741d072970308ea599a781b45ec583f262a99d03))

- Record npm-bundled release-tooling alerts as accepted risk
  ([#562](https://github.com/camunda/orchestration-cluster-api-python/pull/562),
  [`2c87eb2`](https://github.com/camunda/orchestration-cluster-api-python/commit/2c87eb25df0caf40f08bcab9737a9764fd167ec6))

### Features

- Add static bearer token auth strategy (CAMUNDA_AUTH_STRATEGY=BEARER)
  ([#556](https://github.com/camunda/orchestration-cluster-api-python/pull/556),
  [`bc33e66`](https://github.com/camunda/orchestration-cluster-api-python/commit/bc33e662a734a774dccbe5382f34e5791c4e2360))

- **tls**: CNSA 1.0 guidance and P-256 readiness diagnostics
  ([#560](https://github.com/camunda/orchestration-cluster-api-python/pull/560),
  [`cbb7090`](https://github.com/camunda/orchestration-cluster-api-python/commit/cbb709060e19273a771e4fd62e68c33bfc9214a6))

- **tls**: Warn on verify_ssl=False and weak mTLS keys, document CNSA 1.0
  ([#560](https://github.com/camunda/orchestration-cluster-api-python/pull/560),
  [`cbb7090`](https://github.com/camunda/orchestration-cluster-api-python/commit/cbb709060e19273a771e4fd62e68c33bfc9214a6))

### Refactoring

- Share unicode regex translation across pre- and post-gen hooks
  ([#558](https://github.com/camunda/orchestration-cluster-api-python/pull/558),
  [`c42e8ea`](https://github.com/camunda/orchestration-cluster-api-python/commit/c42e8ea67401231b60398b9d0b5bc97a41f4b371))

### Testing

- Make bracket-class regex unambiguous to avoid backtracking
  ([#558](https://github.com/camunda/orchestration-cluster-api-python/pull/558),
  [`c42e8ea`](https://github.com/camunda/orchestration-cluster-api-python/commit/c42e8ea67401231b60398b9d0b5bc97a41f4b371))

- Skip escaped-bracket translation cases without pinned unicode database
  ([#558](https://github.com/camunda/orchestration-cluster-api-python/pull/558),
  [`c42e8ea`](https://github.com/camunda/orchestration-cluster-api-python/commit/c42e8ea67401231b60398b9d0b5bc97a41f4b371))


## v11.0.0-dev.33 (2026-12-01)

### Bug Fixes

- **generation**: Let httpx choose the multipart boundary
  ([#542](https://github.com/camunda/orchestration-cluster-api-python/pull/542),
  [`0bea8e3`](https://github.com/camunda/orchestration-cluster-api-python/commit/0bea8e35adbfda3da183cc19f7423636446b4ea0))

### Build System

- **release**: Relock and stage uv.lock in the release commit
  ([#522](https://github.com/camunda/orchestration-cluster-api-python/pull/522),
  [`032b8b8`](https://github.com/camunda/orchestration-cluster-api-python/commit/032b8b8c62694225201189c67f4e823e0b56d821))

### Chores

- **deps**: Update dependency camunda-schema-bundler to v2.6.0
  ([#539](https://github.com/camunda/orchestration-cluster-api-python/pull/539),
  [`f4c9c37`](https://github.com/camunda/orchestration-cluster-api-python/commit/f4c9c3783c2a2a7c2a90d9208e89ef71fe35cfa0))

- **deps**: Update dependency camunda-schema-bundler to v2.6.1
  ([#540](https://github.com/camunda/orchestration-cluster-api-python/pull/540),
  [`64f141c`](https://github.com/camunda/orchestration-cluster-api-python/commit/64f141c93efc6ee25c7a5a920bd9f39a9ec26acd))

- **generation**: Regenerate SDK for the multipart boundary fix
  ([#542](https://github.com/camunda/orchestration-cluster-api-python/pull/542),
  [`0bea8e3`](https://github.com/camunda/orchestration-cluster-api-python/commit/0bea8e35adbfda3da183cc19f7423636446b4ea0))

- **generation**: Update generated SDK [skip ci]
  ([`b682a31`](https://github.com/camunda/orchestration-cluster-api-python/commit/b682a310f2edbe98e7a965091caba2011ba04def))

- **generation**: Update generated SDK [skip ci]
  ([`8c99ea4`](https://github.com/camunda/orchestration-cluster-api-python/commit/8c99ea4907919a3b703b33a95e0e6f7f03ca2cd0))

- **generation**: Update generated SDK [skip ci]
  ([`3f01fec`](https://github.com/camunda/orchestration-cluster-api-python/commit/3f01fec98b1b21cdef7871d7213cf528f8fa36fb))

- **renovate**: Never auto-merge generator updates
  ([#399](https://github.com/camunda/orchestration-cluster-api-python/pull/399),
  [`efe3874`](https://github.com/camunda/orchestration-cluster-api-python/commit/efe387465ef9a43c9d7e0156ace27b700ed7f425))

### Continuous Integration

- Run each test matrix leg on the Python it names
  ([#398](https://github.com/camunda/orchestration-cluster-api-python/pull/398),
  [`dcf3690`](https://github.com/camunda/orchestration-cluster-api-python/commit/dcf36901db7dab78b36ebf03a06cdd50fd49365b))

- Test on the matrix Python and smoke-test the wheel before publishing
  ([#398](https://github.com/camunda/orchestration-cluster-api-python/pull/398),
  [`dcf3690`](https://github.com/camunda/orchestration-cluster-api-python/commit/dcf36901db7dab78b36ebf03a06cdd50fd49365b))

- **publish**: Gate github release asset upload on the exact-wheel smoke test
  ([#398](https://github.com/camunda/orchestration-cluster-api-python/pull/398),
  [`dcf3690`](https://github.com/camunda/orchestration-cluster-api-python/commit/dcf36901db7dab78b36ebf03a06cdd50fd49365b))

- **publish**: Smoke-test the built wheel before tagging and before upload
  ([#398](https://github.com/camunda/orchestration-cluster-api-python/pull/398),
  [`dcf3690`](https://github.com/camunda/orchestration-cluster-api-python/commit/dcf36901db7dab78b36ebf03a06cdd50fd49365b))

### Testing

- Check that the release commit carries uv.lock's version bump
  ([#522](https://github.com/camunda/orchestration-cluster-api-python/pull/522),
  [`032b8b8`](https://github.com/camunda/orchestration-cluster-api-python/commit/032b8b8c62694225201189c67f4e823e0b56d821))

- Let the relock test resolve with the network
  ([#522](https://github.com/camunda/orchestration-cluster-api-python/pull/522),
  [`032b8b8`](https://github.com/camunda/orchestration-cluster-api-python/commit/032b8b8c62694225201189c67f4e823e0b56d821))

- Make the acceptance suite runnable on real Python 3.10
  ([#398](https://github.com/camunda/orchestration-cluster-api-python/pull/398),
  [`dcf3690`](https://github.com/camunda/orchestration-cluster-api-python/commit/dcf36901db7dab78b36ebf03a06cdd50fd49365b))

- **generation**: Reproduce truncated multipart uploads from the fixed boundary
  ([#542](https://github.com/camunda/orchestration-cluster-api-python/pull/542),
  [`0bea8e3`](https://github.com/camunda/orchestration-cluster-api-python/commit/0bea8e35adbfda3da183cc19f7423636446b4ea0))


## v11.0.0-dev.32 (2026-11-30)

### Chores

- **deps**: Update dependency @camunda8/sdk-infra to v1.17.2
  ([#511](https://github.com/camunda/orchestration-cluster-api-python/pull/511),
  [`631ed02`](https://github.com/camunda/orchestration-cluster-api-python/commit/631ed0223c4b9e176d99c025a325c0a9dc6d7288))

- **generation**: Regenerate SDK for variable history lookup
  ([#516](https://github.com/camunda/orchestration-cluster-api-python/pull/516),
  [`bfe53b3`](https://github.com/camunda/orchestration-cluster-api-python/commit/bfe53b3fc27c7cbaa8f890fcd5717a99b9bccb7e))

- **generation**: Update generated SDK [skip ci]
  ([`d1be8e5`](https://github.com/camunda/orchestration-cluster-api-python/commit/d1be8e5d73725658fca7e6b2aaf8beac6a9d6c4f))

- **generation**: Update generated SDK [skip ci]
  ([`250a4d6`](https://github.com/camunda/orchestration-cluster-api-python/commit/250a4d6064a33b20873109ee8f9c711fd1a7be4b))

### Documentation

- **examples**: Add variable history item lookup
  ([#516](https://github.com/camunda/orchestration-cluster-api-python/pull/516),
  [`bfe53b3`](https://github.com/camunda/orchestration-cluster-api-python/commit/bfe53b3fc27c7cbaa8f890fcd5717a99b9bccb7e))

### Features

- Add example coverage for getVariableHistoryItem
  ([#516](https://github.com/camunda/orchestration-cluster-api-python/pull/516),
  [`bfe53b3`](https://github.com/camunda/orchestration-cluster-api-python/commit/bfe53b3fc27c7cbaa8f890fcd5717a99b9bccb7e))


## v11.0.0-dev.31 (2026-11-30)

### Chores

- **deps**: Update dependency @camunda8/sdk-infra to v1.17.0
  ([#506](https://github.com/camunda/orchestration-cluster-api-python/pull/506),
  [`5b1cfb3`](https://github.com/camunda/orchestration-cluster-api-python/commit/5b1cfb3c8545c481dea9c837c8bfd7cf53713e5f))

- **deps**: Update dependency @camunda8/sdk-infra to v1.17.1
  ([#507](https://github.com/camunda/orchestration-cluster-api-python/pull/507),
  [`77273d9`](https://github.com/camunda/orchestration-cluster-api-python/commit/77273d9f6f11897f4ae7948ef4eebd8950ad20ce))

- **generation**: Regenerate SDK for handler terminal-command ledger
  ([#510](https://github.com/camunda/orchestration-cluster-api-python/pull/510),
  [`3ae26d2`](https://github.com/camunda/orchestration-cluster-api-python/commit/3ae26d2e6dfc9fe5f23895f1376ec2157fd039c9))

- **generation**: Update generated SDK [skip ci]
  ([`d3bda08`](https://github.com/camunda/orchestration-cluster-api-python/commit/d3bda084ca84eb435d5a01ed5c76bf7b9c419bb2))

### Continuous Integration

- Add the shared security gate to the release workflow in report mode
  ([#505](https://github.com/camunda/orchestration-cluster-api-python/pull/505),
  [`465bce7`](https://github.com/camunda/orchestration-cluster-api-python/commit/465bce7fab623ed8dd2bc165717b9cb1b51f7536))

- Fail the release when it would publish commits the gate did not check
  ([#505](https://github.com/camunda/orchestration-cluster-api-python/pull/505),
  [`465bce7`](https://github.com/camunda/orchestration-cluster-api-python/commit/465bce7fab623ed8dd2bc165717b9cb1b51f7536))

- Identify the release's own commits by recorded SHA, not author
  ([#505](https://github.com/camunda/orchestration-cluster-api-python/pull/505),
  [`465bce7`](https://github.com/camunda/orchestration-cluster-api-python/commit/465bce7fab623ed8dd2bc165717b9cb1b51f7536))

- Only record a regeneration commit that survived the rebase
  ([#505](https://github.com/camunda/orchestration-cluster-api-python/pull/505),
  [`465bce7`](https://github.com/camunda/orchestration-cluster-api-python/commit/465bce7fab623ed8dd2bc165717b9cb1b51f7536))

### Features

- **worker**: Skip automatic complete/fail after a handler-sent terminal command
  ([#510](https://github.com/camunda/orchestration-cluster-api-python/pull/510),
  [`3ae26d2`](https://github.com/camunda/orchestration-cluster-api-python/commit/3ae26d2e6dfc9fe5f23895f1376ec2157fd039c9))


## v11.0.0-dev.30 (2026-11-29)

### Bug Fixes

- **worker**: Never auto-fail a job after a handler-issued terminal command
  ([#504](https://github.com/camunda/orchestration-cluster-api-python/pull/504),
  [`7326ca3`](https://github.com/camunda/orchestration-cluster-api-python/commit/7326ca311ce602d63d63981b07a8e1412b6162ff))

### Chores

- Address review comments — assert single request and cover in-flight cancellation
  ([#504](https://github.com/camunda/orchestration-cluster-api-python/pull/504),
  [`7326ca3`](https://github.com/camunda/orchestration-cluster-api-python/commit/7326ca311ce602d63d63981b07a8e1412b6162ff))

- Resolve rebase conflicts with retry rule from #502 in handler-command tests
  ([#504](https://github.com/camunda/orchestration-cluster-api-python/pull/504),
  [`7326ca3`](https://github.com/camunda/orchestration-cluster-api-python/commit/7326ca311ce602d63d63981b07a8e1412b6162ff))

- **generation**: Regenerate SDK for terminal-command auto-fail suppression
  ([#504](https://github.com/camunda/orchestration-cluster-api-python/pull/504),
  [`7326ca3`](https://github.com/camunda/orchestration-cluster-api-python/commit/7326ca311ce602d63d63981b07a8e1412b6162ff))

- **generation**: Update generated SDK [skip ci]
  ([`e371133`](https://github.com/camunda/orchestration-cluster-api-python/commit/e371133375fa5bc36f1d85f0f6fa2081249910a5))


## v11.0.0-dev.29 (2026-11-29)

### Bug Fixes

- **worker**: Apply job-command retry rule to handler commands; bound within-lease retries
  ([#502](https://github.com/camunda/orchestration-cluster-api-python/pull/502),
  [`e9d05f9`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9d05f9b24b63f076fa23248276261596e8d1a8a))

- **worker**: Scope lease-deadline gate per #501; match command errors to job
  ([#502](https://github.com/camunda/orchestration-cluster-api-python/pull/502),
  [`e9d05f9`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9d05f9b24b63f076fa23248276261596e8d1a8a))

- **worker**: Stop job-command retries at the lease deadline; no failJob after own command
  ([#502](https://github.com/camunda/orchestration-cluster-api-python/pull/502),
  [`e9d05f9`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9d05f9b24b63f076fa23248276261596e8d1a8a))

### Chores

- Restore uv.lock accidentally rewritten by docs commit
  ([#502](https://github.com/camunda/orchestration-cluster-api-python/pull/502),
  [`e9d05f9`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9d05f9b24b63f076fa23248276261596e8d1a8a))

- **generation**: Regenerate SDK for handler-command retry rule
  ([#502](https://github.com/camunda/orchestration-cluster-api-python/pull/502),
  [`e9d05f9`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9d05f9b24b63f076fa23248276261596e8d1a8a))

- **generation**: Regenerate SDK for handler-command sender typing
  ([#502](https://github.com/camunda/orchestration-cluster-api-python/pull/502),
  [`e9d05f9`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9d05f9b24b63f076fa23248276261596e8d1a8a))

- **generation**: Regenerate SDK for job-command exhaustion warning
  ([#502](https://github.com/camunda/orchestration-cluster-api-python/pull/502),
  [`e9d05f9`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9d05f9b24b63f076fa23248276261596e8d1a8a))

- **generation**: Regenerate SDK for job-key-scoped command errors
  ([#502](https://github.com/camunda/orchestration-cluster-api-python/pull/502),
  [`e9d05f9`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9d05f9b24b63f076fa23248276261596e8d1a8a))

- **generation**: Regenerate SDK for lease-deadline retry bound
  ([#502](https://github.com/camunda/orchestration-cluster-api-python/pull/502),
  [`e9d05f9`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9d05f9b24b63f076fa23248276261596e8d1a8a))

- **generation**: Regenerate SDK for lease-fenced job-command retry
  ([#502](https://github.com/camunda/orchestration-cluster-api-python/pull/502),
  [`e9d05f9`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9d05f9b24b63f076fa23248276261596e8d1a8a))

- **generation**: Update generated SDK [skip ci]
  ([`74a420b`](https://github.com/camunda/orchestration-cluster-api-python/commit/74a420bf455ad20c35eb07d346c08ff6d5e174a9))

- **worker**: Type handler-command senders without Any to keep escape-hatch baseline
  ([#502](https://github.com/camunda/orchestration-cluster-api-python/pull/502),
  [`e9d05f9`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9d05f9b24b63f076fa23248276261596e8d1a8a))

- **worker**: Warn once on job-command retry exhaustion at the shared boundary
  ([#502](https://github.com/camunda/orchestration-cluster-api-python/pull/502),
  [`e9d05f9`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9d05f9b24b63f076fa23248276261596e8d1a8a))

### Documentation

- **worker**: Document early reactivation risk of within-lease unfenced retries
  ([#502](https://github.com/camunda/orchestration-cluster-api-python/pull/502),
  [`e9d05f9`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9d05f9b24b63f076fa23248276261596e8d1a8a))

### Features

- **worker**: Fence job-command retries by lease token; add unfenced switch
  ([#502](https://github.com/camunda/orchestration-cluster-api-python/pull/502),
  [`e9d05f9`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9d05f9b24b63f076fa23248276261596e8d1a8a))


## v11.0.0-dev.28 (2026-11-28)

### Bug Fixes

- **worker**: Keep http status on undecodable error bodies and guard handler job commands
  ([#499](https://github.com/camunda/orchestration-cluster-api-python/pull/499),
  [`6bf1a1b`](https://github.com/camunda/orchestration-cluster-api-python/commit/6bf1a1bca4a298969adacad5d76f781eb6e23209))

- **worker**: Retry job commands only when not applied; no fail_job after unknown outcome
  ([#499](https://github.com/camunda/orchestration-cluster-api-python/pull/499),
  [`6bf1a1b`](https://github.com/camunda/orchestration-cluster-api-python/commit/6bf1a1bca4a298969adacad5d76f781eb6e23209))

- **worker**: Retry job commands rejected with 500 RESOURCE_EXHAUSTED backpressure
  ([#499](https://github.com/camunda/orchestration-cluster-api-python/pull/499),
  [`6bf1a1b`](https://github.com/camunda/orchestration-cluster-api-python/commit/6bf1a1bca4a298969adacad5d76f781eb6e23209))

### Chores

- **generation**: Regenerate SDK for backpressure job command retry
  ([#499](https://github.com/camunda/orchestration-cluster-api-python/pull/499),
  [`6bf1a1b`](https://github.com/camunda/orchestration-cluster-api-python/commit/6bf1a1bca4a298969adacad5d76f781eb6e23209))

- **generation**: Regenerate SDK for job command retry policy
  ([#499](https://github.com/camunda/orchestration-cluster-api-python/pull/499),
  [`6bf1a1b`](https://github.com/camunda/orchestration-cluster-api-python/commit/6bf1a1bca4a298969adacad5d76f781eb6e23209))

- **generation**: Regenerate SDK for tolerant error-body parsing and handler command guards
  ([#499](https://github.com/camunda/orchestration-cluster-api-python/pull/499),
  [`6bf1a1b`](https://github.com/camunda/orchestration-cluster-api-python/commit/6bf1a1bca4a298969adacad5d76f781eb6e23209))

- **generation**: Update generated SDK [skip ci]
  ([`e2f243f`](https://github.com/camunda/orchestration-cluster-api-python/commit/e2f243f1711b6bb041ead54a825fa5a4c9d8d489))


## v11.0.0-dev.27 (2026-11-25)

### Bug Fixes

- Type union-response operations by their parse helper
  ([#494](https://github.com/camunda/orchestration-cluster-api-python/pull/494),
  [`c05eac4`](https://github.com/camunda/orchestration-cluster-api-python/commit/c05eac4aa49476b041f6033101557cc86325a8d5))

### Chores

- Allow empty variable history results
  ([#494](https://github.com/camunda/orchestration-cluster-api-python/pull/494),
  [`c05eac4`](https://github.com/camunda/orchestration-cluster-api-python/commit/c05eac4aa49476b041f6033101557cc86325a8d5))

- **auth**: Pin the clamped expiry, and mirror the cases on the async provider
  ([#432](https://github.com/camunda/orchestration-cluster-api-python/pull/432),
  [`a2da089`](https://github.com/camunda/orchestration-cluster-api-python/commit/a2da0894f22ad2abdcf1a67760409d28b446605e))

- **gen**: Inject probe examples
  ([#494](https://github.com/camunda/orchestration-cluster-api-python/pull/494),
  [`c05eac4`](https://github.com/camunda/orchestration-cluster-api-python/commit/c05eac4aa49476b041f6033101557cc86325a8d5))

- **gen**: Inject updated probe example
  ([#494](https://github.com/camunda/orchestration-cluster-api-python/pull/494),
  [`c05eac4`](https://github.com/camunda/orchestration-cluster-api-python/commit/c05eac4aa49476b041f6033101557cc86325a8d5))

- **gen**: Inject variable history example
  ([#494](https://github.com/camunda/orchestration-cluster-api-python/pull/494),
  [`c05eac4`](https://github.com/camunda/orchestration-cluster-api-python/commit/c05eac4aa49476b041f6033101557cc86325a8d5))

- **generation**: Regenerate SDK for probe operations
  ([#494](https://github.com/camunda/orchestration-cluster-api-python/pull/494),
  [`c05eac4`](https://github.com/camunda/orchestration-cluster-api-python/commit/c05eac4aa49476b041f6033101557cc86325a8d5))

- **generation**: Regenerate SDK for variable history search
  ([#494](https://github.com/camunda/orchestration-cluster-api-python/pull/494),
  [`c05eac4`](https://github.com/camunda/orchestration-cluster-api-python/commit/c05eac4aa49476b041f6033101557cc86325a8d5))

- **generation**: Update generated SDK [skip ci]
  ([`9f35e38`](https://github.com/camunda/orchestration-cluster-api-python/commit/9f35e38147e7ec77f855e68ca9870514a9b8d24a))

### Documentation

- Add probe operation examples
  ([#494](https://github.com/camunda/orchestration-cluster-api-python/pull/494),
  [`c05eac4`](https://github.com/camunda/orchestration-cluster-api-python/commit/c05eac4aa49476b041f6033101557cc86325a8d5))

- Add variable history search example
  ([#494](https://github.com/camunda/orchestration-cluster-api-python/pull/494),
  [`c05eac4`](https://github.com/camunda/orchestration-cluster-api-python/commit/c05eac4aa49476b041f6033101557cc86325a8d5))

- Stop the probe example logging resolved secrets
  ([#494](https://github.com/camunda/orchestration-cluster-api-python/pull/494),
  [`c05eac4`](https://github.com/camunda/orchestration-cluster-api-python/commit/c05eac4aa49476b041f6033101557cc86325a8d5))

### Features

- Add example coverage for searchVariableHistory
  ([#494](https://github.com/camunda/orchestration-cluster-api-python/pull/494),
  [`c05eac4`](https://github.com/camunda/orchestration-cluster-api-python/commit/c05eac4aa49476b041f6033101557cc86325a8d5))

### Testing

- **auth**: Cover non-401 token errors and expiry boundaries
  ([#432](https://github.com/camunda/orchestration-cluster-api-python/pull/432),
  [`a2da089`](https://github.com/camunda/orchestration-cluster-api-python/commit/a2da0894f22ad2abdcf1a67760409d28b446605e))


## v11.0.0-dev.26 (2026-11-21)

### Bug Fixes

- Fail closed on ambiguous metadata; skip snapshot for live-fetch flow
  ([#490](https://github.com/camunda/orchestration-cluster-api-python/pull/490),
  [`8e4538b`](https://github.com/camunda/orchestration-cluster-api-python/commit/8e4538bafe57f921c0f9dbc156194e3d3d9cd16f))

- Prefer bundle-specific metadata sidecar over generic spec-metadata.json
  ([#490](https://github.com/camunda/orchestration-cluster-api-python/pull/490),
  [`8e4538b`](https://github.com/camunda/orchestration-cluster-api-python/commit/8e4538bafe57f921c0f9dbc156194e3d3d9cd16f))

- Select spec-metadata matching the chosen spec source
  ([#490](https://github.com/camunda/orchestration-cluster-api-python/pull/490),
  [`8e4538b`](https://github.com/camunda/orchestration-cluster-api-python/commit/8e4538bafe57f921c0f9dbc156194e3d3d9cd16f))

- Skip acceptance validation when generating without spec metadata
  ([#490](https://github.com/camunda/orchestration-cluster-api-python/pull/490),
  [`8e4538b`](https://github.com/camunda/orchestration-cluster-api-python/commit/8e4538bafe57f921c0f9dbc156194e3d3d9cd16f))

- Skip spec hash emission when no metadata matches the selected spec
  ([#490](https://github.com/camunda/orchestration-cluster-api-python/pull/490),
  [`8e4538b`](https://github.com/camunda/orchestration-cluster-api-python/commit/8e4538bafe57f921c0f9dbc156194e3d3d9cd16f))

### Build System

- Bump camunda-schema-bundler to ^2.5.0
  ([#490](https://github.com/camunda/orchestration-cluster-api-python/pull/490),
  [`8e4538b`](https://github.com/camunda/orchestration-cluster-api-python/commit/8e4538bafe57f921c0f9dbc156194e3d3d9cd16f))

- Bump camunda-schema-bundler to ^2.5.1 (fixes multipart regression)
  ([#490](https://github.com/camunda/orchestration-cluster-api-python/pull/490),
  [`8e4538b`](https://github.com/camunda/orchestration-cluster-api-python/commit/8e4538bafe57f921c0f9dbc156194e3d3d9cd16f))

### Chores

- Tighten escape-hatch baseline after tenant-metadata refactor
  ([#490](https://github.com/camunda/orchestration-cluster-api-python/pull/490),
  [`8e4538b`](https://github.com/camunda/orchestration-cluster-api-python/commit/8e4538bafe57f921c0f9dbc156194e3d3d9cd16f))

- **deps**: Update dependency camunda-schema-bundler to v2.5.1
  ([#492](https://github.com/camunda/orchestration-cluster-api-python/pull/492),
  [`2d79f25`](https://github.com/camunda/orchestration-cluster-api-python/commit/2d79f25154baeb9b36bbe90b4e6e36a35fa801b7))

- **generation**: Update generated SDK [skip ci]
  ([`6b9b7c1`](https://github.com/camunda/orchestration-cluster-api-python/commit/6b9b7c197215e3751f7b015903e751d1b0c3a949))

### Refactoring

- Use camunda-schema-bundler 2.5.0 tenant metadata for default-tenant injection
  ([#490](https://github.com/camunda/orchestration-cluster-api-python/pull/490),
  [`8e4538b`](https://github.com/camunda/orchestration-cluster-api-python/commit/8e4538bafe57f921c0f9dbc156194e3d3d9cd16f))

- Use camunda-schema-bundler tenant metadata for default-tenant injection
  ([#490](https://github.com/camunda/orchestration-cluster-api-python/pull/490),
  [`8e4538b`](https://github.com/camunda/orchestration-cluster-api-python/commit/8e4538bafe57f921c0f9dbc156194e3d3d9cd16f))


## v11.0.0-dev.25 (2026-11-21)

### Bug Fixes

- Drop dict-body branch from default-tenant injection
  ([#485](https://github.com/camunda/orchestration-cluster-api-python/pull/485),
  [`3c90f2b`](https://github.com/camunda/orchestration-cluster-api-python/commit/3c90f2bcd182af49e2ed06d4063a946379df6aab))

### Chores

- **generation**: Regenerate SDK for dict-body tenant injection removal
  ([#485](https://github.com/camunda/orchestration-cluster-api-python/pull/485),
  [`3c90f2b`](https://github.com/camunda/orchestration-cluster-api-python/commit/3c90f2bcd182af49e2ed06d4063a946379df6aab))

- **generation**: Update generated SDK [skip ci]
  ([`6eb317d`](https://github.com/camunda/orchestration-cluster-api-python/commit/6eb317d0f01bc88b8a7667473b88d7fe8a69453e))

### Documentation

- Document direct labels for Affects: both
  ([#491](https://github.com/camunda/orchestration-cluster-api-python/pull/491),
  [`4fe9671`](https://github.com/camunda/orchestration-cluster-api-python/commit/4fe96711bb331d7275a539527e14057b745325fd))

- **agents**: Require defect-metrics fields when opening issues
  ([#491](https://github.com/camunda/orchestration-cluster-api-python/pull/491),
  [`4fe9671`](https://github.com/camunda/orchestration-cluster-api-python/commit/4fe96711bb331d7275a539527e14057b745325fd))


## v11.0.0-dev.24 (2026-11-21)

### Bug Fixes

- Inject default tenant on every optional body-tenant operation
  ([#484](https://github.com/camunda/orchestration-cluster-api-python/pull/484),
  [`3b4c011`](https://github.com/camunda/orchestration-cluster-api-python/commit/3b4c011ad323e8e9501226de9f1963d4a642bb35))

- **hooks**: Detect tenantId inherited through nested allOf ancestors
  ([#484](https://github.com/camunda/orchestration-cluster-api-python/pull/484),
  [`3b4c011`](https://github.com/camunda/orchestration-cluster-api-python/commit/3b4c011ad323e8e9501226de9f1963d4a642bb35))

### Chores

- **deps**: Update dependency camunda-schema-bundler to v2.5.0
  ([#488](https://github.com/camunda/orchestration-cluster-api-python/pull/488),
  [`9f59e3e`](https://github.com/camunda/orchestration-cluster-api-python/commit/9f59e3e7274a3e38f748e75abb039adc76e31aac))

- **generation**: Regenerate SDK for spec-derived default tenant injection
  ([#484](https://github.com/camunda/orchestration-cluster-api-python/pull/484),
  [`3b4c011`](https://github.com/camunda/orchestration-cluster-api-python/commit/3b4c011ad323e8e9501226de9f1963d4a642bb35))

- **generation**: Update generated SDK [skip ci]
  ([`f939a9b`](https://github.com/camunda/orchestration-cluster-api-python/commit/f939a9b314e23dd456b38b0473af262d4adcbb74))


## v11.0.0-dev.23 (2026-11-20)

### Bug Fixes

- Send the default tenant on tenant-scoped commands
  ([#450](https://github.com/camunda/orchestration-cluster-api-python/pull/450),
  [`541de54`](https://github.com/camunda/orchestration-cluster-api-python/commit/541de542a03b69530b51ca1058d581c3d6b6c98b))

- **config**: Treat blank CAMUNDA_TENANT_ID as unset
  ([#450](https://github.com/camunda/orchestration-cluster-api-python/pull/450),
  [`541de54`](https://github.com/camunda/orchestration-cluster-api-python/commit/541de542a03b69530b51ca1058d581c3d6b6c98b))

- **tenant**: Inject default tenant into a copy of the caller's request
  ([#450](https://github.com/camunda/orchestration-cluster-api-python/pull/450),
  [`541de54`](https://github.com/camunda/orchestration-cluster-api-python/commit/541de542a03b69530b51ca1058d581c3d6b6c98b))

- **tenant**: Limit <default> fallback to rule-1 operations
  ([#450](https://github.com/camunda/orchestration-cluster-api-python/pull/450),
  [`541de54`](https://github.com/camunda/orchestration-cluster-api-python/commit/541de542a03b69530b51ca1058d581c3d6b6c98b))

### Chores

- Address review comments - describe POSIX cache permissions as best effort
  ([#439](https://github.com/camunda/orchestration-cluster-api-python/pull/439),
  [`14daa5f`](https://github.com/camunda/orchestration-cluster-api-python/commit/14daa5f7aa574e72b6889bdf9ddac596681c9633))

- Reject positional executor args in trust-model guard
  ([#420](https://github.com/camunda/orchestration-cluster-api-python/pull/420),
  [`e766d9a`](https://github.com/camunda/orchestration-cluster-api-python/commit/e766d9ada9ce393f737d16e0e3798675845a6fda))

- Resolve aliased process pool constructors in the trust-model guard
  ([#420](https://github.com/camunda/orchestration-cluster-api-python/pull/420),
  [`e766d9a`](https://github.com/camunda/orchestration-cluster-api-python/commit/e766d9ada9ce393f737d16e0e3798675845a6fda))

- **backpressure**: Saturate the gate, and require the await on the async side
  ([#433](https://github.com/camunda/orchestration-cluster-api-python/pull/433),
  [`1011670`](https://github.com/camunda/orchestration-cluster-api-python/commit/101167034630ee66daf9c1eede6ec63d2420acf7))

- **docs**: Describe the token request cost per client, not per process
  ([#439](https://github.com/camunda/orchestration-cluster-api-python/pull/439),
  [`14daa5f`](https://github.com/camunda/orchestration-cluster-api-python/commit/14daa5f7aa574e72b6889bdf9ddac596681c9633))

- **generation**: Regenerate SDK for default tenant rule
  ([#450](https://github.com/camunda/orchestration-cluster-api-python/pull/450),
  [`541de54`](https://github.com/camunda/orchestration-cluster-api-python/commit/541de542a03b69530b51ca1058d581c3d6b6c98b))

- **generation**: Regenerate SDK for process-strategy trust model docstring
  ([#420](https://github.com/camunda/orchestration-cluster-api-python/pull/420),
  [`e766d9a`](https://github.com/camunda/orchestration-cluster-api-python/commit/e766d9ada9ce393f737d16e0e3798675845a6fda))

- **generation**: Regenerate SDK for rule-1 default tenant scoping
  ([#450](https://github.com/camunda/orchestration-cluster-api-python/pull/450),
  [`541de54`](https://github.com/camunda/orchestration-cluster-api-python/commit/541de542a03b69530b51ca1058d581c3d6b6c98b))

- **generation**: Regenerate SDK for the corrected trust-model docs
  ([#434](https://github.com/camunda/orchestration-cluster-api-python/pull/434),
  [`e02316c`](https://github.com/camunda/orchestration-cluster-api-python/commit/e02316c74950e82929e0104b67febc0f1fdfe1bf))

- **generation**: Regenerate SDK for the job-variable trust model docs
  ([#434](https://github.com/camunda/orchestration-cluster-api-python/pull/434),
  [`e02316c`](https://github.com/camunda/orchestration-cluster-api-python/commit/e02316c74950e82929e0104b67febc0f1fdfe1bf))

- **generation**: Update generated SDK [skip ci]
  ([`ff6d5d9`](https://github.com/camunda/orchestration-cluster-api-python/commit/ff6d5d9ec3fff178e299565f7d2174740de5ec4b))

- **generation**: Update generated SDK [skip ci]
  ([`610fefa`](https://github.com/camunda/orchestration-cluster-api-python/commit/610fefab9cdaf00b101a3725c1f8212d0f18780c))

- **worker**: Correct the origin of custom headers and how to validate
  ([#434](https://github.com/camunda/orchestration-cluster-api-python/pull/434),
  [`e02316c`](https://github.com/camunda/orchestration-cluster-api-python/commit/e02316c74950e82929e0104b67febc0f1fdfe1bf))

### Documentation

- Document the Windows limits of the OAuth token cache
  ([#439](https://github.com/camunda/orchestration-cluster-api-python/pull/439),
  [`14daa5f`](https://github.com/camunda/orchestration-cluster-api-python/commit/14daa5f7aa574e72b6889bdf9ddac596681c9633))

- **worker**: Document and test the process-strategy pickling trust model
  ([#420](https://github.com/camunda/orchestration-cluster-api-python/pull/420),
  [`e766d9a`](https://github.com/camunda/orchestration-cluster-api-python/commit/e766d9ada9ce393f737d16e0e3798675845a6fda))

- **worker**: State the job-variable trust model and the absence of limits
  ([#434](https://github.com/camunda/orchestration-cluster-api-python/pull/434),
  [`e02316c`](https://github.com/camunda/orchestration-cluster-api-python/commit/e02316c74950e82929e0104b67febc0f1fdfe1bf))

### Testing

- **backpressure**: Drive 429/503/500 through a client to the gate
  ([#433](https://github.com/camunda/orchestration-cluster-api-python/pull/433),
  [`1011670`](https://github.com/camunda/orchestration-cluster-api-python/commit/101167034630ee66daf9c1eede6ec63d2420acf7))


## v11.0.0-dev.22 (2026-11-20)

### Bug Fixes

- **config**: Keep credentials out of repr() and str()
  ([#430](https://github.com/camunda/orchestration-cluster-api-python/pull/430),
  [`c88db1c`](https://github.com/camunda/orchestration-cluster-api-python/commit/c88db1c9cca5cd3d9224533a6d89abdd8f82dc5c))

### Chores

- **generation**: Regenerate SDK for credential repr redaction
  ([#430](https://github.com/camunda/orchestration-cluster-api-python/pull/430),
  [`c88db1c`](https://github.com/camunda/orchestration-cluster-api-python/commit/c88db1c9cca5cd3d9224533a6d89abdd8f82dc5c))

- **generation**: Update generated SDK [skip ci]
  ([`c43b6ee`](https://github.com/camunda/orchestration-cluster-api-python/commit/c43b6ee1353e8b416c58e0cf616f407038f8312a))


## v11.0.0-dev.21 (2026-11-20)

### Bug Fixes

- **auth**: Write the oauth token cache private and atomically
  ([#429](https://github.com/camunda/orchestration-cluster-api-python/pull/429),
  [`45cab63`](https://github.com/camunda/orchestration-cluster-api-python/commit/45cab63c942904138d9b53b4b2f5b358e41404c0))

### Chores

- **auth**: Stop claiming a Windows guarantee, and harden two edges
  ([#429](https://github.com/camunda/orchestration-cluster-api-python/pull/429),
  [`45cab63`](https://github.com/camunda/orchestration-cluster-api-python/commit/45cab63c942904138d9b53b4b2f5b358e41404c0))

- **generation**: Regenerate SDK for private atomic token cache writes
  ([#429](https://github.com/camunda/orchestration-cluster-api-python/pull/429),
  [`45cab63`](https://github.com/camunda/orchestration-cluster-api-python/commit/45cab63c942904138d9b53b4b2f5b358e41404c0))

- **generation**: Regenerate SDK for the token cache write edges
  ([#429](https://github.com/camunda/orchestration-cluster-api-python/pull/429),
  [`45cab63`](https://github.com/camunda/orchestration-cluster-api-python/commit/45cab63c942904138d9b53b4b2f5b358e41404c0))

- **generation**: Update generated SDK [skip ci]
  ([`d279ab4`](https://github.com/camunda/orchestration-cluster-api-python/commit/d279ab4be8ebebfcf158e4517a1364888e197dec))

### Testing

- **auth**: Pin the long-filename and raising-logger token cache edges
  ([#429](https://github.com/camunda/orchestration-cluster-api-python/pull/429),
  [`45cab63`](https://github.com/camunda/orchestration-cluster-api-python/commit/45cab63c942904138d9b53b4b2f5b358e41404c0))


## v11.0.0-dev.20 (2026-11-20)

### Bug Fixes

- **gen**: Decode user and deployment config from servers without new flags
  ([#480](https://github.com/camunda/orchestration-cluster-api-python/pull/480),
  [`fb61be5`](https://github.com/camunda/orchestration-cluster-api-python/commit/fb61be57714a31725fbfe80b9e77d2d5806463b0))

### Chores

- Keep isWaitStatesEnabled strict when the server omits it
  ([#480](https://github.com/camunda/orchestration-cluster-api-python/pull/480),
  [`fb61be5`](https://github.com/camunda/orchestration-cluster-api-python/commit/fb61be57714a31725fbfe80b9e77d2d5806463b0))

- Skip version-skew defaults the bundled spec does not require
  ([#480](https://github.com/camunda/orchestration-cluster-api-python/pull/480),
  [`fb61be5`](https://github.com/camunda/orchestration-cluster-api-python/commit/fb61be57714a31725fbfe80b9e77d2d5806463b0))

- **generation**: Regenerate SDK for the strict wait-states flag
  ([#480](https://github.com/camunda/orchestration-cluster-api-python/pull/480),
  [`fb61be5`](https://github.com/camunda/orchestration-cluster-api-python/commit/fb61be57714a31725fbfe80b9e77d2d5806463b0))

- **generation**: Regenerate SDK for the version-skew defaults
  ([#480](https://github.com/camunda/orchestration-cluster-api-python/pull/480),
  [`fb61be5`](https://github.com/camunda/orchestration-cluster-api-python/commit/fb61be57714a31725fbfe80b9e77d2d5806463b0))

- **generation**: Regenerate SDK for upstream main spec drift
  ([#480](https://github.com/camunda/orchestration-cluster-api-python/pull/480),
  [`fb61be5`](https://github.com/camunda/orchestration-cluster-api-python/commit/fb61be57714a31725fbfe80b9e77d2d5806463b0))

- **generation**: Update generated SDK [skip ci]
  ([`20585a3`](https://github.com/camunda/orchestration-cluster-api-python/commit/20585a31779ab2c565bfa52a4afe5e45db20b2e3))


## v11.0.0-dev.19 (2026-11-19)

### Bug Fixes

- **config**: Keep credentials out of repr() and str()
  ([#438](https://github.com/camunda/orchestration-cluster-api-python/pull/438),
  [`b052412`](https://github.com/camunda/orchestration-cluster-api-python/commit/b052412a5cd1880de5e51f8e4faa0f9663989972))

- **config**: Stop configuration errors echoing credentials
  ([#438](https://github.com/camunda/orchestration-cluster-api-python/pull/438),
  [`b052412`](https://github.com/camunda/orchestration-cluster-api-python/commit/b052412a5cd1880de5e51f8e4faa0f9663989972))

### Chores

- Address review comments - assert independence from the secret
  ([#438](https://github.com/camunda/orchestration-cluster-api-python/pull/438),
  [`b052412`](https://github.com/camunda/orchestration-cluster-api-python/commit/b052412a5cd1880de5e51f8e4faa0f9663989972))

- **config**: Assert credential suppression across the visible exception chain
  ([#438](https://github.com/camunda/orchestration-cluster-api-python/pull/438),
  [`b052412`](https://github.com/camunda/orchestration-cluster-api-python/commit/b052412a5cd1880de5e51f8e4faa0f9663989972))

- **config**: Keep a rejected credential's error when another field is also invalid
  ([#438](https://github.com/camunda/orchestration-cluster-api-python/pull/438),
  [`b052412`](https://github.com/camunda/orchestration-cluster-api-python/commit/b052412a5cd1880de5e51f8e4faa0f9663989972))

- **config**: Leave empty credentials unredacted
  ([#438](https://github.com/camunda/orchestration-cluster-api-python/pull/438),
  [`b052412`](https://github.com/camunda/orchestration-cluster-api-python/commit/b052412a5cd1880de5e51f8e4faa0f9663989972))

- **config**: Type the redaction helpers with object, not Any
  ([#438](https://github.com/camunda/orchestration-cluster-api-python/pull/438),
  [`b052412`](https://github.com/camunda/orchestration-cluster-api-python/commit/b052412a5cd1880de5e51f8e4faa0f9663989972))

- **generation**: Regenerate SDK for credential repr redaction
  ([#438](https://github.com/camunda/orchestration-cluster-api-python/pull/438),
  [`b052412`](https://github.com/camunda/orchestration-cluster-api-python/commit/b052412a5cd1880de5e51f8e4faa0f9663989972))

- **generation**: Regenerate SDK for redacted configuration errors
  ([#438](https://github.com/camunda/orchestration-cluster-api-python/pull/438),
  [`b052412`](https://github.com/camunda/orchestration-cluster-api-python/commit/b052412a5cd1880de5e51f8e4faa0f9663989972))

- **generation**: Regenerate SDK for the empty-credential redaction fix
  ([#438](https://github.com/camunda/orchestration-cluster-api-python/pull/438),
  [`b052412`](https://github.com/camunda/orchestration-cluster-api-python/commit/b052412a5cd1880de5e51f8e4faa0f9663989972))

- **generation**: Regenerate SDK for the mixed-invalid-fields redaction fix
  ([#438](https://github.com/camunda/orchestration-cluster-api-python/pull/438),
  [`b052412`](https://github.com/camunda/orchestration-cluster-api-python/commit/b052412a5cd1880de5e51f8e4faa0f9663989972))

- **generation**: Regenerate SDK for the redaction helper signatures
  ([#438](https://github.com/camunda/orchestration-cluster-api-python/pull/438),
  [`b052412`](https://github.com/camunda/orchestration-cluster-api-python/commit/b052412a5cd1880de5e51f8e4faa0f9663989972))

- **generation**: Update generated SDK [skip ci]
  ([`5500057`](https://github.com/camunda/orchestration-cluster-api-python/commit/550005747c6e47b50fcc0d35ea9a4694bd9a1351))

### Testing

- Property-based redaction invariants (pilot)
  ([#438](https://github.com/camunda/orchestration-cluster-api-python/pull/438),
  [`b052412`](https://github.com/camunda/orchestration-cluster-api-python/commit/b052412a5cd1880de5e51f8e4faa0f9663989972))


## v11.0.0-dev.18 (2026-11-19)

### Bug Fixes

- **config**: Do not quote credential values in alias conflict errors
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **config**: Keep credentials out of repr() and str()
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **config**: Stop configuration errors echoing credentials
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

### Chores

- Address review comments - check exception chains and require the success paths
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- Leave alias conflict redaction to the fix PR
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- Require the expected errors in the configuration-rejection sentinel tests
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **auth**: Close four gaps in the sentinel test
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **auth**: Drive the client secret alias and render brace and structured logs
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **auth**: Drive the memoized-401 sentinel test with a manual clock
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **auth**: Format logged exceptions and narrow the token exemption
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **auth**: Render client and provider again after requests
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **auth**: Render logged messages and exc_info as a sink prints them
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **auth**: Require the expected errors in the sync OAuth failure tests
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **auth**: Tighten the sentinel test per review
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **auth**: Widen the sentinel test per review
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **config**: Assert credential suppression across the visible exception chain
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **config**: Keep a rejected credential's error when another field is also invalid
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **config**: Leave empty credentials unredacted
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **config**: Type the redaction helpers with object, not Any
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **gen**: Regenerate for redacted alias conflict errors
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **generation**: Regenerate SDK for credential repr redaction
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **generation**: Regenerate SDK for redacted configuration errors
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **generation**: Regenerate SDK for the empty-credential redaction fix
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **generation**: Regenerate SDK for the mixed-invalid-fields redaction fix
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **generation**: Regenerate SDK for the redaction helper signatures
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **generation**: Update generated SDK [skip ci]
  ([`9568391`](https://github.com/camunda/orchestration-cluster-api-python/commit/956839170adfb2cfaad319a8c3411c5a15d68954))

### Testing

- **auth**: Add the sentinel-secret regression test
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))

- **auth**: Fold repr and invalid-config errors into the sentinel test
  ([#437](https://github.com/camunda/orchestration-cluster-api-python/pull/437),
  [`2f2900e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f2900eba2d9b1358b351e02044a2728a810f0e3))


## v11.0.0-dev.17 (2026-11-19)

### Bug Fixes

- **config**: Do not quote credential values in alias conflict errors
  ([#435](https://github.com/camunda/orchestration-cluster-api-python/pull/435),
  [`4bebfa6`](https://github.com/camunda/orchestration-cluster-api-python/commit/4bebfa6785184a15ef95527f61918d19cbe13e1c))

### Chores

- Leave alias conflict redaction to the fix PR
  ([#435](https://github.com/camunda/orchestration-cluster-api-python/pull/435),
  [`4bebfa6`](https://github.com/camunda/orchestration-cluster-api-python/commit/4bebfa6785184a15ef95527f61918d19cbe13e1c))

- **auth**: Close four gaps in the sentinel test
  ([#435](https://github.com/camunda/orchestration-cluster-api-python/pull/435),
  [`4bebfa6`](https://github.com/camunda/orchestration-cluster-api-python/commit/4bebfa6785184a15ef95527f61918d19cbe13e1c))

- **auth**: Drive the client secret alias and render brace and structured logs
  ([#435](https://github.com/camunda/orchestration-cluster-api-python/pull/435),
  [`4bebfa6`](https://github.com/camunda/orchestration-cluster-api-python/commit/4bebfa6785184a15ef95527f61918d19cbe13e1c))

- **auth**: Drive the memoized-401 sentinel test with a manual clock
  ([#435](https://github.com/camunda/orchestration-cluster-api-python/pull/435),
  [`4bebfa6`](https://github.com/camunda/orchestration-cluster-api-python/commit/4bebfa6785184a15ef95527f61918d19cbe13e1c))

- **auth**: Format logged exceptions and narrow the token exemption
  ([#435](https://github.com/camunda/orchestration-cluster-api-python/pull/435),
  [`4bebfa6`](https://github.com/camunda/orchestration-cluster-api-python/commit/4bebfa6785184a15ef95527f61918d19cbe13e1c))

- **auth**: Render client and provider again after requests
  ([#435](https://github.com/camunda/orchestration-cluster-api-python/pull/435),
  [`4bebfa6`](https://github.com/camunda/orchestration-cluster-api-python/commit/4bebfa6785184a15ef95527f61918d19cbe13e1c))

- **auth**: Render logged messages and exc_info as a sink prints them
  ([#435](https://github.com/camunda/orchestration-cluster-api-python/pull/435),
  [`4bebfa6`](https://github.com/camunda/orchestration-cluster-api-python/commit/4bebfa6785184a15ef95527f61918d19cbe13e1c))

- **auth**: Require the expected errors in the sync OAuth failure tests
  ([#435](https://github.com/camunda/orchestration-cluster-api-python/pull/435),
  [`4bebfa6`](https://github.com/camunda/orchestration-cluster-api-python/commit/4bebfa6785184a15ef95527f61918d19cbe13e1c))

- **auth**: Tighten the sentinel test per review
  ([#435](https://github.com/camunda/orchestration-cluster-api-python/pull/435),
  [`4bebfa6`](https://github.com/camunda/orchestration-cluster-api-python/commit/4bebfa6785184a15ef95527f61918d19cbe13e1c))

- **auth**: Widen the sentinel test per review
  ([#435](https://github.com/camunda/orchestration-cluster-api-python/pull/435),
  [`4bebfa6`](https://github.com/camunda/orchestration-cluster-api-python/commit/4bebfa6785184a15ef95527f61918d19cbe13e1c))

- **gen**: Regenerate for redacted alias conflict errors
  ([#435](https://github.com/camunda/orchestration-cluster-api-python/pull/435),
  [`4bebfa6`](https://github.com/camunda/orchestration-cluster-api-python/commit/4bebfa6785184a15ef95527f61918d19cbe13e1c))

- **generation**: Update generated SDK [skip ci]
  ([`1e522fe`](https://github.com/camunda/orchestration-cluster-api-python/commit/1e522fe529fc7c54ab7cfd310f5abe2a2ac09d70))

### Testing

- **auth**: Add the sentinel-secret regression test
  ([#435](https://github.com/camunda/orchestration-cluster-api-python/pull/435),
  [`4bebfa6`](https://github.com/camunda/orchestration-cluster-api-python/commit/4bebfa6785184a15ef95527f61918d19cbe13e1c))


## v11.0.0-dev.16 (2026-11-19)

### Bug Fixes

- **config**: Stop configuration errors echoing credentials
  ([#431](https://github.com/camunda/orchestration-cluster-api-python/pull/431),
  [`45b5a87`](https://github.com/camunda/orchestration-cluster-api-python/commit/45b5a878c305519501f9f94bf826edd15f3f7b59))

### Chores

- **config**: Assert credential suppression across the visible exception chain
  ([#431](https://github.com/camunda/orchestration-cluster-api-python/pull/431),
  [`45b5a87`](https://github.com/camunda/orchestration-cluster-api-python/commit/45b5a878c305519501f9f94bf826edd15f3f7b59))

- **config**: Keep a rejected credential's error when another field is also invalid
  ([#431](https://github.com/camunda/orchestration-cluster-api-python/pull/431),
  [`45b5a87`](https://github.com/camunda/orchestration-cluster-api-python/commit/45b5a878c305519501f9f94bf826edd15f3f7b59))

- **config**: Leave empty credentials unredacted
  ([#431](https://github.com/camunda/orchestration-cluster-api-python/pull/431),
  [`45b5a87`](https://github.com/camunda/orchestration-cluster-api-python/commit/45b5a878c305519501f9f94bf826edd15f3f7b59))

- **config**: Type the redaction helpers with object, not Any
  ([#431](https://github.com/camunda/orchestration-cluster-api-python/pull/431),
  [`45b5a87`](https://github.com/camunda/orchestration-cluster-api-python/commit/45b5a878c305519501f9f94bf826edd15f3f7b59))

- **generation**: Regenerate SDK for redacted configuration errors
  ([#431](https://github.com/camunda/orchestration-cluster-api-python/pull/431),
  [`45b5a87`](https://github.com/camunda/orchestration-cluster-api-python/commit/45b5a878c305519501f9f94bf826edd15f3f7b59))

- **generation**: Regenerate SDK for the empty-credential redaction fix
  ([#431](https://github.com/camunda/orchestration-cluster-api-python/pull/431),
  [`45b5a87`](https://github.com/camunda/orchestration-cluster-api-python/commit/45b5a878c305519501f9f94bf826edd15f3f7b59))

- **generation**: Regenerate SDK for the mixed-invalid-fields redaction fix
  ([#431](https://github.com/camunda/orchestration-cluster-api-python/pull/431),
  [`45b5a87`](https://github.com/camunda/orchestration-cluster-api-python/commit/45b5a878c305519501f9f94bf826edd15f3f7b59))

- **generation**: Regenerate SDK for the redaction helper signatures
  ([#431](https://github.com/camunda/orchestration-cluster-api-python/pull/431),
  [`45b5a87`](https://github.com/camunda/orchestration-cluster-api-python/commit/45b5a878c305519501f9f94bf826edd15f3f7b59))

- **generation**: Update generated SDK [skip ci]
  ([`9ff7a61`](https://github.com/camunda/orchestration-cluster-api-python/commit/9ff7a61f2a8b07032d7562ac4cf5408081a8ebe6))

- **generation**: Update generated SDK [skip ci]
  ([`d224799`](https://github.com/camunda/orchestration-cluster-api-python/commit/d224799234fa61cc7fc4a10346fc361969369f48))

### Continuous Integration

- Backport to stable branches with sdk-infra's shared workflow
  ([#460](https://github.com/camunda/orchestration-cluster-api-python/pull/460),
  [`26e4928`](https://github.com/camunda/orchestration-cluster-api-python/commit/26e492814a9c82d1d992a2fca088b6dc763e1ed0))


## v11.0.0-dev.15 (2026-11-19)

### Bug Fixes

- **runtime**: Attribute User-Agent on exported low-level clients
  ([#477](https://github.com/camunda/orchestration-cluster-api-python/pull/477),
  [`be03747`](https://github.com/camunda/orchestration-cluster-api-python/commit/be03747b551ef6a80b73250156f744bccf9a10f5))

- **runtime**: Compose OAuth token request User-Agent with SDK token
  ([#477](https://github.com/camunda/orchestration-cluster-api-python/pull/477),
  [`be03747`](https://github.com/camunda/orchestration-cluster-api-python/commit/be03747b551ef6a80b73250156f744bccf9a10f5))

- **runtime**: Preserve caller user-agent suffixes when composing header
  ([#477](https://github.com/camunda/orchestration-cluster-api-python/pull/477),
  [`be03747`](https://github.com/camunda/orchestration-cluster-api-python/commit/be03747b551ef6a80b73250156f744bccf9a10f5))

### Chores

- Add CODEOWNERS for the clients and SDKs pod
  ([#410](https://github.com/camunda/orchestration-cluster-api-python/pull/410),
  [`c8b973f`](https://github.com/camunda/orchestration-cluster-api-python/commit/c8b973ff359c0a7ca8dede418f5bb5d5bae7f2ae))

- Catch five more API breaks the compatibility checker missed
  ([#470](https://github.com/camunda/orchestration-cluster-api-python/pull/470),
  [`988b976`](https://github.com/camunda/orchestration-cluster-api-python/commit/988b9767956cc43c2a9703c3acff12fd67806448))

- Catch instance attribute, typevar, value and variadic breaks in api-compat
  ([#466](https://github.com/camunda/orchestration-cluster-api-python/pull/466),
  [`adb8d60`](https://github.com/camunda/orchestration-cluster-api-python/commit/adb8d602959fbc90a42332559162dbab00c8bb33))

- Check defaulted model fields and method binding in api-compat
  ([#466](https://github.com/camunda/orchestration-cluster-api-python/pull/466),
  [`adb8d60`](https://github.com/camunda/orchestration-cluster-api-python/commit/adb8d602959fbc90a42332559162dbab00c8bb33))

- Check protocol variadics and exempt unused model fields
  ([#470](https://github.com/camunda/orchestration-cluster-api-python/pull/470),
  [`988b976`](https://github.com/camunda/orchestration-cluster-api-python/commit/988b9767956cc43c2a9703c3acff12fd67806448))

- Close api-compat gaps from review and re-gate after release retries
  ([#466](https://github.com/camunda/orchestration-cluster-api-python/pull/466),
  [`adb8d60`](https://github.com/camunda/orchestration-cluster-api-python/commit/adb8d602959fbc90a42332559162dbab00c8bb33))

- Compare class values and inherited generic APIs
  ([#466](https://github.com/camunda/orchestration-cluster-api-python/pull/466),
  [`adb8d60`](https://github.com/camunda/orchestration-cluster-api-python/commit/adb8d602959fbc90a42332559162dbab00c8bb33))

- Compare typevar domains and reject duplicate variadic binding
  ([#466](https://github.com/camunda/orchestration-cluster-api-python/pull/466),
  [`adb8d60`](https://github.com/camunda/orchestration-cluster-api-python/commit/adb8d602959fbc90a42332559162dbab00c8bb33))

- Count API break approvals only on the release line
  ([#472](https://github.com/camunda/orchestration-cluster-api-python/pull/472),
  [`785cc8f`](https://github.com/camunda/orchestration-cluster-api-python/commit/785cc8fef9f239ea52576a0b9363823080e6aa89))

- Exclude model deserializers from type direction roots
  ([#466](https://github.com/camunda/orchestration-cluster-api-python/pull/466),
  [`adb8d60`](https://github.com/camunda/orchestration-cluster-api-python/commit/adb8d602959fbc90a42332559162dbab00c8bb33))

- Ignore compiler-generated annotation hooks in api-compat
  ([#466](https://github.com/camunda/orchestration-cluster-api-python/pull/466),
  [`adb8d60`](https://github.com/camunda/orchestration-cluster-api-python/commit/adb8d602959fbc90a42332559162dbab00c8bb33))

- Preserve Python export and call semantics in API checks
  ([#470](https://github.com/camunda/orchestration-cluster-api-python/pull/470),
  [`988b976`](https://github.com/camunda/orchestration-cluster-api-python/commit/988b9767956cc43c2a9703c3acff12fd67806448))

- Regenerate SDK and add examples for process definition suspension
  ([#475](https://github.com/camunda/orchestration-cluster-api-python/pull/475),
  [`22afb97`](https://github.com/camunda/orchestration-cluster-api-python/commit/22afb97905b0b9e89b3c82ccf9dcedae25c4ca2d))

- Resolve postponed TypedDict key qualifiers
  ([#466](https://github.com/camunda/orchestration-cluster-api-python/pull/466),
  [`adb8d60`](https://github.com/camunda/orchestration-cluster-api-python/commit/adb8d602959fbc90a42332559162dbab00c8bb33))

- Skip overload introspection tests on python 3.10
  ([#466](https://github.com/camunda/orchestration-cluster-api-python/pull/466),
  [`adb8d60`](https://github.com/camunda/orchestration-cluster-api-python/commit/adb8d602959fbc90a42332559162dbab00c8bb33))

- Type the approval-search test parameters
  ([#470](https://github.com/camunda/orchestration-cluster-api-python/pull/470),
  [`988b976`](https://github.com/camunda/orchestration-cluster-api-python/commit/988b9767956cc43c2a9703c3acff12fd67806448))

- **deps**: Refresh stale npm overrides to clear Dependabot alerts
  ([#414](https://github.com/camunda/orchestration-cluster-api-python/pull/414),
  [`ddfbda1`](https://github.com/camunda/orchestration-cluster-api-python/commit/ddfbda1d794f1880831fadaafc42f3ffbe1feea6))

- **deps**: Require soupsieve 4 by gating docs deps to python 3.11.5+
  ([#415](https://github.com/camunda/orchestration-cluster-api-python/pull/415),
  [`035026c`](https://github.com/camunda/orchestration-cluster-api-python/commit/035026cfa9e985f21e4de2f660a4a251b1be8722))

- **deps**: Update dependency @camunda8/sdk-infra to v1.14.1
  ([#421](https://github.com/camunda/orchestration-cluster-api-python/pull/421),
  [`203a7a2`](https://github.com/camunda/orchestration-cluster-api-python/commit/203a7a226d5e214768f71f9395057e1d8493c11f))

- **deps**: Update dependency @camunda8/sdk-infra to v1.15.0
  ([#455](https://github.com/camunda/orchestration-cluster-api-python/pull/455),
  [`133ae0e`](https://github.com/camunda/orchestration-cluster-api-python/commit/133ae0e313b44fd0881b0f8d0a5d0a108c90e2af))

- **deps**: Update dependency @camunda8/sdk-infra to v1.16.0
  ([#456](https://github.com/camunda/orchestration-cluster-api-python/pull/456),
  [`d856ad4`](https://github.com/camunda/orchestration-cluster-api-python/commit/d856ad48a772edd783d8a03807a78438f61020f8))

- **deps**: Update dependency @camunda8/sdk-infra to v1.16.1
  ([#461](https://github.com/camunda/orchestration-cluster-api-python/pull/461),
  [`0505a68`](https://github.com/camunda/orchestration-cluster-api-python/commit/0505a6876b298697089e6e3959a552aa1e910086))

- **deps**: Update dependency @camunda8/sdk-infra to v1.16.2
  ([#463](https://github.com/camunda/orchestration-cluster-api-python/pull/463),
  [`52c53cb`](https://github.com/camunda/orchestration-cluster-api-python/commit/52c53cb717594607ebc3989b0c9698e222137d79))

- **deps**: Update dependency @camunda8/sdk-infra to v1.16.3
  ([#464](https://github.com/camunda/orchestration-cluster-api-python/pull/464),
  [`3e67b9a`](https://github.com/camunda/orchestration-cluster-api-python/commit/3e67b9a8b4fe7082e4a150f81ca8500750d45e5a))

- **deps**: Update dependency camunda-schema-bundler to v2.4.8
  ([#451](https://github.com/camunda/orchestration-cluster-api-python/pull/451),
  [`3b2b8f7`](https://github.com/camunda/orchestration-cluster-api-python/commit/3b2b8f781421209b9985aff4bf2787dcf485eec3))

- **deps**: Update dependency camunda-schema-bundler to v2.4.9
  ([#453](https://github.com/camunda/orchestration-cluster-api-python/pull/453),
  [`913b57d`](https://github.com/camunda/orchestration-cluster-api-python/commit/913b57d3daa6e4f00c1f342f00b28f1de07fb547))

- **generation**: Regenerate SDK for attributable User-Agent
  ([#477](https://github.com/camunda/orchestration-cluster-api-python/pull/477),
  [`be03747`](https://github.com/camunda/orchestration-cluster-api-python/commit/be03747b551ef6a80b73250156f744bccf9a10f5))

- **generation**: Regenerate SDK for low-level client User-Agent attribution
  ([#477](https://github.com/camunda/orchestration-cluster-api-python/pull/477),
  [`be03747`](https://github.com/camunda/orchestration-cluster-api-python/commit/be03747b551ef6a80b73250156f744bccf9a10f5))

- **generation**: Regenerate SDK for OAuth user-agent composition
  ([#477](https://github.com/camunda/orchestration-cluster-api-python/pull/477),
  [`be03747`](https://github.com/camunda/orchestration-cluster-api-python/commit/be03747b551ef6a80b73250156f744bccf9a10f5))

- **generation**: Regenerate SDK for process definition suspension API
  ([#475](https://github.com/camunda/orchestration-cluster-api-python/pull/475),
  [`22afb97`](https://github.com/camunda/orchestration-cluster-api-python/commit/22afb97905b0b9e89b3c82ccf9dcedae25c4ca2d))

- **generation**: Regenerate SDK for user-agent suffix preservation
  ([#477](https://github.com/camunda/orchestration-cluster-api-python/pull/477),
  [`be03747`](https://github.com/camunda/orchestration-cluster-api-python/commit/be03747b551ef6a80b73250156f744bccf9a10f5))

- **generation**: Update generated SDK [skip ci]
  ([`3eecf96`](https://github.com/camunda/orchestration-cluster-api-python/commit/3eecf96f1f826242896fd3adac885799002c9a92))

- **generation**: Update generated SDK [skip ci]
  ([`6d859d3`](https://github.com/camunda/orchestration-cluster-api-python/commit/6d859d3657a22ad34e2c47361d54a59c85c724a6))

- **generation**: Update generated SDK [skip ci]
  ([`4d00e02`](https://github.com/camunda/orchestration-cluster-api-python/commit/4d00e028407f18520eda986a337b1c0a8caee8d6))

- **generation**: Update generated SDK [skip ci]
  ([`671646f`](https://github.com/camunda/orchestration-cluster-api-python/commit/671646f0199f180a377ebd8ca6f2716d113b0a60))

### Continuous Integration

- Accept API break approvals only after the published release
  ([#472](https://github.com/camunda/orchestration-cluster-api-python/pull/472),
  [`785cc8f`](https://github.com/camunda/orchestration-cluster-api-python/commit/785cc8fef9f239ea52576a0b9363823080e6aa89))

- Block public API breaks on stable branches
  ([#466](https://github.com/camunda/orchestration-cluster-api-python/pull/466),
  [`adb8d60`](https://github.com/camunda/orchestration-cluster-api-python/commit/adb8d602959fbc90a42332559162dbab00c8bb33))

- Scope api-compat approvals and close checker gaps
  ([#470](https://github.com/camunda/orchestration-cluster-api-python/pull/470),
  [`988b976`](https://github.com/camunda/orchestration-cluster-api-python/commit/988b9767956cc43c2a9703c3acff12fd67806448))

- Scope api-compat approvals to the changes they cover
  ([#470](https://github.com/camunda/orchestration-cluster-api-python/pull/470),
  [`988b976`](https://github.com/camunda/orchestration-cluster-api-python/commit/988b9767956cc43c2a9703c3acff12fd67806448))

### Documentation

- Add process definition suspend and resume examples
  ([#475](https://github.com/camunda/orchestration-cluster-api-python/pull/475),
  [`22afb97`](https://github.com/camunda/orchestration-cluster-api-python/commit/22afb97905b0b9e89b3c82ccf9dcedae25c4ca2d))

### Features

- Send attributable User-Agent on REST and OAuth requests
  ([#477](https://github.com/camunda/orchestration-cluster-api-python/pull/477),
  [`be03747`](https://github.com/camunda/orchestration-cluster-api-python/commit/be03747b551ef6a80b73250156f744bccf9a10f5))

### Testing

- Assert attributable User-Agent on REST and OAuth requests (red)
  ([#477](https://github.com/camunda/orchestration-cluster-api-python/pull/477),
  [`be03747`](https://github.com/camunda/orchestration-cluster-api-python/commit/be03747b551ef6a80b73250156f744bccf9a10f5))


## v11.0.0-dev.14 (2026-11-12)

### Bug Fixes

- Cast int items to float for number semantic array aliases
  ([#395](https://github.com/camunda/orchestration-cluster-api-python/pull/395),
  [`d06c98f`](https://github.com/camunda/orchestration-cluster-api-python/commit/d06c98fc72493026dee82d89b452238e222bc3f3))

- Emit WithJsonSchema on semantic array alias items
  ([#395](https://github.com/camunda/orchestration-cluster-api-python/pull/395),
  [`d06c98f`](https://github.com/camunda/orchestration-cluster-api-python/commit/d06c98fc72493026dee82d89b452238e222bc3f3))

- Make generated array alias models (TagSet) importable and valid
  ([#395](https://github.com/camunda/orchestration-cluster-api-python/pull/395),
  [`d06c98f`](https://github.com/camunda/orchestration-cluster-api-python/commit/d06c98fc72493026dee82d89b452238e222bc3f3))

### Chores

- Check semantic array items against their primitive base type
  ([#395](https://github.com/camunda/orchestration-cluster-api-python/pull/395),
  [`d06c98f`](https://github.com/camunda/orchestration-cluster-api-python/commit/d06c98fc72493026dee82d89b452238e222bc3f3))

- Let the module-import guard tolerate deprecation warnings
  ([#395](https://github.com/camunda/orchestration-cluster-api-python/pull/395),
  [`d06c98f`](https://github.com/camunda/orchestration-cluster-api-python/commit/d06c98fc72493026dee82d89b452238e222bc3f3))

- **generation**: Regenerate SDK for TagSet alias model fix
  ([#395](https://github.com/camunda/orchestration-cluster-api-python/pull/395),
  [`d06c98f`](https://github.com/camunda/orchestration-cluster-api-python/commit/d06c98fc72493026dee82d89b452238e222bc3f3))

- **generation**: Regenerate SDK for WithJsonSchema on semantic array alias items
  ([#395](https://github.com/camunda/orchestration-cluster-api-python/pull/395),
  [`d06c98f`](https://github.com/camunda/orchestration-cluster-api-python/commit/d06c98fc72493026dee82d89b452238e222bc3f3))

- **generation**: Update generated SDK [skip ci]
  ([`3e0764e`](https://github.com/camunda/orchestration-cluster-api-python/commit/3e0764e4a745a10923cf78d70ba47b2e4db34d35))


## v11.0.0-dev.13 (2026-11-12)

### Bug Fixes

- Propagate caller cancellation from JobWorker.aclose() on Python 3.10
  ([#392](https://github.com/camunda/orchestration-cluster-api-python/pull/392),
  [`7c24da3`](https://github.com/camunda/orchestration-cluster-api-python/commit/7c24da385a21e5df171d2cf499826a556cb1d836))

- Retrieve polling-task failure when aclose() is cancelled
  ([#392](https://github.com/camunda/orchestration-cluster-api-python/pull/392),
  [`7c24da3`](https://github.com/camunda/orchestration-cluster-api-python/commit/7c24da385a21e5df171d2cf499826a556cb1d836))

### Chores

- **generation**: Regenerate SDK for aclose() cancelled-cleanup fix
  ([#392](https://github.com/camunda/orchestration-cluster-api-python/pull/392),
  [`7c24da3`](https://github.com/camunda/orchestration-cluster-api-python/commit/7c24da385a21e5df171d2cf499826a556cb1d836))

- **generation**: Regenerate SDK for JobWorker.aclose() fix
  ([#392](https://github.com/camunda/orchestration-cluster-api-python/pull/392),
  [`7c24da3`](https://github.com/camunda/orchestration-cluster-api-python/commit/7c24da385a21e5df171d2cf499826a556cb1d836))

- **generation**: Update generated SDK [skip ci]
  ([`edaafda`](https://github.com/camunda/orchestration-cluster-api-python/commit/edaafdae315c09c214fef6d901240de7ac98a6cd))


## v11.0.0-dev.12 (2026-11-12)

### Bug Fixes

- **deps**: Exclude httpx 1.0, which breaks every SDK version
  ([`9135a6e`](https://github.com/camunda/orchestration-cluster-api-python/commit/9135a6ea869abf9b971b979de31506b74cc6612d))

### Chores

- **deps**: Update dependency camunda-schema-bundler to v2.4.7
  ([#408](https://github.com/camunda/orchestration-cluster-api-python/pull/408),
  [`133fd9e`](https://github.com/camunda/orchestration-cluster-api-python/commit/133fd9e8c8497e1dc6f82c7dfa7924e54d1ef0d6))

- **generation**: Update generated SDK [skip ci]
  ([`f568ab6`](https://github.com/camunda/orchestration-cluster-api-python/commit/f568ab646c1f257a7d2cec915383dd803a10ae79))


## v11.0.0-dev.11 (2026-11-12)

### Bug Fixes

- Support openapi-python-client 0.29 and keep generated SDK on Python 3.10
  ([`3616a0d`](https://github.com/camunda/orchestration-cluster-api-python/commit/3616a0d7cf63d2d2c8d2e265461fbe5c429d77d6))

### Chores

- **generation**: Regenerate SDK for openapi-python-client 0.29.1
  ([`497bfef`](https://github.com/camunda/orchestration-cluster-api-python/commit/497bfefc90c7e8b537ad386dc4f2dc242d4ec6b5))


## v11.0.0-dev.10 (2026-11-12)

### Chores

- Address review comments - distinguish regeneration from publication
  ([#117](https://github.com/camunda/orchestration-cluster-api-python/pull/117),
  [`0dbe852`](https://github.com/camunda/orchestration-cluster-api-python/commit/0dbe8525fbf0fd2a3405434963909d364c73d5c0))

- **generation**: Regenerate SDK for CAMUNDA_HTTP_MAX_CONNECTIONS support
  ([#381](https://github.com/camunda/orchestration-cluster-api-python/pull/381),
  [`9aa5f6f`](https://github.com/camunda/orchestration-cluster-api-python/commit/9aa5f6feb29d23517955543d3276374f048bdef7))

- **generation**: Regenerate SDK for upstream spec drift
  ([#381](https://github.com/camunda/orchestration-cluster-api-python/pull/381),
  [`9aa5f6f`](https://github.com/camunda/orchestration-cluster-api-python/commit/9aa5f6feb29d23517955543d3276374f048bdef7))

- **generation**: Update generated SDK [skip ci]
  ([`571f43e`](https://github.com/camunda/orchestration-cluster-api-python/commit/571f43ed2d39ad4afc4948c62300248c5742ab43))

### Documentation

- Document backport workflow for generator fixes to stable branches
  ([#117](https://github.com/camunda/orchestration-cluster-api-python/pull/117),
  [`0dbe852`](https://github.com/camunda/orchestration-cluster-api-python/commit/0dbe8525fbf0fd2a3405434963909d364c73d5c0))

### Features

- Expose CAMUNDA_HTTP_MAX_CONNECTIONS configuration key for httpx pool limits
  ([#381](https://github.com/camunda/orchestration-cluster-api-python/pull/381),
  [`9aa5f6f`](https://github.com/camunda/orchestration-cluster-api-python/commit/9aa5f6feb29d23517955543d3276374f048bdef7))


## v11.0.0-dev.9 (2026-11-12)

### Bug Fixes

- Declare sniffio runtime dependency and document connection pool limits
  ([#379](https://github.com/camunda/orchestration-cluster-api-python/pull/379),
  [`d88a554`](https://github.com/camunda/orchestration-cluster-api-python/commit/d88a55486291e96669ad525bc4b055b42cc14c74))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`fd81bd9`](https://github.com/camunda/orchestration-cluster-api-python/commit/fd81bd97201b54440f9141fc1ef4e3dfb79ebb32))

- **generation**: Update generated SDK [skip ci]
  ([`a30063c`](https://github.com/camunda/orchestration-cluster-api-python/commit/a30063cfaed61c64d3844dd04ce53e42d165754f))

### Continuous Integration

- **publish**: Clean dist and revalidate stable major before each release attempt
  ([#374](https://github.com/camunda/orchestration-cluster-api-python/pull/374),
  [`456cb9b`](https://github.com/camunda/orchestration-cluster-api-python/commit/456cb9b6fb59c746e86a65c1c6f9416ba08b2b70))

- **publish**: Retry release and generation pushes when main moves mid-run
  ([#374](https://github.com/camunda/orchestration-cluster-api-python/pull/374),
  [`456cb9b`](https://github.com/camunda/orchestration-cluster-api-python/commit/456cb9b6fb59c746e86a65c1c6f9416ba08b2b70))


## v11.0.0-dev.8 (2026-11-11)

### Bug Fixes

- Pass the Vault JWT secrets to sdk-slack-community-notify
  ([`7edbd8d`](https://github.com/camunda/orchestration-cluster-api-python/commit/7edbd8d8f3c6c0c428ebfa70fba70a6c67632e5b))

### Chores

- **deps**: Update dependency @camunda8/sdk-infra to v1.14.0
  ([#371](https://github.com/camunda/orchestration-cluster-api-python/pull/371),
  [`212da52`](https://github.com/camunda/orchestration-cluster-api-python/commit/212da52e6998a410a33ff5843dd26f701891c68e))

- **deps**: Update dependency camunda-schema-bundler to v2.4.6
  ([#372](https://github.com/camunda/orchestration-cluster-api-python/pull/372),
  [`2a6385e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2a6385e49e37cb5ef09491f9b535fb7ea6a618c1))

- **generation**: Update generated SDK [skip ci]
  ([`004c4f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/004c4f359a0bb57caa8124c1ea62942678c337e4))


## v11.0.0-dev.7 (2026-11-09)

### Bug Fixes

- **deps**: Update dependency anyio to v4.14.2 [security]
  ([#351](https://github.com/camunda/orchestration-cluster-api-python/pull/351),
  [`3f32879`](https://github.com/camunda/orchestration-cluster-api-python/commit/3f3287913e89567a41203a0d9343975a309a97b0))

- **deps**: Update dependency certifi to v2026.10.18 [security]
  ([#352](https://github.com/camunda/orchestration-cluster-api-python/pull/352),
  [`d842df0`](https://github.com/camunda/orchestration-cluster-api-python/commit/d842df08267221e3cc080db56b5f5907716906a8))

- **deps**: Update dependency gitpython to v3.2.1 [security]
  ([#353](https://github.com/camunda/orchestration-cluster-api-python/pull/353),
  [`39cf74e`](https://github.com/camunda/orchestration-cluster-api-python/commit/39cf74ebebd1864725c05e498440774a8e48d842))

- **deps**: Update dependency starlette to v1 [security]
  ([#355](https://github.com/camunda/orchestration-cluster-api-python/pull/355),
  [`53579e0`](https://github.com/camunda/orchestration-cluster-api-python/commit/53579e068dea68c4fc8e0b89df7d6c14ee48b3c7))

- **deps**: Update dependency urllib3 to v2.8.0 [security]
  ([#354](https://github.com/camunda/orchestration-cluster-api-python/pull/354),
  [`c54a70b`](https://github.com/camunda/orchestration-cluster-api-python/commit/c54a70b130508797de44862bacc14d4df19968f3))

### Chores

- **generation**: Regenerate SDK for upstream spec drift
  ([#349](https://github.com/camunda/orchestration-cluster-api-python/pull/349),
  [`ffcc6f7`](https://github.com/camunda/orchestration-cluster-api-python/commit/ffcc6f72fa22e82ab471c8b2cfae8122e5a0f646))

- **generation**: Update generated SDK [skip ci]
  ([`1f2cabe`](https://github.com/camunda/orchestration-cluster-api-python/commit/1f2cabed2f7e821a9c92b12a4320d5f1c6985988))


## v11.0.0-dev.6 (2026-11-04)

### Chores

- Add issue forms and issue labelling workflow
  ([#343](https://github.com/camunda/orchestration-cluster-api-python/pull/343),
  [`9adc8c3`](https://github.com/camunda/orchestration-cluster-api-python/commit/9adc8c3aae1fbb32f6b2e6248c5c4efeccb35ae2))

- Run dependency review from the base branch
  ([#339](https://github.com/camunda/orchestration-cluster-api-python/pull/339),
  [`bf05841`](https://github.com/camunda/orchestration-cluster-api-python/commit/bf058414b69bd498669728a5be99f248b672c8e1))

- **deps**: Update dependency @camunda8/sdk-infra to v1.12.6
  ([#335](https://github.com/camunda/orchestration-cluster-api-python/pull/335),
  [`06616ae`](https://github.com/camunda/orchestration-cluster-api-python/commit/06616ae588fdcd632c779d37ed154d94c511055f))

- **deps**: Update dependency @camunda8/sdk-infra to v1.13.0
  ([#344](https://github.com/camunda/orchestration-cluster-api-python/pull/344),
  [`3ac69ca`](https://github.com/camunda/orchestration-cluster-api-python/commit/3ac69ca33226a354ab13d6c2fd8934f8ef1cc6f0))

- **generation**: Inject the lookupUserTask example into client docstrings
  ([#347](https://github.com/camunda/orchestration-cluster-api-python/pull/347),
  [`48328e6`](https://github.com/camunda/orchestration-cluster-api-python/commit/48328e615b4f1cdf9c9e160988d6ce2d17b6f469))

- **generation**: Regenerate SDK for lookupUserTask and typed expression tenantId
  ([#347](https://github.com/camunda/orchestration-cluster-api-python/pull/347),
  [`48328e6`](https://github.com/camunda/orchestration-cluster-api-python/commit/48328e615b4f1cdf9c9e160988d6ce2d17b6f469))

- **generation**: Update generated SDK [skip ci]
  ([`b4bb1e9`](https://github.com/camunda/orchestration-cluster-api-python/commit/b4bb1e90f02600f0425650ffd4e6e19a4ca5fd2e))

### Continuous Integration

- Add dependency review gate for pull requests
  ([#339](https://github.com/camunda/orchestration-cluster-api-python/pull/339),
  [`bf05841`](https://github.com/camunda/orchestration-cluster-api-python/commit/bf058414b69bd498669728a5be99f248b672c8e1))

- Release and auto-merge renovate vulnerability fixes
  ([#340](https://github.com/camunda/orchestration-cluster-api-python/pull/340),
  [`64abfe4`](https://github.com/camunda/orchestration-cluster-api-python/commit/64abfe4f3c04c2e913ec5448bf8dfaecf91d92dc))

### Features

- Add example coverage for lookupUserTask
  ([#347](https://github.com/camunda/orchestration-cluster-api-python/pull/347),
  [`48328e6`](https://github.com/camunda/orchestration-cluster-api-python/commit/48328e615b4f1cdf9c9e160988d6ce2d17b6f469))

- Support lookupUserTask and typed expression tenantId
  ([#347](https://github.com/camunda/orchestration-cluster-api-python/pull/347),
  [`48328e6`](https://github.com/camunda/orchestration-cluster-api-python/commit/48328e615b4f1cdf9c9e160988d6ce2d17b6f469))

### Testing

- Expect TenantId on ExpressionEvaluationRequest.tenant_id
  ([#347](https://github.com/camunda/orchestration-cluster-api-python/pull/347),
  [`48328e6`](https://github.com/camunda/orchestration-cluster-api-python/commit/48328e615b4f1cdf9c9e160988d6ce2d17b6f469))

- Give the typed-variables fixture non-null variable metadata
  ([`16c1115`](https://github.com/camunda/orchestration-cluster-api-python/commit/16c1115795f1e57f9fd4e12c1e5b59acc412a2bf))


## v11.0.0-dev.5 (2026-10-25)

### Bug Fixes

- **hooks**: Restore semantic branding on $ref and title-named model fields
  ([#331](https://github.com/camunda/orchestration-cluster-api-python/pull/331),
  [`343c1dd`](https://github.com/camunda/orchestration-cluster-api-python/commit/343c1dd9000d2fa240cae29a2e1346fc4605ca75))

### Chores

- **generation**: Regenerate SDK for restored example branding in docstrings
  ([#331](https://github.com/camunda/orchestration-cluster-api-python/pull/331),
  [`343c1dd`](https://github.com/camunda/orchestration-cluster-api-python/commit/343c1dd9000d2fa240cae29a2e1346fc4605ca75))

- **generation**: Regenerate SDK for restored semantic field branding
  ([#331](https://github.com/camunda/orchestration-cluster-api-python/pull/331),
  [`343c1dd`](https://github.com/camunda/orchestration-cluster-api-python/commit/343c1dd9000d2fa240cae29a2e1346fc4605ca75))

- **generation**: Update generated SDK [skip ci]
  ([`9783e3b`](https://github.com/camunda/orchestration-cluster-api-python/commit/9783e3bb6936fcb1fb73c633b44f5156b3b6ade1))

- **lint**: Raise escape-hatch baseline for semantic-type hook casts
  ([#331](https://github.com/camunda/orchestration-cluster-api-python/pull/331),
  [`343c1dd`](https://github.com/camunda/orchestration-cluster-api-python/commit/343c1dd9000d2fa240cae29a2e1346fc4605ca75))


## v11.0.0-dev.4 (2026-10-24)

### Bug Fixes

- Track spec main — rename process-creation variables model in integration tests
  ([#325](https://github.com/camunda/orchestration-cluster-api-python/pull/325),
  [`9154055`](https://github.com/camunda/orchestration-cluster-api-python/commit/91540552ecc3af6c1de3f616771347fa91641bd1))

- **cluster**: Anchor cluster-admin URL rewrite to the configured base path
  ([#326](https://github.com/camunda/orchestration-cluster-api-python/pull/326),
  [`2bae669`](https://github.com/camunda/orchestration-cluster-api-python/commit/2bae669a1bde5fa502a0077edbfbefffde3f1b0d))

- **cluster**: Default omitted base_url to /v2 and anchor on encoded raw path
  ([#326](https://github.com/camunda/orchestration-cluster-api-python/pull/326),
  [`2bae669`](https://github.com/camunda/orchestration-cluster-api-python/commit/2bae669a1bde5fa502a0077edbfbefffde3f1b0d))

- **cluster**: Serve cluster-admin operations at the bare root
  ([#326](https://github.com/camunda/orchestration-cluster-api-python/pull/326),
  [`2bae669`](https://github.com/camunda/orchestration-cluster-api-python/commit/2bae669a1bde5fa502a0077edbfbefffde3f1b0d))

### Chores

- **generation**: Regenerate SDK for addClock example injection
  ([#325](https://github.com/camunda/orchestration-cluster-api-python/pull/325),
  [`9154055`](https://github.com/camunda/orchestration-cluster-api-python/commit/91540552ecc3af6c1de3f616771347fa91641bd1))

- **generation**: Regenerate SDK for anchored cluster-admin URL rewrite
  ([#326](https://github.com/camunda/orchestration-cluster-api-python/pull/326),
  [`2bae669`](https://github.com/camunda/orchestration-cluster-api-python/commit/2bae669a1bde5fa502a0077edbfbefffde3f1b0d))

- **generation**: Regenerate SDK for cluster-admin bare-root routing
  ([#326](https://github.com/camunda/orchestration-cluster-api-python/pull/326),
  [`2bae669`](https://github.com/camunda/orchestration-cluster-api-python/commit/2bae669a1bde5fa502a0077edbfbefffde3f1b0d))

- **generation**: Regenerate SDK for encoded base-path anchor
  ([#326](https://github.com/camunda/orchestration-cluster-api-python/pull/326),
  [`2bae669`](https://github.com/camunda/orchestration-cluster-api-python/commit/2bae669a1bde5fa502a0077edbfbefffde3f1b0d))

- **generation**: Regenerate SDK for spec main refresh (variables model rename, variable metadata)
  ([#325](https://github.com/camunda/orchestration-cluster-api-python/pull/325),
  [`9154055`](https://github.com/camunda/orchestration-cluster-api-python/commit/91540552ecc3af6c1de3f616771347fa91641bd1))

- **generation**: Update generated SDK [skip ci]
  ([`172be80`](https://github.com/camunda/orchestration-cluster-api-python/commit/172be80c5486ec94bc9ce4861d7026eb2109e486))

### Features

- Add example coverage for addClock
  ([#325](https://github.com/camunda/orchestration-cluster-api-python/pull/325),
  [`9154055`](https://github.com/camunda/orchestration-cluster-api-python/commit/91540552ecc3af6c1de3f616771347fa91641bd1))


## v11.0.0-dev.3 (2026-10-20)

### Chores

- **generation**: Regenerate SDK for get clock
  ([#320](https://github.com/camunda/orchestration-cluster-api-python/pull/320),
  [`63aa319`](https://github.com/camunda/orchestration-cluster-api-python/commit/63aa319933eb768484d7051c138e06fa587cf32e))

- **generation**: Update generated SDK [skip ci]
  ([`803f59a`](https://github.com/camunda/orchestration-cluster-api-python/commit/803f59a792b447b784f31810a31aa0e0e1cf54a7))

### Documentation

- Add get clock example
  ([#320](https://github.com/camunda/orchestration-cluster-api-python/pull/320),
  [`63aa319`](https://github.com/camunda/orchestration-cluster-api-python/commit/63aa319933eb768484d7051c138e06fa587cf32e))

### Features

- Add example coverage for getClock
  ([#320](https://github.com/camunda/orchestration-cluster-api-python/pull/320),
  [`63aa319`](https://github.com/camunda/orchestration-cluster-api-python/commit/63aa319933eb768484d7051c138e06fa587cf32e))


## v11.0.0-dev.2 (2026-10-18)

### Bug Fixes

- **generation**: Regenerate for nullable legacy result fields and batch filter docs
  ([`a62cdf8`](https://github.com/camunda/orchestration-cluster-api-python/commit/a62cdf8a083d375b45e636762fd95d29681db8ba))

### Build System

- Track the Camunda 8.11 spec and server on main
  ([`9dc0508`](https://github.com/camunda/orchestration-cluster-api-python/commit/9dc0508b324b24438229eb554e3cf8a4f96b5557))

### Chores

- Add stable/10 to Renovate as a patch-only branch
  ([`863633c`](https://github.com/camunda/orchestration-cluster-api-python/commit/863633cf2bef6ee2994451b9e9ea22fd1094e954))

- **generation**: Regenerate SDK for the camunda main spec
  ([`d657399`](https://github.com/camunda/orchestration-cluster-api-python/commit/d6573993392eb7b771a939a75d7b4f2ed13c1f81))

### Documentation

- Fix the runbook for cutting a new stable line
  ([`c2515dc`](https://github.com/camunda/orchestration-cluster-api-python/commit/c2515dc672f39281bc34a3c5b57275b01fdec20d))

- Pass plain JSON values in the cluster variable examples
  ([`5ebb70c`](https://github.com/camunda/orchestration-cluster-api-python/commit/5ebb70c231766582c7ab3280b4c8bf1fa3d9e814))

- Pin the spec in the stable release commit
  ([`344f30e`](https://github.com/camunda/orchestration-cluster-api-python/commit/344f30e8e9610b456368aa0f729e70a539239baf))


## v10.1.0-dev.44 (2026-10-09)

### Build System

- Install the pre-push hook correctly from a linked git worktree
  ([#309](https://github.com/camunda/orchestration-cluster-api-python/pull/309),
  [`04b9961`](https://github.com/camunda/orchestration-cluster-api-python/commit/04b9961bbb331a3de4783f3ec13b1d11a7336935))

### Chores

- Add the Random example region the method-completeness gate requires
  ([#310](https://github.com/camunda/orchestration-cluster-api-python/pull/310),
  [`0ae68b3`](https://github.com/camunda/orchestration-cluster-api-python/commit/0ae68b3f6305f7a416b9636f3a198ab1017efcb1))

- Leave a user-configured core.hooksPath alone in setup-hooks
  ([#309](https://github.com/camunda/orchestration-cluster-api-python/pull/309),
  [`04b9961`](https://github.com/camunda/orchestration-cluster-api-python/commit/04b9961bbb331a3de4783f3ec13b1d11a7336935))

- Reject non-integer seeds and document reproducible jitter
  ([#310](https://github.com/camunda/orchestration-cluster-api-python/pull/310),
  [`0ae68b3`](https://github.com/camunda/orchestration-cluster-api-python/commit/0ae68b3f6305f7a416b9636f3a198ab1017efcb1))

- **generation**: Regenerate SDK for strict seed validation
  ([#310](https://github.com/camunda/orchestration-cluster-api-python/pull/310),
  [`0ae68b3`](https://github.com/camunda/orchestration-cluster-api-python/commit/0ae68b3f6305f7a416b9636f3a198ab1017efcb1))

- **generation**: Regenerate SDK for the injected random source
  ([#310](https://github.com/camunda/orchestration-cluster-api-python/pull/310),
  [`0ae68b3`](https://github.com/camunda/orchestration-cluster-api-python/commit/0ae68b3f6305f7a416b9636f3a198ab1017efcb1))

- **generation**: Regenerate SDK for upstream authorizedComponents description
  ([#308](https://github.com/camunda/orchestration-cluster-api-python/pull/308),
  [`aed2d15`](https://github.com/camunda/orchestration-cluster-api-python/commit/aed2d1563e15732c92d29c573f8c148d92b70f83))

- **generation**: Update generated SDK [skip ci]
  ([`7108160`](https://github.com/camunda/orchestration-cluster-api-python/commit/7108160c7b481e457a07233792f76e5e620a8add))

### Features

- Draw worker startup jitter from an injected, seedable random source
  ([#310](https://github.com/camunda/orchestration-cluster-api-python/pull/310),
  [`0ae68b3`](https://github.com/camunda/orchestration-cluster-api-python/commit/0ae68b3f6305f7a416b9636f3a198ab1017efcb1))


## v10.1.0-dev.43 (2026-10-05)

### Bug Fixes

- Decode an explicit null on nullable enum and union fields
  ([#304](https://github.com/camunda/orchestration-cluster-api-python/pull/304),
  [`4a29944`](https://github.com/camunda/orchestration-cluster-api-python/commit/4a299443d7b61aac2f418f16b000767f4490ef65))

### Chores

- Address review comments on nullable enum decoding
  ([#304](https://github.com/camunda/orchestration-cluster-api-python/pull/304),
  [`4a29944`](https://github.com/camunda/orchestration-cluster-api-python/commit/4a299443d7b61aac2f418f16b000767f4490ef65))

- Make nullable enum strictness cover inline and inherited fields
  ([#304](https://github.com/camunda/orchestration-cluster-api-python/pull/304),
  [`4a29944`](https://github.com/camunda/orchestration-cluster-api-python/commit/4a299443d7b61aac2f418f16b000767f4490ef65))

- **generation**: Regenerate SDK for nullable enum and union fields
  ([#304](https://github.com/camunda/orchestration-cluster-api-python/pull/304),
  [`4a29944`](https://github.com/camunda/orchestration-cluster-api-python/commit/4a299443d7b61aac2f418f16b000767f4490ef65))

- **generation**: Regenerate SDK for strict nullable enum decoding
  ([#304](https://github.com/camunda/orchestration-cluster-api-python/pull/304),
  [`4a29944`](https://github.com/camunda/orchestration-cluster-api-python/commit/4a299443d7b61aac2f418f16b000767f4490ef65))

- **generation**: Update generated SDK [skip ci]
  ([`4bade4e`](https://github.com/camunda/orchestration-cluster-api-python/commit/4bade4e08ce074f5bbf798b0526e6808937c959c))


## v10.1.0-dev.42 (2026-10-05)

### Bug Fixes

- Name the model and field when a response omits a required field
  ([#303](https://github.com/camunda/orchestration-cluster-api-python/pull/303),
  [`7b07766`](https://github.com/camunda/orchestration-cluster-api-python/commit/7b077669e0a25e4f0aaf6ded7eef25223739784c))

### Chores

- **generation**: Regenerate SDK for named missing-field errors
  ([#303](https://github.com/camunda/orchestration-cluster-api-python/pull/303),
  [`7b07766`](https://github.com/camunda/orchestration-cluster-api-python/commit/7b077669e0a25e4f0aaf6ded7eef25223739784c))

- **generation**: Update generated SDK [skip ci]
  ([`f7c1625`](https://github.com/camunda/orchestration-cluster-api-python/commit/f7c162571f6dfeaaca513cc4a50d6c7fbcacadd3))


## v10.1.0-dev.41 (2026-10-05)

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`600c200`](https://github.com/camunda/orchestration-cluster-api-python/commit/600c20043ad4f2e462505c36937f0a87f5a9359f))

### Revert

- Decode models when a server omits a field the spec marks nullable
  ([#302](https://github.com/camunda/orchestration-cluster-api-python/pull/302),
  [`2673334`](https://github.com/camunda/orchestration-cluster-api-python/commit/26733347d2dcdb586f2b6833d867699113362601))


## v10.1.0-dev.40 (2026-10-05)

### Bug Fixes

- Decode models when a server omits a field the spec marks nullable
  ([#299](https://github.com/camunda/orchestration-cluster-api-python/pull/299),
  [`8084b00`](https://github.com/camunda/orchestration-cluster-api-python/commit/8084b00af068b9cedc65bb6070ebd480f3a1eaf5))

### Chores

- **deps**: Update dependency @camunda8/sdk-infra to v1.12.5
  ([#301](https://github.com/camunda/orchestration-cluster-api-python/pull/301),
  [`68d1871`](https://github.com/camunda/orchestration-cluster-api-python/commit/68d18713ccde628dbb54879e6430452549b6afda))

- **generation**: Regenerate SDK for spec-derived nullable pop defaults
  ([#299](https://github.com/camunda/orchestration-cluster-api-python/pull/299),
  [`8084b00`](https://github.com/camunda/orchestration-cluster-api-python/commit/8084b00af068b9cedc65bb6070ebd480f3a1eaf5))

- **generation**: Regenerate SDK for upstream stable/8.10 spec drift
  ([#298](https://github.com/camunda/orchestration-cluster-api-python/pull/298),
  [`ceeb399`](https://github.com/camunda/orchestration-cluster-api-python/commit/ceeb399e33a6efd55b0415868a02d894fca2a4d8))

- **generation**: Update generated SDK [skip ci]
  ([`d7880ca`](https://github.com/camunda/orchestration-cluster-api-python/commit/d7880ca8116a1c8ad9e33d9e2716df12525c17cc))


## v10.1.0-dev.39 (2026-09-30)

### Bug Fixes

- **stubs**: Preserve class keywords like total=False in generated stubs
  ([#297](https://github.com/camunda/orchestration-cluster-api-python/pull/297),
  [`56987d6`](https://github.com/camunda/orchestration-cluster-api-python/commit/56987d699d93ce1e80d0d00b86654593cae17d79))

### Chores

- **docs**: Fix migration guide link breaking camunda-docs build
  ([#296](https://github.com/camunda/orchestration-cluster-api-python/pull/296),
  [`47a9210`](https://github.com/camunda/orchestration-cluster-api-python/commit/47a92104ff3f800a9a140dbc237349c57deb42b0))

- **docs**: Reject bare-filename links that are not generated pages
  ([#296](https://github.com/camunda/orchestration-cluster-api-python/pull/296),
  [`47a9210`](https://github.com/camunda/orchestration-cluster-api-python/commit/47a92104ff3f800a9a140dbc237349c57deb42b0))

- **generation**: Regenerate SDK for CAMUNDA_REST_ADDRESS_EXACT option
  ([#297](https://github.com/camunda/orchestration-cluster-api-python/pull/297),
  [`56987d6`](https://github.com/camunda/orchestration-cluster-api-python/commit/56987d699d93ce1e80d0d00b86654593cae17d79))

- **generation**: Regenerate SDK for stub class-keyword preservation
  ([#297](https://github.com/camunda/orchestration-cluster-api-python/pull/297),
  [`56987d6`](https://github.com/camunda/orchestration-cluster-api-python/commit/56987d699d93ce1e80d0d00b86654593cae17d79))

- **generation**: Update generated SDK [skip ci]
  ([`926bd4e`](https://github.com/camunda/orchestration-cluster-api-python/commit/926bd4e5ac6cc0e23192556a7c561a0961d3feb2))

- **generation**: Update generated SDK [skip ci]
  ([`c4f596b`](https://github.com/camunda/orchestration-cluster-api-python/commit/c4f596baac2a133c3bfb394bfc78654a2ee8a539))

### Documentation

- Link the migration guide by absolute URL
  ([#296](https://github.com/camunda/orchestration-cluster-api-python/pull/296),
  [`47a9210`](https://github.com/camunda/orchestration-cluster-api-python/commit/47a92104ff3f800a9a140dbc237349c57deb42b0))

### Features

- Add CAMUNDA_REST_ADDRESS_EXACT to opt out of automatic /v2 suffix
  ([#297](https://github.com/camunda/orchestration-cluster-api-python/pull/297),
  [`56987d6`](https://github.com/camunda/orchestration-cluster-api-python/commit/56987d699d93ce1e80d0d00b86654593cae17d79))


## v10.1.0-dev.38 (2026-09-24)

### Chores

- **deps**: Update dependency @camunda8/sdk-infra to v1.12.4
  ([#293](https://github.com/camunda/orchestration-cluster-api-python/pull/293),
  [`73aa944`](https://github.com/camunda/orchestration-cluster-api-python/commit/73aa944ae728fb5579067450934c1a9dabdf48d7))

- **generation**: Regenerate SDK for the x-present-when lease coupling
  ([#294](https://github.com/camunda/orchestration-cluster-api-python/pull/294),
  [`5457812`](https://github.com/camunda/orchestration-cluster-api-python/commit/5457812549f2bebd3f5274e38cd7b5ec69050dd6))

- **generation**: Update generated SDK [skip ci]
  ([`1cd3952`](https://github.com/camunda/orchestration-cluster-api-python/commit/1cd3952baf8d94975dd3d3dac931ba0a192a1e33))

### Features

- Opt into job leasing and enforce the lease coupling the spec declares
  ([#294](https://github.com/camunda/orchestration-cluster-api-python/pull/294),
  [`5457812`](https://github.com/camunda/orchestration-cluster-api-python/commit/5457812549f2bebd3f5274e38cd7b5ec69050dd6))

- Opt into job leasing and enforce the x-present-when lease coupling
  ([#294](https://github.com/camunda/orchestration-cluster-api-python/pull/294),
  [`5457812`](https://github.com/camunda/orchestration-cluster-api-python/commit/5457812549f2bebd3f5274e38cd7b5ec69050dd6))


## v10.1.0-dev.37 (2026-09-23)

### Bug Fixes

- Floor the coverage percentage so 100% means nothing is missing
  ([#292](https://github.com/camunda/orchestration-cluster-api-python/pull/292),
  [`a4a36e7`](https://github.com/camunda/orchestration-cluster-api-python/commit/a4a36e7591635baa75c4855d5858ecc261788bdf))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`f70ee5a`](https://github.com/camunda/orchestration-cluster-api-python/commit/f70ee5a70524e47b0e59ea4f0714abebce76df6a))


## v10.1.0-dev.36 (2026-09-23)

### Chores

- **deps**: Update dependency @camunda8/sdk-infra to v1.12.2
  ([#288](https://github.com/camunda/orchestration-cluster-api-python/pull/288),
  [`da2c1dc`](https://github.com/camunda/orchestration-cluster-api-python/commit/da2c1dc40639cdf17c5d4bdc5ec68ba2d27d3983))

- **deps**: Update dependency @camunda8/sdk-infra to v1.12.3
  ([#291](https://github.com/camunda/orchestration-cluster-api-python/pull/291),
  [`f437f92`](https://github.com/camunda/orchestration-cluster-api-python/commit/f437f928c4f6679bb2682ca68a23c901456d0ad3))

- **generation**: Regenerate SDK for upgrade status example
  ([#290](https://github.com/camunda/orchestration-cluster-api-python/pull/290),
  [`b6b6815`](https://github.com/camunda/orchestration-cluster-api-python/commit/b6b68154950df6384d9ebc39cecbf0f645fb09ad))

- **generation**: Update generated SDK [skip ci]
  ([`6cb2778`](https://github.com/camunda/orchestration-cluster-api-python/commit/6cb27781df292497d71ed874da195e618905dfdb))

- **generation**: Update generated SDK [skip ci]
  ([`95de4a8`](https://github.com/camunda/orchestration-cluster-api-python/commit/95de4a8cf5192041b6899f911b100c5028d60e0d))

### Documentation

- Add cluster upgrade status example
  ([#290](https://github.com/camunda/orchestration-cluster-api-python/pull/290),
  [`b6b6815`](https://github.com/camunda/orchestration-cluster-api-python/commit/b6b68154950df6384d9ebc39cecbf0f645fb09ad))

### Features

- Add example coverage for getClusterUpgradeStatus
  ([#290](https://github.com/camunda/orchestration-cluster-api-python/pull/290),
  [`b6b6815`](https://github.com/camunda/orchestration-cluster-api-python/commit/b6b68154950df6384d9ebc39cecbf0f645fb09ad))


## v10.1.0-dev.35 (2026-09-17)

### Bug Fixes

- Pass the job lease token as its branded type in examples and tests
  ([#284](https://github.com/camunda/orchestration-cluster-api-python/pull/284),
  [`8139dcf`](https://github.com/camunda/orchestration-cluster-api-python/commit/8139dcf9a9db96ed59297ec513c61e559810c592))

- Track the renamed job lease token, and test against the spec's own server
  ([#284](https://github.com/camunda/orchestration-cluster-api-python/pull/284),
  [`8139dcf`](https://github.com/camunda/orchestration-cluster-api-python/commit/8139dcf9a9db96ed59297ec513c61e559810c592))

### Build System

- **spec**: Track upstream stable/8.10
  ([#279](https://github.com/camunda/orchestration-cluster-api-python/pull/279),
  [`4b8d620`](https://github.com/camunda/orchestration-cluster-api-python/commit/4b8d620513a193454aa2780952df93d47346d127))

### Chores

- Correct resource-content guidance, response types and link
  ([#280](https://github.com/camunda/orchestration-cluster-api-python/pull/280),
  [`7d0fe79`](https://github.com/camunda/orchestration-cluster-api-python/commit/7d0fe79b52d498750b5073ce3d836961ff8724b7))

- Point resource-content migration at the binary endpoint
  ([#280](https://github.com/camunda/orchestration-cluster-api-python/pull/280),
  [`7d0fe79`](https://github.com/camunda/orchestration-cluster-api-python/commit/7d0fe79b52d498750b5073ce3d836961ff8724b7))

- Use absolute URL for the MIGRATION.md link
  ([#280](https://github.com/camunda/orchestration-cluster-api-python/pull/280),
  [`7d0fe79`](https://github.com/camunda/orchestration-cluster-api-python/commit/7d0fe79b52d498750b5073ce3d836961ff8724b7))

- **deps**: Update dependency @camunda8/sdk-infra to v1.12.0
  ([#283](https://github.com/camunda/orchestration-cluster-api-python/pull/283),
  [`b02073b`](https://github.com/camunda/orchestration-cluster-api-python/commit/b02073b6a7973d2481b24b0d4f0c138a284aa900))

- **generation**: Regenerate SDK for stable/8.10 spec
  ([#279](https://github.com/camunda/orchestration-cluster-api-python/pull/279),
  [`4b8d620`](https://github.com/camunda/orchestration-cluster-api-python/commit/4b8d620513a193454aa2780952df93d47346d127))

- **generation**: Regenerate SDK for upstream job lease token rename
  ([#284](https://github.com/camunda/orchestration-cluster-api-python/pull/284),
  [`8139dcf`](https://github.com/camunda/orchestration-cluster-api-python/commit/8139dcf9a9db96ed59297ec513c61e559810c592))

- **generation**: Regenerate SDK for upstream spec drift
  ([#278](https://github.com/camunda/orchestration-cluster-api-python/pull/278),
  [`d710d04`](https://github.com/camunda/orchestration-cluster-api-python/commit/d710d046cc006a5cf47958393548e8d81fe5c48c))

- **generation**: Update generated SDK [skip ci]
  ([`7ef7254`](https://github.com/camunda/orchestration-cluster-api-python/commit/7ef7254d9034d8a3c993087c01ed2f93a1a2d871))

### Continuous Integration

- Test every run against the snapshot the spec is bundled from
  ([#284](https://github.com/camunda/orchestration-cluster-api-python/pull/284),
  [`8139dcf`](https://github.com/camunda/orchestration-cluster-api-python/commit/8139dcf9a9db96ed59297ec513c61e559810c592))

### Documentation

- Add v9 to v10 migration guide
  ([#280](https://github.com/camunda/orchestration-cluster-api-python/pull/280),
  [`7d0fe79`](https://github.com/camunda/orchestration-cluster-api-python/commit/7d0fe79b52d498750b5073ce3d836961ff8724b7))

- Say what a handler wait is for
  ([#276](https://github.com/camunda/orchestration-cluster-api-python/pull/276),
  [`fe45415`](https://github.com/camunda/orchestration-cluster-api-python/commit/fe4541577474ec36458066b439879859da4a724c))


## v10.1.0-dev.34 (2026-08-31)

### Bug Fixes

- Address review - queue concurrent pins instead of rejecting them
  ([#275](https://github.com/camunda/orchestration-cluster-api-python/pull/275),
  [`5e6274b`](https://github.com/camunda/orchestration-cluster-api-python/commit/5e6274b514b1802256dbcd922883fcc666372333))

- Compare the pin owner by value, not identity
  ([#275](https://github.com/camunda/orchestration-cluster-api-python/pull/275),
  [`5e6274b`](https://github.com/camunda/orchestration-cluster-api-python/commit/5e6274b514b1802256dbcd922883fcc666372333))

- Let thread-strategy handlers reach the engine
  ([#275](https://github.com/camunda/orchestration-cluster-api-python/pull/275),
  [`5e6274b`](https://github.com/camunda/orchestration-cluster-api-python/commit/5e6274b514b1802256dbcd922883fcc666372333))

- Settle overlapping waits at a wake instant instead of summing them
  ([#275](https://github.com/camunda/orchestration-cluster-api-python/pull/275),
  [`5e6274b`](https://github.com/camunda/orchestration-cluster-api-python/commit/5e6274b514b1802256dbcd922883fcc666372333))

### Chores

- **generation**: Regenerate SDK for EngineClock
  ([#275](https://github.com/camunda/orchestration-cluster-api-python/pull/275),
  [`5e6274b`](https://github.com/camunda/orchestration-cluster-api-python/commit/5e6274b514b1802256dbcd922883fcc666372333))

- **generation**: Regenerate SDK for the blocking-caller bridge
  ([#275](https://github.com/camunda/orchestration-cluster-api-python/pull/275),
  [`5e6274b`](https://github.com/camunda/orchestration-cluster-api-python/commit/5e6274b514b1802256dbcd922883fcc666372333))

- **generation**: Regenerate SDK for the clock context manager
  ([#275](https://github.com/camunda/orchestration-cluster-api-python/pull/275),
  [`5e6274b`](https://github.com/camunda/orchestration-cluster-api-python/commit/5e6274b514b1802256dbcd922883fcc666372333))

- **generation**: Regenerate SDK for the EngineClock review fixes
  ([#275](https://github.com/camunda/orchestration-cluster-api-python/pull/275),
  [`5e6274b`](https://github.com/camunda/orchestration-cluster-api-python/commit/5e6274b514b1802256dbcd922883fcc666372333))

- **generation**: Regenerate SDK for the EngineClock semantics fixes
  ([#275](https://github.com/camunda/orchestration-cluster-api-python/pull/275),
  [`5e6274b`](https://github.com/camunda/orchestration-cluster-api-python/commit/5e6274b514b1802256dbcd922883fcc666372333))

- **generation**: Regenerate SDK for the pin-owner comparison fix
  ([#275](https://github.com/camunda/orchestration-cluster-api-python/pull/275),
  [`5e6274b`](https://github.com/camunda/orchestration-cluster-api-python/commit/5e6274b514b1802256dbcd922883fcc666372333))

- **generation**: Update generated SDK [skip ci]
  ([`7bb5988`](https://github.com/camunda/orchestration-cluster-api-python/commit/7bb59887e329b6ee6bb9622c9b91fd764821a2e6))

### Documentation

- Document the clocks, and how not to strand a cluster
  ([#275](https://github.com/camunda/orchestration-cluster-api-python/pull/275),
  [`5e6274b`](https://github.com/camunda/orchestration-cluster-api-python/commit/5e6274b514b1802256dbcd922883fcc666372333))

### Features

- Add EngineClock, binding client cadence to engine time
  ([#275](https://github.com/camunda/orchestration-cluster-api-python/pull/275),
  [`5e6274b`](https://github.com/camunda/orchestration-cluster-api-python/commit/5e6274b514b1802256dbcd922883fcc666372333))

- Make the engine clock a context manager
  ([#275](https://github.com/camunda/orchestration-cluster-api-python/pull/275),
  [`5e6274b`](https://github.com/camunda/orchestration-cluster-api-python/commit/5e6274b514b1802256dbcd922883fcc666372333))

### Testing

- Cover re-entry on the synchronous path
  ([#275](https://github.com/camunda/orchestration-cluster-api-python/pull/275),
  [`5e6274b`](https://github.com/camunda/orchestration-cluster-api-python/commit/5e6274b514b1802256dbcd922883fcc666372333))

- Cover the failure and concurrency paths the doubles were hiding
  ([#275](https://github.com/camunda/orchestration-cluster-api-python/pull/275),
  [`5e6274b`](https://github.com/camunda/orchestration-cluster-api-python/commit/5e6274b514b1802256dbcd922883fcc666372333))

- Model the I/O the engine double was missing
  ([#275](https://github.com/camunda/orchestration-cluster-api-python/pull/275),
  [`5e6274b`](https://github.com/camunda/orchestration-cluster-api-python/commit/5e6274b514b1802256dbcd922883fcc666372333))

- Pin the lifecycle guarantees, including the ones I got wrong
  ([#275](https://github.com/camunda/orchestration-cluster-api-python/pull/275),
  [`5e6274b`](https://github.com/camunda/orchestration-cluster-api-python/commit/5e6274b514b1802256dbcd922883fcc666372333))

- Prove a minute of engine time passes in real milliseconds
  ([#275](https://github.com/camunda/orchestration-cluster-api-python/pull/275),
  [`5e6274b`](https://github.com/camunda/orchestration-cluster-api-python/commit/5e6274b514b1802256dbcd922883fcc666372333))


## v10.1.0-dev.33 (2026-08-30)

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`4ba80bd`](https://github.com/camunda/orchestration-cluster-api-python/commit/4ba80bd46678ed55a2730ee45808afdea1e4b8fc))

### Features

- Ban ambient time in the runtime
  ([#274](https://github.com/camunda/orchestration-cluster-api-python/pull/274),
  [`4a3166e`](https://github.com/camunda/orchestration-cluster-api-python/commit/4a3166ed1f17c93b56b01d2e9461dd1a960d322e))

### Testing

- Prove the ambient-time ban catches every spelling
  ([#274](https://github.com/camunda/orchestration-cluster-api-python/pull/274),
  [`4a3166e`](https://github.com/camunda/orchestration-cluster-api-python/commit/4a3166ed1f17c93b56b01d2e9461dd1a960d322e))


## v10.1.0-dev.32 (2026-08-30)

### Chores

- **deps**: Update dependency @camunda8/sdk-infra to v1.11.1
  ([#272](https://github.com/camunda/orchestration-cluster-api-python/pull/272),
  [`0241c26`](https://github.com/camunda/orchestration-cluster-api-python/commit/0241c26bcb6d6329b5f30f34eab6a57589edbbb0))

- **generation**: Regenerate SDK for the job context clock
  ([#273](https://github.com/camunda/orchestration-cluster-api-python/pull/273),
  [`55502be`](https://github.com/camunda/orchestration-cluster-api-python/commit/55502be4ec8f7e1a41b0b9b827a39e360e057257))

- **generation**: Update generated SDK [skip ci]
  ([`da458bd`](https://github.com/camunda/orchestration-cluster-api-python/commit/da458bda2dd283f462268e1b211774553539162f))

### Features

- Expose the worker's clock on the job context
  ([#273](https://github.com/camunda/orchestration-cluster-api-python/pull/273),
  [`55502be`](https://github.com/camunda/orchestration-cluster-api-python/commit/55502be4ec8f7e1a41b0b9b827a39e360e057257))


## v10.1.0-dev.31 (2026-08-30)

### Bug Fixes

- Give JobWorker its own clock instead of reaching through the client
  ([#271](https://github.com/camunda/orchestration-cluster-api-python/pull/271),
  [`be28706`](https://github.com/camunda/orchestration-cluster-api-python/commit/be28706ece2f35061a99c6c923cfdd82da877d7b))

### Chores

- Take the yield out of ManualClock's critical section
  ([#271](https://github.com/camunda/orchestration-cluster-api-python/pull/271),
  [`be28706`](https://github.com/camunda/orchestration-cluster-api-python/commit/be28706ece2f35061a99c6c923cfdd82da877d7b))

- Tighten the cast baseline after dropping the private clock protocol
  ([#271](https://github.com/camunda/orchestration-cluster-api-python/pull/271),
  [`be28706`](https://github.com/camunda/orchestration-cluster-api-python/commit/be28706ece2f35061a99c6c923cfdd82da877d7b))

- **generation**: Regenerate SDK for clock-driven cadence
  ([#271](https://github.com/camunda/orchestration-cluster-api-python/pull/271),
  [`be28706`](https://github.com/camunda/orchestration-cluster-api-python/commit/be28706ece2f35061a99c6c923cfdd82da877d7b))

- **generation**: Regenerate SDK for the JobWorker clock parameter
  ([#271](https://github.com/camunda/orchestration-cluster-api-python/pull/271),
  [`be28706`](https://github.com/camunda/orchestration-cluster-api-python/commit/be28706ece2f35061a99c6c923cfdd82da877d7b))

- **generation**: Regenerate SDK for the ManualClock lock fix
  ([#271](https://github.com/camunda/orchestration-cluster-api-python/pull/271),
  [`be28706`](https://github.com/camunda/orchestration-cluster-api-python/commit/be28706ece2f35061a99c6c923cfdd82da877d7b))

- **generation**: Update generated SDK [skip ci]
  ([`d0d2d93`](https://github.com/camunda/orchestration-cluster-api-python/commit/d0d2d930f9be9574e3c96a83954a6fcd7b52eb7e))

### Continuous Integration

- Pin the engine image instead of tracking a rolling snapshot
  ([#271](https://github.com/camunda/orchestration-cluster-api-python/pull/271),
  [`be28706`](https://github.com/camunda/orchestration-cluster-api-python/commit/be28706ece2f35061a99c6c923cfdd82da877d7b))

### Features

- Resolve runtime cadence through the injected clock
  ([#271](https://github.com/camunda/orchestration-cluster-api-python/pull/271),
  [`be28706`](https://github.com/camunda/orchestration-cluster-api-python/commit/be28706ece2f35061a99c6c923cfdd82da877d7b))


## v10.1.0-dev.30 (2026-08-28)

### Bug Fixes

- Export the clock types and give the accessor an example region
  ([#270](https://github.com/camunda/orchestration-cluster-api-python/pull/270),
  [`9a73e8b`](https://github.com/camunda/orchestration-cluster-api-python/commit/9a73e8b42372511228d0068a30ce369b0340cddb))

- Guard LiveClock state with a lock and bound the contract waits
  ([#270](https://github.com/camunda/orchestration-cluster-api-python/pull/270),
  [`9a73e8b`](https://github.com/camunda/orchestration-cluster-api-python/commit/9a73e8b42372511228d0068a30ce369b0340cddb))

### Chores

- **generation**: Regenerate SDK for the clock exports
  ([#270](https://github.com/camunda/orchestration-cluster-api-python/pull/270),
  [`9a73e8b`](https://github.com/camunda/orchestration-cluster-api-python/commit/9a73e8b42372511228d0068a30ce369b0340cddb))

- **generation**: Regenerate SDK for the clock injection point
  ([#270](https://github.com/camunda/orchestration-cluster-api-python/pull/270),
  [`9a73e8b`](https://github.com/camunda/orchestration-cluster-api-python/commit/9a73e8b42372511228d0068a30ce369b0340cddb))

- **generation**: Regenerate SDK for the LiveClock lock
  ([#270](https://github.com/camunda/orchestration-cluster-api-python/pull/270),
  [`9a73e8b`](https://github.com/camunda/orchestration-cluster-api-python/commit/9a73e8b42372511228d0068a30ce369b0340cddb))

- **generation**: Update generated SDK [skip ci]
  ([`6d7d6b7`](https://github.com/camunda/orchestration-cluster-api-python/commit/6d7d6b7f6688015c9f5ecaa6622499ffa9664da9))

- **generation**: Update generated SDK [skip ci]
  ([`da4e95f`](https://github.com/camunda/orchestration-cluster-api-python/commit/da4e95f0f47df8ede15ba00324f3431047c1ae40))

### Continuous Integration

- Auto-merge agent example-coverage pull requests
  ([#266](https://github.com/camunda/orchestration-cluster-api-python/pull/266),
  [`16917bd`](https://github.com/camunda/orchestration-cluster-api-python/commit/16917bdc93b997672f5cd6ecac18a3d5822f6251))

### Features

- Add the injected Clock protocol, live implementation and injection point
  ([#270](https://github.com/camunda/orchestration-cluster-api-python/pull/270),
  [`9a73e8b`](https://github.com/camunda/orchestration-cluster-api-python/commit/9a73e8b42372511228d0068a30ce369b0340cddb))


## v10.1.0-dev.29 (2026-08-24)

### Bug Fixes

- Update agent instance examples for the reshaped upstream API
  ([#267](https://github.com/camunda/orchestration-cluster-api-python/pull/267),
  [`a4a5038`](https://github.com/camunda/orchestration-cluster-api-python/commit/a4a5038d6c85d18e862bc5f08338a86a5597595f))

### Chores

- **deps**: Update dependency @camunda8/sdk-infra to v1.11.0
  ([#265](https://github.com/camunda/orchestration-cluster-api-python/pull/265),
  [`1051187`](https://github.com/camunda/orchestration-cluster-api-python/commit/105118716648443ac64578bc15c27ec5daf8420b))

- **generation**: Update generated SDK [skip ci]
  ([`60a875f`](https://github.com/camunda/orchestration-cluster-api-python/commit/60a875f6972cc95df51e28066046ab039fb7ac27))

- **generation**: Update generated SDK [skip ci]
  ([`1a5e974`](https://github.com/camunda/orchestration-cluster-api-python/commit/1a5e974c456a57a2a948487c9f364a406132b61b))

### Continuous Integration

- Bound job and integration-step runtimes
  ([#263](https://github.com/camunda/orchestration-cluster-api-python/pull/263),
  [`02cce89`](https://github.com/camunda/orchestration-cluster-api-python/commit/02cce89317870c60d5d7c908977191b89738183c))


## v10.1.0-dev.28 (2026-08-24)

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`1bc981d`](https://github.com/camunda/orchestration-cluster-api-python/commit/1bc981d64a7d7409a2596304e0b4570fc89be8dd))

### Features

- **examples**: Add examples for cluster rebalance operations
  ([#262](https://github.com/camunda/orchestration-cluster-api-python/pull/262),
  [`8e01edd`](https://github.com/camunda/orchestration-cluster-api-python/commit/8e01edd568145f526abb00d1c5ca000af59643c3))


## v10.1.0-dev.27 (2026-08-24)

### Bug Fixes

- **spec**: Use direct $ref for ClusterHistoryBackupTenantInfo.state
  ([#256](https://github.com/camunda/orchestration-cluster-api-python/pull/256),
  [`e7e89b7`](https://github.com/camunda/orchestration-cluster-api-python/commit/e7e89b7f0de314ccd3e1ecfb7d7ef683c2262428))

### Chores

- **generation**: Regenerate SDK for cluster-admin exporting and history-backup operations
  ([#256](https://github.com/camunda/orchestration-cluster-api-python/pull/256),
  [`e7e89b7`](https://github.com/camunda/orchestration-cluster-api-python/commit/e7e89b7f0de314ccd3e1ecfb7d7ef683c2262428))

- **generation**: Regenerate SDK for cluster-admin runtime backup operations
  ([#260](https://github.com/camunda/orchestration-cluster-api-python/pull/260),
  [`f919c52`](https://github.com/camunda/orchestration-cluster-api-python/commit/f919c52404c0d2cc449d07b62cc0e32471b8fc92))

- **generation**: Regenerate SDK for direct $ref on ClusterHistoryBackupTenantInfo.state
  ([#256](https://github.com/camunda/orchestration-cluster-api-python/pull/256),
  [`e7e89b7`](https://github.com/camunda/orchestration-cluster-api-python/commit/e7e89b7f0de314ccd3e1ecfb7d7ef683c2262428))

- **generation**: Update generated SDK [skip ci]
  ([`f173b31`](https://github.com/camunda/orchestration-cluster-api-python/commit/f173b31abeb8e2b234fd2af2e8da7227579209cc))

- **generation**: Update generated SDK [skip ci]
  ([`96f0aaf`](https://github.com/camunda/orchestration-cluster-api-python/commit/96f0aaff2823207a0e18d8ef119d71f4119ea395))

### Continuous Integration

- Poll for bot reviews instead of listening for the review event
  ([#254](https://github.com/camunda/orchestration-cluster-api-python/pull/254),
  [`b860ee1`](https://github.com/camunda/orchestration-cluster-api-python/commit/b860ee15dbc456f08756d100886fe024444fdc9a))

- Push release commits as the camunda-sdk-automation app
  ([#257](https://github.com/camunda/orchestration-cluster-api-python/pull/257),
  [`9a7f5da`](https://github.com/camunda/orchestration-cluster-api-python/commit/9a7f5da7ee45f255f21fbfa5e982dafe81bce954))

- Read the app credentials from the agentic-experience Vault path
  ([#257](https://github.com/camunda/orchestration-cluster-api-python/pull/257),
  [`9a7f5da`](https://github.com/camunda/orchestration-cluster-api-python/commit/9a7f5da7ee45f255f21fbfa5e982dafe81bce954))

### Features

- Add example coverage for getClusterExportingStatus, pauseClusterExporting, resumeClusterExporting,
  takeHistoryBackupAsClusterAdmin, listHistoryBackupsAsClusterAdmin, getHistoryBackupAsClusterAdmin,
  deleteHistoryBackupAsClusterAdmin
  ([#256](https://github.com/camunda/orchestration-cluster-api-python/pull/256),
  [`e7e89b7`](https://github.com/camunda/orchestration-cluster-api-python/commit/e7e89b7f0de314ccd3e1ecfb7d7ef683c2262428))

- Add example coverage for takeRuntimeBackupAsClusterAdmin, listRuntimeBackupsAsClusterAdmin,
  getRuntimeBackupStateAsClusterAdmin, deleteRuntimeBackupStateAsClusterAdmin,
  syncRuntimeBackupStateAsClusterAdmin, getRuntimeBackupAsClusterAdmin,
  deleteRuntimeBackupAsClusterAdmin
  ([#260](https://github.com/camunda/orchestration-cluster-api-python/pull/260),
  [`f919c52`](https://github.com/camunda/orchestration-cluster-api-python/commit/f919c52404c0d2cc449d07b62cc0e32471b8fc92))

- **examples**: Add cluster-admin runtime backup operation examples
  ([#260](https://github.com/camunda/orchestration-cluster-api-python/pull/260),
  [`f919c52`](https://github.com/camunda/orchestration-cluster-api-python/commit/f919c52404c0d2cc449d07b62cc0e32471b8fc92))

- **examples**: Add coverage for cluster-admin exporting and history-backup operations
  ([#256](https://github.com/camunda/orchestration-cluster-api-python/pull/256),
  [`e7e89b7`](https://github.com/camunda/orchestration-cluster-api-python/commit/e7e89b7f0de314ccd3e1ecfb7d7ef683c2262428))


## v10.1.0-dev.26 (2026-08-17)

### Chores

- **generation**: Regenerate SDK from updated spec
  ([#253](https://github.com/camunda/orchestration-cluster-api-python/pull/253),
  [`8e19237`](https://github.com/camunda/orchestration-cluster-api-python/commit/8e192370e7e5199cedd39525133531e2facb958a))

- **generation**: Update generated SDK [skip ci]
  ([`f5a9b61`](https://github.com/camunda/orchestration-cluster-api-python/commit/f5a9b61e02a5785a4e5875e62ba4d0e87d1b9cb8))

### Features

- Add example coverage for restoreAsClusterAdmin, getClusterTopology
  ([#253](https://github.com/camunda/orchestration-cluster-api-python/pull/253),
  [`8e19237`](https://github.com/camunda/orchestration-cluster-api-python/commit/8e192370e7e5199cedd39525133531e2facb958a))

- **examples**: Add getClusterTopology and restoreAsClusterAdmin coverage
  ([#253](https://github.com/camunda/orchestration-cluster-api-python/pull/253),
  [`8e19237`](https://github.com/camunda/orchestration-cluster-api-python/commit/8e192370e7e5199cedd39525133531e2facb958a))


## v10.1.0-dev.25 (2026-08-14)

### Bug Fixes

- **examples**: Group plannedChanges by physical tenant
  ([#251](https://github.com/camunda/orchestration-cluster-api-python/pull/251),
  [`085c72b`](https://github.com/camunda/orchestration-cluster-api-python/commit/085c72b989a97de0e91b15d2dfc9ab7bf01a1827))

- **examples**: Group plannedChanges by physical tenant and cover new operations
  ([#251](https://github.com/camunda/orchestration-cluster-api-python/pull/251),
  [`085c72b`](https://github.com/camunda/orchestration-cluster-api-python/commit/085c72b989a97de0e91b15d2dfc9ab7bf01a1827))

### Chores

- **deps**: Update dependency camunda-schema-bundler to v2.4.5
  ([#251](https://github.com/camunda/orchestration-cluster-api-python/pull/251),
  [`085c72b`](https://github.com/camunda/orchestration-cluster-api-python/commit/085c72b989a97de0e91b15d2dfc9ab7bf01a1827))

- **generation**: Update generated SDK [skip ci]
  ([`9afffed`](https://github.com/camunda/orchestration-cluster-api-python/commit/9afffed47236c67fd1ca87ac39155fa4128c03a4))

- **generation**: Update generated SDK [skip ci]
  ([`e0649b2`](https://github.com/camunda/orchestration-cluster-api-python/commit/e0649b2edbab1d6ecba39770ce7d7e46cd8f0529))

- **generation**: Update generated SDK [skip ci]
  ([`5b3c086`](https://github.com/camunda/orchestration-cluster-api-python/commit/5b3c0868fa5b535a1e971dfc63c9066644a05e97))

### Continuous Integration

- Refresh the spec before the agent coverage gate
  ([#246](https://github.com/camunda/orchestration-cluster-api-python/pull/246),
  [`c2d12b7`](https://github.com/camunda/orchestration-cluster-api-python/commit/c2d12b7f733798597cc01f6a4ed9e12c9e62dfbf))

### Documentation

- Add agent definition examples and operation-map entries
  ([#247](https://github.com/camunda/orchestration-cluster-api-python/pull/247),
  [`824ed71`](https://github.com/camunda/orchestration-cluster-api-python/commit/824ed71b9d7308f4bfa2142d15a06b8b7a2a1e59))

### Features

- **examples**: Add cluster admin and history backup example coverage
  ([#251](https://github.com/camunda/orchestration-cluster-api-python/pull/251),
  [`085c72b`](https://github.com/camunda/orchestration-cluster-api-python/commit/085c72b989a97de0e91b15d2dfc9ab7bf01a1827))


## v10.1.0-dev.24 (2026-08-10)

### Chores

- **generation**: Regenerate SDK for searchOwnAuthorizations and upstream spec drift
  ([`66274c0`](https://github.com/camunda/orchestration-cluster-api-python/commit/66274c07003d965ac94c957749f48c7f3b95b38d))

- **generation**: Update generated SDK [skip ci]
  ([`e105ebb`](https://github.com/camunda/orchestration-cluster-api-python/commit/e105ebb88d54c993922a4a1a396117d0289dddaa))

- **generation**: Update generated SDK [skip ci]
  ([`68c0591`](https://github.com/camunda/orchestration-cluster-api-python/commit/68c0591db3e0daaebd1a0d98c641af05f303b389))

### Continuous Integration

- Use the shared agent example-coverage workflows
  ([`83dfeb1`](https://github.com/camunda/orchestration-cluster-api-python/commit/83dfeb1118a045ee3ed9ea393ba5b0592a1294a2))

### Features

- **examples**: Add searchOwnAuthorizations example
  ([`4ad0b26`](https://github.com/camunda/orchestration-cluster-api-python/commit/4ad0b2680167ad2413ab95a9a1c7984eb34b42b1))


## v10.1.0-dev.23 (2026-08-03)

### Bug Fixes

- **ci**: Align the agent verify gate with the CI gates
  ([`ce1f55f`](https://github.com/camunda/orchestration-cluster-api-python/commit/ce1f55f995d9cd1db6957dae1fab26ae2acb3c41))

- **ci**: Fail closed when the verify gate is empty
  ([`c1a8701`](https://github.com/camunda/orchestration-cluster-api-python/commit/c1a8701adb1135dd6bae84873042718460dc37ee))

- **ci**: Stop interpolating the issue body into an unquoted heredoc
  ([`1fa8e1b`](https://github.com/camunda/orchestration-cluster-api-python/commit/1fa8e1b51f73e7b712d172f3a287bc8b2e765dc1))

- **ci**: Tell the agent which commands actually gate its work
  ([`abaed32`](https://github.com/camunda/orchestration-cluster-api-python/commit/abaed32d3fbe6df9cf075d02b1b25789644c7134))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`893342e`](https://github.com/camunda/orchestration-cluster-api-python/commit/893342e5756802e345f1cc002823ea9c7f067062))

### Continuous Integration

- Let the agent follow up on CI failures and review feedback
  ([`1f9758e`](https://github.com/camunda/orchestration-cluster-api-python/commit/1f9758ef363c4ed3bd2514f677a3f205462bd055))


## v10.1.0-dev.22 (2026-08-03)

### Chores

- **gen**: Regenerate SDK for upstream spec drift
  ([`af8ecc8`](https://github.com/camunda/orchestration-cluster-api-python/commit/af8ecc8a0e651c2cb087b36a996e8141dc3b8250))

- **generation**: Update generated SDK [skip ci]
  ([`28f74ef`](https://github.com/camunda/orchestration-cluster-api-python/commit/28f74efc8e328c66a757b6d26acf4f35158a348a))

- **generation**: Update generated SDK [skip ci]
  ([`2fc1fb3`](https://github.com/camunda/orchestration-cluster-api-python/commit/2fc1fb3a6ce999fabc3d886f3f511b15ec4fa77c))

### Continuous Integration

- Fix duplicate agent runs and tighten the agent's scope
  ([`8f99630`](https://github.com/camunda/orchestration-cluster-api-python/commit/8f996302e7605a20921f437fc5dc9ebd9f6ebb80))

### Features

- **examples**: Add getExportingStatus example
  ([`401bda2`](https://github.com/camunda/orchestration-cluster-api-python/commit/401bda2a4c8bdfb8e28e5f70fba5f57e26a0a09b))


## v10.1.0-dev.21 (2026-07-31)

### Chores

- Address review comments -- clarify optional backup_id
  ([`0117d68`](https://github.com/camunda/orchestration-cluster-api-python/commit/0117d681306a1b198bbb5385538af6dbd68ec421))

- Address review comments -- example style consistency
  ([`4eb9af8`](https://github.com/camunda/orchestration-cluster-api-python/commit/4eb9af81db4b6506dbc14e17783e1528cd37dc2a))

- **deps**: Update dependency @camunda8/sdk-infra to v1.10.0
  ([#232](https://github.com/camunda/orchestration-cluster-api-python/pull/232),
  [`a1c5255`](https://github.com/camunda/orchestration-cluster-api-python/commit/a1c5255e6404bb8e5ed2b972b943a9f0317dec02))

- **deps**: Update dependency python to 3.14
  ([#230](https://github.com/camunda/orchestration-cluster-api-python/pull/230),
  [`ce1acc2`](https://github.com/camunda/orchestration-cluster-api-python/commit/ce1acc25632aad595d1e5fefdc5b5bd2b3f0cb5d))

- **deps**: Upgrade vulnerable transitive deps within minor/patch bounds
  ([`5d0908f`](https://github.com/camunda/orchestration-cluster-api-python/commit/5d0908f3cd821cc71fa79944c1da80c1efd07089))

- **generation**: Regenerate SDK against current upstream spec
  ([`f255f0d`](https://github.com/camunda/orchestration-cluster-api-python/commit/f255f0d7a9ac8b417b0a546fe928335540e8d618))

- **generation**: Regenerate SDK for getClusterStatus and getRestoreStatus
  ([`10f6b48`](https://github.com/camunda/orchestration-cluster-api-python/commit/10f6b484bbc81a00bee943ad7015722cce682752))

- **generation**: Update generated SDK [skip ci]
  ([`e96f475`](https://github.com/camunda/orchestration-cluster-api-python/commit/e96f47588d724a470191e7b5e6fa391e63e1eb43))

- **generation**: Update generated SDK [skip ci]
  ([`c02ea6c`](https://github.com/camunda/orchestration-cluster-api-python/commit/c02ea6c025b0b3bf03d7866bd085b269a1715a4c))

### Continuous Integration

- Enable Slack bot-token notifications and merge reactions
  ([`9b7bbe4`](https://github.com/camunda/orchestration-cluster-api-python/commit/9b7bbe4302ec5de220cece1a490e7ae59e95118f))

- Grant issues write scope for the Slack marker comment
  ([`46e99bc`](https://github.com/camunda/orchestration-cluster-api-python/commit/46e99bc64621491c47380a5adf3036442f053eee))

- Harden agent workflow inputs and make PR creation idempotent
  ([`8332fc9`](https://github.com/camunda/orchestration-cluster-api-python/commit/8332fc9ebb88c8c70cfd335eac5e7743c0bbaa20))

- Keep issue-controlled text out of step outputs
  ([`9ec8be8`](https://github.com/camunda/orchestration-cluster-api-python/commit/9ec8be8ee53ceccee63e4ebba56a2313cf718c60))

- Only raise major-update PRs for vulnerability fixes
  ([`dc0c5d3`](https://github.com/camunda/orchestration-cluster-api-python/commit/dc0c5d3b6f98455219737890a8c8a3e1391c36fc))

- Run Copilot CLI in Actions instead of assigning the coding agent
  ([`68a1ffd`](https://github.com/camunda/orchestration-cluster-api-python/commit/68a1ffdedcf020bf7b55bdf69950823f23be4045))

- Skip the notification call on unmerged PR closes
  ([`7ab2e47`](https://github.com/camunda/orchestration-cluster-api-python/commit/7ab2e47efc830e383b25764e3576095ecebcd571))

### Documentation

- Add runtime backup and exporting examples
  ([`13bac6d`](https://github.com/camunda/orchestration-cluster-api-python/commit/13bac6d56687d2f2e8144e7cf81fe930da7670db))

### Features

- **examples**: Add examples for getClusterStatus and getRestoreStatus
  ([`fc9c6df`](https://github.com/camunda/orchestration-cluster-api-python/commit/fc9c6df32a58ae0951479bca26c205442a4cc65e))


## v10.1.0-dev.20 (2026-07-24)

### Bug Fixes

- Avoid return inside finally in generated client close()
  ([`e787fe2`](https://github.com/camunda/orchestration-cluster-api-python/commit/e787fe29eaa2ce1e0fb5f49fc2b8966294fc90a9))

- Scope expanded ruff families away from generated code
  ([`1e98e10`](https://github.com/camunda/orchestration-cluster-api-python/commit/1e98e104cfdb9d220df2b132bcd680b73a8ccfe0))

### Chores

- Address review comment — split generate-only to avoid double-running acceptance
  ([`63c3db2`](https://github.com/camunda/orchestration-cluster-api-python/commit/63c3db250a1adf7dabcc62b68876e9cce97c1d0c))

- Address review comments - single dependency sync in CI
  ([`9bf16b5`](https://github.com/camunda/orchestration-cluster-api-python/commit/9bf16b50eae7e535aa5177c0231c9054438ea8a5))

- Address review comments - tokenize escape-hatch scan
  ([`711adda`](https://github.com/camunda/orchestration-cluster-api-python/commit/711addaafb36e00237313951a2a01194ac190a9b))

- Address review comments on blockquote folding and test isolation
  ([`41a03a5`](https://github.com/camunda/orchestration-cluster-api-python/commit/41a03a5e0978ace6fecdab25b5e12cf646767955))

- Address review comments on resolve_secrets example
  ([`fe45126`](https://github.com/camunda/orchestration-cluster-api-python/commit/fe45126710975d990119bf30ea2cad67bf941be2))

- Harden escape-hatch guard against malformed input
  ([`d1783bc`](https://github.com/camunda/orchestration-cluster-api-python/commit/d1783bcd590ec1d8c787b3f79861ff40ce51f500))

- Narrow BaseException to Exception in close() race test
  ([`d377662`](https://github.com/camunda/orchestration-cluster-api-python/commit/d37766209076d94eb347ee97e5d97dc301be57fa))

- Pass empty query via data= in variable-names example for consistency
  ([`7a7a691`](https://github.com/camunda/orchestration-cluster-api-python/commit/7a7a691e63d32d2a9031a2696d5dc7c1ff3cddf9))

- **deps**: Update dependency @camunda8/sdk-infra to v1.8.0
  ([#188](https://github.com/camunda/orchestration-cluster-api-python/pull/188),
  [`e5756a0`](https://github.com/camunda/orchestration-cluster-api-python/commit/e5756a04143fb1c8a802dfa94b69a21952660615))

- **deps**: Update dependency @camunda8/sdk-infra to v1.9.0
  ([#194](https://github.com/camunda/orchestration-cluster-api-python/pull/194),
  [`2917a30`](https://github.com/camunda/orchestration-cluster-api-python/commit/2917a30297733bac6a58ba80b8873dde66011974))

- **deps**: Update dependency camunda-schema-bundler to v2.4.4
  ([#187](https://github.com/camunda/orchestration-cluster-api-python/pull/187),
  [`47ef1f2`](https://github.com/camunda/orchestration-cluster-api-python/commit/47ef1f24105e348ff0ce113b3bb218d179e60839))

- **deps**: Update python docker tag to v3.14
  ([#190](https://github.com/camunda/orchestration-cluster-api-python/pull/190),
  [`3aabc83`](https://github.com/camunda/orchestration-cluster-api-python/commit/3aabc834db13f1930b7b81f7fe07f3a1ae852406))

- **generation**: Update generated SDK [skip ci]
  ([`2d0a47e`](https://github.com/camunda/orchestration-cluster-api-python/commit/2d0a47e693a9a12892c5875f1e00b61a550d7604))

- **generation**: Update generated SDK [skip ci]
  ([`5e0ff09`](https://github.com/camunda/orchestration-cluster-api-python/commit/5e0ff09bb0c3e0fd2d665ec9d0e7f2a13d6531eb))

- **generation**: Update generated SDK [skip ci]
  ([`49c0e4c`](https://github.com/camunda/orchestration-cluster-api-python/commit/49c0e4c8d1b63f76857039f9e3dd88afe960ce2b))

- **generation**: Update generated SDK [skip ci]
  ([`719c5f9`](https://github.com/camunda/orchestration-cluster-api-python/commit/719c5f995c37c27c1cdc7cf0cfda105319805ea0))

- **generation**: Update generated SDK [skip ci]
  ([`22b5e22`](https://github.com/camunda/orchestration-cluster-api-python/commit/22b5e22f6fddd81a150f18170a5d8ef930a3b7cc))

- **generation**: Update generated SDK [skip ci]
  ([`23852a3`](https://github.com/camunda/orchestration-cluster-api-python/commit/23852a3ef5c3a8c8628a10a414c474f0c3db4ff7))

- **generation**: Update generated SDK [skip ci]
  ([`0ece43d`](https://github.com/camunda/orchestration-cluster-api-python/commit/0ece43db4fa13643bafccf56d20ce0d570975525))

- **generation**: Update generated SDK [skip ci]
  ([`e071b6b`](https://github.com/camunda/orchestration-cluster-api-python/commit/e071b6b516ba5b3c52d733152f1d1e57b7b58092))

- **generation**: Update generated SDK [skip ci]
  ([`7d52372`](https://github.com/camunda/orchestration-cluster-api-python/commit/7d523728f488c8ab3b9f4a815b781b9c03e4e3c8))

- **generation**: Update generated SDK [skip ci]
  ([`77a58dc`](https://github.com/camunda/orchestration-cluster-api-python/commit/77a58dcb44ef7d2612efb77b80dab9f257d44f44))

### Continuous Integration

- Auto-merge patch updates as well as minor
  ([`2a664b9`](https://github.com/camunda/orchestration-cluster-api-python/commit/2a664b9462b9414602d1ccacf37a35130fe1e088))

- Document Copilot assignment PAT requirement in auto-assign fallback
  ([`ebc8b9d`](https://github.com/camunda/orchestration-cluster-api-python/commit/ebc8b9d86b31a84935561ece5849b8e0db3d8dcc))

- Guard against new type-safety escape hatches in runtime and hooks
  ([#204](https://github.com/camunda/orchestration-cluster-api-python/pull/204),
  [`a21a4cd`](https://github.com/camunda/orchestration-cluster-api-python/commit/a21a4cd0920ce79aa4a98941e3169867ee21a169))

- Switch dependency updates from Dependabot to Renovate
  ([`f3ef443`](https://github.com/camunda/orchestration-cluster-api-python/commit/f3ef44391ed345102ccaaf93d2acd36075369cfa))

- Trim PR integration matrix to one Python version
  ([#206](https://github.com/camunda/orchestration-cluster-api-python/pull/206),
  [`2c5366d`](https://github.com/camunda/orchestration-cluster-api-python/commit/2c5366dfa6dd4aa406f8997ec6c3526d960cc1ed))

### Documentation

- Add change_cluster_mode example and operation-map entry
  ([`b44cfa0`](https://github.com/camunda/orchestration-cluster-api-python/commit/b44cfa02ad8700bba4199ba7d070bacc2564d2cc))

- Add examples for process instance suspend/resume/business-id operations
  ([`e2d2a45`](https://github.com/camunda/orchestration-cluster-api-python/commit/e2d2a45fa13c34901baaa5f244eab91cb321f6de))

- Add resolve_secrets example and operation-map entry
  ([`5ace104`](https://github.com/camunda/orchestration-cluster-api-python/commit/5ace10410978ffce38af2362e81927e74f89b414))

- Add restore example and operation-map entry
  ([`8be4165`](https://github.com/camunda/orchestration-cluster-api-python/commit/8be41653c0dd635c182df3cae06718a499a5e1bc))

- Add search_process_definition_variable_names example and operation-map entry
  ([`08e93d2`](https://github.com/camunda/orchestration-cluster-api-python/commit/08e93d2560bdd760f968f36afba6b3980fd32c53))

- Fix API reference rendering of signatures, blockquotes and params
  ([`e297fc2`](https://github.com/camunda/orchestration-cluster-api-python/commit/e297fc25a401cab67b2d7e003b4cf74033f44fb3))

- Fix Parameters header and split-sentence rendering in blockquotes
  ([`192eb6a`](https://github.com/camunda/orchestration-cluster-api-python/commit/192eb6a9892fe9d24e6977974667a6f2141da68f))

- Require a tracked, claimed issue before starting work
  ([#208](https://github.com/camunda/orchestration-cluster-api-python/pull/208),
  [`d9fb39b`](https://github.com/camunda/orchestration-cluster-api-python/commit/d9fb39bbe77dc7b26223204d9593fe8a7172c423))

### Refactoring

- Enable maximum ty strictness
  ([#203](https://github.com/camunda/orchestration-cluster-api-python/pull/203),
  [`970a08f`](https://github.com/camunda/orchestration-cluster-api-python/commit/970a08f9adcc3022b279c0e4077bfd450904f13a))

- Expand ruff rule selection and error on warnings
  ([#207](https://github.com/camunda/orchestration-cluster-api-python/pull/207),
  [`244a61e`](https://github.com/camunda/orchestration-cluster-api-python/commit/244a61ef58e4542d50e07f5e1dd82c0fc3fa6584))

### Testing

- Add required physical_tenant_id and lease_token to ActivatedJobResult constructors
  ([`f428566`](https://github.com/camunda/orchestration-cluster-api-python/commit/f428566547185583daf3ccebb16496db5220ca7f))


## v10.1.0-dev.19 (2026-07-01)

### Chores

- Initial plan
  ([`fc41865`](https://github.com/camunda/orchestration-cluster-api-python/commit/fc41865ec1d76a2d4d76df426567175d1f7c72f5))

- **generation**: Regenerate SDK for getProcessInstanceWaitStateStatistics
  ([`6ff8acc`](https://github.com/camunda/orchestration-cluster-api-python/commit/6ff8accb3c22a8f879d3393709dcbbd5492ee080))

- **generation**: Sync upstream spec (businessId on job result types)
  ([`18b46ca`](https://github.com/camunda/orchestration-cluster-api-python/commit/18b46ca636778bb5bea3f04884ba42aefd4e83ab))

- **generation**: Update generated SDK [skip ci]
  ([`3ec6886`](https://github.com/camunda/orchestration-cluster-api-python/commit/3ec68861d389360fb1287a7b348d54c56c7ddd62))

- **generation**: Update generated SDK [skip ci]
  ([`5ca9a76`](https://github.com/camunda/orchestration-cluster-api-python/commit/5ca9a7670f2a5b3f869e66a75f68df375d3872d8))

### Continuous Integration

- Auto-assign Copilot to new-operations coverage issues
  ([`10f2769`](https://github.com/camunda/orchestration-cluster-api-python/commit/10f27695e5ded319b52dc4d4acdbf1e9c3b54586))

- Auto-merge Dependabot patch/minor updates after CI passes
  ([`949e643`](https://github.com/camunda/orchestration-cluster-api-python/commit/949e6430492b1776439716a558ac9cbc450d4190))

- Remove Dependabot auto-rebase job
  ([`0c11df5`](https://github.com/camunda/orchestration-cluster-api-python/commit/0c11df59a4565e8aa504ca72e684eff74a6ca81a))

### Features

- Add example coverage for getProcessInstanceWaitStateStatistics
  ([`d036a99`](https://github.com/camunda/orchestration-cluster-api-python/commit/d036a99821acd8efb764035ca7f1a3abdda9f293))


## v10.1.0-dev.18 (2026-06-29)

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`3ccdd23`](https://github.com/camunda/orchestration-cluster-api-python/commit/3ccdd234a550e58b7e3e6d36d7e462bfc81a8b0a))

### Documentation

- Add example coverage for updateJobsBatchOperation
  ([`2fdc803`](https://github.com/camunda/orchestration-cluster-api-python/commit/2fdc8038fa2470e35b6bc054b43953573f2f3559))

### Features

- Add updateJobsBatchOperation endpoint
  ([`9ea5c1e`](https://github.com/camunda/orchestration-cluster-api-python/commit/9ea5c1e2cc2f93b003feae2ba9e110bac11ed4fb))


## v10.1.0-dev.17 (2026-06-18)

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`fbef76f`](https://github.com/camunda/orchestration-cluster-api-python/commit/fbef76f4c5946afa32a51a9eb00ee7e5b1ae98f3))

### Features

- Regenerate SDK for job priority-updated state and timer/signal wait-states
  ([`e638974`](https://github.com/camunda/orchestration-cluster-api-python/commit/e6389749e1daa054c931254dc9e452ea7e7cb58d))


## v10.1.0-dev.16 (2026-06-11)

### Bug Fixes

- **gen**: Drop discriminator-only oneOf union base models
  ([`a39819b`](https://github.com/camunda/orchestration-cluster-api-python/commit/a39819b2021ff1ca2d79ec312a23d5ddea6f330e))

- **gen**: Handle multi-line imports + add tests for orphan-base hook
  ([`75cebdf`](https://github.com/camunda/orchestration-cluster-api-python/commit/75cebdf346720e5a125f3aa53ca8ae72f2728f9a))

- **gen**: Make orphan-base hook pass ty type check
  ([`fba027e`](https://github.com/camunda/orchestration-cluster-api-python/commit/fba027ea373491048913a6e25206ec4761cfeec5))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`beef6f7`](https://github.com/camunda/orchestration-cluster-api-python/commit/beef6f763a935e9ad88e0c5e3f73e8ba75299243))


## v10.1.0-dev.15 (2026-06-11)

### Bug Fixes

- Adopt upstream wait-state details union in example
  ([`7da1406`](https://github.com/camunda/orchestration-cluster-api-python/commit/7da1406196c95ef689b1461a1f870ffa473f2296))

- Drop unused MessageWaitStateDetails import
  ([`9516103`](https://github.com/camunda/orchestration-cluster-api-python/commit/951610364c5d32aafc0dbdbc2f3812ad1675f8bf))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`7db35c4`](https://github.com/camunda/orchestration-cluster-api-python/commit/7db35c4254ba0d6ac45c963cbc9fcd3e28ff47d0))


## v10.1.0-dev.14 (2026-06-10)

### Chores

- **generation**: Regenerate SDK for collection-level variable consistency wait
  ([`00daf98`](https://github.com/camunda/orchestration-cluster-api-python/commit/00daf986d24d23047c511501dbf423da3cbfe44b))

- **generation**: Regenerate SDK for DTO-driven typed variable maps
  ([`8f30f8e`](https://github.com/camunda/orchestration-cluster-api-python/commit/8f30f8e8efd1360c1bf3607bdd919b98d67b17e7))

- **generation**: Update generated SDK [skip ci]
  ([`7f20fc7`](https://github.com/camunda/orchestration-cluster-api-python/commit/7f20fc70fbcf2cc71a13c5271759ec51c553d0e7))

### Documentation

- Add search_variables_as_dto usage example
  ([`0350bcf`](https://github.com/camunda/orchestration-cluster-api-python/commit/0350bcfc2b83c960523f81e73c3db0db5d1939e1))

### Features

- Add DTO-driven typed variable maps (search_variables_as_dto)
  ([`6b8ca44`](https://github.com/camunda/orchestration-cluster-api-python/commit/6b8ca44dfdf05c62ff526b06524d4779131ac8b9))

- Add eventual-consistency wait to search_variables_as_dto
  ([`4236484`](https://github.com/camunda/orchestration-cluster-api-python/commit/4236484d15c8cbe064fdf8446e34b1f3570167bc))

### Refactoring

- Keep typed-variable search memory-bounded and fix VariableMap stubs
  ([`2c18af7`](https://github.com/camunda/orchestration-cluster-api-python/commit/2c18af7ddf7b4650700f269ea0a72b15f97be7c4))


## v10.1.0-dev.13 (2026-06-09)

### Bug Fixes

- Handle integer semantic keys and wrapped list parse helpers in SDK codegen
  ([`04f1fa3`](https://github.com/camunda/orchestration-cluster-api-python/commit/04f1fa3008d8759f2466ddfba52fcdf84a0baf81))

- **deps**: Bump camunda-schema-bundler to 2.4.3
  ([`0db1da3`](https://github.com/camunda/orchestration-cluster-api-python/commit/0db1da3b7d0e9637db88318d4f5f1d52a92f57e9))

### Chores

- Align list-parse guard regex with hook 1200 trailing comma
  ([`ca9476a`](https://github.com/camunda/orchestration-cluster-api-python/commit/ca9476a1b7d6dcb110a2941ffb22ea57860ea48f))

- **generation**: Regenerate SDK for bundler 2.4.3
  ([`7e1ddcb`](https://github.com/camunda/orchestration-cluster-api-python/commit/7e1ddcbadd6b00bcfc2ccb2a47d1af2fbf961c11))

- **generation**: Update generated SDK [skip ci]
  ([`fe0d492`](https://github.com/camunda/orchestration-cluster-api-python/commit/fe0d4921321be6b3068ce7437c3796c7796e8ec6))

### Documentation

- Add examples for agent instance history operations
  ([`350a3e2`](https://github.com/camunda/orchestration-cluster-api-python/commit/350a3e206aa2daf176b04b3c3637827b75cf3868))


## v10.1.0-dev.12 (2026-06-04)

### Bug Fixes

- Pass author-association to community notification workflow
  ([`ea9abe8`](https://github.com/camunda/orchestration-cluster-api-python/commit/ea9abe8c11e0e74faddf400e332a4c10d071f8a9))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`5c8691e`](https://github.com/camunda/orchestration-cluster-api-python/commit/5c8691e5ec1af049895c50ce98b7db13b77d5eb6))

### Continuous Integration

- Pass vault secrets for org membership check
  ([`72e4c16`](https://github.com/camunda/orchestration-cluster-api-python/commit/72e4c16f1a7d7da2b7610062e11fd7361d15f254))


## v10.1.0-dev.11 (2026-06-04)

### Chores

- Add priority field to test constructors
  ([`c5dbd9f`](https://github.com/camunda/orchestration-cluster-api-python/commit/c5dbd9f97fdf54459af6ea8904e43dd61719bee2))

- Update bundled spec to latest upstream
  ([`bc6f0dd`](https://github.com/camunda/orchestration-cluster-api-python/commit/bc6f0dd2f9f2ceb18e541ef553153d52ca08389b))

- Upgrade test docker image to 8.10-SNAPSHOT
  ([`5df76de`](https://github.com/camunda/orchestration-cluster-api-python/commit/5df76de812e41d49bbb3769c93e24f799a7871bb))

- **generation**: Regenerate SDK for job worker improvements
  ([`9f1a2fb`](https://github.com/camunda/orchestration-cluster-api-python/commit/9f1a2fbdd9236c5890c83ed16d710a81baa8ee2d))

- **generation**: Regenerate SDK for upstream spec update
  ([`d22d803`](https://github.com/camunda/orchestration-cluster-api-python/commit/d22d80330dd5f80154838b84101557b18075fc40))

- **generation**: Update generated SDK [skip ci]
  ([`d84cd5d`](https://github.com/camunda/orchestration-cluster-api-python/commit/d84cd5d173a098f41bc7e9fe89dc4b2cb54a10bd))

- **generation**: Update generated SDK [skip ci]
  ([`419dba5`](https://github.com/camunda/orchestration-cluster-api-python/commit/419dba5b3ca8cca4af7298d636aa704843a8c14d))

### Continuous Integration

- Remove temporary test workflow [skip ci]
  ([`69beb85`](https://github.com/camunda/orchestration-cluster-api-python/commit/69beb85de35d355a37782da70c8f4049eba89d71))

- Temporary test workflow for org membership API [skip ci]
  ([`0dc4c0e`](https://github.com/camunda/orchestration-cluster-api-python/commit/0dc4c0e9ae2cfdfdf7b1e0088841da1598a36b60))

### Features

- Improve job worker autocomplete, variables, and logging
  ([`b8a5001`](https://github.com/camunda/orchestration-cluster-api-python/commit/b8a500124abd5789658ce53c312529c91290b4de))


## v10.1.0-dev.10 (2026-05-29)

### Chores

- **generation**: Regenerate SDK for default-tenant-ids injection
  ([`ff4b8d0`](https://github.com/camunda/orchestration-cluster-api-python/commit/ff4b8d03f725139d48931e812ebd8124cd1320c6))

### Features

- **runtime**: Default CAMUNDA_TENANT_ID(S) into request bodies with optional tenantIds[]
  ([`8587a89`](https://github.com/camunda/orchestration-cluster-api-python/commit/8587a8944998a2421687c4100aa71fd070612846))


## v10.1.0-dev.9 (2026-05-28)

### Bug Fixes

- **runtime**: Track in-flight job tasks so stop()/aclose() can cancel them
  ([`c85d09f`](https://github.com/camunda/orchestration-cluster-api-python/commit/c85d09f5cf3c78379d23a80140b9eefaf7173e11))

### Chores

- Address review comments on PR #152
  ([`3e1bdba`](https://github.com/camunda/orchestration-cluster-api-python/commit/3e1bdba64fd461c857e3f1c8e9cbca266385bbc6))

- Address review comments on PR #152 (round 2)
  ([`5b7e186`](https://github.com/camunda/orchestration-cluster-api-python/commit/5b7e186fa31daeef65c6c8ca3f44d880a023dc64))

- **generation**: Regenerate SDK for in-flight task tracking + review fixes
  ([`f4853dc`](https://github.com/camunda/orchestration-cluster-api-python/commit/f4853dc56ac8f21c467b1fbf6fdd45f464954325))

- **generation**: Update generated SDK [skip ci]
  ([`5868916`](https://github.com/camunda/orchestration-cluster-api-python/commit/58689163cb4096fbc4be5a4161409dcdb68c04ae))


## v10.1.0-dev.8 (2026-05-28)

### Bug Fixes

- **runtime**: Lazy-allocate JobWorker pools and event loop
  ([`d874ef8`](https://github.com/camunda/orchestration-cluster-api-python/commit/d874ef8ba9bb9453d15b21d556f11324aa0b3d6e))

### Chores

- Address review comments on close() lifecycle hazards
  ([`e8ec23b`](https://github.com/camunda/orchestration-cluster-api-python/commit/e8ec23bc89e064bea9d6b800dfdbfd72291189e4))

- Address review comments on JobWorker.close/stop
  ([`2d48189`](https://github.com/camunda/orchestration-cluster-api-python/commit/2d481894e43d37dfc77b60637f3c5986c60705e1))

- Address review comments on lazy-init concurrency + test scope
  ([`6f5e5c3`](https://github.com/camunda/orchestration-cluster-api-python/commit/6f5e5c39a5122e9bbdaea8074b8db579fb7fdc95))

- Harden JobWorker close() against more lifecycle hazards
  ([`39d3995`](https://github.com/camunda/orchestration-cluster-api-python/commit/39d3995baced541fca8a7dd30a18d20978681fc0))

- **generation**: Regenerate SDK for JobWorker lazy pools + close() hardening
  ([`43c910c`](https://github.com/camunda/orchestration-cluster-api-python/commit/43c910c62f2508b97423e179bd933da89e345948))

- **generation**: Update generated SDK [skip ci]
  ([`de6b0cf`](https://github.com/camunda/orchestration-cluster-api-python/commit/de6b0cff88fb1766da1efa8387812e5b687643ac))


## v10.1.0-dev.7 (2026-05-28)

### Chores

- Add permissions: {} to community-notify workflow
  ([`7a4a23b`](https://github.com/camunda/orchestration-cluster-api-python/commit/7a4a23bb13f7fe26793bc1747c24d7b53781da00))

- **generation**: Update generated SDK [skip ci]
  ([`bf8733c`](https://github.com/camunda/orchestration-cluster-api-python/commit/bf8733c75a4a3c9fa97c812b0a46adffac2978d2))

### Features

- Add Slack notifications for release failures and community events
  ([`ee1e865`](https://github.com/camunda/orchestration-cluster-api-python/commit/ee1e86597ec3e6217272548f781d3f114aa74740))


## v10.1.0-dev.6 (2026-05-28)

### Chores

- Address review comments
  ([`3a2d417`](https://github.com/camunda/orchestration-cluster-api-python/commit/3a2d417789f6b3854022842a5cdc061978b47b2f))

- Remove demo/ directory
  ([`0606bc1`](https://github.com/camunda/orchestration-cluster-api-python/commit/0606bc126fa03c69e49c08b21646e3a0a291684e))

- **generation**: Regenerate SDK for ty migration
  ([`d6ae7e4`](https://github.com/camunda/orchestration-cluster-api-python/commit/d6ae7e4189d986b9b35e232260a13f5eb5609234))

- **generation**: Update generated SDK [skip ci]
  ([`b9fe173`](https://github.com/camunda/orchestration-cluster-api-python/commit/b9fe1733c61b583b58236bd0d01f3d63cb59bc7a))

### Features

- **typecheck**: Migrate from pyright to ty
  ([`bdcd7c6`](https://github.com/camunda/orchestration-cluster-api-python/commit/bdcd7c63ceb74d82aca8397fead50cf36b65712b))


## v10.1.0-dev.5 (2026-05-28)

### Bug Fixes

- **hooks**: Annotate 3-variant _parse_* helper for optional+nullable list-of-model
  ([`921826f`](https://github.com/camunda/orchestration-cluster-api-python/commit/921826f2d1a6e9acf70f16c03005f2f544785760))

- **hooks**: Annotate to_dict accumulator for required, non-nullable list of polymorphic oneOf
  ([`ab920ad`](https://github.com/camunda/orchestration-cluster-api-python/commit/ab920ad5a68a1e4e2cdc07b01dd442f8b4b60cf7))

### Build System

- **deps**: Bump actions/upload-pages-artifact from 4 to 5
  ([`228231a`](https://github.com/camunda/orchestration-cluster-api-python/commit/228231a665e75b4cd67f185e027191e813f34360))

- **deps**: Update loguru requirement from >=0.7.2 to >=0.7.3
  ([`c8f502b`](https://github.com/camunda/orchestration-cluster-api-python/commit/c8f502ba4d5b813cc55789c2b2c20a00780f0fc9))

- **deps-dev**: Update fastapi requirement from >=0.128.0 to >=0.135.3
  ([`355b94a`](https://github.com/camunda/orchestration-cluster-api-python/commit/355b94ac2e759ee081135f921b3a76903d07cca5))

- **deps-dev**: Update pyright requirement from >=1.1.407 to >=1.1.408
  ([`ccb7e1e`](https://github.com/camunda/orchestration-cluster-api-python/commit/ccb7e1ee03de842bf5894d1c1b9ea27fdbc0e961))

### Chores

- Add always() and secret guard to notify job
  ([`54178ef`](https://github.com/camunda/orchestration-cluster-api-python/commit/54178ef96c9011914587900effbe6d44c5bc1a6c))

- Add empty permissions to notify job
  ([`c4a2ca4`](https://github.com/camunda/orchestration-cluster-api-python/commit/c4a2ca46547a43009d390b678e898da0e89324d6))

- Remove secrets guard from job-level if expression
  ([`811fee6`](https://github.com/camunda/orchestration-cluster-api-python/commit/811fee6e4dba08cc1734552154a7c9af242cc59f))

- **deps**: Bump actions/download-artifact from 4 to 8
  ([`420202a`](https://github.com/camunda/orchestration-cluster-api-python/commit/420202a2541abdb656534590ae2e772b0e5b7458))

- **generation**: Regenerate SDK for hook 1200 + example fixes
  ([`4a2630a`](https://github.com/camunda/orchestration-cluster-api-python/commit/4a2630aab0e5753d0a7b1756ce5f77605fe237e5))

- **generation**: Update generated SDK [skip ci]
  ([`f46a1a9`](https://github.com/camunda/orchestration-cluster-api-python/commit/f46a1a912094f176b524fbe1184c120e260a69b2))

- **generation**: Update generated SDK [skip ci]
  ([`ed54262`](https://github.com/camunda/orchestration-cluster-api-python/commit/ed54262be9d06514ebe7b0f8007c5e5ce73b90f9))

- **generation**: Update generated SDK [skip ci]
  ([`c16ebb5`](https://github.com/camunda/orchestration-cluster-api-python/commit/c16ebb5633b85a8e3c872b2d50c995467922c0e2))

- **generation**: Update generated SDK [skip ci]
  ([`3dd2104`](https://github.com/camunda/orchestration-cluster-api-python/commit/3dd210400d6bd05c065edc84836b0b88524b4438))

- **generation**: Update generated SDK [skip ci]
  ([`bf75c8e`](https://github.com/camunda/orchestration-cluster-api-python/commit/bf75c8ed55bd188e1bfa8e5be8e1baf4501db10f))

- **generation**: Update generated SDK [skip ci]
  ([`d09b759`](https://github.com/camunda/orchestration-cluster-api-python/commit/d09b759d9907e730296a17eb3772ce00b5625c94))

- **generation**: Update generated SDK [skip ci]
  ([`93f1a18`](https://github.com/camunda/orchestration-cluster-api-python/commit/93f1a18b9a64793c22824158fe91346f206266e9))

### Continuous Integration

- Add breaking change guard to PR workflow
  ([`806ee29`](https://github.com/camunda/orchestration-cluster-api-python/commit/806ee293a3b9e5081fd0ef82c1ce6fb5766f32c1))

- Add Slack notification on release failure
  ([`7090cd3`](https://github.com/camunda/orchestration-cluster-api-python/commit/7090cd3bd708c361bd3fbe7d2facf1310dac43d2))

- Retrigger workflow with updated sdk-infra v1 tag
  ([`612ff99`](https://github.com/camunda/orchestration-cluster-api-python/commit/612ff99bc29278c8d2161ab1fd95aa149ff5e9d4))

### Documentation

- **examples**: Add example for searchElementInstanceWaitStates
  ([`439ba24`](https://github.com/camunda/orchestration-cluster-api-python/commit/439ba240d9c42a8f7b1ff3cc85417c030409b6af))


## v10.1.0-dev.4 (2026-05-13)

### Bug Fixes

- Add Http406Error (NotAcceptableError) to error class mappings
  ([`cea4b92`](https://github.com/camunda/orchestration-cluster-api-python/commit/cea4b92bb5eb23c3a3eff2f02101af8d1620c882))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`482851c`](https://github.com/camunda/orchestration-cluster-api-python/commit/482851cc551b14dcbae96c4db0d8facd04145157))

### Features

- Add example coverage for 4 new operations
  ([`b58f85c`](https://github.com/camunda/orchestration-cluster-api-python/commit/b58f85c8f89bdda76e38ae7c8bf98f40900baab9))


## v10.1.0-dev.3 (2026-05-10)

### Bug Fixes

- Handle deprecated aliases and __getattr__ in stub generator
  ([`130dd20`](https://github.com/camunda/orchestration-cluster-api-python/commit/130dd2079508671f40c1c13cf2fb6b15117fa383))

- Include stubs/ in ruff format step for deterministic output
  ([`8ac3563`](https://github.com/camunda/orchestration-cluster-api-python/commit/8ac35633f12ce8bfedc4569246c81a9735563483))

### Chores

- Address review comments
  ([`ffdf560`](https://github.com/camunda/orchestration-cluster-api-python/commit/ffdf560a4b105890324132193606c24e3a79ca59))

- Address review comments — fix __all__ comment and use word-boundary validation
  ([`7873328`](https://github.com/camunda/orchestration-cluster-api-python/commit/7873328f1eb32d9bc6fe65a2bb8c2354d0f6238f))

- Address review comments — fix docstring wording and isinstance test
  ([`ecb19eb`](https://github.com/camunda/orchestration-cluster-api-python/commit/ecb19eb46af1cfa09f2456001e80e56164cccb6f))

- Address review comments — fix top-level init docstring
  ([`60a1d87`](https://github.com/camunda/orchestration-cluster-api-python/commit/60a1d875bfc0fa0972586e79ff7477e8c16310f3))

- Rename _rename_map.py to _api_compat_alias_map.py
  ([`cc56105`](https://github.com/camunda/orchestration-cluster-api-python/commit/cc5610536456735291c8d1da0f48eaec39bdde94))

- **generation**: Reformat stubs with ruff for deterministic output
  ([`ff55505`](https://github.com/camunda/orchestration-cluster-api-python/commit/ff5550562965318ed146b174a8bd6b2caf244802))

- **generation**: Regenerate SDK for deprecated type aliases
  ([`fd4bc3b`](https://github.com/camunda/orchestration-cluster-api-python/commit/fd4bc3b0ae1017c4a98e108e66701fb2f073a2f6))

- **generation**: Regenerate stubs with deprecated alias support
  ([`2a07425`](https://github.com/camunda/orchestration-cluster-api-python/commit/2a07425d2c092fb113acccabfc7249a07453d2e9))

- **generation**: Update generated SDK [skip ci]
  ([`8ee6501`](https://github.com/camunda/orchestration-cluster-api-python/commit/8ee650125d2102f1f0e1d865969e69def9b3fdd8))

### Features

- Add backward-compatible deprecated type aliases for v9 model renames
  ([`fd8ca9b`](https://github.com/camunda/orchestration-cluster-api-python/commit/fd8ca9bb334ec543a4cd5cbf9b025bbbb0bd0695))

### Testing

- Add v9 usage pattern regression guards
  ([`2ed70a4`](https://github.com/camunda/orchestration-cluster-api-python/commit/2ed70a45bd7b7176002e84e9fc913441ce1ebb78))


## v10.1.0-dev.2 (2026-05-08)

### Bug Fixes

- Update examples for branded types and add agent instance examples
  ([`b81c24f`](https://github.com/camunda/orchestration-cluster-api-python/commit/b81c24fd67e65de3156e071fa43491ec6d129d3c))

### Chores

- Add type annotations to fix pyright errors in hook
  ([`b9a1b1a`](https://github.com/camunda/orchestration-cluster-api-python/commit/b9a1b1a73d127664a1bf12b091185960e05ad4f7))

- Fix broken repo-relative link in migration section
  ([`36ea4b4`](https://github.com/camunda/orchestration-cluster-api-python/commit/36ea4b493cd5ce487ece6e3e5ba9964809d2735b))

- Fix misleading docstring in semantic type hook
  ([`eb8a4a3`](https://github.com/camunda/orchestration-cluster-api-python/commit/eb8a4a3cd6b20fff3ef4ddced7b6f5561f1b1175))

- Mark stubs and bundled spec as linguist-generated
  ([`f8d0eba`](https://github.com/camunda/orchestration-cluster-api-python/commit/f8d0eba3ac8cd8e65c7c0e84ecd6903c76cd7de5))

- **generation**: Regenerate SDK for branded types and agent instance operations
  ([`1085772`](https://github.com/camunda/orchestration-cluster-api-python/commit/1085772a943de2b8bce1198b8ceeb0436f14bb16))

- **generation**: Regenerate SDK for bundler 2.4.1 and SPEC_REF main
  ([`31cea17`](https://github.com/camunda/orchestration-cluster-api-python/commit/31cea17cf850077e40227957a06c4ef8363f51e4))

- **generation**: Update generated SDK [skip ci]
  ([`cb69a70`](https://github.com/camunda/orchestration-cluster-api-python/commit/cb69a70ea121adaab4ed2bbaccabbede338eda8a))

### Features

- V10 migration — bundler 2.4.1, SPEC_REF main, README migration section
  ([`973d253`](https://github.com/camunda/orchestration-cluster-api-python/commit/973d2531963777967b7a6b9def6b162eead9dc9d))


## v10.1.0-dev.1 (2026-05-05)

### Bug Fixes

- Add missing @commitlint/config-conventional dependency
  ([`f0d5675`](https://github.com/camunda/orchestration-cluster-api-python/commit/f0d56758b27fc7c83f64323fca6dde74baccd06b))

- Add missing searchResources example and fix get_resource_content pyright error
  ([`3403636`](https://github.com/camunda/orchestration-cluster-api-python/commit/3403636efd10e662898a13a7ade8e0238c58b565))

- Guard spec-controlled identifiers against code injection (SFD-214)
  ([`bd03c38`](https://github.com/camunda/orchestration-cluster-api-python/commit/bd03c38a41b59111dc22378e19946446e8857f76))

- Use File.file_name instead of len(File) in example (pyright)
  ([`c5344f6`](https://github.com/camunda/orchestration-cluster-api-python/commit/c5344f6d499d247cb84a61e0fe2db97edc6953c3))

- **eventual**: Keyword-only consistency, create_task, quieter logs, stricter import asserts
  ([`be7a03e`](https://github.com/camunda/orchestration-cluster-api-python/commit/be7a03e04a6524143b0dabd26c84556c52388477))

- **eventual**: Surface 429s to backpressure manager and tighten typing
  ([`87569e8`](https://github.com/camunda/orchestration-cluster-api-python/commit/87569e85632eef57976f60dd0b1bbc632986798e))

### Chores

- Address PR review comments
  ([`2b469ad`](https://github.com/camunda/orchestration-cluster-api-python/commit/2b469aded62943cd45b320e15d7c11f67c3ee2cc))

- Adopt shared sdk-infra commitlint config
  ([`3f15618`](https://github.com/camunda/orchestration-cluster-api-python/commit/3f156185656b3518c1588edbf97e318fbc95378c))

- Append hooks dir to sys.path instead of prepending
  ([`dcc8993`](https://github.com/camunda/orchestration-cluster-api-python/commit/dcc8993562fc423140be5d63fdec9131bc87dd3c))

- Bump @camunda8/sdk-infra to ^1.0.0
  ([`fd7411e`](https://github.com/camunda/orchestration-cluster-api-python/commit/fd7411ec60e8e2fb7766e82ac1abe3c3df75c893))

- Fix ruff lint errors (E402 noqa, unused import)
  ([`5716d80`](https://github.com/camunda/orchestration-cluster-api-python/commit/5716d80b4f3c30779d52b789bcad3d683983eb7a))

- Prevent stale spec fallback, document itest-local, gitignore node_modules
  ([`1088a92`](https://github.com/camunda/orchestration-cluster-api-python/commit/1088a929fe2a928e78063161459a708a6f5b3a5c))

- Trigger CI re-evaluation after sdk-infra went public
  ([`62e51ea`](https://github.com/camunda/orchestration-cluster-api-python/commit/62e51eaae28b17e150e11a4fe5df5dca57707779))

- Update package-lock.json for sdk-infra@1.0.0
  ([`4134af9`](https://github.com/camunda/orchestration-cluster-api-python/commit/4134af9b033d61d4ea585f0fe7914409a16d401c))

- Widen guard param types to object for pyright compatibility
  ([`10de8f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/10de8f3ec8bd8a00500657d99aad9731130de951))

- **generation**: Update generated SDK [skip ci]
  ([`c02d444`](https://github.com/camunda/orchestration-cluster-api-python/commit/c02d444a4eca7c6219fb248d9c6b5ed781c65c59))

- **generation**: Update generated SDK [skip ci]
  ([`1736a6e`](https://github.com/camunda/orchestration-cluster-api-python/commit/1736a6edfbe05bdc758e31a24b367d166d07142f))

- **generation**: Update generated SDK [skip ci]
  ([`152da58`](https://github.com/camunda/orchestration-cluster-api-python/commit/152da5814c3250591c749ad42a2546de60984eb9))

- **generation**: Update generated SDK [skip ci]
  ([`42a7eb5`](https://github.com/camunda/orchestration-cluster-api-python/commit/42a7eb57f080219f7622eb01425ef3ba95a84ef3))

- **generation**: Update generated SDK [skip ci]
  ([`69ec7fb`](https://github.com/camunda/orchestration-cluster-api-python/commit/69ec7fb8528c8c8ed16c98ef5d7261e5e8e70a53))

- **generation**: Update generated SDK [skip ci]
  ([`6b1e6a5`](https://github.com/camunda/orchestration-cluster-api-python/commit/6b1e6a5b1d2efc8f4524131aef81eec0e655c817))

- **generation**: Update generated SDK [skip ci]
  ([`9c14ffa`](https://github.com/camunda/orchestration-cluster-api-python/commit/9c14ffae73bd3a64fb1909f91dec343f6ae5ea41))

### Continuous Integration

- Adopt reusable spec bundling workflow from sdk-infra
  ([`31c1efa`](https://github.com/camunda/orchestration-cluster-api-python/commit/31c1efaa39c13dca78a86c1b6c6e518e4501bdab))

- Adopt start-camunda and stop-camunda composite actions
  ([`1755383`](https://github.com/camunda/orchestration-cluster-api-python/commit/175538363bfcf51fc47567dd6ad2fe56a86ccb23))

- Move typecheck to test job so pyright runs after generate
  ([`b3dbb9e`](https://github.com/camunda/orchestration-cluster-api-python/commit/b3dbb9e8ec7d95b9ca162c96587804e698e12633))

- Replace inline spec-ref guard with reusable sdk-infra workflow
  ([`49fa6c2`](https://github.com/camunda/orchestration-cluster-api-python/commit/49fa6c2e10d11e328eb9235e2dc67a2c5632eecc))

- Retrigger CI
  ([`7649788`](https://github.com/camunda/orchestration-cluster-api-python/commit/7649788615495d104b96b90a432512d1a8b99e3e))

### Documentation

- Fix PSR version format in release docs (use X.Y.Z-dev.N not X.Y.Z.devN)
  ([`d87e933`](https://github.com/camunda/orchestration-cluster-api-python/commit/d87e933556302feec5bedd0d2f698f1d54783664))

- **agents**: Consolidate Copilot instructions into AGENTS.md
  ([`b2a2e74`](https://github.com/camunda/orchestration-cluster-api-python/commit/b2a2e74ada5ff7c5e4d572e9eaebd545e0c3f314))

### Features

- Add transparent eventual consistency polling for annotated endpoints
  ([`12fd924`](https://github.com/camunda/orchestration-cluster-api-python/commit/12fd924dbf9b38db1feff773852e0bb58ecd74e0))

### Testing

- Replace lambda assignment with def to satisfy ruff E731
  ([`f4a2f7b`](https://github.com/camunda/orchestration-cluster-api-python/commit/f4a2f7ba1ecfccf123785cf04b68e37a8d955cb0))


## v8.9.0-dev.39 (2026-04-14)

### Bug Fixes

- **ci**: Pull --rebase before pushing generated changes
  ([`536ad6d`](https://github.com/camunda/orchestration-cluster-api-python/commit/536ad6d96f36b1d481c71bb6305406b6cf0e4c1d))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`c217701`](https://github.com/camunda/orchestration-cluster-api-python/commit/c217701b2683aa4fe068a87633d4911dd1fc60a6))

- **generation**: Update generated SDK [skip ci]
  ([`17c8ccc`](https://github.com/camunda/orchestration-cluster-api-python/commit/17c8ccc73ded31367623268e60674ded7d8e740a))

### Continuous Integration

- Add dependabot entries for stable/9
  ([`509f372`](https://github.com/camunda/orchestration-cluster-api-python/commit/509f3728cf96974d389bfc6a45e8f53b31543939))

### Documentation

- Document PSR major-bump limitation in MAINTAINER.md and RELEASE.md
  ([`01cb5ed`](https://github.com/camunda/orchestration-cluster-api-python/commit/01cb5ed5dd08df193e9142daa15f80694ca52962))


## v8.9.0-dev.38 (2026-04-14)

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`af77cf4`](https://github.com/camunda/orchestration-cluster-api-python/commit/af77cf43cfa6f263c6516d33ebf13379f373c282))

### Features

- Release SDK 9 for Camunda server 8.9
  ([`0e4ce04`](https://github.com/camunda/orchestration-cluster-api-python/commit/0e4ce041b20072e0f3aad72a90f7d8dc2b473087))

### Breaking Changes

- SDK major version bumped from 8 to 9 to track Camunda server 8.9


## v8.9.0-dev.37 (2026-04-14)

### Chores

- Update publishing config for release
  ([`c3392f0`](https://github.com/camunda/orchestration-cluster-api-python/commit/c3392f08da5fbe3cb5c867f511a0f3851489a41b))

- **generation**: Update generated SDK [skip ci]
  ([`d56f808`](https://github.com/camunda/orchestration-cluster-api-python/commit/d56f808b45b1b52336270e059345a254dd907e3d))

- **generation**: Update generated SDK [skip ci]
  ([`3a48faa`](https://github.com/camunda/orchestration-cluster-api-python/commit/3a48faac3e52da03444568b309bfbcdc6db172b7))

### Features

- Release SDK 9 for Camunda server 8.9BREAKING CHANGE: SDK major version bumped from 8 to 9 to track
  Camunda server 8.9
  ([`9ba3969`](https://github.com/camunda/orchestration-cluster-api-python/commit/9ba3969794af07d3e63a4caffc52c3ea6cb776fb))


## v8.9.0-dev.36 (2026-04-12)

### Bug Fixes

- Address PR #93 review comments
  ([`130703f`](https://github.com/camunda/orchestration-cluster-api-python/commit/130703fae873d97c3ecc4cc5ae810ffa9685a87f))

- Remove type: ignore suppressions by fixing root type issues
  ([`e759826`](https://github.com/camunda/orchestration-cluster-api-python/commit/e759826b09853bab086a271f478534eeb065f13c))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`5d7c8d6`](https://github.com/camunda/orchestration-cluster-api-python/commit/5d7c8d6fbe01c0303f556db1c10090be72bd1718))


## v8.9.0-dev.35 (2026-04-12)

### Bug Fixes

- Address PR #92 review comments
  ([`6b59d7c`](https://github.com/camunda/orchestration-cluster-api-python/commit/6b59d7ccd40a1dfe3c48d46317aef1ee941eb3e1))

- Remove all type: ignore comments from integration tests
  ([`5ae5017`](https://github.com/camunda/orchestration-cluster-api-python/commit/5ae501755c46fd672fd56fde300ba77796e95b97))

- Replace invalid AdvancedStringFilter(gte=) with like= in variables test
  ([`79cd1d3`](https://github.com/camunda/orchestration-cluster-api-python/commit/79cd1d3bce1269423c7d385364ec60308af0f534))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`245b587`](https://github.com/camunda/orchestration-cluster-api-python/commit/245b5873a7c939a115e16dbdd6fa4b4e30ccc935))

### Testing

- Integration test suite for search_process_instances filter and pagination shapes
  ([`0f9807a`](https://github.com/camunda/orchestration-cluster-api-python/commit/0f9807a17369692d206ca4117987cc7d2513bf91))


## v8.9.0-dev.34 (2026-04-12)

### Bug Fixes

- Remove unnecessary f-string prefix
  ([`671108e`](https://github.com/camunda/orchestration-cluster-api-python/commit/671108e0536e142ba42ca0b0f460aeb463dd400d))

### Chores

- Address review comments
  ([`9baab86`](https://github.com/camunda/orchestration-cluster-api-python/commit/9baab86dd7dcdbe6acc4ccd82afa5ea9ea70fee1))

- **generation**: Update generated SDK [skip ci]
  ([`ae0445e`](https://github.com/camunda/orchestration-cluster-api-python/commit/ae0445e2f2489252ce9e710c271023a2fe84e5fb))

- **generation**: Update generated SDK [skip ci]
  ([`a7705df`](https://github.com/camunda/orchestration-cluster-api-python/commit/a7705df3a222e31ce6d845f2a1a3edc5bf6170a2))

- **generation**: Update generated SDK [skip ci]
  ([`17f1acb`](https://github.com/camunda/orchestration-cluster-api-python/commit/17f1acb8966fca0730fdcefdf1d87ce103fc2482))

### Documentation

- Add 'prefer ergonomic helpers' guideline to copilot-instructions
  ([`a1f4e6b`](https://github.com/camunda/orchestration-cluster-api-python/commit/a1f4e6b4ce22399cb9f63bacf365f562a13e7749))

- Update semantic types section to reflect class-based implementation
  ([`5e4e05f`](https://github.com/camunda/orchestration-cluster-api-python/commit/5e4e05f749835e814c2d0666876c3b71ff639ccb))

### Refactoring

- Make semantic types class-based with built-in validation
  ([`3f0844f`](https://github.com/camunda/orchestration-cluster-api-python/commit/3f0844fb116407dfa2ad744c1bafb07df387d384))

- Remove lift_* helpers — class constructors are the single API surface
  ([`d41ead0`](https://github.com/camunda/orchestration-cluster-api-python/commit/d41ead07b3456cca5de7029fe17ca5a63a413efb))

### Testing

- Add semantic types behavioral regression guard
  ([`c4dbe22`](https://github.com/camunda/orchestration-cluster-api-python/commit/c4dbe225d530412cb23202d62eb5d32b48031988))


## v8.9.0-dev.33 (2026-04-09)

### Bug Fixes

- Add missing example regions for hand-written client methods
  ([`3f010a3`](https://github.com/camunda/orchestration-cluster-api-python/commit/3f010a370a44aa6c57a42fd0053311303276a898))

- Validate operation-map file+region references exist
  ([`bc86c4d`](https://github.com/camunda/orchestration-cluster-api-python/commit/bc86c4d730ac07c6e049f3646f1c31093e694d59))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`e6d10b5`](https://github.com/camunda/orchestration-cluster-api-python/commit/e6d10b580697dcd5c210a962642ed0aa841f9fee))

### Testing

- Add CI guard for method example completeness
  ([`71c5f54`](https://github.com/camunda/orchestration-cluster-api-python/commit/71c5f54f39626641e7555ba0cc93b891a8dc59cf))


## v8.9.0-dev.32 (2026-04-08)

### Bug Fixes

- Add isinstance(entry, dict) check before accessing entry fields
  ([`47cda2c`](https://github.com/camunda/orchestration-cluster-api-python/commit/47cda2c23dedd9c083cbe376a11a85a273f58175))

- Broken links in docs synced to camunda-docs
  ([`efc1258`](https://github.com/camunda/orchestration-cluster-api-python/commit/efc12586d0521145a4daf0dfdb37c3cab70042aa))

- Shorten discriminant labels for multi-entry operations
  ([`88a8839`](https://github.com/camunda/orchestration-cluster-api-python/commit/88a88392991fbb01ba13b211948f4fb33099f410))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`a5a7ed9`](https://github.com/camunda/orchestration-cluster-api-python/commit/a5a7ed9561b3e866ca0f5b4b7ee3f930e1f724fe))

### Features

- Add imports field to operation-map entries
  ([`aeee349`](https://github.com/camunda/orchestration-cluster-api-python/commit/aeee349233b623c0a8f8be3d35962cd0deafe625))

### Refactoring

- Move imports to defaultImports in docusaurus config
  ([`9504c1a`](https://github.com/camunda/orchestration-cluster-api-python/commit/9504c1ac2f2b61ad419d4d66929ea6e037e46a8f))


## v8.9.0-dev.31 (2026-04-06)

### Bug Fixes

- Improve API reference formatting in generated docs
  ([`f344e13`](https://github.com/camunda/orchestration-cluster-api-python/commit/f344e137c3db2f4a94efbd7c1580911d535e52a4))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`10cc939`](https://github.com/camunda/orchestration-cluster-api-python/commit/10cc93982acd283364b4c3097360e76f11a13b0e))


## v8.9.0-dev.30 (2026-04-06)

### Bug Fixes

- Broken links in docs synced to camunda-docs
  ([`467ca24`](https://github.com/camunda/orchestration-cluster-api-python/commit/467ca24eb507d40bf3e672aca25ccb8f92c1e696))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`195f237`](https://github.com/camunda/orchestration-cluster-api-python/commit/195f2373ee2a5d74a15846a0dcd44a67ed03e6e3))

- **generation**: Update generated SDK [skip ci]
  ([`18e0c2a`](https://github.com/camunda/orchestration-cluster-api-python/commit/18e0c2ae4e3e0bf1c47b74ffb5a15cde5d9edba8))

- **generation**: Update generated SDK [skip ci]
  ([`5d810fa`](https://github.com/camunda/orchestration-cluster-api-python/commit/5d810fa1100201d96bbcebc48b0b082a511a53a8))

### Documentation

- Require red/green refactor discipline for all bug fixes
  ([`192e54c`](https://github.com/camunda/orchestration-cluster-api-python/commit/192e54cf3c3274eed56b65e0cc2a0dd5d1d468ed))

- Update snippet format and add README examples section to CONTRIBUTING
  ([`e3ec9fa`](https://github.com/camunda/orchestration-cluster-api-python/commit/e3ec9fac744a5ae657ab3fef10c986996e9b5579))


## v8.9.0-dev.29 (2026-04-02)

### Bug Fixes

- Consistent TLS for OAuth transport + secure temp file permissions
  ([`b9631c0`](https://github.com/camunda/orchestration-cluster-api-python/commit/b9631c0288399e621674141e1446baaf3ad4a59d))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`881a0d0`](https://github.com/camunda/orchestration-cluster-api-python/commit/881a0d0dd16f6aab87c9a57289c9933c04f42a1f))

### Features

- Support CA-only TLS (self-signed server certs)
  ([`a354bbb`](https://github.com/camunda/orchestration-cluster-api-python/commit/a354bbb7dc8d0611615056840b11fbd3370a6b5f))

- Support custom TLS certificates (mTLS)
  ([`36eb691`](https://github.com/camunda/orchestration-cluster-api-python/commit/36eb691826838d6f4ca921169308e7d1b47ed2cc))


## v8.9.0-dev.28 (2026-04-01)

### Bug Fixes

- Address PR review comments
  ([`d97ff72`](https://github.com/camunda/orchestration-cluster-api-python/commit/d97ff728ab815ef02715008cc026720e1f825562))

- Address review feedback on document/variable examples
  ([`9e2bcba`](https://github.com/camunda/orchestration-cluster-api-python/commit/9e2bcba14e55a7c9065ce9463f5a0a45f4cd8027))

- Pass decision_definition_key in get_decision_definition example
  ([`fb58542`](https://github.com/camunda/orchestration-cluster-api-python/commit/fb58542f1f8c4e9b689d69816ce1fbe0b61fc8c1))

- Remove get_status example (method not yet on CamundaClient)
  ([`a2b6f35`](https://github.com/camunda/orchestration-cluster-api-python/commit/a2b6f35ca2e6ab751d1cb8082dd8b7f4e647d1d9))

- Remove unused ProcessDefinitionKey import
  ([`c7ac5c5`](https://github.com/camunda/orchestration-cluster-api-python/commit/c7ac5c55ef5a1c7ab0cbafbfc0ee20d003f8e1de))

- Restore get_status example (method now available after PR #69 merge)
  ([`a258701`](https://github.com/camunda/orchestration-cluster-api-python/commit/a2587016e65bb0f6e0844043beed7d80af9fa83d))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`b1c16ee`](https://github.com/camunda/orchestration-cluster-api-python/commit/b1c16eed4f54c97891ae7051b366534d4b69ea6e))

### Documentation

- Add Copilot prompt files
  ([`9d81076`](https://github.com/camunda/orchestration-cluster-api-python/commit/9d810764f219353fb872fe5c0137c8a33d1b8fe2))

- Add examples for document and effective variable operations
  ([`1a00a88`](https://github.com/camunda/orchestration-cluster-api-python/commit/1a00a885ae1072825ff532f4f44416bbc08e7615))

- Parameterize SDK examples and add coverage tooling
  ([`7f541ea`](https://github.com/camunda/orchestration-cluster-api-python/commit/7f541eae22da4431650f7d7508be684bd5789916))

- Sync README snippets
  ([`3b43d65`](https://github.com/camunda/orchestration-cluster-api-python/commit/3b43d6555cf7c9cfdbf9fc2ccf461e6b63bcc8b7))


## v8.9.0-dev.27 (2026-04-01)

### Build System

- **deps**: Bump actions/checkout from 4 to 6
  ([`9c8ac02`](https://github.com/camunda/orchestration-cluster-api-python/commit/9c8ac02dc5798fadebf9f211ea933ce29c388a42))

- **deps**: Bump actions/configure-pages from 5 to 6
  ([`51d40fb`](https://github.com/camunda/orchestration-cluster-api-python/commit/51d40fb86df229af65c098a8ea65b7ed55d3d2d5))

- **deps**: Bump actions/deploy-pages from 4 to 5
  ([`a83ea27`](https://github.com/camunda/orchestration-cluster-api-python/commit/a83ea2765d46ae6d0b537baddfed062226d3ba5e))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`d6ddf40`](https://github.com/camunda/orchestration-cluster-api-python/commit/d6ddf40e4bfbe64a845f166afd6356dcc0f952d1))

### Features

- Embed specHash from spec-metadata.json in published package
  ([`d14e039`](https://github.com/camunda/orchestration-cluster-api-python/commit/d14e039d96e600e546d67cad5e50d2711388c635))

### Refactoring

- Harden spec hash emission per review feedback
  ([`27381c7`](https://github.com/camunda/orchestration-cluster-api-python/commit/27381c7ae1ef98abeff52f31e01232fa8c20e07d))


## v8.9.0-dev.26 (2026-03-31)

### Bug Fixes

- Inject default tenant ID into request body, not path params
  ([`97d8145`](https://github.com/camunda/orchestration-cluster-api-python/commit/97d8145c5c72ecf075cc3d4be441e4de730cf863))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`1b0c57c`](https://github.com/camunda/orchestration-cluster-api-python/commit/1b0c57c7c7a8e1118899202737271d6612059bf2))


## v8.9.0-dev.25 (2026-03-31)

### Bug Fixes

- Address PR review comments on synthesized convenience wrappers
  ([`6198953`](https://github.com/camunda/orchestration-cluster-api-python/commit/61989539013ac246e57772f8e0dbf8e4a1611d6d))

- Expose body-less endpoints (e.g. getStatus) on CamundaClient
  ([`50d6b8e`](https://github.com/camunda/orchestration-cluster-api-python/commit/50d6b8e39932beff6282b42dc516d35fe4c10366))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`abdb8e0`](https://github.com/camunda/orchestration-cluster-api-python/commit/abdb8e06b1fd87d5a7e68f2d725619570706fd64))


## v8.9.0-dev.24 (2026-03-31)

### Bug Fixes

- Harden README code injection
  ([`7dcf7e3`](https://github.com/camunda/orchestration-cluster-api-python/commit/7dcf7e304385138e4c5406774d5074fcc11f9172))

### Build System

- **deps**: Bump actions/setup-node from 4 to 6
  ([`bd62991`](https://github.com/camunda/orchestration-cluster-api-python/commit/bd629915e1a95e48b9788d8484e787bf2c3cbb49))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`21a182d`](https://github.com/camunda/orchestration-cluster-api-python/commit/21a182d4096941fdf3ebb38623945338a22b3124))

- **generation**: Update generated SDK [skip ci]
  ([`8a934c7`](https://github.com/camunda/orchestration-cluster-api-python/commit/8a934c73e40e27b1d205d2e503732998f646b288))

### Documentation

- Fix examples
  ([`27cd67e`](https://github.com/camunda/orchestration-cluster-api-python/commit/27cd67e50caa5453a32daea15456e5df5baf9b30))


## v8.9.0-dev.23 (2026-03-27)

### Build System

- **deps**: Bump actions/configure-pages from 4 to 5
  ([`ef7a38c`](https://github.com/camunda/orchestration-cluster-api-python/commit/ef7a38c5de824aca783f98e567b87fc91835276e))

- **deps**: Bump actions/setup-python from 5 to 6
  ([`180b10b`](https://github.com/camunda/orchestration-cluster-api-python/commit/180b10b06bd0d1b07109f3a3a5f9bab52aa295e3))

- **deps**: Bump actions/upload-pages-artifact from 3 to 4
  ([`9d2ec81`](https://github.com/camunda/orchestration-cluster-api-python/commit/9d2ec812ee2d7830ffccb45ecff54c52b230c4a2))

- **deps**: Bump astral-sh/setup-uv from 5 to 7
  ([`92b3bb4`](https://github.com/camunda/orchestration-cluster-api-python/commit/92b3bb457b16c3d5d667e1d638d1fc3cb1d13051))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`b614759`](https://github.com/camunda/orchestration-cluster-api-python/commit/b6147593dd36ba00515a99991f7cc02642ae97e4))

- **generation**: Update generated SDK [skip ci]
  ([`2b45994`](https://github.com/camunda/orchestration-cluster-api-python/commit/2b45994164f029bdac003c63794005e5efda7d31))

### Features

- Heritable worker configuration defaults
  ([`2bcccc2`](https://github.com/camunda/orchestration-cluster-api-python/commit/2bcccc23a6623fdef7b1580eef9120197e7bf394))


## v8.9.0-dev.22 (2026-03-27)

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`1e67a29`](https://github.com/camunda/orchestration-cluster-api-python/commit/1e67a29a563b086f78aa8ee1619b6ed9e0463ae0))

### Features

- Support job corrections in worker framework
  ([`295a9c3`](https://github.com/camunda/orchestration-cluster-api-python/commit/295a9c3c2dacf474d9d41b26d416a44885141954))


## v8.9.0-dev.21 (2026-03-27)

### Chores

- Regenerate SDK with transcendent tenant_id support
  ([`bfc8034`](https://github.com/camunda/orchestration-cluster-api-python/commit/bfc80343a9637cc3c0f86c0a260fdfc3a7e6d837))

- Remove black/pre-commit, split dep groups, fix method ordering
  ([`e1ae2b6`](https://github.com/camunda/orchestration-cluster-api-python/commit/e1ae2b62329df67357c2299d37516bed32a78b11))

- **generation**: Regenerate SDK with deterministic method ordering
  ([`4cf18a1`](https://github.com/camunda/orchestration-cluster-api-python/commit/4cf18a1812c6c7106ba90e0c2f4922b3179d28ad))

- **generation**: Update generated SDK [skip ci]
  ([`963d4de`](https://github.com/camunda/orchestration-cluster-api-python/commit/963d4de7a77d64b81854757ae700e8f768c08a9e))

- **generation**: Update generated SDK [skip ci]
  ([`8c96417`](https://github.com/camunda/orchestration-cluster-api-python/commit/8c96417bf9f089411939d2f00809f88b74a00b5c))

### Features

- Transcendent tenant_id configuration
  ([`1e80421`](https://github.com/camunda/orchestration-cluster-api-python/commit/1e8042168ce234ae824c5e18c23492d375010a3d))


## v8.9.0-dev.20 (2026-03-25)

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`9d2979f`](https://github.com/camunda/orchestration-cluster-api-python/commit/9d2979f703182720f0509869f3bdeb6df26c5bfb))

### Continuous Integration

- Add Dependabot
  ([`07f1008`](https://github.com/camunda/orchestration-cluster-api-python/commit/07f1008b07cc7745aa1f3481d1456ee80a46af51))

### Features

- Replace per-operation exception classes with per-status exceptions
  ([`0665ce7`](https://github.com/camunda/orchestration-cluster-api-python/commit/0665ce7fb80fffd7de5fb356c8f5de817a61936f))


## v8.9.0-dev.19 (2026-03-25)

### Bug Fixes

- Correct GetStatus region and operation-map entries
  ([`d874823`](https://github.com/camunda/orchestration-cluster-api-python/commit/d8748237dbc2dead1660feeaed6bf30a23fb743e))

- Preserve isinstance guard for nullable semantic type fields
  ([`9e7d1dd`](https://github.com/camunda/orchestration-cluster-api-python/commit/9e7d1dd1ef9adaf94a666564b4428d0810d512aa))

### Build System

- Rebuild from upstream stable/8.9 spec, fix ScopeKey union type generation
  ([`e7f7e5f`](https://github.com/camunda/orchestration-cluster-api-python/commit/e7f7e5fad5d523443f44e91e51e3c6521439a3d6))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`d19eb7e`](https://github.com/camunda/orchestration-cluster-api-python/commit/d19eb7e4b03b3728aae8e760fc5f880276c765af))

- **generation**: Update generated SDK [skip ci]
  ([`09fa9f0`](https://github.com/camunda/orchestration-cluster-api-python/commit/09fa9f03b367b520cdde93db6f5656c1d46cb3e1))

### Documentation

- Add warning for maintainers to README
  ([`2e29088`](https://github.com/camunda/orchestration-cluster-api-python/commit/2e29088e12c1dad7a1fbbb12ef65138cb6d2f245))

- Expand SDK code examples to cover all API operations
  ([`d16a8ed`](https://github.com/camunda/orchestration-cluster-api-python/commit/d16a8edcd45779c424f5b669f527a7372cab476f))

- Update versioning scheme notes
  ([`93cc504`](https://github.com/camunda/orchestration-cluster-api-python/commit/93cc5047065fb97de2d436aae79791dc4763814e))


## v8.9.0-dev.18 (2026-03-23)

### Bug Fixes

- **generator**: Normalize bare $ref responses and fail on warnings
  ([`041f628`](https://github.com/camunda/orchestration-cluster-api-python/commit/041f628d95fc3e3e6495cae8f03e74080576461c))

### Chores

- **build**: Add example typecheck, README sync, and config reference to generate targets
  ([`1f98e92`](https://github.com/camunda/orchestration-cluster-api-python/commit/1f98e92776db919b7725271bfec01fe5603d0d62))

- **generation**: Update generated SDK [skip ci]
  ([`feece5d`](https://github.com/camunda/orchestration-cluster-api-python/commit/feece5dccfc373d798f68d590b171313a128d877))

### Documentation

- Document README examples integration
  ([`89e5d28`](https://github.com/camunda/orchestration-cluster-api-python/commit/89e5d288dfef0a74238453427b6abf7337c90c9e))

- Update section numbering
  ([`1686a3b`](https://github.com/camunda/orchestration-cluster-api-python/commit/1686a3bcd855f6df4d1d2dd27215e1a3065cafc1))


## v8.9.0-dev.17 (2026-03-23)

### Bug Fixes

- Rename ambiguous variable l to line (ruff E741)
  ([`3479c72`](https://github.com/camunda/orchestration-cluster-api-python/commit/3479c721458f8dd96515a9a15c9a230f97d9aea5))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`bca7a55`](https://github.com/camunda/orchestration-cluster-api-python/commit/bca7a55e1bb889e6e7dcbff2f532295fdc53d713))

### Documentation

- Add compilable README examples with snippet sync
  ([`fc33531`](https://github.com/camunda/orchestration-cluster-api-python/commit/fc335316c5dfdcc2f9391b7a271e1308b2b99900))


## v8.9.0-dev.16 (2026-03-20)

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`870beda`](https://github.com/camunda/orchestration-cluster-api-python/commit/870beda220dda8c31e5879b6a21ac2d3cce442ee))

### Features

- Provide sync client to thread strategy handlers via SyncJobContext
  ([`5df28dd`](https://github.com/camunda/orchestration-cluster-api-python/commit/5df28dd04e529fd1735980368b02d7209505d99d))


## v8.9.0-dev.15 (2026-03-20)

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`ae01c85`](https://github.com/camunda/orchestration-cluster-api-python/commit/ae01c859c0e11e938f2cd39b97165d3fcdcb4729))

### Features

- Enable single import point
  ([`74711b5`](https://github.com/camunda/orchestration-cluster-api-python/commit/74711b51a3332f450a1a08c4cb346412bd8a70c2))


## v8.9.0-dev.14 (2026-03-17)

### Bug Fixes

- Add note on execution strategy selection
  ([`5b28380`](https://github.com/camunda/orchestration-cluster-api-python/commit/5b28380de79043636f62cfc69cf8b483b991ff88))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`52e0e9f`](https://github.com/camunda/orchestration-cluster-api-python/commit/52e0e9f45626dbc82285722d47bb3e852a5da8fb))

### Documentation

- Add example of using ConnectedJobContext.client
  ([`58a5a20`](https://github.com/camunda/orchestration-cluster-api-python/commit/58a5a20755dc0e5e5440fb98bd64372fddc2e4d9))

- Add notes on failing jobs in worker
  ([`c76b21b`](https://github.com/camunda/orchestration-cluster-api-python/commit/c76b21b5cb8f4bf78bee030a979a10dfcfcf7264))

### Features

- Build from latest stable/8.9
  ([`1010df7`](https://github.com/camunda/orchestration-cluster-api-python/commit/1010df7856eb72e38f76c739b38a28ce06ebe169))


## v8.9.0-dev.13 (2026-03-09)

### Bug Fixes

- Don't send tenant_filter on job activation if not provided by user
  ([`96d1039`](https://github.com/camunda/orchestration-cluster-api-python/commit/96d103935b5129c6e4868b4d08cf66b8832e0504))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`f90ad47`](https://github.com/camunda/orchestration-cluster-api-python/commit/f90ad47b1e8efd959464a9608f09f92b74793d80))


## v8.9.0-dev.12 (2026-03-09)

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`289d4b6`](https://github.com/camunda/orchestration-cluster-api-python/commit/289d4b6b259d143421a4ddd881cfe43a987b59a0))

### Features

- Tolerate missing in nullable field (supports 8.8 behaviour) for deploy_resources_from_files
  ([`ae5147a`](https://github.com/camunda/orchestration-cluster-api-python/commit/ae5147ac2fd97fa123b9b4b7af1ffe8d83169496))


## v8.9.0-dev.11 (2026-03-09)

### Bug Fixes

- Update configuration reference, add note to backpressure docs with stats
  ([`42b4087`](https://github.com/camunda/orchestration-cluster-api-python/commit/42b4087f184b36e3cf950b0492799180fe8abf34))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`4ebe6ff`](https://github.com/camunda/orchestration-cluster-api-python/commit/4ebe6ffec4eb2b7da0d901517bab5fd9aa39b0fd))

### Features

- Add backpressure implementation and scenario test matrix
  ([`528df22`](https://github.com/camunda/orchestration-cluster-api-python/commit/528df223bf94dcf7721affc755f18cd40da14848))


## v8.9.0-dev.10 (2026-03-05)

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`2ca59bf`](https://github.com/camunda/orchestration-cluster-api-python/commit/2ca59bf32e9a1350550afde2bb043d75e1b19dd7))

### Features

- Add startup jitter to job worker
  ([`e4dbe99`](https://github.com/camunda/orchestration-cluster-api-python/commit/e4dbe99f2e4f5e193e40cc0a31fbef4ed4b8efb6))


## v8.9.0-dev.9 (2026-03-04)

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`cc8c794`](https://github.com/camunda/orchestration-cluster-api-python/commit/cc8c794e39a615a2cc2c4298ec3fce9f28f06e0f))

### Features

- Add client to JobContext for async and thread execution strategy
  ([`d30e519`](https://github.com/camunda/orchestration-cluster-api-python/commit/d30e51931034cbb13cc30db0a5ded6f8cbe99dfc))


## v8.9.0-dev.8 (2026-03-03)

### Bug Fixes

- Correctly handle nullable fields
  ([`a6464ce`](https://github.com/camunda/orchestration-cluster-api-python/commit/a6464ceba75889e53d32c98fd0debeab8e0c88d6))

- Correctly validate .env file
  ([`a03d5b9`](https://github.com/camunda/orchestration-cluster-api-python/commit/a03d5b933a0da98cb6318ed02f4c3a5a5265c5b8))

- Rebuild with latest spec
  ([`9212968`](https://github.com/camunda/orchestration-cluster-api-python/commit/9212968c9f996321cb0c3dd555db8c142a4a2e66))

- Regenerate from main
  ([`ea00363`](https://github.com/camunda/orchestration-cluster-api-python/commit/ea0036359a49c3826fe5fcc20885c2c534ee33b0))

### Chores

- Remove tmp clone files
  ([`946be52`](https://github.com/camunda/orchestration-cluster-api-python/commit/946be52e31212aed7999e46280a8c43800bca823))

- **generation**: Update generated SDK [skip ci]
  ([`eff7dba`](https://github.com/camunda/orchestration-cluster-api-python/commit/eff7dbad45e4d8da38e2ef5ede4b490007bd536a))

### Continuous Integration

- Update Camunda Docs integration
  ([`8f3675a`](https://github.com/camunda/orchestration-cluster-api-python/commit/8f3675aa004ff44053d309e7c2577b2f7b7cd493))

- Use 8.9-SNAPSHOT for integration test
  ([`89307e3`](https://github.com/camunda/orchestration-cluster-api-python/commit/89307e335cbff359b8b18333c0519ae9544346df))

### Features

- Support deprecated enum members
  ([`b1448ec`](https://github.com/camunda/orchestration-cluster-api-python/commit/b1448ecb38435467ea1c632214b827ed6771dae8))


## v8.9.0-dev.7 (2026-02-17)

### Bug Fixes

- Use camunda-schema-bundler 1.3.3. **breaking type changes**
  ([`bc8d777`](https://github.com/camunda/orchestration-cluster-api-python/commit/bc8d7774cb2eba13653371a001cba478d64aceb7))

### Chores

- Add linting and typecheck precommit hook
  ([`e3bcc05`](https://github.com/camunda/orchestration-cluster-api-python/commit/e3bcc05d16e02061db7b43aeedb9e927ea4fdda8))

- Update MAINTAINER doc with Docusarus integration
  ([`f7ccdcc`](https://github.com/camunda/orchestration-cluster-api-python/commit/f7ccdccc22b8fd2e1f19674f3482de32d2aa44cc))

- Use same code formatter in generation and precommit
  ([`d60f52b`](https://github.com/camunda/orchestration-cluster-api-python/commit/d60f52bf56ec0af32e1d263f4cb84841918e6e35))

- **generation**: Update generated SDK [skip ci]
  ([`9f3a43e`](https://github.com/camunda/orchestration-cluster-api-python/commit/9f3a43ec1a8df527ed3f6f81c61a23980bb4c088))

- **generation**: Update generated SDK [skip ci]
  ([`5de8f5b`](https://github.com/camunda/orchestration-cluster-api-python/commit/5de8f5ba9875523546cd3205755dfe762000e3b4))

- **generation**: Update generated SDK [skip ci]
  ([`ff730f0`](https://github.com/camunda/orchestration-cluster-api-python/commit/ff730f05b1c4480be132bfcde75525ce2af916ec))

- **generation**: Update generated SDK [skip ci]
  ([`d792035`](https://github.com/camunda/orchestration-cluster-api-python/commit/d79203543e18edc7c02e8abd38f764b87d37f5e2))

- **generation**: Update generated SDK [skip ci]
  ([`48c793e`](https://github.com/camunda/orchestration-cluster-api-python/commit/48c793ecb421b84f4bbef71b5cbdf8bfcc3b473d))

- **generation**: Update generated SDK [skip ci]
  ([`5186476`](https://github.com/camunda/orchestration-cluster-api-python/commit/518647611e7de4b0b7f204ef99fc04447e958c14))

- **generation**: Update generated SDK [skip ci]
  ([`3101d25`](https://github.com/camunda/orchestration-cluster-api-python/commit/3101d25913e3e32c0a2ca6ea9f90623198fecc54))

- **generation**: Update generated SDK [skip ci]
  ([`a6ac683`](https://github.com/camunda/orchestration-cluster-api-python/commit/a6ac683e43a5204f798bda3e1989e04925d66a48))

### Code Style

- Lint all code
  ([`db876bb`](https://github.com/camunda/orchestration-cluster-api-python/commit/db876bb4c197d5f0a3bece6193dcd882a790289e))

- Reformat with normalised format
  ([`6d659f2`](https://github.com/camunda/orchestration-cluster-api-python/commit/6d659f2d75efdf68d18bdf97a38f874b66e2e44a))

### Documentation

- Add admonition to README for maintainer awareness
  ([`038ec29`](https://github.com/camunda/orchestration-cluster-api-python/commit/038ec29cca07ee37e379702036b125b98d0169c6))

- Add md-doc support for Docusaurus
  ([`394bda0`](https://github.com/camunda/orchestration-cluster-api-python/commit/394bda025ddcfae45b30b7a1675cda8eb74c012f))

- Reorder README sections for Docusaurus integration
  ([`11a2f56`](https://github.com/camunda/orchestration-cluster-api-python/commit/11a2f56c7472129a5f8087dcc2f19b83a43245a0))

- Reorganise for Docusaurus
  ([`c8bb4af`](https://github.com/camunda/orchestration-cluster-api-python/commit/c8bb4af84d3793b26aa9d1f6f9ab91a7773d9cca))

- Support Docusaurus integration
  ([`b6b74cf`](https://github.com/camunda/orchestration-cluster-api-python/commit/b6b74cf8c4996ac6ce0d0e9f1cf70deed83211b2))

- Support Docusaurus link requirements
  ([`83077b3`](https://github.com/camunda/orchestration-cluster-api-python/commit/83077b35d08b5fb9a29d06aa370bee2df3c4280f))

- Update Docusaurus integration
  ([`a90ae7f`](https://github.com/camunda/orchestration-cluster-api-python/commit/a90ae7fbca3711d3a4e654f37f51956e95cc6448))

- Use modified README as landing page in Docusaurus
  ([`8eacc97`](https://github.com/camunda/orchestration-cluster-api-python/commit/8eacc97e2ad086451bc1be59b7b6577a73be2d66))


## v8.9.0-dev.6 (2026-02-15)

### Bug Fixes

- Fix errors in type declarations
  ([`0d3a0b6`](https://github.com/camunda/orchestration-cluster-api-python/commit/0d3a0b6234357d9aa8d7af9dee4dc7c231e077fe))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`99c3c8b`](https://github.com/camunda/orchestration-cluster-api-python/commit/99c3c8babb56378564d3d9884dfb5463569c84f5))

- **generation**: Update generated SDK [skip ci]
  ([`64bd5aa`](https://github.com/camunda/orchestration-cluster-api-python/commit/64bd5aa617eef85c0b318cdc3072880fcad445ec))

### Documentation

- Add note on versioning and breaking changes
  ([`8abaf62`](https://github.com/camunda/orchestration-cluster-api-python/commit/8abaf627a3c67576da3ad39e1c64b896e9b5db5e))

### Features

- Add typing declarations
  ([`b65b72f`](https://github.com/camunda/orchestration-cluster-api-python/commit/b65b72fba66cdae24c01ba138a871090b0ef30ef))


## v8.9.0-dev.5 (2026-02-14)

### Bug Fixes

- Lift path params to semantic types
  ([`886ca70`](https://github.com/camunda/orchestration-cluster-api-python/commit/886ca7070e2976419d95d28a6ef80197a0eb849f))

- Use camunda-schema-bundler for generation
  ([`9e50ea1`](https://github.com/camunda/orchestration-cluster-api-python/commit/9e50ea1e6c9b04714f6b87e76af3dd3c3bedb88c))

### Chores

- Fix config reference generator for logging config
  ([`8ad5cb5`](https://github.com/camunda/orchestration-cluster-api-python/commit/8ad5cb5f8503b495474bfba8b0249c8c80c0c8f0))

- **generation**: Update generated SDK [skip ci]
  ([`2a98370`](https://github.com/camunda/orchestration-cluster-api-python/commit/2a983709c36b8b4de07548222fb42eea2369a80d))

### Code Style

- Format code
  ([`eba92de`](https://github.com/camunda/orchestration-cluster-api-python/commit/eba92deb453195723c869e483deb70199bdcf1dc))

### Continuous Integration

- Use camunda-schema-bundler binary
  ([`64a6275`](https://github.com/camunda/orchestration-cluster-api-python/commit/64a6275d39a8dcb0c5ce3230a450853e1544d7f4))

- Use npx for camunda-schema-bundler
  ([`5908320`](https://github.com/camunda/orchestration-cluster-api-python/commit/59083203879cbf71f7170536a39f80bcd9471c05))

### Documentation

- Add link to docs
  ([`c6e13b4`](https://github.com/camunda/orchestration-cluster-api-python/commit/c6e13b4cc0bf9d4f1c5e09adf939a375ecb5de99))

- Add type-checked examples
  ([`4daac2d`](https://github.com/camunda/orchestration-cluster-api-python/commit/4daac2dfbb0d5bec34fb08e74cdcddc5a7470702))

- Explain Sync and Async clients
  ([`2355c82`](https://github.com/camunda/orchestration-cluster-api-python/commit/2355c82a6806c60b141918d76c70b250f4bed75f))

- Generate docs with Sphinx
  ([`b2782f3`](https://github.com/camunda/orchestration-cluster-api-python/commit/b2782f30308120d893194d29f779116f1f18504b))

- Inject examples into generated code
  ([`94a5bf3`](https://github.com/camunda/orchestration-cluster-api-python/commit/94a5bf360c2d94c322a0148400c135cf81607927))

- Minor edit
  ([`9c3d6a3`](https://github.com/camunda/orchestration-cluster-api-python/commit/9c3d6a3997349a69329b521210d2a15dfa9e90a4))

### Features

- Add custom logging support
  ([`0c29eac`](https://github.com/camunda/orchestration-cluster-api-python/commit/0c29eacaa2aff9e1f98d430e4564fc4a83e2a05a))

- Add logger to worker JobContext
  ([`e9f742c`](https://github.com/camunda/orchestration-cluster-api-python/commit/e9f742c21bd4859e70075a8056953cc755427130))


## v8.9.0-dev.4 (2026-02-12)

### Bug Fixes

- Add configuration reference to README
  ([`3647014`](https://github.com/camunda/orchestration-cluster-api-python/commit/3647014d242a0776a1ef10d2e7a223d60588a0ed))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`1ca35cf`](https://github.com/camunda/orchestration-cluster-api-python/commit/1ca35cf5486ad4d1878447e393045133fc28ae63))

### Continuous Integration

- Add hint to workflow
  ([`6bd3b08`](https://github.com/camunda/orchestration-cluster-api-python/commit/6bd3b082e236a432d33dbb66b86ef0b417ffac79))


## v8.9.0-dev.3 (2026-02-12)

### Bug Fixes

- Update test coverage and docs
  ([`0e4f495`](https://github.com/camunda/orchestration-cluster-api-python/commit/0e4f495465c3319e23470cc9364e2367b3dba596))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`466c825`](https://github.com/camunda/orchestration-cluster-api-python/commit/466c825d37e2025ccf8cfcf088032703c17fdb97))


## v8.9.0-dev.2 (2026-02-12)

### Bug Fixes

- Strictly type check SDK
  ([`c1693cf`](https://github.com/camunda/orchestration-cluster-api-python/commit/c1693cfccc7f7cf99322d51f26fb716911825b0a))

### Chores

- Generated code
  ([`65b15b7`](https://github.com/camunda/orchestration-cluster-api-python/commit/65b15b7c93a1a5718114c2b84d0cf434ee5fb27b))

- Regenerate
  ([`e055b7e`](https://github.com/camunda/orchestration-cluster-api-python/commit/e055b7e7cb5814e2a82bf8620aa44fe5269d1fe4))

- Strict type checking
  ([`40bf35c`](https://github.com/camunda/orchestration-cluster-api-python/commit/40bf35c5f29c5472b42985de45ae1a4bd368ef60))

- **generation**: Update generated SDK [skip ci]
  ([`cf1495f`](https://github.com/camunda/orchestration-cluster-api-python/commit/cf1495fd3c0d15bf0973aad6bcf3f4cb569305b6))

- **generation**: Update generated SDK [skip ci]
  ([`7e3fd9b`](https://github.com/camunda/orchestration-cluster-api-python/commit/7e3fd9b91ee17e0b1a55fbeb3f60e4ab6b6ad1c1))

### Refactoring

- Address review feedback
  ([`95e28c9`](https://github.com/camunda/orchestration-cluster-api-python/commit/95e28c9e6bea1c9c44f91fdfec7f7afe5534ab08))

- Fix linting error
  ([`9dbd7da`](https://github.com/camunda/orchestration-cluster-api-python/commit/9dbd7daeea0fff98d40a3b342f5cf98105085dd7))


## v1.2.0-dev.1 (2026-02-11)

### Chores

- Add default excludes
  ([`6948418`](https://github.com/camunda/orchestration-cluster-api-python/commit/6948418cd488a362a646ad177d42b4720b08fc8f))

- Branch automatically constrains version
  ([`aa202e1`](https://github.com/camunda/orchestration-cluster-api-python/commit/aa202e172be816637b28f14263ec26c7947860f3))

- Change prerelease token to dev
  ([`363b209`](https://github.com/camunda/orchestration-cluster-api-python/commit/363b209bcea53666daff85a174c7b362bbf649b1))

- Fix linting
  ([`2251c0f`](https://github.com/camunda/orchestration-cluster-api-python/commit/2251c0f183d1cd3338efe88bab92421ec4ef1560))

- Set up packaging workflow
  ([`c4730b5`](https://github.com/camunda/orchestration-cluster-api-python/commit/c4730b5d7df91c511a4ef6f2e3db7fc64284724b))

- **generation**: Update generated SDK [skip ci]
  ([`84acdca`](https://github.com/camunda/orchestration-cluster-api-python/commit/84acdcac9ad6ac144382e87b2f09c369a0d339e7))

### Continuous Integration

- Align publishing
  ([`6948b1f`](https://github.com/camunda/orchestration-cluster-api-python/commit/6948b1f395c2b56e8d9e6fd4e002cff483fd1224))

- Test on 3.10 and 3.14
  ([`dab6863`](https://github.com/camunda/orchestration-cluster-api-python/commit/dab6863320cdd1ae610771c03df245a6893bfe16))

### Refactoring

- Address review comments
  ([`73c0636`](https://github.com/camunda/orchestration-cluster-api-python/commit/73c06368af0df8286864345056de55f648b52ad7))

### Server

- Start 8.9 prerelease line
  ([`b507169`](https://github.com/camunda/orchestration-cluster-api-python/commit/b507169159af106ffe0888fef5ac7c14339dc116))


## v1.1.3 (2026-02-11)

### Bug Fixes

- Declare 3.10 support
  ([`8bd3d52`](https://github.com/camunda/orchestration-cluster-api-python/commit/8bd3d52bb14a435ca0f0b463193615cae71c04ad))

- Docs deployment. fixes #47
  ([`92684ef`](https://github.com/camunda/orchestration-cluster-api-python/commit/92684ef1c794f013133958849261e643dcba7e04))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`021e4e6`](https://github.com/camunda/orchestration-cluster-api-python/commit/021e4e68e8c176225a1303dcee4c20f0662cec38))


## v1.1.2 (2026-02-10)

### Bug Fixes

- Correctly set version during publish
  ([`ec19cd8`](https://github.com/camunda/orchestration-cluster-api-python/commit/ec19cd875adc798506c5111381130d217e009850))

### Chores

- Ignore egg-info
  ([`b460431`](https://github.com/camunda/orchestration-cluster-api-python/commit/b46043154fd90e8551fe79980b9879a89f119d92))

- **generation**: Update generated SDK [skip ci]
  ([`62ae279`](https://github.com/camunda/orchestration-cluster-api-python/commit/62ae2793f9e907c51e3b1be459fedf9a68495c83))


## v1.1.1 (2026-02-10)

### Bug Fixes

- Apply review feedback and regenerate
  ([`6262d85`](https://github.com/camunda/orchestration-cluster-api-python/commit/6262d8594bb94266cf3932ac2d80a24fd9424b3c))

### Chores

- Add configuration resolver
  ([`04a34c9`](https://github.com/camunda/orchestration-cluster-api-python/commit/04a34c9ef61c88e47700dff3cd8a79f850b3ae2c))

- Add opt-in env file loading
  ([`f812867`](https://github.com/camunda/orchestration-cluster-api-python/commit/f812867e841b20bc0f4e878d6b96c43615389dab))

- Avoid tar pit on SaaS
  ([`0708b6b`](https://github.com/camunda/orchestration-cluster-api-python/commit/0708b6b9873386269c245cfe84d684291a14ddaa))

- Deploy on push to main
  ([`c50076e`](https://github.com/camunda/orchestration-cluster-api-python/commit/c50076e8f7c6be40c0fb89bcee8f8fc25d7ecb57))

- Emit debug statement on exception
  ([`5340503`](https://github.com/camunda/orchestration-cluster-api-python/commit/5340503a89f3c57fc0fdbbeb625afeacb535a444))

- Enhance exception documentation
  ([`09b9dd7`](https://github.com/camunda/orchestration-cluster-api-python/commit/09b9dd723a310fcd2014fd1c8ff4a76aa4a2f4d7))

- Fix no httpx module
  ([`3892443`](https://github.com/camunda/orchestration-cluster-api-python/commit/3892443120796d2d4befe7e96a36362a55f9041f))

- Fixes to doc generation
  ([`8bd4b76`](https://github.com/camunda/orchestration-cluster-api-python/commit/8bd4b7679530993b640507ba5840e8b5c106281b))

- Implement OAuth
  ([`1609caf`](https://github.com/camunda/orchestration-cluster-api-python/commit/1609caff45c005173fa7f0abeea73a24c005a3d0))

- Implement OAuth and Basic auth
  ([`fc1c6d2`](https://github.com/camunda/orchestration-cluster-api-python/commit/fc1c6d24541b28f44a8b1ab067d4e668df838f2f))

- Implement pluggable auth
  ([`8c9ab6f`](https://github.com/camunda/orchestration-cluster-api-python/commit/8c9ab6ff2e1470756d559acd2a033cffa5e992bf))

- Install all dependencies for pdocs
  ([`03a8c7c`](https://github.com/camunda/orchestration-cluster-api-python/commit/03a8c7c5b1e6d69cd936f15d8824213f6821dd46))

- Install root dependencies
  ([`0106422`](https://github.com/camunda/orchestration-cluster-api-python/commit/010642236cbb88ed7a52ec5447dc006e9cdcf78b))

- Set environment for github
  ([`2f7f8e0`](https://github.com/camunda/orchestration-cluster-api-python/commit/2f7f8e083d59dc6651ba6c142a5f45aa8023b0a5))

- Split client to sync and async
  ([`51ca5d5`](https://github.com/camunda/orchestration-cluster-api-python/commit/51ca5d56813a9a6edbb2e896775662fc0764e690))

- Update week_2 demo
  ([`c6cc041`](https://github.com/camunda/orchestration-cluster-api-python/commit/c6cc041ee520a27bf56e34d94556202f64b252c7))

- Wip
  ([`316908f`](https://github.com/camunda/orchestration-cluster-api-python/commit/316908fa20e9e64deb1c8b73e2ec1b1baf36f14f))

- **generation**: Update generated SDK [skip ci]
  ([`915833c`](https://github.com/camunda/orchestration-cluster-api-python/commit/915833c84aa2e13336a6d7b10ac63c79e978a3d3))

### Continuous Integration

- Support temporary spec override via env vars
  ([`1cf17a0`](https://github.com/camunda/orchestration-cluster-api-python/commit/1cf17a0869f0cbd74e695a7b268793cc84795a50))

### Documentation

- Add comment to exception swallowing
  ([`3e63fe2`](https://github.com/camunda/orchestration-cluster-api-python/commit/3e63fe284b15742017cdebf4f480966e8c3800b5))

- Document deploy_resources_from_files
  ([`a443e55`](https://github.com/camunda/orchestration-cluster-api-python/commit/a443e551501d45a0dba4927023be1935f508a8df))

- Remove forward reference of JobContext
  ([`531d138`](https://github.com/camunda/orchestration-cluster-api-python/commit/531d138d4aa7f3e83eee67591c8363a16ec019dc))

- Update docs/provided-auth-strategies.md
  ([`e3d298b`](https://github.com/camunda/orchestration-cluster-api-python/commit/e3d298ba963a51899d80e9339dbe4feb19b5efb0))

- Update documentation
  ([`35067af`](https://github.com/camunda/orchestration-cluster-api-python/commit/35067afe7f5c6ba4a9662e649a0cb3e020f1b2db))

### Refactoring

- Fix type errors
  ([`94f44a4`](https://github.com/camunda/orchestration-cluster-api-python/commit/94f44a41cc0c4f8eeaa7cf0af86a024a2afed4ad))


## v1.1.0 (2026-01-13)

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`b4be73a`](https://github.com/camunda/orchestration-cluster-api-python/commit/b4be73aa7bef594db74537077bf48bde26e4b685))

### Features

- Deploy docs to github
  ([`997aa2b`](https://github.com/camunda/orchestration-cluster-api-python/commit/997aa2b07628a6ab8a014d0c11e4c1749ccb8c3e))

- Use pdoc to generate docs-api
  ([`ceaf5a8`](https://github.com/camunda/orchestration-cluster-api-python/commit/ceaf5a8757b683b41e21633e097fb4b3e64e1bad))


## v1.0.1 (2026-01-13)

### Bug Fixes

- Add request_timeout to job worker
  ([`53d9cb4`](https://github.com/camunda/orchestration-cluster-api-python/commit/53d9cb4d4ddfb2fc2d0d5b6a33c432a2618ef714))

### Chores

- **generation**: Update generated SDK [skip ci]
  ([`8224165`](https://github.com/camunda/orchestration-cluster-api-python/commit/8224165fd486b6d4366f3ed6620de3c4cadb1deb))


## v1.0.0 (2026-01-08)

- Initial Release
