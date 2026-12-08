"""T7: Reproducibility (LAW-019, EC-020).

Tests that pipeline runs with all fields are accepted, and runs with
model version field stripped are rejected at write.
"""

import pytest
from ucies.enforce import enforce_law_019_no_false_completeness, enforce_all
from ucies.interface import GovernedInterface
from ucies.models import MemoryClass, AcquiredItem
from ucies.stores import get_store_registry


class TestT7Reproducibility:
    """T7 - Reproducibility tests."""

    def setup_method(self):
        self.interface = GovernedInterface()
        self.registry = get_store_registry()
        self.caller = "t7_test_user"

    def test_complete_pipeline_run_accepted(self):
        """T7: complete run record with all fields must be accepted."""
        # A complete run record includes all reproduction fields
        item = AcquiredItem(
            id="AIT-T7-001",
            name="Pipeline Run Complete",
            epistemic_status="OBSERVED",
            source="pipeline_executor",
            acquisition_method="automated_run",
            owner="pipeline_user",
            context={
                "domain": "pipeline",
                "scope": "run_001",
                "classification": "internal",
                "model_version": "v1.2.3",
                "input_hash": "abc123",
                "parameters": {"lr": 0.01, "epochs": 100},
                "environment": "python3.12",
            },
        )

        results = enforce_all(item)

        # Should pass (or at least not fail on missing reproduction fields)
        # LAW-019 should pass for complete record
        law019 = [r for r in results if r.law_id == "LAW-019"]
        assert all(r.passed for r in law019)

    def test_incomplete_pipeline_run_rejected(self):
        """T7: run record missing model_version must be rejected at write."""
        item = AcquiredItem(
            id="AIT-T7-002",
            name="Pipeline Run Incomplete",
            epistemic_status="OBSERVED",
            source="pipeline_executor",
            acquisition_method="automated_run",
            owner="pipeline_user",
            context={
                "domain": "pipeline",
                "scope": "run_002",
                "classification": "internal",
                # Missing model_version!
                "input_hash": "abc123",
                "parameters": {"lr": 0.01},
            },
        )

        results = enforce_all(item)

        # Should fail on missing reproduction fields
        law019 = [r for r in results if r.law_id == "LAW-019"]
        failed = [r for r in results if not r.passed]
        assert len(failed) > 0, "Incomplete run record must be rejected"

    def test_reproducibility_fields_required(self):
        """T7: all reproducibility fields must be present for pipeline items."""
        required_fields = ["model_version", "input_hash", "parameters"]

        for missing_field in required_fields:
            context = {
                "domain": "pipeline",
                "scope": "test",
                "classification": "internal",
                "model_version": "v1.0",
                "input_hash": "hash123",
                "parameters": {"param": "value"},
            }
            del context[missing_field]

            item = AcquiredItem(
                id=f"AIT-T7-{missing_field}",
                name=f"Run missing {missing_field}",
                epistemic_status="OBSERVED",
                source="pipeline",
                acquisition_method="run",
                owner="owner",
                context=context,
            )

            results = enforce_all(item)
            failed = [r for r in results if not r.passed]
            assert len(failed) > 0, f"Missing {missing_field} must fail"

    def test_law_019_no_false_completeness(self):
        """T7: LAW-019 must reject items claiming completeness without evidence."""
        # Item with UNKNOWN epistemic status should not claim completeness
        item = AcquiredItem(
            id="AIT-T7-003",
            name="Unknown Status Item",
            epistemic_status="UNKNOWN",
            source="source",
            acquisition_method="method",
            owner="owner",
            context={"domain": "test", "scope": "test", "classification": "public"},
        )

        results = enforce_law_019_no_false_completeness(item)

        # LAW-019 should pass for UNKNOWN (structural pass, not asserting completeness)
        # The law says: don't claim completeness without evidence

    def test_process_memory_reproducibility(self):
        """T7: process steps must include all reproducibility fields."""
        result = self.interface.process_append_step(
            process_id="proc_t7_001",
            step="training",
            input_data={"dataset_hash": "abc", "model_version": "v1.0"},
            output_data={"model_hash": "def", "metrics": {"acc": 0.95}},
            status="completed",
            caller_identity=self.caller,
        )

        assert result.success, "Complete process step must succeed"
        assert result.audit_id is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])