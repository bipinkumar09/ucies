"""Tests for Cross-Domain Validator."""

from __future__ import annotations

from unittest.mock import Mock, patch

import pytest

from ucies.assessment.cross_domain import (
    CrossDomainCheckType,
    CrossDomainValidationResult,
    CrossDomainValidator,
    CrossDomainViolation,
    ValidationStatus,
)
from ucies.caca_gates import GateEnforcementResult
from ucies.interface import GovernedInterface
from ucies.models import AcquiredItem, EvidenceRecord


class TestCrossDomainValidator:
    """Tests for CrossDomainValidator."""

    @pytest.fixture
    def mock_interface(self):
        """Create mock interface."""
        return Mock(spec=GovernedInterface)

    @pytest.fixture
    def validator(self, mock_interface):
        """Create validator with mock interface."""
        return CrossDomainValidator(interface=mock_interface)

    @pytest.fixture
    def sample_evidence(self):
        """Create sample evidence record."""
        return EvidenceRecord(
            id="EVD-TEST-001",
            source="test",
            acquisition_method="manual",
            epistemic_status="EXPERIMENTALLY_VALIDATED",
            confidence=0.9,
            supersession_links=[],
            integrity_hash="abc123",
        )

    def test_validate_full(self, validator, sample_evidence):
        """Test full cross-domain validation."""
        with (
            patch.object(validator, "_check_consistency") as mock_consistency,
            patch.object(validator, "_check_coherence") as mock_coherence,
            patch.object(validator, "_check_context_preservation") as mock_context,
        ):
            mock_consistency.return_value = GateEnforcementResult(
                gate_id="G2",
                gate_name="Context assimilation",
                passed=True,
                enforcement_results=[],
                details={},
            )
            mock_coherence.return_value = GateEnforcementResult(
                gate_id="G8",
                gate_name="Dependency completeness",
                passed=True,
                enforcement_results=[],
                details={},
            )
            mock_context.return_value = GateEnforcementResult(
                gate_id="G9",
                gate_name="Interface and integration completeness",
                passed=True,
                enforcement_results=[],
                details={},
            )

            result = validator.validate(
                item=sample_evidence,
                source_domain="science",
                target_domain="engineering",
                check_type=CrossDomainCheckType.FULL,
                caller_identity="test-user",
            )

            assert isinstance(result, CrossDomainValidationResult)
            assert result.status == ValidationStatus.VALID
            assert result.source_domain == "science"
            assert result.target_domain == "engineering"
            # EvidenceRecord auto-generates ID if not in EV-#### format
            assert result.item_id.startswith("EV-")
            assert len(result.checks_performed) == 3
            assert CrossDomainCheckType.CONSISTENCY in result.checks_performed
            assert CrossDomainCheckType.COHERENCE in result.checks_performed
            assert CrossDomainCheckType.CONTEXT_PRESERVATION in result.checks_performed

    def test_validate_targeted_check(self, validator, sample_evidence):
        """Test targeted cross-domain check."""
        with patch.object(validator, "_check_consistency") as mock_consistency:
            mock_consistency.return_value = GateEnforcementResult(
                gate_id="G2",
                gate_name="Context assimilation",
                passed=True,
                enforcement_results=[],
                details={},
            )

            result = validator.validate(
                item=sample_evidence,
                source_domain="science",
                target_domain="engineering",
                check_type=CrossDomainCheckType.CONSISTENCY,
            )

            assert len(result.checks_performed) == 1
            assert result.checks_performed[0] == CrossDomainCheckType.CONSISTENCY

    def test_validate_with_violations(self, validator, sample_evidence):
        """Test validation with violations."""
        with patch.object(validator, "_check_consistency") as mock_consistency:
            mock_consistency.return_value = GateEnforcementResult(
                gate_id="G2",
                gate_name="Context assimilation",
                passed=False,
                enforcement_results=[],
                details={"error": "Invalid domain transition"},
            )

            result = validator.validate(
                item=sample_evidence,
                source_domain="humanities",
                target_domain="engineering",  # Invalid transition
                check_type=CrossDomainCheckType.CONSISTENCY,
            )

            assert result.status == ValidationStatus.INVALID
            assert len(result.violations) > 0
            assert result.violations[0].severity == "critical"
            assert result.violations[0].gate_id == "G2"

    def test_validate_batch(self, validator, sample_evidence):
        """Test batch validation."""
        items = [
            EvidenceRecord(
                id=f"EVD-{i}",
                source="test",
                acquisition_method="manual",
                epistemic_status="EXPERIMENTALLY_VALIDATED",
                confidence=0.9,
                supersession_links=[],
                integrity_hash=f"hash{i}",
            )
            for i in range(3)
        ]

        with (
            patch.object(validator, "_check_consistency") as mock_consistency,
            patch.object(validator, "_check_coherence") as mock_coherence,
            patch.object(validator, "_check_context_preservation") as mock_context,
        ):
            for mock in [mock_consistency, mock_coherence, mock_context]:
                mock.return_value = GateEnforcementResult(
                    gate_id="G2",
                    gate_name="Context assimilation",
                    passed=True,
                    enforcement_results=[],
                    details={},
                )

            results = validator.validate_batch(
                items=items,
                source_domain="science",
                target_domain="engineering",
            )

            assert len(results) == 3
            for r in results:
                assert r.status == ValidationStatus.VALID

    def test_validate_domain_transition_valid(self, validator):
        """Test valid domain transition."""
        valid, violations = validator.validate_domain_transition(
            source_domain="science",
            target_domain="engineering",
            operation="reference",
        )

        assert valid is True
        assert violations == []

    def test_validate_domain_transition_invalid(self, validator):
        """Test invalid domain transition."""
        valid, violations = validator.validate_domain_transition(
            source_domain="humanities",
            target_domain="engineering",  # Not in allowed transitions
            operation="reference",
        )

        assert valid is False
        assert len(violations) > 0
        assert "Invalid domain transition" in violations[0]

    def test_validate_domain_transition_same_domain(self, validator):
        """Test same domain transition (always valid)."""
        valid, violations = validator.validate_domain_transition(
            source_domain="science",
            target_domain="science",
            operation="reference",
        )

        assert valid is True
        assert violations == []

    def test_validate_domain_transition_governance(self, validator):
        """Test governance domain can reference any."""
        valid, violations = validator.validate_domain_transition(
            source_domain="governance",
            target_domain="operations",
            operation="reference",
        )

        assert valid is True
        assert violations == []

    def test_get_domain_context(self, validator):
        """Test extracting domain context from item."""
        # Use AcquiredItem which has context with domain/scope
        item = AcquiredItem(
            id="AIT-1000",
            name="test-item",
            epistemic_status="EXPERIMENTALLY_VALIDATED",
            source="test",
            acquisition_method="manual",
            owner="test-user",
            context={"domain": "science", "scope": "physics", "classification": "public"},
        )

        context = validator.get_domain_context(item)

        assert context["domain"] == "science"
        assert context["scope"] == "physics"
        assert context["epistemic_status"] == "EXPERIMENTALLY_VALIDATED"
        assert context["epistemic_status_valid"] is True

    def test_get_domain_context_invalid_epistemic(self, validator):
        """Test context with invalid epistemic status."""
        # Use dict to bypass validation
        item = {
            "id": "AIT-1000",
            "epistemic_status": "INVALID_STATUS",
            "context": {"domain": "science", "scope": "physics", "classification": "public"},
        }

        context = validator.get_domain_context(item)

        assert context["epistemic_status_valid"] is False

    def test_get_validation_history(self, validator, sample_evidence):
        """Test validation history retrieval."""
        with (
            patch.object(validator, "_check_consistency") as mock_consistency,
            patch.object(validator, "_check_coherence") as mock_coherence,
            patch.object(validator, "_check_context_preservation") as mock_context,
        ):
            for mock in [mock_consistency, mock_coherence, mock_context]:
                mock.return_value = GateEnforcementResult(
                    gate_id="G2",
                    gate_name="Context assimilation",
                    passed=True,
                    enforcement_results=[],
                    details={},
                )

            validator.validate(sample_evidence, "science", "engineering")
            validator.validate(sample_evidence, "science", "engineering")

            history = validator.get_validation_history(limit=10)

            assert len(history) >= 2

    def test_get_validation(self, validator, sample_evidence):
        """Test get specific validation."""
        with (
            patch.object(validator, "_check_consistency") as mock_consistency,
            patch.object(validator, "_check_coherence") as mock_coherence,
            patch.object(validator, "_check_context_preservation") as mock_context,
        ):
            for mock in [mock_consistency, mock_coherence, mock_context]:
                mock.return_value = GateEnforcementResult(
                    gate_id="G2",
                    gate_name="Context assimilation",
                    passed=True,
                    enforcement_results=[],
                    details={},
                )

            result = validator.validate(sample_evidence, "science", "engineering")
            retrieved = validator.get_validation(result.validation_id)

            assert retrieved is not None
            assert retrieved.validation_id == result.validation_id

    def test_get_domain_statistics(self, validator, sample_evidence):
        """Test domain validation statistics."""
        with (
            patch.object(validator, "_check_consistency") as mock_consistency,
            patch.object(validator, "_check_coherence") as mock_coherence,
            patch.object(validator, "_check_context_preservation") as mock_context,
        ):
            for mock in [mock_consistency, mock_coherence, mock_context]:
                mock.return_value = GateEnforcementResult(
                    gate_id="G2",
                    gate_name="Context assimilation",
                    passed=True,
                    enforcement_results=[],
                    details={},
                )

            validator.validate(sample_evidence, "science", "engineering")
            validator.validate(sample_evidence, "science", "engineering")
            validator.validate(sample_evidence, "engineering", "operations")

            stats = validator.get_domain_statistics()

            assert "science->engineering" in stats
            assert stats["science->engineering"]["total"] == 2
            assert "engineering->operations" in stats
            assert stats["engineering->operations"]["total"] == 1


