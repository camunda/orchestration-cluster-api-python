from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.case_state_exact_match import CaseStateExactMatch
from ..types import UNSET, Unset, str_any_dict_factory

if TYPE_CHECKING:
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
    """The case search filters.

    Attributes:
        case_key (AdvancedCaseKeyFilter | str | Unset): The unique key of the case.
        process_instance_key (AdvancedProcessInstanceKeyFilter | str | Unset): The key of the process instance the case
            runs in.
        process_definition_id (AdvancedProcessDefinitionIdFilter | str | Unset): The BPMN process id of the process
            definition the case belongs to.
        tenant_id (AdvancedStringFilter | str | Unset): The tenant ID of the case.
        business_id (AdvancedStringFilter | str | Unset): The business id of the case.
        title (AdvancedStringFilter | str | Unset): The title of the case.
        state (AdvancedCaseStateFilter | CaseStateExactMatch | Unset): The state of the case.
        stages (list[CaseStageFilter] | Unset): Filters cases by their stages. A case matches an entry when at least one
            of its
            stages matches all properties of that entry. The case must match all entries.
            At most 10 entries are allowed; a request with more is rejected with a 400
            `INVALID_ARGUMENT`.
    """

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

    def to_dict(self) -> dict[str, Any]:
        from ..models.advanced_case_key_filter import (
            AdvancedCaseKeyFilter,  # noqa: PLC0415
        )
        from ..models.advanced_process_definition_id_filter import (
            AdvancedProcessDefinitionIdFilter,  # noqa: PLC0415
        )
        from ..models.advanced_process_instance_key_filter import (
            AdvancedProcessInstanceKeyFilter,  # noqa: PLC0415
        )
        from ..models.advanced_string_filter import (
            AdvancedStringFilter,  # noqa: PLC0415
        )

        case_key: dict[str, Any] | str | Unset
        if isinstance(self.case_key, Unset):
            case_key = UNSET
        elif isinstance(self.case_key, AdvancedCaseKeyFilter):
            case_key = self.case_key.to_dict()
        else:
            case_key = self.case_key

        process_instance_key: dict[str, Any] | str | Unset
        if isinstance(self.process_instance_key, Unset):
            process_instance_key = UNSET
        elif isinstance(self.process_instance_key, AdvancedProcessInstanceKeyFilter):
            process_instance_key = self.process_instance_key.to_dict()
        else:
            process_instance_key = self.process_instance_key

        process_definition_id: dict[str, Any] | str | Unset
        if isinstance(self.process_definition_id, Unset):
            process_definition_id = UNSET
        elif isinstance(self.process_definition_id, AdvancedProcessDefinitionIdFilter):
            process_definition_id = self.process_definition_id.to_dict()
        else:
            process_definition_id = self.process_definition_id

        tenant_id: dict[str, Any] | str | Unset
        if isinstance(self.tenant_id, Unset):
            tenant_id = UNSET
        elif isinstance(self.tenant_id, AdvancedStringFilter):
            tenant_id = self.tenant_id.to_dict()
        else:
            tenant_id = self.tenant_id

        business_id: dict[str, Any] | str | Unset
        if isinstance(self.business_id, Unset):
            business_id = UNSET
        elif isinstance(self.business_id, AdvancedStringFilter):
            business_id = self.business_id.to_dict()
        else:
            business_id = self.business_id

        title: dict[str, Any] | str | Unset
        if isinstance(self.title, Unset):
            title = UNSET
        elif isinstance(self.title, AdvancedStringFilter):
            title = self.title.to_dict()
        else:
            title = self.title

        state: dict[str, Any] | str | Unset
        if isinstance(self.state, Unset):
            state = UNSET
        elif isinstance(self.state, CaseStateExactMatch):
            state = self.state.value
        else:
            state = self.state.to_dict()

        stages: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.stages, Unset):
            stages = []
            for stages_item_data in self.stages:
                stages_item = stages_item_data.to_dict()
                stages.append(stages_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if case_key is not UNSET:
            field_dict["caseKey"] = case_key
        if process_instance_key is not UNSET:
            field_dict["processInstanceKey"] = process_instance_key
        if process_definition_id is not UNSET:
            field_dict["processDefinitionId"] = process_definition_id
        if tenant_id is not UNSET:
            field_dict["tenantId"] = tenant_id
        if business_id is not UNSET:
            field_dict["businessId"] = business_id
        if title is not UNSET:
            field_dict["title"] = title
        if state is not UNSET:
            field_dict["state"] = state
        if stages is not UNSET:
            field_dict["stages"] = stages

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.advanced_case_key_filter import (
            AdvancedCaseKeyFilter,  # noqa: PLC0415
        )
        from ..models.advanced_case_state_filter import (
            AdvancedCaseStateFilter,  # noqa: PLC0415
        )
        from ..models.advanced_process_definition_id_filter import (
            AdvancedProcessDefinitionIdFilter,  # noqa: PLC0415
        )
        from ..models.advanced_process_instance_key_filter import (
            AdvancedProcessInstanceKeyFilter,  # noqa: PLC0415
        )
        from ..models.advanced_string_filter import (
            AdvancedStringFilter,  # noqa: PLC0415
        )
        from ..models.case_stage_filter import CaseStageFilter  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_case_key(data: object) -> AdvancedCaseKeyFilter | str | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()

                data = cast(dict[str, Any], data)
                case_key_type_1 = AdvancedCaseKeyFilter.from_dict(data)

                return case_key_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdvancedCaseKeyFilter | str | Unset, data)

        case_key = _parse_case_key(d.pop("caseKey", UNSET))

        def _parse_process_instance_key(
            data: object,
        ) -> AdvancedProcessInstanceKeyFilter | str | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()

                data = cast(dict[str, Any], data)
                process_instance_key_type_1 = (
                    AdvancedProcessInstanceKeyFilter.from_dict(data)
                )

                return process_instance_key_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdvancedProcessInstanceKeyFilter | str | Unset, data)

        process_instance_key = _parse_process_instance_key(
            d.pop("processInstanceKey", UNSET)
        )

        def _parse_process_definition_id(
            data: object,
        ) -> AdvancedProcessDefinitionIdFilter | str | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()

                data = cast(dict[str, Any], data)
                process_definition_id_type_1 = (
                    AdvancedProcessDefinitionIdFilter.from_dict(data)
                )

                return process_definition_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdvancedProcessDefinitionIdFilter | str | Unset, data)

        process_definition_id = _parse_process_definition_id(
            d.pop("processDefinitionId", UNSET)
        )

        def _parse_tenant_id(data: object) -> AdvancedStringFilter | str | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()

                data = cast(dict[str, Any], data)
                tenant_id_type_1 = AdvancedStringFilter.from_dict(data)

                return tenant_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdvancedStringFilter | str | Unset, data)

        tenant_id = _parse_tenant_id(d.pop("tenantId", UNSET))

        def _parse_business_id(data: object) -> AdvancedStringFilter | str | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()

                data = cast(dict[str, Any], data)
                business_id_type_1 = AdvancedStringFilter.from_dict(data)

                return business_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdvancedStringFilter | str | Unset, data)

        business_id = _parse_business_id(d.pop("businessId", UNSET))

        def _parse_title(data: object) -> AdvancedStringFilter | str | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()

                data = cast(dict[str, Any], data)
                title_type_1 = AdvancedStringFilter.from_dict(data)

                return title_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdvancedStringFilter | str | Unset, data)

        title = _parse_title(d.pop("title", UNSET))

        def _parse_state(
            data: object,
        ) -> AdvancedCaseStateFilter | CaseStateExactMatch | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                state_type_0 = CaseStateExactMatch(data)

                return state_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()

            data = cast(dict[str, Any], data)
            state_type_1 = AdvancedCaseStateFilter.from_dict(data)

            return state_type_1

        state = _parse_state(d.pop("state", UNSET))

        _stages = d.pop("stages", UNSET)
        stages: list[CaseStageFilter] | Unset = UNSET
        if _stages is not UNSET:
            stages = []
            for stages_item_data in _stages:
                stages_item = CaseStageFilter.from_dict(stages_item_data)

                stages.append(stages_item)

        case_search_query_filter = cls(
            case_key=case_key,
            process_instance_key=process_instance_key,
            process_definition_id=process_definition_id,
            tenant_id=tenant_id,
            business_id=business_id,
            title=title,
            state=state,
            stages=stages,
        )

        case_search_query_filter.additional_properties = d
        return case_search_query_filter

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
