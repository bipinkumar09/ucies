"""Comprehensive tests for UCIES models to achieve ≥90% coverage."""

from datetime import UTC, datetime, timedelta

import pytest

from ucies.models import (
    LEGAL_TRANSITIONS,
    VALID_EPISTEMIC_STATUSES,
    VALID_KNOWLEDGE_STATES,
    AcquiredItem,
    AuditRecord,
    EvidenceRecord,
    EvolutionProposal,
    EvolutionProposalStatus,
    KnowledgeClaim,
    MemoryClass,
    Recommendation,
    RecommendationStatus,
    RecommendationType,
    _compute_hash,
    _generate_id,
    _TransitionRecord,
    _utc_now,
)


class TestHelpers:
    """Tests for helper functions."""

    def test_utc_now_returns_utc_datetime(self):
        now = _utc_now()
        assert isinstance(now, datetime)
        assert now.tzinfo == UTC

    def test_generate_id_creates_unique_ids(self):
        # Reset counter for testing
        from ucies import models

        models._generate_id_counters.clear()

        id1 = _generate_id("TEST")
        id2 = _generate_id("TEST")
        assert id1 == "TEST-1000"
        assert id2 == "TEST-1001"

    def test_generate_id_different_prefixes(self):
        from ucies import models

        models._generate_id_counters.clear()

        id1 = _generate_id("A")
        id2 = _generate_id("B")
        assert id1.startswith("A-")
        assert id2.startswith("B-")

    def test_compute_hash_consistent(self):
        h1 = _compute_hash("a", "b", "c")
        h2 = _compute_hash("a", "b", "c")
        assert h1 == h2
        assert len(h1) == 64  # SHA256 hex

    def test_compute_hash_different_inputs(self):
        h1 = _compute_hash("a")
        h2 = _compute_hash("b")
        assert h1 != h2


class TestAcquiredItem:
    """Tests for AcquiredItem model."""

    def test_create_minimal(self):
        item = AcquiredItem(
            name="Test",
            epistemic_status="OBSERVED",
            source="source",
            acquisition_method="method",
            owner="owner",
        )
        assert item.id.startswith("AIT-")
        assert item.name == "Test"

    def test_create_with_custom_id(self):
        item = AcquiredItem(
            id="AIT-CUSTOM",
            name="Test",
            epistemic_status="OBSERVED",
            source="source",
            acquisition_method="method",
            owner="owner",
        )
        assert item.id == "AIT-CUSTOM"

    def test_invalid_epistemic_status_raises(self):
        with pytest.raises(ValueError):
            AcquiredItem(
                name="Test",
                epistemic_status="INVALID",
                source="source",
                acquisition_method="method",
                owner="owner",
            )

    def test_validate_valid(self):
        item = AcquiredItem(
            name="Test",
            epistemic_status="OBSERVED",
            source="source",
            acquisition_method="method",
            owner="owner",
        )
        valid, errors = item.validate()
        assert valid
        assert errors == []

    def test_validate_missing_name(self):
        item = AcquiredItem(
            name="",
            epistemic_status="OBSERVED",
            source="source",
            acquisition_method="method",
            owner="owner",
        )
        valid, errors = item.validate()
        assert not valid
        assert "name is required" in errors

    def test_validate_missing_epistemic_status(self):
        # __post_init__ will raise for empty status, so we test validate directly
        item = AcquiredItem(
            name="Test",
            epistemic_status="OBSERVED",  # valid for init
            source="source",
            acquisition_method="method",
            owner="owner",
        )
        # Manually set to empty to test validate
        item.epistemic_status = ""
        valid, errors = item.validate()
        assert not valid
        assert "epistemic_status is required" in errors

    def test_validate_invalid_epistemic_status(self):
        # __post_init__ will raise for invalid status, so we test validate directly
        item = AcquiredItem(
            name="Test",
            epistemic_status="OBSERVED",  # valid for init
            source="source",
            acquisition_method="method",
            owner="owner",
        )
        # Manually set to invalid to test validate
        item.epistemic_status = "INVALID"
        valid, errors = item.validate()
        assert not valid
        assert any("invalid epistemic_status" in e for e in errors)

    def test_validate_missing_source(self):
        item = AcquiredItem(
            name="Test",
            epistemic_status="OBSERVED",
            source="",
            acquisition_method="method",
            owner="owner",
        )
        valid, errors = item.validate()
        assert not valid
        assert "source is required" in errors

    def test_validate_missing_acquisition_method(self):
        item = AcquiredItem(
            name="Test",
            epistemic_status="OBSERVED",
            source="source",
            acquisition_method="",
            owner="owner",
        )
        valid, errors = item.validate()
        assert not valid
        assert "acquisition_method is required" in errors

    def test_validate_missing_owner(self):
        item = AcquiredItem(
            name="Test",
            epistemic_status="OBSERVED",
            source="source",
            acquisition_method="method",
            owner="",
        )
        valid, errors = item.validate()
        assert not valid
        assert "owner is required" in errors

    def test_to_dict(self):
        item = AcquiredItem(
            id="AIT-0001",
            name="Test",
            epistemic_status="OBSERVED",
            source="source",
            acquisition_method="method",
            owner="owner",
            context={"domain": "test", "scope": "test", "classification": "public"},
        )
        d = item.to_dict()
        assert d["id"] == "AIT-0001"
        assert d["name"] == "Test"
        assert d["epistemic_status"] == "OBSERVED"
        assert d["source"] == "source"
        assert d["acquisition_method"] == "method"
        assert d["owner"] == "owner"
        assert "timestamp" in d
        assert "context" in d

    def test_all_14_statuses_valid(self):
        assert len(VALID_EPISTEMIC_STATUSES) == 14
        expected = {
            "OBSERVED",
            "REPORTED",
            "RECORDED",
            "INFERRED",
            "HYPOTHESISED",
            "ASSUMED",
            "SIMULATED",
            "EXPERIMENTALLY_VALIDATED",
            "INDEPENDENTLY_VERIFIED",
            "DISPUTED",
            "UNKNOWN",
            "INACCESSIBLE",
            "UNOBSERVABLE",
            "INAPPLICABLE",
        }
        assert expected == VALID_EPISTEMIC_STATUSES


