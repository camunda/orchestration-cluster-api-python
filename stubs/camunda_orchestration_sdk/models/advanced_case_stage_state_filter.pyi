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
    eq: AdvancedCaseStageStateFilterEq | Unset = UNSET
    neq: AdvancedCaseStageStateFilterNeq | Unset = UNSET
    exists: bool | Unset = UNSET
    in_: list[CaseStageStateEnum] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(
        init=False, factory=str_any_dict_factory
    )
    def to_dict(self) -> dict[str, Any]: ...
    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T: ...
    @property
    def additional_keys(self) -> list[str]: ...
    def __getitem__(self, key: str) -> Any: ...
    def __setitem__(self, key: str, value: Any) -> None: ...
    def __delitem__(self, key: str) -> None: ...
    def __contains__(self, key: str) -> bool: ...
