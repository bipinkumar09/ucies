"""License regression tests: models, generator, validator.

Covers src/ucies/license/ (models.py, generator.py, validator.py).

All tests are deterministic: Ed25519 key material is generated inside the
test via the cryptography library and passed as PEM strings, so no test
touches ~/.ucies or any file outside tmp_path.
"""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519

from ucies.license.generator import GenerationOptions, LicenseGenerator
from ucies.license.models import (
    LicenseFeatures,
    LicenseKey,
    LicenseStatus,
    LicenseTier,
)
from ucies.license.validator import LicenseValidator, ValidationResult


def _new_keypair() -> tuple[str, str]:
    """Generate a fresh Ed25519 keypair; returns (private_pem, public_pem)."""
    private = ed25519.Ed25519PrivateKey.generate()
    private_pem = private.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()
    public_pem = (
        private.public_key()
        .public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        .decode()
    )
    return private_pem, public_pem


def _make_key(generator: LicenseGenerator, **overrides) -> LicenseKey:
    opts = dict(
        tier=LicenseTier.ENTERPRISE,
        customer_name="Acme Corp",
        customer_email="admin@acme.example",
        customer_id="cust-acme-1",
        validity_days=365,
    )
    opts.update(overrides)
    return generator.generate(GenerationOptions(**opts))


# ---------------------------------------------------------------------------
# models.py
# ---------------------------------------------------------------------------


class TestLicenseFeatures:
    def test_default_features_all_off(self):
        f = LicenseFeatures()
        assert f.enterprise_sso is False
        assert f.embed_rights is False
        assert f.fips_crypto is False

    def test_enterprise_tier_features(self):
        f = LicenseFeatures.for_tier(LicenseTier.ENTERPRISE)
        assert f.enterprise_sso is True
        assert f.compliance_reports is True
        assert f.embed_rights is False  # OEM only
        assert f.fips_crypto is False  # Government only

    def test_oem_tier_features(self):
        f = LicenseFeatures.for_tier(LicenseTier.OEM)
        # Enterprise core features are granted to OEM as well.
        assert f.enterprise_sso is True
        assert f.compliance_reports is True
        assert f.priority_support is True
        assert f.embed_rights is True
        assert f.white_label is True
        # MSP/Government-only features stay off.
        assert f.multi_tenant_control_plane is False
        assert f.fips_crypto is False

    def test_msp_tier_features(self):
        f = LicenseFeatures.for_tier(LicenseTier.MSP)
        assert f.multi_tenant_control_plane is True
        assert f.sla_uptime is True
        assert f.embed_rights is False

    def test_government_tier_features(self):
        f = LicenseFeatures.for_tier(LicenseTier.GOVERNMENT)
        assert f.air_gapped_deployment is True
        assert f.fips_crypto is True
        assert f.source_escrow is True


