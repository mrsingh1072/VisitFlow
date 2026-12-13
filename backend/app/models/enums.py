from enum import StrEnum

class LeadStatus(StrEnum):
    NEW = "New"
    CONTACTED = "Contacted"
    INTERESTED = "Interested"
    CONVERTED = "Converted"
    LOST = "Lost"

class VisitStatus(StrEnum):
    SCHEDULED = "Scheduled"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"
    RESCHEDULED = "Rescheduled"

class FollowUpStatus(StrEnum):
    PENDING = "Pending"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"