class TestEvidenceRecord:
    """Tests for EvidenceRecord model."""

    def test_create_minimal(self):
        record = EvidenceRecord(
            source="source",
            acquisition_method="method",
            epistemic_status="OBSERVED",
            confidence=0.5,
        )
        assert record.id.startswith("EV-")
        assert record.source == "source"
        assert record.integrity_hash != ""

    def test_create_with_custom_id(self):
        record = EvidenceRecord(
            id="EV-CUSTOM",
            source="source",
            acquisition_method="method",
            epistemic_status="OBSERVED",
            confidence=0.5,
        )
        assert record.id == "EV-CUSTOM"

    def test_invalid_epistemic_status_raises(self):
        with pytest.raises(ValueError):
            EvidenceRecord(
                source="source",
                acquisition_method="method",
                epistemic_status="INVALID",
                confidence=0.5,
            )

    def test_confidence_out_of_range_raises(self):
        with pytest.raises(ValueError):
            EvidenceRecord(
                source="source",
                acquisition_method="method",
                epistemic_status="OBSERVED",
                confidence=1.1,
            )
        with pytest.raises(ValueError):
            EvidenceRecord(
                source="source",
                acquisition_method="method",
                epistemic_status="OBSERVED",
                confidence=-0.1,
            )

    def test_validate_valid(self):
        record = EvidenceRecord(
            source="source",
            acquisition_method="method",
            epistemic_status="OBSERVED",
            confidence=0.9,
        )
        valid, errors = record.validate()
        assert valid
        assert errors == []

    def test_validate_missing_source(self):
        record = EvidenceRecord(
            source="",
            acquisition_method="method",
            epistemic_status="OBSERVED",
            confidence=0.9,
        )
        valid, errors = record.validate()
        assert not valid
        assert "source is required" in errors

    def test_validate_missing_acquisition_method(self):
        record = EvidenceRecord(
            source="source",
            acquisition_method="",
            epistemic_status="OBSERVED",
            confidence=0.9,
        )
        valid, errors = record.validate()
        assert not valid
        assert "acquisition_method is required" in errors

    def test_validate_missing_epistemic_status(self):
        # __post_init__ will raise for empty status, so we test validate directly
        record = EvidenceRecord(
            source="source",
            acquisition_method="method",
            epistemic_status="OBSERVED",  # valid for init
            confidence=0.9,
        )
        # Manually set to empty to test validate
        record.epistemic_status = ""
        valid, errors = record.validate()
        assert not valid
        assert "epistemic_status is required" in errors

    def test_validate_confidence_out_of_range(self):
        # __post_init__ will raise for out of range confidence, so we test validate directly
        record = EvidenceRecord(
            source="source",
            acquisition_method="method",
            epistemic_status="OBSERVED",
            confidence=0.9,  # valid for init
        )
        # Manually set to invalid to test validate
        record.confidence = 1.5
        valid, errors = record.validate()
        assert not valid
        assert "confidence must be between 0 and 1" in errors

    def test_validate_missing_integrity_hash(self):
        record = EvidenceRecord(
            source="source",
            acquisition_method="method",
            epistemic_status="OBSERVED",
            confidence=0.9,
        )
        record.integrity_hash = ""
        valid, errors = record.validate()
        assert not valid
        assert "integrity_hash is required" in errors

    def test_to_dict(self):
        record = EvidenceRecord(
            id="EV-0001",
            source="source",
            acquisition_method="method",
            epistemic_status="OBSERVED",
            confidence=0.9,
            supersession_links=["EV-0002"],
        )
        d = record.to_dict()
        assert d["id"] == "EV-0001"
        assert d["source"] == "source"
        assert d["acquisition_method"] == "method"
        assert d["epistemic_status"] == "OBSERVED"
        assert d["confidence"] == 0.9
        assert d["supersession_links"] == ["EV-0002"]
        assert "timestamp" in d
        assert "integrity_hash" in d


