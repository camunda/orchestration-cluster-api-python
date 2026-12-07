from enum import Enum


class UserTaskSearchQuerySortRequestField(str, Enum):
    BUSINESSID = "businessId"
    COMPLETIONDATE = "completionDate"
    CREATIONDATE = "creationDate"
    DISPLAYNAME = "displayName"
    DUEDATE = "dueDate"
    FOLLOWUPDATE = "followUpDate"
    NAME = "name"
    PRIORITY = "priority"

    def __str__(self) -> str:
        return str(self.value)
