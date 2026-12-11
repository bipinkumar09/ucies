"""Evidence Package Builder - assembles evidence packages for assessment."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from ucies.interface import GovernedInterface
from ucies.models import AcquiredItem, EvidenceRecord, KnowledgeClaim


class PackageType(StrEnum):
    """Type of evidence package."""

    ASSESSMENT = "ASSESSMENT"  # For CACA assessment
    REVIEW = "REVIEW"  # For reviewer workflow
    AUDIT = "AUDIT"  # For audit trail
    CROSS_DOMAIN = "CROSS_DOMAIN"  # For cross-domain validation
    COMPLIANCE = "COMPLIANCE"  # For compliance reporting


class PackageStatus(StrEnum):
    """Package build status."""

    BUILDING = "BUILDING"
    COMPLETE = "COMPLETE"
    FAILED = "FAILED"
    INCOMPLETE = "INCOMPLETE"  # Missing required evidence


@dataclass
class EvidencePackage:
    """Complete evidence package for assessment or review."""

    package_id: str
    package_type: PackageType
    status: PackageStatus
    primary_item_id: str  # ID of the main item being assessed
    primary_item_type: str  # "evidence", "knowledge", "acquired"
    evidence_records: list[EvidenceRecord] = field(default_factory=list)
    supporting_claims: list[KnowledgeClaim] = field(default_factory=list)
    related_items: list[AcquiredItem] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    integrity_hash: str = ""
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None
    build_errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Serialize package to dictionary."""
        return {
            "package_id": self.package_id,
            "package_type": self.package_type.value,
            "status": self.status.value,
            "primary_item_id": self.primary_item_id,
            "primary_item_type": self.primary_item_type,
            "evidence_count": len(self.evidence_records),
            "supporting_claims_count": len(self.supporting_claims),
            "related_items_count": len(self.related_items),
            "metadata": self.metadata,
            "integrity_hash": self.integrity_hash,
            "created_at": self.created_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "build_errors": self.build_errors,
        }


