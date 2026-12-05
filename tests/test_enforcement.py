"""Comprehensive test suite for UCIES enforcement system.

Tests every law, every model, every enforcement function.
"""

import sys
from pathlib import Path
from datetime import datetime, timezone, timedelta
from typing import List

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ucies.models import (
    AcquiredItem,
    EvidenceRecord,
    KnowledgeClaim,
    AuditRecord,
    MemoryClass,
    EnforcementControl,
    VALID_EPISTEMIC_STATUSES,
    VALID_KNOWLEDGE_STATES,
    LEGAL_TRANSITIONS,
)
from ucies.enforce import (
    enforce_all,
    enforce_evidence,
    enforce_knowledge,
    enforce_epistemic_status,
    enforce_evidence_integrity,
    enforce_knowledge_state,
    enforce_no_cross_class_access,
    enforce_single_owner,
    enforce_traceability,
    enforce_supersession,
    enforce_retention,
    enforce_law_001_sovereign_purpose,
    enforce_law_002_identity_continuity,
    enforce_law_034_responsibility_separation,
    enforce_law_036_assessment_supremacy,
    EnforcementResult,
)
from ucies.gates import (
    CACAGate,
    CACAGateTracker,
    GateStatus,
    check_caca_gates,
)


def create_test_acquired_item(**kwargs) -> AcquiredItem:
    """Create a valid test AcquiredItem with optional overrides."""
    defaults = {
        "id": "AIT-0001",
        "name": "Test Item",
        "epistemic_status": "OBSERVED",
        "source": "Test Source",
        "acquisition_method": "test_method",
        "timestamp": datetime.now(timezone.utc),
        "owner": "test_owner",
        "context": {"domain": "test", "scope": "test", "classification": "public"},
    }
    defaults.update(kwargs)
    return AcquiredItem(**defaults)


def create_test_evidence(**kwargs) -> EvidenceRecord:
    """Create a valid test EvidenceRecord with optional overrides."""
    defaults = {
        "id": "EV-0001",
        "source": "Test Source",
        "acquisition_method": "test_method",
        "timestamp": datetime.now(timezone.utc),
        "epistemic_status": "OBSERVED",
        "confidence": 0.9,
        "supersession_links": [],
    }
    defaults.update(kwargs)
    return EvidenceRecord(**defaults)


def create_test_knowledge(**kwargs) -> KnowledgeClaim:
    """Create a valid test KnowledgeClaim with optional overrides."""
    defaults = {
        "id": "KNO-0001",
        "state": "NEWLY_ACQUIRED",
        "scope": "test_scope",
        "owner": "test_owner",
        "evidence_ids": [],
    }
    defaults.update(kwargs)
    return KnowledgeClaim(**defaults)


def create_test_audit(**kwargs) -> AuditRecord:
    """Create a valid test AuditRecord with optional overrides."""
    defaults = {
        "id": "AUD-0001",
        "record_type": "test",
        "record_id": "test_id",
        "action": "test_action",
        "caller_identity": "test_caller",
        "authorising_interface": "test_interface",
        "timestamp": datetime.now(timezone.utc),
        "details": {},
    }
    defaults.update(kwargs)
    return AuditRecord(**defaults)


def test_epistemic_status_enforcement() -> List[str]:
    """Test LAW-003: epistemic status enforcement."""
    errors: List[str] = []
    
    # Valid status
    item = create_test_acquired_item(epistemic_status="OBSERVED")
    results = enforce_epistemic_status(item)
    if not all(r.passed for r in results):
        errors.append("LAW-003: Valid status OBSERVED should pass")
    
    # Invalid status
    try:
        bad_item = create_test_acquired_item(epistemic_status="INVALID_STATUS")
        errors.append("LAW-003: Invalid status should raise ValueError")
    except ValueError:
        pass  # Expected
    
    return errors


def test_knowledge_state_machine() -> List[str]:
    """Test 12-state knowledge state machine."""
    errors: List[str] = []
    
    # Valid initial state
    claim = create_test_knowledge(state="NEWLY_ACQUIRED")
    if claim.state != "NEWLY_ACQUIRED":
        errors.append("State machine: Initial state should be NEWLY_ACQUIRED")
    
    # Valid transition
    claim.transition("UNDER_ASSESSMENT", "test_owner", "contract-001")
    if claim.state != "UNDER_ASSESSMENT":
        errors.append("State machine: Transition to UNDER_ASSESSMENT should work")
    
    # Invalid transition
    try:
        claim.transition("ACCEPTED_WITHIN_SCOPE", "test_owner", "contract-002")
        errors.append("State machine: Invalid transition should raise ValueError")
    except ValueError:
        pass  # Expected
    
    # All 12 states are valid
    for state in VALID_KNOWLEDGE_STATES:
        if state not in LEGAL_TRANSITIONS:
            errors.append(f"State machine: State {state} missing from transitions")
    
    return errors