class TestKnowledgeClaim:
    """Tests for KnowledgeClaim model."""

    def test_create_minimal(self):
        claim = KnowledgeClaim(
            scope="test_scope",
            owner="owner",
        )
        assert claim.id.startswith("KNO-")
        assert claim.state == "NEWLY_ACQUIRED"
        assert claim.scope == "test_scope"

    def test_create_with_custom_state(self):
        claim = KnowledgeClaim(
            state="VERIFIED",
            scope="test_scope",
            owner="owner",
        )
        assert claim.state == "VERIFIED"

    def test_invalid_state_raises(self):
        with pytest.raises(ValueError):
            KnowledgeClaim(
                state="INVALID",
                scope="test_scope",
                owner="owner",
            )

    def test_validate_valid(self):
        claim = KnowledgeClaim(
            state="VERIFIED",
            scope="test_scope",
            owner="owner",
        )
        valid, errors = claim.validate()
        assert valid
        assert errors == []

    def test_validate_missing_scope(self):
        claim = KnowledgeClaim(
            scope="",
            owner="owner",
        )
        valid, errors = claim.validate()
        assert not valid
        assert "scope is required" in errors

    def test_validate_missing_owner(self):
        claim = KnowledgeClaim(
            scope="test_scope",
            owner="",
        )
        valid, errors = claim.validate()
        assert not valid
        assert "owner is required" in errors

    def test_transition_valid(self):
        claim = KnowledgeClaim(state="NEWLY_ACQUIRED", scope="test", owner="owner")
        claim.transition("UNDER_ASSESSMENT", "owner", "contract-001")
        assert claim.state == "UNDER_ASSESSMENT"
        assert len(claim.state_history) == 1
        assert claim.state_history[0].from_state == "NEWLY_ACQUIRED"
        assert claim.state_history[0].to_state == "UNDER_ASSESSMENT"
        assert claim.state_history[0].owner == "owner"
        assert claim.state_history[0].contract_id == "contract-001"

    def test_transition_invalid_state_raises(self):
        claim = KnowledgeClaim(state="NEWLY_ACQUIRED", scope="test", owner="owner")
        with pytest.raises(ValueError):
            claim.transition("INVALID_STATE", "owner", "contract-001")

    def test_transition_illegal_raises(self):
        claim = KnowledgeClaim(state="NEWLY_ACQUIRED", scope="test", owner="owner")
        with pytest.raises(ValueError):
            claim.transition("ACCEPTED_WITHIN_SCOPE", "owner", "contract-001")

    def test_to_dict(self):
        claim = KnowledgeClaim(
            id="KNO-0001",
            state="VERIFIED",
            scope="test_scope",
            owner="owner",
            evidence_ids=["EV-0001"],
            supersession_links=["KNO-0002"],
            expiry=datetime.now(UTC) + timedelta(days=30),
        )
        d = claim.to_dict()
        assert d["id"] == "KNO-0001"
        assert d["state"] == "VERIFIED"
        assert d["scope"] == "test_scope"
        assert d["owner"] == "owner"
        assert d["evidence_ids"] == ["EV-0001"]
        assert d["supersession_links"] == ["KNO-0002"]
        assert "expiry" in d
        assert "created_at" in d
        assert "updated_at" in d
        assert "state_history" in d

    def test_to_dict_no_expiry(self):
        claim = KnowledgeClaim(
            state="VERIFIED",
            scope="test_scope",
            owner="owner",
        )
        d = claim.to_dict()
        assert d["expiry"] is None

    def test_state_history_tracking(self):
        claim = KnowledgeClaim(state="NEWLY_ACQUIRED", scope="test", owner="owner")
        claim.transition("UNDER_ASSESSMENT", "owner1", "contract-1")
        claim.transition("VERIFIED", "owner1", "contract-1")
        assert len(claim.state_history) == 2
        assert claim.state_history[0].from_state == "NEWLY_ACQUIRED"
        assert claim.state_history[1].from_state == "UNDER_ASSESSMENT"

    def test_all_12_states_in_transitions(self):
        # VALID_KNOWLEDGE_STATES has 13 states (12 original + REJECTED), LEGAL_TRANSITIONS has all including terminal states
        assert len(VALID_KNOWLEDGE_STATES) == 13
        # LEGAL_TRANSITIONS includes REJECTED, WITHDRAWN, NOT_APPLICABLE which are terminal
        for state in VALID_KNOWLEDGE_STATES:
            assert state in LEGAL_TRANSITIONS


