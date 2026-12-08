# Evidence Packages

Evidence package structure, creation, and verification in UCIES.

## Overview

Every assessment produces an **Evidence Package** — a complete, cryptographically signed record of all evidence, gate results, and provenance for the assessment.

## Package Structure

```python
@dataclass
class EvidencePackage:
    assessment_id: str
    assessment_type: AssessmentType
    created_at: datetime
    evidence: list[EvidenceItem]
    gate_results: dict[GateId, GateResult]
    cross_domain_results: CrossDomainResult | None
    provenance_graph: ProvenanceGraph
    package_hash: str              # SHA-256 of entire package
    signature: str                 # Ed25519 signature
    signer_identity: str           # A4+ identity who signed
```

### EvidenceItem

```python
@dataclass
class EvidenceItem:
    evidence_id: str
    content: bytes
    content_hash: str              # SHA-256(content)
    epistemic_status: EpistemicStatus
    source_identity: CallerIdentity
    domain: str
    tags: list[str]
    derived_from: list[str]        # Parent evidence_ids
    supersedes_id: str | None
    tombstone: bool
    context_snapshot: ContextSnapshot | None
    assumptions: list[str] | None
    assumptions_declared: bool
    created_at: datetime
    retained_until: datetime       # 7 years per LAW-035
```

### GateResult

```python
@dataclass
class GateResult:
    gate_id: GateId
    passed: bool
    score: float
    evidence_ids: list[str]
    failure_mode: FailureMode | None
    law_violations: list[LawId]
    duration_ms: int
    details: dict
```

### CrossDomainResult

```python
@dataclass
class CrossDomainResult:
    skipped: bool
    reason: str | None
    imports_validated: list[DomainImport]
    contamination_detected: list[ContaminationFinding]
    coherence_score: float
```

### ProvenanceGraph

```python
@dataclass
class ProvenanceGraph:
    nodes: dict[str, ProvenanceNode]  # evidence_id -> node
    edges: list[ProvenanceEdge]       # derivation/supersession links
    roots: list[str]                  # Root evidence (no parents)
    leaves: list[str]                 # Leaf evidence (no children)
```

---

## Creation Process

### EvidencePackageBuilder

```python
class EvidencePackageBuilder:
    def __init__(self, assessment_id: str):
        self.assessment_id = assessment_id
        self.evidence_items: list[EvidenceItem] = []
        self.gate_results: dict[GateId, GateResult] = {}
        self.cross_domain_results: CrossDomainResult | None = None
        self.provenance_edges: list[ProvenanceEdge] = []
        self._started_at = datetime.utcnow()
    
    def add_evidence(self, item: EvidenceItem):
        self.evidence_items.append(item)
        # Track provenance
        for parent_id in item.derived_from:
            self.provenance_edges.append(ProvenanceEdge(
                from_id=parent_id,
                to_id=item.evidence_id,
                type="derivation"
            ))
        if item.supersedes_id:
            self.provenance_edges.append(ProvenanceEdge(
                from_id=item.supersedes_id,
                to_id=item.evidence_id,
                type="supersession"
            ))
    
    def add_gate_result(self, gate_id: GateId, result: GateResult):
        self.gate_results[gate_id] = result
    
    def set_cross_domain(self, result: CrossDomainResult):
        self.cross_domain_results = result
    
    def build(self, signer_identity: CallerIdentity) -> EvidencePackage:
        # Build provenance graph
        provenance = self._build_provenance_graph()
        
        # Create package without signature
        package = EvidencePackage(
            assessment_id=self.assessment_id,
            assessment_type=...,  # from context
            created_at=self._started_at,
            evidence=self.evidence_items,
            gate_results=self.gate_results,
            cross_domain_results=self.cross_domain_results,
            provenance_graph=provenance,
            package_hash="",  # computed below
            signature="",
            signer_identity=signer_identity.identity,
        )
        
        # Compute hash
        package.package_hash = self._compute_hash(package)
        
        # Sign with A4+ key
        package.signature = self._sign(package.package_hash, signer_identity)
        
        return package
    
    def _compute_hash(self, package: EvidencePackage) -> str:
        # Deterministic serialization
        data = json_dumps_deterministic({
            "assessment_id": package.assessment_id,
            "assessment_type": package.assessment_type.value,
            "created_at": package.created_at.isoformat(),
            "evidence": [e.to_dict() for e in package.evidence],
            "gate_results": {k.value: v.to_dict() for k, v in package.gate_results.items()},
            "cross_domain": package.cross_domain_results.to_dict() if package.cross_domain_results else None,
            "provenance": package.provenance_graph.to_dict(),
            "signer_identity": package.signer_identity,
        })
        return f"sha256:{sha256(data).hexdigest()}"
    
    def _sign(self, package_hash: str, signer: CallerIdentity) -> str:
        # Ed25519 signature using A4+ private key
        private_key = self.key_store.get_private_key(signer.identity)
        signature = private_key.sign(package_hash.encode())
        return f"ed25519:{signature.hex()}"
```

