# Remediation Engine

Remediation plan generation, approval, verification, and tracking.

## Module: `src/ucies/assessment/remediation.py`

### Class: `RemediationEngine`

```python
class RemediationEngine:
    """Generates and manages remediation plans for failed assessments."""
    
    def __init__(
        self,
        gate_engine: GateEngine,
        evidence_store: EvidenceMemoryStore,
        knowledge_store: KnowledgeMemoryStore,
        decision_store: DecisionMemoryStore,
        workflow_engine: WorkflowEngine,
        metrics: MetricsCollector,
    ):
        ...
```

---

## Remediation Plan

```python
@dataclass
class RemediationPlan:
    plan_id: str
    assessment_id: str
    review_id: str | None
    failed_gates: list[GateId]
    actions: list[RemediationAction]
    required_authority: AuthorityLevel      # A4 for approval (LAW-027 ceiling)
    status: RemediationStatus               # DRAFT, PENDING_APPROVAL, APPROVED, IN_PROGRESS, VERIFIED, FAILED, CLOSED
    created_at: datetime
    approved_at: datetime | None
    approved_by: CallerIdentity | None
    started_at: datetime | None
    completed_at: datetime | None
    verified_at: datetime | None
    verified_by: CallerIdentity | None
```

---

## Remediation Actions

```python
@dataclass
class RemediationAction:
    action_id: str
    gate_id: GateId
    law_id: LawId
    type: RemediationActionType
    description: str
    assignee: CallerIdentity | None         # Who executes
    prerequisites: list[str]                # Action IDs that must complete first
    evidence_required: list[EvidenceRequirement]
    verification_method: VerificationMethod
    success_criteria: dict
    estimated_effort_hours: float
    status: ActionStatus                    # PENDING, IN_PROGRESS, COMPLETED, FAILED, BLOCKED
    started_at: datetime | None
    completed_at: datetime | None
    result_evidence_ids: list[str]
```

### Action Types

| Type | Code | Description |
|------|------|-------------|
| **EVIDENCE_COLLECTION** | `EVIDENCE_COLLECTION` | Gather new evidence |
| **EVIDENCE_CORRECTION** | `EVIDENCE_CORRECTION` | Fix/replace existing evidence |
| **CODE_FIX** | `CODE_FIX` | Modify source code |
| **CONFIG_CHANGE** | `CONFIG_CHANGE` | Update configuration |
| **MODEL_RETRAIN** | `MODEL_RETRAIN` | Retrain ML model |
| **PROCESS_UPDATE** | `PROCESS_UPDATE` | Modify process definition |
| **KNOWLEDGE_UPDATE** | `KNOWLEDGE_UPDATE` | Update knowledge item |
| **DOMAIN_SYNC** | `DOMAIN_SYNC` | Re-sync external domain |
| **MANUAL_REVIEW** | `MANUAL_REVIEW` | Human review required |

---

## Plan Generation

```python
async def generate_plan(
    self,
    assessment_id: str,
    failed_gates: list[GateId],
    evidence_package: EvidencePackage,
) -> RemediationPlan:
    """Generate remediation plan for failed gates."""
    
    plan_id = f"rem-{uuid4().hex[:8]}"
    actions = []
    
    # Generate actions per failed gate
    for gate_id in failed_gates:
        gate_actions = await self._generate_gate_actions(
            gate_id, evidence_package, assessment_id
        )
        actions.extend(gate_actions)
    
    # Topological sort by prerequisites
    actions = self._topological_sort(actions)
    
    # Estimate total effort
    total_effort = sum(a.estimated_effort_hours for a in actions)
    
    # Determine required approval authority (A4 ceiling per LAW-027)
    required_authority = AuthorityLevel.A4
    
    plan = RemediationPlan(
        plan_id=plan_id,
        assessment_id=assessment_id,
        review_id=None,  # Set if from review
        failed_gates=failed_gates,
        actions=actions,
        required_authority=required_authority,
        status=RemediationStatus.DRAFT,
        created_at=datetime.utcnow(),
    )
    
    # Store in MEM-D
    await self.decision_store.store_remediation_plan(plan)
    
    # Request approval
    await self.workflow_engine.request_approval(
        plan_id=plan_id,
        required_authority=required_authority,
        approvers=await self._find_approvers(required_authority),
    )
    
    # Emit metrics
    metrics.remediation_plans_created.labels(gate_count=len(failed_gates)).inc()
    
    return plan
```