class TestAuditRecord:
    """Tests for AuditRecord model."""

    def test_create_minimal(self):
        record = AuditRecord(
            record_type="test",
            record_id="test_id",
            action="test_action",
            caller_identity="caller",
            authorising_interface="interface",
        )
        assert record.id != ""
        assert record.record_type == "test"

    def test_validate_valid(self):
        record = AuditRecord(
            record_type="test",
            record_id="test_id",
            action="test_action",
            caller_identity="caller",
            authorising_interface="interface",
        )
        valid, errors = record.validate()
        assert valid
        assert errors == []

    def test_validate_missing_id(self):
        record = AuditRecord(
            id="",
            record_type="test",
            record_id="test_id",
            action="test_action",
            caller_identity="caller",
            authorising_interface="interface",
        )
        valid, errors = record.validate()
        assert not valid
        assert "id is required" in errors

    def test_validate_missing_record_type(self):
        record = AuditRecord(
            record_type="",
            record_id="test_id",
            action="test_action",
            caller_identity="caller",
            authorising_interface="interface",
        )
        valid, errors = record.validate()
        assert not valid
        assert "record_type is required" in errors

    def test_validate_missing_record_id(self):
        record = AuditRecord(
            record_type="test",
            record_id="",
            action="test_action",
            caller_identity="caller",
            authorising_interface="interface",
        )
        valid, errors = record.validate()
        assert not valid
        assert "record_id is required" in errors

    def test_validate_missing_action(self):
        record = AuditRecord(
            record_type="test",
            record_id="test_id",
            action="",
            caller_identity="caller",
            authorising_interface="interface",
        )
        valid, errors = record.validate()
        assert not valid
        assert "action is required" in errors

    def test_validate_missing_caller_identity(self):
        record = AuditRecord(
            record_type="test",
            record_id="test_id",
            action="test_action",
            caller_identity="",
            authorising_interface="interface",
        )
        valid, errors = record.validate()
        assert not valid
        assert "caller_identity is required" in errors

    def test_validate_missing_authorising_interface(self):
        record = AuditRecord(
            record_type="test",
            record_id="test_id",
            action="test_action",
            caller_identity="caller",
            authorising_interface="",
        )
        valid, errors = record.validate()
        assert not valid
        assert "authorising_interface is required" in errors

    def test_to_dict(self):
        record = AuditRecord(
            id="AUD-0001",
            record_type="test",
            record_id="test_id",
            action="test_action",
            caller_identity="caller",
            authorising_interface="interface",
            details={"key": "value"},
        )
        d = record.to_dict()
        assert d["id"] == "AUD-0001"
        assert d["record_type"] == "test"
        assert d["record_id"] == "test_id"
        assert d["action"] == "test_action"
        assert d["caller_identity"] == "caller"
        assert d["authorising_interface"] == "interface"
        assert d["details"] == {"key": "value"}
        assert "timestamp" in d


class TestEnforcementControl:
    """Tests for EnforcementControl model."""

    def test_create_valid(self):
        from ucies.models import EnforcementControl

        control = EnforcementControl(
            id="EC-001",
            law_id="LAW-001",
            description="Test control",
            enforcement_point="write",
        )
        assert control.id == "EC-001"
        assert control.law_id == "LAW-001"
        assert control.enforcement_point == "write"

    def test_invalid_enforcement_point_raises(self):
        from ucies.models import EnforcementControl

        with pytest.raises(ValueError):
            EnforcementControl(
                id="EC-001",
                law_id="LAW-001",
                description="Test",
                enforcement_point="invalid",
            )

    def test_validate_valid(self):
        from ucies.models import EnforcementControl

        control = EnforcementControl(
            id="EC-001",
            law_id="LAW-001",
            description="Test",
            enforcement_point="acquisition",
        )
        valid, errors = control.validate()
        assert valid
        assert errors == []

    def test_validate_missing_id(self):
        from ucies.models import EnforcementControl

        control = EnforcementControl(
            id="",
            law_id="LAW-001",
            description="Test",
            enforcement_point="write",
        )
        valid, errors = control.validate()
        assert not valid
        assert "id is required" in errors

    def test_validate_missing_law_id(self):
        from ucies.models import EnforcementControl

        control = EnforcementControl(
            id="EC-001",
            law_id="",
            description="Test",
            enforcement_point="write",
        )
        valid, errors = control.validate()
        assert not valid
        assert "law_id is required" in errors

    def test_validate_missing_description(self):
        from ucies.models import EnforcementControl

        control = EnforcementControl(
            id="EC-001",
            law_id="LAW-001",
            description="",
            enforcement_point="write",
        )
        valid, errors = control.validate()
        assert not valid
        assert "description is required" in errors

    def test_to_dict(self):
        from ucies.models import EnforcementControl

        control = EnforcementControl(
            id="EC-001",
            law_id="LAW-001",
            description="Test control",
            enforcement_point="transition",
        )
        d = control.to_dict()
        assert d["id"] == "EC-001"
        assert d["law_id"] == "LAW-001"
        assert d["description"] == "Test control"
        assert d["enforcement_point"] == "transition"


