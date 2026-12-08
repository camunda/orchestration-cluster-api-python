from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from attrs import define as _attrs_define
from attrs import field as _attrs_field
from ..models.case_state_exact_match import CaseStateExactMatch
from ..types import UNSET, Unset, str_any_dict_factory
from ..models.advanced_case_key_filter import AdvancedCaseKeyFilter
from ..models.advanced_case_state_filter import AdvancedCaseStateFilter
from ..models.advanced_process_definition_id_filter import (
    AdvancedProcessDefinitionIdFilter,
)
from ..models.advanced_process_instance_key_filter import (
    AdvancedProcessInstanceKeyFilter,
)
from ..models.advanced_string_filter import AdvancedStringFilter
from ..models.case_stage_filter import CaseStageFilter

T = TypeVar("T", bound="CaseSearchQueryFilter")

@_attrs_define
class CaseSearchQueryFilter:
    case_key: AdvancedCaseKeyFilter | str | Unset = UNSET
    process_instance_key: AdvancedProcessInstanceKeyFilter | str | Unset = UNSET
    process_definition_id: AdvancedProcessDefinitionIdFilter | str | Unset = UNSET
    tenant_id: AdvancedStringFilter | str | Unset = UNSET
    business_id: AdvancedStringFilter | str | Unset = UNSET
    title: AdvancedStringFilter | str | Unset = UNSET
    state: AdvancedCaseStateFilter | CaseStateExactMatch | Unset = UNSET
    stages: list[CaseStageFilter] | Unset = UNSET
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
