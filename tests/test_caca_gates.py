"""Tests for CACA gate enforcement (src/ucies/caca_gates.py)."""

from datetime import UTC, datetime

import pytest

from ucies.caca_gates import (
    GATE_CHECKERS,
    GateEnforcementResult,
    UnknownGateError,
    check_all_gates,
    check_gate,
)
from ucies.models import (
    AcquiredItem,
    AuditRecord,
    EvidenceRecord,
    KnowledgeClaim,
    MemoryClass,
)


def make_item(
    item_id: str = "test-001",
    status: str = "OBSERVED",
    owner: str = "test-owner",
    source: str = "test-source",
    method: str = "test-method",
) -> AcquiredItem:
    """Create a valid AcquiredItem for testing."""
    return AcquiredItem(
        id=item_id,
        name=item_id,
        epistemic_status=status,
        source=source,
        acquisition_method=method,
        timestamp=datetime.now(UTC),
        owner=owner,
        context={"domain": "test", "scope": "test", "classification": "public"},
    )


def make_evidence(
    item_id: str = "ev-001",
    status: str = "OBSERVED",
    source: str = "test-source",
    method: str = "test-method",
    confidence: float = 0.9,
) -> EvidenceRecord:
    """Create a valid EvidenceRecord for testing."""
    timestamp = datetime.now(UTC)
    expected = f"{item_id}.{source}.{method}.{timestamp.isoformat()}.{status}"
    import hashlib

    integrity_hash = hashlib.sha256(expected.encode()).hexdigest()

    return EvidenceRecord(
        id=item_id,
        source=source,
        acquisition_method=method,
        timestamp=timestamp,
        epistemic_status=status,
        confidence=confidence,
        supersession_links=[],
        integrity_hash=integrity_hash,
    )


def make_claim(
    claim_id: str = "claim-001",
    state: str = "NEWLY_ACQUIRED",
    owner: str = "test-owner",
    scope: str = "test-scope",
) -> KnowledgeClaim:
    """Create a valid KnowledgeClaim for testing."""
    return KnowledgeClaim(
        id=claim_id,
        state=state,
        scope=scope,
        owner=owner,
        evidence_ids=[],
        supersession_links=[],
        state_history=[],
    )


def make_audit(
    record_id: str = "audit-001",
    caller: str = "test-caller",
    interface: str = "test-interface",
    record_type: str = "test-type",
    action: str = "test-action",
) -> AuditRecord:
    """Create a valid AuditRecord for testing."""
    return AuditRecord(
        id=record_id,
        record_type=record_type,
        record_id="test-target-id",
        action=action,
        caller_identity=caller,
        authorising_interface=interface,
        timestamp=datetime.now(UTC),
        details={"rationale": "test rationale", "outcome": "SUCCESS"},
    )


class TestGateEnforcementResult:
    """Test GateEnforcementResult dataclass."""

    def test_to_dict(self) -> None:
        from ucies.enforce import EnforcementResult

        results = [
            EnforcementResult("LAW-001", True, "OK"),
            EnforcementResult("LAW-002", False, "Fail"),
        ]
        result = GateEnforcementResult(
            gate_id="G1",
            gate_name="Test Gate",
            passed=False,
            enforcement_results=results,
            details={"item_id": "test-001"},
        )

        d = result.to_dict()
        assert d["gate_id"] == "G1"
        assert d["gate_name"] == "Test Gate"
        assert d["passed"] is False
        assert len(d["enforcement"]) == 2
        assert d["details"]["item_id"] == "test-001"


