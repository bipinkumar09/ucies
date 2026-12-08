# Gate Evaluation Engine

Core gate evaluation logic for UCIES CACA Gates.

## Module: `src/ucies/assessment/engine.py`

### Class: `GateEngine`

```python
class GateEngine:
    """Evaluates CACA gates with constitutional law mapping."""
    
    def __init__(
        self,
        law_enforcer: LawEnforcer,
        memory_stores: MemoryStores,
        evidence_store: EvidenceMemoryStore,
        knowledge_store: KnowledgeMemoryStore,
        domain_store: DomainMemoryStore,
        metrics: MetricsCollector,
    ):
        ...
```

### Gate Registry

Gates loaded from `registry/gates.yaml`:

```python
GATE_REGISTRY: dict[GateId, GateDefinition] = {
    GateId.G1: GateDefinition(
        id=GateId.G1,
        name="Provenance Chain",
        laws=["LAW-001", "LAW-002", "LAW-003"],
        critical=True,
        timeout_seconds=30,
        weight=1.0,
        evaluator=ProvenanceChainEvaluator,
    ),
    # ... all 16 gates
}
```

### Main Evaluation Method

```python
async def evaluate(
    self,
    gate_id: GateId,
    context: AssessmentContext,
) -> GateResult:
    """
    Evaluate a single gate.
    
    Steps:
    1. Load gate definition
    2. Instantiate evaluator
    3. Run evaluation with timeout
    4. Map results to law violations
    5. Return GateResult
    """
    definition = self.GATE_REGISTRY[gate_id]
    evaluator = definition.evaluator(self.dependencies)
    
    try:
        result = await asyncio.wait_for(
            evaluator.evaluate(context),
            timeout=definition.timeout_seconds,
        )
    except asyncio.TimeoutError:
        return GateResult(
            gate_id=gate_id,
            passed=False,
            score=0.0,
            failure_mode=FailureMode.TIMEOUT,
            law_violations=definition.laws,
            duration_ms=definition.timeout_seconds * 1000,
            details={"error": "Gate evaluation timeout"}
        )
    except Exception as e:
        return GateResult(
            gate_id=gate_id,
            passed=False,
            score=0.0,
            failure_mode=FailureMode.ENGINE_ERROR,
            law_violations=definition.laws,
            duration_ms=0,
            details={"error": str(e)}
        )
    
    # Map to law violations
    law_violations = self._map_to_laws(gate_id, result)
    
    return GateResult(
        gate_id=gate_id,
        passed=result.passed,
        score=result.score,
        evidence_ids=result.evidence_ids,
        failure_mode=result.failure_mode,
        law_violations=law_violations,
        duration_ms=result.duration_ms,
        details=result.details,
    )
```

---

## Gate Evaluators

Each gate has a dedicated evaluator class.

### G1: ProvenanceChainEvaluator

**Laws**: LAW-001, LAW-002, LAW-003  
**Critical**: Yes

```python
class ProvenanceChainEvaluator:
    async def evaluate(self, context: AssessmentContext) -> EvaluationResult:
        # 1. Get all evidence for assessment
        evidence = await self.evidence_store.get_by_assessment(context.assessment_id)
        
        # 2. Verify all have SHA-256 hashes
        for item in evidence:
            if not item.content_hash:
                return Failure(HASH_MISSING, f"Evidence {item.id} missing hash")
            if not verify_hash(item.content, item.content_hash):
                return Failure(INTEGRITY_FAILURE, f"Hash mismatch for {item.id}")
        
        # 3. Verify Merkle tree integrity
        merkle_root = await self.evidence_store.get_merkle_root(context.assessment_id)
        if not verify_merkle(evidence, merkle_root):
            return Failure(INTEGRITY_FAILURE, "Merkle root verification failed")
        
        # 4. Check identity continuity (LAW-002)
        identities = {e.source_identity for e in evidence}
        if not await self.identity_registry.verify_continuity(identities):
            return Failure(IDENTITY_BREACH, "Identity continuity violated")
        
        # 5. Check sovereign purpose (LAW-001)
        purposes = {e.metadata.get("sovereign_purpose") for e in evidence}
        if not all(purposes):
            return Failure(PURPOSE_VIOLATION, "Missing sovereign purpose declaration")
        
        # 6. Check epistemic status on all claims (LAW-003)
        for item in evidence:
            if not EpistemicStatus.is_valid(item.epistemic_status):
                return Failure(INVALID_STATUS, f"Invalid status: {item.epistemic_status}")
        
        return Success(score=1.0, evidence_ids=[e.id for e in evidence])
```

