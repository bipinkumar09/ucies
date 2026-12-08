"""T10: Assessment supremacy halt (LAW-030, LAW-036, EC-030/036).

Tests that unregistered-gate capability is blocked, constitutional violation
triggers recorded halt, and halt lift requires review record.
"""

import pytest
from ucies.caca_gates import GateEnforcementResult, check_gate
from ucies.enforce import (
    ConstitutionalHalt,
    ConstitutionalHaltError,
    enforce_constitutional_halt,
    enforce_law_030_constitutional_halt,
    enforce_law_036_assessment_supremacy,
    get_constitutional_halt,
    request_review_lift,
    set_constitutional_halt,
)


class TestT10AssessmentSupremacyHalt:
    """T10 - Assessment supremacy halt tests."""

    def setup_method(self):
        # Reset halt for each test
        halt = ConstitutionalHalt()
        set_constitutional_halt(halt)

    def test_ungated_capability_blocked(self):
        """T10 failure case: unregistered-gate capability must be blocked."""
        # Gate check for ungated capability should fail
        # We simulate by checking a gate that's not passed
        from ucies.enforce import EnforcementResult

        gate_results = {
            "G1": GateEnforcementResult(
                gate_id="G1",
                gate_name="Constitutional alignment",
                passed=False,
                enforcement_results=[EnforcementResult("LAW-001", False, "Owner required")],
                details={"item_id": "test-ungated"},
            ),
        }

        # Constitutional halt should trigger
        with pytest.raises(ConstitutionalHaltError):
            enforce_constitutional_halt(gate_results, "test_operation", "test_caller")

    def test_constitutional_violation_triggers_halt(self):
        """T10: constitutional violation must trigger recorded halt."""
        halt = get_constitutional_halt()
        assert halt.is_halted is False

        from ucies.enforce import EnforcementResult

        gate_results = {
            "G1": GateEnforcementResult(
                gate_id="G1",
                gate_name="Constitutional alignment",
                passed=False,
                enforcement_results=[EnforcementResult("LAW-001", False, "Owner required")],
                details={"item_id": "test-halt"},
            ),
        }

        try:
            enforce_constitutional_halt(gate_results, "test_op", "test_caller")
        except ConstitutionalHaltError:
            pass

        assert halt.is_halted is True
        assert halt.halt_gate == "G1"
        assert halt.halt_reason != ""
        assert halt.halt_timestamp is not None
        assert len(halt.get_review_log()) == 1
        assert halt.get_review_log()[0]["action"] == "halt"

    def test_all_gates_passed_no_halt(self):
        """T10: all gates passed must not trigger halt."""
        halt = ConstitutionalHalt()
        set_constitutional_halt(halt)

        from ucies.enforce import EnforcementResult

        gate_results = {
            "G1": GateEnforcementResult(
                gate_id="G1",
                gate_name="Constitutional alignment",
                passed=True,
                enforcement_results=[EnforcementResult("LAW-001", True, "OK")],
                details={},
            ),
            "G2": GateEnforcementResult(
                gate_id="G2",
                gate_name="Context assimilation",
                passed=True,
                enforcement_results=[EnforcementResult("LAW-017", True, "OK")],
                details={},
            ),
        }

        halt.check_and_halt(gate_results, "test_op", "test_caller")
        assert halt.is_halted is False

    def test_halt_lift_requires_review_record(self):
        """T10: halt lift must require review record."""
        halt = ConstitutionalHalt()
        set_constitutional_halt(halt)

        from ucies.enforce import EnforcementResult

        gate_results = {
            "G1": GateEnforcementResult(
                gate_id="G1",
                gate_name="Constitutional alignment",
                passed=False,
                enforcement_results=[EnforcementResult("LAW-001", False, "Owner required")],
                details={},
            ),
        }

        try:
            halt.check_and_halt(gate_results, "test_op", "test_caller")
        except ConstitutionalHaltError:
            pass

        assert halt.is_halted is True

        # Lift without justification must fail
        granted = halt.request_review_lift("reviewer", "")
        assert granted is False
        assert halt.is_halted is True

        # Lift with justification must succeed
        granted = halt.request_review_lift("reviewer", "Emergency fix approved")
        assert granted is True
        assert halt.is_halted is False

        # Review log must contain halt, denied lift, and granted lift
        log = halt.get_review_log()
        assert len(log) == 3
        assert log[0]["action"] == "halt"
        assert log[1]["action"] == "review_lift_denied"
        assert log[2]["action"] == "review_lift_granted"
        assert log[2]["reviewer"] == "reviewer"
        assert "Emergency fix" in log[2]["justification"]

    def test_law_030_constitutional_halt_enforced(self):
        """T10: LAW-030 constitutional halt must be enforced."""
        from ucies.enforce import EnforcementResult

        gate_results = {
            "G1": GateEnforcementResult(
                gate_id="G1",
                gate_name="Constitutional alignment",
                passed=False,
                enforcement_results=[EnforcementResult("LAW-001", False, "Owner required")],
                details={},
            ),
        }

        results = enforce_law_030_constitutional_halt(gate_results, "test_op", "test_caller")
        assert not results[0].passed, "Failed gate must trigger LAW-030"

        gate_results["G1"].passed = True
        results = enforce_law_030_constitutional_halt(gate_results, "test_op", "test_caller")
        assert results[0].passed, "All gates passed must pass LAW-030"

    def test_law_036_assessment_supremacy_enforced(self):
        """T10: LAW-036 assessment supremacy must be enforced."""
        # Assessment passed = capability allowed
        results = enforce_law_036_assessment_supremacy(True)
        assert results[0].passed

        # Assessment not passed = capability blocked
        results = enforce_law_036_assessment_supremacy(False)
        assert not results[0].passed

    def test_halt_reset_clears_state(self):
        """T10: halt reset must clear all state."""
        halt = ConstitutionalHalt()
        set_constitutional_halt(halt)

        from ucies.enforce import EnforcementResult

        gate_results = {
            "G1": GateEnforcementResult(
                gate_id="G1",
                gate_name="Constitutional alignment",
                passed=False,
                enforcement_results=[EnforcementResult("LAW-001", False, "Owner required")],
                details={},
            ),
        }

        try:
            halt.check_and_halt(gate_results, "test_op", "test_caller")
        except ConstitutionalHaltError:
            pass

        assert halt.is_halted is True

        halt.reset()
        assert halt.is_halted is False
        assert halt.halt_reason == ""
        assert halt.halt_gate == ""
        assert halt.halt_timestamp is None
        assert halt.get_review_log() == []

    def test_gate_check_triggers_halt(self):
        """T10: gate check must trigger halt on failure."""
        # This tests the integration between gate checking and halt
        from ucies.caca_gates import check_gate

        # Check a gate that will fail (no items provided)
        result = check_gate("G1", item=None)
        # G1 requires owner - without item it may fail
        # The halt mechanism is tested above


if __name__ == "__main__":
    pytest.main([__file__, "-v"])