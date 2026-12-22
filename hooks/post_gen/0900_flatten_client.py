import ast
import json
import os
from pathlib import Path
import re
from typing import Any, cast

from _identifier_guard import (
    safe_docstring,
    safe_dotted_import_path,
    safe_py_identifier,
)

# Methods that must bypass backpressure gating (drain work / complete execution).
_BP_EXEMPT_METHODS: frozenset[str] = frozenset(
    {"complete_job", "fail_job", "throw_job_error", "complete_user_task"}
)

# Gated methods that get exactly ONE HTTP attempt (no ordinary retry layer). The job
# worker owns the retry policy for job activation (activation-specific backoff and error
# counting), so the client wrapper must not add a second, ordinary retry layer under it.
_SINGLE_ATTEMPT_METHODS: frozenset[str] = frozenset({"activate_jobs"})

# Initiating calls fail fast on 429 / 503 with a typed BackpressureError; retrying them is
# opt-in (CAMUNDA_SDK_INITIATION_RETRY_BACKPRESSURE). Mirrors runtime http_retry.INITIATING_METHODS
# and the contract rows initiate.fail-fast / initiate.retry-backpressure (Ada #99).
_INITIATING_METHODS: frozenset[str] = frozenset(
    {
        "create_process_instance",
        "create_deployment",
        "publish_message",
        "broadcast_signal",
    }
)


def _initiating_kwargs(method_name: str) -> str:
    """Extra call_with_retry_* arguments: the unknown-outcome opt-in, plus the
    initiating-call arguments for an initiating method."""
    unknown = (
        ", retry_unknown_outcome="
        "bool(self.configuration.CAMUNDA_SDK_RETRY_UNKNOWN_OUTCOME)"
    )
    if method_name not in _INITIATING_METHODS:
        return unknown
    return (
        unknown + f', initiating="{method_name}", '
        "retry_backpressure=bool(self.configuration.CAMUNDA_SDK_INITIATION_RETRY_BACKPRESSURE), "
        "initiation_limiter=self._initiation_limiter"
    )


def _has_non_replayable_body(file_path: Path) -> bool:
    """Whether the operation sends a multipart body (possibly a one-shot stream)."""
    return ".to_multipart()" in file_path.read_text(encoding="utf-8")


def to_camel_case(snake_str: str) -> str:
    components = snake_str.split("_")
    return components[0] + "".join(x.title() for x in components[1:])


_DOCSTRING_ARGS_HEADER = re.compile(r"^\s*(?:Args|Arguments|Parameters):\s*$")
_DOCSTRING_SECTION_HEADER = re.compile(r"^\s*\w[\w ]*:\s*$")
_DOCSTRING_BODY_ARG = re.compile(r"^(\s+)body(\s*[:(])")


def _rename_body_arg_in_docstring(docstring: str | None) -> str | None:
    """Rename the ``body`` parameter to ``data`` in a docstring ``Args:`` section.

    The flattened client renames the generated ``body`` request-model parameter
    to ``data`` in the method signature, but the docstring is emitted verbatim
    and still documents ``body``. That leaves the rendered API reference showing
    both an undocumented ``data`` parameter and a documented ``body`` parameter
    that no longer exists. Rename the documented entry to match the signature.

    The rename is scoped to the ``Args:`` section (Google-style docstrings) and
    only rewrites the leading parameter-name token, so prose mentioning the word
    "body" elsewhere is untouched.
    """
    if not docstring or "body" not in docstring:
        return docstring
    lines = docstring.split("\n")
    in_args = False
    args_indent = 0
    for idx, line in enumerate(lines):
        if _DOCSTRING_ARGS_HEADER.match(line):
            in_args = True
            args_indent = len(line) - len(line.lstrip())
            continue
        if not in_args:
            continue
        if line.strip() == "":
            continue
        indent = len(line) - len(line.lstrip())
        # A section header at (or before) the Args indent ends the Args block.
        if indent <= args_indent and _DOCSTRING_SECTION_HEADER.match(line):
            break
        if _DOCSTRING_BODY_ARG.match(line):
            lines[idx] = _DOCSTRING_BODY_ARG.sub(r"\1data\2", line, count=1)
            break
    return "\n".join(lines)


ImportNode = ast.Import | ast.ImportFrom


def _build_semantic_type_map(package_path: Path) -> dict[str, str]:
    """Map snake_case param names to PascalCase semantic type names from semantic_types.py."""
    semantic_types_file = package_path / "semantic_types.py"
    if not semantic_types_file.exists():
        return {}
    with open(semantic_types_file, "r") as f:
        tree = ast.parse(f.read())
    mapping: dict[str, str] = {}
    for node in tree.body:
        # Detect class definitions that inherit from str/int/float/bool
        if isinstance(node, ast.ClassDef):
            # Check if this class inherits from a base type (str, int, float, bool)
            for base in node.bases:
                if isinstance(base, ast.Name) and base.id in {
                    "str",
                    "int",
                    "float",
                    "bool",
                }:
                    type_name = node.name
                    s1 = re.sub("(.)([A-Z][a-z]+)", r"\1_\2", type_name)
                    snake = re.sub("([a-z0-9])([A-Z])", r"\1_\2", s1).lower()
                    mapping[snake] = type_name
                    break
    return mapping


def _lift_semantic_annotations(
    func: ast.FunctionDef | ast.AsyncFunctionDef,
    semantic_type_map: dict[str, str],
    semantic_types_used: set[str],
) -> None:
    """Replace str annotations on path parameters with semantic types in-place."""
    for arg in func.args.posonlyargs + func.args.args:
        if (
            arg.annotation
            and isinstance(arg.annotation, ast.Name)
            and arg.annotation.id == "str"
            and arg.arg in semantic_type_map
        ):
            semantic_type = semantic_type_map[arg.arg]
            arg.annotation = ast.Name(id=semantic_type, ctx=ast.Load())
            semantic_types_used.add(semantic_type)


def _status_class_name(code: int) -> str:
    """Return the per-status exception class name for a given HTTP status code."""
    mapping = {
        400: "BadRequestError",
        401: "UnauthorizedError",
        402: "PaymentRequiredError",
        403: "ForbiddenError",
        404: "NotFoundError",
        405: "MethodNotAllowedError",
        408: "RequestTimeoutError",
        409: "ConflictError",
        410: "GoneError",
        412: "PreconditionFailedError",
        413: "PayloadTooLargeError",
        415: "UnsupportedMediaTypeError",
        422: "UnprocessableEntityError",
        429: "TooManyRequestsError",
        500: "InternalServerErrorError",
        501: "NotImplementedError_",
        502: "BadGatewayError",
        503: "ServiceUnavailableError",
        504: "GatewayTimeoutError",
    }
    return mapping.get(code, f"Http{code}Error")


def _extract_documented_status_codes(tree: ast.Module) -> list[int]:
    """Extract HTTP status codes from the ``_parse_response`` function in an endpoint module.

    Returns a sorted list of integer status codes that appear as ``response.status_code == <int>``
    comparisons in the function body.
    """
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "_parse_response":
            codes: list[int] = []
            for stmt in ast.walk(node):
                if (
                    isinstance(stmt, ast.Compare)
                    and len(stmt.ops) == 1
                    and isinstance(stmt.ops[0], ast.Eq)
                    and len(stmt.comparators) == 1
                    and isinstance(stmt.comparators[0], ast.Constant)
                    and isinstance(stmt.comparators[0].value, int)
                    # Only match comparisons against response.status_code
                    and isinstance(stmt.left, ast.Attribute)
                    and stmt.left.attr == "status_code"
                ):
                    codes.append(stmt.comparators[0].value)
            return sorted(codes)
    return []


def _synthesize_convenience_func(
    detailed_func: ast.FunctionDef | ast.AsyncFunctionDef,
    name: str,
    *,
    is_async: bool,
    operation_id: str,
    error_status_codes: list[int],
) -> ast.FunctionDef | ast.AsyncFunctionDef:
    """Create a synthetic ``sync`` or ``asyncio`` function from a ``*_detailed`` variant.

    The generated function mirrors the detailed variant's signature (plus ``**kwargs: Any``
    for compatibility with the flatten-client calling convention) but returns ``None``.
    Non-2xx responses raise per-status typed errors (matching the pattern emitted by
    ``0200_raise_exceptions.py``) with ``operation_id``, and a fallback ``UnexpectedStatus``
    for any undocumented status codes.
    """
    import copy

    func = copy.deepcopy(detailed_func)
    func.name = name
    # Convenience wrappers intentionally declare a None return type; callers needing
    # the full HTTP response or body should use the corresponding *_detailed function.
    func.returns = ast.Constant(value=None)

    # Build the call to the *_detailed function using only the original parameters.
    # We must do this BEFORE adding **kwargs to the signature, because kwargs must
    # NOT be forwarded to the *_detailed call.
    call_args: list[ast.keyword] = []
    for arg in func.args.args + func.args.posonlyargs:
        call_args.append(
            ast.keyword(arg=arg.arg, value=ast.Name(id=arg.arg, ctx=ast.Load()))
        )
    for arg in func.args.kwonlyargs:
        call_args.append(
            ast.keyword(arg=arg.arg, value=ast.Name(id=arg.arg, ctx=ast.Load()))
        )
    # Intentionally skip func.args.kwarg — do not forward **kwargs to *_detailed.

    # Add **kwargs: Any to match the generated convenience-function calling convention.
    # The kwargs are intentionally NOT forwarded to the *_detailed call.
    if func.args.kwarg is None:
        func.args.kwarg = ast.arg(
            arg="kwargs", annotation=ast.Name(id="Any", ctx=ast.Load())
        )

    inner_call = ast.Call(
        func=ast.Name(id=detailed_func.name, ctx=ast.Load()),
        args=[],
        keywords=call_args,
    )

    # Store the response so we can inspect the status code.
    response_var = ast.Name(id="response", ctx=ast.Store())
    if is_async:
        assign_stmt = ast.Assign(
            targets=[response_var],
            value=ast.Await(value=inner_call),
            lineno=0,
        )
    else:
        assign_stmt = ast.Assign(
            targets=[response_var],
            value=inner_call,
            lineno=0,
        )

    status_attr = ast.Attribute(
        value=ast.Name(id="response", ctx=ast.Load()),
        attr="status_code",
        ctx=ast.Load(),
    )
    content_attr = ast.Attribute(
        value=ast.Name(id="response", ctx=ast.Load()),
        attr="content",
        ctx=ast.Load(),
    )

    # Build per-status typed error branches for documented non-2xx codes,
    # matching the pattern from 0200_raise_exceptions.py.
    non_2xx_codes = [c for c in error_status_codes if c < 200 or c >= 300]
    per_status_branches: list[ast.If] = []
    for code in non_2xx_codes:
        cls_name = _status_class_name(code)
        branch = ast.If(
            test=ast.Compare(
                left=status_attr,
                ops=[ast.Eq()],
                comparators=[ast.Constant(value=code)],
            ),
            body=[
                ast.Raise(
                    exc=ast.Call(
                        func=ast.Attribute(
                            value=ast.Name(id="errors", ctx=ast.Load()),
                            attr=cls_name,
                            ctx=ast.Load(),
                        ),
                        args=[],
                        keywords=[
                            ast.keyword(arg="status_code", value=status_attr),
                            ast.keyword(arg="content", value=content_attr),
                            ast.keyword(
                                arg="operation_id",
                                value=ast.Constant(value=operation_id),
                            ),
                        ],
                    ),
                    cause=None,
                )
            ],
            orelse=[],
        )
        per_status_branches.append(branch)

    # Fallback: raise UnexpectedStatus for any other non-2xx code.
    fallback_raise = ast.Raise(
        exc=ast.Call(
            func=ast.Attribute(
                value=ast.Name(id="errors", ctx=ast.Load()),
                attr="UnexpectedStatus",
                ctx=ast.Load(),
            ),
            args=[status_attr, content_attr],
            keywords=[
                ast.keyword(
                    arg="operation_id",
                    value=ast.Constant(value=operation_id),
                ),
            ],
        ),
        cause=None,
    )

    # Assemble the if-body: per-status branches + fallback raise
    if_body: list[ast.stmt] = []
    for branch in per_status_branches:
        if_body.append(branch)
    if_body.append(fallback_raise)

    error_check = ast.If(
        test=ast.BoolOp(
            op=ast.Or(),
            values=[
                ast.Compare(
                    left=status_attr,
                    ops=[ast.Lt()],
                    comparators=[ast.Constant(value=200)],
                ),
                ast.Compare(
                    left=status_attr,
                    ops=[ast.GtE()],
                    comparators=[ast.Constant(value=300)],
                ),
            ],
        ),
        body=if_body,
        orelse=[],
    )

    # Build the Raises: docstring lines for documented error codes.
    raises_lines: list[str] = []
    for code in non_2xx_codes:
        cls_name = _status_class_name(code)
        raises_lines.append(
            f"errors.{cls_name}: If the response status code is {code}."
        )
    raises_lines.append(
        "errors.UnexpectedStatus: If the response status code is not documented."
    )
    raises_lines.append(
        "httpx.TimeoutException: If the request takes longer than Client.timeout."
    )

    # Extract summary from the original docstring (first paragraph).
    old_docstring = ast.get_docstring(detailed_func) or ""
    summary = old_docstring.split("\n\n")[0].strip() if old_docstring else name

    raises_block = "\n".join(f"        {r}" for r in raises_lines)
    new_docstring = (
        f"{summary}\n\n    Raises:\n{raises_block}\n    Returns:\n        None"
    )

    # Build function body: docstring + call + error check + return None
    body: list[ast.stmt] = [
        ast.Expr(value=ast.Constant(value=new_docstring)),
        assign_stmt,
        error_check,
        ast.Return(value=ast.Constant(value=None)),
    ]

    func.body = body

    if is_async:
        return func  # already AsyncFunctionDef
    else:
        # Convert to regular FunctionDef if needed (deep copy preserves original type)
        return func


