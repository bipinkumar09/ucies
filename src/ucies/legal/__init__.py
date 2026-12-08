"""
UCIES Ω∞ Legal Execution Tracking

Tracks external legal processes: patent, trademark, CCATS, etc.
"""

from .models import (
    LegalExecutionItem,
    LegalExecutionType,
    LegalExecutionStatus,
    LegalExecutionPriority,
    AttorneyInfo,
    FilingInfo,
)
from .service import LegalTrackingService, get_legal_tracking_service
from .reminders import ReminderScheduler, get_reminder_scheduler

__all__ = [
    "LegalExecutionItem",
    "LegalExecutionType",
    "LegalExecutionStatus",
    "LegalExecutionPriority",
    "AttorneyInfo",
    "FilingInfo",
    "LegalTrackingService",
    "get_legal_tracking_service",
    "ReminderScheduler",
    "get_reminder_scheduler",
]