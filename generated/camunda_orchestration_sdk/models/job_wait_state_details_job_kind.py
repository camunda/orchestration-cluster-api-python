from enum import Enum


class JobWaitStateDetailsJobKind(str, Enum):
    AD_HOC_SUB_PROCESS = "AD_HOC_SUB_PROCESS"
    BPMN_ELEMENT = "BPMN_ELEMENT"
    CALL_ACTIVITY_STUB = "CALL_ACTIVITY_STUB"
    EXECUTION_LISTENER = "EXECUTION_LISTENER"
    TASK_LISTENER = "TASK_LISTENER"

    def __str__(self) -> str:
        return str(self.value)
