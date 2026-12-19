"""Comprehensive test suite for UCIES enforcement system.

Tests every law, every model, every enforcement function.
All tests use pytest assert idiom (no return values).
"""

from datetime import UTC, datetime, timedelta

import pytest

from ucies.enforce import (
    EnforcementResult,
    enforce_all,
    enforce_epistemic_status,
    enforce_evidence,
    enforce_evidence_integrity,
    enforce_knowledge,
    enforce_law_001_sovereign_purpose,
    enforce_law_002_identity_continuity,
    enforce_law_034_responsibility_separation,
    enforce_law_036_assessment_supremacy,
    enforce_no_cross_class_access,
    enforce_retention,
    enforce_single_owner,
    enforce_supersession,
    enforce_traceability,
)
from ucies.gates import (
    CACAGateTracker,
    GateStatus,
)
from ucies.models import (
    LEGAL_TRANSITIONS,
    VALID_EPISTEMIC_STATUSES,
    VALID_KNOWLEDGE_STATES,
    AcquiredItem,
    AuditRecord,
    EvidenceRecord,
    KnowledgeClaim,
    MemoryClass,
)

# ---------------------------------------------------------------------------
# Test fixtures
# ---------------------------------------------------------------------------


def create_item(**kwargs) -> AcquiredItem:
    defaults = {
        "id": "AIT-0001",
        "name": "Test Item",
        "epistemic_status": "OBSERVED",
        "source": "Test Source",
        "acquisition_method": "test_method",
        "timestamp": datetime.now(UTC),
        "owner": "test_owner",
        "context": {"domain": "test", "scope": "test", "classification": "public"},
    }
    defaults.update(kwargs)
    return AcquiredItem(**defaults)


def create_evidence(**kwargs) -> EvidenceRecord:
    defaults = {
        "id": "EV-0001",
        "source": "Test Source",
        "acquisition_method": "test_method",
        "timestamp": datetime.now(UTC),
        "epistemic_status": "OBSERVED",
        "confidence": 0.9,
        "supersession_links": [],
    }
    defaults.update(kwargs)
    return EvidenceRecord(**defaults)


def create_knowledge(**kwargs) -> KnowledgeClaim:
    defaults = {
        "id": "KNO-0001",
        "state": "NEWLY_ACQUIRED",
        "scope": "test_scope",
        "owner": "test_owner",
        "evidence_ids": [],
    }
    defaults.update(kwargs)
    return KnowledgeClaim(**defaults)


def create_audit(**kwargs) -> AuditRecord:
    defaults = {
        "id": "AUD-0001",
        "record_type": "test",
        "record_id": "test_id",
        "action": "test_action",
        "caller_identity": "test_caller",
        "authorising_interface": "test_interface",
        "timestamp": datetime.now(UTC),
        "details": {},
    }
    defaults.update(kwargs)
    return AuditRecord(**defaults)


# ---------------------------------------------------------------------------
# Epistemic status enforcement (LAW-003, LAW-004)
# ---------------------------------------------------------------------------


def test_valid_epistemic_status_passes():
    item = create_item(epistemic_status="OBSERVED")
    results = enforce_epistemic_status(item)
    assert all(r.passed for r in results)


def test_invalid_epistemic_status_raises():
    with pytest.raises(ValueError):
        create_item(epistemic_status="INVALID_STATUS")


def test_all_14_statuses_are_valid():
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


# ---------------------------------------------------------------------------
# Knowledge state machine (12-state)
# ---------------------------------------------------------------------------


def test_initial_state_is_newly_acquired():
    claim = create_knowledge(state="NEWLY_ACQUIRED")
    assert claim.state == "NEWLY_ACQUIRED"


def test_valid_transition_works():
    claim = create_knowledge(state="NEWLY_ACQUIRED")
    claim.transition("UNDER_ASSESSMENT", "test_owner", "contract-001")
    assert claim.state == "UNDER_ASSESSMENT"


def test_invalid_transition_raises():
    claim = create_knowledge(state="NEWLY_ACQUIRED")
    with pytest.raises(ValueError):
        claim.transition("ACCEPTED_WITHIN_SCOPE", "test_owner", "contract-002")


def test_all_12_states_in_transitions():
    for state in VALID_KNOWLEDGE_STATES:
        assert state in LEGAL_TRANSITIONS, f"State {state} missing from transitions"


