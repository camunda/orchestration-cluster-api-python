from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, TypedDict, Literal
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)

CamundaAuthStrategy = Literal["NONE", "OAUTH", "BASIC", "BEARER"]
CamundaSdkLogLevel = Literal[
    "silent",
    "error",
    "warn",
    "info",
    "debug",
    "trace",
    "silly",
]
CamundaBackpressureProfile = Literal["BALANCED", "LEGACY"]
SECRET_CONFIG_KEYS: frozenset[str] = frozenset(
    {
        "CAMUNDA_CLIENT_SECRET",
        "CAMUNDA_CLIENT_AUTH_CLIENTSECRET",
        "CAMUNDA_BASIC_AUTH_PASSWORD",
        "CAMUNDA_BEARER_TOKEN",
        "CAMUNDA_MTLS_KEY",
        "CAMUNDA_MTLS_KEY_PASSPHRASE",
    }
)
REDACTED = "***redacted***"

def _render_config_value(key: str, value: object) -> str: ...
def _redact_secret_values(values: Mapping[str, object]) -> dict[str, object]: ...
def _configuration_error_without_secrets(
    merged: Mapping[str, object], original: ValidationError
) -> Exception: ...
def _error_signatures(
    error: ValidationError,
) -> list[tuple[tuple[str | int, ...], str, str]]: ...

DEFAULT_TENANT_ID = "<default>"

class CamundaSdkConfigPartial(TypedDict, total=False):
    ZEEBE_REST_ADDRESS: str
    CAMUNDA_REST_ADDRESS: str
    CAMUNDA_REST_ADDRESS_EXACT: str | bool
    CAMUNDA_TOKEN_AUDIENCE: str
    CAMUNDA_OAUTH_URL: str
    CAMUNDA_AUTH_STRATEGY: CamundaAuthStrategy
    CAMUNDA_BASIC_AUTH_USERNAME: str
    CAMUNDA_BASIC_AUTH_PASSWORD: str
    CAMUNDA_BEARER_TOKEN: str
    CAMUNDA_CLIENT_ID: str
    CAMUNDA_CLIENT_SECRET: str
    CAMUNDA_CLIENT_AUTH_CLIENTID: str
    CAMUNDA_CLIENT_AUTH_CLIENTSECRET: str
    CAMUNDA_SDK_LOG_LEVEL: CamundaSdkLogLevel
    CAMUNDA_TOKEN_CACHE_DIR: str
    CAMUNDA_TOKEN_DISK_CACHE_DISABLE: str
    CAMUNDA_SDK_BACKPRESSURE_PROFILE: str
    CAMUNDA_TENANT_ID: str
    CAMUNDA_TENANT_IDS: str | list[str]
    CAMUNDA_WORKER_TIMEOUT: str
    CAMUNDA_WORKER_MAX_CONCURRENT_JOBS: str
    CAMUNDA_WORKER_REQUEST_TIMEOUT: str
    CAMUNDA_WORKER_NAME: str
    CAMUNDA_WORKER_STARTUP_JITTER_MAX_SECONDS: str
    CAMUNDA_JOB_COMMAND_RETRY_UNFENCED: str
    CAMUNDA_JOB_COMMAND_RETRY_LEASE_MARGIN_MS: str
    CAMUNDA_HTTP_MAX_CONNECTIONS: str
    CAMUNDA_HTTP_POOL_OVERFLOW: str
    CAMUNDA_HTTP_POOL_WAIT_TIMEOUT_MS: str
    CAMUNDA_SDK_HTTP_RETRY_MAX_ATTEMPTS: str
    CAMUNDA_SDK_INITIATION_RETRY_BACKPRESSURE: str
    CAMUNDA_SDK_INITIATION_MAX_IN_FLIGHT: str
    CAMUNDA_SDK_INITIATION_OVERFLOW: str
    CAMUNDA_SDK_INITIATION_MAX_WAIT_MS: str
    CAMUNDA_SDK_RETRY_UNKNOWN_OUTCOME: str
    CAMUNDA_USER_AGENT: str
    CAMUNDA_LOAD_ENVFILE: str
    CAMUNDA_MTLS_CERT_PATH: str
    CAMUNDA_MTLS_KEY_PATH: str
    CAMUNDA_MTLS_CA_PATH: str
    CAMUNDA_MTLS_CERT: str
    CAMUNDA_MTLS_KEY: str
    CAMUNDA_MTLS_CA: str
    CAMUNDA_MTLS_KEY_PASSPHRASE: str

