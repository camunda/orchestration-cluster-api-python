from enum import Enum


class ProcessDefinitionFilterFieldsState(str, Enum):
    ACTIVE = "ACTIVE"
    DELETED = "DELETED"
    DRAINING = "DRAINING"
    SUSPENDED = "SUSPENDED"

    def __str__(self) -> str:
        return str(self.value)
