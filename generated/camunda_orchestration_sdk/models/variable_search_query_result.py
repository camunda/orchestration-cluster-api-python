from __future__ import annotations
from camunda_orchestration_sdk._required_fields import RequiredFields

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..types import str_any_dict_factory
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.search_query_page_response import SearchQueryPageResponse
    from ..models.variable_search_result import VariableSearchResult


T = TypeVar("T", bound="VariableSearchQueryResult")


@_attrs_define
class VariableSearchQueryResult:
    """Variable search query response.

    Attributes:
        items (list[VariableSearchResult]): The matching variables.
        page (SearchQueryPageResponse): Pagination information about the search results.
    """

    items: list[VariableSearchResult]
    page: SearchQueryPageResponse
    additional_properties: dict[str, Any] = _attrs_field(
        init=False, factory=str_any_dict_factory
    )

    def to_dict(self) -> dict[str, Any]:
        items: list[dict[str, Any]] = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        page = self.page.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "page": page,
            }
        )

        return field_dict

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

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.search_query_page_response import (
            SearchQueryPageResponse,  # noqa: PLC0415
        )
        from ..models.variable_search_result import (
            VariableSearchResult,  # noqa: PLC0415
        )

        d = RequiredFields(src_dict, cls.__name__)
        items: list[VariableSearchResult] = []
        _items = d.pop_required("items")
        for items_item_data in _items:
            items_item = VariableSearchResult.from_dict(items_item_data)

            items.append(items_item)

        page = SearchQueryPageResponse.from_dict(d.pop_required("page"))

        variable_search_query_result = cls(
            items=items,
            page=page,
        )

        variable_search_query_result.additional_properties = d
        return variable_search_query_result

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
