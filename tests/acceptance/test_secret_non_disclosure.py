"""The sentinel-secret regression test required by the shared SDK policy.

A recognisable sentinel is configured as the credential, the auth success and auth
failure paths are driven with it, and the sentinel is then looked for in everything an
operator or a crash reporter can see: every log record emitted at ``trace``, every
exception raised along the way, the rendered client and auth provider, and the name and
contents of every file the SDK wrote.

Extend it when a credential gains a new place to flow. The guard at the top fails if a
credential-shaped configuration field appears that this file neither drives nor
explicitly excludes, so that is not left to memory.
"""

from __future__ import annotations

import base64
import fnmatch
import json
import logging
import sys
import traceback
from pathlib import Path
from collections.abc import Iterable, Iterator, Mapping
from typing import Any, cast

import httpx
import pytest

from camunda_orchestration_sdk import CamundaClient, errors
from camunda_orchestration_sdk.errors import UnauthorizedError
from camunda_orchestration_sdk.runtime.clock import ManualClock
from camunda_orchestration_sdk.runtime.configuration_resolver import (
    CamundaSdkConfigPartial,
    CamundaSdkConfiguration,
    ConfigurationResolver,
)


SENTINEL = "CAMUNDA-SENTINEL-SECRET-DO-NOT-LOG"

_OAUTH_URL = "http://auth.local/oauth/token"
_REST_ADDRESS = "http://api.local/v2"

#: Credential fields this file drives end to end.
_DRIVEN_CREDENTIAL_FIELDS = frozenset(
    {
        "CAMUNDA_CLIENT_SECRET",
        "CAMUNDA_CLIENT_AUTH_CLIENTSECRET",
        "CAMUNDA_BASIC_AUTH_PASSWORD",
    }
)

#: Credential fields that cannot be driven with an arbitrary sentinel: they must be
#: real PEM key material or the TLS context cannot be built at all. Their handling is
#: covered by the mTLS tests instead.
_UNDRIVABLE_CREDENTIAL_FIELDS = frozenset(
    {
        "CAMUNDA_MTLS_KEY",
        "CAMUNDA_MTLS_KEY_PASSPHRASE",
    }
)


def _structured_text(value: object) -> str:
    """``str`` of every key and leaf of a structured logging field.

    A structured sink prints a field's values with ``str`` (a JSON formatter with
    ``default=str``, a key-value renderer), which ``repr`` of the container does not
    show when a value's ``repr`` is opaque.
    """

    if isinstance(value, Mapping):
        return " ".join(
            f"{_structured_text(key)} {_structured_text(item)}"
            for key, item in cast("Mapping[object, object]", value).items()
        )
    if isinstance(value, (list, tuple, set, frozenset)):
        return " ".join(
            _structured_text(item) for item in cast("Iterable[object]", value)
        )
    # ``__format__`` (f-strings, loguru) and ``__str__`` (``default=str``) can differ.
    return format(value) + " " + str(value)


