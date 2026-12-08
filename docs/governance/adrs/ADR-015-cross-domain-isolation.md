# ADR-015: Domain Isolation with Provenance-Gated Transfer

**Status**: Accepted
**Date**: 2025-09-01
**Deciders**: A6 Governance Board
**Consulted**: A5 Constitutional Officers, Architecture Team, Security Team

## Context

UCIES enforces **domain isolation** (LAW-016): knowledge from one domain cannot contaminate another without explicit provenance-gated transfer. Requirements:
- **Hard isolation**: Separate databases, separate gate evaluation
- **Controlled transfer**: Explicit provenance chain for cross-domain knowledge
- **Contamination detection**: G2 (Cross-Domain Consistency) and G8 (Cross-Domain Coherence)
- **Audit trail**: Every cross-domain operation logged

Options considered:
1. **Single database, logical domains** (row-level security)
2. **Separate databases, shared nothing** (max isolation)
3. **Shared database, separate schemas** (middle ground)
4. **Event-sourced** (domain events, projections)

## Decision

**Separate SQLite databases per domain** (MEM-U per domain) + **provenance-gated transfer API** for controlled cross-domain knowledge flow.

### Rationale

| Factor | Separate DBs | Single DB + RLS | Shared DB + Schemas | Event-Sourced |
|--------|--------------|-----------------|---------------------|---------------|
| **Isolation guarantee** | Physical | Logical | Logical | Logical |
| **Constitutional audit** | File-per-domain | Query filters | Schema perms | Event log |
| **Cross-domain transfer** | Explicit API | View/trigger | Stored proc | Event handler |
| **Contamination detection** | G2/G8 on transfer | Continuous | Continuous | Projection |
| **Operational complexity** | Medium (N DBs) | Low | Low | High |
| **Scaling** | Independent | Shared | Shared | Independent |

Physical isolation = constitutional guarantee (LAW-016).

## Consequences

### Positive
- **Zero contamination risk**: No shared storage = no accidental leaks
- **Explicit transfer**: Every cross-domain operation = API call with provenance
- **G2/G8 as gatekeepers**: Transfer triggers consistency/coherence checks
- **Domain autonomy**: Each domain manages its own MEM-U
- **Forensics**: Complete domain state = single file

### Negative
- **N databases**: More PVCs, more CronJobs
- **Transfer latency**: API call + gate evaluation
- **Schema evolution**: Per-domain migrations

### Neutral
- **Domain count**: Expected 10-50 domains per deployment
- **Transfer frequency**: Low (governed, not operational)

## Implementation

### Domain Registry (MEM-D)
```sql
CREATE TABLE domains (
    domain_id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'ACTIVE',  -- ACTIVE, ARCHIVED, SUSPENDED
    mem_u_pvc TEXT NOT NULL,  -- PVC name for this domain's MEM-U
    encryption_key_id TEXT NOT NULL,  -- Key ID in KMS
    retention_years INTEGER DEFAULT 1,
    UNIQUE(name)
);

CREATE TABLE domain_transfers (
    id TEXT PRIMARY KEY,
    source_domain TEXT NOT NULL REFERENCES domains(domain_id),
    target_domain TEXT NOT NULL REFERENCES domains(domain_id),
    knowledge_ids TEXT NOT NULL,  -- JSON array of knowledge IDs
    provenance_chain TEXT NOT NULL,  -- JSON serialized ProvenanceChain
    gate_g2_result TEXT,  -- PASSED/FAILED
    gate_g8_result TEXT,  -- PASSED/FAILED
    requested_by TEXT NOT NULL,
    requested_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    approved_by TEXT,  -- A3+ reviewer
    approved_at TIMESTAMP,
    executed_at TIMESTAMP,
    status TEXT NOT NULL DEFAULT 'PENDING',  -- PENDING, APPROVED, EXECUTING, COMPLETED, FAILED, REJECTED
    CHECK (source_domain != target_domain)
);
```

### Transfer API
```python
# POST /api/v1/domains/{source}/transfer
async def transfer_knowledge(
    source_domain: str,
    request: DomainTransferRequest,
    authority: AuthorityLevel = Depends(get_authority)
):
    validator.require_minimum(authority, AuthorityLevel.A2_ANALYST, "transfer_knowledge")
    
    # 1. Validate domains exist and active
    source = await domain_registry.get(source_domain)
    target = await domain_registry.get(request.target_domain)
    if not source or not target or source.status != 'ACTIVE' or target.status != 'ACTIVE':
        raise HTTPException(404, "Domain not found or inactive")
    
    # 2. Build provenance chain
    provenance = ProvenanceChain(
        source_domain=source_domain,
        target_domain=request.target_domain,
        knowledge_ids=request.knowledge_ids,
        transfer_reason=request.reason,
        requested_by=authority.identity_id,
        requested_at=datetime.utcnow(),
    )
    
    # 3. Create transfer record (PENDING)
    transfer = DomainTransfer(
        source_domain=source_domain,
        target_domain=request.target_domain,
        knowledge_ids=request.knowledge_ids,
        provenance_chain=provenance.to_json(),
        requested_by=authority.identity_id,
    )
    await store.insert_domain_transfer(transfer)
    
    # 4. Run G2 (Cross-Domain Consistency) - async
    g2_result = await gate_engine.run_g2_cross_domain_consistency(
        source_domain, request.target_domain, request.knowledge_ids
    )
    
    # 5. Run G8 (Cross-Domain Coherence) - async
    g8_result = await gate_engine.run_g8_cross_domain_coherence(
        source_domain, request.target_domain, request.knowledge_ids
    )
    
    # 6. Update transfer with gate results
    await store.update_transfer_gates(transfer.id, g2_result, g8_result)
    
    if g2_result.status == GateStatus.FAILED or g8_result.status == GateStatus.FAILED:
        await store.update_transfer_status(transfer.id, 'REJECTED')
        await audit_log.log_contamination_blocked(transfer.id, g2_result, g8_result)
        return DomainTransferResponse.rejected(transfer.id, g2_result, g8_result)
    
    # 7. Require A3+ approval for execution
    if g2_result.status == GateStatus.PASSED and g8_result.status == GateStatus.PASSED:
        await store.update_transfer_status(transfer.id, 'APPROVED')
        return DomainTransferResponse.approved(transfer.id, "Awaiting A3+ approval for execution")
```