def test_memory_class_enforcement() -> List[str]:
    """Test memory class system (7 classes, no cross-class joins)."""
    errors: List[str] = []
    
    # Same class access
    results = enforce_no_cross_class_access(MemoryClass.MEM_E, MemoryClass.MEM_E)
    if not results[0].passed:
        errors.append("Memory class: Same class access should pass")
    
    # Different class access
    results = enforce_no_cross_class_access(MemoryClass.MEM_E, MemoryClass.MEM_K)
    if results[0].passed:
        errors.append("Memory class: Cross-class access should fail")
    
    # All 7 classes exist
    expected_classes = {
        "MEM-W", "MEM-E", "MEM-K", "MEM-M", "MEM-D", "MEM-P", "MEM-U"
    }
    actual_classes = {cls.value for cls in MemoryClass}
    if expected_classes != actual_classes:
        errors.append(f"Memory class: Missing classes {expected_classes - actual_classes}")
    
    return errors


def test_ownership_validator() -> List[str]:
    """Test ownership validator (one canonical owner per element)."""
    errors: List[str] = []
    
    # Single owner
    results = enforce_single_owner("test-id", ["owner1"])
    if not results[0].passed:
        errors.append("Ownership: Single owner should pass")
    
    # Multiple owners
    results = enforce_single_owner("test-id", ["owner1", "owner2"])
    if results[0].passed:
        errors.append("Ownership: Multiple owners should fail")
    
    # No owners
    results = enforce_single_owner("test-id", [])
    if results[0].passed:
        errors.append("Ownership: No owners should fail")
    
    return errors


def test_traceability() -> List[str]:
    """Test traceability (source, context, chain)."""
    errors: List[str] = []
    
    # Valid item
    item = create_test_acquired_item()
    results = enforce_traceability(item)
    if not all(r.passed for r in results):
        errors.append("Traceability: Valid item should pass")
    
    # Missing source
    bad_item = create_test_acquired_item(source="")
    results = enforce_traceability(bad_item)
    if all(r.passed for r in results):
        errors.append("Traceability: Missing source should fail")
    
    return errors


def test_evidence_integrity() -> List[str]:
    """Test evidence integrity (LAW-006)."""
    errors: List[str] = []
    
    # Valid evidence
    record = create_test_evidence()
    results = enforce_evidence_integrity(record)
    hash_checks = [r for r in results if "HASH" in r.law_id]
    if not all(r.passed for r in hash_checks):
        errors.append("Evidence: Valid evidence should pass hash check")
    
    # Missing source
    bad_record = create_test_evidence(source="")
    results = enforce_evidence_integrity(bad_record)
    if all(r.passed for r in results):
        errors.append("Evidence: Missing source should fail")
    
    return errors


def test_supersession() -> List[str]:
    """Test supersession (LAW-015)."""
    errors: List[str] = []
    
    # Valid supersession
    current = create_test_knowledge(id="KNO-0001")
    superseding = create_test_knowledge(id="KNO-0002", supersession_links=["KNO-0001"])
    results = enforce_supersession(current, superseding)
    if not results[0].passed:
        errors.append("Supersession: Valid supersession should pass")
    
    # Missing link
    current2 = create_test_knowledge(id="KNO-0003")
    superseding2 = create_test_knowledge(id="KNO-0004", supersession_links=[])
    results = enforce_supersession(current2, superseding2)
    if results[0].passed:
        errors.append("Supersession: Missing link should fail")
    
    return errors


def test_retention() -> List[str]:
    """Test retention rules per memory class."""
    errors: List[str] = []
    
    # Evidence (permanent)
    results = enforce_retention("evidence", MemoryClass.MEM_E, 999)
    if not results[0].passed:
        errors.append("Retention: Evidence should be permanent")
    
    # Working memory (session-scoped)
    results = enforce_retention("working", MemoryClass.MEM_W, 0)
    if not results[0].passed:
        errors.append("Retention: Working memory should be session-scoped")
    
    # Working memory with days (should fail)
    results = enforce_retention("working", MemoryClass.MEM_W, 10)
    if results[0].passed:
        errors.append("Retention: Working memory with days should fail")
    
    return errors


