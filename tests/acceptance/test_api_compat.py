"""Tests for the stable-branch API compatibility checker (``scripts/api_compat.py``).

Every case starts from one baseline package shaped like the generated SDK (attrs models
with ``Unset``, an enum, a client class, module-level functions). A break case applies a
single textual mutation to it and must be reported; a compatible case must not be. The
baseline compared with itself is asserted green first, so a break case can only fail
because of its mutation.
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.skipif(
    sys.version_info < (3, 11),
    reason="stdlib overload signatures are only introspectable on Python 3.11+",
)

_SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "api_compat.py"
_spec = importlib.util.spec_from_file_location("api_compat", _SCRIPT)
assert _spec and _spec.loader
api_compat = importlib.util.module_from_spec(_spec)
sys.modules["api_compat"] = api_compat
_spec.loader.exec_module(api_compat)

PKG = "acfix"

BASELINE: dict[str, str] = {
    "__init__.py": """
        from .client import Client
        from .models import Color, RequestModel, ResultModel
        from .models.page import *
    """,
    "types.py": """
        class Unset:
            def __bool__(self) -> bool:
                return False

        UNSET: Unset = Unset()
    """,
    "models/__init__.py": """
        from .color import Color
        from .request_model import RequestModel
        from .result_model import ResultModel

        __all__ = ("Color", "RequestModel", "ResultModel")
    """,
    "models/color.py": """
        from enum import Enum

        class Color(str, Enum):
            RED = "red"
            BLUE = "blue"
    """,
    "models/page.py": """
        # No `from __future__ import annotations`: 3.14 then adds __annotate_func__.
        class Page:
            total: int
    """,
    "models/payload.py": """
        from __future__ import annotations

        from typing import TypedDict

        try:
            from typing import NotRequired
        except ImportError:
            from typing_extensions import NotRequired

        class Payload(TypedDict):
            required: str
            optional: NotRequired[str]
    """,
    "models/settings.py": """
        from __future__ import annotations

        import dataclasses

        @dataclasses.dataclass
        class Settings:
            name: str
            flag: bool = False

            @classmethod
            def from_dict(cls, data: dict[str, str]) -> Settings:
                return cls(name=data["name"])

            @staticmethod
            def default() -> Settings:
                return Settings(name="")
    """,
    "models/orphan.py": """
        from __future__ import annotations

        from typing import TypedDict

        import attrs

        @attrs.define
        class Orphan:
            value: str

        class OrphanDict(TypedDict):
            key: int
    """,
    "models/request_model.py": """
        from __future__ import annotations

        import attrs

        from ..types import UNSET, Unset

        @attrs.define
        class RequestModel:
            name: str
            limit: int | None = None
            color: Color | Unset = UNSET

            @classmethod
            def from_dict(cls, src_dict: dict[str, object]) -> RequestModel:
                return cls(name=str(src_dict["name"]))

        from .color import Color
    """,
    "models/result_model.py": """
        from __future__ import annotations

        from typing import TYPE_CHECKING

        import attrs

        from ..types import UNSET, Unset

        if TYPE_CHECKING:
            from .color import Color

        @attrs.define
        class ResultModel:
            name: str
            count: int
            color: Color
            tags: list[str] | Unset = UNSET
    """,
    "client.py": """
        from __future__ import annotations

        from collections.abc import AsyncIterator, Sequence
        from typing import Generic, Protocol, TypeVar, overload

        from .models.request_model import RequestModel
        from .models.result_model import ResultModel
        from .models.page import Page
        from .models.payload import Payload
        from .models.settings import Settings

        T = TypeVar("T")
        B = TypeVar("B", bound=str | bytes)
        C = TypeVar("C", str, bytes, int)

        DEFAULT_LIMIT = 10

        class AuthProvider(Protocol):
            def headers(self) -> dict[str, str]: ...

        class ApiError(Exception):
            def __init__(self, status_code: int, content: bytes) -> None:
                self.status_code = status_code
                self.content = content

        class NotFoundError(ApiError):
            def __init__(self, status_code: int, content: bytes, retry: bool = False) -> None:
                super().__init__(status_code, content)
                self.status_code: int = status_code

        def tag(*labels: str, label: str = "") -> None:
            pass

        class Box(Generic[T]):
            def get(self) -> T:
                raise NotImplementedError

        class GenericBase(Generic[T]):
            value: T

        class IntBox(GenericBase[int]):
            pass

        class NamedBox(IntBox):
            def __init__(self) -> None:
                self.value: int = 0

        async def stream() -> AsyncIterator[int]:
            yield 1

        class Limits:
            MAX = 10

        class OverloadedCtor:
            @overload
            def __init__(self, value: int) -> None: ...

            @overload
            def __init__(self, value: str) -> None: ...

            def __init__(self, value: int | str) -> None:
                pass

        def echo_bound(value: B) -> B:
            return value

        def echo_constraints(value: C) -> C:
            return value

        class Client:
            def int_box(self) -> IntBox:
                raise NotImplementedError

            def limits(self) -> Limits:
                raise NotImplementedError

            def submit(self, payload: Payload) -> None:
                pass

            def page(self) -> Page:
                raise NotImplementedError

            def settings(self) -> Settings:
                raise NotImplementedError

            def __enter__(self) -> Client:
                return self

            def __exit__(self, *args: object) -> None:
                pass

            async def __aenter__(self) -> Client:
                return self

            def __getitem__(self, key: str) -> ResultModel:
                raise NotImplementedError

            @overload
            def pick(self, x: int) -> int: ...

            @overload
            def pick(self, x: str) -> str: ...

            def pick(self, x: int | str) -> int | str:
                return x

            def put_all(self, items: list[str]) -> None:
                pass

            def put_seq(self, items: Sequence[str]) -> None:
                pass

            def names(self) -> list[str | None]:
                return []

            def opts(self, *args: str, **options: str) -> None:
                pass

            def deploy(
                self, files: str, tenant_id: str | None = None, region: str | None = None
            ) -> None:
                pass

            def get_thing(self, key: str, *, verbose: bool = False) -> ResultModel:
                raise NotImplementedError

            def create_thing(self, data: RequestModel) -> None:
                raise NotImplementedError

            def count(self, n: int) -> int:
                raise NotImplementedError

            def find(self, key: str) -> ResultModel | None:
                raise NotImplementedError

            async def aget(self, key: str) -> ResultModel:
                raise NotImplementedError

        def helper(x: str) -> str:
            return x
    """,
}

# (id, file, old text, new text, expected substring of one reported break)
BREAKS: list[tuple[str, str, str | None, str | None, str]] = [
    (
        "protocol-adds-varargs",
        "client.py",
        "def headers(self)",
        "def headers(self, *args: str)",
        "AuthProvider.headers: implementations must accept new parameter '*args'",
    ),
    (
        "protocol-adds-varkwargs",
        "client.py",
        "def headers(self)",
        "def headers(self, **kwargs: str)",
        "AuthProvider.headers: implementations must accept new parameter '**kwargs'",
    ),
    (
        "wildcard-reexport-removed",
        "__init__.py",
        "from .models.page import *",
        "if False:\n    from .models.page import *",
        "acfix:Page: class removed",
    ),
    (
        "inherited-declaration-overridden",
        "client.py",
        "self.value: int = 0",
        "self.value: int | None = None",
        "NamedBox.value: type widened",
    ),
    (
        "async-generator-becomes-coroutine",
        "client.py",
        "yield 1",
        "raise NotImplementedError",
        "stream: changed between sync and async",
    ),
    (
        "module-removed",
        "models/orphan.py",
        None,
        None,
        "acfix.models.orphan: module removed",
    ),
    (
        "class-removed",
        "models/orphan.py",
        "class Orphan:",
        "class Orphan2:",
        "acfix.models.orphan:Orphan: class removed",
    ),
    (
        "re-export-removed",
        "models/__init__.py",
        '"RequestModel", "ResultModel")',
        '"RequestModel")',
        "acfix.models:ResultModel: class removed",
    ),
    (
        # A package without __all__ still re-exports what it imports from the SDK.
        "re-export-removed-without-all",
        "__init__.py",
        "from .client import Client\n",
        "",
        "acfix:Client: class removed",
    ),
    (
        "subclass-reassigned-attribute-widened",
        "client.py",
        "self.status_code: int = status_code",
        "self.status_code: int | None = status_code",
        "acfix.client:NotFoundError.status_code: type widened",
    ),
    (
        # f("x", label="y") now binds label twice.
        "keyword-only-takes-args-position",
        "client.py",
        'def tag(*labels: str, label: str = "")',
        'def tag(label: str = "", *labels: str)',
        "acfix.client:tag: parameter 'label' now takes positional arguments",
    ),
    (
        "annotated-attribute-to-class-value",
        "models/page.py",
        "    total: int\n",
        "    total = None\n",
        "acfix.models.page:Page.total: type widened",
    ),
    (
        "class-value-to-annotated-attribute",
        "client.py",
        "    MAX = 10\n",
        "    MAX: int | None = None\n",
        "acfix.client:Limits.MAX: type widened",
    ),
    (
        "function-removed",
        "client.py",
        "def helper(x: str) -> str:",
        "def helper2(x: str) -> str:",
        "acfix.client:helper: function removed",
    ),
    (
        "method-removed",
        "client.py",
        "def count(self, n: int)",
        "def total(self, n: int)",
        "acfix.client:Client.count: method removed",
    ),
    (
        "result-attribute-removed",
        "models/result_model.py",
        "    count: int\n",
        "",
        "ResultModel.count: attribute removed",
    ),
    (
        "enum-member-removed",
        "models/color.py",
        '    BLUE = "blue"\n',
        "",
        "Color.BLUE: enum member removed",
    ),
    (
        "enum-value-changed",
        "models/color.py",
        'BLUE = "blue"',
        'BLUE = "navy"',
        "Color.BLUE: enum value changed",
    ),
    (
        "new-required-param",
        "client.py",
        "def get_thing(self, key: str, *,",
        "def get_thing(self, key: str, scope: str, *,",
        "Client.get_thing: new required parameter 'scope'",
    ),
    (
        "optional-param-now-required",
        "client.py",
        "verbose: bool = False",
        "verbose: bool",
        "Client.get_thing: parameter 'verbose' is now required",
    ),
    (
        "param-removed",
        "client.py",
        "def get_thing(self, key: str, *, verbose: bool = False)",
        "def get_thing(self, key: str)",
        "Client.get_thing: parameter 'verbose' removed",
    ),
    (
        "param-renamed",
        "client.py",
        "def count(self, n: int)",
        "def count(self, m: int)",
        "Client.count: parameter 'n' removed",
    ),
    (
        "param-narrowed",
        "client.py",
        "def count(self, n: int)",
        "def count(self, n: bool)",
        "Client.count: parameter 'n' no longer accepts int",
    ),
    (
        "return-widened-to-optional",
        "client.py",
        "def count(self, n: int) -> int:",
        "def count(self, n: int) -> int | None:",
        "Client.count: return type widened from int to int | None",
    ),
    (
        "return-type-changed",
        "client.py",
        "def helper(x: str) -> str:",
        "def helper(x: str) -> bytes:",
        "acfix.client:helper: return type widened from str to bytes",
    ),
    (
        "result-field-optional",
        "models/result_model.py",
        "    name: str\n",
        "    name: str | None\n",
        "ResultModel.name: type widened from str to str | None",
    ),
    (
        "result-field-unset",
        "models/result_model.py",
        "    count: int\n    color: Color\n",
        "    color: Color\n    count: int | Unset = UNSET\n",
        "ResultModel.count: type widened from int to int | Unset",
    ),
    (
        "result-nested-field-optional",
        "models/result_model.py",
        "tags: list[str] | Unset",
        "tags: list[str | None] | Unset",
        "ResultModel.tags: type widened",
    ),
    (
        "request-new-required-field",
        "models/request_model.py",
        "    name: str\n",
        "    name: str\n    extra: str\n",
        "RequestModel(): new required parameter 'extra'",
    ),
    (
        "request-field-narrowed",
        "models/request_model.py",
        "limit: int | None = None",
        "limit: int = 0",
        "RequestModel(): parameter 'limit' no longer accepts int | None",
    ),
    (
        "sync-to-async",
        "client.py",
        "    def find(self",
        "    async def find(self",
        "Client.find: changed between sync and async",
    ),
    (
        "output-defaulted-dataclass-field-widened",
        "models/settings.py",
        "flag: bool = False",
        "flag: bool | None = None",
        "Settings.flag: type widened from bool to bool | None",
    ),
    (
        "classmethod-to-instance-method",
        "models/settings.py",
        "    @classmethod\n    def from_dict(cls,",
        "    def from_dict(self,",
        "Settings.from_dict: changed from class method to instance method",
    ),
    (
        "generated-from-dict-removed",
        "models/request_model.py",
        "    @classmethod\n    def from_dict(cls, src_dict: dict[str, object]) -> RequestModel:\n"
        "        return cls(name=str(src_dict[\"name\"]))\n",
        "",
        "RequestModel.from_dict: method removed",
    ),
    (
        "staticmethod-to-instance-method",
        "models/settings.py",
        "    @staticmethod\n    def default() -> Settings:",
        "    def default(self) -> Settings:",
        "Settings.default: changed from static method to instance method",
    ),
    (
        "init-attribute-removed",
        "client.py",
        "        self.content = content\n",
        "",
        "ApiError.content: attribute removed",
    ),
    (
        "init-attribute-widened",
        "client.py",
        "self.status_code = status_code",
        "self.status_code: int | None = status_code",
        "ApiError.status_code: type widened from int to int | None",
    ),
    (
        "typevar-return-made-concrete",
        "client.py",
        "def get(self) -> T:",
        "def get(self) -> str:",
        "Box.get: return type widened from T to str",
    ),
    (
        "module-value-widened",
        "types.py",
        "UNSET: Unset = Unset()",
        "UNSET: Unset | None = Unset()",
        "acfix.types:UNSET: type widened from Unset to Unset | None",
    ),
    (
        "class-value-widened",
        "client.py",
        "MAX = 10",
        "MAX = None",
        "Limits.MAX: type widened from int to None",
    ),
    (
        "constructor-overload-removed",
        "client.py",
        "    @overload\n    def __init__(self, value: str) -> None: ...\n\n",
        "",
        "OverloadedCtor(): no longer supports the signature (value: str) -> None",
    ),
    (
        "inherited-generic-field-specialization-changed",
        "client.py",
        "class IntBox(GenericBase[int]):",
        "class IntBox(GenericBase[str]):",
        "IntBox.value: type widened from int to str",
    ),
    (
        "unannotated-module-value-changed",
        "client.py",
        "DEFAULT_LIMIT = 10",
        "DEFAULT_LIMIT = None",
        "acfix.client:DEFAULT_LIMIT: type widened from int to None",
    ),
    (
        "field-to-wider-property",
        "models/page.py",
        "class Page:\n    total: int\n",
        "class Page:\n    @property\n    def total(self) -> int | None:\n        return 0\n",
        "Page.total: type widened from int to int | None",
    ),
    (
        "field-to-method",
        "models/page.py",
        "class Page:\n    total: int\n",
        "class Page:\n    def total(self) -> int:\n        return 0\n",
        "Page.total: changed from attribute to method",
    ),
    (
        "new-keyword-param-captures-kwargs",
        "client.py",
        "def opts(self, *args: str, **options: str)",
        "def opts(self, *args: str, label: int = 0, **options: str)",
        "Client.opts: new parameter 'label' no longer accepts str passed through **options",
    ),
    (
        "new-positional-param-captures-args",
        "client.py",
        "def opts(self, *args: str, **options: str)",
        "def opts(self, first: int = 0, *args: str, **options: str)",
        "Client.opts: new parameter 'first' no longer accepts str passed through *args",
    ),
    (
        "new-parameter-binds-both-variadic-channels",
        "client.py",
        "def opts(self, *args: str, **options: str)",
        'def opts(self, first: str = "", *args: str, **options: str)',
        "Client.opts: new parameter 'first' can bind both positional and keyword arguments",
    ),
    (
        "typevar-bound-narrowed",
        "client.py",
        'B = TypeVar("B", bound=str | bytes)',
        'B = TypeVar("B", bound=str)',
        "acfix.client:echo_bound: parameter 'value' no longer accepts B",
    ),
    (
        "typevar-constraints-narrowed",
        "client.py",
        'C = TypeVar("C", str, bytes, int)',
        'C = TypeVar("C", str, bytes)',
        "acfix.client:echo_constraints: parameter 'value' no longer accepts C",
    ),
    (
        "typed-dict-notrequired-becomes-required",
        "models/payload.py",
        "optional: NotRequired[str]",
        "optional: str",
        "Payload['optional']: key is now required",
    ),
    (
        "special-method-removed",
        "client.py",
        "    def __getitem__(self, key: str)",
        "    def get_item(self, key: str)",
        "Client.__getitem__: method removed",
    ),
    (
        "async-special-method-removed",
        "client.py",
        "    async def __aenter__(self)",
        "    async def aenter(self)",
        "Client.__aenter__: method removed",
    ),
    (
        "overload-removed",
        "client.py",
        "    @overload\n    def pick(self, x: str) -> str: ...\n",
        "",
        "Client.pick: no longer supports the signature (x: str) -> str",
    ),
    (
        "overload-return-widened",
        "client.py",
        "def pick(self, x: int) -> int: ...",
        "def pick(self, x: int) -> int | None: ...",
        "Client.pick: no longer supports the signature (x: int) -> int",
    ),
    (
        "invariant-input-arg-widened",
        "client.py",
        "items: list[str]",
        "items: list[str | None]",
        "Client.put_all: parameter 'items' no longer accepts list[str]",
    ),
    (
        "invariant-output-arg-narrowed",
        "client.py",
        "def names(self) -> list[str | None]:",
        "def names(self) -> list[str]:",
        "Client.names: return type widened from list[str | None] to list[str]",
    ),
    (
        "var-positional-narrowed",
        "client.py",
        "*args: str",
        "*args: int",
        "Client.opts: parameter '*args' no longer accepts str",
    ),
    (
        "var-keyword-narrowed",
        "client.py",
        "**options: str",
        "**options: int",
        "Client.opts: parameter '**options' no longer accepts str",
    ),
    (
        "optional-param-keyword-only",
        "client.py",
        "files: str, tenant_id",
        "files: str, *, tenant_id",
        "Client.deploy: parameter 'tenant_id' can no longer be passed positionally",
    ),
    (
        "optional-params-reordered",
        "client.py",
        "tenant_id: str | None = None, region: str | None = None",
        "region: str | None = None, tenant_id: str | None = None",
        "Client.deploy: parameter 'tenant_id' moved from position 1 to 2",
    ),
]

COMPATIBLE: list[tuple[str, str, str, str]] = [
    ("orphan-field-removed", "models/orphan.py", "value: str", "pass"),
    ("orphan-key-removed", "models/orphan.py", "key: int", "pass"),
    (
        "ordinary-function-adds-variadics",
        "client.py",
        "def helper(x: str)",
        "def helper(x: str, *args: str, **kwargs: str)",
    ),
    (
        "new-function",
        "client.py",
        "def helper(x: str) -> str:",
        "def other() -> None:\n    pass\n\ndef helper(x: str) -> str:",
    ),
    (
        "new-optional-param",
        "client.py",
        "verbose: bool = False)",
        "verbose: bool = False, page: int = 1)",
    ),
    (
        "param-widened",
        "client.py",
        "def count(self, n: int)",
        "def count(self, n: int | str)",
    ),
    (
        "return-narrowed",
        "client.py",
        "-> ResultModel | None:",
        "-> ResultModel:",
    ),
    (
        "request-new-optional-field",
        "models/request_model.py",
        "    color: Color | Unset = UNSET\n",
        "    color: Color | Unset = UNSET\n    offset: int | Unset = UNSET\n",
    ),
    (
        "request-field-becomes-optional",
        "models/request_model.py",
        "    name: str\n",
        "    name: str | None = None\n",
    ),
    (
        "request-field-widened",
        "models/request_model.py",
        "limit: int | None = None",
        "limit: int | str | None = None",
    ),
    (
        "result-new-required-field",
        "models/result_model.py",
        "    color: Color\n",
        "    color: Color\n    extra: str\n",
    ),
    (
        "result-field-narrowed",
        "models/result_model.py",
        "tags: list[str] | Unset = UNSET",
        "tags: list[str] = attrs.field(factory=list)",
    ),
    (
        "new-enum-member",
        "models/color.py",
        '    BLUE = "blue"\n',
        '    BLUE = "blue"\n    GREEN = "green"\n',
    ),
    (
        # A model nothing accepts or returns only has to keep existing.
        "orphan-field-changed",
        "models/orphan.py",
        "value: str",
        "value: str | None = None",
    ),
    (
        "covariant-input-arg-widened",
        "client.py",
        "items: Sequence[str]",
        "items: Sequence[str | None]",
    ),
    (
        "new-overload",
        "client.py",
        "    def pick(self, x: int | str) -> int | str:",
        "    @overload\n    def pick(self, x: bytes) -> bytes: ...\n\n"
        "    def pick(self, x: int | str | bytes) -> int | str | bytes:",
    ),
    (
        "new-keyword-param-matching-kwargs",
        "client.py",
        "def opts(self, *args: str, **options: str)",
        'def opts(self, *args: str, label: str = "", **options: str)',
    ),
    (
        "init-attribute-added",
        "client.py",
        "        self.content = content\n",
        "        self.content = content\n        self.retryable = False\n",
    ),
    (
        "field-to-property-same-type",
        "models/page.py",
        "class Page:\n    total: int\n",
        "class Page:\n    @property\n    def total(self) -> int:\n        return 0\n",
    ),
    (
        "staticmethod-to-classmethod",
        "models/settings.py",
        "    @staticmethod\n    def default() -> Settings:\n        return Settings(name=\"\")",
        "    @classmethod\n    def default(cls) -> Settings:\n        return cls(name=\"\")",
    ),
    (
        "output-dataclass-field-gains-default",
        "models/settings.py",
        "    name: str\n",
        "    name: str = \"\"\n",
    ),
    (
        "new-special-method",
        "client.py",
        "    def __getitem__(self, key: str)",
        "    def __len__(self) -> int:\n        return 0\n\n    def __getitem__(self, key: str)",
    ),
]


def _write(root: Path, files: dict[str, str]) -> Path:
    for rel, body in files.items():
        path = root / PKG / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(body).lstrip(), encoding="utf-8")
    return root


def _mutate(file: str, old: str | None, new: str | None) -> dict[str, str]:
    files = {k: textwrap.dedent(v).lstrip() for k, v in BASELINE.items()}
    if old is None:
        del files[file]
        return files
    assert files[file].count(old) == 1, f"mutation anchor {old!r} not unique in {file}"
    files[file] = files[file].replace(old, new or "")
    return files


def _describe(root: Path) -> Any:
    return api_compat.describe_in_subprocess(root, PKG)


@pytest.fixture(scope="module")
def baseline(tmp_path_factory: pytest.TempPathFactory) -> Any:
    return _describe(_write(tmp_path_factory.mktemp("baseline"), BASELINE))


def test_baseline_is_compatible_with_itself(baseline: Any, tmp_path: Path) -> None:
    assert api_compat.find_breaks(baseline, _describe(_write(tmp_path, BASELINE))) == []


def test_equivalent_wildcard_reexport(baseline: Any, tmp_path: Path) -> None:
    files = _mutate(
        "__init__.py", "from .models import Color, RequestModel, ResultModel", "from .models import *"
    )
    assert api_compat.find_breaks(baseline, _describe(_write(tmp_path, files))) == []


def test_baseline_classifies_model_directions(baseline: Any) -> None:
    checker = api_compat.Checker(baseline, baseline)
    checker.run()
    assert checker.model_directions(f"{PKG}.models.result_model:ResultModel") == {
        api_compat.OUTPUT
    }
    assert checker.model_directions(f"{PKG}.models.request_model:RequestModel") == {
        api_compat.INPUT
    }
    assert checker.model_directions(f"{PKG}.models.orphan:Orphan") == set()


@pytest.mark.parametrize(
    ("file", "old", "new", "expected"),
    [case[1:] for case in BREAKS],
    ids=[case[0] for case in BREAKS],
)
def test_reports_break(
    baseline: Any,
    tmp_path: Path,
    file: str,
    old: str | None,
    new: str | None,
    expected: str,
) -> None:
    current = _describe(_write(tmp_path, _mutate(file, old, new)))
    breaks = api_compat.find_breaks(baseline, current)
    assert any(expected in b for b in breaks), breaks


@pytest.mark.parametrize(
    ("file", "old", "new"),
    [case[1:] for case in COMPATIBLE],
    ids=[case[0] for case in COMPATIBLE],
)
def test_accepts_compatible_change(
    baseline: Any, tmp_path: Path, file: str, old: str, new: str
) -> None:
    current = _describe(_write(tmp_path, _mutate(file, old, new)))
    assert api_compat.find_breaks(baseline, current) == []


# ---- CLI exit codes ------------------------------------------------------------------


def test_cli_exit_codes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    base = _write(tmp_path / "base", BASELINE)
    same = _write(tmp_path / "same", BASELINE)
    broken = _write(tmp_path / "broken", _mutate("client.py", "n: int) -> int:", "n: int) -> str:"))
    args = ["--package", PKG, "--baseline-dir", str(base), "--current"]

    assert api_compat.main([*args, str(same)]) == 0
    assert api_compat.main([*args, str(broken)]) == 1
    assert "Client.count: return type widened from int to str" in capsys.readouterr().out
    assert api_compat.main([*args, str(tmp_path / "missing")]) == 2


def test_cli_passes_with_notice_when_no_release_of_the_major(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        api_compat, "fetch_pypi_metadata", lambda: _metadata("11.0.0rc1")
    )
    assert api_compat.main(["--baseline-major", "11"]) == 0
    assert "::notice::" in capsys.readouterr().out
    assert api_compat.main(["--print-baseline-major", "11"]) == 0
    assert capsys.readouterr().out == "\n"


# ---- baseline resolution -------------------------------------------------------------


def _metadata(*versions: str, yanked: tuple[str, ...] = ()) -> Any:
    return {
        "releases": {
            v: [{"filename": f"x-{v}.whl", "yanked": v in yanked}] for v in versions
        }
    }


def test_latest_release_compares_numerically_and_skips_prereleases() -> None:
    meta = _metadata(
        "10.1.9", "10.1.10", "10.2.0.dev3", "10.2.0rc1", "11.0.0", "9.9.9", "10.0.0"
    )
    assert api_compat.latest_release(meta, 10) == "10.1.10"
    assert api_compat.latest_release(meta, 9) == "9.9.9"
    assert api_compat.latest_release(meta, 12) is None


def test_latest_release_skips_yanked_and_empty_releases() -> None:
    meta = _metadata("10.1.4", "10.1.5", yanked=("10.1.5",))
    meta["releases"]["10.1.6"] = []
    assert api_compat.latest_release(meta, 10) == "10.1.4"


def test_print_baseline_major(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        api_compat, "fetch_pypi_metadata", lambda: _metadata("10.1.9", "10.1.10")
    )
    assert api_compat.main(["--print-baseline-major", "10"]) == 0
    assert capsys.readouterr().out.strip() == "10.1.10"


def test_describe_output_is_json_serialisable(baseline: Any) -> None:
    assert json.loads(json.dumps(baseline)) == baseline


# ---- release gate scripts (uv, git, gh and sleep stubbed on PATH) --------------------

_SCRIPTS = _SCRIPT.parent

_STUBS = {
    "uv": """
        case "$*" in
          *--print-baseline-major*) echo 10.1.5 ;;
          *--baseline-version*) exit "${FAKE_COMPAT_RC:-1}" ;;
          *"semantic-release version --print"*) echo 10.2.0 ;;
          *"semantic-release version"*)
            n=$(( $(cat "$FAKE_STATE/releases" 2>/dev/null || echo 0) + 1 ))
            echo "$n" > "$FAKE_STATE/releases"
            if [ "$n" -eq 1 ]; then echo "Upstream branch has changed"; exit 1; fi ;;
        esac
    """,
    "git": """
        case "$1 $2" in
          "rev-parse --show-toplevel") echo "$FAKE_STATE" ;;
          "rev-parse HEAD"|"rev-parse --short"|"rev-parse --verify") echo abc123 ;;
          "rev-list --first-parent") echo abc123 ;;
          "log --first-parent") [ -z "${FAKE_GIT_LOG_FAIL:-}" ] || exit 128; echo abc123 ;;
          "log -1") echo "fix: something" ;;
          "merge-base "*) exit 1 ;;
        esac
    """,
    "gh": 'printf "%s\\n" "${FAKE_APPROVED_PRS:-}"',
    "sleep": "exit 0",
    # The wheel smoke test (`make -C <root> smoke-wheel`).
    "make": """
        echo "$*" >> "$FAKE_STATE/make-calls"
        exit "${FAKE_SMOKE_RC:-0}"
    """,
}


def _run_script(tmp_path: Path, script: str, **env: str) -> tuple[int, str]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    for name, body in _STUBS.items():
        stub = bin_dir / name
        stub.write_text("#!/usr/bin/env bash\n" + textwrap.dedent(body), encoding="utf-8")
        stub.chmod(0o755)
    full_env = {
        **os.environ,
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "FAKE_STATE": str(tmp_path),
        "RUNNER_TEMP": str(tmp_path),
        "GITHUB_REF_NAME": "stable/10",
        "GITHUB_REPOSITORY": "camunda/example",
        **env,
    }
    proc = subprocess.run(
        ["bash", str(_SCRIPTS / script), "stable/10"],
        cwd=tmp_path,
        env=full_env,
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode, proc.stdout + proc.stderr


def _releases(tmp_path: Path) -> int:
    return int((tmp_path / "releases").read_text())


@pytest.mark.parametrize(("compat_rc", "expected_rc", "releases"), [(1, 1, 1), (0, 0, 2)])
def test_release_retry_regates_the_new_branch_tip(
    tmp_path: Path, compat_rc: int, expected_rc: int, releases: int
) -> None:
    # The first attempt loses a race; the retry must not release unchecked code.
    rc, out = _run_script(
        tmp_path, "semantic-release-with-retry.sh", FAKE_COMPAT_RC=str(compat_rc)
    )
    assert (rc, _releases(tmp_path)) == (expected_rc, releases), out


@pytest.mark.parametrize(("smoke_rc", "expected_rc", "releases"), [(2, 2, 1), (0, 0, 2)])
def test_release_retry_smoke_tests_the_new_branch_tip(
    tmp_path: Path, smoke_rc: int, expected_rc: int, releases: int
) -> None:
    # A wheel built from the new tip must pass before the retry commits or tags anything.
    script = "semantic-release-with-retry.sh"
    rc, out = _run_script(
        tmp_path, script, FAKE_COMPAT_RC="0", FAKE_SMOKE_RC=str(smoke_rc)
    )
    assert (rc, _releases(tmp_path)) == (expected_rc, releases), out
    calls = (tmp_path / "make-calls").read_text().splitlines()
    assert calls == [f"-C {tmp_path} smoke-wheel"]


@pytest.mark.parametrize(
    ("mode", "expected_rc", "releases"), [("enforce", 1, 1), ("report", 0, 2)]
)
def test_release_retry_rechecks_the_security_gate_for_the_new_branch_tip(
    tmp_path: Path, mode: str, expected_rc: int, releases: int
) -> None:
    # The stubbed git reports that the new tip does not contain the gated commit.
    rc, out = _run_script(
        tmp_path,
        "semantic-release-with-retry.sh",
        FAKE_COMPAT_RC="0",
        GATED_SHA="abc123",
        SECURITY_GATE_MODE=mode,
    )
    assert (rc, _releases(tmp_path)) == (expected_rc, releases), out
    assert "the security gate checked" in out


@pytest.mark.parametrize(("git_log_fail", "expected_rc"), [("", 1), ("1", 2)])
def test_gate_is_a_setup_error_when_commits_cannot_be_listed(
    tmp_path: Path, git_log_fail: str, expected_rc: int
) -> None:
    rc, out = _run_script(tmp_path, "api-compat-gate.sh", FAKE_GIT_LOG_FAIL=git_log_fail)
    assert rc == expected_rc, out


@pytest.mark.parametrize("compat_rc", [0, 1, 2])
@pytest.mark.parametrize("approval", ["none", "dispatch", "label"])
def test_gate_approval_only_waives_breaks(
    tmp_path: Path, compat_rc: int, approval: str
) -> None:
    rc, out = _run_script(
        tmp_path,
        "api-compat-gate.sh",
        FAKE_COMPAT_RC=str(compat_rc),
        DISPATCH_APPROVED="true" if approval == "dispatch" else "false",
        # What `gh api .../commits/<sha>/pulls --jq ...` prints for a PR merged into the
        # release branch at HEAD.
        FAKE_APPROVED_PRS="123 stable/10 abc123" if approval == "label" else "",
    )
    expected_rc = 0 if compat_rc == 1 and approval != "none" else compat_rc
    assert rc == expected_rc, out


@pytest.mark.parametrize(
    ("workflow", "job_name"), [("api-compat.yml", "api-compat"), ("publish.yml", "release")]
)
def test_guard_jobs_use_supported_tool_python(workflow: str, job_name: str) -> None:
    import yaml

    path = _SCRIPTS.parent / ".github" / "workflows" / workflow
    job = yaml.safe_load(path.read_text())["jobs"][job_name]
    assert job["env"]["UV_PYTHON"] == "3.12"
    setup = next(step for step in job["steps"] if "setup-python@" in step.get("uses", ""))
    assert setup["with"]["python-version"] == "3.12"


# ---- check-gated-commits.sh (real git) -----------------------------------------------


def _commit(repo: Path, author: str, subject: str) -> str:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": author,
        "GIT_AUTHOR_EMAIL": "a@example.com",
        "GIT_COMMITTER_NAME": "c",
        "GIT_COMMITTER_EMAIL": "c@example.com",
    }
    subprocess.run(
        ["git", "commit", "-q", "--allow-empty", "-m", subject],
        cwd=repo,
        env=env,
        check=True,
    )
    return subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def _check_gated(repo: Path, mode: str = "enforce", **env: str) -> int:
    full_env = {**os.environ, "SECURITY_GATE_MODE": mode, **env}
    return subprocess.run(
        ["bash", str(_SCRIPTS / "check-gated-commits.sh")],
        cwd=repo,
        env=full_env,
        check=False,
    ).returncode


@pytest.mark.parametrize(
    ("recorded", "mode", "expected_rc"),
    [
        (True, "enforce", 0),
        # Author and subject are caller-controlled: only the recorded SHA counts.
        (False, "enforce", 1),
        (False, "report", 0),
    ],
)
def test_check_gated_commits_allows_only_recorded_commits(
    tmp_path: Path, recorded: bool, mode: str, expected_rc: int
) -> None:
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    gated = _commit(tmp_path, "Someone", "feat: gated change")
    regen = _commit(
        tmp_path,
        "camunda-sdk-automation[bot]",
        "chore(generation): update generated SDK [skip ci]",
    )
    allowed = regen if recorded else ""
    rc = _check_gated(tmp_path, mode, GATED_SHA=gated, ALLOWED_SHAS=allowed)
    assert rc == expected_rc


@pytest.mark.parametrize(("mode", "expected_rc"), [("enforce", 1), ("report", 0)])
def test_check_gated_commits_failures_follow_the_mode(
    tmp_path: Path, mode: str, expected_rc: int
) -> None:
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    _commit(tmp_path, "Someone", "feat: change")
    assert _check_gated(tmp_path, mode, GATED_SHA="0" * 40) == expected_rc
    assert _check_gated(tmp_path, mode) == expected_rc


def _clone_pair(tmp_path: Path) -> tuple[Path, Path]:
    """A bare remote with one commit on main, plus two clones of it."""
    remote, ours, theirs = (
        tmp_path / "remote.git",
        tmp_path / "ours",
        tmp_path / "theirs",
    )
    subprocess.run(
        ["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True
    )
    for clone in (ours, theirs):
        subprocess.run(["git", "clone", "-q", str(remote), str(clone)], check=True)
    _commit(theirs, "Someone", "feat: base")
    subprocess.run(["git", "push", "-q", "origin", "HEAD:main"], cwd=theirs, check=True)
    subprocess.run(["git", "pull", "-q", "origin", "main"], cwd=ours, check=True)
    return ours, theirs


def _commit_file(repo: Path, name: str, content: str, subject: str) -> None:
    (repo / name).write_text(content, encoding="utf-8")
    subprocess.run(["git", "add", name], cwd=repo, check=True)
    _commit(repo, "Someone", subject)


def _run_generate_step(repo: Path, step_id: str, output: Path, **env: str) -> int:
    """Run a step of publish.yml's generate job as Actions would."""
    import yaml

    workflow = _SCRIPTS.parent / ".github" / "workflows" / "publish.yml"
    steps = yaml.safe_load(workflow.read_text())["jobs"]["generate"]["steps"]
    script = next(step for step in steps if step.get("id") == step_id)["run"]
    full_env = {
        **os.environ,
        "APP_SLUG": "camunda-sdk-automation",
        "GITHUB_OUTPUT": str(output),
        "GITHUB_REF_NAME": "main",
        "GITHUB_SHA": _head(repo),
        **env,
    }
    return subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script],
        cwd=repo,
        env=full_env,
        check=False,
    ).returncode


