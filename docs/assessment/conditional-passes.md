# Conditional Passes

Conditional pass handling with conditions, evidence requirements, and waivers.

## Module: `src/ucies/assessment/conditional.py`

### Class: `ConditionalPassHandler`

```python
class ConditionalPassHandler:
    """Manages conditional passes for assessments."""
    
    def __init__(
        self,
        decision_store: DecisionMemoryStore,
        evidence_store: EvidenceMemoryStore,
        notification_service: NotificationService,
        metrics: MetricsCollector,
    ):
        ...
```

---

## Conditional Pass Overview

A **Conditional Pass** allows an assessment to pass despite failures, provided specific conditions are met within a defined timeframe.

### When Granted
- Reviewer decision: `CONDITIONAL_PASS` (A5+ authority)
- Some gates failed but remediation is feasible
- Constitutional halt not triggered (or lifted)

### Structure

```python
@dataclass
class ConditionalPass:
    pass_id: str
    assessment_id: str
    review_id: str
    approver: CallerIdentity              # A5+ who approved
    conditions: list[Condition]           # Must be satisfied
    waivers: list[Waiver]                 # Temporary law/gate waivers
    evidence_requirements: list[EvidenceRequirement]  # New evidence needed
    deadline: datetime                    # Must complete by
    status: ConditionalPassStatus         # ACTIVE, SATISFIED, EXPIRED, REVOKED
    created_at: datetime
    satisfied_at: datetime | None
    verified_by: CallerIdentity | None
```

---

## Conditions

```python
@dataclass
class Condition:
    condition_id: str
    description: str                      # Human-readable
    gate_id: GateId | None                # Gate this addresses
    law_id: LawId | None                  # Law this addresses
    verification_method: VerificationMethod
    success_criteria: dict                # Measurable criteria
    deadline: datetime                    # Sub-deadline
    status: ConditionStatus               # PENDING, SATISFIED, FAILED
    evidence_ids: list[str]               # Evidence satisfying this
    verified_at: datetime | None
    verified_by: CallerIdentity | None
```

### Verification Methods

| Method | Code | Description |
|--------|------|-------------|
| **EVIDENCE_SUBMISSION** | `EVIDENCE_SUBMISSION` | New evidence submitted to MEM-E |
| **GATE_RE_EVALUATION** | `GATE_RE_EVALUATION` | Failed gate re-run |
| **EXTERNAL_VALIDATION** | `EXTERNAL_VALIDATION` | Third-party verification |
| **CODE_CHANGE** | `CODE_CHANGE` | Source code modification deployed |
| **CONFIG_CHANGE** | `CONFIG_CHANGE` | Configuration update |
| **MANUAL_ATTESTATION** | `MANUAL_ATTESTATION` | A4+ signed attestation |

### Example Conditions

```python
# Condition: Fix epistemic status propagation (G5 failure)
Condition(
    condition_id="cond-1",
    description="Fix epistemic status propagation for evidence ev-15",
    gate_id=GateId.G5,
    law_id="LAW-010",
    verification_method=VerificationMethod.GATE_RE_EVALUATION,
    success_criteria={
        "gate": "G5",
        "required_score": 1.0,
        "evidence_ids": ["ev-15"]
    },
    deadline=datetime.utcnow() + timedelta(days=7),
    status=ConditionStatus.PENDING,
)

# Condition: Submit missing evidence for G6
Condition(
    condition_id="cond-2",
    description="Submit 2 additional measured evidence items for claim cl-42",
    gate_id=GateId.G6,
    law_id="LAW-012",
    verification_method=VerificationMethod.EVIDENCE_SUBMISSION,
    success_criteria={
        "min_evidence_count": 2,
        "epistemic_status": "measured",
        "claim_id": "cl-42"
    },
    deadline=datetime.utcnow() + timedelta(days=14),
    status=ConditionStatus.PENDING,
)

# Condition: Deploy model fix for G3
Condition(
    condition_id="cond-3",
    description="Deploy reproducible model version with fixed seed",
    gate_id=GateId.G3,
    law_id="LAW-007",
    verification_method=VerificationMethod.CODE_CHANGE,
    success_criteria={
        "model_id": "model-xyz",
        "version": "v2.1.0",
        "reproducibility_verified": True
    },
    deadline=datetime.utcnow() + timedelta(days=30),
    status=ConditionStatus.PENDING,
)
```

---

## Waivers

```python
@dataclass
class Waiver:
    waiver_id: str
    type: WaiverType
    target: str                          # Law ID or Gate ID
    rationale: str
    granted_by: CallerIdentity           # A6+ required
    expires_at: datetime                 # Max 90 days
    conditions: list[str]                # Condition IDs this waiver covers
    status: WaiverStatus                 # ACTIVE, EXPIRED, REVOKED
```

