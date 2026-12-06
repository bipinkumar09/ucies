"""Tests for currently implemented UCIES pilot models and predicates."""

from copy import deepcopy
from pathlib import Path
import re
import subprocess
from datetime import datetime, timezone, timedelta
from typing import List
from uuid import UUID

import pytest
import scripts.validate_coordination as coordination_validation
from scripts.validate_registries import collect_json_ids, is_namespaced_registry_id
from scripts.validate_coordination import (
    branch_claim_matches,
    code_dependency_artifacts_available,
    changed_files,
    integration_validation_scope,
    validate_aggregate_pr_paths,
    validate_coordination_ledger_transition,
    validate_coordination_transition,
    validate_code_dependencies,
    validate_unique_artifact_ownership,
)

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
    enforce_decision_execution_separation,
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
import ucies.enforce as enforcement_module
from ucies.gates import (
    CACAGate,
    CACAGateTracker,
    GateStatus,
    check_caca_gates,
)


# ---------------------------------------------------------------------------
# Test fixtures
# ---------------------------------------------------------------------------

def create_item(**kwargs) -> AcquiredItem:
    defaults = {
        "id": "AIT-00000000-0000-4000-8000-000000000001",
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


def create_evidence(**kwargs) -> EvidenceRecord:
    defaults = {
        "id": "EV-00000000-0000-4000-8000-000000000001",
        "source": "Test Source",
        "acquisition_method": "test_method",
        "timestamp": datetime.now(timezone.utc),
        "epistemic_status": "OBSERVED",
        "confidence": 0.9,
        "supersession_links": [],
    }
    defaults.update(kwargs)
    return EvidenceRecord(**defaults)


def create_knowledge(**kwargs) -> KnowledgeClaim:
    defaults = {
        "id": "KNO-00000000-0000-4000-8000-000000000001",
        "state": "NEWLY_ACQUIRED",
        "scope": "test_scope",
        "owner": "test_owner",
        "evidence_ids": [],
    }
    defaults.update(kwargs)
    return KnowledgeClaim(**defaults)


def create_audit(**kwargs) -> AuditRecord:
    defaults = {
        "id": "AUD-00000000-0000-4000-8000-000000000001",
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


# ---------------------------------------------------------------------------
# Epistemic status enforcement (LAW-003, LAW-004)
# ---------------------------------------------------------------------------

def test_valid_epistemic_status_passes():
    item = create_item(epistemic_status="OBSERVED")
    results = enforce_epistemic_status(item)
    assert results[0].candidate_passed
    assert results[1].predicate_passed
    assert results[1].law_id == "CONTROL-STATUS-IMMUTABILITY"
    assert not results[1].candidate_passed


def test_invalid_epistemic_status_raises():
    with pytest.raises(ValueError):
        create_item(epistemic_status="INVALID_STATUS")


def test_epistemic_predicate_fails_closed_on_malformed_runtime_value():
    item = create_item()
    object.__setattr__(item, "epistemic_status", [])
    assert not enforce_epistemic_status(item)[0].predicate_passed


def test_model_validation_rejects_whitespace_required_fields():
    assert not create_item(name=" ").validate()[0]
    assert not create_evidence(source=" ").validate()[0]
    assert not create_knowledge(scope=" ").validate()[0]
    assert not create_audit(caller_identity=" ").validate()[0]


def test_knowledge_model_rejects_unhashable_state_values_cleanly():
    with pytest.raises(ValueError, match="state must be"):
        create_knowledge(state=[])
    claim = create_knowledge()
    with pytest.raises(ValueError, match="Invalid state"):
        claim.transition([], "owner", "contract")


def test_acquired_item_is_an_immutable_snapshot():
    context = {"domain": {"name": "Jyotish"}}
    item = create_item(context=context)
    context["domain"]["name"] = "forged source mutation"

    assert item.context["domain"]["name"] == "Jyotish"
    with pytest.raises(TypeError):
        item.context["domain"]["name"] = "forged item mutation"
    with pytest.raises(AttributeError, match="immutable on an acquired-item snapshot"):
        item.epistemic_status = "SIMULATED"
    with pytest.raises(AttributeError, match="immutable on an acquired-item snapshot"):
        item.owner = "forged-owner"

    exported = item.to_dict()
    exported["context"]["domain"]["name"] = "edited export"
    assert item.context["domain"]["name"] == "Jyotish"


def test_all_14_statuses_are_valid():
    expected = {
        "OBSERVED", "REPORTED", "RECORDED", "INFERRED", "HYPOTHESISED", "ASSUMED",
        "SIMULATED", "EXPERIMENTALLY_VALIDATED", "INDEPENDENTLY_VERIFIED",
        "DISPUTED", "UNKNOWN", "INACCESSIBLE", "UNOBSERVABLE", "INAPPLICABLE"
    }
    assert VALID_EPISTEMIC_STATUSES == expected


def test_enforcement_control_is_a_validated_immutable_snapshot():
    control = EnforcementControl(
        id="EC-006", law_id="LAW-006", description="Check evidence provenance",
        enforcement_point="write",
    )
    assert control.validate() == (True, [])
    with pytest.raises(AttributeError):
        control.description = "changed after review"
    with pytest.raises(ValueError, match="description is required"):
        EnforcementControl(id="EC-006", law_id="LAW-006", description="  ")


def test_governance_snapshots_do_not_expose_mutable_instance_dictionaries():
    objects = [
        create_item(), create_evidence(), create_knowledge(), create_audit(),
        EnforcementControl(id="EC-006", law_id="LAW-006", description="Evidence control"),
        EnforcementResult("LAW-003", False),
        CACAGate("G01", "Constitutional alignment"), CACAGateTracker(),
    ]
    for value in objects:
        assert not hasattr(value, "__dict__"), type(value).__name__


# ---------------------------------------------------------------------------
# Knowledge state machine (12-state)
# ---------------------------------------------------------------------------

def test_initial_state_is_newly_acquired():
    claim = create_knowledge(state="NEWLY_ACQUIRED")
    assert claim.state == "NEWLY_ACQUIRED"


def test_new_knowledge_claim_cannot_skip_initial_state_or_import_history():
    with pytest.raises(ValueError, match="must start in NEWLY_ACQUIRED"):
        create_knowledge(state="VERIFIED")
    with pytest.raises(ValueError, match="cannot import unverified state history"):
        KnowledgeClaim(state_history=(object(),))


def test_valid_transition_works():
    claim = create_knowledge(state="NEWLY_ACQUIRED")
    claim.transition("UNDER_ASSESSMENT", "test_owner", "contract-001")
    assert claim.state == "UNDER_ASSESSMENT"


def test_direct_state_assignment_is_rejected():
    claim = create_knowledge()
    with pytest.raises(AttributeError, match="use transition"):
        claim.state = "VERIFIED"


def test_transition_history_cannot_be_replaced_or_mutated():
    claim = create_knowledge()
    with pytest.raises(AttributeError, match="state_history"):
        claim.state_history = ()
    with pytest.raises(AttributeError):
        claim.state_history.append("forged")


def test_knowledge_claim_snapshot_and_lineage_links_are_immutable():
    evidence_ids = ["EV-00000000-0000-4000-8000-000000000001"]
    supersession_links = ["KNO-00000000-0000-4000-8000-000000000002"]
    claim = create_knowledge(evidence_ids=evidence_ids, supersession_links=supersession_links)
    evidence_ids.append("EV-00000000-0000-4000-8000-000000000003")
    supersession_links.clear()

    assert claim.evidence_ids == ("EV-00000000-0000-4000-8000-000000000001",)
    assert claim.supersession_links == ("KNO-00000000-0000-4000-8000-000000000002",)
    with pytest.raises(AttributeError, match="immutable on a claim snapshot"):
        claim.owner = "forged-owner"
    with pytest.raises(AttributeError, match="immutable on a claim snapshot"):
        claim.evidence_ids = ()
    with pytest.raises(AttributeError, match="immutable on a claim snapshot"):
        claim.supersession_links = ()


@pytest.mark.parametrize("field_name", ["evidence_ids", "supersession_links"])
def test_knowledge_claim_rejects_malformed_lineage_links(field_name):
    with pytest.raises(ValueError, match="non-empty IDs"):
        create_knowledge(**{field_name: ["  "]})


@pytest.mark.parametrize(
    "owner,contract_id",
    [("", "contract-001"), ("owner", ""), ("  ", "contract-001")],
)
def test_transition_requires_accountability_context(owner, contract_id):
    claim = create_knowledge()
    with pytest.raises(ValueError):
        claim.transition("UNDER_ASSESSMENT", owner, contract_id)
    assert claim.state == "NEWLY_ACQUIRED"
    assert claim.state_history == ()


def test_invalid_transition_raises():
    claim = create_knowledge(state="NEWLY_ACQUIRED")
    with pytest.raises(ValueError):
        claim.transition("ACCEPTED_WITHIN_SCOPE", "test_owner", "contract-002")


def test_all_12_states_in_transitions():
    for state in VALID_KNOWLEDGE_STATES:
        assert state in LEGAL_TRANSITIONS, f"State {state} missing from transitions"


def test_terminal_states_have_no_outgoing():
    terminals = {"SUPERSEDED", "EXPIRED", "RETRACTED", "WITHDRAWN"}
    for state in terminals:
        assert LEGAL_TRANSITIONS[state] == frozenset(), f"Terminal state {state} should have no outgoing transitions"


# ---------------------------------------------------------------------------
# Memory class system (7 classes)
# ---------------------------------------------------------------------------

def test_same_class_access_passes():
    results = enforce_no_cross_class_access(MemoryClass.MEM_E, MemoryClass.MEM_E)
    assert results[0].predicate_passed
    assert results[0].law_id == "CONTROL-SAME-CLASS-ACCESS"
    assert not results[0].candidate_passed


def test_cross_class_access_fails():
    results = enforce_no_cross_class_access(MemoryClass.MEM_E, MemoryClass.MEM_K)
    assert not results[0].candidate_passed


def test_unregistered_memory_classes_fail_closed():
    results = enforce_no_cross_class_access("unknown", "unknown")
    assert not results[0].predicate_passed
    assert not results[0].candidate_passed


def test_all_7_memory_classes_exist():
    expected = {"MEM-W", "MEM-E", "MEM-K", "MEM-M", "MEM-D", "MEM-P", "MEM-U"}
    actual = {cls.value for cls in MemoryClass}
    assert actual == expected


# ---------------------------------------------------------------------------
# Ownership validator
# ---------------------------------------------------------------------------

def test_single_owner_passes():
    results = enforce_single_owner("test-id", ["owner1"])
    assert results[0].predicate_passed
    assert not results[0].candidate_passed


def test_multiple_owners_fails():
    results = enforce_single_owner("test-id", ["owner1", "owner2"])
    assert not results[0].predicate_passed


def test_no_owners_fails():
    results = enforce_single_owner("test-id", [])
    assert not results[0].predicate_passed


def test_single_owner_rejects_malformed_and_blank_owners():
    assert not enforce_single_owner("test-id", "owner1")[0].predicate_passed
    assert not enforce_single_owner("test-id", ["  "])[0].predicate_passed
    assert not enforce_single_owner("  ", ["owner1"])[0].predicate_passed


# ---------------------------------------------------------------------------
# Traceability
# ---------------------------------------------------------------------------

def test_valid_item_passes_traceability():
    item = create_item()
    results = enforce_traceability(item)
    assert results[0].candidate_passed
    assert results[1].predicate_passed
    assert not results[1].candidate_passed


def test_missing_source_fails_traceability():
    item = create_item(source="")
    results = enforce_traceability(item)
    assert not results[0].candidate_passed
    assert not results[0].predicate_passed
    assert results[1].predicate_passed
    assert not results[1].candidate_passed


def test_traceability_rejects_whitespace_source_and_empty_context():
    item = create_item(source="   ", context={"domain": "", "scope": "", "classification": ""})
    results = enforce_traceability(item)
    assert not results[0].predicate_passed
    assert not results[0].candidate_passed


# ---------------------------------------------------------------------------
# Evidence integrity (LAW-006)
# ---------------------------------------------------------------------------

def test_valid_evidence_passes_hash_check():
    record = create_evidence()
    results = enforce_evidence_integrity(record)
    hash_checks = [r for r in results if "HASH" in r.law_id]
    assert all(r.candidate_passed for r in hash_checks)


def test_missing_source_fails():
    record = create_evidence(source="")
    results = enforce_evidence_integrity(record)
    assert not all(r.candidate_passed for r in results)


# ---------------------------------------------------------------------------
# Supersession (LAW-015)
# ---------------------------------------------------------------------------

def test_valid_supersession_passes():
    current = create_knowledge(id="KNO-00000000-0000-4000-8000-000000000001")
    superseding = create_knowledge(id="KNO-00000000-0000-4000-8000-000000000002", supersession_links=["KNO-00000000-0000-4000-8000-000000000001"])
    results = enforce_supersession(current, superseding)
    assert results[0].predicate_passed
    assert results[0].law_id == "CONTROL-SUPERSESSION-LINK"
    assert not results[0].candidate_passed


def test_missing_supersession_link_fails():
    current = create_knowledge(id="KNO-00000000-0000-4000-8000-000000000003")
    superseding = create_knowledge(id="KNO-00000000-0000-4000-8000-000000000004", supersession_links=[])
    results = enforce_supersession(current, superseding)
    assert not results[0].candidate_passed


def test_supersession_requires_link_to_exact_prior_claim():
    current = create_knowledge(id="KNO-00000000-0000-4000-8000-000000000005")
    superseding = create_knowledge(id="KNO-00000000-0000-4000-8000-000000000006", supersession_links=["KNO-00000000-0000-4000-8000-000000000099"])
    results = enforce_supersession(current, superseding)
    assert not results[0].candidate_passed


# ---------------------------------------------------------------------------
# Retention (plan/11)
# ---------------------------------------------------------------------------

def test_evidence_is_permanent():
    results = enforce_retention("evidence", MemoryClass.MEM_E, -1)
    assert results[0].candidate_passed


def test_finite_retention_does_not_satisfy_permanent_memory_policy():
    results = enforce_retention("evidence", MemoryClass.MEM_E, 999)
    assert not results[0].predicate_passed
    assert not results[0].candidate_passed


def test_working_memory_is_session_scoped():
    results = enforce_retention("working", MemoryClass.MEM_W, 0)
    assert results[0].candidate_passed


def test_working_memory_with_days_fails():
    results = enforce_retention("working", MemoryClass.MEM_W, 10)
    assert not results[0].candidate_passed


def test_working_memory_cannot_be_marked_permanent():
    results = enforce_retention("working", MemoryClass.MEM_W, -1)
    assert not results[0].candidate_passed


@pytest.mark.parametrize("memory_class,retention_days", [
    ("MEM-E", -1), (MemoryClass.MEM_E, True), (MemoryClass.MEM_E, -2),
])
def test_malformed_retention_inputs_fail_closed(memory_class, retention_days):
    results = enforce_retention("evidence", memory_class, retention_days)
    assert not results[0].predicate_passed
    assert not results[0].candidate_passed


@pytest.mark.parametrize("authorization", [False, "false", 1, None])
def test_execution_requires_boolean_true_authorization(authorization):
    result = enforce_decision_execution_separation("execute", authorization)[0]
    assert not result.predicate_passed
    assert not result.candidate_passed


def test_execution_passes_local_predicate_only_with_boolean_true():
    result = enforce_decision_execution_separation("execute", True)[0]
    assert result.law_id == "CONTROL-DECISION-EXECUTION"
    assert result.predicate_passed
    assert not result.candidate_passed
    assert not result.passed


# ---------------------------------------------------------------------------
# LAW-001: Sovereign purpose
# ---------------------------------------------------------------------------

def test_law_001_with_owner_passes():
    item = create_item()
    results = enforce_law_001_sovereign_purpose(item)
    assert results[0].predicate_passed
    assert not results[0].candidate_passed


def test_law_001_without_owner_fails():
    item = create_item(owner="")
    results = enforce_law_001_sovereign_purpose(item)
    assert not results[0].predicate_passed


def test_law_001_rejects_whitespace_owner():
    assert not enforce_law_001_sovereign_purpose(create_item(owner="  "))[0].predicate_passed


# ---------------------------------------------------------------------------
# LAW-002: Identity continuity
# ---------------------------------------------------------------------------

def test_law_002_valid_identity_passes():
    results = enforce_law_002_identity_continuity("test-id", "test-owner")
    assert results[0].predicate_passed
    assert not results[0].candidate_passed


def test_law_002_missing_id_fails():
    results = enforce_law_002_identity_continuity("", "test-owner")
    assert not results[0].predicate_passed


def test_law_002_missing_owner_fails():
    results = enforce_law_002_identity_continuity("test-id", "")
    assert not results[0].predicate_passed


# ---------------------------------------------------------------------------
# LAW-034: Responsibility separation
# ---------------------------------------------------------------------------

def test_law_034_same_class_passes():
    results = enforce_law_034_responsibility_separation(MemoryClass.MEM_E, MemoryClass.MEM_E)
    assert results[0].predicate_passed
    assert not results[0].candidate_passed


def test_law_034_different_class_fails():
    results = enforce_law_034_responsibility_separation(MemoryClass.MEM_E, MemoryClass.MEM_K)
    assert not results[0].candidate_passed


# ---------------------------------------------------------------------------
# LAW-036: Assessment supremacy
# ---------------------------------------------------------------------------

def test_law_036_gate_passed_passes():
    gate = CACAGate("G01", "Constitutional alignment")
    gate.mark_passed(evidence_refs=["EVIDENCE-001"], assessed_by="assessor",
                     independent_reviewer_id="reviewer")
    results = enforce_law_036_assessment_supremacy(gate)
    assert not results[0].predicate_passed
    assert not results[0].candidate_passed
    assert "unauthenticated" in results[0].message


def test_law_036_gate_not_passed_fails():
    gate = CACAGate("G01", "Constitutional alignment")
    results = enforce_law_036_assessment_supremacy(gate)
    assert not results[0].candidate_passed


# ---------------------------------------------------------------------------
# CACA gates
# ---------------------------------------------------------------------------

def test_16_gates_exist():
    tracker = CACAGateTracker()
    assert len(tracker.list_gates()) == 16


def test_gate_ids_are_g1_to_g16():
    tracker = CACAGateTracker()
    expected = {f"G{i:02}" for i in range(1, 17)}
    actual = {gate.id for gate in tracker.list_gates()}
    assert actual == expected


def test_gate_names_match_canonical_assessment_registry():
    tracker = CACAGateTracker()
    expected = [
        "Constitutional alignment", "Context assimilation",
        "Ontology and semantic consistency", "Requirement completeness",
        "Canonical ownership", "Duplicate detection",
        "Responsibility and overlap resolution", "Dependency completeness",
        "Interface and integration completeness", "Data and knowledge integrity",
        "Lifecycle and state completeness", "Security and privacy",
        "Safety, rights and legal constraints", "Validation and reproducibility",
        "Operational and recovery readiness", "Registration, traceability and approval",
    ]
    assert [gate.name for gate in tracker.list_gates()] == expected


def test_gate_constructor_rejects_noncanonical_id_and_name():
    with pytest.raises(ValueError, match="Unknown gate ID"):
        CACAGate("G17", "Extra gate")
    with pytest.raises(ValueError, match="canonical registry"):
        CACAGate("G01", "Not the canonical name")


def test_gate_definitions_match_registry_file():
    registry = Path("registry/gates.yaml").read_text(encoding="utf-8")
    rows = []
    for line in registry.splitlines():
        match = re.search(r"id: (G\d{2}), name: (.*?), status:", line)
        if match:
            rows.append((match.group(1), match.group(2)))
    tracker = CACAGateTracker()
    assert rows == [(gate.id, gate.name) for gate in tracker.list_gates()]


def test_mark_gate_passed_works():
    tracker = CACAGateTracker()
    tracker.mark_passed("G01", evidence_refs=["REPORT-001"], assessed_by="assessor",
                        independent_reviewer_id="reviewer")
    gate = tracker.get_gate("G01")
    assert gate.status == GateStatus.PASSED
    assert gate.evidence_refs == ("REPORT-001",)


def test_gate_state_cannot_be_rewritten_after_passing():
    gate = CACAGate("G01", "Constitutional alignment")
    gate.mark_passed(evidence_refs=["REPORT-001"], assessed_by="assessor",
                     independent_reviewer_id="reviewer")
    with pytest.raises(AttributeError, match="gate-controlled"):
        gate.evidence_refs = ()
    with pytest.raises(AttributeError, match="gate-controlled"):
        gate.status = GateStatus.BLOCKED
    with pytest.raises(ValueError, match="moved back to IN_PROGRESS"):
        gate.mark_passed(evidence_refs=["REPORT-002"], assessed_by="assessor",
                         independent_reviewer_id="reviewer")
    assert gate.is_valid()


def test_reopening_a_gate_clears_stale_pass_evidence():
    gate = CACAGate("G01", "Constitutional alignment")
    gate.mark_passed(evidence_refs=["REPORT-001"], assessed_by="assessor",
                     independent_reviewer_id="reviewer")
    gate.mark_in_progress()
    assert gate.status == GateStatus.IN_PROGRESS
    assert gate.passed_at is None
    assert gate.evidence_refs == ()
    assert gate.assessed_by is None
    assert gate.independent_reviewer_id is None


def test_gate_evidence_and_tracker_collection_are_read_only():
    tracker = CACAGateTracker()
    gate = tracker.get_gate("G01")
    assert gate is not None
    with pytest.raises(TypeError):
        tracker.gates["G01"] = CACAGate("G01", "Constitutional alignment")
    gate.mark_passed(evidence_refs=[" REPORT-001 "], assessed_by=" assessor ",
                     independent_reviewer_id=" reviewer ")
    assert gate.evidence_refs == ("REPORT-001",)
    assert gate.assessed_by == "assessor"
    assert gate.independent_reviewer_id == "reviewer"
    assert gate.to_dict()["evidence_refs"] == ["REPORT-001"]


def test_gate_rejects_blank_evidence_and_whitespace_identity_collision():
    gate = CACAGate("G01", "Constitutional alignment")
    with pytest.raises(ValueError, match="evidence references"):
        gate.mark_passed(evidence_refs=["  "], assessed_by="assessor",
                         independent_reviewer_id="reviewer")
    with pytest.raises(ValueError, match="must be separate"):
        gate.mark_passed(evidence_refs=["REPORT-001"], assessed_by="assessor ",
                         independent_reviewer_id=" assessor")


def test_gate_rejects_falsey_malformed_assessment_timestamp():
    gate = CACAGate("G01", "Constitutional alignment")
    with pytest.raises(ValueError, match="passed_at must be timezone-aware"):
        gate.mark_passed(evidence_refs=["REPORT-001"], assessed_by="assessor",
                         independent_reviewer_id="reviewer", passed_at="")
    assert gate.status == GateStatus.NOT_STARTED


def test_gate_rejects_future_assessment_timestamp():
    gate = CACAGate("G01", "Constitutional alignment")
    with pytest.raises(ValueError, match="cannot be in the future"):
        gate.mark_passed(
            evidence_refs=["REPORT-001"], assessed_by="assessor",
            independent_reviewer_id="reviewer",
            passed_at=datetime.now(timezone.utc) + timedelta(days=1),
        )


def test_directly_constructed_passed_gate_rejects_future_assessment():
    with pytest.raises(ValueError, match="cannot be in the future"):
        CACAGate(
            "G01", "Constitutional alignment", status=GateStatus.PASSED,
            passed_at=datetime.now(timezone.utc) + timedelta(days=1),
            evidence_refs=["REPORT-001"], assessed_by="assessor",
            independent_reviewer_id="reviewer",
        )


def test_gate_pass_requires_separate_assessor_and_reviewer():
    gate = CACAGate("G01", "Constitutional alignment")
    with pytest.raises(ValueError, match="evidence references"):
        gate.mark_passed(evidence_refs=[], assessed_by="assessor",
                         independent_reviewer_id="reviewer")
    with pytest.raises(ValueError, match="must be separate"):
        gate.mark_passed(evidence_refs=["REPORT-001"], assessed_by="same-person",
                         independent_reviewer_id="same-person")


def test_expired_gate_detected():
    tracker = CACAGateTracker()
    passed_at = datetime.now(timezone.utc) - timedelta(days=2)
    tracker.mark_passed("G01", evidence_refs=["REPORT-001"], assessed_by="assessor",
                        independent_reviewer_id="reviewer", passed_at=passed_at,
                        expires_at=passed_at + timedelta(days=1))
    gate = tracker.get_gate("G01")
    gate.check_expiry()
    assert gate.status == GateStatus.EXPIRED


def test_mark_blocked_works():
    tracker = CACAGateTracker()
    tracker.mark_blocked("G02", "Missing dependency")
    gate = tracker.get_gate("G02")
    assert gate.status == GateStatus.BLOCKED
    assert gate.blocked_by == "Missing dependency"


def test_all_passed_false_initially():
    tracker = CACAGateTracker()
    assert not tracker.all_passed()


def test_all_passed_true_when_all_passed():
    tracker = CACAGateTracker()
    for i in range(1, 17):
        tracker.mark_passed(f"G{i:02}", evidence_refs=[f"REPORT-{i:03}"],
                            assessed_by=f"assessor-{i}",
                            independent_reviewer_id=f"reviewer-{i}")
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


def test_audit_record_and_nested_details_are_immutable_copies():
    source_details = {"nested": {"items": ["original"]}}
    record = create_audit(details=source_details)
    source_details["nested"]["items"].append("mutated source")

    assert record.to_dict()["details"] == {"nested": {"items": ["original"]}}
    with pytest.raises((AttributeError, TypeError)):
        record.action = "rewritten"
    with pytest.raises(TypeError):
        record.details["nested"]["new"] = "value"
    with pytest.raises(AttributeError):
        record.details["nested"]["items"].append("forged")

    detached = record.to_dict()
    detached["details"]["nested"]["items"].append("caller mutation")
    assert record.to_dict()["details"] == {"nested": {"items": ["original"]}}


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
    assert d == {
        "law": "LAW-001",
        "passed": False,
        "predicate_passed": True,
        "candidate_passed": False,
        "registry_status": "principle_only",
        "implementation_status": "not_implemented",
        "registry_adoption_status": "partially-specified; adoption-pending",
        "message": "ok",
        "detail": {},
    }


@pytest.mark.parametrize(
    "law_id,predicate,message,implementation_status",
    [
        ("LAW-003", "false", "bad predicate", None),
        ("LAW-003", True, "ok", []),
        (" LAW-003", True, "ok", None),
        ("LAW-003", True, 7, None),
    ],
)
def test_enforcement_result_rejects_malformed_status_inputs(
    law_id, predicate, message, implementation_status
):
    with pytest.raises(ValueError):
        EnforcementResult(
            law_id, predicate, message, implementation_status=implementation_status
        )


@pytest.mark.parametrize(
    "law_id,implementation_status",
    [("LAW-035", "partial"), ("LAW-003", "verified"), ("LAW-006", "verified")],
)
def test_enforcement_result_cannot_promote_registered_implementation_status(
    law_id, implementation_status
):
    with pytest.raises(ValueError, match="cannot exceed the registered baseline"):
        EnforcementResult(law_id, True, implementation_status=implementation_status)


def test_enforcement_result_and_nested_detail_cannot_be_tampered_with():
    result = EnforcementResult(
        "LAW-003", True, detail={"decision": {"reasons": ["missing durable store"]}}
    )
    with pytest.raises(AttributeError):
        result.passed = True
    with pytest.raises(TypeError):
        result.detail["decision"]["reasons"][0] = "forged pass"

    exported = result.to_dict()
    exported["detail"]["decision"]["reasons"][0] = "edited export"
    assert result.detail["decision"]["reasons"] == ("missing durable store",)
    assert result.passed is False


def test_candidate_law_predicate_does_not_claim_effective_compliance():
    draft = EnforcementResult("LAW-003", True, "candidate predicate matched")
    principle = EnforcementResult("LAW-022", True, "candidate predicate matched")
    unknown = EnforcementResult("LAW-999", True, "unregistered law")

    assert draft.predicate_passed is True
    assert draft.candidate_passed is True
    assert draft.passed is False
    assert draft.registry_status == "defined"
    assert principle.predicate_passed is True
    assert principle.candidate_passed is False
    assert principle.passed is False
    assert principle.registry_status == "principle_only"
    assert principle.implementation_status == "not_implemented"
    assert unknown.candidate_passed is False
    assert unknown.passed is False
    assert unknown.registry_status == "not_a_registry_law"
    assert unknown.implementation_status == "not_implemented"


def test_only_explicit_internal_controls_can_have_internal_candidate_status():
    hash_control = EnforcementResult("LAW-006-HASH", True)
    assert hash_control.candidate_passed is True
    assert hash_control.passed is False
    with pytest.raises(ValueError, match="cannot be promoted"):
        EnforcementResult("LAW-999", True, implementation_status="verified")


def test_no_current_law_can_report_an_operative_pass():
    for law_id in enforcement_module._LAW_REGISTRY_STATUS:
        result = EnforcementResult(law_id, True)
        assert result.passed is False, law_id
        assert result.implementation_status != "verified", law_id


def test_runtime_law_and_implementation_snapshots_are_read_only():
    with pytest.raises(TypeError):
        enforcement_module._LAW_REGISTRY_STATUS["LAW-003"] = "adopted"
    with pytest.raises(TypeError):
        enforcement_module._LAW_IMPLEMENTATION_STATUS["LAW-003"] = "verified"
    for law_id in enforcement_module._LAW_REGISTRY_STATUS:
        assert EnforcementResult(law_id, True).passed is False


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


def test_generated_ids_are_not_shared_process_counters():
    first = AcquiredItem(epistemic_status="UNKNOWN").id
    second = AcquiredItem(epistemic_status="UNKNOWN").id
    assert first.startswith("AIT-")
    assert second.startswith("AIT-")
    assert first != second


@pytest.mark.parametrize("factory,prefix", [
    (lambda provider: AcquiredItem(epistemic_status="UNKNOWN", id_provider=provider), "AIT"),
    (lambda provider: EvidenceRecord(epistemic_status="UNKNOWN", id_provider=provider), "EV"),
    (lambda provider: KnowledgeClaim(id_provider=provider), "KNO"),
    (lambda provider: AuditRecord(id_provider=provider), "AUD"),
])
def test_record_types_accept_a_namespaced_id_provider(factory, prefix):
    calls = []

    def provider(requested_prefix):
        calls.append(requested_prefix)
        return f"{requested_prefix}-00000000-0000-4000-8000-000000000001"

    record = factory(provider)
    assert calls == [prefix]
    assert record.id == f"{prefix}-00000000-0000-4000-8000-000000000001"
    assert "id_provider" not in record.to_dict()


def test_id_provider_output_is_validated_and_explicit_ids_bypass_provider():
    with pytest.raises(ValueError, match="canonical UUIDv4"):
        AcquiredItem(epistemic_status="UNKNOWN", id_provider=lambda prefix: f"{prefix}-invalid")

    record = AcquiredItem(
        id="AIT-00000000-0000-4000-8000-000000000002",
        epistemic_status="UNKNOWN",
        id_provider=lambda _prefix: pytest.fail("provider must not replace an explicit identity"),
    )
    assert record.id.endswith("0002")


@pytest.mark.parametrize("factory", [
    lambda: AcquiredItem(id="AIT-0001", epistemic_status="UNKNOWN"),
    lambda: EvidenceRecord(id="EV-0001", epistemic_status="UNKNOWN"),
    lambda: KnowledgeClaim(id="KNO-0001"),
    lambda: AuditRecord(id="AUD-0001"),
])
def test_imported_non_uuidv4_record_ids_are_rejected(factory):
    with pytest.raises(ValueError, match="canonical UUIDv4"):
        factory()


@pytest.mark.parametrize("bad_id", [None, 0, "", "  "])
@pytest.mark.parametrize("factory", [
    lambda value: AcquiredItem(id=value, epistemic_status="UNKNOWN"),
    lambda value: EvidenceRecord(id=value, epistemic_status="UNKNOWN"),
    lambda value: KnowledgeClaim(id=value),
    lambda value: AuditRecord(id=value),
])
def test_explicit_malformed_record_ids_are_not_replaced(factory, bad_id):
    with pytest.raises(ValueError, match="id must"):
        factory(bad_id)


def _coordination_test_item():
    return {
        "id": "WI-TEST-001",
        "status": "in_review",
        "scope": ["REQ-001"],
        "primary_agent": "agent-1",
        "branch": "codex/test-001",
        "depends_on": [],
        "owned_paths": ["src/example.py"],
        "acceptance": ["implementation is complete"],
        "artifact_ids": ["ART-001"],
        "required_review_scopes": ["architecture"],
        "open_blockers": ["independent review pending"],
        "acceptance_results": [],
        "review_dispositions": [],
    }


def _coordination_test_evidence():
    return [{"id": "EVID-001", "status": "verified", "source": "review-report-ref"}]


def test_code_dependencies_reference_exact_owned_interface_artifacts():
    consumer = {"id": "WI-CONSUMER", "code_dependencies": [{
        "work_item_id": "WI-SOURCE", "artifact_ids": ["ART-SOURCE"],
    }]}
    source = {"id": "WI-SOURCE", "artifact_ids": ["ART-SOURCE"]}
    artifacts = [{"id": "ART-SOURCE", "path": "src/interface.py"}]

    assert validate_code_dependencies(consumer, [consumer, source], artifacts) == []
    assert code_dependency_artifacts_available(
        consumer, [consumer, source], artifacts, lambda path: b"interface" if path == "src/interface.py" else None,
    ) == []


def test_code_dependencies_reject_missing_sources_and_wrong_artifact_owner():
    consumer = {"id": "WI-CONSUMER", "code_dependencies": [{
        "work_item_id": "WI-MISSING", "artifact_ids": ["ART-SOURCE", "ART-UNKNOWN"],
    }]}
    source = {"id": "WI-SOURCE", "artifact_ids": ["ART-SOURCE"]}
    artifacts = [{"id": "ART-SOURCE", "path": "src/interface.py"}]

    errors = validate_code_dependencies(consumer, [consumer, source], artifacts)

    assert any("missing work item WI-MISSING" in error for error in errors)
    assert any("missing artifact ART-UNKNOWN" in error for error in errors)

    consumer["code_dependencies"][0]["work_item_id"] = "WI-SOURCE"
    errors = validate_code_dependencies(consumer, [consumer, source], artifacts)
    assert any("ART-UNKNOWN" in error for error in errors)

    consumer["code_dependencies"][0]["artifact_ids"] = ["ART-OTHER"]
    artifacts.append({"id": "ART-OTHER", "path": "src/other.py"})
    errors = validate_code_dependencies(consumer, [consumer, source], artifacts)
    assert any("not owned by WI-SOURCE" in error for error in errors)


def test_code_dependency_must_exist_in_the_pinned_base_tree():
    consumer = {"id": "WI-CONSUMER", "code_dependencies": [{
        "work_item_id": "WI-SOURCE", "artifact_ids": ["ART-SOURCE"],
    }]}
    source = {"id": "WI-SOURCE", "artifact_ids": ["ART-SOURCE"]}
    artifacts = [{"id": "ART-SOURCE", "path": "src/interface.py"}]

    errors = code_dependency_artifacts_available(
        consumer, [consumer, source], artifacts, lambda _path: None,
    )

    assert errors == [
        "work item WI-CONSUMER code dependency artifact ART-SOURCE is unavailable at pinned base: src/interface.py"
    ]


def test_coordination_update_preserves_registered_claim():
    base = _coordination_test_item()
    head = deepcopy(base)
    head["status"] = "in_progress"
    assert validate_coordination_transition(base, head, [], []) == []


def test_coordination_update_cannot_weaken_immutable_claim_fields():
    base = _coordination_test_item()
    for field, weakened in (
        ("scope", []),
        ("acceptance", []),
        ("artifact_ids", []),
        ("required_review_scopes", []),
        ("owned_paths", []),
    ):
        head = deepcopy(base)
        head[field] = weakened
        errors = validate_coordination_transition(base, head, [], [])
        assert errors, field


def test_coordination_update_cannot_remove_blocker_without_existing_evidence():
    base = _coordination_test_item()
    head = deepcopy(base)
    head["open_blockers"] = []
    assert any("cannot resolve blocker until authenticated evidence verification" in error
               for error in validate_coordination_transition(base, head, [], []))

    evidence = _coordination_test_evidence()
    head["blocker_dispositions"] = [{
        "blocker": base["open_blockers"][0],
        "result": "resolved",
        "evidence_ref": "EVID-001",
    }]
    errors = validate_coordination_transition(base, head, evidence, evidence)
    assert any("cannot resolve blocker until authenticated evidence verification" in error for error in errors)


def test_coordination_update_cannot_rewrite_existing_evidence():
    base = _coordination_test_item()
    head = deepcopy(base)
    original = _coordination_test_evidence()
    changed = [{"id": "EVID-001", "status": "verified", "source": "rewritten"}]
    assert any("changed or removed existing evidence" in error
               for error in validate_coordination_transition(base, head, original, changed))


def test_terminal_transition_cannot_use_evidence_added_in_same_update():
    base = _coordination_test_item()
    head = deepcopy(base)
    head["status"] = "accepted"
    head["open_blockers"] = []
    head["acceptance_results"] = [{
        "criterion": "implementation is complete",
        "result": "pass",
        "evidence_ref": "EVID-001",
    }]
    newly_added = _coordination_test_evidence()
    errors = validate_coordination_transition(base, head, [], newly_added)
    assert any("pre-existing verified acceptance evidence" in error for error in errors)


def test_terminal_transition_stays_blocked_without_authenticated_evidence_verifier():
    base = _coordination_test_item()
    head = deepcopy(base)
    head["status"] = "accepted"
    head["open_blockers"] = []
    head["acceptance_results"] = [{
        "criterion": "implementation is complete",
        "result": "pass",
        "evidence_ref": "EVID-001",
    }]
    head["review_dispositions"] = [{
        "scope": "architecture",
        "status": "approved",
        "independent": True,
        "author_conflict": False,
        "reviewer_id": "reviewer-1",
        "evidence_ref": "EVID-001",
    }]
    head["blocker_dispositions"] = [{
        "blocker": base["open_blockers"][0],
        "result": "resolved",
        "evidence_ref": "EVID-001",
    }]
    evidence = _coordination_test_evidence()
    errors = validate_coordination_transition(base, head, evidence, evidence)
    assert any("authenticated evidence verification is implemented" in error for error in errors)


def test_live_item_cannot_record_self_attested_approved_review():
    base = _coordination_test_item()
    head = deepcopy(base)
    head["review_dispositions"] = [{
        "scope": "architecture",
        "status": "approved",
        "independent": True,
        "author_conflict": False,
        "reviewer_id": "made-up-reviewer",
    }]

    errors = validate_coordination_transition(base, head, [], [])
    assert any("cannot be marked approved before authenticated reviewer verification" in error for error in errors)


def test_live_claim_cannot_release_lease_as_blocked_without_handoff_verifier():
    base = _coordination_test_item()
    head = deepcopy(base)
    head["status"] = "blocked"

    errors = validate_coordination_transition(base, head, [], [])
    assert any("lease cannot be released until authenticated handoff verification" in error for error in errors)


def test_coordination_update_cannot_release_an_unrelated_work_item_lease():
    selected = _coordination_test_item()
    unrelated = _coordination_test_item()
    unrelated["id"] = "WI-TEST-002"
    unrelated["branch"] = "codex/test-002"
    base = {"schema_version": 1, "requirements": [], "work_items": [selected, unrelated], "evidence": []}
    head = deepcopy(base)
    head["work_items"][0]["status"] = "in_progress"
    head["work_items"][1]["status"] = "blocked"

    errors = validate_coordination_ledger_transition(base, head, selected["id"])
    assert any("changed unrelated work item WI-TEST-002" in error for error in errors)


def test_coordination_update_cannot_mutate_unrelated_ledger_sections():
    selected = _coordination_test_item()
    base = {"schema_version": 1, "requirements": [{"id": "REQ-001"}], "work_items": [selected], "evidence": []}
    head = deepcopy(base)
    head["work_items"][0]["status"] = "in_progress"
    head["requirements"][0]["id"] = "REQ-ALTERED"

    errors = validate_coordination_ledger_transition(base, head, selected["id"])
    assert any("changed unrelated ledger field requirements" in error for error in errors)


def test_aggregate_integration_paths_map_to_exactly_one_registered_lease_and_artifact():
    work_items = [
        {
            "id": "WI-INTEGRATION-001",
            "status": "in_review",
            "owned_paths": ["docs/root.md"],
            "artifact_ids": ["ART-ROOT"],
        },
        {
            "id": "WI-CHILD-001",
            "status": "claimed",
            "owned_paths": ["src/child.py"],
            "artifact_ids": ["ART-CHILD"],
        },
    ]
    artifacts = [
        {"id": "ART-ROOT", "path": "docs/root.md"},
        {"id": "ART-CHILD", "path": "src/child.py"},
    ]

    assert validate_aggregate_pr_paths(["docs/root.md", "src/child.py"], work_items, artifacts) == []


def test_aggregate_integration_rejects_unleased_unindexed_and_duplicate_ownership():
    work_items = [
        {"id": "WI-ONE", "status": "in_review", "owned_paths": ["src/child.py"], "artifact_ids": ["ART-ONE"]},
        {"id": "WI-TWO", "status": "claimed", "owned_paths": ["src/child.py"], "artifact_ids": ["ART-TWO"]},
    ]
    artifacts = [{"id": "ART-ONE", "path": "src/child.py"}]

    errors = validate_aggregate_pr_paths(["src/child.py", "missing.py"], work_items, artifacts)

    assert any("exactly one active lease; found 2" in error for error in errors)
    assert any("missing from the artifact ledger" in error for error in errors)


def test_aggregate_integration_requires_artifact_to_be_declared_by_its_lease_owner():
    work_items = [
        {"id": "WI-ONE", "status": "claimed", "owned_paths": ["src/child.py"], "artifact_ids": []},
    ]
    artifacts = [{"id": "ART-CHILD", "path": "src/child.py"}]

    errors = validate_aggregate_pr_paths(["src/child.py"], work_items, artifacts)

    assert any("not declared by its lease owner WI-ONE" in error for error in errors)


def test_integration_mode_requires_base_registration_and_immutable_ledger():
    base_item = {"id": "WI-INTEGRATION-001", "integration_branch": True}
    base = {"work_items": [base_item], "artifacts": []}

    registered, trusted_data, errors = integration_validation_scope(base_item, base, base)
    assert registered is True
    assert trusted_data is base
    assert errors == []

    forged = {"id": "WI-INTEGRATION-001", "integration_branch": True}
    registered, _, errors = integration_validation_scope(forged, {"work_items": [forged]}, None)
    assert registered is True  # Bootstrap mode is untrusted until the bootstrap PR merges.
    assert errors == []

    new_flag = {"id": "WI-INTEGRATION-001", "integration_branch": True}
    registered, _, errors = integration_validation_scope(new_flag, {"work_items": [new_flag]}, {"work_items": [{"id": "WI-INTEGRATION-001"}]})
    assert registered is False
    assert any("must already exist on the PR base" in error for error in errors)

    changed_ledger = {"work_items": [base_item], "artifacts": [{"id": "ART-NEW"}]}
    registered, _, errors = integration_validation_scope(base_item, changed_ledger, base)
    assert registered is True
    assert any("cannot add or change coordination claims" in error for error in errors)


def test_changed_files_includes_both_sides_of_a_rename(tmp_path, monkeypatch):
    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True, text=True)

    git("init", "-q")
    git("config", "user.name", "Test")
    git("config", "user.email", "test@example.invalid")
    (tmp_path / "unclaimed.txt").write_text("content\n")
    git("add", "unclaimed.txt")
    git("commit", "-m", "base")
    git("branch", "-m", "base")
    git("checkout", "-b", "head")
    git("mv", "unclaimed.txt", "planned-artifact.txt")
    git("commit", "-m", "rename")
    monkeypatch.setattr(coordination_validation, "ROOT", tmp_path)

    assert set(changed_files("base", "head")) == {"unclaimed.txt", "planned-artifact.txt"}


def test_canonical_artifact_id_has_only_one_work_item_owner():
    claims = [
        {"id": "WI-ONE", "artifact_ids": ["ART-001", "ART-002"]},
        {"id": "WI-TWO", "artifact_ids": ["ART-002"]},
    ]

    errors = validate_unique_artifact_ownership(claims)

    assert errors == ["artifact ART-002 has multiple work-item owners: WI-ONE and WI-TWO"]


def test_branch_claim_is_bound_to_registered_repository_identity():
    claim = {
        "branch": "codex/worker-7",
        "branch_repository_full_name": "bipinkumar09/ucies",
    }
    assert branch_claim_matches(claim, "branch", "codex/worker-7", "bipinkumar09/ucies")
    assert not branch_claim_matches(claim, "branch", "codex/worker-7", "fork-owner/ucies")


def test_all_runtime_record_types_use_their_uuidv4_namespace():
    records = [
        ("AIT", AcquiredItem(epistemic_status="UNKNOWN").id),
        ("EV", EvidenceRecord(epistemic_status="UNKNOWN").id),
        ("KNO", KnowledgeClaim().id),
        ("AUD", AuditRecord().id),
    ]
    for prefix, record_id in records:
        assert record_id.startswith(f"{prefix}-")
        assert UUID(record_id[len(prefix) + 1:]).version == 4


def test_registry_id_scan_counts_definitions_not_reference_arrays():
    found = {}
    collect_json_ids(
        {
            "items": [{"id": "CAP-001"}, {"id": "CAP-001"}],
            "references": ["CAP-001"],
        },
        "fixture.json",
        found,
    )
    assert found == {"CAP-001": ["fixture.json", "fixture.json"]}
    assert is_namespaced_registry_id("G01")
    assert is_namespaced_registry_id("LAW-003")
    assert not is_namespaced_registry_id("DISPUTED")


def test_evidence_digest_detects_mutated_fields():
    record = create_evidence()
    object.__setattr__(record, "confidence", 0.1)
    valid, errors = record.validate()
    assert not valid
    assert "integrity_hash does not match canonical evidence fields" in errors
    assert not all(result.candidate_passed for result in enforce_evidence_integrity(record))


@pytest.mark.parametrize("mutate", [
    lambda record: object.__setattr__(record, "confidence", True),
    lambda record: object.__setattr__(record, "confidence", float("nan")),
    lambda record: object.__setattr__(record, "timestamp", None),
    lambda record: object.__setattr__(record, "supersession_links", [None]),
])
def test_malformed_evidence_mutations_fail_closed(mutate):
    record = create_evidence()
    mutate(record)
    valid, errors = record.validate()
    assert not valid
    assert errors
    results = enforce_evidence_integrity(record)
    assert not results[0].candidate_passed


def test_evidence_snapshot_and_lineage_are_immutable():
    links = ["EV-00000000-0000-4000-8000-000000000002"]
    record = create_evidence(supersession_links=links)
    links.clear()
    assert record.supersession_links == ("EV-00000000-0000-4000-8000-000000000002",)
    with pytest.raises(AttributeError, match="immutable on an evidence snapshot"):
        record.confidence = 0.1
    with pytest.raises(AttributeError, match="immutable on an evidence snapshot"):
        record.source = "forged source"
    with pytest.raises(AttributeError, match="immutable on an evidence snapshot"):
        record.supersession_links = ()
    with pytest.raises(AttributeError):
        record.supersession_links.append("EV-00000000-0000-4000-8000-000000000003")
    assert record.validate()[0]


def test_imported_wrong_evidence_digest_is_not_replaced():
    record = create_evidence(integrity_hash="0" * 64)
    assert record.integrity_hash == "0" * 64
    assert not record.validate()[0]


def test_knowledge_claim_state_history():
    claim = create_knowledge(state="NEWLY_ACQUIRED")
    claim.transition("UNDER_ASSESSMENT", "owner1", "contract-1")
    claim.transition("VERIFIED", "owner1", "contract-1")
    assert len(claim.state_history) == 2
    assert claim.state_history[0].from_state == "NEWLY_ACQUIRED"
    assert claim.state_history[0].to_state == "UNDER_ASSESSMENT"
    assert claim.state_history[1].from_state == "UNDER_ASSESSMENT"
    assert claim.state_history[1].to_state == "VERIFIED"
    assert claim.validate()[0]


def test_knowledge_claim_validation_detects_state_history_mismatch():
    claim = create_knowledge()
    claim.transition("UNDER_ASSESSMENT", "owner1", "contract-1")
    object.__setattr__(claim, "state", "VERIFIED")
    valid, errors = claim.validate()
    assert not valid
    assert "state does not match its recorded transition history" in errors


def test_supersession_state_transition():
    claim = create_knowledge()
    claim.transition("UNDER_ASSESSMENT", "owner1", "contract-1")
    claim.transition("VERIFIED", "owner1", "contract-1")
    claim.transition("SUPERSEDED", "owner1", "contract-1")
    assert claim.state == "SUPERSEDED"


def test_disputed_can_return_to_assessment():
    claim = create_knowledge(state="NEWLY_ACQUIRED")
    claim.transition("UNDER_ASSESSMENT", "owner1", "contract-1")
    claim.transition("DISPUTED", "owner1", "contract-1")
    claim.transition("UNDER_ASSESSMENT", "owner1", "contract-1")
    assert claim.state == "UNDER_ASSESSMENT"
    assert len(claim.state_history) == 3


def test_retention_for_knowledge():
    results = enforce_retention("knowledge", MemoryClass.MEM_K, -1)
    assert results[0].candidate_passed


def test_enforce_law_024_accountability():
    from ucies.enforce import enforce_law_024_accountability
    record = create_audit()
    results = enforce_law_024_accountability(record)
    assert not results[0].predicate_passed
    assert not results[0].candidate_passed
    assert "not verified identity" in results[0].message

    bad_record = create_audit(caller_identity="")
    results = enforce_law_024_accountability(bad_record)
    assert not results[0].candidate_passed
    assert not enforce_law_024_accountability(create_audit(caller_identity=" "))[0].predicate_passed


def test_evidence_aggregate_rejects_whitespace_source():
    assert not next(
        result for result in enforce_evidence(create_evidence(source=" "))
        if result.law_id == "CONTROL-ACQUISITION-METADATA"
    ).predicate_passed


def test_knowledge_state_does_not_claim_evidence_is_uncontaminated():
    results = enforce_knowledge_state(create_knowledge())
    assert results[0].predicate_passed
    assert not results[1].predicate_passed
    assert not results[1].candidate_passed


def test_enforce_law_031_cross_domain():
    from ucies.enforce import enforce_law_031_no_cross_domain_leakage
    results = enforce_law_031_no_cross_domain_leakage("domain_a", "domain_b", True)
    assert results[0].predicate_passed
    assert not results[0].candidate_passed

    results = enforce_law_031_no_cross_domain_leakage("domain_a", "domain_b", False)
    assert not results[0].predicate_passed

    results = enforce_law_031_no_cross_domain_leakage("domain_a", "domain_a", False)
    assert results[0].predicate_passed
    assert not enforce_law_031_no_cross_domain_leakage("a", "b", "false")[0].predicate_passed
    assert not enforce_law_031_no_cross_domain_leakage(" ", "b", True)[0].predicate_passed


def test_enforce_law_032_cross_domain_contamination():
    from ucies.enforce import enforce_law_032_no_cross_domain_contamination
    results = enforce_law_032_no_cross_domain_contamination("domain_a", "domain_b", True)
    assert results[0].predicate_passed
    assert not results[0].candidate_passed

    results = enforce_law_032_no_cross_domain_contamination("domain_a", "domain_b", False)
    assert not results[0].predicate_passed
    assert not enforce_law_032_no_cross_domain_contamination("a", "b", "false")[0].predicate_passed


def test_enforce_law_008_acquisition_governance():
    from ucies.enforce import enforce_law_008_acquisition_governance
    item = create_item()
    results = enforce_law_008_acquisition_governance(item)
    assert results[0].predicate_passed
    assert not results[0].candidate_passed

    item = create_item(source="")
    results = enforce_law_008_acquisition_governance(item)
    assert not results[0].predicate_passed


def test_enforce_law_019_no_false_completeness():
    from ucies.enforce import enforce_law_019_no_false_completeness
    results = enforce_law_019_no_false_completeness("UNKNOWN")
    assert not results[0].predicate_passed  # a label alone cannot establish completeness
    assert not results[0].candidate_passed


def test_enforce_law_007_simulation_segregation():
    from ucies.enforce import enforce_law_007_simulation_segregation
    results = enforce_law_007_simulation_segregation("SIMULATED")
    assert not results[0].predicate_passed  # provenance is required to establish reality status
    assert not results[0].candidate_passed


def test_architecture_and_data_law_checks_do_not_claim_unverified_passes():
    from ucies.enforce import (
        enforce_law_005_domain_independence,
        enforce_law_012_unambiguous_expression,
        enforce_law_013_transparency,
        enforce_law_018_context_independence,
        enforce_law_022_data_protection,
        enforce_law_027_autonomous_restraint,
        enforce_law_028_sovereign_supervision,
        enforce_law_030_self_containment,
    )
    checks = [
        enforce_law_005_domain_independence(create_item()),
        enforce_law_012_unambiguous_expression(create_item()),
        enforce_law_013_transparency(create_item()),
        enforce_law_018_context_independence(create_item()),
        enforce_law_022_data_protection(),
        enforce_law_027_autonomous_restraint(),
        enforce_law_028_sovereign_supervision(),
        enforce_law_030_self_containment(),
    ]
    assert all(not results[0].predicate_passed for results in checks)
    assert all(not results[0].candidate_passed for results in checks)


def test_delegation_requires_authorization_evidence():
    from ucies.enforce import enforce_law_026_no_unauthorised_delegation
    assert not enforce_law_026_no_unauthorised_delegation("item", "owner", "delegate")[0].predicate_passed
    assert not enforce_law_026_no_unauthorised_delegation(" ", "owner", "owner")[0].predicate_passed


def test_legacy_unmapped_checks_never_emit_canonical_law_results():
    from ucies.enforce import (
        enforce_law_001_sovereign_purpose,
        enforce_law_002_identity_continuity,
        enforce_law_005_domain_independence,
        enforce_law_008_acquisition_governance,
        enforce_law_012_unambiguous_expression,
        enforce_law_013_transparency,
        enforce_law_017_express_context,
        enforce_law_018_context_independence,
        enforce_law_019_no_false_completeness,
        enforce_law_021_no_hidden_assumptions,
        enforce_law_022_data_protection,
        enforce_law_026_no_unauthorised_delegation,
        enforce_law_027_autonomous_restraint,
        enforce_law_028_sovereign_supervision,
        enforce_law_029_no_hidden_data,
        enforce_law_030_self_containment,
        enforce_law_031_no_cross_domain_leakage,
        enforce_law_032_no_cross_domain_contamination,
    )
    results = [
        enforce_single_owner("item", ["owner"])[0],
        enforce_law_001_sovereign_purpose(create_item())[0],
        enforce_law_002_identity_continuity("record", "owner")[0],
        enforce_law_005_domain_independence(create_item())[0],
        enforce_law_008_acquisition_governance(create_item())[0],
        enforce_law_012_unambiguous_expression(create_item())[0],
        enforce_law_013_transparency(create_item())[0],
        enforce_law_017_express_context(create_item())[0],
        enforce_law_018_context_independence(create_item())[0],
        enforce_law_019_no_false_completeness("UNKNOWN")[0],
        enforce_law_021_no_hidden_assumptions(create_item())[0],
        enforce_law_022_data_protection()[0],
        enforce_law_026_no_unauthorised_delegation("item", "owner", "owner")[0],
        enforce_law_027_autonomous_restraint()[0],
        enforce_law_028_sovereign_supervision()[0],
        enforce_law_029_no_hidden_data(create_item())[0],
        enforce_law_030_self_containment()[0],
        enforce_law_031_no_cross_domain_leakage("same", "same", False)[0],
        enforce_law_032_no_cross_domain_contamination("same", "same", False)[0],
    ]
    assert all(result.law_id.startswith("CONTROL-") for result in results)
    assert all(not result.candidate_passed and not result.passed for result in results)
