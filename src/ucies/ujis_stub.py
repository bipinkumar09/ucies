"""UJIS Integration Stub — interim implementation per ADR-002.

This stub provides the UCIES-side interface contract for UJIS integration.
Replace with real UJIS client when UCOS/UJIS repositories are supplied (ISS-021).

Exception Registry: EXC-XXXX (expiry: YYYY-MM-DD)
ADR Reference: ADR-002-ujis.md
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any


class UJISAuthorityLevel(StrEnum):
    """UJIS authority levels per spec §13 (A0–A7)."""

    A0_SYSTEM = "A0"  # Constitutional authority
    A1_DOMAIN = "A1"  # Domain owner (UJIS)
    A2_CAPABILITY = "A2"  # Capability owner
    A3_SERVICE = "A3"  # Service owner
    A4_RECOMMENDATION = "A4"  # Advisory only (pilot ceiling)
    A5_AUTHORISATION = "A5"  # Can authorise execution
    A6_EXECUTION = "A6"  # Can execute
    A7_EVOLUTION = "A7"  # Can propose evolution


@dataclass
class UJISIdentity:
    """UJIS identity token (stub)."""

    subject: str
    authority_level: UJISAuthorityLevel
    domain: str
    issued_at: datetime
    expires_at: datetime
    scopes: list[str]

    @classmethod
    def create_stub(cls, subject: str = "stub-user", domain: str = "ujis") -> UJISIdentity:
        """Create a stub identity for pilot testing."""
        warnings.warn(
            "Using UJIS stub identity — replace with real UJIS client per ADR-002",
            UserWarning,
            stacklevel=2,
        )
        now = datetime.now(UTC)
        return cls(
            subject=subject,
            authority_level=UJISAuthorityLevel.A4_RECOMMENDATION,
            domain=domain,
            issued_at=now,
            expires_at=now.replace(year=now.year + 1),
            scopes=["ujis:read", "ujis:write"],
        )


@dataclass
class UJISAuthorisationRequest:
    """Authorisation request to UJIS."""

    caller_identity: UJISIdentity
    resource: str
    action: str
    context: dict[str, Any]


@dataclass
class UJISAuthorisationResponse:
    """Authorisation response from UJIS."""

    authorised: bool
    authority_level: UJISAuthorityLevel
    reason: str
    conditions: list[str]
    expiry: datetime


class UJISClient:
    """UJIS integration client (stub implementation)."""

    def __init__(self, endpoint: str = "stub://ujis", api_key: str = "stub-key"):
        self.endpoint = endpoint
        self.api_key = api_key
        warnings.warn(
            f"UJISClient using stub endpoint {endpoint} — "
            "replace with real client when UCOS/UJIS repos available (ISS-021)",
            UserWarning,
            stacklevel=2,
        )

    def verify_identity(self, token: str) -> UJISIdentity:
        """Verify identity token with UJIS (stub: always returns stub identity)."""
        return UJISIdentity.create_stub()

    def request_authorisation(self, request: UJISAuthorisationRequest) -> UJISAuthorisationResponse:
        """Request authorisation from UJIS (stub: allows A4 and below)."""
        allowed = request.caller_identity.authority_level.value in {
            "A0",
            "A1",
            "A2",
            "A3",
            "A4",
        }
        msg = (
            "Stub authorisation — pilot scope A4 ceiling"
            if allowed
            else "Exceeds pilot authority ceiling (A4)"
        )
        return UJISAuthorisationResponse(
            authorised=allowed,
            authority_level=request.caller_identity.authority_level,
            reason=msg,
            conditions=["Replace with real UJIS authorisation per ADR-002"],
            expiry=request.caller_identity.expires_at,
        )

    def get_domain_knowledge(self, domain: str, scope: str) -> dict[str, Any]:
        """Retrieve domain knowledge from UJIS (stub: returns empty)."""
        warnings.warn(
            "UJIS domain knowledge retrieval not implemented — stub returns empty",
            UserWarning,
            stacklevel=2,
        )
        return {"domain": domain, "scope": scope, "knowledge": [], "stub": True}

    def register_knowledge(self, domain: str, knowledge: dict[str, Any]) -> str:
        """Register knowledge with UJIS (stub: returns fake ID)."""
        warnings.warn(
            "UJIS knowledge registration not implemented — stub returns fake ID",
            UserWarning,
            stacklevel=2,
        )
        return f"UJIS-REG-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}"


# Global stub instance (replace with DI in production)
_stub_client: UJISClient | None = None


def get_ujis_client() -> UJISClient:
    """Get UJIS client instance (stub)."""
    global _stub_client
    if _stub_client is None:
        _stub_client = UJISClient()
    return _stub_client


def set_ujis_client(client: UJISClient) -> None:
    """Set UJIS client instance (for testing or real implementation)."""
    global _stub_client
    _stub_client = client