### G2: CrossDomainConsistencyEvaluator

**Laws**: LAW-004, LAW-005  
**Critical**: Yes

```python
class CrossDomainConsistencyEvaluator:
    async def evaluate(self, context: AssessmentContext) -> EvaluationResult:
        # 1. Extract cross-domain references from evidence
        cross_refs = extract_cross_domain_refs(context.evidence_package)
        
        # 2. Compare definitions across domains
        inconsistencies = []
        for ref in cross_refs:
            definitions = await self.knowledge_store.get_definitions(ref.concept)
            domains = set(d.domain for d in definitions)
            if len(domains) > 1:
                # Check epistemic status propagation (LAW-004)
                statuses = [d.epistemic_status for d in definitions]
                weakest = min(statuses, key=EPISTEMIC_WEAKNESS_ORDER.get)
                for d in definitions:
                    if d.epistemic_status != weakest:
                        inconsistencies.append(DefinitionDrift(
                            concept=ref.concept,
                            domain=d.domain,
                            expected=weakest,
                            actual=d.epistemic_status,
                        ))
        
        # 3. Check for illegal upgrades (LAW-005)
        for item in context.evidence_package.evidence:
            if item.supersedes_id:
                old = await self.evidence_store.get(item.supersedes_id)
                if EPISTEMIC_WEAKNESS_ORDER[item.epistemic_status] < EPISTEMIC_WEAKNESS_ORDER[old.epistemic_status]:
                    if not item.new_evidence_provided:
                        inconsistencies.append(IllegalUpgrade(
                            evidence_id=item.id,
                            old_status=old.epistemic_status,
                            new_status=item.epistemic_status,
                        ))
        
        if inconsistencies:
            return Failure(
                DEFINITION_DRIFT,
                f"Found {len(inconsistencies)} inconsistencies",
                details={"inconsistencies": inconsistencies}
            )
        
        return Success(score=1.0, evidence_ids=[])
```

### G3: ReproducibilityEvaluator

**Laws**: LAW-006, LAW-007  
**Critical**: Yes

```python
class ReproducibilityEvaluator:
    async def evaluate(self, context: AssessmentContext) -> EvaluationResult:
        # 1. Get computation specs from evidence
        computations = extract_computations(context.evidence_package)
        
        for comp in computations:
            # 2. Pin environment
            env = comp.environment_spec
            sandbox = await self.sandbox_pool.acquire(env)
            
            try:
                # 3. Execute in isolation
                result = await sandbox.execute(
                    code=comp.code,
                    inputs=comp.inputs,
                    seed=comp.seed,
                )
                
                # 4. Compare outputs bit-for-bit
                if result.output_hash != comp.expected_output_hash:
                    return Failure(
                        NON_DETERMINISTIC,
                        f"Computation {comp.id} output mismatch",
                        details={
                            "expected": comp.expected_output_hash,
                            "actual": result.output_hash,
                        }
                    )
                
                # 5. Verify evidence integrity (LAW-006)
                for ev_id in comp.evidence_ids:
                    if not await self.evidence_store.verify(ev_id):
                        return Failure(EVIDENCE_CORRUPT, f"Evidence {ev_id} corrupted")
                        
            finally:
                await self.sandbox_pool.release(sandbox)
        
        return Success(score=1.0, evidence_ids=[c.id for c in computations])
```

### G4: FalsifiabilityEvaluator

**Laws**: LAW-008, LAW-009  
**Critical**: No

