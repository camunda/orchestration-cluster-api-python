from __future__ import annotations
from camunda_orchestration_sdk._required_fields import RequiredFields

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="StubCallActivitiesInstruction")


@_attrs_define
class StubCallActivitiesInstruction:
    """Stubs every call activity in the process instance tree that calls one of the listed
    processes. Instead of starting the called process, the engine creates a job of kind
    `CALL_ACTIVITY_STUB` for the call activity, which waits until a job worker completes it.
    The job type is `io.camunda.zeebe:callActivityStub:<called process id>`, for example
    `io.camunda.zeebe:callActivityStub:child-a`.

    This instruction is an alpha feature and may be subject to change
    in future releases.

    Requests that combine this instruction with `awaitCompletion` set to `true` are rejected.

        Attributes:
            type_ (str): The type of the runtime instruction, `STUB_CALL_ACTIVITIES`. Example: STUB_CALL_ACTIVITIES.
            process_definition_ids (list[str]): The ids of the called processes (BPMN process ids). Every call activity that
                calls one
                of them is stubbed.
    """

    type_: str
    process_definition_ids: list[str]

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_

        process_definition_ids = self.process_definition_ids

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "type": type_,
                "processDefinitionIds": process_definition_ids,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = RequiredFields(src_dict, cls.__name__)
        type_ = d.pop_required("type")

        process_definition_ids = cast(list[str], d.pop_required("processDefinitionIds"))

        stub_call_activities_instruction = cls(
            type_=type_,
            process_definition_ids=process_definition_ids,
        )

        return stub_call_activities_instruction
