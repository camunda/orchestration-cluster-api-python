## Camunda Orchestration Cluster API – Python SDK Generator

This project generates a Python SDK for the Camunda 8 Orchestration Cluster REST API from the OpenAPI specification.

### Overview

- Fetches the OpenAPI spec via shallow clone from the public repository (fallback to local checked-out repo if offline).
- Generates the SDK using `openapi-python-client`.
- Provides an extensible hooks system for pre- and post-processing tasks.

### Requirements

- Python 3.11+ to run the generator (`openapi-python-client` >= 0.29 requires it). The published SDK still supports Python 3.10+: post-gen hook `0030_py310_compat` keeps the generated code 3.10-compatible.
- `uv` package manager

### Quick start

```bash
cd orchestration-cluster-api-python
# Install deps and run generation (defaults to output in ./generated)
make generate
```

Generated SDK will be placed in `generated/` by default. You can change this with `--out-dir`.

### Local fallback of the spec

If the network is not available or the remote repository cannot be reached, the generator will use the locally cloned spec at:

- `../camunda-orchestration-cluster-api/specification/rest-api.yaml`

Ensure that repository is present in the workspace if you need offline generation.

### Configuration

`generator-config-python-client.yaml` holds generator options such as package name. You may add or tweak options there.

You can also pass CLI arguments:

```bash
python3 generate.py \
  --out-dir ./generated \
  --generator python \
  --spec-ref main \
  --package-name camunda_orchestration_sdk
```

Run `python3 generate.py --help` for all options.

> **Metadata note:** default-tenant injection, semantic types and `SPEC_HASH`
> emission are driven by bundler metadata that must match the spec being
> generated. That metadata is only available when you generate from a bundle
> produced by `camunda-schema-bundler` (`make generate`, or
> `--bundled-spec <path>` with its `<stem>-metadata.json` sidecar). A bare
> `generate.py` run fetches live upstream `main` and **skips** the
> metadata-driven steps, because the committed
> `external-spec/bundled/spec-metadata.json` snapshot is pinned and may not
> match the fetched spec.

To temporarily generate against a different spec branch/tag/SHA from the upstream Camunda repo, set `--spec-ref` (default is `main`).

For the default v2 generator flow (used by `make generate`):

```bash
uv run generate.py \
  --generator openapi-python-client \
  --config generator-config-python-client.yaml \
  --spec-ref 45369-fix-spec \
  --skip-tests
```

Or via Make, which bundles the requested ref into `external-spec/` and then generates from it (`make generate` alone uses the committed spec):

```bash
make bundle-spec SPEC_REF=45369-fix-spec
make generate
```

### CI: the committed spec

CI and releases never fetch the spec: they test and publish the committed `external-spec/` and `generated/`, and fail if regenerating from the committed spec changes any committed file. Upstream changes arrive through the **Spec sync** PR (`.github/workflows/spec-sync.yml`), which runs `make bundle-spec` and regenerates. To pin a branch to another upstream ref, change the `SPEC_REF` default (in `Makefile` and `scripts/bundle-spec.sh`) in a PR; the Spec sync runs the branch's own copy.

### Hooks (post-processing)

Add Python files under `hooks/` exporting a `run(context)` function. Hooks are executed in sorted order after generation.

`context` includes:

- `out_dir`: path to the generated SDK directory
- `spec_path`: path to the spec used for generation
- `config_path`: path to the generator config file
- `generator`: the generator type used (default `python`)

Example hook: see `hooks/postprocess_example.py`.

Unicode property escapes (`\p{L}`, `\p{N}`) in spec patterns are expanded to explicit code point ranges by `hooks/post_gen/_unicode_regex.py`, using the generator interpreter's `unicodedata`. To keep generated output deterministic the hook pins the Unicode version (`PINNED_UNICODE_VERSION`) and fails on any other. When you bump `.python-version` to a Python with a newer Unicode database, bump the pin and regenerate in the same change.

### Acceptance tests (post-generation)

After generation and post-processing, acceptance tests run automatically unless `--skip-tests` is provided. Tests live under `tests/acceptance/` and run against the generated package by injecting `PYTHONPATH`.

Run tests manually:

```bash
make test
```

#### Property-based tests (pilot)

