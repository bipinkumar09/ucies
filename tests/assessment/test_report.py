"""Tests for Assessment Report Generator."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from ucies.assessment.cross_domain import (
    CrossDomainCheckType,
    CrossDomainValidationResult,
    ValidationStatus,
)
from ucies.assessment.engine import GateEvaluationDetail, GateEvaluationResult
from ucies.assessment.orchestrator import AssessmentResult, AssessmentStatus, AssessmentType
from ucies.assessment.package import EvidencePackage, PackageStatus, PackageType
from ucies.assessment.report import (
    AssessmentReport,
    AssessmentReportGenerator,
    ReportFormat,
    ReportType,
)
from ucies.caca_gates import EnforcementResult, GateEnforcementResult
from ucies.models import EvidenceRecord


class TestAssessmentReportGenerator:
    """Tests for AssessmentReportGenerator."""

    @pytest.fixture
    def generator(self):
        """Create generator instance."""
        return AssessmentReportGenerator()

    @pytest.fixture
    def sample_assessment_result(self):
        """Create sample assessment result."""
        return AssessmentResult(
            assessment_id="ASM-TEST-001",
            assessment_type=AssessmentType.FULL,
            status=AssessmentStatus.COMPLETED,
            overall_passed=True,
            gate_results={
                "ASM-TEST-001_123_G1": GateEnforcementResult(
                    gate_id="G1",
                    gate_name="Constitutional alignment",
                    passed=True,
                    enforcement_results=[
                        EnforcementResult("LAW-001", True, "Provenance chain complete")
                    ],
                    details={"provenance_complete": True},
                ),
                "ASM-TEST-001_123_G5": GateEnforcementResult(
                    gate_id="G5",
                    gate_name="Canonical ownership",
                    passed=True,
                    enforcement_results=[
                        EnforcementResult("LAW-033", True, "Epistemic status valid")
                    ],
                    details={"epistemic_status_valid": True},
                ),
            },
            items_assessed=1,
            gates_evaluated=16,
            started_at=datetime.now(UTC),
            completed_at=datetime.now(UTC),
        )

    @pytest.fixture
    def sample_gate_details(self):
        """Create sample gate evaluation details."""
        return {
            "G1": GateEvaluationDetail(
                gate_id="G1",
                gate_name="Provenance Chain",
                laws=["LAW-001", "LAW-002", "LAW-003"],
                passed=True,
                score=1.0,
                critical=True,
            ),
            "G5": GateEvaluationDetail(
                gate_id="G5",
                gate_name="Epistemic Integrity",
                laws=["LAW-010", "LAW-011"],
                passed=True,
                score=1.0,
                critical=True,
            ),
            "G2": GateEvaluationDetail(
                gate_id="G2",
                gate_name="Cross-Domain Consistency",
                laws=["LAW-004", "LAW-005"],
                passed=False,
                score=0.0,
                critical=False,
                violations=["Domain mismatch"],
            ),
        }

    @pytest.fixture
    def sample_evidence_package(self):
        """Create sample evidence package."""
        return EvidencePackage(
            package_id="PKG-TEST-001",
            package_type=PackageType.ASSESSMENT,
            status=PackageStatus.COMPLETE,
            primary_item_id="EVD-001",
            primary_item_type="evidence",
            evidence_records=[
                EvidenceRecord(
                    id="EVD-001",
                    source="test",
                    acquisition_method="manual",
                    epistemic_status="VERIFIED",
                    confidence=0.9,
                    supersession_links=[],
                    integrity_hash="abc",
                ),
            ],
            integrity_hash="hash123",
            created_at=datetime.now(UTC),
        )

    @pytest.fixture
    def sample_cross_domain_validation(self):
        """Create sample cross-domain validation."""
        return CrossDomainValidationResult(
            validation_id="XDV-TEST-001",
            status=ValidationStatus.VALID,
            source_domain="science",
            target_domain="engineering",
            item_id="EVD-001",
            item_type="EvidenceRecord",
            checks_performed=[CrossDomainCheckType.FULL],
            validated_at=datetime.now(UTC),
        )

    def test_generate_detailed_report(
        self, generator, sample_assessment_result, sample_gate_details
    ):
        """Test generating detailed report."""
        report = generator.generate(
            assessment_result=sample_assessment_result,
            report_type=ReportType.DETAILED,
            format=ReportFormat.MARKDOWN,
            generated_by="test-user",
            gate_details=sample_gate_details,
        )

        assert isinstance(report, AssessmentReport)
        assert report.report_type == ReportType.DETAILED
        assert report.format == ReportFormat.MARKDOWN
        assert report.assessment_id == "ASM-TEST-001"
        assert report.overall_status == AssessmentStatus.COMPLETED
        assert report.overall_passed is True
        assert "G1" in report.gate_summary
        assert "G5" in report.gate_summary
        assert "G2" in report.gate_summary
        assert report.gate_summary["G1"]["passed"] is True
        assert report.gate_summary["G2"]["passed"] is False
        # G2 is not critical, so it should be in warnings
        assert any("G2" in w for w in report.warnings)

    def test_generate_summary_report(self, generator, sample_assessment_result):
        """Test generating summary report."""
        report = generator.generate(
            assessment_result=sample_assessment_result,
            report_type=ReportType.SUMMARY,
            format=ReportFormat.MARKDOWN,
            generated_by="test-user",
        )

        assert report.report_type == ReportType.SUMMARY
        assert report.executive_summary != ""
        assert "PASSED" in report.executive_summary

    def test_generate_with_constitutional_halt(self, generator, sample_gate_details):
        """Test report with constitutional halt."""
        halted_result = AssessmentResult(
            assessment_id="ASM-TEST-002",
            assessment_type=AssessmentType.FULL,
            status=AssessmentStatus.HALTED,
            overall_passed=False,
            gate_results={},
            items_assessed=1,
            gates_evaluated=16,
            started_at=datetime.now(UTC),
            completed_at=datetime.now(UTC),
            constitutional_halt_triggered=True,
            error="LAW-030 triggered: Critical gate failure",
            review_required=True,
        )

        report = generator.generate(
            assessment_result=halted_result,
            report_type=ReportType.COMPLIANCE,
            format=ReportFormat.MARKDOWN,
            generated_by="test-user",
            gate_details=sample_gate_details,
        )

        assert report.constitutional_halt_triggered is True
        assert report.halt_reason == "LAW-030 triggered: Critical gate failure"
        assert report.review_required is True
        assert "Constitutional Halt" in report.executive_summary

    def test_generate_from_engine_result(self, generator, sample_gate_details):
        """Test generating report from engine result."""
        engine_result = GateEvaluationResult(
            item_id="EVD-001",
            item_type="EvidenceRecord",
            overall_passed=True,
            overall_score=0.95,
            gate_details=sample_gate_details,
            evaluation_id="EVAL-TEST-001",
        )

        report = generator.generate_from_engine_result(
            engine_result=engine_result,
            report_type=ReportType.GATE_ANALYSIS,
            format=ReportFormat.MARKDOWN,
            generated_by="test-user",
        )

        assert report.report_type == ReportType.GATE_ANALYSIS
        assert report.assessment_id == "ASM-EVAL-TEST-001"

    def test_render_markdown(self, generator, sample_assessment_result, sample_gate_details):
        """Test rendering report as Markdown."""
        report = generator.generate(
            assessment_result=sample_assessment_result,
            report_type=ReportType.DETAILED,
            format=ReportFormat.MARKDOWN,
            generated_by="test-user",
            gate_details=sample_gate_details,
        )

        markdown = generator.render(report)

        assert isinstance(markdown, str)
        assert "# Assessment Report" in markdown
        assert "ASM-TEST-001" in markdown
        assert "| Gate | Name | Passed | Score | Critical | Laws |" in markdown
        assert "Provenance Chain" in markdown

    def test_render_json(self, generator, sample_assessment_result, sample_gate_details):
        """Test rendering report as JSON."""
        report = generator.generate(
            assessment_result=sample_assessment_result,
            report_type=ReportType.DETAILED,
            format=ReportFormat.JSON,
            generated_by="test-user",
            gate_details=sample_gate_details,
        )

        json_str = generator.render(report)

        assert isinstance(json_str, str)
        assert '"report_id"' in json_str
        assert '"assessment_id": "ASM-TEST-001"' in json_str

    def test_render_yaml(self, generator, sample_assessment_result, sample_gate_details):
        """Test rendering report as YAML."""
        report = generator.generate(
            assessment_result=sample_assessment_result,
            report_type=ReportType.DETAILED,
            format=ReportFormat.YAML,
            generated_by="test-user",
            gate_details=sample_gate_details,
        )

        yaml_str = generator.render(report)

        assert isinstance(yaml_str, str)
        assert "report_id:" in yaml_str

    def test_render_html(self, generator, sample_assessment_result, sample_gate_details):
        """Test rendering report as HTML."""
        report = generator.generate(
            assessment_result=sample_assessment_result,
            report_type=ReportType.DETAILED,
            format=ReportFormat.HTML,
            generated_by="test-user",
            gate_details=sample_gate_details,
        )

        html = generator.render(report)

        assert isinstance(html, str)
        assert "<html>" in html
        assert "<body>" in html

    def test_gate_summary_includes_laws(
        self, generator, sample_assessment_result, sample_gate_details
    ):
        """Test gate summary includes law references."""
        report = generator.generate(
            assessment_result=sample_assessment_result,
            report_type=ReportType.DETAILED,
            format=ReportFormat.MARKDOWN,
            generated_by="test-user",
            gate_details=sample_gate_details,
        )

        assert report.gate_summary["G1"]["laws"] == ["LAW-001", "LAW-002", "LAW-003"]
        assert report.gate_summary["G5"]["laws"] == ["LAW-010", "LAW-011"]
        assert report.gate_summary["G1"]["critical"] is True
        assert report.gate_summary["G2"]["critical"] is False

    def test_get_report_history(self, generator, sample_assessment_result, sample_gate_details):
        """Test report history retrieval."""
        generator.generate(sample_assessment_result, gate_details=sample_gate_details)
        generator.generate(sample_assessment_result, gate_details=sample_gate_details)

        history = generator.get_report_history(limit=10)

        assert len(history) >= 2

    def test_get_report(self, generator, sample_assessment_result, sample_gate_details):
        """Test get specific report."""
        report = generator.generate(sample_assessment_result, gate_details=sample_gate_details)
        retrieved = generator.get_report(report.report_id)

        assert retrieved is not None
        assert retrieved.report_id == report.report_id


class TestAssessmentReport:
    """Tests for AssessmentReport dataclass."""

    def test_to_dict(self):
        """Test serialization to dictionary."""
        report = AssessmentReport(
            report_id="RPT-TEST-001",
            report_type=ReportType.DETAILED,
            format=ReportFormat.MARKDOWN,
            assessment_id="ASM-TEST-001",
            generated_by="test-user",
            executive_summary="Test summary",
            overall_status=AssessmentStatus.COMPLETED,
            overall_passed=True,
            overall_score=0.95,
            items_assessed=1,
            gates_evaluated=16,
        )

        d = report.to_dict()

        assert d["report_id"] == "RPT-TEST-001"
        assert d["report_type"] == "DETAILED"
        assert d["format"] == "MARKDOWN"
        assert d["assessment_id"] == "ASM-TEST-001"
        assert d["overall_status"] == "COMPLETED"
        assert d["overall_passed"] is True
        assert d["overall_score"] == 0.95

    def test_to_markdown(self):
        """Test Markdown rendering."""
        report = AssessmentReport(
            report_id="RPT-TEST-001",
            report_type=ReportType.DETAILED,
            format=ReportFormat.MARKDOWN,
            assessment_id="ASM-TEST-001",
            generated_by="test-user",
            executive_summary="Test summary",
            overall_status=AssessmentStatus.COMPLETED,
            overall_passed=True,
            overall_score=0.95,
            items_assessed=1,
            gates_evaluated=16,
            gate_summary={
                "G1": {
                    "name": "Provenance Chain",
                    "passed": True,
                    "score": 1.0,
                    "critical": True,
                    "laws": ["LAW-001"],
                },
            },
        )

        md = report.to_markdown()

        assert "# Assessment Report: RPT-TEST-001" in md
        assert "Test summary" in md
        assert "Provenance Chain" in md

    def test_to_json(self):
        """Test JSON rendering."""
        report = AssessmentReport(
            report_id="RPT-TEST-001",
            report_type=ReportType.DETAILED,
            format=ReportFormat.MARKDOWN,
            assessment_id="ASM-TEST-001",
            generated_by="test-user",
            executive_summary="Test summary",
            overall_status=AssessmentStatus.COMPLETED,
            overall_passed=True,
            overall_score=0.95,
            items_assessed=1,
            gates_evaluated=16,
        )

        json_str = report.to_json()

        assert isinstance(json_str, str)
        assert '"report_id": "RPT-TEST-001"' in json_str


class TestEnums:
    """Tests for enums."""

    def test_report_format(self):
        assert ReportFormat.JSON.value == "JSON"
        assert ReportFormat.MARKDOWN.value == "MARKDOWN"
        assert ReportFormat.HTML.value == "HTML"
        assert ReportFormat.YAML.value == "YAML"
        assert ReportFormat.TEXT.value == "TEXT"

    def test_report_type(self):
        assert ReportType.SUMMARY.value == "SUMMARY"
        assert ReportType.DETAILED.value == "DETAILED"
        assert ReportType.GATE_ANALYSIS.value == "GATE_ANALYSIS"
        assert ReportType.COMPLIANCE.value == "COMPLIANCE"
        assert ReportType.AUDIT.value == "AUDIT"
        assert ReportType.REVIEW.value == "REVIEW"
        assert ReportType.REMEDIATION.value == "REMEDIATION"