def _head(repo: Path) -> str:
    return subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def _remote_main(repo: Path) -> str:
    return subprocess.run(
        ["git", "ls-remote", "origin", "refs/heads/main"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()[0]


def _outputs(output: Path) -> dict[str, str]:
    if not output.exists():
        return {}
    return dict(line.split("=", 1) for line in output.read_text().splitlines())


def test_regen_step_pushes_and_records_its_commit(tmp_path: Path) -> None:
    ours, _ = _clone_pair(tmp_path)
    (ours / "generated.txt").write_text("regen", encoding="utf-8")

    output = tmp_path / "github-output"
    assert _run_generate_step(ours, "regen", output) == 0
    assert _outputs(output) == {"sha": _head(ours)}
    assert _remote_main(ours) == _head(ours)


def test_regen_step_stands_down_when_the_branch_moved(tmp_path: Path) -> None:
    # The commit is never rebased onto the concurrent one, which this run's security
    # gate did not check; the run queued for that commit regenerates instead.
    ours, theirs = _clone_pair(tmp_path)
    _commit_file(theirs, "other.txt", "x", "feat: concurrent change")
    subprocess.run(["git", "push", "-q", "origin", "HEAD:main"], cwd=theirs, check=True)
    (ours / "generated.txt").write_text("regen", encoding="utf-8")

    output = tmp_path / "github-output"
    assert _run_generate_step(ours, "regen", output) == 0
    assert _outputs(output) == {"rejected": "true"}
    assert _remote_main(ours) == _head(theirs)


def test_regen_step_fails_when_the_push_fails_for_another_reason(
    tmp_path: Path,
) -> None:
    ours, _ = _clone_pair(tmp_path)
    hook = tmp_path / "remote.git" / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\necho 'declined by a ruleset' >&2\nexit 1\n")
    hook.chmod(0o755)
    (ours / "generated.txt").write_text("regen", encoding="utf-8")

    output = tmp_path / "github-output"
    assert _run_generate_step(ours, "regen", output) != 0
    assert _outputs(output) == {}


def test_regen_step_fails_when_a_hook_declines_while_the_branch_moves(
    tmp_path: Path,
) -> None:
    # A ruleset or hook rejection is a real failure even if the branch moved at the
    # same moment: it must not be mistaken for losing a push race, which would let a
    # queued successor hide it.
    ours, theirs = _clone_pair(tmp_path)
    _commit_file(theirs, "other.txt", "x", "feat: concurrent change")
    subprocess.run(["git", "push", "-q", "origin", "HEAD:refs/heads/other"], cwd=theirs, check=True)
    hook = tmp_path / "remote.git" / "hooks" / "pre-receive"
    hook.write_text(
        "#!/bin/sh\n"
        # The pushed objects are quarantined during pre-receive; the target commit
        # is already in the repository, so update the ref outside the quarantine.
        "env -u GIT_QUARANTINE_PATH git update-ref refs/heads/main refs/heads/other\n"
        "echo 'declined by a ruleset' >&2\nexit 1\n"
    )
    hook.chmod(0o755)
    (ours / "generated.txt").write_text("regen", encoding="utf-8")

    output = tmp_path / "github-output"
    assert _run_generate_step(ours, "regen", output) != 0
    assert _outputs(output) == {}
    assert _remote_main(ours) == _head(theirs)


@pytest.mark.parametrize(
    ("branch_moved", "push_rejected", "gh_stub", "expected_rc", "superseded"),
    [
        (False, "", "echo 1", 0, False),  # still at this run's commit: no lookup
        (True, "", "echo 1", 0, True),  # a run is queued for the new tip
        (True, "", "echo 0", 0, False),  # nobody will release the new tip: release blocks
        (True, "", "exit 1", 0, False),  # lookup failed: release blocks
        # The regeneration push was rejected: stand down only for a queued successor.
        (True, "true", "echo 1", 0, True),
        (True, "true", "echo 0", 1, False),
        (True, "true", "exit 1", 1, False),
    ],
)
def test_newer_run_step_stands_down_only_for_a_queued_run(
    tmp_path: Path,
    branch_moved: bool,
    push_rejected: str,
    gh_stub: str,
    expected_rc: int,
    superseded: bool,
) -> None:
    ours, theirs = _clone_pair(tmp_path)
    gated = _head(ours)
    if branch_moved:
        _commit_file(theirs, "other.txt", "x", "feat: concurrent change")
        subprocess.run(
            ["git", "push", "-q", "origin", "HEAD:main"], cwd=theirs, check=True
        )
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "gh").write_text(f"#!/usr/bin/env bash\n{gh_stub}\n")
    (bin_dir / "gh").chmod(0o755)

    output = tmp_path / "github-output"
    rc = _run_generate_step(
        ours,
        "newer_run",
        output,
        PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        GATED_SHA=gated,
        REGEN_SHA="",
        PUSH_REJECTED=push_rejected,
        GITHUB_REPOSITORY="camunda/example",
        GITHUB_RUN_ID="1",
        GITHUB_WORKFLOW_REF="camunda/example/.github/workflows/publish.yml@refs/heads/main",
    )
    assert rc == expected_rc
    assert _outputs(output) == ({"superseded": "true"} if superseded else {})


# ---- approval scope (real git; checker, generator and approval search stubbed) --------


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture
def gate_repo(tmp_path: Path) -> dict[str, Any]:
    """`before` tagged v10.1.5, then `first` and `second` (HEAD), with the gate beside a
    fake approval search; uv answers per mode and records each --baseline-dir commit."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    shas: list[str] = []
    for message in ("before", "first", "second"):
        _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", message)
        shas.append(_git(repo, "rev-parse", "HEAD"))
        if message == "before":
            _git(repo, "tag", "v10.1.5")
    scripts = repo / "scripts"
    scripts.mkdir()
    (scripts / "api-compat-gate.sh").write_text((_SCRIPTS / "api-compat-gate.sh").read_text())
    stubs = {
        scripts / "api-break-approvals.sh": 'echo "approvals $2" >> "$CALLS"\n[ -z "${APPROVALS:-}" ] || printf "%s\\n" "$APPROVALS"',
        tmp_path / "bin" / "uv": """
            case "$*" in
              *--print-baseline-major*) echo 10.1.5 ;;
              *--baseline-version*) echo release >> "$CALLS"; exit "$RC_RELEASE" ;;
              *--baseline-dir*)
                while [ "$1" != --baseline-dir ]; do shift; done
                echo "since $(git -C "${2%/generated}" rev-parse HEAD)" >> "$CALLS"
                exit "$RC_SINCE" ;;
              *generate.py*) echo "generate $PWD" >> "$CALLS" ;;
            esac
        """,
        tmp_path / "bin" / "make": 'echo "generate $2" >> "$CALLS"',
        tmp_path / "bin" / "gh": "exit 0",
    }
    for path, body in stubs.items():
        path.parent.mkdir(exist_ok=True)
        path.write_text("#!/usr/bin/env bash\n" + textwrap.dedent(body), encoding="utf-8")
        path.chmod(0o755)
    return {"repo": repo, "tmp": tmp_path, "first": shas[1], "second": shas[2]}


def _gate(ctx: dict[str, Any], **env: str) -> tuple[int, str, list[str]]:
    calls = ctx["tmp"] / "calls"
    calls.write_text("")
    proc = subprocess.run(
        ["bash", str(ctx["repo"] / "scripts" / "api-compat-gate.sh"), "stable/10"],
        cwd=ctx["repo"],
        env={
            **os.environ,
            "PATH": f"{ctx['tmp'] / 'bin'}{os.pathsep}{os.environ['PATH']}",
            "CALLS": str(calls),
            "GITHUB_REPOSITORY": "camunda/example",
            "RC_RELEASE": "1",
            "RC_SINCE": "0",
            **env,
        },
        capture_output=True,
        text=True,
        check=False,
    )
    lines = [line for line in calls.read_text().splitlines() if not line.startswith("generate")]
    return proc.returncode, proc.stdout + proc.stderr, lines


def test_gate_searches_approvals_on_the_release_branch(gate_repo: dict[str, Any]) -> None:
    rc, out, calls = _gate(gate_repo)
    assert (rc, calls) == (1, ["release", "approvals stable/10"]), out


def test_gate_approval_at_head_passes(gate_repo: dict[str, Any]) -> None:
    rc, out, calls = _gate(gate_repo, APPROVALS=f"#7 {gate_repo['second']}")
    assert (rc, calls) == (0, ["release", "approvals stable/10"]), out


def test_gate_approval_covers_the_api_up_to_its_merge(gate_repo: dict[str, Any]) -> None:
    rc, out, calls = _gate(gate_repo, APPROVALS=f"#6 {gate_repo['first']}")
    assert (rc, calls) == (0, ["release", "approvals stable/10", f"since {gate_repo['first']}"]), out


def test_gate_blocks_a_break_added_after_the_newest_approval(gate_repo: dict[str, Any]) -> None:
    rc, out, calls = _gate(gate_repo, APPROVALS=f"#6 {gate_repo['first']}", RC_SINCE="1")
    assert (rc, calls) == (1, ["release", "approvals stable/10", f"since {gate_repo['first']}"]), out
    assert "added after #6" in out


def test_gate_comparison_error_after_approval_is_a_setup_error(gate_repo: dict[str, Any]) -> None:
    assert _gate(gate_repo, APPROVALS=f"#6 {gate_repo['first']}", RC_SINCE="2")[0] == 2


def test_gate_regenerates_the_approved_commit_and_removes_it(gate_repo: dict[str, Any]) -> None:
    _gate(gate_repo, APPROVALS=f"#6 {gate_repo['first']}")
    assert any(
        line.startswith("generate ") for line in (gate_repo["tmp"] / "calls").read_text().splitlines()
    )
    assert len(_git(gate_repo["repo"], "worktree", "list").splitlines()) == 1


# ---- approval search (real git; gh answered from fixtures) ----------------------------


@pytest.fixture
def search_repo(gate_repo: dict[str, Any]) -> dict[str, Any]:
    fixtures = gate_repo["tmp"] / "pulls"
    fixtures.mkdir()
    (fixtures / "none.json").write_text("[]")
    gh = gate_repo["tmp"] / "bin" / "gh"
    gh.write_text(
        '#!/usr/bin/env bash\nset -euo pipefail\nsha="${2##*/commits/}"; sha="${sha%/pulls}"\n'
        'f="$FIXTURES/$sha.json"; [ -f "$f" ] || f="$FIXTURES/none.json"\njq -r "$4" "$f"\n'
    )
    return {**gate_repo, "fixtures": fixtures}


def _pr(number: int, base: str, merge_sha: str | None, labelled: bool = True) -> dict[str, Any]:
    return {
        "number": number,
        "merged_at": "2026-01-01T00:00:00Z" if merge_sha else None,
        "merge_commit_sha": merge_sha,
        "base": {"ref": base},
        "labels": [{"name": "api-break-approved"}] if labelled else [],
    }


def _search(ctx: dict[str, Any], **by_commit: str) -> subprocess.CompletedProcess[str]:
    for sha, body in by_commit.items():
        (ctx["fixtures"] / f"{sha}.json").write_text(body)
    return subprocess.run(
        ["bash", str(_SCRIPTS / "api-break-approvals.sh"), "v10.1.5", "stable/10"],
        cwd=ctx["repo"],
        env={
            **os.environ,
            "PATH": f"{ctx['tmp'] / 'bin'}{os.pathsep}{os.environ['PATH']}",
            "FIXTURES": str(ctx["fixtures"]),
            "GITHUB_REPOSITORY": "camunda/example",
        },
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.skipif(not shutil.which("jq"), reason="the gh stub applies --jq with jq")
@pytest.mark.parametrize(
    ("base", "merged", "labelled", "approves"),
    [
        ("stable/10", True, True, True),
        ("main", True, True, False),
        ("stable/10", False, True, False),
        ("stable/10", True, False, False),
    ],
    ids=["release-line", "other-branch", "unmerged", "unlabelled"],
)
def test_approval_search_scope(
    search_repo: dict[str, Any], base: str, merged: bool, labelled: bool, approves: bool
) -> None:
    head = search_repo["second"]
    pr = _pr(1, base, head if merged else None, labelled=labelled)
    proc = _search(search_repo, **{head: json.dumps([pr])})
    assert proc.returncode == 0, proc.stderr
    assert bool(proc.stdout.strip()) == approves, proc.stdout


@pytest.mark.skipif(not shutil.which("jq"), reason="the gh stub applies --jq with jq")
def test_approval_search_ignores_merges_outside_the_published_history(
    search_repo: dict[str, Any],
) -> None:
    # A reset or recreated release branch: the published tag is not an ancestor of HEAD.
    repo, head = search_repo["repo"], search_repo["second"]
    published = _git(
        repo, "-c", "user.name=t", "-c", "user.email=t@t",
        "commit-tree", "HEAD^{tree}", "-p", f"{search_repo['first']}^", "-m", "published",
    )
    _git(repo, "tag", "-f", "v10.1.5", published)
    proc = _search(search_repo, **{head: json.dumps([_pr(1, "stable/10", head)])})
    assert (proc.returncode, proc.stdout) == (0, ""), proc.stderr


@pytest.mark.skipif(not shutil.which("jq"), reason="the gh stub applies --jq with jq")
def test_approval_search_ignores_a_tag_reached_only_through_a_second_parent(
    search_repo: dict[str, Any],
) -> None:
    # A reset release branch that merged the published history back in: every later merge
    # descends from the tag, but none was made on the line the tag was released from.
    repo, first = search_repo["repo"], search_repo["first"]
    git = ("-c", "user.name=t", "-c", "user.email=t@t", "commit-tree", "HEAD^{tree}")
    published = _git(repo, *git, "-p", f"{first}^", "-m", "published")
    _git(repo, "tag", "-f", "v10.1.5", published)
    merged = _git(repo, *git, "-p", "HEAD", "-p", published, "-m", "merge old history")
    approved = _git(repo, *git, "-p", merged, "-m", "labelled PR")
    _git(repo, "reset", "-q", "--hard", approved)
    proc = _search(search_repo, **{approved: json.dumps([_pr(9, "stable/10", approved)])})
    assert (proc.returncode, proc.stdout) == (0, ""), proc.stderr


@pytest.mark.skipif(not shutil.which("jq"), reason="the gh stub applies --jq with jq")
def test_approval_search_lists_newest_merge_first(search_repo: dict[str, Any]) -> None:
    first, second = search_repo["first"], search_repo["second"]
    proc = _search(
        search_repo,
        **{
            first: json.dumps([_pr(6, "stable/10", first)]),
            second: json.dumps([_pr(7, "stable/10", second)]),
        },
    )
    assert proc.stdout.splitlines() == [f"#7 {second}", f"#6 {first}"], proc.stderr


@pytest.mark.skipif(not shutil.which("jq"), reason="the gh stub applies --jq with jq")
@pytest.mark.parametrize("broken", ["second", "first"])
def test_approval_search_lookup_failure_on_any_commit_is_an_error(
    search_repo: dict[str, Any], broken: str
) -> None:
    # The newest commit is looked up first; its failure must not be masked by later ones.
    assert _search(search_repo, **{search_repo[broken]: "not json"}).returncode != 0
