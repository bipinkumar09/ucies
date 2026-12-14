"""Tests for DPA service."""

from pathlib import Path

import pytest

from ucies.dpa.models import (
    DataSubjectRequestStatus,
    DataSubjectRequestType,
    DPAStatus,
)
from ucies.dpa.service import DPAService, DPAServiceConfig


@pytest.fixture
def temp_storage(tmp_path: Path) -> Path:
    """Create temporary storage directory."""
    storage = tmp_path / "dpa_test"
    storage.mkdir(parents=True, exist_ok=True)
    return storage


@pytest.fixture
def service(temp_storage: Path) -> DPAService:
    """Create DPA service with temp storage."""
    config = DPAServiceConfig(storage_path=temp_storage)
    return DPAService(config)


@pytest.fixture
def onboarded_service(service: DPAService) -> DPAService:
    """Return service with a fully onboarded customer."""
    flow = service.start_onboarding("cust-001", "admin@example.com")
    service.update_onboarding_step(
        "cust-001",
        1,
        {
            "organization_name": "Acme Corp",
            "organization_address": "123 Main St",
            "organization_dpo_email": "dpo@acme.com",
            "jurisdiction": "EU",
        },
    )
    service.update_onboarding_step(
        "cust-001",
        2,
        {
            "data_categories": ["personal", "contact"],
            "data_subject_categories": ["customers", "employees"],
            "processing_purposes": ["service delivery", "analytics"],
        },
    )
    service.update_onboarding_step(
        "cust-001",
        3,
        {"sub_processors_acknowledged": ["AWS", "GCP"]},
    )
    service.update_onboarding_step(
        "cust-001",
        4,
        {"data_residency_region": "EU West"},
    )
    service.complete_onboarding("cust-001", accepted_by="Jane Admin")
    return service


class TestDPAServiceOnboarding:
    """Test DPA onboarding flow."""

    def test_start_onboarding(self, service: DPAService):
        """Should create onboarding flow."""
        flow = service.start_onboarding("cust-001", "admin@example.com")

        assert flow is not None
        assert flow.customer_id == "cust-001"
        assert flow.customer_email == "admin@example.com"

    def test_start_onboarding_persists(self, service: DPAService):
        """Should persist onboarding flow to storage."""
        service.start_onboarding("cust-002", "test@example.com")

        # Reload from disk
        config = DPAServiceConfig(storage_path=service.config.storage_path)
        service2 = DPAService(config)
        flow = service2.get_onboarding_flow("cust-002")

        assert flow is not None
        assert flow.customer_id == "cust-002"

    def test_get_onboarding_flow_nonexistent(self, service: DPAService):
        """Should return None for nonexistent customer."""
        flow = service.get_onboarding_flow("NONEXISTENT")
        assert flow is None

    def test_update_onboarding_step_1(self, service: DPAService):
        """Should update step 1 (organization info)."""
        service.start_onboarding("cust-003", "admin@example.com")
        flow = service.update_onboarding_step(
            "cust-003",
            1,
            {
                "organization_name": "Test Org",
                "organization_address": "456 Oak Ave",
                "organization_dpo_email": "dpo@test.com",
                "jurisdiction": "US",
            },
        )

        assert flow.organization_name == "Test Org"
        assert flow.jurisdiction == "US"

    def test_update_onboarding_step_2(self, service: DPAService):
        """Should update step 2 (data processing details)."""
        service.start_onboarding("cust-004", "admin@example.com")
        flow = service.update_onboarding_step(
            "cust-004",
            2,
            {
                "data_categories": ["personal"],
                "data_subject_categories": ["users"],
                "processing_purposes": ["processing"],
            },
        )

        assert "personal" in flow.data_categories

    def test_update_onboarding_nonexistent_customer(self, service: DPAService):
        """Should raise error for nonexistent customer."""
        with pytest.raises(ValueError):
            service.update_onboarding_step(
                "NONEXISTENT",
                1,
                {"organization_name": "Test"},
            )

    def test_complete_onboarding(self, service: DPAService):
        """Should complete onboarding and create acceptance."""
        service.start_onboarding("cust-005", "admin@example.com")
        service.update_onboarding_step(
            "cust-005",
            1,
            {
                "organization_name": "Complete Corp",
                "organization_address": "789 Elm St",
                "organization_dpo_email": "dpo@complete.com",
                "jurisdiction": "EU",
            },
        )
        service.update_onboarding_step(
            "cust-005",
            2,
            {
                "data_categories": ["personal"],
                "data_subject_categories": ["users"],
                "processing_purposes": ["service"],
            },
        )
        service.update_onboarding_step(
            "cust-005",
            3,
            {"sub_processors_acknowledged": ["AWS"]},
        )
        service.update_onboarding_step(
            "cust-005",
            4,
            {"data_residency_region": "EU West"},
        )

        acceptance = service.complete_onboarding(
            "cust-005",
            accepted_by="John Manager",
            ip_address="192.168.1.1",
        )

        assert acceptance is not None
        assert acceptance.status == DPAStatus.ACCEPTED
        assert acceptance.customer_id == "cust-005"
        assert acceptance.customer_name == "Complete Corp"

    def test_complete_onboarding_nonexistent(self, service: DPAService):
        """Should raise error for nonexistent customer."""
        with pytest.raises(ValueError):
            service.complete_onboarding("NONEXISTENT", "admin")