def test_terminal_states_have_no_outgoing():
    # Per contracts/ontology/knowledge-state.schema.json, only RETRACTED and WITHDRAWN are truly terminal
    # SUPERSEDED -> RETRACTED, EXPIRED -> RETRACTED
    terminals = {"RETRACTED", "WITHDRAWN"}
    for state in terminals:
        assert LEGAL_TRANSITIONS[state] == frozenset(), (
            f"Terminal state {state} should have no outgoing transitions"
        )

    # SUPERSEDED and EXPIRED have one outgoing transition each (to RETRACTED)
    assert LEGAL_TRANSITIONS["SUPERSEDED"] == frozenset({"RETRACTED"})
    assert LEGAL_TRANSITIONS["EXPIRED"] == frozenset({"RETRACTED"})


# ---------------------------------------------------------------------------
# Memory class system (7 classes)
# ---------------------------------------------------------------------------


def test_same_class_access_passes():
    results = enforce_no_cross_class_access(MemoryClass.MEM_E, MemoryClass.MEM_E)
    assert results[0].passed


def test_cross_class_access_fails():
    results = enforce_no_cross_class_access(MemoryClass.MEM_E, MemoryClass.MEM_K)
    assert not results[0].passed


def test_all_7_memory_classes_exist():
    expected = {"MEM-W", "MEM-E", "MEM-K", "MEM-M", "MEM-D", "MEM-P", "MEM-U"}
    actual = {cls.value for cls in MemoryClass}
    assert actual == expected


# ---------------------------------------------------------------------------
# Ownership validator
# ---------------------------------------------------------------------------


def test_single_owner_passes():
    results = enforce_single_owner("test-id", ["owner1"])
    assert results[0].passed


def test_multiple_owners_fails():
    results = enforce_single_owner("test-id", ["owner1", "owner2"])
    assert not results[0].passed


def test_no_owners_fails():
    results = enforce_single_owner("test-id", [])
    assert not results[0].passed


# ---------------------------------------------------------------------------
# Traceability
# ---------------------------------------------------------------------------


def test_valid_item_passes_traceability():
    item = create_item()
    results = enforce_traceability(item)
    assert all(r.passed for r in results)


def test_missing_source_fails_traceability():
    item = create_item(source="")
    results = enforce_traceability(item)
    assert not all(r.passed for r in results)


# ---------------------------------------------------------------------------
# Evidence integrity (LAW-006)
# ---------------------------------------------------------------------------


def test_valid_evidence_passes_hash_check():
    record = create_evidence()
    results = enforce_evidence_integrity(record)
    hash_checks = [r for r in results if "HASH" in r.law_id]
    assert all(r.passed for r in hash_checks)


def test_missing_source_fails():
    record = create_evidence(source="")
    results = enforce_evidence_integrity(record)
    assert not all(r.passed for r in results)


# ---------------------------------------------------------------------------
# Supersession (LAW-015)
# ---------------------------------------------------------------------------


def test_valid_supersession_passes():
    current = create_knowledge(id="KNO-0001")
    superseding = create_knowledge(id="KNO-0002", supersession_links=["KNO-0001"])
    results = enforce_supersession(current, superseding)
    assert results[0].passed


def test_missing_supersession_link_fails():
    current = create_knowledge(id="KNO-0003")
    superseding = create_knowledge(id="KNO-0004", supersession_links=[])
    results = enforce_supersession(current, superseding)
    assert not results[0].passed


# ---------------------------------------------------------------------------
# Retention (plan/11)
# ---------------------------------------------------------------------------


def test_evidence_is_permanent():
    results = enforce_retention("evidence", MemoryClass.MEM_E, 999)
    assert results[0].passed


def test_working_memory_is_session_scoped():
    results = enforce_retention("working", MemoryClass.MEM_W, 0)
    assert results[0].passed


def test_working_memory_with_days_fails():
    results = enforce_retention("working", MemoryClass.MEM_W, 10)
    assert not results[0].passed


# ---------------------------------------------------------------------------
# LAW-001: Sovereign purpose
# ---------------------------------------------------------------------------


def test_law_001_with_owner_passes():
    item = create_item()
    results = enforce_law_001_sovereign_purpose(item)
    assert results[0].passed