class EvidencePackageBuilder:
    """Builds evidence packages by gathering related records.

    Responsibilities:
    - Fetch primary item (evidence, knowledge claim, or acquired item)
    - Trace provenance chain (G1) to find supporting evidence
    - Find cross-domain references (G2, G8)
    - Collect audit trail (G7)
    - Build package with integrity verification
    - Support different package types for different use cases
    """

    def __init__(self, interface: GovernedInterface | None = None):
        self.interface = interface or GovernedInterface()

    def build_package(
        self,
        primary_item_id: str,
        package_type: PackageType = PackageType.ASSESSMENT,
        caller_identity: str = "",
        authority_level: int = 0,
        max_depth: int = 5,
        include_cross_domain: bool = True,
        include_audit_trail: bool = True,
    ) -> EvidencePackage:
        """Build a complete evidence package for the primary item."""
        package = EvidencePackage(
            package_id=f"PKG-{uuid4().hex[:8]}",
            package_type=package_type,
            status=PackageStatus.BUILDING,
            primary_item_id=primary_item_id,
            primary_item_type="unknown",
        )

        try:
            # Fetch primary item and determine type
            primary_item = self._fetch_primary_item(primary_item_id, caller_identity)
            if not primary_item:
                package.status = PackageStatus.FAILED
                package.build_errors.append(f"Primary item not found: {primary_item_id}")
                return package

            package.primary_item_type = self._determine_item_type(primary_item)

            # Add primary item to appropriate collection
            if isinstance(primary_item, EvidenceRecord):
                package.evidence_records.append(primary_item)
            elif isinstance(primary_item, KnowledgeClaim):
                package.supporting_claims.append(primary_item)
            elif isinstance(primary_item, AcquiredItem):
                package.related_items.append(primary_item)

            # Trace provenance chain (G1)
            if max_depth > 0:
                self._trace_provenance(package, primary_item, caller_identity, max_depth)

            # Find cross-domain references (G2, G8)
            if include_cross_domain:
                self._find_cross_domain_refs(package, primary_item, caller_identity)

            # Collect audit trail (G7)
            if include_audit_trail:
                self._collect_audit_trail(package, primary_item, caller_identity)

            # Find related knowledge claims
            self._find_related_claims(package, primary_item, caller_identity)

            # Calculate integrity hash
            package.integrity_hash = self._calculate_integrity_hash(package)

            package.status = PackageStatus.COMPLETE
            package.completed_at = datetime.now(UTC)

        except Exception as e:
            package.status = PackageStatus.FAILED
            package.build_errors.append(str(e))

        return package

    def build_assessment_package(
        self,
        evidence_ids: list[str],
        caller_identity: str,
        authority_level: int = 0,
    ) -> EvidencePackage:
        """Build package for CACA assessment from multiple evidence records."""
        if not evidence_ids:
            raise ValueError("At least one evidence ID required")

        # Use first evidence as primary
        primary_id = evidence_ids[0]
        package = self.build_package(
            primary_item_id=primary_id,
            package_type=PackageType.ASSESSMENT,
            caller_identity=caller_identity,
            authority_level=authority_level,
        )

        # Add additional evidence records
        for eid in evidence_ids[1:]:
            result = self.interface.evidence_get(eid, caller_identity)
            if result.success and result.data:
                record = result.data.get("record")
                if record and isinstance(record, EvidenceRecord):
                    package.evidence_records.append(record)

        package.metadata["evidence_package"] = True
        package.metadata["total_evidence"] = len(package.evidence_records)
        package.integrity_hash = self._calculate_integrity_hash(package)

        return package

    def build_review_package(
        self,
        knowledge_claim_id: str,
        caller_identity: str,
        authority_level: int = 0,
    ) -> EvidencePackage:
        """Build package for A5+ reviewer workflow."""
        package = self.build_package(
            primary_item_id=knowledge_claim_id,
            package_type=PackageType.REVIEW,
            caller_identity=caller_identity,
            authority_level=authority_level,
            max_depth=10,  # Deeper trace for reviews
            include_cross_domain=True,
            include_audit_trail=True,
        )

        package.metadata["review_package"] = True
        package.metadata["authority_level"] = authority_level
        package.integrity_hash = self._calculate_integrity_hash(package)

        return package

    def build_audit_package(
        self,
        item_id: str,
        caller_identity: str,
        authority_level: int = 0,
    ) -> EvidencePackage:
        """Build package for audit trail (G7 compliance)."""
        package = self.build_package(
            primary_item_id=item_id,
            package_type=PackageType.AUDIT,
            caller_identity=caller_identity,
            authority_level=authority_level,
            max_depth=20,  # Full depth for audit
            include_cross_domain=True,
            include_audit_trail=True,
        )

        package.metadata["audit_package"] = True
        package.integrity_hash = self._calculate_integrity_hash(package)

        return package

    def _fetch_primary_item(
        self,
        item_id: str,
        caller_identity: str,
    ) -> EvidenceRecord | KnowledgeClaim | AcquiredItem | None:
        """Fetch primary item by trying all store types."""
        # Try evidence first
        result = self.interface.evidence_get(item_id, caller_identity)
        if result.success and result.data:
            record = result.data.get("record")
            if record:
                return record

        # Try knowledge
        result = self.interface.knowledge_get(item_id, caller_identity)
        if result.success and result.data:
            return result.data

        # Try working/episodic/semantic/procedural/utility
        for method_name in [
            "working_get",
            "episodic_get",
            "semantic_get",
            "procedural_get",
            "utility_get",
        ]:
            method = getattr(self.interface, method_name, None)
            if method:
                result = method(item_id, caller_identity)
                if result.success and result.data:
                    return result.data

        return None

    def _determine_item_type(self, item: Any) -> str:
        """Determine item type string."""
        if isinstance(item, EvidenceRecord):
            return "evidence"
        if isinstance(item, KnowledgeClaim):
            return "knowledge"
        if isinstance(item, AcquiredItem):
            return "acquired"
        return "unknown"

    def _trace_provenance(
        self,
        package: EvidencePackage,
        item: Any,
        caller_identity: str,
        max_depth: int,
    ) -> None:
        """Trace provenance chain via supersession_links and references."""
        visited = set()
        to_visit = []

        # Get initial links
        if isinstance(item, EvidenceRecord):
            to_visit.extend(item.supersession_links)
        elif hasattr(item, "supersession_links"):
            to_visit.extend(getattr(item, "supersession_links", []))

        depth = 0
        while to_visit and depth < max_depth:
            link_id = to_visit.pop(0)
            if link_id in visited:
                continue
            visited.add(link_id)

            result = self.interface.evidence_get(link_id, caller_identity)
            if result.success and result.data:
                record = result.data.get("record")
                if record and isinstance(record, EvidenceRecord):
                    package.evidence_records.append(record)
                    to_visit.extend(record.supersession_links)

            depth += 1

    def _find_cross_domain_refs(
        self,
        package: EvidencePackage,
        item: Any,
        caller_identity: str,
    ) -> None:
        """Find cross-domain references in item metadata."""
        domain = getattr(item, "domain", None) or (
            item.get("domain") if isinstance(item, dict) else None
        )
        scope = getattr(item, "scope", None) or (
            item.get("scope") if isinstance(item, dict) else None
        )

        if not domain:
            return

        # Search for items in other domains that reference this domain
        # This is a simplified version - full implementation would query cross-domain index
        package.metadata["cross_domain"] = {
            "source_domain": domain,
            "scope": scope,
            "references_found": 0,
        }

    def _collect_audit_trail(
        self,
        package: EvidencePackage,
        item: Any,
        caller_identity: str,
    ) -> None:
        """Collect audit trail for G7 compliance."""
        item_id = getattr(item, "id", None) or (item.get("id") if isinstance(item, dict) else None)

        if not item_id:
            return

        # Get audit log entries for this item
        # This would query the audit store - simplified here
        package.metadata["audit_trail"] = {
            "item_id": item_id,
            "entries_collected": 0,
            "complete": False,
        }

    def _find_related_claims(
        self,
        package: EvidencePackage,
        item: Any,
        caller_identity: str,
    ) -> None:
        """Find knowledge claims related to this item."""
        # Search for claims that reference this evidence/item
        # Simplified - would query knowledge store with reference filters
        package.metadata["related_claims"] = {
            "searched": True,
            "claims_found": len(package.supporting_claims),
        }

    def _calculate_integrity_hash(self, package: EvidencePackage) -> str:
        """Calculate integrity hash for the package."""
        import hashlib

        # Create deterministic hash from package contents
        content_parts = [
            package.package_id,
            package.primary_item_id,
            package.primary_item_type,
            str(len(package.evidence_records)),
            str(len(package.supporting_claims)),
            str(len(package.related_items)),
            package.created_at.isoformat(),
        ]

        # Add evidence IDs
        for ev in sorted(package.evidence_records, key=lambda x: x.id):
            content_parts.append(ev.id)
            content_parts.append(ev.integrity_hash)

        content = "|".join(content_parts)
        return hashlib.sha256(content.encode()).hexdigest()[:32]
