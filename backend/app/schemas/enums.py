from enum import Enum


class ReviewStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    CORRECTED = "CORRECTED"


class PriceStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    ON_REQUEST = "ON_REQUEST"
    NOT_OFFERED = "NOT_OFFERED"


class DocumentStatus(str, Enum):
    RECEIVED = "RECEIVED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    COMPLETED_WITH_REVIEW = "COMPLETED_WITH_REVIEW"
    FAILED = "FAILED"


class ReviewAction(str, Enum):
    APPROVE = "APPROVE"
    CORRECT = "CORRECT"