class TestRecommendation:
    """Tests for Recommendation model."""

    def test_create_minimal(self):
        rec = Recommendation(
            target_id="KNO-0001",
            target_type="knowledge_claim",
            proposed_by="owner",
            rationale="Test rationale",
        )
        assert rec.id.startswith("REC-")
        assert rec.recommendation_type == RecommendationType.ACQUIRE
        assert rec.status == RecommendationStatus.PROPOSED

    def test_create_with_string_enums(self):
        rec = Recommendation(
            target_id="KNO-0001",
            target_type="knowledge_claim",
            proposed_by="owner",
            rationale="Test rationale",
            recommendation_type="transition",
            status="under_review",
        )
        assert rec.recommendation_type == RecommendationType.TRANSITION
        assert rec.status == RecommendationStatus.UNDER_REVIEW

    def test_validate_valid(self):
        rec = Recommendation(
            target_id="KNO-0001",
            target_type="knowledge_claim",
            proposed_by="owner",
            rationale="Test rationale",
        )
        valid, errors = rec.validate()
        assert valid
        assert errors == []

    def test_validate_missing_target_id(self):
        rec = Recommendation(
            target_id="",
            target_type="knowledge_claim",
            proposed_by="owner",
            rationale="Test rationale",
        )
        valid, errors = rec.validate()
        assert not valid
        assert "target_id is required" in errors

    def test_validate_missing_target_type(self):
        rec = Recommendation(
            target_id="KNO-0001",
            target_type="",
            proposed_by="owner",
            rationale="Test rationale",
        )
        valid, errors = rec.validate()
        assert not valid
        assert "target_type is required" in errors

    def test_validate_missing_proposed_by(self):
        rec = Recommendation(
            target_id="KNO-0001",
            target_type="knowledge_claim",
            proposed_by="",
            rationale="Test rationale",
        )
        valid, errors = rec.validate()
        assert not valid
        assert "proposed_by is required" in errors

    def test_validate_missing_rationale(self):
        rec = Recommendation(
            target_id="KNO-0001",
            target_type="knowledge_claim",
            proposed_by="owner",
            rationale="",
        )
        valid, errors = rec.validate()
        assert not valid
        assert "rationale is required" in errors

    def test_validate_invalid_recommendation_type(self):
        rec = Recommendation(
            target_id="KNO-0001",
            target_type="knowledge_claim",
            proposed_by="owner",
            rationale="Test rationale",
            recommendation_type=RecommendationType.ACQUIRE,  # valid for init
        )
        # Manually set to invalid to test validate
        rec.recommendation_type = "invalid_type"
        valid, errors = rec.validate()
        assert not valid
        assert "invalid recommendation_type" in errors[0]

    def test_validate_invalid_status(self):
        rec = Recommendation(
            target_id="KNO-0001",
            target_type="knowledge_claim",
            proposed_by="owner",
            rationale="Test rationale",
            status=RecommendationStatus.PROPOSED,  # valid for init
        )
        # Manually set to invalid to test validate
        rec.status = "invalid_status"
        valid, errors = rec.validate()
        assert not valid
        assert "invalid status" in errors[0]

    def test_accept(self):
        rec = Recommendation(
            target_id="KNO-0001",
            target_type="knowledge_claim",
            proposed_by="owner",
            rationale="Test rationale",
        )
        rec.accept("reviewer", "Approved")
        assert rec.status == RecommendationStatus.ACCEPTED
        assert rec.reviewed_by == "reviewer"
        assert rec.review_notes == "Approved"
        assert rec.reviewed_at is not None

    def test_reject(self):
        rec = Recommendation(
            target_id="KNO-0001",
            target_type="knowledge_claim",
            proposed_by="owner",
            rationale="Test rationale",
        )
        rec.reject("reviewer", "Not needed")
        assert rec.status == RecommendationStatus.REJECTED
        assert rec.reviewed_by == "reviewer"
        assert rec.review_notes == "Not needed"

    def test_mark_implemented_after_accept(self):
        rec = Recommendation(
            target_id="KNO-0001",
            target_type="knowledge_claim",
            proposed_by="owner",
            rationale="Test rationale",
        )
        rec.accept("reviewer")
        rec.mark_implemented()
        assert rec.status == RecommendationStatus.IMPLEMENTED

    def test_mark_implemented_without_accept_raises(self):
        rec = Recommendation(
            target_id="KNO-0001",
            target_type="knowledge_claim",
            proposed_by="owner",
            rationale="Test rationale",
        )
        with pytest.raises(ValueError):
            rec.mark_implemented()

    def test_to_dict(self):
        rec = Recommendation(
            id="REC-0001",
            recommendation_type=RecommendationType.TRANSITION,
            target_id="KNO-0001",
            target_type="knowledge_claim",
            proposed_by="owner",
            rationale="Test rationale",
            status=RecommendationStatus.ACCEPTED,
            reviewed_by="reviewer",
            review_notes="Approved",
            authority_level_required="A4",
            expiry=datetime.now(UTC) + timedelta(days=30),
        )
        d = rec.to_dict()
        assert d["id"] == "REC-0001"
        assert d["recommendation_type"] == "transition"
        assert d["target_id"] == "KNO-0001"
        assert d["target_type"] == "knowledge_claim"
        assert d["proposed_by"] == "owner"
        assert d["rationale"] == "Test rationale"
        assert d["status"] == "accepted"
        assert d["reviewed_by"] == "reviewer"
        assert d["review_notes"] == "Approved"
        assert d["authority_level_required"] == "A4"
        assert "expiry" in d

    def test_to_dict_no_reviewed(self):
        rec = Recommendation(
            target_id="KNO-0001",
            target_type="knowledge_claim",
            proposed_by="owner",
            rationale="Test rationale",
        )
        d = rec.to_dict()
        assert d["reviewed_by"] is None
        assert d["reviewed_at"] is None