### Waiver Types

| Type | Code | Authority Required | Max Duration |
|------|------|-------------------|--------------|
| **LAW_WAIVER** | `LAW_WAIVER` | A6 (Architect) | 90 days |
| **GATE_WAIVER** | `GATE_WAIVER` | A6 (Architect) | 90 days |
| **THRESHOLD_WAIVER** | `THRESHOLD_WAIVER` | A5 (Governor) | 30 days |

### Waiver Restrictions

- **Never** for critical gates (G1, G5, G6, G7, G11, G14, G15, G16)
- **Never** for LAW-030 (Constitutional Halt), LAW-036 (Review Supremacy)
- Must have explicit A6+ approval with rationale
- Automatically expire and require renewal

---

## Evidence Requirements

```python
@dataclass
class EvidenceRequirement:
    requirement_id: str
    description: str
    required_epistemic_status: EpistemicStatus
    min_count: int
    domain: str
    tags: list[str]
    deadline: datetime
    satisfied_by: list[str]  # Evidence IDs
    status: RequirementStatus
```

---

## Lifecycle

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    CONDITIONAL PASS LIFECYCLE                                │
└─────────────────────────────────────────────────────────────────────────────┘

  CREATE          ACTIVE           VERIFY           SATISFIED/EXPIRED
  ┌─────────┐    ┌─────────┐     ┌─────────┐     ┌─────────┐
  │Reviewer │    │Team     │     │Verifier │     │Final    │
  │approves │───►│works on │────►│checks   │────►│status   │
  │CONDITIONAL│  │conditions│    │evidence │     │recorded │
  │_PASS    │    │         │     │         │     │         │
  └─────────┘    └─────────┘     └─────────┘     └─────────┘
       │                                    │
       │         ┌──────────────────────────┘
       │         ▼
       │   ┌─────────────┐
       │   │  DEADLINE?  │
       │   └──────┬──────┘
       │          │
       │    ┌─────┴─────┐
       ▼    ▼           ▼
   EXPIRED  REVOKE   EXTEND
   (auto)  (A5+)     (A5+, max 1x)
```

---

## Creation

```python
async def create_conditional_pass(
    self,
    assessment_id: str,
    review_id: str,
    conditions: list[Condition],
    waivers: list[Waiver],
    evidence_requirements: list[EvidenceRequirement],
    approver: CallerIdentity,
) -> ConditionalPass:
    """Create conditional pass from review decision."""
    
    # Validate approver authority (A5+)
    if approver.authority < AuthorityLevel.A5:
        raise AuthorityError("Conditional pass requires A5+")
    
    # Validate no critical gate waivers
    for waiver in waivers:
        if waiver.type == WaiverType.GATE_WAIVER:
            if waiver.target in CRITICAL_GATES:
                raise WaiverError(f"Cannot waive critical gate: {waiver.target}")
        if waiver.type == WaiverType.LAW_WAIVER:
            if waiver.target in {"LAW-030", "LAW-036"}:
                raise WaiverError(f"Cannot waive constitutional law: {waiver.target}")
    
    # Validate waiver authority (A6+ for law/gate waivers)
    for waiver in waivers:
        if waiver.type in {WaiverType.LAW_WAIVER, WaiverType.GATE_WAIVER}:
            if waiver.granted_by.authority < AuthorityLevel.A6:
                raise AuthorityError(f"{waiver.type} requires A6+")
    
    # Create conditional pass
    pass_obj = ConditionalPass(
        pass_id=f"cp-{uuid4().hex[:8]}",
        assessment_id=assessment_id,
        review_id=review_id,
        approver=approver,
        conditions=conditions,
        waivers=waivers,
        evidence_requirements=evidence_requirements,
        deadline=max(c.deadline for c in conditions) if conditions else datetime.utcnow() + timedelta(days=30),
        status=ConditionalPassStatus.ACTIVE,
        created_at=datetime.utcnow(),
    )
    
    # Store in MEM-D
    await self.decision_store.store_conditional_pass(pass_obj)
    
    # Notify stakeholders
    await self.notification_service.notify_conditional_pass_created(pass_obj)
    
    # Start deadline monitor
    await self._start_deadline_monitor(pass_obj)
    
    # Emit metrics
    metrics.conditional_passes_created.inc()
    
    return pass_obj