```python
class FalsifiabilityEvaluator:
    async def evaluate(self, context: AssessmentContext) -> EvaluationResult:
        claims = extract_testable_claims(context.evidence_package)
        
        unfalsifiable = []
        ignored_counter = []
        
        for claim in claims:
            # Check falsification criteria specified
            if not claim.falsification_criteria:
                unfalsifiable.append(claim.id)
                continue
            
            # Check counter-evidence tracking (LAW-009)
            counter = await self.evidence_store.get_counter_evidence(claim.id)
            if counter and not claim.addresses_counter_evidence:
                ignored_counter.append(claim.id)
        
        if unfalsifiable or ignored_counter:
            score = 1.0 - (len(unfalsifiable) + len(ignored_counter)) / len(claims)
            return Partial(
                score=max(0.0, score),
                failure_mode=UNFALSIFIABLE if unfalsifiable else COUNTER_EVIDENCE_IGNORED,
                details={
                    "unfalsifiable": unfalsifiable,
                    "ignored_counter_evidence": ignored_counter,
                }
            )
        
        return Success(score=1.0, evidence_ids=[])
```

### G5: EpistemicIntegrityEvaluator

**Laws**: LAW-010, LAW-011  
**Critical**: Yes

```python
class EpistemicIntegrityEvaluator:
    async def evaluate(self, context: AssessmentContext) -> EvaluationResult:
        violations = []
        
        for item in context.evidence_package.evidence:
            # 1. Valid status (LAW-003)
            if not EpistemicStatus.is_valid(item.epistemic_status):
                violations.append(InvalidStatus(item.id, item.epistemic_status))
                continue
            
            # 2. Propagation check (LAW-004)
            if item.derived_from:
                parent_statuses = [
                    (await self.evidence_store.get(pid)).epistemic_status
                    for pid in item.derived_from
                ]
                expected = min(parent_statuses, key=EPISTEMIC_WEAKNESS_ORDER.get)
                if EPISTEMIC_WEAKNESS_ORDER[item.epistemic_status] < EPISTEMIC_WEAKNESS_ORDER[expected]:
                    violations.append(PropagationViolation(item.id, expected, item.epistemic_status))
            
            # 3. No hidden assumptions (LAW-011)
            if item.assumptions and not item.assumptions_declared:
                violations.append(HiddenAssumption(item.id, item.assumptions))
            
            # 4. No false completeness (LAW-019)
            if item.epistemic_status == "asserted" and not item.authority_source:
                violations.append(FalseCompleteness(item.id))
            
            # 5. Canonical uniqueness (LAW-032)
            if await self.knowledge_store.has_canonical(item.canonical_key, item.scope):
                existing = await self.knowledge_store.get_canonical(item.canonical_key, item.scope)
                if existing.knowledge_id != item.knowledge_id:
                    violations.append(DuplicateCanonical(item.id, existing.knowledge_id))
        
        if violations:
            return Failure(
                EPISTEMIC_VIOLATION,
                f"{len(violations)} epistemic violations",
                details={"violations": violations}
            )
        
        return Success(score=1.0, evidence_ids=[e.id for e in context.evidence_package.evidence])
```

### G6: MinimumEvidenceEvaluator

**Laws**: LAW-012, LAW-013  
**Critical**: Yes