class TestLicenseKey:
    def _key(self, **overrides) -> LicenseKey:
        now = datetime.now(UTC)
        defaults = dict(
            key_id="key-test-1",
            tier=LicenseTier.ENTERPRISE,
            customer_name="Acme",
            customer_email="a@b.c",
            customer_id="cust-1",
            issued_at=now - timedelta(days=1),
            expires_at=now + timedelta(days=30),
            features=LicenseFeatures.for_tier(LicenseTier.ENTERPRISE),
        )
        defaults.update(overrides)
        return LicenseKey(**defaults)

    def test_status_active_with_signature(self):
        key = self._key(signature="sig")
        assert key.status == LicenseStatus.ACTIVE
        assert key.is_expired is False

    def test_status_invalid_without_signature(self):
        assert self._key().status == LicenseStatus.INVALID

    def test_status_expired_when_past_expiry(self):
        now = datetime.now(UTC)
        key = self._key(
            signature="sig",
            issued_at=now - timedelta(days=10),
            expires_at=now - timedelta(days=1),
        )
        assert key.is_expired is True
        assert key.status == LicenseStatus.EXPIRED

    def test_days_remaining_floor_at_zero(self):
        now = datetime.now(UTC)
        key = self._key(expires_at=now - timedelta(days=5))
        assert key.days_remaining == 0

    def test_payload_is_deterministic_json(self):
        key = self._key(signature="")
        p1 = key.to_payload()
        p2 = key.to_payload()
        assert p1 == p2
        assert b'"tier":"enterprise"' in p1

    def test_string_roundtrip_preserves_fields(self):
        key = self._key(signature="abc123", metadata={"plan": "gold"})
        restored = LicenseKey.from_string(key.to_string())
        assert restored.key_id == key.key_id
        assert restored.tier == key.tier
        assert restored.customer_id == key.customer_id
        assert restored.signature == "abc123"
        assert restored.metadata == {"plan": "gold"}
        assert restored.features.enterprise_sso is True
        assert restored.expires_at == key.expires_at

    def test_from_string_rejects_bad_prefix(self):
        with pytest.raises(ValueError, match="Invalid license key format"):
            LicenseKey.from_string("NOTALICENSE-abc")

    def test_from_string_ignores_unknown_feature_keys(self):
        key = self._key(signature="x")
        text = key.to_string()
        # Unknown feature keys must not crash deserialisation.
        import base64
        import json

        raw = json.loads(base64.urlsafe_b64decode(text[6:] + "==").decode())
        raw["features"]["not_a_feature"] = True
        tampered = "UCIES-" + base64.urlsafe_b64encode(
            json.dumps(raw, sort_keys=True, separators=(",", ":")).encode()
        ).decode().rstrip("=")
        restored = LicenseKey.from_string(tampered)
        assert restored.key_id == key.key_id


# ---------------------------------------------------------------------------
# generator.py
# ---------------------------------------------------------------------------


class TestLicenseGenerator:
    def test_init_from_pem_and_roundtrip(self):
        private_pem, public_pem = _new_keypair()
        gen = LicenseGenerator(private_key_pem=private_pem)
        assert gen.get_public_key_pem() == public_pem

    def test_init_rejects_non_ed25519(self):
        # RSA key must be rejected.
        from cryptography.hazmat.primitives.asymmetric import rsa

        rsa_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        rsa_pem = rsa_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        ).decode()
        with pytest.raises(ValueError, match="Ed25519"):
            LicenseGenerator(private_key_pem=rsa_pem)

    def test_generate_signs_and_sets_tier_features(self):
        private_pem, _ = _new_keypair()
        gen = LicenseGenerator(private_key_pem=private_pem)
        key = _make_key(gen, tier=LicenseTier.GOVERNMENT)
        assert key.signature  # signed
        assert key.features.fips_crypto is True
        assert key.customer_id == "cust-acme-1"
        assert key.key_id.startswith("key-")

    def test_custom_features_override_tier_defaults(self):
        private_pem, _ = _new_keypair()
        gen = LicenseGenerator(private_key_pem=private_pem)
        key = _make_key(gen, custom_features={"white_label": True, "bogus_feature": True})
        assert key.features.white_label is True  # applied
        assert not hasattr(key.features, "bogus_feature")  # ignored safely

    def test_generate_string_and_file(self, tmp_path):
        private_pem, _ = _new_keypair()
        gen = LicenseGenerator(private_key_pem=private_pem)
        opts = GenerationOptions(customer_name="C", customer_email="c@d.e")
        text = gen.generate_to_file(opts, tmp_path / "license.lic")
        assert text.startswith("UCIES-")
        assert (tmp_path / "license.lic").read_text().strip() == text

    def test_save_keys_permissions(self, tmp_path):
        private_pem, public_pem = _new_keypair()
        gen = LicenseGenerator(private_key_pem=private_pem)
        priv_path = tmp_path / "private.pem"
        pub_path = tmp_path / "public.pem"
        gen.save_keys(priv_path, pub_path)
        assert priv_path.read_text() == private_pem
        assert pub_path.read_text() == public_pem
        assert oct(priv_path.stat().st_mode)[-3:] == "600"


# ---------------------------------------------------------------------------
# validator.py
# ---------------------------------------------------------------------------