### Transfer Execution (A3+)
```python
# POST /api/v1/domains/transfers/{transfer_id}/execute
async def execute_transfer(
    transfer_id: str,
    authority: AuthorityLevel = Depends(get_authority)
):
    validator.require_minimum(authority, AuthorityLevel.A3_REVIEWER, "execute_domain_transfer")
    
    transfer = await store.get_domain_transfer(transfer_id)
    if not transfer or transfer.status != 'APPROVED':
        raise HTTPException(400, "Transfer not approved or not found")
    
    await store.update_transfer_status(transfer_id, 'EXECUTING')
    
    try:
        # 1. Read knowledge from source MEM-U
        source_store = await get_domain_store(transfer.source_domain)
        knowledge_records = []
        for kid in json.loads(transfer.knowledge_ids):
            record = await source_store.get_knowledge(kid)
            if not record:
                raise ValueError(f"Knowledge {kid} not found in source domain")
            knowledge_records.append(record)
        
        # 2. Write to target MEM-U with provenance
        target_store = await get_domain_store(transfer.target_domain)
        for record in knowledge_records:
            # Add transfer provenance
            record.provenance.add_transfer(
                from_domain=transfer.source_domain,
                to_domain=transfer.target_domain,
                transfer_id=transfer_id,
                provenance_chain=json.loads(transfer.provenance_chain),
                gates_passed=['G2', 'G8'],
            )
            await target_store.append_knowledge(record)
        
        # 3. Mark complete
        await store.update_transfer_status(transfer_id, 'COMPLETED', executed_at=datetime.utcnow())
        await audit_log.log_domain_transfer_executed(transfer_id, len(knowledge_records))
        
        return DomainTransferResponse.executed(transfer_id, len(knowledge_records))
        
    except Exception as e:
        await store.update_transfer_status(transfer_id, 'FAILED')
        await audit_log.log_domain_transfer_failed(transfer_id, str(e))
        raise
```

### G2/G8 Gate Implementation
```python
# src/ucies/assessment/gates/g2_cross_domain_consistency.py
class G2CrossDomainConsistency(Gate):
    async def evaluate(self, ctx: EvidenceContext) -> GateResult:
        # For transfer: check that knowledge doesn't contradict target domain
        violations = []
        for kid in ctx.transfer_knowledge_ids:
            source_knowledge = await ctx.source_store.get_knowledge(kid)
            target_knowledge = await ctx.target_store.find_related(source_knowledge)
            
            for tk in target_knowledge:
                if self._contradicts(source_knowledge, tk):
                    violations.append(CrossDomainViolation(
                        source_id=kid,
                        target_id=tk.id,
                        contradiction_type=tk.contradiction_type,
                        severity=tk.severity,
                    ))
        
        return GateResult(
            gate_id="G2",
            status=GateStatus.FAILED if violations else GateStatus.PASSED,
            evidence_refs=[v.to_ref() for v in violations],
            metrics={"violations": len(violations)},
            details=f"Cross-domain consistency: {len(violations)} violations",
        )
```

### Contamination Detection (Continuous)
```python
# CronJob: runs daily, scans for undocumented cross-domain references
class ContaminationDetector:
    async def scan(self) -> list[ContaminationFinding]:
        findings = []
        for domain in await domain_registry.list_active():
            store = await get_domain_store(domain.domain_id)
            # Check for references to other domains without transfer record
            refs = await store.find_cross_domain_references()
            for ref in refs:
                if not await transfer_registry.exists(ref.source_domain, ref.target_domain, ref.knowledge_id):
                    findings.append(ContaminationFinding(
                        domain=domain.domain_id,
                        knowledge_id=ref.knowledge_id,
                        referenced_domain=ref.target_domain,
                        reference_type=ref.type,
                        detected_at=datetime.utcnow(),
                    ))
        return findings
```

## References
- LAW-016 (Cross-Domain Consistency/Coherence)
- [Cross-Domain Documentation](../../assessment/cross-domain.md)
- [Gate Engine: G2, G8](../../assessment/gate-engine.md)
- `k8s/base/domain-transfer-cronjob.yaml` (for contamination scan)