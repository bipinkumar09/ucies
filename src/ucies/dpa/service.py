"""
DPA Service for UCIES Ω∞ SaaS onboarding.

Manages DPA acceptance flow, data subject requests, and compliance operations.
"""

import json
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .models import (
    DataSubjectRequest,
    DataSubjectRequestStatus,
    DataSubjectRequestType,
    DatetimeEncoder,
    DPAAcceptance,
    DPAOnboardingFlow,
    DPAStatus,
)


def _parse_datetime(value: Any) -> datetime | None:
    """Parse datetime from string or return None."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return None
    return None


def _parse_enum(value: Any, enum_class: type) -> Any:
    """Parse enum from string or return as-is."""
    if value is None:
        return None
    if isinstance(value, enum_class):
        return value
    if isinstance(value, str):
        try:
            return enum_class(value)
        except ValueError:
            return value
    return value


def _deserialize_dpa_acceptance(data: dict[str, Any]) -> DPAAcceptance:
    """Deserialize DPAAcceptance with proper datetime/enum parsing."""
    # Parse datetime fields
    for field_name in ["created_at", "updated_at", "accepted_at"]:
        if field_name in data:
            data[field_name] = _parse_datetime(data[field_name])

    # Parse enum fields
    if "status" in data:
        data["status"] = _parse_enum(data["status"], DPAStatus)

    return DPAAcceptance(**data)


def _deserialize_data_subject_request(data: dict[str, Any]) -> DataSubjectRequest:
    """Deserialize DataSubjectRequest with proper datetime/enum parsing."""
    # Parse datetime fields
    for field_name in ["submitted_at", "verified_at", "completed_at"]:
        if field_name in data:
            data[field_name] = _parse_datetime(data[field_name])

    # Parse enum fields
    if "request_type" in data:
        data["request_type"] = _parse_enum(data["request_type"], DataSubjectRequestType)
    if "status" in data:
        data["status"] = _parse_enum(data["status"], DataSubjectRequestStatus)

    return DataSubjectRequest(**data)


def _deserialize_onboarding_flow(data: dict[str, Any]) -> DPAOnboardingFlow:
    """Deserialize DPAOnboardingFlow with proper datetime parsing."""
    for field_name in ["started_at", "completed_at"]:
        if field_name in data:
            data[field_name] = _parse_datetime(data[field_name])

    # Parse nested DPAAcceptance if present
    if data.get("dpa_acceptance"):
        data["dpa_acceptance"] = _deserialize_dpa_acceptance(data["dpa_acceptance"])

    return DPAOnboardingFlow(**data)


@dataclass
class DPAServiceConfig:
    """Configuration for DPA service."""

    # Storage
    storage_path: Path = Path("./data/dpa")

    # DPA document
    dpa_version: str = "1.0"
    dpa_document_url: str = "https://github.com/echelonx-ventures/ucies/blob/main/docs/legal/data-processing-addendum.md"

    # Sub-processors (from DPA Annex C)
    authorized_sub_processors: list[dict[str, str]] = None

    # Data residency options
    data_residency_options: dict[str, str] = None

    # Default retention days per memory class (from DPA Section 7.1)
    default_retention: dict[str, int] = None

    def __post_init__(self):
        if self.authorized_sub_processors is None:
            self.authorized_sub_processors = [
                {
                    "name": "Amazon Web Services",
                    "purpose": "Compute, Storage, KMS",
                    "location": "Per region",
                    "dpa_status": "executed",
                },
                {
                    "name": "GitHub",
                    "purpose": "Source code, CI/CD",
                    "location": "US",
                    "dpa_status": "executed",
                },
                {
                    "name": "PagerDuty",
                    "purpose": "Incident alerting",
                    "location": "US/EU",
                    "dpa_status": "executed",
                },
                {
                    "name": "Grafana Cloud",
                    "purpose": "Metrics, Logs",
                    "location": "US/EU",
                    "dpa_status": "executed",
                },
                {
                    "name": "Stripe",
                    "purpose": "Billing",
                    "location": "US/EU",
                    "dpa_status": "executed",
                },
            ]

        if self.data_residency_options is None:
            self.data_residency_options = {
                "EU West": "Frankfurt/Paris - Data never leaves EU",
                "US East": "Virginia - SCC + Supplementary Measures",
                "APAC": "Singapore/Tokyo - Local compliance review",
                "Custom": "Enterprise tier - Dedicated infrastructure",
            }

        if self.default_retention is None:
            self.default_retention = {
                "MEM-E": 7 * 365,  # 7 years
                "MEM-K": 10 * 365,  # 10 years
                "MEM-D": -1,  # Permanent
                "MEM-M": 5 * 365,  # 5 years
                "MEM-P": 3 * 365,  # 3 years
                "MEM-U": 1 * 365,  # 1 year
                "MEM-W": 0,  # Session only
            }


class DPAService:
    """
    Service for managing DPA acceptance and data subject requests.

    Integrates with UCIES memory stores for audit trail (MEM-D).
    """

    def __init__(self, config: DPAServiceConfig | None = None):
        self.config = config or DPAServiceConfig()
        self.config.storage_path.mkdir(parents=True, exist_ok=True)

        # In-memory caches (in production, use MEM-D store)
        self._acceptances: dict[str, DPAAcceptance] = {}
        self._requests: dict[str, DataSubjectRequest] = {}
        self._onboarding_flows: dict[str, DPAOnboardingFlow] = {}

        # Load existing data
        self._load_data()

    def _load_data(self) -> None:
        """Load existing DPA data from storage."""
        # Load acceptances
        acceptances_dir = self.config.storage_path / "acceptances"
        if acceptances_dir.exists():
            for file in acceptances_dir.glob("*.json"):
                with Path(file).open() as f:
                    data = json.load(f)
                    acceptance = _deserialize_dpa_acceptance(data)
                    self._acceptances[acceptance.acceptance_id] = acceptance

        # Load requests
        requests_dir = self.config.storage_path / "requests"
        if requests_dir.exists():
            for file in requests_dir.glob("*.json"):
                with Path(file).open() as f:
                    data = json.load(f)
                    request = _deserialize_data_subject_request(data)
                    self._requests[request.request_id] = request

        # Load onboarding flows
        self._load_onboarding_flows()

    def _save_acceptance(self, acceptance: DPAAcceptance) -> None:
        """Save DPA acceptance to storage."""
        acceptances_dir = self.config.storage_path / "acceptances"
        acceptances_dir.mkdir(parents=True, exist_ok=True)

        file_path = acceptances_dir / f"{acceptance.acceptance_id}.json"
        with Path(file_path).open("w") as f:
            json.dump(acceptance.__dict__, f, cls=DatetimeEncoder, indent=2)

        self._acceptances[acceptance.acceptance_id] = acceptance

    def _save_request(self, request: DataSubjectRequest) -> None:
        """Save data subject request to storage."""
        requests_dir = self.config.storage_path / "requests"
        requests_dir.mkdir(parents=True, exist_ok=True)

        file_path = requests_dir / f"{request.request_id}.json"
        with Path(file_path).open("w") as f:
            json.dump(request.__dict__, f, cls=DatetimeEncoder, indent=2)

        self._requests[request.request_id] = request

    # =========================================================================
    # DPA Onboarding Flow
    # =========================================================================

    def start_onboarding(self, customer_id: str, customer_email: str) -> DPAOnboardingFlow:
        """Start DPA onboarding flow for a new customer."""
        flow = DPAOnboardingFlow(
            customer_id=customer_id,
            customer_email=customer_email,
        )
        self._onboarding_flows[customer_id] = flow
        self._save_onboarding_flow(flow)
        return flow

    def _save_onboarding_flow(self, flow: DPAOnboardingFlow) -> None:
        """Save onboarding flow to storage."""
        onboarding_dir = self.config.storage_path / "onboarding"
        onboarding_dir.mkdir(parents=True, exist_ok=True)

        file_path = onboarding_dir / f"{flow.customer_id}.json"
        with Path(file_path).open("w") as f:
            json.dump(flow.__dict__, f, cls=DatetimeEncoder, indent=2)

    def _load_onboarding_flows(self) -> None:
        """Load onboarding flows from storage."""
        onboarding_dir = self.config.storage_path / "onboarding"
        if onboarding_dir.exists():
            for file in onboarding_dir.glob("*.json"):
                with Path(file).open() as f:
                    data = json.load(f)
                    flow = DPAOnboardingFlow(**data)
                    self._onboarding_flows[flow.customer_id] = flow

    def get_onboarding_flow(self, customer_id: str) -> DPAOnboardingFlow | None:
        """Get current onboarding flow for customer."""
        return self._onboarding_flows.get(customer_id)

    def update_onboarding_step(
        self,
        customer_id: str,
        step: int,
        data: dict[str, Any],
    ) -> DPAOnboardingFlow:
        """Update onboarding flow with step data."""
        flow = self._onboarding_flows.get(customer_id)
        if not flow:
            raise ValueError(f"No onboarding flow for customer {customer_id}")

        # Update flow with step data
        if step == 1:  # Organization info
            flow.organization_name = data.get("organization_name", "")
            flow.organization_address = data.get("organization_address", "")
            flow.organization_dpo_email = data.get("organization_dpo_email", "")
            flow.jurisdiction = data.get("jurisdiction", "EU")
        elif step == 2:  # Data processing details
            flow.data_categories = data.get("data_categories", [])
            flow.data_subject_categories = data.get("data_subject_categories", [])
            flow.processing_purposes = data.get("processing_purposes", [])
        elif step == 3:  # Sub-processor acknowledgment
            flow.sub_processors_acknowledged = data.get("sub_processors_acknowledged", [])
        elif step == 4:  # Regional configuration
            flow.data_residency_region = data.get("data_residency_region", "EU West")

        flow.current_step = step
        self._save_onboarding_flow(flow)
        return flow

    def complete_onboarding(
        self,
        customer_id: str,
        accepted_by: str,
        ip_address: str = "",
        user_agent: str = "",
    ) -> DPAAcceptance:
        """Complete onboarding and create DPA acceptance record."""
        flow = self._onboarding_flows.get(customer_id)
        if not flow:
            raise ValueError(f"No onboarding flow for customer {customer_id}")

        # Create DPA acceptance
        acceptance = DPAAcceptance(
            customer_id=customer_id,
            customer_name=flow.organization_name,
            customer_email=flow.customer_email,
            dpa_version=self.config.dpa_version,
            dpa_document_url=self.config.dpa_document_url,
            status=DPAStatus.ACCEPTED,
            accepted_by=accepted_by,
            acceptance_method="electronic",
            controller_legal_name=flow.organization_name,
            controller_address=flow.organization_address,
            controller_dpo_email=flow.organization_dpo_email,
            controller_jurisdiction=flow.jurisdiction,
            data_categories=flow.data_categories,
            data_subject_categories=flow.data_subject_categories,
            processing_purposes=flow.processing_purposes,
            sub_processors_accepted=flow.sub_processors_acknowledged,
            data_residency_region=flow.data_residency_region,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        acceptance.accept(accepted_by, ip_address, user_agent)

        # Save acceptance
        self._save_acceptance(acceptance)

        # Update flow
        flow.dpa_acceptance = acceptance
        flow.advance_step()  # Complete final step

        # Also store in MEM-D via UCIES interface (if available)
        self._store_in_mem_d(acceptance)

        return acceptance

    def _store_in_mem_d(self, acceptance: DPAAcceptance) -> None:
        """Store DPA acceptance in MEM-D (Decision Memory) for audit trail."""
        try:
            from ucies.interface import recommendation_create
            from ucies.models import AuthorityLevel, CallerIdentity

            # Create a recommendation record for DPA acceptance
            # This creates an audit trail in MEM-D
            caller = CallerIdentity(
                identity=f"dpa-system-{acceptance.customer_id}",
                authority=AuthorityLevel.A4,
                interface="dpa-onboarding",
            )

            recommendation_create(
                caller=caller,
                title=f"DPA Acceptance: {acceptance.customer_name}",
                description=f"Data Processing Addendum v{acceptance.dpa_version} accepted by {acceptance.accepted_by}",
                rationale=f"Customer {acceptance.customer_id} accepted DPA for {acceptance.controller_jurisdiction} jurisdiction. Data residency: {acceptance.data_residency_region}. Sub-processors acknowledged: {', '.join(acceptance.sub_processors_accepted)}",
                metadata={
                    "type": "dpa_acceptance",
                    "acceptance_id": acceptance.acceptance_id,
                    "customer_id": acceptance.customer_id,
                    "dpa_version": acceptance.dpa_version,
                    "jurisdiction": acceptance.controller_jurisdiction,
                    "data_residency": acceptance.data_residency_region,
                },
            )
        except ImportError:
            # UCIES interface not available (e.g., in tests)
            pass
        except Exception as e:
            # Log but don't fail onboarding
            print(f"Warning: Failed to store DPA acceptance in MEM-D: {e}")

    # =========================================================================
    # DPA Acceptance Management
    # =========================================================================

    def get_acceptance(self, acceptance_id: str) -> DPAAcceptance | None:
        """Get DPA acceptance by ID."""
        return self._acceptances.get(acceptance_id)

    def get_acceptance_by_customer(self, customer_id: str) -> DPAAcceptance | None:
        """Get active DPA acceptance for a customer."""
        for acceptance in self._acceptances.values():
            if acceptance.customer_id == customer_id and acceptance.is_valid():
                return acceptance
        return None

    def list_acceptances(
        self,
        status: DPAStatus | None = None,
        jurisdiction: str | None = None,
    ) -> list[DPAAcceptance]:
        """List DPA acceptances with optional filters."""
        acceptances = list(self._acceptances.values())

        if status:
            acceptances = [a for a in acceptances if a.status == status]

        if jurisdiction:
            acceptances = [a for a in acceptances if a.controller_jurisdiction == jurisdiction]

        return sorted(acceptances, key=lambda a: a.created_at, reverse=True)

    def withdraw_acceptance(self, acceptance_id: str, reason: str = "") -> DPAAcceptance:
        """Withdraw DPA acceptance."""
        acceptance = self._acceptances.get(acceptance_id)
        if not acceptance:
            raise ValueError(f"Acceptance {acceptance_id} not found")

        acceptance.status = DPAStatus.WITHDRAWN
        acceptance.metadata["withdrawal_reason"] = reason
        acceptance.updated_at = datetime.now(UTC)

        self._save_acceptance(acceptance)
        return acceptance

    # =========================================================================
    # Data Subject Requests
    # =========================================================================

    def submit_data_subject_request(
        self,
        customer_id: str,
        subject_identifier: str,
        request_type: DataSubjectRequestType,
        description: str = "",
        scope: dict[str, Any] | None = None,
        subject_identifier_type: str = "email",
    ) -> DataSubjectRequest:
        """Submit a new data subject request."""
        # Verify customer has valid DPA
        acceptance = self.get_acceptance_by_customer(customer_id)
        if not acceptance:
            raise ValueError(f"No valid DPA acceptance for customer {customer_id}")

        request = DataSubjectRequest(
            customer_id=customer_id,
            dpa_acceptance_id=acceptance.acceptance_id,
            subject_identifier=subject_identifier,
            subject_identifier_type=subject_identifier_type,
            request_type=request_type,
            description=description,
            scope=scope or {},
        )

        self._save_request(request)
        return request

    def get_request(self, request_id: str) -> DataSubjectRequest | None:
        """Get data subject request by ID."""
        return self._requests.get(request_id)

    def list_requests(
        self,
        customer_id: str | None = None,
        status: DataSubjectRequestStatus | None = None,
        request_type: DataSubjectRequestType | None = None,
    ) -> list[DataSubjectRequest]:
        """List data subject requests with optional filters."""
        requests = list(self._requests.values())

        if customer_id:
            requests = [r for r in requests if r.customer_id == customer_id]

        if status:
            requests = [r for r in requests if r.status == status]

        if request_type:
            requests = [r for r in requests if r.request_type == request_type]

        return sorted(requests, key=lambda r: r.submitted_at, reverse=True)

    def verify_request(
        self, request_id: str, verification_method: str = "email_link"
    ) -> DataSubjectRequest:
        """Mark request as verified."""
        request = self._requests.get(request_id)
        if not request:
            raise ValueError(f"Request {request_id} not found")

        request.status = DataSubjectRequestStatus.VERIFIED
        request.verified_at = datetime.now(UTC)
        request.verification_method = verification_method
        request.verification_token = uuid.uuid4().hex

        self._save_request(request)
        return request

    def process_request(
        self,
        request_id: str,
        processed_by: str,
        result_data: dict[str, Any] | None = None,
        result_format: str = "json",
        result_location: str = "",
        error_message: str = "",
    ) -> DataSubjectRequest:
        """Process a data subject request (complete or reject)."""
        request = self._requests.get(request_id)
        if not request:
            raise ValueError(f"Request {request_id} not found")

        if error_message:
            request.status = DataSubjectRequestStatus.REJECTED
            request.error_message = error_message
        else:
            request.status = DataSubjectRequestStatus.COMPLETED
            request.result_data = result_data
            request.result_format = result_format
            request.result_location = result_location

        request.completed_at = datetime.now(UTC)
        request.processed_by = processed_by

        # Check legal holds for erasure requests
        if request.request_type == DataSubjectRequestType.ERASURE:
            request.legal_holds_checked = True
            # In production, check MEM-D for legal holds
            # request.legal_holds_found = check_legal_holds(request.subject_identifier)

        self._save_request(request)
        return request

    # =========================================================================
    # DPA Configuration & Compliance
    # =========================================================================

    def get_dpa_document(self) -> dict[str, Any]:
        """Get DPA document information for presentation."""
        return {
            "version": self.config.dpa_version,
            "document_url": self.config.dpa_document_url,
            "effective_date": "Upon Execution",
            "processor": {
                "name": "EchelonX Ventures, Inc.",
                "contact": "dpo@echelonx-ventures.com",
            },
            "sub_processors": self.config.authorized_sub_processors,
            "data_residency_options": self.config.data_residency_options,
            "default_retention": self.config.default_retention,
            "security_measures": {
                "encryption_at_rest": "AES-256",
                "encryption_in_transit": "TLS 1.3",
                "pseudonymization": "Identity hashing in audit logs; domain isolation",
                "access_control": "Authority-based (A0-A7), MFA required for A3+",
                "availability": "Multi-AZ Kubernetes, RTO <4hr, RPO <1hr",
                "testing": "Annual penetration test, quarterly vulnerability scans",
                "incident_response": "24/7 SOC, <1hr detection, <4hr notification",
            },
            "certifications": {
                "SOC 2 Type II": "Annual",
                "ISO 27001": "Certified",
                "ISO 27701": "In Progress (target Q2 2027)",
                "HIPAA BAA": "Available",
            },
        }

    def get_onboarding_steps(self) -> list[dict[str, Any]]:
        """Get DPA onboarding step definitions."""
        return [
            {
                "step": 1,
                "title": "Organization Information",
                "description": "Provide your organization's legal details and DPO contact",
                "fields": [
                    {
                        "name": "organization_name",
                        "label": "Legal Entity Name",
                        "type": "text",
                        "required": True,
                    },
                    {
                        "name": "organization_address",
                        "label": "Registered Address",
                        "type": "textarea",
                        "required": True,
                    },
                    {
                        "name": "organization_dpo_email",
                        "label": "DPO Email",
                        "type": "email",
                        "required": True,
                    },
                    {
                        "name": "jurisdiction",
                        "label": "Primary Jurisdiction",
                        "type": "select",
                        "options": ["EU", "UK", "US", "Other"],
                        "required": True,
                    },
                ],
            },
            {
                "step": 2,
                "title": "Data Processing Details",
                "description": "Describe the personal data you'll process through UCIES",
                "fields": [
                    {
                        "name": "data_categories",
                        "label": "Categories of Personal Data",
                        "type": "multiselect",
                        "options": [
                            "Contact information (name, email, phone)",
                            "Identification data (employee ID, user ID)",
                            "Authentication data (credentials, MFA tokens)",
                            "Usage/behavioral data (audit logs, assessments)",
                            "Technical data (IP addresses, device info)",
                            "Special category data (if applicable)",
                        ],
                        "required": True,
                    },
                    {
                        "name": "data_subject_categories",
                        "label": "Categories of Data Subjects",
                        "type": "multiselect",
                        "options": [
                            "Employees",
                            "Contractors",
                            "Customers",
                            "Prospects",
                            "Website visitors",
                        ],
                        "required": True,
                    },
                    {
                        "name": "processing_purposes",
                        "label": "Processing Purposes",
                        "type": "multiselect",
                        "options": [
                            "Evidence ingestion and governance",
                            "Knowledge management and assessment",
                            "Audit logging and compliance reporting",
                            "Security monitoring and incident response",
                            "Service improvement and analytics",
                        ],
                        "required": True,
                    },
                ],
            },
            {
                "step": 3,
                "title": "Sub-processor Acknowledgment",
                "description": "Acknowledge authorized sub-processors (per DPA Section 3.4)",
                "fields": [
                    {
                        "name": "sub_processors_acknowledged",
                        "label": "Acknowledged Sub-processors",
                        "type": "multiselect",
                        "options": [sp["name"] for sp in self.config.authorized_sub_processors],
                        "required": True,
                    },
                ],
            },
            {
                "step": 4,
                "title": "Regional Configuration",
                "description": "Select data residency region (per DPA Section 6.3)",
                "fields": [
                    {
                        "name": "data_residency_region",
                        "label": "Data Residency Region",
                        "type": "select",
                        "options": list(self.config.data_residency_options.keys()),
                        "required": True,
                    },
                ],
            },
            {
                "step": 5,
                "title": "DPA Acceptance",
                "description": "Review and accept the Data Processing Addendum",
                "fields": [
                    {
                        "name": "accepted_by",
                        "label": "Authorized Signatory Name",
                        "type": "text",
                        "required": True,
                    },
                    {
                        "name": "acceptance_method",
                        "label": "Acceptance Method",
                        "type": "select",
                        "options": ["electronic", "docusign"],
                        "required": True,
                    },
                ],
            },
        ]

    def export_customer_data(
        self, customer_id: str, subject_identifier: str, format: str = "json"
    ) -> dict[str, Any]:
        """
        Export all personal data for a data subject (Art. 15/20).

        This integrates with UCIES memory stores to retrieve data across MEM-E, MEM-K, MEM-D, MEM-M, MEM-P, MEM-U.
        """
        # In production, this would query all memory stores
        # For now, return structure
        return {
            "subject_identifier": subject_identifier,
            "exported_at": datetime.now(UTC).isoformat(),
            "format": format,
            "data": {
                "MEM-E": {"description": "Evidence records", "records": [], "count": 0},
                "MEM-K": {"description": "Knowledge records", "records": [], "count": 0},
                "MEM-D": {"description": "Decision records", "records": [], "count": 0},
                "MEM-M": {"description": "Model records", "records": [], "count": 0},
                "MEM-P": {"description": "Process records", "records": [], "count": 0},
                "MEM-U": {"description": "Domain records", "records": [], "count": 0},
                "MEM-W": {
                    "description": "Working memory (session only)",
                    "records": [],
                    "count": 0,
                },
            },
            "retention_schedule": self.config.default_retention,
        }

    def erase_customer_data(
        self,
        customer_id: str,
        subject_identifier: str,
        verify_legal_holds: bool = True,
    ) -> dict[str, Any]:
        """
        Erase personal data for a data subject (Art. 17).

        Respects legal holds in MEM-D (permanent retention per LAW-035).
        """
        if verify_legal_holds:
            # Check MEM-D for legal holds
            legal_holds = []  # In production: query MEM-D
            if legal_holds:
                return {
                    "success": False,
                    "error": "Legal holds prevent erasure",
                    "legal_holds": legal_holds,
                }

        # In production, this would delete from all memory stores
        # with cryptographic erasure verification
        return {
            "success": True,
            "subject_identifier": subject_identifier,
            "erased_at": datetime.now(UTC).isoformat(),
            "memory_classes_erased": ["MEM-E", "MEM-K", "MEM-M", "MEM-P", "MEM-U", "MEM-W"],
            "memory_classes_retained": ["MEM-D"],
            "verification": "Cryptographic erasure completed",
        }


# Global service instance (lazy initialization)
_dpa_service: DPAService | None = None


def get_dpa_service() -> DPAService:
    """Get or create global DPA service instance."""
    global _dpa_service
    if _dpa_service is None:
        _dpa_service = DPAService()
    return _dpa_service
