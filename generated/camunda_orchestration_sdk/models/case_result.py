from __future__ import annotations
from camunda_orchestration_sdk._required_fields import RequiredFields
from camunda_orchestration_sdk.semantic_types import (
    BusinessId,
    CaseKey,
    ProcessDefinitionId,
    ProcessInstanceKey,
    TenantId,
)

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import str_any_dict_factory
from attrs import field as _attrs_field

from ..models.case_result_state import CaseResultState

if TYPE_CHECKING:
    from ..models.case_stage_result import CaseStageResult


T = TypeVar("T", bound="CaseResult")


@_attrs_define
class CaseResult:
    """
    Attributes:
        case_key (str): The unique key of the case. Example: 2251799813690746.
        process_instance_key (str): The key of the process instance the case runs in. Example: 2251799813690746.
        process_definition_id (str): The BPMN process id of the process definition the case belongs to. Example: new-
            account-onboarding-workflow.
        tenant_id (str): The tenant ID of the case. Example: customer-service.
        business_id (None | str): The business id of the case, or `null` if none was provided. Example: order-12345.
        title (None | str): The title of the case, or `null` if it has none.
        state (CaseResultState): The state of the case.
        stages (list[CaseStageResult]): The stages of the case with their state and the stage graph.
    """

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

    def to_dict(self) -> dict[str, Any]:
        case_key = self.case_key

        process_instance_key = self.process_instance_key

        process_definition_id = self.process_definition_id

        tenant_id = self.tenant_id

        business_id: None | BusinessId
        business_id = self.business_id

        title: None | str
        title = self.title

        state = self.state.value

        stages: list[dict[str, Any]] = []
        for stages_item_data in self.stages:
            stages_item = stages_item_data.to_dict()
            stages.append(stages_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "caseKey": case_key,
                "processInstanceKey": process_instance_key,
                "processDefinitionId": process_definition_id,
                "tenantId": tenant_id,
                "businessId": business_id,
                "title": title,
                "state": state,
                "stages": stages,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.case_stage_result import CaseStageResult  # noqa: PLC0415

        d = RequiredFields(src_dict, cls.__name__)
        case_key = CaseKey(d.pop_required("caseKey"))

        process_instance_key = ProcessInstanceKey(d.pop_required("processInstanceKey"))

        process_definition_id = ProcessDefinitionId(
            d.pop_required("processDefinitionId")
        )

        tenant_id = TenantId(d.pop_required("tenantId"))

        def _parse_business_id(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        _raw_business_id = _parse_business_id(d.pop_required("businessId"))

        business_id = (
            BusinessId(_raw_business_id)
            if isinstance(_raw_business_id, str)
            else _raw_business_id
        )

        def _parse_title(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        title = _parse_title(d.pop_required("title"))

        state = CaseResultState(d.pop_required("state"))

        stages: list[CaseStageResult] = []
        _stages = d.pop_required("stages")
        for stages_item_data in _stages:
            stages_item = CaseStageResult.from_dict(stages_item_data)

            stages.append(stages_item)

        case_result = cls(
            case_key=case_key,
            process_instance_key=process_instance_key,
            process_definition_id=process_definition_id,
            tenant_id=tenant_id,
            business_id=business_id,
            title=title,
            state=state,
            stages=stages,
        )

        case_result.additional_properties = d
        return case_result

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