def test_law_001_without_owner_fails():
    item = create_item(owner="")
    results = enforce_law_001_sovereign_purpose(item)
    assert not results[0].passed


# ---------------------------------------------------------------------------
# LAW-002: Identity continuity
# ---------------------------------------------------------------------------


def test_law_002_valid_identity_passes():
    results = enforce_law_002_identity_continuity("test-id", "test-owner")
    assert results[0].passed


def test_law_002_missing_id_fails():
    results = enforce_law_002_identity_continuity("", "test-owner")
    assert not results[0].passed


def test_law_002_missing_owner_fails():
    results = enforce_law_002_identity_continuity("test-id", "")
    assert not results[0].passed


# ---------------------------------------------------------------------------
# LAW-034: Responsibility separation
# ---------------------------------------------------------------------------


def test_law_034_same_class_passes():
    results = enforce_law_034_responsibility_separation(MemoryClass.MEM_E, MemoryClass.MEM_E)
    assert results[0].passed


def test_law_034_different_class_fails():
    results = enforce_law_034_responsibility_separation(MemoryClass.MEM_E, MemoryClass.MEM_K)
    assert not results[0].passed


# ---------------------------------------------------------------------------
# LAW-036: Assessment supremacy
# ---------------------------------------------------------------------------


def test_law_036_gate_passed_passes():
    results = enforce_law_036_assessment_supremacy(True)
    assert results[0].passed


def test_law_036_gate_not_passed_fails():
    results = enforce_law_036_assessment_supremacy(False)
    assert not results[0].passed


# ---------------------------------------------------------------------------
# CACA gates
# ---------------------------------------------------------------------------


def test_16_gates_exist():
    tracker = CACAGateTracker()
    assert len(tracker.list_gates()) == 16


def test_gate_ids_are_g1_to_g16():
    tracker = CACAGateTracker()
    expected = {f"G{i}" for i in range(1, 17)}
    actual = {gate.id for gate in tracker.list_gates()}
    assert actual == expected


def test_mark_gate_passed_works():
    tracker = CACAGateTracker()
    tracker.mark_passed("G1")
    gate = tracker.get_gate("G1")
    assert gate.status == GateStatus.PASSED


def test_expired_gate_detected():
    tracker = CACAGateTracker()
    tracker.mark_passed("G1")
    gate = tracker.get_gate("G1")
    gate.expires_at = datetime.now(UTC) - timedelta(days=1)
    gate.check_expiry()
    assert gate.status == GateStatus.EXPIRED


def test_mark_blocked_works():
    tracker = CACAGateTracker()
    tracker.mark_blocked("G2", "Missing dependency")
    gate = tracker.get_gate("G2")
    assert gate.status == GateStatus.BLOCKED
    assert gate.blocked_by == "Missing dependency"


def test_all_passed_false_initially():
    tracker = CACAGateTracker()
    assert not tracker.all_passed()


def test_all_passed_true_when_all_passed():
    tracker = CACAGateTracker()
    for i in range(1, 17):
        tracker.mark_passed(f"G{i}")
    assert tracker.all_passed()
    assert tracker.passed_count() == 16


def test_validate_all_no_errors():
    tracker = CACAGateTracker()
    valid, errors = tracker.validate_all()
    assert valid
    assert errors == []


# ---------------------------------------------------------------------------
# Aggregate enforcement functions
# ---------------------------------------------------------------------------


def test_enforce_all_returns_results():
    item = create_item()
    results = enforce_all(item)
    assert len(results) > 0
    for result in results:
        assert result.law_id
        assert hasattr(result, "passed")


def test_enforce_evidence_returns_results():
    record = create_evidence()
    results = enforce_evidence(record)
    assert len(results) > 0


def test_enforce_knowledge_returns_results():
    claim = create_knowledge()
    results = enforce_knowledge(claim)
    assert len(results) > 0


# ---------------------------------------------------------------------------
# Audit record
# ---------------------------------------------------------------------------


def test_valid_audit_passes_validation():
    record = create_audit()
    valid, _ = record.validate()
    assert valid


def test_missing_caller_identity_fails_validation():
    record = create_audit(caller_identity="")
    valid, _ = record.validate()
    assert not valid


def test_missing_authorising_interface_fails_validation():
    record = create_audit(authorising_interface="")
    valid, _ = record.validate()
    assert not valid


