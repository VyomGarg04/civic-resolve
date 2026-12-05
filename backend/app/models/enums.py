import enum


class RoleName(str, enum.Enum):
    CITIZEN = "citizen"
    STAFF = "staff"
    OFFICER = "officer"
    ADMIN = "admin"


class ComplaintStatus(str, enum.Enum):
    SUBMITTED = "Submitted"
    UNDER_REVIEW = "Under Review"
    ASSIGNED = "Assigned"
    IN_PROGRESS = "In Progress"
    RESOLUTION_SUBMITTED = "Resolution Submitted"
    AWAITING_VERIFICATION = "Awaiting Verification"
    RESOLVED = "Resolved"
    REJECTED = "Rejected"
    REOPENED = "Reopened"
    ON_HOLD = "On Hold"


class PriorityLevel(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SourceType(str, enum.Enum):
    TEXT = "text"
    IMAGE = "image"
    VOICE = "voice"
    MULTIMODAL = "multimodal"


class EvidenceType(str, enum.Enum):
    IMAGE = "image"
    AUDIO = "audio"
    DOCUMENT = "document"


class LocationSource(str, enum.Enum):
    USER_PIN = "user_pin"
    AI_EXTRACTED = "ai_extracted"
    OFFICER_CORRECTED = "officer_corrected"


class DuplicateStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"


class AssignmentType(str, enum.Enum):
    AUTO_SUGGESTED = "auto_suggested"
    OFFICER_CONFIRMED = "officer_confirmed"
    MANUAL_REASSIGNMENT = "manual_reassignment"


class VerificationStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class NotificationEventType(str, enum.Enum):
    COMPLAINT_SUBMITTED = "complaint_submitted"
    COMPLAINT_ASSIGNED = "complaint_assigned"
    DEPARTMENT_CHANGED = "department_changed"
    STATUS_CHANGED = "status_changed"
    INFO_REQUESTED = "info_requested"
    RESOLUTION_SUBMITTED = "resolution_submitted"
    COMPLAINT_RESOLVED = "complaint_resolved"