def get_imports_and_signature(
    file_path: Path,
    package_root: Path,
) -> tuple[list[ImportNode], ast.FunctionDef | None, ast.AsyncFunctionDef | None]:
    with open(file_path, "r") as f:
        code = f.read()

    tree = ast.parse(code)

    imports: list[ImportNode] = []
    sync_func: ast.FunctionDef | None = None
    async_func: ast.AsyncFunctionDef | None = None

    sync_detailed_func: ast.FunctionDef | None = None
    async_detailed_func: ast.AsyncFunctionDef | None = None

    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            imports.append(node)
        elif isinstance(node, ast.FunctionDef) and node.name == "sync":
            sync_func = node
        elif isinstance(node, ast.AsyncFunctionDef) and node.name == "asyncio":
            async_func = node
        elif isinstance(node, ast.FunctionDef) and node.name == "sync_detailed":
            sync_detailed_func = node
        elif isinstance(node, ast.AsyncFunctionDef) and node.name == "asyncio_detailed":
            async_detailed_func = node

    # For endpoints that only have *_detailed variants (e.g. body-less 204 responses),
    # synthesize sync/asyncio functions that delegate to the detailed variant and
    # return None.  This ensures the flatten-client hook picks them up.
    synthesized_sync = False
    synthesized_async = False
    if sync_func is None and sync_detailed_func is not None:
        operation_id = file_path.stem  # e.g. "get_status"
        error_status_codes = _extract_documented_status_codes(tree)
        sync_func = cast(
            ast.FunctionDef,
            _synthesize_convenience_func(
                sync_detailed_func,
                "sync",
                is_async=False,
                operation_id=operation_id,
                error_status_codes=error_status_codes,
            ),
        )
        synthesized_sync = True
    if async_func is None and async_detailed_func is not None:
        operation_id = file_path.stem
        error_status_codes = _extract_documented_status_codes(tree)
        async_func = cast(
            ast.AsyncFunctionDef,
            _synthesize_convenience_func(
                async_detailed_func,
                "asyncio",
                is_async=True,
                operation_id=operation_id,
                error_status_codes=error_status_codes,
            ),
        )
        synthesized_async = True

    # Write synthesized convenience functions back to the endpoint module so they
    # are importable at runtime (the flatten-client does ``from ... import sync``).
    if synthesized_sync or synthesized_async:
        append_lines: list[str] = []
        if synthesized_sync and sync_func is not None:
            append_lines.append(ast.unparse(sync_func))
        if synthesized_async and async_func is not None:
            append_lines.append(ast.unparse(async_func))
        if append_lines:
            with open(file_path, "a", encoding="utf-8") as f:
                f.write("\n\n" + "\n\n".join(append_lines) + "\n")

    rel_path = file_path.relative_to(package_root)
    # depth = number of parts in parent directory
    # e.g. api/group/module.py -> api/group -> depth=2

    adjusted_imports: list[ImportNode] = []
    for node in imports:
        if isinstance(node, ast.ImportFrom) and node.level > 0:
            steps_up = node.level - 1
            current_parts = list(rel_path.parent.parts)

            if steps_up > len(current_parts):
                continue

            target_parts = current_parts[: len(current_parts) - steps_up]
            base_module = ".".join(target_parts)

            if node.module:
                if base_module:
                    final_module = f"{base_module}.{node.module}"
                else:
                    final_module = node.module
            else:
                final_module = base_module

            if final_module == "client" or (
                final_module and final_module.startswith("client.")
            ):
                continue

            new_node = ast.ImportFrom(
                module=final_module,
                names=node.names,
                level=1,
            )
            adjusted_imports.append(new_node)
        else:
            adjusted_imports.append(node)

    return adjusted_imports, sync_func, async_func


# Template for body tenant injection code.  Handles attrs model objects
# (tenant_id attribute, snake_case).
# Request bodies are typed models; dict bodies are not part of the API, so
# there is deliberately no dict branch (rebuilding a dict drops ``to_dict()``
# and crashes ``_get_kwargs`` -- issue #483).
_BODY_TENANT_INJECTION = """
        _body = _kwargs.get("body")
        _default_tenant = self.configuration.CAMUNDA_TENANT_ID or DEFAULT_TENANT_ID
        if _body is not None:
            if hasattr(_body, "tenant_id"):
                if _body.tenant_id is None or _body.tenant_id is UNSET:
                    import copy as _copy

                    _body = _copy.copy(_body)
                    _body.tenant_id = _default_tenant
                    _kwargs["body"] = _body"""


# Every operation whose request body has an optional top-level ``tenantId``
# (derived from the bundler metadata in ``_compute_body_tenant_ops``) gets the
# effective default tenant: CAMUNDA_TENANT_ID, else "<default>" (issue #482,
# matching the Camunda Java client). The runtime ``hasattr(_body, "tenant_id")``
# check makes this per union variant: a body variant without ``tenantId``
# (e.g. the by-key process-definition suspension) gets nothing.
def _body_tenant_injection_for(method_name: str) -> str:
    return _BODY_TENANT_INJECTION


# Template for body tenantIds[] injection code. Mirrors the singular tenant_id
# logic but for operations whose request body exposes an optional plural
# ``tenantIds`` array (currently job activation). The plural env var
# ``CAMUNDA_TENANT_IDS`` is resolved to ``[CAMUNDA_TENANT_ID]`` when only the
# singular form is set; with nothing configured the effective default is
# ``["<default>"]`` (matching the Camunda Java client). With
# ``tenantFilter: ASSIGNED`` the server ignores ``tenantIds``, so it is left
# untouched.
_BODY_TENANT_IDS_INJECTION = """
        _body = _kwargs.get("body")
        _default_tenant_ids = list(self.configuration.CAMUNDA_TENANT_IDS or [DEFAULT_TENANT_ID])
        if _body is not None:
            if hasattr(_body, "tenant_ids"):
                _existing = _body.tenant_ids
                _filter = getattr(_body, "tenant_filter", UNSET)
                if str(_filter) != "ASSIGNED" and (_existing is None or _existing is UNSET or (isinstance(_existing, list) and not _existing)):
                    import copy as _copy

                    _body = _copy.copy(_body)
                    _body.tenant_ids = _default_tenant_ids
                    _kwargs["body"] = _body"""


def _snake_case(op_id: str) -> str:
    """Convert a camelCase OpenAPI ``operationId`` to the snake_case method name."""
    s1 = re.sub("(.)([A-Z][a-z]+)", r"\1_\2", op_id)
    return re.sub("([a-z0-9])([A-Z])", r"\1_\2", s1).lower()


def _compute_body_tenant_ops(metadata_path: Path | None) -> set[str]:
    """Return snake_case method names for operations with optional tenantId in request body.

    Reads the ``operations`` array from ``spec-metadata.json`` (emitted by
    camunda-schema-bundler 2.5+) and selects entries where the request body has
    an optional top-level ``tenantId`` — either directly
    (``optionalTenantIdInBody``) or on at least one union variant
    (``optionalTenantIdInBodyVariants``). This replaces the SDK's own spec walk
    with the bundler's metadata (issue #489).

    These are 'tenant-as-context' operations where the SDK should inject the
    configured default tenant ID into the body when the caller does not supply one.
    Path-param tenant IDs (tenant-as-subject) are NOT included — those identify
    which tenant to operate on and must always be provided explicitly. The
    per-variant decision (a by-key variant without ``tenantId`` gets nothing) is
    made at runtime by the ``hasattr(_body, "tenant_id")`` check in the injected
    block, so only the operation *set* is needed here.
    """
    if metadata_path is None or not metadata_path.exists():
        return set()

    with open(metadata_path, "r", encoding="utf-8") as f:
        metadata: dict[str, Any] = json.load(f)

    ops: set[str] = set()
    for op in metadata.get("operations", []):
        if op.get("optionalTenantIdInBody") or op.get("optionalTenantIdInBodyVariants"):
            op_id: str = op.get("operationId", "")
            if op_id:
                ops.add(_snake_case(op_id))

    if ops:
        print(f"[flatten-client] body-tenant-injection ops ({len(ops)}): {sorted(ops)}")
    return ops


