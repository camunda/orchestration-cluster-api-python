"""Runtime helpers injected into the generated SDK.

Do not import from ``generated/`` directly; edit this package and re-run generation.
"""

from .auth import (
    AsyncAuthProvider,
    AsyncOAuthClientCredentialsAuthProvider,
    AuthProvider,
    BasicAuthProvider,
    BearerTokenAuthProvider,
    NullAuthProvider,
    OAuthClientCredentialsAuthProvider,
    inject_auth_event_hooks,
)
from .backpressure import (
    AsyncBackpressureManager,
    BackpressureManager,
    BackpressureProfile,
    BackpressureQueueFull,
    EXEMPT_METHODS,
    is_backpressure_error,
    is_backpressure_response,
)
from .clock import (
    Clock,
    EngineClock,
    EngineClockTarget,
    LiveClock,
    ManualClock,
    live_clock,
)
from .cluster_admin_url import (
    inject_cluster_admin_url_hook,
    rewrite_cluster_admin_url,
)
from .eventual import (
    ConsistencyOptions,
    EventualConsistencyTimeoutError,
    eventual_poll,
    eventual_poll_async,
)
from .logging import (
    CamundaLogger,
    NullLogger,
    create_logger,
)
from .present_when import LeaseNotHonoredError
from .typed_variables import (
    TypedVariablesError,
    VariableDeserializationError,
    VariableMap,
    VariableScopeCollisionError,
    VariableTruncatedError,
    search_variables_as_dto_async,
    search_variables_as_dto_sync,
)

__all__ = [
    "EXEMPT_METHODS",
    "AsyncAuthProvider",
    "AsyncBackpressureManager",
    "AsyncOAuthClientCredentialsAuthProvider",
    "AuthProvider",
    "BackpressureManager",
    "BackpressureProfile",
    "BackpressureQueueFull",
    "BasicAuthProvider",
    "BearerTokenAuthProvider",
    "CamundaLogger",
    "Clock",
    "ConsistencyOptions",
    "EngineClock",
    "EngineClockTarget",
    "EventualConsistencyTimeoutError",
    "LeaseNotHonoredError",
    "LiveClock",
    "ManualClock",
    "NullAuthProvider",
    "NullLogger",
    "OAuthClientCredentialsAuthProvider",
    "TypedVariablesError",
    "VariableDeserializationError",
    "VariableMap",
    "VariableScopeCollisionError",
    "VariableTruncatedError",
    "create_logger",
    "eventual_poll",
    "eventual_poll_async",
    "inject_auth_event_hooks",
    "inject_cluster_admin_url_hook",
    "is_backpressure_error",
    "is_backpressure_response",
    "live_clock",
    "rewrite_cluster_admin_url",
    "search_variables_as_dto_async",
    "search_variables_as_dto_sync",
]
