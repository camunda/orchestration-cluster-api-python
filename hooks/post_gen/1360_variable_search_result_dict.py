"""Post-generation hook: add ``to_variable_dict()`` to ``VariableSearchQueryResult``.

The generated result holds a list of name/JSON-string items. The added method returns
them as a dictionary of decoded values; the logic lives in
``runtime/typed_variables.py``. Runs before hook 1400, so the stub includes the method.
"""

from __future__ import annotations

from pathlib import Path

MODULE = "variable_search_query_result.py"
_ANCHOR = "    @classmethod\n    def from_dict("

_METHOD = '''\
    def to_variable_dict(self) -> dict[str, Any]:
        """Return the variables on this page as a dictionary of name to decoded value.

        The dictionary covers only the page of results in ``items``. Variables on
        other pages are not included, and a name that also exists in another scope is
        not detected if that scope is on another page.

        For typed access, or to read all pages, use
        :meth:`CamundaClient.search_variables_as_dto` with a Pydantic model.

        Returns:
            dict[str, Any]: Each variable name mapped to its JSON-decoded value.

        Raises:
            camunda_orchestration_sdk.runtime.typed_variables.VariableScopeCollisionError:
                If a variable name appears in more than one scope. Set ``scope_key`` in
                the search filter to select one.
            camunda_orchestration_sdk.runtime.typed_variables.VariableTruncatedError:
                If a value was truncated by the server. Pass ``truncate_values=False``
                to the search to request full values.
            camunda_orchestration_sdk.runtime.typed_variables.VariableDeserializationError:
                If a value is not valid JSON.
        """
        from ..runtime.typed_variables import variables_to_dict  # noqa: PLC0415

        return variables_to_dict(self.items)

'''


def apply(source: str) -> str:
    """Insert the method before ``from_dict``. A source that has it is unchanged."""
    if "def to_variable_dict(" in source:
        return source
    found = source.count(_ANCHOR)
    if found != 1:
        raise SystemExit(
            f"hook 1360: expected one from_dict classmethod in {MODULE}, found {found}"
        )
    return source.replace(_ANCHOR, _METHOD + _ANCHOR)


def run(context: dict[str, str]) -> None:
    path = Path(context["out_dir"]) / "camunda_orchestration_sdk" / "models" / MODULE
    if not path.exists():
        raise SystemExit(f"hook 1360: {path} not found")
    path.write_text(apply(path.read_text(encoding="utf-8")), encoding="utf-8")
    print(f"hook 1360: added to_variable_dict() to {MODULE}")