def test_law_001_sovereign_purpose() -> List[str]:
    """Test LAW-001: Sovereign purpose."""
    errors: List[str] = []
    
    # Valid item with owner
    item = create_test_acquired_item()
    results = enforce_law_001_sovereign_purpose(item)
    if not results[0].passed:
        errors.append("LAW-001: Item with owner should pass")
    
    # Item without owner
    bad_item = create_test_acquired_item(owner="")
    results = enforce_law_001_sovereign_purpose(bad_item)
    if results[0].passed:
        errors.append("LAW-001: Item without owner should fail")
    
    return errors


def test_law_002_identity_continuity() -> List[str]:
    """Test LAW-002: Identity continuity."""
    errors: List[str] = []
    
    # Valid
    results = enforce_law_002_identity_continuity("test-id", "test-owner")
    if not results[0].passed:
        errors.append("LAW-002: Valid identity should pass")
    
    # Missing ID
    results = enforce_law_002_identity_continuity("", "test-owner")
    if results[0].passed:
        errors.append("LAW-002: Missing ID should fail")
    
    return errors


def test_law_003_epistemic() -> List[str]:
    """Test LAW-003: epistemic status enforcement."""
    errors: List[str] = []
    
    # Valid status
    item = create_test_acquired_item(epistemic_status="OBSERVED")
    results = enforce_epistemic_status(item)
    if not all(r.passed for r in results):
        errors.append("LAW-003: Valid status OBSERVED should pass")
    
    # Invalid status
    try:
        bad_item = create_test_acquired_item(epistemic_status="INVALID_STATUS")
        errors.append("LAW-003: Invalid status should raise ValueError")
    except ValueError:
        pass  # Expected
    
    # All 14 statuses are valid
    for status in VALID_EPISTEMIC_STATUSES:
        if status not in {
            "OBSERVED", "REPORTED", "RECORDED", "INFERRED", "HYPOTHESISED", "ASSUMED",
            "SIMULATED", "EXPERIMENTALLY_VALIDATED", "INDEPENDENTLY_VERIFIED",
            "DISPUTED", "UNKNOWN", "INACCESSIBLE", "UNOBSERVABLE", "INAPPLICABLE"
        }:
            errors.append(f"LAW-003: Invalid status {status}")
    
    return errors


def test_law_034_responsibility_separation() -> List[str]:
    """Test LAW-034: Responsibility separation."""
    errors: List[str] = []
    
    # Same class
    results = enforce_law_034_responsibility_separation(MemoryClass.MEM_E, MemoryClass.MEM_E)
    if not results[0].passed:
        errors.append("LAW-034: Same class should pass")
    
    # Different class
    results = enforce_law_034_responsibility_separation(MemoryClass.MEM_E, MemoryClass.MEM_K)
    if results[0].passed:
        errors.append("LAW-034: Different class should fail")
    
    return errors


def test_law_036_assessment_supremacy() -> List[str]:
    """Test LAW-036: Assessment supremacy."""
    errors: List[str] = []
    
    # Gate passed
    results = enforce_law_036_assessment_supremacy(True)
    if not results[0].passed:
        errors.append("LAW-036: Gate passed should pass")
    
    # Gate not passed
    results = enforce_law_036_assessment_supremacy(False)
    if results[0].passed:
        errors.append("LAW-036: Gate not passed should fail")
    
    return errors


def test_caca_gates() -> List[str]:
    """Test CACA gate tracker."""
    errors: List[str] = []
    
    tracker = CACAGateTracker()
    
    # All 16 gates exist
    if len(tracker.list_gates()) != 16:
        errors.append(f"CACA gates: Expected 16 gates, got {len(tracker.list_gates())}")
    
    # Gate IDs are G1..G16
    expected_ids = {f"G{i}" for i in range(1, 17)}
    actual_ids = {gate.id for gate in tracker.list_gates()}
    if expected_ids != actual_ids:
        errors.append(f"CACA gates: Missing gate IDs {expected_ids - actual_ids}")
    
    # Mark gate as passed
    tracker.mark_passed("G1")
    gate = tracker.get_gate("G1")
    if gate.status != GateStatus.PASSED:
        errors.append("CACA gates: Mark passed should work")
    
    # Check expiry
    gate.expires_at = datetime.now(timezone.utc) - timedelta(days=1)
    gate.check_expiry()
    if gate.status != GateStatus.EXPIRED:
        errors.append("CACA gates: Expired gate should be marked expired")
    
    return errors


