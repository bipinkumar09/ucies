"""
DPA data models for UCIES Ω∞ SaaS onboarding.
"""

import json
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum, StrEnum
from typing import Any


class DatetimeEncoder(json.JSONEncoder):
    """JSON encoder that handles datetime objects."""

    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, Enum):
            return obj.value
        return super().default(obj)


class DPAStatus(StrEnum):
    """DPA acceptance status."""

    PENDING = "pending"  # Not yet presented to customer
    PRESENTED = "presented"  # DPA presented, awaiting acceptance
    ACCEPTED = "accepted"  # DPA accepted by customer
    REJECTED = "rejected"  # DPA rejected by customer
    EXPIRED = "expired"  # DPA offer expired
    WITHDRAWN = "withdrawn"  # Customer withdrew acceptance


class DataSubjectRequestType(StrEnum):
    """GDPR data subject request types."""

    ACCESS = "access"  # Art. 15 - Right of access
    RECTIFICATION = "rectification"  # Art. 16 - Right to rectification
    ERASURE = "erasure"  # Art. 17 - Right to erasure (right to be forgotten)
    RESTRICTION = "restriction"  # Art. 18 - Right to restriction of processing
    PORTABILITY = "portability"  # Art. 20 - Right to data portability
    OBJECTION = "objection"  # Art. 21 - Right to object
    AUTOMATED_DECISION = "automated_decision"  # Art. 22 - Automated decision-making


class DataSubjectRequestStatus(StrEnum):
    """Data subject request processing status."""

    SUBMITTED = "submitted"
    VERIFIED = "verified"  # Identity verified
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    REJECTED = "rejected"  # Legal hold, etc.
    FAILED = "failed"


@dataclass
class DPAAcceptance:
    """
    Record of customer DPA acceptance.

    Stored in MEM-D (Decision Memory) for audit trail.
    """

    # Identification
    acceptance_id: str = field(default_factory=lambda: f"dpa-{uuid.uuid4().hex[:16]}")
    customer_id: str = ""
    customer_name: str = ""
    customer_email: str = ""

    # DPA Version
    dpa_version: str = "1.0"
    dpa_document_url: str = ""

    # Acceptance details
    status: DPAStatus = DPAStatus.PENDING
    accepted_at: datetime | None = None
    accepted_by: str = ""  # Name/title of signatory
    acceptance_method: str = "electronic"  # electronic, docusign, wet_ink

    # Legal entity info
    controller_legal_name: str = ""
    controller_address: str = ""
    controller_dpo_email: str = ""
    controller_jurisdiction: str = ""  # EU, UK, US, etc.

    # Data processing details
    data_categories: list[str] = field(default_factory=list)
    data_subject_categories: list[str] = field(default_factory=list)
    processing_purposes: list[str] = field(default_factory=list)
    sub_processors_accepted: list[str] = field(default_factory=list)

    # Regional configuration
    data_residency_region: str = "EU West"
    transfer_mechanism: str = "SCC 2021/914"

    # Retention override (if any)
    retention_overrides: dict[str, int] = field(default_factory=dict)  # memory_class -> days

    # Audit
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    ip_address: str = ""
    user_agent: str = ""

    # Metadata
    metadata: dict[str, Any] = field(default_factory=dict)

    def accept(self, accepted_by: str, ip_address: str = "", user_agent: str = "") -> None:
        """Mark DPA as accepted."""
        self.status = DPAStatus.ACCEPTED
        self.accepted_at = datetime.now(UTC)
        self.accepted_by = accepted_by
        self.ip_address = ip_address
        self.user_agent = user_agent
        self.updated_at = datetime.now(UTC)

    def reject(self, reason: str = "") -> None:
        """Mark DPA as rejected."""
        self.status = DPAStatus.REJECTED
        self.metadata["rejection_reason"] = reason
        self.updated_at = datetime.now(UTC)

    def is_valid(self) -> bool:
        """Check if DPA acceptance is currently valid."""
        return self.status == DPAStatus.ACCEPTED


@dataclass
class DataSubjectRequest:
    """
    GDPR data subject request.

    Processed via UCIES DPA API endpoints.
    """

    # Identification
    request_id: str = field(default_factory=lambda: f"dsr-{uuid.uuid4().hex[:16]}")
    customer_id: str = ""
    dpa_acceptance_id: str = ""

    # Data subject
    subject_identifier: str = ""  # Email, user ID, etc.
    subject_identifier_type: str = "email"  # email, user_id, employee_id

    # Request details
    request_type: DataSubjectRequestType = DataSubjectRequestType.ACCESS
    description: str = ""
    scope: dict[str, Any] = field(
        default_factory=dict
    )  # Specific memory classes, date ranges, etc.

    # Processing
    status: DataSubjectRequestStatus = DataSubjectRequestStatus.SUBMITTED
    submitted_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    verified_at: datetime | None = None
    completed_at: datetime | None = None

    # Verification
    verification_method: str = ""  # email_link, admin_confirm, etc.
    verification_token: str = ""

    # Results
    result_data: dict[str, Any] | None = None
    result_format: str = "json"  # json, csv, cose
    result_location: str = ""  # Path or URL to exported data
    error_message: str = ""

    # Legal holds check
    legal_holds_checked: bool = False
    legal_holds_found: list[str] = field(default_factory=list)

    # Audit
    processed_by: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class DPAOnboardingFlow:
    """
    DPA onboarding flow state for a customer.

    Tracks the multi-step onboarding process.
    """

    customer_id: str
    customer_email: str

    # Flow state
    current_step: int = 0
    total_steps: int = 5
    completed_steps: list[int] = field(default_factory=list)

    # Step 1: Organization info
    organization_name: str = ""
    organization_address: str = ""
    organization_dpo_email: str = ""
    jurisdiction: str = "EU"

    # Step 2: Data processing details
    data_categories: list[str] = field(default_factory=list)
    data_subject_categories: list[str] = field(default_factory=list)
    processing_purposes: list[str] = field(default_factory=list)

    # Step 3: Sub-processor acknowledgment
    sub_processors_acknowledged: list[str] = field(default_factory=list)

    # Step 4: Regional configuration
    data_residency_region: str = "EU West"

    # Step 5: DPA acceptance
    dpa_acceptance: DPAAcceptance | None = None

    # Timestamps
    started_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None

    def advance_step(self) -> bool:
        """Advance to next step. Returns True if flow completed."""
        if self.current_step not in self.completed_steps:
            self.completed_steps.append(self.current_step)

        self.current_step += 1
        if self.current_step >= self.total_steps:
            self.completed_at = datetime.now(UTC)
            return True
        return False

    def get_progress(self) -> float:
        """Get completion progress (0.0 to 1.0)."""
        return len(self.completed_steps) / self.total_steps
