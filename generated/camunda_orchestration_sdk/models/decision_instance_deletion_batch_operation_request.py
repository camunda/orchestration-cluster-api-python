from __future__ import annotations
from camunda_orchestration_sdk._required_fields import RequiredFields

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.decision_instance_deletion_batch_operation_request_filter import (
        DecisionInstanceDeletionBatchOperationRequestFilter,
    )


T = TypeVar("T", bound="DecisionInstanceDeletionBatchOperationRequest")


@_attrs_define
class DecisionInstanceDeletionBatchOperationRequest:
    """The decision instance filter that defines which decision instances should be deleted.

    Attributes:
        filter_ (DecisionInstanceDeletionBatchOperationRequestFilter): The decision instance filter. At least one
            property must be set.
            A property whose `$in` or `$notIn` list contains `null`, or that has no usable value
            at all (for example, `{"$in": []}`), is rejected with a `400 Bad Request` error
            rather than being silently ignored.
            An empty list next to another operator (for example, `{"$eq": "1", "$in": []}`) is
            accepted and the empty list is ignored.
        operation_reference (int | Unset): A reference key chosen by the user that will be part of all records resulting
            from this operation.
            Must be > 0 if provided.
    """

    filter_: DecisionInstanceDeletionBatchOperationRequestFilter
    operation_reference: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        filter_ = self.filter_.to_dict()

        operation_reference = self.operation_reference

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "filter": filter_,
            }
        )
        if operation_reference is not UNSET:
            field_dict["operationReference"] = operation_reference

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.decision_instance_deletion_batch_operation_request_filter import (
            DecisionInstanceDeletionBatchOperationRequestFilter,  # noqa: PLC0415
        )

        d = RequiredFields(src_dict, cls.__name__)
        filter_ = DecisionInstanceDeletionBatchOperationRequestFilter.from_dict(
            d.pop_required("filter")
        )

        operation_reference = d.pop("operationReference", UNSET)

        decision_instance_deletion_batch_operation_request = cls(
            filter_=filter_,
            operation_reference=operation_reference,
        )

        return decision_instance_deletion_batch_operation_request
