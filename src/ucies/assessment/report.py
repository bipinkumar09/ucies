"""Assessment Report Generator - generates detailed assessment reports."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from ucies.assessment.cross_domain import CrossDomainValidationResult
from ucies.assessment.engine import GateEvaluationDetail, GateEvaluationResult
from ucies.assessment.orchestrator import AssessmentResult, AssessmentStatus
from ucies.assessment.package import EvidencePackage
from ucies.caca_gates import GateEnforcementResult


class ReportFormat(StrEnum):
    """Report output format."""

    JSON = "JSON"
    MARKDOWN = "MARKDOWN"
    HTML = "HTML"
    YAML = "YAML"
    TEXT = "TEXT"


class ReportType(StrEnum):
    """Type of assessment report."""

    SUMMARY = "SUMMARY"  # Executive summary
    DETAILED = "DETAILED"  # Full technical details
    GATE_ANALYSIS = "GATE_ANALYSIS"  # Per-gate deep dive
    COMPLIANCE = "COMPLIANCE"  # Regulatory compliance
    AUDIT = "AUDIT"  # Audit trail
    REVIEW = "REVIEW"  # Reviewer workflow
    REMEDIATION = "REMEDIATION"  # Remediation plan


@dataclass
class AssessmentReport:
    """Complete assessment report."""

    report_id: str
    report_type: ReportType
    format: ReportFormat
    assessment_id: str
    generated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    generated_by: str = ""

    # Core content
    executive_summary: str = ""
    overall_status: AssessmentStatus = AssessmentStatus.PENDING
    overall_passed: bool = False
    overall_score: float = 0.0

    # Gate analysis
    gate_summary: dict[str, dict[str, Any]] = field(default_factory=dict)
    critical_failures: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    # Details
    items_assessed: int = 0
    gates_evaluated: int = 0
    evidence_packages: list[EvidencePackage] = field(default_factory=list)
    cross_domain_validations: list[CrossDomainValidationResult] = field(default_factory=list)

    # Constitutional status
    constitutional_halt_triggered: bool = False
    halt_reason: str | None = None
    review_required: bool = False

    # Metadata
    metadata: dict[str, Any] = field(default_factory=dict)
    raw_data: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Serialize report to dictionary."""
        return {
            "report_id": self.report_id,
            "report_type": self.report_type.value,
            "format": self.format.value,
            "assessment_id": self.assessment_id,
            "generated_at": self.generated_at.isoformat(),
            "generated_by": self.generated_by,
            "executive_summary": self.executive_summary,
            "overall_status": self.overall_status.value,
            "overall_passed": self.overall_passed,
            "overall_score": self.overall_score,
            "gate_summary": self.gate_summary,
            "critical_failures": self.critical_failures,
            "warnings": self.warnings,
            "items_assessed": self.items_assessed,
            "gates_evaluated": self.gates_evaluated,
            "evidence_packages": [p.to_dict() for p in self.evidence_packages],
            "cross_domain_validations": len(self.cross_domain_validations),
            "constitutional_halt_triggered": self.constitutional_halt_triggered,
            "halt_reason": self.halt_reason,
            "review_required": self.review_required,
            "metadata": self.metadata,
        }

    def to_markdown(self) -> str:
        """Render report as Markdown."""
        lines = [
            f"# Assessment Report: {self.report_id}",
            f"**Type:** {self.report_type.value} | **Format:** {self.format.value}",
            f"**Assessment ID:** {self.assessment_id}",
            f"**Generated:** {self.generated_at.isoformat()} by {self.generated_by}",
            "",
            "## Executive Summary",
            self.executive_summary or "No summary available.",
            "",
            "## Overall Status",
            f"- **Status:** {self.overall_status.value}",
            f"- **Passed:** {self.overall_passed}",
            f"- **Score:** {self.overall_score:.2%}",
            f"- **Items Assessed:** {self.items_assessed}",
            f"- **Gates Evaluated:** {self.gates_evaluated}",
            "",
        ]

        if self.constitutional_halt_triggered:
            lines.extend(
                [
                    "## ⚠️ Constitutional Halt",
                    f"**Reason:** {self.halt_reason or 'Unknown'}",
                    "",
                ]
            )

        if self.review_required:
            lines.extend(
                [
                    "## 📋 Review Required",
                    "This assessment requires A5+ authority review.",
                    "",
                ]
            )

        if self.critical_failures:
            lines.extend(
                [
                    "## Critical Failures",
                    *[f"- {failure}" for failure in self.critical_failures],
                    "",
                ]
            )

        if self.warnings:
            lines.extend(
                [
                    "## Warnings",
                    *[f"- {warning}" for warning in self.warnings],
                    "",
                ]
            )

        lines.extend(
            [
                "## Gate Summary",
                "| Gate | Name | Passed | Score | Critical | Laws |",
                "|------|------|--------|-------|----------|------|",
            ]
        )

        for gate_id, summary in self.gate_summary.items():
            lines.append(
                f"| {gate_id} | {summary.get('name', '')} | "
                f"{'✅' if summary.get('passed') else '❌'} | "
                f"{summary.get('score', 0):.2%} | "
                f"{'🔴' if summary.get('critical') else '⚪'} | "
                f"{', '.join(summary.get('laws', []))} |"
            )

        lines.extend(["", "---", "*Report generated by UCIES Ω∞ Assessment Pipeline*"])

        return "\n".join(lines)

    def to_json(self) -> str:
        """Render report as JSON."""
        import json

        return json.dumps(self.to_dict(), indent=2, default=str)