class _CapturingLogger:
    """A ``CamundaLogger`` that keeps everything, including ``trace``."""

    def __init__(self) -> None:
        self.records: list[str] = []

    @staticmethod
    def _formatted(msg: str, args: tuple[Any, ...], kwargs: dict[str, Any]) -> str:
        """The message as each family of sink would print it.

        ``%``-style as the stdlib does (including a single mapping argument for
        ``%(name)s``), and ``{}``-style as loguru and ``str.format`` do, from the
        positional and keyword arguments. Both are attempted: which one a sink applies
        is up to the sink, and a format that does not fit is reported by a real sink,
        not raised, so it is skipped here.
        """

        forms = [msg]
        if args:
            mapping = (
                args[0] if len(args) == 1 and isinstance(args[0], Mapping) else None
            )
            try:
                forms.append(msg % (mapping if mapping is not None else args))
            except (TypeError, ValueError, KeyError):
                pass
        if args or kwargs:
            try:
                forms.append(msg.format(*args, **kwargs))
            except (IndexError, KeyError, ValueError, AttributeError):
                pass
        return " | ".join(forms)

    def _record(self, level: str, msg: str, *args: Any, **kwargs: Any) -> None:
        # What a sink would print, not just what was passed in: the message with its
        # arguments applied (``str()`` of each one, which ``repr`` can hide), the
        # structured fields by ``str``, and the traceback chain for ``exc_info``. The
        # raw arguments and keyword arguments are kept as well, for sinks that record
        # them structurally.
        self.records.append(
            f"{level}: {self._formatted(msg, args, kwargs)} msg={msg!r} args={args!r}"
            f" kwargs={kwargs!r} fields={_structured_text(kwargs)}"
            + self._exception_text(kwargs.get("exc_info"))
        )

    @staticmethod
    def _exception_text(exc_info: object) -> str:
        """The traceback a sink would print for an ``exc_info`` argument."""

        if exc_info is True:
            exc_info = sys.exc_info()
        if isinstance(exc_info, BaseException):
            return "\n" + "".join(traceback.format_exception(exc_info))
        if isinstance(exc_info, tuple) and len(exc_info) == 3:
            kind, value, trace = cast(
                "tuple[type[BaseException] | None, BaseException | None, Any]", exc_info
            )
            if kind is not None:
                return "\n" + "".join(traceback.format_exception(kind, value, trace))
        return ""

    def debug(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._record("debug", msg, *args, **kwargs)

    def info(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._record("info", msg, *args, **kwargs)

    def warning(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._record("warning", msg, *args, **kwargs)

    def error(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._record("error", msg, *args, **kwargs)

    def trace(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._record("trace", msg, *args, **kwargs)


def _credential_shaped_fields() -> set[str]:
    return {
        name
        for name in CamundaSdkConfiguration.model_fields
        # ``*_PATH`` names a file on disk rather than carrying its contents.
        if not name.endswith("_PATH")
        and any(
            marker in name for marker in ("SECRET", "PASSWORD", "PASSPHRASE", "KEY")
        )
    }


def test_every_credential_field_is_either_driven_here_or_explicitly_excluded() -> None:
    assert _credential_shaped_fields() == (
        _DRIVEN_CREDENTIAL_FIELDS | _UNDRIVABLE_CREDENTIAL_FIELDS
    ), (
        "a credential field was added: drive it in this file, or add it to "
        "_UNDRIVABLE_CREDENTIAL_FIELDS with the reason"
    )


#: Every attribute a ``LogRecord`` has of its own; anything else came from ``extra=``.
_STANDARD_RECORD_ATTRIBUTES = frozenset(
    logging.LogRecord("", 0, "", 0, "", None, None).__dict__
) | {"message", "asctime"}


class _StdlibRecords(logging.Handler):
    """Every record any stdlib logger emits (httpx and httpcore log here, not through
    the injected ``CamundaLogger``), formatted the way a log sink would print it."""

    def __init__(self) -> None:
        super().__init__(level=logging.DEBUG)
        self.records: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        # ``format`` renders the exception and stack too, whatever order the handlers
        # run in; ``exc_text`` alone stays ``None`` until some formatter has run.
        # Attributes added by ``extra=``: the default formatter never prints them, a
        # JSON or key-value formatter does.
        fields = {
            key: value
            for key, value in record.__dict__.items()
            if key not in _STANDARD_RECORD_ATTRIBUTES
        }
        self.records.append(
            f"{self.format(record)} name={record.name} args={record.args!r}"
            f" fields={fields!r} {_structured_text(fields)}"
        )


_STDLIB = _StdlibRecords()


@pytest.fixture(autouse=True)
def _capture_stdlib_logging() -> Iterator[None]:
    """Capture stdlib logging at DEBUG for the duration of each test in this file."""

    root = logging.getLogger()
    previous_level = root.level
    _STDLIB.records.clear()
    root.addHandler(_STDLIB)
    root.setLevel(logging.DEBUG)
    try:
        yield
    finally:
        root.removeHandler(_STDLIB)
        root.setLevel(previous_level)
        _STDLIB.records.clear()


def _without_access_token(contents: str) -> str:
    """A token cache file's text minus its top-level ``access_token`` value.

    Anything that is not a JSON object is returned whole: an unparseable file is not
    a token cache payload, so nothing in it is exempt.
    """

    try:
        payload = json.loads(contents)
    except ValueError:
        return contents
    if not isinstance(payload, dict):
        return contents
    payload = cast("dict[str, Any]", payload)
    payload.pop("access_token", None)
    return json.dumps(payload, sort_keys=True)


class _Surfaces:
    """Everything the sentinel is asserted not to appear in."""

    def __init__(self) -> None:
        self.logger = _CapturingLogger()
        self.exceptions: list[BaseException] = []
        self.rendered: list[str] = []

    def record(self, obj: object) -> None:
        # Both renderings: a separate ``__str__`` can disclose what ``__repr__`` hides.
        self.rendered.append(f"{obj!r}")
        self.rendered.append(f"{obj!s}")
        # A client carries its effective configuration: it is a separate object with its
        # own repr, and the one ``print(client.configuration)`` or a traceback renders.
        configuration = getattr(obj, "configuration", None)
        if isinstance(configuration, CamundaSdkConfiguration):
            self.rendered.append(f"{configuration!r}")
            self.rendered.append(f"{configuration!s}")

    def record_client(self, client: Any) -> None:
        """Render the client and its auth provider, as they are right now.

        Called both before and after requests are driven: an auth provider acquires
        and caches a token while serving a request, so state that exists only after a
        request (a token, a memoized failure, a tarpit marker) is invisible to a
        snapshot taken before it.
        """

        self.record(client)
        self.record(client.auth_provider)

    def drive(self, action: Any) -> None:
        try:
            action()
        except BaseException as exc:  # every error raised is itself a surface to check
            self.exceptions.append(exc)

    def drive_expecting(
        self, action: Any, *expected: type[BaseException], match: str | None = None
    ) -> BaseException:
        """Run ``action``, require it to raise one of ``expected``, and keep the error.

        ``drive`` accepts any failure, so a fixture that is wrong (and so raises an
        unrelated decoding error) would silently stop exercising the intended path.
        """

        with pytest.raises(expected, match=match) as caught:
            action()
        self.exceptions.append(caught.value)
        return caught.value

    def drive_expecting_status(self, action: Any, status: int) -> httpx.HTTPStatusError:
        """As ``drive_expecting``, for an ``httpx.HTTPStatusError`` with ``status``."""

        raised = self.drive_expecting(action, httpx.HTTPStatusError)
        assert isinstance(raised, httpx.HTTPStatusError)
        assert raised.response.status_code == status
        return raised

    @staticmethod
    def _chain(exc: BaseException) -> list[BaseException]:
        """``exc`` and every exception its printed traceback would show."""

        seen: dict[int, BaseException] = {}
        pending: list[BaseException] = [exc]
        while pending:
            current = pending.pop()
            if id(current) in seen:  # cycle protection
                continue
            seen[id(current)] = current
            # ``from None`` only hides the context from the printed traceback; it is
            # still retained and visible to structured crash reporters, so follow it.
            if current.__cause__ is not None:
                pending.append(current.__cause__)
            if current.__context__ is not None:
                pending.append(current.__context__)
        return list(seen.values())

    def text(
        self, cache_dir: Path | None, *, contents_exempt: str | None = None
    ) -> str:
        """All observable text. File names and contents are always included, except
        that the ``access_token`` field of the JSON in a file directly in ``cache_dir``
        whose name matches the glob ``contents_exempt`` is left out (where that value is
        legitimately meant to live). Everything else in such a file is still included."""

        parts = list(self.logger.records) + list(self.rendered) + list(_STDLIB.records)
        for raised in self.exceptions:
            # The operator-visible traceback prints the whole chain, so inspect it all.
            parts.append("".join(traceback.format_exception(raised)))
            for exc in self._chain(raised):
                parts.append(f"{exc}")
                parts.append(f"{exc!r}")
                errors_of = getattr(exc, "errors", None)
                if callable(errors_of):
                    parts.extend(repr(error) for error in errors_of())
        if cache_dir is not None and cache_dir.exists():
            # Recursive: a nested cache directory is still a place a credential can land.
            for path in sorted(cache_dir.rglob("*")):
                parts.append(path.name)
                if not path.is_file():
                    continue
                contents = path.read_text(encoding="utf-8", errors="replace")
                if (
                    contents_exempt is not None
                    and path.parent == cache_dir
                    and fnmatch.fnmatch(path.name, contents_exempt)
                ):
                    contents = _without_access_token(contents)
                parts.append(contents)
        return "\n".join(parts)


def _assert_absent(surfaces: _Surfaces, cache_dir: Path | None, *values: str) -> None:
    haystack = surfaces.text(cache_dir)
    leaked = [value for value in values if value in haystack]
    assert leaked == [], f"a credential reached an observable surface: {leaked!r}"


def _assert_issued_token_absent(
    surfaces: _Surfaces, cache_dir: Path | None, token: str
) -> None:
    """The token the endpoint issued is a credential too.

    The token cache file legitimately holds it, so the contents of the token cache files
    (``oauth-token-*.json`` directly in the cache directory) are excluded only for their
    ``access_token`` field. Every other field, every other file's contents, any file
    *name* carrying it, and every log record, exception and rendering, are still checked.
    """

    haystack = surfaces.text(cache_dir, contents_exempt="oauth-token-*.json")
    assert token not in haystack, (
        "the issued access token reached an observable surface"
    )


def test_the_collector_inspects_exception_chains_and_tracebacks() -> None:
    """A secret hidden behind ``raise ... from`` or implicit context is still found."""

    def wrapped_cause() -> None:
        try:
            raise ValueError(f"upstream said {SENTINEL}")
        except ValueError as inner:
            raise RuntimeError("authentication failed") from inner

    def wrapped_context() -> None:
        try:
            raise ValueError(f"upstream said {SENTINEL}")
        except ValueError:
            raise RuntimeError("authentication failed")  # noqa: B904 - the point

    for action in (wrapped_cause, wrapped_context):
        surfaces = _Surfaces()
        surfaces.drive(action)
        with pytest.raises(AssertionError, match="credential reached"):
            _assert_absent(surfaces, None, SENTINEL)

    # ``from None`` hides the original from the traceback but keeps it in
    # ``__context__``, where structured crash reporters still read it.
    def suppressed() -> None:
        try:
            raise ValueError(f"upstream said {SENTINEL}")
        except ValueError:
            raise RuntimeError("authentication failed") from None

    surfaces = _Surfaces()
    surfaces.drive(suppressed)
    with pytest.raises(AssertionError, match="credential reached"):
        _assert_absent(surfaces, None, SENTINEL)


def test_the_collector_renders_state_that_only_exists_after_a_request() -> None:
    """A snapshot taken before a request cannot see what the request caused."""

    class Provider:
        """Leaks its token in ``repr`` and ``str`` once a request has fetched it."""

        def __init__(self) -> None:
            self.token: str | None = None

        def fetch(self) -> None:
            self.token = SENTINEL

        def __repr__(self) -> str:
            return f"Provider(token={self.token})"

        def __str__(self) -> str:
            return f"Provider with {self.token}"

    class Client:
        def __init__(self) -> None:
            self.auth_provider = Provider()

    client = Client()
    before_only = _Surfaces()
    before_only.record_client(client)
    client.auth_provider.fetch()  # the "request"
    # Mutation check: the pre-request snapshot alone misses the leak, so a test that
    # never records again after driving requests would pass over a real disclosure...
    _assert_absent(before_only, None, SENTINEL)

    # ...and recording again afterwards is what makes the collector see it.
    after = _Surfaces()
    after.rendered.extend(before_only.rendered)
    after.record_client(client)
    with pytest.raises(AssertionError, match="credential reached"):
        _assert_absent(after, None, SENTINEL)


def test_the_issued_token_check_ignores_the_cache_file_but_not_other_surfaces(
    tmp_path: Path,
) -> None:
    token = "issued-token-under-test"
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    (cache_dir / "oauth-token-abc.json").write_text(f'{{"access_token": "{token}"}}')

    # The cache file is where the token is meant to live.
    _assert_issued_token_absent(_Surfaces(), cache_dir, token)

    leaky_log = _Surfaces()
    leaky_log.logger.info(f"got {token}")
    with pytest.raises(AssertionError, match="issued access token"):
        _assert_issued_token_absent(leaky_log, cache_dir, token)

    leaky_render = _Surfaces()
    leaky_render.record(f"Provider({token})")
    with pytest.raises(AssertionError, match="issued access token"):
        _assert_issued_token_absent(leaky_render, cache_dir, token)

    leaky_exception = _Surfaces()
    leaky_exception.drive(lambda: (_ for _ in ()).throw(RuntimeError(f"bad {token}")))
    with pytest.raises(AssertionError, match="issued access token"):
        _assert_issued_token_absent(leaky_exception, cache_dir, token)

    (cache_dir / f"leak-{token}.json").write_text("{}")
    with pytest.raises(AssertionError, match="issued access token"):
        _assert_issued_token_absent(_Surfaces(), cache_dir, token)


def test_the_issued_token_exemption_covers_only_the_token_cache_files(
    tmp_path: Path,
) -> None:
    """Exempting every file under the cache directory would hide a token written into
    a diagnostics file, a tarpit marker or a nested directory."""

    token = "issued-token-under-test"
    cache_dir = tmp_path / "cache"
    (cache_dir / "nested").mkdir(parents=True)
    (cache_dir / "oauth-token-abc.json").write_text(f'{{"access_token": "{token}"}}')
    _assert_issued_token_absent(_Surfaces(), cache_dir, token)

    for stray in (
        cache_dir / "diagnostics.txt",
        cache_dir / "oauth-401-tarpit-abc.json",
        cache_dir / "nested" / "oauth-token-abc.json",
    ):
        stray.write_text(f'{{"access_token": "{token}"}}')
        with pytest.raises(AssertionError, match="issued access token"):
            _assert_issued_token_absent(_Surfaces(), cache_dir, token)
        stray.unlink()

    # Within a token cache file only the ``access_token`` field is exempt: the token
    # copied into any other field, or the file not being JSON at all, is still a leak.
    cache_file = cache_dir / "oauth-token-abc.json"
    for payload in (
        f'{{"access_token": "{token}", "debug": "{token}"}}',
        f'{{"access_token": "{token}", "nested": {{"copy": "{token}"}}}}',
        f"not json: {token}",
    ):
        cache_file.write_text(payload)
        with pytest.raises(AssertionError, match="issued access token"):
            _assert_issued_token_absent(_Surfaces(), cache_dir, token)


def test_the_collector_sees_an_exception_logged_through_stdlib() -> None:
    """``exc_text`` is only filled in once a formatter has run, so reading it off the
    record misses a traceback that a real log sink would print.

    The record is handed straight to the collector: going through a logger would let
    pytest's own handler, which runs first and formats it, fill ``exc_text`` in and so
    hide the dependence on handler order.
    """

    try:
        raise ValueError(f"upstream said {SENTINEL}")
    except ValueError:
        exc_info = sys.exc_info()
    record = logging.LogRecord(
        "camunda.test",
        logging.ERROR,
        __file__,
        1,
        "authentication failed",
        None,
        exc_info,
    )
    assert record.exc_text is None
    _STDLIB.emit(record)
    with pytest.raises(AssertionError, match="credential reached"):
        _assert_absent(_Surfaces(), None, SENTINEL)


def test_the_capturing_logger_records_what_a_stdlib_sink_would_print() -> None:
    """A real sink prints ``msg % args`` (so ``str()`` of each argument) and, for
    ``exc_info``, the whole traceback with its chain; ``repr`` of the arguments alone
    misses both."""

    class ReprHidesStrLeaks:
        def __repr__(self) -> str:
            return "<opaque>"

        def __str__(self) -> str:
            return f"rendered {SENTINEL}"

    def leaks_in_logged_text() -> _Surfaces:
        surfaces = _Surfaces()
        surfaces.logger.warning("auth failed for %s", ReprHidesStrLeaks())
        return surfaces

    def hidden_cause() -> BaseException:
        try:
            try:
                raise ValueError(f"upstream said {SENTINEL}")
            except ValueError as inner:
                raise RuntimeError("authentication failed") from inner
        except RuntimeError as outer:
            return outer

    def leaks_in_exc_info_instance() -> _Surfaces:
        surfaces = _Surfaces()
        surfaces.logger.error("authentication failed", exc_info=hidden_cause())
        return surfaces

    def leaks_in_exc_info_true() -> _Surfaces:
        surfaces = _Surfaces()
        try:
            raise hidden_cause()
        except RuntimeError:
            surfaces.logger.error("authentication failed", exc_info=True)
        return surfaces

    def leaks_in_exc_info_tuple() -> _Surfaces:
        surfaces = _Surfaces()
        error = hidden_cause()
        surfaces.logger.error(
            "authentication failed", exc_info=(type(error), error, error.__traceback__)
        )
        return surfaces

    for leaky in (
        leaks_in_logged_text,
        leaks_in_exc_info_instance,
        leaks_in_exc_info_true,
        leaks_in_exc_info_tuple,
    ):
        with pytest.raises(AssertionError, match="credential reached"):
            _assert_absent(leaky(), None, SENTINEL)

    # And it must not invent a leak: a message with arguments that render cleanly, and
    # an ``exc_info`` that carries no secret, are both fine.
    clean = _Surfaces()
    clean.logger.info("fetched %s from %s", "a token", "https://auth.local")
    clean.logger.error("failed", exc_info=ValueError("nothing to see"))
    clean.logger.info("not a format string: 100% done", 7)  # bad format must not raise
    _assert_absent(clean, None, SENTINEL)


class _StrOnlyLeak:
    """``repr`` hides the secret, ``str`` (and so ``format``) shows it: what a sink that
    renders with ``str``, ``format`` or a JSON ``default=str`` would print."""

    def __repr__(self) -> str:
        return "<opaque>"

    def __str__(self) -> str:
        return f"rendered {SENTINEL}"

    def __format__(self, spec: str) -> str:
        return str(self)


class _StrNotFormatLeak:
    """``repr`` and ``format`` hide the secret, only ``str`` shows it: what a JSON sink
    with ``default=str`` prints, but an f-string rendering does not."""

    def __repr__(self) -> str:
        return "<opaque>"

    def __str__(self) -> str:
        return f"rendered {SENTINEL}"

    def __format__(self, spec: str) -> str:
        return "<opaque>"


def test_the_capturing_logger_renders_brace_formatted_messages_and_structured_fields() -> (
    None
):
    """Loguru-style loggers format ``{}`` placeholders from the positional and keyword
    arguments, and structured sinks print keyword arguments (``extra=``, bound context)
    through ``str``. ``repr`` of the raw arguments misses a value whose ``repr`` is
    opaque, so each of these is a leak the collector has to see."""

    leaky = _StrOnlyLeak()
    leaks: dict[str, Any] = {
        "brace positional": lambda s: s.logger.info("token {}", leaky),
        "brace indexed": lambda s: s.logger.info("token {0}", leaky),
        "brace keyword": lambda s: s.logger.info("token {tok}", tok=leaky),
        "percent mapping": lambda s: s.logger.info("token %(tok)s", {"tok": leaky}),
        "structured keyword": lambda s: s.logger.info("authenticated", tok=leaky),
        "structured extra": lambda s: s.logger.info(
            "authenticated", extra={"tok": leaky}
        ),
        "structured nested": lambda s: s.logger.info(
            "authenticated", extra={"ctx": [{"tok": leaky}]}
        ),
        "structured key": lambda s: s.logger.info("authenticated", extra={SENTINEL: 1}),
        "structured str-only": lambda s: s.logger.info(
            "authenticated", extra={"tok": _StrNotFormatLeak()}
        ),
    }
    for name, log in leaks.items():
        surfaces = _Surfaces()
        log(surfaces)
        assert SENTINEL in surfaces.text(None), f"the collector missed: {name}"

    # And it must not invent a leak from the same shapes carrying nothing secret, or
    # raise on a message whose braces are not placeholders.
    clean = _Surfaces()
    clean.logger.info("token {}", "public")
    clean.logger.info("token {tok}", tok="public")
    clean.logger.info("token %(tok)s", {"tok": "public"})
    clean.logger.info("authenticated", extra={"tok": "public", "n": [1, {"k": "v"}]})
    clean.logger.info("literal {braces} and {0} and {", 1)
    clean.logger.info("literal {braces} with no arguments")
    _assert_absent(clean, None, SENTINEL)


def test_the_stdlib_collector_sees_structured_record_attributes() -> None:
    """``extra=`` on a stdlib record becomes an attribute that the default formatter
    never prints but a JSON or key-value formatter does."""

    logging.getLogger("camunda.test").info(
        "authenticated", extra={"tok": _StrOnlyLeak()}
    )
    with pytest.raises(AssertionError, match="credential reached"):
        _assert_absent(_Surfaces(), None, SENTINEL)


def test_the_stdlib_collector_sees_str_only_record_attributes() -> None:
    """A JSON formatter with ``default=str`` uses ``str``, which can differ from
    ``format``."""

    logging.getLogger("camunda.test").info(
        "authenticated", extra={"tok": _StrNotFormatLeak()}
    )
    with pytest.raises(AssertionError, match="credential reached"):
        _assert_absent(_Surfaces(), None, SENTINEL)


def test_the_stdlib_collector_does_not_report_standard_record_attributes() -> None:
    logging.getLogger("camunda.test").info("authenticated", extra={"tok": "public"})
    _assert_absent(_Surfaces(), None, SENTINEL)


def test_the_collector_sees_stdlib_logging() -> None:
    """httpx and httpcore log through stdlib ``logging``, not the injected logger."""

    logging.getLogger("httpx").info("HTTP Request: leaked %s", SENTINEL)
    with pytest.raises(AssertionError, match="credential reached"):
        _assert_absent(_Surfaces(), None, SENTINEL)


#: The two names the OAuth client secret is accepted under. The resolver treats them as
#: aliases and normalises both onto the effective configuration, so each OAuth test is
#: run once per name: a disclosure that depends on which name the operator used (the
#: resolver's own error messages, for one) is not reachable from the other.
_OAUTH_SECRET_FIELDS = ("CAMUNDA_CLIENT_SECRET", "CAMUNDA_CLIENT_AUTH_CLIENTSECRET")


@pytest.fixture(params=_OAUTH_SECRET_FIELDS)
def oauth_secret_field(request: pytest.FixtureRequest) -> str:
    return cast("str", request.param)


def _oauth_config(
    cache_dir: Path,
    oauth_url: str = _OAUTH_URL,
    secret_field: str = "CAMUNDA_CLIENT_SECRET",
) -> CamundaSdkConfigPartial:
    return cast(
        "CamundaSdkConfigPartial",
        {
            "CAMUNDA_REST_ADDRESS": _REST_ADDRESS,
            "CAMUNDA_AUTH_STRATEGY": "OAUTH",
            "CAMUNDA_OAUTH_URL": oauth_url,
            "CAMUNDA_TOKEN_AUDIENCE": "aud",
            "CAMUNDA_CLIENT_ID": "sentinel-client-id",
            secret_field: SENTINEL,
            "CAMUNDA_SDK_LOG_LEVEL": "trace",
            "CAMUNDA_TOKEN_CACHE_DIR": str(cache_dir),
        },
    )


_SAAS_OAUTH_URL = "https://login.cloud.camunda.io/oauth/token"


def _problem(status: int, title: str) -> dict[str, Any]:
    """A complete RFC 9457 body, so the SDK maps it to its typed exception."""

    return {
        "type": "about:blank",
        "title": title,
        "status": status,
        "detail": "synthetic failure for the non-disclosure test",
        "instance": "/v2/topology",
    }


def _token_endpoint(status: int, body: dict[str, Any]) -> Any:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(status, json=body, request=request)
        return httpx.Response(200, json={"ok": True}, request=request)

    return handler


def test_the_sentinel_survives_the_oauth_success_path(
    tmp_path: Path, oauth_secret_field: str
) -> None:
    """A token is fetched, cached to disk and used for an API call."""

    cache_dir = tmp_path / "cache"
    surfaces = _Surfaces()

    client = CamundaClient(
        configuration=_oauth_config(cache_dir, secret_field=oauth_secret_field),
        logger=surfaces.logger,
        httpx_args={
            "transport": httpx.MockTransport(
                _token_endpoint(
                    200, {"access_token": "issued-token", "expires_in": 3600}
                )
            )
        },
    )
    surfaces.record_client(client)

    # Not ``drive``: a failure after token acquisition must fail this test, not be
    # swallowed as one more exception to inspect.
    response = client.client.get_httpx_client().get("/ping")
    assert response.status_code == 200
    # Again, now that the provider holds a token: provider state after a request.
    surfaces.record_client(client)

    assert surfaces.logger.records, "the trace-level logger captured nothing to check"
    assert list(cache_dir.glob("oauth-token-*.json")), "no token was cached"
    _assert_absent(surfaces, cache_dir, SENTINEL)
    _assert_issued_token_absent(surfaces, cache_dir, "issued-token")


def test_the_sentinel_survives_the_oauth_401_path(
    tmp_path: Path, oauth_secret_field: str
) -> None:
    cache_dir = tmp_path / "cache"
    surfaces = _Surfaces()

    client = CamundaClient(
        configuration=_oauth_config(cache_dir, secret_field=oauth_secret_field),
        logger=surfaces.logger,
        # A virtual clock that never advances: the memoized 401 holds for a cooldown
        # measured on the clock, so a live one would make the repeat race a runner pause.
        clock=ManualClock(start=1000.0),
        httpx_args={
            "transport": httpx.MockTransport(
                _token_endpoint(401, {"error": "invalid_client"})
            )
        },
    )
    surfaces.record_client(client)

    first = surfaces.drive_expecting_status(
        lambda: client.client.get_httpx_client().get("/ping"), 401
    )
    # Again, to drive the memoized-401 branch as well as the first failure: the repeat
    # must be the original error, not a fresh request.
    repeat = surfaces.drive_expecting_status(
        lambda: client.client.get_httpx_client().get("/ping"), 401
    )
    assert repeat is first, "the repeat did not reuse the memoized 401"
    # Again, now that the provider holds a memoized failure.
    surfaces.record_client(client)

    _assert_absent(surfaces, cache_dir, SENTINEL)


def test_the_sentinel_survives_a_non_401_token_endpoint_failure(
    tmp_path: Path, oauth_secret_field: str
) -> None:
    cache_dir = tmp_path / "cache"
    surfaces = _Surfaces()

    client = CamundaClient(
        configuration=_oauth_config(cache_dir, secret_field=oauth_secret_field),
        logger=surfaces.logger,
        httpx_args={
            "transport": httpx.MockTransport(
                _token_endpoint(500, {"error": "server_error"})
            )
        },
    )
    surfaces.record_client(client)

    surfaces.drive_expecting_status(
        lambda: client.client.get_httpx_client().get("/ping"), 500
    )
    surfaces.record_client(client)

    _assert_absent(surfaces, cache_dir, SENTINEL)


def test_the_sentinel_survives_a_failing_api_call_with_body_logging(
    tmp_path: Path, oauth_secret_field: str
) -> None:
    """At ``trace`` the response hook logs error bodies; a hostile body is still a body."""

    cache_dir = tmp_path / "cache"
    surfaces = _Surfaces()

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(
                200,
                json={"access_token": "issued-token", "expires_in": 3600},
                request=request,
            )
        return httpx.Response(500, json=_problem(500, "INTERNAL"), request=request)

    client = CamundaClient(
        configuration=_oauth_config(cache_dir, secret_field=oauth_secret_field),
        logger=surfaces.logger,
        httpx_args={"transport": httpx.MockTransport(handler)},
    )
    surfaces.record_client(client)

    # The raw httpx call returns the 500 rather than raising; the typed call raises.
    assert client.client.get_httpx_client().get("/ping").status_code == 500
    surfaces.drive_expecting(client.get_topology, errors.InternalServerErrorError)
    surfaces.record_client(client)

    _assert_absent(surfaces, cache_dir, SENTINEL)
    _assert_issued_token_absent(surfaces, cache_dir, "issued-token")


def test_every_declared_driven_field_is_actually_driven() -> None:
    """``_DRIVEN_CREDENTIAL_FIELDS`` is a claim; the fields the tests below are
    parametrised over (plus the basic-auth password, driven by its own tests) are what
    backs it. A field declared as driven that no test sets would otherwise pass the
    completeness guard above while never reaching the SDK."""

    assert set(_OAUTH_SECRET_FIELDS) | {"CAMUNDA_BASIC_AUTH_PASSWORD"} == (
        _DRIVEN_CREDENTIAL_FIELDS
    )


def test_the_sentinel_survives_the_alias_taken_from_the_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The resolver reads the aliases from the environment as well as from the explicit
    configuration, along its own code path, so the environment is driven separately."""

    cache_dir = tmp_path / "cache"
    surfaces = _Surfaces()
    monkeypatch.setenv("CAMUNDA_CLIENT_AUTH_CLIENTSECRET", SENTINEL)
    monkeypatch.delenv("CAMUNDA_CLIENT_SECRET", raising=False)
    configuration = _oauth_config(cache_dir)
    del configuration["CAMUNDA_CLIENT_SECRET"]

    client = CamundaClient(
        configuration=configuration,
        logger=surfaces.logger,
        clock=ManualClock(start=1000.0),
        httpx_args={
            "transport": httpx.MockTransport(
                _token_endpoint(401, {"error": "invalid_client"})
            )
        },
    )
    assert client.configuration.CAMUNDA_CLIENT_SECRET == SENTINEL, (
        "the environment alias did not reach the effective configuration"
    )
    surfaces.record_client(client)
    surfaces.drive_expecting_status(
        lambda: client.client.get_httpx_client().get("/ping"), 401
    )
    surfaces.record_client(client)

    _assert_absent(surfaces, cache_dir, SENTINEL)


_BASIC_USERNAME = "sentinel-user"


def _basic_config() -> CamundaSdkConfigPartial:
    return {
        "CAMUNDA_REST_ADDRESS": _REST_ADDRESS,
        "CAMUNDA_AUTH_STRATEGY": "BASIC",
        "CAMUNDA_BASIC_AUTH_USERNAME": _BASIC_USERNAME,
        "CAMUNDA_BASIC_AUTH_PASSWORD": SENTINEL,
        "CAMUNDA_SDK_LOG_LEVEL": "trace",
    }


def _basic_authorization_value() -> str:
    return base64.b64encode(f"{_BASIC_USERNAME}:{SENTINEL}".encode("utf-8")).decode(
        "ascii"
    )


def _basic_handler() -> Any:
    """200 for the first call, then a complete 401 problem-detail body."""

    responses = iter([200, 401])

    def handler(request: httpx.Request) -> httpx.Response:
        status = next(responses, 401)
        body = {"ok": True} if status == 200 else _problem(401, "NOPE")
        return httpx.Response(status, json=body, request=request)

    return handler


def test_the_sentinel_survives_the_basic_auth_paths() -> None:
    """Basic auth has no token endpoint: success and a 401 from the API itself."""

    surfaces = _Surfaces()

    client = CamundaClient(
        configuration=_basic_config(),
        logger=surfaces.logger,
        httpx_args={"transport": httpx.MockTransport(_basic_handler())},
    )
    surfaces.record_client(client)

    assert client.client.get_httpx_client().get("/ping").status_code == 200
    surfaces.drive_expecting(client.get_topology, errors.UnauthorizedError)
    surfaces.record_client(client)

    assert surfaces.logger.records
    assert any(isinstance(exc, UnauthorizedError) for exc in surfaces.exceptions), (
        "the 401 from the API raised no UnauthorizedError"
    )
    # Neither the password nor the Authorization header that carries it.
    _assert_absent(surfaces, None, SENTINEL, _basic_authorization_value())


@pytest.mark.asyncio
async def test_the_sentinel_survives_the_async_basic_auth_paths() -> None:
    """The async client has its own HTTP logging hooks, so it is checked on its own."""

    from camunda_orchestration_sdk import CamundaAsyncClient

    surfaces = _Surfaces()

    client = CamundaAsyncClient(
        configuration=_basic_config(),
        logger=surfaces.logger,
        httpx_args={"transport": httpx.MockTransport(_basic_handler())},
    )
    surfaces.record_client(client)

    response = await client.client.get_async_httpx_client().get("/ping")
    assert response.status_code == 200
    with pytest.raises(errors.UnauthorizedError) as caught:
        await client.get_topology()
    surfaces.exceptions.append(caught.value)
    surfaces.record_client(client)

    assert surfaces.logger.records
    _assert_absent(surfaces, None, SENTINEL, _basic_authorization_value())


@pytest.mark.asyncio
async def test_the_sentinel_survives_the_async_oauth_paths(
    tmp_path: Path, oauth_secret_field: str
) -> None:
    from camunda_orchestration_sdk import CamundaAsyncClient

    cache_dir = tmp_path / "cache"
    surfaces = _Surfaces()

    client = CamundaAsyncClient(
        configuration=_oauth_config(cache_dir, secret_field=oauth_secret_field),
        logger=surfaces.logger,
        httpx_args={
            "transport": httpx.MockTransport(
                _token_endpoint(
                    200, {"access_token": "issued-token", "expires_in": 3600}
                )
            )
        },
    )
    surfaces.record_client(client)

    # The success path must actually succeed, or the failure path below would be the
    # only thing this test proves.
    response = await client.client.get_async_httpx_client().get("/ping")
    assert response.status_code == 200
    assert list(cache_dir.glob("oauth-token-*.json")), "no token was cached"
    # Again, now that the provider holds a token: provider state after a request.
    surfaces.record_client(client)

    failing = CamundaAsyncClient(
        configuration=_oauth_config(
            cache_dir / "failing", secret_field=oauth_secret_field
        ),
        logger=surfaces.logger,
        httpx_args={
            "transport": httpx.MockTransport(
                _token_endpoint(401, {"error": "invalid_client"})
            )
        },
    )
    surfaces.record_client(failing)
    with pytest.raises(httpx.HTTPStatusError) as caught:
        await failing.client.get_async_httpx_client().get("/ping")
    surfaces.exceptions.append(caught.value)
    surfaces.record_client(failing)

    _assert_absent(surfaces, cache_dir, SENTINEL)
    _assert_issued_token_absent(surfaces, cache_dir, "issued-token")


@pytest.mark.asyncio
async def test_the_sentinel_survives_the_async_oauth_401_path(
    tmp_path: Path, oauth_secret_field: str
) -> None:
    """The async provider has its own memoized-401 branch in ``aget_headers``."""

    from camunda_orchestration_sdk import CamundaAsyncClient

    cache_dir = tmp_path / "cache"
    surfaces = _Surfaces()

    client = CamundaAsyncClient(
        configuration=_oauth_config(cache_dir, secret_field=oauth_secret_field),
        logger=surfaces.logger,
        # A virtual clock that never advances, as in the sync test.
        clock=ManualClock(start=1000.0),
        httpx_args={
            "transport": httpx.MockTransport(
                _token_endpoint(401, {"error": "invalid_client"})
            )
        },
    )
    surfaces.record_client(client)

    with pytest.raises(httpx.HTTPStatusError) as first:
        await client.client.get_async_httpx_client().get("/ping")
    surfaces.exceptions.append(first.value)
    assert first.value.response.status_code == 401
    with pytest.raises(httpx.HTTPStatusError) as repeat:
        await client.client.get_async_httpx_client().get("/ping")
    surfaces.exceptions.append(repeat.value)
    assert repeat.value is first.value, "the repeat did not reuse the memoized 401"
    surfaces.record_client(client)

    _assert_absent(surfaces, cache_dir, SENTINEL)


@pytest.mark.asyncio
async def test_the_sentinel_survives_an_async_non_401_token_endpoint_failure(
    tmp_path: Path, oauth_secret_field: str
) -> None:
    from camunda_orchestration_sdk import CamundaAsyncClient

    cache_dir = tmp_path / "cache"
    surfaces = _Surfaces()

    client = CamundaAsyncClient(
        configuration=_oauth_config(cache_dir, secret_field=oauth_secret_field),
        logger=surfaces.logger,
        httpx_args={
            "transport": httpx.MockTransport(
                _token_endpoint(500, {"error": "server_error"})
            )
        },
    )
    surfaces.record_client(client)

    with pytest.raises(httpx.HTTPStatusError) as caught:
        await client.client.get_async_httpx_client().get("/ping")
    surfaces.exceptions.append(caught.value)
    assert caught.value.response.status_code == 500
    surfaces.record_client(client)

    _assert_absent(surfaces, cache_dir, SENTINEL)


@pytest.mark.asyncio
async def test_the_sentinel_survives_an_async_failing_api_call_with_body_logging(
    tmp_path: Path, oauth_secret_field: str
) -> None:
    """The async response hook logs error bodies at ``trace`` on its own code path."""

    from camunda_orchestration_sdk import CamundaAsyncClient

    cache_dir = tmp_path / "cache"
    surfaces = _Surfaces()

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(
                200,
                json={"access_token": "issued-token", "expires_in": 3600},
                request=request,
            )
        return httpx.Response(500, json=_problem(500, "INTERNAL"), request=request)

    client = CamundaAsyncClient(
        configuration=_oauth_config(cache_dir, secret_field=oauth_secret_field),
        logger=surfaces.logger,
        httpx_args={"transport": httpx.MockTransport(handler)},
    )
    surfaces.record_client(client)

    response = await client.client.get_async_httpx_client().get("/ping")
    assert response.status_code == 500
    with pytest.raises(errors.InternalServerErrorError) as caught:
        await client.get_topology()
    surfaces.exceptions.append(caught.value)
    surfaces.record_client(client)

    assert any("status=500" in record for record in surfaces.logger.records)
    _assert_absent(surfaces, cache_dir, SENTINEL)
    _assert_issued_token_absent(surfaces, cache_dir, "issued-token")


def test_the_sentinel_survives_the_saas_401_tarpit(
    tmp_path: Path, oauth_secret_field: str
) -> None:
    """The SaaS 401 writes a persistent file keyed on the secret; check it by name."""

    cache_dir = tmp_path / "cache"
    surfaces = _Surfaces()

    client = CamundaClient(
        configuration=_oauth_config(cache_dir, _SAAS_OAUTH_URL, oauth_secret_field),
        logger=surfaces.logger,
        httpx_args={
            "transport": httpx.MockTransport(
                _token_endpoint(401, {"error": "invalid_client"})
            )
        },
    )
    surfaces.record_client(client)

    surfaces.drive_expecting_status(
        lambda: client.client.get_httpx_client().get("/ping"), 401
    )
    # Again: the second call raises from the persistent tarpit rather than the endpoint.
    surfaces.drive_expecting(
        lambda: client.client.get_httpx_client().get("/ping"),
        RuntimeError,
        match="tarpitted",
    )
    surfaces.record_client(client)

    tarpits = list(cache_dir.glob("oauth-401-tarpit-*.json"))
    assert tarpits, "the SaaS 401 should have written a tarpit file"
    _assert_absent(surfaces, cache_dir, SENTINEL)


@pytest.mark.asyncio
async def test_the_sentinel_survives_the_async_saas_401_tarpit(
    tmp_path: Path, oauth_secret_field: str
) -> None:
    from camunda_orchestration_sdk import CamundaAsyncClient

    cache_dir = tmp_path / "cache"
    surfaces = _Surfaces()

    client = CamundaAsyncClient(
        configuration=_oauth_config(cache_dir, _SAAS_OAUTH_URL, oauth_secret_field),
        logger=surfaces.logger,
        httpx_args={
            "transport": httpx.MockTransport(
                _token_endpoint(401, {"error": "invalid_client"})
            )
        },
    )
    surfaces.record_client(client)

    with pytest.raises(httpx.HTTPStatusError) as caught:
        await client.client.get_async_httpx_client().get("/ping")
    surfaces.exceptions.append(caught.value)
    # Again: the second call is rejected by the persistent tarpit, a separate
    # ``RuntimeError`` branch in ``aget_headers`` that builds its own message.
    with pytest.raises(RuntimeError, match="tarpitted") as rejected:
        await client.client.get_async_httpx_client().get("/ping")
    surfaces.exceptions.append(rejected.value)
    surfaces.record_client(client)

    tarpits = list(cache_dir.glob("oauth-401-tarpit-*.json"))
    assert tarpits, "the SaaS 401 should have written a tarpit file"
    _assert_absent(surfaces, cache_dir, SENTINEL)


# --- repr()/str() of the configuration itself ----------------------------------------


def _every_credential_field() -> frozenset[str]:
    """Driven and undriven alike: rendering needs no working TLS context or key."""

    return _DRIVEN_CREDENTIAL_FIELDS | _UNDRIVABLE_CREDENTIAL_FIELDS


def _sentinel_for(field: str) -> str:
    # Prefixed with the shared sentinel so one substring check covers every field, and
    # suffixed with the field so a leak names where it came from.
    return f"{SENTINEL}-{field}"


def _all_credentials_configured() -> dict[str, Any]:
    """A configuration that sets every credential field to its own sentinel."""

    values: dict[str, Any] = {
        field: _sentinel_for(field) for field in _every_credential_field()
    }
    # The alias pair must agree, or the alias check fires before validation.
    values["CAMUNDA_CLIENT_AUTH_CLIENTSECRET"] = values["CAMUNDA_CLIENT_SECRET"]
    # A client key without a client certificate is rejected by the model's validation.
    values["CAMUNDA_MTLS_CERT"] = "-----BEGIN CERTIFICATE-----not-a-secret"
    values["CAMUNDA_CLIENT_ID"] = "sentinel-client-id"
    return values


def test_the_sentinel_survives_repr_and_str_of_the_configuration() -> None:
    """Every credential field, rendered through every configuration object."""

    surfaces = _Surfaces()
    configured = _all_credentials_configured()

    resolved = ConfigurationResolver(configured).resolve()
    surfaces.record(resolved)
    surfaces.record(resolved.effective)
    # The explicit path keeps a second raw copy of the values on the resolved object.
    explicit = ConfigurationResolver({}, cast(CamundaSdkConfigPartial, configured))
    surfaces.record(explicit.resolve())
    surfaces.record(CamundaSdkConfiguration(**configured))

    assert "sentinel-client-id" in surfaces.text(None), (
        "non-secret fields should still render, or the check proves nothing"
    )
    _assert_absent(surfaces, None, SENTINEL)


def test_the_sentinel_survives_repr_and_str_of_the_oauth_token() -> None:
    from camunda_orchestration_sdk.runtime.auth import _OAuthToken

    surfaces = _Surfaces()
    surfaces.record(_OAuthToken(access_token=SENTINEL, expires_at_epoch_s=12.0))

    _assert_absent(surfaces, None, SENTINEL)


# --- the invalid-configuration error surface -----------------------------------------


def _drive_construction(surfaces: _Surfaces, configuration: dict[str, Any]) -> None:
    """Construct both client flavours; each raise is a surface to check."""

    from camunda_orchestration_sdk import CamundaAsyncClient

    partial = cast(CamundaSdkConfigPartial, configuration)
    surfaces.drive_expecting(
        lambda: CamundaClient(configuration=partial, logger=surfaces.logger),
        ValueError,
    )
    surfaces.drive_expecting(
        lambda: CamundaAsyncClient(configuration=partial, logger=surfaces.logger),
        ValueError,
    )


def test_the_sentinel_survives_a_configuration_rejected_at_construction() -> None:
    """Fires at start-up, so its text lands in application logs and crash reporters."""

    surfaces = _Surfaces()
    configured = _all_credentials_configured()
    # Rejected: OAuth needs a client id.
    del configured["CAMUNDA_CLIENT_ID"]
    configured["CAMUNDA_AUTH_STRATEGY"] = "OAUTH"

    _drive_construction(surfaces, configured)

    assert len(surfaces.exceptions) == 2, "both clients should reject the configuration"
    # The diagnosis survives redaction: the user is still told what is missing.
    assert all("CAMUNDA_CLIENT_ID" in f"{exc}" for exc in surfaces.exceptions)
    _assert_absent(surfaces, None, SENTINEL)


@pytest.mark.parametrize("source", ["explicit", "environment"])
def test_the_sentinel_survives_a_configuration_rejected_by_the_resolver(
    source: str,
) -> None:
    """The resolver raises its own errors (alias conflicts) before validation runs."""

    surfaces = _Surfaces()
    conflicting = cast(
        CamundaSdkConfigPartial,
        {
            "CAMUNDA_CLIENT_SECRET": _sentinel_for("LEFT"),
            "CAMUNDA_CLIENT_AUTH_CLIENTSECRET": _sentinel_for("RIGHT"),
        },
    )
    if source == "explicit":
        surfaces.drive_expecting(
            lambda: ConfigurationResolver({}, conflicting).resolve(),
            ValueError,
            match="CAMUNDA_CLIENT_SECRET",
        )
    else:
        surfaces.drive_expecting(
            lambda: ConfigurationResolver(conflicting).resolve(),
            ValueError,
            match="CAMUNDA_CLIENT_SECRET",
        )

    _assert_absent(surfaces, None, SENTINEL)


def test_the_sentinel_survives_a_credential_rejected_for_its_type() -> None:
    """The rejected value *is* the credential: the error cannot quote it back."""

    surfaces = _Surfaces()
    configured = {
        "CAMUNDA_AUTH_STRATEGY": "OAUTH",
        "CAMUNDA_CLIENT_ID": "sentinel-client-id",
        # Not a string, so validation rejects it; the digits stand in for the sentinel.
        "CAMUNDA_CLIENT_SECRET": 424242424242,
        "CAMUNDA_CLIENT_AUTH_CLIENTSECRET": 424242424242,
    }

    surfaces.drive_expecting(
        lambda: ConfigurationResolver(
            {}, cast(CamundaSdkConfigPartial, configured)
        ).resolve(),
        ValueError,
        match="CAMUNDA_CLIENT_SECRET",
    )
    _assert_absent(surfaces, None, "424242424242")
