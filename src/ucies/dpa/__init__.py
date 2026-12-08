"""
UCIES Ω∞ Data Processing Addendum (DPA) Onboarding Integration.

Provides DPA acceptance flow for SaaS onboarding.
"""

from .models import (
    DataSubjectRequest,
    DataSubjectRequestStatus,
    DataSubjectRequestType,
    DPAAcceptance,
    DPAOnboardingFlow,
    DPAStatus,
)
from .service import DPAService, DPAServiceConfig, get_dpa_service

__all__ = [
    "DPAAcceptance",
    "DPAOnboardingFlow",
    "DPAService",
    "DPAServiceConfig",
    "DPAStatus",
    "DataSubjectRequest",
    "DataSubjectRequestStatus",
    "DataSubjectRequestType",
    "get_dpa_service",
]
