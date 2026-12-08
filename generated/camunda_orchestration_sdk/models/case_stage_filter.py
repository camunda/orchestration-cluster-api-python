from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.case_stage_state_exact_match import CaseStageStateExactMatch
from ..types import UNSET, Unset, str_any_dict_factory

if TYPE_CHECKING:
    from ..models.advanced_case_stage_state_filter import AdvancedCaseStageStateFilter
    from ..models.advanced_element_id_filter import AdvancedElementIdFilter


T = TypeVar("T", bound="CaseStageFilter")


@_attrs_define
class CaseStageFilter:
    """Case stage search filter.

    Attributes:
        element_id (AdvancedElementIdFilter | str | Unset): The BPMN element id of the stage.
        state (AdvancedCaseStageStateFilter | CaseStageStateExactMatch | Unset): The state of the stage.
    """

    element_id: AdvancedElementIdFilter | str | Unset = UNSET
    state: AdvancedCaseStageStateFilter | CaseStageStateExactMatch | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(
        init=False, factory=str_any_dict_factory
    )

    def to_dict(self) -> dict[str, Any]:
        from ..models.advanced_element_id_filter import (
            AdvancedElementIdFilter,  # noqa: PLC0415
        )

        element_id: dict[str, Any] | str | Unset
        if isinstance(self.element_id, Unset):
            element_id = UNSET
        elif isinstance(self.element_id, AdvancedElementIdFilter):
            element_id = self.element_id.to_dict()
        else:
            element_id = self.element_id

        state: dict[str, Any] | str | Unset
        if isinstance(self.state, Unset):
            state = UNSET
        elif isinstance(self.state, CaseStageStateExactMatch):
            state = self.state.value
        else:
            state = self.state.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if element_id is not UNSET:
            field_dict["elementId"] = element_id
        if state is not UNSET:
            field_dict["state"] = state

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.advanced_case_stage_state_filter import (
            AdvancedCaseStageStateFilter,  # noqa: PLC0415
        )
        from ..models.advanced_element_id_filter import (
            AdvancedElementIdFilter,  # noqa: PLC0415
        )

        d = dict(src_dict)

        def _parse_element_id(data: object) -> AdvancedElementIdFilter | str | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()

                data = cast(dict[str, Any], data)
                element_id_type_1 = AdvancedElementIdFilter.from_dict(data)

                return element_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdvancedElementIdFilter | str | Unset, data)

        element_id = _parse_element_id(d.pop("elementId", UNSET))

        def _parse_state(
            data: object,
        ) -> AdvancedCaseStageStateFilter | CaseStageStateExactMatch | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                state_type_0 = CaseStageStateExactMatch(data)

                return state_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()

            data = cast(dict[str, Any], data)
            state_type_1 = AdvancedCaseStageStateFilter.from_dict(data)

            return state_type_1

        state = _parse_state(d.pop("state", UNSET))

        case_stage_filter = cls(
            element_id=element_id,
            state=state,
        )

        case_stage_filter.additional_properties = d
        return case_stage_filter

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
