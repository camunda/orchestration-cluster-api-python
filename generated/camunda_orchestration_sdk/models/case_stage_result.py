from __future__ import annotations
from camunda_orchestration_sdk._required_fields import RequiredFields
from camunda_orchestration_sdk.semantic_types import ElementId

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import str_any_dict_factory
from attrs import field as _attrs_field

from ..models.case_stage_result_state import CaseStageResultState

T = TypeVar("T", bound="CaseStageResult")


@_attrs_define
class CaseStageResult:
    """A stage of a case.

    Attributes:
        element_id (str): The BPMN element id of the stage. Example: Activity_106kosb.
        name (str): The name of the stage, or an empty string if it has none.
        start (bool): Whether the case can start with this stage.
        alternative (bool): Whether the stage is marked as alternative, that is, off the main path of the case.
        state (CaseStageResultState): The state of the stage.
        next_stage_ids (list[str]): The element ids of the stages the case can enter directly after this stage.
    """

    element_id: ElementId
    name: str
    start: bool
    alternative: bool
    state: CaseStageResultState
    next_stage_ids: list[str]
    additional_properties: dict[str, Any] = _attrs_field(
        init=False, factory=str_any_dict_factory
    )

    def to_dict(self) -> dict[str, Any]:
        element_id = self.element_id

        name = self.name

        start = self.start

        alternative = self.alternative

        state = self.state.value

        next_stage_ids = self.next_stage_ids

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "elementId": element_id,
                "name": name,
                "start": start,
                "alternative": alternative,
                "state": state,
                "nextStageIds": next_stage_ids,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = RequiredFields(src_dict, cls.__name__)
        element_id = ElementId(d.pop_required("elementId"))

        name = d.pop_required("name")

        start = d.pop_required("start")

        alternative = d.pop_required("alternative")

        state = CaseStageResultState(d.pop_required("state"))

        next_stage_ids = cast(list[str], d.pop_required("nextStageIds"))

        case_stage_result = cls(
            element_id=element_id,
            name=name,
            start=start,
            alternative=alternative,
            state=state,
            next_stage_ids=next_stage_ids,
        )

        case_stage_result.additional_properties = d
        return case_stage_result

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
