# ADR-014: Time-Bound Conditional Pass with Auto-Reeval

**Status**: Accepted
**Date**: 2025-08-15
**Deciders**: A6 Governance Board
**Consulted**: A5 Constitutional Officers, Review Team, Assessment Team

## Context

LAW-034 introduces **Conditional Pass** — a gate outcome allowing provisional progression with a time-bound remediation plan. Requirements:
- **Time-bound**: Maximum 30 days (configurable)
- **Auto-reevaluation**: Automatic re-run at deadline
- **Reviewer approval**: A3+ required to grant
- **Escalation**: Overdue → A5+ notification
- **Constitutional**: Cannot apply to critical gates (G1,G5,G6,G7,G11,G14,G15,G16)

Options considered:
1. **Manual tracking** (spreadsheet, tickets)
2. **Database scheduler** (pg_cron, SQLite triggers)
3. **Kubernetes CronJob** polling for overdue
4. **Event-driven** (message queue + delayed execution)
5. **Workflow engine** (Temporal, Cadence)

## Decision

**Kubernetes CronJob** polling MEM-D for overdue conditional passes, triggering re-evaluation assessments.

### Rationale

| Factor | K8s CronJob | DB Scheduler | Event-Driven | Workflow Engine |
|--------|-------------|--------------|--------------|-----------------|
| **K8s native** | Yes | No | Yes (if K8s) | Yes (if K8s) |
| **Reliability** | High (K8s) | Medium | High | High |
| **Visibility** | Job logs | DB logs | Queue metrics | UI |
| **Constitutional audit** | Job + DB | DB | Queue + DB | Workflow log |
| **Complexity** | Low | Low | Medium | High |
| **Auto-reeval trigger** | Direct API call | Direct | Message | Activity |

## Consequences

### Positive
- **Simple**: Poll every 15min, check deadlines
- **Reliable**: K8s guarantees execution
- **Auditable**: Each check logged to MEM-P
- **Constitutional**: A5+ notified on overdue

### Negative
- **Polling latency**: Up to 15min past deadline
- **No row-level locking**: Multiple pods could trigger (idempotent re-eval handles)

### Neutral
- **Schedule**: Every 15 minutes
- **Re-evaluation type**: REMEDIATION assessment
- **Max extensions**: 1 (30 days max total)

## Implementation

### Database Schema (MEM-D)
```sql
CREATE TABLE conditional_passes (
    id TEXT PRIMARY KEY,
    assessment_id TEXT NOT NULL,
    gate_id TEXT NOT NULL,
    plan_id TEXT NOT NULL,  -- References remediation_plans
    granted_by TEXT NOT NULL,  -- Reviewer identity
    granted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deadline TIMESTAMP NOT NULL,
    extensions_used INTEGER DEFAULT 0,
    max_extensions INTEGER DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'ACTIVE',  -- ACTIVE, REEVALUATING, PASSED, FAILED, EXPIRED
    reeval_assessment_id TEXT,  -- Populated when re-eval triggered
    last_checked_at TIMESTAMP,
    UNIQUE(assessment_id, gate_id, status) WHERE status = 'ACTIVE'
);

CREATE INDEX idx_conditional_passes_deadline ON conditional_passes(deadline) WHERE status = 'ACTIVE';
```

### CronJob
```yaml
# k8s/base/conditional-pass-cronjob.yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: ucies-conditional-pass-reeval
  namespace: ucies
spec:
  schedule: "*/15 * * * *"  # Every 15 minutes
  concurrencyPolicy: Forbid
  successfulJobsHistoryLimit: 10
  failedJobsHistoryLimit: 10
  jobTemplate:
    spec:
      template:
        spec:
          serviceAccountName: ucies-conditional-pass
          restartPolicy: OnFailure
          containers:
            - name: reeval
              image: ucies/conditional-pass:1.0.0
              args:
                - "--check-interval=900"
              env:
                - name: UCIES_API_ENDPOINT
                  value: "http://ucies-api.ucies:8000"
                - name: UCIES_DATABASE_DECISIONS_PATH
                  value: "/data/decisions/decisions.db"
              volumeMounts:
                - name: data-decisions
                  mountPath: /data/decisions
          volumes:
            - name: data-decisions
              persistentVolumeClaim:
                claimName: ucies-data-decisions
```

