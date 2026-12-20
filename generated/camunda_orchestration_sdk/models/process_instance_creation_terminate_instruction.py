from __future__ import annotations
from camunda_orchestration_sdk._required_fields import RequiredFields
from camunda_orchestration_sdk.semantic_types import ElementId

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset, str_any_dict_factory

T = TypeVar("T", bound="ProcessInstanceCreationTerminateInstruction")


@_attrs_define
class ProcessInstanceCreationTerminateInstruction:
    """Terminates the process instance after a specific BPMN element is completed or terminated.

    Attributes:
        after_element_id (str): The id of the element that, once completed or terminated, will cause the process to be
            terminated.
             Example: Activity_106kb.
        type_ (str | Unset): The type of the runtime instruction. Optional since 8.9: an instruction without `type`
            is treated as `TERMINATE_PROCESS_INSTANCE`. The discriminator cannot express this
            default.
             Example: TERMINATE_PROCESS_INSTANCE.
    """

    after_element_id: ElementId
    type_: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(
        init=False, factory=str_any_dict_factory
    )

    def to_dict(self) -> dict[str, Any]:
        after_element_id = self.after_element_id

        type_ = self.type_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "afterElementId": after_element_id,
            }
        )
        if type_ is not UNSET:
            field_dict["type"] = type_

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = RequiredFields(src_dict, cls.__name__)
        after_element_id = ElementId(d.pop_required("afterElementId"))

        type_ = d.pop("type", UNSET)

        process_instance_creation_terminate_instruction = cls(
            after_element_id=after_element_id,
            type_=type_,
        )

        process_instance_creation_terminate_instruction.additional_properties = d
        return process_instance_creation_terminate_instruction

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
