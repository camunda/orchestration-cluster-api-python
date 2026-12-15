import pytest


@pytest.fixture(autouse=True)
def _clear_sdk_env(monkeypatch: pytest.MonkeyPatch) -> None:  # pyright: ignore[reportUnusedFunction]
    """Acceptance tests must not depend on the developer shell environment.

    This clears any SDK-related env vars so defaults are deterministic.
    Individual tests can opt-in to env configuration with monkeypatch.setenv.
    """

    # Clear by prefix, not by a hand-kept list, so new SDK variables (e.g.
    # CAMUNDA_SDK_HTTP_RETRY_MAX_ATTEMPTS) can never leak in from the shell.
    import os

    for key in list(os.environ):
        if key.startswith(("CAMUNDA_", "ZEEBE_")):
            monkeypatch.delenv(key, raising=False)
