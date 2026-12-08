# Assessment Orchestrator

Core orchestration logic for UCIES assessments.

## Module: `src/ucies/assessment/orchestrator.py`

### Class: `AssessmentOrchestrator`

```python
class AssessmentOrchestrator:
    """Orchestrates end-to-end assessment lifecycle."""
    
    def __init__(
        self,
        gate_engine: GateEngine,
        evidence_builder: EvidencePackageBuilder,
        cross_domain_validator: CrossDomainValidator,
        report_generator: ReportGenerator,
        review_workflow: ReviewWorkflow,
        conditional_handler: ConditionalPassHandler,
        remediation_engine: RemediationEngine,
        halt_store: ConstitutionalHaltStore,
        identity_validator: CallerIdentityValidator,
    ):
        ...
```

### Main Entry Point

```python
async def run_assessment(
    self,
    request: AssessmentRequest,
    caller_identity: CallerIdentity,
) -> AssessmentResult:
    """
    Execute full assessment lifecycle.
    
    Flow:
    1. Validate caller identity (LAW-024)
    2. Check constitutional halt (LAW-030)
    3. Validate authority for assessment type
    4. Create AssessmentContext
    5. Initialize EvidencePackageBuilder
    6. Run gate evaluation (parallel)
    7. Run cross-domain validation
    8. Aggregate results
    9. Check constitutional halt trigger
    10. Generate evidence package
    11. Generate report
    12. Initiate review if needed
    13. Create remediation plan if failed
    14. Return AssessmentResult
    """
```

### Step-by-Step Implementation

#### 1. Identity Validation (LAW-024)
```python
async def _validate_identity(self, caller_identity: CallerIdentity) -> ValidationResult:
    # Parse X-Caller-Identity header
    # Format: identity:authority:scope
    # Validate authority level exists (A0-A7)
    # Validate scope format
    # Check identity registry (MEM-D)
    return ValidationResult(valid=True, authority=AuthorityLevel.A2, scope="...")
```

#### 2. Constitutional Halt Check (LAW-030, LAW-031)
```python
async def _check_halt(self) -> HaltStatus:
    if await self.halt_store.is_active():
        halt_info = await self.halt_store.get_info()
        # Return 503 with halt details
        raise ConstitutionalHaltError(
            reason=halt_info.reason,
            since=halt_info.since,
            min_authority_to_lift=AuthorityLevel.A5
        )
    return HaltStatus(active=False)
```

#### 3. Authority Validation
```python
async def _validate_authority(
    self, 
    caller: CallerIdentity, 
    assessment_type: AssessmentType
) -> bool:
    required = ASSESSMENT_AUTHORITY_MAP[assessment_type]
    if caller.authority < required:
        raise AuthorityError(f"Requires {required}, has {caller.authority}")
    # Scope check (LAW-021)
    if not self._scope_allows(caller.scope, assessment_type):
        raise ScopeError(f"Scope {caller.scope} doesn't allow {assessment_type}")
    return True
```

#### 4. Context Creation
```python
def _create_context(
    self,
    request: AssessmentRequest,
    caller: CallerIdentity,
) -> AssessmentContext:
    return AssessmentContext(
        assessment_id=uuid4(),
        assessment_type=request.type,
        caller_identity=caller,
        target=request.target,
        gates_to_run=request.gates or DEFAULT_GATES[request.type],
        evidence_package=EvidencePackageBuilder(assessment_id),
        constitutional_halt_checked=False,
        authority_validated=True,
        created_at=datetime.utcnow(),
        metadata=request.metadata or {},
    )
```

#### 5. Gate Evaluation (Parallel)
```python
async def _evaluate_gates(self, context: AssessmentContext) -> dict[GateId, GateResult]:
    # Determine gates to run
    gates = context.gates_to_run
    
    # Create evaluation tasks
    tasks = {
        gate_id: self.gate_engine.evaluate(gate_id, context)
        for gate_id in gates
    }
    
    # Execute in parallel
    results = await asyncio.gather(*tasks.values(), return_exceptions=True)
    
    # Handle exceptions
    gate_results = {}
    for gate_id, result in zip(tasks.keys(), results):
        if isinstance(result, Exception):
            gate_results[gate_id] = GateResult(
                gate_id=gate_id,
                passed=False,
                score=0.0,
                failure_mode=FailureMode.ENGINE_ERROR,
                law_violations=["LAW-030"],
                duration_ms=0,
                details={"error": str(result)}
            )
        else:
            gate_results[gate_id] = result
            context.evidence_builder.add_gate_result(gate_id, result)
    
    return gate_results
```

