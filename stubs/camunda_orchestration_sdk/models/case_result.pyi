from __future__ import annotations

from camunda_orchestration_sdk.semantic_types import (
    BusinessId,
    CaseKey,
    ProcessDefinitionId,
    ProcessInstanceKey,
    TenantId,
)
from collections.abc import Mapping
from typing import Any, TypeVar
from attrs import define as _attrs_define
from ..types import str_any_dict_factory
from attrs import field as _attrs_field
from ..models.case_result_state import CaseResultState
from ..models.case_stage_result import CaseStageResult

T = TypeVar("T", bound="CaseResult")

@_attrs_define
class CaseResult:
    case_key: CaseKey
    process_instance_key: ProcessInstanceKey
    process_definition_id: ProcessDefinitionId
    tenant_id: TenantId
    business_id: None | BusinessId
    title: None | str
    state: CaseResultState
    stages: list[CaseStageResult]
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
