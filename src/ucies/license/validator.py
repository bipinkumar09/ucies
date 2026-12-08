"""
License key validator for UCIES Ω∞ commercial licensing.

Validates Ed25519-signed license keys and checks feature entitlements.
"""

import base64
from dataclasses import dataclass
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519

from .models import LicenseKey, LicenseStatus, LicenseTier


@dataclass
class ValidationResult:
    """Result of license key validation."""

    valid: bool
    license_key: LicenseKey | None = None
    error: str | None = None
    warnings: list = None

    def __post_init__(self):
        if self.warnings is None:
            self.warnings = []


class LicenseValidator:
    """
    Validates UCIES Ω∞ commercial license keys.

    Uses Ed25519 public key cryptography to verify license signatures.
    """

    def __init__(self, public_key_pem: str | None = None, public_key_path: Path | None = None):
        """
        Initialize validator with Ed25519 public key.

        Args:
            public_key_pem: PEM-encoded public key string
            public_key_path: Path to PEM-encoded public key file
        """
        if public_key_pem:
            self._public_key = serialization.load_pem_public_key(public_key_pem.encode())
        elif public_key_path:
            with Path(public_key_path).open("rb") as f:
                self._public_key = serialization.load_pem_public_key(f.read())
        else:
            # Default: load from package data or environment
            self._public_key = self._load_default_public_key()

        if not isinstance(self._public_key, ed25519.Ed25519PublicKey):
            raise ValueError("Public key must be Ed25519")

    def _load_default_public_key(self) -> ed25519.Ed25519PublicKey:
        """Load default public key from environment or package."""
        import os

        # Try environment variable first
        pem = os.environ.get("UCIES_LICENSE_PUBLIC_KEY")
        if pem:
            return serialization.load_pem_public_key(pem.encode())

        # Try default file locations
        for path in [
            Path("/etc/ucies/license-public-key.pem"),
            Path.home() / ".ucies" / "license-public-key.pem",
            Path.cwd() / "license-public-key.pem",
        ]:
            if path.exists():
                with Path(path).open("rb") as f:
                    return serialization.load_pem_public_key(f.read())

        # Development default: use shared dev key (matches generator)
        dev_key_path = Path.home() / ".ucies" / "dev-license-private-key.pem"
        if dev_key_path.exists():
            with Path(dev_key_path).open("rb") as f:
                private_key = serialization.load_pem_private_key(f.read(), password=None)
                return private_key.public_key()

        # Fallback: generate new (will not match any previously generated keys)
        print("WARNING: No shared dev key found. Generating new validator key. Not for production use!")
        dev_private_key = ed25519.Ed25519PrivateKey.generate()
        return dev_private_key.public_key()

    def validate(self, key_string: str) -> ValidationResult:
        """
        Validate a license key string.

        Args:
            key_string: License key in UCIES-{base64} format

        Returns:
            ValidationResult with validation status and parsed license key
        """
        warnings = []

        # Parse license key
        try:
            license_key = LicenseKey.from_string(key_string)
        except Exception as e:
            return ValidationResult(
                valid=False,
                error=f"Failed to parse license key: {e}",
                warnings=warnings,
            )

        # Check expiration
        if license_key.is_expired:
            return ValidationResult(
                valid=False,
                license_key=license_key,
                error=f"License expired on {license_key.expires_at.date()}",
                warnings=warnings,
            )

        # Check signature
        if not license_key.signature:
            return ValidationResult(
                valid=False,
                license_key=license_key,
                error="License key missing signature",
                warnings=warnings,
            )

        # Verify Ed25519 signature
        try:
            payload = license_key.to_payload()
            signature = base64.urlsafe_b64decode(license_key.signature + "==")
            self._public_key.verify(signature, payload)
        except InvalidSignature:
            return ValidationResult(
                valid=False,
                license_key=license_key,
                error="Invalid license key signature",
                warnings=warnings,
            )
        except Exception as e:
            return ValidationResult(
                valid=False,
                license_key=license_key,
                error=f"Signature verification failed: {e}",
                warnings=warnings,
            )

        # Check status
        if license_key.status != LicenseStatus.ACTIVE:
            return ValidationResult(
                valid=False,
                license_key=license_key,
                error=f"License status: {license_key.status.value}",
                warnings=warnings,
            )

        # Warn if expiring soon
        if license_key.days_remaining <= 30:
            warnings.append(f"License expires in {license_key.days_remaining} days")

        return ValidationResult(
            valid=True,
            license_key=license_key,
            warnings=warnings,
        )

    def validate_file(self, key_file: Path) -> ValidationResult:
        """Validate license key from file."""
        with Path(key_file).open() as f:
            key_string = f.read().strip()
        return self.validate(key_string)

    def check_feature(self, license_key: LicenseKey, feature: str) -> bool:
        """Check if license includes a specific feature."""
        return getattr(license_key.features, feature, False)

    def check_tier(self, license_key: LicenseKey, minimum_tier: LicenseTier) -> bool:
        """Check if license tier meets minimum requirement."""
        tier_order = [
            LicenseTier.ENTERPRISE,
            LicenseTier.OEM,
            LicenseTier.MSP,
            LicenseTier.GOVERNMENT,
        ]
        current_idx = tier_order.index(license_key.tier)
        minimum_idx = tier_order.index(minimum_tier)
        return current_idx >= minimum_idx

    def get_entitlements(self, license_key: LicenseKey) -> dict:
        """Get all entitlements for a valid license key."""
        return {
            "tier": license_key.tier.value,
            "customer_name": license_key.customer_name,
            "customer_id": license_key.customer_id,
            "expires_at": license_key.expires_at.isoformat(),
            "days_remaining": license_key.days_remaining,
            "max_domains": license_key.max_domains,
            "max_nodes": license_key.max_nodes,
            "features": {
                k: v for k, v in license_key.features.__dict__.items() if v
            },
        }


# Global validator instance (lazy initialization)
_validator: LicenseValidator | None = None


def get_validator() -> LicenseValidator:
    """Get or create global validator instance."""
    global _validator
    if _validator is None:
        _validator = LicenseValidator()
    return _validator


def validate_license_key(key_string: str) -> ValidationResult:
    """
    Convenience function to validate a license key.

    Args:
        key_string: License key in UCIES-{base64} format

    Returns:
        ValidationResult
    """
    return get_validator().validate(key_string)
