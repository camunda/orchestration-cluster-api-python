# Conformance behaviour tier: job command retries (issue 612)

Evidence for https://github.com/camunda/orchestration-cluster-api-python/issues/615, the
behavioural check that https://github.com/camunda/orchestration-cluster-api-python/issues/612
asks for after the fix in https://github.com/camunda/orchestration-cluster-api-python/pull/614.

## Run

- SDK: this repository's `main` at `0207141` (includes the merge of
  https://github.com/camunda/orchestration-cluster-api-python/pull/614), built from the local
  checkout as `camunda-orchestration-sdk==11.0.0.dev40`.
- Suite: https://github.com/camunda/camunda-sdk-conformance-test at
  `a2797aaa84bc61c1b962251f5812711267cbc1f7`.
- Command (from the suite checkout, after `npm ci`):

  ```bash
  npm run conformance -- --phase behaviour --sdks python --python-path <this repo>
  ```

The behaviour tier runs the SDK's real job worker against a scripted server on localhost
(no cluster). Each scenario scripts the responses (503, 504, a connection dropped after the
request was sent) and judges the wire log.

## Result

`Results: 10 scenarios passed, 0 failed, 0 errors` — `PASSED: no findings beyond the known divergences.`

| Scenario | What it asserts | Python |
| --- | --- | --- |
| `complete-503-budget` | complete answered 503 forever is retried up to the configured budget, then given up, and the slot is freed (the worker activates again) | ✅ |
| `complete-504-unknown` | complete answered 504 is retried at most within the budget, no failJob follows, the slot is freed | ✅ |
| `complete-dropped-after-send` | complete whose connection drops after send: same rules as 504 | ✅ |
| `settle-on-ack` | the slot is released once the command is acknowledged | ✅ |
| `complete-404`, `complete-409`, `complete-429-retried`, `complete-dropped-before-read` | other settle/retry rules | ✅ |
| `create-429-fail-fast` | create on 429 follows the current contract default | ✅ |
| `create-504-no-retry` | create is not retried after an unknown outcome | ✅ |

Decision summary: `command.retry` ✅, `command.no-fail-after-unknown` ✅,
`settle.release-on-ack` ✅, `initiate.fail-fast` ✅, `call.no-retry-after-unknown` ✅.

### Notes

- The suite has renamed `create-429-then-ok` since issue 612 was filed. The contract now
  makes create fail fast on 429 by default (`create-429-fail-fast`, passes) with retry as
  an opt-in (`create-429-retry-opt-in`).
- Scenarios marked "no SDK option yet" were not run for Python: `complete-ack-timeout`,
  `create-429-retry-opt-in`, `create-504-retry-opt-in`, and the `poll:*` activation
  backoff scenarios (the adapter can't set `errorBaseMs` / `errorCapMs`). The activation
  backoff constants are covered by `tests/acceptance/test_http_retry.py`.
- The `pool:*` transport scenarios are provisional (report-only) and out of scope here.