```

---

## Verification

```python
async def verify_condition(
    self,
    pass_id: str,
    condition_id: str,
    verifier: CallerIdentity,
    evidence_ids: list[str],
) -> ConditionVerificationResult:
    """Verify a condition is satisfied."""
    
    pass_obj = await self.get_conditional_pass(pass_id)
    condition = pass_obj.get_condition(condition_id)
    
    if not condition:
        raise ValueError(f"Condition {condition_id} not found")
    
    if condition.status != ConditionStatus.PENDING:
        raise ValueError(f"Condition already {condition.status.value}")
    
    # Verify based on method
    if condition.verification_method == VerificationMethod.EVIDENCE_SUBMISSION:
        result = await self._verify_evidence_submission(condition, evidence_ids)
    elif condition.verification_method == VerificationMethod.GATE_RE_EVALUATION:
        result = await self._verify_gate_reevaluation(condition, evidence_ids)
    elif condition.verification_method == VerificationMethod.CODE_CHANGE:
        result = await self._verify_code_change(condition)
    else:
        result = await self._verify_manual_attestation(condition, verifier)
    
    if result.satisfied:
        condition.status = ConditionStatus.SATISFIED
        condition.evidence_ids = evidence_ids
        condition.verified_at = datetime.utcnow()
        condition.verified_by = verifier
    else:
        condition.status = ConditionStatus.FAILED
    
    # Update pass
    await self.decision_store.update_conditional_pass(pass_obj)
    
    # Check if all conditions satisfied
    if all(c.status == ConditionStatus.SATISFIED for c in pass_obj.conditions):
        await self._satisfy_pass(pass_obj, verifier)
    
    return result
```

---

## Deadline Handling

```python
async def _handle_deadline(self, pass_obj: ConditionalPass):
    """Handle conditional pass deadline."""
    
    if pass_obj.status != ConditionalPassStatus.ACTIVE:
        return
    
    unsatisfied = [c for c in pass_obj.conditions if c.status == ConditionStatus.PENDING]
    
    if unsatisfied:
        # Check for extension request
        extension = await self._check_extension_request(pass_obj)
        if extension:
            # Grant one-time extension (max 30 days)
            new_deadline = pass_obj.deadline + timedelta(days=30)
            pass_obj.deadline = new_deadline
            for c in unsatisfied:
                c.deadline = min(c.deadline + timedelta(days=30), new_deadline)
            await self.decision_store.update_conditional_pass(pass_obj)
            metrics.conditional_passes_extended.inc()
        else:
            # Expire
            pass_obj.status = ConditionalPassStatus.EXPIRED
            await self.decision_store.update_conditional_pass(pass_obj)
            
            # Trigger reassessment
            await self._trigger_reassessment(pass_obj.assessment_id)
            
            metrics.conditional_passes_expired.inc()
    else:
        # All satisfied (should have been caught earlier)
        await self._satisfy_pass(pass_obj, CallerIdentity(system="deadline", authority=AuthorityLevel.A5))
```

---

## Status Transitions

| From | To | Trigger |
|------|-----|---------|
| `ACTIVE` | `SATISFIED` | All conditions verified |
| `ACTIVE` | `EXPIRED` | Deadline passed with unsatisfied conditions |
| `ACTIVE` | `REVOKED` | A5+ revokes (new critical failure found) |
| `SATISFIED` | — | Terminal |
| `EXPIRED` | — | Terminal (triggers reassessment) |
| `REVOKED` | — | Terminal (triggers reassessment) |

---

## API

### Create Conditional Pass
```bash
POST /api/v1/conditional-passes
{
  "assessment_id": "asm-abc123",
  "review_id": "rev-xyz789",
  "conditions": [...],
  "waivers": [...],
  "evidence_requirements": [...]
}
```

### Get Conditional Pass
```bash
GET /api/v1/conditional-passes/{pass_id}
```

### Verify Condition
```bash
POST /api/v1/conditional-passes/{pass_id}/conditions/{condition_id}/verify
{
  "evidence_ids": ["ev-new1", "ev-new2"]
}
```

### Request Extension
```bash
POST /api/v1/conditional-passes/{pass_id}/extend
{
  "reason": "Remediation taking longer than expected due to dependency"
}
```

### List Conditional Passes
```bash
GET /api/v1/conditional-passes?status=ACTIVE&assessment_id=asm-abc123
```

---

## Metrics

| Metric | Type | Labels |
|--------|------|--------|
| `ucies_conditional_passes_created_total` | Counter | — |
| `ucies_conditional_passes_satisfied_total` | Counter | — |
| `ucies_conditional_passes_expired_total` | Counter | — |
| `ucies_conditional_passes_revoked_total` | Counter | — |
| `ucies_conditional_passes_extended_total` | Counter | — |
| `ucies_condition_verifications_total` | Counter | `method`, `result` |
| `ucies_waivers_granted_total` | Counter | `type` |
