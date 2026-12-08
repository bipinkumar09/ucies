"""
License key generator for UCIES Ω∞ commercial licensing.

Generates Ed25519-signed license keys for commercial customers.
"""

import base64
import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519

from .models import LicenseFeatures, LicenseKey, LicenseTier


@dataclass
class GenerationOptions:
    """Options for license key generation."""

    tier: LicenseTier = LicenseTier.ENTERPRISE
    customer_name: str = ""
    customer_email: str = ""
    customer_id: str | None = None
    validity_days: int = 365
    max_domains: int = 10
    max_nodes: int = 100
    custom_features: dict | None = None
    metadata: dict | None = None
    key_id: str | None = None


class LicenseGenerator:
    """
    Generates UCIES Ω∞ commercial license keys.

    Uses Ed25519 private key to sign license keys.
    """

    def __init__(self, private_key_pem: str | None = None, private_key_path: Path | None = None):
        """
        Initialize generator with Ed25519 private key.

        Args:
            private_key_pem: PEM-encoded private key string
            private_key_path: Path to PEM-encoded private key file
        """
        if private_key_pem:
            self._private_key = serialization.load_pem_private_key(private_key_pem.encode(), password=None)
        elif private_key_path:
            with Path(private_key_path).open("rb") as f:
                self._private_key = serialization.load_pem_private_key(f.read(), password=None)
        else:
            self._private_key = self._load_or_generate_private_key()

        if not isinstance(self._private_key, ed25519.Ed25519PrivateKey):
            raise ValueError("Private key must be Ed25519")

        self._public_key = self._private_key.public_key()

    def _load_or_generate_private_key(self) -> ed25519.Ed25519PrivateKey:
        """Load existing private key or generate new one (for development)."""
        import os

        # Try environment variable first
        pem = os.environ.get("UCIES_LICENSE_PRIVATE_KEY")
        if pem:
            return serialization.load_pem_private_key(pem.encode(), password=None)

        # Try default file locations
        for path in [
            Path("/etc/ucies/license-private-key.pem"),
            Path.home() / ".ucies" / "license-private-key.pem",
            Path.cwd() / "license-private-key.pem",
        ]:
            if path.exists():
                with Path(path).open("rb") as f:
                    return serialization.load_pem_private_key(f.read(), password=None)

        # Development: check if there's a shared dev key
        dev_key_path = Path.home() / ".ucies" / "dev-license-private-key.pem"
        if dev_key_path.exists():
            with Path(dev_key_path).open("rb") as f:
                return serialization.load_pem_private_key(f.read(), password=None)

        # Generate and save shared dev key
        print("WARNING: Generating new development private key. Not for production use!")
        dev_key_path.parent.mkdir(parents=True, exist_ok=True)
        private_key = ed25519.Ed25519PrivateKey.generate()
        dev_key_path.write_bytes(
            private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption(),
            )
        )
        dev_key_path.chmod(0o600)
        return private_key

    def get_public_key_pem(self) -> str:
        """Get public key in PEM format for distribution."""
        return self._public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        ).decode()

    def get_private_key_pem(self) -> str:
        """Get private key in PEM format (keep secure!)."""
        return self._private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        ).decode()

    def save_keys(self, private_path: Path, public_path: Path) -> None:
        """Save key pair to files."""
        private_path.write_text(self.get_private_key_pem())
        private_path.chmod(0o600)
        public_path.write_text(self.get_public_key_pem())

    def generate(self, options: GenerationOptions) -> LicenseKey:
        """
        Generate a new license key.

        Args:
            options: Generation options

        Returns:
            Signed LicenseKey
        """
        now = datetime.utcnow()
        expires_at = now + timedelta(days=options.validity_days)

        # Generate customer ID if not provided
        customer_id = options.customer_id or f"cust-{secrets.token_hex(8)}"

        # Generate key ID if not provided
        key_id = options.key_id or f"key-{uuid.uuid4().hex[:16]}"

        # Get base features for tier
        features = LicenseFeatures.for_tier(options.tier)

        # Apply custom features
        if options.custom_features:
            for k, v in options.custom_features.items():
                if hasattr(features, k):
                    setattr(features, k, v)

        # Create license key
        license_key = LicenseKey(
            key_id=key_id,
            tier=options.tier,
            customer_name=options.customer_name,
            customer_email=options.customer_email,
            customer_id=customer_id,
            issued_at=now,
            expires_at=expires_at,
            max_domains=options.max_domains,
            max_nodes=options.max_nodes,
            features=features,
            metadata=options.metadata or {},
        )

        # Sign the license key
        payload = license_key.to_payload()
        signature = self._private_key.sign(payload)
        license_key.signature = base64.urlsafe_b64encode(signature).decode().rstrip("=")

        return license_key

    def generate_string(self, options: GenerationOptions) -> str:
        """Generate license key and return as string."""
        license_key = self.generate(options)
        return license_key.to_string()

    def generate_to_file(self, options: GenerationOptions, output_path: Path) -> str:
        """Generate license key and save to file."""
        key_string = self.generate_string(options)
        output_path.write_text(key_string + "\n")
        return key_string


# Global generator instance (lazy initialization)
_generator: LicenseGenerator | None = None


def get_generator() -> LicenseGenerator:
    """Get or create global generator instance."""
    global _generator
    if _generator is None:
        _generator = LicenseGenerator()
    return _generator


def generate_license_key(options: GenerationOptions) -> LicenseKey:
    """
    Convenience function to generate a license key.

    Args:
        options: Generation options

    Returns:
        Signed LicenseKey
    """
    return get_generator().generate(options)
