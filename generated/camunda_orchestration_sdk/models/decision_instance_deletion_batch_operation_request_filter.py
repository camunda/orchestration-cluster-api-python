from __future__ import annotations
from camunda_orchestration_sdk.semantic_types import (
    DecisionDefinitionId,
    DecisionEvaluationKey,
    ProcessDefinitionKey,
    ProcessInstanceKey,
    TenantId,
)

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field
from dateutil.parser import isoparse

from ..models.decision_definition_type_enum import DecisionDefinitionTypeEnum
from ..models.decision_instance_state_exact_match import DecisionInstanceStateExactMatch
from ..types import UNSET, Unset, str_any_dict_factory

if TYPE_CHECKING:
    from ..models.advanced_date_time_filter import AdvancedDateTimeFilter
    from ..models.advanced_decision_definition_key_filter import (
        AdvancedDecisionDefinitionKeyFilter,
    )
    from ..models.advanced_decision_evaluation_instance_key_filter import (
        AdvancedDecisionEvaluationInstanceKeyFilter,
    )
    from ..models.advanced_decision_instance_state_filter import (
        AdvancedDecisionInstanceStateFilter,
    )
    from ..models.advanced_decision_requirements_key_filter import (
        AdvancedDecisionRequirementsKeyFilter,
    )
    from ..models.advanced_element_instance_key_filter import (
        AdvancedElementInstanceKeyFilter,
    )
    from ..models.advanced_string_filter import AdvancedStringFilter


T = TypeVar("T", bound="DecisionInstanceDeletionBatchOperationRequestFilter")