def _compute_body_tenant_ids_ops(metadata_path: Path | None) -> set[str]:
    """Return snake_case method names for operations with optional ``tenantIds[]`` in request body.

    Parallel to :func:`_compute_body_tenant_ops` but selects entries where the
    request body exposes an optional plural ``tenantIds`` array
    (``optionalTenantIdsInBody``, e.g. ``activate_jobs``). The runtime contract
    for these is the same: when the caller omits ``tenant_ids`` (or passes an
    empty list) and a default is configured via ``CAMUNDA_TENANT_IDS`` /
    ``CAMUNDA_TENANT_ID``, inject the configured tenant list so multi-tenant
    workers don't silently poll without a filter.
    """
    if metadata_path is None or not metadata_path.exists():
        return set()

    with open(metadata_path, "r", encoding="utf-8") as f:
        metadata: dict[str, Any] = json.load(f)

    ops: set[str] = set()
    for op in metadata.get("operations", []):
        if op.get("optionalTenantIdsInBody"):
            op_id: str = op.get("operationId", "")
            if op_id:
                ops.add(_snake_case(op_id))

    if ops:
        print(
            f"[flatten-client] body-tenant-ids-injection ops ({len(ops)}): {sorted(ops)}"
        )
    return ops


def _compute_eventual_ops(metadata_path: Path | None) -> dict[str, bool]:
    """Return a mapping of snake_case method name → is_get for eventually-consistent operations.

    Reads the ``operations`` array from ``spec-metadata.json`` and selects
    entries where ``eventuallyConsistent`` is ``true``.
    """
    if metadata_path is None or not metadata_path.exists():
        return {}

    with open(metadata_path, "r", encoding="utf-8") as f:
        metadata: dict[str, Any] = json.load(f)

    ops: dict[str, bool] = {}
    for op in metadata.get("operations", []):
        if not op.get("eventuallyConsistent", False):
            continue
        op_id: str = op.get("operationId", "")
        method: str = op.get("method", "").lower()
        # Convert camelCase operationId to snake_case method name
        s1 = re.sub("(.)([A-Z][a-z]+)", r"\1_\2", op_id)
        snake = re.sub("([a-z0-9])([A-Z])", r"\1_\2", s1).lower()
        ops[snake] = method == "get"

    if ops:
        print(f"[flatten-client] eventually-consistent ops: {len(ops)}")
    return ops


