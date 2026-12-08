from enum import Enum


class CaseStageResultState(str, Enum):
    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"
    NOT_STARTED = "NOT_STARTED"
    TERMINATED = "TERMINATED"

    def __str__(self) -> str:
        return str(self.value)