class AssessmentReportGenerator:
    """Generates assessment reports from assessment results.

    Responsibilities:
    - Generate reports in multiple formats (JSON, Markdown, HTML, YAML, Text)
    - Create executive summaries from detailed results
    - Produce gate-by-gate analysis
    - Include evidence package details
    - Track constitutional halt and review status
    - Support different report types for different audiences
    """

    GATE_NAMES = {
        "G1": "Provenance Chain",
        "G2": "Cross-Domain Consistency",
        "G3": "Reproducibility",
        "G4": "Falsifiability",
        "G5": "Epistemic Integrity",
        "G6": "Minimum Evidence Threshold",
        "G7": "Audit Trail Completeness",
        "G8": "Cross-Domain Coherence",
        "G9": "Context Preservation",
        "G10": "Domain/Scope Enforcement",
        "G11": "Knowledge State Integrity",
        "G12": "Uncertainty Quantification",
        "G13": "Temporal Consistency",
        "G14": "Evidence Sufficiency",
        "G15": "Governance Compliance",
        "G16": "Constitutional Alignment",
    }

    GATE_LAWS = {
        "G1": ["LAW-001", "LAW-002", "LAW-003"],
        "G2": ["LAW-004", "LAW-005"],
        "G3": ["LAW-006", "LAW-007"],
        "G4": ["LAW-008", "LAW-009"],
        "G5": ["LAW-010", "LAW-011"],
        "G6": ["LAW-012", "LAW-013"],
        "G7": ["LAW-014", "LAW-015"],
        "G8": ["LAW-016", "LAW-017"],
        "G9": ["LAW-018", "LAW-019"],
        "G10": ["LAW-020", "LAW-021"],
        "G11": ["LAW-022", "LAW-023"],
        "G12": ["LAW-024", "LAW-025"],
        "G13": ["LAW-026", "LAW-027"],
        "G14": ["LAW-028", "LAW-029"],
        "G15": ["LAW-030", "LAW-031"],
        "G16": ["LAW-032", "LAW-033"],
    }

    CRITICAL_GATES = {"G1", "G5", "G6", "G7", "G11", "G14", "G15", "G16"}

    def __init__(self):
        self._report_history: list[AssessmentReport] = []

    def generate(
        self,
        assessment_result: AssessmentResult,
        report_type: ReportType = ReportType.DETAILED,
        format: ReportFormat = ReportFormat.MARKDOWN,
        generated_by: str = "",
        gate_details: dict[str, GateEvaluationDetail] | None = None,
        evidence_packages: list[EvidencePackage] | None = None,
        cross_domain_validations: list[CrossDomainValidationResult] | None = None,
    ) -> AssessmentReport:
        """Generate assessment report from assessment result."""
        report_id = f"RPT-{uuid4().hex[:8]}"

        # Build gate summary
        gate_summary = self._build_gate_summary(assessment_result, gate_details)

        # Identify critical failures
        critical_failures = [
            f"{gate_id}: {detail.get('name', '')} - {detail.get('violations', ['Failed'])[0]}"
            for gate_id, detail in gate_summary.items()
            if not detail.get("passed") and gate_id in self.CRITICAL_GATES
        ]

        # Build warnings
        warnings = []
        for gate_id, detail in gate_summary.items():
            if not detail.get("passed") and gate_id not in self.CRITICAL_GATES:
                warnings.append(
                    f"{gate_id}: {detail.get('name', '')} - {detail.get('violations', ['Failed'])[0]}"
                )

        # Generate executive summary
        executive_summary = self._generate_executive_summary(
            assessment_result, gate_summary, critical_failures
        )

        report = AssessmentReport(
            report_id=report_id,
            report_type=report_type,
            format=format,
            assessment_id=assessment_result.assessment_id,
            generated_by=generated_by,
            executive_summary=executive_summary,
            overall_status=assessment_result.status,
            overall_passed=assessment_result.overall_passed,
            overall_score=self._calculate_overall_score(gate_summary),
            gate_summary=gate_summary,
            critical_failures=critical_failures,
            warnings=warnings,
            items_assessed=assessment_result.items_assessed,
            gates_evaluated=assessment_result.gates_evaluated,
            evidence_packages=evidence_packages or [],
            cross_domain_validations=cross_domain_validations or [],
            constitutional_halt_triggered=assessment_result.constitutional_halt_triggered,
            halt_reason=assessment_result.error
            if assessment_result.constitutional_halt_triggered
            else None,
            review_required=assessment_result.review_required,
            metadata={
                "assessment_type": assessment_result.assessment_type.value
                if hasattr(assessment_result.assessment_type, "value")
                else assessment_result.assessment_type,
                "started_at": assessment_result.started_at.isoformat(),
                "completed_at": assessment_result.completed_at.isoformat()
                if assessment_result.completed_at
                else None,
            },
            raw_data={
                "gate_results": {
                    k: {
                        "passed": v.passed,
                        "details": v.details if hasattr(v, "details") else {},
                        "violations": v.violations if hasattr(v, "violations") else [],
                        "warnings": v.warnings if hasattr(v, "warnings") else [],
                    }
                    for k, v in assessment_result.gate_results.items()
                }
            },
        )

        self._report_history.append(report)
        return report

    def generate_from_engine_result(
        self,
        engine_result: GateEvaluationResult,
        report_type: ReportType = ReportType.GATE_ANALYSIS,
        format: ReportFormat = ReportFormat.MARKDOWN,
        generated_by: str = "",
    ) -> AssessmentReport:
        """Generate report from gate evaluation engine result."""
        # Convert engine result to assessment result format
        assessment_result = AssessmentResult(
            assessment_id=f"ASM-{engine_result.evaluation_id}",
            assessment_type="EngineEvaluation",
            status=AssessmentStatus.COMPLETED
            if engine_result.overall_passed
            else AssessmentStatus.FAILED,
            overall_passed=engine_result.overall_passed,
            gate_results={},  # Not directly compatible
            items_assessed=1,
            gates_evaluated=len(engine_result.gate_details),
            started_at=engine_result.evaluated_at,
            completed_at=engine_result.evaluated_at,
        )

        return self.generate(
            assessment_result=assessment_result,
            report_type=report_type,
            format=format,
            generated_by=generated_by,
            gate_details=engine_result.gate_details,
        )

    def _build_gate_summary(
        self,
        assessment_result: AssessmentResult,
        gate_details: dict[str, GateEvaluationDetail] | None = None,
    ) -> dict[str, dict[str, Any]]:
        """Build per-gate summary from assessment results."""
        gate_summary = {}

        # Aggregate by gate ID from assessment results
        gate_aggregates: dict[str, list[GateEnforcementResult]] = {}
        for key, result in assessment_result.gate_results.items():
            # Extract gate ID from key (format: assessment_id_itemid_GATE)
            parts = key.split("_")
            gate_id = parts[-1] if parts else "UNKNOWN"
            if gate_id not in gate_aggregates:
                gate_aggregates[gate_id] = []
            gate_aggregates[gate_id].append(result)

        # Build summary for each gate
        for gate_id, results in gate_aggregates.items():
            passed_count = sum(1 for r in results if r.passed)
            total_count = len(results)
            avg_score = passed_count / total_count if total_count > 0 else 0.0
            all_passed = passed_count == total_count

            # Get detailed info if available
            detail = gate_details.get(gate_id) if gate_details else None

            gate_summary[gate_id] = {
                "name": self.GATE_NAMES.get(gate_id, gate_id),
                "passed": all_passed,
                "score": avg_score,
                "total_evaluations": total_count,
                "passed_evaluations": passed_count,
                "critical": gate_id in self.CRITICAL_GATES,
                "laws": self.GATE_LAWS.get(gate_id, []),
                "violations": detail.violations if detail else [],
                "warnings": detail.warnings if detail else [],
            }

        # Add any gates from details that weren't in results
        if gate_details:
            for gate_id, detail in gate_details.items():
                if gate_id not in gate_summary:
                    gate_summary[gate_id] = {
                        "name": self.GATE_NAMES.get(gate_id, gate_id),
                        "passed": detail.passed,
                        "score": detail.score,
                        "total_evaluations": 1,
                        "passed_evaluations": 1 if detail.passed else 0,
                        "critical": detail.critical,
                        "laws": detail.laws,
                        "violations": detail.violations,
                        "warnings": detail.warnings,
                    }

        return gate_summary

    def _calculate_overall_score(self, gate_summary: dict[str, dict[str, Any]]) -> float:
        """Calculate overall score from gate summaries."""
        if not gate_summary:
            return 0.0
        return sum(g.get("score", 0) for g in gate_summary.values()) / len(gate_summary)

    def _generate_executive_summary(
        self,
        assessment_result: AssessmentResult,
        gate_summary: dict[str, dict[str, Any]],
        critical_failures: list[str],
    ) -> str:
        """Generate executive summary text."""
        status = assessment_result.status.value
        passed = "PASSED" if assessment_result.overall_passed else "FAILED"

        # Handle both string and AssessmentType enum
        assessment_type_str = (
            assessment_result.assessment_type.value
            if hasattr(assessment_result.assessment_type, "value")
            else assessment_result.assessment_type
        )

        lines = [
            f"Assessment {assessment_result.assessment_id} ({assessment_type_str}) "
            f"completed with status: **{status}** ({passed}).",
            f"Evaluated {assessment_result.gates_evaluated} gate checks across "
            f"{assessment_result.items_assessed} items.",
        ]

        if assessment_result.overall_passed:
            lines.append("All constitutional gates passed. No critical violations detected.")
        else:
            lines.append(
                f"**{len(critical_failures)} critical gate failure(s)** detected requiring immediate attention."
            )
            if critical_failures:
                lines.append("Critical failures:")
                for failure in critical_failures[:5]:  # Limit to top 5
                    lines.append(f"  - {failure}")
                if len(critical_failures) > 5:
                    lines.append(f"  - ... and {len(critical_failures) - 5} more")

        if assessment_result.constitutional_halt_triggered:
            lines.append(
                f"**⚠️ Constitutional Halt Triggered**: {assessment_result.error or 'Unknown reason'}. "
                "All operations suspended pending A5+ review (LAW-030, LAW-036)."
            )

        if assessment_result.review_required:
            lines.append(
                "**📋 Review Required**: Assessment requires A5+ authority review before proceeding."
            )

        return " ".join(lines)

    def render(self, report: AssessmentReport) -> str:
        """Render report in specified format."""
        if report.format == ReportFormat.MARKDOWN:
            return report.to_markdown()
        elif report.format == ReportFormat.JSON:
            return report.to_json()
        elif report.format == ReportFormat.TEXT:
            return self._render_text(report)
        elif report.format == ReportFormat.YAML:
            return self._render_yaml(report)
        elif report.format == ReportFormat.HTML:
            return self._render_html(report)
        else:
            return report.to_markdown()

    def _render_text(self, report: AssessmentReport) -> str:
        """Render as plain text."""
        return report.to_markdown().replace("# ", "").replace("## ", "").replace("**", "")

    def _render_yaml(self, report: AssessmentReport) -> str:
        """Render as YAML."""
        import yaml

        return yaml.dump(report.to_dict(), default_flow_style=False, sort_keys=False)

    def _render_html(self, report: AssessmentReport) -> str:
        """Render as HTML."""
        md = report.to_markdown()
        # Simple markdown to HTML conversion
        html = md.replace("\n", "<br>")
        html = html.replace("# ", "<h1>").replace("## ", "<h2>")
        html = html.replace("**", "<strong>").replace("*", "<em>")
        return f"<html><body>{html}</body></html>"

    def get_report_history(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AssessmentReport]:
        """Get report generation history."""
        return self._report_history[offset : offset + limit]

    def get_report(self, report_id: str) -> AssessmentReport | None:
        """Get specific report by ID."""
        for report in self._report_history:
            if report.report_id == report_id:
                return report
        return None
