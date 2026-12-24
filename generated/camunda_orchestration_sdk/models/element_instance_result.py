from __future__ import annotations
from camunda_orchestration_sdk._required_fields import RequiredFields
from camunda_orchestration_sdk.semantic_types import (
    ElementId,
    ElementInstanceKey,
    IncidentKey,
    ProcessDefinitionId,
    ProcessDefinitionKey,
    ProcessInstanceKey,
    TenantId,
)

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import str_any_dict_factory
from attrs import field as _attrs_field
from dateutil.parser import isoparse

from ..models.element_instance_result_state import ElementInstanceResultState
from ..models.element_instance_result_type import ElementInstanceResultType

T = TypeVar("T", bound="ElementInstanceResult")


@_attrs_define
class ElementInstanceResult:
    """
    Attributes:
        process_definition_id (None | str): The process definition ID associated to this element instance. This field is
            not
            present for element instances imported by Operate 8.1 or earlier.
             Example: new-account-onboarding-workflow.
        start_date (datetime.datetime): Date when element instance started.
        end_date (datetime.datetime | None): Date when element instance finished.
        element_id (str): The element ID for this element instance. Example: Activity_106kosb.
        element_name (str): The element name for this element instance.
        type_ (ElementInstanceResultType): Type of element as defined set of values. `SEQUENCE_FLOW` is deprecated and
            is never returned, because sequence flows are not element instances. Use `GET /v2/process-
            instances/{processInstanceKey}/sequence-flows` to get sequence flows.
        state (ElementInstanceResultState): State of element instance as defined set of values.
        has_incident (bool): Shows whether this element instance has an incident. If true also an incidentKey is
            provided.
        tenant_id (str): The tenant ID of the incident. Example: customer-service.
        element_instance_key (str): The assigned key, which acts as a unique identifier for this element instance.
            Example: 2251799813686789.
        process_instance_key (str): The process instance key associated to this element instance. Example:
            2251799813690746.
        root_process_instance_key (None | str): The key of the root process instance. The root process instance is the
            top-level
            ancestor in the process instance hierarchy. This field is only present for data
            belonging to process instance hierarchies created in version 8.9 or later.
             Example: 2251799813690746.
        process_definition_key (None | str): The process definition key associated to this element instance. This field
            is not
            present for element instances imported by Operate 8.1.7 or earlier.
             Example: 2251799813686749.
        incident_key (None | str): Incident key associated with this element instance. Example: 2251799813689432.
    """

    process_definition_id: None | ProcessDefinitionId
    start_date: datetime.datetime
    end_date: datetime.datetime | None
    element_id: ElementId
    element_name: str
    type_: ElementInstanceResultType
    state: ElementInstanceResultState
    has_incident: bool
    tenant_id: TenantId
    element_instance_key: ElementInstanceKey
    process_instance_key: ProcessInstanceKey
    root_process_instance_key: None | ProcessInstanceKey
    process_definition_key: None | ProcessDefinitionKey
    incident_key: None | IncidentKey
    additional_properties: dict[str, Any] = _attrs_field(
        init=False, factory=str_any_dict_factory
    )

    def to_dict(self) -> dict[str, Any]:
        process_definition_id: None | ProcessDefinitionId
        process_definition_id = self.process_definition_id

        start_date = self.start_date.isoformat()

        end_date: None | str
        if isinstance(self.end_date, datetime.datetime):
            end_date = self.end_date.isoformat()
        else:
            end_date = self.end_date

        element_id = self.element_id

        element_name = self.element_name

        type_ = self.type_.value

        state = self.state.value

        has_incident = self.has_incident

        tenant_id = self.tenant_id

        element_instance_key = self.element_instance_key

        process_instance_key = self.process_instance_key

        root_process_instance_key: None | ProcessInstanceKey
        root_process_instance_key = self.root_process_instance_key

        process_definition_key: None | ProcessDefinitionKey
        process_definition_key = self.process_definition_key

        incident_key: None | IncidentKey
        incident_key = self.incident_key

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "processDefinitionId": process_definition_id,
                "startDate": start_date,
                "endDate": end_date,
                "elementId": element_id,
                "elementName": element_name,
                "type": type_,
                "state": state,
                "hasIncident": has_incident,
                "tenantId": tenant_id,
                "elementInstanceKey": element_instance_key,
                "processInstanceKey": process_instance_key,
                "rootProcessInstanceKey": root_process_instance_key,
                "processDefinitionKey": process_definition_key,
                "incidentKey": incident_key,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = RequiredFields(src_dict, cls.__name__)

        def _parse_process_definition_id(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        _raw_process_definition_id = _parse_process_definition_id(
            d.pop_required("processDefinitionId")
        )

        process_definition_id = (
            ProcessDefinitionId(_raw_process_definition_id)
            if isinstance(_raw_process_definition_id, str)
            else _raw_process_definition_id
        )

        start_date = isoparse(d.pop_required("startDate"))

        def _parse_end_date(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                end_date_type_0 = isoparse(data)

                return end_date_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        end_date = _parse_end_date(d.pop_required("endDate"))

        element_id = ElementId(d.pop_required("elementId"))

        element_name = d.pop_required("elementName")

        type_ = ElementInstanceResultType(d.pop_required("type"))

        state = ElementInstanceResultState(d.pop_required("state"))

        has_incident = d.pop_required("hasIncident")

        tenant_id = TenantId(d.pop_required("tenantId"))

        element_instance_key = ElementInstanceKey(d.pop_required("elementInstanceKey"))

        process_instance_key = ProcessInstanceKey(d.pop_required("processInstanceKey"))

        def _parse_root_process_instance_key(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        _raw_root_process_instance_key = _parse_root_process_instance_key(
            d.pop_required("rootProcessInstanceKey")
        )

        root_process_instance_key = (
            ProcessInstanceKey(_raw_root_process_instance_key)
            if isinstance(_raw_root_process_instance_key, str)
            else _raw_root_process_instance_key
        )

        def _parse_process_definition_key(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        _raw_process_definition_key = _parse_process_definition_key(
            d.pop_required("processDefinitionKey")
        )

        process_definition_key = (
            ProcessDefinitionKey(_raw_process_definition_key)
            if isinstance(_raw_process_definition_key, str)
            else _raw_process_definition_key
        )

        def _parse_incident_key(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        _raw_incident_key = _parse_incident_key(d.pop_required("incidentKey"))

        incident_key = (
            IncidentKey(_raw_incident_key)
            if isinstance(_raw_incident_key, str)
            else _raw_incident_key
        )

        element_instance_result = cls(
            process_definition_id=process_definition_id,
            start_date=start_date,
            end_date=end_date,
            element_id=element_id,
            element_name=element_name,
            type_=type_,
            state=state,
            has_incident=has_incident,
            tenant_id=tenant_id,
            element_instance_key=element_instance_key,
            process_instance_key=process_instance_key,
            root_process_instance_key=root_process_instance_key,
            process_definition_key=process_definition_key,
            incident_key=incident_key,
        )

        element_instance_result.additional_properties = d
        return element_instance_result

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