---

## Verification

### Package Verification

```python
async def verify_package(package: EvidencePackage) -> VerificationResult:
    """Verify evidence package integrity and authenticity."""
    
    # 1. Verify hash
    expected_hash = compute_package_hash(package)
    if package.package_hash != expected_hash:
        return VerificationResult(
            valid=False,
            reason="HASH_MISMATCH",
            details={"expected": expected_hash, "actual": package.package_hash}
        )
    
    # 2. Verify signature
    if not verify_signature(package.package_hash, package.signature, package.signer_identity):
        return VerificationResult(
            valid=False,
            reason="INVALID_SIGNATURE",
            details={"signer": package.signer_identity}
        )
    
    # 3. Verify signer authority (A4+)
    signer_authority = await identity_registry.get_authority(package.signer_identity)
    if signer_authority < AuthorityLevel.A4:
        return VerificationResult(
            valid=False,
            reason="INSUFFICIENT_SIGNER_AUTHORITY",
            details={"signer": package.signer_identity, "authority": signer_authority.value}
        )
    
    # 4. Verify all evidence hashes
    for item in package.evidence:
        if not verify_hash(item.content, item.content_hash):
            return VerificationResult(
                valid=False,
                reason="EVIDENCE_HASH_MISMATCH",
                details={"evidence_id": item.evidence_id}
            )
    
    # 5. Verify Merkle root
    merkle_root = compute_merkle_root(package.evidence)
    stored_root = await evidence_store.get_merkle_root(package.assessment_id)
    if merkle_root != stored_root:
        return VerificationResult(
            valid=False,
            reason="MERKLE_ROOT_MISMATCH",
            details={"computed": merkle_root, "stored": stored_root}
        )
    
    # 6. Verify provenance graph integrity
    if not verify_provenance_graph(package.provenance_graph, package.evidence):
        return VerificationResult(
            valid=False,
            reason="PROVENANCE_GRAPH_INVALID"
        )
    
    return VerificationResult(valid=True)
```

### Individual Evidence Verification

```python
async def verify_evidence(evidence_id: str) -> EvidenceVerificationResult:
    """Verify single evidence item."""
    item = await evidence_store.get(evidence_id)
    if not item:
        return EvidenceVerificationResult(valid=False, reason="NOT_FOUND")
    
    # Check hash
    if not verify_hash(item.content, item.content_hash):
        return EvidenceVerificationResult(
            valid=False, 
            reason="HASH_MISMATCH",
            evidence_id=evidence_id
        )
    
    # Check tombstone
    if item.tombstone:
        return EvidenceVerificationResult(
            valid=True,
            reason="TOMBSTONED",
            evidence_id=evidence_id
        )
    
    # Check retention
    if item.retained_until < datetime.utcnow():
        return EvidenceVerificationResult(
            valid=False,
            reason="RETENTION_EXPIRED",
            evidence_id=evidence_id
        )
    
    return EvidenceVerificationResult(valid=True, evidence_id=evidence_id)
```