class TestCrossDomainViolation:
    """Tests for CrossDomainViolation dataclass."""

    def test_defaults(self):
        """Test default values."""
        violation = CrossDomainViolation(
            check_type=CrossDomainCheckType.CONSISTENCY,
            source_domain="science",
            target_domain="engineering",
            violation="Test violation",
            severity="major",
            gate_id="G2",
            law_refs=["LAW-004"],
        )

        assert violation.details == {}


class TestCrossDomainValidationResult:
    """Tests for CrossDomainValidationResult dataclass."""

    def test_defaults(self):
        """Test default values."""
        result = CrossDomainValidationResult(
            validation_id="XDV-TEST",
            status=ValidationStatus.VALID,
            source_domain="science",
            target_domain="engineering",
            item_id="EVD-001",
            item_type="EvidenceRecord",
            checks_performed=[CrossDomainCheckType.CONSISTENCY],
        )

        assert result.violations == []
        assert result.warnings == []
        assert result.gate_results == {}
        assert result.validated_at is not None


class TestEnums:
    """Tests for enums."""

    def test_cross_domain_check_type(self):
        assert CrossDomainCheckType.CONSISTENCY.value == "CONSISTENCY"
        assert CrossDomainCheckType.COHERENCE.value == "COHERENCE"
        assert CrossDomainCheckType.CONTEXT_PRESERVATION.value == "CONTEXT_PRESERVATION"
        assert CrossDomainCheckType.FULL.value == "FULL"

    def test_validation_status(self):
        assert ValidationStatus.VALID.value == "VALID"
        assert ValidationStatus.INVALID.value == "INVALID"
        assert ValidationStatus.PARTIAL.value == "PARTIAL"
        assert ValidationStatus.UNKNOWN.value == "UNKNOWN"