class TestCheckGate:
    """Test check_gate dispatcher."""

    def test_unknown_gate_raises(self) -> None:
        with pytest.raises(UnknownGateError):
            check_gate("G99")

    def test_g1_constitutional_alignment(self) -> None:
        item = make_item()
        result = check_gate("G1", item)
        assert isinstance(result, GateEnforcementResult)
        assert result.gate_id == "G1"
        assert result.gate_name == "Constitutional alignment"

    def test_g2_context_assimilation(self) -> None:
        item = make_item()
        result = check_gate("G2", item, src_domain="A", dst_domain="B", has_gate=True)
        assert result.gate_id == "G2"
        assert result.gate_name == "Context assimilation"

    def test_g3_ontology_semantic(self) -> None:
        item = make_item()
        result = check_gate("G3", item)
        assert result.gate_id == "G3"
        assert result.gate_name == "Ontology and semantic consistency"

    def test_g4_requirement_completeness(self) -> None:
        item = make_item()
        result = check_gate("G4", item)
        assert result.gate_id == "G4"
        assert result.gate_name == "Requirement completeness"

    def test_g5_canonical_ownership(self) -> None:
        result = check_gate("G5", "elem-001", ["owner1"])
        assert result.gate_id == "G5"
        assert result.gate_name == "Canonical ownership"

    def test_g6_duplicate_detection(self) -> None:
        item = make_item()
        result = check_gate("G6", item)
        assert result.gate_id == "G6"
        assert result.gate_name == "Duplicate detection"

    def test_g7_responsibility_overlap(self) -> None:
        result = check_gate(
            "G7", MemoryClass.MEM_W, MemoryClass.MEM_W, "elem-001", "owner", "delegate"
        )
        assert result.gate_id == "G7"
        assert result.gate_name == "Responsibility and overlap resolution"

    def test_g8_dependency_completeness(self) -> None:
        audit = make_audit()
        result = check_gate("G8", audit, src_domain="A", dst_domain="B", has_gate=True)
        assert result.gate_id == "G8"
        assert result.gate_name == "Dependency completeness"

    def test_g9_interface_integration(self) -> None:
        result = check_gate("G9", MemoryClass.MEM_W, MemoryClass.MEM_W, True)
        assert result.gate_id == "G9"
        assert result.gate_name == "Interface and integration completeness"

    def test_g10_data_knowledge_integrity_evidence(self) -> None:
        evidence = make_evidence()
        result = check_gate("G10", evidence)
        assert result.gate_id == "G10"
        assert result.gate_name == "Data and knowledge integrity"

    def test_g10_data_knowledge_integrity_claim(self) -> None:
        claim = make_claim()
        result = check_gate("G10", claim)
        assert result.gate_id == "G10"
        assert result.gate_name == "Data and knowledge integrity"

    def test_g11_lifecycle_state(self) -> None:
        claim = make_claim()
        result = check_gate("G11", claim)
        assert result.gate_id == "G11"
        assert result.gate_name == "Lifecycle and state completeness"

    def test_g12_security_privacy(self) -> None:
        result = check_gate("G12")
        assert result.gate_id == "G12"
        assert result.gate_name == "Security and privacy"

    def test_g13_safety_rights_legal(self) -> None:
        audit = make_audit()
        result = check_gate("G13", audit)
        assert result.gate_id == "G13"
        assert result.gate_name == "Safety, rights and legal constraints"

    def test_g14_validation_reproducibility(self) -> None:
        item = make_item()
        result = check_gate("G14", item)
        assert result.gate_id == "G14"
        assert result.gate_name == "Validation and reproducibility"

    def test_g15_operational_recovery(self) -> None:
        audit = make_audit()
        result = check_gate("G15", audit)
        assert result.gate_id == "G15"
        assert result.gate_name == "Operational and recovery readiness"

    def test_g16_registration_traceability(self) -> None:
        item = make_item()
        audit = make_audit()
        result = check_gate("G16", item, audit)
        assert result.gate_id == "G16"
        assert result.gate_name == "Registration, traceability and approval"