# ---------------------------------------------------------------------------
# to_dict methods
# ---------------------------------------------------------------------------


def test_acquired_item_to_dict():
    item = create_item()
    d = item.to_dict()
    assert isinstance(d, dict)
    assert "id" in d
    assert "epistemic_status" in d
    assert "owner" in d


def test_evidence_record_to_dict():
    record = create_evidence()
    d = record.to_dict()
    assert isinstance(d, dict)
    assert "id" in d


def test_knowledge_claim_to_dict():
    claim = create_knowledge()
    d = claim.to_dict()
    assert isinstance(d, dict)
    assert "id" in d
    assert "state" in d


# ---------------------------------------------------------------------------
# EnforcementResult
# ---------------------------------------------------------------------------


def test_enforcement_result_to_dict():
    result = EnforcementResult("LAW-001", True, "ok")
    d = result.to_dict()
    assert d == {"law": "LAW-001", "passed": True, "message": "ok", "detail": {}}


def test_enforcement_result_repr():
    result = EnforcementResult("LAW-001", True)
    assert "LAW-001" in repr(result)


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------


def test_acquired_item_with_empty_context():
    item = create_item(context={})
    assert item.context == {}


def test_evidence_record_confidence_zero():
    record = create_evidence(confidence=0.0)
    assert record.confidence == 0.0


def test_evidence_record_confidence_one():
    record = create_evidence(confidence=1.0)
    assert record.confidence == 1.0


def test_evidence_record_confidence_out_of_range_raises():
    with pytest.raises(ValueError):
        create_evidence(confidence=1.1)

    with pytest.raises(ValueError):
        create_evidence(confidence=-0.1)


def test_knowledge_claim_state_history():
    claim = create_knowledge(state="NEWLY_ACQUIRED")
    claim.transition("UNDER_ASSESSMENT", "owner1", "contract-1")
    claim.transition("VERIFIED", "owner1", "contract-1")
    assert len(claim.state_history) == 2
    assert claim.state_history[0].from_state == "NEWLY_ACQUIRED"
    assert claim.state_history[0].to_state == "UNDER_ASSESSMENT"
    assert claim.state_history[1].from_state == "UNDER_ASSESSMENT"
    assert claim.state_history[1].to_state == "VERIFIED"


def test_supersession_state_transition():
    # Valid path to SUPERSEDED per canonical schema:
    # VERIFIED -> ACCEPTED_WITHIN_SCOPE -> DEPRECATED -> SUPERSEDED
    claim = create_knowledge(state="VERIFIED")
    claim.transition("ACCEPTED_WITHIN_SCOPE", "owner1", "contract-1")
    claim.transition("DEPRECATED", "owner1", "contract-1")
    claim.transition("SUPERSEDED", "owner1", "contract-1")
    assert claim.state == "SUPERSEDED"
    assert len(claim.state_history) == 3


def test_disputed_can_return_to_assessment():
    claim = create_knowledge(state="NEWLY_ACQUIRED")
    claim.transition("UNDER_ASSESSMENT", "owner1", "contract-1")
    claim.transition("DISPUTED", "owner1", "contract-1")
    claim.transition("UNDER_ASSESSMENT", "owner1", "contract-1")
    assert claim.state == "UNDER_ASSESSMENT"
    assert len(claim.state_history) == 3


def test_retention_for_knowledge():
    results = enforce_retention("knowledge", MemoryClass.MEM_K, 999)
    assert results[0].passed


def test_enforce_law_024_accountability():
    from ucies.enforce import enforce_law_024_accountability

    record = create_audit()
    results = enforce_law_024_accountability(record)
    assert results[0].passed

    bad_record = create_audit(caller_identity="")
    results = enforce_law_024_accountability(bad_record)
    assert not results[0].passed


def test_enforce_law_031_cross_domain():
    from ucies.enforce import enforce_law_031_no_cross_domain_leakage

    results = enforce_law_031_no_cross_domain_leakage("domain_a", "domain_b", True)
    assert results[0].passed

    results = enforce_law_031_no_cross_domain_leakage("domain_a", "domain_b", False)
    assert not results[0].passed

    results = enforce_law_031_no_cross_domain_leakage("domain_a", "domain_a", False)
    assert results[0].passed


