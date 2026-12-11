"""
UCIES Ω∞ Legal Execution Tracking

Tracks external legal processes: patent, trademark, CCATS, etc.
"""

from .models import (
    AttorneyInfo,
    FilingInfo,
    LegalExecutionItem,
    LegalExecutionPriority,
    LegalExecutionStatus,
    LegalExecutionType,
)
from .reminders import ReminderScheduler, get_reminder_scheduler
from .service import LegalTrackingService, get_legal_tracking_service

__all__ = [
    "AttorneyInfo",
    "FilingInfo",
    "LegalExecutionItem",
    "LegalExecutionPriority",
    "LegalExecutionStatus",
    "LegalExecutionType",
    "LegalTrackingService",
    "ReminderScheduler",
    "get_legal_tracking_service",
    "get_reminder_scheduler",
]
