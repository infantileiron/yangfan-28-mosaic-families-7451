from enum import Enum


class Role(str, Enum):
    ANALYST = "analyst"
    REVIEWER = "reviewer"
    VIEWER = "viewer"


class Stage(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class Decision(str, Enum):
    APPROVE = "approve"
    HOLD = "hold"


class BlindStatus(str, Enum):
    PENDING = "pending"
    RECONCILED = "reconciled"


BLIND_STATUS_LABELS = {
    BlindStatus.PENDING.value: "待核对",
    BlindStatus.RECONCILED.value: "已对账",
}
