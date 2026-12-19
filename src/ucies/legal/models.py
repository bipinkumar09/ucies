"""
Legal execution tracking models for UCIES Ω∞.
"""

import json
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any


def _to_utc(dt: datetime) -> datetime:
    """Normalise a datetime to aware UTC (naive values are legacy, stored as UTC)."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


class DatetimeEncoder(json.JSONEncoder):
    """JSON encoder that handles datetime and enum serialization."""

    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, Enum):
            return obj.value
        return super().default(obj)


class LegalExecutionType(str, Enum):
    """Types of legal execution items."""

    PATENT_PROVISIONAL = "patent_provisional"  # US provisional patent application
    PATENT_NON_PROVISIONAL = "patent_non_provisional"  # US non-provisional (PCT)
    PATENT_EP = "patent_ep"  # European Patent Office
    PATENT_INTERNATIONAL = "patent_international"  # PCT international phase
    TRADEMARK_US = "trademark_us"  # USPTO trademark
    TRADEMARK_EU = "trademark_eu"  # EUIPO trademark
    TRADEMARK_INTERNATIONAL = "trademark_international"  # Madrid Protocol
    CCATS_CLASSIFICATION = "ccats_classification"  # BIS SNAP-R CCATS
    EXPORT_LICENSE = "export_license"  # BIS export license
    COPYRIGHT_REGISTRATION = "copyright_registration"  # US Copyright Office


class LegalExecutionStatus(str, Enum):
    """Status of legal execution item."""

    PLANNING = "planning"  # Initial planning, gathering requirements
    ATTORNEY_ENGAGED = "attorney_engaged"  # Attorney retained, NDA signed
    DRAFTING = "drafting"  # Application being drafted
    INTERNAL_REVIEW = "internal_review"  # Internal review of draft
    FINALIZING = "finalizing"  # Final revisions, preparing for filing
    FILED = "filed"  # Application submitted to authority
    PENDING_EXAMINATION = "pending_examination"  # Awaiting examination
    OFFICE_ACTION = "office_action"  # Office action received, response needed
    RESPONDING = "responding"  # Preparing response to office action
    ALLOWED = "allowed"  # Application allowed/approved
    REGISTERED = "registered"  # Patent granted / trademark registered
    ABANDONED = "abandoned"  # Application abandoned
    REJECTED = "rejected"  # Final rejection
    ON_HOLD = "on_hold"  # Temporarily paused


class LegalExecutionPriority(str, Enum):
    """Priority level."""

    CRITICAL = "critical"  # Blocking launch/revenue, immediate action
    HIGH = "high"  # Important, within 30 days
    MEDIUM = "medium"  # Standard timeline, within 90 days
    LOW = "low"  # Nice to have, within 180 days


@dataclass
class AttorneyInfo:
    """Attorney/firm information."""

    firm_name: str = ""
    attorney_name: str = ""
    email: str = ""
    phone: str = ""
    address: str = ""
    engagement_letter_date: datetime | None = None
    engagement_letter_path: str = ""
    billing_rate: str = ""  # e.g., "$500/hr" or "flat $15,000"
    retainer_paid: bool = False
    retainer_amount: float = 0.0
    notes: str = ""


@dataclass
class FilingInfo:
    """Filing-specific information."""

    application_number: str = ""
    filing_date: datetime | None = None
    confirmation_number: str = ""
    authority: str = ""  # USPTO, EPO, BIS, etc.
    docket_number: str = ""
    examiner_name: str = ""
    art_unit: str = ""
    publication_date: datetime | None = None
    grant_date: datetime | None = None
    registration_number: str = ""
    maintenance_fees_due: list[datetime] = field(default_factory=list)
    related_applications: list[str] = field(default_factory=list)  # Prior/family apps


@dataclass
class LegalExecutionItem:
    """
    Tracks an external legal execution item (patent, trademark, CCATS, etc.).

    Stored in MEM-D for audit trail via recommendation_create.
    """

    # Identification
    item_id: str = field(default_factory=lambda: f"legal-{uuid.uuid4().hex[:12]}")
    execution_type: LegalExecutionType = LegalExecutionType.PATENT_PROVISIONAL

    # Core details
    title: str = ""
    description: str = ""
    priority: LegalExecutionPriority = LegalExecutionPriority.MEDIUM
    status: LegalExecutionStatus = LegalExecutionStatus.PLANNING

    # Ownership
    owner: str = ""  # Internal owner (e.g., "legal-team", "bipin.kumar")
    assignee: str = ""  # Person responsible for next action

    # Attorney
    attorney: AttorneyInfo = field(default_factory=AttorneyInfo)

    # Filing info
    filing: FilingInfo = field(default_factory=FilingInfo)

    # Timeline
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    target_filing_date: datetime | None = None
    actual_filing_date: datetime | None = None
    estimated_completion: datetime | None = None
    actual_completion: datetime | None = None

    # Key dates
    next_action_date: datetime | None = None
    next_action_description: str = ""
    response_deadline: datetime | None = None

    # Financial
    estimated_cost: float = 0.0
    actual_cost: float = 0.0
    budget_approved: bool = False
    budget_approval_date: datetime | None = None
    invoices: list[dict[str, Any]] = field(default_factory=list)

    # Dependencies
    depends_on: list[str] = field(default_factory=list)  # Other item_ids
    blocks: list[str] = field(default_factory=list)  # Other item_ids

    # Documents
    document_paths: list[str] = field(default_factory=list)  # Paths to drafts, filings, etc.

    # Metadata
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    # Audit
    created_by: str = ""
    last_modified_by: str = ""

    def update_status(self, status: LegalExecutionStatus, modified_by: str = "") -> None:
        """Update status with timestamp."""
        self.status = status
        self.updated_at = datetime.now(UTC)
        if modified_by:
            self.last_modified_by = modified_by

    def set_next_action(self, description: str, due_date: datetime, modified_by: str = "") -> None:
        """Set next action item."""
        self.next_action_description = description
        self.next_action_date = due_date
        self.updated_at = datetime.now(UTC)
        if modified_by:
            self.last_modified_by = modified_by

    def add_invoice(
        self, amount: float, date: datetime, description: str, invoice_number: str = ""
    ) -> None:
        """Add invoice record."""
        self.invoices.append(
            {
                "amount": amount,
                "date": date.isoformat(),
                "description": description,
                "invoice_number": invoice_number,
            }
        )
        self.actual_cost += amount
        self.updated_at = datetime.now(UTC)

    def is_overdue(self) -> bool:
        """Check if next action is overdue."""
        if self.next_action_date and self.status not in (
            LegalExecutionStatus.REGISTERED,
            LegalExecutionStatus.ABANDONED,
            LegalExecutionStatus.REJECTED,
        ):
            return _to_utc(datetime.now(UTC)) > self.next_action_date
        return False

    def days_until_next_action(self) -> int | None:
        """Days until next action (negative if overdue)."""
        if self.next_action_date:
            delta = self.next_action_date - _to_utc(datetime.now(UTC))
            return delta.days
        return None

    def get_timeline_summary(self) -> list[dict[str, Any]]:
        """Get timeline events for display."""
        events = [
            {"date": self.created_at, "event": "Created", "status": self.status.value},
        ]
        if self.attorney.engagement_letter_date:
            events.append(
                {
                    "date": self.attorney.engagement_letter_date,
                    "event": "Attorney Engaged",
                    "details": self.attorney.firm_name,
                }
            )
        if self.target_filing_date:
            events.append(
                {"date": self.target_filing_date, "event": "Target Filing Date", "type": "target"}
            )
        if self.filing.filing_date:
            events.append(
                {
                    "date": self.filing.filing_date,
                    "event": "Filed",
                    "details": f"{self.filing.authority} - {self.filing.application_number}",
                }
            )
        if self.filing.publication_date:
            events.append({"date": self.filing.publication_date, "event": "Published"})
        if self.filing.grant_date:
            events.append(
                {
                    "date": self.filing.grant_date,
                    "event": "Granted/Registered",
                    "details": self.filing.registration_number,
                }
            )
        if self.actual_completion:
            events.append({"date": self.actual_completion, "event": "Completed"})
        return sorted(events, key=lambda e: e["date"])


# Pre-defined legal execution items for UCIES Ω∞
DEFAULT_LEGAL_ITEMS = [
    LegalExecutionItem(
        execution_type=LegalExecutionType.PATENT_PROVISIONAL,
        title="UCIES Ω∞ Constitutional Governance Framework - Provisional Patent",
        description=(
            "File US provisional patent application covering: "
            "1) Constitutional governance engine with 36 laws and halt mechanism "
            "2) 16 CACA gates with law mapping and evaluation engine "
            "3) 7 memory class isolation with append-only semantics "
            "4) Epistemic status ontology (14 statuses) and knowledge state machine (13 states) "
            "5) Dual licensing enforcement (AGPL + Commercial) via license keys"
        ),
        priority=LegalExecutionPriority.CRITICAL,
        owner="bipin.kumar",
        assignee="bipin.kumar",
        target_filing_date=datetime.now(UTC) + timedelta(days=30),
        estimated_cost=15000.0,
        budget_approved=True,
        tags=["patent", "core-ip", "blocking"],
        created_by="system",
    ),
    LegalExecutionItem(
        execution_type=LegalExecutionType.TRADEMARK_US,
        title="UCIES & UCIES Ω∞ - US Trademark Registration",
        description=(
            "File USPTO trademark applications for: "
            "1) 'UCIES' (word mark, Classes 9, 42 - software, SaaS) "
            "2) 'UCIES Ω∞' (stylized/design mark, Classes 9, 42) "
            "3) Constitutional governance framework branding"
        ),
        priority=LegalExecutionPriority.HIGH,
        owner="bipin.kumar",
        assignee="bipin.kumar",
        target_filing_date=datetime.now(UTC) + timedelta(days=60),
        estimated_cost=5000.0,
        budget_approved=True,
        tags=["trademark", "brand-protection"],
        created_by="system",
    ),
    LegalExecutionItem(
        execution_type=LegalExecutionType.CCATS_CLASSIFICATION,
        title="CCATS Classification Request (SNAP-R) for UCIES Ω∞",
        description=(
            "Submit Commodity Classification Automated Tracking System (CCATS) request "
            "via BIS SNAP-R for UCIES Ω∞ software. "
            "Expected ECCN: 5D002 (Information Security Software). "
            "Required for commercial export and government sales."
        ),
        priority=LegalExecutionPriority.HIGH,
        owner="bipin.kumar",
        assignee="bipin.kumar",
        target_filing_date=datetime.now(UTC) + timedelta(days=45),
        estimated_cost=0.0,  # No filing fee
        budget_approved=True,
        tags=["export-control", "ccats", "government-sales"],
        created_by="system",
    ),
]