#### 6. Cross-Domain Validation
```python
async def _validate_cross_domain(self, context: AssessmentContext) -> CrossDomainResult:
    if context.assessment_type in {AssessmentType.FULL, AssessmentType.DOMAIN}:
        result = await self.cross_domain_validator.validate(context)
        context.evidence_builder.cross_domain_results = result
        return result
    return CrossDomainResult(skipped=True, reason="Not required for assessment type")
```

#### 7. Results Aggregation
```python
def _aggregate_results(
    self,
    gate_results: dict[GateId, GateResult],
) -> AggregatedResult:
    critical_failures = [
        r for r in gate_results.values()
        if r.gate_id in CRITICAL_GATES and not r.passed
    ]
    
    return AggregatedResult(
        overall_passed=all(r.passed for r in gate_results.values()),
        critical_failures=critical_failures,
        failed_gates=[r.gate_id for r in gate_results.values() if not r.passed],
        passed_gates=[r.gate_id for r in gate_results.values() if r.passed],
        gate_scores={r.gate_id: r.score for r in gate_results.values()},
        requires_review=len(critical_failures) > 0 or any(r.conditional for r in gate_results.values()),
        constitutional_halt_triggered=len(critical_failures) > 0,
    )
```

#### 8. Constitutional Halt Trigger (LAW-030)
```python
async def _check_and_trigger_halt(
    self,
    context: AssessmentContext,
    aggregated: AggregatedResult,
) -> HaltStatus:
    if aggregated.constitutional_halt_triggered:
        await self.halt_store.activate(
            assessment_id=context.assessment_id,
            reason=f"Critical gate failures: {[g.value for g in aggregated.failed_gates if g in CRITICAL_GATES]}",
            error_type="CRITICAL_GATE_FAILURE",
            caller_identity=context.caller_identity,
        )
        return HaltStatus(
            active=True,
            reason=...,
            since=datetime.utcnow(),
        )
    return HaltStatus(active=False)
```

#### 9. Evidence Package Creation
```python
async def _build_evidence_package(self, context: AssessmentContext) -> EvidencePackage:
    package = context.evidence_builder.build()
    
    # Store in MEM-E
    await self.evidence_store.store_package(package)
    
    # Emit metrics
    metrics.evidence_packages_created.inc()
    
    return package
```

#### 10. Report Generation
```python
async def _generate_report(
    self,
    context: AssessmentContext,
    aggregated: AggregatedResult,
    package: EvidencePackage,
) -> AssessmentReport:
    report = await self.report_generator.generate(
        assessment_id=context.assessment_id,
        assessment_type=context.assessment_type,
        gate_results=context.gate_results,
        aggregated=aggregated,
        evidence_package=package,
        caller_identity=context.caller_identity,
    )
    return report
```

#### 11. Review Workflow Initiation
```python
async def _initiate_review_if_needed(
    self,
    context: AssessmentContext,
    aggregated: AggregatedResult,
    halt_status: HaltStatus,
) -> Review | None:
    if halt_status.active:
        # Constitutional review - A7 escalation target
        return await self.review_workflow.create_review(
            assessment_id=context.assessment_id,
            priority=ReviewPriority.CONSTITUTIONAL,
            required_authority=AuthorityLevel.A5,
            escalation_target=AuthorityLevel.A7,
        )
    
    if aggregated.requires_review:
        # Standard review
        return await self.review_workflow.create_review(
            assessment_id=context.assessment_id,
            priority=ReviewPriority.STANDARD,
            required_authority=AuthorityLevel.A5,
            escalation_target=AuthorityLevel.A6,
        )
    
    return None
```

