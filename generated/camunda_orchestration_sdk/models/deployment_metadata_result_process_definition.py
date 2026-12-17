from __future__ import annotations
from camunda_orchestration_sdk._required_fields import RequiredFields
from camunda_orchestration_sdk.semantic_types import (
    ProcessDefinitionId,
    ProcessDefinitionKey,
    TenantId,
)

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import str_any_dict_factory
from attrs import field as _attrs_field

T = TypeVar("T", bound="DeploymentMetadataResultProcessDefinition")


@_attrs_define
class DeploymentMetadataResultProcessDefinition:
    """Deployed process.

    Attributes:
        process_definition_id (str): The bpmn process ID, as parsed during deployment, together with the version forms a
            unique identifier for a specific process definition.
             Example: new-account-onboarding-workflow.
        process_definition_version (int): The assigned process version.
        resource_name (str): The resource name from which this process was parsed.
        process_name (None | str): The name of the process.
        tenant_id (str): The tenant ID of the deployed process. Example: customer-service.
        process_definition_key (str): The assigned key, which acts as a unique identifier for this process. Example:
            2251799813686749.
    """

    process_definition_id: ProcessDefinitionId
    process_definition_version: int
    resource_name: str
    process_name: None | str
    tenant_id: TenantId
    process_definition_key: ProcessDefinitionKey
    additional_properties: dict[str, Any] = _attrs_field(
        init=False, factory=str_any_dict_factory
    )

    def to_dict(self) -> dict[str, Any]:
        process_definition_id = self.process_definition_id

        process_definition_version = self.process_definition_version

        resource_name = self.resource_name

        process_name: None | str
        process_name = self.process_name

        tenant_id = self.tenant_id

        process_definition_key = self.process_definition_key

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "processDefinitionId": process_definition_id,
                "processDefinitionVersion": process_definition_version,
                "resourceName": resource_name,
                "processName": process_name,
                "tenantId": tenant_id,
                "processDefinitionKey": process_definition_key,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = RequiredFields(src_dict, cls.__name__)
        process_definition_id = ProcessDefinitionId(
            d.pop_required("processDefinitionId")
        )

        process_definition_version = d.pop_required("processDefinitionVersion")

        resource_name = d.pop_required("resourceName")

        def _parse_process_name(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        process_name = _parse_process_name(d.pop("processName", None))

        tenant_id = TenantId(d.pop_required("tenantId"))

        process_definition_key = ProcessDefinitionKey(
            d.pop_required("processDefinitionKey")
        )

        deployment_metadata_result_process_definition = cls(
            process_definition_id=process_definition_id,
            process_definition_version=process_definition_version,
            resource_name=resource_name,
            process_name=process_name,
            tenant_id=tenant_id,
            process_definition_key=process_definition_key,
        )

        deployment_metadata_result_process_definition.additional_properties = d
        return deployment_metadata_result_process_definition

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