def test_enforce_law_032_cross_domain_contamination():
    from ucies.enforce import enforce_law_032_no_cross_domain_contamination

    results = enforce_law_032_no_cross_domain_contamination("domain_a", "domain_b", True)
    assert results[0].passed

    results = enforce_law_032_no_cross_domain_contamination("domain_a", "domain_b", False)
    assert not results[0].passed


def test_enforce_law_008_acquisition_governance():
    from ucies.enforce import enforce_law_008_acquisition_governance

    item = create_item()
    results = enforce_law_008_acquisition_governance(item)
    assert results[0].passed

    item = create_item(source="")
    results = enforce_law_008_acquisition_governance(item)
    assert not results[0].passed


def test_enforce_law_019_no_false_completeness():
    from ucies.enforce import enforce_law_019_no_false_completeness

    results = enforce_law_019_no_false_completeness("UNKNOWN")
    assert results[0].passed  # structural pass


def test_enforce_law_007_simulation_segregation():
    from ucies.enforce import enforce_law_007_simulation_segregation

    results = enforce_law_007_simulation_segregation("SIMULATED")
    assert results[0].passed  # structural pass


# ---------------------------------------------------------------------------
# Constitutional Halt tests
# ---------------------------------------------------------------------------


def test_constitutional_halt_initial_state():
    from ucies.enforce import ConstitutionalHalt

    halt = ConstitutionalHalt()
    assert halt.is_halted is False
    assert halt.halt_reason == ""
    assert halt.halt_gate == ""
    assert halt.halt_timestamp is None
    assert halt.get_review_log() == []


def test_constitutional_halt_triggers_on_gate_failure():
    from ucies.caca_gates import GateEnforcementResult
    from ucies.enforce import ConstitutionalHalt, ConstitutionalHaltError, EnforcementResult

    halt = ConstitutionalHalt()

    gate_results = {
        "G1": GateEnforcementResult(
            gate_id="G1",
            gate_name="Constitutional alignment",
            passed=False,
            enforcement_results=[EnforcementResult("LAW-001", False, "Owner required")],
            details={"item_id": "test-001"},
        ),
        "G2": GateEnforcementResult(
            gate_id="G2",
            gate_name="Context assimilation",
            passed=True,
            enforcement_results=[EnforcementResult("LAW-017", True, "OK")],
            details={},
        ),
    }

    try:
        halt.check_and_halt(gate_results, "test_operation", "test_caller")
        assert False, "Should have raised ConstitutionalHaltError"
    except ConstitutionalHaltError as e:
        assert e.gate_id == "G1"
        assert "Owner required" in str(e)

    assert halt.is_halted is True
    assert halt.halt_gate == "G1"
    assert halt.halt_reason != ""
    assert halt.halt_timestamp is not None


def test_constitutional_halt_passes_when_all_gates_pass():
    from ucies.caca_gates import GateEnforcementResult
    from ucies.enforce import ConstitutionalHalt, EnforcementResult

    halt = ConstitutionalHalt()

    gate_results = {
        "G1": GateEnforcementResult(
            gate_id="G1",
            gate_name="Constitutional alignment",
            passed=True,
            enforcement_results=[EnforcementResult("LAW-001", True, "OK")],
            details={"item_id": "test-001"},
        ),
        "G2": GateEnforcementResult(
            gate_id="G2",
            gate_name="Context assimilation",
            passed=True,
            enforcement_results=[EnforcementResult("LAW-017", True, "OK")],
            details={},
        ),
    }

    halt.check_and_halt(gate_results, "test_operation", "test_caller")
    assert halt.is_halted is False


def test_constitutional_halt_review_lift_granted():
    from ucies.caca_gates import GateEnforcementResult
    from ucies.enforce import ConstitutionalHalt, ConstitutionalHaltError, EnforcementResult

    halt = ConstitutionalHalt()

    gate_results = {
        "G1": GateEnforcementResult(
            gate_id="G1",
            gate_name="Constitutional alignment",
            passed=False,
            enforcement_results=[EnforcementResult("LAW-001", False, "Owner required")],
            details={"item_id": "test-001"},
        ),
    }

    try:
        halt.check_and_halt(gate_results, "test_operation", "test_caller")
    except ConstitutionalHaltError:
        pass
    assert halt.is_halted is True

    # Request review lift with valid reviewer and justification
    granted = halt.request_review_lift("sovereign_reviewer", "Emergency fix approved")
    assert granted is True
    assert halt.is_halted is False

    log = halt.get_review_log()
    assert len(log) == 2  # halt + lift
    assert log[0]["action"] == "halt"
    assert log[1]["action"] == "review_lift_granted"
    assert log[1]["reviewer"] == "sovereign_reviewer"


