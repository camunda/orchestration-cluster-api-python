from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="UserTaskLookupRequest")


@_attrs_define
class UserTaskLookupRequest:
    """
    Attributes:
        fetch_variables (list[str] | Unset): The names of the variables to return. If absent or empty, all variables
            visible to the user task are returned. A name without a matching variable is left out of the response.
             Example: ['recommendation', 'applicant'].
    """

    fetch_variables: list[str] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        fetch_variables: list[str] | Unset = UNSET
        if not isinstance(self.fetch_variables, Unset):
            fetch_variables = self.fetch_variables

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if fetch_variables is not UNSET:
            field_dict["fetchVariables"] = fetch_variables

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        fetch_variables = cast(list[str], d.pop("fetchVariables", UNSET))

        user_task_lookup_request = cls(
            fetch_variables=fetch_variables,
        )

        return user_task_lookup_request