#### 12. Remediation Plan Creation
```python
async def _create_remediation_if_failed(
    self,
    context: AssessmentContext,
    aggregated: AggregatedResult,
) -> RemediationPlan | None:
    if aggregated.overall_passed:
        return None
    
    if context.assessment_type == AssessmentType.REMEDIATION:
        return None
    
    plan = await self.remediation_engine.generate_plan(
        assessment_id=context.assessment_id,
        failed_gates=aggregated.failed_gates,
        evidence_package=context.evidence_builder.build(),
    )
    
    # Request A4+ approval (LAW-027 ceiling)
    await self.remediation_workflow.request_approval(
        plan_id=plan.plan_id,
        required_authority=AuthorityLevel.A4,
    )
    
    return plan
```

### Configuration

```python
# Default gates by assessment type
DEFAULT_GATES = {
    AssessmentType.FULL: list(GateId),  # All 16
    AssessmentType.TARGETED: [],  # Configurable per request
    AssessmentType.RAPID: [
        GateId.G1, GateId.G5, GateId.G6, GateId.G7,
        GateId.G11, GateId.G14, GateId.G15, GateId.G16
    ],
    AssessmentType.DOMAIN: [
        GateId.G1, GateId.G2, GateId.G5, GateId.G8,
        GateId.G9, GateId.G10, GateId.G11, GateId.G16
    ],
    AssessmentType.REMEDIATION: [
        GateId.G1, GateId.G5, GateId.G6, GateId.G7,
        GateId.G11, GateId.G14, GateId.G15, GateId.G16
    ],
}

# Authority requirements by assessment type
ASSESSMENT_AUTHORITY_MAP = {
    AssessmentType.FULL: AuthorityLevel.A2,
    AssessmentType.TARGETED: AuthorityLevel.A1,
    AssessmentType.RAPID: AuthorityLevel.A1,
    AssessmentType.DOMAIN: AuthorityLevel.A2,
    AssessmentType.REMEDIATION: AuthorityLevel.A3,
}
```

### Error Handling

| Exception | HTTP Status | Description |
|-----------|-------------|-------------|
| `ConstitutionalHaltError` | 503 | Halt active, include halt details |
| `AuthorityError` | 403 | Insufficient authority level |
| `ScopeError` | 403 | Scope doesn't permit operation |
| `IdentityError` | 401 | Invalid/missing caller identity |
| `ValidationError` | 400 | Request validation failed |
| `EngineError` | 500 | Gate engine failure |
| `StorageError` | 500 | Memory layer failure |

### Metrics Emitted

```python
# In orchestrator
metrics.assessments_started.labels(type=type.value).inc()
metrics.assessment_duration_seconds.observe(duration)
metrics.assessments_completed.labels(result="pass" if passed else "fail").inc()

# On halt trigger
metrics.constitutional_halts_triggered.inc()

# On review creation
metrics.reviews_created.labels(priority=priority.value).inc()

# On remediation
metrics.remediation_plans_created.inc()
```

---

## Testing

```python
# Unit test example
async def test_orchestrator_full_assessment():
    orchestrator = create_test_orchestrator()
    
    request = AssessmentRequest(
        type=AssessmentType.FULL,
        target=AssessmentTarget(type="knowledge", id="kn-123"),
    )
    caller = CallerIdentity(identity="test", authority=AuthorityLevel.A2, scope="ucies:test")
    
    result = await orchestrator.run_assessment(request, caller)
    
    assert result.assessment_id is not None
    assert result.evidence_package is not None
    assert result.report is not None
    # Verify all 16 gates evaluated
    assert len(result.gate_results) == 16
```

---

## Integration Points

| Component | Interface | Purpose |
|-----------|-----------|---------|
| `GateEngine` | `evaluate(gate_id, context)` | Run individual gate |
| `EvidencePackageBuilder` | `add_evidence()`, `build()` | Collect evidence |
| `CrossDomainValidator` | `validate(context)` | G2/G8/G9 validation |
| `ReportGenerator` | `generate(...)` | Multi-format reports |
| `ReviewWorkflow` | `create_review(...)` | A5+ review process |
| `ConditionalPassHandler` | `handle(...)` | Conditional passes |
| `RemediationEngine` | `generate_plan(...)` | Remediation plans |
| `ConstitutionalHaltStore` | `is_active()`, `activate()` | Halt state |
| `CallerIdentityValidator` | `validate(header)` | LAW-024 enforcement |