class TestDPAServiceAcceptance:
    """Test DPA acceptance management."""

    def test_get_acceptance(self, onboarded_service: DPAService):
        """Should retrieve acceptance by ID."""
        acceptance = onboarded_service.get_acceptance_by_customer("cust-001")

        assert acceptance is not None
        assert acceptance.status == DPAStatus.ACCEPTED

        retrieved = onboarded_service.get_acceptance(acceptance.acceptance_id)
        assert retrieved is not None
        assert retrieved.acceptance_id == acceptance.acceptance_id

    def test_get_acceptance_nonexistent(self, service: DPAService):
        """Should return None for nonexistent acceptance."""
        result = service.get_acceptance("NONEXISTENT")
        assert result is None

    def test_get_acceptance_by_customer_nonexistent(self, service: DPAService):
        """Should return None for customer without acceptance."""
        result = service.get_acceptance_by_customer("NONEXISTENT")
        assert result is None

    def test_list_acceptances(self, onboarded_service: DPAService):
        """Should list all acceptances."""
        acceptances = onboarded_service.list_acceptances()

        assert len(acceptances) >= 1

    def test_list_acceptances_filter_by_status(self, onboarded_service: DPAService):
        """Should filter acceptances by status."""
        accepted = onboarded_service.list_acceptances(status=DPAStatus.ACCEPTED)
        assert all(a.status == DPAStatus.ACCEPTED for a in accepted)

        withdrawn = onboarded_service.list_acceptances(status=DPAStatus.WITHDRAWN)
        assert len(withdrawn) == 0

    def test_list_acceptances_filter_by_jurisdiction(self, onboarded_service: DPAService):
        """Should filter acceptances by jurisdiction."""
        eu_acceptances = onboarded_service.list_acceptances(jurisdiction="EU")
        assert all(a.controller_jurisdiction == "EU" for a in eu_acceptances)

    def test_withdraw_acceptance(self, onboarded_service: DPAService):
        """Should withdraw acceptance."""
        acceptance = onboarded_service.get_acceptance_by_customer("cust-001")
        withdrawn = onboarded_service.withdraw_acceptance(
            acceptance.acceptance_id,
            reason="Business decision",
        )

        assert withdrawn.status == DPAStatus.WITHDRAWN
        assert withdrawn.metadata.get("withdrawal_reason") == "Business decision"

    def test_withdraw_acceptance_nonexistent(self, service: DPAService):
        """Should raise error for nonexistent acceptance."""
        with pytest.raises(ValueError):
            service.withdraw_acceptance("NONEXISTENT")


