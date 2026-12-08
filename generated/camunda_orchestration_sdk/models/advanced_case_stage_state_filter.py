from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.advanced_case_stage_state_filter_eq import AdvancedCaseStageStateFilterEq
from ..models.advanced_case_stage_state_filter_neq import (
    AdvancedCaseStageStateFilterNeq,
)
from ..models.case_stage_state_enum import CaseStageStateEnum
from ..types import UNSET, Unset, str_any_dict_factory

T = TypeVar("T", bound="AdvancedCaseStageStateFilter")


@_attrs_define
class AdvancedCaseStageStateFilter:
    """Advanced CaseStageStateEnum filter.

    Attributes:
        eq (AdvancedCaseStageStateFilterEq | Unset): Checks for equality with the provided value.
        neq (AdvancedCaseStageStateFilterNeq | Unset): Checks for inequality with the provided value.
        exists (bool | Unset): Checks if the current property exists.
        in_ (list[CaseStageStateEnum] | Unset): Checks if the property matches any of the provided values.
    """

    eq: AdvancedCaseStageStateFilterEq | Unset = UNSET
    neq: AdvancedCaseStageStateFilterNeq | Unset = UNSET
    exists: bool | Unset = UNSET
    in_: list[CaseStageStateEnum] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(
        init=False, factory=str_any_dict_factory
    )

    def to_dict(self) -> dict[str, Any]:
        eq: str | Unset = UNSET
        if not isinstance(self.eq, Unset):
            eq = self.eq.value

        neq: str | Unset = UNSET
        if not isinstance(self.neq, Unset):
            neq = self.neq.value

        exists = self.exists

        in_: list[str] | Unset = UNSET
        if not isinstance(self.in_, Unset):
            in_ = []
            for in_item_data in self.in_:
                in_item = in_item_data.value
                in_.append(in_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if eq is not UNSET:
            field_dict["$eq"] = eq
        if neq is not UNSET:
            field_dict["$neq"] = neq
        if exists is not UNSET:
            field_dict["$exists"] = exists
        if in_ is not UNSET:
            field_dict["$in"] = in_

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _eq = d.pop("$eq", UNSET)
        eq: AdvancedCaseStageStateFilterEq | Unset
        if isinstance(_eq, Unset):
            eq = UNSET
        else:
            eq = AdvancedCaseStageStateFilterEq(_eq)

        _neq = d.pop("$neq", UNSET)
        neq: AdvancedCaseStageStateFilterNeq | Unset
        if isinstance(_neq, Unset):
            neq = UNSET
        else:
            neq = AdvancedCaseStageStateFilterNeq(_neq)

        exists = d.pop("$exists", UNSET)

        _in_ = d.pop("$in", UNSET)
        in_: list[CaseStageStateEnum] | Unset = UNSET
        if _in_ is not UNSET:
            in_ = []
            for in_item_data in _in_:
                in_item = CaseStageStateEnum(in_item_data)

                in_.append(in_item)

        advanced_case_stage_state_filter = cls(
            eq=eq,
            neq=neq,
            exists=exists,
            in_=in_,
        )

        advanced_case_stage_state_filter.additional_properties = d
        return advanced_case_stage_state_filter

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