---

## Storage

### MEM-E Storage (EvidenceMemoryStore)

```python
class EvidenceMemoryStore:
    async def store_package(self, package: EvidencePackage):
        """Store full evidence package."""
        # Store each evidence item
        for item in package.evidence:
            await self.store_item(item)
        
        # Store package metadata
        await self.db.execute("""
            INSERT INTO evidence_packages 
            (assessment_id, package_hash, signature, signer_identity, created_at, data)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            package.assessment_id,
            package.package_hash,
            package.signature,
            package.signer_identity,
            package.created_at,
            json_dumps(package.to_dict())
        ))
        
        # Update Merkle tree
        await self._update_merkle_tree(package.assessment_id, package.evidence)
    
    async def get_package(self, assessment_id: str) -> EvidencePackage | None:
        row = await self.db.fetchone("""
            SELECT data FROM evidence_packages WHERE assessment_id = ?
        """, (assessment_id,))
        if row:
            return EvidencePackage.from_dict(json_loads(row["data"]))
        return None
    
    async def verify_all(self) -> VerificationReport:
        """Full integrity scan of all evidence."""
        all_items = await self.get_all()
        results = []
        for item in all_items:
            result = await verify_evidence(item.evidence_id)
            results.append(result)
        
        # Verify Merkle roots for all assessments
        merkle_results = await self.verify_all_merkle_roots()
        
        return VerificationReport(
            total_items=len(all_items),
            valid=sum(1 for r in results if r.valid),
            invalid=sum(1 for r in results if not r.valid),
            merkle_valid=merkle_results.valid,
            details=results
        )
```

---

## Package Formats

### JSON (Primary)
```json
{
  "assessment_id": "asm-abc123",
  "assessment_type": "FULL",
  "created_at": "2026-01-15T10:30:00Z",
  "evidence": [...],
  "gate_results": {...},
  "cross_domain_results": {...},
  "provenance_graph": {...},
  "package_hash": "sha256:abc123...",
  "signature": "ed25519:def456...",
  "signer_identity": "carol.steward:A4:ucies:governance:approve"
}
```

### CBOR (Compact Binary)
For high-volume storage/transit:
```python
import cbor2
cbor_data = cbor2.dumps(package.to_dict())
```

### Compressed (Storage)
```python
import zstd
compressed = zstd.compress(json_dumps(package.to_dict()).encode(), level=3)
```

---

## Retention & Lifecycle

| Phase | Duration | Action |
|-------|----------|--------|
| Active | Assessment + 30 days | Readily accessible |
| Archived | 7 years (LAW-035) | Compressed, cold storage |
| Expired | After 7 years | Tombstone, hash retained for audit |

### Retention Enforcement (CronJob)
```yaml
# Runs daily
schedule: "0 2 * * *"
job:
  - Find packages past retention
  - Compress to cold storage
  - Update retained_until
  - Keep package_hash for audit trail
```

---

## API

### Get Package
```bash
GET /api/v1/evidence-packages/{assessment_id}
Accept: application/json
```

Response: EvidencePackage JSON

### Verify Package
```bash
POST /api/v1/evidence-packages/{assessment_id}/verify
```

Response:
```json
{
  "valid": true,
  "checks": {
    "hash": true,
    "signature": true,
    "signer_authority": true,
    "evidence_hashes": true,
    "merkle_root": true,
    "provenance": true
  }
}
```

### List Packages
```bash
GET /api/v1/evidence-packages?assessment_type=FULL&from=2026-01-01&to=2026-01-31
```

---

## Metrics

| Metric | Type | Labels |
|--------|------|--------|
| `ucies_evidence_packages_total` | Counter | `result=created|verified|failed` |
| `ucies_evidence_package_size_bytes` | Histogram | — |
| `ucies_evidence_verification_duration_seconds` | Histogram | — |
| `ucies_merkle_root_verifications_total` | Counter | `result=pass|fail` |