```python
class MinimumEvidenceEvaluator:
    async def evaluate(self, context: AssessmentContext) -> EvaluationResult:
        # Group evidence by claim
        claims_evidence = group_by_claim(context.evidence_package.evidence)
        
        insufficient = []
        gaps = []
        
        for claim_id, evidence_list in claims_evidence.items():
            # Get claim's epistemic status
            claim = await self.get_claim(claim_id)
            status = claim.epistemic_status
            min_required = MIN_EVIDENCE_THRESHOLDS[status]
            
            # Count valid evidence
            valid_count = sum(1 for e in evidence_list if e.verified)
            
            if valid_count < min_required:
                insufficient.append(InsufficientEvidence(
                    claim_id=claim_id,
                    status=status,
                    required=min_required,
                    found=valid_count,
                ))
            
            # Gap analysis (LAW-013)
            required_types = REQUIRED_EVIDENCE_TYPES[status]
            found_types = {e.evidence_type for e in evidence_list}
            missing = required_types - found_types
            if missing:
                gaps.append(EvidenceGap(claim_id=claim_id, missing_types=list(missing)))
        
        if insufficient or gaps:
            return Failure(
                INSUFFICIENT_EVIDENCE,
                f"{len(insufficient)} claims below threshold, {len(gaps)} gaps",
                details={"insufficient": insufficient, "gaps": gaps}
            )
        
        return Success(score=1.0, evidence_ids=[e.id for e in context.evidence_package.evidence])
```

### G7: AuditTrailEvaluator

**Laws**: LAW-014, LAW-015  
**Critical**: Yes

```python
class AuditTrailEvaluator:
    async def evaluate(self, context: AssessmentContext) -> EvaluationResult:
        violations = []
        
        # 1. Check append-only audit log (LAW-026)
        audit_gaps = await self.decision_store.find_gaps(context.assessment_id)
        for gap in audit_gaps:
            violations.append(AuditGap(gap))
        
        # 2. Check supersession links (LAW-015)
        for item in context.evidence_package.evidence:
            if item.supersedes_id:
                if not await self.evidence_store.has_supersession_link(item.id, item.supersedes_id):
                    violations.append(MissingSupersession(item.id, item.supersedes_id))
        
        # 3. Responsibility separation (LAW-028)
        decisions = await self.decision_store.get_for_assessment(context.assessment_id)
        roles = {d.reviewer_identity for d in decisions}
        if len(roles) < 2 and len(decisions) > 1:
            violations.append(RoleViolation("Proposer and validator must be distinct"))
        
        # 4. Escalation path exists (LAW-029)
        if not await self.workflow_engine.has_escalation_path(context.assessment_id):
            violations.append(NoEscalationPath(context.assessment_id))
        
        if violations:
            return Failure(
                AUDIT_VIOLATION,
                f"{len(violations)} audit violations",
                details={"violations": violations}
            )
        
        return Success(score=1.0, evidence_ids=[])
```

### G8: CrossDomainCoherenceEvaluator

**Laws**: LAW-016, LAW-017  
**Critical**: Yes

```python
class CrossDomainCoherenceEvaluator:
    async def evaluate(self, context: AssessmentContext) -> EvaluationResult:
        # 1. Get domain imports
        imports = context.evidence_package.domain_imports
        
        contamination = []
        provenance_broken = []
        
        for imp in imports:
            # 2. Contamination check (LAW-016)
            result = await self.contamination_checker.check(imp.concept, imp.source_domain)
            if result.contaminated:
                contamination.append(ContaminationDetected(
                    concept=imp.concept,
                    source=imp.source_domain,
                    details=result.details,
                ))
            
            # 3. Provenance verification (LAW-017)
            if not await self.verify_provenance(imp):
                provenance_broken.append(ProvenanceBroken(imp.concept))
        
        if contamination or provenance_broken:
            return Failure(
                COHERENCE_VIOLATION,
                f"Contamination: {len(contamination)}, Provenance: {len(provenance_broken)}",
                details={"contamination": contamination, "provenance": provenance_broken}
            )
        
        return Success(score=1.0, evidence_ids=[])
```

### G9: ContextPreservationEvaluator

**Laws**: LAW-018, LAW-019  
**Critical**: Yes

```python
class ContextPreservationEvaluator:
    async def evaluate(self, context: AssessmentContext) -> EvaluationResult:
        violations = []
        
        for item in context.evidence_package.evidence:
            # 1. Context snapshot present (LAW-018)
            if not item.context_snapshot:
                violations.append(ContextMissing(item.id))
            
            # 2. No false completeness (LAW-019)
            if item.epistemic_status == "unknown" and item.claims_completeness:
                violations.append(FalseCompleteness(item.id))
            
            # 3. Scope limitation (LAW-021)
            if item.scope and not scope_allows(item.scope, context.caller_identity.scope):
                violations.append(ScopeExceeded(item.id, item.scope, context.caller_identity.scope))
        
        if violations:
            return Failure(
                CONTEXT_VIOLATION,
                f"{len(violations)} context violations",
                details={"violations": violations}
            )
        
        return Success(score=1.0, evidence_ids=[])
```

