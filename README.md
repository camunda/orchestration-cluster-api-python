# Camunda Orchestration Cluster API – Python SDK

<!-- WARNING: The content and specific structure of this file drives Docusaurus generation in camunda-docs. Also, code examples are injected during build. Please refer to MAINTAINER.md before editing. -->
<!-- docs:cut:start -->
[![PyPI - Version](https://img.shields.io/pypi/v/camunda-orchestration-sdk)](https://pypi.org/project/camunda-orchestration-sdk/)
[![Documentation](https://img.shields.io/badge/docs-API%20Reference-blue)](https://camunda.github.io/orchestration-cluster-api-python/)
<!-- docs:cut:end -->

A fully typed Python client for the [Camunda 8 Orchestration Cluster REST API](https://docs.camunda.io/docs/apis-tools/camunda-api-rest/camunda-api-rest-overview/). Fully compliant with the Camunda OpenAPI spec with hand-written runtime infrastructure for authentication, configuration, and job workers.

- **Sync and async** — `CamundaClient` (synchronous) and `CamundaAsyncClient` (async/await)
- **Strict typing** — ty + pyright compatible with PEP 561 `py.typed` marker
- **Zero-config** — reads `CAMUNDA_*` environment variables (12-factor style)
- **Job workers** — long-poll workers with thread, process, or async execution strategies
- **OAuth & Basic auth** — pluggable authentication with automatic token management
- **Pluggable logging** — inject your own logger (stdlib `logging`, loguru, or custom)

## Installing the SDK to your project

### Requirements

- Python 3.10 or later

### Stable release (recommended for production)

The stable version tracks the latest supported Camunda server release. The first stable release will be **8.9.0**.

```bash
pip install camunda-orchestration-sdk
```

### Pre-release / dev channel

Pre-release versions (e.g. `8.9.0.dev2`) are published from the `main` branch and contain the latest changes targeting the next server minor version. Use these to preview upcoming features or validate your integration ahead of a stable release.

```bash
# pip
pip install --pre camunda-orchestration-sdk

# pin to a specific pre-release
pip install camunda-orchestration-sdk==8.9.0.dev2
```

In a `requirements.txt`:

```text
camunda-orchestration-sdk>=8.9.0.dev1
```

> **Note:** Pre-release versions may contain breaking changes between builds. Pin to a specific version if you need reproducible builds.

### Versioning

This SDK has a different release cadence from the Camunda server. Features and fixes land in the SDK during a server release. 

The major version of the SDK signals a 1:1 type coherence with the server API for a Camunda minor release. 

SDK version `n.y.z` -> server version `8.n`, so the type surface of SDK version 9.y.z matches the API surface of Camunda 8.9.

Using a later SDK version, for example: SDK version 10.y.z with Camunda 8.9, means that the SDK contains additive surfaces that are not guaranteed at runtime, and the compiler cannot warn of unsupported operations. 

Using an earlier SDK version, for example: SDK version 9.y.z with Camunda 8.10, results in slightly degraded compiler reasoning: exhaustiveness checks cannot be guaranteed by the compiler for any extended surfaces (principally, enums with added members). 

In the vast majority of use-cases, this will not be an issue; but you should be aware that using the matching SDK major version for the server minor version provides the strongest compiler guarantees about runtime reliability. 

**Recommended approach**:

- Check the [CHANGELOG](https://github.com/camunda/orchestration-cluster-api-python/releases).
- As a sanity check during server version upgrade, rebuild applications with the matching SDK major version to identify any affected runtime surfaces.

## Using the SDK

The SDK provides two clients with identical API surfaces:

- **`CamundaClient`** — synchronous. Every method blocks until the response arrives. Use this in scripts, CLI tools, Django views, Flask handlers, or anywhere you don't have an async event loop.
- **`CamundaAsyncClient`** — asynchronous (`async`/`await`). Every method is a coroutine. Use this in FastAPI, aiohttp, or any `asyncio`-based application. **Job workers require `CamundaAsyncClient`** because they use `asyncio` for long-polling and concurrent job execution.

Both clients share the same method names and parameters — the only difference is calling convention:

<!-- snippet-source: examples/readme.py | regions: ReadmeSyncClient -->
```python
# Sync
from camunda_orchestration_sdk import CamundaClient

with CamundaClient() as client:
    topology = client.get_topology()
```

<!-- snippet-source: examples/readme.py | regions: ReadmeAsyncClient -->
```python
# Async
import asyncio

from camunda_orchestration_sdk import CamundaAsyncClient

async def main() -> None:
    async with CamundaAsyncClient() as client:
        topology = await client.get_topology()

asyncio.run(main())
```

> **Which one should I use?** If your application already uses `asyncio` (FastAPI, aiohttp, etc.) or you need job workers, use `CamundaAsyncClient`. Otherwise, `CamundaClient` is simpler and works everywhere.


## Semantic Types

The SDK uses distinct types for identifiers like `ProcessDefinitionKey`, `ProcessInstanceKey`, `JobKey`, `TenantId`, etc., defined in `camunda_orchestration_sdk.semantic_types` and re-exported from the top-level package. These types inherit from `str`, so they serialize transparently to/from JSON and are compatible with any code expecting a string.

### Why they exist

Camunda's API has many operations that accept string keys — process definition keys, process instance keys, incident keys, job keys, and so on. Without semantic types, it is easy to accidentally pass a process instance key where a process definition key is expected, or mix up a job key with an incident key. The type checker cannot help you if everything is `str`.

Semantic types make these identifiers **distinct at the type level**. Pyright (and other type checkers) will flag an error if you pass a `ProcessInstanceKey` where a `ProcessDefinitionKey` is expected, catching bugs before runtime.

### How to use them

Treat semantic types as **opaque identifiers** — receive them from API responses and pass them to subsequent API calls without inspecting or transforming the underlying value:

<!-- snippet-source: examples/readme.py | regions: ReadmeSemanticTypes -->
```python
from camunda_orchestration_sdk import CamundaClient, ProcessCreationByKey

client = CamundaClient()

# Deploy → the response already carries typed keys
deployment = client.deploy_resources_from_files(["process.bpmn"])
process_key = deployment.processes[0].process_definition_key  # ProcessDefinitionKey

# Pass it directly to another call — no conversion needed
result = client.create_process_instance(
    data=ProcessCreationByKey(process_definition_key=process_key)
)

# The result also carries typed keys
instance_key = result.process_instance_key  # ProcessInstanceKey
client.cancel_process_instance(process_instance_key=instance_key)
```

### Serialising in and out of the type system

Semantic types inherit from `str` and validate on construction, so they work transparently:

<!-- snippet-exempt: uses hypothetical db.save/db.load pseudo-code -->
```python
from camunda_orchestration_sdk import ProcessDefinitionKey, ProcessInstanceKey

# --- Serialising out (to storage / JSON / message queue) ---
# A semantic type IS a str, so it works directly with any str API:
process_key: ProcessDefinitionKey = deployment.processes[0].process_definition_key
db.save("process_key", process_key)   # stores the raw string
json.dumps({"key": process_key})      # "2251799813685249"

# --- Deserialising in (from storage / external input) ---
# Wrap the raw string with the type constructor (validates automatically):
raw = db.load("process_key")           # returns a plain str
typed_key = ProcessDefinitionKey(raw)  # validates and wraps the value

result = client.create_process_instance(
    data=ProcessCreationByKey(process_definition_key=typed_key)
)
```

The available semantic types include: `ProcessDefinitionKey`, `ProcessDefinitionId`, `ProcessInstanceKey`, `JobKey`, `IncidentKey`, `DecisionDefinitionKey`, `DecisionDefinitionId`, `DeploymentKey`, `UserTaskKey`, `MessageKey`, `SignalKey`, `TenantId`, `ElementId`, `FormKey`, and others. All are importable from `camunda_orchestration_sdk` or `camunda_orchestration_sdk.semantic_types`.

## Migrating from v9 to v10

v10 tracks Camunda 8.10. Identifier arguments moved from plain `str` to **semantic types**, `get_resource_content` now returns an object instead of a `str`, and 26 model classes were renamed (the old names still work, with a deprecation warning). No client method or model class was removed.

**→ See [MIGRATION.md](https://github.com/camunda/orchestration-cluster-api-python/blob/main/MIGRATION.md) for the full guide**, including the complete list of affected methods.

The common case is wrapping an identifier at the boundary:

<!-- snippet-source: examples/readme.py | regions: V9ToV10Migration -->
```python
from camunda_orchestration_sdk import CamundaClient, GroupId, RoleId

with CamundaClient() as client:
    # v9 — plain strings were accepted:
    # client.assign_role_to_group(role_id="developer", group_id="engineering")

    # v10 — wrap with the branded type constructor at the boundary
    client.assign_role_to_group(
        role_id=RoleId("developer"),
        group_id=GroupId("engineering"),
    )
```

The brand constructors are subclasses of `str`, so the wrapped values remain valid where a `str` is expected (f-strings, logging, JSON serialisation). The wrap exists to enforce the upstream pattern and length constraints once, at the boundary, so a malformed identifier fails fast with `ValueError` instead of producing an HTTP 400 from the cluster.

See [`semantic_types.py`](https://github.com/camunda/orchestration-cluster-api-python/blob/main/generated/camunda_orchestration_sdk/semantic_types.py) for the canonical list of brands and their constraints.

## Quick start (Zero-config – recommended)

Keep configuration out of application code. Let the client read `CAMUNDA_*` variables from the environment (12-factor style). This makes secret rotation, environment promotion (dev → staging → prod), and operational tooling (vaults / secret managers) safer and simpler.

If no configuration is present, the SDK defaults to a local Camunda 8 Run-style endpoint at `http://localhost:8080/v2`.

<!-- snippet-source: examples/readme.py | regions: ReadmeZeroConfig -->
```python
from camunda_orchestration_sdk import CamundaAsyncClient, CamundaClient

# Zero-config construction: reads CAMUNDA_* from the environment
client = CamundaClient()
async_client = CamundaAsyncClient()
```

Typical `.env` (example):

```bash
CAMUNDA_REST_ADDRESS=https://cluster.example/v2
CAMUNDA_AUTH_STRATEGY=OAUTH
CAMUNDA_CLIENT_ID=***
CAMUNDA_CLIENT_SECRET=***
```

#### Loading configuration from a `.env` file (`CAMUNDA_LOAD_ENVFILE`)

The SDK can optionally load configuration values from a dotenv file.

- Set `CAMUNDA_LOAD_ENVFILE=true` (or `1` / `yes`) to load `.env` from the current working directory.
- Set `CAMUNDA_LOAD_ENVFILE=/path/to/file.env` to load from an explicit path.
- If the file does not exist, it is silently ignored.
- Precedence is: `.env` < environment variables < explicit `configuration={...}` passed to the client.
- The resolver reads dotenv values without mutating `os.environ`.

Example `.env`:

```bash
CAMUNDA_REST_ADDRESS=http://localhost:8080/v2
CAMUNDA_CLIENT_ID=your-client-id
CAMUNDA_CLIENT_SECRET=your-client-secret
```

Enable loading from the current directory:

```bash
export CAMUNDA_LOAD_ENVFILE=true
python your_script.py
```

Or enable loading from a specific file:

```bash
export CAMUNDA_LOAD_ENVFILE=~/camunda/dev.env
python your_script.py
```

You can also enable it via the explicit configuration dict:

<!-- snippet-source: examples/readme.py | regions: ReadmeEnvFileLoading -->
```python
from camunda_orchestration_sdk import CamundaClient

client = CamundaClient(configuration={"CAMUNDA_LOAD_ENVFILE": "true"})
```

## Programmatic configuration (use sparingly)

Only use `configuration={...}` when you must supply or mutate configuration dynamically (e.g. tests, multi-tenant routing, or ephemeral preview environments). Keys mirror their `CAMUNDA_*` environment names.

<!-- snippet-source: examples/readme.py | regions: ReadmeProgrammaticConfig -->
```python
from camunda_orchestration_sdk import CamundaClient

client = CamundaClient(
    configuration={
        "CAMUNDA_REST_ADDRESS": "http://localhost:8080/v2",
        "CAMUNDA_AUTH_STRATEGY": "NONE",
    }
)
```

## Authentication

The SDK supports four authentication strategies, controlled by `CAMUNDA_AUTH_STRATEGY`:

| Strategy | When to use |
|----------|------------|
| `NONE`   | Local development with unauthenticated Camunda (default) |
| `OAUTH`  | Camunda SaaS or any OAuth 2.0 Client Credentials endpoint |
| `BASIC`  | Self-Managed Camunda with Basic auth (username/password) |
| `BEARER` | A static bearer token, e.g. a remote Nano server (>= 0.16.0) |

### Auto-detection

If you omit `CAMUNDA_AUTH_STRATEGY`, the SDK infers it from the credentials you provide:

- Only `CAMUNDA_CLIENT_ID` + `CAMUNDA_CLIENT_SECRET` → **OAUTH**
- Only `CAMUNDA_BASIC_AUTH_USERNAME` + `CAMUNDA_BASIC_AUTH_PASSWORD` → **BASIC**
- Only `CAMUNDA_BEARER_TOKEN` → **BEARER** (OAuth and Basic credentials take precedence)
- No credentials → **NONE**
- Both OAuth and Basic credentials present → **error** (set `CAMUNDA_AUTH_STRATEGY` explicitly)

### OAuth 2.0

```bash
CAMUNDA_REST_ADDRESS=https://cluster.example/v2
CAMUNDA_AUTH_STRATEGY=OAUTH
CAMUNDA_CLIENT_ID=your-client-id
CAMUNDA_CLIENT_SECRET=your-client-secret
# Optional:
# CAMUNDA_OAUTH_URL=https://login.cloud.camunda.io/oauth/token
# CAMUNDA_TOKEN_AUDIENCE=zeebe.camunda.io
```

### Basic authentication

```bash
CAMUNDA_REST_ADDRESS=http://localhost:8080/v2
CAMUNDA_AUTH_STRATEGY=BASIC
CAMUNDA_BASIC_AUTH_USERNAME=your-username
CAMUNDA_BASIC_AUTH_PASSWORD=your-password
```

Or programmatically:

<!-- snippet-source: examples/readme.py | regions: ReadmeBasicAuth -->
```python
from camunda_orchestration_sdk import CamundaClient

client = CamundaClient(
    configuration={
        "CAMUNDA_REST_ADDRESS": "http://localhost:8080/v2",
        "CAMUNDA_AUTH_STRATEGY": "BASIC",
        "CAMUNDA_BASIC_AUTH_USERNAME": "your-username",
        "CAMUNDA_BASIC_AUTH_PASSWORD": "your-password",
    }
)
```

### Static bearer token (connecting to a remote Nano >= 0.16.0)

With `BEARER`, every request carries `Authorization: Bearer <token>`. The token is sent as-is and never refreshed. `CAMUNDA_BEARER_TOKEN` is a secret: it is hidden from the configuration's `repr`/`str` and from resolver validation errors, but `model_dump()` / `model_dump_json()` still return it in plaintext, so never log serialized configuration. Choosing `BEARER` without a token fails at client construction.

Nano 0.16.0 and later listen on loopback only. To accept remote clients, the server needs both an explicit non-loopback bind (`NANOBPM_LISTEN` or `--listen-all`) and an API token of at least 32 characters in `NANOBPM_API_TOKEN`, which it then requires from every non-loopback client. On the Nano server host:

```bash
export NANOBPM_API_TOKEN=$(openssl rand -hex 32)   # keep this value; the SDK needs it
export NANOBPM_LISTEN=0.0.0.0                      # IP only, no port; or start Nano with --listen-all
```

and give the same token to the SDK:

```bash
CAMUNDA_REST_ADDRESS=http://nano.example:8080/v2
CAMUNDA_AUTH_STRATEGY=BEARER
CAMUNDA_BEARER_TOKEN=<the same 64-character token>
```

Or programmatically:

<!-- snippet-source: examples/readme.py | regions: ReadmeBearerAuth -->
```python
import os

from camunda_orchestration_sdk import CamundaClient

client = CamundaClient(
    configuration={
        "CAMUNDA_REST_ADDRESS": "http://nano.example:8080/v2",
        "CAMUNDA_AUTH_STRATEGY": "BEARER",
        "CAMUNDA_BEARER_TOKEN": os.environ["NANOBPM_API_TOKEN"],
    }
)
```

## Self-signed TLS / mTLS

The SDK supports custom TLS certificates via environment variables. This is useful for:

- **Self-signed server certificates** — trust a CA that signed your server's certificate, without presenting a client identity.
- **Mutual TLS (mTLS)** — present a client certificate and key to prove the client's identity.
- **Both** — trust a custom CA _and_ present client credentials.

### Trusting a self-signed server certificate

Set only the CA certificate to trust the server's self-signed certificate:

```bash
# Path to PEM file:
CAMUNDA_MTLS_CA_PATH=/path/to/ca.pem

# Or inline PEM:
CAMUNDA_MTLS_CA="-----BEGIN CERTIFICATE-----\n..."
```

### Mutual TLS (client certificate)

To present a client certificate for mutual TLS, provide both the certificate and private key:

```bash
CAMUNDA_MTLS_CERT_PATH=/path/to/client.crt
CAMUNDA_MTLS_KEY_PATH=/path/to/client.key

# Optional — passphrase if the key is encrypted:
# CAMUNDA_MTLS_KEY_PASSPHRASE=secret
```

### Full mTLS with custom CA

Combine a custom CA with client credentials:

```bash
CAMUNDA_MTLS_CA_PATH=/path/to/ca.pem
CAMUNDA_MTLS_CERT_PATH=/path/to/client.crt
CAMUNDA_MTLS_KEY_PATH=/path/to/client.key
```

Inline PEM values (`CAMUNDA_MTLS_CERT`, `CAMUNDA_MTLS_KEY`, `CAMUNDA_MTLS_CA`) take precedence over their `_PATH` counterparts.

No code changes are needed — the SDK picks up TLS configuration from environment variables automatically:

<!-- snippet-exempt: trivial env-var usage illustration -->
```python
from camunda_orchestration_sdk import CamundaClient

client = CamundaClient()  # TLS configured from env vars
```

### Post-quantum TLS

The SDK does not pin TLS versions, key-exchange groups, curves or cipher suites. It uses Python's `ssl` module (through httpx), which uses the OpenSSL library your Python interpreter is linked against. Whether a connection can use the post-quantum hybrid key exchange **X25519MLKEM768** therefore depends on that OpenSSL build, not on the Python or SDK version:

- **OpenSSL 3.5 or later**: offers X25519MLKEM768 by default. The hybrid is used when the server supports it too.
- **OpenSSL older than 3.5, or LibreSSL**: classical key exchange only.

Check the OpenSSL your interpreter uses:

```bash
python -c "import ssl; print(ssl.OPENSSL_VERSION)"
```

Some Python builds bundle their own OpenSSL (for example python.org installers); others use the operating system's. If the reported version is below 3.5, use a Python build or base image linked against OpenSSL 3.5+.

If you pass your own `httpx` client, transport or `ssl.SSLContext`, or call `set_ciphers()` / `set_ecdh_curve()` / set `minimum_version` / `maximum_version`, you can restrict or disable the post-quantum key exchange. Leave the defaults alone to keep it.

When the linked OpenSSL is older than 3.5 (or is LibreSSL), the client logs a one-time debug message saying that only classical key exchange is available.

### Key strength for mTLS and private CAs (CNSA 1.0)

For client keys and private CAs, use **ECDSA P-384** or **RSA-3072 or larger** (CNSA 1.0). Google Chrome stops trusting TLS chains that contain an ECDSA P-256 CA key from 2027-03-15, so treat P-256 as a legacy choice for new material.

- If the configured `CAMUNDA_MTLS_*` certificates use an EC P-256 key or an RSA key shorter than 3072 bits, the client logs **one warning** naming the key type. The material is still used; nothing is rejected.
- The SDK does not restrict server certificate chains: it keeps connecting to every Camunda 8 cluster (SaaS and Self-Managed), including chains with P-256 keys.
- The SDK deliberately does not pin TLS groups, ciphers or versions, so the hybrid post-quantum key exchange X25519MLKEM768 is negotiated when both sides support it.

### Disabling certificate verification

Passing `verify_ssl=False` disables all certificate checks. The client honours it but logs a warning, because the connection can then be intercepted. To trust a private or self-signed CA, set `CAMUNDA_MTLS_CA` / `CAMUNDA_MTLS_CA_PATH` instead.

## Deploying Resources

Deploy BPMN, DMN, or Form files from disk:

<!-- snippet-source: examples/readme.py | regions: ReadmeDeployResources -->
```python
from camunda_orchestration_sdk import CamundaClient

with CamundaClient() as client:
    result = client.deploy_resources_from_files(["process.bpmn", "decision.dmn"])

    print(f"Deployment key: {result.deployment_key}")
    for process in result.processes:
        print(f"  Process: {process.process_definition_id} (key: {process.process_definition_key})")
```

## Creating a Process Instance

The recommended pattern is to obtain keys from a prior API response (e.g. a deployment) and pass them directly — no manual lifting needed:

<!-- snippet-source: examples/readme.py | regions: ReadmeCreateProcessInstance -->
```python
from camunda_orchestration_sdk import CamundaClient, ProcessCreationByKey

with CamundaClient() as client:
    # Deploy and capture the typed key
    deployment = client.deploy_resources_from_files(["process.bpmn"])
    process_key = deployment.processes[0].process_definition_key

    # Use it directly — the type flows through without conversion
    result = client.create_process_instance(
        data=ProcessCreationByKey(process_definition_key=process_key)
    )
    print(f"Process instance key: {result.process_instance_key}")
```

If you need to restore a key from external storage (database, message queue, config file), use the semantic type constructor. Validation runs automatically:

<!-- snippet-source: examples/readme.py | regions: ReadmeCreateFromStorage -->
```python
from camunda_orchestration_sdk import CamundaClient, ProcessCreationByKey, ProcessDefinitionKey

with CamundaClient() as client:
    stored_key = "2251799813685249"  # from a DB row or config
    result = client.create_process_instance(
        data=ProcessCreationByKey(process_definition_key=ProcessDefinitionKey(stored_key))
    )
    print(f"Process instance key: {result.process_instance_key}")
```

**Migrating from pre-release versions:** Early pre-release builds exported `lift_*` helper functions (e.g., `lift_process_definition_key`). These have been removed — use the type constructor directly instead: `ProcessDefinitionKey(value)`. The constructor performs the same validation and is the single API surface for semantic types.

## Searching Variables

`search_variables` returns a list of items, each with a name and a JSON-encoded value. Call `to_variable_dict()` on the result to get a `dict[str, Any]` of variable name to decoded value. It works the same on `CamundaClient` and `CamundaAsyncClient`:

<!-- snippet-source: examples/readme.py | regions: ReadmeVariableDict -->
```python
from camunda_orchestration_sdk import (
    CamundaClient,
    VariableSearchQuery,
    VariableSearchQueryFilter,
)

with CamundaClient() as client:
    result = client.search_variables(
        data=VariableSearchQuery(
            filter_=VariableSearchQueryFilter(
                process_instance_key=process_instance_key,
                # Process-level variables only: their scope is the process instance.
                scope_key=process_instance_key,
            )
        ),
        # Long values are truncated by default; request them in full.
        truncate_values=False,
    )

    variables = result.to_variable_dict()
    print(variables.get("orderId"))
```

The dictionary covers only the page of results that was returned, not every match of the search. It raises an error rather than return a wrong or partial value (import these from `camunda_orchestration_sdk.runtime`):

| Error | Cause | What to do |
| --- | --- | --- |
| `VariableScopeCollisionError` | The page has the same variable name in more than one scope | Set `scope_key` in the search filter |
| `VariableTruncatedError` | The server truncated the value | Pass `truncate_values=False` to the search |
| `VariableDeserializationError` | The value is not valid JSON | Read the raw value from `result.items` |

For typed access, use `search_variables_as_dto`. You give it a Pydantic model; it fetches only the variables the model declares, across all pages, and `.validate()` returns an instance of the model.

## Job Workers

Job workers long-poll for available jobs, execute a callback, and automatically complete or fail the job based on the return value. Workers are available on `CamundaAsyncClient`.

Handlers receive a context object that includes a `client` reference, so your handler can make API calls during job execution. The context type depends on the execution strategy:

- **Async handlers** → `ConnectedJobContext` with `client: CamundaAsyncClient` (use `await`)
- **Thread handlers** → `SyncJobContext` with `client: CamundaClient` (call directly)
- **Process handlers** → plain `JobContext` (no client — cannot be pickled across process boundaries)

<!-- snippet-source: examples/readme.py | regions: ReadmeJobWorker -->
```python
import asyncio

from camunda_orchestration_sdk import CamundaAsyncClient, ConnectedJobContext, WorkerConfig

async def handle_job(job_context: ConnectedJobContext) -> dict[str, object]:
    variables = job_context.variables.to_dict()
    job_context.log.info(f"Processing job {job_context.job_key}: {variables}")
    return {"result": "processed"}

async def main() -> None:
    async with CamundaAsyncClient() as client:
        config = WorkerConfig(
            job_type="my-service-task",
            job_timeout_milliseconds=30_000,
        )
        client.create_job_worker(config=config, callback=handle_job)

        # Keep workers running until cancelled
        await client.run_workers()

asyncio.run(main())
```

### Job Variables Are Untrusted Input

`job.variables` reaches your handler from the server, but its content is set by whoever started or advanced the process instance — an API caller, another worker, or a message payload. Treat it as untrusted input.

`job.custom_headers` has a different origin: it is defined in the BPMN model at modelling time, so it is trustworthy exactly as far as your control over who may deploy a process definition to the cluster. Everything below about what the SDK does and does not check applies to both.

What the SDK does:

- **Deserialisation is JSON-only.** Variables and custom headers are parsed with `json` into plain `dict`, `list`, `str`, `int`, `float`, `bool` and `None` values. No class is ever instantiated from the payload, so nothing a variable contains can decide what code runs. `job.variables.to_dict()` returns those plain values.
- **Each job gets its own context.** Variables are not shared or mutated across concurrently running jobs.

What the SDK does **not** do:

- **No size limit.** The SDK does not bound the size of a variable payload. Name the variables your handler needs with `WorkerConfig.fetch_variables`; that is the supported way to bound what a worker receives.
- **No depth limit.** Nesting is bounded only by CPython's own recursion limit during parsing. A handler that walks a variable recursively should bound its own recursion rather than assume the payload is shallow.
- **No content validation.** A variable's value is whatever was written to it; the SDK does not check it against a schema. Validate it in your handler — `MyModel.model_validate(job.variables.to_dict())` is the shortest route. (`search_variables_as_dto` is a different tool: it derives a query from a model's fields to bound what a *search* fetches, and returns a `VariableMap` whose values are unvalidated until you call `.validate()`.)

A separate question, what crosses the process pool's pickle boundary, is covered under [Execution Strategies](#execution-strategies).

### Using the Client in a Job Handler

Because `ConnectedJobContext` and `SyncJobContext` include a `client` reference, your handler can make API calls during job execution — for example, publishing a message to trigger another part of the process.

**Async handlers** (`execution_strategy="async"`) — `await` the client method directly:

<!-- snippet-source: examples/readme.py | regions: ReadmeAsyncHandler -->
```python
from camunda_orchestration_sdk import ConnectedJobContext, MessagePublicationRequest, MessagePublicationRequestVariables

async def handle_order(job: ConnectedJobContext) -> dict[str, object]:
    variables = job.variables.to_dict()
    order_id = variables["orderId"]

    await job.client.publish_message(
        data=MessagePublicationRequest(
            name="order-processed",
            correlation_key=order_id,
            time_to_live=60000,
            variables=MessagePublicationRequestVariables.from_dict({"orderId": order_id, "status": "completed"}),
        )
    )

    job.log.info(f"Published order-processed message for order {order_id}")
    return {"status": "done"}
```

**Sync (thread) handlers** (`execution_strategy="thread"`) — `job.client` is a sync `CamundaClient`, so call methods directly:

<!-- snippet-source: examples/readme.py | regions: ReadmeSyncHandler -->
```python
from camunda_orchestration_sdk import MessagePublicationRequest, MessagePublicationRequestVariables, SyncJobContext

def handle_order(job: SyncJobContext) -> dict[str, object]:
    variables = job.variables.to_dict()
    order_id = variables["orderId"]

    job.client.publish_message(
        data=MessagePublicationRequest(
            name="order-processed",
            correlation_key=order_id,
            time_to_live=60000,
            variables=MessagePublicationRequestVariables.from_dict({"orderId": order_id, "status": "completed"}),
        )
    )

    job.log.info(f"Published order-processed message for order {order_id}")
    return {"status": "done"}
```

> **Note:** The SDK automatically provides the right client type for each strategy — async handlers get `CamundaAsyncClient` (use `await`), thread handlers get `CamundaClient` (call directly). You don't need to create or manage these clients yourself.

#### Completing, failing or throwing an error from the handler

> **Behaviour change:** a handler may finish its own job itself through `job.client` (`complete_job`, `fail_job` or `throw_job_error` for `job.job_key`). The worker records every such terminal command in a per-activation command ledger, as soon as it is sent. Before sending any automatic command, the worker checks that ledger. If the handler has already sent a terminal command for this job, whether it succeeded or its outcome is unknown (still in flight, cancelled, or failed), the worker:
>
> - does **not** send its automatic `complete_job` when the handler returns normally, and
> - does **not** send an automatic `fail_job` when the handler then raises.
>
> The skipped command is logged at debug level. So a handler that calls `fail_job` and then returns sends exactly one command (the fail), and so does a handler that calls `complete_job` itself. Commands for other jobs do not affect the current job.

### Job Logger

Each `JobContext` exposes a `log` property — a scoped logger automatically bound with the job's context (job type, worker name, and job key). Use it inside your handler for structured, per-job log output:

<!-- snippet-source: examples/readme.py | regions: ReadmeJobLogger -->
```python
async def handler(job: ConnectedJobContext) -> dict[str, object]:
    job.log.info(f"Starting work on {job.job_key}")
    # ... do work ...
    job.log.debug("Work completed successfully")
    return {"done": True}
```

The job logger inherits the SDK's logger configuration (loguru by default, or whatever you passed via `logger=`). If you injected a custom logger into the client, job handlers will use a child of that same logger.

> **Note:** When using the `"process"` execution strategy, the job logger silently degrades to a no-op (`NullLogger`) because loggers cannot be pickled across process boundaries. The worker's main-process logger still records all job lifecycle events (activation, completion, failure, errors). If you need per-job logging from a process-isolated handler, configure a logger inside the handler itself.

### Execution Strategies

Job workers support multiple execution strategies to match your workload type. Pass `execution_strategy` as a keyword argument to `create_job_worker`, or let the SDK auto-detect.

| Strategy | How it runs your handler | Context type | Best for |
|----------|--------------------------|--------------|----------|
| `"auto"` (default) | Auto-detects: `"async"` for `async def` handlers, `"thread"` for sync handlers | `ConnectedJobContext` or `SyncJobContext` | Most use cases — sensible defaults without configuration |
| `"async"` | Runs on the main `asyncio` event loop | `ConnectedJobContext` (async client) | I/O-bound async work (HTTP calls, database queries). Best throughput for handlers that call remote systems over HTTP |
| `"thread"` | Runs in a `ThreadPoolExecutor` | `SyncJobContext` (sync client) | CPU-bound work, blocking I/O (file system, synchronous HTTP libraries) |
| `"process"` | Runs in a `ProcessPoolExecutor` | `JobContext` (no client) | Heavy CPU-bound work that needs to escape the GIL (image processing, ML inference) |

> **Choosing between `"async"` and `"thread"`:** If your job handler makes HTTP calls to remote systems (APIs, databases, microservices), `"async"` delivers the best performance — it can multiplex many concurrent jobs on a single thread without blocking. Use `"thread"` when your handler performs CPU-bound computation or calls synchronous libraries that would block the event loop.

**Auto-detection logic:** If your handler is an `async def`, the strategy defaults to `"async"`. If it's a regular `def`, the strategy defaults to `"thread"`. You can override this explicitly:

<!-- snippet-source: examples/readme.py | regions: ReadmeExecutionStrategies -->
```python
from camunda_orchestration_sdk import SyncJobContext, JobContext

# Force thread pool for a sync handler (receives SyncJobContext)
def io_handler(job: SyncJobContext) -> dict[str, object]:
    return {"done": True}

client.create_job_worker(
    config=WorkerConfig(job_type="io-bound-task", job_timeout_milliseconds=30_000),
    callback=io_handler,
    execution_strategy="thread",
)

# Force process pool for CPU-heavy work (receives plain JobContext)
def cpu_handler(job: JobContext) -> dict[str, object]:
    return {"computed": True}

client.create_job_worker(
    config=WorkerConfig(job_type="image-processing", job_timeout_milliseconds=120_000),
    callback=cpu_handler,
    execution_strategy="process",
)
```

**Process strategy caveats:** The `"process"` strategy serialises (pickles) your handler and its context to send them to a worker process. Because the SDK client cannot be pickled, handlers running under this strategy receive a plain `JobContext` (without a `client` attribute) instead of `ConnectedJobContext`/`SyncJobContext`. This means:

- Your handler function and its closure must be picklable (top-level functions work; lambdas and closures over unpicklable objects do not).
- Your handler must accept `JobContext`, not `ConnectedJobContext` or `SyncJobContext` — the type checker enforces this via overloaded signatures on `create_job_worker`.
- `job.log` degrades to a silent no-op logger in the child process (see [Job Logger](#job-logger)).
- There is additional overhead per job from serialisation and inter-process communication.

**Process strategy trust model:** Pickle is used across the process boundary, and nowhere else in the SDK. Both ends are processes the worker starts itself, connected only by the private queues of the `ProcessPoolExecutor`.

- *Worker to child process:* your handler and the `JobContext`. The context is built from the server's activated-job JSON, which is parsed with `json`; job variables and custom headers stay plain `dict`/`list`/`str`/`int`/`float`/`bool`/`None` values and are never deserialised into arbitrary classes. The rest of the context is SDK models, enums and semantic-type strings (such as `JobKey`).
- *Child process to worker:* your handler's result. **Your handler's return value is pickled in the child process and unpickled in the worker's parent process**, so your handler and the libraries it uses are inside the trust boundary. Return a `dict` of JSON-compatible values or a `JobCompletionRequest`, not arbitrary objects.
- Bytes from the server, the OAuth token cache (JSON), configuration files or any other source outside the worker's own process pool are never unpickled.

The SDK's acceptance tests guard these properties (`tests/acceptance/test_process_strategy_trust_model.py` in the SDK repository).

### Worker Configuration

`WorkerConfig` supports:

| Parameter | Default | Description |
|-----------|---------|-------------|
| `job_type` | *(required)* | The BPMN service task type to poll for |
| `job_timeout_milliseconds` | env / *(required)* | How long the worker has to complete the job |
| `request_timeout_milliseconds` | env / `0` | Long-poll request timeout (0 = server default) |
| `max_concurrent_jobs` | env / `10` | Maximum jobs executing concurrently |
| `fetch_variables` | `None` | List of variable names to fetch (None = all) |
| `worker_name` | env / `"camunda-python-sdk-worker"` | Identifier for this worker in Camunda |
| `with_lease` | `False` | Activate jobs with a lease; the worker then sends each job's lease token on complete, fail and throw-error |
| `job_command_retry_unfenced_fail_and_error` | env / `"off"` | `"off"` or `"within-lease"`. See [Job Command Retries](#job-command-retries) |
| `job_command_retry_lease_margin_ms` | env / `2000` | With `within-lease`, unfenced fail / throw-error retries after an unknown outcome stop at the job deadline minus this margin |
| `tenant_ids` | `None` | Tenants to activate jobs for. See [Worker Tenants](#worker-tenants) |
| `tenant_filter` | `None` | `"PROVIDED"` or `"ASSIGNED"` (all tenants assigned to the worker's credentials). `None` leaves it to the server, which uses `PROVIDED`. See [Worker Tenants](#worker-tenants) |

The following are keyword-only arguments on `create_job_worker`, not part of `WorkerConfig`:

| Parameter | Default | Description |
|-----------|---------|-------------|
| `execution_strategy` | `"auto"` | `"auto"`, `"async"`, `"thread"`, or `"process"`. Controls how the handler is invoked and which context type it receives. |
| `startup_jitter_max_seconds` | env / `0` | Maximum random delay (in seconds) before the worker starts polling. When multiple application instances restart simultaneously, this spreads out initial activation requests to avoid saturating the server. A value of `0` (the default) means no delay. |

#### Heritable Worker Defaults

Worker configuration fields marked "env" in the table above can be set globally via environment variables or the client constructor. Individual `WorkerConfig` values take precedence.

| Environment variable | Maps to |
|---|---|
| `CAMUNDA_WORKER_TIMEOUT` | `job_timeout_milliseconds` |
| `CAMUNDA_WORKER_MAX_CONCURRENT_JOBS` | `max_concurrent_jobs` |
| `CAMUNDA_WORKER_REQUEST_TIMEOUT` | `request_timeout_milliseconds` |
| `CAMUNDA_WORKER_NAME` | `worker_name` |
| `CAMUNDA_WORKER_STARTUP_JITTER_MAX_SECONDS` | `startup_jitter_max_seconds` |
| `CAMUNDA_JOB_COMMAND_RETRY_UNFENCED` | `job_command_retry_unfenced_fail_and_error` |
| `CAMUNDA_JOB_COMMAND_RETRY_LEASE_MARGIN_MS` | `job_command_retry_lease_margin_ms` |

**Precedence:** explicit `WorkerConfig` value > environment variable / client constructor > hardcoded default.

Example — set defaults via environment variables:

```bash
export CAMUNDA_WORKER_TIMEOUT=30000
export CAMUNDA_WORKER_MAX_CONCURRENT_JOBS=32
```

<!-- snippet-source: examples/readme.py | regions: ReadmeWorkerDefaultsEnv -->
```python
# No need to set job_timeout_milliseconds on every worker — inherited from env
client.create_job_worker(
    config=WorkerConfig(job_type="payment-service"),
    callback=handle_payment,
)
client.create_job_worker(
    config=WorkerConfig(job_type="notification-service"),
    callback=handle_notification,
)
```

Example — set defaults via client constructor:

<!-- snippet-source: examples/readme.py | regions: ReadmeWorkerDefaultsClient -->
```python
client = CamundaAsyncClient(configuration={
    "CAMUNDA_WORKER_TIMEOUT": "30000",
    "CAMUNDA_WORKER_MAX_CONCURRENT_JOBS": "16",
    "CAMUNDA_WORKER_NAME": "my-app",
})

# Both workers inherit timeout, concurrency, and name
client.create_job_worker(
    config=WorkerConfig(job_type="payment-service"),
    callback=handle_payment,
)
client.create_job_worker(
    config=WorkerConfig(job_type="shipping-service"),
    callback=handle_shipping,
)
```

#### Worker Tenants

By default, every worker activates jobs for the client's tenants: `CAMUNDA_TENANT_IDS`, else `CAMUNDA_TENANT_ID`, else `<default>`. Set `tenant_ids` to replace that default for one worker, so that workers on the same client can serve different tenants:

<!-- snippet-source: examples/readme.py | regions: ReadmeWorkerTenants -->
```python
client.create_job_worker(
    config=WorkerConfig(
        job_type="payment-service",
        job_timeout_milliseconds=30_000,
        tenant_ids=["tenant-a"],
    ),
    callback=handle_payment,
)
client.create_job_worker(
    config=WorkerConfig(
        job_type="payment-service",
        job_timeout_milliseconds=30_000,
        tenant_ids=["tenant-b", "tenant-c"],
    ),
    callback=handle_payment,
)
```

An empty list means the same as `None`: the worker uses the client's tenants. It does not mean "no tenants" or "all tenants".

To activate jobs for every tenant assigned to the client's credentials, set `tenant_filter="ASSIGNED"` (Camunda 8.9 or later). The SDK then does not send the client's default tenants, and the server ignores `tenant_ids`:

<!-- snippet-source: examples/readme.py | regions: ReadmeWorkerAssignedTenants -->
```python
client.create_job_worker(
    config=WorkerConfig(
        job_type="payment-service",
        job_timeout_milliseconds=30_000,
        tenant_filter="ASSIGNED",
    ),
    callback=handle_payment,
)
```

### Job Command Retries

The worker sends a job command (complete, fail or throw error) after your handler returns or raises. If that command fails, the worker classifies the error:

- **not applied** — 429, 503, or a connection refused / DNS failure before the request was sent;
- **unknown outcome** — 500, 502, 504, a timeout, or a connection reset after the request was sent: the command may have been applied;
- **not found** — 404.

Whether it retries depends on whether the command is **fenced by a job lease token** (jobs activated with `with_lease=True` carry one, and the worker sends it on every command):

| Command | Lease token present | No lease token |
|---|---|---|
| complete | Retry not-applied and unknown | Retry not-applied and unknown |
| fail | Retry not-applied and unknown | Retry not-applied only (default); unknown is governed by the switch below |
| throw error | Retry not-applied and unknown | Same as fail |

Retries use exponential backoff with jitter. A **404 on a retry** means the first attempt landed or the job is gone, and counts as done. A **409 on a retry of a leased command** means the job was re-activated (stale token), and counts as superseded. When **retries are exhausted**, the worker does not send `fail_job` (the engine is unreachable, so it would fail the same way); it logs one warning, and the job times out and is re-activated. An error from the worker's own job command is never turned into `fail_job`; only errors raised by your handler are. The same rule covers commands your handler sends for its own job through `job.client` (`complete_job`, `fail_job`, `throw_job_error`): they are retried the same way, raise a `JobCommandError` (from `camunda_orchestration_sdk.runtime.job_worker`) when they do not succeed, and once one of them has been sent the worker sends no automatic complete or fail for that job, even if the handler then raises.

**The switch** `job_command_retry_unfenced_fail_and_error` (client/env: `CAMUNDA_JOB_COMMAND_RETRY_UNFENCED`) decides what happens to a fail / throw error *without* a lease token after an unknown outcome. `"off"` (the default) never retries it. `"within-lease"` retries it only while this worker can still hold the job: until the job's deadline minus `job_command_retry_lease_margin_ms` (client/env: `CAMUNDA_JOB_COMMAND_RETRY_LEASE_MARGIN_MS`, default 2000). The trade-off: without a token the engine cannot tell this activation from a later one, so a retry that lands after the deadline could fail, or send down the error path, a job another worker has since activated. Before the deadline no other worker can hold *this* activation, but the deadline does not fully protect a successor: if the first attempt was applied and only its response was lost, the engine drops the deadline, and a fail with retries left and no `retry_back_off` (or an error caught by a boundary event that loops back) makes the job activatable at once. A retry can then fail, or send down the error path, that new activation. Use `with_lease=True` (token fencing) if you need that guarantee; with `"within-lease"`, give unfenced fails a `retry_back_off` longer than the remaining retry window. Precedence: `WorkerConfig` value, then client configuration, then environment, then `"off"`.

**Every** job-command retry, with or without a lease token, also stops at the job deadline minus the margin: once the lease has expired no retry is sent, so it cannot reach a later activation. And if a handler sends its own complete / fail / throw error (through `job.client` or a client it captured) and lets an error from it propagate that leaves the command possibly applied (unknown outcome or 404), the worker sends no `fail_job` for that job; a definitely rejected command is an ordinary handler error.

Jobs activated without `with_lease` are unfenced, so the default leaves their fail behaviour unchanged.

**Handlers must be idempotent.** Delivery is at-least-once: a command whose outcome stays unknown leaves the job to time out, and your handler runs again.

### Failing a Job

To explicitly fail a job with a custom error message, retry count, and backoff, raise `JobFailure` in your handler:

<!-- snippet-source: examples/readme.py | regions: ReadmeFailJob -->
```python
from camunda_orchestration_sdk import ConnectedJobContext, JobFailure

async def handle_job(job: ConnectedJobContext) -> dict[str, object]:
    if not job.variables.to_dict().get("required_field"):
        raise JobFailure(
            message="Missing required field",
            retries=2,
            retry_back_off=5000,  # milliseconds
        )
    return {"result": "ok"}
```

| Parameter | Default | Description |
|-----------|---------|-------------|
| `message` | *(required)* | Error message attached to the failure |
| `retries` | `None` | Remaining retries. `None` decrements the current retry count by 1 |
| `retry_back_off` | `0` | Backoff before the next retry, in milliseconds |

If an unhandled exception escapes your handler, the job is automatically failed with the exception message and the retry count decremented by 1.

### Throwing a BPMN Error

To throw a [BPMN error](https://docs.camunda.io/docs/components/modeler/bpmn/error-events/) from a job handler — for example, to trigger an error boundary event — raise `JobError`:

<!-- snippet-source: examples/readme.py | regions: ReadmeBpmnError -->
```python
from camunda_orchestration_sdk import ConnectedJobContext, JobError

async def handle_payment(job: ConnectedJobContext) -> dict[str, object]:
    variables = job.variables.to_dict()
    if variables.get("amount", 0) > 10_000:
        raise JobError(error_code="AMOUNT_TOO_HIGH", message="Payment exceeds limit")
    return {"status": "approved"}
```

| Parameter | Default | Description |
|-----------|---------|-------------|
| `error_code` | *(required)* | The error code that is matched against BPMN error catch events |
| `message` | `""` | An optional error message for logging/diagnostics |
| `variables` | `None` | Variables to set at the error event's scope |

The `error_code` must match the error code defined on a BPMN error catch event in your process model. If no catch event matches, the job becomes an incident.

### Completing with result or business id

Returning a `dict` completes the job with those **variables only**. To set any other completion field — `result` (corrections, ad-hoc sub-process activation) or `business_id` (assigns a business id to the job's root process instance) — return a `JobCompletionRequest`. The worker sends it as-is and only adds the job lease token when the job was activated with a lease.

<!-- snippet-source: examples/readme.py | regions: ReadmeJobCompletionRequest -->
```python
from camunda_orchestration_sdk import BusinessId, ConnectedJobContext
from camunda_orchestration_sdk.models import (
    JobCompletionRequest,
    JobCompletionRequestVariables,
)

async def create_order(job: ConnectedJobContext) -> JobCompletionRequest:
    order_id = "order-42"
    return JobCompletionRequest(
        variables=JobCompletionRequestVariables.from_dict({"orderId": order_id}),
        business_id=BusinessId(order_id),
    )
```

The server rejects the whole completion (the job stays open) when the business id cannot be assigned: the job belongs to a child process instance started by a call activity, the business id is empty, business id uniqueness enforcement is enabled, or the process instance already has a different business id. Assignment is single and irreversible; re-sending the same business id is a no-op. Only artifacts created after the assignment carry the business id.

### Job Corrections (User Task Listeners)

When a job worker handles a [user task listener](https://docs.camunda.io/docs/components/concepts/user-task-listeners/), it can correct task properties (assignee, due date, candidate groups, etc.) as part of the completion. Return a `JobCompletionRequest` with a `result` containing `JobResultCorrections`:

<!-- snippet-source: examples/readme.py | regions: ReadmeJobCorrections -->
```python
from camunda_orchestration_sdk import ConnectedJobContext
from camunda_orchestration_sdk.models import (
    JobCompletionRequest,
    JobResultUserTask,
    JobResultCorrections,
)

async def validate_task(job: ConnectedJobContext) -> JobCompletionRequest:
    return JobCompletionRequest(
        result=JobResultUserTask(
            type_="userTask",
            corrections=JobResultCorrections(
                assignee="corrected-user",
                priority=80,
            ),
        ),
    )
```

To deny a task completion (reject the work), set `denied=True`:

<!-- snippet-source: examples/readme.py | regions: ReadmeJobCorrectionsDenied -->
```python
async def review_task(job: ConnectedJobContext) -> JobCompletionRequest:
    return JobCompletionRequest(
        result=JobResultUserTask(
            type_="userTask",
            denied=True,
            denied_reason="Insufficient documentation",
        ),
    )
```

| Correctable attribute | Type | Clear value |
|---|---|---|
| `assignee` | `str` | Empty string `""` |
| `due_date` | `datetime` | Empty string `""` |
| `follow_up_date` | `datetime` | Empty string `""` |
| `candidate_users` | `list[str]` | Empty list `[]` |
| `candidate_groups` | `list[str]` | Empty list `[]` |
| `priority` | `int` (0–100) | — |

Omitting an attribute or passing `None` preserves the persisted value. This works with all handler types (async, thread, and process).

## Error Handling

The SDK raises typed exceptions for API errors. Each HTTP error status code has a corresponding exception class (e.g. `BadRequestError` for 400, `NotFoundError` for 404). Every exception carries the `operation_id` of the method that raised it:

<!-- snippet-source: examples/readme.py | regions: ReadmeErrorHandling -->
```python
from camunda_orchestration_sdk import CamundaClient, ProcessCreationByKey, ProcessDefinitionKey
from camunda_orchestration_sdk.errors import BadRequestError

process_definition_key = ProcessDefinitionKey("2251799813685249")

with CamundaClient() as client:
    try:
        result = client.create_process_instance(
            data=ProcessCreationByKey(process_definition_key=process_definition_key)
        )
    except BadRequestError as e:
        print(f"Bad request ({e.operation_id}): {e}")
```

## Logging

By default the SDK logs via [loguru](https://github.com/Delgan/loguru). You can inject any logger that exposes `debug`, `info`, `warning`, and `error` methods — including Python's built-in `logging.Logger`.

### Using the default logger (loguru)

No configuration needed. Control verbosity with `CAMUNDA_SDK_LOG_LEVEL` or loguru's own `LOGURU_LEVEL` environment variable:

```bash
CAMUNDA_SDK_LOG_LEVEL=debug python your_script.py
```

### Injecting a custom logger

Pass a `logger=` argument to `CamundaClient` or `CamundaAsyncClient`. The logger is forwarded to all internal components (auth providers, HTTP hooks, job workers).

**stdlib `logging`:**

<!-- snippet-source: examples/readme.py | regions: ReadmeStdlibLogger -->
```python
import logging

from camunda_orchestration_sdk import CamundaClient

my_logger = logging.getLogger("my_app.camunda")
my_logger.setLevel(logging.DEBUG)

client = CamundaClient(logger=my_logger)
```

**Custom logger object:**

<!-- snippet-source: examples/readme.py | regions: ReadmeCustomLogger -->
```python
from camunda_orchestration_sdk import CamundaClient

class MyLogger:
    def debug(self, msg: object, *args: object, **kwargs: object) -> None:
        print(f"[DEBUG] {msg}")

    def info(self, msg: object, *args: object, **kwargs: object) -> None:
        print(f"[INFO] {msg}")

    def warning(self, msg: object, *args: object, **kwargs: object) -> None:
        print(f"[WARN] {msg}")

    def error(self, msg: object, *args: object, **kwargs: object) -> None:
        print(f"[ERROR] {msg}")

client = CamundaClient(logger=MyLogger())
```

### Disabling logging

Pass an instance of `NullLogger` to silence all SDK output:

<!-- snippet-source: examples/readme.py | regions: ReadmeDisableLogging -->
```python
from camunda_orchestration_sdk import CamundaClient, NullLogger

client = CamundaClient(logger=NullLogger())
```

## Backpressure

The SDK includes built-in adaptive backpressure management that protects the Camunda cluster from overload. When the cluster returns backpressure signals (HTTP 429, 503, or `RESOURCE_EXHAUSTED`), the SDK automatically reduces outbound concurrency. When conditions improve, it gradually recovers — returning to full throughput with no manual intervention.

This is enabled by default with the `BALANCED` profile and requires no configuration. Operations that drain work from the cluster (completing jobs, failing jobs) are never throttled.

| Profile | Behavior |
|---------|----------|
| `BALANCED` (default) | Adaptive concurrency gating with AIMD-style permit management and exponential backoff at floor. |
| `LEGACY` | Observe-only — records severity but never gates or queues requests. |

Set the profile via the `CAMUNDA_SDK_BACKPRESSURE_PROFILE` environment variable.

<!-- docs:cut:start -->
For detailed algorithm documentation, see [docs/backpressure.md](docs/backpressure.md).
<!-- docs:cut:end -->

### Initiating calls fail fast on backpressure

Initiating calls — `create_process_instance`, `create_deployment` (and `deploy_resources_from_files`), `publish_message` and `broadcast_signal` — are **not retried** on HTTP 429 or 503 by default. The call is sent once and raises `BackpressureError`, so the SDK never builds a hidden queue on your producer path. The request was not applied, so it is safe to send again; decide in your application whether to retry, shed load or slow down.

<!-- snippet-source: examples/readme.py | regions: ReadmeInitiationBackpressure -->
```python
from camunda_orchestration_sdk import (
    BackpressureError,
    CamundaClient,
    ProcessCreationById,
)
from camunda_orchestration_sdk.semantic_types import ProcessDefinitionId

with CamundaClient() as client:
    try:
        client.create_process_instance(
            data=ProcessCreationById(
                process_definition_id=ProcessDefinitionId("order-process")
            )
        )
    except BackpressureError as exc:
        # Not applied: safe to send again later, or shed the load.
        print(f"Backpressure (HTTP {exc.status_code}) after {exc.attempts} attempt(s)")
```

`BackpressureError` is distinct from other failures. A 500 with `RESOURCE_EXHAUSTED` in the body and a connection failure before the request was sent (`httpx.ConnectError`, `httpx.ConnectTimeout`, `httpx.PoolTimeout`) were not applied and are still retried as before. A 500 (other than `RESOURCE_EXHAUSTED`), 502 or 504 is outcome-unknown: it raises the usual SDK API error and is not retried. A read or write timeout after send is also outcome-unknown: it propagates as the `httpx` exception (for example `httpx.ReadTimeout`) and is not retried. A 4xx is terminal. `e.__cause__` holds the server's original error.

To let the SDK retry these calls instead, set `CAMUNDA_SDK_INITIATION_RETRY_BACKPRESSURE=true` (or pass it in the client `configuration`). A 429 / 503 is then retried with the usual backoff within `CAMUNDA_SDK_HTTP_RETRY_MAX_ATTEMPTS` (default 3); when the budget is spent the call raises `BackpressureError`. Deployment uploads — `create_deployment` and `deploy_resources_from_files` — stay single-attempt even with this opt-in: the upload is always sent once and a 429 / 503 raises `BackpressureError`, because its file stream cannot be replayed. The other multipart uploads, `create_document` and `create_documents`, are also sent only once, but they are not initiating operations: their 429 / 503 propagates as the usual SDK API error, not as `BackpressureError`. Other operations keep retrying 429 / 503 as before.

To cap how many initiating calls one client sends at once, set `CAMUNDA_SDK_INITIATION_MAX_IN_FLIGHT` (default `0`, no limit). When that many are in flight, `CAMUNDA_SDK_INITIATION_OVERFLOW` decides what the next one does: `FAIL_FAST` (default) raises `InitiationLimitError` at once, without sending the request; `BLOCK` waits up to `CAMUNDA_SDK_INITIATION_MAX_WAIT_MS` (default `0`) for a slot and then raises `InitiationLimitError`. A slot is held for the whole call, retries included.

### Job command retries in the job worker

Job commands (complete, fail, throw error) are not idempotent: if one was applied but its response was lost, a retry gets `404 Job not found`. The job worker therefore follows one rule for them:

- **Retried (with exponential backoff)** only when the server says the command was **not applied**: HTTP 429, HTTP 503, HTTP 500 with `RESOURCE_EXHAUSTED` in the body (backpressure), or a connection failure before the request was sent (connection refused, DNS, TLS handshake).
- **Never retried** when the outcome is unknown: HTTP 504, 502, 500 (other than backpressure), a read timeout, or a connection reset after the request was sent. The worker logs a warning ("outcome unknown; the job may have completed, otherwise it will time out and be re-activated"), sends **no** follow-up `fail_job`, and frees the slot. If the command was not applied, the job timeout makes the job available again.
- **HTTP 404** is logged at warning level as "job not found (already completed, failed or timed out)", without a stack trace or follow-up `fail_job`.

Other operations keep their existing retry behavior.

## Connection Pool Tuning

`CamundaAsyncClient` uses an `httpx.AsyncClient` with httpx's default pool limits (`max_connections=100`, `max_keepalive_connections=20`). httpcore's connection pool does work proportional to the number of pooled connections on every request, so with the async client **more requests in flight does not mean more throughput** — beyond a point it only costs more CPU per request. In benchmarks on a 2-vCPU host, create-heavy workloads peaked at around 10–25 concurrent connections.

When `CAMUNDA_WORKER_MAX_CONCURRENT_JOBS` is set and neither `CAMUNDA_HTTP_MAX_CONNECTIONS` nor an explicit `limits` entry is configured, `CamundaAsyncClient` sizes its pool from that concurrency: `max_connections` (and the in-flight admission bound) equals `CAMUNDA_WORKER_MAX_CONCURRENT_JOBS + 1`. The extra slot is for the job worker's activation long poll, which holds a connection for the whole poll, so it cannot starve job completions or other requests on the client. If several workers share one client, set `CAMUNDA_HTTP_MAX_CONNECTIONS` to cover every worker's long poll plus its concurrency. Keep-alive stays at httpx's default of 20. Without either setting, httpx's default of 100 connections applies. The sync `CamundaClient` is not affected by this default.

If your application runs many concurrent requests (for example, bulk-creating process instances with `asyncio.gather`), cap the pool with the `CAMUNDA_HTTP_MAX_CONNECTIONS` configuration key (environment variable or explicit configuration entry). When set, the SDK builds its httpx clients — sync and async — with `httpx.Limits(max_connections=N, max_keepalive_connections=N)`:

<!-- snippet-exempt: configuration fragment -->
```python
import os
from camunda_orchestration_sdk import CamundaAsyncClient

os.environ["CAMUNDA_HTTP_MAX_CONNECTIONS"] = "20"

async with CamundaAsyncClient() as client:
    ...
```

For finer control (for example, a different keepalive bound), pass an explicit `limits` entry via `httpx_args` — it takes precedence over `CAMUNDA_HTTP_MAX_CONNECTIONS`:

<!-- snippet-exempt: configuration fragment -->
```python
import httpx
from camunda_orchestration_sdk import CamundaAsyncClient

async with CamundaAsyncClient(
    httpx_args={
        "limits": httpx.Limits(max_connections=20, max_keepalive_connections=20),
    },
) as client:
    ...
```

`CamundaAsyncClient` admits at most as many requests as the pool can carry (`max_connections`, also with `http2=True`) and keeps any further calls waiting in its own queue, so no caller ever waits inside httpx's pool (whose bookkeeping grows quadratically with the number of waiting callers). What happens to a call when the pool is full is set by `CAMUNDA_HTTP_POOL_OVERFLOW`:

- `WAIT` (default): the call waits for a free slot, up to `CAMUNDA_HTTP_POOL_WAIT_TIMEOUT_MS` (default: the client's `timeout` argument, 5 seconds when omitted), then raises `PoolOverflowError`.
- `FAIL_FAST`: the call raises `PoolOverflowError` at once.

With `http2=True`, admission also follows the server's HTTP/2 stream limit: httpx carries all requests to one server over a single HTTP/2 connection, so the SDK admits one request until the first response shows what was negotiated, then admits up to the smaller of `max_connections` and the server's `SETTINGS_MAX_CONCURRENT_STREAMS` (or the full capacity if the server answered with HTTP/1.1). When that connection closes or expires, admission drops back to one request until its replacement has negotiated, and with several mounted transports each one follows only the limit it negotiated itself (all of them together still share `max_connections`), so an HTTP/2 mount with a low stream limit does not hold back requests on an HTTP/1.1 mount. Calls beyond the stream limit therefore wait in the SDK's queue, so `FAIL_FAST` and the `WAIT` deadline apply to them and the wait is counted in `queued_ms`.

`PoolOverflowError` (from `camunda_orchestration_sdk.runtime.pool_admission`) subclasses `httpx.PoolTimeout`, so existing handlers for httpx pool timeouts still catch it.

Your own requests are never retried after `PoolOverflowError`. A job worker's complete, fail or throw-error command is different: the handler's work is done, and the rejected command was never sent, so the worker retries it with its job-command backoff while the retry would still be sent before the job's deadline. If no retry fits, it logs a warning and the job times out and is re-activated.

Each response the async client receives carries a `CallTiming` in `response.extensions["camunda_timing"]`: `queued_ms` is the time spent waiting for a pool slot and `server_ms` the time from sending the request to receiving the response headers. Read it from an httpx response event hook:

<!-- snippet-exempt: configuration fragment -->
```python
import httpx
from camunda_orchestration_sdk import CamundaAsyncClient

async def log_timing(response: httpx.Response) -> None:
    timing = response.extensions["camunda_timing"]
    print(response.request.url.path, timing.queued_ms, timing.server_ms)

async with CamundaAsyncClient(
    httpx_args={"event_hooks": {"response": [log_timing]}},
) as client:
    ...
```

Job workers are bounded by `max_concurrent_jobs`; keep that in the same range on small hosts. Long-polling job activation holds a pool slot for the whole poll, so size the pool above the number of job workers sharing a client.

## Scaling Throughput

One `CamundaAsyncClient` runs on one `asyncio` event loop, and one event loop uses at most one CPU core. Under load, the client's own work (building requests, parsing responses, validating models) fills that core. After that, more job workers, a higher `max_concurrent_jobs` or more `asyncio` tasks in the same process do not add throughput. More processes do.

- **Scale with processes.** Create one `CamundaAsyncClient` per process and run several processes per host, up to about one per core. Use `multiprocessing` as shown below, or run more containers or pods.
- **Keep requests in flight per client in the tens, not the hundreds**, and within the connection pool size. See [Bound bulk operations](#bound-bulk-operations).
- **Keep slow handler code off the event loop.** See [Blocking and CPU-heavy handlers](#blocking-and-cpu-heavy-handlers).

How far this goes depends on your payloads, handlers, hardware and cluster, so measure with your own workload. If the worker processes are not close to a full core each, the client is not the CPU bottleneck. Check the other limits before you rule out more processes: I/O-bound handlers can fill `max_concurrent_jobs` while using little CPU, and another process adds execution slots, as long as the cluster and your downstream services have capacity.

### Run workers in several processes

This script starts one worker process per core. Each process creates its own client:

<!-- snippet-source: examples/multi_process_workers.py | regions: MultiProcessWorkers -->
```python
import asyncio
import multiprocessing
import os
import signal
import sys
from multiprocessing.connection import wait
from multiprocessing.synchronize import Event

from camunda_orchestration_sdk import CamundaAsyncClient, ConnectedJobContext, WorkerConfig

# os.cpu_count() reports the host's cores: in a container with a CPU limit, set this yourself.
PROCESSES = int(os.environ.get("WORKER_PROCESSES") or os.cpu_count() or 1)

async def handle_job(job: ConnectedJobContext) -> dict[str, object]:
    return {"result": "processed"}

async def run_workers(stop: Event) -> None:
    # Create the client here, inside the child process. Never share one between processes.
    async with CamundaAsyncClient() as client:
        worker = client.create_job_worker(
            config=WorkerConfig(job_type="my-service-task", job_timeout_milliseconds=30_000),
            callback=handle_job,
        )
        workers = asyncio.create_task(client.run_workers())
        while True:
            # Wait before checking stop: a task cancelled before it starts skips its cleanup.
            await asyncio.wait({workers}, timeout=0.5)
            if workers.done() or stop.is_set():
                break
        polling = worker.polling_task
        # If polling already ended, run_workers() is closing the workers on its own:
        # cancelling it now would interrupt that cleanup and hide the original error.
        if not workers.done() and not (polling is not None and polling.done()):
            workers.cancel()  # run_workers() closes the workers, then returns
        await workers  # raises if a worker failed

def worker_process(stop: Event) -> None:
    # Ctrl+C reaches every process in the terminal's group. Only the parent acts on it.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    asyncio.run(run_workers(stop))

def main() -> int:
    # Handle SIGTERM (sent by containers and service managers) like Ctrl+C.
    signal.signal(signal.SIGTERM, signal.default_int_handler)

    # "spawn" starts each child with a fresh interpreter, on every platform.
    context = multiprocessing.get_context("spawn")
    stop = context.Event()
    processes = [context.Process(target=worker_process, args=(stop,)) for _ in range(PROCESSES)]
    started = []
    # Hold back stop signals while starting. The children inherit this, so a signal sent to
    # the whole group cannot kill a child before worker_process() ignores it.
    stop_signals = {signal.SIGINT, signal.SIGTERM}
    if sys.platform != "win32":
        signal.pthread_sigmask(signal.SIG_BLOCK, stop_signals)
    try:
        for process in processes:
            process.start()
            started.append(process)
        if sys.platform != "win32":
            signal.pthread_sigmask(signal.SIG_UNBLOCK, stop_signals)
        # Returns when any process exits. Stop the rest and let the supervisor restart us.
        wait([process.sentinel for process in started])
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        for process in started:
            process.join()
    return 1 if any(process.exitcode for process in started) else 0

if __name__ == "__main__":
    sys.exit(main())
```

**Shutdown:** on Ctrl+C or `SIGTERM`, the parent sets the `stop` event and waits for every process. Each process stops polling, closes its workers and then closes its client. Async handlers that are still running are cancelled, and their jobs become available again after the job timeout, so handlers must tolerate running a job more than once. If one process exits by itself, the script stops the others and exits, with a non-zero code if any process failed, so that your container platform or service manager can restart it.

**Limits are per process:** each process has its own connection pool, backpressure state and `max_concurrent_jobs`. With 8 processes and `max_concurrent_jobs=10`, up to 80 jobs run at once. Check that the systems your handlers call can take the total. To spread out the first activation requests, set `CAMUNDA_WORKER_STARTUP_JITTER_MAX_SECONDS`.

### Bound bulk operations

To start many process instances or publish many messages, do not send every request at once with a bare `asyncio.gather`. Limit the requests in flight with an `asyncio.Semaphore`. Start at about 25 and change it only if your measurements improve:

<!-- snippet-source: examples/readme.py | regions: ReadmeBoundedConcurrency -->
```python
import asyncio

from camunda_orchestration_sdk import CamundaAsyncClient, ProcessCreationById
from camunda_orchestration_sdk.semantic_types import ProcessDefinitionId

MAX_IN_FLIGHT = 25

async def create_instances(count: int) -> None:
    in_flight = asyncio.Semaphore(MAX_IN_FLIGHT)

    async with CamundaAsyncClient() as client:

        async def create_one() -> None:
            async with in_flight:
                await client.create_process_instance(
                    data=ProcessCreationById(
                        process_definition_id=ProcessDefinitionId("order-process")
                    )
                )

        results = await asyncio.gather(
            *(create_one() for _ in range(count)), return_exceptions=True
        )

    failed = [result for result in results if isinstance(result, BaseException)]
    print(f"{count - len(failed)} created, {len(failed)} failed")

asyncio.run(create_instances(1_000))
```

Keep the limit at or below the pool size; [Connection Pool Tuning](#connection-pool-tuning) explains how the pool is sized and what happens when it is full. Creating instances is an initiating call, so by default it is not retried on backpressure: see [Initiating calls fail fast on backpressure](#initiating-calls-fail-fast-on-backpressure) for handling the failed ones. If one process at this limit is not fast enough, split the input across several processes.

### Blocking and CPU-heavy handlers

A handler that blocks the event loop also stops the client from polling and completing other jobs. Keep `async` handlers for non-blocking I/O, and choose another [execution strategy](#execution-strategies) for the rest:

- **Blocking I/O** (synchronous HTTP libraries, file access): use `execution_strategy="thread"`.
- **CPU-heavy Python code**: use `execution_strategy="process"`. Threads keep the event loop responsive but share the same core with it under the GIL.

The `"process"` strategy moves only the handler out of the process; the client still runs on one core. It also starts its own pool of up to `max_concurrent_jobs` processes per worker, so if you combine it with several worker processes, lower both numbers to fit the host's cores.

## Eventual Consistency

Some Camunda endpoints — particularly search and "get by key" operations — are eventually consistent: data written via one API call may not be immediately visible to a follow-up read. Endpoints flagged as eventually consistent in the OpenAPI spec accept an optional `consistency` parameter that transparently polls until the data is visible (or a timeout is reached).

The `consistency` parameter is fully optional and defaults to `None`, so existing call sites continue to work unchanged.

<!-- snippet-source: examples/readme.py | regions: ReadmeEventualConsistency -->
```python
from camunda_orchestration_sdk import CamundaClient
from camunda_orchestration_sdk.models import (
    ProcessInstanceSearchQuery,
    ProcessInstanceSearchQueryFilter,
)
from camunda_orchestration_sdk.runtime.eventual import (
    ConsistencyOptions,
    EventualConsistencyTimeoutError,
)

with CamundaClient() as client:
    try:
        result = client.search_process_instances(
            data=ProcessInstanceSearchQuery(
                filter_=ProcessInstanceSearchQueryFilter(
                    process_definition_id="order-process",
                ),
            ),
            # Opt in to transparent polling. Default predicate accepts the
            # first response whose `items` list is non-empty.
            consistency=ConsistencyOptions(
                wait_up_to_ms=5000,
                poll_interval_ms=200,
            ),
        )
        for instance in result.items:
            print(instance.process_instance_key)
    except EventualConsistencyTimeoutError as exc:
        print(f"Timed out after {exc.elapsed_ms}ms ({exc.attempts} attempts)")
```

For non-GET endpoints (search/list) the default predicate succeeds on the first response whose `items` list is non-empty. For GET endpoints it succeeds on any non-`None` result and transparently retries `404 Not Found` while waiting. Pass a custom `predicate` to wait for a more specific condition:

<!-- snippet-source: examples/readme.py | regions: ReadmeEventualConsistencyPredicate -->
```python
from camunda_orchestration_sdk import CamundaClient
from camunda_orchestration_sdk.models import (
    ProcessInstanceSearchQuery,
    ProcessInstanceSearchQueryFilter,
)
from camunda_orchestration_sdk.runtime.eventual import ConsistencyOptions

with CamundaClient() as client:
    # Wait until at least 3 instances are visible.
    result = client.search_process_instances(
        data=ProcessInstanceSearchQuery(
            filter_=ProcessInstanceSearchQueryFilter(
                process_definition_id="order-process",
            ),
        ),
        consistency=ConsistencyOptions(
            wait_up_to_ms=10_000,
            poll_interval_ms=250,
            predicate=lambda r: len(r.items) >= 3,
        ),
    )
    print(f"Got {len(result.items)} instances")
```

`ConsistencyOptions` fields:

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `wait_up_to_ms` | `int` | *required* | Maximum time to wait. `0` skips polling entirely. |
| `poll_interval_ms` | `int` | `500` | Delay between polling attempts (minimum 10ms). |
| `predicate` | `Callable[[T], bool] \| None` | `None` | Custom success check. Defaults as described above. |

Polling aborts immediately on `400`, `401`, `403`, `409`, `422`, and `5xx` responses. `429` responses are retried with backoff. On timeout the SDK raises `EventualConsistencyTimeoutError`, which exposes `attempts`, `elapsed_ms`, `last_status`, and `operation_id`.

The same parameter is available on `CamundaAsyncClient` and behaves identically using `asyncio.sleep` for the polling delay.

## OAuth Token Cache

The OAuth token disk cache is **off unless you set `CAMUNDA_TOKEN_CACHE_DIR`**. Without it the SDK keeps tokens in memory only and writes nothing to disk. The cache files hold a bearer token (and, for Camunda SaaS, a marker file after a rejected login), so treat the directory like a credential store.

**On POSIX systems** (Linux, macOS) the SDK sets the cache files to owner-only (mode `0600`) on a best-effort basis: the file is created first and its mode tightened afterwards, so under a permissive umask it can be briefly readable by other users, and it stays readable if the permission change fails. A private per-user directory is the reliable protection on POSIX too.

**On Windows the SDK does not restrict access to the cache.** POSIX permission modes do not become Windows access-control lists (ACLs): Python maps a mode to the read-only attribute and nothing more. The directory and the files inherit the ACL of the location they are created in, and the SDK does not set an owner-only ACL. The protection on Windows is therefore the location you choose:

- Point `CAMUNDA_TOKEN_CACHE_DIR` at a directory inside the current user's profile, such as one under `%LOCALAPPDATA%` (on POSIX, a directory only you can access, such as one under your home directory). The profile's default ACL already limits it to that user, administrators and the system.
- Do not point it at a shared location (a shared drive, a world-readable folder, a directory used by several service accounts), where any account with read access to the directory can read the cached token.
- If you cannot guarantee a per-user location, leave `CAMUNDA_TOKEN_CACHE_DIR` unset or set `CAMUNDA_TOKEN_DISK_CACHE_DISABLE=true`; the only cost is a token request on the first use of each new client (each `CamundaClient` or `CamundaAsyncClient` creates its own OAuth provider, which keeps its token in memory), rather than reusing a token cached on disk.

The SDK does not choose a default cache location for you, so there is no default to rely on: the per-user location is your choice to make.

## Configuration reference

All `CAMUNDA_*` environment variables recognised by the SDK. These can also be passed as keys in the `configuration={...}` dict.

<!-- BEGIN_CONFIG_REFERENCE -->

| Variable | Default | Description |
|----------|---------|-------------|
| `ZEEBE_REST_ADDRESS` | `http://localhost:8080/v2` | REST API base URL (alias for CAMUNDA_REST_ADDRESS). |
| `CAMUNDA_REST_ADDRESS` | `http://localhost:8080/v2` | REST API base URL. `/v2` is appended automatically if missing, unless CAMUNDA_REST_ADDRESS_EXACT is true. |
| `CAMUNDA_REST_ADDRESS_EXACT` | `false` | Use CAMUNDA_REST_ADDRESS / ZEEBE_REST_ADDRESS exactly as provided, without appending the `/v2` suffix. Useful for gateway- or proxy-fronted deployments whose base path does not follow the `.../v2` convention. |
| `CAMUNDA_TOKEN_AUDIENCE` | `zeebe.camunda.io` | OAuth token audience. |
| `CAMUNDA_OAUTH_URL` | `https://login.cloud.camunda.io/oauth/token` | OAuth token endpoint URL. |
| `CAMUNDA_CLIENT_ID` | — | OAuth client ID. |
| `CAMUNDA_CLIENT_SECRET` | — | OAuth client secret. |
| `CAMUNDA_CLIENT_AUTH_CLIENTID` | — | Alias for CAMUNDA_CLIENT_ID. |
| `CAMUNDA_CLIENT_AUTH_CLIENTSECRET` | — | Alias for CAMUNDA_CLIENT_SECRET. |
| `CAMUNDA_AUTH_STRATEGY` | `NONE` | Authentication strategy: NONE, OAUTH, BASIC, or BEARER. Auto-inferred from credentials if omitted. |
| `CAMUNDA_BASIC_AUTH_USERNAME` | — | Basic auth username. Required when CAMUNDA_AUTH_STRATEGY=BASIC. |
| `CAMUNDA_BASIC_AUTH_PASSWORD` | — | Basic auth password. Required when CAMUNDA_AUTH_STRATEGY=BASIC. |
| `CAMUNDA_BEARER_TOKEN` | — | Static bearer token sent as `Authorization: Bearer <token>` on every request. Required when CAMUNDA_AUTH_STRATEGY=BEARER. |
| `CAMUNDA_SDK_LOG_LEVEL` | `error` | SDK log level: silent, error, warn, info, debug, trace, or silly. |
| `CAMUNDA_TOKEN_CACHE_DIR` | — | Directory for OAuth token disk cache. Disabled if unset. |
| `CAMUNDA_TOKEN_DISK_CACHE_DISABLE` | `false` | Disable OAuth token disk caching. |
| `CAMUNDA_SDK_BACKPRESSURE_PROFILE` | `BALANCED` | Backpressure profile: BALANCED (adaptive gating, default) or LEGACY (observe-only, no gating). |
| `CAMUNDA_TENANT_ID` | — | Default tenant ID applied to tenant-scoped commands when the caller does not pass one. When unset, the SDK sends ``<default>`` (matching the Java client). |
| `CAMUNDA_TENANT_IDS` | — | Default tenant IDs applied to operations whose request body accepts a plural ``tenantIds`` array (currently job activation). Accepts a comma-separated list when supplied via environment variable. Falls back to ``[CAMUNDA_TENANT_ID]`` when only the singular form is set. |
| `CAMUNDA_WORKER_TIMEOUT` | — | Default job timeout in milliseconds for all workers. |
| `CAMUNDA_WORKER_MAX_CONCURRENT_JOBS` | — | Default maximum concurrent jobs per worker. When `CAMUNDA_HTTP_MAX_CONNECTIONS` and an explicit ``limits`` entry are both unset, the async client also uses it plus one (a slot for the activation long poll) as its httpx ``max_connections`` (and admission bound); keep-alive stays at the httpx default. |
| `CAMUNDA_WORKER_REQUEST_TIMEOUT` | — | Default long-poll request timeout in milliseconds for all workers. |
| `CAMUNDA_WORKER_NAME` | — | Default worker name for all workers. |
| `CAMUNDA_WORKER_STARTUP_JITTER_MAX_SECONDS` | — | Default maximum startup jitter in seconds for all workers. |
| `CAMUNDA_JOB_COMMAND_RETRY_UNFENCED` | — | Retry of fail_job / throw_job_error without a job lease token after an unknown outcome: off (default) or within-lease (retry only until the job deadline minus the lease margin). |
| `CAMUNDA_JOB_COMMAND_RETRY_LEASE_MARGIN_MS` | — | Safety margin in milliseconds before the job deadline at which within-lease retries stop. Default 2000. |
| `CAMUNDA_SDK_HTTP_RETRY_MAX_ATTEMPTS` | — | Total attempts (first try included) for a call the server did not apply (429, 503, connect failure) and for job commands (complete / fail / throw error). Default 3. |
| `CAMUNDA_SDK_INITIATION_RETRY_BACKPRESSURE` | `false` | Retry initiating calls (create_process_instance, create_deployment, publish_message, broadcast_signal) answered 429 / 503 within the HTTP retry budget. Off by default: such a call is sent once and raises BackpressureError. Deployment uploads (create_deployment, deploy_resources_from_files) stay single-attempt even when this is on. |
| `CAMUNDA_SDK_INITIATION_MAX_IN_FLIGHT` | `0` | Maximum number of initiating calls (create_process_instance, create_deployment, publish_message, broadcast_signal) in flight per client. 0 (default) means no limit. A negative or unparseable value means 0. |
| `CAMUNDA_SDK_INITIATION_OVERFLOW` | `FAIL_FAST` | What an initiating call does when CAMUNDA_SDK_INITIATION_MAX_IN_FLIGHT calls are in flight: FAIL_FAST (default) raises InitiationLimitError at once; BLOCK waits up to CAMUNDA_SDK_INITIATION_MAX_WAIT_MS for a slot, then raises it. Case-insensitive; an unknown value means FAIL_FAST. |
| `CAMUNDA_SDK_INITIATION_MAX_WAIT_MS` | `0` | With CAMUNDA_SDK_INITIATION_OVERFLOW=BLOCK, how long in milliseconds an initiating call waits for a slot. Default 0 (no wait). A negative or unparseable value means 0. |
| `CAMUNDA_SDK_RETRY_UNKNOWN_OUTCOME` | `false` | Also retry ordinary calls whose outcome is unknown (500, 502, 504 or another 5xx except 503, or a transport error after the request was sent) within the HTTP retry budget. Off by default: such a call may already have been applied, so it is sent once and the error is raised. Job commands and single-attempt calls (multipart uploads, activate_jobs) are not affected. |
| `CAMUNDA_HTTP_MAX_CONNECTIONS` | — | Maximum number of connections in the httpx connection pool (httpx default 100). When set, the SDK builds its httpx clients with ``httpx.Limits(max_connections=N, max_keepalive_connections=N)``, and the async client admits at most N requests in flight (also with HTTP/2), so callers never queue inside httpx's pool. An explicit ``limits`` entry in ``httpx_args`` takes precedence over this setting. |
| `CAMUNDA_HTTP_POOL_OVERFLOW` | — | What the async client does with a call when all pool capacity is in use: WAIT (default) waits for capacity up to CAMUNDA_HTTP_POOL_WAIT_TIMEOUT_MS; FAIL_FAST raises PoolOverflowError (an httpx.PoolTimeout) at once. |
| `CAMUNDA_HTTP_POOL_WAIT_TIMEOUT_MS` | — | Deadline in milliseconds for a call waiting for pool capacity under CAMUNDA_HTTP_POOL_OVERFLOW=WAIT, after which it raises PoolOverflowError. Default: the client timeout argument (5000 when omitted). |
| `CAMUNDA_USER_AGENT` | — | Application user agent appended to the SDK ``User-Agent`` header. Every request leads with ``camunda-orchestration-sdk-python/<version>``; this value is appended after it, never replacing it. |
| `CAMUNDA_MTLS_CERT_PATH` | — | Path to client certificate (PEM) for mTLS. |
| `CAMUNDA_MTLS_KEY_PATH` | — | Path to client private key (PEM) for mTLS. |
| `CAMUNDA_MTLS_CA_PATH` | — | Path to CA certificate bundle (PEM) for mTLS. Optional. |
| `CAMUNDA_MTLS_CERT` | — | Inline PEM client certificate. Overrides CAMUNDA_MTLS_CERT_PATH. |
| `CAMUNDA_MTLS_KEY` | — | Inline PEM client private key. Overrides CAMUNDA_MTLS_KEY_PATH. |
| `CAMUNDA_MTLS_CA` | — | Inline PEM CA bundle. Overrides CAMUNDA_MTLS_CA_PATH. |
| `CAMUNDA_MTLS_KEY_PASSPHRASE` | — | Passphrase for encrypted private key. |
| `CAMUNDA_LOAD_ENVFILE` | — | Load configuration from a `.env` file. Set to `true` (or a file path). |

<!-- END_CONFIG_REFERENCE -->


<!-- docs:cut:start -->
## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup and generation workflow. See [MAINTAINER.md](MAINTAINER.md) for architecture and pipeline documentation.

## License

Apache-2.0
<!-- docs:cut:end -->

## Controlling time

Every wait inside the SDK -- worker poll intervals, retry backoff, backpressure decay,
eventual-consistency polling -- resolves through an injected clock rather than
`asyncio.sleep` or `time.sleep`. Pass your own to make that cadence yours:

| Clock | Use |
| --- | --- |
| `LiveClock` | the default; real time, with backward wall-clock jumps absorbed rather than reported |
| `ManualClock` | tests; virtual time, so a poll loop settles without waiting |
| `EngineClock` | drives the Camunda engine's clock and the client's together |

### Waiting inside a handler

`ConnectedJobContext` and `SyncJobContext` carry the worker's clock, so a handler that needs
to wait can do it on the same clock as everything else:

<!-- snippet-source: examples/readme.py | regions: ReadmeHandlerWait -->
```python
from camunda_orchestration_sdk import ConnectedJobContext

async def handle_job(job: ConnectedJobContext) -> dict[str, object]:
    # Short coordination only -- a business wait belongs in the process as a BPMN timer.
    await job.clock.sleep(0.5)
    return {"result": "processed"}

```

Keep those waits short -- spacing a retry, letting a resource settle. **A long or business
wait belongs in the process as a BPMN timer event, not in a handler.** A handler that sleeps
for minutes holds a worker slot for the duration, risks the job timeout expiring underneath
it, and hides the delay from the process model, where it would otherwise be visible and
changeable without a redeploy.

`process`-strategy handlers get a plain `JobContext` with no clock: that context is pickled
across a process boundary, which a clock cannot cross. Handlers that need one should use the
`async` or `thread` strategy.

### Driving the engine's clock

A process that only completes after a BPMN timer fires has two clocks to satisfy: the
engine's and your client's. Moving either alone does not help -- pin the engine and your
worker keeps waiting on real time; drive the worker and the engine never reaches the timer.

`EngineClock` moves both. Each wait pins the engine forward to that wait's wake instant, so
a process spanning a minute of engine time finishes in real milliseconds.

> [!WARNING]
> Pinning stops time for **everything on that cluster**, not just your client. Use it only
> against a cluster you own -- a local one, or a disposable test instance -- never a shared
> or production environment. Always `reset()` in a `finally`, after the client and any
> workers using the clock have stopped; leaving without it leaves the engine frozen for
> whoever comes next.

<!-- snippet-source: examples/readme.py | regions: ReadmeEngineClock -->
```python
from camunda_orchestration_sdk import (
    CamundaAsyncClient,
    ConnectedJobContext,
    EngineClock,
    WorkerConfig,
)

async def handle_job(job_context: ConnectedJobContext) -> dict[str, object]:
    # Waiting here moves the engine's clock too, so a BPMN timer downstream fires
    # without anyone waiting out the real duration.
    await job_context.clock.sleep(60)
    return {"result": "processed"}

# Drive the engine from a separate client: pinning issues a request, and that request's
# own backoff must not wait on the clock issuing it.
async with CamundaAsyncClient() as driver:
    # Pins on entry and resets on exit -- including when the client below fails to
    # build, or fails to shut down. Written by hand as a single `finally`, either of
    # those leaves the cluster frozen.
    async with EngineClock(driver) as engine:
        async with CamundaAsyncClient(clock=engine) as client:
            client.create_job_worker(
                config=WorkerConfig(job_type="payment", job_timeout_milliseconds=30_000),
                callback=handle_job,
            )
            await client.run_workers()
```

Overlapping waits settle at a shared wake instant rather than accumulating, so ten handlers
each waiting a second advance the engine by a second -- as real sleeps would. `pin(at)` and
`reset()` are control operations and may move time backwards; waits never do.

Because `PUT /clock` is write-only, the clock mirrors what it last pinned. That mirror is
accurate only while nothing else pins the same engine: use one `EngineClock` per engine.

### Reproducible jitter

A pinned clock makes the SDK's timing virtual, but not repeatable: worker startup jitter is
still drawn at random, so two runs can schedule differently. Pass a `SeededRandom` as
`random=` alongside the clock to fix that jitter too. Omit it and the live, unseeded
`live_random` is used, which is what production wants -- jitter exists so a fleet of
workers does not start in lockstep.

<!-- snippet-source: examples/readme.py | regions: ReadmeSeededRandom -->
```python
from camunda_orchestration_sdk import CamundaAsyncClient, ManualClock, SeededRandom

# Seeded from CAMUNDA_TEST_SEED when it is set, otherwise from a fresh random seed.
random = SeededRandom.from_env()
print(f"jitter source: {random!r}")  # names the seed to replay on failure

async with CamundaAsyncClient(clock=ManualClock(), random=random) as client:
    ...  # worker startup jitter is now exact and repeatable
```

`SeededRandom.from_env()` reads `CAMUNDA_TEST_SEED`. Log the source's `repr()` -- it names
the seed -- and when a run fails, set `CAMUNDA_TEST_SEED` to that seed to replay the same
draws. Only an unset variable means "pick a fresh seed"; any other value that is not an
unsigned 64-bit integer raises, so a typo cannot silently replay the wrong run. The same
seed produces the same draws in every Camunda SDK.