class TestEvolutionProposal:
    """Tests for EvolutionProposal model."""

    def test_create_minimal(self):
        evo = EvolutionProposal(
            title="Test Evolution",
            description="Test description",
            proposed_by="owner",
            migration_plan="Migrate data",
            rollback_plan="Rollback data",
            risk_assessment="Low risk",
        )
        assert evo.id.startswith("EVO-")
        assert evo.status == EvolutionProposalStatus.DRAFT

    def test_create_with_string_status(self):
        evo = EvolutionProposal(
            title="Test",
            description="Desc",
            proposed_by="owner",
            migration_plan="Plan",
            rollback_plan="Rollback",
            risk_assessment="Risk",
            status="submitted",
        )
        assert evo.status == EvolutionProposalStatus.SUBMITTED

    def test_validate_valid(self):
        evo = EvolutionProposal(
            title="Test",
            description="Desc",
            proposed_by="owner",
            migration_plan="Plan",
            rollback_plan="Rollback",
            risk_assessment="Risk",
        )
        valid, errors = evo.validate()
        assert valid
        assert errors == []

    def test_validate_missing_id(self):
        evo = EvolutionProposal(
            title="Test",
            description="Desc",
            proposed_by="owner",
            migration_plan="Plan",
            rollback_plan="Rollback",
            risk_assessment="Risk",
        )
        # Manually set to empty to test validate
        evo.id = ""
        valid, errors = evo.validate()
        assert not valid
        assert "id is required" in errors

    def test_validate_missing_title(self):
        evo = EvolutionProposal(
            title="",
            description="Desc",
            proposed_by="owner",
            migration_plan="Plan",
            rollback_plan="Rollback",
            risk_assessment="Risk",
        )
        valid, errors = evo.validate()
        assert not valid
        assert "title is required" in errors

    def test_validate_missing_description(self):
        evo = EvolutionProposal(
            title="Test",
            description="",
            proposed_by="owner",
            migration_plan="Plan",
            rollback_plan="Rollback",
            risk_assessment="Risk",
        )
        valid, errors = evo.validate()
        assert not valid
        assert "description is required" in errors

    def test_validate_missing_proposed_by(self):
        evo = EvolutionProposal(
            title="Test",
            description="Desc",
            proposed_by="",
            migration_plan="Plan",
            rollback_plan="Rollback",
            risk_assessment="Risk",
        )
        valid, errors = evo.validate()
        assert not valid
        assert "proposed_by is required" in errors

    def test_validate_missing_migration_plan(self):
        evo = EvolutionProposal(
            title="Test",
            description="Desc",
            proposed_by="owner",
            migration_plan="",
            rollback_plan="Rollback",
            risk_assessment="Risk",
        )
        valid, errors = evo.validate()
        assert not valid
        assert "migration_plan is required" in errors

    def test_validate_missing_rollback_plan(self):
        evo = EvolutionProposal(
            title="Test",
            description="Desc",
            proposed_by="owner",
            migration_plan="Plan",
            rollback_plan="",
            risk_assessment="Risk",
        )
        valid, errors = evo.validate()
        assert not valid
        assert "rollback_plan is required" in errors

    def test_validate_missing_risk_assessment(self):
        evo = EvolutionProposal(
            title="Test",
            description="Desc",
            proposed_by="owner",
            migration_plan="Plan",
            rollback_plan="Rollback",
            risk_assessment="",
        )
        valid, errors = evo.validate()
        assert not valid
        assert "risk_assessment is required" in errors

    def test_validate_invalid_status(self):
        evo = EvolutionProposal(
            title="Test",
            description="Desc",
            proposed_by="owner",
            migration_plan="Plan",
            rollback_plan="Rollback",
            risk_assessment="Risk",
            status=EvolutionProposalStatus.DRAFT,  # valid for init
        )
        # Manually set to invalid to test validate
        evo.status = "invalid"
        valid, errors = evo.validate()
        assert not valid
        assert "invalid status" in errors[0]

    def test_submit(self):
        evo = EvolutionProposal(
            title="Test",
            description="Desc",
            proposed_by="owner",
            migration_plan="Plan",
            rollback_plan="Rollback",
            risk_assessment="Risk",
        )
        evo.submit()
        assert evo.status == EvolutionProposalStatus.SUBMITTED

    def test_submit_from_non_draft_raises(self):
        evo = EvolutionProposal(
            title="Test",
            description="Desc",
            proposed_by="owner",
            migration_plan="Plan",
            rollback_plan="Rollback",
            risk_assessment="Risk",
            status=EvolutionProposalStatus.SUBMITTED,
        )
        with pytest.raises(ValueError):
            evo.submit()

    def test_start_assessment(self):
        evo = EvolutionProposal(
            title="Test",
            description="Desc",
            proposed_by="owner",
            migration_plan="Plan",
            rollback_plan="Rollback",
            risk_assessment="Risk",
        )
        evo.submit()
        evo.start_assessment("assessor")
        assert evo.status == EvolutionProposalStatus.UNDER_ASSESSMENT
        assert evo.assessed_by == "assessor"
        assert evo.assessed_at is not None

    def test_start_assessment_from_non_submitted_raises(self):
        evo = EvolutionProposal(
            title="Test",
            description="Desc",
            proposed_by="owner",
            migration_plan="Plan",
            rollback_plan="Rollback",
            risk_assessment="Risk",
            status=EvolutionProposalStatus.DRAFT,
        )
        with pytest.raises(ValueError):
            evo.start_assessment("assessor")

    def test_approve(self):
        evo = EvolutionProposal(
            title="Test",
            description="Desc",
            proposed_by="owner",
            migration_plan="Plan",
            rollback_plan="Rollback",
            risk_assessment="Risk",
        )
        evo.submit()
        evo.start_assessment("assessor")
        evo.approve("Approved")
        assert evo.status == EvolutionProposalStatus.APPROVED
        assert evo.assessment_notes == "Approved"

    def test_approve_from_non_assessed_raises(self):
        evo = EvolutionProposal(
            title="Test",
            description="Desc",
            proposed_by="owner",
            migration_plan="Plan",
            rollback_plan="Rollback",
            risk_assessment="Risk",
            status=EvolutionProposalStatus.SUBMITTED,
        )
        with pytest.raises(ValueError):
            evo.approve()

    def test_reject(self):
        evo = EvolutionProposal(
            title="Test",
            description="Desc",
            proposed_by="owner",
            migration_plan="Plan",
            rollback_plan="Rollback",
            risk_assessment="Risk",
        )
        evo.submit()
        evo.start_assessment("assessor")
        evo.reject("Rejected")
        assert evo.status == EvolutionProposalStatus.REJECTED
        assert evo.assessment_notes == "Rejected"

    def test_reject_from_non_assessed_raises(self):
        evo = EvolutionProposal(
            title="Test",
            description="Desc",
            proposed_by="owner",
            migration_plan="Plan",
            rollback_plan="Rollback",
            risk_assessment="Risk",
            status=EvolutionProposalStatus.SUBMITTED,
        )
        with pytest.raises(ValueError):
            evo.reject()

    def test_implement(self):
        evo = EvolutionProposal(
            title="Test",
            description="Desc",
            proposed_by="owner",
            migration_plan="Plan",
            rollback_plan="Rollback",
            risk_assessment="Risk",
        )
        evo.submit()
        evo.start_assessment("assessor")
        evo.approve()
        evo.implement()
        assert evo.status == EvolutionProposalStatus.IMPLEMENTED
        assert evo.implemented_at is not None

    def test_implement_from_non_approved_raises(self):
        evo = EvolutionProposal(
            title="Test",
            description="Desc",
            proposed_by="owner",
            migration_plan="Plan",
            rollback_plan="Rollback",
            risk_assessment="Risk",
            status=EvolutionProposalStatus.UNDER_ASSESSMENT,
        )
        with pytest.raises(ValueError):
            evo.implement()

    def test_rollback(self):
        evo = EvolutionProposal(
            title="Test",
            description="Desc",
            proposed_by="owner",
            migration_plan="Plan",
            rollback_plan="Rollback",
            risk_assessment="Risk",
        )
        evo.submit()
        evo.start_assessment("assessor")
        evo.approve()
        evo.implement()
        evo.rollback("Rolled back")
        assert evo.status == EvolutionProposalStatus.ROLLED_BACK
        assert evo.rolled_back_at is not None
        assert evo.assessment_notes == "Rolled back"

    def test_rollback_from_non_implemented_raises(self):
        evo = EvolutionProposal(
            title="Test",
            description="Desc",
            proposed_by="owner",
            migration_plan="Plan",
            rollback_plan="Rollback",
            risk_assessment="Risk",
            status=EvolutionProposalStatus.APPROVED,
        )
        with pytest.raises(ValueError):
            evo.rollback()

    def test_to_dict(self):
        evo = EvolutionProposal(
            id="EVO-0001",
            title="Test",
            description="Desc",
            proposed_by="owner",
            migration_plan="Plan",
            rollback_plan="Rollback",
            risk_assessment="Risk",
            status=EvolutionProposalStatus.APPROVED,
            affects=["LAW-001", "LAW-002"],
            required_gates=["G1", "G2"],
            authority_level_required="A7",
        )
        d = evo.to_dict()
        assert d["id"] == "EVO-0001"
        assert d["title"] == "Test"
        assert d["description"] == "Desc"
        assert d["proposed_by"] == "owner"
        assert d["migration_plan"] == "Plan"
        assert d["rollback_plan"] == "Rollback"
        assert d["risk_assessment"] == "Risk"
        assert d["status"] == "approved"
        assert d["affects"] == ["LAW-001", "LAW-002"]
        assert d["required_gates"] == ["G1", "G2"]
        assert d["authority_level_required"] == "A7"
        assert "proposed_at" in d