CAMUNDA_SDK_CONFIG_KEYS: tuple[str, ...] = (
    "ZEEBE_REST_ADDRESS",
    "CAMUNDA_REST_ADDRESS",
    "CAMUNDA_REST_ADDRESS_EXACT",
    "CAMUNDA_TOKEN_AUDIENCE",
    "CAMUNDA_OAUTH_URL",
    "CAMUNDA_AUTH_STRATEGY",
    "CAMUNDA_BASIC_AUTH_USERNAME",
    "CAMUNDA_BASIC_AUTH_PASSWORD",
    "CAMUNDA_BEARER_TOKEN",
    "CAMUNDA_CLIENT_ID",
    "CAMUNDA_CLIENT_SECRET",
    "CAMUNDA_CLIENT_AUTH_CLIENTID",
    "CAMUNDA_CLIENT_AUTH_CLIENTSECRET",
    "CAMUNDA_SDK_LOG_LEVEL",
    # Optional OAuth disk cache / tarpit persistence
    "CAMUNDA_TOKEN_CACHE_DIR",
    "CAMUNDA_TOKEN_DISK_CACHE_DISABLE",
    # Backpressure
    "CAMUNDA_SDK_BACKPRESSURE_PROFILE",
    # Tenant
    "CAMUNDA_TENANT_ID",
    "CAMUNDA_TENANT_IDS",
    # Worker defaults
    "CAMUNDA_WORKER_TIMEOUT",
    "CAMUNDA_WORKER_MAX_CONCURRENT_JOBS",
    "CAMUNDA_WORKER_REQUEST_TIMEOUT",
    "CAMUNDA_WORKER_NAME",
    "CAMUNDA_WORKER_STARTUP_JITTER_MAX_SECONDS",
    # Job command retry
    "CAMUNDA_JOB_COMMAND_RETRY_UNFENCED",
    "CAMUNDA_JOB_COMMAND_RETRY_LEASE_MARGIN_MS",
    # HTTP connection pool
    "CAMUNDA_HTTP_MAX_CONNECTIONS",
    "CAMUNDA_HTTP_POOL_OVERFLOW",
    "CAMUNDA_HTTP_POOL_WAIT_TIMEOUT_MS",
    # HTTP retry budget
    "CAMUNDA_SDK_HTTP_RETRY_MAX_ATTEMPTS",
    "CAMUNDA_SDK_INITIATION_RETRY_BACKPRESSURE",
    "CAMUNDA_SDK_INITIATION_MAX_IN_FLIGHT",
    "CAMUNDA_SDK_INITIATION_OVERFLOW",
    "CAMUNDA_SDK_INITIATION_MAX_WAIT_MS",
    "CAMUNDA_SDK_RETRY_UNKNOWN_OUTCOME",
    # Application user agent
    "CAMUNDA_USER_AGENT",
    # mTLS
    "CAMUNDA_MTLS_CERT_PATH",
    "CAMUNDA_MTLS_KEY_PATH",
    "CAMUNDA_MTLS_CA_PATH",
    "CAMUNDA_MTLS_CERT",
    "CAMUNDA_MTLS_KEY",
    "CAMUNDA_MTLS_CA",
    "CAMUNDA_MTLS_KEY_PASSPHRASE",
)

def _dotenv_values_for(load_envfile: Any) -> dict[str, str]: ...
def read_environment(
    environ: Mapping[str, str] | None = None,
) -> CamundaSdkConfigPartial: ...