### G10: DomainScopeEnforcementEvaluator

**Laws**: LAW-020, LAW-021  
**Critical**: Yes

```python
class DomainScopeEnforcementEvaluator:
    async def evaluate(self, context: AssessmentContext) -> EvaluationResult:
        violations = []
        
        # 1. Caller scope validation (LAW-024)
        caller_scope = context.caller_identity.scope
        target_scope = context.target.scope
        
        if not scope_allows(caller_scope, target_scope):
            violations.append(ScopeExceeded(
                operation="assessment",
                caller_scope=caller_scope,
                target_scope=target_scope,
            ))
        
        # 2. Domain boundary enforcement (LAW-020)
        for item in context.evidence_package.evidence:
            if item.domain != context.target.domain:
                # Cross-domain requires gate validation
                if not await self.cross_domain_validator.is_authorized(
                    context.caller_identity,
                    item.domain,
                    context.target.domain
                ):
                    violations.append(UnauthorizedCrossDomain(
                        evidence_id=item.id,
                        from_domain=context.target.domain,
                        to_domain=item.domain,
                    ))
        
        # 3. Supersession links valid (LAW-015)
        for item in context.evidence_package.evidence:
            if item.supersedes_id:
                old = await self.evidence_store.get(item.supersedes_id)
                if old.domain != item.domain:
                    violations.append(CrossDomainSupersession(item.id, item.supersedes_id))
        
        if violations:
            return Failure(
                BOUNDARY_VIOLATION,
                f"{len(violations)} boundary violations",
                details={"violations": violations}
            )
        
        return Success(score=1.0, evidence_ids=[])
```

### G11: KnowledgeStateEvaluator

**Laws**: LAW-022, LAW-023  
**Critical**: Yes

```python
class KnowledgeStateEvaluator:
    async def evaluate(self, context: AssessmentContext) -> EvaluationResult:
        violations = []
        
        for item in context.evidence_package.knowledge_items:
            # 1. Valid state (13 states)
            if not KnowledgeState.is_valid(item.state):
                violations.append(InvalidState(item.id, item.state))
            
            # 2. Legal transition check (LAW-014)
            if item.previous_state:
                if not KnowledgeState.is_legal_transition(item.previous_state, item.state):
                    violations.append(IllegalTransition(
                        item.id, item.previous_state, item.state
                    ))
            
            # 3. Cross-domain consistency (LAW-022)
            if item.domain != context.target.domain:
                ref = await self.knowledge_store.get_canonical(item.canonical_key, item.scope)
                if ref and ref.epistemic_status != item.epistemic_status:
                    violations.append(InconsistentCrossDomain(
                        item.id, ref.epistemic_status, item.epistemic_status
                    ))
            
            # 4. Domain isolation (LAW-023)
            if item.state == KnowledgeState.EXTERNAL:
                # Must have passed G8/G9
                if not item.g8_validated or not item.g9_validated:
                    violations.append(IsolationBreach(item.id, "Import not validated"))
        
        if violations:
            return Failure(
                STATE_VIOLATION,
                f"{len(violations)} state violations",
                details={"violations": violations}
            )
        
        return Success(score=1.0, evidence_ids=[])
```

### G12: UncertaintyQuantificationEvaluator

**Laws**: LAW-024, LAW-025  
**Critical**: No