def test_constitutional_halt_review_lift_denied():
    from ucies.caca_gates import GateEnforcementResult
    from ucies.enforce import ConstitutionalHalt, ConstitutionalHaltError, EnforcementResult

    halt = ConstitutionalHalt()

    gate_results = {
        "G1": GateEnforcementResult(
            gate_id="G1",
            gate_name="Constitutional alignment",
            passed=False,
            enforcement_results=[EnforcementResult("LAW-001", False, "Owner required")],
            details={"item_id": "test-001"},
        ),
    }

    try:
        halt.check_and_halt(gate_results, "test_operation", "test_caller")
    except ConstitutionalHaltError:
        pass
    assert halt.is_halted is True

    # Request review lift without justification
    granted = halt.request_review_lift("sovereign_reviewer", "")
    assert granted is False
    assert halt.is_halted is True

    log = halt.get_review_log()
    assert len(log) == 2
    assert log[1]["action"] == "review_lift_denied"


def test_constitutional_halt_review_lift_not_needed_when_not_halted():
    from ucies.enforce import ConstitutionalHalt

    halt = ConstitutionalHalt()
    granted = halt.request_review_lift("reviewer", "justification")
    assert granted is True  # Not halted, so lift trivially granted


def test_constitutional_halt_reset():
    from ucies.caca_gates import GateEnforcementResult
    from ucies.enforce import ConstitutionalHalt, ConstitutionalHaltError, EnforcementResult

    halt = ConstitutionalHalt()

    gate_results = {
        "G1": GateEnforcementResult(
            gate_id="G1",
            gate_name="Constitutional alignment",
            passed=False,
            enforcement_results=[EnforcementResult("LAW-001", False, "Owner required")],
            details={"item_id": "test-001"},
        ),
    }

    try:
        halt.check_and_halt(gate_results, "test_operation", "test_caller")
    except ConstitutionalHaltError:
        pass
    assert halt.is_halted is True

    halt.reset()
    assert halt.is_halted is False
    assert halt.halt_reason == ""
    assert halt.halt_gate == ""
    assert halt.halt_timestamp is None
    assert halt.get_review_log() == []


def test_enforce_constitutional_halt_function():
    from ucies.caca_gates import GateEnforcementResult
    from ucies.enforce import (
        ConstitutionalHalt,
        ConstitutionalHaltError,
        EnforcementResult,
        enforce_constitutional_halt,
        set_constitutional_halt,
    )

    halt = ConstitutionalHalt()
    set_constitutional_halt(halt)

    gate_results = {
        "G1": GateEnforcementResult(
            gate_id="G1",
            gate_name="Constitutional alignment",
            passed=False,
            enforcement_results=[EnforcementResult("LAW-001", False, "Owner required")],
            details={"item_id": "test-001"},
        ),
    }

    try:
        enforce_constitutional_halt(gate_results, "test_operation", "test_caller")
        assert False, "Should have raised ConstitutionalHaltError"
    except ConstitutionalHaltError:
        pass

    assert halt.is_halted is True


def test_request_review_lift_function():
    from ucies.caca_gates import GateEnforcementResult
    from ucies.enforce import (
        ConstitutionalHalt,
        ConstitutionalHaltError,
        EnforcementResult,
        request_review_lift,
        set_constitutional_halt,
    )

    halt = ConstitutionalHalt()
    set_constitutional_halt(halt)

    gate_results = {
        "G1": GateEnforcementResult(
            gate_id="G1",
            gate_name="Constitutional alignment",
            passed=False,
            enforcement_results=[EnforcementResult("LAW-001", False, "Owner required")],
            details={"item_id": "test-001"},
        ),
    }

    try:
        halt.check_and_halt(gate_results, "test_operation", "test_caller")
    except ConstitutionalHaltError:
        pass
    assert halt.is_halted is True

    granted = request_review_lift("sovereign_reviewer", "Emergency fix approved")
    assert granted is True
    assert halt.is_halted is False


