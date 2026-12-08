from enum import Enum


class CaseSearchQuerySortRequestField(str, Enum):
    BUSINESSID = "businessId"
    CASEKEY = "caseKey"
    PROCESSDEFINITIONID = "processDefinitionId"
    PROCESSINSTANCEKEY = "processInstanceKey"
    STATE = "state"
    TENANTID = "tenantId"
    TITLE = "title"

    def __str__(self) -> str:
        return str(self.value)