@_attrs_define
class DecisionInstanceDeletionBatchOperationRequestFilter:
    """The decision instance filter. At least one property must be set.
    A property whose `$in` or `$notIn` list contains `null`, or that has no usable value
    at all (for example, `{"$in": []}`), is rejected with a `400 Bad Request` error
    rather than being silently ignored.
    An empty list next to another operator (for example, `{"$eq": "1", "$in": []}`) is
    accepted and the empty list is ignored.

        Attributes:
            decision_evaluation_instance_key (AdvancedDecisionEvaluationInstanceKeyFilter | str | Unset): The key of the
                decision evaluation instance.
            state (AdvancedDecisionInstanceStateFilter | DecisionInstanceStateExactMatch | Unset): The state of the decision
                instance.
            evaluation_failure (str | Unset): The evaluation failure of the decision instance.
            evaluation_date (AdvancedDateTimeFilter | datetime.datetime | Unset): The evaluation date of the decision
                instance.
            decision_definition_id (str | Unset): The ID of the DMN decision. Example: new-hire-onboarding-workflow.
            decision_definition_name (str | Unset): The name of the DMN decision.
            decision_definition_version (int | Unset): The version of the decision.
            decision_definition_type (DecisionDefinitionTypeEnum | Unset): The type of the decision. UNSPECIFIED is
                deprecated and should not be used anymore, for removal in 8.10
            tenant_id (str | Unset): The tenant ID of the decision instance. Example: customer-service.
            decision_evaluation_key (str | Unset): The key of the parent decision evaluation. Note that this is not the
                identifier of an individual decision instance; the `decisionEvaluationInstanceKey` is the identifier for a
                decision instance.
                 Example: 2251792362345323.
            process_definition_key (str | Unset): The key of the process definition. Example: 2251799813686749.
            process_instance_key (str | Unset): The key of the process instance. Example: 2251799813690746.
            business_id (AdvancedStringFilter | str | Unset): The business ID of the owning process instance the decision
                instance belongs to. This only works for decision instances created with 8.10 and onwards. Decision instances
                from prior versions and standalone evaluations don't contain this data and cannot be found.
            decision_definition_key (AdvancedDecisionDefinitionKeyFilter | str | Unset): The key of the decision.
            element_instance_key (AdvancedElementInstanceKeyFilter | str | Unset): The key of the element instance this
                decision instance is linked to.
            root_decision_definition_key (AdvancedDecisionDefinitionKeyFilter | str | Unset): The key of the root decision
                definition.
            decision_requirements_key (AdvancedDecisionRequirementsKeyFilter | str | Unset): The key of the decision
                requirements definition.
    """

    decision_evaluation_instance_key: (
        AdvancedDecisionEvaluationInstanceKeyFilter | str | Unset
    ) = UNSET
    state: (
        AdvancedDecisionInstanceStateFilter | DecisionInstanceStateExactMatch | Unset
    ) = UNSET
    evaluation_failure: str | Unset = UNSET
    evaluation_date: AdvancedDateTimeFilter | datetime.datetime | Unset = UNSET
    decision_definition_id: DecisionDefinitionId | Unset = UNSET
    decision_definition_name: str | Unset = UNSET
    decision_definition_version: int | Unset = UNSET
    decision_definition_type: DecisionDefinitionTypeEnum | Unset = UNSET
    tenant_id: TenantId | Unset = UNSET
    decision_evaluation_key: DecisionEvaluationKey | Unset = UNSET
    process_definition_key: ProcessDefinitionKey | Unset = UNSET
    process_instance_key: ProcessInstanceKey | Unset = UNSET
    business_id: AdvancedStringFilter | str | Unset = UNSET
    decision_definition_key: AdvancedDecisionDefinitionKeyFilter | str | Unset = UNSET
    element_instance_key: AdvancedElementInstanceKeyFilter | str | Unset = UNSET
    root_decision_definition_key: AdvancedDecisionDefinitionKeyFilter | str | Unset = (
        UNSET
    )
    decision_requirements_key: AdvancedDecisionRequirementsKeyFilter | str | Unset = (
        UNSET
    )
    additional_properties: dict[str, Any] = _attrs_field(
        init=False, factory=str_any_dict_factory
    )

    def to_dict(self) -> dict[str, Any]:
        from ..models.advanced_decision_definition_key_filter import (
            AdvancedDecisionDefinitionKeyFilter,  # noqa: PLC0415
        )
        from ..models.advanced_decision_evaluation_instance_key_filter import (
            AdvancedDecisionEvaluationInstanceKeyFilter,  # noqa: PLC0415
        )
        from ..models.advanced_decision_requirements_key_filter import (
            AdvancedDecisionRequirementsKeyFilter,  # noqa: PLC0415
        )
        from ..models.advanced_element_instance_key_filter import (
            AdvancedElementInstanceKeyFilter,  # noqa: PLC0415
        )
        from ..models.advanced_string_filter import (
            AdvancedStringFilter,  # noqa: PLC0415
        )

        decision_evaluation_instance_key: dict[str, Any] | str | Unset
        if isinstance(self.decision_evaluation_instance_key, Unset):
            decision_evaluation_instance_key = UNSET
        elif isinstance(
            self.decision_evaluation_instance_key,
            AdvancedDecisionEvaluationInstanceKeyFilter,
        ):
            decision_evaluation_instance_key = (
                self.decision_evaluation_instance_key.to_dict()
            )
        else:
            decision_evaluation_instance_key = self.decision_evaluation_instance_key

        state: dict[str, Any] | str | Unset
        if isinstance(self.state, Unset):
            state = UNSET
        elif isinstance(self.state, DecisionInstanceStateExactMatch):
            state = self.state.value
        else:
            state = self.state.to_dict()

        evaluation_failure = self.evaluation_failure

        evaluation_date: dict[str, Any] | str | Unset
        if isinstance(self.evaluation_date, Unset):
            evaluation_date = UNSET
        elif isinstance(self.evaluation_date, datetime.datetime):
            evaluation_date = self.evaluation_date.isoformat()
        else:
            evaluation_date = self.evaluation_date.to_dict()

        decision_definition_id = self.decision_definition_id

        decision_definition_name = self.decision_definition_name

        decision_definition_version = self.decision_definition_version

        decision_definition_type: str | Unset = UNSET
        if not isinstance(self.decision_definition_type, Unset):
            decision_definition_type = self.decision_definition_type.value

        tenant_id = self.tenant_id

        decision_evaluation_key = self.decision_evaluation_key

        process_definition_key = self.process_definition_key

        process_instance_key = self.process_instance_key

        business_id: dict[str, Any] | str | Unset
        if isinstance(self.business_id, Unset):
            business_id = UNSET
        elif isinstance(self.business_id, AdvancedStringFilter):
            business_id = self.business_id.to_dict()
        else:
            business_id = self.business_id

        decision_definition_key: dict[str, Any] | str | Unset
        if isinstance(self.decision_definition_key, Unset):
            decision_definition_key = UNSET
        elif isinstance(
            self.decision_definition_key, AdvancedDecisionDefinitionKeyFilter
        ):
            decision_definition_key = self.decision_definition_key.to_dict()
        else:
            decision_definition_key = self.decision_definition_key

        element_instance_key: dict[str, Any] | str | Unset
        if isinstance(self.element_instance_key, Unset):
            element_instance_key = UNSET
        elif isinstance(self.element_instance_key, AdvancedElementInstanceKeyFilter):
            element_instance_key = self.element_instance_key.to_dict()
        else:
            element_instance_key = self.element_instance_key

        root_decision_definition_key: dict[str, Any] | str | Unset
        if isinstance(self.root_decision_definition_key, Unset):
            root_decision_definition_key = UNSET
        elif isinstance(
            self.root_decision_definition_key, AdvancedDecisionDefinitionKeyFilter
        ):
            root_decision_definition_key = self.root_decision_definition_key.to_dict()
        else:
            root_decision_definition_key = self.root_decision_definition_key

        decision_requirements_key: dict[str, Any] | str | Unset
        if isinstance(self.decision_requirements_key, Unset):
            decision_requirements_key = UNSET
        elif isinstance(
            self.decision_requirements_key, AdvancedDecisionRequirementsKeyFilter
        ):
            decision_requirements_key = self.decision_requirements_key.to_dict()
        else:
            decision_requirements_key = self.decision_requirements_key

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if decision_evaluation_instance_key is not UNSET:
            field_dict["decisionEvaluationInstanceKey"] = (
                decision_evaluation_instance_key
            )
        if state is not UNSET:
            field_dict["state"] = state
        if evaluation_failure is not UNSET:
            field_dict["evaluationFailure"] = evaluation_failure
        if evaluation_date is not UNSET:
            field_dict["evaluationDate"] = evaluation_date
        if decision_definition_id is not UNSET:
            field_dict["decisionDefinitionId"] = decision_definition_id
        if decision_definition_name is not UNSET:
            field_dict["decisionDefinitionName"] = decision_definition_name
        if decision_definition_version is not UNSET:
            field_dict["decisionDefinitionVersion"] = decision_definition_version
        if decision_definition_type is not UNSET:
            field_dict["decisionDefinitionType"] = decision_definition_type
        if tenant_id is not UNSET:
            field_dict["tenantId"] = tenant_id
        if decision_evaluation_key is not UNSET:
            field_dict["decisionEvaluationKey"] = decision_evaluation_key
        if process_definition_key is not UNSET:
            field_dict["processDefinitionKey"] = process_definition_key
        if process_instance_key is not UNSET:
            field_dict["processInstanceKey"] = process_instance_key
        if business_id is not UNSET:
            field_dict["businessId"] = business_id
        if decision_definition_key is not UNSET:
            field_dict["decisionDefinitionKey"] = decision_definition_key
        if element_instance_key is not UNSET:
            field_dict["elementInstanceKey"] = element_instance_key
        if root_decision_definition_key is not UNSET:
            field_dict["rootDecisionDefinitionKey"] = root_decision_definition_key
        if decision_requirements_key is not UNSET:
            field_dict["decisionRequirementsKey"] = decision_requirements_key

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.advanced_date_time_filter import (
            AdvancedDateTimeFilter,  # noqa: PLC0415
        )
        from ..models.advanced_decision_definition_key_filter import (
            AdvancedDecisionDefinitionKeyFilter,  # noqa: PLC0415
        )
        from ..models.advanced_decision_evaluation_instance_key_filter import (
            AdvancedDecisionEvaluationInstanceKeyFilter,  # noqa: PLC0415
        )
        from ..models.advanced_decision_instance_state_filter import (
            AdvancedDecisionInstanceStateFilter,  # noqa: PLC0415
        )
        from ..models.advanced_decision_requirements_key_filter import (
            AdvancedDecisionRequirementsKeyFilter,  # noqa: PLC0415
        )
        from ..models.advanced_element_instance_key_filter import (
            AdvancedElementInstanceKeyFilter,  # noqa: PLC0415
        )
        from ..models.advanced_string_filter import (
            AdvancedStringFilter,  # noqa: PLC0415
        )

        d = dict(src_dict)

        def _parse_decision_evaluation_instance_key(
            data: object,
        ) -> AdvancedDecisionEvaluationInstanceKeyFilter | str | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()

                data = cast(dict[str, Any], data)
                decision_evaluation_instance_key_type_1 = (
                    AdvancedDecisionEvaluationInstanceKeyFilter.from_dict(data)
                )

                return decision_evaluation_instance_key_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdvancedDecisionEvaluationInstanceKeyFilter | str | Unset, data)

        decision_evaluation_instance_key = _parse_decision_evaluation_instance_key(
            d.pop("decisionEvaluationInstanceKey", UNSET)
        )

        def _parse_state(
            data: object,
        ) -> (
            AdvancedDecisionInstanceStateFilter
            | DecisionInstanceStateExactMatch
            | Unset
        ):
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                state_type_0 = DecisionInstanceStateExactMatch(data)

                return state_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()

            data = cast(dict[str, Any], data)
            state_type_1 = AdvancedDecisionInstanceStateFilter.from_dict(data)

            return state_type_1

        state = _parse_state(d.pop("state", UNSET))

        evaluation_failure = d.pop("evaluationFailure", UNSET)

        def _parse_evaluation_date(
            data: object,
        ) -> AdvancedDateTimeFilter | datetime.datetime | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                evaluation_date_type_0 = isoparse(data)

                return evaluation_date_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()

            data = cast(dict[str, Any], data)
            evaluation_date_type_1 = AdvancedDateTimeFilter.from_dict(data)

            return evaluation_date_type_1

        evaluation_date = _parse_evaluation_date(d.pop("evaluationDate", UNSET))

        decision_definition_id = (
            DecisionDefinitionId(_val)
            if (_val := d.pop("decisionDefinitionId", UNSET)) is not UNSET
            else UNSET
        )

        decision_definition_name = d.pop("decisionDefinitionName", UNSET)

        decision_definition_version = d.pop("decisionDefinitionVersion", UNSET)

        _decision_definition_type = d.pop("decisionDefinitionType", UNSET)
        decision_definition_type: DecisionDefinitionTypeEnum | Unset
        if isinstance(_decision_definition_type, Unset):
            decision_definition_type = UNSET
        else:
            decision_definition_type = DecisionDefinitionTypeEnum(
                _decision_definition_type
            )

        tenant_id = (
            TenantId(_val) if (_val := d.pop("tenantId", UNSET)) is not UNSET else UNSET
        )

        decision_evaluation_key = (
            DecisionEvaluationKey(_val)
            if (_val := d.pop("decisionEvaluationKey", UNSET)) is not UNSET
            else UNSET
        )

        process_definition_key = (
            ProcessDefinitionKey(_val)
            if (_val := d.pop("processDefinitionKey", UNSET)) is not UNSET
            else UNSET
        )

        process_instance_key = (
            ProcessInstanceKey(_val)
            if (_val := d.pop("processInstanceKey", UNSET)) is not UNSET
            else UNSET
        )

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

        def _parse_decision_definition_key(
            data: object,
        ) -> AdvancedDecisionDefinitionKeyFilter | str | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()

                data = cast(dict[str, Any], data)
                decision_definition_key_type_1 = (
                    AdvancedDecisionDefinitionKeyFilter.from_dict(data)
                )

                return decision_definition_key_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdvancedDecisionDefinitionKeyFilter | str | Unset, data)

        decision_definition_key = _parse_decision_definition_key(
            d.pop("decisionDefinitionKey", UNSET)
        )

        def _parse_element_instance_key(
            data: object,
        ) -> AdvancedElementInstanceKeyFilter | str | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()

                data = cast(dict[str, Any], data)
                element_instance_key_type_1 = (
                    AdvancedElementInstanceKeyFilter.from_dict(data)
                )

                return element_instance_key_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdvancedElementInstanceKeyFilter | str | Unset, data)

        element_instance_key = _parse_element_instance_key(
            d.pop("elementInstanceKey", UNSET)
        )

        def _parse_root_decision_definition_key(
            data: object,
        ) -> AdvancedDecisionDefinitionKeyFilter | str | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()

                data = cast(dict[str, Any], data)
                root_decision_definition_key_type_1 = (
                    AdvancedDecisionDefinitionKeyFilter.from_dict(data)
                )

                return root_decision_definition_key_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdvancedDecisionDefinitionKeyFilter | str | Unset, data)

        root_decision_definition_key = _parse_root_decision_definition_key(
            d.pop("rootDecisionDefinitionKey", UNSET)
        )

        def _parse_decision_requirements_key(
            data: object,
        ) -> AdvancedDecisionRequirementsKeyFilter | str | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()

                data = cast(dict[str, Any], data)
                decision_requirements_key_type_1 = (
                    AdvancedDecisionRequirementsKeyFilter.from_dict(data)
                )

                return decision_requirements_key_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdvancedDecisionRequirementsKeyFilter | str | Unset, data)

        decision_requirements_key = _parse_decision_requirements_key(
            d.pop("decisionRequirementsKey", UNSET)
        )

        decision_instance_deletion_batch_operation_request_filter = cls(
            decision_evaluation_instance_key=decision_evaluation_instance_key,
            state=state,
            evaluation_failure=evaluation_failure,
            evaluation_date=evaluation_date,
            decision_definition_id=decision_definition_id,
            decision_definition_name=decision_definition_name,
            decision_definition_version=decision_definition_version,
            decision_definition_type=decision_definition_type,
            tenant_id=tenant_id,
            decision_evaluation_key=decision_evaluation_key,
            process_definition_key=process_definition_key,
            process_instance_key=process_instance_key,
            business_id=business_id,
            decision_definition_key=decision_definition_key,
            element_instance_key=element_instance_key,
            root_decision_definition_key=root_decision_definition_key,
            decision_requirements_key=decision_requirements_key,
        )

        decision_instance_deletion_batch_operation_request_filter.additional_properties = d
        return decision_instance_deletion_batch_operation_request_filter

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
