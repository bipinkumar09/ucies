"""
License key data models for UCIES Ω∞ commercial licensing.
"""

import base64
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum


def _to_utc(dt: datetime) -> datetime:
    """Normalise a datetime to aware UTC (naive values are legacy, stored as UTC)."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


class LicenseTier(str, Enum):
    """Commercial license tiers."""

    ENTERPRISE = "enterprise"  # Tier 1: Enterprise Subscription
    OEM = "oem"  # Tier 2: OEM/Redistribution
    MSP = "msp"  # Tier 3: Managed Service Provider
    GOVERNMENT = "government"  # Tier 4: Government/Classified


class LicenseStatus(str, Enum):
    """License key status."""

    ACTIVE = "active"
    EXPIRED = "expired"
    REVOKED = "revoked"
    INVALID = "invalid"


@dataclass
class LicenseFeatures:
    """Feature flags for a license tier."""

    # Core features
    enterprise_sso: bool = False  # SAML/OIDC/LDAP
    advanced_rbac: bool = False  # Custom authority levels
    compliance_reports: bool = False  # SOX, HIPAA, GDPR, EU AI Act
    priority_support: bool = False  # 4hr P1, 1hr P0
    security_advisories: bool = False  # Early access
    upgrade_assistance: bool = False

    # Tier 2+ features
    embed_rights: bool = False  # Right to embed in commercial product
    redistribute_rights: bool = False  # Right to redistribute to end customers
    white_label: bool = False  # White-label branding
    custom_extensions: bool = False  # Custom gate/law extensions
    joint_gtm: bool = False  # Joint go-to-market support

    # Tier 3 features
    multi_tenant_control_plane: bool = False  # Multi-tenant control plane
    tenant_isolation: bool = False  # Dedicated databases per tenant
    automated_provisioning: bool = False  # Automated provisioning API
    usage_metering: bool = False  # Usage metering/billing integration
    sla_uptime: bool = False  # 99.9% uptime SLA

    # Tier 4 features
    air_gapped_deployment: bool = False  # Air-gapped deployment support
    fips_crypto: bool = False  # FIPS 140-2 validated crypto
    stig_containers: bool = False  # STIG-hardened containers
    custom_retention: bool = False  # Custom retention/classification
    on_premise_support: bool = False  # On-premise support engineering
    export_control: bool = False  # Export control compliance
    source_escrow: bool = False  # Source code escrow

    @classmethod
    def for_tier(cls, tier: LicenseTier) -> "LicenseFeatures":
        """Get default features for a license tier."""
        features = cls()

        if tier == LicenseTier.ENTERPRISE:
            features.enterprise_sso = True
            features.advanced_rbac = True
            features.compliance_reports = True
            features.priority_support = True
            features.security_advisories = True
            features.upgrade_assistance = True

        elif tier == LicenseTier.OEM:
            # All enterprise features
            features.enterprise_sso = True
            features.advanced_rbac = True
            features.compliance_reports = True
            features.priority_support = True
            features.security_advisories = True
            features.upgrade_assistance = True
            # OEM features
            features.embed_rights = True
            features.redistribute_rights = True
            features.white_label = True
            features.custom_extensions = True
            features.joint_gtm = True

        elif tier == LicenseTier.MSP:
            # All enterprise features
            features.enterprise_sso = True
            features.advanced_rbac = True
            features.compliance_reports = True
            features.priority_support = True
            features.security_advisories = True
            features.upgrade_assistance = True
            # MSP features
            features.multi_tenant_control_plane = True
            features.tenant_isolation = True
            features.automated_provisioning = True
            features.usage_metering = True
            features.sla_uptime = True

        elif tier == LicenseTier.GOVERNMENT:
            # All enterprise features
            features.enterprise_sso = True
            features.advanced_rbac = True
            features.compliance_reports = True
            features.priority_support = True
            features.security_advisories = True
            features.upgrade_assistance = True
            # Government features
            features.air_gapped_deployment = True
            features.fips_crypto = True
            features.stig_containers = True
            features.custom_retention = True
            features.on_premise_support = True
            features.export_control = True
            features.source_escrow = True

        return features


@dataclass
class LicenseKey:
    """
    Commercial license key for UCIES Ω∞.

    Format: UCIES-{TIER}-{CUSTOMER_ID}-{EXPIRY}-{SIGNATURE}
    Where SIGNATURE is Ed25519 signature of the payload.
    """

    # Key identification
    key_id: str  # Unique key identifier
    tier: LicenseTier

    # Customer info
    customer_name: str
    customer_email: str
    customer_id: str  # Internal customer ID

    # Validity
    issued_at: datetime
    expires_at: datetime
    max_domains: int = 10
    max_nodes: int = 100

    # Features
    features: LicenseFeatures = field(default_factory=LicenseFeatures)

    # Signature (Ed25519)
    signature: str = ""  # Base64-encoded signature

    # Metadata
    metadata: dict = field(default_factory=dict)

    @property
    def is_expired(self) -> bool:
        """Check if license has expired."""
        return _to_utc(datetime.now(UTC)) > self.expires_at

    @property
    def days_remaining(self) -> int:
        """Days until expiration."""
        delta = self.expires_at - _to_utc(datetime.now(UTC))
        return max(0, delta.days)

    @property
    def status(self) -> LicenseStatus:
        """Get current license status."""
        if self.is_expired:
            return LicenseStatus.EXPIRED
        if not self.signature:
            return LicenseStatus.INVALID
        return LicenseStatus.ACTIVE

    def to_payload(self) -> bytes:
        """Create the payload for signing (without signature)."""
        import json

        payload = {
            "key_id": self.key_id,
            "tier": self.tier.value,
            "customer_name": self.customer_name,
            "customer_email": self.customer_email,
            "customer_id": self.customer_id,
            "issued_at": self.issued_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
            "max_domains": self.max_domains,
            "max_nodes": self.max_nodes,
            "features": {k: v for k, v in self.features.__dict__.items() if v},
            "metadata": self.metadata,
        }
        return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()

    def to_string(self) -> str:
        """Serialize license key to string format."""
        import json

        data = {
            "key_id": self.key_id,
            "tier": self.tier.value,
            "customer_name": self.customer_name,
            "customer_email": self.customer_email,
            "customer_id": self.customer_id,
            "issued_at": self.issued_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
            "max_domains": self.max_domains,
            "max_nodes": self.max_nodes,
            "features": {k: v for k, v in self.features.__dict__.items() if v},
            "metadata": self.metadata,
            "signature": self.signature,
        }
        json_str = json.dumps(data, sort_keys=True, separators=(",", ":"))
        return f"UCIES-{base64.urlsafe_b64encode(json_str.encode()).decode().rstrip('=')}"

    @classmethod
    def from_string(cls, key_string: str) -> "LicenseKey":
        """Deserialize license key from string format."""
        import base64
        import json

        if not key_string.startswith("UCIES-"):
            raise ValueError("Invalid license key format")

        encoded = key_string[6:]  # Remove "UCIES-" prefix
        # Add padding if needed
        padding = 4 - len(encoded) % 4
        if padding != 4:
            encoded += "=" * padding

        json_bytes = base64.urlsafe_b64decode(encoded)
        data = json.loads(json_bytes)

        features = LicenseFeatures()
        for k, v in data.get("features", {}).items():
            if hasattr(features, k):
                setattr(features, k, v)

        return cls(
            key_id=data["key_id"],
            tier=LicenseTier(data["tier"]),
            customer_name=data["customer_name"],
            customer_email=data["customer_email"],
            customer_id=data["customer_id"],
            issued_at=_to_utc(datetime.fromisoformat(data["issued_at"])),
            expires_at=_to_utc(datetime.fromisoformat(data["expires_at"])),
            max_domains=data.get("max_domains", 10),
            max_nodes=data.get("max_nodes", 100),
            features=features,
            signature=data.get("signature", ""),
            metadata=data.get("metadata", {}),
        )