```python
class UncertaintyQuantificationEvaluator:
    async def evaluate(self, context: AssessmentContext) -> EvaluationResult:
        violations = []
        
        for item in context.evidence_package.claims_with_uncertainty:
            # 1. Bounds specified
            if not item.uncertainty_bounds:
                violations.append(NoUncertainty(item.id))
                continue
            
            # 2. Well-formed bounds
            bounds = item.uncertainty_bounds
            if not (isinstance(bounds, dict) and "lower" in bounds and "upper" in bounds):
                violations.append(MalformedBounds(item.id, bounds))
                continue
            
            if bounds["lower"] > bounds["upper"]:
                violations.append(MalformedBounds(item.id, "lower > upper"))
            
            # 3. Propagation check
            if item.derived_from:
                parent_bounds = [
                    (await self.get_claim(pid)).uncertainty_bounds
                    for pid in item.derived_from
                ]
                if not self._verify_propagation(parent_bounds, bounds):
                    violations.append(PropagationError(item.id))
        
        if violations:
            return Partial(
                score=max(0.0, 1.0 - len(violations) / len(context.evidence_package.claims_with_uncertainty)),
                failure_mode=UNCERTAINTY_VIOLATION,
                details={"violations": violations}
            )
        
        return Success(score=1.0, evidence_ids=[])
```

### G13: TemporalConsistencyEvaluator

**Laws**: LAW-026, LAW-027  
**Critical**: No

```python
class TemporalConsistencyEvaluator:
    async def evaluate(self, context: AssessmentContext) -> EvaluationResult:
        violations = []
        
        # 1. Chronological ordering
        events = context.evidence_package.temporal_events
        for i in range(1, len(events)):
            if events[i].timestamp < events[i-1].timestamp:
                violations.append(TemporalOrderViolation(
                    event_id=events[i].id,
                    previous_id=events[i-1].id,
                ))
        
        # 2. Retention policies (LAW-035)
        for item in context.evidence_package.evidence:
            if item.retained_until and item.retained_until < datetime.utcnow():
                violations.append(RetentionViolation(item.id, item.retained_until))
        
        # 3. No future-dating
        for item in context.evidence_package.evidence:
            if item.created_at > datetime.utcnow() + timedelta(minutes=5):
                violations.append(FutureDated(item.id, item.created_at))
        
        if violations:
            return Partial(
                score=max(0.0, 1.0 - len(violations) / len(events)),
                failure_mode=TEMPORAL_VIOLATION,
                details={"violations": violations}
            )
        
        return Success(score=1.0, evidence_ids=[])
```

### G14: EvidenceSufficiencyEvaluator

**Laws**: LAW-028, LAW-029  
**Critical**: Yes

```python
class EvidenceSufficiencyEvaluator:
    async def evaluate(self, context: AssessmentContext) -> EvaluationResult:
        # Aggregate all evidence
        all_evidence = context.evidence_package.evidence
        
        # 1. Collective sufficiency
        claims = extract_all_claims(context.evidence_package)
        insufficient = []
        
        for claim in claims:
            supporting = [e for e in all_evidence if e.supports_claim(claim.id)]
            if not self._is_collectively_sufficient(claim, supporting):
                insufficient.append(claim.id)
        
        # 2. Responsibility separation (LAW-028)
        decisions = await self.decision_store.get_for_assessment(context.assessment_id)
        proposers = {d.proposer for d in decisions if d.type == "PROPOSAL"}
        validators = {d.reviewer for d in decisions if d.type == "VALIDATION"}
        deciders = {d.reviewer for d in decisions if d.type == "DECISION"}
        
        role_violations = []
        if proposers & validators:
            role_violations.append("Proposer overlaps validator")
        if validators & deciders:
            role_violations.append("Validator overlaps decider")
        
        # 3. Escalation path (LAW-029)
        if not await self.workflow_engine.has_escalation_path(context.assessment_id):
            role_violations.append("No escalation path")
        
        if insufficient or role_violations:
            return Failure(
                INSUFFICIENT_EVIDENCE,
                f"Claims insufficient: {len(insufficient)}, Role violations: {len(role_violations)}",
                details={"insufficient_claims": insufficient, "role_violations": role_violations}
            )
        
        return Success(score=1.0, evidence_ids=[e.id for e in all_evidence])
```