class TestLicenseValidator:
    def _pair(self):
        private_pem, public_pem = _new_keypair()
        gen = LicenseGenerator(private_key_pem=private_pem)
        validator = LicenseValidator(public_key_pem=public_pem)
        return gen, validator

    def test_valid_key_passes(self):
        gen, validator = self._pair()
        key = _make_key(gen)
        result = validator.validate(key.to_string())
        assert result.valid is True
        assert result.license_key.key_id == key.key_id
        assert result.error is None

    def test_tampered_payload_fails_signature(self):
        gen, validator = self._pair()
        key = _make_key(gen, customer_name="Original")
        text = key.to_string()
        import base64
        import json

        raw = json.loads(base64.urlsafe_b64decode(text[6:] + "==").decode())
        raw["customer_name"] = "Mallory"  # tamper
        tampered = "UCIES-" + base64.urlsafe_b64encode(
            json.dumps(raw, sort_keys=True, separators=(",", ":")).encode()
        ).decode().rstrip("=")
        result = validator.validate(tampered)
        assert result.valid is False
        assert "signature" in result.error.lower()

    def test_key_signed_by_other_key_fails(self):
        gen_a, _ = self._pair()
        _, public_b = _new_keypair()
        validator_b = LicenseValidator(public_key_pem=public_b)
        key = _make_key(gen_a)
        result = validator_b.validate(key.to_string())
        assert result.valid is False
        assert "signature" in result.error.lower()

    def test_expired_key_fails(self):
        private_pem, public_pem = _new_keypair()
        gen = LicenseGenerator(private_key_pem=private_pem)
        validator = LicenseValidator(public_key_pem=public_pem)
        now = datetime.now(UTC)
        opts = GenerationOptions(customer_name="E", customer_email="e@f.g", validity_days=365)
        key = gen.generate(opts)
        key.expires_at = now - timedelta(days=1)
        # Re-serialise without re-signing: the expiry check happens before
        # signature verification.
        result = validator.validate(key.to_string())
        assert result.valid is False
        assert "expired" in result.error.lower()

    def test_garbage_string_fails_parse(self):
        _, validator = self._pair()
        result = validator.validate("totally-not-a-license")
        assert result.valid is False
        assert "parse" in result.error.lower()

    def test_validate_file(self, tmp_path):
        gen, validator = self._pair()
        key = _make_key(gen)
        key_file = tmp_path / "license.lic"
        key_file.write_text(key.to_string() + "\n")
        result = validator.validate_file(key_file)
        assert result.valid is True

    def test_expiring_soon_produces_warning(self):
        private_pem, public_pem = _new_keypair()
        gen = LicenseGenerator(private_key_pem=private_pem)
        validator = LicenseValidator(public_key_pem=public_pem)
        opts = GenerationOptions(customer_name="S", customer_email="s@t.u", validity_days=10)
        result = validator.validate(gen.generate_string(opts))
        assert result.valid is True
        assert any("expires in" in w for w in result.warnings)

    def test_init_rejects_non_ed25519_public_key(self):
        from cryptography.hazmat.primitives.asymmetric import rsa

        rsa_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        pub_pem = (
            rsa_key.public_key()
            .public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            )
            .decode()
        )
        with pytest.raises(ValueError, match="Ed25519"):
            LicenseValidator(public_key_pem=pub_pem)

    def test_check_feature(self):
        gen, validator = self._pair()
        key = _make_key(gen, tier=LicenseTier.MSP)
        assert validator.check_feature(key, "tenant_isolation") is True
        assert validator.check_feature(key, "fips_crypto") is False
        assert validator.check_feature(key, "nonexistent") is False

    def test_check_tier_ordering(self):
        gen, validator = self._pair()
        ent = _make_key(gen, tier=LicenseTier.ENTERPRISE)
        gov = _make_key(gen, tier=LicenseTier.GOVERNMENT)
        assert validator.check_tier(gov, LicenseTier.ENTERPRISE) is True
        assert validator.check_tier(ent, LicenseTier.MSP) is False
        assert validator.check_tier(gov, LicenseTier.GOVERNMENT) is True

    def test_get_entitlements_shape(self):
        gen, validator = self._pair()
        key = _make_key(gen)
        ent = validator.get_entitlements(key)
        assert ent["tier"] == "enterprise"
        assert ent["customer_id"] == "cust-acme-1"
        assert ent["features"]["enterprise_sso"] is True
        assert "fips_crypto" not in ent["features"]  # only enabled features