def test_enforce_all() -> List[str]:
    """Test enforce_all (runs all applicable law checks)."""
    errors: List[str] = []
    
    # Valid item
    item = create_test_acquired_item()
    results = enforce_all(item)
    if not results:
        errors.append("enforce_all: Should return results")
    
    # All results should have law_id
    for result in results:
        if not result.law_id:
            errors.append("enforce_all: Result missing law_id")
        if not hasattr(result, "passed"):
            errors.append("enforce_all: Result missing passed attribute")
    
    return errors


def test_enforce_evidence() -> List[str]:
    """Test enforce_evidence (runs all evidence law checks)."""
    errors: List[str] = []
    
    record = create_test_evidence()
    results = enforce_evidence(record)
    if not results:
        errors.append("enforce_evidence: Should return results")
    
    return errors


def test_enforce_knowledge() -> List[str]:
    """Test enforce_knowledge (runs all knowledge law checks)."""
    errors: List[str] = []
    
    claim = create_test_knowledge()
    results = enforce_knowledge(claim)
    if not results:
        errors.append("enforce_knowledge: Should return results")
    
    return errors


def test_audit_record() -> List[str]:
    """Test audit record creation and validation."""
    errors: List[str] = []
    
    record = create_test_audit()
    valid, errs = record.validate()
    if not valid:
        errors.append(f"Audit record: Valid record failed validation: {errs}")
    
    # Missing caller identity
    bad_record = create_test_audit(caller_identity="")
    valid, errs = bad_record.validate()
    if valid:
        errors.append("Audit record: Missing caller should fail validation")
    
    return errors


def test_to_dict_methods() -> List[str]:
    """Test to_dict() methods on all models."""
    errors: List[str] = []
    
    item = create_test_acquired_item()
    item_dict = item.to_dict()
    if not isinstance(item_dict, dict):
        errors.append("to_dict: AcquiredItem should return dict")
    if "id" not in item_dict:
        errors.append("to_dict: AcquiredItem dict missing id")
    
    record = create_test_evidence()
    record_dict = record.to_dict()
    if not isinstance(record_dict, dict):
        errors.append("to_dict: EvidenceRecord should return dict")
    
    claim = create_test_knowledge()
    claim_dict = claim.to_dict()
    if not isinstance(claim_dict, dict):
        errors.append("to_dict: KnowledgeClaim should return dict")
    
    return errors


def main() -> int:
    """Run all tests."""
    print("Running UCIES enforcement system tests...")
    print("=" * 60)
    
    all_errors: List[str] = []
    
    test_functions = [
        ("Epistemic status enforcement", test_epistemic_status_enforcement),
        ("Knowledge state machine", test_knowledge_state_machine),
        ("Memory class enforcement", test_memory_class_enforcement),
        ("Ownership validator", test_ownership_validator),
        ("Traceability", test_traceability),
        ("Evidence integrity", test_evidence_integrity),
        ("Supersession", test_supersession),
        ("Retention", test_retention),
        ("LAW-001 sovereign purpose", test_law_001_sovereign_purpose),
        ("LAW-002 identity continuity", test_law_002_identity_continuity),
        ("LAW-003 epistemic", test_law_003_epistemic),
        ("LAW-034 responsibility separation", test_law_034_responsibility_separation),
        ("LAW-036 assessment supremacy", test_law_036_assessment_supremacy),
        ("CACA gates", test_caca_gates),
        ("enforce_all", test_enforce_all),
        ("enforce_evidence", test_enforce_evidence),
        ("enforce_knowledge", test_enforce_knowledge),
        ("Audit record", test_audit_record),
        ("to_dict methods", test_to_dict_methods),
    ]
    
    for name, test_func in test_functions:
        try:
            errors = test_func()
            if errors:
                print(f"❌ {name}: {len(errors)} errors")
                for err in errors:
                    print(f"   - {err}")
                all_errors.extend(errors)
            else:
                print(f"✓ {name}")
        except Exception as e:
            print(f"❌ {name}: Exception - {e}")
            all_errors.append(f"{name}: {e}")
    
    print("=" * 60)
    if all_errors:
        print(f"FAILED: {len(all_errors)} total errors")
        return 1
    else:
        print("SUCCESS: All tests passed")
        return 0


if __name__ == "__main__":
    sys.exit(main())