### G15: GovernanceComplianceEvaluator

**Laws**: LAW-030, LAW-031  
**Critical**: Yes

```python
class GovernanceComplianceEvaluator:
    async def evaluate(self, context: AssessmentContext) -> EvaluationResult:
        # Check critical gate failures
        critical_gates = {GateId.G1, GateId.G5, GateId.G6, GateId.G7,
                          GateId.G11, GateId.G14, GateId.G15, GateId.G16}
        
        critical_failures = [
            r for r in context.gate_results.values()
            if r.gate_id in critical_gates and not r.passed
        ]
        
        if critical_failures:
            # Constitutional halt triggered (LAW-030)
            return Failure(
                CONSTITUTIONAL_HALT,
                f"Critical gates failed: {[g.gate_id.value for g in critical_failures]}",
                details={
                    "failed_gates": [g.gate_id.value for g in critical_failures],
                    "halt_triggered": True,
                    "min_authority_to_lift": "A5",
                }
            )
        
        # Halt transparency (LAW-031)
        halt_status = await self.halt_store.get_status()
        if halt_status.active and not halt_status.visible_to_callers:
            return Failure(
                HALT_OPAQUE,
                "Constitutional halt not transparent to callers",
                details={"halt_since": halt_status.since}
            )
        
        return Success(score=1.0, evidence_ids=[])
```

### G16: ConstitutionalAlignmentEvaluator

**Laws**: LAW-032, LAW-033  
**Critical**: Yes

```python
class ConstitutionalAlignmentEvaluator:
    async def evaluate(self, context: AssessmentContext) -> EvaluationResult:
        violations = []
        
        # 1. Canonical uniqueness (LAW-032)
        canonical_keys = {}
        for item in context.evidence_package.knowledge_items:
            key = (item.canonical_key, item.scope)
            if key in canonical_keys:
                violations.append(CanonicalViolation(
                    item_id=item.id,
                    duplicate_of=canonical_keys[key],
                    key=key,
                ))
            else:
                canonical_keys[key] = item.id
        
        # 2. Assessment supremacy (LAW-033)
        # Assessment results must supersede prior state
        if context.assessment_type != AssessmentType.REMEDIATION:
            prior_state = await self.get_prior_state(context.target)
            if prior_state and not context.supersedes_prior(prior_state):
                violations.append(SupremacyViolation(
                    assessment_id=context.assessment_id,
                    prior_state=prior_state,
                ))
        
        # 3. All laws satisfied (check law violations from other gates)
        all_law_violations = set()
        for result in context.gate_results.values():
            all_law_violations.update(result.law_violations)
        
        if all_law_violations:
            violations.append(LawViolation(list(all_law_violations)))
        
        # 4. Memory class isolation (LAW-034)
        if not await self.verify_isolation():
            violations.append(IsolationBreach("memory_classes", "Cross-class access detected"))
        
        if violations:
            return Failure(
                ALIGNMENT_VIOLATION,
                f"{len(violations)} alignment violations",
                details={"violations": violations}
            )
        
        return Success(score=1.0, evidence_ids=[])
```

---

## Evaluation Result Types

```python
@dataclass
class EvaluationResult:
    passed: bool
    score: float
    evidence_ids: list[str]
    failure_mode: FailureMode | None
    details: dict

@dataclass
class Success(EvaluationResult):
    passed: bool = True
    failure_mode: None = None

@dataclass
class Failure(EvaluationResult):
    passed: bool = False

@dataclass
class Partial(EvaluationResult):
    passed: bool = False  # Partial = not fully passed
```

---

## Metrics

```python
# Per-gate metrics
metrics.gate_evaluations_total.labels(gate_id=gate_id, result="pass|fail").inc()
metrics.gate_evaluation_duration_seconds.labels(gate_id=gate_id).observe(duration)
metrics.gate_failures_total.labels(gate_id=gate_id, failure_mode=failure_mode).inc()

# Law violation metrics
for law in law_violations:
    metrics.law_violations_total.labels(law_id=law).inc()
```
