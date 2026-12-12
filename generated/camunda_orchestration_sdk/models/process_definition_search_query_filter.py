from __future__ import annotations
from camunda_orchestration_sdk.semantic_types import ProcessDefinitionKey, TenantId

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.process_definition_search_query_filter_state import (
    ProcessDefinitionSearchQueryFilterState,
)
from ..types import UNSET, Unset, str_any_dict_factory

if TYPE_CHECKING:
    from ..models.advanced_string_filter import AdvancedStringFilter
    from ..models.process_definition_filter_fields import ProcessDefinitionFilterFields


T = TypeVar("T", bound="ProcessDefinitionSearchQueryFilter")


@_attrs_define
class ProcessDefinitionSearchQueryFilter:
    """The process definition search filters.

    Attributes:
        name (AdvancedStringFilter | str | Unset): Name of this process definition.
        resource_name (str | Unset): Resource name of this process definition.
        version (int | Unset): Version of this process definition.
        version_tag (str | Unset): Version tag of this process definition.
        process_definition_id (AdvancedStringFilter | str | Unset): Process definition ID of this process definition.
        tenant_id (str | Unset): Tenant ID of this process definition. Example: customer-service.
        process_definition_key (str | Unset): The key for this process definition. Example: 2251799813686749.
        has_start_form (bool | Unset): Indicates whether the start event of the process has an associated Form Key.
        state (ProcessDefinitionSearchQueryFilterState | Unset): Filter by the process definition's state.
            When not set, process definitions in any state are returned.
            Set to `ACTIVE` to exclude draining, deleted, and suspended definitions (recommended for most use cases).
            Set to `DRAINING` to return only definitions that are being deleted but still have
            active process instances draining.
            Set to `DELETED` to return only definitions that have been deleted but are still
            retained in secondary storage.
            Set to `SUSPENDED` to return only definitions that are suspended: no new process instances can be created from
            them.
        is_latest_version (bool | Unset): Whether to only return the latest version of each process definition.
            When using this filter, pagination functionality is limited, you can only paginate forward using `after` and
            `limit`.
            The response contains no `startCursor` in the `page`, and requests ignore the `from` and `before` in the `page`.
            When using this filter, sorting is limited to `processDefinitionId` and `tenantId` fields only.
        or_ (list[ProcessDefinitionFilterFields] | Unset): Defines a list of alternative filter groups combined using OR
            logic. Each object in the array is evaluated independently, and the filter matches if any one of them is
            satisfied.
            Each group must contain at least one field.

            Top-level fields and the `$or` clause are combined using AND logic, meaning (top-level filters) AND (any of the
            `$or` filters) must match.

            When used together with `isLatestVersion`, the filters are applied first and the latest version is then picked
            among the matching process definitions.
            <br>
            <em>Example:</em>

            ```json
            {
              "isLatestVersion": true,
              "$or": [
                { "processDefinitionId": { "$like": "*invoice*" } },
                { "name": { "$like": "*invoice*" } }
              ]
            }
            ```
            This matches process definitions whose <code>processDefinitionId</code> or <code>name</code> contains
            <em>invoice</em>.
    """

    name: AdvancedStringFilter | str | Unset = UNSET
    resource_name: str | Unset = UNSET
    version: int | Unset = UNSET
    version_tag: str | Unset = UNSET
    process_definition_id: AdvancedStringFilter | str | Unset = UNSET
    tenant_id: TenantId | Unset = UNSET
    process_definition_key: ProcessDefinitionKey | Unset = UNSET
    has_start_form: bool | Unset = UNSET
    state: ProcessDefinitionSearchQueryFilterState | Unset = UNSET
    is_latest_version: bool | Unset = UNSET
    or_: list[ProcessDefinitionFilterFields] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(
        init=False, factory=str_any_dict_factory
    )

    def to_dict(self) -> dict[str, Any]:
        from ..models.advanced_string_filter import (
            AdvancedStringFilter,  # noqa: PLC0415
        )

        name: dict[str, Any] | str | Unset
        if isinstance(self.name, Unset):
            name = UNSET
        elif isinstance(self.name, AdvancedStringFilter):
            name = self.name.to_dict()
        else:
            name = self.name

        resource_name = self.resource_name

        version = self.version

        version_tag = self.version_tag

        process_definition_id: dict[str, Any] | str | Unset
        if isinstance(self.process_definition_id, Unset):
            process_definition_id = UNSET
        elif isinstance(self.process_definition_id, AdvancedStringFilter):
            process_definition_id = self.process_definition_id.to_dict()
        else:
            process_definition_id = self.process_definition_id

        tenant_id = self.tenant_id

        process_definition_key = self.process_definition_key

        has_start_form = self.has_start_form

        state: str | Unset = UNSET
        if not isinstance(self.state, Unset):
            state = self.state.value

        is_latest_version = self.is_latest_version

        or_: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.or_, Unset):
            or_ = []
            for or_item_data in self.or_:
                or_item = or_item_data.to_dict()
                or_.append(or_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if resource_name is not UNSET:
            field_dict["resourceName"] = resource_name
        if version is not UNSET:
            field_dict["version"] = version
        if version_tag is not UNSET:
            field_dict["versionTag"] = version_tag
        if process_definition_id is not UNSET:
            field_dict["processDefinitionId"] = process_definition_id
        if tenant_id is not UNSET:
            field_dict["tenantId"] = tenant_id
        if process_definition_key is not UNSET:
            field_dict["processDefinitionKey"] = process_definition_key
        if has_start_form is not UNSET:
            field_dict["hasStartForm"] = has_start_form
        if state is not UNSET:
            field_dict["state"] = state
        if is_latest_version is not UNSET:
            field_dict["isLatestVersion"] = is_latest_version
        if or_ is not UNSET:
            field_dict["$or"] = or_

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.advanced_string_filter import (
            AdvancedStringFilter,  # noqa: PLC0415
        )
        from ..models.process_definition_filter_fields import (
            ProcessDefinitionFilterFields,  # noqa: PLC0415
        )

        d = dict(src_dict)

        def _parse_name(data: object) -> AdvancedStringFilter | str | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()

                data = cast(dict[str, Any], data)
                name_type_1 = AdvancedStringFilter.from_dict(data)

                return name_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdvancedStringFilter | str | Unset, data)

        name = _parse_name(d.pop("name", UNSET))

        resource_name = d.pop("resourceName", UNSET)

        version = d.pop("version", UNSET)

        version_tag = d.pop("versionTag", UNSET)

        def _parse_process_definition_id(
            data: object,
        ) -> AdvancedStringFilter | str | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()

                data = cast(dict[str, Any], data)
                process_definition_id_type_1 = AdvancedStringFilter.from_dict(data)

                return process_definition_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdvancedStringFilter | str | Unset, data)

        process_definition_id = _parse_process_definition_id(
            d.pop("processDefinitionId", UNSET)
        )

        tenant_id = (
            TenantId(_val) if (_val := d.pop("tenantId", UNSET)) is not UNSET else UNSET
        )

        process_definition_key = (
            ProcessDefinitionKey(_val)
            if (_val := d.pop("processDefinitionKey", UNSET)) is not UNSET
            else UNSET
        )

        has_start_form = d.pop("hasStartForm", UNSET)

        _state = d.pop("state", UNSET)
        state: ProcessDefinitionSearchQueryFilterState | Unset
        if isinstance(_state, Unset):
            state = UNSET
        else:
            state = ProcessDefinitionSearchQueryFilterState(_state)

        is_latest_version = d.pop("isLatestVersion", UNSET)

        _or_ = d.pop("$or", UNSET)
        or_: list[ProcessDefinitionFilterFields] | Unset = UNSET
        if _or_ is not UNSET:
            or_ = []
            for or_item_data in _or_:
                or_item = ProcessDefinitionFilterFields.from_dict(or_item_data)

                or_.append(or_item)

        process_definition_search_query_filter = cls(
            name=name,
            resource_name=resource_name,
            version=version,
            version_tag=version_tag,
            process_definition_id=process_definition_id,
            tenant_id=tenant_id,
            process_definition_key=process_definition_key,
            has_start_form=has_start_form,
            state=state,
            is_latest_version=is_latest_version,
            or_=or_,
        )

        process_definition_search_query_filter.additional_properties = d
        return process_definition_search_query_filter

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