### Per-Gate Action Generation

```python
async def _generate_gate_actions(
    self,
    gate_id: GateId,
    evidence_package: EvidencePackage,
    assessment_id: str,
) -> list[RemediationAction]:
    """Generate specific actions for a failed gate."""
    
    gate_result = evidence_package.gate_results[gate_id]
    actions = []
    
    if gate_id == GateId.G1:  # Provenance Chain
        for failure in gate_result.details.get("failures", []):
            if failure.type == "HASH_MISSING":
                actions.append(RemediationAction(
                    action_id=f"act-{uuid4().hex[:6]}",
                    gate_id=gate_id,
                    law_id="LAW-006",
                    type=RemediationActionType.EVIDENCE_CORRECTION,
                    description=f"Add SHA-256 hash to evidence {failure.evidence_id}",
                    evidence_required=[EvidenceRequirement(
                        requirement_id=f"req-{uuid4().hex[:6]}",
                        description="Evidence with valid hash",
                        required_epistemic_status=EvidenceStatus(failure.evidence_id).epistemic_status,
                        min_count=1,
                        domain=failure.domain,
                    )],
                    verification_method=VerificationMethod.EVIDENCE_SUBMISSION,
                    success_criteria={"evidence_id": failure.evidence_id, "has_hash": True},
                    estimated_effort_hours=0.5,
                ))
            elif failure.type == "INTEGRITY_FAILURE":
                actions.append(RemediationAction(
                    action_id=f"act-{uuid4().hex[:6]}",
                    gate_id=gate_id,
                    law_id="LAW-006",
                    type=RemediationActionType.EVIDENCE_CORRECTION,
                    description=f"Re-create evidence {failure.evidence_id} with correct hash",
                    verification_method=VerificationMethod.EVIDENCE_SUBMISSION,
                    success_criteria={"evidence_id": failure.evidence_id, "hash_verified": True},
                    estimated_effort_hours=2.0,
                ))
    
    elif gate_id == GateId.G5:  # Epistemic Integrity
        for violation in gate_result.details.get("violations", []):
            if violation.type == "PropagationViolation":
                actions.append(RemediationAction(
                    action_id=f"act-{uuid4().hex[:6]}",
                    gate_id=gate_id,
                    law_id="LAW-010",
                    type=RemediationActionType.EVIDENCE_CORRECTION,
                    description=f"Fix epistemic status propagation for {violation.evidence_id}",
                    verification_method=VerificationMethod.GATE_RE_EVALUATION,
                    success_criteria={"gate": "G5", "evidence_id": violation.evidence_id},
                    estimated_effort_hours=4.0,
                ))
            elif violation.type == "HiddenAssumption":
                actions.append(RemediationAction(
                    action_id=f"act-{uuid4().hex[:6]}",
                    gate_id=gate_id,
                    law_id="LAW-011",
                    type=RemediationActionType.EVIDENCE_CORRECTION,
                    description=f"Declare assumptions for evidence {violation.evidence_id}",
                    verification_method=VerificationMethod.EVIDENCE_SUBMISSION,
                    success_criteria={"evidence_id": violation.evidence_id, "assumptions_declared": True},
                    estimated_effort_hours=1.0,
                ))
    
    elif gate_id == GateId.G6:  # Minimum Evidence
        for insufficient in gate_result.details.get("insufficient", []):
            actions.append(RemediationAction(
                action_id=f"act-{uuid4().hex[:6]}",
                gate_id=gate_id,
                law_id="LAW-012",
                type=RemediationActionType.EVIDENCE_COLLECTION,
                description=f"Collect {insufficient.required - insufficient.found} more evidence for claim {insufficient.claim_id}",
                evidence_required=[EvidenceRequirement(
                    requirement_id=f"req-{uuid4().hex[:6]}",
                    description=f"Additional {insufficient.status} evidence",
                    required_epistemic_status=insufficient.status,
                    min_count=insufficient.required - insufficient.found,
                    domain=insufficient.domain,
                )],
                verification_method=VerificationMethod.GATE_RE_EVALUATION,
                success_criteria={"gate": "G6", "claim_id": insufficient.claim_id},
                estimated_effort_hours=8.0,
            ))
    
    elif gate_id == GateId.G11:  # Knowledge State
        for violation in gate_result.details.get("violations", []):
            if violation.type == "IllegalTransition":
                actions.append(RemediationAction(
                    action_id=f"act-{uuid4().hex[:6]}",
                    gate_id=gate_id,
                    law_id="LAW-014",
                    type=RemediationActionType.KNOWLEDGE_UPDATE,
                    description=f"Fix illegal state transition for {violation.knowledge_id}",
                    verification_method=VerificationMethod.MANUAL_REVIEW,
                    success_criteria={"knowledge_id": violation.knowledge_id, "legal_state": True},
                    estimated_effort_hours=2.0,
                ))
            elif violation.type == "IsolationBreach":
                actions.append(RemediationAction(
                    action_id=f"act-{uuid4().hex[:6]}",
                    gate_id=gate_id,
                    law_id="LAW-023",
                    type=RemediationActionType.DOMAIN_SYNC,
                    description=f"Re-validate import {violation.import_id} through G8/G9",
                    verification_method=VerificationMethod.GATE_RE_EVALUATION,
                    success_criteria={"gate": "G8", "import_id": violation.import_id},
                    estimated_effort_hours=6.0,
                ))
    
    # ... similar for other gates
    
    return actions
```