`tests/acceptance/test_secret_redaction_properties.py` uses [Hypothesis](https://hypothesis.readthedocs.io/) to state the credential-redaction invariants over arbitrary secret strings instead of hand-picked ones. Property tests here must be deterministic: set `derandomize=True` and `database=None` in `@settings` so a given revision always runs the same examples (no `.hypothesis/` state, no flaky failures). When one fails, Hypothesis prints a minimal falsifying example; turn it into an example-based regression test as well.

### Contract kernel and golden traces

`runtime/contract_kernel.py` is a pure port of the Ada contract
(`src/camunda_contract.ads` in https://github.com/camunda/orchestration-cluster-api-ada):
activation slots, job lease, retry decisions, the HTTP permit gate, backpressure,
handler and settle machines. Each function takes the state and the event and returns
the output and the next state; it does no I/O and reads no clock. `runtime/job_worker.py`
sizes activation batches, holds slots and decides job-command retries through it, and
`runtime/backpressure.py` acquires and releases HTTP permits (with generation-tagged
tokens) through it. Do not add a second copy of that arithmetic in the adapters.

`tests/acceptance/test_contract_traces.py` replays every golden trace in
`tests/acceptance/contract_traces/`, vendored from a pinned Ada commit (see
`PINNED_COMMIT`). To move the pin, run `scripts/vendor-contract-traces.sh <sha>` and
fix the kernel until the replay is green again. Never edit the vendored JSON by hand.

### Integration tests (opt-in)

Integration tests live in `tests/integration` and require a running server. They are skipped unless `CAMUNDA_INTEGRATION=1` is set. By default, the client points to `http://localhost:8080/v2`; override with `CAMUNDA_REST_ADDRESS`.

Run manually:

```bash
make itest
```

### Make targets

- `make generate` – run the generator (uses Python script)
- `make test` – run acceptance tests
- `make itest` – generate SDK and run integration tests (requires running server)
- `make itest-local` – run integration tests using already-bundled spec (for CI or local debugging with pre-fetched artifact)
- `make lint` – run ruff linter
- `make typecheck` – run ty type checker
- `make api-compat MAJOR=<N>` – compare the public API of `generated/` with the newest published `N.x.y` release
- `make docs-api` – generate API documentation to `./public/`
- `make preview-docs` – generate and serve docs locally
- `make clean` – remove the `generated/` directory
- `make clean_spec` – remove the `.openapi-cache/` directory
- `make clean-docs` – remove generated documentation

### API compatibility on stable branches

`stable/N` follows a moving upstream spec through its Spec sync PRs, so a spec change can change the public API. `scripts/api_compat.py` compares the API of `generated/` with the newest non-prerelease `N.x.y` on PyPI and lists every change that would break code written against it: removed modules, classes, functions, attributes or enum members; new required parameters; narrowed parameter types; and result values that became wider (for example a response field turning `str | None` or `str | Unset`). Request models may widen; response models may narrow. Exit codes: `0` compatible, `1` breaking, `2` setup error.

- The `API compatibility` check runs on every PR to `stable/**` and compares it with its base branch, both regenerated from their checked-in bundled specs, so a PR answers only for its own changes.
- The Publish workflow compares what it is about to release with the newest `N.x.y` on PyPI before releasing from `stable/**`.
- If a break is intended (e.g. a bug fix that must change the API), apply the `api-break-approved` label to the PR. The check still lists the breaks but passes. The release gate accepts the label only on a PR merged into the release branch since the baseline release, and only for the API as of that PR's merge: a break added afterwards needs its own approval. For a break with no PR to label, re-run Publish manually with `api_break_approved`.

Run it locally with `make api-compat MAJOR=10`.

### README Code Examples

Code blocks in `README.md` are **injected from compilable example files** — do not edit them inline.

- **Source of truth**: `examples/readme.py` (type-checked by ty during build)
- **Sync script**: `scripts/sync-readme-snippets.py`
- **CI gate**: `python3 scripts/sync-readme-snippets.py --check` (fails if README is out of sync)

**How it works:**

1. Wrap code in `examples/readme.py` with `# region RegionName` / `# endregion RegionName` tags.
2. In `README.md`, place `<!-- snippet-source: examples/readme.py | regions: RegionName -->` immediately before the fenced code block.
3. Run `python3 scripts/sync-readme-snippets.py` to update README (or the build does it automatically).
4. Composite regions: `<!-- snippet-source: examples/readme.py | regions: A+B -->` concatenates regions A and B separated by a blank line.
5. Exempt blocks: use `<!-- snippet-exempt: reason -->` above a code block to exclude it from injection enforcement (e.g. pseudo-code).

The script auto-upgrades legacy `<!-- snippet:Name -->` markers to the new descriptive format.

**Adding a new README example:**

1. Add/edit the region-tagged code in `examples/readme.py`.
2. Add/verify the `<!-- snippet-source: examples/readme.py | regions: RegionName -->` marker in `README.md`.
3. Run `python3 scripts/sync-readme-snippets.py` to sync.
4. Run `uv run ty check` to confirm the example type-checks.

**Never edit a snippet-marked code block directly in README.md** — it will be overwritten on the next sync.