def generate_flat_client(package_path: Path, metadata_path: Path | None = None) -> None:
    api_dir = package_path / "api"
    if not api_dir.exists():
        print(f"API directory not found at {api_dir}")
        return

    body_tenant_ops = _compute_body_tenant_ops(metadata_path)
    body_tenant_ids_ops = _compute_body_tenant_ids_ops(metadata_path)
    eventual_ops = _compute_eventual_ops(metadata_path)

    sync_methods: list[str] = []
    async_methods: list[str] = []
    all_imports: set[str] = set()
    needed_type_names: set[str] = set()
    semantic_type_map = _build_semantic_type_map(package_path)
    semantic_types_used: set[str] = set()

    def _extract_annotation_names(node: ast.expr | None) -> set[str]:
        """Extract all Name identifiers from a type annotation AST node."""
        if node is None:
            return set()
        return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}

    for root, _dirs, files in os.walk(api_dir):
        _dirs.sort()
        for file in sorted(files):
            if file == "__init__.py" or not file.endswith(".py"):
                continue

            file_path = Path(root) / file
            imports, sync_func, async_func = get_imports_and_signature(
                file_path, package_path
            )

            for imp in imports:
                if isinstance(imp, ast.ImportFrom):
                    module = imp.module
                    names = ", ".join(
                        n.name + (f" as {n.asname}" if n.asname else "")
                        for n in imp.names
                    )
                    level = "." * imp.level
                    import_stmt = (
                        f"from {level}{module} import {names}"
                        if module
                        else f"from {level} import {names}"
                    )
                    all_imports.add(import_stmt)
                else:
                    names = ", ".join(
                        n.name + (f" as {n.asname}" if n.asname else "")
                        for n in imp.names
                    )
                    import_stmt = f"import {names}"
                    all_imports.add(import_stmt)

            rel_path = Path(root).relative_to(package_path)
            module_name = file[:-3]
            import_path = f".{'.'.join(rel_path.parts)}.{module_name}"
            method_name = module_name
            safe_py_identifier(method_name, "endpoint method name")
            # A multipart body can carry a one-shot stream (File.payload) that a
            # retry would re-send empty, so such calls get exactly one attempt.
            _single_attempt = (
                method_name in _SINGLE_ATTEMPT_METHODS
                or _has_non_replayable_body(file_path)
            )
            safe_dotted_import_path(import_path, "endpoint import path")

            # Lift path parameter annotations from str to semantic types
            for func in [f for f in [sync_func, async_func] if f is not None]:
                _lift_semantic_annotations(func, semantic_type_map, semantic_types_used)

            if sync_func:
                args = sync_func.args
                # Track type names used in annotations for TYPE_CHECKING imports
                needed_type_names.update(_extract_annotation_names(sync_func.returns))
                for _arg in args.args + args.kwonlyargs + args.posonlyargs:
                    needed_type_names.update(_extract_annotation_names(_arg.annotation))
                new_args: list[ast.arg] = []
                for arg in args.posonlyargs:
                    if arg.arg != "client":
                        new_args.append(arg)
                for arg in args.args:
                    if arg.arg != "client":
                        new_args.append(arg)

                new_kwonlyargs: list[ast.arg] = []
                new_kw_defaults: list[ast.expr | None] = []
                for arg, default in zip(
                    args.kwonlyargs, args.kw_defaults, strict=False
                ):
                    if arg.arg != "client":
                        new_kwonlyargs.append(arg)
                        new_kw_defaults.append(default)

                arg_strs: list[str] = ["self"]
                for arg in new_args:
                    arg_name = "data" if arg.arg == "body" else arg.arg
                    ann = f": {ast.unparse(arg.annotation)}" if arg.annotation else ""
                    arg_strs.append(f"{arg_name}{ann}")

                if args.vararg:
                    ann = (
                        f": {ast.unparse(args.vararg.annotation)}"
                        if args.vararg.annotation
                        else ""
                    )
                    arg_strs.append(f"*{args.vararg.arg}{ann}")
                elif new_kwonlyargs:
                    arg_strs.append("*")

                for arg, default in zip(new_kwonlyargs, new_kw_defaults, strict=False):
                    arg_name = "data" if arg.arg == "body" else arg.arg
                    ann = f": {ast.unparse(arg.annotation)}" if arg.annotation else ""
                    default_str = f" = {ast.unparse(default)}" if default else ""
                    arg_strs.append(f"{arg_name}{ann}{default_str}")

                if args.kwarg:
                    ann = (
                        f": {ast.unparse(args.kwarg.annotation)}"
                        if args.kwarg.annotation
                        else ": Any"
                    )
                    arg_strs.append(f"**{args.kwarg.arg}{ann}")
                else:
                    arg_strs.append("**kwargs: Any")

                sig_str = ", ".join(arg_strs)
                return_ann = (
                    f" -> {ast.unparse(sync_func.returns)}" if sync_func.returns else ""
                )
                docstring = _rename_body_arg_in_docstring(ast.get_docstring(sync_func))
                docstring_str = (
                    f'        """{safe_docstring(docstring)}"""\n' if docstring else ""
                )

                # Body-tenant injection: for operations where tenantId is an optional
                # field in the request body (tenant-as-context), inject the configured
                # default tenant ID into the body model when the caller omits it.
                tenant_id_injection = ""
                if method_name in body_tenant_ops:
                    tenant_id_injection += _body_tenant_injection_for(method_name)
                if method_name in body_tenant_ids_ops:
                    tenant_id_injection += _BODY_TENANT_IDS_INJECTION

                # Eventual consistency: add optional keyword-only consistency parameter
                is_eventual = method_name in eventual_ops
                attempts_expr = (
                    "1"
                    if _single_attempt
                    else "resolve_max_attempts(self.configuration.CAMUNDA_SDK_HTTP_RETRY_MAX_ATTEMPTS)"
                )
                if is_eventual:
                    # Insert consistency param before **kwargs, ensuring it is
                    # keyword-only by inserting a bare ``*`` marker if the
                    # signature does not already contain one.
                    if arg_strs[-1].startswith("**"):
                        kwargs_param = arg_strs.pop()
                        if "*" not in arg_strs and not any(
                            a.startswith("*") for a in arg_strs
                        ):
                            arg_strs.append("*")
                        arg_strs.append("consistency: ConsistencyOptions | None = None")
                        arg_strs.append(kwargs_param)
                    else:
                        if not any(a.startswith("*") for a in arg_strs):
                            arg_strs.append("*")
                        arg_strs.append("consistency: ConsistencyOptions | None = None")
                    sig_str = ", ".join(arg_strs)

                if method_name in _BP_EXEMPT_METHODS:
                    sync_methods.append(f"""
    def {method_name}({sig_str}){return_ann}:
{docstring_str}        from {import_path} import sync as {method_name}_sync
        _kwargs = locals()
        _kwargs.pop("self")
        _kwargs["client"] = self.client
        if "data" in _kwargs:
            _kwargs["body"] = _kwargs.pop("data"){tenant_id_injection}
        return {method_name}_sync(**_kwargs)
""")
                elif is_eventual:
                    is_get_str = "True" if eventual_ops[method_name] else "False"
                    sync_methods.append(f"""
    def {method_name}({sig_str}){return_ann}:
{docstring_str}        from {import_path} import sync as {method_name}_sync
        _kwargs = locals()
        _kwargs.pop("self")
        _kwargs.pop("consistency", None)
        _kwargs["client"] = self.client
        if "data" in _kwargs:
            _kwargs["body"] = _kwargs.pop("data"){tenant_id_injection}
        _start = self._clock.now()
        _deadline: float | None = None
        if consistency is not None and consistency.wait_up_to_ms > 0:
            _deadline = _start + consistency.wait_up_to_ms / 1000.0
        _attempt_no = [0]
        _budget = {attempts_expr}
        _try_no = [0]
        _kept: list[Any] = []  # result per method, not via the retry helper: see call_with_retry_sync
        def _invoke():
            # One admission permit per HTTP attempt (never held across retry backoff),
            # so a reduced concurrency cap also gates retries.
            _bp_permit = self._bp.acquire()
            try:
                # Admission may have queued past the consistency deadline: recheck before I/O
                # so no request is sent (and no success returned) outside the allowed window.
                if _deadline is not None and self._clock.now() >= _deadline:
                    raise EventualConsistencyTimeoutError(attempts=_attempt_no[0], elapsed_ms=int((self._clock.now() - _start) * 1000), operation_id="{method_name}")
                _attempt_no[0] += 1
                _try_no[0] += 1
                _kept[:] = [{method_name}_sync(**_kwargs)]
            except Exception as _bp_exc:
                # Record backpressure (and any not-applied failure that will be retried)
                # while still holding the permit, so a queued caller never wakes and
                # sends under the old concurrency cap.
                if (is_backpressure_error(_bp_exc) or (is_not_applied(_bp_exc) and _try_no[0] < _budget)) and not backpressure_recorded(_bp_exc):
                    self._bp.record_backpressure()
                    mark_backpressure_recorded(_bp_exc)
                raise
            finally:
                self._bp.release(_bp_permit)
        def _on_retry(status: int) -> None:
            if status == 429:
                self._bp.record_backpressure()
        def _on_not_applied(_exc: BaseException) -> None:
            if not backpressure_recorded(_exc):
                self._bp.record_backpressure()
        if consistency is not None and consistency.wait_up_to_ms > 0:
            try:
                def _invoke_bounded():
                    _try_no[0] = 0  # each bounded poll gets a fresh retry budget
                    call_with_retry_sync(_invoke, _budget, self._clock, self._random, _on_not_applied, deadline=_deadline{_initiating_kwargs(method_name)})
                    return _kept[-1]
                _result = eventual_poll("{method_name}", {is_get_str}, _invoke_bounded, consistency, _on_retry, self._clock, retry_rate_limited=False)
                self._bp.record_healthy_hint()
                return _result
            except Exception as _exc:
                if is_backpressure_error(_exc) and not backpressure_recorded(_exc):
                    self._bp.record_backpressure()
                raise
        try:
            call_with_retry_sync(_invoke, _budget, self._clock, self._random, _on_not_applied{_initiating_kwargs(method_name)})
            _result = _kept[-1]
            self._bp.record_healthy_hint()
            return _result
        except Exception as _exc:
            if is_backpressure_error(_exc) and not backpressure_recorded(_exc):
                self._bp.record_backpressure()
            raise
""")
                else:
                    sync_methods.append(f"""
    def {method_name}({sig_str}){return_ann}:
{docstring_str}        from {import_path} import sync as {method_name}_sync
        _kwargs = locals()
        _kwargs.pop("self")
        _kwargs["client"] = self.client
        if "data" in _kwargs:
            _kwargs["body"] = _kwargs.pop("data"){tenant_id_injection}
        def _on_not_applied(_exc: BaseException) -> None:
            if not backpressure_recorded(_exc):
                self._bp.record_backpressure()
        _budget = {attempts_expr}
        _try_no = [0]
        _kept: list[Any] = []  # result per method, not via the retry helper: see call_with_retry_sync
        def _invoke_once():
            # One admission permit per HTTP attempt (never held across retry backoff).
            _bp_permit = self._bp.acquire()
            try:
                _try_no[0] += 1
                _kept[:] = [{method_name}_sync(**_kwargs)]
            except Exception as _bp_exc:
                # Record backpressure (and any not-applied failure that will be retried)
                # while still holding the permit, so a queued caller never wakes and
                # sends under the old concurrency cap.
                if (is_backpressure_error(_bp_exc) or (is_not_applied(_bp_exc) and _try_no[0] < _budget)) and not backpressure_recorded(_bp_exc):
                    self._bp.record_backpressure()
                    mark_backpressure_recorded(_bp_exc)
                raise
            finally:
                self._bp.release(_bp_permit)
        try:
            call_with_retry_sync(_invoke_once, _budget, self._clock, self._random, _on_not_applied{_initiating_kwargs(method_name)})
            _result = _kept[-1]
            self._bp.record_healthy_hint()
            return _result
        except Exception as _exc:
            if is_backpressure_error(_exc) and not backpressure_recorded(_exc):
                self._bp.record_backpressure()
            raise
""")

            if async_func:
                args = async_func.args
                # Track type names used in annotations for TYPE_CHECKING imports
                needed_type_names.update(_extract_annotation_names(async_func.returns))
                for _arg in args.args + args.kwonlyargs + args.posonlyargs:
                    needed_type_names.update(_extract_annotation_names(_arg.annotation))
                new_args: list[ast.arg] = []
                for arg in args.posonlyargs:
                    if arg.arg != "client":
                        new_args.append(arg)
                for arg in args.args:
                    if arg.arg != "client":
                        new_args.append(arg)

                new_kwonlyargs: list[ast.arg] = []
                new_kw_defaults: list[ast.expr | None] = []
                for arg, default in zip(
                    args.kwonlyargs, args.kw_defaults, strict=False
                ):
                    if arg.arg != "client":
                        new_kwonlyargs.append(arg)
                        new_kw_defaults.append(default)

                arg_strs: list[str] = ["self"]
                for arg in new_args:
                    arg_name = "data" if arg.arg == "body" else arg.arg
                    ann = f": {ast.unparse(arg.annotation)}" if arg.annotation else ""
                    arg_strs.append(f"{arg_name}{ann}")

                if args.vararg:
                    ann = (
                        f": {ast.unparse(args.vararg.annotation)}"
                        if args.vararg.annotation
                        else ""
                    )
                    arg_strs.append(f"*{args.vararg.arg}{ann}")
                elif new_kwonlyargs:
                    arg_strs.append("*")

                for arg, default in zip(new_kwonlyargs, new_kw_defaults, strict=False):
                    arg_name = "data" if arg.arg == "body" else arg.arg
                    ann = f": {ast.unparse(arg.annotation)}" if arg.annotation else ""
                    default_str = f" = {ast.unparse(default)}" if default else ""
                    arg_strs.append(f"{arg_name}{ann}{default_str}")

                if args.kwarg:
                    ann = (
                        f": {ast.unparse(args.kwarg.annotation)}"
                        if args.kwarg.annotation
                        else ": Any"
                    )
                    arg_strs.append(f"**{args.kwarg.arg}{ann}")
                else:
                    arg_strs.append("**kwargs: Any")

                sig_str = ", ".join(arg_strs)
                return_ann = (
                    f" -> {ast.unparse(async_func.returns)}"
                    if async_func.returns
                    else ""
                )
                docstring = _rename_body_arg_in_docstring(ast.get_docstring(async_func))
                docstring_str = (
                    f'        """{safe_docstring(docstring)}"""\n' if docstring else ""
                )

                # Body-tenant injection: same logic as sync methods
                tenant_id_injection = ""
                if method_name in body_tenant_ops:
                    tenant_id_injection += _body_tenant_injection_for(method_name)
                if method_name in body_tenant_ids_ops:
                    tenant_id_injection += _BODY_TENANT_IDS_INJECTION

                # Eventual consistency: add optional keyword-only consistency parameter
                is_eventual = method_name in eventual_ops
                attempts_expr = (
                    "1"
                    if _single_attempt
                    else "resolve_max_attempts(self.configuration.CAMUNDA_SDK_HTTP_RETRY_MAX_ATTEMPTS)"
                )
                if is_eventual:
                    if arg_strs[-1].startswith("**"):
                        kwargs_param = arg_strs.pop()
                        if not any(a.startswith("*") for a in arg_strs):
                            arg_strs.append("*")
                        arg_strs.append("consistency: ConsistencyOptions | None = None")
                        arg_strs.append(kwargs_param)
                    else:
                        if not any(a.startswith("*") for a in arg_strs):
                            arg_strs.append("*")
                        arg_strs.append("consistency: ConsistencyOptions | None = None")
                    sig_str = ", ".join(arg_strs)

                if method_name in _BP_EXEMPT_METHODS:
                    async_methods.append(f"""
    async def {method_name}({sig_str}){return_ann}:
{docstring_str}        from {import_path} import asyncio as {method_name}_asyncio
        _kwargs = locals()
        _kwargs.pop("self")
        _kwargs["client"] = self.client
        if "data" in _kwargs:
            _kwargs["body"] = _kwargs.pop("data"){tenant_id_injection}
        return await {method_name}_asyncio(**_kwargs)
""")
                elif is_eventual:
                    is_get_str = "True" if eventual_ops[method_name] else "False"
                    async_methods.append(f"""
    async def {method_name}({sig_str}){return_ann}:
{docstring_str}        from {import_path} import asyncio as {method_name}_asyncio
        _kwargs = locals()
        _kwargs.pop("self")
        _kwargs.pop("consistency", None)
        _kwargs["client"] = self.client
        if "data" in _kwargs:
            _kwargs["body"] = _kwargs.pop("data"){tenant_id_injection}
        _start = self._clock.now()
        _deadline: float | None = None
        if consistency is not None and consistency.wait_up_to_ms > 0:
            _deadline = _start + consistency.wait_up_to_ms / 1000.0
        _attempt_no = [0]
        _budget = {attempts_expr}
        _try_no = [0]
        _kept: list[Any] = []  # result per method, not via the retry helper: see call_with_retry_sync
        async def _invoke():
            # One admission permit per HTTP attempt (never held across retry backoff),
            # so a reduced concurrency cap also gates retries.
            _bp_permit = await self._bp.acquire()
            try:
                # Admission may have queued past the consistency deadline: recheck before I/O
                # so no request is sent (and no success returned) outside the allowed window.
                if _deadline is not None and self._clock.now() >= _deadline:
                    raise EventualConsistencyTimeoutError(attempts=_attempt_no[0], elapsed_ms=int((self._clock.now() - _start) * 1000), operation_id="{method_name}")
                _attempt_no[0] += 1
                _try_no[0] += 1
                _kept[:] = [await {method_name}_asyncio(**_kwargs)]
            except Exception as _bp_exc:
                # Record backpressure (and any not-applied failure that will be retried)
                # while still holding the permit, so a queued caller never wakes and
                # sends under the old concurrency cap.
                if (is_backpressure_error(_bp_exc) or (is_not_applied(_bp_exc) and _try_no[0] < _budget)) and not backpressure_recorded(_bp_exc):
                    await self._bp.record_backpressure()
                    mark_backpressure_recorded(_bp_exc)
                raise
            finally:
                await self._bp.release(_bp_permit)
        def _on_retry(status: int) -> None:
            if status == 429:
                asyncio.create_task(self._bp.record_backpressure())
        async def _on_not_applied(_exc: BaseException) -> None:
            if not backpressure_recorded(_exc):
                await self._bp.record_backpressure()
        if consistency is not None and consistency.wait_up_to_ms > 0:
            try:
                async def _invoke_bounded():
                    _try_no[0] = 0  # each bounded poll gets a fresh retry budget
                    await call_with_retry_async(_invoke, _budget, self._clock, self._random, _on_not_applied, deadline=_deadline{_initiating_kwargs(method_name)})
                    return _kept[-1]
                _result = await eventual_poll_async("{method_name}", {is_get_str}, _invoke_bounded, consistency, _on_retry, self._clock, retry_rate_limited=False)
                await self._bp.record_healthy_hint()
                return _result
            except Exception as _exc:
                if is_backpressure_error(_exc) and not backpressure_recorded(_exc):
                    await self._bp.record_backpressure()
                raise
        try:
            await call_with_retry_async(_invoke, _budget, self._clock, self._random, _on_not_applied{_initiating_kwargs(method_name)})
            _result = _kept[-1]
            await self._bp.record_healthy_hint()
            return _result
        except Exception as _exc:
            if is_backpressure_error(_exc) and not backpressure_recorded(_exc):
                await self._bp.record_backpressure()
            raise
""")
                else:
                    async_methods.append(f"""
    async def {method_name}({sig_str}){return_ann}:
{docstring_str}        from {import_path} import asyncio as {method_name}_asyncio
        _kwargs = locals()
        _kwargs.pop("self")
        _kwargs["client"] = self.client
        if "data" in _kwargs:
            _kwargs["body"] = _kwargs.pop("data"){tenant_id_injection}
        async def _on_not_applied(_exc: BaseException) -> None:
            if not backpressure_recorded(_exc):
                await self._bp.record_backpressure()
        _budget = {attempts_expr}
        _try_no = [0]
        _kept: list[Any] = []  # result per method, not via the retry helper: see call_with_retry_sync
        async def _invoke_once():
            # One admission permit per HTTP attempt (never held across retry backoff).
            _bp_permit = await self._bp.acquire()
            try:
                _try_no[0] += 1
                _kept[:] = [await {method_name}_asyncio(**_kwargs)]
            except Exception as _bp_exc:
                # Record backpressure (and any not-applied failure that will be retried)
                # while still holding the permit, so a queued caller never wakes and
                # sends under the old concurrency cap.
                if (is_backpressure_error(_bp_exc) or (is_not_applied(_bp_exc) and _try_no[0] < _budget)) and not backpressure_recorded(_bp_exc):
                    await self._bp.record_backpressure()
                    mark_backpressure_recorded(_bp_exc)
                raise
            finally:
                await self._bp.release(_bp_permit)
        try:
            await call_with_retry_async(_invoke_once, _budget, self._clock, self._random, _on_not_applied{_initiating_kwargs(method_name)})
            _result = _kept[-1]
            await self._bp.record_healthy_hint()
            return _result
        except Exception as _exc:
            if is_backpressure_error(_exc) and not backpressure_recorded(_exc):
                await self._bp.record_backpressure()
            raise
""")

    # Add semantic type import for TYPE_CHECKING block
    if semantic_types_used:
        all_imports.add(
            f"from .semantic_types import {', '.join(sorted(semantic_types_used))}"
        )

    client_file = package_path / "client.py"
    if not client_file.exists():
        print(f"Client file not found at {client_file}. Skipping flattening.")
        return

    with open(client_file, "r") as f:
        content = f.read()

    # Split content
    lines = content.splitlines()
    import_lines: list[str] = []
    class_lines: list[str] = []
    in_classes = False

    for line in lines:
        if line.startswith("class ") or line.startswith("@define"):
            in_classes = True

        if in_classes:
            class_lines.append(line)
        else:
            import_lines.append(line)

    # Remove existing CamundaClient
    class_content = "\n".join(class_lines)
    if "class CamundaClient" in class_content:
        class_content = class_content.split("class CamundaClient")[0]

    # The generated low-level Client and AuthenticatedClient are publicly
    # exported, so they must attribute traffic even when used directly,
    # without the CamundaClient wrapper (which injects the hook via
    # httpx_args). Install the User-Agent request hook in an attrs
    # __attrs_post_init__ on both classes, preserving any caller-supplied
    # event hooks in httpx_args. The hook is sync-flavoured here; the async
    # factory re-appends the async variant (see below). CamundaClient's own
    # injection stays idempotent: the request hook only replaces httpx's bare
    # default or a missing header, so the wrapper's composed value always wins.
    ua_post_init = '''
    def __attrs_post_init__(self) -> None:
        """Attach the SDK ``User-Agent`` request hook to the httpx factories."""
        self._httpx_args = ensure_user_agent_hook(self._httpx_args)
'''
    ua_anchor = "    _async_client: httpx.AsyncClient | None = field(default=None, init=False)\n"
    assert class_content.count(ua_anchor) == 2, (
        "expected exactly two generated client classes with an _async_client field"
    )
    class_content = class_content.replace(ua_anchor, ua_anchor + ua_post_init)

    # The async factory shares _httpx_args with the sync one, and httpx's
    # AsyncClient awaits its request hooks — the sync hooks would fail there.
    # Convert every SDK UA hook to an async one composing the same value.
    ua_async_anchor = """            self._async_client = httpx.AsyncClient(
                base_url=self._base_url,
                cookies=self._cookies,
                headers=self._headers,
                timeout=self._timeout,
                verify=self._verify_ssl,
                follow_redirects=self._follow_redirects,
                **self._httpx_args,
            )
"""
    assert class_content.count(ua_async_anchor) == 2, (
        "expected exactly two generated async httpx factory bodies"
    )
    class_content = class_content.replace(
        ua_async_anchor,
        ua_async_anchor.replace(
            "**self._httpx_args,",
            "**asyncify_user_agent_hooks(self._httpx_args),",
        ),
    )

    # with_headers()/with_cookies()/with_timeout() return an attrs evolve()
    # copy, and _async_client is field(init=False), so the copy would lazily
    # build a fresh httpx.AsyncClient with its own pool and without the
    # AdmittedTransport wrapper, bypassing CAMUNDA_HTTP_POOL_OVERFLOW. The
    # original's async client already received the update in place, so let
    # the copy share it (and with it the pool admission).
    evolve_re = re.compile(
        r"^(        )return (evolve\(self, (?:headers|cookies|timeout)=.*\))\n", re.M
    )
    assert len(evolve_re.findall(class_content)) == 6, (
        "expected with_headers/with_cookies/with_timeout evolve() returns on both client classes"
    )
    class_content = evolve_re.sub(
        r"\1copy = \2\n"
        r"\1# Share the (admission-wrapped) async client with the copy.\n"
        r"\1copy._async_client = self._async_client\n"
        r"\1# The copy borrows the client: its lifetime stays with the owner.\n"
        r"\1copy._async_client_borrowed = self._async_client is not None\n"
        r"\1return copy\n",
        class_content,
    )

    # A borrowed client must not be entered/closed by the copy: re-entering
    # the owner's httpx client raises RuntimeError and exiting would close
    # the owner's transport. Track ownership and make the copy's async
    # context manager a no-op while it still borrows the owner's client.
    class_content = class_content.replace(
        ua_anchor,
        ua_anchor
        + "    _async_client_borrowed: bool = field(default=False, init=False)\n",
    )
    set_re = re.compile(
        r"^(        )self\._async_client = async_client\n", re.M
    )
    assert len(set_re.findall(class_content)) == 2, (
        "expected set_async_httpx_client on both client classes"
    )
    class_content = set_re.sub(
        r"\1self._async_client = async_client\n\1self._async_client_borrowed = False\n",
        class_content,
    )
    aenter_re = re.compile(
        r"^(        )await self\.get_async_httpx_client\(\)\.__aenter__\(\)$", re.M
    )
    aexit_re = re.compile(
        r"^(        )await self\.get_async_httpx_client\(\)\.__aexit__\(\*args, \*\*kwargs\)$",
        re.M,
    )
    assert len(aenter_re.findall(class_content)) == 2, "expected two async __aenter__ bodies"
    assert len(aexit_re.findall(class_content)) == 2, "expected two async __aexit__ bodies"
    class_content = aenter_re.sub(
        r"\1if not self._async_client_borrowed:\n\1    await self.get_async_httpx_client().__aenter__()",
        class_content,
    )
    class_content = aexit_re.sub(
        r"\1if not self._async_client_borrowed:\n\1    await self.get_async_httpx_client().__aexit__(*args, **kwargs)",
        class_content,
    )

    # Prepare imports
    imports_content = "\n".join(import_lines)
    if "from __future__ import annotations" not in imports_content:
        imports_content = "from __future__ import annotations\n" + imports_content

    if "from .types import UNSET, Unset" not in imports_content:
        imports_content += "\nfrom .types import UNSET, Unset"

    if "from typing import TYPE_CHECKING" not in imports_content:
        imports_content += "\nfrom typing import TYPE_CHECKING"

    imports_content += "\nimport asyncio"
    imports_content += "\nfrom .runtime.job_worker import JobWorker, WorkerConfig, ConnectedJobHandler, IsolatedJobHandler, JobHandler, resolve_worker_config"
    imports_content += "\nfrom typing import Literal, overload"
    imports_content += "\nfrom .runtime.configuration_resolver import DEFAULT_TENANT_ID, CamundaSdkConfigPartial, CamundaSdkConfiguration, ConfigurationResolver, read_environment"
    imports_content += "\nfrom .runtime.auth import AuthProvider, BasicAuthProvider, BearerTokenAuthProvider, NullAuthProvider, OAuthClientCredentialsAuthProvider, AsyncOAuthClientCredentialsAuthProvider, inject_auth_event_hooks"
    imports_content += (
        "\nfrom .runtime.cluster_admin_url import inject_cluster_admin_url_hook"
    )
    imports_content += "\nfrom .runtime.user_agent import asyncify_user_agent_hooks, ensure_user_agent_hook, inject_user_agent_hook"
    imports_content += "\nfrom .runtime.tls import build_ssl_context, log_openssl_pq_note, warn_if_verify_disabled"
    imports_content += "\nfrom .runtime.http_limits import apply_http_max_connections"
    imports_content += "\nfrom .runtime.pool_admission import AsyncPoolAdmission, install_pool_admission"
    imports_content += "\nfrom .runtime.http_retry import call_with_retry_async, call_with_retry_sync, is_not_applied, resolve_max_attempts"
    imports_content += "\nfrom .runtime.logging import CamundaLogger, NullLogger, SdkLogger, create_logger"
    imports_content += "\nfrom .runtime.backpressure import BackpressureManager, AsyncBackpressureManager, is_backpressure_error, backpressure_recorded, mark_backpressure_recorded"
    imports_content += "\nfrom .runtime.eventual import ConsistencyOptions, EventualConsistencyTimeoutError, eventual_poll, eventual_poll_async"
    imports_content += "\nfrom .runtime.typed_variables import VariableMap"
    imports_content += "\nfrom .runtime.clock import Clock, live_clock"
    imports_content += "\nfrom .runtime.initiation_limiter import AsyncInitiationLimiter, SyncInitiationLimiter"
    imports_content += "\nfrom .runtime.random_source import RandomSource, live_random"
    imports_content += "\nfrom typing import TypeVar"
    imports_content += "\nfrom pydantic import BaseModel as _PydanticBaseModel"
    imports_content += "\nfrom pathlib import Path"
    imports_content += "\nfrom .models.deployment_result import DeploymentResult"
    imports_content += "\nfrom .models.deployment_metadata_result_process_definition import DeploymentMetadataResultProcessDefinition"
    imports_content += "\nfrom .models.deployment_metadata_result_decision_definition import DeploymentMetadataResultDecisionDefinition"
    imports_content += "\nfrom .models.deployment_metadata_result_decision_requirements import DeploymentMetadataResultDecisionRequirements"
    imports_content += "\nfrom .models.deployment_metadata_result_form import DeploymentMetadataResultForm"
    # Module-level TypeVar for the DTO-driven search_variables_as_dto methods.
    # Declared after all imports so it does not trigger E402 on following imports.
    imports_content += "\n_VarDtoT = TypeVar('_VarDtoT', bound=_PydanticBaseModel)"

    # Prepare TYPE_CHECKING block — only include imports that provide type names
    # actually used in method signatures (return types and parameter types).
    # Skip imports already available at the top level of this file.
    top_level_modules = {
        "UNSET",
        "Unset",  # from .types
        "Any",  # from typing
        "Callable",  # from typing
        "cast",  # from typing
        "Response",  # from .types (not needed for annotations)
        "ssl",  # import ssl
    }
    type_checking_block = "\nif TYPE_CHECKING:\n"
    type_checking_has_imports = False
    sorted_imports = sorted(list(all_imports))
    for imp in sorted_imports:
        # Extract imported names from the import statement
        import_match = re.search(r"import\s+(.+)$", imp)
        if not import_match:
            continue
        imported_names = [
            n.strip().split(" as ")[-1].strip()
            for n in import_match.group(1).split(",")
        ]
        # Skip if all imported names are already available at the top level
        if all(name in top_level_modules for name in imported_names):
            continue
        # Filter out individual top_level_modules names from the import
        filtered_names = [n for n in imported_names if n not in top_level_modules]
        if not filtered_names:
            continue
        # Only include if at least one filtered name is needed for annotations
        if any(name in needed_type_names for name in filtered_names):
            # Rebuild import statement with only needed names
            module_match = re.match(r"(from\s+\S+\s+import\s+)", imp)
            if module_match and len(filtered_names) < len(imported_names):
                # Reconstruct import with filtered names only
                rebuilt_imp = module_match.group(1) + ", ".join(filtered_names)
                type_checking_block += f"    {rebuilt_imp}\n"
            else:
                type_checking_block += f"    {imp}\n"
            type_checking_has_imports = True

    if not type_checking_has_imports:
        type_checking_block = ""

    new_sync_methods = "\n".join(sync_methods)
    new_async_methods = "\n".join(async_methods)

    extended_result_code = """
class ExtendedDeploymentResult(DeploymentResult):
    processes: list[DeploymentMetadataResultProcessDefinition]
    decisions: list[DeploymentMetadataResultDecisionDefinition]
    decision_requirements: list[DeploymentMetadataResultDecisionRequirements]
    forms: list[DeploymentMetadataResultForm]
    
    def __init__(self, response: DeploymentResult):
        self.deployment_key = response.deployment_key
        self.tenant_id = response.tenant_id
        self.deployments = response.deployments
        self.additional_properties = response.additional_properties
        
        self.processes = [d.process_definition for d in self.deployments if not isinstance(d.process_definition, Unset) and d.process_definition is not None]
        self.decisions = [d.decision_definition for d in self.deployments if not isinstance(d.decision_definition, Unset) and d.decision_definition is not None]
        self.decision_requirements = [d.decision_requirements for d in self.deployments if not isinstance(d.decision_requirements, Unset) and d.decision_requirements is not None]
        self.forms = [d.form for d in self.deployments if not isinstance(d.form, Unset) and d.form is not None]
"""

    camunda_client_code = f'''
class CamundaClient:
    client: Client | AuthenticatedClient
    configuration: CamundaSdkConfiguration
    auth_provider: AuthProvider

    def __init__(self, configuration: CamundaSdkConfigPartial | None = None, auth_provider: AuthProvider | None = None, logger: CamundaLogger | None = None, clock: Clock | None = None, random: RandomSource | None = None, **kwargs: Any):
        resolved = ConfigurationResolver(
            environment=read_environment(),
            explicit_configuration=configuration,
        ).resolve()
        self.configuration = resolved.effective
        self._sdk_logger: SdkLogger = create_logger(logger)
        # Cadence -- poll loops, backoff, decay, token refresh -- resolves through this.
        # Liveness bounds deliberately do not: pinning it must not be able to hang a drain.
        self._clock: Clock = clock if clock is not None else live_clock
        # Jitter -- startup staggering -- draws from this; seed it to make a run reproducible.
        self._random: RandomSource = random if random is not None else live_random
        # Cap on concurrent initiating calls (off unless CAMUNDA_SDK_INITIATION_MAX_IN_FLIGHT > 0).
        self._initiation_limiter = SyncInitiationLimiter(
            self.configuration.CAMUNDA_SDK_INITIATION_MAX_IN_FLIGHT,
            self.configuration.CAMUNDA_SDK_INITIATION_OVERFLOW,
            self.configuration.CAMUNDA_SDK_INITIATION_MAX_WAIT_MS,
        )

        if "base_url" in kwargs:
            raise TypeError(
                "CamundaClient no longer accepts base_url; set CAMUNDA_REST_ADDRESS (or ZEEBE_REST_ADDRESS) via configuration/environment instead."
            )
        if "token" in kwargs:
            raise TypeError(
                "CamundaClient no longer accepts token; use configuration-based auth (CAMUNDA_AUTH_STRATEGY) instead."
            )

        # mTLS: build an ssl.SSLContext from CAMUNDA_MTLS_* config and
        # inject it as verify_ssl (unless the caller supplied one explicitly).
        _ssl_ctx = build_ssl_context(self.configuration, logger=self._sdk_logger)
        if _ssl_ctx is not None and "verify_ssl" not in kwargs:
            kwargs["verify_ssl"] = _ssl_ctx
        # TLS diagnostics: log only, never change behaviour.
        warn_if_verify_disabled(kwargs.get("verify_ssl", True), self._sdk_logger)
        log_openssl_pq_note(self._sdk_logger)

        if auth_provider is None:
            if self.configuration.CAMUNDA_AUTH_STRATEGY == "NONE":
                auth_provider = NullAuthProvider()
            elif self.configuration.CAMUNDA_AUTH_STRATEGY == "BASIC":
                auth_provider = BasicAuthProvider(
                    username=self.configuration.CAMUNDA_BASIC_AUTH_USERNAME or "",
                    password=self.configuration.CAMUNDA_BASIC_AUTH_PASSWORD or "",
                )
            elif self.configuration.CAMUNDA_AUTH_STRATEGY == "BEARER":
                auth_provider = BearerTokenAuthProvider(
                    token=self.configuration.CAMUNDA_BEARER_TOKEN or "",
                )
            elif self.configuration.CAMUNDA_AUTH_STRATEGY == "OAUTH":
                httpx_args: dict[str, Any] = kwargs.get("httpx_args") or {{}}
                transport: Any = httpx_args.get("transport")
                # Pass the same TLS verification settings used by the main client
                # to the OAuth token client via transport, so both behave consistently.
                if transport is None:
                    if "verify_ssl" in kwargs:
                        verify_for_oauth = kwargs["verify_ssl"]
                    elif _ssl_ctx is not None:
                        verify_for_oauth = _ssl_ctx
                    else:
                        verify_for_oauth = None

                    if verify_for_oauth is not None:
                        import httpx as _httpx
                        transport = _httpx.HTTPTransport(verify=verify_for_oauth)
                auth_provider = OAuthClientCredentialsAuthProvider(
                    oauth_url=self.configuration.CAMUNDA_OAUTH_URL,
                    client_id=self.configuration.CAMUNDA_CLIENT_ID or "",
                    client_secret=self.configuration.CAMUNDA_CLIENT_SECRET or "",
                    audience=self.configuration.CAMUNDA_TOKEN_AUDIENCE,
                    cache_dir=self.configuration.CAMUNDA_TOKEN_CACHE_DIR,
                    disk_cache_disable=self.configuration.CAMUNDA_TOKEN_DISK_CACHE_DISABLE,
                    transport=transport,
                    logger=self._sdk_logger,
                    clock=self._clock,
                    user_agent=self.configuration.CAMUNDA_USER_AGENT,
                )
            else:
                auth_provider = NullAuthProvider()

        self.auth_provider = auth_provider

        # Apply CAMUNDA_HTTP_MAX_CONNECTIONS pool limits unless the caller
        # supplied an explicit ``limits`` entry in httpx_args.
        kwargs["httpx_args"] = apply_http_max_connections(
            kwargs.get("httpx_args"),
            self.configuration.CAMUNDA_HTTP_MAX_CONNECTIONS,
        )

        # Ensure every request gets auth headers via httpx event hooks.
        kwargs["httpx_args"] = inject_auth_event_hooks(
            kwargs.get("httpx_args"),
            auth_provider,
            async_client=False,
            log_level=self.configuration.CAMUNDA_SDK_LOG_LEVEL,
            logger=self._sdk_logger,
        )

        # Serve cluster-wide /cluster/v2/... operations at the bare root, honouring
        # their operation-level servers override instead of the document /v2 base.
        kwargs["httpx_args"] = inject_cluster_admin_url_hook(
            kwargs.get("httpx_args"),
            base_url=self.configuration.CAMUNDA_REST_ADDRESS,
            async_client=False,
        )

        # Lead every request's User-Agent with the SDK token so gateway usage
        # reports can attribute traffic; any application user agent is appended.
        kwargs["httpx_args"] = inject_user_agent_hook(
            kwargs.get("httpx_args"),
            application_user_agent=self.configuration.CAMUNDA_USER_AGENT,
            async_client=False,
        )

        self.client = Client(base_url=self.configuration.CAMUNDA_REST_ADDRESS, **kwargs)
        self._bp = BackpressureManager(
            profile=self.configuration.CAMUNDA_SDK_BACKPRESSURE_PROFILE,
            logger=self._sdk_logger,
            clock=self._clock,
        )

    @property
    def clock(self) -> Clock:
        """Clock backing SDK cadence: the injected one when supplied, else the live clock."""
        return self._clock

    @property
    def random(self) -> RandomSource:
        """Randomness behind SDK jitter: the injected source when supplied, else the live one."""
        return self._random

    def __enter__(self):
        self.client.__enter__()
        return self

    def __exit__(self, *args: Any, **kwargs: Any):
        try:
            return self.client.__exit__(*args, **kwargs)
        finally:
            close = getattr(self.auth_provider, "close", None)
            if callable(close):
                close()

    def close(self) -> None:
        """Close underlying HTTP clients.

        This closes both the API client's httpx client and, when available, the
        auth provider's token client.
        """

        try:
            close = getattr(self.auth_provider, "close", None)
            if callable(close):
                close()
        finally:
            try:
                self.client.get_httpx_client().close()
            except Exception:
                pass

    def deploy_resources_from_files(self, files: list[str | Path], tenant_id: str | None = None) -> ExtendedDeploymentResult:
        """Deploy BPMN/DMN/Form resources from local files.

        This is a convenience wrapper around :meth:`create_deployment` that:

        - Reads each path in ``files`` as bytes.
        - Wraps the bytes in :class:`camunda_orchestration_sdk.types.File` using the file's basename
          as ``file_name``.
        - Builds :class:`camunda_orchestration_sdk.models.CreateDeploymentData` and calls
          :meth:`create_deployment`.
        - Returns an :class:`ExtendedDeploymentResult`, which is the deployment response plus
          convenience lists (``processes``, ``decisions``, ``decision_requirements``, ``forms``).

        Args:
            files: File paths (``str`` or ``Path``) to deploy.
            tenant_id: Optional tenant identifier. If not provided, the default tenant is used.

        Returns:
            ExtendedDeploymentResult: The deployment result with extracted resource lists.

        Raises:
            FileNotFoundError: If any file path does not exist.
            PermissionError: If any file path cannot be read.
            IsADirectoryError: If any file path is a directory.
            OSError: For other I/O failures while reading files.
            Exception: Propagates any exception raised by :meth:`create_deployment` (including
                typed API errors in :mod:`camunda_orchestration_sdk.errors` and ``httpx.TimeoutException``).
        """
        from .models.create_deployment_data import CreateDeploymentData
        from .semantic_types import TenantId
        from .types import File, UNSET
        import io
        import os

        resources: list[File] = []
        for file_path in files:
            file_path = str(file_path)
            with open(file_path, "rb") as f:
                content = f.read()
            resources.append(File(payload=io.BytesIO(content), file_name=os.path.basename(file_path)))

        _effective_tenant_id = tenant_id if tenant_id is not None else (self.configuration.CAMUNDA_TENANT_ID or DEFAULT_TENANT_ID)
        data = CreateDeploymentData(resources=resources, tenant_id=TenantId(_effective_tenant_id))
        return ExtendedDeploymentResult(self.create_deployment(data=data))

    def search_variables_as_dto(self, dto: type[_VarDtoT], *, process_instance_key: str, scope_key: str | None = None, tenant_id: str | None = None, page_size: int = 100, consistency: ConsistencyOptions | None = None) -> VariableMap[_VarDtoT]:
        """Fetch the variables declared by a Pydantic model for a process instance.

        Derives a ``name $in [...]`` filter from the fields of ``dto`` (honouring
        Pydantic aliases), so only the declared variables are fetched — memory is
        bounded by the model shape, not by the total variable count. The result is
        a :class:`camunda_orchestration_sdk.runtime.typed_variables.VariableMap`,
        which offers lenient access via ``.get(name)`` and strict, fully-typed
        access via ``.validate()`` (which constructs ``dto`` and raises
        :class:`pydantic.ValidationError` on missing or invalid values).

        Args:
            dto: A :class:`pydantic.BaseModel` subclass describing the variables of interest.
            process_instance_key: The process instance whose variables to search.
            scope_key: Optional scope key to disambiguate variables that exist at
                multiple scopes. Required when a variable name collides across scopes.
            tenant_id: Optional tenant identifier to filter by.
            page_size: Page size used while paginating to exhaustion. Defaults to 100.
            consistency: Optional eventual-consistency budget. When supplied, the
                whole collection is re-read until every declared variable is visible
                or ``wait_up_to_ms`` expires (the best snapshot is returned on
                expiry). Variable indexes update asynchronously, so a freshly
                written variable may not be visible immediately; without this the
                variables are read exactly once.

        Returns:
            VariableMap: The parsed variable map keyed by the declared field names.

        Raises:
            TypeError: If ``dto`` is not a pydantic ``BaseModel`` subclass.
            camunda_orchestration_sdk.runtime.typed_variables.VariableScopeCollisionError:
                If a declared variable is found at more than one scope and no
                ``scope_key`` was supplied.
            camunda_orchestration_sdk.runtime.typed_variables.VariableDeserializationError:
                If a returned variable value is present but not valid JSON.
        """
        from .runtime.typed_variables import search_variables_as_dto_sync
        return search_variables_as_dto_sync(self, dto, process_instance_key=process_instance_key, scope_key=scope_key, tenant_id=tenant_id, page_size=page_size, consistency=consistency)

{new_sync_methods}


class CamundaAsyncClient:
    client: Client | AuthenticatedClient
    configuration: CamundaSdkConfiguration
    auth_provider: AuthProvider
    _workers: list[JobWorker]

    def __init__(self, configuration: CamundaSdkConfigPartial | None = None, auth_provider: AuthProvider | None = None, logger: CamundaLogger | None = None, clock: Clock | None = None, random: RandomSource | None = None, **kwargs: Any):
        resolved = ConfigurationResolver(
            environment=read_environment(),
            explicit_configuration=configuration,
        ).resolve()
        self.configuration = resolved.effective
        self._sdk_logger: SdkLogger = create_logger(logger)
        # Cadence -- poll loops, backoff, decay, token refresh -- resolves through this.
        # Liveness bounds deliberately do not: pinning it must not be able to hang a drain.
        self._clock: Clock = clock if clock is not None else live_clock
        # Jitter -- startup staggering -- draws from this; seed it to make a run reproducible.
        self._random: RandomSource = random if random is not None else live_random
        # Cap on concurrent initiating calls (off unless CAMUNDA_SDK_INITIATION_MAX_IN_FLIGHT > 0).
        self._initiation_limiter = AsyncInitiationLimiter(
            self.configuration.CAMUNDA_SDK_INITIATION_MAX_IN_FLIGHT,
            self.configuration.CAMUNDA_SDK_INITIATION_OVERFLOW,
            self.configuration.CAMUNDA_SDK_INITIATION_MAX_WAIT_MS,
        )

        if "base_url" in kwargs:
            raise TypeError(
                "CamundaAsyncClient no longer accepts base_url; set CAMUNDA_REST_ADDRESS (or ZEEBE_REST_ADDRESS) via configuration/environment instead."
            )
        if "token" in kwargs:
            raise TypeError(
                "CamundaAsyncClient no longer accepts token; use configuration-based auth (CAMUNDA_AUTH_STRATEGY) instead."
            )

        # mTLS: build an ssl.SSLContext from CAMUNDA_MTLS_* config and
        # inject it as verify_ssl (unless the caller supplied one explicitly).
        _ssl_ctx = build_ssl_context(self.configuration, logger=self._sdk_logger)
        if _ssl_ctx is not None and "verify_ssl" not in kwargs:
            kwargs["verify_ssl"] = _ssl_ctx
        # TLS diagnostics: log only, never change behaviour.
        warn_if_verify_disabled(kwargs.get("verify_ssl", True), self._sdk_logger)
        log_openssl_pq_note(self._sdk_logger)

        if auth_provider is None:
            if self.configuration.CAMUNDA_AUTH_STRATEGY == "NONE":
                auth_provider = NullAuthProvider()
            elif self.configuration.CAMUNDA_AUTH_STRATEGY == "BASIC":
                auth_provider = BasicAuthProvider(
                    username=self.configuration.CAMUNDA_BASIC_AUTH_USERNAME or "",
                    password=self.configuration.CAMUNDA_BASIC_AUTH_PASSWORD or "",
                )
            elif self.configuration.CAMUNDA_AUTH_STRATEGY == "BEARER":
                auth_provider = BearerTokenAuthProvider(
                    token=self.configuration.CAMUNDA_BEARER_TOKEN or "",
                )
            elif self.configuration.CAMUNDA_AUTH_STRATEGY == "OAUTH":
                httpx_args: dict[str, Any] = kwargs.get("httpx_args") or {{}}
                transport: Any = httpx_args.get("transport")
                # Pass the same TLS verification settings used by the main client
                # to the OAuth token client via transport, so both behave consistently.
                if transport is None:
                    if "verify_ssl" in kwargs:
                        verify_for_oauth = kwargs["verify_ssl"]
                    elif _ssl_ctx is not None:
                        verify_for_oauth = _ssl_ctx
                    else:
                        verify_for_oauth = None

                    if verify_for_oauth is not None:
                        import httpx as _httpx
                        transport = _httpx.AsyncHTTPTransport(verify=verify_for_oauth)
                auth_provider = AsyncOAuthClientCredentialsAuthProvider(
                    oauth_url=self.configuration.CAMUNDA_OAUTH_URL,
                    client_id=self.configuration.CAMUNDA_CLIENT_ID or "",
                    client_secret=self.configuration.CAMUNDA_CLIENT_SECRET or "",
                    audience=self.configuration.CAMUNDA_TOKEN_AUDIENCE,
                    cache_dir=self.configuration.CAMUNDA_TOKEN_CACHE_DIR,
                    disk_cache_disable=self.configuration.CAMUNDA_TOKEN_DISK_CACHE_DISABLE,
                    transport=transport,
                    logger=self._sdk_logger,
                    clock=self._clock,
                    user_agent=self.configuration.CAMUNDA_USER_AGENT,
                )
            else:
                auth_provider = NullAuthProvider()

        self.auth_provider = auth_provider

        # Apply CAMUNDA_HTTP_MAX_CONNECTIONS pool limits unless the caller
        # supplied an explicit ``limits`` entry in httpx_args. Without either,
        # the pool (and admission bound) defaults to the configured worker
        # concurrency (CAMUNDA_WORKER_MAX_CONCURRENT_JOBS) plus one slot for the
        # activation long poll, when set.
        kwargs["httpx_args"] = apply_http_max_connections(
            kwargs.get("httpx_args"),
            self.configuration.CAMUNDA_HTTP_MAX_CONNECTIONS,
            self.configuration.CAMUNDA_WORKER_MAX_CONCURRENT_JOBS,
        )

        # Ensure every request gets auth headers via httpx event hooks.
        kwargs["httpx_args"] = inject_auth_event_hooks(
            kwargs.get("httpx_args"),
            auth_provider,
            async_client=True,
            log_level=self.configuration.CAMUNDA_SDK_LOG_LEVEL,
            logger=self._sdk_logger,
        )

        # Serve cluster-wide /cluster/v2/... operations at the bare root, honouring
        # their operation-level servers override instead of the document /v2 base.
        kwargs["httpx_args"] = inject_cluster_admin_url_hook(
            kwargs.get("httpx_args"),
            base_url=self.configuration.CAMUNDA_REST_ADDRESS,
            async_client=True,
        )

        # Lead every request's User-Agent with the SDK token so gateway usage
        # reports can attribute traffic; any application user agent is appended.
        kwargs["httpx_args"] = inject_user_agent_hook(
            kwargs.get("httpx_args"),
            application_user_agent=self.configuration.CAMUNDA_USER_AGENT,
            async_client=True,
        )

        self.client = Client(base_url=self.configuration.CAMUNDA_REST_ADDRESS, **kwargs)
        # Bound in-flight calls to the pool's wire capacity, so no caller ever queues
        # inside httpcore's pool (whose queue scan is quadratic in waiting callers).
        self._pool_admission: AsyncPoolAdmission | None = install_pool_admission(
            self.client.get_async_httpx_client(),
            kwargs.get("httpx_args"),
            overflow=self.configuration.CAMUNDA_HTTP_POOL_OVERFLOW,
            wait_timeout_ms=self.configuration.CAMUNDA_HTTP_POOL_WAIT_TIMEOUT_MS,
            timeout_configured="timeout" in kwargs,
        )
        self._workers = []
        self._bp = AsyncBackpressureManager(
            profile=self.configuration.CAMUNDA_SDK_BACKPRESSURE_PROFILE,
            logger=self._sdk_logger,
            clock=self._clock,
        )

    @property
    def clock(self) -> Clock:
        """Clock backing SDK cadence: the injected one when supplied, else the live clock."""
        return self._clock

    @property
    def random(self) -> RandomSource:
        """Randomness behind SDK jitter: the injected source when supplied, else the live one."""
        return self._random

    async def __aenter__(self) -> "CamundaAsyncClient":
        await self.client.__aenter__()
        return self

    async def __aexit__(self, *args: Any, **kwargs: Any) -> None:
        try:
            await self.client.__aexit__(*args, **kwargs)
        finally:
            aclose = getattr(self.auth_provider, "aclose", None)
            if callable(aclose):
                try:
                    await aclose()  # type: ignore[reportGeneralTypeIssues]
                except Exception:
                    pass
            else:
                close = getattr(self.auth_provider, "close", None)
                if callable(close):
                    try:
                        close()
                    except Exception:
                        pass

    async def aclose(self) -> None:
        """Close underlying HTTP clients.

        This closes both the API client's async httpx client and, when available,
        the auth provider's token client.
        """

        aclose = getattr(self.auth_provider, "aclose", None)
        if callable(aclose):
            try:
                await aclose()  # type: ignore[reportGeneralTypeIssues]
            except Exception:
                pass
        else:
            close = getattr(self.auth_provider, "close", None)
            if callable(close):
                try:
                    close()
                except Exception:
                    pass

        try:
            await self.client.get_async_httpx_client().aclose()
        except Exception:
            return

    @overload
    def create_job_worker(self, config: WorkerConfig, callback: ConnectedJobHandler, auto_start: bool = True, *, execution_strategy: Literal["auto", "async", "thread"] = "auto", startup_jitter_max_seconds: float | None = None) -> JobWorker:
        ...

    @overload
    def create_job_worker(self, config: WorkerConfig, callback: IsolatedJobHandler, auto_start: bool = True, *, execution_strategy: Literal["process"], startup_jitter_max_seconds: float | None = None) -> JobWorker:
        ...

    def create_job_worker(self, config: WorkerConfig, callback: JobHandler, auto_start: bool = True, *, execution_strategy: Literal["auto", "async", "thread", "process"] = "auto", startup_jitter_max_seconds: float | None = None) -> JobWorker:
        resolved_config = resolve_worker_config(config, self.configuration)
        effective_jitter = startup_jitter_max_seconds
        if effective_jitter is None:
            effective_jitter = self.configuration.CAMUNDA_WORKER_STARTUP_JITTER_MAX_SECONDS or 0
        worker = JobWorker(self, callback, resolved_config, logger=self._sdk_logger, execution_strategy=execution_strategy, startup_jitter_max_seconds=effective_jitter)
        self._workers.append(worker)
        if auto_start:
            worker.start()
        return worker

    async def run_workers(self):
        stop_event = asyncio.Event()
        stop_task = asyncio.create_task(stop_event.wait())
        # Watch the polling tasks alongside the stop signal so a terminal worker failure
        # (e.g. LeaseNotHonoredError against a lease-incompatible server) is surfaced to the
        # caller instead of being lost as an unobserved-task warning while run_workers blocks
        # forever. A worker that stops cleanly finishes without an exception and is dropped.
        failure: BaseException | None = None
        try:
            watched = set()
            watched.add(stop_task)
            watched.update(w.polling_task for w in self._workers if w.polling_task is not None)
            while True:
                done, _ = await asyncio.wait(watched, return_when=asyncio.FIRST_COMPLETED)
                if stop_task in done:
                    break
                for task in done:
                    watched.discard(task)
                    if task.cancelled():
                        continue
                    # Retrieve every failed task's exception, or concurrent failures in the
                    # same batch stay unretrieved and surface as noisy teardown warnings that
                    # mask the real cause. Keep only the first as the propagated failure.
                    exc = task.exception()
                    if exc is not None and failure is None:
                        failure = exc
                if failure is not None or watched == set([stop_task]):
                    break
        except asyncio.CancelledError:
            pass
        finally:
            stop_task.cancel()
            # Async teardown path: route through aclose() so in-flight
            # job tasks get cancelled *and awaited* before pool shutdown,
            # avoiding the use-after-close race that stop() (sync) leaves
            # open when called from the running event loop.
            await asyncio.gather(
                *(worker.aclose() for worker in self._workers),
                return_exceptions=True,
            )
        if failure is not None:
            raise failure

    async def deploy_resources_from_files(self, files: list[str | Path], tenant_id: str | None = None) -> ExtendedDeploymentResult:
        """Deploy BPMN/DMN/Form resources from local files.

        Async variant of :meth:`CamundaClient.deploy_resources_from_files`.

        This reads each file path in ``files`` as bytes, wraps them into
        :class:`camunda_orchestration_sdk.types.File`, calls :meth:`create_deployment`, and returns
        an :class:`ExtendedDeploymentResult`.

        Note: file reads are currently performed using blocking I/O (``open(...).read()``). If you
        need fully non-blocking file access, load the bytes yourself and call :meth:`create_deployment`.

        Args:
            files: File paths (``str`` or ``Path``) to deploy.
            tenant_id: Optional tenant identifier. If not provided, the default tenant is used.

        Returns:
            ExtendedDeploymentResult: The deployment result with extracted resource lists.

        Raises:
            FileNotFoundError: If any file path does not exist.
            PermissionError: If any file path cannot be read.
            IsADirectoryError: If any file path is a directory.
            OSError: For other I/O failures while reading files.
            Exception: Propagates any exception raised by :meth:`create_deployment` (including
                typed API errors in :mod:`camunda_orchestration_sdk.errors` and ``httpx.TimeoutException``).
        """
        from .models.create_deployment_data import CreateDeploymentData
        from .semantic_types import TenantId
        from .types import File, UNSET
        import io
        import os

        resources: list[File] = []
        for file_path in files:
            file_path = str(file_path)
            with open(file_path, "rb") as f:
                content = f.read()
            resources.append(File(payload=io.BytesIO(content), file_name=os.path.basename(file_path)))

        _effective_tenant_id = tenant_id if tenant_id is not None else (self.configuration.CAMUNDA_TENANT_ID or DEFAULT_TENANT_ID)
        data = CreateDeploymentData(resources=resources, tenant_id=TenantId(_effective_tenant_id))
        return ExtendedDeploymentResult(await self.create_deployment(data=data))

    async def search_variables_as_dto(self, dto: type[_VarDtoT], *, process_instance_key: str, scope_key: str | None = None, tenant_id: str | None = None, page_size: int = 100, consistency: ConsistencyOptions | None = None) -> VariableMap[_VarDtoT]:
        """Fetch the variables declared by a Pydantic model for a process instance.

        Async variant of :meth:`CamundaClient.search_variables_as_dto`.
        """
        from .runtime.typed_variables import search_variables_as_dto_async
        return await search_variables_as_dto_async(self, dto, process_instance_key=process_instance_key, scope_key=scope_key, tenant_id=tenant_id, page_size=page_size, consistency=consistency)

{new_async_methods}
'''

    final_content = f"{imports_content}\n{type_checking_block}\n{class_content}\n{extended_result_code}\n{camunda_client_code}"

    with open(client_file, "w") as f:
        f.write(final_content)

    print(f"Successfully added CamundaClient and CamundaAsyncClient to {client_file}")

    init_file = package_path / "__init__.py"
    if init_file.exists():
        with open(init_file, "r") as f:
            init_content = f.read()

        def _ensure_all_tuple_exports(content: str, exports: list[str]) -> str:
            lines = content.splitlines()
            out: list[str] = []
            i = 0
            while i < len(lines):
                line = lines[i]
                if line.startswith("__all__"):
                    out.append(line)
                    i += 1

                    tuple_lines: list[str] = []
                    while i < len(lines) and lines[i].strip() != ")":
                        tuple_lines.append(lines[i])
                        i += 1

                    closing = lines[i] if i < len(lines) else ")"

                    existing: set[str] = set()
                    for tl in tuple_lines:
                        stripped = tl.strip()
                        if stripped.startswith('"') and stripped.endswith(","):
                            existing.add(stripped.strip(",").strip('"'))

                    indent = "    "
                    for tl in tuple_lines:
                        m = re.match(r"^(\s*)\"", tl)
                        if m:
                            indent = m.group(1)
                            break

                    for export in exports:
                        if export not in existing:
                            tuple_lines.append(f'{indent}"{export}",')

                    out.extend(tuple_lines)
                    out.append(closing)
                    i += 1
                    continue

                out.append(line)
                i += 1

            return "\n".join(out) + "\n"

        # Ensure clients are exported
        if (
            "from .client import AuthenticatedClient, Client, CamundaClient, CamundaAsyncClient"
            not in init_content
        ):
            if (
                "from .client import AuthenticatedClient, Client, CamundaClient"
                in init_content
            ):
                init_content = init_content.replace(
                    "from .client import AuthenticatedClient, Client, CamundaClient",
                    "from .client import AuthenticatedClient, Client, CamundaClient, CamundaAsyncClient",
                )
            else:
                init_content = init_content.replace(
                    "from .client import AuthenticatedClient, Client",
                    "from .client import AuthenticatedClient, Client, CamundaClient, CamundaAsyncClient",
                )

        init_content = _ensure_all_tuple_exports(
            init_content,
            [
                "CamundaClient",
                "CamundaAsyncClient",
                "WorkerConfig",
                "CamundaLogger",
                "NullLogger",
                "Clock",
                "EngineClock",
                "LiveClock",
                "ManualClock",
                "live_clock",
                "RandomSource",
                "LiveRandom",
                "SeededRandom",
                "SEED_ENV_VAR",
                "live_random",
            ],
        )

        if "from .runtime.job_worker import WorkerConfig" not in init_content:
            init_content += "\nfrom .runtime.job_worker import WorkerConfig"

        if "from .runtime.logging import CamundaLogger, NullLogger" not in init_content:
            init_content += "\nfrom .runtime.logging import CamundaLogger, NullLogger"

        if (
            "from .runtime.clock import Clock, EngineClock, LiveClock, ManualClock, live_clock"
            not in init_content
        ):
            init_content += "\nfrom .runtime.clock import Clock, EngineClock, LiveClock, ManualClock, live_clock"

        if (
            "from .runtime.random_source import SEED_ENV_VAR, LiveRandom, RandomSource, SeededRandom, live_random"
            not in init_content
        ):
            init_content += "\nfrom .runtime.random_source import SEED_ENV_VAR, LiveRandom, RandomSource, SeededRandom, live_random"

        if (
            "from .runtime.eventual import ConsistencyOptions, EventualConsistencyTimeoutError"
            not in init_content
        ):
            init_content += "\nfrom .runtime.eventual import ConsistencyOptions, EventualConsistencyTimeoutError"

        if "from .runtime.http_retry import BackpressureError" not in init_content:
            init_content += "\nfrom .runtime.http_retry import BackpressureError"

        if "from .runtime.initiation_limiter import InitiationLimitError" not in init_content:
            init_content += "\nfrom .runtime.initiation_limiter import InitiationLimitError"

        init_content = _ensure_all_tuple_exports(
            init_content,
            [
                "BackpressureError",
                "ConsistencyOptions",
                "EventualConsistencyTimeoutError",
                "InitiationLimitError",
            ],
        )

        with open(init_file, "w") as f:
            f.write(init_content)
        print(
            f"Successfully exported CamundaClient, CamundaAsyncClient, and WorkerConfig in {init_file}"
        )


def run(context: dict[str, str]) -> None:
    out_dir = Path(context["out_dir"])
    package_dir = out_dir / "camunda_orchestration_sdk"
    if not package_dir.exists():
        print(f"Could not find package directory in {out_dir}")
        return
    metadata_path_str = context.get("metadata_path", "")
    metadata_path = Path(metadata_path_str) if metadata_path_str else None
    generate_flat_client(package_dir, metadata_path)


if __name__ == "__main__":
    base_dir = Path(__file__).parent.parent.parent
    package_dir = base_dir / "generated" / "camunda_orchestration_sdk"
    metadata_path = base_dir / "external-spec" / "bundled" / "spec-metadata.json"
    generate_flat_client(
        package_dir,
        metadata_path if metadata_path.exists() else None,
    )