### Re-evaluation Engine
```python
# src/ucies/conditional_pass/engine.py
class ConditionalPassEngine:
    def __init__(self, decisions_store: DecisionsStore, api_client: UCIESAPIClient):
        self.store = decisions_store
        self.api = api_client
    
    def check_and_reeval(self) -> list[ReevalResult]:
        now = datetime.utcnow()
        overdue = self.store.query("""
            SELECT * FROM conditional_passes 
            WHERE status = 'ACTIVE' AND deadline <= ?
        """, (now,))
        
        results = []
        for cp in overdue:
            # Mark as reevaluating
            self.store.execute("""
                UPDATE conditional_passes SET status = 'REEVALUATING', last_checked_at = ?
                WHERE id = ?
            """, (now, cp['id']))
            
            try:
                # Trigger REMEDIATION assessment for this gate
                reeval_assessment = self.api.trigger_assessment(
                    assessment_type=AssessmentType.REMEDIATION,
                    target_gates=[cp['gate_id']],
                    original_assessment_id=cp['assessment_id'],
                    remediation_plan_id=cp['plan_id'],
                )
                
                # Update with reeval assessment ID
                self.store.execute("""
                    UPDATE conditional_passes SET reeval_assessment_id = ?
                    WHERE id = ?
                """, (reeval_assessment.id, cp['id']))
                
                results.append(ReevalResult(cp['id'], 'TRIGGERED', reeval_assessment.id))
                
            except Exception as e:
                # Mark back as active, will retry next cycle
                self.store.execute("""
                    UPDATE conditional_passes SET status = 'ACTIVE' WHERE id = ?
                """, (cp['id'],))
                results.append(ReevalResult(cp['id'], 'ERROR', str(e)))
        
        return results
```

### Re-evaluation Assessment Handler
```python
# In orchestrator
async def handle_reevaluation_completion(assessment_id: str):
    assessment = await store.get_assessment(assessment_id)
    cp = await store.get_conditional_pass_by_reeval(assessment_id)
    
    if not cp:
        return
    
    # Check if specific gate passed
    gate_result = assessment.gate_results.get(cp.gate_id)
    
    if gate_result and gate_result.status == GateStatus.PASSED:
        # Conditional pass satisfied
        await store.execute("""
            UPDATE conditional_passes SET status = 'PASSED' WHERE id = ?
        """, (cp.id,))
        await audit_log.log_conditional_pass_resolved(cp.id, 'PASSED')
        
    elif gate_result and gate_result.status == GateStatus.FAILED:
        # Check extensions
        if cp.extensions_used < cp.max_extensions:
            # Grant extension (30 days)
            new_deadline = datetime.utcnow() + timedelta(days=30)
            await store.execute("""
                UPDATE conditional_passes 
                SET status = 'ACTIVE', deadline = ?, extensions_used = extensions_used + 1
                WHERE id = ?
            """, (new_deadline, cp.id))
            await notify_reviewer(cp.granted_by, f"Extension granted for {cp.id}")
            await audit_log.log_conditional_pass_extended(cp.id, cp.extensions_used + 1)
        else:
            # No extensions left - FAIL
            await store.execute("""
                UPDATE conditional_passes SET status = 'FAILED' WHERE id = ?
            """, (cp.id,))
            await notify_constitutional_officer(f"Conditional pass FAILED: {cp.id}")
            await audit_log.log_conditional_pass_resolved(cp.id, 'FAILED')
```

### API: Grant Conditional Pass
```python
# POST /api/v1/conditional-passes
async def grant_conditional_pass(
    request: GrantConditionalPassRequest,
    authority: AuthorityLevel = Depends(get_authority)
):
    validator.require_minimum(authority, AuthorityLevel.A3_REVIEWER, "grant_conditional_pass")
    
    # Cannot grant on critical gates
    if request.gate_id in CRITICAL_GATES:
        raise HTTPException(400, "Conditional pass not allowed on critical gates (LAW-034)")
    
    # Must have active remediation plan
    plan = await store.get_remediation_plan(request.plan_id)
    if not plan or plan.status != RemediationStatus.IN_PROGRESS:
        raise HTTPException(400, "Active remediation plan required")
    
    deadline = datetime.utcnow() + timedelta(days=30)  # Max 30 days
    
    cp = ConditionalPass(
        assessment_id=request.assessment_id,
        gate_id=request.gate_id,
        plan_id=request.plan_id,
        granted_by=authority.identity_id,
        deadline=deadline,
    )
    await store.insert_conditional_pass(cp)
    
    return ConditionalPassResponse.from_model(cp)
```

## References
- LAW-034 (Conditional Pass)
- [Conditional Passes Documentation](../../assessment/conditional-passes.md)
- [Remediation Documentation](../../assessment/remediation.md)
- `k8s/base/conditional-pass-cronjob.yaml`