# ADR-010: Cryptographically Signed Evidence Packages

**Status**: Accepted
**Date**: 2025-06-15
**Deciders**: A6 Governance Board
**Consulted**: A5 Constitutional Officers, Cryptography Team, Assessment Team

## Context

Every CACA assessment produces an **evidence package** — an immutable, cryptographically signed artifact containing:
- All gate evaluation results
- Evidence references (content-addressed)
- Assessment metadata
- Governance decision
- Review records (if applicable)

Requirements:
- **Tamper-evident**: Any modification detectable
- **Non-repudiable**: Signer cannot deny creation
- **Verifiable offline**: No service dependency for verification
- **Long-term**: Valid for retention periods (7–10+ years)
- **Constitutional**: LAW-011, LAW-012, LAW-023, LAW-024

Options considered:
1. **JWS (RFC 7515)** with Ed25519
2. **COSE (RFC 9052)** with Ed25519
3. **Custom binary format** with Merkle tree
4. **W3C Verifiable Credentials** (VC-DM)
5. **Git-style commit objects** (hash + signature)

## Decision

**COSE_Sign1 (RFC 9052)** with Ed25519, CBOR-encoded payload, detached signature option.

### Rationale

| Factor | COSE_Sign1 | JWS | Custom | VC-DM | Git-style |
|--------|------------|-----|--------|-------|-----------|
| **Standard** | IETF RFC | IETF RFC | Proprietary | W3C | Git |
| **CBOR efficiency** | Native | JSON (base64) | Native | JSON-LD | Native |
| **Ed25519 support** | Yes | Yes | Yes | Yes | Yes |
| **Detached signature** | Yes | No (embedded) | Yes | No | Yes |
| **Streaming verification** | Yes | No | Yes | No | Yes |
| **Tooling** | Growing | Mature | None | Emerging | Git |
| **Constitutional fit** | High | Medium | High | Low | Medium |

COSE designed for constrained environments, fits UCIES append-only, offline-verifiable model.

## Consequences

### Positive
- **Standard compliance**: RFC 9052, IANA registries
- **Algorithm agility**: COSE headers support future algorithms
- **Detached signatures**: Evidence package stored separately from signature
- **Streaming verify**: Large packages verified without full memory load
- **CBOR efficiency**: ~30% smaller than JSON/JWS

### Negative
- **Less tooling**: Fewer libraries than JWS (mitigated: `cbor2`, `cose` Python libs)
- **Learning curve**: Team familiarity with JWS > COSE

### Neutral
- **Key format**: Raw Ed25519 keys (32 bytes), not PEM/JWK
- **Payload**: CBOR map with deterministic encoding (RFC 8949 Section 4.2.1)

## Implementation

### Package Structure
```python
# src/ucies/evidence/package.py
@dataclass
class EvidencePackage:
    # Header (protected)
    version: int = 1
    assessment_id: str
    assessment_type: AssessmentType
    started_at: datetime
    completed_at: datetime
    orchestrator_version: str
    
    # Gate results (unordered, keyed by gate_id)
    gate_results: dict[str, GateResult]
    
    # Evidence references (content-addressed: blake3-256)
    evidence_refs: dict[str, EvidenceRef]  # ref_id -> EvidenceRef
    
    # Governance
    governance_decision: GovernanceDecision | None = None
    review_records: list[ReviewRecord] = field(default_factory=list)
    remediation_plan: RemediationPlan | None = None
    
    # Constitutional
    constitutional_halt_triggered: bool = False
    laws_evaluated: list[str] = field(default_factory=list)  # LAW-XXX
    
    # Signature (added after CBOR encoding)
    # COSE_Sign1 structure:
    # protected: {alg: -8 (EdDSA), kid: <key-id>, created: <timestamp>}
    # unprotected: {}
    # payload: <CBOR(EvidencePackage)>
    # signature: <Ed25519 signature>

@dataclass
class EvidenceRef:
    ref_id: str
    content_hash: str  # blake3-256 hex
    memory_class: MemoryClass
    size_bytes: int
    created_at: datetime
```

### Signing
```python
# src/ucies/evidence/signer.py
class EvidenceSigner:
    def __init__(self, private_key: Ed25519PrivateKey, key_id: str):
        self.private_key = private_key
        self.key_id = key_id
    
    def sign(self, package: EvidencePackage) -> COSESign1:
        # 1. Deterministic CBOR encoding
        payload = cbor2.dumps(package, canonical=True)
        
        # 2. Protected header
        protected = {
            "alg": -8,  # EdDSA (IANA COSE Algorithms)
            "kid": self.key_id.encode(),
            "created": int(datetime.utcnow().timestamp()),
        }
        protected_b = cbor2.dumps(protected, canonical=True)
        
        # 3. Sig_structure (RFC 9052 Section 4.4)
        sig_structure = cbor2.dumps([
            "Signature1",
            protected_b,
            b"",  # external_aad
            payload,
        ], canonical=True)
        
        # 4. Sign
        signature = self.private_key.sign(sig_structure)
        
        # 5. Build COSE_Sign1
        return COSESign1(
            protected=protected_b,
            unprotected={},
            payload=payload,
            signature=signature,
        )
```

### Verification (Offline)
```python
# src/ucies/evidence/verifier.py
class EvidenceVerifier:
    def __init__(self, public_keys: dict[str, Ed25519PublicKey]):
        self.public_keys = public_keys
    
    def verify(self, cose_sign1: COSESign1) -> VerificationResult:
        # 1. Extract key
        protected = cbor2.loads(cose_sign1.protected)
        key_id = protected["kid"].decode()
        public_key = self.public_keys.get(key_id)
        if not public_key:
            return VerificationResult.failed("Unknown key ID")
        
        # 2. Reconstruct sig_structure
        sig_structure = cbor2.dumps([
            "Signature1",
            cose_sign1.protected,
            b"",
            cose_sign1.payload,
        ], canonical=True)
        
        # 3. Verify
        try:
            public_key.verify(cose_sign1.signature, sig_structure)
        except InvalidSignature:
            return VerificationResult.failed("Signature invalid")
        
        # 4. Decode payload
        package = cbor2.loads(cose_sign1.payload)
        
        # 5. Verify evidence refs (optional: fetch and hash)
        ...
        
        return VerificationResult.verified(package)
```

### Storage
- **Payload**: Stored in MEM-E (Evidence) as CBOR blob
- **Signature**: Stored in MEM-D (Decisions) with governance metadata
- **Index**: `evidence_packages` table in MEM-D with assessment_id, hash, key_id, created_at

## References
- [Evidence Packages Documentation](../../assessment/evidence-packages.md)
- LAW-011, LAW-012, LAW-023, LAW-024
- RFC 9052 (COSE), RFC 8949 (CBOR)
- [Registry: evidence-package-schema.yaml](../../../registry/evidence-package-schema.yaml)