class CamundaSdkConfiguration(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ZEEBE_REST_ADDRESS: str = Field(
        default="http://localhost:8080/v2",
        description="REST API base URL (alias for CAMUNDA_REST_ADDRESS).",
    )
    CAMUNDA_REST_ADDRESS: str = Field(
        default="http://localhost:8080/v2",
        description=(
            "REST API base URL. `/v2` is appended automatically if missing, "
            "unless CAMUNDA_REST_ADDRESS_EXACT is true."
        ),
    )
    CAMUNDA_REST_ADDRESS_EXACT: bool = Field(
        default=False,
        description=(
            "Use CAMUNDA_REST_ADDRESS / ZEEBE_REST_ADDRESS exactly as provided, "
            "without appending the `/v2` suffix. Useful for gateway- or "
            "proxy-fronted deployments whose base path does not follow the "
            "`.../v2` convention."
        ),
    )
    CAMUNDA_TOKEN_AUDIENCE: str = Field(
        default="zeebe.camunda.io",
        description="OAuth token audience.",
    )
    CAMUNDA_OAUTH_URL: str = Field(
        default="https://login.cloud.camunda.io/oauth/token",
        description="OAuth token endpoint URL.",
    )
    CAMUNDA_CLIENT_ID: str | None = Field(
        default=None,
        description="OAuth client ID.",
    )
    CAMUNDA_CLIENT_SECRET: str | None = Field(
        default=None,
        description="OAuth client secret.",
        # repr=False: a credential must not render in repr()/str() of the config, which
        # is where print(client.configuration), an f-string's %r and any traceback
        # renderer that shows locals would otherwise write it out.
        repr=False,
    )
    CAMUNDA_CLIENT_AUTH_CLIENTID: str | None = Field(
        default=None,
        description="Alias for CAMUNDA_CLIENT_ID.",
    )
    CAMUNDA_CLIENT_AUTH_CLIENTSECRET: str | None = Field(
        default=None,
        description="Alias for CAMUNDA_CLIENT_SECRET.",
        repr=False,
    )
    CAMUNDA_AUTH_STRATEGY: CamundaAuthStrategy = Field(
        default="NONE",
        description="Authentication strategy: NONE, OAUTH, BASIC, or BEARER. Auto-inferred from credentials if omitted.",
    )
    CAMUNDA_BASIC_AUTH_USERNAME: str | None = Field(
        default=None,
        description="Basic auth username. Required when CAMUNDA_AUTH_STRATEGY=BASIC.",
    )
    CAMUNDA_BASIC_AUTH_PASSWORD: str | None = Field(
        default=None,
        description="Basic auth password. Required when CAMUNDA_AUTH_STRATEGY=BASIC.",
        repr=False,
    )
    CAMUNDA_BEARER_TOKEN: str | None = Field(
        default=None,
        description="Static bearer token sent as `Authorization: Bearer <token>` on every request. Required when CAMUNDA_AUTH_STRATEGY=BEARER.",
        repr=False,
    )
    CAMUNDA_SDK_LOG_LEVEL: CamundaSdkLogLevel = Field(
        default="error",
        description="SDK log level: silent, error, warn, info, debug, trace, or silly.",
    )
    CAMUNDA_TOKEN_CACHE_DIR: str | None = Field(
        default=None,
        description="Directory for OAuth token disk cache. Disabled if unset.",
    )
    CAMUNDA_TOKEN_DISK_CACHE_DISABLE: bool = Field(
        default=False,
        description="Disable OAuth token disk caching.",
    )
    CAMUNDA_SDK_BACKPRESSURE_PROFILE: CamundaBackpressureProfile = Field(
        default="BALANCED",
        description="Backpressure profile: BALANCED (adaptive gating, default) or LEGACY (observe-only, no gating).",
    )
    CAMUNDA_TENANT_ID: str | None = Field(
        default=None,
        description=(
            "Default tenant ID applied to tenant-scoped commands when the caller does not "
            "pass one. When unset, the SDK sends ``<default>`` (matching the Java client)."
        ),
    )
    CAMUNDA_TENANT_IDS: list[str] | None = Field(
        default=None,
        description=(
            "Default tenant IDs applied to operations whose request body accepts a "
            "plural ``tenantIds`` array (currently job activation). Accepts a "
            "comma-separated list when supplied via environment variable. "
            "Falls back to ``[CAMUNDA_TENANT_ID]`` when only the singular form is set."
        ),
    )
    @field_validator("CAMUNDA_TENANT_ID", mode="before")
    @classmethod
    def _parse_tenant_id(cls, value: object) -> object: ...
    @field_validator("CAMUNDA_TENANT_IDS", mode="before")
    @classmethod
    def _parse_tenant_ids(cls, value: Any) -> Any: ...
    CAMUNDA_WORKER_TIMEOUT: int | None = Field(
        default=None,
        description="Default job timeout in milliseconds for all workers.",
    )
    CAMUNDA_WORKER_MAX_CONCURRENT_JOBS: int | None = Field(
        default=None,
        description=(
            "Default maximum concurrent jobs per worker. When "
            "`CAMUNDA_HTTP_MAX_CONNECTIONS` and an explicit ``limits`` entry are "
            "both unset, the async client also uses it plus one (a slot for the "
            "activation long poll) as its httpx ``max_connections`` (and "
            "admission bound); keep-alive stays at the "
            "httpx default."
        ),
    )
    CAMUNDA_WORKER_REQUEST_TIMEOUT: int | None = Field(
        default=None,
        description="Default long-poll request timeout in milliseconds for all workers.",
    )
    CAMUNDA_WORKER_NAME: str | None = Field(
        default=None,
        description="Default worker name for all workers.",
    )
    CAMUNDA_WORKER_STARTUP_JITTER_MAX_SECONDS: float | None = Field(
        default=None,
        description="Default maximum startup jitter in seconds for all workers.",
    )
    CAMUNDA_JOB_COMMAND_RETRY_UNFENCED: Literal["off", "within-lease"] | None = Field(
        default=None,
        description=(
            "Retry of fail_job / throw_job_error without a job lease token after an unknown "
            "outcome: off (default) or within-lease (retry only until the job deadline "
            "minus the lease margin)."
        ),
    )
    CAMUNDA_JOB_COMMAND_RETRY_LEASE_MARGIN_MS: int | None = Field(
        default=None,
        ge=0,
        description=(
            "Safety margin in milliseconds before the job deadline at which within-lease "
            "retries stop. Default 2000."
        ),
    )
    CAMUNDA_SDK_HTTP_RETRY_MAX_ATTEMPTS: int | None = Field(
        default=None,
        ge=1,
        description=(
            "Total attempts (first try included) for a call the server did not apply "
            "(429, 503, connect failure) and for job commands (complete / fail / throw "
            "error). Default 3."
        ),
    )
    CAMUNDA_SDK_INITIATION_RETRY_BACKPRESSURE: bool = Field(
        default=False,
        description=(
            "Retry initiating calls (create_process_instance, create_deployment, "
            "publish_message, broadcast_signal) answered 429 / 503 within the HTTP "
            "retry budget. Off by default: such a call is sent once and raises "
            "BackpressureError. Deployment uploads (create_deployment, "
            "deploy_resources_from_files) stay single-attempt even when this is on."
        ),
    )
    CAMUNDA_SDK_INITIATION_MAX_IN_FLIGHT: int = Field(
        default=0,
        ge=0,
        description=(
            "Maximum number of initiating calls (create_process_instance, "
            "create_deployment, publish_message, broadcast_signal) in flight per client. "
            "0 (default) means no limit. A negative or unparseable value means 0."
        ),
    )
    CAMUNDA_SDK_INITIATION_OVERFLOW: Literal["FAIL_FAST", "BLOCK"] = Field(
        default="FAIL_FAST",
        description=(
            "What an initiating call does when CAMUNDA_SDK_INITIATION_MAX_IN_FLIGHT calls "
            "are in flight: FAIL_FAST (default) raises InitiationLimitError at once; BLOCK "
            "waits up to CAMUNDA_SDK_INITIATION_MAX_WAIT_MS for a slot, then raises it. "
            "Case-insensitive; an unknown value means FAIL_FAST."
        ),
    )
    CAMUNDA_SDK_INITIATION_MAX_WAIT_MS: int = Field(
        default=0,
        ge=0,
        description=(
            "With CAMUNDA_SDK_INITIATION_OVERFLOW=BLOCK, how long in milliseconds an "
            "initiating call waits for a slot. Default 0 (no wait). A negative or "
            "unparseable value means 0."
        ),
    )
    @field_validator(
        "CAMUNDA_SDK_INITIATION_MAX_IN_FLIGHT",
        "CAMUNDA_SDK_INITIATION_MAX_WAIT_MS",
        mode="before",
    )
    @classmethod
    def _lenient_non_negative_int(cls, v: object) -> int: ...
    @field_validator("CAMUNDA_SDK_INITIATION_OVERFLOW", mode="before")
    @classmethod
    def _lenient_overflow(cls, v: object) -> str: ...
    CAMUNDA_SDK_RETRY_UNKNOWN_OUTCOME: bool = Field(
        default=False,
        description=(
            "Also retry ordinary calls whose outcome is unknown (500, 502, 504 or "
            "another 5xx except 503, or a transport error after the request was sent) "
            "within the HTTP retry budget. Off by default: such a call may already have "
            "been applied, so it is sent once and the error is raised. Job commands "
            "and single-attempt calls (multipart uploads, activate_jobs) are not affected."
        ),
    )
    CAMUNDA_HTTP_MAX_CONNECTIONS: int | None = Field(
        default=None,
        gt=0,
        description=(
            "Maximum number of connections in the httpx connection pool (httpx default 100). "
            "When set, the SDK builds its httpx clients with "
            "``httpx.Limits(max_connections=N, max_keepalive_connections=N)``, and "
            "the async client admits at most N requests in flight (also with "
            "HTTP/2), so callers never queue inside httpx's pool. "
            "An explicit ``limits`` entry in ``httpx_args`` takes precedence over "
            "this setting."
        ),
    )
    CAMUNDA_HTTP_POOL_OVERFLOW: Literal["WAIT", "FAIL_FAST"] | None = Field(
        default=None,
        description=(
            "What the async client does with a call when all pool capacity is in use: "
            "WAIT (default) waits for capacity up to CAMUNDA_HTTP_POOL_WAIT_TIMEOUT_MS; "
            "FAIL_FAST raises PoolOverflowError (an httpx.PoolTimeout) at once."
        ),
    )
    CAMUNDA_HTTP_POOL_WAIT_TIMEOUT_MS: int | None = Field(
        default=None,
        ge=0,
        description=(
            "Deadline in milliseconds for a call waiting for pool capacity under "
            "CAMUNDA_HTTP_POOL_OVERFLOW=WAIT, after which it raises PoolOverflowError. "
            "Default: the client timeout argument (5000 when omitted)."
        ),
    )
    CAMUNDA_USER_AGENT: str | None = Field(
        default=None,
        description=(
            "Application user agent appended to the SDK ``User-Agent`` header. "
            "Every request leads with ``camunda-orchestration-sdk-python/<version>``; "
            "this value is appended after it, never replacing it."
        ),
    )
    CAMUNDA_MTLS_CERT_PATH: str | None = Field(
        default=None,
        description="Path to client certificate (PEM) for mTLS.",
    )
    CAMUNDA_MTLS_KEY_PATH: str | None = Field(
        default=None,
        description="Path to client private key (PEM) for mTLS.",
    )
    CAMUNDA_MTLS_CA_PATH: str | None = Field(
        default=None,
        description="Path to CA certificate bundle (PEM) for mTLS. Optional.",
    )
    CAMUNDA_MTLS_CERT: str | None = Field(
        default=None,
        description="Inline PEM client certificate. Overrides CAMUNDA_MTLS_CERT_PATH.",
    )
    CAMUNDA_MTLS_KEY: str | None = Field(
        default=None,
        description="Inline PEM client private key. Overrides CAMUNDA_MTLS_KEY_PATH.",
        repr=False,
    )
    CAMUNDA_MTLS_CA: str | None = Field(
        default=None,
        description="Inline PEM CA bundle. Overrides CAMUNDA_MTLS_CA_PATH.",
    )
    CAMUNDA_MTLS_KEY_PASSPHRASE: str | None = Field(
        default=None,
        description="Passphrase for encrypted private key.",
        repr=False,
    )
    @staticmethod
    def _normalize_rest_address(value: str) -> str: ...
    @model_validator(mode="after")
    def _validate_required_when(self) -> "CamundaSdkConfiguration": ...

@dataclass(frozen=True)
class ResolvedCamundaSdkConfiguration:
    effective: CamundaSdkConfiguration
    environment: CamundaSdkConfigPartial
    explicit: CamundaSdkConfigPartial | None
    def __repr__(self) -> str: ...

class ConfigurationResolver:
    _ALIAS_PAIRS: tuple[tuple[str, str, str | None], ...] = (
        ("ZEEBE_REST_ADDRESS", "CAMUNDA_REST_ADDRESS", "http://localhost:8080/v2"),
        ("CAMUNDA_CLIENT_ID", "CAMUNDA_CLIENT_AUTH_CLIENTID", None),
        ("CAMUNDA_CLIENT_SECRET", "CAMUNDA_CLIENT_AUTH_CLIENTSECRET", None),
    )
    def __init__(
        self,
        environment: CamundaSdkConfigPartial | Mapping[str, Any],
        explicit_configuration: CamundaSdkConfigPartial
        | Mapping[str, Any]
        | None = None,
    ) -> None: ...
    def resolve(self) -> ResolvedCamundaSdkConfiguration: ...
    @staticmethod
    def _filter_partial_config(
        values: Mapping[str, Any],
    ) -> CamundaSdkConfigPartial: ...
    @classmethod
    def _apply_alias_resolution(
        cls,
        merged: dict[str, Any],
        environment: Mapping[str, Any],
        explicit: Mapping[str, Any] | None,
    ) -> dict[str, Any]: ...
    @staticmethod
    def _resolve_alias_value(
        *,
        left: str,
        right: str,
        environment: Mapping[str, Any],
        explicit: Mapping[str, Any],
        default: str | None,
    ) -> Any: ...