class TestDPAServiceDataSubjectRequests:
    """Test data subject request handling."""

    def test_submit_request(self, onboarded_service: DPAService):
        """Should submit data subject request."""
        request = onboarded_service.submit_data_subject_request(
            customer_id="cust-001",
            subject_identifier="user@example.com",
            request_type=DataSubjectRequestType.ACCESS,
            description="Request for access to personal data",
        )

        assert request is not None
        assert request.status == DataSubjectRequestStatus.SUBMITTED
        assert request.request_type == DataSubjectRequestType.ACCESS

    def test_submit_request_without_dpa(self, service: DPAService):
        """Should raise error when customer has no valid DPA."""
        with pytest.raises(ValueError):
            service.submit_data_subject_request(
                customer_id="NO-DPA-CUSTOMER",
                subject_identifier="user@example.com",
                request_type=DataSubjectRequestType.ACCESS,
            )

    def test_submit_all_request_types(self, onboarded_service: DPAService):
        """Should accept all request types."""
        for req_type in DataSubjectRequestType:
            request = onboarded_service.submit_data_subject_request(
                customer_id="cust-001",
                subject_identifier=f"user-{req_type.value}@example.com",
                request_type=req_type,
            )
            assert request.request_type == req_type

    def test_get_request(self, onboarded_service: DPAService):
        """Should retrieve request by ID."""
        req = onboarded_service.submit_data_subject_request(
            customer_id="cust-001",
            subject_identifier="user@example.com",
            request_type=DataSubjectRequestType.RECTIFICATION,
        )

        retrieved = onboarded_service.get_request(req.request_id)
        assert retrieved is not None
        assert retrieved.request_id == req.request_id

    def test_get_request_nonexistent(self, service: DPAService):
        """Should return None for nonexistent request."""
        result = service.get_request("NONEXISTENT")
        assert result is None

    def test_list_requests(self, onboarded_service: DPAService):
        """Should list all requests."""
        onboarded_service.submit_data_subject_request(
            customer_id="cust-001",
            subject_identifier="a@example.com",
            request_type=DataSubjectRequestType.ACCESS,
        )
        onboarded_service.submit_data_subject_request(
            customer_id="cust-001",
            subject_identifier="b@example.com",
            request_type=DataSubjectRequestType.ERASURE,
        )

        requests = onboarded_service.list_requests(customer_id="cust-001")
        assert len(requests) >= 2

    def test_list_requests_filter_by_status(self, onboarded_service: DPAService):
        """Should filter requests by status."""
        onboarded_service.submit_data_subject_request(
            customer_id="cust-001",
            subject_identifier="filter@example.com",
            request_type=DataSubjectRequestType.PORTABILITY,
        )

        submitted = onboarded_service.list_requests(status=DataSubjectRequestStatus.SUBMITTED)
        assert all(r.status == DataSubjectRequestStatus.SUBMITTED for r in submitted)

    def test_verify_request(self, onboarded_service: DPAService):
        """Should verify a data subject request."""
        req = onboarded_service.submit_data_subject_request(
            customer_id="cust-001",
            subject_identifier="verify@example.com",
            request_type=DataSubjectRequestType.ACCESS,
        )

        verified = onboarded_service.verify_request(req.request_id)

        assert verified.status == DataSubjectRequestStatus.VERIFIED
        assert verified.verification_token is not None

    def test_verify_request_nonexistent(self, service: DPAService):
        """Should raise error for nonexistent request."""
        with pytest.raises(ValueError):
            service.verify_request("NONEXISTENT")

    def test_process_request_complete(self, onboarded_service: DPAService):
        """Should complete a data subject request."""
        req = onboarded_service.submit_data_subject_request(
            customer_id="cust-001",
            subject_identifier="complete@example.com",
            request_type=DataSubjectRequestType.ACCESS,
        )
        onboarded_service.verify_request(req.request_id)

        processed = onboarded_service.process_request(
            req.request_id,
            processed_by="admin@example.com",
            result_data={"records": []},
            result_format="json",
        )

        assert processed.status == DataSubjectRequestStatus.COMPLETED
        assert processed.result_data == {"records": []}

    def test_process_request_reject(self, onboarded_service: DPAService):
        """Should reject a data subject request with error message."""
        req = onboarded_service.submit_data_subject_request(
            customer_id="cust-001",
            subject_identifier="reject@example.com",
            request_type=DataSubjectRequestType.OBJECTION,
        )

        processed = onboarded_service.process_request(
            req.request_id,
            processed_by="admin@example.com",
            error_message="Request does not meet criteria",
        )

        assert processed.status == DataSubjectRequestStatus.REJECTED
        assert processed.error_message == "Request does not meet criteria"

    def test_process_request_nonexistent(self, service: DPAService):
        """Should raise error for nonexistent request."""
        with pytest.raises(ValueError):
            service.process_request("NONEXISTENT", "admin")

    def test_erasure_request_checks_legal_holds(self, onboarded_service: DPAService):
        """Should check legal holds for erasure requests."""
        req = onboarded_service.submit_data_subject_request(
            customer_id="cust-001",
            subject_identifier="erase@example.com",
            request_type=DataSubjectRequestType.ERASURE,
        )

        processed = onboarded_service.process_request(
            req.request_id,
            processed_by="admin@example.com",
        )

        assert processed.legal_holds_checked is True


class TestDPAServiceDocumentAndSteps:
    """Test DPA document and steps."""

    def test_get_dpa_document(self, service: DPAService):
        """Should return DPA document metadata."""
        doc = service.get_dpa_document()

        assert doc is not None
        assert "version" in doc or "url" in doc

    def test_get_onboarding_steps(self, service: DPAService):
        """Should return onboarding steps."""
        steps = service.get_onboarding_steps()

        assert isinstance(steps, list)
        assert len(steps) > 0


class TestDPAServiceExport:
    """Test export and data management."""

    def test_export_customer_data(self, onboarded_service: DPAService):
        """Should export customer data."""
        export = onboarded_service.export_customer_data(
            "cust-001",
            subject_identifier="user@example.com",
        )

        assert export is not None

    def test_erase_customer_data(self, onboarded_service: DPAService):
        """Should erase customer data."""
        result = onboarded_service.erase_customer_data(
            "cust-001",
            subject_identifier="erase-me@example.com",
        )

        assert result is not None