---

## Approval Workflow

```python
async def request_approval(
    self,
    plan_id: str,
    required_authority: AuthorityLevel,
    approvers: list[CallerIdentity],
) -> ApprovalRequest:
    """Request approval for remediation plan."""
    
    plan = await self.get_plan(plan_id)
    plan.status = RemediationStatus.PENDING_APPROVAL
    await self.decision_store.update_remediation_plan(plan)
    
    request = ApprovalRequest(
        request_id=f"appr-{uuid4().hex[:8]}",
        target_type="REMEDIATION_PLAN",
        target_id=plan_id,
        required_authority=required_authority,
        requested_by=plan.created_by,  # System
        approvers=[a.identity for a in approvers],
        status=ApprovalStatus.PENDING,
        created_at=datetime.utcnow(),
        expires_at=datetime.utcnow() + timedelta(days=7),
    )
    
    await self.decision_store.store_approval_request(request)
    
    # Notify approvers
    for approver in approvers:
        await self.notification_service.notify_approval_requested(request, approver)
    
    return request
```

---

## Execution & Verification

### Start Execution

```python
async def start_execution(
    self,
    plan_id: str,
    executor: CallerIdentity,
) -> RemediationPlan:
    """Start remediation plan execution."""
    
    plan = await self.get_plan(plan_id)
    
    # Verify approved
    if plan.status != RemediationStatus.APPROVED:
        raise RemediationError(f"Plan not approved: {plan.status}")
    
    # Verify executor authority
    if executor.authority < AuthorityLevel.A3:
        raise AuthorityError("Remediation execution requires A3+")
    
    plan.status = RemediationStatus.IN_PROGRESS
    plan.started_at = datetime.utcnow()
    await self.decision_store.update_remediation_plan(plan)
    
    # Start first actions (no prerequisites)
    for action in plan.actions:
        if not action.prerequisites:
            await self._start_action(plan_id, action.action_id, executor)
    
    return plan
```

