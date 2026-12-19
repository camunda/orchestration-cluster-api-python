from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.cursor_based_backward_pagination import CursorBasedBackwardPagination
    from ..models.cursor_based_forward_pagination import CursorBasedForwardPagination
    from ..models.limit_based_pagination import LimitBasedPagination
    from ..models.offset_based_pagination import OffsetBasedPagination
    from ..models.user_task_search_query_filter import UserTaskSearchQueryFilter
    from ..models.user_task_search_query_sort_request import (
        UserTaskSearchQuerySortRequest,
    )


T = TypeVar("T", bound="UserTaskSearchQuery")


@_attrs_define
class UserTaskSearchQuery:
    """User task search query request.

    Attributes:
        sort (list[UserTaskSearchQuerySortRequest] | Unset): Sort field criteria.
        filter_ (UserTaskSearchQueryFilter | Unset): The user task search filters.
        include_variables (list[str] | Unset): The names of the variables to return with each user task. It never
            filters
            user tasks: every user task that matches the filter is returned, each with the named
            variables it has, so a user task that has only some or none of them is still returned.
            An empty array returns an empty `variables` array for every user task. A name repeated
            in the array still counts toward the limit, and its variable is returned once.

            The request is rejected with a 400 `INVALID_ARGUMENT` if it names more than 10
            variables or if `page.limit` is greater than 100. An empty array is not limited.

            Keep the values of the named variables small. The cost of a request grows with the size
            of its page: user tasks × variables × characters per value. Naming short, known
            variables (ids, statuses, amounts) keeps the search fast and does not affect other
            requests served by the cluster; long values make each request heavier, and many of them
            at the same time slow down every other search.
        page (CursorBasedBackwardPagination | CursorBasedForwardPagination | LimitBasedPagination |
            OffsetBasedPagination | Unset): Pagination criteria.
    """

    sort: list[UserTaskSearchQuerySortRequest] | Unset = UNSET
    filter_: UserTaskSearchQueryFilter | Unset = UNSET
    include_variables: list[str] | Unset = UNSET
    page: (
        CursorBasedBackwardPagination
        | CursorBasedForwardPagination
        | LimitBasedPagination
        | OffsetBasedPagination
        | Unset
    ) = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.cursor_based_forward_pagination import (
            CursorBasedForwardPagination,  # noqa: PLC0415
        )
        from ..models.limit_based_pagination import (
            LimitBasedPagination,  # noqa: PLC0415
        )
        from ..models.offset_based_pagination import (
            OffsetBasedPagination,  # noqa: PLC0415
        )

        sort: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.sort, Unset):
            sort = []
            for sort_item_data in self.sort:
                sort_item = sort_item_data.to_dict()
                sort.append(sort_item)

        filter_: dict[str, Any] | Unset = UNSET
        if not isinstance(self.filter_, Unset):
            filter_ = self.filter_.to_dict()

        include_variables: list[str] | Unset = UNSET
        if not isinstance(self.include_variables, Unset):
            include_variables = self.include_variables

        page: dict[str, Any] | Unset
        if isinstance(self.page, Unset):
            page = UNSET
        elif isinstance(self.page, LimitBasedPagination):
            page = self.page.to_dict()
        elif isinstance(self.page, OffsetBasedPagination):
            page = self.page.to_dict()
        elif isinstance(self.page, CursorBasedForwardPagination):
            page = self.page.to_dict()
        else:
            page = self.page.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if sort is not UNSET:
            field_dict["sort"] = sort
        if filter_ is not UNSET:
            field_dict["filter"] = filter_
        if include_variables is not UNSET:
            field_dict["includeVariables"] = include_variables
        if page is not UNSET:
            field_dict["page"] = page

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.cursor_based_backward_pagination import (
            CursorBasedBackwardPagination,  # noqa: PLC0415
        )
        from ..models.cursor_based_forward_pagination import (
            CursorBasedForwardPagination,  # noqa: PLC0415
        )
        from ..models.limit_based_pagination import (
            LimitBasedPagination,  # noqa: PLC0415
        )
        from ..models.offset_based_pagination import (
            OffsetBasedPagination,  # noqa: PLC0415
        )
        from ..models.user_task_search_query_filter import (
            UserTaskSearchQueryFilter,  # noqa: PLC0415
        )
        from ..models.user_task_search_query_sort_request import (
            UserTaskSearchQuerySortRequest,  # noqa: PLC0415
        )

        d = dict(src_dict)
        _sort = d.pop("sort", UNSET)
        sort: list[UserTaskSearchQuerySortRequest] | Unset = UNSET
        if _sort is not UNSET:
            sort = []
            for sort_item_data in _sort:
                sort_item = UserTaskSearchQuerySortRequest.from_dict(sort_item_data)

                sort.append(sort_item)

        _filter_ = d.pop("filter", UNSET)
        filter_: UserTaskSearchQueryFilter | Unset
        if isinstance(_filter_, Unset):
            filter_ = UNSET
        else:
            filter_ = UserTaskSearchQueryFilter.from_dict(_filter_)

        include_variables = cast(list[str], d.pop("includeVariables", UNSET))

        def _parse_page(
            data: object,
        ) -> (
            CursorBasedBackwardPagination
            | CursorBasedForwardPagination
            | LimitBasedPagination
            | OffsetBasedPagination
            | Unset
        ):
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()

                data = cast(dict[str, Any], data)
                page_type_0 = LimitBasedPagination.from_dict(data)

                return page_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()

                data = cast(dict[str, Any], data)
                page_type_1 = OffsetBasedPagination.from_dict(data)

                return page_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()

                data = cast(dict[str, Any], data)
                page_type_2 = CursorBasedForwardPagination.from_dict(data)

                return page_type_2
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()

            data = cast(dict[str, Any], data)
            page_type_3 = CursorBasedBackwardPagination.from_dict(data)

            return page_type_3

        page = _parse_page(d.pop("page", UNSET))

        user_task_search_query = cls(
            sort=sort,
            filter_=filter_,
            include_variables=include_variables,
            page=page,
        )

        return user_task_search_query
