"""Tests for Gate Evaluation Engine."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from ucies.assessment.engine import (
    GateEvaluationDetail,
    GateEvaluationEngine,
    GateEvaluationResult,
)
from ucies.models import EvidenceRecord


class TestGateEvaluationEngine:
    """Tests for GateEvaluationEngine."""

    @pytest.fixture
    def engine(self):
        """Create engine instance."""
        return GateEvaluationEngine()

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

    def test_evaluate_item_all_gates(self, engine, sample_evidence):
        """Test evaluating all gates for an item."""
        result = engine.evaluate_item(sample_evidence)

        assert isinstance(result, GateEvaluationResult)
        # EvidenceRecord auto-generates ID if not in EV-#### format
        assert result.item_id.startswith("EV-")
        assert result.item_type == "EvidenceRecord"
        assert result.gate_details is not None
        assert len(result.gate_details) == 16  # All 16 gates
        assert result.evaluation_id is not None
        assert result.evaluated_at is not None

    def test_evaluate_item_targeted_gates(self, engine, sample_evidence):
        """Test evaluating specific gates."""
        result = engine.evaluate_item(sample_evidence, gates=["G1", "G5", "G6"])

        assert len(result.gate_details) == 3
        assert "G1" in result.gate_details
        assert "G5" in result.gate_details
        assert "G6" in result.gate_details

    def test_evaluate_item_with_context(self, engine, sample_evidence):
        """Test evaluation with context."""
        context = {
            "caller_identity": "test-user",
            "authority_level": 3,
            "domain": "science",
            "scope": "physics",
        }

        result = engine.evaluate_item(sample_evidence, context=context)

        assert result.item_id.startswith("EV-")

    def test_evaluate_batch(self, engine):
        """Test batch evaluation."""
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

        results = engine.evaluate_batch(items, gates=["G1", "G2"])

        assert len(results) == 3
        for r in results:
            assert len(r.gate_details) == 2

    def test_evaluate_gate_across_items(self, engine):
        """Test evaluating single gate across multiple items."""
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

        results = engine.evaluate_gate("G1", items)

        assert len(results) == 3
        for r in results:
            assert isinstance(r, GateEvaluationDetail)
            assert r.gate_id == "G1"
            assert r.gate_name == "Constitutional alignment"

    def test_evaluate_unknown_gate(self, engine, sample_evidence):
        """Test evaluating unknown gate raises error."""
        with pytest.raises(ValueError, match="Unknown gate: G99"):
            engine.evaluate_gate("G99", [sample_evidence])

    def test_gate_detail_structure(self, engine, sample_evidence):
        """Test gate evaluation detail structure."""
        result = engine.evaluate_item(sample_evidence, gates=["G1"])

        detail = result.gate_details["G1"]
        assert isinstance(detail, GateEvaluationDetail)
        assert detail.gate_id == "G1"
        assert detail.gate_name == "Constitutional alignment"
        assert detail.laws == [
            "LAW-001",
            "LAW-002",
            "LAW-005",
            "LAW-007",
            "LAW-008",
            "LAW-012",
            "LAW-013",
            "LAW-017",
            "LAW-018",
            "LAW-019",
            "LAW-021",
            "LAW-022",
            "LAW-027",
            "LAW-028",
            "LAW-029",
            "LAW-030",
        ]
        assert isinstance(detail.passed, bool)
        assert 0.0 <= detail.score <= 1.0
        assert isinstance(detail.details, dict)
        assert isinstance(detail.violations, list)
        assert isinstance(detail.warnings, list)
        assert detail.critical is True  # G1 is critical
        assert detail.evaluated_at is not None

    def test_critical_gates_flagged(self, engine, sample_evidence):
        """Test critical gates are flagged."""
        result = engine.evaluate_item(sample_evidence)

        critical_gates = {"G1", "G5", "G6", "G7", "G11", "G14", "G15", "G16"}
        for gate_id in critical_gates:
            assert result.gate_details[gate_id].critical is True

        non_critical = {"G2", "G3", "G4", "G8", "G9", "G10", "G12", "G13"}
        for gate_id in non_critical:
            assert result.gate_details[gate_id].critical is False

    def test_gate_laws_mapping(self, engine, sample_evidence):
        """Test gate to laws mapping."""
        result = engine.evaluate_item(sample_evidence, gates=["G1", "G2"])

        assert result.gate_details["G1"].laws == [
            "LAW-001",
            "LAW-002",
            "LAW-005",
            "LAW-007",
            "LAW-008",
            "LAW-012",
            "LAW-013",
            "LAW-017",
            "LAW-018",
            "LAW-019",
            "LAW-021",
            "LAW-022",
            "LAW-027",
            "LAW-028",
            "LAW-029",
            "LAW-030",
        ]
        assert result.gate_details["G2"].laws == ["LAW-017", "LAW-018", "LAW-031", "LAW-032"]

    def test_get_evaluation_history(self, engine, sample_evidence):
        """Test evaluation history retrieval."""
        engine.evaluate_item(sample_evidence)
        engine.evaluate_item(sample_evidence)

        history = engine.get_evaluation_history(limit=10)

        assert len(history) >= 2

    def test_get_evaluation(self, engine, sample_evidence):
        """Test get specific evaluation."""
        result = engine.evaluate_item(sample_evidence)
        retrieved = engine.get_evaluation(result.evaluation_id)

        assert retrieved is not None
        assert retrieved.evaluation_id == result.evaluation_id

    def test_get_evaluation_not_found(self, engine):
        """Test get non-existent evaluation."""
        retrieved = engine.get_evaluation("NONEXISTENT")
        assert retrieved is None

    def test_get_gate_statistics(self, engine, sample_evidence):
        """Test gate statistics."""
        engine.evaluate_item(sample_evidence)
        engine.evaluate_item(sample_evidence)

        stats = engine.get_gate_statistics()

        assert len(stats) == 16
        for gate_id, stat in stats.items():
            assert "total" in stat
            assert "passed" in stat
            assert "avg_score" in stat
            assert "critical" in stat
            assert stat["total"] == 2  # Two evaluations


class TestGateEvaluationDetail:
    """Tests for GateEvaluationDetail dataclass."""

    def test_defaults(self):
        """Test default values."""
        detail = GateEvaluationDetail(
            gate_id="G1",
            gate_name="Test",
            laws=["LAW-001"],
            passed=True,
            score=1.0,
        )

        assert detail.details == {}
        assert detail.violations == []
        assert detail.warnings == []
        assert detail.critical is False
        assert detail.evaluated_at is not None

    def test_with_all_fields(self):
        """Test with all fields."""
        now = datetime.now(UTC)
        detail = GateEvaluationDetail(
            gate_id="G1",
            gate_name="Test",
            laws=["LAW-001"],
            passed=False,
            score=0.5,
            details={"key": "value"},
            violations=["violation1"],
            warnings=["warning1"],
            critical=True,
            evaluated_at=now,
        )

        assert detail.details == {"key": "value"}
        assert detail.violations == ["violation1"]
        assert detail.warnings == ["warning1"]
        assert detail.critical is True
        assert detail.evaluated_at == now


class TestGateEvaluationResult:
    """Tests for GateEvaluationResult dataclass."""

    def test_defaults(self):
        """Test default values."""
        result = GateEvaluationResult(
            item_id="TEST",
            item_type="EvidenceRecord",
            overall_passed=True,
            overall_score=1.0,
        )

        assert result.gate_details == {}
        assert result.evaluated_at is not None
        assert result.evaluation_id is not None