### Execute Action

```python
async def execute_action(
    self,
    plan_id: str,
    action_id: str,
    executor: CallerIdentity,
    result_evidence_ids: list[str],
) -> ActionExecutionResult:
    """Execute a remediation action."""
    
    plan = await self.get_plan(plan_id)
    action = plan.get_action(action_id)
    
    if action.status != ActionStatus.IN_PROGRESS:
        raise RemediationError(f"Action not in progress: {action.status}")
    
    # Verify evidence based on method
    if action.verification_method == VerificationMethod.EVIDENCE_SUBMISSION:
        for ev_id in result_evidence_ids:
            verification = await verify_evidence(ev_id)
            if not verification.valid:
                raise RemediationError(f"Evidence {ev_id} invalid: {verification.reason}")
    
    elif action.verification_method == VerificationMethod.GATE_RE_EVALUATION:
        # Re-run specific gate
        context = await self._create_re_eval_context(plan.assessment_id, action.gate_id, result_evidence_ids)
        result = await self.gate_engine.evaluate(action.gate_id, context)
        if not result.passed:
            raise RemediationError(f"Gate {action.gate_id} still fails: {result.failure_mode}")
    
    elif action.verification_method == VerificationMethod.CODE_CHANGE:
        # Verify deployment
        deployment = await self.deployment_store.get_latest(action.success_criteria.get("component"))
        if not deployment or deployment.version != action.success_criteria.get("version"):
            raise RemediationError("Required code version not deployed")
    
    # Mark action complete
    action.status = ActionStatus.COMPLETED
    action.completed_at = datetime.utcnow()
    action.result_evidence_ids = result_evidence_ids
    await self.decision_store.update_remediation_plan(plan)
    
    # Start dependent actions
    for dep_action in plan.actions:
        if action_id in dep_action.prerequisites and dep_action.status == ActionStatus.PENDING:
            await self._start_action(plan_id, dep_action.action_id, executor)
    
    # Check if plan complete
    if all(a.status == ActionStatus.COMPLETED for a in plan.actions):
        await self._complete_plan(plan)
    
    return ActionExecutionResult(success=True, action=action)
```

### Verify Plan

```python
async def verify_plan(
    self,
    plan_id: str,
    verifier: CallerIdentity,
) -> VerificationResult:
    """Verify remediation plan completion."""
    
    plan = await self.get_plan(plan_id)
    
    if plan.status != RemediationStatus.IN_PROGRESS:
        raise RemediationError(f"Plan not in progress: {plan.status}")
    
    if not all(a.status == ActionStatus.COMPLETED for a in plan.actions):
        raise RemediationError("Not all actions completed")
    
    # Re-run all failed gates
    context = await self._create_full_re_eval_context(plan.assessment_id)
    results = {}
    for gate_id in plan.failed_gates:
        result = await self.gate_engine.evaluate(gate_id, context)
        results[gate_id] = result
        if not result.passed:
            return VerificationResult(
                passed=False,
                failed_gates={gate_id: result.failure_mode for gate_id, result in results.items() if not result.passed}
            )
    
    # All gates pass - mark verified
    plan.status = RemediationStatus.VERIFIED
    plan.verified_at = datetime.utcnow()
    plan.verified_by = verifier
    await self.decision_store.update_remediation_plan(plan)
    
    # Trigger reassessment
    await self._trigger_reassessment(plan.assessment_id)
    
    # Emit metrics
    metrics.remediation_verifications_total.labels(result="passed").inc()
    
    return VerificationResult(passed=True, gate_results=results)
```

---