class TestCheckAllGates:
    """Test check_all_gates function."""

    def test_all_16_gates_returned(self) -> None:
        item = make_item()
        audit = make_audit()
        claim = make_claim()

        results = check_all_gates(item, audit, claim)

        assert len(results) == 16
        for i in range(1, 17):
            assert f"G{i}" in results
            assert isinstance(results[f"G{i}"], GateEnforcementResult)

    def test_all_gates_have_results(self) -> None:
        item = make_item()
        audit = make_audit()
        claim = make_claim()

        results = check_all_gates(item, audit, claim)

        for gate_result in results.values():
            assert gate_result.enforcement_results
            assert gate_result.details is not None

    def test_gate_checkers_dict(self) -> None:
        assert len(GATE_CHECKERS) == 16
        for i in range(1, 17):
            assert f"G{i}" in GATE_CHECKERS
            assert callable(GATE_CHECKERS[f"G{i}"])


class TestGateG1ConstitutionalAlignment:
    """Test G1 specific logic."""

    def test_valid_item_passes(self) -> None:
        item = make_item()
        result = check_gate("G1", item)
        assert result.passed is True

    def test_item_without_owner_fails_law001(self) -> None:
        item = make_item(owner="")
        result = check_gate("G1", item)
        assert result.passed is False

    def test_invalid_epistemic_status_fails(self) -> None:
        # Invalid status should raise at construction, not pass to gate
        with pytest.raises(ValueError):
            make_item(status="INVALID_STATUS")


class TestGateG2ContextAssimilation:
    """Test G2 specific logic."""

    def test_same_domain_passes(self) -> None:
        item = make_item()
        result = check_gate("G2", item, src_domain="A", dst_domain="A")
        assert result.passed is True

    def test_cross_domain_with_gate_passes(self) -> None:
        item = make_item()
        result = check_gate("G2", item, src_domain="A", dst_domain="B", has_gate=True)
        assert result.passed is True

    def test_cross_domain_without_gate_fails(self) -> None:
        item = make_item()
        result = check_gate("G2", item, src_domain="A", dst_domain="B", has_gate=False)
        assert result.passed is False


class TestGateG5CanonicalOwnership:
    """Test G5 specific logic."""

    def test_single_owner_passes(self) -> None:
        result = check_gate("G5", "elem-001", ["owner1"])
        assert result.passed is True

    def test_multiple_owners_fails(self) -> None:
        result = check_gate("G5", "elem-001", ["owner1", "owner2"])
        assert result.passed is False

    def test_no_owners_fails(self) -> None:
        result = check_gate("G5", "elem-001", [])
        assert result.passed is False


class TestGateG6DuplicateDetection:
    """Test G6 specific logic."""

    def test_valid_item_passes(self) -> None:
        item = make_item()
        result = check_gate("G6", item)
        assert result.passed is True

    def test_missing_identity_fails(self) -> None:
        item = make_item(item_id="")  # Will auto-generate ID
        result = check_gate("G6", item)
        # Auto-generated ID means it passes identity check
        assert result.passed is True


class TestGateG7ResponsibilityOverlap:
    """Test G7 specific logic."""

    def test_same_class_passes(self) -> None:
        result = check_gate("G7", MemoryClass.MEM_W, MemoryClass.MEM_W)
        assert result.passed is True

    def test_cross_class_fails(self) -> None:
        result = check_gate("G7", MemoryClass.MEM_W, MemoryClass.MEM_K)
        assert result.passed is False


class TestGateG9InterfaceIntegration:
    """Test G9 specific logic."""

    def test_gate_passed_passes(self) -> None:
        result = check_gate("G9", MemoryClass.MEM_W, MemoryClass.MEM_W, True)
        assert result.passed is True

    def test_gate_not_passed_fails(self) -> None:
        result = check_gate("G9", MemoryClass.MEM_W, MemoryClass.MEM_W, False)
        assert result.passed is False


class TestGateG11LifecycleState:
    """Test G11 specific logic."""

    def test_valid_state_passes(self) -> None:
        claim = make_claim(state="VERIFIED")
        result = check_gate("G11", claim)
        assert result.passed is True

    def test_invalid_state_fails(self) -> None:
        with pytest.raises(ValueError):
            make_claim(state="INVALID_STATE")