# ---------------------------------------------------------------------------
# B2 regression: halt_review must not lift the halt on a DENY decision
# ---------------------------------------------------------------------------


def _halted_interface(tmp_path):
    """Build a GovernedInterface backed by a temp store + halted global."""
    from ucies.enforce import ConstitutionalHalt, ConstitutionalHaltError, set_constitutional_halt
    from ucies.interface import GovernedInterface
    from ucies.stores import StoreRegistry

    halt = ConstitutionalHalt()
    set_constitutional_halt(halt)
    registry = StoreRegistry(tmp_path / "data")
    interface = GovernedInterface(registry)
    return interface, halt


def test_halt_review_deny_keeps_halt(tmp_path):
    """A DENY review must never lift the constitutional halt."""
    from ucies.enforce import ConstitutionalHaltError
    from ucies.caca_gates import GateEnforcementResult

    interface, halt = _halted_interface(tmp_path)
    try:
        halt.check_and_halt(
            {
                "G1": GateEnforcementResult(
                    gate_id="G1",
                    gate_name="Constitutional alignment",
                    passed=False,
                    enforcement_results=[EnforcementResult("LAW-001", False, "Owner required")],
                    details={"item_id": "test-001"},
                ),
            },
            "test_operation",
            "test_caller",
        )
    except ConstitutionalHaltError:
        pass
    assert halt.is_halted is True

    result = interface.halt_review("reviewer", "DENY", "not justified", "caller")

    assert result.success is True
    assert result.data["halted"] is True
    assert result.data["lifted"] is False
    assert halt.is_halted is True
    # The review was still audited.
    assert result.audit_id


def test_halt_review_grant_lifts_halt(tmp_path):
    """A GRANT review with justification lifts the halt."""
    from ucies.enforce import ConstitutionalHaltError
    from ucies.caca_gates import GateEnforcementResult

    interface, halt = _halted_interface(tmp_path)
    try:
        halt.check_and_halt(
            {
                "G1": GateEnforcementResult(
                    gate_id="G1",
                    gate_name="Constitutional alignment",
                    passed=False,
                    enforcement_results=[EnforcementResult("LAW-001", False, "Owner required")],
                    details={"item_id": "test-001"},
                ),
            },
            "test_operation",
            "test_caller",
        )
    except ConstitutionalHaltError:
        pass
    assert halt.is_halted is True

    result = interface.halt_review("sovereign_reviewer", "GRANT", "justification", "caller")

    assert result.success is True
    assert result.data["halted"] is False
    assert result.data["lifted"] is True
    assert halt.is_halted is False


def test_halt_review_grant_without_justification_keeps_halt(tmp_path):
    """A GRANT review with an empty justification is refused (still halted)."""
    from ucies.enforce import ConstitutionalHaltError
    from ucies.caca_gates import GateEnforcementResult

    interface, halt = _halted_interface(tmp_path)
    try:
        halt.check_and_halt(
            {
                "G1": GateEnforcementResult(
                    gate_id="G1",
                    gate_name="Constitutional alignment",
                    passed=False,
                    enforcement_results=[EnforcementResult("LAW-001", False, "Owner required")],
                    details={"item_id": "test-001"},
                ),
            },
            "test_operation",
            "test_caller",
        )
    except ConstitutionalHaltError:
        pass

    result = interface.halt_review("reviewer", "GRANT", "", "caller")

    assert result.success is True
    assert result.data["lifted"] is False
    assert halt.is_halted is True


def test_halt_review_invalid_decision_rejected(tmp_path):
    """A decision other than GRANT/DENY is rejected and changes nothing."""
    from ucies.enforce import ConstitutionalHaltError
    from ucies.caca_gates import GateEnforcementResult

    interface, halt = _halted_interface(tmp_path)
    try:
        halt.check_and_halt(
            {
                "G1": GateEnforcementResult(
                    gate_id="G1",
                    gate_name="Constitutional alignment",
                    passed=False,
                    enforcement_results=[EnforcementResult("LAW-001", False, "Owner required")],
                    details={"item_id": "test-001"},
                ),
            },
            "test_operation",
            "test_caller",
        )
    except ConstitutionalHaltError:
        pass

    result = interface.halt_review("reviewer", "MAYBE", "reason", "caller")

    assert result.success is False
    assert halt.is_halted is True