## Lifecycle

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      REMEDIATION PLAN LIFECYCLE                              │
└─────────────────────────────────────────────────────────────────────────────┘

   DRAFT          PENDING           APPROVED         IN_PROGRESS       VERIFIED
   ┌───────┐     ┌───────────┐     ┌──────────┐     ┌─────────────┐   ┌─────────┐
   │Generate│    │A4+ reviews│     │A4+       │     │Execute      │   │Re-run   │
   │plan    │───►│& approves │───►│approves  │───►│actions      │───►│failed   │
   │        │    │           │     │          │     │             │   │gates    │
   └───────┘    └───────────┘     └──────────┘     └─────────────┘   └────┬────┘
                                                                          │
                    ┌──────────────────────────────────────────────────────┘
                    ▼
              ┌─────────┐
              │  FAILED │
              │(any gate│
              │ still   │
              │ fails)  │
              └─────────┘
```

---

## Status Transitions

| From | To | Trigger | Authority |
|------|-----|---------|-----------|
| `DRAFT` | `PENDING_APPROVAL` | Plan generated | System |
| `PENDING_APPROVAL` | `APPROVED` | A4+ approves | A4 (Steward) |
| `PENDING_APPROVAL` | `REJECTED` | A4+ rejects | A4 (Steward) |
| `APPROVED` | `IN_PROGRESS` | Execution starts | A3+ (Engineer) |
| `IN_PROGRESS` | `VERIFIED` | All gates re-pass | A4+ (Verifier) |
| `IN_PROGRESS` | `FAILED` | Gate still fails | System |
| `FAILED` | `DRAFT` | New plan generated | System |

---

## Overdue Handling

```python
async def _handle_overdue(self, plan: RemediationPlan):
    """Handle overdue remediation plan (>24h in progress)."""
    
    if plan.status != RemediationStatus.IN_PROGRESS:
        return
    
    if datetime.utcnow() - plan.started_at > timedelta(hours=24):
        # Alert
        await self.notification_service.notify_remediation_overdue(plan)
        
        # Emit metric
        metrics.remediation_overdue_total.inc()
        
        # If >72h, escalate
        if datetime.utcnow() - plan.started_at > timedelta(hours=72):
            await self._escalate_remediation(plan)
```

---

## API

### Generate Plan
```bash
POST /api/v1/remediation/plans
{
  "assessment_id": "asm-abc123",
  "failed_gates": ["G5", "G11", "G14"]
}
```

### Get Plan
```bash
GET /api/v1/remediation/plans/{plan_id}
```

### Approve Plan
```bash
POST /api/v1/remediation/plans/{plan_id}/approve
{
  "approver": "carol.steward:A4:ucies:governance:approve",
  "rationale": "Plan addresses all failure modes"
}
```

### Start Execution
```bash
POST /api/v1/remediation/plans/{plan_id}/start
{
  "executor": "bob.engineer:A3:ucies:model:deploy"
}
```

### Execute Action
```bash
POST /api/v1/remediation/plans/{plan_id}/actions/{action_id}/execute
{
  "executor": "bob.engineer:A3:ucies:model:deploy",
  "result_evidence_ids": ["ev-new1", "ev-new2"]
}
```

### Verify Plan
```bash
POST /api/v1/remediation/plans/{plan_id}/verify
{
  "verifier": "carol.steward:A4:ucies:governance:approve"
}
```

### List Plans
```bash
GET /api/v1/remediation/plans?status=IN_PROGRESS&assessment_id=asm-abc123
```

---

## Metrics

| Metric | Type | Labels |
|--------|------|--------|
| `ucies_remediation_plans_total` | Counter | `status` |
| `ucies_remediation_plan_duration_seconds` | Histogram | — |
| `ucies_remediation_actions_total` | Counter | `type`, `status` |
| `ucies_remediation_verifications_total` | Counter | `result` |
| `ucies_remediation_overdue_total` | Counter | — |
| `ucies_remediation_effort_hours` | Histogram | — |