class TestMemoryClass:
    """Tests for MemoryClass enum."""

    def test_all_values(self):
        assert MemoryClass.MEM_W.value == "MEM-W"
        assert MemoryClass.MEM_E.value == "MEM-E"
        assert MemoryClass.MEM_K.value == "MEM-K"
        assert MemoryClass.MEM_M.value == "MEM-M"
        assert MemoryClass.MEM_D.value == "MEM-D"
        assert MemoryClass.MEM_P.value == "MEM-P"
        assert MemoryClass.MEM_U.value == "MEM-U"

    def test_str_enum(self):
        assert str(MemoryClass.MEM_W) == "MEM-W"


class TestTransitionRecord:
    """Tests for _TransitionRecord dataclass."""

    def test_create(self):
        record = _TransitionRecord(
            from_state="NEWLY_ACQUIRED",
            to_state="UNDER_ASSESSMENT",
            timestamp=datetime.now(UTC),
            owner="owner",
            contract_id="contract-001",
        )
        assert record.from_state == "NEWLY_ACQUIRED"
        assert record.to_state == "UNDER_ASSESSMENT"
        assert record.owner == "owner"
        assert record.contract_id == "contract-001"


class TestEnums:
    """Tests for enum completeness."""

    def test_recommendation_type_all_values(self):
        assert len(RecommendationType) == 6
        assert RecommendationType.ACQUIRE.value == "acquire"
        assert RecommendationType.TRANSITION.value == "transition"
        assert RecommendationType.SUPERSEDE.value == "supersede"
        assert RecommendationType.RETRACT.value == "retract"
        assert RecommendationType.EVOLVE.value == "evolve"
        assert RecommendationType.COMPLIANCE.value == "compliance"

    def test_recommendation_status_all_values(self):
        assert len(RecommendationStatus) == 6
        assert RecommendationStatus.PROPOSED.value == "proposed"
        assert RecommendationStatus.UNDER_REVIEW.value == "under_review"
        assert RecommendationStatus.ACCEPTED.value == "accepted"
        assert RecommendationStatus.REJECTED.value == "rejected"
        assert RecommendationStatus.IMPLEMENTED.value == "implemented"
        assert RecommendationStatus.EXPIRED.value == "expired"

    def test_evolution_proposal_status_all_values(self):
        assert len(EvolutionProposalStatus) == 7
        assert EvolutionProposalStatus.DRAFT.value == "draft"
        assert EvolutionProposalStatus.SUBMITTED.value == "submitted"
        assert EvolutionProposalStatus.UNDER_ASSESSMENT.value == "under_assessment"
        assert EvolutionProposalStatus.APPROVED.value == "approved"
        assert EvolutionProposalStatus.REJECTED.value == "rejected"
        assert EvolutionProposalStatus.IMPLEMENTED.value == "implemented"
        assert EvolutionProposalStatus.ROLLED_BACK.value == "rolled_back"
